"""v8 (G7, the user: "the new GLaDOS model is good but her animation is too flat"): GLaDOS acts.

Phrase-level poses - a lean in, a recoil, a turn away, a curious tilt - not a nod on every word (the user disliked that
in v4). Each move is a damped spring from the current pose to the next, so it starts softly, overshoots a little and
settles like something heavy hanging from the ceiling. The whole body swings after the head from the ceiling mount
(follow-through, lagged and smaller), and a slow breath never lets her freeze.

Neck euler (degrees): x > 0 looks down, y tilts, z > 0 turns toward local +X.

v16 (W10, the user: "GLaDOS光圈的动画可以调整加入更多小动态，类似于眼动和对焦的感觉"): the lens is never done focusing
(focus_offset: a small servo step every 0.5-1.6 beats, now and then a hunt past it and back; added to the openness by
iris_score / iris_mood, faded out as the iris closes, and turning the blade ring a few degrees as real aperture blades
turn), and the optic moves like an eye (saccades: micro-darts every 0.3-0.8 beats and now and then a real glance that
holds and comes back).
"""
import bisect
import random
import math
from mathutils import Vector
from . import anim as A, ease as E, geo, props as P


def swing_rig(G):
    """insert a pivot at the ceiling mount above G['root'] so the whole body can swing from it"""
    root = G['root']
    mount = G['mount']
    piv = geo.empty(root.name + '_swing', (0, 0, 0), (0, 0, 0), root.parent)
    piv.rotation_euler = root.rotation_euler.copy()
    piv.location = root.location + root.rotation_euler.to_matrix() @ mount
    for k in ('_vis_range', '_noparent', '_always'):
        if k in root:
            piv[k] = root[k]
    root.parent = piv
    root.rotation_euler = (0, 0, 0)
    root.location = -mount
    G['swing'] = piv
    return piv


def pose_fn(poses, response=1.2, damping=0.62):
    """poses: [(beat, (x, y, z) degrees, response or None)], the first one is the rest pose. Returns f(b) -> radians."""
    poses = sorted(poses, key=lambda p: p[0])

    def f(b):
        v = Vector(poses[0][1])
        for (b0, p, r), (_, q, _) in zip(poses[1:], poses[:-1]):
            if b <= b0:
                break
            v += (Vector(p) - Vector(q)) * E.spring(b - b0, r or response, damping)
        return Vector([math.radians(x) for x in v])
    return f


# round 2 (H1, the user: "her motion is monotonous and lacks detail ... the wires and attachments should at least move
# along with her"): everything that hangs off her follows late. Each bone gets, added on top of what it already does,
# the difference between where the head was a moment ago and where it is now - zero at rest, a bend against the move
# while it happens, an overshoot as it stops - later and larger toward the tips, plus a small sway of its own so nothing
# is ever frozen. The hanging spine bends as a wave; the two arms whip a little; the ear disc and bolts tick.
_FT = ([(f'glados_main_string_0{k}', 0.10 + 0.07 * k, 0.05 + 0.012 * k, 0.15) for k in range(1, 6)]
       + [(f'arm02_0{k}', 0.18 + 0.09 * k, 0.05 + 0.03 * k, 0.5) for k in range(1, 7)]
       + [(f'arm_01_{k:02d}', 0.20 + 0.045 * k, 0.05 + 0.014 * k, 0.5) for k in (1, 3, 5, 7, 9, 11)]
       + [('glados_export_ear_rotate', 0.3, 0.25, 0.8), ('glados_export_bolt_rotate', 0.42, 0.3, 0.6),
          ('glados_export_head_rotate_outer', 0.22, 0.10, 0.3)])


def _follow_through(G, b0, b1, fn, seed):
    arm = G.get('arm')
    if arm is None:
        return
    for n, (bone, lag, gain, sway) in enumerate(_FT):
        pb = arm.pose.bones.get(bone)
        if pb is None:
            continue
        e = geo.empty(f"{G['root'].name}_ft{n}_{int(b0 * 10)}", (0, 0, 0), (0, 0, 0), G['root'])
        ph = seed * 7.0 + n * 1.7

        def rot(b, lag=lag, gain=gain, sway=sway, ph=ph):
            d = (fn(b - lag) - fn(b)) * 0.7          # v13 (P9): the trailing parts follow, they do not flail
            w = math.radians(sway) * E.smooth(E.prog(b, b0, b0 + 1.5))
            # bend only (the bone's own length axis, Y, is left alone: no twisting of cables)
            return ((d.x + 0.4 * d.y) * gain + w * math.sin(2 * math.pi * (b / 5.3) + ph), 0.0,
                    (d.z + 0.4 * d.y) * gain + w * math.sin(2 * math.pi * (b / 7.1) + ph * 1.3))
        A.set_seg(e, 'rotation_euler', b0, b1, rot)
        c = pb.constraints.new('COPY_ROTATION')
        c.target = e
        c.target_space = 'LOCAL'
        c.owner_space = 'LOCAL'
        c.mix_mode = 'ADD'
        c.name = f'ft_{int(b0 * 10)}'


_FOCUS = []                     # (beat, setting) events of focus_offset, built once for the whole film
PUPIL = 0.6                     # pupil shift (eye-local m; the iris radius is 0.158) per radian the optic turns


def focus_offset(b):
    """the lens refocusing, -1..1, as a function of the film beat (so each scene gets its own pattern): every 0.7-1.8
    beats a servo step to a new setting (a 0.22-beat spring, one small overshoot - about three frames); one step in four
    hunts - it goes past by half again and comes back 0.2 beat later"""
    if not _FOCUS:
        rnd = random.Random(1616)
        t, cur = -4.0, 0.0
        while t < 262.0:
            nxt = rnd.uniform(-1.0, 1.0)
            if rnd.random() < 0.25:
                _FOCUS.append((t, nxt + 0.5 * (nxt - cur)))
                t += rnd.uniform(0.18, 0.26)
            _FOCUS.append((t, nxt))
            cur = nxt
            t += rnd.uniform(0.7, 1.8)
    j = bisect.bisect_right(_FOCUS, (b, 9.0))
    if j == 0:
        return 0.0
    k = max(0, j - 6)                          # older steps have settled
    v = _FOCUS[k - 1][1] if k > 0 else 0.0
    for i in range(k, j):
        t0, x = _FOCUS[i]
        y = _FOCUS[i - 1][1] if i > 0 else 0.0
        v += (x - y) * E.spring(b - t0, 0.22, 0.6)
    return v


def _focus_u(v, b, amp=0.22):
    """the focus step in openness units, faded out as the iris closes (a pinhole, a snap or a blink stays clean)"""
    return amp * focus_offset(b) * E.smooth(E.prog(v, 0.7, 1.5))


def saccades(G, b0, b1, seed=0, amp=2.4):
    """v11: the optic is never dead still. v16 (W10): it moves like an eye - micro-darts every 0.3-0.8 beats (under
    half of amp round where it is looking) and, one time in four, a real glance (amp .. 1.8 amp) that holds 0.6-1.4
    beats and comes back to us; each a fast servo move (0.14-beat spring, a small overshoot, then still), with a slow
    drift under them. The optic assembly turns inside its socket (the head does not), the pupil - blades, glow, core -
    shifts inside the rim with it (PUPIL), and the blade ring turns with the focus steps."""
    import bpy
    ob = bpy.data.objects.get(G['root'].name + '_optic')
    if ob is None:
        return
    rnd = random.Random(seed)
    ev, t = [], b0 + 0.3
    centre, cur = Vector((0, 0, 0)), Vector((0, 0, 0))
    while t < b1:
        if rnd.random() < 0.25:
            a = rnd.uniform(0, 2 * math.pi)
            r = math.radians(amp * rnd.uniform(1.0, 1.8))
            glance = Vector((r * math.sin(a) * 0.7, 0, r * math.cos(a)))
            ev.append((t, cur.copy(), glance))
            t += rnd.uniform(0.6, 1.4)
            cur = glance
            nxt = centre + Vector((math.radians(rnd.uniform(-0.3, 0.3) * amp), 0, math.radians(rnd.uniform(-0.3, 0.3) * amp)))
        else:
            nxt = centre + Vector((math.radians(rnd.uniform(-0.4, 0.4) * amp), 0, math.radians(rnd.uniform(-0.5, 0.5) * amp)))
        ev.append((t, cur.copy(), nxt))
        cur = nxt
        t += rnd.uniform(0.3, 0.8)

    def rot(b):
        v = Vector((0, 0, 0))
        for t0, a_, c_ in ev:
            if b < t0:
                break
            v = a_ + (c_ - a_) * E.spring(b - t0, 0.14, 0.62)
        w = E.smooth(E.prog(b, b0, b0 + 0.5))
        return tuple(w * (v + Vector((0.004 * math.sin(b * 2.1 + seed), 0, 0.005 * math.sin(b * 1.3 + seed * 2)))))
    A.set_seg(ob, 'rotation_euler', b0, b1, rot)
    iris = G['eye']['iris']
    r0 = tuple(iris.rotation_euler)            # (90 deg, 0, 0): the blade ring faces -Y; its own axis is the parent's Y
    A.set_seg(iris, 'rotation_euler', b0, b1,
              lambda b: (r0[0], r0[1] + math.radians(9.0) * focus_offset(b) + math.radians(1.5) * math.sin(0.7 * b + seed), r0[2]),
              init=r0)
    # the pupil looks: the blades, the glow and the core shift inside the rim the way the optic turns (a turn of the
    # optic about its own centre hardly moves a flat pupil on screen - the first try was invisible)
    eye = G['eye']
    for part in ('iris', 'glow', 'core'):
        base = Vector(eye[part].location)
        A.set_seg(eye[part], 'location', b0, b1,
                  lambda b, base=base: tuple(base + Vector((PUPIL * rot(b)[2], 0, -PUPIL * rot(b)[0]))), init=tuple(base))


def perform(G, b0, b1, poses, base=None, body=0.3, lag=0.4, breath=0.8, response=1.2, damping=0.62, seed=0.0):
    """animate G's neck from the poses (plus an optional base(b) -> radians Vector, e.g. tracking the camera) and swing
    the body after it. Call swing_rig(G) first if the body should move."""
    fn = pose_fn(poses, response, damping)

    def neck(b):
        v = fn(b) + (base(b) if base else Vector((0, 0, 0)))
        br = math.radians(breath) * E.smooth(E.prog(b, b0, b0 + 1.5))     # eased in: no jump where the segment starts
        v += Vector((br * math.sin(2 * math.pi * (b / 4.0 + seed)), 0.6 * br * math.sin(2 * math.pi * (b / 6.5 + seed + 0.3)),
                     0.8 * br * math.sin(2 * math.pi * (b / 8.0 + seed + 0.6))))
        return tuple(v)
    A.set_seg(G['head'], 'rotation_euler', b0, b1, neck)
    _follow_through(G, b0, b1, fn, seed)
    if 'swing' in G and body > 0:
        rest = Vector(G['swing'].rotation_euler)

        def sw(b):
            v = fn(b - lag) - fn(b0 - 10)
            # the head turning one way swings the mass the other way (a pendulum hanging from the mount)
            return tuple(rest + Vector((-0.35 * v.x, 0.5 * v.y, 0.45 * v.z)) * body
                         + Vector((0.006 * math.sin(2 * math.pi * (b / 7.0 + seed)), 0.004 * math.sin(2 * math.pi * (b / 9.0 + seed)), 0))
                         * E.smooth(E.prog(b, b0, b0 + 1.5)))
        A.set_seg(G['swing'], 'rotation_euler', b0, b1, sw)


def iris_mood(G, b0, b1, moods, response=0.7, damping=0.6):
    """iris openness from (beat, u) targets (u: ~0.6 pinhole .. 3.1 wide), sprung"""
    moods = sorted(moods)

    def u(b):
        v = moods[0][1]
        for (bb, x), (_, y) in zip(moods[1:], moods[:-1]):
            if b <= bb:
                break
            v += (x - y) * E.spring(b - bb, response, damping)
        return v + _focus_u(v, b)
    P.animate_aperture(G['eye']['iris'], u, b0, b1)


# ----------------------------------------------------------------------------- v15 (V5): the iris as a face
# The user (2026-11-23): "GLaDOS动画也是过于平缓，眼睛光圈作为情感表现现在做的也不够好". v13 had answered "overacted" with
# slow, heavily damped springs (2.2-2.6 beats, damping 0.85) - the head drifted and the iris sat wide open. v15: moves
# land like a servo (a 0.3-0.6 beat spring at damping ~0.72: one small overshoot, no wobble), hold between them, and the
# iris carries the feeling - a vocabulary of states and quick gestures the scenes combine:
#   state targets (focus, warmth, stare, sadness ...): iris_states([(beat, u, response, damping)])
#   snap   - shut toward `to` in ~3 frames (a flinch, a stab of anger), hold, reopen with a small bounce
#   blink  - a mechanical blink: closed in 3 frames, 2 frames shut, open in 6 (punctuation at a phrase end)
#   hunt   - the lens hunting focus after a change: a small decaying over-and-back
#   tremble- a fine flutter of the blades (emotion held back)
# glow_score() turns the same gestures into light: a flash on a snap, dimming on a blink.

def iris_states(targets, damping=0.72):
    """targets: [(beat, u, response)] (first = rest). Returns u(b), each change sprung like iris_mood but with its own
    response (seconds matter: a stare closes in half a beat, sadness opens over two)"""
    targets = sorted(targets, key=lambda t: t[0])

    def u(b):
        v = targets[0][1]
        for (bb, x, r), (_, y, _) in zip(targets[1:], targets[:-1]):
            if b <= bb:
                break
            v += (x - y) * E.spring(b - bb, r, damping)
        return v
    return u


def snap_env(b, b0, attack=0.17, hold=0.15, release=0.5):
    """0 -> 1 over `attack` (in_out), held, back to 0 over `release` with a 5% undershoot (the bounce)"""
    d = b - b0
    if d <= 0:
        return 0.0
    if d < attack:
        return E.smooth(d / attack)
    d -= attack
    if d < hold:
        return 1.0
    d -= hold
    return 1.0 - E.spring(d, release * 1.2, 0.68)


def blink_env(b, b0):
    """a mechanical blink starting at b0: shut in 3 frames, 2 frames closed, open in 6 (1 beat = 18 frames)"""
    d = (b - b0) * 18.0
    if d <= 0 or d >= 11:
        return 0.0
    if d < 3:
        return E.smooth(d / 3)
    if d < 5:
        return 1.0
    return 1.0 - E.smooth((d - 5) / 6)


def hunt(b, b0, amp=0.3, freq=2.6, decay=0.32):
    """the lens hunting focus: a decaying over-and-back after b0 (additive, in u)"""
    d = b - b0
    if d <= 0:
        return 0.0
    return amp * math.sin(2 * math.pi * freq * d) * math.exp(-d / decay)


def tremble(b, b0, b1, amp=0.05):
    """a fine flutter of the blades inside [b0, b1] (additive, in u)"""
    w = E.window(b, b0, b1, 0.4, 0.4)
    if w <= 0:
        return 0.0
    return amp * w * (0.6 * math.sin(2 * math.pi * 7.3 * b) + 0.4 * math.sin(2 * math.pi * 11.9 * b + 1.7))


def iris_score(state, snaps=(), blinks=(), hunts=(), trembles=(), closed=0.2):
    """u(b) = the sprung state, pulled toward `to` by each snap and shut by each blink, plus hunts and trembles, plus
    (v16) the lens refocusing (focus_offset).
    snaps: [(beat, to, attack, hold, release)], blinks: [beat], hunts: [(beat, amp)], trembles: [(b0, b1, amp)]"""
    def u(b):
        v = state(b)
        for (b0, to, at, ho, re) in snaps:
            w = snap_env(b, b0, at, ho, re)
            if w:
                v = v + (to - v) * w
        for b0 in blinks:
            w = blink_env(b, b0)
            if w:
                v = v + (closed - v) * w
        v += sum(hunt(b, b0, a) for b0, a in hunts)
        v += sum(tremble(b, b0, b1, a) for b0, b1, a in trembles)
        return max(0.05, v + _focus_u(v, b))
    return u


def glow_score(base, snaps=(), blinks=(), flash=0.8):
    """the optic's light follows its face: base(b) * (1 + a flash on each snap) * (dimmed while a blink is shut)"""
    def g(b):
        v = base(b)
        for (b0, to, at, ho, re) in snaps:
            v *= 1 + flash * E.pulse(b, b0, at, 0.55)
        for b0 in blinks:
            v *= 1 - 0.75 * blink_env(b, b0)
        return v
    return g
