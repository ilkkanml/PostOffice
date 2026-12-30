# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Uncooked UE editor experiment. The First Person Blueprint owns walking and looking."""
import math
import traceback
import unreal as u
from Hand import Hand
TRIAL = 'PostTrial' in u.SystemLibrary.get_command_line()
if TRIAL:
    import Shredder
    Shredder.desktop()
from Shredder import Mill, hits_machine, smooth, SLOT

G = u.GameplayStatics
V, R = u.Vector, u.Rotator
CHECK = 'PostalTest' in u.SystemLibrary.get_command_line()
_session = None
_clock = 0.
_handle = None

def key(name):
    k = u.Key()
    k.import_text(name)
    return k

def xyz(v):
    return (v.x,v.y,v.z)

def put(actor, point, pitch=0., yaw=0.):
    actor.set_actor_location_and_rotation(V(*point), R(pitch=pitch,yaw=yaw),False,True)

def mix(a,b,t):
    return a+(b-a)*t

def point(origin, pitch, yaw, x,y,z):
    cp,sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy,sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    d = x*cp-z*sp
    return origin[0]+d*cy-y*sy, origin[1]+d*sy+y*cy, origin[2]+x*sp+z*cp

class Sorter:
    def __init__(self, world, pc, props):
        self.world, self.pc = world,pc
        self.cam = G.get_player_camera_manager(world,0)
        self.mouse = key('LeftMouseButton')
        self.undo = key('RightMouseButton')
        self.restart = key('R')
        self.use = key('E')
        self.last_rot=None
        self.prev_aim=False
        self.items={str(a.tags[1]):a for a in props}
        # Movable paper, its print and the near-camera cursor must never push the pawn.
        # The desk and stand have separate, fixed blocking geometry.
        for a in self.items.values():
            a.set_actor_enable_collision(False)
        self.mail=[self.items['PO_Mail'+str(i)] for i in range(5)]
        self.orig=[(xyz(a.get_actor_location()), a.get_actor_rotation().yaw) for a in self.mail]
        self.ink=[]
        for tag,a in self.items.items():
            if tag.startswith('PO_Ink'):
                v=a.get_actor_location()
                self.ink.append((a, v.x+14, v.y, v.z-91.7, tag.startswith('PO_InkPeel')))
        self.dot=self.items['PO_Focus']
        self.dot.static_mesh_component.set_material(0,u.load_asset('/Game/Postal/Inks/MI_Paper_183D39'))
        self.timer=0.
        self.test_time=0.
        self.was_down=False
        self.was_reset=False
        self.hand=Hand()
        self.lift=0.
        self.last_pose=None
        self.test_index=0
        self.await_release=False
        self.sounds={name:u.load_asset('/Game/Postal/Sounds/'+name)
                     for name in ('PaperLift','PaperTear','CounterBell','PaperMill')}
        self.mill=Mill(self.items,u,put,point,self.roll)
        self.crackle=0.
        self.trial=None
        if TRIAL:
            import Trial
            self.trial=Trial.Workshop(self,u,put,point,key,CHECK)
        self.start_pose()
        self.reset()
        u.log('POST: READY '+str(len(self.items))+' '+str(G.get_player_pawn(world,0)))

    def start_pose(self):
        loc=self.cam.get_camera_location()
        if loc.z>105:
            angle=math.degrees(math.atan2(91.-loc.z,math.hypot(-14.-loc.x,loc.y)))
            self.pc.set_control_rotation(R(pitch=angle+.55, yaw=math.degrees(math.atan2(-loc.y,-14-loc.x))))

    def freeze(self,value):
        self.pc.set_ignore_look_input(value)
        self.pc.set_ignore_move_input(value)

    def roll(self):
        G.play_sound2d(self.world,self.sounds['PaperMill'],.14 if self.hand.held else .22)

    def reset(self):
        if self.hand.held or self.await_release:
            self.freeze(False)
        self.await_release=False
        self.hand=Hand()
        self.lift=0.
        self.mill.reset()
        if self.trial:
            self.trial.reset()
        self.last_pose=None
        for i,a in enumerate(self.mail):
            a.set_actor_scale3d(V(.19,.32,.01))
            a.set_actor_hidden_in_game(False)
            put(a,self.orig[i][0],0,self.orig[i][1])
        for a,*_ in self.ink:
            a.set_actor_hidden_in_game(False)
        for tag,a in self.items.items():
            if tag.startswith('PO_Bell'):
                a.set_actor_hidden_in_game(True)

    def draw_letter(self, pos, pitch, yaw, peel):
        pose=(pos,pitch,yaw,peel,self.hand.left)
        if self.last_pose==pose:
            return
        self.last_pose=pose
        put(self.mail[self.hand.left-1], pos,pitch,yaw)
        for a,x,y,z,stamp in self.ink:
            tilt = 0.
            if stamp and peel:
                # Curl each strip around the retreating adhesive edge.
                bend=7.0-5.65*peel
                d=max(0., x-bend)
                arc=min(2.4, d/.82)
                tail=d-arc*.82
                if d>0:
                    x=bend+.82*math.sin(arc)+tail*math.cos(arc)
                    z+=.82*(1-math.cos(arc))+tail*math.sin(arc)
                    tilt=math.degrees(arc)
            put(a,point(pos,pitch,yaw,x,y,z),pitch+tilt,yaw)

    def target(self, eye, rot):
        tip=point(eye,rot.pitch,rot.yaw,1,0,0)
        vz=tip[2]-eye[2]
        if vz>=-.01:
            return False
        # Keep a stable target volume while the top recedes by a few centimetres.
        dist=(91.-eye[2])/vz
        hit=point(eye,rot.pitch,rot.yaw,dist,0,0)
        return 0<dist<207 and abs(hit[0]+14)<13 and abs(hit[1])<18

    def simulate(self,dt,aimed):
        # Rendered smoke checks run through the same hit test, logic and poses as manual play.
        self.test_time+=dt
        t=self.test_time
        if self.test_index==0 and t>5:
            u.log('POST: TEST aimed='+str(aimed)+' eye='+str(self.cam.get_camera_location())+' rot='+str(self.cam.get_camera_rotation()))
            self.test_index+=1
            self.shot('FloorDesk')
        if t<6:
            return False,False,0.
        s=t-6
        pawn=G.get_player_pawn(self.world,0)
        eye=self.cam.get_camera_location()
        def look(x,y,z):
            dx,dy,dz=x-eye.x,y-eye.y,z-eye.z
            self.pc.set_control_rotation(R(pitch=math.degrees(math.atan2(dz,math.hypot(dx,dy))),
                                           yaw=math.degrees(math.atan2(dy,dx))))
        if s<24.:
            slot=s%4.8
            # Walk both ways with the regular pawn. Only the player can move the empty.
            if slot>1.8:
                travel=smooth((slot-2.18)/.54)*(1.-smooth((slot-3.88)/.55))
                error=self.home[1]+112.*travel-pawn.get_actor_location().y
                pawn.add_movement_input(V(0.,1.,0.),max(-.84,min(.84,error/22.)),False)
                turn=smooth((slot-1.85)/.32)*(1.-smooth((slot-3.88)/.5))
                look(mix(-14.,SLOT[0],turn),SLOT[1]*turn,mix(91.,108.,turn))
            shots=[(1.21,'FloorPeel'),(2.16,'FloorFar'),(3.02,'FloorAim'),
                   (3.57,'FloorFeed'),(3.84,'FloorStrips'),(5.3,'FloorNext')]
            if 1<=self.test_index<=len(shots) and s>=shots[self.test_index-1][0]:
                self.shot(shots[self.test_index-1][1])
                self.test_index+=1
            drag=.76<slot<1.73
            # Try one out-of-range deposit before the first walk.
            return slot<.18 or drag or 3.19<slot<3.36 or 2.14<s<2.26,False,dt*1.32 if drag else 0.
        if s>24.15 and self.test_index<8:
            self.test_index=8
            self.shot('FloorBell')
            u.log(f'POST: TEST LEFT={self.hand.left} FED={self.mill.received} JOBS={len(self.mill.jobs)} EMPTY={self.hand.empty}')
        if 24.45<s<25.6:
            look(SLOT[0],SLOT[1],70.)
        if s>24.99 and self.test_index==8:
            self.test_index=9
            self.shot('FloorStand')
        if s>25.6 and self.test_index==9:
            self.test_index=10
            # Sweep the pawn capsule through the base from the clear side aisle.
            pawn.set_actor_location(V(-145.,SLOT[1],self.home[2]),False,True)
            pawn.set_actor_location(V(SLOT[0]+80.,SLOT[1],self.home[2]),True,True)
            x=pawn.get_actor_location().x
            u.log(f'POST: CASE BLOCKED={SLOT[0]-115.<x<SLOT[0]-20.} X={x}')
        if s>26.9 and self.test_index==10:
            self.test_index=11
            self.shot('FloorReset')
            u.log(f'POST: RESET LEFT={self.hand.left} FED={self.mill.received} JOBS={len(self.mill.jobs)} AIMED={aimed} EYE={self.cam.get_camera_location()}')
        if s>27.55:
            u.SystemLibrary.execute_console_command(self.world,'Quit')
        return False,False,0.

    def shot(self,name):
        filename=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/'+name+'.png'
        u.SystemLibrary.execute_console_command(self.world,'HighResShot 1280x720 filename='+filename)

    def step(self,dt):
        self.timer+=dt
        pc,hand=self.pc,self.hand
        if self.timer < .5:
            self.start_pose()
            if not hasattr(self,'home') and self.timer>.16:
                self.home=xyz(G.get_player_pawn(self.world,0).get_actor_location())
        if self.trial and self.trial.before(dt):
            return
        eye=xyz(self.cam.get_camera_location())
        rot=self.cam.get_camera_rotation()
        aimed=self.target(eye,rot)
        def tapped(k):
            return pc.is_input_key_down(k) or pc.was_input_key_just_pressed(k)
        down=tapped(self.mouse) or tapped(self.use)
        cancel=tapped(self.undo)
        restart=tapped(self.restart)
        dx,dy=pc.get_input_mouse_delta()
        travel=math.hypot(dx,dy)/23.
        # Suppress a one-frame pointer warp on window activation / recapture.
        if self.last_rot and not hand.held and (abs(rot.pitch-self.last_rot.pitch)>38 or
                abs((rot.yaw-self.last_rot.yaw+180)%360-180)>65):
            pc.set_control_rotation(self.last_rot)
            rot=self.last_rot
            aimed=self.prev_aim
        self.last_rot=rot
        self.prev_aim=aimed
        if CHECK and self.trial:
            down,cancel,travel=self.trial.simulate(dt,aimed)
            restart=False
        elif CHECK:
            down,cancel,travel=self.simulate(dt,aimed)
            restart=31.8<self.test_time<32.
        if restart and not self.was_reset and hasattr(self,'home'):
            self.reset()
            put(G.get_player_pawn(self.world,0),self.home)
            self.timer=0.
            self.last_rot=None
            self.pc.set_control_rotation(R(pitch=-28))
            u.log('POST: reset')
            self.was_reset=True
            self.was_down=down
            return
        self.was_reset=restart
        press=down and not self.was_down
        self.was_down=down
        if press and not CHECK:
            u.log('POST: input target='+str(aimed)+' held='+str(hand.held))
        if self.await_release and not down:
            self.freeze(False)
            self.await_release=False
        self.mill.step(dt)
        ray=point((0.,0.,0.),rot.pitch,rot.yaw,1.,0.,0.)
        feeder=hand.empty and hits_machine(eye,ray)
        self.crackle=max(0., self.crackle-dt)
        if hand.armed and down and travel>.001 and self.crackle==0:
            G.play_sound2d(self.world,self.sounds['PaperTear'],.20)
            self.crackle=.048
        event=hand.step(aimed,press,down,cancel,travel,feeder)
        if event:
            u.log('POST: '+event+' remaining='+str(hand.left))
            if event=='lift':
                self.freeze(True)
                G.play_sound2d(self.world,self.sounds['PaperLift'],.53)
            elif event=='return':
                self.freeze(False)
            elif event=='feed':
                self.mill.feed()
                if CHECK:
                    u.log(f'POST: FEED POSITION {eye}')
                G.play_sound2d(self.world,self.sounds['PaperLift'],.29)
            if event in ('stamp','bell'):
                if self.trial:
                    self.trial.flying=.44
                self.await_release=True
                self.lift=0.
                self.last_pose=None
                if event=='bell':
                    for a,*_ in self.ink:
                        a.set_actor_hidden_in_game(True)
                    for tag,a in self.items.items():
                        if tag.startswith('PO_Bell'):
                            a.set_actor_hidden_in_game(False)
                    G.play_sound2d(self.world,self.sounds['CounterBell'],.56)
        # The last stamp reveals the bell, but the fifth empty is still playable.
        self.mill.indicate(hand.empty,feeder,self.timer)
        if hand.empty:
            self.mill.hold(self.mail[hand.left],eye,rot,dt)
        if self.trial:
            self.trial.desk(dt,eye,rot,aimed,feeder)
        self.dot.set_actor_hidden_in_game(hand.held or not (hand.left or hand.empty))
        if not hand.held:
            self.dot.set_actor_location(V(*point(eye,rot.pitch,rot.yaw,28,0,0)),False,True)
            size=.0036 if (feeder if hand.empty else aimed) else .0019
            self.dot.set_actor_scale3d(V(size,size,size))
        if not hand.left:
            return
        self.lift=max(0.,min(1., self.lift+dt*(5 if hand.held else -7)))
        t=self.lift*self.lift*(3-2*self.lift)
        base,angle=self.orig[hand.left-1]
        held=point(eye,rot.pitch,rot.yaw,27,0,0)
        loc=tuple(mix(a,b,t) for a,b in zip(base,held))
        self.draw_letter(loc,(rot.pitch+90)*t,mix(angle,rot.yaw,t),hand.progress)
        if hand.held and t>=1. and not down:
            # A pulsing dot marks the free edge so the next drag can pick it up.
            self.dot.set_actor_hidden_in_game(False)
            tip=point(loc,rot.pitch+90,rot.yaw,6.75-5.65*hand.progress,10.6,1.08)
            self.dot.set_actor_location(V(*tip),False,True)
            size=.0045+.0016*math.sin(self.timer*6.)
            self.dot.set_actor_scale3d(V(size,size,size))

def _tick(dt):
    global _session,_clock
    try:
        _clock+=dt
        if _session is None:
            if _clock<.18:
                return
            _clock=0.
            for world in u.ObjectIterator(u.World):
                if 'SortingRoom' not in world.get_name():
                    continue
                pc=G.get_player_controller(world,0)
                if not pc or not G.get_player_pawn(world,0):
                    continue
                props=G.get_all_actors_with_tag(world,'PostProp')
                if props:
                    _session=Sorter(world,pc,props)
                    break
        elif u.SystemLibrary.is_valid(_session.pc) and u.SystemLibrary.is_valid(_session.dot):
            # Keep the automated trial deterministic on hidden, throttled windows.
            _session.step(1./16. if CHECK and TRIAL else min(dt,.07))
        else:
            _session=None
    except Exception:
        u.log_error('POST: '+traceback.format_exc())
        u.unregister_slate_post_tick_callback(_handle)
        if CHECK:
            for w in u.ObjectIterator(u.World):
                if 'SortingRoom' in w.get_name():
                    u.SystemLibrary.execute_console_command(w,'Quit')

def start():
    global _handle
    _handle=u.register_slate_post_tick_callback(_tick)
    u.log('POST: registered')
