"""S3 (beats 23.5 .. 32.5): the laughing corridor.

Enter through the flipped door at full dash speed into a blinding white 7x7 m panel tunnel lined with
embossed 'HA' glyphs that light up in waves on the 8ths (the walls laugh). L04 words hang in the
tunnel. At 28.25 (L05) everything cuts to black; the camera slams to a stop with an overshoot; L05 is
typed in red with hard cuts, no easing (deadpan). 31-32: the end wall splits open -> S4.
Local frame: origin at the door plane center, +Y down the tunnel, floor at z=-3.5.
"""
import math
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

L = 40.0       # tunnel length
HW = 3.5       # half width / half height
B_CUT = 28.25  # blackout


def build(origin):
    S = stage.Set('S03_ha', 23.3, 32.6, origin)
    _SET[0] = S
    with S:
        _tunnel(S)
        _ha_wall(S)
        _cam(S)
        _scrawls(S)
        _end_wall(S)
        _aftermath(S)
        S.set_exit((0, L, 0))
    return S


def _tunnel(S):
    white = M.panel_white('tunnel_white')
    seam = M.pbr('tunnel_seam', base=(0.05, 0.05, 0.055), rough=0.6)
    n = int(L / 1.75)
    # walls: left, right (facing inward), floor, ceiling
    pulses = [24.25 + 0.5 * i for i in range(9)]
    _, fc = FX.panel_field('t_floor', 4, n, 1.75, 0.035, 0.1, (0, L / 2, -HW), (0, 0, 0), mat=white, radial=False, direction=(0, 1),
                           origin=(0, -L / 2), wavelength=7.0, tilt=0.7, seed=2)
    FX.ripple(fc, pulses, 23.3, 32.6, amp=0.2, travel=0.5, hold=0.7)
    _, cc = FX.panel_field('t_ceil', 4, n, 1.75, 0.035, 0.1, (0, L / 2, HW), (math.pi, 0, 0), mat=white, radial=False, direction=(0, -1),
                           origin=(0, L / 2), wavelength=7.0, tilt=0.7, seed=3)
    FX.ripple(cc, [p + 0.12 for p in pulses], 23.3, 32.6, amp=0.32, travel=0.5, hold=0.7)
    geo.tiles('t_left', n, 4, 1.75, 0.035, 0.1, (-HW, L / 2, 0), geo.axes_rot((0, 1, 0), (0, 0, 1)), white,
              jitter=0.004, seed=4)
    geo.tiles('t_right', n, 4, 1.75, 0.035, 0.1, (HW, L / 2, 0), geo.axes_rot((0, -1, 0), (0, 0, 1)), white,
              jitter=0.004, seed=5)
    # dark backing so seams read as lines
    for nm, loc, size in (('bk_f', (0, L / 2, -HW - 0.08), (2 * HW, L, 0.05)), ('bk_c', (0, L / 2, HW + 0.08), (2 * HW, L, 0.05)),
                          ('bk_l', (-HW - 0.08, L / 2, 0), (0.05, L, 2 * HW)), ('bk_r', (HW + 0.08, L / 2, 0), (0.05, L, 2 * HW))):
        geo.box(nm, size, loc, mat=seam)
    # ceiling light strips along the corners + area lights
    strip_m = M.emit('tunnel_strip', (0.95, 0.97, 1.0), 12.0)
    strips = []
    for sx in (-1, 1):
        strips.append(geo.box(f'strip{sx}', (0.12, L, 0.06), (sx * (HW - 0.35), L / 2, HW - 0.1), mat=strip_m))
    lights = []
    for i in range(6):
        y = 4 + i * 9
        lights.append(geo.light(f't_area{i}', 'AREA', (0, y, HW - 0.3), (0, 0, 0), energy=900, color=(0.95, 0.97, 1.0),
                                size=3.0, shadow=False))
    # blackout: strips & lights die at B_CUT with a short electrical flicker
    def lvl(b):
        if b < B_CUT - 0.05:
            return 1.0
        d = b - (B_CUT - 0.05)
        flick = 1.0 if int(d * 24) % 3 == 0 else 0.25
        return max(0.0, (1 - E.smooth(d / 0.35))) * flick
    A.set_seg(strip_m.node_tree, M.socket_path('EM', 'Strength'), 23, 32.6, lambda b: 12.0 * lvl(b) + 0.0)
    for lt in lights:
        A.set_seg(lt.data, 'energy', 23, 32.6, lambda b: 900 * lvl(b))
    # one red emergency light stays on after the cut
    red = geo.light('t_red', 'SPOT', (0, L - 9.0, HW - 0.3), geo.look_rot(Vector((0, 0.7, -0.45))), energy=0, color=M.RED,
                    spot=95, blend=0.9, radius=0.3)
    A.set_seg(red.data, 'energy', B_CUT, 32.6, lambda b: 650 * E.smooth(E.prog(b, B_CUT + 0.25, B_CUT + 0.9)))


_SET = [None]
END = {}


def _cam_y_of(b):
    """camera position at beat b in this set's local coordinates"""
    ks = sorted(C.KEYS, key=lambda k: k.b)
    return _SET[0].M.inverted() @ C.evaluate(b, ks)['pos']


def _ha_wall(S):
    """76 embossed HA glyphs; each lights and wobbles when the laugh wave passes."""
    if not D.lyrics_enabled():
        return
    ha_m = T.text_mat('ha_mat', (0.02, 0.02, 0.022), emit_str=0.0, emit_color=M.GLADOS, coat=0.8, rough=0.25)
    st = T.Style('InterDisplay-Black.ttf', 1.45, extrude=0.16, bevel=0.014, mat=ha_m)
    # laugh pulses: every 8th note from 24.25 to B_CUT, accents on word onsets
    words, beats = D.words(4)
    pulses = [24.25 + 0.5 * i for i in range(int((B_CUT - 24.25) / 0.5) + 1)]
    accents = set(round(b * 4) / 4 for b in beats)
    k = 0
    for side in (-1, 1):
        for row, z in enumerate((-1.45, 1.35)):
            for i in range(12):
                y = 2.2 + i * 3.1 + (1.55 if row else 0)
                x = side * (HW - 0.06)
                # glyph faces the tunnel axis
                rot = Matrix((Vector((0, -side, 0)), Vector((0, 0, 1)), Vector((-side, 0, 0)))).transposed().to_euler()
                piv = geo.empty(f'ha_{k}', (x, y, z), rot)
                ln = T.make_line(f'ha_{k}_t', ['HA'], st, loc=(0, -0.45, 0), parent=piv)
                g = [L_.glyph for L_ in T.all_letters(ln) if L_.glyph]

                def wave(b, y=y, row=row, side=side):
                    s = 0.0
                    for p in pulses:
                        if p > b:
                            break
                        # the wave travels down the tunnel from the camera at 45 m/beat
                        cy = 8.0 + (p - 24.0) * 6.0
                        dl = p + max(0.0, (y - cy)) / 45.0 + (0.06 if row else 0.0)
                        amp = 1.0 if round(p * 4) / 4 in accents else 0.55
                        s = max(s, amp * E.pulse(b, dl, 0.03, 0.45))
                    if b > B_CUT:
                        s *= max(0.0, 1 - (b - B_CUT) / 0.2)
                    return s
                for gl in g:
                    A.set_seg(gl, '["glow"]', 24.0, B_CUT + 0.3, lambda b, w=wave: 4.5 * w(b), init=0.0)
                A.set_seg(piv, 'scale', 24.0, B_CUT + 0.3, lambda b, w=wave: (1 + 0.18 * w(b),) * 3)
                wob = Matrix.Rotation(0.0, 3, 'Z')
                A.set_seg(piv, 'rotation_euler', 24.0, B_CUT + 0.3,
                          lambda b, w=wave, rot=rot, k=k: (rot.to_matrix() @ Matrix.Rotation(
                              (0.14 if k % 2 else -0.14) * w(b), 3, 'Z')).to_euler())
                k += 1


def _cam(S):
    k = S.key
    fw = (0, 12, 0)
    k(24.5, (0, 7.0, 0.2), (0, 19, 0.2), lens=22, fstop=8)
    k(25.0, (0.1, 12.0, 0.3), (0, 24, 0.1), lens=22, fstop=8)
    k(25.75, (0.1, 17.5, 0.2), (0, 29, 0.1), lens=23, fstop=8)
    k(26.75, (-0.1, 23.0, 0.0), (0, 35, 0.0), lens=24, fstop=8)
    k(27.6, (0.0, 27.8, -0.1), (0, 40, 0.0), lens=26, fstop=8)
    # v5: no slam / overshoot. The lights die and the camera simply runs out of speed: it keeps creeping forward in the
    # dark (never a dead stop), then picks the speed back up toward the end wall.
    k(B_CUT, (0.0, 32.6, 0.0), (0, 46, 0.0), lens=28, fstop=8)
    k(29.2, (0.0, 34.6, 0.0), (0, L, 0.0), lens=29, fstop=5.6)
    k(30.9, (0.0, 37.7, -0.1) if M.ART else (0.0, 35.5, 0.0), (0, L, -0.1), lens=30, fstop=5.6)
    k(32.0, (0.0, 39.0, -0.2), (0, 50, -0.8), lens=40, fstop=5)

    # the laugh: a soft sway with the walls (pure sines - the old |sin| bounce had a corner on every 8th)
    def bob(b):
        if b < 24.2 or b > B_CUT + 0.6:
            return None
        w = E.window(b, 24.2, B_CUT + 0.6, 0.8, 0.9)
        return {'pos': Vector((0, 0, 0.03 * w * math.sin(2 * math.pi * b))), 'roll': 0.7 * w * math.sin(math.pi * b)}
    C.layer(bob)


def _end_wall(S):
    """end wall splits in two and slides apart (31.0-31.9) revealing the cake room."""
    white = M.panel_white('tunnel_white')
    for sx in (-1, 1):
        half = geo.tiles(f'end_{sx}', 2, 4, 1.75, 0.035, 0.12, (sx * HW / 2, L, 0), (math.radians(90), 0, 0), white)
        END[sx] = half
        A.set_seg(half, 'location', 30.9, 32.6,
                  lambda b, sx=sx: (sx * HW / 2 + sx * 3.6 * E.inout_cubic(E.prog(b, 31.0, 31.9)), L, 0))


def _scrawls(S):
    """Rattmann's crayon laughter: one scrawl per 8th-note laugh pulse on each wall, drawn on just ahead of the camera."""
    cols = [tuple(c * 0.45 for c in col) for col in (DD.RED, DD.BLUE, DD.ORANGE, DD.PINK, DD.GREEN, DD.RED, DD.BLUE, DD.ORANGE)]
    motifs = ('w_haha', 'w_ha', 'w_hahaha', 'w_haha', 'w_ha', 'w_haha', 'w_hahaha', 'w_ha')
    pulses = [24.25 + 0.5 * i for i in range(8)]
    for j, p in enumerate(pulses):
        y = _cam_y_of(p + 0.35).y + 7.5
        for side in (-1, 1):
            k = j * 2 + (side > 0)
            hi = (k % 3 == 0)
            z = 2.55 if hi else (-0.05 if k % 2 else 0.1)
            yy = y + (1.6 if side > 0 else 0.0)
            if yy > L - 1.5:
                continue
            rot = geo.axes_rot((0, -side, 0), (0.07 * ((k * 7) % 5 - 2), 0, 1))
            DD.place(motifs[k % 8], (side * (HW - 0.115), yy, z), rot, 0.8 if hi else 1.25, b=p - 0.05 + 0.12 * (side > 0),
                     dur=0.42, color=cols[(k * 3) % 8], glow=0.0, density=3.0)


def _aftermath(S):
    """after the blackout: a red beacon turning, sparks from a dead light strip, dust settling, one small sad face."""
    hub = geo.empty('beacon', (0, L - 7.0, HW - 0.45))
    for i in range(2):
        lt = geo.light(f'beacon_l{i}', 'SPOT', (0, 0, 0), (math.radians(78), 0, math.pi * i), energy=0.0, color=M.RED, spot=70,
                       blend=0.7, radius=0.15, parent=hub)
        A.set_seg(lt.data, 'energy', B_CUT, 32.6, lambda b: 4200 * E.smooth(E.prog(b, B_CUT + 0.3, B_CUT + 0.8)), init=0.0)
    lens_m = M.emit('beacon_lens', M.RED, 0.0)
    geo.cyl('beacon_body', 0.16, 0.2, 24, (0, 0, 0.05), mat=lens_m, parent=hub)
    FX.key_emit(lens_m, B_CUT, 32.6, lambda b: 30 * E.smooth(E.prog(b, B_CUT + 0.3, B_CUT + 0.8)))
    A.set_seg(hub, 'rotation_euler', B_CUT, 32.6, lambda b: (0, 0, math.pi * (b - B_CUT)))       # one turn every 2 beats
    for i, (b, x) in enumerate(((B_CUT + 0.1, 1), (29.5, -1), (30.75, 1))):
        FX.burst(f'ha_spk{i}', 70, (x * (HW - 0.35), L - 9.5 + 2.0 * i, HW - 0.2), b=b, life=1.3, speed=3.2, spread=0.9,
                 direction=(-x * 0.4, 0, -1), gravity=9.0, drag=0.8, size=0.022, seed=3 + i)
    FX.dust('ha_dust', (6.5, 12, 6.5), 500, (0, L - 6.5, 0), radius=0.006, drift=(0.0, 0.0, -0.035), swirl=0.12, seed=9,
            vis=(B_CUT, 32.6))
    if M.ART:
        _chalk_face()          # v15 (V1): was v14's _warning_screen() (kept below, unused)
    else:
        DD.place('sadface', (-0.95, -0.45, 0.07), (0, 0, 0.08), 0.85, b=29.25, dur=0.9, color=DD.CHALK, parent=END[1], glow=1.2)


def _chalk_face():
    """v15 (V1, the user: "红墙我比较喜欢手绘的"): rc2's chalk face is back on the right-hand door, and it plays v14's
    'smile, then fall' by hand: ring and eyes chalked on as the wall goes red (line 4, first word), a quick smile under
    them, the smile rubbed out just before the line's third word (29.75) and redrawn as rc2's sad mouth on it. Textures:
    versions/v15/doodles_v15.py (one hand, one frame: 'bounds_u' puts each mouth where it belongs on the ring)."""
    size, loc, turn = 1.25, Vector((-0.95, -0.45)), 0.08
    ring = DD.MAN['v15_face_ring']['bounds_u']
    k = size / (ring[3] - ring[1])                              # metres per stroke unit

    def at(motif):
        bx0, by0, bx1, by1 = DD.MAN[motif]['bounds_u']
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        off = Vector((cx * math.cos(turn) - cy * math.sin(turn), cx * math.sin(turn) + cy * math.cos(turn))) * k
        return loc + off, k * (by1 - by0)

    p, h = at('v15_face_ring')
    DD.place('v15_face_ring', (p.x, p.y, 0.07), (0, 0, turn), h, b=28.55, dur=0.45, color=DD.CHALK, parent=END[1], glow=1.2)
    p, h = at('v15_mouth_smile')
    DD.place('v15_mouth_smile', (p.x, p.y, 0.0725), (0, 0, turn), h, b=29.02, dur=0.2, color=DD.CHALK, parent=END[1], glow=1.2,
             erase=(29.58, 29.72))
    # (a 'scribble' smear under it was tried: it read as a pink hatched box, not as chalk dust)
    p, h = at('v15_mouth_frown')
    DD.place('v15_mouth_frown', (p.x, p.y, 0.0725), (0, 0, turn), h, b=29.75, dur=0.3, color=DD.CHALK, parent=END[1], glow=1.2,
             ease=E.out_cubic)


def _warning_screen():
    # Flush split-flap warning matrix. Both halves of its expression travel with the actual doors.
    pitch = 0.15
    dark = M.emit('warning_cell_idle', (0.48, 0.016, 0.009), 0.16)
    eyes = {(4, 2), (9, 2)}
    smile = {(3, 4), (10, 4), (4, 5), (9, 5), (5, 6), (6, 6), (7, 6), (8, 6)}
    frown = {(3, 6), (10, 6), (4, 5), (9, 5), (5, 4), (6, 4), (7, 4), (8, 4)}
    ink = (1.0, 0.24, 0.13)
    face_mats = {}
    for name, mode in (('fixed', 0), ('smile', -1), ('frown', 1)):
        m = M.emit('warning_' + name, ink, 0.0)
        def level(b, mode=mode):
            ready = E.smooth(E.prog(b, 28.62, 28.88))
            drop = E.smooth(E.prog(b, 29.68, 29.97))
            lit = 1 - drop if mode == -1 else drop if mode == 1 else 1
            return 0.045 + 2.3 * ready * lit
        FX.key_emit(m, B_CUT, 32.2, level)
        face_mats[name] = m
    for r in range(8):
        for c in range(14):
            x = (c - 6.5) * pitch
            side = -1 if x < 0 else 1
            cell = c, r
            if cell in eyes or cell in smile & frown:
                mat = face_mats['fixed']
            elif cell in smile or cell in frown:
                mat = face_mats['smile' if cell in smile else 'frown']
            else:
                mat = dark
            start = 28.34 + 0.026 * c + 0.014 * r
            tile = geo.box(f'warning_{r}_{c}', (pitch * 0.92, pitch * 0.90, 0.012),
                           (x - side * HW / 2, (3.3 - r) * pitch, 0.085), mat=mat, parent=END[side])
            tile['_vis_range'] = (start - 0.06, 32.4)
            A.set_seg(tile, 'scale', start - 0.06, start + 0.28,
                      lambda b, t=start: (1, 1, 1) if b >= t else (1, E.smooth(E.prog(b, t - 0.06, t)), 1),
                      init=(1, 0, 1))
            A.set_seg(tile, 'rotation_euler', start, start + 0.28,
                      lambda b, t=start: (1.42 * (1 - E.smooth(E.prog(b, t, t + 0.28))), 0, 0),
                      init=(1.42, 0, 0))
