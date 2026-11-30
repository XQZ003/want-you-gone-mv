"""v16 4K masters from the native 4K render: SDR (x265 Main10, BT.709) and HDR10 (x265 Main10, PQ, BT.2020), one picture
post per frame feeding both encoders.

python versions/v16/master.py renders/v16/master4k renders/v16/master4k_linear deliver/v16 [--segments 3] [--preset medium]

- SDR: the PNG (the look the review cuts were approved in) through the v16 post (post_v16.Post) at native size.
- HDR10: the same graded picture, decoded to display light, SDR (diffuse) white at 203 cd/m2; where the frame's scene-
  linear EXR (versions/v16/hdr_tap.py) is brighter than 1.0 the light is extended smoothly up to 1000 cd/m2, and no
  frame may average more than FALL_CAP (the extension is scaled back until it does). The letterbox bars stay at SDR
  level. (v14's door sample began the extension at 0.75 with no cap: over the whole film that lifted the white test
  chambers' walls and the white-out flashes to 300-800 cd/m2 - MaxFALL 624 measured on every 91st frame.)
- The film is cut into segments graded in parallel processes (grain is seeded by frame number, so the cut points do
  not show), each with its own two encoders; the segments are joined without re-encoding and the film's mix laid under.
- HDR10 static metadata: MaxCLL 1000 (the curve's ceiling); MaxFALL measured on every 91st frame first.
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
from wyg_paths import FFMPEG as FF, RENDERS, ROOT
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'

sys.path.insert(0, str(ROOT / 'scripts'))
FPS = 30
SDR_WHITE, PEAK = 203.0, 1000.0
KNEE, SOFT = 1.0, 2.0                   # scene-linear luminance where the extension starts; how fast it rises
FALL_CAP = 260.0                        # cd/m2: the most any frame may average (max of R, G, B), as HDR10 MaxFALL
MASTER = 'G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,50)'


def grade(post, f, png, exr):
    """(SDR picture as 0..1 float RGB, HDR picture as PQ code values 0..1) for frame f"""
    import cv2
    import numpy as np
    from hdr_trial import M709_2020, pq
    rgb = cv2.cvtColor(cv2.imread(str(png)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    post.rng = np.random.default_rng(1234 + f)          # grain by frame number: segments join invisibly
    art = np.clip(post.process(rgb, f), 0.0, 1.0)
    lin = cv2.imread(str(exr), cv2.IMREAD_UNCHANGED)[..., :3][..., ::-1]
    scene_y = np.maximum(lin, 0) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    over = np.maximum(scene_y - KNEE, 0)
    gain = 1 + (PEAK / SDR_WHITE - 1) * (1 - np.exp(-over / SOFT))
    if post.bar:
        gain[:post.bar] = 1
        gain[-post.bar:] = 1
    display = np.where(art <= 0.04045, art / 12.92, ((art + 0.055) / 1.055) ** 2.4)
    base = np.maximum(display @ M709_2020.T, 0) * SDR_WHITE
    peak = base.max(axis=2)
    m0, m1 = float(peak.mean()), float((peak * gain).mean())
    if m1 > FALL_CAP and m1 > m0:                   # a white-out frame: scale the extension back to the cap
        gain = 1 + (gain - 1) * max(0.0, (FALL_CAP - m0) / (m1 - m0))
    nits = base * gain[..., None]
    return art, pq(nits), nits


def encoder(out, w, h, hdr, preset, max_fall=400):
    common = ['-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{w}x{h}', '-r', str(FPS), '-i', 'pipe:0', '-c:v', 'libx265',
              '-preset', preset, '-crf', '15', '-tag:v', 'hvc1', '-color_range', 'tv']
    if hdr:
        params = (f'hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:'
                  f'master-display={MASTER}:max-cll={int(PEAK)},{int(max_fall)}:log-level=error')
        tail = ['-vf', 'scale=out_color_matrix=bt2020:out_range=tv,format=yuv420p10le', '-color_primaries', 'bt2020',
                '-colorspace', 'bt2020nc', '-color_trc', 'smpte2084']
    else:
        params = 'colorprim=bt709:transfer=bt709:colormatrix=bt709:repeat-headers=1:log-level=error'
        tail = ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le', '-color_primaries', 'bt709',
                '-colorspace', 'bt709', '-color_trc', 'bt709']
    return subprocess.Popen([FF, '-y', '-hide_banner', '-loglevel', 'error'] + common + tail + ['-x265-params', params, str(out)],
                            stdin=subprocess.PIPE)


def segment(png_dir, exr_dir, f0, f1, out_sdr, out_hdr, preset, max_fall):
    import numpy as np
    from post_v16 import Post
    import cv2
    first = cv2.imread(str(png_dir / f'f{f0:04d}.png'))
    h, w = first.shape[:2]
    post = Post(h, w, review=False)
    sdr, hdr = encoder(out_sdr, w, h, False, preset), encoder(out_hdr, w, h, True, preset, max_fall)
    for f in range(f0, f1 + 1):
        art, code, _ = grade(post, f, png_dir / f'f{f:04d}.png', exr_dir / f'f{f:04d}.exr')
        sdr.stdin.write((art * 65535 + 0.5).astype('<u2').tobytes())
        hdr.stdin.write((np.clip(code, 0, 1) * 65535 + 0.5).astype('<u2').tobytes())
        if (f - f0) % 100 == 0:
            print(f'[master] f{f:04d}', flush=True)
    for p in (sdr, hdr):
        p.stdin.close()
        if p.wait():
            raise RuntimeError('encoder failed')


def measure_fall(png_dir, exr_dir, frames):
    import numpy as np
    from post_v16 import Post
    import cv2
    first = cv2.imread(str(png_dir / f'f{frames[0]:04d}.png'))
    post = Post(*first.shape[:2], review=False)
    fall = cll = 0.0
    for f in frames:
        _, _, nits = grade(post, f, png_dir / f'f{f:04d}.png', exr_dir / f'f{f:04d}.exr')
        fall, cll = max(fall, float(nits.max(axis=2).mean())), max(cll, float(nits.max()))
    return fall, cll


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('png_dir', type=Path)
    ap.add_argument('exr_dir', type=Path)
    ap.add_argument('out_dir', type=Path)
    ap.add_argument('--frames', default='0:4550')
    ap.add_argument('--segments', type=int, default=3)
    ap.add_argument('--preset', default='medium')
    ap.add_argument('--segment', default='', help='internal: f0:f1:sdr:hdr:max_fall')
    a = ap.parse_args()
    if a.segment:
        f0, f1, out_sdr, out_hdr, mf = a.segment.split('|')
        segment(a.png_dir, a.exr_dir, int(f0), int(f1), Path(out_sdr), Path(out_hdr), a.preset, float(mf))
        return
    f0, f1 = map(int, a.frames.split(':'))
    missing = [f for f in range(f0, f1 + 1) if not (a.png_dir / f'f{f:04d}.png').is_file() or not (a.exr_dir / f'f{f:04d}.exr').is_file()]
    if missing:
        sys.exit(f'{len(missing)} frames missing (first {missing[:5]})')
    a.out_dir.mkdir(parents=True, exist_ok=True)
    parts = (a.out_dir / '_parts').resolve()          # the concat lists need absolute paths
    parts.mkdir(exist_ok=True)
    fall, cll = measure_fall(a.png_dir, a.exr_dir, list(range(f0, f1 + 1, 91)))
    max_fall = int(min(FALL_CAP, max(50.0, fall * 1.15)) + 0.5)
    print(f'[master] measured on {len(range(f0, f1 + 1, 91))} frames: MaxFALL {fall:.1f}, MaxCLL {cll:.1f} -> metadata {int(PEAK)},{max_fall}', flush=True)
    n = f1 - f0 + 1
    cuts = [f0 + round(n * i / a.segments) for i in range(a.segments + 1)]
    procs = []
    for i in range(a.segments):
        s0, s1 = cuts[i], cuts[i + 1] - 1
        spec = f'{s0}|{s1}|{parts / f"sdr_{i}.mp4"}|{parts / f"hdr_{i}.mp4"}|{max_fall}'
        log = open(parts / f'seg_{i}.log', 'w', encoding='utf-8')
        procs.append(subprocess.Popen([sys.executable, __file__, str(a.png_dir), str(a.exr_dir), str(a.out_dir), '--preset', a.preset,
                                       '--segment', spec], stdout=log, stderr=subprocess.STDOUT))
    if any(p.wait() for p in procs):
        sys.exit('a segment failed - see _parts/seg_*.log')
    mix = RENDERS / 'v16' / 'samples' / 'mix.wav'
    dur = n / FPS
    for kind, name in (('sdr', 'WantYouGone_v16_4K_x265.mp4'), ('hdr', 'WantYouGone_v16_4K_HDR10_x265.mp4')):
        lst = parts / f'{kind}.txt'
        lst.write_text(''.join(f"file '{(parts / f'{kind}_{i}.mp4').as_posix()}'\n" for i in range(a.segments)), encoding='utf-8')
        subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst),
                        '-ss', f'{f0 / FPS:.4f}', '-t', f'{dur:.4f}', '-i', str(mix), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', '-movflags', '+faststart', str(a.out_dir / name)], check=True)
        print('[master]', a.out_dir / name, flush=True)
    (a.out_dir / 'master_hdr10.json').write_text(json.dumps({'MaxCLL_metadata': PEAK, 'MaxFALL_metadata': max_fall,
                                                             'measured_every_91st': {'MaxFALL': fall, 'MaxCLL': cll},
                                                             'sdr_white_nits': SDR_WHITE}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
