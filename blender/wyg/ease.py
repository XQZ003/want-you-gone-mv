"""Easing on normalized progress 0->1, plus physical springs in beat time.

Apple-style: cubic-bezier curves and critically/under-damped springs.
Pixar-style: anticipation (a small wind-up against the motion), overshoot, settle.
"""
import math


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def prog(b, b0, b1):
    """normalized progress of beat b inside [b0, b1]"""
    if b1 == b0:
        return 1.0 if b >= b1 else 0.0
    return clamp01((b - b0) / (b1 - b0))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp01(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def in_cubic(t):
    t = clamp01(t); return t * t * t


def out_cubic(t):
    t = clamp01(t); return 1 - (1 - t) ** 3


def inout_cubic(t):
    t = clamp01(t)
    return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def out_quint(t):
    t = clamp01(t); return 1 - (1 - t) ** 5


def inout_quint(t):
    t = clamp01(t)
    return 16 * t ** 5 if t < .5 else 1 - (-2 * t + 2) ** 5 / 2


def out_expo(t):
    t = clamp01(t)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def in_expo(t):
    t = clamp01(t)
    return 0.0 if t <= 0 else 2 ** (10 * t - 10)


def inout_expo(t):
    t = clamp01(t)
    if t <= 0: return 0.0
    if t >= 1: return 1.0
    return 2 ** (20 * t - 10) / 2 if t < .5 else (2 - 2 ** (-20 * t + 10)) / 2


def in_back(t, s=1.70158):
    """anticipation: dips below 0 before accelerating"""
    t = clamp01(t)
    return (s + 1) * t ** 3 - s * t * t


def out_back(t, s=1.70158):
    t = clamp01(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t * t


def inout_back(t, s=1.70158):
    """Pixar wind-up + overshoot in one curve"""
    t = clamp01(t)
    c2 = s * 1.525
    if t < .5:
        return ((2 * t) ** 2 * ((c2 + 1) * 2 * t - c2)) / 2
    return ((2 * t - 2) ** 2 * ((c2 + 1) * (t * 2 - 2) + c2) + 2) / 2


def cubic_bezier(x1, y1, x2, y2):
    """CSS cubic-bezier timing function -> f(t)"""
    def bx(u): return 3 * x1 * u * (1 - u) ** 2 + 3 * x2 * u * u * (1 - u) + u ** 3
    def by(u): return 3 * y1 * u * (1 - u) ** 2 + 3 * y2 * u * u * (1 - u) + u ** 3
    def dbx(u): return 3 * x1 * (1 - u) ** 2 + 6 * (x2 - x1) * u * (1 - u) + 3 * (1 - x2) * u * u

    def f(t):
        t = clamp01(t)
        u = t
        for _ in range(8):
            d = dbx(u)
            if abs(d) < 1e-6:
                break
            u -= (bx(u) - t) / d
            u = clamp01(u)
        return by(u)
    return f


# Apple HIG-like curves
apple_ease = cubic_bezier(0.25, 0.1, 0.25, 1.0)
apple_out = cubic_bezier(0.2, 0.8, 0.2, 1.0)      # "emphasized decelerate"
apple_inout = cubic_bezier(0.65, 0.0, 0.35, 1.0)
swift = cubic_bezier(0.4, 0.0, 0.2, 1.0)           # material standard


def spring(t_beats, response=0.6, damping=0.7):
    """SwiftUI-like spring step response in beat time.
    response = period of the undamped oscillation in beats; damping = damping fraction."""
    if t_beats <= 0:
        return 0.0
    w = 2 * math.pi / response
    z = damping
    if z >= 1:
        return 1 - math.exp(-w * t_beats) * (1 + w * t_beats)
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * t_beats) * (math.cos(wd * t_beats) + (z * w / wd) * math.sin(wd * t_beats))


def antic_spring(t_beats, response=0.6, damping=0.65, antic=0.12, antic_len=0.25):
    """Anticipation (wind-up against the motion for antic_len beats) then a spring out.
    Returns progress (starts 0, dips to -antic, springs past 1, settles at 1)."""
    if t_beats <= 0:
        return 0.0
    if t_beats < antic_len:
        u = t_beats / antic_len
        return -antic * math.sin(u * math.pi * 0.5) ** 2
    u = t_beats - antic_len
    # continue from -antic toward 1 with the spring
    return -antic + (1 + antic) * spring(u, response, damping)


def pulse(b, at, attack=0.04, decay=0.5):
    """0 before `at`, fast rise, exponential-ish decay (beats)"""
    d = b - at
    if d < 0:
        return 0.0
    if d < attack:
        return smooth(d / attack)
    return math.exp(-(d - attack) / max(decay, 1e-6) * 3)


def window(b, b0, b1, fade_in=0.25, fade_out=0.25, ein=smooth, eout=smooth):
    """1 inside [b0,b1] with eased edges"""
    if b < b0 or b > b1:
        return 0.0
    a = ein(prog(b, b0, b0 + fade_in)) if fade_in > 0 else 1.0
    c = 1 - eout(prog(b, b1 - fade_out, b1)) if fade_out > 0 else 1.0
    return min(a, c)


def breathe(b, period=4.0, phase=0.0):
    """-1..1 slow sine for idle 'breathing'"""
    return math.sin(2 * math.pi * (b / period + phase))


# --- value noise for camera shake / organic drift -----------------------------------------
def _hash(i, seed):
    x = (i * 374761393 + seed * 668265263) & 0xFFFFFFFF
    x = (x ^ (x >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 32767.5 - 1.0


def noise1(x, seed=0):
    i = math.floor(x)
    f = x - i
    a, b = _hash(i, seed), _hash(i + 1, seed)
    return a + (b - a) * smoother(f)


def fbm(x, seed=0, octaves=3):
    s, amp, fr, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        s += amp * noise1(x * fr, seed + 17 * o)
        norm += amp
        amp *= 0.5
        fr *= 2.03
    return s / norm


EASES = {k: v for k, v in globals().items() if callable(v) and not k.startswith('_')}
