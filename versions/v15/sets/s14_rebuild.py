"""v15 (V7, the user: "测试室我希望更有意义的场景，现在看起来像复制粘贴"): the facility rebuilds the test chamber in front of us.

Portal 2's second chapter: GLaDOS, awake again, has her panel arms put the ruin back together into test chambers. Here
the chamber assembles itself around the lens - and lays the route out of it - in time with chorus 2:
  floor   - from 116.85 the tiles flip from their ruined backs to clean faces, a wave out from the words' centre
            (the ground under the words is done by 117.1, before the first cube lands at 118.75)
  walls   - 123.0-125.4, as we tilt up and come down to the Faith Plate, the arms bring the wall panels in, section
            after section from the kick at 123.0, each landing like a servo (a small overshoot, then it holds)
  bridge  - 125.9, just after the launch, the light bridge runs out of its emitter across the hall
  sign 19 - from 126.8 its tiles turn face out one after another, top left to bottom right
  landing - from 127.4 the platform round the lift rises into place, piece by piece round the shaft, each at least a
            beat before we come down on it (131)
The pieces and their two poses ('ruined', 'built') are Astra's (kit_s14_*, A2); the timing and the motion are here.
Default builder pose: floor ruined, walls and path built - so walls and path start from their 'ruined' pose here.
"""
import math
import random
from mathutils import Vector
from .. import anim as A, ease as E

B1 = 131.4


def _lerp(a, b, w):
    return tuple(x + (y - x) * w for x, y in zip(a, b))


def _tween(rec, t0, w_fn):
    """drive every control object of a record from its ruined to its built transform with w_fn(b - t0) (0 -> 1)"""
    for (ob, l0, r0, s0), (_ob, l1, r1, s1) in zip(rec['ruined'], rec['built']):
        for path, v0, v1 in (('location', l0, l1), ('rotation_euler', r0, r1), ('scale', s0, s1)):
            if max(abs(x - y) for x, y in zip(v0, v1)) < 1e-6:
                continue
            A.set_seg(ob, path, t0 - 0.05, B1, lambda b, v0=v0, v1=v1, t0=t0: _lerp(v0, v1, w_fn(b - t0)), init=tuple(v0))


def servo(response=0.55, damping=0.62):
    return lambda t: E.spring(t, response, damping) if t > 0 else 0.0


def animate(S, layout):
    from .kit_s14_floor import floor_flip_pose
    rnd = random.Random(1914)
    # floor: the wave from the words outward
    n_floor = 0
    for rec in layout['floor']:
        x, y = rec['nominal_center'][0], rec['nominal_center'][1]
        r = math.hypot(x, y)
        t0 = 116.85 + r / 15.0 + rnd.uniform(-0.03, 0.05)
        dur = 0.42
        ob = rec['object']

        def frac(b, t0=t0, dur=dur):
            u = E.prog(b, t0, t0 + dur)
            settle = 0.04 * math.sin(math.pi * E.prog(b, t0 + dur, t0 + dur + 0.25))      # a little bounce as it lands
            return min(1.0, E.inout_cubic(u)) - settle
        A.set_seg(ob, 'location', t0 - 0.05, t0 + dur + 0.3, lambda b, rec=rec, frac=frac: floor_flip_pose(rec, max(0.0, frac(b)))[1],
                  init=floor_flip_pose(rec, 0.0)[1])
        A.set_seg(ob, 'rotation_euler', t0 - 0.05, t0 + dur + 0.3, lambda b, rec=rec, frac=frac: floor_flip_pose(rec, max(0.0, frac(b)))[2],
                  init=floor_flip_pose(rec, 0.0)[2])
        n_floor += 1
    # walls: section after section; inside a section bottom row first
    walls = layout['walls']
    sections = sorted({str(rec.get('section')) for rec in walls})
    slot = {s: i for i, s in enumerate(sections)}
    span = 2.2 / max(1, len(sections) - 1)
    for rec in walls:
        t0 = 123.0 + span * slot[str(rec.get('section'))] + 0.05 * rec['row'] + 0.015 * rec['col'] + rnd.uniform(0.0, 0.04)
        _tween(rec, t0, servo(0.6, 0.6))
    # the route out
    path = layout['path']
    landings = [r for r in path if r['kind'] == 'landing']
    tiles = sorted([r for r in path if r['kind'] == 'sign_tile'], key=lambda r: (-r['row'], r['col']))
    bridges = [r for r in path if r['kind'] == 'bridge']
    for rec in bridges:
        _tween(rec, 125.9, lambda t: E.out_cubic(E.prog(t, 0.0, 0.8)))
    for i, rec in enumerate(tiles):
        _tween(rec, 126.8 + 0.035 * i, servo(0.45, 0.55))
    for i, rec in enumerate(sorted(landings, key=lambda r: (r['row'], r['col']))):
        _tween(rec, 127.4 + 0.12 * i, servo(0.7, 0.65))
    print(f'[s14] v15 rebuild: {n_floor} floor tiles, {len(walls)} wall panels, {len(landings)} landing pieces, '
          f'{len(tiles)} sign tiles, {len(bridges)} bridge', flush=True)
