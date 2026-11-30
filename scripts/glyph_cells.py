"""Generate the optional 3D lyric glyph cache from a local lyric score."""
from pathlib import Path
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wyg_paths import ASSETS, LOCAL
from wyg_lyrics import GLYPH_JOBS, glyph_spec, load_lyrics

FONTS = ASSETS / "fonts"


def cells(word, rows, fontfile):
    S = 40  # px per cell
    font = ImageFont.truetype(os.path.join(FONTS, fontfile), int(rows * S / 0.72))
    asc, desc = font.getmetrics()
    x = 0
    out = []
    W = int(font.getlength(word) + S * (2 + 0.8 * len(word)))
    H = int((asc + desc) * 1.1)
    img = Image.new('L', (W, H), 0)
    idx_img = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(img)
    di = ImageDraw.Draw(idx_img)
    x = S
    for i, ch in enumerate(word):
        dr.text((x, 0), ch, font=font, fill=255)
        di.text((x, 0), ch, font=font, fill=i + 1)
        x += font.getlength(ch) + S * 0.8
    bbox = img.getbbox()
    img = img.crop(bbox)
    idx_img = idx_img.crop(bbox)
    cols = max(1, round(img.width / S))
    rws = max(1, round(img.height / S))
    small = img.resize((cols, rws), Image.BOX)
    for r in range(rws):
        for c in range(cols):
            if small.getpixel((c, r)) > 110:
                # letter index: majority in the cell
                box = idx_img.crop((int(c * img.width / cols), int(r * img.height / rws),
                                    int((c + 1) * img.width / cols), int((r + 1) * img.height / rws)))
                hist = box.histogram()
                li = max(range(1, len(word) + 1), key=lambda k: hist[k]) - 1
                out.append([c, rws - 1 - r, li])
    return {'w': cols, 'h': rws, 'cells': out}


def main():
    lyrics = load_lyrics()
    if lyrics is None:
        raise FileNotFoundError(LOCAL / "lyrics.json")
    data = {}
    for line in GLYPH_JOBS:
        word, rows, font = glyph_spec(lyrics, line)
        data[f"{word}@{rows}@{font}"] = cells(word, rows, font)
    (LOCAL / "glyph_cells.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
