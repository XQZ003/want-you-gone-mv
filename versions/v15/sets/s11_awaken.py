"""s11 awaken."""







import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

FLOOR = -6.0
SHAFT = Vector((0, -3.4, 0))       # ring shaft axis (x, y); GLaDOS mount above
RING_Z0 = 9.8
RING_DZ = 3.2      # v8 (G3): was 1.6 - at 0.9 m/frame the camera moved half a ring spacing per frame: the rings strobed
NRING = 17
# v9 (G6, the user: "make this like a jump to light speed - an ever harder acceleration; keep the time, make the way
# longer; and the next place should grow out of a small point far away, not flash in"). The shaft is now a tube whose
# far mouth (the warehouse beyond) is a small bright point at the start; the camera's speed grows exponentially from
# 4.5 m/beat (98.3) to V_PEAK at the mouth (100.6), then it drops out of 'light speed' in S12's aisle and settles into
# the room's speed (S12 uses hyper_y()). The shaft grew from 40 m to Z_EXIT.
B_IN, Z_IN, V_IN = 98.3, 12.5, 4.5
B_OUT, V_PEAK = 100.6, 252.0        # round 2 (H5): the way is twice as long in the same time (was 100 m/beat, 71 m; now 142 m)
_K0 = math.log(100.0 / V_IN) / (B_OUT - B_IN)
_Z_OLD = Z_IN + V_IN / _K0 * (math.exp(_K0 * (B_OUT - B_IN)) - 1)       # v9's exit: the rings keep v9's layout, stretched onto the new length
K_ACC = math.log(V_PEAK / V_IN) / (B_OUT - B_IN)
Z_EXIT = Z_IN + V_IN / K_ACC * (math.exp(K_ACC * (B_OUT - B_IN)) - 1)
TUBE_R = 4.1


def hyper_z(b):
    """camera height on the shaft axis (this set's frame), 98.3 .. 100.6"""
    return Z_IN + V_IN / K_ACC * (math.exp(K_ACC * (b - B_IN)) - 1)


def build(origin):
    S = stage.Set('S11_awaken', 91.0, 100.6, origin, margin=0.0)
    with S:
        G = P.glados('G2', loc=(0, 0, 0), rot=(0, 0, math.pi), ceiling=9.5)
        # v8 (G7): she wakes - after the macro (from 92.4, the camera is a metre off by then) she lifts her head, follows
        # the camera round (it is on her local -X) and looks up after it as it cranes into the shaft
        from .. import act as ACT
        ACT.swing_rig(G)
        if M.ART:       # v11 (K3): a bigger waking - head up with a tilt, a look off to the side, back to us, then up after the camera
            ACT.perform(G, 91.0, 100.6, [(91.0, (0, 0, 0), None), (92.4, (-5, 4, -4), 2.0), (94.2, (-2, -2, -9), 2.2),
                                         (95.8, (-16, 0, -6), 1.8)], body=0.22, breath=0.6, seed=0.2, damping=0.85)      # v13 (P9): restrained
            ACT.saccades(G, 92.0, 100.6, seed=5, amp=1.2)
        else:
            ACT.perform(G, 91.0, 100.6, [(91.0, (0, 0, 0), None), (92.4, (-7, 5, -6), 1.5), (94.0, (-3, -4, -14), 1.4),
                                         (95.8, (-20, 0, -8), 1.3)], body=0.3, breath=0.8, seed=0.2)
        _hall(S)
        from .. import p2
        p2.copy('circle_shield', 'assembly_shield', loc=(-9, -7, FLOOR + 2.65), scale=0.7, action='@idle')
        _eye(G)
        _banks(S)
        _rings(S)
        _cam(S)
        _day(S)
        # next set: its +Y runs up the shaft, its +Z (up) = this set's +Y (the camera's up vector here)
        _tube(S)                   # v9 (G6)
        S.set_exit((SHAFT.x, SHAFT.y, Z_EXIT), geo.axes_rot((-1, 0, 0), (0, 0, 1)))
    return S


def _hall(S):
    wall = M.panel_grid('asm_wall', tile=3.0, seam=0.06, base=(0.05, 0.05, 0.055), seam_col=(0.004, 0.004, 0.005),
                        rough=0.4, metal=0.5, vary=0.35)
    geo.cyl('asm_floor', 22, 0.3, 96, (0, -2, FLOOR - 0.15), mat=wall)
    import bmesh, bpy
    bm = bmesh.new()
    seg, R = 72, 22.0
    rings = [[bm.verts.new((R * math.cos(2 * math.pi * i / seg), -2 + R * math.sin(2 * math.pi * i / seg), z))
              for i in range(seg)] for z in (FLOOR, 9.5)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j]))
    me = bpy.data.meshes.new('asm_wall')
    bm.to_mesh(me)
    bm.free()
    geo.obj('asm_wall', me, mat=wall)
    # ceiling with a round opening over the mount (the ring shaft)
    ceil = P.wall_with_hole('asm_ceil', 44, 44, 4.2, 4.2, SHAFT.x, SHAFT.y + 2, depth=0.3, mat=wall, loc=(0, -2, 9.5))
    ceil.data.shape_keys.key_blocks['open'].value = 1.0
    # scaffolding towers
    blk = M.black_metal()
    rnd = random.Random(4)
    for t in range(4):
        a = math.radians(40 + 95 * t)
        cx, cy = 6.5 * math.cos(a), -2 + 6.5 * math.sin(a)
        for sx in (-1, 1):
            for sy in (-1, 1):
                geo.box(f'scaf{t}{sx}{sy}', (0.08, 0.08, 15), (cx + sx * 0.6, cy + sy * 0.6, FLOOR + 7.5), mat=blk)
        for z in range(0, 15, 2):
            geo.box(f'scafh{t}{z}', (1.3, 0.06, 0.06), (cx, cy - 0.6, FLOOR + z), mat=blk)
            geo.box(f'scafv{t}{z}', (0.06, 1.3, 0.06), (cx + 0.6, cy, FLOOR + z), mat=blk)
    geo.box('asm_haze', (44, 44, 16), (0, -2, 1.75), mat=M.volume('haze_asm', (0.9, 0.93, 1.0), 0.006, 0.55))


def _eye(G):
    eye = G['eye']
    gm = eye['glow'].data.materials[0]
    # the S0 eye material is shared; S11 drives its own copy
    g2 = gm.copy()
    eye['glow'].data.materials[0] = g2
    # v5: the white we arrive in is this eye, wide open and burning; the iris closes over it (91.2 - 92.4), she sleeps,
    # and wakes on the word as before
    A.set_seg(g2.node_tree, M.socket_path('EM', 'Strength'), 90.5, 100.6,
              lambda b: 0.3 + 160.0 * (1 - E.smooth(E.prog(b, 90.9, 92.0))) ** 3 + 3.5 * E.smooth(E.prog(b, 94.3, 95.5))
              + 6 * E.pulse(b, 94.5, 0.03, 1.0))
    if M.ART:
        # v15 (V5): her face after waking. The lens hunts for focus as she comes to (it overshoots open, closes past, finds
        # it), settles to watch, and on L15's last word (98.25) opens slowly wider - she is thinking of forever
        from .. import act as ACT
        mood = ACT.iris_states([(90.5, 3.0, 1.0), (98.25, 3.35, 1.8)])
        base = lambda b: ((3.0 - 2.7 * E.smoother(E.prog(b, 91.15, 92.4))) if b < 94.3
                          else 0.3 + 2.8 * E.spring(b - 94.3, 0.8, 0.55)) + (mood(b) - 3.0)
        face = ACT.iris_score(base, hunts=[(95.1, 0.35), (96.0, 0.15)], blinks=[97.6])
        P.animate_aperture(eye['iris'], face, 90.5, 100.6)
    else:
        P.animate_aperture(eye['iris'], lambda b: (3.0 - 2.7 * E.smoother(E.prog(b, 91.15, 92.4))) if b < 94.3
                           else 0.3 + 2.8 * E.spring(b - 94.3, 0.8, 0.55), 90.5, 100.6)


def _banks(S):
    words, beats = D.words(15)
    blk = M.black_metal()
    rnd = random.Random(12)
    for k, b in enumerate(beats):
        a = math.radians(-150 + 60 * k + (15 if k % 2 else 0))
        r = 13.0
        p = Vector((r * math.cos(a), -2 + r * math.sin(a), FLOOR + 3.5 + 3.0 * (k % 3)))
        aim = Vector((0, -1.2, 1.0))
        d = (aim - p).normalized()
        rot = d.to_track_quat('Z', 'Y').to_euler()
        root = geo.empty(f'bank{k}', tuple(p), rot)
        geo.box(f'bank{k}_frame', (2.2, 1.5, 0.3), (0, 0, -0.2), mat=blk, parent=root, bev=0.03)
        lamp = T.text_emit_mat(f'bank_lamp', (0.95, 0.97, 1.0), 25.0)
        for i in range(3):
            for j in range(2):
                disc = geo.cyl(f'bank{k}_l{i}{j}', 0.3, 0.05, 32, ((i - 1) * 0.7, (j - 0.5) * 0.7, 0.0), mat=lamp, parent=root)
                disc['alpha'] = 1.0
                A.set_seg(disc, '["glow"]', 91, 100.6, lambda x, b=b, i=i: 0.0 if x < b - 0.02 else
                          (1.4 if x < b + 0.05 else (0.35 if x < b + 0.12 else 1.0)) * (0.9 + 0.1 * math.sin(x * 3 + i)),
                          init=0.0)
        sp = geo.light(f'bank{k}_spot', 'SPOT', tuple(p), geo.look_rot(d), energy=0, color=(0.95, 0.97, 1.0), spot=28,
                       blend=0.4, radius=0.6)
        A.set_seg(sp.data, 'energy', 91, 100.6, lambda x, b=b: 0.0 if x < b - 0.02 else
                  (7000 if x < b + 0.05 else (2000 if x < b + 0.12 else 4500)), init=0.0)


def _cam_z(b):
    """the camera's height on the shaft axis: the crane keys up to 98.3, hyper_z after"""
    if b >= B_IN:
        return hyper_z(b)
    ks = ((95.2, 1.4), (96.3, 5.0), (97.4, 8.6), (98.3, 12.5))
    if b <= ks[0][0]:
        return ks[0][1]
    for (b0, z0), (b1, z1) in zip(ks, ks[1:]):
        if b <= b1:
            return z0 + (z1 - z0) * (b - b0) / (b1 - b0)
    return ks[-1][1]


def _rings(S):
    rnd = random.Random(2)
    # v9 (G6): the rings run the whole (longer) tube; their spacing opens up with the speed (x1.07 per ring), so the
    # rate they flash past grows steadily instead of turning into a strobe
    zs, z, dz = [], RING_Z0, RING_DZ
    while z < _Z_OLD - 2.0:
        zs.append(z if z <= Z_IN else Z_IN + (z - Z_IN) * (Z_EXIT - Z_IN) / (_Z_OLD - Z_IN))
        z += dz
        dz *= 1.07
    for i, z in enumerate(zs):
        t = i / len(zs)
        col = (1.0 - 0.5 * t, 0.75 + 0.1 * t, 0.45 + 0.55 * t)
        rm = T.text_emit_mat(f'ring_m', (1, 1, 1), 1.0) if False else None
        ring = geo.torus(f'fring{i}', 3.2, 0.05, (SHAFT.x, SHAFT.y, z), mat=M.emit(f'fring_m{i % 8}', col, 6.0),
                         seg=96, rseg=8)
        # rings slowly counter-rotate in alternate directions; they 'breathe' outward as the camera passes
        if i < 8:
            if M.ART:
                m0 = M.emit(f'fring_m0_{i}', col, 6.0)
                ring.data.materials[0] = m0

                def ring0(x, i=i, z=z):
                    near = E.smooth(E.prog(z - _cam_z(x), 0.5, 2.6))          # gone as the lens reaches it (f1772: a white band)
                    return (9.0 + 26.0 * E.smooth(E.prog(x, 94.8, 96.0)) * max(0.0, 1 - ((x * 4 - i) % 8) / 2.5)) * near
                FX.key_emit(m0, 91, 100.6, ring0)
            else:
                FX.key_emit(ring.data.materials[0], 91, 100.6, lambda x, i=i: 3.0 + 26.0 * E.smooth(E.prog(x, 94.8, 96.0)) * max(
                    0.0, 1 - ((x * 4 - i) % 8) / 2.5))
        else:
            # v9 (preview): at speed the ring nearest the lens swept to the frame edge as a big bright band every few
            # frames (a strobe, f1806-1821). Each ring of the fast part dims as the camera closes on it.
            m_ = M.emit(f'fring_mf{i}', col, 6.0)
            ring.data.materials[0] = m_
            # (prev9b: a fixed 1.5-9 m fade was not enough - at 5 m/frame a ring crosses it in two frames and the 360-degree
            # shutter smears it into a band). The fade distance grows with the speed: gone 2.5 frames before we reach it.
            def ring_e(x, z=z):
                bb = min(max(x, B_IN), B_OUT)
                d0 = max(1.5, 2.5 * V_IN * math.exp(K_ACC * (bb - B_IN)) / 18.0)
                return 6.0 * E.smooth(E.prog(z - hyper_z(bb), d0, 3.0 * d0))
            FX.key_emit(m_, 97.5, 100.7, ring_e)
        A.set_seg(ring, 'rotation_euler', 94, 100.6, lambda x, i=i: (0.08 * math.sin(i * 0.7), 0.08 * math.cos(i * 0.5),
                                                                    (0.2 if i % 2 else -0.2) * (x - 94)))


def _cam(S):
    k = S.key
    # v5: we are 13 cm in front of her optic, looking into it (the light we pushed into in S09 is the light inside this
    # eye). The iris closes over it and we pull back - the mirror image of the film's first shot. No turn anywhere.
    k(91.3, (0.0, 0.13, 0.0), (0, -1, 0), lens=45, fstop=5.6, focus=0.12, stop=True)
    k(92.2, (0.08, 0.9, 0.12), (0, -0.6, 0.03), lens=42, fstop=4.0)
    k(93.2, (0.9, 2.9, 0.62), (0, -0.8, 0.5), lens=34, fstop=4.0)
    k(94.3, (2.2, 4.8, 1.2), (0, -0.8, 0.9), lens=30, fstop=4.0)
    k(95.2, (2.75, 5.35, 1.4), (0, -0.8, 1.0), lens=31, fstop=4.5)
    # crane up past her body, accelerating into the ring shaft
    k(96.3, (4.3, 4.6, 5.0), (0, -2.6, 5.6), lens=26, fstop=5.6)
    k(97.4, (2.3, 0.2, 8.6), (0, -3.4, 15), lens=24, fstop=8)
    k(98.3, (0.4, -2.7, 12.5), (0, -3.4, 40), up=(0, 1, 0), lens=22, fstop=8)
    # v9 (G6): exponential acceleration up the tube (dense keys follow hyper_z); the lens widens as we near light speed
    for b in [98.55 + 0.25 * i for i in range(8)] + [B_OUT]:
        z = hyper_z(b)
        k(b, (0.0, -3.4, z), (0, -3.4, z + 60), up=(0, 1, 0), lens=22 - 6 * E.smooth(E.prog(b, 99.3, B_OUT)), fstop=8)


def _tube(S):
    """v9 (G6): the shaft's wall - dark panels with dashed light strips running up it. Its far mouth frames the
    warehouse as a small bright point; the dashes and rings streak as the speed climbs."""
    import bmesh
    import bpy
    wall = M.panel_grid('tube_wall', tile=2.2, seam=0.05, base=(0.035, 0.037, 0.045), seam_col=(0.004, 0.004, 0.006),
                        rough=0.35, metal=0.5, vary=0.3)
    z0 = 9.9
    geo.cyl('tube', TUBE_R, Z_EXIT - z0, 96, (SHAFT.x, SHAFT.y, (Z_EXIT + z0) / 2), mat=wall, cap=False)
    bm = bmesh.new()
    rnd = random.Random(61)
    for i in range(16):
        a = 2 * math.pi * i / 16 + 0.1
        z = z0 + rnd.uniform(0, 3)
        while z < Z_EXIT - 1:
            ln = rnd.uniform(1.2, 3.5) * (1 + (z - z0) / 30)       # longer dashes further up
            m = Matrix.Translation(Vector((SHAFT.x + (TUBE_R - 0.06) * math.cos(a), SHAFT.y + (TUBE_R - 0.06) * math.sin(a), z + ln / 2)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((0.04, 0.09, ln, 1)))
            z += ln + rnd.uniform(1.5, 4.0) * (1 + (z - z0) / 30)
    me = bpy.data.meshes.new('tube_dash')
    bm.to_mesh(me)
    bm.free()
    dm = M.emit('tube_dash', (0.75, 0.85, 1.0), 4.0)
    geo.obj('tube_dash', me, mat=dm)
    FX.key_emit(dm, 96.0, 100.6, lambda b: 0.5 + 5.5 * E.smooth(E.prog(b, 97.4, 99.6)))


def _day(S):
    """the day they switched her on: a banner still hangs behind her (period signage), sparks fly from every floodlight
    bank as it slams on, dust hangs in the beams."""
    words, beats = D.words(15)
    # sparks from each bank (same layout as _banks)
    for k, b in enumerate(beats):
        a = math.radians(-150 + 60 * k + (15 if k % 2 else 0))
        p = (13.0 * math.cos(a), -2 + 13.0 * math.sin(a), FLOOR + 3.5 + 3.0 * (k % 3) - 0.4)
        FX.burst(f'bank_spk{k}', 80, p, b=b, life=1.8, speed=4.5, spread=0.9, direction=(-math.cos(a) * 0.6, -math.sin(a) * 0.6, 0.2),
                 gravity=9.0, drag=0.7, size=0.04, mat=M.emit('bank_spark', M.ORANGE_HOT, 50.0), seed=20 + k)
    # the banner: hung between two scaffold poles behind her, facing the camera
    cloth = M.pbr('banner_cloth', (0.72, 0.68, 0.55), rough=0.9, noise_color=0.5, noise_scale=6)
    c = Vector((0.4, -8.6, 3.1))
    bn = geo.plane('banner', 9.2, 1.5, c, (math.radians(90), 0, math.pi), cloth, sub=12)
    for v in bn.data.vertices:                     # a little sag and ripple
        v.co.z = 0.12 * math.sin(v.co.x * 1.3) + 0.05 * math.sin(v.co.x * 3.7 + 1.0)
        v.co.y -= 0.16 * (1 - (v.co.x / 4.6) ** 2)
    geo.subsurf(bn, 1)
    ink = T.text_mat('banner_ink', (0.04, 0.03, 0.025), emit_str=0.0, rough=0.8)
    st = T.Style('BarlowCondensed-Bold.ttf', 1.0, mat=ink)
    msg = ['BRING', 'YOUR', 'DAUGHTER', 'TO', 'WORK', 'DAY']
    st.size = 8.2 / st.font.width(' '.join(msg))
    T.make_line('banner_txt', msg, st, loc=c + Vector((0, 0.12, -0.38)), rot=(math.radians(90), 0, math.pi))
    blk = M.black_metal()
    for sx in (-1, 1):
        geo.cyl(f'banner_pole{sx}', 0.05, 12.0, 12, (c.x + sx * 4.7, c.y, FLOOR + 6.0), mat=blk)
        FX.cable(f'banner_rope{sx}', (c.x + sx * 4.6, c.y, c.z + 0.75), (c.x + sx * 4.7, c.y, c.z + 1.3), 0.02, 0.01)
    # potato-battery cards pinned under it, in a child's crayon
    for i, (dx, col) in enumerate(((-3.0, DD.ORANGE), (-1.1, DD.BLUE), (0.9, DD.GREEN), (2.9, DD.RED))):
        cc = c + Vector((dx, 0.02, -1.55))
        geo.plane(f'card{i}', 0.9, 1.0, cc, (math.radians(90), 0, math.pi + 0.06 * (i - 1.5)), M.pbr('card_paper', (0.8, 0.78, 0.7), 0.9))
        DD.place('potato', cc + Vector((0, 0.01, 0.0)), geo.axes_rot((-1, 0, 0.06 * (i - 1.5)), (0.06 * (i - 1.5), 0, 1)), 0.82, b=0.0,
                 dur=0.0, color=tuple(x * 0.55 for x in col), glow=0.0, density=2.6)
    FX.dust('asm_dust', (16, 16, 12), 800, (0, 0, 1.0), radius=0.009, drift=(0.0, 0.0, -0.01), swirl=0.2, seed=31,
            mat=FX.dust_mat('asm_dustm', (0.9, 0.95, 1.0), 0.12))
