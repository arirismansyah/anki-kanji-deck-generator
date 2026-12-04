# Anki Kanji Deck Generator

[![PyPI](https://img.shields.io/pypi/v/anki-kanji-deck-generator)](https://pypi.org/project/anki-kanji-deck-generator/)
[![Python](https://img.shields.io/pypi/pyversions/anki-kanji-deck-generator)](https://pypi.org/project/anki-kanji-deck-generator/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Generate **Anki flashcard decks (`.apkg`) for Japanese kanji**: every JLPT level (N5–N1), every Kyōiku school grade (1–6), or **your own kanji list from a CSV file**, with card styles you design yourself in a visual editor.

<img src="https://raw.githubusercontent.com/arirismansyah/anki-kanji-deck-generator/master/docs/images/studio.png" alt="Kanji Deck Studio: card designer with live preview" width="100%">

## ✨ Features

* **Ready-made decks**: JLPT N5–N1 and Kyōiku grades 1–6, with data from the [Kanjilive API](https://kanjialive.com/).
* **Your own kanji list**: build a deck from a CSV file with your own meanings, readings and mnemonics.
* **Kanji Deck Studio** (`kanjideck-ui`): a local web app that guides you through 3 steps (**Style → Kanji → Generate**) with a live preview of the front and back of the card.
* **Responsive cards**: preview them on phone, tablet and desktop. Text shrinks on phones, the card width is capped on big screens, and heights are a % of the screen.
* **Presets & style files**: 5 built-in looks (Sakura, Matcha, Indigo, Sumi dark, Minimal), your own saved presets, and `.json` style files to back up or share.
* **Full control**: colors, fonts, text sizes, card width & height, layout, visible sections, plus a custom CSS editor.
* **Simple Python API**: `KanjiDeck(theme=...).generate_deck(...)` / `.generate_deck_from_csv(...)`.
* **No extra dependencies for the UI**: it runs on Python's standard library, in Chrome, Edge, Firefox and Safari.

---

## 🛠️ Requirements

* **Python 3.11** or newer
* For JLPT / grade decks: internet access and **your own free Kanjilive API key** ([how to get one](#-kanjilive-api-key)). Decks from your own CSV file need neither.

## 🚀 Installation

```bash
pip install anki-kanji-deck-generator
```

---

## 🔑 Kanjilive API key

JLPT and school-grade decks get their kanji from the [Kanji alive](https://kanjialive.com/) API on RapidAPI. **The package does not include an API key**: each user creates their own (once):

1. Create a free account at [rapidapi.com](https://rapidapi.com).
2. Open the [Kanji alive API page](https://rapidapi.com/KanjiAlive/api/learn-to-read-and-write-japanese-kanji) and click **Subscribe**.
3. Copy your **X-RapidAPI-Key** from the code examples on that page.
4. Give it to the package in **one** of these ways (first match wins):

| Where | How |
|---|---|
| Python | `KanjiDeck(api_key="your-key")` |
| Environment variable | `export RAPID_API_KEY=your-key` (macOS / Linux) or `setx RAPID_API_KEY your-key` (Windows) |
| `.env` file | `RAPID_API_KEY=your-key` in a `.env` file in the folder you run from |
| Kanji Deck Studio | Step 2 **Kanji** → paste the key → **Save & test** (stored in `~/.kanjideck/config.json`, readable only by you) |

If the key is missing or rejected, you get a clear error with these steps instead of a crash. **Decks from your own CSV file work without a key.**

> Keep your key private: don't commit it to git or paste it into shared code.

---

## 🎨 Quick start: Kanji Deck Studio (no code)

```bash
kanjideck-ui
```

Your browser opens `http://127.0.0.1:8765/`. A short guide appears on the first visit (open it again with the **?** button).

### Step 1: Style

* Pick a **preset**, then adjust colors, font, kanji weight and text sizes.
* **Layout**: readings side by side or stacked, corner radius, **max width**, **front height**, **back height** (or *auto* to fit the content), and which sections to show (meaning, romaji, mnemonic, gradient, shadow).
* **Preview** on **Phone / Tablet / Desktop** in portrait or landscape at real screen sizes, with sample kanji and Anki night mode.
* **Custom CSS**: click **⤢ Open editor** for a large editor docked under the preview. Click a class name to insert a rule; the preview updates live.
* **+ Save current** stores the style as a named preset. **Download .json / Load .json** saves the style as a file you can back up, share, or use from Python.

### Step 2: Kanji

* **JLPT**: N5, N4, N3, N2 or N1
* **School grade**: Kyōiku grade 1–6
* **CSV file**: your own kanji list (see [CSV format](#-decks-from-your-own-kanji-list-csv))
* For JLPT / grade, the **Kanjilive API key** panel walks you through getting a key, then tests and saves it. Once it's set you'll see **✓ Key ready**.

### Step 3: Generate

* Click **Browse…** to choose the output folder. You can search folders, type a path, or use the Home / Desktop / Documents / Downloads shortcuts.
* Click **Generate .apkg**, then import the file in Anki: **File → Import** (on phones, open it with AnkiDroid / AnkiMobile).

**Options**

```bash
kanjideck-ui --port 9000        # use another port
kanjideck-ui --no-browser       # don't open a browser tab
python -m kanjideck_generator.ui  # same as kanjideck-ui
```

Saved presets are stored in `~/.kanjideck/themes/` and a key saved in the Studio in `~/.kanjideck/config.json`. To use other folders, set `KANJIDECK_THEMES_DIR` (presets) or `KANJIDECK_HOME` (instead of `~/.kanjideck`).

---

## 💡 Python API

### Generate JLPT / grade decks

```python
from kanjideck_generator import KanjiDeck

generator = KanjiDeck()                  # default "Sakura" style, key from RAPID_API_KEY / .env / Studio
# generator = KanjiDeck(api_key="your-key")  # or pass your key directly

# JLPT levels: 'n5', 'n4', 'n3', 'n2', 'n1'
generator.generate_deck(level_type='jlpt', level='n5', output_filename='jlpt_n5_deck.apkg')

# Kyōiku grades: 1–6
generator.generate_deck(level_type='grade', level=1, output_filename='grade_1_deck.apkg')
```

`generate_deck` returns `(output_path, kanji_count)`. Files are written to `generator.result_dir` (default `../result`, relative to where you run the script). Change it with:

```python
generator.result_dir = "decks"
```

<details>
<summary>Generate every deck at once</summary>

```python
from kanjideck_generator import KanjiDeck

generator = KanjiDeck(theme="Indigo")

for level in ["n5", "n4", "n3", "n2", "n1"]:
    generator.generate_deck(level_type="jlpt", level=level, output_filename=f"jlpt_{level}_deck.apkg")

for grade in range(1, 7):
    generator.generate_deck(level_type="grade", level=grade, output_filename=f"grade_{grade}_deck.apkg")
```
</details>

| Level | Kyōiku grades included | Kanji |
|---|---|---|
| N5 | 1, 2 | 240 |
| N4 | 3 | 200 |
| N3 | 4, 5 | 385 |
| N2 | 6 | 181 |
| N1 | kanji without a school grade | 229 |

*JLPT levels are approximated from Kyōiku grades; counts are from the Kanjilive data at the time of writing.*

### Use a style

`theme` accepts a **preset name** (built-in or saved in the Studio), a **`.json` style file**, a **dict**, or a **`DeckTheme`**:

```python
from kanjideck_generator import KanjiDeck, DeckTheme

KanjiDeck(theme="Matcha")                 # built-in preset
KanjiDeck(theme="My Blue Style")          # preset saved with "+ Save current"
KanjiDeck(theme="my-style.json")          # file from "Download .json"
KanjiDeck(theme={"primary_color": "#3949ab", "show_romaji": False})

theme = DeckTheme(
    primary_color="#3949ab",
    secondary_color="#1a237e",
    front_kanji_size=100,
    card_max_width=600,
    front_height=50,
    back_auto_height=True,
)
theme.save("indigo-big.json")             # load later with DeckTheme.load(...)
KanjiDeck(theme=theme)
```

<details>
<summary>All <code>DeckTheme</code> settings</summary>

| Setting | Default | Description |
|---|---|---|
| `primary_color`, `secondary_color` | `#f500a1`, `#d4008a` | Header color and gradient end |
| `use_gradient` | `True` | Gradient or solid header |
| `header_text_color` | `#ffffff` | Kanji color on the header |
| `card_background`, `meaning_background`, `reading_background`, `border_color` | white / light greys | Surfaces and dividers |
| `text_color`, `muted_color`, `label_color` | greys | Main text, romaji, labels |
| `mnemonic_background`, `mnemonic_border`, `mnemonic_accent` | yellows | Mnemonic box |
| `font_family` | Hiragino Sans, Yu Gothic, Meiryo | Any CSS font stack |
| `kanji_weight` | `300` | 100–900 |
| `front_kanji_size`, `back_kanji_size` | `80`, `64` | px (tablet / desktop) |
| `meaning_size`, `reading_ja_size`, `romaji_size`, `mnemonic_size` | `20`, `28`, `16`, `15` | px (tablet / desktop) |
| `border_radius` | `16` | Corner radius, px |
| `card_max_width` | `640` | Max card width on big screens, px |
| `front_height` | `60` | Front height, % of screen height |
| `back_height`, `back_auto_height` | `60`, `True` | Back height in %, or fit the content |
| `readings_layout` | `"side"` | `"side"` or `"stacked"` |
| `show_meaning`, `show_romaji`, `show_mnemonic`, `show_shadow` | `True` | Toggle sections |
| `custom_css` | `""` | Extra CSS added at the end |

Colors must be `#rrggbb`. Text sizes apply to tablet / desktop; on phones (≤ 480 px wide) they shrink by about 15–20% automatically.
</details>

### 📏 Recommended sizes for Anki

| | Phone (AnkiDroid / AnkiMobile) | Tablet | Desktop (Anki) |
|---|---|---|---|
| Card width | full width | 560–700 px | **560–700 px**, centered |
| Front height | 50–60% of screen | 50–60% | 50–60% |
| Back | fits one screen (no scrolling) | fit content | fit content |

Comfortable text sizes: front kanji **80–120**, back kanji **56–72**, kana **24–32**, meaning **18–22**, romaji / mnemonic **14–16**. The defaults are within these ranges.

---

## 📄 Decks from your own kanji list (CSV)

If you have your own kanji list, the deck is built from **your CSV data, not from the Kanjilive API**, so you can write your own meanings, readings and mnemonics. Only the `kanji` column is required:

```csv
kanji,meaning,kunyomi_ja,kunyomi,onyomi_ja,onyomi,mnemonic
日,"day, sun",ひ,hi,ニチ,nichi,A window with the sun shining through it.
水,water,みず,mizu,スイ,sui,
```

| Column | Content |
|---|---|
| `kanji` | The character (**required**) |
| `meaning` | English meaning(s) |
| `kunyomi_ja` / `kunyomi` | Kun'yomi in kana / romaji |
| `onyomi_ja` / `onyomi` | On'yomi in kana / romaji |
| `mnemonic` | Memory hint |

* Comma, semicolon and tab separators (e.g. Excel exports, UTF-8 with BOM) are detected automatically.
* Column names are case-insensitive; unknown columns are ignored. Repeated kanji are skipped.
* Download a template from the Studio (**Kanji → CSV file → Download CSV template**).

```python
from kanjideck_generator import KanjiDeck

generator = KanjiDeck(theme="Matcha")
generator.generate_deck_from_csv("my_kanji.csv", output_filename="my_deck.apkg",
                                 deck_name="My Kanji")

# Optional: fill empty cells from Kanjilive (needs internet and your API key)
generator.generate_deck_from_csv("my_kanji.csv", output_filename="my_deck.apkg", fill_from_api=True)
```

---

## 📸 Screenshots

Generated cards in the AnkiDroid mobile app. The front shows the kanji; the back shows meaning, readings and the mnemonic hint.

<img src="https://raw.githubusercontent.com/arirismansyah/anki-kanji-deck-generator/master/src/kanjideck_generator/media/front.jpeg" height="500" alt="Front of the card">
<img src="https://raw.githubusercontent.com/arirismansyah/anki-kanji-deck-generator/master/src/kanjideck_generator/media/back.jpeg" height="500" alt="Back of the card">

---

## ❓ FAQ

**Will importing a new version of a deck update my existing cards?**
Each generated deck gets new IDs, so Anki imports it as a separate deck and note type. Your review history in older decks is not changed.

**"No Kanjilive API key found" or "Your Kanjilive API key was rejected"**
Follow the [API key steps](#-kanjilive-api-key). "Rejected" means the key is wrong, or your RapidAPI account isn't subscribed to the Kanji alive API yet.

**The Studio says the port is in use.**
Run `kanjideck-ui --port 9000` (any free port).

**Is the Studio reachable from other computers?**
No. It listens on `127.0.0.1` only and rejects requests from other websites.

**Where is my style saved?**
The current style is remembered by your browser. Named presets go to `~/.kanjideck/themes/`, and **Download .json** gives you a portable file.

---

## 📦 Dependencies

* [`genanki`](https://github.com/kerrickstaley/genanki): builds the `.apkg` decks
* `requests`: fetches kanji data from the Kanjilive API
* `pandas`: data handling
* `pydantic`: validates styles and data
* `dotenv`: optional configuration via `.env` (`RAPID_API_KEY`, `RAPID_API_HOST`)

## 🤝 Credits

* **[Kanji alive](https://kanjialive.com/)** and the Kanjialive API: kanji data, meanings, readings and mnemonic hints
* **[genanki](https://github.com/kerrickstaley/genanki)**: deck construction

## 📝 Changelog

See [CHANGELOG.md](https://github.com/arirismansyah/anki-kanji-deck-generator/blob/master/CHANGELOG.md).

## 📄 License

This project is licensed under the **MIT License**. See [LICENSE](https://github.com/arirismansyah/anki-kanji-deck-generator/blob/master/LICENSE).
