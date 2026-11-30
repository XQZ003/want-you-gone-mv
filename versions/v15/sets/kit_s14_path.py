"""S14 出口装配。桥由高位检修台落到右侧回折步道，近侧铺板接入井口。"""
import math

import bpy
from mathutils import Vector

from .. import geo, mat as M
from .kit_panels import make_panel
from .s14_pose import xform
from .s14_projector import make_projector, MOUTH_WIDTH


def _strut(name, a, b, width, height, material, parent):
    a, b = Vector(a), Vector(b)
    delta = b - a
    return geo.box(name, (width, height, delta.length), tuple((a+b)*0.5),
                   delta.to_track_quat('Z', 'Y').to_euler(), material, parent=parent)


def _record(ob, kind, row, col, ruined, built):
    return dict(object=ob, kind=kind, row=row, col=col, ruined=ruined, built=built)


def _landing(S, floor, steel, piston):
    # 0 号行位于井口近端。后面各行只铺双侧翼；空出的中央通槽供原井口和降落镜头穿过。
    xs = (-15.4, -11.2, -7.0, -2.55, 2.55, 7.0, 11.3, 15.1)
    bands = ((70.9, 75.45, range(1, 7)), (75.45, 79.8, (0, 1, 6)),
             (79.8, 84.4, (0, 1, 6)), (84.4, 88.0, (6,)),
             (88.0, 90.0, (6,)), (90.0, 93.0, (5, 6)))
    result = []
    for row, (y0, y1, columns) in enumerate(bands):
        for col in columns:
            x0, x1 = xs[col:col+2]
            x, y = (x0+x1)/2, (y0+y1)/2
            name = f'a2_landing_r{row}_c{col}'
            plate = make_panel(name, x1-x0-0.045, y1-y0-0.045, S.root, clean_far=True)
            top = floor+6.50
            plate.location = (x, y, top-0.192)
            plate.rotation_euler.x = -math.pi/2
            if row == 5 and col == 5:
                # 桥端接入白平台的暗色承口压条，随这一块板沉入或到位。
                geo.box(name+'_bridge_sill', (3.08,0.06,0.41), (0,-0.196,-(y1-y0)/2+0.227),
                        mat=steel, parent=plate)
            # 面板反面的原版接盘朝下。柱塞随承板升降，油缸上口固定在上一次坍塌的楼面以下。
            gland = floor-4.85
            pin_height = plate.location.z-0.44-gland
            geo.cyl(name+'_barrel', 0.47, 3.9, 12, (x, y, gland-2.02), mat=steel, parent=S.root)
            geo.cyl(name+'_gland', 0.52, 0.27, 16, (x, y, gland-0.11), mat=steel, parent=S.root)
            ram = geo.cyl(name+'_ram', 0.28, 1, 16, (x, y, gland), mat=piston, parent=S.root, z0=0)
            ram.scale.z = pin_height
            down = floor-3.10+0.26*math.sin(row*1.38+col*0.72)
            result.append(_record(plate, 'landing', row, col,
                                  [xform(plate, loc=(x,y,down)), xform(ram, scale=(1,1,down-0.44-gland))],
                                  [xform(plate), xform(ram)]))
    return result


def _light_sheet():
    """弯曲的细亮线浮在半透明蓝色上。本地坐标同时随桥面的长度控制变换。"""
    name = 'a2_hardlight_sheet'
    if name in M._CACHE:
        return M._CACHE[name]
    mat = M.emit(name, (0.035, 0.32, 0.82), 1.52, alpha=0.58)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1.80, 0.23, 0)
    links.new(tex.outputs['Object'], stretch.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.91
    noise.inputs['Detail'].default_value = 1.5
    links.new(stretch.outputs[0], noise.inputs['Vector'])
    bend = nodes.new('ShaderNodeVectorMath')
    bend.operation = 'SCALE'
    bend.inputs['Scale'].default_value = 1.85
    links.new(noise.outputs['Color'], bend.inputs[0])
    bent = nodes.new('ShaderNodeVectorMath')
    bent.operation = 'ADD'
    links.new(stretch.outputs[0], bent.inputs[0])
    links.new(bend.outputs[0], bent.inputs[1])
    veins = nodes.new('ShaderNodeTexVoronoi')
    veins.voronoi_dimensions = '2D'
    veins.feature = 'DISTANCE_TO_EDGE'
    veins.inputs['Scale'].default_value = 1.25
    links.new(bent.outputs[0], veins.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    stops = ramp.color_ramp.elements
    stops[0].color = (0.10,0.65,0.97,1)
    stops[1].position = 0.065
    stops[1].color = (0.009,0.13,0.46,1)
    stops.new(0.021).color = (0.04,0.33,0.73,1)
    links.new(veins.outputs['Distance'], ramp.inputs[0])
    links.new(ramp.outputs['Color'], nodes['EM'].inputs['Color'])
    return mat


def _bridge(S, floor, steel, edge):
    x, y, height = 9.15, 44.0, 51.0
    run, drop = 90.0-y, height-6.50
    length = math.hypot(run, drop)
    rot = (-math.atan2(drop, run), 0, 0)
    mouth = geo.empty('a2_lightbridge_mouth', (x,y,floor+height), rot, parent=S.root)
    emitter = make_projector('a2_lightbridge_projector', mouth)
    emitter.scale = (1.5,)*3
    width = MOUTH_WIDTH*emitter.scale.x
    # 座梁插入右壁 x=24 的鞍座。上层检修踏台接入光桥的侧面，机身前方保持净空。
    geo.box('a2_projector_wall_boom', (15.1,0.67,0.92), (16.65,41,floor+52), mat=steel, parent=S.root)
    geo.box('a2_projector_yoke_crosshead', (3.52,0.72,0.71), (x,41,floor+52), mat=steel, parent=S.root)
    geo.box('a2_projector_service_deck', (13.4,2.65,0.33), (17.45,42.05,floor+51.34),
            mat=steel, parent=S.root)
    geo.box('a2_projector_step_off', (2.2,2.74,0.23), (11.47,44.30,floor+50.62),
            rot=rot, mat=steel, parent=S.root)
    for i, side in enumerate((-1,1)):
        _strut(f'a2_projector_yoke_{i}', (x+side*1.35,41,floor+52),
               (x+side*1.35,43.49,floor+51.48), 0.35,0.40,steel,S.root)
    _strut('a2_projector_boom_brace', (23.75,41,floor+52.2), (11.6,42.95,floor+51.22),
           0.24,0.28,steel,S.root)
    beam = geo.empty('a2_hardlight_length', parent=mouth)
    beam['length_axis_local'] = (0.0,1.0,0.0)
    beam['built_length_m'] = length
    half = width/2
    mesh = bpy.data.meshes.new('a2_lightbridge_membrane')
    mesh.from_pydata([(-half,0,0),(half,0,0),(half,length,0),(-half,length,0)],[],[(0,1,2,3)])
    mesh.update()
    geo.obj('a2_hardlight_surface', mesh, parent=beam, mat=_light_sheet())
    for side in (-1,1):
        geo.box('a2_hardlight_edge_'+str(side), (0.12,length,0.049),
                (side*(half-0.06),length/2,0), mat=edge, parent=beam)
    return _record(beam, 'bridge', 0, 0, [xform(beam, scale=(1,0.0001,1))], [xform(beam)])


def _rectangle(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


def _circle(x,y,r):
    return [(x+r*math.cos(math.tau*i/24),y+r*math.sin(math.tau*i/24)) for i in range(24)]


def _stroke(a, b, width):
    dx, dy = b[0]-a[0], b[1]-a[1]
    ratio = width/(2*math.hypot(dx,dy))
    nx, ny = -dy*ratio, dx*ratio
    return [(a[0]-nx,a[1]-ny),(b[0]-nx,b[1]-ny),(b[0]+nx,b[1]+ny),(a[0]+nx,a[1]+ny)]


def _bezier(points, t):
    u = 1-t
    return tuple(sum(w*p[d] for w,p in zip((u**3,3*u*u*t,3*u*t*t,t**3),points)) for d in (0,1))


def _sign_art():
    """整面矢量原稿。数字和图记在切割后成为各活动板自己携带的印刷面。"""
    art = []
    def ink(points):
        art.append((points, 2, 0.006))
    def paper(points):
        art.append((points, 1, 0.012))
    ink([(-3.85,3.33),(-2.36,4.62),(-1.29,4.62),(-1.29,-1.88),(-2.58,-1.88),
         (-2.58,3.06),(-3.85,2.11)])
    cx, cy = 1.40, 2.50
    def bowl(angle, rx, ry):
        return (cx+rx*math.cos(angle),cy+ry*math.sin(angle))
    for i in range(48):
        a,b = math.tau*i/48,math.tau*(i+1)/48
        ink([bowl(a,2.13,2.13),bowl(b,2.13,2.13),bowl(b,0.98,1.04),bowl(a,0.98,1.04)])
    # 数字 9 的下行笔画从字碗右侧连续转入下钩，保留完整的负形。
    outer = ((3.53,2.50),(3.68,-0.23),(3.08,-1.89),(0.23,-1.89))
    inner = ((2.38,2.50),(2.53,0.31),(2.28,-0.72),(0.23,-0.72))
    for i in range(24):
        a,b=i/24,(i+1)/24
        ink([_bezier(outer,a),_bezier(outer,b),_bezier(inner,b),_bezier(inner,a)])
    ink(_rectangle(-3.95,-2.45,3.95,-2.34))
    for x in (-2.78,0.0,2.78):
        ink(_rectangle(x-1.15,-4.93,x+1.15,-2.78))
    def line(a,b,w=0.13):
        paper(_stroke(a,b,w))
    # 方块：等轴测三面和圆形面章。
    x,y = -2.78,-3.85
    corners=[(x,y+.78),(x+.72,y+.40),(x+.72,y-.45),(x,y-.80),(x-.72,y-.42),(x-.72,y+.40)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        line(a,b)
    for p in (corners[1],corners[3],corners[5]):
        line((x,y+.06),p)
    paper(_circle(x+.39,y-.18,.15))
    # 弹射测试：倾斜的信仰板、离板的人体与前方的轨迹点。
    line((-.86,-4.55),(-.23,-4.24),.19)
    paper(_circle(.11,-3.23,.20))
    for a,b,w in (((-.03,-3.48),(-.42,-3.95),.21),((-.39,-3.87),(-.74,-3.75),.14),
                  ((-.36,-3.92),(-.46,-4.22),.14),((-.12,-3.58),(.25,-3.67),.14),
                  ((.25,-3.67),(.50,-3.47),.14)):
        line(a,b,w)
    for px,py,r in ((.51,-3.20,.077),(.74,-3.25,.069),(.94,-3.38,.060)):
        paper(_circle(px,py,r))
    # 出口：门洞边线与穿门箭头。
    x=2.78
    for a,b in (((x+.06,-3.13),(x+.79,-3.13)),((x+.79,-3.13),(x+.79,-4.57)),
                ((x+.79,-4.57),(x+.06,-4.57))):
        line(a,b,.15)
    paper([(x-.89,-4.01),(x-.18,-4.01),(x-.18,-4.31),(x+.36,-3.85),
           (x-.18,-3.39),(x-.18,-3.69),(x-.89,-3.69)])
    return art


def _clip(points, axis, boundary, sense):
    """按单条切缝裁版。插值使用同一世界尺寸，吻合相邻板的图案。"""
    out=[]
    for a,b in zip(points, points[1:]+points[:1]):
        da,db = sense*(a[axis]-boundary),sense*(b[axis]-boundary)
        if da>=0:
            out.append(a)
        if (da<0<db) or (db<0<da):
            t=da/(da-db)
            out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    return out


def _sign_tile(name, board, bounds, art, materials):
    x0,y0,x1,y1=bounds
    x=(x0+x1)/2
    # 上边为实体铰轴；前脸位于局部 Z=0。
    rect=_rectangle(x0,y0,x1,y1)
    verts=[(px-x,py-y1,pz) for pz in (-0.077,0) for px,py in rect]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    slots=[0,1,0,0,0,0]
    for polygon,slot,height in art:
        cut=polygon
        for axis,limit,direction in ((0,x0,1),(0,x1,-1),(1,y0,1),(1,y1,-1)):
            cut=_clip(cut,axis,limit,direction)
            if len(cut)<3:
                break
        if len(cut)<3:
            continue
        signed=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(cut,cut[1:]+cut[:1]))
        if abs(signed)<1e-9:
            continue
        offset=len(verts)
        verts.extend((px-x,py-y1,height) for px,py in (cut if signed>0 else reversed(cut)))
        faces.append(tuple(range(offset,len(verts))))
        slots.append(slot)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',slots)
    mesh.update()
    tile=geo.obj(name,mesh,(x,y1,0),parent=board)
    tile['hinge_axis_local']=(1.0,0.0,0.0)
    return tile


def _sign(S, floor, steel):
    w,h=9.8,11.06
    board=geo.empty('a2_sign19_carrier',(-11.3,81.15,floor+11.9),
                    (math.radians(62),0,math.radians(8)),parent=S.root,scale=0.90)
    board['chamber_number']=19
    paper=M.emit('a2_sign19_opal',(0.84,0.89,0.87),1.12)
    ink=M.pbr('a2_sign19_black_ink',(0.008,0.012,0.014),rough=0.85,spec=0.13)
    geo.box('a2_sign19_rear_pan',(w+0.14,h+0.14,0.20),(0,0,-1.80),mat=steel,parent=board)
    for side in (-1,1):
        geo.box('a2_sign19_jamb_'+str(side),(0.13,h+0.10,1.76),(side*(w/2+.05),0,-.85),
                mat=steel,parent=board)
        geo.box('a2_sign19_end_'+str(side),(w+0.10,0.13,1.76),(0,side*(h/2+.05),-.85),
                mat=steel,parent=board)
        anchor=board.location + board.rotation_euler.to_matrix() @ (Vector((side*2.70,-1.50,-1.83))*board.scale.x)
        post_top=(anchor.x,85.55,anchor.z-0.64)
        _strut('a2_sign19_standard_'+str(side), (anchor.x,85.55,floor-5.4),post_top,.39,.52,steel,S.root)
        _strut('a2_sign19_bracket_'+str(side),post_top,anchor,.34,.37,steel,S.root)
    art=_sign_art()
    result=[]
    for row in range(7):
        y1=h/2-row*h/7
        for col in range(5):
            x0=-w/2+col*w/5
            bounds=(x0+.012,y1-h/7+.012,x0+w/5-.012,y1-.012)
            name=f'a2_sign19_r{row}_c{col}'
            tile=_sign_tile(name,board,bounds,art,(steel,paper,ink))
            # 上轴在槽轨中滑到本排下边，印刷面转向盒内。两种相反俯仰视角都只能看到金属后盖。
            angle=math.radians(164+1.35*row+0.9*col)
            stowed=(tile.location.x,bounds[1]+0.10,-0.32)
            result.append(_record(tile,'sign_tile',row,col,[xform(tile,loc=stowed,rot=(angle,0,0))],[xform(tile)]))
    return result


def build_s14_path(S, FLOOR):
    """以就位姿态建场，返回按记录可拆装的落地板、桥长控制和标牌小板。"""
    steel=M.pbr('a2_path_cast_steel',(0.068,0.086,0.095),rough=0.53,metal=0.52)
    piston=M.pbr('a2_path_piston',(0.29,0.34,0.36),rough=0.36,metal=0.78)
    edge=M.emit('a2_lightbridge_lip',(0.012,0.26,1.0),1.85)
    return _landing(S,FLOOR,steel,piston)+[_bridge(S,FLOOR,steel,edge)]+_sign(S,FLOOR,steel)
