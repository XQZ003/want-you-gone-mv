"""s08 grill."""
















import json
import math
import os
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX

FLOOR = -4.0
RAIL_Y = 12.0
RAIL_Z = -1.5
GX = -6.0            # grill plane
V = 3.16             # conveyor speed (m / beat)
X0 = -0.48           # line position at beat 63
GCELL = 0.18
VP = Vector((GX - 2.4, RAIL_Y + 1.8, RAIL_Z + 2.6))   # v16 r2: where what goes through the field vanishes - up, on and back,
#                                                       in frame from the first crossing (65.0) on


def build(origin):
    S = stage.Set('S08_grill', 62.8, 72.4, origin)
    with S:
        _room(S)
        _grill(S)
        _line(S)
        _cam(S)
        _dress(S)
        S.set_exit((-6.2, 7.5, 0.3), (0, 0, 90))
    return S


def _room(S):
    floor = M.panel_grid('grill_floor', tile=2.0, seam=0.04, base=(0.05, 0.05, 0.056), seam_col=(0.004, 0.004, 0.005),
                         rough=0.25, metal=0.3, vary=0.3)
    wall = M.panel_grid('grill_wall', tile=2.0, seam=0.04, base=(0.06, 0.062, 0.07), seam_col=(0.005, 0.005, 0.006),
                        rough=0.4, metal=0.4, vary=0.3)
    geo.box('g_floor', (30, 30, 0.3), (0, 15, FLOOR - 0.15), mat=floor)
    geo.box('g_back', (30, 0.3, 14), (0, 22, 3), mat=wall)
    geo.box('g_ceil', (30, 30, 0.3), (0, 15, 10), mat=wall)
    geo.box('g_right', (0.3, 30, 14), (12, 15, 3), mat=wall)
    # conveyor: black base + a glowing guide line
    geo.box('conveyor', (30, 1.4, 0.35), (4, RAIL_Y, RAIL_Z - 0.2), mat=M.black_metal())
    geo.box('conveyor_line', (30, 0.05, 0.03), (4, RAIL_Y - 0.72, RAIL_Z - 0.02), mat=M.emit('conv_line', (1, 1, 1), 5.0))
    geo.light('g_top', 'AREA', (0, RAIL_Y - 3, 8), geo.look_rot(Vector((0, 0.4, -1))), energy=2500, color=(1, 0.96, 0.9),
              size=12, shadow=True)
    geo.light('g_fill', 'AREA', (4, 0, 2), geo.look_rot(Vector((0, 1, -0.1))), energy=300, color=(0.8, 0.85, 1.0), size=8,
              shadow=False)
    geo.box('g_haze', (30, 30, 14), (0, 15, 3), mat=M.volume('haze_grill', (0.9, 0.95, 1.0), 0.0065, 0.3))


def _grill_mat():
    name = 'grill_field'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise')
    nz.name = 'NZ'
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 1.2
    nz.inputs['Detail'].default_value = 3.0
    nz.inputs['Distortion'].default_value = 0.4
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    # fine sparkling particles
    vo = N.new('ShaderNodeTexVoronoi')
    vo.name = 'VO'
    vo.voronoi_dimensions = '4D'
    vo.feature = 'F1'
    vo.inputs['Scale'].default_value = 40.0
    Lk(tc.outputs['Object'], vo.inputs['Vector'])
    sp = N.new('ShaderNodeMapRange')
    sp.inputs['From Min'].default_value = 0.0
    sp.inputs['From Max'].default_value = 0.08
    sp.inputs['To Min'].default_value = 1.0
    sp.inputs['To Max'].default_value = 0.0
    Lk(vo.outputs['Distance'], sp.inputs['Value'])
    cr = N.new('ShaderNodeMapRange')
    cr.inputs['From Min'].default_value = 0.55
    cr.inputs['From Max'].default_value = 0.85
    Lk(nz.outputs[0], cr.inputs['Value'])
    add = N.new('ShaderNodeMath')
    add.operation = 'ADD'
    Lk(cr.outputs['Result'], add.inputs[0])
    Lk(sp.outputs['Result'], add.inputs[1])
    em = N.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.35, 0.8, 1.0, 1)
    ms = N.new('ShaderNodeMath')
    ms.operation = 'MULTIPLY'
    ms.inputs[1].default_value = 2.5
    Lk(add.outputs[0], ms.inputs[0])
    Lk(ms.outputs[0], em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    fac = N.new('ShaderNodeMath')
    fac.operation = 'MULTIPLY_ADD'
    fac.inputs[1].default_value = 0.16
    fac.inputs[2].default_value = 0.015
    fac.use_clamp = True
    Lk(add.outputs[0], fac.inputs[0])
    Lk(fac.outputs[0], mx.inputs[0])
    Lk(tr.outputs[0], mx.inputs[1])
    Lk(em.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    M._CACHE[name] = m
    return m


def _grill(S):
    gm = _grill_mat()
    field = geo.plane('grill_field', 28.5, 12.0, (GX, 15.75, 2.0), geo.axes_rot((0, 1, 0), (0, 0, 1)), gm)
    A.set_seg(gm.node_tree, 'nodes["NZ"].inputs["W"].default_value', 62.8, 72.4, lambda b: b * 0.8)
    A.set_seg(gm.node_tree, 'nodes["VO"].inputs["W"].default_value', 62.8, 72.4, lambda b: b * 1.5)
    frame_m = M.pbr('grill_frame', base=(0.05, 0.05, 0.055), rough=0.3, metal=0.7)
    emit_bar = M.emit('grill_bar', (0.4, 0.85, 1.0), 12.0)
    for z in (FLOOR + 0.1, 8.1):
        geo.box(f'grill_bar{z}', (0.3, 28.5, 0.2), (GX, 15.75, z), mat=frame_m)
        geo.box(f'grill_emit{z}', (0.1, 28.5, 0.06), (GX, 15.75, z + (0.12 if z < 0 else -0.12)), mat=emit_bar)
    geo.light('grill_glow', 'AREA', (GX + 0.3, 12, 2), geo.look_rot(Vector((1, 0, 0))), energy=800, color=(0.4, 0.85, 1.0),
              size=10, shadow=False)


def _fizzle_fns(b_cross, rnd):
    """returns (loc_offset(b), scale(b), alpha(b), glow(b)) for an element crossing the grill at b_cross"""
    rise = rnd.uniform(1.2, 2.4)
    drift = Vector((rnd.uniform(-0.6, -0.1), rnd.uniform(-0.4, 0.4), 0))
    dur = rnd.uniform(0.9, 1.4)

    def off(b):
        t = max(0.0, b - b_cross)
        return drift * t + Vector((0, 0, rise * t * t / dur))

    def sc(b):
        t = max(0.0, b - b_cross)
        return max(0.001, 1 - E.in_cubic(min(1.0, t / dur)))

    def al(b):
        t = max(0.0, b - b_cross)
        return 1 - E.smooth(min(1.0, t / dur))

    def gl(b):
        return 5.0 * E.pulse(b, b_cross, 0.02, 0.35)
    return off, sc, al, gl


def _line(S):
    if not D.lyrics_enabled():
        return
    words, beats = D.words(11)
    s_gap = 1.7
    g = D.glyph_cells(11)
    gone_w = g['w'] * GCELL
    s = [i * s_gap for i in range(len(words))]
    rnd = random.Random(33)
    # conveyor position: GONE's left edge meets the grill at 67.8 (then burns through on the held note)
    x0 = GX - s[-1] + V * (67.8 - 63.0)

    def line_x(b):
        return x0 - V * (b - 63.0)
    _cargo(S, s, line_x, x0, beats, rnd)
    # GONE out of cubes
    b_g = beats[-1]
    cube_m = T.text_mat('gone_cube', (0.95, 0.95, 0.94), emit_str=0.4, emit_color=(0.4, 0.85, 1.0), coat=0.5, rough=0.25)
    H = g['h']
    cols = {}
    for n, (cx, cy, li) in enumerate(g['cells']):
        lx = s[-1] + (cx + 0.5) * GCELL
        lz = (cy + 0.5) * GCELL
        bc = 63.0 + (x0 + lx - GX) / V
        b0 = b_g - 0.2 + li * 0.07 + rnd.uniform(0, 0.12)
        off, sc, al, gl = _fizzle_fns(bc, rnd)
        cube = geo.box(f'gone{n}', (GCELL * 0.9, GCELL * 0.9, GCELL * 0.9), (0, 0, 0), mat=cube_m, bev=0.012, seg=1)
        cube['alpha'] = 1.0
        cube['glow'] = 0.0
        drop = rnd.uniform(1.5, 3.0)

        def loc(x, lx=lx, lz=lz, b0=b0, off=off, bc=bc, drop=drop):
            p = Vector((line_x(x) + lx, RAIL_Y, RAIL_Z + lz))
            if x < b0 + 1.0:
                q = E.spring(x - b0, 0.45, 0.55) if x > b0 else 0.0
                p.z += drop * (1 - q)
            if x > bc:
                p = p + off(x)
            return tuple(p)
        A.set_seg(cube, 'location', b0 - 0.1, bc + 1.6, loc, init=loc(b0 - 0.1))
        A.set_seg(cube, 'scale', bc, bc + 1.6, lambda x, sc=sc: (sc(x),) * 3)
        A.set_seg(cube, '["alpha"]', b0, bc + 1.6, lambda x, b0=b0, al=al, bc=bc: E.smooth(E.prog(x, b0, b0 + 0.1)) *
                  (al(x) if x > bc else 1.0), init=0.0)
        A.set_seg(cube, '["glow"]', bc - 0.1, bc + 1.6, gl, init=0.0)
        spin = Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))
        A.set_seg(cube, 'rotation_euler', bc, bc + 1.6, lambda x, spin=spin, bc=bc: tuple(spin * max(0, x - bc)))
        cube['_vis_range'] = (b0 - 0.1, bc + 1.6)
        cols.setdefault(cx, []).append((lz, bc))
    # v16 (W3): one spark burst per column of cells, as tall as that column of the letter, when it reaches the field
    for cx, cells in sorted(cols.items()):
        zs = [z for z, _ in cells]
        bc = sum(b_ for _, b_ in cells) / len(cells)
        mid = (min(zs) + max(zs)) / 2
        _sparks(f'gz{cx}', (GX, RAIL_Y, RAIL_Z + mid), (0.25, max(zs) - min(zs) + GCELL), bc, len(cells) / 6.0, 1500 + cx)


def _cam(S):
    k = S.key
    # v5: truck with the conveyor, a slow pass while GONE burns through, then the long turn into the grill
    k(64.3, (0.0, 1.5, 0.1), (0, RAIL_Y, -0.8), lens=26, fstop=5.6)
    k(66.0, (-1.8, 3.4, -0.1), (-2.5, RAIL_Y, -0.8), lens=30, fstop=4.5)
    k(67.7, (-3.6, 4.45, -0.28), (-5.5, RAIL_Y, -0.45), lens=32, fstop=4.0)
    k(69.6, (-4.1, 5.05, -0.2), (-5.9, RAIL_Y, -0.38), lens=33, fstop=4.0)             # v7 (G6) held while GONE burns; v8: a slow push
    k(70.4, (-4.7, 5.6, 0.0), (-9.5, 10.0, 0.1), lens=30, fstop=5.0)
    k(71.2, (-5.5, 6.9, 0.22), (-14, 8.2, 0.35), lens=28, fstop=5.6)
    k(72.0, (-6.6, 7.5, 0.3), (-20, 7.5, 0.3), lens=26, fstop=5.6)
    # v8 (G1): a softer arrival in the hold and a slow start out of it (the user: the camera 'stops too forcibly')
    C.accent(67.7, 0.6)
    C.accent(69.6, 0.45)


def _sparks(name, centre, extent, b, weight, seed):
    """the fizzle where one piece meets the field: a cyan flash of sparks and a few dark ash flakes, sized by the piece's
    cross-section (extent = its size along Y and Z) and counted by its share of the object (weight 0..1)"""
    n = max(3, int(round(70 * weight)))
    box = (0.05, max(0.04, extent[0]), max(0.04, extent[1]))
    FX.burst(f'{name}_s', n, centre, b=b, life=0.55, speed=1.6, spread=0.8, direction=(0.5, 0, 1), gravity=-0.6, drag=2.0,
             size=0.018, kind='shard', mat=M.emit('fizz_spark', (0.55, 0.92, 1.0), 26.0), seed=seed, box=box, spin=6.0)
    FX.burst(f'{name}_a', max(2, n // 3), centre, b=b + 0.03, life=1.0, speed=0.6, spread=1.0, direction=(-0.3, 0, 1), gravity=-0.9,
             drag=1.5, size=0.03, kind='shard', mat=M.pbr('ash_black', (0.01, 0.01, 0.01), 0.9), seed=seed + 500, box=box, spin=4.0)


def _cargo(S, s, line_x, x0, beats, rnd):
    """the things she is getting rid of ride the conveyor into the grill, one per sung word: a cube, a turret,
    a test-subject sign, a potato battery, the cake. Each drops onto the belt on its word and comes apart at the field."""
    from .. import fracture as FR
    z0 = RAIL_Z

    def make(i):
        if i == 0:
            return P.storage_cube('cargo_cube', 0.7, loc=(0, 0, 0)), 0.36
        if i == 1:
            t = P.turret('cargo_turret', (0, 0, 0), (0, 0, math.radians(-25)), laser_len=0.01)
            t['laser_root'].scale = (1, 0.001, 1)
            return t['root'], 0.0
        if i == 2:
            root = geo.empty('cargo_sign')
            geo.box('cargo_sign_p', (0.9, 0.06, 0.9), (0, 0, 0.5), mat=M.emit('cargo_sign_m', (1.0, 0.97, 0.9), 2.5), bev=0.02, parent=root)
            P.pictogram('cargo_sign_f', 'chell', 0.66, M.pbr('cargo_fig', (0.01, 0.01, 0.012), 0.6), (0, -0.04, 0.17),
                        (math.radians(90), 0, 0), parent=root, depth=0.012)
            geo.box('cargo_sign_leg', (0.06, 0.06, 0.12), (0, 0, 0.0), mat=M.black_metal(), parent=root)
            return root, 0.06
        if i == 3:
            root = geo.empty('cargo_potato')
            geo.sphere('cargo_potato_b', 0.2, (0, 0, 0.16), M.pbr('potato', (0.3, 0.2, 0.09), rough=0.75, bump=0.4, bump_scale=40), 24, 12,
                       parent=root, scale=(1.35, 0.9, 0.8))
            wire = M.pbr('potato_wire', (0.5, 0.05, 0.03), 0.4)
            for sx in (-1, 1):
                geo.curve_tube(f'cargo_potato_w{sx}', [(sx * 0.12, 0, 0.28), (sx * 0.2, 0, 0.5), (sx * 0.06, 0, 0.62)], 0.008, mat=wire,
                               parent=root, res=6)
            geo.sphere('cargo_potato_eye', 0.06, (0, 0, 0.66), M.emit('potato_eye', M.GLADOS, 10.0), 16, 8, parent=root)
            return root, 0.02
        ck = P.cake('cargo_cake', loc=(0, 0, 0), r=0.3, h=0.22)
        return ck['root'], 0.02
    inner = M.emit('fizz_edge', (0.45, 0.85, 1.0), 3.0)       # the cut faces glow cyan: the field is eating them
    for i in range(len(s) - 1):
        root, lift = make(i)
        b = beats[i]
        drop = 2.4

        def loc(x, i=i, b=b, lift=lift):
            p = Vector((line_x(x) + s[i], RAIL_Y, z0 + lift))
            q = E.spring(x - b, 0.4, 0.5) if x > b else 0.0
            p.z += drop * (1 - q)
            return tuple(p)
        rz = root.rotation_euler.z
        res = FR.fracture(root, pieces=(22 if i in (0, 1, 4) else 16), seed=800 + i, inner=inner, name=f'{root.name}_pc')
        pieces = res['pieces']
        R = Matrix.Rotation(rz, 3, 'Z')

        def cross_beat(dx):
            """the beat a point dx (world X offset from the root) is on the plane"""
            return 63.0 + (x0 + s[i] + dx - GX) / V
        mins = [cross_beat((R @ Vector(pc['center'])).x - 0.5 * pc['size'].x) for pc in pieces]
        b_touch = min(mins)
        last = max(cross_beat((R @ Vector(pc['center'])).x) for pc in pieces)
        A.set_seg(root, 'location', b - 0.1, b_touch + 0.02, loc, init=loc(b - 0.1))
        A.set_seg(root, 'scale', b - 0.1, b + 0.06, lambda x, b=b: (E.smooth(E.prog(x, b - 0.1, b + 0.05)),) * 3, init=(0.001,) * 3)
        for ob in [root] + list(root.children_recursive):
            ob['_vis_range'] = (b - 0.15, b_touch)
        proot = res['root']
        proot.rotation_euler = (0, 0, rz)
        A.set_seg(proot, 'location', b_touch - 0.05, last + 1.3, loc, init=loc(b_touch - 0.05))
        proot['_vis_range'] = (b_touch, last + 1.3)
        total = sum(pc['size'].y * pc['size'].z for pc in pieces) or 1.0
        for k_, pc in enumerate(pieces):
            ob = pc['ob']
            c = Vector(pc['center'])
            bp = cross_beat((R @ c).x)
            rnd.uniform(1.0, 2.2), rnd.uniform(-0.35, 0.35)     # v16 r1's rise and side, still drawn: GONE's cubes below
            dur = 0.2 + rnd.uniform(0.7, 1.1)                    # take the same numbers from rnd as before
            spin = Vector((rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-5, 5)))
            jit = random.Random(4100 + 50 * i + k_)
            # v16 r2 (the user: "破碎消失的时候物体碎片希望和gone破碎消失的轨迹差不多，是有一个共同的消失点"): through the
            # plane the piece keeps the belt's speed and curves up and on to the one vanishing point VP (a quadratic Bezier:
            # leaves at 60% of the belt's velocity, lands on VP +- 0.15 m), shrinking to nothing on the way - as GONE's cubes go
            p0 = Vector(loc(bp)) + R @ c
            q = p0 + Vector((-0.3 * V * dur, 0, 0))                # the field takes 40% of its speed; no hook back
            p1 = VP + Vector((jit.uniform(-0.15, 0.15), jit.uniform(-0.15, 0.15), jit.uniform(-0.15, 0.15)))

            def ploc(x, c=c, bp=bp, dur=dur, p0=p0, q=q, p1=p1, loc=loc):
                if x <= bp:
                    return tuple(c)
                u = min(1.0, (x - bp) / dur)
                w = p0 * (1 - u) ** 2 + q * (2 * u * (1 - u)) + p1 * (u * u)
                return tuple(R.transposed() @ (w - Vector(loc(x))))        # local to the pieces' root, which rides on
            A.set_seg(ob, 'location', bp - 0.02, bp + dur + 0.05, ploc, init=tuple(c))
            A.set_seg(ob, 'rotation_euler', bp - 0.02, bp + dur + 0.05,
                      lambda x, bp=bp, spin=spin: tuple(spin * max(0.0, x - bp)), init=(0, 0, 0))
            A.set_seg(ob, 'scale', bp - 0.02, bp + dur + 0.05,
                      lambda x, bp=bp, dur=dur: (max(0.001, 1 - E.in_cubic(E.prog(x, bp + 0.05, bp + dur))),) * 3, init=(1, 1, 1))
            ob['_vis_range'] = (b_touch, bp + dur)
            # where this piece meets the plane (set-local): its centre at that moment
            w = loc(bp)
            hit = Vector(w) + R @ c
            hit.x = GX
            _sparks(f'fz{i}_{k_}', tuple(hit), (pc['size'].y, pc['size'].z), bp, (pc['size'].y * pc['size'].z) / total * len(pieces) / 4.0,
                    900 + 40 * i + k_)
        # the field's light on the thing as it goes through, as strong as what is in the plane
        hit = (GX, RAIL_Y, z0 + 0.5)
        lt = geo.light(f'fizz_l{i}', 'POINT', hit, energy=0.0, color=(0.4, 0.85, 1.0), radius=0.3)
        crossings = [(cross_beat((R @ Vector(pc['center'])).x), pc['size'].y * pc['size'].z / total) for pc in pieces]
        A.set_seg(lt.data, 'energy', b_touch - 0.1, last + 0.6,
                  lambda x, crossings=crossings: 5000 * sum(wt * E.pulse(x, bc, 0.02, 0.25) for bc, wt in crossings), init=0.0)
        lt['_vis_range'] = (b_touch - 0.2, last + 0.7)
        print(f'[s08] v16 cargo {i}: {len(pieces)} pieces, touches {b_touch:.2f}, through {last:.2f}', flush=True)


def _dress(S):
    """hazard signs, emitters that crackle when something is fizzled, motes in the field glow, the long ash of GONE."""
    words, beats = D.words(11)
    blk = M.black_metal()
    # two backlit hazard signs on the back wall
    fig = M.pbr('g_sign_fig', (0.01, 0.01, 0.012), 0.6)
    for i, x in enumerate((1.5, 6.5)):
        sm = M.emit(f'g_sign{i}', (1.0, 0.96, 0.88), 2.2)
        geo.box(f'g_sign_p{i}', (2.4, 0.08, 2.4), (x, 21.8, 3.2), mat=sm, bev=0.04)
        if i == 0:
            P.pictogram('g_sign_f0', 'chell', 1.7, fig, (x - 0.35, 21.74, 2.25), (math.radians(90), 0, 0), depth=0.02)
            for k in range(5):                                   # the field: vertical dashes
                geo.box(f'g_sign_d{k}', (0.07, 0.03, 0.22), (x + 0.6, 21.74, 2.45 + 0.38 * k), mat=fig)
        else:
            geo.box('g_sign_cube', (1.0, 0.03, 1.0), (x, 21.74, 3.0), mat=fig)
            for k, (dx, dz) in enumerate(((-0.75, 0.9), (0.0, 1.05), (0.75, 0.9))):   # it does not come out the other side
                geo.box(f'g_sign_s{k}', (0.1, 0.03, 0.1), (x + dx * 0.6, 21.74, 3.0 + dz), mat=fig)
        geo.light(f'g_sign_l{i}', 'AREA', (x, 21.2, 3.2), geo.look_rot(Vector((0, -1, -0.3))), energy=160, color=(1.0, 0.95, 0.85), size=2.4,
                  shadow=False)
    # emitter housings every 2 m along the field; they crackle on every crossing
    cross = [63.0 + i * 0.538 + 2.11 for i in range(5)] + [67.8 + 0.25 * i for i in range(9)]
    em = FX.pulse_mat('grill_emit_fx', (0.4, 0.85, 1.0), 4.0, 60.0, beats=cross, decay=0.25, b0=62.8, b1=72.4)
    for i in range(13):
        y = 2.5 + i * 2.2
        for z in (FLOOR + 0.28, 7.92):
            geo.box(f'g_em{i}_{z > 0}', (0.5, 0.35, 0.3), (GX, y, z), mat=blk, bev=0.03)
            geo.box(f'g_eml{i}_{z > 0}', (0.52, 0.12, 0.05), (GX, y, z + (0.17 if z < 0 else -0.17)), mat=em)
    FX.dust('grill_dust', (5, 22, 11), 520, (GX + 1.5, 13, 2.0), radius=0.007, drift=(-0.03, 0.0, 0.03), swirl=0.2, seed=8,
            mat=FX.dust_mat('grill_dustm', (0.6, 0.9, 1.0), 0.5))
    # v16 (W3): GONE's sparks are born column by column in _line, where its cubes meet the field
