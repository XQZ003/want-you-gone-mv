"""v16: chorus 1's run to the board (45.25-48.9) is shaped by hand now (W2), so the warp leaves it alone.

v15 (V4, the user: "整体运镜节奏和角色动画节拍可以优化下，现在运镜有些地方太平缓了缺少节奏感"): the camera breathes with the bars.

The path stays where it is. What changes is how fast the camera travels along it: wyg/cam.py evaluates the path at
b + offset(b) instead of b. Inside each section below the offset is a sine of the bar (or half-bar) that is ZERO ON EVERY
BAR LINE, so the camera is exactly where v14 put it on every downbeat - every transition that falls on a bar line is
untouched - and in between it surges just after the downbeat and eases toward the next one (speed x (1 + A cos ...)).
Sections fade in and out over FADE beats and leave out the holds the film relies on (the cake, the flap board, the
turret volley, the GONE burn, the gallery overlay, the bell jar, the high-five), the macro opening, the lift's last
climb and the ending. No kicks, no shake, nothing per beat (skills/oneshot-3d-mv rule 1): one surge a bar, two a bar
only in the funnel. s14 and s22 get their entries after they are rebuilt (V7, V2).

Timebase: beat = (frame - 14) / 18 (100 BPM, 30 fps), bars on multiples of 4 beats.
"""
import math

# (b0, b1, period in beats, amplitude A (speed +-A), peak phase in the period)
SECTIONS = [
    (9.0, 22.0, 4, 0.12, 0.10),      # s00 GLaDOS: gentle surges with her lines (after the macro)
    (24.0, 28.0, 2, 0.16, 0.08),     # s03 the laughing corridor: HA on the eighths, two surges a bar
    (31.6, 35.0, 4, 0.12, 0.10),     # s04 into the cake room (hold 35.4-37.2 left alone)
    (37.6, 39.4, 4, 0.12, 0.10),
    (40.0, 44.9, 4, 0.18, 0.08),     # chorus 1: the coaster fall (v16: up to the punch; the run after it is by hand)
    (49.2, 54.0, 4, 0.22, 0.08),     # s06 the flap board (hold 54.4-55.3 left alone)
    (64.0, 67.3, 4, 0.18, 0.10),     # s08 the grill (GONE burn 67.7-69.6 left alone)
    (72.0, 76.8, 4, 0.12, 0.10),     # s09 the gallery (overlay 77.2-80.45 left alone)
    (81.0, 85.0, 4, 0.12, 0.10),     #     (bell jar 85.4-87.1 left alone)
    (87.5, 90.5, 4, 0.12, 0.10),
    (92.0, 99.0, 4, 0.18, 0.08),     # s11 the ring tunnel
    (100.5, 107.5, 4, 0.18, 0.08),   # s12 the relaxation centre
    (108.5, 115.5, 4, 0.25, 0.08),   # chorus 2: the vault, the countdown
    (131.6, 136.4, 4, 0.20, 0.08),   # s16 the lift down
    (137.5, 151.0, 8, 0.06, 0.15),   # s17 the vigil: one slow breath a phrase (tender, kept calm)
    (152.5, 158.6, 4, 0.12, 0.10),   # s18 robots in the rain: no drums until 158.25 - a light breath
    (157.6, 161.8, 4, 0.25, 0.08),   #     the drums are back (high-five 162.2-164 left alone)
    (164.6, 175.6, 4, 0.18, 0.10),   # s20 delete: the lateral drift only (no push-in, P6)
    (187.0, 192.5, 2, 0.35, 0.05),   # s23 the funnel: pulled up in pulses, two a bar
    (194.0, 200.4, 8, 0.06, 0.20),   # s24 the moon float: barely
    (201.0, 206.0, 4, 0.12, 0.10),   # s25 up the shaft to the opera
    (206.4, 211.2, 4, 0.10, 0.10),   #     the opera's slow arc (v10: 'too dizzy' - kept gentle)
    (216.6, 222.0, 4, 0.10, 0.10),   # s27 the shed
]
FADE = 0.75


def _window(b, b0, b1, f):
    if b <= b0 or b >= b1:
        return 0.0
    u = min(1.0, (b - b0) / f, (b1 - b) / f)
    return u * u * (3 - 2 * u)


def offset(b):
    """beats to add to b when evaluating the camera path (|offset| < 0.25 beat)"""
    d = 0.0
    for b0, b1, period, amp, ph in SECTIONS:
        if not amp or not b0 < b < b1:
            continue
        phi = (b % period) / period
        d += _window(b, b0, b1, FADE) * amp * period / (2 * math.pi) * (math.sin(2 * math.pi * (phi - ph)) + math.sin(2 * math.pi * ph))
    return d


def warp(b):
    return b + offset(b)
