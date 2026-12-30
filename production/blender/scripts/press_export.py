"""Export only P01_BODY from the opened Press.blend. Blender 4.5 LTS.

Run in background with --python press_export.py -- <path-to-json>.
The five meshes share a cm-space origin, one UV0 atlas and Blender winding.
The background session is disposable. The original Press.blend stays intact.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


FINISH = {'teal': 'P01_Enamel', 'iron': 'P01_DarkSteel', 'brass': 'P01_Brass',
          'black': 'P01_Bakelite', 'chalk': 'P01_DialInk'}


def _charts(obj):
    """Unfold press._solid() by loop so linked screws get independent islands."""
    mesh = obj.data
    n = mesh.polygons[0].loop_total
    if len(mesh.vertices) != n * 6 or len(mesh.polygons) != n * 5 + 2:
        raise ValueError(f'{obj.name}: expected six equal rings from press._solid')
    points = [tuple(v.co) for v in mesh.vertices]

    # Both cap UV windings follow the outward face. The bottom faces -Z.
    for poly, sign in ((mesh.polygons[0], -1), (mesh.polygons[-1], 1)):
        xy = {}
        for li in poly.loop_indices:
            x, y, _ = points[mesh.loops[li].vertex_index]
            xy[li] = (x, sign * y)
        yield xy

    # The rolled sides use mean ring-edge lengths, measured in cm. Continue U
    # past the last segment to the seam instead of interpolating back through 0.
    u, v = [0.0], [0.0]
    for j in range(n):
        length = sum(math.dist(points[k + j], points[k + (j + 1) % n])
                     for k in range(0, 6 * n, n)) / 6
        u.append(u[-1] + length)
    for k in range(0, 5 * n, n):
        v.append(v[-1] + math.dist(points[k], points[k + n]))

    strip = {}
    for i in range(5):
        for j in range(n):
            poly = mesh.polygons[1 + i * n + j]
            a, b = i * n + j, i * n + (j + 1) % n
            if tuple(poly.vertices) != (a, b, b + n, a + n):
                raise ValueError(f'{obj.name}: side face order changed at {poly.index}')
            coords = ((u[j], v[i]), (u[j + 1], v[i]),
                      (u[j + 1], v[i + 1]), (u[j], v[i + 1]))
            strip.update(zip(poly.loop_indices, coords))
    yield strip


def _pack(objects):
    """Shelf-pack disjoint chart boxes at one scale, with a 1/1024 border."""
    charts = []
    for obj in objects:
        for values in _charts(obj):
            xs, ys = zip(*values.values())
            x, y = min(xs), min(ys)
            w, h = max(xs) - x, max(ys) - y
            if min(w, h) <= 0:
                raise ValueError(f'{obj.name}: collapsed chart')
            rotated = w < h
            local = {i: (b - y, w - (a - x)) if rotated else (a - x, b - y)
                     for i, (a, b) in values.items()}
            charts.append((max(w, h), min(w, h), obj.name, local))
    charts.sort(key=lambda c: (-c[1], -c[0]))
    side = max(max(w for w, *_ in charts), math.sqrt(sum(w * h for w, h, *_ in charts)))

    # Increase the atlas side, never reduce padding or distort an individual part.
    for _ in range(100):
        side *= 1.01
        pad = side / 1024
        rows, boxes = [], []
        top = 0.0
        for w, h, name, local in charts:
            width, height = w + 2 * pad, h + 2 * pad
            row = next((r for r in rows if r[0] + width <= side), None)
            if row is None:
                if top + height > side:
                    break
                row = [0.0, top]
                rows.append(row)
                top += height
            boxes.append((row[0] + pad, row[1] + pad, w, h, name, local))
            row[0] += width
        else:
            break
    if len(boxes) != len(charts):
        raise ValueError('UV0 packing failed')

    uv = {obj.name: {} for obj in objects}
    for i, (x, y, w, h, name, local) in enumerate(boxes):
        if x + w >= side or y + h >= side:
            raise ValueError(f'{name}: UV0 exceeds atlas')
        for px, py, pw, ph, *_ in boxes[:i]:
            if x < px + pw and px < x + w and y < py + ph and py < y + h:
                raise ValueError(f'{name}: overlapping UV0 boxes')
        uv[name].update({j: ((x + a) / side, (y + b) / side) for j, (a, b) in local.items()})
    if any(len(uv[obj.name]) != len(obj.data.loops) for obj in objects):
        raise ValueError('UV0 has unassigned corners')
    print(f'UV0: {len(boxes)} unique islands, {side:.3f} cm/UV, gap 2/1024')
    return uv


def _combined(scene, key, objects, chart):
    """Preserve manifold connectivity in Blender. Split attributes remain per corner."""
    points, faces, uvs, normals = [], [], [], []
    for obj in objects:
        source = obj.data
        source.calc_loop_triangles()
        transform = obj.matrix_world
        matrix = transform.to_3x3().inverted().transposed()
        if transform.to_3x3().determinant() <= 0:
            raise ValueError(f'{obj.name}: mirrored transform would reverse winding')
        offset = len(points)
        points.extend(tuple(transform @ vertex.co) for vertex in source.vertices)
        local_normals = source.corner_normals
        for tri in source.loop_triangles:
            faces.append(tuple(offset + j for j in tri.vertices))
            for li in tri.loops:
                normals.append(tuple((matrix @ local_normals[li].vector).normalized()))
                uvs.extend(chart[obj.name][li])

    name = 'PressBody_' + key
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(objects[0].data.materials[0])
    mesh.update()
    if mesh.validate() or len(mesh.loops) != len(normals):
        raise ValueError(f'{name}: invalid combined mesh')
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    mesh.uv_layers.new(name='UV0').data.foreach_set('uv', uvs)
    mesh.normals_split_custom_set(normals)
    mesh.update()
    scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    return _indexed(mesh, normals)


def _indexed(mesh, original_normals):
    """The engine input uses one index for position, split normal and loop UV."""
    lookup = {}
    positions, normals, uv, triangles = [], [], [], []
    layer = mesh.uv_layers['UV0'].data
    corners = mesh.corner_normals
    for poly in mesh.polygons:
        ids = []
        for li in poly.loop_indices:
            vertex = mesh.loops[li].vertex_index
            normal = tuple(corners[li].vector)
            coords = tuple(layer[li].uv)
            if not all(0 < c < 1 for c in coords):
                raise ValueError(f'{mesh.name}: UV0 outside the atlas')
            if sum(a * b for a, b in zip(normal, original_normals[li])) < .999:
                raise ValueError(f'{mesh.name}: split normal changed at corner {li}')
            key = vertex, normal, coords
            if key not in lookup:
                lookup[key] = len(positions)
                positions.append(tuple(mesh.vertices[vertex].co))
                normals.append(normal)
                uv.append(coords)
            ids.append(lookup[key])
        a, b, c = (uv[j] for j in ids)
        if (b[0] - a[0]) * (c[1] - a[1]) <= (b[1] - a[1]) * (c[0] - a[0]):
            raise ValueError(f'{mesh.name}: collapsed or flipped UV0 at face {poly.index}')
        triangles.append(ids)
    print(f'{mesh.name}: {len(positions)} indexed corners, {len(triangles)} triangles')
    return dict(vertices=positions, normals=normals, uv=uv, triangles=triangles)


def _save_body(scene, body_path):
    """Keep the workspace, replacing the studio only in the background process."""
    for manager in bpy.data.window_managers:
        for window in manager.windows:
            window.scene = scene
    for old in list(bpy.data.scenes):
        if old != scene:
            bpy.data.scenes.remove(old, do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    if len(scene.objects) != len(FINISH) or len(bpy.data.objects) != len(FINISH):
        raise ValueError('The output should contain only the five fixed meshes')
    for obj in scene.objects:
        if obj.type != 'MESH' or 'UV0' not in obj.data.uv_layers or len(obj.data.materials) != 1:
            raise ValueError(f'Unexpected output object: {obj.name}')

    # The source workspaces are looking through the removed studio camera.
    # Frame the press from the operator side in a camera-independent solid view.
    orientation = Vector((-42, 88, -74)).to_track_quat('-Z', 'Y')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            view = area.spaces.active
            view.shading.type = 'SOLID'
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_overlays = False
            view.clip_start = .01
            view.clip_end = 5000
            view.lens = 50
            region = view.region_3d
            region.view_perspective = 'PERSP'
            region.view_rotation = orientation
            region.view_location = (0, 0, 0)
            region.view_distance = 79
    bpy.context.preferences.filepaths.save_version = 0
    result = bpy.ops.wm.save_as_mainfile(filepath=str(body_path), compress=True, copy=True)
    if 'FINISHED' not in result:
        raise RuntimeError(f'Could not save {body_path}')


def export(json_path):
    source = Path(bpy.data.filepath).resolve()
    body_path = Path(__file__).resolve().parents[1] / 'PressBody.blend'
    if not bpy.app.background or not source.is_file() or source != body_path.with_name('Press.blend'):
        raise RuntimeError('Run in a clean background session opened on Press.blend')
    if source == body_path or json_path.suffix.lower() != '.json' or source == json_path:
        raise ValueError('Provide a separate JSON output and open the original Press.blend')
    if not json_path.parent.is_dir():
        raise ValueError(f'Missing JSON output directory: {json_path.parent}')
    bpy.context.view_layer.update()
    body = bpy.data.collections['P01_BODY']
    objects = sorted(body.objects, key=lambda obj: obj.name)
    if not body.get('exportable') or not objects:
        raise ValueError('Expected the P01 export collection')
    by_finish = {key: [] for key in FINISH}
    names = {value: key for key, value in FINISH.items()}
    for obj in objects:
        if (obj.type != 'MESH' or not obj.get('exportable') or obj.modifiers
                or len(obj.data.materials) != 1):
            raise ValueError(f'{obj.name}: unexpected reference, modifier or material count')
        by_finish[names[obj.data.materials[0].name]].append(obj)
    if not all(by_finish.values()):
        raise ValueError('The fixed press needs all five finishes')
    chart = _pack(objects)
    scene = bpy.data.scenes.new('PressBody')
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    groups = {key: _combined(scene, key, parts, chart) for key, parts in by_finish.items()}
    payload = dict(units='cm', winding='Blender', front='-Y', up='+Z', groups=groups)
    encoded = json.dumps(payload, allow_nan=False, separators=(',', ':'))
    _save_body(scene, body_path)
    json_path.write_text(encoded, encoding='utf-8')
    print(f'Exported {body_path} and {json_path}')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    if len(args) != 1:
        raise ValueError('Expected -- <path-to-json>')
    export(Path(args[0]).resolve())
