# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a trace of the night shift survive in ordinary fittings?
# Date: 2026-12-29
"""Secondary archive clues. Every animated item is decorative and non-solid."""
import math
import random
import unreal as u
import ShiftLayout as L


# Local coordinates. A shallow drawer matching one existing bay in the right wall.
DRAWER = (
    ((669,578,158),(3,47,23),'walnut'),
    ((667,578,158),(1,41,17),'ebony'),
    ((666,578,161),(1,20,7),'brass'),
    ((665,578,161),(1,17,5),'sheet1'),
    ((664,578,154),(4,12,3),'brass'),
    ((679,556,157),(18,1.5,21),'oak'),
    ((679,600,157),(18,1.5,21),'oak'),
    ((679,578,148),(18,44,1),'ebony'),
)
COAT = (
    ((732,864,112),(35,44,75)),
    ((734,864,134),(31,51,24)),
    ((738,864,144),(23,21,25)),
    ((740,864,158),(22,19,27)),
    ((742,865,172),(27,23,9)),
    ((750,866,169),(20,19,2)),
    ((741,864,167),(23,22,8)),
    ((732,864,141),(33,32,14)),
    ((730,864,86),(41,46,53)),
    ((729,864,73),(42,49,31)),
    ((734,864,100),(36,47,8)),
)
# Foot positions are tied to distance travelled, keeping the supporting shoe
# planted from heel strike until the start of the next step.
LIMBS=((18,17,53),(14,13,50),(26,12,10),(15,15,41),(12,13,37),(9,9,16))
COVER = (
    ((560,16,158),(104,4,24),'teal'),
    ((560,19,158),(91,2,18),'iron'),
    ((523,21,158),(4,3,15),'brass'),
    ((594,21,158),(12,2,6),'brass'),
)
# x offset, distance out from the plate, distance below the hinge, size, material.
FLAP = (
    (0,0,9,(119,2.3,18),'brass'),
    (0,1,9,(112,1.3,13),'iron'),
    (0,2,13,(51,1.5,2),'brass'),
    (-48,2,9,(3,1,3),'brass'),
    (48,2,9,(3,1,3),'brass'),
)


def _prints(s, tag):
    """A pair of dark, wet impressions repeated at a walking stride."""
    for i in range(6):
        left = i%2 == 0
        sign = -1 if left else 1
        x, y = 491+i*18+sign*10, 955-i*58
        angle = math.radians(17+sign*9)

        def mark(j, dx, dy, w, d, mat='black', square=False):
            px = x+dx*math.cos(angle)-dy*math.sin(angle)
            py = y+dy*math.cos(angle)+dx*math.sin(angle)
            a = s.shape(0 if square else 1, (px,py,.16+j*.018), (w,d,.08), mat,
                        (0,math.degrees(angle),0),False)
            tag(a, 'echo_sole%d_%d'%(i,j), True)
            a.set_actor_hidden_in_game(True)

        mark(0,0,-6,11.8,17)
        mark(1,-sign*1.1,1,8.5,8)
        # The left heel is visibly missing the outer rear corner.
        mark(2,0,8,10,5,square=True)
        mark(3,2.2 if left else 0,12,5.6 if left else 10,4,square=True)
        mark(4,-3.8,-7,1,7,'iron')
        mark(5,sign*7,-5,.8,1.5)
        mark(6,sign*8,2,1.2,1.2)


def _plan(s, mid):
    """Survey drawing over the existing chalk panel, with a double red strike."""
    ink = '#233333'
    red = u.load_asset('/Game/Postal/Inks/MI_Paper_B63228')

    def rule(x,z,width,height,mat='teal',depth=18,tilt=0):
        return s.box((mid+x,depth,158+z),(width,.11,height),mat,(tilt,0,0))

    def caption(x,z,label,scale=4,color=ink):
        s.text((mid+x,18.9,158+z),label,scale,90,color)

    # Cartouche, scale, corridors and the two existing rows of seven bays.
    for side in (-1,1):
        rule(side*117,0,.55,116)
        rule(0,side*58,235,.55)
        rule(0,side*56,231,.22)
        rule(side*114,0,.22,112)
        for j in range(7):
            x = -89.15+j*29.7
            caption(x,side*35,'%02d'%(j+1 if side==1 else 14-j),4.8)
            rule(x,side*22,9,2.5,'chalk',18.15)
            rule(x-4.4,side*25,.6,6)
            rule(x,side*47,11,1,'chalk',18.15)
    caption(0,51,'ANKARA      MERKEZ      POSTANESI',4.8)
    caption(-44,-51.5,'ZEMIN KAT     /     ARSIV',4.1)
    caption(65,-51.5,'PAFTA   02',4.1)
    caption(-68,5,'GISELER',5)
    for j in range(6):
        rule(-90+j*8,-5,8,1.7,'teal' if j%2 else 'oak')
    for side in (-1,1):
        rule(58,side*13,68,1)
        rule(58+34*side,0,1,26)
    for j in range(8):
        rule(31+j*7.7,0,.44,23,tilt=-18)
    for x,z,width,angle in ((60,0,80,-19),(59,0,83,18),(57,-1,77,19)):
        a=rule(x,z,width,1.9,'brick',18.4+angle*.005,angle)
        a.static_mesh_component.set_material(0,red)
    for x in (-110,110):
        for z in (-52,52):
            s.cyl((mid+x,18.7,158+z),2,1.8,'brass',(90,90,0))


def _ruts(s, mid):
    rng=random.Random(130)
    for sign in (-1,1):
        x=mid+sign*39
        for i in range(17):
            y=40+61*i
            s.box((x,y,.09),(4.1,62,.12),'darkstone')
            s.box((x+sign*1.6,y,.17),(.6,59,.08),'iron')
            s.box((x+rng.uniform(-.8,.8),y,.23),
                  (rng.uniform(.6,2.1),rng.uniform(20,60),.07),'black')
    # The thin wire crosses both grooves at the base of the bricked-up arch.
    s.cyl((mid,18,11),1.6,177,'brass',(90,0,0))


def build(s,r,tag):
    """Add one room's fittings without changing its working floor or navigation."""
    n,mid=r['n'],r['w']/2
    if n==2:
        for x in (6,r['w']-6):
            for i in range(11):
                s.box((x,125+70*i,67+math.sin(i)),(.7,70,2.1),'darkstone')
        for i,(p,size,m) in enumerate(DRAWER):
            tag(s.box(p,size,m),'echo_draw'+str(i),True)
    elif n==4:
        sphere=u.load_asset('/Engine/BasicShapes/Sphere')
        parts=COAT+tuple(((732,864,80),size) for size in LIMBS*2)
        for i,(p,size) in enumerate(parts):
            a=s.box(p,size,'black')
            a.static_mesh_component.set_static_mesh(sphere)
            a.static_mesh_component.set_cast_shadow(False)
            tag(a,'echo_coat'+str(i),True)
            a.set_actor_hidden_in_game(True)
    elif n==6:
        _prints(s,tag)
    elif n==9:
        for z in (145,171):
            s.box((602,14,z),(212,5,2),'iron')
        for i,(p,size,m) in enumerate(COVER):
            tag(s.box(p,size,m),'echo_slide'+str(i),True)
    elif n==10:
        s.cyl((mid,25,156),4,125,'brass',(90,0,0))
        for i,(dx,out,down,size,m) in enumerate(FLAP):
            tag(s.box((mid+dx,25+out,156-down),size,m),'echo_leaf'+str(i),True)
    elif n==12:
        _plan(s,mid)
    elif n==13:
        _ruts(s,mid)


def _ease(t, start, end):
    f=max(0.,min(1.,(t-start)/(end-start)))
    return f*f*(3.-2.*f)


class Props:
    """Animate absolute keyframes so skipped ticks still reach the right end pose."""
    def __init__(self,actors):
        self.a=actors
        for k,a in actors.items():
            if k.startswith(('echo_sole','echo_coat')):
                a.set_actor_hidden_in_game(True)

    def pose(self,n,t,duration):
        """Leave the drawer, service cover and footprints as persistent evidence."""
        r=L.ROOMS[n-1]
        t=3*t/duration

        def loc(x,y,z):
            return u.Vector(*L.world(r,x,y,z))

        if n in (2,9):
            if n==2:
                key,parts,delta='echo_draw',DRAWER,-16*_ease(t,.4,1.65)
            else:
                key,parts,delta='echo_slide',COVER,94*_ease(t,.4,2.)
            for i,((x,y,z),_,_) in enumerate(parts):
                self.a[key+str(i)].set_actor_location(loc(x+delta,y,z),False,True)
        elif n==4:
            q=_ease(t,.05,1.55)
            def body(i,x,y,z,pitch=0.):
                a=self.a['echo_coat'+str(i)]
                a.set_actor_hidden_in_game(not (.1<t<1.55))
                p=loc(x+150*q,y+11*q,z)
                a.set_actor_location_and_rotation(p,u.Rotator(pitch=pitch),False,True)
            rise=1.8*math.sin(3*math.pi*q)**2
            for i,((x,y,z),_) in enumerate(COAT):
                body(i,x,y,z+rise)
            for leg,side in enumerate((-1,1)):
                j=len(COAT)+leg*len(LIMBS)
                phase=(1.5*q+.5*leg)%1.
                swing=max(0.,-math.sin(phase*math.tau))
                ankle=25-100*phase if phase<.5 else -25*math.cos((phase-.5)*math.tau)
                knee=ankle*.48+6+11*swing
                lift=10*swing
                hip=864+10*side
                body(j,732+knee*.5,hip,67+rise+lift*.2,math.degrees(math.atan2(-knee,44)))
                body(j+1,732+(knee+ankle)*.5,hip,27+lift*.65,math.degrees(math.atan2(knee-ankle,39)))
                body(j+2,738+ankle,hip,4.6+lift,-swing*10)
                elbow=-ankle*.37
                shoulder=864+22*side
                body(j+3,733+elbow*.5,shoulder,121+rise,-elbow*1.5)
                body(j+4,735+elbow*1.4,shoulder,91+rise,-7-elbow)
                body(j+5,740+elbow*1.65,shoulder,72+rise)
        elif n==6:
            for i in range(6):
                for j in range(7):
                    self.a['echo_sole%d_%d'%(i,j)].set_actor_hidden_in_game(t<.1+i*.41)
        elif n==10:
            tilt=72*(_ease(t,.4,1.54)-_ease(t,1.92,2.35))
            c,s=math.cos(math.radians(tilt)),math.sin(math.radians(tilt))
            for i,(dx,out,down,_,_) in enumerate(FLAP):
                p=loc(r['w']/2+dx,25+out*c+down*s,156-down*c+out*s)
                self.a['echo_leaf'+str(i)].set_actor_location_and_rotation(
                    p,u.Rotator(roll=-tilt),False,True)
