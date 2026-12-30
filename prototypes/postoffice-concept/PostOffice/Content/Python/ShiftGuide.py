# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a new clerk complete one sale without assistance or a forced path?
"""Observe the existing manual cycle. No input, inventory, camera or phase writes."""
import json
import math
from pathlib import Path

import ShiftPress as P
from ShiftTillArt import TRAY as TILL
from StampStock import is_wonder

SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'Tutorial'/'GuideCards.json'
CARDS={row[0]:row for row in json.loads(SOURCE.read_text(encoding='utf-8'))}
CELLS={key:i for i,key in enumerate(CARDS)}
COMPLETE_TIME=3.


def marker(g,goal):
    """Project into the HUD's 21 cm plane, with safe margins for existing status bars."""
    if goal is None:
        return None
    target,name=goal
    x,y,z=(a-b for a,b in zip(target,g.eye))
    yaw,pitch=map(math.radians,(g.yaw,g.pitch))
    along=x*math.cos(yaw)+y*math.sin(yaw)
    side=y*math.cos(yaw)-x*math.sin(yaw)
    depth=along*math.cos(pitch)+z*math.sin(pitch)
    up=z*math.cos(pitch)-along*math.sin(pitch)
    if depth<=.001 or abs(side)>.82*depth:
        return ('right',17.4,0.) if side>=0 else ('left',-17.4,0.)
    h=21.*side/depth
    # The till's tray is below both its dial and its sign.
    v=21.*up/depth+(4.3 if name=='pinTill' else 1.8)
    return name,h,max(-6.45,min(v,3.25 if h<-4. or h>5.6 else 5.6))


class Guide:
    """One lesson per live session. Cancellations automatically reveal the correct step."""
    def __init__(self):
        self.done=False
        self.until=0.
        self.cue=self.goal=None
        self.step=0
        self.visible=False

    def update(self,g):
        """Resolve AFTER control so the guide never pre-empts the last required edge."""
        if not self.done and g.sale.state=='paid' and g.sale.paid>0 and g.till.money>=g.sale.paid:
            self.done=True
            self.until=g.clock+COMPLETE_TIME
        self.goal=self.cue=None
        if g.ui and g.furnished and not getattr(getattr(g,'campaign',None),'page',None):
            if self.done:
                if g.clock<self.until and not g.order:
                    self.cue='complete'
            else:
                self.cue=self._cue(g)
        self.visible=bool(self.cue)
        self.step=CARDS[self.cue][1] if self.cue else 0

    def _point(self,cue,position,name):
        self.goal=(position,name)
        return cue

    def _cue(self,g):
        phase=g.press.phase
        if g.order:
            if g.peeled or phase in ('archive','dispatch','shred','restore'):
                return 'archived' if is_wonder(g.stamp) else 'dispatch'
            if phase=='carry':
                if not g.press.released and g.was.intersection({'E','LeftMouseButton'}):
                    return 'releasePlace'
                if g.eye[1]<P.FRONT and math.dist(P.TRAY,g.eye)<P.REACH:
                    return self._point('place',P.TRAY,'pinTray')
                return self._point('carry',P.TRAY,'pinDesk')
            if phase=='place':
                return 'placing'
            if phase=='tray':
                if g.eye[1]<P.FRONT and math.dist(P.BED,g.eye)<P.REACH:
                    return self._point('tray',P.BED,'pinPress')
                return self._point('returnPress',P.BED,'pinDesk')
            if phase in ('focus','feed'):
                return 'feed'
            if phase=='lever':
                return 'lever' if g.press.released else 'releaseLever'
            if phase in ('closing','heating','opening','lift'):
                return 'heating'
            if phase=='peel':
                if not g.ready:
                    return 'releasePeel'
                return 'resume' if 0.<g.drag<1. and not g.was.intersection({'E','LeftMouseButton'}) else 'peel'

        if g.sale.state=='quote':
            return 'confirm' if g.sale.armed else 'releaseSale'
        if g.sale.state=='focus':
            return 'quote'
        if g.sale.state=='cancel':
            return 'cancel'
        if g.till.count:
            if not g.active and g.sale._near(g):
                return 'offer'
            return self._point('cashier',TILL,'pinTill')
        target=g.find()
        if target and not (not g.active and g.sale._near(g)):
            lane,i=target
            if lane is None:
                return self._point('take',P.STACK,'pinStack')
            pos=lane.stock[i][0][1].get_actor_location()
            return self._point('take',(pos.x,pos.y,pos.z),'pinStack')
        if g.intro:
            return self._point('desk',P.STACK,'pinDesk')
        return 'stack'
