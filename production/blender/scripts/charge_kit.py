"""Service floor charging unit with spring collector, segmented gauge and waiting light."""
import sys, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_kit import B, args, init, export, stage, finish, pose, clone, mount, pin, block, R

def make():
    mount('Charger',(0,0,0))
    # Two flush steel tracks and a high-contrast surround. Keep turning radius clear.
    for a in (-1,1):
        for b in (-1,1):
            block('Insulated plate',(19.94*a,19.94*b,.075),(39.95,39.95,.17),'Night',.38,.057,2)
            for s in (0,90):
                x,y=(a*16.31,b*36.34) if s else (a*36.34,b*16.31)
                block('Bezel',(x,y,1.06),(6.69,32.4,1.76),'Jade',1.17,.43,3,turn=R('Z',s))
                block('Socket',(x,y,1.91),(4.21,31.94,.56),'Black',.87,.23,3,turn=R('Z',s))
                for i in range(3):
                    dx,dy=(a*(i+.5)*10.31,b*36.34) if s else (a*36.34,b*(i+.5)*10.31)
                    block('Smoked glass',(dx,dy,2.24),(2.92,8.44,.33),'Lens',.66,.13,3,turn=R('Z',s))
            block('Cast guard',(a*35.99,b*35.99,1.35),(7.69,7.69,2.53),'Brass',1.67,.5,4)
            pin('Anchor',(a*35.99,b*35.99,2.71),3.34,.53,'Night','Z')
            pin('Bolt',(a*35.99,b*35.99,3.02),2.42,.27,'Steel','Z',2)
        block('Wheel mat',(0,a*16.7,.185),(53,10,.16),'Rubber',1,.06,2)
        for i in range(-7,8):
            block('Grip',(i*3.37,a*16.7,.31),(1.74,9.32,.13),'Tread',.45,.042,2)
        for i in (-1,1):
            block('Contact strip',(i*17.,a*9,.34),(22,2.4,.28),'Brass',.74,.099,3)
        for j in (-1,1):
            for k in range(4):
                block('Alignment',(a*26.,j*(14+3.4*k),.41),(4.8,1.52,.16),'Edge',.35,.06,2,turn=R('Z',a*j*28))
    for d,z,m in [(24,.31,'Black'),(21,.56,'Brass'),(19,.79,'Rubber')]:
        pin('Receiver',(0,0,z),d,.46,m,'Z',8,.18)
    mount('Collector',(0,0,0))
    for j in range(5):
        pin('Sprung contact',(0,0,j*1.07+.61),16.8-.63*j,1.17,'Rubber','Z',5,.21)
        pin('Return spring',(0,0,j*1.07+.89),17.34-.68*j,.26,'Oxide','Z',5,.09)
    pin('Copper disk',(0,0,5.35),14.8,.9,'Edge','Z',6,.27)
    pin('Insulator',(0,0,5.87),11.3,.51,'Night','Z',6,.18)
    for i in (-1,1):
        pin('Terminal',(i*3.3,0,6.56),3.67,1.28,'Brass','Z',5,.19)
    for name,mat in [('LiveBar','Ready'),('HoldBar','Amber')]:
        mount(name,(0,0,0))
        block('Gauge',(0,0,0),(2.93,8.46,.38),mat,.68,.16,3)
    # Gimballed charging shoe for a second vehicle at a shared station.
    mount('Wing',(0,0,0))
    pin('Auxiliary plate',(0,0,.12),56,.25,'Night','Z',9,.085)
    for a in range(0,360,30):
        x=math.cos(math.radians(a))*26
        y=math.sin(math.radians(a))*26
        block('Rim',(x,y,.29),(2.4,12.3,.21),'Brass',.81,.07,2,turn=R('Z',-a))
    mount('PilotBand',(0,0,0))
    for a in range(0,360,30):
        x=math.cos(math.radians(a))*26
        y=math.sin(math.radians(a))*26
        block('Pulse',(x,y,.49),(2.3,9.3,.26),'Ready',.79,.08,2,turn=R('Z',-a))

if __name__=='__main__':
    opt=args()
    init()
    export(make,opt.data)
    stage(opt,(94,-136,154),(0,0,23),55)
    sale=B.bpy.data.objects['Sale / ground']
    sale.location=(0,0,.24)
    sale.rotation_euler.z=0
    for child in sale.children:
        if child.name.startswith('Dispatch preview'):
            child.location.z=-350
    pose(B.MOUNTS['Charger'],(0,0,0))
    for j in range(6):
        for a in range(0,360,90):
            lamp=clone('LiveBar','Şarj')
            for frame,level in ((1,-1),(3+12*j,-1),(4+12*j,2.46)):
                x,y=B.vec((36.34,(j-2.5)*10.31,0))[:2]
                v=R('Z',a)@B.Vector((x,y,level))
                pose(lamp,(v.x,-v.y,level),-a,frame=frame)
    for frame,h in ((1,.18),(11,1),(80,1),(91,.18)):
        pose(B.MOUNTS['Collector'],(0,0,.2),scale=(1,1,h),frame=frame)
        pose(B.MOUNTS['SaleHead'],(13,0,59),0,22.-14*h,frame=frame)
    B.scene.render.fps=30
    B.scene.frame_end=91
    B.scene.frame_set(55)
    finish(opt)

