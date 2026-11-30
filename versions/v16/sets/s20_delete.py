"""s20 delete."""
from wyg_paths import RENDERS













import math
import os
import random
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX

FLOOR = -2.0
GL = Vector((0, 55.0, 5.0))          # GLaDOS optic
MEM = Vector((0, 52.0, 11.5))        # memory sphere
DLG = Vector((0, 11.0, 6.4))         # dialog center
B_OPEN = 167.6
B_PRESS = 169.125
B_DOT = 176.0
CELL_COUNT = 30


def _cell_local(i):
    return Vector((-1.65 + i * 0.088, -0.56, 0.025))


def _progress_beat(p):
    # Inverse of the cubic progress used by the memory map and the percentage counter.
    u = (p / 4) ** (1 / 3) if p < 0.5 else 1 - ((1 - p) / 4) ** (1 / 3)
    return 170.0 + 5.75 * u


FEED = False
FEED_DIR = str(RENDERS / 'feeds' / 's20')
HERO_SPOTS = [GL + Vector(p) for p in ((-2.2, -1.7, 0.5), (2.2, -1.7, 0.5), (0.2, -1.7, 2.4))]


def build(origin):
    # v9 (G9, the user: "after the white flash you can still see the last shot's GLaDOS"): the set stayed to 177.8 (f3215),
    # visible through the fading flash in S22's room. It now ends at 177.33 (gone from f3207; the flash is 93 % at f3206)
    S = stage.Set('S20_delete', 163.8, 177.13, origin, margin=0.2)
    with S:
        _void(S)
        G = P.glados('G4', loc=tuple(GL), ceiling=9.5, base='@glados_goodbye_caroline')
        _act(G)
        P.glados_act(G, [(168.75, '@glados_goodbye_caroline', 1.0, 1.0, 0, 0, True)])
        _memory(S)
        _cam(S)
        _dialog(S)
        _side_panels(S)
        _cameras(S, G)
        _feed_camera(G)
        A.set_seg(G['eye']['light'].data, 'energy', 170.0, 177.2,
                  lambda b, e0=G['eye']['light'].data.energy: e0 * (0.35 + 0.65 * dim(b)) * (1 - E.smooth(E.prog(b, 175.9, 176.3))), init=G['eye']['light'].data.energy)
        S.set_exit(tuple(DLG), (0, 0, 0))
    return S


def dim(b):
    """1 -> 0 over the deletion: a slow fall with three sags (each camera row going), black by 175.9"""
    v = 1 - E.smooth(E.prog(b, 170.3, 175.9))
    sag = sum(0.25 * E.pulse(b, t, 0.05, 0.5) for t in (171.2, 172.9, 174.4))
    return max(0.0, v ** 1.6 * (1 - sag))


def _void(S):
    mirror = M.pbr('mirror_floor2', base=(0.004, 0.004, 0.006), rough=0.05, coat=1.0, coat_rough=0.0)
    # v8: the void now opens right behind S18's wall (local y = -5 is the wall): nothing may reach in front of it
    geo.box('void_floor', (300, 215, 0.2), (0, 102.5, FLOOR - 0.1), mat=mirror)
    cone = geo.light('void_cone', 'SPOT', tuple(GL + Vector((0, -2, 20))), geo.look_rot(Vector((0, 0.1, -1))), energy=60000,
                     color=(0.9, 0.93, 1.0), spot=16, blend=0.4, radius=0.5)
    # round 2 (H8: "while it deletes, the lights go out gradually until the screen is completely black"): her one
    # light sinks with the progress bar, in steps that stutter like a failing supply
    A.set_seg(cone.data, 'energy', 170.0, 177.2, lambda b: 60000 * dim(b), init=60000)
    geo.box('void_haze2', (80, 114.8, 40), (0, 52.6, 18), mat=M.volume('haze_void2', (0.9, 0.93, 1.0), 0.004, 0.7))
    # v8: a few motes near the doorway - without them the move out of the robots' doorway reads as standing still
    FX.dust('void_motes', (16, 22, 9), 700, (0, 7.0, 2.5), radius=0.006, drift=(0.0, 0.0, 0.01), swirl=0.1, seed=21,
            mat=FX.dust_mat('void_motes_m', (0.85, 0.9, 1.0), 0.35))


def _act(G):
    """v8 (G7): she is tiny here, so the moves are big: she looks up at her memory of Caroline, back down at us as the
    terminal opens, flinches when the Y lands, lowers her head while the memory is erased, and lifts it on the dot"""
    from .. import act as ACT
    ACT.swing_rig(G)
    ACT.perform(G, 163.8, 177.6, [(163.8, (0, 0, 0), None),
                                  (164.6, (-30, 6, 0), 1.8),      # up at the memory sphere above her
                                  (167.4, (-4, -8, 0), 1.6),      # down to us as the terminal opens
                                  (B_PRESS, (-14, 7, 0), 0.6),    # the Y lands: a flinch
                                  (170.2, (10, 0, 0), 2.2),       # her head sinks while the memory goes
                                  (B_DOT, (-8, -3, 0), 0.9)], body=0.3, breath=1.0, seed=0.4)
    ACT.iris_mood(G, 163.8, 177.6, [(163.8, 3.0), (B_PRESS, 1.2), (170.5, 2.2), (B_DOT, 3.1)])
    if M.ART:
        ACT.saccades(G, 164.0, 177.6, seed=9, amp=2.0)        # v16 (W10): the optic moves like an eye, the lens refocuses


def _memory(S):
    rnd = random.Random(3)
    m = T.text_emit_mat('mem_px', (1.0, 0.72, 0.38), 6.0)
    n = 260
    pts = []
    for i in range(n):
        # fibonacci sphere
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        th = math.pi * (3 - math.sqrt(5)) * i
        pts.append(Vector((r * math.cos(th), y, r * math.sin(th))) * 1.25)
    for i, p in enumerate(pts):
        c = geo.box(f'mem{i}', (0.16, 0.16, 0.16), tuple(MEM + p), mat=m)
        c['alpha'] = 1.0
        c['glow'] = 1.0
        # each pixel leaves when progress passes its threshold (outer/top first)
        thr = 170.0 + (rnd.random() * 0.7 + 0.3 * (1 - (p.y + 1.25) / 2.5)) * 5.8
        v = (p.normalized() * rnd.uniform(3, 7) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(1, 3))))
        spin = Vector((rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(-6, 6)))
        if M.ART:
            # v12 (L3): what is deleted goes somewhere. Each point lifts off the sphere (a small move outward first), then
            # falls in a long arc through the dark to the progress bar on the terminal in front of us and lands in the
            # cell it fills - the bar is made of her memory of Caroline.
            rank = (i * 47) % n
            cell = rank * CELL_COUNT // n
            impact = _progress_beat((cell + 0.5) / CELL_COUNT)
            thr = impact - 1.5 + 0.09 * (rank % 3) / 2
            local = _cell_local(cell)
            tgt = DLG + Vector((local.x, -local.z - 0.009, local.y))
            ctrl = MEM + p * 2.6 + Vector((rnd.uniform(-13, -10), -15.0, rnd.uniform(2, 5)))
            approach = tgt + Vector((-3.6 + 0.3 * p.x, 2.0, -2.1 + 0.18 * p.z))

            def stream(b, p=p, thr=thr, tgt=tgt, ctrl=ctrl, approach=approach):
                t = E.smooth(E.prog(b, thr, thr + 1.5))
                a = (MEM + p).lerp(ctrl, t)
                middle = ctrl.lerp(approach, t)
                z = approach.lerp(tgt, t)
                return tuple(a.lerp(middle, t).lerp(middle.lerp(z, t), t))
            A.set_seg(c, 'location', thr, thr + 1.6, stream)
            A.set_seg(c, 'scale', thr, thr + 1.6, lambda b, thr=thr: (1 - 0.72 * E.prog(b, thr + 0.3, thr + 1.5),) * 3, init=(1, 1, 1))
        else:
            A.set_seg(c, 'location', thr, thr + 1.6, lambda b, p=p, v=v, thr=thr: tuple(MEM + p + v * E.out_cubic(E.prog(b, thr, thr + 1.6))))
        A.set_seg(c, 'rotation_euler', thr, thr + 1.6, lambda b, spin=spin, thr=thr: tuple(spin * max(0, b - thr)))
        A.set_seg(c, '["alpha"]', thr, thr + 1.6, lambda b, thr=thr: 1 - E.smooth(E.prog(b, thr + 1.5, thr + 1.6)) if M.ART else 1 - E.smooth(E.prog(b, thr + 0.3, thr + 1.5)))
        if M.ART:
            def pixel_glow(b, thr=thr, lead=(rank % 8 == 0)):
                t = E.prog(b, thr, thr + 1.5)
                # The remote sphere recedes once the command starts. Only an
                # occasional leading grain carries a bright shoulder around
                # the bezel; the warm accent returns at the receiving cell.
                rest = 1.0 - 0.77 * E.smooth(E.prog(b, 169.35, 170.15))
                shoulder = E.pulse(t, 0.05, 0.12, 0.55) * (1.25 if lead else 0.06)
                return rest + shoulder + 0.90 * E.smooth(E.prog(t, 0.79, 0.99))
            A.set_seg(c, '["glow"]', 169.35, thr + 1.6, pixel_glow, init=1.0)
        else:
            A.set_seg(c, '["glow"]', thr - 0.1, thr + 1.6, lambda b, thr=thr: 1 + 4 * E.pulse(b, thr, 0.02, 0.4))
        c['_vis_range'] = (163.8, thr + 1.6)
    lt = geo.light('mem_light', 'POINT', tuple(MEM), energy=800, color=(1, 0.72, 0.4), radius=1.0)
    A.set_seg(lt.data, 'energy', 169, 177.6, lambda b: 800 * (1 - E.smooth(E.prog(b, 170, 176))), init=800)


def _cam(S):
    k = S.key
    # v8: we arrive through the robots' doorway (local y -5, 0.9 m off the floor) at speed; the speed carries us on and up
    # into the crane, which then backs away until she is tiny and alone
    k(165.0, (0, -1.9, -0.35), tuple(GL + Vector((0, 0, 1))), lens=28, fstop=5.6)
    k(165.8, (0.1, -1.4, 2.4), tuple(GL + Vector((0, 0, 1.6))), lens=25, fstop=6.3)
    # v5: one arc - up and back until she is tiny and alone, over the top, forward to the dialog as it opens, then a slow
    # drift on the spatial UI (never a dead stop) and on into the dot
    k(166.6, (0.2, -2.6, 5.9), tuple(GL + Vector((0, 0, 2.3))), lens=22, fstop=8)
    k(167.5, (0.25, -2.9, 6.7), tuple(GL + Vector((0, 0, 2.5))), lens=20, fstop=8)
    if M.ART:       # v13 (Q1): seven beats on one composition - now a slow arc across the three panes (3 m, a few degrees), still no push-in (P6)
        k(169.2, (1.55, 5.45, 6.72), tuple(DLG), lens=24, fstop=4)
        k(172.5, (0.05, 6.2, 6.56), tuple(DLG + Vector((0, 0, 0.12))), lens=24, fstop=4)
        k(175.8, (-1.45, 6.6, 6.46), tuple(DLG + Vector((0, 0, 0.22))), lens=24.4, fstop=4)
    else:
        k(169.2, (0.5, 5.6, 6.65), tuple(DLG), lens=24, fstop=4)
        k(172.5, (0.1, 6.35, 6.58), tuple(DLG + Vector((0, 0, 0.12))), lens=24, fstop=4)
        k(175.8, (-0.35, 6.75, 6.5), tuple(DLG + Vector((0, 0, 0.22))), lens=24.4, fstop=4)
    k(177.0, (-0.1, 9.6, 6.42), tuple(DLG + Vector((0, 5, 0))), lens=29, fstop=4)
    k(177.6, (0.0, 11.15, 6.4), tuple(DLG + Vector((0, 5, 0))), lens=28, fstop=4)


def _rr(name, w, h, r, depth, mat, loc, parent, z=0.0):
    return geo.poly_extrude(name, P._rrect(-w / 2, -h / 2, w / 2, h / 2, r), depth, (loc[0], loc[1], z), (0, 0, 0), mat, parent)


def _term_mat(name):
    """a terminal pane: near-black amber glass with faint scanlines"""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['Object'], sp.inputs[0])
    mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 55.0
    Lk(sp.outputs[1], mu.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'
    Lk(mu.outputs[0], fr.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.55; mr.inputs['To Max'].default_value = 1.0
    Lk(fr.outputs[0], mr.inputs['Value'])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.011, 0.0065, 0.0028, 1)
    Lk(mr.outputs['Result'], em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.38        # round 2: see-through (was 0.93) - the cameras shutting behind it must read
    Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    M._CACHE[name] = m
    return m


def _mono(adv):
    st = T.Style('SourceCodePro-Medium.ttf', size=1.0, mat=T.text_emit_mat('term_amber', M.AMBER, 1.8))
    st.size = adv / st.font.adv('M')
    return st


def _typed(name, text, st, x, y, parent, b0, dur, until=177.6):
    """one line of terminal type, letter by letter from b0 over dur beats (each letter flares as it lands)"""
    ln = T.make_line(name, [text], st, loc=(x, y, 0.025), parent=parent, align='LEFT')
    letters = [Lt for Lt in T.all_letters(ln) if Lt.glyph is not None]
    for i, Lt in enumerate(letters):
        bi = b0 + dur * i / max(1, len(letters))
        g = Lt.glyph
        g['alpha'] = 0.0
        A.set_seg(g, '["alpha"]', b0 - 0.05, until, lambda b, bi=bi: 1.0 if b >= bi else 0.0, init=0.0)
        A.set_seg(g, '["glow"]', b0 - 0.05, until, lambda b, bi=bi: 1.0 + 1.4 * E.pulse(b, bi, 0.01, 0.3), init=1.0)
    return ln, b0 + dur


def _frame(name, w, h, parent, mat):
    pts = [(-w / 2, -h / 2, 0.02), (w / 2, -h / 2, 0.02), (w / 2, h / 2, 0.02), (-w / 2, h / 2, 0.02)]
    geo.curve_tube(name, pts, radius=0.007, mat=mat, parent=parent, closed=True, res=3)
    for sx in (-1, 1):                                  # corner brackets
        for sy in (-1, 1):
            geo.box(f'{name}_c{sx}{sy}', (0.22, 0.03, 0.01), (sx * (w / 2 - 0.11), sy * (h / 2 + 0.06), 0.02), mat=mat, parent=parent)
            geo.box(f'{name}_d{sx}{sy}', (0.03, 0.22, 0.01), (sx * (w / 2 + 0.06), sy * (h / 2 - 0.11), 0.02), mat=mat, parent=parent)


def _open_scale(b_open):
    def scl(b):
        if b < B_DOT:
            s = E.antic_spring(b - b_open, 0.5, 0.62, 0.0, 0.01) if b > b_open else 0.0
            s = 0.85 + 0.15 * s if b > b_open else 0.001
            return (s, s, 1)
        t = b - B_DOT
        return (max(0.012, 1 - E.in_back(E.prog(t, 0.0, 0.35), 1.2)), max(0.02, 1 - E.in_back(E.prog(t, 0.2, 0.55), 1.2)), 1)
    return scl


def _dialog(S):
    """the main terminal: GLaDOS deletes Caroline at the prompt. The 'press' is the Y typed on B_PRESS."""
    root = geo.empty('dlg', tuple(DLG), (math.radians(90), 0, 0))   # XY plane facing -Y
    body = geo.empty('dlg_body', (0, 0, 0), (0, 0, 0), root)
    amber = M.emit('term_frame', M.AMBER, 2.2)
    W, H = 3.7, 2.25
    geo.plane('term_pane', W, H, (0, 0, 0), mat=_term_mat('term_glass'), parent=body)
    _feed(body)
    _frame('term_frame', W, H, body, amber)
    st = _mono(0.083)
    x0, y0, lh = -W / 2 + 0.16, H / 2 - 0.3, 0.205
    lines = [('APERTURE SCIENCE  ENRICHMENT CENTER', B_OPEN + 0.05, 0.3), ('PERSONALITY CONSTRUCT 0451  //  GLaDOS v3.11', B_OPEN + 0.35, 0.3),
             ('-' * 40, B_OPEN + 0.65, 0.15), ('> rm /core/memory/caroline.sys', 167.75, 0.55), ('WARNING: CONSTRUCT IS LOAD-BEARING.', 168.36, 0.18),
             ('DELETE ANYWAY? [Y/N] ', 168.6, 0.12)]
    # v15 (V8, GPT-G1): the warning and the prompt are set 0.4 beat (7 frames) before the Y - the cursor waits at the
    # empty answer, then the Y lands on its beat as before (in v14 the prompt finished 0.025 beat before the Y)
    ends = []
    for k, (txt, b0, dur) in enumerate(lines):
        ln, e = _typed(f'term_l{k}', txt, st, x0, y0 - k * lh, body, b0, dur)
        ends.append((k, len(txt), e))
    # the keystroke: Y lands on the beat with a flash of the whole pane
    yk = T.make_line('term_y', ['Y'], st, loc=(x0 + len(lines[-1][0]) * 0.083, y0 - 5 * lh, 0.025), parent=body, align='LEFT')
    for g in T.glyphs_of(yk):
        g['alpha'] = 0.0
        A.set_seg(g, '["alpha"]', B_PRESS - 0.1, 177.6, lambda b: 1.0 if b >= B_PRESS else 0.0, init=0.0)
        A.set_seg(g, '["glow"]', B_PRESS - 0.1, 177.6, lambda b: 1.0 + 4.0 * E.pulse(b, B_PRESS, 0.01, 0.5), init=1.0)
    FX.key_emit(amber, 163.8, 177.6, lambda b: 2.2 + 6.0 * E.pulse(b, B_PRESS, 0.01, 0.6))
    _typed('term_l6', 'DELETING caroline.sys', st, x0, y0 - 6 * lh, body, 169.55, 0.35)
    # the bar: 30 cells that light with the progress, and the percentage beside it
    on = T.text_emit_mat('term_cell', M.AMBER, 2.2)
    for i in range(CELL_COUNT):
        cl = geo.box(f'term_cell{i}', (0.067, 0.115, 0.01), tuple(_cell_local(i)), mat=on, parent=body)
        impact = _progress_beat((i + 0.5) / CELL_COUNT)
        cl['alpha'] = 0.0
        cl['glow'] = 0.065
        A.set_seg(cl, '["alpha"]', 169.7, 169.95, lambda b: E.smooth(E.prog(b, 169.7, 169.95)), init=0.0)
        A.set_seg(cl, '["glow"]', 169.7, 177.6, lambda b, impact=impact: 0.065 + 0.84 * E.smooth(E.prog(b, impact, impact + 0.085))
                  + 1.2 * E.pulse(b, impact, 0.055, 0.22), init=0.065)
    _typed('term_l8', 'caroline.sys DELETED.', st, x0, y0 - 8 * lh, body, 175.8, 0.3)

    marks = [_progress_beat(i / 10) for i in range(11)]
    for i in range(11):
        ln = T.make_line(f'pct{i}', [f'{i * 10:3d}%'], st, loc=(x0 + 30 * 0.088 + 0.2, y0 - 7 * lh, 0.025), parent=body, align='LEFT')
        for g in T.glyphs_of(ln):
            g['glow'] = 1.0
            g['alpha'] = 1.0
        b0 = 169.9 if i == 0 else marks[i]
        b1 = marks[i + 1] if i < 10 else 177.6
        for ob in [ln['root']] + list(ln['root'].children_recursive):
            ob['_vis_range'] = (b0, b1)
    # the block cursor: it follows the typing, then blinks at the prompt
    cur = geo.box('term_cursor', (0.07, 0.13, 0.01), (0, 0, 0.026), mat=T.text_emit_mat('term_cursor', M.AMBER, 5.0), parent=body)
    cur['alpha'] = 1.0
    cur['glow'] = 1.0
    stops = [(B_OPEN, 0, 0), (167.75, 3, 0), (168.30, 3, 30), (168.36, 4, 0), (168.54, 4, 35), (168.6, 5, 0), (168.72, 5, 21),
             (169.12, 5, 21), (169.125, 5, 22), (169.55, 6, 0), (169.95, 6, 21), (175.8, 8, 0),
             (176.1, 8, 21)]

    def cpos(b):
        k, n = 0, 0
        for i, (bb, kk, nn) in enumerate(stops):
            if b >= bb:
                k, n = kk, nn
                if i + 1 < len(stops) and stops[i + 1][1] == kk and stops[i + 1][2] > nn:     # typing along this line
                    b1, _, n1 = stops[i + 1]
                    n = nn + (n1 - nn) * min(1.0, (b - bb) / (b1 - bb))
        return (x0 + n * 0.083 + 0.04, y0 - k * lh + 0.05, 0.026)
    A.set_seg(cur, 'location', B_OPEN - 0.1, 177.6, cpos)
    A.set_seg(cur, '["alpha"]', B_OPEN - 0.1, 177.6, lambda b: 1.0 if (b * 2) % 1 < 0.6 else 0.0, init=1.0)
    A.set_seg(body, 'scale', B_OPEN - 0.2, 177.6, _open_scale(B_OPEN), init=(0.001, 0.001, 1))
    for ob in [body] + list(body.children_recursive):
        if ob.get('_vis_range') is None:
            ob['_vis_range'] = (B_OPEN - 0.1, 177.6)
    # the dot that remains, then flashes
    dot = geo.sphere('dlg_dot', 0.05, tuple(DLG), T.text_emit_mat('dlg_dot', (1, 0.8, 0.45), 20.0), 16, 8)
    dot['alpha'] = 1.0
    A.set_seg(dot, '["glow"]', B_DOT, 177.6, lambda b: 1 - 0.97 * E.smooth(E.prog(b, 176.45, 176.95)), init=1.0)
    dot['_vis_range'] = (B_DOT + 0.45, 176.95)     # v8: gone under the white flash before we reach it (a dark ball at 177.5); 4K review: 177.32 left it in f3205-3206 (anim.visible hides from ceil(frame)+1; the flash is only 45% up at 3205)


def _memmap_mat():
    """a memory map: cells of light that go dark one by one as nodes['LVL'] runs from 0 to 1"""
    name = 'dlg_memmap'
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new

    def mth(op, a, b=None, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['UV'], sp.inputs[0])
    cu, cv = mth('MULTIPLY', sp.outputs[0], 18.0), mth('MULTIPLY', sp.outputs[1], 12.0)
    cmb = N.new('ShaderNodeCombineXYZ')
    Lk(mth('FLOOR', cu), cmb.inputs[0]); Lk(mth('FLOOR', cv), cmb.inputs[1])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'
    Lk(cmb.outputs[0], wn.inputs['Vector'])
    lvl = N.new('ShaderNodeValue'); lvl.name = 'LVL'
    alive = mth('GREATER_THAN', mth('ADD', mth('MULTIPLY', wn.outputs[0], 0.96), 0.02), lvl.outputs[0])
    dying = mth('MULTIPLY', mth('SUBTRACT', 1.0, mth('MULTIPLY', mth('ABSOLUTE', mth('SUBTRACT', mth('ADD', mth('MULTIPLY', wn.outputs[0], 0.96), 0.02),
                                                                                 lvl.outputs[0])), 30.0), clamp=True), 1.0)
    cell = mth('MULTIPLY', mth('LESS_THAN', mth('FRACT', cu), 0.78), mth('LESS_THAN', mth('FRACT', cv), 0.72))
    em = N.new('ShaderNodeEmission'); em.name = 'EM'
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    mixc.inputs[6].default_value = (1.0, 0.66, 0.3, 1)
    mixc.inputs[7].default_value = (1.0, 0.16, 0.1, 1)
    Lk(dying, mixc.inputs['Factor'])
    Lk(mixc.outputs[2], em.inputs['Color'])
    Lk(mth('MULTIPLY', cell, mth('ADD', mth('MULTIPLY', alive, 2.2), mth('ADD', mth('MULTIPLY', dying, 9.0), 0.05))), em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    Lk(mth('ADD', mth('MULTIPLY', cell, 0.85), 0.1), mx.inputs[0])
    Lk(tr.outputs[0], mx.inputs[1]); Lk(em.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'
    return m


def _side_panels(S):
    """two more terminals angled toward us: the directory with caroline.sys under the selection bar (left) and the
    memory map whose cells go dark with the progress (right)"""
    amber = M.emit('term_frame', M.AMBER, 2.2)
    st = _mono(0.068)
    st_sel = T.Style('SourceCodePro-Medium.ttf', size=st.size, mat=T.text_emit_mat('term_ink', (0.03, 0.02, 0.01), 0.3))

    def pane(name, x, yaw, w, h, b_open):
        root = geo.empty(name, tuple(DLG + Vector((x, 0.55, -0.05))), (math.radians(90), 0, math.radians(yaw)))
        body = geo.empty(name + '_b', (0, 0, 0), (0, 0, 0), root)
        geo.plane(name + '_pane', w, h, (0, 0, 0), mat=_term_mat('term_glass'), parent=body)
        _frame(name + '_frame', w, h, body, amber)
        A.set_seg(body, 'scale', b_open - 0.2, 177.6, _open_scale(b_open), init=(0.001, 0.001, 1))
        return root, body
    root, body = pane('flist', -2.6, -30, 1.95, 2.05, B_OPEN + 0.25)
    files = ['chell.log', 'cake_recipe.txt', 'neurotoxin.cfg', 'caroline.sys', 'morality_core.bak', 'potato.dat', 'turret_opera.wav']
    sel = 3
    _typed('flist_h', '/core/memory/', st, -0.85, 0.8, body, B_OPEN + 0.35, 0.25)
    for i, f in enumerate(files):
        y = 0.55 - i * 0.2
        ln, _ = _typed(f'flist_t{i}', f, st_sel if i == sel else st, -0.85, y, body, B_OPEN + 0.5 + 0.06 * i, 0.2)
        if i == sel:
            for g in T.glyphs_of(ln):
                A.set_seg(g, '["alpha"]', 175.3, 176.0, lambda b: 1 - E.smooth(E.prog(b, 175.5, 175.8)), init=1.0)
    hl = M.emit('flist_sel', M.AMBER, 1.6)
    geo.box('flist_hl', (1.75, 0.17, 0.006), (0, 0.55 - sel * 0.2 + 0.045, 0.012), mat=hl, parent=body)
    FX.key_emit(hl, 163.8, 177.6, lambda b: (1.6 + 2.6 * E.pulse(b, B_PRESS, 0.02, 0.5)) * (1 - E.smooth(E.prog(b, 175.5, 175.9))) *
                (0.75 + 0.25 * math.sin(2 * math.pi * b)))
    root2, body2 = pane('mmap', 2.6, 30, 1.95, 2.05, B_OPEN + 0.4)
    _typed('mmap_h', 'MEMORY MAP', st, -0.85, 0.8, body2, B_OPEN + 0.5, 0.2)
    mm = _memmap_mat()
    geo.plane('mmap_cells', 1.6, 1.36, (0, -0.18, 0.02), mat=mm, parent=body2)
    FX.key_level(mm, 163.8, 177.6, lambda b: E.inout_cubic(E.prog(b, 170.0, 175.75)))
    for ob in [root, root2] + list(root.children_recursive) + list(root2.children_recursive):
        ob['_vis_range'] = (B_OPEN, B_DOT + 0.3)


def _feed_camera(G):
    """A real watcher-camera view; track the evaluated eye rather than a fixed rest-pose point."""
    data = bpy.data.cameras.new('s20_feed_camera')
    # A watcher's root is its wall plate, inside the housing. Put the taking lens beyond the
    # evaluated front surface and attach it to the actual tilt joint, so the housing cannot occlude it.
    arm = bpy.data.objects['g20hero0_arm']
    bpy.context.view_layer.update()
    joint = arm.matrix_world @ arm.pose.bones['UD_Rot1'].matrix
    axis = (joint.to_3x3() @ Vector((0, 0, 1))).normalized()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    front = max((ob.matrix_world @ vertex.co - joint.translation).dot(axis)
                for ob in arm.children if ob.type == 'MESH'
                for vertex in ob.evaluated_get(depsgraph).data.vertices)
    lens_at = joint.translation + axis * (front + 0.015)
    camera = geo.obj('s20_feed_camera', data)
    camera.parent = arm
    camera.parent_type = 'BONE'
    camera.parent_bone = 'UD_Rot1'
    bpy.context.view_layer.update()
    camera.matrix_world = Matrix.LocRotScale(lens_at, geo.look_rot(GL - lens_at).to_quaternion(), None)
    data.lens = 42.0
    data.clip_start = 0.05
    data.clip_end = 200.0
    c = camera.constraints.new('DAMPED_TRACK')
    c.target = bpy.data.objects[G['root'].name + '_head']
    c.track_axis = 'TRACK_NEGATIVE_Z'


def _feed(parent):
    """Keep the user's terminal typography untouched; the dim amber feed sits behind its type.

    B2 uses one atlas: no sequence lookup before the first frame or filename-offset ambiguity.
    The auxiliary pass never reads its own output; a missing atlas leaves the monitor empty.
    """
    first = os.path.join(FEED_DIR, 'atlas.png')
    if not FEED or bpy.context.scene.get('wyg_auxcam') or not os.path.isfile(first):
        return
    m, nt, out = M._new('g20_monitor')
    N, Lk = nt.nodes, nt.links.new
    tex = N.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(first, check_existing=True)
    tex.image.colorspace_settings.name = 'sRGB'
    tex.extension = 'EXTEND'
    # Each cell has a two-pixel gutter; sampling cannot bleed from neighbouring frames.
    coord = N.new('ShaderNodeTexCoord')
    scale = N.new('ShaderNodeVectorMath'); scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (640 / 8372, 360 / 4732, 1)
    Lk(coord.outputs['UV'], scale.inputs[0])
    offset = N.new('ShaderNodeCombineXYZ'); offset.name = 'ATLAS_CELL'
    # Discrete cell selection also at shutter subframes: linear keys smear across neighbouring cells.
    cell = 'min(162,max(0,floor(frame+0.5)-3029))'
    offset.inputs[0].driver_add('default_value').driver.expression = f'(({cell}%13)*644+2)/8372'
    offset.inputs[1].driver_add('default_value').driver.expression = f'((12-floor({cell}/13))*364+2)/4732'
    add_uv = N.new('ShaderNodeVectorMath'); add_uv.operation = 'ADD'
    Lk(scale.outputs[0], add_uv.inputs[0]); Lk(offset.outputs[0], add_uv.inputs[1])
    Lk(add_uv.outputs[0], tex.inputs['Vector'])
    grey = N.new('ShaderNodeRGBToBW')
    Lk(tex.outputs['Color'], grey.inputs[0])
    # Preserve an amber monochrome silhouette while making the warm optic the brightest point.
    rgb = N.new('ShaderNodeSeparateColor'); rgb.mode = 'RGB'
    Lk(tex.outputs['Color'], rgb.inputs[0])
    warm = N.new('ShaderNodeMath'); warm.operation = 'SUBTRACT'; warm.use_clamp = True
    Lk(rgb.outputs[0], warm.inputs[0]); Lk(rgb.outputs[2], warm.inputs[1])
    optic = N.new('ShaderNodeMath'); optic.operation = 'MULTIPLY_ADD'; optic.inputs[1].default_value = 1.6
    Lk(warm.outputs[0], optic.inputs[0])
    shell = N.new('ShaderNodeMath'); shell.operation = 'MULTIPLY'; shell.inputs[1].default_value = 0.35
    Lk(grey.outputs[0], shell.inputs[0]); Lk(shell.outputs[0], optic.inputs[2])
    uv = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    Lk(uv.outputs['UV'], sep.inputs[0])
    scan = N.new('ShaderNodeMath'); scan.operation = 'MULTIPLY'; scan.inputs[1].default_value = 180.0
    Lk(sep.outputs['Y'], scan.inputs[0])
    wave = N.new('ShaderNodeMath'); wave.operation = 'PINGPONG'; wave.inputs[1].default_value = 1.0
    Lk(scan.outputs[0], wave.inputs[0])
    lines = N.new('ShaderNodeMapRange'); lines.inputs['To Min'].default_value = 0.35; lines.inputs['To Max'].default_value = 1.0
    Lk(wave.outputs[0], lines.inputs['Value'])
    intensity = N.new('ShaderNodeMath'); intensity.operation = 'MULTIPLY'
    Lk(optic.outputs[0], intensity.inputs[0]); Lk(lines.outputs[0], intensity.inputs[1])
    level = N.new('ShaderNodeValue'); level.name = 'LEVEL'
    A.set_seg(nt, 'nodes["LEVEL"].outputs[0].default_value', 167.5, 177.0,
              lambda b: 0.85 * E.smooth(E.prog(b, B_OPEN, B_OPEN + 0.3)) * (1 - E.smooth(E.prog(b, 176.0, 176.25))), init=0.0)
    gain = N.new('ShaderNodeMath'); gain.operation = 'MULTIPLY'
    Lk(intensity.outputs[0], gain.inputs[0]); Lk(level.outputs[0], gain.inputs[1])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.52, 0.15, 1.0)
    Lk(gain.outputs[0], em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    add = N.new('ShaderNodeAddShader')
    Lk(tr.outputs[0], add.inputs[0]); Lk(em.outputs[0], add.inputs[1]); Lk(add.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    panel = geo.plane('g20_monitor', 1.18, 0.664, (1.19, -0.62, 0.008), mat=m, parent=parent)
    panel.visible_shadow = False


def _hatches(roots, spots, t_off, recv):
    """round 2 (H8: "the little cameras shut one by one - wall panels turning over to close"): each camera sits on its
    own wall panel; when it powers down (lens out, head dropped) the panel turns over on its horizontal axis, takes the
    camera into the wall and shows its blank back. The wall stands 1.2 m behind so the panels have room to turn."""
    face = M.pbr('g20_hatch', (0.10, 0.105, 0.115), rough=0.42, metal=0.6)
    for i, root in enumerate(roots):
        pos, n = spots[i]
        n = Vector((n[0], n[1], 0)).normalized()
        yaw = math.atan2(n.x, -n.y)
        c = Vector(pos) - n * 0.08
        piv = geo.empty(f'g20hatch{i}', tuple(c), (0, 0, yaw))
        root.parent = piv
        root.matrix_parent_inverse = (Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z')).inverted()
        plate = geo.box(f'g20hatch{i}_p', (1.9, 0.1, 1.9), (0, 0, 0), mat=face, parent=piv, bev=0.02)
        recv.objects.link(plate)
        t0 = t_off[i] + 0.3
        sg = 1 if i % 2 else -1

        def rot(b, t0=t0, yaw=yaw, sg=sg):
            # v12 (M1): slower (1.1 beat, was 0.55) and readable: a small turn the wrong way first, the turn, an overshoot,
            # a settle
            u = E.prog(b, t0, t0 + 1.1)
            a = math.pi * (E.inout_cubic(min(1.0, u * 1.2)) - 0.05 * math.sin(math.pi * min(1.0, u * 4.0)) * (1 - min(1.0, u * 4.0))
                           + 0.05 * math.sin(math.pi * u) * (1 - u))
            return (sg * a, 0, yaw)
        A.set_seg(piv, 'rotation_euler', t0, t0 + 1.1, rot, init=(0, 0, yaw))
        A.set_seg(piv, 'location', t0 - 0.3, t0 + 1.2, lambda b, t0=t0, c=c.copy(), n=n.copy():
                  tuple(c - n * (0.14 * E.pulse(b, t0 - 0.12, 0.12, 0.45))), init=tuple(c))          # it draws back into the wall before it turns
        for ob in [root] + list(root.children_recursive):
            ob['_vis_range'] = (163.8, t0 + 0.75)


def _cameras(S, G):
    """v10 (G17): the cameras of her chamber on a dark wall behind her (only its far half, so nothing comes between us and
    her): cyan lenses in rings in the void. They watch her; when she looks up at Caroline's memory they look up at it;
    they keep looking at that memory even when the terminal opens; they flinch as the Y lands; while it is erased they
    power down one by one - lens out, head dropping like the game's disabled camera - the last on the dot."""
    import random as _r
    dark = M.panel_grid('g20_wall', tile=3.0, seam=0.05, base=(0.012, 0.013, 0.015), seam_col=(0.002, 0.002, 0.003), rough=0.45, metal=0.5, vary=0.3)
    C, R = GL.to_2d(), 22.0
    zs = (FLOOR + 4.0, FLOOR + 8.0, FLOOR + 12.0)
    far = lambda a: math.sin(a) > -0.15
    bm_wall = geo.cyl('g20_wall', R + 1.25, 18.0, 128, (C.x, C.y, FLOOR + 9.0), mat=dark, cap=False)
    # keep only the far half of the wall
    import bmesh
    bm = bmesh.new(); bm.from_mesh(bm_wall.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not far(math.atan2(f.calc_center_median().y, f.calc_center_median().x))], context='FACES')
    bm.to_mesh(bm_wall.data); bm.free()
    spots = P.ring_spots(C, R, zs, 30, skip=lambda a: not far(a))
    jit = _r.Random(20)

    def rank(i):
        pos, _ = spots[i]
        a = abs(math.atan2(pos.y - C.y, pos.x - C.x) - math.pi / 2)          # 0 right behind her
        return -a - 0.16 * (pos.z - zs[0]) / 4.0 + jit.uniform(-0.12, 0.12)
    order = sorted(range(len(spots)), key=rank)
    # eased: the first go slowly, one at a time; the last ones behind her go in a run
    t_off = {i: 170.3 + 5.35 * (k / (len(spots) - 1)) ** 0.8 for k, i in enumerate(order)}
    rnd = random.Random(20)
    hunts = []
    for i in range(len(spots)):
        corrections = []
        for beat in (163.8, 166.2, 168.1, 170.1, 172.7, 175.0):
            corrections.append((beat + rnd.uniform(0, 0.3), Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.08, 0.08)))))
        hunts.append(corrections)

    def focus(b, i):
        pos, n = spots[i]
        d = (pos - GL).length
        t = GL + Vector((0, 0, 1.0))
        t = t.lerp(MEM, E.spring(b - (164.5 + 0.01 * d), response=0.8, damping=0.6))
        off = Vector((0, 0, 0))
        for t0, correction in hunts[i]:
            if b >= t0:
                off = off.lerp(correction, E.out_cubic(E.prog(b, t0, t0 + 0.14)))
        t += off
        t = t + Vector((0.6 * E.pulse(b, B_PRESS, 0.02, 0.35) * math.sin(i), 0, 0.8 * E.pulse(b, B_PRESS, 0.02, 0.35)))
        drop = E.smooth(E.prog(b, t_off[i], t_off[i] + 0.35))
        return t.lerp(pos + n * 3.0 + Vector((0, 0, -6.0)), drop)

    def power(b, i):
        flick = 0.35 if (t_off[i] - 0.25 < b < t_off[i] and int(b * 24) % 2) else 1.0
        return flick * (1 - E.smooth(E.prog(b, t_off[i], t_off[i] + 0.2)))
    recv = bpy.data.collections.new('g20_recv')
    # At 22 m the old 12 m cones ended in empty space; scale their geometry, not their glow.
    beam = {i: (lambda b, i=i: power(b, i) * (0.38 + 0.35 * E.pulse(b, 165.1, 0.12, 0.6)))
            for i in range(len(spots)) if spots[i][0].z < zs[2] - 0.1 and i % 2 == 0}
    roots = P.security_cameras('g20cam', spots, focus, 163.8, 177.6, power=power, beam=beam, recv=recv, beam_size=(2.0, 2.15))
    rim = P.camera_rim('g20_rim', recv, tuple(GL + Vector((0, -1, 9))), 15000, radius=2.0)
    A.set_seg(rim.data, 'energy', 170.0, 177.2, lambda b: 15000 * (1 + 3.0 * E.smooth(E.prog(b, 168.6, 170.0))) * (0.25 + 0.75 * dim(b)) * (1 - E.smooth(E.prog(b, 175.6, 176.0))), init=15000)
    _hatches(roots, spots, t_off, recv)
    hero = [(p, Vector((GL.x - p.x, GL.y - p.y, 0)).normalized()) for p in HERO_SPOTS]
    recv_h = bpy.data.collections.new('g20_recv_hero')

    def hero_focus(b, i):
        return GL.lerp(HERO_SPOTS[i] + Vector((0, 0, -6)), E.smooth(E.prog(b, 176, 176.35)))

    P.security_cameras('g20hero', hero, hero_focus, 163.8, 177.6,
                       power=lambda b, i: 1 - E.smooth(E.prog(b, 176, 176.2)),
                       hang=GL.z + 6.0, recv=recv_h, lens=5.0)
    hrim = P.camera_rim('g20_hero_rim', recv_h, tuple(GL + Vector((0, -3, 2))), 260, radius=1.0)
    A.set_seg(hrim.data, 'energy', 170.0, 177.2, lambda b: 260 * (0.3 + 0.7 * dim(b)) * (1 - E.smooth(E.prog(b, 175.9, 176.2))), init=260)
    for i in range(len(hero)):
        target = bpy.data.objects[f'g20hero{i}_tgt']
        follow = target.constraints.new('COPY_LOCATION')
        follow.target = bpy.data.objects[G['root'].name + '_head']
        from ..tb import fr
        for beat, value in ((163.8, 1.0), (176.0, 1.0), (176.35, 0.0)):
            follow.influence = value
            follow.keyframe_insert('influence', frame=fr(beat))
