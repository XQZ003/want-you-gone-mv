"""S22 旧光圈设施。几何用米，内部 Z 以测试室地板为零。"""
from wyg_paths import ASSETS
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Vector

from .. import geo, mat as M


UP = Vector((0, 0, 1))
VIS = (177.3, 189.0)
TAU = math.tau

# 灯具和建筑读取同一份上弦中线、宽高，灯点能落在真实的检修段上。
_SERVICE_STEEL = (
    ((-67,235,24),(-29,226,19),6.4,5.9,8,'distant',False),
    ((-29,231,19),(-10,256,14),6.2,5.0,7,'distant',False),
    ((79,283,55),(28,305,26),9,9.4,10,'distant',False),
    ((13,315,16),(-47,324,14),8,7.2,9,'distant',False),
    ((-80,452,112),(43,465,139),11,11.8,15,'horizon',False),
    ((45,467,141),(106,495,159),9,9.2,9,'distant',False),
    ((-88,427,-19),(48,463,-12),12,13,14,'horizon',False),
    ((-30,108,-44),(-13,131,-47),3.5,3.3,7,'steel',True),
    ((33,115,-76),(12,147,-86),3.4,5.1,9,'steel',True),
    ((-32,131,-118),(-9,151,-121),4.8,5.5,8,'distant',True),
    ((-8,157,-153),(23,164,-155),5.6,4.3,8,'distant',True),
)
SERVICE_RUNS = tuple(item[:4] for item in _SERVICE_STEEL)


def _scan(asset, scale, tint, streaks=False):
    """三向投射本机扫描材质，独立的低频水迹跨过贴图接缝。"""
    mat = M.pbr('a1_ruin_scan_' + asset, tint, rough=0.8)
    tree = mat.node_tree
    if tree.nodes.get('scan_diffuse'):
        return mat
    nodes, link = tree.nodes, tree.links.new
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    base = ASSETS / 'cc0' / 'polyhaven' / asset
    coord = nodes.new('ShaderNodeTexCoord').outputs['Object']
    meter = nodes.new('ShaderNodeVectorMath')
    meter.operation = 'SCALE'
    link(coord, meter.inputs[0])
    meter.inputs['Scale'].default_value = 1 / scale

    def sampled(channel, color_space):
        tex = nodes.new('ShaderNodeTexImage')
        tex.name = 'scan_' + ('diffuse' if channel == 'diff' else channel)
        tex.image = bpy.data.images.load(str(base / f'{asset}_{channel}_2k.jpg'), check_existing=True)
        tex.image.colorspace_settings.name = color_space
        tex.projection, tex.projection_blend = 'BOX', 0.22
        link(meter.outputs['Vector'], tex.inputs['Vector'])
        return tex.outputs['Color']

    color = sampled('diff', 'sRGB')
    def multiply(a, b):
        mix = nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        link(a, mix.inputs[1])
        if isinstance(b, tuple):
            mix.inputs[2].default_value = (*b, 1)
        else:
            link(b, mix.inputs[2])
        return mix.outputs[0]

    # 扫描的泥褐色和轧制铁锈容易在冷光下仍显木纹。保留扫描亮度与空间变化。
    mono = nodes.new('ShaderNodeRGBToBW')
    link(color, mono.inputs[0])
    desaturate = nodes.new('ShaderNodeMixRGB')
    desaturate.inputs[0].default_value = .92 if streaks else .85
    link(color, desaturate.inputs[1])
    link(mono.outputs[0], desaturate.inputs[2])
    color = multiply(desaturate.outputs[0], tint)
    if streaks:
        stretch = nodes.new('ShaderNodeVectorMath')
        stretch.operation = 'MULTIPLY'
        link(coord, stretch.inputs[0])
        stretch.inputs[1].default_value = (0.43, 0.40, 0.20)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1.0
        noise.inputs['Detail'].default_value = 3.2
        link(stretch.outputs[0], noise.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        dark, bright = ramp.color_ramp.elements
        dark.position, dark.color = 0.29, (0.45, 0.48, 0.49, 1)
        bright.position, bright.color = 0.70, (0.95, 0.97, 0.99, 1)
        link(noise.outputs['Fac'], ramp.inputs[0])
        color = multiply(color, ramp.outputs[0])
    link(color, shader.inputs['Base Color'])
    link(sampled('rough', 'Non-Color'), shader.inputs['Roughness'])
    return mat


def _palette():
    def paint(name, color, rough, metal=0):
        return M.pbr('a1_ruin_' + name, color, rough=rough, metal=metal)
    return {
        'cast': _scan('brushed_concrete', 6.4, (0.77, 0.83, 0.86), True),
        'sheet': _scan('corrugated_iron', 4, (0.66, 0.74, 0.81)),
        'spall': M.pbr('a1_ruin_exposed_aggregate',(.15,.165,.172),rough=.95,noise_color=.6,bump=.22,bump_scale=3.1),
        'stone': paint('wet_stone',(.065,.081,.088),.78),
        'lime': paint('old_mortar',(.30,.31,.30),.88),
        'enamel': paint('ivory_enamel', (0.64, 0.68, 0.69), 0.57, 0.13),
        'steel': paint('blue_iron', (0.115, 0.16, 0.155), 0.55, 0.54),
        'char': paint('graphite', (0.046, 0.060, 0.063), 0.66, 0.32),
        'rust': paint('oxide', (0.14, 0.090, 0.071), 0.76, 0.32),
        'rail': paint('worn_safety_paint', (0.30, 0.32, 0.30), 0.64, 0.37),
        'glass': paint('dormant_observation_glass', (0.033, 0.087, 0.076), 0.28, 0.34),
        'shard': M.pbr('a1_ruin_broken_glass',(.23,.42,.46),rough=.16,metal=.28,alpha=.53),
        'glass_edge': M.pbr('a1_ruin_laminated_edge',(.37,.55,.60),rough=.22,metal=.17,
                            emit=(.22,.38,.44),emit_str=.18),
        'station_glass': M.pbr('a1_ruin_live_glass',(.22,.31,.32),rough=.27,metal=.13,
                              emit=(.58,.75,.78),emit_str=.68),
        'distant': M.pbr('a1_ruin_far_steel',(.095,.13,.15),rough=.75,metal=.22,
                         emit=(.11,.17,.21),emit_str=.18),
        'horizon': M.pbr('a1_ruin_far_cast',(.17,.21,.23),rough=.87,
                         emit=(.18,.25,.28),emit_str=.22),
        'moss': paint('moss', (0.096, 0.139, 0.038), 0.96),
        'leaf': paint('leaves', (0.116, 0.22, 0.052), 0.72),
        'leaf_lit': paint('new_growth', (0.24, 0.32, 0.085), 0.68),
        'lamp': M.emit('a1_ruin_service_glass', (1, 0.57, 0.25), 1.6),
    }


class _Mesh:
    """同一构件的型钢、板材与小件共用一份网格。"""
    def __init__(self, palette):
        self.palette = palette
        self.keys = list(palette)
        self.ids = {name: i for i, name in enumerate(self.keys)}
        self.verts, self.faces, self.mats = [], [], []

    def face(self, ix, material):
        self.faces.append(tuple(ix))
        self.mats.append(self.ids[material])

    def skin(self, rings, material, ends=None, sides=None):
        n = len(rings[0])
        # 环的绕向跟随挤出的切向，任意朝向板材和断拱的法线都指向外侧。
        origin = Vector(rings[0][0])
        normal = Vector((0,0,0))
        for j in range(1,n-1):
            normal += (Vector(rings[0][j])-origin).cross(Vector(rings[0][j+1])-origin)
        if normal.dot(Vector(rings[1][0])-origin) < 0:
            rings = [list(reversed(ring)) for ring in rings]
            if sides:
                sides = [sides[(n-2-j) % n] for j in range(n)]
        start = len(self.verts)
        for ring in rings:
            self.verts.extend(tuple(v) for v in ring)
        self.face(range(start + n - 1, start - 1, -1), ends or material)
        for k in range(len(rings) - 1):
            a = start + n*k
            for i in range(n):
                j = (i + 1) % n
                self.face((a+i, a+j, a+n+j, a+n+i), sides[i] if sides else material)
        self.face(range(start+n*(len(rings)-1), start+n*len(rings)), ends or material)

    def solid(self, perimeter, offset, material, ends=None):
        pts = [Vector(v) for v in perimeter]
        step = Vector(offset)
        self.skin([pts, [v + step for v in pts]], material, ends)

    def box(self, center, size, material):
        x, y, z = center
        w, d, h = (a / 2 for a in size)
        self.solid([(x-w,y-d,z-h), (x+w,y-d,z-h), (x+w,y+d,z-h), (x-w,y+d,z-h)], (0,0,2*h), material)

    def section(self, a, b, profile, material):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        up = UP if abs(axis.z) < 0.97 else Vector((0,1,0))
        u = up.cross(axis).normalized()
        v = axis.cross(u)
        self.skin([[p + u*x + v*y for x,y in profile] for p in (a,b)], material)

    def beam(self, a, b, w, h, mat='steel', flanged=False):
        w, h = w / 2, h / 2
        if flanged:
            f, web = h * 0.73, w * 0.27
            profile = [(-w,-h),(w,-h),(w,-f),(web,-f),(web,f),(w,f),
                       (w,h),(-w,h),(-w,f),(-web,f),(-web,-f),(-w,-f)]
        else:
            profile = [(-w,-h), (w,-h), (w,h), (-w,h)]
        self.section(a, b, profile, mat)

    def pipe(self, pts, radius, mat='char', n=8):
        pts = [Vector(p) for p in pts]
        profile = [(radius*math.cos(TAU*i/n), radius*math.sin(TAU*i/n)) for i in range(n)]
        rings = []
        old_u = None
        for i, p in enumerate(pts):
            tangent = (pts[min(i+1,len(pts)-1)] - pts[max(i-1,0)]).normalized()
            if old_u is None:
                ref = UP if abs(tangent.z) < .9 else Vector((0,1,0))
                u = ref.cross(tangent).normalized()
            else:
                u = (old_u - tangent * old_u.dot(tangent)).normalized()
            v = tangent.cross(u)
            rings.append([p + u*x + v*y for x,y in profile])
            old_u = u
        self.skin(rings, mat)

    def cable(self, a, b, sag, r=.06, mat='char'):
        a, b = Vector(a), Vector(b)
        self.pipe([a.lerp(b,i/9) - UP*(4*sag*(i/9)*(1-i/9)) for i in range(10)], r, mat, 6)

    def data(self, name):
        data = bpy.data.meshes.new('a1_ruin_' + name)
        data.from_pydata(self.verts, [], self.faces)
        for key in self.keys:
            data.materials.append(self.palette[key])
        data.polygons.foreach_set('material_index', self.mats)
        data.update()
        return data

    def place(self, name, parent, loc=(0,0,0), angles=(0,0,0)):
        return geo.obj('a1_ruin_' + name, self.data(name), loc, tuple(math.radians(a) for a in angles), parent=parent)


def _catwalk(b, a, tip, width, mat='steel', broken=True):
    """有双工字梁、开放格栅和 1.1 m 护栏的桥；尖端可坠折。"""
    start, end = Vector(a), Vector(tip)
    travel = end - start
    side = Vector((-travel.y, travel.x, 0)).normalized()
    length = travel.length
    def at(t, k=0, h=0):
        return start + travel*t + side*k + UP*h

    for s in (-1, 1):
        k = s * width / 2
        b.beam(at(0,k,-.45), at(1,k,-.45), .29, .86, mat, True)
        rail_end = .87 if broken and s == 1 else 1.
        count = max(2, round(length*rail_end / 2.65))
        posts = [at(rail_end*i/count,k) for i in range(count + 1)]
        tops = [p + UP*1.1 for p in posts]
        if broken:
            tops[-1] += (travel.normalized() + side*s)*.48 - UP*.33
        for p, top in zip(posts,tops):
            b.pipe([p,top], .065, 'rail', 6)
        b.pipe(tops, .075, 'rail', 6)
        b.pipe([p.lerp(t,.48) for p,t in zip(posts,tops)], .046, mat, 6)
        if broken:
            b.beam(at(.995,k,-.45), at(1.048,k+s*.14,-1.02), .23, .39, 'rust', True)
    # 格栅留透光孔隙；下弦交叉撑只在受力支座区使用。
    for k in (-.32, .0, .32):
        b.beam(at(0,width*k,-.11), at(.995,width*k,-.11), .085, .18, mat)
    grate_count = max(3, int(length/.42))
    for i in range(grate_count):
        t = (i+.38)/grate_count
        k2 = width*(.35 if broken and i == grate_count-1 else .49)
        b.beam(at(t,-width*.49), at(t,k2), .225, .12, mat)
    for t in (.03,.34,.62,.88):
        b.beam(at(t,-width*.5,-.62), at(t,width*.5,-.62), .18, .26, 'rust')

def _vine(b, start, length, rng, spread=1.0):
    """茎、叶片的中折线、底部稀疏梢叶都依附同一段挂根。"""
    p = Vector(start)
    pts = [p]
    drift = rng.uniform(-.35,.35)
    count = max(4, int(length/.48))
    for i in range(count):
        t = (i+.5)/count
        p = p + Vector((math.sin(t*7 + drift*7)*.095*spread + drift*.12,
                        rng.uniform(-.09,.09)*spread, -length/count))
        pts.append(p)
        if i == count-1 or rng.random() < .18:
            continue
        sign = -1 if i%2 else 1
        extent = rng.uniform(.23,.49)*spread*(1.1-.44*t)
        tip = p + Vector((sign*extent, rng.uniform(-.37,.44)*extent, -.49*extent))
        widest = p.lerp(tip,.46)
        side = Vector((.05*extent,.55*extent,0))
        spine = widest + Vector((0,0,.23*extent))
        a = len(b.verts)
        b.verts.extend(tuple(q) for q in (p,widest+side,tip,widest-side,spine))
        mat = 'leaf_lit' if rng.random() < .28 else 'leaf'
        for face in ((0,1,4),(1,2,4),(2,3,4),(3,0,4)):
            b.face([a+j for j in face],mat)
    b.pipe(pts, .035*spread,'moss',5)


def _spall(b, center, dims, yaw, rng, with_moss=False):
    """不规则断石采用错开的三圈断面，外露骨料和原饰面各自成面。"""
    x,y,z = center
    w,d,h = dims
    ca,sa = math.cos(yaw),math.sin(yaw)
    n = rng.choice((5,6,7))
    angles = [TAU*(j+rng.uniform(-.19,.19))/n for j in range(n)]
    shape = [(math.cos(a)*w*.5*rng.uniform(.83,1.1),math.sin(a)*d*.5*rng.uniform(.83,1.1)) for a in angles]
    def ring(f, base, jitter):
        pts = []
        for dx,dy in shape:
            pts.append((x + f*(ca*dx-sa*dy), y + f*(sa*dx+ca*dy), z+h*(base+rng.uniform(-jitter,jitter))))
        return pts
    rings = [ring(.79,0,.02),ring(1,.29,.12),ring(.60,.66,.15)]
    lean = rng.uniform(-.52,.52)
    for i,(xx,yy,zz) in enumerate(rings[-1]):
        rings[-1][i]=(xx+.17*w*ca,yy+.17*w*sa,zz+(xx-x)*lean)
    mat=rng.choice(('stone','spall','spall','lime'))
    b.skin(rings,mat,mat)
    b.faces.pop()
    b.mats.pop()
    # 不规则断面向一条偏心脊收拢，断面之间保留可接光的棱。
    edge=rings[-1]
    ridge=(x+w*.15*ca,y+w*.15*sa,z+h*1.10)
    n0=len(b.verts)
    b.verts.extend([*edge,ridge])
    for j in range(n):
        b.face((n0+j,n0+(j+1)%n,n0+n),mat if j%4 else 'spall')
    if with_moss:
        cap=[Vector(ridge),Vector(edge[0]),Vector(edge[1])]
        seed=sum(cap,Vector((0,0,0)))/3
        b.solid([seed+(q-seed)*.81+UP*.022 for q in cap],(0,0,.048),'moss')


def _portal_arch(b, rng):
    """前方断拱开口呈椭圆；封边、背肋、锈蚀拉筋共用同一条拱轴。"""
    def point(t, rad, depth):
        t = math.radians(t)
        x = -2.8+rad*math.cos(t)+6.0*max(0.0,math.cos(t))
        z = 6.1+rad*math.sin(t)-.085*x
        return Vector((x,110.5+.14*x+depth+.055*z,z))
    # 受损面用真实凹口露出下面的钢筋，不把裂缝只画在平面上。
    wounds=((-8,23.0,6.5,1.7),(24,24.2,8.0,1.7),(42.5,22,4.9,2.2),(81,23.7,6.5,1.6),
            (104,21.7,5.4,1.25),(129,24.1,9.4,1.87),(157,22.6,7.1,1.75),(181,24.7,7.7,2.3))
    def erosion(t,rad):
        largest=0.
        for center,mid,length,width in wounds:
            ds=((t-center)/length)**2+((rad-mid)/width)**2
            if ds<1.4:
                edge=.17*math.sin(1.41*t+rad*2.9)+.10*math.sin(t*.82-rad*7.6)
                largest=max(largest,min(1,max(0,(1.02-ds+edge)*2.4)))
        return largest
    def voussoir(a,e,r,ext,depth,fracture_left=False,fracture_right=False):
        n=max(4,round((e-a)/.86))
        rings=[]
        factors=[]
        for i in range(n+1):
            t=a+(e-a)*i/n
            front=[]
            factors.append([])
            for j in range(10):
                rad=r+(ext-r)*j/9
                jag=(1.9*math.sin(j*2.32)+.63*math.cos(j*4.1)) if ((i==0 and fracture_left) or (i==n and fracture_right)) else 0
                cut=erosion(t+jag,rad)
                dep=(.38 if j in (0,9) else .0)+cut*(.72+.27*math.sin(t*1.8+rad*7.4))
                front.append(point(t+jag,rad,dep))
                factors[-1].append(cut)
            rings.append(front+[point(t,ext,depth),point(t,r,depth)])
        m=12
        start=len(b.verts)
        for ring in rings:
            b.verts.extend(tuple(p) for p in ring)
        for i in range(n):
            for j in range(m):
                k=(j+1)%m
                ix=start+i*m
                mat='cast'
                if j<9 and (factors[i][j]+factors[i+1][k])>.45:
                    mat='spall' if (i+j)%7 else 'stone'
                b.face((ix+j,ix+k,ix+m+k,ix+m+j),mat)
        b.face(range(start+m-1,start-1,-1),'spall')
        b.face(range(start+n*m,start+(n+1)*m),'spall')
    for a,e,r,ext,d,lo,hi in [(-24,21,20.7,26.7,7,False,False),(21.4,47,20.9,26.3,6.9,False,True),
                                  (77,108,21.3,25.9,7.1,True,False),(108.35,149,21.0,26.3,7.3,False,False),
                                  (149.35,175,21.0,26.6,8,False,False),(175.35,207,20.9,27.4,8,False,True)]:
        voussoir(a,e,r,ext,d,lo,hi)
    for t,r,length,width in wounds:
        for rr in (r-.39,r+.42):
            b.pipe([point(t+length*i/6,rr,.21) for i in range(-6,7)],.105,'char',8)
        for tt in (t-length*.46,t+length*.09,t+length*.56):
            b.pipe([point(tt,r-width*.82,.30),point(tt+.3,r+width*.84,.31)],.082,'rust',7)
        for j in range(9):
            tt=t+rng.uniform(-.76,.76)*length
            rr=r+rng.uniform(-.71,.71)*width
            if erosion(tt,rr)>.62:
                c=point(tt,rr,.48)
                d=rng.uniform(.12,.28)
                b.solid((c+Vector((-d,0,0)),c+Vector((.7*d,0,-d)),c+Vector((d,0,.7*d))), (0,.15,0),'lime')
        tt,rr=t-length*.66,r+width*.62
        pts=[]
        for j in range(9):
            pts.append(point(tt,rr,erosion(tt,rr)*.71-.045))
            tt-=rng.uniform(.32,1.15)
            rr+=rng.uniform(-.18,.22)
        b.pipe(pts,.048,'char',5)
    # 钢制拱脚与沿缝加固的弧形压条。仅左侧旧修补保留双排带帽铆钉。
    for start,end,rad in ((114,170,22),(119,158,25.1),(-8,31,24.6)):
        rail = [point(start+(end-start)*i/12,rad,-.18) for i in range(13)]
        b.pipe(rail, .19,'rust',8)
        for i in range(1,12,2):
            p = rail[i]
            b.pipe((p+Vector((0,.17,0)),p-Vector((0,.20,0))),.27,'char',8)
    for edge,s in ((47,1),(77,-1)):
        for i in range(11):
            rad,depth = rng.uniform(21.8,25.4),rng.uniform(.35,5.7)
            p = point(edge-s*1.7,rad,depth)
            q = point(edge+s*rng.uniform(1.5,5.7),rad+rng.uniform(-.35,.35),depth)
            b.pipe([p,q,q + Vector((s*rng.uniform(.1,.56),-.25,-rng.uniform(.3,1.6)))],.07,'rust',6)
    for i in range(13):
        _vine(b,point(rng.uniform(117,154),rng.uniform(21.45,22.4),rng.uniform(-.06,.20)),rng.uniform(1.1,5.3),rng,1.23)


def _shaft(b, rng):
    """后部井壁的半圆水平剖面，外壁、楼层错位与拱外实空间。"""
    def point(t,r,z):
        a=math.radians(t)
        return Vector((-1.8+r*math.cos(a),136+r*math.sin(a),z))
    def segment(a,e,r,d,low,high,rough,material):
        n=max(3,int((e-a)/5))
        rings=[]
        for i in range(n+1):
            t=a+(e-a)*i/n
            loss=(math.sin(t*.385)+.42*math.sin(t*.947)) * rough
            z=high+loss
            rings.append([point(t,r,low),point(t,r,z-.37),point(t,r+.44,z),
                          point(t,r+d,z),point(t,r+d,low)])
        b.skin(rings, material, 'spall' if material=='cast' else material)
    # 炸开的竖井保留两侧局部衬壁，中间从拱门一直看通后方的转运大厅。
    for a,e,r,low,high in ((-30,5,32,-40,23),(6,24,32.4,-37,10),(149,169,32.4,-42,21),
                            (171,206,32,-45,29),(37,68,33,-50,-27),(105,136,33,-52,-24)):
        segment(a,e,r,2.4,low,high,.84,'cast')
    for start,end,level in ((-9,33,24),(61,103,38),(119,179,24),(6,39,6),
                              (146,177,8.8),(17,67,-14),(118,163,-16)):
        segment(start,end,29.2,3.3,level-.85,level,.10,'steel')
        points = [point(start+(end-start)*j/24,29.2,level+1.1) for j in range(25)]
        b.pipe(points,.105,'rail',8)
        for j in range(0,25,2):
            p = points[j]
            b.pipe([p-UP*1.15,p],.065,'steel',6)
        for j in range(1,24,3):
            angle = start+(end-start)*j/24
            b.beam(point(angle,30,level-.77),point(angle,32.2,level-3),.29,.36,'rust',True)
    # 后部纵向水管和承重扶壁。前后错开避免井身读成横条灯墙。
    for j,(t,z0,z1) in enumerate(((13,-33,36),(39,-44,14),(62,31,54),(125,27,61),(151,-40,34),(175,-35,28))):
        b.beam(point(t,31.3,z0),point(t,31.3,z1),1.17,1.64,'char',True)
        for k in range(2 if j in (1,4,5) else 1):
            p,q=point(t+2.1+k*1.4,30.9,z0),point(t+2.1+k*1.4,30.9,z1)
            b.pipe((p,q),.34+.12*k,'rust' if j%3 else 'steel',10)
            for z in range(z0+4,z1,8):
                c=point(t+2.1+k*1.4,30.9,z)
                b.pipe((c-UP*.14,c+UP*.14),.47+.12*k,'char',10)
    # 断桥下方的二级暗舱落在后井底，不能侵入剧情舱与两窗之间。
    for x,y,h in ((-25,147,33),(24,140,46)):
        b.cable((x,y,h),(x-6,y+13,h-2),4.2,.095)
    for i in range(15):
        _vine(b,point(rng.uniform(113,135),29.22,25.15),rng.uniform(2.6,11),rng,1.48)


def _wrecked_pod(b, w, d, h, missing):
    """旧测试舱采用露骨架的八角蒙皮。正面局部打开，可以看穿到后壁。"""
    x,y,z=w/2,d/2,h/2
    cut=.15*w
    outline=[(-x+cut,-y),(x-cut,-y),(x,-y+cut),(x,y-cut),
             (x-cut,y),(-x+cut,y),(-x,y-cut),(-x,-y+cut)]
    for level,heavy in ((-z,True),(z*.08,False),(z,True)):
        for i,p in enumerate(outline):
            q=outline[(i+1)%8]
            b.beam((*p,level),(*q,level),.34 if heavy else .18,.54 if heavy else .19,'char',heavy)
    for i,p in enumerate(outline):
        q=outline[(i+1)%8]
        b.beam((*p,-z),(*p,z),.38,.34,'steel',True)
        start=Vector((*p,0)); end=Vector((*q,0))
        outward=(start+end).normalized()*.22
        if i not in missing:
            for k,(lo,hi) in enumerate(((-.89,-.08),(.13,.82))):
                a=start.lerp(end,.035)+outward
                c=start.lerp(end,.965)+outward
                # 错位残板，保留实墙、失效观察玻璃和斜切掉角。
                b.solid([a+UP*(z*lo),c+UP*(z*lo),c+UP*(z*(hi-.13)),
                         c.lerp(a,.14)+UP*(z*hi),a+UP*(z*hi)],-outward,
                        'glass' if (i in (1,6) and k) else ('enamel' if i%3!=2 else 'sheet'))
        else:
            b.beam((*p,-z),(*q,z),.19,.18,'rust')
    b.solid([(a,c,-z-.20) for a,c in outline],(0,0,.31),'char')
    for i in range(3):
        xx=(-.31+.31*i)*w
        b.beam((xx,-y,-z-.42),(xx,y,-z-.42),.25,.47,'rust',True)
        if i!=1:
            b.beam((xx,-y,z),(xx,y,z),.31,.48,'steel',True)
    for xx in (-w*.22,w*.22):
        b.box((xx,y-.18,z*.12),(.46,.45,h*.67),'rail')
    # 承托吊耳。按此点起算外部悬线。
    for xx in (-w*.32,w*.32):
        b.box((xx,0,z+.24),(.82,1.0,.50),'steel')
    # 剖口内仍有测试室内衬。后墙板之间保留真实的缝隙与错位。
    for row in range(2):
        for col in range(4):
            if (row,col)==(1,0):
                continue
            xx=(col-1.5)*w*.155
            zz=(row-.52)*h*.34
            width=w*(.13 if (row,col)==(1,3) else .15)
            b.box((xx,y-.34,zz),(width,.29,h*.31),'enamel')
    for col in range(3):
        b.box(((col-1)*w*.22,.12,-z+.17),(w*.208,d*.85,.19),'enamel')
    # 碎玻璃卡在左侧缺框内；切口有厚度，可看到其后的白墙。
    for xx0,xx1,lo,peak in ((-.33,-.13,-.57,.31),(-.12,.015,-.57,-.24),(.03,.20,.69,.22)):
        a=Vector((xx0*w,-y-.025,lo*z))
        c=Vector((xx1*w,-y-.025,lo*z))
        chip=Vector(((xx0*.42+xx1*.58)*w,-y-.07,peak*z))
        b.solid((a,c,chip),(0,.085,0),'shard')
        b.pipe((a,chip,c),.042,'glass_edge',5)
    b.box((w*.14,y-.64,z*.72),(w*.29,.17,.14),'station_glass')

def _service_wheel(b, sx, y, z, radius):
    """侧廊里一台停转的引风机，扇叶有凹背与轴向厚度。"""
    x=sx*40.4
    def p(rad,t,depth):
        return Vector((x+sx*depth,y+rad*math.cos(t),z+rad*math.sin(t)))
    for r,depth,thick,material in ((radius,.1,.24,'rust'),(radius*.88,-.23,.12,'steel'),(radius*.27,-.30,.17,'rail')):
        ring=[p(r,TAU*i/32,depth) for i in range(33)]
        b.pipe(ring,thick,material,8)
    for i in range(9):
        t=TAU*i/9
        a=p(radius*.26,t,.08)
        c=p(radius*.83,t+.30,-.10)
        e=p(radius*.79,t+.61,.14)
        f=p(radius*.32,t+.48,.37)
        b.solid((a,c,e,f),(sx*.10,0,0),'steel')
    b.pipe(((x+sx*.40,y,z),(x-sx*.42,y,z)),radius*.18,'char',12)
    b.box((x+sx*.75,y,z),(1.15,radius*2.25,radius*2.25),'char')
    for j in (-1,1):
        b.beam((x+sx*.43,y+j*radius*1.07,z-radius*1.1),
               (x+sx*.43,y+j*radius*1.07,z+radius*1.1),.30,.39,'rust',True)


def _side_bay(b, sx, rng):
    """左侧送风机检修台；右侧翻落的管廊与上下交通，细节错层。"""
    def p(x,y,z):
        return Vector((sx*x,y,z))
    reach = [(-5,16,18),(21,41,28),(45,70,35),(73,88,22)] if sx<0 else [(-5,24,28),(27,54,21),(57,80,33),(82,89,19)]
    for j,(lo,hi,top) in enumerate(reach):
        span=hi-lo
        wall = [p(43,lo,-8),p(43,hi,-8),p(43,hi,top-2.5),
                p(43,lo+span*.83,top-2),p(43,lo+span*.7,top),
                p(43,lo+span*.3,top+.37),p(43,lo,top-1.7)]
        b.solid(wall,(sx*1.52,0,0),'cast')
        for k in range(2 if j%2==0 else 3):
            y=lo+span*(.18+.28*k)
            z=6.6+(2.3 if (j+k)%2 else .0)
            w=rng.uniform(2.2,4.1)
            shield=[p(42.75,y-w,z),p(42.75,y+w,z+.2),p(42.75,y+w,top-2.0),
                    p(42.75,y+w*.33,top-2.24),p(42.75,y-w,top-1.36)]
            b.solid(shield,(sx*.16,0,0),'sheet')
    levels = [(-2,17,31),(17,36,23),(40,58,33),(58,77,30),(77,89,22)] if sx<0 else [(-4,14,20),(11,31,32),(33,54,25),(57,79,32),(78,89,27)]
    for j,(a,e,h) in enumerate(levels):
        x=32.6+((j*3+(1 if sx>0 else 0))%5)*1.4
        foot = p(x,a,-9)
        head = p(x+rng.uniform(-.85,.85), a+rng.uniform(-.5,1), h)
        b.beam(foot,head,.92,1.3,'steel',True)
        b.box(p(x,a,-8),(2.4,2.8,1.7),'cast')
        b.beam(p(x,a,h-.3),p(x+.4,e,h-.5),.51,.84,'rust',True)
        if j != (2 if sx>0 else 3):
            b.beam(p(x,a,h-7.6),p(x+.4,e-.24,h-.43),.24,.33,'steel',True)
        else:
            b.beam(p(x,a,h-7.6),p(x-.5,a+(e-a)*.43,h-5.6),.33,.44,'rust',True)
            for k in range(4):
                b.cable(p(x,a+.4+k*.19,h-.62),p(x-.86,e-k*.6,h-1-k*.29),rng.uniform(3,5.4),.057)
        b.beam(p(x,a,7),p(42.8,a,9),.38,.62,'char',True)
    # 大管与细控制管具有不同的接头、末端和中断位置。
    for i,(x,z,r) in enumerate(((37.1,12.7,.60),(38.7,13.1,.43),(39.9,13.45,.24),(40.4,14.3,.19))):
        y0=-3+((3*i+sx)%6)
        bend=(43 if sx>0 else 59)+i*1.1
        z+=3.5 if sx<0 else 0
        pts=[p(x,y0,z),p(x,bend-2,z),p(x-.4,bend-.5,z-.4),p(x-1.35,bend+.5,z-1.64),
             p(x-1.5,bend+1.6,z-2.15),p(x-1.5,85-i*1.75,z-2.15)]
        b.pipe(pts,r,'rust' if i<2 else 'steel',12 if i<2 else 8)
        for y in range(4,84,9):
            xx,zz=(x,z) if y <bend-2 else (x-1.5,z-2.15)
            if abs(y-bend)>3:
                b.pipe([p(xx,y-.10,zz),p(xx,y+.10,zz)],r*1.28,'char',10)
    walk_z=9.1 if sx>0 else 7.6
    y0=51.0 if sx>0 else 39.2
    y1=76 if sx>0 else 71
    _catwalk(b,p(35.2,y0,walk_z),p(35.2,y1,walk_z),2.65,'steel',False)
    _catwalk(b,p(35.2,y1+.4,walk_z-.25),p(32.8,y1+8,walk_z-4.7),2.6,'rust',True)
    stair_count = 25 if sx>0 else 18
    run,rise = .39,.20
    start_y=y0-stair_count*run
    low=walk_z-stair_count*rise
    for i in range(stair_count):
        b.box(p(35.2,start_y+(i+.5)*run,low+(i+1)*rise-.085),(2.41,run*.91,.17),'steel')
    for dx in (-1.2,1.2):
        a=p(35.2+dx,start_y,low)
        e=p(35.2+dx,y0,walk_z)
        b.beam(a-UP*.28,e-UP*.28,.18,.37,'rust',True)
        b.pipe((a+UP*1.1,e+UP*1.1),.072,'rail',6)
        for i in range(5):
            s=a.lerp(e,i/4)
            b.pipe([s,s+UP*1.1],.057,'char',6)
    # 2.2 米门洞在四米深凹廊里；门桥把门槛与走道接起来。
    door_y=(65 if sx>0 else 60)
    door_x=41.9
    b.box(p(38.65,door_y,walk_z-.15),(6.75,2.8,.34),'steel')
    b.box(p(42.77,door_y,walk_z+1.1),(.27,1.55,2.2),'char')
    for offset in (-.83,.83):
        b.box(p(door_x,door_y+offset,walk_z+1.16),(.79,.19,2.33),'enamel')
    b.box(p(door_x,door_y,walk_z+2.29),(.79,1.83,.18),'enamel')
    b.box(p(door_x-.25,door_y,walk_z+2.73),(.58,1.02,.36),'char')
    b.box(p(door_x-.57,door_y,walk_z+2.72),(.11,.80,.16),'lamp')
    if sx<0:
        _service_wheel(b,sx,71.3,14.4,4.3)
        _service_wheel(b,sx,28.6,8.4,2.45)
    else:
        # 外壳上三根折回管，冷色釉面与重力方向清晰可辨。
        for j in range(3):
            y=51.6+j*1.24
            b.pipe((p(42,y,1),p(37.4,y,1),p(36.6,y,2.1),p(36.6,y,6.3+j*.35),
                    p(37.3,y,7.2+j*.35),p(41.8,y,7.2+j*.35)),.24,'enamel',10)
    for i in range(14):
        anchor_y = (y1-3 if i%3 else y0+1.5)+rng.uniform(-1.8,1.8)
        _vine(b,p(rng.uniform(33.9,34.5),anchor_y,walk_z+.13),rng.uniform(1.1,5.2),rng,rng.uniform(.82,1.23))
    for i in range(11):
        _spall(b,p(rng.uniform(31,37),rng.uniform(16,87),-6.3),
               (rng.uniform(1.3,3.7),rng.uniform(.8,2.8),rng.uniform(.8,2.1)),rng.random()*TAU,rng,i%4==0)

def _truss(b,a,e,width,height,bays,mat='steel',deck=False):
    """带前后腹面的空间桁架，端点是上弦中心，可斜跨两层。"""
    a,e=Vector(a),Vector(e)
    side=UP.cross(e-a).normalized()
    def pt(t,s,z):
        return a.lerp(e,t)+side*(s*width/2)+UP*z
    thickness=min(.68,max(.18,height*.089))
    for s in (-1,1):
        for h in (0,-height):
            b.beam(pt(0,s,h),pt(1,s,h),thickness,thickness*1.3,mat,True)
        for i in range(bays):
            t,tt=i/bays,(i+1)/bays
            b.beam(pt(t,s,-height if i%2 else 0),pt(tt,s,0 if i%2 else -height),
                   thickness*.62,thickness*.84,mat)
            if i%2==0:
                b.beam(pt(t,s,0),pt(t,s,-height),thickness*.57,thickness*.76,mat)
    for i in range(bays+1):
        t=i/bays
        b.beam(pt(t,-1,0),pt(t,1,0),thickness*.82,thickness,mat)
    if deck:
        b.solid((pt(0,-1,.10),pt(1,-1,.10),pt(1,1,.10),pt(0,1,.10)),(0,0,.22),'char')
        for s in (-1,1):
            b.pipe([pt(0,s,1.42),pt(1,s,1.42)],.09,'rail',7)
            for i in range(bays*2+1):
                t=i/(bays*2)
                b.pipe([pt(t,s,.21),pt(t,s,1.42)],.064,mat,6)


def _headframe(b,x,y,low,high,foot,crown,levels,mat='distant'):
    """一对收分桅架和后斜腿；顶端留出可以辨认的双卷扬轮廓。"""
    def q(t,s,k):
        span=foot+(crown-foot)*t
        return Vector((x+s*span/2,y+k*span*.42+(1-t)*3.7,low+(high-low)*t))
    gauge=max(.55,foot*.072)
    for s in (-1,1):
        for k in (-1,1):
            b.beam(q(0,s,k),q(1,s,k),gauge,gauge*1.25,mat,True)
        for i in range(levels):
            t,tt=i/levels,(i+1)/levels
            if i%2:
                b.beam(q(t,s,-1),q(tt,s,1),gauge*.62,gauge*.69,mat,True)
            else:
                b.beam(q(t,s,1),q(tt,s,-1),gauge*.62,gauge*.69,mat,True)
            b.beam(q(t,-1,s),q(t,1,s),gauge*.65,gauge*.83,mat)
    for j in (-1,1):
        wheel=q(1,j,0)+UP*2.0
        r=crown*.28
        pts=[wheel+Vector((0,r*math.cos(TAU*i/24),r*math.sin(TAU*i/24))) for i in range(25)]
        b.pipe(pts,max(.24,r*.14),mat,8)
        for i in range(4):
            a=TAU*i/8
            delta=Vector((0,r*math.cos(a),r*math.sin(a)))
            b.beam(wheel-delta,wheel+delta,.37,.54,mat)
        b.cable(wheel+Vector((0,r,0)),wheel+Vector((j*4,r+3,-.54*(high-low))),1.2,.19,mat)
    b.beam(q(1,-1,0),q(1,1,0),1.15,1.7,mat,True)


def _mid_station(b):
    """从拱后看进一座悬挑观察室与转运桥网，保留各桥间的空气。"""
    # 观察室前窗为斜折面。左侧余下两片玻璃，右侧开口能见背墙和顶灯。
    front=[(-34,168,10),(-30,166,10),(-23,166,10),(-18.3,169,10)]
    for i in range(3):
        p,q=Vector(front[i]),Vector(front[i+1])
        b.beam(p,q,.40,.66,'char',True)
        b.beam(p+UP*5,q+UP*5,.47,.63,'char',True)
        b.beam(p,p+UP*5,.37,.47,'steel',True)
        if i<2:
            lo=p.lerp(q,.06)+UP*.65
            hi=q.lerp(p,.06)+UP*.65
            b.solid((lo,hi,hi+UP*3.53,lo+UP*3.53),(0,.12,0),'station_glass')
            mid=(lo+hi)/2
            b.beam(mid,mid+UP*3.53,.12,.16,'char')
    shell=[(-34,168,9.7),(-30,166,9.7),(-23,166,9.7),(-18.3,169,9.7),(-18.3,178,9.7),(-34,178,9.7)]
    b.solid(shell,(0,0,.55),'cast')
    b.solid([(x,y,z+5.6) for x,y,z in shell],(0,0,.36),'sheet')
    b.box((-26,177,12.6),(15.7,.5,5),'enamel')
    for x in (-31,-23):
        b.beam((x,168,9.45),(x,178,2.6),.63,.81,'steel',True)
    # 多个层高、前后错位，拱中部留出进深。前桥损毁端露出下弦钢材。
    for a,e,w,h,n,deck in (
        ((-31,173,9.5),(-45,189,14.5),3.8,2.9,6,True),
        ((-28,162,-6),(-11,181,-12.8),3.6,3.0,6,True),
        ((32,158,9.2),(15,183,5.8),3.2,2.6,7,True),
        ((-25,157,43),(26,164,49),4.4,4.5,9,False),
        ((-45,184,26.5),(-17,212,25),4.6,4.1,7,True),
        ((28,192,-16),(51,210,4),3.9,3.6,6,False)):
        _truss(b,a,e,w,h,n,deck=deck)
    _headframe(b,-42,193,-41,53,13.0,8.1,5,'steel')
    _headframe(b,35,183,-49,40,12.8,6.6,4,'char')
    b.cable((-41,191,39),(-26,174,15.9),1.9,.22,'char')
    b.cable((32,186,38),(23,159,37),3.1,.19,'char')


def _far_yards(b):
    """四个间隔数十米的工业群。特征依次是井架、倒塌的跨桥、筒仓与天桁架。"""
    _headframe(b,-31,229,-74,69,23,13,6)
    # 右侧倾倒桥台，桥缺口后的两根混凝土空心柱透出远方筒仓。
    for x,y,top in ((71,284,46),(46,294,36),(-42,324,8)):
        for dx in (-4.4,4.4):
            b.beam((x+dx*1.7,y+5,-72),(x+dx,y,top),2.4,3.4,'horizon')
        b.beam((x-7.5,y,top),(x+7.5,y,top),4.1,3.0,'horizon')
    # 巨型料仓具有漏斗颈、包箍和头部扇形顶；中央轮廓随前飞露出。
    for j,(x,y,rad,top,bottom) in enumerate(((-13,386,15,46,-28),(13,408,9.1,28,-43),(-45,401,9.4,36,-24))):
        def ring(r,z):
            return [(x+r*math.cos(TAU*i/24),y+r*math.sin(TAU*i/24),z) for i in range(24)]
        b.skin([ring(rad*.24,bottom-14),ring(rad,bottom),ring(rad,top-4.1),
                ring(rad*.49,top+2.5),ring(rad*.30,top+3.3)],'horizon')
        for z in (bottom+4,top-6.5):
            b.skin([ring(rad*1.026,z),ring(rad*1.026,z+1.2)],'distant')
        for sign in (-1,1):
            b.beam((x+sign*rad*.88,y-rad*.39,bottom-42),
                   (x+sign*rad*.88,y-rad*.39,bottom+3),1.35,1.82,'distant',True)
        if j==0:
            _truss(b,(x-rad-15,y,top-3),(x+rad+23,y+4,top-1),3.9,3.2,10,'distant')
    # 上方开口有百米挑高，后方参差的桅楼一直抵达距镜头四百余米的天际。
    _headframe(b,41,465,-80,154,30,19,8)
    _headframe(b,-77,450,-63,119,27,14,7)
    # 排气管最远的法兰边缘约为 y=499.8 米。
    for x,y,r,top in ((-111,479,9,88),(-87,492.5,5.7,105),(91,491,7.6,81),(115,487.6,11.3,66)):
        b.pipe([(x,y,-65),(x,y,top),(x+.1,y,top+2.3)],r,'horizon',16)
        b.pipe([(x,y,top-3),(x,y,top)],r*1.08,'distant',16)


def _underworks(b, rng):
    """测试室地板与后部深坑连通，低层留出看向下一层的竖向路径。"""
    def pit(angle, dx, depth):
        t=math.radians(angle)
        return Vector((dx*math.cos(t),43+(32+dx-17)*math.sin(t),depth))
    for a,e,low,high in ((-20,39,-32,-5.8),(48,100,-32,-10.1),(104,145,-32,-6.7),
                          (157,206,-32,-5.1),(219,264,-32,-11.0),(273,329,-32,-6.9)):
        rings=[]
        for i in range(11):
            t=a+(e-a)*i/10
            h=high+rng.uniform(-.37,.37)
            rings.append([pit(t,17,low),pit(t,17,h),pit(t,19.5,h-.2),pit(t,19.5,low)])
        b.skin(rings,'cast','spall')
    for sx,depth,y0 in ((-1,-12.2,17),(1,-19.5,34)):
        _catwalk(b,(sx*14.8,y0,depth),(sx*14.0,y0+26,depth),2.1,'steel',True)
        for j in range(4):
            y=y0+j*6.5
            b.beam((sx*14.4,y,depth-.47),(sx*21.6,y,depth-3.3),.42,.53,'rust',True)
    for sx in (-1,1):
        for j in range(3):
            x,y=sx*(18.8+j*1.36),45+2.4*j
            b.pipe(((x,y,-5),(x,y,-24.7),(x,y+.8,-26.1),(x,y+2.3,-26.8),(x,79,-26.8)),
                   .48 if j==0 else .30,'rust' if j!=1 else 'steel',10)
        for y in (9,23,49,79):
            b.beam((sx*23.6,y,-3.4),(sx*8.7,y+1.15,-4.7),.47,.81,'steel',True)
            b.beam((sx*22.2,y,-10.0),(sx*12,y+.82,-4.6),.39,.47,'rust',True)
    # 原测试室下井与侧方露天深坑在 -36 米处连通。四组平台位于不同井壁。
    _truss(b,(-17,49,-38),(-27,102,-43),3.9,4.3,12,'steel',True)
    _truss(b,(17,60,-57),(28,115,-76),4.1,5.8,13,'steel',True)
    levels=((-36,32,41,((-40,27),(102,172),(198,246))),
            (-69,37,44,((12,89),(133,195),(238,288))),
            (-104,35,52,((-67,-2),(77,149),(160,204))),
            (-142,42,56,((8,70),(115,183),(219,275))))
    for depth,rx,ry,sectors in levels:
        def arc(t,dr,z):
            t=math.radians(t)
            return Vector((3+(rx+dr)*math.cos(t),116+(ry+dr)*math.sin(t),z))
        for a,e in sectors:
            count=round((e-a)/5)
            rings=[]
            for j in range(count+1):
                t=a+(e-a)*j/count
                top=depth+.6*math.sin(t*.082)
                rings.append([arc(t,-1.3,top),arc(t,2.5,top),arc(t,3,top-8.2),
                              arc(t,.5,top-9.6),arc(t,.6,top-1.5),arc(t,-1.3,top-1.5)])
            b.skin(rings,'cast','spall')
            for j in range(1,count,2):
                t=a+(e-a)*j/count
                b.beam(arc(t,-1,depth-1.65),arc(t,3,depth-5.2),.34,.54,'steel',True)
    # 成组立管连续下到最后两层，法兰与局部弯头提供深度参照。
    for x,y,low,top in ((-27,131,-159,-18),(-30.6,133,-154,-22),(34,144,-153,-38),(35.8,141,-137,-42)):
        b.pipe(((x,y,top),(x,y,low+4),(x,y+1.4,low+.8),(x+1,y+3.8,low)),.83,'steel',12)
        for z in range(low+9,top,13):
            b.pipe(((x,y,z),(x,y,z+.38)),1.09,'char',12)
    # 井底为泵站设备和通向暗处的排水槽，底层平台的投影不会挡住前几层。
    for x,y,r,h in ((11,164,6.5,11),(-5,168,3.9,7.1)):
        b.pipe(((x,y,-171),(x,y,-171+h)),r,'horizon',20)
        b.pipe(((x,y,-172+h),(x,y,-171+h)),r*1.06,'steel',20)
        b.pipe(((x,y,-171+h),(x,y,-168+h),(x,y-1.4,-167+h),(x,y-6,-167+h)),.83,'rust',10)
    # 泵房砌在破碎岩阶上。外轮廓沿沉降断口折进排水沟，井圈背后有连续落地的扶壁。
    ledge=[(-43,133,-178),(-31,125,-176),(-18,130,-173.9),(-7,135,-173.4),
           (1,131,-174.1),(14,136,-173.1),(30,130,-175.7),(45,144,-176.1),
           (48,174,-175.2),(36,189,-174.1),(12,195,-173.6),(-19,190,-174.4),
           (-36,177,-175.1),(-50,158,-177.6)]
    core=Vector((0,158,-174))
    lips=[Vector(p) for p in ledge]
    for i,point in enumerate(lips):
        after=lips[(i+1)%len(lips)]
        b.solid([core,point,after],(0,0,-4.1),'spall')
        toe=core+(point-core)*1.24+Vector((0,0,-8.5-(i%4)*1.45))
        next_toe=core+(after-core)*1.24+Vector((0,0,-8.5-((i+1)%4)*1.45))
        b.solid([point-UP*2.6,after-UP*2.6,next_toe,toe],(0,0,-3.6),'cast')
    for x,y,r in ((11,164,6.5),(-5,168,3.9)):
        b.pipe(((x,y,-175.3),(x,y,-170.8)),r*1.15,'cast',16)
    for t in (41,74,140,173,239):
        angle=math.radians(t)
        axis=Vector((math.cos(angle),math.sin(angle),0))
        tangent=UP.cross(axis)
        def wall_point(z, growth=0):
            depth=-z/175
            return Vector((3+(37+11*depth)*axis.x,116+(48+15*depth)*axis.y,z))+growth*axis
        for lo,hi,w in ((-180,-139,4.4),(-141,-103,3.5),(-105,-68,3.15),(-70,-34,2.6)):
            a,e=wall_point(lo,1.6),wall_point(hi)
            b.solid([a-tangent*w,a+tangent*w,e+tangent*(w*.69),e-tangent*(w*.69)],axis*3.7,'cast')
            b.beam(e-UP*2.6,e-axis*5.1-UP*.5,.91,1.28,'steel',True)
    for a,e in (((-16,139,-173.4),(-6,150,-173.1)),((-6,150,-173.1),(7,151,-173.1)),
                ((7,151,-173.1),(23,161,-173.3))):
        b.beam(a,e,.65,.42,'char')
    _headframe(b,-38,163,-174,-24,13.1,7.0,8,'steel')


def _roof(b, sx, rng):
    """主光柱两侧的屋架有两条弦、真实斜腹杆与残留局部盖板。"""
    for j,(y0,y1,h,x) in enumerate(((-1,31,36,15.2),(29,55,40,12.7),(52,83,43.1,14.3),(82,109,38,18.8))):
        h += 1.3*sx
        x += .5*sx
        for k in (0,3.0):
            b.beam((sx*x,y0,h+k),(sx*(x+.7),y1,h+k-.8),.48,.65,'steel',True)
        for i in range(5):
            t=i/5
            x0=sx*(x+.7*t)
            y=y0+(y1-y0)*t
            x1=sx*(x+.7*(i+1)/5)
            y2=y+(y1-y0)/5
            z=h-.8*t
            b.beam((x0,y,z+(3 if i%2 else 0)),(x1,y2,z+(0 if i%2 else 3)-.16),.22,.31,'rust')
        b.beam((sx*x,y0,h),(sx*32,y0+.4,h-2.6),.45,.68,'char',True)
        b.cable((sx*x,y0+2,h),(sx*(x+.7),y1-1,h-.8),rng.uniform(1.6,4),.10)
        if j in ((1,3) if sx<0 else (0,2)):
            y=y0+2.4
            b.solid([(sx*(x+1),y,h+3),(sx*28,y-.3,h+2.1),(sx*28,y+9.2,h+2.1),
                     (sx*(x+7),y+8,h+2.6),(sx*(x+1),y+10.7,h+3)],(0,0,.18),'sheet')


def _roof_collar(b):
    """破开的井口支承圈只占半径 13 米以外，三段裂口让桁架露出。"""
    def lip(t,r,z):
        t=math.radians(t)
        return Vector((r*math.cos(t),70+(r+1.1)*math.sin(t),z+.065*r*math.cos(t)))
    for start,end,h in ((-47,36,35.3),(54,154,36.1),(170,202,35.7),(224,279,35.2)):
        rings=[]
        count=max(3,round((end-start)/6))
        for i in range(count+1):
            t=start+(end-start)*i/count
            rings.append([lip(t,14.8,h),lip(t,17.1,h),lip(t,17.1,h+1.45),
                          lip(t,15.3,h+1.45),lip(t,14.8,h+1.04)])
        b.skin(rings,'steel','rust')
        for i in range(1,count,3):
            t=start+(end-start)*i/count
            b.beam(lip(t,16,h+.6),lip(t,21,h+2.1),.54,.75,'rust',True)
    for y,z in ((48,38.1),(88.5,39.9)):
        for h in (0,2.1):
            b.beam((-16,y,z+h),(19,y+1.1,z+h-.5),.40,.57,'steel',True)
        for j in range(6):
            x=-16+j*(35/6)
            b.beam((x,y+j*.18,z+(2.1 if j%2 else 0)-j*.08),
                   (x+35/6,y+(j+1)*.18,z+(0 if j%2 else 2.1)-(j+1)*.08),.25,.32,'rust')


def _front_lip(b, sx):
    """碎块坐落在向深井悬出的断平台上，露出饰面、底梁与弯折钢筋。"""
    if sx<0:
        raw=[(12.2,91.4),(24,89),(39.7,89.1),(39,110.2),(27.1,112.8),(22.4,109.6),
             (18.4,107.5),(16.1,104.7),(13.7,98.5),(14,95.1),(12.4,94.6)]
        edge=((13.4,94.2),(14.2,98.2),(16.1,104.6),(18.5,107.3))
    else:
        raw=[(16.1,89.6),(26,89.2),(39.4,90.3),(39,112.2),(32.9,114),(28,108.4),
             (24.2,108.8),(21.1,105.5),(16.4,104),(15.2,98.8),(14.7,96.0),(16.2,94)]
        edge=((15.4,94.5),(15.3,98.8),(16.4,103.9),(21.1,105.4))
    outline=[(sx*x,y,-1.36) for x,y in raw]
    b.solid(outline,(0,0,1.05),'cast')
    for i,(x,y) in enumerate(edge):
        a=Vector((sx*x,y,-.75))
        b.pipe((a+Vector((sx*.4,0,0)),a+Vector((-sx*1.2,.23,0)),
                a+Vector((-sx*(1.4+i*.13),.51,-.64))),.077,'rust',6)
    for y in (92.0,98.5,103.9):
        b.beam((sx*33,y,-1.68),(sx*(18 if y>101 else 16),y-.6,-1.83),.46,.67,'steel',True)


def _abutment(b, sx):
    """断拱的荷载经台后斜扶壁下传；两侧分别保留承台和裸露的折梁。"""
    def p(x,y,z):
        return Vector((sx*x,y,z))
    def pier_face(spec,thickness):
        b.solid([p(x,y,z) for x,y,z in spec], (sx*thickness,0,0),'cast','spall')

    # 井端厚墙由侧面向拱脚弯折。斜线经过转折面，能显出墙的进深。
    neck=26.8 if sx<0 else 29.8
    wall=[
        [p(38.3,87,-26),p(38.3,87,6),p(42,87,6.7),p(42,87,-26)],
        [p(34.3,98,-26),p(34.3,98,3.1),p(38.1,98,4.2),p(38.1,98,-26)],
        [p(neck,111,-27),p(neck,111,4.5),p(neck+3.9,111,7.2),p(neck+3.9,111,-27)],
        [p(neck+1.2,123,-28),p(neck+1.2,123,13.2),p(neck+4.7,123,15.8),p(neck+4.7,123,-28)]]
    b.skin(wall,'cast','spall')
    if sx<0:
        # 左前断台残留整片浇筑断面，内缘坠成几级参差的骨料面。
        for x0,y0,span,drop in ((15.1,93.4,3.3,4.3),(17.3,99.2,3.8,7.2),(20,104.4,3.1,8.6)):
            b.solid([p(x0,y0,-1.34),p(36,y0+2,-1.34),p(36,y0+2,-15),
                     p(x0+4.6,y0+.55,-drop-1.5),p(x0+3.3,y0+.22,-drop),
                     p(x0+1.5,y0+.1,-drop+.47)], (0,span,0),'cast','spall')
        pier_face(((24.5,104,-17),(24.5,104,1.8),(25.4,108.9,5.4),(26,114.1,10.2),
                   (26,115.4,9.3),(26,118.1,-22)),3.8)
    else:
        # 右前台的内侧折断；下弦仍在两根斜撑上，框内可以看穿到后墙。
        for x,y in ((17.2,94.1),(19.4,100.7),(23.2,107)):
            tip=p(x,y,-1.73)
            knee=p(x+2.9,y+1.3,-5.8-(y-94)*.16)
            foot=p(32.7,y+6.3,-12.8)
            b.beam(tip,knee,.67,.96,'rust',True)
            b.beam(knee,foot,.73,1.1,'steel',True)
            b.beam(knee,p(33,y+1,-1.69),.50,.77,'steel',True)
        pier_face(((29.7,105,-20),(29.7,105,-1.7),(29.7,112,3.9),(29.7,118.3,8.1),
                   (29.7,121.1,7.1),(29.7,121.1,-24)),3.4)
    # 从实景侧廊现有的两个管口续出。弯头、法兰和悬吊管托跨过平台后方的空隙。
    for j,(x,y,z,r) in enumerate(((35.6,85,10.55,.60),(37.2,83.25,10.95,.43))):
        z+=3.5 if sx<0 else 0
        points=[p(x,y,z),p(x,92+j,z),p(x-.5,94.1+j,z-.32),p(x-2.1,97.7+j,z-1.28),
                p(32.1+j*1.27,106.1,z-2.3),p(32.1+j*1.27,117.2,z-2.3),
                p(33.7+j*1.27,119.1,z-2.3),p(38.9+j*1.27,123.6,z-2.3)]
        b.pipe(points,r,'rust' if j==0 else 'steel',12)
        for yy in (90,108.2,115.3):
            xx,zz=(x,z) if yy==90 else (32.1+j*1.27,z-2.3)
            b.pipe([p(xx,yy-.12,zz),p(xx,yy+.12,zz)],r*1.26,'char',12)
    for yy in (92,109,116):
        top=(14.1 if sx<0 else 10.6) - (0 if yy==92 else 2.3)
        xx=35.5 if yy==92 else 32.1
        b.beam(p(xx-.9,yy,top-.69),p(xx+4.2,yy,top-.69),.26,.34,'steel',True)
        b.beam(p(xx-.5,yy,top-.92),p(xx+3.3,yy,top-4.8),.24,.28,'steel')


def _outer_station(b, sx):
    """拱外的折面机房。前墙留出真正的开口，从中能看见后移的设备墙。"""
    # 西面的浇筑机房略靠前，东面仅保存高处吊车间的山墙。
    x0,y0,slope=(27.7,127.4,.37) if sx<0 else (32,136.5,.26)
    def p(u,z,depth=0):
        return Vector((sx*(x0+u),y0+slope*u+depth,z))
    def sheet(points,depth,thick,mat):
        b.solid([p(u,z,depth) for u,z in points],(0,thick,0),mat)

    if sx<0:
        crown=[(0,12.8),(8.5,11.7),(13,16.4),(23,16.4),(25,13.2),(47,12),
               (47,34.8),(36.2,34.8),(34.8,33.6),(22,34.4),(16.3,36.1),
               (11,35.2),(9,33.6),(5.1,32.3),(0,28.3)]
        pillars=((0,3.5,15.1),(21.7,24.9,16.6),(40.3,46.8,14.5))
    else:
        crown=[(0,16.5),(10,15.3),(12.4,17.2),(20.6,17.2),(23,14.5),(49,13),(49,39),
               (37,39),(35.1,37.4),(25.6,37.6),(23.5,34.1),(12.4,34),(8.4,29.6),(0,29.6)]
        pillars=((0,3.6,17),(14.3,16.9,18),(43.5,48.5,14.9))
    sheet(crown,0,2.8,'cast')
    for a,e,h in pillars:
        sheet(((a,-28),(e+1,-28),(e,h+1),(a,h+1)),.20,4.1,'cast')
    # 内墙与前檐相隔近十米，留出柱间阴影和检修台的轮廓。
    sheet(((-2,-29),(50,-29),(50,32),(28,33),(18,31.1),(-2,28.1)),10.6,1.2,'sheet')
    sheet(((-1,-25),(48,-25),(48,-12),(22,-11),(18,-9),(-1,-10.1)),1.3,4.4,'cast')
    for u in (3.9,18.3,31.5,42.1):
        b.beam(p(u,-16,9.7),p(u+(1.3 if u==18.3 else 0),29,9.7),.96,1.28,'steel',True)
    for j,(height,u0,u1) in enumerate(((3.6,3.3,20.4),(11.8,23.8,42.4))):
        _catwalk(b,p(u0,height,3.4),p(u1,height-(1.5 if j else .15),3.8),2.0,'char',bool(j))
        b.beam(p(u0,height-.55,3.4),p(u0,height-3.4,8.7),.31,.46,'rust',True)
    # 简单的大尺寸设备，辨识度来自弯管、漏斗颈与投在内墙上的阴影。
    u=9.6 if sx<0 else 29.4
    for j in range(2):
        shift=j*2.3
        b.pipe([p(u+shift,23,8.0),p(u+shift,7,8),p(u+shift+.46,5.8,8),
                p(u+shift+2.4,4.7,8),p(u+shift+5.1,4.7,8)],.72-j*.21,'rust' if j==0 else 'steel',12)
    b.beam(p(1.5,12.6,-.32),p(11.1,3.2,-.73),.57,.81,'steel',True)
    b.beam(p(18,27.8,-.2),p(31,24.2,-.52),.31,.52,'rust',True)


def _rubble_data(palette, atlas, rng):
    """一块关联数据包含一堆自然相叠的碎石和露筋；在数个接触面复用。"""
    b=_Mesh(palette)
    for i in range(23):
        ang=rng.random()*TAU
        r=math.sqrt(rng.random())
        x=3.5*r*math.cos(ang)
        y=2.45*r*math.sin(ang)
        w=rng.uniform(.85,2.5)*(1.25-.46*r)
        h=rng.uniform(.45,1.31)*(1.3-.65*r)
        _spall(b,(x,y,.02),(w,w*rng.uniform(.48,.91),h),rng.random()*TAU,rng,i%7==0)
    for i in range(4):
        x,y=rng.uniform(-.85,.85),rng.uniform(-.6,.6)
        _spall(b,(x,y,.56),(2.1+rng.random(),1.1+rng.random(),.91+rng.random()*.44),rng.random()*TAU,rng,i==1)
    for i in range(46):
        a=rng.random()*TAU
        dist=rng.uniform(1.2,4.3)
        x,y=dist*math.cos(a),dist*.71*math.sin(a)
        w=rng.uniform(.14,.75)
        _spall(b,(x,y,.015),(w,w*rng.uniform(.29,.74),w*rng.uniform(.15,.41)),rng.random()*TAU,rng)
    if atlas==0:
        # 砸扁的铸铁短管。破口内外壁分开，前方可见暗管腔及残缺法兰。
        rings=[]
        for i in range(23):
            t=TAU*i/22
            dy=.76*math.cos(t)
            dz=.54*math.sin(t)
            rear=.92+.20*math.sin(3*t)+.13*math.cos(5*t)
            front=-1.67+.22*math.cos(t)
            rings.append([(front,-.45+dy,.62+dz),(rear,.36+dy,1+dz),
                          (rear,.36+dy*.75,1+dz*.75),(front,-.45+dy*.75,.62+dz*.75)])
        b.skin(rings,'char','spall')
    elif atlas==1:
        # 扭曲的钢板被压在砾石下，一半边缘仍露出混凝土外。
        for j in range(8):
            x=-2.5+j*.35
            z=.37+.12*(j%2)+.045*j
            b.solid(((x,-1.45,z),(x+.36,-1.48,z+.08),(x+.8,.84,z+.47),
                     (x+.6,1.06+.15*math.sin(j),z+.43)),(0,0,-.08),'sheet')
    else:
        b.beam((-2.3,-1.2,.27),(1.87,1.2,.72),.47,.48,'char',True)
        for j in range(7):
            x=-1.67+j*.44
            b.pipe(((x,-1.2,.21),(x+.28,-.58,.87),(x+.13,.35,1.39),
                    (x+.41,.82,1.23)),.066,'rust',6)
    b.beam((-2.4,-.9,.15),(2.5,1.1,.68),.23,.32,'rust',True)
    return b.data('rockfall_' + str(atlas))


def build_s22_ruins(S, FLOOR, light='B'):
    """装配静态废墟并调用 A/B 布光。返回 root、geometry 和 lighting。"""
    from .kit_lighting import build_ruins_lighting
    from .kit_ruin_detail import build_ruin_detail

    if light not in ('A','B'):
        raise ValueError("废墟灯光只接受 A 或 B")
    start=len(S.objs)
    root=geo.empty('a1_ruin_root',(0,0,FLOOR))
    palette=_palette()
    rng=random.Random(220318)
    for label,builder in (('fractured_arch',_portal_arch),('shaft_lining',_shaft),('plant_well',_underworks)):
        b=_Mesh(palette)
        builder(b,rng)
        b.place(label,root)
    for label,builder in (('cutaway_transfer_gallery',_mid_station),('distant_transfer_yards',_far_yards)):
        b=_Mesh(palette)
        builder(b)
        b.place(label,root)
    b=_Mesh(palette)
    for a,e,w,h,n,mat,deck in _SERVICE_STEEL:
        _truss(b,a,e,w,h,n,mat,deck)
    b.place('service_bridge_network',root)
    b=_Mesh(palette)
    _headframe(b,-48,178,32,151,16,9,7,'distant')
    _headframe(b,51,201,27,162,22,11,8,'distant')
    _truss(b,(-48,178,143),(51,201,153),6.4,8.6,13,'distant')
    b.place('upper_lift_hall',root)
    for sx,label in ((-1,'left'),(1,'right')):
        b=_Mesh(palette)
        _side_bay(b,sx,rng)
        b.box((sx*35.7,42,-6.65),(15,95,.70),'cast')
        b.place(label+'_plant_gallery',root)
        b=_Mesh(palette)
        _roof(b,sx,rng)
        b.place(label+'_roof_truss',root)
        b=_Mesh(palette)
        _front_lip(b,sx)
        _abutment(b,sx)
        b.place(label+'_broken_landing',root)
        b=_Mesh(palette)
        _outer_station(b,sx)
        b.place(label+'_outer_station',root)
    b=_Mesh(palette)
    _roof_collar(b)
    b.place('upper_oculus',root)
    for label,a,tip,w in (('west',(-32,111,9.3),(-8.6,105.4,2.9),3.5),
                            ('east',(34,118,10.3),(19,109.5,6.3),3.2)):
        b=_Mesh(palette)
        _catwalk(b,a,tip,w,'steel' if label=='west' else 'rust')
        support=Vector(a)
        b.beam(support-UP*.62,support+Vector((0,4,-9.3)),.81,.96,'char',True)
        b.place('broken_bridge_'+label,root)
    # 后景舱都损失了至少一面蒙皮，悬线从各自倾斜后的实际吊耳出发。
    rigs=_Mesh(palette)
    cabins=(
        ('west',(-15.6,144,18.6),(8,-18,-16),(13.5,9.3,8.8),{0,7},(-23,155,43)),
        ('upper',(22.7,149,29.5),(-11,21,8),(10.8,8.1,6.9),{0,1,2,5},(24,158.5,46)),
        ('lower',(-8.4,151,-6.1),(17,-27,18),(14.1,9.2,7.5),{0,2,6},(-14.5,162,25)))
    for label,center,angles,(w,d,h),loss,anchor in cabins:
        b=_Mesh(palette)
        _wrecked_pod(b,w,d,h,loss)
        b.place('stranded_chamber_'+label,root,center,angles)
        rot=Euler(tuple(math.radians(t) for t in angles)).to_matrix()
        for side in (-1,1):
            eye=Vector(center)+rot@Vector((side*w*.32,0,h*.5+.48))
            mount=Vector(anchor)+Vector((side*w*.32,0,0))
            rigs.cable(eye,mount,.33 if side<0 else .55,.13,'char')
        x,y,z=anchor
        rigs.beam((x-w*.46,y,z),(x+w*.46,y,z),.49,.67,'steel',True)
        rigs.beam((x,y,z),(x,y+8.0,z-.4),.62,.88,'char',True)
    rigs.place('disused_hoists',root)
    rubble=[_rubble_data(palette,j,rng) for j in range(3)]
    for j,(x,y,spin,scale) in enumerate(((-18.1,96.4,.28,1.27),(-26.3,98.8,2.1,1.52),
                                            (19.2,96.5,-.69,1.19),(26.4,101.1,1.48,1.56),
                                            (-22.0,102.3,-1.29,.91),(23.4,92.5,.39,.78))):
        geo.obj('a1_ruin_rockfall_%02d'%j,rubble[j%3],(x,y,-.31),(0,0,spin),scale,parent=root)
    detail=build_ruin_detail(S,FLOOR,root)
    geometry=list(S.objs[start+1:])
    lighting=build_ruins_lighting(S,FLOOR,light)
    for obj in S.objs[start:]:
        obj['_vis_range']=VIS
    return {'root': root, 'geometry': geometry, 'lighting': lighting, 'detail': detail}
