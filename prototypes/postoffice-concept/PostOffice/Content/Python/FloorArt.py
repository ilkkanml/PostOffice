# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the line be moved and rerouted while retaining the physical Blender assets?
"""World placement and a rotation-aware drafting inset for FloorPlan."""
import math
import unreal as u
import PostalCassette as Cassette
import HopperArt
import BeltTravel
import PneumaticArt
from ChargePose import Dock
from ShiftRoute import put, show
from CampaignStore import CONFIG
from FloorPlan import C, UNITS, LINKS, Z, EPS, geometry, point, rotate, links_for, bifurcate

PART={'sorter':'separator','checker':'checker','belt':'belt','mill':'mill','dock':'dock'}
HULL={2:'checker',25:'separator',38:'separator',57:'belt',86:'mill',100:'mill'}
COLORS=('teal','black','chalk','glass','brass','iron','jade','bulb','walnut',
        'tube','frosted','brick','goldtile','ebony')


def _snapshot(c):
    """All kit surfaces of a machine share a pivot, hull positions are independent."""
    kits={}
    for key,a in c.g.actors.items():
        if '_e_' not in key or not key.startswith('l'):
            continue
        ident,k=key.split('_e_',1)
        if not ident[1:].replace('_','').isdigit():
            continue
        pair=ident[1:].split('_')
        if len(pair)!=2 or not all(q.isdigit() for q in pair):
            continue
        n,lane=map(int,pair)
        origin='%d:%d'%(n,lane)
        hull=k.isdigit()
        name=HULL.get(int(k)) if hull else PART.get(k.split('_')[1]) if k.startswith('kit_') else None
        if name is None:
            continue
        q=a.get_actor_location()
        r=a.get_actor_rotation()
        kits.setdefault(origin,[]).append((a,name,hull,(q.x,q.y,q.z),(r.yaw,r.pitch,r.roll)))
    return kits


def _pose(frame,units,k,p):
    """Move the common Blender datum and individual bodies about their own footprint."""
    if k=='belt':
        unit=units['separator']
        return (*point(unit,0,150),unit[2]),(435,300)
    return units[k],UNITS[k][1:3]


def _kit_belt(p,tracks):
    if 'paper' not in tracks or len(tracks['paper'][2])!=2 or 'paper' in p['twins']:
        return False
    u=p['units']
    return (u['mill'][2]==u['separator'][2] and
            math.dist(point(u['separator'],0,290),u['mill'][:2])<.001)


class Art:
    """Use existing machine bodies and the game map's dedicated movable part pool."""
    def __init__(self,c):
        # A new run can reuse the same level actors after the player moved them.
        if not hasattr(c.g,'_plant_baseline'):
            c.g._plant_baseline=_snapshot(c)
        self.kits=c.g._plant_baseline
        # The pale outlet plates in each Blender kit share the machine pivot.
        self.plates={}
        for origin in self.kits:
            prefix='l'+origin.replace(':','_')+'_e_kit_'
            for kind,model in (('checker','checker'),('separator','sorter')):
                plate=c.g.actors.get(prefix+model+'_chalk')
                if plate is not None:
                    self.plates[origin,kind]=(plate,)
        self.mats={n:u.load_asset('/Game/Night/Surfaces/MI_'+n) for n in COLORS}
        self.chips={}
        self.service={}
        self.cube=u.load_asset('/Engine/BasicShapes/Cube')
        import Sightlines
        self.pool=[c.pool('floor',i) for i in range(Sightlines.capacity(c,'floor'))]
        self.labels=self.pool[-10:]
        self.pool=self.pool[:-10]
        self.visuals=[]
        self.order=[]
        self.card=[]
        self.view=None
        # Reuse after a reset also retires pieces owned by the previous run.
        self.count=len(self.pool)
        self.built=None
        self.warn=False
        u.log('FLOOR loaded %d station kits, %d surfaces and hulls'%(
            len(self.kits),sum(len(v) for v in self.kits.values())))

    def _fixed(self,c,f,owned):
        """Apply purchases and displacements to both geometry and matching solid proxies."""
        for key,items in self.kits.items():
            frame=f._frames[key]
            run=c.g.runs[frame.n][frame.i]
            owned=f._owned(key) if hasattr(c,'installed') else owned
            p=f.plan(key)
            f.route(key)
            belt=_kit_belt(p,f._paths[key])
            for a,k,hull,pos,angles in items:
                available=(k in owned and k!='dock' and (k!='belt' or (belt and hull))
                           and not run.staged and c.g.furnished)
                if available:
                    dest,pivot=_pose(frame,p['units'],k,pos)
                    if dest[2] or tuple(dest[:2])!=tuple(pivot):
                        dx,dy=frame.local(pos)
                        location=frame.world(*point(dest,dx-pivot[0],dy-pivot[1]),pos[2])
                        direction=angles[0]+(-1 if frame.reflect else 1)*dest[2]
                        put(a,location,direction,*angles[1:])
                    else:
                        put(a,pos,*angles)
                a.set_actor_enable_collision(bool(available and hull))
                show(a,available)
            for a in run.queue:
                show(a,False,True)

    def _actor(self,solid=False,mesh=None):
        if self.count>=len(self.pool):
            if not self.warn:
                u.log_warning('FLOOR drawing pool exhausted')
                self.warn=True
            return None
        a=self.pool[self.count]
        self.count+=1
        comp=a.static_mesh_component
        comp.set_static_mesh(mesh or self.cube)
        a.set_actor_enable_collision(bool(solid))
        show(a,True)
        return a

    def _part(self,size,mat,solid=False):
        a=self._actor(solid)
        if a is not None:
            a.set_actor_scale3d(u.Vector(*(v/100. for v in size)))
            a.static_mesh_component.set_material(0,self.mats[mat])
        return a

    def _box(self,pos,size,mat,heading=0,pitch=0,solid=False):
        a=self._part(size,mat,solid)
        if a is not None:
            put(a,pos,heading,pitch)
        return a

    def _lobby(self,f,frame,p,owned,kitbelt):
        """Instance the Studio meshes from the unmirrored south lane model."""
        ref=f._frames['9:0']
        for source,k,hull,pos,angles in self.kits['9:0']:
            if k not in owned or k in ('belt','dock'):
                continue
            if hull:
                continue
            dest,pivot=_pose(frame,p['units'],k,pos)
            x,y=ref.local(pos)
            sc=source.static_mesh_component
            a=self._actor(False,sc.get_editor_property('static_mesh'))
            if a is not None:
                a.static_mesh_component.set_material(0,sc.get_material(0))
                if k in ('checker','separator') and sc.get_material(0)==self.mats['chalk']:
                    self.pickups['0:0',k]=(a,)
                a.set_actor_scale3d(u.Vector(1,1,1))
                put(a,frame.world(*point(dest,x-pivot[0],y-pivot[1]),pos[2]),
                    frame.angle(dest[2]),*angles[1:])
        for k in ('checker','separator','mill'):
            if k in owned:
                w,d=UNITS[k][3:]
                u0=p['units'][k]
                self._box(frame.world(*u0[:2],33),(w-8,d-8,60),'teal',frame.angle(u0[2]),solid=True)
        if kitbelt:
            hull=self._box(frame.world(*point(p['units']['separator'],0,150),73),
                           (58,180,9),'iron',frame.angle(p['units']['separator'][2]),solid=True)
            if hull is not None:
                show(hull,False)

    def _kit(self,name,pos,yaw=0,pitch=0,scale=(1.,1.,1.)):
        """Resolve the single-section asset once per active floor renderer."""
        if name not in self.service:
            mesh=u.load_asset('/Game/Night/PostalRobots/SM_'+name)
            if not mesh:
                raise RuntimeError('Missing service kit '+name)
            self.service[name]=mesh,mesh.get_material(0)
        mesh,mat=self.service[name]
        a=self._actor(False,mesh)
        if a is not None:
            a.static_mesh_component.set_material(0,mat)
            a.set_actor_scale3d(u.Vector(*scale))
            put(a,pos,yaw,pitch)
        return a

    def _hull(self,frame,unit,z,size):
        # The cabinets keep their original solid bounds. Rail lips and rollers are cosmetic.
        a=self._box(frame.world(*point(unit),z),size,'teal',frame.angle(unit[2]),solid=True)
        if a is not None:
            show(a,False)

    def _drawer(self,frame,unit,sort,origin):
        if not sort:
            self._hull(frame,unit,41,(50,50,71))
            self._kit('Vault',frame.world(*point(unit),0),frame.angle(unit[2]))
            centre=frame.world(*point(unit),82.+Cassette.HEIGHT*.5)
            self.racks[origin]=Cassette.Rack(self,origin,centre,frame.angle(unit[2]))
            return
        def block(x,y,z,w,d,h,mat,solid=False):
            return self._box(frame.world(*point(unit,x,y),z),(w,d,h),mat,frame.angle(unit[2]),solid=solid)
        block(0,0,4,48,48,8,'black')
        block(0,0,41,50,50,71,'walnut' if sort else 'teal',True)
        block(0,0,76,52,52,4,'brass')
        block(0,0,79,54,54,3,'iron')
        block(0,0,81,47,46,2,'ebony')
        for i in range(4):
            z=18+15*i
            block(-25.6,0,z,2,43,13,'ebony')
            block(-26.5,0,z,2,41,11,'teal')
            pull=block(-28,0,z,2,16,6,'brass')
            label=block(-29.2,0,z,1,13,4,'chalk')
            if sort and i==3:
                self.pickups[origin,'sorter']=(pull,label)
        if sort:
            for side in (-1,1):
                block(0,side*23,92,52,3,22,'teal')
            block(0,0,103,54,52,4,'teal')
            block(0,0,106,50,48,2,'brass')
            for x in (-17,-6,6,17):
                block(-27,x,103,2,6,1.6,'tube')

    def _heater(self,frame,unit):
        self._hull(frame,unit,42,(50,36,72))
        self._kit('Heater',frame.world(*point(unit),0),frame.angle(unit[2]))

    def _ports(self,frame,p,owned,tracks):
        # Facing is the outward normal of each port. Independent of the first bend.
        def fit(kind,dx,dy,angle,name):
            if kind in owned:
                unit=p['units'][kind]
                self._kit(name,frame.world(*point(unit,dx,dy),Z),frame.angle(unit[2]+angle))
        fit('heater',29,0,0,'Out25')
        if frame.n:
            fit('separator',-57,0,180,'In25')
        else:
            fit('separator',-47,55,90,'In25')
            if 'separator' in owned:
                # Folded catch tray on the lobby arch. Its mouth remains accessible.
                unit=p['units']['separator']
                def shelf(x,y,z,w,d,h,mat):
                    self._box(frame.world(*point(unit,x,y),z),(w,d,h),mat,frame.angle(unit[2]))
                shelf(-47,60,92.73,25.6,15.6,.8,'iron')
                for edge in (-59.3,-34.7):
                    shelf(edge,60,93.65,1.,15.6,1.64,'brass')
        fit('separator',0,60,90,'Out48')
        fit('mill',0,-50,270,'In48')
        fit('separator',-10 if 'check' in tracks else 0,-55,270,'Out14')
        fit('checker',0,35,90,'In14')
        fit('checker',-40,0,180,'Out14')
        fit('sorter',27,0,0,'In14')
        fit('sorter',-27,0,180,'Out14')
        fit('case',26,0,0,'In14')

    def _outlet(self,f,origin,kind,frame,plan,basket,linked):
        """Reserve a bounded non-solid stack per port, never one actor per mail item."""
        warm=kind=='warm'
        unit=plan['units']['heater' if warm else 'separator']
        yaw=frame.angle(unit[2]+(0 if warm else 90))
        x,y,_=f.pose(origin,kind)
        basket_parts=[]
        if basket:
            pan=self._kit('Basket',(x,y,0),yaw)
            if pan is not None:
                basket_parts.append(pan)
        stack=[a for a in (self._actor() for _ in range(2)) if a is not None]
        mark=None
        self.drops.append(dict(origin=origin,kind=kind,port=(x,y,yaw),basket=basket_parts,
                               linked=linked,stack=stack,mark=mark,count=None,fall=0.))

    def _fall(self,c,out,dt):
        plant=getattr(c,'factory',None)
        b=plant.data['lines'][out['origin']] if plant else {}
        count=len(b.get('warm',[])) if out['kind']=='warm' else b.get('paper',0)
        old=out['count']
        if old==count and not out['fall']:
            return
        if old!=count:
            out['count']=count
            out['fall']=.4 if old is not None and count>old and not out['linked'] else 0.
            for part in out['basket']:
                show(part,bool(count) or not out['linked'])
        out['fall']=max(0.,out['fall']-dt)
        t=out['fall']/.4
        x,y,yaw=out['port']
        basket=bool(out['basket'])
        limit=CONFIG['line']['basketLimit' if basket else 'floorLimit']
        # The rim is 23 cm above the floor. A full bundle rises just above it.
        depth=min(1.,count/max(1,limit))*(24.6 if basket else 5)
        layers=min(len(out['stack']),count)
        warm=out['kind']=='warm'
        # One compact stack under a single falling top letter.
        body=.24+max(0,depth-.46)
        for i,a in enumerate(out['stack']):
            show(a,i<layers)
            if i>=layers:
                continue
            top=i==layers-1
            arc=t if top else 0.
            name=('WarmLetter' if warm else 'SpentLetter') if top else 'Spent'
            mesh=HopperArt.mesh(name)
            comp=a.static_mesh_component
            if comp.get_editor_property('static_mesh')!=mesh:
                comp.set_static_mesh(mesh)
                comp.set_material(0,mesh.get_material(0))
            z=(2 if basket else .18)
            if top:
                z+=body if i else 0.
                a.set_actor_scale3d(u.Vector(1.16,1.,1.))
            else:
                z+=body*.5
                a.set_actor_scale3d(u.Vector(1.08,22./21,body))
            z+=(Z-z)*(1.-(1.-arc)**2)
            dx,dy=rotate(-14*arc,(-1 if i%2 else 1)*.6,yaw)
            angle=yaw+((count%5)-2 if top else -1.5)+arc*12
            pitch=math.sin(arc*math.pi)*-22
            put(a,(x+dx,y+dy,z),angle,pitch)

    def _junctions(self,frame,name,branches):
        """Use one widening plate at a fork, not two rails crossing the load."""
        edges=set()
        a=branches[0]
        def span(p,q):
            start,end=frame.world(*p),frame.world(*q)
            return start,math.degrees(math.atan2(end[1]-start[1],end[0]-start[0]))
        if len(branches)==2:
            b=branches[1]
            fork=next(i for i,p in enumerate(a) if p!=b[i])
            w=LINKS[name][3]
            first,last=a[fork-1],a[fork+2]
            for p,q in ((first,last),(last,first)):
                self._kit('Fork'+str(w),*span(p,q))
            for branch in branches:
                for i in (fork-1,fork+1):
                    edges.add((tuple(branch[i]),tuple(branch[i+1])))
        elif (name=='paper' and not frame.n and len(a)==11
              and a[-1][0]-a[0][0]==25 and a[-1][1]-a[0][1]==35
              and all(abs(p[2]-Z)<EPS for p in a)
              and abs(a[1][0]-a[0][0]-.7)<EPS and a[1][1]>a[0][1]):
            self._kit('Offset60',frame.world(*a[0]),90.)
            edges.update((tuple(p),tuple(q)) for p,q in zip(a,a[1:]))
        return edges

    def _bed(self,frame,k,nodes,drawn,origin,existing,plated):
        """Share tangent plates at junctions, keep the original clearances."""
        w=LINKS[k][3]
        for a,b in zip(nodes,nodes[1:]):
            edge=(tuple(a),tuple(b))
            if edge in drawn:
                continue
            drawn.add(edge)
            x,y,z=frame.world(*a)
            u1,v,t=frame.world(*b)
            d=math.dist(a,b)
            if d<EPS:
                continue
            yaw=math.degrees(math.atan2(v-y,u1-x))
            pitch=math.degrees(math.asin((t-z)/d))
            cx,cy,cz=(x+u1)/2,(y+v)/2,(z+t)/2
            if not existing:
                hull=self._box((cx,cy,cz-3),(d+.35,w,6),'black',yaw,pitch,True)
                if hull is not None:
                    show(hull,False)
            if edge in plated:
                continue
            # Chords at tight elbows are shorter than a roller, so use guides.
            sections=max(1,math.ceil(d/62.))
            span=d/sections
            for j in range(sections):
                frac=(j+.5)/sections
                pos=(x+(u1-x)*frac,y+(v-y)*frac,z+(t-z)*frac)
                if span<23.:
                    self._kit('Corner'+str(w),pos,yaw,pitch,((span+.46)/40,1,1))
                else:
                    self._kit('Bed'+str(w),pos,yaw,pitch,(span/40.,1,1))
                    off=math.radians(pitch)
                    dx,dy=rotate(3*math.sin(off),0,yaw)
                    centre=(pos[0]+dx,pos[1]+dy,pos[2]-3*math.cos(off))
                    self.motors.append(((origin,k),w,centre,yaw,pitch))
            if d>65 and cz>12:
                for j in (-1,1):
                    dx,dy=rotate(0,j*(w/2-4),yaw)
                    self.supports.append(((cx+dx,cy+dy,0),yaw,cz,existing))

    def _moving(self,frame,k,nodes,arm,origin):
        if k=='tube':
            return  # The actual serialized cassette, never a loose stamp.
        name={'paper':'SpentLetter','heat':'WarmLetter'}.get(k,'StampSlip')
        a=self._kit(name,(0,0,-1200))
        if a is not None:
            show(a,False)
            world=[frame.world(*p) for p in nodes]
            lengths=[math.dist(a,b) for a,b in zip(world,world[1:])]
            self.visuals.append((a,k,world,lengths,sum(lengths),arm))
            self.traffic.add(origin,k,arm,sum(lengths))

    def _diagram(self,c,f,origin,frame,p):
        """Separate the virtual edit drawing from the still-operating physical line."""
        owned=f._owned(origin) if hasattr(c,'installed') else f._owned_stamp
        a,b,d,e=frame.bounds
        if frame.n:
            a=min(a,232)
            b=min(-25,b)
            d=max(d,540)
            e=max(e,510)
        if 'terminal' in f._owned_stamp:
            b=min(b,frame.terminal()[1]-33)
        scale=min(17.2/(d-a),12.6/(e-b))
        def screen(x,y):
            return 10+scale*(x-(a+d)/2),.68-scale*(y-(b+e)/2)
        def text(label,x,z,width,size,tint):
            # Use the notebook's own font atlas. These actors stay in the floor
            # pool so notebook redraws can never steal an active map label.
            from CampaignHUD import TABLE
            slot=self.label_count
            self.label_count+=1
            actor=self.labels[slot]
            show(actor,True)
            sc=actor.static_mesh_component
            if slot not in self.chips:
                self.chips[slot]=sc.create_dynamic_material_instance(0,c.hud.sheet)
            mat=self.chips[slot]
            sc.set_material(0,mat)
            cells=[TABLE.get(ch,ord(ch) if ord(ch)<256 else 45) for ch in label]+[0]*9
            for j in range(0,len(label),9):
                v=[float(cells[t]+256*cells[t+1]+65536*cells[t+2]) for t in (j,j+3,j+6)]
                mat.set_vector_parameter_value('P'+str(j//9),u.LinearColor(*v,1.))
            mat.set_vector_parameter_value('Tint',u.LinearColor(*tint,1.))
            mat.set_scalar_parameter_value('Cell',float(len(label)))
            h=min(size,width/(.49*len(label)))
            actor.set_actor_scale3d(u.Vector(h*18/2100,.49*h*len(label)*18/2100,.0001))
            self.card.append((actor,18.,x*18/21,z*18/21,None))
        def slab(x,y,w,h,angle,col,layer):
            depth=19.-layer*.055
            ratio=depth/21.
            actor=self._part((.012,max(.02,w*scale)*ratio,max(.02,h*scale)*ratio),col)
            if actor is not None:
                px,pz=screen(x,y)
                self.card.append((actor,depth,ratio*px,ratio*pz,angle))
        def line(x1,y1,x2,y2,width,col,layer):
            slab((x1+x2)/2,(y1+y2)/2,math.hypot(x2-x1,y2-y1),width,
                 math.degrees(math.atan2(y2-y1,x2-x1)),col,layer)
        def dot(x,y,s,col,layer):
            slab(x,y,s,s,45,col,layer)
        slab((a+d)/2,(b+e)/2+.68/scale,18.2/scale,17.1/scale,0,'black',0)
        step=100 if d-a>920 or e-b>920 else 50
        for x in range(math.ceil(a/step)*step,math.floor(d/step)*step+1,step):
            line(x,b,x,e,1,'teal',1)
        for y in range(math.ceil(b/step)*step,math.floor(e/step)*step+1,step):
            line(a,y,d,y,1,'teal',1)
        x0,y0,x1,y1=frame.bounds
        for x in (x0,x1):
            line(x,y0,x,y1,3,'brass',2)
        for y in (y0,y1):
            line(x0,y,x1,y,3,'brass',2)
        if hasattr(c,'installed'):
            for x,y,q,width,depth,kind in f.obstacles(origin):
                if kind=='terminal' and (x,y)==frame.terminal()[:2]:
                    continue
                if self.count>len(self.pool)-86:
                    break
                color={'bank':'walnut','passage':'teal','hub':'brass','terminal':'brass',
                       'counter':'oak' if 'oak' in self.mats else 'iron','pocket':'teal'}.get(kind,'iron')
                slab(x,y,width,depth,q,color,2)
        invalid=f.validate(origin,p)
        col='brick' if invalid else 'jade'
        highlight='bulb' if invalid else 'tube'
        cream=(4.5,3.95,2.95)
        amber=(5.5,3.32,1.1)
        mint=(1.35,4.9,3.86)
        title=invalid or ('Yerleşim önizlemesi' if any(k in owned for k in UNITS) else 'Tab   /   Makineleri kur')
        text(title,10,7.82,17.,.84,amber if invalid else mint)
        text('1 Ayırıcı    2 Öğütücü    3 Kontrol',10,-6.9,17.,.79,cream)
        text('4 Şarj    5 Tasnif    6 Kaset    7 Isıtıcı',10,-7.8,17.,.79,cream)
        if 'terminal' in f._owned_stamp:
            x,y,q=frame.terminal()
            slab(x,y,54,76,q,'brass',3)
            slab(x,y,48,70,q,'teal',4)
            dot(x,y,7,'tube' if p['links']['tube'] else 'goldtile',6)
        for k,unit in p['units'].items():
            if k not in owned:
                continue
            x,y,q=unit
            w,h=UNITS[k][3:]
            if k=='dock':
                fill='jade'
            elif k=='mill':
                fill='walnut'
            else:
                fill='teal'
            key=(c.page=='floor_units' and tuple(UNITS).index(k)==c.cursor or
                 c.page=='floor_move' and k==f._key)
            slab(x,y,w+2,h+2,q,highlight if key else 'frosted',3)
            slab(x,y,w-4,h-4,q,col if key else fill,4)
            text(str(tuple(UNITS).index(k)+1),*screen(x,y),w*scale*.6,
                 min(.88,h*scale*.83),amber if key else cream)
            dot(*point(unit,-w*.37,0),5,'tube' if key else 'frosted',6)
        try:
            demo=geometry(frame,p,owned)
        except ValueError:
            from FloorPlan import endpoints
            demo={}
            for name,pair in links_for(frame,p,owned).items():
                first,last=endpoints(frame,p['units'],name,*pair)
                demo[name]=(*pair,[first,*p['bends'][name],last])
        for name,(_,_,nodes) in demo.items():
            selected=(c.page=='floor_links' and tuple(LINKS).index(name)==c.cursor or
                      c.page in ('floor_route','floor_bend') and name==f._link)
            tint=highlight if selected else ('bulb' if name in ('heat','paper') else 'frosted')
            branches=(nodes,)
            if name in p['twins']:
                try:
                    branches=bifurcate(name,nodes)
                except ValueError:
                    pass
            for branch in branches:
                for first,last in zip(branch,branch[1:]):
                    line(*first[:2],*last[:2],6 if name=='paper' else 5,tint,6)
            first,last=nodes[-2:]
            x,y=last[:2]
            heading=math.degrees(math.atan2(y-first[1],x-first[0]))
            for sign in (-1,1):
                dx,dy=rotate(-12,sign*8,heading)
                line(x,y,x+dx,y+dy,4,tint,7)
            for i,(x,y,z) in enumerate(p['bends'][name]):
                dot(x,y,12 if i==f._index and name==f._link else 6,highlight,8)
        self._move_card(c.g)

    def _move_card(self,g):
        from ShiftPlay import point as project
        view=(*g.eye,g.pitch,g.yaw)
        if self.view!=view:
            for a,x,y,z,roll in self.card:
                p=project(g.eye,g.pitch,g.yaw,x,y,z)
                if roll is None:
                    put(a,p,g.yaw,g.pitch+90.)
                else:
                    put(a,p,g.yaw,g.pitch,roll)
            self.view=view

    def draw(self,c,f,preview,owned):
        """Rebuild hidden pooled boxes only on edits, purchases or room transitions."""
        g=c.g
        old=self.count
        self.count=0
        self.preview=None
        self.label_count=0
        for actor in self.labels:
            show(actor,False,True)
        self.order=[]
        self.visuals=[]
        self.drops=[]
        self.hoppers=[]
        self.racks={}
        self.pickups=self.plates.copy()
        self.covered=getattr(getattr(getattr(c,'seller',None),'art',None),'covered',None)
        self.motors=[]
        self.drives=[]
        self.supports=[]
        self.traffic=BeltTravel.Traffic()
        self.stations={}
        self.card=[]
        self.view=None
        signature=(owned,repr(getattr(c,'unplaced',{})),g.furnished,tuple(a.staged for a in g.runs[14]),repr(f.data))
        if self.built!=signature:
            self._fixed(c,f,owned)
            self.built=signature
        self.gallery=PneumaticArt.Gallery(self,c) if hasattr(c,'pipes') else None
        if g.furnished:
            lanes=[]
            for origin,frame in f._frames.items():
                if frame.n not in self.visible:
                    continue
                if frame.n and g.runs[frame.n][frame.i].staged:
                    continue
                owned=f._owned(origin) if hasattr(c,'installed') else owned
                p=f.plan(origin)
                f.route(origin)
                tracks=f._paths[origin]
                default=_kit_belt(p,tracks)
                if not frame.n:
                    self._lobby(f,frame,p,owned,default)
                if 'heater' in owned:
                    self._heater(frame,p['units']['heater'])
                    self._outlet(f,origin,'warm',frame,p,'basket' in owned,'heat' in tracks)
                if 'separator' in owned:
                    self._outlet(f,origin,'waste',frame,p,'basket' in owned,'paper' in tracks)
                for k in ('sorter','case'):
                    if k in owned:
                        self._drawer(frame,p['units'][k],k=='sorter',origin)
                self._ports(frame,p,owned,tracks)
                self.hoppers.extend(HopperArt.build(self,c,origin,frame,p,owned))
                if 'dock' in owned:
                    self.stations[origin]=Dock(self,f,origin,frame,p['units']['dock'])
                lanes.append((origin,frame,p,tracks,default))
            # Reserve all machines and outputs before optional segmented routes.
            for origin,frame,p,tracks,default in lanes:
                first=len(self.visuals)
                for name,(_,_,nodes) in tracks.items():
                    branches=(nodes,)
                    if name in p['twins']:
                        try:
                            branches=bifurcate(name,nodes)
                        except ValueError:
                            pass
                    drawn=set()
                    plated=self._junctions(frame,name,branches)
                    for arm,branch in enumerate(branches):
                        self._bed(frame,name,branch,drawn,origin,name=='paper' and default,plated)
                        self._moving(frame,name,branch,arm,origin)
                self.order.append((origin,frame,first,len(self.visuals)))
            move=getattr(c,'placement',None)
            if move and move.active:
                from PlacementArt import Preview
                self.preview=Preview(self,c,move)
            if preview:
                self._diagram(c,f,f._edited,f._frames[f._edited],preview)
            for pos,yaw,z,existing in self.supports:
                if self.count+2>len(self.pool):
                    break
                if not existing:
                    hull=self._box((*pos[:2],(z-6)*.5),(6,6,z-6),'iron',yaw,solid=True)
                    if hull is not None:
                        show(hull,False)
                self._kit('Support',pos,yaw,scale=(1.,1.,(z-7.5)/40.))
            for edge,w,centre,yaw,pitch in self.motors:
                if self.count>=len(self.pool):
                    break
                motor=self._kit('Drive'+str(w),centre,yaw,pitch)
                if motor is not None:
                    self.drives.append((edge,motor,centre,yaw,pitch))
        for a in self.pool[self.count:old]:
            show(a,False,True)

    def advance(self,c,f,dt):
        """Animate one visible sample of each product synchronized to the lane clock."""
        if self.preview and c.placement.active:
            self.preview.draw(c.placement)
        if self.card:
            self._move_card(c.g)
        for station in self.stations.values():
            station.update(c)
        for out in self.drops:
            self._fall(c,out,dt)
        for inlet in self.hoppers:
            HopperArt.update(inlet,c)
        for origin,frame,first,end in self.order:
            if frame.n:
                lane=c.g.runs[frame.n][frame.i]
                show(lane.belt,False)
                progress=lane.data.belt
            else:
                progress=f._flow.get(origin)
            plant=getattr(c,'factory',None)
            samples=getattr(plant,'crossings',None)
            if samples is not None:
                enabled=plant.data['lines'][origin]['on'] and plant.powered(frame.n)
                self.traffic.advance(origin,dt,enabled,samples.get(origin,{}))
            for a,k,pts,lengths,total,arm in self.visuals[first:end]:
                if samples is None:
                    # Standalone layout preview without a running campaign.
                    distance=None if progress is None else total*((progress+.5*arm)%1.)
                else:
                    distance=self.traffic.live.get((origin,k,arm),(None,))[0]
                show(a,distance is not None)
                if distance is not None:
                    put(a,*BeltTravel.sample(pts,lengths,distance))
        if self.gallery:
            self.gallery.advance(self,c)
        for rack in self.racks.values():
            rack.update(c)
        for edge,motor,centre,yaw,pitch in self.drives:
            if edge in self.traffic.motion:
                put(motor,centre,yaw,pitch-math.degrees(self.traffic.travel[edge]/3.))
