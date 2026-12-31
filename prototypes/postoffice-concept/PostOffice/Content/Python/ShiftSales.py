# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is a trip to the adjacent counter worth a one-stamp sale?
# Date: 2026-12-29
"""Service window 1. The mechanical till presents a quote before taking payment."""
import math
from ShiftPress import ease
import FollowGuide
from ShiftRoute import put, show
from ShiftTill import Till, CAPACITY
from ShiftTillArt import Motion, TRAY
from TillBundles import Tray

FOCUS=(TRAY[0],TRAY[1]-63.,-28.,90.)
APPROACH=.31
RETURN=.27
PAYMENT=.85


class Sales:
    def __init__(self,game):
        self.till=Till(game.bag,game.stock)
        self.mechanism=Motion(game.actors,put,show)
        self.paper=game.actors['tillstamp']
        self.paper.set_actor_enable_collision(False)
        show(self.paper,False)
        self.tray=Tray(self.paper,put,show)
        self.state='idle'
        self.age=0.
        self.paid=0
        self.armed=False
        self.ticket=None
        self.dial=0
        self.mechanism.pose(0.,0)

    def _display(self,g,opening,amount):
        """Keep the original drawer animation and update its four number wheels."""
        self.mechanism.pose(opening,amount)
        if not self.till.campaign or self.dial==amount:
            return
        self.dial=amount
        import unreal as u
        digits=f'{amount:04d}' if amount<=9999 else '999+'
        for i,digit in zip((0,1,2,4 if amount else 3),digits):
            g.actors['desktilldial'+str(i)].get_component_by_class(u.TextRenderComponent).set_text(digit)

    @property
    def busy(self):
        return self.state!='idle'

    def _enter(self,state):
        self.state=state
        self.age=0.

    def _near(self,g):
        offset=tuple(x-y for x,y in zip(TRAY,g.eye))
        distance=math.hypot(*offset)
        return (g.eye[1]<224 and distance<154 and
                sum(a*b for a,b in zip(offset,g.look))>.38*distance)

    def step(self,g,dt,buttons,held):
        """Return None to leave all non-sale controls to the original game."""
        t=self.till
        c=t.campaign
        if not self.busy:
            self.tray.rest(g,c)
            if not self._near(g):
                return None
            count=c.trade.at_counter(c) if c else t.count
            if not count:
                if c and c.trade.data['hand']:
                    return 'Tab  /  Kaset deposu  /  Sipariş kasetini gişeye bırak'
                return 'GISE 1    /    Çantada pul yok'
            if 'E' not in buttons:
                if c and count>t.count:
                    return 'GİŞE 1    /    E   Çanta ve teslimat  •  %d pul'%count
                return 'GISE 1    /    E   Teklifi gör'
            if t.count and not t.begin():
                return None
            if c:
                g.ui=True  # Always expose prices and unchecked-stamp warnings.
            self.ticket=c.trade.receipt(c) if c else None
            p=g.pawn.get_actor_location()
            g.view_start=(p.x,p.y,p.z,g.pitch,g.yaw)
            g.pc.set_ignore_move_input(True)
            g.pc.set_ignore_look_input(True)
            self.armed=False
            self.paid=0
            self._enter('focus')
            if self.ticket:
                # The advertised sample may only show a verified motif.
                stamp=next((i for i,n in enumerate(self.ticket['plain']) if n),0)
            else:
                stamp=next(k for k,n in g.bag.items() if n>0)
            self.tray.start(g,c,self.ticket,stamp)
            g.sound('PaperLift',.24)

        self.age+=dt
        if self.state in ('focus','quote') and 'RightMouseButton' in buttons:
            self.back_from=ease(min(1.,self.age/APPROACH)) if self.state=='focus' else 1.
            t.cancel()
            self.ticket=None
            self._enter('cancel')
        if self.state=='focus':
            frac=ease(min(1.,self.age/APPROACH))
            g.frame_press(frac,FOCUS)
            self.tray.present(frac)
            if self.age>=APPROACH:
                self._display(g,0.,self.ticket['total'] if self.ticket else t.offer)
                self._enter('quote')
            return 'GISE 1    /    PUL ALIM'
        if self.state=='quote':
            # A click or E must be released before a new edge can confirm the visible quote.
            if 'E' not in held:
                self.armed=True
            if self.armed and 'E' in buttons:
                if self.ticket:
                    self.paid=c.trade.settle(c,self.ticket)
                    if self.paid:
                        FollowGuide.paid(c,self.ticket)
                    t.cancel()
                    self.ticket=None
                    if not self.paid:
                        c.message('Teklif değişti  /  Tekrar kontrol et')
                else:
                    self.paid=t.confirm()
                if self.paid:
                    self._enter('paid')
                    g.sound('TillLatch',.38)
                else:
                    self.back_from=1.
                    self._enter('cancel')
            else:
                if self.ticket:
                    rates='Toplu %%%d   Seri %%%d   Set %%%d'%self.ticket['rates']
                    if self.ticket.get('mastery'):
                        rates+='   Ustalık %%%d'%self.ticket['mastery']
                    return rates+'    E Sat   Sağ tık Vazgeç'
                return 'E    SAT          SAG TIK    VAZGEÇ'
        if self.state=='paid':
            part=min(1.,self.age/.17)
            self.tray.pay(ease(part))
            opened=ease(min(1.,self.age/.20,max(0.,(PAYMENT-self.age)/.23)))
            self._display(g,opened,self.paid)
            if self.age>=PAYMENT:
                self._enter('return')
            return 'ÖDEME     +%d PARA'%self.paid
        if self.state in ('return','cancel'):
            back=1.-ease(min(1.,self.age/RETURN))
            if self.state=='cancel':
                back*=self.back_from
                self.tray.present(back)
            g.frame_press(back,FOCUS)
            if self.age>=RETURN:
                self.tray.clear()
                self.tray.rest(g,c)
                self._display(g,0.,0)
                g.release_camera()
                self._enter('idle')
            return ('Teklif iptal edildi' if c else 'Pul çantada') if not self.paid else '+%d PARA'%self.paid

    def hud(self,g):
        """The same notice is used for every quote, independent of rarity."""
        t=self.till
        wallet='ÇANTA   %d/%d      PARA   %s'%(t.count,t.capacity,format(t.money,',').replace(',','.'))
        # Leave the original flight path to the stamp counter unobstructed.
        g.card('wallet',wallet if g.ui and g.furnished and not g.flying else '',13.45,7.43,12.15)
        quote=self.state=='quote' and g.ui
        if quote and self.ticket:
            q=self.ticket
            summary='%d PUL   /   BONUS +%d   /   %d PARA'%(q['n'],q['bonus'],q['total'])
            if q['carry']:
                summary+='   /   Devir %d/100'%q['carry']
            g.card('quote',summary,0.,-5.77,25.)
            detail=('%d kontrolsüz  /  Özel pulu bu tur kaybedebilirsin.'%q['unknown'] if q['unknown']
                    else 'Tümü kontrollü  /  Siparişe ayrılan pullar hariç')
            g.card('risk',detail,0.,-7.51,25.)
            return
        g.card('quote','PUL ALIM     /     %d PUL     /     %d PARA'%(t.count,t.offer)
               if quote else '',0.,-5.77,25.)
        g.card('risk','Kontrolsüz satarsan özel pulu bu tur kaybedersin.'
               if quote else '',0.,-7.51,25.)
