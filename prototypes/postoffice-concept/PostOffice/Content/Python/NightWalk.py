# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which empty interior is most inviting and most unsettling to walk through?
# Date: 2026-12-29
"""Only the first-person template, hall selection and optional editor smoke checks."""
import unreal as u
import traceback

G,V,R=u.GameplayStatics,u.Vector,u.Rotator
CHECK='NightTest' in u.SystemLibrary.get_command_line()
ARCHIVE='ArchiveWalk' in u.SystemLibrary.get_command_line()
MAP='ArchiveHall' if ARCHIVE else 'NightHalls'
SESSION=None
START=[(-125,-19,5,0),(0,0,0,0),(0,0,9,0)]
SPACING=6400
ROUTES=[
 [(0,0),(1840,0),(1840,-398),(0,-398),(0,0)],
 [(0,0),(955,0),(955,670),(2210,670),(2210,0),(0,0)],
 [(0,0),(800,310),(2210,310),(2210,-170),(1440,-170),(1440,-545),(40,-545),(40,0)]
]
VIEWS=[(0,START[0],'Arcade'),(1,START[1],'Annex'),(2,START[2],'Depot'),
       (0,(109,-74,4,37),'ArcadeDesk'),(1,(880,388,0,32),'AnnexRear'),(2,(800,-120,4,36),'DepotDesk')]
if ARCHIVE and CHECK:
    import NightRoute
    VIEWS=NightRoute.views(START[0])
    ROUTES=[NightRoute.circuit()]

def key(code):
    k=u.Key()
    k.import_text(code)
    return k

class Walk:
    def __init__(self,w,pc,pawn):
        self.w,self.pc,self.pawn=w,pc,pawn
        self.view=0
        self.frames=0
        self.shot=0
        self.keys=[] if ARCHIVE else [(key(k),i%3) for i,k in enumerate(('One','Two','Three','NumPadOne','NumPadTwo','NumPadThree'))]
        self.reset=key('R')
        self.was=set()
        self.place(0,START[0])
        u.log('NIGHT ready for walking '+MAP)
    def place(self,i,pose):
        self.view=i
        x,y,pitch,yaw=pose
        self.pawn.set_actor_location_and_rotation(V(x,i*SPACING+y,102),R(yaw=yaw),False,True)
        self.pc.set_control_rotation(R(pitch=pitch,yaw=yaw))
        u.log('NIGHT room '+str(i+1))
    def tick(self):
        self.frames+=1
        if self.frames<6:
            self.pc.set_control_rotation(R(pitch=START[0][2]))
        if not CHECK:
            active={i for k,i in self.keys if self.pc.is_input_key_down(k) or self.pc.was_input_key_just_pressed(k)}
            if self.pc.is_input_key_down(self.reset) or self.pc.was_input_key_just_pressed(self.reset):
                active.add(self.view)
            for i in sorted(active-self.was):
                self.place(i,START[i])
            self.was=active
            return
        if self.frames<39:
            return
        n=self.frames-39
        k,f=divmod(n,24)
        if k<len(VIEWS):
            i,pose,title=VIEWS[k]
            if f==0:
                self.place(i,pose)
            if f==19:
                eye=G.get_player_camera_manager(self.w,0).get_camera_location()
                u.log('NIGHT capture '+title+' eye '+str(eye))
                dest=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Night'+title+'.png'
                u.SystemLibrary.execute_console_command(self.w,'HighResShot 1440x810 filename='+dest)
            return
        if k==len(VIEWS) and f==2:
            self.validate()
        if k>len(VIEWS):
            u.SystemLibrary.execute_console_command(self.w,'Quit')

    def validate(self):
        # Sweep the real player capsule through each proposed loop and into a wall.
        for i,route in enumerate(ROUTES):
            def move(p,sweep):
                x,y=p
                self.pawn.set_actor_location(V(x,y+i*SPACING,100.),sweep,True)
                loc=self.pawn.get_actor_location()
                return ((loc.x-x)**2+(loc.y-y-i*SPACING)**2)**.5
            move(route[0],False)
            errors=[]
            for p in route[1:]:
                miss=move(p,True)
                if miss>1.:
                    errors.append((p,round(miss)))
                    move(p,False)
            move((0,0),False)
            stop=move((-540,0),True)
            u.log('NIGHT loop '+str(i+1)+' clear='+str(not errors)+' boundary='+str(stop>100)+' errors='+str(errors))
            if ARCHIVE:
                move(route[-1],False)
                back=[p for p in reversed(route[:-1]) if move(p,True)>1.]
                blocked=0
                for src,dst in NightRoute.stops():
                    move(src,False)
                    blocked+=int(move(dst,True)>100.)
                u.log('NIGHT archive reverse_clear='+str(not back)+' boundaries='+str(blocked)+'/17')

def tick(dt):
    global SESSION
    try:
        if SESSION is None:
            for w in u.ObjectIterator(u.World):
                if MAP not in w.get_name():
                    continue
                pc=G.get_player_controller(w,0)
                pawn=G.get_player_pawn(w,0)
                if pc and pawn:
                    SESSION=Walk(w,pc,pawn)
                    break
        elif u.SystemLibrary.is_valid(SESSION.pawn):
            SESSION.tick()
        else:
            SESSION=None
    except Exception:
        u.log_error('NIGHT '+traceback.format_exc())
        u.unregister_slate_post_tick_callback(HANDLE)
        if CHECK and SESSION:
            u.SystemLibrary.execute_console_command(SESSION.w,'Quit')
HANDLE=u.register_slate_post_tick_callback(tick)
