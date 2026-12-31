# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the museum evidence, rail siding and collector pages be read in the world?
"""400 movable campaign meshes, kept disjoint from press, guide and automation."""
import math
import unreal as u
from ShiftRoute import put,show
from ArchiveStory import BOOK,ACQUITTAL,SIGNED,RANG,END
from StampStock import FIRST_WONDER,ORDINARY,PER_PAGE

ROOT='/Game/Night/Surfaces/MI_'


class Art:
    """Dress the hidden station once. Camera-relative pages never touch a world item."""
    def __init__(self,c):
        self.pool=[c.pool('story',i) for i in range(400)]
        self.i=0
        self.cache={}
        self.applied={}
        self.ids={}
        self.mids={}
        self.platform()
        self.hall()
        self.start=self.i
        assert self.start<=323,self.start
        self.used=self.i
        self.state=None
        self.open_time=0.
        u.log('ARCHIVE platform and clues ready %s props'%self.start)

    def _spawn(self,xyz,size,kind,solid=False,yaw=0.,pitch=0.,roll=0.,shape='Cube'):
        i=self.i
        self.i+=1
        a=self.pool[i]
        if self.applied.get(i)!=(kind,shape):
            obj=a.static_mesh_component
            if shape not in self.cache:
                self.cache[shape]=u.load_asset('/Engine/BasicShapes/'+shape)
            obj.set_static_mesh(self.cache[shape])
            if kind not in self.cache:
                self.cache[kind]=u.load_asset(ROOT+kind)
            obj.set_material(0,self.cache[kind])
            self.applied[i]=(kind,shape)
        a.set_actor_scale3d(u.Vector(*(v/100. for v in size)))
        put(a,xyz,yaw,pitch,roll)
        a.set_actor_enable_collision(solid)
        show(a,True)
        return a

    def platform(self):
        """Recessed tracks, carriage, winter glass, call box and unload door."""
        b=self._spawn
        b((-5170,0,-13),(900,570,26),'darkstone',True)
        b((-5170,0,340),(900,570,25),'iron',True)
        for side in (-1,1):
            b((-5170,side*281,170),(920,14,340),'brick',True)
            b((-5170+side*450,0,170),(14,560,340),'plaster',True)
            b((-5170,side*270,93),(890,5,186),'teal')
            b((-5170,side*266,185),(890,6,6),'iron')
        for i in range(6):
            x=-5580+i*165
            b((x,0,312),(11,546,23),'iron')
            b((x,257,157),(10,13,314),'iron')
            b((x,245,275),(8,78,7),'iron',pitch=36,roll=31)
            if i%2==0:
                b((x,15,297),(8,8,31),'black')
                b((x,15,281),(33,33,8),'teal',shape='Cylinder')
                b((x,15,274),(19,19,12),'bulb',shape='Sphere')
        # Rails, hazard edge and wet paving.
        for x in range(-5570,-4750,74):
            b((x,-165,2),(20,185,4),'walnut')
            b((x,-62,1),(59,9,1),'goldtile')
            b((x,99,.25),(1,303,.4),'inlay')
        for y in (-216,-100):
            b((-5170,y,8),(890,10,9),'iron')
            b((-5170,y,13),(890,8,2),'darkstone')
        b((-5170,-180,47),(881,139,16),'black',True)
        b((-5170,-148,180),(861,38,240),'ebony',True)
        for x in range(-5570,-4740,36):
            b((x,-124,181),(34,10,225),'walnut' if x%3 else 'oak')
        for x in (-5540,-5370,-5060,-4870):
            b((x,-111,183),(11,14,237),'iron')
            for z in (81,281):
                b((x,-102,z),(6,3,6),'brass')
            b((x,-139,31),(8,60,60),'black',pitch=0,roll=90,shape='Cylinder')
        for z in (61,242,297):
            b((-5170,-111,z),(860,12,11),'iron')
        # Sliding wagon door, frame, bright serial number in the varnish.
        b((-5195,-106,154),(223,9,174),'black')
        for x in (-5300,-5090):
            b((x,-98,154),(9,12,180),'iron')
        b((-5195,-99,81),(219,5,22),'iron')
        b((-5081,-94,162),(4,11,39),'brass')
        b((-5158,-99,213),(50,5,35),'ebony')
        for x,digit in zip((-5170,-5150),('bfgc','abged')):
            strokes=dict(a=(0,10,13,2),b=(7,5,2,10),c=(7,-5,2,10),
                         d=(0,-10,13,2),e=(-7,-5,2,10),f=(-7,5,2,10),g=(0,0,13,2))
            for letter in digit:
                dx,dz,w,h=strokes[letter]
                b((x+dx,-95,213+dz),(w,1,h),'chalk')
        # Freight platform opposite the photographed carriage.
        for i in range(3):
            b((-5195,218+i*13,4+i*8),(182,55-i*12,8+i*16),'stone')
        b((-5195,258,195),(162,8,131),'frosted')
        for x in (-5275,-5221,-5169,-5115):
            b((x,250,195),(6,8,145),'iron')
        for z in (123,195,267):
            b((-5195,249,z),(172,8,7),'iron')
        for i,angle in enumerate((-26,17,-26)):
            b((-5082+i*2,262,153+i*27),(2,2,31),'black',pitch=angle)
        # Cabinet on the west end.
        b((-5576,134,102),(49,99,204),'walnut',True)
        b((-5548,134,149),(8,85,92),'ebony')
        b((-5541,134,151),(7,45,55),'teal')
        b((-5534,130,149),(7,24,24),'brass',pitch=90,shape='Cylinder')
        b((-5533,160,151),(12,12,42),'black',shape='Cylinder')
        for z in (133,169):
            b((-5533,160,z),(18,18,13),'black',shape='Sphere')
        self.parcel=b((-5540,134,81),(15,52,22),'oak')
        self.ribbon=b((-5531,133,81),(4,12,23),'chalk')
        # Frosted green light from the old counter. Second bell with a removable book.
        b((-4730,122,157),(12,157,105),'jade')
        for y in range(46,200,38):
            b((-4739,y,157),(7,4,110),'walnut')
        b((-4742,118,132),(8,158,5),'walnut')
        b((-4753,99,104),(35,77,7),'walnut',True)
        b((-4744,6,57),(5,165,3),'brass')
        b((-4744,80,99),(5,3,86),'brass')
        self.journal=b((-4745,100,128),(3,29,40),'black')
        self.bell=[b((-4758,100,115),(19,19,9),'brass',shape='Sphere'),
                   b((-4758,100,121),(6,6,6),'brass',shape='Cylinder')]
        b((-4733,-134,120),(12,165,240),'walnut')
        for z in (47,136,211):
            b((-4742,-134,z),(7,164,9),'iron')
        b((-4749,-85,111),(7,6,29),'brass')
        u.log('ARCHIVE siding props %s'%self.i)

    def hall(self):
        """Exhibit at the front, telephone, the damp receipt and final procession."""
        b=self._spawn
        b((247,206,130),(109,6,147),'ebony')
        b((247,202,130),(102,3,139),'chalk')
        for x in (203,291):
            b((x,206,30),(5,6,60),'iron')
        b((247,199,146),(88,2,57),'darkstone')
        for i in range(7):
            x=210+i*12
            b((x,197,143),(10,1,19),'teal')
            b((x,197,157),(8,2,9),'stone',shape='Sphere')
        self.banner=b((247,199,184),(90,3,10),'brick')
        self.exhibit=[]
        for x in (223,270):
            self.exhibit.append(b((x,198,93),(38,2,38),'stone'))
            for z in (85,95,105):
                self.exhibit.append(b((x,196,z),(32,1,1.7),'iron'))
        b((349,229,147),(17,24,40),'ebony')
        b((349,217,146),(14,6,14),'brass',roll=90,shape='Cylinder')
        b((340,213,149),(8,8,33),'black',shape='Cylinder')
        for z in (135,163):
            b((340,213,z),(14,14,10),'black',shape='Sphere')
        # Along the desk lip between the spare tray and the infeed.
        self.receipt=[b((419,215.7,106.45),(16,11,.3),'chalk'),
                      b((422,219.7,106.65),(6,1.9,.1),'brick')]
        for i in range(5):
            self.receipt.append(b((417,218.2-i*1.42,106.65),(9,.25,.1),'iron'))
            self.receipt.append(b((423,218.2-i*1.42,106.65),(2,.49,.1),'brick'))
        self.ink=b((417,211.1,106.65),(9,1.05,.1),'stone')
        self.sixth=b((417,211.1,106.65),(9,.25,.1),'iron')
        self.imprint=b((423,211.1,106.65),(2,.65,.1),'brick')
        self.clerks=[]
        for i in range(7):
            x,y=260+i*63,209-abs(i-3)*21
            height=171+(i*11%14)
            self.clerks.extend([
                b((x,y,height-12),(22,21,28),'darkstone',shape='Sphere'),
                b((x,y,height-3),(29,28,7),'black',shape='Cylinder'),
                b((x,y,height*.48),(43,25,height*.76),'black',shape='Cylinder'),
                b((x,y,height*.31),(47,26,height*.42),'inlay',shape='Cylinder')])
        self.candy=b((410,246,107.8),(5,3,3),'goldtile',shape='Sphere')
        self.entries=list(self.pool[:self.i])
        u.log('ARCHIVE hall end %s'%self.i)

    def _photo(self,c):
        """An uncropped print beside the railcar. The marked corner matches its number."""
        from ShiftPlay import point
        g=c.g
        def plate(x,z,w,h,layer,finish):
            depth=19.9-layer*.08
            k=depth/21.
            return self._spawn(point(g.eye,g.pitch,g.yaw,depth,(x-13.)*k,(z-2.5)*k),
                               (h*k,w*k,.017),finish,yaw=g.yaw,pitch=g.pitch+90)
        plate(0,0,11.8,8.2,0,'chalk')
        plate(0,.15,11.1,7.2,1,'darkstone')
        plate(.4,.4,9.6,6.6,2,'stone')
        plate(0,-2.63,10.8,1.4,3,'iron')
        for i in range(3):
            plate(.5,-2.62+.45*i,5.9-.7*i,.37,4,'chalk')
        plate(.5,1.13,4.85,3.54,3,'ebony')
        for x in (-1,0,1):
            for z in (-1,1):
                plate(.5+x*1.52,1.13+z*.84,1.36,1.46,4,'chalk')
        for i in range(6):
            plate(3.5+.13*(i%2),.09+i*.4,.13,.42,4,'darkstone')
        plate(-4.54,.15,1.79,7.05,3,'ebony')
        for z in (1.,2.39):
            plate(-4.59,z,.76,.19,4,'black')
        plate(-4.28,1.69,.19,1.48,4,'black')
        # Reproduce exactly the two painted digits on the wagon (42).
        strokes=dict(a=(0,.51,.56,.1),b=(.28,.25,.1,.5),c=(.28,-.25,.1,.5),
                     d=(0,-.51,.56,.1),e=(-.28,-.25,.1,.5),f=(-.28,.25,.1,.5),g=(0,0,.56,.1))
        for x,digit in ((-5.,'bfgc'),(-4.24,'abged')):
            for letter in digit:
                dx,dz,w,h=strokes[letter]
                plate(x+dx,-.09+dz,w,h,4,'chalk')
        if g.look[1]<=-.65:
            for x in (-1,1):
                for z in (-1,1):
                    plate(3*x,2.5*z,.8,.09,5,'jade')
                    plate(3.35*x,2.2*z,.09,.7,5,'jade')

    def _album(self,c,s):
        """A two-page clothbound folio. Copy UV framing, never alter the peel rig."""
        from ShiftPlay import point
        g=c.g
        if not self.open_time:
            self.open_time=g.clock
            g.sound('PaperLift',.08)
        progress=min(1.,(g.clock-self.open_time)/.26)
        if g.clock==self.open_time and c.page=='albumLight':
            progress=1.
        # Camera positions are in the same 21 cm projection as the built-in cards.
        def card(x,y,w,h,level,finish):
            depth=19.3-level*.083
            k=depth/21.
            z=y-(1.-progress)**2*3
            return self._spawn(point(g.eye,g.pitch,g.yaw,depth,x*k,z*k),
                               (h*k,w*k,.019),finish,yaw=g.yaw,pitch=g.pitch+90)
        center=8.65
        card(center,0,20.9,14.05,0,'ebony')
        for side in (-1,1):
            x=center+side*5.15
            card(x,0,10.24,13.64,1,'jade')
            card(x,0,9.96,13.34,2,'stone')
            card(x,.14,9.76,13.28,3,'frosted' if c.page=='albumLight' else 'chalk')
            card(x,5.86,8.84,.08,4,'goldtile')
            card(x,-5.61,8.84,.08,4,'goldtile')
        card(center,0,.43,13.75,4,'ebony')
        for n in range(6):
            card(center,5.5-n*2.2,.87,.19,5,'brass')
        wonder=s.province==len(BOOK['provinces'])
        owned=g.stock.wonders if wonder else c.album
        start=FIRST_WONDER if wonder else ORDINARY+s.province*PER_PAGE
        if c.page=='albumLens' and s.focus is not None:
            entries=[(s.focus,0,0,5.8*BOOK['magnifier'][c.level('lens')+1])]
        else:
            entries=[(i,(-1 if i<4 else 1)*(7.36 if i%2==0 else 2.96),
                      2.73 if i%4<2 else -2.53,3.96) for i in range(7 if wonder else 5)]
            if not wonder:
                entries[-1]=(4,5.18,0,7.92)
        for j,x,y,w in entries:
            pos=center+x
            stamp=start+j
            card(pos,y,w+.32,w+.32,6,'goldtile' if stamp in owned else 'walnut')
            card(pos,y,w+.17,w+.17,7,'black')
            if stamp in owned:
                i=self.i
                a=card(pos,y,w,w,8,'chalk')
                if i not in self.mids:
                    mid=a.static_mesh_component.create_dynamic_material_instance(0,g.prints.master)
                    mid.set_scalar_parameter_value('Hand',1.)
                    mid.set_vector_parameter_value('XY',u.LinearColor(4.275,10.6,0.,1.))
                    mid.set_vector_parameter_value('WH',u.LinearColor(5.406,5.15,0.,1.))
                    self.mids[i]=mid
                else:
                    mid=self.mids[i]
                    a.static_mesh_component.set_material(0,mid)
                self.applied.pop(i,None)
                if self.ids.get(i)!=stamp:
                    g.prints._set(mid,stamp)
                    self.ids[i]=stamp
            else:
                card(pos,y,w-.1,w-.1,8,'teal')
        if c.page=='albumLens' and c.level('lens')>=0:
            # Brass sight frame and leather-wrapped handle.
            x,y,w=center,0,entries[0][-1]+.38
            for side in (-1,1):
                card(x+side*w/2,y,.17,w,9,'brass')
                card(x,y+side*w/2,w,.17,9,'brass')
            card(x+w/2+1,y-1.3,1.95,.67,10,'walnut')
            card(x+w/2+.26,y-1.3,.44,.76,11,'brass')

    def enter_slot(self,g):
        camera=g.pawn.get_component_by_class(u.CameraComponent)
        pos=camera.get_editor_property('relative_location')
        self.saved_view=(u.Vector(pos.x,pos.y,pos.z),g.pc.get_control_rotation())
        self.hold_slot(g)

    def hold_slot(self,g):
        # Only the eye leaves the player. The capsule, active room and stock stay put.
        g.pc.set_control_rotation(u.Rotator(pitch=-42.55,yaw=63.435))
        camera=g.pawn.get_component_by_class(u.CameraComponent)
        camera.set_world_location(u.Vector(352.,65.,281.),False,True)

    def exit_slot(self,g):
        pos,rotation=self.saved_view
        g.pc.set_control_rotation(rotation)
        g.pawn.get_component_by_class(u.CameraComponent).set_relative_location(pos,False,True)
        self.saved_view=None

    def _slot_frame(self):
        from ShiftPlay import point
        # The brass inner edge and recessed wooden sides belong to the mail slot.
        def beam(x,y,z,depth,width,height,kind):
            p=point((352.,65.,281.),-42.55,63.435,x,y,z)
            self._spawn(p,(depth,width,height),kind,yaw=63.435,pitch=-42.55)
        for sign in (-1,1):
            beam(20,0,sign*11.4,8,64,9,'ebony')
            beam(23.8,0,sign*6.93,.3,31,.18,'brass')
            beam(20,sign*21,0,8,13,14,'ebony')
            beam(23.8,sign*14.5,0,.3,.18,14,'brass')

    def draw(self,c,s):
        """Keep actor identity stable through every card reveal and restore."""
        d=s.data
        stage=d['stage']
        mode=(stage,d['answered'],s.shadow>0,c.g.furnished,c.g.intro)
        if mode!=self.state:
            self.state=mode
            show(self.parcel,stage<14)
            show(self.ribbon,stage<14)
            show(self.journal,ACQUITTAL<=stage<17)
            for item in self.bell:
                show(item,stage<17)
            for item in self.receipt:
                show(item,d['answered'] and c.g.furnished)
            show(self.ink,d['answered'] and stage<RANG and c.g.furnished)
            show(self.sixth,stage>=RANG and c.g.furnished)
            show(self.imprint,stage==END and c.g.furnished)
            for i,item in enumerate(self.clerks):
                show(item,(17<=stage<RANG or (s.shadow>0 and i//4==1)) and c.g.furnished)
            show(self.candy,stage>=RANG)
            show(self.banner,stage<ACQUITTAL)
            for item in self.exhibit:
                show(item,stage>=ACQUITTAL)
        self.i=self.start
        if c.page=='postbox':
            self._slot_frame()
        elif (c.page or '').startswith('album'):
            self._album(c,s)
        else:
            self.open_time=0.
            if stage==11 and not c.page and c.g.ui and s._near(c.g,'train'):
                self._photo(c)
        for i in range(self.i,self.used):
            show(self.pool[i],False)
        self.used=self.i
