"""Code-generated motion: geometry-nodes crowds and particles, beat-keyed practical lights, procedural screens.

Geometry-nodes effects read their animated controls from the LOCATION of a control empty (animate it with wyg.anim),
so no modifier-socket data paths are involved.

    dust(...)          motes drifting in a box (one object)
    panel_field(...)   a wall/floor of panels that ripples: ctrl.location = (phase, amplitude, idle)
    burst(...)         sparks / embers / debris / grains: ballistic points, ctrl.location.x = time in beats
    pulse_mat(...)     emission material whose strength is keyed to a list of beats
    blink_mat(...)     many tiny LEDs blinking from one shader
    bars_mat(...)      monitor bar-graph shader, level keyed in beats
    shaft(...)         additive light-shaft cone
    cable(...)         sagging cable between two points
"""
import math
import bmesh
import bpy
from mathutils import Vector
from . import geo, anim as A, ease as E, tb
from . import mat as M

_N = [0]


def _uid(p):
    _N[0] += 1
    return f'{p}{_N[0]}'


# ----------------------------------------------------------------------------- tiny geometry-nodes builder
class GN:
    def __init__(self, name):
        self.ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        self.ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        self.N = self.ng.nodes
        self.out = self.N.new('NodeGroupOutput')

    def node(self, typ, _props=None, **inputs):
        nd = self.N.new(typ)
        for k, v in (_props or {}).items():
            setattr(nd, k, v)
        for k, v in inputs.items():
            self.put(nd.inputs[k.replace('_', ' ') if k.replace('_', ' ') in nd.inputs else k], v)
        return nd

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.ng.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.N.new('ShaderNodeMath')
        nd.operation = op
        nd.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        nd = self.N.new('ShaderNodeVectorMath')
        nd.operation = op
        self.put(nd.inputs[0], a)
        if b is not None:
            self.put(nd.inputs[1], b)
        if scale is not None:
            self.put(nd.inputs['Scale'], scale)
        return nd.outputs['Value'] if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else nd.outputs['Vector']

    def comb(self, x=0.0, y=0.0, z=0.0):
        nd = self.N.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            self.put(nd.inputs[i], v)
        return nd.outputs[0]

    def sep(self, v):
        nd = self.N.new('ShaderNodeSeparateXYZ')
        self.put(nd.inputs[0], v)
        return nd.outputs

    def rand(self, lo, hi, seed=0, vec=False, idsock=None):
        nd = self.N.new('FunctionNodeRandomValue')
        nd.data_type = 'FLOAT_VECTOR' if vec else 'FLOAT'
        want = 'VECTOR' if vec else 'VALUE'
        socks = [s for s in nd.inputs if s.enabled and s.type == want]
        self.put(socks[0], lo)
        self.put(socks[1], hi)
        nd.inputs['Seed'].default_value = seed
        if idsock is not None:
            self.put(nd.inputs['ID'], idsock)
        return [s for s in nd.outputs if s.enabled][0]

    def ctrl(self, ob):
        nd = self.N.new('GeometryNodeObjectInfo')
        nd.transform_space = 'ORIGINAL'
        nd.inputs['Object'].default_value = ob
        return self.sep(nd.outputs['Location'])

    def obj_geo(self, ob):
        nd = self.N.new('GeometryNodeObjectInfo')
        nd.transform_space = 'ORIGINAL'
        nd.inputs['Object'].default_value = ob
        nd.inputs['As Instance'].default_value = True
        return nd.outputs['Geometry']

    def seconds(self):
        return self.N.new('GeometryNodeInputSceneTime').outputs['Seconds']

    def finish(self, geom, material=None):
        if material is not None:
            sm = self.node('GeometryNodeSetMaterial', Geometry=geom)
            sm.inputs['Material'].default_value = material
            geom = sm.outputs[0]
        self.ng.links.new(geom, self.out.inputs[0])
        return self.ng


def _host(name, ng, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name)
    ob = geo.obj(name, me, loc, rot, 1, parent)
    md = ob.modifiers.new('fx', 'NODES')
    md.node_group = ng
    return ob


def _proto(name, kind='ico', size=1.0, mat=None):
    """hidden prototype mesh for instancing (never rendered itself)"""
    bm = bmesh.new()
    if kind == 'ico':
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)
    elif kind == 'cube':
        bmesh.ops.create_cube(bm, size=size)
    elif kind == 'quad':
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 0.5)
    elif kind == 'shard':
        bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=size, radius2=0.0, depth=size * 3)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, mat=mat)
    ob.hide_render = True
    ob.hide_viewport = True
    ob['_always'] = 1
    return ob


# ----------------------------------------------------------------------------- dust
def dust_mat(name='fx_dust', color=(1.0, 0.96, 0.9), emit=0.6):
    return M.pbr(name, base=color, rough=1.0, spec=0.0, emit=color, emit_str=emit)


def dust(name, size, n=600, loc=(0, 0, 0), parent=None, radius=0.006, mat=None, drift=(0.0, 0.0, 0.02), swirl=0.15,
         seed=1, vis=None):
    """n motes inside a box of `size` centred on loc, slowly swirling and drifting (wrapping inside the box)"""
    g = GN(_uid('GN_dust'))
    pts = g.node('GeometryNodePoints', Count=n)
    idx = g.N.new('GeometryNodeInputIndex').outputs[0]
    half = Vector(size) * 0.5
    p0 = g.rand(tuple(-half), tuple(half), seed, vec=True, idsock=idx)
    t = g.seconds()
    # drift, wrapped into the box:  p = mod(p0 + drift*t + half, size) - half
    mv = g.vmath('SCALE', tuple(drift), scale=t)
    wr = g.N.new('ShaderNodeVectorMath')
    wr.operation = 'WRAP'
    g.put(wr.inputs[0], g.vmath('ADD', p0, mv))
    wr.inputs[1].default_value = tuple(half)
    wr.inputs[2].default_value = tuple(-half)
    nz = g.N.new('ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 0.35
    nz.inputs['Detail'].default_value = 1.0
    g.put(nz.inputs['Vector'], p0)
    g.put(nz.inputs['W'], g.math('MULTIPLY', t, 0.12))
    sw = g.vmath('SCALE', g.vmath('SUBTRACT', nz.outputs['Color'], (0.5, 0.5, 0.5)), scale=swirl * 2)
    sp = g.node('GeometryNodeSetPosition', Geometry=pts.outputs[0], Position=g.vmath('ADD', wr.outputs['Vector'], sw))
    proto = _proto(_uid('dust_p'), 'ico', 1.0)
    iop = g.node('GeometryNodeInstanceOnPoints', Points=sp.outputs[0], Instance=g.obj_geo(proto))
    g.put(iop.inputs['Scale'], g.vmath('SCALE', (1, 1, 1), scale=g.rand(radius * 0.4, radius * 1.6, seed + 3, idsock=idx)))
    ob = _host(name, g.finish(iop.outputs[0], mat or dust_mat()), loc, parent=parent)
    ob.visible_shadow = False
    if vis is not None:
        ob['_vis_range'] = vis
    return ob


# ----------------------------------------------------------------------------- rippling panel field
def panel_field(name, nx, ny, tile=1.0, gap=0.04, depth=0.08, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, mat=None,
                origin=(0.0, 0.0), wavelength=4.0, radial=True, direction=(1.0, 0.0), tilt=0.25, bevel=0.012, arm_mat=None,
                seed=1, vis=None, tile_y=None, inner=0.0):
    """nx*ny panels in the local XY plane facing +Z; each rides out along +Z on a travelling wave.
    Returns (object, ctrl). Animate ctrl.location: x = phase (one unit = the ripple travels one wavelength),
    y = amplitude in metres, z = idle amplitude (slow random breathing)."""
    ty = tile if tile_y is None else tile_y
    ctrl = geo.empty(name + '_ctrl')
    ctrl['_always'] = 1
    ctrl['_noparent'] = 1        # its LOCATION is data read in world space: it must not inherit the set transform
    pm = bmesh.new()
    bmesh.ops.create_cube(pm, size=1.0)
    for v in pm.verts:
        v.co = Vector((v.co.x * (tile - gap), v.co.y * (ty - gap), v.co.z * depth))
    if arm_mat is not None or True:
        # a short piston behind every panel (seen when a panel rides out)
        r = bmesh.ops.create_cone(pm, cap_ends=True, segments=8, radius1=min(tile, ty) * 0.09, radius2=min(tile, ty) * 0.09, depth=1.6)
        for v in r['verts']:
            v.co.z -= 0.8 + depth / 2
    me = bpy.data.meshes.new(name + '_p')
    pm.to_mesh(me)
    pm.free()
    proto = geo.obj(name + '_proto', me, mat=mat)
    if bevel > 0:
        geo.bevel(proto, bevel, 2, angle=40)
    proto.hide_render = True
    proto.hide_viewport = True
    proto['_always'] = 1
    g = GN(_uid('GN_panels'))
    grid = g.node('GeometryNodeMeshGrid')
    grid.inputs['Size X'].default_value = (nx - 1) * tile
    grid.inputs['Size Y'].default_value = (ny - 1) * ty
    grid.inputs['Vertices X'].default_value = nx
    grid.inputs['Vertices Y'].default_value = ny
    pos = g.N.new('GeometryNodeInputPosition').outputs[0]
    px, py, pz = g.sep(pos)
    cx, cy, cz = g.ctrl(ctrl)
    if radial:
        d = g.vmath('LENGTH', g.vmath('SUBTRACT', pos, (origin[0], origin[1], 0.0)))
    else:
        dn = Vector((direction[0], direction[1], 0)).normalized()
        d = g.vmath('DOT_PRODUCT', g.vmath('SUBTRACT', pos, (origin[0], origin[1], 0.0)), tuple(dn))
    u = g.math('SUBTRACT', cx, g.math('DIVIDE', d, wavelength))
    s = g.math('SINE', g.math('MULTIPLY', u, 2 * math.pi))
    w = g.math('MULTIPLY', g.math('MAXIMUM', s, 0.0), g.math('MAXIMUM', s, 0.0))
    idx = g.N.new('GeometryNodeInputIndex').outputs[0]
    rnd = g.rand(0.55, 1.0, seed, idsock=idx)
    nz = g.N.new('ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 0.6 / tile
    nz.inputs['Detail'].default_value = 0.0
    g.put(nz.inputs['Vector'], pos)
    g.put(nz.inputs['W'], g.math('MULTIPLY', g.seconds(), 0.35))
    idle = g.math('MULTIPLY', g.math('SUBTRACT', nz.outputs[0], 0.35, clamp=False), cz)
    mask = None
    if inner > 0:                                   # keep a calm disc of radius `inner` round the origin
        mask = g.math('DIVIDE', g.math('SUBTRACT', d, inner), wavelength * 0.5, clamp=True)
        w = g.math('MULTIPLY', w, mask)
        idle = g.math('MULTIPLY', idle, g.math('GREATER_THAN', d, inner))
    z = g.math('ADD', g.math('MULTIPLY', g.math('MULTIPLY', w, rnd), cy), g.math('MAXIMUM', idle, 0.0))
    sp = g.node('GeometryNodeSetPosition', Geometry=grid.outputs['Mesh'], Offset=g.comb(0.0, 0.0, z))
    m2p = g.node('GeometryNodeMeshToPoints', Mesh=sp.outputs[0])
    iop = g.node('GeometryNodeInstanceOnPoints', Points=m2p.outputs[0], Instance=g.obj_geo(proto))
    # tilt with the slope of the wave (cos term), random axis mix
    c = g.math('MULTIPLY', g.math('COSINE', g.math('MULTIPLY', u, 2 * math.pi)), g.math('MULTIPLY', cy, tilt))
    if mask is not None:
        c = g.math('MULTIPLY', c, mask)
    rx = g.math('MULTIPLY', c, g.rand(-1.0, 1.0, seed + 5, idsock=idx))
    ry = g.math('MULTIPLY', c, g.rand(-1.0, 1.0, seed + 9, idsock=idx))
    g.put(iop.inputs['Rotation'], g.comb(rx, ry, 0.0))
    ob = _host(name, g.finish(iop.outputs[0]), loc, rot, parent)
    if vis is not None:
        ob['_vis_range'] = vis
    return ob, ctrl


def ripple(ctrl, events, b0, b1, amp=0.3, travel=0.9, hold=1.2, idle=0.0):
    """key a panel_field control: every event beat launches one ripple (phase +1 over `travel` beats);
    amplitude swells on each event and decays over `hold` beats."""
    ev = sorted(events)

    def fn(b):
        ph = sum(E.out_cubic(E.prog(b, e, e + travel)) for e in ev if e <= b)
        am = max([amp * E.pulse(b, e, 0.06, hold) for e in ev if e <= b] + [0.0])
        return (ph, am, idle)
    A.set_seg(ctrl, 'location', b0, b1, fn, init=(0.0, 0.0, idle))


# ----------------------------------------------------------------------------- ballistic bursts
def burst(name, n=60, loc=(0, 0, 0), parent=None, b=0.0, life=1.5, speed=4.0, spread=1.0, direction=(0, 0, 1), gravity=9.0,
          drag=1.2, size=0.02, kind='ico', mat=None, loop=False, b_end=None, seed=1, vis=None, box=(0, 0, 0), spin=6.0,
          beats_per_sec=tb.FPS / tb.FPB):
    """n particles thrown from `loc` (+- box/2) at beat b. Units: metres and SECONDS for speed/gravity; life in beats.
    loop=True: a continuous fountain between b and b_end (each particle restarts every `life` beats)."""
    ctrl = geo.empty(name + '_ctrl')
    ctrl['_always'] = 1
    ctrl['_noparent'] = 1        # its LOCATION is data read in world space: it must not inherit the set transform
    end = b_end if b_end is not None else b + life
    A.set_seg(ctrl, 'location', b - 0.05, end + (life if loop else 0.0) + 0.1,
              lambda x: (x - b, 1.0 if (x <= end or not loop) else max(0.0, 1.0 - (x - end) / life), 0.0), init=(-1.0, 0.0, 0.0))
    g = GN(_uid('GN_burst'))
    pts = g.node('GeometryNodePoints', Count=n)
    idx = g.N.new('GeometryNodeInputIndex').outputs[0]
    cx, cy, cz = g.ctrl(ctrl)
    r1 = g.rand(0.0, 1.0, seed + 1, idsock=idx)
    if loop:
        tb_ = g.math('MODULO', g.math('ADD', cx, g.math('MULTIPLY', r1, life)), life)     # beats since this particle's birth
        born = g.math('GREATER_THAN', g.math('SUBTRACT', cx, tb_), -0.001)                  # its birth is after the start
        alive = g.math('MULTIPLY', born, g.math('GREATER_THAN', cy, r1))                    # stop respawning at the end
    else:
        tb_ = cx
        alive = g.math('MULTIPLY', g.math('GREATER_THAN', cx, 0.0), g.math('LESS_THAN', cx, life))
    ts = g.math('DIVIDE', tb_, beats_per_sec)                                               # seconds
    dn = Vector(direction).normalized()
    v0 = g.vmath('ADD', g.rand((-spread, -spread, -spread), (spread, spread, spread), seed + 2, vec=True, idsock=idx),
                 tuple(dn * 1.0))
    v0 = g.vmath('SCALE', v0, scale=g.math('MULTIPLY', g.rand(0.45, 1.0, seed + 3, idsock=idx), speed))
    # drag: x = v0 * (1 - exp(-k t)) / k ; gravity: -g t^2 / 2 (reduced by drag heuristically)
    k = max(1e-3, drag)
    f = g.math('DIVIDE', g.math('SUBTRACT', 1.0, g.math('EXPONENT', g.math('MULTIPLY', ts, -k))), k)
    fall = g.math('MULTIPLY', g.math('MULTIPLY', ts, ts), -0.5 * gravity)
    p = g.vmath('ADD', g.vmath('SCALE', v0, scale=f), g.comb(0.0, 0.0, fall))
    if any(box):
        hb = Vector(box) * 0.5
        p = g.vmath('ADD', p, g.rand(tuple(-hb), tuple(hb), seed + 4, vec=True, idsock=idx))
    sp = g.node('GeometryNodeSetPosition', Geometry=pts.outputs[0], Position=p)
    proto = _proto(_uid('burst_p'), kind, 1.0)
    iop = g.node('GeometryNodeInstanceOnPoints', Points=sp.outputs[0], Instance=g.obj_geo(proto))
    fade = g.math('SUBTRACT', 1.0, g.math('POWER', g.math('DIVIDE', tb_, life, clamp=True), 2.0))
    sc = g.math('MULTIPLY', g.math('MULTIPLY', fade, alive), g.rand(size * 0.4, size * 1.3, seed + 5, idsock=idx))
    g.put(iop.inputs['Scale'], g.vmath('SCALE', (1, 1, 1), scale=sc))
    rot = g.vmath('SCALE', g.rand((-1, -1, -1), (1, 1, 1), seed + 6, vec=True, idsock=idx), scale=g.math('MULTIPLY', ts, spin))
    g.put(iop.inputs['Rotation'], rot)
    ob = _host(name, g.finish(iop.outputs[0], mat or M.emit('fx_spark', M.ORANGE_HOT, 40.0)), loc, parent=parent)
    ob.visible_shadow = False
    ob['_vis_range'] = vis if vis is not None else (b - 0.2, end + life + 0.3)
    ctrl['_vis_range'] = ob['_vis_range']
    return ob


# ----------------------------------------------------------------------------- beat-keyed practicals
def key_emit(m, b0, b1, fn, node='EM', sock='Strength'):
    """key an emission strength of material m with fn(beat)"""
    A.set_seg(m.node_tree, M.socket_path(node, sock), b0, b1, fn)


def pulse_mat(name, color, base=1.0, peak=20.0, beats=(), decay=0.5, b0=0.0, b1=1.0, attack=0.03):
    """emission material: `base`, jumping to `peak` on every beat in `beats` and decaying"""
    m = M.emit(name, color, base)
    bs = sorted(beats)

    def fn(b):
        v = 0.0
        for x in bs:
            if x > b:
                break
            if b - x < decay * 3:
                v = max(v, E.pulse(b, x, attack, decay))
        return base + (peak - base) * v
    key_emit(m, b0, b1, fn)
    return m


def _time_node(nt, name='T'):
    """Value node holding the beat number (2-key linear ramp on the node tree)"""
    n = nt.nodes.new('ShaderNodeValue')
    n.name = name
    ad = nt.animation_data or nt.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f'{nt.name}_T')
    fc = ad.action.fcurve_ensure_for_datablock(nt, f'nodes["{name}"].outputs[0].default_value')
    kp = fc.keyframe_points
    kp.add(2)
    kp.foreach_set('co', [0.0, tb.bt(0), float(tb.N_FRAMES), tb.bt(tb.N_FRAMES)])
    kp.foreach_set('interpolation', [1, 1])
    fc.update()
    return n.outputs[0]


def blink_mat(name, colors=((1, 0.25, 0.1), (0.2, 1, 0.3), (1, 0.7, 0.1)), cell=0.05, rate=2.0, duty=0.5, strength=8.0,
              off=0.02):
    """a field of tiny LEDs from one shader: object-space cells, each with its own colour, rate and phase.
    Apply to any mesh; the LEDs are the cells of size `cell` (m)."""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 1.0 / cell
    Lk(tc.outputs['Object'], sc.inputs[0])
    fl = N.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'
    Lk(sc.outputs['Vector'], fl.inputs[0])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    Lk(fl.outputs['Vector'], wn.inputs['Vector'])
    rgb = N.new('ShaderNodeSeparateColor')
    Lk(wn.outputs['Color'], rgb.inputs[0])
    T = _time_node(nt)

    def mth(op, a, b, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]
    ph = mth('FRACT', mth('ADD', mth('MULTIPLY', T, mth('MULTIPLY', mth('ADD', rgb.outputs[0], 0.25), rate)), rgb.outputs[1]), 0.0)
    on = mth('LESS_THAN', ph, duty)
    # round dot inside the cell
    fr = N.new('ShaderNodeVectorMath'); fr.operation = 'FRACTION'
    Lk(sc.outputs['Vector'], fr.inputs[0])
    dv = N.new('ShaderNodeVectorMath'); dv.operation = 'SUBTRACT'; dv.inputs[1].default_value = (0.5, 0.5, 0.5)
    Lk(fr.outputs['Vector'], dv.inputs[0])
    ab = N.new('ShaderNodeVectorMath'); ab.operation = 'ABSOLUTE'
    Lk(dv.outputs['Vector'], ab.inputs[0])
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(ab.outputs['Vector'], sp.inputs[0])
    # a face lies in one plane: its normal axis has |frac-0.5| arbitrary, so take the two smallest -> use sum minus max
    mx = mth('MAXIMUM', mth('MAXIMUM', sp.outputs[0], sp.outputs[1]), sp.outputs[2])
    mn = mth('MINIMUM', mth('MINIMUM', sp.outputs[0], sp.outputs[1]), sp.outputs[2])
    mid = mth('SUBTRACT', mth('SUBTRACT', mth('ADD', mth('ADD', sp.outputs[0], sp.outputs[1]), sp.outputs[2]), mx), mn)
    dot = mth('LESS_THAN', mid, 0.28)
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    for i, c in enumerate(colors):
        e = els[i] if i < len(els) else els.new(i / len(colors))
        e.position = i / len(colors)
        e.color = (c[0], c[1], c[2], 1)
    Lk(rgb.outputs[2], ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.name = 'EM'
    Lk(ramp.outputs['Color'], em.inputs['Color'])
    Lk(mth('ADD', mth('MULTIPLY', mth('MULTIPLY', on, dot), strength), off), em.inputs['Strength'])
    Lk(em.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def bars_mat(name, color=(1.0, 0.65, 0.19), nbars=24, strength=6.0, bg=0.03, step_rate=4.0):
    """monitor bar graph on UVs: random bar heights re-rolled `step_rate` times per beat, scaled by nodes['LVL'] (key it)"""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['UV'], sp.inputs[0])
    T = _time_node(nt)
    lvl = N.new('ShaderNodeValue'); lvl.name = 'LVL'; lvl.outputs[0].default_value = 0.5

    def mth(op, a, b, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]
    bi = mth('FLOOR', mth('MULTIPLY', sp.outputs[0], nbars), 0.0)
    st = mth('FLOOR', mth('MULTIPLY', T, step_rate), 0.0)
    cmb = N.new('ShaderNodeCombineXYZ')
    Lk(bi, cmb.inputs[0]); Lk(st, cmb.inputs[1])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'
    Lk(cmb.outputs[0], wn.inputs['Vector'])
    h = mth('ADD', mth('MULTIPLY', mth('MULTIPLY', wn.outputs[0], lvl.outputs[0]), 0.9), 0.04)
    inbar = mth('LESS_THAN', sp.outputs[1], h)
    gapx = mth('LESS_THAN', mth('FRACT', mth('MULTIPLY', sp.outputs[0], nbars), 0.0), 0.72)
    seg = mth('LESS_THAN', mth('FRACT', mth('MULTIPLY', sp.outputs[1], 18.0), 0.0), 0.7)
    on = mth('MULTIPLY', mth('MULTIPLY', inbar, gapx), seg)
    em = N.new('ShaderNodeEmission'); em.name = 'EM'
    em.inputs['Color'].default_value = (color[0], color[1], color[2], 1)
    Lk(mth('ADD', mth('MULTIPLY', on, strength), bg), em.inputs['Strength'])
    Lk(em.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def key_level(m, b0, b1, fn, node='LVL'):
    A.set_seg(m.node_tree, f'nodes["{node}"].outputs[0].default_value', b0, b1, fn)


# ----------------------------------------------------------------------------- shafts, cables, small kit
def shaft_mat(name, color=(1, 1, 1), strength=1.0):
    """additive cone of light: bright at the apex and on the axis, fading out along the length (UV.y) and at the rim"""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['UV'], sp.inputs[0])
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    one = N.new('ShaderNodeMath'); one.operation = 'SUBTRACT'; one.inputs[0].default_value = 1.0
    Lk(lw.outputs['Facing'], one.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
    Lk(one.outputs[0], pw.inputs[0])
    fall = N.new('ShaderNodeMath'); fall.operation = 'POWER'; fall.inputs[1].default_value = 1.6
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; inv.use_clamp = True
    Lk(sp.outputs[1], inv.inputs[1]); Lk(inv.outputs[0], fall.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.55
    Lk(nz.outputs[0], mr.inputs['Value'])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    Lk(pw.outputs[0], mu.inputs[0]); Lk(fall.outputs[0], mu.inputs[1])
    mu2 = N.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'
    Lk(mu.outputs[0], mu2.inputs[0]); Lk(mr.outputs['Result'], mu2.inputs[1])
    em = N.new('ShaderNodeEmission'); em.name = 'EM'
    em.inputs['Color'].default_value = (color[0], color[1], color[2], 1)
    em.inputs['Strength'].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent')
    add = N.new('ShaderNodeAddShader')
    mx = N.new('ShaderNodeMixShader')
    Lk(mu2.outputs[0], mx.inputs[0])
    blk = N.new('ShaderNodeEmission'); blk.inputs['Strength'].default_value = 0.0
    Lk(blk.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2])
    Lk(tr.outputs[0], add.inputs[0]); Lk(mx.outputs[0], add.inputs[1])
    Lk(add.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    M._CACHE[name] = m
    return m


def shaft(name, apex, target, r0=0.05, r1=1.0, mat=None, color=(1, 1, 1), strength=1.0, parent=None, seg=32):
    """cone of light from `apex` to `target` (radius r0 -> r1). UV.y runs 0 at the apex to 1 at the far end."""
    a, t = Vector(apex), Vector(target)
    ln = (t - a).length
    bm = bmesh.new()
    top = [bm.verts.new((r0 * math.cos(2 * math.pi * i / seg), r0 * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    bot = [bm.verts.new((r1 * math.cos(2 * math.pi * i / seg), r1 * math.sin(2 * math.pi * i / seg), -ln)) for i in range(seg)]
    uvl = bm.loops.layers.uv.new('UVMap')
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((top[i], bot[i], bot[j], top[j]))
        for lp, vv in zip(f.loops, (0.0, 1.0, 1.0, 0.0)):
            lp[uvl].uv = (i / seg, vv)
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, a, geo.look_rot(t - a), 1, parent, mat or shaft_mat(f'shaft_{name}', color, strength))
    ob.visible_shadow = False
    return ob


def cable(name, p0, p1, sag=0.5, radius=0.02, mat=None, parent=None, n=14):
    a, b = Vector(p0), Vector(p1)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    return geo.curve_tube(name, pts, radius, mat=mat or M.pbr('fx_cable', (0.012, 0.012, 0.014), 0.55), parent=parent, res=8)


def rail_lights(name, p0, p1, n, size=0.05, mat=None, parent=None):
    """n small emissive boxes in a row from p0 to p1 (one mesh)"""
    a, b = Vector(p0), Vector(p1)
    bm = bmesh.new()
    for i in range(n):
        c = a.lerp(b, i / max(1, n - 1))
        r = bmesh.ops.create_cube(bm, size=size)
        for v in r['verts']:
            v.co += c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return geo.obj(name, me, mat=mat, parent=parent)


# ----------------------------------------------------------------------------- streams of small objects
def cube_mesh(name, size=1.0, body=None, glow=None):
    """a cube with a glowing disc on every face, as ONE mesh (slot 0 body, slot 1 glow) to be shared by many objects"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    h = size * 0.503
    for ax in range(3):
        for sgn in (-1, 1):
            vs = []
            for i in range(14):
                a = 2 * math.pi * i / 14
                u, v = 0.27 * size * math.cos(a), 0.27 * size * math.sin(a)
                co = [0.0, 0.0, 0.0]
                co[ax] = sgn * h
                co[(ax + 1) % 3] = u
                co[(ax + 2) % 3] = v * sgn
                vs.append(bm.verts.new(co))
            f = bm.faces.new(vs)
            f.material_index = 1
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(body or M.pbr('fx_cube_body', (0.6, 0.6, 0.58), rough=0.45))
    me.materials.append(glow or M.emit('fx_cube_glow', M.BLUE_HOT, 6.0))
    return me


def stream(name, pts, n, b0, b1, speed, mesh, parent=None, spin=0.6, phase=0.0, scale=1.0, jitter=0.0, seed=1, fixed_rot=None):
    """n objects sharing `mesh` ride the polyline `pts` (wrapping round) at `speed` metres per beat"""
    import random
    rnd = random.Random(seed)
    P_ = [Vector(p) for p in pts]
    seg = [(P_[i + 1] - P_[i]).length for i in range(len(P_) - 1)]
    cum = [0.0]
    for s in seg:
        cum.append(cum[-1] + s)
    total = cum[-1]

    def at(s):
        s = s % total
        for i in range(len(seg)):
            if s <= cum[i + 1]:
                return P_[i].lerp(P_[i + 1], (s - cum[i]) / max(1e-9, seg[i]))
        return P_[-1]
    out = []
    for i in range(n):
        off = (i / n + phase) * total + rnd.uniform(-jitter, jitter)
        ax = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        ob = geo.obj(f'{name}_{i}', mesh, scale=scale, parent=parent)
        A.set_seg(ob, 'location', b0, b1, lambda b, off=off: tuple(at(off + speed * (b - b0))), init=tuple(at(off)))
        if fixed_rot is not None:
            ob.rotation_euler = fixed_rot
        else:
            A.set_seg(ob, 'rotation_euler', b0, b1, lambda b, ax=ax, i=i: tuple(ax * (spin * (b - b0) + i)), init=(0, 0, 0))
        out.append(ob)
    return out


def smoke_wisp(name, origin, height=0.55, strands=3, parent=None, seed=0, shade=(0.62, 0.6, 0.58), opacity=0.32):
    """v10 (G2, the user: "the candle's smoke does not match - find a good smoke effect"): a candle's smoke as it really
    rises - a thread straight up from the flame tip (laminar), then waving, curling and widening as it breaks up, fading
    out. Geometry nodes: a few lines from the tip, pushed sideways by 4D noise that runs with the scene time and grows with
    height, swept with a widening tube; a soft see-through grey that thins out upward and at the tube's edges. (No free
    CC0 candle-smoke VDB was found - JangaFX's CC0 set has none, the candle pack sold on Superhive is paid - and EEVEE's
    froxel volumes blur a smoke thread a few millimetres wide into a smear; a lit ribbon keeps it crisp.)"""
    ng = bpy.data.node_groups.new(f'{name}_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links.new

    def mth(op, a, b=None, c=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]

    def zpos():
        pos = N.new('GeometryNodeInputPosition')
        sp = N.new('ShaderNodeSeparateXYZ')
        Lk(pos.outputs[0], sp.inputs[0])
        return pos, sp
    go = N.new('NodeGroupOutput')
    tm = N.new('GeometryNodeInputSceneTime')
    join = N.new('GeometryNodeJoinGeometry')
    for k in range(strands):
        ln = N.new('GeometryNodeMeshLine')
        ln.inputs['Count'].default_value = 120
        ln.inputs['Offset'].default_value = (0, 0, height / 120)
        pos, sp = zpos()
        h = mth('DIVIDE', sp.outputs['Z'], height)                         # 0 at the tip .. 1 at the top
        # the noise is sampled at (x, y, z - rise * t): its pattern travels up with the smoke (~4 cm/s)
        rise = N.new('ShaderNodeCombineXYZ')
        Lk(mth('MULTIPLY', tm.outputs['Seconds'], -0.04), rise.inputs['Z'])
        add = N.new('ShaderNodeVectorMath')
        add.operation = 'ADD'
        Lk(pos.outputs[0], add.inputs[0])
        Lk(rise.outputs[0], add.inputs[1])
        nz = N.new('ShaderNodeTexNoise')
        nz.noise_dimensions = '4D'
        nz.inputs['Scale'].default_value = 3.6 + 0.9 * k
        nz.inputs['Detail'].default_value = 3.0
        nz.inputs['Roughness'].default_value = 0.55
        Lk(add.outputs[0], nz.inputs['Vector'])
        Lk(mth('ADD', mth('MULTIPLY', tm.outputs['Seconds'], 0.09), 11.3 * (k + seed)), nz.inputs['W'])        # round 2 (H19): was 0.35 - the curls churned like a small tornado
        cen = N.new('ShaderNodeVectorMath')
        cen.operation = 'SUBTRACT'
        Lk(nz.outputs['Color'], cen.inputs[0])
        cen.inputs[1].default_value = (0.5, 0.5, 0.5)
        flat = N.new('ShaderNodeVectorMath')
        flat.operation = 'MULTIPLY'
        Lk(cen.outputs[0], flat.inputs[0])
        flat.inputs[1].default_value = (1.0, 1.0, 0.25)
        amp = mth('MULTIPLY', mth('POWER', h, 1.9), 0.085 + 0.02 * k)         # straight at the tip, curling higher up
        sc = N.new('ShaderNodeVectorMath')
        sc.operation = 'SCALE'
        Lk(flat.outputs[0], sc.inputs[0])
        Lk(amp, sc.inputs['Scale'])
        setp = N.new('GeometryNodeSetPosition')
        Lk(ln.outputs[0], setp.inputs['Geometry'])
        Lk(sc.outputs[0], setp.inputs['Offset'])
        cv = N.new('GeometryNodeMeshToCurve')
        Lk(setp.outputs[0], cv.inputs['Mesh'])
        rad = N.new('GeometryNodeSetCurveRadius')
        Lk(cv.outputs[0], rad.inputs['Curve'])
        _, sp2 = zpos()
        Lk(mth('MULTIPLY_ADD', mth('POWER', mth('DIVIDE', sp2.outputs['Z'], height), 1.3), 0.018 + 0.004 * k, 0.0012), rad.inputs['Radius'])
        prof = N.new('GeometryNodeCurvePrimitiveCircle')
        prof.inputs['Resolution'].default_value = 8
        prof.inputs['Radius'].default_value = 1.0
        c2m = N.new('GeometryNodeCurveToMesh')
        Lk(rad.outputs[0], c2m.inputs['Curve'])
        Lk(prof.outputs[0], c2m.inputs['Profile Curve'])
        if 'Scale' in c2m.inputs:              # Blender 5: the profile is not scaled by the curve radius on its own
            Lk(N.new('GeometryNodeInputRadius').outputs[0], c2m.inputs['Scale'])
        # height along the thread for the shader (0..1)
        st = N.new('GeometryNodeStoreNamedAttribute')
        st.data_type = 'FLOAT'
        st.domain = 'POINT'
        st.inputs['Name'].default_value = 'h'
        _, sp3 = zpos()
        Lk(c2m.outputs[0], st.inputs['Geometry'])
        Lk(mth('DIVIDE', sp3.outputs['Z'], height), st.inputs['Value'])
        tr = N.new('GeometryNodeTransform')
        Lk(st.outputs[0], tr.inputs['Geometry'])
        tr.inputs['Translation'].default_value = ((k - (strands - 1) / 2) * 0.0015, 0.0008 * k, 0.0)
        Lk(tr.outputs[0], join.inputs[0])
    smat = N.new('GeometryNodeSetMaterial')
    Lk(join.outputs[0], smat.inputs['Geometry'])
    smat.inputs['Material'].default_value = _smoke_mat(f'{name}_m', shade, opacity)
    Lk(smat.outputs[0], go.inputs[0])
    me = bpy.data.meshes.new(name)
    ob = geo.obj(name, me, origin, (0, 0, 0), 1, parent)
    md = ob.modifiers.new('wisp', 'NODES')
    md.node_group = ng
    ob.visible_shadow = False
    return ob


def _smoke_mat(name, shade, opacity):
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'h'
    # thin just above the flame, densest a few cm up, fading to nothing at the top
    rmp = N.new('ShaderNodeMapRange')
    rmp.interpolation_type = 'SMOOTHSTEP'
    rmp.inputs['From Min'].default_value = 0.0
    rmp.inputs['From Max'].default_value = 0.08
    Lk(at.outputs['Fac'], rmp.inputs['Value'])
    fade = N.new('ShaderNodeMapRange')
    fade.interpolation_type = 'SMOOTHSTEP'
    fade.inputs['From Min'].default_value = 0.35
    fade.inputs['From Max'].default_value = 1.0
    fade.inputs['To Min'].default_value = 1.0
    fade.inputs['To Max'].default_value = 0.0
    Lk(at.outputs['Fac'], fade.inputs['Value'])
    lw = N.new('ShaderNodeLayerWeight')                 # soft edges: thinner where the tube is seen edge-on
    lw.inputs['Blend'].default_value = 0.5
    edge = N.new('ShaderNodeMath')
    edge.operation = 'POWER'
    edge.inputs[1].default_value = 1.5
    Lk(lw.outputs['Facing'], edge.inputs[0])
    inv = N.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    Lk(edge.outputs[0], inv.inputs[1])
    a = N.new('ShaderNodeMath')
    a.operation = 'MULTIPLY'
    Lk(rmp.outputs['Result'], a.inputs[0])
    Lk(fade.outputs['Result'], a.inputs[1])
    a2 = N.new('ShaderNodeMath')
    a2.operation = 'MULTIPLY'
    Lk(a.outputs[0], a2.inputs[0])
    Lk(inv.outputs[0], a2.inputs[1])
    a3 = N.new('ShaderNodeMath')
    a3.operation = 'MULTIPLY'
    a3.inputs[1].default_value = opacity
    Lk(a2.outputs[0], a3.inputs[0])
    df = N.new('ShaderNodeBsdfDiffuse')
    df.inputs['Color'].default_value = tuple(shade) + (1,)
    tl = N.new('ShaderNodeBsdfTranslucent')
    tl.inputs['Color'].default_value = tuple(shade) + (1,)
    lit = N.new('ShaderNodeAddShader')
    Lk(df.outputs[0], lit.inputs[0])
    Lk(tl.outputs[0], lit.inputs[1])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    Lk(a3.outputs[0], mx.inputs['Fac'])
    Lk(tr.outputs[0], mx.inputs[1])
    Lk(lit.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    M._CACHE[name] = m
    return m
