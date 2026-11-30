"""S23 (beats 185.2 .. 193.4): the Excursion Funnel - v16.

v16 (W6, the user: "上升光柱的特效效果可以加强加多……光柱上升的时候速度冲击感不够强烈，可以拉长路径来铺垫加速度"):
the beam takes the camera earlier (185.2, as the island is still under us) and the climb is about twice as tall
(Z_TOP is derived from the speed profile, ~190 m). The speed builds the whole way - 10 m/beat when we are lifted off,
58 m/beat at 191.9 - then the funnel lets go and we coast up into the portal at 7 m/beat (the moon's float takes over).
The camera rides inside the beam near its edge, pitched ~60 degrees up across the axis, so the shaft wall streams past
on the far side of the frame; it turns straight up into the portal in the last beat.
v16 r5 (W15, the user: "上升的时候我希望有逐渐抬头直至顶端的过程"): r4 held the view at ~60 degrees up across the axis from
186.25 and turned straight up in the last beat (191.9-192.9). Now the head comes up the whole climb - 40 degrees as we
are lifted off (the 185.75 key is ~37), smoothly to straight up at the top (192.7) - and the frame's top swings to the
camera's outward side as the view nears vertical, as before.
v16 r5: we no longer float in at 185.2 - the jump from the edge of the floor (s22.JUMP) is caught by the beam as it fires
(184.6) and drawn in and up on one curve (cubic Hermite, s22's jump velocity -> the climb's V0 at B_RISE), the eyes going
from the island to the climb's first view.
Which beam (env WYG_FUNNEL): 'claude' = kit_funnel_claude (the user's pick, 2026-11-25; the default), 'astra' = kit_funnel_astra, 'a1r2' = v15's kit_funnel.
Which shaft (env WYG_SHAFT): 'astra' = kit_shaft (Astra, A3; accepted, the default), 'cylinder' = v15's cylinder stretched.
"""
import math
import os
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX

AX = Vector((0, 8.0, 0))
R_BEAM = 3.2
B_FIRE = 184.6
Z_FLOOR = -10.0
B_RISE, Z_RISE = 186.25, 8.0         # from here the climb is the speed profile below
B_PEAK, B_TOP = 191.9, 193.0
V0, VMAX, VEND = 10.0, 58.0, 7.0     # metres per beat


def speed(b):
    """vertical speed of the camera (m/beat) from B_RISE"""
    if b < B_PEAK:
        return V0 + (VMAX - V0) * E.prog(b, B_RISE, B_PEAK) ** 1.8
    return VEND + (VMAX - VEND) * (1 - E.prog(b, B_PEAK, B_TOP)) ** 2


_DB = 1 / 144
_ZTAB = [Z_RISE]
for _i in range(int(round((193.4 - B_RISE) / _DB))):
    _b = B_RISE + _i * _DB
    _ZTAB.append(_ZTAB[-1] + 0.5 * (speed(_b) + speed(_b + _DB)) * _DB)


def cam_z(b):
    """height of the camera on the climb (s23 local)"""
    if b <= B_RISE:
        return Z_RISE
    x = (b - B_RISE) / _DB
    i = min(int(x), len(_ZTAB) - 2)
    return _ZTAB[i] + (_ZTAB[i + 1] - _ZTAB[i]) * (x - i)


Z_TOP = round(cam_z(B_TOP) + 1.0, 2)


def build(origin):
    S = stage.Set('S23_funnel', 181.6, 193.4, origin, margin=0.1)
    with S:
        _beam(S)
        _cam(S)
        _floaters(S)
        _flotsam(S)
        pr = P.portal('fun_portal', 'blue', 3.4, 3.4, loc=(AX.x, AX.y, Z_TOP), rot=(math.pi, 0, 0))
        P.animate_portal_open(pr, None, 190.5)
        lamp = pr['light'].data
        A.tween(lamp, 'shadow_maximum_resolution', 192.62, 192.82, lamp.shadow_maximum_resolution, 0.005)
        S.set_exit((AX.x, AX.y, Z_TOP + 0.5), (0, 0, 180))
    print(f'[s23] v16 climb: Z_TOP {Z_TOP} m, beam {os.environ.get("WYG_FUNNEL", "claude")}, shaft {os.environ.get("WYG_SHAFT", "astra")}',
          flush=True)
    return S


def _beam(S):
    from .. import p2
    p2.copy('tractor_beam_emitter', 'fun_emitter', loc=(AX.x, AX.y, Z_FLOOR + 0.866),
            scale=(2.5, 2.5, 0.48), action='@forward')
    kind = os.environ.get('WYG_FUNNEL', 'claude')
    if kind == 'claude':
        from .kit_funnel_claude import build_funnel_fx
    elif kind == 'astra':
        from .kit_funnel_astra import build_funnel_fx
    else:
        from .kit_funnel import build_funnel_fx
    S.funnel_fx = build_funnel_fx(S, (AX.x, AX.y), Z_FLOOR, b_charge=184.0, b_fire=B_FIRE, z_top=Z_TOP)
    if os.environ.get('WYG_SHAFT', 'astra') == 'astra':
        from .kit_shaft import build_shaft
        S.shaft = build_shaft(S, (AX.x, AX.y), Z_FLOOR, Z_TOP)
        return
    wall = M.panel_grid('fun_wall', tile=3.0, seam=0.06, base=(0.04, 0.045, 0.06), seam_col=(0.004, 0.004, 0.006),
                        rough=0.35, metal=0.5, vary=0.3)
    import bmesh, bpy
    bmsh = bmesh.new()
    seg, Rw = 48, 16.0
    rings = [[bmsh.verts.new((AX.x + Rw * math.cos(2 * math.pi * i / seg), AX.y + Rw * math.sin(2 * math.pi * i / seg), z))
              for i in range(seg)] for z in (10.0, Z_TOP + 2)]
    for i in range(seg):
        j = (i + 1) % seg
        bmsh.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j]))
    me = bpy.data.meshes.new('fun_shaft')
    bmsh.to_mesh(me)
    bmsh.free()
    geo.obj('fun_shaft', me, mat=wall)
    for i in range(int((Z_TOP - 12) / 7.5)):
        geo.torus(f'fun_shaft_ring{i}', Rw - 0.3, 0.1, (AX.x, AX.y, 12 + i * 7.5),
                  mat=M.emit('fun_shaft_neon', M.DECOR if i % 2 else M.BLUE_HOT, 5.0), seg=96, rseg=6)


def _angle(b):
    """the helix: half a turn round the axis over the climb (ends with 'out' = +Y, as the moon's entry expects)"""
    return math.radians(-90) + math.pi * E.smooth(E.prog(b, B_RISE, 192.7))


def cam_pos(b):
    """camera position on the climb (b >= B_RISE)"""
    a = _angle(b)
    out = Vector((math.cos(a), math.sin(a), 0))
    r = 2.0 * (1 - E.smooth(E.prog(b, 191.9, 192.95)))
    return AX + out * r + Vector((0, 0, cam_z(b))), out


def _cam(S):
    k = S.key
    # v16 r5: caught in the air - from the end of s22's jump into the climb on one curve
    from .s22_disaster import jump_at, JUMP_END, EXIT
    pa, va = jump_at(JUMP_END)
    pa = pa - EXIT
    pb, _ = cam_pos(B_RISE)
    vb = Vector((0, 0, V0))
    T = B_RISE - JUMP_END
    for b in (184.85, 185.1, 185.4, 185.7, 186.0):
        s = (b - JUMP_END) / T
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s, -2 * s ** 3 + 3 * s * s, s ** 3 - s * s
        d00, d10, d01, d11 = 6 * s * s - 6 * s, 3 * s * s - 4 * s + 1, -6 * s * s + 6 * s, 3 * s * s - 2 * s
        p = pa * h00 + va * (T * h10) + pb * h01 + vb * (T * h11)
        v = (pa * d00 + va * (T * d10) + pb * d01 + vb * (T * d11)) / T
        w = E.smooth(E.prog(b, 184.7, 186.1))
        look_beam = AX + Vector((0, 0, Z_FLOOR + 6.0 + 10.0 * E.prog(b, 184.6, 185.4)))
        look_rise = pb + Vector((0, math.cos(math.radians(40)), math.sin(math.radians(40)))) * 16.0
        k(b, tuple(p), tuple(look_beam.lerp(look_rise, w)), lens=19.0 + 1.0 * w, fstop=11, vel=tuple(v))
    b = B_RISE
    while b < B_TOP - 1e-6:
        p, out = cam_pos(b)
        pitch = math.radians(40.0 + 50.0 * E.smoother(E.prog(b, B_RISE, 192.7)))   # v16 r5: the head comes up all the way
        tgt = p + (-out * math.cos(pitch) + Vector((0, 0, math.sin(pitch)))) * 16.0
        up_w = E.smooth(E.prog(math.degrees(pitch), 70.0, 90.0))
        up = (Vector((0, 0, 1)) * (1 - up_w) + out * up_w).normalized()
        lens = 20.0 - 3.0 * math.sin(math.pi * E.prog(b, 188.0, 192.6))   # a touch wider at full speed
        k(b, tuple(p), tuple(tgt), up=tuple(up), lens=lens, fstop=11, vel=(0, 0, speed(b)) if b > B_RISE + 0.2 else None)
        b += 0.25
    k(B_TOP, (AX.x, AX.y, Z_TOP - 1.0), (AX.x, AX.y + 0.001, Z_TOP + 20), up=(0, 1, 0), lens=20, fstop=11)
    k(193.4, (AX.x, AX.y, Z_TOP + 1.8), (AX.x, AX.y + 0.001, Z_TOP + 30), up=(0, 1, 0), lens=20, fstop=11)
    C.shake(186.0, 192.8, amp_pos=0.05, amp_rot=0.004, freq=0.6, seed=230)


def _lift(b, t0, speed):
    """沿用原有浮物的上升距离。"""
    t = b - t0
    if t <= 0:
        return 0.0
    tau = 0.5
    return speed * (t - tau * (1 - math.exp(-t / tau)))


def _floaters(S):
    rnd = random.Random(23)
    for n in range(14):
        ang0 = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.8, 2.6)
        z0 = rnd.uniform(-5, 20)
        speed = rnd.uniform(8, 13)
        cube = P.storage_cube(f'fc{n}', 0.8, companion=(n % 5 == 0), loc=(0, 0, 0))
        r0 = rnd.uniform(1.0, 5.4)                 # v15: on the emitter's island (the floor round it is gone)
        t0 = B_FIRE + 0.15 + 0.11 * n + 0.08 * r0

        def loc(b, ang0=ang0, rr=rr, r0=r0, t0=t0, speed=speed):
            w = E.smoother(E.prog(b, t0 - 0.25, t0 + 0.9))
            a = ang0 + max(0.0, b - t0) * 0.9
            r = r0 + (rr - r0) * w
            return tuple(AX + Vector((r * math.cos(a), r * math.sin(a), Z_FLOOR + 0.4 + _lift(b, t0, speed))))
        spin = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        A.set_seg(cube, 'location', 181.6, 193.4, loc, init=loc(181.6))
        A.set_seg(cube, 'rotation_euler', 181.6, 193.4, lambda b, spin=spin, t0=t0: tuple(spin * _lift(b, t0, 1.0)), init=(0, 0, 0))
    st = T.Style('InterDisplay-Black.ttf', 1.4, extrude=0.2, bevel=0.02,
                 mat=T.text_mat('fun_num', (1, 1, 1), emit_str=3.0, emit_color=M.BLUE_HOT, coat=0.5))
    for i in range(9):
        b_on = 186.0 + i * 0.75
        zc = cam_z(b_on + 0.9)                    # v16: hung where the camera will pass them (counting the climb)
        ang = rnd.uniform(0, 2 * math.pi)
        p = AX + Vector((1.2 * math.cos(ang), 1.2 * math.sin(ang), zc + 4))
        ln = T.make_line(f'num{i}', [str(i + 1)], st, loc=p, rot=(0, 0, 0))
        root = ln['root']
        A.set_seg(root, 'rotation_euler', 185.4, 193.4, lambda b, ang=ang: (math.radians(90), 0, ang + math.pi / 2 + 0.4 * (b - 185)))
        CM.entrance(ln, [b_on], 'pop', vis=(b_on - 0.2, 193.4), s0=0.1, flash=2.0)


def _flotsam(S):
    """沿用原有随行道具和井壁设施。"""
    import bmesh
    import bpy
    rnd = random.Random(55)
    blk = M.black_metal()

    def chair(name):
        root = geo.empty(name)
        m = M.pbr('chair_m', (0.5, 0.33, 0.12), rough=0.5)
        geo.box(name + '_s', (0.45, 0.45, 0.05), (0, 0, 0.45), mat=m, parent=root, bev=0.01)
        geo.box(name + '_b', (0.45, 0.05, 0.5), (0, 0.2, 0.72), mat=m, parent=root, bev=0.01)
        for sx in (-1, 1):
            for sy in (-1, 1):
                geo.cyl(f'{name}_l{sx}{sy}', 0.02, 0.45, 8, (sx * 0.19, sy * 0.19, 0.225), mat=blk, parent=root)
        return root

    def radio(name):
        root = geo.empty(name)
        geo.box(name + '_b', (0.5, 0.2, 0.3), (0, 0, 0), mat=M.pbr('fl_radio', (0.03, 0.03, 0.035), rough=0.4), parent=root, bev=0.02)
        geo.cyl(name + '_a', 0.006, 0.6, 6, (0.2, 0, 0.4), mat=blk, parent=root)
        geo.sphere(name + '_l', 0.02, (-0.18, -0.105, 0.08), FX.pulse_mat('fl_radio_led', M.RED, 0.5, 40.0, beats=[185 + i for i in range(9)],
                                                                             decay=0.3, b0=185.4, b1=193.4), 8, 6, parent=root)
        return root

    def potato(name):
        root = geo.empty(name)
        geo.sphere(name + '_b', 0.22, (0, 0, 0), M.pbr('potato', (0.3, 0.2, 0.09), rough=0.75), 20, 10, parent=root, scale=(1.35, 0.9, 0.8))
        geo.sphere(name + '_e', 0.06, (0, 0, 0.3), M.emit('potato_eye', M.GLADOS, 10.0), 12, 6, parent=root)
        return root
    makers = [lambda n: P.turret(n, (0, 0, 0), (0, 0, 0), laser_len=0.01)['root'], radio, chair, lambda n: P.cake(n, loc=(0, 0, 0))['root'], potato, chair,
              lambda n: P.turret(n, (0, 0, 0), (0, 0, 0), laser_len=0.01)['root'], lambda n: P.cake(n, loc=(0, 0, 0))['root'], radio, chair]
    for n, mk in enumerate(makers):
        root = mk(f'fl{n}')
        ang0 = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(1.0, 2.7)
        z0 = rnd.uniform(-2, 30)
        speed = rnd.uniform(7.5, 12)
        spin = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 1.2
        r0 = rnd.uniform(1.5, 5.4)                 # v15: on the emitter's island
        t0 = B_FIRE + 0.3 + 0.13 * n + 0.07 * r0

        def loc(b, ang0=ang0, rr=rr, r0=r0, t0=t0, speed=speed):
            w = E.smoother(E.prog(b, t0 - 0.25, t0 + 0.9))
            a = ang0 + max(0.0, b - t0) * 0.9
            r = r0 + (rr - r0) * w
            return tuple(AX + Vector((r * math.cos(a), r * math.sin(a), Z_FLOOR + 0.05 + _lift(b, t0, speed))))
        A.set_seg(root, 'location', 181.6, 193.4, loc, init=loc(181.6))
        A.set_seg(root, 'rotation_euler', 181.6, 193.4, lambda b, spin=spin, t0=t0: tuple(spin * _lift(b, t0, 1.0)), init=(0, 0, 0))
    hats = [185.5 + 0.5 * i for i in range(16)]
    for i in range(int((Z_TOP - 16) / 12.0) if os.environ.get('WYG_SHAFT', 'astra') != 'astra' else 0):
        z = 16.0 + i * 12.0
        geo.ring(f'fun_bal{i}', 13.0, 15.9, 0.3, (AX.x, AX.y, z), mat=blk, seg=64)
        geo.torus(f'fun_bal{i}_rail', 13.05, 0.05, (AX.x, AX.y, z + 1.1), mat=blk, seg=64, rseg=6)
        lm = FX.pulse_mat(f'fun_bal_l{i}', (1.0, 0.8, 0.5), 2.0, 40.0, beats=[h for k, h in enumerate(hats) if k % 7 == i], decay=0.4, b0=185.4, b1=193.4)
        bm = bmesh.new()
        for k in range(24):
            a = 2 * math.pi * k / 24
            r = bmesh.ops.create_cube(bm, size=0.25)
            for v in r['verts']:
                v.co += Vector((13.2 * math.cos(a), 13.2 * math.sin(a), 0))
        me = bpy.data.meshes.new(f'fun_bal{i}_l')
        bm.to_mesh(me)
        bm.free()
        geo.obj(f'fun_bal{i}_lights', me, (AX.x, AX.y, z - 0.25), mat=lm)
    for i in range(10 if os.environ.get('WYG_SHAFT', 'astra') != 'astra' else 0):
        a = 2 * math.pi * i / 10 + 0.2
        geo.cyl(f'fun_pipe{i}', 0.25 + 0.15 * (i % 3), Z_TOP - 6, 12, (AX.x + 15.4 * math.cos(a), AX.y + 15.4 * math.sin(a), (Z_TOP + 14) / 2), mat=blk)
