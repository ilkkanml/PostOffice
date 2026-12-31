# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk identify the next job and the local fuse state in-world?
"""Presentation only. No handling of payments, power or input in this module."""
import unreal as u
import HopperArt
import ShiftPress as Press
from CounterTrade import CONFIG as TRADE, inspection
import MailTray as Tray
from StampStock import ORDINARY
from ShiftLayout import ROOMS
from ShiftPlay import point
from ShiftRoute import put, show
from ShiftTillArt import SHIFT_Y


class CounterArt:
    """Prop banks share geometry; only changed banks require transform updates."""
    def __init__(self,c):
        self.c=c
        self.assets={}
        self.cache={}
        self.visibility={}
        self.keys={}
        self.extension=0.
        self.checker_pickup=()

    def _begin(self,first,last,key):
        if self.keys.get(first)==key:
            return False
        self.keys[first]=key
        self.first,self.end,self.i=first,last,first
        return True

    def _finish(self):
        for i in range(self.i,self.visibility.get(self.first,self.i)):
            show(self.c.pool('extra',i),False)
        self.visibility[self.first]=self.i

    def _part(self,p,size,metal,yaw=0.,pitch=0.,roll=0.,tube=False,stamp=None,model=None):
        i=self.i
        assert i<self.end,(self.first,i)
        self.i+=1
        actor=self.c.pool('extra',i)
        style=metal,size,tube,stamp,model
        if self.cache.get(i)!=style:
            mesh=actor.static_mesh_component
            if model:
                asset=Tray.mesh(model) if model=='Cradle' or model.startswith('Mail') else HopperArt.mesh(model)
                mesh.set_static_mesh(asset)
                mesh.set_material(0,asset.get_material(0))
                actor.set_actor_scale3d(u.Vector(*size))
            else:
                shape='Cylinder' if tube else 'Cube'
                if shape not in self.assets:
                    self.assets[shape]=u.load_asset('/Engine/BasicShapes/'+shape)
                mesh.set_static_mesh(self.assets[shape])
                if stamp is not None:
                    self.c.g.prints.stack(actor,stamp)
                else:
                    if metal not in self.assets:
                        self.assets[metal]=u.load_asset('/Game/Night/Surfaces/MI_'+metal)
                    mesh.set_material(0,self.assets[metal])
                actor.set_actor_scale3d(u.Vector(*(x*.01 for x in size)))
            self.cache[i]=style
        put(actor,p,yaw,pitch,roll)
        if i>=self.visibility.get(self.first,self.first):
            show(actor,True)

    def _drawer(self,c,dt):
        # Own support slides under the existing cash drawer when its cycle ends.
        visible=c.g.guide.done and not c.book and not c.g.sale.busy
        self.extension=min(1.,self.extension+dt/.39) if visible else 0.
        t=self.extension
        if not self._begin(300,345,t):
            return
        if t:
            y=220.+SHIFT_Y-17.*t*t*(3.-2.*t)
            def b(x,d,z,size,kind,tube=False):
                self._part((688.+x,y+d,z),size,kind,tube=tube)
            b(0,3,107.2,(28,24,.8),'ebony')
            b(0,3,107.69,(26,23,.17),'teal')
            for x in (-13,13):
                b(x,7,108.6,(1,32,2.3),'brass')
                b(x,-8,108.6,(1,2.1,2.3),'black')
            b(0,-9.5,108.3,(29,1.2,3),'walnut')
            b(0,-10.2,108.4,(23,.36,1.4),'brass')
            # Bound leather, gilt page edges, cloth spine and bookmark.
            b(0,0,108.1,(17.8,15.6,.61),'ebony')
            b(0,0,109.15,(17.1,15.15,1.6),'chalk')
            for i in range(3):
                b(0,0,108.7+i*.43,(17.22,15.21,.07),'goldtile')
            b(0,0,110.13,(17.8,15.6,.5),'walnut')
            b(8.28,0,109.33,(1.4,15.8,2.55),'ebony')
            b(3,-9.8,108.99,(1.4,5,.23),'brick')
            for j in (-1,1):
                b(-.4,6.77*j,110.41,(14.9,.15,.1),'brass')
                b(-.4+j*7.37,0,110.41,(.15,13.6,.1),'brass')
                b(8.28,5.1*j,110.69,(1.5,.87,.2),'brass')
            b(-.4,.2,110.43,(10,6,.14),'brass')
            b(-.4,.2,110.54,(9.4,5.4,.12),'chalk')
            for j,w in enumerate((6.8,4.6,5.3)):
                b(-.4,1.51-1.32*j,110.64,(w,.4,.12),'ebony')
            b(-6.9,-5.6,110.49,(1.13,1.13,.28),'bulb',True)
        self._finish()

    def _telex(self,c):
        jobs=c.trade.data['offers']
        count=min(3,len(jobs))
        urgent=any(t.get('window') is not None for t in jobs)
        if not self._begin(345,446,(count,urgent)):
            return
        def b(x,d,h,size,skin,pitch=0,roll=0,tube=False):
            self._part((728+x,243+SHIFT_Y+d,106.11+h),size,skin,0,pitch,roll,tube)
        b(0,0,1,(29,34,1.9),'ebony')
        b(0,0,2.4,(28,33,1),'brass')
        b(0,0,4.2,(27,32,3.1),'iron')
        b(0,7,9.6,(26,17,10.2),'teal')
        b(0,-9,5.94,(25,13,.52),'black')
        # Three typewriter rows and a space bar.
        for row in range(3):
            for k in range(7):
                x=(k-3)*3.3+.4*(row%2)
                d=-10.6+row*3.2
                b(x,d,6.55,(2.65,2.65,.96),'brass',tube=True)
                b(x,d,7.07,(2.08,2.08,.3),'chalk' if row!=2 else 'ebony',tube=True)
        b(0,-14,6.87,(15,2.1,1.2),'walnut')
        b(0,-1.57,11,(22,.95,4.7),'ebony')
        for i in range(3):
            b(-7+i*7,-2.18,11,(2.88,2.88,.66),'brass',roll=90,tube=True)
            lamp='bulb' if urgent else 'jade'
            b(-7+i*7,-2.65,11,(2.16,2.16,.57),lamp if i<count else 'black',roll=90,tube=True)
        b(0,9,15.1,(24,7,1.6),'black')
        b(0,10,17.5,(5,5,27),'ebony',90,0,True)
        for j in (-1,1):
            b(11.8*j,9,16,(2,8,6.5),'iron')
            b(13.9*j,10,17.5,(3.6,3.6,1.2),'brass',90,0,True)
        b(0,6.7,16.55,(18,.39,4.1),'chalk')
        if count:
            for i in range(count):
                b(i*.73,6.58+i*.27,24+i*1.54,(17,.19,12.+3*i),'chalk')
            b(0,6.42,28,(13,.13,.7),'brick' if urgent else 'teal')
            for j,w in enumerate((11,8,12,10,7)):
                b(5.8-w/2,6.42,26.6-1.35*j,(w,.13,.35),'iron')
        self._finish()

    def _panel(self,c):
        n=c.g.active
        level=c.panels[n]
        trip=c.factory.tripped(n)
        power=c.factory.powered(n)
        if not self._begin(446,500,(n,level,trip,power)):
            return
        if n:
            r=ROOMS[n-1]
            sign=r['side']
            x,y=r['centre']+sign*145,r['edge']+sign*6
        else:
            sign=-1
            x,y=599,247
        def b(dx,d,z,size,kind,pitch=0,roll=0,tube=False):
            self._part((x+sign*dx,y+sign*d,150+z),size,kind,
                       0 if sign==1 else 180,pitch,roll,tube)
        if not n:
            b(0,0,-147,(38,29,6),'ebony')
            for j in (-1,1):
                b(12*j,0,-80,(5,5,150),'iron',tube=True)
                b(12*j,0,-40,(6,6,5),'brass',tube=True)
        else:
            b(0,-3,0,(43,9,62),'ebony')
            for dx in (-11,11):
                b(dx,-1,-89,(3,3,122),'iron',tube=True)
                for z in (-106,-45):
                    b(dx,-1,z,(4,4,3),'brass',tube=True)
        b(0,2,0,(42,10,61),'iron')
        b(0,7,0,(39,.82,57),'brass')
        b(0,7.65,0,(38,.72,56),'teal')
        for j in (-1,1):
            for k in (-1,1):
                b(17*j,8.36,26*k,(1.3,1.3,.67),'brass',roll=90,tube=True)
        # Analogue meter; pointer position follows the main switch.
        for d,size,kind in ((8.8,19,'ebony'),(9.45,17,'brass'),(10.2,15,'chalk')):
            b(-5,d,15,(size,size,1.16),kind,roll=90,tube=True)
        for i in range(-2,3):
            b(-5+i*2.4,10.93,20-.62*i*i,(.48,.25,1.4),'iron',-i*18)
        b(-5+(1.85 if power else -1.85),11.18,14,(.64,.31,8),'brick',-29 if power else 29)
        b(-5,11.43,10.8,(2,2,.56),'black',roll=90,tube=True)
        for z,skin in ((19,'jade' if power else 'black'),(11,'bulb' if trip else 'black')):
            b(11,9,z,(5,5,2.46),'brass',roll=90,tube=True)
            b(11,10.58,z,(3.94,3.94,1.35),skin,roll=90,tube=True)
        b(0,8.26,-2,(34,1,9),'ebony')
        for j in range(4):
            u0=j*8-12
            b(u0,9.6,-2,(6.6,6.6,2.3),'iron',roll=90,tube=True)
            if j<=level:
                b(u0,11.9,-2,(5.4,5.4,3.13),'chalk',roll=90,tube=True)
                b(u0,13.62,-2,(2,2,.8),'brick' if trip else 'brass',roll=90,tube=True)
        b(0,9,-17,(23,3,15),'black')
        for dx in (-6,6):
            b(dx,12,-17,(3,10,3),'brass',roll=-30 if power else 30)
        b(0,16.7,-17+(2.6 if power else -2.6),(3.4,3.4,19),'brick' if trip else 'oak',90,0,True)
        self._finish()

    def _stations(self,c):
        # The desktop remains reserved for the press, manual letters and shredder.
        # CampaignHands owns the four drawers below Gişe 2. The adjacent
        # checker hangs in the 50 cm gap between them and the right table leg.
        visible=c.g.furnished and not c.g.active
        scanner=visible and c.level('checker')>=0
        sorter=visible and c.level('sorter')>=0
        d=c.trade.data
        work=inspection(d,'desk')
        checking=len(work['queue']) if scanner else 0
        waiting=len(work['waiting']) if scanner else 0
        limit=TRADE['buffer'][max(0,c.level('sorter'))]
        stock=any(d['store'].get('desk',()))
        if not self._begin(500,539,(scanner,sorter,checking,waiting,stock,limit)):
            return
        self.checker_pickup=()
        for slot,x,text,on in ((34,518,'Kontrol',scanner),(35,455,'Tasnif',sorter)):
            sign=c.pool('label',slot)
            show(sign,on)
            if on:
                self._part((x,Press.FRONT-1,102.),(31,2,6.8),'brass')
                self._part((x,Press.FRONT-2.2,102.),(29,.45,5.6),'ebony')
                typeface=sign.get_component_by_class(u.TextRenderComponent)
                typeface.set_text(text)
                typeface.set_world_size(4.6)
                put(sign,(x,Press.FRONT-2.6,102.),270.)
        if scanner:
            def b(x,y,z,size,skin,dial=False):
                self._part((518+x,Press.STATION_Y+y,83+z),size,skin,roll=90 if dial else 0,tube=dial)
            b(0,17,-5,(44,36,40),'iron')
            b(0,-1.5,-5,(43,1.3,39),'brass')
            b(0,-2.45,-5,(41,.8,37),'teal')
            # Inspection lens, inset window, two state lamps and a brass inlet.
            for j,(width,skin) in enumerate(((17,'ebony'),(15,'brass'),(13,'black'),
                                              (11,'bulb' if checking else 'jade'))):
                b(-9,-3.4-j*.93,2,(width,width,1.1),skin,True)
            b(9,-3.2,2,(14,1,12),'ebony')
            for x,skin in ((6,'jade' if checking else 'black'),
                           (12,'bulb' if waiting or (stock and not sorter) else 'black')):
                b(x,-4,2,(5,5,1.2),'brass',True)
                b(x,-4.8,2,(3.5,3.5,.8),skin,True)
            for j in range(3):
                b(9,-3.,-5.6-j*1.25,(12,.5,.65),'black')
            b(-9,-3.8,-12,(18,3,6),'brass')
            b(-9,-5.4,-12,(15,.6,3),'black')
            first=self.i
            b(-9,-8.5,-13.6,(17,7,.6),'iron')
            # Queue and inspected output sit side by side on the 17 x 7 cm shelf.
            # The common face never discloses an unverified motif.
            for x,n in ((505.7,checking),(512.3,waiting)):
                if not n:
                    continue
                z=69.72
                if n>1:
                    h=.18+3.*min(1.,(n-2)/(limit-2))
                    self._part((x,Press.STATION_Y-9.05,z+h*.5),(.9,1.,h),None,model='Stamps')
                    z+=h
                self._part((x,Press.STATION_Y-9.05,z),(1.,1.,1.),None,model='StampSlip')
            self.checker_pickup=tuple(c.pool('extra',i) for i in range(first,self.i))
            b(9,-3.7,-16,(13,2,7),'iron')
            b(9,-5,-16,(9,2,2),'brass')
        self._finish()

    def _bag(self,c):
        g=c.g
        visible=(g.pitch<-38 and not c.page and not g.order and not g.flying
                 and not g.sale.busy and g.ui and not c.day_paused)
        count=g.till.count if visible else 0
        key=(g.eye,g.pitch,g.yaw,c.value('bag'),count) if visible else ()
        if not self._begin(539,575,key):
            return
        if visible:
            depth=22.
            center=-11.9+max(0.,min(3.,(-38.-g.pitch)*.22))
            def b(dx,d,z,w,h,skin):
                self._part(point(g.eye,g.pitch,g.yaw,depth+d,-16.35+dx,center+z),
                           (.035,w,h),skin,g.yaw,g.pitch)
            # Keep the centre reticle, context prompt and ticket counter clear.
            level=c.level('bag')
            width=3.8+.34*level
            b(0,0,0,width,4.6,'ebony')
            b(0,-.07,0,width-.3,4.3,'walnut')
            for j in range(level):
                b(0,-.13,1.7-j*.22,width-.36,.1,'oak')
            b(0,-.2,1.43,width-.62,.66,'black')
            # A fan of up to ten actual paper faces. Larger loads rise in the pocket.
            n=min(10,count)
            gap=min(.51,(width-1.6)/max(1,n-1))
            rise=.56*count/max(1,g.till.capacity)
            for j in range(n):
                dx=(j-(n-1)*.5)*gap
                z=1.72+.12*(j%3)+rise
                p=point(g.eye,g.pitch,g.yaw,depth-.24-.032*j,-16.35+dx,center+z)
                self._part(p,(.28,.19,.085),None,g.yaw,g.pitch+90.,model='StampSlip')
            b(0,-.58,.2,width-.28,2.42,'teal' if level>2 else 'oak')
            b(0,-.62,-1.,width-.4,.1,'brass')
            b(0,-.67,-.41,.62,3.24,'ebony')
            b(0,-.72,-.47,1.,1.16,'brass')
            b(0,-.79,-.47,.56,.72,'ebony')
            for j in range(level+1):
                b((j-.5*level)*.55,-.85,.98,.25,.23,'brass')
        self._finish()

    def _load(self,c):
        # The bundle keeps its base on the tray and the printed top sheet separate.
        g=c.g
        kind,count=c.factory.carry()
        visible=(count and g.furnished and not c.page and not g.order and not g.flying
                 and not g.sale.busy and not c.day_paused and not c.trade.data['hand'])
        stamp=c.factory.data['carry']['warm'][0] if visible and kind=='warm' else None
        tray=c.value('tray')>0
        from CharacterMotion import offset
        anchor=offset(getattr(c,'gait',None),Tray.ANCHOR if tray else (51.,23.,-18.))
        key=(g.eye,g.pitch,g.yaw,count,tray,stamp,anchor) if visible else ()
        if not self._begin(575,582,key):
            return
        if visible:
            center=point(g.eye,g.pitch,g.yaw,*anchor)
            pitch=g.pitch+(Tray.PITCH if tray else 34.)
            def part(x,y,z,size,skin,print_id=None):
                self._part(point(center,pitch,g.yaw,x,y,z),size,skin,g.yaw,pitch,stamp=print_id)
            if tray:
                self._part(center,(1.,1.,1.),None,g.yaw,pitch,model='Cradle')
                for _,name,delta in Tray.packets(count-1):
                    self._part(point(center,pitch,g.yaw,*delta),(1.,1.,1.),None,g.yaw,pitch,model=name)
                h=Tray.top(count-1)
            else:
                h=(count-1)*.21
                if h:
                    p=point(center,pitch,g.yaw,0,0,-.1+h*.5)
                    self._part(p,(17.5/13.,30.3/21.,h),None,g.yaw,pitch,model='Spent')
            self.assets['letter']=g.hand_prints[0]
            part(0,0,h,(18,31,.2),'letter')
            if stamp is not None:
                if stamp<ORDINARY:
                    part(4.275,10.6,h+.16,(5.4,5.15,.06),None,stamp)
                else:
                    p=point(center,pitch,g.yaw,4.275,10.6,h+.11)
                    self._part(p,(1.,1.,.45),None,g.yaw,pitch,model='StampSlip')
        self._finish()

    def tick(self,c,dt):
        self._drawer(c,dt)
        self._telex(c)
        self._panel(c)
        self._stations(c)
        self._bag(c)
        self._load(c)
