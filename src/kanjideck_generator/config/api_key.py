"""Kanjilive API key: where it comes from and how users get one.

The package does not ship a key. Each user creates their own on RapidAPI and
provides it in one of these ways (first match wins):

1. ``KanjiDeck(api_key="...")``
2. the ``RAPID_API_KEY`` environment variable (a ``.env`` file in the current
   folder is loaded too)
3. a key saved from Kanji Deck Studio, in ``~/.kanjideck/config.json``
"""

from __future__ import annotations

import json
import os
from pathlib import Path

SIGNUP_URL = "https://rapidapi.com"
LISTING_URL = "https://rapidapi.com/KanjiAlive/api/learn-to-read-and-write-japanese-kanji"

HOW_TO_GET_KEY = f"""\
How to get your own Kanjilive API key:
  1. Create a free account at {SIGNUP_URL}
  2. Open the Kanji alive API page and click "Subscribe":
     {LISTING_URL}
  3. Copy your X-RapidAPI-Key (shown in the code examples on that page)
  4. Use it in one of these ways:
     - Kanji Deck Studio (`kanjideck-ui`) -> step 2 "Kanji" -> paste the key -> Save & test
     - environment variable / .env file:  RAPID_API_KEY=your-key
     - Python:  KanjiDeck(api_key="your-key")
Decks from your own CSV file work without a key."""


class ApiKeyError(RuntimeError):
    """The Kanjilive API key is missing, invalid or not subscribed."""

    def __init__(self, problem: str):
        self.problem = problem
        super().__init__(f"{problem}\n\n{HOW_TO_GET_KEY}")


def config_file() -> Path:
    home = os.environ.get("KANJIDECK_HOME")
    return (Path(home).expanduser() if home else Path.home() / ".kanjideck") / "config.json"


def _read_config() -> dict:
    try:
        data = json.loads(config_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def resolve_api_key(explicit: str | None = None) -> tuple[str | None, str | None]:
    """Return (key, source) where source is 'argument', 'env', 'saved' or None."""
    if explicit and explicit.strip():
        return explicit.strip(), "argument"
    env = (os.environ.get("RAPID_API_KEY") or "").strip()
    if env:
        return env, "env"
    saved = str(_read_config().get("rapid_api_key") or "").strip()
    if saved:
        return saved, "saved"
    return None, None


def save_api_key(key: str) -> Path:
    key = key.strip()
    if not key or len(key) > 200 or any(c.isspace() for c in key):
        raise ValueError("That doesn't look like an API key")
    path = config_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _read_config()
    data["rapid_api_key"] = key
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)  # readable by this user only
    except OSError:
        pass
    return path


def delete_saved_api_key() -> None:
    data = _read_config()
    if data.pop("rapid_api_key", None) is not None:
        config_file().write_text(json.dumps(data, indent=2), encoding="utf-8")


def mask(key: str | None) -> str:
    return ("•" * 6 + key[-4:]) if key and len(key) > 4 else ""
