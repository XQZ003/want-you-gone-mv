"""v16: put segment samples together into one review reel, each segment led by a short title card.

python versions/v16/reel.py OUT.mp4 SMALL.mp4 SPEC.json
SPEC.json: [{"clip": "previews/v16/samples/w2_freedom_board_r2.mp4", "title": "...", "note": "..."}, ...]
Every clip is brought to 960x540, 30 fps, AAC 48 kHz; a card is 1.6 s of silence. SMALL is the same reel at about
2 Mbit/s (phones receive files up to ~30 MiB).
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
from wyg_paths import ASSETS, FFMPEG as FF, ROOT
import json
import os
from pathlib import Path
import subprocess
import sys


W, H, FPS = 960, 540, 30


def card(png, title, note):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (W, H), (10, 10, 12))
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(str(ASSETS / 'fonts' / 'NotoSansSC-Bold.otf'), 40)
    f2 = ImageFont.truetype(str(ASSETS / 'fonts' / 'NotoSansSC-Medium.otf'), 24)
    d.text((W / 2, H / 2 - 30), title, font=f1, fill=(240, 236, 226), anchor='mm')
    y = H / 2 + 26
    for line in note.split('\n'):
        d.text((W / 2, y), line, font=f2, fill=(170, 170, 176), anchor='mm')
        y += 34
    im.save(png)


def run(args):
    subprocess.run([FF, '-y', '-v', 'error'] + args, check=True)


def main():
    out, small, spec = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3], encoding='utf-8'))
    tmp = Path(out).resolve().with_suffix('.parts')
    tmp.mkdir(exist_ok=True)
    parts = []
    norm = ['-vf', f'scale={W}:{H},fps={FPS},format=yuv420p', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']
    for i, s in enumerate(spec):
        png = tmp / f'card{i}.png'
        card(png, s['title'], s.get('note', ''))
        c = tmp / f'card{i}.mp4'
        run(['-loop', '1', '-t', '1.6', '-i', str(png), '-f', 'lavfi', '-t', '1.6', '-i', 'anullsrc=r=48000:cl=stereo'] + norm +
            ['-shortest', str(c)])
        v = tmp / f'clip{i}.mp4'
        run(['-i', str(ROOT / s['clip'])] + norm + [str(v)])
        parts += [c, v]
    lst = tmp / 'list.txt'
    lst.write_text(''.join(f"file '{p.as_posix()}'\n" for p in parts), encoding='utf-8')
    run(['-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', out])
    run(['-i', out, '-vf', 'scale=854:480', '-c:v', 'libx264', '-b:v', '2000k', '-maxrate', '2400k', '-bufsize', '4000k',
         '-preset', 'medium', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', small])
    print('reel', out, small, flush=True)


if __name__ == '__main__':
    main()
