"""v16 segment samples with the film's sound: render a beat range of the v16 build, finish it with the v16 picture post
(grade, film print, letterbox, the 2D lyric layer) and lay the film's own mix under it.

python versions/v16/sample.py NAME B0 B1 SETS [--pct 67] [--samples 16] [--frames-dir DIR]
  -> renders/v16/samples/NAME/f####.png, previews/v16/samples/NAME.mp4
The mix (scripts/mix_v14.py) is made once into renders/v16/samples/mix.wav. Frames already on disk are reused.
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
from wyg_paths import BLENDER, FFMPEG as FF, RENDERS, ROOT
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = ROOT / 'versions' / 'v16'

sys.path.insert(0, str(ROOT / 'scripts'))
F0, FPB, FPS = 14, 18, 30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('b0', type=float)
    ap.add_argument('b1', type=float)
    ap.add_argument('sets')
    ap.add_argument('--pct', type=int, default=67)
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--frames-dir', default='', help='use frames already rendered here (no Blender run)')
    a = ap.parse_args()
    fr_dir = Path(a.frames_dir) if a.frames_dir else RENDERS / 'v16' / 'samples' / a.name
    fr_dir.mkdir(parents=True, exist_ok=True)
    f0, f1 = int(round(F0 + FPB * a.b0)), int(round(F0 + FPB * a.b1))
    if not a.frames_dir and not all((fr_dir / f'f{f:04d}.png').is_file() for f in range(f0, f1 + 1)):
        env = {**os.environ, 'PYTHONUTF8': '1', 'WYG_ART': '1'}
        with open(fr_dir / 'build.log', 'w', encoding='utf-8') as log:
            subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'build.py'), '--',
                            '--sets', a.sets, '--frames', f'{f0}:{f1}', '--prune', '--pct', str(a.pct), '--samples', str(a.samples),
                            '--out', str(fr_dir)], stdout=log, stderr=subprocess.STDOUT, env=env, check=True)
    mix = RENDERS / 'v16' / 'samples' / 'mix.wav'
    if not mix.is_file():
        from mix_v14 import mix_audio
        mix_audio(mix, root=ROOT)
    import cv2
    import numpy as np
    from post_v16 import Post
    first = cv2.imread(str(fr_dir / f'f{f0:04d}.png'))
    H, W = first.shape[:2]
    post = Post(H, W, review=False)
    out = RENDERS / 'previews' / 'v16' / 'samples' / f'{a.name}.mp4'
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.video.mp4')
    enc = subprocess.Popen([FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-video_size', f'{W}x{H}', '-framerate', str(FPS),
                            '-i', 'pipe:0', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                            '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', str(tmp)], stdin=subprocess.PIPE)
    for f in range(f0, f1 + 1):
        img = cv2.imread(str(fr_dir / f'f{f:04d}.png'))
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        res = post.process(rgb, f)
        enc.stdin.write((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError('encode failed')
    t0, dur = f0 / FPS, (f1 - f0 + 1) / FPS
    subprocess.run([FF, '-y', '-v', 'error', '-i', str(tmp), '-ss', f'{t0:.4f}', '-t', f'{dur:.4f}', '-i', str(mix), '-map', '0:v',
                    '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', str(out)], check=True)
    tmp.unlink()
    print('sample', out, f'{f1 - f0 + 1} frames', f'{W}x{H}', flush=True)


if __name__ == '__main__':
    main()
