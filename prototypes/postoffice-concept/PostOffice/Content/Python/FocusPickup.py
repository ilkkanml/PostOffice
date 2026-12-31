# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which physical pickup will the current interaction actually take?
"""A single, occlusion-aware outer glow on the actionable world pickup."""
import math

import ShiftPress as Press
import PostalCassette as Cassette
from MachineStation import DESK,HEIGHT
from MailTray import DESK_TOP


def _sheet(actor,width,depth,*details):
    p=actor.get_actor_location()
    return ((p.x,p.y,p.z),actor.get_actor_rotation().yaw,width,depth,(actor,*details))


def _station(c,hint):
    # Use the same station selection as E/O/R. Never run control() a second time.
    d=c.trade.data
    if d['hand'] or c.factory.carry()[1]:
        return None
    output=hint.startswith(('E   /   Kaseti al','E   /   Mühürle ve al','E   /   Pulları al',
                            'E   /   Yerden al','E   /   Sepet'))
    loose=any(s.startswith('O   Çıkıştan') for s in c.stations.lines)
    parked=any(s.startswith('R   Kaseti geri al') for s in c.stations.lines)
    if not (output or loose or parked):
        return None
    key,part=c.stations.focus(c)
    if not key:
        return None
    if part in ('warm','waste'):
        # Follow the actual falling paper or top sheet, even after the line moves.
        for out in c.floor.art.drops:
            if out['origin']==key and out['kind']==part:
                n=min(len(out['stack']),out['count'] or 0)
                if n:
                    return _sheet(out['stack'][n-1],13.,21.,out.get('mark'))
        return None
    if not (parked and d.get('parked',{}).get(key)):
        q=d['out'].get(key)
        if not q or not c.near_output(key):
            return None
        box=q[0]
        if box['bag'] and (sum(c.g.bag.values()) or box['n']>c.g.till.capacity):
            return None
        if key!='desk' and box.get('port','separator' if box['bag'] else 'case')!=part:
            return None
    # Loose stamps and parked cases have no independent mesh. Use the local outlet.
    if key=='desk':
        if part=='checker':
            actors=c.art.checker_pickup
        else:
            # The nearest of the four physical drawer pulls at the desk.
            pulls=(c.pool('extra',219+4*i) for i in range(4))
            def aim(actor):
                p=actor.get_actor_location()
                v=tuple(a-b for a,b in zip((p.x,p.y,p.z),c.g.eye))
                return math.hypot(*v)**2-sum(a*b for a,b in zip(v,c.g.look))**2
            actors=(min(pulls,key=aim),)
        return (DESK[part],0.,22.,14.,actors)
    pos=c.floor.pose(key,part)
    if not pos:
        return None
    actors=c.floor.art.pickups.get((key,part),())
    if part=='case':
        if actors and actors[0] is not None:
            return _sheet(actors[0],Cassette.DEPTH,Cassette.WIDTH)
        return None
    return ((pos[0],pos[1],pos[2]+HEIGHT[part]),0.,22.,16.,actors)


def _target(g,hint):
    c=g.campaign
    if not g.ui or not g.furnished or c.page or g.sale.busy or g.flying or g.view_start is not None:
        return None
    if g.order:
        # Another top letter is available only after releasing the pickup input.
        if (g.press.phase!='carry' or not g.press.released or not g.guide.done or
                not c.hands.count(c) or c.hands.count(c)>=c.hands._capacity(c) or
                (g.eye[1]<Press.FRONT and g.near(Press.TRAY,Press.REACH))):
            return None
    elif hint.startswith('E   /   Çekmeceden defteri al'):
        # CounterArt reserves extra 313 for the actual moving front cover.
        if not c.book and c.art.extension>0 and c.at_till() and not g.bag:
            details=(c.pool('extra',i) for i in range(308,328) if i!=313)
            return _sheet(c.pool('extra',313),17.8,15.6,*details)
        return None
    elif hint.startswith('E  /  Bekleyen tepsi'):
        if c.hands.desk:
            return _sheet(c.pool('extra',DESK_TOP),22.,11.2,c.pool('extra',33))
        return None
    elif not hint.startswith('E   /   Ustteki zarfi al'):
        return _station(c,hint) if c.book else None

    pick=g.find()
    if not pick or (not g.order and not g.has_space(pick)):
        return None
    lane,i=pick
    if lane is None:
        if g.order:
            return None
        return _sheet(g.actors['intro'+str(i)],32.,18.,g.actors.get('stamp'+str(i)))
    if lane.visible and lane.data.piles[i][2]:
        group=lane.stock[i][0]
        return _sheet(group[1],22.,11.2,group[2])
    return None


def _bounds(g,item,w,h,fov):
    """Project the top face into the DPI-independent QuietHUD coordinate system."""
    centre,turn,width,depth=item[:4]
    x,y,z=(a-b for a,b in zip(centre,g.eye))
    yaw,pitch,angle=map(math.radians,(g.yaw,g.pitch,turn))
    cy,sy=math.cos(yaw),math.sin(yaw)
    cp,sp=math.cos(pitch),math.sin(pitch)
    co,si=math.cos(angle),math.sin(angle)
    lens=w*.5/math.tan(math.radians(fov*.5))
    px,py=[],[]
    for i in (-width*.5,width*.5):
        for j in (-depth*.5,depth*.5):
            dx,dy=x+i*co-j*si,y+i*si+j*co
            along=dx*cy+dy*sy
            distance=along*cp+z*sp
            if distance<=1.:
                return None
            px.append((dy*cy-dx*sy)*lens/distance)
            py.append((along*sp-z*cp)*lens/distance)
    left,top,right,bottom=min(px),min(py),max(px),max(py)
    # Near-distance interaction can still be allowed behind or beside the player.
    # Only light the silhouette when the object itself is close to the gaze.
    if math.hypot(max(0.,left,-right),max(0.,top,-bottom))>lens*.18:
        return None
    cx,cy=(w+left+right)/2,(h+top+bottom)/2
    rx,ry=max(16.,(right-left)/2+5.),max(11.,(bottom-top)/2+5.)
    # An aimed envelope at arm's length may straddle the viewport. Clipping
    # its halo is preferable to switching the entire pass off at the margin.
    return (max(0.,cx-rx),max(0.,cy-ry),min(w,cx+rx),min(h,cy+ry))


class FocusPickup:
    """One camera pass while aimed. Only change component flags on target transitions."""
    def __init__(self,g):
        import unreal as u
        self.g=g
        self.camera_type=u.CameraComponent
        self.material=u.load_asset('/Game/Night/Stationery/M_PickupGlow')
        self.last=None
        self.changed=[]

    def _focus(self,actors):
        if actors==self.last:
            return
        # Parts may be returned to a pool and used for a different purpose.
        for actor in self.changed:
            actor.static_mesh_component.set_render_custom_depth(False)
        self.changed.clear()
        if actors:
            for actor in actors:
                mesh=actor.static_mesh_component
                if not mesh.get_editor_property('render_custom_depth'):
                    mesh.set_render_custom_depth(True)
                    self.changed.append(actor)
            if not self.last:
                camera=self.g.pawn.get_component_by_class(self.camera_type)
                camera.add_or_update_blendable(self.material,1.)
        elif self.last:
            camera=self.g.pawn.get_component_by_class(self.camera_type)
            camera.remove_blendable(self.material)
        self.last=actors

    def draw(self,hint):
        g=self.g
        art=getattr(g.campaign,'port_art',None)
        if art and art.highlight and not g.campaign.page and g.ui:
            self._focus(tuple(art.highlight))
            return
        item=_target(g,hint)
        actors=None
        if item and _bounds(g,item,g.quiet.w,g.quiet.h,g.cam.get_fov_angle()):
            actors=tuple(a for a in item[4] if a is not None) or None
        self._focus(actors)
