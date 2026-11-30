"""S18-S19 (beats 152.0 .. 164.6): verse 3 opens.

S18 (L24): the HA glyphs from the laughing corridor come back as rain:
hundreds fall out of the dark and splash on a black mirror floor (squash + expanding ripple rings).
The camera tilts down with the rain and settles low over the wet floor. 'funny' bounces in yellow,
'sad' drips down in blue.
S19 (L25): a wall of Aperture panels shows Chell's pictogram; a flip
cascade turns every panel over to Atlas and P-Body - a fast lateral whip along the wall that comes to rest on them (v6).
Local: origin = S17 exit, +Y = away from GLaDOS, floor z=-2.
"""
import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX

FLOOR = -2.0
WALL_Y = 26.0
# v10 (G6, the user: "the flip and the robots jumping out, and the camera with them, a little earlier - cut the shots
# before that mean little, give the time to the ones that mean something"): the wall turns a beat earlier (on the third
# word of the line instead of the last); the glide over the mirror is a beat shorter, the robots get that beat
B_FLIP = 160.9
DOOR_COLS = (5, 6)       # v7: the robots come out of the wall here
B_DOORS = 160.92         # ... once these two have turned
B_FIVE = 163.0           # the high-five
DOOR_X = -8.0 + (DOOR_COLS[0] + DOOR_COLS[1]) / 2 * 2.08     # v8: centre of the two-panel doorway


def build(origin):
    S = stage.Set('S18_rain', 151.6, 164.6, origin, margin=0.2)
    with S:
        _space(S)
        _cam(S)
        _rain(S)
        _wall(S)
        _weather(S)
        _bots(S)
        # v8 (G2/G6): S20's dark is right behind the wall - the camera goes on through the doorway the robots came from
        # (v7 whipped 90 degrees to the right into a black void)
        S.set_exit((DOOR_X, WALL_Y + 5.0, 0.0), (0, 0, 0))
    return S


def _space(S):
    mirror = M.pbr('mirror_floor', base=(0.005, 0.006, 0.01), rough=0.03, metal=0.0, coat=1.0, coat_rough=0.0)
    # v8: floor, haze and light stop at the wall - S20 now lies right behind it and both are visible while we go through
    geo.box('rain_floor', (80, WALL_Y + 20.2, 0.2), (0, (WALL_Y - 20.0) / 2 + 0.1, FLOOR - 0.1), mat=mirror)
    key = geo.light('rain_key', 'AREA', (0, 12, 14), (0, 0, 0), energy=6000, color=(0.55, 0.7, 1.0), size=20, shadow=False)
    rim = geo.light('rain_rim', 'SPOT', (0, 30, 6), geo.look_rot(Vector((0, -1, -0.4))), energy=9000, color=(0.6, 0.75, 1.0),
                    spot=80, blend=0.8, radius=1.0)
    for lt, e in ((key, 6000), (rim, 9000)):
        A.set_seg(lt.data, 'energy', 151.3, 152.6, lambda b, e=e: e * E.smooth(E.prog(b, 151.4, 152.4)), init=0.0)
        A.set_seg(lt.data, 'energy', 163.9, 164.8, lambda b, e=e: e * (1 - E.smooth(E.prog(b, 164.0, 164.6))))
    geo.box('rain_haze', (40, WALL_Y + 4.8, 20), (0, (WALL_Y - 5.0) / 2 - 0.1, 8), mat=M.volume('haze_blue', (0.7, 0.8, 1.0), 0.01, 0.4))


def _cam(S):
    k = S.key
    k(153.2, (0, 1.5, 1.0), (0, 9, 2.0), lens=26, fstop=4)
    # v5: sink to the mirror floor and keep creeping (slow pass, no stop); rise to the wall, truck along it with the
    # flip cascade, and start turning into the void early so the quarter turn takes two beats
    k(154.4, (0.2, 4.8, -1.2), (0, 14, -1.5), lens=30, fstop=3.2)
    # v9 (G8, the user: "this scene holds still far too long, and it is neither important nor cool - stage it with more
    # texture, and lead it into the robots' high-five"): v8 crept 1.1 m in 3.4 beats here. Now a low glide over the
    # mirror floor through the falling HA rain, drifting left and rising as it goes, gathering speed toward the wall
    # (2.6 -> 4 m/beat) so the whip along it starts out of a move, not out of a hold
    # v10 (G6): the same glide a beat shorter (157.0..160.0 -> 156.5..159.0)
    k(155.6, (-0.9, 8.0, -1.05), (-2.5, WALL_Y, -0.7), lens=29, fstop=3.5)
    k(156.6, (-2.8, 11.3, -0.75), (-4.8, WALL_Y, -0.3), lens=29, fstop=4.0)
    k(157.6, (-5.2, 14.6, -0.3), (-6.8, WALL_Y, 0.1), lens=29.5, fstop=4.5)
    k(158.4, (-7.2, 16.9, 0.05), (-7.6, WALL_Y, 0.35), lens=30, fstop=5.0)
    k(159.0, (-8.0, WALL_Y - 7.6, 0.3), (-7.6, WALL_Y, 0.4), lens=30, fstop=5.6)
    # v6 (the user: v5 only flashed the robots past; v4's pause on the turned wall, with the music, was right): the whip
    # along the wall brakes as the flip wave catches up, rests on the robots for about a beat (a slow drift and push-in,
    # never a dead stop), then turns away into the void and hands over to S20
    # v10 (G6): the whip a beat earlier; it settles as they land and then follows them in, slowly, for two beats
    k(160.1, (1.2, WALL_Y - 7.1, 0.24), (1.8, WALL_Y, 0.3), lens=28, fstop=5.6)
    k(160.8, (2.0, WALL_Y - 7.05, 0.2), (2.5, WALL_Y, 0.2), lens=27.5, fstop=5.6)
    k(161.6, (2.55, WALL_Y - 7.0, 0.0), (2.85, WALL_Y, -0.2), lens=27, fstop=5.6)
    k(162.3, (2.95, WALL_Y - 6.75, -0.18), (3.2, WALL_Y, -0.5), lens=26.5, fstop=5.6)
    # v8 (G6, the user: the camera "stops too forcibly" and the wave was lost): a slow push through the slap and the
    # wave, gathering speed as they step apart; between them, through the doorway, into S20's dark
    k(163.0, (3.2, WALL_Y - 6.2, -0.3), (DOOR_X, WALL_Y, -0.6), lens=26, fstop=5.6)
    k(163.6, (3.36, WALL_Y - 5.45, -0.45), (DOOR_X, WALL_Y, -0.72), lens=26, fstop=5.6)
    k(164.1, (DOOR_X, WALL_Y - 2.6, -0.85), (DOOR_X, WALL_Y + 6, -0.9), lens=24, fstop=5.6)
    k(164.5, (DOOR_X, WALL_Y + 1.0, -0.9), (DOOR_X, WALL_Y + 12, -0.6), lens=24, fstop=8)
    C.shake(152.0, 158.8, amp_pos=0.006, amp_rot=0.0015, freq=0.4, seed=61)


def _rain(S):
    rnd = random.Random(7)
    ha_m = T.text_mat('ha_rain', (0.75, 0.85, 1.0), emit_str=1.5, emit_color=(0.6, 0.8, 1.0), coat=0.6, rough=0.2)
    st = T.Style('InterDisplay-Black.ttf', 0.8, extrude=0.08, bevel=0.008, mat=ha_m)
    ring_m = M.emit('ripple', (0.6, 0.8, 1.0), 3.0, alpha=0.6)
    n = 0
    t0 = 152.0
    # the first drops fall right where the camera turns away from GLaDOS (tears in the whip)
    # the first drops are placed inside the camera's view cone during the whip away from GLaDOS
    for k_ in range(44):
        tv = rnd.uniform(151.92, 152.6)
        cp, ct, cu, lens = CM.cam_local(S, tv)
        f = (ct - cp)
        f.z = 0
        f.normalize()
        rgt = f.cross(Vector((0, 0, 1))).normalized()
        dist = rnd.uniform(2.0, 4.5)
        half = math.atan(18.0 / lens) * 0.85
        off = math.tan(rnd.uniform(-half, half)) * dist
        pxy = cp + f * dist + rgt * off
        x, y = pxy.x, pxy.y
        zc = rnd.uniform(-0.5, 0.6)            # height when the camera looks at it
        fall = 0.6
        g = (3.2 - FLOOR) / fall ** 2         # constant fall acceleration from z=3.2
        # time into the fall when z == zc: 3.2 - g t^2 = zc
        t_at = math.sqrt(max(0.0, (3.2 - zc) / g))
        land = tv - t_at + fall
        size = rnd.uniform(0.35, 0.65)
        st.size = 0.8 * size
        d = Vector((cp.x - x, cp.y - y, 0)).normalized()
        yaw = math.atan2(d.x, -d.y) + rnd.uniform(-0.3, 0.3)
        ln = T.make_line(f'rain_e{k_}', ['HA'], st, loc=(x, y, 3.2), rot=(math.radians(90), 0, yaw))
        root = ln['root']

        def loc(b, x=x, y=y, land=land, fall=fall):
            t = min(1.0, max(0.0, (b - (land - fall)) / fall))
            return (x, y, FLOOR + 0.02 + (3.2 - FLOOR) * (1 - t * t))
        A.set_seg(root, 'location', land - fall - 0.05, land + 0.05, loc, init=loc(land - fall - 0.05))
        A.set_seg(root, 'scale', land - 0.05, land + 0.9, lambda b, land=land: (
            1 + 0.4 * E.smooth(E.prog(b, land, land + 0.3)), 1 - 0.9 * E.smooth(E.prog(b, land, land + 0.3)),
            1 + 0.4 * E.smooth(E.prog(b, land, land + 0.3))))
        for o in [root] + list(root.children_recursive):
            o['_vis_range'] = (max(151.6, land - fall - 0.05), land + 0.9)
    def too_close(x, y, land, fall, size):
        # v8 (G3): a glyph that passes (or lies) right in front of the lens fills one frame with white (154.9, 156.9,
        # 157.6 in v7) - keep every glyph at least about its own size away from the camera while it is visible
        for i in range(15):
            b = land - fall + (fall + 0.9) * i / 14
            t = min(1.0, max(0.0, (b - (land - fall)) / fall))
            p = Vector((x, y, FLOOR + 0.02 + (12 - FLOOR) * (1 - t * t)))
            if (p - CM.cam_local(S, b)[0]).length < 1.4 + 0.9 * size:
                return True
        return False
    while n < 150:
        land = rnd.uniform(151.9, 160.0)
        # early drops fall close to the camera path, later ones further out
        near = max(0.0, (land - 151.9) / 8.1)
        x = rnd.uniform(-4 - 5 * near, 4 + 5 * near)
        y = rnd.uniform(3 + 4 * near, 9 + 13 * near)
        fall = 1.4
        size = rnd.uniform(0.7, 1.6)
        if too_close(x, y, land, fall, size):
            continue
        st.size = 0.8 * size
        ln = T.make_line(f'rain{n}', ['HA'], st, loc=(x, y, 12), rot=(math.radians(90), 0, rnd.uniform(-0.5, 0.5)))
        root = ln['root']
        spin = rnd.uniform(-1.5, 1.5)

        def loc(b, x=x, y=y, land=land, fall=fall):
            t = (b - (land - fall)) / fall
            if t < 1:
                t = max(0.0, t)
                return (x, y, FLOOR + 0.02 + (12 - FLOOR) * (1 - t * t))
            return (x, y, FLOOR + 0.02)
        rz = root.rotation_euler.z
        A.set_seg(root, 'location', land - fall - 0.05, land + 0.05, loc, init=loc(land - fall - 0.05))
        A.set_seg(root, 'rotation_euler', land - fall - 0.05, land + 0.9,
                  lambda b, land=land, spin=spin, rz=rz: (math.radians(90) - (0 if b < land else math.radians(80) * E.out_cubic(E.prog(b, land, land + 0.25))),
                                                          0, rz + spin * min(0.0, b - land)))
        # splash: flatten and fade
        A.set_seg(root, 'scale', land - 0.05, land + 0.9, lambda b, land=land: (
            1 + 0.4 * E.smooth(E.prog(b, land, land + 0.3)), 1 - 0.9 * E.smooth(E.prog(b, land, land + 0.3)),
            1 + 0.4 * E.smooth(E.prog(b, land, land + 0.3))))
        for gl in T.glyphs_of(ln):
            A.set_seg(gl, '["alpha"]', land, land + 0.9, lambda b, land=land: 1 - E.smooth(E.prog(b, land + 0.2, land + 0.8)))
        for o in [root] + list(root.children_recursive):
            o['_vis_range'] = (land - fall - 0.05, land + 0.9)
        # ripple ring
        rg = geo.torus(f'ripple{n}', 0.3, 0.01, (x, y, FLOOR + 0.01), mat=ring_m, seg=48, rseg=4)
        A.set_seg(rg, 'scale', land, land + 1.2, lambda b, land=land, size=size: ((0.2 + 6 * E.out_cubic(E.prog(b, land, land + 1.2))) * size,) * 2 + (1,))
        rg['_vis_range'] = (land, land + 1.2)
        n += 1


def _robot_picto(name, kind, h, mat_body, mat_eye, loc, rot, parent=None):
    """Atlas (round, one big blue eye) / P-Body (tall, orange ring eye) in signage style"""
    root = geo.empty(name, loc, rot, parent)
    shapes = []
    if kind == 'atlas':
        body = P._circle_pts(0, 0.55 * h, 0.2 * h, 40)
        eye = P._circle_pts(0, 0.58 * h, 0.09 * h, 32)
        legs = [P._quad_between((sx * 0.08 * h, 0.37 * h), (sx * 0.1 * h, 0.0), 0.06 * h) for sx in (-1, 1)]
        arms = [P._quad_between((sx * 0.19 * h, 0.5 * h), (sx * 0.28 * h, 0.3 * h), 0.05 * h) for sx in (-1, 1)]
        shapes = [body] + legs + arms
    else:
        body = P._rrect(-0.13 * h, 0.35 * h, 0.13 * h, 0.95 * h, 0.1 * h)
        eye = P._circle_pts(0, 0.8 * h, 0.075 * h, 32)
        legs = [P._quad_between((sx * 0.07 * h, 0.37 * h), (sx * 0.09 * h, 0.0), 0.06 * h) for sx in (-1, 1)]
        arms = [P._quad_between((sx * 0.14 * h, 0.72 * h), (sx * 0.22 * h, 0.45 * h), 0.05 * h) for sx in (-1, 1)]
        shapes = [body] + legs + arms
    for i, pts in enumerate(shapes):
        geo.poly_extrude(f'{name}_p{i}', pts, 0.02, (0, 0, 0), (0, 0, 0), mat_body, root)
    geo.poly_extrude(f'{name}_eye', eye, 0.03, (0, 0, 0.012), (0, 0, 0), mat_eye, root)
    return root


def _wall(S):
    """3 x 9 panels on hinges; front: Chell pictogram (orange); back: Atlas / P-Body"""
    global WALL_KICKS
    # the drums are out from 152 to 158.25: until they come back the wall answers the sung words (line 23), then the kicks
    WALL_KICKS = [w for w in D.words(24)[1] if 154.8 <= w < 158.0] + D.kicks(158.0, 158.9)
    panel_m = M.panel_grid('flip_panel', tile=2.0, seam=0.05, base=(0.82, 0.82, 0.8), rough=0.45, vary=0.05)
    blk = M.pbr('picto_black', base=(0.02, 0.02, 0.022), rough=0.4)
    org = M.emit('picto_orange2', M.ORANGE, 4.0)
    blue_eye = M.emit('atlas_eye', M.BLUE_HOT, 12.0)
    org_eye = M.emit('pbody_eye', M.ORANGE_HOT, 12.0)
    words, beats = D.words(25)
    size = 2.0

    # round 2 (H7, the user: "after 'funny' this place just appears - it needs an animation that leads into it"): the wall
    # builds itself as we tilt down to it - every panel waits edge-on, 3 m back in the dark, then swings round and docks
    # with a small wind-up and an overshoot; the wave runs bottom row first, left to right, so the upper rows are still
    # arriving when the wall comes into frame
    def arrive(b, i, j):
        t = b - (153.2 + i * 0.07 + j * 0.3)
        return E.antic_spring(t, 0.42, 0.58, 0.07, 0.14) if t > 0 else 0.0
    # and it is part of something: the unlit wall goes on to both sides and above (the lit panels are its middle)
    dark = M.panel_grid('flip_wall_dark', tile=2.08, seam=0.05, base=(0.05, 0.052, 0.06), seam_col=(0.004, 0.004, 0.006), rough=0.4, metal=0.4, vary=0.3)
    x_l, x_r, z_t = -8.0 - size / 2 - 0.06, -8.0 + 8 * (size + 0.08) + size / 2 + 0.06, FLOOR + 1.1 + 2 * (size + 0.08) + size / 2 + 0.06
    geo.box('flip_wall_l', (40, 0.3, 30), (x_l - 20, WALL_Y + 0.1, FLOOR + 15), mat=dark)
    geo.box('flip_wall_r', (40, 0.3, 30), (x_r + 20, WALL_Y + 0.1, FLOOR + 15), mat=dark)
    geo.box('flip_wall_t', (x_r - x_l, 0.3, 30 - (z_t - FLOOR)), ((x_l + x_r) / 2, WALL_Y + 0.1, (z_t + FLOOR + 30) / 2), mat=dark)
    for i in range(9):
        for j in range(3):
            x = -8.0 + i * (size + 0.08)
            z = FLOOR + 1.1 + j * (size + 0.08)
            hinge = geo.empty(f'fp{i}{j}', (x, WALL_Y, z))
            door = j == 0 and i in DOOR_COLS                    # v7: these two open for Atlas and P-Body

            def hloc(b, x=x, z=z, i=i, j=j, door=door):
                y = WALL_Y - 0.32 * sum(E.pulse(b, w0 + i * 0.09 + j * 0.03, 0.08, 0.3) for w0 in (159.0, 159.75))   # v10: a beat earlier
                if M.ART:
                    # v15 (V4, the user: "现在运镜有些地方太平缓了缺少节奏感"): while the camera glides along it the wall plays
                    # the drums - every kick sends a wave of panels popping out toward us, from the near end along the row
                    y -= 0.22 * sum(E.pulse(b, k + i * 0.045 + j * 0.02, 0.05, 0.32) for k in WALL_KICKS)
                else:
                    # v9 (G8): while the camera glides in, slower diagonal swells run across the wall on the phrases
                    y -= 0.16 * sum(E.pulse(b, w0 + i * 0.11 + j * 0.06, 0.25, 0.7) for w0 in (155.0, 156.2, 157.4))
                y += 3.2 * (1 - arrive(b, i, j))               # round 2 (H7): it stands back in the dark until its turn
                if door:
                    y += 0.45 * E.smooth(E.prog(b, B_DOORS, B_DOORS + 0.15))
                    z = z + 2.25 * E.inout_cubic(E.prog(b, B_DOORS + 0.12, B_DOORS + 0.45))
                return (x, y, z)
            A.set_seg(hinge, 'location', 152.3, 164.6, hloc, init=(x, WALL_Y + 3.2, z))
            A.set_seg(hinge, 'rotation_euler', 152.3, 156.0, lambda b, i=i, j=j: (0, 0, -math.pi / 2 * (1 - arrive(b, i, j))), init=(0, 0, -math.pi / 2))
            geo.box(f'fp{i}{j}_box', (size, 0.14, size), (0, 0, 0), mat=panel_m, parent=hinge, bev=0.03)
            # front (facing -Y): Chell
            P.pictogram(f'fp{i}{j}_chell', 'chell', size * 0.75, org, loc=(0, -0.08, -size * 0.375),
                        rot=(math.radians(90), 0, 0), parent=hinge, depth=0.01)
            # back (facing +Y, will face -Y after the flip): alternating Atlas / P-Body
            kind = 'atlas' if (i + j) % 2 == 0 else 'pbody'
            _robot_picto(f'fp{i}{j}_bot', kind, size * 0.8, blk, blue_eye if kind == 'atlas' else org_eye,
                         (0, 0.08, -size * 0.4), geo.axes_rot((-1, 0, 0), (0, 0, 1)), hinge)
            bf = B_FLIP + i * 0.07 + j * 0.03 - 0.3
            A.set_seg(hinge, 'rotation_euler', 158.5, 164.6, lambda b, bf=bf: (0, 0, math.pi * E.antic_spring(b - bf, 0.4, 0.55, 0.08, 0.15) if b > bf else 0.0))


def _weather(S):
    """real rain between the glyphs, splashes on the mirror, the robots' eyes that blink once the wall has turned"""
    streak = M.emit('rain_streak', (0.6, 0.78, 1.0), 2.2)
    FX.burst('rain_streaks', 520, (0, 12, 13.0), b=151.7, life=0.55, speed=0.0, spread=0.0, direction=(0, 0, -1), gravity=160.0, drag=0.01,
             size=0.035, kind='shard', mat=streak, loop=True, b_end=160.2, seed=4, box=(26, 26, 2.0), spin=0.0)
    FX.burst('rain_splash', 380, (0, 11, FLOOR + 0.03), b=151.9, life=0.5, speed=1.4, spread=1.0, direction=(0, 0, 1.2), gravity=14.0, drag=0.5,
             size=0.018, mat=M.emit('rain_drop', (0.7, 0.85, 1.0), 4.0), loop=True, b_end=160.2, seed=9, box=(20, 18, 0.02))
    FX.dust('rain_mist', (24, 26, 9), 500, (0, 13, 2.5), radius=0.008, drift=(0.02, 0.0, -0.05), swirl=0.3, seed=3,
            mat=FX.dust_mat('rain_mistm', (0.7, 0.85, 1.0), 0.3))
    for nm in ('atlas_eye', 'pbody_eye'):
        m = M._CACHE.get(nm)
        if m is not None:
            ph = 0.0 if nm == 'atlas_eye' else 0.37
            FX.key_emit(m, 158.5, 164.6, lambda b, ph=ph: 12.0 * (0.08 if ((b + ph) % 1.5) < 0.09 else 1.0) + 14.0 * E.pulse(b, 162.0, 0.03, 0.6))


# ----------------------------------------------------------------------------- v7 (G8) / v8 (G6): Atlas and P-Body
def _bot(name, kind, eye_col):
    """kind 'atlas': short, a round shell with one eye; 'pbody': tall, an egg with an eye ring.
    v8 (the user: "the high-five animation is too crude"): jointed legs (hip -> knee -> foot) so they really walk, and
    hands with a palm and three fingers so the slap reads. Returns dict: root, body, eye (material), arms[side] =
    (shoulder, elbow, hand), legs[side] = (hip, knee)."""
    white = M.pbr('bot_white', base=(0.86, 0.86, 0.84), rough=0.3, coat=0.7)
    blk = M.pbr('bot_black', base=(0.02, 0.02, 0.022), rough=0.35, metal=0.5)
    eye = M.emit(f'{name}_eye', eye_col, 14.0)
    root = geo.empty(name)
    tall = kind == 'pbody'
    hip = 1.0 if tall else 0.62
    body = geo.empty(name + '_body', (0, 0, hip), parent=root)
    if tall:
        geo.sphere(name + '_shell', 0.3, (0, 0, 0.45), white, 32, 16, parent=body, scale=(0.95, 0.85, 1.7))
        geo.torus(name + '_eyering', 0.13, 0.03, (0, -0.255, 0.7), (math.radians(90), 0, 0), eye, parent=body, seg=40, rseg=8)
        geo.sphere(name + '_eye', 0.07, (0, -0.24, 0.7), eye, 16, 8, parent=body, scale=(1, 0.5, 1))
        geo.torus(name + '_band', 0.27, 0.025, (0, 0, 0.18), (0, 0, 0), blk, parent=body, seg=40, rseg=6)
        geo.box(name + '_visor', (0.05, 0.02, 0.32), (0, -0.25, 1.0), mat=blk, parent=body, bev=0.01)
    else:
        geo.sphere(name + '_shell', 0.42, (0, 0, 0.4), white, 32, 16, parent=body, scale=(1, 0.95, 0.92))
        geo.torus(name + '_band', 0.42, 0.03, (0, 0, 0.4), (0, 0, 0), blk, parent=body, seg=48, rseg=6)
        geo.cyl(name + '_socket', 0.17, 0.08, 32, (0, -0.37, 0.48), (math.radians(90), 0, 0), blk, parent=body)
        geo.torus(name + '_eyering', 0.15, 0.018, (0, -0.415, 0.48), (math.radians(90), 0, 0), eye, parent=body, seg=40, rseg=6)
        geo.sphere(name + '_eye', 0.1, (0, -0.41, 0.48), eye, 16, 8, parent=body, scale=(1, 0.5, 1))
        for sx in (-1, 1):
            geo.cyl(f'{name}_ear{sx}', 0.12, 0.08, 24, (sx * 0.42, 0, 0.45), (0, math.radians(90), 0), blk, parent=body)
    legs = {}
    for sx in (-1, 1):                                          # legs: hip -> thigh -> knee -> shin -> foot
        hp = geo.empty(f'{name}_hip{sx}', (sx * 0.15, 0, hip), parent=root)
        geo.sphere(f'{name}_hipj{sx}', 0.06, (0, 0, 0), blk, 12, 8, parent=hp)
        geo.cyl(f'{name}_th{sx}', 0.04, hip * 0.5, 12, (0, 0, -hip * 0.25), (0, 0, 0), blk, parent=hp)
        kn = geo.empty(f'{name}_kn{sx}', (0, 0, -hip * 0.5), parent=hp)
        geo.sphere(f'{name}_knj{sx}', 0.05, (0, 0, 0), white, 12, 8, parent=kn)
        shin = hip * 0.5 - 0.05
        geo.cyl(f'{name}_shin{sx}', 0.035, shin, 12, (0, 0, -shin / 2), (0, 0, 0), blk, parent=kn)
        geo.box(f'{name}_foot{sx}', (0.15, 0.28, 0.06), (0, -0.05, -shin), mat=blk, parent=kn, bev=0.02)
        legs[sx] = (hp, kn)
    arms = {}
    sh_z = 0.75 if tall else 0.5
    sh_x = 0.3 if tall else 0.43
    for sx in (-1, 1):                                          # arms: shoulder -> upper arm -> elbow -> forearm -> hand
        sh = geo.empty(f'{name}_sh{sx}', (sx * sh_x, 0, sh_z), parent=body)
        geo.cyl(f'{name}_ua{sx}', 0.048, 0.42, 12, (0, 0, -0.21), (0, 0, 0), white, parent=sh)
        geo.sphere(f'{name}_shj{sx}', 0.07, (0, 0, 0), blk, 12, 8, parent=sh)
        el = geo.empty(f'{name}_el{sx}', (0, 0, -0.42), parent=sh)
        geo.cyl(f'{name}_fa{sx}', 0.042, 0.38, 12, (0, 0, -0.19), (0, 0, 0), white, parent=el)
        geo.sphere(f'{name}_elj{sx}', 0.06, (0, 0, 0), blk, 12, 8, parent=el)
        hd = geo.empty(f'{name}_hd{sx}', (0, 0, -0.4), parent=el)
        geo.box(f'{name}_palm{sx}', (0.17, 0.05, 0.13), (0, 0, -0.04), mat=blk, parent=hd, bev=0.015)
        for f_ in range(3):
            geo.box(f'{name}_fng{sx}{f_}', (0.04, 0.035, 0.12), ((f_ - 1) * 0.055, 0, -0.16), mat=blk, parent=hd, bev=0.01)
        arms[sx] = (sh, el, hd)
    return {'root': root, 'body': body, 'eye': eye, 'arms': arms, 'legs': legs, 'hip': hip}


def _gait(phase, amp, sx, side=False):
    """(hip euler, knee euler) of one leg in a walk cycle: phase counts steps (one step = half a cycle), amp 0..1"""
    ph = 2 * math.pi * (phase / 2 + (0.0 if sx < 0 else 0.5))
    lift = max(0.0, math.sin(ph))
    if side:
        return (0, sx * 0.22 * amp * math.cos(ph), 0), (0.75 * amp * lift, 0, 0)
    return (-0.42 * amp * math.cos(ph), 0, 0), (0.95 * amp * lift, 0, 0)


ARM = 0.88        # shoulder to the face of the palm, arm straight


def _bot_yaw_hit(other):
    a = E.spring(0.42, 0.45, 0.7)
    return other * math.radians(80) * a


def _slap_reach(xs, W):
    """shoulder angles (x, y euler) with which the two straight arms put the palms together at B_FIVE: the meeting point
    is the top of the circle where two spheres of radius ARM round the shoulders intersect"""
    from mathutils import Matrix as Mx
    sh = {}
    for kind, i, other in (('atlas', DOOR_COLS[0], 1), ('pbody', DOOR_COLS[1], -1)):
        out = Vector((xs[i] + other * 0.55, W - 1.6, FLOOR))
        hip, sh_z, sh_x = (1.0, 0.75, 0.3) if kind == 'pbody' else (0.62, 0.5, 0.43)
        R = Mx.Rotation(_bot_yaw_hit(other), 3, 'Z')
        sh[kind] = (out + R @ Vector((other * sh_x, 0, hip + sh_z)), R)
    pa, pb = sh['atlas'][0], sh['pbody'][0]
    v = pb - pa
    mid = (pa + pb) / 2
    r = math.sqrt(max(0.0, ARM ** 2 - (v.length / 2) ** 2))
    up = Vector((0, 0, 1)) - v.normalized() * Vector((0, 0, 1)).dot(v.normalized())
    T = mid + up.normalized() * r
    out = {}
    for kind in ('atlas', 'pbody'):
        p, R = sh[kind]
        d = R.inverted() @ (T - p).normalized()
        out[kind] = (-math.pi - math.asin(max(-1.0, min(1.0, d.y))), math.atan2(d.x, d.z))
    return out


def _nla(arm, lib, segs, ov=3):
    """v9: play game actions one after another on the musical timeline. segs = [(action, a0, a1, b0, b1)]: action frames
    a0..a1 stretched over beats b0..b1. Strips alternate between two tracks; each upper strip blends in and out over `ov`
    frames across its neighbours, so the cuts between gestures are short cross-fades, never a pop."""
    from ..tb import fr
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    lo, hi = ad.nla_tracks.new(), ad.nla_tracks.new()
    n = len(segs)
    for k, (an, a0, a1, b0, b1) in enumerate(segs):
        act = lib['actions'][an]
        f0, f1 = fr(b0), fr(b1)
        sc = (f1 - f0) / float(a1 - a0)
        tr = hi if k % 2 else lo
        st = tr.strips.new(f'{arm.name}_{k}', int(round(f0)), act)
        st.action_frame_start = a0
        end_a = min(a1 + ov / sc, act.frame_range[1]) if k < n - 1 else a1
        st.action_frame_end = max(a0 + 1, end_a)
        st.scale = sc
        st.blend_in = ov if (k % 2 and k > 0) else 0
        st.blend_out = ov if (k % 2 and k < n - 1) else 0
        st.extrapolation = 'HOLD' if k == 0 else 'HOLD_FORWARD'


# the pair as the game stages its high five (records/codex_v10/assets: models/ballbot_animations.mdl keyvalue
# eggbot_relative_to_ballbot_highFive, refitted so the left hands meet on frame 7 of layer_taunt_highFive_success):
# P-Body stands 1.034 m in front of Atlas, turned 180 degrees, 4 cm to his right and 5 cm lower (the fit wants 8.6)
PAIR_D, PAIR_SIDE, PAIR_DROP = 1.034, 0.041, 0.05
CONTACT = Vector((-0.601, -0.375, 1.28))      # the touch in Atlas's frame when he faces -X (his local hand point, turned)
B_SUCCESS = B_FIVE - 7 / 18.0                 # success at its own speed: frame 7 lands on B_FIVE


def _bots_game(S):
    """v10 (G6, the user: "the robots should use their proper animations - they are too simple now"): Portal 2's Atlas
    and P-Body with the game's full gesture set (assets/portal2/*_full.blend). They leap out of the turned panels (the
    game's standing jump), turn to face each other, P-Body lifts her hand and Atlas winds up (high-five initiate), the
    game's paired high-five success plays at its own speed with the palms meeting on B_FIVE, then they turn to us and
    wave (small wave / pretzel wave) and step apart as the camera goes through. Atlas comes out of the panel with his
    picture (col 6, right), P-Body out of hers (col 5, left): Atlas faces left for the touch, so the hands meet on our side
    of them, not behind their bodies."""
    from .. import p2
    W = WALL_Y - 0.4
    xs = {i: -8.0 + i * (2.0 + 0.08) for i in DOOR_COLS}
    mid_x = (xs[DOOR_COLS[0]] + xs[DOOR_COLS[1]]) / 2
    atlas_at = Vector((mid_x + PAIR_D / 2, W - 1.5, FLOOR))
    pbody_at = atlas_at + Vector((-PAIR_D, PAIR_SIDE, 0))
    plan = {
        'atlas': ('ballbot', DOOR_COLS[1], atlas_at, -math.pi / 2, 1,
                  [('@noGun_standing_jump', 0, 25, 161.15, 161.8),
                   ('@noGun_standing_idle', 0, 6, 161.8, 161.98),
                   ('@layer_taunt_highFive_initiate', 14, 44, 161.98, B_SUCCESS),
                   ('@layer_taunt_highFive_success', 0, 18, B_SUCCESS, B_SUCCESS + 1.0),
                   ('@layer_taunt_noGun_small_wave', 20, 80, B_SUCCESS + 1.04, 164.8)]),
        'pbody': ('eggbot', DOOR_COLS[0], pbody_at, math.pi / 2, -1,
                  [('@Nogun_Standing_Jump', 0, 25, 161.2, 161.85),
                   ('@noGun_standing_idle', 0, 6, 161.85, 162.02),
                   ('@layer_taunt_highFive_initiate', 10, 40, 162.02, B_SUCCESS),
                   ('@layer_taunt_highFive_success', 0, 18, B_SUCCESS, B_SUCCESS + 1.0),
                   ('@layer_taunt_pretzelwave', 8, 64, B_SUCCESS + 1.04, 164.8)]),
    }
    for kind, (model, col, out, face, side, segs) in plan.items():
        full = model + '_full' if p2.available(model + '_full') else model
        start = Vector((xs[col], W + 1.6, FLOOR))
        aside = out + Vector((side * 0.72, 0.1, 0))
        b_j0, b_j1 = segs[0][3], segs[0][4]
        b_s0, b_s1 = B_FIVE + 0.62, B_FIVE + 1.05
        drop = PAIR_DROP if kind == 'pbody' else 0.0

        def pos(b, start=start, out=out, aside=aside, b_j0=b_j0, b_j1=b_j1, b_s0=b_s0, b_s1=b_s1, drop=drop):
            t = E.prog(b, b_j0, b_j1)
            p = start.lerp(out, E.inout_cubic(t))
            p = p.lerp(aside, E.inout_cubic(E.prog(b, b_s0, b_s1)))
            jump = 0.6 * math.sin(math.pi * t)                       # out through the panel in one spring
            sink = drop * E.smooth(E.prog(b, B_SUCCESS - 0.3, B_SUCCESS)) * (1 - E.smooth(E.prog(b, B_FIVE + 0.3, B_FIVE + 0.6)))
            return p + Vector((0, 0, jump - sink))
        root = geo.empty(f'bot_{kind}', tuple(start))
        A.set_seg(root, 'location', 160.9, 164.8, lambda b, pos=pos: tuple(pos(b)), init=tuple(start))

        def yaw(b, out=out, face=face):
            # out facing us, round to face each other for the slap, back to us (following the camera) for the wave
            to = E.spring(b - 161.85, 0.5, 0.75) if b > 161.85 else 0.0
            back = E.smooth(E.prog(b, B_FIVE + 0.62, B_FIVE + 0.95))
            c = CM.cam_local(S, b - 0.08)[0] - out
            return (0, 0, face * to * (1 - back) + math.atan2(c.x, -c.y) * back)
        A.set_seg(root, 'rotation_euler', 160.9, 164.8, yaw, init=(0, 0, 0))
        _, arm, meshes = p2.copy(full, f'bot_{kind}_m', parent=root)
        _nla(arm, p2._load(full), segs)
        for o in [root] + list(root.children_recursive):
            if not o.get('_always'):
                o['_vis_range'] = (B_DOORS + 0.2, 164.8)
    _touch(atlas_at + CONTACT)


def _touch(at=None):
    """the touch: a spray of blue and orange sparks between the palms, and a flash"""
    if at is None:
        W = WALL_Y - 0.4
        xs = {i: -8.0 + i * (2.0 + 0.08) for i in DOOR_COLS}
        at = Vector(((xs[DOOR_COLS[0]] + xs[DOOR_COLS[1]]) / 2, W - 1.5, FLOOR + 1.45))
    # Keep the palms readable on contact. The little paired glints peel
    # outwards after the impact, away from the middle of the silhouettes.
    for side, col, seed in ((-1, M.BLUE_HOT, 61), (1, M.ORANGE_HOT, 62)):
        FX.burst(f'five_spk{side}', 11, tuple(at), b=B_FIVE + 0.055, life=0.48, speed=2.5, spread=0.4,
                 direction=(side, 0.15, 0.35), gravity=4.8, drag=0.8, size=0.013,
                 mat=M.emit(f'five_spark{side}', col, 2.8), seed=seed)
    lt = geo.light('five_flash', 'POINT', tuple(at), energy=0, color=(1.0, 0.85, 0.75), radius=0.26)
    A.set_seg(lt.data, 'energy', B_FIVE - 0.1, 164.0, lambda b: 52 * E.pulse(b, B_FIVE, 0.06, 0.20), init=0.0)
    lt['_vis_range'] = (B_FIVE - 0.1, 164.0)


def _bots(S):
    """v8 (G6): out of the two opened panels in a quick trot; they see each other, wind up and slap hands on B_FIVE
    (contact held, both knocked back a little, a hop), turn to us and wave, then step apart as the camera pushes between
    them and on through the doorway they came from - the way into S20's dark."""
    from .. import p2
    if p2.available('ballbot') and p2.available('eggbot'):
        return _bots_game(S)
    W = WALL_Y - 0.4
    xs = {i: -8.0 + i * (2.0 + 0.08) for i in DOOR_COLS}
    reach = _slap_reach(xs, W)
    for kind, i, col, other in (('atlas', DOOR_COLS[0], M.BLUE_HOT, 1), ('pbody', DOOR_COLS[1], M.ORANGE_HOT, -1)):
        R = _bot(f'bot_{kind}', kind, col)
        a_hit, c_hit = reach[kind]
        root, body, arms, legs = R['root'], R['body'], R['arms'], R['legs']
        x = xs[i]
        out = Vector((x + other * 0.55, W - 1.6, FLOOR))              # where it stops, a little toward the other
        start = Vector((x, W + 1.6, FLOOR))                           # well inside the wall until the panel has gone
        aside = out + Vector((-other * 0.68, 0.15, 0))                # after the wave: out of the camera's way
        b_walk = B_DOORS + 0.28 + (0.0 if kind == 'atlas' else 0.08)
        b_w1 = b_walk + 0.7
        b_s0, b_s1 = B_FIVE + 0.6, B_FIVE + 1.05                      # the side step

        def pos(b, start=start, out=out, aside=aside, b_walk=b_walk, b_w1=b_w1, b_s0=b_s0, b_s1=b_s1):
            p = start.lerp(out, E.inout_cubic(E.prog(b, b_walk, b_w1)))
            p = p.lerp(aside, E.inout_cubic(E.prog(b, b_s0, b_s1)))
            hop = 0.13 * math.sin(math.pi * E.prog(b, B_FIVE + 0.12, B_FIVE + 0.42))
            bob = (0.035 * abs(math.sin(math.pi * 4 * E.prog(b, b_walk, b_w1)))
                   + 0.03 * abs(math.sin(math.pi * 2 * E.prog(b, b_s0, b_s1))))
            return p + Vector((0, 0, hop + bob))
        A.set_seg(root, 'location', 161.5, 164.8, lambda b, pos=pos: tuple(pos(b)), init=tuple(start))

        def yaw(b, other=other, out=out):
            # toward each other for the slap, back to us, then the head follows the camera going past
            a = E.spring(b - (B_FIVE - 0.42), 0.45, 0.7) if b > B_FIVE - 0.42 else 0.0
            back = E.spring(b - (B_FIVE + 0.3), 0.5, 0.72) if b > B_FIVE + 0.3 else 0.0
            yv = other * math.radians(80) * (a - back)
            c = CM.cam_local(S, b - 0.08)[0] - out
            yv += math.atan2(c.x, -c.y) * E.smooth(E.prog(b, B_FIVE + 0.85, B_FIVE + 1.15))
            return (0, 0, yv)
        A.set_seg(root, 'rotation_euler', 161.5, 164.8, yaw, init=(0, 0, 0))

        def lean(b, other=other, pos=pos):
            # pitch: forward as it sets off, back as it stops; roll: wind up away from the other, lunge in, knocked back
            acc = (pos(b + 0.05) - 2 * pos(b) + pos(b - 0.05)) / 0.0025
            pitch = max(-0.18, min(0.18, 0.004 * acc.y))
            wind = math.sin(math.pi * E.prog(b, B_FIVE - 0.38, B_FIVE - 0.1))
            lunge = E.smooth(E.prog(b, B_FIVE - 0.12, B_FIVE)) * (1 - E.smooth(E.prog(b, B_FIVE + 0.02, B_FIVE + 0.12)))
            knock = E.pulse(b, B_FIVE + 0.05, 0.05, 0.35)
            return (pitch + 0.05 * knock, other * (-0.14 * wind + 0.12 * lunge - 0.16 * knock), 0)
        A.set_seg(body, 'rotation_euler', 161.5, 164.8, lean, init=(0, 0, 0))
        # squash on landing from the hop
        A.set_seg(body, 'scale', B_FIVE, B_FIVE + 1.0, lambda b: (1 + 0.06 * E.pulse(b, B_FIVE + 0.42, 0.03, 0.2),) * 2
                  + (1 - 0.1 * E.pulse(b, B_FIVE + 0.42, 0.03, 0.2),), init=(1, 1, 1))
        # legs: a quick trot out (4 steps), a little shuffle aside (2 steps), a crouch for the wind-up and the landing
        for sx, (hp, kn) in legs.items():
            def leg(b, part, sx=sx, b_walk=b_walk, b_w1=b_w1, b_s0=b_s0, b_s1=b_s1):
                aw = math.sin(math.pi * E.prog(b, b_walk, b_w1)) ** 0.5
                asd = math.sin(math.pi * E.prog(b, b_s0, b_s1)) ** 0.5
                w = _gait(4 * E.prog(b, b_walk, b_w1), aw, sx)[part]
                s = _gait(2 * E.prog(b, b_s0, b_s1), asd, sx, side=True)[part]
                v = [a + c for a, c in zip(w, s)]
                if part == 1:
                    v[0] += 0.35 * E.pulse(b, B_FIVE + 0.42, 0.04, 0.25) + 0.25 * math.sin(math.pi * E.prog(b, B_FIVE - 0.38, B_FIVE - 0.1))
                else:
                    v[0] -= 0.12 * E.pulse(b, B_FIVE + 0.42, 0.04, 0.25) + 0.1 * math.sin(math.pi * E.prog(b, B_FIVE - 0.38, B_FIVE - 0.1))
                return tuple(v)
            A.set_seg(hp, 'rotation_euler', 161.5, 164.8, lambda b, leg=leg: leg(b, 0), init=(0, 0, 0))
            A.set_seg(kn, 'rotation_euler', 161.5, 164.8, lambda b, leg=leg: leg(b, 1), init=(0, 0, 0))
        # the slap arm (the one nearer the other robot): cock back, swing, contact held, recoil, then the wave
        sh, el, hd = arms[other]

        def sh_rot(b, other=other):
            cock = math.sin(math.pi * E.prog(b, B_FIVE - 0.42, B_FIVE - 0.1))          # wind up: arm back
            up = E.smooth(E.prog(b, B_FIVE - 0.4, B_FIVE - 0.06))
            hold = 1 - E.smooth(E.prog(b, B_FIVE + 0.12, B_FIVE + 0.4))
            rec = E.pulse(b, B_FIVE + 0.05, 0.04, 0.3)
            wave_up = E.smooth(E.prog(b, B_FIVE + 0.45, B_FIVE + 0.65)) * (1 - E.smooth(E.prog(b, B_FIVE + 1.3, B_FIVE + 1.7)))
            wv = 0.38 * math.sin(2 * math.pi * 1.5 * (b - B_FIVE - 0.45)) * wave_up
            return (a_hit * up * hold + 0.5 * cock * (1 - up) - 2.75 * wave_up, c_hit * up * hold + other * 0.18 * rec + wv, 0)
        A.set_seg(sh, 'rotation_euler', 161.5, 164.8, sh_rot, init=(0, 0, 0))
        # the elbow is bent through the wind-up and snaps straight into the slap (the palms meet with straight arms)
        A.set_seg(el, 'rotation_euler', 161.5, 164.8, lambda b: (
            -0.6 * E.smooth(E.prog(b, B_FIVE - 0.42, B_FIVE - 0.22)) * (1 - E.smooth(E.prog(b, B_FIVE - 0.2, B_FIVE - 0.02)))
            - 0.35 * E.smooth(E.prog(b, B_FIVE + 0.45, B_FIVE + 0.65)) * (1 - E.smooth(E.prog(b, B_FIVE + 1.3, B_FIVE + 1.7)))
            + 0.25 * E.pulse(b, B_FIVE + 0.05, 0.04, 0.3), 0, 0), init=(0, 0, 0))
        # the palm turns to face the other for the slap, then back to us for the wave
        A.set_seg(hd, 'rotation_euler', 161.5, 164.8, lambda b, other=other: (
            0, 0, other * 1.4 * E.smooth(E.prog(b, B_FIVE - 0.3, B_FIVE - 0.08)) * (1 - E.smooth(E.prog(b, B_FIVE + 0.2, B_FIVE + 0.5)))),
                  init=(0, 0, 0))
        # the free arm swings with the trot and lifts for balance in the hop
        sh2 = arms[-other][0]
        A.set_seg(sh2, 'rotation_euler', 161.5, 164.8, lambda b, b_walk=b_walk, b_w1=b_w1, other=other: (
            0.35 * math.sin(2 * math.pi * 2 * E.prog(b, b_walk, b_w1)) * math.sin(math.pi * E.prog(b, b_walk, b_w1))
            - 0.6 * math.sin(math.pi * E.prog(b, B_FIVE + 0.1, B_FIVE + 0.5)),
            -other * 0.35 * math.sin(math.pi * E.prog(b, B_FIVE + 0.1, B_FIVE + 0.5)), 0), init=(0, 0, 0))
        # eye: a squint on the slap, bright after
        FX.key_emit(R['eye'], 161.5, 164.8, lambda b: 14.0 * (1 - 0.7 * E.pulse(b, B_FIVE, 0.03, 0.25)) + 16.0 * E.pulse(b, B_FIVE + 0.15, 0.08, 0.6))
        for o in [root] + list(root.children_recursive):
            o['_vis_range'] = (B_DOORS + 0.3, 164.8)
    # the touch: a spray of blue and orange sparks between them, and a flash
    mid = Vector(((xs[DOOR_COLS[0]] + xs[DOOR_COLS[1]]) / 2, W - 1.6, FLOOR + 1.75))
    _touch(mid)
