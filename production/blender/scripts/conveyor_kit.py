"""Roller tables, driven shafts and physical samples. Top tangent is local Z=0."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_kit import B, args, init, export, stage, finish, pose, clone, mount, pin, block, R

def deck(w):
    # All sizes have identical end datums at x=+-20. Housing stays below tangent.
    mount('Bed'+str(w),(0,0,0))
    block('Pressed pan',(0,0,-5.4),(40,w-2,4.18),'Night',.61,.36,2)
    block('Return surface',(0,0,-1.99),(40,w-3.8,3.01),'Tread',.47,.18,2)
    for s in (-1,1):
        y=s*(w*.5-1)
        block('Stringer',(0,y,-3.29),(40,2,10.25),'Jade',.74,.26,3,'Y')
        block('Folded rail',(0,y,1.7),(40,2.27,.89),'Edge',.38,.19,3)
        block('Flange',(0,y,-7.46),(40,2.23,1.1),'Oxide',.4,.23,2)
        block('Inset',(0,y+s*1.02,-2.91),(37,.33,3.44),'Night',.64,.13,2,'Y')
        for x in (-15.,0.,15.):
            pin('Outer boss',(x,y+s*.91,-3.),3.76,.86,'Brass','Y',3)
            pin('Screw',(x,y+s*1.46,-3.),1.83,.59,'Steel','Y',2)
        for x in (-18,18):
            pin('Stud',(x,y,2.18),.86,.19,'Steel','Z',2)
        for x in (-12,12):
            for j in (-1,1):
                block('Chevron',(x,y+.42*j,2.187),(.91,1.14,.15),'Night',.16,.06,2,turn=R('Z',-j*32))
    # Leave the central active roller free. The two polished idlers carry the return run.
    for x in (-15.,15.):
        pin('Fixed idler',(x,0,-3.04),6.,w-4,'Steel','Y',4)
        for y in (-(w-7)*.5,(w-7)*.5):
            pin('Idler rim',(x,y,-3.04),6.06,.69,'Brass','Y',3)
    # The drive axis is +Y. A brass witness mark reveals actual direction and speed.
    mount('Drive'+str(w),(0,0,0))
    pin('Driven roller',(0,0,0),5.95,w-4.1,'Rubber','Y',5)
    for i in range(-int((w-6)/6),int((w-6)/6)+1):
        pin('Machined bands',(0,i*3,0),6,1.89,'Steel','Y',4)
    for s in (-1,1):
        block('Index mark',(0,0,s*2.984),(.52,w-4.34,.053),'Edge',.024,.018,2)
        pin('Hub',(0,s*(w*.5+.67),0),3.17,.37,'Night','Y',3)
        block('Pointer',(.6,s*(w*.5+.88),0),(1.62,.21,.62),'Edge',.16,.07,2,'Y')
    mount('Corner'+str(w),(0,0,0))
    block('Transfer plate',(0,0,-3.21),(40,w,5.92),'Night',.61,.28,2)
    for s in (-1,1):
        block('Bumper',(0,s*(w*.5-1),-.65),(40,2,5.18),'Jade',.41,.19,2)
        block('Trim',(0,s*(w*.5-1),1.99),(40,2.02,.42),'Brass',.14,.08,2)

def samples():
    for heat in (True,False):
        mount('WarmLetter' if heat else 'SpentLetter',(0,0,0))
        block('Gummed edge',(0,0,.09),(11.2,22,.18),'Bone',.14,.037,2)
        for s in (-1,1):
            block('Flap',(.82,5.24*s,.195),(.093,11.28,.024),'Parchment',.021,.009,1,turn=R('Z',s*21))
        if heat:
            block('Perf',(-2.76,8.,.22),(3.44,3.97,.074),'Ivory',.1,.027)
            block('Print',(-2.76,8.,.27),(3.,3.43,.049),'Oxblood',.04,.013)
            pin('Cancellation',(-2.76,8.,.301),1.74,.037,'Edge','Z',3,.011)
    mount('StampSlip',(0,0,0))
    block('Stamp paper',(0,0,.11),(4.2,5.22,.22),'Ivory',.1,.068,2)
    block('Ink',(0,0,.241),(3.64,4.62,.06),'Oxblood',.08,.02,2)
    pin('Medallion',(0,0,.28),2.47,.04,'Edge','Z',4,.012)
    for s in (-1,1):
        for j in range(-4,5):
            block('Tooth',(s*2.18,.54*j,.105),(.28,.29,.17),'Ivory',.09,.024,1)
    mount('Support',(0,0,0))
    block('Leg',(0,0,20),(5.8,5.8,38.5),'Jade',.76,.33,3)
    block('Ferrule',(0,0,2.12),(6.64,6.64,1.56),'Brass',.67,.26,2)
    block('Boot',(0,0,.78),(8.,8.,1.56),'Rubber',.88,.31,2)
    block('Connection',(0,0,37.46),(8.4,6.2,5.04),'Night',.54,.32,2)
    pin('Spindle',(0,0,37.7),2.78,7.14,'Brass','Y',3)

def make():
    for w in (18,28,60):
        deck(w)
    samples()

if __name__=='__main__':
    opt=args()
    init()
    export(make,opt.data)
    stage(opt,(-112,-155,158),(0,0,68),46)
    for w,y in [(28,-15),(18,23)]:
        for j in range(-1,2):
            x=j*40
            pose(clone('Bed'+str(w),'Konveyör'),(x,y,83))
            roll=clone('Drive'+str(w),'Mil')
            for i in range(1,32):
                pose(roll,(x,y,80),0,-(i-1)*40,frame=i)
            if j:
                for s in (-1,1):
                    pose(clone('Support','Ayak'),(x,y+s*(w*.5-4),0),scale=(1,1,1.9))
    for i in range(1,32):
        pose(B.MOUNTS['WarmLetter'],(-50+3*i,-15,83.06),frame=i)
        pose(B.MOUNTS['StampSlip'],(-37+3*i,23,83.06),frame=i)
    B.scene.render.fps=30
    B.scene.frame_end=31
    B.scene.frame_set(14)
    finish(opt)

