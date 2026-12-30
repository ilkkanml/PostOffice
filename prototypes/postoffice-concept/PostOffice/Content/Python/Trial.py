# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player hand-sort five letters then leave an unassigned cart to sort seven?
# Date: 2026-12-28
"""Live desk and cart controls for the SortingRoomTrial map."""
import math
from Route import Courier, CAPACITY, SOURCES
from CartArt import Robot
from LineMotion import Line
from Shredder import SLOT, smooth

class Workshop:
    def __init__(self, game, u, put, point, key, check):
        self.g, self.u, self.put, self.point = game, u, put, point
        self.check = check
        self.items = game.items
        self.overhead = False
        self.keys = {k:key(k) for k in ('B','Left','Right','Up','Down','E','R')}
        self.last_keys = set()
        self.panels = {}
        for name in ('Info','Hint','Mode'):
            tag='PO_Hud'+name
            actor=self.items[tag]
            text=actor.get_component_by_class(u.TextRenderComponent)
            self.panels[name]=[actor, text, self.items[tag+'Bg'], self.items[tag+'Edge'], None]
        self.robot=Robot(self.items,u)
        self.line=Line(self.items,u,put)
        self.slip=[a for tag,a in self.items.items() if tag.startswith('PO_Receipt')]
        self.fly=[self.items['PO_Fly'+str(i)] for i in range(3)]
        self.brackets=[self.items['PO_Target'+str(i)] for i in range(8)]
        self.snapshots=set()
        self.settle=0.
        self.returned=None

    def reset_cart(self):
        self.c=Courier()
        self.total=sum(self.c.counts)
        self.line.reset()
        self.clock=0.
        self.done=0.
        self.runs=[]
        self.did_charge=False
        self.drive(0.)

    def reset(self):
        self.reset_cart()
        self.receipt=False
        self.flying=0.
        for a in self.slip+self.fly:
            a.set_actor_hidden_in_game(True)

    def sound(self,name,level):
        self.u.GameplayStatics.play_sound2d(self.g.world,self.g.sounds[name],level)

    def drive(self,dt):
        c=self.c
        self.clock+=dt
        state, delivered, load=c.state,c.delivered,c.load
        c.step(dt)
        if c.delivered>delivered:
            self.runs.append(c.delivered-delivered)
            self.u.log('TRIAL deliveries='+str(self.runs))
            self.sound('PaperLift',.34)
        if c.load>load:
            self.sound('PaperLift',.21)
        if c.charging and state!='charging':
            self.sound('CounterBell',.14)
            self.did_charge=True
            self.u.log('TRIAL recharging')
        self.robot.pose(c.x,c.y,c.yaw,c.load,c.energy,c.charging,self.clock)
        self.mark_source()
        if self.line.step(dt,c):
            self.sound('PaperMill',.13)
        if self.line.finished==self.total:
            if not self.done:
                self.sound('CounterBell',.4)
            self.done+=dt

    def mark_source(self):
        c=self.c
        index=c.source
        if c.state=='idle':
            index=min(range(len(SOURCES)),key=lambda i:math.dist((c.x,c.y),SOURCES[i]))
        for n,a in enumerate(self.brackets):
            a.set_actor_hidden_in_game(index is None)
            if index is None:
                continue
            x,y=SOURCES[index]
            x+=43 if index%2 else -43
            border=1.25*math.sin(self.clock*4.)
            dx=21+border-(4 if n%2 else 0)
            dy=26+border-(0 if n%2 else 4)
            self.put(a,(x+(dx if n&2 else -dx),y+(dy if n&4 else -dy),1.2))

    def hud(self,eye,rot,info,hint,mode):
        def card(name,msg,side,up,width):
            panel=self.panels[name]
            a,text,bg,edge,last=panel
            if msg!=last:
                text.set_text(msg)
                text.set_world_size(.89 if name=='Hint' else .78)
                bg.set_actor_scale3d(self.u.Vector(.001,width*.01,.0175))
                edge.set_actor_scale3d(self.u.Vector(.001,.0024,.0176))
                panel[-1]=msg
            for actor,d,y in [(a,21.,side), (bg,21.18,side), (edge,21.09,side-width/2+.12)]:
                pos=self.point(eye,rot.pitch,rot.yaw,d,y*d/21.,up*d/21.)
                self.put(actor,pos,-rot.pitch,rot.yaw+180.)
        top=12.15 if self.overhead else 9.2
        card('Info',info,-16.6 if self.overhead else -13.8,top,11.5)
        card('Mode',mode,0. if self.overhead else 13.8,top,11.5)
        card('Hint',hint,0.,-11.9 if self.overhead else -9.25,22.)

    def desk(self,dt,eye,rot,aimed,feeder):
        h, mill=self.g.hand,self.g.mill
        if h.held:
            hint='SOL TIK    /    PULU SÜRÜKLE'
        elif h.empty:
            hint='E    ZARFI VER' if feeder else 'Okla gösterilen makineye bak'
        elif h.left:
            hint='E    ZARFI AL' if aimed else 'Ortadaki zarf destesine bak'
        else:
            hint='B    Robotu dene    /    R    Tekrarla' if self.receipt else 'Son zarf kesiliyor'
        mode='R    SIFIRLA' if h.held or h.empty else 'B    ROBOT     R    SIFIRLA'
        self.hud(eye,rot,'PUL ÇANTASI     %d / 5'%(5-h.left),hint,mode)
        if self.flying>0:
            self.flying=max(0.,self.flying-dt)
            t=smooth(1.-self.flying/.44)
            for i,a in enumerate(self.fly):
                a.set_actor_hidden_in_game(self.flying==0.)
                a.set_actor_scale3d(self.u.Vector((.045-.006*i)*(1.-.88*t),
                                                   (.043-.006*i)*(1.-.88*t),.0007))
                pos=self.point(eye,rot.pitch,rot.yaw,24.-i*.09,9.0-24.*t,4.+5.3*t+3.1*math.sin(math.pi*t))
                self.put(a,pos,rot.pitch+90.,rot.yaw)

    def toggle(self):
        if self.g.hand.held or self.g.hand.empty or self.g.await_release:
            return
        self.overhead=not self.overhead
        self.g.freeze(self.overhead)
        self.g.dot.set_actor_hidden_in_game(True)
        self.g.last_rot=None
        pawn=self.u.GameplayStatics.get_player_pawn(self.g.world,0)
        pawn.set_actor_hidden_in_game(self.overhead)
        target=self.items['PO_Overhead'] if self.overhead else pawn
        self.g.pc.set_view_target_with_blend(target,0.)
        self.settle=.12
        self.u.log('TRIAL view='+('robot' if self.overhead else 'desk'))

    def before(self,dt):
        g,c=self.g,self.c
        held={name for name,k in self.keys.items()
              if g.pc.is_input_key_down(k) or g.pc.was_input_key_just_pressed(k)}
        if self.check:
            held.clear()
        pressed=held-self.last_keys
        self.last_keys=held
        if self.check:
            if self.returned is not None:
                elapsed=g.timer-self.returned
                if elapsed>.85:
                    self.shot('Back')
                if elapsed>1.4:
                    pawn=self.u.GameplayStatics.get_player_pawn(g.world,0)
                    self.quit(self.receipt and self.runs==[3,3,1] and self.did_charge
                              and self.line.scanned==self.line.finished==7
                              and self.g.cam.get_camera_location().z<200.
                              and self.g.pc.get_view_target()==pawn)
                    return True
            elif g.timer>23.5 and not self.overhead:
                self.u.log(f'TRIAL bag={5-g.hand.left} fed={g.mill.received} receipt={self.receipt}')
                self.toggle()
                if not self.overhead:
                    self.quit(False)
                    return True
            if g.timer>70.:
                self.quit(False)
                return True
        elif 'B' in pressed:
            self.toggle()
        if self.overhead:
            if 'R' in pressed:
                self.reset_cart()
                c=self.c
            if c.state=='idle':
                c.x=min(-168.,max(-285.,c.x+100.*dt*(('Down' in held)-('Up' in held))))
                c.y=min(160.,max(-95.,c.y+100.*dt*(('Left' in held)-('Right' in held))))
                if 'E' in pressed or self.check and g.timer>25.:
                    c.start(c.x,c.y)
        self.drive(dt*(1.65 if self.check else 1.))
        if not self.receipt and g.mill.received==5 and not g.mill.jobs:
            self.receipt=True
            for a in self.slip:
                a.set_actor_hidden_in_game(False)
        if self.settle>0:
            self.settle-=dt
            g.last_rot=None
            g.was_down='E' in held
            g.was_reset='R' in held
        if not self.overhead:
            return False
        g.mill.step(dt)
        pos=g.cam.get_camera_location()
        # The built-in distance field font covers Latin-1. Choose Turkish
        # prompts within its glyph set so that the keys stay legible.
        state={'idle':'Oklarla konum seç    /    E    Gönder',
               'moving':'HEDEF    /    EN YAKIN DESTE', 'loading':'ZARF ALINIYOR',
               'returning':'AYIRICIYA DÖNÜYOR','unloading':'ZARFLARI BIRAKIYOR',
               'docking':'Yuvaya dönüyor', 'charging':'Pil doluyor',
               'done':'Son zarflar kesiliyor' if not self.done else 'Tur bitti    /    R    Tekrarla'}
        self.hud((pos.x,pos.y,pos.z),g.cam.get_camera_rotation(),
                 f'Yük  {c.load}/{CAPACITY}     Pil  %{round(c.energy*100)}',
                 state[c.state],f'PUL  {self.line.scanned}/{self.total}     B    MASA')
        if self.check:
            self.smoke_cart()
        return True

    def shot(self,name):
        if name not in self.snapshots:
            self.snapshots.add(name)
            self.g.shot('Trial'+name)

    def simulate(self,dt,aimed):
        g=self.g
        t=g.timer-4.
        if t<0:
            if t>-.9:
                self.shot('Desk')
            return False,False,0.
        phase=t%3.4
        eye=g.cam.get_camera_location()
        x,y,z=SLOT if t<17. and 1.75<phase<3.04 else (-14.,0.,91.)
        yaw=math.degrees(math.atan2(y-eye.y,x-eye.x))
        pitch=math.degrees(math.atan2(z-eye.z,math.hypot(x-eye.x,y-eye.y)))
        g.pc.set_control_rotation(self.u.Rotator(pitch=pitch,yaw=yaw))
        if 1.05<t<1.3:
            self.shot('Peel')
        if 2.<t<2.25:
            self.shot('Bag')
        if 2.78<t<3.:
            self.shot('Feed')
        if t>=17.:
            if t>18.2:
                self.shot('Receipt')
            return False,False,0.
        drag=.69<phase<1.6
        return .2<phase<.45 or drag or 2.3<phase<2.56,False,dt*1.6 if drag else 0.

    def smoke_cart(self):
        if self.c.state=='idle' and self.g.timer>24.2:
            self.shot('Place')
        if self.c.load==2:
            self.shot('Robot')
        if self.line.scanned and not self.line.finished:
            self.shot('Belt')
        if self.c.charging:
            self.shot('Charge')
        if self.done>.3:
            self.shot('Done')
        if self.done>1.6:
            self.returned=self.g.timer
            self.toggle()

    def quit(self,ok):
        self.u.log(f'TRIAL success={ok} scanned={self.line.scanned} shredded={self.line.finished}')
        self.u.SystemLibrary.execute_console_command(self.g.world,'Quit')
