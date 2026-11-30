"""S4 (beats 31 .. 40.3): the cake.

A dark forgotten room; one spotlight on a Black Forest cake on a white pedestal. Vertigo dolly zoom
(dolly in / zoom out) keeps the cake the same size while the room stretches (L06 on the back wall).
Rat-Man scrawl 'the cake is a lie' on the left wall. 'shockingly' arrives with electric arcs; at 37.75 a
blue portal splashes open on the back wall; the camera rises over the candle and flies through the
word 'nice' into the portal (40.0) -> S5.
Local: origin = tunnel end plane center, +Y into the room, tunnel floor z=-3.5.
"""
import math
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

CAKE = Vector((0, 7.0, -2.45))     # top of pedestal
PORTAL_C = Vector((0, 11.93, 0.2))
PRX, PRY = 1.25, 2.1
B_OPEN = 37.75


def build(origin):
    S = stage.Set('S04_cake', 30.8, 40.4, origin)
    with S:
        _room(S)
        _cake(S)
        _radio(S)
        _portal(S)
        _cam(S)
        _arcs(S)
        _den_wall(S)
        _den(S)
        S.set_exit((PORTAL_C.x, 12.0, PORTAL_C.z))
    return S


def _room(S):
    old = M.pbr('old_panel', base=(0.55, 0.55, 0.53), rough=0.6, noise_rough=0.2, noise_scale=6, noise_color=0.9,
                bump=0.3, bump_scale=60)
    dark = M.pbr('old_dark', base=(0.03, 0.03, 0.032), rough=0.5, metal=0.4)
    # floor / ceiling / side walls
    geo.tiles('c_floor', 7, 7, 1.75, 0.04, 0.1, (0, 6, -3.5), (0, 0, 0), old, jitter=0.01, seed=7)
    geo.tiles('c_ceil', 7, 7, 1.75, 0.04, 0.1, (0, 6, 4.5), (math.pi, 0, 0), dark, seed=8)
    geo.tiles('c_left', 7, 5, 1.75, 0.04, 0.1, (-6, 6, 0.5), geo.axes_rot((0, 1, 0), (0, 0, 1)), old, jitter=0.01, seed=9)
    geo.tiles('c_right', 7, 5, 1.75, 0.04, 0.1, (6, 6, 0.5), geo.axes_rot((0, -1, 0), (0, 0, 1)), old, jitter=0.01,
              seed=10)
    # front wall around the 7x7 tunnel mouth
    for nm, loc, size in (('fw_l', (-4.75, -0.05, 0.5), (2.5, 0.1, 8)), ('fw_r', (4.75, -0.05, 0.5), (2.5, 0.1, 8)),
                          ('fw_t', (0, -0.05, 4.0), (7, 0.1, 1.0))):
        geo.box(nm, size, loc, mat=dark)
    # back wall with the (closed) portal hole
    S.wall = P.wall_with_hole('c_back', 12, 8, PRX, PRY, 0.0, PORTAL_C.z - 0.5, depth=0.12, mat=old,
                              loc=(0, 12.0, 0.5), rot=geo.axes_rot((1, 0, 0), (0, 0, 1)))
    # pedestal
    ped_m = M.glossy_white('pedestal')
    geo.cyl('pedestal', 0.55, 1.05, 96, (0, CAKE.y, -3.5 + 0.525), mat=ped_m, bev=0.03)
    geo.cyl('ped_ring', 0.57, 0.04, 96, (0, CAKE.y, CAKE.z - 0.06), mat=M.emit('ped_ring', (1, 0.8, 0.6), 2.0))
    # lighting: spot on the cake, cool rim, very low fill; haze
    geo.light('cake_spot', 'SPOT', (0.4, CAKE.y - 1.2, 4.2), geo.look_rot(CAKE - Vector((0.4, CAKE.y - 1.2, 4.2))),
              energy=650 if M.ART else 2600, color=(1.0, 0.9, 0.78), spot=22, blend=0.35, radius=0.15)      # v11 (K2): the candle carries it
    geo.light('cake_rim', 'SPOT', (-2.5, CAKE.y + 3, 1.5), geo.look_rot(CAKE - Vector((-2.5, CAKE.y + 3, 1.5))),
              energy=900, color=(0.55, 0.7, 1.0), spot=30, blend=0.6, radius=0.2)
    fill = geo.light('cake_fill', 'AREA', (0, 1.0, 3.8), geo.look_rot(Vector((0, 0.6, -1))), energy=25 if M.ART else 120, color=(0.7, 0.8, 1.0),
                     size=5, shadow=False)
    # v9 (G15): this set shows from 30.2 (margin 0.6) and its two shadowless lights lit the HA corridor's red end wall
    # through it - the wall jumped from 45 to 62 grey in one frame (f557, beat 30.17; measured with the lights off: 45.6).
    # They come up as the end wall opens onto this room instead.
    A.set_seg(fill.data, 'energy', 30.1, 32.6, lambda b: 120 * E.smooth(E.prog(b, 31.8, 32.5)), init=0.0)
    geo.box('cake_haze', (12, 12, 8), (0, 6, 0.5), mat=M.volume('haze_warm', (1, 0.95, 0.9), 0.011, 0.5))


_CK = [None]


def _cake(S):
    ck = P.cake('cake', loc=CAKE)
    _CK[0] = ck
    # the flame flickers (fbm), candle light follows
    A.set_seg(ck['flame'], 'scale', 30.8, 40.4, lambda b: (1 + 0.12 * E.fbm(b * 3, 5), 1 + 0.12 * E.fbm(b * 3, 9),
                                                          2.1 * (1 + 0.18 * E.fbm(b * 4, 2))))
    A.set_seg(ck['light'].data, 'energy', 30.8, 40.4, lambda b: 6 * (1 + 0.3 * E.fbm(b * 4, 2)))
    # the cake does a tiny 'nice' presentation: rotates slowly on the pedestal
    A.set_seg(ck['root'], 'rotation_euler', 30.8, 40.4, lambda b: (0, 0, 0.12 * (b - 30.8)))


def _portal(S):
    pr = P.portal('portal_blue_A', 'blue', PRX, PRY, loc=PORTAL_C + Vector((0, -0.07, 0)),
                  rot=geo.axes_rot((1, 0, 0), (0, 0, 1)))
    P.animate_portal_open(pr, S.wall, B_OPEN)
    # A single low-IOR pressure ring crosses the real view into the shaft and disappears into the blue lip.
    if M.ART:
        meniscus = M.glass('cake_portal_meniscus', (0.92, 0.97, 1.0), rough=0.065, ior=1.12)
        wave = geo.torus('cake_portal_wave', 1.0, 0.033, (0, 0, 0.008), mat=meniscus,
                         parent=pr['root'], seg=96, rseg=12)
        wave['_vis_range'] = (38.99, 39.79)
        def wave_scale(b):
            radius = max(0.001, E.smooth(E.prog(b, 38.99, 39.79)))
            return (PRX * radius, PRY * radius, 0.36 * radius)
        A.set_seg(wave, 'scale', 38.99, 39.79, wave_scale, init=(0.001,) * 3)
    # splash particles: a burst of tiny blue sparks from the rim when it opens
    rnd = random.Random(21)
    spark = M.emit('spark_blue', M.BLUE_HOT, 20.0)
    for i in range(40):
        a = rnd.uniform(0, 2 * math.pi)
        p0 = PORTAL_C + Vector((PRX * math.cos(a) * 0.3, -0.1, PRY * math.sin(a) * 0.3))
        v = Vector((math.cos(a) * rnd.uniform(1.5, 3.5), -rnd.uniform(0.5, 2.5), math.sin(a) * rnd.uniform(1.5, 3.5)))
        sp = geo.sphere(f'spark{i}', rnd.uniform(0.012, 0.03), p0, spark, 8, 6)
        t0 = B_OPEN + rnd.uniform(0.0, 0.15)

        def pos(b, p0=p0, v=v, t0=t0):
            t = max(0.0, b - t0)
            return tuple(p0 + v * (1 - math.exp(-t * 2.2)) / 2.2 * 1.4 + Vector((0, 0, -0.9 * t * t)))
        A.set_seg(sp, 'location', t0, t0 + 1.4, pos)
        A.set_seg(sp, 'scale', t0, t0 + 1.4, lambda b, t0=t0: (max(0.001, 1 - (b - t0) / 1.4),) * 3)
        sp['_vis_range'] = (t0, t0 + 1.4)
    # orange exit ring just behind the wall: the edge flips from blue to orange as we pass through
    ex = P.portal('portal_orange_A', 'orange', PRX, PRY, loc=PORTAL_C + Vector((0, 0.12, 0)),
                  rot=geo.axes_rot((1, 0, 0), (0, 0, 1)))
    P.animate_portal_open(ex, None, B_OPEN + 0.05)
    # Both portal lights cover the same wall and shaft. A coarser shadow page retains their broad penumbrae.
    for portal in (pr, ex):
        portal['light'].data.shadow_maximum_resolution = 0.004


def _cam(S):
    k = S.key
    ck = (0, CAKE.y, CAKE.z + 0.25)
    # vertigo: lens proportional to distance to the cake
    for b, y, z in ((32.5, 0.0, -1.25), (33.3, 1.7, -1.42), (34.1, 3.2, -1.58), (34.8, 4.25, -1.7)):      # v4: vertigo done by 35.4
        d = (Vector(ck) - Vector((0, y, z))).length
        k(b, (0, y, z), ck, lens=10.0 * d, fstop=5.6)
    # v5: slow pass over the cake (no dead stop), one rising arc to face the wall, and straight on through the portal -
    # no wind-up before the dash
    if M.ART:
        flame = (0.0, CAKE.y, CAKE.z + 0.47)
        k(35.4, (0.05, 4.6, -1.72), ck, lens=10.0 * (Vector(ck) - Vector((0.05, 4.6, -1.72))).length, fstop=4.5)
        k(36.3, (0.62, 5.0, -1.6), tuple(Vector(ck).lerp(Vector(flame), 0.5)), lens=48, fstop=3.2)
        k(37.2, (0.42, 5.6, -1.42), flame, lens=55, fstop=2.4)
    else:
        k(35.4, (0.05, 4.6, -1.72), ck, lens=10.0 * (Vector(ck) - Vector((0.05, 4.6, -1.72))).length, fstop=4.5)
        k(37.2, (0.12, 4.82, -1.66), ck, lens=10.0 * (Vector(ck) - Vector((0.12, 4.82, -1.66))).length, fstop=4.5)
    k(38.3, (0.5, 5.4, -0.45), PORTAL_C, lens=24, fstop=5.6)
    k(38.9, (0.42, 6.3, -0.15), PORTAL_C + Vector((0, 1, 0)), lens=23.5, fstop=6)
    k(39.4, (0.18, 8.9, 0.15), PORTAL_C + Vector((0, 3, 0)), lens=22, fstop=8)
    k(40.0, (0.0, 12.25, 0.2), PORTAL_C + Vector((0, 8, 0)), lens=20, fstop=8)
    C.accent(40.0, 1.6)     # v8 (G9): rush through the portal into the coaster's shaft


def _arcs(S):
    """electric arcs over the cake on L07's 3rd word (no letters): jagged tubes re-rolled every 2 frames + a strobe"""
    b = D.words(7)[1][2]
    arc_m = M.emit('arc_blue', M.BLUE_HOT, 30.0)
    rnd = random.Random(5)
    c0 = Vector((0.0, CAKE.y, CAKE.z + 0.9))
    for a in range(9):
        p = c0 + Vector((rnd.uniform(-1.5, -0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.9)))
        q = c0 + Vector((rnd.uniform(0.5, 1.5), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.9)))
        pts = [tuple(p.lerp(q, i / 13) + Vector((0, rnd.uniform(-0.06, 0.06), rnd.uniform(-0.22, 0.22) * math.sin(math.pi * i / 13))))
               for i in range(14)]
        arc = geo.curve_tube(f'arc{a}', pts, radius=0.007, mat=arc_m)
        t0 = b + a * 0.085
        arc['_vis_range'] = (t0, t0 + 0.1)
    lt = geo.light('arc_flash', 'POINT', tuple(c0), energy=0, color=M.BLUE_HOT, radius=0.3)
    A.set_seg(lt.data, 'energy', b - 0.1, b + 1.5, lambda x: 1400 * E.pulse(x, b, 0.01, 0.3) * (1.0 if int(x * 30) % 3 else 0.3))
    FX.burst('arc_spk', 60, tuple(c0), b=b, life=1.2, speed=3.5, spread=1.0, direction=(0, 0, 0.6), size=0.018,
             mat=M.emit('arc_spark', M.BLUE_HOT, 40.0), seed=17)


def _den_wall(S):
    """Rattmann's wall: the back wall around the place where the portal will open. Three scrawls are written while
    she sings L06; LIAR arrives on L07's 3rd word, a small heart on its last."""
    if not D.lyrics_enabled():
        return
    R = lambda tilt=0.0: geo.axes_rot((1, 0, tilt), (-tilt, 0, 1))
    y = 11.925
    w6, b6 = D.words(6)
    w7, b7 = D.words(7)
    pre = dict(b=0.0, dur=0.0)
    DD.place('w_cake', (-3.45, y, 2.75), R(0.05), 0.52, color=DD.RED, glow=1.0, **pre)
    DD.place('w_cake', (2.90, y, -1.38), R(-0.06), 0.33, b=b6[2], dur=1.45, color=DD.ORANGE, glow=0.90)
    DD.place('w_cake', (-3.25, y, -2.55), R(0.03), 0.29, b=b6[1], dur=1.05, color=DD.CHALK, glow=0.72)
    DD.place('w_cake', (3.45, y, 3.3), R(0.08), 0.42, b=b6[2], dur=0.8, color=DD.YELLOW, glow=1.0)
    DD.place('cake', (-2.06, y, -1.98), R(-0.04), 0.67, b=31.84, dur=1.25,
             color=DD.YELLOW, glow=1.05, density=1.65)
    DD.place('cube_heart', (2.12, y, -2.20), R(0.05), 0.66, b=b7[0], dur=1.35,
             color=DD.PINK, glow=0.83)
    DD.place('stickman', (-5.0, y, -0.85), R(0.0), 1.5, color=DD.CHALK, glow=0.8, **pre)
    DD.tally(9, (4.3, y, -0.45), (1, 0, 0), (0, 0, 1), 0.55, color=DD.CHALK, glow=0.8)
    DD.place('w_watch', (-3.1, y, 3.6), R(-0.03), 0.3, color=DD.BLUE, glow=1.2, **pre)
    DD.place('w_alive', (4.0, y, 0.2), R(-0.1), 0.26, color=DD.BLUE, glow=1.1, **pre)
    DD.place('eye', (5.1, y, 2.4), R(0.0), 0.7, color=DD.CHALK, glow=0.8, **pre)
    DD.place('w_liar', (-2.95, y, -1.2), R(0.07), 0.95, b=b7[2] + 0.02, dur=0.45, color=DD.RED, glow=2.4, density=2.0)
    DD.place('heart', (1.95, y, -1.0), R(-0.1), 0.42, b=b7[3], dur=0.5, color=DD.PINK, glow=2.2, density=2.0)
    DD.place('radio_rings', (2.75, y, -2.5), R(0.0), 0.7, b=33.0, dur=1.0, color=DD.CHALK, glow=0.8)
    # a dim, flickering wash so the drawings sit on a surface
    lt = geo.light('den_wash', 'AREA', (0, 9.6, 3.9), geo.look_rot(Vector((0, 1, -0.55))), energy=85, color=(1.0, 0.72, 0.42), size=6,
                   shadow=False)
    A.set_seg(lt.data, 'energy', 30.1, 40.4, lambda b: 85 * (1 + 0.25 * E.fbm(b * 3, 4)) * E.smooth(E.prog(b, 31.8, 32.5)), init=0.0)   # v9 (G15)


def _den(S):
    """what he left behind: bean cans, water jugs, a radio with a blinking LED, papers; candle smoke and dust."""
    rnd = random.Random(31)
    fz = -3.45
    tin = M.pbr('den_tin', (0.5, 0.5, 0.48), rough=0.3, metal=1.0)
    labels = [M.pbr(f'den_label{i}', c, rough=0.6) for i, c in enumerate(((0.5, 0.06, 0.03), (0.75, 0.5, 0.08), (0.08, 0.2, 0.4)))]
    spots = [(-2.6, 10.6), (-2.38, 10.72), (-2.5, 10.42), (-2.2, 10.5), (-2.75, 10.85), (-1.4, 11.2), (-3.4, 9.9), (1.2, 11.3)]
    for i, (x, yy) in enumerate(spots):
        geo.cyl(f'can{i}', 0.055, 0.12, 20, (x, yy, fz + 0.06), mat=tin, bev=0.004)
        geo.cyl(f'can{i}_l', 0.057, 0.085, 20, (x, yy, fz + 0.06), mat=labels[i % 3])
    geo.cyl('can_top', 0.055, 0.12, 20, (-2.49, 10.58, fz + 0.18), mat=tin, bev=0.004)        # one stacked
    geo.cyl('can_tip', 0.055, 0.12, 20, (-1.9, 10.9, fz + 0.055), (math.radians(90), 0, 0.6), mat=tin, bev=0.004)   # one on its side
    jug = M.pbr('den_jug', (0.5, 0.75, 0.9), rough=0.12, transmission=0.0, alpha=0.38, coat=0.6)
    for i, (x, yy) in enumerate(((3.4, 10.9), (3.85, 10.55), (3.0, 11.2))):
        geo.cyl(f'jug{i}', 0.15, 0.36, 24, (x, yy, fz + 0.18), mat=jug, bev=0.03)
        geo.cyl(f'jug{i}_n', 0.045, 0.08, 16, (x, yy, fz + 0.4), mat=M.pbr('den_cap', (0.1, 0.25, 0.6), 0.4))
    # radio on a crate
    dark = M.pbr('den_radio', (0.03, 0.03, 0.035), rough=0.45, metal=0.3)
    geo.box('crate', (0.6, 0.45, 0.4), (2.6, 11.3, fz + 0.2), (0, 0, 0.15), M.pbr('den_crate', (0.22, 0.17, 0.1), rough=0.8), bev=0.01)
    geo.box('radio', (0.34, 0.13, 0.2), (2.6, 11.28, fz + 0.5), (0, 0, 0.15), dark, bev=0.015)
    geo.cyl('radio_ant', 0.004, 0.42, 6, (2.74, 11.3, fz + 0.8), (0, 0.25, 0), mat=tin)
    led = FX.pulse_mat('den_led', M.RED, 0.3, 30.0, beats=[b for b in range(31, 41)], decay=0.35, b0=30.8, b1=40.4)
    geo.sphere('radio_led', 0.012, (2.5, 11.2, fz + 0.56), led, 8, 6)
    geo.cyl('radio_spk', 0.06, 0.01, 20, (2.66, 11.21, fz + 0.5), (math.radians(90), 0, 0.15), mat=M.pbr('den_spk', (0.08, 0.08, 0.08), 0.9))
    if M.ART:       # v13 (P11): a crowbar leaning on the crate in the Rat Man's den, in the dark at the edge of the candle light
        cb = geo.empty('den_crowbar', (2.2, 11.05, fz + 0.36), (0.0, math.radians(-17), 0.5))
        red = M.pbr('crowbar_red', (0.42, 0.04, 0.03), rough=0.45, metal=0.6)
        steel = M.pbr('crowbar_steel', (0.32, 0.32, 0.33), rough=0.35, metal=1.0)
        geo.cyl('den_crowbar_s', 0.011, 0.62, 10, (0, 0, 0), mat=red, parent=cb)
        geo.cyl('den_crowbar_hook', 0.011, 0.11, 10, (0.035, 0, 0.345), (0, math.radians(55), 0), mat=steel, parent=cb)
        geo.cyl('den_crowbar_tip', 0.011, 0.07, 10, (-0.012, 0, -0.335), (0, math.radians(-25), 0), mat=steel, parent=cb)
    # papers
    paper = M.pbr('den_paper', (0.7, 0.68, 0.6), rough=0.9)
    for i in range(16):
        x, yy = rnd.uniform(-4.6, -0.8), rnd.uniform(8.6, 11.6)
        geo.plane(f'paper{i}', 0.21, 0.297, (x, yy, fz + 0.012 + 0.002 * i), (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05),
                                                                            rnd.uniform(0, 6.28)), paper)
    # a thin smoke wisp from the candle, motes in the spotlight
    # v10 (G2): the smoke rises from the flame's own tip (v9's beads started 19 cm above it, out of a flame-less point in
    # the air) as a thread that curls and thins out (fx.smoke_wisp); it turns with the cake on its pedestal
    ck = _CK[0]
    sm = FX.smoke_wisp('candle_smoke', tuple(ck['wick'] + Vector((0, 0, 0.045))) if 'wick' in ck else (0, 0, 0.47), height=0.6,
                       parent=ck['root'], seed=2, strands=2)
    # round 2 (H19): the air does not turn with the cake - the thread stays put while the pedestal turns under it
    if sm is not None:
        A.set_seg(sm, 'rotation_euler', 30.8, 40.4, lambda b: (0, 0, -0.12 * (b - 30.8)))
    FX.dust('cake_dust', (3.2, 3.2, 7.0), 420, (0, CAKE.y, 0.6), radius=0.004, drift=(0.0, 0.0, -0.012), swirl=0.1, seed=6,
            mat=FX.dust_mat('cake_dustm', (1.0, 0.9, 0.75), 0.12))


def _radio(S):
    """B3: the original radio, thirty centimetres wide, on the near side of the cake pedestal."""
    from .. import p2
    p2.copy('radio', 'cake_radio', (-0.63, CAKE.y - 0.52, -3.5), (0, 0, -0.2), scale=0.30 / 0.4167957)
