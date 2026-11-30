"""3D kinetic typography.

Each letter = pivot empty (at glyph center) + child FONT object. Advances are measured inside
Blender (maxx(c+'H') - maxx('H')) and cached in memory per font. Per-letter fades/glows use
object custom properties ('alpha', 'glow') read by shared materials through Attribute nodes.
"""
from wyg_paths import ASSETS, ROOT
import json
import os
import bpy
from mathutils import Vector
from . import geo, mat as M


FONTS = os.path.join(ASSETS, 'fonts')
_CACHE_FILE = os.path.join(ROOT, 'blender', 'font_metrics.json')
_metrics = None
_fonts = {}


def _load_metrics():
    global _metrics
    if _metrics is None:
        with open(_CACHE_FILE, encoding='utf-8') as cache:
            _metrics = json.load(cache)
    return _metrics



class Font:
    def __init__(self, fname):
        self.name = fname
        self.path = os.path.join(FONTS, fname) if not os.path.isabs(fname) else fname
        self.bfont = bpy.data.fonts.load(self.path, check_existing=True)
        m = _load_metrics()
        self.m = m.setdefault(fname, {})
        if '__cap' not in self.m:
            self._measure_many('H')
            self.m['__cap'] = self._bbox('H')[3]
            self.m['__xh'] = self._bbox('x')[3]
        self.cap = self.m['__cap']
        self.xh = self.m['__xh']

    def _bbox(self, s):
        sc = bpy.context.scene
        cu = bpy.data.curves.new('_m', 'FONT')
        cu.body = s
        cu.font = self.bfont
        cu.size = 1.0
        ob = bpy.data.objects.new('_m', cu)
        sc.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        if len(me.vertices):
            xs = [v.co.x for v in me.vertices]
            ys = [v.co.y for v in me.vertices]
            r = (min(xs), max(xs), min(ys), max(ys))
        else:
            r = (0, 0, 0, 0)
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        return r

    def _measure_many(self, chars):
        need = [c for c in set(chars) if c not in self.m]
        if not need:
            return
        if 'H' not in self.m:
            self.m['__Hmax'] = self._bbox('H')[1]
        hmax = self.m.get('__Hmax') or self._bbox('H')[1]
        self.m['__Hmax'] = hmax
        for c in need:
            self.m[c] = self._bbox(c + 'H')[1] - hmax

    def adv(self, c):
        if c not in self.m:
            self._measure_many(c)
        return self.m[c]

    def width(self, s, tracking=0.0):
        self._measure_many(s)
        return sum(self.adv(c) for c in s) + tracking * max(0, len(s) - 1)


_mscene = [None]


def _measure_scene():
    if _mscene[0] is None or _mscene[0].name not in bpy.data.scenes:
        _mscene[0] = bpy.data.scenes.new('_measure')
    return _mscene[0]


def cleanup_measure():
    if _mscene[0] is not None and _mscene[0].name in bpy.data.scenes:
        bpy.data.scenes.remove(_mscene[0])
    _mscene[0] = None


PRINTABLE = ''.join(chr(c) for c in range(32, 127)) + '×’—·“”…♪♫'


def premeasure():
    """measure every font in assets/fonts for printable ASCII while the scene is still empty"""
    for fn in sorted(os.listdir(FONTS)):
        if fn.lower().endswith(('.ttf', '.otf')) and 'SC' not in fn:
            f = font(fn)
            f._measure_many(PRINTABLE)


def font(fname):
    if fname not in _fonts:
        _fonts[fname] = Font(fname)
    return _fonts[fname]


# ----------------------------------------------------------------------------- materials
def text_mat(name, color=(1, 1, 1), emit_str=0.0, emit_color=None, rough=0.35, metal=0.0, coat=0.3,
             base_emit=False):
    """Principled text material. Object props: alpha (0..1), glow (adds emission)."""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = M._rgba(color)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    ec = emit_color if emit_color is not None else color
    p.inputs['Emission Color'].default_value = M._rgba(ec)
    at_g = nt.nodes.new('ShaderNodeAttribute')
    at_g.attribute_type = 'OBJECT'
    at_g.attribute_name = 'glow'
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY_ADD'
    mul.inputs[1].default_value = 1.0
    mul.inputs[2].default_value = emit_str
    nt.links.new(at_g.outputs['Fac'], mul.inputs[0])
    nt.links.new(mul.outputs[0], p.inputs['Emission Strength'])
    at_a = nt.nodes.new('ShaderNodeAttribute')
    at_a.attribute_type = 'OBJECT'
    at_a.attribute_name = 'alpha'
    nt.links.new(at_a.outputs['Fac'], p.inputs['Alpha'])
    m.surface_render_method = 'DITHERED'
    nt.links.new(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def text_emit_mat(name, color, strength=4.0):
    """pure emissive text. Object props: alpha, glow (multiplies strength)."""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = M._rgba(color)
    at_g = nt.nodes.new('ShaderNodeAttribute')
    at_g.attribute_type = 'OBJECT'
    at_g.attribute_name = 'glow'
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = strength
    nt.links.new(at_g.outputs['Fac'], mul.inputs[0])
    nt.links.new(mul.outputs[0], e.inputs['Strength'])
    at_a = nt.nodes.new('ShaderNodeAttribute')
    at_a.attribute_type = 'OBJECT'
    at_a.attribute_name = 'alpha'
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(at_a.outputs['Fac'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'   # writes depth -> correct depth of field
    M._CACHE[name] = m
    return m


# ----------------------------------------------------------------------------- layout
class Style:
    def __init__(self, fname, size=1.0, extrude=0.0, bevel=0.0, bevel_res=2, mat=None, tracking=0.0,
                 word_gap=None, upper=False):
        self.font = font(fname)
        self.size = size
        self.extrude = extrude
        self.bevel = bevel
        self.bevel_res = bevel_res
        self.mat = mat
        self.tracking = tracking  # in size units
        self.word_gap = word_gap
        self.upper = upper


class Letter:
    __slots__ = ('ch', 'pivot', 'glyph', 'x', 'w', 'word', 'index')


def _glyph(name, ch, st, parent):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = ch
    cu.font = st.font.bfont
    cu.size = st.size
    cu.align_x = 'CENTER'
    cu.align_y = 'BOTTOM_BASELINE'
    cu.extrude = st.extrude
    cu.bevel_depth = st.bevel
    cu.bevel_resolution = st.bevel_res
    cu.resolution_u = 8
    ob = geo.obj(name, cu, (0, -st.font.cap * st.size / 2, 0), (0, 0, 0), 1, parent, st.mat)
    ob['alpha'] = 1.0
    ob['glow'] = 0.0
    return ob


def make_line(name, words, st, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, align='CENTER'):
    """words: list of strings. Returns dict(root, words=[dict(root, letters=[Letter])], width)."""
    f = st.font
    s = st.size
    gap = (st.word_gap if st.word_gap is not None else f.adv(' ')) * s
    trk = st.tracking * s
    items = []
    x = 0.0
    for wi, w in enumerate(words):
        if st.upper:
            w = w.upper()
        f._measure_many(w)
        letters = []
        wx0 = x
        for ci, ch in enumerate(w):
            a = f.adv(ch) * s
            letters.append((ch, x + a / 2, a))
            x += a + trk
        x -= trk
        items.append((w, wx0, x, letters))
        x += gap
    total = x - gap
    x_off = {'CENTER': -total / 2, 'LEFT': 0.0, 'RIGHT': -total}[align]
    root = geo.empty(f'{name}', loc, rot, parent)
    out = {'root': root, 'words': [], 'width': total, 'height': f.cap * s}
    li = 0
    for wi, (w, wx0, wx1, letters) in enumerate(items):
        wc = (wx0 + wx1) / 2 + x_off
        wroot = geo.empty(f'{name}_w{wi}', (wc, 0, 0), (0, 0, 0), root)
        wd = {'root': wroot, 'text': w, 'x': wc, 'width': wx1 - wx0, 'letters': []}
        for ci, (ch, cx, a) in enumerate(letters):
            L = Letter()
            L.ch, L.x, L.w, L.word, L.index = ch, cx + x_off - wc, a, wi, li
            L.pivot = geo.empty(f'{name}_w{wi}_c{ci}', (L.x, f.cap * s / 2, 0), (0, 0, 0), wroot)
            L.glyph = _glyph(f'{name}_g{wi}_{ci}', ch, st, L.pivot) if ch.strip() else None
            wd['letters'].append(L)
            li += 1
        out['words'].append(wd)
    return out


def all_letters(line):
    return [L for w in line['words'] for L in w['letters']]


def glyphs_of(line):
    return [L.glyph for L in all_letters(line) if L.glyph is not None]
