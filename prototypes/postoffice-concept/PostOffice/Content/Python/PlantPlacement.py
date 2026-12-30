# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk put a purchased machine on the visible floor with no phantom installation?
"""A camera ray and a private draft. Commit is the only permanent move."""
import json
import math
from pathlib import Path
from FloorPlan import C,UNITS,LINKS,defaults
from PlantAccess import FIRST,physical

CONFIG=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))


def aim(frame,eye,look,angle,fine=False):
    """Project to floor, including reflected bays, and snap the position locally."""
    dx,dy,dz=look
    distance=eye[2]/max(.01,-dz)
    reach=max(.001,math.hypot(dx,dy))
    distance=max(CONFIG['near']/reach,min(CONFIG['far']/reach,distance))
    x,y=frame.local((eye[0]+distance*dx,eye[1]+distance*dy))
    step=CONFIG['fine'] if fine else C['precise']
    return [round(x/step)*step,round(y/step)*step,angle%360]


def name(origin):
    """Use the same public room and lane numbers on both floors."""
    n,i=map(int,origin.split(':'))
    return ('Salon' if not n else f'Oda {n:02d}')+f'   /   Hat {i+1}'


def courier_busy(c,origin):
    """Do not move the cabinet under a courier, even when stock is in transit."""
    d=c.seller.data
    return d.get('origin')==origin and d.get('mode') not in ('idle','home')


class Placement:
    def __init__(self,c):
        self.c=c
        self.active=False
        self.pose=None
        self.reason=''
        self.dropped=()
        self.source=None
        self.restore_menu=None

    def menu(self,page):
        """Offer a local installation without binding a purchase to the current room."""
        if page in ('placing','sever'):
            return self._panel(page)
        c=self.c
        origin=c.factory.current(c)
        frame=c.floor._frames[origin]
        lines=[]
        def change():
            c.lane=1-c.lane
        if page.startswith('setup/'):
            k=page.split('/')[1]
            lines=[('Şimdi yerleştir',lambda:self.start(origin,k)),
                   ('Sonra kur   /   Vardiya menüsünden',lambda:c.go(None))]
            if frame.n and frame.r['lanes']==2:
                lines.append(('Diğer hatta geç',change))
            lines.extend([(name(origin),None),('Her hatta bir kez kurabilirsin',None),
                          ('Taşıma ve kurulum ücretsiz',None)])
            return UNITS[k][0]+'   /   Satın alındı',lines
        for k in FIRST:
            label=UNITS[k][0]
            if physical(c,k):
                verb='Taşı' if c.installed(origin,k) else 'Kur'
                lines.append((label+'   /   '+verb,lambda k=k:self.start(origin,k)))
            else:
                lines.append((label+'   /   Defter',lambda k=k:c.go('item/'+k)))
        if frame.n and frame.r['lanes']==2:
            lines.append(('Diğer hatta geç',change))
        if not c.floor.terminal_clear(origin):
            return name(origin)+'   /   Boru önünü boşalt',lines
        return name(origin)+'   /   Makineler',lines

    def start(self,origin,key):
        """Begin an uncommitted 3D move. Fixtures and remote lines are never offered."""
        c=self.c
        f=c.floor
        if (self.active or key not in FIRST or origin not in c.lanes or
                f._frames[origin].n!=c.g.active or not physical(c,key)):
            return False
        if not c.can_move_line(origin):
            c.message('Önce hattı durdur ve boşalt, teslimatın dönüşünü bekle')
            return False
        editing=(c.page or '').startswith('floor') and f._edited==origin and f._draft is not None
        self.restore_menu=(c.page,c.cursor,list(c.history),f._draft) if editing else None
        self.source=f._draft if editing else f.plan(origin)
        self.origin=origin
        self.key=key
        self.angle=self.source['units'][key][2]
        self.moving=c.installed(origin,key)
        self.frozen=False
        self.detail=False
        self.step=CONFIG['fine']
        self.active=True
        self.pose=None
        self.reason=''
        self.dropped=()
        self.stamp=None
        c.lane=f._frames[origin].i
        c.go(None)
        c.g.ui=True
        f._draft=None
        f._draw=None
        self.update()
        return True

    def _close(self,cancel=False):
        c=self.c
        self.active=False
        self.pose=None
        c.floor._draw=None
        if c.page:
            c.go(None)
        if cancel and self.restore_menu and c.g.active==c.floor._frames[self.origin].n:
            page,cursor,history,draft=self.restore_menu
            c.floor._draft=draft
            c.go(page)
            c.history,c.cursor=history,cursor
        self.restore_menu=None
        self.source=None

    def update(self,force=False):
        """Keep production, collision and autosaves at the previous valid pose."""
        c=self.c
        f=c.floor
        frame=f._frames[self.origin]
        g=c.g
        if not self.frozen:
            self.pose=aim(frame,g.eye,g.look,self.angle)
        stamp=tuple(self.pose),round(g.eye[0]/5),round(g.eye[1]/5)
        if not force and stamp==self.stamp:
            return
        self.stamp=stamp
        c.placing=self.origin,self.key
        try:
            self.draft,self.dropped,self.reason=f.preview_move(self.origin,self.key,self.pose,self.source)
        finally:
            c.placing=None

    def control(self,buttons,held):
        """Pick the floor once. Subsequent mouse motion only moves the cursor."""
        if self.c.g.active!=self.c.floor._frames[self.origin].n or 'Tab' in buttons:
            self.cancel()
        elif 'RightMouseButton' in buttons:
            self.back()
        elif not self.frozen:
            self.update()
            if buttons.intersection(('E','LeftMouseButton')):
                self.frozen=True
                self.c.go('placing')
        return ''

    def cancel(self):
        if self.active:
            self._close()
            self.c.message('Yerleştirme iptal edildi')

    def back(self):
        if self.c.page=='sever':
            self.c.back()
        elif self.detail:
            self._details()
        elif self.frozen:
            self.frozen=False
            self.c.go(None)
            self.update()
        else:
            self._close(True)
            self.c.message('Yerleştirme iptal edildi')

    def _details(self):
        self.detail=not self.detail
        self.c.cursor=0

    def _turn(self,direction):
        frame=self.c.floor._frames[self.origin]
        self.angle=(self.angle+direction*C['angle']*(-1 if frame.reflect else 1))%360
        self.pose[2]=self.angle
        self.update()

    def _step(self):
        self.step=C['precise'] if self.step==CONFIG['fine'] else CONFIG['fine']

    def _shift(self,right,forward):
        """Nudge along the nearest cardinal axes from the clerk's viewpoint."""
        f=self.c.floor._frames[self.origin]
        x,y=self.c.g.look[:2]
        yaw=round(math.degrees(math.atan2(y,x))/90)*90
        from FloorPlan import rotate
        a,b=rotate(forward*self.step,right*self.step,yaw)
        u,v=f.world(*self.pose[:2])[:2]
        self.pose[:2]=[round(n) for n in f.local((u+a,v+b))]
        self.update()

    def _suggest(self):
        self.pose=defaults(self.origin)['units'][self.key][:]
        self.angle=self.pose[2]
        self.update()

    def _panel(self,page):
        title=UNITS[self.key][0]+f'   /   {self.angle}°'
        if page=='sever':
            return 'Bantları ayır ve yerleştir',[
                ('Geri dön',self.back),
                ('Ayırmayı onayla',lambda:self._place(self.dropped)),
                *[(LINKS[k][0]+' bandı ayrılacak',None) for k in self.dropped]]
        if self.detail:
            x,y=self.pose[:2]
            return f'İnce ayar   /   {x}, {y} cm',[
                ('Sola',lambda:self._shift(-1,0)),('Sağa',lambda:self._shift(1,0)),
                ('İleri',lambda:self._shift(0,1)),('Geri',lambda:self._shift(0,-1)),
                (f'Adım   /   {self.step} cm',self._step),('Ayara dön',self._details),
                (self.reason or 'Konum uygun',None)]
        verb='Taşı' if self.moving else 'Yerleştir'
        if self.dropped:
            verb='Ayrılacak bantları incele'
        return title,[
            (verb,self._place if not self.reason else None),
            ('Sola 15°',lambda:self._turn(-1)),('Sağa 15°',lambda:self._turn(1)),
            ('İnce ayar',self._details),('Önerilen konum',self._suggest),
            ('Konumu yeniden seç',self.back),('İptal',self.cancel),
            (self.reason or ('Bağlantı değişecek' if self.dropped else 'Konum uygun'),None)]

    def _place(self,approved=()):
        c=self.c
        f=c.floor
        if c.g.active!=f._frames[self.origin].n:
            self.cancel()
            return
        self.update(force=True)
        if self.reason:
            if c.page=='sever':
                self.back()
            return
        if self.dropped and approved!=self.dropped:
            c.go('sever')
            return
        if not c.can_move_line(self.origin):
            c.message('Hat çalışıyor veya teslimat sürüyor')
            return
        c.placing=self.origin,self.key
        try:
            self.reason=f.commit(self.origin,self.draft)
        finally:
            c.placing=None
        if self.reason:
            c.message(self.reason)
            return
        pending=c.unplaced.get(self.key,[])
        if self.origin in pending:
            pending.remove(self.origin)
        f._dirty()
        self._close()
        c.g.sound('TillLatch',.26)
        c.message(UNITS[self.key][0]+'   /   Yerleştirildi')
        c.save_delay=.1

    def labels(self):
        head=UNITS[self.key][0]+'    ·    '+name(self.origin)+f'    ·    {self.angle}°'
        return head,self.reason or 'Sol tık veya E   /   Konumu seç','Tıklayınca ince ayar açılır   ·   Sağ tık   İptal'

