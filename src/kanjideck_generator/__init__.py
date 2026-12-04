"""
Anki Kanji Deck Generator
Generate Anki flashcard decks for JLPT & Kyōiku kanji (or your own CSV list)
with customizable, responsive card styles and a visual designer (`kanjideck-ui`).
"""

from .config.theme import PRESETS, DeckTheme
from .main import KanjiDeck

__version__ = "0.2.0"
__all__ = ["KanjiDeck", "DeckTheme", "PRESETS"]
