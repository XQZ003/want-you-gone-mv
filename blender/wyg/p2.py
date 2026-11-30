"""v9: Portal 2's own models, imported with SourceIO from the user's own copy of the game into assets/portal2/*.blend
(records/codex_v9/assets/REPORT_ASSETS.md). Valve content: used locally for this non-commercial fan video only, never
distributed on its own.

copy(name, ...) puts a copy of one model (armature + skinned mesh, or a plain mesh) under a new empty in the current set;
mesh and armature data are shared between copies, poses are per copy. When a .blend is missing, available() is False and
the callers fall back to their procedural props."""
from wyg_paths import ASSETS
import os
import bpy
from . import geo

ROOT = os.path.join(ASSETS, 'portal2')
_LIB = {}


def path(name):
    # 'portal1/cake' etc.: a model from another game's folder under assets/ (v10: Portal's own cake)
    if '/' in name:
        return os.path.join(os.path.dirname(ROOT), f'{name}.blend')
    return os.path.join(ROOT, f'{name}.blend')


def available(name):
    return os.path.isfile(path(name))


def _load(name):
    """the model's template objects (not in any scene) and its actions, loaded once per build"""
    if name in _LIB:
        return _LIB[name]
    with bpy.data.libraries.load(path(name), link=False) as (src, dst):
        dst.objects = list(src.objects)
        dst.actions = list(src.actions)
    obs = [o for o in dst.objects if o is not None]
    arm = next((o for o in obs if o.type == 'ARMATURE'), None)
    meshes = [o for o in obs if o.type == 'MESH']
    # the attachment empties SourceIO creates (muzzles, eyes, sparks...) are not needed
    for o in obs:
        if o.type not in ('ARMATURE', 'MESH'):
            bpy.data.objects.remove(o)
    acts = {a.name.split('.')[0]: a for a in dst.actions if a is not None}
    base = arm.animation_data.action if arm is not None and arm.animation_data else None
    for m in meshes:
        for mat in m.data.materials:
            _hq_textures(mat)
    _LIB[name] = {'arm': arm, 'meshes': meshes, 'actions': acts, 'base': base}
    return _LIB[name]


# v10 (G13/G15, the user: "make the game's textures high quality"): records/codex_v10/a7 - colour maps 4x with
# Real-ESRGAN (x4plus), normal maps Lanczos-resized and renormalised; anything over 4096 px pre-shrunk to *_4k.png
HQ = [os.path.join(os.path.dirname(ROOT), g, 'textures_hq') for g in ('portal2', 'portal1')]
_HQ_INDEX = {}


def _hq_file(img_name):
    if not _HQ_INDEX:
        for hq in HQ:
            for d in os.listdir(hq) if os.path.isdir(hq) else []:
                for f in os.listdir(os.path.join(hq, d)) if os.path.isdir(os.path.join(hq, d)) else []:
                    _HQ_INDEX.setdefault(f.lower(), os.path.join(hq, d, f))
    base = os.path.splitext(img_name)[0].lower()
    for suffix in ('_x4_4k.png', '_x4.png', '_up_4k.png', '_up.png'):
        p = _HQ_INDEX.get(base + suffix)
        if p:
            return p
    return None


def _hq_textures(mat):
    if mat is None or not mat.use_nodes or mat.get('_hq'):
        return
    for nd in mat.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image is not None:
            p = _hq_file(nd.image.name)
            if p:
                img = bpy.data.images.load(p, check_existing=True)
                img.colorspace_settings.name = nd.image.colorspace_settings.name
                img.alpha_mode = nd.image.alpha_mode
                nd.image = img
    mat['_hq'] = True


def copy(name, inst, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=1.0, action=None):
    """a copy of model `name` under a new empty `inst`; returns (root, armature copy or None, [mesh copies]).
    action: name of one of the model's actions to pose it with (default: the one it was saved with)."""
    lib = _load(name)
    root = geo.empty(inst, loc, rot, parent, scale=scale)
    arm = None
    if lib['arm'] is not None:
        arm = lib['arm'].copy()
        arm.name = f'{inst}_arm'
        arm['_always'] = True       # never renders; its action is the game's, shared by every copy - no visibility keys in it
        geo.link(arm)
        arm.parent = root
        arm.matrix_parent_inverse.identity()
        arm.location, arm.rotation_euler, arm.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        act = lib['actions'].get(action) if action else lib['base']
        if arm.animation_data is None:
            arm.animation_data_create()
        arm.animation_data.action = act
        if act is not None and hasattr(arm.animation_data, 'action_slot') and act.slots:
            arm.animation_data.action_slot = act.slots[0]
    meshes = []
    for t in lib['meshes']:
        m = t.copy()
        m.name = f'{inst}_{len(meshes)}'
        geo.link(m)
        m.parent = arm if arm is not None else root
        m.matrix_parent_inverse.identity()
        m.location, m.rotation_euler, m.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        for md in m.modifiers:
            if md.type == 'ARMATURE':
                md.object = arm
        meshes.append(m)
    return root, arm, meshes


def soot(mesh_obs, tag, amount=0.55, scale=2.6):
    """give the copies their own materials with soot in patches multiplied over the base colour (a singed prop)"""
    done = {}
    for ob in mesh_obs:
        ob.data = ob.data.copy()
        for i, m in enumerate(ob.data.materials):
            if m is None:
                continue
            if m.name not in done:
                m2 = m.copy()
                m2.name = f'{m.name}_{tag}'
                nt = m2.node_tree
                p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if p is not None:
                    tc = nt.nodes.new('ShaderNodeTexCoord')
                    nz = nt.nodes.new('ShaderNodeTexNoise')
                    nz.inputs['Scale'].default_value = scale
                    nz.inputs['Detail'].default_value = 9
                    nz.inputs['Roughness'].default_value = 0.66
                    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
                    cr = nt.nodes.new('ShaderNodeValToRGB')
                    el = cr.color_ramp.elements
                    el[0].position = 0.28 + 0.25 * amount
                    el[0].color = (0.03, 0.025, 0.022, 1)
                    el[1].position = el[0].position + 0.14
                    el[1].color = (1, 1, 1, 1)
                    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
                    mx = nt.nodes.new('ShaderNodeMix')
                    mx.data_type = 'RGBA'
                    mx.blend_type = 'MULTIPLY'
                    mx.inputs['Factor'].default_value = 1.0
                    bc = p.inputs['Base Color']
                    if bc.links:
                        nt.links.new(bc.links[0].from_socket, mx.inputs[6])
                    else:
                        mx.inputs[6].default_value = bc.default_value
                    nt.links.new(cr.outputs['Color'], mx.inputs[7])
                    nt.links.new(mx.outputs[2], bc)
                done[m.name] = m2
            ob.data.materials[i] = done[m.name]
