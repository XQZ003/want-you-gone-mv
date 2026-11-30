"""光圈科技设施检修井。以传入的光柱轴为中心，使用 S23 局部坐标，单位为米。"""
import math
import random

import bpy
from mathutils import Vector

from .. import geo, mat as M


def polar(angle, radius, height, tangent=0):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return Vector((radius*c - tangent*s, radius*s + tangent*c, height))


class Bay:
    """每组建筑构件合为一个静态网格，顶点坐标相对井轴。"""

    def __init__(self):
        self.points = []
        self.faces = []
        self.slots = []

    def solid(self, bottom, top, mat):
        start = len(self.points)
        n = len(bottom)
        self.points.extend(bottom)
        self.points.extend(top)
        self.faces.append(tuple(start+i for i in reversed(range(n))))
        self.faces.append(tuple(start+n+i for i in range(n)))
        for i in range(n):
            j = (i+1) % n
            self.faces.append((start+i, start+j, start+n+j, start+n+i))
        self.slots.extend([mat] * (n+2))

    def box(self, a, r, t, z, depth, width, h, mat):
        def level(zz):
            return [polar(a, r+dr, zz, t+dt) for dr, dt in
                    ((-depth/2, -width/2), (depth/2, -width/2),
                     (depth/2, width/2), (-depth/2, width/2))]
        self.solid(level(z-h/2), level(z+h/2), mat)

    def tube(self, p, q, radius, mat, sides=8):
        along = (q-p).normalized()
        u = along.cross(Vector((0, 0, 1)) if abs(along.z)<0.9 else Vector((0, 1, 0))).normalized()
        v = along.cross(u)
        rim = [radius*(u*math.cos(i*math.tau/sides)+v*math.sin(i*math.tau/sides)) for i in range(sides)]
        self.solid([p+w for w in rim], [q+w for w in rim], mat)

    def sector(self, a, b, ri, ro, z, h, mat, damage=0, seed=0):
        """分段构建有厚度的环形截面。内缘可有缺口，各段的弦均避开井心。"""
        n = max(1, math.ceil((b-a)/7))
        rng = random.Random(seed)
        inner = [ri+rng.uniform(0, damage) for _ in range(n+1)]
        for i in range(n):
            l, u = a+(b-a)*i/n, a+(b-a)*(i+1)/n
            quad = [(l,inner[i]), (l,ro), (u,ro), (u,inner[i+1])]
            self.solid([polar(k,r,z-h/2) for k,r in quad], [polar(k,r,z+h/2) for k,r in quad], mat)

    def rail(self, a, b, r, z):
        n = math.ceil((b-a)/13)
        for i in range(n+1):
            angle = a+(b-a)*i/n
            self.tube(polar(angle,r,z), polar(angle,r,z+1.12), .055, 1)
            if i<n:
                end = a+(b-a)*(i+1)/n
                for h in (.46,1.08):
                    self.tube(polar(angle,r,z+h), polar(end,r,z+h), .048, 2)

    def finish(self, name, root, palette):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        mesh.polygons.foreach_set('material_index', self.slots)
        mesh.update()
        return geo.obj(name, mesh, parent=root, mat=palette)


def broken_floors(g):
    # 破损楼板的底面保留承重梁、剥落断面和露出的钢筋。
    for i,(z,a,b,ri) in enumerate(((20,24,157,6.1),(33,92,236,5.8),(51,127,278,6.5),
                                   (26,224,320,10.5),(44,289,383,8.8),(57,12,73,10.1))):
        g.sector(a,b,ri,18.3,z,1.15,3,1.55,i)
        for j in range(9):
            k=a+(b-a)*(j+.5)/9
            g.box(k,(ri+19)/2,0,z-1.18,19-ri,.27,1.1,1)
            h=.36*(j%3)
            g.tube(polar(k,ri+1,z-.15),polar(k+1,ri-.7,z-.72-h),.068,7)
        g.sector(a+3,b-4,14.4,15,z-1.9,.6,1)
        for j in range(6):
            g.box(a+(b-a)*(j+.55)/6,10.7,0,z-.65,2.9,1.95,.14,4 if j%4 else 2)
    # 折臂用枢轴和活塞杆连接面板，邻近楼板边缘垂下成组软管。
    for a,z,hand in ((95,26,1),(147,43,-1),(234,53,1)):
        pts=[polar(a,r,z+h,t*hand) for r,h,t in ((13,0,0),(10.5,-2,.7),(8.6,-.1,1),(7,-1.5,1.9))]
        for i in range(3):
            g.tube(pts[i],pts[i+1],(.44,.33,.20)[i],2,12)
            g.tube(pts[i].lerp(pts[i+1],.68),pts[i+1],(.46,.36,.23)[i],1,12)
            g.tube(pts[i]+polar(a,0,0,-.58),pts[i]+polar(a,0,0,.58),.53-i*.09,1,12)
        g.box(a,6.8,1.95*hand,z-1.53,.39,2.95,2.25,1)
        g.box(a,6.56,1.95*hand,z-1.53,.14,2.73,2.05,4)
    for i,(a,z) in enumerate(((55,25),(115,37),(156,34),(183,51),(266,48),(304,46))):
        for j in range(2+i%3):
            p=[polar(a,r+j*.14,z+h,t+j*.2) for r,h,t in
               ((11,0,-2),(10.1,-3.8,-1.3),(9.5,-6.8,0),(9.1,-7.4,1.1),(8.6,-6.5,2.1),(8.3,-3.6,2.4))]
            for x,y in zip(p,p[1:]):
                g.tube(x,y,.07+.018*(j%2),1)
    for a,z in ((119,28),(207,48)):
        g.tube(polar(a,8.7,z),polar(a,7.95,z-.6),.23,7)
        for j in range(5):
            start=polar(a,7.95,z-.61,.045*j)
            g.tube(start,start+polar(a,-.2*j,-.31-.12*j,.17*(j-2)),.018,6,5)


def chamber(g, a, z, width, open_side):
    # 测试舱通过背面的滑座悬挂在双导轨上。
    r=12.2
    g.box(a,15.05,0,z,2.7,width*.83,2.1,1)
    for h in (-2.6,2.6):
        g.box(a,r,0,z+h,3.8,width,.38,2)
        g.box(a,r-.32,0,z+h-.22,2.92,width-.4,.095,4)
    g.box(a,r+1.71,0,z,.22,width,5.2,3)
    for s in (-1,1):
        g.box(a,r,s*(width/2-.13),z,3.7,.25,5.25,1)
    for j in range(5):
        t=width*((j+.5)/5-.5)
        g.box(a,r-1.72,t,z-1.77,.23,width/5-.065,1.34,4)
        if j!=open_side:
            g.box(a,r-1.72,t,z+1.66,.23,width/5-.065,1.52,4)
            g.box(a,r+.83,t,z+.30,.12,width/5-.12,.77,5 if j%3 else 2)
    g.box(a,r-1.89,-width*.26,z-1.73,.1,.78,.18,8)


def service_levels(g):
    for a,zbot,ztop in ((153,52,145),(201,68,151),(284,78,137)):
        for t in (-2.75,2.75):
            g.box(a,16.6,t,(zbot+ztop)/2,.46,.56,ztop-zbot,2)
            g.box(a,16.25,t,(zbot+ztop)/2,.18,.72,ztop-zbot,1)
        for z in range(zbot+3,ztop,9):
            g.box(a,16.8,0,z,.55,6.5,.39,1)
    for args in ((153,72,8,3),(153,95,7.2,1),(153,119,8.6,4),(201,88,8.9,1),
                 (201,128,7.4,2),(284,108,6.5,0)):
        chamber(g,*args)
    for z,a,b,r in ((65,41,191,6.3),(82,159,302,7),(105,95,228,5.9),(129,189,344,6.6),(145,18,137,9)):
        g.sector(a,b,r,r+2.2,z,.25,2)
        g.sector(a,b,r+.05,r+.24,z-.38,.62,1)
        g.rail(a,b,r+.13,z+.14)
        for j in range(7):
            k=a+(b-a)*(j+.35)/7
            g.tube(polar(k,16,z-3),polar(k,r+.7,z-.48),.17,1)
            g.box(k,r+1.1,0,z+.135,1.9,.22,.035,7)
        g.box(a+12,r+.03,0,z-.32,.23,.6,.21,6)
    for a,r,rad,lo,hi in ((223,13.3,1.45,41,159),(230,15.7,.75,53,153),
                          (52,15.3,1.95,47,151),(45,13,.6,60,147)):
        g.tube(polar(a,r,lo),polar(a,r,hi),rad,2,20)
        for z in range(lo+3,hi,8):
            g.tube(polar(a,r,z),polar(a,r,z+.33),rad+.18,1,20)
    # 气动输送管在各段外壳之间留下检修窗口，露出导杆和输送罐。
    for a,r,low,count in ((185,7.85,61,9),(326,11.4,61,7)):
        for i in range(count):
            z=low+i*9
            g.tube(polar(a,r,z),polar(a,r,z+5.8),.88,4,20)
            for at in (z,z+5.8,z+8.7):
                g.tube(polar(a,r,at),polar(a,r,at+.3),1.02,2,20)
            for k in range(4):
                offset=polar(a+90*k,.80,0)
                g.tube(polar(a,r,z+5.8)+offset,polar(a,r,z+8.9)+offset,.095,1)
            if i%3!=1:
                g.tube(polar(a,r,z+6.4),polar(a,r,z+7.75),.54,8,16)


def shell(g,z_top):
    # 外圈井壁错开开间与高度，为中景的舱室、管道和走道提供背景。
    layout=((16,30),(59,22),(96,29),(138,23),(174,30),(211,27),(251,19),(286,29),(326,28),(351,14))
    for i,(a,width) in enumerate(layout):
        radius=21+(i%3)*1.1
        for lo,hi in ((14.2,58),(59,109),(110,153),(154,z_top+1)):
            g.sector(a-width/2,a+width/2,radius,radius+.5,(lo+hi)/2,hi-lo,0)
            for k in (-1,1):
                t=k*(width/2-2)
                g.box(a+t,radius-.5,0,(lo+hi)/2,.75,.44,hi-lo,1)
            g.sector(a-width/2,a+width/2,radius-.8,radius,hi-1,.6,2)
        for z in range(23+i%3,146,17):
            g.tube(polar(a-width*.4,radius-.8,z),polar(a+width*.4,radius-.8,z+10),.22,1)
            if (z+i)%3:
                g.box(a,radius-1,0,z+2,.18,1.2,.18,6)


def crowning_rings(g,z_top):
    for i,(z,ri) in enumerate(((150,8.8),(160.6,7.7),(171.8,6.7),(z_top-8.5,5.75))):
        g.sector(0,360,ri,ri+.74,z,.65,2)
        g.sector(0,360,ri+.12,ri+.80,z-1.02,.22,1)
        for j in range(8):
            a=12+i*7+j*45
            g.tube(polar(a,ri+.54,z-1),polar(a+5,ri+.54,z-.02),.12,2)
            g.tube(polar(a,ri+.5,z+.1),polar(a,18,z+2.9),.29,1)
            g.box(a,ri+.1,0,z-.36,.33,.84,.11,5 if (i+j)%4 else 6)
    g.sector(0,360,4.87,19.6,z_top+.18,.58,2)
    g.sector(0,360,4.78,5.18,z_top-.38,.57,1)
    for i in range(12):
        a=i*30+5
        g.sector(a,a+28.7,5.26,11.4,z_top-.22,.18,4 if i%3 else 2)
        g.box(a,7.8,0,z_top-.38,4.4,.20,.25,1)


def build_shaft(S, axis_xy, z_floor, z_top):
    root=geo.empty('A3_shaft_ROOT',(axis_xy[0],axis_xy[1],0))
    palette=[M.pbr('A3_shaft_back',(0.075,.090,.105),rough=.81),
             M.pbr('A3_shaft_girder',(.095,.114,.125),rough=.54,metal=.53),
             M.pbr('A3_shaft_galvanised',(.29,.33,.35),rough=.41,metal=.59),
             M.pbr('A3_shaft_concrete',(.28,.29,.275),rough=.88),
             M.pbr('A3_shaft_enamel',(.55,.59,.585),rough=.36,metal=.16),
             M.emit('A3_shaft_cold_indicator',(.49,.79,.85),1.7),
             M.emit('A3_shaft_inspection_amber',(1,.48,.14),2.3),
             M.pbr('A3_shaft_iron',(.22,.14,.09),rough=.69,metal=.46),
             M.pbr('A3_shaft_carrier',(.08,.24,.27),rough=.36,metal=.36)]
    geometry=[]
    for name,fn,args in (('Outer_structure',shell,(z_top,)),('Fractured_decks',broken_floors,()),
                         ('Service_chambers',service_levels,()),('Throat_and_aperture',crowning_rings,(z_top,))):
        group=Bay()
        fn(group,*args)
        geometry.append(group.finish('A3_shaft_'+name,root,palette))
    lights=[]
    for name,a,r,z,power,color in (
        ('deck_skylight',84,6.5,23,10500,(.76,.87,1)),
        ('spalled_level',174,7,46,11500,(.85,.91,1)),
        ('rail_bank',146,6.1,72,15500,(.76,.89,1)),
        ('carrier_bay',204,6.3,103,17000,(.88,.94,1)),
        ('rail_head',224,6.3,134,16000,(.70,.85,1)),
        ('compression_ring',260,6.2,158,13500,(.73,.87,1)),
        ('upper_hatch',272,5.9,z_top-16,8800,(.8,.91,1))):
        data=bpy.data.lights.new('A3_shaft_'+name,'POINT')
        data.energy=power
        data.color=color
        data.shadow_soft_size=1.6
        data.use_shadow=False
        data.use_custom_distance=True
        data.cutoff_distance=32
        lights.append(geo.obj(data.name,data,polar(a,r,z),parent=root))
    for ob in (root,*geometry,*lights):
        ob['_vis_range']=(181.6,193.4)
        ob['a3_domain']='shaft'
    return dict(root=root,geometry=geometry,lights=lights,movable=[],
                levels={'lower':(14,60),'service':(60,150),'throat':(150,z_top+.47)},
                section_view_direction=(-1,0,0))
