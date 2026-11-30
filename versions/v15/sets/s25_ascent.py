"""S25 (beats 201.0 .. 215.6): the final hooks - the ascent and the turret opera.

Back through the portal into the facility: the camera tilts up a colossal shaft and rises beside the
glass elevator that carries Chell (her glowing orange pictogram) toward the surface. Floors strobe past.
v6 (the user: closer to the game, lots of little robots on several tiers, all kinds of them): as in the game the lift
slows and all but stops in front of the turrets (206.6-211.6, L33). Through a window in the shaft wall: a dark
amphitheatre, eight curved tiers rising away with cyan light along their edges, some 270 turrets with their red eyes
(sentries, a few shell-less defective ones), the Prima Donna spotlit on a podium in front, the Animal King huge at the
back, Frankenturrets waddling in the aisles. Then the lift climbs on and decelerates into the shed floor -> S27.
Local: origin = the portal exit, +Y forward; shaft axis at AX, vertical.
"""
import math
import random
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

AX = Vector((0, 17.3, 0))     # v5: was 10 - the whole shaft lies 3 m under the lunar ground we arrive through
R_T = 1.8
SLAB_HOLE = 7.0               # v7: radius of the hole in the passing floors
Z_TOP = 95.0                  # v6: was 150 (the climb after the opera has to fit in three beats)
B_ARRIVE = 214.6
CH = 50.0                     # v6: the car floor when the lift reaches the turrets
B_STALL0, B_STALL1 = 206.6, 211.6
CAR = [(201.0, -6.0, 0.0), (B_STALL0, CH, 1.4), (B_STALL1, CH + 5.0, 1.4), (B_ARRIVE, Z_TOP - 1.6, 0.0)]


def car_z(b):
    """car floor height: up the shaft, almost a stop in front of the choir (as in the game), up again into the top"""
    if b <= CAR[0][0]:
        return CAR[0][1]
    if b >= CAR[-1][0]:
        return CAR[-1][1]
    i = max(j for j in range(len(CAR) - 1) if CAR[j][0] <= b)
    (b0, z0, v0), (b1, z1, v1) = CAR[i], CAR[i + 1]
    h = b1 - b0
    t = (b - b0) / h
    return (2 * t ** 3 - 3 * t * t + 1) * z0 + (t ** 3 - 2 * t * t + t) * v0 * h + (-2 * t ** 3 + 3 * t * t) * z1 + (t ** 3 - t * t) * v1 * h


CHOIR_Z = CH + 0.6


def build(origin):
    S = stage.Set('S25_ascent', 198.0, 215.6, origin, margin=0.1)       # v5: there (under the moon) before we look down into the portal
    with S:
        _shaft(S)
        car = _car(S)
        _amphitheatre(S)
        _cam(S)
        _passing(S)
        S.set_exit((AX.x, AX.y, Z_TOP), (0, 0, 0))
    return S


def _shaft(S):
    wall = M.panel_grid('asc_wall', tile=3.0, seam=0.06, base=(0.05, 0.052, 0.06), seam_col=(0.004, 0.004, 0.005),
                        rough=0.35, metal=0.5, vary=0.3)
    import bmesh, bpy
    bm = bmesh.new()
    seg, R = 64, 14.0
    zs = (-20.0, -4.2, 4.2, CH - 5.0, CH + 18.0, Z_TOP + 4)
    rings = [[bm.verts.new((AX.x + R * math.cos(2 * math.pi * i / seg), AX.y + R * math.sin(2 * math.pi * i / seg), z))
              for i in range(seg)] for z in zs]
    for i in range(seg):
        j = (i + 1) % seg
        for lv in range(len(zs) - 1):
            if lv == 1 and i in (45, 46, 47, 48, 49, 50):
                continue                                   # v5: the opening behind the portal we arrive through
            if lv == 3 and 96.0 < math.degrees(2 * math.pi * (i + 0.5) / seg) < 304.0:
                continue                                   # v6: the window onto the amphitheatre (v9: to 304 deg with the house)
            bm.faces.new((rings[lv][i], rings[lv + 1][i], rings[lv + 1][j], rings[lv][j]))
    me = bpy.data.meshes.new('asc_shaft')
    bm.to_mesh(me)
    bm.free()
    geo.obj('asc_shaft', me, mat=wall)
    # v5: the throat between the portal in the lunar ground (at this set's origin, in the XZ plane) and the shaft wall
    geo.cyl('asc_throat', 3.46, 3.6, 48, (0, 1.75, 0), (math.radians(90), 0, 0), mat=wall, cap=False)
    geo.torus('asc_throat_rim', 3.44, 0.05, (0, 0.2, 0), (math.radians(90), 0, 0), mat=M.emit('asc_throat_rim', M.BLUE, 5.0), seg=96, rseg=8)
    glass = M.glass_coat('asc_tube', (0.9, 0.95, 1.0), 0.03, 0.22)
    # v9 (G13): the tube ends under the shed floor (it used to run on through the shed, 10 m past it)
    tube = geo.cyl('asc_tube', R_T, Z_TOP - 1.65 + 20, 64, (AX.x, AX.y, (Z_TOP - 1.65 - 20) / 2), mat=glass, cap=False)
    tube['_vis_range'] = (198.0, 213.0)     # v9 (preview): gone before the camera passes through it into the car (a white flash, f3855)
    blk = M.black_metal()
    led = M.emit('asc_led', (0.67, 0.78, 0.86), 1.25)
    for i in range(0, int((Z_TOP + 15) / 5.0)):
        z = -18 + i * 5.0
        if z > Z_TOP - 2.0:
            break
        # v9 (prev9b f3855): they go with the glass at 213.0 - the camera passes their radius on its way into the car
        geo.torus(f'asc_ring{i}', R_T + 0.06, 0.08, (AX.x, AX.y, z), mat=blk, seg=64, rseg=8)['_vis_range'] = (198.0, 213.0)
        geo.torus(f'asc_led{i}', R_T + 0.02, 0.012, (AX.x, AX.y, z - 0.14), mat=led, seg=64, rseg=6)['_vis_range'] = (198.0, 213.0)
    if M.ART:
        red = M.emit('asc_emerg', (1.0, 0.12, 0.045), 5.0)
        rail = M.pbr('asc_wall_rail', (0.16, 0.11, 0.10), metal=0.62, rough=0.38)
        for side in (-1, 1):
            geo.box(f'asc_guide{side}', (0.16, 0.22, 27), (AX.x + 2.55 * side, AX.y + 13.5, 82), mat=rail)
        _guide_wear()
        for i, z in enumerate(range(74, 94, 3)):           # on the shaft wall ahead of us, left and right of the way up
            a = math.radians(78 if i % 2 else 102)
            p = Vector((AX.x + 13.7 * math.cos(a), AX.y + 13.7 * math.sin(a), float(z)))
            lamp = geo.empty(f'asc_emerg{i}', tuple(p), (0, 0, a))
            geo.box(f'asc_emerg{i}_plate', (0.08, 0.5, 0.5), (0.25, 0, 0), mat=blk, parent=lamp)
            geo.sphere(f'asc_emerg{i}_bulb', 0.13, (0, 0, 0), red, 12, 8, parent=lamp)
            geo.box(f'asc_emerg{i}_cage', (0.3, 0.3, 0.03), (0, 0, 0.16), mat=blk, parent=lamp)
            lt = geo.light(f'asc_emerg{i}_l', 'POINT', (-0.3, 0, 0), energy=220, color=(1.0, 0.16, 0.065), radius=0.22, parent=lamp, shadow=False)
            A.set_seg(lt.data, 'energy', 214.3, 214.95, lambda b: 220 * (1 - E.smooth(E.prog(b, 214.4, 214.9))), init=220.0)
            for o in [lamp] + list(lamp.children_recursive):
                o['_vis_range'] = (212.6, 214.95)
    # floors passing: annular slabs with warm edge lights
    for i in range(10):
        z = 10 + i * 13.0
        if abs(z - CHOIR_Z) < 12 or z > Z_TOP - 6:
            continue
        # v7 (G12): the hole is wide enough for the camera too (it circles at up to 6.5 m) - with the old 2.5 m hole it
        # flew through the slabs, the black frames at 212.9; now their orange edges sweep past us as we rise
        slab = P.wall_with_hole(f'asc_slab{i}', 28, 28, SLAB_HOLE, SLAB_HOLE, 0, 0, depth=0.8, mat=wall, loc=(AX.x, AX.y, z))
        slab.data.shape_keys.key_blocks['open'].value = 1.0
        geo.torus(f'asc_slab_led{i}', SLAB_HOLE + 0.1, 0.05, (AX.x, AX.y, z + 0.42), mat=M.emit('asc_slab_led', M.DECOR, 8.0),
                  seg=96, rseg=6)
        geo.torus(f'asc_slab_ledb{i}', SLAB_HOLE + 0.1, 0.03, (AX.x, AX.y, z - 0.42), mat=M.emit('asc_slab_ledb', (0.6, 0.85, 1.0), 5.0),
                  seg=96, rseg=6)
    # v9 (G13): under the shed floor (it was above the shed roof, which now shows from 213.2 and would cut it off)
    top = geo.light('asc_top', 'SPOT', (AX.x, AX.y, Z_TOP - 2.2), geo.look_rot(Vector((0, 0, -1))), energy=40000,
                    color=(1.0, 0.92, 0.8), spot=25, blend=0.5, radius=0.5)
    # v5: it goes out as the car arrives - the shed is dark until its door opens (it used to pop off with this set)
    A.set_seg(top.data, 'energy', 213.0, 215.0, lambda b: 40000 * (1 - E.smooth(E.prog(b, 213.9, 214.6))), init=40000.0)   # v9: on while we climb (213 was black), out as the shed takes over
    # v5: a cool wash at the level we arrive on, so the first seconds in the shaft are not a black frame
    fl = geo.light('asc_arrive', 'AREA', (AX.x + 9, AX.y - 9, 7), geo.look_rot(Vector((-0.6, 0.6, -0.45))), energy=5200, color=(0.7, 0.82, 1.0), size=9, shadow=False)
    fl['_vis_range'] = (197.9, 206.5)
    A.set_seg(fl.data, 'energy', 204.5, 206.4, lambda b: 5200 * (1 - E.smooth(E.prog(b, 204.6, 206.3))), init=5200.0)
    geo.box('asc_haze', (28, 28, Z_TOP + 30), (AX.x, AX.y, (Z_TOP + 30) / 2 - 20),
            mat=M.volume('haze_asc', (0.9, 0.93, 1.0), 0.006, 0.6))


def _guide_wear():
    """Polished contact faces on the last pair of fixed guide rails."""
    steel = M.pbr('asc_guide_contact', (0.23, 0.22, 0.20), metal=0.80, rough=0.29,
                  noise_rough=0.12, noise_scale=26.0, aniso=0.45)
    # Only the traveller's rubbing faces are polished; paint stays on the rail webs.
    for side in (-1, 1):
        geo.box(f'asc_runner_face{side}', (0.065, 0.025, 6.2),
                (AX.x + 2.55 * side, AX.y + 13.38, 91.0), mat=steel, bev=0.009)



def _car(S):
    car = geo.empty('asc_car', (AX.x, AX.y, 0))
    A.set_seg(car, 'location', 200.8, 215.6, lambda b: (AX.x, AX.y, car_z(b)))
    geo.cyl('asc_car_floor', R_T - 0.05, 0.2, 64, (0, 0, -0.1), mat=M.panel_grid('car_floor', tile=0.6, seam=0.02,
                                                                                  base=(0.75, 0.75, 0.73), rough=0.4),
            parent=car)
    geo.torus('asc_car_led', R_T - 0.1, 0.022, (0, 0, 0.02), mat=M.emit('car_led', (0.72, 0.78, 0.86), 1.4), parent=car)
    # v9 (G13): a ring, not a lid - the camera looks up through it into the shed as the car rises into it
    roof = geo.ring('asc_car_roof', 1.15, R_T - 0.05, 0.12, (0, 0, 2.7), (0, 0, 0), M.black_metal(), parent=car)
    roof['_vis_range'] = (198.0, 213.5)        # gone while we are inside the car looking up and out (it filled the top of the frame)
    # Chell: her glowing pictogram standing in the car (double-sided)
    # one extruded figure (visible from both sides); facing the +X side where the camera circles
    chell_mat = M.emit_fade('asc_chell_fade', M.ORANGE, 2.0)
    A.set_seg(chell_mat.node_tree, 'nodes["MIX"].inputs[0].default_value', 213.05, 213.4,
              lambda b: 1.0 - E.smooth(E.prog(b, 213.05, 213.4)), init=1.0)
    pr, pobs = P.pictogram('asc_chell', 'chell', 1.7, chell_mat, loc=(0, 0, 0.02),
                           rot=(math.radians(90), 0, math.pi / 2), parent=car, depth=0.03)
    for o in [pr] + pobs:
        o['_vis_range'] = (200.8, 213.4)
    lt = geo.light('asc_car_light', 'POINT', (0, 0, 2.2), energy=72, color=(1.0, 0.76, 0.51), radius=0.55, parent=car)
    A.set_seg(lt.data, 'energy', 212.0, 215.6, lambda b: 72 * (1 - 0.85 * E.smooth(E.prog(b, 212.6, 213.4)))
              * (1 - E.smooth(E.prog(b, 214.1, 214.9))), init=72.0)
    return car


def _cam(S):
    k = S.key
    k(201.8, (0.0, 3.4, 0.0), (0.5, 14, 2), lens=22, fstop=8)
    # v8 (G2): inside the slabs' 7 m hole before the first slab (z 10) - at r = 8 m it flew through it (203.06)
    k(202.6, (2.4, 12.0, 3.0), (AX.x, AX.y, car_z(202.75) + 1.4), lens=24, fstop=8)     # v6: on the car itself
    # v10 (G7, the user: "this camera move is too dizzy; no first-person feeling yet - keep the lift that stands for Chell
    # in view"): v9 circled the tube 410 degrees and whipped out over the house (23 deg/frame at 206.2). Now one slow arc
    # on the near side of the lift (68 degrees in 8.4 beats, ~0.27 deg/frame), at Chell's height: while the lift climbs we
    # look at it; as the house comes into view the gaze settles past her onto the stage, so she stays in the foreground
    # and the choir fills the frame behind her - the elevator-window view of the game's ending
    def lin(pts, b):
        if b <= pts[0][0]:
            return pts[0][1]
        for (b0, v0), (b1, v1) in zip(pts, pts[1:]):
            if b <= b1:
                return v0 + (v1 - v0) * E.smooth((b - b0) / (b1 - b0))
        return pts[-1][1]
    ANG = [(203.0, 298.0), (206.6, 318.0), (209.0, 328.0), (211.4, 338.0)]     # on the -Y side: Chell and the Prima Donna ~15 deg apart
    RAD = [(203.0, 5.6), (206.6, 5.0), (209.0, 4.6), (211.4, 4.3)]
    DZ = [(203.0, 1.5), (206.6, 1.75), (211.4, 1.6)]
    b = 203.0
    while b < 211.41:
        a = math.radians(lin(ANG, b))
        r = lin(RAD, b)
        z = car_z(b) + lin(DZ, b)
        pos = Vector((AX.x + r * math.cos(a), AX.y + r * math.sin(a), z))
        lift = Vector((AX.x, AX.y, car_z(b) + 1.3))
        stage_pt = lift.lerp(Vector((AX.x - 4.7, AX.y, CH + 2.0)), 0.55)      # between her and the Prima Donna's podium
        w = E.smooth(E.prog(b, 205.4, 207.0))
        k(round(b, 2), tuple(pos), tuple(lift.lerp(stage_pt, w)), lens=26 - 2 * w, fstop=5.6 + 2.4 * w)
        b += 0.4
    # v10 (G8, the user: "the tilted climb means nothing and rolls too much - it hurts the eyes"): v9 swung the gaze up
    # the shaft (frame-top toward -Y) and back down to the door, a half roll in two beats. Now the camera closes in on the
    # tube as the lift climbs on, level all the way (no roll, the gaze only lifts a little toward the light above), and
    # goes through the glass into the car with Chell - we finish the ride with her: we ride up beside her lift at her
    # height, level, as the choir drops away behind her and the floors sweep down past; then in through the glass (gone
    # from 213.0) to just behind her
    # Move in on the south side of the tube, turning toward the jamb of the
    # forward exit before reaching the glass. A fixed six-metre sightline
    # keeps the gaze from pivoting rapidly around a target beside the lens.
    for beat, x, y, heading, pitch in ((212.0, 3.85, -1.35, 154, -0.1),
                                       (212.6, 3.0, -1.1, 135, 0.12),
                                       (213.05, 1.65, -0.8, 117, 0.40),
                                       (213.32, 0.85, -0.64, 103, 0.66)):
        a = math.radians(heading)
        p = Vector((AX.x + x, AX.y + y, car_z(beat) + 1.6))
        k(beat, tuple(p), tuple(p + Vector((6 * math.cos(a), 6 * math.sin(a), pitch))), lens=23.5, fstop=5.6)
    # v9 (G13, the user: "the cut from the climb is awkward - suddenly we are at a door in first person"): v8 rose in the
    # dark and the shed appeared around the lens at 214.7. Now the shed is there from 213.2 and its floor is open over
    # the lift: from inside the car we look ahead and a little up, the floor edge comes down through the frame and the
    # dark shed - the door outlined in daylight - rises into view; the gaze levels onto the door as the car stops.
    k(213.6, (AX.x + 0.3, AX.y - 0.5, car_z(213.6) + 1.6), (AX.x, AX.y + 6, car_z(213.6) + 2.6), lens=22, fstop=5.6)
    k(214.2, (AX.x + 0.1, AX.y - 0.55, car_z(214.2) + 1.6), (AX.x, AX.y + 6, car_z(214.2) + 2.6), lens=23, fstop=4.5)
    k(214.8, (AX.x, AX.y - 0.55, Z_TOP + 0.0), (AX.x, AX.y + 6, Z_TOP + 0.9), lens=24, fstop=4.0, focus=2.65)
    k(215.4, (AX.x, AX.y - 0.6, Z_TOP + 0.05), (AX.x, AX.y + 6, Z_TOP + 0.25), lens=26, fstop=5.6, focus=2.18, stop=True)


def _leopard():
    name = 'turret_leopard'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 7.0
    vo.inputs['Randomness'].default_value = 0.9
    Lk(tc.outputs['Object'], vo.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (0.03, 0.018, 0.008, 1)
    el[1].position = 0.2
    el[1].color = (0.55, 0.3, 0.06, 1)
    e2 = el.new(0.34)
    e2.color = (0.86, 0.72, 0.42, 1)
    Lk(vo.outputs['Distance'], cr.inputs[0])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(cr.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.3
    p.inputs['Coat Weight'].default_value = 0.6
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


# v10 (the user: "the robots seeing her off from the opera as the lift rises: a rhythm like the original's animation,
# played as a wave passing through the crowd"). In the game's ending film the choir sways slowly in time with the
# singing; here every turret sways on a two-beat swing, its phase delayed by its distance from the Prima Donna, so each
# phrase starts at the podium and rolls out through the house in rings (~9 m per beat), and on every phrase a stronger
# swell travels the same way - a bow toward the lift that ripples to the back rows and the sides.
OPERA_PD = Vector((AX.x - 4.7, AX.y))
WAVE_SPEED = 4.0              # metres per beat
# round 2 (H9: "the turret crowd moves too fast; at most a third of that, with a livelier, more natural rise and fall"):
# two long swells instead of five snaps; every singer breathes on a ~6-beat swing with its own depth, tempo and phase.
OPERA_SWELLS = (204.6, 208.4)
SWELL_UP, SWELL_HOLD, SWELL_DOWN = 0.9, 0.7, 1.9


def _swell(b, lag):
    """0..1: a slow rise that overshoots a little, a held breath, a longer fall"""
    v = 0.0
    for s in OPERA_SWELLS:
        t = b - s - lag
        if 0.0 < t < SWELL_UP + SWELL_HOLD + SWELL_DOWN:
            up = E.smooth(min(1.0, t / SWELL_UP))
            over = 0.12 * math.sin(math.pi * min(1.0, t / (SWELL_UP * 1.6))) if t < SWELL_UP * 1.6 else 0.0
            down = 1 - E.smooth(E.prog(t, SWELL_UP + SWELL_HOLD, SWELL_UP + SWELL_HOLD + SWELL_DOWN))
            v += (up + over) * down
    return v


def _row_wave(b, lag):
    return min(1.0, _swell(b, lag))


# v15 (V6, the user: "送别剧院小机器人们的拉小提琴节奏感不对，动作本身的也太快没有舒缓感"): v14 drew one stroke every beat
# (out in 11 frames, back in 5.5) - fast and mechanical against a legato line. Now the bows follow the singing: a change
# of bow on the phrase ends and the stressed words of lines 31-32 (lyrics.json: 205.5 line end; 207.0 / 208.5 / 209.5 /
# 211.0 words), strokes of 1-1.5 beats with a sine ease and a short stillness at each change, the wings drawn out on the
# down-bow and brought back on the up-bow (never fully shut in between). GPT-G4: the last stroke starts on the held word
# at 211 and is the long one; the rows close one after another from the front (nearest the lift) as the car rises away.
BOW_EDGES = (204.0, 205.5, 207.0, 208.5, 209.5, 211.0, 212.35)
BOW_LEVELS = (0.0, 1.0, 0.3, 1.0, 0.35, 1.0, 0.0)
BOW_CHANGE = 0.12            # beats of stillness at a change of bow
BOW_ROW_LAG = 0.08           # the last stroke ends this much later per platform behind the first


def _bow_stroke(b, offset, row=0):
    """0..1: how far the wings are drawn out (the bow's travel). offset: this section's delay (beats), row: platform"""
    t = b - offset
    edges = BOW_EDGES[:-1] + (BOW_EDGES[-1] + BOW_ROW_LAG * row,)
    if t <= edges[0] or t >= edges[-1]:
        return 0.0
    for e0, e1, v0, v1 in zip(edges, edges[1:], BOW_LEVELS, BOW_LEVELS[1:]):
        if t < e1:
            u = E.prog(t, e0 + BOW_CHANGE / 2, e1 - BOW_CHANGE / 2)
            return v0 + (v1 - v0) * (0.5 - 0.5 * math.cos(math.pi * u))
    return 0.0


def _deploy_poses(model):
    """{bone: (closed, open)} location vectors of the wings, guns and antenna, read from the game's own @deploy (its first
    and last frame) - the sentry and the defective rig use different rest conventions"""
    from .. import p2
    ac = p2._load(model)['actions']['@deploy']
    try:
        fcs = list(ac.fcurves)
    except Exception:
        fcs = [fc for layer in ac.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    f0, f1 = ac.frame_range
    out = {}
    for fc in fcs:
        if not fc.data_path.endswith('.location') or '"' not in fc.data_path:
            continue
        bone = fc.data_path.split('"')[1]
        if not any(k in bone for k in ('Wing', 'Gun', 'antenna')):
            continue
        c, o = out.setdefault(bone, (Vector((0, 0, 0)), Vector((0, 0, 0))))
        c[fc.array_index] = fc.evaluate(f0)
        o[fc.array_index] = fc.evaluate(f1)
    return out


def _drive_bow(arm, model, offset, row):
    """key the wings / guns / antenna from _bow_stroke: the wings travel with the bow, the guns ride out a little ahead
    of them (as in the game's deploy, where they are home by two thirds of the way) and come back with them"""
    for bone, (c, o) in _deploy_poses(model).items():
        pb = arm.pose.bones.get(bone)
        if pb is None:
            continue
        lead = 1.25 if 'Gun' in bone else 1.0

        def loc(b, c=c, o=o, lead=lead):
            s = _bow_stroke(b, offset, row)
            s = E.smooth(min(1.0, s * lead)) if lead > 1 else s
            return tuple(c + (o - c) * s)
        A.set_seg(arm, f'pose.bones["{bone}"].location', 203.6, 213.4, loc, init=tuple(c))


def _choir_wave(ob, at, yaw, jitter, offset=0.5, row=0):
    d = (Vector(at[:2]) - OPERA_PD).length
    lag = d / WAVE_SPEED + jitter
    h = math.sin(at[0] * 12.9898 + at[1] * 78.233) * 43758.5453
    r1 = h - math.floor(h)
    h2 = math.sin(at[0] * 39.346 + at[1] * 11.135) * 24634.6345
    r2 = h2 - math.floor(h2)
    amp = 0.6 + 0.8 * r1                     # some barely move, some throw themselves into it
    per = 5.4 + 1.6 * r2                     # beats per swing
    ph = 2 * math.pi * r1 * 0.35

    def rot(b):
        t = b - lag
        sway = math.sin(2 * math.pi * t / per + ph) + 0.28 * math.sin(2 * math.pi * t / (per * 0.47) + ph * 3.0)
        bow = _swell(b, lag)
        if M.ART:          # the body goes with the bow: a lean into each stroke, back on the return (on its section's half-beat)
            stroke = _bow_stroke(b, offset, row)
            bow = 0.45 * bow + 0.55 * stroke
            sway = 0.5 * sway + 0.8 * (stroke - 0.5)
        follow = E.smooth(E.prog(b, 211.2, 212.4))
        target_yaw = math.atan2(AX.x - at[0], -(AX.y - at[1]))
        return ((0.10 * bow + 0.022 * math.sin(2 * math.pi * t / (per * 1.9) + 1.0)) * amp,
                0.045 * sway * amp, yaw + follow * (target_yaw - yaw) + 0.06 * sway * amp)

    def loc(b):
        t = b - lag
        bob = 0.02 * (0.5 + 0.5 * math.sin(2 * math.pi * t / (per * 0.5) + ph)) + 0.06 * _swell(b, lag)
        return (at[0], at[1], at[2] + bob * amp)
    A.set_seg(ob, 'rotation_euler', 204.0, 212.9, rot)
    A.set_seg(ob, 'location', 204.0, 212.9, loc)


def _opera_proto(name, lag, height, distance, defective, offset, row=0):
    """Share a real deployed/retracted rig among nearby singers with the same wave delay."""
    from .. import tb
    def build():
        t = P.turret(name + '_t', defective=defective)
        for ob in [t['light']] + [o for o in t['root'].children_recursive if 'laser' in o.name]:
            bpy.data.objects.remove(ob, do_unlink=True)
        t['eye'].scale = (1.8, 0.9, 1.8)
        A.set_seg(t['body'], 'rotation_euler', 211.5, 212.9,
                  lambda b: (-E.smooth(E.prog(b, 211.5, 212.2))
                             * math.atan2(car_z(b) + 1.3 - (height + 0.7), distance), 0, 0))
        model = 'turret_defective' if defective else 'turret'
        clips = []
        if M.ART:
            # v15 (V6): the wings are keyed from _bow_stroke (slow, phrase-aligned bows) instead of v13/v14's clip
            # per beat; only the idle base stays on the NLA stack
            pass
        else:
            for beat in OPERA_SWELLS:
                clips.extend(((beat + lag, '@deploy', 0), (beat + lag + SWELL_UP + SWELL_HOLD, '@retract', 0)))
        strips = P.nla_clips(t['arm'], model, clips, base='@idle')
        # A one-frame idle repeated from frame zero ends before the opera; move it to this set.
        strips[0].frame_end = tb.fr(220)
        strips[0].frame_start = tb.fr(200)
        strips[0].repeat = 400.0
        for strip in strips[1:]:
            ln_ = max(1.0, strip.action_frame_end - strip.action_frame_start)
            strip.scale = ((11.0 if 'deploy' in strip.action.name else 5.5) if M.ART else 0.3 * ln_) / ln_          # v13: a draw of 11 frames, a return of 5.5
            strip.use_auto_blend = False
            strip.blend_in = strip.blend_out = 2
        if M.ART:
            _drive_bow(t['arm'], model, offset, row)
    return P.proto(name, build)


def _variant_aim(root, arm, bone, at):
    """Use the original model's head joint without tilting its feet."""
    target = geo.empty(root.name + '_aim', parent=root)
    P._drive(arm, bone, target, 'X', 'X', (-math.pi, math.pi), (-math.pi, math.pi))
    if bone == 'Aim_UD':
        # The exposed variants' eye bones are siblings of Aim_UD, not its children.
        for eye in ('eyeball_bone', 'eyeball_light'):
            P._drive(arm, eye, target, 'X', 'X', (-math.pi, math.pi), (-math.pi, math.pi))
    distance = math.hypot(AX.x - at[0], AX.y - at[1])
    A.set_seg(target, 'rotation_euler', 211.5, 212.9,
              lambda b: (-E.smooth(E.prog(b, 211.5, 212.2))
                         * math.atan2(car_z(b) + 1.3 - (at[2] + 0.7), distance), 0, 0))


def _amphitheatre(S):
    """v10 (G7, the user: "in the game there are several kinds of turrets here, not one; the layout differs a lot from
    the game"). Rebuilt after the game's own ending film (portal2/media/sp_30_a4_finale5.bik; frames in
    records/codex_v10/ref_finale5): a dark hall of straight stepped platforms facing the lift, a cyan strip along every
    platform's front edge, the choir standing loosely on them (sentries, some defective ones), lit display cases with
    turrets silhouetted inside (one of boxed retail turrets), the Prima Donna - the game's own model - on a raised podium
    in front under a cone of light, the Animal King high at the back in a lit glass booth, cyan bars slanting down the
    right-hand wall. v6-v9 had eight curved tiers wrapped round the shaft."""
    from .. import p2
    VIS = (204.0, 212.9)
    rnd = random.Random(25)
    riser = M.panel_grid('opera_riser', tile=1.2, seam=0.03, base=(0.03, 0.032, 0.036), seam_col=(0.006, 0.006, 0.008), rough=0.4, metal=0.4, vary=0.2)
    edge = M.emit('opera_edge', (0.62, 0.95, 1.0), 3.2)
    dark = M.panel_grid('opera_wall', tile=3.0, seam=0.05, base=(0.02, 0.021, 0.025), seam_col=(0.004, 0.004, 0.005), rough=0.4, metal=0.4, vary=0.3)
    base = CH - 1.0                                         # the front floor
    X0, DEP, RISE, NP = AX.x - 6.6, 2.5, 1.2, 7
    plats = []
    row_receivers = []
    for k in range(NP):
        xf = X0 - DEP * k
        half = 9.0 + 1.3 * k
        ztop = base + 0.6 + RISE * k
        _vis_all(geo.box(f'opera_plat{k}', (DEP, 2 * half, ztop - base + 0.6), (xf - DEP / 2, AX.y, (ztop + base - 0.6) / 2), mat=riser), VIS)
        row_edge = M.emit(f'opera_edge_row{k}', (0.62, 0.95, 1.0), 2.0)
        row_lag = (Vector((xf - 1.3, AX.y)) - OPERA_PD).length / WAVE_SPEED
        A.set_seg(row_edge.node_tree, M.socket_path('EM', 'Strength'), 204, 212.9,
                  lambda b, lag=row_lag: 0.60 + 1.25 * _row_wave(b, lag), init=0.60)
        _vis_all(geo.box(f'opera_edge{k}', (0.06, 2 * half, 0.07), (xf - 0.03, AX.y, ztop - 0.035), mat=row_edge), VIS)
        # B2: the wave lights real white shells, only on this tier, without filling the hall.
        recv = bpy.data.collections.new(f'opera_row{k}_receivers')
        row_receivers.append(recv)
        lamp = geo.light(f'opera_row{k}_wave', 'AREA', (xf + 0.1, AX.y, ztop + 0.18),
                         geo.axes_rot((0, 1, 0), (0.6, 0, 0.8)), energy=0,
                         color=(0.62, 0.88, 1.0), size=2 * half, size_y=0.12, spread=65)
        lamp.light_linking.receiver_collection = recv
        lamp.data.volume_factor = 0.0
        A.set_seg(lamp.data, 'energy', 204, 212.9,
                  lambda b, lag=row_lag: 1700 * _row_wave(b, lag), init=0.0)
        _vis_all(lamp, VIS)
        plats.append((xf, half, ztop))
    xb = X0 - DEP * NP
    hw = 9.0 + 1.3 * NP + 1.5
    top = CH + 18.8
    x_in = AX.x - R_T - 0.3
    _vis_all(geo.box('opera_floor', (x_in - X0, 2 * hw, 0.6), ((X0 + x_in) / 2, AX.y, base - 0.3), mat=riser), VIS)
    _vis_all(geo.box('opera_back', (0.6, 2 * hw, top - base + 0.6), (xb - 0.3, AX.y, (top + base - 0.6) / 2), mat=dark), VIS)
    _vis_all(geo.box('opera_ceil', (X0 - xb + 8, 2 * hw, 0.6), ((X0 + xb) / 2 + 2, AX.y, top), mat=dark), VIS)
    for sy in (-1, 1):
        _vis_all(geo.box(f'opera_side{sy}', (X0 - xb + 6, 0.6, top - base + 0.6), ((X0 + xb) / 2 + 1, AX.y + sy * hw, (top + base - 0.6) / 2), mat=dark), VIS)

    def face_lift(x, y):
        return math.atan2(AX.x - x, -(AX.y - y))                 # our turrets face -Y; this turns them to the lift
    # the choir: two loose rows on every platform
    # Shared rigs are grouped by row and distance; the body sway remains per singer.
    protos = {}
    cases = [(1, -7.6), (2, 8.6), (4, -11.0), (5, 12.2)]          # (platform, y) of the lit display cases
    pd = Vector((X0 + 1.9, AX.y, base))                         # the Prima Donna's podium, in front of the first platform
    n = 0
    for k, (xf, half, ztop) in enumerate(plats):
        for row, dx in enumerate((0.75, 1.85)):
            y = AX.y - half + 0.6 + rnd.uniform(0, 0.4)
            while y < AX.y + half - 0.5:
                x = xf - dx + rnd.uniform(-0.18, 0.18)
                busy = any(kk == k and abs(y - (AX.y + cy)) < 1.9 for kk, cy in cases) or (k == 0 and abs(y - AX.y) < 1.8)
                if not busy and rnd.random() > 0.08:
                    defective = rnd.random() < 0.08
                    if not defective:
                        rnd.randrange(5)  # preserve the existing crowd placement's random sequence
                    lag = (Vector((xf - 1.3, AX.y)) - OPERA_PD).length / WAVE_SPEED
                    bucket = k
                    key = (k, bucket, defective)
                    if key not in protos:
                        protos[key] = _opera_proto(f'opera_proto_{k}_{bucket}_{int(defective)}', lag, ztop,
                                                   math.hypot(AX.x - x, AX.y - y), defective, 0.5 * (k % 2), row=k)
                        row_receivers[k].children.link(protos[key])
                    coll = protos[key]
                    yaw = face_lift(x, y) + rnd.uniform(-0.12, 0.12)
                    if rnd.random() < 0.06:
                        yaw += rnd.choice((-1, 1)) * rnd.uniform(0.5, 0.9)      # a few turned to a neighbour
                    ob = P.instance(f'opi{n}', coll, (x, y, ztop), (0, 0, yaw), scale=rnd.uniform(0.95, 1.05))
                    row_receivers[k].objects.link(ob)
                    ob['_vis_range'] = VIS
                    _choir_wave(ob, (x, y, ztop), yaw, rnd.uniform(-0.06, 0.06), 0.5 * (k % 2), row=k)
                    n += 1
                y += 0.92 + rnd.uniform(-0.12, 0.2)
    print(f'[s25] opera: {n} turrets on {NP} platforms', flush=True)
    # the lit display cases: a glowing back panel, glass, turrets standing in silhouette (one case of boxed turrets)
    glass = M.glass_coat('opera_case_glass', (0.85, 0.95, 1.0), 0.04, 0.15)
    panel = M.emit('opera_case_light', (0.75, 0.95, 1.0), 0.02)
    for c, (k, cy) in enumerate(cases):
        xf, half, ztop = plats[k]
        cx, yy = xf - 1.3, AX.y + cy
        root = geo.empty(f'opera_case{c}', (cx, yy, ztop), (0, 0, face_lift(cx, yy)))
        geo.box(f'opera_case{c}_back', (3.2, 0.08, 1.7), (0, 0.55, 0.85), mat=panel, parent=root)
        geo.box(f'opera_case{c}_glass', (3.2, 0.03, 1.7), (0, -0.6, 0.85), mat=glass, parent=root)
        geo.box(f'opera_case{c}_top', (3.3, 1.3, 0.08), (0, 0, 1.74), mat=riser, parent=root)
        if c == 2 and p2.available('turret_boxed'):
            for j in range(3):
                p2.copy('turret_boxed', f'opera_case{c}_box{j}', ((j - 1) * 0.95, 0.05, 0.0), (0, 0, rnd.uniform(-0.15, 0.15)), parent=root,
                        scale=1.25)
        else:
            for j in range(3):
                bucket = round((Vector((cx, yy)) - OPERA_PD).length / WAVE_SPEED * 4)
                key = (k, bucket, False)
                if key not in protos:
                    protos[key] = _opera_proto(f'opera_proto_{k}_{bucket}_0', bucket / 4, ztop,
                                               math.hypot(AX.x - cx, AX.y - yy), False, 0.5 * (k % 2), row=k)
                case_t = P.instance(f'opera_case{c}_t{j}', protos[key], ((j - 1) * 0.95, 0.05, 0.0), (0, 0, rnd.uniform(-0.2, 0.2)), parent=root)
                case_yaw = case_t.rotation_euler.z
                A.set_seg(case_t, 'rotation_euler', 211.5, 212.9,
                          lambda b, a=case_yaw: (0, 0, a * (1 - E.smooth(E.prog(b, 211.5, 212.2)))))
        _vis_all(root, VIS)
    # the Prima Donna: the game's own model on a raised podium with a cyan rim, in a cone of light from above
    _vis_all(geo.box('opera_podium', (2.6, 2.6, 1.6), tuple(pd + Vector((0, 0, 0.8))), mat=riser), VIS)
    for i, (sx, sy, lx, ly) in enumerate(((1, 0, 0.05, 2.62), (-1, 0, 0.05, 2.62), (0, 1, 2.62, 0.05), (0, -1, 2.62, 0.05))):
        _vis_all(geo.box(f'opera_podium_rim{i}', (lx, ly, 0.06), tuple(pd + Vector((sx * 1.3, sy * 1.3, 1.6))), mat=edge), VIS)
    yaw_pd = face_lift(pd.x, pd.y)
    if p2.available('turret_prima_donna'):
        prima, _, _ = p2.copy('turret_prima_donna', 'op_prima', tuple(pd + Vector((0, 0, 1.6))), (0, 0, yaw_pd), scale=P.TURRET_SCALE * 1.1)
        def lead(b):
            # The original Prima Donna has only a bind pose. Draw from the
            # planted base; the first desk copies her a quarter beat later.
            stroke = _bow_stroke(b, -0.25)
            watch = E.smooth(E.prog(b, 211.5, 212.3))
            pitch = math.atan2(car_z(b) + 1.3 - (pd.z + 2.5), math.hypot(AX.x - pd.x, AX.y - pd.y))
            return (0.10 * stroke - pitch * watch, -0.075 * stroke,
                    yaw_pd + 0.055 * stroke + 0.018 * math.sin(b * math.pi / 3))
        A.set_seg(prima, 'rotation_euler', 204, 213, lead)
        _vis_all(geo.light('op_prima_eye', 'POINT', tuple(pd + Vector((0, 0, 2.4))), energy=6, color=(1, 0.05, 0.02), radius=0.05), VIS)
    else:
        prima = P.turret('op_prima', tuple(pd + Vector((0, 0, 1.6))), (0, 0, yaw_pd))['root']
        prima.scale = (1.15, 1.15, 1.15)
    _vis_all(prima, VIS)
    # Small pools of sidelight pick out the principal's silhouette and two
    # front desks; the rest of the auditorium is lit by the travelling wave.
    for i, (tier, y, offset) in enumerate(((0, -2.8, 0.0), (1, -4.1, 0.5))):
        xf, half, ztop = plats[tier]
        aim = Vector((xf - 1.0, AX.y + y, ztop + 0.65))
        source = aim + Vector((1.4, -1.9, 3.8))
        key = geo.light(f'op_desk{i}_key', 'SPOT', tuple(source), geo.look_rot(aim - source),
                        energy=110, color=(0.73, 0.85, 1.0), spot=34, blend=0.68, radius=0.22)
        key.data.volume_factor = 0.0
        A.set_seg(key.data, 'energy', 204, 212.9, lambda b, offset=offset: 110 + 175 * _bow_stroke(b, offset), init=110)
        _vis_all(key, VIS)
    spot_at = pd + Vector((2.4, -2.8, 10.0))
    _vis_all(geo.light('opera_prima_spot', 'SPOT', tuple(spot_at), geo.look_rot(pd + Vector((0, 0, 2.2)) - spot_at), energy=2450,
                       color=(1.0, 0.9, 0.78), spot=18, blend=0.64, radius=0.40), VIS)
    _vis_all(FX.shaft('opera_prima_cone', tuple(spot_at), tuple(pd + Vector((0, 0, 1.6))), 0.15, 1.5,
                      mat=FX.shaft_mat('opera_cone_m', (0.85, 0.95, 1.0), 0.16)), VIS)
    # the Animal King: high at the back, in leopard spots and a crown, in a lit glass booth
    xk, zk = xb + 1.6, plats[-1][2] + 2.2
    booth = geo.empty('opera_booth', (xk, AX.y, zk), (0, 0, face_lift(xk, AX.y)))
    geo.box('opera_booth_floor', (4.2, 3.0, 0.3), (0, 0, -0.15), mat=riser, parent=booth)
    geo.box('opera_booth_back', (4.2, 0.1, 4.6), (0, 1.45, 2.3), mat=M.emit('opera_booth_light', (0.9, 0.75, 0.5), 0.02), parent=booth)
    geo.box('opera_booth_glass', (4.2, 0.03, 4.6), (0, -1.5, 2.3), mat=glass, parent=booth)
    geo.box('opera_booth_roof', (4.4, 3.2, 0.2), (0, 0, 4.7), mat=riser, parent=booth)
    _vis_all(geo.box('opera_booth_stand', (3.0, 3.0, zk - base), (xk, AX.y, (zk + base) / 2 - 0.15), mat=dark), VIS)
    king = P.turret('op_king', (0, 0, 0), (0, 0, 0), parent=booth)
    king['root'].scale = (3.0, 3.0, 3.0)
    leo = _leopard()
    for ob in king['root'].children_recursive:
        if ob.type == 'MESH' and ob.data.materials:
            for i, m in enumerate(ob.data.materials):
                if m is not None and ('casing' in m.name or m.name.startswith('turret_white')):
                    ob.data = ob.data.copy()
                    ob.data.materials[i] = leo
    gold = M.pbr('king_gold', (0.95, 0.72, 0.3), rough=0.25, metal=1.0)
    crown = geo.empty('king_crown', (0, 0, 0.62), parent=king['body'])
    geo.torus('king_crown_band', 0.2, 0.035, (0, 0, 0), mat=gold, parent=crown, seg=32, rseg=8)
    for i in range(7):
        a = 2 * math.pi * i / 7
        geo.cyl(f'king_crown_s{i}', 0.04, 0.2, 8, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.1), mat=gold, parent=crown, r2=0.0)
    A.set_seg(king['body'], 'rotation_euler', 204, 213, lambda b: (0.04 * math.sin(2 * math.pi * b / 9)
              - E.smooth(E.prog(b, 211.5, 212.2)) * math.atan2(car_z(b) + 1.3 - (zk + 2.1), AX.x - xk),
              0, 0.05 * math.sin(2 * math.pi * b / 8)))
    A.set_seg(king['light'].data, 'energy', 204, 213, lambda b: 40.0, init=40.0)
    geo.light('opera_booth_lamp', 'AREA', (0, -0.4, 4.4), (0, 0, 0), energy=0, color=(1.0, 0.85, 0.6), size=3.0, parent=booth)
    _vis_all(booth, VIS)
    # cyan bars slanting down the right-hand wall, as in the film
    for i in range(3):
        bar = geo.box(f'opera_slant{i}', (6.5, 0.12, 0.16), (X0 - 3.0 - 4.5 * i, AX.y - hw + 0.4, CH + 10.5 + 1.2 * i), (0, math.radians(-28), 0), edge)
        _vis_all(bar, VIS)
    # Frankenturrets in the aisles at the ends of the platforms
    for i, (k, sy) in enumerate(((0, 1), (1, 1), (1, -1))):
        xf, half, ztop = plats[k]
        obj, arm, _ = p2.copy('frankenturret', f'opera_franken{i}', (xf - 0.3, AX.y + sy * (half - 0.4), ztop),
                            (0, 0, face_lift(xf, AX.y + sy * half)), scale=P.TURRET_SCALE)
        _choir_wave(obj, tuple(obj.location), obj.rotation_euler.z, 0.37 * i)
        _variant_aim(obj, arm, 'ft_head_export', tuple(obj.location))
        for mesh in obj.children_recursive:
            if mesh.type == 'MESH':
                row_receivers[k].objects.link(mesh)
        _vis_all(obj, VIS)
    for i, model in enumerate(('turret_skeleton', 'turret_backwards')):
        k = i
        xf, half, ztop = plats[k]
        y = AX.y + half - 0.5
        obj, arm, _ = p2.copy(model, f'opera_variant{i}', (xf - 1.3, y, ztop),
                            (0, 0, face_lift(xf, y)), scale=P.TURRET_SCALE)
        _choir_wave(obj, tuple(obj.location), obj.rotation_euler.z, 0.0)
        _variant_aim(obj, arm, 'Aim_UD', tuple(obj.location))
        for mesh in obj.children_recursive:
            if mesh.type == 'MESH':
                row_receivers[k].objects.link(mesh)
        _vis_all(obj, VIS)
    # the house lights: cold and low, so the eyes and the edges carry it; two faint beams sweep the haze
    _vis_all(geo.light('opera_fill', 'AREA', (X0 - 8, AX.y, CH + 16.5), (0, 0, 0), energy=0, color=(0.55, 0.75, 1.0), size=18, shadow=False), VIS)
    _vis_all(geo.light('opera_front', 'AREA', (AX.x + 2, AX.y, CH + 4), geo.look_rot(Vector((-1, 0, 0.1))), energy=0, color=(0.8, 0.9, 1.0), size=8,
                       shadow=False), VIS)
    for i, (dy, ph) in enumerate(((-9.0, 0.0), (9.0, 0.5))):
        piv = geo.empty(f'opera_beam{i}', (X0 - 10, AX.y + dy, CH + 17.5))
        geo.light(f'opera_beam{i}_l', 'SPOT', (0, 0, 0), (0, 0, 0), energy=0, color=(0.7, 0.9, 1.0), spot=12, blend=0.5, radius=0.3, parent=piv)
        FX.shaft(f'opera_beam{i}_s', (0, 0, 0), (0, 0, -20), 0.15, 2.0, mat=FX.shaft_mat(f'opera_beam{i}_m', (0.7, 0.9, 1.0), 0.0), parent=piv)
        A.set_seg(piv, 'rotation_euler', 204, 212.9, lambda b, ph=ph: (0.25 * math.sin(2 * math.pi * (b / 6 + ph)), -0.35, 0))
        _vis_all(piv, VIS)
    _vis_all(geo.box('opera_haze', (X0 - xb + 8, 2 * hw, 22), ((X0 + xb) / 2 + 2, AX.y, CH + 8), mat=M.volume('opera_haze', (0.7, 0.85, 1.0), 0.003, 0.5)), VIS)


def _vis_all(ob, rng):
    for o in [ob] + list(ob.children_recursive):
        o['_vis_range'] = rng
    return ob


def _passing(S):
    """the facility slides past on the way up: cube tubes crossing the shaft, things left on the floors, and one question
    chalked on the wall."""
    blk = M.black_metal()
    glass = M.glass_coat('asc_cube_tube', (0.92, 0.97, 1.0), 0.04, 0.35)
    cube_me = FX.cube_mesh('asc_cube', 1.0)
    for i, (z, a0, off, sp) in enumerate(((36.0, 0.5, 7.5, 9.0), (70.0, 2.2, -8.5, -11.0), (118.0, 4.1, 6.5, 10.0), (134.0, 1.2, -9.0, -9.0))):
        if abs(z - CHOIR_Z) < 14 or z > Z_TOP - 6:
            continue
        d = Vector((math.cos(a0), math.sin(a0), 0))
        nrm = Vector((-d.y, d.x, 0))
        c = Vector((AX.x, AX.y, z)) + nrm * off
        half = math.sqrt(14.0 ** 2 - off ** 2)
        pts = [tuple(c - d * half), tuple(c + d * half)]
        geo.curve_tube(f'asc_ctube{i}', pts, radius=0.95, mat=glass, res=12)
        FX.stream(f'asc_ctube{i}_c', pts, 5, 200.8, 215.6, speed=sp, mesh=cube_me, spin=0.9, jitter=0.6, seed=i)
    # things left on the floors (slabs at z = 10 + 13 i)
    fig = M.emit('asc_standee', (0.9, 0.92, 1.0), 1.5)
    k = 0
    for i in range(10):
        z = 10 + i * 13.0
        if abs(z - CHOIR_Z) < 12 or z > Z_TOP - 6:
            continue
        top = z + 0.4
        a = 0.6 + 2.1 * i
        p = Vector((AX.x + 6.5 * math.cos(a), AX.y + 6.5 * math.sin(a), top))
        kind = k % 3
        geo.light(f'asc_fl{i}', 'POINT', tuple(p + Vector((0, 0, 1.9))), energy=420, color=(1.0, 0.78, 0.5), radius=0.4, shadow=False)
        if kind == 0:
            for j, (dx, dz) in enumerate(((0, 0.36), (0.8, 0.36), (0.4, 1.08))):
                P.storage_cube(f'asc_fc{i}_{j}', 0.72, companion=(j == 2 and i % 2 == 0), loc=tuple(p + Vector((dx, 0, dz))), rot=(0, 0, 0.3 * j))
        elif kind == 1:
            for j in range(4):
                q = p + Vector((-math.sin(a) * (j - 1.5) * 0.9, math.cos(a) * (j - 1.5) * 0.9, 0))
                P.pictogram(f'asc_st{i}_{j}', 'caroline' if j == 1 else 'chell', 1.7, fig, tuple(q), (math.radians(90), 0, a + math.pi / 2), depth=0.03)
        else:
            tu = P.turret(f'asc_ft{i}', tuple(p), (0, 0, a + math.pi / 2), laser_len=6.0)
            tu['laser_root'].scale = (1, 5.0, 1)
        k += 1
    # the question on the wall, passed once on the way up (the camera looks across the tube toward it)
    th = math.radians(135)
    zc = car_z(204.9) + 2.4
    r = Vector((math.cos(th), math.sin(th), 0))
    DD.place('w_letgo', tuple(Vector((AX.x, AX.y, zc)) + r * 13.0), geo.axes_rot((r.y, -r.x, 0), (0, 0, 1)), 1.1, b=203.4, dur=1.6,
             color=DD.CHALK, glow=3.0, density=1.6)
