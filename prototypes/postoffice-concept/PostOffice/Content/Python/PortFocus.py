# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a turned machine expose independently aimable ports on either lane?
"""Mirror FloorArt._ports and FloorArt._outlet in the current committed floor frame."""
import json
import math
from collections import namedtuple
from pathlib import Path

from CampaignStore import CONFIG
from FloorPlan import UNITS, point, rotate

Port=namedtuple('Port','origin unit kind item xyz yaw radius link')
DATA=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
REACH=CONFIG['line']['reach']
AIM=DATA['aim']


def _active(c,visible=None):
    if not getattr(c.g,'furnished',True):
        return
    for k,lane in c.lanes.items():
        frame=c.floor._frames[k]
        if (frame.n==c.g.active if visible is None else frame.n in visible) and not getattr(lane,'staged',False):
            yield k,frame


def ports(c,visible=None):
    """Give art, hands and conveyor editing the same physical world anchors."""
    f=c.floor
    for k,frame in _active(c,visible):
        f.route(k)
        paths=f._paths[k]
        units=(f.data.get(k) or f.plan(k))['units']
        owned=f._owned(k)
        for unit in UNITS:
            if unit not in owned:
                continue
            pose=units[unit]
            for kind,item,x,y,z,yaw,radius,link in DATA[unit]:
                if unit=='separator':
                    if kind=='input' and not frame.n:
                        x,y,z,yaw=DATA['lobbyIntake']
                    elif kind=='panel' and not frame.n:
                        x,yaw=-x,180-yaw
                    elif kind=='output' and item=='stamp' and 'check' in paths:
                        x=DATA['checkOffset']
                elif unit=='sorter' and kind=='panel' and not frame.n:
                    # The lobby's pneumatic inlet occupies the opposite aisle.
                    y,yaw=-y,-yaw
                # In the absence of a reader or a sorter the cassette can
                # receive stamps directly from the preceding installed output.
                if (item=='stamp' and kind in ('output','socket') and 'case' in paths
                        and paths['case'][0]==unit):
                    link='case'
                xyz=frame.world(*point(pose,x,y),z)
                angle=frame.angle(pose[2]+yaw)%360
                yield Port(k,unit,kind,item,xyz,angle,radius,link)
                if kind!='output' or item not in ('paper','warm'):
                    continue
                # Dropped items can outlive a later belt connection. Expose
                # their real pile as well as the mouth, never an empty floor.
                if c.factory.data['lines'][k][item]:
                    pos=f.pose(k,'warm' if item=='warm' else 'waste')
                    yield Port(k,unit,kind,item,pos,angle,DATA['pickupRadius'],link)


def _crosses(eye,target,xy,yaw,width,depth,top):
    """Slab intersection in the blocker's axes, limited to the eye-to-target segment."""
    x,y=xy
    a,b=rotate(eye[0]-x,eye[1]-y,-yaw)
    x,y=rotate(target[0]-x,target[1]-y,-yaw)
    start,end=0.,1.
    for pos,delta,half in ((a,x-a,width*.5),(b,y-b,depth*.5),
                           (eye[2]-top*.5,target[2]-eye[2],top*.5)):
        if abs(delta)<1e-6:
            if abs(pos)>half:
                return False
            continue
        lo,hi=(-half-pos)/delta,(half-pos)/delta
        start=max(start,min(lo,hi))
        end=min(end,max(lo,hi))
        if start>=end:
            return False
    return True


def _hidden(c,p):
    """Don't reach through another cabinet, a post or the next lane's machine."""
    eye=c.g.eye
    f=c.floor
    frame=f._frames[p.origin]
    for x,y,w,d in frame.architecture(False):
        if _crosses(eye,p.xyz,(x,y),0,w,d,frame.ceiling):
            return True
    for k,other in _active(c):
        units=(f.data.get(k) or f.plan(k))['units']
        owned=f._owned(k)
        for key,(_,_,_,width,depth) in UNITS.items():
            if key not in owned or (key==p.unit and k==p.origin):
                continue
            top=DATA['tops'][key]
            if top<=p.xyz[2]:
                continue
            x,y,turn=units[key]
            inset=AIM['boxInset']
            if _crosses(eye,p.xyz,other.world(x,y)[:2],other.angle(turn),width-inset,depth-inset,top):
                return True
        if getattr(c,'pipes',None) and f.terminal_clear(k):
            from FloorPlan import DEPTH, WIDTH, TOP
            x,y,yaw=f.terminal(k)
            if _crosses(eye,p.xyz,(x,y),yaw,DEPTH,WIDTH,TOP):
                return True
    return False


def focus(c):
    """Choose a visible surface by aim alone. Inventory never redirects a click."""
    eye,ray=c.g.eye,c.g.look
    ranked=[]
    for p in ports(c):
        dx,dy,dz=(v-u for u,v in zip(eye,p.xyz))
        if dx*dx+dy*dy>REACH*REACH:
            continue
        depth=dx*ray[0]+dy*ray[1]+dz*ray[2]
        if depth<=0:
            continue
        off=math.sqrt(max(0.,dx*dx+dy*dy+dz*dz-depth*depth))
        radius=min(p.radius,depth*AIM['spread'])
        if off>radius:
            continue
        # Buttons, cassette, drops, dock and two sockets face upwards.
        flat=(p.kind=='button' or p.unit=='dock' or p.xyz[2]<30 or
              (p.kind=='socket' and p.unit in ('checker','sorter')) or
              (p.kind=='output' and p.item=='case'))
        if not flat and rotate(dx,dy,-p.yaw)[0]>AIM['rearTolerance']:
            continue
        ranked.append((off/radius+depth*AIM['depthWeight'],p))
    for _,port in sorted(ranked):
        if not _hidden(c,port):
            return port
    return None
