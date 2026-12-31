# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can returning a handful and parking a tray preserve every stamp?
"""Campaign batches. The front letter always belongs to ShiftPlay.Game.order.

Every other letter remains a compact [room, side, pile, face, stamp] entry.
Draws made by robots cannot consume these letters until an explicit return.
"""
from StampStock import is_wonder
from CampaignStore import letter_capacity
import ShiftPress as P
import FollowGuide
import PostalCassette as Cassette
import MailTray as Tray

# 22 x 11.2 cm stack, along the free front edge of the existing countertop.
_PARK=P.PARK


class Hands:
    """No second inventory for the lead letter and no duplicate press state."""
    def __init__(self,c):
        self.desk=[]
        self.extra=[]
        self._parked=0
        self._last=None
        self._visible=set()
        self._print={}

    def _capacity(self,c):
        return letter_capacity(c.value('hand'),c.value('tray'))

    def count(self,c):
        """Letters currently available for an explicit factory unload."""
        g=c.g
        if g.order and g.order[0] is not None and g.press.phase=='carry' and not g.peeled:
            return 1+len(self.extra)
        return 0

    def _lane(self,c,item):
        room,side,i,_,_=item
        return (c.g.runs[room][side] if room else c.g.lobby),i

    def _undo(self,c):
        """Rebuild each pile from its bottom. Game restores the front letter last."""
        g=c.g
        if self._parked:
            self.extra.extend(self.desk[-self._parked:])
            del self.desk[-self._parked:]
            self._parked=0
        touched=set()
        for item in reversed(self.extra):
            room,side,i,face,stamp=item
            lane,_=self._lane(c,item)
            pile=lane.data.piles[i]
            pile[2]+=1
            g.mix.restore(room,side,i,pile[2],face)
            g.stock.restore(room,side,i,pile[2],stamp)
            touched.add((lane,i))
        for lane,i in touched:
            lane.restock(i,True)
        self.extra.clear()

    def _append(self,c,target,n):
        g=c.g
        lane,i=target
        pile=lane.data.piles[i]
        room,side=lane.r['n'],lane.side
        n=min(n,pile[2],self._capacity(c)-self.count(c))
        for _ in range(n):
            key=(room,side,i,pile[2])
            self.extra.append([room,side,i,g.mix.take(*key),g.stock.take(*key)])
            pile[2]-=1
        if n:
            lane.restock(i)
        return n

    def unload(self,c):
        """Hand off a whole batch after the caller has verified hopper capacity."""
        if not self.count(c):
            return []
        g=c.g
        stamps=[g.stamp]
        g.order[0].manual+=1
        for item in self.extra:
            self._lane(c,item)[0].manual+=1
            stamps.append(item[-1])
        self.extra.clear()
        g.hand_visible(False)
        g.press.reset()
        g.order=None
        g.drag=0.
        g.ready=False
        return stamps

    def _present(self,c):
        """Resume the top parked envelope without removing any new pile item."""
        g=c.g
        item=self.desk[0]
        if g.till.full and not is_wonder(item[-1]):
            return 'Çanta dolu  /  Gişe 1 veya pul kontrolü'
        g.order=self._lane(c,item)
        g.face,g.stamp=item[-2:]
        self.desk.pop(0)
        FollowGuide.presented(c)
        g.crackle=g.lift=g.flying=g.drag=0.
        g.ready=g.peeled=False
        if hasattr(g,'ink'):
            import unreal as u
            import StampPeel
            for (actor,*_),piece in zip(g.ink,StampPeel.PIECES):
                actor.set_actor_scale3d(u.Vector(piece[4]*.01,piece[5]*.01,.0007))
            g.prints.hand(g.stamp)
            g.actors['hand'].static_mesh_component.set_material(0,g.hand_prints[g.face])
        g.hand_visible(True)
        g.press.take()
        g.press.phase='tray'
        g.sound('PaperLift',.24)
        return 'Tepsiye yerleşti  /  E  Presi kullan'

    def before(self,c,dt,buttons,held):
        """Observe normal edges first. Never steal a sale, press or tutorial action."""
        g=c.g
        if not g.furnished or g.sale.busy or (g.guide and not g.guide.done):
            return None
        if not self.desk and not self.extra and self._capacity(c)<=1:
            return None
        click=bool({'E','LeftMouseButton'} & buttons)
        if g.order:
            if not g.peeled and 'RightMouseButton' in buttons:
                self._undo(c)
                return None
            if not self.count(c) or not click:
                return None
            if g.eye[1]<P.FRONT and g.near(P.TRAY,P.REACH):
                if self.desk and self.extra:
                    return 'Önce bekleyen tepsiyi boşalt  /  Sağ tık geri koy'
                return None
            if not g.press.released:
                return None
            target=g.find()
            if not target or target[0] is None:
                return None
            if self._append(c,target,c.value('grab')):
                g.sound('PaperLift',.22)
                g.press.released=False
                return 'Elde %d / %d  •  Gişe 2’ye götür'%(self.count(c),self._capacity(c))
            return 'Eller dolu  /  Gişe 2’ye götür'
        if not g.active and g.sale._near(g):
            return None
        if self.desk and c.at_desk() and g.eye[1]<P.FRONT and g.near(P.TRAY,P.REACH):
            if click:
                return self._present(c)
            if not buttons:
                return 'E  /  Bekleyen tepsi  •  %d zarf'%len(self.desk)
            return None
        if not click or g.till.full:
            return None
        target=g.find()
        if not target or target[0] is None:
            return None
        g.take(target)
        if not g.order:
            return None
        self._append(c,target,c.value('grab')-1)
        FollowGuide.picked(c)
        return 'E  /  Zarf al  •  %d / %d   Sağ tık geri koy'%(self.count(c),self._capacity(c))

    def after(self,c,dt):
        """Park the tail as a physical desk pile as the press takes its front."""
        g=c.g
        if self.extra and g.press.phase in ('place','tray'):
            self._parked=len(self.extra)
            self.desk.extend(self.extra)
            self.extra.clear()
        if not g.order or g.peeled:
            self._parked=0
        if hasattr(c,'pool'):
            self._draw(c)

    def _draw(self,c):
        g=c.g
        moving=g.furnished and self.count(c)>0
        desk=tuple(map(tuple,self.desk)) if g.furnished else ()
        cabinet=g.furnished and c.level('sorter')>=0
        stocks=tuple(c.trade.data['store'].get('desk',[0]*4)) if cabinet else ()
        carrying=(g.furnished and bool(c.trade.data['hand']) and not c.page and not g.order
                  and not g.flying and not g.sale.busy and not c.day_paused)
        key=(desk,bool(moving),stocks,carrying)
        if not moving and not carrying and self._last==key:
            return
        self._last=key
        if not moving and not desk and not carrying and not cabinet and not self._visible:
            return
        import unreal as u
        from ShiftRoute import put,show
        from ShiftPlay import point
        used=set()

        def box(i,center,r,pitch,dim,mat=None,stamp=None):
            actor=c.pool('extra',i)
            used.add(i)
            if i not in self._visible:
                show(actor,True)
            style=(dim,mat,stamp)
            if self._print.get(i)!=style:
                actor.set_actor_scale3d(u.Vector(*[n*.01 for n in dim]))
                if stamp is not None:
                    g.prints.stack(actor,stamp)
                elif mat is not None:
                    actor.static_mesh_component.set_material(0,mat)
                self._print[i]=style
            put(actor,center,r,pitch)

        if cabinet:
            # Four labelled drawers between the legs of Gişe 2. Pull out stocked
            # drawers, leaving the original starter letters and press tray clear.
            m=c.hud.materials
            box(214,(455,P.STATION_Y+21,78),0,0,(78,40,40),m['walnut'])
            box(215,(455,P.STATION_Y+.4,78),0,0,(75,1.3,37),m['ebony'])
            for i,n in enumerate(stocks):
                x=437+36*(i%2)
                z=87-18*(i//2)
                j=216+4*i
                y=214.-min(5.,n*.5) if n else 215.
                box(j,(x,(y+220)*.5+P.SHIFT_Y,z),0,0,(34,220-y,16),m['teal'])
                box(j+1,(x-7,y+P.SHIFT_Y-.35,z),0,0,(12,.8,10),m['brass'])
                box(j+2,(x-7,y+P.SHIFT_Y-.85,z),90,90,(8,10,.12),stamp=i)
                box(j+3,(x+8,y+P.SHIFT_Y-.85,z),0,0,(9,2,2),m['brass'] if n else m['iron'])
        if carrying:
            # Use the station's full-size asset on a reserved hand actor.
            from CharacterMotion import offset
            pivot=point(g.eye,g.pitch,g.yaw,*offset(getattr(c,'gait',None),(41.,19.,-13.)))
            actor=c.pool('extra',232)
            used.add(232)
            load=Cassette.held(c.trade.data)
            if 232 not in self._visible or load!=self._print.get(232):
                if load:
                    Cassette.fit(actor,window=True)
                    if load[0]:
                        self._print[34]=Cassette.insert(c.pool('extra',34),*load)
                else:
                    Cassette.fit(actor)
                self._print[232]=load
                show(actor,True)
            put(actor,pivot,g.yaw,g.pitch)
            if load and load[0]:
                used.add(34)
                fill=c.pool('extra',34)
                if 34 not in self._visible:
                    show(fill,True)
                put(fill,point(pivot,g.pitch,g.yaw,0,0,self._print[34]),g.yaw,g.pitch)
        def prop(i,name,center,yaw,pitch,scale=(1.,1.,1.)):
            actor=c.pool('extra',i)
            used.add(i)
            if self._print.get(i)!=(name,scale):
                asset=Tray.mesh(name)
                component=actor.static_mesh_component
                component.set_static_mesh(asset)
                component.set_material(0,asset.get_material(0))
                actor.set_actor_scale3d(u.Vector(*scale))
                self._print[i]=(name,scale)
            if i not in self._visible:
                show(actor,True)
            put(actor,center,yaw,pitch)

        if desk:
            x,y,z=_PARK
            sx,sy,sz=Tray.DESK_SCALE
            prop(30,'Cradle',_PARK,90.,0.,Tray.DESK_SCALE)
            for i,name,(dx,dy,dz) in Tray.packets(len(desk)-1):
                prop(i,name,(x-dy*sy,y+dx*sx,z+dz*sz),90.,0.,Tray.DESK_SCALE)
            top=z+Tray.top(len(desk)-1)*sz
            box(Tray.DESK_TOP,(x,y,top),0,0,(22,11.2,.2*sz),g.stack_prints[desk[0][-2]])
            box(33,(x+7.5,y-2.7,top+.134),0,0,(3.3,3,.06),stamp=desk[0][-1])
        if moving:
            eye,yaw,pitch=g.paper_pose()
            n=len(self.extra)
            if c.value('tray')>0:
                bed=point(eye,pitch,yaw,0,0,-Tray.top(n))
                prop(65,'Cradle',bed,yaw,pitch)
                for i,name,delta in Tray.packets(n):
                    prop(35+i,name,point(bed,pitch,yaw,*delta),yaw,pitch)
                for j,slot in enumerate(Tray.DIVIDERS,1):
                    cut=j*c.value('hand')
                    if cut>n:
                        break
                    tab=point(bed,pitch,yaw,-9.39,(j-2)*4.48,(n+1-cut)*Tray.STEP)
                    prop(slot,'Index',tab,yaw,pitch)
            else:
                for j,item in enumerate(self.extra):
                    i=j+1
                    center=point(eye,pitch,yaw,-.13*i,.22*i,-.18*i)
                    # Bare-hand sheets keep their cube mesh even after a campaign reset.
                    box(39+j,center,yaw,pitch,(18,31,.16),g.hand_prints[item[-2]])
        for i in self._visible-used:
            show(c.pool('extra',i),False)
        self._visible=used
