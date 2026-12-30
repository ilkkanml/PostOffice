"""Scale and first-person press rehearsal for the archive's floor controls.

Blender background --python input_kit.py -- --study, then without --study
for the rig and the runtime mesh exchange. All dimensions in cm.
"""
import sys
from pathlib import Path
from math import radians, cos, sin
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from pneumatic_kit import init, B, mount, pin, block, R, pose, ZERO
from service_ports import heater, port

OUT = Path(__file__).resolve().parents[1] / 'workshop' / 'InputKit'
POWER = (-12, 0, 111.5)
PANEL = (0, 17, 56)
PLUG = (22, 0, 103)


def rehearse(study):
    """Check the live heater plus intake from the normal standing eye."""
    heater()
    port(25,True)
    pose(B.MOUNTS['In25'],(-29,0,83),180)
    port(25,False)
    pose(B.MOUNTS['Out25'],(29,0,83))
    mount('Floor',ZERO)
    block('Ground',(0,0,-2),(1600,1600,4),'Night')
    if study:
        mount('Switch',ZERO)
        block('Body',(0,3,-2.1),(11,18,2.6),'Brass',1,.3)
        pin('Switch',ZERO,7,2.3,'Oxblood','Z')
        pin('Pilot',(0,8,0),4,2,'Ready','Z')
        mount('Control',ZERO)
        block('Panel',(1,0,0),(4,18,15),'Jade',1,.3,2,'X')
        mount('Connection',ZERO)
        pin('Socket',ZERO,9,3,'Brass','X')
    pose(B.MOUNTS['Switch'],POWER,180)
    pose(B.MOUNTS['Control'],PANEL,90)
    pose(B.MOUNTS['Connection'],PLUG)
    scene=B.scene
    def aim(data,pos,at):
        eye=bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(eye)
        eye.location=B.vec(pos)
        eye.rotation_euler=(B.vec(at)-eye.location).to_track_quat('-Z','Y').to_euler()
        return eye
    scene.camera=aim(bpy.data.cameras.new('First person'),(-84,84,167.5),(0,0,87))
    scene.camera.data.lens=36
    scene.world=bpy.data.worlds.new('Ceiling')
    scene.world.color=(.2,.2,.2)
    for name,pos,p in [('Reception',(-154,63,244),1430000),('Window',(123,95,195),1300000)]:
        light=bpy.data.lights.new(name,'AREA')
        light.energy=p
        light.size=155
        aim(light,pos,(0,0,72))
    scene.render.engine='CYCLES'
    scene.cycles.samples=3 if study else 10
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1440
    scene.render.resolution_y=1080
    scene.render.resolution_percentage=50 if study else 100
    scene.render.image_settings.file_format='PNG'
    if not study:
        scene.render.filepath='//InputKit.png'
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')),compress=True)
    scene.render.filepath=str(OUT.with_suffix('.study.png' if study else '.png'))
    bpy.ops.render.render(write_still=True)


def fixtures():
    """Independent cap and jewel allow switch travel and three lamp states."""
    mount('Switch',ZERO)
    block('Rubber gasket',(0,3.1,-3.05),(11.2,18,2.6),'Rubber',1.7,.28)
    block('Brass surround',(0,3.1,-1.74),(11.6,18.4,1.9),'Brass',1.7,.26)
    block('Lacquered panel',(0,3.1,-.88),(10.7,17.5,.61),'Night',1.42,.19)
    for x in (-4.22,4.22):
        for y in (-4.19,10.5):
            pin('Screw',(x,y,-.5),1,.32,'Steel','Z',3,.06)
            block('Slot',(x,y,-.328),(.6,.15,.04),'Black',.04,.01,1)
    for z,d,h,m in [(-.43,9,.59,'Oxide'),(-.1,8.41,.45,'Brass'),(.08,7.8,.39,'Rubber')]:
        pin('Recess',(0,0,z),d,h,m,'Z',6)
    for z,d,h,m in [(-.42,5.77,.7,'Oxide'),(-.08,5.41,.52,'Edge'),(.18,4.76,.56,'Lens')]:
        pin('Socket',(0,7.72,z),d,h,m,'Z',5)
    mount('SwitchCap',ZERO)
    pin('Shaft',(0,0,-.44),5.7,2.3,'Rubber','Z',5)
    pin('Piston',(0,0,.98),7.04,2.08,'Oxblood','Z',7,.4)
    pin('Inlay',(0,0,2.035),6.03,.18,'Oxide','Z',5)
    pin('Crown',(0,0,2.16),5.75,.21,'Oxblood','Z',6)
    # Stamped power symbol. Keep the central keyway clear.
    for i in range(-7,8):
        a=radians(18*i)
        block('Ring',(1.73*cos(a),1.73*sin(a),2.28),(.45,.69,.095),'Bone',
              .1,.036,1,turn=R('Z',-18*i))
    block('Power',(-1.54,0,2.28),(2.3,.47,.095),'Bone',.21,.036,2)
    for name,skin in [('Dark','Lens'),('Standby','Amber'),('On','Ready')]:
        mount('Indicator'+name,ZERO)
        pin('Jewel lip',(0,7.72,.55),4.25,.76,skin,'Z',6,.21)
        pin('Glass',(0,7.72,1.02),3.84,.86,skin,'Z',6,.37)

    mount('Control',ZERO)
    block('Service bezel',(.39,0,0),(2.8,17.85,14.9),'Rubber',1.43,.29,3,'X')
    block('Frame',(1.85,0,0),(1.35,17.62,14.65),'Brass',1.42,.25,3,'X')
    block('Plate',(2.55,0,0),(.71,16.54,13.57),'Night',1.16,.24,3,'X')
    for y in (-7,7):
        for z in (-5.41,5.41):
            pin('Screw',(2.94,y,z),.89,.34,'Steel','X',3)
    for z,y in ((3.9,2.7),(0,-3.1),(-3.9,1.56)):
        block('Slide rail',(2.99,0,z),(.52,11.7,.69),'Oxide',.29,.11,2,'X')
        block('Slide',(3.2,0,z),(.31,11.12,.38),'Black',.18,.06,2,'X')
        block('Trim',(3.61,y,z),(1.61,2.73,2.45),'Edge',.44,.24,2,'X')
        block('Pointer',(4.4,y,z),(.24,1.91,.61),'Bone',.22,.07,2,'X')

    mount('Connection',ZERO)
    # An inset connector on the machine face, local X normal.
    block('Packing',(0,0,0),(3.9,9.4,9.4),'Rubber',1.9,.26,3,'X')
    block('Socket rim',(1.95,0,0),(1.6,9.3,9.3),'Brass',1.88,.33,3,'X')
    for y in (-3.4,3.4):
        for z in (-3.4,3.4):
            pin('Socket screw',(2.78,y,z),.93,.46,'Steel','X',2)
    pin('Ring',(2.86,0,0),7.85,1.72,'Night','X',5)
    pin('Pilot rim',(3.61,0,0),6.75,.68,'Edge','X',6)
    pin('Socket well',(3.91,0,0),6.01,.37,'Aperture','X',5)
    for y in (-1.12,1.12):
        block('Collar',(4.17,y,0),(.69,1.4,3.69),'Steel',.59,.15,2,'X')
        block('Horn',(4.54,y,0),(.29,.66,2.51),'Pilot',.28,.1,2,'X')


def travel():
    """Match a latching press from the 30 fps gameplay camera."""
    B.scene.frame_start=1
    B.scene.frame_end=32
    B.scene.render.fps=30
    for name in ('IndicatorOn','IndicatorDark','IndicatorStandby'):
        pose(B.MOUNTS[name],POWER,180)
        for ob in B.PARTS[name]:
            for frame,mode in [(1,'Standby'),(6,'On'),(23,'Standby')]:
                ob.hide_render=ob.hide_viewport=not name.endswith(mode)
                for key in ('hide_render','hide_viewport'):
                    ob.keyframe_insert(data_path=key,frame=frame)
    for frame,d in [(1,0),(4,1.32),(7,.88),(18,.88),(21,1.32),(25,0),(32,0)]:
        pose(B.MOUNTS['SwitchCap'],(*POWER[:2],POWER[2]-d),180,frame=frame)
    B.scene.frame_set(9)


if __name__=='__main__':
    init()
    study='--study' in sys.argv
    if not study:
        fixtures()
        groups=B.export(OUT.with_suffix('.json'))
        assert len(groups)==7 and all(g['triangles'] for g in groups.values())
        travel()
    rehearse(study)
