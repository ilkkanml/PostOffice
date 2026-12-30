# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can local cassette belts share the Gişe 1 hub without blocking corridors?
"""Pneumatic routing. CounterTrade owns the contents and redeems each slip once."""
import json
import math
from pathlib import Path

from ShiftLayout import ROOMS, AXES
from PlantAccess import level

CONFIG=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
# Relative distance from the lobby junction along the appropriate corridor.
_DISTANCE=[0.]+[r['centre']-1420+abs(r['edge']-AXES[0]) for r in ROOMS]
_LOW,_HIGH=CONFIG['travel']
_TRAVEL=[_LOW+(_HIGH-_LOW)*d/max(_DISTANCE) for d in _DISTANCE]
_EPS=1.e-8


def _room(k):
    return int(k.split(':')[0])


def _empty():
    return dict(paid=[0],queue=[],returns=[],cooldown={},dispatch='',lanes={},
                service=0,credit=0.,launch=0.,next_sale=0.,sold=0,cycles=0)


class Network:
    """A shared hub. Paid sockets and source cooldowns belong to rooms, not belts."""
    def __init__(self,c):
        self.c=c
        self.data=_empty()

    def restore(self,data):
        """Call after Trade has restored transit. Never claim a hand or robot slip."""
        d=self.data=_empty()
        if not data:
            return
        d.update(data)
        trade=self.c.trade.data
        seen={s['id'] for s in trade['hand']+self.c.seller.data.get('slips',[])}
        d['queue']=[]
        for item in data.get('queue',[]):
            key=item['id']
            box=trade['transit'].get(str(key))
            if not box or key in seen:
                continue
            seen.add(key)
            item['total']=box['n']
            item['remaining']=min(box['n'],max(0,item['remaining']))
            item.setdefault('loading',0.)
            d['queue'].append(item)

    def paid(self,n):
        """The main hall is included with the first central machine."""
        return n in self.data['paid'] and (n!=0 or self.c.level('central')>=0)

    def connect(self,n):
        c=self.c
        if c.level('central')<0:
            c.message('Önce merkezi satış makinesini edin')
            return False
        if not 0<=n<=min(c.unlocked,len(ROOMS)):
            c.message('Önce odanın kilidini aç')
            return False
        if self.paid(n):
            c.message('Boru hattı zaten açık')
            return True
        if not c.spend(CONFIG['fee']):
            return False
        self.data['paid'].append(n)
        c.message(f'Oda {n:02d}  /  Boru hattı açıldı')
        return True

    def connected(self,k):
        """Physical eligibility is independent of temporary congestion or power loss."""
        c=self.c
        return bool(k in c.lanes and c.level('central')>=0 and self.paid(_room(k))
                    and _room(k)<=c.unlocked and c.level('belt')>=0 and level(c,k,'case')>=0
                    and c.floor.route(k).get('tube'))

    def busy(self,k):
        return any(q['origin']==k for group in ('queue','returns') for q in self.data[group])

    def power(self,n):
        """Read-only load query. Factory.load calls this method."""
        tier=self.c.level('central')
        if tier<0:
            return 0
        base=CONFIG['power'][tier] if n==0 else 0
        sending=any(q['left']>0 and _room(q['origin'])==n for q in self.data['queue'])
        return base+int(sending)

    def _headroom(self,n):
        f=self.c.factory
        # Once a branch is live, several carriers share its one compressor.
        base=CONFIG['power'][self.c.level('central')] if n==0 else 0
        extra=int(self.power(n)==base)
        return f.load(n)+extra<=f.capacity(n)

    def status(self,k):
        c=self.c
        n=_room(k)
        tier=c.level('central')
        if tier<0:
            return 'Merkez kurulmadı'
        if not self.paid(n):
            return 'Boru hattı kapalı'
        if not self.connected(k):
            return 'Kaset bandı bağla'
        if not c.factory.powered(0) or not c.factory.powered(n):
            return 'Elektrik bekliyor'
        d=self.data
        for item in d['queue']:
            if item['origin']==k:
                if item['left']>0:
                    return 'Kaset yolda'
                return 'Merkezde sayım'
        if not self._headroom(n):
            return 'Gönderim için 1 güç gerekli'
        if len(d['queue'])>=CONFIG['slots'][tier]:
            return 'Merkez dolu'
        delay=d['cooldown'].get(str(n),0.)
        if delay>0:
            return f'Sıradaki sevk  /  {math.ceil(delay)} sn'
        if self.busy(k):
            return 'Boş kaset dönüyor'
        return 'Hat hazır'

    def _next(self):
        """Rotate first across ready rooms, then across belts within a room."""
        c,d=self.c,self.data
        robot=c.seller.data
        loading=robot.get('origin') if robot.get('mode')=='load' else None
        ready={}
        for k,boxes in c.trade.data['out'].items():
            if not boxes or k==loading or k not in c.lanes:
                continue
            first=boxes[0]
            n=_room(k)
            if first['bag'] or not first['sealed'] or str(n) in d['cooldown']:
                continue
            if self.connected(k) and c.factory.powered(n) and self._headroom(n):
                ready.setdefault(n,[]).append(k)
        if not ready:
            return None
        last=_room(d['dispatch']) if d['dispatch'] else -1
        room=min(ready,key=lambda n:(n-last-1)%(len(ROOMS)+1))
        prev=d['lanes'].get(str(room),'')
        return min(ready[room],key=lambda k:(k<=prev,k))

    def _launch(self,tier):
        d=self.data
        if d['launch']>0 or len(d['queue'])>=CONFIG['slots'][tier]:
            return
        k=self._next()
        if not k:
            return
        batch=self.c.trade.pickup(k,1)
        if not batch:
            return
        box=batch[0]
        n=_room(k)
        # Travel includes the short local loading belt, followed by the tube.
        loading=max(CONFIG['loading'],self.c.floor.route(k).get('tube_distance',0.))
        travel=loading+_TRAVEL[n]
        d['queue'].append(dict(id=box['id'],origin=k,travel=travel,left=travel,
                               loading=loading,remaining=box['n'],total=box['n']))
        d['dispatch']=d['lanes'][str(n)]=k
        d['cooldown'][str(n)]=CONFIG['interval'][tier]
        d['launch']=1./CONFIG['rate'][tier]
        self.c.save_delay=min(getattr(self.c,'save_delay',.1),.1)

    def _count(self,dt):
        """Share one stamp budget among all arrived cases, including short sets."""
        d=self.data
        active=[q for q in d['queue'] if q['left']==0 and q['remaining']]
        if not active:
            d['credit']=0.
            return
        d['credit']+=dt*self.c.value('central')
        budget=int(d['credit']+_EPS)
        d['credit']=max(0.,d['credit']-budget)
        if not budget:
            return
        # A saved cursor avoids favoring the first case at small frame times.
        active.sort(key=lambda q:(q['id']<=d['service'],q['id']))
        while budget and active:
            quota=max(1,budget//len(active))
            for q in active:
                take=min(quota,q['remaining'])
                q['remaining']-=take
                budget-=take
                d['service']=q['id']
                if not budget:
                    break
            active=[q for q in active if q['remaining']]

    def _redeem(self,tier):
        d=self.data
        if d['next_sale']>0:
            return
        done=next((q for q in d['queue'] if not q['left'] and not q['remaining']),None)
        if done is None:
            return
        # credit() sets its own timer; keep an earlier save due even at 6 cases/s.
        save_due=min(getattr(self.c,'save_delay',.1),.1)
        moved=self.c.trade.deliver(self.c,[dict(id=done['id'])],True)
        d['queue'].remove(done)
        if moved:
            d['cycles']+=1
            d['sold']+=moved
            d['next_sale']=1./CONFIG['rate'][tier]
            travel=done['travel']-done['loading']
            d['returns'].append(dict(id=done['id'],origin=done['origin'],travel=travel,left=travel))
            self.c.save_delay=save_due

    def tick(self,dt):
        """Advance in game time. A stopped branch never blocks other rooms."""
        c,d=self.c,self.data
        tier=c.level('central')
        if tier<0 or dt<=0 or not c.factory.powered(0):
            return
        while dt>_EPS:
            self._launch(tier)
            # Split at arrival, interval and rate boundaries. No credit for time
            # spent travelling, nor any catch-up burst after a power cut.
            moving=[q for group in ('queue','returns') for q in d[group]
                    if q['left']>0 and c.factory.powered(_room(q['origin']))]
            cooling=[k for k in d['cooldown'] if c.factory.powered(int(k))]
            times=[dt,.1,d['launch'],d['next_sale']]
            times.extend(q['left'] for q in moving)
            times.extend(d['cooldown'][k] for k in cooling)
            step=min(t for t in times if t>_EPS)
            self._count(step)
            for q in moving:
                q['left']=q['left']-step if q['left']>step+_EPS else 0.
            d['returns']=[q for q in d['returns'] if q['left']>0]
            for k in cooling:
                d['cooldown'][k]-=step
                if d['cooldown'][k]<=_EPS:
                    del d['cooldown'][k]
            for key in ('launch','next_sale'):
                d[key]=d[key]-step if d[key]>step+_EPS else 0.
            self._redeem(tier)
            dt-=step
