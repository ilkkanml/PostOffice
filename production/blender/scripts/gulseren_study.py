"""Build a Blender pose and framing study for Gülseren. Run with --background --factory-startup.
With -- --boards, also embed the three approved-for-review concept sheets as viewport references.
Centimetres, +Y forward, Z up. This is blocking geometry, not a playable asset.
"""
from math import radians, pi
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / 'production' / 'blender' / 'Gulseren'
WITH_BOARDS = '--boards' in sys.argv
DIR.mkdir(parents=True, exist_ok=True)
dest = DIR / ('Karsilastirma.blend' if WITH_BOARDS else 'Kamera.blend')
if dest.exists():
    raise FileExistsError(dest)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Gülseren | Kadraj etüdü'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = 'CENTIMETERS'
scene.render.resolution_x, scene.render.resolution_y = 1440, 810
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Stüdyo')
scene.world.color = (.23, .23, .23)
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.color_type = 'OBJECT'
scene.display.shading.show_cavity = True
coat, cloth = (.024,.092,.115,1), (.79,.68,.5,1)
trousers, shoes, skin = (.05,.055,.064,1), (.085,.037,.021,1), (.53,.29,.18,1)


def part(name, loc, scale, color):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc)
    ob = bpy.context.object
    ob.name, ob.color, ob.scale = tag+' | '+name, color, scale
    for owner in list(ob.users_collection):
        owner.objects.unlink(ob)
    group.objects.link(ob)
    return ob


def link(name, a, b, r, color):
    a, b = Vector(a), Vector(b)
    ob = part(name, (a+b)*.5, (r,r,(b-a).length*.56), color)
    ob.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
    return ob


def camera(name, pos, target, fov=90.):
    data = bpy.data.cameras.new(name)
    data.sensor_fit = 'HORIZONTAL'
    data.angle = radians(fov)
    data.clip_end = 5000.
    cam = bpy.data.objects.new(name,data)
    scene.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return cam


for tag, x, width, tilt in (('A',140,18,1.),('B',0,20,-1.5),('C',-140,22,2.)):
    if WITH_BOARDS:
        x = x * 250 / 140
    group = bpy.data.collections.new(tag+' | Oran ve el yerleşimi')
    scene.collection.children.link(group)
    part('Ceket',(x,0,126),(width+1,13,33),coat)
    part('Yaka',(x,9,143),(7,4,12),cloth)
    part('Kart',(x-10,11,138),(4.3,1,2.7),cloth)
    part('Baş',(x,1,164),(8.3,10,12),skin)
    part('Topuz',(x,-9,164),(5,6,6),shoes)
    part('Kalça',(x,0,94),(width,13,17),trousers)
    samples = []
    for s in (-1,1):
        hand = 'Sağ' if s>0 else 'Sol'
        leg = x+s*10
        link(hand+' üst bacak',(leg,0,98),(leg,1,51),9.3,trousers)
        link(hand+' alt bacak',(leg,1,54),(leg,0,8),7.3,trousers)
        part(hand+' ayakkabı',(leg,6+tilt*s,5),(5.8,13,5),shoes)
        shoulder = (x+s*width,0,145+s*tilt)
        elbow = (x+s*(width+5),-3,112+s*tilt)
        wrist = (x+s*(width+5),5+tilt*s,84+s*tilt)
        palm = (wrist[0],wrist[1]+1,78+s*tilt)
        link(hand+' üst kol',shoulder,elbow,6.8,coat)
        link(hand+' ön kol',elbow,wrist,5.4,coat)
        part(hand+' manşet',wrist,(3.8,4.3,3),cloth)
        part(hand+' avuç',palm,(2.2,4.25,6.3),skin)
        for j, length in enumerate((6.7,7.6,7.1,5.7)):
            a = (palm[0],palm[1]+2.8-1.75*j,palm[2]-4)
            b = (a[0]-s*(1.+j*.44),a[1],a[2]-length)
            link(hand+' parmak '+str(j+1),a,b,.86,skin)
            samples.append(b)
        link(hand+' başparmak',(palm[0],palm[1]+3,palm[2]+3),
             (palm[0]-2*s,palm[1]+5.4,palm[2]-3.5),1.15,skin)
        samples.extend((palm,wrist))
    eye = (x,10,167.52)
    front = camera(tag+' | İleri',eye,(x,110,167.52))
    down = camera(tag+' | Aşağı',eye,(x,20.51,67.52))
    bpy.context.view_layer.update()
    def hit(cam, xyz):
        q = world_to_camera_view(scene,cam,Vector(xyz))
        return q.z>0 and 0<q.x<1 and 0<q.y<1
    results = tuple(sum(hit(cam,v) for v in samples) for cam in (front,down))
    print('FRAMING',tag,'hands visible samples forward/down',results,'of',len(samples))
    assert results == (0,len(samples))

scene.camera = camera('Üç silüet',(0,565,110),(0,0,89),44.)
if WITH_BOARDS:
    for tag, x in (('A',250),('B',0),('C',-250)):
        img = bpy.data.images.load(str(ROOT/'design'/'concepts'/('gulseren-'+tag.lower()+'.png')))
        img.pack()
        obj = bpy.data.objects.new(tag+' | Konsept',None)
        obj.empty_display_type = 'IMAGE'
        obj.data = img
        obj.empty_display_size = 240
        obj.rotation_euler = (pi/2,0,pi)
        obj.location = (x,0,335)
        scene.collection.objects.link(obj)
    scene.camera = camera('Konsept ve oranlar',(0,1010,220),(0,0,220),43.)
    for obj in scene.objects:
        if obj.type == 'CAMERA' and obj != scene.camera:
            obj.hide_set(True)
    for tag, x in (('A',250),('B',0),('C',-250)):
        font = bpy.data.curves.new(tag+' | Harf','FONT')
        font.body, font.size, font.align_x = tag, 23, 'CENTER'
        letter = bpy.data.objects.new(tag+' | Seçenek',font)
        scene.collection.objects.link(letter)
        letter.rotation_euler = (pi/2,0,pi)
        letter.location = (x,0,204)
bpy.ops.object.select_all(action='DESELECT')
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.clip_end = 5000.
        space.region_3d.view_perspective = 'CAMERA'
        space.shading.color_type = 'OBJECT'
        space.overlay.show_floor = False
        space.overlay.show_axis_x = space.overlay.show_axis_y = False
        space.overlay.show_extras = True
        space.overlay.show_cursor = False
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
