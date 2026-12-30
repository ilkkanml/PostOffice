"""Reopen each candidate in background Blender and check geometry and registration."""
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
assert abs(scene.unit_settings.scale_length - .01) < .000001
assert scene.camera and scene.render.engine == 'CYCLES'


def bounds(objs):
    pts = [obj.matrix_world @ v.co for obj in objs for v in obj.data.vertices]
    return Vector(min(p[i] for p in pts) for i in range(3)), Vector(max(p[i] for p in pts) for i in range(3))


def anatomy(objects):
    meshes = set(o.data for o in objects)
    for mesh in meshes:
        assert not mesh.validate(verbose=True), mesh.name
        assert len(mesh.materials) > 0 and all(mesh.materials)
    return sum(len(o.data.loop_triangles) for o in objects)


def numbers(vec):
    return ' x '.join(f'{value:.2f}' for value in vec)


def press_check():
    body = bpy.data.collections['P01_BODY']
    assert body['exportable'] and all(o['exportable'] for o in body.objects)
    for key in ('LID', 'LEVER', 'NEEDLE', 'PILOT'):
        ref = bpy.data.collections['P01_REF_' + key]
        assert not ref['exportable'] and not any(o['exportable'] for o in ref.objects)
    hinge = scene.objects['P01_REF_HingeAxis']
    assert (hinge.location - Vector((0, 12.8, 4.94))).length < .00001
    assert abs(hinge.rotation_euler.x + radians(61)) < .00001
    parts = [o for o in scene.objects if o.type == 'MESH' and o.name.startswith('P01_')]
    assert len(parts) == 119 and len(body.objects) == 81
    low, high = bounds(body.objects)
    assert abs(low.z) < .0001 and abs(bounds([scene.objects['P01_Body_Pad']])[1].z - 4.56) < .0001
    print('CHECK fixed', numbers(high - low), 'cm', anatomy(body.objects), 'triangles')
    for angle in (0, 30.5, 61):
        # Hidden objects keep a stale matrix until their collection is evaluated.
        pilot = scene.objects['P01_Pilot_Lens']
        pilot.hide_viewport = angle != 0
        hinge.rotation_euler.x = -radians(angle)
        bpy.context.view_layer.update()
        low, high = bounds([obj for obj in parts if not obj.hide_viewport])
        if angle == 0:
            assert abs(pilot.matrix_world.translation.z - 5.69) < .001
        print('CHECK press', angle, numbers(high-low), 'cm', anatomy(parts), 'triangles')
        assert low.z > -.0001 and high.z < 40
    assert abs(high.z - 39.36) < .01


def pair_check():
    images = [im for im in bpy.data.images if im.source == 'FILE']
    assert len(images) == 2 and all(im.packed_file and im.size[0] >= 1024 for im in images)
    blocks = {}
    for key in ('A', 'B'):
        group = bpy.data.collections['Z01 · ' + key]
        body, letter, stamp = [scene.objects[f'Archive {key} 750 | {item}']
                               for item in ('packets', 'letter', 'stamp')]
        assert len(group.objects) == 3 and stamp.parent == letter
        assert all(obj.data.uv_layers.active for obj in group.objects)
        assert len(body.data.materials) == 1 and len(letter.data.materials) == 2
        assert abs((stamp.matrix_world.translation - letter.matrix_world.translation).z - .009) < .0001
        low, high = bounds([body])
        assert abs(low.z) < .0001 and abs(bounds([letter])[0].z - high.z) < .001
        print('CHECK', key, 'block', numbers(high-low), 'cm', anatomy([body]), 'triangles')
        print('CHECK', key, 'assembled', numbers(bounds(group.objects)[1]-bounds(group.objects)[0]),
              'cm', anatomy(group.objects), 'triangles')
        blocks[key] = body.data

    # Isolate the effect of silhouette. Copy the same 750-letter geometry at
    # the grid pitch from ShiftLobbyPlan, without in-game jitter or rotation.
    def tree(block, dx=0, dy=0):
        pts = [(v.co.x+dx, v.co.y+dy, v.co.z) for v in block.vertices]
        return BVHTree.FromPolygons(pts, [t.vertices[:] for t in block.loop_triangles], all_triangles=True)
    origin = {key: tree(mesh) for key, mesh in blocks.items()}
    for x, y in [(25, 0), (0, 14)]:
        for key, mesh in blocks.items():
            other = tree(mesh, x, y)
            for first, base in origin.items():
                print('CHECK grid', first + key, x, y, 'intersection' if base.overlap(other) else 'clear')


def hybrid_check():
    """Verify the saved study, including printed faces and the single-letter case."""
    images = [im for im in bpy.data.images if im.source == 'FILE']
    assert len(images) == 2 and all(im.packed_file and im.size[0] >= 1024 for im in images)
    old_height = 1000.
    for count in (750, 375, 1):
        group = bpy.data.collections[f'C · {count}']
        assert len(group.objects) == (2 if count == 1 else 3)
        letter, stamp = [scene.objects[f'Archive C {count} | {item}'] for item in ('letter','stamp')]
        assert stamp.parent == letter and all(o.data.uv_layers.active for o in group.objects)
        assert abs((stamp.matrix_world.translation-letter.matrix_world.translation).z - .009) < .001
        if count > 1:
            base = scene.objects[f'Archive C {count} | packets']
            assert abs(bounds([base])[1].z - bounds([letter])[0].z) < .001
        lo, hi = bounds(group.objects)
        assert abs(lo.z) < .001 and hi.z < old_height
        old_height = hi.z
        print('CHECK C',count, numbers(hi-lo), 'cm', anatomy(group.objects), 'triangles')


name = Path(bpy.data.filepath).stem
{'Press': press_check, 'Stacks': pair_check, 'Hybrid': hybrid_check}[name]()
print('PASS', name)
