"""One continuous camera.

Key poses are written in beats. Position, look-at target, up vector, lens, roll, f-stop and
focus are interpolated with cubic Hermite splines in beat time (C1 continuous). A key with
stop=True has zero velocity (Apple-style ease in/out); other keys pass through with
Catmull-Rom velocities. Everything is baked to per-frame keys on the single camera.

v5 (the user: "from start to finish a smooth bezier curve, no visible stutter"):
  * orientation is no longer a raw per-frame look-at. The camera's up direction is parallel-transported from frame to
    frame and only FOLLOWS the up hint where the hint is well defined, so looking straight up or down never flips the
    picture, and nothing can turn faster than MAX_ROLL per frame around the view axis.
  * position, orientation, lens and focus are low-passed with a small gaussian after the spline, so accelerations are
    continuous as well (no visible start/stop corners at keys).
  * beat "kicks" on the lens and impact shakes are gone (KICK_GAIN, SHAKE_GAIN): they read as stutter in playback.
  * build() prints every frame range where the camera still turns faster than WARN_RATE.
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion
from . import tb
from . import ease as E

KEYS = []
LAYERS = []   # fn(b) -> dict(pos=Vector, rot=(x,y,z) radians camera-local, lens=float, roll=float)
WARPS = {}    # index of segment start -> ease fn applied to local t (only for stop->stop segments)
AFTER = []    # v9: fn(camera_object) called once the camera is baked (things that must follow the real camera)
ACCENTS = []  # v8: (beat, gain) - the camera passes the key at that beat `gain` times faster (see accent())

SIGMA_POS = 2.6     # frames: gaussian low-pass on the camera position
SIGMA_ROT = 2.6     # frames: gaussian low-pass on the orientation
SIGMA_LENS = 3.0    # frames: lens / focus / f-stop
MAX_ROLL = 5.0      # degrees per frame the up direction may turn around the view axis while re-levelling
WARN_RATE = 6.5     # degrees per frame: anything faster is reported
KICK_GAIN = 0.0     # lens punch-ins on beats: off
SHAKE_GAIN = 0.45   # slow float only; shakes faster than SHAKE_MAXFREQ cycles/beat are dropped
SHAKE_MAXFREQ = 1.3


class Key:
    def __init__(self, b, pos, tgt, up=(0, 0, 1), lens=35.0, roll=0.0, fstop=8.0, focus=None, stop=False,
                 vel=None, tvel=None, warp=None, name=''):
        self.b = b
        self.pos = Vector(pos)
        self.tgt = Vector(tgt)
        self.up = Vector(up).normalized()
        self.lens = lens
        self.roll = roll
        self.fstop = fstop
        self.focus = focus    # None -> distance to target
        self.stop = stop
        self.vel = None if vel is None else Vector(vel)
        self.tvel = None if tvel is None else Vector(tvel)
        self.warp = warp      # easing for the segment ENDING at this key
        self.name = name
        self.gain = 1.0       # v8: speed accent at this key (accent())


def key(*a, **kw):
    k = Key(*a, **kw)
    KEYS.append(k)
    return k


def layer(fn, wants_pos=False):
    fn.wants_pos = wants_pos
    LAYERS.append(fn)


def focus_points(items):
    """rack focus: items = list of (b_in, b_hold_end, b_out, point) - focus pulls to `point` at b_in
    (0.15 beat pull), holds, then eases back to the key-framed focus by b_out."""
    items = sorted(items, key=lambda x: x[0])

    def fn(b, pos):
        best = None
        for b_in, b_hold, b_out, pt in items:
            if b_in - 0.2 <= b <= b_out:
                best = (b_in, b_hold, b_out, pt)
        if best is None:
            return None
        b_in, b_hold, b_out, pt = best
        d = (Vector(pt) - pos).length
        w = E.smooth(E.prog(b, b_in - 0.2, b_in)) * (1 - E.smooth(E.prog(b, b_hold, b_out)))
        return {'focus_mix': (d, w)}
    layer(fn, wants_pos=True)


def _chan(k, name):
    v = getattr(k, name)
    if name == 'focus' and v is None:
        return (k.tgt - k.pos).length
    return v


def _tangent(ks, i, name, explicit=None):
    k = ks[i]
    if k.stop:
        return 0 * _chan(k, name) if not isinstance(_chan(k, name), (int, float)) else 0.0
    if explicit is not None:
        return explicit
    if i == 0 or i == len(ks) - 1:
        return 0 * _chan(k, name) if not isinstance(_chan(k, name), (int, float)) else 0.0
    p0, p1, p2 = _chan(ks[i - 1], name), _chan(k, name), _chan(ks[i + 1], name)
    t0, t1, t2 = ks[i - 1].b, k.b, ks[i + 1].b
    # non-uniform Catmull-Rom (weighted finite difference)
    d0 = (p1 - p0) / (t1 - t0)
    d1 = (p2 - p1) / (t2 - t1)
    w0 = (t2 - t1) / (t2 - t0)
    w1 = (t1 - t0) / (t2 - t0)
    m = d0 * w0 + d1 * w1
    if name in ('pos', 'tgt'):
        # v5: never arrive at a key faster than three times the slower neighbouring segment - a fast move that runs into
        # a slow one would otherwise overshoot the next key and creep back (reads as a stutter)
        l0, l1, lm = d0.length, d1.length, m.length
        lim = 3.0 * min(l0, l1)
        if lm > lim and lm > 1e-9:
            m = m * (lim / lm)
        return m
    if name in ('focus', 'fstop', 'lens'):
        # monotone limiter (Fritsch-Carlson): these must never overshoot - a focus distance that dips toward zero
        # between two keys throws the whole frame out of focus
        if d0 * d1 <= 0:
            return 0.0
        lim = 3.0 * min(abs(d0), abs(d1))
        m = math.copysign(min(abs(m), lim), d0)
    return m


def _hermite(p0, p1, m0, m1, t, dt):
    t2, t3 = t * t, t * t * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return p0 * h00 + m0 * (h10 * dt) + p1 * h01 + m1 * (h11 * dt)


CHANNELS = ('pos', 'tgt', 'up', 'lens', 'roll', 'fstop', 'focus')


def evaluate(b, ks):
    """v15 (V4): the path at the rhythm-warped beat (wyg/rhythm.py). Everything that asks where the camera is - the solver
    below and the scenes' own trackers (GLaDOS's head, the turrets' lasers) - sees the same warped camera."""
    from . import rhythm
    return _evaluate(rhythm.warp(b), ks)


def _evaluate(b, ks):
    if b <= ks[0].b:
        i = 0
        t = 0.0
    elif b >= ks[-1].b:
        i = len(ks) - 2
        t = 1.0
    else:
        i = max(j for j in range(len(ks) - 1) if ks[j].b <= b)
        t = (b - ks[i].b) / (ks[i + 1].b - ks[i].b)
    k0, k1 = ks[i], ks[i + 1]
    dt = k1.b - k0.b
    if k0.gain != 1.0 or k1.gain != 1.0:
        # v8 speed accent: re-time the segment with a monotone Hermite t -> t' whose slopes at the two keys are their gains.
        # Keys keep their beats (everything synced to a key stays synced); the camera only runs faster through an accented
        # key and slower elsewhere in the two segments around it.
        t = _hermite(0.0, 1.0, k0.gain, k1.gain, t, 1.0)
    if k1.warp is not None:
        t = k1.warp(t)
    out = {}
    for ch in CHANNELS:
        m0 = _tangent(ks, i, ch, k0.vel if ch == 'pos' else (k0.tvel if ch == 'tgt' else None))
        m1 = _tangent(ks, i + 1, ch, k1.vel if ch == 'pos' else (k1.tvel if ch == 'tgt' else None))
        out[ch] = _hermite(_chan(k0, ch), _chan(k1, ch), m0, m1, t, dt)
    return out


def orient(pos, tgt, up, roll):
    f = (tgt - pos).normalized()
    u = up.normalized()
    r = f.cross(u)
    if r.length < 1e-5:
        u = Vector((0, 1, 0)) if abs(f.z) > 0.9 else Vector((0, 0, 1))
        r = f.cross(u)
    r.normalize()
    u2 = r.cross(f).normalized()
    m = Matrix((r, u2, -f)).transposed()  # columns: X=right, Y=up, Z=-forward
    q = m.to_quaternion()
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    return q


def _gauss(vals, sigma):
    """zero-phase gaussian low-pass of a list of floats / Vectors / Quaternions (ends are held)"""
    if sigma <= 0:
        return list(vals)
    R = int(math.ceil(sigma * 3))
    ws = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-R, R + 1)]
    tot = sum(ws)
    ws = [w / tot for w in ws]
    n = len(vals)
    out = []
    for i in range(n):
        acc = None
        for j, w in enumerate(ws):
            v = vals[min(n - 1, max(0, i + j - R))]
            acc = v * w if acc is None else acc + v * w
        out.append(acc)
    return out


def _rot_about(v, axis, ang):
    return Quaternion(axis, ang) @ v


def _signed_angle(a, b, axis):
    x = max(-1.0, min(1.0, a.dot(b)))
    ang = math.acos(x)
    return ang if axis.dot(a.cross(b)) >= 0 else -ang


def _frame_quat(f, u):
    r = f.cross(u).normalized()
    u2 = r.cross(f).normalized()
    return Matrix((r, u2, -f)).transposed().to_quaternion()


def solve(ks, frames):
    """base camera for every frame: smoothed position, transported + smoothed orientation, lens, f-stop, focus"""
    P, F, U, RL, LN, FS, FO = [], [], [], [], [], [], []
    for fr in frames:
        v = evaluate(tb.bt(fr), ks)
        P.append(v['pos'].copy())
        d = v['tgt'] - v['pos']
        F.append(d.normalized() if d.length > 1e-6 else Vector((0, 1, 0)))
        U.append(v['up'].normalized() if v['up'].length > 1e-6 else Vector((0, 0, 1)))
        RL.append(math.radians(v['roll']))
        LN.append(v['lens'])
        FS.append(v['fstop'])
        FO.append(v['focus'])
    P = _gauss(P, SIGMA_POS)
    LN, FS, FO = _gauss(LN, SIGMA_LENS), _gauss(FS, SIGMA_LENS), _gauss(FO, SIGMA_LENS)
    quats = []
    u = None
    mx = math.radians(MAX_ROLL)
    limited = 0
    for i in range(len(frames)):
        f = F[i]
        p = U[i] - f * U[i].dot(f)
        L = p.length
        d = _rot_about(p / L, f, -RL[i]) if L > 1e-4 else None        # same sign as the old q @ roll(Z): camera Z is -forward
        if u is None:
            u = d if d is not None else (Vector((0, 1, 0)) if abs(f.z) > 0.9 else Vector((0, 0, 1)))
        else:
            t = u - f * u.dot(f)
            u = t.normalized() if t.length > 1e-4 else (d if d is not None else u)
            if d is not None:
                ang = _signed_angle(u, d, f)
                wgt = E.smooth(E.prog(L, 0.12, 0.42))        # trust the hint unless we look nearly along it
                step = ang * wgt
                if abs(step) > mx:
                    step = math.copysign(mx, step)
                    limited += 1
                u = _rot_about(u, f, step)
        u = (u - f * u.dot(f)).normalized()
        q = _frame_quat(f, u)
        if quats and quats[-1].dot(q) < 0:
            q = -q
        quats.append(q)
    qs = _gauss(quats, SIGMA_ROT)
    quats = [q.normalized() for q in qs]
    return P, quats, LN, FS, FO, limited


def accent(b, gain):
    """v8: pass the camera key at beat b `gain` times faster (gain > 1: a rush through a transition; < 1: a softer
    arrival / start). 0 < gain <= 3 keeps the re-timing monotone."""
    ACCENTS.append((b, gain))


def build(cam_name='CAM', sensor=36.0, clip_end=5000.0):
    ks = sorted(KEYS, key=lambda k: k.b)
    for a, b in zip(ks, ks[1:]):
        if b.b - a.b < 1e-3:
            print(f'[cam] WARNING duplicate key beat {a.b} ({a.name!r}/{b.name!r}) - nudging')
            b.b = a.b + 0.02
    for b, g in ACCENTS:
        k = min(ks, key=lambda k: abs(k.b - b))
        if abs(k.b - b) > 0.05:
            print(f'[cam] WARNING accent at {b}: no key within 0.05 beat (nearest {k.b})')
            continue
        k.gain = g
    cd = bpy.data.cameras.new(cam_name)
    cd.sensor_width = sensor
    cd.clip_start = 0.02
    cd.clip_end = clip_end
    cd.dof.use_dof = True
    cam = bpy.data.objects.new(cam_name, cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.rotation_mode = 'QUATERNION'
    frames = list(range(0, tb.N_FRAMES + 1))
    bpos, bquat, blens, bfst, bfoc, limited = solve(ks, frames)
    locs, quats, lenses, fstops, focs = [], [], [], [], []
    prevq = None
    for i, f in enumerate(frames):
        b = tb.bt(f)
        pos, q = bpos[i], bquat[i]
        lens, fst, foc = blens[i], bfst[i], bfoc[i]
        roll = 0.0
        drot = Vector((0, 0, 0))
        for fn in LAYERS:
            d = fn(b, pos) if getattr(fn, 'wants_pos', False) else fn(b)
            if not d:
                continue
            if 'pos' in d:
                pos = pos + Vector(d['pos'])
            if 'rot' in d:
                drot += Vector(d['rot'])
            if 'lens' in d:
                lens += d['lens']
            if 'lens_mul' in d:
                lens *= d['lens_mul']
            if 'roll' in d:
                roll += d['roll']
            if 'focus' in d:
                foc = d['focus']
            if 'focus_mix' in d:
                dd, w = d['focus_mix']
                foc = foc + (dd - foc) * w
            if 'fstop' in d:
                fst = d['fstop']
        if roll:
            q = q @ Quaternion((0, 0, 1), math.radians(roll))
        if drot.length > 0:
            q = q @ Matrix.Rotation(drot.x, 3, 'X').to_quaternion() @ Matrix.Rotation(drot.y, 3, 'Y').to_quaternion() \
                @ Matrix.Rotation(drot.z, 3, 'Z').to_quaternion()
        if prevq is not None and prevq.dot(q) < 0:
            q = -q
        prevq = q
        locs.append(pos)
        quats.append(q)
        lenses.append(max(4.0, lens))
        fstops.append(max(0.5, fst))
        focs.append(max(0.05, foc))
    # report anything that still turns fast
    runs = []
    for i in range(1, len(quats)):
        w = math.degrees(2 * math.acos(min(1.0, abs(quats[i].dot(quats[i - 1])))))
        if w > WARN_RATE:
            if runs and i - runs[-1][1] <= 2:
                runs[-1][1] = i
                runs[-1][2] = max(runs[-1][2], w)
            else:
                runs.append([i, i, w])
    for a, b_, w in runs:
        print(f'[cam] FAST TURN beats {tb.bt(a):.2f}-{tb.bt(b_):.2f} peak {w:.1f} deg/frame')
    print(f'[cam] roll limiter active on {limited} frames')
    ad = cam.animation_data_create()
    ad.action = bpy.data.actions.new('CAM_act')
    cad = cd.animation_data_create()
    cad.action = bpy.data.actions.new('CAMDATA_act')

    def put(owner, act, path, idx, vals):
        fc = act.fcurve_ensure_for_datablock(owner, path, index=idx)
        kp = fc.keyframe_points
        kp.add(len(frames))
        kp.foreach_set('co', [x for f, v in zip(frames, vals) for x in (f, v)])
        kp.foreach_set('interpolation', [1] * len(frames))
        fc.update()
    for i in range(3):
        put(cam, ad.action, 'location', i, [p[i] for p in locs])
    for i in range(4):
        put(cam, ad.action, 'rotation_quaternion', i, [q[i] for q in quats])
    put(cd, cad.action, 'lens', 0, lenses)
    put(cd, cad.action, 'dof.aperture_fstop', 0, fstops)
    put(cd, cad.action, 'dof.focus_distance', 0, focs)
    print(f'[cam] {len(ks)} keys, {len(frames)} frames baked')
    return cam


def reset():
    KEYS.clear()
    LAYERS.clear()
    ACCENTS.clear()
    AFTER.clear()


def baked_pos(camobj, f):
    """v9: the baked camera's world position at frame f (after smoothing, accents and layers)"""
    from mathutils import Vector as _V
    act = camobj.animation_data.action
    return _V([act.fcurve_ensure_for_datablock(camobj, 'location', index=i).evaluate(f) for i in range(3)])


# ----------------------------------------------------------------------------- layers
def shake(b0, b1, amp_pos=0.02, amp_rot=0.004, freq=1.5, seed=3, fade=0.5):
    """handheld/FPV noise in [b0,b1] (freq in cycles per beat)"""
    if freq > SHAKE_MAXFREQ or SHAKE_GAIN <= 0:
        return
    amp_pos, amp_rot, fade = amp_pos * SHAKE_GAIN, amp_rot * SHAKE_GAIN, max(fade, 1.0)

    def fn(b):
        if b < b0 or b > b1:
            return None
        w = E.window(b, b0, b1, fade, fade)
        x = b * freq
        return {'pos': (amp_pos * w * E.fbm(x, seed), amp_pos * w * E.fbm(x, seed + 5), amp_pos * w * E.fbm(x, seed + 9)),
                'rot': (amp_rot * w * E.fbm(x, seed + 13), amp_rot * w * E.fbm(x, seed + 21), 0.6 * amp_rot * w * E.fbm(x, seed + 29))}
    layer(fn)


def kicks(beats, amount=0.035, decay=0.35, rot=0.0):
    """lens punch-in on the given beats (multiplicative)"""
    bs = sorted(beats)
    amount, rot = amount * KICK_GAIN, rot * KICK_GAIN
    if amount == 0 and rot == 0:
        return

    def fn(b):
        m = 0.0
        for x in bs:
            if x > b:
                break
            if b - x < 2:
                m = max(m, E.pulse(b, x, 0.03, decay))
        if m <= 0:
            return None
        d = {'lens_mul': 1 + amount * m}
        if rot:
            d['rot'] = (rot * m, 0, 0)
        return d
    layer(fn)
