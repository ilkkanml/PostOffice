# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk browse and buy with a pointer without losing keyboard control?
"""Clerk's notebook. Use one coordinate space for UMG and hit testing."""
import math
from pathlib import Path
import unreal as u
from CampaignStore import ITEMS, CHAPTERS as START, letter_capacity
import FollowGuide
from Progression import LABELS, memo, suggested
from EconomyPlan import STAGES, advice, warning
import ProvinceGallery as Frames
from QuietHUD import viewport, VISIBLE, HIDDEN, number

ART=Path(__file__).resolve().parents[2]/'SourceArt'/'ClerkBook'
V=u.Vector2D
INK=(.033,.021,.012)
RUST=(.28,.032,.014)
GREEN=(.014,.062,.047)
CREAM=(1.,.91,.73)
CHAPTER=('skill','gear','machine')
TITLES=('Kişisel beceriler','Fiziksel ekipmanlar','Makineler ve otomasyon')
ROMAN=('I','II','III')
KEYS=tuple(ITEMS)


def is_book(page):
    return page and (page in CHAPTER or page=='book' or page.startswith('item/'))


def input_mode(pc,opened):
    """Route pointer input to the viewport while the campaign holds movement."""
    pc.set_editor_property('show_mouse_cursor',opened)
    if opened:
        u.WidgetLibrary.set_input_mode_game_and_ui_ex(pc,None,u.MouseLockMode.DO_NOT_LOCK,False,False)
    else:
        u.WidgetLibrary.set_input_mode_game_only(pc,False)


def layout(c):
    home=c.page=='book'
    detail=c.page.startswith('item/')
    if detail:
        i=KEYS.index(c.page[5:])
        cat=next(j for j in range(3) if i<START[j+1])
        pos=i-START[cat]
    else:
        cat=c.cursor if home else CHAPTER.index(c.page)
        pos=c.cursor
    return home,detail,cat,pos


def desk(c,n):
    compact=c.page.startswith(('album','storySmall','port_')) or c.page in ('placing','sever') or c.floor.overlay(c)
    x,w=(-11.9,16.) if compact else (0.,30.)
    return x,w,min(max(0,c.cursor-4),max(0,n-8))


def chapter(c,cat,pos=0):
    if c.page.startswith('item/'):
        c.back()
    if c.page in CHAPTER and c.page!=CHAPTER[cat]:
        c.back()
    if c.page=='book':
        c.cursor=cat
        c.go(CHAPTER[cat])
    c.cursor=pos
    c.until=0.


def pointer(c,rows,point,press):
    """Resolve one press against the visible page. Empty paper never activates."""
    g=c.g
    w,h=g.pc.get_viewport_size()
    if not point or not w or not h or not g.ui:
        return None
    px,py=point
    if not is_book(c.page):
        factor=w/(42.*math.tan(math.radians(g.cam.get_fov_angle()*.5)))
        x,width,start=desk(c,len(rows))
        dx=(px-w*.5)/factor-x
        z=(h*.5-py)/factor
        if abs(dx)>width*.5:
            return None
        if -8.42<z<-6.84:
            if press:
                if dx>width*.29:
                    c.close_menu()
                elif dx>0:
                    c.return_menu()
                elif len(rows)>8:
                    c.cursor=max(0,start-8) if dx<-width*.25 else min(len(rows)-1,start+8)
            return None
        j=round((4.41-z)/1.42)
        i=start+j
        if 0<=j<8 and i<len(rows) and abs(4.41-z-j*1.42)<.70:
            if press:
                c.cursor=i
                if rows[i][1]:
                    rows[i][1]()
            return ('desk',i)
        return None

    k=min(w/1600.,h/900.)
    x=(px-w*.5)/k+540
    y=(py-h*.5)/k+333
    home,detail,cat,pos=layout(c)
    total=3 if home else START[cat+1]-START[cat]
    first=pos//5*5
    if 132<=y<180 and 42<=x<501:
        j=int((x-42)//153)
        if press:
            chapter(c,j)
        return ('tab',j)
    if 15<x<505 and 226<=y<521:
        i=first+int((y-226)//59)
        if i<total:
            if press:
                chapter(c,i) if home else chapter(c,cat,i)
            return ('row',i)
    if total>5 and 530<y<580 and 204<x<360:
        turn=-1 if x<256 else 1 if x>309 else 0
        if turn and 0<=first+turn*5<total:
            if press:
                chapter(c,cat,first+turn*5)
            return 'prev' if turn<0 else 'next'
    if 0<y<45 and 1019<x<1078:
        if press:
            c.go(None)
        return 'exit'
    if 577<y<619 and 217<x<347:
        if press:
            c.back()
        return 'back'
    if 531<y<599:
        if detail and 597<x<826 and rows[0][1]:
            if press:
                rows[0][1]()
            return 'buy'
        if 853<x<1022:
            if press:
                if detail:
                    c.back()
                elif rows[c.cursor][1]:
                    rows[c.cursor][1]()
            return 'inspect'
    return None


class MenuCanvas:
    """Shared DPI-corrected UMG primitives for independent menu layers."""
    art=ART
    origin=(540.,333.)

    def __init__(self,g):
        self.root=u.CanvasPanel(outer=g.pc)
        self.root.set_visibility(HIDDEN)
        self.widgets={}
        self.textures={}
        self.signature=None
        self.service=viewport()
        if not self.service.add_widget(self.root,u.GameViewportWidgetSlot()):
            raise RuntimeError('Cannot attach '+type(self).__name__)

    def place(self,key,cls,x,y,align,z):
        if key not in self.widgets:
            obj=cls(outer=self.root)
            obj.set_visibility(VISIBLE)
            slot=self.root.add_child_to_canvas(obj)
            slot.set_z_order(z)
            if cls==u.TextBlock:
                slot.set_auto_size(True)
            self.widgets[key]=obj,slot
        obj,slot=self.widgets[key]
        obj.set_visibility(VISIBLE)
        slot.set_alignment(V(align,.5))
        slot.set_position(V(self.cx+(x-self.origin[0])*self.k,self.cy+(y-self.origin[1])*self.k))
        self.used.add(key)
        return obj,slot

    def image(self,key,src,x,y,w,h,z=1,tint=(1.,1.,1.,1.)):
        obj,slot=self.place(key,u.Image,x,y,.5,z)
        if src not in self.textures:
            self.textures[src]=u.RenderingLibrary.import_file_as_texture2d(self.world,str(self.art/(src+'.png')))
        obj.set_brush_from_texture(self.textures[src],False)
        obj.set_color_and_opacity(u.LinearColor(*tint))
        slot.set_size(V(w*self.k,h*self.k))

    def text(self,key,label,x,y,size=20,color=INK,width=460,align=.5,face=None):
        obj,slot=self.place(key,u.TextBlock,x,y,align,5)
        obj.set_text(str(label))
        obj.set_color_and_opacity(u.SlateColor(specified_color=u.LinearColor(*color,1.)))
        f=obj.get_editor_property('font')
        if face:
            f.typeface_font_name=face
        f.size=size*.75*self.k
        obj.set_font(f)
        obj.force_layout_prepass()
        actual=obj.get_desired_size().x/self.k
        if actual>width:
            f.size*=width/actual
            obj.set_font(f)


class Notebook(MenuCanvas):
    """Cache brushes and repaint on actual page, pointer, size or budget changes."""
    def _article(self,key,description):
        # Keep the original title and drawing. Clip the printed note below them
        # so the live wording fits the same two lines without hiding the paper.
        panel,slot=self.place('illustration',u.CanvasPanel,810,187,.5,2)
        slot.set_size(V(510*self.k,354*self.k))
        if not hasattr(self,'picture'):
            panel.set_clipping(u.WidgetClipping.CLIP_TO_BOUNDS)
            self.picture=u.Image(outer=panel)
            self.picture.set_visibility(VISIBLE)
            self.picture_slot=panel.add_child_to_canvas(self.picture)
        if key not in self.textures:
            self.textures[key]=u.RenderingLibrary.import_file_as_texture2d(self.world,str(self.art/(key+'.png')))
        self.picture.set_brush_from_texture(self.textures[key],False)
        self.picture_slot.set_size(V(510*self.k,440*self.k))
        words=description.split()
        lines=[' '.join(words)]
        if len(description)>38 and len(words)>1:
            split=min(range(1,len(words)),key=lambda i:abs(len(' '.join(words[:i]))-len(description)/2))
            lines=[' '.join(words[:split]),' '.join(words[split:])]
        for i,line in enumerate(lines):
            self.text('memo'+str(i),line,810,405+(i-(len(lines)-1)/2)*28,20,GREEN,432,face='Italic')

    def button(self,key,title,x,y,w,h):
        active=self.hover==key
        if active:
            self.image(key+'hover','hover',x,y,w,h,2)
        self.image(key+'box','Button',x,y,w,h,3)
        self.text(key,title,x,y,20,GREEN if active else RUST,w-16)

    def draw(self,c,hover):
        g=c.g
        if not is_book(c.page) or not g.ui:
            if self.signature:
                self.root.set_visibility(HIDDEN)
                self.signature=None
            return
        w,h=g.pc.get_viewport_size()
        if not w or not h:
            return
        dpi=max(.1,u.WidgetLayoutLibrary.get_viewport_scale(g.w))
        home,detail,cat,pos=layout(c)
        keys=KEYS[START[cat]:START[cat+1]]
        stage,pick=advice(c)
        pick=FollowGuide.recommended(c) or pick or suggested(c)
        tip=FollowGuide.cue(c)
        target=tip.target if tip else None
        description='' if home else memo(c,keys[pos])
        risk=warning(c,pick if home else keys[pos])
        state=(w,h,dpi,c.page,pos,c.cursor,hover,c.money,g.active,tuple(c.level(a) for a in keys),
               c.unlocked,stage,pick,description,target,risk,Frames.locked(c))
        if self.signature==state:
            return
        self.world=g.w
        self.hover=hover
        self.signature=state
        self.k=min(w/1600.,h/900.)/dpi
        self.cx,self.cy=w/2/dpi,h/2/dpi
        self.used=set()
        self.root.set_visibility(VISIBLE)
        self.image('dim','Paper',540,333,w/dpi/self.k,h/dpi/self.k,0,(.006,.004,.003,.47))
        self.image('cover','Binding',540,333,1600,900)
        self.image('tab','Paper',117+cat*153,175,111,3,2,(*RUST,1.))
        if hover and hover[0]=='tab':
            self.image('tabHover','hover',117+hover[1]*153,156,150,48,2)
        self.text('heading','İÇİNDEKİLER' if home else TITLES[cat].replace('i','İ').upper(),46,207,17,GREEN,325,0.)
        self.text('price','SAYFA' if home else 'ÜCRET',485,207,16,GREEN,84,1.)
        total=3 if home else len(keys)
        first=pos//5*5
        if home:
            self.text('plan',f"{stage+1}/{len(STAGES)}   ·   {STAGES[stage]['name']}",87,435,20,GREEN,390,0.)
            if pick=='key':
                self.text('nextDoor',LABELS['key'].format(room=c.unlocked+1),87,469,18,GREEN,360,0.)
            elif pick=='tube':
                self.text('nextPipe',f"Oda {g.active:02d}   ·   Boru vanasını aç",87,469,18,GREEN,360,0.)
            elif risk:
                self.text('nextPower',risk,87,469,18,RUST,390,0.)
            elif not pick:
                self.text('planDone','Bu konumdaki öneriler tamam.',87,469,18,GREEN,390,0.)
        for i in range(first,min(first+5,total)):
            j=str(i-first)
            y=255+59*(i-first)
            chosen=i==pos
            color=RUST if chosen else INK
            if chosen:
                self.image('mark','Marker',255,y,490,60,2)
            if hover==('row',i):
                self.image('over','hover',263,y,462,49,3)
            badge=''
            if home:
                title,tag=TITLES[i],'%02d'%(START[i]+1)
                group=KEYS[START[i]:START[i+1]]
                if pick in group:
                    badge=LABELS['recommended']+'  ·  '+ITEMS[pick][1]
                    if len(group)>5:
                        badge+=f'  ({group.index(pick)//5+1}/{(len(group)+4)//5})'
            else:
                key=keys[i]
                _,title,_,base,values,costs,_=ITEMS[key]
                if key==pick:
                    badge=LABELS['recommended']
                if key=='panel':
                    title+='  %02d'%g.active
                step=c.level(key)-base
                tag=number(costs[step])+' P' if step<len(costs) else ('Tamam' if costs else 'Sabit')
                if key=='autoPrint' and Frames.locked(c):
                    tag='Kilitli'
                if costs:
                    self.text('level'+j,f'{step}/{len(costs)}',353,y,16,color,45)
            self.text('n'+j,ROMAN[i] if home else '%02d'%(i+1),55,y,17,color,34)
            self.text('t'+j,title,87,y-10 if badge else y,21,color,321 if home else 235,0.)
            if badge:
                self.text('badge'+j,badge,87,y+11,16,GREEN,
                          340 if home else 235,0.)
            self.text('p'+j,tag,485,y,18 if len(tag)>7 else 21,color,100,1.)
        if total>5:
            self.text('pagination',f'{first//5+1} / {(total+4)//5}',283,556,18,GREEN,53)
            for turn,x in ((-1,231),(1,335)):
                if 0<=first+turn*5<total:
                    self.button('prev' if turn<0 else 'next','<' if turn<0 else '>',x,556,45,44)
        self.button('exit','×',1048,23,49,40)
        self.button('back','Geri',282,598,119,36)
        if home:
            self.image('drawing',ROMAN[cat],810,230,510,440,2)
            self.image('postmark','Seal',712,531,230,98,2)
            self.button('inspect','Bölümü aç',937,565,164,60)
        else:
            self._article(keys[pos],description)
            self.offer(c,keys[pos],detail,risk)
        # Gold rule follows the next existing control, never keyboard focus.
        marks={'contents':(67,314,6,44),'gear':(270,178,137,5),'bag':(67,255,6,44),
               'skills':(67,255,6,44),'skill':(117,178,137,5),'hand':(67,255,6,44),
               'grab':(67,314,6,44),'prev':(231,578,44,4),
               'inspect':(937,592,140,5),'buy':(711,591,200,5)}
        if target in marks:
            self.image('lesson','Paper',*marks[target],4,(.96,.45,.035,1.))
        for key in self.widgets.keys()-self.used:
            self.widgets[key][0].set_visibility(HIDDEN)

    def offer(self,c,key,detail,risk):
        _,_,unit,base,values,costs,_=ITEMS[key]
        lv=c.level(key)
        step=lv-base
        price=costs[step] if step<len(costs) else None
        fee=number(price)+' P' if price is not None else ('Tamam' if costs else 'Sabit')
        current=str(values[lv]) if lv>=0 else 'Yok'
        progress=current+('  →  '+str(values[lv+1]) if price is not None else '')
        benefit=unit+'     '+progress
        if key=='tray':
            hand=c.value('hand')
            def bundle(n):
                return f'{max(1,n)} deste ({letter_capacity(hand,n)} zarf)'
            benefit=bundle(c.value(key))
            if price is not None:
                benefit+='  →  '+bundle(values[lv+1])
        self.text('benefit',benefit,810,471,20 if key=='tray' else 22,GREEN,436)
        note='Kademeler    '+'  ›  '.join(map(str,values)) if costs else 'Sabit düzen'
        if key=='central' and price is not None:
            from Pneumatic import CONFIG
            load=c.factory.load(0,upgrade='central')
            cap=c.factory.capacity(0)
            note=f"Salon gücü   {load}/{cap}   ·   "+('Pano yetersiz!' if load>cap else 'Oda başına '+number(CONFIG['fee'])+' P')
        if key=='grab' and letter_capacity(c.value('hand'),c.value('tray'))<values[min(len(values)-1,lv+1)]:
            note='Boş taşıma kapasitesiyle sınırlı'
        if price is None and costs:
            note='Bütün kademeler tamam'
        if detail and price is not None and price>c.money:
            note='Yetersiz bakiye    /    Eksik '+number(price-c.money)+' P'
        locked=key=='autoPrint' and Frames.locked(c)
        if key=='autoPrint':
            if locked:
                note='Kilitli   ·   Bir il tablosunu tamamla (5/5)'
            elif not detail or price is None or c.money>=price:
                note='Her kontrol makinesinde geçerli'
        reading=detail and c.cursor
        if reading:
            note=c.upgrade_rows(key)[1][c.cursor][0]
        show_risk=risk and not reading and (not detail or price<=c.money)
        self.text('steps',risk if show_risk else note,810,502,17,RUST if reading or show_risk else INK,430)
        if detail and price is not None and not locked:
            self.button('buy',fee+'  •  Satın al',711,564,228,60)
            self.text('wallet','Bakiye   '+number(c.money)+' P',710,603,16,GREEN,224)
        else:
            for i,(label,val,x) in enumerate((('BAKİYE',number(c.money)+' P',655),('ÜCRET',fee,785))):
                self.text('label'+str(i),label,x,549,16,GREEN,114)
                self.text('val'+str(i),val,x,579,23,RUST if i else INK,119)
        self.button('inspect',('Vazgeç' if price is not None else 'Listeye dön') if detail else 'İncele',937,565,164,60)


