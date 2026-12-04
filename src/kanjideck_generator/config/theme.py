"""Customizable look & feel for the generated Anki cards.

Every visual setting is exposed as a CSS custom property on ``.kanji-card`` so
the HTML templates never change; only the variables (and a few toggles) do.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

HEX = r"^#[0-9a-fA-F]{6}$"


class DeckTheme(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Header (front face + kanji area on the back)
    primary_color: str = Field("#f500a1", pattern=HEX)
    secondary_color: str = Field("#d4008a", pattern=HEX)
    use_gradient: bool = True
    header_text_color: str = Field("#ffffff", pattern=HEX)

    # Surfaces
    card_background: str = Field("#ffffff", pattern=HEX)
    meaning_background: str = Field("#f5f5f5", pattern=HEX)
    reading_background: str = Field("#fafafa", pattern=HEX)
    border_color: str = Field("#e0e0e0", pattern=HEX)

    # Text
    text_color: str = Field("#333333", pattern=HEX)
    muted_color: str = Field("#666666", pattern=HEX)
    label_color: str = Field("#999999", pattern=HEX)

    # Mnemonic box
    mnemonic_background: str = Field("#fff9e6", pattern=HEX)
    mnemonic_border: str = Field("#ffe066", pattern=HEX)
    mnemonic_accent: str = Field("#cc8800", pattern=HEX)

    # Typography (px)
    font_family: str = Field(
        "'Hiragino Sans', 'Yu Gothic', 'Meiryo', sans-serif",
        pattern=r"^[^;{}<>]+$",
        max_length=200,
    )
    front_kanji_size: int = Field(80, ge=24, le=240)
    back_kanji_size: int = Field(64, ge=24, le=200)
    meaning_size: int = Field(20, ge=10, le=48)
    reading_ja_size: int = Field(28, ge=10, le=64)
    romaji_size: int = Field(16, ge=8, le=40)
    mnemonic_size: int = Field(15, ge=8, le=32)
    kanji_weight: Literal[100, 200, 300, 400, 500, 600, 700, 800, 900] = 300

    # Shape & layout
    border_radius: int = Field(16, ge=0, le=48)
    # Cards stay this wide at most on tablets / desktop and are centered.
    card_max_width: int = Field(640, ge=320, le=1600)
    # Heights as % of the screen height (CSS vh), so they adapt to every device.
    front_height: int = Field(60, ge=20, le=100)
    back_height: int = Field(60, ge=20, le=100)
    back_auto_height: bool = True  # back is only as tall as its content
    show_shadow: bool = True
    readings_layout: Literal["side", "stacked"] = "side"

    # Sections
    show_meaning: bool = True
    show_romaji: bool = True
    show_mnemonic: bool = True

    # Free-form CSS appended at the end (advanced)
    custom_css: str = Field("", max_length=20000)

    # ------------------------------------------------------------------ #
    @classmethod
    def load(cls, path: str | Path) -> "DeckTheme":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        # Saved presets are {"name": ..., "theme": {...}}; exports are the bare theme.
        if isinstance(data, dict) and isinstance(data.get("theme"), dict):
            data = data["theme"]
        return cls.model_validate(data)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.model_dump_json(indent=2), encoding="utf-8")

    def to_css(self) -> str:
        header_bg = (
            f"linear-gradient(135deg, {self.primary_color} 0%, {self.secondary_color} 100%)"
            if self.use_gradient
            else self.primary_color
        )
        variables = {
            "--kd-header-bg": header_bg,
            "--kd-header-text": self.header_text_color,
            "--kd-card-bg": self.card_background,
            "--kd-meaning-bg": self.meaning_background,
            "--kd-reading-bg": self.reading_background,
            "--kd-border": self.border_color,
            "--kd-text": self.text_color,
            "--kd-muted": self.muted_color,
            "--kd-label": self.label_color,
            "--kd-mn-bg": self.mnemonic_background,
            "--kd-mn-border": self.mnemonic_border,
            "--kd-mn-accent": self.mnemonic_accent,
            "--kd-font": self.font_family,
            "--kd-front-size": f"{self.front_kanji_size}px",
            "--kd-back-size": f"{self.back_kanji_size}px",
            "--kd-meaning-size": f"{self.meaning_size}px",
            "--kd-ja-size": f"{self.reading_ja_size}px",
            "--kd-romaji-size": f"{self.romaji_size}px",
            "--kd-mn-size": f"{self.mnemonic_size}px",
            "--kd-kanji-weight": str(self.kanji_weight),
            "--kd-radius": f"{self.border_radius}px",
            "--kd-max-width": f"{self.card_max_width}px",
            "--kd-front-h": f"{self.front_height}vh",
            "--kd-back-h": "0" if self.back_auto_height else f"{self.back_height}vh",
            "--kd-shadow": "0 10px 20px rgba(0,0,0,0.2)" if self.show_shadow else "none",
        }
        var_block = "\n".join(f"  {k}: {v};" for k, v in variables.items())

        toggles = []
        if not self.show_meaning:
            toggles.append(".kanji-meaning { display: none; }")
        if not self.show_romaji:
            toggles.append(".value-romaji { display: none; }")
        if not self.show_mnemonic:
            toggles.append(".kanji-mnemonic { display: none; }")
        if self.readings_layout == "stacked":
            toggles.append(
                ".kanji-readings { flex-direction: column; }\n"
                ".reading-left { border-right: none; border-bottom: 2px solid var(--kd-border); }"
            )

        parts = [f".kanji-card {{\n{var_block}\n}}", BASE_CSS, *toggles]
        if self.custom_css.strip():
            parts.append("/* ===== CUSTOM ===== */\n" + self.custom_css)
        return "\n\n".join(parts)


BASE_CSS = """
.kanji-card {
  width: 100%;
  max-width: var(--kd-max-width);
  margin: 0 auto;
  border-radius: var(--kd-radius);
  box-shadow: var(--kd-shadow);
  overflow: hidden;
  background-color: var(--kd-card-bg);
  font-family: var(--kd-font);
}

/* ===== FRONT ===== */
.kanji-front {
  background: var(--kd-header-bg);
  color: var(--kd-header-text);
  font-size: var(--kd-front-size);
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: var(--kd-front-h);
  border-radius: var(--kd-radius);
  font-weight: var(--kd-kanji-weight);
}

/* ===== BACK ===== */
.kanji-back {
  display: flex;
  flex-direction: column;
  min-height: var(--kd-back-h);
}

.kanji-top {
  background: var(--kd-header-bg);
  color: var(--kd-header-text);
  font-size: var(--kd-back-size);
  text-align: center;
  padding: 24px 0;
  font-weight: var(--kd-kanji-weight);
  flex-shrink: 0;
}

.kanji-meaning {
  background-color: var(--kd-meaning-bg);
  text-align: center;
  padding: 16px;
  font-size: var(--kd-meaning-size);
  font-weight: 500;
  color: var(--kd-text);
  flex-shrink: 0;
  border-bottom: 2px solid var(--kd-border);
}

.kanji-readings {
  display: flex;
  flex: 1;
  min-height: 140px;
}

.reading {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 20px 16px;
  gap: 8px;
  background-color: var(--kd-reading-bg);
}

.reading-left {
  border-right: 2px solid var(--kd-border);
}

.label {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: var(--kd-label);
  font-weight: 600;
  margin-bottom: 4px;
}

.value-ja {
  font-size: var(--kd-ja-size);
  color: var(--kd-text);
  font-weight: 400;
  line-height: 1.3;
  text-align: center;
}

.value-romaji {
  font-size: var(--kd-romaji-size);
  color: var(--kd-muted);
  font-style: italic;
  margin-top: 2px;
  text-align: center;
}

.kanji-mnemonic {
  background: var(--kd-mn-bg);
  border-top: 2px solid var(--kd-mn-border);
  padding: 16px 20px;
  flex-shrink: 0;
}

.mnemonic-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--kd-mn-accent);
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.mnemonic-text {
  font-size: var(--kd-mn-size);
  line-height: 1.6;
  color: var(--kd-muted);
  text-align: center;
}

/* ===== RESPONSIVE =====
   Sizes from the theme are for tablet / desktop; phones scale them down. */

/* Phones */
@media (max-width: 480px) {
  .kanji-front { font-size: calc(var(--kd-front-size) * 0.8); }
  .kanji-top { font-size: calc(var(--kd-back-size) * 0.8); padding: 20px 0; }
  .kanji-meaning { font-size: calc(var(--kd-meaning-size) * 0.9); padding: 14px; }
  .value-ja { font-size: calc(var(--kd-ja-size) * 0.85); }
  .value-romaji { font-size: calc(var(--kd-romaji-size) * 0.875); }
  .mnemonic-text { font-size: calc(var(--kd-mn-size) * 0.93); }
  .reading { padding: 16px 10px; }
}

/* Phones in landscape: little height, so keep the back compact */
@media (max-height: 500px) and (orientation: landscape) {
  .kanji-top { padding: 12px 0; }
  .kanji-meaning { padding: 10px; }
  .reading { padding: 12px 16px; }
  .kanji-mnemonic { padding: 10px 16px; }
}
""".strip()


PRESETS: dict[str, DeckTheme] = {
    "Sakura (default)": DeckTheme(),
    "Matcha": DeckTheme(
        primary_color="#5b8c3a",
        secondary_color="#3f6b24",
        meaning_background="#f2f6ee",
        reading_background="#fafcf8",
        border_color="#dbe5d2",
        mnemonic_background="#f6f3e6",
        mnemonic_border="#d9c88a",
        mnemonic_accent="#8a6d1f",
    ),
    "Indigo": DeckTheme(
        primary_color="#3949ab",
        secondary_color="#1a237e",
        meaning_background="#eef0fa",
        reading_background="#f8f9fd",
        border_color="#d6daf0",
    ),
    "Sumi (dark)": DeckTheme(
        primary_color="#2b2b2b",
        secondary_color="#111111",
        header_text_color="#f5f5f5",
        card_background="#1c1c1c",
        meaning_background="#242424",
        reading_background="#1c1c1c",
        border_color="#333333",
        text_color="#eeeeee",
        muted_color="#aaaaaa",
        label_color="#888888",
        mnemonic_background="#2a2416",
        mnemonic_border="#6b5520",
        mnemonic_accent="#e0b04a",
    ),
    "Minimal": DeckTheme(
        primary_color="#ffffff",
        use_gradient=False,
        header_text_color="#222222",
        meaning_background="#ffffff",
        reading_background="#ffffff",
        border_color="#eeeeee",
        mnemonic_background="#ffffff",
        mnemonic_border="#eeeeee",
        mnemonic_accent="#999999",
        show_shadow=False,
        border_radius=8,
        kanji_weight=400,
    ),
}


# ---------------------------------------------------------------------- #
# User presets (saved from the UI)
# ---------------------------------------------------------------------- #
def themes_dir() -> Path:
    """Where user presets live: $KANJIDECK_THEMES_DIR or ~/.kanjideck/themes."""
    return Path(os.environ.get("KANJIDECK_THEMES_DIR") or Path.home() / ".kanjideck" / "themes").expanduser()


def _slug(name: str) -> str:
    slug = re.sub(r"[^\w\-]+", "-", name.strip().lower(), flags=re.UNICODE).strip("-")
    return slug[:60] or "preset"


def list_user_presets() -> dict[str, DeckTheme]:
    presets: dict[str, DeckTheme] = {}
    folder = themes_dir()
    if not folder.is_dir():
        return presets
    for file in sorted(folder.glob("*.json")):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            name = data.get("name") or file.stem
            presets[name] = DeckTheme.load(file)
        except Exception as e:  # skip broken files, don't break the UI
            print(f"Skipping invalid preset {file}: {e}")
    return presets


def save_user_preset(name: str, theme: DeckTheme) -> Path:
    name = name.strip()
    if not name or len(name) > 60:
        raise ValueError("Preset name must be 1–60 characters")
    if name in PRESETS:
        raise ValueError(f"'{name}' is a built-in preset; choose another name")
    folder = themes_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{_slug(name)}.json"
    path.write_text(json.dumps({"name": name, "theme": theme.model_dump()}, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def delete_user_preset(name: str) -> bool:
    folder = themes_dir()
    for file in folder.glob("*.json") if folder.is_dir() else []:
        try:
            stored = json.loads(file.read_text(encoding="utf-8")).get("name") or file.stem
        except Exception:
            stored = file.stem
        if stored == name:
            file.unlink()
            return True
    return False


def resolve_theme(theme: "DeckTheme | dict | str | os.PathLike | None") -> DeckTheme:
    """Accept a DeckTheme, a dict, a JSON file path or a preset name."""
    if theme is None:
        return DeckTheme()
    if isinstance(theme, DeckTheme):
        return theme
    if isinstance(theme, dict):
        return DeckTheme.model_validate(theme)
    if Path(theme).expanduser().is_file():
        return DeckTheme.load(Path(theme).expanduser())
    if isinstance(theme, str):
        if theme in PRESETS:
            return PRESETS[theme]
        user = list_user_presets()
        if theme in user:
            return user[theme]
    raise ValueError(f"Theme not found: {theme!r} (not a file, built-in or saved preset)")
