"""S14 静态装配。变换均相对物体的直接父级，旋转为 XYZ 欧拉弧度。"""


def xform(ob, loc=None, rot=None, scale=None):
    return (ob, tuple(ob.location if loc is None else loc),
            tuple(ob.rotation_euler if rot is None else rot),
            tuple(ob.scale if scale is None else scale))


def apply_state(records, state):
    if state not in ('ruined', 'built'):
        raise ValueError("CHAMBER_STATE 只接受 ruined 或 built")
    for record in records:
        for ob, loc, rot, scale in record[state]:
            ob.location = loc
            ob.rotation_euler = rot
            ob.scale = scale
