# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk authorize a room locally and route only its sealed cases?
"""The desk offers information and local switches, never remote stock or payments."""
from Pneumatic import CONFIG
from Progression import _num

# Recess between Gişe 1 and the two rear counters. The baseboard starts at Y=351.
HUB=(897.,305.,-90.)
HUB_SCALE=(1.,.93,1.)


def title(k):
    if k=='hub':
        return 'Merkezi satış makinesi'
    n,lane=map(int,k.split(':'))
    return ('Salon' if not n else f'Oda {n:02d}')+f'  /  Boru {lane+1}'


def prompt(c,k,buttons):
    if 'E' in buttons:
        c.go('pipe/'+k)
        return ''
    state='Merkez kurulmadı'
    if c.level('central')>=0:
        if k=='hub':
            state=f"Kademe {c.level('central')+1}   ·   {c.value('central')} pul/sn"
        elif not c.pipes.paid(c.g.active):
            state=_num(CONFIG['fee'])+' P'
        else:
            state=c.pipes.status(k)
    return 'E   /   '+title(k)+'   ·   '+state


def _open(c,n):
    if c.pipes.paid(n) or n!=c.g.active:
        return
    if c.pipes.connect(n):
        c.g.sound('TillLatch',.36)
        c.go(None)


def _switch(c,k,on):
    why=c.floor.set_tube(k,on)
    c.go(None)
    if why:
        c.message(why)
        return
    c.g.sound('TillLatch',.3)
    c.message('Kaset bandı bağlandı' if on else 'Kaset bandı ayrıldı')


def menu(c,k):
    net=c.pipes
    d=net.data
    level=c.level('central')
    fee=_num(CONFIG['fee'])+' P'
    book=('Defteri aç  /  Merkezi satış makinesi',lambda:c.go('item/central'))
    if level<0:
        return title(k),[book,('Salon hattı makineye dahil',None),
                         ('Her oda için tek seferlik '+fee,None),
                         ('Bağlantı için kaset dolumu ve konveyör gerekir',None)]
    if k=='hub':
        size=CONFIG['slots'][level]
        active=len(d['paid'])-1
        load=c.factory.load(0)
        power=c.factory.capacity(0)
        msg='Salon panosu kapalı' if not c.factory.powered(0) else 'Salon panosu'
        return title(k),[
            ('Defteri aç  /  Makine kademeleri',book[1]),
            (f"Kademe {level+1} / 4     ·     {c.value('central')} pul/sn",None),
            (f"{msg}   {load} / {power} güç",None),
            (f"Oda bağlantısı   {active} / 14     ·     Salon ücretsiz",None),
            (f"Yolda ve sayımda   {len(d['queue'])} / {size} kaset",None),
            (f"Dönen boş kaset   {len(d['returns'])}",None),
            (f"Sayılan   {_num(d['sold'])} pul   /   {_num(d['cycles'])} kaset",None),
            ('Hattı odadaki vanadan aç  /  '+fee,None)]
    n,lane=map(int,k.split(':'))
    if not net.paid(n):
        action=('Oda hattını aç   /   '+fee,lambda:_open(c,n))
        extra='Bu odadaki iki giriş de açılır' if f'{n}:1' in c.lanes else 'Yalnız bu odanın hattını açar'
        rows=[action,('Tek seferlik bağlantı ücreti',None),(extra,None),
              ('Sonra kaset bandını buradan bağla',None)]
        if c.money<CONFIG['fee']:
            rows[0]=('Eksik   /   '+_num(CONFIG['fee']-c.money)+' P',None)
        return title(k),rows
    on=net.connected(k)
    rows=[]
    for unit,label in (('case','Kaset dolumu'),('belt','Konveyör')):
        if c.level(unit)<0:
            rows.append(('Defteri aç  /  '+label,lambda unit=unit:c.go('item/'+unit)))
        elif unit=='case' and hasattr(c,'installed') and not c.installed(k,unit):
            rows.append(('Kaset dolumunu yerleştir',lambda:c.placement.start(k,'case')))
    if not rows:
        if on and (net.busy(k) or not c.can_move_line(k)):
            rows.append(('Ayırmak için hattı durdur ve boşalt',None))
        else:
            rows.append(('Kaset bandını ayır' if on else 'Kaset bandını bağla',
                         lambda:_switch(c,k,not on)))
    wait=str(CONFIG['interval'][level]).replace('.',',')
    if on:
        rows.append((net.status(k),None))
    rows.extend([('Salon hattı dahil' if not n else 'Bu odanın bağlantısı ödendi',None),
                 (f'Gönderim   /   {wait} sn arayla    ·    +1 güç',None),
                 ('Kısmi kaseti dolum çıkışında mühürle',None),
                 ('Kontrolsüz pullar normal değerden satılır',None),
                 ('Ödeme merkezde sayımdan sonra yapılır',None)])
    return title(k),rows

