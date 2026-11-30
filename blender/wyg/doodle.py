"""Hand-drawn doodles in the world (Rattmann's crayon / chalk on the walls).

Textures come from scripts/doodle_gen.py (assets/doodles/<motif>.png, manifest.json):
R = draw-order time, G = crayon coverage, three "boil" variants stacked vertically.

    DD.place('heart', loc, rot, size=0.4, b=37.5, dur=0.75, color=DD.RED)
    DD.tally(7, loc, rot, size=0.3, beats=[...])

The plane lies in its local XY plane and faces +Z (use geo.axes_rot / geo.face_rot for `rot`).
Per-object properties (read by the shader): draw 0..1 (drawn on in stroke order), erase 0..1 (rubbed out in the same
order), boil (ramps with time; the shader picks one of the 3 variants every 3 frames), glow, col.
"""
from wyg_paths import ASSETS, ROOT
import json
import math
import os
import bpy
from . import geo, anim as A, ease as E, tb
from . import mat as M


DIR = os.path.join(ASSETS, 'doodles')
MAN = json.load(open(os.path.join(DIR, 'manifest.json')))

CHALK = (0.86, 0.85, 0.80)
RED = M.srgb('#E8432E')
ORANGE = M.srgb('#F08A24')
YELLOW = M.srgb('#F2C230')
BLUE = M.srgb('#3FA7F5')
PINK = M.srgb('#F070A0')
GREEN = M.srgb('#7BC950')
GRAPHITE = (0.05, 0.05, 0.055)
_N = [0]


def _material(motif):
    name = f'doodle_{motif}'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    img = bpy.data.images.load(os.path.join(DIR, MAN[motif]['file']), check_existing=True)
    img.colorspace_settings.name = 'Non-Color'

    def attr(nm):
        a = N.new('ShaderNodeAttribute')
        a.attribute_type = 'OBJECT'
        a.attribute_name = nm
        return a

    def math_(op, a=None, b=None, clamp=False):
        n = N.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['UV'], sep.inputs[0])
    var = math_('MODULO', math_('FLOOR', attr('boil').outputs['Fac']), 3.0)
    v = math_('DIVIDE', math_('ADD', sep.outputs['Y'], var), 3.0)
    cmb = N.new('ShaderNodeCombineXYZ')
    Lk(sep.outputs['X'], cmb.inputs['X'])
    Lk(v, cmb.inputs['Y'])
    tex = N.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Linear'
    tex.extension = 'EXTEND'
    Lk(cmb.outputs[0], tex.inputs['Vector'])
    rgb = N.new('ShaderNodeSeparateColor')
    Lk(tex.outputs['Color'], rgb.inputs[0])
    t, cov = rgb.outputs[0], rgb.outputs[1]
    shown = math_('MULTIPLY', math_('SUBTRACT', math_('MULTIPLY', attr('draw').outputs['Fac'], 1.04), t), 40.0, clamp=True)
    kept = math_('MULTIPLY', math_('SUBTRACT', math_('ADD', t, 0.02), math_('MULTIPLY', attr('erase').outputs['Fac'], 1.06)), 40.0, clamp=True)
    dens = math_('MULTIPLY', cov, attr('density').outputs['Fac'], clamp=True)
    alpha = math_('MULTIPLY', math_('MULTIPLY', dens, shown), kept)
    col = attr('col')
    p = N.new('ShaderNodeBsdfPrincipled')
    p.inputs['Roughness'].default_value = 0.92
    p.inputs['Specular IOR Level'].default_value = 0.1
    Lk(col.outputs['Color'], p.inputs['Base Color'])
    Lk(col.outputs['Color'], p.inputs['Emission Color'])
    Lk(attr('glow').outputs['Fac'], p.inputs['Emission Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    Lk(alpha, mx.inputs[0])
    Lk(tr.outputs[0], mx.inputs[1])
    Lk(p.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'
    M._CACHE[name] = m
    return m


def _ramp(ob, path, v0, v1):
    """two-key linear f-curve over the whole film"""
    ad = ob.animation_data or ob.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f'{ob.name}_act')
    fc = ad.action.fcurve_ensure_for_datablock(ob, path)
    kp = fc.keyframe_points
    kp.add(2)
    kp.foreach_set('co', [0.0, v0, float(tb.N_FRAMES), v1])
    kp.foreach_set('interpolation', [1, 1])
    fc.update()


def place(motif, loc=(0, 0, 0), rot=(0, 0, 0), size=0.5, b=0.0, dur=1.0, color=CHALK, parent=None, glow=0.35,
          width=None, erase=None, vis=None, lift=0.004, name=None, ease=None, density=1.3):
    """one doodle. size = height (m) unless width is given. Drawn on over [b, b+dur]; erase=(b0, b1) rubs it out."""
    info = MAN[motif]
    asp = info['aspect']
    h = size if width is None else width / asp
    w = h * asp
    _N[0] += 1
    ob = geo.plane(name or f'dd_{motif}_{_N[0]}', w, h, loc=loc, rot=rot, mat=_material(motif), parent=parent)
    for vtx in ob.data.vertices:
        vtx.co.z = lift
    ob['draw'] = 0.0
    ob['erase'] = 0.0
    ob['glow'] = float(glow)
    ob['density'] = float(density)
    ob['col'] = [float(c) for c in color[:3]]
    ph = (_N[0] * 7) % 3
    ob['boil'] = float(ph)
    _ramp(ob, '["boil"]', float(ph), float(ph) + tb.N_FRAMES / 3.0)
    ob.visible_shadow = False
    ez = ease or (lambda t: t)
    if dur <= 0:
        ob['draw'] = 1.0
    else:
        A.set_seg(ob, '["draw"]', b, b + dur, lambda x, b=b, dur=dur: ez(E.prog(x, b, b + dur)), init=0.0)
    if erase is not None:
        e0, e1 = erase
        A.set_seg(ob, '["erase"]', e0, e1, lambda x: E.prog(x, e0, e1), init=0.0)
    if vis is not None:
        ob['_vis_range'] = vis
    return ob


def tally(n, loc, x_axis, y_axis, size=0.3, beats=None, color=CHALK, parent=None, glow=0.35, dur=0.3, gap=0.42):
    """n tally strokes in groups of five, growing along x_axis (world/parent vectors); beats[i] = when stroke i is drawn"""
    from mathutils import Vector, Matrix
    X, Y = Vector(x_axis).normalized(), Vector(y_axis).normalized()
    out = []
    x = 0.0
    for i in range(n):
        b = beats[i] if beats is not None and i < len(beats) else 0.0
        d = dur if beats is not None else 0.0
        if i % 5 == 4:
            # the slash across the four before it
            c = Vector(loc) + X * (x - gap * size * 2.5) + Y * (0.02 * size)
            ang = math.radians(-62)
            rx = X * math.cos(ang) + Y * math.sin(ang)
            ry = Y * math.cos(ang) - X * math.sin(ang)
            out.append(place('tally1', c, geo.axes_rot(rx, ry), size * 1.45, b, d, color, parent, glow, lift=0.006))
            x += gap * size * 1.2
        else:
            c = Vector(loc) + X * x + Y * (0.03 * size * ((i * 5) % 3 - 1))
            out.append(place('tally1', c, geo.axes_rot(X, Y), size, b, d, color, parent, glow))
            x += gap * size
    return out
