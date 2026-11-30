"""S14 装配墙。坐标单位为米，每段的局部 +X 沿墙，−Y 朝测试室。"""
import math
import random

from .. import geo
from .kit_panels import _object, make_arm, make_panel
from .s14_pose import xform


# 各列给出起始排、截止排（不含）和底座绕伸出轴的安装方向（¼ 圈）。
# 0/2 向上或下收，1/3 向左右收；东侧折角的板向回风口转，避开相邻承台。
_RUNS = (
    ('launch_west', (-30, -18), (-30, 22), ((0, 4, 0), (0, 5, 0), (0, 5, 2), (0, 6, 0), (0, 6, 0))),
    ('west_service', (-30, 22), (-30, 46), ((0, 6, 2), (3, 6, 1), (3, 7, 2))),
    ('observation', (-30, 46), (-30, 70), ((0, 7, 0), (0, 8, 2), (0, 8, 0))),
    ('west_return', (-30, 70), (-30, 92.5), ((0, 8, 2), (0, 5, 3), (0, 3, 2))),
    ('rear', (-30, 94), (30, 94), ((0, 6, 0), (0, 7, 0), (0, 7, 2), (0, 3, 1),
                                    (0, 2, 3), (0, 2, 0), (0, 5, 0), (0, 7, 0))),
    ('east_return', (30, 92.5), (30, 70), ((0, 7, 2), (0, 6, 0), (0, 2, 2))),
    ('intake', (30, 70), (24, 50), ((0, 2, 0), (0, 3, 2), (0, 5, 1))),
    ('bridge_station', (24, 50), (24, 26), ((0, 8, 2), (0, 8, 0), (2, 5, 2))),
    ('launch_east', (24, 26), (24, -14), ((2, 5, 0), (0, 5, 1), (0, 4, 3), (0, 4, 0), (0, 3, 0))),
    ('entry_east', (24, -18), (9, -18), ((0, 3, 2), (0, 2, 2))),
    ('entry_west', (-10, -18), (-28, -18), ((0, 3, 0), (0, 4, 0))),
)

_ARM_SCALE = 1.5
_ARM_LENGTH = 5.4
# A1 圆盘的两个接触面：板背 +0.46，腕端 −0.052（后者随整条臂放大）。
_SOCKET = 0.46 / _ARM_SCALE + 0.052
_BASE_Y = (_ARM_LENGTH + _SOCKET) * _ARM_SCALE
_SPAR_Y = _BASE_Y + 0.18 * _ARM_SCALE


def _rack(p, pitch, spans):
    """承臂背后的开腹钢架。柱前翼缘贴紧 A1 底座，廊口从后侧悬吊。"""
    for i, (lo, hi, _) in enumerate(spans):
        u = (i + 0.5) * pitch
        bottom, top = (lo*5 if lo else -4.5), hi*5 + 0.55
        height, mid = top-bottom, (top+bottom)/2
        for depth in (0.11, 1.19):
            p.box((u, _SPAR_Y + depth, mid), (1.65, 0.22, height), 'arm_jacket')
        p.box((u, _SPAR_Y + 0.65, mid), (0.34, 0.88, height), 'arm_cast')
        p.box((u, _SPAR_Y + 0.65, bottom+0.15), (1.86, 1.49, 0.30), 'steel')
        if i:
            # 搭接高度只取相邻柱的共同部分，高开口上方没有横杆穿过。
            level = min(hi, spans[i-1][1])*5 - 0.42
            p.box((u-pitch/2, _SPAR_Y+0.82, level), (pitch, 0.57, 0.68), 'arm_cast')
            p.bar((u-pitch, _SPAR_Y+0.82, level),
                  (u-0.17, _SPAR_Y+0.82, level-2.55), 0.30, 0.34, 'arm_jacket')


def _emitter_seat(p):
    """东壁独立的高位鞍座。对方横梁在 x=24、y=41、高 52 处插入。"""
    p.box((0, 1.16, 0), (2.8, 2.32, 2.10), 'arm_jacket')
    p.box((0, 3.98, -0.68), (2.78, 5.90, 0.64), 'arm_cast')
    for u in (-5, 3):
        p.box((u, _SPAR_Y+0.61, -5.93), (1.48, 1.19, 12.54), 'steel')
        p.bar((u, _SPAR_Y+0.61, -7.53), (u*0.18, 0.94, -0.72), 0.53, 0.64, 'arm_jacket')
        p.bar((u, _SPAR_Y+0.61, 0), (u*0.18, 1.60, 0), 0.45, 0.51, 'steel')


def _air_intake(p):
    """右侧墙折角的回风口。弯头、翻边和斜叶后面有进风空间。"""
    for u in (-4.10, 4.10):
        p.box((u, 3.14, 0), (0.34, 6.37, 3.40), 'arm_jacket')
    for z in (-1.69, 1.69):
        p.box((0, 3.14, z), (8.52, 6.37, 0.26), 'arm_jacket')
    for z in (-1.12, -0.40, 0.32, 1.04):
        p.bar((-3.93, 0.63, z), (3.93, 0.63, z), 0.72, 0.10, 'steel')
        p.bar((-3.93, 0.90, z+0.16), (3.93, 0.90, z+0.16), 0.23, 0.33, 'arm_cast')
    p.box((0, 6.71, 0), (8.23, 0.29, 3.62), 'arm_cast')
    for u in (-3.75, 3.75):
        p.bar((u, 0.86, -1.84), (u, 6.51, -4.68), 0.26, 0.32, 'steel')
    p.box((0, 6.54, -4.24), (8.44, 0.44, 1.04), 'steel')
    p.bar((-3.9, 6.54, -4.24), (-4.38, 7.82, -9.45), 0.39, 0.49, 'steel')
    p.bar((3.75, 6.54, -4.24), (2.58, 7.82, -4.45), 0.39, 0.49, 'steel')


def _fixed(name, build, parent, loc):
    # A1 几何助手给每个副本标了 S22 的时间。去掉该属性，跟随当前 S14 的可见区间。
    ob = _object('s14_wall_'+name, 's14_wall_'+name, build, parent, loc)
    del ob['_vis_range']
    return ob


def _wall_plate(rig, label, bank, col, row, pitch, roll):
    name = f's14_wall_{label}_{col:02}_{row:02}'
    rng = random.Random(name)
    wear = rng.uniform(0.04, 0.21)
    if label in ('west_service', 'intake') or (label == 'rear' and col >= 6):
        wear += rng.uniform(0.08, 0.28)
    arm = make_arm(name+'_drive', _ARM_LENGTH, rig, style=rng.randrange(6))
    base, wrist = arm['base'], arm['wrist']
    u, z = (col+0.5)*pitch, (row+0.5)*5.0
    base.location = (u, _BASE_Y, z)
    base.rotation_euler = (0, roll, 0)
    base.scale = (_ARM_SCALE,)*3
    panel = make_panel(name, pitch-0.09, 4.91, wrist, damaged=wear)
    panel.location = (0, -_SOCKET, 0)
    panel.rotation_euler = (0, -roll, 0)
    panel.scale = (1/_ARM_SCALE,)*3
    for ob in (panel, base, *arm['joints']):
        del ob['_vis_range']

    transverse = abs(math.sin(roll)) > 0.5
    if transverse:
        shoulder, elbow = rng.uniform(-28, -24), rng.uniform(71, 77)
        face_angle = rng.uniform(60, 82)
    else:
        shoulder, elbow = rng.uniform(-41, -28), rng.uniform(76, 91)
        face_angle = rng.uniform(58, 86)
    angles = (shoulder, elbow, face_angle-shoulder-elbow)
    return {
        'object': panel, 'kind': 'wall_panel', 'row': row, 'col': col,
        'section': label, 'bank': bank, 'arm': arm, 'mount': rig,
        'built_center_in_mount': (u, 0.0, z),
        'hinge_local': tuple(panel['hinge_local']), 'hinge_axis_local': (1.0, 0.0, 0.0),
        'joint_axes_local': arm['joint_axes_local'],
        'built': [xform(joint) for joint in arm['joints']],
        'ruined': [xform(joint, rot=(math.radians(a), 0, 0))
                   for joint, a in zip(arm['joints'], angles)],
    }


def build_s14_walls(S, FLOOR):
    """返回逐板的两态记录。安装架和底座固定，三处 X 轴关节驱动独立腕端的墙板。"""
    records = []
    for bank, (label, a, b, spans) in enumerate(_RUNS):
        dx, dy = b[0]-a[0], b[1]-a[1]
        yaw = math.atan2(dy, dx)
        length = math.hypot(dx, dy)
        pitch = length/len(spans)
        rig = geo.empty('s14_wall_mount_'+label, (a[0], a[1], FLOOR),
                        (0, 0, yaw), parent=S.root)
        _fixed(label+'_rack', lambda p: _rack(p, pitch, spans), rig, (0, 0, 0))
        for col, (lo, hi, quarter_turns) in enumerate(spans):
            roll = quarter_turns*math.pi/2
            for row in range(lo, hi):
                records.append(_wall_plate(rig, label, bank, col, row, pitch, roll))
        if label == 'bridge_station':
            _fixed('emitter_seat', _emitter_seat, rig, (9, 0, 52))
        elif label == 'intake':
            _fixed('return_air', _air_intake, rig, (pitch*1.13, 1.55, 19))
    return records
