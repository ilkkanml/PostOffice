# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Uncooked Unreal editor runtime for the first-person archive layout."""
import math
from collections import Counter
import traceback
import unreal as u
import ShiftLayout as L
import ShiftPress as P
import ShiftPressArt
import PressBody
from ShiftSales import Sales
import StampPeel
from EnvelopeMix import Mix
from StampPrint import Prints
from StampStock import Stock, is_wonder
from ShiftRoute import Run, put, show, prepare_paper

G,V,R=u.GameplayStatics,u.Vector,u.Rotator
CHECK='ShiftTest' in u.SystemLibrary.get_command_line()
CAMPAIGN='-Campaign' in u.SystemLibrary.get_command_line()
COOP=CAMPAIGN and '-Coop' in u.SystemLibrary.get_command_line().split()
FIRST30=CAMPAIGN and '-First30Pilot' in u.SystemLibrary.get_command_line().split()
VERIFY30=CAMPAIGN and '-First30Verify' in u.SystemLibrary.get_command_line().split()
CHECK_PRESS=CHECK and '-PressTest' in u.SystemLibrary.get_command_line()
CHECK_TILL=CHECK and '-TillTest' in u.SystemLibrary.get_command_line()
CHECK_NIGHT=CHECK and '-NightTest' in u.SystemLibrary.get_command_line()
CHECK_ECHO=CHECK and '-EchoTest' in u.SystemLibrary.get_command_line()
CHECK_LOBBY=CHECK and '-LobbyTest' in u.SystemLibrary.get_command_line()
CHECK_PAPER=CHECK and '-PaperTest' in u.SystemLibrary.get_command_line()
CHECK_PERF=CHECK and '-StackPerf' in u.SystemLibrary.get_command_line()
CHECK_STUDIO=CHECK and '-StudioViews' in u.SystemLibrary.get_command_line()
CHECK_DETAIL=CHECK and '-StudioDetail' in u.SystemLibrary.get_command_line()
CHECK_GUIDE=CHECK and '-GuideTest' in u.SystemLibrary.get_command_line()
S=None
DESK=(458,139,-24,90)
HAND=('hand',)
DRAG_HINT='SOL TIK / E   SÜRÜKLE      SAG TIK   GERI KOY'
FLIGHT=.44
COUNTER=(13.45,9.22)
STATUS={'idle':'HAZIR','moving':'TOPLUYOR','loading':'YUKLUYOR','returning':'TESLIM',
        'unloading':'BOSALTIYOR','charging':'SARJ','docking':'DONUYOR',
        'draining':'BANT','done':'BITTI','blocked':'BEKLEME'}


def key(code):
    k=u.Key()
    k.import_text(code)
    return k


def point(loc,pitch,yaw,x,y,z):
    a,b=math.radians(pitch),math.radians(yaw)
    forward=x*math.cos(a)-z*math.sin(a)
    return (loc[0]+forward*math.cos(b)-y*math.sin(b),
            loc[1]+forward*math.sin(b)+y*math.cos(b),
            loc[2]+x*math.sin(a)+z*math.cos(a))


def number(x):
    return f'{x:,}'.replace(',','.')


def blend(a,b,t,arc=0.):
    """Move a sheet between two poses without spinning across the yaw seam."""
    pos,yaw,pitch=a
    dest,turn,tilt=b
    x,y,z=(s+(e-s)*t for s,e in zip(pos,dest))
    return ((x,y,z+arc*math.sin(math.pi*t)),
            yaw+((turn-yaw+180.)%360.-180.)*t,pitch+(tilt-pitch)*t)


class Game:
    def __init__(self,w,pc,pawn,props):
        self.w,self.pc,self.pawn=w,pc,pawn
        self.cam=G.get_player_camera_manager(w,0)
        self.frames=0
        self.campaign=None
        self.pull=self.reach=1.
        state=None
        if CAMPAIGN:
            import Campaign
            if not COOP and (not CHECK or '-RestoreCampaign' in u.SystemLibrary.get_command_line()):
                state=Campaign.S.load(Campaign.PATH)
        self.actors={str(o.tags[1]).lower():o for o in props}
        unlit=u.load_asset('/Game/Night/Stationery/M_ShiftType')
        self.mix=Mix(state['mix'] if state else 5702 if CHECK else None)
        self.stock=Stock(seed=state['stock'] if state else 5702 if CHECK else None)
        self.stamp=None
        self.face=None
        self.hand_prints=[u.load_asset('/Game/Night/Envelopes/M_Hand%d'%i) for i in range(3)]
        self.stack_prints=[u.load_asset('/Game/Night/Envelopes/M_Stack%d'%i) for i in range(3)]
        if not all(self.hand_prints+self.stack_prints):
            raise RuntimeError('Run EnvelopeAssets.py in the editor to import the three envelopes')
        # The artwork already carries the address. Retire the two placeholder strokes.
        for k in ('line','line2'):
            show(self.actors[k],False)
            self.actors[k].set_actor_enable_collision(False)
        self.ink=[]
        self.dot=self.actors['grip']
        self.dot.static_mesh_component.set_material(0,u.load_asset('/Game/Postal/Inks/MI_Paper_183D39'))
        for name,x,y,z,*_ in StampPeel.PIECES:
            self.ink.append((self.actors[name],x,y,z))
        self.prints=Prints(self.ink)
        for name,obj in self.actors.items():
            if name.startswith(('ui','bg','bar','peel')) or name in HAND or name in ('aim','grip'):
                obj.set_actor_enable_collision(False)
            if name.startswith('ui') and unlit:
                obj.get_component_by_class(u.TextRenderComponent).set_material(0,unlit)
        self.keys={n:key(n) for n in ('LeftMouseButton','RightMouseButton','E','B','R',
                   'G','H','V','J','L','F','Tab','P')}
        self.was=set()
        self.intro=5
        for i in range(self.intro):
            face=self.mix.face(0,0,0,i+1)
            paper=self.actors['intro'+str(i)]
            paper.static_mesh_component.set_material(0,self.stack_prints[face])
            pos=paper.get_actor_location()
            angle=paper.get_actor_rotation().yaw+180.
            put(paper,(pos.x,pos.y,pos.z),angle)
            a=math.radians(angle)
            dx,dy=32*10.6/31,-4.275
            self.prints.stack(self.actors['stamp'+str(i)],self.stock.peek(0,0,0,i+1))
            put(self.actors['stamp'+str(i)],(pos.x+dx*math.cos(a)-dy*math.sin(a),
                pos.y+dx*math.sin(a)+dy*math.cos(a),pos.z+.19),angle)
        self.active=0
        self.index=0
        self.ui=True
        self.furnished=True
        self.spare=True
        self.stamps=0
        self.bag=Counter()
        self.sale=Sales(self)
        self.till=self.sale.till
        self.speed=1
        self.order=None
        self.peeled=False
        self.drag=0.
        self.ready=False
        self.clock=0.
        self.crackle=0.
        self.flying=0.
        self.timer=0.
        self.press=P.Cycle()
        self.press_body_replaced=PressBody.fit(self.actors)
        self.machine=ShiftPressArt.Motion(self.actors,put,show)
        self.machine.pose(0.,0.)
        self.view_start=None
        prepare_paper()
        self.runs={r['n']:[Run(r,i,self.actors,self.mix,self.stack_prints,self.stock,self.prints)
                          for i in range(r['lanes'])] for r in L.ROOMS}
        self.stock.bind(self.runs)
        self.shadow_rooms=None
        if '-HallVisibility' in u.SystemLibrary.get_command_line():
            from ShiftHallLights import ShadowRooms
            self.shadow_rooms=ShadowRooms(self.runs,L.START_POSE[0])
            u.log('HALL visibility: %d distant components'%self.shadow_rooms.count())
        self.lobby=None
        if 'lobbyp0' in self.actors:
            from ShiftLobby import Lobby
            self.lobby=Lobby(self)
        self.cross=None
        self.preview(True)
        self.press_audio=None
        self.sfx={name:u.load_asset('/Game/Postal/Sounds/'+name)
                  for name in ('PaperLift','PaperTear','CounterBell','PaperMill',
                               'PressDown','PressHeat','PressUp','TillLatch')}
        self.last={}
        self.place(L.START_POSE)
        self.hand_visible(False)
        self.night=None
        if 'nighttorch' in self.actors:
            from ShiftNight import Night
            self.night=Night(self)
            self.keys['T']=key('T')
        self.guide=None
        if w.get_name().endswith('Studio') or CAMPAIGN:
            from ShiftGuide import Guide
            from ShiftGuideHUD import TutorialHUD
            self.guide=Guide()
            self.guide_hud=TutorialHUD(self)
            u.log('GUIDE first sale ready')
        if CAMPAIGN:
            self.eye=(*L.START_POSE[:2],166.)
            self.pitch,self.yaw=L.START_POSE[2:]
            self.look=point((0,0,0),self.pitch,self.yaw,1,0,0)
            if not (CHECK and '-SurfaceBaseline' in u.SystemLibrary.get_command_line()):
                import SurfaceBudget
                SurfaceBudget.apply(self.w)
            Campaign.Campaign(self,state)
            from QuietHUD import QuietHUD
            self.quiet=QuietHUD(self)
            from FocusPickup import FocusPickup
            self.focus_pickup=FocusPickup(self)
            if COOP:
                from CoopSession import Session
                self.coop=Session(self)
            if FIRST30:
                from FirstShiftStudy import Pilot
                self.pilot=Pilot(self,Campaign.PATH)
            elif VERIFY30:
                from FirstShiftStudy import Verify
                self.verifier=Verify(self,Campaign.PATH)
        u.log('SHIFT ready: %d props, %d envelopes'%(len(props),self.total()))

    def total(self):
        return sum(a.remain() for a in self.lines())+(self.lobby.remain() if self.lobby else 0)

    def lines(self):
        return (a for runs in self.runs.values() for a in runs)

    def preview(self,staged):
        front=self.runs[14][0]
        front.staged=staged
        front.display(self.furnished)
        u.log('SHIFT entrance stage='+str(staged))

    def place(self,pose):
        x,y,pitch,yaw=pose
        if self.shadow_rooms:
            self.shadow_rooms.arrive(x)
        self.pawn.set_actor_location_and_rotation(V(x,y,101),R(yaw=yaw),False,True)
        self.pc.set_control_rotation(R(pitch=pitch,yaw=yaw))

    def travel(self,n):
        self.index=n
        self.place(L.waypoint(L.ROOMS[n-1],85) if n else L.START_POSE)

    def sound(self,name,volume=.19):
        if self.sfx[name]:
            G.play_sound2d(self.w,self.sfx[name],volume)

    def press_sound(self,phase):
        """Synchronise the motor and hinge with the press, including cancellation."""
        if self.press_audio and u.SystemLibrary.is_valid(self.press_audio):
            self.press_audio.stop()
        self.press_audio=None
        cue={'closing':('PressDown',.16),'heating':('PressHeat',.10),
             'opening':('PressUp',.13)}.get(phase)
        if cue and self.sfx[cue[0]]:
            self.press_audio=G.spawn_sound2d(self.w,self.sfx[cue[0]],cue[1])

    def card(self,name,text,side,up,width):
        a=self.actors['ui'+name]
        bg=self.actors['bg'+name]
        bar=self.actors['bar'+name]
        if text!=self.last.get(name):
            self.last[name]=text
            for obj in (a,bg,bar):
                show(obj,bool(text))
            if text:
                t=a.get_component_by_class(u.TextRenderComponent)
                t.set_text(text)
                t.set_world_size(.84 if name=='hint' else .78)
                bg.set_actor_scale3d(V(.001,width*.01,.016))
        if text:
            for ob,x,y in ((a,21.,side),(bg,21.18,side),(bar,21.09,side-width/2+.13)):
                put(ob,point(self.eye,self.pitch,self.yaw,x,y*x/21.,up*x/21.),self.yaw+180,-self.pitch)

    def hand_visible(self,on):
        for name in HAND:
            show(self.actors[name],on)
        if not self.flying:
            self.stamp_visible(on)

    def stamp_visible(self,on):
        show(self.dot,False)
        for a,*_ in self.ink:
            show(a,on)

    def fly(self,dt):
        # Trial.desk's short arc is visual only. Never hold up the next input.
        self.flying=max(0.,self.flying-dt)
        if not self.flying:
            self.stamp_visible(False)
            return
        t=1.-self.flying/FLIGHT
        t=t*t*(3.-2.*t)
        scale=1.-.88*t
        # Project the existing HUD anchor onto the stamp's 24 cm flight plane.
        target_x,target_y=(self.quiet.flight_target(self) if self.campaign else
                           tuple(value*24./21. for value in COUNTER))
        origin=point(self.eye,self.pitch,self.yaw,24.,9.+(target_x-9.)*t,
                     4.+(target_y-4.)*t+3.1*math.sin(math.pi*t))
        for (a,x,y,z),piece in zip(self.ink,StampPeel.PIECES):
            sx,sy=piece[4:6]
            a.set_actor_scale3d(V(sx*scale*.01,sy*scale*.01,.0007))
            pos=point(origin,self.pitch+90,self.yaw,(x-4.275)*scale,(y-10.6)*scale,z)
            put(a,pos,self.yaw,self.pitch+90)

    def carry_pose(self):
        if self.campaign:
            from CharacterMotion import offset
            pose=offset(self.campaign.gait,(46,9,-11))
        else:
            pose=(46,13,-16)
        return (point(self.eye,self.pitch,self.yaw,*pose),self.yaw,self.pitch+66.)

    def paper_pose(self):
        phase=self.press.phase
        t=P.ease(self.press.progress)
        tray=(P.TRAY,90.,0.)
        bed=(P.BED,90.,0.)
        held=(point(self.eye,self.pitch,self.yaw,27,0,0),self.yaw,self.pitch+90.)
        if phase=='carry':
            yaw=self.yaw+((self.origin_yaw-self.yaw+90.)%180.-90.)
            return blend((self.origin,yaw,0.),self.carry_pose(),t,5.)
        if phase=='place':
            return blend(self.place_from,tray,t,6.)
        if phase in ('tray','focus'):
            return tray
        if phase=='feed':
            return blend(tray,bed,t)
        if phase=='lift':
            return blend(bed,held,t,5.)
        if phase=='peel':
            return held
        x,y,z=P.MOUTH
        if phase=='dispatch':
            return blend(held,((x,y,z+9.2),90.,90.),t,1.2)
        if phase=='shred':
            return (x,y,z+9.2-19*self.press.progress),90.,90.
        return bed

    def draw(self,dt):
        if self.press.phase in ('restore','archive'):
            return
        eye,yaw,pitch=self.paper_pose()
        put(self.actors['hand'],eye,yaw,pitch)
        if self.peeled:
            return
        for a,x,y,z in self.ink:
            x,z,tilt=StampPeel.curl(x,z,self.drag)
            put(a,point(eye,pitch,yaw,x,y,z),yaw,pitch+tilt)
        grip=self.press.phase=='peel' and not self.tap(self.was)
        show(self.dot,grip)
        if grip:
            put(self.dot,point(eye,pitch,yaw,6.75-5.65*self.drag,10.6,.68))
            size=.0045+.0016*math.sin(self.clock*6.)
            self.dot.set_actor_scale3d(V(size,size,size))

    def near(self,pos,radius=190):
        return math.dist(pos,self.eye)<radius

    def find(self):
        if self.intro and self.near(P.STACK,P.REACH*self.reach):
            return (None,self.intro-1)
        if self.lobby and not self.active:
            return self.lobby.find(self.eye,self.look)
        candidates=[]
        for lane in self.runs.get(self.active,[]):
            for i,p in enumerate(lane.data.piles):
                if not lane.available(i):
                    continue
                pos=lane.position(*lane.locate(i),lane.height(i))
                dist=math.dist(pos,self.eye)
                if dist<165*self.reach:
                    dot=sum((pos[j]-self.eye[j])*self.look[j]/dist for j in range(3))
                    if dot>.42 or dist<106:
                        candidates.append((dist*(1.5-dot),lane,i))
        if candidates:
            _,lane,i=min(candidates,key=lambda t:t[0])
            return (lane,i)
        return None

    def has_space(self,target):
        """Protected letters bypass the single stamp slot; check before reserving stock."""
        if not self.till.full:
            return True
        lane,i=target
        return lane is not None and is_wonder(self.stock.peek(
            lane.r['n'],lane.side,i,lane.data.piles[i][2]))

    def take(self,target):
        if self.order or self.sale.busy or not self.has_space(target):
            return
        lane,i=target
        self.order=target
        source=self.actors['intro'+str(i)] if lane is None else lane.stock[i][0][1]
        pos=source.get_actor_location()
        self.origin=(pos.x,pos.y,pos.z)
        self.origin_yaw=source.get_actor_rotation().yaw+90.
        self.lift=0.
        self.crackle=0.
        self.flying=0.
        for (a,*_),piece in zip(self.ink,StampPeel.PIECES):
            a.set_actor_scale3d(V(piece[4]*.01,piece[5]*.01,.0007))
        key=(0,0,0,self.intro) if lane is None else (lane.r['n'],lane.side,i,lane.data.piles[i][2])
        self.face=self.mix.take(*key)
        self.stamp=self.stock.take(*key)
        self.prints.hand(self.stamp)
        if lane is None:
            self.intro-=1
            for k in ('intro','stamp'):
                show(self.actors[k+str(i)],False)
        else:
            lane.data.piles[i][2]-=1
            lane.restock(i)
        self.actors['hand'].static_mesh_component.set_material(0,self.hand_prints[self.face])
        self.sound('PaperLift',.53)
        self.hand_visible(True)
        self.press.take()
        self.drag=0.
        self.ready=False

    def frame_press(self,t,focus=P.FOCUS):
        """Slide from the actual approach to the selected workstation."""
        x,y,z,pitch,yaw=self.view_start
        tx,ty,tp,tyaw=focus
        self.pawn.set_actor_location(V(x+(tx-x)*t,y+(ty-y)*t,z),False,True)
        turn=(tyaw-yaw+180.)%360.-180.
        self.pc.set_control_rotation(R(pitch=pitch+(tp-pitch)*t,yaw=yaw+turn*t))

    def release_camera(self):
        if self.view_start is not None:
            self.frame_press(0.)
            self.view_start=None
            self.pc.set_ignore_move_input(False)
            self.pc.set_ignore_look_input(False)

    def finish_peel(self,cancel):
        lane,i=self.order
        if cancel:
            self.release_camera()
            self.press.reset()
            self.press_sound('idle')
            self.machine.pose(0.,0.)
            if lane is None:
                self.intro+=1
                self.mix.restore(0,0,0,self.intro,self.face)
                self.stock.restore(0,0,0,self.intro,self.stamp)
                for k in ('intro','stamp'):
                    show(self.actors[k+str(i)],True)
            else:
                lane.data.piles[i][2]+=1
                self.mix.restore(lane.r['n'],lane.side,i,lane.data.piles[i][2],self.face)
                self.stock.restore(lane.r['n'],lane.side,i,lane.data.piles[i][2],self.stamp)
                lane.restock(i,True)
            self.hand_visible(False)
            self.order=None
        else:
            show(self.dot,False)
            self.flying=FLIGHT
            self.peeled=True
            self.stamps+=1
            self.stock.collect(self.stamp)
            self.press.finish(is_wonder(self.stamp))
            if is_wonder(self.stamp):
                # Archive the original envelope. Its stamp still flies to the counter.
                self.hand_visible(False)
                lane.manual+=1
            else:
                # Manual bag retains duplicate prints. The archive handles protected mail.
                self.bag[self.stamp]+=1
            if lane is None and not self.intro:
                self.sound('CounterBell',.56)

    def operate(self,dt,buttons,down):
        """One reservation from the top of a stack through collection or return."""
        prev=self.press.phase
        target=P.BED if prev=='tray' else P.TRAY
        near=self.near(target,P.REACH) and self.eye[1]<P.FRONT
        self.press.step(dt,near,'E' in buttons,'LeftMouseButton' in buttons,down)
        phase=self.press.phase
        if phase!=prev:
            self.press_sound(phase)
            if phase=='place':
                self.place_from=self.carry_pose()
                self.sound('PaperLift',.22)
            elif phase=='focus':
                p=self.pawn.get_actor_location()
                self.view_start=(p.x,p.y,p.z,self.pitch,self.yaw)
                self.pc.set_ignore_move_input(True)
                self.pc.set_ignore_look_input(True)
            elif phase in ('feed','lift'):
                self.sound('PaperLift',.34)
            elif phase=='shred':
                self.sound('PaperMill')
            elif phase=='restore':
                self.hand_visible(False)
                if self.order[0] and not is_wonder(self.stamp):
                    self.order[0].manual+=1
            elif phase=='idle':
                self.release_camera()
                self.order=None
                self.peeled=False
                return ''
        if phase=='focus':
            self.frame_press(P.ease(self.press.progress))
        elif phase=='feed' and prev=='focus':
            self.frame_press(1.)
        elif phase=='restore':
            self.frame_press(1.-P.ease(self.press.progress))
        if phase in ('closing','heating','opening') or prev=='opening':
            self.machine.pose(*self.press.pose())
        self.timer=max(0.,P.TIMES['shred']-self.press.age) if phase=='shred' else 0.
        self.lift=self.press.progress if phase=='lift' else float(phase=='peel')
        if phase=='peel':
            self.ready=not down
            return DRAG_HINT
        if phase=='carry':
            return ('E  /  SOL TIK    Tepsiye koy' if near else
                    'Gise 2   /   Zarfla masaya dön')
        if phase=='tray':
            return 'E    Presi kullan' if self.near(P.BED,P.REACH) and self.eye[1]<P.FRONT else 'Gise 2   /   Prese dön'
        if phase=='heating':
            return 'ZARF ISINIYOR     %%%d' % int(100*self.press.progress)
        if phase=='archive':
            return 'Yedi Harika   /   Zarf korundu   %d / 7'%len(self.stock.wonders)
        return {'place':'Tepsiye konuyor', 'focus':'SICAK PRES', 'feed':'Zarf prese giriyor',
                'lever':'SOL TIK  /  E    Kolu indir', 'closing':'Pres devrede',
                'opening':'Pres tamam', 'lift':'PUL HAZIR', 'dispatch':'Pul çantada',
                'shred':'Zarf imha ediliyor','restore':''}[phase]

    def tap(self,buttons):
        return bool({'E','LeftMouseButton'} & buttons)

    def control(self,dt,buttons,held,mouse_delta=None):
        if 'H' in buttons:
            self.ui=not self.ui
        click=self.tap(buttons)
        down=self.tap(held)
        if self.order:
            if not self.peeled and 'RightMouseButton' in buttons:
                self.finish_peel(True)
                return 'Zarf yerine kondu'
            if self.press.phase!='peel':
                return self.operate(dt,buttons,down)
            self.press.step(dt,False,False,False,down)
            self.crackle=max(0.,self.crackle-dt)
            if not down:
                self.ready=True
            if down and self.ready:
                delta=self.pc.get_input_mouse_delta() if mouse_delta is None else mouse_delta
                step=StampPeel.travel(*delta)*self.pull
                if step>.001 and not self.crackle:
                    self.sound('PaperTear',.20)
                    self.crackle=.048
                self.drag=min(1.,self.drag+step)
                if self.drag==1.:
                    self.finish_peel(False)
            return DRAG_HINT
        if self.sale.busy:
            return self.sale.step(self,dt,buttons,held)
        if 'R' in buttons:
            self.travel(0)
        if 'F' in buttons:
            self.place(DESK)
            self.index=0
        if 'J' in buttons or 'L' in buttons:
            self.travel((self.index-1+(1 if 'L' in buttons else -1))%14+1 if self.index else (1 if 'L' in buttons else 14))
        if 'G' in buttons:
            if not self.furnished:
                self.travel(self.active)
            self.furnished=not self.furnished
            if self.lobby:
                self.lobby.display(self.furnished)
            for a in self.lines():
                a.display(self.furnished)
            for k,a in self.actors.items():
                if k.startswith('desk'):
                    show(a,self.furnished,True)
            if self.furnished:
                self.machine.pose(0.,0.)
                self.sale.mechanism.pose(0.,0)
            for i in range(5):
                for k in ('intro','stamp'):
                    show(self.actors[k+str(i)],self.furnished and i<self.intro)
        if not self.furnished:
            return 'G   /   Calisma duzenine don'
        if not self.active:
            hint=self.sale.step(self,dt,buttons,held)
            if hint is not None:
                return hint
        if 'P' in buttons:
            self.spare=not self.spare
            if self.spare and self.active:
                self.travel(self.active)
            for lane in self.lines():
                lane.park(self.spare)
        if 'Tab' in buttons:
            self.speed={1:10,10:100,100:1}[self.speed]
        if self.active==14 and 'V' in buttons:
            a,b=self.runs[14]
            if not (a.enabled or b.enabled or a.data.delivered or b.data.delivered or a.data.load or b.data.load or self.cross):
                self.travel(14)
                self.preview(not a.staged)
            else:
                return 'Aktif hatta yerlesim sabit'
        if 'B' in buttons and self.active:
            group=self.runs[self.active]
            start=not group[-1].enabled
            for a in group:
                a.enabled=start
        target=self.find()
        if target and not self.has_space(target):
            return 'ÇANTA DOLU    /    GISE 1    PUL ALIM'
        if target and click:
            self.take(target)
            return 'Zarfi tepsiye gotur   /   SAG TIK   Geri koy'
        if target:
            if self.lobby and target[0] is self.lobby:
                return 'E   /   Ustteki zarfi al     SALON   '+number(self.lobby.remain())
            return 'E   /   Ustteki zarfi al'
        if self.active:
            group=self.runs[self.active]
            flag='Durdur' if group[-1].enabled else 'Baslat'
            extra='   V   Giris / Tam' if self.active==14 and not self.cross else ''
            if self.active!=14:
                extra='   P   Yedek '+('var' if self.spare else 'yok')
            if self.active==14 and self.cross and self.cross.active:
                extra='   On sira  '+number(self.cross.remaining)
            return 'B   '+flag+'     TAB   Hiz   x'+str(self.speed)+extra
        if self.till.full:
            return 'ÇANTA DOLU    /    GISE 1    PUL ALIM'
        if self.near((470,245+P.SHIFT_Y,106),250):
            return '01   /   Arsive ilerle' if not self.intro else 'Gise 2   /   Desteye yaklas'
        if self.night:
            return 'T  Fener    F  Gise 2    J/L  Oda    G  Bos gezi    H  Arayuz'
        return 'F   Gise 2      J  /  L   Oda      G   Bos gezi      H   Arayuz'

    def update(self,delta):
        self.frames+=1
        dt=min(.08,max(.0001,delta))
        self.clock+=dt
        if self.frames<=4 and not self.campaign:
            self.pc.set_control_rotation(R(pitch=5,yaw=0))
        p=self.pawn.get_actor_location()
        if self.shadow_rooms:
            self.shadow_rooms.step(p.x)
        room=L.inside(p.x,p.y)
        was=self.active
        self.active=room['n'] if room else 0
        if self.active:
            self.index=self.active
        if was!=self.active and self.active:
            for a in self.runs[self.active]:
                a.render(True)
        eye=self.cam.get_camera_location()
        rot=self.cam.get_camera_rotation()
        self.eye=(eye.x,eye.y,eye.z)
        self.pitch,self.yaw=rot.pitch,rot.yaw
        self.look=point((0,0,0),self.pitch,self.yaw,1,0,0)
        held={n for n,k in self.keys.items() if self.pc.is_input_key_down(k) or self.pc.was_input_key_just_pressed(k)}
        mouse_delta=None
        if COOP:
            self.coop.poll(dt)
            if self.coop.probe:
                held,mouse_delta=next(self.coop.probe) or (set(),None)
        elif CHECK and CAMPAIGN:
            import CampaignTest
            held,mouse_delta=CampaignTest.input_for(self)
        elif FIRST30:
            held,mouse_delta=self.pilot.read(dt)
        elif CHECK_GUIDE:
            import ShiftGuideTest
            held,mouse_delta=ShiftGuideTest.input_for(self)
        elif CHECK_NIGHT:
            import ShiftNightTest
            held=ShiftNightTest.input_for(self)
        elif CHECK_TILL:
            import ShiftSaleTest
            held=ShiftSaleTest.input_for(self)
        elif CHECK_PRESS:
            import PressTest
            held,mouse_delta=PressTest.input_for(self)
        handler=self.campaign.control if self.campaign else self.control
        if COOP:
            handler=self.coop.control
        hint=handler(dt,held-self.was,held,mouse_delta)
        if self.campaign and self.campaign.page=='pause':
            self.clock-=dt
            self.was=held
            self.campaign.tick(0.)
            self.quiet.draw(self,'')
            self.focus_pickup.draw('')
            return
        if self.night and not (self.campaign and self.campaign.page):
            self.night.step(dt,held-self.was)
            if not self.order and not self.sale.busy and (hint.startswith('B   ') or (self.campaign and hint.startswith('Tab   '))):
                hint=self.night.caption() or hint
        self.was=held
        if self.order:
            self.draw(dt)
        if self.flying:
            self.fly(dt)
        if self.furnished and not self.campaign:
            self.simulate(dt*self.speed,p.x,p.y)
        if self.campaign:
            if COOP:
                self.coop.draw(dt,hint)
                return
            if not self.guide.done or self.guide.cue:
                self.guide.update(self)
            self.campaign.tick(dt)
            self.quiet.draw(self,hint)
            self.focus_pickup.draw(hint)
            if FIRST30:
                self.pilot.observe(hint)
            elif VERIFY30:
                self.verifier.observe()
            if self.campaign.restart:
                self.campaign.reset()
            return
        info='POSTANE     /     01 - 14'
        right='PUL   '+str(self.stamps)
        if self.active and self.furnished:
            group=self.runs[self.active]
            info='%02d   /   %s  ZARF'%(self.active,number(sum(a.remain() for a in group)))
            d=group[-1].data
            right='HAT  %d  /  %s  %d%%'%(sum(a.data.processed for a in group),STATUS.get(d.state,'HAZIR'),round(d.energy*100))
            if not d.powered:
                right='AKIM YOK   /   T   Fener'
            if self.order:
                right='PUL   '+str(self.stamps)
        elif self.furnished:
            right+='     /     '+number(self.total())
        self.card('info',info if self.ui else '',-13.45,9.22,12.15)
        self.card('help',right if self.ui else '',*COUNTER,12.15)
        if self.sale.state=='paid':
            self.card('hint',hint if self.ui else '',0.,9.22,12.15)
        else:
            self.card('hint',hint if self.ui else '',0.,-9.25,25.)
        self.sale.hud(self)
        if self.guide and (not self.guide.done or self.guide.cue):
            self.guide.update(self)
            self.guide_hud.draw(self,point)
        show(self.actors['aim'],self.ui and not self.order and not self.sale.busy)
        self.actors['aim'].set_actor_location(V(*point(self.eye,self.pitch,self.yaw,22,0,0)),False,True)

    def simulate(self,dt,x,y):
        for n,group in self.runs.items():
            if not group[-1].enabled:
                continue
            r=group[0].r
            seen=self.active==n or math.hypot(x-r['centre'],y-r['edge'])<1500
            if n==14 and group[0].staged:
                if self.cross is None:
                    from ShiftCross import Cross
                    self.cross=Cross(group[1].data,group[0].data)
                self.cross.step(dt)
                if seen:
                    for a in group:
                        a.render()
                if not self.cross.active:
                    # Wait to install machinery if the player is standing on its future footprint.
                    px,py=L.local(r,x,y)
                    if 196<px<554 and r['base']-60<py<r['base']+560:
                        continue
                    self.preview(False)
                continue
            for a in group:
                a.advance(dt,seen)


def tick(dt):
    global S
    try:
        if S is None:
            for w in u.ObjectIterator(u.World):
                if L.MAP not in w.get_name():
                    continue
                pc=G.get_player_controller(w,0)
                pawn=G.get_player_pawn(w,0)
                if pc and pawn:
                    props=G.get_all_actors_with_tag(w,'ShiftProp')
                    if props:
                        S=Game(w,pc,pawn,props)
                        break
        elif u.SystemLibrary.is_valid(S.pawn):
            S.update(dt)
            if CHECK and CAMPAIGN:
                import CampaignTest
                CampaignTest.tick(S)
            elif CHECK_GUIDE:
                import ShiftGuideTest
                ShiftGuideTest.tick(S)
            elif CHECK_DETAIL:
                import StudioDetail
                StudioDetail.tick(S)
            elif CHECK_STUDIO:
                import StudioTest
                StudioTest.tick(S)
            elif CHECK_PERF:
                import ShiftStackProfile
                ShiftStackProfile.tick(S)
            elif CHECK_PAPER:
                import ShiftPaperTest
                ShiftPaperTest.tick(S)
            elif CHECK_LOBBY:
                import ShiftLobbyTest
                ShiftLobbyTest.tick(S)
            elif CHECK_ECHO:
                import ShiftEchoTest
                ShiftEchoTest.tick(S)
            elif CHECK_NIGHT:
                import ShiftNightTest
                ShiftNightTest.tick(S)
            elif CHECK_TILL:
                import ShiftSaleTest
                ShiftSaleTest.tick(S)
            elif CHECK_PRESS:
                import PressTest
                PressTest.tick(S)
            elif CHECK:
                import ShiftTest
                ShiftTest.tick(S)
        else:
            S=None
    except Exception:
        u.log_error('SHIFT '+traceback.format_exc())
        u.unregister_slate_post_tick_callback(HANDLE)
        if COOP or CHECK or FIRST30 or VERIFY30:
            u.SystemLibrary.execute_console_command(S.w if S else w,'Quit')


HANDLE=u.register_slate_post_tick_callback(tick)
