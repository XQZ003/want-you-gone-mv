"""s24 moon."""
from wyg_paths import ASSETS












import math
import os
import bpy
import random
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage
from . import common as CM
from .. import fx as FX, doodle as DD

GROUND = 0.0                 # v5: the portal is in the ground at the origin
EARTH = Vector((-500, 2600, 650))
EARTH_R = 460.0
PORTAL = Vector((0, 0, 0.0))
SUN = Vector((0.93, 0.05, 0.32)).normalized()      # v6: toward the sun - low and square to our right: the cores and the Earth are
#     split by a hard terminator, every stone drags a long shadow across the plain


def build(origin):
    S = stage.Set('S24_moon', 193.0, 202.2, origin, margin=0.1)
    with S:
        _ground(S)
        _earth(S)
        _stars(S)
        _cores(S)
        pr = P.portal('moon_portal', 'blue', 3.4, 3.4, loc=(0, 0, 0.06), rot=(0, 0, 0))
        P.animate_portal_open(pr, None, 192.6)
        # Restore the rim light's normal shadow detail as the funnel falls out of view.
        lamp = pr['light'].data
        A.tween(lamp, 'shadow_maximum_resolution', 193.50, 193.82, 0.005, lamp.shadow_maximum_resolution)
        _cam(S)
        if M.ART:
            _beam_wake(S)
        _drift(S)
        _constellations(S)
        # down through the ground portal = forward out of a wall portal in the ascent shaft:
        # next set +Y = our -Z, next set +Z = our +Y (the camera's up when it looks straight down after facing +Y);
        # the ascent shaft therefore runs under the regolith toward +Y, where the ground only rises
        S.set_exit((0, 0, 0), geo.axes_rot((1, 0, 0), (0, 0, -1)))
    return S


_CRATERS = []


def ground_z(x, y):
    """height of the regolith (the same field the ground mesh is built from)"""
    if not _CRATERS:
        rnd = random.Random(9)
        _CRATERS.extend((Vector((rnd.uniform(-300, 300), rnd.uniform(-60, 600))), rnd.uniform(3, 40)) for _ in range(160))
        _CRATERS.extend((Vector((rnd.uniform(-40, 40), rnd.uniform(-10, 120))), rnd.uniform(1, 6)) for _ in range(120))
    z = 0.0
    p = Vector((x, y))
    for c, r in _CRATERS:
        d = (p - c).length / r
        if d < 1.6:
            if d < 1.0:
                z += -0.28 * r * (1 - d * d) + 0.1 * r
            else:
                z += 0.1 * r * (1 - (d - 1) / 0.6) ** 2
    z += 0.6 * math.sin(x * 0.02) * math.cos(y * 0.017)
    flat = E.smooth(E.prog(math.hypot(x, y), 12.0, 26.0))                    # level ground round the portal
    # A broad ejecta rim crosses the view beneath Earth as the sightline
    # descends. Its metre-scale slopes survive shutter blur; the same
    # height field grounds every stone. Keep the portal apron level.
    dx, dy = (x - 4.0) / 20.0, (y - 49.0) / 16.0
    radius = math.hypot(dx, dy)
    if radius < 1.9:
        rim = 2.3 * math.exp(-((radius - 1.0) / 0.24) ** 2)
        bowl = -1.6 * max(0.0, 1.0 - radius ** 2)
        z += 4.0 * (rim + bowl)
    return GROUND + z * 0.25 * flat - (x * x + y * y - 500.0 * y) * 2.2e-5


def _moon_mat():
    """v13 (P4, the user: "the lunar surface is almost plain grey"): regolith with craters at three sizes (a bowl, a raised
    rim, only in some cells), darker mare patches, a fine grain and a little colour drift; all as bump and albedo"""
    if 'regolith_art' in M._CACHE:
        return M._CACHE['regolith_art']
    m, nt, out = M._new('regolith_art')
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')

    def mth(op, a_, b_=None, clamp=False):
        nd = N.new('ShaderNodeMath'); nd.operation = op; nd.use_clamp = clamp
        for i_, v_ in enumerate((a_, b_)):
            if v_ is None:
                continue
            if isinstance(v_, (int, float)):
                nd.inputs[i_].default_value = float(v_)
            else:
                Lk(v_, nd.inputs[i_])
        return nd.outputs[0]
    height = None
    for scale, w in ((0.035, 1.0), (0.16, 0.55), (0.9, 0.3), (4.5, 0.14)):          # craters ~30 m, 6 m, 1 m, 0.2 m
        vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = scale
        Lk(tc.outputs['Object'], vo.inputs['Vector'])
        prof = N.new('ShaderNodeValToRGB')                    # distance from the cell's centre -> height: bowl, rim, plain
        el = prof.color_ramp.elements
        el[0].position, el[0].color = 0.0, (0.0, 0.0, 0.0, 1)
        el[1].position, el[1].color = 0.26, (0.45, 0.45, 0.45, 1)
        for pos_, v_ in ((0.33, 0.78), (0.42, 0.56), (1.0, 0.56)):
            e_ = el.new(pos_); e_.color = (v_, v_, v_, 1)
        Lk(vo.outputs['Distance'], prof.inputs[0])
        sep = N.new('ShaderNodeSeparateColor')
        Lk(vo.outputs['Color'], sep.inputs[0])
        has = mth('GREATER_THAN', sep.outputs[0], 0.45)        # not every cell holds a crater
        hh = mth('MULTIPLY', mth('ADD', mth('MULTIPLY', mth('SUBTRACT', prof.outputs['Color'], 0.56), has), 0.56), w)
        height = hh if height is None else mth('ADD', height, hh)
    grain = N.new('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 9.0; grain.inputs['Detail'].default_value = 8.0
    Lk(tc.outputs['Object'], grain.inputs['Vector'])
    height = mth('ADD', height, mth('MULTIPLY', grain.outputs['Fac'], 0.12))
    mare = N.new('ShaderNodeTexNoise'); mare.inputs['Scale'].default_value = 0.012; mare.inputs['Detail'].default_value = 5.0
    Lk(tc.outputs['Object'], mare.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    r_ = ramp.color_ramp.elements
    r_[0].position, r_[0].color = 0.38, (0.07, 0.07, 0.075, 1)
    r_[1].position, r_[1].color = 0.62, (0.24, 0.235, 0.225, 1)
    Lk(mare.outputs['Fac'], ramp.inputs[0])
    tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    Lk(ramp.outputs['Color'], tint.inputs[6])
    var = N.new('ShaderNodeMapRange'); var.inputs['To Min'].default_value = 0.55; var.inputs['To Max'].default_value = 1.35
    Lk(mth('MULTIPLY', height, 0.6), var.inputs['Value'])                       # bowls darker, rims lighter (fresh ejecta)
    Lk(var.outputs['Result'], tint.inputs[7])
    pr = N.new('ShaderNodeBsdfPrincipled'); pr.inputs['Roughness'].default_value = 0.96
    pr.inputs['Specular IOR Level'].default_value = 0.1
    Lk(tint.outputs[2], pr.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 1.6
    Lk(height, bp.inputs['Height']); Lk(bp.outputs['Normal'], pr.inputs['Normal'])
    Lk(pr.outputs[0], out.inputs['Surface'])
    M._CACHE['regolith_art'] = m
    return m


def _ground(S):
    import bmesh, bpy
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=420 if M.ART else 220, y_segments=420 if M.ART else 220, size=0.5)
    for v in bm.verts:
        x, y = v.co.x * 900, v.co.y * 900 + 250
        v.co = Vector((x, y, ground_z(x, y)))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if math.hypot(v.co.x, v.co.y) < 5.0], context='VERTS')
    me = bpy.data.meshes.new('regolith')
    bm.to_mesh(me)
    bm.free()
    for pl in me.polygons:
        pl.use_smooth = True
    reg = _moon_mat() if M.ART else M.pbr('regolith', base=(0.2, 0.195, 0.19), rough=0.95, noise_color=0.6, noise_scale=0.8, bump=1.0, bump_scale=14)
    geo.obj('moon_ground', me, mat=reg)
    # the patch of ground the portal sits in (the coarse grid is cut away under it)
    col = P.wall_with_hole('moon_collar', 22, 22, 3.42, 3.42, 0.0, 0.0, depth=0.3, mat=reg, loc=(0, 0, GROUND - 0.11), rot=(0.011, 0, 0))
    col.data.shape_keys.key_blocks['open'].value = 1.0
    # v6 (the user: too bright, space has lost its hard contrast; closer to the game): ONE hard, low sun from the right
    # front - long black shadows behind every stone, half of every core in shadow - and a trace of blue earthshine.
    # The v5 bounce and soft fills are gone.
    geo.light('moon_sun', 'SUN', (0, 0, 50), geo.look_rot(-SUN), energy=7.5, color=(1, 0.98, 0.95), size=0.25)
    # v15 (V11): the earthshine goes from 0.12 to 1.0. The large craters' rims (2-3 m high) shade the crater floors in this
    # 19-degree sun; in v14 those shadows were flat, textureless black and read as holes in the ground (199). The sun and
    # its long shadows stay; the floors now keep a dim blue relief. (Probed: the casters are the terrain itself.)
    geo.light('earthshine', 'SUN', (0, 0, 50), geo.look_rot(Vector((0.3, -1, -0.3))), energy=1.0 if M.ART else 0.12, color=(0.5, 0.7, 1.0), size=5,
              shadow=False)
    _stones(S)


def _stones(S):
    """the regolith close to us is strewn with stones and pebbles; in the low sun each drags a long hard shadow"""
    import bmesh, bpy
    rnd = random.Random(31)
    bm = bmesh.new()
    for i in range(3200):
        big = i < 40                                      # a few boulders: the long shadows that give the plain its scale
        r = (7.0 + 24.0 * rnd.random()) if big else (3.0 + 27.0 * rnd.random() ** 0.7)
        a = rnd.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a) + 4.0
        sz = rnd.uniform(0.5, 1.3) if big else 0.03 + 0.45 * rnd.random() ** 3.2
        if math.hypot(x, y) < 4.2:                         # keep the portal's rim clear
            continue
        m4 = (Matrix.Translation(Vector((x, y, ground_z(x, y) - 0.25 * sz))) @ Matrix.Rotation(rnd.uniform(0, 6.3), 4, 'Z')
              @ Matrix.Diagonal((sz * rnd.uniform(0.8, 1.4), sz * rnd.uniform(0.7, 1.2), sz * rnd.uniform(0.45, 0.8), 1.0)))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m4)
    for v in bm.verts:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.012
    me = bpy.data.meshes.new('moon_stones')
    bm.to_mesh(me)
    bm.free()
    geo.obj('moon_stones', me, mat=M.pbr('moon_stone', base=(0.2, 0.195, 0.19), rough=0.9, noise_color=0.5, noise_scale=3, bump=0.5, bump_scale=20))


def _earth_mat(sun_world):
    name = 'earth'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nv = N.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'
    Lk(tc.outputs['Object'], nv.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 8
    nz.inputs['Roughness'].default_value = 0.6
    Lk(nv.outputs['Vector'], nz.inputs['Vector'])
    land = N.new('ShaderNodeValToRGB')
    el = land.color_ramp.elements
    el[0].position = 0.5; el[0].color = (0.02, 0.09, 0.35, 1)
    el[1].position = 0.53; el[1].color = (0.12, 0.2, 0.06, 1)
    e2 = el.new(0.62); e2.color = (0.35, 0.28, 0.14, 1)
    Lk(nz.outputs[0], land.inputs[0])
    cl = N.new('ShaderNodeTexNoise'); cl.inputs['Scale'].default_value = 7.5 if M.ART else 4.0; cl.inputs['Detail'].default_value = 15 if M.ART else 10      # v13 (P4): finer cloud, the map under it stays readable
    cl.inputs['Distortion'].default_value = 1.5
    Lk(nv.outputs['Vector'], cl.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.56 if M.ART else 0.52; cr.inputs['From Max'].default_value = 0.72
    Lk(cl.outputs[0], cr.inputs['Value'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    Lk(cr.outputs['Result'], mix.inputs['Factor'])
    # v9 (G15, free assets): NASA's Blue Marble (public domain, credit NASA Earth Observatory) instead of the noise
    # continents; the noise clouds stay on top. Fallback: the old ramp when the file is missing.
    bm_path = os.path.join(ASSETS,
                           'cc0', 'nasa_bluemarble', 'world.topo.bathy.200412.3x5400x2700.jpg')
    if os.path.isfile(bm_path):
        et = N.new('ShaderNodeTexEnvironment')
        et.image = bpy.data.images.load(bm_path, check_existing=True)
        et.interpolation = 'Cubic'
        Lk(nv.outputs['Vector'], et.inputs['Vector'])
        Lk(et.outputs['Color'], mix.inputs[6])
    else:
        Lk(land.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (0.95, 0.95, 0.97, 1)
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(mix.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.6
    # atmosphere rim
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.25, 0.5, 1.0, 1)
    ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = 2.5
    Lk(lw.outputs['Facing'], ms.inputs[0])
    # v6: the air glows only where the sun reaches it - the night side is black, not a ring of light round a dark disc
    gm = N.new('ShaderNodeNewGeometry')
    dn = N.new('ShaderNodeVectorMath'); dn.operation = 'DOT_PRODUCT'; dn.inputs[1].default_value = tuple(sun_world)      # world space: the set itself is rotated in the film
    Lk(gm.outputs['Normal'], dn.inputs[0])
    lit = N.new('ShaderNodeMapRange'); lit.interpolation_type = 'SMOOTHSTEP'
    lit.inputs['From Min'].default_value = -0.25; lit.inputs['From Max'].default_value = 0.45
    Lk(dn.outputs['Value'], lit.inputs['Value'])
    ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'
    Lk(ms.outputs[0], ml.inputs[0]); Lk(lit.outputs['Result'], ml.inputs[1])
    Lk(ml.outputs[0], em.inputs['Strength'])
    add = N.new('ShaderNodeAddShader')
    Lk(p.outputs[0], add.inputs[0]); Lk(em.outputs[0], add.inputs[1])
    Lk(add.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _earth(S):
    e = geo.sphere('earth', EARTH_R, tuple(EARTH), _earth_mat(S.D(SUN)), 256 if M.ART else 96, 128 if M.ART else 48)
    e.visible_shadow = False
    e.data.materials.append(_earth_mat(S.D(SUN)))
    A.set_seg(e, 'rotation_euler', 193, 201.6, lambda b: (0.4, 0.2, 0.02 * (b - 193)))


def _stars(S):
    rnd = random.Random(99)
    sm = M.emit('moon_star', (1, 1, 1), 6.0)
    for i in range(760):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.02, 1))).normalized()
        geo.sphere(f'mstar{i}', rnd.uniform(0.8, 2.5), tuple(d * 3800), sm, 6, 4).visible_shadow = False


def _cores(S):
    """v6: as in the game's ending, Wheatley is big in the foreground, tumbling slowly away from us toward the Earth, and
    the space core circles him"""
    w = P.core('wheatley', eye=(0.25, 0.6, 1.0), loc=(0, 0, 0))
    sp = P.core('spacecore', eye=(1.0, 0.75, 0.2), loc=(0, 0, 0))
    # their shells take the sun: painted plates with a metal sheen (a mirror shell would only reflect the black sky)
    paint = M.pbr('core_shell_moon', base=(0.72, 0.73, 0.74), rough=0.32, metal=0.3, coat=0.5, noise_rough=0.1, noise_scale=10)
    for root in (w, sp):
        for ob in [root] + list(root.children_recursive):
            if ob.type == 'MESH':
                for i, m in enumerate(ob.data.materials):
                    if m is not None and m.name == 'core_shell':
                        ob.data.materials[i] = paint
    # The portal reveals these actors two frames before the throw starts.
    A.set_seg(w, 'location', 193, 201.6, _wheatley, init=_wheatley(193))
    A.set_seg(w, 'rotation_euler', 193, 201.6, lambda b: tuple(Vector((0.25, 0.55, 0.85)) * (b - 193) * 0.42))
    A.set_seg(sp, 'location', 193, 201.6, _spacecore, init=_spacecore(193))
    A.set_seg(sp, 'rotation_euler', 193, 201.6, lambda b: tuple(Vector((-0.8, 0.3, 1.4)) * (b - 193) * 0.5))
    # speech bubble for the space core
    bub = geo.empty('bubble', (0, 0, 0))
    A.set_seg(bub, 'location', 193, 201.6, lambda b: tuple(_spacecore(b) + Vector((0.7, -0.2, 0.75))))
    bub.rotation_euler = (math.radians(90), 0, 0)
    geo.poly_extrude('bubble_bg', P._rrect(-0.75, -0.22, 0.75, 0.22, 0.2) + [(-0.3, -0.22), (-0.45, -0.45), (-0.1, -0.22)][:0],
                     0.02, (0, 0, 0), (0, 0, 0), M.emit('bubble_bg', (1, 1, 1), 1.2), bub)
    st = T.Style('InterDisplay-Black.ttf', 0.26, mat=T.text_emit_mat('bubble_t', (0.05, 0.05, 0.06), 0.0))
    ln = T.make_line('spaaace', ['SPAAACE.'], st, loc=(0, -0.09, 0.02), parent=bub)
    for g in T.glyphs_of(ln):
        g['alpha'] = 1.0
    A.set_seg(bub, 'scale', 195.5, 201.6, lambda b: (max(0.001, E.antic_spring(b - 195.8, 0.4, 0.45, 0, 0.01)) if b > 195.8 else 0.001,) * 3,
              init=(0.001,) * 3)


# v9 (the user: "in space I can hardly see the robots and the debris that fly out with us any more"): v9's float looks
# up at the Earth and the chalk drawings, and everything that came out of the portal stayed low, under the frame. Now it
# all flies up with us and spreads out IN the float's frame: thrown out of the portal at 193, braking like the camera
# (ease-out) into its place by ~196.5, then drifting slowly. Places are given relative to the float view (camera at
# 197.2): D metres ahead, h to the right, v up.
F_CAM = Vector((0.8, -5.75, 14.15))
F_DIR = Vector((0.02, 0.98, 0.2)).normalized()
F_RGT = F_DIR.cross(Vector((0, 0, 1))).normalized()
F_UP = F_RGT.cross(F_DIR).normalized()


def in_view(D, h, v):
    return F_CAM + F_DIR * D + F_RGT * h + F_UP * v


def thrown(p0, p1, b0, b1, drift):
    """out of the portal at b0, braking into p1 by b1, then drifting"""
    p0, p1, drift = Vector(p0), Vector(p1), Vector(drift)

    def f(b):
        if b <= b1:
            return p0.lerp(p1, E.out_cubic(E.prog(b, b0, b1)))
        return p1 + drift * (b - b1)
    return f


_WH = thrown((1.2, -0.4, 1.0), in_view(7.0, -1.5, -1.3), 193.0, 196.6, (-0.05, 0.12, 0.05))


def _wheatley(b):
    return _WH(b)


def _spacecore(b):
    a = 2 * math.pi * (b - 193.0) / 3.0          # v8: faster and wider - it whips past the lens on the climb
    return _wheatley(b) + Vector((1.6 * math.cos(a), 1.1 * math.sin(a), 1.1 * math.sin(a) + 0.3))


def _cam(S):
    k = S.key
    e = EARTH * 0.02
    # one continuous lowering of the gaze, no turn at all: up out of the ground looking at the stars (up hint -Y: that
    # is where a pull-up from a +Y heading leaves the camera), down to the Earth, a weightless drift, on down to the
    # portal under us, and back in. We arc slightly backward so the portal is always ahead of us, never behind.
    # v8 (G8, the user: "the moon has no speed, it feels very flat"): a ballistic arc. The funnel throws us out of the
    # portal at speed; we keep climbing (past Wheatley, through the debris that came out with us), slow to a weightless
    # float 13 m up with the Earth in the frame, then fall back faster and faster and dive through the portal. Still
    # only pitch - the portal stays ahead and below, we never turn round.
    # v9 (G11, the user: "we look at the Earth too briefly to see the drawings in the stars; flying out and falling back
    # have no springy acceleration and deceleration"): thrown out fast and braking hard into the top (ease-out), a long
    # float (196.3-199.0, v8 had one beat) with a slow bob, the gaze drifting from the Earth and the chalk cube-heart
    # (drawn 195-197, right of the Earth) over to the chalk cake (drawn 197-199, left of it); then a fall that starts
    # slow and keeps accelerating into the portal (ease-in).
    k(194.0, (0.0, -0.6, 5.5), (0, 14.0, 22), up=(0, -0.8, 0.6), lens=21, fstop=8)
    k(194.7, (0.3, -2.4, 10.6), tuple(e + Vector((4, 0, 6))), lens=22, fstop=8, roll=4)
    k(195.5, (0.6, -4.2, 13.5), (16, 60, 33), lens=24, fstop=8, roll=7)
    k(196.3, (0.75, -5.2, 14.5), (14, 60, 30), lens=24, fstop=8, roll=6)                    # the top: Earth + cube-heart
    k(197.3, (0.8, -5.8, 14.1), (2, 60, 27), lens=24.5, fstop=8, roll=3)
    k(198.2, (0.7, -6.0, 14.35), (-14, 58, 25), lens=25, fstop=8, roll=0)                    # a slow bob; the cake drawn
    k(199.0, (0.55, -5.8, 13.6), (-12, 50, 14), lens=25, fstop=8, roll=-1)
    k(199.8, (0.35, -4.6, 11.5), (-4.0, 22.0, -2.0), lens=24, fstop=8)                       # falling: slow ...
    k(200.5, (0.15, -2.6, 7.6), (-0.5, 8.0, -4.0), lens=23, fstop=8)
    k(201.0, (0.05, -1.0, 3.6), (0.0, 1.5, -3.0), lens=22.5, fstop=8)                        # ... faster ...
    k(201.25, (0.0, -0.3, 1.2), (0.0, 0.2, -6.0), up=(0, 1, -0.2), lens=22, fstop=8)
    k(201.5, (0.0, 0.0, -1.4), (0.0, 0.05, -12.0), up=(0, 1, 0), lens=22, fstop=8)           # ... through the portal
    C.accent(201.5, 1.6)        # punch through the portal
    C.shake(193.5, 199.8, amp_pos=0.03, amp_rot=0.003, freq=0.3, seed=240)


def _drift(S):
    """the vacuum pulled things out with us: cubes, a turret, a chair and a swarm of small debris drift past in silence;
    dust hangs over the regolith where the portal opened; a hard little sun."""
    rnd = random.Random(61)
    # small debris: one field of slowly tumbling shards and cubes, no gravity
    # v9: aimed at the float view (it used to rise straight up, above the frame), more of it, shinier so it catches the sun
    aim = (in_view(10.0, 0.0, -0.3) - (PORTAL + Vector((0, 0, 0.6)))).normalized()
    for i, (kind, n, size, mat) in enumerate((('shard', 360, 0.09, M.pbr('moon_shard', (0.8, 0.8, 0.78), rough=0.25, metal=0.4)),
                                              ('cube', 170, 0.075, M.pbr('moon_bits', (0.3, 0.31, 0.33), rough=0.35, metal=0.6)))):
        FX.burst(f'moon_debris{i}', n, tuple(PORTAL + Vector((0, 0, 0.6))), b=192.9, life=9.5, speed=6.0, spread=0.42, direction=tuple(aim),
                 gravity=0.0, drag=0.35, size=size, kind=kind, mat=mat, seed=5 + i, spin=0.7, box=(4.0, 4.0, 0.5))
    # a few recognisable things
    def chair(name):
        root = geo.empty(name)
        m = M.pbr('chair_m', (0.5, 0.33, 0.12), rough=0.5)
        geo.box(name + '_s', (0.45, 0.45, 0.05), (0, 0, 0.45), mat=m, parent=root, bev=0.01)
        geo.box(name + '_b', (0.45, 0.05, 0.5), (0, 0.2, 0.72), mat=m, parent=root, bev=0.01)
        for sx in (-1, 1):
            for sy in (-1, 1):
                geo.cyl(f'{name}_l{sx}{sy}', 0.02, 0.45, 8, (sx * 0.19, sy * 0.19, 0.225), mat=M.black_metal(), parent=root)
        return root
    things = [(P.storage_cube('moon_cube0', 0.7, loc=(0, 0, 0)), (-2.8, 6.0, 4.4), (0.2, 0.3, 0.3)),
              (P.storage_cube('moon_cube1', 0.7, companion=True, loc=(0, 0, 0)), (2.6, 9.5, 7.4), (-0.15, 0.3, 0.22)),
              (P.turret('moon_turret', (0, 0, 0), (0, 0, 0), laser_len=0.01)['root'], (4.4, 7.0, 3.6), (-0.1, 0.4, 0.3)),
              (chair('moon_chair'), (-4.6, 11.0, 8.2), (0.25, 0.25, 0.15))]
    # v9: two more robots came out with us - a second turret and a third core
    tu2 = P.turret('moon_turret2', (0, 0, 0), (0, 0, 0), laser_len=0.01)['root']
    fc = P.core('moon_factcore', eye=(0.75, 0.3, 1.0), loc=(0, 0, 0))
    for ob in [fc] + list(fc.children_recursive):
        if ob.type == 'MESH':
            for i, m in enumerate(ob.data.materials):
                if m is not None and m.name == 'core_shell':
                    ob.data.materials[i] = M._CACHE['core_shell_moon']
    places = [(5.5, 2.2, -0.7), (9.0, -3.4, 0.9), (6.5, 3.3, 1.3), (12.0, -4.6, 2.1), (11.0, 0.9, -1.9), (8.5, 4.7, -1.7)]
    roots = [t[0] for t in things] + [tu2, fc]
    for i, (root, pl) in enumerate(zip(roots, places)):
        p0 = Vector((rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4), 0.8))
        f = thrown(p0, in_view(*pl), 193.0 + 0.08 * i, 196.3 + 0.12 * i,
                   (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.15), rnd.uniform(-0.06, 0.1)))
        spin = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)))
        A.set_seg(root, 'location', 193.0, 201.6, f, init=p0)
        A.set_seg(root, 'rotation_euler', 193.0, 201.6, lambda b, spin=spin: tuple(spin * (b - 193) * 1.6))
    # dust kicked up by the decompression, settling very slowly (one sixth g)
    FX.burst('moon_dust', 420, (0, 0, GROUND + 0.2), b=192.8, life=9.0, speed=2.2, spread=1.0, direction=(0, 0.2, 0.9),
             gravity=0.5, drag=0.8, size=0.03, mat=M.pbr('moon_dustm', (0.5, 0.49, 0.47), rough=1.0), seed=9, box=(9, 9, 0.2))
    # the sun: small, hard, with a ring of spikes
    sd = SUN * 3600
    disc = geo.sphere('moon_sun_disc', 26.0, tuple(sd), M.emit('moon_sun_m', (1.0, 0.97, 0.9), 400.0), 24, 12)
    disc.visible_shadow = False        # v6: it sits right in the sun's direction - it must not eclipse its own light


def _constellations(S):
    """somebody has joined the stars up with chalk: a cube with a heart, a slice of cake. Drawn between beats 195 and 199."""
    def sky(motif, d, size, b, dur, col):
        d = Vector(d).normalized()
        right = d.cross(Vector((0, 0, 1))).normalized()
        upv = right.cross(d).normalized()
        return DD.place(motif, tuple(d * 3000), geo.axes_rot(right, upv), size, b=b, dur=dur, color=col, glow=0.9, density=1.6, lift=0.0)
    sky('cube_heart', (0.3, 0.9, 0.33), 620, 195.0, 2.0, (0.75, 0.85, 1.0))
    sky('cake', (-0.62, 0.74, 0.24), 560, 197.0, 2.0, (1.0, 0.9, 0.75))
    sky('star', (0.02, 0.9, 0.52), 120, 196.5, 0.4, (1.0, 1.0, 1.0))


def _beam_wake(S):
    """v16 r6: what the excursion funnel was doing comes out of the portal with us and dissipates (193.0-195.6). The
    same materials as kit_funnel_claude; object alpha (Object Info) carries the fade."""
    from .kit_funnel_claude import _flow_material
    from .kit_funnel import RADIUS
    b0, b_out, b_gone = 193.0, 193.35, 195.3
    for name, r, col, base_a, edge_a, strength, stretch, rate, fade, widen in (
            ('wake_shell', RADIUS, (0.10, 0.46, 1.0), 0.012, 0.42, 3.4, 16.0, 34.0, (193.5, b_gone), 1.9),
            ('wake_inner', 1.15, (0.16, 0.6, 1.0), 0.0, 0.26, 2.4, 10.0, 52.0, (193.4, 194.6), 2.6)):
        m = _flow_material(name, col, base_a, edge_a, strength, stretch, rate, b0, b_gone + 0.3)
        ob = geo.cyl(name, r, 26.0, 96, (0, 0, 0.05), mat=m, cap=False, z0=0.0)
        ob.visible_shadow = False
        ob.color = (1, 1, 1, 1)

        def scl(b, widen=widen):
            up = 0.15 + 0.85 * E.out_cubic(E.prog(b, b0, b_out + 0.25))          # the column comes up out of the portal
            w = 1.0 + (widen - 1.0) * E.smooth(E.prog(b, b_out, b_gone))          # and spreads as it goes
            return (w, w, up)
        A.set_seg(ob, 'scale', b0, b_gone + 0.1, scl, init=(1, 1, 0.15))
        A.set_seg(ob, 'color', b0, b_gone + 0.1, lambda b, f=fade: (1, 1, 1, 1 - E.smooth(E.prog(b, f[0], f[1]))), init=(1, 1, 1, 1))
        ob['_vis_range'] = (b0, b_gone + 0.05)
    # a ring of the beam peels off the portal's rim and spreads out over the plain, thinning
    ring_m = _flow_material('wake_ring', (0.55, 0.85, 1.0), 0.6, 0.4, 4.0, 4.0, 10.0, b0, b_gone)
    for i, (bt, z) in enumerate(((193.3, 0.6), (193.65, 1.4))):
        ring = geo.torus(f'wake_ring{i}', RADIUS + 0.2, 0.07, (0, 0, z), mat=ring_m, seg=96, rseg=8)
        ring.visible_shadow = False
        ring.color = (1, 1, 1, 1)
        A.set_seg(ring, 'scale', bt, bt + 1.6, lambda b, bt=bt: (1 + 3.2 * E.out_cubic(E.prog(b, bt, bt + 1.5)),) * 2 + (1,), init=(1, 1, 1))
        A.set_seg(ring, 'location', bt, bt + 1.6, lambda b, bt=bt, z=z: (0, 0, z + 2.5 * E.out_cubic(E.prog(b, bt, bt + 1.5))), init=(0, 0, z))
        A.set_seg(ring, 'color', bt, bt + 1.6, lambda b, bt=bt: (1, 1, 1, 1 - E.smooth(E.prog(b, bt + 0.2, bt + 1.5))), init=(1, 1, 1, 1))
        ring['_vis_range'] = (bt, bt + 1.6)
    # the motes and shards that were streaming up the funnel fly on up round us, slow, scatter and shrink away
    FX.burst('wake_motes', 420, (0, 0, 0.6), b=193.1, life=2.6, speed=24.0, spread=0.55, direction=(0, 0, 1), gravity=0.0,
             drag=0.9, size=0.07, kind='ico', mat=M.emit('cl_funnel_mote', (0.35, 0.78, 1.0), 7.0), seed=2410, box=(5.5, 5.5, 0.6),
             spin=2.0)
    FX.burst('wake_shards', 110, (0, 0, 0.6), b=193.15, life=2.3, speed=19.0, spread=0.7, direction=(0, 0, 1), gravity=0.0,
             drag=1.2, size=0.15, kind='shard', mat=M.emit('wake_shard', (0.75, 0.9, 1.0), 3.0), seed=2411, box=(5.0, 5.0, 0.6),
             spin=3.0)
