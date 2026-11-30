"""Shared helpers for sets: camera-relative word placement and standard entrances."""
import math
from mathutils import Vector, Matrix
from .. import geo, anim as A, ease as E, text as T, cam as C


def cam_local(S, b):
    """camera pose (pos, tgt, up, lens) at beat b in the set's local frame (key poses only)"""
    ks = sorted(C.KEYS, key=lambda k: k.b)
    v = C.evaluate(b, ks)
    Mi = S.M.inverted()
    R = Mi.to_3x3()
    return Mi @ v['pos'], Mi @ v['tgt'], (R @ v['up']).normalized(), v['lens']


def facing(S, b, dist, sx=0.0, sy=0.0):
    """point `dist` in front of the camera at beat b, offset by (sx, sy) in frame-widths; returns (loc, rot)"""
    pos, tgt, up, lens = cam_local(S, b)
    f = (tgt - pos).normalized()
    r = f.cross(up).normalized()
    u = r.cross(f).normalized()
    k = dist * 36.0 / lens
    loc = pos + f * dist + r * (sx * k) + u * (sy * k)
    rot = Matrix((r, u, -f)).transposed().to_euler()
    return loc, rot, k


def fit_size(st, word, frame_w, frac):
    """font size so that `word` spans `frac` of a frame `frame_w` wide"""
    return frac * frame_w / max(1e-6, st.font.width(word))


def entrance(line, beats, kind='pop', stagger=1 / 32, lead=0.1, vis=None, **kw):
    """standard word entrances; beats = onset per word"""
    for wd, b in zip(line['words'], beats):
        for i, Lt in enumerate(wd['letters']):
            bi = b - lead + i * stagger
            if kind == 'pop':
                A.spring(Lt.pivot, 'scale', bi, (kw.get('s0', 0.3),) * 3, (1, 1, 1), response=kw.get('response', 0.45),
                         damping=kw.get('damping', 0.55))
            elif kind == 'rise':
                y0 = Lt.pivot.location.y
                A.tween(Lt.pivot, 'location', bi, bi + kw.get('dur', 0.6), (Lt.x, y0 - kw.get('rise', 0.3), 0), (Lt.x, y0, 0),
                        E.apple_out)
            elif kind == 'flip':
                A.spring(Lt.pivot, 'rotation_euler', bi, (math.radians(kw.get('angle', -90)), 0, 0), (0, 0, 0),
                         response=kw.get('response', 0.5), damping=kw.get('damping', 0.6))
            elif kind == 'slam':
                A.spring(Lt.pivot, 'scale', bi, (kw.get('s0', 2.4),) * 3, (1, 1, 1), response=0.28, damping=0.5)
            if Lt.glyph is not None:
                Lt.glyph['alpha'] = 0.0
                fade = kw.get('fade', 0.12)
                A.set_seg(Lt.glyph, '["alpha"]', bi, bi + fade + 0.01,
                          lambda x, bi=bi, fade=fade: E.smooth(E.prog(x, bi, bi + fade)), init=0.0)
                if kw.get('flash'):
                    A.set_seg(Lt.glyph, '["glow"]', bi, bi + 2.0,
                              lambda x, bi=bi, g=kw['flash']: g * E.pulse(x, bi, 0.02, 0.5), init=0.0)
    if vis is not None:
        for ob in [line['root']] + list(line['root'].children_recursive):
            ob['_vis_range'] = vis


def fade_out(line, b0, b1):
    for Lt in T.all_letters(line):
        if Lt.glyph is not None:
            A.add_seg(Lt.glyph, '["alpha"]', b0, b1 + 50, lambda x: -E.smooth(E.prog(x, b0, b1)))


def word_at_camera(S, name, word, b, st, dist, frac, sx=0.0, sy=0.0, lead=0.3, kind='pop', vis=None, **kw):
    """one word placed in front of the camera as it will be at b+lead, sized to `frac` of frame width"""
    loc, rot, k = facing(S, b + lead, dist, sx, sy)
    st.size = fit_size(st, word, k, frac) if frac else st.size
    ln = T.make_line(name, [word], st, loc=loc, rot=rot)
    entrance(ln, [b], kind, vis=vis, **kw)
    return ln
