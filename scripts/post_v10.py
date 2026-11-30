"""v10 post pass + encode (= v8 plus, from the user's notes on v9 (README 14): the end title's shadow is built on its own
wide canvas, so it no longer stops in a hard-edged dark box round the first letters (G14); the door of the shed opens on
a white-out that the eye adapts to over about two beats (G11, was a 0.3 flash); on the surface a lens halo, ghosts and
slightly stronger chromatic aberration; the halo and ghosts round the sun are made in Blender's compositor from the HDR
render (world.py), where the sun is hundreds of times brighter than the sky (G10)).
v8 post pass + encode (= v7 minus v3's RGB-tear glitch frames (G4: they no longer match anything on screen; the
radial chromatic-aberration pulse stays as the accent on real events, and the elevator's 135.0 accent is gone with the 3D
word it marked); the DISASTER burst is this white flash alone, fading over a beat (G2: the 3D flash sphere is gone)).
v7 post pass + encode (= v6 plus: the stinger after the song (S28, frames 4305-4529): black from 238.1, up at 239.4,
a hard cut to black at 249.5; the end title on a soft darkened oval with a heavier shadow and a larger credit (G4);
the audio 2.3 dB down so its true peak stays under -1 dBTP, padded with silence under the stinger (G5)).
v6 post pass + encode (= v5; the opera grade no longer lifts its blacks, the house is meant to be dark as in the game).
v5: the v3 pass with two glitch frames removed and a fade-up into the 1961 gallery. Every effect is keyed in beats (frame = 14 + 18*beat, zero-based).

python post_v3.py <frames_dir> <out.mp4> [--crf 16] [--preset slow] [--frames_range 0:4304] [--flat169] [--nolyrics]
python post_v3.py <frames_dir> --stills <out_dir> --at 9.5,24.3,...     (processed PNG stills, no encode)

Picture: section grade -> halation -> anamorphic streaks -> flashes -> radial chromatic aberration -> accent glitch ->
vignette -> grain -> fades / closing iris -> 2.39 letterbox.
Type (never typed here; read from local/lyrics.json): one calm lyric layer in the lower bar. GLaDOS = amber terminal
type, typed in bursts on every sung word; Caroline (lines 12, 13, 14, 22, 34) = handwriting written on with the voice.
Her name stays in the corner as a signature and is erased during the delete (beats 170 - 175.75).
Audio: the source FLAC with its first 0.0103 s trimmed.
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from wyg_paths import ASSETS, FFMPEG as FF, ROOT
from wyg_lyrics import load_lyrics
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont


sys.path.insert(0, os.path.join(ROOT, 'blender'))
from wyg import tb
AUDIO = os.path.join(ASSETS, 'audio', 'Aperture Science Psychoacoustics Laboratory - Want You Gone.flac')
FONTS = os.path.join(ASSETS, 'fonts')
FPS, FPB, F0, NF = tb.FPS, tb.FPB, tb.F0, tb.N_FRAMES
AUDIO_GAIN_DB = -2.3                   # v7 (G5): the source master peaks at +1.3 dBTP
B_STING_UP, B_STING_CUT = 239.4, 251.5
LYR = load_lyrics()

HAND_LINES = {12, 13, 14, 22, 34}      # the human lines: handwriting
RED_LINES = {5}                        # the deadpan line
SIG_LINE, SIG_WORD = 14, 2             # her name: stays as a signature
SIG_ERASE = (170.0, 175.75)
AMBER = (255, 166, 48)
RED = (255, 70, 56)
CREAM = (244, 234, 212)
TITLE = 'Want You Gone'
CREDIT = 'PORTAL 2  \u00b7  WORDS & MUSIC  JONATHAN COULTON  \u00b7  VOICE  ELLEN McLAIN  \u00b7  FAN-MADE VIDEO'

# accent hits (beat, strength)
# v5: the camera no longer dashes at 22.5 or whips at 148, so those two glitch frames are gone with them
HITS = [(28.25, 0.9), (37.5, 0.7), (61.0, 0.9), (116.0, 0.8), (169.125, 0.8), (177.25, 1.0), (180.0, 0.8)]
FLASHES = [(177.25, 1.0, 0.06, 1.0)]
B_DOOR = 216.25                        # v10 (G11): the shed door opens; white-out, then the eye adapts
# section grades: (b0, b1, saturation, contrast, gain rgb, lift rgb)   blended with 1-beat shoulders
GRADES = [
    (-2, 8, 0.92, 1.06, (0.96, 1.0, 1.06), (0.0, 0.004, 0.012)),          # boot: cold steel
    (8, 40, 0.96, 1.05, (0.98, 1.0, 1.04), (0.0, 0.003, 0.008)),          # verse 1
    (40, 72, 1.08, 1.06, (1.02, 1.0, 1.0), (0.0, 0.0, 0.006)),            # chorus 1
    (72, 91.2, 0.80, 1.02, (1.07, 0.98, 0.84), (0.028, 0.014, 0.0)),      # 1961: warm print
    (91.2, 108, 0.94, 1.08, (0.98, 1.0, 1.05), (0.0, 0.004, 0.010)),      # verse 2 b
    (108, 136, 1.10, 1.08, (1.02, 1.0, 0.99), (0.0, 0.0, 0.004)),         # chorus 2
    (136, 152, 0.78, 1.03, (0.97, 0.99, 1.06), (0.004, 0.006, 0.014)),    # break: drained
    (152, 176, 0.88, 1.07, (0.97, 1.0, 1.06), (0.0, 0.004, 0.012)),       # verse 3
    (176, 208, 1.14, 1.09, (1.03, 1.0, 0.98), (0.0, 0.0, 0.004)),         # chorus 3
    (208, 215, 1.04, 1.08, (1.03, 1.0, 0.98), (0.0, 0.0, 0.0)),           # opera (v6: dark house, no lift)
    (215, 238.6, 1.06, 1.03, (1.05, 1.01, 0.93), (0.012, 0.006, 0.0)),    # surface: gold
    (238.6, tb.B_LAST + 1, 1.0, 1.07, (0.98, 1.0, 1.04), (0.0, 0.0, 0.004)), # cold space through the final pass
]

# Read-only transcription of stage.Set bounds in the active scene registry.
REVIEW_SETS = [
    (-1, 24.6, 'S00_glados'), (23.3, 32.6, 'S03_ha'),
    (30.8, 40.4, 'S04_cake'), (39.6, 56.6, 'S05_coaster'),
    (47.5, 56.4, 'S06_flap'), (55.8, 64.4, 'S07_turrets'),
    (62.8, 72.4, 'S08_grill'), (71.5, 91.1, 'S09_vintage'),
    (91, 100.6, 'S11_awaken'), (99.8, 110.6, 'S12_relax'),
    (108.05, 117.4, 'S13_vault'), (116.2, 131.4, 'S14_chamber'),
    (130.8, 143.6, 'S16_elevator'), (136.9, 153.5, 'S17_goodbye'),
    (151.6, 164.6, 'S18_rain'), (163.8, 177.13, 'S20_delete'),
    (177.35, 189, 'S22_disaster'), (181.6, 193.4, 'S23_funnel'),
    (193, 202.2, 'S24_moon'), (198, 215.6, 'S25_ascent'),
    (214.8, 238.4, 'S27_surface'), (239, 252, 'S28_epilogue'),
]


def bt(f):
    return (f - F0) / FPB


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def prog(b, a, c):
    return 0.0 if c == a else min(1.0, max(0.0, (b - a) / (c - a)))


def pulse(b, at, attack=0.03, decay=0.5):
    d = b - at
    if d < 0:
        return 0.0
    if d < attack:
        return smooth(d / attack)
    return math.exp(-(d - attack) / decay * 3)


def white_level(b):
    w = 0.0
    for at, pk, a, d in FLASHES:
        w = max(w, pk * pulse(b, at, a, d))
    return max(w, smooth(prog(b, 89.4, 90.3)) * (1 - smooth(prog(b, 90.6, 91.6))))


def door_level(b):
    """v10 (G11): 0..1 over-exposure as the door swings open - up in a third of a beat, then eased away over ~2 beats"""
    if b < B_DOOR or b > B_DOOR + 2.6:
        return 0.0
    up = smooth(prog(b, B_DOOR, B_DOOR + 0.32))
    down = 1 - smooth(prog(b, B_DOOR + 0.45, B_DOOR + 2.5)) ** 0.8
    return up * down


def surface_level(b):
    """v10 (G10): weight of the surface's stronger fringing"""
    return smooth(prog(b, B_DOOR + 0.2, B_DOOR + 1.2)) * (1 - smooth(prog(b, 236.6, 237.8)))


def black_level(b):
    # (v7: black by 237.95 - the camera jumps to the stinger from 238.0 on, smoothed over a few frames)
    # The scene owns the amber fade-in and the core's carried wipe.
    end = smooth(prog(b, 237.1, 237.95)) if b < B_STING_UP else 0.0
    return max(1 - smooth(prog(b, -0.78, -0.2)), end, 1.0 if b >= B_STING_CUT else 0.0)


ART_POST = os.environ.get('WYG_ART', '1') != '0'      # v11: per-act grade and the subtitle that steps back
# K8: where the set itself spells the line the bottom subtitle is dimmed to a fifth
SUB_DIM = [(43.2, 45.2), (48.3, 55.4), (119.0, 122.6)]
# K10: (beat0, beat1, lift, gamma, gain, saturation, shadow tint, highlight tint) - the film's acts, each with its own bias
ACT_GRADES = [
    (0.0, 24.0, (-0.012, -0.01, 0.0), 0.92, (0.94, 0.98, 1.06), 0.92, (0.9, 1.0, 1.12), (1.04, 1.0, 0.95)),          # wake: cold, her eye warm
    (31.0, 40.0, (-0.01, -0.01, -0.012), 0.9, (1.03, 0.98, 0.92), 1.05, (0.95, 0.98, 1.06), (1.07, 1.0, 0.9)),       # den: candle
    (40.0, 56.0, (-0.006, 0.0, 0.006), 0.97, (0.96, 1.0, 1.06), 0.95, (0.92, 1.0, 1.1), (1.0, 1.0, 1.02)),           # fall: cold
    (72.0, 90.0, (0.0, -0.004, -0.012), 0.95, (1.04, 0.99, 0.9), 1.05, (1.04, 0.98, 0.9), (1.05, 1.0, 0.92)),        # 1961: memory, warm
    (100.0, 108.0, (0.0, -0.004, -0.012), 0.9, (1.04, 0.98, 0.9), 1.05, (1.05, 0.98, 0.9), (1.05, 1.0, 0.92)),       # room
    (108.0, 117.0, (-0.008, 0.0, -0.006), 0.95, (0.95, 1.03, 0.96), 0.95, (0.92, 1.05, 0.98), (1.03, 1.02, 0.94)),   # ruin: green
    (117.0, 131.0, (-0.01, -0.01, -0.004), 0.86, (0.80, 0.83, 0.88), 0.85, (0.93, 0.98, 1.1), (0.97, 0.99, 1.03)),   # chamber: v12 (M4) pulled well down - it was tiring white
    (131.5, 153.0, (-0.02, -0.02, -0.018), 0.86, (1.03, 0.97, 0.9), 1.1, (0.95, 0.98, 1.08), (1.08, 1.0, 0.88)),     # goodbye: black and candle
    (164.0, 177.0, (-0.018, -0.018, -0.018), 0.9, (1.03, 0.98, 0.92), 1.05, (0.96, 0.98, 1.05), (1.06, 1.0, 0.9)),   # delete
    (214.8, 237.9, (0.0, 0.0, -0.006), 1.0, (1.04, 1.0, 0.94), 1.12, (1.0, 1.0, 1.04), (1.05, 1.01, 0.93)),          # surface: gold and sky
]


def sub_dim(b):
    return max([smooth(prog(b, a - 0.3, a)) * (1 - smooth(prog(b, z, z + 0.3))) for a, z in SUB_DIM] + [0.0])


def act_grade(x, b):
    """a per-act grade blended in over a beat at each end of its act; identity between acts"""
    for b0, b1, lift, gamma, gain, sat, sh, hi in ACT_GRADES:
        w = smooth(prog(b, b0, b0 + 1.0)) * (1 - smooth(prog(b, b1 - 1.0, b1)))
        if w <= 0:
            continue
        y = np.clip(x * np.array(gain, np.float32) + np.array(lift, np.float32), 0, 1) ** (1.0 / gamma)
        l = (y @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        y = l + (y - l) * sat
        k = np.clip(l * 2, 0, 1)
        y = y * (1 + (1 - k) * (np.array(sh, np.float32) - 1) + k * (np.array(hi, np.float32) - 1))
        return x + (np.clip(y, 0, 1) - x) * w
    return x


PAINT = os.environ.get('WYG_PAINT', '1') != '0'


def paint_level(b):
    """0..1: the painting comes in with the door's light (216.3-217.8) and holds to the black at 237.95"""
    if b < 216.3 or b >= 238.0:
        return 0.0
    return smooth(prog(b, 216.3, 217.8))


def film_print(x):
    """v13 (P10, the user: "the picture is too clean - give it the light, grade and grain of film"): a print curve (a toe
    that keeps the blacks soft and slightly lifted, a shoulder that rolls the highlights off instead of clipping them)
    and a diffusion filter: a wide soft copy of the bright parts laid back over the picture, so lights bloom into the
    dark the way they do through glass"""
    y = np.clip(x, 0, 1)
    y = y * y * (3 - 2 * y) * 0.32 + y * 0.68                 # contrast in the middle (0.55 blew out the bright scenes)
    y = 0.012 + y * (0.985 - 0.012)                           # lifted toe, held shoulder
    y = 1 - (1 - y) ** 1.08
    h, w = y.shape[:2]
    sm = cv2.resize(y, (w // 6, h // 6), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(np.clip(sm - 0.8, 0, 1), (0, 0), h / 6 * 0.035)
    y = y + cv2.resize(glow, (w, h), interpolation=cv2.INTER_LINEAR) * np.array([0.9, 0.8, 0.7], np.float32)
    return np.clip(y, 0, 1)


def grade_params(b):
    if 239.4 <= b < 241.0:
        return np.array([1, 1, 1, 1, 1, 0, 0, 0], np.float32)
    ws, acc = 0.0, np.zeros(8, np.float32)
    for b0, b1, sat, con, gain, lift in GRADES:
        w = smooth(prog(b, b0 - 0.5, b0 + 0.5)) * (1 - smooth(prog(b, b1 - 0.5, b1 + 0.5)))
        if w > 0:
            acc += w * np.array([sat, con, *gain, *lift], np.float32)
            ws += w
    if ws <= 0:
        return np.array([1, 1, 1, 1, 1, 0, 0, 0], np.float32)
    return acc / ws


# ----------------------------------------------------------------------------- type layer
def _font(name, px):
    return ImageFont.truetype(os.path.join(FONTS, name), max(6, int(round(px))))


def _strip(text, font, color, pad, glow=0.0):
    """premultiplied RGBA float strip of `text` (+ optional soft glow) and the x edge after each character"""
    tmp = ImageDraw.Draw(Image.new('L', (4, 4)))
    edges = [tmp.textlength(text[:i], font=font) for i in range(len(text) + 1)]
    asc, desc = font.getmetrics()
    w, h = int(edges[-1]) + 2 * pad, asc + desc + 2 * pad
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((pad, pad), text, font=font, fill=255)
    a = np.asarray(im).astype(np.float32) / 255.0
    col = np.array(color, np.float32) / 255.0
    rgb = a[..., None] * col
    if glow > 0:
        g = cv2.GaussianBlur(a, (0, 0), max(1.0, pad * 0.35)) * glow
        rgb = rgb + g[..., None] * col
        a = np.clip(a + g * 0.6, 0, 1)
    return np.dstack([rgb, a]), [e + pad for e in edges]


def _shadow(strip, blur, strength=0.6):
    """soft dark underlay for type that has to sit on a bright picture.
    v10 (G14): blurred on a canvas padded by 3 sigma - blurring inside the strip's own small pad cut the shadow off at
    the strip's edges, a hard dark box. Returns (strip, pad): blit it `pad` px up and left of the type."""
    pad = int(math.ceil(3 * blur)) + 2
    a = np.pad(strip[..., 3], pad)
    a = np.clip(cv2.GaussianBlur(a, (0, 0), blur) * 1.6, 0, 1) * strength
    return np.dstack([np.zeros(a.shape + (3,), np.float32), a]), pad


def _blit(img, strip, x, y, colmask=None, alpha=1.0):
    """composite premultiplied strip at (x, y) top-left; colmask = per-column multiplier"""
    H, W = img.shape[:2]
    h, w = strip.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.002:
        return
    s = strip[y0 - y:y1 - y, x0 - x:x1 - x]
    m = alpha if colmask is None else (colmask[x0 - x:x1 - x] * alpha)[None, :, None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - s[..., 3:4] * m) + s[..., :3] * m


class Lyrics:
    def __init__(self, H, W, bar):
        self.H, self.W = H, W
        k = H / 1080.0
        self.k = k
        self.cy_en = H - bar + bar * 0.35
        self.cy_zh = H - bar + bar * 0.73
        f_term = _font('SourceCodePro-Medium.ttf', 31 * k)
        f_hand = _font(os.path.join('hand', 'HomemadeApple-Regular.ttf'), 37 * k)
        f_zh = _font('NotoSansSC-Medium.otf', 24 * k)
        f_zhh = _font(os.path.join('hand', 'LongCang-Regular.ttf'), 34 * k)
        pad = int(14 * k) + 2
        self.pad = pad
        self.lines = []
        for i, L in enumerate(LYR):
            n = L['line']
            hand = n in HAND_LINES
            toks = L['en'].split()
            ws = L['words']
            nxt = LYR[i + 1]['b_start'] if i + 1 < len(LYR) else 1e9
            end = min(nxt - 0.14, max(L['b_end'], L['b_start'] + 2.0) + 1.2)      # gone just before the next prompt appears
            text = ' '.join(toks)
            col = CREAM if hand else (RED if n in RED_LINES else AMBER)
            strip, edges = _strip(text, f_hand if hand else f_term, col, pad, glow=0.0 if hand else 0.5)
            # per word: (x_start, x_end, b_on, b_done)
            spans, pos = [], 0
            for j, (tk, w) in enumerate(zip(toks, ws)):
                b_on = w['b']
                b_nx = ws[j + 1]['b'] if j + 1 < len(ws) else b_on + 1.0
                dur = min(0.6 if hand else 0.3, 0.85 * max(0.08, b_nx - b_on))
                spans.append((edges[pos], edges[pos + len(tk)], b_on - (0.06 if hand else 0.0), b_on + dur))
                pos += len(tk) + 1
            zh = L['zh'].strip()
            zstrip, zedges = _strip(zh, f_zhh if hand else f_zh, (236, 226, 204) if hand else (214, 214, 214), pad)
            self.lines.append(dict(n=n, hand=hand, b0=L['b_start'], end=end, strip=strip, edges=edges, spans=spans,
                                   zstrip=zstrip, zedges=zedges, col=col))
        self.prompt, _ = _strip('>', f_term, tuple(int(c * 0.55) for c in AMBER), pad)
        self.cur_w = max(2, int(15 * k))
        self.cur_h = max(3, int(30 * k))
        # signature
        sig = LYR[SIG_LINE - 1]['en'].split()[SIG_WORD].strip('.,!?;:')
        self.sig, self.sig_edges = _strip(sig, _font(os.path.join('hand', 'HomemadeApple-Regular.ttf'), 22 * k), CREAM, pad)
        self.sig_b0 = [l for l in self.lines if l['n'] == SIG_LINE][0]['end'] - 0.4
        rng = np.random.default_rng(7)
        self.sig_jit = cv2.GaussianBlur(rng.standard_normal((self.sig.shape[0], 1)).astype(np.float32), (0, 0), 2.0)
        # end title
        self.title, self.title_edges = _strip(TITLE, _font(os.path.join('hand', 'HomemadeApple-Regular.ttf'), 84 * k), CREAM,
                                              int(30 * k) + 2)
        # v7 (G4): a larger credit, and both under a heavier shadow (a wide soft one plus a tight one)
        self.credit, self.credit_edges = _strip(CREDIT, _font('SourceCodePro-Medium.ttf', 25 * k), (255, 220, 160), pad)
        (sh_wide, pw), (sh_tight, pt) = _shadow(self.title, 22 * k, 0.5), _shadow(self.title, 4 * k, 0.75)
        d = pw - pt
        tight = np.zeros_like(sh_wide)
        tight[d:d + sh_tight.shape[0], d:d + sh_tight.shape[1]] = sh_tight
        self.title_sh = np.dstack([sh_wide[..., :3], 1 - (1 - sh_wide[..., 3:]) * (1 - tight[..., 3:])])
        self.title_sh_pad = pw
        self.credit_sh, self.credit_sh_pad = _shadow(self.credit, 5 * k, 0.9)

    def _wipe(self, n, x_edge, soft):
        xs = np.arange(n, dtype=np.float32)
        return np.clip((x_edge - xs) / max(1.0, soft) + 0.5, 0, 1)

    def level(self, b):
        """0..1: how much lyric type is on screen (used for the scrim of the 16:9 version)"""
        v = 0.0
        for L in self.lines:
            if L['b0'] - 0.3 <= b <= L['end'] + 0.3:
                v = max(v, smooth(prog(b, L['b0'] - 0.3, L['b0'])) * (1 - smooth(prog(b, L['end'], L['end'] + 0.3))))
        if self.sig_b0 <= b <= SIG_ERASE[1] + 1.0:
            v = max(v, 0.6 * smooth(prog(b, self.sig_b0, self.sig_b0 + 1.0)) * (1 - smooth(prog(b, SIG_ERASE[1], SIG_ERASE[1] + 1.0))))
        return v

    def draw(self, img, b, title_cy):
        W, k = self.W, self.k
        for L in self.lines:
            if not (L['b0'] - 0.6 <= b <= L['end'] + 0.3):
                continue
            out = 1 - smooth(prog(b, L['end'] - 0.02, L['end'] + 0.1))
            st = L['strip']
            x = (W - st.shape[1]) / 2
            y = self.cy_en - st.shape[0] / 2
            # reveal edge: the furthest revealed x
            edge, typing = -1.0, False
            for xs, xe, b_on, b_done in L['spans']:
                if b < b_on:
                    break
                p = prog(b, b_on, b_done)
                if L['hand']:
                    edge = xs + (xe - xs) * smooth(p)
                else:
                    nchar = max(1, round((xe - xs) / max(1e-6, (L['edges'][1] - L['edges'][0]))))
                    edge = xs + (xe - xs) * min(1.0, math.floor(p * nchar + 1e-6) / nchar + (1.0 / nchar if p < 1 else 0))
                    edge = min(edge, xe)
                    typing = p < 1.0 or b - b_done < 0.2
            if L['hand']:
                if edge >= 0:
                    _blit(img, st, x, y, self._wipe(st.shape[1], edge, 7 * k), out)
            else:
                pin = smooth(prog(b, L['b0'] - 0.04, L['b0'] + 0.02))
                _blit(img, self.prompt, x - self.prompt.shape[1] + self.pad - 12 * k, y, None, pin * out)
                if edge >= 0:
                    m = (np.arange(st.shape[1]) < edge + 1.5 * k).astype(np.float32)
                    _blit(img, st, x, y, m, out)
                # cursor: solid while typing, otherwise blinks on the beat
                on = typing or (b % 1.0) < 0.5
                if on and pin * out > 0.3:
                    cx = int(x + (edge if edge >= 0 else L['edges'][0]) + 3 * k)
                    cy0 = int(self.cy_en - self.cur_h * 0.5)
                    c = np.array(L['col'], np.float32) / 255.0 * 0.9
                    img[max(0, cy0):cy0 + self.cur_h, max(0, cx):cx + self.cur_w] = c
            # Chinese: typed fast for the terminal, written for the hand
            zs = L['zstrip']
            zx = (W - zs.shape[1]) / 2
            zy = self.cy_zh - zs.shape[0] / 2
            ze = L['zedges']
            if L['hand']:
                p = smooth(prog(b, L['b0'], L['b0'] + min(2.4, max(1.2, L['end'] - L['b0'] - 1.5))))
                if p > 0:
                    _blit(img, zs, zx, zy, self._wipe(zs.shape[1], ze[0] + (ze[-1] - ze[0]) * p, 10 * k), out * 0.92)
            else:
                nz = len(ze) - 1
                i = int(min(nz, max(0, math.floor((b - L['b0']) * 20) + 1)))
                if b >= L['b0'] and i > 0:
                    m = (np.arange(zs.shape[1]) < ze[i]).astype(np.float32)
                    _blit(img, zs, zx, zy, m, out * 0.85)
        # signature, lower right, erased during the delete
        if self.sig_b0 <= b <= SIG_ERASE[1] + 1.5:
            a = 0.62 * smooth(prog(b, self.sig_b0, self.sig_b0 + 1.2))
            sg = self.sig
            sx = W - int(0.045 * W) - sg.shape[1]
            sy = (self.cy_en + self.cy_zh) / 2 - sg.shape[0] / 2
            e = prog(b, *SIG_ERASE)
            if e <= 0:
                _blit(img, sg, sx, sy, None, a)
            else:
                # rubbed out from the right in strokes: stepped progress + ragged edge, a ghost stays and fades
                steps = 9
                ps = (math.floor(e * steps) + smooth(min(1.0, (e * steps) % 1.0 / 0.45))) / steps
                x_edge = sg.shape[1] * (1 - ps)
                xs = np.arange(sg.shape[1], dtype=np.float32)[None, :]
                m2 = np.clip((x_edge + self.sig_jit * 9 * k - xs) / (5 * k) + 0.5, 0, 1)
                ghost = 0.16 * (1 - smooth(prog(b, SIG_ERASE[1], SIG_ERASE[1] + 1.2)))
                m2 = np.maximum(m2, ghost)[..., None]
                H_, W_ = img.shape[:2]
                x0, y0 = int(round(sx)), int(round(sy))
                reg = img[y0:y0 + sg.shape[0], x0:x0 + sg.shape[1]]
                s = sg[:reg.shape[0], :reg.shape[1]]
                mm = m2[:reg.shape[0], :reg.shape[1]] * a
                reg[:] = reg * (1 - s[..., 3:4] * mm) + s[..., :3] * mm
        # end title + credit
        if b >= 229.8:
            out = 1 - smooth(prog(b, 237.0, 238.0))
            t = self.title
            p = smooth(prog(b, 230.0, 232.5))
            te = self.title_edges
            if p > 0:
                wm = self._wipe(t.shape[1], te[0] + (te[-1] - te[0]) * p, 16 * k)
                ps = self.title_sh_pad
                # the shadow follows the pen: its own wider wipe, as soft as the shadow itself
                wms = self._wipe(t.shape[1] + 2 * ps, ps + te[0] + (te[-1] - te[0]) * p, 44 * k)
                _blit(img, self.title_sh, (W - t.shape[1]) / 2 + 2 * k - ps, title_cy - t.shape[0] * 0.55 + 3 * k - ps, wms, out)
                _blit(img, t, (W - t.shape[1]) / 2, title_cy - t.shape[0] * 0.55, wm, out)
            c = self.credit
            ce = self.credit_edges
            n = len(ce) - 1
            i = int(min(n, max(0, math.floor((b - 232.7) * 44))))
            if i > 0:
                m = (np.arange(c.shape[1]) < ce[i]).astype(np.float32)
                pc = self.credit_sh_pad
                ms = np.clip(cv2.GaussianBlur(np.pad(m, pc)[None, :], (0, 0), 5 * k)[0] * 1.2, 0, 1)
                _blit(img, self.credit_sh, (W - c.shape[1]) / 2 + 1 * k - pc, title_cy + t.shape[0] * 0.42 + 2 * k - pc, ms, out)
                _blit(img, c, (W - c.shape[1]) / 2, title_cy + t.shape[0] * 0.42, m, out * 0.95)
        return img


# ----------------------------------------------------------------------------- picture
class Post:
    paint_grain_reduction = 0.70
    grain_gain = 1.0          # v16 r4: post_v16 lightens the grain (the user: "现在噪点过重")

    def __init__(self, H, W, flat=False, lyrics=True, review=False):
        self.H, self.W, self.flat = H, W, flat
        self.bar = 0 if flat else int(round((H - W / 2.39) / 2))
        self.txt_bar = self.bar if self.bar else int(round((H - W / 2.39) / 2))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ph = H - 2 * self.bar
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (ph / 2) * 0.82) ** 2)
        t = np.clip((r - 0.5) / 0.9, 0, 1)
        self.vign = (1 - 0.34 * t * t * (3 - 2 * t))[..., None].astype(np.float32)
        self.maps = (xx, yy)
        self.rr = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2)
        self.rng = np.random.default_rng(1234)
        self.lyr = Lyrics(H, W, self.txt_bar) if lyrics and LYR is not None else None
        self.review = review
        if review:
            self.review_font = _font('SourceCodePro-Medium.ttf', 14 * H / 1080)
        # 16:9 version: the type sits on the picture, so a soft scrim rises from the bottom edge while a line is up
        g = np.clip((yy[:, :1] - (H - 2.1 * self.txt_bar)) / (1.5 * self.txt_bar), 0, 1)
        self.scrim = (g * g * (3 - 2 * g))[..., None].astype(np.float32)
        self.painter = None
        self._pw = 0.0
        # v13 (Q4): one lens for all the strong lights (the white-outs, the flash, the door, the portals) - smudges and specks
        # on the front glass that only show when a lot of light hits it
        rd = np.random.default_rng(77)
        dirt = np.zeros((H // 4, W // 4), np.float32)
        for _ in range(55):
            cx_, cy_ = rd.uniform(0, W // 4), rd.uniform(0, H // 4)
            rr_ = rd.uniform(4, 30) * H / 1080
            yy_, xx_ = np.ogrid[0:H // 4, 0:W // 4]
            dirt += rd.uniform(0.2, 1.0) * np.exp(-((xx_ - cx_) ** 2 + ((yy_ - cy_) * rd.uniform(0.6, 1.4)) ** 2) / (2 * rr_ * rr_))
        dirt = cv2.resize(dirt, (W, H), interpolation=cv2.INTER_CUBIC)
        specks = (rd.random((H, W)) > 0.9993).astype(np.float32)
        specks = cv2.GaussianBlur(specks, (0, 0), 1.6 * H / 1080) * 40
        self.dirt = np.clip(dirt / (dirt.max() + 1e-6) * 0.8 + specks * 0.5, 0, 1.5)[..., None].astype(np.float32)

    def process(self, x, f):
        b = bt(f)
        H, W = self.H, self.W
        g = grade_params(b)
        # grade: gain/lift, saturation, contrast (pivot 0.4), gentle shoulder
        x = x * g[2:5] + g[5:8]
        lum = (x @ np.array([0.2627, 0.678, 0.0593], np.float32))[..., None]
        x = lum + (x - lum) * g[0]
        x = (x - 0.4) * g[1] + 0.4
        np.clip(x, 0, 1, out=x)
        if ART_POST:
            x = act_grade(x, b)
            x = film_print(x)
        # v5: the 1961 gallery comes up out of the dark of the grill over most of a beat (it used to appear in one frame)
        if 71.3 < b < 72.5:
            x = x * smooth(prog(b, 71.45, 72.4))
        vint = smooth(prog(b, 71.8, 73.0)) * (1 - smooth(prog(b, 90.6, 91.4)))
        if vint > 0:
            dx = 0.6 * math.sin(f * 1.7) * vint * H / 1080
            dy = 0.8 * math.sin(f * 2.3 + 1) * vint * H / 1080
            x = cv2.warpAffine(x, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
            x = x * (1 + 0.025 * vint * math.sin(f * 5.1) * math.sin(f * 0.37))
            if self.rng.random() < 0.1 * vint:
                cx = int(self.rng.integers(0, W))
                x[:, max(0, cx - 1):cx + 1] = np.clip(x[:, max(0, cx - 1):cx + 1] + 0.22, 0, 1)
        # halation (warm glow around highlights) + anamorphic streak (blue horizontal smear of the hottest pixels)
        sw, sh = W // 4, H // 4
        small = cv2.resize(x, (sw, sh), interpolation=cv2.INTER_AREA)
        pk = small.max(axis=2)
        hi = np.clip((pk - 0.70) / 0.30, 0, 1)[..., None] * small
        hal = cv2.GaussianBlur(hi, (0, 0), sh * 0.022)
        hot = np.clip((pk - 0.90) / 0.10, 0, 1)
        kx = (sw // 3) | 1
        st = cv2.blur(cv2.blur(hot, (kx, 1)), (kx // 2 | 1, 3))
        add = hal * np.array([0.34, 0.12, 0.05], np.float32) + st[..., None] * np.array([0.10, 0.22, 0.42], np.float32)
        dl = door_level(b)
        if dl > 0:
            # round 2 (H10, the user: "the whole picture went white - the light should spill out of the gap of the door,
            # not look like a global highlight filter"). No white-out and no exposure lift any more: everything grows
            # from the bright pixels of the opening itself - a wide veil of glare round it, rays fanning out from it
            # (a zoom blur of the highlights about their own centre) and a streak across the slit, as a lens sees a
            # bright slit in a dark room. The dark of the shed stays dark.
            src = np.clip((pk - 0.62) / 0.3, 0, 1)
            m = float(src.sum())
            if m > 1.0:
                ys, xs = np.mgrid[0:sh, 0:sw].astype(np.float32)
                cx, cy = float((src * xs).sum() / m), float((src * ys).sum() / m)
                lit = src[..., None] * small
                veil = cv2.GaussianBlur(lit, (0, 0), sh * 0.09) * 1.2 + cv2.GaussianBlur(lit, (0, 0), sh * 0.28) * 1.6
                rays = np.zeros_like(lit)
                acc = lit.copy()
                for i in range(1, 15):
                    k_ = 1.0 + 0.085 * i
                    Mz = np.float32([[k_, 0, cx * (1 - k_)], [0, k_, cy * (1 - k_)]])
                    rays += cv2.warpAffine(acc, Mz, (sw, sh), flags=cv2.INTER_LINEAR) * (0.82 ** i)
                rays = cv2.GaussianBlur(rays, (0, 0), sh * 0.006) * 0.42
                slit = cv2.blur(lit, ((sw // 2) | 1, 1)) * 2.2
                add = add + (veil * np.array([1.0, 0.9, 0.72], np.float32) + rays * np.array([1.0, 0.93, 0.8], np.float32)
                             + slit * np.array([1.0, 0.82, 0.6], np.float32)) * dl / (1.0 + 7.0 * float(src.mean()))     # a slit glares; an open sky does not
        x = x + cv2.resize(add, (W, H), interpolation=cv2.INTER_LINEAR) * (1 - x) * 1.6
        if ART_POST:
            # the dirt lights up with the amount of light flooding the lens (wide glow of the highlights), not with any one pixel
            flood = cv2.GaussianBlur(np.clip((pk - 0.75) / 0.25, 0, 1), (0, 0), sh * 0.2)
            fl_ = float(flood.mean())
            if fl_ > 0.01:
                lit_ = cv2.resize(flood, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
                x = x + self.dirt * lit_ * np.array([1.0, 0.92, 0.8], np.float32) * min(1.0, fl_ * 6.0) * 0.32 * (1 - x)
        w = white_level(b)
        if w > 0:
            x = x + (1 - x) * w
        # v13 (P12): outside the shed the world is an oil painting. The sunlight brings the paint in: as the door opens the
        # brightest parts of the frame turn first (the light in the doorway, its glare), then the midtones, then the shade.
        self._pw = paint_level(b) if (ART_POST and PAINT) else 0.0
        if self._pw > 0:
            if self.painter is None:
                from paint_pass import Painter
                self.painter = Painter(H, W)
            pnt = self.painter(x, f, b)
            if self._pw < 1:
                thr = 1.15 - 1.6 * self._pw
                lm = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
                msk = np.clip((lm - (thr - 0.18)) / 0.36, 0, 1)
                msk = msk * msk * (3 - 2 * msk)
            else:
                msk = 1.0
            x = x + (pnt - x) * msk
        hit = max([st_ * pulse(b, at, 0.01, 0.22) for at, st_ in HITS] + [0.0])
        ca = 0.0012 + 0.006 * hit + 0.0010 * surface_level(b) + 0.003 * door_level(b)
        mx, my = self.maps
        for c, sgn in ((0, 1.0), (2, -1.0)):
            x[..., c] = cv2.remap(np.ascontiguousarray(x[..., c]), mx + (mx - W / 2) * ca * sgn, my + (my - H / 2) * ca * sgn,
                                  cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        x = x * self.vign
        if ART_POST:
            # v13 (P10): grain like a fast stock - soft-edged (generated at half size), stronger, strongest in the mid-tones, a
            # little of it separate per colour layer
            hh, ww = H // 2 + 1, W // 2 + 1
            g1 = cv2.resize(self.rng.standard_normal((hh, ww), dtype=np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
            g3 = cv2.resize(self.rng.standard_normal((hh, ww, 3), dtype=np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
            lum_ = np.clip(x.mean(axis=2, keepdims=True), 0, 1)
            x = x + (g1 * 0.050 + g3 * 0.018) * self.grain_gain * (0.25 + 1.5 * lum_ * (1 - lum_) + 0.35 * np.sqrt(lum_)) * (1 + 0.6 * vint) * (1 - self.paint_grain_reduction * self._pw)
        else:
            gr = self.rng.standard_normal((H, W, 1), dtype=np.float32) * (0.020 + 0.018 * vint)
            x = x + gr * (0.35 + 0.65 * np.sqrt(np.clip(x.mean(axis=2, keepdims=True), 0, 1)))
        k = black_level(b)
        if k > 0:
            x = x * (1 - k)
        # v7 (G4): the end title sits on a soft darkened oval of sky
        if 229.6 < b < 238.2:
            if not hasattr(self, 'oval'):
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                r = np.sqrt(((xx - W / 2) / (0.50 * W)) ** 2 + ((yy - H * 0.50) / (0.24 * H)) ** 2)
                t = np.clip((r - 0.2) / 1.0, 0, 1)
                self.oval = (1 - t * t * (3 - 2 * t))[..., None].astype(np.float32)
            a_ = smooth(prog(b, 229.8, 231.2)) * (1 - smooth(prog(b, 237.0, 238.0)))
            x = x * (1 - 0.14 * a_ * self.oval)        # round 2 (H14): 0.36 turned the blue sky grey
        # closing iris (v7: not over the stinger)
        if 235.2 <= b < 238.6:
            rmax = math.hypot(W / 2, H / 2) * 1.05
            p = prog(b, 235.2, 236.6)
            rad = rmax * (1 - (p * p * (3 - 2 * p)))
            x = x * np.clip((rad - self.rr) / (H * 0.012) + 0.5, 0, 1)[..., None]
        np.clip(x, 0, 1, out=x)
        if self.bar:
            x[:self.bar] = 0
            x[H - self.bar:] = 0
        if self.lyr is not None:
            if self.flat:
                lv = self.lyr.level(b)
                if lv > 0.01:
                    x = x * (1 - 0.72 * lv * self.scrim)
            sd = sub_dim(b) if ART_POST else 0.0
            if sd > 0:
                x0_ = x.copy()
                x = self.lyr.draw(x, b, H * 0.46)
                x = x0_ + (x - x0_) * (1 - 0.8 * sd)
            else:
                x = self.lyr.draw(x, b, H * 0.46)
        if 237.95 <= b < B_STING_UP or b >= B_STING_CUT:
            x[:] = 0
        if self.review:
            # Stage ranges below are the active REGISTRY modules' stage.Set ranges.
            names = [name for a, z, name in REVIEW_SETS if a <= b <= z]
            label = f'B {b:07.3f}  {" / ".join(names) or "BLACK"}  {f / FPS:07.3f}s'
            strip, _ = _strip(label, self.review_font, (120, 120, 120), 2)
            _blit(x, strip, 14 * H / 1080, H - strip.shape[0] - 2 * H / 1080)
        return np.clip(x, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('frames')
    ap.add_argument('out', nargs='?', default='')
    ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--frames_range', default=f'0:{NF - 1}')
    ap.add_argument('--preset', default='slow')
    ap.add_argument('--flat169', action='store_true', help='no letterbox (lyric layer sits over the picture)')
    ap.add_argument('--nolyrics', action='store_true')
    ap.add_argument('--review', action='store_true', help='左下遮幅显示拍号、场景与秒')
    ap.add_argument('--hold_missing', action='store_true')
    ap.add_argument('--stills', default='', help='write processed stills to this folder instead of encoding')
    ap.add_argument('--at', default='', help='beats for --stills')
    ap.add_argument('--tag', default='p_')
    ap.add_argument('--scale', type=float, default=1.0, help='v7: resize the frames on load (0.5: 1080p from the 4K render)')
    a = ap.parse_args()
    f0, f1 = [int(v) for v in a.frames_range.split(':')]

    def load(f):
        im = cv2.imread(os.path.join(a.frames, f'f{f:04d}.png'))
        if im is not None and a.scale != 1.0:
            im = cv2.resize(im, (int(round(im.shape[1] * a.scale)), int(round(im.shape[0] * a.scale))), interpolation=cv2.INTER_AREA)
        return im
    if a.stills:
        os.makedirs(a.stills, exist_ok=True)
        post = None
        for s in a.at.split(','):
            b = float(s)
            f = int(round(F0 + FPB * b))
            im = load(f)
            if im is None:
                print('missing', f)
                continue
            if post is None:
                post = Post(im.shape[0], im.shape[1], a.flat169, not a.nolyrics, a.review)
            x = post.process(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0, f)
            cv2.imwrite(os.path.join(a.stills, f'{a.tag}b{b:07.2f}_f{f:04d}.png'),
                        cv2.cvtColor((x * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))
        return
    first = load(f0)
    H, W = first.shape[:2]
    post = Post(H, W, a.flat169, not a.nolyrics, a.review)
    t_start = f0 / FPS + 0.0103
    cmd = [FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-ss', f'{t_start:.4f}', '-i', AUDIO, '-map', '0:v', '-map', '1:a', '-af', f'volume={AUDIO_GAIN_DB}dB,apad',
           '-c:v', 'libx264', '-preset', a.preset,
           '-crf', str(a.crf), '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-tune', 'film', '-c:a', 'aac', '-b:a', '320k',
           '-shortest', '-movflags', '+faststart', a.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for f in range(f0, f1 + 1):
        im = load(f)
        if im is None:
            if a.hold_missing and last is not None:
                im = last
            else:
                raise SystemExit(f'missing frame f{f:04d}.png')
        last = im
        x = post.process(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0, f)
        pr.stdin.write((x * 255 + 0.5).astype(np.uint8).tobytes())
        if f % 300 == 0:
            print('post', f, flush=True)
    pr.stdin.close()
    pr.wait()
    print('encoded', a.out, pr.returncode)


if __name__ == '__main__':
    main()
