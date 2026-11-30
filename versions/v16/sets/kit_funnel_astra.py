"""A3 牵引光柱。单位为米，所有动画按拍号烘焙。"""
import math
import random

from . import kit_funnel as old


TAU = math.tau


def _front(beat, fire):
    return 1.0 - (1.0 - old._unit((beat - fire) / 0.93)) ** 1.65


def _mesh(name, root, verts, faces, material, uv=None):
    import bpy
    from .. import geo

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if uv is not None:
        layer = me.uv_layers.new(name='Flow')
        layer.data.foreach_set('uv', [c for loop in me.loops for c in uv[loop.vertex_index]])
    return geo.obj(name, me, mat=material, parent=root)


def _stream_material(height, fire, end):
    from .. import mat as M, anim as A

    mat, nt, out = M._new('a3_funnel_combed_current')
    nodes, link = nt.nodes, nt.links.new

    def op(kind, a, b=0):
        n = nodes.new('ShaderNodeMath')
        n.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (float, int)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    def ramp(value, lo, hi, start, finish):
        n = nodes.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        for key, v in [('From Min', lo), ('From Max', hi), ('To Min', start), ('To Max', finish)]:
            n.inputs[key].default_value = v
        link(value, n.inputs['Value'])
        return n.outputs['Result']

    uv = nodes.new('ShaderNodeSeparateXYZ')
    link(nodes.new('ShaderNodeTexCoord').outputs['UV'], uv.inputs[0])
    x, z = uv.outputs['X'], uv.outputs['Y']
    time = nodes.new('ShaderNodeValue').outputs[0]
    time.default_value = 0
    A.set_seg(nt, time.path_from_id('default_value'), fire, end, lambda b: b - fire, init=0)
    front = nodes.new('ShaderNodeObjectInfo').outputs['Alpha']
    opened = ramp(op('SUBTRACT', front, op('MULTIPLY', z, 1/height)), -0.002, 0.009, 0, 1)
    # 每道带子的宽度里有一道宽底、一道绢丝般的细边和一条只在脉冲经过时亮的芯。
    body = op('MAXIMUM', 0, op('SINE', op('MULTIPLY', x, math.pi)))
    crest = ramp(op('ABSOLUTE', op('SUBTRACT', x, 0.27)), 0.016, 0.09, 1, 0)
    filament = ramp(op('ABSOLUTE', op('SUBTRACT', x, 0.74)), 0.012, 0.07, 1, 0)
    phase = op('SUBTRACT', op('MULTIPLY', z, TAU/20), op('MULTIPLY', time, TAU*1.5))
    pulse = op('POWER', op('MAXIMUM', 0, op('COSINE', phase)), 5)
    edge = op('ADD', op('MULTIPLY', crest, 0.48), op('MULTIPLY', filament, op('ADD', 0.22, pulse)))
    density = op('ADD', edge, op('MULTIPLY', body, op('ADD', 0.15, op('MULTIPLY', pulse, 0.33))))
    # 只有相邻的几圈提供高反差，避免百米外的细纹投影到门户的中心。
    distance = nodes.new('ShaderNodeCameraData').outputs['View Distance']
    attenuation = ramp(distance, 13, 60, 1, 0.055)
    back = nodes.new('ShaderNodeNewGeometry').outputs['Backfacing']
    side = op('SUBTRACT', 1, op('MULTIPLY', back, 0.21))
    opacity = op('MULTIPLY', opened, op('MULTIPLY', density, op('MULTIPLY', attenuation, side)))
    hue = nodes.new('ShaderNodeMixRGB')
    hue.inputs[1].default_value = (0.021, 0.105, 0.83, 1)
    hue.inputs[2].default_value = (0.14, 0.73, 1.0, 1)
    link(op('MINIMUM', 1, op('ADD', edge, op('MULTIPLY', pulse, 0.60))), hue.inputs[0])
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 3.25
    link(hue.outputs[0], em.inputs['Color'])
    mix = nodes.new('ShaderNodeMixShader')
    link(opacity, mix.inputs[0])
    link(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    link(em.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    mat.surface_render_method = 'BLENDED'
    return mat


def _currents(root, height, fire, end):
    from .. import anim as A

    mat = _stream_material(height, fire, end)
    strands = []
    rows = math.ceil(height * 3.2)
    for k, (r, offset, width) in enumerate(((3.32, -0.83, 0.34), (3.05, -0.16, 0.13), (3.43, 2.31, 0.24))):
        verts, uv, faces = [], [], []
        for row in range(rows + 1):
            z = height * row / rows
            phase = offset + TAU*z/20.8 + 0.31*math.sin(z*0.119 + k*0.62)
            half = width * (0.87 + 0.13*math.sin(z*0.33 + k))
            for side in range(2):
                a = phase + (2*side-1)*half
                verts.append((r*math.cos(a), r*math.sin(a), old.LIP_Z + z))
                uv.append((side, z))
            if row:
                n = 2*row
                faces.append((n-2, n-1, n+1, n))
        ob = _mesh(f'a3_funnel_current_{k}', root, verts, faces, mat, uv)
        ob.visible_shadow = False
        A.set_seg(ob, 'color', fire, fire+0.93, lambda b: (1,1,1,_front(b,fire)), init=(1,1,1,0))
        A.set_seg(ob, 'rotation_euler', fire, end, lambda b: (0,0,-1.45*(b-fire)), init=(0,0,0))
        ob['_vis_range'] = (fire, end)
        strands.append(ob)
    return strands


def _bow(root, height, fire):
    from .. import anim as A, mat as M

    verts, faces = [], []
    for band in range(3):
        for row in range(35):
            u = row/34
            a = TAU*(band+0.78*u)/3
            r = 3.35 + 0.22*math.sin(math.pi*u)
            z = 0.95*math.sin(math.pi*u) - 0.50
            half = 0.10 * math.sin(math.pi*u)
            for dz in (-half, half):
                verts.append((r*math.cos(a), r*math.sin(a), z+dz))
            if row:
                n = len(verts)-2
                faces.append((n-2,n-1,n+1,n))
    ob = _mesh('a3_funnel_launch_bow', root, verts, faces, M.emit('a3_bow_cyan', (0.21,0.76,1.0),5.2))
    ob.visible_shadow = False
    A.set_seg(ob, 'location', fire, fire+0.93,
              lambda b: (0,0,old.LIP_Z + height*_front(b,fire)), init=(0,0,old.LIP_Z))
    ob['_vis_range'] = (fire, fire+0.93)
    return ob


def _swarm(S, root, height, fire, end):
    """随电流成束通过井道，头尾在边界缩至零。六个顶点是一颗带尾离子或扁平碎片。"""
    import bpy
    from .. import mat as M, tb

    rng = random.Random(230316)
    specs = []
    for group in range(39):
        base_z = rng.uniform(0,height)
        angle = rng.uniform(0,TAU)
        flow = rng.uniform(12,26)
        for j in range(5):
            slab = j == 0 and group % 3 == 0
            size = rng.uniform(0.18,0.43) if slab else rng.uniform(0.019,0.051)
            specs.append((base_z+rng.uniform(-1.6,1.6), angle+rng.uniform(-0.11,0.11),
                          rng.uniform(2.72,3.81), flow, size, slab, rng.uniform(0.43,1.60)))
    facets = ((0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4))
    faces = [tuple(i*6+n for n in tri) for i in range(len(specs)) for tri in facets]

    def vertices(frame):
        beat = tb.bt(frame)
        t = max(0.0, beat-fire)
        head = _front(beat,fire)*height
        points = []
        for z0, a0, radius, velocity, size, slab, length in specs:
            z = (z0 + velocity*t) % height
            a = a0+0.95*t + 0.016*z
            cs,sn = math.cos(a), math.sin(a)
            x,y,h = radius*cs,radius*sn,old.LIP_Z+z
            gate = old._smooth(z/4)*old._smooth((height-z)/6)*old._smooth((head-z)/3)
            w = size*gate
            if slab:
                tilt = math.sin(a*3)*0.83
                points.extend(((x,y,h+w*0.39),(x+w*cs,y+w*sn,h+w*tilt),
                               (x-w*sn*0.53,y+w*cs*0.53,h),(x-w*cs*1.35,y-w*sn*1.35,h-w*tilt),
                               (x+w*sn*0.71,y-w*cs*0.71,h),(x,y,h-w*0.24)))
            else:
                tail = length*gate
                points.extend(((x,y,h+w*2),(x+w,y,h),(x,y+w,h),(x-w,y,h),(x,y-w,h),
                               (x-tail*0.13*(-sn),y-tail*0.13*cs,h-tail)))
        return points

    first,last = math.floor(tb.fr(fire)),math.ceil(tb.fr(end))
    mats = [M.emit('a3_funnel_ice_grain',(0.12,0.51,1),2.9),
            M.emit('a3_funnel_indigo_grain',(0.052,0.15,0.64),1.8),
            M.pbr('a3_funnel_orbit_slate',(0.19,0.24,0.29),metal=0.45,rough=0.51),
            M.pbr('a3_funnel_orbit_chip',(0.52,0.54,0.54),rough=0.65)]
    ob = _mesh('a3_funnel_ion_school',root,vertices(first),faces,mats)
    for i, spec in enumerate(specs):
        for j in range(8):
            ob.data.polygons[8*i+j].material_index = (2+int(j==1)) if spec[5] else int(i%4==0)
    old._bake_vertices(ob,vertices,first,last)
    ob['_vis_range'] = (fire,end)
    return ob


def _wall_sweep(root, z_floor, z_top, fire, end):
    from .. import anim as A, geo
    from .s23_funnel import cam_z, B_RISE

    # 灯沿前方半圈逐步换侧；灯的窄边沿井高，宽边擦过同高的多块楼板及管道。
    lights = []
    for i,(offset, power) in enumerate(((-0.42, 4200), (0.70, 2450))):
        pivot = geo.empty(f'a3_wall_wave_{i}', parent=root)
        lamp = geo.light(f'a3_wall_graze_{i}', 'AREA', (2.65,0,0), geo.look_rot((1,0,0.18)),
                         energy=0, color=(0.055,0.35+0.11*i,1), size=5.1,size_y=0.55,
                         spread=74,shadow=False,parent=pivot)
        lamp.data.use_custom_distance = True
        lamp.data.cutoff_distance = 22

        def pos(b,i=i):
            progress = old._smooth((b-fire)/(B_RISE-fire))
            z = (2.8 + (cam_z(b)-z_floor+11.5-2.8)*progress
                 + i*8 + 4.1*math.sin(TAU*(b-fire-0.20*i)/1.75))
            return (0,0,min(z_top-z_floor-2,z))

        A.set_seg(pivot,'location',fire,end,pos,init=pos(fire))
        A.set_seg(pivot,'rotation_euler',fire,end,lambda b,o=offset: (
            0,0,math.pi/2+o+math.pi*old._smooth((b-B_RISE)/(192.7-B_RISE))
            +0.24*math.sin(TAU*(b-fire)/2.2)),init=(0,0,math.pi/2+offset))
        A.set_seg(lamp.data,'energy',fire,end,lambda b,p=power,i=i: p*old._smooth((b-fire)/0.19)
                  *(0.60+0.40*(0.5+0.5*math.cos(TAU*(b-fire-i*0.22)))**3)
                  *(0.25+0.75*old._smooth((193.05-b)/0.76)),init=0)
        lights.append(lamp)
    return lights


def build_funnel_fx(S, axis_xy, z_floor, b_charge=184.0, b_fire=184.6, z_top=188.8):
    from .. import anim as A, geo, mat as M

    end = S.b1
    height = z_top-z_floor-old.LIP_Z
    root = geo.empty('a3_funnel', (axis_xy[0],axis_xy[1],z_floor))
    root['_vis_range'] = (S.b0,end)
    beam = _currents(root,height,b_fire,end)
    bow = _bow(root,height,b_fire)
    enamel = M.pbr('a3_funnel_emitter_enamel',(0.10,0.17,0.22),metal=0.6,rough=0.26,
                   emit=(0.038,0.48,1),emit_str=0)
    ring = geo.torus('a3_funnel_lip',3.5,0.085,(0,0,old.LIP_Z),mat=enamel,seg=96,rseg=8,parent=root)
    socket = next(n for n in enamel.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
    A.set_seg(enamel.node_tree,socket.path_from_id('default_value'),b_charge,end,
              lambda b: 6.6*old.charge_level(b,b_charge,b_fire),init=0)
    base = geo.light('a3_funnel_floor_wash','POINT',(-1.55,-0.28,2.10),energy=0,
                     color=(0.06,0.46,1),radius=0.48,parent=root,shadow=False)
    base.data.use_custom_distance = True
    base.data.cutoff_distance = 11
    A.set_seg(base.data,'energy',b_charge,end,lambda b: 3000*old.charge_level(b,b_charge,b_fire),init=0)
    seeds = old.particle_specs()
    particles = old._particles(S,root,seeds,b_charge,b_fire,height+old.LIP_Z)
    particles['_vis_range'] = (b_charge,end)
    trails = old._ground_trails(root,seeds,b_charge,b_fire,end)
    swarm = _swarm(S,root,height,b_fire,end)
    lamps = _wall_sweep(root,z_floor,z_top,b_fire,end)
    return dict(root=root,beam=tuple(beam),ring=ring,base_light=base,shaft_lights=tuple(lamps),
                particles=particles,seeds=seeds,ground_trails=trails,launch_bow=bow,upper_swarm=swarm)
