"""测试室双面翻板。单位为米，返回的位置均相对 S.root，角度均为弧度。

主控本身是整片刚体。局部 X 穿过板边的两个承轴套；两端点的滑座分处同格的
前后缘。floor_flip_pose 可以取下翻行程上的任意静止姿态，不写入关键帧。
"""
import math
import random
from collections import defaultdict

import bpy

from .. import geo, mat as M
from .s14_pose import xform


_YAW = math.radians(-35)
_C, _S = math.cos(_YAW), math.sin(_YAW)
_PITCH = 2.0
_ARM = 0.95                     # 格心至转轴，承轴套藏在距板边五厘米处
_FACE = 0.085
_FIELD = (-16, 16, -14, 40)
_PIT = (-6, 6, 10.9, 15.4)


def _room_xy(u, v):
    return _C*u - _S*v, _S*u + _C*v


def _touches(x, y, bounds):
    """检验旋转方格与检视范围是否相交，四条分离轴都使用格子的完整边长。"""
    x0, x1, y0, y1 = bounds
    dx, dy = x - (x0+x1)/2, y - (y0+y1)/2
    w, h = (x1-x0)/2, (y1-y0)/2
    c, s = abs(_C), abs(_S)
    return (abs(dx) <= w+c+s and abs(dy) <= h+c+s
            and abs(_C*dx+_S*dy) <= 1+c*w+s*h
            and abs(-_S*dx+_C*dy) <= 1+s*w+c*h)


def _cells():
    x0, x1, y0, y1 = _FIELD
    corners = [(_C*x+_S*y, -_S*x+_C*y) for x in (x0, x1) for y in (y0, y1)]
    us, vs = zip(*corners)
    for row in range(math.floor(min(vs)/2), math.floor(max(vs)/2)+1):
        for col in range(math.floor(min(us)/2), math.floor(max(us)/2)+1):
            u, v = 2*col+1, 2*row+1
            x, y = _room_xy(u, v)
            if _touches(x, y, _FIELD):
                yield row, col, u, v, x, y, _touches(x, y, _PIT)


def _protected(u, v):
    # 保留两行字与按钮周围的负空间；地面粉笔笔画旁不堆碎石。
    x, y = _room_xy(u, v)
    return ((abs(u) < 9.8 and abs(v) < 2.35)
            or (-16.8 < x < -4.5 and -7.2 < y < -3.5)
            or (-5.3 < x < 6.0 and 11.9 < y < 17.7))


def _damp(u, v):
    # 两侧老伸缩缝各有渗水，近景左后角是主积水洼。地面纹理跨格连续。
    basins = ((-6.8, 4.7, 4.4, 2.0, -0.22, 1.15), (7, -5.2, 5.9, 1.8, 0.39, 1.08),
              (-16.7, 17.8, 6.3, 3.4, -0.37, 1.19), (-5.8, 30.2, 4.8, 6.0, 0.28, 1.04),
              (1.4, -15.4, 7.8, 3.7, 0.67, 0.93))
    wet = 0.0
    for a, b, rx, ry, angle, amount in basins:
        c, s = math.cos(angle), math.sin(angle)
        du, dv = u-a, v-b
        d2 = ((c*du+s*dv)/rx)**2 + ((-s*du+c*dv)/ry)**2
        wet = max(wet, amount*math.exp(-0.5*d2))
    # 字区只略受潮，正下方仍能看出旧砖的粗骨料。
    distance = max((abs(u)-7.3)/3.0, (abs(v)-1.35)/1.8)
    return wet*(0.36 + 0.64*max(0.0, min(1.0, distance)))


def _ramp(tree, source, stops):
    node = tree.nodes.new('ShaderNodeValToRGB')
    elements = node.color_ramp.elements
    for i, (position, rgb) in enumerate(stops):
        element = elements[i] if i < 2 else elements.new(position)
        element.position = position
        element.color = (*rgb, 1)
    tree.links.new(source, node.inputs[0])
    return node.outputs[0]


def _ruin_material():
    name = 'a2_floor_old_limestone'
    if name in M._CACHE:
        return M._CACHE[name]
    mat = M.pbr(name, rough=0.86, spec=0.30)
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coord = tree.nodes.new('ShaderNodeUVMap')
    coord.uv_map = '铺设坐标'
    watermap = tree.nodes.new('ShaderNodeUVMap')
    watermap.uv_map = '渗水分布'
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(watermap.outputs[0], split.inputs[0])

    def noise(scale, detail):
        node = tree.nodes.new('ShaderNodeTexNoise')
        node.inputs['Scale'].default_value = scale
        node.inputs['Detail'].default_value = detail
        node.inputs['Roughness'].default_value = 0.68
        tree.links.new(coord.outputs[0], node.inputs['Vector'])
        return node.outputs['Fac']

    grain = noise(1.45, 4.5)
    dry = _ramp(tree, grain, ((0.24, (0.125, 0.130, 0.113)),
                              (0.54, (0.265, 0.271, 0.240)),
                              (0.80, (0.39, 0.386, 0.336))))
    # 慢变水位与石面噪声共同决定潮线。泥边、附着藻及深水各有不同反射。
    border = tree.nodes.new('ShaderNodeMath')
    border.operation = 'MULTIPLY_ADD'
    tree.links.new(noise(0.65, 3.5), border.inputs[0])
    border.inputs[1].default_value = 0.95
    border.inputs[2].default_value = 0.49
    damp = tree.nodes.new('ShaderNodeMath')
    damp.operation = 'MULTIPLY'
    tree.links.new(split.outputs['X'], damp.inputs[0])
    tree.links.new(border.outputs[0], damp.inputs[1])
    wet = _ramp(tree, damp.outputs[0], ((0.22, (0.24, 0.225, 0.174)),
                                       (0.45, (0.124, 0.115, 0.072)),
                                       (0.66, (0.089, 0.106, 0.057)),
                                       (0.86, (0.064, 0.077, 0.067)),
                                       (1.0, (0.074, 0.087, 0.084))))
    mix = tree.nodes.new('ShaderNodeMixRGB')
    weight = _ramp(tree, damp.outputs[0], ((0.12, (0,)*3), (0.81, (1,)*3)))
    tree.links.new(weight, mix.inputs[0])
    tree.links.new(dry, mix.inputs[1])
    tree.links.new(wet, mix.inputs[2])
    tree.links.new(mix.outputs[0], bsdf.inputs['Base Color'])
    rough = _ramp(tree, damp.outputs[0], ((0.18, (0.90,)*3), (0.70, (0.71,)*3),
                                         (0.86, (0.28,)*3), (1.0, (0.17,)*3)))
    tree.links.new(rough, bsdf.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.28
    bump.inputs['Distance'].default_value = 0.0019
    tree.links.new(noise(95, 2), bump.inputs['Height'])
    tree.links.new(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


def _materials():
    return {
        '背': _ruin_material(),
        '瓷': M.pbr('a2_floor_porcelain', (0.58, 0.60, 0.59), rough=0.60, spec=0.27,
                   noise_rough=0.048, noise_scale=83, bump=0.06, bump_scale=165),
        '芯': M.pbr('a2_floor_core', (0.060, 0.069, 0.069), rough=0.69, metal=0.26),
        '轴': M.pbr('a2_floor_bearing', (0.16, 0.17, 0.17), rough=0.40, metal=0.65),
        '裂': M.pbr('a2_floor_fissure', (0.045, 0.047, 0.039), rough=0.97),
        '碴': M.pbr('a2_floor_spall', (0.32, 0.30, 0.246), rough=0.92, noise_rough=0.05),
        '砂': M.pbr('a2_floor_gravel', (0.15, 0.147, 0.119), rough=0.87),
        '藓': M.pbr('a2_floor_moss', (0.088, 0.107, 0.048), rough=0.96),
        '芽': M.pbr('a2_floor_moss_tip', (0.138, 0.151, 0.066), rough=0.93),
    }


def _clip(poly, axis, edge, sign):
    """按格面边缘裁切裂纹丝带，留出真实砖缝。"""
    out = []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        da, db = sign*(a[axis]-edge), sign*(b[axis]-edge)
        if da >= 0:
            out.append(a)
        if da*db < 0:
            t = da/(da-db)
            out.append(tuple(a[i]+(b[i]-a[i])*t for i in (0, 1)))
    return out


def _fractures():
    # 板缝以外的裂线形成三组不同走向的沉降痕，支裂在主裂上生根。
    paths = (
        ((-16,-6), (-10,-4), (-8,-2.5), (-5.2,0.3), (-3.7,3.2), (-3.1,5.8), (0.6,8.4), (2.2,11.5)),
        ((-3.7,3.2), (-6.7,4.2), (-8.0,5.9), (-11.1,7.4)),
        ((0.6,8.4), (2.1,7.7), (4.3,8.2)),
        ((14,-10), (10.6,-8.0), (7.8,-7.3), (6.3,-5.0), (4.3,-3.8), (3.3,-2.8)),
        ((7.8,-7.3), (6.8,-9.1), (4.2,-9.8)),
        ((-26,14), (-20,16), (-18,19), (-13.7,21.1), (-13,23.6), (-8.2,26.3), (-5.8,30.2)),
        ((-13.7,21.1), (-14.3,23.8), (-17.1,26.6)),
        ((-2.4,18), (-0.2,20.5), (3.9,21.7), (7.8,25.1), (11.1,25.7)),
    )
    result = defaultdict(list)
    for index, anchors in enumerate(paths):
        rng = random.Random(9406+index)
        line = [anchors[0]]
        for a, b in zip(anchors, anchors[1:]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = math.hypot(dx, dy)
            count = math.ceil(length/0.44)
            for i in range(1, count):
                kink = rng.uniform(-0.14, 0.14)
                line.append((a[0]+dx*i/count-dy/length*kink, a[1]+dy*i/count+dx/length*kink))
            line.append(b)
        edges = []
        for i, (u, v) in enumerate(line):
            a, b = line[max(0, i-1)], line[min(i+1, len(line)-1)]
            dx, dy = b[0]-a[0], b[1]-a[1]
            width = rng.uniform(0.013, 0.032) * min(1.0, (i+0.2)/3, (len(line)-i-0.8)/3)
            if index in (1, 2, 4, 6):
                width *= 0.57
            if _protected(u, v):
                width *= 0.44
            k = width/math.hypot(dx, dy)
            edges.append(((u-dy*k, v+dx*k), (u+dy*k, v-dx*k)))
        for left, right in zip(edges, edges[1:]):
            quad = [left[1], right[1], right[0], left[0]]
            us, vs = zip(*quad)
            for col in range(math.floor(min(us)/2), math.floor(max(us)/2)+1):
                for row in range(math.floor(min(vs)/2), math.floor(max(vs)/2)+1):
                    u, v = 2*col+1, 2*row+1
                    piece = [(a-u, b-v) for a, b in quad]
                    for axis in (0, 1):
                        for sign in (-1, 1):
                            piece = _clip(piece, axis, -sign*0.975, sign)
                    if len(piece) >= 3:
                        result[row, col].append(piece)
    return result


class _Tile:
    """板体、轴套和附着物合并为一个随铰轴翻动的网格。坐标先按格心绘制。"""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.tags = []

    def polygon(self, vertices, material):
        start = len(self.verts)
        self.verts.extend(vertices)
        self.faces.append(tuple(range(start, len(self.verts))))
        self.tags.append(material)

    def loft(self, bottom, top, side, bottom_mat=None, top_mat=None):
        start = len(self.verts)
        count = len(bottom)
        self.verts.extend(bottom+top)
        self.faces.append(tuple(range(start+count-1, start-1, -1)))
        self.tags.append(bottom_mat or side)
        for i in range(count):
            a, b = start+i, start+(i+1)%count
            self.faces.append((a, b, b+count, a+count))
            self.tags.append(side)
        self.faces.append(tuple(range(start+count, start+2*count)))
        self.tags.append(top_mat or side)

    def finish(self, name, u, v, materials):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x, y+_ARM, z) for x, y, z in self.verts], [], self.faces)
        slots = {key: i for i, key in enumerate(dict.fromkeys(self.tags))}
        for key in slots:
            mesh.materials.append(materials[key])
        mesh.polygons.foreach_set('material_index', [slots[tag] for tag in self.tags])
        # 第一套 UV 是固定在砖上的连续米制坐标；第二套记录渗水低洼的缓变强度。
        positions = [(u+x, v+y) for x, y, z in self.verts]
        climate = [(_damp(a, b), 0) for a, b in positions]
        loops = [i for face in self.faces for i in face]
        for label, values in (('铺设坐标', positions), ('渗水分布', climate)):
            layer = mesh.uv_layers.new(name=label)
            layer.data.foreach_set('uv', [n for i in loops for n in values[i]])
        mesh.update()
        return mesh


def _ring(half, bevel, z):
    a = half-bevel
    return [(x, y, z) for x,y in ((-a,-half),(a,-half),(half,-a),(half,a),
                                  (a,half),(-a,half),(-half,a),(-half,-a))]


def _shell(tile):
    # 石饰面和白瓷背靠背夹住结构芯。结构芯在两轴套处留有检修凹口。
    core = [(-1,-1), (-0.81,-1), (-0.81,-0.87), (-0.42,-0.87), (-0.42,-1),
            (0.42,-1), (0.42,-0.87), (0.81,-0.87), (0.81,-1), (1,-1), (1,1), (-1,1)]
    tile.loft([(x,y,-0.055) for x,y in core], [(x,y,0.055) for x,y in core], '芯')
    tile.loft(_ring(0.996,0.015,0.054), _ring(0.988,0.017,_FACE), '砂', top_mat='背')
    tile.loft(_ring(0.988,0.017,-_FACE), _ring(0.996,0.015,-0.054), '瓷')
    for x in (-0.61, 0.61):
        section = [(-_ARM+0.045*math.cos(a*math.tau/12), 0.045*math.sin(a*math.tau/12))
                   for a in range(12)]
        tile.loft([(x-0.205,y,z) for y,z in section], [(x+0.205,y,z) for y,z in section], '轴')


def _chip(tile, rng, cx, cy, radius, height, material, crown):
    # 石碴为不规则楔片，苔藓贴着水线隆起。边缘都压入各自砖的石面。
    count = rng.randint(5, 9)
    skew, angle = rng.uniform(0.37, 0.80), rng.uniform(0, math.tau)
    ring = []
    for i in range(count):
        a = math.tau*(i+rng.uniform(-0.20,0.20))/count
        r = radius*rng.uniform(0.69,1.0)
        dx, dy = r*math.cos(a), skew*r*math.sin(a)
        ring.append((cx+dx*math.cos(angle)-dy*math.sin(angle),
                     cy+dx*math.sin(angle)+dy*math.cos(angle), _FACE+0.0007))
    tip = (cx+radius*0.12, cy, _FACE+height)
    for i, point in enumerate(ring):
        tile.polygon([point, ring[(i+1)%count], tip], crown if i == 2 else material)


def _surface(tile, cracks, rng, u, v):
    for line in cracks:
        tile.polygon([(x, y, _FACE+0.0017) for x,y in line], '裂')
    if _protected(u, v):
        return
    # 断片集中在沉降裂处；其余区域仅在渗水洼边形成低矮的苔团。
    if cracks and rng.random() < 0.67:
        piece = rng.choice(cracks)
        cx, cy = (sum(vals)/len(vals) for vals in zip(*piece))
        for _ in range(rng.randint(2,7)):
            x, y = cx+rng.gauss(0,0.14), cy+rng.gauss(0,0.13)
            r = rng.uniform(0.038,0.15)
            if max(abs(x),abs(y))+r < 0.97 and not _protected(u+x,v+y):
                _chip(tile, rng, x, y, r, rng.uniform(0.012,0.053), '砂', '碴')
    for _ in range(4):
        cx, cy = rng.uniform(-0.74,0.74), rng.uniform(-0.74,0.74)
        damp = _damp(u+cx,v+cy)
        if not 0.41 < damp < 0.88 or rng.random() > 0.56:
            continue
        for _ in range(rng.randint(2,5)):
            x, y = cx+rng.gauss(0,0.096), cy+rng.gauss(0,0.089)
            r = rng.uniform(0.045,0.19)
            if max(abs(x),abs(y))+r < 0.97 and not _protected(u+x,v+y):
                _chip(tile, rng, x, y, r, rng.uniform(0.006,0.027), '藓', '芽')


def floor_flip_pose(record, fraction):
    """取 [0,1] 行程上的单个 xform。滑座补偿旋转投影，格心不横越相邻格。"""
    angle = math.pi*fraction
    t = (1-math.cos(angle))/2
    a, b = record['hinge'], record['hinge_built']
    loc = tuple(x+(y-x)*t for x,y in zip(a,b))
    return xform(record['object'], loc=loc, rot=(-angle, 0, _YAW))


def build_s14_floor(S, FLOOR):
    """按字格的 −35° 铺设两米方板。row 沿格网 +Y、col 沿 +X，可有负数。

    center 为实际装配中面的中心；surface_center 为废面完成面。两个 hinge 是
    滑座在 S.root 下的端点；axis 为同空间单位轴向。recessed 标识发射槽底板。
    下沉板的 nominal_center 保留原地面坐标，便于计算从文字开始传播的波前。
    """
    materials = _materials()
    fractures = _fractures()
    result = []
    for row, col, u, v, x, y, recessed in _cells():
        name = f'a2_floor_{row:+03d}_{col:+03d}'
        surface = FLOOR-(14.0 if recessed else 0.0)
        z = surface-_FACE
        tile = _Tile()
        _shell(tile)
        rng = random.Random(74651+(row+40)*2039+(col+40)*18713)
        _surface(tile, fractures.get((row,col), ()), rng, u, v)
        mesh = tile.finish(name, u, v, materials)
        start = (x+_S*_ARM, y-_C*_ARM, z)
        end = (x-_S*_ARM, y+_C*_ARM, z)
        ob = geo.obj(name, mesh, loc=start, rot=(0,0,_YAW), parent=S.root)
        record = {'object': ob, 'kind': 'floor_tile', 'row': row, 'col': col,
                  'center': (x,y,z), 'surface_center': (x,y,surface),
                  'nominal_center': (x,y,FLOOR), 'hinge': start, 'hinge_built': end,
                  'axis': (_C,_S,0), 'axis_local': (1,0,0), 'recessed': recessed}
        record['ruined'] = [floor_flip_pose(record, 0)]
        record['built'] = [floor_flip_pose(record, 1)]
        result.append(record)
    return result
