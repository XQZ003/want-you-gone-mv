"""S5 (beats 39.6 .. 56.6; v9: visible from 37.65 through the portal), v7: FREEDOM - a roller-coaster fall through v3's colossal void. Chorus 1 begins.

The user, after v6: "前面坠落的那一段我更喜欢V3版的场景，而且希望可以多坠落一些时间，看起来像过山车的感觉".
So the place is v3's again - a 240 m shaft of panels with orange and blue neon rings, white test chambers hanging on
black arms, glass tubes full of cubes, catwalks with running lights, a cold light far above - and the ride through it is
a coaster's: out of the portal up onto a crest (a breath of airtime with the whole void below), a steep first drop
through a gate ring, a banked swoop under a catwalk beside a racing tube, then a descending helix round the platform at
the bottom where FREEDOM assembles (sung at 43.0) - gate rings, a hard light bridge, a turret ledge and a laser net
whip past - and the last straight plunge onto the word. 'Take' (45.25): the floor iris snaps open, the word bursts and
we fall on through it into the lower shaft, pulling out level in front of the split-flap board (S6).
No hovering any more: the fall runs from 40.9 to 48.
Local: origin = portal exit, +Y forward, +Z up. Shaft axis (0, 70) as in v3; the platform and word round C.

v16 (W2, the user: "冲破freedom抵达大牌子的运镜动画缺少配合歌曲的速度感，这里文字在上高音，但做出很平缓的效果"):
the voice climbs to the song's highest notes at 44.15-45.2 and holds a long high note 46.36-48.6. v15 met it with a
decelerating approach from 20 m out and a slow zoom - nearly still. Now: after the punch the fall keeps gathering speed
through three neon hoops (45.4-45.85), pulls out hard under the board's level (46.35) and races on at ~37 m/beat past
four hanging split-flap signs (s06, each flips and swings in our wake), swings round the board's right end (47.45) and
skims along its face 4 m out; the flaps flip in our wake (s06) and we brake into the first frame of S6 as the note ends
(48.6). The tail is written in S6's coordinates (TAIL6) and mapped here through the fixed exit E48 (v14's path(48.0)),
so S6 and everything after it stay where they were. The zoom (22 -> 31.5 mm over 45.7-48) is gone: wide all the way.
"""
import json
import math
import os
import random
import bmesh
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX

NEON_O = (0.78, 0.9, 1.0) if M.ART else M.ORANGE      # v11 sample (plan 1): in the art pass orange is kept for people and memory
SHAFT_C = Vector((0, 70, 0))
SHAFT_R = 120.0
CW = Vector((-22, 20, 0))       # centre of the platform, the iris and the word: the first drop runs tangent to its helix
ZW = -92.0                      # top of the platform
R_PLAT, R_IRIS = 30.0, 11.0
B_PUNCH = 45.25
CELL = 0.52
CUT_START, CUT_CLOSED = 44.38, 44.99
CUT_CORNERS = ((-2.6, -1.82), (2.6, -1.82), (2.6, 1.82), (-2.6, 1.82))

# ----------------------------------------------------------------------------- the ride
_KEYS = [(39.25, (0.15, -3.4, -0.05)), (40.0, (0.0, 0.25, 0.0)), (40.45, (0.0, 3.7, 0.7)), (40.9, (0.05, 6.9, 0.95)),
         (41.3, (0.1, 9.6, -5.5)), (41.75, (0.05, 14.0, -27.0))]
B_H0, B_H1 = 42.0, 44.4                                 # the helix: counter-clockwise, entered tangentially from the drop


def _helix(b):
    t = E.prog(b, B_H0, B_H1)
    th = math.radians(170.0 * (0.5 * t + 0.5 * E.smooth(t)))
    r = 22.0 - 13.0 * E.smooth(t)
    z = -37.0 - 36.0 * (0.6 * t + 0.4 * t * t)
    return Vector((CW.x + r * math.cos(th), CW.y + r * math.sin(th), z))


for _b in [B_H0 + 0.2 * i for i in range(13)]:
    _KEYS.append((_b, tuple(_helix(_b))))
_P0 = _helix(B_H1)
_H = Vector((CW.x - _P0.x, CW.y - _P0.y, 0)).normalized()         # the plunge's heading: the word reads with its top this way
E48 = Vector((CW.x + _H.x * 43.5, CW.y + _H.y * 43.5, ZW - 29.2))     # v14's path(48.0): S6's origin, kept fixed in v16
_RIGHT = Vector((_H.y, -_H.x, 0.0))


def from6(p):
    """S6 local (origin E48, +Y along the plunge's heading) -> this set's local"""
    return E48 + _RIGHT * p[0] + Vector((_H.x, _H.y, 0.0)) * p[1] + Vector((0, 0, p[2]))


# v16 (W2): the run from the pull-out to S6's first frame, in S6's coordinates (the board: 20.9 x 5.7 m, centre (0, 14, 0),
# face toward -Y). (beat, position, look-at, roll, lens, f-stop)
TAIL6 = [(46.3, (0.6, -23.5, -1.2), (4.0, -6.0, 0.0), 0.0, 20.0, 11),            # the bottom of the pull-out: fastest (~41 m/beat)
         (46.65, (5.0, -10.5, -0.8), (13.0, 2.0, 0.5), -4.0, 20.0, 11),
         (47.0, (12.5, -1.0, 0.0), (11.0, 12.0, 0.6), 3.0, 21.0, 11),
         (47.3, (16.2, 5.8, 0.6), (10.0, 14.0, 0.5), 11.0, 21.0, 9),          # round the board's right end
         (47.6, (11.5, 9.9, 0.9), (3.0, 14.0, 0.4), 7.0, 22.0, 8),           # skimming the face 4 m out (~22 m/beat)
         (47.9, (4.5, 10.4, 1.0), (-1.0, 14.0, 0.3), 2.0, 23.0, 7),
         (48.2, (-2.0, 10.0, 1.05), (-4.8, 14.0, 0.3), 0.0, 24.0, 6),         # the turn to the board spread over 48.0-48.9
         (48.45, (-6.4, 8.9, 1.12), (-7.5, 14.0, 0.35), 0.0, 26.0, 5),       # braking as the held note ends (48.6)
         (48.7, (-8.1, 7.5, 1.15), (-6.9, 14.0, 0.38), 0.0, 27.0, 4.5)]

_KEYS += [(44.8, tuple(_P0.lerp(Vector((CW.x, CW.y, ZW)), 0.45) + Vector((0, 0, -1.0)))),
          (B_PUNCH, (CW.x + _H.x * 0.4, CW.y + _H.y * 0.4, ZW + 0.2)),
          (45.6, (CW.x + _H.x * 1.6, CW.y + _H.y * 1.6, ZW - 12.5)),
          (45.95, tuple(from6((0.0, -37.0, 4.0))))]         # v16: falling and pulling out on a ~30 m arc (36 -> 41 m/beat)
_KEYS += [(b, tuple(from6(p))) for b, p, *_ in TAIL6]


def turn(b):
    """the platform is a turntable: it keeps the word's top pointing away from us while we circle it (so it reads upright
    all the way round), and stops with its top along the plunge"""
    p = _helix(min(max(b, B_H0), B_H1))
    v = Vector((CW.x - p.x, CW.y - p.y, 0))
    return math.atan2(v.y, v.x) - math.atan2(_H.y, _H.x)


def _cr(b):
    """Catmull-Rom through the ride's keys (non-uniform beats)"""
    ks = _KEYS
    n = len(ks)
    b = min(max(b, ks[0][0]), ks[-1][0])
    i = max(j for j in range(n - 1) if ks[j][0] <= b)

    def tan(j):
        if j == 0 or j == n - 1:
            k0, k1 = (0, 1) if j == 0 else (n - 2, n - 1)
            return (Vector(ks[k1][1]) - Vector(ks[k0][1])) / (ks[k1][0] - ks[k0][0])
        t0, t1, t2 = ks[j - 1][0], ks[j][0], ks[j + 1][0]
        d0 = (Vector(ks[j][1]) - Vector(ks[j - 1][1])) / (t1 - t0)
        d1 = (Vector(ks[j + 1][1]) - Vector(ks[j][1])) / (t2 - t1)
        return d0 * ((t2 - t1) / (t2 - t0)) + d1 * ((t1 - t0) / (t2 - t0))
    dt = ks[i + 1][0] - ks[i][0]
    return C._hermite(Vector(ks[i][1]), Vector(ks[i + 1][1]), tan(i), tan(i + 1), (b - ks[i][0]) / dt, dt)


def _warp(b):
    """v11 sample (plan 4): from 43.9 the ride eases off as the word comes square into frame, hangs above it for half a
    beat (44.55-45.0: the poster frame) and then drops the rest of the way in a quarter of a beat"""
    if not M.ART or b <= 43.9 or b >= B_PUNCH:
        return b
    if b < 45.0:
        u = (b - 43.9) / 1.1
        return 43.9 + 0.8 * (1 - (1 - u) ** 2.4)              # decelerating: 43.9 .. 44.7 of the old ride
    u = (b - 45.0) / (B_PUNCH - 45.0)
    return 44.7 + (B_PUNCH - 44.7) * u ** 2.6                 # and the fall


def path(b):
    return _cr(_warp(b))


def vel(b, h=0.03):
    return (path(b + h) - path(b - h)) / (2 * h)


def acc(b, h=0.06):
    return (path(b + h) - 2 * path(b) + path(b - h)) / (h * h)


def frame_at(b):
    p, f = path(b), vel(b).normalized()
    a = Vector((0, 0, 1)) if abs(f.z) < 0.9 else Vector((1, 0, 0))
    r = f.cross(a).normalized()
    return p, f, r, r.cross(f).normalized()


def build(origin):
    # v9 (G2, the user: "the view through the portal is a still picture the moment it opens - make it move"): the shaft
    # used to appear at 39.0 (a dark hole before that) and stood still until 39.6. Now it is there as soon as the portal
    # splashes open (37.75) and everything in it is already moving (the 39.6 starts below moved to 37.6)
    S = stage.Set('S05_coaster', 39.6, 56.6, origin, lead=1.95)
    for b in (40.9, 41.3, 41.75, 42.55, 43.5, 44.55, 45.25, 45.6, 45.95, 46.3, 46.65, 47.0, 47.3, 47.6, 47.9, 48.2, 48.45, 48.65):
        print(f'[s05] {b:6.2f} pos {tuple(round(v, 1) for v in path(b))}  speed {vel(b).length:5.1f} m/beat', flush=True)
    with S:
        _void(S)
        _chambers(S)
        _network(S)
        _gates(S)
        _platform(S)
        _freedom(S)
        _game(S)
        _more(S)
        if M.ART:
            _watchers(S)
        _cam(S)
        if M.ART:
            _hoops(S)
        yaw = math.atan2(-_H.x, _H.y)
        S.set_exit(tuple(E48), (0, 0, math.degrees(yaw)))
    return S


def _ride_pts():
    return [path(39.3 + 0.1 * i) for i in range(92)]


# ----------------------------------------------------------------------------- v3's void
def _void(S):
    wall_m = M.panel_grid('shaft_panel', tile=9.0, seam=0.25, base=(0.05, 0.055, 0.07), seam_col=(0.005, 0.005, 0.008),
                          rough=0.45, metal=0.4, vary=0.4)
    bm = bmesh.new()
    seg, z0, z1 = 96, -520.0, 360.0
    rings = []
    for z in (z0, z1):
        rings.append([bm.verts.new((SHAFT_C.x + SHAFT_R * math.cos(2 * math.pi * i / seg),
                                    SHAFT_C.y + SHAFT_R * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j]))
    me = bpy.data.meshes.new('shaft')
    bm.to_mesh(me)
    bm.free()
    geo.obj('shaft', me, mat=wall_m)
    for k, z in enumerate(range(-480, 340, 45)):
        col = NEON_O if k % 2 else M.BLUE
        geo.torus(f'shaft_ring{k}', SHAFT_R - 0.6, 0.35, (SHAFT_C.x, SHAFT_C.y, z), mat=M.emit(f'shaft_neon{k % 2}', col, 7.0),
                  seg=192, rseg=8)
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.13
        geo.box(f'shaft_strip{i}', (0.5, 0.5, 880), (SHAFT_C.x + (SHAFT_R - 0.5) * math.cos(a),
                                                     SHAFT_C.y + (SHAFT_R - 0.5) * math.sin(a), -80),
                (0, 0, a), M.emit('shaft_strip', (0.6, 0.75, 1.0), 3.0))
    geo.cyl('sky_cap', SHAFT_R, 1.0, 96, (SHAFT_C.x, SHAFT_C.y, 360), mat=M.pbr('sky_cap', (0.01, 0.012, 0.02), 0.8))
    geo.cyl('sky_disc', 20.0, 1.0, 64, (SHAFT_C.x, SHAFT_C.y, 358), mat=M.emit('sky_disc', (0.8, 0.9, 1.0), 5.0))
    geo.light('sky_key', 'AREA', (SHAFT_C.x, SHAFT_C.y, 300), (0, 0, 0), energy=1.3e5, color=(0.8, 0.88, 1.0), size=40,
              shadow=True)
    geo.light('rim_orange', 'AREA', (-90, 40, -30), geo.look_rot(Vector((1, 0.3, 0.2))), energy=2.5e5, color=NEON_O,
              size=60, shadow=False)
    geo.light('rim_blue', 'AREA', (90, 90, 10), geo.look_rot(Vector((-1, -0.3, 0.0))), energy=2.5e5, color=M.BLUE,
              size=60, shadow=False)
    # v7: the lower half, where the ride ends: the same two rims, lower, so the platform and the shaft under it are lit
    geo.light('rim_orange_lo', 'AREA', (-90, 30, -110), geo.look_rot(Vector((1, 0.2, 0.1))), energy=2.0e5, color=NEON_O,
              size=60, shadow=False)
    geo.light('rim_blue_lo', 'AREA', (90, 70, -100), geo.look_rot(Vector((-1, -0.3, 0.1))), energy=2.0e5, color=M.BLUE,
              size=60, shadow=False)
    geo.box('void_haze', (240, 240, 700), (SHAFT_C.x, SHAFT_C.y + 10, -60), mat=M.volume('haze_void', (0.75, 0.85, 1.0), 0.0006, 0.6))
    # v8: these rims have no shadows, so they also light the turret hall behind the flap board, and went off in one
    # frame when this set ended (57.2, the hall dropped from lit to dark). Fade them out while the camera flies through
    # the open board, so the hall is lit by its own lights from the moment it shows.
    for nm in ('sky_key', 'rim_orange', 'rim_blue', 'rim_orange_lo', 'rim_blue_lo'):
        lt = bpy.data.objects[nm]
        A.set_seg(lt.data, 'energy', 55.6, 57.3, lambda b, e=lt.data.energy: e * (1 - E.smooth(E.prog(b, 55.7, 56.5))))


def _chambers(S):
    """v3's floating test chambers, placed clear of the new ride (and a few deliberately close to it)"""
    rnd = random.Random(42)
    white = M.panel_grid('chamber_panel', tile=2.4, seam=0.05, base=(0.78, 0.78, 0.76), rough=0.5, vary=0.1)
    blk = M.black_metal()
    win = M.emit('chamber_window', (1.0, 0.85, 0.6), 3.0)
    pts = _ride_pts()
    placed, tries = 0, 0
    sign_m = M.emit('chamber_sign', (0.95, 0.97, 1.0), 2.5)
    st = T.Style('InterDisplay-Black.ttf', 2.2, mat=M.pbr('chamber_ink', (0.02, 0.02, 0.02), rough=0.6))
    while placed < 84 and tries < 9000:
        tries += 1
        c = Vector((rnd.uniform(-90, 90), rnd.uniform(-20, 160), rnd.uniform(-260, 150)))
        if (c.xy - SHAFT_C.xy).length > SHAFT_R - 18:
            continue
        s = rnd.uniform(7, 20)
        if min((c - p).length for p in pts) < s * 0.9 + 8:
            continue
        if (c.xy - CW.xy).length < R_PLAT + s and abs(c.z - ZW) < s + 6:
            continue                                            # keep the platform clear
        sx, sy, sz = s * rnd.uniform(0.8, 1.3), s * rnd.uniform(0.8, 1.3), s * rnd.uniform(0.7, 1.1)
        root = geo.empty(f'ch{placed}', c)
        geo.box(f'ch{placed}_box', (sx, sy, sz), (0, 0, 0), mat=white, bev=0.25, seg=2, parent=root)
        geo.box(f'ch{placed}_win', (sx * 0.5, 0.1, sz * 0.12), (0, -sy / 2 - 0.02, sz * 0.25), mat=win, parent=root)
        if placed % 4 == 0:                                     # the chamber's number sign, as in the game
            geo.box(f'ch{placed}_signbd', (2.6, 0.12, 3.6), (sx * 0.3, -sy / 2 - 0.08, -sz * 0.1), mat=sign_m, parent=root)
            T.make_line(f'ch{placed}_num', [f'{(placed * 7) % 19 + 1:02d}'], st, loc=(sx * 0.3, -sy / 2 - 0.16, -sz * 0.1 + 0.2),
                        rot=(math.radians(90), 0, 0), parent=root)
        d = Vector((c.x - SHAFT_C.x, c.y - SHAFT_C.y, 0)).normalized()
        L = SHAFT_R - (c.xy - SHAFT_C.xy).length
        mid = c + d * (L / 2 + s / 4)
        geo.cyl(f'ch{placed}_arm', 0.9, L, 16, mid - c, (0, math.radians(90), math.atan2(d.y, d.x)), blk, parent=root)
        ph = rnd.uniform(0, 1)
        rz = rnd.uniform(-0.25, 0.25)
        A.set_seg(root, 'location', 37.6, 56.6, lambda b, c=c, ph=ph: tuple(c + Vector((0, 0, 1.2 * math.sin(2 * math.pi * (b / 8 + ph))))))
        A.set_seg(root, 'rotation_euler', 37.6, 56.6, lambda b, rz=rz, ph=ph: (0, 0, rz + 0.03 * math.sin(2 * math.pi * (b / 8 + ph))))
        placed += 1
    print(f'[s05] chambers {placed}', flush=True)


def _network(S):
    """v3's machinery round the ride: glass tubes with cubes streaming through (one races beside us), catwalks whose
    running lights chase on the 8ths (we pass under one), welding sparks, motes for parallax"""
    glass = M.glass_coat('tube_glass', tint=(0.92, 0.97, 1.0), rough=0.04, blend=0.35)
    cube_me = FX.cube_mesh('void_cube', 1.5, glow=M.emit('void_cube_glow', M.BLUE_HOT, 2.5))
    blk = M.black_metal()
    tubes = [
        [(-60, -20, 6), (-25, 10, -4), (8, 22, -8), (30, 50, -20), (70, 60, -34), (110, 90, -40)],
        [(60, 0, -58), (20, 8, -66), (-16, 24, -70), (-40, 50, -62), (-60, 110, -48), (-80, 150, -40)],
        [(-90, 60, 22), (-40, 48, 16), (-8, 60, 14), (14, 68, 20), (60, 84, 30), (100, 120, 34)],
        [(26, -30, -120), (22, 20, -110), (40, 44, -126), (16, 76, -112), (40, 120, -104), (60, 170, -96)],
    ]
    # the racing tube: it runs beside the left swoop, 4.5 m off the ride, and its cubes overtake us
    ctrl = []
    for b in (41.55, 41.8, 42.05, 42.3, 42.55, 42.8, 43.05):
        p, f, r, u = frame_at(b)
        ctrl.append(tuple(p + r * 4.5 + u * 1.2))
    ctrl = [tuple(Vector(ctrl[0]) - (Vector(ctrl[1]) - Vector(ctrl[0])) * 2)] + ctrl + [tuple(Vector(ctrl[-1]) + (Vector(ctrl[-1]) - Vector(ctrl[-2])) * 2)]
    tubes.append(ctrl)
    for i, ctrl in enumerate(tubes):
        pts, _ = P._catmull(ctrl, [(1, 1)] * len(ctrl), 56)
        geo.curve_tube(f'tube{i}', [tuple(p) for p in pts], radius=1.6, mat=glass, res=16)
        for j in range(0, len(pts), 5):
            t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
            rg = geo.torus(f'tube{i}_c{j}', 1.72, 0.14, pts[j], mat=blk, seg=24, rseg=6)
            rg.rotation_mode = 'QUATERNION'
            rg.rotation_quaternion = t.to_track_quat('Z', 'Y')
        FX.stream(f'tube{i}_cube', pts, 12 if i == 4 else 9, 37.6, 56.6, speed=(26, -22, 30, 24, 46)[i], mesh=cube_me, spin=0.9,
                  phase=0.07 * i, jitter=2.0, seed=i)
    hats = D.hats(37.6, 56.6)
    # catwalks: v3's chords, plus one laid across the swoop 3 m over our heads
    p, f, r, u = frame_at(42.2)
    hd = Vector((f.x, f.y, 0)).normalized()
    a_sw = math.atan2(hd.y, hd.x) + math.pi / 2                   # across our heading
    nrm_sw = Vector((-math.sin(a_sw), math.cos(a_sw), 0))
    off_sw = (Vector((p.x, p.y, 0)) - Vector((SHAFT_C.x, SHAFT_C.y, 0))).dot(nrm_sw)
    for i, (z, a0, off) in enumerate(((-12, 1.9, -45), (18, 2.7, 55), (-70, 4.0, -20), (44, 5.2, 10), (-150, 0.8, 30),
                                      (p.z + 3.2, a_sw, off_sw))):
        dirv = Vector((math.cos(a0), math.sin(a0), 0))
        nrm = Vector((-dirv.y, dirv.x, 0))
        c = Vector((SHAFT_C.x, SHAFT_C.y, z)) + nrm * off
        half = math.sqrt(max(1.0, SHAFT_R ** 2 - off ** 2))
        rot = (0, 0, a0)
        geo.box(f'cat{i}', (2 * half, 2.4, 0.25), c, rot, blk)
        for s in (-1, 1):
            geo.box(f'cat{i}_r{s}', (2 * half, 0.08, 0.08), c + nrm * (s * 1.15) + Vector((0, 0, 1.1)), rot, blk)
        lm = FX.pulse_mat(f'cat_light{i}', (1.0, 0.75, 0.4) if i % 2 else (0.6, 0.8, 1.0), 3.0, 22.0,
                          beats=[h for k, h in enumerate(hats) if k % 2 == i % 2], decay=0.3, b0=37.6, b1=56.6)
        FX.rail_lights(f'cat{i}_l', c - dirv * half + Vector((0, 0, -0.2)), c + dirv * half + Vector((0, 0, -0.2)), int(half / 2.5), 0.3, lm)
    for i, b in enumerate((41.2, 42.0, 43.0, 44.0)):
        p, f, r, u = frame_at(b + 0.4)
        q = p + r * (9 if i % 2 else -9) + u * 3
        FX.burst(f'weld{i}', 90, tuple(q), b=b, life=1.6, speed=9.0, spread=0.8, direction=(0, 0, -0.3), gravity=9.0, drag=0.6, size=0.07,
                 mat=M.emit('weld_spark', M.ORANGE_HOT, 60.0), seed=40 + i)
        lt = geo.light(f'weld_l{i}', 'POINT', tuple(q), energy=0.0, color=M.ORANGE_HOT, radius=0.5)
        energy = 1.4e4 if i >= 2 else 6.0e4
        A.set_seg(lt.data, 'energy', b - 0.1, b + 1.2, lambda x, b=b, e=energy: e * E.pulse(x, b, 0.1, 0.35), init=0.0)
        lt['_vis_range'] = (b - 0.2, b + 1.3)
    FX.dust('void_motes', (90, 110, 150), 3200, (0, 30, -45), radius=0.045, drift=(0.0, 0.0, 0.25), swirl=1.5, seed=12,
            mat=FX.dust_mat('void_dust', (0.8, 0.9, 1.0), 0.5), vis=(37.6, 48.6))


def _gates(S):
    """neon gate rings the ride threads, square to the track: the rhythm of the fall"""
    for i, (b, rad, col) in enumerate(((41.55, 7.0, NEON_O), (42.35, 8.0, M.BLUE), (43.05, 7.0, NEON_O), (43.65, 6.5, M.BLUE),
                                       (44.2, 6.0, NEON_O))):
        p, f, r, u = frame_at(b)
        root = geo.empty(f'gate{i}', tuple(p))
        root.rotation_mode = 'QUATERNION'
        root.rotation_quaternion = f.to_track_quat('Z', 'Y')
        # On the last three gates the pilot strip is recessed into the metal rim; the warm letters own the centre.
        tube_r, strength = (0.060, 1.65) if i >= 2 else (0.16, 9.0)
        geo.torus(f'gate{i}_neon', rad, tube_r, (0, 0, 0), mat=M.emit(f'gate_neon{i}', col, strength), parent=root, seg=128, rseg=8)
        geo.torus(f'gate{i}_frame', rad + 0.45, 0.3, (0, 0, 0), mat=M.black_metal(), parent=root, seg=96, rseg=8)
        for k in range(3):                                   # three struts hold it to nothing in particular - the shaft is big
            a = 2 * math.pi * k / 3 + 0.4
            geo.cyl(f'gate{i}_st{k}', 0.25, 40, 8, (math.cos(a) * (rad + 20.5), math.sin(a) * (rad + 20.5), 0), (0, math.radians(90), a),
                    M.black_metal(), parent=root)
        for o in [root] + list(root.children_recursive):
            o['_vis_range'] = (37.65, b + 0.6)      # v9: with the set (was 39.0)


def _platform(S):
    """the bottom: a round test platform hung in the shaft on eight arms, rings of neon on it, the iris in its middle"""
    deck = M.panel_grid('plat_deck', tile=2.0, seam=0.05, base=(0.06, 0.063, 0.075), seam_col=(0.004, 0.004, 0.006), rough=0.35, metal=0.5, vary=0.3)
    blk = M.black_metal()
    tt = geo.empty('turntable', (CW.x, CW.y, 0))            # deck, rings, iris and word turn with us (see turn())
    A.set_seg(tt, 'rotation_euler', 37.6, 56.6, lambda b: (0, 0, turn(b)))
    geo.ring('plat_deck', R_IRIS + 1.6, R_PLAT - 0.2, 1.2, (0, 0, ZW - 0.6), mat=deck, seg=160, parent=tt)
    geo.ring('plat_rim', R_PLAT - 0.2, R_PLAT + 0.6, 1.6, (CW.x, CW.y, ZW - 0.6), mat=blk, seg=160)
    for i, (r, col, n, frac) in enumerate(((R_IRIS + 1.4, NEON_O, 1, 1.0), (R_IRIS + 4.5, M.BLUE, 30, 0.55), (R_IRIS + 9.0, (0.9, 0.95, 1.0), 40, 0.7),
                                           (R_IRIS + 14.0, NEON_O, 52, 0.5), (R_PLAT - 0.6, M.BLUE, 1, 1.0))):
        if n == 1:
            geo.torus(f'plat_ring{i}', r, 0.14, (0, 0, ZW + 0.02), mat=FX.pulse_mat(f'plat_neon{i}', col, 6.0, 40.0, beats=[B_PUNCH], decay=1.2,
                                                                                  b0=37.6, b1=56.6), seg=160, rseg=8, parent=tt)
        else:
            for k in range(n):
                a0 = 2 * math.pi * k / n
                a1 = a0 + 2 * math.pi * frac / n
                pts = [Vector((r * math.cos(a0 + (a1 - a0) * t / 6), r * math.sin(a0 + (a1 - a0) * t / 6), ZW + 0.03)) for t in range(7)]
                geo.curve_tube(f'plat_d{i}_{k}', [tuple(q) for q in pts], radius=0.09, mat=M.emit(f'plat_dash{i}', col, 7.0), res=6, parent=tt)
    for i in range(8):                                        # arms to the shaft wall
        a = 2 * math.pi * i / 8 + 0.2
        p0 = Vector((CW.x + (R_PLAT + 0.5) * math.cos(a), CW.y + (R_PLAT + 0.5) * math.sin(a), ZW - 0.6))
        dd = Vector((math.cos(a), math.sin(a), 0))
        p1 = p0 + dd * 10
        while (Vector((p1.x, p1.y, 0)) - Vector((SHAFT_C.x, SHAFT_C.y, 0))).length < SHAFT_R - 1:
            p1 += dd * 2
        p1.z += 14
        mid, d = (p0 + p1) / 2, p1 - p0
        geo.cyl(f'plat_arm{i}', 1.0, d.length, 12, tuple(mid), d.to_track_quat('Z', 'Y').to_euler(), blk)
    blade = M.panel_grid('iris_panel', tile=2.2, seam=0.08, base=(0.10, 0.105, 0.12), seam_col=(0.004, 0.004, 0.006), rough=0.35, metal=0.6, vary=0.25)
    ir = P.aperture('void_iris', R=R_IRIS + 1.0, radii=(0.5, 4.5, 8.0, 11.0), N=8, depth=0.9, mat=blade, loc=(0, 0, ZW - 0.45), parent=tt)

    def u(b):
        if M.ART and b >= CUT_CLOSED:
            return 0.06 + 2.85 * E.inout_cubic(E.prog(b, CUT_CLOSED, B_PUNCH + 0.17))
        if b < B_PUNCH - 0.4:
            return 0.08 + 0.04 * E.breathe(b, 2.0)
        if b < B_PUNCH - 0.06:                                # anticipation: it clenches
            return 0.08 - 0.07 * E.smooth(E.prog(b, B_PUNCH - 0.4, B_PUNCH - 0.06))
        return 0.01 + 2.9 * E.out_cubic(E.prog(b, B_PUNCH - 0.06, B_PUNCH + 0.35))
    P.animate_aperture(ir, u, 37.6, 56.6)
    pk = geo.light('plat_key', 'AREA', (CW.x, CW.y, ZW + 26), (0, 0, 0), energy=12000, color=(0.85, 0.9, 1.0), size=30, shadow=False)
    A.set_seg(pk.data, 'energy', 55.6, 57.3, lambda b: 12000 * (1 - E.smooth(E.prog(b, 55.7, 56.5))))     # v8: see the rims
    lt = geo.light('plat_punch', 'POINT', (CW.x, CW.y, ZW + 1.5), energy=0, color=M.ORANGE, radius=2.0)
    A.set_seg(lt.data, 'energy', B_PUNCH - 0.1, 47.0, lambda b: 1.6e4 * E.pulse(b, B_PUNCH, 0.05, 0.38), init=0.0)
    FX.burst('punch_spk', 260, (CW.x, CW.y, ZW + 0.5), b=B_PUNCH + 0.02, life=2.4, speed=18.0, spread=0.7, direction=(0, 0, 1.0),
             gravity=7.0, drag=0.8, size=0.08, mat=M.emit('punch_spark', M.ORANGE_HOT, 25.0), seed=5, box=(9.0, 9.0, 0.2))


def _cut_edge(i):
    right = Vector((_H.y, -_H.x, 0))
    centre = Vector((CW.x, CW.y, ZW + 0.35))
    return tuple(centre + right * x + _H * y for x, y in
                 (CUT_CORNERS[i], CUT_CORNERS[(i + 1) % 4]))


def _cut_fx(i, a, z):
    travel = z - a
    hub = geo.empty(f'cut_trace{i}', tuple(a), tuple(travel.to_track_quat('Z', 'Y').to_euler()))
    kerf = M.emit('exposed_kerf', (1.0, 0.20, 0.018), 3.0)
    seam = geo.cyl(f'cut_seam{i}', 0.039, travel.length, 10, (0, 0, travel.length / 2),
                   mat=kerf, parent=hub)
    # The line is heat in the stationary plate. Once it parts, only the hot chips travel with us.
    cool_end = CUT_CLOSED + 0.09
    def heat(b):
        return 1 - E.smooth(E.prog(b, CUT_CLOSED - 0.025, cool_end))
    if i == 0:
        FX.key_emit(kerf, CUT_START, cool_end, lambda b: 3.0 * heat(b))
    def trace_scale(b):
        width = heat(b)
        return (width, width, max(0.001, E.prog(b, CUT_START, CUT_CLOSED)))
    A.set_seg(hub, 'scale', CUT_START, cool_end, trace_scale, init=(1, 1, 0.001))
    seam['_vis_range'] = (CUT_START, cool_end)
    tip = geo.sphere(f'cut_tip{i}', 0.14, tuple(a), M.emit('cut_tip', (1.0, 0.80, 0.43), 7.5), 12, 8)
    A.set_seg(tip, 'location', CUT_START, CUT_CLOSED,
              lambda b: tuple(a.lerp(z, E.prog(b, CUT_START, CUT_CLOSED))))
    A.set_seg(tip, 'scale', CUT_START - 0.08, CUT_CLOSED + 0.06,
              lambda b: (E.smooth(E.prog(b, CUT_START - 0.08, CUT_START)) *
                         (1 - E.smooth(E.prog(b, CUT_CLOSED, CUT_CLOSED + 0.06))),) * 3, init=(0, 0, 0))
    # Fixed birth sites let each spray continue ballistically after the contact has moved on.
    for j in range(5):
        t = j / 4
        FX.burst(f'cut_chip{i}_{j}', 13, tuple(a.lerp(z, t)), b=CUT_START + t * (CUT_CLOSED - CUT_START),
                 life=0.32, speed=4, spread=0.75, direction=(0, 0, 1), gravity=9, size=0.033,
                 mat=M.emit('cut_chip', (1.0, 0.52, 0.13), 8), seed=300 + i * 5 + j)


CLEAR = 2.5        # v16 r4 (W11): how far off the ride a FREEDOM panel stays on its way in (m)


def _gap(start, home, b0):
    """the closest a panel flying in from start comes to the ride, over its flight in (the same motion as _freedom's
    loc before the word bursts)"""
    gap, b = 1e9, b0 - 0.1
    while b < min(b0 + 1.5, 44.5):
        pp = E.antic_spring(b - b0, response=0.9, damping=0.72, antic=0.05, antic_len=0.2) if b > b0 else 0.0
        h = CW.copy()
        h.z = home.z
        h += Matrix.Rotation(turn(b), 3, 'Z') @ Vector((home.x - CW.x, home.y - CW.y, 0))
        gap = min(gap, (start.lerp(h, pp) - path(b)).length)
        b += 1 / 36
    return gap


def _freedom(S):
    """FREEDOM in panels on the platform: they fly in off the void and lock into place as the word is sung, reading
    upright for the plunge (its top toward the plunge's heading); on 'Take' it bursts and falls through with us"""
    if not D.lyrics_enabled():
        return
    g = D.glyph_cells(8)
    W, H = g['w'], g['h']
    rnd = random.Random(8)
    # v11 (K1): with the shaft's light cold the pale salmon panels read white - the word is the one orange thing here, so it is orange
    glow = T.text_mat('word_panel_glow', (1.0, 0.4, 0.07) if M.ART else (0.93, 0.6, 0.47), emit_str=0.35 if M.ART else 0.0, emit_color=M.ORANGE, coat=0.4, rough=0.35)
    b_word = D.words(8)[1][3]
    centre = Vector((CW.x, CW.y, ZW + 0.22))
    up = Vector((_H.x, _H.y, 0))
    right = Vector((up.y, -up.x, 0))                       # looking straight down with this up, screen right is up x (0,0,-1)... = (u.y, -u.x)
    for n, (cx, cy, li) in enumerate(g['cells']):
        if li < 2:                                            # round 2 (H2): F and R are stored upside down in glyph_cells.json
            cy = H - 1 - cy
        home = centre + right * ((cx - W / 2 + 0.5) * CELL) - up * ((cy - H / 2 + 0.5) * CELL)
        a = rnd.uniform(0, 2 * math.pi)
        reach, rise = rnd.uniform(15, 40), rnd.uniform(15, 60)
        start = home + Vector((math.cos(a), math.sin(a), 0)) * reach + Vector((0, 0, rise))
        rot0 = Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-3, 3)))
        b0 = b_word - 1.0 + li * 0.1 + rnd.uniform(0, 0.3)
        # v16 r4 (W11, the user: "有一帧闪了橙光"): fd331's way in went through the lens at 42.06 and filled the frame with
        # orange. A panel that comes within CLEAR of the ride on its way in comes round from further along the platform
        # instead (the angle turns; nothing more is drawn from rnd, so every other panel keeps its flight).
        for turn_in in range(12):
            if _gap(start, home, b0) >= CLEAR:
                break
            a += 0.5
            start = home + Vector((math.cos(a), math.sin(a), 0)) * reach + Vector((0, 0, rise))
        if turn_in:
            print(f'[s05] W11: fd{n} comes in {0.5 * turn_in:.1f} rad further round (gap {_gap(start, home, b0):.1f} m)', flush=True)
        cube = geo.box(f'fd{n}', (CELL * 0.94, CELL * 0.94, CELL * 0.4), tuple(home), mat=glow, bev=0.04, seg=2)
        cube['glow'] = 0.0
        cube['alpha'] = 1.0
        d = home - centre
        kick = max(0.0, 1 - d.length / 12.0)
        x, y = d.dot(right), d.dot(up)
        core = abs(x) <= 2.6 and abs(y) <= 1.82 if M.ART else d.length < 3.2
        dirv = Vector((d.x, d.y, 0)).normalized() if d.length > 1e-3 else Vector((1, 0, 0))
        vel_ = dirv * (16 * kick + 1.5) * rnd.uniform(0.7, 1.3) + Vector((0, 0, -4.0 * kick))
        if core:                                              # the ones we hit are driven down ahead of us: we fall after them
            vel_ = dirv * rnd.uniform(3.0, 7.0) + Vector((0, 0, -rnd.uniform(30.0, 40.0)))
        fall_at = B_PUNCH + (-0.12 if core else (-0.03 if kick > 0 else 0.15 + 0.3 * rnd.random()))
        contact = None
        if M.ART:
            # Each tile uses the closest point on the exact same four tool paths as the beams.
            for i in range(4):
                a, z = _cut_edge(i)
                edge = z - a
                t = E.prog((home - a).dot(edge) / edge.length_squared, 0, 1)
                if (home.xy - a.lerp(z, t).xy).length <= CELL * 0.56:
                    hit = CUT_START + t * (CUT_CLOSED - CUT_START)
                    contact = hit if contact is None else min(hit, contact)
            if core:
                fall_at = CUT_CLOSED + 0.045 + 0.04 * abs(y) / 1.82
            if contact is not None:
                fall_at = contact + 0.10
                vel_ = dirv * 1.15 + Vector((0, 0, -8.5))

        def loc(b, start=start, home=home, b0=b0, vel_=vel_, fall_at=fall_at):
            if b < fall_at:
                pp = E.antic_spring(b - b0, response=0.9, damping=0.72, antic=0.05, antic_len=0.2) if b > b0 else 0.0
                h = CW.copy()
                h.z = home.z
                h += Matrix.Rotation(turn(b), 3, 'Z') @ Vector((home.x - CW.x, home.y - CW.y, 0))     # on the turntable
                if M.ART and b > 44.3:        # v12 (M2): during the hold the word strains at its mounts - a tremble that grows to the punch
                    ch_ = E.prog(b, 44.3, B_PUNCH) ** 2
                    h = h + Vector((math.sin(b * 61.0 + home.x * 3.1), math.cos(b * 53.0 + home.y * 2.7), 0.6 * math.sin(b * 47.0 + home.x)))* (0.045 * ch_)
                return tuple(start.lerp(h, pp))
            t = b - fall_at
            return tuple(home + vel_ * t + Vector((0, 0, -9.0 * t * t)))

        def rot(b, rot0=rot0, b0=b0, fall_at=fall_at, spin=Vector((rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(-8, 8))) * (0.3 + kick)):
            pp = E.spring(b - b0, 0.9, 0.8) if b > b0 else 0.0
            rr = rot0 * (1 - pp) + Vector((0, 0, turn(min(b, fall_at)) * pp))
            if b > fall_at:
                rr = rr + spin * (b - fall_at)
            return tuple(rr)
        A.set_seg(cube, 'location', b0 - 0.1, 47.6, loc, init=tuple(start))
        A.set_seg(cube, 'rotation_euler', b0 - 0.1, 47.6, rot, init=tuple(rot0))
        A.set_seg(cube, '["glow"]', b0, 47.6, lambda b, b0=b0, hit=contact, fall=fall_at:
                  1.2 * E.pulse(b, b0 + 0.85, 0.05, 0.5)
                  + 1.45 * E.smooth(E.prog(b, b_word, b_word + 0.4))
                  * (1 - 0.82 * E.smooth(E.prog(b, CUT_START - 0.25, CUT_START + 0.12)))
                  * (1 - E.smooth(E.prog(b, fall, fall + 0.4)))
                  + (3.2 * E.pulse(b, hit, 0.055, 0.18) if hit is not None else 0), init=0.0)
        cube['_vis_range'] = (b0 - 0.2, 47.6)


def _game(S):
    """more of the game hanging in the void along the helix: a hard light bridge we duck under, a ledge of turrets
    whose lasers find us, and a thermal discouragement beam relayed between redirection cubes across our path"""
    # hard light bridge: emitter on a chamber-sized block, a translucent blue span with chevrons along its edges
    p, f, r, u = frame_at(43.3)
    hd = Vector((f.x, f.y, 0)).normalized()
    across = Vector((-hd.y, hd.x, 0))
    c = p + Vector((0, 0, 2.6))
    bridge_m = M.emit('hard_light', (0.35, 0.7, 1.0), 2.2, alpha=0.45)
    edge_m = M.emit('hard_light_edge', (0.6, 0.85, 1.0), 9.0)
    yaw = math.atan2(across.y, across.x)
    geo.box('hlb', (60, 3.2, 0.06), tuple(c), (0, 0, yaw), bridge_m)
    for s in (-1, 1):
        geo.box(f'hlb_e{s}', (60, 0.08, 0.1), tuple(c + hd * (s * 1.6)), (0, 0, yaw), edge_m)
    for k in range(-14, 15):                                 # chevrons
        q = c + across * (k * 2.0)
        geo.box(f'hlb_ch{k}', (0.6, 0.12, 0.07), tuple(q), (0, 0, yaw + 0.6), edge_m)
    for s in (-1, 1):
        geo.box(f'hlb_em{s}', (3.0, 4.2, 3.0), tuple(c + across * (s * 31.5)), (0, 0, yaw), M.panel_grid('chamber_panel', tile=2.4, seam=0.05,
                base=(0.78, 0.78, 0.76), rough=0.5, vary=0.1), bev=0.1)
    # the turret ledge: a slab off a chamber wall beside the helix, four turrets tracking us with their lasers
    p, f, r, u = frame_at(43.9)
    out = Vector((p.x - CW.x, p.y - CW.y, 0)).normalized()
    base = p + out * 7.5 + Vector((0, 0, -1.5))
    tang = Vector((-out.y, out.x, 0))
    geo.box('ledge', (2.4, 12, 0.5), tuple(base + Vector((0, 0, -0.25))), (0, 0, math.atan2(tang.y, tang.x) - math.pi / 2), M.panel_grid(
        'ledge_m', tile=1.2, seam=0.03, base=(0.75, 0.75, 0.73), rough=0.5))
    for i in range(4):
        tp = base + tang * ((i - 1.5) * 2.6)
        tu = P.turret(f'ledge_tu{i}', tuple(tp), (0, 0, 0), laser_len=30.0)
        eye = tp + tu['body'].location
        emitter = tu['laser_root'].location.copy()
        a, z = _cut_edge(i)

        t_see = 42.9 + 0.17 * i                              # each one notices us in turn
        miss = Vector(((-1) ** i * 7.0, 3.0 * (i - 1.5), 5.0 - 2.0 * i))

        def aim(b, eye=eye, t_see=t_see, miss=miss, a=a, z=z):
            # a sweep toward us that overshoots, corrects and then holds a hair behind (a servo, not a string)
            lock = E.spring(b - t_see, 0.55, 0.5) if b > t_see else 0.0
            lag = 0.10 * (1 - E.smooth(E.prog(b, t_see + 0.8, t_see + 1.4)))
            us = path(b + 0.08 - lag) + miss * (1 - lock)
            if M.ART and b > 44.02:
                cut = a.lerp(z, E.prog(b, CUT_START, CUT_CLOSED))
                return us.lerp(cut, E.smooth(E.prog(b, 44.02, CUT_START - 0.075)))
            return us

        def body_rot(b, eye=eye, aim=aim, emitter=emitter):
            d = aim(b) - eye
            pitch = math.asin(emitter.z / max(d.length, abs(emitter.z) + 0.001)) - math.atan2(d.z, math.hypot(d.x, d.y))
            return (pitch, 0, math.atan2(d.x, -d.y))
        A.set_seg(tu['body'], 'rotation_euler', 42.8, 45.4 if M.ART else 44.8, body_rot)
        for side, hlf in tu['halves']:                        # the wings pop as it wakes: a small dip first, an overshoot, a settle
            A.set_seg(hlf, 'location', t_see - 0.5, t_see + 1.0,
                      lambda b, side=side, t_see=t_see: (side * 0.13 * E.antic_spring(b - (t_see - 0.25), 0.4, 0.5, 0.15, 0.12), 0, 0), init=(0, 0, 0))
        tu['light'].data.energy = 8.0
        def laser(b, eye=eye, aim=aim, emitter=emitter, t_see=t_see):
            length = math.sqrt(max(0, (aim(b) - eye).length_squared - emitter.z ** 2)) + emitter.y
            length *= E.smooth(E.prog(b, t_see - 0.1, t_see + 0.05))
            width = 1 - E.smooth(E.prog(b, CUT_CLOSED, CUT_CLOSED + 0.06)) if M.ART else 1
            return (width, max(0.001, length), width)
        A.set_seg(tu['laser_root'], 'scale', 42.6, 45.4 if M.ART else 44.8, laser, init=(1, 0.001, 1))
        if M.ART:
            _cut_fx(i, a, z)
        for o in [tu['root']] + list(tu['root'].children_recursive):
            o['_vis_range'] = (42.0, 45.4)
    # thermal discouragement beam: emitter -> three redirection cubes -> receiver, across the last turn of the helix
    p, f, r, u = frame_at(44.25)
    red = M.emit('relay_laser', (1.0, 0.06, 0.03), 16.0)
    wall_m = M.panel_grid('chamber_panel', tile=2.4, seam=0.05, base=(0.78, 0.78, 0.76), rough=0.5, vary=0.1)
    pts = [p + r * 19 + u * 4 + f * 1, p + r * 9 + u * 2 + f * 3, p - r * 9 + u * 1 + f * 6, p - r * 8 - u * 3 - f * 7, p - r * 20 - u * 5 - f * 9]
    for k, q in ((0, pts[0]), (1, pts[-1])):                 # emitter / receiver housings: a wall block with a socket
        d = (pts[1] - pts[0]).normalized() if k == 0 else (pts[-2] - pts[-1]).normalized()
        rot = d.to_track_quat('Z', 'Y').to_euler()
        geo.box(f'relay_blk{k}', (4.2, 4.2, 2.4), tuple(q - d * 1.5), rot, wall_m, bev=0.08)
        geo.cyl(f'relay_sock{k}', 0.42, 0.5, 20, tuple(q - d * 0.2), rot, M.black_metal())
        lens = geo.sphere(f'relay_eye{k}', 0.2, tuple(q), M.emit(f'relay_eye{k}', (1.0, 0.2, 0.1) if k == 0 else (1.0, 0.75, 0.3), 30.0), 16, 8)
        if k == 1:                                            # the receiver lights when the beam reaches it
            lens.scale = (0.01, 0.01, 0.01)
            A.set_seg(lens, 'scale', 43.6, 44.2, lambda b: (E.out_back(E.prog(b, 43.85, 44.0)),) * 3, init=(0.01, 0.01, 0.01))
    for i, q in enumerate(pts[1:-1]):
        cube = P.storage_cube(f'relay_cube{i}', 0.9, loc=tuple(q), rot=(0.3 * i, 0.2, 0.7 * i))
        root = cube if hasattr(cube, 'location') else cube.get('root')
        if root is not None:                                  # they hang there turning a little, as if just dropped in
            A.set_seg(root, 'rotation_euler', 42.0, 45.4, lambda b, i=i: (0.3 * i + 0.08 * math.sin(b * 1.3 + i), 0.2 + 0.06 * math.sin(b * 0.9 + 2 * i), 0.7 * i + 0.1 * math.sin(b * 0.7 + i)))
        fl = geo.sphere(f'relay_lens{i}', 0.3, tuple(q), M.emit('relay_lens', (1.0, 0.25, 0.1), 24.0), 16, 8)
        t_hit = 43.4 + 0.15 * (i + 1)
        fl.scale = (0.01, 0.01, 0.01)
        A.set_seg(fl, 'scale', t_hit - 0.1, 45.4, lambda b, t_hit=t_hit: ((0.9 + 0.9 * E.pulse(b, t_hit, 0.02, 0.3) + 0.08 * math.sin(b * 31.0)) * E.smooth(E.prog(b, t_hit - 0.03, t_hit)) + 0.01,) * 3,
                  init=(0.01, 0.01, 0.01))
    for i in range(len(pts) - 1):                             # each leg shoots out from its start when the leg before lands
        a_, b_ = pts[i], pts[i + 1]
        d = b_ - a_
        t_on = 43.4 + 0.15 * i
        piv = geo.empty(f'relay_piv{i}', tuple(a_), tuple(d.to_track_quat('Z', 'Y').to_euler()))
        beam = geo.cyl(f'relay_beam{i}', 0.03, d.length, 6, (0, 0, d.length / 2), (0, 0, 0), red, smooth=False, parent=piv)
        piv.scale = (1, 1, 0.001)
        A.set_seg(piv, 'scale', t_on - 0.05, t_on + 0.2, lambda b, t_on=t_on: (1, 1, max(0.001, E.out_cubic(E.prog(b, t_on, t_on + 0.14)))), init=(1, 1, 0.001))
        for o in (piv, beam):
            o['_vis_range'] = (t_on - 0.05, 45.4)


def _watchers(S):
    """v12 (L5): GLaDOS is absent from the fall, but it is her place. Seven security cameras hang beside the ride through
    the helix; each one finds us as we come, follows us past with a servo's lag and overshoot, and keeps looking after us."""
    spots = []
    for k, b in enumerate((42.2, 42.6, 43.0, 43.35, 43.7, 44.0, 44.25)):
        p, f, r, u = frame_at(b)
        side = 1 if k % 2 else -1
        pos = p + r * (side * 4.2) + Vector((0, 0, 1.6))
        spots.append((pos, Vector((-r.x * side, -r.y * side, 0))))

    def focus(b, i):
        t_see = (42.2, 42.6, 43.0, 43.35, 43.7, 44.0, 44.25)[i] - 0.9
        lock = E.spring(b - t_see, 0.5, 0.5) if b > t_see else 0.0
        pos, n = spots[i]
        return (pos + n * 4.0 + Vector((0, 0, -1.5))).lerp(path(b - 0.12), lock)
    P.security_cameras('ride_cam', spots, focus, 39.6, 48.0, hang=40.0, lens=30.0)


def _more(S):
    """round 2 (H3: "a bigger, more complex place"): the shaft as a working machine - lit windows in bands round its wall,
    lifts running up and down glass rails, fields of wall panels on arms that ripple in waves, great slow gear rings,
    cranes carrying panels across"""
    rnd = random.Random(505)
    blk = M.black_metal()
    # windows: bands of small lit panes on the wall (offices, observation rooms)
    win_m = [M.emit('shaft_win_a', (1.0, 0.82, 0.55), 2.2), M.emit('shaft_win_b', (0.7, 0.85, 1.0), 2.0)]
    n = 0
    for band in range(46):
        a0, z = rnd.uniform(0, 2 * math.pi), rnd.uniform(-330, 230)
        rows, cols = rnd.randint(1, 4), rnd.randint(6, 26)
        for rr in range(rows):
            for cc in range(cols):
                if rnd.random() < 0.25:
                    continue
                a = a0 + cc * 0.021
                geo.box(f'swin{n}', (0.3, 1.9, 1.3), (SHAFT_C.x + (SHAFT_R - 0.4) * math.cos(a), SHAFT_C.y + (SHAFT_R - 0.4) * math.sin(a), z + rr * 2.4),
                        (0, 0, a), win_m[band % 2])
                n += 1
    # lifts: a lit car on a pair of rails, each on its own slow cycle with eased stops
    car_m = M.emit('lift_car', (0.95, 0.97, 1.0), 4.0)
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.31
        x, y = SHAFT_C.x + (SHAFT_R - 3.0) * math.cos(a), SHAFT_C.y + (SHAFT_R - 3.0) * math.sin(a)
        for sgn in (-1, 1):
            geo.box(f'lift{i}_rail{sgn}', (0.3, 0.3, 880), (x - math.sin(a) * 1.6 * sgn, y + math.cos(a) * 1.6 * sgn, -80), (0, 0, a), blk)
        car = geo.empty(f'lift{i}', (x, y, 0), (0, 0, a))
        geo.box(f'lift{i}_body', (2.6, 2.8, 3.4), (0, 0, 0), mat=blk, parent=car, bev=0.1)
        geo.box(f'lift{i}_glass', (0.1, 2.2, 2.2), (-1.3, 0, 0.2), mat=car_m, parent=car)
        z0, z1, per, ph = rnd.uniform(-240, -60), rnd.uniform(-20, 160), rnd.uniform(9, 16), rnd.random()
        A.set_seg(car, 'location', 37.6, 56.6, lambda b, x=x, y=y, z0=z0, z1=z1, per=per, ph=ph:
                  (x, y, z0 + (z1 - z0) * E.inout_cubic(1 - abs(((b / per + ph) % 1.0) * 2 - 1))))
    # panel fields: the wall's panels on arms, breathing in travelling waves
    pm = M.panel_grid('field_panel', tile=2.4, seam=0.06, base=(0.72, 0.72, 0.70), rough=0.5, vary=0.15)
    for fi in range(9):
        a0, zc = rnd.uniform(0, 2 * math.pi), rnd.uniform(-190, 60)
        nx, nz = rnd.randint(6, 10), rnd.randint(4, 7)
        dirw = rnd.uniform(-1, 1)
        for ix in range(nx):
            for iz in range(nz):
                a = a0 + (ix - nx / 2) * 0.031
                out = Vector((math.cos(a), math.sin(a), 0))
                base = Vector((SHAFT_C.x, SHAFT_C.y, zc + (iz - nz / 2) * 3.7)) + out * (SHAFT_R - 1.0)
                pn = geo.box(f'pf{fi}_{ix}_{iz}', (0.25, 3.5, 3.5), tuple(base), (0, 0, a), pm, bev=0.04)
                geo.cyl(f'pf{fi}_{ix}_{iz}_arm', 0.18, 6.0, 6, (3.0, 0, 0), (0, math.radians(90), 0), blk, parent=pn)
                ph = ix * 0.35 * dirw + iz * 0.22 + fi

                def loc(b, base=base, out=out, ph=ph):
                    w = math.sin(b * 0.9 - ph)
                    reach = 2.6 + 2.2 * (0.5 + 0.5 * w) ** 2.0          # out quickly, back slowly
                    return tuple(base - out * reach)

                def rot(b, a=a, ph=ph):
                    return (0.10 * math.sin(b * 0.9 - ph + 0.9), 0.14 * math.cos(b * 0.9 - ph + 0.5), a)
                A.set_seg(pn, 'location', 37.6, 56.6, loc)
                A.set_seg(pn, 'rotation_euler', 37.6, 56.6, rot)
    # gear rings: toothed rings round the whole shaft, turning slowly in opposite senses
    for gi, (z, w) in enumerate(((-128, 0.05), (40, -0.04), (-230, 0.03), (140, 0.05))):
        hub = geo.empty(f'gear{gi}', (SHAFT_C.x, SHAFT_C.y, z))
        geo.ring(f'gear{gi}_ring', SHAFT_R - 9.0, SHAFT_R - 4.0, 2.4, (0, 0, 0), mat=blk, seg=160, parent=hub)
        for k in range(72):
            a = 2 * math.pi * k / 72
            geo.box(f'gear{gi}_t{k}', (3.2, 2.6, 2.4), ((SHAFT_R - 10.2) * math.cos(a), (SHAFT_R - 10.2) * math.sin(a), 0), (0, 0, a),
                    M.emit(f'gear_tooth{gi % 2}', NEON_O if gi % 2 else M.BLUE, 2.5) if k % 6 == 0 else blk, parent=hub)
        A.set_seg(hub, 'rotation_euler', 37.6, 56.6, lambda b, w=w: (0, 0, w * b))
    # cranes: beams across the shaft with a trolley carrying a hanging panel stack
    for ci, (z, a0, off) in enumerate(((-100, 0.6, 62), (-40, 2.3, -70), (70, 3.9, 40), (-175, 5.0, -35))):
        dirv = Vector((math.cos(a0), math.sin(a0), 0))
        nrm = Vector((-dirv.y, dirv.x, 0))
        c = Vector((SHAFT_C.x, SHAFT_C.y, z)) + nrm * off
        half = math.sqrt(max(1.0, SHAFT_R ** 2 - off ** 2))
        geo.box(f'crane{ci}', (2 * half, 1.6, 1.6), tuple(c), (0, 0, a0), blk)
        tr = geo.empty(f'crane{ci}_tr', tuple(c), (0, 0, a0))
        geo.box(f'crane{ci}_trolley', (4.0, 2.6, 1.2), (0, 0, -1.2), mat=blk, parent=tr)
        geo.cyl(f'crane{ci}_cable', 0.08, 12.0, 6, (0, 0, -7.8), mat=blk, parent=tr)
        load = geo.empty(f'crane{ci}_load', (0, 0, -13.8), parent=tr)
        for k in range(5):
            geo.box(f'crane{ci}_p{k}', (3.6, 3.6, 0.3), (0, 0, -k * 0.42), mat=pm, parent=load, bev=0.03)
        geo.box(f'crane{ci}_lamp', (0.5, 0.5, 0.2), (0, 0, -1.9), mat=M.emit('crane_lamp', M.ORANGE_HOT, 12.0), parent=tr)
        ph, per = rnd.random(), rnd.uniform(10, 15)
        span = half - 14

        def pos(b, c=c, dirv=dirv, ph=ph, per=per, span=span):
            return c + dirv * (span * math.sin(2 * math.pi * (b / per + ph)))
        A.set_seg(tr, 'location', 37.6, 56.6, lambda b, pos=pos: tuple(pos(b)))
        # the load swings behind the trolley's acceleration
        A.set_seg(load, 'rotation_euler', 37.6, 56.6, lambda b, ph=ph, per=per: (0, 0.22 * math.sin(2 * math.pi * (b / per + ph) - 0.5), 0.3 * math.sin(b * 0.37 + ph * 6)))


# ----------------------------------------------------------------------------- the rider's eye
def _up_hint(b, f, a):
    """a coaster rider's up: away from the felt gravity (world up pressed by the curve's acceleration), banked into the
    turns up to about 45 degrees; straight down, the track's heading is up (the word reads that way)"""
    if b >= B_H1 - 0.1:
        w = E.smooth(E.prog(b, B_H1 - 0.1, B_H1 + 0.3))
        hint = Vector((0, 0, 1)).lerp(Vector((_H.x, _H.y, 0)), w) if b < B_PUNCH else Vector((_H.x, _H.y, 0))
        if b > B_PUNCH:                                       # the pull-out toward the heading: the top comes back up
            hint = Vector((_H.x, _H.y, 0)).lerp(Vector((0, 0, 1)), max(0.0, min(1.0, f.dot(Vector((_H.x, _H.y, 0))))))
        return hint.normalized()
    ap = a - f * a.dot(f)
    g = Vector((0, 0, 1)) - f * f.z
    kap = 0.006 if B_H0 + 0.3 < b < B_H1 else 0.011        # banked hard into the swoops, gently round the word
    return (g + ap * kap).normalized() if (g + ap * kap).length > 1e-4 else Vector((0, 1, 0))


def _cam(S):
    k = S.key
    b = 40.5
    while b <= 46.0 + 1e-6:          # v16: the ride's own keys end here; TAIL6 takes over at 46.3
        p, v = path(b), vel(b)
        f = v.normalized()
        ahead = path(b + 0.5)
        if b < 41.45:                                         # over the crest the eyes run ahead of the car, down into the drop
            ahead = p + (path(b + 0.7) - p).normalized() * 20
        if B_H0 - 0.1 <= b <= B_H1:                           # round the helix the eyes keep finding the word
            ahead = ahead.lerp(Vector((CW.x, CW.y, ZW)), 0.36 * E.smooth(E.prog(b, B_H0 - 0.1, B_H0 + 1.3)))
        if b > B_H1:
            ahead = path(b + (0.35 if b <= B_PUNCH else 0.5))    # v16: the pull-out is anticipated a little further ahead
        if (ahead - p).length < 2.0:
            ahead = p + f * 3.0
        lens = (22.0 - 6.0 * E.smooth(E.prog(b, 40.9, 41.6)) + 1.5 * E.smooth(E.prog(b, 42.0, 42.8))
                - 2.0 * E.smooth(E.prog(b, 44.5, 45.2)))
        if b > B_PUNCH:                                       # v16: no zoom-in after the punch - wide (20 mm) into the run
            lens += (20.0 - lens) * E.smooth(E.prog(b, B_PUNCH, 46.0))
        up = _up_hint(b, (ahead - p).normalized(), acc(b))
        if 41.55 < b < 43.38:
            # The rider anticipates the bank. Average head directions across the crest; the car keeps its original speed.
            fs, us = Vector((0, 0, 0)), Vector((0, 0, 0))
            for dt, weight in ((-0.48, 1), (-0.24, 2), (0, 2), (0.24, 2), (0.48, 1)):
                t = b + dt
                pt = path(t)
                target = path(t + 0.5).lerp(Vector((CW.x, CW.y, ZW)),
                                             0.36 * E.smooth(E.prog(t, B_H0 - 0.1, B_H0 + 1.3)))
                direction = (target - pt).normalized()
                fs += direction * weight
                us += _up_hint(t, direction, acc(t)) * weight
            blend = E.smooth(E.prog(b, 41.55, 42.12)) * (1 - E.smooth(E.prog(b, 42.94, 43.38)))
            view = (ahead - p).normalized().lerp(fs.normalized(), blend).normalized()
            ahead = p + view * (ahead - p).length
            up = up.lerp(us.normalized(), blend).normalized()
        k(b, tuple(p), tuple(ahead), up=tuple(up), lens=lens, fstop=11 if b < 47.4 else 8,
          vel=tuple(v))
        b += 0.25
    # v16 (W2): the run to the board (S6 coordinates through the fixed exit), rolled into the turns
    for b, p, t, roll, lens, fs in TAIL6:
        k(b, tuple(from6(p)), tuple(from6(t)), lens=lens, fstop=fs, roll=roll, vel=tuple(vel(b)))


def _hoops(S):
    """v16 (W2): three neon hoops under the iris, threaded by the fall right after the punch - the rhythm of the plunge
    (one every ~0.22 beat, each flaring as we go through)"""
    for i, (b, rad, col) in enumerate(((45.42, 3.0, NEON_O), (45.64, 3.4, M.BLUE), (45.86, 3.9, NEON_O))):
        p, f, r, u = frame_at(b)
        root = geo.empty(f'hoop{i}', tuple(p))
        root.rotation_mode = 'QUATERNION'
        root.rotation_quaternion = f.to_track_quat('Z', 'Y')
        m = M.emit(f'hoop_neon{i}', col, 3.0)
        FX.key_emit(m, 44.0, b + 0.5, lambda x, b=b: 3.0 + 22.0 * E.pulse(x, b - 0.02, 0.03, 0.25))
        geo.torus(f'hoop{i}_neon', rad, 0.07, (0, 0, 0), mat=m, parent=root, seg=96, rseg=8)
        geo.torus(f'hoop{i}_frame', rad + 0.3, 0.16, (0, 0, 0), mat=M.black_metal(), parent=root, seg=72, rseg=8)
        for kk in range(4):                                  # four spokes out to the lower shaft's dark
            a = 2 * math.pi * kk / 4 + 0.3 * i
            geo.cyl(f'hoop{i}_sp{kk}', 0.12, 30, 6, (math.cos(a) * (rad + 15.3), math.sin(a) * (rad + 15.3), 0), (0, math.radians(90), a),
                    M.black_metal(), parent=root)
        for o in [root] + list(root.children_recursive):
            o['_vis_range'] = (44.0, b + 0.5)
