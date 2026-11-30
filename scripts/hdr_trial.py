"""v10 round 2 (G32): an HDR10 trial from scene-linear EXR frames (WYG_EXR=1 renders).

Not the film's grade: no lyrics, no halation, no door glare - only the bare picture with the 2.39 bars, to judge what
real highlight range does for the door opening and the sky. Scene-linear Rec.709 -> nits (diffuse white ~200, a
shoulder up to 1000) -> Rec.2020 -> PQ -> HEVC Main10 with HDR10 metadata.

python scripts/hdr_trial.py <exr_dir> <out.mp4> [--exposure stops]
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from wyg_paths import FFMPEG as FF
import argparse
import glob
import os
import subprocess
import sys

os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2
import numpy as np

M709_2020 = np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0114], [0.0164, 0.0880, 0.8956]], np.float32)


def pq(nits):
    y = np.clip(nits / 10000.0, 0, 1)
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    yp = np.power(y, m1)
    return np.power((c1 + c2 * yp) / (1 + c3 * yp), m2)


def to_nits(x, white=200.0, peak=1000.0):
    """scene-linear -> nits: linear to `white` at scene 1.0, then an exponential shoulder toward `peak`"""
    lin = x * white
    over = np.maximum(x - 1.0, 0.0)
    sh = white + (peak - white) * (1 - np.exp(-over * white / (peak - white)))
    return np.where(x <= 1.0, lin, sh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--exposure', type=float, default=0.0)
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.src, 'f*.exr'))) or sorted(glob.glob(os.path.join(a.src, 'f*.png')))
    if not files:
        sys.exit('no frames')
    im = cv2.imread(files[0], cv2.IMREAD_UNCHANGED)
    H, W = im.shape[:2]
    bar = int(round((H - W / 2.39) / 2))
    cmd = [FF, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
           '-c:v', 'libx265', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p10le', '-tag:v', 'hvc1',
           '-color_primaries', 'bt2020', '-color_trc', 'smpte2084', '-colorspace', 'bt2020nc',
           '-x265-params', 'hdr-opt=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:'
                           'master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L(10000000,50):max-cll=1000,300',
           a.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    peak = 0.0
    for f in files:
        x = cv2.imread(f, cv2.IMREAD_UNCHANGED)[..., :3][..., ::-1].astype(np.float32)        # BGR -> RGB, scene-linear
        x = np.maximum(x, 0) * (2.0 ** a.exposure)
        # v13 (P7, the user: "the colours and light of the HDR clip are odd - not the contrast HDR should have"): the first
        # trial sent the scene-linear values straight to nits with no picture rendering at all, so it was flat and pale.
        # Now: a contrast curve pivoted on mid grey (the job the SDR view transform does), a little more saturation,
        # reference white at 203 nits (BT.2408), and the shoulder to 1000 nits kept for real highlights only.
        x = 0.18 * np.power(x / 0.18, 1.32)
        l_ = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        x = np.maximum(l_ + (x - l_) * 1.12, 0)
        n = to_nits(x * 0.82, white=203.0)
        peak = max(peak, float(np.percentile(n.max(axis=2), 99.9)))
        n = np.maximum(n @ M709_2020.T, 0)
        v = pq(n)
        v[:bar] = 0
        v[H - bar:] = 0
        pr.stdin.write((v * 65535 + 0.5).astype(np.uint16).tobytes())
    pr.stdin.close()
    pr.wait()
    print(f'frames {len(files)}  {W}x{H}  99.9th percentile peak {peak:.0f} nits  -> {a.out}')


if __name__ == '__main__':
    main()
