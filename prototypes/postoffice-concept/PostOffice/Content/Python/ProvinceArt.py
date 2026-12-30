# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk follow one verified original and its separate museum print?
"""A collision-free display level, shared across restarts of an in-memory campaign."""
import math
import unreal as u
import ProvinceGallery as F
import ShiftPress as Press
import PrintLedger as P
from PortFocus import DATA as PORTS
from FloorPlan import point
from ArchiveStory import BOOK
from CampaignHUD import TABLE
from ShiftRoute import put,show
from StampStock import ORDINARY

def _name(n):
    return f"{n:02d}  {BOOK['provinces'][n-1]}"

def _source(key):
    if key=='desk':
        return 'Gişe 2'
    zone,lane=map(int,key.split(':'))
    return ('Salon' if not zone else f'Oda {zone:02d}')+'  ·  Hat '+str(lane+1)

def _ink(c,a,text,tint):
    """Use the project's Turkish font atlas on the engraved face."""
    mat=a.static_mesh_component.create_dynamic_material_instance(0,c.hud.sheet)
    v=[TABLE.get(k,ord(k) if ord(k)<256 else 45) for k in text]+[0]*9
    for j in range(0,len(text),9):
        line=[float(v[t]+256*v[t+1]+65536*v[t+2]) for t in (j,j+3,j+6)]
        mat.set_vector_parameter_value('P'+str(j//9),u.LinearColor(*line,1.))
    mat.set_scalar_parameter_value('Cell',float(len(text)))
    mat.set_vector_parameter_value('Tint',u.LinearColor(*tint,1.))
    return mat

def _text(c,a,code):
    text=_name(code).replace('i','İ').upper()
    mat=_ink(c,a,text,(.042,.021,.009))
    h=min(5.2,42/(.49*len(text)))
    a.set_actor_scale3d(u.Vector(h/100,h*.49*len(text)/100,.00012))
    put(a,F.local(code,1.79,0,15.8),F.FRAMES[code][3]+180,90.)
    show(a,True)
    return mat

class Gallery:
    def __init__(self,c):
        self.c=c
        self.assets={}
        self.live={}
        self.titles=[]
        self.numbers={}
        self.guides=set()
        self.lamps={}
        self.previous={}
        self.pointed=None
        self.mark=None
        self.bell=0.
        self.pause=0.
        self.loaded=False
        self.mounted=set()
        self.bulb=u.load_asset('/Game/Night/Surfaces/MI_bulb')
        g=c.g
        if not getattr(g,'exhibit_stream',None):
            stream,ok=u.LevelStreamingDynamic.load_level_instance(g.w,F.LEVEL,u.Vector(0.,0.,0.),u.Rotator())
            if not ok:
                raise RuntimeError('Run BakeGallery in the editor before playing')
            g.exhibit_stream=stream

    def _prepare(self):
        c=self.c
        objects=u.GameplayStatics.get_all_actors_with_tag(c.g.w,'ProvinceDisplay')
        if len(objects)!=588:
            return
        self.assets=a={str(o.tags[1]).lower():o for o in objects}
        assert len(a)==588
        for o in a.values():
            show(o,False)
        for code,(x,y,z,yaw) in F.FRAMES.items():
            frame=a['frame'+str(code-1)]
            put(frame,(x,y,z),yaw)
            show(frame,True)
            self.titles.append(_text(c,a['name'+str(code-1)],code))
        for i,k in enumerate(['desk',*c.lanes]):
            self.lamps[k]=a['lamp'+str(i)]
        self.cue=a['cue0']
        self.cue.static_mesh_component.set_material(0,self.bulb)
        self.cue.set_actor_scale3d(u.Vector(.008,.41,.006))
        self.loaded=True
        u.log('EXHIBIT 81 frames, 405 pockets, '+str(len(self.lamps))+' indicators')

    def _mount(self):
        c=self.c
        if c.album==self.mounted:
            return
        for stamp in self.mounted-c.album:
            show(self.assets['stamp'+str(stamp-ORDINARY)],False)
        for stamp in c.album-self.mounted:
            n=F.province(stamp)
            offset,z=F.SEATS[(stamp-ORDINARY)%5]
            a=self.assets['stamp'+str(stamp-ORDINARY)]
            mid=c.g.prints._new(a)
            mid.set_scalar_parameter_value('Hand',1.)
            mid.set_vector_parameter_value('XY',u.LinearColor(4.275,10.6,0.,1.))
            mid.set_vector_parameter_value('WH',u.LinearColor(5.406,5.15,0.,1.))
            c.g.prints._set(mid,stamp)
            a.set_actor_scale3d(u.Vector(.12,.12,.00018))
            put(a,F.local(n,1.32,offset,z),F.FRAMES[n][3]+180,90.)
            show(a,True)
        self.mounted=set(c.album)

    def _numbers(self):
        """Lift just the empty engraved numerals under the reticle in dark bays."""
        n=self.pointed
        guide=set(F.series(n))-self.mounted if n else set()
        for stamp in self.guides-guide-self.mounted:
            show(self.assets['stamp'+str(stamp-ORDINARY)],False)
        for stamp in guide-self.guides:
            i=(stamp-ORDINARY)%5
            a=self.assets['stamp'+str(stamp-ORDINARY)]
            numeral=('I','II','III','IV','V')[i]
            if i not in self.numbers:
                self.numbers[i]=_ink(self.c,a,numeral,(1.38,.84,.32))
            else:
                a.static_mesh_component.set_material(0,self.numbers[i])
            offset,z=F.SEATS[i]
            a.set_actor_scale3d(u.Vector(.042,.021*len(numeral),.0001))
            put(a,F.local(n,1.31,offset,z),F.FRAMES[n][3]+180,90.)
            show(a,True)
        self.guides=guide

    def _lamp_point(self,key,visible=None):
        if key=='desk':
            return (531.,Press.STATION_Y-5.,94.)
        # Mount the indicator on the control panel even when the unit is rotated.
        f=self.c.floor
        frame=f._frames[key]
        in_view=frame.n==self.c.g.active if visible is None else frame.n in visible
        if not in_view or 'checker' not in f._owned(key):
            return None
        pose=(f.data.get(key) or f.plan(key))['units']['checker']
        _,_,x,y,z,*_=next(row for row in PORTS['checker'] if row[0]=='panel')
        return frame.world(*point(pose,x+2,y-17),z+4)

    def _signals(self):
        c=self.c
        now=c.g.clock
        events={k:P.alarm(c,k) for k in P.origins(c)}
        for k in self.previous.keys()-events.keys():
            show(self.lamps[k],False)
            self.live.pop(k,None)
        ring=[]
        for k,stamp in events.items():
            alarm=stamp is not None
            if alarm and self.previous.get(k)!=stamp:
                ring.append(k)
            pt=self._lamp_point(k,getattr(c.floor.art,'visible',None))
            lit=alarm and int(now*3)%2==0
            state=(pt,lit,alarm)
            if self.live.get(k)!=state:
                lamp=self.lamps[k]
                show(lamp,pt is not None)
                if pt:
                    put(lamp,pt)
                    lamp.set_actor_scale3d(u.Vector(.058,.058,.072))
                    mat=self.bulb if lit else c.hud.materials['brass' if alarm else 'jade']
                    lamp.static_mesh_component.set_material(0,mat)
                self.live[k]=state
        if ring:
            k=ring[0]
            c.g.sound('CounterBell',.56)
            self.bell=now+.31
            c.message(_source(k)+'  ·  '+_name(F.province(events[k]))+'  ·  Baskı bekliyor')
        elif self.bell and now>=self.bell:
            if any(s is not None for s in events.values()):
                c.g.sound('CounterBell',.32)
            self.bell=0.
        self.previous=events

    def status(self,hint=''):
        """Allow the close-up prompt and recent feedback to take precedence."""
        if (self.c.notice and self.c.until>self.c.g.clock) or 'Baskıyı al' in (hint or '') or 'Çekmeceyi boşalt' in (hint or ''):
            return ''
        waiting=[k for k,s in self.previous.items() if s is not None]
        if waiting:
            return _source(waiting[0])+'  ·  Baskıyı al'+('   +'+str(len(waiting)-1) if len(waiting)>1 else '')
        if self.previous:
            key=next(iter(self.previous))
            return _source(key)+'  ·  Çekmecede '+str(len(P.drawer(self.c,key)))+' baskı'
        return ''

    def tick(self):
        c=self.c
        if not self.loaded:
            if c.g.clock<self.pause:
                return
            self.pause=c.g.clock+.16
            self._prepare()
            if not self.loaded:
                return
        self._mount()
        self._numbers()
        self._signals()
        # A warm glint directly beneath the plaque marks the nearest matching frame.
        mark=None
        if not c.g.active and not c.page and not c.g.order:
            x,y,z=c.g.eye
            near=210.
            for s in P.held(c):
                n=F.province(s)
                a,b,_,yaw=F.FRAMES[n]
                nx,ny=F.normal(yaw)
                dist=math.hypot(x-a,y-b)
                if dist<near and nx*(x-a)+ny*(y-b)>0:
                    mark,near=n,dist
        if self.mark!=mark:
            show(self.cue,mark is not None)
            if mark:
                put(self.cue,F.local(mark,2.,0,12.),F.FRAMES[mark][3])
            self.mark=mark

    def checker(self,k,part,port,pressed):
        """Collect at the desk or the exact checker, leaving unrelated ports untouched."""
        c=self.c
        if not self.previous:
            return None
        if port and port.unit=='checker':
            key=port.origin
        elif part=='checker':
            key=k
        elif port is None and part is None:
            key=None
            for origin in self.previous:
                pt=self._lamp_point(origin)
                if not pt or (0 if origin=='desk' else int(origin.split(':')[0]))!=c.g.active:
                    continue
                delta=[v-a for v,a in zip(pt,c.g.eye)]
                depth=sum(a*b for a,b in zip(delta,c.g.look))
                if 0<depth<188 and sum(x*x for x in delta)-depth*depth<=22**2:
                    key=origin
                    break
        else:
            return None
        if key not in self.previous:
            return None
        alarm=P.alarm(c,key)
        items=[alarm] if alarm is not None else P.drawer(c,key)
        if not items:
            return None
        p=F.province(items[0])
        if pressed:
            taken=P.take(c,key)
            if taken:
                c.g.sound('PaperLift',.45)
                c.message(f'{len(taken)} baskı alındı   ·   '+F.area(p)+'   /   '+_name(p))
            return ''
        if alarm is not None:
            return 'E   /   '+_name(p)+'   ·   Baskıyı al ve devam et'
        return f'E   /   Çekmeceyi boşalt   ·   {len(items)} baskı'

    def interact(self,buttons):
        c=self.c
        n=F.aim(c.g.eye,c.g.look) if self.loaded else None
        self.pointed=n
        if not n:
            return None
        count=sum(s in c.album for s in F.series(n))
        held=sum(F.province(s)==n for s in P.held(c))
        label=f'{_name(n)}   ·   {count}/5'
        if not held:
            return '' if c.until>c.g.clock and c.notice==label else label
        if 'E' not in buttons:
            return 'E   /   '+label+f'   ·   {held} baskı yerleştir'
        was_locked=F.locked(c)
        placed=P.place(c,n)
        c.g.sound('PaperLift',.52)
        if was_locked and not F.locked(c):
            c.g.sound('TillLatch',.38)
            c.message('İlk tablo tamam  ·  Defterde otomatik baskı toplama açıldı')
        else:
            c.message(_name(n)+f'   ·   {count+len(placed)}/5')
        return ''
