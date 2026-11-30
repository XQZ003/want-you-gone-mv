"""Build the one-take scene and optionally render stills / ranges.

blender -b --factory-startup -P build.py -- [--sets s00,s03] [--stills 1,8.5,...] [--pct 50]
        [--samples 16] [--out DIR] [--save FILE.blend] [--range b0:b1] [--step N] [--noblur]
"""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from wyg_paths import RENDERS, ROOT
import sys
import os
import time
import argparse
import importlib

HERE = str(ROOT / 'blender')
sys.path.insert(0, HERE)
import bpy  # noqa

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--sets', default='all')
ap.add_argument('--stills', default='')
ap.add_argument('--pct', type=int, default=50)
ap.add_argument('--samples', type=int, default=16)
ap.add_argument('--out', default=str(RENDERS / 'stills'))
ap.add_argument('--save', default='')
ap.add_argument('--range', default='')
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--frames', default='')
ap.add_argument('--prune', action='store_true')
ap.add_argument('--noblur', action='store_true')
ap.add_argument('--res4k', action='store_true', help='v7 (G13): 3840x2160 master')
ap.add_argument('--tag', default='')
ap.add_argument('--dump', default='', help='write camera path + set chain to this JSON')
ap.add_argument('--auxcam', default='', help='render the named auxiliary camera at 640x360')
args = ap.parse_args(argv)

from wyg import tb, world, anim, cam, stage, geo, mat, text, props  # noqa
from wyg.sets import REGISTRY  # noqa

t0 = time.time()
world.reset_scene()
mat.reset()
cam.reset()
stage.reset()
sc = world.setup(res=(3840, 2160) if args.res4k else (1920, 1080), pct=args.pct, samples=args.samples, mblur=not args.noblur)
# The monitor pass is a real camera render; its own screen must not feed back into itself.
sc['wyg_auxcam'] = args.auxcam
world.compositor()
text.premeasure()

names = [n for n, _ in REGISTRY] if args.sets == 'all' else args.sets.split(',')
origin = None
built = []
for n, mod in REGISTRY:
    if n not in names:
        continue        # skipped sets are not even imported (a set being edited cannot break other builds)
    m = importlib.import_module(f'wyg.sets.{mod}')
    S = m.build(origin)
    built.append(S)
    origin = S.exit
text.cleanup_measure()
stage.finalize_all()
anim.bake_all()
CAMOBJ = cam.build()
for _fn in cam.AFTER:          # v9: things that follow the baked camera (e.g. s09's alignment)
    _fn(CAMOBJ)
if args.auxcam:
    auxiliary = bpy.data.objects[args.auxcam]
    if auxiliary.type != 'CAMERA':
        raise TypeError(f'--auxcam needs a camera: {args.auxcam}')
    sc.camera = auxiliary
    sc.render.resolution_x, sc.render.resolution_y = 640, 360
    sc.render.resolution_percentage = 100
if args.dump:
    import json
    cd = CAMOBJ.data
    def fc(owner, path, idx=0):
        act = owner.animation_data.action
        c = act.fcurve_ensure_for_datablock(owner, path, index=idx)
        return [k.co[1] for k in c.keyframe_points]
    loc = list(zip(fc(CAMOBJ, 'location', 0), fc(CAMOBJ, 'location', 1), fc(CAMOBJ, 'location', 2)))
    quat = list(zip(*[fc(CAMOBJ, 'rotation_quaternion', i) for i in range(4)]))
    dump = {'frames': len(loc), 'loc': loc, 'quat': quat, 'lens': fc(cd, 'lens'), 'fstop': fc(cd, 'dof.aperture_fstop'),
            'focus': fc(cd, 'dof.focus_distance'),
            'keys': [{'b': k.b, 'pos': list(k.pos), 'tgt': list(k.tgt), 'lens': k.lens, 'roll': k.roll, 'stop': k.stop,
                      'set': k.name} for k in sorted(cam.KEYS, key=lambda k: k.b)],
            'sets': [{'name': S.name, 'b0': S.b0, 'b1': S.b1, 'M': [list(r) for r in S.M],
                      'exit': [list(r) for r in S.exit] if S.exit is not None else None, 'objects': len(S.objs)}
                     for S in stage.SETS]}
    os.makedirs(os.path.dirname(os.path.abspath(args.dump)), exist_ok=True)
    json.dump(dump, open(args.dump, 'w'))
    print('[dump]', args.dump)
print(f'[build] sets={[s.name for s in built]} objects={len(bpy.data.objects)} in {time.time() - t0:.1f}s')

if args.prune and args.frames:
    pf0, pf1 = [int(x) for x in args.frames.split(':')]
    pb0, pb1 = tb.bt(pf0) - 0.3, tb.bt(pf1) + 0.3
    kill = []
    for S in stage.SETS:
        if S.b1 + S.margin < pb0 or S.b0 - S.lead > pb1:
            kill.extend(S.objs)
        else:
            for ob in S.objs:
                r = ob.get('_vis_range')
                if r is not None and (r[1] < pb0 or r[0] > pb1):
                    kill.append(ob)
    n0 = len(bpy.data.objects)
    uniq = list({ob.as_pointer(): ob for ob in kill}.values())
    bpy.data.batch_remove(uniq)
    print(f'[prune] beats {pb0:.2f}..{pb1:.2f}: objects {n0} -> {len(bpy.data.objects)}')

if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=args.save)
    print('[build] saved', args.save)

os.makedirs(args.out, exist_ok=True)
if args.stills:
    for s in args.stills.split(','):
        b = float(s)
        f = int(round(tb.fr(b)))
        sc.frame_set(f)
        world.frame_quality(sc, f)
        sc.render.filepath = os.path.join(args.out, f'{args.tag}b{b:07.2f}_f{f:04d}.png')
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'[still] beat {b} frame {f} {time.time() - t1:.1f}s')
if args.range or args.frames:
    if args.frames:
        f0, f1 = [int(x) for x in args.frames.split(':')]
    else:
        b0, b1 = [float(x) for x in args.range.split(':')]
        f0, f1 = int(round(tb.fr(b0))), int(round(tb.fr(b1)))
    for f in range(f0, f1 + 1, args.step):
        path = os.path.join(args.out, f'{args.tag}f{f:04d}.png')
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        sc.frame_set(f)
        world.frame_quality(sc, f)
        sc.render.filepath = path
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'[frame] {f} {time.time() - t1:.2f}s', flush=True)
    print(f'[range] frames {f0}-{f1} step {args.step} done in {time.time() - t0:.1f}s')
