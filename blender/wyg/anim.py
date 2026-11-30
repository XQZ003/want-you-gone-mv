"""Beat-driven animation tracks, baked to per-frame LINEAR keys.

Every animated value is a python function of the beat number. Tracks hold 'set' segments
(absolute value, held after the segment ends) and 'add' segments (additive layers such as
breathing, hits, shake). bake_all() writes keyframes for every frame inside any segment.
"""
import math
import bpy
from . import tb
from . import ease as E

_TRACKS = {}


def _key(owner, path, index):
    return (owner.as_pointer(), path, -1 if index is None else index)


class Track:
    def __init__(self, owner, path, index=None, init=None):
        self.owner, self.path, self.index = owner, path, index
        if init is None:
            cur = owner.path_resolve(path)
            if index is not None:
                cur = cur[index]
            init = cur
        self.init = _tup(init)
        self.sets = []   # (b0, b1, fn)
        self.adds = []

    def value(self, b):
        v = self.init
        best = None
        for s in self.sets:
            if s[0] <= b and (best is None or s[0] >= best[0]):
                best = s
        if best is not None:
            b0, b1, fn = best
            v = _tup(fn(min(b, b1)))
        for b0, b1, fn in self.adds:
            if b0 <= b <= b1:
                d = _tup(fn(b))
                v = tuple(a + c for a, c in zip(v, d)) if len(d) == len(v) else tuple(a + d[0] for a in v)
        return v

    def ranges(self):
        return [(s[0], s[1]) for s in self.sets] + [(a[0], a[1]) for a in self.adds]


def _tup(v):
    if isinstance(v, (int, float, bool)):
        return (float(v),)
    return tuple(float(x) for x in v)


def track(owner, path, index=None, init=None):
    k = _key(owner, path, index)
    if k not in _TRACKS:
        _TRACKS[k] = Track(owner, path, index, init)
    return _TRACKS[k]


def set_seg(owner, path, b0, b1, fn, index=None, init=None):
    track(owner, path, index, init).sets.append((b0, b1, fn))


def add_seg(owner, path, b0, b1, fn, index=None, init=None):
    track(owner, path, index, init).adds.append((b0, b1, fn))


def tween(owner, path, b0, b1, v0, v1, ease=E.smooth, index=None, init=None):
    """absolute tween from v0 to v1 over [b0,b1] using ease(progress)"""
    v0t, v1t = _tup(v0), _tup(v1)

    def fn(b, v0t=v0t, v1t=v1t):
        t = ease(E.prog(b, b0, b1))
        return tuple(a + (c - a) * t for a, c in zip(v0t, v1t))
    set_seg(owner, path, b0, b1, fn, index, init if init is not None else v0)


def spring(owner, path, b0, v0, v1, response=0.6, damping=0.7, settle=None, antic=0.0, antic_len=0.25,
           index=None, init=None):
    """spring from v0 to v1 starting at beat b0 (optionally with anticipation)"""
    v0t, v1t = _tup(v0), _tup(v1)
    if settle is None:
        settle = response * 2.5 + antic_len
    b1 = b0 + settle

    def fn(b, v0t=v0t, v1t=v1t):
        t = b - b0
        if b >= b1:
            p = 1.0
        elif antic > 0:
            p = E.antic_spring(t, response, damping, antic, antic_len)
        else:
            p = E.spring(t, response, damping)
        return tuple(a + (c - a) * p for a, c in zip(v0t, v1t))
    set_seg(owner, path, b0, b1, fn, index, init if init is not None else v0)


def visible(obj, b0, b1):
    """object renders only inside [b0, b1] (constant keys)"""
    for path in ('hide_render', 'hide_viewport'):
        track(obj, path, None, 1.0).sets.append((b0, b1, None))
    obj['_vis'] = obj.get('_vis', [])  # marker


def _fcurve(owner, path, index):
    ad = owner.animation_data or owner.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f'{owner.name}_act')
    act = ad.action
    return act.fcurve_ensure_for_datablock(owner, path, index=index)


def bake_all(verbose=True):
    nkeys = 0
    for k, tr in _TRACKS.items():
        owner, path = tr.owner, tr.path
        if path in ('hide_render', 'hide_viewport'):
            # visibility: hidden outside union of ranges
            ad = owner.animation_data or owner.animation_data_create()
            if ad.action is None:
                ad.action = bpy.data.actions.new(f'{owner.name}_act')
            fc = ad.action.fcurve_ensure_for_datablock(owner, path)
            pts = [(-10000.0, 1.0)]
            for b0, b1, _ in sorted(tr.sets):
                pts.append((math.floor(tb.fr(b0)), 0.0))
                pts.append((math.ceil(tb.fr(b1)) + 1, 1.0))
            pts.sort()
            kp = fc.keyframe_points
            kp.add(len(pts))
            kp.foreach_set('co', [c for p in pts for c in p])
            kp.foreach_set('interpolation', [0] * len(pts))
            fc.update()
            setattr(owner, path, True)
            nkeys += len(pts)
            continue
        # union of frame ranges
        rs = []
        for b0, b1 in tr.ranges():
            rs.append((math.floor(tb.fr(b0)) - 1, math.ceil(tb.fr(b1)) + 1))
        rs.sort()
        merged = []
        for a, b in rs:
            if merged and a <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        frames = []
        for a, b in merged:
            frames.extend(range(max(0, a), min(tb.N_FRAMES + 2, b) + 1))
        if not frames:
            continue
        vals = [tr.value(tb.bt(f)) for f in frames]
        ncomp = len(vals[0])
        for c in range(ncomp):
            idx = c if tr.index is None and ncomp > 1 else (tr.index if tr.index is not None else 0)
            if tr.index is None and ncomp == 1:
                idx = -1
            fc = _fc_get(owner, path, idx)
            kp = fc.keyframe_points
            kp.add(len(frames))
            kp.foreach_set('co', [x for f, v in zip(frames, vals) for x in (f, v[c])])
            kp.foreach_set('interpolation', [1] * len(frames))
            fc.update()
            nkeys += len(frames)
        # also set current value to the first frame's so the file opens sensibly
    if verbose:
        print(f'[anim] baked {len(_TRACKS)} tracks, {nkeys} keys')
    _TRACKS.clear()


def _fc_get(owner, path, idx):
    ad = owner.animation_data or owner.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f'{owner.name}_act')
    if idx == -1:
        return ad.action.fcurve_ensure_for_datablock(owner, path)
    return ad.action.fcurve_ensure_for_datablock(owner, path, index=idx)
