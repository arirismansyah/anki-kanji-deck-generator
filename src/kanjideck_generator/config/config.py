import os
from dotenv import load_dotenv, find_dotenv

# Look for a .env file in the folder the user runs from (not in site-packages).
load_dotenv(find_dotenv(usecwd=True))


class Config():
    RAPID_API_HOST = os.getenv(
        'RAPID_API_HOST', 'kanjialive-api.p.rapidapi.com')
    # No key is bundled: see kanjideck_generator.config.api_key for how users provide theirs.
    DATA_KEYS = {
        'kanji.character': 'kanji',
        'meaning': 'meaning',
        'kunyomi_ja': 'kunyomi_ja',
        'kunyomi': 'kunyomi',
        'onyomi_ja': 'onyomi_ja',
        'onyomi': 'onyomi',
        'mn_hint': 'mnemonic',
    }
    RESULT_DIR = '../result'
