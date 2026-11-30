"""S28: a silent, under-ten-second epilogue; the space core carries the final black wipe.
The amber boot-log panel is retained. Original models and native acting remain local.
"""
import math
import random
from mathutils import Vector, Matrix, Quaternion
from .. import geo, mat as M, anim as A, ease as E, props as P, stage, text as T, p2

from . import s24_moon as MOON

B_ON, T0 = 239.4, 241.0
B0, B1 = 238.5, 252.0
B_SIGH, B_LAST = 248.6, 250.0       # round 2 (H16): the last pass happens during the sigh, so nothing sits still       # (the camera needs 0.9 beat under the black to settle from the field: at 239.0 it was still turning when the screen came on)
SPB = 0.6
CAMP = Vector((0.0, 0.0, 0.0))
VIEW, RIGHT, UP = Vector((0, 1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))
LENS = 35.0
TAN_H = 18.0 / LENS
TAN_V = TAN_H / 2.39
E_DIR = (VIEW + RIGHT * 0.18 - UP * 0.48).normalized()
EARTH, EARTH_R = E_DIR * 1900.0, 650.0
SUN_DIR = (RIGHT * 0.50 + E_DIR * 0.86 + UP * 0.12).normalized()


def bt(t):
    return T0 + t / SPB


def sec(b):
    return (b - T0) * SPB


def screen(u, v, d):
    """a point d metres out that sits at (u, v) in the frame (-1..1 across and up the letterboxed picture)"""
    return CAMP + (VIEW + RIGHT * (u * TAN_H) + UP * (v * TAN_V)).normalized() * d


def spline(keys, t):
    """Catmull-Rom through [(t, Vector)] (non-uniform times); clamped at the ends"""
    if t <= keys[0][0]:
        return keys[0][1].copy()
    if t >= keys[-1][0]:
        return keys[-1][1].copy()
    i = max(k for k in range(len(keys) - 1) if keys[k][0] <= t)
    (t1, p1), (t2, p2_) = keys[i], keys[i + 1]
    t0_, p0 = keys[i - 1] if i > 0 else (t1 - (t2 - t1), p1 - (p2_ - p1))
    t3, p3 = keys[i + 2] if i + 2 < len(keys) else (t2 + (t2 - t1), p2_ + (p2_ - p1))
    m1 = (p2_ - p0) / (t2 - t0_) * (t2 - t1)
    m2 = (p3 - p1) / (t3 - t1) * (t2 - t1)
    s = (t - t1) / (t2 - t1)
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * p1 + (s ** 3 - 2 * s ** 2 + s) * m1 + (-2 * s ** 3 + 3 * s ** 2) * p2_
            + (s ** 3 - s ** 2) * m2)


def build(origin):
    S = stage.Set('S28_epilogue', B0, B1, Matrix.Translation((0.0, -6000.0, 0.0)), margin=0.0)
    with S:
        _space(S)
        _panel(S)
        _wheatley(S)
        _spacecore(S)
        _cam(S)
        S.set_exit((0, 0, 0))
    return S


def _space(S):
    """The Earth sits below frame, with its crescent behind the cores."""
    em = MOON._earth_mat(S.D(SUN_DIR)).copy()
    em.name = 'earth_s28_ep'
    for nd in em.node_tree.nodes:
        if nd.type == 'VECT_MATH' and nd.operation == 'DOT_PRODUCT':
            nd.inputs[1].default_value = tuple(S.D(SUN_DIR))
    earth = geo.sphere('ep_earth', EARTH_R, tuple(EARTH), em, 128, 64)
    earth.visible_shadow = False
    A.set_seg(earth, 'rotation_euler', B0, B1, lambda b: (0.3, -0.4, 0.6 + 0.01 * (b - B0)))
    rnd = random.Random(2810)
    sm = M.emit('ep_star', (1, 1, 1), 4.0)
    for i in range(700):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.25, 1), rnd.uniform(-1, 1))).normalized()
        if d.dot(E_DIR) > math.cos(math.radians(21)):
            continue
        geo.sphere(f'ep_star{i}', rnd.uniform(0.7, 2.6), tuple(CAMP + d * 3900), sm, 6, 4).visible_shadow = False
    geo.light('ep_sun', 'SUN', (0, 0, 0), geo.look_rot(-SUN_DIR), energy=7.0, color=(1.0, 0.97, 0.93), size=0.5)
    geo.light('ep_fill', 'SUN', (0, 0, 0), geo.look_rot(Vector((0.5, 0.8, -0.3))), energy=0.35, color=(0.6, 0.75, 1.0), size=30, shadow=False)


def _euler(q, prev):
    eu = q.to_euler('XYZ', prev[0]) if prev[0] is not None else q.to_euler('XYZ')
    prev[0] = eu
    return tuple(eu)


def _look(d, roll, prev):
    """rotation that points a core's optic (local -Y) along d, rolled about it (continuous with prev)"""
    d = Vector(d).normalized()
    return _euler(Quaternion(d, roll) @ d.to_track_quat('-Y', 'Z'), prev)


def _panel(S):
    """a wall panel with a monitor: amber screen toward us (it fills the frame at first), a security camera on its back"""
    root = geo.empty('ep_panel', (0, 1.9, 0), (math.radians(90), 0, 0))        # its XY plane faces -Y (us)
    W, H = 2.5, 1.5
    geo.box('ep_panel_body', (W + 0.24, H + 0.24, 0.1), (0, 0, -0.06), mat=M.glossy_white('ep_panel_white'), parent=root, bev=0.012)
    scr = M.emit('ep_screen', (1.0, 0.4, 0.02), 0.85)
    geo.plane('ep_screen', W, H, (0, 0, 0.0), mat=scr, parent=root)
    geo.box('ep_bezel', (W + 0.06, H + 0.06, 0.012), (0, 0, -0.008), mat=M.pbr('ep_bezel', (0.03, 0.03, 0.035), rough=0.4), parent=root)
    A.set_seg(scr.node_tree, M.socket_path('EM', 'Strength'), B_ON - 0.2, 245.2,
              lambda b: 0.85 * E.smooth(E.prog(b, B_ON, B_ON + 0.25)) * (0.94 + 0.06 * math.sin(b * 47.0)), init=0.0)
    lt = geo.light('ep_screen_glow', 'AREA', (0, 0, 0.25), (0, 0, 0), energy=0, color=(1.0, 0.55, 0.12), size=2.0, parent=root, shadow=False)
    A.set_seg(lt.data, 'energy', B_ON - 0.2, 245.2, lambda b: 60 * E.smooth(E.prog(b, B_ON, B_ON + 0.25)), init=0.0)
    # top right, small, in dark ink: the header and the line from the opening's boot log, typed; a cursor after it
    from . import s20_delete as S20
    dark_ink = T.text_emit_mat('ep_ink', (0.032, 0.016, 0.005), 0.20)
    heading = T.Style('SourceCodePro-Medium.ttf', size=S20._mono(0.022).size, mat=dark_ink)
    entry = T.Style('SourceCodePro-Medium.ttf', size=S20._mono(0.028).size, mat=dark_ink)
    x0, y0 = 0.10, 0.30
    line = 'caroline.sys       [LOCKED]'
    S20._typed('ep_l0', 'APERTURE SCIENCE  //  CORE MEMORY', heading, x0, y0, root, B_ON + 0.08, 0.19, until=245.2)
    S20._typed('ep_l1', '-' * 33, heading, x0, y0 - 0.042, root, B_ON + 0.26, 0.09, until=245.2)
    if M.ART:
        # v15 (V9, GPT-G2): the file name and its state pulled apart, the state in the heavy weight and 1.6x the size, so
        # [LOCKED] reads on a phone before the panel falls away (it was one 2.8 cm line, ~10 px tall at 540p). Same beats.
        stamp = T.Style('SourceCodePro-ExtraBold.ttf', size=S20._mono(0.045).size, mat=dark_ink)
        S20._typed('ep_l2', 'caroline.sys', entry, x0, y0 - 0.100, root, B_ON + 0.35, 0.2, until=245.2)
        x_st = x0 + 15 * 0.028
        S20._typed('ep_l3', '[LOCKED]', stamp, x_st, y0 - 0.100, root, B_ON + 0.58, 0.11, until=245.2)
        cur = geo.box('ep_cursor', (0.026, 0.05, 0.004), (x_st + 8.5 * 0.045, y0 - 0.083, 0.026), mat=dark_ink, parent=root)
    else:
        S20._typed('ep_l2', line, entry, x0, y0 - 0.100, root, B_ON + 0.35, 0.34, until=245.2)
        cur = geo.box('ep_cursor', (0.020, 0.033, 0.004), (x0 + (len(line) + 0.4) * 0.028, y0 - 0.088, 0.026), mat=dark_ink, parent=root)
    cur['alpha'] = 1.0
    cur['glow'] = 1.0
    A.set_seg(cur, '["alpha"]', B_ON + 0.69, 245.2, lambda b: 1.0 if (b * 2) % 1 < 0.55 else 0.0, init=0.0)
    # the back: a plate and the game's security camera
    geo.box('ep_back_plate', (0.5, 0.5, 0.03), (0.35, 0.1, -0.125), mat=M.pbr('ep_backp', (0.08, 0.08, 0.09), rough=0.5, metal=0.6), parent=root)
    if p2.available('security_camera'):
        cr, carm, _ = p2.copy('security_camera', 'ep_cam', (0.35, 0.1, -0.14), (math.radians(90), 0, 0), parent=root)
        if carm.animation_data:
            carm.animation_data.action = None
    # still while the line types; from the epilogue's 0 it falls away from us, turning (edge on at about 2.2 s, its
    # back to us by 3.3 s), sinking toward the bottom of the frame
    axis = Vector((0.3, 0.25, -1.0)).normalized()        # its left edge leads, so it turns away from Wheatley
    base = Quaternion((1, 0, 0), math.radians(90))
    prev = [None]

    def loc(b):
        t = max(0.0, sec(b)) * 2.4
        return (-1.0 * t - 0.05 * t * t, 1.9 + 0.7 * t + 1.25 * t * t, -0.15 * t - 0.25 * t * t)

    def rot(b):
        t = max(0.0, sec(b)) * 2.4
        return _euler(Quaternion(axis, 0.66 * t + 0.03 * t * t) @ base, prev)
    A.set_seg(root, 'location', B0, 245.2, loc, init=(0, 1.9, 0))
    A.set_seg(root, 'rotation_euler', B0, 245.2, rot, init=(math.radians(90), 0, 0))
    for ob in [root] + list(root.children_recursive):
        if not ob.get('_always') and ob.get('_vis_range') is None:
            ob['_vis_range'] = (B0, 245.2)


# Wheatley remains in the middle distance on the right, with no speech or lip-sync.
def w_pos(b):
    t = sec(b)
    bob = RIGHT * (0.07 * math.sin(t * 0.83 + 0.4)) + UP * (0.09 * math.sin(t * 1.27)) + VIEW * (0.12 * math.sin(t * 0.61 + 1.3))
    return screen(0.48 - 0.008 * (b - T0), 0.30 - 0.004 * (b - T0), 4.5 + 0.015 * (b - T0)) + bob


def _wheatley(S):
    root = geo.empty('ep_wheatley', tuple(w_pos(B0)))
    model = 'personality_sphere_full'
    _, arm, meshes = p2.copy(model, 'ep_wheatley_m', rot=(0, 0, -math.pi / 2), parent=root, scale=0.9 / 0.72, action='@BindPose')
    strips = P.nla_clips(arm, model, [(245.1, '@sphere_glance_concerned', 5), (B_SIGH, '@sphere_sigh', 6)], base='@sphere_idle_concerned')
    # The original glance lasts 3.1 s; compress it to finish before the 248.5 sigh.
    strips[1].scale = 0.55
    # Keep the sigh's settled last pose: idle must not restart as another final action.
    strips[-1].extrapolation = 'HOLD_FORWARD'
    strips[-1].blend_out = 0.0
    lt = geo.light('ep_wheatley_eye', 'POINT', (0, -0.585, 0), energy=4, color=(0.25, 0.6, 1.0), radius=0.1, parent=root)
    A.set_seg(lt.data, 'energy', B0, B1, lambda b: 4.0 - 1.8 * E.smooth(E.prog(b, B_SIGH, B_SIGH + 2.5)))
    A.set_seg(root, 'location', B0, B1, lambda b: tuple(w_pos(b)), init=tuple(w_pos(B0)))
    prev = [None]

    def rot(b):
        p = w_pos(b)
        # A gentle tumble stops as the sigh settles, so the sigh is his last gesture.
        t = sec(b)
        d = (CAMP - p).normalized() + UP * (0.10 * math.sin(t * 0.9 + 0.5)) + RIGHT * (0.08 * math.sin(t * 0.57))
        return _look(d, 0.22 + 0.06 * t + 0.07 * math.sin(t * 0.7), prev)
    A.set_seg(root, 'rotation_euler', B0, B1, rot)


SC_KEYS = [(244.3, Vector((-2.4, 2.2, -0.3))), (244.8, Vector((-0.75, 1.5, -0.12))),
           (245.5, Vector((0.15, 1.0, 0.01))), (246.3, Vector((-0.25, 1.0, 0.02))),
           (247.0, Vector((1.4, 0.8, -0.2))), (247.5, Vector((2.8, -0.5, -0.6)))]


SC_FAR = [(247.5, Vector((2.8, -0.5, -0.6))), (247.9, Vector((7.0, 3.0, -0.2))), (248.4, Vector((7.5, 11.0, 1.2))),
          (248.9, Vector((2.5, 14.0, 1.9))), (249.3, Vector((-3.5, 12.5, 1.6))), (249.7, Vector((-6.5, 6.0, 0.6))),
          (250.0, Vector((-1.2, 0.95, 0.0)))]


def sc_pos(b):
    if M.ART and 247.5 <= b < B_LAST:
        # v12 (M10): the orbit's far side - out to the right, round behind Wheatley (small, quick, right to left), and it
        # is on our left again when the last pass starts. Without it the second pass came from nowhere.
        return spline(SC_FAR, b)
    if b < B_LAST:
        return spline(SC_KEYS, b) + UP * (0.03 * math.sin(b * 3.1))
    # Last pass: the board is attached to the same translation as the core.
    u = E.prog(b, B_LAST, B_LAST + 1.2)
    return Vector((-1.2 + 2.6 * u, 0.95, 0.05 * math.sin(u * 5.0)))


def _spacecore(S):
    sp = P.core('ep_spacecore', eye=(1.0, 0.72, 0.15), loc=tuple(sc_pos(B0)), r=0.42)
    A.set_seg(sp, 'location', B0, B1, lambda b: tuple(sc_pos(b)), init=tuple(sc_pos(B0)))
    prev = [None]

    def rot(b):
        p = sc_pos(b)
        to_cam = (CAMP - p).normalized()
        if b >= B_LAST:
            return _look(to_cam, 0.18 + 1.3 * (b - B_LAST), prev)
        along = sc_pos(b + 0.02) - p
        d = along.normalized() if along.length > 1e-6 else to_cam
        near = E.smooth(E.prog(2.4 - (p - CAMP).length, 0.0, 1.2))
        return _look(d.lerp(to_cam, near), 2.6 * sec(b), prev)
    A.set_seg(sp, 'rotation_euler', B0, B1, rot)
    for ob in [sp] + list(sp.children_recursive):
        if not ob.get('_always'):
            if M.ART:       # one range: two ranges that met at B_LAST hid the core for the whole last pass (v12 review cut, 250.4)
                A.visible(ob, 244.3, B_LAST + 1.2)
            else:
                A.visible(ob, 244.3, 247.5)
                A.visible(ob, B_LAST, B_LAST + 1.2)
            # finalize() must not add the entire set range to these two intervals.
            ob['_always'] = True
    black = geo.box('ep_carried_black', (6.0, 0.01, 4.0), (-4.15, 0.98, 0), mat=M.emit('ep_black', (0, 0, 0), 0.0))
    A.set_seg(black, 'location', B_LAST, B_LAST + 1.2, lambda b: (sc_pos(b).x - 3.0, 0.98, 0), init=(-4.15, 0.98, 0))
    black['_vis_range'] = (B_LAST, B1)


def _cam(S):
    # Fixed gaze keeps the carried black edge hidden behind the close core.
    tgt = CAMP + VIEW * 10.0
    S.key(B0, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=1.9, stop=True)
    S.key(T0, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=2.0)
    S.key(244.3, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=4.5)
    S.key(245.5, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=1.0)
    S.key(248.0, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=4.5)
    S.key(B_LAST, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=0.95)
    S.key(B1, tuple(CAMP), tuple(tgt), lens=LENS, fstop=8.0, focus=0.95, stop=True)
