"""s22 disaster."""



























import math
import os
from . import s22_destroy as DX
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

FLOOR = -8.0
B0 = 177.25
B_BURST = 177.3
EXIT = Vector((0.0, 62.0, 2.0))             # s23's origin in this set's coordinates
# v16 r6: the bounces on blue gel - (beat, x, y) of each touch, the eye height at a touch, how far the gel gives under
# us, the bounce's gravity (m/beat^2); the last touch is the throw at the beam (JUMP)
CONTACT_Z = FLOOR + 1.25
SQUASH = 0.35
BOUNCES = ((182.25, -1.0, 37.8), (183.25, 0.6, 42.4), (184.0, 0.0, 44.3))
G_BOUNCE = 40.0
# the throw for the beam - takeoff (beat, position, velocity m/beat) and its gravity; s23 picks the flight up at
# JUMP_END and draws it into the climb
JUMP = (184.0, Vector((0.0, 44.3, CONTACT_Z)), Vector((0.0, 13.5, 14.0)), 26.0)
JUMP_END = 184.6


def _bounce_path():
    """v16 r6: (beat, position, velocity) keys from the 181.6 key over the three gel touches to the end of the throw:
    ballistic hops (G_BOUNCE) between touches, the first one falling from the 181.6 key as from the top of a hop; at a
    touch the eye sinks SQUASH into the gel and comes back up (three keys)"""
    start_b, start_p = 181.6, Vector((4.0, 32.5, -2.0))
    touches = [(b, Vector((x, y, CONTACT_Z))) for b, x, y in BOUNCES]
    keys = []
    # the fall onto the first pad: from rest at the top of a hop
    b1, p1 = touches[0]
    T = b1 - start_b
    g0 = 2 * (start_p.z - p1.z) / (T * T)
    vxy = (p1 - start_p) / T
    for j in range(1, 4):
        t = T * j / 4 - (0.07 if j == 4 else 0)
        keys.append((start_b + t, Vector((start_p.x + vxy.x * t, start_p.y + vxy.y * t, start_p.z - 0.5 * g0 * t * t)),
                     Vector((vxy.x, vxy.y, -g0 * t))))
    for (ba, pa), (bb, pb) in zip(touches, touches[1:]):
        T = bb - ba
        vz = 0.5 * G_BOUNCE * T
        vxy = (pb - pa) / T
        keys.append((ba, pa - Vector((0, 0, SQUASH)), Vector((vxy.x, vxy.y, 0.0))))          # in the gel
        for t in (0.09, T * 0.5, T - 0.09):
            keys.append((ba + t, Vector((pa.x + vxy.x * t, pa.y + vxy.y * t, pa.z + vz * t - 0.5 * G_BOUNCE * t * t)),
                         Vector((vxy.x, vxy.y, vz - G_BOUNCE * t))))
    b3, p3 = touches[-1]
    keys.append((b3 - 0.0, p3 - Vector((0, 0, SQUASH)), Vector((0.0, JUMP[2].y * 0.5, 0.0))))   # the last push
    for b in (b3 + 0.12, 184.3, JUMP_END):
        p, v = jump_at(b)
        keys.append((b, p, v))
    return keys


def jump_at(b):
    """the camera on its jump (this set's coordinates): position and velocity"""
    b0, p0, v0, g = JUMP
    t = b - b0
    return p0 + v0 * t + Vector((0, 0, -0.5 * g * t * t)), v0 + Vector((0, 0, -g * t))


def build(origin):
    S = stage.Set('S22_disaster', 177.35, 189.0, origin, margin=0.05)
    with S:
        _room(S)
        _cam(S)
        _gel(S)
        _cubes(S)
        _portals(S)
        _words(S)
        _chaos(S)
        _background_bots(S)
        if M.ART and os.environ.get('RUINS_NOWALLS') != '1':
            DX.drop_loose(S, FLOOR)
            DX.lights_out(S)
        _beacon_receivers(S)
        for ob in S.objs:                       # v16 (W5): nothing before the burst
            r = ob.get('_vis_range')
            if r and r[0] < B_BURST:
                ob['_vis_range'] = (B_BURST, max(B_BURST + 0.01, r[1]))
        S.set_exit(tuple(EXIT), (0, 0, 0))
    return S


def _beacon_receivers(S):
    """警灯保留在原有演出道具上，以一层白色环境回光托起旧顶灯照不到的远墙。"""
    import bpy
    rules = bpy.data.collections.new('A1R2_警灯不直射的墙与废墟')
    panels = bpy.data.collections.new('A1R2_白砖受光')
    for ob in S.objs:
        is_panel = ob.get('a1_wall_part') == 'panel'
        if is_panel:
            panels.objects.link(ob)
        if is_panel or ob.get('a1_group') in {'地板', '废墟与照明'}:
            if ob.type in {'MESH', 'CURVE'} or ob.instance_type == 'COLLECTION':
                rules.objects.link(ob)
    for entry in rules.collection_objects:
        entry.light_linking.link_state = 'EXCLUDE'
    for ob in S.objs:
        if ob.type == 'LIGHT' and ob.name.startswith('dz_beacon'):
            ob.light_linking.receiver_collection = rules
    pos = Vector((-12, 63, FLOOR + 24))
    target = Vector((-2, 85, FLOOR + 13))
    fill = geo.light('a1r2_wall_bounce', 'AREA', pos, geo.look_rot(target-pos),
                     energy=16500, color=(.965, .985, 1.0), size=20, size_y=8, spread=96)
    fill.light_linking.receiver_collection = panels
    fill.data.volume_factor = 0
    fill.data.specular_factor = 0
    fill['a1_group'] = '房间白砖回光'
    fill['_vis_range'] = (177.3, 189.0)


def _ceiling(S):
    """暗色吊顶板可单独取走。井筒周围留出原有的约十六米开口。"""
    steel = M.panel_grid('dz_black', tile=2.5, seam=0.05, base=(0.05, 0.05, 0.06),
                         seam_col=(0.005, 0.005, 0.006), rough=0.35, metal=0.5)
    strip = M.emit('dz_strip', (1, 1, 1), 5.0 if M.ART else 10.0)
    panels = []
    common_mesh = None
    # 至少一角伸进原井壁的板全部退让。露出的方形边口由上部钢构围合。
    for row in range(18):
        for col in range(10):
            x, y = -22.5 + 5 * col, -2.5 + 5 * row
            dx, dy = max(abs(x) - 2.5, 0), max(abs(y - 70) - 2.5, 0)
            if dx * dx + dy * dy < 16 ** 2:
                continue
            if (col, row) in {(0, 7), (1, 8), (8, 11), (9, 10)}:
                continue
            name = f'a1_ceiling_{row:02}_{col:02}'
            loc = (x, y, FLOOR + 30)
            if common_mesh is None:
                plate = geo.box(name, (4.97, 4.97, 0.36), loc, mat=steel)
                common_mesh = plate.data
            else:
                plate = geo.obj(name, common_mesh, loc)
            if col % 2 == 1:
                geo.box(name + '_tube', (0.19, 4.82, 0.10), (-2.34, 0, -0.23),
                        mat=strip, parent=plate)
            panels.append(dict(object=plate, initial_location=loc, row=row, col=col,
                               hinge_local=((-2.485, 2.485, 0), (2.485, 2.485, 0))))
    return panels


def _room(S):
    """建立可交给动画部门的静态布局，墙体开关只用于观察背后的空间。"""
    from . import kit_panels as K, kit_ruins as R

    def layout(group, fn, *args):
        start = len(S.objs)
        result = fn(*args)
        for ob in S.objs[start:]:
            ob['a1_group'] = group
            ob['_vis_range'] = (177.3, 189.0)
        return result

    S.a1_layout = {
        'side_walls': layout('侧墙与机械臂', K.build_s22_side_walls, S, FLOOR),
        'far_wall': layout('远墙', K.build_s22_far_wall, S, FLOOR),
        'floor': layout('地板', K.build_s22_floor, S, FLOOR),
        'pod': layout('悬舱与双窗', K.build_s22_pod, S, FLOOR),
        'ruins': layout('废墟与照明', R.build_s22_ruins, S, FLOOR, os.environ.get('RUINS_LIGHT', 'B')),
        'ceiling': layout('可拆吊顶', _ceiling, S),
    }
    if os.environ.get('RUINS_NOWALLS') == '1':
        for ob in S.objs:
            if ob.get('a1_wall_part') == 'panel':
                ob['_always'] = True
                ob.hide_render = True
                ob.hide_viewport = True
        for record in S.a1_layout['side_walls']:
            arm = record['arm']
            for joint, angle in zip(arm['joints'], arm['released_joint_angles']):
                joint.rotation_euler.x = angle

    elif M.ART:
        from . import s22_destroy as DX          # v15 (V2/V3/V8): the destruction, all of it in view
        S.a1_pieces = DX.animate(S, S.a1_layout, FLOOR)     # v16 r5: kept, so the gel can ride what it lands on

    # 保留测试室原有的冷白顶光、迎面补光与室内薄雾。
    geo.light('dz_sun', 'AREA', (0, 35, FLOOR + 28), (0, 0, 0),
              energy=21000 if M.ART else 45000, color=(1, 1, 1), size=40)
    geo.light('dz_fill', 'AREA', (0, 0, FLOOR + 10), geo.look_rot(Vector((0, 1, 0))),
              energy=3500 if M.ART else 9000, color=(0.9, 0.95, 1.0), size=30, shadow=False)
    if M.ART:
        geo.box('dz_haze', (49, 88, 29), (0, 41, FLOOR + 15),
                mat=M.volume('dz_haze', (0.82, 0.9, 1.0), 0.0005, 0.5))


EARLY_KEYS = ((178.0, (0.0, 4.0, 0.5), (0, 20, -1), 20, 0), (178.9, (3.0, 13.0, -2.5), (-2, 29, -5), 18, -16),
              (179.75, (-1.6, 21.5, -4.6), (2.5, 37, -2.5), 19, 11), (180.6, (-0.9, 24.6, -4.4), (2.4, 39.5, -2.4), 19.5, 7),
              (181.6, (4.0, 32.5, -2.0), (-4, 47, 4), 18, -18))


def _cam_keys():
    """(beat, position, target, lens, roll, velocity or None) of the camera in this set (art pass)"""
    keys = [(b, Vector(p), Vector(t), lens, roll, None) for b, p, t, lens, roll in EARLY_KEYS]
    b0, p0, t0, _, r0 = EARLY_KEYS[-1]
    d0 = (Vector(t0) - Vector(p0)).normalized()
    for b, p, v in _bounce_path():
        if b <= b0 + 1e-6:
            continue
        aim = Vector((0.0, 70.0, -5.0 if b < JUMP[0] else -1.0))       # the island ahead; the beam once we are thrown
        w = E.smooth(E.prog(b, b0, 182.3))                               # v16 r6: from 181.6's look, not a cut to it
        d = d0.lerp((aim - p).normalized(), w).normalized()
        roll = r0 * (1 - w) + (5.0 * math.sin(math.pi * (b - 182.25)) * E.smooth(E.prog(b, 182.25, 182.5)) if b < JUMP[0] else 0.0)
        keys.append((b, p, p + d * 14.0, 18.5, roll, v))
    return keys


def _cam_at(b):
    """where the camera is keyed at beat b (straight lines between keys) - for keeping flying things off the lens"""
    ks = _cam_keys()
    for (ba, pa, *_), (bb, pb, *_) in zip(ks, ks[1:]):
        if ba <= b <= bb:
            return pa.lerp(pb, (b - ba) / (bb - ba))
    return ks[0][1] if b < ks[0][0] else ks[-1][1]


def _cam(S):
    k = S.key
    if M.ART:
        # v16 r6: the FPV run of v14/v15 up to 181.6, then bounce, bounce, bounce on blue gel; the last throws us at the beam
        for b, p, t, lens, roll, v in _cam_keys():
            k(b, tuple(p), tuple(t), lens=lens, fstop=11, roll=roll, vel=None if v is None else tuple(v))
        return
    k(178.0, (0.0, 4.0, 0.5), (0, 20, -1), lens=20, fstop=11)
    k(178.9, (3.0, 13.0, -2.5), (-2, 29, -5), lens=18, fstop=11, roll=-16)
    k(179.75, (-1.6, 21.5, -4.6), (2.5, 37, -2.5), lens=19, fstop=11, roll=11)
    k(180.7, (-0.9, 24.4, -4.4), (2.4, 39.5, -2.4), lens=19.5, fstop=11, roll=7)
    k(181.6, (4.0, 31.5, -2.0), (-4, 46, 4), lens=18, fstop=11, roll=-18)
    k(182.6, (-3.0, 41.0, 3.0), (2, 55, 6), lens=18, fstop=11, roll=9)
    k(183.7, (1.0, 49.5, 4.0), (0, 64, 2.5), lens=20, fstop=11, roll=-5)
    k(184.8, (0.0, 56.5, 2.6), (0, 70, 2.0), lens=22, fstop=11)
    k(185.6, (0.0, 60.6, 2.1), (0, 75, 2.6), lens=22, fstop=11)


def _surface(S, land, normal):
    """v16 r5 (W14): what a gel blob lands on - (object, rest matrix, beat it starts to go) for a slab or wall panel the
    destruction moves; None for what stays (the emitter's island, the floor behind us, the panels that hang on). The
    kit's floor and side walls are 5 m grids (kit_panels.build_s22_floor / build_s22_side_walls)."""
    pieces = {pc.ob.name: pc for pc in getattr(S, 'a1_pieces', None) or []}
    if not pieces:
        return None
    if normal.z > 0.5:
        if (Vector((land.x, land.y)) - Vector((0.0, 70.0))).length < 6.0:
            return None                                  # the island
        key = ('floor', int((land.y + 5) // 5), int((land.x + 25) // 5))
    else:
        key = ('side', 1 if land.x > 0 else -1, int((land.y + 5) // 5), int((land.z - FLOOR + 1) // 5))
    if not hasattr(S, 'a1_grid'):
        S.a1_grid = {}
        for rec in S.a1_layout['floor']:
            if rec['kind'] == 'floor_slab':
                S.a1_grid[('floor', rec['row'], rec['col'])] = rec['object']
        for rec in S.a1_layout['side_walls']:
            S.a1_grid[('side', rec['side'], rec['col'], rec['row'])] = rec['object']
    ob = S.a1_grid.get(key)
    pc = pieces.get(ob.name) if ob is not None else None
    if pc is None:
        return None
    t_go = pc.t_tip if pc.t_tip is not None else pc.t_free
    return ob, Matrix.LocRotScale(pc.loc0, pc.q0, ob.scale), t_go


def _gel_dome(name, r, loc, normal, mat, seed):
    """v16 r6: a gel splat as a body of gel - a half-sphere flattened to a ~0.45 r dome on a flat base, its rim a little
    wavy (seed), its axis along the surface normal"""
    ob = geo.sphere(name, r, tuple(loc), mat, 40, 16, rot=tuple(normal.to_track_quat('Z', 'Y').to_euler()))
    w = random.Random(seed)
    ph, ph2 = w.uniform(0, 6.3), w.uniform(0, 6.3)
    for v in ob.data.vertices:
        a = math.atan2(v.co.y, v.co.x)
        k = 1.0 + 0.10 * math.sin(3 * a + ph) + 0.05 * math.sin(5 * a + ph2)
        v.co.x *= k
        v.co.y *= k
        v.co.z = max(v.co.z, 0.0) * 0.19
    return ob


def _gel(S):
    rnd = random.Random(29)
    cols = {'orange': (M.ORANGE, M.ORANGE_HOT), 'blue': (M.BLUE, M.BLUE_HOT), 'white': ((0.9, 0.9, 0.9), (1, 1, 1))}
    mats = {k: M.pbr(f'gel_{k}', base=c[0], rough=0.12, coat=1.0, coat_rough=0.02, emit=c[1], emit_str=0.6 if k != 'white' else 0.1,
                     sheen=0.2) for k, c in cols.items()}
    # v16 r6: the splats' own gel - deeper colour, a clear wet coat, no sheen (the sheen whitened them at grazing angles)
    splat_m = {k: M.pbr(f'gel_splat_{k}', base=c[0], rough=0.08, coat=0.6, coat_rough=0.03, emit=c[1],
                        emit_str=1.1 if k != 'white' else 0.15) for k, c in cols.items()}
    kicks = D.kicks(177.25, 185.5)
    for n in range(170):
        kind = rnd.choice(['orange', 'orange', 'blue', 'blue', 'white'])
        b_land = rnd.uniform(177.6, 185.4)
        dur = rnd.uniform(0.6, 1.2)
        land = Vector((rnd.uniform(-14, 14), rnd.uniform(8, 70), FLOOR + 0.05))
        normal = Vector((0, 0, 1))
        if rnd.random() < 0.3:
            side = rnd.choice((-1, 1))
            land = Vector((side * 24.75, rnd.uniform(5, 80), rnd.uniform(FLOOR + 2, FLOOR + 20)))
            normal = Vector((-side, 0, 0))
        start = land + Vector((rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(14, 22)))
        start.z = min(start.z, FLOOR + 29)
        r = rnd.uniform(0.5, 1.3)
        blob = geo.sphere(f'gel{n}', r, tuple(start), mats[kind], 24, 12)
        on = _surface(S, land, normal) if M.ART else None
        hits = on is None or b_land < on[2] - 0.05        # v16 r5: its slab / panel is still there when it arrives
        v_end = (land - start) / dur                      # (the arc's lift is level at the end)

        def pos(b, s=start, l=land, bl=b_land, d=dur, v_end=v_end):
            if b > bl:                                     # v16 r5: nothing to land on - on down into the pit
                t = b - bl
                return tuple(l + v_end * t + Vector((0, 0, -8.0 * t * t)))
            t = E.prog(b, bl - d, bl)
            return tuple(s.lerp(l, t) + Vector((0, 0, 3.0 * math.sin(math.pi * t))) * (1 - t))
        v = (land - start).normalized()
        b_end = b_land if hits else b_land + 0.8
        A.set_seg(blob, 'location', b_land - dur - 0.05, b_end, pos, init=tuple(start))
        A.set_seg(blob, 'scale', b_land - dur - 0.05, b_end, lambda b, bl=b_land, d=dur: (0.8, 0.8, 1 + 0.9 * E.prog(b, bl - d, bl)))
        rq = v.to_track_quat('Z', 'Y').to_euler()
        blob.rotation_euler = rq
        blob['_vis_range'] = (b_land - dur - 0.05, b_end + 0.02)
        dvs = [normal * rnd.uniform(1.5, 3) + Vector((rnd.uniform(-2, 2), rnd.uniform(-2, 2), 0)) for k in range(3)]   # drawn either way
        if not hits:
            continue
        dec = _gel_dome(f'splat{n}', r * 2.4, land + normal * 0.01, normal, splat_m[kind], 2900 + n)
        A.set_seg(dec, 'scale', b_land, b_land + 0.8, lambda b, bl=b_land: (max(0.01, E.out_back(E.prog(b, bl, bl + 0.35), 2.0)),) * 3,
                  init=(0.01, 0.01, 0.01))
        dec['_vis_range'] = (b_land, 189.0)
        if on is not None:                                 # v16 r5: it rides its slab / panel from here on
            dec.parent = on[0]
            dec.matrix_parent_inverse = on[1].inverted()
        for k, dv in enumerate(dvs):
            dd = geo.sphere(f'drop{n}_{k}', r * 0.25, tuple(land), mats[kind], 10, 6)
            A.set_seg(dd, 'location', b_land, b_land + 0.6, lambda b, l=land, dv=dv, bl=b_land: tuple(l + dv * (b - bl) + Vector((0, 0, -6 * (b - bl) ** 2))))
            dd['_vis_range'] = (b_land, b_land + 0.55)
    if M.ART:
        _bounce_pads(splat_m['blue'], mats['blue'])


def _bounce_pads(gel, drop_m):
    """v16 r6: the three pads of blue gel we bounce on - there from the start of the set, each gives under us on its
    beat (squash to 40 %, spread, spring back) and throws up a splash"""
    for i, (b, x, y) in enumerate(BOUNCES):
        pad = _gel_dome(f'bounce_pad{i}', 1.7, Vector((x, y, FLOOR + 0.01)), Vector((0, 0, 1)), gel, 3100 + i)

        def sq(t, b=b):
            u = t - b
            if u < -0.12:
                return (1.0, 1.0, 1.0)
            if u < 0:
                c = E.smooth(E.prog(u, -0.12, 0.0))
                return (1 + 0.18 * c, 1 + 0.18 * c, 1 - 0.6 * c)
            e = math.exp(-u / 0.18) * math.cos(2 * math.pi * 2.2 * u)
            return (1 + 0.18 * e, 1 + 0.18 * e, 1 - 0.6 * e)
        A.set_seg(pad, 'scale', b - 0.2, b + 1.2, sq, init=(1, 1, 1))
        pad['_vis_range'] = (B_BURST, 189.0)
        FX.burst(f'bounce_splash{i}', 70, (x, y, FLOOR + 0.3), b=b, life=0.9, speed=7.0, spread=0.9, direction=(0, 0.3, 1),
                 gravity=14.0, drag=0.4, size=0.12, mat=drop_m, seed=3200 + i, spin=2.0)


def _cubes(S):
    rnd = random.Random(31)
    blue = M.pbr('gel_blue', base=M.BLUE, rough=0.12, coat=1.0)
    for n in range(10):
        x, y = rnd.uniform(-15, 15), rnd.uniform(15, 75)
        pad = geo.cyl(f'bpad{n}', 2.2, 0.06, 32, (x, y, FLOOR + 0.04), mat=blue)
        cube = P.storage_cube(f'bc{n}', 1.1, companion=(n % 4 == 0), loc=(x, y, FLOOR + 0.6))
        ph = rnd.uniform(0, 1)
        hop = rnd.uniform(4, 9)
        period = rnd.choice((1.0, 2.0))

        def loc(b, x=x, y=y, ph=ph, hop=hop, period=period):
            t = ((b - 177.0) / period + ph) % 1.0
            return (x, y, FLOOR + 0.6 + hop * 4 * t * (1 - t))

        def rot(b, ph=ph, period=period):
            return (0.6 * math.sin(b * 2 + ph * 6), (b - 177) * 2.0 / period, 0.3 * (b - 177))
        A.set_seg(cube, 'location', 177.0, 189.0, loc)
        A.set_seg(cube, 'rotation_euler', 177.0, 189.0, rot)


def _portals(S):
    rnd = random.Random(12)
    kicks = [k for k in D.kicks(178, 185) if abs(k % 1.0) < 0.01][:10]
    for i, b in enumerate(kicks):
        col = 'blue' if i % 2 == 0 else 'orange'
        side = rnd.choice((-1, 1))
        y = rnd.uniform(10, 75)
        z = rnd.uniform(FLOOR + 3, FLOOR + 18)
        pr = P.portal(f'dzp{i}', col, 1.6, 2.6, loc=(side * 24.7, y, z), rot=geo.axes_rot((0, -side, 0), (0, 0, 1)))
        P.animate_portal_open(pr, None, b)
        for o in [pr['root']] + list(pr['root'].children_recursive):
            o['_vis_range'] = (b - 0.1, 189.0)


def _words(S):
    if not D.lyrics_enabled():
        return
    words, beats = D.words(29)
    wht = T.text_mat('dz_w', (0.05, 0.05, 0.06), emit_str=0.0, coat=1.0, rough=0.2)
    st = T.Style('InterDisplay-Black.ttf', 1.0, extrude=0.35, bevel=0.03, mat=wht)
    w, b = words[-1], beats[-1]
    ln = CM.word_at_camera(S, 'L29_dis', w.upper(), b, T.Style('InterDisplay-Black.ttf', 1.0, extrude=0.6, bevel=0.05,
                           mat=T.text_mat('dz_dis', M.ORANGE, emit_str=2.0, emit_color=M.ORANGE, coat=1.0, rough=0.15)),
                           16.0, 0.75, sx=0.0, sy=0.02, lead=0.5, kind='slam', vis=(b - 0.15, 189.0))
    rnd = random.Random(4)
    for i, Lt in enumerate(T.all_letters(ln)):
        tb = b + 1.0 + i * 0.09
        v = Vector((rnd.uniform(-5, 5), rnd.uniform(-2.5, 2.5), rnd.uniform(11, 16)))
        spin = Vector((rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(-5, 5)))
        x0, y0 = Lt.x, Lt.pivot.location.y
        g = 16.0
        if M.ART:                               # v16 r6: a letter flying through the lens fills the frame with orange
            v = _letter_clear(Lt.pivot, tb, x0, y0, v, g, i)
        A.set_seg(Lt.pivot, 'location', tb, 189.0, lambda x, tb=tb, v=v, x0=x0, y0=y0, g=g: (x0 + v.x * (x - tb), y0 + v.z * (x - tb) - g * (x - tb) ** 2, v.y * (x - tb)))
        A.set_seg(Lt.pivot, 'rotation_euler', tb, 189.0, lambda x, tb=tb, spin=spin: tuple(spin * (x - tb) * E.smooth(E.prog(x, tb, tb + 0.3))))
        if Lt.glyph is not None:
            def sq(x, tb=tb):
                if x < tb:
                    c = E.smooth(E.prog(x, tb - 0.22, tb))
                    return (1 + 0.3 * c, 1 - 0.35 * c, 1)
                st_ = E.spring(x - tb, 0.45, 0.35)
                return (1.3 - 0.45 * st_, 0.65 + 0.6 * st_ - 0.25 * max(0.0, st_ - 1.0), 1)
            A.set_seg(Lt.glyph, 'scale', tb - 0.3, tb + 1.5, sq, init=(1, 1, 1))


def _letter_clear(pivot, tb, x0, y0, v, g, i, clear=2.0):
    """v16 r6: DISASTER's letters fly off on fixed paths; the bounces cross them low over the floor, and at 182.25 one went
    through the lens (a frame of solid orange). Push a letter whose path comes within `clear` m of the camera sideways
    (its x speed), the smallest push that clears it; nothing is drawn from rnd."""
    m = Matrix.Identity(4)
    o = pivot.parent
    while o is not None:                        # the line's static frame (inside the set: set coordinates)
        m = o.matrix_basis @ m
        o = o.parent

    def gap(vv):
        best, x = 1e9, tb
        while x < min(tb + 2.5, 186.0):
            t = x - tb
            q = m @ Vector((x0 + vv.x * t, y0 + vv.z * t - g * t * t, vv.y * t))
            best = min(best, (q - _cam_at(x)).length)
            x += 1 / 36
        return best
    if gap(v) >= clear:
        return v
    for dx in (3.0, -3.0, 6.0, -6.0, 9.0, -9.0):
        vv = v + Vector((dx, 0, 0))
        if gap(vv) >= clear:
            print(f'[s22] v16 r6: DISASTER letter {i} pushed {dx:+.0f} m/beat sideways off the camera (gap {gap(vv):.1f} m)', flush=True)
            return vv
    return v


def _chaos(S):
    """沿用 v14 的混乱特效和墙面涂鸦。"""
    rnd = random.Random(101)
    blk = M.black_metal()
    kicks = D.kicks(177.25, 185.5)
    FX.burst('dz_shards', 360, (0, 2.0, 0), b=B0, life=2.6, speed=32.0, spread=1.0, direction=(0, 0.8, 0.1), gravity=9.0, drag=0.9, size=0.22,
             kind='shard', mat=M.pbr('dz_shard', (0.9, 0.9, 0.88), rough=0.3, emit=(1, 1, 1), emit_str=0.4), seed=1, spin=9.0)
    gel = {'o': M.pbr('gel_orange', M.ORANGE, rough=0.12), 'b': M.pbr('gel_blue', M.BLUE, rough=0.12)}
    for i, (x, y, c) in enumerate(((-9, 14, 'o'), (8, 24, 'b'), (-12, 36, 'b'), (11, 47, 'o'), (-6, 58, 'o'), (7, 70, 'b'))):
        geo.cyl(f'gpipe{i}', 1.3, 5.0, 24, (x, y, FLOOR + 27.5), mat=blk)
        if c == 'b':
            from .. import p2
            p2.copy('paint_dropper', f'gpipe{i}_outlet', loc=(x, y, FLOOR + 25.0),
                    rot=(math.pi, 0, 0), scale=0.8)
        else:
            geo.torus(f'gpipe{i}_r', 1.35, 0.12, (x, y, FLOOR + 25.0),
                      mat=M.emit('gpipe_ring_o', M.ORANGE_HOT, 14.0), seg=32, rseg=8)
        FX.burst(f'gpour{i}', 90, (x, y, FLOOR + 24.6), b=177.4 + 0.1 * i, life=1.1, speed=2.0, spread=0.35, direction=(0, 0, -1), gravity=40.0,
                 drag=0.05, size=0.55, mat=gel[c], loop=True, b_end=188.6, seed=10 + i, spin=1.0)
    for i, (y, z, w) in enumerate(((18.0, FLOOR + 9.0, 50), (34.0, FLOOR + 17.0, 50), (52.0, FLOOR + 12.0, 50), (66.0, FLOOR + 20.0, 50))):
        bm_ = FX.pulse_mat(f'dz_bridge{i}', M.BLUE_HOT, 0.65, 3.0, beats=[k for j, k in enumerate(kicks) if j % 2 == i % 2], decay=0.35, b0=177.0,
                           b1=189.0)
        geo.box(f'dz_bridge{i}', (w, 2.6, 0.05), (0, y, z), mat=bm_)
        for s in (-1, 1):
            geo.box(f'dz_bridge{i}_e{s}', (w, 0.055, 0.055), (0, y + s * 1.3, z), mat=M.emit('dz_bridge_edge', M.BLUE_HOT, 4.0))
    for n in range(6):
        p0 = Vector((rnd.uniform(-14, 14), rnd.uniform(14, 70), FLOOR + rnd.uniform(1, 4)))
        v = Vector((rnd.uniform(-3, 3), rnd.uniform(-2, 6), rnd.uniform(9, 15)))
        b0 = 177.4 + n * 1.25
        tu = P.turret(f'dz_tu{n}', tuple(p0), (0, 0, rnd.uniform(0, 6)), laser_len=18.0)
        spin = Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-2, 2)))
        A.set_seg(tu['root'], 'location', b0, b0 + 3.2, lambda b, p0=p0, v=v, b0=b0: tuple(p0 + v * (b - b0) + Vector((0, 0, -4.2 * (b - b0) ** 2))),
                  init=tuple(p0))
        A.set_seg(tu['root'], 'rotation_euler', b0, b0 + 3.2, lambda b, spin=spin, b0=b0: tuple(spin * (b - b0)))
        A.set_seg(tu['laser_root'], 'scale', b0, b0 + 3.2, lambda b: (1, 14.0, 1), init=(1, 0.001, 1))
        for ob in [tu['root']] + list(tu['root'].children_recursive):
            ob['_vis_range'] = (b0 - 0.1, b0 + 3.2)
    lm = M.emit('dz_laser', (1.0, 0.05, 0.02), 30.0)
    for i, (side, y, z) in enumerate(((-1, 28, FLOOR + 6), (1, 44, FLOOR + 14), (-1, 60, FLOOR + 10), (1, 74, FLOOR + 5))):
        piv = geo.empty(f'dz_lz{i}', (side * 24.6, y, z))
        geo.box(f'dz_lz{i}_b', (52, 0.04, 0.04), (-side * 26, 0, 0), mat=lm, parent=piv)
        geo.sphere(f'dz_lz{i}_h', 0.3, (0, 0, 0), blk, 16, 8, parent=piv)
        A.set_seg(piv, 'rotation_euler', 177.0, 189.0, lambda b, i=i: (0, 0.35 * math.sin(b * 1.7 + i), 0.5 * math.sin(b * 1.1 + 2 * i)))
    for i, (x, y) in enumerate(((-20, 30), (20, 56))):
        hub = geo.empty(f'dz_beacon{i}', (x, y, FLOOR + 29.2))
        geo.cyl(f'dz_beacon{i}_b', 0.5, 0.6, 16, (0, 0, 0), mat=M.emit('dz_beacon_m', M.ORANGE, 30.0), parent=hub)
        for k in range(2):
            geo.light(f'dz_beacon{i}_l{k}', 'SPOT', (0, 0, -0.4), (math.radians(60), 0, math.pi * k), energy=60000, color=M.ORANGE, spot=45,
                      blend=0.5, radius=0.3, parent=hub)
        A.set_seg(hub, 'rotation_euler', 177.0, 189.0, lambda b, i=i: (0, 0, (1 if i else -1) * math.pi * 2 * (b - 177)))
    dark = lambda c, k=0.5: tuple(x * k for x in c)
    marks = (('w_run', -1, 16, FLOOR + 9, 4.0, DD.RED, 178.0), ('scribble', 1, 26, FLOOR + 7, 3.2, DD.BLUE, 179.0), ('arrow', -1, 34, FLOOR + 12, 2.6, DD.RED, 180.9),
             ('w_help', 1, 44, FLOOR + 11, 3.6, DD.RED, 181.6), ('scribble', -1, 52, FLOOR + 8, 3.6, DD.ORANGE, 182.4), ('w_run', 1, 60, FLOOR + 14, 4.4, DD.BLUE, 183.2),
             ('eye', -1, 68, FLOOR + 15, 3.6, DD.RED, 183.9), ('w_why', 1, 74, FLOOR + 9, 3.4, DD.ORANGE, 184.4))
    for motif, side, y, z, h, col, b in marks:
        rot = geo.axes_rot((0, -side, 0.08 * side), (0, 0.08, 1))
        DD.place(motif, (side * 24.5, y, z), rot, h, b=b - 0.6, dur=0.6, color=dark(col), glow=0.0, density=3.0, lift=0.02)


def _background_bots(S):
    """沿用 v14 的背景机器人、灯位和动作。"""
    from .. import p2
    for model, name, at, act in [
        ('ballbot_full', 'dz_atlas', (-4.0, 34.0, FLOOR), '@layer_taunt_laugh'),
        ('eggbot_full', 'dz_pbody', (-2.0, 34.0, FLOOR), '@layer_taunt_somersault'),
    ]:
        root, arm, meshes = p2.copy(model, name, at, (0, 0, math.pi), scale=1.35)
        P.nla_clips(arm, model, [(178.9, act, 4)], base='@noGun_standing_idle', src_fps=30.0)
        for ob in [root] + list(root.children_recursive):
            ob['_vis_range'] = (177.35, 185.8)
        geo.light(name + '_key', 'AREA', (at[0], at[1] - 2, FLOOR + 4),
                  geo.look_rot(Vector((0, 2, -3))), energy=350, color=(0.84, 0.92, 1.0), size=3)
