# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does aiming at an inlet always deposit, and aiming at an outlet only collect?
"""One physical action per input edge. The factory and trade queues own every item."""
from CampaignFactory import HOPPER
from PlantAccess import level

TAKE='E   /   '


def _mail(c,k,pressed):
    n=c.hands.count(c)
    if not n:
        return 'Isıtıcı girişi  /  Önce istiften zarf al'
    b=c.factory.data['lines'][k]
    if b['drain']:
        return 'Hat boşaltılıyor'
    if len(b['hopper'])+n>HOPPER[c.level('heater')]:
        return 'Isıtıcı haznesi dolu'
    if pressed:
        c.factory.unload(c,k)
    return TAKE+f'Isıtıcıya {n} zarf bırak'


def _give(c,p,held,n,pressed):
    if held!=p.item:
        return 'Ayırıcıya sıcak zarf getir' if p.item=='warm' else 'Öğütücüye boş zarf getir'
    f=c.factory
    k=p.origin
    b=f.data['lines'][k]
    if b['drain']:
        return 'Hat boşaltılıyor'
    used=len(b['ready']) if held=='warm' else b['waste']
    amount=min(n,HOPPER[c.level(p.unit)]-used)
    if amount<=0:
        return 'Hazne dolu  /  Sağ tıkla çıkışa geri bırak'
    if not f._near(k,p.unit):
        return 'Girişe biraz daha yaklaş'
    if pressed:
        f.give(k)
    label='Ayırıcıya' if held=='warm' else 'Öğütücüye'
    return TAKE+f'{label} {amount} zarf bırak'


def _take(c,p,pressed):
    f,k=c.factory,p.origin
    warm=p.item=='warm'
    stock=f.data['lines'][k][p.item]
    n=len(stock) if warm else stock
    name='Sıcak zarf' if warm else 'Boş zarf'
    if not n:
        linked=c.floor.route(k)['heat' if warm else 'mill']
        return name+('  /  Bant bağlı' if linked else ' çıkışı boş')
    if not f._near(k,'warm' if warm else 'waste'):
        return 'Yerdeki çıkışa yaklaş'
    if pressed:
        f.take(k,p.item)
    return TAKE+f'{name} al  ·  {n} / {f.floor_limit()}'


def _input(c,p,pressed):
    t,k=c.trade,p.origin
    d=t.data
    held=t._carrying()
    bag=sum(c.g.bag.values())
    if p.unit=='checker':
        if d['waiting'] or d['queue']:
            if d.get('counter','desk')!=k:
                return 'Önce diğer cihazdaki kontrolü tamamla'
            if d['waiting']:
                return 'Tasnif çekmecesinde pul bekliyor'
            return f"Kontrol sürüyor  ·  {len(d['queue'])} pul"
        count=bag or (len(held[0]['raw']) if held else 0)
        if not count:
            return 'Kontrol girişi  /  Kontrolsüz pul getir'
        if pressed:
            t._inspect_bag(c,k)
        return TAKE+f'Kontrole bırak  ·  {count} pul'
    if p.unit=='sorter':
        count=sum(held[0]['plain'])+sum(held[0].get('released',())) if held else 0
        if not count:
            return 'Tasnif girişi  /  Kontrol edilmiş pul getir'
        if pressed:
            t.unload_checked(c,k)
        return TAKE+f'Tasnife bırak  ·  {count} pul'
    if held:
        if not c.factory._near(k,'case'):
            return 'Kaset girişine yaklaş'
        if pressed:
            t.deposit(c,k)
        return TAKE+'Eldeki paketi kasete yerleştir'
    if not bag:
        return 'Kaset girişi  /  Pul veya paket getir'
    if pressed:
        if t.feed(c,c.g.bag.elements(),k,False,False):
            c.g.bag.clear()
            t.flush(k)
            c.message('Kaset hazır  /  Kontrolsüz pullar')
        else:
            c.message('Önce kaset çıkışını boşalt')
    return TAKE+f'Kasete yükle  ·  {bag} kontrolsüz pul'


def _output(c,p,pressed):
    t,k=c.trade,p.origin
    d=t.data
    queue=d['out'].get(k)
    if queue:
        box=queue[0]
        where=box.get('port','separator' if box['bag'] else 'case')
        if where==p.unit:
            n=box['n']
            if p.unit=='case' and getattr(c,'pipes',None) and c.pipes.connected(k):
                if box['sealed']:
                    return 'Mühürlü kaset  /  Boru hattında'
                if pressed:
                    t.flush(k)
                return TAKE+f'Mühürle ve boruya gönder  ·  {n} pul'
            if box['bag'] and (c.g.bag or n>c.g.till.capacity):
                return 'Önce pul çantanı boşalt'
            verb='Pulları al' if box['bag'] else ('Kaseti al' if box['sealed'] else 'Mühürle ve al')
            if pressed:
                t._collect(c,k)
            return TAKE+f'{verb}  ·  {n} pul'
    if p.unit in ('sorter','checker'):
        tier=level(c,k,'sorter')
        waiting=d.get('counter')==k and d['waiting']
        count=sum(d['store'].get(k,()))
        if p.unit=='sorter' or 0<=tier<3:
            if pressed:
                c.ports.sort(k)
            return TAKE+('Bekleyen pulu ayır' if waiting else 'Tasnif çekmecesini aç')
        if tier<0 and count:
            if pressed:
                t._transfer(c,place=k)
            return TAKE+f'Kontrollü pulları paketle  ·  {count} pul'
        if count or waiting:
            return 'Pulları tasnif makinesinden al'
    return 'Kaset çıkışı boş' if p.unit=='case' else 'Pul çıkışı boş'


def action(c,port,pressed):
    """Preview without mutation, or commit only the operation named by the aimed part."""
    p=port
    f,k=c.factory,p.origin
    if not c.installed(k,p.unit) or int(k.split(':')[0])!=c.g.active:
        return 'Makine erişim dışında'
    held,n=f.carry()
    mail=c.g.order
    if mail and not (p.kind=='input' and p.item=='mail'):
        return 'Zarfı ısıtıcı girişine götür'
    if held and not (p.kind=='input' and p.item==held):
        return 'Sıcak zarfı ayırıcı girişine götür' if held=='warm' else 'Boş zarfı öğütücü girişine götür'
    if p.kind=='button':
        on=f.data['lines'][k]['on']
        if pressed:
            c.lane=int(k.split(':')[1])
            f.switch(k)
        return TAKE+('Hattı durdur' if on else 'Hattı çalıştır')
    if p.kind=='panel':
        if pressed:
            c.ports.panel(p)
        return TAKE+'Paneli aç'
    if p.kind=='input' and p.item=='mail':
        return _mail(c,k,pressed)
    if p.kind=='output' and c.trade.data['hand']:
        return 'Önce elindeki paketi bırak'
    if p.item in ('warm','paper'):
        if p.kind=='input':
            return _give(c,p,held,n,pressed)
        if p.kind=='output':
            return _take(c,p,pressed)
    if p.kind not in ('input','output'):
        return ''
    if not c.trade._online(c,k):
        return 'Elektrik yok  /  İşlem bekliyor'
    if pressed:
        c.save_delay=.1
    return _input(c,p,pressed) if p.kind=='input' else _output(c,p,pressed)
