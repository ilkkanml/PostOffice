# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk route a belt by aiming at both physical ports?
"""Typed conveyor selection. Use the same graph and draft as the floor editor."""
from copy import deepcopy
from FloorPlan import LINKS, UNITS, links_for
from PlantPlacement import name


OUTLETS={
    ('heater','warm'):{'separator':'heat'},
    ('separator','paper'):{'mill':'paper'},
    ('separator','stamp'):{'checker':'check','case':'case'},
    ('checker','stamp'):{'sorter':'sort','case':'case'},
    ('sorter','stamp'):{'case':'case'},
    ('case','case'):{'terminal':'tube'},
}
ITEMS={'warm':'Sıcak zarf','paper':'Boş zarf','stamp':'Pul','case':'Kaset'}


def unit_name(key):
    return 'Boru' if key=='terminal' else UNITS[key][0]


def connect(frame,base,owned,key,src,dst):
    """Avoid silently reassigning a downstream belt when its source changes."""
    draft=deepcopy(base)
    switches=draft['links']
    old=links_for(frame,base,owned)
    if key=='case':
        if src=='separator' and 'check' in old:
            switches['check']=False
        if src!='sorter' and 'sort' in old:
            switches['sort']=False
    switches[key]=True
    new=links_for(frame,draft,owned)
    for belt,pair in old.items():
        if belt!=key and new.get(belt)!=pair:
            switches[belt]=False
    return draft


class Ports:
    """Only a reviewed pair on a stopped local lane can publish a new belt."""
    def __init__(self,c):
        self.c=c
        self.active=False
        self.source=None
        self.reason=''
        self.dropped=()

    def _source_error(self,p):
        c=self.c
        if not p or p.kind not in ('socket','output') or (p.unit,p.item) not in OUTLETS:
            return 'Makinenin çıkışını seç'
        if p.origin not in c.floor._frames or c.floor._frames[p.origin].n!=c.g.active:
            return 'Aynı odada kal'
        if not c.installed(p.origin,p.unit):
            return 'Önce makineyi kur'
        if not c.can_move_line(p.origin):
            return 'Hattı durdur ve boşalt'
        return ''

    def _target_error(self,p):
        a=self.source
        if not p or p.kind!='input':
            return 'Bir giriş seç'
        if a.origin!=p.origin:
            return 'Aynı hattın girişini seç'
        if a.item!=p.item or p.unit not in OUTLETS[a.unit,a.item]:
            return ITEMS[a.item]+' için uygun giriş seç'
        c=self.c
        if p.unit=='terminal':
            return c.floor._locked(p.origin,c.floor._owned(p.origin))
        if not c.installed(p.origin,p.unit):
            return 'Önce makineyi kur'
        return ''

    def start(self,port=None):
        """Enter from the layout list or a socket. Never discard an edited plan."""
        c=self.c
        f=c.floor
        if self.active or getattr(getattr(c,'placement',None),'active',False):
            return False
        if c.level('belt')<0:
            c.message('Önce konveyörü satın al')
            return False
        if f._draft is not None and f._draft!=f.plan(f._edited):
            c.message('Önce yerleşimi uygula veya geri al')
            return False
        if port:
            reason=self._source_error(port)
            if reason:
                c.message(reason)
                return False
        self.active=True
        self.room=c.g.active
        self.source=port
        self.reason=''
        self.dropped=()
        c.go(None)
        c.g.ui=True
        f._draft=None
        f._draw=None
        return True

    def cancel(self):
        if self.active:
            self.active=False
            self.source=None
            self.dropped=()
            self.c.floor._draft=None
            self.c.floor._draw=None
            self.c.go(None)

    def back(self):
        c=self.c
        if c.page=='port_confirm':
            c.floor._draft=self.previous
            c.floor._draw=None
            c.back()
        elif c.page=='port_review':
            c.floor._draft=None
            c.floor._draw=None
            self.dropped=()
            self.reason=''
            c.go(None)
        elif c.page:
            c.back()
        elif self.source:
            self.source=None
            self.reason=''
        else:
            self.cancel()

    def control(self,buttons,held):
        c=self.c
        if c.g.active!=self.room or 'Tab' in buttons:
            self.cancel()
            return ''
        if 'RightMouseButton' in buttons:
            self.back()
            return ''
        p=c.ports.focus
        self.reason=(self._target_error(p) if self.source else self._source_error(p)) if p else ''
        if self.reason or not p or not buttons.intersection(('E','LeftMouseButton')):
            return ''
        if not self.source:
            self.source=p
        else:
            self._review(p)
        return ''

    def labels(self):
        if not self.source:
            return 'Konveyör',self.reason or 'Makine çıkışını seç','Sol tık veya E   ·   Sağ tık   İptal'
        src=self.source
        targets=' veya '.join(unit_name(k) for k in OUTLETS[src.unit,src.item])
        return (name(src.origin)+'   ·   '+unit_name(src.unit)+'   ·   '+ITEMS[src.item],
                self.reason or targets+' girişini seç','Sol tık veya E   ·   Sağ tık   Çıkışa dön')

    def _review(self,target):
        c=self.c
        f=c.floor
        src=self.source
        k=src.origin
        reason=self._source_error(src)
        if reason:
            c.message(reason)
            return
        key=OUTLETS[src.unit,src.item][target.unit]
        frame=f._frames[k]
        base=f.plan(k)
        owned=f._owned(k)
        f.route(k)
        self.was={link:pair[:2] for link,pair in f._paths[k].items()}
        self.pair=(src.unit,target.unit)
        self.linked=self.was.get(key)==self.pair
        draft=connect(frame,base,owned,key,*self.pair)
        if links_for(frame,draft,owned).get(key)!=self.pair:
            c.message('Önce '+unit_name(src.unit)+' girişini bağla')
            return
        self.original=base
        self.key=key
        f._draft=draft
        f._edited=k
        f._link=key
        f._index=-1
        f._draw=None
        c.lane=frame.i
        c.go('port_review')

    def _review_change(self,disconnect=False):
        f=self.c.floor
        origin=self.source.origin
        self.previous=f._draft
        draft=deepcopy(f._draft)
        frame=f._frames[origin]
        owned=f._owned(origin)
        if disconnect:
            draft['links'][self.key]=False
            # Removing inspection must not turn checked output into a raw sale route.
            pairs=links_for(frame,draft,owned)
            for key,old in self.was.items():
                if pairs.get(key)!=old:
                    draft['links'][key]=False
        new=links_for(frame,draft,owned)
        self.dropped=tuple(k for k,old in self.was.items() if new.get(k)!=old)
        f._draft=draft
        f._draw=None
        if self.dropped:
            self.c.go('port_confirm')
        else:
            self._commit()

    def _commit(self):
        c=self.c
        f=c.floor
        origin=self.source.origin
        reason=self._source_error(self.source)
        if f.plan(origin)!=self.original:
            self.cancel()
            c.message('Hat değişti, yeniden seç')
            return
        if not reason:
            reason=f.commit(origin,f._draft)
        if reason:
            c.message(reason)
            return
        label=LINKS[self.key][0]
        linked=f._draft['links'][self.key]
        self.cancel()
        c.save_delay=.1
        c.g.sound('TillLatch',.26)
        c.message(label+(' bandı bağlandı' if linked else ' bandı ayrıldı'))

    def menu(self,page):
        f=self.c.floor
        title=' → '.join(unit_name(k) for k in self.pair)
        if page=='port_confirm':
            return 'Ayrılacak bağlantılar',[
                ('Geri dön',self.back),('Onayla ve uygula',self._commit),
                *[(' → '.join(unit_name(k) for k in self.was[key]),None)
                  for key in self.dropped]]
        changed=f._draft!=self.original
        rows=[]
        if not self.linked or changed:
            rows.append(('Değişiklikleri uygula' if self.linked else 'Bandı bağla',self._review_change))
        rows.append(('Güzergâhı düzenle',lambda:f._select(self.c,self.key)))
        if self.linked:
            rows.append(('Bağlantıyı ayır',lambda:self._review_change(True)))
        rows.extend([('Başka giriş seç',self.back),('İptal',self.cancel),
                     (LINKS[self.key][0]+('   /   Bağlı' if self.linked else '   /   Yeni bağlantı'),None)])
        return title,rows
