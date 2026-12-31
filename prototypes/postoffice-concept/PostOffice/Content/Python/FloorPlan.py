# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can editable plant layouts and two independent products fit the existing archive?
"""Campaign lanes. Positions in centimetres relative to the line's rear datum.
An immutable snapshot drives each production tick. Only commit publishes edits.
"""
import copy
import heapq
import itertools
import json
import math
from pathlib import Path
import ShiftLayout as L
import ShiftLobbyPlan as Lobby
import Sightlines

C = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
UNITS, LINKS = C['units'], C['links']
Z, EPS = C['height'], .001
TERMINAL = C['terminal']
DEPTH, WIDTH, TOP = TERMINAL['size']


def origins():
    """Stable save keys, also used by the order dispatcher."""
    yield '0:0'
    for r in L.ROOMS:
        for i in range(r['lanes']):
            yield '%d:%d'%(r['n'],i)


def rotate(x, y, deg):
    a = math.radians(deg)
    return x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)


def point(unit, dx=0., dy=0.):
    a,b = rotate(dx,dy,unit[2])
    return unit[0]+a,unit[1]+b


def delivery_offset(frame):
    """Approach from the charger side in rooms, straight from the aisle in the lobby."""
    return (-70,36) if frame.n else (-85,0)


def defaults(origin):
    base = {k:list(v[1:3])+[0] for k,v in UNITS.items()}
    if origin=='0:0':
        base.update({k:p+[0] if len(p)==2 else p[:] for k,p in C['lobby'].items()})
    return dict(units=base, links={k:k!='tube' for k in LINKS},
                bends={k:[] for k in LINKS}, twins=[])


def retrofit(frame,p,owned):
    """Fit a heater into a pre-heater layout. Try its connected position first."""
    p['links'].setdefault('tube',False)
    p['bends'].setdefault('tube',[])
    if 'heater' in p['units']:
        return p
    owned=owned-{'terminal'}
    plan=copy.deepcopy(p)
    plan['bends']['heat']=[]
    units=plan['units']
    standard=defaults('1:0' if frame.n else '0:0')
    if not frame.n and units['mill']==[435,295,0]:
        # Keep the old heated line's pairing if the separator is still at
        # the historical height. The shorter proposed line is for new installs.
        units['mill']=[460,295,0] if units['separator']==[435,150,0] else standard['units']['mill']
    sep=units['separator']
    offset=(-135,0,0) if frame.n else (-47,145,270)
    aligned=[*point(sep,*offset[:2]),(sep[2]+offset[2])%360]
    nominal=standard['units']['heater']
    candidates=[nominal,aligned]
    # Existing custom layouts may occupy the new footprint. A detached heater
    # with a clear outlet is preferable to moving the owner's other machines.
    for dy in (-50,50,-100,100,150,200,250,300):
        for dx in (0,75,150):
            candidates.append([nominal[0]+dx,nominal[1]+dy,nominal[2]])
    for linked in (True,False):
        plan['links']['heat']=linked
        for pose in candidates:
            units['heater']=pose
            if not validate(frame,plan,owned|{'heater'}):
                return plan
    # The old layout has no remaining usable delivery pocket. Preserve the
    # player's explicit link switches, even when returning to safe positions.
    standard['links'].update(p['links'])
    return standard


class Frame:
    """Canonical plane makes edits on opposite sides mirror without losing letter identity."""
    def __init__(self,origin):
        self.origin=origin
        self.n,self.i=map(int,origin.split(':'))
        self.r=L.ROOMS[self.n-1] if self.n else None
        if self.n:
            r=self.r
            self.reflect=L.mirror(r,self.i)
            x0,y0,x1,y1=C['floorRoomInsets']
            self.bounds=(x0,y0-r['base'],r['w']-x1,r['d']-r['base']-y1)
            self.ceiling=r['h']
        else:
            self.reflect=False
            a,b,d,e=C['hallWorldBounds']
            self.bounds=(*self.local((a,b)),*self.local((d,e)))
            self.ceiling=620

    def world(self,x,y,z=0):
        if not self.n:
            return x-100,y-325,z
        return L.world(self.r,*L.xy(self.r,self.i,x,y+self.r['base']),z)

    def local(self,p):
        if not self.n:
            return p[0]+100,p[1]+325
        x,y=L.local(self.r,*p[:2])
        x,y=L.xy(self.r,self.i,x,y)
        return x,y-self.r['base']

    def angle(self,deg):
        if not self.n:
            return deg
        return (180 if self.r['side']==1 else 0)+(180-deg if self.reflect else deg)

    def terminal(self):
        """Fixed cassette inlet. Room 03 has a partition at the back of the lane."""
        if not self.n:
            return tuple(TERMINAL['lobby'])
        y=self.r['back']-self.r['base']-DEPTH/2
        if self.n==3:
            y+=TERMINAL['partitionOffset']
        return TERMINAL['roomX'],y,90

    def inside(self,x,y,radius=0,dock=False,z=0):
        a,b,c,d=self.bounds
        return (x>=a+radius-EPS and x<=c-radius+EPS and
                y>=b+radius-EPS and y<=d-radius+EPS and
                z<=self.ceiling-70)

    def architecture(self,banks=True):
        """Axis-aligned obstructions for robot route planning in world coordinates."""
        if not self.n:
            if banks:
                for x,y,n,_ in Lobby.BANKS:
                    yield (x,y,350,n*14)
            for x in range(-260,2141,480):
                yield x,-141,96,96
            yield 470,251,210,86  # Gişe 2 front edge at Y=208.5.
            yield 683,251,140,86  # Front edge of the Gişe 1 apron at Y=208.5.
        else:
            r=self.r
            if banks:
                for i in range(r['lanes']):
                    x,y,*_=L.world(r,*L.xy(r,i,29,r['start']+7*r['cols']))
                    yield x,y,53,r['cols']*14
            for n,x,y,w,h in C['posts']:
                if self.n==n:
                    yield *L.world(r,x,y)[:2],w,h


def smooth(nodes, radius=None, lead=None):
    """Round horizontal corners with tangent arcs. Preserve explicit vertical transitions."""
    radius=C['bend'] if radius is None else radius
    lead=C['lead'] if lead is None else lead
    tangent=[]
    for a,b in zip(nodes,nodes[1:]):
        dx,dy,dz=(v-u for u,v in zip(a,b))
        d=math.hypot(dx,dy)
        if d<EPS:
            raise ValueError('İki nokta üst üste')
        if abs(dz)>d*C['grade']+EPS:
            raise ValueError('Rampa çok dik • 1 / 4')
        tangent.append((dx/d,dy/d,dz/d,d))
    cut=[0.]
    result=[nodes[0]]
    for i,p in enumerate(nodes[1:-1]):
        x,y,z,d=tangent[i]
        u,v,w,length=tangent[i+1]
        turn=math.atan2(x*v-y*u,x*u+y*v)
        if abs(turn)<EPS:
            if d+EPS<cut[-1]:
                raise ValueError('Düz hat çok kısa')
            result.append(p)
            cut.append(0.)
            continue
        if max(abs(z),abs(w))>EPS:
            raise ValueError('Rampada dönüş olmaz')
        if abs(turn)>math.pi/2+EPS:
            raise ValueError('U dönüşü için iki dirsek kullan')
        trim=radius if abs(abs(turn)-math.pi/2)<1e-10 else radius*math.tan(abs(turn)/2)
        before=cut[-1] if i else lead
        after=lead if i+2==len(tangent) else 0.
        if trim+before>d+EPS or trim+after>length+EPS:
            raise ValueError('Dirsek için mesafe yetersiz')
        cut.append(trim)
        r=math.copysign(radius,turn)
        cx,cy=p[0]-x*trim-y*r,p[1]-y*trim+x*r
        steps=max(2,math.ceil(abs(turn)*12/math.pi-EPS))
        for j in range(steps+1):
            dx,dy=rotate(y*r,-x*r,math.degrees(turn)*j/steps)
            result.append((cx+dx,cy+dy,p[2]))
    result.append(nodes[-1])
    return [p for i,p in enumerate(result) if not i or math.dist(result[i-1],p)>EPS]


def polygon(unit,w,h):
    return [point(unit,a*w/2,b*h/2) for a,b in ((1,1),(1,-1),(-1,-1),(-1,1))]


def overlaps(a,b):
    for poly in (a,b):
        for p,q in zip(poly,poly[1:3]):
            x,y=p[0]-q[0],p[1]-q[1]
            u=[x*s+y*t for s,t in a]
            v=[x*s+y*t for s,t in b]
            if max(u)<=min(v)+EPS or max(v)<=min(u)+EPS:
                return False
    return True


def samples(points,step=14):
    yield points[0]
    for a,b in zip(points,points[1:]):
        n=max(1,math.ceil(math.dist(a,b)/step))
        for i in range(1,n+1):
            yield tuple(x+(y-x)*i/n for x,y in zip(a,b))


def inside_unit(x,y,k,unit,pad):
    a,b=rotate(x-unit[0],y-unit[1],-unit[2])
    dx=max(0.,abs(a)-UNITS[k][3]/2)
    dy=max(0.,abs(b)-UNITS[k][4]/2)
    return math.hypot(dx,dy)<pad-EPS


def endpoints(frame,units,k,src,dst):
    if k=='tube':
        # Keep the sales cart's pickup on the exposed left of the cassette drawer.
        a=units[src]
        offset=frame.terminal()[0]-UNITS[src][1]
        p=point(a,offset,UNITS[src][4]/2*(-1 if frame.n else 1))
        return (*p,Z),(*point(frame.terminal(),DEPTH/2),Z)
    a,b=units[src],units[dst]
    if k=='heat':
        p=point(a,29,0)
        q=point(b,-57,0) if frame.n else point(b,-47,55)
    elif k=='paper':
        p,q=point(a,0,60),point(b,0,-50)
    elif k=='check':
        p,q=point(a,-10,-55),point(b,0,35)
    else:
        p=point(a,0,-55) if src=='separator' else point(a,-UNITS[src][3]/2,0)
        q=point(b,UNITS[dst][3]/2,0)
    return (*p,Z),(*q,Z)


def links_for(frame,p,owned):
    """Only typed outlet/inlet pairs can be selected. Never mix stamps with paper."""
    t=p['links']
    if 'belt' not in owned:
        return {}
    pairs={}
    if t.get('tube') and 'case' in owned and 'tube:%d'%frame.n in owned:
        pairs['tube']='case','terminal'
    if 'separator' not in owned:
        return pairs
    if t['heat'] and 'heater' in owned:
        pairs['heat']='heater','separator'
    if t['paper'] and 'mill' in owned:
        pairs['paper']='separator','mill'
    src='separator'
    if t['check'] and 'checker' in owned:
        pairs['check']=src,'checker'
        src='checker'
        if t['sort'] and 'sorter' in owned:
            pairs['sort']=src,'sorter'
            src='sorter'
    if t['case'] and 'case' in owned:
        pairs['case']=src,'case'
    return pairs


def elbow(a,b,source,dest):
    """Intersect the two port rays to propose a precise elbow at any machine angle."""
    ax,ay=rotate(0,1,source[2])
    bx,by=rotate(0,1,dest[2])
    det=ax*by-ay*bx
    if abs(det)<EPS:
        return None
    dx,dy=b[0]-a[0],b[1]-a[1]
    u,v=(dx*by-dy*bx)/det,(dy*ax-dx*ay)/det
    if min(u,v)<=0:
        return None
    corner=(a[0]+ax*u,a[1]+ay*u,Z)
    try:
        smooth([a,corner,b])
    except ValueError:
        return None
    return corner


def geometry(frame,p,owned):
    tracks={}
    for name,(src,dst) in links_for(frame,p,owned).items():
        a,b=endpoints(frame,p['units'],name,src,dst)
        knots=[a]+[tuple(node) for node in p['bends'][name]]+[b]
        if name in ('heat','tube'):
            # The lobby's inlet is beside the waste port to leave the main aisle clear.
            inlet=(1,0) if frame.n else (0,-1)
            outlet=(1,0)
            if name=='tube':
                outlet=(0,-1 if frame.n else 1)
                inlet=(-1,0)
            for first,last,kind,axis in ((a,knots[1],src,outlet),(knots[-2],b,dst,inlet)):
                pose=frame.terminal() if kind=='terminal' else p['units'][kind]
                ux,uy=rotate(*axis,pose[2])
                dx,dy=last[0]-first[0],last[1]-first[1]
                if dx*ux+dy*uy<=max(EPS,math.hypot(dx,dy)*.25):
                    raise ValueError(LINKS[name][0]+' • ağız ters')
        if name=='paper' and len(knots)>2:
            for first,last,kind in ((a,knots[1],src),(knots[-2],b,dst)):
                ux,uy=rotate(0,1,p['units'][kind][2])
                dx,dy=last[0]-first[0],last[1]-first[1]
                if dx*ux+dy*uy<math.hypot(dx,dy)*math.cos(math.radians(15))-EPS:
                    raise ValueError('Köşe ağızla hizasız')
        if name=='paper' and len(knots)==2:
            # Machine-guided elbows. Both tangents follow the machines after a rotation.
            corner=elbow(a,b,p['units'][src],p['units'][dst])
            if corner:
                tracks[name]=(src,dst,smooth([a,corner,b]))
                continue
            ax,ay=rotate(0,1,p['units'][src][2])
            bx,by=rotate(0,1,p['units'][dst][2])
            length=math.dist(a,b)
            if length<1.:
                raise ValueError('Bağlantı çok kısa')
            ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            if min(ax*ux+ay*uy,bx*ux+by*uy)<.25:
                raise ValueError('Çıkış ters • köşe ekle')
            if abs(ax-ux)+abs(ay-uy)+abs(bx-ux)+abs(by-uy)>.01:
                q=min(length*.42, max(75,length*.31))
                knots=[a]
                for i in range(1,10):
                    t=i/10
                    s=1.-t
                    knots.append(tuple(s*s*s*u+3*s*s*t*(u+q*x)+3*s*t*t*(v-q*y)+t*t*t*v
                                       for u,v,x,y in zip(a,b,(ax,ay,0),(bx,by,0))))
                knots.append(b)
                tracks[name]=(src,dst,knots)
                continue
        tracks[name]=(src,dst,smooth(knots))
    return tracks


def installed(frame,p,owned,blocked=None):
    """Recheck a saved layout after unlocking a new machine or its belt.

    A disconnected outlet must remain usable when a newly purchased machine
    would block that route. Retain requested switches for the placement editor.
    """
    # Older saves may occupy the new terminal's recess. Until the player
    # attaches the cassette belt, keep that installation and omit the socket.
    if not p['links'].get('tube'):
        owned=owned-{'terminal'}
    def invalid(layout):
        return validate(frame,layout,owned) or (blocked and blocked(geometry(frame,layout,owned)))
    if not invalid(p):
        return geometry(frame,p,owned)
    candidate=dict(p,links=dict.fromkeys(LINKS,False))
    for name in ('heat','paper','check','sort','case','tube'):
        if p['links'].get(name):
            candidate['links'][name]=True
            if invalid(candidate):
                candidate['links'][name]=False
    return geometry(frame,candidate,owned)


def bifurcate(name,curve):
    """Shared diagonal transfer plates to two parallel runs of the same product."""
    w=LINKS[name][3]
    candidates=[(math.dist(a,b),i) for i,(a,b) in enumerate(zip(curve,curve[1:]))
                if abs(a[2]-b[2])<EPS]
    length,i=max(candidates,default=(0,0))
    if length<2.55*w+10:
        raise ValueError('İkiz hat için düz bant kısa')
    a,b=curve[i:i+2]
    def run(side):
        tx,ty=(b[0]-a[0])/length,(b[1]-a[1])/length
        gap=(w/2+4)*side
        def pos(along,offset):
            return a[0]+tx*along-ty*offset,a[1]+ty*along+tx*offset,a[2]
        lead=length*.09
        return (curve[:i+1]+[pos(lead,0),pos(lead+w*.57,gap),
                pos(length-lead-w*.57,gap),pos(length-lead,0)]+curve[i+1:])
    return run(1),run(-1)


def validate(frame,p,owned):
    """Check every newly drawn centreline and its swept width before touching live actors."""
    polys={}
    units=p['units']
    terminal=frame.terminal()
    cabinet=polygon(terminal,DEPTH,WIDTH) if 'terminal' in owned else None
    active=set(UNITS)&owned if 'per_lane' in owned else set(UNITS)
    for k,(label,_,_,w,h) in UNITS.items():
        if k not in active:
            continue
        poly=polygon(units[k],w,h)
        if cabinet and overlaps(poly,cabinet):
            return label+' • boru terminali engel'
        if not all(frame.inside(x,y,dock=k=='dock') for x,y in poly):
            return label+' • geçişi kapatıyor'
        for j,b in polys.items():
            if overlaps(poly,b):
                return label+' • '+UNITS[j][0]+' ile çakışıyor'
        polys[k]=poly
    try:
        paths=geometry(frame,p,owned)
    except ValueError as e:
        return str(e)
    seen=[]
    for name,(src,dst,curve) in paths.items():
        radius=LINKS[name][3]/2
        try:
            group=bifurcate(name,curve) if name in p['twins'] else (curve,)
        except ValueError as exc:
            return str(exc)
        track=[]
        for branch in group:
            distance=0.
            recent=[]
            for p0 in samples(branch):
                if recent:
                    distance+=math.dist(p0,recent[-1][1])
                if any(math.dist(p0[:2],q[:2])<2*radius-EPS and abs(p0[2]-q[2])<C['clearance']
                       for d,q in recent if distance-d>max(30.,3.2*radius)):
                    return 'Bant kendi içinden geçiyor'
                recent.append((distance,p0))
                track.append(p0)
        for x,y,z in track:
            if z<C['floor'] or not frame.inside(x,y,radius,z=z):
                return 'Geçiş veya tavan kapalı'
            if (cabinet and name!='tube' and z<TOP+C['clearance']
                    and overlaps(cabinet,polygon((x,y,0),2*radius,2*radius))):
                return LINKS[name][0]+' • boru terminali engel'
            for k,unit in units.items():
                if k not in owned or k in (src,dst) or z>160:
                    continue
                if k in ('checker','sorter') and name=='case' and k not in (a[0] for a in paths.values()):
                    continue
                if inside_unit(x,y,k,unit,radius):
                    return LINKS[name][0]+' • '+UNITS[k][0]+' engel'
            for width,old in seen:
                if any(math.hypot(x-a,y-b)<radius+width-EPS and abs(z-c)<C['clearance']
                       for a,b,c in old):
                    return 'Bantlar çakışıyor'
        seen.append((radius,track))
    # Reserve the delivery pocket even before purchasing the robot.
    pocket=None
    if 'heater' in active:
        x,y=point(units['heater'],*delivery_offset(frame))
        if not frame.inside(x,y,C['robot']):
            return 'Teslim cebi kapalı'
        if any(inside_unit(x,y,k,units[k],C['robot']) for k in active if k!='heater'):
            return 'Teslim cebi dolu'
        for width,track in seen:
            if any(math.hypot(x-a,y-b)<C['robot']+width and z<100 for a,b,z in track):
                return 'Bant teslim cebinde'
        pocket=polygon((x,y,0),2*C['robot'],2*C['robot'])
    # Reserve both 24 × 30 cm baskets and the robot's delivery square even
    # before purchase. The waste basket is turned 90° as in FloorArt._outlet.
    if cabinet:
        if pocket and overlaps(cabinet,pocket):
            return 'Boru terminali teslim cebinde'
        polys['terminal']=cabinet
    baskets=[]
    for key,dx,dy,turn in (('heater',50,0,0),('separator',0,76,90)):
        if key not in active:
            continue
        unit=units[key]
        centre=point(unit,dx,dy)
        basket=polygon((*centre,unit[2]+turn),24,30)
        if (not frame.inside(*centre,12) or not all(frame.inside(a,b) for a,b in basket)
                or any(overlaps(basket,body) for body in polys.values())):
            return UNITS[key][0]+' • zarf çıkışı kapalı'
        if any(overlaps(basket,other) for other in baskets):
            return 'Sıcak ve boş zarf çıkışları çakışıyor'
        if pocket and overlaps(basket,pocket):
            return UNITS[key][0]+' • zarf çıkışı teslim cebinde'
        baskets.append(basket)
    return ''


def _runs(used):
    """Merge adjacent occupied bank columns to keep the map and obstacle count small."""
    start=None
    for i,filled in enumerate(used+[False]):
        if filled and start is None:
            start=i
        elif not filled and start is not None:
            yield start,i
            start=None


def _footprints(frame,plan,owned,paths):
    """Local solids and service spaces shared by the mover and the other lane."""
    units=plan['units']
    for key,u in units.items():
        if key not in owned:
            continue
        yield (*u,*UNITS[key][3:],'dock' if key=='dock' else 'machine',0)
        if key=='heater':
            yield (*point(u,*delivery_offset(frame)),0,2*C['robot'],2*C['robot'],'pocket',0)
            yield (*point(u,50,0),u[2],24,30,'machine',0)
        if key=='separator':
            yield (*point(u,0,76),u[2]+90,24,30,'machine',0)
    for name,(_,_,nodes) in paths.items():
        branches=bifurcate(name,nodes) if name in plan['twins'] else (nodes,)
        for branch in branches:
            for a,b in zip(branch,branch[1:]):
                dx,dy=b[0]-a[0],b[1]-a[1]
                yield ((a[0]+b[0])/2,(a[1]+b[1])/2,math.degrees(math.atan2(dy,dx)),
                       math.hypot(dx,dy),LINKS[name][3],'belt',min(a[2],b[2]))


def _rect(item):
    poly=polygon(item[:3],*item[3:5])
    x,y=zip(*poly)
    return min(x),min(y),max(x),max(y),poly


def _hit(a,b):
    return (a[0]<b[2]-EPS and a[2]>b[0]+EPS and a[1]<b[3]-EPS and
            a[3]>b[1]+EPS and overlaps(a[4],b[4]))


def _strip_boxes(x,y,yaw,w,h):
    """Avoid turning a diagonal conveyor into a solid wall across its entire AABB."""
    dx,dy=rotate(w,0,yaw)
    n=max(1,math.ceil((min(abs(dx),abs(dy))-EPS)/24))
    for i in range(n):
        t=(i+.5)/n-.5
        yield x+dx*t,y+dy*t,abs(dx)/n+h,abs(dy)/n+h


def accessible(bounds,solids,points,radius=None):
    """Connect route centres. Optional point[2] lets a stop sit inside the route width."""
    if not points:
        return True
    # Admit an exactly dimensioned aisle even when its centreline has zero width.
    r=(C['robot'] if radius is None else radius)-EPS
    left,top,right,bottom=bounds
    left,top,right,bottom=left+r,top+r,right-r,bottom-r
    boxes=[]
    for item in solids:
        kind,z=item[5:]
        if kind in ('pocket','dock','passage') or z>=C['overhead']:
            continue
        if kind=='belt':
            parts=_strip_boxes(*item[:5])
        else:
            a,b,d,e,_=_rect(item)
            parts=[((a+d)/2,(b+e)/2,d-a,e-b)]
        for x,y,w,h in parts:
            boxes.append((x-w/2-r,y-h/2-r,x+w/2+r,y+h/2+r))
    boxes.sort()
    levels=sorted({top,bottom}|{y for box in boxes for y in box[1::2] if top<y<bottom})
    parents=[]
    def root(i):
        while parents[i]!=i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    previous=[]
    found=[set() for p in points]
    for y1,y2 in zip(levels,levels[1:]):
        row=[]
        x=left
        for a,b,d,e in boxes:
            if b>=y2 or e<=y1 or d<=x:
                continue
            if a>=right:
                break
            if a>x+EPS:
                row.append((x,a))
            x=max(x,d)
        if x<right-EPS:
            row.append((x,right))
        current=[]
        for lo,hi in row:
            i=len(parents)
            parents.append(i)
            for a,b,j in previous:
                if min(hi,b)>max(lo,a)+EPS:
                    parents[root(j)]=i
            current.append((lo,hi,i))
            for j,p in enumerate(points):
                reach=p[2] if len(p)>2 else 0.
                if (y1-reach<=p[1]<y2+reach and lo-reach<p[0]<hi+reach):
                    found[j].add(i)
        previous=current
    return bool(set.intersection(*({root(i) for i in choices} for choices in found)))


def crossing(a,b,box):
    """Liang-Barsky clipping for a robot centre against expanded obstacles."""
    lo,hi=0.,1.
    for i in (0,1):
        d=b[i]-a[i]
        x,y=box[i]-a[i],box[i+2]-a[i]
        if abs(d)<EPS:
            if x>0 or y<0:
                return False
        else:
            lo=max(lo,min(x/d,y/d))
            hi=min(hi,max(x/d,y/d))
            if lo>hi:
                return False
    return True


class Network:
    """Cached visibility graph. Installed racks remain obstacles until a room is cleared."""
    def __init__(self,frame,boxes):
        self.boxes=[]
        self.net={}
        vertices=set()
        for x,y,w,h in boxes:
            r=C['robot']
            x0,x1=x-w/2-r,x+w/2+r
            y0,y1=y-h/2-r,y+h/2+r
            self.boxes.append((x0,y0,x1,y1))
            for a in (x0-1,x1+1):
                for b in (y0-1,y1+1):
                    if frame.n:
                        u,v=L.local(frame.r,a,b)
                        if not (r<u<frame.r['w']-r and r<v<frame.r['d']-r):
                            continue
                    elif not (-225<a<2060 and -529<b<188):
                        continue
                    vertices.add((a,b))
        self.vertices={v for v in vertices if not self.blocked(v,v)}

    def blocked(self,a,b,ignore=()):
        return any(box not in ignore and crossing(a,b,box) for box in self.boxes)

    def path(self,a,b):
        if math.dist(a,b)<EPS:
            return [b]
        ignore={box for box in self.boxes if crossing(a,a,box) or crossing(b,b,box)}
        if not self.blocked(a,b,ignore):
            return [b]
        q=[(0.,0.,a,[])]
        dist={a:0.}
        while q:
            _,cost,key,path=heapq.heappop(q)
            if key==b:
                return path
            if cost>dist[key]+EPS:
                continue
            if key not in self.net:
                adj=[v for v in self.vertices if key!=v and not self.blocked(key,v,ignore if key==a else ())]
                if key in self.vertices:
                    self.net[key]=adj
            else:
                adj=self.net[key]
            if not self.blocked(key,b,ignore):
                adj=adj+[b]
            for nxt in adj:
                nd=cost+math.dist(key,nxt)
                if dist.get(nxt,math.inf)<=nd+EPS:
                    continue
                dist[nxt]=nd
                heapq.heappush(q,(nd+math.dist(nxt,b),nd,nxt,path+[nxt]))
        return []


class FloorPlan:
    """Runtime placement adapter. All mutable save fields are ordinary JSON."""
    def __init__(self,c):
        self.data={}
        self.c=c
        self.art=None
        self._draft=None
        self._edited=''
        self._key='separator'
        self._link='paper'
        self._index=-1
        self._fine=False
        self._frames={k:Frame(k) for k in origins()}
        self._flow={}
        self._piles={k:L.piles(frame.r,frame.i) for k,frame in self._frames.items() if frame.n}
        self._dirty()

    def _dirty(self):
        self._paths={}
        self._clear={}
        self._net={}
        self._sources={}
        self._routes={}
        self._draw=None
        self._owned_stamp=None
        self._install_stamp=None

    def _owned(self,origin=None):
        owned={k for k in (*UNITS,'belt','basket') if self.c.level(k)>=(3 if k=='sorter' else 0)}
        if origin is not None and hasattr(self.c,'installed'):
            owned={k for k in owned if k not in UNITS or self.c.installed(origin,k)}
            owned.add('per_lane')
        pipes=getattr(self.c,'pipes',None)
        if pipes:
            owned.add('terminal')
            if self.c.level('central')>=0:
                owned.add('central')
                owned.update('tube:%d'%n for n in range(len(L.ROOMS)+1) if pipes.paid(n))
        return owned

    def terminal(self,origin):
        """Return world x, y, yaw of the fixed socket, including mirrored lanes."""
        f=self._frames[origin]
        x,y,yaw=f.terminal()
        return (*f.world(x,y)[:2],f.angle(yaw))

    def terminal_clear(self,origin):
        """A cabinet in an old layout takes priority over a new fixed terminal."""
        self._sync()
        if origin not in self._clear:
            owned=self._owned(origin)
            clear=True
            if origin in self.data:
                self.route(origin)
                p=self.plan(origin)
                p['links']={k:k in self._paths[origin] for k in LINKS}
                clear=not validate(self._frames[origin],p,owned|{'terminal'})
            self._clear[origin]=clear
        return self._clear[origin]

    def _locked(self,origin,owned):
        if 'central' not in owned:
            return 'Önce merkezi satış makinesini al'
        if 'tube:%d'%self._frames[origin].n not in owned:
            return 'Önce oda hattını aç'
        if 'case' not in owned or 'belt' not in owned:
            return 'Kaset ve konveyör gerekli'
        return ''

    def set_tube(self,origin,enabled=True):
        """Attach a fixed local branch without moving machines or discarding pending stock."""
        if origin not in self._frames:
            return 'Hat bulunamadı'
        p=self.plan(origin)
        if enabled:
            reason=self._locked(origin,self._owned(origin))
            if reason:
                return reason
        if p['links']['tube']==enabled and self.route(origin)['tube']==enabled:
            return ''
        p['links']['tube']=enabled
        return self.commit(origin,p)

    def plan(self,origin):
        """Return a private draft; failed or abandoned edits never write through."""
        return copy.deepcopy(self.data.get(origin) or defaults(origin))

    def restore(self,c):
        """Recreate caches when the save controller replaces self.data."""
        self.c=c
        for key,layout in self.data.items():
            self.data[key]=retrofit(self._frames[key],layout,self._owned(key))
        self._draft=None
        self._flow.clear()
        self._dirty()

    def _banks(self,f):
        """World rectangles shrink as entire columns clear, with an exposed pickup face."""
        lanes=getattr(self.c,'lanes',{})
        if not hasattr(lanes,'get'):
            lanes={}
        if not f.n:
            piles=getattr(getattr(lanes.get('0:0'),'data',None),'piles',None)
            for x,y,rows,first in Lobby.REGIONS:
                filled=[not piles or any(p[2] for p in piles[j:j+rows])
                        for j in range(first,first+rows*Lobby.COLS,rows)]
                for a,b in _runs(filled):
                    cx=x+(a+b-Lobby.COLS)*12.5
                    yield cx,y,(b-a)*25,rows*14,'bank'
                    for sign in ((1,) if y<-300 else (-1,) if y>0 else (1,-1)):
                        yield cx,y+sign*(rows*7+33),(b-a)*25,60,'passage'
            return
        r=f.r
        width=r['banks']
        for i in range(r['lanes']):
            lane=lanes.get('%d:%d'%(f.n,i))
            piles=getattr(getattr(lane,'data',None),'piles',None)
            filled=[not piles or any(p[2] for p in piles[j:j+width])
                    for j in range(0,r['cols']*width,width)]
            for a,b in _runs(filled):
                y=r['start']+7*(a+b)
                for x,w,kind in ((55-width*12.5,width*25,'bank'),(55+C['lane']/2,C['lane'],'passage')):
                    yield (*L.world(r,*L.xy(r,i,x,y))[:2],w,(b-a)*14,kind)
            if getattr(lane,'staged',False):
                yield (*L.world(r,*L.xy(r,i,448,1025))[:2],336,50,'bank')

    def _obstacles(self,origin):
        """Include the peer's installed equipment, projected into this lane's coordinates."""
        f=self._frames[origin]
        for x,y,w,h in f.architecture(False):
            yield (*f.local((x,y)),0,w,h,'counter' if not f.n and y>0 else 'wall',0)
        for x,y,w,h,kind in self._banks(f):
            yield (*f.local((x,y)),0,w,h,kind,0)
        turn,walk=C['entrance'],C['walk']
        if f.n:
            mid=f.r['w']/2
            edge=f.r['d']-f.r['base']
            panel=mid+(C['panelOffset'] if f.reflect else -C['panelOffset'])
            yield (mid,edge-turn/2,0,turn,turn,'passage',0)
            yield (panel,edge-walk/2,0,walk,walk,'passage',0)
        else:
            from PneumaticDesk import HUB
            yield (*f.local(HUB),0,*TERMINAL['hubFootprint'],'hub',0)
            x,y=f.local(C['hallPanel'])
            yield (x,y-walk/2,0,walk,walk,'passage',0)
            for pos in C['hallEntrances']:
                yield (*f.local(pos),0,turn,turn,'passage',0)
            for x,y,w,h in C['hallReserved']:
                yield (*f.local((x,y)),0,w,h,'passage',0)
        for k,peer in self._frames.items():
            if f.n!=peer.n:
                continue
            if getattr(self.c,'pipes',None) or hasattr(self.c,'installed'):
                x,y,yaw=self.terminal(k)
                yield (*f.local((x,y)),f.angle(yaw)%360,DEPTH,WIDTH,'terminal',0)
            if k==origin:
                continue
            p=self.plan(k)
            owned=self._owned(k)
            paths=self._paths.get(k)
            if paths is None:
                paths=installed(peer,p,owned)
            for x,y,yaw,w,h,kind,z in _footprints(peer,p,owned,paths):
                yield (f.r['w']-x,y,180-yaw,w,h,kind,z)

    def obstacles(self,origin):
        """Plan-space (x,y,yaw,width,depth,kind) for both placement views."""
        return [(*item[:5],'machine' if item[5]=='dock' else item[5]) for item in self._obstacles(origin)]

    def preview_move(self,origin,key,pose,base=None):
        """Return a detached draft, disconnected links and a rejection message."""
        p=self.plan(origin) if base is None else copy.deepcopy(base)
        owned=self._owned(origin)
        if key not in UNITS or key not in owned:
            return p,(),'Önce makineyi satın al'
        if len(pose)!=3 or not all(math.isfinite(t) for t in pose):
            return p,(),'Geçersiz konum'
        p['units'][key]=[pose[0],pose[1],pose[2]%360]
        why=self.validate(origin,p)
        if not why:
            return p,(),''
        pairs=links_for(self._frames[origin],p,owned)
        affected=[name for name,pair in pairs.items() if key in pair]
        # Test the fewest cuts first. An unrelated belt is never disconnected.
        for count in range(1,len(affected)+1):
            for names in itertools.combinations(affected,count):
                candidate=dict(p,links=dict(p['links'],**dict.fromkeys(names,False)))
                error=self.validate(origin,candidate)
                if not error:
                    return candidate,names,''
                why=error
        return p,(),why

    def _environment(self,origin,p,owned,paths):
        f=self._frames[origin]
        obstacles=[(b,_rect(b)) for b in self._obstacles(origin)]
        solids=[b for b,_ in obstacles]
        labels=dict(bank='Zarf istifi',wall='Duvar veya sütun',counter='Gişe',hub='Satış merkezi',
                    passage='Geçiş alanı',terminal='Boru terminali',pocket='Robot teslim cebi',dock='Şarj',
                    machine='Diğer hattın makinesi',belt='Diğer hattın bandı')
        for obj in _footprints(f,p,owned,paths):
            solids.append(obj)
            shape=_rect(obj)
            kind,z=obj[5:]
            for b,rect in obstacles:
                what,level=b[5:]
                if what=='passage' and (kind=='pocket' or z>=C['overhead']):
                    continue
                if what=='pocket' and z>100:
                    continue
                if what=='belt' and (abs(level-z)>=C['clearance'] if kind=='belt' else level>160):
                    continue
                if what in ('machine','terminal','dock') and z>=C['overhead']:
                    continue
                if _hit(shape,rect):
                    return labels[what]+' • yer aç'
        # game-brief / Bant geometrisi. A robot must fit beside its station,
        # then have a full-width route between work areas. A centred 2 m box
        # directly on a heater would intersect the cabinet by construction.
        radius=C['lane']/2
        reach=radius-C['robot']
        stops=[o[:2] for o in solids if o[5] in ('pocket','dock')]
        if f.n:
            r=f.r
            middle=r['w']/2
            edge=r['d']-r['base']-C['entrance']/2
            panel=middle+(C['panelOffset'] if f.reflect else -C['panelOffset'])
            walk=[(middle,edge),(panel,edge)]
            robots=[]
            for x,y,_,w,h,kind,z in solids:
                if kind=='bank' and w<=r['banks']*25:
                    cx=x+math.copysign(w/2+radius,middle-x)
                    for end in (y-h/2+7,y+h/2-7):
                        walk.append((cx,end,C['walk']/2-C['robot']))
                        robots.append((cx,end,reach))
        else:
            walk=[f.local(pos) for pos in C['hallWalk']]
            robots=[f.local(pos) for pos in C['hallRobot']]
        actual=[p[:2] for p in walk]+stops
        if not f.n:
            actual.extend(f.local(pos) for pos in C['hallStops'])
        if not accessible(f.bounds,solids,actual):
            return 'Yaya veya robot yolu kapalı'
        if not accessible(f.bounds,solids,walk,C['walk']/2):
            return 'Yaya yolu veya panoya erişim kapalı'
        robots.extend((*p,reach) for p in stops)
        if not accessible(f.bounds,solids,robots,radius):
            return 'Robot yolu dar'
        return ''

    def validate(self,origin,draft):
        frame=self._frames[origin]
        owned=self._owned(origin)
        if draft['links'].get('tube'):
            locked=self._locked(origin,owned)
            if locked:
                return locked
        reason=validate(frame,draft,owned)
        if reason:
            return reason
        paths=geometry(frame,draft,owned)
        reason=self._environment(origin,draft,owned,paths)
        if reason or not hasattr(self.c.g,'eye'):
            return reason
        old=self.plan(origin)
        placing=getattr(self.c,'placing',None)
        if old==draft and not placing:
            return ''
        # Never publish a valid-looking blueprint that strands the player or a
        # parked cart inside a newly installed solid. Keep old bearings untouched.
        points=[]
        if frame.n==self.c.g.active:
            points.append((*frame.local(self.c.g.eye),C['robot'],C['overhead'],'Önce geri çekil'))
        plant=getattr(self.c,'factory',None)
        if plant:
            for k,line in plant.data['lines'].items():
                if self._frames[k].n==frame.n:
                    for cart in line['cart']:
                        points.append((*frame.local(cart['xy']),C['robot'],100,'Önce robotu taşı'))
        try:
            was=geometry(frame,old,owned)
        except ValueError:
            was={}
        for x,y,r,height,warning in points:
            for key,unit in draft['units'].items():
                if key not in owned or old['units'][key]==unit and placing!=(origin,key):
                    continue
                if inside_unit(x,y,key,unit,r):
                    return warning
            for name,pair in paths.items():
                twin=name in draft['twins']
                if (pair==was.get(name) and twin==(name in old['twins'])
                        and not (placing and placing[0]==origin and placing[1] in pair[:2])):
                    continue
                branches=bifurcate(name,pair[2]) if twin else (pair[2],)
                for branch in branches:
                    if any(z<height and math.hypot(a-x,b-y)<r+LINKS[name][3]/2
                           for a,b,z in samples(branch)):
                        return warning
        return ''

    def commit(self,origin,draft):
        """Return a Turkish reason on rejection, empty string on successful replace."""
        pipes=getattr(self.c,'pipes',None)
        if pipes and pipes.busy(origin):
            return 'Boru hattı dolu • boşalınca uygula'
        old=self.plan(origin)
        attach=not old['links']['tube'] and draft['links'].get('tube')
        if attach:
            old['links']['tube']=True
        if not (attach and old==draft) and not self.c.can_move_line(origin):
            return 'Hat dolu • boşalınca uygula'
        reason=self.validate(origin,draft)
        if reason:
            return reason
        self.data[origin]=copy.deepcopy(draft)
        self._dirty()
        return ''

    def _sync(self):
        stamp=frozenset(self._owned())
        pending=getattr(self.c,'unplaced',{})
        setup=tuple((k,tuple(v)) for k,v in pending.items())
        if stamp!=self._owned_stamp or setup!=self._install_stamp:
            self._dirty()
            self._owned_stamp=stamp
            self._install_stamp=setup
        return stamp

    def _installed(self,origin,p,owned):
        frame=self._frames[origin]
        paths=installed(frame,p,owned)
        if not paths:
            return paths
        def blocked(candidate):
            return self._environment(origin,p,owned,candidate)
        # Newly purchased belts need the same architectural checks as a move.
        # Preserve old layouts if the cabinets themselves predate a fixed socket.
        if blocked(paths) and not blocked({}):
            return installed(frame,p,owned,blocked)
        return paths

    def route(self,origin):
        """Pipeline capabilities. The bag may accept direct output before cassettes."""
        self._sync()
        if origin not in self._routes:
            owned=self._owned(origin)
            p=self.plan(origin)
            f=self._frames[origin]
            paths=self._installed(origin,p,owned) if origin in self.data else geometry(f,p,owned)
            self._paths[origin]=paths
            lengths={k:sum(math.dist(a,b) for a,b in zip(pts,pts[1:])) for k,(_,_,pts) in paths.items()}
            tube=lengths.pop('tube',0.)
            travel=sum(lengths.values())
            labels=[k for k in lengths if k not in ('heat','paper')]
            self._routes[origin]=dict(heat='heat' in paths,check='check' in paths,sort='sort' in paths,
                heat_lanes=2 if 'heat' in paths and 'heat' in p['twins'] else 1,
                paper_lanes=2 if 'paper' in paths and 'paper' in p['twins'] else 1,
                stamp_lanes=2 if labels and all(k in p['twins'] for k in labels) else 1,
                mill='paper' in paths,case='case' in paths,
                tube='tube' in paths,tube_distance=tube/C['beltSpeed'],
                connected='paper' in paths, distance=travel/C['beltSpeed'])
        return self._routes[origin]

    def pose(self,origin,kind):
        """World coordinates of the installed machine, delivery pocket or outfeed."""
        k={'drop':'heater','warm':'heater','waste':'separator','pickup':'case'}.get(kind,kind)
        if k not in UNITS or k not in self._owned(origin):
            return None
        u=(self.data.get(origin) or defaults(origin))['units'][k]
        offset={'drop':delivery_offset(self._frames[origin]),'warm':(50,0),'waste':(0,76),'pickup':(-68,0)}
        z=(22 if self.c.level('basket')>=0 else 2) if kind in ('warm','waste') else 0
        return self._frames[origin].world(*point(u,*offset.get(kind,(0,0))),z)

    def _network(self,origin):
        owned=self._sync()
        n=self._frames[origin].n
        if n not in self._net:
            f=self._frames[origin]
            boxes=list(f.architecture(False))
            boxes.extend(item[:4] for item in self._banks(f) if item[4]=='bank')
            if not n and 'terminal' in owned:
                from PneumaticDesk import HUB
                boxes.append((*HUB[:2],*TERMINAL['hubFootprint']))
            for key,frame in self._frames.items():
                if frame.n!=n:
                    continue
                self.route(key)
                owned=self._owned(key)
                if 'terminal' in owned and self.terminal_clear(key):
                    boxes.append((*self.terminal(key)[:2],WIDTH,DEPTH))
                for k,pos in self.plan(key)['units'].items():
                    if k not in owned or k=='dock':
                        continue
                    poly=[frame.world(*q) for q in polygon(pos,*UNITS[k][3:])]
                    x,y,_=zip(*poly)
                    boxes.append((*frame.world(*pos[:2])[:2],max(x)-min(x),max(y)-min(y)))
                for name,(_,_,pts) in self._paths[key].items():
                    w=LINKS[name][3]
                    if name in self.plan(key)['twins']:
                        w=w*2+8
                    for a,b in zip(pts,pts[1:]):
                        if min(a[2],b[2])>100:
                            continue
                        x,y=frame.world(*a)[:2]
                        u,v=frame.world(*b)[:2]
                        boxes.extend(_strip_boxes((x+u)/2,(y+v)/2,math.degrees(math.atan2(v-y,u-x)),
                                                  math.hypot(x-u,y-v),w))
            self._net[n]=Network(f,boxes)
        return self._net[n]

    def path(self,origin,start,end):
        """Return world waypoints excluding start, including arrival."""
        return self._network(origin).path(tuple(start[:2]),tuple(end[:2]))

    def sources(self,origin):
        """List every approach point in pile index order, including both open sides.

        Only the arm reaches into a deeper column. Avoid running the cart through
        occupied cells as the front of a bank empties. One cache per floor revision.
        """
        frame=self._frames[origin]
        if origin not in self._sources:
            if frame.n:
                self._sources[origin]=[(frame.world(100,p[1]-frame.r['base'])[:2],)
                                       for p in self._piles[origin]]
            else:
                net=self._network(origin)
                targets=[None]*len(Lobby.CELLS)
                for cx,cy,rows,first in Lobby.REGIONS:
                    sides=(1,) if cy<-300 else (-1,) if cy>0 else (1,-1)
                    for col in range(Lobby.COLS):
                        base=first+col*rows
                        x=Lobby.CELLS[base][0]
                        options=[]
                        for sign in sides:
                            y=cy+sign*(rows*7+C['robot']+3)
                            # A cabinet near a corner may require a slight sidestep.
                            for step in (0,15,-15,30,-30,45,-45,60,-60):
                                pos=x+step,y
                                if abs(pos[0]-cx)<=175 and not net.blocked(pos,pos):
                                    options.append(pos)
                                    break
                        targets[base:base+rows]=[tuple(options)]*rows
                self._sources[origin]=targets
        return self._sources[origin]

    def source(self,origin,index,xy):
        """Single direct-distance candidate for a cursor or an unloaded preview."""
        options=self.sources(origin)[index]
        if len(options)==1:
            return options[0]
        return min(options,key=lambda p:(xy[0]-p[0])**2+(xy[1]-p[1])**2)

    def flow(self,origin,progress):
        """Optional transport visual for sources without a ShiftRoute.Run."""
        self._flow[origin]=progress

    def overlay(self,c):
        return c.g.ui and c.page in ('floor','floor_move','floor_bend','floor_links','floor_route','floor_units')

    def tick(self,c,dt):
        """Keep the same physical models on both sides of a doorway."""
        if self.art is None:
            from FloorArt import Art
            self.art=Art(c)
        stamp=self._sync()
        if self._draft and not (c.page or '').startswith(('floor','port_')):
            self._draft=None
        preview=self._draft if self._draft and self.overlay(c) else None
        staging=tuple(a.staged for a in c.g.runs[14])
        cursor=c.cursor if c.page in ('floor_units','floor_links') else 0
        edit=(self._edited,self._key,self._link,self._index,c.page,cursor) if preview else ()
        visible=Sightlines.zones(c)
        key=visible,c.g.furnished,staging,id(preview),edit
        if key!=self._draw:
            self.art.visible=visible
            self.art.draw(c,self,preview,stamp)
            self._draw=key
        self.art.advance(c,self,dt)

    def _stage(self,c,origin):
        self._edited=origin
        self._draft=self.plan(origin)
        self._draw=None

    def _apply(self,c):
        reason=self.commit(self._edited,self._draft)
        if reason:
            c.message(reason)
        else:
            self._discard(c)
            c.message('Düzen kaydedildi')

    def _discard(self,c):
        self._draft=None
        # Return to the layout page without stacking stale editors behind it.
        while c.page!='floor' and c.history and c.history[-1][0].startswith('floor'):
            c.back()
        c.go('floor')

    def _unit(self,c,k):
        self._key=k
        if getattr(c,'placement',None) and k not in self._owned(self._edited):
            c.placement.start(self._edited,k)
        else:
            c.go('floor_move')

    def _shift(self,x=0,y=0,a=0,z=0):
        p=(self._draft['units'][self._key] if self.c.page=='floor_move'
           else self._draft['bends'][self._link][self._index])
        step=C['precise'] if self._fine else C['grid']
        frame=self._frames[self._edited]
        lo,back,hi,front=frame.bounds
        p[0]=max(lo,min(hi,p[0]+step*x))
        p[1]=max(back,min(front,p[1]+step*y))
        if a:
            p[2]=(p[2]+a*C['angle'])%360
        elif z:
            p[2]=min(frame.ceiling-70,max(C['floor'],p[2]+z*C['rise']))
        self._draw=None

    def _grid(self):
        self._fine=not self._fine

    def _select(self,c,k):
        self._link=k
        c.go('floor_route')

    def _toggle(self):
        p=self._draft
        k=self._link
        p['links'][k]=not p['links'][k]
        self._draw=None

    def _twin(self):
        labels=self._draft['twins']
        if self._link in labels:
            labels.remove(self._link)
        else:
            labels.append(self._link)
        self._draw=None

    def _bend(self,c,i):
        bends=self._draft['bends'][self._link]
        if i==len(bends):
            f=self._frames[self._edited]
            pair=links_for(f,self._draft,self._owned(self._edited)).get(self._link)
            if not pair:
                c.message('Önce bağlantıyı kur')
                return
            a,b=endpoints(f,self._draft['units'],self._link,*pair)
            if bends:
                a=bends[-1]
            corner=None
            if not bends and self._link=='paper':
                corner=elbow(a,b,*(self._draft['units'][k] for k in pair))
            bends.append(list(corner) if corner else [round((x+y)/2) for x,y in zip(a,b)])
        self._index=i
        self._draw=None
        c.go('floor_bend')

    def _remove(self,c):
        self._draft['bends'][self._link].pop(self._index)
        self._draw=None
        c.back()

    def _align(self):
        f=self._frames[self._edited]
        nodes=self._draft['bends'][self._link]
        pair=links_for(f,self._draft,self._owned(self._edited)).get(self._link)
        if not pair:
            self.c.message('Önce bağlantıyı kur')
            return
        a=nodes[self._index-1] if self._index else endpoints(f,self._draft['units'],self._link,
             *pair)[0]
        p=nodes[self._index]
        angle=round(math.atan2(p[1]-a[1],p[0]-a[0])/(math.pi/4))*45
        x,y=rotate(math.dist(p[:2],a[:2]),0,angle)
        p[:2]=[a[0]+x,a[1]+y]
        self._draw=None

    def _next(self,c):
        c.lane=1-c.lane
        self._draft=None

    def _reset(self):
        self._draft=defaults(self._edited)
        self._draw=None

    def menu(self,c,page):
        """Placement, link and waypoint controls. Every noncommitted change is reversible."""
        n=c.g.active
        double=n and L.ROOMS[n-1]['lanes']==2
        origin='%d:%d'%(n,c.lane if double else 0)
        if self._draft is None or self._edited!=origin:
            self._stage(c,origin)
        p=self._draft
        if page=='floor':
            rows=[('Makine yerleştir',lambda:c.go('floor_units')),
                  ('Bant planını düzenle',lambda:c.go('floor_links')),
                  ('İlk düzene dön • önizle',self._reset),
                  ('Düzeni uygula',lambda:self._apply(c)),
                  ('Değişiklikleri geri al',lambda:self._discard(c))]
            if getattr(c,'link',None):
                rows.insert(1,('Çıkış ve giriş seç',c.link.start))
            if double:
                rows.insert(0,('Diğer hatta geç',lambda:self._next(c)))
            rows.append((self.validate(origin,p) or 'Bağlantılar uygun',None))
            return 'Yerleşim • '+origin,rows
        if page=='floor_units':
            owned,here=self._owned(),self._owned(origin)
            return 'Makine seç',[(str(i+1)+'  '+v[0]+('  /  Taşı' if k in here else '  /  Kur'),
                      lambda k=k:self._unit(c,k)) if k in owned else (v[0]+' • kilitli',None)
                      for i,(k,v) in enumerate(UNITS.items())]
        if page=='floor_links':
            owned=self._owned(origin)
            requested=links_for(self._frames[origin],p,owned)
            live=self._installed(origin,p,owned)
            locked=self._locked(origin,owned)
            return 'Bağlantı seç',[(v[0]+(' • bağlı' if k in live else ' • engelli' if k in requested
                      else ' • bekliyor' if p['links'][k] else ' • açık'),
                      lambda k=k:self._select(c,k)) if k!='tube' or not locked else (locked,None)
                      for k,v in LINKS.items() if k!='tube' or 'central' in owned]
        if page=='floor_route':
            nodes=p['bends'][self._link]
            rows=[('Bağlantıyı kes' if p['links'][self._link] else 'Bağla',self._toggle)]
            if getattr(getattr(c,'link',None),'active',False):
                rows=[('Bağlantıya dön',c.back)]
            if p['links'][self._link]:
                if self._link!='tube':
                    rows.append(('İkiz bandı sök' if self._link in p['twins'] else 'Ayırıcı + birleştirici',self._twin))
                rows.extend(('Köşe %d'%(i+1),lambda i=i:self._bend(c,i)) for i in range(len(nodes)))
                if len(nodes)<C['maxNodes']:
                    rows.append(('Ara nokta ekle',lambda:self._bend(c,len(nodes))))
            return LINKS[self._link][0],rows
        moving=page=='floor_move'
        u=p['units'][self._key] if moving else p['bends'][self._link][self._index]
        step=C['precise'] if self._fine else C['grid']
        rows=[('Sol   X -',lambda:self._shift(x=-1)),('Sağ   X +',lambda:self._shift(x=1)),
              ('↑ Y -',lambda:self._shift(y=-1)),('↓ Y +',lambda:self._shift(y=1)),
              ('Adım %d cm'%step,self._grid)]
        if moving:
            if getattr(c,'placement',None):
                rows.insert(0,('Odaya yerleştir  /  3B',lambda:c.placement.start(self._edited,self._key)))
            rows.extend([('Sola 15°',lambda:self._shift(a=-1)),('Sağa 15°',lambda:self._shift(a=1)),
                         ('Düzeni uygula',lambda:self._apply(c))])
        else:
            rows.extend([('Yükselt',lambda:self._shift(z=1)),('Alçalt',lambda:self._shift(z=-1)),
                         ('45° hizala',self._align),('Noktayı sil',lambda:self._remove(c))])
        return '%d / %d / %d%s'%(*u,'°' if moving else ' cm'),rows
