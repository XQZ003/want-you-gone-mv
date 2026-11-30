"""Procedural geometry helpers. New objects link into the current set's collection."""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

_COLL = [None]
_REG = [None]   # list collecting objects of the current set


def use_collection(coll, registry):
    _COLL[0] = coll
    _REG[0] = registry


def link(ob):
    coll = _COLL[0] or bpy.context.scene.collection
    coll.objects.link(ob)
    if _REG[0] is not None:
        _REG[0].append(ob)
    return ob


def obj(name, data, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None, mat=None):
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale if not isinstance(scale, (int, float)) else (scale, scale, scale)
    if parent is not None:
        ob.parent = parent
    if mat is not None and data is not None and hasattr(data, 'materials'):
        if isinstance(mat, (list, tuple)):
            for m in mat:
                data.materials.append(m)
        else:
            data.materials.append(mat)
    return link(ob)


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=1.0):
    ob = obj(name, None, loc, rot, scale, parent)
    ob.empty_display_size = 0.2
    return ob


def _mesh_from_bm(name, bm, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return me


def bevel(ob, width=0.02, segments=3, angle=35, harden=True):
    md = ob.modifiers.new('bevel', 'BEVEL')
    md.width = width
    md.segments = segments
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle)
    md.harden_normals = harden
    md.miter_outer = 'MITER_ARC'
    if harden:
        for p in ob.data.polygons:
            p.use_smooth = True
    return md


def subsurf(ob, levels=2):
    md = ob.modifiers.new('subd', 'SUBSURF')
    md.levels = levels
    md.render_levels = levels
    for p in ob.data.polygons:
        p.use_smooth = True
    return md


def box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bev=0.0, seg=3, parent=None, origin=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + origin[0], v.co.y * size[1] + origin[1], v.co.z * size[2] + origin[2]))
    ob = obj(name, _mesh_from_bm(name, bm), loc, rot, 1, parent, mat)
    if bev > 0:
        bevel(ob, bev, seg)
    return ob


def cyl(name, r=0.5, h=1.0, verts=64, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bev=0.0, seg=3, parent=None,
        r2=None, cap=True, smooth=True, z0=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if z0 is not None:
        for v in bm.verts:
            v.co.z += z0 + h / 2
    me = _mesh_from_bm(name, bm)
    ob = obj(name, me, loc, rot, 1, parent, mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bev > 0:
        bevel(ob, bev, seg, angle=40)
    return ob


def sphere(name, r=0.5, loc=(0, 0, 0), mat=None, seg=64, rings=32, parent=None, scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    me = _mesh_from_bm(name, bm, smooth=True)
    return obj(name, me, loc, rot, scale, parent, mat)


def torus(name, R=1.0, r=0.1, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, seg=96, rseg=24, parent=None):
    bm = bmesh.new()
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(rseg):
            a, b = verts[i][j], verts[(i + 1) % seg][j]
            c, d = verts[(i + 1) % seg][(j + 1) % rseg], verts[i][(j + 1) % rseg]
            bm.faces.new((a, b, c, d))
    me = _mesh_from_bm(name, bm, smooth=True)
    return obj(name, me, loc, rot, 1, parent, mat)


def ring(name, r_in, r_out, depth=0.02, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, seg=128, parent=None, bev=0.0):
    """flat annulus extruded along z (centered)"""
    bm = bmesh.new()
    top_o, top_i, bot_o, bot_i = [], [], [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c, s = math.cos(a), math.sin(a)
        top_o.append(bm.verts.new((r_out * c, r_out * s, depth / 2)))
        top_i.append(bm.verts.new((r_in * c, r_in * s, depth / 2)))
        bot_o.append(bm.verts.new((r_out * c, r_out * s, -depth / 2)))
        bot_i.append(bm.verts.new((r_in * c, r_in * s, -depth / 2)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((top_i[i], top_o[i], top_o[j], top_i[j]))
        bm.faces.new((bot_i[j], bot_o[j], bot_o[i], bot_i[i]))
        bm.faces.new((top_o[i], bot_o[i], bot_o[j], top_o[j]))
        bm.faces.new((top_i[j], bot_i[j], bot_i[i], top_i[i]))
    me = _mesh_from_bm(name, bm)
    ob = obj(name, me, loc, rot, 1, parent, mat)
    if bev > 0:
        bevel(ob, bev, 2, angle=60)
    else:
        for p in me.polygons:
            p.use_smooth = False
    return ob


def plane(name, w=1.0, h=1.0, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, sub=0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=max(1, sub), y_segments=max(1, sub), size=0.5)
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= h
    me = _mesh_from_bm(name, bm)
    uv = me.uv_layers.new(name='UVMap')
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x / w + 0.5, co.y / h + 0.5)
    return obj(name, me, loc, rot, 1, parent, mat)


def poly_extrude(name, pts, depth=0.05, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, bev=0.0, seg=2,
                 center_z=True):
    """2D polygon (list of (x,y), CCW) extruded along z"""
    bm = bmesh.new()
    z0 = -depth / 2 if center_z else 0.0
    top = [bm.verts.new((x, y, z0 + depth)) for x, y in pts]
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = _mesh_from_bm(name, bm)
    ob = obj(name, me, loc, rot, 1, parent, mat)
    if bev > 0:
        bevel(ob, bev, seg, angle=30)
    return ob


def tiles(name, nx, ny, tile=1.0, gap=0.03, depth=0.08, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None,
          skip=None, bev=0.012, jitter=0.0, seed=1, tile_h=None):
    """a wall of beveled square panels in the XY plane, facing +Z, centered"""
    import random
    rnd = random.Random(seed)
    th = tile if tile_h is None else tile_h
    bm = bmesh.new()
    W, H = nx * tile, ny * th
    for i in range(nx):
        for j in range(ny):
            if skip and skip(i, j):
                continue
            x0 = -W / 2 + i * tile + gap / 2
            y0 = -H / 2 + j * th + gap / 2
            x1, y1 = x0 + tile - gap, y0 + th - gap
            dz = rnd.uniform(-jitter, jitter)
            res = bmesh.ops.create_cube(bm, size=1.0)
            for v in res['verts']:
                v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                               -depth / 2 + dz + v.co.z * depth))
    me = _mesh_from_bm(name, bm)
    ob = obj(name, me, loc, rot, 1, parent, mat)
    if bev > 0:
        bevel(ob, bev, 2, angle=40)
    return ob


def curve_tube(name, pts, radius=0.05, loc=(0, 0, 0), mat=None, parent=None, res=12, closed=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = res // 2
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1)
    sp.use_cyclic_u = closed
    sp.use_smooth = True
    ob = obj(name, cu, loc, (0, 0, 0), 1, parent, mat)
    return ob


def set_mat(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)


def look_rot(direction, up=(0, 0, 1)):
    """Euler for an object whose local -Z looks along `direction` (camera/light convention)"""
    d = Vector(direction).normalized()
    return d.to_track_quat('-Z', 'Y').to_euler()


def face_rot(normal):
    """Euler rotating local +Z to `normal`"""
    return Vector(normal).normalized().to_track_quat('Z', 'Y').to_euler()


def light(name, kind='AREA', loc=(0, 0, 0), rot=(0, 0, 0), energy=100, color=(1, 1, 1), size=1.0, size_y=None,
          spot=45, blend=0.3, parent=None, shadow=True, radius=0.1, spread=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    ld.use_shadow = shadow
    if kind == 'AREA':
        ld.size = size
        ld.shape = 'DISK'
        if size_y is not None:
            ld.shape = 'RECTANGLE'
            ld.size_y = size_y
        if spread is not None:
            ld.spread = math.radians(spread)
    elif kind == 'SPOT':
        ld.spot_size = math.radians(spot)
        ld.spot_blend = blend
        ld.shadow_soft_size = radius
    elif kind == 'POINT':
        ld.shadow_soft_size = radius
    elif kind == 'SUN':
        ld.angle = math.radians(size)
    return obj(name, ld, loc, rot, 1, parent)


def axes_rot(x, y):
    """Euler for an object whose local X,Y axes map to world vectors x,y (Z = x cross y)"""
    x = Vector(x).normalized()
    y = Vector(y).normalized()
    z = x.cross(y).normalized()
    y = z.cross(x).normalized()
    return Matrix((x, y, z)).transposed().to_euler()
