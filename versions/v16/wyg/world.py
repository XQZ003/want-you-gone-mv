"""Render settings, world, compositor (bloom + lens dispersion)."""
import math
import bpy
from . import tb


def reset_scene():
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.actions, bpy.data.node_groups, bpy.data.images, bpy.data.worlds):
        for x in list(coll):
            try:
                coll.remove(x)
            except Exception:
                pass


def setup(res=(1920, 1080), pct=100, samples=32, mblur=True, mblur_steps=1, look='AgX - Medium High Contrast',
          exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = pct
    sc.render.fps = tb.FPS
    sc.frame_start = 0
    sc.frame_end = tb.N_FRAMES - 1
    ee = sc.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = True
    try:
        ee.ray_tracing_method = 'SCREEN'
        ee.ray_tracing_options.resolution_scale = '2'
        ee.ray_tracing_options.use_denoise = True
    except Exception as e:
        print('raytrace opts', e)
    ee.use_fast_gi = True
    ee.fast_gi_method = 'GLOBAL_ILLUMINATION'
    ee.volumetric_tile_size = '8'
    ee.volumetric_samples = 64
    ee.use_volumetric_shadows = True
    ee.volumetric_end = 400
    ee.use_shadows = True
    try:
        ee.shadow_pool_size = '2048'      # v7 4K: up to 7893 / 4096 pages at '1024' (missing sconce shadows in S09); 2048 MB = 8192 pages
    except Exception as e:
        print('shadow pool', e)
    import os as _os_sh
    if _os_sh.environ.get('WYG_SHADOW_SCALE'):    # v16 4K master: the shadow pool (already at its 2048 MB / 8192-page
        # maximum) overflowed in four 4K chunks (up to 13425 pages wanted), dropping shadows and lifting those frames;
        # a lower resolution scale there keeps the 4K shadows as fine as the approved 1080p review's and within the pool
        ee.shadow_resolution_scale = float(_os_sh.environ['WYG_SHADOW_SCALE'])
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    px = res[1] * pct / 100.0 / 1080.0         # v7: pixel-sized limits scale with the frame (the 4K master)
    ee.bokeh_max_size = 60 * px
    ee.use_overscan = True
    ee.overscan_size = 3.0
    sc.render.use_motion_blur = mblur
    sc.render.motion_blur_shutter = 0.5
    ee.motion_blur_steps = mblur_steps
    ee.motion_blur_max = int(round(48 * px))
    sc.render.film_transparent = False
    sc.render.filter_size = 1.2
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    try:
        vs.look = look
    except Exception as e:
        print('look', e)
    vs.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    import os as _os
    if _os.environ.get('WYG_EXR'):               # round 2 (G32): scene-linear frames for the HDR trial
        sc.render.image_settings.file_format = 'OPEN_EXR'
        sc.render.image_settings.color_depth = '16'
        sc.render.image_settings.exr_codec = 'ZIP'
    if _os.environ.get('WYG_ENGINE') == 'CYCLES':  # round 2 (G22): the same scene through Cycles, for comparison stills
        sc.render.engine = 'CYCLES'
        cy = sc.cycles
        cy.samples = int(_os.environ.get('WYG_CYCLES_SAMPLES', '160'))
        cy.use_denoising = True
        cy.device = 'GPU'
        try:
            pr = bpy.context.preferences.addons['cycles'].preferences
            pr.compute_device_type = 'OPTIX'
            pr.get_devices()
            for dv in pr.devices:
                dv.use = dv.type in ('OPTIX', 'CUDA')
        except Exception as e:
            print('cycles device', e)
    # world: near-black studio void
    w = bpy.data.worlds.new('World')
    sc.world = w
    nt = w.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.0035, 0.0038, 0.0045, 1)
    bg.inputs['Strength'].default_value = 1.0
    return sc


# v7 (G14): per-frame quality. Fast moves get 3 motion-blur steps (one step draws a straight smear; the coaster's helix
# and the spinning debris curve within a frame); glass and mirror sections trace reflections at full resolution.
FAST = ((40.0, 48.2), (55.2, 57.0), (96.8, 101.4), (116.2, 119.4), (135.0, 137.2), (163.5, 165.0), (177.0, 195.2),
        (199.6, 201.8))
# coaster; v9: the dive under the flap board; v8/v9: ring shaft (v9: the hyperspace run, to its exit); v9: the portal
# under the countdown and the fall after it; v8: the lift's drop; v9: out between the robots; DISASTER, funnel + v8 moon launch; v8 moon dive.
# v9 (G3, the user: "add motion blur to the very fast flights, e.g. this fall"): v7/v8 already blurred these, but with
# a 180-degree shutter and the blur capped at 48 px it read as sharp. Fast sections now get a 360-degree shutter and a
# 160 px cap (at 1080p; scaled with the resolution).
FAST_SHUTTER, FAST_MAX = 1.0, 160
REFLECT = ((130.8, 138.0), (151.6, 164.6), (193.0, 215.6))   # glass elevator; mirror floor; cores, glass tube
_RT_OK = [True]


def frame_quality(sc, f):
    b = tb.bt(f)
    ee = sc.eevee
    fast = any(b0 <= b <= b1 for b0, b1 in FAST)
    ee.motion_blur_steps = 3 if fast else 1
    px = sc.render.resolution_x * sc.render.resolution_percentage / 100.0 / 1920.0
    sc.render.motion_blur_shutter = FAST_SHUTTER if fast else 0.5
    ee.motion_blur_max = int(round((FAST_MAX if fast else 48) * px))
    if _RT_OK[0]:
        try:
            ee.ray_tracing_options.resolution_scale = '1' if any(b0 <= b <= b1 for b0, b1 in REFLECT) else '2'
        except Exception as e:
            print('raytrace res', e)
            _RT_OK[0] = False


def sky_world(hdri, rot_z, on, off, strength=1.0, clamp=None, turn=None, basis=None):
    """v10 (G9, the user: "the last scene far more realistic - the lighting is not real"): for the surface the world
    becomes a photographed sky (a CC0 pure-sky HDRI) that lights everything, its sun pulled out by EEVEE as a sun
    light with shadows (sun threshold). The rest of the film keeps the dark studio void: a Mix shader keyed from 0 to 1
    over on=(b0, b1) and back over off=(b0, b1). rot_z: radians to turn the image so its sun sits where we want it."""
    from . import anim, ease as E
    sc = bpy.context.scene
    w = sc.world
    nt = w.node_tree
    N, Lk = nt.nodes, nt.links.new
    out = next(n for n in N if n.type == 'OUTPUT_WORLD')
    void = out.inputs['Surface'].links[0].from_node
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Rotation'].default_value = (0.0, 0.0, rot_z)
    if basis is not None:          # a set's rotation (local -> world): look the image up in the set's frame
        m0 = N.new('ShaderNodeMapping'); m0.vector_type = 'POINT'
        m0.inputs['Rotation'].default_value = tuple(basis.normalized().transposed().to_euler('XYZ'))
        Lk(tc.outputs['Generated'], m0.inputs['Vector'])
        Lk(m0.outputs['Vector'], mp.inputs['Vector'])
    else:
        Lk(tc.outputs['Generated'], mp.inputs['Vector'])
    env = N.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(hdri, check_existing=True)
    env.interpolation = 'Cubic'
    Lk(mp.outputs['Vector'], env.inputs['Vector'])
    bg = N.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    if clamp is None:
        Lk(env.outputs['Color'], bg.inputs['Color'])
    else:           # the image's sun taken out (nothing is left above the sun threshold): a sun lamp lights the scene
        dk = N.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'DARKEN'
        dk.inputs['Factor'].default_value = 1.0
        dk.inputs[7].default_value = (clamp, clamp, clamp, 1.0)
        Lk(env.outputs['Color'], dk.inputs[6])
        Lk(dk.outputs[2], bg.inputs['Color'])
    if turn:           # (angle, b0, b1): the image turns by `angle` between b0 and b1 (while the sky is out of frame)
        tv = N.new('ShaderNodeValue'); tv.name = 'SKY_TURN'; tv.outputs[0].default_value = 0.0
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = rot_z
        Lk(tv.outputs[0], ad.inputs[0])
        cz = N.new('ShaderNodeCombineXYZ')
        Lk(ad.outputs[0], cz.inputs['Z'])
        Lk(cz.outputs[0], mp.inputs['Rotation'])
        anim.set_seg(nt, 'nodes["SKY_TURN"].outputs[0].default_value', turn[1] - 0.1, turn[2] + 0.1,
                     lambda b: turn[0] * E.smooth(E.prog(b, turn[1], turn[2])), init=0.0)
    mx = N.new('ShaderNodeMixShader'); mx.name = 'SKY_MIX'
    mx.inputs['Fac'].default_value = 0.0
    Lk(void.outputs[0], mx.inputs[1]); Lk(bg.outputs[0], mx.inputs[2])
    Lk(mx.outputs[0], out.inputs['Surface'])
    w.sun_threshold = 10.0          # the image's sun (peak ~74000) becomes a light with real shadows
    w.sun_angle = math.radians(0.6)
    w.use_sun_shadow = True
    anim.set_seg(nt, 'nodes["SKY_MIX"].inputs[0].default_value', on[0] - 0.1, off[1] + 0.1,
                 lambda b: E.smooth(E.prog(b, on[0], on[1])) * (1 - E.smooth(E.prog(b, off[0], off[1]))), init=0.0)
    return mx


def compositor(bloom=0.6, threshold=1.2, size=7, dispersion=0.012):
    sc = bpy.context.scene
    ng = bpy.data.node_groups.new('Post', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    gl.name = 'BLOOM'
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = threshold
    gl.inputs['Strength'].default_value = bloom
    gl.inputs['Size'].default_value = size / 9.0 if size > 1 else size
    gl.inputs['Smoothness'].default_value = 0.4
    ld = ng.nodes.new('CompositorNodeLensdist')
    ld.name = 'LENS'
    ld.inputs['Dispersion'].default_value = dispersion
    ld.inputs['Distortion'].default_value = 0.0
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], ld.inputs['Image'])
    ng.links.new(ld.outputs['Image'], out.inputs[0])
    return ng


def configure_surface_compositor(on, off, title):
    """Only the surface selects the high-HDR highlight path; all other sets retain the original BLOOM output."""
    from . import anim
    ng = bpy.context.scene.compositing_node_group
    N, Lk = ng.nodes, ng.links.new
    rl = next(n for n in N if n.type == 'R_LAYERS')
    bloom = N.new('CompositorNodeGlare'); bloom.name = 'SURFACE_BLOOM'
    bloom.inputs['Type'].default_value = 'Bloom'
    bloom.inputs['Quality'].default_value = 'High'
    bloom.inputs['Threshold'].default_value = 12.0
    bloom.inputs['Strength'].default_value = 0.12
    bloom.inputs['Size'].default_value = 0.7
    bloom.inputs['Smoothness'].default_value = 0.10
    ghost = N.new('CompositorNodeGlare'); ghost.name = 'SURFACE_GHOSTS'
    ghost.inputs['Type'].default_value = 'Ghosts'
    ghost.inputs['Quality'].default_value = 'High'
    ghost.inputs['Threshold'].default_value = 24.0
    ghost.inputs['Strength'].default_value = 0.025
    ghost.inputs['Iterations'].default_value = 2
    ghost.inputs['Color Modulation'].default_value = 0.12
    switch = N.new('ShaderNodeMix'); switch.name = 'SURFACE_POST'; switch.data_type = 'RGBA'
    switch.blend_type = 'MIX'
    switch.inputs[0].default_value = 0.0
    Lk(rl.outputs['Image'], bloom.inputs['Image'])
    Lk(bloom.outputs['Image'], ghost.inputs['Image'])
    Lk(N['BLOOM'].outputs['Image'], switch.inputs[6])
    Lk(ghost.outputs['Image'], switch.inputs[7])
    Lk(switch.outputs[2], N['LENS'].inputs['Image'])
    anim.set_seg(ng, 'nodes["SURFACE_POST"].inputs[0].default_value', on - 0.1, off + 0.1,
                 lambda b: float(on <= b <= off), init=0.0)
    anim.set_seg(ng, 'nodes["SURFACE_POST"].inputs[0].default_value', off + 0.11, off + 0.2, lambda b: 0.0)
    # The existing hand-written title and shadow are laid over this image later by post_v10.
    # Suppress added light entirely under that title, rather than weakening its local contrast.
    for node, value in ((bloom, 0.12), (ghost, 0.025)):
        anim.set_seg(ng, f'nodes["{node.name}"].inputs["Strength"].default_value', on - 0.1, off + 0.1,
                     lambda b, value=value: value if b < title else 0.0, init=0.0)
