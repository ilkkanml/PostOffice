# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the entire night shift be operated with a pocket notebook?
import math
import unreal as u
from ShiftPlay import point
from ShiftRoute import put,show
from ClerkBook import Notebook, is_book, desk
from ShiftHome import ShiftHome
import PortMenu

V=u.Vector
PAPER=(4.5,3.95,2.95)
GOLD=(5.5,3.32,1.1)
JADE=(1.35,4.9,3.86)
TABLE={k:128+i for i,k in enumerate('ĞğİıŞş’–—→“”…•↑↓')}

class Ledger:
    def __init__(self,c):
        self.c=c
        # Attach the empty book canvas before the HUD. Its dimmer must sit
        # behind the lesson and purchase result. Artwork still loads on open.
        if not hasattr(c.g,'notebook'):
            c.g.notebook=Notebook(c.g)
        self.hover=None
        self.chips={}
        self.live=set()
        self.texts={}
        self.skins={}
        self.sheet=u.load_asset('/Game/Night/Tutorial/M_Ledger')
        self.materials={k:u.load_asset('/Game/Night/Surfaces/MI_'+k) for k in ('ebony','teal','brass','black','jade','walnut','chalk','tube','iron')}
        self.materials['dark']=c.g.actors['bginfo'].static_mesh_component.get_material(0)

    def use(self,i):
        actor=self.c.pool('extra',130+i)
        self.frame.add(i)
        if i not in self.live:
            show(actor,True)
        return actor

    def rect(self,i,x,z,w,h,skin,depth=18.7):
        g=self.c.g
        a=self.use(i)
        if self.skins.get(i)!=(skin,w,h,depth):
            a.static_mesh_component.set_material(0,self.materials[skin])
            a.set_actor_scale3d(V(.0001,w*depth/2100,h*depth/2100))
            self.skins[i]=(skin,w,h,depth)
        put(a,point(g.eye,g.pitch,g.yaw,depth,x*depth/21,z*depth/21),g.yaw+180,-g.pitch)

    def text(self,i,string,x,z,width,size=.93,tint=PAPER,align='center'):
        if not string:
            return
        string=str(string).replace('…','…').replace('₺','P').replace('’',"'").replace('✓','+').replace('◆','•')
        if len(string)>72:
            string=string[:71]+'…'
        g=self.c.g
        i+=60
        a=self.use(i)
        if i not in self.chips:
            self.chips[i]=a.static_mesh_component.create_dynamic_material_instance(0,self.sheet)
        mat=self.chips[i]
        w=min(width,size*.49*len(string))
        if align=='left':
            x+=(w-width)*.5
        if self.texts.get(i)!=(string,tint,w):
            self.texts[i]=(string,tint,w)
            v=[TABLE.get(k,ord(k) if ord(k)<256 else 45) for k in string]+[0]*9
            for j in range(0,len(string),9):
                values=[float(v[t]+256*v[t+1]+65536*v[t+2]) for t in (j,j+3,j+6)]
                mat.set_vector_parameter_value('P'+str(j//9),u.LinearColor(*values,1.))
            mat.set_vector_parameter_value('Tint',u.LinearColor(*tint,1.))
            mat.set_scalar_parameter_value('Cell',float(len(string)))
            a.set_actor_scale3d(V(min(size,w/(.49*len(string)))*18/2100,w*18/2100,.0001))
        put(a,point(g.eye,g.pitch,g.yaw,18,x*18/21,z*18/21),g.yaw,g.pitch+90.)

    def draw(self):
        c=self.c
        g=c.g
        self.frame=set()
        g.notebook.draw(c,self.hover)
        if c.page=='home' and not hasattr(g,'shift_home'):
            g.shift_home=ShiftHome(g)
        if hasattr(g,'shift_home'):
            g.shift_home.draw(c,self.hover)
        if c.page=='selection' and g.ui:
            PortMenu.draw(self)
        elif c.page and c.page not in ('home','postbox') and g.ui and not is_book(c.page):
            title,rows=c.rows()
            p=c.cursor=min(c.cursor,max(0,len(rows)-1))
            x,w,start=desk(c,len(rows))
            self.rect(0,x,0,w+.5,17.55,'walnut',19.1)
            self.rect(1,x,0,w,17.1,'dark',19.)
            self.rect(2,x,6.92,w,3.26,'teal',18.8)
            self.rect(3,x,5.28,w,.05,'brass')
            self.rect(4,x,-6.68,w-.9,.045,'brass')
            self.text(0,'POSTA  /  GECE VARDİYASI    •    '+str(c.money)+' P',x,7.75,w-1,.68,GOLD)
            self.text(1,title,x,6.25,w-1,1.22)
            for j,(label,fn) in enumerate(rows[start:start+8]):
                z=4.41-j*1.42
                inactive=c.page=='pause' and fn is None
                if inactive and label in ('Kaydet','Kaydet ve çık'):
                    label+='   /   Beklemede'
                active=start+j==p and not inactive
                if not inactive and self.hover==('desk',start+j):
                    self.rect(8,x,z-.61,w-.85,.06,'brass',18.5)
                if active:
                    self.rect(6,x,z,w-.68,1.34,'teal')
                    self.rect(7,x-w/2+.42,z,.12,1.3,'brass',18.6)
                self.text(j+2,('> ' if active else '  ')+label,x,z,w-1.25,.94,JADE if active else (PAPER if fn else GOLD),'left')
            if len(rows)>8:
                self.text(11,'< Önceki',x-w*.375,-7.62,w*.22,.76,GOLD)
                self.text(12,'Sonraki >',x-w*.125,-7.62,w*.22,.76,GOLD)
            else:
                self.text(11,f'{p+1}/{len(rows)}    Sol tık   Seç',x-w*.26,-7.62,w*.43,.75,GOLD)
            self.text(13,'Sağ tık  Geri',x+w*.145,-7.62,w*.27,.76,GOLD)
            self.text(14,'Tab Kapat',x+w*.386,-7.62,w*.19,.75,GOLD)
        for i in self.live-self.frame:
            show(c.pool('extra',130+i),False)
        self.live=self.frame

