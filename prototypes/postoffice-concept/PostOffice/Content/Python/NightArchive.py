# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a narrow, dim archive wing read as part of the arcaded post hall?
# Date: 2026-12-29
"""Connected double corridor. Coordinates are local to the hall, in centimetres."""
from NightAnnex import fittings
import NightPortal

# Outer walls, central partition and passages through the old postal hall.
AXES=(91,-366)
START=2168
END=5980
TURN=5780
DIVIDER=5600
WIDTH=340
BAYS=tuple(2470+472*i for i in range(7))

def build(s):
    box,light,cyl=s.box,s.light,s.cyl
    face,wall,door,glazing,strips=fittings(s)
    length=END-START
    mid=(END+START)/2
    centre=sum(AXES)*.5
    span=AXES[0]-AXES[1]+WIDTH
    # Extend the floor from the true end of the old floor slab, not the wall.
    box(((2175+END)/2,centre,-12),(END-2175,span+40,24),'tile',solid=True)
    box((mid,centre,324),(length+4,span+40,24),'plaster',solid=True)
    wall(END,centre,-1,0,span+40)
    wall(DIVIDER,centre,1,0,span-WIDTH*2)
    for side,axis in enumerate(AXES):
        main=side==0
        direction=1 if main else -1
        outer=axis+direction*WIDTH/2
        inner=axis-direction*WIDTH/2
        wall(mid,outer,0,-direction,length)
        wall((START+DIVIDER)*.5,inner,0,direction,DIVIDER-START)
        NightPortal.build(s,axis,main)
        # A visitor can follow the dark parallel strips all the way around the bend.
        box((mid,axis,.08),(length,WIDTH-42,.16),'terrazzo')
        for j in (-1,1):
            for offset,w,mat in [(134,8,'inlay'),(124,2.5,'goldtile')]:
                d=axis+offset*j
                end=TURN+offset*j*direction
                box(((end+2100)*.5,d,.215),(end-2100,w,.095),mat)
        box((2152,axis,.3),(17,201,.28),'darkstone')
        for x in (2145,2159):
            box((x,axis,.48),(1.15,201,.13),'brass')
        for j in (0,1):
            pipe=axis+direction*(104+j*12)
            cyl((mid,pipe,281),4.3,length,'iron',rot=(90,0,0))
            for x in range(2260,END,472):
                cyl((x,pipe,281),7,8,'brass',rot=(90,0,0))
                box((x,pipe,286),(4,4,9),'iron')
        # Every room gets one brass plaque and a matching hanging blade sign visible
        # from both directions. The narrow inner wall has no extra numbered doors.
        for i,x in enumerate(BAYS):
            number=(i+1 if main else 14-i)
            label='%02d'%number
            door(x,outer,0,-direction,label,-90*direction,leak=number in (1,9))
            sign_y=outer-48*direction
            box((x,outer-29*direction,251),(4,65,4),'iron')
            for delta in (-16,16):
                cyl((x,sign_y+delta,245),1.5,10,'brass')
            box((x,sign_y,228),(4,46,29),'brass')
            for a in (-1,1):
                box((x+a*2.3,sign_y,228),(1.2,43,26),'ebony')
                s.text((x+a*3.3,sign_y,228),label,17,180 if a<0 else 0,'#F4D79E')
            # The plaque and the projecting numbers must stay legible between lamps.
            light((x-6,outer-103*direction,202),'#FFE0A3' if number in (1,7,8,14) else '#C4CBC8',
                  5.2,199,source=14,shadow=False)
            # Opaque glazed sorting partitions and partially bricked-up bays.
            if i not in ((2,5) if main else (1,4)):
                glazing(x,inner,0,direction,3)
                p=face(x,inner,0,direction)
                p(0,12,67,278,20,91,'ebony')
                p(0,13,18,284,25,15,'darkstone')
                p(0,13,104,283,35,8,'walnut',True)
                p(0,31,104,284,2,2,'brass')
                for off in (-89,0,89):
                    p(off,22,62,80,5,66,'oak')
                    p(off,24,62,71,5,58,'walnut')
                p(0,8,273,284,20,8,'oak')
                p(0,8,282,290,26,10,'walnut')
                if number in (1,11):
                    fitting(s,x,inner+direction*65)
            else:
                p=face(x,inner,0,direction)
                for off in (-106,106):
                    p(off,7,154,24,14,308,'plaster',True)
                    p(off,13,67,25,4,134,'teal')
                    p(off,16,138,27,7,5,'oak')
                p(0,1,215,139,7,47,'ebony')
                p(0,5,215,135,3,42,'iron')
                for dz in range(201,230,7):
                    p(0,9,dz,125,5,3,'darkstone')
            # Real spans break up the corridor without obstructing headroom.
            for height,depth,w,mat in [(300,24,27,'plaster'),(287,3,32,'chalk')]:
                box((x-208,axis,height),(w,WIDTH,depth),mat)
            if i in (1,4,6):
                for dx in (100,125):
                    cyl((x+dx,outer-direction*17,154),7,308,'iron')
                    for z in (17,115,251):
                        cyl((x+dx,outer-direction*17,z),11,5,'brass')
            cd=([39,0,68,0,57,0,61] if main else [44,56,0,54,0,45,0])[i]
            strips(x+21,axis,cd,'#C5E4D8' if main else '#CCE1ED')
            if not cd:
                light((x,axis,235),'#99ADC5',10,435,source=34,shadow=False)
        # Push a small amount of cool light into each threshold from inside.
        light((2270,axis,225),'#ACC7CE',14 if main else 9,334,source=22,shadow=False)
    box((TURN,centre,.085),(298,AXES[0]-AXES[1]-298,.17),'terrazzo')
    for offset,w,mat in [(134,8,'inlay'),(124,2.5,'goldtile')]:
        for a in (-1,1):
            box((TURN+offset*a,centre,.211),(w,AXES[0]-AXES[1]+2*a*offset,.105),mat)
    # The far fanlight silhouetted at the end of both sight lines is the turn.
    for side,axis in enumerate(AXES):
        glazing(END,axis,-1,0,3)
        # From a distance the return passage is hidden behind the divider.
        # Mount directions on the last window, where the visitor first looks.
        sign=1 if side else -1
        box((END-18,axis,179),(6,154,39),'brass')
        box((END-22,axis,179),(3,150,35),'ebony')
        s.text((END-24,axis-19*sign,179),'01 - 07' if side else '08 - 14',
               22,180,'#FFEDBE')
        box((END-25,axis+45*sign,179),(2,31,2.8),'goldtile')
        for tilt in (-1,1):
            box((END-25,axis+55*sign,179+tilt*5),(2,16,3.5),'goldtile',
                rot=(-tilt*sign*43,90,0))
        light((END-105,axis,238),'#FFE0B2',11,270,source=15,shadow=False)
    for i in range(3):
        box((END-9,centre+12*i-12,155),(13,6,310),'iron')
    strips(TURN,centre,55,'#C1DAD4')
    light((END-94,AXES[1],205),'#759DBF',16,368,source=23,shadow=False)
    light((TURN-7,AXES[0],102),'#B7CADF',8,305,source=10,shadow=False)

def fitting(s,x,y):
    """Match the enamel lamp and amber pool in the selected annex study."""
    s.cyl((x,y,264),2.2,95,'iron')
    s.cyl((x,y,307),16,8,'iron')
    for z,d,h,m in ((222,10,12,'brass'),(217,18,6,'jade'),(213,28,5,'jade'),
                    (210,35,3,'jade'),(208,36,1.5,'brass'),(207,32,1,'bulb'),(204,9,5,'bulb')):
        s.cyl((x,y,z),d,h,m)
    s.light((x,y,195),'#FFC17B',28,314,source=11)
