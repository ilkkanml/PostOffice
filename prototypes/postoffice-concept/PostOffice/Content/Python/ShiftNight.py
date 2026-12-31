# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does a local interruption draw attention to a clue without stopping the shift?
# Date: 2026-12-29
"""One-shot beats. The clock belongs to the room, not to the simulation speed."""
import math
import ShiftLayout as L

SECONDS = {3:2., 5:4.5, 11:7., 14:8.5}


def in_view(n,x,y,dx,dy,mill):
    """Player position and horizontal look vector, in room coordinates."""
    if n==3:
        if not (275<y<595 and 130<x<640):
            return False
        target=(311,196)
    elif n==5:
        if not (mill and x<315 and 210<y<715):
            return False
        target=(8,410)
    elif n==11:
        if not (x>520 and 235<y<1110):
            return False
        target=(901,max(260,min(1030,y-148)))
    elif n==14:
        if y>=380 or abs(x-574)>273:
            return False
        target=(592,31)
    else:
        return False
    a,b=target[0]-x,target[1]-y
    return a*dx+b*dy > .72*math.hypot(a,b)


class Events:
    """A visit can end a beat early. An input, teleport or camera cut cannot start one."""
    def __init__(self):
        self.active=0
        self.elapsed=0.
        self.finished=set()

    def step(self,room,dt,ready):
        if self.active:
            self.elapsed+=dt
            if room!=self.active or self.elapsed>=SECONDS[self.active]:
                self.finished.add(self.active)
                self.active=0
        elif ready and room in SECONDS and room not in self.finished:
            self.active=room
            self.elapsed=0.


class Night:
    def __init__(self,game):
        import ShiftHauntArt, ShiftNightLights, ShiftNightFoley
        self.game=game
        self.events=Events()
        self.lights=ShiftNightLights.Lights(game)
        self.art=ShiftHauntArt.Props(game.actors)
        self.audio=ShiftNightFoley.Foley(game)
        self.torch_on=False
        self.room=0
        self.dwell=0.
        self.beats=(self.lights,self.art,self.audio)
        self.echoes=None
        if 'echo_pane0' in game.actors:
            from ShiftEcho import Echoes
            self.echoes=Echoes(game)

    def step(self,dt,buttons):
        g=self.game
        if ('F' if getattr(g,'campaign',None) else 'T') in buttons:
            self.torch_on=not self.torch_on
            self.audio.switch()
        # Keep the near-camera paper, press and cash drawer in their original light.
        close=g.order and g.press.phase!='carry'
        self.lights.torch(bool(self.torch_on and not (close or g.sale.busy or g.flying)),
                          g.eye,g.pitch,g.yaw)
        room=g.active if g.furnished else 0
        if self.echoes:
            self.echoes.step(g,room,dt,self.lights.enabled)
        if room!=self.room:
            self.dwell=0.
            self.room=room
        self.dwell+=dt
        e=self.events
        ready=False
        if (room in SECONDS and room not in e.finished and not e.active and
            not (g.order or g.sale.busy or g.flying or buttons) and self.dwell>.35):
            r=L.ROOMS[room-1]
            x,y=L.local(r,*g.eye[:2])
            lane=g.runs[5][0]
            # The previous batch must have finished or been stopped. A manually
            # processed room-05 letter also arms the cue for the return trip.
            d=lane.data
            mill=lane.manual>0 or (d.processed>0 and (not lane.enabled or d.delivered==d.processed))
            ready=in_view(room,x,y,-r['side']*g.look[0],-r['side']*g.look[1],mill)
        self._advance(room,dt,ready)

    def menu_step(self,dt):
        """Finish a running cut behind the ledger, without discovering new scenes."""
        if self.events.active:
            self._advance(self.game.active,dt,False)

    def _advance(self,room,dt,ready):
        g=self.game
        e=self.events
        before=e.active
        e.step(room,dt,ready)
        n=e.active or before
        if n:
            if before!=e.active:
                for lane in g.runs[n]:
                    lane.data.powered=not e.active
            for beat in self.beats:
                beat.pose(n,e.elapsed if e.active else SECONDS[n],SECONDS[n])

    def caption(self):
        """Optional visual equivalent of off-screen sound, timed to the cue."""
        n,t=self.events.active,self.events.elapsed
        if n==3 and .55<=t<1.85:
            return 'Cama iki kez vuruldu'
        if n==5 and 1.1<=t<3.8:
            return 'Sol duvardan bir makine sesi daha'
        if n==11 and 1.7<=t<4.5:
            return 'Metal sesi duvar boyunca ilerliyor'
        return self.echoes.caption() if self.echoes else ''
