"""Timebase. Everything in the film is written in beats.
100 BPM, 30 fps -> 18 frames per beat; beat 0 lands on frame 14 (zero-based).
The delivery audio is the source FLAC with its first 0.0103 s trimmed."""
FPS = 30
FPB = 18
F0 = 14
N_FRAMES = 4551          # v10 B1: round 2: end on beat 252 (frame 4550); was 4623 = beat 256; the amber screen-to-end lasts 9.96 seconds.
BPM = 100.0


def fr(b):
    """beat -> frame (float)"""
    return F0 + FPB * b


def bt(f):
    """frame -> beat"""
    return (f - F0) / FPB


B_FIRST = bt(0)
B_LAST = bt(N_FRAMES - 1)
