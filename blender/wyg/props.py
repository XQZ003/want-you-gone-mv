"""Hero props, all procedural: Aperture iris, GLaDOS, cubes, turrets, cores, cake..."""
from wyg_paths import ASSETS
import math
import bmesh
import bpy
from mathutils import Vector, Matrix
from . import geo, mat as M, anim, ease as E, p2
A = anim


# ----------------------------------------------------------------------------- Aperture iris
def _blade_poly(i, N, R, r, arc=10, shrink=0.965):
    th = 2 * math.pi * i / N
    th1 = 2 * math.pi * (i + 1) / N
    L = math.sqrt(max(R * R - r * r, 1e-9))

    def tp(t):
        return Vector((r * math.cos(t), r * math.sin(t)))

    def dd(t):
        return Vector((-math.sin(t), math.cos(t)))
    s_x = r * math.tan(math.pi / N)
    X_i = tp(th) + s_x * dd(th)          # hole corner at start of this blade
    A_i = tp(th) + L * dd(th)
    A_n = tp(th1) + L * dd(th1)
    X_n = tp(th1) + s_x * dd(th1)
    a0 = math.atan2(A_i.y, A_i.x)
    a1 = math.atan2(A_n.y, A_n.x)
    while a1 < a0:
        a1 += 2 * math.pi
    pts = [X_i, A_i]
    for k in range(1, arc):
        a = a0 + (a1 - a0) * k / arc
        pts.append(Vector((R * math.cos(a), R * math.sin(a))))
    pts += [A_n, X_n]
    c = sum(pts, Vector((0, 0))) / len(pts)
    return [c + (p - c) * shrink for p in pts]


def aperture(name, R=1.0, radii=(0.05, 0.3, 0.55, 0.8), N=8, depth=0.03, mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
             parent=None, shrink=0.965, bev=0.0):
    """Aperture Science iris in the XY plane (normal +Z). Shape keys 'r1'.. interpolate the hole radius
    through `radii`; use set_aperture(obj, b0, b1, u0, u1) with u in [0, len(radii)-1]."""
    bm = bmesh.new()
    per_blade = []
    for i in range(N):
        pts = _blade_poly(i, N, R, radii[0], shrink=shrink)
        top = [bm.verts.new((p.x, p.y, depth / 2)) for p in pts]
        bot = [bm.verts.new((p.x, p.y, -depth / 2)) for p in pts]
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        n = len(pts)
        for a in range(n):
            b = (a + 1) % n
            bm.faces.new((bot[a], bot[b], top[b], top[a]))
        per_blade.append(len(pts))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, loc, rot, 1, parent, mat)
    if bev > 0:
        geo.bevel(ob, bev, 2, angle=30, harden=True)
    ob.shape_key_add(name='r0')
    for k, r in enumerate(radii[1:], 1):
        sk = ob.shape_key_add(name=f'r{k}')
        vi = 0
        for i in range(N):
            pts = _blade_poly(i, N, R, r, shrink=shrink)
            for zsign in (1, -1):
                for p in pts:
                    sk.data[vi].co = (p.x, p.y, zsign * depth / 2)
                    vi += 1
        sk.value = 0.0
    ob['_nr'] = len(radii)
    return ob


def aperture_u_fn(u, nkeys):
    """weights for shape keys r1..r(n-1) giving piecewise-linear blend at position u"""
    w = [0.0] * (nkeys - 1)
    u = max(0.0, min(nkeys - 1 - 1e-6, u))
    j = int(math.floor(u))
    f = u - j
    # shape = (1-f) K_j + f K_{j+1};  K_0 = basis
    if j >= 1:
        w[j - 1] = 1 - f
    w[j] = f
    return w


def animate_aperture(ob, fn_u, b0, b1):
    """fn_u(b) -> openness u in [0, n-1]"""
    n = ob['_nr']
    keys = ob.data.shape_keys
    for k in range(1, n):
        anim.set_seg(keys, f'key_blocks["r{k}"].value', b0, b1,
                     lambda b, k=k: aperture_u_fn(fn_u(b), n)[k - 1], init=0.0)


# ----------------------------------------------------------------------------- loft helper
def loft(name, sections, seg=32, power=2.4, mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), cap0=True,
         cap1=True, subd=2):
    """sections: list of (y, halfwidth, halfheight, zc, xc); superellipse cross-sections along +Y"""
    bm = bmesh.new()
    rings = []
    for (y, hw, hh, zc, *rest) in sections:
        xc = rest[0] if rest else 0.0
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            c, s = math.cos(a), math.sin(a)
            x = hw * math.copysign(abs(c) ** (2 / power), c)
            z = hh * math.copysign(abs(s) ** (2 / power), s)
            ring.append(bm.verts.new((xc + x, y, zc + z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap0:
        bm.faces.new(list(reversed(rings[0])))
    if cap1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, loc, rot, 1, parent, mat)
    if subd:
        geo.subsurf(ob, subd)
    else:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def _catmull(ctrl, rad, n):
    P = [Vector(c) for c in ctrl]
    R = [Vector(r) for r in rad]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    R = [R[0]] + R + [R[-1]]
    out, outr = [], []
    segs = len(ctrl) - 1
    for i in range(n + 1):
        u = i / n * segs
        k = min(segs - 1, int(u))
        t = u - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        t2, t3 = t * t, t * t * t
        pt = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        r0, r1, r2, r3 = R[k], R[k + 1], R[k + 2], R[k + 3]
        rr = 0.5 * ((2 * r1) + (-r0 + r2) * t + (2 * r0 - 5 * r1 + 4 * r2 - r3) * t2 + (-r0 + 3 * r1 - 3 * r2 + r3) * t3)
        out.append(pt)
        outr.append((max(0.02, rr.x), max(0.02, rr.y)))
    return out, outr


def loft_path(name, path, rads, mat=None, parent=None, seg=32, arc=None, solid=0.0, subd=1, up=Vector((0, -1, 0))):
    """ellipse cross-sections (rx along 'side', ry along 'front') swept along path. arc=(a0,a1) radians for an
    open shell around the front (angle 0 = front = `up` projected)."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        f = (up - t * up.dot(t)).normalized()
        side = t.cross(f).normalized()
        ring = []
        nseg = seg if arc is None else seg // 2
        for j in range(nseg + (0 if arc is None else 1)):
            if arc is None:
                a = 2 * math.pi * j / seg
            else:
                a = arc[0] + (arc[1] - arc[0]) * j / nseg
            v = p + side * (rads[i][0] * math.sin(a)) + f * (rads[i][1] * math.cos(a))
            ring.append(bm.verts.new(v))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        m = len(r0)
        for j in range(m if arc is None else m - 1):
            k = (j + 1) % m
            bm.faces.new((r0[j], r0[k], r1[k], r1[j]))
    if arc is None:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, (0, 0, 0), (0, 0, 0), 1, parent, mat)
    if solid:
        sm = ob.modifiers.new('solid', 'SOLIDIFY')
        sm.thickness = solid
        sm.offset = 1.0
    if subd:
        geo.subsurf(ob, subd)
    else:
        for pl in me.polygons:
            pl.use_smooth = True
    return ob


# ----------------------------------------------------------------------------- GLaDOS
def glados_eye(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Optic in local XZ plane, looking toward -Y. Returns dict of parts.
    Scale: housing radius 0.2 m."""
    root = geo.empty(name, loc, rot, parent)
    blk = M.black_metal()
    gloss_blk = M.pbr('eye_gloss_black', base=(0.01, 0.01, 0.011), rough=0.12, metal=0.3, coat=1.0)
    blade_m = M.pbr('eye_blade', base=(0.02, 0.019, 0.018), rough=0.42, metal=0.55, aniso=0.3)
    hot = M.pbr('eye_core', base=(1, 0.8, 0.2), emit=(1.0, 0.7, 0.25), emit_str=6.0, rough=0.5)
    # glow disc with radial falloff: emission via gradient
    glow = _eye_glow_mat()
    rx = (math.radians(90), 0, 0)   # XY-plane objects -> facing -Y
    parts = {'root': root}
    parts['bezel'] = geo.ring(f'{name}_bezel', 0.165, 0.215, 0.05, (0, 0.0, 0), rx, gloss_blk, parent=root, bev=0.006)
    parts['lip'] = geo.torus(f'{name}_lip', 0.19, 0.012, (0, -0.026, 0), rx, M.glossy_white(), parent=root)
    parts['inner'] = geo.ring(f'{name}_inner', 0.13, 0.168, 0.09, (0, 0.035, 0), rx, blk, parent=root)
    geo.cyl(f'{name}_back', 0.17, 0.01, 64, (0, 0.085, 0), rx, blk, parent=root)
    parts['iris'] = aperture(f'{name}_iris', R=0.158, radii=(0.004, 0.03, 0.06, 0.095, 0.122), N=8, depth=0.004,
                             mat=blade_m, loc=(0, 0.004, 0), rot=rx, parent=root, shrink=0.972)
    parts['glow'] = geo.cyl(f'{name}_glow', 0.15, 0.004, 64, (0, 0.045, 0), rx, glow, parent=root)
    parts['core'] = geo.sphere(f'{name}_core', 0.0065, (0, 0.035, 0), hot, 32, 16, parent=root)
    # glass dome
    parts['glass'] = _dome(f'{name}_glass', 0.17, 0.04, M.glass_coat('eye_glass', (1, 0.99, 0.97), 0.02, 0.12),
                           (0, -0.02, 0), root)
    lt = geo.light(f'{name}_light', 'POINT', (0, -0.5, 0), energy=6, color=(1, 0.62, 0.12), radius=0.1,
                   parent=root)
    lt.data.specular_factor = 0.0
    parts['light'] = lt
    return parts


def _eye_glow_mat():
    name = 'eye_glow'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    gr = nt.nodes.new('ShaderNodeTexGradient')
    gr.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (6.7, 6.7, 6.7)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (0.25, 0.05, 0.0, 1)
    el[1].position = 0.55
    el[1].color = (1.0, 0.55, 0.05, 1)
    e3 = el.new(0.85)
    e3.color = (1.0, 0.85, 0.35, 1)
    e4 = el.new(0.97)
    e4.color = (1.0, 0.97, 0.8, 1)
    nt.links.new(gr.outputs[0], cr.inputs[0])
    # concentric fine rings for the lens texture
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'RINGS'
    wv.inputs['Scale'].default_value = 18.0
    wv.inputs['Distortion'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 0.0
    nt.links.new(cr.outputs['Color'], mx.inputs[6])
    nt.links.new(wv.outputs['Color'], mx.inputs[7])
    em = nt.nodes.new('ShaderNodeEmission')
    em.name = 'EM'
    em.inputs['Strength'].default_value = 2.0
    nt.links.new(mx.outputs[2], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def _dome(name, R, h, mat, loc, parent, seg=64, rings=12):
    """spherical cap facing -Y with radius R at base and height h"""
    rs = (R * R + h * h) / (2 * h)
    bm = bmesh.new()
    top = bm.verts.new((0, -h, 0))
    prev = None
    rows = []
    for j in range(1, rings + 1):
        ang = math.asin(R / rs) * j / rings
        rr = rs * math.sin(ang)
        y = -(h - (rs - rs * math.cos(ang)))
        row = [bm.verts.new((rr * math.cos(2 * math.pi * i / seg), y, rr * math.sin(2 * math.pi * i / seg)))
               for i in range(seg)]
        rows.append(row)
    for i in range(seg):
        bm.faces.new((top, rows[0][(i + 1) % seg], rows[0][i]))
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = geo.obj(name, me, loc, (0, 0, 0), 1, parent, mat)
    sol = ob.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = 0.004
    return ob


# v10 (G13, the user: "GLaDOS's model does not look like the game's - use the game's model with its textures made high
# quality, with the animation rig"). The game model (assets/portal2/glados_full.blend, models/npcs/glados/
# glados_animation.mdl) is fitted to our convention: eye at the root's origin looking -Y, the body hanging behind and above
# it. Measured on its idle pose (@glados_ep_idle_00, frame 0; records/codex_v10): the eye-socket bone's head and the
# face's heading, the neck base, the ceiling root at the armature origin.
G_SCALE = 1.1                 # the head 0.98 m wide; root 8.3 m above the eye, its cables reach ~11.6 m (S00's ceiling)
G_EYE = Vector((-1.127, -2.285, -7.526))    # the eye-socket bone's head (-1.037, -2.153, -7.526) + 0.16 m along the face: the
                                            # mouth of the slot, where our optic sits (deeper, the shell hid it in macro)
G_NECK = Vector((-0.12, -0.73, -7.62))
G_HEADING = -124.4            # degrees; the face turned to -90 (-Y)
G_OPTIC = 0.5                 # our optic (0.43 m across) in the game's eye slot (0.22 m wide)


G_EYE_BONES = ('glados_export_headbits_eye_leftright', 'glados_export_headbits_eye_flap01', 'glados_export_headbits_eye_flap02')


def _strip_game_eye(lib):
    """take the game's own eye out of her slot (lens, lids, its glow: 1136 faces weighted to the eye bones) - our optic,
    with its iris that opens and closes, takes its place. Once per build, on the shared mesh."""
    if lib.get('_eye_stripped'):
        return
    for ob in lib['meshes']:
        ids = {g.index for g in ob.vertex_groups if g.name in G_EYE_BONES}
        if not ids:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        dl = bm.verts.layers.deform.active
        kill = [f for f in bm.faces if all(sum(w for g, w in v[dl].items() if g in ids) > 0.5 for v in f.verts)]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    lib['_eye_stripped'] = True


# every bone between the ceiling and the eye: the game's idle turns her whole body round the mount (glados_rotates) and
# sways the strings - up to 170 degrees off the camera. Our performance (neck + swing) owns these; the idle keeps the rest
# (arms, pistons, ear discs, bolts) - the machinery that breathes without moving her gaze
G_EYE_CHAIN = ('glaods_root_export', 'glados_rotates', 'glados_main_string_01', 'glados_main_string_02', 'glados_main_string_03',
               'glados_main_string_04', 'glados_main_string_05', 'glados_center_X', 'glados_center_Z', 'glados_export_shoulder_rotate',
               'glados_export_neck_baseZ', 'glados_export_neck_baseY', 'glados_export_head_tip', 'glados_export_head_rotate_inner',
               'glados_export_headbits_eye_leftright')


def _smooth_loop(act, period=150):
    """round 2 (H1, the user: "her wires and attachments jitter for a few frames"): the game's idle 'glados_ep_idle_00' is
    not a loop - 60 frames from one pose to another; repeated, the pistons, arms and discs snapped back every two
    seconds. An action whose end differs from its start is resampled as a there-and-back with eased turnarounds
    (cosine time), so it repeats without a seam and the machinery sways slowly instead of twitching."""
    from bpy_extras import anim_utils
    fcs0 = act.fcurves if hasattr(act, 'fcurves') else anim_utils.action_get_channelbag_for_slot(act, act.slots[0]).fcurves
    f0, f1 = act.frame_range
    if max((abs(fc.evaluate(f1) - fc.evaluate(f0)) for fc in fcs0), default=0.0) < 1e-3:
        return act
    name = act.name + '_loop'
    if name in bpy.data.actions:
        return bpy.data.actions[name]
    a2 = act.copy()
    a2.name = name
    fcs = a2.fcurves if hasattr(a2, 'fcurves') else anim_utils.action_get_channelbag_for_slot(a2, a2.slots[0]).fcurves
    for fc in fcs:
        vals = [fc.evaluate(f0 + (f1 - f0) * (0.5 - 0.5 * math.cos(2 * math.pi * i / period))) for i in range(period + 1)]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(period + 1)
        for i, v in enumerate(vals):
            kp = fc.keyframe_points[i]
            kp.co = (float(i), v)
            kp.interpolation = 'LINEAR'
        fc.update()
    return a2


def _idle_without_eye_chain(act):
    act = _smooth_loop(act)
    name = act.name + '_body'
    if name in bpy.data.actions:
        return bpy.data.actions[name]
    a2 = act.copy()
    a2.name = name
    from bpy_extras import anim_utils
    fcs = a2.fcurves if hasattr(a2, 'fcurves') else anim_utils.action_get_channelbag_for_slot(a2, a2.slots[0]).fcurves
    for fc in list(fcs):
        if any(f'pose.bones["{b}"]' in fc.data_path for b in G_EYE_CHAIN):
            fcs.remove(fc)
    return a2


def _glados_game(name, parent, loc, rot, idle_from=None, base=None):
    _strip_game_eye(p2._load('glados_full'))
    root = geo.empty(name, loc, rot, parent)
    R = Matrix.Rotation(math.radians(-90.0 - G_HEADING), 4, 'Z')
    S = Matrix.Diagonal((G_SCALE, G_SCALE, G_SCALE, 1.0))
    fit = Matrix.Translation(-(R @ S @ G_EYE.to_4d()).to_3d()) @ R @ S
    holder = geo.empty(f'{name}_model', (0, 0, 0), (0, 0, 0), root)
    holder.matrix_basis = fit
    _, arm, meshes = p2.copy('glados_full', f'{name}_m', parent=holder, action='@glados_ep_idle_00')
    neck_p = G_NECK
    if base is not None and base != '@glados_ep_idle_00':
        # v10 (G18): rest in the first frame of another action (the ending's acting starts from its own poses - her head
        # is 2.5-4.5 m from where the idle has it, turned 150 degrees). The fit is carried over rigidly: the eye-socket
        # bone lands exactly where it does in the measured pose - eye at the origin, looking -Y.
        sc_ = bpy.context.scene
        sc_.frame_set(0)
        bpy.context.view_layer.update()
        e0 = arm.pose.bones['glados_export_headbits_eye_leftright'].matrix.copy()
        n0 = arm.pose.bones['glados_export_neck_baseZ'].matrix.copy()
        act_b = p2._load('glados_full')['actions'][base]
        arm.animation_data.action = act_b
        if hasattr(arm.animation_data, 'action_slot') and act_b.slots:
            arm.animation_data.action_slot = act_b.slots[0]
        sc_.frame_set(1)
        sc_.frame_set(0)
        bpy.context.view_layer.update()
        e1 = arm.pose.bones['glados_export_headbits_eye_leftright'].matrix.copy()
        n1 = arm.pose.bones['glados_export_neck_baseZ'].matrix.copy()
        fit = fit @ e0 @ e1.inverted()
        holder.matrix_basis = fit
        neck_p = (n1 @ n0.inverted() @ G_NECK.to_4d()).to_3d()
    # the game's idle breathing under everything we key: its own pistons, cables and small head motion, looped over its
    # first frame held as a still pose. idle_from: (b0, b1) beats over which the loop fades in (its sway moves the eye
    # ~10 cm - S00's macro is shot from 8 cm, so there it waits until the camera has pulled back)
    ad = arm.animation_data
    act = ad.action
    ad.action = None
    hold = ad.nla_tracks.new().strips.new(f'{name}_pose', 0, act)
    hold.action_frame_start, hold.action_frame_end = 0.0, 1.0
    hold.extrapolation = 'HOLD'
    # (with another rest pose the breathing still comes from the ending's own idle: arms, pistons, discs)
    idle_act = act if base in (None, '@glados_ep_idle_00') else p2._load('glados_full')['actions']['@glados_end_chamber_idle']
    st = ad.nla_tracks.new().strips.new(f'{name}_idle', 0, _idle_without_eye_chain(idle_act))
    st.repeat = 260.0
    st.extrapolation = 'HOLD'
    if idle_from is not None:
        from .tb import fr
        st.use_animated_influence = True              # (the strip's own f-curve: not an ID, so not through anim.set_seg)
        fc = st.fcurves.find('influence')
        for f, v in ((fr(idle_from[0]), 0.0), (fr(idle_from[1]), 1.0)):
            fc.keyframe_points.insert(f, v)
    # the neck we key (x > 0 looks down, y tilts, z > 0 turns toward +X) drives the game's neck base, added on top
    neck_at = (fit @ neck_p.to_4d()).to_3d()
    neck = geo.empty(f'{name}_neck', tuple(neck_at), (0, 0, 0), root)
    # our neck's rotation expressed in the bone's own axes: a driver empty that turns with the neck and a reference that
    # does not, both set to the bone's rest orientation; the bone copies the driver's rotation measured in the reference
    # (the bone's frame as posed by the idle with its own rotation zeroed: parent pose x rest offset - not the bind pose,
    # where the hanging body is arranged quite differently)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    pb = arm.pose.bones['glados_export_neck_baseZ']
    B = arm.matrix_world @ pb.parent.matrix @ pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
    rest = Matrix.LocRotScale(B.translation, B.to_quaternion(), None)
    ref = geo.empty(f'{name}_neck_ref', (0, 0, 0), (0, 0, 0), root)
    drv = geo.empty(f'{name}_neck_drv', (0, 0, 0), (0, 0, 0), neck)
    bpy.context.view_layer.update()
    ref.matrix_world = rest
    drv.matrix_world = rest
    c = arm.pose.bones['glados_export_neck_baseZ'].constraints.new('COPY_ROTATION')
    c.target = drv
    c.target_space = 'CUSTOM'
    c.space_object = ref
    c.owner_space = 'LOCAL'
    c.mix_mode = 'ADD'
    # the optic rides on the game's eye-socket bone; '<name>_head' is our frame at the eye (S00's HUD hangs on it)
    bpy.context.view_layer.update()
    head = geo.empty(f'{name}_head', (0, 0, 0), (0, 0, 0), None)
    head.parent = arm
    head.parent_type = 'BONE'
    head.parent_bone = 'glados_export_headbits_eye_leftright'
    bpy.context.view_layer.update()
    head.matrix_world = root.matrix_world.copy()
    if '_vis_range' in root:
        head['_vis_range'] = root['_vis_range']
    optic = geo.empty(f'{name}_optic', (0, 0, 0), (0, 0, 0), head, scale=G_OPTIC)
    eye = glados_eye(f'{name}_eye', optic, (0, 0, 0))
    return {'root': root, 'head': neck, 'eye': eye, 'spine': [], 'shell': None, 'pts': [], 'arm': arm, 'meshes': meshes,
            'mount': (fit @ Vector((0, 0, 0, 1))).to_3d()}


def glados_act(G, clips, src_fps=24.0):
    """v10 (G18, the user approved A1: "GLaDOS plays the game's own acting from the ending"): clips of the game's acting
    on top of her rest pose and breathing. clips: [(beat, action, speed, strength, fade in, fade out, hold)] - speed 1 =
    as in the game; strength 0..1 scales the whole gesture toward the rest pose (a close-up takes a quarter of a move made
    for a wide shot); fades in frames; hold=True keeps the last pose. Our keyed neck and her optic stay on top."""
    from .tb import fr, FPS
    arm = G.get('arm')
    if arm is None:
        return []
    lib = p2._load('glados_full')
    ad = arm.animation_data
    out = []
    for i, (b, name, speed, strength, fin, fout, hold) in enumerate(clips):
        st = ad.nla_tracks.new().strips.new(f'{arm.name}_act{i}', int(round(fr(b))), lib['actions'][name])
        st.scale = FPS / src_fps / speed
        st.extrapolation = 'HOLD_FORWARD' if hold else 'NOTHING'
        st.use_animated_influence = True
        fc = st.fcurves.find('influence')
        f0, f1 = st.frame_start, st.frame_end
        keys = [(f0, 0.0 if fin > 0 else strength), (f0 + fin, strength)]
        keys += [(f1, strength)] if hold else [(f1 - fout, strength), (f1, 0.0 if fout > 0 else strength)]
        for f, v in keys:
            fc.keyframe_points.insert(f, v)
        out.append(st)
    return out


def glados(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), ceiling=9.0, idle_from=None, base=None):
    """Stylized GLaDOS. Local: head's eye at origin looking -Y; body rises behind/above to a
    ceiling mount at z=+ceiling. Returns dict of parts (root, head, eye parts, spine list).
    v10: the game's own model when assets/portal2/glados_full.blend is there (ceiling is then the model's own)."""
    if p2.available('glados_full'):
        return _glados_game(name, parent, loc, rot, idle_from, base)
    root = geo.empty(name, loc, rot, parent)
    white = _glados_white()
    blk = M.black_metal()
    neck = geo.empty(f'{name}_neck', (0, 1.2, 0.35), (0, 0, 0), root)
    head = geo.empty(f'{name}_head', (0, -1.2, -0.35), (0, 0, 0), neck)
    blk_gloss = M.pbr('glados_core', base=(0.025, 0.026, 0.03), rough=0.3, metal=0.6, coat=0.4, noise_rough=0.08,
                      noise_scale=12)
    # black inner core: a long tapered body; its front (y~0) carries the optic
    core = loft(f'{name}_core', [(0.1, 0.25, 0.28, 0.0), (0.25, 0.3, 0.34, 0.02), (0.8, 0.31, 0.36, 0.05),
                                 (1.5, 0.26, 0.3, 0.08), (2.1, 0.12, 0.14, 0.1)], seg=40, power=2.3, mat=blk_gloss,
                parent=head, subd=2)
    # white helmet: overhangs the face like a hood, sweeps back and up
    helmet = loft(f'{name}_helmet', [(-0.2, 0.25, 0.06, 0.31), (0.1, 0.36, 0.11, 0.35), (0.6, 0.41, 0.14, 0.38),
                                     (1.2, 0.38, 0.14, 0.4), (1.8, 0.28, 0.12, 0.38), (2.4, 0.1, 0.06, 0.34)],
                  seg=40, power=3.4, mat=white, parent=head, subd=2)
    # white jaw plate under the optic
    jaw = loft(f'{name}_jaw', [(-0.04, 0.18, 0.05, -0.31), (0.25, 0.28, 0.075, -0.34), (0.8, 0.3, 0.08, -0.33),
                               (1.35, 0.24, 0.07, -0.27), (1.7, 0.1, 0.04, -0.21)], seg=32, power=3.4, mat=white,
               parent=head, subd=2)
    # side cheek plates (white) leaving a dark seam to the core
    for sx in (-1, 1):
        ch = loft(f'{name}_cheek{sx}', [(0.25, 0.03, 0.16, 0.0, sx * 0.3), (0.7, 0.035, 0.22, 0.02, sx * 0.325),
                                        (1.2, 0.03, 0.18, 0.04, sx * 0.3)], seg=24, power=3.0, mat=white,
                  parent=head, subd=2)
    shell = helmet
    # black face ring around the optic
    face = geo.ring(f'{name}_face', 0.2, 0.26, 0.05, (0, 0.03, 0), (math.radians(90), 0, 0), blk, parent=head, bev=0.01)
    eye = glados_eye(f'{name}_eye', head, (0, -0.005, 0))
    # body: a sculpted S-curve lofted along a spline from the back of the head to the ceiling mount
    # (neck -> chest -> waist -> hips -> mount): the inverted-figure silhouette
    ctrl = [(0, 1.75, 0.45), (0, 2.5, 0.9), (0.1, 3.2, 1.8), (0.25, 3.35, 3.1), (0.1, 2.6, 4.4), (-0.15, 2.3, 5.8),
            (-0.1, 2.9, 7.3), (0, 3.4, ceiling)]
    # v7: the game's GLaDOS is a heavy mass of machinery, not a slender neck - the chest and hips are about twice as wide
    rad = [(0.21, 0.2), (0.27, 0.24), (0.42, 0.34), (0.95, 0.7), (0.62, 0.5), (1.2, 0.9), (0.92, 0.78), (1.15, 1.1)]
    path, rads = _catmull(ctrl, rad, 60)
    loft_path(f'{name}_body', path, rads, mat=blk_gloss, parent=root, seg=40)
    # white shell plates over the front of chest and hips (open arcs, solidified)
    for k, (i0, i1, grow, arc) in enumerate(((20, 30, 1.1, 1.9), (36, 50, 1.08, 1.8), (6, 15, 1.22, 1.25))):
        sub = path[i0:i1 + 1]
        sr = [(r[0] * grow, r[1] * grow) for r in rads[i0:i1 + 1]]
        loft_path(f'{name}_plate{k}', sub, sr, mat=white, parent=root, seg=48, arc=(-arc, arc), solid=0.05)
    # black segment rings along the neck
    for i in range(3, 18, 3):
        t = (path[i + 1] - path[i - 1]).normalized()
        rq = t.to_track_quat('Z', 'Y')
        rg = geo.torus(f'{name}_nring{i}', rads[i][0] * 1.08, 0.035, path[i], (0, 0, 0), blk, parent=root, seg=48, rseg=12)
        rg.rotation_mode = 'QUATERNION'
        rg.rotation_quaternion = rq
    # v4 detail: vertebra ribs on the exposed black sections (elliptical bands that follow the body), two thin rings
    # of amber light, hinge discs where the head pivots, a finned rotor at the ceiling mount
    gun = M.pbr('glados_gun', base=(0.045, 0.047, 0.052), rough=0.32, metal=0.85, noise_rough=0.08, noise_scale=30)
    amber = M.emit('glados_seam', M.GLADOS, 5.0)

    def band(nm, i, grow, half, m):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        rr = (rads[i][0] * grow, rads[i][1] * grow)
        return loft_path(nm, [path[i] - t * half, path[i] + t * half], [rr, rr], mat=m, parent=root, seg=40, subd=0)
    for i in (3, 4, 5, 9, 10, 11, 14, 15, 17, 18, 19, 31, 32, 33, 34, 35, 51, 52, 53, 54, 55, 56, 57, 58):
        band(f'{name}_rib{i}', i, 1.075 if i % 2 else 1.05, 0.045 if i % 2 else 0.03, gun)
    for i in (2, 18, 33, 52):
        t = (path[i + 1] - path[i - 1]).normalized()
        rr = (rads[i][0] * 1.085, rads[i][1] * 1.085)
        loft_path(f'{name}_glow{i}', [path[i] + t * 0.058, path[i] + t * 0.072], [rr, rr], mat=amber, parent=root, seg=40, subd=0)
    for sx in (-1, 1):
        geo.cyl(f'{name}_hinge{sx}', 0.17, 0.07, 40, (sx * 0.37, 1.2, 0.33), (0, math.radians(90), 0), blk_gloss, parent=head, bev=0.012)
        geo.torus(f'{name}_hinge_ring{sx}', 0.105, 0.012, (sx * 0.41, 1.2, 0.33), (0, math.radians(90), 0), amber, parent=head, seg=40, rseg=8)
        geo.cyl(f'{name}_hinge_cap{sx}', 0.06, 0.09, 24, (sx * 0.38, 1.2, 0.33), (0, math.radians(90), 0), gun, parent=head, bev=0.008)
    # v7: the shoulder hubs - big dark discs with a red light at their centre, either side of the upper body - and
    # orange piping along the black machinery (as on the game's model)
    red = M.emit('glados_hub_red', (1.0, 0.08, 0.03), 14.0)
    for sx in (-1, 1):
        i = 17
        t = (path[i + 1] - path[i - 1]).normalized()
        f = (Vector((0, -1, 0)) - t * t.y * -1).normalized()
        side = t.cross(Vector((0, -1, 0))).normalized()
        c = path[i] + side * (sx * (rads[i][0] + 0.12))
        rq = side.to_track_quat('Z', 'Y').to_euler()
        geo.cyl(f'{name}_hub{sx}', 0.5, 0.26, 48, tuple(c), rq, gun, parent=root, bev=0.03)
        geo.torus(f'{name}_hub_ring{sx}', 0.38, 0.03, tuple(c + side * (sx * 0.14)), rq, amber, parent=root, seg=48, rseg=8)
        geo.cyl(f'{name}_hub_lens{sx}', 0.13, 0.06, 32, tuple(c + side * (sx * 0.15)), rq, red, parent=root)
        for k in range(8):
            a = 2 * math.pi * k / 8
            q = Matrix.Rotation(a, 3, side) @ (t * 0.3)
            geo.box(f'{name}_hub_bolt{sx}{k}', (0.06, 0.06, 0.06), tuple(c + side * (sx * 0.14) + q), rq, blk, parent=root)
    for sx in (-1, 1):
        pipe = []
        for i in range(2, 58, 2):
            t = (path[min(i + 1, len(path) - 1)] - path[i - 1]).normalized()
            side = t.cross(Vector((0, -1, 0))).normalized()
            pipe.append(tuple(path[i] + side * (sx * rads[i][0] * 1.02)))
        geo.curve_tube(f'{name}_pipe{sx}', pipe, radius=0.014, mat=amber, parent=root)
    # v7: machinery packed round the chest and waist - housings, pistons, little amber status lights - so the body reads
    # as the game's dense mass of mechanism rather than one smooth limb
    import random as _r
    mr = _r.Random(19)
    led = M.emit('glados_led', M.GLADOS, 8.0)
    for i in range(20, 50, 2):
        t = (path[i + 1] - path[i - 1]).normalized()
        f0 = Vector((0, -1, 0)) - t * t.dot(Vector((0, -1, 0)))
        f0.normalize()
        side = t.cross(f0).normalized()
        for k in range(2):
            a = mr.uniform(1.6, 4.7)                        # round the back and the sides, not over the white front
            n = (f0 * math.cos(a) + side * math.sin(a)).normalized()
            rr = rads[i][0] * abs(math.sin(a)) + rads[i][1] * abs(math.cos(a))
            c = path[i] + n * (rr * 0.95)
            sz = (mr.uniform(0.18, 0.42), mr.uniform(0.14, 0.3), mr.uniform(0.25, 0.6))
            q = Matrix((n.cross(t).normalized(), n, t)).transposed().to_euler()
            if mr.random() < 0.5:
                geo.box(f'{name}_mach{i}_{k}', sz, tuple(c), q, gun, parent=root, bev=0.015)
            else:
                geo.cyl(f'{name}_mach{i}_{k}', sz[0] * 0.45, sz[2], 16, tuple(c), t.to_track_quat('Z', 'Y').to_euler(), blk_gloss, parent=root)
            if mr.random() < 0.35:
                geo.sphere(f'{name}_led{i}_{k}', 0.025, tuple(c + n * (sz[1] * 0.55)), led, 8, 6, parent=root)
    pts = [Vector(c) for c in ctrl]
    spine = []
    mount = geo.cyl(f'{name}_mount', 1.5, 1.0, 96, (0, 3.4, ceiling + 0.4), (0, 0, 0), blk, parent=root, bev=0.05)
    ring_l = geo.torus(f'{name}_mountring', 1.55, 0.03, (0, 3.4, ceiling - 0.1), (0, 0, 0),
                       M.emit('glados_ring', M.GLADOS, 6.0), parent=root)
    for i in range(18):
        a = 2 * math.pi * i / 18
        geo.box(f'{name}_fin{i}', (1.0, 0.07, 0.55), (2.0 * math.cos(a), 3.4 + 2.0 * math.sin(a), ceiling + 0.2), (0, 0, a), gun,
                parent=root, bev=0.012)
    geo.torus(f'{name}_rotor', 2.52, 0.07, (0, 3.4, ceiling + 0.02), (0, 0, 0), gun, parent=root, seg=96, rseg=10)
    geo.cyl(f'{name}_collar', 0.62, 0.5, 48, (0, 3.4, ceiling - 0.45), (0, 0, 0), gun, parent=root, bev=0.03)
    import random
    rnd = random.Random(7)
    cab_m = M.pbr('glados_cable', base=(0.012, 0.012, 0.014), rough=0.45, metal=0.3)
    for c in range(40):                                     # v7: a dense mass of cables, as in the game (was 10)
        ang = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.5, 1.45)
        top = Vector((rr * math.cos(ang), 3.4 + rr * math.sin(ang), ceiling))
        k = rnd.randint(14, 56)
        side = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.6), 0)).normalized() * rads[k][0] * 0.8
        bot = path[k] + side
        sag = rnd.uniform(0.3, 1.1)
        cp = [top.lerp(bot, t) + Vector((0, 0, -sag * math.sin(math.pi * t))) for t in [i / 12 for i in range(13)]]
        thin = c % 5 == 0
        geo.curve_tube(f'{name}_cable{c}', [tuple(p) for p in cp], radius=0.016 if thin else rnd.uniform(0.03, 0.085),
                       mat=amber if thin else cab_m, parent=root)
    return {'root': root, 'head': neck, 'eye': eye, 'spine': spine, 'shell': shell, 'pts': pts,
            'mount': Vector((0, 3.4, ceiling + 0.4))}     # v8: act.swing_rig pivots the body here


def _glados_white():
    """GLaDOS shell white with panel seams: a groove every 0.42 m of height and one down the centre line"""
    name = 'glados_white'
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new

    def mth(op, a, b=None, clamp=False):
        n = N.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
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
    Lk(tc.outputs['Object'], sp.inputs[0])
    dz = mth('ABSOLUTE', mth('SUBTRACT', mth('FRACT', mth('ADD', mth('MULTIPLY', sp.outputs[2], 1 / 0.42), 0.21)), 0.5))
    seam = mth('MAXIMUM', mth('GREATER_THAN', dz, 0.487), mth('LESS_THAN', mth('ABSOLUTE', sp.outputs[0]), 0.0045))
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 8.0
    nz.inputs['Detail'].default_value = 6.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    wear = N.new('ShaderNodeMapRange')
    wear.inputs['To Min'].default_value = 0.86
    wear.inputs['To Max'].default_value = 1.0
    Lk(nz.outputs[0], wear.inputs['Value'])
    base = N.new('ShaderNodeMix')
    base.data_type = 'RGBA'
    base.blend_type = 'MULTIPLY'
    base.inputs['Factor'].default_value = 1.0
    base.inputs[6].default_value = (0.82, 0.82, 0.8, 1)
    Lk(wear.outputs['Result'], base.inputs[7])
    col = N.new('ShaderNodeMix')
    col.data_type = 'RGBA'
    Lk(seam, col.inputs['Factor'])
    Lk(base.outputs[2], col.inputs[6])
    col.inputs[7].default_value = (0.02, 0.02, 0.024, 1)
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(col.outputs[2], p.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = 0.24
    rr.inputs['To Max'].default_value = 0.36
    Lk(nz.outputs[0], rr.inputs['Value'])
    Lk(rr.outputs['Result'], p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.35
    p.inputs['Coat Roughness'].default_value = 0.12
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.5
    bp.inputs['Distance'].default_value = 0.004
    Lk(mth('SUBTRACT', 1.0, seam), bp.inputs['Height'])
    Lk(bp.outputs['Normal'], p.inputs['Normal'])
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


# ----------------------------------------------------------------------------- portals
def wall_with_hole(name, w, h, rx, ry, cx=0.0, cy=0.0, depth=0.15, seg=96, mat=None, loc=(0, 0, 0), rot=(0, 0, 0),
                   parent=None, closed_scale=0.002):
    """Rectangle w x h (XY plane, facing +Z) with an elliptical hole (rx, ry at (cx, cy)). Shape key 'open'
    goes from a pinhole (basis) to the full hole."""
    bm = bmesh.new()
    inner, outer = [], []

    def rect_hit(dx, dy):
        # ray from (cx,cy) along (dx,dy) to the rectangle border
        ts = []
        if dx > 1e-9: ts.append((w / 2 - cx) / dx)
        if dx < -1e-9: ts.append((-w / 2 - cx) / dx)
        if dy > 1e-9: ts.append((h / 2 - cy) / dy)
        if dy < -1e-9: ts.append((-h / 2 - cy) / dy)
        t = min(t for t in ts if t > 0)
        return cx + dx * t, cy + dy * t
    for i in range(seg):
        a = 2 * math.pi * i / seg
        dx, dy = math.cos(a), math.sin(a)
        ox, oy = rect_hit(dx, dy)
        for z in (depth / 2, -depth / 2):
            pass
        inner.append([bm.verts.new((cx + rx * closed_scale * dx, cy + ry * closed_scale * dy, z)) for z in (depth / 2, -depth / 2)])
        outer.append([bm.verts.new((ox, oy, z)) for z in (depth / 2, -depth / 2)])
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((inner[i][0], outer[i][0], outer[j][0], inner[j][0]))       # front
        bm.faces.new((inner[j][1], outer[j][1], outer[i][1], inner[i][1]))       # back
        bm.faces.new((inner[j][0], inner[j][1], inner[i][1], inner[i][0]))       # hole rim
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = geo.obj(name, me, loc, rot, 1, parent, mat)
    ob.shape_key_add(name='basis')
    sk = ob.shape_key_add(name='open')
    # vertex order: per i: inner(front, back), outer(front, back)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        dx, dy = math.cos(a), math.sin(a)
        for k, z in enumerate((depth / 2, -depth / 2)):
            sk.data[i * 4 + k].co = (cx + rx * dx, cy + ry * dy, z)
    return ob


def portal(name, color='blue', rx=1.1, ry=1.9, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Portal rim (elliptical torus, swirling emission) + soft inner glow card + light. XY plane facing +Z.
    Animate ['root'].scale to open."""
    col, hot = (M.BLUE, M.BLUE_HOT) if color == 'blue' else (M.ORANGE, M.ORANGE_HOT)
    root = geo.empty(name, loc, rot, parent)
    rim_m = M.portal_rim(f'portal_rim_{color}', col, hot)
    rim = geo.torus(f'{name}_rim', 1.0, 0.045, (0, 0, 0), (0, 0, 0), rim_m, parent=root, seg=128, rseg=16)
    rim.scale = (rx, ry, 1)
    # outer soft halo: a thin emissive ring card with falloff
    halo = geo.ring(f'{name}_halo', 1.0, 1.12, 0.002, (0, 0, 0.01), (0, 0, 0),
                    M.emit(f'portal_halo_{color}', col, 3.0, alpha=0.35), parent=root)
    halo.scale = (rx, ry, 1)
    lt = geo.light(f'{name}_light', 'POINT', (0, 0, 0.6), energy=150, color=col, radius=0.8, parent=root)
    return {'root': root, 'rim': rim, 'light': lt, 'mat': rim_m}


def animate_portal_open(P_, wall, b0, rx=1.1, ry=1.9, close_at=None):
    """splash open: anticipation pinch, spring overshoot; wall hole follows the rim."""
    def s(b):
        t = b - b0
        if t < 0:
            return 0.0
        return max(0.0, E.antic_spring(t, response=0.55, damping=0.52, antic=0.0, antic_len=0.01))
    A.set_seg(P_['root'], 'scale', b0 - 0.1, b0 + 3, lambda b: (max(1e-4, s(b)),) * 3, init=(1e-4,) * 3)
    if wall is not None:
        A.set_seg(wall.data.shape_keys, 'key_blocks["open"].value', b0 - 0.1, b0 + 3, lambda b: min(1.02, s(b) * 0.985),
                  init=0.0)
    A.set_seg(P_['mat'].node_tree, 'nodes["NZ"].inputs["W"].default_value', b0 - 1, b0 + 8, lambda b: b * 0.6)
    P_['light'].data.energy = 0.0
    A.set_seg(P_['light'].data, 'energy', b0 - 0.1, b0 + 3, lambda b: 400 * E.pulse(b, b0, 0.05, 0.8) + 120 * min(1, s(b)),
              init=0.0)


# ----------------------------------------------------------------------------- cake
CAKE_SCALE = 1.05      # Portal's cake is 0.70 m across its card plate, 0.46 m to the candle's tip; ours was 0.43 to the flame


def _cake_game(name, loc, parent):
    """v10 (G2, the user: "is there an original model of the cake?"): Portal's own Black Forest cake (assets/portal1/
    cake.blend, models/props/cake/cake.mdl from the user's copy of Portal) - its texture 4x with Real-ESRGAN, its few
    thousand faces smoothed once - with our flame and light on its candle's wick (found as the highest point on the axis)"""
    root = geo.empty(name, loc, (0, 0, 0), parent)
    _, arm, meshes = p2.copy('portal1/cake', f'{name}_m', parent=root, scale=CAKE_SCALE)
    for m in meshes:
        sd = m.modifiers.new('subd', 'SUBSURF')
        sd.levels, sd.render_levels = 1, 2
    wick = max((v.co for m in meshes for v in m.data.vertices if v.co.x * v.co.x + v.co.y * v.co.y < 0.025 ** 2), key=lambda c: c.z)
    tip = Vector((0, 0, wick.z * CAKE_SCALE))
    flame_m = M.emit('flame', (1.0, 0.55, 0.15), 18.0)
    fl = geo.sphere(f'{name}_flame', 0.011, tuple(tip + Vector((0, 0, 0.02))), flame_m, 16, 12, parent=root, scale=(1, 1, 2.1))
    lt = geo.light(f'{name}_flamelight', 'POINT', tuple(tip + Vector((0, 0, 0.04))), energy=6, color=(1, 0.55, 0.2), radius=0.02,
                   parent=root)
    return {'root': root, 'flame': fl, 'light': lt, 'top': tip.z, 'wick': tip}


def cake(name, loc=(0, 0, 0), parent=None, r=0.34, h=0.26):
    if p2.available('portal1/cake'):
        return _cake_game(name, loc, parent)
    root = geo.empty(name, loc, (0, 0, 0), parent)
    choc = M.pbr('choc', base=(0.045, 0.018, 0.01), rough=0.55, coat=0.3, noise_rough=0.15, noise_scale=40, bump=0.3,
                 bump_scale=80)
    cream = M.pbr('cream', base=(0.92, 0.88, 0.8), rough=0.45, sheen=0.4)
    cherry = M.pbr('cherry', base=(0.35, 0.0, 0.01), rough=0.08, coat=1.0, coat_rough=0.02)
    plate = M.pbr('plate', base=(0.9, 0.9, 0.9), rough=0.15, coat=0.5)
    geo.cyl(f'{name}_plate', r * 1.35, 0.02, 96, (0, 0, 0.01), mat=plate, parent=root, bev=0.006)
    geo.cyl(f'{name}_body', r, h, 96, (0, 0, 0.02 + h / 2), mat=choc, parent=root, bev=0.02)
    # cream rosettes around the top edge, cherries on top of them
    n = 12
    for i in range(n):
        a = 2 * math.pi * i / n
        p = (r * 0.8 * math.cos(a), r * 0.8 * math.sin(a), 0.02 + h + 0.025)
        ros = geo.sphere(f'{name}_ros{i}', 0.045, p, cream, 24, 12, parent=root, scale=(1, 1, 0.75))
        geo.sphere(f'{name}_cherry{i}', 0.028, (p[0], p[1], p[2] + 0.045), cherry, 24, 12, parent=root)
    # cream band on the side
    geo.torus(f'{name}_band', r + 0.003, 0.018, (0, 0, 0.05), mat=cream, parent=root, seg=96, rseg=12)
    # shavings
    import random
    rnd = random.Random(3)
    for i in range(40):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0, r * 0.6)
        geo.box(f'{name}_shave{i}', (0.025, 0.008, 0.004), (rr * math.cos(a), rr * math.sin(a), 0.02 + h + 0.004),
                (0, 0, rnd.uniform(0, 3.14)), choc, parent=root)
    # candle
    wax = M.pbr('candle', base=(0.9, 0.9, 0.88), rough=0.4, sheen=0.3)
    geo.cyl(f'{name}_candle', 0.012, 0.13, 24, (0, 0, 0.02 + h + 0.065), mat=wax, parent=root)
    flame_m = M.emit('flame', (1.0, 0.55, 0.15), 18.0)
    fl = geo.sphere(f'{name}_flame', 0.012, (0, 0, 0.02 + h + 0.15), flame_m, 16, 12, parent=root, scale=(1, 1, 2.1))
    lt = geo.light(f'{name}_flamelight', 'POINT', (0, 0, 0.02 + h + 0.17), energy=6, color=(1, 0.55, 0.2), radius=0.02,
                   parent=root)
    return {'root': root, 'flame': fl, 'light': lt, 'top': 0.02 + h}


# ----------------------------------------------------------------------------- turret
def half_ellipsoid(name, rx, ry, rz, side, mat=None, parent=None, loc=(0, 0, 0), seg=48, rings=24):
    """half of an ellipsoid on the side x*side >= 0 (closed with a flat cap)"""
    bm = bmesh.new()
    rowsv = []
    for j in range(rings + 1):
        v = math.pi * j / rings
        row = []
        for i in range(seg // 2 + 1):
            u = -math.pi / 2 + math.pi * i / (seg // 2)
            x = side * rx * math.sin(v) * math.cos(u)
            y = ry * math.sin(v) * math.sin(u)
            z = rz * math.cos(v)
            row.append(bm.verts.new((x, y, z)))
        rowsv.append(row)
    for j in range(rings):
        for i in range(seg // 2):
            a, b, c, d = rowsv[j][i], rowsv[j][i + 1], rowsv[j + 1][i + 1], rowsv[j + 1][i]
            vs = [a, b, c, d]
            uniq = []
            for vv in vs:
                if vv not in uniq:
                    uniq.append(vv)
            if len(set(tuple(round(k, 6) for k in vv.co) for vv in uniq)) >= 3:
                try:
                    bm.faces.new(uniq if side > 0 else list(reversed(uniq)))
                except ValueError:
                    pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    edge = [e for e in bm.edges if e.is_boundary]
    if edge:
        bmesh.ops.holes_fill(bm, edges=edge, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return geo.obj(name, me, loc, (0, 0, 0), 1, parent, mat)


TURRET_SCALE = 1.25        # v9: the game's turret is 1.11 m tall; ours was ~1.45 m and the sets are spaced for it


def _drive(arm, bone, target, frm, to_axis, rng_from, rng_to, kind='ROTATION'):
    """v9: the bone follows one channel of `target` (local space), added after its pose"""
    c = arm.pose.bones[bone].constraints.new('TRANSFORM')
    c.target = target
    c.owner_space = c.target_space = 'LOCAL'
    c.use_motion_extrapolate = True
    c.map_from = c.map_to = kind
    ax = frm.lower()
    if kind == 'ROTATION':
        setattr(c, f'from_min_{ax}_rot', rng_from[0]); setattr(c, f'from_max_{ax}_rot', rng_from[1])
        setattr(c, f'map_to_{to_axis.lower()}_from', frm)
        setattr(c, f'to_min_{to_axis.lower()}_rot', rng_to[0]); setattr(c, f'to_max_{to_axis.lower()}_rot', rng_to[1])
        c.mix_mode_rot = 'AFTER'
    else:
        setattr(c, f'from_min_{ax}', rng_from[0]); setattr(c, f'from_max_{ax}', rng_from[1])
        setattr(c, f'map_to_{to_axis.lower()}_from', frm)
        setattr(c, f'to_min_{to_axis.lower()}', rng_to[0]); setattr(c, f'to_max_{to_axis.lower()}', rng_to[1])
        c.mix_mode = 'ADD'
    return c


def _turret_game(name, loc, rot, parent, laser_len, defective=False):
    """v9 (the user: "too many simple models - use free models"): Portal 2's own turret (or the defective one), with our
    API on top: body = the aim pivot (its local x = pitch, z = yaw drive the Aim_UD / Aim_LR bones), halves = the wings
    (their x drives LFT_Wing / RT_Wing: 0.13 -> the game's 0.16 deploy), eye = a red glow on the lens, the laser and the
    eye light as before. Faces -Y like ours."""
    import math as _m
    S = TURRET_SCALE
    root = geo.empty(name, loc, rot, parent)
    _, arm, meshes = p2.copy('turret_defective' if defective else 'turret', f'{name}_m', parent=root, scale=S, action='@idle')
    piv = (0.0, -0.106 * S, 0.7 * S)
    body = geo.empty(f'{name}_body', piv, (0, 0, 0), root)
    _drive(arm, 'Aim_LR', body, 'Z', 'Y', (-_m.pi, _m.pi), (-_m.pi, _m.pi))
    _drive(arm, 'Aim_UD', body, 'X', 'X', (-_m.pi, _m.pi), (-_m.pi, _m.pi))
    halves = []
    for side, bone in ((-1, 'LFT_Wing'), (1, 'RT_Wing')):
        h = geo.empty(f'{name}_h{side}', (0, 0, 0), (0, 0, 0), body)
        _drive(arm, bone, h, 'X', 'X', (-0.13, 0.13), (-0.16, 0.16), kind='LOCATION')
        halves.append((side, h))
    red = M.emit('turret_eye', (1.0, 0.04, 0.02), 25.0)
    laser_m = M.emit('turret_laser', (1.0, 0.05, 0.02), 30.0)
    eye = geo.sphere(f'{name}_eye', 0.022 * S, (0, -0.112 * S, 0.0), red, 24, 12, parent=body, scale=(1, 0.5, 1))
    laser = geo.cyl(f'{name}_laser', 0.0035, 1.0, 8, (0, 0, 0), (_m.radians(90), 0, 0), laser_m, parent=body, smooth=False)
    laser_root = geo.empty(f'{name}_laser_root', (0, -0.125 * S, 0.0), (0, 0, 0), body)
    laser.parent = laser_root
    laser.location = (0, -0.5, 0)
    laser_root.scale = (1, 0.001, 1)
    laser.data.materials.clear()
    laser.data.materials.append(laser_m)
    lt = geo.light(f'{name}_eyelight', 'POINT', (0, -0.2 * S, 0.0), energy=0, color=(1, 0.05, 0.02), radius=0.05, parent=body)
    lt.data.use_shadow = False
    return {'root': root, 'body': body, 'halves': halves, 'eye': eye, 'laser_root': laser_root, 'light': lt,
            'laser_len': laser_len, 'arm': arm}


def turret(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, laser_len=30.0, defective=False):
    """Aperture sentry turret, faces -Y. Parts: root (on floor), body (yaw/pitch pivot), halves L/R
    (slide open along x), eye (red), laser (scale y to extend)."""
    if p2.available('turret'):
        return _turret_game(name, loc, rot, parent, laser_len, defective)
    white = M.pbr('turret_white', base=(0.88, 0.88, 0.86), rough=0.25, coat=0.8, coat_rough=0.06)
    blk = M.pbr('turret_black', base=(0.015, 0.015, 0.017), rough=0.35, metal=0.5)
    red = M.emit('turret_eye', (1.0, 0.04, 0.02), 25.0)
    laser_m = M.emit('turret_laser', (1.0, 0.05, 0.02), 30.0)
    root = geo.empty(name, loc, rot, parent)
    body = geo.empty(f'{name}_body', (0, 0, 0.95), (0, 0, 0), root)
    geo.sphere(f'{name}_core', 1.0, (0, 0.01, 0), blk, 32, 16, parent=body, scale=(0.05, 0.2, 0.46))
    halves = []
    for side in (-1, 1):
        h = geo.empty(f'{name}_h{side}', (0, 0, 0), (0, 0, 0), body)
        half_ellipsoid(f'{name}_shell{side}', 0.26, 0.23, 0.5, side, white, h)
        # gun pod inside (revealed when open)
        for k in (-1, 1):
            geo.cyl(f'{name}_barrel{side}{k}', 0.016, 0.13, 12, (side * 0.045, -0.13, 0.07 * k - 0.05),
                    (math.radians(90), 0, 0), blk, parent=body)
        halves.append((side, h))
    eye_ring = geo.torus(f'{name}_eyering', 0.042, 0.012, (0, -0.2, 0.12), (math.radians(90), 0, 0), blk, parent=body,
                         seg=32, rseg=8)
    eye = geo.sphere(f'{name}_eye', 0.034, (0, -0.205, 0.12), red, 24, 12, parent=body)
    laser = geo.cyl(f'{name}_laser', 0.0035, 1.0, 8, (0, 0, 0), (math.radians(90), 0, 0), laser_m, parent=body,
                    smooth=False)
    laser_root = geo.empty(f'{name}_laser_root', (0, -0.23, 0.12), (0, 0, 0), body)
    laser.parent = laser_root
    laser.location = (0, -0.5, 0)
    laser_root.scale = (1, 0.001, 1)
    laser.data.materials.clear()
    laser.data.materials.append(laser_m)
    lt = geo.light(f'{name}_eyelight', 'POINT', (0, -0.3, 0.12), energy=0, color=(1, 0.05, 0.02), radius=0.05,
                   parent=body)
    lt.data.use_shadow = False
    # tripod legs
    for k, a in enumerate((90, 215, 325)):
        ar = math.radians(a)
        top = Vector((0.08 * math.cos(ar), 0.08 * math.sin(ar), 0.55))
        foot = Vector((0.42 * math.cos(ar), 0.42 * math.sin(ar), 0.0))
        knee = top.lerp(foot, 0.45) + Vector((0, 0, 0.12))
        geo.curve_tube(f'{name}_leg{k}', [tuple(top), tuple(knee), tuple(foot)], radius=0.018, mat=blk, parent=root)
        geo.sphere(f'{name}_foot{k}', 0.03, tuple(foot), blk, 12, 8, parent=root)
    return {'root': root, 'body': body, 'halves': halves, 'eye': eye, 'laser_root': laser_root, 'light': lt,
            'laser_len': laser_len}


# ----------------------------------------------------------------------------- pictograms (Aperture signage style)
def _circle_pts(cx, cy, r, n=40, a0=0.0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]


def _rrect(x0, y0, x1, y1, r, n=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi),
                       (x1 - r, y0 + r, 1.5 * math.pi)):
        for i in range(n + 1):
            a = a0 + (math.pi / 2) * i / n
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _quad_between(p, q, w):
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    n = Vector((-d.y, d.x)) * (w / 2)
    return [tuple(p + n), tuple(p - n), tuple(q - n), tuple(q + n)]


def pictogram(name, kind='chell', h=1.0, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, depth=0.02):
    """flat Aperture-sign figure in the XY plane (facing +Z), feet at y=0. kind: chell | caroline"""
    root = geo.empty(name, loc, rot, parent)
    shapes = []
    shapes.append(_circle_pts(0, 0.86 * h, 0.082 * h))
    # torso
    shapes.append([(-0.13 * h, 0.745 * h), (0.13 * h, 0.745 * h), (0.1 * h, 0.47 * h), (-0.1 * h, 0.47 * h)])
    # arms
    for sx in (-1, 1):
        shapes.append(_quad_between((sx * 0.155 * h, 0.72 * h), (sx * 0.19 * h, 0.47 * h), 0.055 * h))
    if kind == 'caroline':
        shapes.append([(-0.1 * h, 0.47 * h), (0.1 * h, 0.47 * h), (0.17 * h, 0.2 * h), (-0.17 * h, 0.2 * h)])  # skirt
        for sx in (-1, 1):
            shapes.append(_quad_between((sx * 0.05 * h, 0.2 * h), (sx * 0.05 * h, 0.02 * h), 0.045 * h))
        # 60s bob: a wider half-dome over the head with flipped ends
        hair = _circle_pts(0, 0.865 * h, 0.105 * h, 30, -0.15, math.pi + 0.15)
        hair += [(-0.125 * h, 0.83 * h), (-0.1 * h, 0.8 * h), (0.1 * h, 0.8 * h), (0.125 * h, 0.83 * h)]
        shapes.append(hair[::-1] if False else hair)
    else:
        for sx in (-1, 1):
            shapes.append(_quad_between((sx * 0.055 * h, 0.47 * h), (sx * 0.06 * h, 0.03 * h), 0.075 * h))
            # long-fall boot heel springs
            shapes.append(_quad_between((sx * 0.06 * h - 0.035 * h, 0.1 * h), (sx * 0.06 * h - 0.05 * h, 0.0), 0.02 * h))
        # ponytail
        shapes.append(_circle_pts(0.1 * h, 0.9 * h, 0.035 * h, 20))
    obs = []
    for i, pts in enumerate(shapes):
        obs.append(geo.poly_extrude(f'{name}_p{i}', pts, depth, (0, 0, 0), (0, 0, 0), mat, root))
    return root, obs


# ----------------------------------------------------------------------------- cubes
def _heart_pts(s, n=48):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x * s / 17, y * s / 17 + 0.08 * s))
    return pts[::-1]


def _scorched(name, base, amount, scale, rough):
    """v9: a pale surface with soot in patches (amount: share of the surface sooted, 0..1)"""
    if name in M._CACHE:
        return M._CACHE[name]
    m, nt, out = M._new(name)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 9
    nz.inputs['Roughness'].default_value = 0.66
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    el[0].position = 0.28 + 0.25 * amount
    el[0].color = (0.025, 0.02, 0.018, 1)
    el[1].position = el[0].position + 0.14
    el[1].color = tuple(base) + (1,)
    Lk(nz.outputs['Fac'], cr.inputs['Fac'])
    p = N.new('ShaderNodeBsdfPrincipled')
    Lk(cr.outputs['Color'], p.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange')
    rr.inputs['From Min'].default_value = el[0].position
    rr.inputs['From Max'].default_value = el[1].position
    rr.inputs['To Min'].default_value = 0.85
    rr.inputs['To Max'].default_value = rough
    Lk(nz.outputs['Fac'], rr.inputs['Value'])
    Lk(rr.outputs['Result'], p.inputs['Roughness'])
    p.inputs['Metallic'].default_value = 0.2
    Lk(p.outputs[0], out.inputs['Surface'])
    M._CACHE[name] = m
    return m


def storage_cube(name, size=0.64, companion=False, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, burnt=False):
    """Weighted Storage Cube (companion=True: pink hearts). Origin at the cube center.
    v9: Portal 2's own cube model when it is there (0.679 m in the game; scaled to `size`); burnt = sooted in patches."""
    if p2.available('metal_box'):
        root = geo.empty(name, loc, rot, parent)
        _, _, meshes = p2.copy('metal_box_companion' if companion else 'metal_box', f'{name}_m', parent=root, scale=size / 0.6788)
        if burnt:
            p2.soot(meshes, 'burnt')
        return root
    root = geo.empty(name, loc, rot, parent)
    # v9 (G14, the user: "the cube's material is not like the game's"): the game's cube is pale grey - light panels and
    # corner brackets over a mid-grey body, pink hearts. v8's burnt cube was charred black all over; the one the game
    # throws out of the shed is the same pale cube, singed: soot in patches, the hearts still pink.
    if burnt:
        body_m = _scorched('cube_burnt', (0.42, 0.42, 0.43), 0.5, 2.6, 0.5)
        plate_m = _scorched('cube_burnt_plate', (0.7, 0.7, 0.69), 0.42, 3.4, 0.42)
        heart_m = M.pbr('heart_burnt', base=(0.75, 0.32, 0.45), rough=0.5, emit=(1.0, 0.45, 0.62), emit_str=0.45)
    else:
        body_m = M.pbr('cube_body', base=(0.4, 0.41, 0.43), rough=0.38, metal=0.25, noise_rough=0.08, noise_scale=20)
        plate_m = M.pbr('cube_plate', base=(0.8, 0.81, 0.82), rough=0.32, coat=0.3)
        heart_m = M.pbr('heart_pink', base=M.PINK, rough=0.3, coat=0.6, emit=M.PINK, emit_str=1.5)
    s = size
    geo.box(f'{name}_core', (s * 0.94, s * 0.94, s * 0.94), (0, 0, 0), mat=body_m, bev=s * 0.06, seg=3, parent=root)
    # corner caps
    for cx in (-1, 1):
        for cy in (-1, 1):
            for cz in (-1, 1):
                geo.box(f'{name}_cap{cx}{cy}{cz}', (s * 0.3,) * 3, (cx * s * 0.36, cy * s * 0.36, cz * s * 0.36),
                        mat=plate_m, bev=s * 0.05, seg=2, parent=root)
    # face plates (+ hearts)
    faces = [((1, 0, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)),
             ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]
    for i, (n, up) in enumerate(faces):
        n, up = Vector(n), Vector(up)
        x = up.cross(n)
        rot_f = geo.axes_rot(tuple(x), tuple(up))
        c = n * (s * 0.47)
        geo.cyl(f'{name}_disc{i}', s * 0.2, s * 0.03, 48, tuple(c), rot_f, plate_m, parent=root)
        if companion:
            geo.poly_extrude(f'{name}_heart{i}', _heart_pts(s * 0.13), s * 0.012, tuple(n * (s * 0.488)), rot_f, heart_m,
                             root)
    return root


# ----------------------------------------------------------------------------- personality core
def core(name, eye=(0.2, 0.55, 1.0), loc=(0, 0, 0), rot=(0, 0, 0), parent=None, r=0.45):
    """Personality core: metal sphere, two handle rings, a big optic (faces -Y).
    v9: Portal 2's own model when it is there - Wheatley (blue eye) or a core skin picked by the eye colour (green,
    yellow/orange, purple); the game's core faces +X, so it is turned to face -Y; scaled to diameter 2r."""
    if p2.available('personality_sphere'):
        r_, g_, b_ = eye
        if b_ > 0.6 and b_ >= r_:
            model = 'personality_sphere' if r_ < 0.5 else 'personality_core_skin3'
        elif r_ > 0.6 and b_ < 0.4:
            model = 'personality_core_skin2'
        else:
            model = 'personality_core_skin1'
        root = geo.empty(name, loc, rot, parent)
        p2.copy(model, f'{name}_m', rot=(0, 0, -math.pi / 2), parent=root, scale=2 * r / 0.72, action='@BindPose')
        geo.light(f'{name}_eyelight', 'POINT', (0, -r * 1.3, 0), energy=15, color=eye, radius=0.1, parent=root)
        return root
    root = geo.empty(name, loc, rot, parent)
    shell = M.pbr('core_shell', base=(0.55, 0.57, 0.6), rough=0.28, metal=0.9, noise_rough=0.1, noise_scale=10)
    dark = M.pbr('core_dark', base=(0.03, 0.03, 0.035), rough=0.4, metal=0.5)
    geo.sphere(f'{name}_shell', r, (0, 0, 0), shell, 48, 24, parent=root)
    geo.torus(f'{name}_band', r * 1.01, r * 0.06, (0, 0, 0), (math.radians(90), 0, 0), dark, parent=root, seg=64, rseg=10)
    for sx in (-1, 1):
        h = geo.torus(f'{name}_handle{sx}', r * 0.75, r * 0.07, (sx * r * 0.62, 0, 0), (0, math.radians(90), 0), shell,
                      parent=root, seg=48, rseg=10)
    geo.cyl(f'{name}_socket', r * 0.5, r * 0.1, 48, (0, -r * 0.9, 0), (math.radians(90), 0, 0), dark, parent=root)
    eyem = M.emit(f'{name}_eye', eye, 10.0)
    geo.sphere(f'{name}_optic', r * 0.26, (0, -r * 0.92, 0), eyem, 32, 16, parent=root, scale=(1, 0.4, 1))
    lt = geo.light(f'{name}_eyelight', 'POINT', (0, -r * 1.3, 0), energy=15, color=eye, radius=0.1, parent=root)
    return root


# ----------------------------------------------------------------------------- instancing (v7)
# ----------------------------------------------------------------------------- v10 (G17): the chamber's security cameras
CAM_LENS = (0.3, 0.86, 1.0)     # the cyan of the cameras round GLaDOS's chamber in the game (records/feedback_on_v9/37)


def _beam_mesh(length=12.0):
    """a thin cone along +Z from the origin (shared by every line of sight)"""
    me = bpy.data.meshes.get('cam_beam')
    if me is not None:
        return me
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=0.004, radius2=0.03, depth=length)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, length / 2))
    me = bpy.data.meshes.new('cam_beam')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _beam_mat(length=12.0):
    """a camera's line of sight in the haze: additive cyan, nothing at the lens, fading out along its length, soft at the
    edges; its strength is the object's colour alpha (keyed per camera)"""
    if 'cam_beam_m' in M._CACHE:
        return M._CACHE['cam_beam_m']
    m, nt, out = M._new('cam_beam_m')
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    Lk(tc.outputs['Object'], sp.inputs[0])

    def rng(a, b, lo, hi):
        r = N.new('ShaderNodeMapRange')
        r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = a, b
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = lo, hi
        Lk(sp.outputs['Z'], r.inputs['Value'])
        return r.outputs['Result']

    def mul(a, b):
        n = N.new('ShaderNodeMath')
        n.operation = 'MULTIPLY'
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                Lk(v, n.inputs[k])
        return n.outputs[0]
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    edge = N.new('ShaderNodeMath')
    edge.operation = 'SUBTRACT'
    edge.inputs[0].default_value = 1.0
    Lk(lw.outputs['Facing'], edge.inputs[1])
    oi = N.new('ShaderNodeObjectInfo')
    a = mul(mul(rng(0.3, 0.9, 0.0, 1.0), rng(1.0, length, 1.0, 0.0)), mul(edge.outputs[0], oi.outputs['Alpha']))
    em = N.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = CAM_LENS + (1,)
    Lk(mul(a, 0.5), em.inputs['Strength'])
    tr = N.new('ShaderNodeBsdfTransparent')
    add = N.new('ShaderNodeAddShader')
    Lk(tr.outputs[0], add.inputs[0])
    Lk(em.outputs[0], add.inputs[1])
    Lk(add.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    M._CACHE['cam_beam_m'] = m
    return m


def camera_rim(name, recv, loc, energy, color=(0.72, 0.86, 1.0), radius=1.5):
    """a light for the cameras only (light linking: `recv` holds their meshes) - it draws their bodies out of the dark
    without lifting the room: no haze glow, no glints on the floor"""
    lt = geo.light(name, 'POINT', loc, energy=energy, color=color, radius=radius, shadow=False)
    lt.data.volume_factor = 0.0
    lt.light_linking.receiver_collection = recv
    return lt


def companion_heart(root):
    """v10 (G20): the game cube's hearts light up - emission where its texture is pink, times the value node 'HEART'
    (key nodes["HEART"].outputs[0].default_value on the node trees this returns)"""
    nts, done = [], {}
    for ob in root.children_recursive:
        if ob.type != 'MESH':
            continue
        for k, slot in enumerate(ob.material_slots):
            m = slot.material
            if m is None or not m.use_nodes:
                continue
            if m.name not in done:
                m2 = m.copy()
                nt = m2.node_tree
                bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bs is None or not bs.inputs['Base Color'].links:
                    done[m.name] = m
                    continue
                col = bs.inputs['Base Color'].links[0].from_socket
                sp = nt.nodes.new('ShaderNodeSeparateColor')
                nt.links.new(col, sp.inputs[0])
                d = nt.nodes.new('ShaderNodeMath')
                d.operation = 'SUBTRACT'
                nt.links.new(sp.outputs[0], d.inputs[0])
                nt.links.new(sp.outputs[1], d.inputs[1])
                mk = nt.nodes.new('ShaderNodeMapRange')
                mk.interpolation_type = 'SMOOTHSTEP'
                mk.inputs['From Min'].default_value, mk.inputs['From Max'].default_value = 0.2, 0.42
                nt.links.new(d.outputs[0], mk.inputs['Value'])
                hv = nt.nodes.new('ShaderNodeValue')
                hv.name = 'HEART'
                hv.outputs[0].default_value = 1.5
                st = nt.nodes.new('ShaderNodeMath')
                st.operation = 'MULTIPLY'
                nt.links.new(mk.outputs['Result'], st.inputs[0])
                nt.links.new(hv.outputs[0], st.inputs[1])
                nt.links.new(col, bs.inputs['Emission Color'])
                nt.links.new(st.outputs[0], bs.inputs['Emission Strength'])
                done[m.name] = m2
                nts.append(nt)
            slot.link = 'OBJECT'
            ob.material_slots[k].material = done[m.name]
    return nts


def security_cameras(tag, spots, focus, b0, b1, power=None, vis=None, beam=None, hang=None, recv=None, lens=18.0, beam_size=(1.0, 1.0)):
    """the game's security cameras (assets/portal2/security_camera.blend) on a wall, each turning its own pan and tilt
    joints to look at focus(b, i) - a world point per camera and beat, so a change of subject can roll through them as a
    wave. spots: [(position, inward direction)]. power(b, i) -> 0..1 dims its lens (powering down). Returns the roots.
    v10 (G19): beam {i: fn(b) -> 0..1} gives those cameras a faint line of sight toward what they look at; hang (a
    height) puts each on a rod from above instead of a wall; recv: a collection their meshes also join (a light of
    their own, see camera_rim); lens: the strength of the lens glow (lower for cameras close to ours).
    beam_size: radius and length multipliers; the default preserves the existing S17 sight lines."""
    if not p2.available('security_camera'):
        return []
    roots = []
    lens_m = None
    for i, (pos, n) in enumerate(spots):
        n = Vector((n[0], n[1], 0)).normalized()
        yaw = math.atan2(n.x, -n.y)                         # the model hangs off its plate toward -Y
        root, arm, meshes = p2.copy('security_camera', f'{tag}{i}', tuple(pos), (0, 0, yaw))
        if arm.animation_data:
            arm.animation_data.action = None
        tgt = geo.empty(f'{tag}{i}_tgt', tuple(Vector(pos) + n * 5.0))
        anim.set_seg(tgt, 'location', b0, b1, lambda b, i=i: tuple(focus(b, i)))
        for bone, lock in (('LR_Rot1', 'LOCK_Y'), ('UD_Rot1', 'LOCK_X')):
            c = arm.pose.bones[bone].constraints.new('LOCKED_TRACK')
            c.target, c.lock_axis, c.track_axis = tgt, lock, 'TRACK_Z'
        extra = []
        if beam and i in beam:
            piv = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(yaw, 4, 'Z') @ arm.data.bones['UD_Rot1'].head_local
            bo = geo.obj(f'{tag}{i}_beam', _beam_mesh(), tuple(piv), (0, 0, 0), 1, None, mat=_beam_mat())
            bo.scale = (beam_size[0], beam_size[0], beam_size[1])
            bo.visible_shadow = False
            c = bo.constraints.new('DAMPED_TRACK')
            c.target, c.track_axis = tgt, 'TRACK_Z'
            anim.set_seg(bo, 'color', b0, b1, lambda b, f=beam[i]: (1.0, 1.0, 1.0, f(b)), init=(1.0, 1.0, 1.0, 0.0))
            extra.append(bo)
        if hang is not None:
            p = Vector(pos) - n * 0.05
            extra.append(geo.cyl(f'{tag}{i}_rod', 0.028, hang - p.z, 10, (p.x, p.y, (hang + p.z) / 2), mat=M.black_metal()))
            extra.append(geo.box(f'{tag}{i}_plate', (0.34, 0.05, 0.34), tuple(p), (0, 0, yaw), M.black_metal()))
        if recv is not None:
            for ob in meshes:
                recv.objects.link(ob)
        # the lens glows cyan (the texture's alpha is the glow mask); its own copy so it can power down on its own
        for ob in meshes:
            for k, slot in enumerate(ob.material_slots):
                m = slot.material
                if m is None or m.name.split('.')[0] != 'camera':
                    continue
                m2 = m.copy()
                nt = m2.node_tree
                bs = nt.nodes['vertexlitgeneric']
                rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = CAM_LENS + (1,)
                pw = nt.nodes.new('ShaderNodeValue'); pw.name = 'PWR'; pw.outputs[0].default_value = 1.0
                mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
                alpha = nt.nodes['$basetexture'].outputs['Alpha']
                nt.links.new(alpha, mul.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[1])
                st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = lens
                nt.links.new(mul.outputs[0], st.inputs[0])
                nt.links.new(rgb.outputs[0], bs.inputs['Emission Color'])
                nt.links.new(st.outputs[0], bs.inputs['Emission Strength'])
                slot.link = 'OBJECT'
                ob.material_slots[k].material = m2
                if power is not None:
                    anim.set_seg(nt, 'nodes["PWR"].outputs[0].default_value', b0, b1, lambda b, i=i: power(b, i), init=1.0)
        if vis is not None:
            for o in [root, tgt] + extra + list(root.children_recursive):
                if not o.get('_always'):
                    o['_vis_range'] = vis
        roots.append(root)
    return roots


def ring_spots(center, radius, zs, per_ring, skip=None, phase=0.37):
    """camera spots round a cylindrical wall: rings at heights zs, per_ring each, staggered ring to ring; skip(a) -> True
    leaves a gap (doors, the way the camera comes in)"""
    out = []
    for r, z in enumerate(zs):
        for k in range(per_ring):
            a = 2 * math.pi * (k + phase * r) / per_ring
            if skip is not None and skip(a):
                continue
            d = Vector((math.cos(a), math.sin(a), 0))
            out.append((Vector((center[0], center[1], z)) + d * radius, -d))
    return out


def proto(name, build):
    """build a prop into its own collection that is NOT in the scene: it is only ever seen through instances"""
    coll = bpy.data.collections.new(name)
    prev = (geo._COLL[0], geo._REG[0])
    geo.use_collection(coll, [])
    build()
    geo.use_collection(*prev)
    return coll


def instance(name, coll, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    ob = geo.empty(name, loc, rot, parent, scale=scale)
    ob.instance_type = 'COLLECTION'
    ob.instance_collection = coll
    return ob


def turret_proto(name, phase=0.0, defective=False, sway=(204, 213)):
    """a turret for crowds: no laser and no light (its eye's glow is enough), a bigger eye, a slow sing-along sway
    between the beats in `sway` (None: still). defective: no white shell - the frame and the insides show."""
    frame = M.pbr('defect_frame', base=(0.05, 0.05, 0.055), rough=0.45, metal=0.7)

    def build():
        game = p2.available('turret')
        t = turret(name + '_t', (0, 0, 0), (0, 0, 0), defective=defective and game)
        for ob in [t['light']] + [o for o in t['root'].children_recursive if 'laser' in o.name]:
            bpy.data.objects.remove(ob, do_unlink=True)
        t['eye'].scale = (1.8, 1.8, 1.8) if not game else (1.8, 0.9, 1.8)
        if defective and not game:
            for ob in t['root'].children_recursive:
                if ob.type == 'MESH' and ob.data.materials and ob.data.materials[0] is not None and ob.data.materials[0].name.startswith('turret_white'):
                    ob.data = ob.data.copy()
                    ob.data.materials[0] = frame
                    wf = ob.modifiers.new('ribs', 'WIREFRAME')
                    wf.thickness = 0.014
                    wf.use_replace = True
        if sway is not None and defective:
            anim.set_seg(t['body'], 'rotation_euler', sway[0], sway[1], lambda b, ph=int(phase): (0.12 * E.fbm(b * 1.6, 3 + ph), 0.08 * E.fbm(b * 1.1, 9 + ph),
                                                                                   0.3 * E.fbm(b, 5 + ph)))
        elif sway is not None:
            anim.set_seg(t['body'], 'rotation_euler', sway[0], sway[1], lambda b: (0.05 * math.sin(2 * math.pi * (b / 2 + phase)), 0,
                                                                                   0.08 * math.sin(2 * math.pi * (b / 4 + phase))))
    return proto(name, build)


def nla_clips(arm, model, clips, base=None, src_fps=30.0):
    """v10 (G18/G34): the game's own acting on an NLA stack. base: an action of `model` looped under everything; clips:
    [(beat, action, blend frames)], each on a track of its own (they may overlap), played at the speed they were made
    for (src_fps), faded in and out over `blend` frames. Returns the strips."""
    from .tb import fr, FPS
    lib = p2._load(model)
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    k = FPS / src_fps
    out = []
    if base:
        st = ad.nla_tracks.new().strips.new(f'{arm.name}_base', 0, lib['actions'][base])
        st.scale = k
        st.repeat = 400.0
        st.extrapolation = 'HOLD'
        out.append(st)
    for i, (b, name, blend) in enumerate(clips):
        st = ad.nla_tracks.new().strips.new(f'{arm.name}_c{i}', int(round(fr(b))), lib['actions'][name])
        st.scale = k
        st.extrapolation = 'NOTHING'
        st.use_auto_blend = False
        st.blend_in = st.blend_out = blend
        out.append(st)
    return out


_PH = {}


def ph_plant(asset, obj):
    """round 2 (H6): a scanned CC0 plant (Poly Haven, already in assets/cc0/polyhaven) as a prototype collection for
    instance(). Its foliage material is rebuilt for EEVEE as in the surface's trees: thin translucent leaves, true alpha
    holes. Returns None when the file is not there."""
    import os
    key = (asset, obj)
    if key in _PH:
        return _PH[key]
    base = os.path.join(ASSETS, 'cc0', 'polyhaven', asset)
    path = os.path.join(base, f'{asset}_2k.blend')
    if not os.path.isfile(path):
        _PH[key] = None
        return None
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [obj] if obj in src.objects else []
    ob = next((o for o in dst.objects if o is not None), None)
    if ob is None:
        _PH[key] = None
        return None
    for m in ob.data.materials:
        if m is None or m.get('_ph_done'):
            continue
        m['_ph_done'] = True
        nt = m.node_tree
        for nd in nt.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image and nd.image.filepath.startswith('//'):
                nd.image.filepath = os.path.join(base, nd.image.filepath[2:])
        group = next((n for n in nt.nodes if n.type == 'GROUP'), None)
        if group is None or not all(k in group.inputs and group.inputs[k].links for k in ('Diffuse', 'Alpha')):
            continue
        N, Lk = nt.nodes, nt.links.new
        get = lambda k: group.inputs[k].links[0].from_socket if k in group.inputs and group.inputs[k].links else None
        diffuse, rough, normal, alpha = get('Diffuse'), get('Rough'), get('Normal'), get('Alpha')
        diffuse.node.image.colorspace_settings.name = 'sRGB'
        for socket in (rough, normal, alpha):
            if socket is not None and getattr(socket.node, 'image', None) is not None and socket.node is not diffuse.node:
                socket.node.image.colorspace_settings.name = 'Non-Color'
        pr = N.new('ShaderNodeBsdfPrincipled')
        Lk(diffuse, pr.inputs['Base Color'])
        if rough is not None:
            Lk(rough, pr.inputs['Roughness'])
        pr.inputs['Specular IOR Level'].default_value = 0.25
        thin = N.new('ShaderNodeBsdfTranslucent')
        Lk(diffuse, thin.inputs['Color'])
        if normal is not None:
            nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.55
            Lk(normal, nm.inputs['Color']); Lk(nm.outputs['Normal'], pr.inputs['Normal']); Lk(nm.outputs['Normal'], thin.inputs['Normal'])
        leaf = N.new('ShaderNodeMixShader'); leaf.inputs[0].default_value = 0.35
        Lk(pr.outputs[0], leaf.inputs[1]); Lk(thin.outputs[0], leaf.inputs[2])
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
    _PH[key] = proto(f'ph_{obj}', build)
    return _PH[key]
