"""Material factory. Colors are linear RGB. Materials are cached by name."""
from wyg_paths import ASSETS
import os
import bpy

_CACHE = {}


import os as _os
ART = _os.environ.get('WYG_ART', '1') != '0'        # v11: on by default (the user approved the samples); WYG_ART=0 gives v10 r3

def srgb(h):
    """'#rrggbb' -> linear (r,g,b)"""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# palette (linear)
BLUE = srgb('#1F8BFF')      # portal blue
BLUE_HOT = srgb('#6FC3FF')
ORANGE = srgb('#FF7A12')    # portal orange
ORANGE_HOT = srgb('#FFB35C')
GLADOS = srgb('#FFC21A')    # optic yellow
RED = srgb('#FF2A1F')
PINK = srgb('#FF5FA8')
GREEN = srgb('#7CFF3A')     # neurotoxin
AMBER = srgb('#FFA630')
# v11 (K1): orange and amber belong to people and memory (her eye, the cube, Caroline, the terminal's type, the pictograms,
# 1961, the wheat, Chell's portals). Neon that was orange only as decoration uses DECOR, which is cold white in the art pass.
COLD_NEON = (0.78, 0.9, 1.0)
WHITE = (1, 1, 1)


def _new(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    return m, nt, out


def _rgba(c):
    return (c[0], c[1], c[2], 1.0) if len(c) == 3 else tuple(c)


def pbr(name, base=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, spec=0.5, coat=0.0, coat_rough=0.05,
        emit=None, emit_str=0.0, alpha=1.0, transmission=0.0, ior=1.45, sheen=0.0, noise_rough=0.0,
        noise_scale=40.0, noise_color=0.0, bump=0.0, bump_scale=120.0, aniso=0.0):
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = _rgba(base)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = spec
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = coat_rough
    p.inputs['Transmission Weight'].default_value = transmission
    p.inputs['IOR'].default_value = ior
    p.inputs['Sheen Weight'].default_value = sheen
    p.inputs['Anisotropic'].default_value = aniso
    if emit is not None:
        p.inputs['Emission Color'].default_value = _rgba(emit)
        p.inputs['Emission Strength'].default_value = emit_str
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if transmission > 0:
        m.use_raytrace_refraction = True
    nt.links.new(p.outputs[0], out.inputs['Surface'])
    if noise_rough > 0 or noise_color > 0 or bump > 0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = noise_scale
        nz.inputs['Detail'].default_value = 6
        nz.inputs['Roughness'].default_value = 0.55
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        if noise_rough > 0:
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['To Min'].default_value = max(0.0, rough - noise_rough)
            mr.inputs['To Max'].default_value = min(1.0, rough + noise_rough)
            nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
            nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
        if noise_color > 0:
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = noise_color
            mix.inputs[6].default_value = _rgba(base)
            cr = nt.nodes.new('ShaderNodeValToRGB')
            cr.color_ramp.elements[0].position = 0.3
            cr.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1)
            cr.color_ramp.elements[1].position = 0.7
            cr.color_ramp.elements[1].color = (1, 1, 1, 1)
            nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'] if 'Fac' in cr.inputs else cr.inputs[0])
            nt.links.new(cr.outputs['Color'], mix.inputs[7])
            nt.links.new(mix.outputs[2], p.inputs['Base Color'])
        if bump > 0:
            nz2 = nt.nodes.new('ShaderNodeTexNoise')
            nz2.inputs['Scale'].default_value = bump_scale
            nz2.inputs['Detail'].default_value = 4
            nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
            bp = nt.nodes.new('ShaderNodeBump')
            bp.inputs['Strength'].default_value = bump
            bp.inputs['Distance'].default_value = 0.002
            nt.links.new(nz2.outputs['Fac'], bp.inputs['Height'])
            nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    _CACHE[name] = m
    return m


def emit(name, color, strength=5.0, alpha=1.0):
    """pure emission; 'Strength' keyable via node 'EM'"""
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    e = nt.nodes.new('ShaderNodeEmission')
    e.name = 'EM'
    e.inputs['Color'].default_value = _rgba(color)
    e.inputs['Strength'].default_value = strength
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        mx.name = 'MIX'
        mx.inputs['Factor'].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(e.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        m.surface_render_method = 'BLENDED'
    else:
        nt.links.new(e.outputs[0], out.inputs['Surface'])
    _CACHE[name] = m
    return m


def emit_fade(name, color, strength=5.0):
    """emission mixed with transparency; animate nodes['MIX'].inputs[0] (0=invisible,1=full)"""
    if name in _CACHE:
        return _CACHE[name]
    m = emit(name, color, strength, alpha=0.999)
    return m


def panel_white(name='panel_white'):
    return pbr(name, base=(0.78, 0.78, 0.76), rough=0.55, noise_rough=0.12, noise_scale=25, noise_color=0.5,
               bump=0.15, bump_scale=300)


def black_metal(name='black_metal'):
    return pbr(name, base=(0.018, 0.019, 0.021), rough=0.38, metal=0.75, noise_rough=0.1, noise_scale=60,
               bump=0.05, bump_scale=500)


def glossy_white(name='glossy_white'):
    return pbr(name, base=(0.85, 0.85, 0.84), rough=0.22, coat=0.6, coat_rough=0.08)


def glass(name='glass', tint=(0.9, 0.95, 1.0), rough=0.02, ior=1.45):
    return pbr(name, base=tint, rough=rough, transmission=1.0, ior=ior, spec=0.5)


def glass_coat(name='glass_coat', tint=(1, 1, 1), rough=0.03, blend=0.18):
    """transparent shell with fresnel reflections only (no refraction): predictable 'lens glass'.
    v8 (G5, the user: "the glass turned black"): the reflection is ADDED on top of the see-through layer, weighted by the
    fresnel term. v3-v7 mixed it in instead, so at grazing angles the glass showed the reflection of an almost black
    world and covered whatever was behind it (dark bands on the bell jar, the vault pods, the lift tubes)."""
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = _rgba(tint)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy') if 'ShaderNodeBsdfGlossy' in dir(bpy.types) else nt.nodes.new('ShaderNodeBsdfAnisotropic')
    gl.inputs['Roughness'].default_value = rough
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = blend
    nt.links.new(lw.outputs['Fresnel'], gl.inputs['Color'])
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(gl.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    _CACHE[name] = m
    return m


def portal_rim(name, color, hot):
    """swirling portal edge: noise-driven emission from color->hot; W animatable at nodes['NZ'].inputs['W']"""
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.name = 'NZ'
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 6.0
    nz.inputs['Detail'].default_value = 5.0
    nz.inputs['Distortion'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.35
    cr.color_ramp.elements[0].color = _rgba(color)
    cr.color_ramp.elements[1].position = 0.7
    cr.color_ramp.elements[1].color = _rgba(hot)
    nt.links.new(nz.outputs['Fac'], cr.inputs[0])
    e = nt.nodes.new('ShaderNodeEmission')
    e.name = 'EM'
    e.inputs['Strength'].default_value = 12.0
    nt.links.new(cr.outputs['Color'], e.inputs['Color'])
    nt.links.new(e.outputs[0], out.inputs['Surface'])
    _CACHE[name] = m
    return m


def volume(name, color=(1, 1, 1), density=0.02, aniso=0.3):
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    v = nt.nodes.new('ShaderNodeVolumePrincipled')
    v.name = 'VOL'
    v.inputs['Color'].default_value = _rgba(color)
    v.inputs['Density'].default_value = density
    v.inputs['Anisotropy'].default_value = aniso
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    _CACHE[name] = m
    return m


def socket_path(node, sock):
    """data path (on node_tree) for animating a node input"""
    return f'nodes["{node}"].inputs["{sock}"].default_value'


def reset():
    _CACHE.clear()


_WALL_DIR = os.path.join(ASSETS, 'portal2', 'textures',
                         'walls')
# (texture, panels per repeat, linear mean colour) - measured on the extracted PNGs
_WALL_TEX = {'white': ('white_wall_tile003c', 2, (0.7561, 0.7858, 0.7408)), 'ruin': ('white_wall_tile003e', 2, (0.6788, 0.6828, 0.6101)),
             'black': ('black_wall_metal_002a', 4, (0.0495, 0.052, 0.0506))}
_WALL_SKIP = {'vault_a', 'vault_b', 'vault_c', 'room_shell', 'car_floor', 'hall_panel', 'iris_panel', 'shaft_panel', 'plat_deck',
              'opera_riser'}


def _wall_tex(name, base):
    """v9: which Portal 2 panel texture (if any) goes on panel_grid material `name`"""
    if name in _WALL_SKIP:
        return None
    lum = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2]
    kind = 'ruin' if name.startswith('ruin_white') else ('white' if lum > 0.45 else ('black' if lum < 0.15 else None))
    if kind is None:
        return None
    tex, n_, mean = _WALL_TEX[kind]
    f = os.path.join(_WALL_DIR, tex, 'basecolor.png')
    if not os.path.isfile(f):
        return None
    return bpy.data.images.load(f, check_existing=True), n_, mean


def panel_grid(name, tile=2.0, seam=0.025, base=(0.8, 0.8, 0.78), seam_col=(0.04, 0.04, 0.045), rough=0.5,
               metal=0.0, vary=0.12, emit=None, emit_str=0.0, coat=0.0):
    """Aperture panels as a shader: object-space grid lines, ignoring the axis along the face normal.
    Each panel gets a slight random brightness."""
    if name in _CACHE:
        return _CACHE[name]
    m, nt, out = _new(name)
    N = nt.nodes
    Lk = nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sc = N.new('ShaderNodeVectorMath')
    sc.operation = 'SCALE'
    sc.inputs['Scale'].default_value = 1.0 / tile
    Lk(tc.outputs['Object'], sc.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ')
    Lk(sc.outputs['Vector'], sep.inputs[0])
    nab = N.new('ShaderNodeVectorMath')
    nab.operation = 'ABSOLUTE'
    Lk(tc.outputs['Normal'], nab.inputs[0])
    nsep = N.new('ShaderNodeSeparateXYZ')
    Lk(nab.outputs['Vector'], nsep.inputs[0])
    ds = []
    for ax in range(3):
        pp = N.new('ShaderNodeMath')
        pp.operation = 'PINGPONG'
        pp.inputs[1].default_value = 0.5
        Lk(sep.outputs[ax], pp.inputs[0])
        ma = N.new('ShaderNodeMath')
        ma.operation = 'MULTIPLY_ADD'
        ma.inputs[1].default_value = 10.0
        Lk(nsep.outputs[ax], ma.inputs[0])
        Lk(pp.outputs[0], ma.inputs[2])
        ds.append(ma)
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MINIMUM'
    Lk(ds[0].outputs[0], m1.inputs[0]); Lk(ds[1].outputs[0], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MINIMUM'
    Lk(m1.outputs[0], m2.inputs[0]); Lk(ds[2].outputs[0], m2.inputs[1])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = seam / tile * 0.6
    mr.inputs['From Max'].default_value = seam / tile * 1.4
    Lk(m2.outputs[0], mr.inputs['Value'])     # 0 on seams, 1 on panels
    # per-panel random brightness
    fl = N.new('ShaderNodeVectorMath'); fl.operation = 'FLOOR'
    Lk(sc.outputs['Vector'], fl.inputs[0])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    Lk(fl.outputs['Vector'], wn.inputs['Vector'])
    vr = N.new('ShaderNodeMapRange')
    vr.inputs['To Min'].default_value = 1.0 - vary
    vr.inputs['To Max'].default_value = 1.0
    Lk(wn.outputs[0], vr.inputs['Value'])
    mulc = N.new('ShaderNodeMix'); mulc.data_type = 'RGBA'; mulc.blend_type = 'MULTIPLY'
    mulc.inputs['Factor'].default_value = 1.0
    mulc.inputs[6].default_value = _rgba(base)
    Lk(vr.outputs['Result'], mulc.inputs[7])
    # v9 (the user: "lift the materials - use free assets"): Portal 2's own panel textures (white tiles / black metal,
    # extracted from the user's copy, assets/portal2/textures/walls) printed over the panels in object space, one texture
    # repeat = n panels so its seams fall on ours; scaled per channel to keep each set's chosen colour
    wt = _wall_tex(name, base)
    if wt is not None:
        img, n_, mean = wt
        sc2 = N.new('ShaderNodeVectorMath'); sc2.operation = 'SCALE'
        sc2.inputs['Scale'].default_value = 1.0 / (tile * n_)
        Lk(tc.outputs['Object'], sc2.inputs[0])
        ti = N.new('ShaderNodeTexImage'); ti.image = img; ti.projection = 'BOX'; ti.projection_blend = 0.15
        ti.interpolation = 'Cubic'
        Lk(sc2.outputs['Vector'], ti.inputs['Vector'])
        gain = N.new('ShaderNodeMix'); gain.data_type = 'RGBA'; gain.blend_type = 'MULTIPLY'
        gain.inputs['Factor'].default_value = 1.0
        Lk(ti.outputs['Color'], gain.inputs[6])
        gain.inputs[7].default_value = _rgba(tuple(b_ / max(1e-4, m_) for b_, m_ in zip(base, mean)))
        mulc2 = N.new('ShaderNodeMix'); mulc2.data_type = 'RGBA'; mulc2.blend_type = 'MULTIPLY'
        mulc2.inputs['Factor'].default_value = 1.0
        Lk(gain.outputs[2], mulc2.inputs[6])
        Lk(vr.outputs['Result'], mulc2.inputs[7])
        mulc = mulc2
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    Lk(mr.outputs['Result'], mix.inputs['Factor'])
    mix.inputs[6].default_value = _rgba(seam_col)
    Lk(mulc.outputs[2], mix.inputs[7])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(mix.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    if emit is not None:
        p.inputs['Emission Color'].default_value = _rgba(emit)
        p.inputs['Emission Strength'].default_value = emit_str
    if ART:
        # v11 sample (plan 6: "the materials are too new and too flat"): every panel wall ages - grime gathered along the
        # seams, large stains, runs down the wall, and a roughness that follows the dirt (clean panels glint, dirty ones do not)
        band = N.new('ShaderNodeMapRange'); band.interpolation_type = 'SMOOTHSTEP'
        band.inputs['From Min'].default_value = 0.0; band.inputs['From Max'].default_value = 0.11
        band.inputs['To Min'].default_value = 1.0; band.inputs['To Max'].default_value = 0.0
        Lk(m2.outputs[0], band.inputs['Value'])
        big = N.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.55; big.inputs['Detail'].default_value = 6.0
        big.inputs['Roughness'].default_value = 0.62
        Lk(tc.outputs['Object'], big.inputs['Vector'])
        fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 14.0; fine.inputs['Detail'].default_value = 4.0
        Lk(tc.outputs['Object'], fine.inputs['Vector'])
        sm = N.new('ShaderNodeMapping'); sm.inputs['Scale'].default_value = (5.0, 5.0, 0.35)
        Lk(tc.outputs['Object'], sm.inputs['Vector'])
        run = N.new('ShaderNodeTexNoise'); run.inputs['Scale'].default_value = 1.0; run.inputs['Detail'].default_value = 3.0
        Lk(sm.outputs['Vector'], run.inputs['Vector'])

        def mth(op, a_, b_):
            nd = N.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = True
            for i_, v_ in enumerate((a_, b_)):
                if isinstance(v_, (int, float)):
                    nd.inputs[i_].default_value = float(v_)
                else:
                    Lk(v_, nd.inputs[i_])
            return nd.outputs[0]
        seam_d = mth('MULTIPLY', band.outputs['Result'], mth('ADD', fine.outputs['Fac'], 0.25))
        stain = mth('MULTIPLY', mth('SUBTRACT', big.outputs['Fac'], 0.52), 2.6)
        runs = mth('MULTIPLY', mth('SUBTRACT', run.outputs['Fac'], 0.58), 1.6)
        dirt = mth('ADD', mth('MULTIPLY', seam_d, 0.6), mth('ADD', mth('MULTIPLY', stain, 0.55), mth('MULTIPLY', runs, 0.35)))
        dcol = N.new('ShaderNodeMix'); dcol.data_type = 'RGBA'; dcol.blend_type = 'MULTIPLY'
        Lk(dirt, dcol.inputs['Factor'])
        Lk(mix.outputs[2], dcol.inputs[6]); dcol.inputs[7].default_value = (0.42, 0.37, 0.31, 1.0)
        Lk(dcol.outputs[2], p.inputs['Base Color'])
        rgh = N.new('ShaderNodeMath'); rgh.operation = 'MULTIPLY_ADD'; rgh.use_clamp = True
        rgh.inputs[1].default_value = 0.38; rgh.inputs[2].default_value = max(0.05, rough - 0.08)
        Lk(dirt, rgh.inputs[0])
        Lk(rgh.outputs[0], p.inputs['Roughness'])
        bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.12; bmp.inputs['Distance'].default_value = 0.01
        Lk(fine.outputs['Fac'], bmp.inputs['Height']); Lk(bmp.outputs['Normal'], p.inputs['Normal'])
    Lk(p.outputs[0], out.inputs['Surface'])
    _CACHE[name] = m
    return m

DECOR = COLD_NEON if ART else ORANGE
