"""S6 (beats 47.5 .. 56.4): 'counting on' - a giant split-flap board hanging in the void.

22 x 4 flap modules. Row 0 counts test chambers 00 -> 19 on the beat; rows 1-2 flip through random
characters and land on L09 word by word (cascade 1/16 beat per module, 2-frame flaps, mechanical
clack = hard easing). Lateral truck along the board face, then a pull back to the whole board.
55.4-56.1: every module turns edge-on like venetian blinds and the camera flies through -> S7.
Each flip is a 180-degree turn of the flap; its face text is swapped while edge-on.
Local: origin = camera position at 48, +Y toward the board.

v16 (W2): the board answers the camera. It hangs blank until we skim along its face (47.45-48.9, S5's TAIL6): each
module flips through two random characters into APERTURE SCIENCE / TEST CHAMBER 00 as we pass its column (the middle
rows ripple once and fall blank again), the LED strips flare and dust shakes off the header in our wake. Before that,
four small hanging split-flap signs on the run in (46.9-47.6) flip and swing as we rush past them.
"""
import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

COLS, ROWS = 22, 4
PX, PZ = 0.95, 1.42          # module pitch
BOARD_Y = 14.0
B_BLINDS = 55.4
GLYPHS = 'ABCDEFGHIJKLMNOPRSTUVWXYZ0123456789#%&?'


def wake_beat(x):
    """v16: the beat the wake reaches the column at x - when the camera, skimming the board from right to left (S5's
    TAIL6), is 4.5 m short of it, so the flips run ahead of us, in frame"""
    from .s05_coaster import TAIL6
    x = x + 4.5
    pts = [(b, p[0]) for b, p, *_ in TAIL6 if b >= 47.3] + [(48.9, -8.6)]
    if x >= pts[0][1]:
        return pts[0][0]
    for (b0, x0), (b1, x1) in zip(pts, pts[1:]):
        if x1 <= x <= x0:
            return b0 + (b1 - b0) * (x0 - x) / (x0 - x1)
    return 48.9 + 0.25 * (-8.6 - x)


def build(origin):
    S = stage.Set('S06_flap', 47.5, 56.4, origin, lead=2.3)      # round 2 (H4): the board hangs there, seen below from the moment we go through the iris
    with S:
        _board(S)
        _cam(S)
        _rig(S)
        if M.ART:
            _wake(S)
            _signs(S)
        S.set_exit((0, BOARD_Y + 0.5, 0))
    return S


def _center_row(s):
    s = s[:COLS]
    pad = (COLS - len(s)) // 2
    return ' ' * pad + s + ' ' * (COLS - len(s) - pad)


def _board(S):
    words, beats = D.words(9)
    up = [w.upper() for w in words]
    # rows: lyric split over two rows
    row1_words, row2_words = up[:3], up[3:]
    row1 = _center_row(' '.join(row1_words))
    row2 = _center_row(' '.join(row2_words))
    # per-character landing beat: the word's onset + cascade within the word
    def land_beats(row_words, row_str, row_beats):
        out = [None] * COLS
        start = row_str.index(row_words[0]) if row_words else 0
        x = start
        for w, b in zip(row_words, row_beats):
            for i, ch in enumerate(w):
                out[x + i] = b - 0.3 + i / 16
            x += len(w) + 1
        return out
    lb1 = land_beats(row1_words, row1, beats[:3])
    lb2 = land_beats(row2_words, row2, beats[3:])
    header = _center_row('APERTURE SCIENCE')
    count_prefix = _center_row('TEST CHAMBER 00')
    ci = count_prefix.index('00')
    case_m = M.pbr('flap_case', base=(0.012, 0.012, 0.014), rough=0.35, metal=0.5)
    flap_m = M.pbr('flap_face', base=(0.03, 0.03, 0.033), rough=0.55, metal=0.1, coat=0.3, coat_rough=0.3)
    ink = T.text_emit_mat('flap_ink', (1.0, 0.97, 0.9), 2.2)
    ink_org = T.text_emit_mat('flap_ink_org', (1.0, 0.24, 0.024), 1.65)
    st = T.Style('BarlowCondensed-SemiBold.ttf', 1.0, mat=ink)
    st.size = 0.9 / st.font.cap
    st_o = T.Style('BarlowCondensed-SemiBold.ttf', st.size, mat=ink_org)
    rnd = random.Random(19)
    # board frame + back plate
    W, H = COLS * PX, ROWS * PZ
    # v8: the back plate is one slat per row that turns edge-on with the blinds, so the turret hall shows through the
    # open board. (It was one solid plate: the camera flew through it and the lit hall appeared in one frame, 56.2.)
    for r in range(ROWS):
        sl = geo.empty(f'board_slat{r}', (0, BOARD_Y + 0.25, (ROWS / 2 - r - 0.5) * PZ))
        geo.box(f'board_back{r}', (W + 1.2, 0.3, PZ + (0.5 if r in (0, ROWS - 1) else 0.0)),
                (0, 0, 0.25 if r == 0 else (-0.25 if r == ROWS - 1 else 0.0)), mat=case_m, bev=0.05, parent=sl)
        A.spring(sl, 'rotation_euler', B_BLINDS + 0.12 + r * 0.03, (0, 0, 0), (math.radians(88), 0, 0), response=0.5, damping=0.8)
    geo.box('board_lip', (W + 1.4, 0.4, 0.12), (0, BOARD_Y - 0.1, H / 2 + 0.5), mat=M.emit('board_led', (0.78, 0.9, 1.0) if M.ART else M.ORANGE, 4.0))
    geo.box('board_lip2', (W + 1.4, 0.4, 0.12), (0, BOARD_Y - 0.1, -H / 2 - 0.5), mat=M.emit('board_led', (0.78, 0.9, 1.0) if M.ART else M.ORANGE, 4.0))
    geo.light('board_key', 'AREA', (0, BOARD_Y - 9, 7), geo.look_rot(Vector((0, 1, -0.7))), energy=700,
              color=(1.0, 0.95, 0.9), size=14, shadow=False)
    for r in range(ROWS):
        z = (ROWS / 2 - r - 0.5) * PZ
        for c in range(COLS):
            x = (c - COLS / 2 + 0.5) * PX
            # sequence of characters this module shows, with flip beats
            seq = []   # list of (beat, char)
            tw = wake_beat(x) + 0.035 * abs(r - 1.5)          # v16: the wake reaches this module
            if r == 0:
                seq.append((45.2, ' '))
                if header[c] != ' ':
                    seq += [(tw, rnd.choice(GLYPHS)), (tw + 0.11, rnd.choice(GLYPHS)), (tw + 0.22, header[c])]
                else:
                    seq += [(tw, rnd.choice(GLYPHS)), (tw + 0.11, ' ')]
            if r == 3:
                seq.append((45.2, ' '))
            if r == 1 or r == 2:
                target = (row1 if r == 1 else row2)[c]
                lb = (lb1 if r == 1 else lb2)[c]
                seq.append((45.2, ' '))
                seq += [(tw, rnd.choice(GLYPHS)), (tw + 0.11, ' ')]
                if lb is not None and target != ' ':
                    nrand = 3
                    for k in range(nrand):
                        seq.append((lb - (nrand - k) * 0.11, rnd.choice(GLYPHS)))
                    seq.append((lb, target))
            if r == 3:
                # bottom row: the chamber counter 00 -> 19 counting on the beat
                s_count = _center_row('TEST CHAMBER 00')
                seq = [(45.2, ' '), (tw, rnd.choice(GLYPHS)), (tw + 0.11, rnd.choice(GLYPHS)), (tw + 0.22, s_count[c])]
                if c in (ci, ci + 1):
                    for n in range(1, 20):
                        bb = 48.0 + n * 0.375
                        seq.append((bb, f'{n:02d}'[c - ci]))
                    seq = _dedupe(seq)
            seq.sort(key=lambda e: e[0])
            _module(f'fm{r}_{c}', (x, BOARD_Y, z), seq, st_o if r == 3 and c in (ci, ci + 1) else st,
                    case_m, flap_m, r, c)


def _dedupe(seq):
    out = [seq[0]]
    for b, ch in seq[1:]:
        if ch != out[-1][1]:
            out.append((b, ch))
    return out


def _module(name, loc, seq, sty, case_m, flap_m, r, c):
    root = geo.empty(name, loc)
    geo.box(f'{name}_case', (PX * 0.96, 0.22, PZ * 0.97), (0, 0.06, 0), mat=case_m, bev=0.02, seg=2, parent=root)
    hinge = geo.empty(f'{name}_hinge', (0, -0.08, 0), (0, 0, 0), root)
    geo.box(f'{name}_flap', (PX * 0.88, 0.03, PZ * 0.9), (0, 0, 0), mat=flap_m, bev=0.01, seg=1, parent=hinge)
    # split line across the middle
    geo.box(f'{name}_split', (PX * 0.9, 0.035, 0.012), (0, -0.002, 0), mat=case_m, parent=hinge)
    # character objects: step k lives on the front (even k) or back (odd k)
    for k, (b, ch) in enumerate(seq):
        if ch == ' ':
            continue
        face = 1 if k % 2 == 0 else -1
        rot = (math.radians(90), 0, 0) if face == 1 else (math.radians(-90), 0, 0)
        ln = T.make_line(f'{name}_k{k}', [ch], sty, loc=(0, -0.02 * face, -face * sty.font.cap * sty.size / 2),
                         rot=rot, parent=hinge)
        for gl in T.glyphs_of(ln):
            gl['glow'] = 1.0
        b_next = seq[k + 1][0] if k + 1 < len(seq) else 999
        vis0 = b - 0.03 if k > 0 else -10
        for ob in [ln['root']] + list(ln['root'].children_recursive):
            ob['_vis_range'] = (max(45.2, vis0), min(56.4, b_next + 0.03))
    # flap rotation: every step is a 180-degree turn lasting 2 frames (1/9 beat), hard ease-in
    flips = [b for b, _ in seq[1:]]

    def rot(x):
        n, extra = 0, 0.0
        for fb in flips:
            if x >= fb:
                n += 1
            elif x > fb - 0.11:
                extra = E.in_cubic(E.prog(x, fb - 0.11, fb))
        return (math.pi * (n + extra), 0, 0)
    if flips:
        A.set_seg(hinge, 'rotation_euler', 45.2, 56.4, lambda x: rot(x))
    # venetian blinds: modules turn edge-on in a wave from the center
    d = abs(c - COLS / 2) / COLS + r * 0.04
    bb = B_BLINDS + d * 0.5
    A.spring(root, 'rotation_euler', bb, (0, 0, 0), (math.radians(88), 0, 0), response=0.5, damping=0.8)


def _cam(S):
    k = S.key
    # lateral truck along the board face, close, then pull back to read it all
    # v5: one flowing S: arrive along the board, truck across it, swing back to the centre and go through the blinds
    k(48.9, (-8.6, 6.6, 1.15), (-5.6, BOARD_Y, 0.4), lens=28, fstop=3.2)
    k(50.2, (-7.4, 7.2, 1.0), (-4.6, BOARD_Y, 0.4), lens=29, fstop=3.2)                   # slow pass on the flaps
    k(51.6, (-2.6, 8.6, 0.6), (0.2, BOARD_Y, 0.3), lens=32, fstop=4.0)
    k(53.0, (3.2, 7.2, 0.25), (1.0, BOARD_Y, 0.0), lens=30, fstop=5.6)
    # v7 (G6): the whole board is a held frame again - ease in, drift 17 cm, ease out into the dive
    k(54.4, (0.78, 2.16, 0.05), (0.1, BOARD_Y, 0.0), lens=28, fstop=8)                    # the whole board
    # v8 (G1/G2): a slow push out of the hold, then a dive that gathers speed through the open blinds - between two rows
    # (z -0.3: the rows turn into horizontal slats around z = -0.71 / +0.71, the LED strip sits at z = 0)
    k(55.3, (0.45, 3.25, -0.05), (0.05, BOARD_Y + 1, -0.08), lens=28, fstop=8)          # v8: the hold is a slow push (1.1 m)
    k(55.85, (0.15, 5.0, -0.2), (0, BOARD_Y + 6, -0.4), lens=26, fstop=8)
    k(56.3, (0.0, 10.0, -0.28), (0, BOARD_Y + 10, -0.9), lens=24, fstop=8)
    k(56.75, (0.0, BOARD_Y + 1.5, -0.32), (0, BOARD_Y + 14, -1.6), lens=24, fstop=8)
    # v8 (G1): a softer arrival in the hold and a slow start out of it (the user: the camera 'stops too forcibly')
    C.accent(54.4, 0.6)
    C.accent(55.3, 0.45)


def _rig(S):
    """what holds the board: gantry arms, cables, LED strips between the rows, a row of chamber signs that light with the
    count, dust shaken loose by the flaps, and Rattmann's tally of the chambers on the sill."""
    W, H = COLS * PX, ROWS * PZ
    blk = M.black_metal()
    # sill and header beams, arms back to the shaft
    geo.box('rig_sill', (W + 1.6, 0.5, 0.9), (0, BOARD_Y + 0.2, -H / 2 - 1.15), mat=blk, bev=0.04)
    geo.box('rig_head', (W + 1.6, 0.5, 1.3), (0, BOARD_Y + 0.2, H / 2 + 1.35), mat=blk, bev=0.04)
    for sx in (-1, 1):
        geo.cyl(f'rig_arm{sx}', 0.55, 90.0, 16, (sx * (W / 2 - 2.0), BOARD_Y + 45.4, -1.0), (math.radians(90), 0, 0), blk)
        geo.box(f'rig_post{sx}', (0.7, 0.6, H + 3.6), (sx * (W / 2 + 0.75), BOARD_Y + 0.25, 0.1), mat=blk, bev=0.04)
    rnd = random.Random(4)
    for i in range(9):
        x = -W / 2 + 1.2 + i * (W - 2.4) / 8
        FX.cable(f'rig_cab{i}', (x, BOARD_Y + 0.3, H / 2 + 2.0), (x * 0.3 + rnd.uniform(-2, 2), BOARD_Y + 14, 24.0), rnd.uniform(1.0, 3.0),
                 rnd.uniform(0.03, 0.06))
    # LED strips between the rows
    leds = FX.blink_mat('flap_leds', colors=((1.0, 0.5, 0.1), (1.0, 0.5, 0.1), (0.25, 1.0, 0.35), (1.0, 0.15, 0.08)), cell=0.12, rate=2.0,
                        duty=0.4, strength=6.0, off=0.01)
    for r in range(ROWS + 1):
        z = (ROWS / 2 - r) * PZ
        geo.box(f'flap_led{r}', (W, 0.02, 0.035), (0, BOARD_Y - 0.06, z), mat=leds)
    # chamber signs: one per count, lighting as the counter passes it
    counts = [48.0 + n * 0.375 for n in range(1, 20)]
    fig = M.pbr('sign_fig', (0.01, 0.01, 0.012), 0.6)
    for n, b in enumerate(counts):
        x = -W / 2 + 0.55 + n * (W - 1.1) / 18
        z = H / 2 + 1.35
        sm = M.emit(f'sign_m{n}', (1.0, 0.96, 0.88), 0.12)
        FX.key_emit(sm, 47.5, 56.4, lambda x_, b=b: 0.12 + 5.0 * E.smooth(E.prog(x_, b - 0.03, b + 0.04)) + 9.0 * E.pulse(x_, b, 0.02, 0.3))
        geo.box(f'sign{n}', (0.86, 0.05, 0.86), (x, BOARD_Y - 0.08, z), mat=sm, bev=0.02)
        P.pictogram(f'sign_fig{n}', 'chell', 0.62, fig, (x, BOARD_Y - 0.12, z - 0.31), (math.radians(90), 0, 0), depth=0.012)
    # tally on the sill: one chalk stroke per chamber
    DD.tally(19, (-3.6, BOARD_Y - 0.06, -H / 2 - 1.15), (1, 0, 0), (0, 0, 1), 0.5, beats=[b + 0.02 for b in counts], color=DD.CHALK,
             glow=2.5, dur=0.22)
    # dust shaken loose from the header when a word lands
    w9, b9 = D.words(9)
    for i, b in enumerate(b9):
        FX.burst(f'flap_dust{i}', 50, (rnd.uniform(-6, 6), BOARD_Y - 0.3, H / 2 + 0.6), b=b, life=2.2, speed=0.5, spread=1.0,
                 direction=(0, -0.3, -0.5), gravity=2.2, drag=1.5, size=0.02, box=(8, 0.2, 0.1), seed=60 + i,
                 mat=M.emit('flap_dustm', (0.8, 0.7, 0.55), 1.2))



def _wake(S):
    """v16 (W2): what the pass shakes loose - the LED strips flare and dust falls off the header behind us"""
    W, H = COLS * PX, ROWS * PZ
    rnd = random.Random(616)
    for i, x in enumerate((8.0, 4.0, 0.0, -4.0, -8.0)):
        tb = wake_beat(x)
        FX.burst(f'wake_dust{i}', 40, (x, BOARD_Y - 0.3, H / 2 + 0.6), b=tb + 0.05, life=1.8, speed=0.7, spread=1.0,
                 direction=(0.6, -0.4, -0.4), gravity=2.2, drag=1.4, size=0.02, box=(2.5, 0.2, 0.1), seed=700 + i,
                 mat=M.emit('flap_dustm', (0.8, 0.7, 0.55), 1.2))
    for r in range(ROWS + 1):
        z = (ROWS / 2 - r) * PZ
        for j in range(11):                                  # eleven segments light one after another behind the camera
            x = (j - 5) * W / 11
            m = M.emit(f'wake_led{r}_{j}', (0.78, 0.9, 1.0), 0.0)
            tb = wake_beat(x)
            FX.key_emit(m, 45.2, 50.5, lambda b, tb=tb: 14.0 * E.pulse(b, tb, 0.03, 0.5))
            seg = geo.box(f'wake_led{r}_{j}', (W / 11 - 0.04, 0.025, 0.04), (x, BOARD_Y - 0.075, z), mat=m)
            seg['_vis_range'] = (45.2, 50.5)


SIGNS = [  # (text, centre in S6 coordinates, yaw (deg), beat we pass it, side the wake pushes it to)
    ('LIFT 03', (-1.2, -16.0, 2.4), 30.0, 46.48, -1),
    ('TEST 01', (12.3, -8.0, -0.2), -40.0, 46.78, 1),
    ('SECTOR 7', (9.6, 1.8, 2.3), 40.0, 47.02, -1),
    ('GATE 19', (20.0, 4.0, 0.8), -70.0, 47.22, 1),
]


def _signs(S):
    """v16 (W2): four small split-flap signs hung on cables in the run-in. Each shows a blank face until the camera rushes
    past; then its flaps rattle through two random characters into its text (a wave from the near end), and the whole sign
    swings on its cables in our wake and settles."""
    sc = 0.62
    case_m = M.pbr('flap_case', base=(0.012, 0.012, 0.014), rough=0.35, metal=0.5)
    flap_m = M.pbr('flap_face', base=(0.03, 0.03, 0.033), rough=0.55, metal=0.1, coat=0.3, coat_rough=0.3)
    ink = T.text_emit_mat('flap_ink', (1.0, 0.97, 0.9), 2.2)
    st = T.Style('BarlowCondensed-SemiBold.ttf', 1.0, mat=ink)
    st.size = 0.9 / st.font.cap
    blk = M.black_metal()
    rnd = random.Random(1906)
    for si, (text, c, yaw, b_pass, side) in enumerate(SIGNS):
        n = len(text) + 2
        top = Vector(c) + Vector((0, 0, 0.5 * PZ * sc + 6.0))     # the pendulum's pivot: 6 m of cable above the sign
        piv = geo.empty(f'sign{si}_piv', tuple(top), (0, 0, math.radians(yaw)))
        root = geo.empty(f'sign{si}', (0, 0, -6.0 - 0.5 * PZ * sc), parent=piv)
        root.scale = (sc, sc, sc)
        w = n * PX
        geo.box(f'sign{si}_frame', (w + 0.5, 0.36, PZ + 0.4), (0, 0.1, 0), mat=case_m, bev=0.05, parent=root)
        geo.box(f'sign{si}_bar', (w + 0.9, 0.2, 0.16), (0, 0.0, PZ / 2 + 0.34), mat=blk, bev=0.03, parent=root)
        for sx in (-1, 1):
            geo.cyl(f'sign{si}_cab{sx}', 0.025 / sc, 6.0 / sc, 6, (sx * (w / 2 + 0.2), 0, PZ / 2 + 0.34 + 3.0 / sc), mat=blk, parent=root)
        led = M.emit(f'sign{si}_led', (0.78, 0.9, 1.0), 0.0)
        FX.key_emit(led, 45.2, 49.0, lambda b, bp=b_pass: 0.6 + 12.0 * E.pulse(b, bp, 0.03, 0.6))
        geo.box(f'sign{si}_led', (w, 0.03, 0.05), (0, -0.09, -PZ / 2 - 0.12), mat=led, parent=root)
        padded = ' ' + text + ' '
        for k_, ch in enumerate(padded):
            x = (k_ - (n - 1) / 2) * PX
            order = k_ if side < 0 else n - 1 - k_           # the near end first
            tb = b_pass - 0.06 + 0.035 * order
            seq = [(45.2, ' ')]
            if ch != ' ':
                seq += [(tb, rnd.choice(GLYPHS)), (tb + 0.11, rnd.choice(GLYPHS)), (tb + 0.22, ch)]
            _sign_module(f'sign{si}_m{k_}', (x, 0, 0), seq, st, case_m, flap_m, root)
        # the swing: kicked by the wake toward `side`, a damped pendulum (6 m: ~2.5 s period -> 4 beats)
        amp = math.radians(9.0)

        def swing(b, bp=b_pass, side=side, yaw=yaw):
            t = b - bp
            a = 0.0 if t <= 0 else amp * math.sin(2 * math.pi * t / 4.0) * math.exp(-t / 3.0) * (1 - math.exp(-t / 0.08))
            return (0.0, side * a, math.radians(yaw))
        A.set_seg(piv, 'rotation_euler', 45.2, 52.0, swing, init=(0, 0, math.radians(yaw)))
        for o in [piv] + list(piv.children_recursive):
            o['_vis_range'] = (45.2, 52.0)


def _sign_module(name, loc, seq, st, case_m, flap_m, parent):
    """one flap module of a hanging sign (S6's module without the venetian-blind turn)"""
    root = geo.empty(name, loc, parent=parent)
    geo.box(f'{name}_case', (PX * 0.96, 0.22, PZ * 0.97), (0, 0.06, 0), mat=case_m, bev=0.02, seg=2, parent=root)
    hinge = geo.empty(f'{name}_hinge', (0, -0.08, 0), (0, 0, 0), root)
    geo.box(f'{name}_flap', (PX * 0.88, 0.03, PZ * 0.9), (0, 0, 0), mat=flap_m, bev=0.01, seg=1, parent=hinge)
    geo.box(f'{name}_split', (PX * 0.9, 0.035, 0.012), (0, -0.002, 0), mat=case_m, parent=hinge)
    for k, (b, ch) in enumerate(seq):
        if ch == ' ':
            continue
        face = 1 if k % 2 == 0 else -1
        rot = (math.radians(90), 0, 0) if face == 1 else (math.radians(-90), 0, 0)
        ln = T.make_line(f'{name}_k{k}', [ch], st, loc=(0, -0.02 * face, -face * st.font.cap * st.size / 2), rot=rot, parent=hinge)
        for gl in T.glyphs_of(ln):
            gl['glow'] = 1.0
        b_next = seq[k + 1][0] if k + 1 < len(seq) else 999
        for ob in [ln['root']] + list(ln['root'].children_recursive):
            ob['_vis_range'] = (max(45.2, b - 0.03), min(52.0, b_next + 0.03))
    flips = [b for b, _ in seq[1:]]

    def rot(x):
        n, extra = 0, 0.0
        for fb in flips:
            if x >= fb:
                n += 1
            elif x > fb - 0.11:
                extra = E.in_cubic(E.prog(x, fb - 0.11, fb))
        return (math.pi * (n + extra), 0, 0)
    if flips:
        A.set_seg(hinge, 'rotation_euler', 45.2, 52.0, lambda x: rot(x))
