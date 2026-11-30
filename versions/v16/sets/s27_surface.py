"""S27-S28 (beats 214.8 .. 238.4): the surface.

S27 (L34): the car stops in a dark wooden shed; light knifes through the door cracks; on 216.25
the door swings open onto a golden-hour wheat field under an open sky. The camera glides out low over
the wheat; the words hang in the sunlit air; GONE is spelled in wheat grains that the wind takes
away, letter by letter (219.5-223).
S28: the camera turns back to the shed. The door bangs open, the burnt Companion Cube is tossed out,
tumbles into the wheat, settles; the door slams. Crane up into the sky: the daytime moon, the title,
and an Aperture iris that closes to black - the bookend of the eye that opened at the start.
Local: origin = camera eye at the elevator top (the shed), floor z=-1.6, +Y through the door.
"""
from wyg_paths import ASSETS
import json
import math
import colorsys
import os
import random
import bmesh
import bpy
from mathutils import Vector, Matrix
from .. import geo, mat as M, anim as A, ease as E, text as T, props as P, cam as C, data as D, stage, p2, tb
from . import common as CM
from .. import fx as FX, doodle as DD

FLOOR = -1.6
DOOR_Y = 1.7
B_OPEN = 216.25
B_SHUT1 = 220.0           # the door shuts behind us (v5)
B_OPEN2 = 223.0           # ... opens once more
B_SHUT2 = 225.0           # ... and shuts for good
WIND = Vector((0.83, 0.55, 0.0))
STAND = Vector((0.42, 6.5, 0.0))      # where we stop and turn round
# v10 (G9): the sun of the photographed sky (47.9 degrees up, as in the game's ending - a high summer sun over the wheat)
# on the v5 azimuth (69.4 degrees: we walk out toward it; when we turn back it lights the shed and the cube). v5-v9: 21 degrees up
# v10 (G21/D3): the sky is chosen by WYG_SKY (the user picks the sun's height from stills) - name: (folder, file suffix,
# the sun's azimuth in the image, its height); all Poly Haven CC0 pure skies, measured in records/codex_v10/a9/hdri
SKIES = {'48': ('kloofendal_48d_partly_cloudy_puresky', '_8k.hdr', 145.77, 47.86),
         '38': ('kloofendal_38d_partly_cloudy_puresky', '_8k.exr', 143.96, 37.79),
         '28': ('rustig_koppie_puresky', '_8k.exr', 145.02, 28.30),
         '18': ('syferfontein_18d_clear_puresky', '_8k.exr', 143.96, 18.46)}
SKY = SKIES[os.environ.get('WYG_SKY', '48')]
SUN_EL, SUN_AZ = math.radians(SKY[3]), math.radians(69.4)
# WYG_SUN=<degrees>: keep the sky image for its clouds and its light, clamp its sun out, and light the field with a sun
# lamp at this height instead (no CC0 sky has both a low sun and cumulus)
SUN_LAMP = os.environ.get('WYG_SUN', '30') or None      # the user chose B (D3): the cumulus sky, a sun lamp at 30 degrees; WYG_SUN= (empty) = the image's own sun
if SUN_LAMP:
    SUN_EL = math.radians(float(SUN_LAMP))
SUN_DIR = -Vector((math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL)))
CUBE_LAND = Vector((0.95, 4.3, FLOOR + 0.33))
B_TOSS = 223.3            # first bounce lands on beat 224
B_TITLE = 230.0
_ASSETS = os.path.join(ASSETS)
_WV = os.environ.get('WYG_WIND', 'Bc')    # v7 Bc: field B plus the body and the cube as colliders (sim/wind_v7); C: B, gentler;
WIND_DIR = os.path.join(_ASSETS, 'wind_v7' if os.path.isdir(os.path.join(_ASSETS, 'wind_v7', _WV)) else 'wind_v6', _WV)   # v6 A, B
COLLIDE = os.path.isdir(os.path.join(WIND_DIR, 'fine'))   # with colliders the lane is narrower and we brush its wheat aside
SWAY = float(os.environ.get('WYG_SWAY', '0.0'))        # extra procedural nod (radians); 0 with field B, which has its own
B_IRIS = 235.2


def build(origin):
    # v9 (G13): visible from 213.2 - seen from below, through the open floor, as the lift climbs into it
    S = stage.Set('S27_surface', 214.8, 238.4, origin, margin=0.1, lead=1.6)
    with S:
        _shed(S)
        _field(S)
        _far(S)
        _field_rest(S)
        _sky(S)
        _cam(S)
        _gone(S)
        _cube(S)
        _life(S)
    return S


# ----------------------------------------------------------------------------- shed
# ----------------------------------------------------------------------------- wheat
def _stalk_mesh(name, h, seed):
    """one stalk of bearded wheat. v10 (G9, the user: "far more realistic - too simple now"): v3-v9 had a spiral of 18
    beads and no awns. Now as the plant grows: a 4-sided stem curving a little, two leaves bending away and down, and a
    flattened ear of 15-19 spikelets set alternately in two rows up the rachis, each of two grains (glumes) with a long
    awn rising and splaying outward - the beard that catches the light over a ripe field."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    segs = 8
    lean = Vector((rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), 0))
    pts = [Vector((0, 0, h * i / segs)) + lean * (i / segs) ** 2 for i in range(segs + 1)]
    rings = []
    for i, p in enumerate(pts):
        r = 0.0045 * (1 - 0.35 * i / segs)
        rings.append([bm.verts.new(p + Vector((r * math.cos(a), r * math.sin(a), 0))) for a in (0.4, 2.0, 3.5, 5.1)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    top = pts[-1]
    ear_dir = (pts[-1] - pts[-2]).normalized()
    side = Vector((math.cos(seed * 1.7), math.sin(seed * 1.7), 0))          # the plane of the two rows
    side = (side - ear_dir * side.dot(ear_dir)).normalized()
    front = ear_dir.cross(side)
    n_sp = rnd.randint(15, 19)
    L_ear = 0.085 + rnd.uniform(-0.01, 0.012)

    def grain(c, axis, length, width):
        res = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1.0)
        q = axis.to_track_quat('Z', 'Y')
        for v in res['verts']:
            v.co = c + q @ Vector((v.co.x * width, v.co.y * width * 0.75, v.co.z * length))
    for k in range(n_sp):
        t = (k + 0.5) / n_sp
        z = top + ear_dir * (L_ear * t - 0.006)
        s = 1 if k % 2 else -1
        taper = 1.0 - 0.45 * max(0.0, t - 0.6) / 0.4
        out = (side * s * 0.62 + ear_dir * 0.78).normalized()
        for g in (-1, 1):                                                   # two grains per spikelet, side by side
            c = z + side * s * 0.0055 * taper + front * g * 0.0035 * taper
            grain(c, out, 0.0075 * taper, 0.0034 * taper)
            # the awn: a thin blade from the grain's tip, rising and splaying out
            tip = c + out * 0.0075 * taper
            spread = 0.28 + rnd.uniform(-0.08, 0.1)
            ad = (ear_dir + side * s * spread + front * g * 0.12 + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), 0))).normalized()
            ln = (0.055 + rnd.uniform(-0.012, 0.02)) * (0.8 + 0.2 * taper)
            w0 = front * 0.0007
            a0, a1 = bm.verts.new(tip - w0), bm.verts.new(tip + w0)
            a2 = bm.verts.new(tip + ad * ln + Vector((0, 0, -0.004 * ln / 0.06)))
            bm.faces.new((a0, a1, a2))
    # two leaves, long and narrow, arching out and down from the lower stem
    for li, (zf, az) in enumerate(((0.32, rnd.uniform(0, 6.28)), (0.52, rnd.uniform(0, 6.28)))):
        base = Vector((0, 0, h * zf)) + lean * zf * zf
        d = Vector((math.cos(az), math.sin(az), 0))
        wv = Vector((-d.y, d.x, 0))
        prev = None
        n = 7
        for i in range(n + 1):
            t = i / n
            p = base + d * (0.2 * t) + Vector((0, 0, 0.16 * math.sin(math.pi * 0.8 * t) - 0.05 * t * t))
            w = 0.007 * math.sin(math.pi * min(1.0, t * 1.15 + 0.05)) + 0.0008
            row = (bm.verts.new(p - wv * w), bm.verts.new(p + wv * w))
            if prev:
                bm.faces.new((prev[0], prev[1], row[1], row[0]))
            prev = row
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _wheat_mat():
    """v10 (G9): ripe wheat in daylight - straw gold, a sheen along the stems, and light passing through the thin parts
    (awns, leaves, the edges of the ears glow when backlit). v5-v9 faked that glow with emission, which went chalky
    under the real sky."""
    name = 'wheat_ripe'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    oi = N.new('ShaderNodeObjectInfo')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
    nz.noise_dimensions = '4D'
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    Lk(oi.outputs['Random'], nz.inputs['W'])
    cr = N.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.3, (0.52, 0.33, 0.11, 1)
    el[1].position, el[1].color = 0.75, (0.86, 0.66, 0.33, 1)
    Lk(nz.outputs['Fac'], cr.inputs['Fac'])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(cr.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.52
    p.inputs['Specular IOR Level'].default_value = 0.35
    p.inputs['Sheen Weight'].default_value = 0.35
    p.inputs['Sheen Tint'].default_value = (1.0, 0.86, 0.6, 1)
    tl = N.new('ShaderNodeBsdfTranslucent')
    tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    Lk(cr.outputs['Color'], tint.inputs[6]); tint.inputs[7].default_value = (1.0, 0.82, 0.45, 1)
    Lk(tint.outputs[2], tl.inputs['Color'])
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.45 if SUN_LAMP else 0.32
    Lk(p.outputs[0], mx.inputs[1]); Lk(tl.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    if SUN_LAMP:
        Lk(cr.outputs['Color'], p.inputs['Emission Color'])
        Lk(_toward_sun(nt, 0.3), p.inputs['Emission Strength'])
    m.use_backface_culling = False
    M._CACHE[name] = m
    return m


def _toward_sun(nt, gain):
    """0 .. gain: how much we are looking toward the sun at this point (squared) - with a low sun in front of us the
    ears and awns pass its light on, and the field glows instead of standing in its own shade"""
    N, Lk = nt.nodes, nt.links.new
    gm = N.new('ShaderNodeNewGeometry')
    dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
    Lk(gm.outputs['Incoming'], dp.inputs[0])
    dp.inputs[1].default_value = tuple(SUN_DIR)
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.1, 0.95
    mr.inputs['To Max'].default_value = gain
    Lk(dp.outputs['Value'], mr.inputs['Value'])
    return mr.outputs['Result']


def _sky_mat():
    name = 'sky_dome'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
    Lk(tc.outputs['Object'], nrm.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ')
    Lk(nrm.outputs['Vector'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (1.0, 0.78, 0.5, 1)
    el[1].position = 0.4; el[1].color = (0.1, 0.26, 0.7, 1)
    e2 = el.new(0.1); e2.color = (0.72, 0.74, 0.8, 1)
    hz0 = N.new('ShaderNodeMath'); hz0.operation = 'MAXIMUM'; hz0.inputs[1].default_value = 0.0
    Lk(sep.outputs[2], hz0.inputs[0])
    Lk(hz0.outputs[0], ramp.inputs[0])
    # sun glow
    dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
    dp.inputs[1].default_value = tuple(-SUN_DIR)
    Lk(nrm.outputs['Vector'], dp.inputs[0])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 60.0
    mx0 = N.new('ShaderNodeMath'); mx0.operation = 'MAXIMUM'; mx0.inputs[1].default_value = 0.0
    Lk(dp.outputs['Value'], mx0.inputs[0]); Lk(mx0.outputs[0], pw.inputs[0])
    glow = N.new('ShaderNodeMath'); glow.operation = 'MULTIPLY'; glow.inputs[1].default_value = 6.0
    Lk(pw.outputs[0], glow.inputs[0])
    # clouds - v9 (G14, the user: "more texture in the sky"): v8 had one soft noise layer. Now three: big cumulus with
    # a cooler, greyer core and warm edges, brighter and warmer toward the sun; small puffs; high thin cirrus streaks.
    def noise(scale_xyz, scale, detail, rough, lo, hi, w=0.0):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale_xyz
        mp.inputs['Location'].default_value = (w, 0.37 * w, 0.0)
        Lk(nrm.outputs['Vector'], mp.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = rough
        Lk(mp.outputs['Vector'], nz.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
        Lk(nz.outputs[0], mr.inputs['Value'])
        return mr.outputs['Result']

    def op(o, a_, b_):
        n_ = N.new('ShaderNodeMath'); n_.operation = o
        for i_, v_ in enumerate((a_, b_)):
            if isinstance(v_, float):
                n_.inputs[i_].default_value = v_
            else:
                Lk(v_, n_.inputs[i_])
        return n_.outputs[0]
    big = noise((1.7, 1.7, 6.5), 2.3, 12, 0.64, 0.5, 0.74)
    core = noise((1.7, 1.7, 6.5), 2.3, 12, 0.64, 0.62, 0.86)        # the dense middle of the same clouds (their shade)
    puff = noise((2.4, 2.4, 9.0), 6.5, 8, 0.6, 0.6, 0.8)
    cir = noise((0.5, 3.2, 14.0), 1.6, 6, 0.55, 0.56, 0.7, w=3.0)
    hz = N.new('ShaderNodeMapRange'); hz.inputs['From Min'].default_value = 0.015; hz.inputs['From Max'].default_value = 0.16
    Lk(sep.outputs[2], hz.inputs['Value'])
    hi_ = N.new('ShaderNodeMapRange'); hi_.inputs['From Min'].default_value = 0.18; hi_.inputs['From Max'].default_value = 0.45
    Lk(sep.outputs[2], hi_.inputs['Value'])
    dens = op('MULTIPLY', op('MAXIMUM', big, op('MULTIPLY', puff, 0.7)), hz.outputs['Result'])
    dens = op('MINIMUM', op('ADD', dens, op('MULTIPLY', op('MULTIPLY', cir, hi_.outputs['Result']), 0.45)), 1.0)
    shade = N.new('ShaderNodeMix'); shade.data_type = 'RGBA'
    Lk(op('MULTIPLY', core, 0.75), shade.inputs['Factor'])
    shade.inputs[6].default_value = (1.0, 0.9, 0.78, 1)
    shade.inputs[7].default_value = (0.56, 0.6, 0.7, 1)
    sunw = N.new('ShaderNodeMix'); sunw.data_type = 'RGBA'; sunw.blend_type = 'ADD'
    Lk(op('MULTIPLY', op('POWER', mx0.outputs[0], 5.0), 0.8), sunw.inputs['Factor'])
    Lk(shade.outputs[2], sunw.inputs[6])
    sunw.inputs[7].default_value = (1.0, 0.72, 0.42, 1)
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    Lk(dens, mix.inputs['Factor'])
    Lk(ramp.outputs['Color'], mix.inputs[6])
    Lk(sunw.outputs[2], mix.inputs[7])
    add = N.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'
    Lk(glow.outputs[0], add.inputs['Factor'])
    Lk(mix.outputs[2], add.inputs[6])
    add.inputs[7].default_value = (1.0, 0.85, 0.6, 1)
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.6
    Lk(add.outputs[2], em.inputs['Color'])
    Lk(em.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


# v9 (G14, the user: "use free online assets to lift the image"): a photographed sky - Poly Haven's CC0 HDRI
# 'grasslands_sunset' (8K; cumulus over a flat grassland, low sun) on the dome, turned so its sun sits on our sun's
# azimuth (its sun: u 0.599, 3.3 degrees up -> 144.3 degrees from +X; ours: 69.4). The procedural sky stays as the
# fallback when the file is missing. Licence and credits: assets/cc0/polyhaven/grasslands_sunset/LICENSE.txt.
SKY_HDRI = os.path.join(_ASSETS, 'cc0', 'polyhaven', 'grasslands_sunset', 'grasslands_sunset_8k.hdr')
SKY_ROT_Z = math.radians(144.3 - 69.4)
SKY_STRENGTH = 0.6


def _sky_hdri_mat():
    name = 'sky_hdri'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
    Lk(tc.outputs['Object'], nrm.inputs[0])
    mp = N.new('ShaderNodeMapping'); mp.vector_type = 'VECTOR'
    mp.inputs['Rotation'].default_value = (0.0, 0.0, SKY_ROT_Z)
    Lk(nrm.outputs['Vector'], mp.inputs['Vector'])
    env = N.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(SKY_HDRI, check_existing=True)
    env.image.use_half_precision = True      # 8K float = 512 MB on the GPU; a chunk of prev9b failed to create it with 3 jobs
    env.interpolation = 'Cubic'
    Lk(mp.outputs['Vector'], env.inputs['Vector'])
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = SKY_STRENGTH
    Lk(env.outputs['Color'], em.inputs['Color'])
    Lk(em.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


# v10 (G9): the world itself is the sky now (world.sky_world) - Poly Haven CC0 'kloofendal_48d_partly_cloudy_puresky' (8K):
# blue with white cumulus, as in the game's ending film; it lights the field and its sun casts the shadows. Its sun is at
# 145.8 degrees azimuth in the image, turned to ours. On while the door opens (under the white-out), off as the iris closes.
SKY2_HDRI = os.path.join(_ASSETS, 'cc0', 'polyhaven', SKY[0], SKY[0] + SKY[1])


def _sky(S):
    from .. import world
    world.configure_surface_compositor(214.8, 238.4, B_TITLE)
    if os.path.isfile(SKY2_HDRI):
        # round 2: the world does not turn with the set. In the film this set sits at whatever orientation the chain of sets
        # gives it (not even upright in world terms), so the image's horizon, clouds and (clamped) sun were anywhere
        # relative to our ground and sun lamp - and every single-set test looked different from the film. The world lookup
        # is now brought into this set's frame first (basis).
        world.sky_world(SKY2_HDRI, math.radians(SKY[2]) - SUN_AZ, (B_OPEN - 0.05, B_OPEN + 0.45), (236.9, 237.95), basis=S.M.to_3x3(),
                        clamp=1.6 if SUN_LAMP else None,
                        # round 2 (H14: "the last picture has no blue sky and white clouds"): looking back over the shed the
                        # image is empty blue; while we look down at the cube the sky turns, so the cumulus stand behind the title
                        turn=(math.radians(float(os.environ.get('WYG_SKY_TURN', '240'))), 225.6, 229.4))
    else:
        dome = geo.sphere('sky', 1500, (0, 0, -40), _sky_hdri_mat() if os.path.isfile(SKY_HDRI) else _sky_mat(), 64, 32)
        for p in dome.data.polygons:
            p.flip()
    moon = geo.sphere('day_moon', 20, tuple(Vector((520, 820, 560))), M.emit('day_moon', (0.95, 0.95, 1.0), 1.4, alpha=0.6), 32, 16)
    # The photographed high sun is clamped out in B lighting. This disc follows the actual lamp, not the HDRI.
    sun = geo.sphere('surface_sun_disc', 6.7, tuple(-SUN_DIR * 1450.0),
                     M.emit('surface_sun_disc', (1.0, 0.88, 0.68), 40.0), 32, 16)
    sun.visible_shadow = False


# ----------------------------------------------------------------------------- camera
# ----------------------------------------------------------------------------- lyrics
def _gone(S):
    """GONE in wheat chaff. round 2 (H12: "the grains are forced into place - they should be lifted by the wind, come
    together while still moving, and be gone in a moment"): a gust lifts chaff off the field upwind and carries it across
    the sky in one stream; for a beat the grains of the stream slow in the shape of the word - never still, the whole
    word drifting downwind and fluttering - and the same wind takes them on. Loose chaff that belongs to no letter flies
    with them the whole time."""
    if not D.lyrics_enabled():
        return
    g = D.glyph_cells(34)
    words, beats = D.words(34)
    b = beats[-1]
    cell = 0.2
    pos, tgt, up, lens = CM.cam_local(S, b + 1.15)
    f = (tgt - pos).normalized()
    r = f.cross(up).normalized()
    u = r.cross(f)
    # Lift into the blue interval between the cumulus and the field.
    center = pos + f * 11.0 + u * 1.05
    grain_m = _grain_mat()
    rnd = random.Random(14)
    W = g['w'] * cell
    wind = (r * 0.93 + u * 0.12 + f * 0.25).normalized()        # across the frame, left to right, a little up and away
    DRIFT = 0.55                                                # m/beat: the word itself keeps moving while it holds
    V_OUT = 7.0

    def grain(name, home, b_in, b_out, letter):
        gr = geo.sphere(name, 0.057 if letter else 0.039, tuple(home), grain_m, 8, 6, scale=(0.7, 0.7, 1.6),
                        rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))
        gr['alpha'] = 0.0
        gr['glow'] = 0.0
        fly = rnd.uniform(1.5, 2.3)                             # beats in the air before it reaches its place
        # lifted off the field upwind: a start low on the left, a control point that swings it up in an arc
        start = home - wind * rnd.uniform(9.0, 15.0) - u * rnd.uniform(2.6, 4.2) + f * rnd.uniform(-3.0, 3.0)
        ctrl = home - wind * rnd.uniform(2.5, 4.5) + u * rnd.uniform(0.3, 1.6) + f * rnd.uniform(-1.5, 1.5)
        ph = [rnd.uniform(0, 6.28) for _ in range(3)]
        amp = rnd.uniform(0.023, 0.052) if letter else rnd.uniform(0.15, 0.5)
        slip = rnd.uniform(-0.12, 0.18) if letter else 0.0
        spin = Vector((rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-5, 5)))
        lift = rnd.uniform(0.2, 1.1)
        v_out = V_OUT * rnd.uniform(0.75, 1.3)
        side = rnd.uniform(-0.6, 0.6)

        hx, hy = (home - center).dot(r), (home - center).dot(u)

        def flutter(x, k=1.0):
            # its own tremble, plus a wave every grain shares (it runs through the word like wind through a flag)
            own = (r * math.sin(x * 2.3 + ph[0]) + u * math.sin(x * 3.1 + ph[1]) + f * math.sin(x * 1.7 + ph[2])) * (amp * k)
            wave = (u * (0.06 * math.sin(1.25 * hx - 2.1 * x + 0.8 * hy)) + r * (0.04 * math.sin(1.9 * hy - 1.6 * x))
                    + f * (0.14 * math.sin(0.9 * hx - 1.3 * x + 1.0)))
            return own + wave

        def loc(x):
            if x < b_in:                                        # in the gust: fast, then slowing into the word
                t = E.clamp01(1 - (b_in - x) / fly)
                s = 1 - (1 - t) ** 2.2                          # decelerating; its end speed is small, like the drift
                p = start.lerp(ctrl, s).lerp(ctrl.lerp(home, s), s)
                return tuple(p + wind * (DRIFT * (x - b)) + flutter(x, 1.0 + 6.0 * (1 - s)))
            if x < b_out:                                       # held by nothing: drifting, breathing, slipping along its stroke
                return tuple(home + wind * (DRIFT * (x - b) + slip * (x - b_in)) + flutter(x))
            t = x - b_out                                       # the wind picks up again: speed grows smoothly from the drift
            ramp = t - (1 - math.exp(-t * 2.4)) / 2.4            # integral of (1 - e^-kt): no jump in speed
            d = wind * (DRIFT * (x - b) + slip * (b_out - b_in) + v_out * ramp) + u * (lift * ramp + 0.25 * side * t * t) + f * (side * ramp)
            return tuple(home + d + flutter(x, 1.0 + 5.0 * min(1.0, t)))

        def rot(x):
            # Integrate angular speed; changing the multiplier on absolute
            # song time used to jump the grain orientation at both handoffs.
            t = x - b_in
            into = max(0, min(1, (t + 0.45) / 0.45))
            leave = max(0, min(1, (x - b_out) / 0.6))
            brake = 0.225 * into ** 2 + max(0, t)
            accel = 0.30 * leave ** 2 + max(0, x - b_out - 0.6)
            return tuple(Vector(ph) + spin * (0.36 * t - 0.29 * brake + 0.35 * accel))
        b0_ = b_in - fly
        b1_ = min(224.5, b_out + 3.2)
        A.set_seg(gr, 'location', b0_, b1_, loc, init=loc(b0_))
        A.set_seg(gr, 'rotation_euler', b0_, b1_, rot)
        A.set_seg(gr, '["alpha"]', b0_, b1_, lambda x: E.smooth(E.prog(x, b0_, b0_ + 0.35)) * (1 - E.smooth(E.prog(x, b_out + 1.2, b_out + 3.0))), init=0.0)
        A.set_seg(gr, '["glow"]', b0_, b1_, lambda x: 1.0 + 1.2 * E.pulse(x, b_in, 0.15, 0.5), init=1.0)
        gr['_vis_range'] = (b0_ - 0.05, b1_)

    for n, (cx, cy, li) in enumerate(g['cells']):
        for k in range(6):
            home = (center + r * (-W / 2 + (cx + 0.5) * cell + rnd.uniform(-0.067, 0.067))
                    + u * ((cy + 0.5) * cell - 1.2 + rnd.uniform(-0.067, 0.067)) + f * rnd.uniform(-0.19, 0.19))
            x01 = cx / g['w']
            # the gust crosses the word left to right. No grain stays: each passes through its stroke for 0.6-1.1 beat and
            # is replaced by a later one (two waves, overlapping), so the word is a density in the stream, never a still shape
            wave2 = k >= 3
            b_in = b - 0.72 + 0.32 * x01 + rnd.uniform(0, 0.20) + (0.39 if wave2 else 0.0)
            b_out = b + 0.30 + 0.32 * x01 + rnd.uniform(0, 0.20) + (0.42 if wave2 else 0.0)
            grain(f'gg{n}_{k}', home, b_in, b_out, True)
    for n in range(420):  # free chaff accompanies the gust without filling the O and G counters
        home = center + r * rnd.uniform(-W * 1.1, W * 1.1) + u * rnd.uniform(-2.6, 2.4) + f * rnd.uniform(-4.0, 5.0)
        t0 = b - 1.6 + rnd.uniform(0.0, 3.2)
        grain(f'gx{n}', home, t0, t0, False)


def _grain_mat():
    """v10 (G10, the user: "GONE comes with a strange dark shadow"): ripe grains in the sun - straw gold, light passing
    through their edges - against the blue of the midday sky (v6-v9: dark bronze bodies with a gold rim, so that they read
    against a bright low-sun sky; they read as a shadow round the letters). Object props: alpha, glow (1 = resting; the
    gust that takes a grain lifts a faint gold glint)."""
    name = 'grain_sunlit'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    p = N.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (0.30, 0.15, 0.035, 1)
    p.inputs['Roughness'].default_value = 0.42
    p.inputs['Specular IOR Level'].default_value = 0.45
    p.inputs['Sheen Weight'].default_value = 0.3
    p.inputs['Emission Color'].default_value = (1.0, 0.75, 0.38, 1)
    ag = N.new('ShaderNodeAttribute'); ag.attribute_type = 'OBJECT'; ag.attribute_name = 'glow'
    gl = N.new('ShaderNodeMath'); gl.operation = 'MULTIPLY_ADD'; gl.inputs[1].default_value = 0.35; gl.inputs[2].default_value = -0.35
    Lk(ag.outputs['Fac'], gl.inputs[0])
    Lk(gl.outputs[0], p.inputs['Emission Strength'])
    tl = N.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (0.8, 0.5, 0.18, 1)
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.18
    Lk(p.outputs[0], mx.inputs[1]); Lk(tl.outputs[0], mx.inputs[2])
    aa = N.new('ShaderNodeAttribute'); aa.attribute_type = 'OBJECT'; aa.attribute_name = 'alpha'
    tr = N.new('ShaderNodeBsdfTransparent')
    ma = N.new('ShaderNodeMixShader')
    Lk(aa.outputs['Fac'], ma.inputs['Fac']); Lk(tr.outputs[0], ma.inputs[1]); Lk(mx.outputs[0], ma.inputs[2])
    m.surface_render_method = 'DITHERED'
    Lk(ma.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


# ----------------------------------------------------------------------------- the burnt cube
def _cube(S):
    cube = P.storage_cube('burnt_cube', 0.66, companion=True, burnt=True, loc=(0, 0, 0))
    if M.ART:
        from . import scar          # v15 (V10, GPT-G3): the vigil cube's scar, now with a bloom of soot round it
        scar.apply(cube, 0.66, burnt=True)
        # v16 (W7, the user: "最后的方块缺少污损材质"): burnt, dirty, streaked and knocked about - Sol's grime (S2 round 2);
        # D by default, GRIME_VARIANT=none|A|B|C|C2|D|E to compare
        import os
        from . import grime
        variant = os.environ.get('GRIME_VARIANT', 'D')
        if variant != 'none':
            grime.apply(cube, 0.66, variant=variant)
    start = Vector((0.1, DOOR_Y - 0.4, FLOOR + 1.2))
    landing_angle = -2 * math.pi

    def loc(b):
        if b < B_TOSS:
            return tuple(start)
        t = b - B_TOSS
        if t < 0.7:     # thrown arc
            s = t / 0.7
            p = start.lerp(CUBE_LAND + Vector((-0.4, -0.9, 0)), s) + Vector((0, 0, 1.0 * math.sin(math.pi * s)))
            return tuple(p)
        if t < 1.3:     # one tumble forward with a small hop
            s = (t - 0.7) / 0.6
            p = (CUBE_LAND + Vector((-0.4, -0.9, 0))).lerp(CUBE_LAND, s) + Vector((0, 0, 0.35 * math.sin(math.pi * s)))
            return tuple(p)
        return tuple(CUBE_LAND)

    def rot(b):
        if b < B_TOSS:
            return (0, 0, 0.3)
        t = b - B_TOSS
        if t < 0.7:
            return (-4.2 * t / 0.7, 0.6 * t, 0.3)
        if t < 1.3:
            s = (t - 0.7) / 0.6
            # Continue the tumble onto a face, roll off the corner, then
            # rock back. Both contacts have one continuous orientation.
            draw = 1 - (1 - s) ** 1.6
            return (-4.2 + (landing_angle - 0.045 + 4.2) * draw, 0.42 - 0.33 * E.smooth(s), 0.3)
        settle = t - 1.3
        return (landing_angle - 0.045 * math.exp(-8 * settle) * math.cos(13 * settle),
                0.09 + 0.055 * math.sin(12 * settle) * math.exp(-7 * settle), 0.3)
    A.set_seg(cube, 'location', B_TOSS - 0.2, 238.4, loc, init=tuple(start))
    A.set_seg(cube, 'rotation_euler', B_TOSS - 0.2, 238.4, rot)
    A.set_seg(cube, 'scale', B_TOSS + 0.6, B_TOSS + 1.6, lambda b: (1 + 0.1 * E.pulse(b, B_TOSS + 0.7, 0.02, 0.2),
                                                                    1 + 0.1 * E.pulse(b, B_TOSS + 0.7, 0.02, 0.2),
                                                                    1 - 0.15 * E.pulse(b, B_TOSS + 0.7, 0.02, 0.2)))
    for o in [cube] + list(cube.children_recursive):
        o['_vis_range'] = (B_TOSS - 0.2, 238.4)
    # a faint heart glow that fades as it rests
    lt = geo.light('burnt_heart', 'POINT', tuple(CUBE_LAND + Vector((0, -0.6, 0.1))), energy=0, color=M.PINK, radius=0.2)
    A.set_seg(lt.data, 'energy', B_TOSS, 238.4, lambda b: 1.4 * E.smooth(E.prog(b, B_TOSS + 1.5, B_TOSS + 2.5)) *
              (1 - E.smooth(E.prog(b, 231, 234))), init=0.0)
    # dust puff where it lands
    rnd = random.Random(5)
    puff = M.pbr('dust_field', base=(0.7, 0.55, 0.35), rough=1.0, emit=(1, 0.8, 0.5), emit_str=0.4)
    for i in range(30):
        a = rnd.uniform(0, 2 * math.pi)
        v = Vector((math.cos(a), math.sin(a), rnd.uniform(0.3, 1.0))) * rnd.uniform(0.3, 0.9)
        p0 = CUBE_LAND + Vector((-0.4, -0.9, -0.2))
        d = geo.sphere(f'fpuff{i}', rnd.uniform(0.004, 0.011), tuple(p0), puff, 8, 6)
        tb = B_TOSS + 0.7
        A.set_seg(d, 'location', tb, tb + 2.5, lambda b, p0=p0, v=v, tb=tb: tuple(p0 + v * (1 - math.exp(-(b - tb) * 2))))
        d['_vis_range'] = (tb, tb + 2.5)


# ----------------------------------------------------------------------------- title & iris


_BIRD_FIT = {}


def _bird_model(name, span, on, off, phase=0.0, flying=True):
    """Original skinned bird; only native wing/body motion loops, while this scene owns its flight path."""
    from bpy_extras import anim_utils
    action_name = '@railing_flyOff' if flying else '@nest_idle'
    outer = geo.empty(name, scale=span)
    fit = geo.empty(f'{name}_fit', parent=outer)
    root, arm, meshes = p2.copy('bird', f'{name}_native', parent=fit, action=action_name)
    source = p2._load('bird')['actions'][action_name]
    if flying:
        key = 's27_bird_flight_in_place'
        if key not in bpy.data.actions:
            action = source.copy(); action.name = key
            curves = anim_utils.action_get_channelbag_for_slot(action, action.slots[0]).fcurves
            for fc in list(curves):
                if fc.data_path.startswith('pose.bones["M_COG_jnt"]'):
                    curves.remove(fc)
        action = bpy.data.actions[key]
        cog = arm.pose.bones['M_COG_jnt']
        cog.location, cog.rotation_quaternion, cog.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    else:
        action = source
    arm.animation_data.action = action
    arm.animation_data.action_slot = action.slots[0]
    if flying not in _BIRD_FIT:
        saved_frame = bpy.context.scene.frame_current
        bpy.context.scene.frame_set(120 if flying else 0)
        bpy.context.view_layer.update()
        pb = arm.pose.bones
        forward = (pb['M_head_base_jnt'].matrix.translation - pb['M_tail_jnt'].matrix.translation).normalized()
        right = pb['R_wing_jnt'].matrix.translation - pb['L_wing_jnt'].matrix.translation
        right = (right - forward * right.dot(forward)).normalized()
        up = right.cross(forward).normalized()
        basis = Matrix((right, forward, up)).transposed()
        anchor = pb['M_spineA_jnt'].matrix.translation.copy() if flying else (pb['middle_2_L'].matrix.translation + pb['middle_2_R'].matrix.translation) * 0.5
        _BIRD_FIT[flying] = (basis.inverted().to_quaternion(), anchor)
        bpy.context.scene.frame_set(saved_frame)
    q, anchor = _BIRD_FIT[flying]
    fit.rotation_mode = 'QUATERNION'; fit.rotation_quaternion = q
    root.location = -anchor
    ad = arm.animation_data; ad.action = None
    start = int(round(tb.fr(on) - phase * 24.0)) if flying else 0
    st = ad.nla_tracks.new().strips.new(f'{name}_native_loop', start, action)
    if flying:
        # Native inspection: 120 and 144 have matching wing poses, after the take-off manoeuvre.
        st.action_frame_start, st.action_frame_end = 120.0, 144.0
        st.repeat = 12.0
    else:
        st.repeat = 40.0
    st.extrapolation = 'HOLD'
    for ob in [outer, fit, root] + meshes:
        ob['_vis_range'] = (on, off)
    return outer


# ============================================================================= v5: shed, door, field, wind, camera
def door_angle(b):
    """the steel door: hinged on our left, opens OUTWARD. Latch (anticipation), open, shut behind us, open for the
    cube, shut for good. Slams end on the beat with a small rebound."""
    A_ = math.radians(100)
    a0 = math.radians(1.2)

    def rebound(t):
        return math.radians(1.6) * math.exp(-t * 5.0) * abs(math.sin(t * 9.0)) if t > 0 else 0.0
    if b < B_OPEN - 0.45:
        return 0.0
    if b < B_OPEN:
        return a0 * E.smooth(E.prog(b, B_OPEN - 0.45, B_OPEN))
    if b < B_SHUT1 - 0.6:
        return a0 + (A_ - a0) * E.out_cubic(E.prog(b, B_OPEN, B_OPEN + 1.5))
    if b < B_OPEN2:
        return A_ * (1 - E.in_cubic(E.prog(b, B_SHUT1 - 0.6, B_SHUT1))) + rebound(b - B_SHUT1)
    if b < B_SHUT2 - 0.5:
        return math.radians(96) * E.out_cubic(E.prog(b, B_OPEN2, B_OPEN2 + 0.45))
    return math.radians(96) * (1 - E.in_cubic(E.prog(b, B_SHUT2 - 0.5, B_SHUT2))) + rebound(b - B_SHUT2)


def _surface_mat(name, asset, metal=0.0, tint=(1.0, 1.0, 1.0)):
    """The existing CC0 maps, in metre-scaled UVs authored on this shed only."""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    p = N.new('ShaderNodeBsdfPrincipled')
    maps = {}
    for role in ('diff', 'rough', 'nor_gl'):
        tx = N.new('ShaderNodeTexImage'); tx.name = f'{asset}_{role}'
        tx.image = bpy.data.images.load(os.path.join(_ASSETS, 'cc0', 'polyhaven', asset, f'{asset}_{role}_2k.jpg'), check_existing=True)
        tx.image.colorspace_settings.name = 'sRGB' if role == 'diff' else 'Non-Color'
        maps[role] = tx
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.blend_type = 'MULTIPLY'
    col.inputs['Factor'].default_value = 1.0
    Lk(maps['diff'].outputs['Color'], col.inputs[6]); col.inputs[7].default_value = M._rgba(tint)
    Lk(col.outputs[2], p.inputs['Base Color'])
    Lk(maps['rough'].outputs['Color'], p.inputs['Roughness'])
    normal = N.new('ShaderNodeNormalMap'); normal.space = 'TANGENT'; normal.inputs['Strength'].default_value = 0.65
    Lk(maps['nor_gl'].outputs['Color'], normal.inputs['Color']); Lk(normal.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Metallic'].default_value = metal
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _tin_mat(name, zinc, rust, amount):
    """corrugated iron: galvanised grey breaking into rust, streaked downward"""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    p = N.new('ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.32 if M.ART else 0.16)     # stretched along the fall of the water (v15: half as long)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3.2
    nz.inputs['Detail'].default_value = 7.0
    nz.inputs['Roughness'].default_value = 0.62
    Lk(mp.outputs['Vector'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange')
    mr.name = 'RUST_MASK'
    mr.inputs['From Min'].default_value = (0.37 if M.ART else 0.398) - 0.03 * (amount - 0.5)       # v15: softer edges
    mr.inputs['From Max'].default_value = (0.66 if M.ART else 0.578) - 0.03 * (amount - 0.5)
    Lk(nz.outputs[0], mr.inputs['Value'])
    mix = N.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = M._rgba(zinc)
    # B3: keep the warm hue while reducing rust saturation by fifteen percent.
    hue, sat, val = colorsys.rgb_to_hsv(*rust)
    mix.inputs[7].default_value = M._rgba(colorsys.hsv_to_rgb(hue, sat * 0.85, val))
    Lk(mr.outputs['Result'], mix.inputs['Factor'])
    Lk(mix.outputs[2], p.inputs['Base Color'])
    met = N.new('ShaderNodeMath'); met.operation = 'MULTIPLY_ADD'; met.inputs[1].default_value = -0.75; met.inputs[2].default_value = 0.8
    Lk(mr.outputs['Result'], met.inputs[0]); Lk(met.outputs[0], p.inputs['Metallic'])
    ro = N.new('ShaderNodeMath'); ro.operation = 'MULTIPLY_ADD'; ro.inputs[1].default_value = 0.4; ro.inputs[2].default_value = 0.45
    Lk(mr.outputs['Result'], ro.inputs[0])
    # B2: CC0 maps supply surface detail only; zinc and orange-red rust own the colour.
    rough = N.new('ShaderNodeTexImage'); rough.name = 'tin_detail_rough'
    normal = N.new('ShaderNodeTexImage'); normal.name = 'tin_detail_normal'
    for tex, role in ((rough, 'rough'), (normal, 'nor_gl')):
        tex.image = bpy.data.images.load(os.path.join(_ASSETS, 'cc0', 'polyhaven', 'corrugated_iron',
                                                    f'corrugated_iron_{role}_2k.jpg'), check_existing=True)
        tex.image.colorspace_settings.name = 'Non-Color'
    detail = N.new('ShaderNodeMath'); detail.operation = 'MULTIPLY_ADD'
    detail.inputs[1].default_value = 0.22; detail.inputs[2].default_value = 0.78
    Lk(rough.outputs['Color'], detail.inputs[0])
    final_rough = N.new('ShaderNodeMath'); final_rough.operation = 'MULTIPLY'
    Lk(ro.outputs[0], final_rough.inputs[0]); Lk(detail.outputs[0], final_rough.inputs[1])
    Lk(final_rough.outputs[0], p.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.65
    Lk(normal.outputs['Color'], nm.inputs['Color']); Lk(nm.outputs['Normal'], p.inputs['Normal'])
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _surface_uv(ob, tile=2.0):
    """Per-face planar UVs: image normals use the same tangent basis as colour and roughness."""
    uv = ob.data.uv_layers.new(name='SurfaceUV')
    for face in ob.data.polygons:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        u, v = ((1, 2), (0, 2), (0, 1))[axis]
        sign = 1.0 if face.normal[axis] >= 0.0 else -1.0
        for li in face.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv = (sign * co[u] / tile, co[v] / tile)


def _corr(name, w, h, loc, rot, mat, parent=None, period=0.076, amp=0.011):
    """a corrugated sheet in the local XZ plane (x across the ribs, z up), ribs displaced along local Y"""
    bm = bmesh.new()
    n = max(8, int(w / period * 6))
    rows = []
    for z in (0.0, h * 0.5, h):
        rows.append([bm.verts.new((-w / 2 + w * i / n, amp * math.sin(2 * math.pi * (w * i / n) / period), z)) for i in range(n + 1)])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = geo.obj(name, me, loc, rot, 1, parent, mat)
    _surface_uv(ob)
    return ob


def _shed(S):
    rnd = random.Random(2707)
    if M.ART:
        # v15 (V11): v14's rust was a saturated orange-red that the low sun and the grade turned pink, in long hard
        # streaks that read as a striped curtain (223-229). Browner, darker rust in shorter, softer runs.
        tin = [_tin_mat('tin_a', (0.36, 0.37, 0.36), (0.24, 0.085, 0.030), 0.50),
               _tin_mat('tin_b', (0.30, 0.30, 0.29), (0.27, 0.100, 0.036), 0.55),
               _tin_mat('tin_c', (0.42, 0.43, 0.42), (0.21, 0.075, 0.026), 0.45)]
    else:
        tin = [_tin_mat('tin_a', (0.36, 0.37, 0.36), (0.38, 0.075, 0.018), 0.50),
               _tin_mat('tin_b', (0.30, 0.30, 0.29), (0.43, 0.09, 0.022), 0.55),
               _tin_mat('tin_c', (0.42, 0.43, 0.42), (0.34, 0.06, 0.014), 0.45)]
    timber = _surface_mat('shed_timber', 'wood_planks', tint=(0.75, 0.68, 0.56))
    concrete = _surface_mat('shed_concrete', 'brushed_concrete', tint=(0.64, 0.61, 0.57))
    HF, HB = 2.78, 2.5                               # wall height at the front and at the back (the roof falls to the back)
    # v9 (G13): the lift comes up through the floor (it was solid, so nothing of the shed could show from below)
    fl = P.wall_with_hole('shed_floor', 3.5, 3.5, 1.72, 1.72, 0, 0, depth=0.1, mat=concrete, loc=(0, 0, FLOOR - 0.05))
    fl.data.shape_keys.key_blocks['open'].value = 1.0
    geo.box('shed_pad', (1.7, 1.1, 0.07), (0, DOOR_Y + 0.6, FLOOR + 0.0), mat=M._CACHE['shed_concrete'])

    def wall(tag, x0, x1, h0, h1, origin, rot, skip=None):
        # sheets 0.86 m wide with a rib of overlap, each a little out of true
        x = x0
        i = 0
        while x < x1 - 0.02:
            w = min(0.86, x1 - x)
            if skip is None or not skip(x + w / 2):
                t = ((x + w / 2) - x0) / max(1e-6, x1 - x0)
                h = h0 + (h1 - h0) * t + rnd.uniform(-0.03, 0.03)
                piv = geo.empty(f'{tag}_{i}', origin, rot)
                _corr(f'{tag}_{i}_s', w + 0.07, h, (x + w / 2, rnd.uniform(-0.006, 0.006), 0), (rnd.uniform(-0.01, 0.01), rnd.uniform(-0.012, 0.012), 0),
                      tin[(i + len(tag)) % 3], parent=piv)
            x += w
            i += 1
    wall('tin_back', -1.7, 1.7, HB, HB, (0, -1.7, FLOOR), (0, 0, 0))
    wall('tin_l', -1.7, 1.7, HB, HF, (-1.7, 0, FLOOR), (0, 0, math.radians(90)))
    wall('tin_r', -1.7, 1.7, HF, HB, (1.7, 0, FLOOR), (0, 0, math.radians(-90)))
    wall('tin_fl', -1.7, -0.62, HF, HF, (0, DOOR_Y, FLOOR), (0, 0, 0))
    wall('tin_fr', 0.62, 1.7, HF, HF, (0, DOOR_Y, FLOOR), (0, 0, 0))
    _corr('tin_ftop', 1.3, HF - 2.24, (0, DOOR_Y, FLOOR + 2.24), (0, 0, 0), tin[1])
    # roof: sheets running front to back, falling to the back, with an overhang
    slope = math.atan2(HF - HB, 3.4)
    for i in range(5):
        _corr(f'tin_roof{i}', 0.9, 4.2, (-1.72 + 0.86 * i + 0.0, 2.2, FLOOR + HF + 0.12 + slope * 0.5 + 0.012 * (i % 2)),
              (math.radians(90) + slope + rnd.uniform(-0.004, 0.004), 0, 0), tin[(i * 2) % 3])
    for sx in (-1, 1):
        for sy in (-1, 1):
            geo.box(f'shed_post{sx}{sy}', (0.09, 0.09, HF + 0.05), (sx * 1.64, sy * 1.64, FLOOR + HF / 2), mat=timber)
    geo.box('shed_rail_f', (3.4, 0.07, 0.1), (0, DOOR_Y - 0.06, FLOOR + HF - 0.06), mat=timber)
    geo.box('shed_rail_b', (3.4, 0.07, 0.1), (0, -1.64, FLOOR + HB - 0.06), mat=timber)
    # --- the door: far too much door for this shed. Steel frame, steel leaf, rim, ribs, rivets, lever, hinges, sign.
    paint = M.pbr('door_paint', base=(0.27, 0.33, 0.34), rough=0.5, metal=0.55, noise_color=0.4, noise_scale=7, bump=0.15, bump_scale=30)
    steel = M.pbr('door_steel', base=(0.16, 0.17, 0.18), rough=0.42, metal=0.9, noise_color=0.35, noise_scale=10)
    for sx in (-1, 1):
        geo.box(f'door_jamb{sx}', (0.11, 0.16, 2.3), (sx * 0.6, DOOR_Y, FLOOR + 1.15), mat=timber, bev=0.008, seg=1)
    geo.box('door_lintel', (1.31, 0.16, 0.11), (0, DOOR_Y, FLOOR + 2.3), mat=timber, bev=0.008, seg=1)
    _last_watcher(steel)
    geo.box('door_sill', (1.2, 0.2, 0.03), (0, DOOR_Y, FLOOR + 0.015), mat=steel)
    hinge = geo.empty('door_hinge', (-0.53, DOOR_Y + 0.07, FLOOR + 0.04))
    A.set_seg(hinge, 'rotation_euler', 214.8, 238.4, lambda b: (0, 0, door_angle(b)), init=(0, 0, 0))
    LW, LH = 1.06, 2.2
    geo.box('door_leaf', (LW, 0.07, LH), (LW / 2, 0, LH / 2), mat=paint, bev=0.006, seg=1, parent=hinge)
    for i, (c, s) in enumerate((((LW / 2, 0.04, 0.05), (LW, 0.02, 0.1)), ((LW / 2, 0.04, LH - 0.05), (LW, 0.02, 0.1)), ((0.05, 0.04, LH / 2), (0.1, 0.02, LH)),
                                ((LW - 0.05, 0.04, LH / 2), (0.1, 0.02, LH)), ((LW / 2, 0.04, 0.76), (LW - 0.2, 0.02, 0.07)), ((LW / 2, 0.04, 1.47), (LW - 0.2, 0.02, 0.07)))):
        geo.box(f'door_rim{i}', s, c, mat=paint, bev=0.004, seg=1, parent=hinge)
    rv = []
    for z in [0.05 + 0.175 * k for k in range(13)]:
        rv += [(0.05, 0.052, z), (LW - 0.05, 0.052, z)]
    for x in [0.2 + 0.165 * k for k in range(5)]:
        rv += [(x, 0.052, 0.05), (x, 0.052, LH - 0.05), (x, 0.052, 0.76), (x, 0.052, 1.47)]
    bm = bmesh.new()
    for c in rv:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.011, matrix=Matrix.Translation(Vector(c)))
    me = bpy.data.meshes.new('door_rivets')
    bm.to_mesh(me)
    bm.free()
    geo.obj('door_rivets', me, parent=hinge, mat=steel)
    geo.box('door_lock', (0.12, 0.03, 0.2), (LW - 0.17, 0.05, 1.08), mat=steel, bev=0.006, seg=1, parent=hinge)
    geo.cyl('door_lever_ax', 0.016, 0.07, 12, (LW - 0.17, 0.085, 1.1), (math.radians(90), 0, 0), mat=steel, parent=hinge)
    geo.box('door_lever', (0.17, 0.022, 0.026), (LW - 0.25, 0.115, 1.1), mat=steel, bev=0.006, seg=1, parent=hinge)
    for k, z in enumerate((0.32, 1.1, 1.88)):
        geo.cyl(f'door_hinge{k}', 0.022, 0.14, 12, (-0.012, 0.03, z), mat=steel, parent=hinge)
    sign = M.pbr('door_sign', base=(0.85, 0.62, 0.05), rough=0.5)
    geo.box('door_sign', (0.26, 0.012, 0.18), (LW / 2, 0.047, 1.78), mat=sign, parent=hinge)
    ink = M.pbr('door_sign_ink', base=(0.03, 0.03, 0.03), rough=0.6)
    geo.box('door_sign_bar', (0.2, 0.004, 0.03), (LW / 2, 0.055, 1.73), mat=ink, parent=hinge)
    geo.cyl('door_sign_dot', 0.04, 0.004, 3, (LW / 2, 0.055, 1.81), (math.radians(90), 0, math.radians(30)), mat=ink, parent=hinge)
    # inside face: two bolts that draw back before it opens (the anticipation), and a lamp that goes from red to green
    for k, z in enumerate((0.82, 1.52)):
        bolt = geo.box(f'door_bolt{k}', (0.5, 0.03, 0.05), (LW - 0.22, -0.05, z), mat=steel, bev=0.006, seg=1, parent=hinge)
        b0 = B_OPEN - 1.0 + 0.22 * k
        A.set_seg(bolt, 'location', b0 - 0.1, b0 + 0.5, lambda b, z=z, b0=b0: (LW - 0.22 - 0.2 * E.inout_cubic(E.prog(b, b0, b0 + 0.3)), -0.05, z),
                  init=(LW - 0.22, -0.05, z))
        geo.box(f'door_keep{k}', (0.07, 0.05, 0.1), (0.6, DOOR_Y - 0.07, FLOOR + 0.04 + z), mat=steel, bev=0.005, seg=1)
    red = M.emit('door_red', (1.0, 0.08, 0.03), 9.0)
    grn = M.emit('door_green', (0.2, 1.0, 0.35), 0.0)
    geo.sphere('door_lamp_r', 0.028, (-0.18, DOOR_Y - 0.1, FLOOR + 2.42), red, 12, 8)
    geo.sphere('door_lamp_g', 0.028, (0.18, DOOR_Y - 0.1, FLOOR + 2.42), grn, 12, 8)
    FX.key_emit(red, 214.8, 238.4, lambda b: 9.0 * (1 - E.smooth(E.prog(b, B_OPEN - 0.55, B_OPEN - 0.45))) * (0.7 + 0.3 * math.sin(2 * math.pi * b * 2)))
    FX.key_emit(grn, 214.8, 238.4, lambda b: 12.0 * E.smooth(E.prog(b, B_OPEN - 0.5, B_OPEN - 0.4)))
    ll = geo.light('door_lamp_l', 'POINT', (0, DOOR_Y - 0.35, FLOOR + 2.3), energy=1.2, color=(1.0, 0.1, 0.05), radius=0.05, shadow=False)
    # v9 (G13): seen from below as the lift rises into it, the shed must read: a faint warm spill of the daylight that
    # leaks round the door, up over the rafters and the back wall
    spill = geo.light('shed_spill', 'AREA', (0, DOOR_Y - 0.25, FLOOR + 2.2), geo.look_rot(Vector((0, -1.0, 0.55))), energy=7.0,
                      color=(1.0, 0.78, 0.55), size=1.0)
    A.set_seg(spill.data, 'energy', 213.0, B_OPEN + 1.0, lambda b: 7.0 * (1 - E.smooth(E.prog(b, B_OPEN, B_OPEN + 0.8))), init=7.0)
    A.set_seg(ll.data, 'color', B_OPEN - 0.6, B_OPEN - 0.3, lambda b: (1.0, 0.1, 0.05) if b < B_OPEN - 0.5 else (0.2, 1.0, 0.35), init=(1.0, 0.1, 0.05))
    ll['_vis_range'] = (214.8, B_OPEN + 0.6)
    # daylight round the edges of the door and through the nail holes, until it opens
    blade = M.emit('crack_light', (1.0, 0.86, 0.62), 26.0, alpha=0.45)
    for i, (c, s) in enumerate((((0.535, DOOR_Y, FLOOR + 1.14), (0.012, 0.02, 2.2)), ((0.0, DOOR_Y, FLOOR + 2.245), (1.07, 0.02, 0.012)),
                                ((0.0, DOOR_Y, FLOOR + 0.035), (1.07, 0.02, 0.012)))):
        cr = geo.box(f'crack{i}', s, c, mat=blade)
        cr['_vis_range'] = (214.8, B_OPEN + 0.05)
        cr.visible_shadow = False       # v9 (G15): the real sun comes through the gaps into the dust - knives of light
    FX.key_emit(blade, 214.8, 238.4, lambda b: 14.0 + 16.0 * E.smooth(E.prog(b, B_OPEN - 0.45, B_OPEN)))
    hole = M.emit('nail_light', (1.0, 0.9, 0.7), 40.0)
    for i in range(26):
        sx = rnd.choice((-1, 1))
        geo.sphere(f'nail{i}', rnd.uniform(0.004, 0.009), (sx * 1.69, rnd.uniform(-1.5, 1.5), FLOOR + rnd.uniform(0.5, 2.4)), hole, 6, 4)['_vis_range'] = (214.8, B_OPEN + 1.0)
    # A narrow physical emitter at the real latch-side slit scatters inside the shed; it never lights the field.
    slit = geo.light('door_slit_sun', 'AREA', (0.535, DOOR_Y - 0.025, FLOOR + 1.14), geo.look_rot(SUN_DIR),
                     energy=0.0, color=(1.0, 0.87, 0.65), size=0.012)
    slit.data.shape = 'RECTANGLE'; slit.data.size_y = 2.05
    A.set_seg(slit.data, 'energy', 214.8, B_OPEN, lambda b: 16.0 * E.smooth(E.prog(b, 214.9, 215.1)) *
              (1 - E.smooth(E.prog(b, 216.1, 216.2))), init=0.0)
    geo.box('shed_dust', (3.2, 3.2, 2.5), (0, 0, FLOOR + 1.25), mat=M.volume('shed_dust', (1, 0.9, 0.75), 0.022, 0.7))
    # dust shaken off the frame by each slam
    for i, bs in enumerate((B_SHUT1, B_SHUT2)):
        FX.burst(f'slam_dust{i}', 70, (0, DOOR_Y + 0.1, FLOOR + 2.2), b=bs, life=2.6, speed=0.5, spread=1.0, direction=(0, 0.6, -1), gravity=1.2, drag=1.2,
                 size=0.012, mat=M.pbr('slam_dustm', (0.6, 0.5, 0.38), rough=1.0), seed=40 + i, box=(1.2, 0.1, 0.1))
    for ob in S.objs:
        if ob.type == 'MESH' and not ob.data.uv_layers and any(m in (timber, concrete) for m in ob.data.materials):
            _surface_uv(ob)


def _last_watcher(steel):
    # The last monitor is bolted to the fixed jamb, on the shed side of
    # the upper landing. It sees the passenger settle and looks after her.
    pos = Vector((1.04, DOOR_Y - 0.23, 0.38))
    mount = M.pbr('watcher_mount', (0.07, 0.09, 0.10), metal=0.72, rough=0.49,
                  noise_rough=0.12, noise_scale=20)
    geo.box('watcher_crosspiece', (0.60, 0.075, 0.075), (0.83, DOOR_Y - 0.12, pos.z + 0.10),
            mat=mount, bev=0.013, seg=2)
    geo.box('watcher_cleat', (0.075, 0.23, 0.31), (pos.x + 0.047, pos.y + 0.047, pos.z),
            mat=steel, bev=0.016, seg=2)
    normal = Vector((-1, 0, 0))
    def gaze(b, i):
        t = E.smooth(E.prog(b, 215.13, 215.99))
        a = math.radians(222.0 - 15.0 * t)
        return pos + Vector((2.5 * math.cos(a), 2.5 * math.sin(a), -0.38 + 0.10 * t))

    receivers = bpy.data.collections.new('last_watcher_hardware')
    for ob in P.security_cameras('last_watcher', [(pos, normal)], gaze, 213.2, 216.4,
                                 recv=receivers, lens=0.85):
        ob.scale = (0.46,) * 3
        # A narrow return from the slit picks up the ceramic outline and
        # articulated arm. It lights only this hardware, without haze.
        source = pos + Vector((-0.60, -0.28, 0.58))
        light = geo.light('watcher_jamb_return', 'AREA', tuple(source),
                          geo.look_rot(pos + Vector((-0.18, 0, -0.09)) - source),
                          energy=12, color=(0.85, 0.88, 0.81), size=0.34, size_y=0.16)
        light.light_linking.receiver_collection = receivers
        light.data.volume_factor = 0.0
        A.set_seg(light.data, 'energy', 216.2, 216.65,
                  lambda b: 12 * (1 - E.smooth(E.prog(b, 216.2, 216.65))), init=12)


def _hill(x, y):
    """rolling ground far out (flat near us)"""
    d = math.hypot(x - STAND.x, y - STAND.y)
    return (5.5 * math.sin(x / 170.0 + 1.0) * math.cos(y / 230.0) + 2.6 * math.sin(x / 61.0 + y / 97.0) + 4.0) * E.smooth(E.prog(d, 130.0, 420.0))


def _clear(x, y):
    """no wheat here: the shed, the trampled lane to where we stand, the spot the cube lands on (cells of 0.5 m).
    v7, with the collider solve: the lane is 1.0 m instead of 1.5 m, so its left edge is inside the body's reach and we
    brush the wheat aside as we walk, and the cube's spot is only its own footprint, so its landing throws the wheat
    about. (Wheat in the whole lane was tried: the stems then hide the cube in the 226-229 close-up, even from below
    the ears - previews/v7/s27c, s27d.)"""
    if abs(x) < 2.3 and -2.3 < y < 2.8:
        return True
    if COLLIDE:
        return (abs(x - 0.25) < 0.45 and 2.6 < y < STAND.y + 0.2 or math.hypot(x - STAND.x, y - STAND.y) < 0.8
                or math.hypot(x - CUBE_LAND.x, y - CUBE_LAND.y) < 0.5)
    if abs(x - 0.25) < 0.6 and 2.6 < y < STAND.y + 0.2:
        return True
    if math.hypot(x - STAND.x, y - STAND.y) < 1.0:
        return True
    return math.hypot(x - CUBE_LAND.x, y - CUBE_LAND.y) < 0.8


_WIND = {}


def _wind():
    """the solved wind field: grid layout and the two lean image sequences (see scripts/wind_to_exr.py)"""
    if not _WIND:
        info = json.load(open(os.path.join(WIND_DIR, 'wind.json'), encoding='utf-8'))
        imgs = {}
        for g in info['grids']:
            img = bpy.data.images.load(os.path.join(WIND_DIR, g, 'lean_0001.exr'), check_existing=True)
            img.source = 'SEQUENCE'
            img.colorspace_settings.name = 'Non-Color'
            imgs[g] = img
        _WIND.update(info=info, imgs=imgs)
        print('[wind]', WIND_DIR, 'sway', SWAY, flush=True)
    return _WIND['info'], _WIND['imgs']


def _wheat_nodes(name, src, density, scale):
    """stalks instanced on the emitter; every stalk leans with a gust field that travels down-wind: long fronts lying
    across the wind (the waves you see run over a field), a finer flutter on top, and a steady lean underneath."""
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links.new

    def math_(op, a=None, b=None, c=None):
        nd = N.new('ShaderNodeMath')
        nd.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                Lk(v, nd.inputs[i])
        return nd.outputs[0]
    gi = N.new('NodeGroupInput')
    go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces')
    dist.inputs['Density'].default_value = density
    ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = src
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    iop = N.new('GeometryNodeInstanceOnPoints')
    iop.inputs['Pick Instance'].default_value = True
    rv = N.new('FunctionNodeRandomValue')
    rv.data_type = 'FLOAT_VECTOR'
    rv.inputs['Min'].default_value = (0, 0, 0)
    rv.inputs['Max'].default_value = (0.06, 0.06, 6.283)
    rs = N.new('FunctionNodeRandomValue')
    rs.data_type = 'FLOAT'
    rs.inputs['Min'].default_value = 0.78 * scale
    rs.inputs['Max'].default_value = 1.18 * scale
    ri = N.new('FunctionNodeRandomValue')
    ri.data_type = 'INT'
    ri.inputs['Min'].default_value = 0
    ri.inputs['Max'].default_value = 3
    ri.inputs['Seed'].default_value = 7
    Lk(gi.outputs[0], dist.inputs['Mesh'])
    Lk(dist.outputs['Points'], iop.inputs['Points'])
    Lk(ci.outputs[0], iop.inputs['Instance'])
    Lk(rv.outputs['Value'], iop.inputs['Rotation'])
    Lk(rs.outputs['Value'], iop.inputs['Scale'])
    Lk(ri.outputs['Value'], iop.inputs['Instance Index'])
    # --- the wind (v6): solved in Houdini with the user's CFX Nwind on 27 666 Vellum guide stalks (sim/wind_v6), read back
    # here per frame as a lean field (tip displacement / height). Each stalk samples the near grid (0.25 m) close to us
    # and the far grid (1 m) further out, scaled by its own stiffness; SWAY adds a faint nod of its own.
    w = WIND.normalized()
    info, imgs = _wind()
    pos = N.new('GeometryNodeInputPosition')
    sp = N.new('ShaderNodeSeparateXYZ'); Lk(pos.outputs[0], sp.inputs[0])
    tm = N.new('GeometryNodeInputSceneTime')
    nfr = min(g['frames'] for g in info['grids'].values())
    fr = math_('MINIMUM', math_('MAXIMUM', math_('SUBTRACT', tm.outputs['Frame'], info['frame0'] - 1), 1.0), float(nfr))

    def sample(gname):
        g = info['grids'][gname]
        u = math_('DIVIDE', math_('ADD', math_('DIVIDE', math_('SUBTRACT', sp.outputs[0], g['x0']), g['spacing']), 0.5), g['nx'])
        v = math_('DIVIDE', math_('ADD', math_('DIVIDE', math_('SUBTRACT', sp.outputs[1], g['y0']), g['spacing']), 0.5), g['ny'])
        uv = N.new('ShaderNodeCombineXYZ'); Lk(u, uv.inputs[0]); Lk(v, uv.inputs[1])
        tx = N.new('GeometryNodeImageTexture'); tx.interpolation = 'Linear'; tx.extension = 'EXTEND'
        tx.inputs['Image'].default_value = imgs[gname]
        Lk(uv.outputs[0], tx.inputs['Vector']); Lk(fr, tx.inputs['Frame'])
        return tx.outputs['Color']
    cheb = math_('MAXIMUM', math_('ABSOLUTE', math_('SUBTRACT', sp.outputs[0], STAND.x)), math_('ABSOLUTE', math_('SUBTRACT', sp.outputs[1], STAND.y)))
    wn = N.new('ShaderNodeMapRange'); wn.interpolation_type = 'SMOOTHSTEP'
    wn.inputs['From Min'].default_value = 13.5; wn.inputs['From Max'].default_value = 15.5
    wn.inputs['To Min'].default_value = 1.0; wn.inputs['To Max'].default_value = 0.0
    Lk(cheb, wn.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'VECTOR'
    Lk(wn.outputs['Result'], mx.inputs['Factor']); Lk(sample('far'), mx.inputs[4]); Lk(sample('near'), mx.inputs[5])
    lean_v = mx.outputs[1]
    if 'fine' in info['grids']:               # v7: the 8 cm collider grid round the path wins inside its own rectangle
        g = info['grids']['fine']
        x1, y1 = g['x0'] + g['spacing'] * (g['nx'] - 1), g['y0'] + g['spacing'] * (g['ny'] - 1)
        inside = math_('MINIMUM', math_('MINIMUM', math_('SUBTRACT', sp.outputs[0], g['x0']), math_('SUBTRACT', x1, sp.outputs[0])),
                       math_('MINIMUM', math_('SUBTRACT', sp.outputs[1], g['y0']), math_('SUBTRACT', y1, sp.outputs[1])))
        wf = N.new('ShaderNodeMapRange'); wf.interpolation_type = 'SMOOTHSTEP'
        wf.inputs['From Min'].default_value = 0.0; wf.inputs['From Max'].default_value = 0.3
        Lk(inside, wf.inputs['Value'])
        mf = N.new('ShaderNodeMix'); mf.data_type = 'VECTOR'
        Lk(wf.outputs['Result'], mf.inputs['Factor']); Lk(lean_v, mf.inputs[4]); Lk(sample('fine'), mf.inputs[5])
        lean_v = mf.outputs[1]
    ls = N.new('ShaderNodeSeparateXYZ'); Lk(lean_v, ls.inputs[0])
    kk = N.new('FunctionNodeRandomValue'); kk.data_type = 'FLOAT'
    kk.inputs['Min'].default_value = 0.85; kk.inputs['Max'].default_value = 1.15; kk.inputs['Seed'].default_value = 11
    k_ = kk.outputs['Value']
    lx, ly = ls.outputs[0], ls.outputs[1]
    # The inherited PNG wind cache loses negative float displacements. Keep that wind elsewhere, but make the
    # cube's visible landing ring persist after contact instead of springing back upright in the close-up.
    dx, dy = math_('SUBTRACT', sp.outputs[0], CUBE_LAND.x), math_('SUBTRACT', sp.outputs[1], CUBE_LAND.y)
    radius = math_('SQRT', math_('ADD', math_('MULTIPLY', dx, dx), math_('MULTIPLY', dy, dy)))
    rim = N.new('ShaderNodeMapRange'); rim.interpolation_type = 'SMOOTHSTEP'
    rim.inputs['From Min'].default_value, rim.inputs['From Max'].default_value = 0.5, 1.2
    rim.inputs['To Min'].default_value, rim.inputs['To Max'].default_value = 1.0, 0.0
    Lk(radius, rim.inputs['Value'])
    land = N.new('ShaderNodeMapRange'); land.interpolation_type = 'SMOOTHSTEP'
    land.inputs['From Min'].default_value, land.inputs['From Max'].default_value = tb.fr(B_TOSS + 0.7), tb.fr(B_TOSS + 1.3)
    Lk(tm.outputs['Frame'], land.inputs['Value'])
    weight = math_('MULTIPLY', rim.outputs['Result'], land.outputs['Result'])
    radial_scale = math_('DIVIDE', 0.99, math_('MAXIMUM', radius, 0.001))
    lx = math_('ADD', math_('MULTIPLY', lx, math_('SUBTRACT', 1.0, weight)), math_('MULTIPLY', math_('MULTIPLY', dx, radial_scale), weight))
    ly = math_('ADD', math_('MULTIPLY', ly, math_('SUBTRACT', 1.0, weight)), math_('MULTIPLY', math_('MULTIPLY', dy, radial_scale), weight))
    if SWAY > 0:
        ph = N.new('FunctionNodeRandomValue'); ph.data_type = 'FLOAT'; ph.inputs['Seed'].default_value = 12
        fq = N.new('FunctionNodeRandomValue'); fq.data_type = 'FLOAT'; fq.inputs['Seed'].default_value = 13
        fq.inputs['Min'].default_value = 0.75; fq.inputs['Max'].default_value = 1.1
        mag = N.new('ShaderNodeVectorMath'); mag.operation = 'LENGTH'; Lk(mx.outputs[1], mag.inputs[0])
        osc = math_('SINE', math_('MULTIPLY', math_('ADD', math_('MULTIPLY', fq.outputs['Value'], tm.outputs['Seconds']), ph.outputs['Value']), 2 * math.pi))
        sw = math_('MULTIPLY', osc, math_('MULTIPLY_ADD', mag.outputs['Value'], SWAY * 6.0, SWAY * 0.4))
        lx = math_('MULTIPLY_ADD', sw, w.x, lx)
        ly = math_('MULTIPLY_ADD', sw, w.y, ly)
    # v7: the lean (tip displacement / height = sin of the tilt) becomes a true tilt about the axis across it. Stalks the
    # body or the cube push flat would otherwise stop at 57 degrees; cap at 82 so a trampled stalk still lies on the soil
    axis = N.new('ShaderNodeCombineXYZ')
    Lk(math_('MULTIPLY', ly, -1.0), axis.inputs[0])            # rotation about the axis across the lean = lean that way
    Lk(lx, axis.inputs[1])
    mag = math_('SQRT', math_('ADD', math_('MULTIPLY', lx, lx), math_('MULTIPLY', ly, ly)))
    tilt = math_('MULTIPLY', math_('ARCSINE', math_('MINIMUM', mag, math.sin(math.radians(82)))), k_)
    an = N.new('ShaderNodeVectorMath'); an.operation = 'NORMALIZE'; Lk(axis.outputs[0], an.inputs[0])
    aa = N.new('FunctionNodeAxisAngleToRotation')
    Lk(an.outputs[0], aa.inputs['Axis']); Lk(tilt, aa.inputs['Angle'])
    rot = N.new('GeometryNodeRotateInstances')
    Lk(iop.outputs[0], rot.inputs['Instances'])
    Lk(aa.outputs[0], rot.inputs['Rotation'])
    rot.inputs['Local Space'].default_value = False
    # each stalk turns about its OWN foot. Without this the pivot is the emitter's origin, and a stalk 30 m away that
    # leans 10 degrees is lifted or sunk by 5 m - this is what made the far wheat float in v3 and v4.
    Lk(pos.outputs[0], rot.inputs['Pivot Point'])
    Lk(rot.outputs[0], go.inputs[0])
    return ng


def _soil(S):
    """round 2 (H13: "there is no soil material"): tilled earth under the wheat - the CC0 furrow scan, metre-scaled, its
    height map pushed into a fine grid where we walk and where the cube lands; a plain disc of the same earth beyond"""
    soil = _surface_mat('field_soil', 'farm_furrows', tint=(0.74, 0.62, 0.5))
    far = geo.cyl('field_ground', 135, 0.2, 96, (STAND.x, STAND.y, FLOOR - 0.16), mat=soil)
    _surface_uv(far, tile=3.0)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=260, y_segments=260, size=9.0)
    me = bpy.data.meshes.new('field_soil_near')
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    near = geo.obj('field_soil_near', me, (STAND.x, 4.6, FLOOR - 0.045), mat=soil)
    _surface_uv(near, tile=3.0)
    tex = bpy.data.textures.new('soil_disp', 'IMAGE')
    tex.image = bpy.data.images.load(os.path.join(_ASSETS, 'cc0', 'polyhaven', 'farm_furrows', 'farm_furrows_disp_2k.jpg'), check_existing=True)
    tex.image.colorspace_settings.name = 'Non-Color'
    md = near.modifiers.new('furrows', 'DISPLACE')
    md.texture, md.texture_coords, md.uv_layer = tex, 'UV', 'SurfaceUV'
    md.strength, md.mid_level = 0.07, 0.6


def _straw(S, src):
    """round 2 (H13: "the wheat's collision is too simple"): what feet and a falling cube leave behind - stalks lying
    trodden along the lane and round the cube's spot (they jump when it lands and settle), a few leaning over the edge of
    the clearing, loose straw and clods on the earth"""
    rnd = random.Random(2713)
    stalks = [o.data for o in src.objects]
    lane_dir = math.atan2(1.0, 0.05)                           # the way we walked
    n = 0
    spots = []
    for _ in range(210):                                       # the lane (420 hid the soil completely)
        spots.append((0.25 + rnd.uniform(-0.62, 0.62), rnd.uniform(2.7, STAND.y + 0.5), lane_dir + rnd.gauss(0, 0.55), False))
    for _ in range(90):                                        # round where we stand
        a, d = rnd.uniform(0, 6.28), rnd.uniform(0.2, 1.15)
        spots.append((STAND.x + d * math.cos(a), STAND.y + d * math.sin(a), a + rnd.gauss(0, 0.6), False))
    for _ in range(150):                                       # round the cube: pushed outward
        a, d = rnd.uniform(0, 6.28), rnd.uniform(0.25, 1.05)
        spots.append((CUBE_LAND.x + d * math.cos(a), CUBE_LAND.y + d * math.sin(a), a + rnd.gauss(0, 0.35), True))
    b_land = B_TOSS + 0.7
    for x, y, yaw, near_cube in spots:
        if abs(x) < 2.3 and y < 2.8:
            continue
        lean = math.radians(rnd.uniform(74, 88)) if rnd.random() < 0.8 else math.radians(rnd.uniform(35, 65))
        ob = bpy.data.objects.new(f'straw{n}', rnd.choice(stalks))
        S.coll.objects.link(ob)
        S.objs.append(ob)
        ob.location = (x, y, FLOOR - 0.0 + rnd.uniform(0.0, 0.03))
        k = rnd.uniform(0.75, 1.15)
        ob.scale = (k, k, k)
        ob.rotation_mode = 'ZYX'                               # yaw about Z, then fall forward about Y
        ob.rotation_euler = (rnd.uniform(-0.2, 0.2), lean, yaw)
        d = math.hypot(x - CUBE_LAND.x, y - CUBE_LAND.y)
        if d < 1.6:                                            # the landing kicks them up; they flop back and rock
            amp = 0.5 * (1 - d / 1.6) * rnd.uniform(0.6, 1.3)
            t0 = b_land + 0.04 * d
            fr, dk = rnd.uniform(7.0, 10.0), rnd.uniform(2.2, 3.2)

            def rot(b, lean=lean, yaw=yaw, amp=amp, t0=t0, fr=fr, dk=dk, rx=ob.rotation_euler[0]):
                t = b - t0
                if t <= 0:
                    return (rx, lean, yaw)
                return (rx, lean - amp * math.exp(-dk * t) * abs(math.sin(fr * t * 0.5 + 0.6)) * min(1.0, t * 12), yaw + 0.3 * amp * math.sin(fr * t * 0.31) * math.exp(-dk * t))
            A.set_seg(ob, 'rotation_euler', t0 - 0.05, t0 + 2.5, rot, init=tuple(ob.rotation_euler))
        n += 1
    from mathutils import Matrix as _Mx
    bm = bmesh.new()
    for count, r0, r1, sub in ((5200, 0.003, 0.008, 1), (1300, 0.009, 0.024, 1), (240, 0.028, 0.065, 2)):      # grit, clods, lumps
        for i in range(count):
            x, y = rnd.uniform(-1.6, 2.6), rnd.uniform(2.6, 8.4)
            rad = rnd.uniform(r0, r1)
            mtx = (_Mx.Translation((x, y, FLOOR + rad * 0.35)) @ _Mx.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ _Mx.Rotation(rnd.uniform(0, 3.1), 4, 'X')
                   @ _Mx.Diagonal((rad, rad * rnd.uniform(0.6, 1.1), rad * rnd.uniform(0.45, 0.8), 1)))
            bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=mtx)
    for v in bm.verts:                                         # broken, not round
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.0018
    me = bpy.data.meshes.new('soil_grit')
    bm.to_mesh(me)
    bm.free()
    grit_m = M.pbr('soil_clod', (0.105, 0.072, 0.045), rough=0.95, noise_color=0.5, noise_scale=40.0)
    gobj = geo.obj('soil_grit', me, mat=grit_m)
    print(f'[s27] straw {n}', flush=True)


def _field(S):
    # the emission stands in for the light that shines THROUGH wheat: we walk toward a low sun, and without it every
    # stalk between us and the sun would be a black silhouette
    gold = _wheat_mat()           # v10 (G9): v5-v9 'wheat' had emission standing in for the light through the stalks
    _soil(S)
    src = bpy.data.collections.new('wheat_src')
    for v in range(4):
        me = _stalk_mesh(f'stalk{v}', 1.0, v)
        me.materials.append(gold)
        ob = bpy.data.objects.new(f'stalk{v}', me)
        src.objects.link(ob)
        ob.shape_key_add(name='basis')
        sk = ob.shape_key_add(name='sway')
        for i, vtx in enumerate(me.vertices):
            z = max(0.0, vtx.co.z)
            sk.data[i].co = vtx.co + Vector((0.16 * z * z, 0.08 * z * z, -0.02 * z * z))
        sk.value = 0.3 + 0.1 * v          # v6: a fixed natural curve; the motion comes from the solved wind
    # three rings of real stalks, thinning with distance; beyond them the canopy (see _far) carries the field
    # v10 (G9): denser (34/15/6 per m2 in v9) - a real field closes up into a mass of ears and awns
    # round 2 (H11: "more wheat far out, endless - LOD with falling density is fine"): two more rings of real stalks, sparser
    # and a little larger, carry the texture of ears out to 130 m (where the ground starts to roll) before the canopy alone
    for tag, r0, r1, cell, density, k_sc in (('a', 0.0, 14.0, 0.5, 55.0, 1.0), ('b', 14.0, 28.0, 1.5, 24.0, 1.0), ('c', 28.0, 50.0, 3.0, 9.0, 1.0),
                                             ('d', 50.0, 88.0, 5.0, 3.6, 1.25), ('e', 88.0, 130.0, 8.0, 1.5, 1.5)):
        bm = bmesh.new()
        n = int(2 * r1 / cell)
        bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=r1)
        for v_ in bm.verts:
            v_.co.x += STAND.x
            v_.co.y += STAND.y
        rm = []
        for f in bm.faces:
            c = f.calc_center_median()
            d = math.hypot(c.x - STAND.x, c.y - STAND.y)
            if d < r0 or d >= r1 or _clear(c.x, c.y):
                rm.append(f)
        bmesh.ops.delete(bm, geom=rm, context='FACES')
        me = bpy.data.meshes.new(f'field_{tag}')
        bm.to_mesh(me)
        bm.free()
        em = geo.obj(f'field_{tag}', me, (0, 0, FLOOR - 0.02))
        md = em.modifiers.new('wheat', 'NODES')
        md.node_group = _wheat_nodes(f'wheat_gn_{tag}', src, density, k_sc)
    _straw(S, src)


def _canopy_mat():
    """the field from 40 m to the horizon: the colour of the tops of the wheat, bands of lighter gold that travel
    down-wind (the same wind as the stalks), and air - everything pales toward the horizon."""
    name = 'wheat_canopy'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new

    def math_(op, a=None, b=None, c=None):
        nd = N.new('ShaderNodeMath')
        nd.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                Lk(v, nd.inputs[i])
        return nd.outputs[0]
    w = WIND.normalized()
    tc = N.new('ShaderNodeTexCoord')
    T_ = FX._time_node(nt)                                          # beats; 0.6 s per beat
    du = N.new('ShaderNodeVectorMath'); du.operation = 'DOT_PRODUCT'; du.inputs[1].default_value = (w.x, w.y, 0.0)
    dv = N.new('ShaderNodeVectorMath'); dv.operation = 'DOT_PRODUCT'; dv.inputs[1].default_value = (-w.y, w.x, 0.0)
    Lk(tc.outputs['Object'], du.inputs[0]); Lk(tc.outputs['Object'], dv.inputs[0])
    # v6: the bands move at the solved wind's 3.15 m/s (1.9 m per beat), and out to 50 m they ARE the solved field (the
    # far grid's lean), so the real stalks and the canopy share one wind
    u1 = math_('MULTIPLY', math_('SUBTRACT', du.outputs['Value'], math_('MULTIPLY', T_, 1.9)), 0.05)
    c1 = N.new('ShaderNodeCombineXYZ'); Lk(u1, c1.inputs[0]); Lk(math_('MULTIPLY', dv.outputs['Value'], 0.017), c1.inputs[1])
    n1 = N.new('ShaderNodeTexNoise'); n1.noise_dimensions = '4D'; n1.inputs['Scale'].default_value = 1.0; n1.inputs['Detail'].default_value = 1.5
    Lk(c1.outputs[0], n1.inputs['Vector']); Lk(math_('MULTIPLY', T_, 0.03), n1.inputs['W'])
    gust_p = math_('MINIMUM', math_('MULTIPLY', math_('MAXIMUM', math_('SUBTRACT', n1.outputs[0], 0.45), 0.0), 3.0), 1.0)
    info, imgs = _wind()
    g = info['grids']['far']
    sxyz = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], sxyz.inputs[0])
    uu = math_('DIVIDE', math_('ADD', math_('DIVIDE', math_('SUBTRACT', sxyz.outputs[0], g['x0']), g['spacing']), 0.5), g['nx'])
    vv = math_('DIVIDE', math_('ADD', math_('DIVIDE', math_('SUBTRACT', sxyz.outputs[1], g['y0']), g['spacing']), 0.5), g['ny'])
    uvn = N.new('ShaderNodeCombineXYZ'); Lk(uu, uvn.inputs[0]); Lk(vv, uvn.inputs[1])
    tx = N.new('ShaderNodeTexImage'); tx.image = imgs['far']; tx.interpolation = 'Linear'; tx.extension = 'EXTEND'
    # ImageUser clamps to [0, duration] before adding the file offset.
    # Index zero is the first cached EXR, held through the shutter preroll.
    tx.image_user.frame_start = info['frame0'] + 1
    tx.image_user.frame_duration = g['frames'] - 1
    tx.image_user.frame_offset = 1
    tx.image_user.use_auto_refresh = True
    Lk(uvn.outputs[0], tx.inputs['Vector'])
    sc = N.new('ShaderNodeSeparateXYZ'); Lk(tx.outputs['Color'], sc.inputs[0])
    lxy = N.new('ShaderNodeCombineXYZ'); Lk(sc.outputs[0], lxy.inputs[0]); Lk(sc.outputs[1], lxy.inputs[1])
    lm = N.new('ShaderNodeVectorMath'); lm.operation = 'LENGTH'; Lk(lxy.outputs[0], lm.inputs[0])
    gust_s = math_('MINIMUM', math_('MAXIMUM', math_('DIVIDE', math_('SUBTRACT', lm.outputs['Value'], 0.05), 0.11), 0.0), 1.0)   # |lean| 0.05..0.16
    chs = math_('MAXIMUM', math_('ABSOLUTE', math_('SUBTRACT', sxyz.outputs[0], STAND.x)), math_('ABSOLUTE', math_('SUBTRACT', sxyz.outputs[1], STAND.y)))
    ws = N.new('ShaderNodeMapRange'); ws.interpolation_type = 'SMOOTHSTEP'
    ws.inputs['From Min'].default_value = 44.0; ws.inputs['From Max'].default_value = 51.0
    Lk(chs, ws.inputs['Value'])
    gust = math_('ADD', math_('MULTIPLY', gust_s, math_('SUBTRACT', 1.0, ws.outputs['Result'])), math_('MULTIPLY', gust_p, ws.outputs['Result']))
    n0 = N.new('ShaderNodeTexNoise'); n0.inputs['Scale'].default_value = 0.012; n0.inputs['Detail'].default_value = 6.0
    Lk(tc.outputs['Object'], n0.inputs['Vector'])
    n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 1.6; n3.inputs['Detail'].default_value = 3.0
    Lk(tc.outputs['Object'], n3.inputs['Vector'])
    n4 = N.new('ShaderNodeTexNoise'); n4.inputs['Scale'].default_value = 9.0; n4.inputs['Detail'].default_value = 2.0
    Lk(tc.outputs['Object'], n4.inputs['Vector'])
    tone = math_('ADD', math_('ADD', math_('MULTIPLY', n0.outputs[0], 0.55), math_('MULTIPLY', math_('SUBTRACT', n4.outputs[0], 0.5), 0.3)),
                 math_('ADD', math_('MULTIPLY', gust, 0.34), math_('MULTIPLY', n3.outputs[0], 0.12)))
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'
    col.inputs[6].default_value = (0.5, 0.31, 0.09, 1)
    col.inputs[7].default_value = (0.95, 0.68, 0.27, 1)
    Lk(tone, col.inputs['Factor'])
    # Parallel working lanes: a pair of narrow ruts every 24 metres, 12 degrees from the way out.
    ta = math.radians(-12.0)
    tq = N.new('ShaderNodeVectorMath'); tq.operation = 'DOT_PRODUCT'
    tq.inputs[1].default_value = (math.cos(ta), math.sin(ta), 0.0)
    Lk(tc.outputs['Object'], tq.inputs[0])
    tf = math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('DIVIDE', tq.outputs['Value'], 24.0)), 0.5)), 24.0)
    tracks = N.new('ShaderNodeMapRange'); tracks.interpolation_type = 'SMOOTHSTEP'
    tracks.inputs['From Min'].default_value, tracks.inputs['From Max'].default_value = 0.14, 0.36
    tracks.inputs['To Min'].default_value, tracks.inputs['To Max'].default_value = 1.0, 0.0
    Lk(math_('ABSOLUTE', math_('SUBTRACT', tf, 0.9)), tracks.inputs['Value'])
    tram = N.new('ShaderNodeMix'); tram.data_type = 'RGBA'
    Lk(math_('MULTIPLY', tracks.outputs['Result'], 0.6), tram.inputs['Factor'])
    Lk(col.outputs[2], tram.inputs[6]); tram.inputs[7].default_value = (0.2, 0.135, 0.055, 1)
    # Reuse the archived ending's cloud scale and wind speed without any logo, cover or iris mask.
    c2 = N.new('ShaderNodeCombineXYZ')
    Lk(math_('MULTIPLY', math_('SUBTRACT', du.outputs['Value'], math_('MULTIPLY', T_, 3.2)), 0.0042), c2.inputs[0])
    Lk(math_('MULTIPLY', dv.outputs['Value'], 0.0042), c2.inputs[1])
    cn = N.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 1.0; cn.inputs['Detail'].default_value = 2.5
    Lk(c2.outputs[0], cn.inputs['Vector'])
    cs = N.new('ShaderNodeMapRange'); cs.interpolation_type = 'SMOOTHSTEP'
    cs.inputs['From Min'].default_value, cs.inputs['From Max'].default_value = 0.52, 0.66
    cs.inputs['To Min'].default_value, cs.inputs['To Max'].default_value = 1.0, 0.68
    Lk(cn.outputs[0], cs.inputs['Value'])
    shade = N.new('ShaderNodeMix'); shade.data_type = 'RGBA'; shade.blend_type = 'MULTIPLY'
    shade.inputs['Factor'].default_value = 1.0
    Lk(tram.outputs[2], shade.inputs[6]); Lk(cs.outputs['Result'], shade.inputs[7])
    # A bounded golden aerial mix keeps distant wheat gold instead of forming a white horizon strip.
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    Lk(tc.outputs['Object'], ln.inputs[0])
    air = math_('MINIMUM', math_('MULTIPLY', math_('SUBTRACT', 1.0, math_('EXPONENT', math_('MULTIPLY', ln.outputs['Value'], -1.0 / 900.0))), 0.42), 0.30)
    hz = N.new('ShaderNodeMix'); hz.data_type = 'RGBA'
    Lk(air, hz.inputs['Factor'])
    Lk(shade.outputs[2], hz.inputs[6])
    hz.inputs[7].default_value = HAZE + (1,)
    # Unlike the upright ears, this proxy has one upward normal and receives the full sun across its entire area.
    # Compensate its projected reflectance so the flat proxy does not become a pale strip behind the real stalks.
    canopy = N.new('ShaderNodeMix'); canopy.data_type = 'RGBA'; canopy.blend_type = 'MULTIPLY'
    canopy.inputs['Factor'].default_value = 1.0
    Lk(hz.outputs[2], canopy.inputs[6]); canopy.inputs[7].default_value = (0.40, 0.40, 0.40, 1.0)
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(canopy.outputs[2], p.inputs['Base Color'])
    # v10 (G9): no sheen and little specular - at the grazing angles of a far field under a high sun they turned it white
    p.inputs['Roughness'].default_value = 0.85
    p.inputs['Specular IOR Level'].default_value = 0.15
    Lk(canopy.outputs[2], p.inputs['Emission Color'])
    Lk(math_('ADD', math_('MULTIPLY', air, 0.15), _toward_sun(nt, 0.36) if SUN_LAMP else 0.0), p.inputs['Emission Strength'])
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


HAZE = (0.67, 0.54, 0.32)


def _ph_tree(name):
    """Scanned LOD1, preserving its UVs; explicit thin green leaves and true alpha holes in EEVEE."""
    path = os.path.join(_ASSETS, 'cc0', 'polyhaven', name, f'{name}_2k.blend')
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [f'{name}_LOD1']
    ob = next(o for o in dst.objects if o is not None)
    base = os.path.dirname(path)
    for m in ob.data.materials:
        nt = m.node_tree
        for nd in nt.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and nd.image.filepath.startswith('//'):
                nd.image.filepath = os.path.join(base, nd.image.filepath[2:])
        if m.name.endswith('_leaves'):
            N, Lk = nt.nodes, nt.links.new
            group = N['island_tree_leaves']
            diffuse, rough, normal, alpha = [group.inputs[k].links[0].from_socket for k in ('Diffuse', 'Rough', 'Normal', 'Alpha')]
            diffuse.node.image.colorspace_settings.name = 'sRGB'
            for socket in (rough, normal, alpha):
                socket.node.image.colorspace_settings.name = 'Non-Color'
            p = N.new('ShaderNodeBsdfPrincipled')
            Lk(diffuse, p.inputs['Base Color']); Lk(rough, p.inputs['Roughness'])
            p.inputs['Specular IOR Level'].default_value = 0.25
            nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.55
            Lk(normal, nm.inputs['Color']); Lk(nm.outputs['Normal'], p.inputs['Normal'])
            thin = N.new('ShaderNodeBsdfTranslucent')
            Lk(diffuse, thin.inputs['Color']); Lk(nm.outputs['Normal'], thin.inputs['Normal'])
            leaf = N.new('ShaderNodeMixShader'); leaf.inputs[0].default_value = 0.38
            Lk(p.outputs[0], leaf.inputs[1]); Lk(thin.outputs[0], leaf.inputs[2])
            clear = N.new('ShaderNodeBsdfTransparent')
            cut = N.new('ShaderNodeMixShader')
            Lk(alpha, cut.inputs[0]); Lk(clear.outputs[0], cut.inputs[1]); Lk(leaf.outputs[0], cut.inputs[2])
            out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
            Lk(cut.outputs[0], out.inputs['Surface'])
            N.remove(group)
            m.surface_render_method = 'DITHERED'
            m.use_backface_culling = False

    def build():
        geo.link(ob)
        ob.location, ob.rotation_euler = (0, 0, 0), (0, 0, 0)
    return P.proto(f'ph_{name}', build)


def _far(S):
    """everything past the real stalks: the canopy out to the horizon over gently rolling ground; v10 (G9) a few rows of
    real (scanned) trees as windbreaks far out and some lone ones nearer - v9's lumps of spheres, farmhouse boxes, poles
    and painted ridge are gone, the horizon stays open and flat as in the game's ending"""
    rnd = random.Random(2777)
    bm = bmesh.new()
    seg, nr = 144, 40
    rings = []
    for i in range(nr + 1):
        r = 40.0 * (1450.0 / 40.0) ** (i / nr)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            x, y = STAND.x + r * math.cos(a), STAND.y + r * math.sin(a)
            row.append(bm.verts.new((x, y, FLOOR + 0.9 + _hill(x, y))))
        rings.append(row)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((r0[j], r1[j], r1[k], r0[k]))          # counter-clockwise from above: normals up
    me = bpy.data.meshes.new('canopy')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    geo.obj('canopy', me, mat=_canopy_mat())
    if M.ART:
        # v13 (P11, the user: "far off in the wheat a Combine train goes by"): 430 m out, left of where the word forms, a long
        # dark razor-nosed train slides along the horizon the whole time we are outside - small, hazed, never in the middle
        tm = M.pbr('razor_train', (0.16, 0.2, 0.25), rough=0.6, metal=0.3)      # paled by 430 m of air - a pure black bar drew the eye
        tr = geo.empty('razor_train', (0, 0, 0))
        y_t = STAND.y + 430.0
        geo.box('razor_loco', (26.0, 3.4, 4.8), (0, 0, 2.4), mat=tm, parent=tr)
        nose = geo.box('razor_nose', (13.0, 3.4, 4.8), (17.0, 0, 1.6), (0, math.radians(14), 0), tm, parent=tr)
        nose.scale = (1, 1, 0.55)
        geo.box('razor_fin', (9.0, 0.5, 2.2), (-4.0, 0, 5.6), (0, math.radians(-8), 0), tm, parent=tr)
        for c_ in range(9):
            geo.box(f'razor_car{c_}', (19.0, 3.2, 4.2), (-25.0 - c_ * 20.5, 0, 2.1), mat=tm, parent=tr)
        geo.box('razor_lamp', (0.3, 1.6, 0.25), (23.3, 0, 2.0), mat=M.emit('razor_lamp', (0.45, 0.8, 1.0), 6.0), parent=tr)
        A.set_seg(tr, 'location', 214.8, 238.4, lambda b: (STAND.x - 210.0 + 13.0 * (b - 214.8), y_t, FLOOR + 1.0 + _hill(STAND.x - 210.0 + 13.0 * (b - 214.8), y_t)))
    names = [n for n in ('island_tree_01', 'island_tree_02', 'island_tree_03') if os.path.isfile(os.path.join(_ASSETS, 'cc0', 'polyhaven', n, f'{n}_2k.blend'))]
    if not names:
        return
    protos = [_ph_tree(n) for n in names]
    # The game leaves a broad open horizon. Six isolated trees replace the dense four windbreak rows.
    for n, (az, d, sc) in enumerate(((34, 310, 2.0), (106, 390, 2.1), (153, 265, 1.9),
                                      (-52, 340, 2.0), (-126, 415, 2.1), (-172, 290, 1.8))):
        a = math.radians(az)
        x, y = STAND.x + d * math.cos(a), STAND.y + d * math.sin(a)
        P.instance(f'lone_tree{n}', protos[n % len(protos)], (x, y, FLOOR + 0.6 + _hill(x, y)), (0, 0, rnd.uniform(0, 6.28)), scale=sc)


def _field_rest(S):
    # the sun is low in front of us as we walk out; a broad sky fill; a little gold in the air
    # v10 (G9): sun and sky light come from the world (world.sky_world); only a faint, neutral aerial haze stays
    if SUN_LAMP:
        sun = geo.light('sun', 'SUN', (0, 0, 20), geo.look_rot(SUN_DIR), energy=float(os.environ.get('WYG_SUN_E', '5.0')), color=(1.0, 0.9, 0.76), size=0.8)
        sun.data.volume_factor = 0.15
    elif not os.path.isfile(SKY2_HDRI):
        geo.light('sun', 'SUN', (0, 0, 20), geo.look_rot(SUN_DIR), energy=6.5, color=(1.0, 0.78, 0.5), size=1.0)
        geo.light('sky_fill', 'AREA', (0, 20, 60), (0, 0, 0), energy=90000, color=(0.55, 0.7, 1.0), size=200, shadow=False)
    geo.box('field_haze', (220, 220, 30), (0, 30, 12), mat=M.volume('haze_air', (0.94, 0.89, 0.77), 0.00035, 0.6))


def _cam(S):
    """first person, eye height, on a steadicam: wait in the dark, walk out through the door into the sun, the door
    shuts behind us, one slow turn to look back, the cube, down to it, and up to the sky. No shake, no crane."""
    k = S.key
    cube = CUBE_LAND + Vector((0, 0, 0.12))
    k(216.3, (0.0, -0.5, 0.05), (0, 6, 0.25), lens=24, fstop=2.8, focus=2.3)
    k(217.2, (0.0, 0.6, 0.05), (0.1, 10, 0.3), lens=24, fstop=2.8, focus=6.0)
    k(218.2, (0.06, 2.9, 0.06), (0.4, 14, 0.5), lens=24, fstop=2.4, focus=9.0)
    k(219.3, (0.26, 5.3, 0.08), (1.2, 20, 0.9), lens=24, fstop=2.4, focus=10.0)
    k(220.3, (0.37, 6.1, 0.08), (3.4, 20, 1.5), lens=24, fstop=2.4, focus=10.0)        # the door has just shut behind us

    def gaze(p, d):
        return tuple(Vector(p) + Vector(d).normalized() * 30.0)
    p = (0.42, 6.35, 0.08)
    k(221.0, p, gaze(p, (0.86, 0.5, 0.05)), lens=24, fstop=2.4, focus=10.0)
    p = (0.44, 6.47, 0.08)
    k(221.7, p, gaze(p, (0.93, -0.36, 0.02)), lens=25, fstop=2.4, focus=9.0)
    p = (0.43, 6.5, 0.08)
    k(222.4, p, gaze(p, (0.36, -0.93, -0.03)), lens=26, fstop=2.4, focus=7.0)
    k(223.0, (0.42, 6.5, 0.07), (0.25, DOOR_Y, -0.25), lens=28, fstop=2.4, focus=5.0)   # facing the shed as the door opens again
    k(224.2, (0.42, 6.52, 0.04), (0.6, 3.4, -0.95), lens=30, fstop=2.4, focus=3.2)       # the cube lands in front of us
    k(226.0, (0.5, 6.45, -0.25), tuple(cube + Vector((-0.08, -0.2, 0.05))), lens=30, fstop=2.2, focus=2.5)
    k(229.0, (0.56, 6.4, -0.36), tuple(cube + Vector((-0.08, -0.15, 0.05))), lens=32, fstop=2.2, focus=2.45)
    # and up: the shed, the roof, the sky
    k(230.6, (0.56, 6.3, -0.32), (0.3, DOOR_Y, 0.9), lens=38, fstop=2.8, focus=4.8)
    k(232.4, (0.55, 6.3, -0.22), (-2.5, -30.0, 21.0), lens=30, fstop=4.0, focus=30.0)
    k(238.4, (0.55, 6.32, -0.18), (-3.2, -30.0, 25.0), lens=30, fstop=4.0, focus=30.0, stop=True)


def _life(S):
    """the outside is alive: birds startled out of the wheat when the door opens, a crow that leaves the roof when it
    slams, chaff in the low sun. Inside, in the dark, Rattmann's last drawing."""
    rnd = random.Random(27)
    fd = DD.place('field', (1.12, DOOR_Y - 0.06, 0.12), geo.axes_rot((1, 0, 0), (0, 0, 1)), 0.5, b=214.9, dur=1.1, color=DD.YELLOW, glow=2.2,
                  density=1.8, vis=(214.8, 218.5))
    A.set_seg(fd, '["glow"]', B_OPEN - 0.1, 218.5, lambda b: 2.2 * (1 - 0.95 * E.smooth(E.prog(b, B_OPEN - 0.02, B_OPEN + 0.25))), init=2.2)
    DD.place('heart', (-1.15, DOOR_Y - 0.06, 0.3), geo.axes_rot((1, 0, 0.1), (-0.1, 0, 1)), 0.2, b=0.0, dur=0.0, color=DD.PINK, glow=1.6,
             vis=(214.8, 218.5))
    wind = Vector((WIND.x, WIND.y, 0.0))
    for i in range(30):
        p0 = Vector((rnd.uniform(-10, 12), rnd.uniform(10, 34), FLOOR + 0.9))
        t0 = B_OPEN + 0.3 + rnd.uniform(0.0, 0.9)
        v = wind * rnd.uniform(4.5, 7.5) + Vector((rnd.uniform(-1.5, 1.5), rnd.uniform(-1, 2), rnd.uniform(2.6, 4.6)))
        ph = rnd.uniform(0, 1)
        yaw = math.atan2(-v.x, v.y)
        ob = _bird_model(f'bird_{i}', 0.5 + 0.08 * (i % 3), t0, t0 + 9.0, phase=ph)

        def loc(b, p0=p0, v=v, t0=t0, ph=ph):
            t = max(0.0, b - t0)
            return tuple(p0 + v * (t * (0.35 + 0.65 * E.smooth(min(1.0, t / 1.5)))) + Vector((0, 0, 0.25 * math.sin(2 * math.pi * (b * 3 + ph)) * min(1.0, t))))
        A.set_seg(ob, 'location', t0 - 0.05, t0 + 9.0, loc, init=tuple(p0))
        A.set_seg(ob, 'rotation_euler', t0, t0 + 9.0, lambda b, yaw=yaw, ph=ph: (0.25, 0.3 * math.sin(2 * math.pi * (b * 0.5 + ph)), yaw))
    # the crow on the roof: it is there when we turn round, and leaves when the door shuts for good
    c0 = Vector((0.9, 1.55, FLOOR + 2.93))
    ts = B_SHUT2 + 0.05
    cv = Vector((2.6, 1.6, 2.2))
    perched = _bird_model('crow_perched', 0.9, 216.0, ts - 0.001, flying=False)
    perched.location = c0; perched.rotation_euler.z = math.atan2(-cv.x, cv.y)
    crow = _bird_model('crow', 0.9, ts, ts + 9.0)
    A.set_seg(crow, 'location', 214.8, 238.4, lambda b: tuple(c0 if b < ts else c0 + cv * ((b - ts) * (0.4 + 0.6 * E.smooth(min(1.0, (b - ts) / 1.2))))
                                                              + Vector((0, 0, 0.2 * math.sin(2 * math.pi * b * 2.5)))), init=tuple(c0))
    crow.rotation_euler = (0.2, 0, math.atan2(-cv.x, cv.y))
    chaff = M.pbr('chaff_sunlit', (0.72, 0.5, 0.22), rough=0.8, sheen=0.3)
    FX.dust('chaff', (40, 44, 7), 1450, (2.0, 14.0, 1.6), radius=0.006, drift=(0.45, 0.3, 0.01), swirl=0.5, seed=13,
            mat=chaff, vis=(B_OPEN, 238.4))
    FX.dust('chaff_near', (14, 20, 4), 160, (0.0, 8.0, 0.4), radius=0.014, drift=(0.55, 0.3, 0.06), swirl=0.7, seed=14,
            mat=chaff, vis=(B_OPEN, 238.4))
    # the cube: sunlight on it, a soft return from the bright field (v10 G12: no smoke - the user found it meaningless)
    fill = geo.light('cube_fill', 'AREA', tuple(CUBE_LAND + Vector((0.6, 2.6, 1.3))), geo.look_rot(Vector((-0.6, -2.6, -1.1))), energy=0.0,
                     color=(1.0, 0.86, 0.66), size=2.2, shadow=False)
    A.set_seg(fill.data, 'energy', B_TOSS + 0.6, 238.4, lambda b: 45 * E.smooth(E.prog(b, B_TOSS + 0.9, B_TOSS + 2.2)), init=0.0)
