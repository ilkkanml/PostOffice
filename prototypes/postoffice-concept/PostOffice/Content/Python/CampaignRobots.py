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


def _options(factory,k,lane,a):
    """A visible column may serve several piles. Search the route just once per side."""
    c=factory.c
    ports=c.floor.sources(k)
    lobby=not lane.r['n']
    reserve={}
    size=c.value('robot')
    for other in factory.data['lines'][k]['cart']:
        if other is not a and other['mode']=='pick':
            i=other['index']
            reserve[i]=reserve.get(i,0)+max(0,size-len(other['load']))
    goals={}
    for i,p in enumerate(lane.data.piles):
        if p[2]<=reserve.get(i,0) or not lobby and not lane.available(i):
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
    options=_options(factory,k,lane,a)
    if not options:
        return False
    home=_length(drop,net.path(drop,dock))
    best=None
    short=False
    # Euclidean distance gives a lower bound only. All potentially faster paths
    # are searched, including the far side of a bank when a machine blocks one.
    for lower,i,goal in sorted((math.dist(here,p),i,p) for p,(_,i) in options.items()):
        if best and lower>best[0]+EPS:
            break
        if lower+math.dist(goal,drop)+home>a['power']+EPS:
            short=True
            continue
        path=net.path(here,goal)
        length=_length(here,path)
        if not math.isfinite(length):
            continue
        if best and (length,i)>=best[:2]:
            continue
        need=length+_length(goal,net.path(goal,drop))+home
        if need>a['power']+EPS:
            short=True
            continue
        best=length,i,path
    if best:
        a.update(path=best[2],mode='pick',index=best[1])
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
