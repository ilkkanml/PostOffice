# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a tabletop station and an independent cart line share a readable room?
# Date: 2026-12-28
"""Editor build for the alternate two-station playable demo."""
import CartArt
import LineArt
import ShredderModel
from Route import SOURCES, DOCK

def build(shape,label,make,light,u):
    R=u.Rotator
    cream,teal,ink,brass,mint,rust='#FFF1CD','#154744','#10292B','#E4AC4C','#65AEA0','#B63228'
    def block(name,xyz,size,c,rot=0):
        return shape(name,'box',xyz,size,c,rot)

    # Only the top assembly of the hand-fed machine is used at the desk.
    block('DesktopFoot',(-2,48,87.6),(28,48,3),teal,18)
    block('DeskTrayBase',(-2,48,89),(26,46,1),brass,18)
    # Independent floor-standing unit at the end of the conveyor.
    def station(name,kind,pos,size,color,yaw=0,solid=False):
        x,y,z=pos
        rot=yaw if isinstance(yaw,R) else R(yaw=yaw)
        rot=R(pitch=rot.pitch,yaw=rot.yaw-90,roll=rot.roll)
        if z<72:
            z*=.5
            size=(*size[:2],size[2]*.5)
        else:
            z-=36
        shape('LineMill'+name,kind,(-50+y-37,-218-x+4,z),size,color,rot,solid)
    ShredderModel.build(station,label,R)
    shape('LineMillBody','box',(-50,-218,23),(42,28,41),teal,solid=True)
    LineArt.build(shape,label,R)
    CartArt.build(shape,R)
    # A bound runner keeps the four pickup stations legible against the wood.
    block('RunnerEdge',(-230,18,.23),(251,341,.39),ink)
    block('RunnerTrim',(-230,18,.45),(246,336,.14),brass)
    block('Runner',(-230,18,.55),(242,332,.10),'#226158')
    for end in (-1,1):
        for side in (-1,1):
            block('Corner',(-230+end*107,18+side*159,.64),(14,1.5,.07),brass)
            block('Corner',(-230+end*114,18+side*152,.64),(1.5,14,.07),brass)
    for sign in (-1,1):
        block('Handoff',(-220+sign*25,-136,.65),(2,26,.09),brass)
        block('HandoffMark',(-220+sign*6,-143,.65),(14,3,.09),cream,sign*30)
    for i in range(8):
        block('PO_Target'+str(i),(0,0,-120),(9,2.4,.4) if i%2 else (2.4,9,.4),'#60EDAF')
    for i,(px,py) in enumerate(SOURCES):
        x=px+(-43 if i%2==0 else 43)
        block('SourceBase',(x,py,12),(31,42,24),teal)
        block('SourceRim',(x,py,24.5),(32,43,1.5),brass)
        block('SourceInset',(x,py,25.5),(30,41,.6),ink)
        for j in range(2 if i<3 else 1):
            z=27.5+j*3.4
            name='PO_Stack%d_%d_'%(i,j)
            block(name+'paper',(x,py,z),(23,33,3.1),cream if j else '#DAB57D',i*4-6)
            block(name+'stamp',(x-6,py-10,z+1.6),(6,5,.18),rust)
            block(name+'seal',(x-6,py-10,z+1.73),(3,2,.14),brass)
            for l in range(3):
                block(name+str(l),(x+l*2,py+1,z+1.6),(.7,13-l,.15),ink)
    # Flush dispatch markings, painted docking chevrons and power contacts.
    x,y=DOCK
    block('DockBase',(x,y,.55),(61,65,1),ink)
    block('DockBronze',(x,y,1.1),(58,62,.25),brass)
    block('DockPanel',(x,y,1.3),(55,59,.25),teal)
    block('DockCabinet',(x,y+35,24),(62,13,48),teal)
    block('DockCap',(x,y+35,49),(63,14,2),brass)
    block('DockLamp',(x,y+28,32),(46,2,9),ink)
    for j in range(5):
        block('DockLampBar',(x-17+8.5*j,y+26.8,32),(5,.6,5),'#60EDAF')
    for side in [-1,1]:
        block('BayRail',(x+side*28,y,2.8),(3.4,60,3),mint)
        block('DockMark',(x+side*6,y-1,1.58),(14,4,.25),cream,side*-32)
    label('DockLabel','SARJ',(x,y+34,50.3),8,ink,R(pitch=90,yaw=0))
    # A second camera is a view of this same world, not a separate mini-game.
    cam=make(u.CameraActor,'PO_Overhead',(-64,-28,325),R(pitch=-71,yaw=180))
    cam.camera_component.set_field_of_view(100)
    cam.camera_component.set_constraint_aspect_ratio(False)
    light('LineGlow',(-220,-146,263),145,'#FFE3BA',440,42)
    # A physical six-line slip with an ink blot on the last row.
    block('PO_ReceiptPaper',(-12,-30,87.4),(28,17,.45),'#FFFAE4')
    block('PO_ReceiptStripe',(-.4,-30,87.69),(1.1,16,.08),teal)
    label('PO_ReceiptMark','ALINDI',(-3,-30,87.78),3,rust,R(pitch=90,yaw=0))
    for i in range(6):
        block('PO_ReceiptInk'+str(i),(-6.4-i*3,-31,87.72),(.32,10,.08),ink)
        block('PO_ReceiptBox'+str(i),(-6.4-i*3,-24.4,87.72),(1.3,1.3,.08),teal if i<5 else rust)
    shape('PO_ReceiptBlot','sphere',(-21.4,-32,87.76),(2.1,5,.24),'#204A64')
    # Four parallel visuals for the deliveries and a stamp which arcs into the bag.
    for j in range(3):
        block('PO_Stream'+str(j),(0,0,-120),(17,26,1),cream)
        block('PO_Scan'+str(j),(0,0,-120),(6,6,.6),rust)
    block('PO_LiftPaper',(0,0,-120),(16,24,1.4),cream)
    for k,(sz,c) in enumerate([((4.5,4.3,.1),cream),((4.05,3.8,.1),rust),((2.1,1.7,.1),brass)]):
        block('PO_Fly'+str(k),(0,0,-120),sz,c)
    # Movable, camera-relative readouts. No viewport-dependent editor widgets.
    for k in ['Info','Hint','Mode']:
        label('PO_Hud'+k,'POSTA',(0,0,-150),.72,cream)
        for e,code in [('Bg',ink),('Edge',brass)]:
            a=block('PO_Hud'+k+e,(0,0,-150),(1,1,1),code)
            a.static_mesh_component.set_cast_shadow(False)
