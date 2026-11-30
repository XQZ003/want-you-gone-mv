"""S14 (beats 116.2 .. 131.4): the test chamber - v16 on v15, "the facility rebuilds itself".

v16 (W4, the user: "落下来这一段停留过久，你拿捏好提前一些去看场景同时不会忽略方块文字，弹跳的时候希望能和场景有一定程度的
碰撞交互，又或者撞上某个机器人传送带结果把机器人撞到地面摔碎……弹跳过程中的加速效果不明显，看起来太轻飘飘的"):
  - the top-down hold ends at 120.5 (was 122.9): the camera cranes down and back to a low view across the word cubes
    (121.85), the words in the foreground and the hall being rebuilt beyond, and glides over them to the plate.
  - the flight is two hard ballistic arcs (g ~ 25-31 m/beat^2, v15's one arc was ~10) instead of one long glide:
    125.5 launch -> apex 126.9 -> down onto a second Faith Plate the facility pushes up on a column (126.0-127.0) ->
    bounce on the kick at 128.0, where the voice jumps up -> on the way up the lens clips a turret hanging on an overhead
    production line (128.5): it is torn off its hook, flies ahead of us and smashes on the landing platform (130.06) ->
    we come down hard beside it (130.25: an elastic landing) and step into the lift's portal (131).
  - the other turrets on the line wake and turn their eyes after us.
v16 r2 (the user on the samples: "测试房间弹跳碰撞不用变轨迹，只需要做一条加速感明显的弧线，碰撞时略微震动相机即可"):
  - one arc from the plate to the landing (the second plate is gone). The path is a parabola over the hall (apex
    FLOOR + 28); its timing is warped (WARP) so we leave the plate at ~36 m/beat, slow to ~9 over the top, clip the
    turret just past it on the snare (128.5) and fall harder and harder into the landing (~39 m/beat).
  - the hit knocks the camera (_jolt: cam.shake() drops anything faster than 1.3 cycles a beat, so it has its own layer);
    the turret is still thrown ahead of us and smashes on the landing platform.
  - the flight is in world.FAST (360-degree, 3-step blur) and the lens widens as we fall. (Dust hanging round the path
    was tried: under that blur it streaked into a rain of sparks, and the user asked for the arc only - removed.)
v16 r4 (the user on the 1080p review: "撞击机器人的时候加速感不够，像是慢动作故意对准机器人，而不是加速过程中碰巧撞上。
应该直接落进洞里，现在是落在旁边滑进去"):
  - the arc tops out higher (FLOOR + 36) and earlier, and the turret is clipped on the way down (129.25, kick) at
    ~22 m/beat and gathering speed; the eyes never go to it - they look where we are going, a touch ahead.
  - the turret hangs off to the upper right of the flight: the lens catches its edge (a glancing knock, _jolt).
  - it is thrown down onto the landing platform beside the portal (129.75, snare) while we dive.
  - the horizontal run bleeds off from 129.5, so the fall ends vertical, straight into the lift's portal (130.25,
    kick + snare). The landing is now inside the car below (S16, v16 r4), not on the platform beside the portal.

v15 (V7): the room, its arms, the route out and the ruined hall round it are Astra's (kit_s14_*, A2); s14_rebuild
(Claude) puts it together in front of us. Camera, the word cubes, the Faith Plate, the chalk and the hand-over to the
lift are v14's.
"""
import math
import os
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

FLOOR = -26.0
CUBE = 0.80
PITCH = 0.93
GRID_YAW = math.radians(-35)
PLATE = Vector((0, 14.0, FLOOR))
B_LAUNCH = 125.5
ELEV = Vector((0, 78.0, FLOOR + 6.0))
LIFT_FLOOR = ELEV.z + 0.50


B_FALL0, Z_FALL0, V_FALL0 = 117.0, 0.98, 6.0
B_CATCH = 118.75
Z_CATCH = FLOOR + 9.6
G_FALL = 2 * (Z_FALL0 - Z_CATCH - V_FALL0 * (B_CATCH - B_FALL0)) / (B_CATCH - B_FALL0) ** 2


def cam_z(b):
    """沿用传送门坠落、制动和缓降的原机位高度。"""
    if b <= B_FALL0:
        return Z_FALL0 - V_FALL0 * (b - B_FALL0)
    if b <= B_CATCH:
        t = b - B_FALL0
        return Z_FALL0 - V_FALL0 * t - 0.5 * G_FALL * t * t
    v1 = V_FALL0 + G_FALL * (B_CATCH - B_FALL0)
    t = b - B_CATCH
    rest_height = 8.7
    rest = FLOOR + rest_height - 0.12 * max(0.0, b - 119.6)
    w = 5.5
    return rest + (Z_CATCH - (FLOOR + rest_height) - v1 / w * math.sin(w * t)) * math.exp(-3.2 * t) if t < 2.5 else rest


def cam_ang(b):
    """俯视机位绕字面旋转的原角度。"""
    return 26.0 * E.smooth(E.prog(b, 117.1, B_CATCH)) + 16.0 * E.smooth(E.prog(b, B_CATCH, 121.6))


def build(origin):
    S = stage.Set('S14_chamber', 116.2, 131.4, origin, margin=0.2)
    with S:
        _room(S)
        _cubes(S)
        _plate(S)
        _cam(S)
        if M.ART:
            _turret_line(S)
        _chalk(S)
        if M.ART:
            # v16 r7: no lining round the lift's glass tube any more (it showed as a blue wall for a beat after the dive,
            # until it slid away at 131.3-131.95); the chamber goes at B_HANDOFF instead and S16's hall is there at once
            pt = P.portal('ch_exit_portal', 'blue', rx=1.74, ry=1.74, loc=(ELEV.x, ELEV.y, LIFT_FLOOR + 0.03))
            P.animate_portal_open(pt, S.lift_floor, 129.2, rx=1.74, ry=1.74)
            area_names = {'ch_sun', 'ch_sun2', 'ch_sun3', 'ch_fill', 'ch_gel_o', 'ch_gel_b'}
            for light in (ob for ob in S.objs if ob.name in area_names):
                watts = light.data.energy
                light['_vis_range'] = (116.0, B_HANDOFF + 0.45)
                A.set_seg(light.data, 'energy', B_HANDOFF - 0.05, B_HANDOFF + 0.4,
                          lambda b, watts=watts: watts * (1 - E.smooth(E.prog(b, B_HANDOFF - 0.05, B_HANDOFF + 0.4))), init=watts)
            pt['light']['_vis_range'] = (116.0, B_HANDOFF + 0.45)
            A.set_seg(pt['light'].data, 'energy', B_HANDOFF - 0.05, B_HANDOFF + 0.4,
                      lambda b: 120 * (1 - E.smooth(E.prog(b, B_HANDOFF - 0.05, B_HANDOFF + 0.4))))
            # v16 r7 (the user: "跳进去就是能看到下一个场景的透明玻璃，不需要切换这一下"): once we are through the portal the
            # chamber is gone - every object of it (not its lights, which fade) ends at B_HANDOFF, when S16's hall appears
            for ob in S.objs:
                if ob.type == 'LIGHT' or ob.get('_always'):
                    continue
                r = ob.get('_vis_range') or (S.b0 - S.lead, S.b1 + S.margin)
                ob['_vis_range'] = (r[0], min(r[1], B_HANDOFF))
        S.set_exit(tuple(ELEV), (0, 0, 0))
    return S


def _room(S):
    """按场景局部坐标装配，默认地板旧面向上，送墙臂与出口装置就位。"""
    from .kit_s14_floor import build_s14_floor
    from .kit_s14_walls import build_s14_walls
    from .kit_s14_path import build_s14_path
    from .kit_s14_ruins import build_s14_ruins
    from .s14_pose import apply_state

    def attach(name, builder):
        first = len(S.objs)
        value = builder(S, FLOOR)
        for ob in S.objs[first:]:
            ob['a2_group'] = name
            ob['_vis_range'] = (116.2, 131.4)
        return value

    S.a2_layout = {
        'floor': attach('翻面地板', build_s14_floor),
        'walls': attach('墙板与送墙臂', build_s14_walls),
        'path': attach('出口装配路线', build_s14_path),
        'ruins': attach('维修大厅', build_s14_ruins),
    }
    state = os.environ.get('CHAMBER_STATE')
    if state:
        for section in ('floor', 'walls', 'path'):
            apply_state(S.a2_layout[section], state)
    elif M.ART:
        from . import s14_rebuild as RB          # v15 (V7): the facility rebuilds the chamber round us
        RB.animate(S, S.a2_layout)

    # 将旧整面接收楼板收至井口原位。开孔、井套、蓝门及交给 s16 的动画保留原接口。
    white = M.panel_grid('ch_white', tile=2.0, seam=0.04,
                         base=(0.52, 0.53, 0.56) if M.ART else (0.8, 0.8, 0.78),
                         seam_col=(0.03, 0.03, 0.035), rough=0.5, vary=0.12)
    S.lift_floor = P.wall_with_hole('ch_lift_floor', 5.10, 5.10, 1.72, 1.72, 0, 0,
                                   depth=0.4, seg=192, mat=white,
                                   loc=(ELEV.x, ELEV.y, LIFT_FLOOR - 0.2))
    _station_seats(S)
    _floor_apron(S)
    _observation(S)
    _handoff_lights(S)
    _panel_lighting(S)


def _panel_lighting(S):
    """旧厂天光擦过检修设备；新墙由室内的宽面回光照明，避免贴墙检修灯烧白瓷面。"""
    import bpy
    plates=bpy.data.collections.new('A2_白瓷接收面')
    works=bpy.data.collections.new('A2_厂区设备受光')
    panel_ids=set()
    for record in S.a2_layout['walls']:
        plate=record['object']
        plates.objects.link(plate)
        panel_ids.add(plate.as_pointer())
    for ob in S.objs:
        if ob.get('a2_group') and ob.as_pointer() not in panel_ids:
            if ob.type in {'MESH','FONT','CURVE'} or ob.instance_type=='COLLECTION':
                works.objects.link(ob)
    for lamp in S.a2_layout['ruins']['lighting']['lights']:
        lamp.light_linking.receiver_collection=works
    for name,p,q,power,w,h in (
            ('rear',(-7,54,30),(0,94,20),33000,32,14),
            ('west',(-4,10,29),(-30,47,23),12500,22,10)):
        pos=Vector((p[0],p[1],FLOOR+p[2]))
        end=Vector((q[0],q[1],FLOOR+q[2]))
        lamp=geo.light('a2_room_bounce_'+name,'AREA',pos,geo.look_rot(end-pos),
                       energy=power,color=(.93,.97,1),size=w,size_y=h,spread=98)
        lamp.light_linking.receiver_collection=plates
        lamp.data.volume_factor=0
        lamp.data.specular_factor=0
        lamp['a2_group']='白瓷回光'
        lamp['_vis_range']=(116.2,131.4)


def _floor_apron(S):
    """翻板格外是原检修地坪的断唇，空格的露边能看到滑架和承托层。"""
    from . import kit_ruins as R
    b=R._Mesh(R._palette())
    def shelf(points, height):
        b.solid([(x,y,height) for x,y in points], (0,0,-1.05), 'cast', 'spall')
    shelf([(-27,-17.2),(-11,-17.2),(-12,-13.1),(-16,-8.7),(-15,9),(-17.5,19),
           (-15.1,34.4),(-19,39.3),(-26.1,39.9),(-27,26)],-1.2)
    shelf([(13.7,-16.5),(23.4,-16.2),(23.4,16.9),(21.9,23.3),(23.2,34.4),
           (16.4,39.5),(14.9,31.8),(16.1,24),(14.6,13.3)],-1.44)
    shelf([(-18.1,-17.7),(18.1,-17.7),(17.7,-10.3),(-4.7,-11.5),(-16.2,-9.8)],-1.12)
    for x,a,z0,y0,y1 in ((-17.4,2,-1.7,-14,35),(17.1,-1.4,-1.95,-15,37)):
        b.beam((x,y0,z0),(x+a,y1,z0-.35),.37,.61,'steel',True)
        for y in (-13.1,5.4,25.3):
            b.beam((x,y,z0-.15),(x*1.28,y-1.5,-6.6),.28,.44,'steel',True)
    for x in (-7.15,7.15):
        b.beam((x,9.7,-1.5),(x,17.6,-1.5),.37,.65,'steel',True)
        b.beam((x,10.1,-1.85),(x,10.1,-13.6),.44,.55,'char',True)
    ob=b.place('s14_flip_bed',S.root,(0,0,FLOOR))
    ob['a2_group']='固定装配基座'
    ob['_vis_range']=(116.2,131.4)


def _station_seats(S):
    """从通道以外的板后缘承托原发射台、从井口前唇承托固定接收圈。"""
    first = len(S.objs)
    steel = M.pbr('a2_station_steel', (.075,.098,.108), rough=.57, metal=.61)
    for side in (-1,1):
        geo.box(f'a2_plate_rail_{side}', (.26,2.85,.34),
                (side*1.19,16.9,FLOOR-.175), mat=steel)
        geo.box(f'a2_plate_pile_{side}', (.46,.60,14.0),
                (side*1.19,17.96,FLOOR-7.2), mat=steel)
        geo.box(f'a2_exit_pier_{side}', (.49,.64,23.7),
                (side*2.03,75.84,LIFT_FLOOR-12.21), mat=steel)
    geo.box('a2_exit_cap_beam', (4.95,.72,.59), (0,75.84,LIFT_FLOOR-.692), mat=steel)
    for ob in S.objs[first:]:
        ob['a2_group']='固定装配基座'
        ob['_vis_range']=(116.2,131.4)


def _observation(S):
    if M.ART:
        win = geo.empty('ch_window', (-29.79, 55, FLOOR + 56))
        recess = M.pbr('ch_window_recess', (0.035, 0.056, 0.073), rough=0.57, metal=0.25)
        casing = M.pbr('ch_window_casing', (0.10, 0.12, 0.13), rough=0.52, metal=0.42)
        geo.box('ch_window_back', (0.085, 7.6, 2.75), (0.05, 0, 0), mat=recess, parent=win)
        for side in (-1, 1):
            geo.box(f'ch_window_sill{side}', (0.46, 7.9, 0.17), (0.22, 0, side * 1.43), mat=casing, parent=win)
            geo.box(f'ch_window_jamb{side}', (0.46, 0.17, 2.78), (0.22, side * 3.86, 0), mat=casing, parent=win)
        geo.box('ch_window_pane', (0.018, 7.64, 2.72), (0.39, 0, 0), mat=M.glass_coat('ch_obs_glass', (0.85, 0.93, 0.98), 0.15, 0.18), parent=win)
        optic = M.emit('ch_window_eye', (1.0, 0.62, 0.17), 0.7)
        eye = geo.sphere('ch_window_eye', 0.35, (0.19, -0.85, 0.02), optic, 24, 12, parent=win)
        eye.scale = (0.23, 1, 1)
        FX.key_emit(optic, 124.0, 129.5, lambda b: 0.7 + 2.0 * E.pulse(b, 126.0, 0.38, 0.85))
    else:
        geo.box('ch_window', (0.2, 12, 4), (29.7, 45, FLOOR + 30), mat=M.emit('obs_win', (1.0, 0.8, 0.45), 2.0))


def _handoff_lights(S):
    """沿用六盏原光的灯名、位置与功率，由原 build 中的曲线交给电梯。"""
    geo.light('ch_sun', 'AREA', (0, 30, FLOOR + 55), (0, 0, 0), energy=20000 if M.ART else 40000, color=(0.95, 0.97, 1.0), size=50,
              shadow=True)
    geo.light('ch_fill', 'AREA', (0, -10, FLOOR + 20), geo.look_rot(Vector((0, 1, -0.3))), energy=8000,
              color=(0.8, 0.88, 1.0), size=30, shadow=True)
    geo.light('ch_sun2', 'AREA', (60, 150, FLOOR + 100), (0, 0, 0), energy=110000 if M.ART else 260000, color=(0.95, 0.97, 1.0), size=120, shadow=False)
    geo.light('ch_sun3', 'AREA', (75, 40, FLOOR + 100), (0, 0, 0), energy=50000 if M.ART else 120000, color=(0.95, 0.97, 1.0), size=80, shadow=False)
    geo.light('ch_gel_o', 'AREA', (-26, 170, FLOOR + 35), geo.look_rot(Vector((1, 0.2, 0.1))), energy=1.2e5 if M.ART else 2.2e5, color=(1.0, 0.95, 0.88) if M.ART else M.ORANGE, size=70, shadow=False)
    geo.light('ch_gel_b', 'AREA', (116, 90, FLOOR + 45), geo.look_rot(Vector((-1, 0.3, -0.1))), energy=2.6e5, color=M.BLUE, size=70, shadow=False)
    # 原大厂房的四盏无影远灯继续参与井套、原道具和电梯交接。
    # 新的实物墙、翻板和检修设施只接收本室主补光与复用的 B 灯组。
    import bpy
    excluded=bpy.data.collections.new('A2_新装配不接旧远场洗光')
    for ob in S.objs:
        if ob.get('a2_group') and (ob.type in {'MESH','CURVE','FONT'} or ob.instance_type=='COLLECTION'):
            excluded.objects.link(ob)
    for entry in excluded.collection_objects:
        entry.light_linking.link_state='EXCLUDE'
    for ob in S.objs:
        if ob.name in {'ch_sun2','ch_sun3','ch_gel_o','ch_gel_b'}:
            ob.light_linking.receiver_collection=excluded


def _cubes(S):
    words, beats = D.words(19)
    rows = [[], []]
    for wi, w in enumerate(words):
        rows[0 if wi < 3 else 1].append((w.upper(), beats[wi]))
    btn_off = M.pbr('btn_red', base=(0.5, 0.03, 0.02), rough=0.3, coat=0.8)
    btn_on = T.text_mat('btn_lit', (0.6, 0.05, 0.02), emit_str=0.0, emit_color=M.ORANGE, coat=0.8)
    face_m = M.pbr('cube_letter_plaque', (0.023, 0.037, 0.051), rough=0.72, metal=0.20)
    ltr_m = T.text_mat('cube_letter', (0.68, 0.81, 0.85), emit_str=0.50, emit_color=(0.69, 0.87, 0.98), rough=0.62)
    st = T.Style('InterDisplay-Black.ttf', 1.0, mat=ltr_m)
    st.size = CUBE * 0.59 / st.font.cap
    grid = geo.empty('counting_grid', rot=(0, 0, GRID_YAW))
    rnd = random.Random(6)
    for r, items in enumerate(rows):
        slots = []
        for w, b in items:
            clean = [(j, ch) for j, ch in enumerate(w) if ch.isalnum()]
            for i, (j, ch) in enumerate(clean):
                slots.append((ch, b + i / 16, w[j + 1:j + 2] in ("'", "’")))
            slots.append((None, None, False))
        slots = slots[:-1]
        n = len(slots)
        y = 0.96 - r * 1.92
        for k, (ch, bl, apostrophe) in enumerate(slots):
            x = (k - (n - 1) / 2) * PITCH
            btn = geo.cyl(f'btn{r}_{k}', CUBE * 0.56, 0.12, 32, (x, y, FLOOR + 0.06), mat=btn_on if ch else btn_off, bev=0.03, parent=grid)
            btn['alpha'] = 1.0
            if ch is None:
                continue
            A.set_seg(btn, '["glow"]', 116, 131.4, lambda b, bl=bl: 0.0 if b < bl else 4.0 * E.pulse(b, bl, 0.02, 0.6) + 1.2,
                      init=0.0)
            cube = P.storage_cube(f'dc{r}_{k}', CUBE, companion=False, loc=(x, y, FLOOR + 0.12 + CUBE / 2), parent=grid)
            geo.box(f'dc_plaque{r}_{k}', (CUBE * 0.85, CUBE * 0.85, 0.023), (0, 0, CUBE / 2 + 0.023),
                    mat=face_m, bev=0.010, parent=cube)
            T.make_line(f'dcl{r}_{k}', [ch], st, loc=(0, -CUBE * 0.295, CUBE / 2 + 0.037), parent=cube)
            if apostrophe:
                x_mark = min(0.35 * CUBE, st.font.adv(ch) * st.size * 0.5 + 0.04 * CUBE)
                mark_pts = [(CUBE * px, CUBE * py) for px, py in
                            ((-0.045, -0.092), (0.007, -0.078), (0.056, 0.031), (0.038, 0.078), (-0.030, 0.078), (-0.053, 0.025), (-0.014, -0.005))]
                mark = geo.poly_extrude(f'dcl_quote{r}_{k}', mark_pts, 0.002, (x_mark, 0.25 * CUBE, CUBE / 2 + 0.038),
                                        mat=ltr_m, parent=cube)
                mark['alpha'] = 1.0
            fall = 0.5
            z_land = FLOOR + 0.12 + CUBE / 2
            z0 = cam_z(bl - fall) - 1.2
            spin = rnd.uniform(-0.6, 0.6)

            def loc(b, x=x, y=y, bl=bl, z_land=z_land, z0=z0):
                if b < bl:
                    t = max(0.0, (b - (bl - fall)) / fall)
                    return (x, y, z0 + (z_land - z0) * t * t)
                t = b - bl
                return (x, y, z_land + 0.25 * max(0.0, math.sin(math.pi * t / 0.3)) * math.exp(-t * 4) if t < 0.3 else z_land)

            def sq(b, bl=bl):
                s = E.pulse(b, bl, 0.01, 0.3)
                return (1 + 0.18 * s, 1 + 0.18 * s, 1 - 0.28 * s)
            A.set_seg(cube, 'location', bl - fall - 0.05, bl + 0.6, loc, init=loc(bl - fall - 0.05))
            A.set_seg(cube, 'scale', bl - 0.05, bl + 0.8, sq)
            A.set_seg(cube, 'rotation_euler', bl - fall - 0.05, bl + 0.2,
                      lambda b, bl=bl, spin=spin: (0, 0, spin * max(0.0, bl - b) / fall))
            vis = (bl - fall - 0.05, 131.4)
            for o in [cube] + list(cube.children_recursive):
                o['_vis_range'] = vis


def _plate(S):
    """保留原信仰板及其发射动作。"""
    root = geo.empty('faith', tuple(PLATE))
    base = M.pbr('faith_base', base=(0.3, 0.31, 0.33), rough=0.35, metal=0.4)
    geo.box('faith_frame', (3.2, 3.2, 0.25), (0, 0, 0.12), mat=M.black_metal(), parent=root, bev=0.05)
    pad = geo.box('faith_pad', (2.7, 2.7, 0.18), (0, 0, 0.3), mat=base, parent=root, bev=0.05)
    chev = M.emit('faith_chev', M.BLUE_HOT, 6.0)
    for i in range(3):
        geo.poly_extrude(f'faith_ch{i}', [(-0.9, -0.2 + i * 0.5), (0, 0.3 + i * 0.5), (0.9, -0.2 + i * 0.5),
                                          (0.9, 0.05 + i * 0.5), (0, 0.55 + i * 0.5), (-0.9, 0.05 + i * 0.5)], 0.02,
                         (0, -0.6, 0.1), (0, 0, 0), chev, pad)

    def padz(b):
        if b < B_LAUNCH - 0.35:
            return 0.3
        if b < B_LAUNCH:
            return 0.3 - 0.12 * E.in_cubic(E.prog(b, B_LAUNCH - 0.35, B_LAUNCH))
        return 0.3 + 0.9 * E.spring(b - B_LAUNCH, 0.35, 0.3) * math.exp(-(b - B_LAUNCH) * 1.5) + 0.0
    A.set_seg(pad, 'location', 123, 128, lambda b: (0, 0, padz(b)))
    geo.light('faith_glow', 'POINT', (0, 0, 1.0), energy=300, color=M.BLUE_HOT, radius=0.5, parent=root)


# v16 r4 (W4''' - the user on the 1080p review: "撞击机器人的时候加速感不够，像是慢动作故意对准机器人，而不是加速过程中碰巧撞上。
# 应该直接落进洞里，现在是落在旁边滑进去"): the flight - one arc from the plate straight down into the lift's portal
# (beats, metres; s14 local). r3 met the turret just past the top of the arc (~9 m/beat) after turning the eyes onto it
# for a beat and a half, and came down on the platform 5.5 m short of the portal. Now the top is higher and earlier
# in the flight, the turret is clipped on the way down (B_HIT, ~22 m/beat and gathering), the eyes only ever look
# where we are going, and the last of the horizontal run bleeds off so the fall ends vertical in the portal (B_IN).
B_HIT = 129.25                              # kick
B_IN = 130.25                               # kick + snare: through the portal on the landing platform
B_HANDOFF = 130.3                           # v16 r7: the chamber goes and the lift's hall is there (we are 2 m down the tube)
EYE = 1.7                                   # camera height above a plate's root
PORTAL = Vector((ELEV.x, ELEV.y, LIFT_FLOOR + 0.03))
APEX_Z = FLOOR + 36.0
WARP = (1.0, 1.4)                           # speed leaving the plate / arriving, as multiples of an evenly timed throw
B_BRAKE, BRAKE_K = 129.5, 0.7               # from here the horizontal run bleeds off (smoothstep ** BRAKE_K)


def _fly_table():
    """the flight sampled 72 times a beat: a parabola from the plate (apex APEX_Z) whose own time runs through a cubic
    Hermite of the beat (end slopes WARP: fast off the plate, slow over the top, faster and faster down); from B_BRAKE
    its horizontal speed is wound down to nothing at B_IN, and the parabola's far end is moved on until the integrated
    run ends exactly over the portal"""
    p0 = Vector((0, PLATE.y - 0.2, FLOOR + EYE))
    d = B_IN - B_LAUNCH
    n = int(round(d * 72))
    up, down = APEX_Z - p0.z, APEX_Z - PORTAL.z
    s = math.sqrt(2 * up) + math.sqrt(2 * down)
    g = s * s
    vz0 = math.sqrt(2 * g * up)
    w0, w1 = WARP
    y_end = PORTAL.y
    for _ in range(40):
        rows, y, vy_prev = [], p0.y, None
        for i in range(n + 1):
            b = B_LAUNCH + d * i / n
            t = i / n
            u = -2 * t ** 3 + 3 * t * t + w0 * (t ** 3 - 2 * t * t + t) + w1 * (t ** 3 - t * t)
            du = (6 * t - 6 * t * t + w0 * (3 * t * t - 4 * t + 1) + w1 * (3 * t * t - 2 * t)) / d
            vy = (y_end - p0.y) * du * (1 - E.smooth(E.prog(b, B_BRAKE, B_IN)) ** BRAKE_K)
            if vy_prev is not None:
                y += 0.5 * (vy + vy_prev) * d / n
            vy_prev = vy
            rows.append((Vector((0, y, p0.z + vz0 * u - 0.5 * g * u * u)), Vector((0, vy, (vz0 - g * u) * du))))
        miss = PORTAL.y - y
        y_end += miss
        if abs(miss) < 1e-4:
            break
    return rows


_FLY = _fly_table()
B_APEX = B_LAUNCH + (B_IN - B_LAUNCH) * max(range(len(_FLY)), key=lambda i: _FLY[i][0].z) / (len(_FLY) - 1)


def arc_at(b):
    """the camera on the flight (B_LAUNCH .. B_IN): position and velocity (m/beat)"""
    x = (min(max(b, B_LAUNCH), B_IN) - B_LAUNCH) / (B_IN - B_LAUNCH) * (len(_FLY) - 1)
    i = min(int(x), len(_FLY) - 2)
    f = x - i
    (p0, v0), (p1, v1) = _FLY[i], _FLY[i + 1]
    return p0.lerp(p1, f), v0.lerp(v1, f)


def _gaze_path(b):
    """where the eyes go in the air: where we are going, a touch ahead of the flight. While we rise they stay well under
    the flight line (looking up at the far roof, a 30 m/beat climb reads as a slow push; looking ahead, the near walls
    pour down past us); over the top they come round onto the flight, and down it into the portal. Nothing is looked at
    on the way in - the turret is met, not aimed for (after the hit, _gaze follows it a little)."""
    p, _ = arc_at(b)
    _, v = arc_at(b + 0.12)
    d = v.normalized()
    w = 0.3 + 0.7 * E.smooth(E.prog(b, B_APEX - 0.4, B_APEX + 0.6))
    d = Vector((d.x, d.y, w * d.z)).normalized()
    return p + d * 12.0


def _up(b):
    """the up hint: plain up while we rise, tipping toward +Y (the way we were flying) as the fall turns vertical, so
    the frame keeps its top toward the far side of the portal and the lift's doors"""
    return (0.0, 3.0 * E.smooth(E.prog(b, B_APEX, B_IN)), 1.0)


# the turret conveyor - an overhead line that carries turrets across the hall, wall to wall (v16 r3)
LINE_V = 1.6                                # m/beat along +X; it runs all the time we are in the hall
PITCH_T = 3.4                               # one carrier every 3.4 m
X_IN, X_OUT = -29.9, 42.8                   # the hall's walls at the line's height (v16 r4: ray-cast on the built set at 127.5-129, y 67-70, 28-33 m up):
PORT_D = 3.0                                # the line comes out of a housing on the west wall and goes into one on the east
# the hit turret's body centre at B_HIT: a metre straight down the line of sight - the lens hits it square (the user on
# the r4 sample: "撞击时正中机器人，并且机器人应该从眼前飞过摔掉地上，现在看不清这个过程，不过跳跃的幅度和速度我是满意的";
# the first r4 tries clipped its edge off to the side, and it left the frame as a smear)
_pc, _vc = arc_at(B_HIT)
_fw = (_gaze_path(B_HIT) - _pc).normalized()
HIT_C = _pc + _fw * 1.0
HIT_X, LINE_Y = HIT_C.x, HIT_C.y
T_FEET = 0.69                               # body centre above the turret's root (its feet)
TILT = 0.0                                  # hanging turrets hang plumb; the near ones turn their faces up after us
RAIL_Z = HIT_C.z - T_FEET + 1.38 + 1.55 + 0.25
P_HIT = Vector((HIT_X, LINE_Y + 0.05, HIT_C.z - T_FEET))   # the hit turret's root when it is torn off
B_SMASH = 129.75                            # snare: knocked on ahead of us over the portal, it smashes on the pad's far rim
P_SMASH = Vector((1.6, 80.2, FLOOR + 6.5))  # (the pad round the portal: |x| < 2.5, y 75.5-80.5; the strip in front of it
#                                             stays under the bottom of the frame all through the dive - ray-cast map)
G_T = 26.0
ROOF_Z = FLOOR + 128.0                      # the hall's roof over the line (ray-cast on the built set: 128.6-131 m)
V_OUT = (P_SMASH - P_HIT) / (B_SMASH - B_HIT) + Vector((0, 0, 0.5 * G_T * (B_SMASH - B_HIT)))


def turret_at(b):
    """the hit turret's root on its throw (B_HIT .. B_SMASH)"""
    tt = min(max(b, B_HIT), B_SMASH) - B_HIT
    return P_HIT + V_OUT * tt + Vector((0, 0, -0.5 * G_T * tt * tt))


FOLLOW = 0.4                                # how far the eyes go after the thrown turret (0..1)


def _gaze(b):
    """the line of sight: _gaze_path, and after the hit partly after the turret as it flies on and down ahead of us
    (eased in over 0.18 beat, eased out over 0.3 beat after it smashes - it lands just beyond the portal, so the eyes
    come back to the portal anyway). Kept the turret in frame all the way and the turn under 6 deg/frame (numerical
    check, scratchpad w4r4)."""
    g = _gaze_path(b)
    if b <= B_HIT:
        return g
    p, _ = arc_at(b)
    w = FOLLOW * E.smooth(E.prog(b, B_HIT, B_HIT + 0.18)) * (1 - E.smooth(E.prog(b, B_SMASH, B_SMASH + 0.3)))
    d = (g - p).normalized().lerp((turret_at(b) + Vector((0, 0, T_FEET)) - p).normalized(), w)
    return p + d.normalized() * 12.0


LENS = ((125.75, 19.0), (126.5, 20.0), (127.5, 21.0), (128.5, 20.5), (129.25, 19.0), (129.75, 17.5),
        (130.25, 16.0))                     # wide off the plate, wider and wider as we fall


def _lens(b):
    for (b0, l0), (b1, l1) in zip(LENS, LENS[1:]):
        if b <= b1:
            return l0 + (l1 - l0) * E.prog(b, b0, b1)
    return LENS[-1][1]


def _jolt(b0, rot=(0.018, -0.011, 0.014), pos=0.05, freq=3.2, decay=0.14):
    """a short knock at b0: a damped wobble, camera-local radians (peak ~1 degree), plus a small push back"""
    def fn(b):
        t = b - b0
        if t < 0 or t > 0.8:
            return None
        e = math.exp(-t / decay) * math.sin(2 * math.pi * freq * t)
        e2 = math.exp(-t / decay) * math.sin(2 * math.pi * freq * 0.73 * t + 0.6) * min(1.0, t / 0.03)
        back = -arc_at(b0)[1].normalized() * pos * math.exp(-t / decay) * min(1.0, t / 0.03)
        return {'rot': (rot[0] * e, rot[1] * e2, rot[2] * e), 'pos': tuple(back)}
    C.layer(fn)


def _cam(S):
    k = S.key
    # the drop through the portal and the top-down view of the words (v14/v15) - now only until 120.5
    for b in (117.2, 117.4, 117.6, 117.8, 118.0, 118.2, 118.4, 118.6, 118.75, 118.9, 119.05, 119.2, 119.4, 119.65, 120.0,
              120.5):
        a = math.radians(cam_ang(b))
        k(b, (0, 0, cam_z(b)), (0, 0.001, FLOOR), up=(math.sin(a), math.cos(a), 0), lens=24 - 3 * E.smooth(E.prog(b, 117.4, 119.3)), fstop=11)
    # v16: crane down and back to the foot of the words (they read upright from there: their tops point along the grid's +Y)
    gy = Vector((math.sin(-GRID_YAW), math.cos(-GRID_YAW), 0))
    k(121.15, (-1.3, -2.2, FLOOR + 5.6), (0.9, 2.2, FLOOR + 0.3), up=tuple((gy + Vector((0, 0, 0.6))).normalized()), lens=22, fstop=11)
    k(121.85, (-3.4, -5.4, FLOOR + 2.7), (1.6, 5.5, FLOOR + 1.0), lens=21, fstop=9)
    k(122.6, (-3.0, -4.6, FLOOR + 2.6), (1.4, 9.0, FLOOR + 2.2), lens=21, fstop=9)
    k(123.4, (-1.2, 3.0, FLOOR + 3.0), (0.3, 14.0, FLOOR + 1.6), lens=22, fstop=8)
    k(124.3, (0, PLATE.y - 0.7, FLOOR + 1.95), (0, PLATE.y + 9.3, FLOOR + 3.45), lens=24, fstop=8)
    k(B_LAUNCH, (0, PLATE.y - 0.2, FLOOR + EYE), (0, PLATE.y + 14, FLOOR + 6.0), lens=24, fstop=8, stop=True)
    # v16 r4: the arc, keyed every quarter beat with its own velocity, down through the portal (the landing in the
    # lift's car below is S16's, v16 r4)
    for b in [125.75 + 0.25 * i for i in range(14)] + [129.125 + 0.125 * i for i in range(9)]:
        p, v = arc_at(b)          # every 1/8 beat from 129.125, so the turn after the turret is in the keys
        k(b, tuple(p), tuple(_gaze(b)), up=_up(b), lens=_lens(b), fstop=11, vel=tuple(v))
    p, v = arc_at(B_IN)
    k(B_IN, tuple(p), tuple(p + Vector((0, 0.4, -12.0))), up=_up(B_IN), lens=_lens(B_IN), fstop=11, vel=tuple(v))
    _jolt(B_HIT)
    from .. import world as W                # the flight and the drop into the car get the 360-degree, 3-step blur
    W.FAST = W.FAST + ((125.45, 130.6),)
    print(f'[s14] v16 r4 flight: apex {B_APEX:.2f} at {APEX_Z - FLOOR:.0f} m; '
          + ', '.join(f'{b}: {arc_at(b)[1].length:.1f} m/beat' for b in (B_LAUNCH, B_APEX, B_HIT, B_IN))
          + f'; turret line at y {LINE_Y:.1f}, rail {RAIL_Z - FLOOR:.1f} m', flush=True)


def _station(name):
    """one carrier of the conveyor as a prototype, instanced all along the line: trolley, rod, hook and a turret hanging
    by its back (the same parts as the seven near carriers built in _turret_line; no eye light, no laser)"""
    import bpy
    blk = M.black_metal()
    steel = M.pbr('line_steel', base=(0.16, 0.17, 0.19), rough=0.42, metal=0.8)

    def build():
        geo.box(f'{name}_trolley', (0.7, 0.8, 0.3), (0, 0, -0.1), mat=steel, bev=0.03)
        geo.box(f'{name}_rod', (0.07, 0.07, 1.55), (0, 0, -0.25 - 0.78), mat=blk)
        geo.box(f'{name}_hook', (0.32, 0.12, 0.1), (0, 0, -0.25 - 1.55), mat=blk)
        t = P.turret(f'{name}_t', (0, 0.05, -0.25 - 1.55 - 1.38), (TILT, 0, 0), laser_len=0.01)
        for ob in [t['light']] + [o for o in t['root'].children_recursive if 'laser' in o.name]:
            bpy.data.objects.remove(ob, do_unlink=True)
    return P.proto(name, build)


def _port(name, x_wall, side, lamp):
    """an inlet (side=+1: its mouth faces +X, turrets come out) or outlet (side=-1) of the conveyor: a black housing
    PORT_D deep on the hall wall round the rail, dark inside, amber lamps round the mouth"""
    blk = M.black_metal()
    dark = M.pbr('line_port_dark', base=(0.004, 0.004, 0.005), rough=0.9)
    xc, xm = x_wall + side * PORT_D / 2, x_wall + side * PORT_D            # housing centre, its mouth
    zt, zb, w = RAIL_Z + 0.9, RAIL_Z - 3.9, 2.6                             # mouth top, bottom, width
    geo.box(f'{name}_top', (PORT_D, w + 0.9, 0.5), (xc, LINE_Y, zt + 0.25), mat=blk, bev=0.04)
    geo.box(f'{name}_bot', (PORT_D, w + 0.9, 0.5), (xc, LINE_Y, zb - 0.25), mat=blk, bev=0.04)
    for sy in (-1, 1):
        geo.box(f'{name}_side{sy}', (PORT_D, 0.45, zt - zb + 1.0), (xc, LINE_Y + sy * (w / 2 + 0.225), (zt + zb) / 2), mat=blk,
                bev=0.04)
        geo.box(f'{name}_lamp{sy}', (0.06, 0.06, zt - zb), (xm + side * 0.03, LINE_Y + sy * (w / 2 + 0.06), (zt + zb) / 2), mat=lamp)
    geo.box(f'{name}_lamp_top', (0.06, w, 0.06), (xm + side * 0.03, LINE_Y, zt + 0.06), mat=lamp)
    geo.box(f'{name}_back', (0.2, w + 0.9, zt - zb + 1.0), (x_wall - side * 0.1, LINE_Y, (zt + zb) / 2), mat=dark)


def _turret_line(S):
    """v16 r3 (the user: "测试房间挂着的机器人应该是在专门运送机器人的悬挂传送带上，然后恰好传送带运行过程中其中一个机器人被相机
    角色碰到。在相机看传送带是无限运行的", then "传送带不用完全没有尽头，允许出现墙壁上输入口和输出口"): an overhead conveyor
    that carries turrets across the hall from an inlet on the west wall to an outlet on the east wall. A carrier every
    PITCH_T m, all moving at LINE_V the whole time we are in the hall; a chain runs along both faces of the beam, a row of
    lamps under it, and each port's lamps flash as a turret passes its mouth. The seven carriers round the one we hit are
    full turrets (they sway, wake and turn their eyes after us); the rest are instances of one carrier, on the line only
    between the back walls of the two housings."""
    import bmesh
    blk = M.black_metal()
    steel = M.pbr('line_steel', base=(0.16, 0.17, 0.19), rough=0.42, metal=0.8)
    x0r, x1r = X_IN - 0.1, X_OUT + 0.1
    L, xc = x1r - x0r, (x0r + x1r) / 2
    geo.box('line_rail', (L, 0.34, 0.5), (xc, LINE_Y, RAIL_Z + 0.25), mat=steel, bev=0.03)
    geo.box('line_rail_lip', (L, 0.6, 0.08), (xc, LINE_Y, RAIL_Z), mat=blk)
    hang = ROOF_Z - (RAIL_Z + 0.5)            # v16 r4: the hangers go all the way up into the roof
    for i in range(int((L - 2 * PORT_D) / 7.0) + 1):
        geo.box(f'line_hanger{i}', (0.18, 0.18, hang), (X_IN + PORT_D + 3.0 + i * 7.0, LINE_Y, RAIL_Z + 0.5 + hang / 2), mat=blk)
    # the chain: link plates on both faces of the beam, moving with the carriers (what is outside the hall at either end
    # is behind the housings' back walls)
    bm = bmesh.new()
    x = X_IN - LINE_V * (131.4 - 116.2) - 1.0
    while x < X_OUT:
        for side in (-1, 1):
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r['verts']:
                v.co = Vector((x + v.co.x * 0.3, LINE_Y + side * 0.2 + v.co.y * 0.04, RAIL_Z + 0.25 + v.co.z * 0.12))
        x += 0.45
    chain = geo.obj('line_chain', geo._mesh_from_bm('line_chain', bm), mat=steel)
    A.set_seg(chain, 'location', 116.2, 131.4, lambda b: (LINE_V * (b - 116.2), 0, 0), init=(0, 0, 0))
    lamp = M.emit('line_lamp', (1.0, 0.72, 0.38), 6.0)
    FX.rail_lights('line_lamps', (X_IN + PORT_D, LINE_Y - 0.33, RAIL_Z - 0.05), (X_OUT - PORT_D, LINE_Y - 0.33, RAIL_Z - 0.05),
                   int((L - 2 * PORT_D) / 2.0), 0.06, lamp)
    period = PITCH_T / LINE_V
    for name, x_wall, side in (('line_in', X_IN, 1), ('line_out', X_OUT, -1)):
        xm = x_wall + side * PORT_D
        ph0 = B_HIT + (xm - HIT_X) / LINE_V            # a carrier crosses the mouth at ph0 + n * period
        pl = M.emit(f'{name}_lampm', (1.0, 0.62, 0.22), 3.0)
        FX.key_emit(pl, 116.2, 131.4, lambda b, ph0=ph0: 3.0 + 14.0 * E.pulse((b - ph0) % period, 0.0, 0.04, 0.5))
        _port(name, x_wall, side, pl)
    for sx in (-1, 1):
        geo.light(f'line_lamp{sx}', 'SPOT', (sx * 17.6, LINE_Y - 1.2, RAIL_Z - 0.4), geo.look_rot(Vector((-sx * 0.6, 0.2, -1))),
                  energy=900, color=(1.0, 0.82, 0.6), spot=50, blend=0.6, radius=0.2)
    station = _station('line_station')
    rnd = random.Random(1428)
    shards = None
    k_lo = int((X_IN - HIT_X - LINE_V * (131.4 - B_HIT)) / PITCH_T) - 1
    k_hi = int((X_OUT - HIT_X + LINE_V * (B_HIT - 116.2)) / PITCH_T) + 1
    for k in range(k_lo, k_hi + 1):
        x0 = HIT_X + k * PITCH_T - (B_HIT - 116.2) * LINE_V

        def tx(b, x0=x0):
            return x0 + (b - 116.2) * LINE_V
        if abs(k) > 3:
            # in the hall only between the housings' back walls (it appears and goes 1 m behind them)
            b_on = max(116.2, 116.2 + (X_IN - 1.0 - x0) / LINE_V)
            b_off = min(131.4, 116.2 + (X_OUT + 1.0 - x0) / LINE_V)
            if b_off <= b_on:
                continue
            ob = P.instance(f'line_st{k}', station, (tx(116.2), LINE_Y, RAIL_Z))
            A.set_seg(ob, 'location', 116.2, 131.4, lambda b, tx=tx: (tx(b), LINE_Y, RAIL_Z), init=(tx(116.2), LINE_Y, RAIL_Z))
            ob['_vis_range'] = (b_on, b_off)
            continue
        i = k + 3
        trolley = geo.empty(f'line_trolley{i}', (tx(116.2), LINE_Y, RAIL_Z))
        geo.box(f'line_trolley{i}_b', (0.7, 0.8, 0.3), (0, 0, -0.1), mat=steel, parent=trolley, bev=0.03)
        rod = geo.empty(f'line_rod{i}', (0, 0, -0.25), parent=trolley)
        geo.box(f'line_rod{i}_m', (0.07, 0.07, 1.55), (0, 0, -0.78), mat=blk, parent=rod)
        geo.box(f'line_hook{i}', (0.32, 0.12, 0.1), (0, 0, -1.55), mat=blk, parent=rod)
        A.set_seg(trolley, 'location', 116.2, 131.4, lambda b, tx=tx: (tx(b), LINE_Y, RAIL_Z), init=(tx(116.2), LINE_Y, RAIL_Z))
        # each turret hangs by its back from the hook, facing -Y (toward us as we come)
        t = P.turret(f'line_t{i}', (0, 0, 0), (0, 0, 0), laser_len=0.01)
        troot = t['root']
        z_body = RAIL_Z - 0.25 - 1.55 - 1.38      # the root (feet) of a hanging turret
        if k != 0:
            troot.parent = rod
            troot.location = (0, 0.05, -1.55 - 1.38)
            troot.rotation_euler = (TILT, 0, 0)
            # they sway on the line; as we come down at them, they wake and turn their eyes after us
            ph = rnd.uniform(0, 6.3)
            A.set_seg(rod, 'rotation_euler', 116.2, 131.4,
                      lambda b, ph=ph: (0.05 * math.sin(1.3 * b + ph), 0.04 * math.sin(0.9 * b + ph), 0.0), init=(0, 0, 0))
            body = t['body']

            def aim(b, tx=tx, body=body):
                w = E.smooth(E.prog(b, 128.3, 128.9))
                if w == 0:
                    return (0.0, 0.0, 0.0)
                pc, _ = arc_at(b)
                d = pc - Vector((tx(b), LINE_Y, z_body + T_FEET))
                yaw = math.atan2(d.x, -d.y)
                pitch = math.atan2(d.z, math.hypot(d.x, d.y))
                return (w * max(-0.6, min(0.6, pitch)), 0.0, w * max(-1.2, min(1.2, yaw)))
            A.set_seg(body, 'rotation_euler', 128.2, 131.4, aim, init=(0, 0, 0))
            A.set_seg(t['light'].data, 'energy', 128.0, 131.4, lambda b: 40.0 * E.smooth(E.prog(b, 128.3, 128.6)), init=0.0)
            continue
        # the hit turret: hangs until B_HIT, torn off and thrown ahead of us (turret_at), lands on the platform and breaks
        spin = Vector((rnd.uniform(4, 7), rnd.uniform(-3, 3), rnd.uniform(-5, -2)))

        def tloc(b, tx=tx):
            return (tx(b), LINE_Y + 0.05, z_body) if b < B_HIT else tuple(turret_at(b))
        troot.location = tloc(116.2)
        A.set_seg(troot, 'location', 116.2, B_SMASH + 0.02, tloc, init=tloc(116.2))
        A.set_seg(troot, 'rotation_euler', B_HIT - 0.05, B_SMASH + 0.02,
                  lambda b: tuple(Vector((TILT, 0, 0)) + spin * max(0.0, b - B_HIT)), init=(TILT, 0, 0))
        A.set_seg(rod, 'rotation_euler', B_HIT - 0.05, 131.4,      # the empty hook swings on
                  lambda b: (0.6 * math.sin(2 * math.pi * max(0.0, b - B_HIT) / 1.1) * math.exp(-max(0.0, b - B_HIT) / 1.2), 0.0, 0.0),
                  init=(0, 0, 0))
        for o in [troot] + list(troot.children_recursive):
            o['_vis_range'] = (116.2, B_SMASH + 0.02)
        FX.burst('line_snap', 40, tuple(P_HIT + Vector((0, 0, 1.2))), b=B_HIT, life=0.8, speed=4.0, spread=1.0,
                 direction=tuple(_fw + Vector((0.4, 0, 0.5))), gravity=20.0, drag=0.8, size=0.012, kind='shard', seed=1431,
                 mat=M.emit('line_spark', (1.0, 0.7, 0.3), 30.0))
        shards = (troot, spin)
    _turret_smash(S, shards)


def _on_pad(q):
    """solid ground at the landing platform's top (FLOOR + 6.5), from the ray-cast map: the strip in front of the portal
    and the pad round it (the portal's hole r ~1.8, pits either side of the pad and beyond it)"""
    if 71.8 <= q.y <= 75.2:
        return -8.0 <= q.x <= 6.5
    return abs(q.x) <= 2.6 and q.y <= 80.6 and math.hypot(q.x, q.y - PORTAL.y) > 1.8


def _turret_smash(S, shards):
    """the hit turret in pieces on the landing platform (wyg.fracture, Sol S1): they keep some of its momentum, skid,
    hop once and lie; sparks and a flash at the impact"""
    from mathutils import Euler
    from .. import fracture as FR
    troot, spin = shards
    b_smash, g, v_out = B_SMASH, G_T, V_OUT
    tt = b_smash - B_HIT
    p_land = turret_at(b_smash)
    res = FR.fracture(troot, pieces=26, seed=1432, focus=(0.0, -0.1, 0.3), focus_weight=0.5, name='line_shard')
    rot0 = Euler(tuple(Vector((TILT, 0, 0)) + spin * tt))
    M_land = Matrix.Translation(p_land) @ rot0.to_matrix().to_4x4()
    rnd = random.Random(1433)
    floor_z = FLOOR + 6.5
    for pc in res['pieces']:
        ob = pc['ob']
        c = M_land @ Vector(pc['center'])
        c.z = max(c.z, floor_z + 0.05)
        out = (c - p_land - Vector((0, 0, 0.2)))
        out = out.normalized() if out.length > 1e-3 else Vector((0, 0, 1))
        v = Vector((v_out.x * 0.5, v_out.y * 0.35, 0)) + out * rnd.uniform(2.0, 6.0) + Vector((0, 0, rnd.uniform(2.0, 6.0)))
        w = Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-9, 9)))
        mu = rnd.uniform(2.5, 4.0)                           # skid deceleration (1/beat)
        # v16 r4: it lands on the pad's far rim - a piece that skids off the pad (into the pit, or into the portal) falls
        t_edge = next((i / 100 for i in range(161) if not _on_pad(c + Vector((v.x, v.y, 0)) * (1 - math.exp(-mu * i / 100)) / mu)), None)
        ob.parent = None
        ob.matrix_parent_inverse.identity()
        ob.rotation_mode = 'XYZ'

        def hop(t, c=c, v=v):
            h0 = c.z - floor_z
            z = h0 + v.z * t - 0.5 * g * t * t
            if z < 0.0:                                      # one small hop, then it lies
                t1 = (v.z + math.sqrt(v.z * v.z + 2 * g * h0)) / g
                vz2 = 0.3 * (g * t1 - v.z)
                t2 = t - t1
                z = max(0.0, vz2 * t2 - 0.5 * g * t2 * t2)
            return z

        def loc(b, c=c, v=v, mu=mu, hop=hop, t_edge=t_edge):
            t = max(0.0, b - b_smash)
            horiz = Vector((v.x, v.y, 0)) * (1 - math.exp(-mu * t)) / mu
            z = hop(t)
            if t_edge is not None and t > t_edge:            # over the edge: it drops
                z = min(z, hop(t_edge)) - 0.5 * g * (t - t_edge) ** 2
            return (c.x + horiz.x, c.y + horiz.y, floor_z + z)
        A.set_seg(ob, 'location', b_smash - 0.02, 131.4, loc, init=loc(b_smash))
        A.set_seg(ob, 'rotation_euler', b_smash - 0.02, 131.4,
                  lambda b, w=w, mu=mu: tuple(Vector(rot0) + w * (1 - math.exp(-mu * max(0.0, b - b_smash))) / mu), init=tuple(rot0))
        ob['_vis_range'] = (b_smash, 131.4)
    res['root']['_vis_range'] = (b_smash, 131.4)
    FX.burst('line_smash', 120, tuple(p_land + Vector((0, 0, 0.3))), b=b_smash, life=1.0, speed=6.0, spread=1.0,
             direction=(0.1, 0.6, 0.5), gravity=24.0, drag=0.6, size=0.014, kind='shard', seed=1434,
             mat=M.emit('line_spark2', (1.0, 0.65, 0.25), 40.0))
    lt = geo.light('line_smash_l', 'POINT', tuple(p_land + Vector((0, 0, 0.8))), energy=0.0, color=(1.0, 0.5, 0.2), radius=0.3)
    A.set_seg(lt.data, 'energy', b_smash - 0.05, 131.4, lambda b: 3000 * E.pulse(b, b_smash, 0.01, 0.35), init=0.0)
    lt['_vis_range'] = (b_smash - 0.05, 131.4)
    print(f'[s14] v16 turret: smashes at {b_smash:.2f} at {tuple(round(x, 1) for x in p_land)}, {len(res["pieces"])} pieces', flush=True)


def _landings():
    """每个字方块的原落地拍点。"""
    if not D.lyrics_enabled():
        return D.LETTER_BEATS[18]
    words, beats = D.words(19)
    out = []
    for w, b in zip(words, beats):
        for i, ch in enumerate([c for c in w if c.isalnum()]):
            out.append(b + i / 16)
    return out


def _chalk(S):
    """保留字区及信仰板旁的粉笔涂鸦。"""
    dark = lambda c, k=0.45: tuple(x * k for x in c)
    words, beats = D.words(19)
    lands = _landings()
    DD.tally(20, (-15.5, -5.6, FLOOR + 0.2), (1, 0, 0), (0, 1, 0), 0.9, beats=[lands[min(i, len(lands) - 1)] + 0.05 for i in range(20)],
             color=dark(DD.RED), glow=0.0, dur=0.2)
    for ob in list(S.objs):
        if ob.name.startswith('dd_tally1') and ob.get('density') is not None:
            ob['density'] = 3.0
    DD.place('w_jump', (3.6, PLATE.y - 0.2, FLOOR + 0.2), (0, 0, math.radians(8)), 0.9, b=122.9, dur=0.8, color=dark(DD.BLUE), glow=0.0, density=3.0)
    DD.place('arrow', (2.2, PLATE.y + 1.6, FLOOR + 0.2), (0, 0, math.radians(200)), 0.55, b=123.7, dur=0.3, color=dark(DD.BLUE), glow=0.0, density=3.0)
    DD.place('stickman', (-3.4, PLATE.y + 0.3, FLOOR + 0.2), (0, 0, math.radians(-10)), 1.6, b=123.2, dur=0.9, color=dark(DD.ORANGE, 0.6), glow=0.0,
             density=3.0)
