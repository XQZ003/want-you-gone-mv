"""S22 废墟侧廊。所有构件以地板为本地零高，植物实例沿实体断缝生长。"""
from wyg_paths import ASSETS
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

from .. import geo, mat as M, props
from .kit_ruins import _Mesh


UP = Vector((0, 0, 1))
TAU = math.tau
ASSETS = ASSETS / 'cc0' / 'polyhaven'


def _palette():
    def paint(name, color, roughness, metallic=0, grain=0):
        return M.pbr('a1r2_detail_' + name, color, rough=roughness, metal=metallic,
                     noise_color=grain, noise_scale=3.7, spec=.36)
    return {
        'cast': paint('fractured_cement', (.27,.31,.32), .89, grain=.8),
        'spall': paint('exposed_stone', (.17,.20,.205), .94, grain=.85),
        'steel': paint('weathered_iron', (.11,.15,.16), .64, .62, .84),
        'iron': paint('oiled_cast_iron', (.072,.104,.113), .49, .68, .58),
        'zinc': paint('abraded_flanges', (.24,.29,.295), .46, .74, .64),
        'oxide': paint('deep_iron_oxide', (.115,.070,.051), .82, .28, .79),
        'rubber': paint('cable_jacket', (.029,.039,.044), .56, .10),
        'sleeve': paint('woven_sleeve', (.088,.114,.116), .69, .24, .82),
        'ceramic': paint('smoked_porcelain', (.49,.52,.50), .60, .08, .78),
        'edge': paint('ceramic_substrate', (.25,.28,.27), .83, grain=.59),
        'wheel': paint('aged_verdigris', (.068,.20,.176), .54, .47, .76),
        'soil': paint('wet_root_bed', (.058,.058,.041), .86, grain=.84),
        'moss': paint('shade_moss', (.077,.125,.058), .97, grain=.85),
        'moss_tip': paint('moss_tips', (.145,.205,.078), .95, grain=.72),
        'stem': paint('woody_vine', (.10,.115,.061), .78),
        'leaf': paint('ivy_shadow', (.070,.17,.078), .67),
        'leaf_tip': paint('ivy_tips', (.14,.245,.095), .68),
    }


def _curves(name, lines, radius, material, root, resolution=4):
    """一组有独立半径的三维贝塞尔曲线，可在宿主逐根编辑。"""
    data = bpy.data.curves.new('a1r2_' + name, 'CURVE')
    data.dimensions = '3D'
    data.resolution_u = resolution
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.use_fill_caps = True
    data.materials.append(material)
    for points, radii in lines:
        spline = data.splines.new('BEZIER')
        spline.bezier_points.add(len(points) - 1)
        for knot, co, r in zip(spline.bezier_points, points, radii):
            knot.co = co
            knot.handle_left_type = knot.handle_right_type = 'AUTO'
            knot.radius = r
    return geo.obj('a1r2_' + name, data, parent=root)


def _joint(b, center, width, radius):
    """中贯销、双侧盖与六边销头，销轴沿 Y。"""
    c = Vector(center)
    y = Vector((0, 1, 0))
    b.pipe((c-y*width/2, c+y*width/2), radius, 'iron', 28)
    for s in (-1, 1):
        cap = c + s*y*width/2
        b.pipe((cap, cap+s*y*.12), radius*.86, 'zinc', 28)
        b.pipe((cap+s*y*.12, cap+s*y*.21), radius*.44, 'steel', 6)


def _lift_arm(b, base, middle, wrist, root, palette, label, angles, broken, footing):
    base, middle, wrist = map(Vector, (base, middle, wrist))
    s = 1 if base.x > 0 else -1
    y = Vector((0,1,0))
    seat = base + Vector((s*1.2,0,.46))
    b.box(seat, (1.2,3.95,2.8), 'iron')
    b.beam(seat+Vector((s*.6,0,-1)), seat+Vector((s*4.0,0,-4.55)), .55,.72,'steel',True)
    for j in (-1,1):
        b.beam(seat+y*j*1.36, seat+Vector((s*3.8,j*1.36,0)), .38,.66,'steel',True)
        foot=Vector(footing)+y*j*1.36
        shoulder=seat+y*j*1.36
        b.box(foot+UP*.18,(1.35,1.48,.36),'zinc')
        b.beam(foot+UP*.35,shoulder,.49,.72,'steel',True)
        b.beam(foot+UP*.50,shoulder-y*j*2.72-UP*.60,.25,.32,'steel',True)
        for dz in (-.86,.86):
            pin = seat+Vector((-s*.63,j*1.48,dz))
            b.pipe((pin, pin+Vector((-s*.16,0,0))), .19,'zinc',6)
    for a,c,w,spread in ((base,middle,.63,1.02),(middle,wrist,.44,.67)):
        span = c-a
        perp = Vector((-span.z,0,span.x)).normalized()
        for side in (-1,1):
            shift = y*side*spread
            # 折板式双颊杆。中段穿孔把关节和黑色活塞从背光里分开。
            for edge in (-1,1):
                p = a + shift
                q = c + shift
                b.beam(p+perp*edge*.45, p.lerp(q,.45)+perp*edge*w*1.65,
                       w*.65,w*.46,'steel')
                b.beam(p.lerp(q,.45)+perp*edge*w*1.65, q+perp*edge*.39,
                       w*.65,w*.46,'zinc' if edge>0 else 'steel')
            b.beam(a+shift, c+shift, w*.39,w*.42,'iron')
        b.pipe((a+perp*.51, a.lerp(c,.55)+perp*.82), w*.62, 'iron', 20)
        b.pipe((a.lerp(c,.54)+perp*.82, c+perp*.30), w*.33, 'zinc',20)
    _joint(b,base,2.75,.93)
    _joint(b,middle,2.44,.86)
    _joint(b,wrist,1.62,.53)
    # 掉角的两块瓷皮仍装在悬臂末端。以背盘位置解算板心，避免穿帮悬浮。
    rot = Euler(tuple(math.radians(v) for v in angles)).to_matrix()
    panel = wrist - rot @ Vector((0,.70,0))
    def p(u,v,w):
        return panel + rot @ Vector((u,v,w))
    w,h = (2.68,2.10) if broken else (2.08,2.82)
    edge = [(-w,-h*.49),(-w*.62,-h),(.15*w,-h),(.28*w,-h*.72),
            (.41*w,-h*.80),(w,-h*.28),(w,h*.77),(w*.77,h),(-w,h)]
    b.solid([p(x,.12,z) for x,z in edge], rot @ Vector((0,.18,0)),'iron')
    for u in (-.79*w,.70*w):
        b.beam(p(u,.39,-.62*h),p(u,.39,.90*h),.17,.24,'steel',True)
        b.beam(p(u,.42,-.54*h),p(-u*.60,.42,.63*h),.14,.17,'steel')
    b.pipe((p(0,.30,0),p(0,.74,0)),.66,'iron',24)
    diagonal = [(-w*.77,h),(-w*.34,h*.34),(-w*.46,h*.14),(-w*.19,-h*.05),
                (-w*.30,-h*.39),(-w*.62,-h)]
    large = diagonal + [(.15*w,-h),(.28*w,-h*.72),(.41*w,-h*.80),
                        (w,-h*.28),(w,h*.77),(.77*w,h)]
    small = [(-w+.05,-.47*h),(-w+.05,h)] + [(x-.047,z+.025) for x,z in diagonal]
    for face,offset in ((large,-.09),(small,-.14 if broken else -.06)):
        b.solid([p(x,offset,z) for x,z in face],rot @ Vector((0,.20,0)),'edge','ceramic')
    for i in range(4 if broken else 2):
        a = p(w*(.35+i*.13),.17,-h*(.80-.11*i))
        b.pipe((a,a+rot@Vector((.09,-.12,-.34)),a+rot@Vector((.23,-.15,-.50))),.040,'oxide',8)
    lines = []
    for k in range(3):
        shift = y*(k-1)*.21
        path = [base+shift+UP*.41,base.lerp(middle,.48)+shift-UP*(1.3+.22*k),
                middle+shift-UP*.7,middle.lerp(wrist,.59)+shift-UP*(.83+.16*k),
                wrist+shift-UP*.1]
        lines.append((path,[1,1,.97,.95,.9]))
    _curves(label+'_hydraulic_hoses',lines,.115,palette['rubber'],root)


def _flange(b, center, axis, radius, bolts=10):
    n = Vector(axis).normalized()
    u = n.cross(UP).normalized()
    v = n.cross(u)
    c = Vector(center)
    for offset,thickness,rad,material in ((-.27,.23,1.40,'zinc'),(-.04,.08,1.28,'rubber'),(.04,.23,1.40,'steel')):
        b.pipe((c+n*offset,c+n*(offset+thickness)),radius*rad,material,32)
    for i in range(bolts):
        t = (i+.5)*TAU/bolts
        q = c+(u*math.cos(t)+v*math.sin(t))*radius*1.20
        b.pipe((q-n*.37,q+n*.38),radius*.105,'iron',12)
        for side in (-1,1):
            b.pipe((q+n*side*.268,q+n*side*.39),radius*.15,'zinc',6)


def _valve(b, center, outward, radius):
    c = Vector(center)
    n = Vector(outward).normalized()
    side = UP.cross(n).normalized()
    lift = n.cross(side)
    # 铸铁鼓形阀体及有缺口的桥形阀盖。轮面朝通道，主摄影机能读出五根辐条。
    b.pipe((c-Vector((0,1.16,0)), c-Vector((0,.68,0))), radius*1.14,'iron',28)
    b.pipe((c-Vector((0,.68,0)),c+Vector((0,.68,0))),radius*1.41,'iron',32)
    b.pipe((c+Vector((0,.68,0)),c+Vector((0,1.16,0))),radius*1.14,'iron',28)
    for i in (-1,1):
        a = c+n*.50+side*i*.58
        q = c+n*2.29+side*i*.29
        b.beam(a,q,.23,.29,'zinc')
    b.pipe((c+n*.74,c+n*1.11),radius*.87,'steel',24)
    b.pipe((c+n*.85,c+n*2.99),.20,'iron',20)
    b.pipe((c+n*2.12,c+n*2.49),.47,'zinc',24)
    hub = c+n*3.06
    b.pipe((hub-n*.30,hub+n*.15), .34,'zinc',24)
    r = radius*2.05
    ring = [hub + (side*math.cos(TAU*i/48)+lift*math.sin(TAU*i/48))*r for i in range(49)]
    b.pipe(ring, .126*radius+.045,'wheel',12)
    for i in range(5):
        t = TAU*i/5+.22
        def rim(rad,angle,depth):
            return hub+n*depth+side*(rad*math.cos(angle))+lift*(rad*math.sin(angle))
        b.pipe((rim(.22,t,-.12),rim(r*.58,t+.12,-.18),rim(r,t+.27,0)), .103*radius,'wheel',12)
    b.pipe((hub+n*.15,hub+n*.27), .195,'iron',6)


def _pipe_rack(b, s, x, y, z, span, radius, platform_z):
    def at(dx,dy,dz):
        return Vector((s*(x+dx),y+dy,z+dz))
    path = [at(0,-span*.56,0),at(0,span*.19,0),at(0,span*.31,0),at(.37,span*.37,-.32),
            at(.96,span*.41,-1.07),at(1.40,span*.46,-1.56),at(1.58,span*.58,-1.63)]
    b.pipe(path,radius,'iron',32)
    for t in (-.47,-.21,.11):
        _flange(b,at(0,span*t,0),(0,1,0),radius)
    _valve(b,at(0,-.66,0),(-s*.74,-.69,.20),radius)
    for t in (-.41,.15,.53):
        station = at(1.48 if t>.5 else 0,t*span,-1.63 if t>.5 else 0)
        foot = station-UP*(radius+.26)
        for offset in (-.35,.35):
            j = Vector((0,offset,0))
            b.beam(foot+j+Vector((-s*.96,0,0)),foot+j+Vector((s*3.55,0,0)),.18,.24,'steel',True)
        b.beam(foot,foot+Vector((s*3.48,0,-2.82)),.25,.32,'steel',True)
        upright=foot+Vector((s*3.48,0,0))
        shoe=Vector((upright.x,upright.y,platform_z))
        b.box(shoe+UP*.135,(1.17,1.32,.27),'iron')
        b.beam(shoe+UP*.27,upright,.31,.46,'steel',True)
        b.pipe([station+Vector((s*math.cos(math.pi*i/14)*radius,0,
                                 -math.sin(math.pi*i/14)*radius)) for i in range(15)],.115,'zinc',8)
    # 压差取样支路绕过阀体，随后接回主管。
    b.pipe((at(0,-3.8,radius*.9),at(0,-3.8,radius+1.16),
            at(0,-3.48,radius+1.48),at(0,2.25,radius+1.48),
            at(0,2.61,radius+1.10),at(0,2.61,radius*.91)), .17,'zinc',14)


def _cable_span(b, s, root, palette, label, start, end, sag, count, rng):
    a, c = Vector(start), Vector(end)
    sag_dir = Vector((-s*.33,0,-1))
    lines = {'rubber':[], 'sleeve':[]}
    for point in (a,c):
        b.box(point+Vector((s*.56,0,.25)),(2.32,1.42,.44),'steel')
        b.beam(point,point+Vector((s*3.42,.15,-1.34)),.22,.39,'zinc',True)
    for j in range(count):
        off = (j-(count-1)*.5)*.245
        size = rng.uniform(.78,1.25)
        points = []
        for t in (0,.16,.46,.77,1):
            bend = math.sin(math.pi*t)
            pt = a.lerp(c,t) + Vector((s*off,0,.075*off))
            pt += sag_dir*(bend*(sag+.23*j))
            pt.x += s*bend*(.25*math.sin(t*5.1+.36*j))
            points.append(pt)
        lines['sleeve' if j%4==1 else 'rubber'].append((points,[size]*5))
    for material, group in lines.items():
        _curves(label+'_'+material,group,.117,palette[material],root,6)


def _bed(b, s, x, y, z, length, width, phase, rng):
    """检修台沿纵缝断成两半；土及根从真正的间隙中露出。"""
    def crack(v):
        return .27*math.sin(v*.94+phase)+.17*math.sin(v*2.48+phase)
    def at(u,v,h=0):
        return Vector((s*(x+u),y+v,z+h))
    samples = [-length/2+length*j/18 for j in range(19)]
    for flank in (-1,1):
        rings = []
        for v in samples:
            gap = crack(v)+flank*(.10+.075*(.5+.5*math.sin(v*1.8)))
            outer = flank*(width*.5+rng.uniform(-.33,.12))
            rings.append([at(gap,v,-.57),at(gap,v,-.10),at(gap+.10*flank,v,0),
                          at(outer-.12*flank,v,0),at(outer,v,-.12),at(outer+.12*flank,v,-.65)])
        b.skin(rings,'cast','spall')
    b.skin([[at(crack(v)-.27,v,-.26),at(crack(v)+.27,v,-.26),
             at(crack(v)+.27,v,-.11),at(crack(v)-.27,v,-.11)] for v in samples],'soil')
    for v in (-length*.35,length*.22):
        a=at(-width*.44,v,-.68)
        c=at(width*.52,v,-.68)
        b.beam(a,c,.37,.46,'iron',True)
        b.beam(a,c-UP*2.64,.31,.34,'steel',True)
    # 断面露筋向下折，不与植被的生长方向和色值混淆。
    for i in range(5):
        v = (-.43+i*.18)*length+rng.uniform(-.34,.34)
        a=at(-width/2+.24,v,-.30)
        b.pipe((a,a+Vector((-s*.62,.08,-.03)),a+Vector((-s*.89,.17,-rng.uniform(.39,.83)))),
               .054,'oxide',8)
    return at,crack


def _moss(b, co, rw, rd, rng):
    c = Vector(co)
    n = 15
    angles = [TAU*(i+rng.uniform(-.24,.24))/n for i in range(n)]
    outer = [Vector((rw*math.cos(t)*rng.uniform(.68,1.11),rd*math.sin(t)*rng.uniform(.72,1.17),0)) for t in angles]
    ids = []
    for dist,high in ((1,0),(.77,.052),(.39,.089)):
        ring = []
        for q in outer:
            ring.append(len(b.verts))
            b.verts.append(tuple(c+q*dist+UP*(high+rng.uniform(.003,.025))))
        ids.append(ring)
    for outer_ring,inner_ring in zip(ids,ids[1:]):
        for j in range(n):
            k=(j+1)%n
            b.face((outer_ring[j],outer_ring[k],inner_ring[k],inner_ring[j]),
                   'moss_tip' if rng.random()<.16 else 'moss')
    b.face(ids[-1],'moss')


def _litter(b, at, crack, width, length, rng):
    for _ in range(round(length*2.6)):
        v=rng.uniform(-length*.42,length*.42)
        flank=rng.choice((-1,1))
        lo=crack(v)+flank*rng.uniform(.42,width*.36)
        a=at(lo,v,.015)
        r=rng.uniform(.055,.23)
        points=[a+Vector((r*math.cos(q)*rng.uniform(.77,1.2),
                          r*math.sin(q)*rng.uniform(.48,1.06),0)) for q in (0,1.07,2.36,3.5,4.91)]
        b.skin([points,[a+(p-a)*.73+UP*rng.uniform(r*.2,r*.7) for p in points]],
               'spall','edge' if rng.random()<.24 else 'spall')
    for _ in range(round(length*1.05)):
        v=rng.uniform(-length*.39,length*.39)
        u=crack(v)+rng.choice((-1,1))*rng.uniform(.42,width*.34)
        _moss(b,at(u,v,.008),rng.uniform(.15,.67),rng.uniform(.27,1.11),rng)


def _leaf(b, base, end, width, light):
    mid=base.lerp(end,.41)
    out=(end-base).cross(UP).normalized()*width
    ridge=mid+UP*width*.48
    a=len(b.verts)
    b.verts.extend(tuple(q) for q in (base,mid+out,ridge,mid-out,end))
    for j in ((0,1,2),(1,4,2),(4,3,2),(3,0,2)):
        b.face([a+i for i in j],'leaf_tip' if light else 'leaf')


def _vine_curtain(b, at, s, width, length, rng, root, mat, name):
    lines=[]
    center=length*rng.uniform(-.15,.23)
    for i in range(rng.randint(8,13)):
        v=center+rng.uniform(-2.07,2.07)
        drop=rng.uniform(2.1,6.8)
        offset=-width*.5
        anchor=at(offset+.67,v,.045)
        points=[anchor,at(offset-.25,v+.11,-.25)]
        drift=rng.uniform(-.63,.64)
        azimuth=rng.random()*TAU
        for j in range(1,9):
            t=j/8
            q=at(offset-.37-.17*math.sin(4.2*t+azimuth),
                 v+drift*t+.22*math.sin(4.3*t+azimuth),-.25-t*drop)
            for f in (.4,.84):
                p=points[-1].lerp(q,f)
                turn=azimuth+j*2.4+f*3.8
                size=rng.uniform(.27,.56)*(1-.42*t)
                tip=p+Vector((-s*(.24+.55*math.sin(turn))*size,
                              math.cos(turn)*size,-size*.43))
                _leaf(b,p,tip,size*.25,rng.random()<.25)
            points.append(q)
        lines.append((points,[1.15,1]+[1-.85*j/8 for j in range(1,9)]))
    return _curves(name,lines,.062,mat,root,4)


def _scan_material(asset, native_name):
    """保留扫描 UV，以原图控制叶卡和枝条的镂空；共享本地材质。"""
    role = native_name.removeprefix(asset+'_') if native_name!=asset else 'shrub'
    mat_name='a1r2_scan_'+asset+'_'+role
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]
    files={
        'shrub': ('diff_2k.jpg','alpha_2k.png'),
        'trunk': ('diff_2k.jpg',None),
        'branches': ('branch_diff_2k.png','embedded'),
        'leaves': ('leaves_diff_2k.png','leaves_alpha_2k.png'),
    }
    diffuse,alpha=files[role]
    mat=M.pbr(mat_name,(.20,.26,.17),rough=.84,spec=.25)
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    def image_tex(suffix):
        node=nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(ASSETS/asset/'textures'/f'{asset}_{suffix}'),
                                        check_existing=True)
        return node
    color=image_tex(diffuse)
    link(color.outputs['Color'],shader.inputs['Base Color'])
    if alpha:
        if alpha=='embedded':
            mask=color.outputs['Alpha']
        else:
            tex=image_tex(alpha)
            tex.image.colorspace_settings.name='Non-Color'
            mask=tex.outputs['Color']
        link(mask,shader.inputs['Alpha'])
        mat.surface_render_method='DITHERED'
    return mat


def _scans():
    picks={'shrub_03':('a_LOD0','c_LOD0'),'shrub_04':('b_LOD0','d_LOD0'),
           'tree_small_02':('LOD1',)}
    prototypes={}
    for asset,variants in picks.items():
        path=ASSETS/asset/f'{asset}_2k.blend'
        with bpy.data.libraries.load(str(path),link=True,relative=False) as (src,dst):
            dst.objects=[f'{asset}_{key}' for key in variants]
        for source in dst.objects:
            mesh=source.data
            co=np.empty(len(mesh.vertices)*3,dtype=np.float32)
            mesh.vertices.foreach_get('co',co)
            points=co.reshape((-1,3))
            zmin,zmax=points[:,2].min(),points[:,2].max()
            reach=float(np.linalg.norm(points[:,:2],axis=1).max())
            # 原型只链接到独立集合，场景登记表只收实际放置的集合实例。
            coll=bpy.data.collections.new('a1r2_proto_'+source.name)
            prototype=bpy.data.objects.new('a1r2_proto_mesh_'+source.name,mesh)
            coll.objects.link(prototype)
            for slot,native in zip(prototype.material_slots,mesh.materials):
                slot.link='OBJECT'
                slot.material=_scan_material(asset,native.name)
            prototypes[source.name]=(coll,float(zmin),float(zmax-zmin),reach)
    return prototypes


def _plant(source, name, at, height, heading, parent, max_radius):
    coll,zmin,original_h,reach=source
    scale=min(height/original_h,max_radius/reach)
    place=at-UP*(zmin*scale+.09)
    ob=props.instance('a1r2_scan_'+name,coll,place,(0,0,heading),scale=scale,parent=parent)
    ob['a1r2_detail_kind']='scan_plant'
    ob['a1r2_root_contact']=tuple(at)
    ob['a1r2_scan_height_m']=scale*original_h
    return ob


def build_ruin_detail(S, FLOOR, root):
    """在废墟根物体下搭建近景，返回全部物体、各扫描实例及其接触点。"""
    begin=len(S.objs)
    palette=_palette()
    hardware=_Mesh(palette)
    rng=random.Random(220741)
    arms=(
        ('east', (38.2,84,20.0),(33.67,84.13,21.97),(30.65,85.42,15.08),
         (-17,29,-36),True,(39.75,84,9.95)),
        ('west', (-39.15,103,16.45),(-34.22,102.61,13.08),(-32.44,102.06,15.28),
         (21,-31,54),False,(-37.40,103,.20)),
    )
    for label,a,c,d,angles,broken,foot in arms:
        _lift_arm(hardware,a,c,d,root,palette,label,angles,broken,foot)
    _pipe_rack(hardware,1,34.7,96.5,7.55,19.8,1.00,-.31)
    _pipe_rack(hardware,-1,34.8,78.2,13.60,18.1,.82,-6.30)
    _cable_span(hardware,1,root,palette,'east_dropped_loom',
                (36.2,61.5,22.1),(37.85,86.4,19.72),4.3,7,rng)
    _cable_span(hardware,-1,root,palette,'west_power_loom',
                (-36.6,90.9,20.2),(-38.66,108.2,17.3),2.9,5,rng)
    ob=hardware.place('r2_detailed_plant_hardware',root)
    ob['a1r2_detail_kind']='hardware'

    scans=_scans()
    shrubs=('shrub_03_a_LOD0','shrub_03_c_LOD0','shrub_04_b_LOD0','shrub_04_d_LOD0')
    beds=(
        # 侧别、台心、长宽、断缝相位、小树高度与纵向根点、灌木簇数量。
        (-1,35.7,102.3,.20,13.1,5.0,.31,7.30,1.67,5),
        ( 1,38.4,81.3,9.95,10.8,4.3,1.27,5.95,-1.18,3),
        ( 1,32.4,99.75,.32,11.65,4.3,2.35,0,0,5),
        (-1,36.4,68.0,7.81,7.85,3.5,4.20,0,0,3),
    )
    plants=[]
    for i,(s,x,y,z,length,width,phase,tree_h,tree_v,count) in enumerate(beds):
        b=_Mesh(palette)
        at,crack=_bed(b,s,x,y,z,length,width,phase,rng)
        _litter(b,at,crack,width,length,rng)
        _vine_curtain(b,at,s,width,length,rng,root,palette['stem'],f'ledge_{i}_trailing_vines')
        slab=b.place(f'r2_fissured_botanical_ledge_{i}',root)
        slab['a1r2_detail_kind']='fissured_ledge'
        if tree_h:
            name='tree_small_02_LOD1'
            plant=_plant(scans[name],f'{i}_sapling',at(crack(tree_v),tree_v,-.08),
                         tree_h,rng.random()*TAU,root,x-27.35)
            plant['a1r2_scan_source']=name
            plants.append(plant)
        for j in range(count):
            v=(j+.27+rng.uniform(-.15,.17))*length*.82/count-length*.40
            name=shrubs[(i+j*3)%len(shrubs)]
            foot=at(crack(v),v,-.08)
            plant=_plant(scans[name],f'{i}_undergrowth_{j}',foot,rng.uniform(.54,1.62),
                         rng.random()*TAU,root,min(2.0,x-27.35))
            plant['a1r2_scan_source']=name
            plants.append(plant)
    objects=list(S.objs[begin:])
    for ob in objects:
        if 'a1r2_detail_kind' not in ob:
            ob['a1r2_detail_kind']='vine_curve' if 'trailing_vines' in ob.name else 'cable_curve'
        ob['_vis_range']=(177.3,189.0)
    return {'geometry':objects,'plants':plants,'root_contacts':[tuple(o['a1r2_root_contact']) for o in plants]}
