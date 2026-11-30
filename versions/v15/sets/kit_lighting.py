"""废墟照明。第二轮默认裂隙冷天光，检修灯的位置取自承重上弦。"""

import random
from mathutils import Vector

from .. import geo, mat as M


def _service_lamps(root, steel):
    """箱体、雨帽及灯芯均挂在现场的梁弦上。远处的亮点保持真实的灯具轮廓。"""
    from .kit_ruins import SERVICE_RUNS, _Mesh

    palette = {'case': steel}
    for name, rgb, power in (('sodium', (1.0, .49, .18), 5.8),
                             ('tungsten', (1.0, .69, .36), 4.6),
                             ('dim', (.94, .46, .21), 2.2)):
        palette[name] = M.emit('a1r2_lamp_' + name, rgb, power)
    parts = _Mesh(palette)
    rng = random.Random(15182)
    up = Vector((0, 0, 1))
    runs = list(SERVICE_RUNS)
    runs.extend((((-32,111,9.3),(-8.6,105.4,2.9),3.5,1.0),
                 ((34,118,10.3),(19,109.5,6.3),3.2,1.0)))
    count = 0
    for row, (a, b, width, height) in enumerate(runs):
        a, b = Vector(a), Vector(b)
        normal = up.cross(b-a).normalized()
        if normal.y > 0:
            normal.negate()
        length = (b-a).length
        distance = rng.uniform(1.0, 4.0)
        while distance < length - .7:
            base = a.lerp(b, distance/length) + normal*(width*.5)
            mast = rng.uniform(.52, 1.12)
            body = base + up*mast + normal*.24
            size = rng.uniform(.34, .64) * (1.5 if a.y > 290 else 1.0)
            parts.beam(base, body, .095, .11, 'case')
            parts.box(body, (size*1.5, size*.78, size*.87), 'case')
            front = body + Vector((0, -size*.40, 0))
            parts.box(front, (size*1.20, size*.13, size*.58), rng.choice(('sodium','tungsten','dim')))
            parts.box(body + up*(size*.5), (size*1.8, size*1.27, size*.12), 'case')
            count += 1
            distance += rng.uniform(2.9, 5.8) if (count + row) % 5 < 2 else rng.uniform(6, 12.5)
    ob = parts.place('installed_service_lamps', root)
    ob['fixture_count'] = count
    return ob


def build_ruins_lighting(S, FLOOR, light='B'):
    """返回灯具总控、实际光源和雾域。每次构建只实例化一套布光。"""
    if light not in {'A', 'B'}:
        raise ValueError("废墟灯光只接受 A 或 B")
    start = len(S.objs)
    root = geo.empty('a1_light_' + light, (0, 0, FLOOR))
    lamps = []
    steel = M.pbr('a1_lamp_shell', (0.055, 0.057, 0.051), rough=0.55, metal=0.68)
    warm = (1.0, 0.52, 0.23) if light == 'A' else (1.0, 0.58, 0.31)
    sky = (0.79, 0.88, 1.0) if light == 'A' else (0.60, 0.80, 1.0)
    practical = M.emit('a1_lamp_practical_' + light, warm, 3.2 if light == 'A' else 1.9)

    def illuminate(name, loc, target, energy, color, width, height=None, spread=95, fixture=False):
        rot = geo.look_rot(Vector(target) - Vector(loc))
        lamp = geo.light('a1_light_' + name, 'AREA', loc, rot, energy=energy, color=color,
                         size=width, size_y=height, spread=spread, parent=root)
        lamps.append(lamp)
        if fixture:
            # 发光栅面在灯后，金属翼缘与槽座同轴。
            case = geo.empty('a1_fixture_' + name, loc, rot, parent=root)
            h = height or width
            geo.box(case.name + '_case', (width * 1.10, h * 1.32, 0.26), (0, 0, 0.23),
                    mat=steel, parent=case)
            geo.box(case.name + '_lens', (width, h, 0.045), (0, 0, 0.068),
                    mat=practical, parent=case)
            for k in (-0.32, 0, 0.32):
                geo.box(case.name + '_guard', (0.065, h * 1.24, 0.06), (k * width, 0, 0.026),
                        mat=steel, parent=case)
        return lamp

    # B 的大面积漫反射来自冷天光，暖色集中于有壳灯面，不向整面混凝土染色。
    a = light == 'A'
    illuminate('arch_rake', (-25, 91, 24), (-14, 112, 11),
               54000 if a else 26500, warm if a else (.78,.85,.91), 5.4, 1.15, spread=78, fixture=a)
    illuminate('east_service', (26, 135, 16), (6, 120, 13),
               8500 if a else 4300, warm if a else (.83,.89,.94), 3.8, 0.8, spread=72, fixture=a)
    illuminate('west_machinery', (-29, 34, 18), (-36, 57, 8),
               33000 if a else 18000, warm if a else (.66,.77,.85), 3.0, 0.85, fixture=a)
    illuminate('east_break', (29, 49, 24), (37, 76, 8),
               29000 if a else 41000, (0.73, 0.84, 0.97), 8.0, 4.0)
    illuminate('west_roof', (-37, 77, 38), (-28, 57, 2),
               20000 if a else 52000, sky, 9.5, 4.0)
    illuminate('arch_sky', (-14, 103, 41), (-10 if a else -19, 144, 9),
               24000 if a else 99000, sky, 13.0, 5.0, spread=76 if a else 61)
    illuminate('floor_bounce', (20, 99, -15), (-8, 135, -8),
               11000 if a else 15000, (0.47, 0.59, 0.63), 12.0, 7.0)
    # 灯座设在井壁朝内的一侧，使破口中的人能看到不同标高的检修层。
    illuminate('pit_work', (-15.7, 40, -10.4), (7, 53, -27),
               24000 if a else 14000, warm if a else (.70,.81,.87), 2.6, 0.7, fixture=a)
    illuminate('pit_return', (14.4, 51, -17.2), (-14, 35, -14.5),
               21000 if a else 26000, (.63, .75, .78), 3.0, 1.1)
    illuminate('slab_underside', (12.5, 39, -8.4), (1, 46, -.7),
               3700 if a else 4700, (.70, .76, .78), 3.4, 1.2)
    illuminate('roof_return', (19, 49, 45), (4, 65, 30),
               16000 if a else 28000, sky, 8.0, 2.2)
    illuminate('collar_rake', (-18, 52, 32.4), (-5, 72, 38),
               17000 if a else 26000, (.76, .83, .86), 6.0, 2.1)
    illuminate('deep_pod_sky', (-1, 130, 39), (-16, 145, 19),
               16500 if a else 35500, sky, 5.2, 2.4, spread=74)
    illuminate('west_works_bounce', (-34, 106, 23), (-38, 132, 16),
               18500 if a else 23000, (.71, .78, .81), 10.0, 4.0, spread=76)
    illuminate('east_works_bounce', (39, 116, 27), (44, 142, 18),
               13500 if a else 18000, warm if a else sky, 8.0, 3.0, spread=78)
    fixtures = _service_lamps(root, steel)
    # 这些局部天光从建筑开口进入。每级只擦亮一个迎光立面，跨度之间仍有暗隙。
    for name, loc, target, energy, width, height, color in (
            ('observation', (-43,150,28), (-26,170,11), 19000, 9, 4, (.74,.83,.92)),
            ('mid_station', (16,151,58), (-4,202,18), 62000, 24, 12, (.70,.81,.94)),
            ('west_headframe', (-62,195,68), (-31,229,23), 145000, 30, 16, (.68,.80,.94)),
            ('east_viaduct', (24,257,79), (42,297,34), 185000, 33, 13, (.61,.75,.90)),
            ('back_silo', (-53,333,65), (-13,386,20), 172000, 32, 12, (.63,.76,.90)),
            ('far_crown', (12,392,166), (40,462,130), 225000, 38, 21, (.70,.80,.92)),
            ('pump_upper', (23,98,-16), (-18,122,-45), 70000, 17, 8, (.76,.84,.89)),
            ('pump_middle', (-12,110,-53), (18,139,-85), 62000, 17, 9, (.65,.77,.86)),
            ('pump_lower', (16,126,-93), (-9,149,-121), 41000, 14, 7, (.57,.70,.80)),
            ('pump_bottom', (-14,144,-136), (10,164,-165), 39000, 13, 7, (.53,.67,.79)),
            ('high_rafters', (-51,143,122), (-8,180,91), 83000, 27, 12, (.67,.77,.88))):
        lamp = illuminate(name, loc, target, energy, color, width, height, spread=83)
        lamp.data.volume_factor = .38
    # 窄裂口的三束光只有一束占主导。聚光灯穿过有限雾体，受井壁和桥体遮蔽。
    for i, (dx, dy, aperture, rel) in enumerate(((-1.5, 0.2, 12, .21), (0, 0, 14, 1.0), (2.6, 0.6, 9, .27))):
        pos = Vector((9 + dx, 132 + dy, 48))
        target = Vector(((-14 if a else -21) + dx * 2.4, 142 + dy, 8))
        lamps.append(geo.light(f'a1_light_skyslit_{i}', 'SPOT', pos, geo.look_rot(target - pos),
                               energy=rel * (105000 if a else 255000), color=sky,
                               spot=aperture, blend=.70, radius=.55, parent=root))
    fogs = []
    for tag, loc, size, density in (
            ('shaft', (0, 138, 14), (88, 79, 99), .0030 if a else .00135),
            ('left', (-37, 39, 8), (18, 106, 69), .0015),
            ('right', (37, 49, 11), (18, 98, 70), .0016),
            ('mid_service', (0,220,26), (167,76,145), .00125),
            ('far_yards', (0,345,40), (226,154,206), .0019),
            ('horizon', (0,459,53), (254,65,222), .0021),
            ('lower_pit', (0,136,-94), (93,95,130), .0013),
            ('sump', (6,157,-167), (76,59,17), .0024)):
        mat = M.volume('a1_mist_' + tag + light, (.77, .84, .87), density, .38)
        fogs.append(geo.box('a1_mist_' + tag, size, loc, mat=mat, parent=root))
    for ob in S.objs[start:]:
        ob['_vis_range'] = (177.3, 189.0)
    return dict(root=root, lights=lamps, fog=fogs, service_fixtures=fixtures)
