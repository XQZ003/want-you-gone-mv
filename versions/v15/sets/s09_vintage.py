"""S9 (beats 71.6 .. 91.0): the Caroline years. Verse 2, first half.

Across the grill the colour warms: a 1950s-60s Aperture gallery (walnut wainscot, cream wallpaper,
checker marble, brass pendants, dust). A bulb marquee APERTURE chases on at 72.5-74.5.
L12: lateral slide past Caroline's oval portrait; a glass pane in front carries Chell's pictogram -
at 78.0 ('like') the two figures align exactly (parallax alignment).  L13: a brass balance; on
'heavy' (82.5) a Weighted Storage Cube drops onto one pan - THUNK.  L14: a bell jar holds a warm
glowing core; 'Caroline' written inside; the camera pushes through the glass into the light
('in here') -> white-out -> S11.
Local: origin = grill crossing, +Y down the gallery, floor z=-1.8.
"""
from wyg_paths import ASSETS, ROOT
import json
import math
import os
import random
from .. import tb
from ..tb import fr
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

FZ = -1.8
CZ = 3.4
WX = 5.5
PSTAR = Vector((1.5, 13.0, 0.7))     # alignment camera point
PORTRAIT = Vector((-WX + 0.06, 13.0, 0.7))
PANE_X = -0.8
SCALE = Vector((0, 18.0, -1.0))      # table top center
JAR = Vector((0, 25.0, -0.45))       # orb center
B_HEAVY = 82.5
CREAM = M.srgb('#F3E6CC')
TUNG = (1.0, 0.72, 0.45)


def build(origin):
    S = stage.Set('S09_vintage', 71.5, 91.1, origin, margin=0.0)
    with S:
        _gallery(S)
        _marquee(S)
        _portrait(S)
        _balance(S)
        _jar(S)
        _potato(S)                     # v7 (G7)
        _cam(S)
        _dress(S)
        # v5: the next set is turned round (180 degrees about Z): we push into the light and BACK OUT of the young
        # GLaDOS's eye without ever turning the camera (v4 turned 180 degrees inside the white-out)
        S.set_exit(tuple(JAR), (0, 0, 180))
    return S


def _wood():
    name = 'walnut'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 8.0, 1.0)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave')
    wv.inputs['Scale'].default_value = 3.0
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 4.0
    Lk(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.05, 0.022, 0.01, 1)
    cr.color_ramp.elements[1].color = (0.16, 0.075, 0.035, 1)
    Lk(wv.outputs['Fac'] if 'Fac' in wv.outputs else wv.outputs[1], cr.inputs[0])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(cr.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.32
    p.inputs['Coat Weight'].default_value = 0.6
    p.inputs['Coat Roughness'].default_value = 0.1
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _checker():
    name = 'marble_checker'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    ck = N.new('ShaderNodeTexChecker')
    ck.inputs['Scale'].default_value = 1.0
    ck.inputs['Color1'].default_value = (0.75, 0.7, 0.62, 1)
    ck.inputs['Color2'].default_value = (0.03, 0.03, 0.03, 1)
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 1.8, 1 / 1.8, 1)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    Lk(mp.outputs['Vector'], ck.inputs['Vector'])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(ck.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.12
    p.inputs['Coat Weight'].default_value = 0.3
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _gallery(S):
    wood = _wood()
    paper = M.pbr('wallpaper', base=(0.55, 0.47, 0.36), rough=0.8, noise_color=0.4, noise_scale=3, bump=0.1, bump_scale=200)
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    ceil = M.pbr('vint_ceil', base=(0.08, 0.06, 0.05), rough=0.7)
    L = 30.0
    geo.box('v_floor', (2 * WX, L, 0.1), (0, L / 2, FZ - 0.05), mat=_checker())
    geo.box('v_ceil', (2 * WX, L, 0.1), (0, L / 2, CZ + 0.05), mat=ceil)
    for sx in (-1, 1):
        geo.box(f'v_wain{sx}', (0.12, L, 1.4), (sx * WX, L / 2, FZ + 0.7), mat=wood)
        geo.box(f'v_paper{sx}', (0.08, L, CZ - FZ - 1.4), (sx * (WX + 0.02), L / 2, FZ + 1.4 + (CZ - FZ - 1.4) / 2), mat=paper)
        geo.box(f'v_rail{sx}', (0.18, L, 0.06), (sx * (WX - 0.03), L / 2, FZ + 1.42), mat=brass)
        geo.box(f'v_crown{sx}', (0.25, L, 0.2), (sx * (WX - 0.05), L / 2, CZ - 0.1), mat=wood)
        # wall sconces with warm bulbs
        for i in range(5):
            y = 3 + i * 6
            if abs(y - PORTRAIT.y) < 2.5 and sx < 0:
                continue
            geo.cyl(f'sconce{sx}{i}', 0.06, 0.25, 16, (sx * (WX - 0.12), y, 1.6), mat=brass)
            geo.sphere(f'bulb{sx}{i}', 0.07, (sx * (WX - 0.22), y, 1.82), M.emit('bulb_warm', TUNG, 30.0), 16, 8)
            lt = geo.light(f'sconce_l{sx}{i}', 'POINT', (sx * (WX - 0.35), y, 1.85), energy=60, color=TUNG, radius=0.08)
    geo.box('v_end', (2 * WX, 0.2, CZ - FZ), (0, L, (CZ + FZ) / 2), mat=wood)
    # pendant lamps
    for i in range(4):
        y = 4 + i * 7
        geo.cyl(f'pend_rod{i}', 0.01, 1.0, 8, (0, y, CZ - 0.5), mat=brass)
        geo.cyl(f'pend_shade{i}', 0.35, 0.25, 32, (0, y, CZ - 1.05), mat=brass, r2=0.08)
        geo.light(f'pend_l{i}', 'SPOT', (0, y, CZ - 1.15), geo.look_rot(Vector((0, 0, -1))), energy=500, color=TUNG, spot=70,
                  blend=0.6, radius=0.1)
    geo.light('v_fill', 'AREA', (0, 10, CZ - 0.2), (0, 0, 0), energy=300, color=TUNG, size=8, shadow=False)
    geo.box('v_haze', (2 * WX, L, CZ - FZ), (0, L / 2, (CZ + FZ) / 2), mat=M.volume('haze_warm2', (1.0, 0.85, 0.7), 0.018, 0.5))


def _marquee(S):
    data = json.loads((ROOT / 'blender/glyph_cells.json').read_text(encoding='utf-8'))
    g = data['marquee']
    cell = 0.07
    W = g['w'] * cell
    base = Vector((0, 9.5, 1.3))
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    geo.box('marq_board', (W + 0.5, 0.08, g['h'] * cell + 0.45), base + Vector((0, 0.08, g['h'] * cell / 2)),
            mat=M.pbr('marq_red', base=(0.25, 0.02, 0.02), rough=0.45, coat=0.8))
    geo.box('marq_frame', (W + 0.62, 0.05, g['h'] * cell + 0.57), base + Vector((0, 0.12, g['h'] * cell / 2)), mat=brass)
    for sx in (-1, 1):
        geo.cyl(f'marq_chain{sx}', 0.01, CZ - base.z - g['h'] * cell - 0.3, 6,
                (sx * W / 2, base.y, (CZ + base.z + g['h'] * cell) / 2 + 0.15), mat=brass)
    bulb_m = T.text_emit_mat('marq_bulb', (1.0, 0.8, 0.45), 14.0)
    for n, (cx, cy, li) in enumerate(g['cells']):
        p = base + Vector((-W / 2 + (cx + 0.5) * cell, 0.0, (cy + 0.5) * cell))
        b = geo.sphere(f'mb{n}', cell * 0.36, p, bulb_m, 10, 6)
        b['alpha'] = 1.0
        on = 72.5 + (cx / g['w']) * 2.0 + (0.02 * (n % 3))
        # chase on (hard switch with a short flicker), then a gentle breathing
        A.set_seg(b, '["glow"]', 71.5, 91.2, lambda x, on=on, cx=cx: (0.08 if x < on else
                  (0.3 if (x - on) < 0.08 else 1.0) * (0.85 + 0.15 * math.sin(2 * math.pi * (x / 2 + cx / 12)))),
                  init=0.08)
    sub = T.Style('PlayfairDisplay-Regular.ttf', 0.16, mat=T.text_mat('marq_sub', CREAM, emit_str=1.5, emit_color=CREAM))
    ln = T.make_line('marq_sub', ['SCIENCE', 'INNOVATORS'], sub, loc=base + Vector((0, -0.02, -0.28)),
                     rot=(math.radians(90), 0, 0))
    geo.light('marq_glow', 'POINT', tuple(base + Vector((0, -0.8, 0.3))), energy=0, color=(1, 0.75, 0.4), radius=1.0)
    lt = [o for o in S.objs if o.name == 'marq_glow'][0]
    A.set_seg(lt.data, 'energy', 72, 75, lambda x: 180 * E.smooth(E.prog(x, 72.5, 74.5)), init=0.0)


def _print_portrait(h, loc, rot):
    """v15 (V9, GPT-G2): in v14 the frame held the same cream sign figure as Chell's on the glass, so at the overlay (78)
    one read two facility signs. Now it holds her portrait, printed: the sign's outline (head, bob, shoulders, skirt and
    feet where they were - Chell still meets her there), and inside it a woman - dark jacket, white collar and pearls, a
    clipboard held to her chest - in sepia halftone on cream stock (versions/v15/caroline_print.py). Chell stays the sign."""
    import bpy
    root = geo.empty('caroline', tuple(loc), rot)
    path = str(ASSETS / 'v15' / 'caroline_print.png')
    m = bpy.data.materials.new('caroline_print')
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], bs.inputs['Alpha'])
    nt.links.new(tex.outputs['Color'], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = 0.35
    bs.inputs['Roughness'].default_value = 0.62
    m.surface_render_method = 'DITHERED'
    geo.plane('caroline_print', 0.5 * h, 1.02 * h, (0, 0.49 * h, 0.006), mat=m, parent=root)
    return root


def _portrait(S):
    gold = M.pbr('gilt', base=(0.95, 0.72, 0.35), rough=0.3, metal=1.0, noise_rough=0.1, noise_scale=30)
    velvet = M.pbr('velvet', base=(0.02, 0.08, 0.06), rough=0.9, sheen=1.0)
    rot = geo.axes_rot((0, -1, 0), (0, 0, 1))       # facing +X
    frame = geo.torus('portrait_frame', 0.62, 0.06, PORTRAIT, rot, gold, seg=96, rseg=16)
    frame.scale = (0.78, 1.0, 1.0)
    back = geo.cyl('portrait_back', 0.62, 0.03, 64, PORTRAIT + Vector((-0.02, 0, 0)), rot, velvet)
    back.scale = (0.78, 1.0, 1.0)
    cream = M.pbr('picto_cream', base=CREAM, rough=0.6, emit=CREAM, emit_str=0.4)
    h2 = 0.9
    if M.ART:
        _print_portrait(h2, PORTRAIT + Vector((0.03, 0, -h2 / 2)), rot)
    else:
        P.pictogram('caroline', 'caroline', h2, cream, loc=PORTRAIT + Vector((0.03, 0, -h2 / 2)), rot=rot)
    geo.light('portrait_spot', 'SPOT', (-2.5, 11.5, 2.8), geo.look_rot(PORTRAIT - Vector((-2.5, 11.5, 2.8))), energy=180,
              color=TUNG, spot=35, blend=0.5, radius=0.05)
    # the glass pane with Chell's pictogram, sized to align exactly from PSTAR
    d1 = PSTAR.x - PANE_X
    d2 = PSTAR.x - PORTRAIT.x
    h1 = h2 * d1 / d2
    pane_c = Vector((PANE_X, PORTRAIT.y, PSTAR.z))
    glass = geo.box('pane_glass', (0.012, 0.9, 1.1), pane_c, mat=M.glass_coat('pane_glass', (1, 0.98, 0.95), 0.03, 0.2))
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    geo.box('pane_frame_b', (0.05, 0.95, 0.04), pane_c + Vector((0, 0, -0.57)), mat=brass)
    geo.cyl('pane_stand', 0.02, pane_c.z - 0.57 - FZ, 12, (PANE_X, PORTRAIT.y, (pane_c.z - 0.57 + FZ) / 2), mat=brass)
    geo.cyl('pane_foot', 0.2, 0.03, 32, (PANE_X, PORTRAIT.y, FZ + 0.015), mat=brass)
    orange = M.emit('picto_orange', M.ORANGE, 5.0)
    fig = P.pictogram('chell_pane', 'chell', h1, orange, loc=pane_c + Vector((0.01, 0, -h1 / 2)), rot=rot, depth=0.004)[0]
    # v9 (G4, the user: "these two figures are not aligned"): the alignment held only from PSTAR, and the v8 hold drifts
    # (the smoothed camera wanders up to 0.25 m off the line, and the dolly-in changes the size ratio). Once the camera
    # is baked, Chell's figure is put on the line from the real camera to Caroline's figure every frame and scaled by
    # the distance ratio; it eases onto that line as the camera arrives and back to its place as it leaves.
    ref = PORTRAIT + Vector((0.03, 0, -h2 / 2))
    home = Vector(fig.location)
    xp = home.x

    def follow(camobj, S=S, fig=fig, ref=ref, home=home, xp=xp, k0=d1 / d2):
        Mi = S.M.inverted()
        for f in range(int(fr(77.0)), int(fr(80.6)) + 1):
            b = tb.bt(f)
            w = E.smoother(E.prog(b, 77.2, 77.95)) * (1 - E.smoother(E.prog(b, 79.85, 80.45)))
            c = Mi @ C.baked_pos(camobj, f)
            t = (xp - c.x) / (ref.x - c.x)
            on = c + (ref - c) * t
            fig.location = home.lerp(on, w)
            fig.scale = (1 + (t / k0 - 1) * w,) * 3
            fig.keyframe_insert('location', frame=f)
            fig.keyframe_insert('scale', frame=f)
    C.AFTER.append(follow)


def _balance(S):
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    wood = _wood()
    geo.box('table_top', (1.6, 1.0, 0.06), SCALE + Vector((0, 0, -0.03)), mat=wood, bev=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            geo.cyl(f'table_leg{sx}{sy}', 0.035, SCALE.z - FZ - 0.06, 12,
                    (sx * 0.7, SCALE.y + sy * 0.4, (SCALE.z - 0.06 + FZ) / 2), mat=wood)
    geo.cyl('bal_base', 0.16, 0.04, 32, SCALE + Vector((0, 0, 0.02)), mat=brass, bev=0.01)
    geo.cyl('bal_post', 0.022, 0.62, 16, SCALE + Vector((0, 0, 0.33)), mat=brass)
    pivot = geo.empty('bal_pivot', SCALE + Vector((0, 0, 0.64)))
    geo.box('bal_beam', (0.95, 0.03, 0.035), (0, 0, 0), mat=brass, parent=pivot, bev=0.008)
    geo.sphere('bal_knob', 0.03, (0, 0, 0.03), brass, 16, 8, parent=pivot)
    pans = []
    for sx in (-1, 1):
        hang = geo.empty(f'bal_hang{sx}', (sx * 0.45, 0, 0), (0, 0, 0), pivot)
        pan = geo.empty(f'bal_pan{sx}', (0, 0, 0), (0, 0, 0), hang)
        for k in range(3):
            a = 2 * math.pi * k / 3
            geo.curve_tube(f'bal_chain{sx}{k}', [(0, 0, 0), (0.12 * math.cos(a), 0.12 * math.sin(a), -0.34)], 0.003,
                           mat=brass, parent=pan)
        geo.cyl(f'bal_dish{sx}', 0.16, 0.02, 32, (0, 0, -0.35), mat=brass, parent=pan, r2=0.13)
        pans.append((sx, hang, pan))
    # left pan: Caroline's cameo (light); right pan: the cube lands on 'heavy'
    gold = M.pbr('gilt', base=(0.95, 0.72, 0.35), rough=0.3, metal=1.0)
    cam_ = geo.torus('cameo', 0.05, 0.008, (0, 0, -0.29), (math.radians(90), 0, 0), gold, parent=pans[0][2], seg=32, rseg=8)
    cam_.scale = (0.8, 1, 1)
    P.pictogram('cameo_fig', 'caroline', 0.08, M.pbr('picto_cream', base=CREAM), loc=(0, 0.005, -0.33),
                rot=(math.radians(90), 0, 0), parent=pans[0][2], depth=0.004)
    cube = P.storage_cube('heavy_cube', 0.22, False, loc=(0.45, 0, 3.2), parent=pivot)
    # beam: level (slightly left-heavy), then slams right on impact with damped oscillation
    tilt_max = math.radians(22)

    def beam(b):
        if b < B_HEAVY:
            return (0, math.radians(-4) + math.radians(1.2) * math.sin(2 * math.pi * b / 4), 0)
        t = b - B_HEAVY
        a = math.radians(-4) + (tilt_max + math.radians(4)) * E.spring(t, 0.55, 0.35)
        return (0, a, 0)
    A.set_seg(pivot, 'rotation_euler', 76, 91.2, beam)
    for sx, hang, pan in pans:
        # pans stay vertical: counter-rotate against the beam, with a little pendulum lag
        A.set_seg(hang, 'rotation_euler', 76, 91.2, lambda b: (0, -beam(b - 0.08)[1], 0))
    # the cube falls with gravity into the right pan (in pivot space), lands exactly at B_HEAVY
    drop = 1.2   # beats of fall

    def cube_loc(b):
        land = Vector((0.45, 0, -0.35 + 0.11 + 0.01))
        if b >= B_HEAVY:
            # ride the pan: the hanger counter-rotates by -beam(b - lag) about Y
            th = -beam(b - 0.08)[1]
            z = -0.35 + 0.12
            return (0.45 + z * math.sin(th), 0, z * math.cos(th))
        t = (b - (B_HEAVY - drop)) / drop
        t = max(0.0, t)
        z = land.z + 3.0 * (1 - t * t)
        return (land.x, land.y, z)
    A.set_seg(cube, 'location', B_HEAVY - drop - 0.1, 91.2, cube_loc, init=(0.45, 0, 3.2))
    A.set_seg(cube, 'rotation_euler', B_HEAVY - drop, 91.2, lambda b: (0, -beam(b)[1] if b > B_HEAVY else 0.4 * (B_HEAVY - b), 0.3))
    cube['_vis_range'] = (B_HEAVY - drop - 0.1, 91.2)
    for o in cube.children_recursive:
        o['_vis_range'] = (B_HEAVY - drop - 0.1, 91.2)
    geo.light('bal_spot', 'SPOT', (1.2, SCALE.y - 1.5, 2.6), geo.look_rot(SCALE - Vector((1.2, SCALE.y - 1.5, 2.6))),
              energy=850 if M.ART else 260, color=TUNG, spot=30, blend=0.5, radius=0.05)      # v13 (Q1): the scales were too dark to read
    # Broad reflection from the pendant's shade. It models the two brass pans and
    # their horizontal beam without lifting the wall or flattening the checkerboard.
    bounce_pos = SCALE + Vector((-0.85, 0.48, 1.12))
    bounce = geo.light('scale_pendant_bounce', 'AREA', tuple(bounce_pos),
                       geo.look_rot(SCALE + Vector((0, 0, 0.4)) - bounce_pos),
                       energy=32, color=(1.0, 0.84, 0.61), size=0.9)
    bounce.data.shape = 'RECTANGLE'
    bounce.data.size_y = 0.24
    # dust puff on impact
    rnd = random.Random(9)
    puff = M.pbr('dust_puff', base=(0.9, 0.8, 0.65), rough=1.0, emit=(1, 0.8, 0.6), emit_str=0.3)
    for i in range(24):
        a = rnd.uniform(0, 2 * math.pi)
        v = Vector((math.cos(a), math.sin(a), rnd.uniform(0.2, 0.8))) * rnd.uniform(0.2, 0.6)
        p0 = SCALE + Vector((0.4, 0, 0.35))
        d = geo.sphere(f'puff{i}', rnd.uniform(0.006, 0.014), tuple(p0), puff, 8, 6)
        A.set_seg(d, 'location', B_HEAVY, B_HEAVY + 2, lambda b, p0=p0, v=v: tuple(p0 + v * (1 - math.exp(-(b - B_HEAVY) * 3))))
        d['_vis_range'] = (B_HEAVY, B_HEAVY + 2)


def _jar(S):
    wood = _wood()
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    geo.cyl('jar_ped', 0.3, JAR.z - 0.28 - FZ, 48, (0, JAR.y, (JAR.z - 0.28 + FZ) / 2), mat=wood, bev=0.02)
    geo.cyl('jar_base', 0.34, 0.06, 48, (0, JAR.y, JAR.z - 0.25), mat=brass, bev=0.01)
    glass = M.glass_coat('jar_glass', (1, 0.98, 0.94), 0.02, 0.24)     # v8: additive reflections - a stronger rim so the jar still reads
    geo.cyl('jar_wall', 0.3, 0.42, 64, (0, JAR.y, JAR.z - 0.01), mat=glass, cap=False)
    dome = geo.sphere('jar_dome', 0.3, (0, JAR.y, JAR.z + 0.2), glass, 64, 32)
    dome.scale = (1, 1, 0.8)
    orb_m = M.emit('caroline_orb', (1.0, 0.72, 0.38), 6.0)
    orb = geo.sphere('orb', 0.11, tuple(JAR), orb_m, 48, 24)
    # breathing glow; flares to a white-out as the camera enters
    A.set_seg(orb_m.node_tree, M.socket_path('EM', 'Strength'), 83, 91.2,
              lambda b: 3.0 * (1 + 0.15 * math.sin(2 * math.pi * b / 2)) + 400 * E.in_expo(E.prog(b, 88.4, 90.2)) *
              (1 - E.smooth(E.prog(b, 90.4, 91.0))))
    A.set_seg(orb, 'scale', 83, 91.2, lambda b: (1 + 0.05 * math.sin(2 * math.pi * b / 2) + 1.5 * E.in_cubic(E.prog(b, 88.6, 90.0)),) * 3)
    # v9 (G5, the user: "the potato and the bird are too dark, right next to such a bright light"): the core's light was
    # 25 W - the glowing ball lit nothing. 120 W, plus a warm bounce from the core's side toward the exhibit, breathing
    # with the core.
    lt = geo.light('orb_light', 'POINT', tuple(JAR), energy=120, color=(1, 0.72, 0.4), radius=0.18)
    A.set_seg(lt.data, 'energy', 83, 91.2, lambda b: 120 * (1 + 0.15 * math.sin(2 * math.pi * b / 2)) + 2000 * E.in_expo(E.prog(b, 88.4, 90.0)))
    tgt = Vector((0.55, JAR.y + 0.02, JAR.z - 0.15))
    src = JAR + Vector((0.12, -0.55, 0.1))
    bl = geo.light('orb_bounce', 'AREA', tuple(src), geo.look_rot(tgt - src), energy=22, color=(1, 0.74, 0.45), size=0.45)
    A.set_seg(bl.data, 'energy', 83, 91.2, lambda b: 22 * (1 + 0.15 * math.sin(2 * math.pi * b / 2)) + 120 * E.in_expo(E.prog(b, 88.4, 90.0)))
    # filament rings orbiting the core
    fil = M.emit('filament', (1.0, 0.85, 0.6), 8.0)
    for i in range(3):
        r = geo.torus(f'fil{i}', 0.16 + 0.02 * i, 0.002, tuple(JAR), (0.4 * i, 0.9 * i, 0), fil, seg=64, rseg=6)
        A.set_seg(r, 'rotation_euler', 83, 91.2, lambda b, i=i: (0.4 * i + b * 0.6 * (1 + i * 0.3), 0.9 * i + b * 0.4, 0))


def _cam(S):
    k = S.key
    k(73.8, (0.3, 3.5, 0.1), (0, 10, 1.4), lens=26, fstop=4)
    k(75.4, (1.3, 8.4, 0.5), (-3, 13, 0.6), lens=30, fstop=4)
    k(76.8, (1.5, 11.6, 0.7), (-5.4, 12.6, 0.7), lens=32, fstop=5.6)
    k(78.0, tuple(PSTAR), tuple(PORTRAIT), lens=32, fstop=8.0)                             # the two figures align ...
    k(79.5, tuple(PSTAR + (PORTRAIT - PSTAR).normalized() * 0.55), tuple(PORTRAIT), lens=33.5, fstop=8.0)   # ... v8: dolly in along the line (keeps them aligned)
    k(80.8, (1.1, 15.2, 0.2), (0, SCALE.y, SCALE.z + 0.35), lens=40, fstop=4)
    # v5: slow passes instead of stops at the scale and at the jar; then into the core's light until we run out of speed
    k(82.0, (0.62, 16.3, -0.14), (0, SCALE.y, SCALE.z + 0.35), lens=45, fstop=3.5)
    k(83.6, (0.5, 16.8, -0.14), (0, SCALE.y, SCALE.z + 0.35), lens=46, fstop=3.5)
    k(85.4, (0.26, 22.2, -0.3), tuple(JAR), lens=48, fstop=3.2)
    k(87.1, (0.2, 22.85, -0.33), tuple(JAR), lens=49, fstop=3.2)                            # v7 (G6) held on the jar; v8: a slow push
    k(88.25, (0.04, 24.3, -0.43), tuple(JAR + Vector((0, 0.6, 0))), lens=45, fstop=4.0)
    k(89.4, (0.0, 24.72, -0.45), tuple(JAR + Vector((0, 2, 0))), lens=42, fstop=4.0)
    k(90.7, (0.0, 24.88, -0.45), tuple(JAR + Vector((0, 2, 0))), lens=45, fstop=5.6, stop=True)
    # v8 (G1): a softer arrival in the hold and a slow start out of it (the user: the camera 'stops too forcibly')
    C.accent(78.0, 0.6)
    C.accent(79.5, 0.45)
    C.accent(85.4, 0.6)
    C.accent(87.1, 0.45)
    C.shake(72.0, 88.0, amp_pos=0.004, amp_rot=0.0015, freq=0.6, seed=43, fade=0.5)


def _dress(S):
    """the gallery of the Caroline years: a reel-to-reel computer bank, an oscilloscope, a 16 mm projector throwing a
    flickering beam, a bowl of lemons, a framed potato-battery blueprint in pencil and - pinned next to the formal
    portrait - a child's crayon drawing of a woman."""
    import bmesh
    import bpy
    wood = _wood()
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    enamel = M.pbr('enamel_green', (0.16, 0.22, 0.18), rough=0.4, coat=0.5)
    dark = M.pbr('bakelite', (0.02, 0.018, 0.016), rough=0.35, coat=0.4)
    Lg = 30.0
    # --- reel-to-reel bank on the end wall, left of the jar
    lamps = FX.blink_mat('v_lamps', colors=((1.0, 0.6, 0.2), (1.0, 0.6, 0.2), (1.0, 0.2, 0.1), (0.5, 1.0, 0.4)), cell=0.07, rate=1.5,
                         duty=0.5, strength=5.0, off=0.03)
    reel_m = M.pbr('reel', (0.7, 0.7, 0.68), rough=0.25, metal=1.0)
    tape = M.pbr('tape', (0.12, 0.06, 0.03), rough=0.4)
    for i in range(4):
        x = -4.6 + i * 1.12
        geo.box(f'bank{i}', (1.04, 0.55, 2.5), (x, Lg - 0.42, FZ + 1.25), mat=enamel, bev=0.02)
        geo.box(f'bank{i}_lamps', (0.78, 0.02, 0.42), (x, Lg - 0.705, FZ + 0.85), mat=lamps)
        geo.box(f'bank{i}_plate', (0.9, 0.02, 0.95), (x, Lg - 0.7, FZ + 1.82), mat=dark)
        for k, sx in enumerate((-1, 1)):
            r = geo.cyl(f'bank{i}_reel{k}', 0.17, 0.03, 32, (x + sx * 0.21, Lg - 0.73, FZ + 1.98), (math.radians(90), 0, 0), reel_m)
            geo.cyl(f'bank{i}_tape{k}', 0.12 if k else 0.15, 0.034, 32, (x + sx * 0.21, Lg - 0.73, FZ + 1.98), (math.radians(90), 0, 0), tape)
            for sp in range(3):                                   # holes in the reel, so its rotation reads
                geo.cyl(f'bank{i}_hole{k}{sp}', 0.035, 0.034, 12, (0.1 * math.cos(2.094 * sp), 0.1 * math.sin(2.094 * sp), 0.0), mat=dark, parent=r)
            A.set_seg(r, 'rotation_euler', 71.5, 91.2, lambda b, i=i, sx=sx: (math.radians(90), (b * (2.2 + 0.3 * i)) * sx, 0))
    # --- oscilloscope on a cart, right of the jar: a 3D curve on a cylinder turning = a rolling Lissajous figure
    cart = Vector((2.3, 27.6, FZ))
    geo.box('scope_cart', (0.7, 0.5, 0.75), cart + Vector((0, 0, 0.375)), mat=wood, bev=0.01)
    geo.box('scope_body', (0.5, 0.42, 0.42), cart + Vector((0, 0, 0.98)), mat=enamel, bev=0.03)
    face = cart + Vector((0, -0.215, 1.0))
    geo.cyl('scope_bezel', 0.16, 0.03, 48, face, (math.radians(90), 0, 0), dark)
    geo.cyl('scope_screen', 0.14, 0.032, 48, face + Vector((0, -0.002, 0)), (math.radians(90), 0, 0), M.emit('scope_glass', (0.05, 0.3, 0.1), 0.6))
    flat = geo.empty('scope_flat', face + Vector((0, -0.03, 0)))
    flat.scale = (1.0, 0.04, 1.0)
    pts = [(0.115 * math.cos(3 * t), 0.115 * math.sin(3 * t), 0.1 * math.sin(2 * t)) for t in [2 * math.pi * i / 160 for i in range(161)]]
    cv = geo.curve_tube('scope_trace', pts, 0.004, mat=M.emit('scope_trace', (0.3, 1.0, 0.45), 14.0), parent=flat, res=6)
    A.set_seg(cv, 'rotation_euler', 71.5, 91.2, lambda b: (0, 0, b * 0.9))
    geo.light('scope_l', 'POINT', tuple(face + Vector((0, -0.4, 0))), energy=6, color=(0.3, 1.0, 0.45), radius=0.1)
    # --- projector on the right wall throwing a flickering beam across the gallery
    pj = Vector((WX - 0.9, 21.5, 1.35))
    hit = Vector((-WX + 0.07, 22.6, 1.1))
    geo.box('proj_stand', (0.5, 0.5, pj.z - FZ - 0.2), (pj.x, pj.y, (pj.z - 0.2 + FZ) / 2), mat=wood)
    geo.box('proj_body', (0.55, 0.3, 0.36), pj, (0, 0, 0.1), enamel, bev=0.03)
    for k, dz in enumerate((0.34, 0.34)):
        rr = geo.cyl(f'proj_reel{k}', 0.19, 0.03, 32, pj + Vector((0.18 - 0.36 * k, 0.0, dz)), (math.radians(90), 0, 0.1), reel_m)
        A.set_seg(rr, 'rotation_euler', 71.5, 91.2, lambda b, k=k: (math.radians(90), b * 3.0, 0.1))
    geo.cyl('proj_lens', 0.05, 0.14, 24, pj + Vector((-0.33, 0.03, 0)), (0, math.radians(90), 0.1), brass)
    sm = FX.shaft_mat('proj_beam', (1.0, 0.86, 0.62), 1.0)
    FX.shaft('proj_beam', pj + Vector((-0.4, 0.04, 0)), hit, 0.03, 0.85, mat=sm)
    lens_pos = pj + Vector((-0.41, 0.04, 0))
    projector = geo.light('projector_practical', 'SPOT', tuple(lens_pos), geo.look_rot(hit - lens_pos),
                          energy=230, color=(1.0, 0.83, 0.58), spot=13, blend=0.4, radius=0.038)
    projector.data.volume_factor = 0.12
    flick = lambda b: 0.75 + 0.25 * E.fbm(b * 9, 3) + (0.25 if int(b * 18) % 7 == 0 else 0.0)
    FX.key_emit(sm, 71.5, 91.2, lambda b: 1.1 * flick(b))
    scr = M.emit('proj_screen', (1.0, 0.9, 0.72), 1.0)
    geo.plane('proj_img', 1.5, 1.1, hit, geo.axes_rot((0, -1, 0), (0, 0, 1)), scr)
    FX.key_emit(scr, 71.5, 91.2, lambda b: 1.3 * flick(b))
    P.pictogram('proj_fig', 'caroline', 0.8, M.pbr('proj_figm', (0.05, 0.035, 0.02), 0.8), hit + Vector((0.012, 0.25, -0.42)),
                geo.axes_rot((0, -1, 0), (0, 0, 1)), depth=0.004)
    P.pictogram('proj_fig2', 'chell', 0.42, M.pbr('proj_figm', (0.05, 0.035, 0.02), 0.8), hit + Vector((0.012, -0.3, -0.42)),
                geo.axes_rot((0, -1, 0), (0, 0, 1)), depth=0.004)       # a woman and a small girl: bring your daughter to work day
    # --- a bowl of lemons on the balance table
    bowl = SCALE + Vector((-0.55, 0.22, 0.0))
    geo.cyl('lemon_bowl', 0.15, 0.07, 32, bowl + Vector((0, 0, 0.035)), mat=brass, r2=0.2)
    lem = M.pbr('lemon', (0.9, 0.7, 0.05), rough=0.45, bump=0.3, bump_scale=120)
    for k, (dx, dy, dz) in enumerate(((0, 0, 0.1), (0.08, 0.04, 0.09), (-0.08, 0.03, 0.09), (0.02, -0.08, 0.09), (0.0, 0.02, 0.17))):
        geo.sphere(f'lemon{k}', 0.05, bowl + Vector((dx, dy, dz)), lem, 16, 10, scale=(1.3, 1.0, 1.0), rot=(0, 0.3 * k, 1.1 * k))
    # --- framed blueprint: the potato battery, in pencil
    gold = M.pbr('gilt', base=(0.95, 0.72, 0.35), rough=0.3, metal=1.0, noise_rough=0.1, noise_scale=30)
    paper = M.pbr('blueprint_paper', (0.62, 0.56, 0.42), rough=0.85)
    rw = geo.axes_rot((0, -1, 0), (0, 0, 1))       # on the left wall, facing +X
    for nm, c, w, h in (('bp', Vector((-WX + 0.07, 9.9, 0.85)), 1.25, 0.95), ('kid', Vector((-WX + 0.07, 15.25, 0.55)), 0.62, 0.78)):
        geo.box(f'{nm}_frame', (w + 0.12, h + 0.12, 0.04), c + Vector((-0.01, 0, 0)), rw, wood if nm == 'kid' else gold, bev=0.01)
        geo.plane(f'{nm}_paper', w, h, c + Vector((0.016, 0, 0)), rw, paper if nm == 'bp' else M.pbr('kid_paper', (0.8, 0.78, 0.7), 0.9))
    rd = geo.axes_rot((0, 1, 0), (0, 0, 1))        # drawings must face +X the right way round
    bp = Vector((-WX + 0.09, 9.9, 0.85))
    DD.place('potato', bp + Vector((0, 0.22, 0.02)), rd, 0.7, b=74.6, dur=1.8, color=DD.GRAPHITE, glow=0.0, density=2.4, lift=0.002)
    DD.place('w_potato', bp + Vector((0, -0.25, 0.3)), rd, 0.11, b=75.6, dur=0.8, color=DD.GRAPHITE, glow=0.0, density=2.4, lift=0.002)
    DD.place('arrow', bp + Vector((0, -0.2, 0.08)), geo.axes_rot((0, 1, -0.4), (0, 0.4, 1)), 0.1, b=76.2, dur=0.3, color=DD.GRAPHITE,
             glow=0.0, density=2.4, lift=0.002)
    DD.place('spiral', bp + Vector((0, -0.42, -0.25)), rd, 0.2, b=76.5, dur=0.6, color=DD.GRAPHITE, glow=0.0, density=2.0, lift=0.002)
    geo.light('bp_spot', 'SPOT', (-2.6, 9.0, 2.8), geo.look_rot(bp - Vector((-2.6, 9.0, 2.8))), energy=160, color=TUNG, spot=34, blend=0.5,
              radius=0.05)
    # the child's drawing, in crayon, drawn while she sings about her
    kd = Vector((-WX + 0.09, 15.25, 0.55))
    w12, b12 = D.words(12)
    DD.place('woman', kd + Vector((0, 0.06, 0.0)), rd, 0.6, b=b12[0], dur=2.2, color=tuple(c * 0.5 for c in DD.RED), glow=0.0, density=2.6, lift=0.002)
    DD.place('heart', kd + Vector((0, -0.2, 0.22)), rd, 0.13, b=79.6, dur=0.5, color=tuple(c * 0.6 for c in DD.PINK), glow=0.0, density=2.6, lift=0.002)
    DD.place('sun', kd + Vector((0, 0.21, 0.25)), rd, 0.17, b=79.0, dur=0.6, color=tuple(c * 0.7 for c in DD.YELLOW), glow=0.0, density=2.6, lift=0.002)
    geo.light('kid_spot', 'SPOT', (-2.8, 16.2, 2.6), geo.look_rot(kd - Vector((-2.8, 16.2, 2.6))), energy=110, color=TUNG, spot=28, blend=0.5,
              radius=0.05)
    # --- dust in the lamp light (one object), a puff of sparks of brass dust when the cube lands
    FX.dust('v_motes', (9, 28, 4.6), 700, (0, 14.5, 0.7), radius=0.0045, drift=(0.004, 0.006, -0.004), swirl=0.1, seed=17,
            mat=FX.dust_mat('v_motem', (1.0, 0.86, 0.62), 0.6))


# ----------------------------------------------------------------------------- v7 (G7): PotatOS and the bird
def _potato(S):
    """Beside the bell jar, a science-fair exhibit: a potato battery - two electrodes, wires, and GLaDOS's little yellow
    optic wired into it (she spends half of Portal 2 as this potato, and it is as this potato that she finds Caroline).
    A small black bird stands on the exhibit's base pecking at the potato (in the game a bird carries her off); it
    takes off as we push into the jar."""
    import bmesh
    import bpy
    wood = _wood()
    brass = M.pbr('brass', base=(0.85, 0.62, 0.3), rough=0.25, metal=1.0)
    base = Vector((0.62, JAR.y + 0.05, JAR.z - 0.25))
    geo.cyl('pot_ped', 0.16, base.z - FZ, 32, (base.x, base.y, (base.z + FZ) / 2), mat=wood, bev=0.01)
    geo.cyl('pot_base', 0.18, 0.03, 32, (base.x, base.y, base.z + 0.015), mat=brass, bev=0.005)
    pc = base + Vector((0, 0, 0.085))
    from .. import p2
    if p2.available('potatos'):
        # v9 (the user: "too many simple models"): the game's own PotatOS (0.29 m long; shown at 0.68 of that)
        p2.copy('potatos', 'potatos_real', loc=tuple(base + Vector((0, 0, 0.03))), rot=(0, 0, math.radians(200)), scale=0.68)
    else:
        # the potato: a lumpy ellipsoid
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
        for v in bm.verts:
            n = v.co.normalized()
            bump = 0.06 * math.sin(n.x * 7 + 1.3) * math.cos(n.y * 5 + 0.4) + 0.04 * math.sin(n.z * 9 + n.x * 3)
            v.co = Vector((n.x * 0.085, n.y * 0.06, n.z * 0.055)) * (1 + bump)
        me = bpy.data.meshes.new('potato')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        skin = M.pbr('potato_skin', base=(0.42, 0.3, 0.16), rough=0.85, noise_color=0.5, noise_scale=40, bump=0.4, bump_scale=60)
        pc = base + Vector((0, 0, 0.085))
        geo.obj('potato', me, tuple(pc), (0, 0.15, 0.4), mat=skin)
        # electrodes, wires, and the optic
        zinc = M.pbr('zinc', base=(0.6, 0.62, 0.65), rough=0.35, metal=1.0)
        copper = M.pbr('copper', base=(0.85, 0.45, 0.25), rough=0.3, metal=1.0)
        for i, (dx, m) in enumerate(((-0.035, zinc), (0.035, copper))):
            geo.box(f'pot_el{i}', (0.012, 0.004, 0.06), tuple(pc + Vector((dx, 0, 0.065))), (0, 0, 0), m)
        optic = P.glados_eye('pot_optic', None, tuple(pc + Vector((0.0, -0.058, 0.01))), (0, 0, 0))
        optic['root'].scale = (0.16, 0.16, 0.16)
        wire = M.pbr('pot_wire', base=(0.02, 0.02, 0.02), rough=0.5)
        for i, dx in enumerate((-0.035, 0.035)):
            a = pc + Vector((dx, 0, 0.095))
            b = pc + Vector((dx * 0.5, -0.06, 0.02))
            mid = (a + b) / 2 + Vector((dx * 1.5, -0.03, 0.05))
            geo.curve_tube(f'pot_wire{i}', [tuple(a), tuple(mid), tuple(b)], radius=0.0025, mat=wire)
        optic['light'].data.energy = 0.25              # the optic is a pilot light here, not a lamp: the skin must read
    # museum lighting: a narrow spot on the exhibit, one on the jar's dome (the bird), and a warm pool on the end wall
    # behind the jar so the black bird reads as a silhouette
    geo.light('pot_spot', 'SPOT', tuple(pc + Vector((-0.2, -0.5, 1.4))), geo.look_rot(-Vector((-0.2, -0.5, 1.4))), energy=9,
              color=(1.0, 0.86, 0.7), spot=18, blend=0.5, radius=0.03)
    dome_top = Vector((JAR.x, JAR.y, JAR.z + 0.45))
    geo.light('dome_spot', 'SPOT', tuple(dome_top + Vector((0.3, -0.7, 1.6))), geo.look_rot(-Vector((0.3, -0.7, 1.6))), energy=6,
              color=(1.0, 0.86, 0.7), spot=16, blend=0.6, radius=0.03)
    pool = Vector((-0.45, 29.85, 0.45))
    src = Vector((0.0, 27.4, CZ - 0.3))
    geo.light('end_pool', 'SPOT', tuple(src), geo.look_rot(pool - src), energy=260, color=(1.0, 0.72, 0.42), spot=34, blend=0.9, radius=0.1)
    pool2 = Vector((0.85, 29.85, -0.9))
    geo.light('end_pool2', 'SPOT', tuple(src), geo.look_rot(pool2 - src), energy=180, color=(1.0, 0.72, 0.42), spot=30, blend=0.9, radius=0.1)
    # its label on the pedestal, two lines, leaning back a little
    st = T.Style('PlayfairDisplay-Regular.ttf', 0.022, mat=T.text_mat('placard_ink', (0.06, 0.045, 0.03), rough=0.6, coat=0.0))
    card = base + Vector((0, -0.168, -0.07))
    geo.box('pot_card', (0.2, 0.004, 0.075), tuple(card), (math.radians(-10), 0, 0), M.pbr('placard', (0.9, 0.85, 0.7), rough=0.5))
    for i, w in enumerate(('POTATO', 'BATTERY')):
        T.make_line(f'pot_card_t{i}', [w], st, loc=tuple(card + Vector((0, -0.004 - 0.003 * (1 - i), 0.016 - 0.03 * i))),
                    rot=(math.radians(80), 0, 0))
    # the bird beside the potato: in profile, facing it, two pecks, then it turns and flies up and away over it
    dark = M.pbr('bird_m9', (0.045, 0.045, 0.05), rough=0.4, coat=0.5, coat_rough=0.25, sheen=0.4)   # dark slate: it must catch the spots
    p0 = base + Vector((-0.125, -0.03, 0.03))
    if p2.available('bird'):
        # v10 (G4, the user: "is there the game's own bird, with animation?"): the game's crow and its own acting - it
        # stands by the potato (nest_idle), pecks at it twice (nest_peck), and flies off (nest_flyOff carries it up and
        # away by itself). Scaled to the size the stand-in had, so the exhibit keeps its composition; its texture is a
        # flat grey here, so it wears the dark slate that catches the spots.
        k = 0.45
        crow = M.pbr('crow_m', (0.012, 0.012, 0.015), rough=0.42, sheen=0.25)      # a crow is black; the spots give it its edges
        root, arm, meshes = p2.copy('bird', 'bird9', loc=tuple(p0 + Vector((0, 0, 0.232 * k))), rot=(0, 0, math.pi / 2), scale=k,
                                    action='@nest_idle')
        for ob in meshes:
            for i, slot in enumerate(ob.material_slots):
                slot.link = 'OBJECT'
                ob.material_slots[i].material = crow
        P.nla_clips(arm, 'bird', [(85.85, '@nest_peck', 3), (86.75, '@nest_peck', 3), (87.3, '@nest_flyOff', 4)], base='@nest_idle')
        for ob in [root] + list(root.children_recursive):
            if not ob.get('_always'):
                ob['_vis_range'] = (80.0, 90.0)
        return
    bird = geo.empty('bird9', tuple(p0))
    geo.sphere('bird9_body', 0.04, (0, 0, 0.03), dark, 16, 8, parent=bird, scale=(0.8, 1.5, 0.9))
    geo.sphere('bird9_head', 0.022, (0, -0.06, 0.07), dark, 12, 8, parent=bird)
    geo.box('bird9_beak', (0.006, 0.02, 0.006), (0, -0.085, 0.068), mat=M.pbr('beak', (0.6, 0.45, 0.1), rough=0.5), parent=bird)
    geo.box('bird9_tail', (0.03, 0.05, 0.006), (0, 0.075, 0.035), (math.radians(-15), 0, 0), dark, parent=bird)
    for sx in (-1, 1):
        geo.box(f'bird9_leg{sx}', (0.003, 0.003, 0.012), (sx * 0.012, 0, 0.004), mat=dark, parent=bird)
    wings = []
    for sx in (-1, 1):
        w = geo.empty(f'bird9_w{sx}', (sx * 0.025, 0, 0.05), parent=bird)
        geo.box(f'bird9_wing{sx}', (0.07, 0.05, 0.004), (sx * 0.035, 0, 0), mat=dark, parent=w)
        wings.append((w, sx))
    b_fly = 87.55
    fly = Vector((0.9, 0.5, 1.3))                      # up, to the right, away from us; the head turns that way first

    def bloc(b):
        hop = 0.008 * (E.pulse(b, 86.0, 0.05, 0.2) + E.pulse(b, 86.5, 0.05, 0.2))
        if b <= b_fly:
            return tuple(p0 + Vector((0, 0, hop)))
        t = b - b_fly
        return tuple(p0 + fly * t * (0.4 + 0.6 * E.smooth(min(1.0, t / 0.5))))
    A.set_seg(bird, 'location', 84.0, 90.0, bloc, init=tuple(p0))
    A.set_seg(bird, 'rotation_euler', 84.0, 90.0, lambda b: (0.3 * (E.pulse(b, 86.0, 0.05, 0.2) + E.pulse(b, 86.5, 0.05, 0.2))
                                                            - 0.35 * E.smooth(E.prog(b, b_fly, b_fly + 0.2)), 0,
                                                            math.pi / 2 + 0.5 * E.smooth(E.prog(b, b_fly - 0.2, b_fly + 0.1))),
              init=(0, 0, math.pi / 2))
    for w, sx in wings:                                # folded along the body at rest; beating once it leaves
        A.set_seg(w, 'rotation_euler', 84.0, 90.0, lambda b, sx=sx: (0, sx * (1.25 * (1 - E.smooth(E.prog(b, b_fly - 0.12, b_fly))) +
                  E.smooth(E.prog(b, b_fly - 0.12, b_fly)) * 0.9 * math.sin(2 * math.pi * 5 * (b - b_fly))), 0), init=(0, 1.25 * sx, 0))
    for ob in [bird] + list(bird.children_recursive):
        ob['_vis_range'] = (80.0, 90.0)
