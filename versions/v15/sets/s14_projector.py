"""Portal 2 硬光桥发射器。局部 +Y 出光，X 为净口宽度，Z 朝上，单位米。

游戏 bin/portal2.fgd 将 prop_wall_projector 指向 models/props/wall_emitter.mdl。
同目录包中的网格来自原模型 LOD0，贴图来自其完整皮肤 wall_emitter01.vtf。
"""
from wyg_paths import ASSETS
from pathlib import Path

import bpy
import numpy as np

from .. import geo


PROJECTOR = ASSETS / 'v15'
MOUTH_WIDTH = 1.83


def _housing_mesh():
    name = 's14_portal2_wall_emitter_lod0'
    mesh = bpy.data.meshes.get(name)
    if mesh is not None:
        return mesh

    with np.load(PROJECTOR / 'wall_emitter.npz') as source:
        mesh = bpy.data.meshes.new(name)
        faces = source['triangles']
        mesh.from_pydata(source['positions'].tolist(), [], faces.tolist())
        mesh.update()
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(source['normals'].tolist())
        layer = mesh.uv_layers.new(name='Valve UV')
        layer.data.foreach_set('uv', source['uv'][faces.reshape(-1)].ravel())

    # VertexLitGeneric 的 $selfillum 读取底图 Alpha，外壳独立保持不透明。
    material = bpy.data.materials.new('s14_portal2_wall_emitter01')
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = 0.38
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(PROJECTOR / 'wall_emitter01.png'), check_existing=True)
    tex.image.alpha_mode = 'CHANNEL_PACKED'
    tex.image.pack()
    tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    tree.links.new(tex.outputs['Color'], shader.inputs['Emission Color'])
    tree.links.new(tex.outputs['Alpha'], shader.inputs['Emission Strength'])
    mesh.materials.append(material)
    return mesh


def make_projector(name, parent):
    """在当前布景集合挂接静止机身。根位于发光槽表面，直接在根下接光面。"""
    root = geo.empty(name, parent=parent)
    root['source_model'] = 'models/props/wall_emitter.mdl'
    root['mouth_width_m'] = MOUTH_WIDTH
    geo.obj(name + '_housing', _housing_mesh(), parent=root)
    return root
