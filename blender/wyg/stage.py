"""Sets: each scene of the one-take lives in its own collection and local frame.

A set's local frame: +Y = direction of travel when the camera enters, +Z = up.
Sets are chained: the next set's origin is the previous set's exit matrix, so every
transition is physically continuous. Objects outside their set's beat range are hidden.
"""
import math
import bpy
from mathutils import Matrix, Vector, Euler
from . import geo, anim, cam

SETS = []


def mat_from(loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg]).to_matrix().to_4x4()


class Set:
    def __init__(self, name, b0, b1, origin=None, margin=0.6, lead=None):
        self.name = name
        self.b0, self.b1 = b0, b1
        self.margin = margin
        self.lead = margin if lead is None else lead      # v9: visible this long before b0 (default: the margin)
        self.M = origin.copy() if origin is not None else Matrix.Identity(4)
        self.coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.coll)
        self.objs = []
        self.exit = None
        self.root = None
        SETS.append(self)

    def __enter__(self):
        geo.use_collection(self.coll, self.objs)
        self.root = geo.empty(f'{self.name}_ROOT')
        self.root.matrix_world = self.M
        return self

    def __exit__(self, *a):
        # parent top-level objects to the set root so the local frame applies
        for ob in self.objs:
            if ob is not self.root and ob.parent is None and not ob.get('_noparent'):
                ob.parent = self.root
        geo.use_collection(None, None)

    # local -> world helpers
    def P(self, x, y=None, z=None):
        v = Vector(x) if y is None else Vector((x, y, z))
        return self.M @ v

    def D(self, x, y=None, z=None):
        v = Vector(x) if y is None else Vector((x, y, z))
        return (self.M.to_3x3() @ v).normalized()

    def key(self, b, pos, tgt, up=(0, 0, 1), **kw):
        """camera key in this set's local coordinates"""
        vel = kw.pop('vel', None)
        tvel = kw.pop('tvel', None)
        R = self.M.to_3x3()
        kw.setdefault('name', self.name)
        return cam.key(b, self.P(pos), self.P(tgt), R @ Vector(up),
                       vel=None if vel is None else R @ Vector(vel),
                       tvel=None if tvel is None else R @ Vector(tvel), **kw)

    def set_exit(self, loc, rot_deg=(0, 0, 0)):
        if hasattr(rot_deg, 'to_matrix'):      # an Euler in radians
            m = Matrix.Translation(Vector(loc)) @ rot_deg.to_matrix().to_4x4()
        else:
            m = mat_from(loc, rot_deg)
        self.exit = self.M @ m
        return self.exit

    def finalize(self, vis=True):
        if not vis:
            return
        for ob in self.objs:
            if ob.get('_always'):
                continue
            r = ob.get('_vis_range')
            if r is not None:
                anim.visible(ob, r[0], r[1])
            else:
                anim.visible(ob, self.b0 - self.lead, self.b1 + self.margin)


def finalize_all():
    for s in SETS:
        s.finalize()


def reset():
    SETS.clear()
