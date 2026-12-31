# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the whole shift be played on foot with persistent progression?
import math
from pathlib import Path
import unreal as u
import ShiftLayout as L
from ShiftPlay import key
from ShiftRoute import put,show
import CampaignStore as S
from CampaignSave import Saves
import Progression as P
import FollowGuide
import Pneumatic
import PneumaticDesk
import PlantAccess
import StationDesk, PortLink, PortArt, PortMenu
from PlantPlacement import Placement, courier_busy
from CampaignStore import ITEMS
from CampaignHUD import Ledger
from ClerkBook import input_mode, pointer
from ShiftHome import home_pointer
from CampaignHands import Hands
from CampaignFactory import Factory
from ArchiveStory import ArchiveStory
from CounterTrade import Trade
from FloorPlan import FloorPlan
from SalesCourier import SalesCourier
from CounterArt import CounterArt
from MachineStation import Stations
from ClerkArms import Clerk
import CharacterMotion as Movement
import PrintLedger
import ProvinceGallery as Frames

SAVE=Path(__file__).resolve().parents[2]/'Saved'/'PostOffice'/'Vardiya.json'
TEST='-ShiftTest' in u.SystemLibrary.get_command_line()
PATH=SAVE.with_name('Automation.json') if TEST else SAVE
if TEST and '-EconomyTest' in u.SystemLibrary.get_command_line().split():
    path_name='EconomyBookTest.json' if '-BookTest' in u.SystemLibrary.get_command_line().split() else 'EconomyRouteTest.json'
    PATH=SAVE.with_name(path_name)
if TEST and '-QuantityTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('QuantityTest.json')
if TEST and '-PriceTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('PriceTest.json')
if TEST and '-GalleryTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('GalleryTest.json')
if TEST and '-TutorialPracticeTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('TutorialPracticeTest.json')
if TEST and '-SaveMenuTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('SaveMenuTest.json')
if TEST and '-DecisionTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('DecisionTest.json')
if TEST and '-TrayTest' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('TrayTest.json')
if TEST and '-FinalCheck' in u.SystemLibrary.get_command_line().split():
    PATH=SAVE.with_name('FinalCheck.json')
if not TEST and '-RoomPreview' in u.SystemLibrary.get_command_line().split():
    # Walk the full archive with an isolated copy. Both save paths use PATH.
    PATH=SAVE.with_name('OdaTesti.json')
    if not PATH.exists():
        raise FileNotFoundError('Room preview requires a separate OdaTesti.json')
    u.log('CAMPAIGN room preview: '+PATH.name)

if ('-First30Profile=' in u.SystemLibrary.get_command_line()
        or any(k in u.SystemLibrary.get_command_line().split() for k in ('-First30Pilot','-First30Verify'))):
    from FirstShiftStudy import profile
    PATH=profile(SAVE,u.SystemLibrary.get_command_line().split())
    u.log('FIRST30 isolated save '+PATH.name)

class Campaign:
    def __init__(self,g,state):
        self.g=g
        g.campaign=self
        self.page=None
        self.cursor=self.lane=0
        self.notice=''
        self.until=self.repeat=self.autosave=0.
        self.history=[]
        self.day_paused=False
        self.levels={k:v[3] for k,v in ITEMS.items()}
        self.panels=[0]*15
        self.book=False
        self.album=set()
        self.unlocked=self.run=1
        self.lanes={f'{n}:{i}':l for n,group in g.runs.items() for i,l in enumerate(group)}
        self.lanes['0:0']=g.lobby
        g.preview(False)
        g.spare=False
        for a in g.lines():
            a.park(False)
        self.hud=Ledger(self)
        self.mover=g.pawn.get_component_by_class(u.CharacterMovementComponent)
        self.speed=Movement.speed(False,0)
        self.gait=Movement.Gait()
        self.fast=False
        if self.mover:
            self.mover.set_editor_property('max_acceleration',Movement.PROFILE['acceleration'])
            self.mover.set_editor_property('braking_deceleration_walking',Movement.PROFILE['brake'])
        g.keys={k:key(k) for k in ('LeftShift','RightShift','LeftMouseButton','RightMouseButton',
                                   'E','F','Tab','Escape','Up','Down','Enter')}
        self.hands=Hands(self)
        self.trade=Trade()
        self.stations=Stations()
        self.unplaced={}
        self.placing=None
        self.placement=Placement(self)
        self.ports=StationDesk.Stations(self)
        self.link=PortLink.Ports(self)
        self.floor=FloorPlan(self)
        self.story=ArchiveStory(self)
        self.factory=Factory(self)
        self.seller=SalesCourier(self)
        self.pipes=Pneumatic.Network(self)
        self.art=CounterArt(self)
        self.clerk=Clerk(self)
        self.port_art=PortArt.Art(self)
        self.restart=False
        g.till.campaign=self
        if state:
            S.restore(self,state)
        self.lesson=FollowGuide.restored(self,state)
        self.saves=Saves(PATH,lambda:u.SystemLibrary.execute_console_command(g.w,'Quit'))
        self.apply()
        self.floor.restore(self)
        self.story.restore(self)
        from ProvinceArt import Gallery
        self.gallery=Gallery(self)
        self.save_delay=2.
        self.pause=False
        self.released=True
        u.log('CAMPAIGN loaded run %d, rooms %d, restored=%s'%(self.run,self.unlocked,bool(state)))

    def pool(self,group,i):
        return self.g.actors['cp_'+group+str(i)]

    @property
    def money(self):
        return self.g.till.money

    def credit(self,n):
        self.g.till._money+=int(n)
        self.save_delay=.2

    def level(self,k):
        return self.panels[self.g.active] if k=='panel' else self.levels[k]

    def value(self,k):
        i=self.level(k)
        return ITEMS[k][4][i] if i>=0 else 0

    def apply(self):
        g=self.g
        g.till.capacity=self.value('bag')
        g.reach=1.+self.value('reach')*.01
        g.lobby.reach=g.reach
        g.pull=1./(1.-self.value('peel')*.01)
        self.speed=Movement.speed(False,self.value('walk'))
        if self.mover:
            self.mover.set_editor_property('max_walk_speed',Movement.speed(self.fast,self.value('walk')))
        g.night.lights.beam.set_outer_cone_angle(math.degrees(math.atan(math.tan(math.radians(24))*(1+self.value('torch')*.01))))
        for n,r in enumerate(L.ROOMS[1:],2):
            door=self.pool('extra',240+n)
            if n>self.unlocked:
                door.static_mesh_component.set_material(0,self.hud.materials['walnut'])
                door.set_actor_scale3d(u.Vector(1.63,.13,2.28))
                put(door,(r['centre'],r['edge']-r['side']*(20 if n!=14 else 28),114))
            show(door,n>self.unlocked,True)
        self.save_delay=.25

    def message(self,text):
        if self.notice!=text or self.g.clock>=self.until:
            self.notice=str(text)
            self.until=self.g.clock+3.5

    def at_till(self):
        return math.dist(self.g.eye[:2],(680,155))<118
    def at_desk(self):
        return math.dist(self.g.eye[:2],(458,160))<138
    def near_output(self,origin):
        if origin=='desk':
            return self.at_desk()
        if int(origin.split(':')[0])!=self.g.active:
            return False
        q=self.trade.data['out'].get(origin)
        unit=q[0].get('port','separator' if q[0]['bag'] else 'case') if q else 'case'
        pos=self.floor.pose(origin,unit) or self.floor.pose(origin,'separator')
        return pos is not None and math.dist(self.g.eye[:2],pos[:2])<235

    def installed(self,origin,key):
        """Report actual physical installation, independently for each output."""
        return PlantAccess.installed(self,origin,key)

    def can_move_line(self,origin):
        return (self.factory.can_move(origin) and not self.trade.pending(origin)
                and not self.trade.checking(origin) and not self.trade.delivery_open(origin)
                and not self.pipes.busy(origin) and not courier_busy(self,origin))

    def go(self,page):
        if self.page=='postbox':
            self.story.exit_slot(self)
        self.hud.hover=None
        if not self.page and page:
            self.g.ui=True
            input_mode(self.g.pc,True)
            self.g.pc.set_ignore_move_input(True)
            self.g.pc.set_ignore_look_input(True)
        if self.page and not page:
            input_mode(self.g.pc,False)
            self.g.pc.set_ignore_move_input(False)
            self.g.pc.set_ignore_look_input(False)
            self.history=[]
            self.save_delay=.1
        elif self.page and page!=self.page:
            self.history.append((self.page,self.cursor))
        self.page=page
        self.cursor=0
        self.until=0.

    def back(self):
        self.hud.hover=None
        if self.history:
            self.page,self.cursor=self.history.pop()
            self.until=0.
        else:
            self.go(None)

    def spend(self,price):
        if not S.can_afford(self.money,price):
            self.message('Yetersiz bakiye  /  Eksik '+str(price-self.money)+' para')
            return False
        self.credit(-price)
        return True

    def purchase(self,k):
        name,unit,base,values,costs=ITEMS[k][1:6]
        level=self.level(k)
        if level+1>=len(values) or not self.book:
            return
        if k=='autoPrint' and Frames.locked(self):
            self.message('Önce bir il tablosunun beş yuvasını doldur')
            return
        if self.spend(costs[level-base]):
            guided=k==FollowGuide.recommended(self)
            if k=='panel':
                self.panels[self.g.active]+=1
            else:
                self.levels[k]+=1
            if k=='autoPrint':
                PrintLedger.enable(self)
            new_unit=k in PlantAccess.FIRST and self.level(k)==PlantAccess.FIRST[k]
            if new_unit:
                PlantAccess.unlock(self,k)
            self.apply()
            if k=='central':
                self.floor._draw=None
            self.g.sound('TillLatch',.3)
            self.back()
            if new_unit:
                self.go('setup/'+k)
            if guided:
                result={'bag':'Artık {} pul taşıyabilirsin.',
                        'hand':'Artık elinde {} zarf taşıyabilirsin.',
                        'grab':'Artık tek çekişte {} zarf alabilirsin.'}
                self.message(result[k].format(self.value(k))+'  ·  Tab ile kapat.')
            elif k=='tray':
                self.message(f"Taşıma tepsisi  ·  {self.value(k)} deste  ·  Toplam {self.hands._capacity(self)} zarf")
            elif not new_unit:
                self.message(f'{name}  /  {unit}  {self.value(k)}')
    
    def buy_key(self):
        if not self.book or self.unlocked>=14:
            return
        if not P.can_buy_key(self):
            self.message(P.key_rows(self)[1][2][0])
            return
        self.unlocked+=1
        self.apply()
        self.g.sound('TillLatch',.35)
        self.back()
        self.message('%02d numaralı kapı açıldı'%self.unlocked)
    def facing_drawer(self):
        return self.at_till() and FollowGuide.facing(self.g,FollowGuide.DRAWER)

    def collect(self):
        if self.facing_drawer() and self.g.guide.done:
            self.book=True
            self.go('book')
            self.save_delay=.1
            self.g.sound('TillLatch',.32)

    def upgrade_rows(self,k):
        _,name,unit,base,values,costs,_=ITEMS[k]
        note=P.memo(self,k)
        if k=='autoPrint' and Frames.locked(self):
            return name,[('Kilitli   /   Bir il tablosunu tamamla (5/5)',None),(note,None)]
        lv=self.level(k)
        rows=[(note,None),(unit+'  /  '+' → '.join(map(str,values)),None),
              ('Şimdi   '+(str(values[lv]) if lv>=0 else 'Henüz yok'),None)]
        if k=='grab' and self.hands._capacity(self)<values[min(len(values)-1,lv+1)]:
            rows.append(('Boş taşıma kapasitesiyle sınırlı',None))
        if lv+1<len(values):
            rows.insert(0,(f'Satın al    {values[lv+1]}   /   {costs[lv-base]} para',lambda:self.purchase(k)))
        else:
            rows.append(('Sabit düzen' if not costs else 'Bütün kademeler tamam',None))
        return name,rows

    def rows(self):
        p=self.page
        if p in ('station','assign_job','skip_check','send_raw','till_actions'):
            return self.ports.menu(p)
        if p.startswith('port_'):
            return self.link.menu(p)
        if p in ('placing','sever','machines') or p.startswith('setup/'):
            return self.placement.menu(p)
        if p.startswith('pipe/'):
            return PneumaticDesk.menu(self,p[5:])
        if p.startswith(('story','album')):
            return self.story.menu(self,p)
        if p.startswith(('orders','depot')):
            return self.trade.menu(self,p)
        if p.startswith('floor'):
            return self.floor.menu(self,p)
        if p.startswith('plant'):
            return self.factory.menu(self,p)
        if p.startswith('item/'):
            return self.upgrade_rows(p.split('/')[1])
        if p=='key':
            return P.key_rows(self)
        if p in ('skill','gear','machine'):
            i=('skill','gear','machine').index(p)
            a,b=S.CHAPTERS[i:i+2]
            name=('I   Kişisel beceriler','II   Fiziksel ekipmanlar','III   Makineler ve otomasyon')[i]
            rows=[]
            for k in list(ITEMS)[a:b]:
                _,label,_,base,values,costs,_=ITEMS[k]
                lv=self.level(k)
                step=lv-base
                if k=='panel':
                    label+=f'   {self.g.active:02d}'
                tag=f'{step}/{len(costs)}   {costs[step]} P' if step<len(costs) else ('Tamam' if costs else 'Sabit')
                if k=='autoPrint' and Frames.locked(self):
                    tag='Kilitli'
                rows.append((f'{label:<27} {tag}',lambda k=k:self.go('item/'+k)))
            return name,rows
        if p=='book':
            return 'Memurun not defteri',[(name,lambda key=key:self.go(key)) for key,name in
                [('skill','I   Kişisel beceriler'),('gear','II  Fiziksel ekipmanlar'),('machine','III Makineler ve otomasyon')]]
        if p=='pause':
            return 'Vardiya duraklatıldı',self.saves.rows(self)
        return f'Gülseren Kaya   /   Vardiya {self.run:02d}',[(label,fn) for _,label,fn in self.home_entries()]

    def home_entries(self):
        """Use action identifiers so a conditional row never shifts the artwork."""
        rows=[]
        def add(label,key):
            rows.append((key,label,lambda:self.go(key)))
        if self.book:
            add('Memurun not defteri','book')
            if self.unlocked<14:
                add(P.key_label(self),'key')
            add('Teleks ve siparişler','orders')
            add('Kaset deposu ve teslimat','depot')
            add('Hat ve elektrik panosu','plant')
            add('Makine kur veya taşı','machines')
            add('Bant ve hat yerleşimi','floor')
        elif self.g.guide.done:
            rows.append(('book','Çekmeceden not defterini al',self.collect) if self.facing_drawer() else ('book','Gişe 1 çekmecesine bak',None))
        add('Kanıtlar ve gece vardiyası','story')
        add('Pul albümü','album')
        rows.append(('save','Kaydet',self.manual_save))
        add('Duraklat','pause')
        return rows

    def manual_save(self):
        return self.saves.write(self)

    def exit_game(self):
        if self.page=='pause':
            return self.saves.write(self,exit_after=True)

    def new_game(self):
        if self.story.data['complete'] and len(self.g.stock.wonders)==7:
            self.go(None)
            self.restart=True

    def close_menu(self):
        if self.placement.active:
            self.placement.cancel()
        elif self.link.active:
            self.link.cancel()
        else:
            self.go(None)

    def return_menu(self):
        if self.page=='pause':
            self.back()
        elif self.placement.active:
            self.placement.back()
        elif self.link.active:
            self.link.back()
        else:
            self.back()

    def toggle_display(self):
        self.go(None)
        self.g.ui=False

    def control(self,dt,buttons,held,delta):
        g=self.g
        self.movement(dt,held)
        self.gallery.pointed=None
        self.stations.lines=()
        self.ports.focus=None
        if self.page=='postbox':
            if buttons.intersection(('Tab','Escape','RightMouseButton','E','Enter','LeftMouseButton')):
                self.story.exit_slot(self)
                if 'Tab' in buttons:
                    self.go(None)
            return ''
        if 'LeftMouseButton' in held and 'E' in held and not {'E','LeftMouseButton'}<=buttons:
            buttons=buttons-{'E','LeftMouseButton'}
        if 'Escape' in buttons:
            if self.page=='pause':
                self.back()
            elif self.page:
                self.return_menu()
            else:
                self.go('pause')
            return ''
        if f'{g.active}:{self.lane}' not in self.lanes:
            self.lane=0
        if self.page:
            if 'Tab' in buttons:
                self.close_menu()
            elif 'RightMouseButton' in buttons:
                self.return_menu()
            else:
                click='LeftMouseButton' in buttons
                point=delta if TEST and delta is not None else g.pc.get_mouse_position()
                old=self.page
                if old=='selection':
                    target=PortMenu.pointer(self,point,click)
                    self.hud.hover=target if self.page==old else None
                    return ''
                _,rows=self.rows()
                resolve=home_pointer if old=='home' else pointer
                target=resolve(self,rows,point,click)
                self.hud.hover=target if self.page==old else None
                if rows and not click:
                    d=-1 if 'Up' in held else int('Down' in held)
                    if d and (buttons.intersection(('Up','Down')) or g.clock>=self.repeat):
                        self.cursor=(self.cursor+d)%len(rows)
                        self.repeat=g.clock+(.35 if buttons else .11)
                    if buttons.intersection(('E','Enter')):
                        _,fn=rows[min(self.cursor,len(rows)-1)]
                        if fn:
                            fn()
            return ''
        if self.placement.active:
            if 'Tab' in buttons:
                self.placement.cancel()
                return ''
            return self.placement.control(buttons,held)
        if self.link.active:
            self.ports.aim()
            return self.link.control(buttons,held)
        # The manual press and the physical till own one input edge each.
        if 'LeftMouseButton' in buttons:
            buttons=buttons|{'E'}
        if 'LeftMouseButton' in held:
            held=held|{'E'}
        if not g.order and not g.sale.busy and not g.flying:
            if 'Tab' in buttons:
                self.go('home')
                return ''
            if g.guide.done and not self.book and self.facing_drawer() and not g.bag and 'E' in buttons:
                self.collect()
                return ''
        free=not g.order or g.press.phase=='carry'
        if not g.active and not g.order and not g.sale.busy and not g.flying:
            prompt=self.gallery.interact(buttons)
            if prompt is not None:
                return prompt
        if self.book and g.guide.done and g.furnished and free and not g.sale.busy and not g.flying:
            self.ports.aim()
            prompt=self.ports.handle(buttons)
            if prompt is not None:
                return prompt
        result=self.hands.before(self,dt,buttons,held)
        if result is not None:
            return result
        use={'E','LeftMouseButton','RightMouseButton'}
        hint=g.control(dt,buttons & use,held & use,delta)
        if not (g.order or g.sale.busy):
            if self.book and self.unlocked<14 and not g.active:
                for room in L.ROOMS[self.unlocked:]:
                    if abs(g.eye[0]-room['centre'])<108 and abs(g.eye[1]-room['edge'])<245 and g.look[1]*room['side']>.46:
                        return 'Tab   /   '+P.key_label(self)
            if g.guide.done and not self.book:
                if self.facing_drawer() and not g.bag:
                    return 'E   /   Çekmeceden defteri al'
                if not g.find():
                    return 'Gişe 1   /   Çekmecede bir defter var'
            if hint.startswith(('T  ','F  ','B   ','01  ','Gise 2')):
                return 'Tab   Vardiya    F   Fener'
        return hint

    def movement(self,dt,held):
        """Only real walking and carrying may drive a stride. The camera owns aim."""
        g=self.g
        free=not (self.page or g.sale.busy or g.flying or
                  (g.order and g.press.phase!='carry') or g.view_start is not None)
        fast=free and bool(held.intersection(('LeftShift','RightShift')))
        if fast!=self.fast and self.mover:
            self.fast=fast
            self.mover.set_editor_property('max_walk_speed',Movement.speed(fast,self.value('walk')))
        p,v=g.pawn.get_actor_location(),g.pawn.get_velocity()
        self.pace=math.hypot(v.x,v.y)
        self.grounded=bool(self.mover and self.mover.is_moving_on_ground())
        self.can_step=free and self.grounded
        self.gait.update(dt,(p.x,p.y),self.pace,self.can_step)

    def tick(self,dt):
        g=self.g
        if self.page=='pause':
            self.hud.draw()
            return
        self.day_paused=bool(g.night.events.active)
        d=dt
        self.hands.after(self,d)
        FollowGuide.update(self)
        self.story.tick(self,d)
        self.trade.tick(self,d)
        self.factory.tick(self,d)
        self.pipes.tick(d)
        self.seller.tick(self,d)
        self.floor.tick(self,d)
        self.port_art.tick(self,d)
        self.art.tick(self,d)
        self.gallery.tick()
        self.clerk.tick(self,d)
        self.hud.draw()
        if self.restart:
            return
        self.save_delay-=dt
        if self.save_delay<=0 and g.frames>15:
            self.saves.write(self,automatic=True)

    def reset(self):
        g=self.g
        paid=self.pipes.data['paid'][:]
        keep=self.levels.copy(),self.panels[:],self.run+1
        self.go(None)
        self.story.data['complete']=False
        import Sightlines
        for group,count in [('story',400),('extra',600)]+[(k,Sightlines.capacity(self,k)) for k in Sightlines.POOLS]:
            for i in range(count):
                show(self.pool(group,i),False,True)
        g.stock.__init__()
        g.stock.bind(g.runs)
        g.mix.__init__()
        g.till._money=0
        g.stamps=0
        g.intro=5
        g.bag.clear()
        for i in range(5):
            show(g.actors['intro'+str(i)],True)
            show(g.actors['stamp'+str(i)],True)
            g.actors['intro'+str(i)].static_mesh_component.set_material(0,g.stack_prints[g.mix.face(0,0,0,i+1)])
            g.prints.stack(g.actors['stamp'+str(i)],g.stock.peek(0,0,0,i+1))
        for l in self.lanes.values():
            l.manual=0
            if l is not g.lobby:
                l.enabled=False
                l.data.processed=l.data.delivered=l.data.load=0
                l.data.belt=None
                l.data.powered=True
            for i,p in enumerate(l.start):
                l.data.piles[i][2]=p[2]
                l.restock(i,True)
        from ShiftNight import SECONDS,Events
        from ShiftEcho import Visit,SPAN
        from ShiftLookingGlass import Reflection
        n=g.night.events.active
        if n:
            for beat in g.night.beats:
                beat.pose(n,SECONDS[n],SECONDS[n])
        g.night.events=Events()
        g.night.torch_on=False
        e=g.night.echoes
        for n in (2,4,6,9,10):
            e.art.pose(n,0.,SPAN)
        e.visit=Visit()
        e.active=e.age=0
        e.glass.state=Reflection()
        g.guide.done=True
        g.place(L.START_POSE)
        if self.mover:
            self.mover.set_editor_property('max_walk_speed',self.speed)
        self.__init__(g,None)
        self.levels,self.panels,self.run=keep
        self.pipes.data['paid']=paid
        self.unplaced=PlantAccess.fresh(self)
        self.floor._dirty()
        self.book=True
        self.apply()
        self.message('Yeni vardiya   /   Geliştirmelerin korundu')
        self.save_delay=.5
