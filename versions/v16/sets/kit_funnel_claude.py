"""v16 (W6, the user: "上升光柱的特效效果可以加强加多，让你和astra各做一版精品光柱特效让我选择"): Claude's Excursion Funnel.

Same interface as kit_funnel (A1R2) and kit_funnel_astra: build_funnel_fx(S, axis_xy, z_floor, b_charge, b_fire, z_top),
built inside the caller's `with S:`; music time in beats, metres in the set's local frame.

What it is made of, outside in:
  shell    - a see-through cylinder (r 3.2) whose glow lives on its grazing edges and in long streaks that flow up the
             column (an object-space noise stretched 16x along Z, scrolled upward). From outside it reads as a column of
             moving light; from inside, as walls of light streaming past.
  ribbons  - three helical bands (A1R2's ion ribbon material), denser than v15's two.
  rings    - an energy ring leaves the emitter every half beat at 45 m/beat and climbs the column, fading with height.
             Early in the climb they overtake the camera; after ~190 the camera overtakes them - either way each ring
             is a bright hoop sweeping past the lens: the column's own speed marks.
  lights   - each ring carries a point light, so a band of blue light runs up the shaft walls with it.
  core     - a thin white-blue filament on the axis, flickering with the flow.
  motes    - two populations of glowing grains spiralling up: 240 spread over the whole column (they fill it from the
             bottom as the beam fires) and 300 kept round the camera (a window from 15 m below it to 40 m above it -
             they move at their own speeds, 25-70 m/beat, so some fall behind and some race ahead of us; a grain that
             leaves the window wraps to the far end of it, out of sight).
  debris   - 48 dark flakes and chips round the camera too, slower (8-20 m/beat): they stream down past us.
  charge   - 184.0-184.6: the lip glows up (A1R2's charge curve), the motes are sucked in a tightening swirl over the
             emitter; on b_fire the shell, core and ribbons shoot up to z_top in 0.7 beat.
"""
import math
import random

from mathutils import Euler, Vector

from .kit_funnel import LIP_Z, RADIUS, charge_level, _ribbon, beam_material, _bake_vertices

FRONT_BEATS = 0.7
RING_EVERY, RING_SPEED = 0.5, 45.0
WIN_BELOW, WIN_ABOVE = 15.0, 40.0


def front(beat, b_fire):
    """0 before the fire, then the share of the column the beam has reached"""
    u = max(0.0, min(1.0, (beat - b_fire) / FRONT_BEATS))
    return 1.0 - (1.0 - u) ** 3


def _flow_material(name, color, base_alpha, edge_alpha, strength, stretch, flow_rate, b0, b1):
    """emission + transparency: alpha from the grazing angle (edges glow) and from streaks flowing up the column"""
    from .. import anim as A, mat as M
    mat, nt, out = M._new(name)
    nodes, link = nt.nodes, nt.links.new

    def math_node(op, a, b=None):
        n = nodes.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]
    tc = nodes.new('ShaderNodeTexCoord')
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0 / stretch)
    link(tc.outputs['Object'], mp.inputs['Vector'])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.6
    noise.inputs['Detail'].default_value = 3.0
    link(mp.outputs['Vector'], noise.inputs['Vector'])
    streak = nodes.new('ShaderNodeMapRange')
    streak.inputs['From Min'].default_value = 0.48
    streak.inputs['From Max'].default_value = 0.78
    link(noise.outputs['Fac'], streak.inputs['Value'])
    lw = nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    edge = math_node('POWER', lw.outputs['Facing'], 1.6)
    s = streak.outputs['Result']
    alpha = math_node('ADD', base_alpha, math_node('MULTIPLY', edge_alpha, math_node('MULTIPLY', edge, math_node('ADD', 0.35, math_node('MULTIPLY', s, 0.65)))))
    alpha = math_node('MULTIPLY', math_node('MINIMUM', alpha, 1.0), nodes.new('ShaderNodeObjectInfo').outputs['Alpha'])
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    link(math_node('MULTIPLY', strength, math_node('ADD', 0.45, s)), em.inputs['Strength'])
    mix = nodes.new('ShaderNodeMixShader')
    link(alpha, mix.inputs[0])
    link(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    link(em.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'
    mat.use_backface_culling = False
    # the flow: the streaks scroll up the column (object space, metres per beat before the stretch)
    sock = mp.inputs['Location']
    A.set_seg(nt, sock.path_from_id('default_value'), b0, b1, lambda b: (0.0, 0.0, -flow_rate * (b - b0) / stretch), init=(0, 0, 0))
    return mat


def build_funnel_fx(S, axis_xy, z_floor, b_charge=184.0, b_fire=184.6, z_top=96.0):
    import bpy
    from .. import anim as A, geo, mat as M, tb, ease as E
    from .s23_funnel import cam_z
    end = S.b1 + S.margin
    height = z_top - z_floor - LIP_Z
    root = geo.empty('cl_funnel', (axis_xy[0], axis_xy[1], z_floor))
    beam_h = lambda b: max(0.001, front(b, b_fire))

    # ---- shell and core: they rise with the front (scale Z about their base on the lip)
    shell_m = _flow_material('cl_funnel_shell', (0.10, 0.46, 1.0), 0.012, 0.42, 3.4, 16.0, 34.0, b_fire, end)
    shell = geo.cyl('cl_funnel_shell', RADIUS, height, 96, (0, 0, LIP_Z), mat=shell_m, cap=False, z0=0.0, parent=root)
    shell.visible_shadow = False
    inner = geo.cyl('cl_funnel_inner', 1.15, height, 64, (0, 0, LIP_Z), mat=_flow_material(
        'cl_funnel_inner', (0.16, 0.6, 1.0), 0.0, 0.26, 2.4, 10.0, 52.0, b_fire, end), cap=False, z0=0.0, parent=root)
    inner.visible_shadow = False
    core_m = _flow_material('cl_funnel_core', (0.62, 0.86, 1.0), 0.5, 0.4, 5.0, 6.0, 70.0, b_fire, end)
    core = geo.cyl('cl_funnel_core', 0.07, height, 16, (0, 0, LIP_Z), mat=core_m, cap=False, z0=0.0, parent=root)
    core.visible_shadow = False
    for ob in (shell, inner, core):
        A.set_seg(ob, 'scale', b_fire - 0.02, b_fire + FRONT_BEATS + 0.05, lambda b: (1.0, 1.0, beam_h(b)), init=(1, 1, 0.001))
        ob['_vis_range'] = (b_fire - 0.02, end)
    # the camera comes onto the axis for the portal (191.9 ->): the core and the inner sleeve step aside (fade out)
    for ob, b0_ in ((core, 191.55), (inner, 191.75)):
        A.set_seg(ob, 'color', b0_ - 0.05, b0_ + 0.4, lambda b, b0_=b0_: (1, 1, 1, 1 - E.smooth(E.prog(b, b0_, b0_ + 0.35))), init=(1, 1, 1, 1))

    # ---- three helical ribbons (A1R2's material: object alpha is the front)
    strands = []
    for tag, radius, azimuth, width, opacity, spin in (('a', RADIUS * 0.98, -0.75, 0.42, 0.8, -1.75), ('b', RADIUS * 0.86, 1.35, 0.30, 0.55, -2.3),
                                                      ('c', RADIUS * 0.72, 3.4, 0.22, 0.5, -2.9)):
        ob = _ribbon('cl_funnel_rib_' + tag, root, beam_material(), height, radius, azimuth, width)
        ob.color = (opacity, opacity, opacity, 0)
        A.set_seg(ob, 'color', b_fire, b_fire + FRONT_BEATS + 0.1, lambda b, p=opacity: (p, p, p, front(b, b_fire)), init=tuple(ob.color))
        A.set_seg(ob, 'rotation_euler', b_fire, end, lambda b, w=spin: (0, 0, w * (b - b_fire)), init=(0, 0, 0))
        strands.append(ob)

    # ---- the lip and the charge
    lip_m = M.pbr('cl_funnel_lip', (0.12, 0.16, 0.19), rough=0.31, metal=0.47, emit=(0.035, 0.38, 1.0), emit_str=0.0)
    lip = geo.torus('cl_funnel_lip', 3.5, 0.09, (0, 0, LIP_Z), mat=lip_m, seg=96, rseg=10, parent=root)
    sock = next(n for n in lip_m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
    A.set_seg(lip_m.node_tree, sock.path_from_id('default_value'), b_charge, end, lambda b: 6.0 * charge_level(b, b_charge, b_fire), init=0)
    glint = geo.light('cl_funnel_glint', 'POINT', (0, 0, LIP_Z + 0.8), energy=0, color=(0.075, 0.38, 1.0), radius=0.6, parent=root)
    glint.data.use_custom_distance = True
    glint.data.cutoff_distance = 14.0
    A.set_seg(glint.data, 'energy', b_charge, end, lambda b: 4200 * charge_level(b, b_charge, b_fire), init=0)

    # ---- energy rings, each carrying a light up the shaft
    ring_m = M.emit('cl_funnel_ring', (0.55, 0.85, 1.0), 1.0)
    nt = ring_m.node_tree
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    em = next(n for n in nt.nodes if n.type == 'EMISSION')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 30.0
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(oi.outputs['Color'], sep.inputs[0])
    nt.links.new(sep.outputs[0], mul.inputs[0])
    # a ring right at the lens would white the frame out (it passes 1-2 m from the camera): it dims inside ~5 m
    near = nt.nodes.new('ShaderNodeMapRange')
    near.inputs['From Min'].default_value = 1.0
    near.inputs['From Max'].default_value = 5.0
    near.inputs['To Min'].default_value = 0.08
    nt.links.new(nt.nodes.new('ShaderNodeCameraData').outputs['View Distance'], near.inputs['Value'])
    mul2 = nt.nodes.new('ShaderNodeMath')
    mul2.operation = 'MULTIPLY'
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    nt.links.new(near.outputs['Result'], mul2.inputs[1])
    nt.links.new(mul2.outputs[0], em.inputs['Strength'])
    n_rings = int((end - b_fire) / RING_EVERY)
    for k in range(n_rings):
        bk = b_fire + 0.12 + k * RING_EVERY
        t_top = height / RING_SPEED

        def rz(b, bk=bk):
            return LIP_Z + RING_SPEED * max(0.0, b - bk)

        def level(b, bk=bk):
            if b < bk or b > bk + t_top:
                return 0.0
            u = (b - bk) / t_top
            return min(1.0, (b - bk) / 0.08) * (1.0 - 0.65 * u)
        ring = geo.torus(f'cl_funnel_ring{k}', RADIUS * 1.02, 0.05, (0, 0, LIP_Z), mat=ring_m, seg=96, rseg=6, parent=root)
        ring.visible_shadow = False
        A.set_seg(ring, 'location', bk - 0.02, min(end, bk + t_top + 0.02), lambda b, rz=rz: (0, 0, rz(b)), init=(0, 0, LIP_Z))
        A.set_seg(ring, 'color', bk - 0.02, min(end, bk + t_top + 0.02), lambda b, lv=level: (lv(b), 0, 0, 1), init=(0, 0, 0, 1))
        ring['_vis_range'] = (bk, min(end, bk + t_top))
        lt = geo.light(f'cl_funnel_ring_l{k}', 'POINT', (0, 0, LIP_Z), energy=0.0, color=(0.12, 0.5, 1.0), radius=1.5, parent=root)
        lt.data.use_custom_distance = True
        lt.data.cutoff_distance = 22.0
        lt.data.use_shadow = False
        A.set_seg(lt, 'location', bk - 0.02, min(end, bk + t_top + 0.02), lambda b, rz=rz: (0, 0, rz(b)), init=(0, 0, LIP_Z))
        A.set_seg(lt.data, 'energy', bk - 0.02, min(end, bk + t_top + 0.02), lambda b, lv=level: 26000 * lv(b), init=0.0)
        lt['_vis_range'] = (bk, min(end, bk + t_top))

    # ---- motes and debris (one point cache: a mesh whose vertices are re-written every frame)
    rnd = random.Random(16184)
    base = LIP_Z + 0.3
    first, last = math.floor(tb.fr(b_charge)), math.ceil(tb.fr(end))
    # cam_z is s23-local; this root sits at z_floor
    camz = lambda b: cam_z(b) - z_floor
    cam0 = camz(b_fire)
    motes = []
    for i in range(240):           # whole column
        motes.append(('col', rnd.uniform(0, math.tau), rnd.uniform(0.25, 3.15), rnd.uniform(18.0, 60.0), rnd.uniform(-2.6, -0.8),
                      rnd.uniform(0.0, height / 30.0), rnd.uniform(0.03, 0.075)))
    for i in range(300):           # round the camera
        motes.append(('win', rnd.uniform(0, math.tau), rnd.uniform(0.3, 3.4), rnd.uniform(25.0, 70.0), rnd.uniform(-2.8, -0.8),
                      rnd.uniform(0.0, 1.0), rnd.uniform(0.025, 0.06)))
    chips = []
    for i in range(48):
        chips.append((rnd.uniform(0, math.tau), rnd.uniform(1.6, 3.6), rnd.uniform(8.0, 20.0), rnd.uniform(-1.4, -0.4), rnd.uniform(0.0, 1.0),
                      rnd.uniform(0.08, 0.32), Vector((rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(-6, 6)))))
    W = WIN_BELOW + WIN_ABOVE
    octa = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    octa_f = ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4))
    cube = [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    cube_f = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))

    def mote_pos(m, b):
        kind, a0, r, v, w, ph, size = m
        if b < b_fire:                                   # the charge: sucked in round the lip, low
            u = max(0.0, (b - b_charge) / (b_fire - b_charge))
            rr = r * (1.0 + 1.6 * (1 - u)) + 0.2
            return Vector((rr * math.cos(a0 + 3.0 * u), rr * math.sin(a0 + 3.0 * u), base + 0.4 * u * ph)), 0.4 * u
        t = b - b_fire
        a = a0 + w * t
        if kind == 'col':
            dt = t - ph
            if dt <= 0:
                return Vector((r * math.cos(a), r * math.sin(a), base)), 0.5
            z = base + (v * dt) % height
            return Vector((r * math.cos(a), r * math.sin(a), z)), 1.0
        c = camz(b)
        rel = (ph * W + v * t - (c - cam0)) % W - WIN_BELOW
        z = max(base, c + rel)
        fade = min(1.0, max(0.0, (b - 185.2) / 0.5))
        return Vector((r * math.cos(a), r * math.sin(a), z)), fade

    def chip_pos(ch, b):
        a0, r, v, w, ph, size, spin = ch
        t = max(0.0, b - b_fire)
        c = camz(b)
        rel = (ph * W + v * t - (c - cam0)) % W - WIN_BELOW
        return Vector((r * math.cos(a0 + w * t), r * math.sin(a0 + w * t), max(base, c + rel))), spin * t

    def vertices(frame):
        b = tb.bt(frame)
        out = []
        for m in motes:
            p, s_ = mote_pos(m, b)
            sz = m[6] * max(0.001, s_)
            stretch = 3.5 if b > b_fire else 1.0          # needles along the flow
            out += [(p.x + sz * x, p.y + sz * y, p.z + sz * z * stretch) for x, y, z in octa]
        for ch in chips:
            p, rot = chip_pos(ch, b)
            sz = ch[5] * min(1.0, max(0.0, (b - 185.2) / 0.5))
            R = Euler(tuple(rot)).to_matrix()
            out += [tuple(p + R @ Vector((sz * x, sz * 0.55 * y, sz * 0.18 * z))) for x, y, z in cube]
        return out
    faces = [tuple(i * 6 + k for k in f) for i in range(len(motes)) for f in octa_f]
    o = len(motes) * 6
    faces += [tuple(o + j * 8 + k for k in f) for j in range(len(chips)) for f in cube_f]
    mesh = bpy.data.meshes.new('cl_funnel_grains')
    mesh.from_pydata(vertices(first), [], faces)
    mesh.update()
    mats = [M.emit('cl_funnel_mote', (0.35, 0.78, 1.0), 7.0), M.pbr('cl_funnel_chip', (0.16, 0.18, 0.2), rough=0.5, metal=0.6)]
    grains = geo.obj('cl_funnel_grains', mesh, mat=mats, parent=root)
    n_mote_f = len(motes) * len(octa_f)
    for p in mesh.polygons[n_mote_f:]:
        p.material_index = 1
    grains.visible_shadow = False
    _bake_vertices(grains, vertices, first, last)
    grains['_vis_range'] = (b_charge, end)
    print(f'[kit_funnel_claude] {n_rings} rings, {len(motes)} motes, {len(chips)} chips, column {height:.1f} m', flush=True)
    return dict(root=root, beam=tuple(strands), shell=shell, core=core, ring=lip, base_light=glint, particles=grains)
