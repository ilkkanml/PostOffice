# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does each robot sale pass through Gişe 1 exactly once?
"""Physical cassette dispatch with serializable waypoints and exclusive trade slips."""
import math
import ShiftLayout as L
import PostalCassette as Cassette
from PostalRobots import Rig
from SalesHandling import Handling
from PlantAccess import level, value

TILL=(651.,154.)
CROSS=(1420.,91.)
PARK=(655.,164.)
SPEED=255.  # cm/s. Cart always travels through real gateways.
SWAP=.65
REACH=63.
STATES={'idle':'Gişede','dock':'Şarja gidiyor','charge':'Şarjda',
        'case':'Kasete gidiyor','load':'Yüklüyor','sell':'Gişe 1 yolunda',
        'unload':'Teslim ediyor','empty':'Boş kaset dönüşü',
        'home':'Boş dönüş','wait':'Yol bekliyor'}


def gateways(n):
    """From the open crossing in the lobby to the door's inner threshold."""
    if n==0:
        return []
    r=L.ROOMS[n-1]
    axis=L.AXES[0 if r['side']>0 else 1]
    x=r['centre']
    turns=[(1420.,axis)] if r['side']<0 else []
    if n!=14:
        turns.extend([(2020.,axis),(2190.,axis),(x,axis)])
    turns.append((x,r['edge']+r['side']*92))
    return turns


def _path(c,key,a,b):
    """Avoid live machines, including placements made after the last journey."""
    p=c.floor.path(key,a,b)
    return [list(pt[:2]) for pt in p] if p else []


def _join(a,b):
    return a+b if a and b else []


def to_gate(c,key):
    """Plan hall and corridor separately from the interior."""
    n=int(key.split(':')[0])
    if not n:
        return [list(TILL)]
    return _join(_path(c,'0:0',TILL,CROSS),[list(x) for x in gateways(n)])


def _approach(c,key,start):
    """Stop at the edge of the cassette cabinet, never in its center."""
    stop=c.floor.pose(key,'case') if level(c,key,'case')>=0 else None
    if stop is None:
        return []
    p=_path(c,key,start,stop[:2])
    if not p:
        return []
    x,y=stop[:2]
    # Prefer an unobstructed side and avoid squeezing the cart into a wall.
    net=getattr(c.floor,'_net',{}).get(int(key.split(':')[0]))
    n=int(key.split(':')[0])
    a=math.atan2(start[1]-y,start[0]-x)
    for turn in (0,1,-1,2,-2,3,-3,4,5,-5,6,-6,7,-7,8):
        z=a+turn*math.pi/8
        u,v=x+REACH*math.cos(z),y+REACH*math.sin(z)
        if n:
            r=L.ROOMS[n-1]
            i,j=L.local(r,u,v)
            if not (30<i<r['w']-30 and 30<j<r['d']-30):
                continue
        elif not(-225<u<2060 and -529<v<188):
            continue
        if net and net.blocked((u,v),(u,v)):
            continue
        path=_path(c,key,start,(u,v))
        if path:
            return path
    return []


class SalesCourier:
    """One carrier. Stock lives only in the trade ledger, including in transit."""
    def __init__(self,c):
        self.data=dict(mode='idle',pos=list(TILL),yaw=90.,route=[],origin='',
                       slips=[],empty=0,pause=0.,last='',count=0,cycle=0)
        self.art=None
        self.wait=0.
        self.visible=None

    def status(self):
        """Short HUD status with the current load."""
        d=self.data
        return 'Satış  •  %s  •  %d kaset'%(STATES[d['mode']],len(d['slips']) or d['empty'])

    def _ride(self,mode,path):
        d=self.data
        if not path:
            d['resume']=mode
            d['mode']='wait'
            d['pause']=1.
            return
        d['mode']=mode
        d['route']=[list(p[:2]) for p in path]
        d['pause']=0.

    def _next(self,c):
        d=self.data
        ready=[]
        for key in c.trade.origins():
            if key=='desk' or ':' not in key:
                continue
            n=int(key.split(':')[0])
            if getattr(c,'pipes',None) and c.pipes.connected(key):
                continue
            if (n<=c.unlocked and c.factory.powered(n) and level(c,key,'case')>=0
                    and value(c,key,'dock') and c.floor.pose(key,'case')):
                ready.append(key)
        if not ready:
            return
        # Stable round robin. A fast lobby cassette cannot starve distant rooms.
        ready.sort(key=lambda k:(k<=d['last'],k))
        for k in ready:
            dock=c.floor.pose(k,'dock')
            if not dock:
                continue
            gate=to_gate(c,k)
            if not gate:
                continue
            path=_path(c,k,gate[-1],dock[:2])
            if path and _approach(c,k,dock[:2]):
                d['origin']=k
                self._ride('dock',gate+path)
                return

    def _depart(self,c,mode):
        d=self.data
        k=d['origin']
        gate=to_gate(c,k)
        out=[]
        if gate:
            out=_path(c,k,d['pos'],gate[-1])
            if out:
                out+=list(reversed(gate[:-1]))+[list(TILL)]
        self._ride(mode,out)

    def _return(self,c):
        d=self.data
        k=d['origin']
        gate=to_gate(c,k)
        self._ride('empty',_join(gate,_approach(c,k,gate[-1])) if gate else [])

    def _arrive(self,c):
        d=self.data
        phase,k,pos=d['mode'],d['origin'],d['pos']
        n=int(k.split(':')[0]) if k else 0
        if phase=='idle':
            self._next(c)
            if d['mode']=='idle':
                d['pause']=.42
            return
        if phase=='wait':
            mode=d['resume']
            if mode=='empty' or (mode=='case' and d['empty']):
                # A moved cabinet can invalidate only the last few metres.
                # Keep the shell and replan from here, not from the till.
                if math.dist(pos,TILL)<1.:
                    self._return(c)
                else:
                    self._ride('empty',_approach(c,k,pos))
            elif mode in ('sell','home'):
                self._depart(c,mode)
            else:
                # Recheck the installation and current position before retrying.
                d['mode']=mode
                self._arrive(c)
            return
        if phase=='dock':
            dock=c.floor.pose(k,'dock') if value(c,k,'dock') else None
            if not dock or level(c,k,'case')<0:
                self._depart(c,'home')
            elif math.dist(pos,dock[:2])>2:
                self._ride('dock',_path(c,k,pos,dock[:2]))
            else:
                d['mode']='charge'
        elif phase=='case' or phase=='empty':
            station=c.floor.pose(k,'case') if level(c,k,'case')>=0 else None
            if not station or math.dist(pos,station[:2])>REACH+1.:
                if not station and not d['empty']:
                    self._depart(c,'home')
                else:
                    self._ride('empty' if d['empty'] else 'case',_approach(c,k,pos))
                return
            if d['empty']:
                d['empty']=0
                d['last']=k
                # Bring empties back to the same cabinet, then queue for another
                # charge here only if another slip is actually ready on this line.
                dock=c.floor.pose(k,'dock') if value(c,k,'dock') else None
                if (dock and k in c.trade.origins() and len(c.trade.origins())==1
                        and c.factory.powered(n)
                        and not (getattr(c,'pipes',None) and c.pipes.connected(k))):
                    self._ride('dock',_path(c,k,pos,dock[:2]))
                else:
                    self._depart(c,'home')
                return
            d['mode']='load'
            d['pause']=SWAP
        elif phase=='load':
            station=c.floor.pose(k,'case') if level(c,k,'case')>=0 else None
            if not station or (getattr(c,'pipes',None) and c.pipes.connected(k)):
                self._depart(c,'home')
                return
            if math.dist(pos,station[:2])>REACH+1.:
                self._ride('case',_approach(c,k,pos))
                return
            if not c.factory.powered(n):
                d['pause']=.25
                return
            boxes=c.trade.pickup(k,c.value('seller'))
            d['slips']=[{'id':box['id']} for box in boxes]
            self._depart(c,'sell' if boxes else 'home')
        elif phase=='sell':
            d['mode']='unload'
            d['pause']=SWAP
        elif phase=='unload':
            if math.dist(d['pos'],TILL)>1.:
                self._depart(c,'sell')
                return
            delivered=c.trade.deliver(c,d['slips'],True)
            d['count']+=delivered
            d['empty']=len(d['slips'])
            d['slips']=[]
            d['cycle']+=1
            if delivered and math.dist(c.g.eye[:2],TILL)<370:
                c.g.sound('TillLatch',.17)
            self._return(c)
        elif phase=='home':
            d.update(mode='idle',origin='',pause=.14)

    def _step(self,c,dt):
        d=self.data
        while dt>1e-7:
            if d['pause']>0.:
                advance=min(dt,d['pause'])
                d['pause']-=advance
                dt-=advance
            elif d['route']:
                tx,ty=d['route'][0]
                x,y=d['pos']
                length=math.hypot(tx-x,ty-y)
                motion=min(dt*SPEED,length)
                if motion>.0001:
                    d['yaw']=math.degrees(math.atan2(ty-y,tx-x))
                if length<=motion+1e-6:
                    d['pos']=d['route'].pop(0)
                else:
                    d['pos']=[x+motion*(tx-x)/length,y+motion*(ty-y)/length]
                dt-=motion/SPEED
            elif d['mode']=='charge':
                k=d['origin']
                n=int(k.split(':')[0])
                dock=c.floor.pose(k,'dock') if value(c,k,'dock') else None
                if not dock or math.dist(d['pos'],dock[:2])>2. or level(c,k,'case')<0:
                    if hasattr(c.factory,'data'):
                        c.factory.data['charge'].get(str(n),{}).pop('sales',None)
                    d['mode']='dock'
                    self._arrive(c)
                    return
                if not c.factory.powered(n):
                    return
                if c.factory.charge(n,'sales',dt):
                    self._ride('case',_approach(c,k,d['pos']))
                return
            else:
                self._arrive(c)

    def tick(self,c,dt):
        """Execute physical travel before crediting deliveries, even off-camera."""
        active=c.value('seller')>0
        if active:
            self._step(c,dt)
        if not hasattr(c,'pool'):
            return
        if active and self.art is None:
            self.art=SalesCart(c)
        if self.art:
            visible=active and c.g.furnished and math.dist(c.g.eye[:2],self.data['pos'])<1750
            if visible or self.visible!=visible:
                self.art.render(self.data,visible)
            self.visible=visible


class SalesCart:
    """The delivery rig owns extra 70–77. Four reusable cassette sets occupy 78–89."""
    def __init__(self,c):
        import unreal as u
        self.c=c
        self.covered=None
        self.motion=Handling()
        self.rig=Rig(c,70,'Sale')
        self.lifting={}
        self.parts=[]
        self.signature=None
        cube=u.load_asset('/Engine/BasicShapes/Cube')
        brass=u.load_asset('/Game/Night/Surfaces/MI_brass')
        for n in range(1,5):
            # The first shell rests on the deck; each next one sits on its lid.
            z=28.+(n-.5)*Cassette.HEIGHT
            shell=c.pool('extra',78+len(self.parts))
            Cassette.fit(shell)
            self.parts.append((shell,(0,0,z),n))
            # Negative slots are retaining bands, shown only on full dispatches.
            for side in (-1,1):
                band=c.pool('extra',78+len(self.parts))
                band.static_mesh_component.set_static_mesh(cube)
                band.static_mesh_component.set_material(0,brass)
                band.set_actor_scale3d(u.Vector(.0012,.0072,.034))
                band.set_actor_enable_collision(False)
                self.parts.append((band,(-6.12,6.*side,z-.55),-n))

    def _cover(self,key):
        """The cabinet and the carrier must never display the same shell."""
        if key==self.covered:
            return
        from ShiftRoute import show
        art=self.c.floor.art
        if art:
            for origin in (self.covered,key):
                actors=art.pickups.get((origin,'case'))
                if actors and origin not in getattr(art,'racks',{}):
                    show(actors[0],origin!=key)
        self.covered=key

    def render(self,d,visible):
        """Keep shells and retaining bands on the moving cradle, including returns."""
        from ShiftRoute import put,show
        full=len(d['slips'])
        count=max(full,d['empty'])
        yaw=d['yaw']
        grip=None
        if visible and d.get('origin'):
            yaw,grip=self.motion.pose(self.c,d,SWAP,TILL)
        elif not visible:
            self.motion=Handling()
        covered=None
        self.lifting.clear()
        if grip:
            port,angle,progress,inbound,count=grip
            if d['mode']=='load':
                full=count
                self.lifting[d['origin']]=count
            (x,y,bottom),yaw=self.rig.transfer(d['pos'],yaw,0,count,port,angle,progress,inbound)
            if d['mode']=='load':
                stock=self.c.trade.data['out'].get(d['origin'],())
                # Reveal the next shell once the departing stack has cleared it.
                if len(stock)<=count or (progress<.5 and bottom<port[2]+Cassette.HEIGHT):
                    covered=d['origin']
        else:
            x,y=d['pos']
            bottom=28.
            if visible and d.get('origin'):
                from ChargePose import park
                x,y=park(self.c,d['origin'],'sales',d['pos'],d['mode'] in ('dock','charge'))
            # A cancelled pickup or interrupted charge has no load to grip.
            mode='idle' if d['mode']=='load' and d.get('origin') else d['mode']
            location=d['pos'] if (x,y)==tuple(d['pos']) else (x,y)
            self.rig.render(location,yaw,mode,full,visible,d.get('pause',0.))
        self._cover(covered)
        sig=(visible,count,full,x,y,bottom,yaw)
        if sig==self.signature:
            return
        changed=self.signature is None or self.signature[:3]!=sig[:3]
        self.signature=sig
        angle=math.radians(yaw)
        a,b=math.cos(angle),math.sin(angle)
        for obj,(dx,dy,z),slot in self.parts:
            loaded=slot<=count if slot>0 else -slot<=full
            if visible and loaded:
                put(obj,(x+a*dx-b*dy,y+b*dx+a*dy,bottom+z-28.),yaw)
            if changed:
                show(obj,visible and loaded)
