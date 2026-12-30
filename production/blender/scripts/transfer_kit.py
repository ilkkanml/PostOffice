"""Blender service tool kit. Motion rigs use the same contact points as the game."""
from pathlib import Path
import sys, argparse, math, bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import postal_robots as B
from postal_robots import mount, pin, block, vec, R

def tools():
    # The actuator's frame runs along +X. Only its reach changes in the game.
    for name,paint in [('Mail','Jade'),('Sale','Oxblood')]:
        mount(name+'Crank',(0,0,0))
        pin('Pressed bearing',(0,0,0),9.12,6.8,'Night','Y',6,.18)
        for s in (-1,1):
            pin('Bearing cap',(0,s*3.37,0),8.43,.76,'Brass','Y',5,.09)
            pin('Motor plate',(0,s*3.79,0),7.3,.57,paint,'Y',5,.11)
            pin('Axle cap',(0,s*4.1,0),3.1,.6,'Steel','Y',4,.11)
        mount(name+'Boom',(0,0,0))
        block('Sliding guard',(5.,0,0),(10.,4.78,4.66),paint,1.13,.31,4,'X')
        for y in (-2.3,2.3):
            block('Edge seam',(5,y,0),(9.1,.24,.5),'Brass',.11,.05,2)
        for x in (.55,9.62):
            block('Packing ring',(x,0,0),(.72,5.02,4.95),'Night',1.17,.17,4,'X')
        pin('Piston',(14.,0,0),3.22,8.,'Brass','X',5,.09)
        pin('Seal',(17.,0,0),3.72,1.25,'Rubber','X',4,.09)
        pin('Extension',(18.,0,0),2.57,4.,'Steel','X',4,.09)
    mount('PickLink',(0,0,0))
    pin('Ball pivot',(0,0,0),5.25,4.7,'Brass','Y',5,.27)
    pin('Swivel',(0,0,0),3.33,5.36,'Night','Y',5,.17)
    pin('Head',(0,0,0),1.86,5.51,'Steel','Y')
    block('Slide',(6.35,0,0),(12.7,3.5,3.5),'Night',.88,.25,4,'X')
    for s in (-1,1):
        pin('Tie bar',(7.,s*1.77,0),.73,10.3,'Edge','X',3)
    pin('Retainer',(12.45,0,0),4.,1.49,'Brass','X')
    pin('Slide shaft',(16.,0,0),2.84,8.,'Steel','X')
    mount('PickPad',(0,0,0))
    # The zero plane is the rubber contact patch, not the motor centre.
    for x in (-1.64,1.64):
        for i in range(3):
            pin('Bellows',(x,0,.21+.37*i),2.97-.32*i,.42,'Rubber','Z',5,.055)
        pin('Union',(x,0,1.26),1.9,.42,'Oxide','Z')
    block('Vacuum shoe',(0,0,1.91),(6.1,3.25,1.06),'Brass',.84,.18,4)
    pin('Wrist',(0,0,3.1),3.18,3.98,'Night','Y',4,.13)
    pin('Joint',(0,0,3.1),1.93,4.22,'Edge','Y',4,.15)

def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    B.scene=bpy.context.scene
    B.scene.unit_settings.system='METRIC'
    B.scene.unit_settings.scale_length=.01
    B.scene.unit_settings.length_unit='CENTIMETERS'
    B.build()

def args():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--data',type=Path,required=True)
    ap.add_argument('--runtime',type=Path,required=True)
    options=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    sys.path.insert(0,str(options.runtime))
    return options

def export(make,path):
    original=B.PARTS
    B.PARTS={}
    make()
    B.export(path)
    original.update(B.PARTS)
    B.PARTS=original

def study():
    # Camera at a standing player's eye. Check space above the folded rear gate.
    for name in ('Mail','Sale'):
        zs=[(o.matrix_world@Vector(p)).z for ob in ('Body','Head') for o in B.PARTS[name+ob] for p in o.bound_box]
        print('ROBOT study',name,'range',min(zs),max(zs))
        for side in (-1,1):
            arm=B.PARTS[name+'Arm'+('R' if side>0 else 'L')]
            tips=[o for o in arm if o.name.startswith(('Soft paper grip','Felt pad'))]
            print('ROBOT old pad',name,[(o.name,tuple(round(v,2) for v in o.matrix_world.translation)) for o in tips])

def stage(opt,eye,target,lens=50):
    opt.preview=True
    B.studio(opt)
    cam=B.scene.camera
    cam.location=vec(eye)
    cam.rotation_euler=(vec(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    # The reference carts remain in the file, parked off the presentation floor.
    for cart in ('Mail','Sale'):
        ob=bpy.data.objects[cart+' / ground']
        ob.location.z=-380.
    for name,ob in B.MOUNTS.items():
        if not ob.parent:
            ob.location.z=-380.

def finish(opt):
    scene=B.scene
    scene.cycles.samples=10
    scene.render.resolution_percentage=82
    scene.render.filepath='//'+opt.output.with_suffix('.png').name
    bpy.ops.wm.save_as_mainfile(filepath=str(opt.output.resolve().with_suffix('.blend')),compress=True)
    scene.render.filepath=str(opt.output.resolve().with_suffix('.png'))
    bpy.ops.render.render(write_still=True)

def pose(ob,location,yaw=0,pitch=0,scale=(1,1,1),frame=None):
    ob.location=vec(location)
    ob.rotation_euler=(0,math.radians(-pitch),math.radians(-yaw))
    ob.scale=scale
    if frame:
        for key in ('location','rotation_euler','scale'):
            ob.keyframe_insert(data_path=key,frame=frame)

def clone(name,title):
    obj=bpy.data.objects.new(title,None)
    B.source.objects.link(obj)
    for src in B.PARTS[name]:
        ob=src.copy()
        B.source.objects.link(ob)
        ob.parent=obj
    return obj

def rehearsal(opt):
    from GripPath import sample,reach
    stage(opt,(-107,-192,166),(-24,0,56),46.)
    B.scene.frame_start=1
    B.scene.frame_end=26
    B.scene.render.fps=30
    robot=bpy.data.objects['Mail / ground']
    robot.location=(0,0,0)
    robot.rotation_euler.z=0.
    for name in ('MailArmL','MailArmR'):
        B.MOUNTS[name].location.z=-380
    arms=[[clone('MailCrank','Omuz'),clone('MailBoom','Piston'),clone('PickLink','Dirsek'),
           clone('PickPad','Vantuz')] for _ in range(2)]
    load=B.MOUNTS['MailLoad']
    for frame in range(1,27):
        t=(frame-1)/25
        bottom,yaw,limbs=sample(True,(0,0),0,0,50,(-63,0,81),0,t,True)
        pose(load,(*bottom[:2],bottom[2]+5),yaw,frame=frame)
        pose(B.MOUNTS['MailHead'],(13,0,61),0,22-7*math.sin(math.pi*t),frame=frame)
        for i,(a,b,c,d) in enumerate(limbs):
            def bar(obj,p,q):
                angle,tilt,stretch=reach(p,q)
                pose(obj,p,angle,tilt,(stretch,1,1),frame)
            axle,boom,link,pad=arms[i]
            pose(axle,a,frame=frame)
            bar(boom,a,b)
            bar(link,b,c)
            pose(pad,d,yaw,frame=frame)
            if .16<=t<=.84:
                assert abs(d[2]-bottom[2]-10)<1e-5
    for i in range(9):
        pose(clone('MailLoad','İstif'),(-63,0,4.5+9*i),i%3-1,scale=(1,1,.9))
    B.scene.frame_set(13)
    finish(opt)

if __name__=='__main__':
    opt=args()
    init()
    bpy.context.view_layer.update()
    study()
    export(tools,opt.data)
    rehearsal(opt)

