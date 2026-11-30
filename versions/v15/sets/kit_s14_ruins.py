"""S14 的地板下与墙后。坐标相对本场地坪，空中的吊车向测试室供应墙板。"""
import math
import random

from mathutils import Vector

from .. import geo, mat as M
from . import kit_ruins as R, kit_ruin_detail as D
from .kit_lighting import build_ruins_lighting


def _observation_gallery(b):
    """窗的原点是 (-29.79,55,56)。临室侧保留贯通的窗孔和原玻璃。"""
    for y in (48, 62):
        b.box((-40.5, y, 18.4), (3.6, 3.2, 54), 'cast')
        b.beam((-40.5, y, 44.5), (-30.6, y, 52.1), 1.05, 1.25, 'steel', True)
        b.beam((-42, y, 51.5), (-30.3, y, 51.5), .85, 1.25, 'char', True)
    b.box((-36.8, 55, 52.4), (13.6, 20, 1.28), 'cast')
    b.box((-36.8, 55, 60.1), (13.6, 20, 1.38), 'cast')
    b.box((-43.3, 55, 56), (.95, 20, 7.2), 'sheet')
    for y in (45.4, 64.6):
        b.box((-36.5, y, 56), (13.0, .74, 7.3), 'cast')
    for y in (48.05, 61.95):
        b.box((-30.48, y, 56), (.86, 6.1, 6.8), 'cast')
    for z in (53.7, 58.3):
        b.box((-30.48, 55, z), (.86, 7.86, 1.63), 'cast')
    R._catwalk(b, (-41.5, 64.6, 52.9), (-41.5, 80, 50.4), 2.3, broken=True)


def _repair_crane(b):
    """承重墩、悬臂、小车、滑轮组和一块被夹持的待修墙板。"""
    for x, y in ((25, 108), (35, 108), (25, 117), (35, 117)):
        b.box((x, y, -11.5), (6.5, 6.5, 13), 'cast')
    R._headframe(b, 30, 109, -5.5, 75, 13, 8.2, 5, 'steel')
    boom_start, boom_tip = (40, 115, 72), (-6, 96, 67.5)
    R._truss(b, boom_start, boom_tip, 4.2, 4.7, 9, 'steel', True)
    for dx in (-1.55, 1.55):
        b.cable((30+dx, 109, 77.3), (-5+dx, 96.2, 67.6), .18, .19, 'char')
    b.box((39.8, 115, 71.3), (6.1, 5.7, 5.1), 'cast')
    b.beam((31.8, 110, 43), (36, 113.3, 66.7), 1.05, 1.4, 'rust', True)

    x, y = 3, 99.7
    b.box((x, y, 62.8), (6.4, 4.5, 1.85), 'char')
    for dx in (-1.65, 1.65):
        for z, radius, finish in ((62.1, 1.42, 'steel'), (55.9, .90, 'rust')):
            center = Vector((x+dx, y, z))
            for dy in (-.41, .41):
                rim = [center + Vector((radius*math.cos(i*math.tau/28), dy,
                                         radius*math.sin(i*math.tau/28))) for i in range(29)]
                b.pipe(rim, .19, finish, 8)
                for angle in (0, math.pi/3, 2*math.pi/3):
                    spoke = Vector((radius*math.cos(angle), 0, radius*math.sin(angle)))
                    hub = center + Vector((0, dy, 0))
                    b.beam(hub-spoke, hub+spoke, .19, .24, finish)
            b.pipe([center+Vector((0,-.76,0)), center+Vector((0,.76,0))], .32, 'char', 12)
        for sign in (-1, 1):
            b.pipe([(x+dx+sign*1.4,y,62.1), (x+dx+sign*.89,y,55.9)], .115, 'char', 8)
        b.beam((x+dx,y,55.9), (x+dx,y,54.4), .42, .55, 'steel')

    # 夹具咬住面板的两个顶角。外壳缺了一角，里面的折边及工字筋可见。
    b.beam((-1.6,y,54.35), (7.6,y,54.35), .80, .85, 'rust', True)
    def face(u, h):
        return Vector((x+u, y+.20*u+.17*h, 53.2+h-.075*u))
    corners = [(-3.65,0), (3.65,0), (3.65,-5.4), (2.4,-6.7), (-3.65,-6.7)]
    outline = [face(u,h) for u,h in corners]
    b.solid(outline, (0,.48,0), 'char')
    panels = (
        ((-3.48,-.16),(-.15,-.16),(-.15,-6.49),(-3.48,-6.49)),
        ((.15,-.16),(3.48,-.16),(3.48,-4.65),(2.0,-5.32),(.15,-4.83)),
    )
    for shape in panels:
        b.solid([face(u,h) for u,h in shape], (0,-.18,0), 'enamel', 'enamel')
    for u in (-2.8, 2.8):
        ear = face(u,-.55)
        b.beam((x+u,y,54.35), ear-Vector((0,.36,0)), .52, .62, 'steel')
        b.box(ear-Vector((0,.28,0)), (.76, .68, 1.0), 'rail')
    b.beam(face(.15,-5), face(2.43,-6.47), .19, .26, 'rust')
    b.box((30, 107.1, 73.6), (5.2, 2.0, 2.3), 'char')
    b.box((30, 106.05, 73.6), (2.0, .16, .5), 'lamp')


def _northlight(b):
    """第二跨的采光屋顶折向吊车。下层开裂的铁皮在上层漫射玻璃上投出轮廓。"""
    def surface(x, y, dz=0):
        return Vector((x, y, 148-.33*y+.055*x+dz))

    # 西侧一大片板皮从冷接缝翻起；开口沿东侧主梁变窄，通向卷扬机。
    profile = [(-30,-22,27), (19,-22,24), (36,-34,26), (52,-32,19),
               (71,-20,21), (87,-24,14), (103,-12,18), (116,-18,14),
               (141,-17,13), (161,-8,11), (192,-11,9)]
    for (y0,l0,r0),(y1,l1,r1) in zip(profile,profile[1:]):
        for a,c,d,e in ((-128,l0,l1,-128),(r0,128,128,r1)):
            b.solid((surface(a,y0),surface(c,y0),surface(d,y1),surface(e,y1)),
                    (0,0,.85), 'soffit', 'soffit')
        b.beam(surface(r0,y0,-.48),surface(r1,y1,-.48),.46,.95,'char',True)
    b.solid([surface(-38,-35,4),surface(35,-35,4),surface(35,195,4),surface(-38,195,4)],
            (0,0,.32), 'clerestory', 'clerestory')
    for y,left,right in ((-12,-24,28),(44,-34,24),(99,-19,20),(154,-15,14)):
        b.beam(surface(left,y+3,2.8),surface(right,y-3,2.8),.58,.91,'char',True)
    # 失去中央山墙的旧装卸跨。两翼下接基础，透过崩口能一直望见更远的 A1 检修层。
    for y, outline in (
        (192,((-104,-24),(-37,-24),(-36,25),(-27,32),(-30,48),
              (-24,50),(-25,63),(-15,74),(-12,82),(-40,83),(-104,78))),
        (200,((20,-24),(109,-24),(109,92),(38,88),(36,79),(23,75),
              (27,65),(20,58),(24,45),(17,33)))):
        b.solid([(x,y,z) for x,z in outline], (0,4.3,0), 'far_gable','spall')
    R._truss(b,(-28,192,82),(37,200,87.5),3.1,3.8,9,'distant')
    R._catwalk(b,(-40,190,50),(-22,188.5,48.4),2.4,'char')
    for x,y,top in ((-55,192,82),(-37,192,80),(38,200,87),(67,200,89)):
        b.beam((x,y-.8,-18),(x,y-.8,top),1.17,1.62,'distant',True)
    for x,z,r in ((39,72,.96),(42,68,.66)):
        b.pipe([(x,199,z),(x,199,42),(x-1.3,198,39.5),(x-4.1,198,39.5)],
               r,'rust',10)

    # 吊车主塔到侧廊的检修轨；回绳经过中间滑轮，再折回主塔顶部的双卷扬。
    mount, head = (-34,48,82), (30,109,74.5)
    R._truss(b, mount, head, 2.4, 3.5, 8, 'char')
    trolley = Vector((-5.84,74.84,78.7))
    b.box(trolley,(3.1,2.5,1.25),'steel')
    axle = trolley + Vector((0,-.23,-1.41))
    for dy in (-.43,.43):
        rim = [axle+Vector((1.25*math.cos(i*math.tau/24),dy,
                            1.25*math.sin(i*math.tau/24))) for i in range(25)]
        b.pipe(rim,.17,'rust',8)
        for direction in (0,math.pi/3,2*math.pi/3):
            spoke = Vector((1.13*math.cos(direction),0,1.13*math.sin(direction)))
            center = axle+Vector((0,dy,0))
            b.beam(center-spoke,center+spoke,.16,.22,'char')
    for dy in (-.3,.3):
        b.cable((-33,48+dy,79),axle+Vector((0,dy,-1.2)),.85,.12,'char')
        b.cable(axle+Vector((0,dy,-1.2)),(28,109+dy,76.5),1.1,.12,'char')


def _glass():
    """背光夹丝玻璃的透亮与脏污随米制坐标变化，飞行中保持固定在玻璃上。"""
    mat = M.pbr('s14_factory_wired_glass', (.10,.14,.16), rough=.76, spec=.22,
                emit=(.19,.26,.30), emit_str=.76)
    tree = mat.node_tree
    if tree.nodes.get('s14_glass_grime'):
        return mat
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.name = 's14_glass_grime'
    noise.inputs['Scale'].default_value = .066
    noise.inputs['Detail'].default_value = 3.4
    coords = tree.nodes.new('ShaderNodeTexCoord')
    tree.links.new(coords.outputs['Object'],noise.inputs['Vector'])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    low,high = ramp.color_ramp.elements
    low.position,low.color = .26,(.096,.14,.17,1)
    high.position,high.color = .77,(.33,.42,.46,1)
    tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
    shader = next(node for node in tree.nodes if node.type=='BSDF_PRINCIPLED')
    tree.links.new(ramp.outputs[0],shader.inputs['Emission Color'])
    return mat


def _upper_shell(b):
    """悬臂上方的旧厂房由侧墙承担，天窗与缺损从不同高度透光。"""
    for side, foot_y, crown in ((-1, 48, 82), (1, 41, 74), (1, 86, 73)):
        x = side*40
        b.box((x, foot_y, 16), (4.0, 4.6, 51), 'cast')
        b.beam((x,foot_y,40), (x,foot_y,crown), 1.25, 1.6, 'steel', True)
        b.beam((x,foot_y,crown-13), (side*26,foot_y,crown-.6), .73, 1.16, 'steel', True)
    b.beam((28,41,52.0), (40,41,52.0), 1.25, 1.65, 'steel', True)
    b.beam((29,41,51.4), (40,41,41.2), .76, .94, 'char', True)
    R._truss(b, (-40,8,82), (-40,98,82), 3.5, 3.6, 9, 'steel')
    R._truss(b, (40,-6,74), (40,109,74), 4.0, 4.1, 12, 'char')
    # 侧廊上残存的大幅折板，内缘参差，中央天井的最近挑口仍在 x=-14、+21 以外。
    for edge in (
        ((-46,7,81),(-16,7,86),(-17,33,86),(-22,40,85),(-19,51,85),(-45,55,81)),
        ((-45,55.6,81),(-20,51.6,85),(-14,68,86),(-24,74,84),(-21,91,85),(-45,98,81)),
        ((21,-5,77),(44,-6,73),(44,56,73),(31,52,76),(25,37,77),(22,26,77)),
        ((33,55,76),(44,57,73),(44,108,73),(22,98,77),(26,82,76),(24,73,76)),
    ):
        b.solid(edge, (0,0,.64), 'soffit', 'soffit')
    _northlight(b)
    # 逆看方向是进料墙；观察窗侧的断面较高，中央进料槽低于外侧挑檐。
    line = [(-45,41),(-33,43),(-24,35),(-17,35),(-12,21),(1,19),
            (6,24),(16,24),(20,41),(39,46),(45,43)]
    for (x,z),(next_x,next_z) in zip(line,line[1:]):
        b.solid([(x,-23,-29),(next_x,-23,-29),(next_x,-23,next_z),(x,-23,z)],
                (0,-2.7,0), 'cast')
    for x, z in ((-33,43),(-12,21),(6,24),(20,41),(39,46)):
        b.beam((x,-22.7,-8),(x,-22.7,z), .85, 1.08, 'steel', True)
    R._catwalk(b, (-32,-21.5,14), (-11,-21.5,12.8), 2.1, broken=True)


def _vegetation(root, rng):
    """A1 的扫描树丛、断缝土床、垂藤放在实际承台上。"""
    scans, mats = D._scans(), D._palette()
    plants = []
    for i,(side,x,y,z,length,width,phase,tree_height) in enumerate((
            (-1,35.5,55.6,60.93,11.5,4.8,.62,6.6),
            (1,37.3,73.7,9.4,8.3,3.6,1.27,0),
            (-1,34.6,66,7.94,7.2,3.3,2.8,0))):
        b = R._Mesh(mats)
        at, crack = D._bed(b,side,x,y,z,length,width,phase,rng)
        D._litter(b,at,crack,width,length,rng)
        D._vine_curtain(b,at,side,width,length,rng,root,mats['stem'],f's14_ivy_{i}')
        b.place(f's14_root_bed_{i}',root)
        if tree_height:
            v = 1.4
            plants.append(D._plant(scans['tree_small_02_LOD1'],'s14_tower_birch',
                                   at(crack(v),v,-.07),tree_height,.58,root,3.6))
        for j,asset in enumerate(('shrub_03_a_LOD0','shrub_04_b_LOD0','shrub_03_c_LOD0')):
            v = length*(j-1)*.28
            plants.append(D._plant(scans[asset],f's14_shrub_{i}_{j}',at(crack(v),v,-.08),
                                   rng.uniform(.88,1.9),rng.random()*math.tau,root,1.6))
    return plants


def build_s14_ruins(S, FLOOR):
    """在当前 Set 构建。geometry 不含灯组；lighting 沿用 A1 的 lights、fog 和 service_fixtures。"""
    start = len(S.objs)
    root = geo.empty('s14_ruins', (0,0,FLOOR))
    palette, rng = R._palette(), random.Random(14226)
    palette['clerestory'] = _glass()
    palette['soffit'] = M.pbr('s14_smoke_stained_roof',(.055,.067,.072),rough=.92,spec=.17,
                              noise_color=.75,noise_scale=.25,bump=.13,bump_scale=1.6,
                              emit=(.052,.072,.085),emit_str=.34)
    palette['far_gable'] = M.pbr('s14_distant_gable',(.046,.062,.068),rough=.91,
                                  emit=(.06,.078,.089),emit_str=.40,noise_color=.75,noise_scale=.12)
    b = R._Mesh(palette)
    for side in (-1,1):
        R._side_bay(b,side,rng)
        b.box((side*37,42,-6.65),(13,95,.70),'cast')
        R._outer_station(b,side)
        R._front_lip(b,side)
        R._abutment(b,side)
    b.place('s14_plant_galleries',root)

    b = R._Mesh(palette)
    R._underworks(b,rng)
    b.place('s14_lower_plant',root,(0,-10,-4))
    b = R._Mesh(palette)
    # 同 A1 B 灯具一一对位的旧厂检修线路，所有过轴段都在远墙以外或深井内。
    for a,e,w,h,n,mat,deck in R._SERVICE_STEEL:
        R._truss(b,a,e,w,h,n,mat,deck)
    R._catwalk(b,(-32,111,9.3),(-8.6,105.4,2.9),3.5)
    R._catwalk(b,(34,118,10.3),(19,109.5,6.3),3.2,'rust')
    R._far_yards(b)
    b.place('s14_outlying_works',root)
    b = R._Mesh(palette)
    _observation_gallery(b)
    _upper_shell(b)
    b.place('s14_roof_and_watchroom',root)
    b = R._Mesh(palette)
    _repair_crane(b)
    crane = b.place('s14_panel_repair_crane',root)
    plants = _vegetation(root,rng)
    geometry = list(S.objs[start+1:])

    light_start = len(S.objs)
    lighting = build_ruins_lighting(S,0,'B')
    lighting['root'].parent = root
    # 检修廊在测试室墙背面，两侧靠近镜头的 B 灯只擦亮设备，收住照向镜头的雾斑。
    for lamp in lighting['lights']:
        if lamp.location.y < 100:
            lamp.data.volume_factor *= .14
    # 原设置的灯具名留给 S22；本场只给刚实例化的独立物体改名。
    for ob in S.objs[light_start:]:
        ob.name = 's14_' + ob.name
        if ob.data is not None:
            ob.data.name = 's14_' + ob.data.name
    for name,loc,target,watts,width,height in (
            ('tower_window',(-20,69,74),(-35,54,57),19000,8,5),
            ('northlight',(-11,77,89),(12,104,56),82000,18,9),
            ('crane_edge',(42,128,83),(15,100,56),58000,12,6),
            ('upper_return',(6,42,72),(-9,79,84),18000,13,5)):
        rotation = geo.look_rot(Vector(target)-Vector(loc))
        lamp = geo.light('s14_'+name, 'AREA', loc, rotation, energy=watts,
                         color=(.60,.80,1.0), size=width, size_y=height, spread=83, parent=lighting['root'])
        lighting['lights'].append(lamp)
    for ob in S.objs[start:]:
        ob['_vis_range'] = (S.b0,S.b1)
    return dict(root=root, geometry=geometry, lighting=lighting, crane=crane, plants=plants)
