"""Gülseren B • First-person hand source. Run using Blender in background.
Only hand meshes and attached cuffs go through the Unreal interchange.
Frame 1 is holding, 24 is releasing. The light and envelope are studio props.
"""
from pathlib import Path
from math import radians, pi
import sys
import bpy
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
DST=HERE.parent/'Gulseren'
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import gulseren_hands as hands
import gulseren_transfer as transfer

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.name='Gülseren B | Eller'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
scene.frame_end=48
parts={}


def assemble():
    """Expose independent hold and release on each pair of hands."""
    for pose,title in [('letter','Zarf'),('support','Tepsi ve kaset'),('relaxed','Dinlenme')]:
        group=bpy.data.collections.new(title)
        scene.collection.children.link(group)
        for sign,side in ((-1,'L'),(1,'R')):
            obs=hands.build(pose,side)
            pivot={'letter':(0,sign*10,0),'support':(0,sign*16.5,-75),'relaxed':(0,sign*25,-155)}[pose]
            transform=Matrix.Identity(4)
            if pose=='relaxed':
                transform=Matrix(((0,sign,0),(0,0,-sign),(-1,0,0))).to_4x4()
            transform.translation=pivot
            for obj in obs:
                obj.matrix_world=transform
                for owner in list(obj.users_collection):
                    owner.objects.unlink(obj)
                group.objects.link(obj)
                if obj.data.shape_keys:
                    key=obj.data.shape_keys.key_blocks[1]
                    for frame,value in ((1,0.),(12,0.),(24,1.),(36,0.),(48,0.)):
                        key.value=value
                        key.keyframe_insert(data_path='value',frame=frame)
            parts[pose+side]=(obs,pivot)
    scene.frame_set(1)


def studio():
    """Add a real envelope-size gauge for contact inspection in the source scene."""
    scene.render.engine='CYCLES'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.resolution_x,scene.render.resolution_y=1180,830
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.world=bpy.data.worlds.new('Atölye')
    scene.world.color=(.051,.074,.086)
    def box(name,p,d,col):
        bpy.ops.mesh.primitive_cube_add(size=1,location=p)
        obj=bpy.context.object
        obj.name=name
        obj.dimensions=d
        m=bpy.data.materials.new(name)
        m.diffuse_color=(*col,1.)
        obj.data.materials.append(m)
    box('31 × 18 cm',(9,0,0),(18,31,.13),(.73,.643,.452))
    box('Pul',(14.9,-11.65,.08),(3.58,4.6,.055),(.08,.178,.182))
    box('Pul içi',(14.9,-11.65,.112),(3.15,4.17,.018),(.375,.277,.14))
    box('Tezgâh',(0,0,-13),(160,160,.6),(.045,.078,.082))
    for title,pos,power,size,col in [('Pencere',(22,33,49),51220,39,(1,.86,.69)),
                                    ('Dolgu',(12,-41,32),24100,38,(.8,.89,1))]:
        l=bpy.data.lights.new(title,'AREA')
        l.energy=power
        l.size=size
        l.color=col
        obj=bpy.data.objects.new(title,l)
        scene.collection.objects.link(obj)
        obj.location=pos
        obj.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.cameras.new('Kavrama')
    cam.lens=54
    obj=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(obj)
    obj.location=(-32,0,58)
    obj.rotation_euler=(Vector((3,0,0))-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=obj
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
    bpy.ops.object.select_all(action='DESELECT')


if __name__=='__main__':
    assemble()
    transfer.write(DST/'EllerB.json.gz',parts)
    studio()
    scene.render.filepath='//EllerB.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(DST/'EllerB.blend'),compress=True)
    scene.render.filepath=str(DST/'EllerB.png')
    bpy.ops.render.render(write_still=True)
