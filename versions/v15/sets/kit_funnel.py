"""可透视的牵引光柱。局部米制，音乐时间以拍为单位。

在调用方的 ``with S:`` 中构建。实物发射器由 s23 放置一次，本模块提供发光口沿、
两条螺旋、近场照明和随柱上升的碎屑。直接用普通 Python 运行可抽查运动数值。
"""

import math
import random
from typing import NamedTuple


LIP_Z = 1.25
RADIUS = 3.2
PITCH = 10.8
ARC_IDS = (5, 45, 1, 31, 19, 13, 53)
ARC_SEGMENTS = 14


def _unit(x):
    return max(0.0, min(1.0, x))


def _smooth(x):
    x = _unit(x)
    return x * x * (3.0 - 2.0 * x)


def beam_front(beat, b_fire=184.6):
    """射出前为零，之后返回光头高度占柱长的比例。"""
    return 1.0 - (1.0 - _unit((beat - b_fire) / 0.85)) ** 2


def charge_level(beat, b_charge=184.0, b_fire=184.6):
    """驱动口沿与落地反光。起拍前熄灭，射出时短暂达到峰值，随后稳定。"""
    if beat < b_fire:
        u = _unit((beat - b_charge) / (b_fire - b_charge))
        return u ** 1.5 * (0.80 + 0.20 * math.cos(math.tau * u))
    t = beat - b_fire
    return 0.68 + 0.32 * math.exp(-t / 0.24) + 0.44 * (t / 0.085) * math.exp(1 - t / 0.085)


class Grain(NamedTuple):
    luminous: bool
    azimuth: float
    outer: float
    inner: float
    sweep: float
    height: float
    speed: float
    inertia: float
    size: float
    roll: float
    tail: float
    ground_arc: bool


def particle_specs():
    """固定种子。前 58 颗是有短尾的亮粒，后 34 块是受真实灯光照明的碎片。"""
    rnd = random.Random(23184)
    seeds = []
    for i in range(92):
        glow = i < 58
        grain = Grain(
            glow, rnd.uniform(0, math.tau), rnd.uniform(5.2, 10.8), rnd.uniform(0.64, 2.87),
            rnd.uniform(0.98, 1.90), rnd.uniform(0.055, 0.19),
            rnd.uniform(9.5, 24.5) if glow else rnd.uniform(5.8, 15.0), rnd.uniform(0.17, 0.39),
            rnd.uniform(0.025, 0.058) if glow else rnd.uniform(0.075, 0.21),
            rnd.uniform(-2.5, 2.5), rnd.uniform(0.018, 0.052), i in ARC_IDS,
        )
        if grain.ground_arc:
            grain = grain._replace(sweep=grain.sweep * 1.70)
        if glow and i % 3:
            grain = grain._replace(speed=grain.speed * 0.67)
        if i in (61, 68, 74, 83, 89):
            grain = grain._replace(size=max(0.22, grain.size * 1.55))
        seeds.append(grain)
    return tuple(seeds)


def particle_position(grain, beat, b_charge=184.0, b_fire=184.6):
    """粒子中心相对轴线及地板的位置。与逐帧几何使用同一条轨迹。"""
    duration = b_fire - b_charge
    u = _unit((beat - b_charge) / duration)
    eased = _smooth(u)
    # 七颗外圈亮粒先绕过板缝，再汇入轴心，延长它们贴地绕行的时间。
    intake = _smooth(u ** 1.45) if grain.ground_arc else eased
    radius = grain.outer + (grain.inner - grain.outer) * intake
    angle = grain.azimuth + grain.sweep * (0.30 * u + 0.70 * eased)
    # 半径缩到 3.5 米以前已爬上实体口沿。充能与射出在点火处位置、速度连续。
    z = grain.height + (LIP_Z + 0.16) * _smooth((5.05 - radius) / 1.55)
    t = max(0.0, beat - b_fire)
    settle = -math.expm1(-t / grain.inertia)
    initial_omega = 0.30 * grain.sweep / duration
    angle += initial_omega * (0.08 * t + 0.92 * grain.inertia * settle)
    z += grain.speed * (t - grain.inertia * settle)
    return radius * math.cos(angle), radius * math.sin(angle), z


def ground_trail_points(grain, beat, b_charge=184.0, b_fire=184.6):
    """尾到头的 15 个中心采样点，局部坐标与 particle_position 相同。"""
    duration = b_fire - b_charge
    exposure = duration * (0.27 + 0.07 * _unit((grain.outer - 8.0) / 2.8))
    return [particle_position(grain, beat - (1 - row / ARC_SEGMENTS) * exposure, b_charge, b_fire)
            for row in range(ARC_SEGMENTS + 1)]


def _ribbon(name, root, material, height, radius, offset, half_width):
    import bpy
    from .. import geo

    # 每截面仅铺设带宽范围，两个绕纹之间有实际的几何空隙。UV 跨宽度和全高。
    rows = max(8, math.ceil(height * 6.0))
    columns = 5
    verts = []
    uv = []
    faces = []
    for row in range(rows + 1):
        v = row / rows
        z = height * v
        phase = math.tau * z / PITCH + offset + 0.15 * math.sin(z * 0.28)
        for column in range(columns):
            u = column / (columns - 1)
            angle = phase + (2 * u - 1) * half_width
            verts.append((radius * math.cos(angle), radius * math.sin(angle), z))
            uv.append((u, v))
            if row < rows and column < columns - 1:
                i = row * columns + column
                faces.append((i, i + 1, i + columns + 1, i + columns))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Strand')
    layer.data.foreach_set('uv', [c for loop in mesh.loops for c in uv[loop.vertex_index]])
    ob = geo.obj(name, mesh, loc=(0, 0, LIP_Z), mat=material, parent=root)
    ob.visible_shadow = False
    return ob


def beam_material():
    """共享光带材质。UV.x 控制软边，UV.y 是归一化高度，物体 Alpha 是当前光头。"""
    from .. import mat as M

    name = 'a1r2_funnel_ion_ribbon'
    if name in M._CACHE:
        return M._CACHE[name]
    mat, nt, out = M._new(name)
    nodes = nt.nodes
    link = nt.links.new

    def calc(op, a, b):
        node = nodes.new('ShaderNodeMath')
        node.operation = op
        for i, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                node.inputs[i].default_value = value
            else:
                link(value, node.inputs[i])
        return node.outputs[0]

    coords = nodes.new('ShaderNodeSeparateXYZ')
    link(nodes.new('ShaderNodeTexCoord').outputs['UV'], coords.inputs[0])
    # 横向正弦在两边归零，核是窄青蓝，外翼由钴蓝渐隐至全透明。
    angle = calc('MULTIPLY', coords.outputs['X'], math.pi)
    sine = nodes.new('ShaderNodeMath')
    sine.operation = 'SINE'
    link(angle, sine.inputs[0])
    across = calc('MAXIMUM', sine.outputs[0], 0.0)
    core = calc('POWER', across, 9.0)
    obj_info = nodes.new('ShaderNodeObjectInfo')
    front = nodes.new('ShaderNodeMapRange')
    front.interpolation_type = 'SMOOTHSTEP'
    front.inputs['From Max'].default_value = 0.018
    link(calc('SUBTRACT', obj_info.outputs['Alpha'], coords.outputs['Y']), front.inputs['Value'])
    back = nodes.new('ShaderNodeNewGeometry').outputs['Backfacing']
    viewing_side = calc('SUBTRACT', 1.0, calc('MULTIPLY', back, 0.53))
    alpha = calc('MULTIPLY', calc('POWER', across, 1.55), front.outputs['Result'])
    alpha = calc('MULTIPLY', calc('MULTIPLY', alpha, viewing_side), obj_info.outputs['Color'])
    colors = nodes.new('ShaderNodeMixRGB')
    colors.inputs[1].default_value = (0.009, 0.090, 0.86, 1)
    colors.inputs[2].default_value = (0.17, 0.67, 1.0, 1)
    link(core, colors.inputs[0])
    emission = nodes.new('ShaderNodeEmission')
    link(colors.outputs[0], emission.inputs['Color'])
    emission.inputs['Strength'].default_value = 3.6
    mix = nodes.new('ShaderNodeMixShader')
    link(alpha, mix.inputs[0])
    link(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'
    mat.use_backface_culling = False
    M._CACHE[name] = mat
    return mat


def _particle_vertices(grain, beat, b_charge, b_fire, ceiling):
    from mathutils import Vector

    center = Vector(particle_position(grain, beat, b_charge, b_fire))
    radius = grain.size * _smooth((ceiling - center.z) / 2.5)
    if grain.luminous:
        radius *= _smooth((beat - b_charge) / (0.22 * (b_fire - b_charge)))
        previous = Vector(particle_position(grain, beat - grain.tail * 0.27, b_charge, b_fire))
        delta = center - previous
        direction = delta.normalized() if delta.length > 0.0001 else Vector((0, 0, 1))
        # 上升时只保留数个粒径的余辉。弯曲的地面尾迹在独立网格中求值。
        tail_length = min(delta.length, radius * (2.4 + 32.0 * grain.tail))
        previous = center - direction * tail_length
        ref = (0, 1, 0) if abs(direction.x) > 0.85 else (1, 0, 0)
        x = direction.cross(Vector(ref)).normalized() * radius
        y = direction.cross(x)
        # 尾迹跟随同一粒子刚刚经过的位置，平放的旋纹会随上升转向。
        base = center - direction * (tail_length * 0.17)
        return (center + direction * radius, base + x, base + y, base - x, base - y, previous)

    spin = grain.azimuth + grain.roll * max(0.0, beat - b_charge)
    tilt = 0.12 + 1.22 * math.sin(spin * 1.35) * _smooth((beat - b_fire) / 0.45)
    x = Vector((math.cos(spin), math.sin(spin), 0.0)) * radius
    y = Vector((-math.sin(spin) * math.cos(tilt), math.cos(spin) * math.cos(tilt), math.sin(tilt))) * radius
    z = Vector((math.sin(spin) * math.sin(tilt), -math.cos(spin) * math.sin(tilt), math.cos(tilt))) * radius
    x *= 1.0 + 0.34 * math.sin(grain.azimuth)
    y *= 1.0 + 0.51 * math.cos(grain.azimuth)
    z *= 1.0 + 0.48 * math.sin(grain.azimuth * 2.0)
    return (center + z * 0.30, center + x * 1.6, center + y * 0.63,
            center - x * 1.1 + y * 0.29, center - y * 0.79, center - z * 0.22)


def _particles(S, root, seeds, b_charge, b_fire, ceiling):
    import bpy
    from .. import geo, mat as M, tb

    name = 'a1r2_funnel_grains'
    facets = ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
              (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4))
    mats = [M.emit('a1r2_funnel_ions', (0.085, 0.48, 1.0), 3.3),
            M.pbr('a1r2_funnel_shale', (0.25, 0.28, 0.28), rough=0.74),
            M.pbr('a1r2_funnel_spalls', (0.20, 0.23, 0.26), rough=0.38, metal=0.71),
            M.emit('a1r2_funnel_cool_dust', (0.075, 0.34, 0.74), 1.45),
            M.pbr('a1r2_funnel_broken_edge', (0.52, 0.54, 0.52), rough=0.63)]
    first = math.floor(tb.fr(b_charge))
    last = math.ceil(tb.fr(S.b1 + S.margin))

    def vertices(frame):
        beat = tb.bt(frame)
        return [v for g in seeds for v in _particle_vertices(g, beat, b_charge, b_fire, ceiling)]

    faces = [tuple(i * 6 + k for k in f) for i in range(len(seeds)) for f in facets]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices(first), [], faces)
    mesh.update()
    ob = geo.obj(name, mesh, mat=mats, parent=root)
    for i, grain in enumerate(seeds):
        if grain.luminous:
            body = 0 if grain.ground_arc or i % 3 == 0 else 3
        else:
            body = 1 + i % 2
        for f in range(len(facets)):
            cut_face = not grain.luminous and (f + i) % 5 == 0
            mesh.polygons[i * len(facets) + f].material_index = 4 if cut_face else body
    _bake_vertices(ob, vertices, first, last)
    ob['_vis_range'] = (b_charge, S.b1 + S.margin)
    return ob


def _bake_vertices(ob, vertices, first, last):
    from .. import anim as A, tb

    # 同拓扑点缓存：一条求值时间曲线驱动所有碎屑。渲染时无需 Python 回调及外部缓存。
    ob.shape_key_add(name=f'f{first}', from_mix=False)
    keys = ob.data.shape_keys
    keys.use_relative = False
    for f in range(first + 1, last + 1):
        key = ob.shape_key_add(name=f'f{f}', from_mix=False)
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', [c for v in vertices(f) for c in v])
    keys.key_blocks[0].interpolation = 'KEY_LINEAR'
    step = keys.key_blocks[1].frame - keys.key_blocks[0].frame
    A.set_seg(keys, 'eval_time', tb.bt(first), tb.bt(last), lambda b: (tb.fr(b) - first) * step, init=0)


def _ground_trails(root, seeds, b_charge, b_fire, end):
    import bpy
    from .. import geo, tb

    duration = b_fire - b_charge
    fade_end = min(end, b_fire + duration * 0.26)
    first = math.floor(tb.fr(b_charge))
    last = math.ceil(tb.fr(fade_end))
    stride = 2 * (ARC_SEGMENTS + 1)

    def vertices(frame):
        beat = tb.bt(frame)
        fade = _smooth((beat - b_charge) / (0.15 * duration)) * _smooth((fade_end - beat) / (0.26 * duration))
        result = []
        for i in ARC_IDS:
            grain = seeds[i]
            centers = ground_trail_points(grain, beat, b_charge, b_fire)
            for row, (x, y, z) in enumerate(centers):
                before = centers[max(0, row - 1)]
                after = centers[min(ARC_SEGMENTS, row + 1)]
                dx, dy = after[0] - before[0], after[1] - before[1]
                length = math.hypot(dx, dy)
                u = row / ARC_SEGMENTS
                width = (0.086 + 1.2 * grain.size) * fade * u ** 0.65 * (1 - 0.68 * u ** 6)
                nx, ny = (-dy / length, dx / length) if length else (0.0, 0.0)
                result.extend(((x + nx * width, y + ny * width, z), (x - nx * width, y - ny * width, z)))
        return result

    faces = []
    for i in range(len(ARC_IDS)):
        for row in range(ARC_SEGMENTS):
            n = i * stride + 2 * row
            faces.append((n, n + 1, n + 3, n + 2))
    name = 'a1r2_funnel_ground_arcs'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices(first), [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Across')
    layer.data.foreach_set('uv', [value for loop in mesh.loops for value in (loop.vertex_index % 2, 0.0)])
    ob = geo.obj(name, mesh, mat=beam_material(), parent=root)
    ob.color = (0.85, 0.85, 0.85, 1.0)
    ob.visible_shadow = False
    _bake_vertices(ob, vertices, first, last)
    ob['_vis_range'] = (b_charge, fade_end)
    return ob


def build_funnel_fx(S, axis_xy, z_floor, b_charge=184.0, b_fire=184.6, z_top=96.0):
    """z_top 是场景局部坐标中的绝对标高。返回 root、beam、ring、base_light、
    shaft_lights、particles、seeds、ground_trails。粒子本体每颗六顶点；另七道弧尾
    依 ARC_IDS 排序，每道 15 对横截面顶点，中点可与 ground_trail_points 对照。
    """
    from .. import anim as A, geo, mat as M

    if not b_charge < b_fire < S.b1 + S.margin or z_top <= z_floor + LIP_Z:
        raise ValueError('须先充能再射出，射出须早于场景结束，柱顶须高于口沿')
    end = S.b1 + S.margin
    height = z_top - z_floor - LIP_Z
    root = geo.empty('a1r2_funnel', (axis_xy[0], axis_xy[1], z_floor))
    strands = []
    material = beam_material()
    for tag, radius, azimuth, width, opacity in (
        ('primary', RADIUS, -0.75, 0.48, 0.72), ('secondary', RADIUS * 0.93, 2.45, 0.31, 0.44)
    ):
        ob = _ribbon('a1r2_funnel_' + tag, root, material, height, radius, azimuth, width)
        ob.color = (opacity, opacity, opacity, 0)
        A.set_seg(ob, 'color', b_fire, min(end, b_fire + 0.85),
                  lambda b, p=opacity: (p, p, p, beam_front(b, b_fire)), init=tuple(ob.color))
        # 转动方向使纹样向上行进，带宽与螺距在点火期间也保持米制尺寸。
        A.set_seg(ob, 'rotation_euler', b_fire, end, lambda b: (0, 0, -1.75 * (b - b_fire)), init=(0, 0, 0))
        strands.append(ob)

    enamel = M.pbr(root.name + '_lip', (0.12, 0.16, 0.19), rough=0.31, metal=0.47,
                   emit=(0.035, 0.38, 1.0), emit_str=0.0)
    ring = geo.torus('a1r2_funnel_lip', 3.50, 0.085, (0, 0, LIP_Z), mat=enamel, seg=96, rseg=10, parent=root)
    socket = next(n for n in enamel.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
    A.set_seg(enamel.node_tree, socket.path_from_id('default_value'), b_charge, end,
              lambda b: 5.4 * charge_level(b, b_charge, b_fire), init=0)

    blue = (0.075, 0.38, 1.0)
    base = geo.light('a1r2_funnel_floor_glint', 'POINT', (-1.75, 0.25, 2.05),
                     energy=0, color=blue, radius=0.55, parent=root)
    base.data.use_custom_distance = True
    base.data.cutoff_distance = 11.0
    A.set_seg(base.data, 'energy', b_charge, end, lambda b: 2600 * charge_level(b, b_charge, b_fire), init=0)

    lamps = []
    for tag, start, direction, reach, spread, watts in (
        ('underside', (-2.40, -0.9, 1.67), (0.19, 0.06, 1.0), 23.0, 24.0, 6200),
        ('steel_rake', (2.05, 0.8, LIP_Z + min(13.0, 0.25 * height)), (0.59, 0.18, 1.0), 26.0, 18.0, 8200),
    ):
        lamp = geo.light('a1r2_funnel_' + tag, 'SPOT', start, geo.look_rot(direction), energy=0,
                         color=blue, spot=spread, blend=0.77, radius=0.55, parent=root)
        lamp.data.use_custom_distance = True
        lamp.data.cutoff_distance = reach
        h = (start[2] - LIP_Z) / height
        A.set_seg(lamp.data, 'energy', b_fire, end,
                  lambda b, frac=h, power=watts: power * _smooth((beam_front(b, b_fire) - frac) / 0.11), init=0)
        lamps.append(lamp)

    seeds = particle_specs()
    particles = _particles(S, root, seeds, b_charge, b_fire, height + LIP_Z)
    ground_trails = _ground_trails(root, seeds, b_charge, b_fire, end)
    return dict(root=root, beam=tuple(strands), ring=ring, base_light=base,
                shaft_lights=tuple(lamps), particles=particles, seeds=seeds, ground_trails=ground_trails)


def motion_metrics(b_charge=184.0, b_fire=184.6):
    """纯数值抽查全部粒子。位置为米，速度为米/拍，角位移为弧度。"""
    def xy_speed(grain, beat):
        dt = 0.0001
        p = particle_position(grain, beat, b_charge, b_fire)
        q = particle_position(grain, beat + dt, b_charge, b_fire)
        return math.hypot(q[0] - p[0], q[1] - p[1]) / dt

    seeds = particle_specs()
    arcs = [ground_trail_points(seeds[i], b_charge + (b_fire - b_charge) * 2 / 3, b_charge, b_fire)
            for i in ARC_IDS]
    turns = [(math.atan2(p[-1][1], p[-1][0]) - math.atan2(p[0][1], p[0][0])) % math.tau for p in arcs]
    return dict(
        grains=len(seeds), charged_radii=[min(g.inner for g in seeds), max(g.inner for g in seeds)],
        ground_arcs=len(arcs), ground_arc_turn_degrees=[math.degrees(min(turns)), math.degrees(max(turns))],
        minimum_inward_motion=min(g.outer - g.inner for g in seeds), minimum_turn=min(g.sweep for g in seeds),
        maximum_xy_speed_ratio=max(xy_speed(g, b_fire + 0.8) / xy_speed(g, b_fire + 0.05) for g in seeds),
        minimum_rise_by_fire_plus_08=min(particle_position(g, b_fire + 0.8, b_charge, b_fire)[2]
                                          - particle_position(g, b_fire, b_charge, b_fire)[2] for g in seeds),
        ring_before_charge=charge_level(b_charge - 0.01, b_charge, b_fire),
        beam_before_fire=beam_front(b_fire - 0.01, b_fire), beam_after_02=beam_front(b_fire + 0.2, b_fire),
    )


if __name__ == '__main__':
    import json
    print(json.dumps(motion_metrics(), indent=2))
