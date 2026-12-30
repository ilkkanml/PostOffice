"""Build the P01 and Z01 source scenes in a fresh, background Blender process."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import press
import stacks


def setup(draft):
    global scene, studio
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    scene.render.engine = 'CYCLES'
    pref = bpy.context.preferences.addons['cycles'].preferences
    for mode in ('OPTIX', 'CUDA'):
        try:
            pref.compute_device_type = mode
            pref.refresh_devices()
            for device in pref.devices:
                device.use = device.type == mode
            if any(d.use for d in pref.devices):
                scene.cycles.device = 'GPU'
                break
        except (TypeError, RuntimeError):
            continue
    scene.cycles.samples = 6 if draft else 36
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .024
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_percentage = 38 if draft else 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Last shift')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.11, .15, .2, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .56
    studio = bpy.data.collections.new('Studio · preview only')
    studio['exportable'] = False
    scene.collection.children.link(studio)


def add(name, data, location):
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    studio.objects.link(obj)
    return obj


def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, location, target, width, height, power, color):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.size = width
    data.size_y = height
    data.energy = power
    data.color = color
    aim(add(name, data, location), target)


def wood():
    mat = bpy.data.materials.new('Studio · walnut')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    grain = nodes.new('ShaderNodeTexNoise')
    grain.location = (-710, 100)
    coord = nodes.new('ShaderNodeTexCoord')
    coord.location = (-1150, 100)
    scale = nodes.new('ShaderNodeVectorMath')
    scale.location = (-940, 100)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (.027, .66, .42)
    links.new(coord.outputs['Object'], scale.inputs[0])
    links.new(scale.outputs[0], grain.inputs[0])
    grain.inputs['Scale'].default_value = 1.
    grain.inputs['Detail'].default_value = 6.
    grain.inputs['Distortion'].default_value = .48
    tint = nodes.new('ShaderNodeValToRGB')
    tint.location = (-465, 200)
    tint.color_ramp.elements[0].position = .285
    tint.color_ramp.elements[0].color = (.016, .006, .004, 1)
    tint.color_ramp.elements[1].position = .72
    tint.color_ramp.elements[1].color = (.137, .059, .033, 1)
    surf = nodes['Principled BSDF']
    links.new(grain.outputs['Fac'], tint.inputs[0])
    links.new(tint.outputs['Color'], surf.inputs['Base Color'])
    surf.inputs['Roughness'].default_value = .51
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-340, -140)
    links.new(grain.outputs['Fac'], bump.inputs['Height'])
    bump.inputs['Strength'].default_value = .32
    bump.inputs['Distance'].default_value = .079
    links.new(bump.outputs[0], surf.inputs['Normal'])
    return mat


def panel(name, center, size, mat, roll=.06):
    from bmesh import new, ops
    mesh = bpy.data.meshes.new(name)
    bm = new()
    ops.create_cube(bm, size=1)
    for v in bm.verts:
        for i, dim in enumerate(size):
            v.co[i] *= dim
    bm.to_mesh(mesh)
    bm.free()
    obj = add(name, mesh, center)
    mesh.materials.append(mat)
    bevel = obj.modifiers.new('Soft edge', 'BEVEL')
    bevel.width = roll
    bevel.segments = 3
    return obj


def backdrop():
    oak = wood()
    shade = bpy.data.materials.new('Studio · wainscot')
    shade.diffuse_color = (.018, .033, .032, 1)
    for i in range(-9, 10):
        panel('Counter', (i % 4 * 19, 17*i, -1.5), (580, 16.98, 3), oak)
    panel('Wall', (0, 98, 134), (680, 5, 300), shade)
    for x in range(-270, 285, 24):
        panel('Panelling', (x, 94, 105), (2.25, 3, 214), shade, .27)
    for z in (4, 69, 71, 159):
        panel('Rail', (0, 91.9, z), (660, 5, 1.6), oak, .31)


def camera(name, location, target, lens, aperture):
    data = bpy.data.cameras.new(name)
    data.clip_start = .1
    data.clip_end = 2500
    data.lens = lens
    data.dof.use_dof = True
    data.dof.focus_distance = (Vector(target)-Vector(location)).length
    data.dof.aperture_fstop = aperture
    cam = add(name, data, location)
    aim(cam, target)
    return cam


def render(name, cam, resolution):
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.filepath = str(folder / (name + '.png'))
    bpy.ops.render.render(write_still=True)


def save(name):
    if draft:
        return
    # Keep Blender's default render output away from the delivered stills.
    scene.render.filepath = '//renders/'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.clip_end = 5000
            view.shading.color_type = 'MATERIAL'
            view.region_3d.view_perspective = 'CAMERA'
            view.region_3d.view_distance = 100
            view.region_3d.view_location = (0, 0, 16 if name == 'Press' else 62)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name + '.blend')), compress=True)


def hot_press():
    press.build()
    light('Lamp', (-29, -38, 64), (0, 0, 5), 43, 36, 77500, (1, .74, .51))
    light('Window', (46, 37, 53), (0, 3, 18), 30, 66, 121000, (.55, .76, 1))
    light('Counter glow', (31, -53, 19), (0, 0, 6), 32, 28, 22800, (.74, .84, 1))
    light('Left strip', (-45, 22, 25), (0, 5, 15), 18, 40, 16600, (1, .53, .24))
    desk = camera('Desk · open', (60, -110, 68), (3, 0, 14.1), 56, .08)
    detail = desk
    press.pose(0)
    press.heat(.76)
    render('Press-closed', detail, (1680, 1200))
    press.pose(61)
    press.heat(0)
    render('Press', desk, (1680, 1200))
    save('Press')


def letters():
    for key, offset in [('A', -21), ('B', 21)]:
        group = bpy.data.collections.new('Z01 · ' + key)
        scene.collection.children.link(group)
        group['presentation_offset_x_cm'] = offset
        body, letter, stamp = stacks.build(key)
        for obj in (body, letter, stamp):
            for old in list(obj.users_collection):
                old.objects.unlink(obj)
            group.objects.link(obj)
            if obj != stamp:
                obj.location.x += offset
            obj['variant'] = key
    light('High window', (73, 31, 128), (0, 0, 82), 41, 113, 139000, (.62, .79, 1))
    light('Shade', (-52, -39, 145), (0, 0, 82), 65, 57, 105000, (1, .82, .67))
    light('Counter', (-77, 12, 39), (0, 0, 38), 36, 80, 64000, (1, .53, .26))
    light('Bounce', (12, -85, 76), (0, 0, 52), 80, 80, 41000, (.71, .83, 1))
    full = camera('Archive · full', (77, -361, 158), (0, 0, 62.5), 96, .024)
    close = camera('Archive · prints', (15, -83, 186), (0, 0, 116.9), 52, .17)
    render('Corners', close, (1920, 1024))
    render('Stacks', full, (1280, 1600))
    save('Stacks')


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Run in a fresh Blender background session.')
    args = sys.argv[sys.argv.index('--')+1:]
    draft = '--draft' in args
    folder = HERE.parents[2] / '.codex-tmp/tmp' if draft else HERE.parent
    folder.mkdir(exist_ok=True, parents=True)
    for job in [arg for arg in args if arg != '--draft']:
        setup(draft)
        backdrop()
        {'press': hot_press, 'stacks': letters}[job]()
