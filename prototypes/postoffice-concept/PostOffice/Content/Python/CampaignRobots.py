# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a cart start where it is left and always afford its return journey?
"""Physical cart dispatch against the current machine and building visibility graph."""
import math
import ShiftLayout as L
from FloorPlan import C, EPS
from PlantAccess import level


def _length(start,path):
    return sum(math.dist(p,q) for p,q in zip([start]+path,path)) if path else math.inf


def _return(net,start,drop,dock):
    """Distance in cm via the heater, including the empty leg back to charge."""
    return _length(start,net.path(start,drop))+_length(drop,net.path(drop,dock))


def _inside(frame,xy):
    r=C['robot']
    if not frame.n:
        return -225<xy[0]<2060 and -529<xy[1]<188
    x,y=L.local(frame.r,*xy)
    return r<x<frame.r['w']-r and r<y<frame.r['d']-r


def deploy(c,k):
    """Park the first idle cart at the player's feet without granting new charge."""
    from CampaignFactory import battery
    line=c.factory.data['lines'][k]
    frame=c.floor._frames[k]
    def reject(reason):
        c.message(reason)
        return False
    if frame.n!=c.g.active:
        return reject('Önce bu hatta gel')
    if any(level(c,k,key)<0 for key in ('robot','heater','dock')):
        return reject('Bu hatta robot, ısıtıcı ve şarj istasyonu gerekli')
    if not c.can_move_line(k) or any(cart['mode']!='idle' for cart in line['cart']):
        return reject('Önce hattı boşalt ve durdur')
    xy=tuple(c.g.eye[:2])
    net=c.floor._network(k)
    if not _inside(frame,xy) or net.blocked(xy,xy):
        return reject('Robot için boş zemine geç')
    old=line['cart'][0] if line['cart'] else None
    for origin,other in c.factory.data['lines'].items():
        if c.floor._frames[origin].n==frame.n:
            for cart in other['cart']:
                if cart is not old and math.dist(xy,cart['xy'])<C['robot']*2:
                    return reject('Diğer robottan uzaklaş')
    drop,dock=(c.floor.pose(k,t) for t in ('drop','dock'))
    if not drop or not dock:
        return reject('Önce ısıtıcı ve şarj istasyonu kur')
    drop,dock=drop[:2],dock[:2]
    power=old['power'] if old else battery(frame.n)
    if any(net.blocked(p,p) for p in (drop,dock)):
        return reject('Teslim veya şarj alanını aç')
    if _return(net,xy,drop,dock)>power or _length(xy,net.path(xy,dock))>power:
        return reject('Şarj istasyonuna dönüş için daha yakın bir yer seç')
    cart=dict(xy=xy,path=[],load=[],mode='idle',wait=0.,power=power,yaw=c.g.yaw)
    if old is None:
        line['cart'].append(cart)
    else:
        old.pop('redock',None)
        old.update(cart)
    line['drain']=False
    c.save_delay=.1
    c.message('Robot bırakıldı • Hattı başlat')
    return True


def _banks(c,k,lane):
    """Always visit the home bank first to break exact ties on the same side."""
    yield k,lane
    room,_,side=k.partition(':')
    peer=room+(':1' if side=='0' else ':0')
    if peer in c.lanes:
        yield peer,c.lanes[peer]


def pickup_lane(c,k,lane,a):
    """Old saves stored a local pile index without a source line."""
    origin=a.get('source',k)
    if origin==k:
        return lane
    return next((bank for key,bank in _banks(c,k,lane) if key==origin),None)


def remaining(c,k,lane):
    """A short cassette is not final while the opposite bank still supplies mail."""
    return any(bank.remain() for _,bank in _banks(c,k,lane))


def _options(c,k,lane,reserve):
    """A visible column may serve several piles. Search the route just once per side."""
    ports=c.floor.sources(k)
    lobby=not lane.r['n']
    goals={}
    for i,p in enumerate(lane.data.piles):
        if p[2]<=reserve.get((k,i),0) or not lobby and not lane.available(i):
            continue
        for xy in ports[i]:
            # In the lobby the arm approaches either face, closest exposed row first.
            depth=abs(xy[1]-p[1]) if lobby else 0.
            if xy not in goals or (depth,i)<goals[xy]:
                goals[xy]=(depth,i)
    return goals


def source(factory,k,lane,a):
    """Choose the shortest reachable pickup, reserving both return legs before departure."""
    c=factory.c
    if any(level(c,k,key)<0 for key in ('heater','dock')):
        return False
    drop,dock=(c.floor.pose(k,t) for t in ('drop','dock'))
    if not drop or not dock:
        return False
    drop,dock=drop[:2],dock[:2]
    net=c.floor._network(k)
    here=tuple(a['xy'])
    banks=list(_banks(c,k,lane))
    reserve={}
    size=c.value('robot')
    for owner,_ in banks:
        line=factory.data['lines'][owner]
        if owner!=k and not line['on']:
            continue
        for other in line['cart']:
            if other is not a and other['mode']=='pick':
                spot=(other.get('source',owner),other['index'])
                reserve[spot]=reserve.get(spot,0)+max(0,size-len(other['load']))
    options=[(math.dist(here,p),rank,i,p) for rank,(key,bank) in enumerate(banks)
             for p,(_,i) in _options(c,key,bank,reserve).items()]
    if not options:
        return False
    home=_length(drop,net.path(drop,dock))
    best=None
    short=False
    # Euclidean distance gives a lower bound only. All potentially faster paths
    # are searched, including the far side of a bank when a machine blocks one.
    for lower,rank,i,goal in sorted(options):
        if best and lower>best[0]+EPS:
            break
        if lower+math.dist(goal,drop)+home>a['power']+EPS:
            short=True
            continue
        path=net.path(here,goal)
        length=_length(here,path)
        if not math.isfinite(length):
            continue
        if best and (length,rank,i)>=best[:3]:
            continue
        need=length+_length(goal,net.path(goal,drop))+home
        if need>a['power']+EPS:
            short=True
            continue
        best=length,rank,i,path
    if best:
        _,rank,i,path=best
        a.update(path=path,mode='pick',index=i,source=banks[rank][0])
        return True
    line=factory.data['lines'][k]
    if short:
        goal,mode=(drop,'drop') if a['load'] else (dock,'charge')
        need=_return(net,here,drop,dock) if a['load'] else _length(here,net.path(here,dock))
        if need<=a['power']+EPS and factory._route(k,a,goal,mode):
            line['reason']='Şarj için dönüş'
            return True
    line['reason']='Robot yolu kapalı'
    return False
