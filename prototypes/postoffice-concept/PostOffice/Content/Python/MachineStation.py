# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a player run the line without a remote sorting screen?
"""Short, aim-dependent prompts. Persistent inventory lives in Factory and Trade."""
import math
import PneumaticDesk as Pipes
import ShiftPress as Press
from PlantAccess import level
from CampaignStore import CONFIG
from CounterTrade import MOTIFS, CONFIG as TRADE, _group

DESK={'checker':(518,Press.STATION_Y,83),'sorter':(455,Press.STATION_Y,80),'mill':Press.MOUTH}
HEIGHT={'heater':92,'separator':90,'mill':94,'checker':85,'sorter':65,'case':67}
NAMES={'heater':'Isıtıcı','mill':'Öğütücü','separator':'Ayırıcı'}
REACH=CONFIG['line']['reach']


class Stations:
    def __init__(self):
        self.lines=()
        self.motif=0
        self.job=0
        self.till=False

    def focus(self,c,held='',fixed=False):
        """Use the active room, horizontal reach and a small cone around each port."""
        g=c.g
        targets=[]
        def add(k,part,point,radius):
            d=tuple(a-b for a,b in zip(point,g.eye))
            if math.hypot(*d[:2])>REACH:
                return
            t=sum(x*y for x,y in zip(d,g.look))
            if t<=0:
                return
            off=math.sqrt(max(0,sum(x*x for x in d)-t*t))
            if off<=min(radius,t*.26):
                targets.append((off/radius+t*.001,k,part))
        def station(k,part,pos,levels,radius):
            x,y,yaw=pos
            angle=math.radians(yaw)
            for z in levels:
                dx,dy=(42,72) if part=='hub' else (24,22)
                for offset in (-dy,0,dy):
                    add(k,part,(x+dx*math.cos(angle)-offset*math.sin(angle),
                                y+dx*math.sin(angle)+offset*math.cos(angle),z),radius)
        if not held and getattr(c,'pipes',None) and not g.active:
            station('hub','hub',Pipes.HUB,(70,115,157,192),46)
        wanted={'warm':'separator','paper':'mill'}.get(held)
        if not g.active and c.at_desk():
            if held=='paper':
                add('desk','mill',DESK['mill'],34.)
            elif not held:
                for part in ('checker','sorter'):
                    if c.value(part):
                        add('desk',part,DESK[part],23.)
        for k,b in c.factory.data['lines'].items():
            if int(k.split(':')[0])!=g.active:
                continue
            if not held and getattr(c,'pipes',None) and c.floor.terminal_clear(k):
                station(k,'inlet',c.floor.terminal(k),(61,93,129),30)
            if fixed:
                continue
            for part,z in HEIGHT.items():
                if wanted and part!=wanted:
                    continue
                pos=c.floor.pose(k,part)
                if pos:
                    add(k,part,(*pos[:2],pos[2]+z),34.)
            if not held:
                for part,stock in (('warm',b['warm']),('waste',b['paper'])):
                    if stock:
                        pos=c.floor.pose(k,part)
                        if pos:
                            add(k,part,pos,29.)
        return min(targets)[1:] if targets else (None,None)

    def control(self,c,buttons):
        g,f,t=c.g,c.factory,c.trade
        d=t.data
        held,count=f.carry()
        if not held and not g.active and c.at_till() and g.sale._near(g):
            if c.value('sorter') and sum(d['store'].get('till',())):
                if 'X' in buttons and not self.till:
                    self.till=True
                    buttons=buttons-{'X'}
                if self.till:
                    if 'RightMouseButton' in buttons:
                        self.till=False
                        return ''
                    return self.sort(c,'till',buttons)
                self.lines=('X   Seçili satış',)
            if d['raw']:
                if 'O' in buttons:
                    t.recover(c)
                    return ''
                self.lines+=('O   Kontrolsüz pulları geri al',)
            if d['hand']:
                if 'C' in buttons:
                    t._drop(c)
                    return ''
                self.lines+=('C   Kaseti gişeye bırak',)
            return None
        self.till=False
        k,part=self.focus(c,held)
        if held:
            if 'RightMouseButton' in buttons:
                f.put_back()
                return ''
            self.lines=('Sağ tık   Çıkışa geri bırak',)
            if part:
                if buttons.intersection(('E','X')):
                    f.give(k)
                return f'E   /   {NAMES[part]}  ·  {count} zarf bırak'
            return (f'{count} sıcak zarf  /  Ayırıcıya götür' if held=='warm' else
                    f'{count} boş zarf  /  Öğütücüye götür')
        if not k:
            return None
        if part in ('hub','inlet'):
            return Pipes.prompt(c,k,buttons)
        if part in ('warm','waste'):
            kind='warm' if part=='warm' else 'paper'
            b=f.data['lines'][k]
            n=len(b['warm']) if kind=='warm' else b['paper']
            name='Sıcak' if kind=='warm' else 'Boş'
            source='Sepet' if c.value('basket') else 'Yerden al'
            if d['hand']:
                return 'Önce kaseti teslim et'
            if 'E' in buttons:
                f.take(k,kind)
            return f'E   /   {source}  ·  {name} zarf  {n} / {f.floor_limit()}'
        if part in ('checker','sorter','case'):
            return self.counter(c,k,part,buttons)
        b=f.data['lines'][k]
        if part=='separator' and self.loose(t,k):
            return self.output(c,k,buttons)
        if 'E' in buttons:
            c.lane=int(k.split(':')[1])
            f.switch(k)
        if b['on']:
            self.lines=(b['reason'],)
        state='durdur' if b['on'] else 'çalıştır'
        qty={'heater':len(b['hopper']),'separator':len(b['ready']),'mill':b['waste']}[part]
        return f'E   /   {NAMES[part]}  ·  Hattı {state}  /  {qty} zarf'

    @staticmethod
    def loose(t,k):
        q=t.data['out'].get(k)
        return q and q[0]['bag'] and q[0].get('port','separator')=='separator'

    def output(self,c,k,buttons):
        t=c.trade
        box=t.data['out'][k][0]
        if t.data['hand']:
            return 'Önce kaseti Gişe 1’e götür'
        if 'E' in buttons:
            t._collect(c,k)
        action='Pulları al' if box['bag'] else 'Kaseti al' if box['sealed'] else 'Mühürle ve al'
        return f"E   /   {action}  ·  {box['n']} pul"

    def counter(self,c,k,part,buttons):
        t=c.trade
        d=t.data
        if not t._online(c,k):
            return 'Elektrik yok  /  İşlem bekliyor'
        q=d['out'].get(k)
        if part=='case':
            if d['hand']:
                if 'E' in buttons:
                    t.deposit(c,k)
                return 'E   /   Eldeki paketi kasete yerleştir'
            if q and not q[0]['bag']:
                if 'C' in buttons:
                    t.flush(k)
                    c.message('Kaset mühürlendi')
                elif not q[0]['sealed']:
                    self.lines=('C   Kısmi kaseti mühürle',)
                if getattr(c,'pipes',None) and c.pipes.connected(k) and q[0]['sealed']:
                    return 'Mühürlü kaset   /   '+c.pipes.status(k)
                return self.output(c,k,buttons)
            if q:
                return 'Önce hat çıkışındaki pulları al'
            if 'E' in buttons and c.g.bag:
                batch=list(c.g.bag.elements())
                if t.feed(c,batch,k,False,False):
                    c.g.bag.clear()
                    t.flush(k)
                    c.message('Kaset hazır  /  Kontrolsüz pullar')
            return 'E   /   Çantadaki pulları kasete yükle' if c.g.bag else 'Boş kaset  /  Pul bekleniyor'
        # Desk has its own short outlet. A floor line uses the separator or cassette port.
        parked=d.get('parked',{}).get(k)
        if bool(parked)!=bool(d['hand']):
            if 'R' in buttons:
                t.rack(c,k)
                return ''
            self.lines+=((f"R   Kaseti geri al ({parked['n']})" if parked else 'R   Kaseti burada beklet'),)
        if q and not d['hand'] and (k=='desk' or part==q[0].get('port')):
            if 'O' in buttons:
                t._collect(c,k)
                return ''
            self.lines+=(f"O   Çıkıştan {q[0]['n']} pul al",)
        if part=='sorter':
            return self.sort(c,k,buttons)
        local=d.get('counter','desk')==k
        if k!='desk':
            if 'M' in buttons:
                c.factory.toggle_raw(k)
            skip=c.factory.data['lines'][k]['raw']
            self.lines+=('M   Hat kontrolünü aç' if skip else 'M   Kontrolü atla  ·  İl pulu kaybı riski',)
        waiting=d['waiting'] or d['queue']
        tier=level(c,k,'sorter')
        # Before automatic sorters are installed the floor checker has a hand drawer.
        raw=sum(c.g.bag.values()) or sum(len(b['raw']) for b in t._carrying())
        if k!='desk' and 0<=tier<3:
            held=t._carrying()
            checked=any(sum(b['plain'])+sum(b.get('released',())) for b in held)
            if (local and d['waiting']) or (not raw and (sum(t._pool(k)) or checked)):
                return self.sort(c,k,buttons)
        if tier<0 and sum(t._pool(k)):
            if 'X' in buttons:
                t._transfer(c,place=k)
                return ''
            self.lines+=('X   Kontrol edilen pulları mühürle',)
        if waiting:
            if not local:
                other=d.get('counter','desk')
                return 'Kontrol bekliyor  /  '+('Gişe 2' if other=='desk' else other)
            if d['waiting']:
                return 'Tasnif çekmecesi  /  Pulu elle ayır'
            return f"Kontrol sürüyor  /  {len(d['queue'])} pul"
        if 'E' in buttons:
            t._inspect_bag(c,k)
        return f'E   /   Kontrol et  ·  {raw} pul' if raw else 'Kontrol  /  Çanta boş'

    def sort(self,c,k,buttons):
        t=c.trade
        d=t.data
        tray=t._pool(k)
        here=d.get('counter','desk')==k
        if here and d['waiting']:
            motif=MOTIFS[d['waiting'][0]]
            if 'E' in buttons:
                t._sort_one(c,k)
            return f"E   /   {motif} pulunu ayır  ·  {len(d['waiting'])} bekliyor"
        incoming=sum(sum(b['plain'])+sum(b.get('released',())) for b in t._carrying())
        if incoming and k!='till' and sum(tray)<TRADE['buffer'][level(c,k,'sorter')]:
            if 'O' in buttons or (not sum(tray) and 'E' in buttons):
                t.unload_checked(c,k)
                return ''
            if not sum(tray):
                return f'E   /   {incoming} kontrol edilmiş pulu çekmeceye al'
            self.lines+=(f'O   {incoming} pulu çekmeceye al',)
        if not sum(tray):
            if d['hand']:
                return 'Kontrolsüz pulları kontrol cihazına götür'
            return 'Tasnif  /  Önce pul kontrolü yap'
        if not d['started']:
            if 'E' in buttons:
                t._sort_one(c,k)
            return 'E   /   İlk pulu ayır ve teleksi başlat'
        self.motif=(self.motif+int('Right' in buttons)-int('Left' in buttons))%len(MOTIFS)
        i=self.motif
        if 'Up' in buttons:
            t._set_step()
        if 'E' in buttons:
            t._adjust(k,i)
        if 'Y' in buttons:
            t._select[k]=tray.copy()
        if 'C' in buttons:
            t._select.pop(k,None)
        chosen=t._selection(k)
        action='Teklifi gör' if k=='till' else 'Mühürle'
        self.lines+=('← →  Motif    ↑  Adet    Y  Tümü    C  Temizle    X  '+action+f' ({sum(chosen)})',)
        jobs=[j for j in d['jobs'] if j['need']!=j['reserved']]
        if jobs:
            self.job=(self.job+int('Down' in buttons))%len(jobs)
            job=jobs[self.job]
            missing=_group([a-b for a,b in zip(job['need'],job['reserved'])])
            self.lines+=(f"↓  #{job['id']:03d}   {missing}    Enter  Siparişe ayır",)
            if 'Enter' in buttons:
                t._transfer(c,job,k)
                return ''
        if k=='till':
            self.lines+=('Sağ tık  Kasaya dön',)
        if 'X' in buttons:
            t._transfer(c,place=k)
            if c.page:
                self.till=False
            return ''
        return f'E   /   {MOTIFS[i]}   {chosen[i]} / {tray[i]}   (+{t._step})'


