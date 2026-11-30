"""S0-S2  (beats -0.8 .. 24): GLaDOS wakes.

S0  macro on the optic: boot log typed on a HUD plane in front of the lens, rack focus to the
    iris, blades open with anticipation on beats 6-8.
S1  L01-L02 (v3): the pull-back is two pushes with a settle and a hold after each (8-10.5, 12-14.5).
    No floating words: the floor of panels ripples outward (v8: the amber telemetry rings are gone)
    every time she starts a phrase, hanging monitors show her voice as a bar graph.
S2  L03: a slow 46-degree orbit (16-20) and a hold (20-22); red alarm light on the 6th and the last
    word, and Rattmann chalks two tally strokes on the door. The head tracks the camera.
    Then the camera dashes past her face into the wall whose panels flip open (22.75-23.9) -> S3.
Local frame: floor z=0, eye at (0,0,6) looking -Y. Chamber: cylinder r=22 centered (0,2,0).
"""
import math
import random
from mathutils import Vector, Matrix, Euler
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD
from ..tb import fr

EYE = Vector((0, 0, 6.0))
# v10 (G13): with the game's GLaDOS our optic sits in her eye slot at half size; everything in the macro opening (the
# camera, its focus, the boot log, the motes) is scaled about the eye by the same factor (f-numbers by its inverse)
MACRO = P.G_OPTIC if P.p2.available('glados_full') else 1.0
DOOR = {}
HEADC = Vector((0, 0.9, 6.3))

BOOT = [
    'APERTURE SCIENCE  //  ENRICHMENT CENTER',
    'GLaDOS  v3.11  ....  COLD BOOT',
    '> personality core ...... RESTORED',
    '> caroline.sys .......... [LOCKED]',
    '> test subject: CHELL ... ALIVE',
    '> neurotoxin reserve .... 000%',
    '> sarcasm module ........ 100%',
]


def build(origin=None):
    S = stage.Set('S00_glados', -1.0, 24.6, origin)
    with S:
        _chamber(S)
        G = P.glados('GLaDOS', loc=EYE, ceiling=9.5, idle_from=(8.6, 10.0))     # v10: still while the macro looks into her eye
        _eye_anim(G)
        _boot_log(S, G)
        _dust(S)
        _cam(S)
        _floor_field(S)
        _monitors(S)
        _alarm(S)
        _dress(S)
        _head_track(G)
        _head_rings(S, G)          # v9 (G1)
        _hanging_cables(S, G)      # v9 (G1)
        from .. import p2
        p2.copy('core_arms', 'chamber_core_arms', loc=(10, 2, 0), scale=0.65, action='@BindPose')
        p2.copy('glados_chamber_lightpanels', 'chamber_lightpanels', loc=(0, 2, 17.5), scale=0.8)
        C.focus_points([(-1.0, 4.3, 5.9, S.P(EYE + Vector((0, -0.068 * MACRO, 0))))])   # boot log plane, then rack to iris
        S.set_exit((-21.62, -2.0, 6.5), (0, 0, 90))
    return S


# ----------------------------------------------------------------------------- environment
def _chamber(S):
    blk = M.pbr('chamber_panel', base=(0.035, 0.036, 0.04), rough=0.42, metal=0.55, noise_rough=0.12, noise_scale=3,
                bump=0.08, bump_scale=40)
    seam = M.emit('chamber_seam', (0.75, 0.85, 1.0), 3.0)
    floor = M.pbr('chamber_floor', base=(0.02, 0.021, 0.024), rough=0.18, metal=0.2, noise_rough=0.08, noise_scale=2)
    # v6: the wall itself is now a field of panels on pistons, like the floor (see _wall_field)
    R, cols, rows, ph = 22.0, 72, 9, 2.0
    cx, cy = 0.0, 2.0
    # vertical light seams every 6 columns
    for c in range(0, cols, 6):
        a = 2 * math.pi * c / cols
        x, y = cx + (R - 0.08) * math.cos(a), cy + (R - 0.08) * math.sin(a)
        if x < -18 and -6 < y < 2:
            continue
        geo.box(f'seam{c}', (0.05, 0.05, rows * ph), (x, y, rows * ph / 2), (0, 0, a), seam)
    # floor, ceiling
    geo.cyl('chamber_floor', R + 0.5, 0.2, 128, (cx, cy, -0.1), mat=floor)
    ceil = geo.cyl('chamber_ceil', R + 0.5, 0.2, 128, (cx, cy, rows * ph + 0.1), mat=blk)
    # flip-panel door: 4x4 panels, hinged on their left edge, flipping in a wave
    door_m = M.pbr('door_panel', base=(0.04, 0.041, 0.045), rough=0.4, metal=0.5)
    n = 4
    size = 7.0 / n
    for i in range(n):
        for j in range(n):
            y = -5.5 + (i + 0.5) * size
            z = 3.0 + (j + 0.5) * size
            hinge = geo.empty(f'door_h{i}{j}', (-21.62, y - size / 2, z))
            pnl = geo.box(f'door_p{i}{j}', (0.12, size - 0.06, size - 0.06), (0, size / 2, 0), mat=door_m, bev=0.02,
                          parent=hinge)
            DOOR[(i, j)] = pnl
            # flip wave from the center outward
            d = abs(i - 1.5) + abs(j - 1.5)
            b0 = 22.75 + d * 0.125
            A.spring(hinge, 'rotation_euler', b0, (0, 0, 0), (0, 0, math.radians(100)), response=0.55,
                     damping=0.75, antic=0.06, antic_len=0.2)
    # the bright tunnel mouth behind the door (belongs to S3 visually; a glow card here)
    # lighting
    geo.light('key', 'AREA', (0, -4, 17.5), (0, 0, 0), energy=600 if M.ART else 3000, color=(0.85, 0.9, 1.0), size=6)
    geo.light('rimL', 'SPOT', (-7, 9, 13), geo.look_rot(Vector((0, 0.5, 6.5)) - Vector((-7, 9, 13))), energy=9000,
              color=(0.55, 0.7, 1.0), spot=30, blend=0.6, radius=0.4)
    geo.light('rimR', 'SPOT', (8, 8, 12), geo.look_rot(Vector((0, 0.8, 6.8)) - Vector((8, 8, 12))), energy=7000,
              color=(1.0, 0.72, 0.45), spot=28, blend=0.6, radius=0.4)
    fl = geo.light('fill', 'AREA', (0, -14, 5), geo.look_rot(Vector((0, 1, -0.05))), energy=120 if M.ART else 900, color=(0.8, 0.85, 1.0),
                   size=10)
    fl.data.specular_factor = 0.15
    # atmosphere
    vol = geo.box('chamber_haze', (44, 44, 18), (cx, cy, 9), mat=M.volume('haze_cool', (0.85, 0.9, 1.0), 0.0055, 0.45))


# ----------------------------------------------------------------------------- optic
def _eye_anim(G):
    eye = G['eye']
    iris = eye['iris']
    # openness u in [0, 4]: closed pinhole -> wide. wake-up with anticipation at 6-8
    def u(b):
        if b < 5.5:
            if M.ART and b > 4.5:      # v13 (Q1): after the boot log the iris runs a self-test - three quick checks of the blades - instead of sitting still
                return 0.6 + 0.08 * E.breathe(b, 2.0) + 0.22 * E.pulse(b, 4.62, 0.05, 0.16) - 0.16 * E.pulse(b, 4.92, 0.05, 0.16) + 0.3 * E.pulse(b, 5.2, 0.06, 0.2)
            return 0.6 + 0.08 * E.breathe(b, 2.0)
        if b < 6.5:  # anticipation: squeeze tighter
            return 0.6 - 0.45 * E.inout_cubic(E.prog(b, 5.5, 6.5))
        if b < 12:
            # half open on the downbeat (blades frame the light), fully open as the camera pulls away
            p = E.antic_spring(b - 6.5, response=0.9, damping=0.55, antic=0.0, antic_len=0.01)
            half = 0.15 + (0.72 - 0.15) * p
            return half + (3.1 - 0.72) * E.smooth(E.prog(b, 8.2, 10.5))
        if M.ART:
            return 3.1 + 0.08 * E.breathe(b, 4.0)          # v15 (V5): the face from here on is the score below
        # v8 (G7): the iris tightens while she leans in (16.5) and snaps narrow on the two red words
        lean = E.smooth(E.prog(b, 16.3, 17.4)) * (1 - E.smooth(E.prog(b, 21.4, 22.6)))
        return 3.1 + 0.12 * E.breathe(b, 4.0) - 0.5 * lean - 1.1 * E.pulse(b, 19.5, 0.15, 1.1) - 1.5 * E.pulse(b, 20.75, 0.15, 1.4)
    if M.ART:
        # v15 (V5, the user: "眼睛光圈作为情感表现现在做的也不够好"): the iris acts each line (lyrics.json L0-L2 word
        # beats). Deltas from the open eye, so the boot, the self-test and the opening are v14's to the frame.
        from .. import act as ACT
        mood = ACT.iris_states([(-1.0, 3.1, 1.0),
                                (10.0, 1.75, 0.5),     # L0's last word: she finds us - the lens closes onto us and hunts
                                (12.25, 3.15, 1.1),    # L1: feigned warmth - opens wide, slowly, and brightens
                                (14.5, 1.0, 0.35),     # L1's last word: the mask slips - a squint of contempt
                                (15.6, 2.1, 0.8),      # watching
                                (16.5, 1.45, 0.55),    # L2: the stare, as she lowers her head to us
                                (20.1, 1.25, 0.5),     # between the two red words, still narrowed
                                (21.7, 2.6, 0.9)])     # she lets it go: an exhale before we dash past
        snaps = [(19.5, 0.35, 0.17, 0.15, 0.5),       # first red word: a stab - nearly shut in 3 frames
                 (20.75, 0.18, 0.15, 0.25, 0.65)]     # second: harder and longer
        blinks = [11.0, 23.05]                        # punctuation: L0's end; a dismissive blink as we leave
        state = lambda b: u(b) + (mood(b) - 3.1) * E.smooth(E.prog(b, 9.6, 10.0))
        face = ACT.iris_score(state, snaps=snaps, blinks=blinks, hunts=[(10.0, 0.32), (16.5, 0.18)])
        P.animate_aperture(iris, face, -1.0, 24.6)
    else:
        P.animate_aperture(iris, u, -1.0, 24.6)
    if M.ART:
        # The cover glass carries two arcs of focus indices. The test scans them once as the blades close.
        for j in range(7):
            a = math.radians(143 + 12 * j)
            t = 4.7 + 0.235 * j
            ink = M.emit(f'optic_test_index{j}', (1.0, 0.49, 0.14), 0)
            FX.key_emit(ink, 4.48, 8.24, lambda b, t=t:
                        (0.85 * E.smooth(E.prog(b, t, t + 0.16)) + 0.8 * E.pulse(b, t, 0.14, 0.42))
                        * (1 - E.smooth(E.prog(b, 7.5, 8.18))))
            for side in (-1, 1):
                length = 0.006 if j % 3 == 0 else 0.0036
                mark = geo.box(f'optic_index{side}_{j}', (length, 0.00025, 0.00075),
                               (side * 0.042 * math.cos(a), -0.025, side * 0.042 * math.sin(a)),
                               (0, -a, 0), ink, parent=eye['root'])
                mark['_vis_range'] = (4.46, 8.25)
    # glow pulse: dim before waking, flare at 8
    gm = eye['glow'].data.materials[0]

    def glow(b):
        # dim while the iris is wide open in macro (it fills the frame), full strength once we pull back
        near = 1 - E.smooth(E.prog(b, 8.6, 10.0))
        base = 1.6 + 2.4 * E.smooth(E.prog(b, 6.0, 8.0))
        v = base + 3.0 * E.pulse(b, 8.0, 0.05, 1.2) + 0.35 * E.breathe(b, 2.0)
        return v * (1 - 0.72 * near * E.smooth(E.prog(b, 6.8, 7.6)))

    def lamp(b):
        return ((9.0 - 5.8 * E.smooth(E.prog(b, 4.35, 5.0)) * (1 - E.smooth(E.prog(b, 7.72, 8.55))) if M.ART else 1.0)
                * (1 + 5 * E.smooth(E.prog(b, 6, 8)) + 8 * E.pulse(b, 8, 0.05, 1.0)))
    if M.ART:
        # v15 (V5): the light follows the face - warmer and brighter for the false warmth of L1, a little dimmer under the
        # contempt, a flash on each stab, out while a blink is shut
        from .. import act as ACT
        warm = lambda b: 1 + 0.25 * E.window(b, 12.25, 14.45, 0.8, 0.3) - 0.15 * E.window(b, 14.5, 15.6, 0.2, 0.5)
        snaps = [(19.5, 0.35, 0.17, 0.15, 0.5), (20.75, 0.18, 0.15, 0.25, 0.65)]
        glow = ACT.glow_score(lambda b, g0=glow: g0(b) * warm(b), snaps=snaps, blinks=[11.0, 23.05], flash=0.7)
        lamp = ACT.glow_score(lambda b, l0=lamp: l0(b) * warm(b), snaps=snaps, blinks=[11.0, 23.05], flash=0.9)
    A.set_seg(gm.node_tree, M.socket_path('EM', 'Strength'), -1, 24.6, glow)
    A.set_seg(eye['light'].data, 'energy', -1, 24.6, lamp)


def _boot_log(S, G):
    st = T.Style('SourceCodePro-Medium.ttf', size=1.0, mat=T.text_emit_mat('boot_amber', M.AMBER, 2.4))
    cap = 0.0013
    st.size = cap / st.font.cap
    line_h = 0.0027        # v3: the whole block has to fit the 2.39 band
    root = geo.empty('boot_root', EYE + Vector((0, -0.068 * MACRO, 0.0)), (math.radians(90), 0, 0), scale=MACRO)
    width = max(len(s) for s in BOOT) * st.font.adv('M') * st.size
    if M.ART:
        # Smoked HUD glass behind the type attenuates the hot optic. Feather the edge into the real lens.
        tint = M.emit_fade('boot_tinted_glass', (0.012, 0.015, 0.018), 0.7)
        tree = tint.node_tree
        uv = tree.nodes.new('ShaderNodeTexCoord')
        sep = tree.nodes.new('ShaderNodeSeparateXYZ')
        tree.links.new(uv.outputs['UV'], sep.inputs[0])
        masks = []
        for axis in ('X', 'Y'):
            edge = tree.nodes.new('ShaderNodeMath')
            edge.operation = 'PINGPONG'
            edge.inputs[1].default_value = 0.5
            tree.links.new(sep.outputs[axis], edge.inputs[0])
            feather = tree.nodes.new('ShaderNodeMath')
            feather.operation = 'MULTIPLY'
            feather.use_clamp = True
            feather.inputs[1].default_value = 12
            tree.links.new(edge.outputs[0], feather.inputs[0])
            masks.append(feather.outputs[0])
        mask = tree.nodes.new('ShaderNodeMath')
        mask.operation = 'MULTIPLY'
        for n, end in enumerate(masks):
            tree.links.new(end, mask.inputs[n])
        fade = tree.nodes.new('ShaderNodeMath')
        fade.name = 'boot_filter'
        fade.operation = 'MULTIPLY'
        tree.links.new(mask.outputs[0], fade.inputs[0])
        tree.links.new(fade.outputs[0], tree.nodes['MIX'].inputs[0])
        A.set_seg(tree, 'nodes["boot_filter"].inputs[1].default_value', -1, 5.20,
                  lambda b: 0.985 * E.smooth(E.prog(b, -0.7, -0.25)) * (1 - E.smooth(E.prog(b, 4.24, 5.18))))
        backing = geo.plane('boot_glass', width * 1.28, line_h * 8.8, (0, cap / 2, -0.0008), mat=tint, parent=root)
        backing.visible_shadow = False
    for k, s in enumerate(BOOT):
        y = (len(BOOT) / 2 - k - 0.5) * line_h
        ln = T.make_line(f'boot{k}', [s], st, loc=(-width / 2, y, 0), parent=root, align='LEFT')
        b_line = -0.5 + k * 0.5
        letters = T.all_letters(ln)
        for i, Lt in enumerate(letters):
            if Lt.glyph is None:
                continue
            bi = b_line + i * (0.4 / max(1, len(letters)))
            ob = Lt.glyph
            ob['alpha'] = 0.0
            A.set_seg(ob, '["alpha"]', bi, 5.4, lambda b, bi=bi, k=k: (1.0 if b >= bi else 0.0) *
                      (1 - E.smooth(E.prog(b, 4.0 + k * 0.08, 4.6 + k * 0.08))), init=0.0)
            A.set_seg(ob, '["glow"]', bi, 5.4, lambda b, bi=bi: 1.0 + 1.2 * E.pulse(b, bi, 0.01, 0.25), init=1.0)
        # the line lifts away with a stagger when the focus racks to the iris
        A.set_seg(ln['root'], 'location', 4.0, 5.2,
                  lambda b, y=y, k=k: (-width / 2, y + 0.004 * E.in_cubic(E.prog(b, 4.0 + k * 0.08, 4.8 + k * 0.08)), 0))
    # blinking cursor
    cur = geo.box('boot_cursor', (0.0009, 0.0015, 0.0001), (0, 0, 0), mat=T.text_emit_mat('boot_cursor', M.AMBER, 8.0),
                  parent=root)
    cur['alpha'] = 1.0
    cur['glow'] = 1.0

    def cur_pos(b):
        k = int(min(len(BOOT) - 1, max(0, (b + 0.5) // 0.5)))
        frac = min(1.0, ((b + 0.5) - k * 0.5) / 0.4)
        n = len(BOOT[k])
        x = -width / 2 + n * frac * st.font.adv('M') * st.size + 0.0008
        y = (len(BOOT) / 2 - k - 0.5) * line_h + cap / 2
        return (x, y, 0)
    A.set_seg(cur, 'location', -1, 4.0, cur_pos)
    A.set_seg(cur, '["alpha"]', -1, 4.6, lambda b: (1.0 if (b * 2) % 1 < 0.6 or b < 3.2 else 0.0) *
              (1 - E.smooth(E.prog(b, 4.0, 4.4))), init=1.0)
    cur['_vis_range'] = (-1, 5)
    for ob in root.children_recursive:
        ob['_vis_range'] = (-1, 5.5)


def _dust(S):
    rnd = random.Random(11)
    m = M.pbr('dust', base=(1, 0.95, 0.85), rough=0.6, emit=(1, 0.8, 0.5), emit_str=0.6)
    for i in range(70):
        p = EYE + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.15, -0.07), rnd.uniform(-0.03, 0.03))) * MACRO
        d = geo.sphere(f'dust{i}', rnd.uniform(0.00012, 0.00035) * MACRO, p, m, 8, 6)
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))) * 0.0012 * MACRO
        A.set_seg(d, 'location', -1, 10, lambda b, p=p, v=v: tuple(p + v * (b + 1)))
        d['_vis_range'] = (-1, 10)


# ----------------------------------------------------------------------------- camera
def _orbit(th, r, z):
    a = math.radians(th)
    return (HEADC.x + r * math.cos(a), HEADC.y + r * math.sin(a), z)


def _cam(S):
    k = S.key
    e = tuple(EYE)

    def mk(b, off, fstop, focus, **kw):          # a macro key: offset from the eye, scaled with the optic (MACRO)
        k(b, tuple(EYE + Vector(off) * MACRO), e, lens=60, fstop=fstop / MACRO, focus=focus * MACRO, **kw)
    mk(-1.0, (0.004, -0.165, 0.002), 20.0, 0.097)       # round 2 (H20): the boot log was too soft to read (was f/7 here and at 3.5)
    mk(3.5, (0.0, -0.157, 0.0), 20.0, 0.089)
    mk(4.4, (0.0, -0.154, 0.0), 9.0, 0.086)
    mk(6.0, (0.0, -0.215, 0.0), 10.0, 0.212)
    mk(8.0, (0.0, -0.305, 0.0), 10.0, 0.302)
    # v5: one continuous move - pull back, slow, arc out, slow, orbit, slide past her face into the wall. No stops,
    # no wind-ups: the slow parts are slow passes, so the camera never visibly halts and restarts.
    k(9.1, (0.07, -0.95, 6.14), (0, 0.06, 6.03), lens=50, fstop=3.5)
    k(10.6, (0.36, -3.05, 6.56), (0, 0.3, 6.22), lens=40, fstop=3.2)
    k(12.0, (0.56, -3.5, 6.63), (0, 0.32, 6.24), lens=39, fstop=3.2)
    k(13.2, (1.60, -5.9, 7.65), (0, 0.55, 6.62), lens=33, fstop=4.5)
    k(14.6, _orbit(-75, 10.6, 8.65), (0, 0.8, 6.72), lens=30, fstop=5.0)
    k(16.0, _orbit(-69, 10.4, 8.50), (0, 0.65, 6.55), lens=31, fstop=5.0)
    if M.ART:
        # v15 (V4/V5): as she lowers her head to us on L2 the orbit closes in with her (~1 m more than v14), the push that
        # gives her move its weight; it eases off after the second red word
        k(18.0, _orbit(-44, 9.15, 7.95), (0, 0.70, 6.63), lens=30, fstop=5.0)
        k(20.0, _orbit(-18, 7.9, 7.2), (0, 0.9, 6.6), lens=30, fstop=4.5)
        k(21.5, _orbit(-11, 7.95, 7.12), (0, 0.8, 6.6), lens=30, fstop=4.5)
    else:
        k(18.0, _orbit(-44, 9.7, 8.05), (0, 0.70, 6.63), lens=30, fstop=5.0)
        k(20.0, _orbit(-18, 8.7, 7.32), (0, 0.9, 6.6), lens=30, fstop=4.5)
        k(21.5, _orbit(-11, 8.55, 7.2), (0, 0.8, 6.6), lens=30, fstop=4.5)
    k(22.2, (6.9, -2.0, 7.05), (0, -0.4, 6.55), lens=29, fstop=5.6)
    k(22.8, (2.4, -2.5, 6.75), (-5, -1.6, 6.5), lens=27, fstop=6.0)
    k(23.4, (-6.5, -2.2, 6.52), (-22, -2.1, 6.5), lens=24, fstop=8.0)
    k(24.0, (-21.0, -2.0, 6.5), (-40, -2.0, 6.5), lens=22, fstop=8.0)
    C.shake(-1.0, 8.0, amp_pos=0.00005, amp_rot=0.0012, freq=0.35, seed=4)


def _cam_pose(b):
    ks = sorted(C.KEYS, key=lambda x: x.b)
    v = C.evaluate(b, ks)
    return v['pos'], v['tgt'], v['lens']


def _onsets():
    out = []
    for n in (1, 2, 3):
        out += D.words(n)[1]
    return out


def _phrases():
    return [D.words(n)[1][0] for n in (1, 2, 3)]


# ----------------------------------------------------------------------------- the floor: panels on pistons
def _floor_field(S):
    """the chamber floor is 28 x 28 panels over a field of light; every phrase launches a ripple from under her,
    the two red words launch bigger ones."""
    w3, b3 = D.words(3)
    hot = [b3[5], b3[-1]]
    ph = _phrases()
    under = M.emit('floor_under', (0.45, 0.62, 1.0), 1.1)
    geo.cyl('floor_glow', 22.3, 0.02, 96, (0.0, 2.0, 0.012), mat=under)
    FX.key_emit(under, -1, 24.6, lambda b: 1.7 + 2.2 * max([E.pulse(b, o, 0.15, 1.6) for o in ph if o <= b] + [0.0])
                + 0.25 * E.breathe(b, 4.0))
    red = M.emit('floor_under_red', M.RED, 0.0)
    geo.cyl('floor_glow_red', 22.3, 0.02, 96, (0.0, 2.0, 0.02), mat=red)
    FX.key_emit(red, 19.0, 24.6, lambda b: 9.0 * max(E.pulse(b, h, 0.2, 0.9) for h in hot))     # v8: ~4-frame rise (was one frame)
    pm = M.pbr('floor_panel', base=(0.022, 0.023, 0.027), rough=0.2, metal=0.35, noise_rough=0.07, noise_scale=3)
    ob, ctrl = FX.panel_field('floor_panels', 28, 28, 1.6, 0.07, 0.1, (0.0, 2.0, 0.07), mat=pm, origin=(0.0, 0.0), wavelength=7.0,
                              tilt=0.16, bevel=0.015, seed=3)
    ev = [(o, 0.32) for o in ph] + [(h, 0.75) for h in hot]

    def fn(b):
        phs = sum(E.out_cubic(E.prog(b, e, e + 2.2)) for e, a in ev if e <= b)
        am = max([a * E.pulse(b, e, 0.08, 2.4) for e, a in ev if e <= b] + [0.0])
        if M.ART:          # v12 (M1, the user: "I want the wall panels to move too"): a slow swell that never stops, larger ripples
            return (phs + 0.12 * b, 1.7 * am + 0.1, 0.16 + 0.05 * math.sin(b * 0.9))
        return (phs, am, 0.05)
    A.set_seg(ctrl, 'location', 7.5, 24.6, fn, init=(0.0, 0.0, 0.05))
    _wall_field(S, ctrl, red)
    if M.ART:              # ... and a low cold wash on the wall so the moving panels catch light (the hall is dark in the art pass)
        for k_ in range(8):
            a_ = 2 * math.pi * (k_ + 0.5) / 8
            geo.light(f'wall_wash{k_}', 'AREA', (17.5 * math.cos(a_), 2.0 + 17.5 * math.sin(a_), 0.4), geo.look_rot(Vector((math.cos(a_), math.sin(a_), 0.9))),
                      energy=1100, color=(0.55, 0.72, 1.0), size=5.0, shadow=False)


def _wall_field(S, ctrl, red):
    """v6 (the user: give the walls the floor's effect): the chamber wall is 72 x 9 panels on pistons too. A ripple that
    runs out across the floor climbs on up the wall (its phase is the distance travelled: across the floor to the wall,
    then up it), and the red light behind the panels flares with the floor's on the two red words."""
    import bpy
    R, cols, rows, ph, gap = 22.0, 72, 9, 2.0, 0.06
    cx, cy = 0.0, 2.0
    SLOTS, SLOT = (2.0, 12.0), 0.34                  # the two LED bands sit in wider slots between rows
    w = 2 * R * math.sin(math.pi / cols) - gap
    verts, zh = [], []
    for c in range(cols):
        am = 2 * math.pi * (c + 0.5) / cols
        x_m, y_m = cx + R * math.cos(am), cy + R * math.sin(am)
        for r in range(rows):
            z0, z1 = r * ph + gap / 2, (r + 1) * ph - gap / 2
            if any(abs(r * ph - s_) < 1e-6 for s_ in SLOTS):
                z0 += (SLOT - gap) / 2
            if any(abs((r + 1) * ph - s_) < 1e-6 for s_ in SLOTS):
                z1 -= (SLOT - gap) / 2
            if x_m < -18 and -5.9 < y_m < 1.9 and 2.0 < (z0 + z1) / 2 < 10.5:      # the flip-panel door
                continue
            verts.append((x_m, y_m, (z0 + z1) / 2))
            zh.append(z1 - z0)
    me = bpy.data.meshes.new('chamber_wall_pts')
    me.from_pydata(verts, [], [])
    me.attributes.new('zh', 'FLOAT', 'POINT').data.foreach_set('value', zh)
    pts = geo.obj('chamber_wall_pts', me)
    pts.hide_render = True
    pts.hide_viewport = True
    pts['_always'] = 1
    # one panel: thickness along X (the radial direction after the yaw), unit height (scaled per row), a piston behind
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.12, v.co.y * w, v.co.z))
    rr = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.09, radius2=0.09, depth=0.9)
    for v in rr['verts']:
        v.co = Vector((v.co.z + 0.51, v.co.x, v.co.y * 0.5))
    pm = bpy.data.meshes.new('chamber_wall_panel')
    bm.to_mesh(pm)
    bm.free()
    proto = geo.obj('chamber_wall_panel', pm, mat=M._CACHE['chamber_panel'])
    geo.bevel(proto, 0.02, 2, 40)
    proto.hide_render = True
    proto.hide_viewport = True
    proto['_always'] = 1
    g = FX.GN('GN_wall_panels')
    oi = g.node('GeometryNodeObjectInfo')
    oi.transform_space = 'ORIGINAL'
    oi.inputs['Object'].default_value = pts
    pos = g.N.new('GeometryNodeInputPosition').outputs[0]
    px, py, pz = g.sep(pos)
    rx, ry = g.math('SUBTRACT', px, cx), g.math('SUBTRACT', py, cy)
    yaw = g.math('ARCTAN2', ry, rx)
    nrm = g.vmath('NORMALIZE', g.comb(rx, ry, 0.0))
    kx, ky, kz = g.ctrl(ctrl)
    u = g.math('SUBTRACT', kx, g.math('DIVIDE', g.math('ADD', pz, R), 7.0))      # same wavelength as the floor
    sn = g.math('SINE', g.math('MULTIPLY', u, 2 * math.pi))
    wv = g.math('MULTIPLY', g.math('MAXIMUM', sn, 0.0), g.math('MAXIMUM', sn, 0.0))
    idx = g.N.new('GeometryNodeInputIndex').outputs[0]
    nz = g.N.new('ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 0.3
    nz.inputs['Detail'].default_value = 0.0
    g.put(nz.inputs['Vector'], pos)
    g.put(nz.inputs['W'], g.math('MULTIPLY', g.seconds(), 0.35))
    idle = g.math('MAXIMUM', g.math('MULTIPLY', g.math('SUBTRACT', nz.outputs[0], 0.35), kz), 0.0)
    zoff = g.math('ADD', g.math('MULTIPLY', g.math('MULTIPLY', wv, g.rand(0.55, 1.0, 13, idsock=idx)), ky), idle)
    sp = g.node('GeometryNodeSetPosition', Geometry=oi.outputs['Geometry'], Offset=g.vmath('SCALE', nrm, scale=g.math('MULTIPLY', zoff, -1.0)))
    m2p = g.node('GeometryNodeMeshToPoints', Mesh=sp.outputs[0])
    iop = g.node('GeometryNodeInstanceOnPoints', Points=m2p.outputs[0], Instance=g.obj_geo(proto))
    tl = g.math('MULTIPLY', g.math('COSINE', g.math('MULTIPLY', u, 2 * math.pi)), g.math('MULTIPLY', ky, 0.12))
    g.put(iop.inputs['Rotation'], g.comb(0.0, g.math('MULTIPLY', tl, g.rand(-1.0, 1.0, 17, idsock=idx)),
                                         g.math('ADD', yaw, g.math('MULTIPLY', tl, g.rand(-0.5, 0.5, 19, idsock=idx)))))
    na = g.node('GeometryNodeInputNamedAttribute')
    na.data_type = 'FLOAT'
    na.inputs['Name'].default_value = 'zh'
    g.put(iop.inputs['Scale'], g.comb(1.0, 1.0, na.outputs['Attribute']))
    FX._host('chamber_wall', g.finish(iop.outputs[0]), (0, 0, 0))
    # behind the panels: black, flaring red with the floor (the same material, so the same beats)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=144, radius1=R + 0.45, radius2=R + 0.45, depth=rows * ph)
    hole = [f for f in bm.faces if (lambda c: c.x + cx < -18 and -6.9 < c.y + cy < 2.9)(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=hole, context='FACES')       # the doorway the camera leaves through
    bme = bpy.data.meshes.new('chamber_wall_back')
    bm.to_mesh(bme)
    bm.free()
    geo.obj('chamber_wall_back', bme, (cx, cy, rows * ph / 2), mat=red)
    # a deep black frame round the flip-panel door fills the margin between the door and the cut-out panels
    frame = M.black_metal()
    for nm, (y0, y1, z0, z1) in (('b', (-7.0, 3.0, 1.9, 3.0)), ('t', (-7.0, 3.0, 10.0, 10.6)), ('l', (-7.0, -5.5, 3.0, 10.0)), ('r', (1.5, 3.0, 3.0, 10.0))):
        geo.box(f'door_frame_{nm}', (1.9, y1 - y0, z1 - z0), (-20.85, (y0 + y1) / 2, (z0 + z1) / 2), mat=frame)


# ----------------------------------------------------------------------------- hanging monitors
def _monitors(S):
    """screens on ceiling arms; each shows her voice as a bar graph that jumps on every word"""
    on = _onsets()
    blk = M.black_metal()
    bars = FX.bars_mat('s00_bars', M.AMBER, nbars=22, strength=7.0, bg=0.05, step_rate=4.0)

    def lvl(b):
        v = 0.12
        for o in on:
            if o <= b < o + 2:
                v = max(v, 0.25 + 0.75 * E.pulse(b, o, 0.02, 0.55))
        return v
    FX.key_level(bars, 7.0, 24.6, lvl)
    spots = ((-66, 6.4, 8.9), (-28, 6.0, 9.8), (18, 7.4, 7.9), (-104, 7.8, 10.3), (-150, 8.6, 8.4), (62, 9.4, 10.6), (-8, 12.5, 11.4))
    for i, (th, r, z) in enumerate(spots):
        a = math.radians(th)
        p = Vector((HEADC.x + r * math.cos(a), HEADC.y + r * math.sin(a), z))
        d = (Vector((HEADC.x, HEADC.y, z - 0.6)) - p).normalized()
        right = d.cross(Vector((0, 0, 1))).normalized()
        up = right.cross(d).normalized()
        rot = geo.axes_rot(right, up)            # local +Z faces away from GLaDOS ...
        root = geo.empty(f'mon{i}', p, rot)
        geo.box(f'mon{i}_body', (1.9, 1.15, 0.16), (0, 0, 0.09), mat=blk, bev=0.03, parent=root)
        geo.plane(f'mon{i}_scr', 1.7, 0.95, (0, 0, -0.001), (math.pi, 0, math.pi), mat=bars, parent=root)   # ... screen faces her and the lens
        geo.plane(f'mon{i}_scr2', 1.7, 0.95, (0, 0, 0.181), mat=bars, parent=root)
        geo.cyl(f'mon{i}_arm', 0.05, 18.5 - z, 12, (p.x, p.y, (18.5 + z) / 2 + 0.5), mat=blk)
        geo.box(f'mon{i}_yoke', (0.3, 0.3, 0.5), (p.x, p.y, z + 0.75), mat=blk, bev=0.03)
        # slow sway, a different phase each
        A.add_seg(root, 'rotation_euler', 7.0, 24.6, lambda b, i=i: (0.02 * E.breathe(b, 6.0, i * 0.37), 0.015 * E.breathe(b, 5.0, i * 0.61), 0))


# ----------------------------------------------------------------------------- alarm + Rattmann's tally
def _alarm(S):
    w3, b3 = D.words(3)
    hot = [b3[5], b3[-1]]
    for i, (p, e) in enumerate((((6, -6, 15), 26000), ((-8, 8, 15), 20000))):
        lt = geo.light(f'alarm{i}', 'SPOT', p, geo.look_rot(Vector((0, 1.2, 5.5)) - Vector(p)), energy=0.0, color=(1.0, 0.08, 0.05),
                       spot=38, blend=0.5, radius=0.3)
        A.set_seg(lt.data, 'energy', 19.0, 24.6, lambda b, e=e: e * max(E.pulse(b, h, 0.03, 0.8) for h in hot), init=0.0)
        lt['_vis_range'] = (19.0, 24.6)
    # two chalk strokes on the door she is about to open: one per attempt
    R = geo.axes_rot((0, 1, 0), (0, 0, 1))
    for n, (ij, h) in enumerate((((1, 1), hot[0]), ((2, 1), hot[1]))):
        pnl = DOOR[ij]
        DD.place('tally1', (0.066, (-0.3, 0.3)[n], 0.0), R, 1.5, b=h + 0.05, dur=0.3, color=DD.CHALK, parent=pnl, glow=6.0)


# ----------------------------------------------------------------------------- dressing
def _dress(S):
    rnd = random.Random(5)
    blk = M.pbr('s00_cable', (0.012, 0.012, 0.014), 0.5)
    # long cables from the ceiling mount out to the wall
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r0, r1 = rnd.uniform(1.2, 2.2), rnd.uniform(15.0, 21.0)
        p0 = (r0 * math.cos(a), 3.4 + r0 * math.sin(a), 18.2)
        p1 = (r1 * math.cos(a), 2.0 + r1 * math.sin(a), rnd.uniform(15.5, 18.0))
        FX.cable(f's00_cab{i}', p0, p1, rnd.uniform(1.2, 3.6), rnd.uniform(0.03, 0.07), blk)
    # a band of indicator LEDs round the wall, low and high
    leds = FX.blink_mat('s00_leds', colors=((1.0, 0.6, 0.15), (0.25, 0.45, 0.8), (1.0, 0.6, 0.15), (0.12, 0.2, 0.35)), cell=0.22, rate=1.0,
                        duty=0.35, strength=3.0, off=0.02)
    import bmesh
    import bpy
    for nm, z in (('lo', 2.0), ('hi', 12.0)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=144, radius1=22.12, radius2=22.12, depth=0.3)       # v6: in the slots behind the panel faces
        me = bpy.data.meshes.new(f's00_led_{nm}')
        bm.to_mesh(me)
        bm.free()
        geo.obj(f's00_led_{nm}', me, (0.0, 2.0, z), mat=leds)
    # motes in the rim lights around her
    FX.dust('s00_motes', (10, 10, 8), 520, (0.0, 0.5, 7.0), radius=0.0042, drift=(0.01, 0.0, 0.018), swirl=0.2, seed=4, vis=(8.5, 24.6),
            mat=FX.dust_mat('s00_dustm', (1.0, 0.95, 0.88), 0.22))
    # a kicker from behind so the black body separates from the wall
    geo.light('kicker', 'AREA', (0, 13, 14), geo.look_rot(Vector((0, 2.6, 5.0)) - Vector((0, 13, 14))), energy=1500 if M.ART else 3800, color=(0.6, 0.75, 1.0),
              size=5)


def _head_track(G):
    """GLaDOS's head follows the camera from the second push on (yaw/pitch with lag) and ACTS on her phrases.
    v8 (G7, the user: "her animation is too flat"): phrase-level poses on springs instead of v5's 1-2 degree sway - she
    lifts and tilts to look at you (L01), raises her chin on the second line, lowers her head toward you on the third and
    recoils on its two red words; the body swings after the head from the ceiling mount. Still no nod per word (v4)."""
    from .. import act as ACT

    def track(b):
        # lag = follow-through; averaged over a beat so the head never twitches with the camera
        d = Vector((0, 0, 0))
        for dt in (0.0, 0.25, 0.5, 0.75, 1.0):
            d += (_cam_pose(b - 0.2 - dt)[0] - EYE) / 5.0
        yaw = math.atan2(d.x, -d.y)  # 0 when camera is straight in front (-Y)
        pitch = math.atan2(d.z, math.hypot(d.x, d.y))
        w = E.smoother(E.prog(b, 11.6, 15.0))
        return Vector((-0.35 * math.tanh(pitch / 0.35) * w * 0.6, 0.0, 1.1 * math.tanh(yaw / 1.1) * w))
    # the macro (to ~9.4) is shot from 13 cm: the head must not move before the camera has pulled out
    poses = [(-1.0, (0, 0, 0), None),
             (9.6, (-4, 7, 0), 1.5),       # lifts a little, tilts: looking at you
             (12.25, (-8, -5, 0), 1.3),    # chin up on the second line
             (14.6, (-3, -2, 0), 1.4),
             (16.5, (7, 3, 0), 1.6),       # lowers her head toward you on the third
             (19.5, (-6, -8, 0), 0.55),    # recoil on the first red word
             (20.0, (5, 4, 0), 0.9),
             (20.75, (-9, 10, 0), 0.5),    # bigger snap on the last
             (21.6, (2, 0, 0), 1.0)]
    if M.ART:
        # v11 sample (plan 3): she does not look at us when she says the opposite of what she means. Curious tilt at first,
        # then she looks off to the side on the second line (chin up: disdain), comes back and leans right in on the third,
        # turns away again before the red words, flinches on each, and only then - once - looks straight at us and holds.
        # v13 (P9, the user: "the acting is overdone, out of character and unlike the game - above all the head-swinging at
        # the start, and the wobble on the second one"): the same intentions at well under half the size, on slower springs
        # with more damping (no wobble), and the second look-away is gone - she only lets her gaze slide, once.
        poses = [(-1.0, (0, 0, 0), None),
                 (9.6, (-2.5, 4.5, 1.5), 2.2),   # the slightest tilt: she has noticed us
                 (12.2, (-5, -2, -4), 2.6),      # chin up a little, gaze sliding past us
                 (14.9, (1, 1, 0), 2.4),         # back
                 (16.4, (6, 2, 0), 2.2),         # lowers toward us: the one move with weight
                 (19.5, (-3, -3, 2), 1.3),       # first red word: a small check, not a flinch
                 (20.75, (-4.5, 4, -1.5), 1.2),  # second: a little more
                 (22.2, (0, 0, 0), 2.0)]         # level again, looking straight at us
        # v15 (V5, the user: "GLaDOS动画也是过于平缓"): the same intentions, played like a machine that means it. Each
        # move lands in about half a beat on a 0.3-0.6 beat spring at damping 0.72 (one small overshoot, no wobble) and
        # then HOLDS; the bigger ones start with a 1-2 degree counter-move. Sizes between v12 (overacted) and v13 (flat):
        # 3-8.5 degrees, never back and forth within a beat.
        poses = [(-1.0, (0, 0, 0), None),
                 (9.45, (1.0, -1.5, -0.5), 0.22),   # a tiny counter-move ...
                 (9.6, (-3.5, 6.0, 2.0), 0.5),      # ... then the tilt: she has noticed us
                 (10.0, (-4.5, 6.5, 2.0), 0.35),    # L0's last word: a hair further as the lens closes on us
                 (12.1, (-2.5, 5.0, 1.0), 0.22),
                 (12.25, (-7.0, -3.0, -5.0), 0.55), # L1: chin up, a showy turn - the false pleasure
                 (14.5, (-5.0, -6.0, 3.5), 0.4),    # its last word: the gaze slides off us - a sneer of the head
                 (15.6, (0.0, 0.0, 0.0), 0.6),      # back to us
                 (16.35, (-1.5, 0.0, 0.0), 0.2),    # up a little ...
                 (16.5, (8.5, 2.5, 0.0), 0.6),      # ... then down toward us: the move with weight
                 (19.42, (7.5, 2.0, 0.0), 0.15),
                 (19.5, (3.0, -4.0, 2.5), 0.28),    # first red word: a sharp check back
                 (19.9, (6.5, 1.0, 0.0), 0.5),      # leans back in
                 (20.68, (6.0, 1.5, 0.0), 0.15),
                 (20.75, (0.0, 6.0, -3.0), 0.3),    # second: harder, the head tilts with it
                 (21.7, (2.0, 0.0, 0.0), 0.7)]      # lets it go, level - and follows us out
    ACT.swing_rig(G)
    ACT.perform(G, 9.0, 24.6, poses, base=track, body=0.2 if M.ART else 0.3, lag=0.5, breath=0.6, damping=0.72 if M.ART else 0.62)
    if M.ART:
        ACT.saccades(G, 9.0, 24.6, seed=3, amp=1.2)


# ----------------------------------------------------------------------------- v9 (G1): rings round the head, cables
def _hud_mat(name, n=0, duty=1.0, comet=0.0, comet_len=0.18, base=2.2, trail_only=False):
    """v9: emission for the optic HUD. Driven by four keyed Value nodes:
    REV  0..1  how much of the circle is drawn (counter-clockwise from +X)
    HEAD 0..1  angle of a running highlight (comet) that brightens what it passes
    STR        overall strength
    RED  0..1  amber -> red
    n/duty     the circle is cut into n dashes of `duty` (n=0: solid); masked parts are transparent."""
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new

    def val(nm, v):
        x = N.new('ShaderNodeValue'); x.name = nm; x.label = nm; x.outputs[0].default_value = v
        return x.outputs[0]

    def op(o, a, b=None):
        x = N.new('ShaderNodeMath'); x.operation = o
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = float(v)
            else:
                Lk(v, x.inputs[i])
        return x.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['Object'], sp.inputs[0])
    ang = op('ADD', op('DIVIDE', op('ARCTAN2', sp.outputs['Y'], sp.outputs['X']), 2 * math.pi), 0.5)     # 0..1
    rev, head, strn, red = val('REV', 0.0), val('HEAD', 0.0), val('STR', base), val('RED', 0.0)
    phase, dty = val('PHASE', 0.0), val('DUTY', duty)                   # v9: dashes that flow round / arcs that breathe
    mask = op('LESS_THAN', ang, rev)
    if n:
        mask = op('MULTIPLY', mask, op('LESS_THAN', op('FRACT', op('ADD', op('MULTIPLY', ang, n), phase)), dty))
    s = strn
    if comet > 0:
        d = op('FRACT', op('SUBTRACT', head, ang))                       # how far behind the head (0..1)
        c = op('POWER', op('MAXIMUM', op('SUBTRACT', 1.0, op('DIVIDE', d, comet_len)), 0.0), 2.0)
        s = op('MULTIPLY', strn, op('MULTIPLY', c, comet) if trail_only else op('ADD', 1.0, op('MULTIPLY', c, comet)))
    s = op('MULTIPLY', s, mask)                                          # additive glow: masked parts add nothing
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'
    Lk(red, col.inputs['Factor'])
    col.inputs[6].default_value = tuple(M.AMBER) + (1,) if len(M.AMBER) == 3 else M.AMBER
    col.inputs[7].default_value = (1.0, 0.08, 0.04, 1)
    em = N.new('ShaderNodeEmission')
    Lk(col.outputs[2], em.inputs['Color'])
    Lk(s, em.inputs['Strength'])
    # fully transparent + emission added: the HUD never hides anything (or itself) - only light is added
    tr = N.new('ShaderNodeBsdfTransparent')
    ad = N.new('ShaderNodeAddShader')
    Lk(tr.outputs[0], ad.inputs[0])
    Lk(em.outputs[0], ad.inputs[1])
    Lk(ad.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'     # dithered transparency drops a fully transparent surface, emission and all
    return m


def _key(m, nm, b0, b1, fn, init=None):
    A.set_seg(m.node_tree, f'nodes["{nm}"].outputs[0].default_value', b0, b1, fn, init=init)


def _head_rings(S, G):
    """v9 (G1), second design. The user on the first: "it looks like rings slipped over her head, with no motion - it
    was not like this before - redesign". v6/v7 had a telemetry reticle in front of the optic (removed in v8: sized for
    the old head, it sat in the eye and flickered). This brings that idea back, fitted to the v7 head and animated as
    motion graphics: a HUD hanging just in front of the optic, in six layers at different depths (parallax as the camera
    circles), parented to the head so it follows her gaze.
      9.9   the inner ring draws itself on
      10.2  a ring of ticks springs open; a bright comet runs round it
      10.5  three arcs draw on, then jump a notch (with overshoot) on every phrase
      10.7  four brackets slide in from outside and lock on; they turn 45 degrees per phrase
      11.0  a dashed outer ring draws on and turns slowly the other way
      v10: no radar sweep (the user did not want it); instead a charge meter that fills round per phrase, two lights
      chasing each other round the outer track, aiming spokes that shoot out per phrase, a data ring that ticks over
      on every word, and the brackets flicker as they lock
      the two red words: everything flares and turns red, the brackets clench
      22.3  it all draws itself off again, the brackets fly outward."""
    import bmesh
    import bpy
    head = bpy.data.objects[G['root'].name + '_head']
    ph = _phrases()
    w3, b3 = D.words(3)
    hot = [b3[5], b3[-1]]
    OUT0 = 22.3
    root = geo.empty('hud_root', (0, -0.12, 0), (math.radians(90), 0, 0), head)
    vis = (9.8, OUT0 + 1.0)

    def red_fn(b):
        return max([E.pulse(b, h, 0.04, 0.7) for h in hot if h <= b] + [0.0])

    def flare(b):
        return 1.0 + 2.5 * red_fn(b)

    def layer(nm, depth):
        return geo.empty(f'hud_{nm}', (0, 0, depth), (0, 0, 0), root)      # root +Z = in front of her face

    # 1. inner ring
    m1 = _hud_mat('hud_m1', base=2.6)
    p1 = layer('inner', 0.0)
    geo.torus('hud_inner', 0.3, 0.004, mat=m1, parent=p1, seg=192, rseg=6)
    _key(m1, 'REV', 9.8, OUT0 + 1.0, lambda b: E.smooth(E.prog(b, 9.9, 10.4)) * (1 - E.smooth(E.prog(b, OUT0 + 0.3, OUT0 + 0.7))), init=0.0)
    _key(m1, 'STR', 9.8, OUT0 + 1.0, lambda b: 2.6 * flare(b))
    _key(m1, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    A.set_seg(p1, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, -0.35 * (b - 9.8)))
    # 2. ticks with a running comet
    m2 = _hud_mat('hud_m2', comet=5.0, comet_len=0.22, base=1.4)
    p2 = layer('ticks', 0.05)
    bm = bmesh.new()
    n = 96
    for j in range(n):
        a = 2 * math.pi * j / n
        ln = 0.06 if j % 8 == 0 else 0.03
        r0 = 0.37
        res = bmesh.ops.create_cube(bm, size=1.0)
        R = Matrix.Rotation(a, 4, 'Z')
        for v in res['verts']:
            v.co = R @ Vector((r0 + ln / 2 + v.co.x * ln, v.co.y * 0.006, v.co.z * 0.003))
    me = bpy.data.meshes.new('hud_ticks')
    bm.to_mesh(me)
    bm.free()
    geo.obj('hud_ticks', me, parent=p2, mat=m2)
    _key(m2, 'REV', 9.8, OUT0 + 1.0, lambda b: E.smooth(E.prog(b, 10.2, 10.45)) * (1 - E.smooth(E.prog(b, OUT0 + 0.2, OUT0 + 0.6))), init=0.0)
    _key(m2, 'HEAD', 9.8, OUT0 + 1.0, lambda b: (b - 10.2) * 0.5 % 1.0)
    _key(m2, 'STR', 9.8, OUT0 + 1.0, lambda b: 1.4 * flare(b))
    _key(m2, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    A.set_seg(p2, 'scale', 10.1, OUT0 + 1.0, lambda b: (max(1e-3, E.spring(b - 10.2, 0.6, 0.55)),) * 3, init=(1e-3,) * 3)
    # 3. three arcs that jump a notch per phrase
    m3 = _hud_mat('hud_m3', n=3, duty=0.58, base=3.0)
    p3 = layer('arcs', 0.1)
    geo.torus('hud_arcs', 0.52, 0.009, mat=m3, parent=p3, seg=192, rseg=6)
    _key(m3, 'REV', 9.8, OUT0 + 1.0, lambda b: E.smooth(E.prog(b, 10.5, 11.0)) * (1 - E.smooth(E.prog(b, OUT0 + 0.1, OUT0 + 0.55))), init=0.0)
    _key(m3, 'STR', 9.8, OUT0 + 1.0, lambda b: 3.0 * flare(b))
    _key(m3, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    # the arcs breathe with the beat: longer on the downbeats, shorter between
    _key(m3, 'DUTY', 9.8, OUT0 + 1.0, lambda b: 0.42 + 0.2 * (0.5 + 0.5 * math.cos(2 * math.pi * b)) + 0.15 * red_fn(b))
    A.set_seg(p3, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, math.radians(60) * sum(E.out_back(E.prog(b, o, o + 0.4), 1.6) for o in ph if o <= b)
                                                             + 0.05 * (b - 9.8)))
    # 4. brackets: slide in and lock, a quarter-turn's half per phrase, clench on the red words
    m4 = _hud_mat('hud_m4', n=4, duty=0.2, base=3.4)
    p4 = layer('brackets', 0.16)
    geo.torus('hud_brackets', 0.74, 0.016, mat=m4, parent=p4, seg=192, rseg=6)
    _key(m4, 'REV', 9.8, OUT0 + 1.0, lambda b: 1.0 if 10.6 <= b < OUT0 + 0.8 else 0.0, init=0.0)
    # (STR is keyed below with the lock flicker, 6e)
    _key(m4, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)

    def br_scale(b):
        if b < OUT0:
            s = 1.0 + 0.6 * (1 - E.spring(b - 10.7, 0.5, 0.5)) if b >= 10.7 else 1.6
            s -= 0.12 * red_fn(b)
        else:
            s = 1.0 + 0.9 * E.in_cubic(E.prog(b, OUT0, OUT0 + 0.8))
        return (s, s, s)
    A.set_seg(p4, 'scale', 9.8, OUT0 + 1.0, br_scale)
    A.set_seg(p4, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, math.radians(45) * sum(E.out_back(E.prog(b, o + 0.1, o + 0.5), 1.4) for o in ph if o <= b)
                                                             - 0.08 * (b - 9.8)))
    # 5. dashed outer ring, slow counter-turn
    m5 = _hud_mat('hud_m5', n=64, duty=0.5, base=1.6)
    p5 = layer('outer', 0.22)
    geo.torus('hud_outer', 1.0, 0.003, mat=m5, parent=p5, seg=256, rseg=6)
    _key(m5, 'REV', 9.8, OUT0 + 1.0, lambda b: E.smooth(E.prog(b, 11.0, 11.8)) * (1 - E.smooth(E.prog(b, OUT0, OUT0 + 0.5))), init=0.0)
    _key(m5, 'STR', 9.8, OUT0 + 1.0, lambda b: 1.6 * flare(b))
    _key(m5, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    # the dashes run round the ring (marching), faster while she speaks
    _key(m5, 'PHASE', 9.8, OUT0 + 1.0, lambda b: -(1.5 * (b - 9.8) + 2.0 * sum(E.smooth(E.prog(b, o, o + 0.5)) for o in _onsets() if o <= b)) % 1.0)
    A.set_seg(p5, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, 0.12 * (b - 9.8)))
    # v10 (G1, the user: "no radar sweep, but more variety in the motion"): the sweep is gone; four new motions instead
    ons_all = [o for o in _onsets() if 10.2 <= o <= OUT0]

    def live(b, t_in, t_out=0.0):
        return E.smooth(E.prog(b, t_in, t_in + 0.4)) * (1 - E.smooth(E.prog(b, OUT0 + t_out, OUT0 + t_out + 0.45)))
    # 6a. charge meter: a ring of short segments that fills round while she sings a phrase and drains between phrases
    m6 = _hud_mat('hud_m6', n=48, duty=0.62, base=2.0)
    p6 = layer('meter', 0.07)
    geo.torus('hud_meter', 0.445, 0.011, mat=m6, parent=p6, seg=192, rseg=4)
    seg_ph = list(zip(ph, ph[1:] + [OUT0]))

    def fill(b):
        for o, o2 in seg_ph:
            if o <= b < o2:
                up = E.out_cubic(E.prog(b, o, max(o + 0.6, o2 - 0.5)))
                return up * (1 - E.smooth(E.prog(b, o2 - 0.35, o2)))
        return 0.0
    _key(m6, 'REV', 9.8, OUT0 + 1.0, lambda b: max(0.0, fill(b) * (1 - E.smooth(E.prog(b, OUT0 - 0.1, OUT0 + 0.3)))), init=0.0)
    _key(m6, 'STR', 9.8, OUT0 + 1.0, lambda b: 2.0 * flare(b) * live(b, 11.2) * (1 + 1.5 * max([E.pulse(b, o2 - 0.5, 0.03, 0.4) for o, o2 in seg_ph if o2 - 0.5 <= b] + [0.0])),
         init=0.0)
    _key(m6, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    A.set_seg(p6, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, -0.5 * math.pi + math.radians(30) * sum(1 for o in ph if o <= b)))
    # 6b. two lights chasing each other round a track just inside the dashed ring, trailing tails; they speed up on her
    #     words and the second one gains on the first through each phrase
    for j, (spd, lag, rr) in enumerate(((0.55, 0.0, 0.9), (0.55, 0.5, 0.885))):
        mc = _hud_mat(f'hud_chase{j}', comet=1.0, comet_len=0.16, base=0.0, trail_only=True)
        pc = layer(f'chase{j}', 0.2)
        geo.torus(f'hud_chase{j}', rr, 0.006, mat=mc, parent=pc, seg=256, rseg=4)
        _key(mc, 'REV', 9.8, OUT0 + 1.0, lambda b: 1.0, init=1.0)

        def head_pos(b, spd=spd, lag=lag, j=j):
            boost = 0.9 * sum(E.smooth(E.prog(b, o, o + 0.45)) for o in ons_all if o <= b)
            catch = 0.18 * j * sum(E.smooth(E.prog(b, o, o2)) for o, o2 in seg_ph if o <= b)
            return (lag + spd * (b - 11.5) + boost * 0.12 + catch) % 1.0
        _key(mc, 'HEAD', 9.8, OUT0 + 1.0, head_pos)
        _key(mc, 'STR', 9.8, OUT0 + 1.0, lambda b: 4.0 * live(b, 11.5, -0.2) * flare(b), init=0.0)
        _key(mc, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    # 6c. aiming spokes: four short lines between the brackets and the outer ring that shoot out on every phrase and pull back
    ms = _hud_mat('hud_spokes', base=2.6)
    ps = layer('spokes', 0.18)
    for q in range(4):
        a = math.pi / 4 + q * math.pi / 2
        arm = geo.empty(f'hud_spoke_arm{q}', (0, 0, 0), (0, 0, a), ps)
        piv = geo.empty(f'hud_spoke_piv{q}', (0.79, 0, 0), (0, 0, 0), arm)
        # the mesh starts at the object origin (the HUD shader masks by object-space angle; x >= 0 keeps it all visible)
        geo.box(f'hud_spoke{q}', (0.16, 0.007, 0.003), (0, 0, 0), (0, 0, 0), ms, parent=piv, origin=(0.08, 0, 0))

        def spoke(b, q=q):
            e = 0.0
            for o in ph:
                if o + 0.05 * q <= b:
                    t = b - o - 0.05 * q
                    e = E.spring(t, 0.45, 0.5) * (1 - E.smooth(E.prog(t, 0.9, 1.6)))
            return (max(1e-3, e * live(b, 10.9)), 1.0, 1.0)
        A.set_seg(piv, 'scale', 9.8, OUT0 + 1.0, spoke)
    _key(ms, 'REV', 9.8, OUT0 + 1.0, lambda b: 1.0, init=1.0)
    _key(ms, 'STR', 9.8, OUT0 + 1.0, lambda b: 2.6 * flare(b), init=2.6)
    _key(ms, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    A.set_seg(ps, 'rotation_euler', 9.8, OUT0 + 1.0, lambda b: (0, 0, math.radians(45) * sum(E.out_back(E.prog(b, o + 0.1, o + 0.5), 1.4) for o in ph if o <= b)
                                                             - 0.08 * (b - 9.8)))
    # 6d. a data ring: fine dashes of uneven length that step forward one notch on every word (a read-out ticking over)
    md = _hud_mat('hud_data', n=120, duty=0.35, base=1.2)
    pdt = layer('data', 0.12)
    geo.torus('hud_data', 0.6, 0.0045, mat=md, parent=pdt, seg=256, rseg=4)
    _key(md, 'REV', 9.8, OUT0 + 1.0, lambda b: E.smooth(E.prog(b, 11.4, 12.2)) * (1 - E.smooth(E.prog(b, OUT0 - 0.05, OUT0 + 0.35))), init=0.0)
    _key(md, 'STR', 9.8, OUT0 + 1.0, lambda b: 1.2 * flare(b))
    _key(md, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    _key(md, 'PHASE', 9.8, OUT0 + 1.0, lambda b: (0.35 * sum(E.smooth(E.prog(b, o, o + 0.12)) for o in ons_all if o <= b)) % 1.0)
    _key(md, 'DUTY', 9.8, OUT0 + 1.0, lambda b: 0.22 + 0.3 * (0.5 + 0.5 * math.sin(b * 1.7)) * (0.5 + 0.5 * math.cos(b * 3.1)))
    # 6e. the brackets flicker as they lock: on, off, on in a sixth of a beat, each time they settle on a phrase
    locks = [10.95] + [o + 0.45 for o in ph if o > 10.95]

    def lock_flicker(b):
        for t0 in locks:
            t = b - t0
            if 0.0 <= t < 0.18:
                return 0.25 if int(t / 0.045) % 2 else 1.6
        return 1.0
    _key(m4, 'STR', 9.8, OUT0 + 1.0, lambda b: 3.4 * flare(b) * lock_flicker(b) * (1 - E.smooth(E.prog(b, OUT0 + 0.3, OUT0 + 0.8))))
    # 7. voice ripples: every word she sings sends a thin ring out from the optic, growing and fading (a pool of five rings
    #    taking the onsets in turn)
    ons = [o for o in _onsets() if 10.2 <= o <= OUT0]
    pool = 5
    for k in range(pool):
        mine = ons[k::pool]
        if not mine:
            continue
        mk = _hud_mat(f'hud_rip{k}', base=0.0)
        pk = layer(f'rip{k}', 0.03)
        geo.torus(f'hud_rip{k}', 1.0, 0.0035, mat=mk, parent=pk, seg=192, rseg=6)
        _key(mk, 'REV', 9.8, OUT0 + 1.0, lambda b: 1.0, init=1.0)

        def last(b, mine=mine):
            p_ = [o for o in mine if o <= b]
            return p_[-1] if p_ else None

        def rip_scale(b, last=last):
            o = last(b)
            t = 1.0 if o is None else E.prog(b, o, o + 0.75)
            return (max(1e-3, 0.3 + 1.0 * E.out_cubic(t)),) * 3

        def rip_str(b, last=last):
            o = last(b)
            if o is None:
                return 0.0
            t = E.prog(b, o, o + 0.75)
            return 3.2 * (1 - t) ** 1.6 * flare(b) * (t < 1.0)
        A.set_seg(pk, 'scale', 9.8, OUT0 + 1.0, rip_scale)
        _key(mk, 'STR', 9.8, OUT0 + 1.0, rip_str, init=0.0)
        _key(mk, 'RED', 9.8, OUT0 + 1.0, red_fn, init=0.0)
    for ob in [root] + list(root.children_recursive):
        ob['_vis_range'] = vis


def _hanging_cables(S, G):
    """v9 (G1, the user: "add some cables - in the game GLaDOS has cables above her"). The v7 cables run inside the
    ceiling collar, out of every shot. Add the game's look in frame: heavy loops sagging from the ceiling round her
    upper body, and cables that plug into her chest and hips. Parented to her root, so they swing with the body."""
    rnd = random.Random(19)
    blk = M.pbr('s00_cable_heavy', (0.014, 0.014, 0.016), 0.38, metal=0.35)
    amber = M.emit('s00_cable_amber', M.AMBER, 1.6)
    root = G['root']
    ce = 17.6 - EYE.z                       # ceiling height in root space
    # loops: both ends on the ceiling, the bottom of the loop at chest / hip height
    for i in range(11):
        a = rnd.uniform(-0.45, 0.45) * math.pi + (math.pi if i % 2 else 0.0)       # left and right of her, not in front
        r0, r1 = rnd.uniform(2.6, 5.5), rnd.uniform(2.6, 5.5)
        da = rnd.uniform(0.35, 0.8)
        p0 = Vector((r0 * math.cos(a), 3.4 + r0 * math.sin(a), ce))
        p1 = Vector((r1 * math.cos(a + da), 3.4 + r1 * math.sin(a + da), ce))
        low = rnd.uniform(2.6, 5.8)                                        # loop bottom, root space (eye = 0)
        FX.cable(f's00_loop{i}', tuple(p0), tuple(p1), ce - low, rnd.uniform(0.045, 0.11), amber if i % 4 == 3 else blk,
                 parent=root, n=24)
    # plugged in: from the ceiling into the back and sides of her chest and hips
    body = ((0.25, 3.35, 3.1, 0.95), (0.1, 2.6, 4.4, 0.62), (-0.15, 2.3, 5.8, 1.2), (0.1, 3.0, 2.2, 0.6))
    for i in range(10):
        bx, by, bz, br = body[i % len(body)]
        side = rnd.uniform(0.25, 0.85) * math.pi * (1 if i % 2 else -1)
        end = Vector((bx + br * 0.85 * math.sin(side), by + br * 0.85 * math.cos(side), bz))
        a = math.atan2(end.y - 3.4, end.x) + rnd.uniform(-0.5, 0.5)
        rr = rnd.uniform(3.5, 7.5)
        top = Vector((rr * math.cos(a), 3.4 + rr * math.sin(a), ce))
        FX.cable(f's00_plug{i}', tuple(top), tuple(end), rnd.uniform(1.0, 2.6), rnd.uniform(0.035, 0.08), blk,
                 parent=root, n=20)
