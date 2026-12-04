
import os
import random
from kanjideck_generator.utils.api import KanjiApi
from kanjideck_generator.utils.processing import Preprocessing
from kanjideck_generator.helper.classes import LevelType
import genanki
import pandas as pd
from kanjideck_generator.config.config import Config
from kanjideck_generator.config.template import DeckTemplate
from kanjideck_generator.config.theme import DeckTheme, resolve_theme
from kanjideck_generator.utils.csv_loader import load_kanji_csv

class KanjiDeck(KanjiApi, Preprocessing):
    def __init__(self, theme: DeckTheme | dict | str | os.PathLike | None = None,
                 api_key: str | None = None):
        """
        theme: a DeckTheme, a dict of theme settings, a path to a theme JSON
        file, or the name of a preset (built-in or saved from `kanjideck-ui`).
        None = default look.

        api_key: your own Kanjilive (RapidAPI) key. Optional if it is set in the
        RAPID_API_KEY environment variable / .env file or saved from
        `kanjideck-ui`. Not needed for decks built from your own CSV file.
        """
        super().__init__(api_key=api_key)
        self.data_keys = Config.DATA_KEYS

        theme = resolve_theme(theme)
        self.theme = theme

        self.front_html = DeckTemplate.FRONT_TEMPLATE
        self.back_html = DeckTemplate.BACK_TEMPLATE
        self.styling_css = theme.to_css()
        self.result_dir = Config.RESULT_DIR
    
    def generate_deck_data(self, level_type:LevelType, level, keys:dict):
        if level_type == LevelType.JLPT:
            grades = self.jlpt_to_grade(level)
        else:
            grades = [level]

        # JLPT levels with no school grade (N1) = kanji without a grade.
        grade_values = [int(g) for g in grades] if grades else [None]

        response = self.get_all_kanji_details()
        if response.status_code != 200:
            raise RuntimeError(f"Kanji API request failed: HTTP {response.status_code}")
        all_kanji = response.json()
        if not isinstance(all_kanji, list):
            raise RuntimeError("Unexpected Kanji API response format")

        list_extracted_kanji = []
        for grade in grade_values:
            filtered_kanji = self.filter_kanji_list(kanji_list=all_kanji, key='grade', value=grade)
            for kanji in filtered_kanji:
                list_extracted_kanji.append(self.extract_values(data=kanji, keys=keys))

        return list_extracted_kanji
                                    
    def load_template(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            return f.read()

    def generate_deck(self, output_filename: str, level_type: LevelType, level: str,):
        level_type = LevelType(level_type)
        data_deck = self.generate_deck_data(level_type=level_type, level=level, keys=self.data_keys)
        label = f"{level_type.value.capitalize()} - {str(level).capitalize()}"
        output_file = self.write_deck(
            data_deck,
            deck_name=f'Kanji Deck - {label}',
            model_label=str(level),
            output_filename=output_filename,
        )
        print(f"Success Generated Deck {level_type.value.capitalize()} : {str(level).capitalize()} - (Kanji Count: {len(data_deck)}) - Output: {output_file}")
        return output_file, len(data_deck)

    # ------------------------------------------------------------------ #
    # CSV
    # ------------------------------------------------------------------ #
    def load_csv(self, csv_file, fill_from_api: bool = False):
        """
        Read kanji rows from a CSV (path or file-like object).

        Header columns (case-insensitive): kanji, meaning, kunyomi_ja, kunyomi,
        onyomi_ja, onyomi, mnemonic. Only `kanji` is required. Empty cells are
        filled from the Kanjilive API only when fill_from_api is True (off by
        default: a CSV is meant for your own kanji list and data).

        Returns (rows, report) where report has `not_found` (kanji the API
        doesn't know), `duplicates` (skipped repeated kanji) and `api_error`.
        """
        fields = list(self.data_keys.values())
        rows, report = load_kanji_csv(csv_file, fields)

        if fill_from_api and any(not row.get(f) for row in rows for f in fields):
            try:
                api_rows = self.fetch_kanji_index()
            except Exception as e:  # offline etc.: keep CSV values as they are
                report["api_error"] = str(e)
                api_rows = {}
            for row in rows:
                api_row = api_rows.get(row["kanji"])
                if api_row is None:
                    if api_rows:
                        report["not_found"].append(row["kanji"])
                    continue
                for f in fields:
                    if not row.get(f) and api_row.get(f):
                        row[f] = api_row[f]
        return rows, report

    def fetch_kanji_index(self) -> dict:
        """All Kanjilive kanji as {character: extracted fields}."""
        response = self.get_all_kanji_details()
        if response.status_code != 200:
            raise RuntimeError(f"Kanji API request failed: HTTP {response.status_code}")
        index = {}
        for item in response.json():
            data = self.extract_values(data=item, keys=self.data_keys)
            if data.get("kanji"):
                index[data["kanji"]] = data
        return index

    def generate_deck_from_csv(self, csv_file, output_filename: str, deck_name: str | None = None,
                               fill_from_api: bool = False):
        """Build a deck from a CSV file. Returns (output_file, kanji_count)."""
        rows, report = self.load_csv(csv_file, fill_from_api=fill_from_api)
        if not rows:
            raise ValueError("CSV contains no kanji rows")
        if deck_name is None:
            deck_name = os.path.splitext(os.path.basename(str(getattr(csv_file, "name", csv_file))))[0]
            deck_name = f"Kanji Deck - {deck_name}" if deck_name and len(deck_name) < 100 else "Kanji Deck - Custom"
        output_file = self.write_deck(rows, deck_name=deck_name, model_label="Custom", output_filename=output_filename)
        if report["duplicates"]:
            print(f"Skipped duplicate kanji: {''.join(report['duplicates'])}")
        if report["not_found"]:
            print(f"Not found in Kanjilive (kept CSV values only): {''.join(report['not_found'])}")
        if report["api_error"]:
            print(f"Kanjilive API unavailable, used CSV values only: {report['api_error']}")
        print(f"Success Generated Deck {deck_name} - (Kanji Count: {len(rows)}) - Output: {output_file}")
        return output_file, len(rows)

    # ------------------------------------------------------------------ #
    def write_deck(self, data_deck: list[dict], deck_name: str, model_label: str, output_filename: str) -> str:
        MODEL_ID = random.randint(1000000000, 9999999999)
        DECK_ID = random.randint(1000000000, 9999999999)

        kanji_model = genanki.Model(
            MODEL_ID,
            f'Kanji Model Enhanced {model_label}',
            fields=[{'name': field} for field in self.data_keys.values()],
            templates=[
                {
                    'name': f'Kanji Card {model_label}',
                    'qfmt': self.front_html,
                    'afmt': self.back_html,
                },
            ],
            css=self.styling_css
        )
        kanji_deck = genanki.Deck(DECK_ID, deck_name)

        for data in data_deck:
            data_fields = []
            for field in self.data_keys.values():
                value = data.get(field)
                data_fields.append('' if value is None else str(value))
            note = genanki.Note(
                model=kanji_model,
                fields=data_fields,
                guid=f"{MODEL_ID}-{data_fields[0]}"
            )
            kanji_deck.add_note(note)

        if not os.path.isdir(self.result_dir):
            os.makedirs(self.result_dir)

        output_file = os.path.join(self.result_dir, output_filename)
        genanki.Package(kanji_deck).write_to_file(output_file)
        return output_file
