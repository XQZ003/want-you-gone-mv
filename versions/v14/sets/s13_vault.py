"""S13 (beats 108 .. 117.4): the Relaxation Vault, years later.

v5 replaces the abstract green countdown hall (the user could not place it in the game). The motel room has been rammed
into the wall of the very first test chamber: the glass Relaxation Vault of Portal - stasis pod, toilet, the radio on
its little table - now a ruin, panels hanging off their arms, vines down through a hole in the roof, a shaft of
daylight. On the far wall the vault's timer is still running: it counts down through the line (two ticks per beat) and
reaches 00:00 on beat 116, and the portal opens under it exactly as it does at the start of the game. The fluorescent
tubes die one per word. The camera comes down out of the room, passes along the glass, and goes through the portal -
and comes out of the next chamber's ceiling looking straight down (the next set is rotated, not the camera).
Local: origin = the room's front opening, +Y into the chamber, floor at z = -9.
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

FLOOR = -9.0
CEIL = 5.0
HWX = 11.0
Y_FAR = 30.2
V = Vector((1.0, 15.5, FLOOR + 0.6))        # top centre of the vault's platform
PORTAL = Vector((0.0, Y_FAR, -6.6))
B_ZERO = 116.0
SEGS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
        '8': 'abcdefg', '9': 'abcdfg'}


def build(origin):
    S = stage.Set('S13_vault', 108.05, 117.4, origin, margin=0.2)      # appears on the frame the room's front wall lets go
    with S:
        _shell(S)
        _vault(S)
        _green(S)
        _timer(S)
        _tubes(S)
        _cam(S)
        # the next chamber hangs "below" the portal: its -Z is our +Y, its +Y is our +Z
        S.set_exit(tuple(PORTAL), geo.axes_rot((1, 0, 0), (0, 0, 1)))
    return S


def _blobs(name, items, mat, sub=1):
    """one mesh of many squashed spheres (leaves, moss): items = (centre, (sx, sy, sz), euler)"""
    bm = bmesh.new()
    for c, s, r in items:
        m = Matrix.Translation(Vector(c)) @ Euler(r).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=m)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return geo.obj(name, me, mat=mat)


def _shell(S):
    rnd = random.Random(1300)
    white = M.panel_grid('ruin_white', tile=2.0, seam=0.05, base=(0.62, 0.64, 0.58), seam_col=(0.03, 0.035, 0.03), rough=0.6, vary=0.3)
    dark = M.panel_grid('ruin_dark', tile=2.0, seam=0.05, base=(0.07, 0.075, 0.07), seam_col=(0.006, 0.007, 0.006), rough=0.5, metal=0.3, vary=0.4)
    geo.box('ruin_floor', (2 * HWX + 1, 34, 0.5), (0, 14.5, FLOOR - 0.25), mat=white)
    for s in (-1, 1):
        geo.box(f'ruin_side{s}', (0.5, 34, CEIL - FLOOR + 1), (s * (HWX + 0.25), 14.5, (CEIL + FLOOR) / 2), mat=white if s < 0 else dark)
    near = geo.box('ruin_near', (2 * HWX + 1, 0.5, CEIL - FLOOR + 1), (0, -1.3, (CEIL + FLOOR) / 2), mat=dark)
    near['_vis_range'] = (110.2, 117.6)                     # only once we are out of the room and never look back
    # far wall with the portal; ceiling with the hole the daylight comes through
    S.wall = P.wall_with_hole('ruin_far', 2 * HWX + 1, CEIL - FLOOR + 1, 1.1, 1.9, PORTAL.x, PORTAL.z - (CEIL + FLOOR) / 2, depth=0.5, mat=white,
                              loc=(0, Y_FAR + 0.25, (CEIL + FLOOR) / 2), rot=(math.radians(90), 0, 0))
    ceil = P.wall_with_hole('ruin_ceil', 2 * HWX + 1, 34, 3.4, 2.6, 2.5, 1.5, depth=0.5, mat=dark, loc=(0, 14.5, CEIL + 0.25))
    ceil.data.shape_keys.key_blocks['open'].value = 1.0
    # panels hanging off their arms, fallen panels under the hole
    blk = M.black_metal()
    for i in range(34):
        side = rnd.choice((-1, 1))
        if rnd.random() < 0.7:
            p = Vector((side * (HWX - rnd.uniform(0.3, 1.3)), rnd.uniform(1, 29), rnd.uniform(FLOOR + 1.5, CEIL - 1)))
            rot = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.7, 0.7), rnd.uniform(-0.3, 0.3))
            geo.cyl(f'ruin_arm{i}', 0.07, 1.6, 8, tuple(p + Vector((side * 0.8, 0, 0))), (0, math.radians(90), 0), blk)
            geo.box(f'ruin_pan{i}', (0.16, 1.95, 1.95), tuple(p), rot, mat=white, bev=0.02, seg=1)
        else:
            p = Vector((2.5 + rnd.uniform(-5, 5), 16 + rnd.uniform(-7, 6), FLOOR + rnd.uniform(0.08, 0.5)))
            if (p.xy - V.xy).length < 4.6:
                continue
            geo.box(f'ruin_fall{i}', (1.95, 1.95, 0.16), tuple(p), (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.25, 0.25), rnd.uniform(0, 3)), mat=white, bev=0.02, seg=1)
    # a sheet of standing water
    geo.plane('ruin_water', 13, 17, (-4.0, 13, FLOOR + 0.03), mat=M.pbr('ruin_water', (0.012, 0.02, 0.018), rough=0.04, spec=1.0, coat=1.0))
    # daylight through the roof: a warm spot, a visible shaft, dust in it
    hole = Vector((2.5, 16.0, CEIL + 0.5))
    src = hole + Vector((2.5, -3.0, 14.0))
    aim = V + Vector((-0.4, 0.3, 0.4))
    geo.light('ruin_sun', 'SPOT', tuple(src), geo.look_rot(aim - src), energy=2.6e5 if M.ART else 8.0e4, color=(1.0, 0.9, 0.7), spot=22, blend=0.35, radius=0.4)
    FX.shaft('ruin_shaft', tuple(hole), tuple(aim + (aim - hole).normalized() * 1.0), r0=2.0, r1=3.6, color=(1.0, 0.9, 0.7), strength=0.3)
    FX.dust('ruin_motes', (7, 7, 13), 420, tuple((hole + aim) / 2), radius=0.006, drift=(0.02, 0.0, -0.04), swirl=0.3, seed=5,
            mat=FX.dust_mat('ruin_dust', (1.0, 0.92, 0.75), 1.0), vis=(108.0, 117.6))
    geo.light('ruin_sky', 'AREA', (0, 14, CEIL - 0.4), (0, 0, 0), energy=900 if M.ART else 2600, color=(0.6, 0.8, 0.75), size=18, shadow=False)
    geo.box('ruin_haze', (2 * HWX, 31, CEIL - FLOOR), (0, 14.5, (CEIL + FLOOR) / 2), mat=M.volume('haze_ruin', (0.8, 0.95, 0.85), 0.012, 0.6))


def _vault(S):
    """the glass box from the first minute of Portal: platform, glass, pod, toilet, table with the radio"""
    white = M.pbr('vault_white', (0.55, 0.57, 0.53), rough=0.45, coat=0.3, noise_color=0.3, noise_scale=5)
    blk = M.black_metal()
    glass = M.glass_coat('vault_glass', tint=(0.85, 0.97, 0.92), rough=0.05, blend=0.16)
    root = geo.empty('vault', tuple(V))
    geo.box('vault_base', (6.4, 6.4, 0.6), (0, 0, -0.3), mat=white, bev=0.12, seg=3, parent=root)
    # the roof is gone (only its frame is left), so the daylight falls straight into the box
    for i, (c, sz) in enumerate((((0, -2.6, 3.0), (5.36, 0.16, 0.16)), ((0, 2.6, 3.0), (5.36, 0.16, 0.16)), ((-2.6, 0, 3.0), (0.16, 5.36, 0.16)),
                                 ((2.6, 0, 3.0), (0.16, 5.36, 0.16)))):
        geo.box(f'vault_top{i}', sz, c, mat=blk, bev=0.02, parent=root)
    geo.box('vault_roof_bit', (2.4, 2.2, 0.12), (1.5, 1.5, 3.0), (0.0, 0.0, 0.0), mat=white, bev=0.04, seg=2, parent=root)
    hw = 2.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            geo.box(f'vault_post{sx}{sy}', (0.16, 0.16, 2.95), (sx * hw, sy * hw, 1.47), mat=blk, bev=0.02, parent=root)
    for i, (c, s) in enumerate((((-hw, 0, 1.47), (0.04, 2 * hw, 2.9)), ((hw, 0, 1.47), (0.04, 2 * hw, 2.9)), ((0, hw, 1.47), (2 * hw, 0.04, 2.9)),
                                ((-1.3, -hw, 1.47), (hw, 0.04, 2.9)))):                    # the fourth side is half open: the door gap
        geo.box(f'vault_glass{i}', s, c, mat=glass, parent=root)
    lamp_m = M.emit('vault_lamp', (0.8, 1.0, 0.95), 2.5)
    geo.box('vault_lamp', (1.8, 0.2, 0.04), (1.5, 1.5, 2.92), mat=lamp_m, parent=root)
    FX.key_emit(lamp_m, 108.0, 117.6, lambda b: 2.5 * (0.55 + 0.45 * (math.sin(b * 23.0) > -0.6)))
    geo.light('vault_in', 'POINT', (0, 0, 2.4), energy=200, color=(0.8, 1.0, 0.95), radius=0.5, parent=root, shadow=False)
    # stasis pod: a white shell, a mattress, a glass lid standing open
    pod = geo.empty('pod', (-0.9, 0.9, 0.0), (0, 0, math.radians(18)), parent=root)
    P.half_ellipsoid('pod_shell', 0.55, 1.25, 0.42, 1, white, pod, loc=(0, 0, 0.45)).rotation_euler = (0, math.radians(90), 0)
    geo.box('pod_matt', (0.8, 2.0, 0.12), (0, 0, 0.5), mat=M.pbr('pod_matt', (0.5, 0.55, 0.5), rough=0.9), bev=0.05, seg=3, parent=pod)
    geo.box('pod_pillow', (0.55, 0.35, 0.1), (0, 0.72, 0.6), mat=M.pbr('pod_pillow', (0.75, 0.76, 0.7), rough=0.9), bev=0.045, seg=3, parent=pod)
    lid = geo.empty('pod_lid', (-0.5, 0, 0.5), (0, math.radians(-62), 0), parent=pod)
    P.half_ellipsoid('pod_lid_g', 0.5, 1.2, 0.5, 1, glass, lid, loc=(0.5, 0, 0)).rotation_euler = (0, math.radians(-90), 0)
    geo.cyl('pod_leg', 0.2, 0.45, 20, (0, 0, 0.22), mat=white, parent=pod)
    # toilet
    geo.cyl('toilet', 0.3, 0.42, 28, (1.75, 1.7, 0.21), mat=white, bev=0.04, parent=root)
    geo.torus('toilet_seat', 0.25, 0.045, (1.75, 1.7, 0.44), (0, 0, 0), white, seg=32, rseg=8, parent=root)
    geo.cyl('toilet_lid', 0.29, 0.03, 28, (1.75, 2.02, 0.72), (math.radians(80), 0, 0), mat=white, parent=root)
    # the table with the radio, the mug and the clipboard
    geo.cyl('table_post', 0.05, 0.62, 12, (1.5, -1.2, 0.31), mat=blk, parent=root)
    geo.cyl('table_top', 0.42, 0.04, 32, (1.5, -1.2, 0.64), mat=white, parent=root)
    geo.box('radio', (0.34, 0.13, 0.2), (1.45, -1.18, 0.77), (0, 0, 0.5), mat=M.pbr('radio_body', (0.1, 0.09, 0.08), rough=0.4), bev=0.02, seg=2, parent=root)
    geo.cyl('radio_spk', 0.07, 0.01, 20, (1.38, -1.27, 0.78), (math.radians(90), 0, 0.5), mat=M.pbr('radio_spk', (0.3, 0.3, 0.3), rough=0.6, metal=0.8), parent=root)
    led = M.emit('radio_led', (1.0, 0.1, 0.05), 12.0)
    geo.sphere('radio_led', 0.012, (1.55, -1.2, 0.83), led, 8, 6, parent=root)
    FX.key_emit(led, 108.0, 117.6, lambda b: 4.0 + 16.0 * E.pulse(b, math.floor(b * 2) / 2, 0.02, 0.25))
    geo.cyl('radio_ant', 0.004, 0.3, 6, (1.6, -1.1, 1.0), (0.2, 0.3, 0), mat=blk, parent=root)
    geo.cyl('mug', 0.04, 0.09, 16, (1.72, -1.3, 0.7), mat=white, parent=root)
    geo.box('clipboard', (0.2, 0.28, 0.012), (1.3, -1.42, 0.667), (0, 0, 0.9), mat=M.pbr('clip', (0.3, 0.2, 0.1), rough=0.6), parent=root)
    # the radio is still playing: three rings of sound, drawn on and rubbed out, over and over
    for i in range(7):
        b0 = 109.0 + i
        DD.place('radio_rings', (1.45, -1.25, 1.2), geo.axes_rot((0, -1, 0), (0, 0, 1)), 0.5, b=b0, dur=0.5, color=DD.ORANGE, glow=1.6, parent=root,
                 erase=(b0 + 0.55, b0 + 0.95), vis=(b0 - 0.05, b0 + 1.0))
    # someone kept count on the platform; a few words from the man in the walls
    DD.tally(15, tuple(V + Vector((-3.215, -2.3, -0.32))), (0, 1, 0), (0, 0, 1), size=0.3, beats=[110.0 + 0.25 * i for i in range(15)], color=DD.GRAPHITE,
             glow=0.0, dur=0.2)
    DD.place('cube_heart', (-HWX + 0.02, 14.0, FLOOR + 2.2), geo.axes_rot((0, 1, 0), (0, 0, 1)), 1.5, b=110.5, dur=1.5, color=DD.RED, glow=0.2, density=2.4)
    DD.place('arrow', (-HWX + 0.02, 20.5, FLOOR + 2.4), geo.axes_rot((0, 1, 0), (0, 0, 1)), 1.0, b=113.0, dur=0.6, color=DD.ORANGE, glow=0.3, density=2.4)
    return root


_SPRIGS = [('tree_small_02', f'tree_small_02_leaves_{k}_LOD0') for k in 'abcd']
_GRASS = ([('grass_medium_01', f'grass_medium_01_{k}_LOD0') for k in ('large_a', 'large_b', 'large_c', 'mid_a', 'mid_b', 'tall_a', 'tall_b', 'tall_c')]
          + [('grass_medium_02', f'grass_medium_02_{k}') for k in 'cde'])
_SHRUBS = [('shrub_03', f'shrub_03_{k}_LOD0') for k in 'abc'] + [('shrub_04', f'shrub_04_{k}_LOD0') for k in 'abcd']
_FLOWERS = [('dandelion_01', f'dandelion_01_{k}_LOD1') for k in 'abc'] + [('celandine_01', f'celandine_01_{k}_LOD0') for k in 'abc']
_GROW0 = 108.1


def _plant(name, kinds, rnd, loc, rot, scale, parent=None, hole=None):
    """one scanned plant; it grows in as we arrive - later the further it is from the hole in the roof the growth came
    through - swelling past its size and settling (round 2, H6/H18)"""
    protos = [c for c in (P.ph_plant(a, o) for a, o in kinds) if c is not None]
    if not protos:
        return None
    ob = P.instance(name, rnd.choice(protos), loc, rot, scale=scale, parent=parent)
    d = (Vector(loc) - hole).length if hole is not None and parent is None else rnd.uniform(0, 8)
    t0 = _GROW0 + 0.11 * d + rnd.uniform(0, 0.35)
    A.set_seg(ob, 'scale', t0 - 0.05, t0 + 1.4, lambda b, t0=t0, sc=scale: (sc * max(0.001, E.antic_spring(b - t0, 0.55, 0.5, 0.0, 0.01)),) * 3 if b > t0 else (0.001,) * 3,
              init=(0.001, 0.001, 0.001))
    return ob


def _lambda(S):
    """A worn ochre stencil on the brick by the countdown, visible as the forward glance settles."""
    root = geo.empty('lambda_mark', (-3.0, Y_FAR - 0.016, -5.0), (math.pi / 2, 0, 0), scale=0.60)
    paint = M.pbr('lambda_paint', (0.74, 0.35, 0.095), rough=0.92, emit=(0.54, 0.23, 0.06), emit_str=0.11)
    nt = paint.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.object = root
    wear = nt.nodes.new('ShaderNodeTexNoise')
    wear.inputs['Scale'].default_value = 42
    wear.inputs['Detail'].default_value = 2.5
    nt.links.new(tc.outputs['Object'], wear.inputs['Vector'])
    mask = nt.nodes.new('ShaderNodeValToRGB')
    mask.color_ramp.elements[0].position = 0.33
    mask.color_ramp.elements[1].position = 0.43
    nt.links.new(wear.outputs['Fac'], mask.inputs['Fac'])
    pigment = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    nt.links.new(mask.outputs['Color'], pigment.inputs['Alpha'])
    paint.surface_render_method = 'DITHERED'
    geo.torus('lambda_ring', 0.27, 0.022, (0, 0, 0), mat=paint, parent=root, seg=48, rseg=6).scale = (1, 1, 0.15)
    geo.box('lambda_leg', (0.045, 0.42, 0.006), (0.02, 0.0, 0), (0, 0, math.radians(24)), paint, parent=root)
    geo.box('lambda_arm', (0.045, 0.22, 0.006), (-0.055, -0.085, 0), (0, 0, math.radians(-30)), paint, parent=root)
    geo.box('lambda_hook', (0.11, 0.04, 0.006), (-0.105, 0.19, 0), (0, 0, math.radians(8)), paint, parent=root)


def _green(S):
    """vines down through the roof and over the glass, ferns and moss on the floor"""
    if M.ART:
        _lambda(S)
    rnd = random.Random(1313)
    vine_m = M.pbr('rvine', (0.07, 0.13, 0.04), rough=0.7)
    leaf_m = M.pbr('rleaf', (0.1, 0.27, 0.06), rough=0.55, sheen=0.3)
    moss_m = M.pbr('rmoss', (0.035, 0.07, 0.025), rough=0.95, noise_color=0.6, noise_scale=45)
    leaves, moss = [], []
    hole = Vector((2.5, 16.0, CEIL))
    for i in range(16):                                         # hanging vines, swaying from where they are rooted
        a = 2 * math.pi * i / 16 + rnd.uniform(-0.2, 0.2)
        top = hole + Vector((3.2 * math.cos(a), 2.5 * math.sin(a), 0.2))
        ln = rnd.uniform(3.5, 10.5)
        piv = geo.empty(f'hv{i}', tuple(top))
        pts = [(0.25 * math.sin(k * 0.9 + i), 0.25 * math.cos(k * 0.7 + i), -ln * k / 9) for k in range(10)]
        geo.curve_tube(f'hv{i}_t', pts, radius=0.03, mat=vine_m, parent=piv, res=6)
        lf = []
        for k in range(2, 10):
            for _ in range(2):
                lf.append(((pts[k][0] + rnd.uniform(-0.2, 0.2), pts[k][1] + rnd.uniform(-0.2, 0.2), pts[k][2] + rnd.uniform(-0.2, 0.2)),
                           (0.2, 0.11, 0.03), (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))))
        if P.ph_plant(*_SPRIGS[0]) is None:
            ob = _blobs(f'hv{i}_l', lf, leaf_m)
            ob.parent = piv
        else:
            for q, (lc, _, rt) in enumerate(lf):
                _plant(f'hv{i}_s{q}', _SPRIGS, rnd, lc, rt, rnd.uniform(1.8, 3.2), parent=piv)
        ph = rnd.uniform(0, 1)
        A.set_seg(piv, 'rotation_euler', 108.0, 117.6, lambda b, ph=ph: (0.05 * math.sin(2 * math.pi * (b / 6 + ph)), 0.04 * math.sin(2 * math.pi * (b / 5 + ph * 2)), 0),
                  init=(0, 0, 0))
    # ivy over the vault
    for i, ctrl in enumerate((
            [(-2.6, -2.6, 0.0), (-2.62, -2.0, 1.2), (-2.62, -0.6, 2.2), (-2.4, 0.5, 3.1), (-1.0, 1.0, 3.3), (0.6, 0.4, 3.3)],
            [(2.6, 2.6, 0.0), (2.62, 1.6, 1.0), (2.62, 0.2, 2.0), (2.2, -1.0, 3.1), (0.8, -1.6, 3.3)],
            [(-2.6, 2.6, 0.0), (-1.6, 2.62, 1.4), (-0.2, 2.62, 2.4), (1.0, 2.4, 3.2), (1.6, 1.0, 3.3)],
            [(3.6, -3.0, -0.6), (3.0, -2.7, 0.2), (2.65, -2.62, 1.6), (2.0, -2.62, 2.8), (0.5, -2.2, 3.3)])):
        pts, _ = P._catmull([tuple(V + Vector(c)) for c in ctrl], [(1, 1)] * len(ctrl), 26)
        geo.curve_tube(f'ivy{i}', [tuple(p) for p in pts], radius=0.028, mat=vine_m, res=6)
        for j in range(1, len(pts), 2):
            for _ in range(2):
                p = Vector(pts[j])
                leaves.append((tuple(p + Vector((rnd.uniform(-0.14, 0.14), rnd.uniform(-0.14, 0.14), rnd.uniform(-0.14, 0.14)))),
                               (0.17, 0.1, 0.03), (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))))
    # ferns: fans of long leaves; moss pads
    for i in range(46):
        c = Vector((rnd.uniform(-HWX + 1, HWX - 1), rnd.uniform(1.5, 29), FLOOR))
        if (c.xy - V.xy).length < 4.3 or abs(c.x - PORTAL.x) < 1.6 and c.y > 24:
            continue
        n = rnd.randint(5, 9)
        s = rnd.uniform(0.5, 1.3)
        for k in range(n):
            a = 2 * math.pi * k / n + rnd.uniform(-0.3, 0.3)
            tilt = rnd.uniform(0.5, 1.0)
            leaves.append((tuple(c + Vector((0.35 * s * math.cos(a), 0.35 * s * math.sin(a), 0.3 * s))), (0.6 * s, 0.1 * s, 0.03), (0, -tilt, a)))
        moss.append((tuple(c + Vector((0, 0, 0.0))), (rnd.uniform(0.6, 1.8), rnd.uniform(0.6, 1.8), 0.035), (0, 0, rnd.uniform(0, 3))))
    for i in range(40):                                         # moss on the walls and the platform
        side = rnd.choice((-1, 1))
        wy, wz = rnd.uniform(1, 29), rnd.uniform(FLOOR + 0.2, FLOOR + 4.5)
        if P.ph_plant(*_SPRIGS[0]) is None:
            moss.append(((side * (HWX - 0.03), wy, wz), (0.05, rnd.uniform(0.5, 1.6), rnd.uniform(0.4, 1.4)), (0, 0, 0)))
        else:                                                   # round 2: growth out of the wall's seams, not flat green discs
            for q in range(5):
                _plant(f'wall{i}_{q}', _SPRIGS if q else _SHRUBS, rnd, (side * (HWX - 0.05), wy + rnd.uniform(-0.6, 0.6), wz + rnd.uniform(-0.5, 0.5)),
                       (rnd.uniform(-0.5, 0.5), -side * rnd.uniform(0.9, 1.5), rnd.uniform(-0.6, 0.6)), rnd.uniform(2.2, 4.0), hole=hole)
    if P.ph_plant(*_SPRIGS[0]) is None:
        _blobs('ruin_leaves', leaves, leaf_m)
    else:
        for q, (lc, sz, rt) in enumerate(leaves):
            if sz[0] > 0.25:                                    # the fern fans: a clump of real grass instead of each blade
                if q % 3 == 0:
                    _plant(f'rl{q}', _GRASS, rnd, (lc[0], lc[1], FLOOR), (0, 0, rt[2]), rnd.uniform(4.0, 7.0), hole=hole)
            else:
                _plant(f'rl{q}', _SPRIGS, rnd, lc, rt, rnd.uniform(1.6, 2.8), hole=hole)
        # the floor: grass in the seams and round the pod, shrubs along the walls and under the hole, weeds in flower
        for q in range(460):
            c = Vector((rnd.uniform(-HWX + 0.4, HWX - 0.4), rnd.uniform(0.8, 29.5), FLOOR))
            if abs(c.x - PORTAL.x) < 1.4 and c.y > 24.5:
                continue
            near_wall = HWX - abs(c.x) < 1.6
            if (c.xy - V.xy).length < 3.0:
                continue
            kinds = _SHRUBS if (near_wall and q % 3 == 0) or (c.xy - hole.xy).length < 3.5 and q % 2 == 0 else (_FLOWERS if q % 7 == 0 else _GRASS)
            sc = rnd.uniform(4.5, 8.0) if kinds is _SHRUBS else (rnd.uniform(2.2, 3.4) if kinds is _FLOWERS else rnd.uniform(3.2, 6.0))
            _plant(f'rg{q}', kinds, rnd, tuple(c), (0, 0, rnd.uniform(0, 6.28)), sc, hole=hole)
    if M.ART:
        from .. import fx as FX_
        FX_.dust('ruin_fall', (6.5, 6.0, CEIL - FLOOR), 260, (hole.x, hole.y, (CEIL + FLOOR) / 2), radius=0.022, drift=(0.03, 0.01, -0.22), swirl=0.9,
                 seed=77, mat=M.pbr('ruin_fall_leaf', (0.2, 0.3, 0.07), rough=0.6))
        FX_.dust('ruin_shaft_dust', (5.0, 5.0, CEIL - FLOOR), 900, (hole.x, hole.y, (CEIL + FLOOR) / 2), radius=0.006, drift=(0.0, 0.0, -0.03), swirl=0.4,
                 seed=78, mat=FX_.dust_mat('ruin_shaft_dustm', (1.0, 0.95, 0.8), 0.6))
    mo = _blobs('ruin_moss', moss, moss_m, sub=3)
    # round 2: the pads are only the damp ground now - a low carpet of real grass grows on each
    _TURF = [('grass_medium_01', f'grass_medium_01_{k}_LOD0') for k in ('small_a', 'small_b', 'mid_c')]
    turf = [c for c in (P.ph_plant(a_, o_) for a_, o_ in _TURF) if c is not None]
    if turf:
        for q, (lc, sz, rt) in enumerate(moss):
            if sz[2] > 0.04:
                continue                                        # (wall pads, when the scanned plants are missing)
            for k in range(int(10 * sz[0] * sz[1]) + 4):
                a_ = rnd.uniform(0, 6.28)
                d_ = math.sqrt(rnd.random())
                P.instance(f'turf{q}_{k}', rnd.choice(turf), (lc[0] + sz[0] * d_ * math.cos(a_), lc[1] + sz[1] * d_ * math.sin(a_), FLOOR + 0.02),
                           (0, 0, rnd.uniform(0, 6.28)), scale=rnd.uniform(1.6, 2.8))
    for poly in mo.data.polygons:
        poly.use_smooth = True


def _digit(name, root, x, w, h, t, seg_m):
    out = {}
    hw, hh = w / 2, h / 2
    specs = {'a': ((0, hh - t / 2), (w - t, t)), 'd': ((0, -hh + t / 2), (w - t, t)), 'g': ((0, 0), (w - t, t)),
             'b': ((hw - t / 2, hh / 2), (t, hh - t)), 'c': ((hw - t / 2, -hh / 2), (t, hh - t)),
             'f': ((-hw + t / 2, hh / 2), (t, hh - t)), 'e': ((-hw + t / 2, -hh / 2), (t, hh - t))}
    for s, ((cx, cz), (sx, sz)) in specs.items():
        ob = geo.box(f'{name}_{s}', (sx, 0.04, sz), (x + cx, -0.03, cz), mat=seg_m, parent=root, bev=t * 0.25, seg=1)
        ob['alpha'] = 1.0
        ob['glow'] = 0.04
        out[s] = ob
    return out


def _timer(S):
    """the vault's countdown (Portal's first room): 00:16 -> 00:00, two ticks per beat, zero on beat 116; then the
    portal opens under it. Beside it the chamber's back-lit sign."""
    seg_m = T.text_emit_mat('seg_red', (1.0, 0.16, 0.06), 9.0)
    root = geo.empty('vtimer', (PORTAL.x, Y_FAR - 0.02, PORTAL.z + 3.3))
    geo.box('vtimer_back', (3.3, 0.16, 1.5), (0, 0.05, 0), mat=M.pbr('vtimer_back', (0.012, 0.012, 0.013), rough=0.25, coat=0.8), parent=root, bev=0.04)
    w, h, t = 0.52, 0.98, 0.11
    xs = [-1.15, -0.52, 0.52, 1.15]
    digits = [_digit(f'vt{i}', root, x, w, h, t, seg_m) for i, x in enumerate(xs)]
    for k, z in enumerate((0.22, -0.22)):
        dot = geo.box(f'vcolon{k}', (t, 0.04, t), (0, -0.03, z), mat=seg_m, parent=root)
        dot['alpha'] = 1.0
        A.set_seg(dot, '["glow"]', 108, 117.6, lambda b: 1.0 if (b % 1.0) < 0.5 else 0.2, init=1.0)

    def value(b):
        return max(0, 16 - int(max(0.0, (b - 108.0)) * 2))

    # The last six relay pairs carry the timer down the wall to the portal jambs.
    # Each contact stays lit after the tick so the room never pulses as a whole.
    rail = M.pbr('vault_relay_mount', (0.06, 0.068, 0.064), rough=0.68, metal=0.3)
    for side in (-1, 1):
        geo.box(f'vault_relay_rail{side}', (0.20, 0.075, 2.28), (side * 1.40, -0.015, -1.85), mat=rail, parent=root)
    for index in range(6):
        start = B_ZERO - 3.0 + index * 0.5
        z = -0.96 - index * 0.36
        contact = M.emit(f'vault_relay_lens{index}', (1.0, 0.26, 0.065), 0.025)
        FX.key_emit(contact, 112.7, 117.6, lambda b, start=start: 0.025 + 1.5 * E.smooth(E.prog(b, start, start + 0.19)))
        for side in (-1, 1):
            geo.box(f'vault_relay{index}_{side}', (0.095, 0.025, 0.24), (side * 1.40, -0.065, z), mat=contact, parent=root, bev=0.01)
    for i, dg in enumerate(digits):
        for s, ob in dg.items():
            def glow(b, i=i, s=s):
                on = s in SEGS[f'00{value(b):02d}'[i]]
                tick = (b - 108.0) * 2 % 1.0
                boost = 1.0 + (1.2 * (1 - tick) if i == 3 else 0.0)
                if b >= B_ZERO:
                    boost = 2.4 if int((b - B_ZERO) * 4) % 2 == 0 else 0.5
                return boost if on else 0.04
            A.set_seg(ob, '["glow"]', 108, 117.6, glow, init=0.04)
    lt = geo.light('vtimer_glow', 'AREA', (0, -1.2, 0), geo.look_rot(Vector((0, -1, -0.3))), energy=160, color=(1.0, 0.16, 0.06), size=3.0, parent=root, shadow=False)
    A.set_seg(lt.data, 'energy', 108, 117.6, lambda b: 160 + 240 * E.pulse(b, math.floor(b * 2) / 2, 0.02, 0.3), init=160.0)
    # the chamber sign
    sign_m = M.emit('vsign', (0.85, 0.93, 0.9), 1.6)
    c = Vector((PORTAL.x - 4.4, Y_FAR - 0.06, PORTAL.z + 0.4))
    geo.box('vsign_bd', (1.7, 0.1, 3.6), tuple(c), mat=sign_m, bev=0.03)
    ink = M.pbr('vsign_ink', (0.02, 0.02, 0.02), rough=0.6)
    st = T.Style('InterDisplay-Black.ttf', 1.15, mat=ink)
    T.make_line('vsign_num', ['00'], st, loc=tuple(c + Vector((0, -0.07, 0.75))), rot=(math.radians(90), 0, 0))
    geo.box('vsign_bar', (1.35, 0.02, 0.05), tuple(c + Vector((0, -0.06, 0.25))), mat=ink)
    for i in range(10):
        geo.box(f'vsign_ic{i}', (0.2, 0.02, 0.2), tuple(c + Vector((-0.54 + 0.27 * (i % 5), -0.06, -0.3 - 0.3 * (i // 5)))),
                mat=ink if i in (0, 3, 6) else M.pbr('vsign_grey', (0.45, 0.47, 0.45), rough=0.6))
    # the portal: it opens when the timer reaches zero
    pr = P.portal('vault_portal', 'orange', 1.1, 1.9, loc=tuple(PORTAL + Vector((0, -0.03, 0))), rot=(math.radians(90), 0, 0))
    P.animate_portal_open(pr, S.wall, B_ZERO)
    FX.burst('vportal_spk', 90, tuple(PORTAL + Vector((0, -0.2, 0))), b=B_ZERO, life=1.4, speed=5.0, spread=1.0, direction=(0, -1, 0.2), gravity=4.0, drag=0.8,
             size=0.035, mat=M.emit('vportal_spark', M.ORANGE_HOT, 60.0), seed=16)


def _tubes(S):
    """fluorescent tubes hanging at odd angles; they go out one per word"""
    rnd = random.Random(1318)
    words, beats = D.words(18)
    spots = [(-6.0, 6.0), (5.5, 9.0), (-7.0, 15.0), (6.5, 20.0), (-4.5, 24.5), (4.0, 26.5), (0.0, 4.0), (-1.5, 21.0)]
    blk = M.black_metal()
    for i, (x, y) in enumerate(spots):
        die = beats[i] if i < len(beats) else 200.0
        m = M.emit(f'ftube{i}', (0.8, 1.0, 0.92), 9.0)
        piv = geo.empty(f'ftube{i}', (x, y, CEIL - 0.9), (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 3)))
        geo.box(f'ftube{i}_h', (2.6, 0.22, 0.1), (0, 0, 0.08), mat=blk, parent=piv)
        geo.cyl(f'ftube{i}_t', 0.045, 2.4, 10, (0, 0, 0), (0, math.radians(90), 0), mat=m, parent=piv)
        for s in (-1, 1):
            geo.cyl(f'ftube{i}_w{s}', 0.008, 1.0, 5, (s * 1.0, 0, 0.55), mat=blk, parent=piv)

        def lvl(b, die=die, i=i):
            if b >= die + 0.22:
                return 0.02
            if b >= die:                                        # one last stutter
                return 9.0 * (1.6 if int((b - die) * 18) % 2 == 0 else 0.1)
            return 9.0 * (0.85 + 0.15 * math.sin(b * 9.0 + i))
        FX.key_emit(m, 108.0, 117.6, lvl)
        lt = geo.light(f'ftube{i}_l', 'POINT', (0, 0, -0.3), energy=220, color=(0.8, 1.0, 0.92), radius=0.6, parent=piv, shadow=False)
        A.set_seg(lt.data, 'energy', 108.0, 117.6, lambda b, lvl=lvl: 220 * lvl(b) / 9.0, init=220.0)
        if die < 200:
            FX.burst(f'ftube{i}_spk', 40, (x, y, CEIL - 0.95), b=die, life=1.2, speed=3.0, spread=1.0, direction=(0, 0, -1), gravity=9.0, drag=0.6,
                     size=0.03, mat=M.emit('ftube_spark', (1.0, 0.9, 0.7), 50.0), seed=30 + i)


def _cam(S):
    k = S.key
    vt = tuple(V + Vector((0, 0.2, 1.2)))
    k(109.1, (0.0, 0.8, -0.3), (0.8, 15.0, -7.2), lens=26, fstop=5.6)
    k(110.6, (-3.2, 6.5, -3.6), vt, lens=28, fstop=4.0)
    k(112.2, (-4.9, 12.4, -6.5), vt, lens=32, fstop=2.8)                 # along the glass: the pod, the radio
    k(113.6, (-4.6, 18.6, -6.6), (0.4, 23.0, -5.6), lens=30, fstop=3.5)
    k(115.0, (-2.3, 22.0, -6.4), (0, Y_FAR, PORTAL.z + 1.85), lens=24, fstop=4.0)
    k(116.0, (-0.9, 24.2, -6.5), (0, Y_FAR, PORTAL.z + 1.35), lens=23, fstop=5.6)   # zero: the portal opens under the relay contacts
    k(116.6, (-0.2, 26.8, -6.6), tuple(PORTAL), lens=25, fstop=5.6)
    C.accent(116.6, 1.7)     # v8 (G9): through the portal at speed, then settle into the top-down view
    k(117.0, (0.0, 29.2, -6.6), (0, 60, -6.6), lens=24, fstop=8)
