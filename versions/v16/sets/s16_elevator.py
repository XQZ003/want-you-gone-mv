"""s16 elevator."""













import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX

R_TUBE = 1.7
B_SHUT = 135.0
B_ARRIVE = 137.0
B_DOOR = 137.1          # the doors start to part (v5: the user asked for a door-opening animation here)
Z_BOTTOM = -70.0
HALL_FLOOR = -57.0      # v7: the machine hall the car drops through ends here; below it the shaft is dark


def car_z(b):
    """car floor height (camera eye = car_z + 1.65)"""
    if b < 132.0:
        return -4.6
    if b < B_SHUT:
        return -4.6 - 6.0 * E.in_cubic(E.prog(b, 132.0, B_SHUT)) * 0.5
    # v5: one long eased descent (135 -> 137), no plunge-and-bounce; the car arrives, then the doors open (B_DOOR)
    return -7.6 + (Z_BOTTOM - (-7.6)) * E.smoother(E.prog(b, B_SHUT, B_ARRIVE))


def build(origin):
    S = stage.Set('S16_elevator', 130.8, 143.6, origin, margin=0.1, lead=0.8)     # v5: the car stays until we are well out of it
    with S:
        _tube(S)
        car = _car(S)
        _cam(S)
        _dress(S, car)
        # The chamber's opening looks onto these exact objects, before the rest of
        # the machine hall is revealed. The opaque deck and sides mask the car.
        for ob in [car] + list(car.children_recursive):
            ob['_vis_range'] = (128.9, 143.7)
        _vista(S)
        S.set_exit((0, 0, Z_BOTTOM + 1.65), (0, 0, 0))
    return S


def _tube(S):
    glass = M.glass_coat('tube_glass', (0.9, 0.95, 1.0), 0.03, 0.25)
    blk = M.black_metal()
    geo.cyl('tube', R_TUBE, 80, 64, (0, 0, -40), mat=glass, cap=False)
    # At maximum speed the car covers more than three metres between frames.
    # Keep the fast length in long glazing bays, with lit bands only at the head.
    ring_light = M.emit('tube_ring_light', (0.54, 0.68, 0.80), 0.82)
    for i, z in enumerate((0, -3.3, -7.4, -14.0, -26.5, -43.5, -59.0, -74.0)):
        geo.torus(f'tube_ring{i}', R_TUBE + 0.06, 0.07, (0, 0, z), mat=blk, seg=64, rseg=8)
        if i < 2:
            geo.torus(f'tube_led{i}', R_TUBE + 0.02, 0.018, (0, 0, z - 0.12), mat=ring_light, seg=64, rseg=6)
    for side in (-1, 1):
        geo.box(f'tube_guide{side}', (0.075, 0.10, 69.0), (side * 1.58, 1.05, -35.5), mat=blk)
        geo.box(f'tube_guide_inlay{side}', (0.024, 0.025, 67.0), (side * 1.58, 0.99, -35.5), mat=ring_light)
    wall = M.panel_grid('shaft2', tile=2.0, seam=0.05, base=(0.04, 0.042, 0.05), seam_col=(0.004, 0.004, 0.005),
                        rough=0.4, metal=0.5)
    geo.cyl('shaft_bellmouth', R_TUBE + 0.57, 7.0, 72, (0, 0, HALL_FLOOR + 3.5), mat=wall, r2=6.5, cap=False)
    geo.cyl('shaft_throat', R_TUBE + 0.57, 6.8, 72, (0, 0, HALL_FLOOR - 3.4), mat=wall, cap=False)
    geo.light('tube_top', 'SPOT', (0, 0, 0.25), geo.look_rot(Vector((0, 0, -1))), energy=125, color=(0.72, 0.84, 1.0),
              spot=40, blend=0.6, radius=0.3)


def _car(S):
    car = geo.empty('car')
    A.set_seg(car, 'location', 128.9, 143.6, lambda b: (0, 0, car_z(b)), init=(0, 0, car_z(128.9)))
    floor_m = M.panel_grid('car_floor', tile=0.6, seam=0.02, base=(0.18, 0.22, 0.26), rough=0.72)
    geo.cyl('car_floor', R_TUBE - 0.05, 0.15, 64, (0, 0, -0.075), mat=floor_m, parent=car)
    guide = M.emit('car_led', (0.54, 0.72, 0.85), 1.0)
    geo.torus('car_floor_led', R_TUBE - 0.1, 0.02, (0, 0, 0.01), mat=guide, parent=car)
    # A split centre tread and two recesses reveal the scale and depth through
    # the actual roof aperture as the camera drops from the previous room.
    tread = M.pbr('car_tread', (0.025, 0.039, 0.048), rough=0.68, metal=0.36)
    for side in (-1, 1):
        geo.box(f'car_tread{side}', (0.42, 1.32, 0.018), (side * 0.25, 0, 0.009), mat=tread, parent=car, bev=0.008)
        geo.box(f'car_tread_inlay{side}', (0.035, 0.70, 0.011), (side * 0.39, 0.14, 0.023), mat=guide, parent=car)
    # v8 (G2): the camera drops in from above - the roof is a ring round an open hatch (v7: a solid disc, one black frame)
    geo.ring('car_roof', 0.75, R_TUBE - 0.05, 0.1, (0, 0, 2.6), (0, 0, 0), M.black_metal(), parent=car)
    geo.torus('car_hatch_lip', 0.78, 0.025, (0, 0, 2.66), mat=guide, parent=car)
    lt = geo.light('car_light', 'AREA', (0, 0, 2.5), (0, 0, 0), energy=66, color=(0.84, 0.90, 1.0), size=1.5, parent=car)
    # curved glass doors (two half arcs) in front of the camera, sliding shut on 'gone'
    glass = M.glass_coat('door_glass', (0.85, 0.95, 1.0), 0.02, 0.42)
    edge_m = M.emit('door_edge_led', (0.9, 0.96, 1.0), 1.5)
    FX.key_emit(edge_m, 130.8, 143.6, lambda b: 1.5 + 7.0 * E.smooth(E.prog(b, B_ARRIVE - 0.3, B_DOOR)) * (1 - 0.6 * E.smooth(E.prog(b, B_DOOR + 0.6, B_DOOR + 1.6))))
    frame_m = M.pbr('door_frame', base=(0.85, 0.85, 0.83), rough=0.3, coat=0.6)
    import bmesh, bpy
    for side in (-1, 1):
        piv = geo.empty(f'door_piv{side}', (0, 0, 0), (0, 0, 0), car)
        bm = bmesh.new()
        seg = 16
        rr = R_TUBE - 0.25
        # each half spans 55 degrees; closed they meet at the front (angle 90 deg = +Y)
        a_c = math.radians(90)
        span = math.radians(55)
        arcs = []
        for j in range(seg + 1):
            a = a_c + side * span * j / seg
            arcs.append([bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)) for z in (0.02, 2.5)])
        for j in range(seg):
            bm.faces.new((arcs[j][0], arcs[j + 1][0], arcs[j + 1][1], arcs[j][1]))
        me = bpy.data.meshes.new(f'door{side}')
        bm.to_mesh(me)
        bm.free()
        geo.obj(f'door{side}', me, (0, 0, 0), (0, 0, 0), 1, piv, glass)
        geo.box(f'door_edge{side}', (0.05, 0.05, 2.5), (0, rr, 1.26), mat=frame_m, parent=piv)
        geo.box(f'door_led{side}', (0.012, 0.012, 2.4), (side * 0.032, rr - 0.03, 1.26), mat=edge_m, parent=piv)   # v5: the seam lights up on arrival
        # open = rotated away by 60 degrees; closed at B_SHUT
        def rz(b, side=side):
            if b < B_SHUT - 0.35:
                return (0, 0, side * math.radians(62))
            if b < B_DOOR - 0.3:
                p = E.smoother(E.prog(b, B_SHUT - 0.35, B_SHUT + 0.3))      # v8: a smooth close (the v3 slam sealed a 3D word)
                return (0, 0, side * math.radians(62) * (1 - p))
            # arrival: the halves press together for a moment (anticipation), then slide apart and stay open
            sq = E.smooth(E.prog(b, B_DOOR - 0.3, B_DOOR)) * (1 - E.smooth(E.prog(b, B_DOOR, B_DOOR + 0.2)))
            op = E.smoother(E.prog(b, B_DOOR, B_DOOR + 1.15))
            return (0, 0, side * math.radians(62 * op - 1.2 * sq))
        A.set_seg(piv, 'rotation_euler', 130.8, 143.6, rz)
    return car


def _entry_portal(S):
    pt = P.portal('lift_entry_portal', 'orange', rx=1.67, ry=1.67, loc=(0, 0, -0.35), rot=(math.pi, 0, 0))
    pt['root'].scale = (1, 1, 1)
    A.set_seg(pt['root'], 'scale', 131.2, 133.4, lambda b: (max(1e-4, 1 - E.in_back(E.prog(b, 132.4, 133.0), 1.4)),) * 3, init=(1, 1, 1))
    A.set_seg(pt['light'].data, 'energy', 130.3, 133.4, lambda b: 45 * E.smooth(E.prog(b, 130.3, 130.6)) * (1 - E.smooth(E.prog(b, 132.2, 133.0))), init=0.0)
    for ob in [pt['root']] + list(pt['root'].children_recursive):
        # v16 r4: there only once we are through it (130.27) - seen down the blue portal as we dived in, its rim filled the
        # frame with an orange ring for a frame or two, the kind of flash the user had just asked to lose
        ob['_vis_range'] = (130.3, 133.1)


def _cam(S):
    k = S.key
    if M.ART:
        _entry_portal(S)
    # v16 r4: the landing in the car (the fall arrives from S14's last key, vertical, at 130.25). The sightline stays ten
    # metres long through the tilt (a changing target distance concentrates the turn in a few frames).
    for b, y, z, pitch, lens, stop in ((130.5, 0, car_z(130.5) + 0.95, 75, 18.0, True),         # down, knees bent
                                       (130.95, 0, car_z(130.95) + 1.65, 45, 19.0, False),      # standing
                                       (131.5, -0.1, car_z(131.5) + 1.65, 18, 21.0, False),
                                       (132.05, -0.18, car_z(132.05) + 1.64, 9, 22.5, False),
                                       (132.5, -0.22, car_z(132.5) + 1.63, 7, 23.5, False)):
        angle = math.radians(pitch)
        k(b, (0, y, z), (0, y + 10 * math.cos(angle), z - 10 * math.sin(angle)), up=(0, 1, 1), lens=lens,
          fstop=8 if b < 131 else 6.3, stop=stop)

    def knock(b, b0=130.5):
        """the landing's knock: a short nod and a little roll, camera-local radians"""
        t = b - b0
        if t < 0 or t > 0.8:
            return None
        e = math.exp(-t / 0.15) * math.sin(2 * math.pi * 2.6 * t) * min(1.0, t / 0.03)
        return {'rot': (0.03 * e, 0.0, 0.01 * e)}
    C.layer(knock)
    b = 133.0
    while b < B_ARRIVE + 0.26:
        # v8 (G1): while the car sinks into the machine hall the view turns to look across it (40 degrees and back), so the
        # loud bars 133-135 are not a still frame; facing the doors again before they close (135)
        a = math.radians(36) * math.sin(math.pi * E.smooth(E.prog(b, 132.75, 135.0)))
        pitch = math.radians(2.3 + 4.3 * (1 - E.smooth(E.prog(b, 133.0, 133.5))))
        z = car_z(b) + 1.62
        k(b, (0, -0.25, z), (10 * math.cos(pitch) * math.sin(a), -0.25 + 10 * math.cos(pitch) * math.cos(a),
                              z - 10 * math.sin(pitch)), lens=24, fstop=5.6)
        b += 0.25


def _dress(S, car):
    """ring screens with a turning radial animation above the doors, cables beside the tube, motes streaking past"""
    scr = FX.bars_mat('car_bars', (0.55, 0.8, 1.0), nbars=48, strength=1.5, bg=0.015, step_rate=4.0)
    FX.key_level(scr, 130.8, 143.6, lambda b: 0.35 + 0.65 * E.pulse(b, math.floor(b * 2) / 2, 0.02, 0.35) if b < 136.0 else 0.12 + 0.6 * E.pulse(b, B_ARRIVE, 0.05, 0.9))
    import bmesh
    import bpy
    bm = bmesh.new()
    seg, rr = 96, R_TUBE - 0.18
    uvl = bm.loops.layers.uv.new('UVMap')
    ring = [[bm.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] for z in (2.56, 2.98)]
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((ring[0][j], ring[0][i], ring[1][i], ring[1][j]))     # facing inward
        for lp, (u, v) in zip(f.loops, (((i + 1) / seg, 0), (i / seg, 0), (i / seg, 1), ((i + 1) / seg, 1))):
            lp[uvl].uv = (u * 2 % 1.0001, v)
    me = bpy.data.meshes.new('car_screen')
    bm.to_mesh(me)
    bm.free()
    geo.obj('car_screen', me, parent=car, mat=scr)
    blk = M.black_metal()
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        geo.cyl(f'tube_cable{i}', 0.05 + 0.02 * (i % 2), 81.5, 8, ((R_TUBE + 1.2) * math.cos(a), (R_TUBE + 1.2) * math.sin(a), -41.25), mat=blk)
    FX.dust('shaft_motes', (12, 12, 84), 1600, (0, 0, -40), radius=0.02, drift=(0.0, 0.0, 0.1), swirl=0.3, seed=2,
            mat=FX.dust_mat('shaft_motem', (0.8, 0.9, 1.0), 0.5))
    # arrival: a door light over the seam comes on, and the seam itself lets the light of the room in as it opens
    lamp = M.emit('car_arrive', (1.0, 0.8, 0.5), 0.0)
    geo.box('car_arrive_lamp', (0.5, 0.05, 0.07), (0, R_TUBE - 0.3, 2.47), mat=lamp, parent=car)
    FX.key_emit(lamp, 130.8, 143.6, lambda b: 14.0 * E.smooth(E.prog(b, B_ARRIVE - 0.1, B_ARRIVE + 0.05)) * (0.75 + 0.25 * math.sin(2 * math.pi * b)))


# ----------------------------------------------------------------------------- v7 (G2): the machine hall
def _vista(S):
    """What the game shows you from its elevators: the Enrichment Center rebuilding itself. Through the glass, a wall of
    panels on pistons rippling in waves, test chambers being put together panel by panel, two turret production lines
    with a scanner arch, and industrial arms swinging panels past the tube. The car sinks slowly into it (132-135) and
    then drops through the whole hall (135-137) into the dark shaft under its floor."""
    VIS = (130.3, 137.5)       # v16 r7: there as soon as we are through the portal (s14.B_HANDOFF), seen through the glass
    rnd = random.Random(16)
    white = M.panel_grid('hall_panel', tile=2.6, seam=0.06, base=(0.5, 0.51, 0.52), seam_col=(0.01, 0.012, 0.016), rough=0.45, vary=0.25)
    arm_m = M.pbr('arm_white', (0.8, 0.8, 0.78), rough=0.35, coat=0.5)
    blk = M.black_metal()
    hats = D.hats(130.8, 137.5)

    def vis(ob):
        for o in [ob] + list(ob.children_recursive):
            o['_vis_range'] = VIS
        if ob.type == 'LIGHT':
            watts = ob.data.energy
            A.set_seg(ob.data, 'energy', 130.25, 130.7,
                      lambda b, watts=watts: watts * E.smooth(E.prog(b, 130.25, 130.7)), init=0.0)
        return ob
    # the panel wall facing the car, back-lit through its seams
    ob, ctrl = FX.panel_field('hall_wall', 44, 22, 2.6, 0.1, 0.14, (0, 46, -29.5), (math.radians(90), 0, 0), mat=white, origin=(0.0, 0.0),
                              wavelength=16.0, tilt=0.22, seed=7)
    vis(ob)
    FX.ripple(ctrl, hats[::2], 130.8, 137.5, amp=1.6, travel=1.6, hold=1.6, idle=0.12)
    # v8 (4K review): bottom edge on top of the hall floor (-57); it hung 2.5 m below it and glowed into the arrival room
    # (a blue band at the top and on its floor that vanished with the hall at 137.5, f2490)
    vis(geo.box('hall_backlight', (120, 0.1, 57.5), (0, 48.5, -28.25), mat=M.emit('hall_backlight', (0.55, 0.75, 1.0), 2.2)))
    # v8 (G2): a real hole for the tube (v7's floor was a solid box: the car and the camera went through it, 136.4)
    hf = P.wall_with_hole('hall_floor', 130, 80, R_TUBE + 0.6, R_TUBE + 0.6, 0.0, -18.0, depth=1.0, loc=(0, 18, HALL_FLOOR - 0.5),
                          mat=M.panel_grid('hall_floor_m', tile=3.0, seam=0.06, base=(0.08, 0.085, 0.095), rough=0.4, metal=0.4))
    hf.data.shape_keys.key_blocks['open'].value = 1.0
    vis(hf)
    # test chambers being assembled: black frames, white panels flying in and locking on
    for ci, (cx, cy, cz, sz) in enumerate(((-15, 20, -12, 9), (17, 27, -22, 11), (-19, 30, -36, 10), (13, 18, -47, 8))):
        root = vis(geo.empty(f'asm{ci}', (cx, cy, cz)))
        h = sz / 2
        for e in range(12):                                   # the frame's edges
            axis = e // 4
            s1, s2 = (1 if e % 2 else -1), (1 if (e // 2) % 2 else -1)
            pos = [0, 0, 0]
            pos[(axis + 1) % 3], pos[(axis + 2) % 3] = s1 * h, s2 * h
            size = [0.3, 0.3, 0.3]
            size[axis] = sz + 0.3
            vis(geo.box(f'asm{ci}_e{e}', tuple(size), tuple(pos), mat=blk, parent=root))
        n = 3
        t0 = 131.4 + 0.9 * ci
        k = 0
        for face in range(6):
            axis, sgn = face // 2, (1 if face % 2 else -1)
            for i in range(n):
                for j in range(n):
                    if face == 4 and i == 1:                  # leave a gap: it is not finished yet
                        continue
                    home = [0, 0, 0]
                    home[axis] = sgn * h
                    home[(axis + 1) % 3], home[(axis + 2) % 3] = (i - (n - 1) / 2) * (sz / n), (j - (n - 1) / 2) * (sz / n)
                    size = [sz / n * 0.96] * 3
                    size[axis] = 0.12
                    pn = vis(geo.box(f'asm{ci}_p{k}', tuple(size), tuple(home), mat=white, parent=root, bev=0.02))
                    start = Vector(home) + Vector((rnd.uniform(-6, 6), rnd.uniform(8, 16), rnd.uniform(-4, 6)))
                    b0 = t0 + 0.06 * k + rnd.uniform(0, 0.2)
                    A.set_seg(pn, 'location', 130.8, 137.5, lambda b, start=start, home=Vector(home), b0=b0:
                              tuple(start.lerp(home, E.antic_spring(b - b0, 0.5, 0.7, 0.06, 0.15) if b > b0 else 0.0)), init=tuple(start))
                    A.set_seg(pn, 'rotation_euler', 130.8, 137.5, lambda b, b0=b0, r0=rnd.uniform(-1.5, 1.5):
                              (r0 * (1 - (E.spring(b - b0, 0.5, 0.8) if b > b0 else 0.0)), 0, 0), init=(0, 0, 0))
                    k += 1
        vis(geo.light(f'asm{ci}_l', 'POINT', (cx, cy - h - 2, cz + h), energy=1800, color=(1.0, 0.85, 0.65), radius=0.5, shadow=False))
    # turret production lines: conveyors across the view, turrets riding through a scanner arch
    sentries = [P.turret_proto(f'line_sentry{i}', sway=None) for i in range(2)]
    roller = M.pbr('roller', (0.3, 0.3, 0.32), rough=0.3, metal=0.9)
    for li, (z, y, v) in enumerate(((-8.0, 9.0, 2.2), (-30.0, 12.0, -1.8))):
        vis(geo.box(f'line{li}', (80, 1.4, 0.45), (0, y, z - 0.25), mat=blk))
        for r_ in range(0, 80, 2):
            vis(geo.cyl(f'line{li}_r{r_}', 0.12, 1.3, 10, (r_ - 40, y, z - 0.02), (math.radians(90), 0, 0), roller))
        lm = FX.pulse_mat(f'line{li}_lm', (0.6, 0.85, 1.0) if li else M.DECOR, 2.0, 16.0, beats=hats, decay=0.3, b0=130.8, b1=137.5)
        FX.rail_lights(f'line{li}_l', Vector((-40, y - 0.75, z - 0.2)), Vector((40, y - 0.75, z - 0.2)), 40, 0.06, lm)
        vis(geo.torus(f'line{li}_scan', 1.9, 0.12, (0, y, z + 0.9), (0, math.radians(90), 0), mat=FX.pulse_mat(f'line{li}_scan_m', M.BLUE, 4.0, 30.0,
            beats=list(hats), decay=0.25, b0=130.8, b1=137.5), seg=64, rseg=8))
        vis(geo.light(f'line{li}_work', 'SPOT', (0, y - 3, z + 5), geo.look_rot(Vector((0, 0.5, -1))), energy=9000, color=(1.0, 0.8, 0.55), spot=70,
                      blend=0.7, radius=0.4))
        for t in range(24):
            x0 = -42 + t * 3.5
            ob = P.instance(f'line{li}_t{t}', sentries[t % 2], (x0, y, z), (0, 0, math.pi / 2 if v > 0 else -math.pi / 2))
            A.set_seg(ob, 'location', 130.8, 137.5, lambda b, x0=x0, y=y, z=z, v=v: (((x0 + v * (b - 130.8)) + 42) % 84 - 42, y, z))
            ob['_vis_range'] = VIS
    # industrial arms right by the tube: they swing white panels past the glass (parallax on the drop)
    for arm_offset_x, (ax, ay, az, ph) in enumerate(((-4.5, 3.5, -10.0, 0.0), (5.0, 4.0, -27.0, 0.4), (-5.5, 5.0, -44.0, 0.8))):
        base = geo.empty(f'arm{arm_offset_x}', (ax, ay, az))
        geo.cyl(f'arm{arm_offset_x}_base', 0.6, 0.8, 24, (0, 0, 0), mat=blk, parent=base)
        j1 = geo.empty(f'arm{arm_offset_x}_j1', (0, 0, 0.4), parent=base)
        geo.box(f'arm{arm_offset_x}_s1', (0.45, 0.45, 3.2), (0, 0, 1.6), mat=arm_m, parent=j1, bev=0.05)
        j2 = geo.empty(f'arm{arm_offset_x}_j2', (0, 0, 3.2), parent=j1)
        geo.cyl(f'arm{arm_offset_x}_jc', 0.32, 0.6, 20, (0, 0, 0), (0, math.radians(90), 0), blk, parent=j2)
        geo.box(f'arm{arm_offset_x}_s2', (0.38, 0.38, 2.6), (0, 0, 1.3), mat=arm_m, parent=j2, bev=0.05)
        geo.box(f'arm{arm_offset_x}_panel', (2.4, 0.12, 2.4), (0, 0, 2.9), mat=white, parent=j2, bev=0.02)
        A.set_seg(j1, 'rotation_euler', 130.8, 137.5, lambda b, ph=ph: (0.5 * math.sin(2 * math.pi * (b / 4 + ph)), 0, 1.4 * math.sin(2 * math.pi * (b / 6 + ph))))
        A.set_seg(j2, 'rotation_euler', 130.8, 137.5, lambda b, ph=ph: (0.9 + 0.6 * math.sin(2 * math.pi * (b / 3 + ph)), 0, 0))
        vis(base)
    # light: a cool key over the hall, a fill from behind the tube, haze; all of it above the floor the car drops through
    vis(geo.light('hall_key', 'AREA', (0, 22, -2), (0, 0, 0), energy=15000, color=(0.85, 0.92, 1.0), size=40, shadow=True))
    hfl = vis(geo.light('hall_fill', 'AREA', (0, -8, -30), geo.look_rot(Vector((0, 1, 0))), energy=8000, color=(0.9, 0.95, 1.0), size=30, shadow=False))
    # v8 (4K review): diffuse only. Its 30 m reflection in the white panel wall washed the drop grey (135.5-136.1) with a
    # staircase edge, panel by panel, as each rippled panel caught or lost the mirror angle
    hfl.data.specular_factor = 0.0
    vis(geo.box('hall_haze', (120, 60, 56), (0, 20, -29), mat=M.volume('hall_haze', (0.8, 0.88, 1.0), 0.0016, 0.5)))
