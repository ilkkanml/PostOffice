# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can independently placed lines preserve all real stamps through a blackout?
import math
import CampaignRobots as Robots
import MailHandling
import RoomWork
from CampaignStore import CONFIG, letter_capacity
from StampStock import is_wonder, ORDINARY, FIRST_WONDER
import PrintLedger as Prints
from PlantAccess import level, value
from PostalRobots import Rig

def battery(n):
    return 6000 if n else 10000

LINE=CONFIG['line']
HOPPER=LINE['hopper']

def empty_hands():
    return dict(warm=[],paper=0,origin='')

def state():
    return dict(on=False,raw=False,drain=False,hopper=[],done=0,work=0.,reason='',cart=[],paper=0,flow=0.,last=0.,
                heat=0.,warm=[],ready=[],waste=0,scrap=0.,
                capacity=0,rate=0.,processed=0,dirty=True)

def move(cart,dt):
    budget=dt*165
    while cart['path'] and budget>0:
        a,b=cart['xy'],cart['path'][0]
        dist=math.dist(a,b)
        step=min(budget,dist)
        cart['yaw']=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        budget-=step
        cart['power']=max(0.,cart['power']-step)
        if dist<=step:
            cart['xy']=cart['path'].pop(0)
        else:
            cart['xy']=[a[i]+(b[i]-a[i])*step/dist for i in range(2)]
    return not cart['path']

class Factory:
    def __init__(self,c):
        self.c=c
        self.data=dict(lines={k:state() for k in c.lanes},fuses=[],charge={},carry=empty_hands())
        self.rigs={}
        self.live_rigs=set()
        self.handling={}
        self.crossings={}
        # ShiftRoute.display() can reveal its old actor set again. Disable the
        # legacy mesh components once for this campaign, without touching stock.
        if hasattr(c,'pool'):
            for runs in c.g.runs.values():
                for lane in runs:
                    if lane.spare:
                        lane.park(False)
                    for actor in [lane.cargo]+[part[0] for part in lane.robot]:
                        actor.set_actor_hidden_in_game(True)
                        actor.static_mesh_component.set_visibility(False,False)
        self.time=0.
        self.debug={}
        self.robot_time=0.
        self.rate_clock=0.
        self.clock=0.

    def migrate(self):
        """Before heaters, hopper meant unprocessed envelopes and paper meant unsent empties."""
        self.handling.clear()
        self.data.setdefault('carry',empty_hands())
        for k,b in self.data['lines'].items():
            legacy='warm' not in b
            for key,value in state().items():
                b.setdefault(key,value)
            if legacy:
                # Legacy cart paths ended at the separator, now behind the heater.
                b.update(on=False,drain=False,work=0.,primed=0.)
                queue=self.data['charge'].get(k.split(':')[0],{})
                for j,cart in enumerate(b['cart']):
                    queue.pop(k+'#'+str(j),None)
                    cart.update(mode='idle',path=[],wait=0.,redock=True)
            if b.pop('batch',False):
                b['waste']+=b['paper']
                b['paper']=0

    def tripped(self,n):
        return n in self.data['fuses']

    def powered(self,n):
        return not self.tripped(n) and (not n or self.c.g.night.events.active!=n)

    def _has_dock(self,n,token):
        """A request belongs to the physical charger on the requesting line."""
        if not hasattr(self.c,'installed'):
            return True
        if token=='sales':
            k=self.c.seller.data['origin']
        else:
            k=token.partition('#')[0]
        return (k in self.data['lines'] and k.partition(':')[0]==str(n)
                and level(self.c,k,'dock')>=0)

    def charge(self,n,id,dt):
        """Share the room's charge slots across installed stations in arrival order."""
        queue=self.data['charge'].setdefault(str(n),{})
        if not self.c.value('dock') or not self.powered(n):
            return False
        for token in list(queue):
            if not self._has_dock(n,token):
                del queue[token]
        if not self._has_dock(n,id):
            return False
        queue.setdefault(id,0.)
        if list(queue).index(id)>=self.c.value('dock'):
            return False
        queue[id]+=dt
        if queue[id]<3.:
            return False
        del queue[id]
        return True

    def line_busy(self,k):
        line=self.data['lines'][k]
        return (Prints.busy(self.c,k) or any(line[key] for key in ('hopper','ready','warm','paper','waste'))
                or self.data['carry']['origin']==k or any(a['load'] or a['path'] for a in line['cart']))

    def can_move(self,k):
        return not self.data['lines'][k]['on'] and not self.line_busy(k)

    def load(self,n,extra='',*,upgrade=None):
        """Read the real load or preview one global tier on commissioned equipment."""
        c=self.c
        demand=c.pipes.power(n) if hasattr(c,'pipes') else 0
        if upgrade=='central' and n==0:
            from Pneumatic import CONFIG as NETWORK
            rank=c.level('central')
            demand+=NETWORK['power'][rank+1]-(NETWORK['power'][rank] if rank>=0 else 0)
        for k,b in self.data['lines'].items():
            if int(k.split(':')[0])!=n or not (b['on'] or k==extra):
                continue
            line_power=LINE['heaterPower'] if level(c,k,'heater')>=0 else 0
            for unit,base in (('separator',2),('mill',1),('checker',1),('sorter',1)):
                rank=level(c,k,unit)
                if rank>=(3 if unit=='sorter' else 0):
                    line_power+=base+rank+int(unit==upgrade)
            demand+=line_power
            if line_power and c.level('belt')>=0:
                links=('heat','mill','check','sort','case','tube')
                route=c.floor.route(k) if hasattr(c,'installed') else None
                if route is None or any(route.get(link) for link in links):
                    demand+=1+c.level('belt')+int(upgrade=='belt')
        charging=sum(self._has_dock(n,token) for token in self.data['charge'].get(str(n),{}))
        slots=c.value('dock')
        if upgrade=='dock' and slots:
            from CampaignStore import ITEMS
            slots=ITEMS['dock'][4][c.level('dock')+1]
        return demand+min(slots,charging)

    def overloads(self,key):
        """List circuits made worse by a purchase, without changing levels or fuses."""
        from CampaignStore import ITEMS
        if key not in ('separator','mill','checker','sorter','belt','central','dock'):
            return ()
        if self.c.level(key)+1>=len(ITEMS[key][4]):
            return ()
        zones={int(k.partition(':')[0]) for k,b in self.data['lines'].items() if b['on']}
        if key=='central':
            zones={0}
        risks=[]
        for n in sorted(zones):
            demand=self.load(n,upgrade=key)
            limit=self.capacity(n)
            if demand>limit and demand>self.load(n):
                risks.append((n,demand,limit))
        return tuple(risks)

    def capacity(self,n):
        from CampaignStore import ITEMS
        return ITEMS['panel'][4][self.c.panels[n]]

    def switch(self,k,force=False):
        c=self.c
        b=self.data['lines'][k]
        n=int(k.split(':')[0])
        if not b['on']:
            if all(level(c,k,unit)<0 for unit in ('heater','separator','mill')):
                c.message('Önce bu hatta ısıtıcı, ayırıcı veya öğütücü kur')
                return
            if not force and self.load(n,k)>self.capacity(n):
                c.go('plant_overload')
                return
        b['on']=not b['on']
        if not b['on']:
            queue=self.data['charge'].get(str(n),{})
            for j in range(len(b['cart'])):
                queue.pop(k+'#'+str(j),None)
            if not b['hopper'] and not b['ready']:
                c.trade.flush(k)
        c.save_delay=.1
        if force:
            c.back()

    def reset(self,n):
        if self.load(n)>self.capacity(n):
            self.c.message('Önce etkin yükü azalt')
        elif self.tripped(n):
            self.data['fuses'].remove(n)
            self.c.message('Şalter açık')
    
    def current(self,c):
        return str(c.g.active)+':'+str(c.lane if c.g.active else 0)
    
    def unload(self,c,origin=None):
        """Only the targeted hopper can accept a hand delivery in a shared room."""
        amount=c.hands.count(c)
        if not amount:
            return 'Isıtıcıya arşiv veya salon zarfı yükle'
        for k,b in self.data['lines'].items():
            if origin is not None and origin!=k:
                continue
            if int(k.split(':')[0])!=c.g.active or level(c,k,'heater')<0:
                continue
            if self._near(k,'drop') or self._near(k,'heater'):
                if b['drain']:
                    return 'Hat boşaltılıyor'
                if amount+len(b['hopper'])>HOPPER[level(c,k,'heater')]:
                    return 'Isıtıcı haznesi dolu'
                RoomWork.load_hand(c,k,b)
                c.save_delay=.1
                c.message(f'Hazneye bırakıldı   /   {amount} zarf')
                return 'Tab   /   Üretim'
        return 'Isıtıcı girişine yaklaş'

    def _near(self,k,node):
        c=self.c
        if k not in self.data['lines'] or int(k.split(':')[0])!=c.g.active:
            return False
        pos=c.floor.pose(k,node)
        return pos is not None and math.dist(c.g.eye[:2],pos[:2])<=LINE['reach']

    def toggle_raw(self,k):
        if not value(self.c,k,'checker') or not self._near(k,'checker'):
            self.c.message('Pul kontrol makinesine yaklaş')
            return False
        b=self.data['lines'][k]
        b['raw']=not b['raw']
        self.c.save_delay=.1
        self.c.message('Kontrol atlanıyor  /  İl pulu kaybı riski' if b['raw'] else 'Pul kontrolü açık')
        return True

    def carry(self):
        hand=self.data['carry']
        if hand['warm']:
            return 'warm',len(hand['warm'])
        return ('paper',hand['paper']) if hand['paper'] else ('',0)

    def floor_limit(self):
        return LINE['basketLimit'] if self.c.value('basket') else LINE['floorLimit']

    def _space(self,k,b,kind):
        # Reserve the source space until delivery, so a return can never overflow.
        held,count=self.carry()
        reserved=count if kind==held and k==self.data['carry']['origin'] else 0
        used=len(b['warm']) if kind=='warm' else b['paper']
        return max(0,self.floor_limit()-used-reserved)

    def take(self,k,kind):
        c=self.c
        if kind not in ('warm','paper') or c.g.order or self.carry()[1]:
            return False
        if not self._near(k,'warm' if kind=='warm' else 'waste'):
            c.message('Önce çıkışa yaklaş')
            return False
        b=self.data['lines'][k]
        hand=self.data['carry']
        amount=min(letter_capacity(c.value('hand'),c.value('tray')),
                   len(b['warm']) if kind=='warm' else b['paper'])
        if not amount:
            return False
        if kind=='warm':
            RoomWork.transfer(b,'warm',hand,'warm',amount,k)
        else:
            b['paper']-=amount
            hand['paper']=amount
        hand['origin']=k
        c.save_delay=.1
        c.message(f'{amount} sıcak zarf  /  Ayırıcıya götür' if kind=='warm' else
                  f'{amount} boş zarf  /  Öğütücüye götür')
        return True

    def put_back(self):
        kind,count=self.carry()
        if not count:
            return False
        hand=self.data['carry']
        k=hand['origin']
        if not self._near(k,'warm' if kind=='warm' else 'waste'):
            self.c.message(f'Geri bırakmak için {k} çıkışına yaklaş')
            return False
        b=self.data['lines'][k]
        RoomWork.transfer(hand,'warm',b,'warm',len(hand['warm']),k,front=True)
        b['paper']+=hand['paper']
        self.data['carry']=empty_hands()
        self.c.save_delay=.1
        self.c.message('Zarflar geri bırakıldı')
        return True

    def give(self,k):
        c=self.c
        kind,count=self.carry()
        if not count:
            return False
        hand=self.data['carry']
        if k=='desk':
            if kind!='paper' or not c.at_desk():
                return False
            c.message(f'Masa öğütücüsü  /  {count} boş zarf öğütüldü')
            self.data['deskShredded']=self.data.get('deskShredded',0)+count
        else:
            warm=kind=='warm'
            machine='separator' if warm else 'mill'
            if not value(c,k,machine) or not self._near(k,machine):
                c.message('Ayırıcıya yaklaş' if warm else 'Öğütücüye veya masaya yaklaş')
                return False
            b=self.data['lines'][k]
            space=HOPPER[level(c,k,machine)]-(len(b['ready']) if warm else b['waste'])
            if space<=0:
                c.message('Hazne dolu  /  Çıkışı boşalt veya geri bırak')
                return False
            amount=min(count,space)
            if warm:
                RoomWork.transfer(hand,'warm',b,'ready',amount,k,origin=hand['origin'])
            else:
                b['waste']+=amount
                hand['paper']-=amount
            count-=amount
            c.message(f'Hazneye bırakıldı  /  {amount} zarf'+('' if b['on'] else '  /  Hattı başlat'))
        if not count or k=='desk':
            self.data['carry']=empty_hands()
        c.save_delay=.1
        return True

    def _route(self,k,a,xy,action):
        path=self.c.floor.path(k,a['xy'],xy[:2])
        if not path and math.dist(a['xy'],xy[:2])>5.:
            return False
        a.update(path=path,mode=action)
        return True

    def _source(self,k,lane,a):
        return Robots.source(self,k,lane,a)

    def _motion(self,start,k,a):
        """Discard a reused slot's old owner even on direct room switches."""
        motion=self.handling.get(start)
        if motion is None or motion.key!=k or motion.cart is not a:
            if motion and motion.event and start in self.rigs:
                self.rigs[start].hide()
            motion=self.handling[start]=MailHandling.Motion(k,a)
        return motion

    def _exchange(self,k,n,a,index,lane,previous):
        change=len(a['load'])-previous
        if change and MailHandling.visible(self.c,n,lane):
            start=MailHandling.slot(n,lane,index)
            self._motion(start,k,a).exchange(self.c,lane,self.clock,change)

    def _cart(self,k,n,b,a,index,lane,dt,drop,dock,enabled):
        c=self.c
        # Travel uses the cart battery. Charging/unloading use the room circuit.
        if not move(a,dt):
            return
        if a['wait']>0:
            a['wait']-=dt
            return
        mode=a['mode']
        if mode=='charge':
            token=k+'#'+str(index)
            if math.dist(a['xy'],dock[:2])>2.:
                # A stopped cart can outlive the old dock position.
                self.data['charge'].get(str(n),{}).pop(token,None)
                if not self._route(k,a,dock,'charge'):
                    b['reason']='Şarj yolu kapalı'
                return
            if not self.charge(n,token,dt):
                return
            a.update(mode='idle',power=battery(n))
            if a['load']:
                self._route(k,a,drop,'drop')
                return
        if mode=='drop':
            space=HOPPER[level(c,k,'heater')]-len(b['hopper'])
            if not self.powered(n) or space<=0:
                return
            # A high-capacity collector must be able to empty into a level-one heater.
            previous=len(a['load'])
            RoomWork.transfer(a,'load',b,'hopper',space,k)
            self._exchange(k,n,a,index,lane,previous)
            if not a['load']:
                a.update(wait=.85,mode='idle')
            return
        if mode=='pick':
            bank=Robots.pickup_lane(c,k,lane,a)
            if not enabled or bank is None:
                a.pop('source',None)
                a.update(mode='idle')
                return
            i=a['index']
            p=bank.data.piles[i]
            previous=len(a['load'])
            for _ in range(min(c.value('robot')-len(a['load']),p[2])):
                key=n,bank.side,i,p[2]
                a['load'].append(c.g.stock.take(*key))
                c.g.mix.take(*key)
                p[2]-=1
            bank.restock(i,True)
            self._exchange(k,n,a,index,lane,previous)
            a.pop('source',None)
            a.update(wait=.85,mode='idle')
            return
        low=a['power']< (1900 if not n else 1260)
        if a['load'] and (not enabled or low or len(a['load'])>=c.value('robot')):
            if not self._route(k,a,drop,'drop'):
                b['reason']='Teslim yolu kapalı'
        elif low:
            if not self._route(k,a,dock,'charge'):
                b['reason']='Şarj yolu kapalı'
        elif enabled and len(b['hopper'])<HOPPER[level(c,k,'heater')] and self._source(k,lane,a):
            return
        elif a['load']:
            self._route(k,a,drop,'drop')
        else:
            a['wait']=1.
            if not b['hopper'] and not b['ready']:
                c.trade.flush(k)

    def _heat(self,k,b,dt,direct,rate):
        if not b['hopper'] or not rate:
            b['heat']=0.
            return
        target=b['ready'] if direct else b['warm']
        space=HOPPER[level(self.c,k,'separator')]-len(target) if direct else self._space(k,b,'warm')
        if space<=0:
            if not direct:
                b['reason']='Sıcak zarfları ayırıcıya götür'
            return
        b['heat']+=dt*rate
        amount=min(len(b['hopper']),space,int(b['heat']))
        if amount:
            RoomWork.transfer(b,'hopper',b,'ready' if direct else 'warm',amount,k)
            if direct:
                self.crossings.setdefault(k,{})['heat']=amount
            b['heat']=b['heat']%1 if b['hopper'] else 0.

    def _peel(self,k,b,lane,dt,linked,checking,sort,loose,rate):
        c=self.c
        if not b['ready'] or not rate:
            b['work']=0.
            return
        space=(HOPPER[level(c,k,'mill')]-b['waste']) if linked else self._space(k,b,'paper')
        b['work']+=dt*rate
        qty=min(len(b['ready']),int(b['work']))
        if not qty:
            return
        # A Wonder goes to the archive intact, so it needs no paper outlet slot.
        waste=0
        inspect_manually=checking and not Prints.auto(c)
        for j in range(qty):
            if not is_wonder(b['ready'][j]):
                if waste>=space:
                    qty=j
                    break
                waste+=1
                if inspect_manually and ORDINARY<=b['ready'][j]<FIRST_WONDER:
                    # Even at maximum speed an alarm precedes the next letter.
                    qty=j+1
                    break
        if not qty:
            b['reason']='Öğütücü bekleniyor' if linked else 'Boş zarfları öğütücüye götür'
        else:
            while qty:
                args=(c,b['ready'][:qty],k,checking,sort)
                accepted=c.trade.feed(*args,loose=True) if loose else c.trade.feed(*args)
                if accepted:
                    break
                qty-=1
                waste-=not is_wonder(b['ready'][qty])
            if not qty:
                b['reason']='Pul çıkışını boşalt'
        b['work']=b['work']%1 if qty and qty<len(b['ready']) else 0.
        if qty:
            crossed=self.crossings.setdefault(k,{})
            if waste:
                if linked:
                    crossed['paper']=waste
                crossed['stamp']=waste
            RoomWork.consume(b,'ready',qty)
            b['done']+=qty
            b['waste' if linked else 'paper']+=waste
            c.g.stamps=getattr(c.g,'stamps',0)+qty
            if not b['hopper'] and not b['ready'] and (b['drain'] or not b['cart'] or not Robots.remaining(c,k,lane)):
                c.trade.flush(k)

    def _work(self,k,n,b,lane,dt):
        c=self.c
        if Prints.busy(c,k):
            Prints.release(c,k)
            if Prints.busy(c,k):
                b['reason']='İl pulu  /  Baskıyı al' if Prints.alarm(c,k) else 'Pul çıkışını boşalt'
                return
        active=self.powered(n)
        route=c.floor.route(k)
        belt=c.value('belt')
        heat=value(c,k,'heater')
        speed=value(c,k,'separator')
        mill=value(c,k,'mill')
        checker=value(c,k,'checker')
        tier=level(c,k,'sorter')
        case=value(c,k,'case')
        direct=bool(belt and route.get('heat') and speed and heat)
        linked=bool(belt and route['mill'] and mill)
        checking=bool(checker and route['check'] and not b['raw'])
        sort=checking and route['sort'] and tier>=3
        loose=bool(case and not (belt and route['case']))
        if direct:
            heat=min(heat,belt*route.get('heat_lanes',1))
        if belt and (checking or (case and route['case'])):
            speed=min(speed,belt*route.get('stamp_lanes',1))
        if linked:
            speed=min(speed,belt*route.get('paper_lanes',1))
        if checking:
            speed=min(speed,checker)
        if sort:
            speed=min(speed,2**tier)
        b['capacity']=min(speed,heat) if direct else speed or heat or mill
        if not b['hopper'] and not b['ready']:
            b['primed']=0.
        if not active:
            b['reason']='Elektrik yok'
        else:
            # Advance downstream first. A blocked outlet never consumes the input.
            b['reason']='Zarf bekliyor'
            if b['waste'] and mill:
                b['scrap']+=dt*mill
                fed=min(b['waste'],int(b['scrap']))
                b['waste']-=fed
                b['scrap']=b['scrap']-fed if b['waste'] else 0.
                b['reason']='Boş zarflar öğütülüyor'
            if b['paper']:
                b['reason']='Boş zarfları öğütücüye götür'
            if b['warm']:
                b['reason']='Sıcak zarfları ayırıcıya götür'
            if b['ready'] or b['hopper']:
                b['flow']=(b['flow']+dt*min(2.,speed or heat))%1.
                if belt and b.get('primed',0.)<route['distance']:
                    b['primed']=b.get('primed',0.)+dt
                    b['reason']='Bant ilerliyor'
                else:
                    if b['ready']:
                        b['reason']='Kontrol' if checking else 'Kontrolsüz satış riski'
                    elif b['hopper']:
                        b['reason']='Isıtılıyor' if heat else 'Önce ısıtıcıyı edin'
                    self._peel(k,b,lane,dt,linked,checking,sort,loose,speed)
                    if Prints.busy(c,k):
                        b['reason']='İl pulu  /  Baskıyı al' if Prints.alarm(c,k) else 'Pul çıkışını boşalt'
                        return
                    self._heat(k,b,dt,direct,heat)
        if heat and c.value('robot') and value(c,k,'dock'):
            dock=c.floor.pose(k,'dock')
            drop=c.floor.pose(k,'drop')
            if not dock or not drop:
                b['reason']='Teslim veya şarj alanını kontrol et'
                return
            goal=1+int(b.get('pair',False))
            while len(b['cart'])<goal:
                b['cart'].append(dict(xy=dock[:2],path=[],load=[],mode='idle',wait=len(b['cart'])*1.2,power=battery(n),yaw=90))
            for j,a in enumerate(b['cart']):
                if a.pop('redock',False):
                    a.update(xy=dock[:2],mode='charge')
                self._cart(k,n,b,a,j,lane,dt,drop,dock,active and not b['drain'] and j<goal)
            if len(b['cart'])>goal and not b['cart'][-1]['load'] and b['cart'][-1]['mode']=='idle':
                b['cart'].pop()
        if b['drain'] and not self.line_busy(k) and all(a['mode']=='idle' for a in b['cart']):
            b['on']=False
            b['drain']=False
            b['cart'].clear()
            c.trade.flush(k)

    def _draw(self,c,n,k,b,lane):
        """Only active lanes claim pooled slots. Simulation continues in all rooms."""
        if not MailHandling.visible(c,n,lane):
            return
        for j,a in enumerate(b['cart']):
            start=MailHandling.slot(n,lane,j)
            if start not in self.rigs:
                self.rigs[start]=Rig(c,start,'Mail')
            self.live_rigs.add(start)
            self._motion(start,k,a).draw(c,lane,self.rigs[start],self.clock,j)

    def tick(self,c,dt):
        self.crossings.clear()
        prior=self.live_rigs
        self.live_rigs=set()
        self.clock+=dt
        sample=self.clock-self.rate_clock
        for k,b in self.data['lines'].items():
            n=int(k.split(':')[0])
            l=c.lanes[k]
            hub=not n and getattr(c,'pipes',None) and c.value('central')
            if (b['on'] or hub) and self.load(n)>self.capacity(n) and not self.tripped(n):
                self.data['fuses'].append(n)
                room=f'Oda {n:02d}' if n else 'Salon'
                c.message(room+'  /  Aşırı yük. Hatları durdur ve şalteri aç.')
            if b['on'] and dt>0:
                self._work(k,n,b,l,dt)
            if sample>=3.:
                b['rate']=(b['done']-b['last'])/sample
                b['last']=b['done']
            flow=b['flow'] if b['on'] and self.powered(n) and (b['hopper'] or b['ready']) else None
            if n:
                l.data.powered=self.powered(n)
                l.enabled=b['on']
                l.data.processed=b['done']
                l.data.delivered=b['done']+len(b['hopper'])+len(b['ready'])+len(b['warm'])
                l.data.belt=flow
                a=b['cart'][0] if b['cart'] else None
                l.data.state={'pick':'moving','charge':'charging','drop':'returning'}.get(a['mode'] if a else '', 'idle')
                l.data.energy=min(1.,a['power']/battery(n)) if a else 1.
            else:
                c.floor.flow(k,flow)
            self._draw(c,n,k,b,l)
        if sample>=3.:
            self.rate_clock=self.clock
        # A slot may already belong to another room. Never hide its new owner.
        for start in prior-self.live_rigs:
            self.rigs[start].hide()
        for start in self.handling.keys()-self.live_rigs:
            del self.handling[start]

    def menu(self,c,page):
        n=c.g.active
        k=self.current(c)
        b=self.data['lines'][k]
        if page=='plant_overload':
            return 'Sigorta uyarısı',[('Geri dön',c.back),('Yük sınırını aşarak çalıştır',lambda:self.switch(k,True))]
        def change():
            c.lane=1-c.lane
        def flag(key):
            b[key]=not b.get(key)
        rows=[('Hattı durdur' if b['on'] else 'Hattı başlat',lambda:self.switch(k)),
              (('Şalteri aç  /  ' if self.tripped(n) else 'Pano  /  ')+f'{self.load(n)} / {self.capacity(n)} güç',lambda:self.reset(n)),
              (f"İşlenen {b['done']}    Hazne {len(b['hopper'])}    Çıkış {c.trade.pending(k)}",None),
              (f"{b['rate']:.1f} / {b['capacity']} zarf/sn   "+(b['reason'] if b['on'] else 'Durdu'),None)]
        if b['paper'] or b['warm'] or b['ready'] or b['waste']:
            rows.append((f"Sıcak {len(b['warm'])}   Boş {b['paper']}   Ayırıcı {len(b['ready'])}   Öğütücü {b['waste']}",None))
        if n and len(c.g.runs[n])>1:
            rows.insert(0,('Diğer hatta geç',change))
        rows.extend([('Yerleşim ve bağlantılar',lambda:c.go('floor')),
              ('Kasetleri yönet',lambda:c.go('depot')),
              ('Boşaltmayı iptal et' if b['drain'] else 'Girişi kes ve hattı boşalt',lambda:flag('drain')),
              ('Robotu buraya bırak',lambda:Robots.deploy(c,k)),
              ('İkinci robotu kaldır' if b.get('pair') else 'İkinci robotu kullan',lambda:flag('pair')),
              ('Satış robotu   '+c.seller.status(),None),
              ('E veya sol tık    Isıtıcı girişine zarf bırak',None)])
        return f"Hat {k}   /   "+('Sigorta attı' if self.tripped(n) else 'Arşiv'),rows
