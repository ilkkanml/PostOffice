# PROTOTYPE - NOT FOR PRODUCTION
# Question: What does a physical sale actually pay by each key, at different line counts?
"""Offline accelerated runs. Never opens the game, reads or writes a player save."""
from argparse import ArgumentParser
from types import SimpleNamespace as NS
import json
import math
from collections import Counter
from CampaignStore import ITEMS, letter_capacity
from EconomyPlan import ROUTE,STAGES
from Pneumatic import Network
import Progression
import PrintLedger
from CampaignFactory import Factory
from FloorPlan import FloorPlan, Lobby
from SalesCourier import SalesCourier, CROSS, TILL, gateways
from CharacterMotion import speed
from ShiftLayout import TURN
from CounterTrade import Trade
from StampStock import Stock
from ShiftPress import TIMES

MACHINES='heater separator mill checker belt robot dock case seller'.split()
# Maximum simultaneous lines and time for manual work / walking.
PROFILES={'solo':(1,1.17), 'normal':(2,1.), 'fast':(3,.83), 'many':(19,1.),
          'focused':(1,1.), 'three':(3,1.), 'four':(4,1.), 'industry':(2,.85)}


class Lane:
    def __init__(self,frame,piles):
        self.r,self.side=frame.r or {'n':0},frame.i if frame.n else 1
        self.data=NS(piles=[list(p) for p in piles])
    def available(self,i):
        return not (self.r['banks']==2 and i%2 and self.data.piles[i-1][2])
    def restock(self,*args):
        pass
    def remain(self):
        return sum(p[2] for p in self.data.piles)

class Trial:
    """Replay real factory, routing, charging, inventory, trade and courier code without rendering."""
    def __init__(self,profile,seed=5702,dt=.5,prices=None,orders=False):
        self.orders=orders
        self.limit,self.pace=PROFILES[profile]
        self.dt=dt
        if not 0<dt<=1:
            raise ValueError('Simulation step must be in (0,1] seconds')
        self.g=NS(eye=(0.,0.,0.),stock=Stock(seed=seed),mix=NS(take=lambda *a:None),
                  night=NS(events=NS(active=0)),sound=lambda *a:None,stamps=0,bag=Counter())
        self.zone=self.lane=self.g.active=0
        self.g.eye=(*TILL,167.5)
        self.inlets=[]
        self.first_delivery=None
        self.print_trip_seconds=0.
        self.local_metres=0.
        self.g.order=None
        self.hands=NS(desk=[],extra=[])
        self.cost={k:v[5] for k,v in ITEMS.items()}
        if prices:
            self.cost.update(prices.get('cost',{}))
        self.levels={k:v[3] for k,v in ITEMS.items()}
        self.g.till=NS(capacity=self.value('bag'))
        self.panels=[0]*15
        self.unlocked=1
        self.floor=FloorPlan(self)
        self.lanes={k:Lane(fr,self.floor._piles[k] if fr.n else Lobby.CELLS)
                    for k,fr in self.floor._frames.items()}
        self.initial=sum(lane.remain() for lane in self.lanes.values())
        self.g.runs={n:[lane for lane in self.lanes.values() if lane.r['n']==n]
                     for n in range(1,15)}
        self.factory,self.trade,self.seller=Factory(self),Trade(),SalesCourier(self)
        self.album=set()
        self.active=[]
        self.can_move_line=self.factory.can_move
        self.pipes=Network(self)
        self.save_delay=0
        self.money=self.time=self.last=self.longest=self.spent=self.manual=0
        self.gates=[]
        self.events=[]
        self.first=self.robot=0

    def message(self,*args):
        pass
    def at_till(self):
        return math.dist(self.g.eye[:2],(680,155))<118
    def at_desk(self):
        return math.dist(self.g.eye[:2],(458,160))<138
    def credit(self,n):
        self.money+=n
        if self.active:
            self.longest=max(self.longest,self.time-self.last)
            self.last=self.time
    def level(self,k):
        return self.panels[self.g.active] if k=='panel' else self.levels[k]
    def value(self,k):
        return ITEMS[k][4][self.level(k)] if self.level(k)>=0 else 0

    def advance(self,duration,respond=True):
        """Complete this action before responding. Travel can queue further alarms."""
        end=self.time+duration
        while self.time<end-1e-6:
            dt=min(end-self.time,self.dt)
            self.time+=dt
            if self.orders and self.trade.data['started']:
                self.trade.tick(self,dt)
                if self.at_till() and self.trade.data['offers']:
                    self.trade._accept(self,self.trade.data['offers'][0])
            elif self.trade.data.get('prints',{}).get('outlet'):
                PrintLedger.retry(self)
            for k,n,b in self.active:
                # Draining may finish during a longer trip to another checker.
                if not b['on']:
                    continue
                assert self.factory.load(n)<=self.factory.capacity(n),(n,self.factory.load(n),self.panels[n])
                self.factory._work(k,n,b,self.lanes[k],dt)
            self.pipes.tick(dt)
            before=self.money
            self.seller.tick(self,dt)
            if self.first_delivery is None and self.seller.data['count']>0:
                self.first_delivery=dict(minute=round(self.time/60,2),income=self.money-before,
                                         sold=self.seller.data['count'])
        if respond and self.trade.data.get('prints',{}).get('alarms'):
            self._visit_checkers()

    def _visit_checkers(self):
        """Take each print at its own control panel. Leave optional hanging for later."""
        from PortFocus import ports,focus
        start,room,lane,eye=self.time,self.zone,self.lane,self.g.eye
        while True:
            key=next((k for k in PrintLedger.origins(self)
                      if PrintLedger.alarm(self,k) is not None),None)
            if key is None:
                break
            n,side=map(int,key.split(':'))
            self._walk(n)
            self.lane=side
            panel=next(p for p in ports(self) if p.origin==key and p.unit=='checker'
                       and p.kind=='panel')
            x,y,_=panel.xyz
            angle=math.radians(panel.yaw)
            self._inside(key,(x+82*math.cos(angle),y+82*math.sin(angle)))
            distance=math.dist(panel.xyz,self.g.eye)
            self.g.look=tuple((a-b)/distance for a,b in zip(panel.xyz,self.g.eye))
            if not self.factory._near(key,'checker') or focus(self)!=panel:
                raise RuntimeError(('no reachable print alarm',key,self.g.eye))
            if not PrintLedger.take(self,key):
                raise RuntimeError(('empty print alarm',key))
        self._walk(room)
        self.lane=lane
        self._inside(f'{room}:{lane}',eye[:2])
        self.print_trip_seconds+=self.time-start

    def _funds(self,amount):
        paid=self.money
        idle=0
        while self.money<amount:
            if paid!=self.money:
                paid,idle=self.money,0
            idle+=1
            if idle>1800:
                raise RuntimeError(('no payments',self.unlocked,[(k,b['reason']) for k,n,b in self.active]))
            if not self.active:
                # One transaction per bag. Five desk letters are handled individually.
                size=1 if self.manual<5 else min(letter_capacity(self.value('hand'),self.value('tray')),self.value('bag'))
                if self.manual>=5:
                    # Hand work consumes the same supply as robot work, even after a stop.
                    lane=self.lanes['0:0']
                    for _ in range(size):
                        pile=next(p for p in lane.data.piles if p[2])
                        pile[2]-=1
                self.manual+=size
                # V02, prior automation study: first sale ~24 s, paired sales ~20.22 s.
                cycle=sum(v for k,v in TIMES.items() if k not in ('archive','restore'))
                self.time+=size*(cycle+1.75*self.pace)+self.pace*(5.7 if self.manual<=5 else 9.6)
                self.credit(self.trade._sale(size,[0]*4,True,c=self))
                if not self.first:
                    self.first=self.time
            else:
                self.advance(2.)

    def fund(self,amount):
        self._funds(amount)
        if not self.spend(amount):
            raise RuntimeError(('insufficient funds',amount))

    def buy(self,k):
        lv=self.levels[k]
        if k=='autoPrint' and not PrintLedger.complete(self):
            raise RuntimeError('first completed frame required')
        self.fund(self.cost[k][lv-ITEMS[k][3]])
        self.levels[k]+=1
        if k=='bag':
            self.g.till.capacity=self.value('bag')
        if k=='autoPrint':
            PrintLedger.enable(self)

    def spend(self,amount):
        """Use only settled sales for scheduled purchases."""
        if self.money<amount:
            return False
        self.money-=amount
        self.spent+=amount
        return True

    def _step(self,duration):
        self.advance(duration*self.pace)

    def _inside(self,k,dest):
        """Walk on the installed layout between the threshold and the physical inlet."""
        assert self.zone==self.g.active==int(k.split(':')[0])
        start=self.g.eye[:2]
        if math.dist(start,dest)<.01:
            return
        path=self.floor.path(k,start,dest)
        if not path or math.dist(path[-1],dest)>.01:
            raise RuntimeError(('no local route',k,start,dest))
        distance=sum(math.dist(a,b) for a,b in zip([start]+path,path))
        self.local_metres+=distance/100.
        self.advance(distance*self.pace/speed(False,self.value('walk')),respond=False)
        self.g.eye=(*dest,self.g.eye[2])

    def _inlet(self,n):
        """Visit each physical valve. Require the real interaction target before paying."""
        from MachineStation import Stations
        self._walk(n)
        k=f'{n}:0'
        x,y,yaw=self.floor.terminal(k)
        a=math.radians(yaw)
        dx,dy=math.cos(a),math.sin(a)
        # Stand beside the incoming belt, on the side facing the room entrance.
        side=math.copysign(62.,(self.g.eye[1]-y)*dx-(self.g.eye[0]-x)*dy) if n else 0.
        self._inside(k,(x+103*dx-side*dy,y+103*dy+side*dx))
        target=(x+24*dx,y+24*dy,129.)
        length=math.dist(target,self.g.eye)
        self.g.look=tuple((a-b)/length for a,b in zip(target,self.g.eye))
        if Stations().focus(self,fixed=True)!=(k,'inlet'):
            raise RuntimeError(('no inlet in reach',k,self.g.eye,target))
        self.inlets.append(n)

    def _pair(self,k,n,b):
        """Second robot is requested locally once, never enabled on remote lines."""
        if self.value('robot')<192 or b.get('pair'):
            return
        self._walk(n)
        self.lane=int(k.split(':')[1])
        assert self.factory.current(self)==k
        b['pair']=True

    def _walk(self,n):
        """Walk between work areas using the real corridor length and bought speed."""
        if self.zone==n:
            return
        assert n<=self.unlocked
        gate=gateways(self.zone)[-1] if self.zone else TILL
        self._inside(f'{self.zone}:0',gate)
        def door(room):
            if not room:
                return TILL[0],CROSS[1],abs(TILL[1]-CROSS[1])
            path=gateways(room)
            x,y=path[-2]
            return x,y,abs(path[-1][1]-y)
        x,y,exit_length=door(self.zone)
        u,v,entry_length=door(n)
        if y==v:
            horizontal=abs(x-u)
        else:
            horizontal=min(abs(x-turn)+abs(u-turn) for turn in (CROSS[0],TURN))
        length=exit_length+entry_length+horizontal+abs(y-v)
        self.advance(length*self.pace/speed(False,self.value('walk')),respond=False)
        self.zone=self.g.active=n
        self.lane=0
        self.g.eye=(*(gateways(n)[-1] if n else TILL),self.g.eye[2])

    def _stop(self,row):
        """The switch is local. Keep producing until the clerk reaches the old panel."""
        key,n,line=row
        self._walk(n)
        if self.factory.line_busy(key):
            # Use the real "Girişi kes ve hattı boşalt" action, including cart loads.
            line['drain']=True
            deadline=self.time+900
            while line['on']:
                if self.time>deadline:
                    raise RuntimeError(('drain blocked',key,line['reason'],self.time))
                self.advance(self.dt)
        else:
            self.factory.switch(key)
        assert not self.factory.line_busy(key)
        self.active.remove(row)
        self.reconcile()

    def reconcile(self):
        """Verify that every removed letter and separated stamp has exactly one owner."""
        lines=self.factory.data['lines'].values()
        held=sum(len(a['load']) for b in lines for a in b['cart'])
        inside=sum(len(b[k]) for b in lines for k in ('hopper','warm','ready'))
        removed=self.initial-sum(l.remain() for l in self.lanes.values())
        assert removed==max(0,self.manual-5)+self.g.stamps+inside+held
        t=self.trade.data
        stored=sum(map(sum,t['store'].values()))+len(t['raw'])
        stored+=sum(len(q['queue'])+len(q['waiting']) for _,q in self.trade.inspections())
        reserved=sum(sum(job['ready']) for job in t['jobs'])
        boxes=[box for q in t['out'].values() for box in q]+list(t['transit'].values())
        assert len({b['id'] for b in boxes})==len(boxes)
        # Only the original is merchandise. A displayed copy adds no stock.
        pending=sum(b['n'] for b in boxes)+stored+reserved+PrintLedger.pending(self)
        accounted=t['sold']+len(self.g.stock.wonders)+pending
        assert self.manual+self.g.stamps==accounted,(self.manual,self.g.stamps,accounted)
        return pending

    def _activate(self,n,limit,side=0):
        """Commission one new line. Stop an older line when the operator is at capacity."""
        key=f'{n}:{side}'
        if any(k==key for k,_,_ in self.active):
            return
        assert n<=self.unlocked
        if len(self.active)>=limit:
            i=next((i for i,(_,m,_) in enumerate(self.active) if m),0)
            self._stop(self.active[i])
        # Assembly and wiring. The old lines keep working during a visit.
        self._walk(n)
        self._step(130 if n else 90)
        self.factory.switch(key)
        b=self.factory.data['lines'][key]
        assert b['on']
        self._pair(key,n,b)
        self.active.append((key,n,b))

    def _buy_action(self,action):
        k,n,tier,price=action
        if n is not None:
            self._walk(n)
        if k=='tube':
            self._funds(price)
            self._inlet(n)
            if not self.pipes.connect(n):
                raise RuntimeError(('inlet locked',n))
            reason=self.floor.set_tube(f'{n}:0')
            if reason:
                raise RuntimeError(('room connection',n,reason))
        elif k=='panel':
            if self.panels[n]<tier:
                assert self.level('panel')==tier-1
                self.fund(self.cost[k][tier-1-ITEMS[k][3]])
                self.panels[n]=tier
        else:
            assert self.level(k)==tier-1
            self.buy(k)
            if k=='robot':
                for key,room,b in self.active:
                    self._pair(key,room,b)
            if k=='central' and not tier:
                self._inlet(0)
                if self.floor.set_tube('0:0'):
                    raise RuntimeError('lobby connection')
        self._step(6)

    def _first_sort(self):
        """Walk a second checked cassette to the till before the first manual sort."""
        t=self.trade
        d=t.data
        if d['started'] or self.level('sorter')<0:
            return
        from SalesCourier import _approach
        self._walk(0)
        k='0:0'
        path=_approach(self,k,self.g.eye[:2])
        if not path:
            raise RuntimeError('unreachable lobby cassette')
        self._inside(k,tuple(path[-1]))
        assert math.dist(self.g.eye[:2],self.floor.pose(k,'case')[:2])<235.
        deadline=self.time+240
        while not t.pending(k):
            if self.time>=deadline:
                raise RuntimeError('no checked cassette for first sort')
            self.advance(self.dt)
        t._collect(self,k)
        assert d['hand'] and sum(t._carrying()[0]['plain'])
        self._inside(k,TILL)
        t._drop(self)
        t._sort_one(self)
        assert d['started'] and d['offers']
        job=d['offers'][0]
        t._accept(self,job)
        t._transfer(self,job,'till')
        # Only unreserved stock can be paid here. Later deliveries fill the order.
        ticket=t.receipt(self)
        if ticket['n'] and not t.settle(self,ticket):
            raise RuntimeError('manual delivery not paid')

    def _hang(self,n):
        """After the last pickup, estimate a return walk along the gallery walls."""
        import ProvinceGallery as Frames
        provinces=sorted({Frames.province(s) for s in PrintLedger.held(self)
                          if s in Progression.room_stamps(n)})
        if not provinces:
            return
        start=self.time
        self._walk(0)
        # Group frames on each corridor into one out-and-back visit.
        lengths={}
        for province in provinces:
            x,y=Frames.local(province,90)[:2]
            row=Frames.area(province)
            lengths[row]=max(lengths.get(row,0),abs(x-TILL[0])+abs(y-TILL[1]))
        self.advance((2*sum(lengths.values())/speed(False,self.value('walk'))+len(provinces))*self.pace)
        for province in provinces:
            assert PrintLedger.place(self,province)
        self.print_trip_seconds+=self.time-start

    def _door(self,n):
        """Handle both banks. Detect stalled lines without limiting shift duration."""
        assert self.unlocked==n
        goal=set(Progression.room_stamps(n))
        last,idle=None,0
        while not Progression.can_buy_key(self):
            remaining=goal-self.album-set(PrintLedger.held(self))-PrintLedger.lost(self)
            if not remaining:
                self._hang(n)
                assert Progression.can_buy_key(self)
                break
            key,_,line=next(row for row in self.active if row[1]==n)
            progress=key,line['done'],len(remaining)
            idle=idle+1 if progress==last else 0
            last=progress
            if idle>900:
                raise RuntimeError(('no separations',key,line['reason'],sorted(remaining)))
            if not self.lanes[key].remain() and not self.factory.line_busy(key):
                assert key.endswith(':0') and f'{n}:1' in self.lanes,(n,self.album)
                self._stop((key,n,line))
                self._activate(n,self.limit,1)
            self.advance(2)
        self.unlocked+=1
        self.gates.append(round(self.time/60,2))

    def _opening(self):
        """First cassette is carried to the counter before the courier is purchased."""
        self.time=13*self.pace
        for action in ROUTE[0][:-1]:
            self._buy_action(action)
        self._activate(0,1)
        self.last=self.time
        self.events.append(round(self.time/60,2))
        while not self.trade.origins():
            self.advance(1.)
            assert self.time-self.events[0]*60<240
        boxes=self.trade.pickup('0:0',1)
        self._step(30)
        self.trade.deliver(self,boxes,False)
        if not self.trade.settle(self,self.trade.receipt(self)):
            raise RuntimeError('first cassette not paid')
        assert self.money>=self.cost['seller'][0]
        self._buy_action(ROUTE[0][-1])
        self.robot=round(self.time/60,2)

    def run(self):
        """Use the recommended purchases without granting cash or timed unlocks."""
        self._opening()
        self.reconcile()
        snapshots=[]
        measured=[]
        def record():
            previous_time,previous_gross,previous_spent,previous_sold=(
                measured[-1]['seconds'],snapshots[-1][1],snapshots[-1][1]-snapshots[-1][2],
                measured[-1]['total_sold']) if snapshots else (0,0,0,0)
            gross=self.spent+self.money
            count=self.trade.data['sold']
            snapshots.append((round(self.time/60,2),gross,self.money))
            measured.append(dict(seconds=round(self.time,5),total_sold=count,
                                 minutes=round((self.time-previous_time)/60,2),sold=count-previous_sold,
                                 income=gross-previous_gross,cost=self.spent-previous_spent,
                                 cash=self.money,carry=self.trade.data['fraction']))
        record()
        for i,stage in enumerate(STAGES[1:],1):
            limit=min(self.limit,stage['lines'])
            # Upgrade current lines first. Local equipment follows the visit.
            if i in (2,3):
                # The previous local boards cannot feed the next global speed tier.
                for row in self.active[:]:
                    k,n,b=row
                    if n:
                        self._stop(row)
            actions=ROUTE[i]
            for action in actions:
                if action[0]=='mastery' and action==actions[-1]:
                    continue
                if action[1] in (None,0) or action[1]<stage['rooms'][0]:
                    self._buy_action(action)
            if self.orders and not self.trade.data['started'] and self.level('sorter')>=0:
                self._first_sort()
            self.events.append(round(self.time/60,2))
            for n in stage['rooms']:
                assert self.unlocked==n
                for action in actions:
                    if action[1]==n:
                        self._buy_action(action)
                self._activate(n,limit)
                if n<14:
                    self._step(70)
                    self._door(n)
                else:
                    self._step(10*60)
                    # The evidence pages and platform leave the campaign clock running.
                    before=self.trade.data['sold']
                    self._step(10*60)
                    last_ten_sold=self.trade.data['sold']-before
            if actions[-1][0]=='mastery':
                self._buy_action(actions[-1])
            self.reconcile()
            record()
        return dict(first=round(self.first,1),manual=self.manual,robot=self.robot,tiers=self.events,
                    doors=self.gates,finish=round(self.time/60,2),spend=self.spent,
                    sold=self.trade.data['sold'],gap=round(self.longest),turns=self.seller.data['cycle'],
                    orders=self.trade.data['done'], stages=snapshots, pipes=self.pipes.data['paid'],
                    cash=self.money,measured=measured,first_delivery=self.first_delivery,
                    manual_prints=len(PrintLedger.held(self))+len(self.album),mounted=len(self.album),
                    print_trip_seconds=round(self.print_trip_seconds,1),
                    local_metres=round(self.local_metres,1),inlets=self.inlets,last_ten_sold=last_ten_sold)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('profiles',nargs='*',default=list(PROFILES))
    p.add_argument('--step',default=.5,type=float)
    p.add_argument('--seed',default=5702,type=int)
    p.add_argument('--orders',action='store_true')
    p.add_argument('--trial',default='{}')
    args=p.parse_args()
    for name in args.profiles:
        print(name,Trial(name,args.seed,args.step,json.loads(args.trial),args.orders).run(),flush=True)

