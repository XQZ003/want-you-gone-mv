"""s07 turrets."""








import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

FLOOR = -4.0
B_DEAD = 61.0
B_BUT = 62.25


def build(origin):
    S = stage.Set('S07_turrets', 55.8, 64.4, origin)
    with S:
        _hall(S)
        _cam(S)
        _turrets(S)
        _line(S)
        _eyes(S)
        S.set_exit((0, 34.0, 0.0))
    return S


def _hall(S):
    wall = M.panel_grid('hall_panel', tile=2.2, seam=0.05, base=(0.04, 0.042, 0.048), seam_col=(0.004, 0.004, 0.005),
                        rough=0.35, metal=0.5, vary=0.35)
    floor = M.panel_grid('hall_floor', tile=2.2, seam=0.05, base=(0.05, 0.05, 0.055), seam_col=(0.005, 0.005, 0.006),
                         rough=0.2, metal=0.3, vary=0.3)
    geo.box('hall_floor', (34, 36, 0.3), (0, 17.5, FLOOR - 0.15), mat=floor)
    geo.box('hall_ceil', (34, 36, 0.3), (0, 17.5, 10.15), mat=wall)
    geo.box('hall_l', (0.3, 36, 14.3), (-17, 17.5, 3), mat=wall)
    geo.box('hall_r', (0.3, 36, 14.3), (17, 17.5, 3), mat=wall)
    # back wall with a door gap (4 x 6) at the center for the exit
    geo.box('hall_back_l', (15, 0.3, 14.3), (-9.5, 35.5, 3), mat=wall)
    geo.box('hall_back_r', (15, 0.3, 14.3), (9.5, 35.5, 3), mat=wall)
    geo.box('hall_back_t', (4, 0.3, 7.3), (0, 35.5, 6.5), mat=wall)
    geo.box('door_glow', (4, 0.05, 0.08), (0, 35.3, 2.95), mat=M.emit('door_edge', (0.6, 0.85, 1.0), 6.0))
    # thin floor light lanes between the ranks
    lane = M.emit('hall_lane', (0.7, 0.8, 1.0), 1.2)
    for x in (-10.5, -4.5, 1.5, 7.5):
        geo.box(f'lane{x}', (0.05, 30, 0.02), (x + 1.5, 19, FLOOR + 0.01), mat=lane)
    # cold top light + red rims; haze for the laser beams
    geo.light('hall_top', 'AREA', (0, 16, 9.5), (0, 0, 0), energy=1500, color=(0.75, 0.82, 1.0), size=18, shadow=True)
    geo.light('hall_rim', 'SPOT', (0, 34, 4), geo.look_rot(Vector((0, -1, -0.35))), energy=5000, color=(1.0, 0.3, 0.2),
              spot=70, blend=0.7, radius=0.5)
    geo.box('hall_haze', (34, 36, 14), (0, 17.5, 3), mat=M.volume('haze_red', (1.0, 0.9, 0.9), 0.012, 0.4))


def _cam(S):
    k = S.key
    # v5: crane down between the ranks and keep creeping forward at turret height (a slow pass, no stops, no shake);
    # the turrets do the acting. Then lift out over them.
    k(57.0, (0.0, 3.8, -0.6), (0, 14, -2.6), lens=26, fstop=4.0)
    k(59.0, (0.2, 8.1, -2.84), (0, 18.5, -2.8), lens=24, fstop=2.8)
    # v8 (G1): a slow push through the volley instead of standing still (loud music, the camera was the slowest here)
    k(B_DEAD, (0.06, 9.05, -2.9), (0, 20, -2.9), lens=24, fstop=2.8)
    k(B_BUT + 0.15, (0.0, 10.7, -2.78), (0, 21.5, -2.6), lens=24, fstop=3.5)
    k(63.2, (0.0, 14.5, -0.8), (0, 30, 0.5), lens=24, fstop=5.6)
    k(64.0, (0.0, 22.5, 0.2), (0, 36, 0.2), lens=24, fstop=8)
    # v8 (G1): a softer arrival in the hold and a slow start out of it (the user: the camera 'stops too forcibly')
    C.accent(59.0, 0.7)
    C.accent(B_DEAD, 0.55)


def _cam_local(S, b):
    ks = sorted(C.KEYS, key=lambda x: x.b)
    return S.M.inverted() @ C.evaluate(b, ks)['pos']


TU_R, TU_H = 0.36, 1.4          # v10 (G3): a turret's body as a vertical capsule, for the laser occlusion test


def _ray_hit(p, q, others):
    """distance from p toward q at which the beam first enters another turret's body (None: clear)"""
    d = q - p
    L = d.length
    if L < 1e-6:
        return None
    u = d / L
    best = None
    for c in others:
        # closest approach in plan between the ray and the turret's axis
        dx, dy = c.x - p.x, c.y - p.y
        h2 = u.x * u.x + u.y * u.y
        if h2 < 1e-9:
            continue
        t = (dx * u.x + dy * u.y) / h2 * 1.0
        if t <= 0.2 or t >= L:
            continue
        px, py = p.x + u.x * t, p.y + u.y * t
        m2 = (px - c.x) ** 2 + (py - c.y) ** 2
        if m2 >= TU_R * TU_R:
            continue
        t_in = t - math.sqrt(max(0.0, TU_R * TU_R - m2)) / math.sqrt(h2)
        z = p.z + u.z * t_in
        if FLOOR <= z <= FLOOR + TU_H and t_in > 0.2 and (best is None or t_in < best):
            best = t_in
    return best


def _turrets(S):
    rnd = random.Random(5)
    words, beats = D.words(10)
    wake0 = beats[0]
    # v10 (G3, the user: "the middle turret's laser and the one behind it overlap - it passes through the turret in
    # front; stagger them"). Every turret aimed at the lens, and the lens travels at turret height between the ranks,
    # so back-rank beams ran straight through front-rank bodies. Positions first (same random sequence as before),
    # then each turret picks an aim point round the lens that keeps its beam clear of the others; whatever still meets
    # a body stops on its shell, as a beam would.
    spots = []
    for row, y in enumerate((12.0, 15.5, 19.0, 22.5, 26.0, 29.5)):
        for col in range(6):
            x = (col - 2.5) * 3.2 + (1.6 if row % 2 else 0) + rnd.uniform(-0.3, 0.3)
            if abs(x) < 1.2 and row < 2:
                x += 2.0
            yaw0 = rnd.uniform(-0.1, 0.1)
            wake = wake0 + round((row * 0.5 + abs(col - 2.5) * 0.12 + rnd.uniform(0, 0.25)) * 4) / 4
            spots.append((x, y, yaw0, wake))
    eyes = [Vector((x, y, FLOOR + 0.95)) for x, y, _, _ in spots]
    cands = [(ox, oz) for oz in (0.0, 0.35, -0.3, 0.7) for ox in (0.0, -0.45, 0.45, -0.9, 0.9)]
    offs = []
    for i, (x, y, yaw0, wake) in enumerate(spots):
        others = [e for j, e in enumerate(eyes) if j != i]
        best, best_cost = (0.0, 0.0), None
        for ox, oz in cands:
            cost = 0.0
            b = wake + 0.2
            while b < B_BUT:
                c = _cam_local(S, b - 0.3 if b <= B_DEAD - 0.4 else b) + Vector((ox, 0, oz))
                if _ray_hit(eyes[i], c, others) is not None:
                    cost += 1.0
                b += 0.25
            cost += 0.05 * (abs(ox) + abs(oz))
            if best_cost is None or cost < best_cost:
                best, best_cost = (ox, oz), cost
        offs.append((Vector((best[0], 0, best[1])), others))
    n = 0
    for (x, y, yaw0, wake), (off, others) in zip(spots, offs):
        tu = P.turret(f'tu{n}', (x, y, FLOOR), (0, 0, yaw0))
        base_yaw = tu['root'].rotation_euler.z
        p_world = Vector((x, y, FLOOR + 0.95))

        def tgt(b, off=off):
            # the lagged lens, locked on from just before 'dead'; plus this turret's clear-line offset
            return (_cam_local(S, b - 0.3) if b <= B_DEAD - 0.4 else _cam_local(S, b)) + off

        def aim(b, p=p_world, wake=wake, tgt=tgt):
            # yaw/pitch toward the camera (lagged), relative to the body
            c = tgt(b)
            d = c - p
            yaw = math.atan2(-d.x, -d.y)
            pitch = math.atan2(d.z, math.hypot(d.x, d.y))
            return yaw, pitch
        body = tu['body']

        def body_rot(b, wake=wake, aim=aim, base_yaw=base_yaw):
            if b < wake:
                return (0.12, 0, 0)       # asleep: nodding down a little
            w = E.spring(b - wake, 0.6, 0.6)
            yaw, pitch = aim(b)
            if M.ART:
                # v11 sample (plan 5): a servo re-aims every 0.4 beat - a quick move that overshoots a hair, then a hold;
                # each turret on its own phase, so the line of them ticks rather than sweeps
                per, ph = 0.4, wake % 0.4
                t0 = ph + math.floor((b - ph) / per) * per
                (y0, p0), (y1, p1) = aim(t0 - per), aim(t0)
                s_ = E.spring(b - t0, 0.16, 0.5)
                yaw, pitch = y0 + (y1 - y0) * s_, p0 + (p1 - p0) * s_
            yaw -= base_yaw
            r = (-pitch * w + 0.12 * (1 - w), 0, yaw * w)
            if b > B_BUT:
                s = E.out_cubic(E.prog(b, B_BUT, B_BUT + 0.8))
                r = (r[0] * (1 - s) + 0.35 * s, 0, r[2] * (1 - s))
            return r
        A.set_seg(body, 'rotation_euler', 55.8, 64.4, body_rot)
        # wings snap open on wake, close on 'but'
        for side, h in tu['halves']:
            def wing(b, wake=wake, side=side):
                o = 0.0
                if b >= wake:
                    o = E.antic_spring(b - wake, response=0.35, damping=0.5, antic=0.15, antic_len=0.12)
                if b > B_BUT:
                    o *= 1 - E.inout_cubic(E.prog(b, B_BUT, B_BUT + 0.5))
                return (side * 0.13 * o, 0, 0)
            A.set_seg(h, 'location', 55.8, 64.4, wing)
        # eye brightness and laser length
        eye_m_owner = tu['light'].data

        def eye(b, wake=wake):
            on = E.smooth(E.prog(b, wake - 0.05, wake + 0.1))
            flick = 1.0 if (b < wake + 0.2 and int(b * 40) % 2) or b >= wake + 0.2 else 0.3
            off = 1 - E.smooth(E.prog(b, B_BUT, B_BUT + 0.4))
            return on * flick * off
        A.set_seg(eye_m_owner, 'energy', 55.8, 64.4, lambda b, eye=eye: 8.0 * eye(b) + 60 * E.pulse(b, B_DEAD, 0.02, 0.4) * eye(b),
                  init=0.0)
        A.set_seg(tu['eye'], 'scale', 55.8, 64.4, lambda b, eye=eye: (0.3 + 0.7 * eye(b),) * 3)

        def laser(b, wake=wake, p=p_world, tgt=tgt, others=others):
            if b < wake + 0.1:
                return (1, 0.001, 1)
            ext = E.out_expo(E.prog(b, wake + 0.1, wake + 0.5))
            L = 26.0
            if b > B_DEAD - 0.4:
                L = max(0.3, (tgt(b) - p).length - 0.2)
            hit = _ray_hit(p, tgt(b), others)          # v10 (G3): stops on a body in its way
            if hit is not None:
                L = min(L, max(0.3, hit))
            ret = 1 - E.in_cubic(E.prog(b, B_BUT, B_BUT + 0.3))
            return (1, max(0.001, L * ext * ret), 1)
        A.set_seg(tu['laser_root'], 'scale', 55.8, 64.4, laser, init=(1, 0.001, 1))
        n += 1


def _line(S):
    """overhead production line: turret pods ride a rail across the hall; a scanner gate flashes as each one passes
    (one per 8th note). Floor grates pulse red on the kicks."""
    import bmesh
    import bpy
    blk = M.black_metal()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.3, v.co.y * 0.24, v.co.z * 0.52))
    n0 = len(bm.faces)
    r = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.06)
    for v in r['verts']:
        v.co += Vector((0, -0.235, 0.05))
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = 1
    r2 = bmesh.ops.create_cube(bm, size=1.0)
    for v in r2['verts']:
        v.co = Vector((v.co.x * 0.05, v.co.y * 0.05, 0.52 + (v.co.z + 0.5) * 0.7))
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new('pod')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M.pbr('pod_white', (0.8, 0.8, 0.78), rough=0.3, coat=0.4))
    me.materials.append(M.emit('pod_eye', M.RED, 12.0))
    z = 7.6
    for li, (y, sp, ph) in enumerate(((24.0, 4.857, 0.0426), (30.5, -4.857, 0.02))):
        geo.box(f'rail{li}', (34, 0.18, 0.22), (0, y, z + 1.35), mat=blk)
        FX.stream(f'pod{li}', [(-17, y, z), (17, y, z)], 14, 55.8, 64.4, speed=sp, mesh=me, phase=ph, fixed_rot=(0, 0, 0))
        # scanner gate
        gx = 0.0 if li == 0 else 5.0
        gm = FX.pulse_mat(f'gate_m{li}', M.GREEN if li == 0 else M.AMBER, 1.0, 30.0, beats=[56.0 + 0.5 * i for i in range(17)], decay=0.25,
                          b0=55.8, b1=64.4)
        for sx in (-1, 1):
            geo.box(f'gate{li}_{sx}', (0.12, 0.5, 2.2), (gx + sx * 0.75, y, z), mat=blk)
            geo.box(f'gate{li}_l{sx}', (0.03, 0.4, 1.9), (gx + sx * 0.68, y, z), mat=gm)
        geo.box(f'gate{li}_t', (1.7, 0.5, 0.14), (gx, y, z + 1.1), mat=blk)
    # floor grates between the ranks, lit from below, pulsing with the kick until she powers them down
    kk = D.kicks(56, B_BUT)
    gr = FX.pulse_mat('grate_red', M.RED, 0.25, 7.0, beats=kk, decay=0.5, b0=55.8, b1=64.4)
    for i, y in enumerate((13.75, 17.25, 20.75, 24.25, 27.75)):
        geo.box(f'grate{i}', (30, 0.45, 0.02), (0, y, FLOOR + 0.012), mat=gr)
    FX.dust('hall_dust', (20, 22, 8), 500, (0, 16, 0), radius=0.006, drift=(0.0, 0.0, 0.01), swirl=0.12, seed=21,
            mat=FX.dust_mat('hall_dustm', (1.0, 0.75, 0.7), 0.15))


def _eyes(S):
    """Rattmann's wall: staring eyes chalked on the back wall open one by one as the turrets wake, flare on the 6th word
    and stay when everything powers down. And a note about the one turret that is different."""
    rnd = random.Random(9)
    R = lambda t=0.0: geo.axes_rot((1, 0, t), (-t, 0, 1))
    y = 35.34
    w, beats = D.words(10)
    spots = [(-12.5, 4.5, 2.6), (-6.5, 6.6, 1.9), (-9.5, 0.4, 2.2), (-14.2, -0.8, 1.5), (-4.4, 2.4, 1.4), (6.4, 5.4, 2.4),
             (11.5, 6.9, 1.7), (13.4, 2.0, 2.8), (8.2, 0.9, 1.6), (4.6, 7.6, 1.3), (-11.0, 7.8, 1.3), (15.0, -1.2, 1.4)]
    for i, (x, z, h) in enumerate(spots):
        b = beats[0] + 0.25 * i
        ob = DD.place('eye', (x, y, z), R(rnd.uniform(-0.12, 0.12)), h, b=b, dur=0.5, color=DD.CHALK, glow=1.2)
        A.set_seg(ob, '["glow"]', b, 64.4, lambda x_: 1.2 + 9.0 * E.pulse(x_, B_DEAD, 0.02, 0.6), init=1.2)
        A.set_seg(ob, '["col"]', B_DEAD - 0.05, 64.4, lambda x_: tuple(a + (c - a) * E.pulse(x_, B_DEAD, 0.02, 1.0)
                                                                         for a, c in zip(DD.CHALK, (1.0, 0.1, 0.06))), init=DD.CHALK)
    DD.place('w_diff', (7.2, y, -2.3), R(0.04), 0.62, b=59.5, dur=1.2, color=DD.ORANGE, glow=2.0)
    DD.place('arrow', (9.6, y, -3.15), geo.axes_rot((0.5, 0, -1), (1, 0, 0.5)), 0.5, b=60.6, dur=0.3, color=DD.ORANGE, glow=2.0)
