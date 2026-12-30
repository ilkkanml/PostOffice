"""Shared printed paper. Both stack studies use the same envelope and stamp."""
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
ENVELOPES = ROOT / 'design/concepts/zarf'
GAME = ROOT / '.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice'


def _print(label, path, cell=None):
    cached = bpy.data.materials.get(label)
    if cached:
        return cached
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    tree = mat.node_tree
    link = tree.links.new
    bsdf = tree.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .79
    uv = tree.nodes.new('ShaderNodeTexCoord')
    uv.location = (-1130, 240)
    source = uv.outputs['UV']
    if cell is not None:
        # The game uses top-down rows of 256px in its 2048px atlas.
        tile = tree.nodes.new('ShaderNodeVectorMath')
        tile.operation = 'MULTIPLY_ADD'
        tile.location = (-920, 330)
        link(source, tile.inputs[0])
        tile.inputs[1].default_value = (252/2048, 252/2048, 0)
        tile.inputs[2].default_value = (cell % 8 / 8 + 2/2048, (7-cell//8)/8 + 2/2048, 0)
        source = tile.outputs[0]
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.location = (-660, 330)
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    if not tex.image.packed_file:
        tex.image.pack()
    tex.extension = 'EXTEND'
    link(source, tex.inputs[0])
    link(tex.outputs['Color'], bsdf.inputs['Base Color'])
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.location = (-690, -35)
    grain.inputs['Scale'].default_value = 23
    grain.inputs['Detail'].default_value = 2.7
    link(uv.outputs['Object'], grain.inputs['Vector'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.location = (-375, -40)
    bump.inputs['Strength'].default_value = .23
    bump.inputs['Distance'].default_value = .012
    link(grain.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


def prints():
    return (_print('Z01 · Su izi', ENVELOPES / '03-su-izi.png'),
            _print('Z01 · Gündelik pul', GAME / 'SourceArt/Stamps/Page0.png', 0))
