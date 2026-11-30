"""v15 (V2/V3/V8): the disaster chamber is taken apart IN the frame, then the funnel catches what is left.

The user (2026-11-23): "灾难场景碎片剥离一直处于视野边缘看不清，希望能快点进到视野里，远处的墙也是，剥离后可以露出后面的废墟高细节
质量场景 ... 在整个场景即将被完全摧毁的时候才及时出现光柱连带一些物体一起向上吸引". In v14 only the side walls failed, and
their panels flew outward, away from a camera that flies down the middle with an 18-20 mm lens: always at the edge.

Now, on the drums of line 28 (kicks 178.0 179.0 179.25 180.0 181.25 182.25 183.25 184.0):
  far wall   - from 178.0 it tears out from its centre, ring after ring, the panels tipping back off their bottom edge and
               falling into the pit behind (dead ahead of us, the ruin coming through); the bottom row slams forward onto
               the floor; by ~183 it is nearly gone
  pod        - GPT-G1: at 182.25 (a kick; at 180.0 DISASTER's own letters fill the frame) a pod hanging behind it loses its A
               support, drops, is caught by B and swings across the two lit windows behind it
  side walls - the front of failure runs ahead of us faster and earlier; the two bottom rows fall INTO the room and slam
               down, the rest tip out and drop into the side pits
  ceiling    - on the kicks from 181.25 its plates come down ahead of us, either side of our corridor, through the frame
  floor      - from 182.8 the floor ahead breaks away row by row, far to near, into the dark below - only the emitter's
               island is left (the funnel, s23, charges from 184.0 and fires at 184.6)
  capture    - after 184.6 whatever is still falling near the beam is caught and carried up round it
The kit (Astra, kit_panels / kit_ruins) builds everything static in its rest pose; all the motion is here. Units: metres,
beats; gravity 9.81 m/s^2 = 3.53 m/beat^2 (100 BPM).
"""
import math
import random
from mathutils import Vector, Matrix, Quaternion
from .. import anim as A, ease as E, data as D, fx as FX, mat as M

G = 3.53                       # m / beat^2
AXIS = Vector((0.0, 70.0))     # the funnel's axis (s22 coordinates)
B_FIRE = 184.6
B_CHARGE = 184.0
R_CAPTURE = 11.0
CAM_Y = ((177.3, 2.0), (178.0, 4.0), (178.9, 13.0), (179.75, 21.5), (180.6, 24.6), (181.6, 32.5), (182.75, 42.0),
         (184.0, 50.5), (185.2, 57.3), (186.0, 60.9), (189.0, 66.0))


def cam_y(b):
    for (b0, y0), (b1, y1) in zip(CAM_Y, CAM_Y[1:]):
        if b <= b1:
            return y0 + (y1 - y0) * max(0.0, (b - b0) / (b1 - b0))
    return CAM_Y[-1][1]


def _q(axis, ang):
    return Quaternion(Vector(axis).normalized(), ang)


# ----------------------------------------------------------------------------- one rigid piece
class Piece:
    """rest pose (loc, quat); optional hinge (world point offset from the centre, world axis); a schedule of phases.
    pose(b) -> (loc, quat) in s22 coordinates."""

    def __init__(self, ob, loc, quat, floor_z):
        self.ob, self.loc0, self.q0, self.floor_z = ob, Vector(loc), quat.copy(), floor_z
        self.t_shudder = self.t_tip = self.t_free = None
        self.hinge = self.haxis = None
        self.tip_to = 0.0
        self.spin = Vector((0, 0, 0))
        self.kick = Vector((0, 0, 0))
        self.t_drop = None          # when the floor under it (if it lands) falls away
        self.landed = None          # (t_land, loc, quat) once computed
        self.catch = True

    # hinge tipping: centre and rotation at angle th about the hinge
    def _tipped(self, th):
        r = _q(self.haxis, th)
        return self.hinge + r @ (self.loc0 - self.hinge), r @ self.q0

    def _tip_angle(self, b):
        u = E.prog(b, self.t_tip, self.t_free)
        return self.tip_to * u * u                       # gravity-like: slow off the mark, fast at the break

    def _free_start(self):
        if self.t_tip is None:
            return self.loc0, self.q0, Vector((0, 0, 0))
        c1, q1 = self._tipped(self.tip_to)
        eps = 0.02
        c0, _ = self._tipped(self._tip_angle(self.t_free - eps))
        return c1, q1, (c1 - c0) / eps

    def _ballistic(self, b):
        c, q, v = self._free_start()
        dt = b - self.t_free
        p = c + (v + self.kick) * dt + Vector((0, 0, -0.5 * G * dt * dt))
        ang = self.spin.length * dt
        rq = _q(self.spin, ang) @ q if ang > 1e-6 else q
        return p, rq

    def _landing(self):
        """first time the falling centre reaches the floor (if the floor is still there), else None"""
        if self.landed is not None or self.t_free is None:
            return self.landed
        c, q, v = self._free_start()
        vz = v.z + self.kick.z
        h = c.z - self.floor_z
        disc = vz * vz + 2 * G * h
        if h <= 0 or disc < 0:
            self.landed = False
            return False
        dt = (vz + math.sqrt(disc)) / G
        t_land = self.t_free + dt
        p, rq = self._ballistic(t_land)
        if not floor_there(p, t_land):
            self.landed = False
            return False
        # flat: the nearest orientation with the panel's thin axis (local Y) vertical
        n = rq @ Vector((0, 1, 0))
        flip = Vector((0, 0, 1 if n.z >= 0 else -1))
        flat = n.rotation_difference(flip) @ rq
        self.landed = (t_land, Vector((p.x, p.y, self.floor_z)), rq, flat)
        self.t_drop = floor_drop_time(p)
        return self.landed

    def pose(self, b):
        if self.t_shudder is not None and self.t_shudder < b < (self.t_tip if self.t_tip is not None else self.t_free):
            s = E.prog(b, self.t_shudder, self.t_tip or self.t_free)
            j = 0.018 * s * math.sin(b * 41.0) + 0.012 * s * math.sin(b * 67.0 + 1.3)
            return self.loc0 + Vector((0, 0, j)), _q((1, 0.3, 0), 0.02 * s * math.sin(b * 53.0)) @ self.q0
        if self.t_tip is not None and self.t_tip <= b < self.t_free:
            return self._tipped(self._tip_angle(b))
        if self.t_free is None or b < (self.t_tip if self.t_tip is not None else self.t_free):
            return self.loc0, self.q0
        land = self._landing()
        if land:
            t_land, p_land, q_land, q_flat = land
            if b >= t_land:
                s = E.out_cubic(E.prog(b, t_land, t_land + 0.16))
                p = p_land + Vector((0, 0, 0.15 * math.sin(math.pi * s) * (1 - s)))       # a small bounce
                q = q_land.slerp(q_flat, s)
                if self.t_drop is not None and b > self.t_drop:
                    dt = b - self.t_drop
                    p = p + Vector((0, 0, -0.5 * G * dt * dt))
                    q = _q((1, 0.4, 0.2), 0.5 * dt) @ q
                return self._caught(b, p), q
        p, q = self._ballistic(b)
        return self._caught(b, p), q

    def _caught(self, b, p):
        """after the funnel fires, a piece falling near its axis is drawn in and carried up round it"""
        if not self.catch or b <= B_FIRE:
            return p
        rel = Vector((p.x, p.y)) - AXIS
        d = rel.length
        if d > R_CAPTURE + 3:
            return p
        w = E.smooth(E.prog(R_CAPTURE + 3 - d, 0.0, 4.0)) * E.smooth(E.prog(b, B_FIRE, B_FIRE + 0.5))
        if w <= 0:
            return p
        t = b - B_FIRE
        a0 = math.atan2(rel.y, rel.x)
        r = max(1.6, min(d, 3.0) * (1 - 0.35 * E.smooth(E.prog(t, 0, 1.2))))
        a = a0 + 1.1 * t
        rise = p.z + 1.8 * t + 1.2 * t * t
        spiral = Vector((AXIS.x + r * math.cos(a), AXIS.y + r * math.sin(a), max(p.z, rise)))
        return p.lerp(spiral, w)


# ----------------------------------------------------------------------------- the floor and when each part goes
_FLOOR = {}


def floor_drop_time(p):
    """when the floor under p falls away (None: it stays). From 183.25, far to near; the emitter's island stays."""
    if (Vector((p.x, p.y)) - AXIS).length < 6.0:
        return None
    if p.y < 47.0:
        return None
    t = 182.8 + (85.0 - p.y) / 38.0 * 0.9             # 85 m -> 182.8, 47 m -> 183.7: the pit is open when we look down (183.7-184.35)
    return t + 0.06 * math.sin(p.x * 1.7)


def floor_there(p, b):
    t = floor_drop_time(p)
    return t is None or b < t


# ----------------------------------------------------------------------------- the choreography
def animate(S, layout, FLOOR):
    rnd = random.Random(1522)
    kicks = D.kicks(177.9, 186.1)
    pieces = []

    def rest(ob):
        # the kit parents every piece to S.root and places it in s22's own coordinates
        q = ob.rotation_euler.to_quaternion() if ob.rotation_mode != 'QUATERNION' else ob.rotation_quaternion.copy()
        return Vector(ob.location), q

    # far wall: ring after ring from its centre, tipping back into the pit; the bottom row slams forward
    for rec in layout['far_wall']:
        ob = rec['object']
        loc, q = rest(ob)
        col, row = rec['col'], rec['row']
        r = math.hypot(col - 4.5, (row - 2.2) * 1.15)
        if r > 1.2 and rnd.random() < 0.12:
            continue                                         # a few hang on to the end
        pc = Piece(ob, loc, q, FLOOR + 0.25)
        t0 = 177.95 + 0.95 * r ** 0.9 + rnd.uniform(-0.08, 0.1)
        if r < 1.0:
            t0 = 178.0 + rnd.uniform(0.0, 0.06)            # the first ones on the kick
        pc.t_shudder = t0 - 0.3
        pc.t_tip = t0
        pc.hinge = loc + q @ Vector(rec['hinge_local'])
        pc.haxis = q @ Vector(rec['hinge_axis_local'])
        if row == 0:
            pc.tip_to = math.radians(rnd.uniform(86, 92))   # forward, flat onto the floor
            pc.t_free = t0 + rnd.uniform(0.42, 0.55)
            c_flat, q_flat = pc._tipped(pc.tip_to)              # it ends lying on the floor, hinged at its foot
            pc.landed = (pc.t_free, c_flat, q_flat, q_flat)
            pc.t_drop = floor_drop_time(c_flat)
        else:
            pc.tip_to = -math.radians(rnd.uniform(30, 62))
            pc.t_free = t0 + rnd.uniform(0.3, 0.5)
            pc.kick = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(2.0, 4.5), rnd.uniform(0.0, 1.0)))
            pc.spin = Vector((rnd.uniform(-1.6, -0.4), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.5, 0.5)))
        pieces.append(pc)

    # side walls: faster, earlier; the two bottom rows fall into the room, the rest tip out into the side pits
    for rec in layout['side_walls']:
        ob = rec['object']
        loc, q = rest(ob)
        col, row, side = rec['col'], rec['row'], rec['side']
        if rnd.random() < 0.12:
            continue
        y = loc.y
        t0 = 178.2 + max(0.0, y - 4.0) / 18.0 + rnd.uniform(-0.2, 0.55) + 0.06 * (7 - row)
        pc = Piece(ob, loc, q, FLOOR + 0.25)
        pc.t_shudder = t0 - 0.3
        pc.t_tip = t0
        pc.hinge = loc + q @ Vector(rec['hinge_local'])
        pc.haxis = q @ Vector(rec['hinge_axis_local'])
        pc.arm = rec.get('arm')
        if row <= 1:
            pc.tip_to = math.radians(rnd.uniform(70, 88))   # into the room
            pc.t_free = t0 + rnd.uniform(0.4, 0.55)
            pc.kick = Vector((-side * rnd.uniform(1.0, 2.5), rnd.uniform(-0.5, 0.5), 0.0))
            pc.spin = Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.6, 0.6)))
        else:
            pc.tip_to = -math.radians(rnd.uniform(25, 55))  # out, into the side pits
            pc.t_free = t0 + rnd.uniform(0.3, 0.45)
            pc.kick = Vector((side * rnd.uniform(2.0, 6.0), rnd.uniform(-1.5, 2.5), rnd.uniform(-0.5, 1.5)))
            pc.spin = Vector((rnd.uniform(-1.4, 1.4), rnd.uniform(-1.2, 1.2), rnd.uniform(-0.8, 0.8)))
        pieces.append(pc)

    # ceiling: plates come down on the kicks from 181.25, ahead of us and either side of our corridor
    drops = [k for k in kicks if k >= 181.2]
    for rec in layout.get('ceiling', []):
        ob = rec['object']
        loc, q = rest(ob)
        if abs(loc.x) < 7.0:
            continue
        ahead = None
        for k in drops:
            dy = loc.y - cam_y(k)
            if 10.0 <= dy <= 34.0 and rnd.random() < 0.55:
                ahead = k
                break
        if ahead is None:
            continue
        pc = Piece(ob, loc, q, FLOOR + 0.25)
        pc.t_shudder = ahead - 0.25
        pc.t_free = ahead + rnd.uniform(0.0, 0.12)
        pc.kick = Vector((rnd.uniform(-1.0, 1.0) - 0.4 * math.copysign(1, loc.x), rnd.uniform(-1.0, 1.0), -rnd.uniform(3.0, 5.0)))
        pc.spin = Vector((rnd.uniform(-1.0, 1.0), rnd.uniform(-1.0, 1.0), rnd.uniform(-0.6, 0.6)))
        pieces.append(pc)

    # the floor ahead breaks away, far to near; the island stays
    for rec in layout['floor']:
        ob = rec['object']
        if rec['kind'] == 'island':
            continue
        loc, q = rest(ob)
        t = floor_drop_time(loc)
        if t is None:
            continue
        pc = Piece(ob, loc, q, -1e9)
        pc.catch = True
        pc.t_shudder = t - 0.22
        pc.t_tip = t
        pc.hinge = loc + Vector((0, -2.5, 0))              # it hinges down off its near edge first
        pc.haxis = Vector((1, 0, 0))
        pc.tip_to = -math.radians(rnd.uniform(18, 34))
        pc.t_free = t + rnd.uniform(0.18, 0.3)
        pc.kick = Vector((rnd.uniform(-0.4, 0.4), rnd.uniform(0.0, 1.0), -rnd.uniform(0.5, 1.5)))
        pc.spin = Vector((rnd.uniform(-0.6, 0.2), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.3, 0.3)))
        pieces.append(pc)

    # bake
    for pc in pieces:
        ob = pc.ob
        ob.rotation_mode = 'QUATERNION'
        b0 = (pc.t_shudder or pc.t_tip or pc.t_free) - 0.05
        prev = [pc.q0.copy()]

        def loc_f(b, pc=pc):
            return tuple(pc.pose(b)[0])

        def rot_f(b, pc=pc, prev=prev):
            q = pc.pose(b)[1]
            if prev[0].dot(q) < 0:
                q = -q
            prev[0] = q
            return tuple(q)
        A.set_seg(ob, 'location', b0, 189.0, loc_f, init=tuple(pc.loc0))
        A.set_seg(ob, 'rotation_quaternion', b0, 189.0, rot_f, init=tuple(pc.q0))
    # the arms that held them recoil once their panel is gone: shoulder, elbow, wrist spring to the kit's released pose
    for pc in pieces:
        arm = getattr(pc, 'arm', None)
        if not arm or 'released_joint_angles' not in arm:
            continue
        t = pc.t_free
        for i, (joint, ang) in enumerate(zip(arm['joints'], arm['released_joint_angles'])):
            r0 = tuple(joint.rotation_euler)
            A.set_seg(joint, 'rotation_euler', t - 0.02, 189.0,
                      lambda b, r0=r0, ang=ang, t=t + 0.04 * i: (r0[0] + (ang - r0[0]) * E.spring(b - t, 0.5, 0.55), r0[1], r0[2]),
                      init=r0)
    _pod(S, layout)
    print(f'[s22] v15 destruction: {len(pieces)} pieces animated', flush=True)
    return pieces


def _pod(S, layout):
    """GPT-G1: on 182.25 the pod's A support lets go - it drops on B, swings past and comes to hang across the windows"""
    rec = layout['pod'][0]
    body = rec['object']
    anchors = rec['anchors']
    B = anchors['B']
    pivot_l = Vector(B.location)                 # B's socket in the body's own frame
    rest_loc = Vector(body.location)
    rest_q = body.rotation_euler.to_quaternion()
    axis_l = Vector(rec.get('swing_axis_local', (0, 1, 0)))
    target = math.radians(rec.get('swing_reference_degrees', -70.0))
    t0 = 182.25          # on the kick, once DISASTER's letters have cleared the frame and the far wall's centre is open
    body.rotation_mode = 'QUATERNION'

    def ang(b):
        if b <= t0:
            return 0.0
        return target * E.spring(b - t0, 1.15, 0.42)       # a drop that overshoots and swings back, settling on the windows

    def pose(b):
        r = _q(rest_q @ axis_l, ang(b))
        p_world_pivot = rest_loc + rest_q @ pivot_l
        return p_world_pivot + r @ (rest_loc - p_world_pivot), r @ rest_q
    A.set_seg(body, 'location', t0 - 0.05, 189.0, lambda b: tuple(pose(b)[0]), init=tuple(rest_loc))
    A.set_seg(body, 'rotation_quaternion', t0 - 0.05, 189.0, lambda b: tuple(pose(b)[1]), init=tuple(rest_q))
    # the broken support: cable A whips free and swings out
    cab = rec['cables']['A']
    cab.rotation_mode = 'XYZ'
    r0 = tuple(cab.rotation_euler)
    A.set_seg(cab, 'rotation_euler', t0 - 0.05, 189.0,
              lambda b: (r0[0] + 0.55 * math.sin(4.0 * max(0.0, b - t0)) * math.exp(-1.2 * max(0.0, b - t0)), r0[1],
                         r0[2] + 0.35 * E.smooth(E.prog(b, t0, t0 + 0.4))), init=r0)
    A.set_seg(cab, 'scale', t0 - 0.05, 189.0, lambda b: (1, 1, 1 - 0.45 * E.out_cubic(E.prog(b, t0, t0 + 0.3))), init=(1, 1, 1))
    # sparks where it tore
    sock = rest_loc + rest_q @ Vector(anchors['A'].location)
    FX.burst('pod_tear_sparks', 90, tuple(sock), b=t0, life=1.2, speed=9.0, spread=0.9, direction=(0, -0.3, 0.6), gravity=6.0,
             drag=0.6, size=0.05, mat=M.emit('pod_spark', (1.0, 0.62, 0.25), 30.0), seed=180)


def drop_loose(S, FLOOR):
    """what lies on the floor and is not the kit's (gel splats, the blue pads, the hopping cubes, the bots) goes down with
    the floor under it; called once the whole set is built"""
    n = 0
    for ob in S.objs:
        if ob is S.root or ob.parent not in (None, S.root) or ob.get('a1_group') or ob.type == 'LIGHT':   # (top level; parented at the set's exit)
            continue
        loc = ob.location
        if abs(loc.z - FLOOR) > 1.8:
            continue
        t = floor_drop_time(loc)
        if t is None:
            continue
        t += 0.12
        A.add_seg(ob, 'location', t - 0.02, 189.0, lambda b, t=t: (0.0, 0.0, -0.5 * G * max(0.0, b - t) ** 2 - 0.8 * max(0.0, b - t)))
        n += 1
    print(f'[s22] v15: {n} loose things go down with the floor', flush=True)


def lights_out(S):
    """the hard light bridges lose their power as the room goes, one after another (and so stop filling the lens)"""
    for ob in S.objs:
        if ob.name.startswith('dz_bridge'):
            i = int(ob.name[len('dz_bridge')]) if ob.name[len('dz_bridge')].isdigit() else 0
            r = ob.get('_vis_range') or (177.0, 189.0)
            ob['_vis_range'] = (r[0], min(r[1], 183.3 + 0.17 * i))
        elif ob.name.startswith('dz_lz') and ob.name.endswith('_b'):
            # the wall lasers cut out with the power (in the full v15 render one swept straight through the lens at 183.5)
            i = int(ob.name[len('dz_lz')])
            r = ob.get('_vis_range') or (177.0, 189.0)
            ob['_vis_range'] = (r[0], min(r[1], 183.28 + 0.04 * i))
