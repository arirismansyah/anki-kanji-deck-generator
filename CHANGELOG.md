# Changelog

## 0.2.0

### ⚠️ Breaking
- **The package no longer includes a Kanjilive API key.** JLPT and grade decks need your own free key from RapidAPI. Provide it with `KanjiDeck(api_key=...)`, the `RAPID_API_KEY` environment variable or `.env` file, or **Save & test** in Kanji Deck Studio. Missing or rejected keys raise `ApiKeyError` with step-by-step instructions. Decks from your own CSV file don't need a key. See the README section "Kanjilive API key".

### Added
- **Kanji Deck Studio** (`kanjideck-ui` / `python -m kanjideck_generator.ui`): a local web app with a guided 3-step flow (Style → Kanji → Generate), live front/back preview, sample kanji and Anki night mode. It runs on the Python standard library and works in Chrome, Edge, Firefox and Safari.
- **Card styles** with `DeckTheme`: colors, font, kanji weight, text sizes, corner radius, readings layout, visible sections and custom CSS.
- **Responsive cards**: preview on phone, tablet and desktop (portrait / landscape). Text shrinks on phones, and the card width is capped and centered on big screens (`card_max_width`).
- **Card height settings**: `front_height` and `back_height` as a % of the screen, or `back_auto_height` to fit the content.
- **Presets**: 5 built-in looks (Sakura, Matcha, Indigo, Sumi dark, Minimal) and your own named presets, saved in `~/.kanjideck/themes/` (`KANJIDECK_THEMES_DIR` to override).
- **Style files**: download / load styles as `.json`, and use them with `KanjiDeck(theme="file.json")`.
- **CSV decks**: `KanjiDeck.generate_deck_from_csv()` builds a deck from your own kanji list. It detects comma, semicolon and tab separators and skips duplicates. Optionally, `fill_from_api=True` fills empty cells from Kanjilive.
- Large **custom CSS editor** docked under the preview, with clickable class names.
- **Output folder browser** with search, breadcrumbs and shortcuts.
- `KanjiDeck(theme=...)` accepts a preset name, a JSON file path, a dict or a `DeckTheme`. `DeckTheme` and `PRESETS` are exported from the package.
- `generate_deck()` now returns `(output_path, kanji_count)`.
- Kanji Deck Studio: API key panel with a guided setup, key test, and save / change / remove. Keys are stored in `~/.kanjideck/config.json` (`KANJIDECK_HOME` to override) with owner-only permissions.

### Changed
- On wide screens, cards are now at most 640 px wide and centered (was: full window width). Set `card_max_width` to change it.
- The back of the card now fits its content by default (`back_auto_height=True`).
- Kanji data is fetched once per deck instead of once per school grade.
- A `.env` file is now looked up in the folder you run from (it was searched next to the installed package).
- API requests time out after 60 seconds instead of waiting forever.

### Fixed
- **N5 decks only contained grade 2 kanji** (grade 1 was missing); they now include grades 1 and 2 (240 kanji).
- **N3 decks only contained grade 5 kanji** (grade 4 was missing); they now include grades 4 and 5 (385 kanji).
- **N1 decks contained every kanji twice**; they now have 229 unique kanji.
- Generation crashed (`TypeError ... NoneType`) when a kanji had an empty field such as a missing mnemonic.
- Deck names showed `Leveltype.jlpt` when `level_type` was passed as an enum.

## 0.1.5

- Previous release.
