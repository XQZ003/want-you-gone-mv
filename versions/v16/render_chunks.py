"""v16: scripts/render_chunks.py pointed at versions/v16/build.py (v16 -> v15 -> v14 -> blender/wyg), whole film 0:4550."""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
from wyg_paths import BLENDER as BL, RENDERS, ROOT
"""Render the whole film in pruned chunks (each Blender process builds everything, deletes sets that
are not visible in its frame range, renders the range). Existing frames are skipped (resumable).

python render_chunks.py <out_dir> [--pct 40] [--samples 8] [--chunk 288] [--jobs 2] [--frames 0:4529] [--noblur] [--res4k]
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor


ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--pct', type=int, default=40)
ap.add_argument('--samples', type=int, default=8)
ap.add_argument('--chunk', type=int, default=288)
ap.add_argument('--jobs', type=int, default=2)
ap.add_argument('--frames', default='0:4550')
ap.add_argument('--noblur', action='store_true')
ap.add_argument('--res4k', action='store_true')
ap.add_argument('--step', type=int, default=1, help='preview: every Nth frame (use a chunk size that is a multiple of it)')
a = ap.parse_args()
a.out = str(RENDERS / a.out)
os.makedirs(a.out, exist_ok=True)
f0, f1 = [int(x) for x in a.frames.split(':')]
chunks = [(s, min(f1, s + a.chunk - 1)) for s in range(f0, f1 + 1, a.chunk)]


def todo(c):
    return [f for f in range(c[0], c[1] + 1, a.step) if not os.path.exists(os.path.join(a.out, f'f{f:04d}.png'))]


def run(c):
    if not todo(c):
        return c, 0.0, 'skip'
    t = time.time()
    log = os.path.join(a.out, f'log_{c[0]:04d}.txt')
    cmd = [BL, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(ROOT, 'versions', 'v16', 'build.py'), '--',
           '--pct', str(a.pct), '--samples', str(a.samples), '--frames', f'{c[0]}:{c[1]}', '--prune', '--out', a.out, '--step', str(a.step)]
    if a.noblur:
        cmd.append('--noblur')
    if a.res4k:
        cmd.append('--res4k')
    with open(log, 'w', encoding='utf-8') as fh:
        r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env={**os.environ, 'WYG_ART': '1', 'PYTHONUTF8': '1'})
    missing = todo(c)
    if r.returncode or missing:
        raise RuntimeError(f'Chunk {c} failed ({r.returncode}); {len(missing)} missing. See {log}')
    return c, time.time() - t, f'rc={r.returncode} missing={len(missing)}'


t0 = time.time()
with ThreadPoolExecutor(a.jobs) as ex:
    for c, dt, st in ex.map(run, chunks):
        print(f'chunk {c[0]:4d}-{c[1]:4d}  {dt:6.1f}s  {st}  (elapsed {time.time() - t0:.0f}s)', flush=True)
print('done', time.time() - t0)
