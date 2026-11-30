"""Optional lyric score and glyph specifications used by the 3D lyric effects."""
from functools import lru_cache
import json

from wyg_paths import LOCAL

GLYPH_JOBS = {
    8: (3, 11, "InterDisplay-Bold.ttf"),
    11: (5, 11, "InterDisplay-Bold.ttf"),
    34: (5, 11, "InterDisplay-Bold.ttf"),
}


@lru_cache(maxsize=1)
def load_lyrics():
    path = LOCAL / "lyrics.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else None


def glyph_spec(score, line_number):
    index, rows, font = GLYPH_JOBS[line_number]
    text = score[line_number - 1]["words"][index]["text"]
    word = "".join(char for char in text if char.isalpha()).upper()
    return word, rows, font
