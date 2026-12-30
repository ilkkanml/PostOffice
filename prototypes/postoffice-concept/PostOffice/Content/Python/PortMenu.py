# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk build a set without using arrows or letter shortcuts?
"""Layout shared by the projected ledger and its pointer hit test."""
import math
from CounterTrade import MOTIFS


def pads(c):
    t=c.trade
    key=c.ports.place
    chosen=t._selection(key)
    tray=t._pool(key)
    def adjust(i,sign):
        chosen=t._selection(key)
        chosen[i]=min(t._pool(key)[i],max(0,chosen[i]+sign*t._step))
    for i,label in enumerate(MOTIFS):
        z=3.98-1.62*i
        yield (-3,z,17,label+f'      {chosen[i]} / {tray[i]}',lambda j=i:adjust(j,1))
        yield (7,z,2.3,'-',lambda j=i:adjust(j,-1))
        yield (10.3,z,2.3,'+',lambda j=i:adjust(j,1))
    def take_all():
        t._select[key]=tray.copy()
    def submit():
        t._transfer(c,place=key)
        if c.page=='selection' and not sum(t._selection(key)):
            c.go(None)
    yield (-8.1,-2.87,6.8,f'Adet   {t._step}',t._set_step)
    yield (0.,-2.87,6.8,'Tümünü seç',take_all)
    yield (8.1,-2.87,6.8,'Temizle',lambda:t._select.pop(key,None))
    yield (-6.,-4.93,11.,'Siparişe ayır',lambda:c.go('assign_job'))
    yield (6.,-4.93,11.,('Teklifi gör' if key=='till' else 'Mühürle')+f'   ({sum(chosen)})',submit)
    yield (0.,-7.04,10.,'Geri',c.back)


def pointer(c,point,press):
    w,h=c.g.pc.get_viewport_size()
    if not point or not w or not h:
        return
    factor=w/(42.*math.tan(math.radians(c.g.cam.get_fov_angle()*.5)))
    x,z=(point[0]-w*.5)/factor,(h*.5-point[1])/factor
    for i,(cx,cz,width,label,fn) in enumerate(pads(c)):
        if abs(x-cx)<=width*.5 and abs(z-cz)<.68:
            if press:
                fn()
            return ('pad',i)


def draw(ledger):
    c=ledger.c
    where=c.ports.place
    ledger.rect(0,0,0,26.,17.55,'walnut',19.1)
    ledger.rect(1,0,0,25.5,17.1,'dark',19.)
    ledger.rect(2,0,6.92,25.5,3.26,'teal',18.8)
    ledger.rect(3,0,5.28,25.5,.05,'brass')
    title='Gişe 1   /   Seçili satış' if where=='till' else 'Pul tasnifi'
    ledger.text(0,title,0,7.49,23.,1.19)
    ledger.text(1,'Motif     /     Seçilen ve toplam pul',0,6.0,23.,.78)
    for i,(x,z,w,label,_) in enumerate(pads(c)):
        hot=ledger.hover==('pad',i)
        ledger.rect(4+i,x,z,w,1.34,'brass' if hot else 'teal' if i in (15,16) else 'ebony')
        ledger.text(2+i,label,x,z,w-.36,1.05 if label in ('-','+') else .9)

