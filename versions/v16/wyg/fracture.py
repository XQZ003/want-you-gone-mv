"""Build rigid Voronoi fragments from the current evaluated pose, in root space."""

from math import prod
from random import Random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import geo, mat

_CUT_FACE = 'wyg_fracture_cut'
_CUT_EDGE = 'wyg_fracture_cut_edge'


def _bounds(vertices):
    coords = [v.co[:] for v in vertices]
    axes = tuple(zip(*coords))
    return Vector(tuple(map(min, axes))), Vector(tuple(map(max, axes)))


def _source(ob, depsgraph, to_root, materials):
    evaluated = ob.evaluated_get(depsgraph)
    original_slots = tuple(ob.material_slots)
    # Each BMesh owns a copy. Never cut or change slots on the shared game mesh.
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        slots = tuple(original_slots[i].material if i < len(original_slots)
                      and original_slots[i].link == 'OBJECT' else (material and material.original)
                      for i, material in enumerate(mesh.materials)) or (None,)
        offset = materials.setdefault(slots, sum(map(len, materials)))
        transform = to_root @ evaluated.matrix_world
        bm.transform(transform)
        if transform.is_negative:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        for face in bm.faces:
            face.material_index += offset
    finally:
        evaluated.to_mesh_clear()
    if not bm.faces:
        bm.free()
        return None

    lower, upper = _bounds(bm.verts)
    tolerance = max((upper - lower).length * 1e-6, 1e-8)
    seam = [v for v in bm.verts if v.is_boundary]
    if seam:
        bmesh.ops.remove_doubles(bm, verts=seam, dist=tolerance)
    bm.normal_update()
    bm.faces.layers.int.new(_CUT_FACE)
    bm.edges.layers.int.new(_CUT_EDGE)
    return bm, lower, upper


def _back_open_shell(bm, lower, upper, cut_slot):
    """Give open components an inward backing so a cut exposes a real rim."""
    pending = [f for e in bm.edges if not e.is_manifold for f in e.link_faces]
    open_faces = set()
    while pending:
        face = pending.pop()
        if face in open_faces:
            continue
        open_faces.add(face)
        pending.extend(other for e in face.edges for other in e.link_faces
                       if other not in open_faces)
    if not open_faces:
        return

    # Select faces in mesh order to make duplication and face winding reproducible.
    ordered = [f for f in bm.faces if f in open_faces]
    original_faces = set(bm.faces)
    thickness = (upper - lower).length * 0.022
    # Mitering along almost coincident faces can send backing vertices far
    # from the shell. Give each duplicate the original vertex's offset limit.
    vertex_id = bm.verts.layers.int.new('fracture_backing_source')
    origins = [v.co.copy() for v in bm.verts]
    for i, vert in enumerate(bm.verts):
        vert[vertex_id] = i
    added = bmesh.ops.solidify(bm, geom=ordered, thickness=thickness)['geom']
    for vert in (element for element in added if isinstance(element, bmesh.types.BMVert)):
        origin = origins[vert[vertex_id]]
        offset = vert.co - origin
        if offset.length > thickness * 1.4:
            vert.co = origin + offset.normalized() * thickness * 1.4
        for axis in range(3):
            vert.co[axis] = min(max(vert.co[axis], lower[axis]), upper[axis])
    bm.verts.layers.int.remove(vertex_id)
    for face in bm.faces:
        if face not in original_faces:
            face.material_index = cut_slot
            face.smooth = False
    bm.normal_update()


def _seeds(sources, lower, upper, count, rng, focus, weight):
    trees = [(BVHTree.FromBMesh(bm), all(e.is_manifold for e in bm.edges))
             for bm, _, _ in sources]
    span = upper - lower
    # Use the characteristic spacing, including flat signs and thin shells.
    spacing = (prod(span) / count) ** (1 / 3)
    near = max(spacing * 0.27, span.length * 1e-5)
    result = []
    min_dist = max(spacing * 0.12, near * 0.12)
    for _ in range(count * 130):
        if len(result) == count:
            break
        if focus is not None and rng.random() < weight:
            p = Vector(tuple(rng.gauss(focus[i], span[i] * 0.15) for i in range(3)))
            if any(p[i] < lower[i] or p[i] > upper[i] for i in range(3)):
                continue
        else:
            p = Vector(tuple(rng.uniform(lower[i], upper[i]) for i in range(3)))
        if any((p - prev).length_squared < min_dist ** 2 for prev in result):
            continue
        for tree, closed in trees:
            hit, normal, _, distance = tree.find_nearest(p)
            if distance <= near or (closed and (p - hit).dot(normal) < 0):
                result.append(p)
                break
    return result or [trees[0][0].find_nearest((lower + upper) * 0.5)[0]]


def _clip(bm, midpoint, normal, epsilon, cut_slot):
    cut = bmesh.ops.bisect_plane(
        bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=epsilon,
        plane_co=midpoint, plane_no=normal, clear_outer=True,
    )
    edges = [e for e in cut['geom_cut']
             if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if not edges:
        return
    edge_mark = bm.edges.layers.int[_CUT_EDGE]
    for edge in edges:
        edge[edge_mark] = 1
    faces = bmesh.ops.holes_fill(bm, edges=edges, sides=0)['faces']
    face_mark = bm.faces.layers.int[_CUT_FACE]
    for face in faces:
        face[face_mark] = 1
        face.material_index = cut_slot
        face.smooth = False


def _cell(source, planes, epsilon, cut_slot):
    original, lower, upper = source
    bm = None
    for midpoint, normal in planes:
        low = sum(normal[i] * ((lower if normal[i] > 0 else upper)[i] - midpoint[i])
                  for i in range(3))
        high = sum(normal[i] * ((upper if normal[i] > 0 else lower)[i] - midpoint[i])
                   for i in range(3))
        if low > epsilon:
            if bm is not None:
                bm.free()
            return None
        if high <= epsilon:
            continue
        if bm is None:
            bm = original.copy()
        _clip(bm, midpoint, normal, epsilon, cut_slot)
        if not bm.faces:
            bm.free()
            return None
        lower, upper = _bounds(bm.verts)
    return bm if bm is not None else original.copy()


def _combine(meshes):
    """Append private BMeshes while retaining loop layers such as texture UVs."""
    combined = meshes[0]
    if len(meshes) > 1:
        uv = combined.loops.layers.uv
        for bm in meshes[1:]:
            for name in bm.loops.layers.uv.keys():
                if name not in uv:
                    uv.new(name)
        buffer = bpy.data.meshes.new('wyg_fracture_buffer')
        try:
            for bm in meshes[1:]:
                bm.to_mesh(buffer)
                combined.from_mesh(buffer)
                bm.free()
        finally:
            bpy.data.meshes.remove(buffer)
    return combined


def fracture(root, pieces=24, seed=0, inner=None, focus=None, focus_weight=0.0, name=None) -> dict:
    """Return a new root, rigid pieces, and skipped non-mesh descendants.

    Center, size, focus, and approximate volume use the source root's local space.
    focus_weight is the probability of using the impact-centered distribution (0–1).
    """
    if pieces < 1:
        raise ValueError('pieces must be positive')
    if not 0 <= focus_weight <= 1:
        raise ValueError('focus_weight must be between 0 and 1')

    prefix = name if name is not None else root.name
    depsgraph = bpy.context.evaluated_depsgraph_get()
    world = root.evaluated_get(depsgraph).matrix_world.copy()
    to_root = world.inverted()
    sources = []
    materials = {}
    skipped = []
    for ob in [root, *sorted(root.children_recursive, key=lambda ob: ob.name)]:
        if ob.type == 'MESH':
            source = _source(ob, depsgraph, to_root, materials)
            if source is not None:
                sources.append(source)
            else:
                skipped.append(ob.name)
        elif ob.type != 'EMPTY' or ob.instance_type != 'NONE':
            skipped.append(ob.name)

    output = geo.empty(f'{prefix}_fracture')
    # Retain a parent when present so inherited shear can be represented exactly.
    if root.parent is not None:
        output.parent = root.parent
        output.matrix_basis = root.matrix_basis
        parent_world = root.parent.evaluated_get(depsgraph).matrix_world
        output.matrix_parent_inverse = parent_world.inverted() @ world @ output.matrix_basis.inverted()
    else:
        output.matrix_world = world
    result = dict(root=output, pieces=[], skipped=skipped)
    if not sources:
        return result

    lower = Vector(tuple(min(lo[i] for _, lo, _ in sources) for i in range(3)))
    upper = Vector(tuple(max(hi[i] for _, _, hi in sources) for i in range(3)))
    epsilon = max((upper - lower).length * 1e-7, 1e-9)
    seeds = _seeds(sources, lower, upper, pieces, Random(seed),
                   Vector(focus) if focus is not None else None, focus_weight)
    if inner is None:
        inner = mat.pbr('wyg_fracture_inner', (0.075, 0.078, 0.085), rough=0.82, metal=0.28)
    palette = [material for slots in materials for material in slots]
    cut_slot = len(palette)
    for bm, lo, hi in sources:
        _back_open_shell(bm, lo, hi, cut_slot)

    cells = []
    for point in seeds:
        neighbors = sorted((p for p in seeds if p is not point),
                           key=lambda p: (p - point).length_squared)
        planes = [((point + p) * 0.5, (p - point).normalized()) for p in neighbors]
        parts = []
        volume = 0.0
        for source in sources:
            bm = _cell(source, planes, epsilon, cut_slot)
            if bm is not None:
                parts.append(bm)
                # Signed face volume is only an estimate for inherited open shells.
                volume += abs(bm.calc_volume(signed=True))
        if parts:
            cells.append([point, parts, volume])
    for bm, _, _ in sources:
        bm.free()

    threshold = sum(cell[2] for cell in cells) * 0.003
    kept = [cell for cell in cells if cell[2] >= threshold]
    for point, parts, volume in (cell for cell in cells if cell[2] < threshold):
        nearest = min(kept, key=lambda cell: (cell[0] - point).length_squared)
        nearest[1].extend(parts)
        nearest[2] += volume

    for i, (_, parts, volume) in enumerate(kept, 1):
        bm = _combine(parts)
        lo, hi = _bounds(bm.verts)
        center = (lo + hi) * 0.5
        bmesh.ops.translate(bm, vec=-center, verts=list(bm.verts))
        mesh = bpy.data.meshes.new(f'{prefix}_shard_{i:03d}')
        for material in [*palette, inner]:
            mesh.materials.append(material)
        bm.to_mesh(mesh)
        bm.free()
        ob = geo.obj(mesh.name, mesh, loc=center, parent=output)
        result['pieces'].append(dict(ob=ob, center=center, volume=volume, size=hi - lo))
    return result


def crossing_order(pieces, plane_point, plane_normal) -> list:
    """Stable ascending signed distance to a plane in piece-center coordinates."""
    point = Vector(plane_point)
    normal = Vector(plane_normal).normalized()
    return sorted(((piece, (Vector(piece['center']) - point).dot(normal)) for piece in pieces),
                  key=lambda pair: pair[1])
