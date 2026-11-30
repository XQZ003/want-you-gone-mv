"""Optional lyric text and the project's audio synchronization data."""
from functools import lru_cache
import json

from wyg_paths import LOCAL, ROOT
from wyg_lyrics import glyph_spec, load_lyrics

LYR = load_lyrics()
DRUMS = json.loads((ROOT / "analysis/drums.json").read_text(encoding="utf-8"))
TIMING = json.loads((ROOT / "analysis/lyric_timing.json").read_text(encoding="utf-8"))
WORD_BEATS = TIMING["words"]
LETTER_BEATS = TIMING["letters"]


def lyrics_enabled():
    return LYR is not None


def line(n):
    return LYR[n - 1]


def words(n):
    if LYR is None:
        return [], WORD_BEATS[n - 1]
    items = line(n)["words"]
    return [word["text"] for word in items], [word["b"] for word in items]


@lru_cache(maxsize=1)
def _glyph_data():
    return json.loads((LOCAL / "glyph_cells.json").read_text(encoding="utf-8"))


def glyph_cells(line_number):
    word, rows, font = glyph_spec(LYR, line_number)
    return _glyph_data()[f"{word}@{rows}@{font}"]


def kicks(b0, b1):
    return [b for b in DRUMS["kick"] if b0 <= b < b1]


def snares(b0, b1):
    return [b for b in DRUMS["snare"] if b0 <= b < b1]


def hats(b0, b1):
    return [b for b in DRUMS["hat"] if b0 <= b < b1]
