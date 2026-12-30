# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Build the playable archive, retaining the original architecture studies."""
import math
import random
import unreal as u
import ShiftLayout as L
import StampPeel
import ShiftInteriors, ShiftEquipment, ShiftPaper, ShiftDesk, ShiftPressArt
import ShiftTillArt
import NightAnnex, NightPortal
import CorridorSign


def tag(a,name,animated=True):
    a.set_editor_property('tags',['ShiftProp',name])
    if animated:
        a.root_component.set_mobility(u.ComponentMobility.MOVABLE)
    return a


def portal(s,r):
    """Portal through actual masonry, number facing both directions of travel."""
    x,sign,n=r['centre'],r['side'],r['n']
    y=r['edge']-sign*(20 if n!=14 else 28)
    height=max(312,r['h'])
    b=s.box
    if n!=14:
        for a in (-1,1):
            span=(r['w']+32)/2-80
            NightAnnex.fittings(s)[1](x+a*(80+span/2),y,0,-sign,span)
        if height>312:
            b((x,y+sign*10,(312+height)/2),(r['w']+32,20,height-312),'plaster',solid=True)
        b((x,y+sign*10,276),(160,20,72),'plaster',solid=True)
        # The hall and archive slabs meet at the back of the wall. Keep the
        # sill support below them instead of drawing a second floor on top.
        b((x,y+sign*10,-10.2),(190,20,20),'tile',solid=True)
        for a in (-1,1):
            span=r['w']/2-80
            b((x+a*(80+span/2),y+sign*20,64),(span,1.4,128),'teal')
            b((x+a*(80+span/2),y+sign*21,129),(span,3.6,5),'oak')
    for a in (-1,1):
        for off,wid,thick,mat in [(88,16.8,42.2,'walnut'),(98,4,45,'oak'),(82,2,45.4,'brass')]:
            b((x+a*off,y+sign*9,121),(wid,thick,242),mat)
        b((x+a*93,y+sign*8,14),(23,45,28),'darkstone')
    for z,wid,thick,h,mat in [(241,207,46,14,'oak'),(251,215,48,7,'walnut'),(256,220,49,2,'brass')]:
        b((x,y+sign*9,z),(wid,thick,h),mat)
    for direction in (-1,1):
        f=sign*direction
        b((x,y+9*sign+f*25,242),(64,3,29),'brass')
        b((x,y+9*sign+f*27,242),(60,2,26),'ebony')
        s.text((x,y+9*sign+f*28.3,242),'%02d'%n,19,90*f,'#F6DE8C')
    b((x,y+9*sign,.2),(160,31,.3),'darkstone')
    for off in (-12,12):
        b((x,y+9*sign+off,.46),(160,1.6,.18),'brass')
    # A projecting plate, visible even on the approach parallel to the wall.
    x+=127
    b((x,y-36*sign,250),(3.4,82,4),'iron')
    b((x,y-51*sign,233),(4,57,32),'brass')
    for a in (-1,1):
        b((x+a*2.4,y-51*sign,233),(1.4,53,29),'ebony')
        s.text((x+a*3.3,y-51*sign,233),'%02d'%n,19,180 if a<0 else 0,'#F6D4A0')
    s.light((x-54,y-98*sign,215),'#FFD89A',14,285,source=24,shadow=False)


def corridors(s):
    face,wall,_,glass,strip=NightAnnex.fittings(s)
    lo,hi=L.START,L.END
    mid=(lo+hi)/2
    centre=sum(L.AXES)/2
    length=hi-lo
    span=797
    b=s.box
    b(((2175+hi)/2,centre,-12),(hi-2175,span+40,24),'tile',solid=True)
    b((mid,centre,324),(length+4,span+40,24),'plaster',solid=True)
    wall(hi,centre,-1,0,span)
    wall(L.DIVIDER,centre,1,0,117)
    for i,axis in enumerate(L.AXES):
        sign=1-2*i
        outer=axis+sign*170
        inner=axis-sign*170
        NightPortal.build(s,axis,not i,True)
        wall((lo+L.DIVIDER)/2,inner,0,sign,L.DIVIDER-lo)
        for left,right in [(lo,L.BAY_START),(L.BAY_END,hi)]:
            wall((left+right)/2,outer,0,-sign,right-left)
        b((mid,axis,.085),(length,303,.17),'terrazzo')
        for a in (-1,1):
            for offset,width,mat in [(132,9,'inlay'),(121,2,'goldtile')]:
                end=L.TURN+offset*a*sign
                b(((end+2110)/2,axis+a*offset,.22),(end-2110,width,.2),mat)
            s.cyl((mid,axis+sign*(106+a*6),281),4.5,length,'iron',rot=(90,0,0))
        for j,x in enumerate(range(CorridorSign.FIRST_BAY,hi-155,450)):
            b((x-115,axis,301),(31,340,22),'chalk')
            lamp=0 if (j+i)%5==2 else (75 if j%3==0 else 48)
            strip(x,axis,lamp,'#BBD9D5' if i==0 else '#A8CADD')
            if not lamp:
                s.light((x,axis,213),'#9CB4C8',17,423,source=26,shadow=False)
            if j%2==0 and x<L.DIVIDER-150:
                glass(x,inner,0,sign,3)
                p=face(x,inner,0,sign)
                p(0,13,104,282,32,9,'walnut',True)
                p(0,11,62,275,20,76,'oak')
                for d in (-87,0,87):
                    p(d,21,62,79,5,66,'walnut')
        glass(hi,axis,-1,0,3)
        b((hi-18,axis,182),(6,192,38),'ebony')
        s.text((hi-23,axis,182),'01 - 07   >' if i else '<   08 - 13',20,180,'#FFDEAA')
        s.light((hi-103,axis,198),'#FFCC88',25,311,18,False)
    b((L.TURN,centre,.09),(300,154,.18),'terrazzo')
    strip(L.TURN,centre,59,'#CEDED6')
    for r in L.ROOMS:
        portal(s,r)
    # The last sign points back into the arcade, towards the 14th door.
    b(CorridorSign.BOARD,CorridorSign.SIZE,'ebony')
    s.text(CorridorSign.TITLE,CorridorSign.LEGEND,18,-90,'#E0C590')


class Group:
    def __init__(self,s,name,origin=(0,0,0),rev=False,moving=False):
        self.s,self.name,self.o,self.rev,self.moving=s,name,origin,rev,moving
        self.i=0

    def shape(self,kind,p,size,m,rot,solid):
        if getattr(self.s,'kit',None):
            handled=self.s.kit.replace(self,tag,solid)
            if handled=='model':
                self.i+=1
                return None
        x,y,z=p
        ox,oy,oz=self.o
        if self.rev:
            x=-x
            rot=(-rot[0],-rot[1],rot[2])
        a=self.s.shape(kind,(ox+x,oy+y,oz+z),size,m,rot,solid)
        if getattr(self.s,'kit',None) and handled=='collider':
            a.static_mesh_component.set_visibility(False,False)
        self.i+=1
        return tag(a,self.name+'_'+str(self.i),self.moving)

    def box(self,p,size,m,rot=(0,0,0),solid=False):
        return self.shape(0,p,size,m,rot,solid)

    def cyl(self,p,d,h,m,rot=(0,0,0),solid=False):
        return self.shape(1,p,(d,d,h),m,rot,solid)


def paper(s,r,lane,rng):
    """One scalable body per stack plus a loose letterhead on top."""
    prefix='L%d_%d_'%(r['n'],lane)
    rev=L.mirror(r,lane)
    for j,(x,y,count) in enumerate(L.piles(r,lane)):
        x,y=L.xy(r,lane,x,y)
        ang=rng.uniform(-3.,3.)
        h=count*.2
        k=prefix+'P'+str(j)
        tag(s.box((x,y,h/2),(22,11.2,h),'sheet'+str(rng.randrange(5)),(0,ang,0),True),k)
        tag(s.box((x+.25,y-.16,h+.075),(22,11.2,.15),'sheet3',
                  (0,ang+rng.uniform(-3.2,3.2),0)),k+'t')
        tag(s.box((x+8.5,y-3.1,h+.19),(3.3,3,.06),rng.choice(['teal','brick','jade','goldtile']),
                  (0,ang,0)),k+'s')
    ox=r['w']-255 if rev else 255
    ShiftEquipment.build(Group(s,prefix+'E',(ox,r['base'],0),rev))
    robot=Group(s,prefix+'R',(0,0,-400),moving=True)
    ShiftEquipment.robot(robot)
    # A non-driving second chassis checks the queue pocket under full occupancy.
    parked=Group(s,prefix+'Q',(r['w']-315 if rev else 315,r['base']+400,.4),not rev)
    ShiftEquipment.robot(parked)
    parked.box((-3,0,46.7),(21,14,1.1),'brass')
    for offset in (-5,5):
        parked.box((offset-3,0,47.4),(3,10,.4),'black')
    parked.box((0,0,22),(44,43,43),'teal',solid=True)
    tag(s.box((0,0,-400),(22,11,.22),'sheet3'),prefix+'cargo')
    tag(s.box((0,0,-400),(25,14,.23),'sheet3'),prefix+'belt')


def desk(s):
    # Low extension at hand height in front of the counter.
    import ShiftPress as P
    g=Group(s,'Desk')
    for p,size,skin,solid in ShiftPressArt.table_parts():
        if len(size)==2:
            g.cyl(p,*size,skin)
        else:
            g.box(p,size,skin,solid=solid)
    ShiftDesk.build(Group(s,'DeskTool',P.TOOL_ORIGIN))
    ShiftPressArt.build(s,Group)
    for i in range(5):
        letter,stamp=ShiftPressArt.starter(i)
        tag(s.box(letter,(32,18,.3),'sheet3',(0,-2+i*1.6,0)),'Intro%d'%i)
        tag(s.box(stamp,(4,3,.06),'brick'),'Stamp%d'%i)
    s.light((511,205,195),'#FFDB9C',19,245,source=13,shadow=False)


def hud(s):
    p=(0,0,-700)
    for name in ('Info','Help','Hint','Wallet','Quote','Risk'):
        tag(s.text(p,' ',.85,180,'#FFEECD'),'UI'+name)
        tag(s.box(p,(.1,20,1.5),'black'),'BG'+name)
        tag(s.box(p,(.1,.19,1.5),'goldtile'),'Bar'+name)
    tag(s.box(p,(.1,.13,.13),'tube'),'Aim')
    tag(s.box(p,(6.4,5.4,.08),'sheet3'),'TillStamp')
    for name,dims,mat in [('Hand',(18,31,.2),'sheet3'),('Line',(.29,12,.08),'iron'),
                          ('Line2',(.25,8,.08),'iron')]:
        tag(s.box(p,dims,mat),name)
    # Only one close-up stamp is needed, irrespective of the number of stacks.
    for name,_,_,_,sx,sy,_ in StampPeel.PIECES:
        tag(s.box(p,(sx,sy,.07),'sheet3'),name)
    dot=tag(s.box(p,(.29,.29,.29),'teal'),'Grip')
    dot.static_mesh_component.set_static_mesh(u.load_asset('/Engine/BasicShapes/Sphere'))


def build(s,Hall,mats):
    ShiftPaper.supply(mats)
    s.scope='corridor'
    corridors(s)
    s.scope=None
    desk(s)
    ShiftTillArt.build(s,Group,tag)
    hud(s)
    rng=random.Random(75014)
    for r in L.ROOMS:
        room=Hall(L.world(r,0,0)[:2],180 if r['side']==1 else 0)
        room.scope=r['n']
        ShiftInteriors.build(room,r)
        room.scope=None
        # A low, warm reflection at the belt brings out the brass and the rubber tyres.
        for lane in range(r['lanes']):
            sx,sy=L.xy(r,lane,247,r['base']+247)
            room.light((sx,sy,154),'#FED2A2',17,319,source=28,shadow=False)
        for lane in range(r['lanes']):
            paper(room,r,lane,rng)
        u.log('SHIFT built room %02d stacks %d'%(r['n'],r['slots']))
