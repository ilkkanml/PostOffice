# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the archive's other rooms carry the story without interrupting work?
# Date: 2026-12-29
"""The quiet parts of the night. All positions use the room's local centimetres."""
import math
import ShiftLayout as L
from ShiftLookingGlass import Reflection

TARGETS={2:(669,578,158),4:(732,864,142),6:(531,781,2),
         9:(560,18,158),10:(456,23,148),12:(574,20,158),13:(574,155,5)}
CAPTIONS={2:'Posta gözlerinden bir ses',4:'Kolonun arkasında bir adım',
          6:'Islak bir ayak sesi',9:'Metal kapak kayıyor',
          10:'Posta kapağı açılıyor',13:'Taş üzerinde bir tekerlek'}
SPAN=3.


class Visit:
    """A rise in throughput or a robot crossing a trigger never advances the story."""
    def __init__(self):
        self.seen=set()
        self.enter(0)

    def enter(self,n):
        self.room=n
        self.last=None
        self.moved=0.
        self.still=0.
        self.elapsed=0.
        self.saw_box=False

    def step(self,n,dt,x,y,dx,dy,dz,free):
        if self.room!=n:
            self.enter(n)
        if n not in TARGETS or n in self.seen:
            return False
        if not free:
            self.last=None
            self.still=0.
            return False
        if self.last:
            delta=math.dist(self.last,(x,y))
            if delta>100:  # A jump to another test viewpoint is not a footstep.
                self.enter(n)
            elif delta>.55:
                self.moved+=delta
                self.still=0.
            else:
                self.still+=dt
        self.last=(x,y)
        self.elapsed+=dt
        if self.elapsed<.22:
            return False
        a,b,h=TARGETS[n]
        a-=x
        b-=y
        distance=math.hypot(a,b)
        facing=(a*dx+b*dy)/max(distance,1.)
        sight=(a*dx+b*dy+(h-161)*dz)/max(math.hypot(distance,h-161),1.)
        if n==2:
            if distance<284 and facing>.53:
                self.saw_box=True
            fire=self.saw_box and distance<380 and facing<-.24
        elif n==4:
            fire=810<y<1014 and x<705 and distance<476 and sight>.63
        elif n==6:
            fire=(410<x<814 and 485<y<990 and self.moved>=53 and self.still>=.47)
        elif n in (9,10,12):
            fire=distance<328 and sight>.76
        else:
            fire=195<y<826 and abs(x-574)<235 and facing>.54
        if fire:
            self.seen.add(n)
        return fire


class Echoes:
    def __init__(self,game):
        import ShiftEchoArt, ShiftEchoFoley, ShiftLookingGlass
        self.art=ShiftEchoArt.Props(game.actors)
        self.audio=ShiftEchoFoley.Foley(game)
        self.glass=ShiftLookingGlass.Glass(game.actors)
        self.visit=Visit()
        self.active=0
        self.age=0.

    def step(self,g,n,dt,light):
        if n:
            r=L.ROOMS[n-1]
            x,y=L.local(r,*g.eye[:2])
            dx,dy,dz=-r['side']*g.look[0],-r['side']*g.look[1],g.look[2]
        else:
            x=y=dx=dy=dz=0.
        free=not (g.order or g.sale.busy or g.flying)
        mirror=self.glass.state
        if n==7 and free:
            mirror.step(dt,x,y,g.eye[2],dx,dy,dz,light)
        elif n!=7:
            mirror.leave()
        self.glass.draw()
        self.audio.update(n,dt,mirror.held)
        if self.active:
            self.age=SPAN if n!=self.active else min(SPAN,self.age+dt)
            self.art.pose(self.active,self.age,SPAN)
            if self.age>=SPAN:
                self.active=0
        if self.visit.step(n,dt,x,y,dx,dy,dz,free):
            self.active=n
            self.age=0.
            source=(574,459,11) if n==13 else TARGETS[n]
            self.audio.cue(n,L.world(r,*source))
            self.art.pose(n,0.,SPAN)

    def caption(self):
        return CAPTIONS.get(self.active,'') if self.age<2.1 else ''
