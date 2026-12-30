"""Separate receiving throats, flush machine couplers and a cassette socket, in cm."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_kit import B, args, init, export, stage, finish, pose, mount, pin, block, R
import bpy

def bolts(xs,ys,z):
    for x in xs:
        for y in ys:
            pin('Rivet',(x,y,z),.91,.28,'Steel','Z',2)

def drum(x,z,w):
    pin('Feed roller',(x,0,z),3.82,w,'Steel','Y')
    for y in (-.31*w,0,.31*w):
        pin('Friction collar',(x,y,z),4.,2.9,'Rubber','Y')

def heater():
    mount('Heater',(0,0,0))
    for x in (-20,20):
        for y in (-13,13):
            pin('Leveller',(x,y,1.63),6,3.26,'Rubber','Z')
    for z,w,d,h,mat in [(5,50,36,5,'Night'),(8,49,35,1.5,'Brass'),
                         (39,48,34,61,'Jade'),(71,49,35,4,'Oxide'),(75,51,38,5,'Jade'),
                         (78,56,40,2,'Brass'),(80.8,58,39,3.6,'Night')]:
        block('Enamel shell',(0,0,z),(w,d,h),mat,2.7,.48,4)
    for sign in (-1,1):
        block('Lateral cover',(0,17*sign,92),(44,6,23),'Jade',2,.65,4)
        for i in range(-3,4):
            block('Heat sink',(i*5.25,20.06*sign,91.5),(2.7,.36,12),'Night',1,.09,3,'Y')
        block('Rubber seal',(0,sign*16,101.7),(43,7.8,2),'Night',1,.21,3)
        for x in (-17,17):
            pin('Motor cover',(x,20.3*sign,87),5.63,1.1,'Brass')
            pin('Bearing end',(x,20.94*sign,87),2.4,.43,'Steel')
        for z in (21,51):
            block('Recess',(0,17.14*sign,z),(33,.6,16),'Night',2.1,.21,3,'Y')
            for j in range(-2,3):
                block('Louvre',(0,17.63*sign,z+2.6*j),(30.6,1.2,1.55),'Jade',.45,.17,2)
    block('Front panel',(-24,0,38),(2,29,52),'Night',2,.35,4,'X')
    block('Service hatch',(-25,0,38),(1.3,27,50),'Jade',1.5,.4,4,'X')
    for i in range(6):
        block('Rib',(-25.91,0,20+i*2.9),(.9,20,1.48),'Night',.4,.16,3)
    for r,x,m in ((13,-25.7,'Brass'),(11.4,-26.2,'Night'),(10,-26.69,'Ivory')):
        pin('Thermostat',(x,0,51),r,1,m,'X',6)
    for i in range(9):
        import math
        a=math.radians(135-33.75*i)
        pin('Graduation',(-27.24,3.98*math.sin(a),51+3.98*math.cos(a)),.5,.15,'Night','X',1)
    block('Needle',(-27.35,-.94,52),(.26,.48,4.9),'Oxblood',.11,.04,2,'X',R('X',-42))
    pin('Pin',(-27.6,0,51),1.48,.5,'Brass','X')
    for x in (-18,-12,-6,0,6,12,18,24):
        drum(x,81.02,26)
    block('Top platen',(0,0,98),(41,28,5),'Night',1.2,.29)
    for x in (-19,19):
        pin('Heating element',(x,0,96),2.8,25,'Oxide')
        block('Inspection slit',(x*1.10,0,97),(.7,22,1.5),'Amber',.54,.2,3,'X')
    for z,w,d,h,m in ((102,44,39,3,'Brass'),(105,45,40,5,'Jade'),(107.3,34,32,.8,'Night')):
        block('Cap',(0,0,z),(w,d,h),m,2.32,.35,4)
    for x in range(-14,15,4):
        block('Grille',(x,0,107.9),(2.6,30,1.1),'Steel',.89,.3,3)
    bolts((-19,19),(-16,16),107.56)
    # Loading point in MailHandling. Top tangent Z=83.20 at X=-36.
    block('Loading sill',(-32,0,78),(24,30,3),'Jade',1.63,.35)
    for x in (-41,-36,-31,-26):
        drum(x,81.2,26)
    for s in (-1,1):
        block('Fence',(-32,14*s,82),(25,2,8),'Brass',1.12,.36,3,'Y')
        block('Outer rail',(-32,15*s,82),(23,.64,4.7),'Night',1.17,.25,3,'Y')
        for x in (-40,-32,-24):
            pin('Feed bearing',(x,15.55*s,82),2,.7,'Steel','Y',2)
        B.link('Brace',(-43,13*s,77),(-24,13*s,64),2.2,1.75,'Brass')

def cabinet():
    mount('Vault',(0,0,0))
    for z,w,h,m in ((4,48,8,'Night'),(8,49,1.1,'Brass'),(36,49,55,'Jade'),
                    (69,49,12,'Jade'),(75,52,2,'Brass'),(77.5,53,3,'Night'),
                    (80.1,52,2.2,'Jade'),(81.55,48,.9,'Rubber')):
        block('Case cabinet',(0,0,z),(w,w,h),m,2.8,.31,4)
    for sign in (-1,1):
        for x in (-20,20):
            block('Pillar',(x,sign*24.47,37),(3,1.8,56),'Oxide',.56,.2)
        block('Side panel',(0,24.63*sign,41),(30,1,44),'Night',2,.29,3,'Y')
        for z in range(24,61,5):
            block('Louvre',(0,25.31*sign,z),(27,1.52,2.9),'Jade',.91,.34,3)
    for z in (21,39,57):
        block('Drawer seam',(-24.62,0,z),(1.51,42,17),'Night',1.13,.44,3,'X')
        block('Drawer',(-25.31,0,z),(1.3,40,15.54),'Jade',1.21,.41,3,'X')
        for y in (-7,7):
            pin('Drawer stud',(-27.24,y,z+1.4),2.7,3.71,'Brass','X')
        pin('Pull',(-29,0,z+1.4),2.1,16,'Brass')
        block('Frame',(-26.33,0,z-4),(.9,12,4.8),'Brass',.55,.13,2,'X')
        block('Label',(-26.87,0,z-4),(.21,10.6,3.4),'Parchment',.37,.05,2,'X')
    for s in (-1,1):
        block('Guide',(0,s*11.18,83.03),(19,1.6,2.43),'Brass',.65,.21,3)
        block('Rail lining',(0,s*10.36,83.03),(17,.39,2.2),'Black',.15,.093,2)
        block('Rear stop',(8.29,s*6,83.38),(1.9,6.6,3.02),'Brass',.57,.27,3)
        for j in range(3):
            block('Registration',(-16+3.1*j,s*5.5,82.07),(1.56,4.2,.16),'Edge',.24,.055,2,turn=R('Z',s*33))
    bolts((-8,8),(-11.2,11.2),84.28)
    bolts((-20,20),(-20,20),82)

def port(w,inlet):
    # The port projects 1.8 cm beyond a machine. Preserve short links and tangency.
    mount(('In' if inlet else 'Out')+str(w),(0,0,0))
    col='Ready' if inlet else 'Amber'
    block('Mouth',(-1,0,-2.82),(4.21,w+2,5.1),'Night',.78,.28)
    for sign in (-1,1):
        y=(w*.5+1.27)*sign
        block('Cheek',(-1.33,y,1.43),(5.71,2.55,12.41),'Jade',1.21,.42,3,'Y')
        pin('Spindle',(.88,y,1.9),2.07,2.22,'Brass','X')
        block('Pinstripe',(.98,y,-2.81),(.51,2.61,1.44),'Brass',.43,.15,3,'X')
    block('Arch',(-1.38,0,7.66),(5.66,w+5,2.3),'Brass',.94,.29,3)
    block('Black trim',(-1.24,0,8.74),(4.11,w+2,.85),'Night',.34,.21,2)
    for x in (-1.39,.17):
        for side in (-1,1):
            block('Flow arrow',(x,side*1.04,9.21),(.83,2.87,.22),col,.2,.07,2,turn=R('Z',side*(35 if inlet else -35)))
    for sign in (-1,1):
        block('Lamp',(.8,sign*(w*.5-1.7),7.7),(1.8,3.31,1),col,.39,.15,3)
    pin('Pinch wheel',(0,0,4.98),2.5,w,'Rubber')
    pin('Idler',(-.36,0,-1.31),2.5,w,'Steel')

def make():
    heater()
    cabinet()
    for w in (14,25,48):
        port(w,True)
        port(w,False)
    mount('Basket',(0,0,0))
    block('Pan',(0,0,1),(24,30,2),'Night',2,.49)
    for s in (-1,1):
        for i in (-10.8,10.8):
            pin('Post',(i,13.8*s,11),2.31,21,'Brass','Z')
        for z in (4,8,12,16,20):
            block('Lath',(0,s*14,z),(22,1.79,3.1),'Jade',.66,.22)
            block('Lath',(11*s,0,z),(1.79,27,3.1),'Jade',.66,.22)
        block('Rim',(0,s*14,22),(24,2.1,2),'Brass',.9,.4)
        block('Rim',(11*s,0,22),(2.1,29,2),'Brass',.9,.4)

if __name__=='__main__':
    opt=args()
    init()
    export(make,opt.data)
    stage(opt,(-164,-204,166),(0,0,51),49)
    pose(B.MOUNTS['Heater'],(0,38,0))
    pose(B.MOUNTS['Vault'],(-4,-32,0))
    pose(B.MOUNTS['In14'],(22,-32,83))
    pose(B.MOUNTS['Out25'],(29,38,83))
    pose(B.MOUNTS['Basket'],(52,38,0))
    for ob in list(bpy.data.objects):
        if ob.name=='Dispatch preview':
            ob.parent=None
            pose(ob,(-4,-32,85))
    finish(opt)

