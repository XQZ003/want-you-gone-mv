"""s17 goodbye."""










import math
import random
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

FLOOR = -1.65
CUBE_P = Vector((0, 14.0, FLOOR + 1.3))
B_WHIP = 147.75
EYE2 = Vector((-9.0, 9.0, 0.3))           # GLaDOS optic for the whip-pan (looking +X toward the camera)


def build(origin):
    # v12 (L1 self-check, f2476): the whole chamber used to appear in one frame at 136.8, seen through the lift's glass.
    # It is now there from 134.6, while the car is still coming down to it.
    S = stage.Set('S17_goodbye', 136.9, 153.5, origin, margin=0.1, lead=2.3 if M.ART else None)
    with S:
        _room(S)
        _cube(S)
        G = P.glados('G3', loc=tuple(EYE2), rot=(0, 0, math.radians(90)), ceiling=11.0, base='@glados_its_been_fun')
        # Keep the original cameras and heartbeat; only borrow a restrained part of her game performance.
        P.glados_act(G, [(148.5, '@glados_its_been_fun', 1.7, 0.2, 6, 12, False)])
        # v8 (G7): a slow tilt toward us as we cross the dark to her, then she settles into the stare (the saccades stay)
        from .. import act as ACT
        ACT.swing_rig(G)
        if M.ART:
            # v15 (V5): slow where grief is slow, decisive where she catches herself. She drifts toward the cube as we come,
            # sinks on the goodbye (L21) and stays down; on L22 the head comes up to us in half a beat (she has caught
            # herself), flinches on its second word and turns a little away on 'meant', then settles to watch us go.
            ACT.perform(G, 141.0, 153.5, [(141.0, (0, 0, 0), None), (142.6, (6, -3, -7), 1.6),
                                          (144.25, (10, -2, -9), 1.3), (146.6, (9, -1.5, -10), 1.0),
                                          (147.92, (8.0, -1.0, -9.0), 0.15), (148.0, (-2.5, 2.5, 0.0), 0.45),
                                          (149.0, (-3.5, 4.0, 1.0), 0.3), (150.25, (-1.0, -3.0, 2.5), 0.35),
                                          (151.3, (1.5, -1.0, 0.0), 0.8)], body=0.2, breath=0.5, seed=0.7, damping=0.72)
        else:
            ACT.perform(G, 141.0, 153.5, [(141.0, (0, 0, 0), None), (144.25, (5, -7, 0), 2.0), (147.6, (-2, 4, 0), 1.8),
                                          (150.0, (1, 0, 0), 2.0)], body=0.25, breath=0.6, seed=0.7)
        _eye(G)
        _cam(S)
        _vigil(S)
        _saccades(G)
        if M.ART:
            ACT.saccades(G, 137.2, 153.5, seed=7, amp=1.2)    # v16 (W10): the optic moves like an eye, the lens refocuses
        _cameras(S)                # v10 (G17)
        S.set_exit((EYE2.x + 3.0, EYE2.y, EYE2.z), (0, 0, 0))
    return S


def _room(S):
    floor = M.pbr('bk_floor', base=(0.01, 0.01, 0.012), rough=0.15, metal=0.3)
    geo.box('bk_floor', (80, 80, 0.2), (0, 14, FLOOR - 0.1), mat=floor)
    # the elevator doors behind us (outer shell of the tube bottom)
    cs = geo.light('cube_spot', 'SPOT', tuple(CUBE_P + Vector((0.5, -1.0, 9.0))), geo.look_rot(Vector((-0.05, 0.1, -1))),
                   energy=2200, color=(1.0, 0.95, 0.9), spot=18, blend=0.3, radius=0.2)
    # v8 (G3): its glow in the haze popped into view as we left the car (137.5) - it comes on as the doors open
    cs.data.volume_factor = 0.35
    A.set_seg(cs.data, 'energy', 136.9, 138.2, lambda b: 2200 * E.smooth(E.prog(b, 137.0, 138.0)), init=0.0)
    geo.box('bk_haze', (40, 40, 16), (0, 14, 6), mat=M.volume('haze_bk', (1, 0.95, 0.95), 0.012, 0.6))
    # incinerator hatch under the pedestal: glows orange when it opens
    hatch_m = M.emit('hatch_fire', (1.0, 0.35, 0.06), 0.0)
    hatch = geo.cyl('hatch_glow', 0.9, 0.02, 48, tuple(Vector((CUBE_P.x, CUBE_P.y, FLOOR + 0.005))), mat=hatch_m)
    def furnace(b):
        open_light = E.smooth(E.prog(b, 144.0, 145.0))
        embers = 1 - 0.62 * E.smoother(E.prog(b, 145.9, 147.3))
        return open_light * embers * (1 + 0.09 * E.fbm(b * 3, 3))

    A.set_seg(hatch_m.node_tree, M.socket_path('EM', 'Strength'), 136.9, 153.5, lambda b: 5.0 * furnace(b))
    fl = geo.light('hatch_light', 'POINT', tuple(Vector((CUBE_P.x, CUBE_P.y, FLOOR + 0.3))), energy=0,
                   color=(1.0, 0.4, 0.1), radius=0.6)
    A.set_seg(fl.data, 'energy', 136.9, 153.5, lambda b: 118 * furnace(b), init=0.0)


def _cube(S):
    root = geo.empty('cc_root', tuple(Vector((CUBE_P.x, CUBE_P.y, FLOOR))))
    ped = geo.cyl('cc_ped', 0.55, 0.9, 64, (0, 0, 0.45), mat=M.glossy_white('pedestal2'), parent=root, bev=0.03)
    cube = P.storage_cube('companion', 0.7, companion=True, loc=(0, 0, 0.9 + 0.35),
                          rot=(0, 0, math.radians(200 if M.ART else 20)), parent=root)      # v15: turned to show the scarred face
    if M.ART:
        from . import scar          # v15 (V10, GPT-G3): its old wound - the same scar the shed's cube carries in s27
        scar.apply(cube, 0.7)

    A.set_seg(root, 'location', 143.8, 152.6, lambda b: (CUBE_P.x, CUBE_P.y, FLOOR - 2.4 * E.inout_cubic(E.prog(b, 144.25, 147.6))))
    # hearts breathe on the sparse beats (v10, G20: the game's cube had lost them - its hearts are in its texture; they
    # glow again, and their pink reaches the floor and the cameras hung near it)
    hits = sorted(set(round(h * 4) / 4 for h in D.kicks(136, 152) + D.snares(136, 152)))

    def heart(b):
        s = 1.5 + 0.6 * math.sin(2 * math.pi * b / 4)
        for h in hits:
            if h <= b:
                s += 3.0 * E.pulse(b, h, 0.03, 0.5)
        return s
    hm = M._CACHE.get('heart_pink')
    if hm is not None:
        A.set_seg(hm.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 136.9, 153.5, heart)
    else:
        for nt in P.companion_heart(cube):
            A.set_seg(nt, 'nodes["HEART"].outputs[0].default_value', 136.9, 153.5, lambda b: 1.6 * heart(b))
    lt = geo.light('heart_glow', 'POINT', (0, -0.6, 1.3), energy=15, color=M.PINK, radius=0.3, parent=root)
    A.set_seg(lt.data, 'energy', 136.9, 153.5, lambda b: 6 * heart(b))


def _eye(G):
    eye = G['eye']
    g3 = eye['glow'].data.materials[0].copy()
    eye['glow'].data.materials[0] = g3
    words, beats = D.words(23)
    b_squint = beats[-2]    # 'meant'
    if M.ART:
        # v15 (V5): her face in the iris. As we come it softens; on the goodbye (L21) it opens slowly - the wide pupil of
        # grief - with a fine flutter of the blades and the light going down; a blink as she catches herself (147.9), the
        # lens closes onto us and hunts (L22), an involuntary flinch on its second word, the squint on 'meant', and then
        # she puts the mask back on (151.2) and the light comes back up.
        from .. import act as ACT
        mood = ACT.iris_states([(136.9, 2.6, 1.0), (143.0, 2.9, 1.5), (144.25, 3.15, 2.0), (148.0, 1.9, 0.4),
                                (b_squint, 0.75, 0.3), (151.2, 2.2, 0.9)])
        snaps = [(beats[1] + 0.04, 0.9, 0.15, 0.08, 0.45)]
        face = ACT.iris_score(lambda b: mood(b) + 0.05 * math.sin(b * 2), snaps=snaps, blinks=[147.9],
                              hunts=[(148.0, 0.25)], trembles=[(144.25, 147.6, 0.06)])
        P.animate_aperture(eye['iris'], face, 136.9, 153.5)
        light = lambda b: 3.5 - 0.9 * E.window(b, 144.25, 147.85, 1.2, 0.25) + 1.2 * E.pulse(b, 148.0, 0.03, 1.0)
        A.set_seg(g3.node_tree, M.socket_path('EM', 'Strength'), 136.9, 153.5,
                  ACT.glow_score(light, snaps=snaps, blinks=[147.9], flash=0.4))
    else:
        A.set_seg(g3.node_tree, M.socket_path('EM', 'Strength'), 136.9, 153.5, lambda b: 3.5 + 1.5 * E.pulse(b, 148.0, 0.03, 1.0))

        def u(b):
            base = 2.8
            if b > b_squint - 0.1:
                base = base - 2.1 * E.spring(b - (b_squint - 0.1), 0.4, 0.6)
            return base + 0.1 * math.sin(b * 2)
        P.animate_aperture(eye['iris'], u, 136.9, 153.5)
    geo.light('eye_key', 'SPOT', tuple(EYE2 + Vector((2.5, -1.5, 2.0))), geo.look_rot(Vector((-2.5, 1.5, -2.0))),
              energy=400, color=(0.9, 0.95, 1.0), spot=30, blend=0.5, radius=0.2)
    # v7 (G12): a cold light behind her, through the haze: on the whip-pan (147.3-148) the frame sweeps across her
    # silhouette - body, cables, the hanging machinery - instead of half a second of black
    # (an area light here washed the whole room grey; a narrow beam from behind and above, up only for the pan, does it)
    src = EYE2 + Vector((-6.0, 1.5, 6.0))
    bk = geo.light('g3_back', 'SPOT', tuple(src), geo.look_rot(EYE2 + Vector((0.5, 0, -0.5)) - src), energy=0, color=(0.72, 0.84, 1.0),
                   spot=22, blend=0.7, radius=0.3)
    # and a line of floor guide lights that chases from the incinerator to her just before the pan, so the pan follows it
    led = M.emit('g3_floor_led', (0.75, 0.88, 1.0), 3.5)
    p0, p1 = Vector((-0.6, 12.4, FLOOR + 0.012)), Vector((EYE2.x + 1.6, EYE2.y + 0.3, FLOOR + 0.012))
    n = 26
    side = (p1 - p0).cross(Vector((0, 0, 1))).normalized() * 0.32
    yaw = math.atan2((p1 - p0).y, (p1 - p0).x)
    for i in range(n):
        t = i / (n - 1)
        for sgn in (-1, 1):
            d = geo.box(f'g3_led{i}_{sgn}', (0.16, 0.05, 0.012), tuple(p0.lerp(p1, t) + side * sgn), (0, 0, yaw), led)
            A.set_seg(d, 'scale', 146.0, 150.0, lambda b, t=t: (E.smooth(E.prog(b, 146.55 + 0.6 * t, 146.65 + 0.6 * t)),) * 3, init=(0, 0, 0))
    # her cables hang across the dark the pan sweeps through (all at least 35 degrees off the later close-ups' eye line),
    # each with a few amber lamps at our height: in the pan they streak across the frame
    blk = M.black_metal()
    amber = M.emit('g3_cable_led', (1.0, 0.6, 0.15), 4.0)
    for ci, (cx, cy) in enumerate(((-5.0, 10.7), (-6.6, 11.7), (-8.4, 12.9), (-10.6, 13.6), (-12.8, 14.6))):
        geo.cyl(f'g3_hang{ci}', 0.035, 11.0 - (-1.2), 10, (cx, cy, (11.0 - 1.2) / 2), mat=blk)
        for li in range(5):
            geo.cyl(f'g3_hang{ci}_l{li}', 0.05, 0.06, 12, (cx, cy, -0.9 + li * 0.55 + 0.17 * (ci % 2)), mat=amber)
    A.set_seg(bk.data, 'energy', 146.5, 150.0, lambda b: 900 * E.smooth(E.prog(b, 146.9, 147.3)) * (1 - 0.9 * E.smooth(E.prog(b, 147.9, 148.8))),
              init=0.0)


def _cam(S):
    k = S.key
    c = CUBE_P + Vector((0, 0, 0.15))
    # B2: follow 75% of her actual performance, retaining a visible downward gesture.
    from .. import tb
    scene = bpy.context.scene
    saved = scene.frame_current
    pose_tracks = [tr for tr in A._TRACKS.values()
                   if tr.owner.name.startswith('G3') and tr.path in ('rotation_euler', 'location', 'scale')]
    saved_pose = [(tr, tuple(getattr(tr.owner, tr.path))) for tr in pose_tracks]
    follows = {}
    for beat in (149.4, 150.4, 151.4):
        scene.frame_set(round(tb.fr(beat)))
        for tr in pose_tracks:
            setattr(tr.owner, tr.path, tr.value(tb.bt(scene.frame_current)))
        bpy.context.view_layer.update()
        follows[beat] = (bpy.data.objects['G3_head'].matrix_world.translation - EYE2) * 0.75
    scene.frame_set(saved)
    for tr, value in saved_pose:
        setattr(tr.owner, tr.path, value)
    # v5: wait for the doors, glide out through them, drift round the cube while it sinks - then, instead of the old
    # whip-pan and jump, one unhurried move across the dark to her optic, and a quarter turn away into the rain
    k(138.0, (0.0, -0.1, 0.0), tuple(c), lens=35, fstop=2.8)
    k(139.6, (0.05, 1.6, -0.03), tuple(c), lens=38, fstop=2.8)
    k(143.0, (0.4, 6.0, -0.3), tuple(c), lens=50, fstop=2.0)
    k(146.3, (0.72, 6.12, -0.33) if M.ART else (1.3, 6.3, -0.36), tuple(c - Vector((0, 0, 0.5))), lens=55, fstop=2.0)      # v12 (L2): a rest - 0.35 m in 3.3 beats
    k(147.3, (0.2, 7.0, -0.2), (-4.0, 10.5, -0.2), lens=50, fstop=2.8)
    k(148.2, (EYE2.x + 5.4, EYE2.y - 0.4, EYE2.z - 0.15), tuple(EYE2), lens=45, fstop=3.5)
    k(149.4, EYE2 + Vector((2.1, 0, 0)) + follows[149.4] * 0.5, EYE2 + follows[149.4], lens=46, fstop=3.5)
    k(150.4, EYE2 + Vector((1.775, 0, 0.005)) + follows[150.4] * 0.5, EYE2 + follows[150.4], lens=47, fstop=3.5)
    k(151.4, EYE2 + Vector((1.45, 0, 0.01)) + follows[151.4] * 0.5, EYE2 + follows[151.4], lens=48, fstop=3.5)
    k(152.3, (EYE2.x + 2.1, EYE2.y + 0.4, EYE2.z + 0.2), (EYE2.x + 0.8, EYE2.y + 4.0, EYE2.z + 0.3), lens=38, fstop=4.5)


def _vigil(S):
    """a vigil for the cube: a ring of small candles round the pedestal, chalk hearts on the floor, dust in the cone of
    light; when the pedestal sinks, embers rise from the hatch and somebody crosses the cube out."""
    rnd = random.Random(3)
    base = Vector((CUBE_P.x, CUBE_P.y, FLOOR))
    wax = M.pbr('vigil_wax', (0.8, 0.74, 0.6), rough=0.5, sheen=0.3)
    fm = M.emit('vigil_flame', (1.0, 0.62, 0.22), 26.0)
    for i in range(14):
        a = 2 * math.pi * i / 14 + rnd.uniform(-0.12, 0.12)
        r = 1.75 + rnd.uniform(-0.2, 0.25)
        h = rnd.uniform(0.07, 0.2)
        p = base + Vector((r * math.cos(a), r * math.sin(a), 0))
        geo.cyl(f'vig{i}', 0.035, h, 12, p + Vector((0, 0, h / 2)), mat=wax)
        fl = geo.sphere(f'vig{i}_f', 0.018, p + Vector((0, 0, h + 0.03)), fm, 8, 6, scale=(1, 1, 2.0))
        # v12 (L4): the flames are part of the scene's acting. As the pedestal starts down they lean in toward the cube, as if
        # the air went with it; then they go out one after another round the ring, nearest the camera last - each flares
        # for an instant and is gone. By the time we turn to her the only light left is her eye.
        order = ((a - math.pi * 1.5) % (2 * math.pi)) / (2 * math.pi)          # 0 at the far side from us .. 1 back round
        t_out = 145.2 + 2.0 * (order if order < 0.5 else 1 - order) * 2.0 if M.ART else 999.0

        def flame(b, i=i, t_out=t_out):
            k_ = 1.0
            if b > t_out - 0.12:
                k_ = (1 + 0.6 * E.pulse(b, t_out - 0.06, 0.05, 0.08)) * (1 - E.smooth(E.prog(b, t_out, t_out + 0.18)))
            return (k_ * (1 + 0.15 * E.fbm(b * 3, i)), k_ * (1 + 0.15 * E.fbm(b * 3, i + 40)), max(0.001, k_ * 2.0 * (1 + 0.22 * E.fbm(b * 4, i + 80))))
        A.set_seg(fl, 'scale', 136.9, 153.5, flame)
        if M.ART:
            lean = lambda b: 0.42 * E.spring(b - 144.1, 0.9, 0.45) * (1 + 0.25 * E.fbm(b * 5, i + 7)) if b > 144.1 else 0.0
            A.set_seg(fl, 'rotation_euler', 143.9, 153.5, lambda b, a=a, lean=lean: (math.sin(a) * lean(b), -math.cos(a) * lean(b), 0.0), init=(0, 0, 0))
    lt = geo.light('vigil_light', 'POINT', tuple(base + Vector((0, -1.2, 0.35))), energy=26, color=(1.0, 0.62, 0.3), radius=1.2, shadow=False)
    A.set_seg(lt.data, 'energy', 136.9, 153.5, lambda b: 26 * (1 + 0.2 * E.fbm(b * 4, 5)) * ((1 - E.smooth(E.prog(b, 145.2, 147.3))) if M.ART else 1.0))
    # chalk on the floor (the camera sees it at a grazing angle, so the drawings are stretched toward it)
    z = FLOOR + 0.004
    for i, (dx, dy, s, col, bb) in enumerate(((-1.3, -2.9, 0.9, DD.PINK, 139.0), (1.5, -3.3, 0.7, DD.CHALK, 140.0), (0.2, -4.1, 1.1, DD.PINK, 141.0),
                                              (-2.8, -1.6, 0.6, DD.CHALK, 142.0), (2.9, -1.4, 0.8, DD.PINK, 143.0))):
        ob = DD.place('heart', base + Vector((dx, dy, z - FLOOR)), (0, 0, rnd.uniform(-0.3, 0.3)), s, b=bb, dur=0.9, color=col, glow=1.6)
        ob.scale = (1.0, 2.2, 1.0)
    cc = DD.place('cube_heart', base + Vector((-0.2, -5.6, z - FLOOR)), (0, 0, 0.06), 1.25, b=0.0, dur=0.0, color=DD.CHALK, glow=1.4)
    cc.scale = (1.0, 2.2, 1.0)
    xx = DD.place('cross', base + Vector((-0.2, -5.6, z - FLOOR + 0.004)), (0, 0, 0.0), 1.5, b=146.3, dur=0.5, color=DD.RED, glow=3.0, density=2.0)
    xx.scale = (1.0, 2.2, 1.0)
    wy = DD.place('w_why', base + Vector((2.6, -5.2, z - FLOOR)), (0, 0, -0.12), 0.5, b=146.9, dur=0.6, color=DD.CHALK, glow=1.6)
    wy.scale = (1.0, 2.2, 1.0)
    # embers from the incinerator, dust in the spot
    FX.burst('hatch_embers', 55, tuple(base + Vector((0, 0, 0.1))), b=144.3, life=2.9, speed=0.65, spread=0.58, direction=(0, 0, 1), gravity=-0.52,
             drag=0.5, size=0.017, loop=True, b_end=147.25, mat=M.emit('hatch_ember', (1.0, 0.39, 0.09), 9.0), seed=8, box=(1.2, 1.2, 0.05))
    FX.dust('vigil_dust', (3.6, 3.6, 9.0), 420, tuple(CUBE_P + Vector((0, 0, 3.5))), radius=0.005, drift=(0.0, 0.0, -0.012), swirl=0.12, seed=7,
            mat=FX.dust_mat('vigil_dustm', (1.0, 0.92, 0.85), 0.1))


def _saccades(G):
    """her eye is alive: small quick darts of the head while she stares (148 -> 152)"""
    rnd = random.Random(12)
    t, jumps = 148.35, []
    while t < 152.0:
        jumps.append((t, rnd.uniform(-0.035, 0.035), rnd.uniform(-0.02, 0.02)))
        t += rnd.choice((0.5, 0.75, 1.0))

    def fn(b):
        yaw = pit = 0.0
        for (t0, y, p) in jumps:
            if t0 <= b:
                w = E.out_cubic(E.prog(b, t0, t0 + 0.08))
                yaw, pit = yaw + (y - yaw) * w, pit + (p - pit) * w
        return (pit, 0, yaw)
    A.add_seg(G['head'], 'rotation_euler', 148.0, 152.4, fn)


C17, R17 = Vector((-4.5, 11.5)), 13.5        # the dark wall round the cube and GLaDOS


def _cameras(S):
    """v10 (G17, the user: "in the goodbye and the delete, add the little cameras in the walls of her chamber that
    interact with GLaDOS, animated the way they are in the game, to carry her feelings and where she is looking"). The
    vast black room gets her chamber's wall: three rings of the game's security cameras, cyan lenses in the dark
    (records/feedback_on_v9/37). Their lenses wake one after another as the doors part; they keep watch round the room,
    then turn to the cube - the turn rolls round the wall from the cameras nearest it - and follow it down into the
    incinerator; when we cross to GLaDOS they swing to her, and as she stares into our lens they all stare at us too,
    and twitch with her squint on 'meant'."""
    dark = M.panel_grid('g17_wall', tile=2.4, seam=0.04, base=(0.018, 0.019, 0.022), seam_col=(0.003, 0.003, 0.004), rough=0.4, metal=0.5, vary=0.3)
    rail = M.pbr('g17_rail', (0.03, 0.031, 0.034), rough=0.35, metal=0.8)
    door = math.atan2(-C17.y, -C17.x)                    # the way in from the elevator (origin)
    geo.cyl('g17_wall', R17 + 0.3, 11.0, 96, (C17.x, C17.y, FLOOR + 5.5), mat=dark, cap=False)
    zs = (FLOOR + 3.0, FLOOR + 5.3, FLOOR + 7.6)
    rails = [geo.torus(f'g17_rail{z:.1f}', R17 + 0.18, 0.06, (C17.x, C17.y, z - 0.25), mat=rail, seg=128, rseg=6) for z in zs]
    spots = P.ring_spots(C17, R17, zs, 26, skip=lambda a: abs(math.atan2(math.sin(a - door), math.cos(a - door))) < 0.22)
    words, beats = D.words(23)
    b_squint = beats[-2]

    def cube_at(b):
        return CUBE_P + Vector((0, 0, 0.0 - 2.4 * E.inout_cubic(E.prog(b, 144.25, 147.6))))

    def servo(b, t0, resp):
        """0 -> 1 the way a camera's motor does it: a snap, a little too far, back (v10, G19)"""
        return E.spring(b - t0, response=resp, damping=0.6)

    def make(spots, seed):
        """focus, lock time on the cube, on GLaDOS and on our lens for a set of cameras"""
        rnd = random.Random(seed)
        hunts = []
        for i in range(len(spots)):            # small corrections while it holds a subject: it is watching, not parked
            t, js = 140.6 + rnd.uniform(0, 1.5), []
            while t < 153.0:
                js.append((t, Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), rnd.uniform(-0.08, 0.08)))))
                t += rnd.choice((1.25, 1.75, 2.5, 3.0))
            hunts.append(js)

        def t_cube(i):
            return 139.4 + 0.06 * (spots[i][0].to_2d() - CUBE_P.to_2d()).length

        def t_g(i):
            return 147.15 + 0.03 * (spots[i][0].to_2d() - EYE2.to_2d()).length

        def t_us(i):
            return 148.3 + 0.04 * (spots[i][0].to_2d() - EYE2.to_2d()).length

        def focus(b, i):
            pos, n = spots[i]
            ph = 0.73 * i + seed
            scan = pos + n * 6.0 + Vector((2.5 * math.sin(0.6 * b + ph), 2.5 * math.cos(0.45 * b + ph), -1.0 + 0.8 * math.sin(0.5 * b + 1.3 * ph)))
            t = scan.lerp(cube_at(b), servo(b, t_cube(i), 0.9))
            t = t.lerp(EYE2, servo(b, t_g(i), 0.6))
            # v12 (M6, the user: "the cameras turn too fast to read - it looks like dropped frames"): they followed our lens
            # through the whip-pan out (152.3). They now stop following at 151.5 and stay on where we were.
            t = t.lerp(CM.cam_local(S, (min(b, 151.5) if M.ART else b) - 0.1)[0], servo(b, t_us(i), 0.65))
            if M.ART and b > 151.6:
                t = t.lerp(pos + n * 3.0 + Vector((0, 0, -4.0)), E.smooth(E.prog(b, 151.6 + 0.02 * i, 153.2 + 0.02 * i)))
            off = Vector((0, 0, 0))
            for (t0, d) in hunts[i]:
                if t0 <= b:
                    off = off.lerp(d, E.out_cubic(E.prog(b, t0, t0 + 0.12)))
            return t + off + Vector((0, 0, 0.3 * E.pulse(b, b_squint, 0.03, 0.4)))

        def sight(i, gain):
            """its line of sight in the haze: nothing while it scans, a flash as it locks on, a faint line while it
            holds; it swings to GLaDOS with the camera and is gone before her close-up"""
            def f(b):
                lock = E.smooth(E.prog(b, t_cube(i), t_cube(i) + 0.5))
                off = 1 - E.smooth(E.prog(b, t_g(i) + 0.45, t_g(i) + 0.95))     # off her face before the close-up
                flash = E.pulse(b, t_cube(i) + 0.4, 0.1, 1.0) + E.pulse(b, t_g(i) + 0.3, 0.08, 0.8)
                return gain * lock * off * (0.3 + 0.7 * min(flash, 1.0))
            return f
        return focus, sight

    def power(b, i):
        a = math.atan2(spots[i][0].y - C17.y, spots[i][0].x - C17.x)
        da = abs(math.atan2(math.sin(a - door), math.cos(a - door)))
        return E.smooth(E.prog(b, 137.1 + 0.25 * da, 137.4 + 0.25 * da))
    # v10 (G19): a light of their own draws the cameras (and the rails they sit on) out of the dark - white bodies on a
    # black wall read as cameras, where lenses alone read as stars
    recv = bpy.data.collections.new('g19_recv')
    for r in rails:
        recv.objects.link(r)
    focus, sight = make(spots, 0.0)
    beam = {i: sight(i, 1.0) for i in range(len(spots)) if spots[i][0].z < zs[2] - 0.1 and i % 3 == 0}
    P.security_cameras('g17cam', spots, focus, 136.9, 153.5, power=power, beam=beam, recv=recv)
    rim = P.camera_rim('g19_rim', recv, (C17.x, C17.y, FLOOR + 9.0), 9000)
    A.set_seg(rim.data, 'energy', 136.9, 139.5, lambda b: 9000 * E.smooth(E.prog(b, 137.2, 139.2)), init=0.0)
    # the watchers we watch with: three cameras on rods between us and the cube - we glide past their backs as they
    # stare at it - and two beside GLaDOS's head that turn to us when she does
    def toward(p, q):
        d = Vector(q) - Vector(p)
        return Vector((d.x, d.y, 0)).normalized()
    hp = [Vector((-1.15, 9.3, 0.55)), Vector((1.7, 11.2, -0.05)), Vector((-2.6, 11.6, 1.35)),
          Vector((EYE2.x - 1.4, EYE2.y - 1.0, EYE2.z + 0.5)), Vector((EYE2.x - 1.4, EYE2.y + 1.0, EYE2.z + 0.55))]
    hero = [(p, toward(p, CUBE_P)) for p in hp[:3]] + [(p, Vector((1, 0, 0))) for p in hp[3:]]
    recv_h = bpy.data.collections.new('g19_recv_hero')
    hfocus, hsight = make(hero, 2.3)
    P.security_cameras('g19hero', hero, hfocus, 136.9, 153.5, beam={i: hsight(i, 0.55) for i in range(3)}, hang=FLOOR + 10.9,
                       recv=recv_h, lens=4.0)
    key = P.camera_rim('g19_hero_key', recv_h, (0.6, 1.5, 4.5), 1400, color=(0.8, 0.88, 1.0), radius=2.0)
    A.set_seg(key.data, 'energy', 136.9, 139.5, lambda b: 1400 * E.smooth(E.prog(b, 137.3, 139.0)), init=0.0)
