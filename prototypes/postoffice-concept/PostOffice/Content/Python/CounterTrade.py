# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players prepare a collector's set without losing ordinary mail?
"""Physical counter, checked sales, cassette transfers and active-time telex.

Only data is persistent. An offered receipt never moves stock. A picked cassette
stays booked to its carrier until the shipment number reaches the physical till.
"""
from collections import Counter
import json
import math
from pathlib import Path
from random import Random

from StampStock import ORDINARY, FIRST_WONDER, is_wonder
from ShiftTill import UNIT_PRICE
from PlantAccess import level, value
from CampaignStore import ITEMS
import PrintLedger as Prints

CONFIG=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
MOTIFS=CONFIG['motifs']


def _empty():
    return [0]*ORDINARY


def inspection(data,place):
    """Read a local manual feed without creating a save entry on hover.

    The original save slot stays attached to its current checker. Concurrent
    checkers own separate queues and progress, including on a legacy save.
    """
    if place==data.get('counter','desk'):
        return data
    return data.get('inspections',{}).get(place,dict(queue=(),waiting=()))


def _move(target,amount,sign=1):
    for i,n in enumerate(amount):
        target[i]+=n*sign


def _rates(count,verified):
    """Unchecked stamps never change the receipt based on motif or rarity."""
    def rank(kind,n):
        return max((r for threshold,r in CONFIG[kind] if n>=threshold),default=0)
    return (rank('bulk',count),rank('series',max(verified)),rank('sets',min(verified)))


def _mastery(c):
    """Normal sales only. Old profiles and non-campaign tills start with no bonus."""
    tier=getattr(c,'levels',{}).get('mastery',0)
    return ITEMS['mastery'][4][tier] if tier>0 else 0


def _timer(seconds):
    m,s=divmod(max(math.ceil(seconds),0),60)
    return '%02d:%02d'%(m,s)


def _group(amount):
    return '   '.join('%s %d'%(MOTIFS[i],n) for i,n in enumerate(amount) if n)


def _location(key):
    return {'desk':'Gişe 2','till':'Gişe 1'}.get(key,'Hat '+key)


class Trade:
    """One shift. All saved dictionary keys are strings."""
    def __init__(self):
        self.data=dict(store={},out={},transit={},hand=[],raw=[],province=[],waiting=[],queue=[],
                       carried=0.,serial=0,sold=0,fraction=0,lostProvince=[],
                       jobs=[],offers=[],seq=0,delay=0.,urgent=0.,done=0,started=False)
        self._receipt=None
        self._select={}
        self._step=1

    def _pool(self,key):
        return self.data['store'].setdefault(key,_empty())

    def _price(self,count,checked,c=None):
        # Add percentage points to the base amount once. Only the committed
        # sale consumes the shared hundredths balance, never a quote or order.
        rate=sum(_rates(count,checked))+_mastery(c)
        points=self.data['fraction']+UNIT_PRICE*count*rate
        bonus,remainder=divmod(points,100)
        return count*UNIT_PRICE+bonus,remainder

    def _sale(self,count,checked,commit=False,c=None):
        total,remainder=self._price(count,checked,c)
        if commit:
            self.data['fraction']=remainder
            self.data['sold']+=count
        return total

    def quote(self,c,stamps):
        """Whole-bag, uninspected quote for the original mechanical till."""
        return self._sale(sum(0<=s<FIRST_WONDER for s in stamps),_empty(),c=c)

    def sold(self,c,stamps):
        """Commit only accounting. ShiftTill credits the full payment."""
        before=self.data['sold']
        self._sale(sum(0<=s<FIRST_WONDER for s in stamps),_empty(),True,c)
        Prints.record_sale(c,stamps)
        self._award(c,before)

    def _carrying(self):
        return [self.data['transit'][str(s['id'])] for s in self.data['hand']
                if str(s['id']) in self.data['transit']]

    def at_counter(self,c):
        """Free stock that can actually be sold. Never include a reserved set."""
        d=self.data
        n=c.g.till.count+len(d['raw'])+sum(d['store'].get('till',()))+len(d.get('province',()))
        return n+sum(sum(b['plain'])+len(b['raw'])+sum(b.get('released',()))+
                     len(b.get('province',())) for b in self._carrying())

    def receipt(self,c):
        """Snapshot only. No automatic drop, hold, sale or mutation on preview."""
        d=self.data
        bag=Counter({s:n for s,n in c.g.bag.items() if n>0 and 0<=s<FIRST_WONDER})
        plain=d['store'].get('till',_empty()).copy()
        raw=d['raw'].copy()
        province=list(d.get('province',()))
        slips=[]
        for box in self._carrying():
            _move(plain,box['plain'])
            _move(plain,box.get('released',_empty()))
            raw.extend(box['raw'])
            province.extend(box.get('province',()))
            slips.append(box['id'])
        unknown=len(raw)+sum(bag.values())
        n=sum(plain)+unknown+len(province)
        total,remainder=self._price(n,plain,c)
        return dict(n=n,total=total,bonus=total-UNIT_PRICE*n,rates=_rates(n,plain),carry=remainder,
                    bag=bag,plain=plain,raw=raw,province=province,slips=slips,unknown=unknown,mastery=_mastery(c))

    def settle(self,c,ticket):
        """At the till, verify every location again before moving anything."""
        if not c.at_till() or not ticket or not ticket['n']:
            return 0
        # A courier can change hundredths during the quote animation. Revalidate
        # all stock, rates and whole P, then let _pay use the latest remainder.
        current=self.receipt(c)
        if current!={**ticket,'carry':current['carry']}:
            return 0
        d=self.data
        if d['hand']:
            self.deliver(c,d['hand'],False)
            d['hand']=[]
        _move(self._pool('till'),ticket['plain'],-1)
        self._select['till']=_empty()
        self._receipt=None
        d['raw']=[]
        d['province']=[]
        c.g.bag.subtract(ticket['bag'])
        c.g.bag+=Counter()
        self._pay(c,ticket['plain'],ticket['raw']+list(ticket['bag'].elements()),ticket['province'])
        return ticket['total']

    def _award(self,c,before):
        n=self.data['sold']
        milestones=[x for x in CONFIG['milestones'] if before<x<=n]
        if milestones:
            c.message('Vardiya damgası  /  %d pul satıldı'%max(milestones))

    def _pay(self,c,plain,raw,province=()):
        before=self.data['sold']
        n=sum(plain)+len(raw)+len(province)
        if n:
            c.g.stock.unchecked.difference_update(s for s in raw if s>=ORDINARY)
            c.credit(self._sale(n,plain,True,c))
            Prints.record_sale(c,raw)
            self._award(c,before)

    def _next(self):
        self.data['serial']+=1
        return self.data['serial']

    def _pack(self,origin,limit,bag):
        """Return an unsealed cassette or start a fresh one."""
        queue=self.data['out'].setdefault(origin,[])
        if not queue or queue[-1]['sealed'] or queue[-1]['cap']!=limit or queue[-1]['bag']!=bag:
            self.flush(origin)
            queue.append(dict(id=self._next(),cap=limit,bag=bag,sealed=False,
                              raw=[],plain=_empty(),sets={},n=0))
        return queue[-1]

    def _print_original(self,c,origin,stamp,port):
        """Only a verified original can use this slot. Never match it to an order."""
        case=level(c,origin,'case')
        if port=='case' and case<0:
            port='checker'
        bag=port!='case'
        limit=c.g.till.capacity if bag else CONFIG['case'][case]
        existing=self.data['out'].get(origin)
        if not self._free(origin,limit,bag):
            return False
        if bag and existing and existing[-1].get('port',port)!=port:
            return False
        box=self._pack(origin,limit,bag)
        box['port']=port
        box.setdefault('province',[]).append(stamp)
        box['n']+=1
        box['sealed']=box['n']==limit
        return True

    def _inspect(self,c,s,origin='desk',port=None):
        if is_wonder(s):
            c.g.stock.collect(s)
        elif ORDINARY<=s<FIRST_WONDER:
            if port is None:
                port='case' if self._case_link(c,origin) else 'checker'
            Prints.inspect(c,origin,s,port)
            c.g.stock.unchecked.discard(s)

    def _matched(self,jobs,s,box):
        """Return True when this stamp completes a set and closes the cassette."""
        for job in jobs:
            if job['reserved'][s]<job['need'][s]:
                box['sets'].setdefault(str(job['id']),_empty())[s]+=1
                job['reserved'][s]+=1
                return job['reserved']==job['need']
        box['plain'][s]+=1
        return False

    def _free(self,origin,limit,bag):
        q=self.data['out'].get(origin,[])
        n=max(0,(1 if bag else CONFIG['maxBoxes'])-len(q))*limit
        if q and not q[-1]['sealed'] and q[-1]['bag']==bag and q[-1]['cap']==limit:
            n+=limit-q[-1]['n']
        return n

    def feed(self,c,stamps,origin,checked,sort,loose=False):
        """Atomic checked/unchecked batch. False leaves every input with its owner."""
        stamps=list(stamps)
        if any(s<0 or (s>=FIRST_WONDER and not is_wonder(s)) for s in stamps):
            raise ValueError('invalid stamp')
        if Prints.busy(c,origin):
            return False
        case=level(c,origin,'case')
        bag=case<0 or loose
        limit=c.g.till.capacity if bag else CONFIG['case'][case]
        needed=sum(s<(ORDINARY if checked else FIRST_WONDER) for s in stamps)
        port=('sorter' if sort and checked else 'checker' if checked else 'separator') if bag else 'case'
        existing=self.data['out'].get(origin)
        if needed and bag and existing and existing[-1].get('port',port)!=port:
            return False
        if needed>self._free(origin,limit,bag):
            return False
        tier=level(c,origin,'sorter')
        jobs=self.data['jobs'][:3 if tier>=4 else 1] if checked and sort and tier>=3 else []
        completed=False
        inspected=[]
        for s in stamps:
            if is_wonder(s) or (checked and s>=ORDINARY):
                inspected.append(s)
                continue
            box=self._pack(origin,limit,bag)
            box['port']=port
            if checked:
                completed=self._matched(jobs,s,box) or completed
            else:
                box['raw'].append(s)
                if s>=ORDINARY:
                    c.g.stock.unchecked.add(s)
            box['n']+=1
            box['sealed']=box['n']==limit
        if completed:
            self.flush(origin)
            c.message('Sipariş hazır  /  Kaseti Gişe 1’e gönder')
        # Do not consume capacity reserved by the ordinary part of this batch.
        for s in inspected:
            self._inspect(c,s,origin,port)
        return True

    def pending(self,origin):
        """Count everything still on this lane, including partially filled cases."""
        return sum(b['n'] for b in self.data['out'].get(origin,[]))

    def delivery_open(self,origin):
        """A hand-delivered case still belongs to its line, even on a rack."""
        d=self.data
        if origin in d.get('parked',{}):
            return True
        for slip in [*d['hand'],*d.get('parked',{}).values()]:
            case=d['transit'].get(str(slip['id']))
            if case and case.get('origin')==origin:
                return True
        return False

    def origins(self):
        """Return pickup stops for a sales robot. Loose mail requires a free bag."""
        return [key for key,q in self.data['out'].items()
                if q and q[0]['sealed'] and not q[0]['bag']]

    def flush(self,origin):
        """Seal a short final batch without spawning empty cassettes."""
        q=self.data['out'].get(origin)
        if q:
            q[-1]['sealed']=True

    def pickup(self,origin,slots):
        """Issue unique delivery slips only for sealed physical cassettes."""
        q=self.data['out'].get(origin,[])
        batch=[]
        while q and len(batch)<slots and q[0]['sealed'] and not q[0]['bag']:
            box=q.pop(0)
            box['origin']=origin
            self.data['transit'][str(box['id'])]=box
            batch.append(box)
        return batch

    def _receive(self,c,box,auto):
        if auto:
            self._pay(c,box['plain'],box['raw'],box.get('province',()))
        else:
            _move(self._pool('till'),box['plain'])
            self.data['raw'].extend(box['raw'])
            self.data.setdefault('province',[]).extend(box.get('province',()))
        # Cancelled sets stay in the physical case and are never auto-sold.
        _move(self._pool('till'),box.get('released',_empty()))
        for key,items in box['sets'].items():
            job=self._job(key)
            if job:
                _move(job['ready'],items)
                if auto and job['need']==job['ready']:
                    self._complete(c,job)
            else:
                # An expired or cancelled reservation cannot become an automatic sale.
                _move(self._pool('till'),items)

    def deliver(self,c,boxes,auto):
        """Only a physical Gişe 1 arrival can redeem an outstanding slip once."""
        moved=0
        for slip in boxes:
            box=self.data['transit'].pop(str(slip['id']),None)
            if box:
                self._receive(c,box,auto)
                moved+=box['n']
        return moved

    def _announce(self,c,urgent):
        c.message('Teleks  /  '+('ACİL  •  Kabul süresi 2 dakika' if urgent else 'Yeni sipariş fişi'))
        if hasattr(c.g,'sound'):
            c.g.sound('CounterBell',.4)
            if urgent:
                self.data['bell']=.38

    def _offer(self,c,urgent=False):
        d=self.data
        tier=c.level('sorter')
        serial=d['seq']+1
        rng=Random(9889+serial*13+tier)
        if urgent:
            # Use only already visible, unreserved, inspected stock.
            origins=[(k,v) for k,v in d['store'].items() if sum(v)>1 and self._accessible(c,k)]
            if not origins:
                return False
            source,free=max(origins,key=lambda kv:sum(kv[1]))
            size=min(sum(free),CONFIG['scales'][tier]*8)
            need=_empty()
            for _ in range(size):
                i=rng.choice([i for i,n in enumerate(free) if n>need[i]])
                need[i]+=1
            client='Ekspres Koleksiyon'
        else:
            clients=CONFIG['clients']
            client,base=clients[0 if serial==1 else rng.randrange(len(clients))]
            scale=1 if serial==1 else CONFIG['scales'][tier]
            need=[n*scale for n in base]
            source=''
        d['seq']=serial
        d['offers'].append(dict(id=serial,client=client,need=need,reserved=_empty(),ready=_empty(),
                                source=source,window=CONFIG['urgentWindow'] if urgent else None,
                                left=None))
        # The first manual sort seeds both clocks. Later offers reset only their own.
        if not urgent:
            d['delay']=rng.randint(*CONFIG['offerMinutes'][tier])*60
        if urgent or serial==1:
            d['urgent']=rng.randint(*CONFIG['urgentMinutes'])*60
        self._announce(c,urgent)
        return True

    def _start(self,c):
        if not self.data['started']:
            self.data['started']=True
            self._offer(c)

    def _job(self,key):
        return next((j for j in self.data['jobs'] if str(j['id'])==str(key)),None)

    @staticmethod
    def _case_link(c,source):
        if level(c,source,'case')<0:
            return False
        if source=='desk':
            return True
        route=c.floor.route(source)
        return (route['case'] and route['check'] and level(c,source,'checker')>=0
                and (level(c,source,'sorter')<3 or route['sort']))

    def _deadline(self,c,job):
        total=sum(job['need'])
        base=next(m for size,m in CONFIG['urgentDeadline'] if total<=size)
        # Allow a journey back to the checker for every real pack. A receipt
        # already at the till has no corridor leg.
        source=job['source']
        if source=='till':
            return base*60
        case=level(c,source,'case')
        capacity=CONFIG['case'][case] if source and self._case_link(c,source) else c.g.till.capacity
        trip=18.
        if source and source!='desk':
            from SalesCourier import TILL,CROSS,gateways
            stop=c.floor.pose(source,'sorter') or c.floor.pose(source,'checker')
            if stop is not None:
                room=int(source.split(':')[0])
                path=[TILL,CROSS,*gateways(room),stop[:2]]
                if self._case_link(c,source):
                    path.append(c.floor.pose(source,'case')[:2])
                speed=max(1.,getattr(c,'speed',None) or 255.)
                trip+=2.*sum(map(math.dist,path,path[1:]))/speed
        backlog=len(self.data['out'].get(source,[]))
        estimate=(math.ceil(total/max(1,capacity))+backlog)*trip+20
        return max(base,math.ceil(estimate*1.5/60))*60

    def _accessible(self,c,place):
        return (place in ('desk','till') or
                (level(c,place,'checker')>=0 and self._online(c,place)
                 and c.floor.pose(place,'checker') is not None))

    def _accept(self,c,job):
        d=self.data
        tier=c.level('sorter')
        if not c.at_till() or job not in d['offers'] or len(d['jobs'])>=CONFIG['maxActive'][tier]:
            c.message('Önce açık bir siparişi tamamla')
            return
        if job['window'] is not None:
            pool=self._pool(job['source'])
            if not self._accessible(c,job['source']) or any(a>b for a,b in zip(job['need'],pool)):
                c.message('Stok değişti  /  Fişi tekrar incele')
                return
            job['left']=self._deadline(c,job)
        d['offers'].remove(job)
        d['jobs'].append(job)
        c.message('Sipariş %03d kabul edildi'%job['id'])

    def _release(self,c,job):
        if job in self.data['jobs']:
            _move(self._pool('till'),job['ready'])
            for boxes in [*self.data['out'].values(),self.data['transit'].values()]:
                for box in boxes:
                    free=box['sets'].pop(str(job['id']),None)
                    if free:
                        _move(box.setdefault('released',_empty()),free)
            self.data['jobs'].remove(job)
            c.message('Fiş %03d kapandı  /  Pullar korunuyor'%job['id'])

    def _reward(self,job):
        multiplier=CONFIG['express'] if job['window'] is not None else CONFIG['normal']
        return sum(job['need'])*UNIT_PRICE*multiplier

    def _complete(self,c,job):
        if self._job(job['id']) is not job or job['ready']!=job['need']:
            return
        d=self.data
        d['jobs'].remove(job)
        before=d['sold']
        d['sold']+=sum(job['need'])
        d['done']+=int(job['left'] is None)
        reward=self._reward(job)
        c.credit(reward)
        c.message('Fiş %03d teslim edildi   +%d'%(job['id'],reward))
        self._award(c,before)

    def _clock(self,c,dt):
        d=self.data
        if d.get('bell',0)>0:
            d['bell']-=dt
            if d['bell']<=0 and hasattr(c.g,'sound'):
                c.g.sound('CounterBell',.4)
        for job in list(d['jobs']):
            if job['left'] is not None:
                old=job['left']
                job['left']-=dt
                if job['left']<=0:
                    self._release(c,job)
                elif any(old>n>=job['left'] for n in (120,30)):
                    c.message('Acil sipariş  /  '+_timer(job['left']))
        for claim in list(d['offers']):
            if claim['window'] is not None:
                claim['window']-=dt
                if claim['window']<=0:
                    d['offers'].remove(claim)
        tier=c.level('sorter')
        if tier<0 or len(d['offers'])>=CONFIG['maxWaiting'][tier] or len(d['jobs'])>=CONFIG['maxActive'][tier]:
            return
        # Zero is a due normal offer, retained across a full list and save/load.
        d['delay']=max(0.,d['delay']-dt)
        if d['done']>=CONFIG['urgentAfter'] and not any(j['window'] is not None for j in d['jobs']+d['offers']):
            d['urgent']-=dt
            if d['urgent']<=0:
                # Reserve the last slot for express. With two slots, announce
                # express last so its time-sensitive notice stays visible.
                if d['delay']==0 and len(d['offers'])+2<=CONFIG['maxWaiting'][tier]:
                    self._offer(c)
                if self._offer(c,True):
                    return
                d['urgent']=60
        if d['delay']<=0:
            self._offer(c)

    def _station(self,c):
        """Desk, till, or the installed checker in the player's current room."""
        if c.at_till():
            return 'till'
        if c.at_desk():
            return 'desk'
        if hasattr(c,'floor'):
            for origin in c.lanes:
                if int(origin.split(':')[0])!=c.g.active or level(c,origin,'checker')<0:
                    continue
                pos=c.floor.pose(origin,'checker')
                if pos is not None and math.dist(pos[:2],c.g.eye[:2])<=200.:
                    return origin
        return None

    def _online(self,c,place):
        return place in ('desk','till') or c.factory.powered(int(place.split(':')[0]))

    def inspections(self):
        """Yield manual work once per device, including the original save slot."""
        d=self.data
        yield d.get('counter','desk'),d
        yield from d.get('inspections',{}).items()

    def checking(self,place):
        """A pending inspection or unsorted stamp belongs to this machine."""
        work=inspection(self.data,place)
        return bool(work['queue'] or work['waiting'])

    def _enqueue(self,place,letters):
        # Only an empty original slot can be reassigned to a different device.
        d=self.data
        if place==d.get('counter','desk') or (
                not d['queue'] and not d['waiting'] and place not in d.get('inspections',{})):
            d['counter']=place
            work=d
        else:
            work=d.setdefault('inspections',{}).setdefault(place,dict(queue=[],waiting=[]))
        work['carried']=0.
        work['queue'].extend(letters)

    def _inspect_bag(self,c,place=None):
        d=self.data
        place=place or self._station(c)
        if not place or place=='till' or level(c,place,'checker')<0 or self.checking(place):
            return
        if Prints.busy(c,place):
            return
        if not self._online(c,place):
            c.message('Kontrol  /  Elektrik yok')
            return
        tier=level(c,place,'sorter')
        cap=CONFIG['buffer'][max(tier,0)]
        n=cap-sum(self._pool(place))
        if n<=0:
            c.message('Tasnif dolu  /  Gişe 1’e pul götür')
            return
        letters=list(c.g.bag.elements())[:n]
        if not letters and d['hand']:
            box=self._carrying()[0]
            letters=box['raw'][:n]
            if letters:
                del box['raw'][:len(letters)]
                self._unpack(box,len(letters))
                self._enqueue(place,letters)
                return
        if not letters:
            c.message('Çanta boş')
            return
        c.g.bag.subtract(letters)
        c.g.bag+=Counter()
        self._enqueue(place,letters)

    def rack(self,c,place):
        """A local holding slot for a part-inspected cassette. Never issue a second slip."""
        d=self.data
        parked=d.setdefault('parked',{})
        if d['hand'] and place not in parked:
            parked[place]=d['hand'].pop(0)
            c.message('Kaset burada bekliyor')
        elif not d['hand'] and place in parked:
            d['hand'].append(parked.pop(place))
            c.message('Kaseti geri aldın')
        else:
            return False
        c.save_delay=.1
        return True

    def recover(self,c):
        """An unconfirmed delivery at Gişe 1 can go back to the checker."""
        if not c.at_till():
            return
        raw=self.data['raw']
        count=min(len(raw),max(0,c.g.till.capacity-sum(c.g.bag.values())))
        if not count:
            c.message('Önce çantada yer aç')
            return
        c.g.bag.update(raw[:count])
        del raw[:count]
        c.save_delay=.1
        c.message(f'{count} pul çantanda  /  Kontrol cihazına götür')

    def _unpack(self,box,count):
        """Move a partial load without redeeming its sets or duplicating the slip."""
        d=self.data
        box['n']-=count
        if box['n']:
            d['hand'][0]['n']=box['n']
        else:
            del d['transit'][str(box['id'])]
            d['hand'].pop(0)

    def unload_checked(self,c,place):
        tier=level(c,place,'sorter')
        if not self._carrying() or tier<0 or not self._online(c,place):
            return
        tray=self._pool(place)
        room=CONFIG['buffer'][tier]-sum(tray)
        work=inspection(self.data,place)
        room-=len(work['queue'])+len(work['waiting'])
        box=self._carrying()[0]
        count=0
        for items in (box['plain'],box.get('released',())):
            for i,n in enumerate(items):
                moved=min(n,max(0,room-count))
                items[i]-=moved
                tray[i]+=moved
                count+=moved
        self._unpack(box,count)
        c.message(f'{count} pul çekmecede' if count else 'Önce tasnif çekmecesini boşalt')

    def _sort_one(self,c,place=None):
        d=self.data
        place=place or self._station(c)
        if not place or level(c,place,'sorter')<0 or not self._online(c,place):
            return
        tray=self._pool(place)
        waiting=inspection(d,place)['waiting']
        if waiting:
            tray[waiting.pop(0)]+=1
        elif not d['started'] and sum(tray):
            # A previously verified delivery can also be sorted by hand at
            # the till. Select one real stamp, keeping its ownership in place.
            chosen=_empty()
            chosen[next(i for i,n in enumerate(tray) if n)]=1
            self._select[place]=chosen
        else:
            return
        self._start(c)

    def tick(self,c,dt):
        """Freeze shared deadlines during story outages. Check local power separately."""
        if dt<=0:
            return
        d=self.data
        if d['started'] and not getattr(c,'day_paused',False):
            self._clock(c,dt)
        Prints.retry(c)
        for place,work in self.inspections():
            if work['queue'] or work['waiting']:
                self._check_local(c,place,work,dt)

    def _check_local(self,c,place,d,dt):
        # game-brief: only the origin of a print alarm waits for acknowledgement.
        if Prints.busy(c,place):
            return
        tier=level(c,place,'sorter')
        if (d['waiting'] and tier<0 and c.level('sorter')>=3
                and level(c,place,'checker')>=0 and self._online(c,place)):
            # The first standalone upgrade retires the hand drawer before the
            # sorter is placed. Keep its inspected prints in this checker's tray.
            tray=self._pool(place)
            for motif in d['waiting']:
                tray[motif]+=1
            d['waiting'].clear()
        auto=tier>=1 and self.data['started']
        if d['queue'] or (d['waiting'] and auto):
            if not self._online(c,place):
                return
            rank=level(c,place,'checker')
            if rank<0:
                return
            speed=CONFIG['speed'][min(rank,tier) if tier>0 else rank]
            d['carried']+=dt*speed
            while d['carried']>=1:
                d['carried']-=1
                if d['queue']:
                    stamp=d['queue'].pop(0)
                    if stamp>=ORDINARY:
                        self._inspect(c,stamp,place)
                        if Prints.busy(c,place):
                            d['carried']=0.
                            return
                    elif tier==0 or (tier>0 and not self.data['started'] and not d['waiting']):
                        d['waiting'].append(stamp)
                    else:
                        self._pool(place)[stamp]+=1
                elif d['waiting'] and auto:
                    self._pool(place)[d['waiting'].pop(0)]+=1
                if not d['queue'] and not (d['waiting'] and auto):
                    d['carried']=0.
                    c.message('Teleks için ilk pulu elle ayır' if d['waiting'] and not self.data['started']
                              else 'Kontrol tamamlandı')
                    break

    def _transfer(self,c,request=None,place=None):
        """Select from the local cabinet. Unselected prints remain in the same drawer."""
        physical=place is not None and place not in ('till','desk')
        place=place or self._station(c)
        if not place or not self._online(c,place):
            return
        d=self.data
        tray=self._pool(place)
        chosen=self._selection(place).copy()
        n=sum(chosen)
        tier=level(c,place,'sorter')
        if request and not self._job(request['id']):
            return
        if not n and tier>=0 and not (request and tier>=2):
            c.message('Önce motif ve adet seç')
            return
        if not n:
            chosen=tray.copy()
        if request:
            chosen=[min(x,a-b) for x,a,b in zip(chosen,request['need'],request['reserved'])]
        if tier<0 and not request:
            chosen=tray.copy()
        if place!='till':
            case=level(c,place,'case')
            local=physical and not self._case_link(c,place)
            if local and (d['hand'] or c.g.bag):
                c.message('Önce elindeki pulları teslim et')
                return
            bag=case<0 or local
            limit=c.g.till.capacity if bag else CONFIG['case'][case]
            free=limit if local else min(limit,self._free(place,limit,bag))
            q=d['out'].get(place)
            if not local and q and not q[-1]['sealed'] and q[-1]['cap']==limit and q[-1]['bag']==bag:
                free=min(free,limit-q[-1]['n'])
            for i,v in enumerate(chosen):
                chosen[i]=min(free,v)
                free-=chosen[i]
        if not sum(chosen):
            c.message('Eşleşen pul veya boş kaset yok')
            return
        if request:
            _move(request['reserved'],chosen)
        if place=='till':
            if request:
                _move(request['ready'],chosen)
            else:
                self._review(c,chosen,[],place)
                return
        else:
            if local:
                box=dict(id=self._next(),cap=limit,bag=False,sealed=True,origin=place,
                         raw=[],plain=_empty(),sets={},n=0)
            else:
                box=self._pack(place,limit,bag)
            if request:
                _move(box['sets'].setdefault(str(request['id']),_empty()),chosen)
            else:
                _move(box['plain'],chosen)
            box['n']+=sum(chosen)
            if local:
                d['transit'][str(box['id'])]=box
                d['hand']=[dict(id=box['id'],n=box['n'])]
            else:
                self.flush(place)
        _move(tray,chosen,-1)
        self._select[place]=_empty()
        if place!='till':
            c.message(('%d pul elinde  /  Gişe 1’e götür' if local else
                       '%d pul hazır  /  Çıkıştan teslim al')%sum(chosen))
        else:
            c.message('Sete %d pul ayrıldı'%sum(chosen))

    def _selection(self,place):
        tray=self._pool(place)
        self._select[place]=[min(a,b) for a,b in zip(self._select.get(place,_empty()),tray)]
        return self._select[place]

    def _adjust(self,place,index):
        chosen=self._selection(place)
        limit=self._pool(place)[index]
        chosen[index]=min(limit,chosen[index]+self._step) if chosen[index]<limit else 0

    def _set_step(self):
        self._step={1:5,5:10,10:50,50:1}[self._step]

    def _near(self,c,origin):
        if origin=='desk':
            return c.at_desk()
        if hasattr(c,'near_output'):
            return c.near_output(origin)
        return c.g.active==int(origin.split(':')[0])

    def _collect(self,c,origin):
        d=self.data
        if hasattr(c,'factory') and hasattr(c.factory,'carry') and c.factory.carry()[1]:
            c.message('Önce elindeki zarfları bırak')
            return
        if not self._near(c,origin) or d['hand']:
            return
        q=d['out'].get(origin)
        if not q:
            return
        box=q[0]
        if box['bag'] and (sum(c.g.bag.values()) or box['n']>c.g.till.capacity):
            c.message('Önce çantanı boşalt')
            return
        if box['bag'] and box['raw'] and len(box['raw'])==box['n']:
            q.pop(0)
            c.g.bag.update(box['raw'])
            c.message('Pullar çantanda')
            return
        # Only seal the selected head. The loader can still fill the open tail.
        box['sealed']=True
        # Preserve the checked flag in transit even without a rigid cassette.
        box['bag']=False
        d['hand']=[dict(id=b['id'],n=b['n']) for b in self.pickup(origin,1)]
        c.message('Gişe 1’e teslim et')

    def deposit(self,c,k):
        """Hand a real packet to the local cassette loader without redeeming it."""
        d=self.data
        if not self._carrying() or not value(c,k,'case') or not c.factory._near(k,'case'):
            return False
        q=d['out'].setdefault(k,[])
        if not self._online(c,k) or len(q)>=CONFIG['maxBoxes'] or (q and q[0]['bag']):
            c.message('Önce çıkışı boşalt ve elektriği kontrol et')
            return False
        self.flush(k)
        slip=d['hand'].pop(0)
        box=d['transit'].pop(str(slip['id']))
        box.update(sealed=True,cap=value(c,k,'case'),bag=False,port='case')
        q.append(box)
        c.message('Kaset teslim edildi')
        return True

    def _drop(self,c):
        if c.at_till():
            self.deliver(c,self.data['hand'],False)
            self.data['hand']=[]
            c.message('Gişe 1 teslim aldı')

    def _depot_menu(self,c):
        d=self.data
        rows=[]
        for k,slip in d.get('parked',{}).items():
            rows.append((_location(k)+'  /  Makinede bekleyen kaset  ·  %d pul'%slip['n'],None))
        if d['hand']:
            qty=sum(b['n'] for b in d['hand'])
            if c.at_till():
                rows.append(('Gişeye bırak  /  %d pul'%qty,lambda:self._drop(c)))
            else:
                rows.append(('Yanında %d pul  /  Gişe 1’e taşı'%qty,None))
        for origin,q in d['out'].items():
            if not q:
                continue
            title=_location(origin)
            if not d['hand'] and self._near(c,origin):
                rows.append((title+'  /  %d pul teslim al'%q[0]['n'],lambda k=origin:self._collect(c,k)))
            else:
                rows.append((title+'  /  %d pul bekliyor'%self.pending(origin),None))
        if c.at_till():
            tray=self._pool('till')
            count=sum(tray)+len(d['raw'])+len(d.get('province',()))
            if count:
                rows.append(('Teklifi gör  /  %d pul'%count,
                             lambda:self._review(c,tray,d['raw'],'till',d.get('province',()))))
            if d['raw']:
                rows.append(('Kontrolsüz pulları geri al   /   %d'%len(d['raw']),lambda:self.recover(c)))
            if sum(tray) and c.level('sorter')>=0:
                rows.append(('Satılacak pulları seç',lambda:c.ports.sort('till')))
            rows.append(('Teleks  /  Sipariş teslimi',lambda:c.go('orders')))
        rows.append(('Vardiya  /  %d pul satıldı'%d['sold'],None))
        return 'Sevkiyat ve teslimat',rows

    def _review(self,c,plain,raw,place,province=()):
        if c.at_till():
            self._receipt=(plain.copy(),raw.copy(),place,list(province))
            c.go('depot_quote')

    def _cash(self,c,ticket):
        if not c.at_till() or self._receipt is not ticket:
            return
        self._receipt=None
        plain,raw,place,province=ticket
        tray=self._pool(place)
        if (any(a>b for a,b in zip(plain,tray)) or (raw and raw!=self.data['raw'])
                or (province and province!=self.data.get('province'))):
            c.message('Stok değişti  /  Tekrar teklif al')
            return
        _move(tray,plain,-1)
        if raw:
            self.data['raw']=[]
        if province:
            self.data['province']=[]
        self._select[place]=_empty()
        before=c.money
        self._pay(c,plain,raw,province)
        c.go(None)
        c.message('Gişe 1  /  %d pul   +%d para'%(sum(plain)+len(raw)+len(province),c.money-before))

    def _receipt_menu(self,c):
        ticket=self._receipt
        if not ticket or not c.at_till():
            return 'Gişe 1',[('Yeni teklif al',lambda:c.go('depot'))]
        plain,raw,_,province=ticket
        n=sum(plain)+len(raw)+len(province)
        total,remainder=self._price(n,plain,c)
        rates=_rates(n,plain)
        rows=[('Onayla   /   %d pul    +%d para'%(n,total),lambda:self._cash(c,ticket))]
        if raw:
            rows.append(('Kontrolsüz satışta il pulu bu tur kaybolur',None))
        if province:
            rows.append(('Doğrulanmış il pulu   /   %d'%len(province),None))
        if sum(plain):
            rows.append((_group(plain),None))
        detail='Toplu %%%d   Seri %%%d   Set %%%d'%rates
        if _mastery(c):
            detail+='   Ustalık %%%d'%_mastery(c)
        rows.append((detail,None))
        goal=next((k for k,_ in CONFIG['bulk'] if k>n),None)
        if goal:
            rows.append(('Sonraki toplu satış  /  %d pul'%goal,None))
        if remainder or self.data['fraction']:
            rows.append(('Devir  %d / 100   Sonraki  %d / 100'%(self.data['fraction'],remainder),None))
        rows.append(('Sağ tık ile vazgeç',None))
        return 'Gişe 1  /  Teklif',rows

    def _decline(self,job):
        if job in self.data['offers']:
            self.data['offers'].remove(job)

    def _orders_menu(self,c):
        tier=c.level('sorter')
        if tier<0:
            return 'Teleks',[('Önce tasnif ekipmanını edin',None)]
        d=self.data
        if not d['started']:
            return 'Teleks',[('Gişe 2  /  Kontrol cihazına bak ve E ile incele',None),
                             ('Tasnif çekmecesinde ilk pulu E ile ayır',None)]
        can_take=len(d['jobs'])<CONFIG['maxActive'][tier]
        rows=[]
        if not c.at_till():
            rows.append(('Kabul ve teslim  /  Gişe 1',None))
        for job in d['jobs']:
            time='Süresiz' if job['left'] is None else 'Acil  '+_timer(job['left'])
            rows.append(('#%03d  %s  /  %s'%(job['id'],job['client'],time),None))
            rows.append((_group(job['need']),None))
            if job['source']:
                rows.append(('İlk stok  /  '+_location(job['source']),None))
            left=[a-b for a,b in zip(job['need'],job['reserved'])]
            if sum(left):
                rows.append(('Eksik  /  '+_group(left),None))
            rows.append(('Gişede %d   Yolda %d   Toplam %d'%(sum(job['ready']),
                         sum(job['reserved'])-sum(job['ready']),sum(job['need'])),None))
            if c.at_till():
                if job['ready']==job['need']:
                    rows.append(('Teslim et  /  +%d para'%self._reward(job),
                                 lambda j=job:c.go('orders_send_'+str(j['id']))))
                rows.append(('Siparişi bırak',lambda j=job:c.go('orders_leave_'+str(j['id']))))
        for job in d['offers']:
            urgency='Normal' if job['window'] is None else 'ACİL '+_timer(job['window'])
            rows.append(('Fiş #%03d  %s  /  %s'%(job['id'],job['client'],urgency),None))
            rows.append((_group(job['need']),None))
            if job['window'] is not None:
                rows.append(('Teslim süresi  /  '+_timer(self._deadline(c,job)),None))
                rows.append(('Kontrol edilmiş stok  /  '+_location(job['source']),None))
            if c.at_till():
                if can_take:
                    rows.append(('Kabul et  /  +%d para'%self._reward(job),lambda j=job:self._accept(c,j)))
                rows.append(('Teklifi reddet',lambda j=job:self._decline(j)))
        if not rows:
            rows.append(('Sıradaki fiş bekleniyor',None))
        return 'Teleks  /  %d / %d aktif'%(len(d['jobs']),CONFIG['maxActive'][tier]),rows

    def _finish_job(self,c,job,send):
        if c.at_till() and self._job(job['id']) is job:
            c.go(None)
            if send:
                self._complete(c,job)
            else:
                self._release(c,job)

    def menu(self,c,page):
        """Campaign-compatible Turkish (title, [(row, callback or None), ...])."""
        if page=='depot':
            return self._depot_menu(c)
        if page=='depot_quote':
            return self._receipt_menu(c)
        if page.startswith(('orders_send_','orders_leave_')):
            job=self._job(page.split('_')[-1])
            if not job or not c.at_till():
                return 'Teleks',[('Fişi kapat',lambda:c.go('orders'))]
            send=page.startswith('orders_send_')
            action='Teslim et  +%d para'%self._reward(job) if send else 'Siparişi bırak ve pulları koru'
            return 'Fiş #%03d'%job['id'],[('Onayla  /  '+action,lambda:self._finish_job(c,job,send)),
                                          (_group(job['need']),None),('Sağ tık ile vazgeç',None)]
        return self._orders_menu(c)
