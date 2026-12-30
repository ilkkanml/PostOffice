# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a new campaign earn the first key and automate without developer grants?
"""An input-only route. Measurements are made by FirstShiftStudy, not the driver."""
from pathlib import Path
import math
import sys
from CampaignStore import ITEMS,CHAPTERS
import Progression

DESK=(458,139,-24,90)
TILL=(680,139,-16,85)
PILE=(460,-319,-4,-90)
BUY=('bag','hand','bag','grab','peel','heater','separator','mill','checker','belt','robot','dock','case','key')


class Driver:
    def __init__(self,study):
        self.study=study
        self.c,self.g,self.u=study.c,study.g,study.u
        self.shot,self.event=study.shot,study.event
        self.dt=.025

    def version(self):
        return tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in
                     (Path(__file__),Path(__file__).with_name('FirstShiftLine.py')))

    def wait(self,seconds):
        end=self.g.clock+seconds
        while self.g.clock<end:
            yield None

    def until(self,predicate,msg,limit=4.5):
        deadline=self.g.clock+limit
        while not predicate():
            if self.g.clock>=deadline:
                raise RuntimeError((msg,self.g.press.phase,self.c.page,self.g.guide.cue))
            yield None

    def tap(self,key,delay=.18):
        yield key
        yield None
        yield from self.wait(delay)

    def _aim(self,pitch,yaw):
        g=self.g
        a=pitch-g.pitch
        b=(yaw-g.yaw+180.)%360.-180.
        fraction=min(1.,max(2.,240.*self.dt)/max(abs(a),abs(b),.01))
        g.pc.set_control_rotation(self.u.Rotator(pitch=g.pitch+a*fraction,yaw=g.yaw+b*fraction))
        return abs(a)+abs(b)

    def look(self,pitch,yaw):
        end=self.g.clock+3.
        while self._aim(pitch,yaw)>2.:
            if self.g.clock>end:
                raise RuntimeError('Unable to turn')
            yield None
        yield from self.wait(.12)

    def walk(self,x,y,pitch,yaw):
        """Follow the actual capsule and stop at walking speed, no location writes."""
        g=self.g
        if self.c.page or g.view_start or g.sale.busy or (g.order and g.press.phase!='carry'):
            raise RuntimeError('Movement locked')
        start=g.clock
        best=math.dist(g.eye[:2],(x,y))
        progress=start
        for attempt in range(3):
            while True:
                a,b=x-g.eye[0],y-g.eye[1]
                length=math.hypot(a,b)
                if length<=5.5:
                    break
                if length<best-1.:
                    progress=g.clock
                    best=length
                if g.clock-progress>2.2 or g.clock-start>25.:
                    raise RuntimeError(('Walk blocked',x,y,round(length,1)))
                self._aim(pitch if length<85 else -5,yaw if length<85 else math.degrees(math.atan2(b,a)))
                g.pawn.add_movement_input(self.u.Vector(a/length,b/length,0.),min(1.,length/32.))
                yield None
            yield from self.wait(.14)
            if math.dist(g.eye[:2],(x,y))<10.:
                break
        yield from self.look(pitch,yaw)

    def select(self,index):
        _,rows=self.c.rows()
        assert 0<=index<len(rows)
        for i in range(len(rows)+1):
            if self.c.cursor==index:
                yield from self.tap('Enter',.27)
                return
            yield from self.tap('Down' if self.c.cursor<index else 'Up',.092)
        raise RuntimeError('Menu cursor stuck')

    def row(self,text):
        _,rows=self.c.rows()
        matching=[i for i,(label,fn) in enumerate(rows) if text in label and fn]
        if not matching:
            raise RuntimeError(('Missing action',self.c.page,text,[label for label,_ in rows]))
        yield from self.select(matching[0])

    def buy(self,k):
        c=self.c
        if k=='key':
            before=c.unlocked
            yield from self.tap('Tab')
            yield from self.row('anahtarı')
            self.shot('KeyProgress')
            yield from self.wait(.6)
            yield from self.row('Anahtarı al')
            assert c.unlocked==before+1
        else:
            before=c.level(k)
            if not c.page:
                yield from self.tap('Tab')
                yield from self.row('Memurun not defteri')
            assert c.page=='book',c.page
            idx=list(ITEMS).index(k)
            yield from self.select(next(j for j in range(3) if idx<CHAPTERS[j+1]))
            yield from self.row(ITEMS[k][1])
            assert c.page=='item/'+k,c.page
            if k in ('bag','heater','separator','seller'):
                self.shot('Upgrade_'+k)
                yield from self.wait(.68)
            yield from self.row('Satın al')
            if c.level(k)!=before+1:
                raise RuntimeError(('Purchase failed',k,c.money,c.notice))
            if c.page=='setup/'+k:
                yield from self.row('Şimdi yerleştir')
                yield from self.tap('E')
                yield from self.row('Önerilen konum')
                yield from self.row('Yerleştir')
                if not c.installed('0:0',k):
                    raise RuntimeError(('Commissioning failed',k,c.placement.reason))
        if c.page:
            yield from self.tap('Tab')
        yield from self.wait(.2)

    def peel(self):
        g=self.g
        first=not g.stamps
        if g.press.phase=='carry':
            yield from self.until(lambda:g.press.released and g.press.progress==1.,'release')
            yield from self.wait(.65 if first else .21)
            yield from self.tap('E')
        yield from self.until(lambda:g.press.phase=='tray','tray')
        yield from self.wait(.75 if first else .17)
        yield from self.tap('E')
        yield from self.until(lambda:g.press.phase=='lever','lever')
        if first:
            self.shot('Press')
        yield from self.wait(1.15 if first else .2)
        yield from self.tap('E')
        yield from self.until(lambda:g.press.phase=='peel' and g.ready,'press')
        yield from self.wait(.9 if first else .23)
        self.shot('Peel')
        for i in range(21):
            if g.peeled or g.press.phase!='peel':
                break
            yield ('LeftMouseButton',(0.,2.1))
        yield from self.until(lambda:not g.order and not g.flying,'peeling')
        yield from self.wait(.2)

    def sale(self):
        g=self.g
        if not g.sale._near(g):
            yield from self.walk(*TILL)
        yield from self.wait(.35)
        yield from self.tap('E')
        yield from self.until(lambda:g.sale.armed and g.sale.state=='quote','quote')
        self.shot('Offer')
        yield from self.wait(1.6 if not g.guide.done else .45)
        yield from self.tap('E')
        yield from self.until(lambda:not g.sale.busy,'till')
        yield from self.wait(.22)

    def earn(self):
        g,c=self.g,self.c
        if not g.intro and not c.hands.desk and not g.order and not g.till.full:
            if g.eye[1]>-210:
                yield from self.walk(460,90,-5,-90)
            yield from self.walk(*PILE)
            if not g.find():
                yield from self.look(-15,-90)
            self.shot('Pile')
            yield from self.tap('E',.35)
            if not g.order:
                raise RuntimeError('No accessible lobby envelope')
            if c.hands.count(c)<min(c.value('hand'),g.till.capacity-g.till.count):
                yield from self.tap('E',.27)
            self.shot('Carry')
        if not g.till.full:
            yield from self.walk(*DESK)
            while not g.till.full:
                if not g.order:
                    if not c.hands.desk and not g.intro:
                        break
                    if not g.guide.done:
                        self.shot('Desk')
                        yield from self.wait(1.9)
                    yield from self.tap('E')
                if not g.order:
                    raise RuntimeError(('No pickup at desk',len(c.hands.desk),g.intro))
                yield from self.peel()
        if g.till.count:
            if not g.guide.done:
                self.shot('ToTill')
                yield from self.wait(1.25)
            yield from self.sale()

    def visit(self):
        """Walk through the unlocked threshold, then save via the normal shift menu."""
        import ShiftLayout as L
        room=L.ROOMS[1]
        self.event('depart_for_02')
        yield from self.walk(682,91,-4,0)
        yield from self.walk(room['centre'],91,-4,90)
        yield from self.walk(*L.waypoint(room,125))
        yield from self.wait(1.)
        if self.g.active!=2:
            raise RuntimeError(('Door 02',self.g.active))
        self.shot('Inside02')
        yield from self.tap('Tab')
        yield from self.row('Kaydet')
        self.event('menu_save_02')
        if self.c.page:
            yield from self.tap('Tab')
        yield from self.walk(room['centre'],91,-4,180)
        yield from self.walk(680,91,-10,90)
        self.event('returned_02')

    def run(self):
        g,c=self.g,self.c
        yield None
        if self.study.elapsed<2.:
            yield from self.wait(.85)
            self.shot('Entrance')
            yield from self.wait(3.)
            yield from self.walk(-125,91,-4,0)
            yield from self.walk(460,91,-12,90)
        if not c.book:
            if not g.guide.done:
                yield from self.earn()
            yield from self.wait(2.8)
            self.shot('Drawer')
            yield from self.wait(.95)
            yield from self.tap('E',.32)
            assert c.book and c.page=='book'
            self.shot('Notebook')
            yield from self.wait(2.5)
        seen={}
        for k in BUY:
            if k=='key':
                if c.unlocked>=2 or not Progression.can_buy_key(c):
                    continue
                price=0
            else:
                seen[k]=seen.get(k,0)+1
                base=ITEMS[k][3]
                if c.level(k)>=base+seen[k]:
                    continue
                price=ITEMS[k][5][c.level(k)-base]
            while c.money<price:
                yield from self.earn()
            yield from self.buy(k)
            if k=='key':
                yield from self.visit()
        self.event('line_budget_ready')
        from FirstShiftLine import line
        yield from line(self)
        self.event('line_route_complete')
        while True:
            yield from self.wait(5.)

