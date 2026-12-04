"""Local web UI for designing the card theme and generating decks.

Run with `kanjideck-ui` (or `python -m kanjideck_generator.ui`), then open the
printed URL. Uses only the standard library: no extra dependencies.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import threading
import traceback
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from pydantic import ValidationError

from kanjideck_generator.config.api_key import (
    LISTING_URL,
    SIGNUP_URL,
    ApiKeyError,
    delete_saved_api_key,
    mask,
    resolve_api_key,
    save_api_key,
)
from kanjideck_generator.config.config import Config
from kanjideck_generator.config.template import DeckTemplate
from kanjideck_generator.config.theme import (
    PRESETS,
    DeckTheme,
    delete_user_preset,
    list_user_presets,
    save_user_preset,
    themes_dir,
)
from kanjideck_generator.helper.classes import GradeLevel, JLPTLevel, LevelType
from kanjideck_generator.utils.csv_loader import csv_template

STATIC_DIR = Path(__file__).parent / "static"
FIELDS = list(Config.DATA_KEYS.values())

SAMPLE_KANJI = [
    {
        "kanji": "日",
        "meaning": "day, sun, Japan",
        "kunyomi_ja": "ひ、か",
        "kunyomi": "hi, ka",
        "onyomi_ja": "ニチ、ジツ",
        "onyomi": "nichi, jitsu",
        "mnemonic": "A window with the sun shining through it.",
    },
    {
        "kanji": "水",
        "meaning": "water",
        "kunyomi_ja": "みず",
        "kunyomi": "mizu",
        "onyomi_ja": "スイ",
        "onyomi": "sui",
        "mnemonic": "A stream with drops splashing off both sides.",
    },
    {
        "kanji": "学",
        "meaning": "study, learning, science",
        "kunyomi_ja": "まな(ぶ)",
        "kunyomi": "mana(bu)",
        "onyomi_ja": "ガク",
        "onyomi": "gaku",
        "mnemonic": "",
    },
]

MAX_BODY = 10 * 1024 * 1024  # 10 MB (CSV uploads)

# Only one generation at a time: it hits the API and writes files.
_generate_lock = threading.Lock()


def _safe_filename(name: str, fallback: str) -> str:
    name = os.path.basename((name or "").strip()) or fallback
    name = re.sub(r"[^\w.\- ]", "_", name)
    if not name.lower().endswith(".apkg"):
        name += ".apkg"
    return name


def _resolve_dir(path: str) -> Path:
    path = (path or "").strip() or Config.RESULT_DIR
    return Path(os.path.expanduser(path)).resolve()


def _presets_payload() -> dict:
    return {
        "builtin": {name: t.model_dump() for name, t in PRESETS.items()},
        "user": {name: t.model_dump() for name, t in list_user_presets().items()},
        "dir": str(themes_dir()),
    }


def key_status() -> dict:
    key, source = resolve_api_key()
    return {"configured": bool(key), "source": source, "masked": mask(key),
            "signup_url": SIGNUP_URL, "listing_url": LISTING_URL}


def test_and_save_key(key: str) -> dict:
    from kanjideck_generator.utils.api import KanjiApi

    key = (key or "").strip()
    if not key:
        raise ValueError("Paste your API key first")
    KanjiApi(api_key=key).test_api_key()  # raises ApiKeyError if it doesn't work
    save_api_key(key)
    return key_status()


def list_dirs(path: str, show_hidden: bool = False) -> dict:
    target = _resolve_dir(path)
    # Walk up to the nearest existing folder (the output folder may not exist yet).
    existing = target
    while not existing.is_dir() and existing.parent != existing:
        existing = existing.parent
    dirs = []
    try:
        for entry in os.scandir(existing):
            if entry.name.startswith(".") and not show_hidden:
                continue
            try:
                if entry.is_dir():
                    dirs.append(entry.name)
            except OSError:
                continue
    except PermissionError:
        pass
    dirs.sort(key=str.lower)
    home = Path.home()
    shortcuts = [("Home", home), ("Desktop", home / "Desktop"), ("Documents", home / "Documents"),
                 ("Downloads", home / "Downloads"), ("Current folder", Path.cwd())]
    return {
        "path": str(existing),
        "requested": str(target),
        "exists": target.is_dir(),
        "parent": str(existing.parent) if existing.parent != existing else None,
        "dirs": dirs[:1000],
        "truncated": len(dirs) > 1000,
        "shortcuts": [{"label": l, "path": str(p)} for l, p in shortcuts if p.is_dir()],
    }


def generate(payload: dict) -> dict:
    from kanjideck_generator.main import KanjiDeck  # heavy imports, load lazily

    theme = DeckTheme.model_validate(payload.get("theme") or {})
    source = payload.get("source", "jlpt")
    output_dir = str(_resolve_dir(payload.get("output_dir", "")))

    deck = KanjiDeck(theme=theme)
    deck.result_dir = output_dir
    report = None

    with _generate_lock:
        if source == "csv":
            text = payload.get("csv_text") or ""
            if not text.strip():
                raise ValueError("Choose a CSV file first")
            stem = os.path.splitext(os.path.basename(payload.get("csv_name") or "custom"))[0] or "custom"
            filename = _safe_filename(payload.get("output_filename", ""), f"{stem}_deck.apkg")
            deck_name = (payload.get("deck_name") or "").strip() or f"Kanji Deck - {stem}"
            rows, report = deck.load_csv(io.StringIO(text), fill_from_api=bool(payload.get("fill_from_api", False)))
            if not rows:
                raise ValueError("CSV contains no kanji rows")
            path = deck.write_deck(rows, deck_name=deck_name, model_label="Custom", output_filename=filename)
            count = len(rows)
        else:
            level_type = LevelType(source)
            if level_type == LevelType.JLPT:
                level = JLPTLevel(str(payload.get("level", "n5")).lower()).value
            else:
                level = GradeLevel(int(payload.get("level", 1))).value
            filename = _safe_filename(payload.get("output_filename", ""), f"{level_type.value}_{level}_deck.apkg")
            path, count = deck.generate_deck(output_filename=filename, level_type=level_type, level=level)

    return {"path": os.path.abspath(path), "count": count, "report": report}


class Handler(BaseHTTPRequestHandler):
    server_version = "KanjiDeckUI/1.1"

    # ---------- helpers ----------
    def _send(self, status: int, body: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ValueError("Request too large")
        raw = self.rfile.read(length) if length else b"{}"
        data = json.loads(raw.decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")
        return data

    def _host_ok(self) -> bool:
        # Blocks DNS-rebinding: only answer requests addressed to this machine.
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return host in {"127.0.0.1", "localhost", "::1", self.server.server_address[0]}

    def log_message(self, fmt, *args):  # quieter console
        if not self.path.startswith(("/api/css", "/api/dirs")):
            super().log_message(fmt, *args)

    # ---------- routes ----------
    def do_GET(self):
        if not self._host_ok():
            return self._send(HTTPStatus.FORBIDDEN, b"Forbidden", "text/plain")
        url = urlparse(self.path)
        query = parse_qs(url.query)

        if url.path in ("/", "/index.html"):
            body = (STATIC_DIR / "index.html").read_bytes()
            return self._send(200, body, "text/html; charset=utf-8")
        if url.path == "/api/init":
            return self._json(
                {
                    "defaults": DeckTheme().model_dump(),
                    "schema": DeckTheme.model_json_schema(),
                    "presets": _presets_payload(),
                    "front": DeckTemplate.FRONT_TEMPLATE,
                    "back": DeckTemplate.BACK_TEMPLATE,
                    "samples": SAMPLE_KANJI,
                    "fields": FIELDS,
                    "levels": {
                        "jlpt": [lvl.value for lvl in reversed(JLPTLevel)],
                        "grade": [g.value for g in GradeLevel],
                    },
                    "default_output_dir": str(_resolve_dir("")),
                    "api_key": key_status(),
                }
            )
        if url.path == "/api/dirs":
            path = (query.get("path") or [""])[0]
            hidden = (query.get("hidden") or ["0"])[0] == "1"
            return self._json(list_dirs(path, hidden))
        if url.path == "/api/csv-template":
            body = ("﻿" + csv_template(FIELDS)).encode("utf-8")
            return self._send(200, body, "text/csv; charset=utf-8",
                              {"Content-Disposition": 'attachment; filename="kanji-template.csv"'})
        self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")

    def do_POST(self):
        # Requiring JSON forces a CORS preflight, so other websites can't post here.
        if not self._host_ok() or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._send(HTTPStatus.FORBIDDEN, b"Forbidden", "text/plain")
        try:
            payload = self._read_json()
        except (ValueError, UnicodeDecodeError) as e:
            return self._json({"error": f"Invalid request: {e}"}, 400)

        try:
            if self.path == "/api/css":
                theme = DeckTheme.model_validate(payload.get("theme") or {})
                return self._json({"css": theme.to_css()})
            if self.path == "/api/generate":
                return self._json(generate(payload))
            if self.path == "/api/presets/save":
                theme = DeckTheme.model_validate(payload.get("theme") or {})
                save_user_preset(str(payload.get("name") or ""), theme)
                return self._json(_presets_payload())
            if self.path == "/api/key/save":
                return self._json(test_and_save_key(str(payload.get("key") or "")))
            if self.path == "/api/key/delete":
                delete_saved_api_key()
                return self._json(key_status())
            if self.path == "/api/presets/delete":
                delete_user_preset(str(payload.get("name") or ""))
                return self._json(_presets_payload())
        except ApiKeyError as e:
            return self._json({"error": e.problem, "needs_key": True, "api_key": key_status()}, 400)
        except ValidationError as e:
            errors = [{"field": ".".join(map(str, err["loc"])), "msg": err["msg"]} for err in e.errors()]
            return self._json({"error": "Invalid settings", "details": errors}, 400)
        except ValueError as e:
            return self._json({"error": str(e)}, 400)
        except Exception as e:  # surface generation failures to the UI
            traceback.print_exc()
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)

        self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Kanji deck theme designer")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    args = parser.parse_args(argv)

    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '') else args.host}:{httpd.server_address[1]}/"
    print(f"Kanji Deck UI running at {url}  (Ctrl+C to stop)")
    print(f"Saved presets: {themes_dir()}")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
