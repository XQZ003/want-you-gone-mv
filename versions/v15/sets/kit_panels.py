"""可拆装测试室构件。长度单位为米，面板局部正面朝 −Y，上边朝 +Z。

布局的 initial_location 与窗心采用场景局部坐标。铰链、转轴与各构件一起运动。
相同尺寸和外观的刚件共享网格，关节件独立；本模块只设置静止装配姿态。
"""
import math
import random
from zlib import crc32

import bpy
from mathutils import Vector

from .. import geo, mat as M


_VISIBLE = (177.3, 189.0)
_RADIUS = 6.0


def _seed(name):
    return crc32(name.encode('utf-8'))


def _tag(ob):
    ob['a1_kit'] = 'panels'
    ob['_vis_range'] = _VISIBLE
    return ob


def _empty(name, parent=None, loc=(0, 0, 0)):
    return _tag(geo.empty(name, loc=loc, parent=parent))


def _wall_finish(grade, phase):
    # 砖距为 2.5 米。整数砖距的位移与沿砖轴的镜像让施工缝仍然严丝合缝，
    # 原贴图的不同象限和旧化噪声则落在各自位置，整行不再共享一条水迹。
    aged = grade == 'aged'
    far = grade == 'far'
    name = ('ruin_white_a1_wall_' if aged else 'a1_wall_'+grade+'_') + str(phase)
    if name in M._CACHE:
        return M._CACHE[name]
    reflectance = 0.57 if aged else (0.78 if far else 0.67)
    material = M.panel_grid(name, tile=2.5, seam=0.026 if aged else 0.020,
                            base=(reflectance,)*3, rough=0.71 if aged else 0.62,
                            vary=0.10 if aged else 0.045)
    nt = material.node_tree
    coords = next(n for n in nt.nodes if n.type == 'TEX_COORD').outputs['Object']
    consumers = [link.to_socket for link in coords.links]
    offset, scale = (((0,0,0),(1,1,1)), ((2.5,5,2.5),(-1,1,1)),
                     ((5,2.5,2.5),(1,1,-1)), ((7.5,0,5),(-1,1,-1)))[phase]
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Location'].default_value = offset
    mapping.inputs['Scale'].default_value = scale
    nt.links.new(coords,mapping.inputs['Vector'])
    for socket in consumers:
        nt.links.new(mapping.outputs['Vector'],socket)
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Specular IOR Level'].default_value = 0.23
    color = bsdf.inputs['Base Color']
    source = color.links[0].from_socket
    if far and M.ART:
        # panel_grid 在 ART 下最后一层为污迹正片叠底；远墙保留其前面的原游戏白瓷与灰缝。
        source = source.node.inputs[6].links[0].from_socket
    neutral = nt.nodes.new('ShaderNodeHueSaturation')
    neutral.inputs['Saturation'].default_value = 0.20 if aged else 0.035
    nt.links.new(source, neutral.inputs['Color'])
    nt.links.new(neutral.outputs['Color'], color)
    return material


def _materials():
    materials = {
        'white': M.panel_grid('a1_tile_porcelain', tile=2.5, seam=0.020, base=(0.65, 0.67, 0.66), rough=0.48, vary=0.055),
        'aged': M.panel_grid('ruin_white_a1_ceramic', tile=2.5, seam=0.026, base=(0.57, 0.59, 0.56), rough=0.61, vary=0.10),
        'ceramic': M.pbr('a1_glazed_lip', (0.54, 0.58, 0.56), rough=0.42, noise_rough=0.08),
        'substrate': M.pbr('a1_fractured_aggregate', (0.21, 0.20, 0.17), rough=0.89, noise_color=0.43, bump=0.3, bump_scale=13),
        'steel': M.pbr('a1_cast_graphite', (0.068, 0.081, 0.085), rough=0.38, metal=0.64, noise_rough=0.12),
        'lip': M.pbr('a1_machined_edges', (0.24, 0.29, 0.30), rough=0.31, metal=0.76),
        'rubber': M.pbr('a1_joint_rubber', (0.018, 0.022, 0.022), rough=0.71),
        'rod': M.pbr('a1_piston_rod', (0.50, 0.54, 0.54), rough=0.22, metal=0.85),
        'arm_cast': M.pbr('a1_arm_charcoal', (0.035,0.044,0.046), rough=0.70, metal=0.23, spec=0.20, noise_rough=0.08),
        'arm_jacket': M.pbr('a1_arm_lacquer', (0.092,0.114,0.112), rough=0.65, metal=0.18, spec=0.24),
        'arm_scar': M.pbr('a1_arm_oxidized', (0.073,0.065,0.054), rough=0.80, metal=0.17,spec=0.18),
        'arm_slide': M.pbr('a1_arm_honed', (0.145,0.16,0.16), rough=0.54, metal=0.44, spec=0.25),
        'mark': M.pbr('a1_service_ochre', (0.37, 0.21, 0.065), rough=0.67, metal=0.18),
        'glass': M.pbr('a1_occupied_glass', (0.052,0.033,0.018), rough=0.29, metal=0.16,
                       emit=(0.86,0.40,0.13), emit_str=0.80),
        'window': M.emit('a1_rear_paired_windows', (0.77,0.88,1.0), 2.85),
    }
    for grade in ('clean','aged','far'):
        for phase in range(4):
            materials[f'wall_{grade}_{phase}'] = _wall_finish(grade,phase)
    return materials


class _Part:
    """一个刚件中的实体直接写进同一个网格。截面沿外侧逆时针排列。"""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []
        self.indices = []
        self.smooth = []

    def _face(self, indices, material, smooth=False):
        if material not in self.slots:
            self.slots.append(material)
        self.faces.append(indices)
        self.indices.append(self.slots.index(material))
        self.smooth.append(smooth)

    def loft(self, layers, material, ends=None, smooth=False):
        n = len(layers[0])
        offset = len(self.vertices)
        ends = ends or (material, material)
        for layer in layers:
            self.vertices.extend(layer)
        self._face(tuple(range(offset+n-1, offset-1, -1)), ends[0])
        for j in range(len(layers)-1):
            row = offset + j*n
            for i in range(n):
                a, b = row+i, row+(i+1) % n
                self._face((a, b, b+n, a+n), material, smooth)
        top = offset + (len(layers)-1)*n
        self._face(tuple(range(top, top+n)), ends[1])

    def prism(self, xy, bottom, top, material, ends=None):
        self.loft([[(x, y, z) for x, y in xy] for z in (bottom, top)], material, ends)

    def box(self, center, size, material):
        x, y, z = center
        a, b, c = (v/2 for v in size)
        self.prism([(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)], z-c, z+c, material)

    def bar(self, start, end, width, height, material):
        a, b = Vector(start), Vector(end)
        axis = (b-a).normalized()
        up = Vector((0, 0, 1)) if abs(axis.z) < 0.97 else Vector((0, 1, 0))
        side = axis.cross(up).normalized() * (width/2)
        edge = axis.cross(side).normalized() * (height/2)
        section = (-side-edge, side-edge, side+edge, -side+edge)
        self.loft([[tuple(p+v) for v in section] for p in (a, b)], material)

    def tube(self, start, end, radius, material, segments=16, tip=None):
        a, b = Vector(start), Vector(end)
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        circle = [u*math.cos(math.tau*i/segments) + v*math.sin(math.tau*i/segments) for i in range(segments)]
        self.loft([[tuple(p + r*d) for d in circle] for p, r in ((a, radius), (b, radius if tip is None else tip))],
                  material, smooth=segments > 8)

    def mesh(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        materials = _materials()
        for slot in self.slots:
            mesh.materials.append(materials[slot])
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        mesh.update()
        return mesh


def _object(name, key, build, parent=None, loc=(0, 0, 0)):
    key = 'A1P_' + key
    mesh = bpy.data.meshes.get(key)
    if mesh is None:
        part = _Part()
        build(part)
        mesh = part.mesh(key)
    return _tag(geo.obj(name, mesh, loc=loc, parent=parent))


def _corners(w, h, chip, sign=1):
    a, b = w/2, h/2
    c = min(a, b)*0.020
    k = c + chip*min(a, b)*0.26
    outline = [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-k),
               (a-k*0.38, b-k*0.82), (a-k*0.67, b-k*0.32), (a-k*1.13, b),
               (-a+c, b), (-a, b-c), (-a, -b+c)]
    return outline if sign > 0 else [(-x, z) for x, z in reversed(outline)]


def _facade(part, outline, back, front, material, face=None):
    # 在 XZ 平面里，逆时针轮廓的法线指向室内（−Y）。
    part.loft([[(x, y, z) for x, z in outline] for y in (back, front)], material,
              (material, face or material))


def _panel(part, w, h, level, style, clean_far):
    wear = level / 5
    sign = 1 if style % 2 else -1
    a, b = w/2, h/2
    _facade(part, _corners(w*0.982, h*0.982, wear*0.18, sign), 0.135, 0.020, 'steel')
    _facade(part, _corners(w*0.993, h*0.993, wear*0.78, sign), 0.025, -0.10, 'substrate')
    aged = level >= 4 or (level == 3 and style in (2,4,7))
    grade = 'far' if clean_far else ('aged' if aged else 'clean')
    face = f'wall_{grade}_{style % 4}'
    _facade(part, _corners(w, h, wear, sign), -0.095, -0.178, 'ceramic')
    _facade(part, _corners(w-0.025, h-0.025, wear, sign), -0.178, -0.192, 'ceramic', face)
    # 角部裂缝沿面砖行进并分叉。直接建出深色断口，底框仍承托缺角。
    if level >= 2:
        x0, z0 = a*(1-0.15*wear), b*(1-0.11*wear)
        raw = [(0, 0), (-0.11, -0.15), (-0.25, -0.17), (-0.31, -0.34), (-0.48, -0.45)]
        points = [(sign*(x0+dx*wear*a), z0+dz*wear*b) for dx, dz in raw]
        paths = [points]
        if level > 3:
            x, z = points[2]
            paths.append([(x, z), (x-sign*0.14*a, z+0.011*b), (x-sign*0.23*a, z-0.048*b)])
        for path in paths:
            for i, ((x, z), (xx, zz)) in enumerate(zip(path, path[1:])):
                half = min(a,b)*0.007*wear*(1-0.16*i)
                fracture = [(x-half, z), (xx-half*0.64, zz), (xx+half*0.64, zz), (x+half, z)]
                _facade(part, fracture, -0.1922, -0.1935, 'rubber')
    if style == 4:
        part.box((-a*0.77, -0.195, -b*0.83), (a*0.17, 0.006, b*0.037), 'steel')
        for i in range(3):
            part.box((-a*(0.826-i*0.047), -0.200, -b*0.83), (a*0.019, 0.007, b*0.021), 'lip')
    # 后侧为包边、对角撑筋、接盘和螺栓，随整块板剥离。
    for s in (-1, 1):
        part.box((s*a*0.88, 0.167, 0), (0.10, 0.12, h*0.91), 'steel')
        part.box((0, 0.167, s*b*0.88), (w*0.87, 0.12, 0.10), 'steel')
        for t in (-1, 1):
            part.bar((s*a*0.78, 0.16, t*b*0.78), (s*0.20, 0.21, t*0.20), 0.13, 0.13, 'lip')
            part.tube((s*a*0.84, 0.195, t*b*0.84), (s*a*0.84, 0.255, t*b*0.84), 0.068, 'rod', 6)
    part.tube((0, 0.13, 0), (0, 0.26, 0), min(0.56, a*0.35), 'steel', 24)
    part.tube((0, 0.26, 0), (0, 0.41, 0), min(0.40, a*0.26), 'lip', 24, tip=min(0.32, a*0.22))
    part.tube((0, 0.40, 0), (0, 0.46, 0), min(0.34, a*0.23), 'rubber', 24)


def make_panel(name, w, h, parent=None, damaged=0.0, *, clean_far=False):
    """中心原点的可拆面板。damaged 取 0–1，板边铰线存在物体自定义属性中。"""
    level = round(max(0, min(1, damaged))*5)
    style = random.Random(_seed(name)).randrange(8)
    ob = _object(name, f'panel_{w:g}_{h:g}_{level}_{style}_{int(clean_far)}',
                 lambda p: _panel(p, w, h, level, style, clean_far), parent)
    ob['hinge_local'] = (0.0, 0.09, -h/2)
    ob['hinge_axis_local'] = (1.0, 0.0, 0.0)
    return ob


def _axle(part, width, radius):
    part.tube((-width/2, 0, 0), (width/2, 0, 0), radius, 'arm_cast', 24)
    for sign in (-1, 1):
        end = sign*width/2
        part.tube((end, 0, 0), (end+sign*0.035, 0, 0), radius*0.79, 'arm_jacket', 24)
        part.tube((end+sign*0.035, 0, 0), (end+sign*0.060, 0, 0), radius*0.32, 'arm_slide', 8)


def _arm_base(p):
    p.box((0, 0.09, 0), (1.04, 0.18, 1.18), 'arm_cast')
    for x in (-0.39, 0.39):
        for z in (-0.46, 0.46):
            p.tube((x, 0.012, z), (x, -0.06, z), 0.065, 'arm_slide', 6)
        p.bar((x, -0.01, -0.22), (x, -0.23, 0), 0.15, 0.34, 'arm_cast')


def _upper_arm(p, knee, style):
    _axle(p, 0.88, 0.30)
    # 两根承力曲柄稳接原有轴销；不同的偏置弯膝与折角绕开缸体或回油管。
    station, dogleg, jacket = ((0.36,0.34,2),(0.64,-0.22,1),(0.48,0.14,0),
                                (0.42,-0.37,0),(0.63,0.38,-1),(0.57,-0.16,2))[style]
    for sign in (-1,1):
        x = sign*0.255
        a, b = Vector((x,0,0)), Vector((x,knee[1],knee[2]))
        bend = a.lerp(b,station) + Vector((sign*(0.06 if style%2 else 0),0,dogleg))
        p.bar(a,bend,0.12,0.18,'arm_cast')
        p.bar(bend,b,0.13,0.19,'arm_cast')
        if jacket == 2 or sign == jacket:
            material = 'arm_scar' if style in (1,4) else 'arm_jacket'
            p.bar(a.lerp(bend,0.20),bend,0.19,0.27,material)
            if style in (0,5):
                p.bar(bend,bend.lerp(b,0.54),0.18,0.24,material)
    p.tube((0, -0.03, -0.13), (0, knee[1]*0.62, knee[2]*0.62-0.17), 0.14, 'rubber')
    p.tube((0, knee[1]*0.60, knee[2]*0.60-0.17), (0, knee[1], knee[2]-0.13), 0.074, 'arm_slide')


def _forearm(p, end, style):
    _axle(p, 0.80, 0.28)
    a = Vector((0, 0, 0))
    b = Vector(end)
    sleeve = (0.73,0.50,0.39,0.60,0.81,0.56)[style]
    for s in (-1, 1):
        off = Vector((s*0.18, 0, 0))
        p.tube(a+off,b*sleeve+off,0.145,'arm_cast',18)
        p.tube(b*(sleeve-0.05)+off,b*(sleeve+0.025)+off,0.155,'arm_scar',18)
        p.tube(b*sleeve+off,b+off,0.079,'arm_slide')
    if style not in (2,3):
        p.bar((0,end[1]*0.13,end[2]*0.13+0.11),(0,end[1]*sleeve,end[2]*sleeve+0.11),0.40,0.12,'arm_jacket')


def _wrist(p, style):
    _axle(p, 0.55, 0.18)
    p.tube((0,0.11,0),(0,0.02,0),0.20,'arm_cast',24,tip=0.35)
    p.tube((0,0.02,0),(0,-0.045,0),0.35,'arm_scar' if style in (1,3,4) else 'arm_cast',24)
    # 接盘朝镜头的一面为高摩擦隔振垫，侧挂耳单独露出；避免纯金属圆面逐行闪白。
    p.tube((0,-0.042,0),(0,-0.052,0),0.30,'rubber',24)
    angle = (29,108,64,191,137,242)[style]*math.pi/180
    x,z = math.cos(angle),math.sin(angle)
    p.bar((x*0.27,0.015,z*0.27),(x*0.44,0.015,z*0.44),0.095,0.10,'arm_jacket')


def make_arm(name, length, parent=None, *, style=None):
    """从底座沿 −Y 伸到 length。关节物体原点就是轴心，各轴沿该物体局部 X。"""
    base = _object(name+'_base', 'base', _arm_base, parent)
    shoulder_loc = (0.0, -0.2, 0.0)
    reach = length-0.2
    knee = (0.0, -reach*0.49, reach*0.235)
    hand = (0.0, -reach*0.51, -knee[2])
    if style is None:
        style = random.Random(_seed(name)).randrange(6)
    shoulder = _object(name+'_shoulder', f'upper_{length:g}_{style}', lambda p: _upper_arm(p,knee,style), base, shoulder_loc)
    elbow = _object(name+'_elbow', f'forearm_{length:g}_{style}', lambda p: _forearm(p,hand,style), shoulder, knee)
    wrist = _object(name+'_wrist', f'wrist_{style}', lambda p: _wrist(p,style), elbow, hand)
    joints = (shoulder, elbow, wrist)
    for ob in joints:
        ob['joint_axis_local'] = (1.0, 0.0, 0.0)
    return {'root': base, 'base': base, 'shoulder': shoulder, 'elbow': elbow, 'wrist': wrist,
            'joints': joints, 'joint_axes_local': ((1.0, 0.0, 0.0),)*3,
            'pivots_in_base': (shoulder_loc, (0, knee[1]-0.2, knee[2]), (0, -length, 0))}


def _beam_inside(p, polygon, y, half_flange, z):
    # 对工字钢上下翼缘各取一条扫描线，同时裁掉碰到圆井切口的部分。
    def spans(line):
        cuts = []
        for (x1,y1), (x2,y2) in zip(polygon, polygon[1:]+polygon[:1]):
            if (y1 > line) != (y2 > line):
                cuts.append(x1+(line-y1)*(x2-x1)/(y2-y1))
        cuts.sort()
        return zip(cuts[::2], cuts[1::2])

    low, high = list(spans(y-half_flange)), list(spans(y+half_flange))
    for l0, r0 in low:
        for l1, r1 in high:
            left, right = max(l0,l1)+0.09, min(r0,r1)-0.09
            length = right-left
            if length <= 0.20:
                continue
            x = (left+right)/2
            for dz in (-0.025, -0.225):
                p.box((x, y, z+dz), (length, half_flange*2, 0.05), 'lip')
            p.box((x, y, z-0.125), (length, half_flange*0.52, 0.18), 'steel')


def _slab(p, outline, thickness, style, chipped):
    # 上口完整相接；板体断茬藏在较浅的瓷面下，塌落时从侧面露出。
    if chipped:
        rng = random.Random(style+160)
        points = []
        for a,b in zip(outline, outline[1:]+outline[:1]):
            points.extend([(a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])) for t in (0,0.21,0.43,0.55,0.80)])
        lip = [(x,y,-thickness*0.16) for x,y in points]
        fracture = [(x*s,y*s,-thickness*rng.uniform(0.70,0.98)) for x,y in points for s in [rng.uniform(0.91,0.995)]]
        bottom = [(x,y,-thickness) for x,y,_ in fracture]
        p.loft([bottom, fracture, lip], 'substrate')
    else:
        p.prism(outline, -thickness, -thickness*0.16, 'substrate')
    p.prism(outline, -thickness*0.16, 0, 'ceramic', ('substrate', 'aged' if style == 3 else 'white'))
    ys = [y for _,y in outline]
    h = max(ys)-min(ys)
    for fraction in ((0.30,0.70) if h >= 2 else (0.48,)):
        _beam_inside(p, outline, min(ys)+fraction*h, min(0.11,h*0.07), -thickness)


def make_floor_slab(name, w, d, thick=0.6):
    """上表面中心为原点，板底两道工字梁随断块移动。"""
    a, b = w/2,d/2
    poly = [(-a,-b),(a,-b),(a,b),(-a,b)]
    style = _seed(name)%7
    return _object(name, f'slab_{w:g}_{d:g}_{thick:g}_{style}', lambda p: _slab(p, poly, thick, style, True))


def _island_ring():
    # 把圆与五米网格的全部交点同时写进两侧的轮廓，整圆和每块切边共用同一串顶点。
    angles = {math.tau*i/128 for i in range(128)}
    t = math.acos(5/_RADIUS)
    for q in range(4):
        angles.update((q*math.pi/2+t, q*math.pi/2+math.pi/2-t))
    return [(round(_RADIUS*math.cos(a),10),round(_RADIUS*math.sin(a),10)) for a in sorted(angles)]


def _cut_cell(x0, y0, ring):
    """裁出一个五米方格扣去孤岛后的边界。坐标相对于井心，输出逆时针。"""
    x1,y1 = x0+5, y0+5
    rect = [(x0,y0), (x1,y0), (x1,y1), (x0,y1)]
    linking = {}
    for a,b in zip(rect, rect[1:]+rect[:1]):
        ax = 0 if a[0] != b[0] else 1
        direction = 1 if b[ax] > a[ax] else -1
        crossings = [p for p in ring if p[1-ax] == a[1-ax] and min(a[ax],b[ax]) < p[ax] < max(a[ax],b[ax])]
        ordered = [a] + sorted(crossings, key=lambda p:p[ax]*direction) + [b]
        for u,v in zip(ordered,ordered[1:]):
            if math.hypot((u[0]+v[0])/2,(u[1]+v[1])/2) > _RADIUS:
                linking[u] = v
    for a,b in zip(ring,ring[1:]+ring[:1]):
        mx,my = (a[0]+b[0])/2, (a[1]+b[1])/2
        if x0 < mx < x1 and y0 < my < y1:
            linking[b] = a
    start = next(iter(linking))
    poly = [start]
    current = linking.pop(start)
    while current != start:
        poly.append(current)
        current = linking.pop(current)
    if linking:
        raise ValueError('孤岛外沿与地砖没有形成单个闭合边界')
    return poly


def _island(p, ring):
    p.prism(ring, -0.94, -0.14, 'substrate')
    p.prism(ring, -0.14, 0, 'ceramic', ('steel','white'))
    for y in (-3.5,0,3.5):
        _beam_inside(p, ring, y, 0.18, -0.94)
    # 环抱底座和斜托都在可见地面之下。
    p.tube((0,0,-1.50),(0,0,-0.94),3.38,'steel',64,tip=3.70)
    for i in range(8):
        a = i*math.tau/8
        u,v = math.cos(a),math.sin(a)
        p.bar((3.10*u,3.10*v,-1.47),(5.55*u,5.55*v,-0.85),0.23,0.30,'steel')


def _record(ob, kind, loc, row, col, **extra):
    return {'object': ob, 'kind': kind, 'initial_location': tuple(loc), 'row': row, 'col': col, **extra}


def _wear(col, row, side):
    rng = random.Random((side+2)*17021 + col*827+row*157)
    # 两侧检修廊各有两处局部渗漏，远墙另用整洁白瓷。
    wet_zones = {-1: ((3.1,1.1,1.8,1.6),(12.6,4.4,1.0,2.0)),
                  1: ((7.6,2.7,1.4,2.1),(15.8,0.7,2.2,1.1))}
    wet = max(math.exp(-0.5*(((col-x)/rx)**2 + ((row-z)/rz)**2)) for x,z,rx,rz in wet_zones[side])
    return min(1, 0.04 + 0.15*rng.random() + wet*(0.64+0.23*rng.random()))


def build_s22_side_walls(S, FLOOR):
    """288 块侧墙板；row 为高度、col 为纵深，side 为左右符号。"""
    result = []
    for side in (-1,1):
        yaw = -side*math.pi/2
        for col in range(18):
            for row in range(8):
                name = f'a1p_side_{"L" if side<0 else "R"}_{col:02}_{row:02}'
                y,z = -5+(col+0.5)*5, FLOOR+(row+0.5)*5-1
                pos = (side*25, y,z)
                wear = _wear(col,row,side)
                panel = make_panel(name, 4.94,4.94,S.root,wear)
                panel.location = pos
                panel.rotation_euler.z = yaw
                panel['a1_wall_part'] = 'panel'
                # 渗水区以及右侧末段高位旧工位，缺罩、拆检和氧化的臂较集中。
                weathered = wear > 0.44 or (side == 1 and 11 <= col <= 15 and row >= 3)
                choices = (1,2,2,3,3,4) if weathered else (0,1,2,4,5,5)
                arm_style = random.Random(_seed(name+'_service')).choice(choices)
                arm = make_arm(name+'_arm',3.26,S.root,style=arm_style)
                arm['base'].location = (side*28.7,y,z)
                # 安装时弯膝平面绕伸出轴转面。底座与圆接盘同轴，腕端仍正对板背。
                assembly = random.Random(_seed(name + '_installation'))
                cant = ((-119, 37, 80, -56, 138, -8)[(col//3 + (side+1)) % 6]
                        + assembly.uniform(-40, 40) + (row-3)*3)
                arm['base'].rotation_euler = (0, math.radians(cant), yaw)
                # 板卸下后的静止关节角，供导演从装配姿态插值到维修/失力姿态。
                # 少量承臂仍保持伸出，其他承臂往各自的安装平面内缩回、垂落或歪挂。
                state = assembly.random()
                if state < .14:
                    angles = (0, 0, 0)
                elif state < .68:
                    angles = (assembly.uniform(28, 71), assembly.uniform(-132, -86),
                              assembly.uniform(-68, 53))
                else:
                    angles = (assembly.uniform(-83, -40), assembly.uniform(47, 108),
                              assembly.uniform(25, 95))
                arm['released_joint_angles'] = tuple(math.radians(a) for a in angles)
                for ob in (arm['base'],*arm['joints']):
                    ob['a1_wall_part'] = 'arm'
                result.append(_record(panel,'side_panel',pos,row,col,side=side,arm=arm,
                                      hinge_local=tuple(panel['hinge_local']), hinge_axis_local=(1,0,0)))
    return result


def build_s22_far_wall(S, FLOOR):
    """十列六行，第一行从地坪起，正面朝向来镜。"""
    result = []
    for col in range(10):
        for row in range(6):
            pos = ((col-4.5)*5,85,FLOOR+(row+0.5)*5)
            ob = make_panel(f'a1p_far_{col:02}_{row:02}',4.94,4.94,S.root,clean_far=True)
            ob.location = pos
            ob['a1_wall_part'] = 'panel'
            result.append(_record(ob,'far_panel',pos,row,col,hinge_local=tuple(ob['hinge_local']),hinge_axis_local=(1,0,0)))
    return result


def build_s22_floor(S, FLOOR):
    """原房间 10×18 块地板和独立完整的六米半径孤岛。row 沿 +Y，col 沿 +X。"""
    result = []
    ring = _island_ring()
    for row in range(18):
        for col in range(10):
            x0,y0 = (col-5)*5,(row-15)*5
            dx,dy = max(x0,0,-x0-5),max(y0,0,-y0-5)
            pos = (x0+2.5,70+y0+2.5,FLOOR)
            name = f'a1p_floor_{row:02}_{col:02}'
            if dx*dx+dy*dy < _RADIUS**2:
                poly = [(x-pos[0],y+70-pos[1]) for x,y in _cut_cell(x0,y0,ring)]
                ob = _object(name,f'floor_cut_{col}_{row}',lambda p: _slab(p,poly,0.6,2,False))
            else:
                ob = make_floor_slab(name,5,5)
            ob.parent,ob.location = S.root,pos
            result.append(_record(ob,'floor_slab',pos,row,col))
    center = (0,70,FLOOR)
    island = _object('a1p_floor_emitter_island','emitter_island',lambda p: _island(p,ring),S.root,center)
    result.append(_record(island,'island',center,-1,-1,radius=_RADIUS))
    return result


def _pod_shell(p):
    # 斜切四角、退进的观察窗带和白瓷端盖，远景先读大轮廓与横向窗带。
    plan = [(-3.42,-3.93),(3.42,-3.93),(3.96,-3.37),(3.96,3.37),
            (3.42,3.93),(-3.42,3.93),(-3.96,3.37),(-3.96,-3.37)]
    for z0,z1,scale,mat in ((-3.02,-2.68,1.00,'lip'),(-2.68,-0.55,0.994,'aged'),
                            (-0.55,1.14,0.914,'steel'),(1.14,2.66,0.994,'white'),(2.66,2.92,1.01,'steel')):
        p.prism([(x*scale,y*scale) for x,y in plan],z0,z1,mat)
    p.prism([(x*0.90,y*0.90) for x,y in plan],2.92,3.04,'lip')
    for x in (-3.23,3.23):
        for y in (-3.61,3.61):
            p.box((x,y,0.28),(0.35,0.48,2.13),'ceramic')
        p.box((x,0,2.98),(0.46,6.09,0.18),'steel')
    for x,w in ((-2.57,0.99),(-1.0,1.8),(0.78,1.47),(2.27,1.18)):
        p.box((x,-3.70,0.31),(w+0.14,0.16,1.41),'rubber')
        p.box((x,-3.805,0.31),(w,0.10,1.19),'glass')
        p.box((x,-3.865,0.63),(w,0.032,0.069),'steel')
    # 舱侧的遮阳叶片在摆动露出侧面时交代观察窗的厚度。
    for s in (-1,1):
        for y in (-2.57,-0.82,0.93,2.57):
            p.box((s*3.68,y,0.27),(0.13,1.43,1.23),'glass')
            p.box((s*3.78,y,0.53),(0.19,1.51,0.12),'steel')
        for z in (-2.32,-2.06,-1.80):
            p.box((s*3.96,-1.75,z),(0.05,2.30,0.087),'steel')
    p.box((-1.92,-3.936,-1.69),(1.58,0.055,0.095),'mark')
    for x in (-2.60,0,2.60):
        p.box((x,0,-3.11),(0.34,6.3,0.19),'steel')
        p.box((x,0,-3.22),(0.58,6.5,0.11),'lip')
    for x in (-3.18,3.18):
        p.box((x,0,3.08),(0.63,1.49,0.23),'steel')
        for y in (-0.29,0.29):
            p.box((x,y,3.21),(0.39,0.16,0.34),'lip')
        p.tube((x,-0.44,3.31),(x,0.44,3.31),0.16,'rod',16)


def _pod_headframe(p):
    for z,h,w in ((12.26,0.15,1.08),(12.67,0.67,0.33),(13.07,0.15,1.08)):
        p.box((0,0,z),(13.7,w,h),'steel' if h>0.2 else 'lip')
    for s in (-1,1):
        x = s*3.18
        p.box((x,0,12.08),(0.68,0.74,0.35),'steel')
        p.tube((x,-0.46,12.02),(x,0.46,12.02),0.26,'lip',20)
        p.bar((s*5.7,0,13.06),(s*5.7,0.2,23.0),0.45,0.57,'steel')
        p.bar((s*3.9,0,13.04),(s*5.7,0.06,15.40),0.22,0.25,'lip')


def _cable(p):
    # 吊索原点位于上滑轮中心，末端套环落在舱顶耳座销上。
    drop = 12.02-3.31
    p.tube((0,0,-0.18),(0,0,-1.04),0.19,'steel',18,tip=0.13)
    for s in (-1,1):
        p.tube((0,s*0.09,-0.74),(0,s*0.09,-drop+0.48),0.055,'rod',12)
    p.tube((0,0,-drop+0.64),(0,0,-drop+0.18),0.15,'lip',16,tip=0.21)
    p.tube((0,-0.21,-drop),(0,0.21,-drop),0.20,'steel',18)


def make_pod(name):
    """rig 为固定装配原点；root 为舱体。舱顶 A/B 跟舱走，吊索挂在独立上轴上。"""
    rig = _empty(name+'_rig')
    body = _object(name+'_body','pod_shell',_pod_shell,rig)
    frame = _object(name+'_overhead','pod_headframe',_pod_headframe,rig)
    anchors,upper,cables = {},{},{}
    for label,x in (('A',-3.18),('B',3.18)):
        anchors[label] = _empty(name+'_socket_'+label,body,(x,0,3.31))
        upper[label] = _empty(name+'_fixed_'+label,frame,(x,0,12.02))
        cables[label] = _object(name+'_cable_'+label,'pod_cable',_cable,upper[label])
    return {'root':body, 'rig':rig, 'headframe':frame, 'anchors':anchors, 'upper_pivots':upper, 'cables':cables}


def _rear_window(p):
    # 每扇窗的原点就是发光窗心。独立窗框在片中有深度和朝向，传动后仍固定在墙上。
    p.box((0,0.24,0),(1.93,0.44,2.22),'steel')
    p.box((0,0.055,0),(1.78,0.11,1.88),'rubber')
    p.box((0,0,0),(1.18,0.10,1.60),'window')
    p.box((0,-0.064,0.36),(1.23,0.067,0.068),'steel')
    p.box((0,-0.095,-0.89),(2.05,0.24,0.12),'lip')


def _observation_gallery(p):
    """以两窗中点为原点，向井壁伸出楼板。窗前只留下窗框自己的遮阳片。"""
    # 窗框插在窗台、过梁及侧墙之间；侧墙后折，交代观察间的进深。
    p.box((0,1.48,-1.22),(5.32,3.46,0.30),'aged')
    p.box((0,1.44,1.27),(5.40,3.56,0.30),'steel')
    p.box((0,-0.30,1.26),(5.56,0.23,0.21),'lip')
    p.box((0,3.04,0.02),(5.25,0.24,2.61),'steel')
    p.box((0,-0.035,0),(0.38,0.18,2.20),'rubber')
    p.box((-2.34,1.50,0.02),(0.48,3.0,2.50),'aged')
    p.box((2.32,0.58,0.02),(0.48,1.16,2.47),'aged')
    p.box((2.32,2.89,0.02),(0.48,0.40,2.47),'aged')
    for x in (-2.30,2.30):
        p.box((x,-0.025,0.03),(0.38,0.23,2.34),'steel')

    # 通往右井壁的钢检修道。固定端在圆井内衬厚度内，左端托住窗台楼板。
    p.box((9.32,1.92,-1.21),(13.78,1.67,0.17),'steel')
    for y in (1.05,2.79):
        p.bar((-2.49,y,-1.47),(16.70,y,-1.47),0.30,0.42,'steel')
        p.bar((-2.49,y,-1.65),(16.70,y,-1.65),0.43,0.09,'lip')
        p.bar((-2.40,y,-1.62),(4.9,y,-2.28),0.21,0.29,'steel')
        p.bar((4.9,y,-2.28),(16.60,y,-4.01),0.25,0.42,'steel')
        for x,z in ((4.9,-2.28),(8.8,-2.86),(12.7,-3.44),(16.5,-4.01)):
            p.bar((x,y,z),(x,y,-1.47),0.17,0.21,'steel')
            p.bar((x-3.7,y,-1.54),(x,y,z),0.13,0.17,'lip')
        p.box((16.47,y,-2.68),(0.42,0.79,3.32),'steel')
        for x in (2.81,5.53,8.25,10.97,13.69,16.23):
            p.tube((x,y,-1.18),(x,y,-0.04),0.047,'lip',8)
        for z in (-0.54,-0.04):
            p.tube((2.81,y,z),(16.30,y,z),0.052,'lip',10)
    # 井壁托座转向东侧断桥，前后两杆落在断桥现有的上座与斜柱脚。
    p.bar((16.23,1.05,-1.47),(19.70,-15.0,-1.52),0.35,0.46,'steel')
    p.bar((16.23,1.05,-3.94),(19.70,-11.0,-10.20),0.30,0.39,'steel')
    p.bar((16.23,1.05,-1.47),(19.70,-11.0,-10.20),0.18,0.22,'lip')


def _headframe_ties(p):
    """局部坐标相对固定 rig，双吊杆上端接在废墟末跨屋架的上弦。"""
    # 屋架最末节点在 s22 的 (−19,109,FLOOR+38.9) 与 (20,109,FLOOR+41.5)。
    for x,upper in ((-5.7,(-25.0,-11.0,26.9)),(5.7,(14.0,-11.0,29.5))):
        shoe = Vector((x,0.2,22.91))
        seat = Vector(upper)
        p.box(shoe,(0.84,0.85,0.53),'steel')
        p.box(seat,(1.02,0.88,0.78),'steel')
        for dy in (-0.19,0.19):
            offset = Vector((0,dy,0))
            a,b = shoe+offset,seat+offset
            p.tube(a,b,0.092,'steel',12)
            for lo,hi in ((0.00,0.07),(0.93,1.00)):
                p.tube(a.lerp(b,lo),a.lerp(b,hi),0.145,'lip',12)
        p.tube((x,-0.37,22.91),(x,0.74,22.91),0.15,'rod',12)


def build_s22_pod(S, FLOOR):
    pos = (6,120,FLOOR+12)
    pod = make_pod('a1p_pod')
    pod['rig'].parent,pod['rig'].location = S.root,pos
    centers = ((13.3,133,FLOOR+11.2),(15.3,133,FLOOR+11.2))
    windows = tuple(_object(f'a1p_pod_rear_window_{side}','rear_window',_rear_window,S.root,loc)
                    for side,loc in zip('AB',centers))
    gallery = _object('a1p_pod_observation_gallery','observation_gallery',_observation_gallery,S.root,(14.3,133,FLOOR+11.2))
    ties = _object('a1p_pod_headframe_ties','headframe_ties',_headframe_ties,pod['rig'])
    pod.update(windows=windows,window_centers=centers,observation_gallery=gallery,headframe_ties=ties,
               swing_pivot='B',swing_axis_local=(0,1,0),
               swing_reference_degrees=-70.0)
    return [_record(pod['root'],'pod',pos,0,0,**pod)]
