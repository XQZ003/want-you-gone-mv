"""S12 (beats 99.8 .. 109): the Extended Relaxation Center.

v5 replaces the hourglass (the user: "I can't think of anything in the game like this - show more of the game's
important places"). The line is about time that will not touch her and will run out for Chell, so this is Portal 2's
opening retold in one move: the ring shaft opens onto the endless warehouse of relaxation vaults; ahead, one of them -
the motel room - is being driven down the aisle by Wheatley with its back wall torn off. The camera catches it and
drifts through the room while it ages decades in seconds: the day counter on the wall runs up and locks digit by digit
on 9-9-9-9-9 (one digit per beat), the lamp dies, vines and mould take the walls, a tally is scratched over the bed.
The room is rammed into the far wall, its front wall drops away, and beyond is the overgrown test chamber (S13).
Local: origin = mouth of the ring shaft, +Y down the aisle, +Z up.
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from .. import fx as FX, doodle as DD

Y_WALL = 73.4                 # the wall the room is rammed into
ROOM_L, HW, HH = 9.0, 2.8, 1.5
B_BRAKE = 107.3
B_FALL = 107.85               # the front wall lets go
SEGS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
        '8': 'abcdefg', '9': 'abcdfg'}
V_ROOM = 3.2                  # metres per beat


def room_y(b):
    """y of the room's (open) back edge"""
    y0 = 40.0 + V_ROOM * (min(b, B_BRAKE) - 100.0)
    if b > B_BRAKE:
        T_ = 0.775
        t = min(b - B_BRAKE, T_)
        y0 += V_ROOM * t - V_ROOM / (2 * T_) * t * t
    return y0


def build(origin):
    # v9 (G6): visible from 96.9 - seen far up the tube as a small bright point that grows (it used to flash in at 99.6)
    S = stage.Set('S12_relax', 99.8, 110.6, origin, margin=0.2, lead=2.9)
    with S:
        _warehouse(S)
        room = _room(S)
        _decay(S, room)
        _cam(S)
        S.set_exit((0, room_y(109.0) + ROOM_L + 0.2, 0), (0, 0, 0))
    return S


def _boxes(name, items, mat):
    """one mesh made of many boxes: items = (centre, size)"""
    bm = bmesh.new()
    for c, s in items:
        m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return geo.obj(name, me, mat=mat)


def _warehouse(S):
    rnd = random.Random(1200)
    mats = [M.panel_grid('vault_a', tile=3.1, seam=0.06, base=(0.50, 0.50, 0.48), seam_col=(0.02, 0.02, 0.022), rough=0.55, vary=0.25),
            M.panel_grid('vault_b', tile=3.1, seam=0.06, base=(0.42, 0.25, 0.14), seam_col=(0.02, 0.015, 0.01), rough=0.6, vary=0.3),
            M.panel_grid('vault_c', tile=3.1, seam=0.06, base=(0.20, 0.25, 0.30), seam_col=(0.01, 0.012, 0.015), rough=0.5, vary=0.3)]
    groups = [[], [], []]
    wins = [[], [], []]
    rails = []
    for side in (-1, 1):
        for k in range(5):
            x = side * (10.6 + 8.3 * k)
            for j in range(10):
                y = -8 + 14.2 * j + rnd.uniform(-0.3, 0.3)
                if y + 6.5 > Y_WALL - 1:
                    continue
                for l in range(13):
                    z = -33 + 5.4 * l
                    if rnd.random() < 0.07:
                        continue                                   # an empty slot here and there
                    g = rnd.choice((0, 0, 0, 1, 2))
                    groups[g].append(((x + rnd.uniform(-0.25, 0.25), y, z), (6.4, 12.4, 4.6)))
                    if k == 0 and rnd.random() < 0.6:                # the porthole on the aisle side
                        wins[rnd.randrange(3)].append(((x - side * 3.23, y + rnd.uniform(-3, 3), z + 0.5), (0.06, 1.3, 0.55)))
            for l in range(13):
                rails.append(((x - side * 3.6, (Y_WALL - 15.5) / 2, -33 + 5.4 * l - 2.5), (0.25, Y_WALL + 14.5, 0.25)))
    for g in range(3):
        _boxes(f'vaults{g}', groups[g], mats[g])
    blk = M.black_metal()
    _boxes('vault_rails', rails, blk)
    # the portholes breathe like sleepers, each group on its own beat - and go dark for good, one group after another
    for g in range(3):
        wm = M.emit(f'vault_win{g}', (1.0, 0.78, 0.48), 4.0)
        die = 101.0 + 0.75 * g

        def lvl(b, g=g, die=die):
            v = 3.0 + 2.0 * math.sin(2 * math.pi * (b / 2.0 + g / 3.0))
            return v * (1 - E.smooth(E.prog(b, die, die + 0.5))) + 0.15
        FX.key_emit(wm, 99.6, 110.6, lvl)
        _boxes(f'vault_wins{g}', wins[g], wm)
    # gantries over the aisle with running lights; vaults being shuffled across on the beats
    lm = FX.pulse_mat('aisle_lamp', (0.75, 0.88, 1.0), 2.0, 16.0, beats=[100 + 0.5 * i for i in range(20)], decay=0.3, b0=99.6, b1=110.6)
    for j in range(6):
        y = 8 + 11.5 * j
        geo.box(f'gantry{j}', (26, 0.5, 0.5), (0, y, 9.6), mat=blk)
        FX.rail_lights(f'gantry{j}_l', Vector((-6.5, y, 9.3)), Vector((6.5, y, 9.3)), 9, 0.22, lm)
    va = mats[0]
    for i, (y, z, b) in enumerate(((22, 6.9, 100.75), (30, -7.4, 101.25), (38, 7.3, 101.75), (46, -7.6, 102.25), (56, 6.9, 102.9))):
        sh = geo.box(f'shuttle{i}', (6.4, 12.4, 4.6), (-10.6, y, z), mat=va, bev=0.1, seg=2)
        geo.box(f'shuttle{i}_win', (0.06, 1.3, 0.55), (3.23, 0, 0.5), mat=M.emit('shuttle_win', (1.0, 0.78, 0.48), 5.0), parent=sh)
        s = 1 if i % 2 == 0 else -1
        A.set_seg(sh, 'location', b - 1.2, b + 2.5, lambda x, y=y, z=z, b=b, s=s: (s * (-10.6 + 21.2 * E.smoother(E.prog(x, b - 0.9, b + 0.9))), y, z),
                  init=(-10.6 * s, y, z))
    # the aisle rail that carries Chell's room, the sign, the wall at the end
    geo.box('aisle_rail', (0.5, Y_WALL + 14.5, 0.35), (0, (Y_WALL - 15.5) / 2, HH + 1.25), mat=blk)
    sign_m = M.emit('relax_sign', (0.92, 0.96, 1.0), 2.2)
    geo.box('relax_sign_bd', (12.5, 0.15, 2.5), (0, 24.0, 5.6), mat=sign_m)
    for sx in (-1, 1):
        geo.box(f'relax_sign_h{sx}', (0.12, 0.12, 2.9), (sx * 5.6, 24.0, 8.2), mat=blk)
    ink = M.pbr('relax_ink', (0.015, 0.015, 0.015), rough=0.6)
    st = T.Style('BarlowCondensed-Bold.ttf', 0.62, mat=ink, tracking=0.03)
    T.make_line('relax_txt1', ['APERTURE', 'SCIENCE'], st, loc=(0, 23.9, 6.1), rot=(math.radians(90), 0, 0))
    st2 = T.Style('BarlowCondensed-Bold.ttf', 0.74, mat=ink, tracking=0.03)
    T.make_line('relax_txt2', ['EXTENDED', 'RELAXATION', 'CENTER'], st2, loc=(0, 23.9, 5.05), rot=(math.radians(90), 0, 0))
    back = M.panel_grid('dock_wall', tile=2.4, seam=0.07, base=(0.035, 0.037, 0.042), seam_col=(0.004, 0.004, 0.005), rough=0.4, metal=0.5, vary=0.4)
    wall = P.wall_with_hole('dock_wall', 130, 90, 3.7, 2.45, 0.0, 0.0, depth=0.5, mat=back, loc=(0, Y_WALL, 0), rot=(math.radians(90), 0, 0))
    wall.data.shape_keys.key_blocks['open'].value = 1.0
    geo.torus('dock_rim', 1.0, 0.02, (0, Y_WALL - 0.3, 0), (math.radians(90), 0, 0), FX.pulse_mat('dock_rim', M.DECOR, 2.0, 22.0,
              beats=[106.0, 106.5, 107.0, 107.25, 107.5, 107.75], decay=0.35, b0=99.6, b1=110.6), seg=96, rseg=8).scale = (3.9, 2.65, 1.0)
    geo.torus('shaft_mouth', 3.5, 0.3, (0, -0.4, 0), (math.radians(90), 0, 0), blk, seg=64, rseg=8)
    # light: a cold key far above, warm bounce from the aisle floor far below, haze
    # (both fade out while we are inside the room, so nothing pops when the next set's lights take over)
    for nm, loc, rot, en, col, size in (('wh_key', (0, 40, 60), (0, 0, 0), 3.2e4, (0.62, 0.75, 1.0), 50),
                                        ('wh_under', (0, 45, -45), (math.pi, 0, 0), 4.0e4, (1.0, 0.6, 0.3), 40)):
        lt = geo.light(nm, 'AREA', loc, rot, energy=en * (0.3 if M.ART else 1.0), color=col, size=size, shadow=False)      # v11 (K2)
        en = en * (0.3 if M.ART else 1.0)
        A.set_seg(lt.data, 'energy', 106.8, 108.4, lambda b, en=en: en * (1 - E.smooth(E.prog(b, 106.9, 108.3))), init=en)
        lt['_vis_range'] = (99.6, 108.4)
    geo.box('wh_haze', (110, Y_WALL + 29.5, 90), (0, (Y_WALL - 30.5) / 2, 0), mat=M.volume('haze_relax', (0.75, 0.85, 1.0), 0.0012, 0.5))
    FX.dust('wh_motes', (16, 80, 14), 900, (0, 36, 0), radius=0.03, drift=(0.0, -0.3, 0.05), swirl=0.6, seed=3,
            mat=FX.dust_mat('wh_dust', (0.8, 0.9, 1.0), 0.6), vis=(99.6, 104.0))


def _digit(name, root, x, z, w, h, t, seg_m):
    out = {}
    hw, hh = w / 2, h / 2
    specs = {'a': ((0, hh - t / 2), (w - t, t)), 'd': ((0, -hh + t / 2), (w - t, t)), 'g': ((0, 0), (w - t, t)),
             'b': ((hw - t / 2, hh / 2), (t, hh - t)), 'c': ((hw - t / 2, -hh / 2), (t, hh - t)),
             'f': ((-hw + t / 2, hh / 2), (t, hh - t)), 'e': ((-hw + t / 2, -hh / 2), (t, hh - t))}
    for s, ((cx, cz), (sx, sz)) in specs.items():
        ob = geo.box(f'{name}_{s}', (sx, 0.02, sz), (x + cx, -0.05, z + cz), mat=seg_m, parent=root)
        ob['alpha'] = 1.0
        ob['glow'] = 0.04
        out[s] = ob
    return out


def _wallpaper():
    """motel wallpaper: narrow two-tone stripes with a faint paper grain"""
    if 'room_wall' in M._CACHE:
        return M._CACHE['room_wall']
    m, nt, out = M._new('room_wall')
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['Object'], sp.inputs[0])
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'
    Lk(sp.outputs[0], ad.inputs[0]); Lk(sp.outputs[1], ad.inputs[1])        # stripes run up every wall (x or y varies)
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 9.0
    Lk(ad.outputs[0], mu.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'
    Lk(mu.outputs[0], fr.inputs[0])
    st = N.new('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0.62
    Lk(fr.outputs[0], st.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180.0; nz.inputs['Detail'].default_value = 3.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (0.74, 0.66, 0.5, 1); mix.inputs[7].default_value = (0.62, 0.52, 0.36, 1)
    Lk(st.outputs[0], mix.inputs['Factor'])
    gr = N.new('ShaderNodeMix'); gr.data_type = 'RGBA'; gr.blend_type = 'MULTIPLY'; gr.inputs['Factor'].default_value = 0.25
    Lk(mix.outputs[2], gr.inputs[6]); Lk(nz.outputs['Fac'], gr.inputs[7])
    pr = N.new('ShaderNodeBsdfPrincipled'); pr.inputs['Roughness'].default_value = 0.78
    Lk(gr.outputs[2], pr.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    Lk(nz.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], pr.inputs['Normal'])
    Lk(pr.outputs[0], out.inputs['Surface'])
    M._CACHE['room_wall'] = m
    return m


def _room_detail(room, wood, linen):
    """round 2 (H6: "higher-precision modelling and textures"): the motel room furnished the way the game's is -
    wainscot and mouldings, a curtained light-box window, drawer fronts and knobs, a clock that ticks, a rabbit-ear
    aerial, an alarm clock, books, luggage, a ceiling lamp, a vent, a smoke detector that blinks"""
    brass = M.pbr('room_brass', (0.8, 0.6, 0.3), rough=0.3, metal=1.0)
    trim = M.pbr('room_trim2', (0.26, 0.15, 0.08), rough=0.4, noise_color=0.25, noise_scale=20)
    white = M.pbr('room_white', (0.85, 0.83, 0.78), rough=0.6)
    dark = M.pbr('room_dark', (0.04, 0.04, 0.045), rough=0.5)
    for sgn in (-1, 1):                                        # side walls: panelled wainscot, rail, crown moulding
        x = sgn * (HW - 0.012)
        geo.box(f'rd_wains{sgn}', (0.02, ROOM_L, 0.86), (x, ROOM_L / 2, -HH + 0.55), mat=trim, parent=room)
        geo.box(f'rd_rail{sgn}', (0.05, ROOM_L, 0.06), (sgn * (HW - 0.025), ROOM_L / 2, -HH + 1.0), mat=trim, parent=room, bev=0.01)
        geo.box(f'rd_crown{sgn}', (0.08, ROOM_L, 0.09), (sgn * (HW - 0.04), ROOM_L / 2, HH - 0.045), mat=white, parent=room, bev=0.02)
        n = int(ROOM_L / 0.62)
        for k in range(n):                                     # raised panels on the wainscot
            geo.box(f'rd_wp{sgn}_{k}', (0.016, 0.46, 0.6), (sgn * (HW - 0.03), 0.4 + k * 0.62, -HH + 0.52), mat=trim, parent=room, bev=0.012)
    # the window that is not one: a light box behind a frame, with curtains (left wall, over the bed's foot)
    wy = 2.4
    geo.box('rd_win_box', (0.04, 1.3, 1.0), (-HW + 0.03, wy, 0.35), mat=M.emit('rd_window', (1.0, 0.86, 0.62), 2.2), parent=room)
    for k, (dy, dz, sy, sz) in enumerate(((0, 0.53, 1.42, 0.07), (0, -0.53, 1.42, 0.07), (-0.68, 0, 0.07, 1.1), (0.68, 0, 0.07, 1.1), (0, 0, 0.04, 1.0), (0, 0, 1.3, 0.04))):
        geo.box(f'rd_win_f{k}', (0.07, sy, sz), (-HW + 0.05, wy + dy, 0.35 + dz), mat=white, parent=room, bev=0.008)
    geo.cyl('rd_curt_rod', 0.014, 1.9, 10, (-HW + 0.12, wy, 0.98), (math.radians(90), 0, 0), mat=brass, parent=room)
    cur_m = M.pbr('rd_curtain', (0.5, 0.22, 0.14), rough=0.95, sheen=0.4)
    for side in (-1, 1):
        for k in range(7):                                     # folds
            geo.cyl(f'rd_curt{side}_{k}', 0.045, 1.5, 10, (-HW + 0.12 + 0.012 * (k % 2), wy + side * (0.52 + 0.062 * k), 0.22), mat=cur_m, parent=room)
    wl = geo.light('rd_win_light', 'AREA', (-HW + 0.2, wy, 0.35), (0, math.radians(90), 0), energy=70 if M.ART else 30, color=(1.0, 0.85, 0.6), size=1.0, parent=room, shadow=not M.ART)
    # ceiling lamp, vent, smoke detector
    geo.cyl('rd_lamp_base', 0.2, 0.03, 32, (-0.6, 4.6, HH - 0.015), mat=brass, parent=room)
    geo.sphere('rd_lamp_dome', 0.17, (-0.6, 4.6, HH - 0.03), M.emit('rd_dome', (1.0, 0.92, 0.78), 0.12 if M.ART else 1.6), 32, 16, parent=room, scale=(1, 1, 0.45))
    geo.box('rd_vent', (0.5, 0.3, 0.012), (1.6, 2.2, HH - 0.006), mat=white, parent=room)
    for k in range(7):
        geo.box(f'rd_vent_s{k}', (0.46, 0.012, 0.014), (1.6, 2.08 + 0.04 * k, HH - 0.012), mat=dark, parent=room)
    geo.cyl('rd_smoke', 0.06, 0.03, 20, (0.2, 7.2, HH - 0.015), mat=white, parent=room)
    led = geo.sphere('rd_smoke_led', 0.007, (0.23, 7.2, HH - 0.034), M.emit('rd_led', (1.0, 0.1, 0.05), 30.0), 8, 6, parent=room)
    A.set_seg(led, 'scale', 99.8, 110.6, lambda b: ((1.0 if (b % 4.0) < 0.12 else 0.05),) * 3)
    # bed: skirt, quilt squares, a folded towel
    geo.box('rd_bed_skirt', (2.16, 1.66, 0.18), (-1.65, 4.7, -HH + 0.13), mat=M.pbr('rd_skirt', (0.5, 0.2, 0.13), rough=0.95), parent=room)
    quilt = M.panel_grid('rd_quilt', tile=0.27, seam=0.012, base=(0.55, 0.2, 0.12), seam_col=(0.32, 0.1, 0.06), rough=0.95, vary=0.25)
    geo.box('rd_quilt', (1.36, 1.67, 0.012), (-1.3, 4.7, -HH + 0.676), (0, 0.03, 0.04), mat=quilt, parent=room)
    geo.box('rd_towel', (0.34, 0.5, 0.07), (-0.95, 4.2, -HH + 0.72), (0, 0, 0.2), mat=linen, bev=0.025, seg=3, parent=room)
    for k in range(5):                                         # headboard buttons
        geo.sphere(f'rd_hb{k}', 0.022, (-HW + 0.105, 4.0 + 0.35 * k, -HH + 0.95), brass, 10, 6, parent=room)
    # nightstand: drawer, knob, alarm clock, a book
    geo.box('rd_ns_drawer', (0.012, 0.42, 0.18), (-2.245, 6.05, -HH + 0.42), mat=wood, bev=0.006, parent=room)
    geo.sphere('rd_ns_knob', 0.016, (-2.23, 6.05, -HH + 0.42), brass, 10, 6, parent=room)
    geo.box('rd_clock', (0.08, 0.16, 0.07), (-2.36, 5.88, -HH + 0.615), mat=dark, bev=0.01, parent=room)
    geo.box('rd_clock_d', (0.004, 0.12, 0.035), (-2.318, 5.88, -HH + 0.618), mat=M.emit('rd_clock_d', (1.0, 0.12, 0.05), 5.0), parent=room)
    geo.box('rd_book', (0.16, 0.22, 0.03), (-2.55, 6.2, -HH + 0.596), (0, 0, 0.3), mat=M.pbr('rd_book', (0.12, 0.2, 0.3), rough=0.7), parent=room)
    # dresser: three drawers with two knobs each; TV: legs, knobs, rabbit ears, speaker grille
    for k in range(3):
        z = -HH + 0.16 + 0.225 * k
        geo.box(f'rd_dr{k}', (0.012, 1.4, 0.19), (HW - 0.582, 3.4, z), mat=wood, bev=0.006, parent=room)
        for dy in (-0.4, 0.4):
            geo.sphere(f'rd_dr{k}_k{dy}', 0.018, (HW - 0.596, 3.4 + dy, z), brass, 10, 6, parent=room)
    for dy in (-0.26, 0.26):
        geo.cyl(f'rd_tv_leg{dy}', 0.012, 0.035, 8, (HW - 0.34, 3.4 + dy, -HH + 0.765), mat=dark, parent=room)
        geo.cyl(f'rd_tv_ear{dy}', 0.004, 0.5, 6, (HW - 0.3, 3.4 + dy * 0.5, -HH + 1.55), (0, 0, 0), mat=brass, parent=room).rotation_euler = (dy * 1.6, 0, 0)
    for k in range(3):
        geo.cyl(f'rd_tv_knob{k}', 0.018, 0.02, 12, (HW - 0.585, 3.69, -HH + 0.9 + 0.1 * k), (0, math.radians(90), 0), mat=dark, parent=room)
    # the chair: legs and a cushion; a side table with a mug; a suitcase by the door
    for k, (dx, dy) in enumerate(((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3))):
        geo.cyl(f'rd_ch_leg{k}', 0.02, 0.12, 8, (1.9 + dx * 0.88 + dy * 0.48, 6.2 + dy * 0.88 - dx * 0.48, -HH + 0.06), mat=wood, parent=room)
    geo.box('rd_cushion', (0.5, 0.5, 0.1), (1.86, 6.14, -HH + 0.54), (0.1, 0, -0.5), mat=M.pbr('rd_cushion', (0.75, 0.6, 0.3), rough=0.95), bev=0.045, seg=3, parent=room)
    geo.cyl('rd_table_top', 0.26, 0.025, 28, (1.0, 6.9, -HH + 0.5), mat=wood, parent=room)
    geo.cyl('rd_table_leg', 0.025, 0.5, 10, (1.0, 6.9, -HH + 0.25), mat=dark, parent=room)
    geo.cyl('rd_mug', 0.04, 0.09, 16, (1.05, 6.85, -HH + 0.56), mat=white, parent=room)
    case = M.pbr('rd_case', (0.3, 0.17, 0.08), rough=0.6)
    geo.box('rd_case', (0.2, 0.62, 0.44), (2.5, 8.6, -HH + 0.22), (0, 0, 0.12), mat=case, bev=0.03, seg=2, parent=room)
    geo.box('rd_case_h', (0.03, 0.16, 0.03), (2.5, 8.6, -HH + 0.46), (0, 0, 0.12), mat=dark, bev=0.01, parent=room)
    # wall clock on the right wall: the second hand ticks (it stops when the room is rammed home)
    ck = geo.empty('rd_wclock', (HW - 0.02, 5.4, 0.55), (0, math.radians(-90), 0), room)
    geo.cyl('rd_wclock_b', 0.19, 0.03, 36, (0, 0, 0), mat=dark, parent=ck)
    geo.cyl('rd_wclock_f', 0.17, 0.032, 36, (0, 0, 0.002), mat=white, parent=ck)
    for k in range(12):
        a = 2 * math.pi * k / 12
        geo.box(f'rd_wclock_t{k}', (0.008, 0.03, 0.004), (0.14 * math.sin(a), 0.14 * math.cos(a), 0.02), (0, 0, -a), mat=dark, parent=ck)
    for nm, ln, w, rate in (('h', 0.08, 0.012, 0.0), ('m', 0.12, 0.008, 0.02), ('s', 0.14, 0.004, 1.0)):
        hp = geo.empty(f'rd_wclock_{nm}', (0, 0, 0.022), (0, 0, 0), ck)
        geo.box(f'rd_wclock_{nm}b', (w, ln, 0.003), (0, ln / 2, 0), mat=M.emit('rd_hand_s', (0.8, 0.1, 0.05), 1.0) if nm == 's' else dark, parent=hp)

        def hrot(b, nm=nm, rate=rate):
            if nm == 'h':
                return (0, 0, -2.2)
            bb = min(b, B_BRAKE)
            tick = math.floor(bb / 0.6) + E.out_back(min(1.0, (bb / 0.6 % 1.0) / 0.18))      # one tick a second, with a little overshoot
            return (0, 0, -0.9 - rate * tick * 2 * math.pi / 60)
        A.set_seg(hp, 'rotation_euler', 99.8, 110.6, hrot)
    # a second picture, a light switch by the door, coat hooks
    geo.box('rd_pic2_f', (0.04, 0.5, 0.64), (HW - 0.03, 7.6, 0.4), mat=wood, bev=0.01, parent=room)
    geo.box('rd_pic2_c', (0.02, 0.4, 0.54), (HW - 0.05, 7.6, 0.4), mat=M.pbr('rd_pic2', (0.55, 0.5, 0.36), rough=0.9, noise_color=0.5, noise_scale=6), parent=room)
    geo.box('rd_switch', (0.012, 0.07, 0.11), (HW - 0.015, 8.9, 0.05), mat=white, bev=0.004, parent=room)
    for k in range(3):
        geo.cyl(f'rd_hook{k}', 0.008, 0.07, 8, (-HW + 0.045, 8.2 + 0.18 * k, 0.6), (0, math.radians(90), 0), mat=brass, parent=room)
    # a real plant in the pot
    sh = P.ph_plant('shrub_04', 'shrub_04_d_LOD0')
    if sh is not None:
        pl = P.instance('rd_pot_plant', sh, (-2.35, 8.3, -HH + 0.33), (0, 0, 0.7), scale=3.4, parent=room)
        A.set_seg(pl, 'rotation_euler', 99.8, 110.6, lambda b: (0.02 * math.sin(b * 1.7), 0.025 * math.sin(b * 1.3 + 1), 0.7))


def _room(S):
    """Chell's relaxation vault: a motel room in a box, hanging from the aisle rail. Returns the root (origin at the
    centre of the open back edge)."""
    blk = M.black_metal()
    room = geo.empty('room', (0, room_y(99.8), 0))
    A.set_seg(room, 'location', 99.8, 110.6, lambda b: (0, room_y(b), 0.05 * math.sin(2 * math.pi * b / 4.0) * (1 - E.smooth(E.prog(b, 107.0, 108.0)))),
              init=(0, room_y(99.8), 0))
    A.set_seg(room, 'rotation_euler', 99.8, 110.6, lambda b: (0, 0.012 * math.sin(2 * math.pi * (b / 3.0)) * (1 - E.smooth(E.prog(b, 107.0, 108.0))), 0),
              init=(0, 0, 0))
    wall_m = _wallpaper()
    carpet = M.pbr('room_carpet', (0.09, 0.2, 0.22), rough=0.95, noise_color=0.45, noise_scale=160)
    ceil_m = M.panel_grid('room_ceil', tile=0.6, seam=0.012, base=(0.8, 0.8, 0.76), seam_col=(0.45, 0.45, 0.42), rough=0.85, vary=0.06)
    shell = M.panel_grid('room_shell', tile=1.5, seam=0.03, base=(0.55, 0.55, 0.52), rough=0.5, vary=0.2)
    geo.box('room_floor', (2 * HW, ROOM_L, 0.12), (0, ROOM_L / 2, -HH - 0.06), mat=carpet, parent=room)
    geo.box('room_ceil', (2 * HW, ROOM_L, 0.12), (0, ROOM_L / 2, HH + 0.06), mat=ceil_m, parent=room)
    for s in (-1, 1):
        geo.box(f'room_wall{s}', (0.12, ROOM_L, 2 * HH), (s * (HW + 0.06), ROOM_L / 2, 0), mat=wall_m, parent=room)
        geo.box(f'room_skin{s}', (0.1, ROOM_L + 0.3, 2 * HH + 0.5), (s * (HW + 0.2), ROOM_L / 2, 0), mat=shell, parent=room)
        geo.box(f'room_skirt{s}', (0.03, ROOM_L, 0.12), (s * (HW - 0.015), ROOM_L / 2, -HH + 0.06), mat=M.pbr('room_trim', (0.2, 0.12, 0.07), rough=0.5),
                parent=room)
    geo.box('room_top', (2 * HW + 0.5, ROOM_L + 0.3, 0.1), (0, ROOM_L / 2, HH + 0.2), mat=shell, parent=room)
    geo.box('room_carriage', (1.2, 2.4, 0.9), (0, ROOM_L / 2, HH + 0.7), mat=blk, parent=room)
    # torn back edge: what is left of the fourth wall
    rnd = random.Random(7)
    for i in range(7):
        x = -HW + 0.4 + i * 0.8
        h = rnd.uniform(0.15, 0.7)
        geo.box(f'room_torn{i}', (0.78, 0.1, h), (x, 0.02, HH - h / 2), (rnd.uniform(-0.2, 0.2), 0, 0), mat=wall_m, parent=room)
    # --- furniture
    wood = M.pbr('room_wood', (0.22, 0.12, 0.06), rough=0.45, noise_color=0.3, noise_scale=14)
    linen = M.pbr('room_linen', (0.82, 0.8, 0.74), rough=0.9)
    blanket = M.pbr('room_blanket', (0.55, 0.2, 0.12), rough=0.95)
    geo.box('bed_frame', (2.2, 1.7, 0.28), (-1.65, 4.7, -HH + 0.2), mat=wood, bev=0.02, parent=room)
    geo.box('bed_matt', (2.1, 1.6, 0.26), (-1.65, 4.7, -HH + 0.47), mat=linen, bev=0.07, seg=3, parent=room)
    geo.box('bed_blanket', (1.35, 1.66, 0.1), (-1.3, 4.7, -HH + 0.62), (0, 0.03, 0.04), mat=blanket, bev=0.04, seg=3, parent=room)
    geo.box('bed_head', (0.08, 1.8, 1.0), (-HW + 0.06, 4.7, -HH + 0.7), mat=wood, bev=0.02, parent=room)
    for k in (-1, 1):
        geo.box(f'bed_pillow{k}', (0.45, 0.62, 0.14), (-2.38, 4.7 + 0.38 * k, -HH + 0.66), (0, -0.12, 0.05 * k), mat=linen, bev=0.06, seg=3, parent=room)
    geo.box('nstand', (0.5, 0.5, 0.58), (-2.5, 6.05, -HH + 0.29), mat=wood, bev=0.015, parent=room)
    geo.cyl('lamp_base', 0.07, 0.34, 16, (-2.5, 6.05, -HH + 0.75), mat=M.pbr('room_brass', (0.8, 0.6, 0.3), rough=0.3, metal=1.0), parent=room)
    shade_m = M.emit('room_lampshade', (1.0, 0.72, 0.42), 6.0)
    geo.cyl('lamp_shade', 0.19, 0.26, 24, (-2.5, 6.05, -HH + 1.03), mat=shade_m, parent=room)
    lamp = geo.light('room_lamp', 'POINT', (-2.35, 6.0, -HH + 1.05), energy=130 if M.ART else 70, color=(1.0, 0.7, 0.42), radius=0.12, parent=room)
    geo.box('dresser', (0.55, 1.5, 0.75), (HW - 0.3, 3.4, -HH + 0.375), mat=wood, bev=0.015, parent=room)
    geo.box('tv_body', (0.5, 0.72, 0.56), (HW - 0.32, 3.4, -HH + 1.04), mat=M.pbr('tv_body', (0.05, 0.045, 0.04), rough=0.5), bev=0.04, seg=2, parent=room)
    tv_m = M.emit('tv_screen', (0.55, 0.7, 0.9), 2.5)
    geo.box('tv_screen', (0.02, 0.56, 0.42), (HW - 0.58, 3.4, -HH + 1.05), mat=tv_m, parent=room)
    tvl = geo.light('tv_light', 'POINT', (HW - 0.9, 3.4, -HH + 1.05), energy=25, color=(0.55, 0.7, 0.9), radius=0.2, parent=room, shadow=False)
    chair_m = M.pbr('room_chair', (0.3, 0.36, 0.2), rough=0.9)
    geo.box('chair_seat', (0.8, 0.8, 0.4), (1.9, 6.2, -HH + 0.3), (0, 0, -0.5), mat=chair_m, bev=0.08, seg=3, parent=room)
    geo.box('chair_back', (0.8, 0.2, 0.9), (2.15, 6.55, -HH + 0.65), (0, 0, -0.5), mat=chair_m, bev=0.08, seg=3, parent=room)
    geo.cyl('pot', 0.2, 0.34, 20, (-2.35, 8.3, -HH + 0.17), mat=M.pbr('room_pot', (0.5, 0.25, 0.14), rough=0.8), parent=room)
    # --- the front wall: four panels that let go when the room is rammed home. On them: the door, the picture, and
    # the day counter that has been running all this time
    front = M.pbr('room_front', (0.74, 0.66, 0.5), rough=0.75)
    panels = {}
    for i, sx in enumerate((-1, 1)):
        for j, sz in enumerate((-1, 1)):
            home = Vector((sx * HW / 2, ROOM_L, sz * HH / 2))
            pv = geo.empty(f'front{i}{j}', tuple(home), parent=room)
            geo.box(f'front{i}{j}_b', (HW - 0.02, 0.1, HH - 0.02), (0, 0.05, 0), mat=front, parent=pv)
            b0 = B_FALL + 0.05 * (i + 2 * (1 - j)) + (0.0 if sz > 0 else 0.08)

            def fall_t(b, home=home, b0=b0):
                # seconds of free fall, stopped when the panel reaches the floor of the chamber below (9 m under us)
                return min(max(0.0, b - b0) * 0.6, math.sqrt((home.z + 8.9) / 4.9))

            def loc(b, home=home, sx=sx, ft=fall_t):
                t = ft(b)
                return (home.x + sx * 0.9 * t, home.y + 3.4 * t, home.z - 4.9 * t * t)

            def rot(b, sx=sx, sz=sz, ft=fall_t):
                t = ft(b)
                return (-(1.2 + 0.5 * sz) * t, 0.5 * sx * t, 0.35 * sx * t)
            A.set_seg(pv, 'location', B_FALL - 0.1, 110.6, loc, init=tuple(home))
            A.set_seg(pv, 'rotation_euler', B_FALL - 0.1, 110.6, rot, init=(0, 0, 0))
            panels[(sx, sz)] = pv
    # door (right), picture (lower left), counter (upper left)
    dr = panels[(1, -1)]
    geo.box('door_leaf', (0.95, 0.05, 1.42), (-0.1, -0.03, 0.02), mat=wood, bev=0.01, parent=dr)
    geo.sphere('door_knob', 0.04, (-0.48, -0.09, -0.05), M.pbr('room_brass', (0.8, 0.6, 0.3), rough=0.3, metal=1.0), 16, 8, parent=dr)
    pic = geo.empty('picture', (0.15, -0.04, 0.12), parent=panels[(-1, -1)])
    geo.box('pic_frame', (1.25, 0.05, 0.85), (0, 0, 0), mat=wood, bev=0.012, parent=pic)
    geo.box('pic_canvas', (1.1, 0.02, 0.7), (0, -0.025, 0), mat=M.pbr('pic_canvas', (0.5, 0.62, 0.72), rough=0.9), parent=pic)
    DD.place('field', (0, -0.04, -0.02), geo.axes_rot((1, 0, 0), (0, 0, 1)), 0.6, b=0.0, dur=0.0, color=DD.YELLOW, glow=0.5, density=2.2, parent=pic)
    cr = geo.empty('counter', (0.1, -0.02, 0.1), parent=panels[(-1, 1)])
    geo.box('counter_box', (1.9, 0.07, 0.72), (0, 0.0, 0), mat=M.pbr('counter_box', (0.02, 0.02, 0.022), rough=0.3, coat=0.6), bev=0.02, parent=cr)
    seg_m = T.text_emit_mat('seg_amber', (1.0, 0.62, 0.18), 7.0)
    digs = [_digit(f'day{i}', cr, -0.62 + 0.31 * i, 0.06, 0.22, 0.4, 0.05, seg_m) for i in range(5)]
    st = T.Style('BarlowCondensed-Bold.ttf', 0.085, mat=T.text_emit_mat('counter_lbl', (1.0, 0.62, 0.18), 2.0), tracking=0.06)
    lb = T.make_line('counter_lbl', ['DAYS', 'IN', 'SUSPENSION'], st, loc=(0, -0.045, -0.3), rot=(math.radians(90), 0, 0), parent=cr)
    for Lt in T.all_letters(lb):
        if Lt.glyph is not None:
            Lt.glyph['glow'] = 1.0

    def digit_char(b, i):
        lock = 103.0 + i                                           # 9 - 9 - 9 - 9 - 9, one digit per beat
        if b < 102.7:
            if M.ART:          # v12 (M3): one day every third of a beat from the first frame, faster and faster, into the spin
                n_ = 50 + int(max(0.0, b - 99.0) * 3 + max(0.0, b - 101.2) ** 3 * 40)
                return f'{min(n_, 99999):05d}'[i]
            return '00050'[i]
        if b >= lock:
            return '9'
        return str(int(b * (9 + 5 * i) + i * 3) % 10)
    for i, dg in enumerate(digs):
        for s, ob in dg.items():
            def glow(b, i=i, s=s):
                on = s in SEGS[digit_char(b, i)]
                boost = 1.0 + 2.2 * E.pulse(b, 103.0 + i, 0.02, 0.6)
                return boost if on else 0.04
            A.set_seg(ob, '["glow"]', 99.8, 110.6, glow, init=0.04)
    cl = geo.light('counter_glow', 'POINT', (0, -0.5, 0), energy=6, color=(1.0, 0.62, 0.18), radius=0.3, parent=cr, shadow=False)
    cl.data.specular_factor = 0.0
    A.set_seg(cl.data, 'energy', 99.8, 110.6, lambda b: 6 + 60 * max([E.pulse(b, 103.0 + i, 0.02, 0.5) for i in range(5)]), init=6.0)
    # --- Wheatley on his rail, driving
    geo.box('w_rail', (0.14, ROOM_L, 0.1), (0.9, ROOM_L / 2, HH - 0.05), mat=blk, parent=room)
    arm = geo.empty('w_arm', (0.9, 6.3, HH - 0.1), parent=room)
    geo.cyl('w_stem', 0.035, 0.42, 10, (0, 0, -0.21), mat=blk, parent=arm)
    wh = P.core('wheatley', eye=(0.2, 0.55, 1.0), loc=(0, 0, -0.62), parent=arm, r=0.27)

    def look(b):
        # he keeps his eye on us (we drift from the back of the room toward him), glances at the counter as it runs
        # out, and turns to face the wall he is about to hit
        cy = 1.4 + (b - 103.6) * 1.07
        track = math.atan2(-0.3 - 0.9, -(min(cy, 5.4) - 6.3)) if b > 102.4 else -0.2
        glance = E.smoother(E.prog(b, 104.5, 105.0)) * (1 - E.smoother(E.prog(b, 105.5, 106.1)))
        ahead = E.smoother(E.prog(b, 106.5, 107.3))
        yaw = track + (-2.46 - track) * glance
        yaw = yaw + (-math.pi - yaw) * ahead
        return (0.16 + 0.05 * math.sin(2 * math.pi * b / 4.0) - 0.2 * glance, 0.05 * math.sin(2 * math.pi * b / 3.0), yaw)
    A.set_seg(wh, 'rotation_euler', 99.8, 110.6, look, init=(0, 0, 0))
    A.set_seg(arm, 'location', 99.8, 110.6, lambda b: (0.9, 6.3 + 0.5 * math.sin(2 * math.pi * b / 8.0), HH - 0.1), init=(0.9, 6.3, HH - 0.1))
    # --- light inside
    geo.light('room_fill', 'AREA', (0, 4.5, HH - 0.1), (0, 0, 0), energy=2.0 if M.ART else 16, color=(1.0, 0.9, 0.78), size=3.0, parent=room, shadow=False)
    _room_detail(room, wood, linen)
    room['_lamp'] = lamp.name
    room['_tv'] = tvl.name
    return room


def _decay(S, room):
    """decades in four beats (103 -> 107): grime, mould drawn on by hand, vines, dead lamp, dead TV, a tally of days"""
    d = lambda b: E.smoother(E.prog(b, 103.0, 107.0))
    for name, clean, dirty in (('room_wall', (0.74, 0.66, 0.5), (0.2, 0.23, 0.17)), ('room_front', (0.74, 0.66, 0.5), (0.2, 0.23, 0.17)),
                               ('room_ceil', (0.8, 0.8, 0.76), (0.28, 0.3, 0.25)), ('room_carpet', (0.09, 0.2, 0.22), (0.05, 0.08, 0.06)),
                               ('room_linen', (0.82, 0.8, 0.74), (0.34, 0.35, 0.28)), ('room_blanket', (0.55, 0.2, 0.12), (0.2, 0.13, 0.09))):
        m = M._CACHE[name]
        A.set_seg(m.node_tree, M.socket_path('Principled BSDF', 'Base Color'), 102.9, 107.2,
                  lambda b, c=clean, k=dirty: tuple(c[i] + (k[i] - c[i]) * d(b) for i in range(3)) + (1.0,), init=clean + (1.0,))
    lamp = bpy.data.objects[room['_lamp']]
    tvl = bpy.data.objects[room['_tv']]

    def lamp_e(b):
        if b > 105.1:
            return 0.0
        fl = 1.0 if b < 103.4 else (0.35 + 0.65 * (math.sin(b * 53.0) > -0.2))
        return 70 * fl * (1 - 0.6 * E.prog(b, 103.4, 105.1))
    A.set_seg(lamp.data, 'energy', 99.8, 110.6, lamp_e, init=70.0)
    FX.key_emit(M._CACHE['room_lampshade'], 99.8, 110.6, lambda b: 6.0 * lamp_e(b) / 70.0 + 0.02)
    FX.key_emit(M._CACHE['tv_screen'], 99.8, 110.6, lambda b: 0.0 if b > 105.9 else 2.5 * (0.6 + 0.4 * math.sin(b * 31.0)) * (1 - 0.5 * d(b)))
    A.set_seg(tvl.data, 'energy', 99.8, 110.6, lambda b: 0.0 if b > 105.9 else 25 * (0.6 + 0.4 * math.sin(b * 31.0)), init=25.0)
    # the green of the ruin comes up as the warm light goes
    cold = geo.light('room_cold', 'AREA', (0, 5.0, HH - 0.15), (0, 0, 0), energy=0, color=(0.55, 0.85, 0.6), size=4.0, parent=room, shadow=False)
    A.set_seg(cold.data, 'energy', 102.9, 110.6, lambda b: 30 * d(b), init=0.0)
    # vines: tubes that grow along the walls and the ceiling; leaves open behind the tip
    vine_m = M.pbr('vine', (0.09, 0.16, 0.05), rough=0.7)
    leaf_m = M.pbr('leaf', (0.12, 0.3, 0.07), rough=0.6, sheen=0.3)
    rnd = random.Random(1207)
    routes = [
        [(-2.35, 8.3, -1.2), (-2.6, 8.2, -0.3), (-2.72, 7.4, 0.5), (-2.72, 6.0, 1.1), (-2.2, 4.8, 1.42), (-0.8, 3.6, 1.44), (0.6, 2.2, 1.44)],
        [(-2.35, 8.3, -1.2), (-2.0, 8.9, -0.4), (-1.0, 8.92, 0.5), (0.3, 8.92, 1.15), (1.7, 8.9, 1.38), (2.6, 8.0, 1.42)],
        [(2.72, 0.3, 1.3), (2.72, 1.6, 0.6), (2.72, 2.6, -0.1), (2.72, 4.4, 0.3), (2.72, 6.0, 0.9), (2.72, 7.6, 0.4)],
        [(-2.72, 0.2, 1.4), (-2.72, 1.5, 0.9), (-2.72, 2.8, 0.2), (-2.72, 3.6, -0.6), (-2.3, 3.7, -1.38), (-1.0, 3.3, -1.42)],
        [(1.6, 0.1, 1.44), (0.8, 1.4, 1.44), (-0.4, 2.4, 1.44), (-1.2, 4.2, 1.44), (-0.6, 6.2, 1.44), (0.4, 7.8, 1.44)],
        [(2.0, 8.9, -1.4), (2.72, 8.4, -0.6), (2.72, 7.2, 0.0), (2.72, 5.6, -0.7), (2.72, 4.6, -1.2)],
    ]
    for i, ctrl in enumerate(routes):
        pts, _ = P._catmull(ctrl, [(1, 1)] * len(ctrl), 28)
        v = geo.curve_tube(f'vine{i}', [tuple(p) for p in pts], radius=0.022 + 0.006 * (i % 3), mat=vine_m, parent=room, res=6)
        b0 = 103.1 + 0.42 * i
        dur = 2.4
        v.data.bevel_factor_end = 0.0
        A.set_seg(v.data, 'bevel_factor_end', b0, b0 + dur, lambda b, b0=b0, dur=dur: E.smooth(E.prog(b, b0, b0 + dur)), init=0.0)
        for j in range(3, len(pts) - 1, 3):
            p = Vector(pts[j])
            bl = b0 + dur * (j / len(pts)) + 0.15
            for k in range(2):
                lf = geo.sphere(f'vine{i}_lf{j}{k}', 0.11, tuple(p + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.12, 0.12), rnd.uniform(-0.1, 0.1)))),
                                leaf_m, 10, 6, parent=room, scale=(1, 0.55, 0.12), rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))
                s1 = rnd.uniform(0.8, 1.6)
                A.set_seg(lf, 'scale', bl, bl + 1.6, lambda b, bl=bl, s1=s1: tuple(c * s1 * max(0.0, E.spring(b - bl, 0.7, 0.6)) for c in (1, 0.55, 0.12)),
                          init=(0, 0, 0))
    # the pot plant gets away
    for k in range(7):
        a = 2 * math.pi * k / 7
        lf = geo.sphere(f'pot_lf{k}', 0.3, (-2.35 + 0.22 * math.cos(a), 8.3 + 0.22 * math.sin(a), -HH + 0.62), leaf_m, 10, 6, parent=room,
                        scale=(0.5, 0.16, 1.0), rot=(0.5 * math.sin(a), -0.5 * math.cos(a), a))
        A.set_seg(lf, 'scale', 102.9, 107.2, lambda b, k=k: tuple(c * (0.55 + 1.5 * d(b) * (0.7 + 0.3 * math.sin(k * 2.1))) for c in (0.5, 0.16, 1.0)),
                  init=(0.28, 0.09, 0.55))
    # mould and water stains, drawn on like the rest of Rattmann's world; and somebody counted the days
    L, R = geo.axes_rot((0, 1, 0), (0, 0, 1)), geo.axes_rot((0, -1, 0), (0, 0, 1))
    for i, (motif, loc, rot, size, b, col) in enumerate((
            ('scribble', (-HW + 0.01, 2.2, 0.7), L, 1.3, 103.6, DD.GRAPHITE), ('spiral', (-HW + 0.01, 7.3, -0.4), L, 0.9, 104.4, DD.GREEN),
            ('scribble', (HW - 0.01, 5.3, 0.8), R, 1.5, 104.0, DD.GREEN), ('spiral', (HW - 0.01, 1.6, -0.5), R, 1.0, 105.0, DD.GRAPHITE),
            ('scribble', (HW - 0.01, 7.8, -0.6), R, 1.1, 105.4, DD.GRAPHITE))):
        DD.place(motif, loc, rot, size, b=b, dur=1.6, color=col, glow=0.0, density=2.6, parent=room, ease=E.smooth)
    DD.tally(25, (-HW + 0.012, 3.75, 0.95), (0, 1, 0), (0, 0, 1), size=0.26, beats=[103.0 + 0.16 * i for i in range(25)], color=DD.CHALK,
             parent=room, glow=0.5, dur=0.14, gap=0.42)
    # a ceiling tile lets go; dust in the air
    tile = geo.box('room_tile', (0.6, 0.6, 0.04), (-0.4, 5.2, HH - 0.02), mat=M._CACHE['room_ceil'], parent=room)

    def tile_loc(b):
        t = max(0.0, b - 105.6) * 0.6
        return (-0.4 + 0.2 * t, 5.2, max(-HH + 0.03, HH - 0.02 - 4.9 * t * t))
    A.set_seg(tile, 'location', 105.5, 108.0, tile_loc, init=(-0.4, 5.2, HH - 0.02))
    A.set_seg(tile, 'rotation_euler', 105.5, 108.0, lambda b: (2.6 * min(0.78, max(0.0, b - 105.6) * 0.6), 0.9 * min(0.78, max(0.0, b - 105.6) * 0.6), 0), init=(0, 0, 0))
    FX.dust('room_motes', (5.2, 8.6, 2.8), 300, (0, 4.5, 0), parent=room, radius=0.003, drift=(0.0, 0.0, -0.02), swirl=0.2, seed=8,
            mat=FX.dust_mat('room_dust', (1.0, 0.95, 0.85), 0.9), vis=(96.8 if M.ART else 102.0, 110.6))


def _cam(S):
    k = S.key
    ry = room_y
    # out of the ring shaft and down the aisle after the room; ease off as we catch it
    # v9 (G6): out of the tube at light speed (S11's V_PEAK), dropping out of it in the aisle: the speed falls steeply,
    # then eases into the room's own speed as we catch it at 102.75 (same arrival point as v8)
    from .s11_awaken import V_PEAK, B_OUT
    T_ = 102.75 - B_OUT
    y_arr = ry(102.75) - 0.9
    p1 = (V_PEAK - V_ROOM) * T_ / (y_arr - V_ROOM * T_)

    def hy(b):
        t = b - B_OUT
        return V_ROOM * t + (V_PEAK - V_ROOM) * T_ / p1 * (1 - (1 - t / T_) ** p1)
    for b in (100.85, 101.1, 101.35, 101.6, 101.9, 102.2, 102.5):
        y = hy(b)
        w = E.smooth(E.prog(b, 101.3, 102.75))
        k(b, (0.0, y, 0.1 * w), (-0.3 * w, y + 9 + 31 * (1 - w), 0.3 * w), lens=16 + 9 * E.smooth(E.prog(b, B_OUT, 102.75)),
          fstop=8 - 4 * w)
    k(102.75, (0.0, ry(102.75) - 0.9, 0.1), (-0.3, ry(102.75) + 9, 0.3), lens=25, fstop=4.0)
    # inside: we move a little faster than the room, so we drift through it toward the counter on the front wall
    k(103.6, (-0.25, ry(103.6) + 1.4, 0.05), (-1.1, ry(103.6) + 9, 0.6), lens=27, fstop=3.2)
    k(105.0, (-0.45, ry(105.0) + 3.0, 0.02), (-1.25, ry(105.0) + 9, 0.72), lens=30, fstop=3.2)
    k(106.4, (0.1, ry(106.4) + 4.4, 0.0), (-0.9, ry(106.4) + 9, 0.7), lens=32, fstop=3.2)
    k(107.4, (0.3, ry(107.4) + 5.3, 0.0), (0.0, ry(107.4) + 10, 0.3), lens=30, fstop=4.0)
    k(108.2, (0.15, ry(108.2) + 6.6, -0.05), (0, ry(108.2) + 16, -1.5), lens=27, fstop=5.6)
