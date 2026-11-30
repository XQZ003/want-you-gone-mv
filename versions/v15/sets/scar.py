"""v15 (V10, GPT-G3): the companion cube's old wound - the same scar on the vigil's cube (s17) and on the cube the shed
throws back out (s27), so the field's cube is recognisably THE cube.

One gouge and two fine scratches run diagonally across a top corner bracket and over the edge between the +Y face and
the top (see CORNER). The paint is scraped back to dark metal with pale chipped edges. burnt=True (s27) adds a
dull grey bloom of soot around it. Built in the cube root's own coordinates (the root empty, cube spanning +-size/2),
on copies of the cube's materials made here, so nothing else in the film that shares the game's cube changes.
"""
import bpy
from mathutils import Vector

# the corner (local signs): both shots look at the cube's +Y face (s17 turns its cube 180 degrees for it - all six faces
# carry the heart) and s27 also sees its top; local +X is on the left of the frame in both
CORNER = (1, 1, 1)
# (offset along the slab normal in units of half the size, width in metres, strength)
LINES = ((0.0, 0.012, 1.0), (0.05, 0.003, 0.8), (-0.04, 0.0025, 0.6))


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        setattr(n, k, v)
    return n


def _math(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _smooth_step(nt, x, lo, hi, flip=False):
    """0 at lo, 1 at hi (smoothstep); flip: 1 at lo, 0 at hi"""
    m = nt.nodes.new('ShaderNodeMapRange')
    m.interpolation_type = 'SMOOTHSTEP'
    m.inputs['From Min'].default_value, m.inputs['From Max'].default_value = lo, hi
    m.inputs['To Min'].default_value, m.inputs['To Max'].default_value = (1.0, 0.0) if flip else (0.0, 1.0)
    nt.links.new(x, m.inputs['Value'])
    return m.outputs['Result']


def _mask(nt, root, size):
    h = size / 2
    sx, sy, sz = CORNER
    p0 = Vector((sx * (h - 0.12 * size / 0.66), sy * h, sz * h))       # on the edge between the +Y face and the top, over a bracket
    n = Vector((-sx * 0.7, sy * 0.35, sz * 0.65)).normalized()        # slab normal: a diagonal down the face, back over the top
    tc = _node(nt, 'ShaderNodeTexCoord')
    tc.object = root
    co = tc.outputs['Object']
    nz = _node(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 90.0
    nz.inputs['Detail'].default_value = 6.0
    nt.links.new(co, nz.inputs['Vector'])
    jag = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.006)
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    nt.links.new(co, dot.inputs[0])
    dot.inputs[1].default_value = tuple(n)
    d = _math(nt, 'ADD', _math(nt, 'SUBTRACT', dot.outputs['Value'], p0.dot(n)), jag)
    dist = nt.nodes.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    nt.links.new(co, dist.inputs[0])
    dist.inputs[1].default_value = tuple(p0)
    reach = _smooth_step(nt, dist.outputs['Value'], 0.07 * size / 0.66, 0.115 * size / 0.66, flip=True)
    core, rim = None, None
    for off, w, k in LINES:
        a = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', d, off * h))
        c = _math(nt, 'MULTIPLY', _smooth_step(nt, a, 0.5 * w, w, flip=True), k)
        r = _math(nt, 'MULTIPLY', _smooth_step(nt, a, w, 1.8 * w, flip=True), k)
        core = c if core is None else _math(nt, 'MAXIMUM', core, c)
        rim = r if rim is None else _math(nt, 'MAXIMUM', rim, r)
    core = _math(nt, 'MULTIPLY', core, reach)
    rim = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', rim, core), reach)       # the chipped edge only
    blot = _node(nt, 'ShaderNodeTexNoise')
    blot.inputs['Scale'].default_value = 14.0
    blot.inputs['Detail'].default_value = 4.0
    nt.links.new(co, blot.inputs['Vector'])
    soot = _math(nt, 'MULTIPLY', _smooth_step(nt, dist.outputs['Value'], 0.05 * size / 0.66, 0.2 * size / 0.66, flip=True),
                 _smooth_step(nt, blot.outputs['Fac'], 0.32, 0.58))
    return core, rim, soot


def _mix(nt, a, b, fac, kind='RGBA'):
    """a Mix node of `kind`; its sockets are picked by name AND type (their order differs between Blender versions)"""
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = kind
    m.blend_type = 'MIX'
    st = 'RGBA' if kind == 'RGBA' else 'VALUE'
    pick = lambda socks, name: next(s for s in socks if s.name == name and s.type == st)
    nt.links.new(fac, next(s for s in m.inputs if s.name == 'Factor' and s.type == 'VALUE'))
    for name, v in (('A', a), ('B', b)):
        sock = pick(m.inputs, name)
        if isinstance(v, (tuple, list, float, int)):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return pick(m.outputs, 'Result')


def apply(root, size, burnt=False):
    """put the scar on every material of the meshes under `root` (copies, one set per cube)"""
    done = {}
    for ob in root.children_recursive:
        if ob.type != 'MESH':
            continue
        ob.data = ob.data.copy()
        # the game's cube links its material to the OBJECT slot (the mesh's own list is not rendered - which is also why
        # p2.soot never showed on it); work on the slots, whichever way they link
        for slot in ob.material_slots:
            m = slot.material
            if m is None or not m.use_nodes:
                continue
            if m.name not in done:
                m2 = m.copy()
                m2.name = m.name + '_scar'
                nt = m2.node_tree
                bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bs is not None:
                    core, rim, soot = _mask(nt, root, size)
                    for sock, gouge, chip, ash in (('Base Color', (0.07, 0.068, 0.066, 1), (0.78, 0.77, 0.74, 1), (0.16, 0.155, 0.15, 1)),
                                                   ('Roughness', 0.55, 0.3, 0.9), ('Metallic', 0.85, 0.2, 0.0)):
                        inp = bs.inputs[sock]
                        kind = 'RGBA' if sock == 'Base Color' else 'FLOAT'
                        src = inp.links[0].from_socket if inp.links else (tuple(inp.default_value) if kind == 'RGBA' else inp.default_value)
                        v = src
                        if burnt:
                            v = _mix(nt, v, ash, _math(nt, 'MULTIPLY', soot, 0.85), kind)
                        v = _mix(nt, v, chip, rim, kind)
                        v = _mix(nt, v, gouge, core, kind)
                        nt.links.new(v, inp)
                done[m.name] = m2
            slot.material = done[m.name]
    return root
