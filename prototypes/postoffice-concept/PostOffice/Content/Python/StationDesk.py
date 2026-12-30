# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one visible port explain the action before the clerk clicks?
"""Campaign-only target routing. The original trade and factory own every item."""
from types import SimpleNamespace
import math
import PneumaticDesk
import PlantAccess
import PortActions
import PortFocus
from MachineStation import DESK
from FloorPlan import UNITS


class Stations:
    def __init__(self,c):
        self.c=c
        self.focus=None
        self.place='desk'
        self.unit='checker'
        self.fixed=(None,None)

    def aim(self):
        c=self.c
        held,_=c.factory.carry()
        self.fixed=c.stations.focus(c,held,fixed=True)
        k,part=self.fixed
        port=PortFocus.focus(c)
        if part:
            point=(PneumaticDesk.HUB if part=='hub' else c.floor.terminal(k)
                   if part=='inlet' else DESK[part])
            # An inlet is a tall, broad target. Prefer a directly sighted nearer part.
            if port and math.dist(c.g.eye[:2],port.xyz[:2])<math.dist(c.g.eye[:2],point[:2])+12:
                self.fixed=(None,None)
            elif part=='inlet':
                x,y,yaw=point
                port=SimpleNamespace(origin=k,unit='terminal',kind='input',item='case',
                                     xyz=(x,y,92.),yaw=yaw,radius=30.,link='tube')
            else:
                port=None
        self.focus=port

    def panel(self,port):
        self.place,self.unit=port.origin,port.unit
        self.c.go('station')

    def sort(self,origin):
        c=self.c
        t=c.trade
        self.place=origin
        if origin!='till' and PlantAccess.level(c,origin,'sorter')<0:
            t._transfer(c,place=origin)
        elif not t._online(c,origin):
            c.message('Elektrik yok')
        elif t.data['waiting'] and origin==t.data.get('counter','desk'):
            t._sort_one(c,origin)
        elif not t.data['started'] and sum(t._pool(origin)):
            t._sort_one(c,origin)
        elif sum(t._pool(origin)):
            c.go('selection')
        else:
            c.message('Önce kontrol edilmiş pul ekle')

    def _desk(self,part,pressed):
        c=self.c
        t,d=c.trade,c.trade.data
        self.place,self.unit='desk',part
        pool=t._pool('desk')
        ready=d['waiting'] and d.get('counter','desk')=='desk'
        raw=sum(c.g.bag.values())+sum(len(b['raw']) for b in t._carrying())
        checked=sum(sum(b['plain'])+sum(b.get('released',())) for b in t._carrying())
        if part=='sorter' and ready:
            caption,fn='Bekleyen pulu ayır',lambda:t._sort_one(c,'desk')
        elif part=='sorter' and checked and not sum(pool):
            caption,fn='Kontrollü pulları çekmeceye al',lambda:t.unload_checked(c,'desk')
        elif part=='sorter' and sum(pool) and not checked:
            caption,fn='Tasnif çekmecesi',lambda:self.sort('desk')
        elif part=='checker' and raw and not d['hand'] and not d['queue'] and not d['waiting']:
            caption,fn='Pulları kontrol et',lambda:t._inspect_bag(c,'desk')
        elif not d['hand'] and not d.get('parked',{}).get('desk') and d['out'].get('desk'):
            caption,fn='Çıkıştan al',lambda:t._collect(c,'desk')
        else:
            caption='Tasnif' if part=='sorter' else 'Pul kontrolü'
            fn=lambda:c.go('station')
        if pressed:
            fn()
        return 'E   /   '+caption

    def handle(self,buttons):
        """Return None only when normal letter, till or movement controls own the input."""
        c=self.c
        g,f,t=c.g,c.factory,c.trade
        d=t.data
        held,_=f.carry()
        carrying=bool(g.order)
        pressed=bool({'E','LeftMouseButton'} & buttons)
        if 'RightMouseButton' in buttons:
            if held:
                f.put_back()
                return ''
            if carrying:
                return None
        if not held and not carrying and not g.active and c.at_till() and g.sale._near(g):
            self.focus=None
            if d['hand']:
                if pressed:
                    t._drop(c)
                return 'E   /   Kaseti gişeye bırak'
            if d['raw'] or (c.value('sorter') and sum(d['store'].get('till',()))):
                if pressed:
                    c.go('till_actions')
                return 'E   /   Gişe 1   ·   Satış ve teslimat'
            return None
        k,part=self.fixed
        if not held and not carrying and hasattr(c,'gallery'):
            prompt=c.gallery.checker(k,part,self.focus,pressed)
            if prompt is not None:
                return prompt
        if held and part=='mill':
            if pressed:
                f.give('desk')
            return 'E   /   Boş zarfları öğüt'
        if not held and not carrying:
            if part in ('inlet','hub'):
                return PneumaticDesk.prompt(c,k,{'E'} if pressed else set())
            if k=='desk':
                return self._desk(part,pressed)
        p=self.focus
        if p and p.unit!='terminal':
            if carrying and (p.kind!='input' or p.item!='mail'):
                return None if g.find() else 'Zarfı ısıtıcı girişine veya tepsiye götür'
            if held and p.kind!='input':
                return 'Sıcak zarfı ayırıcıya götür' if held=='warm' else 'Boş zarfı öğütücüye götür'
            if p.kind=='panel':
                if pressed:
                    self.panel(p)
                return 'E   /   '+UNITS[p.unit][0]+'   ·   Ayarlar'
            if p.kind=='socket':
                if pressed:
                    c.link.start(p)
                return 'E   /   Bant bağlantısını yönet'
            if (pressed and p.kind=='input' and p.unit=='case' and t._online(c,p.origin)
                    and c.pipes.connected(p.origin) and self._raw_payload()):
                self.raw_offer=p,self._raw_payload()
                c.go('send_raw')
                return ''
            return PortActions.action(c,p,pressed)
        if held:
            return ('Ayırıcı girişine götür' if held=='warm' else 'Öğütücü girişine götür')+'   ·   Sağ tık   Geri koy'
        return None

    def _raw_payload(self):
        c=self.c
        hand=c.trade._carrying()
        if hand:
            return tuple(hand[0]['raw'])
        return tuple(c.g.bag.elements())

    def menu(self,page):
        c=self.c
        t,d=c.trade,c.trade.data
        k,u=self.place,self.unit
        def use(fn):
            def execute():
                c.go(None)
                fn()
            return execute
        if page=='till_actions':
            rows=[]
            if t.at_counter(c):
                rows.append(('Teklifi gör',use(lambda:c.g.sale.step(c.g,0.,{'E'},{'E'}))))
            if d['raw']:
                rows.append(('Kontrolsüz pulları geri al',use(lambda:t.recover(c))))
            if c.value('sorter') and sum(t._pool('till')):
                rows.append(('Motife göre seç',lambda:self.sort('till')))
            rows.append(('Teleks ve siparişler',lambda:c.go('orders')))
            return 'Gişe 1',rows
        if page=='send_raw':
            port,bag=self.raw_offer
            def confirm():
                if self._raw_payload()==bag and c.pipes.connected(port.origin):
                    PortActions.action(c,port,True)
            return 'Kontrolsüz gönderim',[('Vazgeç',c.back),
                ('Bu kaset otomatik satılır. İl pulu kaybedebilirsin.',None),
                (f'{len(bag)} pulu gönder',use(confirm))]
        if page=='skip_check':
            return 'Kontrolü atla',[('Vazgeç',c.back),
                ('Kontrolsüz satılan il pulları bu tur kaybolur.',None),
                ('Riski kabul et ve kontrolü atla',use(lambda:c.factory.toggle_raw(k)))]
        if page=='assign_job':
            rows=[]
            for job in d['jobs']:
                if job['need']==job['reserved']:
                    continue
                from CounterTrade import _group
                missing=_group([a-b for a,b in zip(job['need'],job['reserved'])])
                rows.append((f"#{job['id']:03d}    {missing}",use(lambda j=job:t._transfer(c,j,k))))
            return 'Seçimi siparişe ayır',rows or [('Açık sipariş yok',None)]
        rows=[]
        if k!='desk':
            c.lane=c.floor._frames[k].i
            b=c.factory.data['lines'][k]
            if u!='dock':
                rows.append(('Hattı durdur' if b['on'] else 'Hattı çalıştır',use(lambda:c.factory.switch(k))))
            if u=='checker':
                if b['raw']:
                    rows.append(('Pul kontrolünü aç',use(lambda:c.factory.toggle_raw(k))))
                else:
                    rows.append(('Kontrolü atla',lambda:c.go('skip_check')))
            if u=='case' and d['out'].get(k) and not d['out'][k][0]['sealed']:
                rows.append(('Kısmi kaseti mühürle',use(lambda:t.flush(k))))
        if u in ('checker','sorter'):
            if k=='desk' and u=='checker':
                rows.append(('Pulları kontrol et',use(lambda:t._inspect_bag(c,k))))
            parked=d.get('parked',{}).get(k)
            if bool(d['hand'])!=bool(parked):
                rows.append(('Kaseti geri al' if parked else 'Kaseti burada beklet',use(lambda:t.rack(c,k))))
            tier=PlantAccess.level(c,k,'sorter')
            if tier>=0 and (u=='sorter' or k!='desk' and tier<3):
                if any(sum(b['plain'])+sum(b.get('released',())) for b in t._carrying()):
                    rows.append(('Kontrollü pulları çekmeceye al',use(lambda:t.unload_checked(c,k))))
                rows.append(('Tasnif çekmecesi',lambda:self.sort(k)))
            elif tier<0 and sum(t._pool(k)):
                rows.append(('Kontrollü pulları mühürle',use(lambda:t._transfer(c,place=k))))
            if k=='desk' and d['out'].get(k) and not d['hand']:
                rows.append(('Çıkıştan al',use(lambda:t._collect(c,k))))
        if k!='desk':
            rows.extend([('Hat ve elektrik panosu',lambda:c.go('plant')),
                         ('Bantları düzenle',lambda:c.go('floor')),
                         ('Makineyi taşı',lambda:c.placement.start(k,u))])
        return UNITS[u][0]+'   /   '+('Gişe 2' if k=='desk' else 'Hat '+str(c.lane+1)),rows

