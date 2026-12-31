# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can new clerks read the action without the camera moving the HUD?
"""Display-only campaign HUD. UMG positions are in DPI-corrected viewport units."""
import json
import math
from pathlib import Path
import unreal as u
from ShiftGuide import CARDS,TILL,marker
import ShiftPress as P
import ShiftLobbyPlan as Lobby
import FollowGuide
from ShiftRoute import show

V=u.Vector2D
VISIBLE=u.SlateVisibility.HIT_TEST_INVISIBLE
HIDDEN=u.SlateVisibility.COLLAPSED
CREAM=(1.,.91,.71)
GOLD=(.92,.63,.26)
INK=u.LinearColor(.006,.004,.003,.99)
HERE=Path(__file__).resolve()
LABEL=json.loads(HERE.with_name('QuietUI.json').read_text(encoding='utf8'))


def number(value):
    return format(value,',').replace(',','.')


def viewport():
    # The uncooked -game runtime can have an engine but no GEditor.
    service=u.get_engine_subsystem(u.GameViewportSubsystem)
    if service is not None:
        return service
    return next(obj for obj in u.ObjectIterator(u.GameViewportSubsystem)
                if obj.get_path_name().startswith('/Engine/Transient.GameEngine_'))


class QuietHUD:
    """One non-interactive canvas for the lifetime of the player controller."""
    def __init__(self,g):
        self.root=u.CanvasPanel(outer=g.pc)
        self.root.set_visibility(VISIBLE)
        self.service=viewport()
        self.widgets={}
        self.cache={}
        self.visible=set()
        self.icon_x=133
        self.room=0
        self.until=0.
        self.size=None
        self.textures={}
        for icon in ('Stamp','Aim','Key','Coin','Cancel'):
            filename=HERE.parents[2]/'SourceArt'/'HUD'/(icon+'.png')
            texture=u.RenderingLibrary.import_file_as_texture2d(g.w,str(filename))
            if not texture:
                raise RuntimeError(str(filename))
            self.textures[icon]=texture
        self.resize(g)
        if not self.service.add_widget(self.root,u.GameViewportWidgetSlot()):
            raise RuntimeError('Unable to attach campaign HUD')
        for name in ('info','hint','wallet','help','quote','risk'):
            for prefix in ('ui','bg','bar'):
                show(g.actors[prefix+name],False)
        show(g.actors['aim'],False)
        u.log('QUIET viewport ready '+str(self.size))

    def resize(self,g):
        w,h=g.pc.get_viewport_size()
        if not w or not h:
            w,h=1440,810
        dpi=max(.1,u.WidgetLayoutLibrary.get_viewport_scale(g.w))
        if self.size==(w,h,dpi):
            return
        self.size=w,h,dpi
        self.scale=min(w/1440.,h/810.)/dpi
        self.w,self.h=w/dpi/self.scale,h/dpi/self.scale
        self.cache.clear()

    def flight_target(self,g):
        """Project the stamp icon into the existing 24 cm flight plane."""
        half=24.*math.tan(math.radians(g.cam.get_fov_angle()*.5))
        return half*(1.-2.*self.icon_x/self.w),half*(self.h-124.)/self.w

    def _slot(self,name,kind):
        if name not in self.widgets:
            widget=kind(outer=self.root)
            widget.set_visibility(VISIBLE)
            slot=self.root.add_child_to_canvas(widget)
            slot.set_alignment(V(.5,.5))
            if kind==u.TextBlock:
                slot.set_auto_size(True)
                widget.set_shadow_color_and_opacity(u.LinearColor(0,0,0,.78))
                widget.set_shadow_offset(V(0,1.5))
            else:
                widget.set_brush_from_texture(self.textures[name],False)
            self.widgets[name]=widget,slot
        widget,slot=self.widgets[name]
        if name not in self.visible:
            widget.set_visibility(VISIBLE)
        self.frame.add(name)
        return widget,slot

    def image(self,name,x,y,size):
        widget,slot=self._slot(name,u.Image)
        value=(x,y,size)
        if self.cache.get(name)!=value:
            self.cache[name]=value
            k=self.scale
            slot.set_size(V(size*k,size*k))
            slot.set_position(V(x*k,y*k))

    def text(self,name,value,x,y,size=24,tint=CREAM,align=.5,limit=None):
        if not value:
            return
        block,slot=self._slot(name,u.TextBlock)
        value=' '.join(value.split())
        params=(value,x,y,size,tint,align,limit)
        if self.cache.get(name)==params:
            return
        old=self.cache.get(name)
        self.cache[name]=params
        k=self.scale
        if not old or old[0]!=value:
            block.set_text(value)
        if not old or old[3:5]!=(size,tint) or old[6]!=limit or (limit and old[0]!=value):
            f=block.get_editor_property('font')
            f.size=size*.75*k
            f.outline_settings=u.FontOutlineSettings(outline_size=max(1,round(2*k)),outline_color=INK)
            block.set_font(f)
            block.set_color_and_opacity(u.SlateColor(specified_color=u.LinearColor(*tint,1.)))
        slot.set_alignment(V(align,.5))
        if limit:
            block.force_layout_prepass()
            width=block.get_desired_size().x/k
            if width>limit:
                f=block.get_editor_property('font')
                f.size*=limit/width
                block.set_font(f)
        slot.set_position(V(x*k,y*k))

    def prompt(self,value,y,button=False):
        x=self.w/2
        if not value:
            return
        if button:
            self.text('action',value,x+24,y,25,limit=self.w*.78)
            block=self.widgets['action'][0]
            block.force_layout_prepass()
            self.image('Key',x-block.get_desired_size().x/(2*self.scale)-9,y,47)
        else:
            self.text('action',value,x,y,24,limit=self.w*.86)

    def _guide(self,g,cue):
        _,step,key,title,body=CARDS[cue]
        if cue=='desk':
            key,title='',LABEL['desk']
        if key=='E':
            key='E / Sol tık'
        if cue=='releaseLever':
            body='Sonra kolu indir.'
        if cue=='releaseSale':
            title,body='Tuşu bırak','Satış için tutarı kontrol edip yeniden onayla.'
        if cue=='heating':
            title+=f'   %{int(100*g.press.progress)}'
        if cue=='complete':
            body='Gişe 1’in çekmecesinde bir defter var.'
        self.text('guide',f'{step}/{FollowGuide.TOTAL}  ·  '+(key+'  ·  ' if key else '')+title,48,57,25,CREAM,0)
        self.text('detail',body,48,91,21,GOLD,0,self.w-380)
        self._pin(g,g.guide.goal)

    def _pin(self,g,goal):
        target=marker(g,goal)
        if target:
            code,x,y=target
            self.text('pin',CARDS[code][3],self.w*(.5+x/42.),
                      max(145,min(self.h-145,self.h/2-y*self.w/42.)),20,GOLD)

    def _lobby_pin(self,g):
        if g.active or not g.lobby:
            return
        piles=g.lobby.data.piles
        aimed=g.lobby.find(g.eye,g.look)
        if FollowGuide.pair_available(aimed):
            i=aimed[1]
        else:
            # Point at the near edge of a bank, not through it to a hidden pile.
            x,y=g.eye[:2]
            def distance(j):
                a,b,_=piles[j]
                return (a-x)**2+(b-y)**2
            edges=(first+col*rows+(rows-1 if y>cy else 0)
                   for _,cy,rows,first in Lobby.REGIONS for col in range(Lobby.COLS))
            i=min((j for j in edges if piles[j][2]>=2),key=distance,default=None)
            if i is None:
                i=min((j for j,p in enumerate(piles) if p[2]>=2),key=distance,default=None)
            if i is None:
                return
        self._pin(g,((*piles[i][:2],g.lobby.height(i)),'pinStack'))

    def _lesson(self,g,tip):
        title=f'{tip.step}/{FollowGuide.TOTAL}  ·  {tip.title}'
        if g.campaign.page=='home':
            x=self.w*.69
            self.text('lesson',title,x,self.h*.5-19,26,limit=self.w*.52)
            self.text('next',tip.detail,x,self.h*.5+20,23,GOLD,limit=self.w*.52)
        elif g.campaign.page:
            self.text('lesson',title+'    ·    '+tip.detail,self.w/2,self.h/2+357,
                      23,GOLD,limit=self.w*.91)
        else:
            self.text('guide',title,48,57,25,CREAM,0)
            self.text('detail',tip.detail,48,91,21,GOLD,0,self.w-380)
            if tip.target=='till':
                self._pin(g,(TILL,'pinTill'))
            elif tip.target=='faceDrawer':
                self._pin(g,(FollowGuide.DRAWER,'pinTill'))
            elif tip.target=='desk':
                self._pin(g,(P.STACK,'pinStack'))
            elif tip.target=='lobby':
                self._lobby_pin(g)
            elif tip.target=='tray':
                self._pin(g,(P.TRAY,'pinTray'))
            elif tip.target=='press':
                self._pin(g,(P.BED,'pinPress'))

    def _sale(self,g,hint):
        x=self.w/2
        money=number(g.till.money)
        self.image('Coin',self.w-75-len(money)*14,106,32)
        self.text('money',money,self.w-44,106,23,CREAM,1)
        if g.sale.state!='quote':
            self.text('sale',LABEL['counter'] if g.sale.state=='focus' else hint,x,self.h-92)
            return
        q=g.sale.ticket
        if not q:
            return
        price=LABEL['price'].format(number(q['n']),number(q['total']))
        if q['bonus']:
            price+=LABEL['bonus'].format(number(q['bonus']))
        if q['carry']:
            price+=LABEL['carry'].format(q['carry'])
        if any(q['rates']) or q.get('mastery'):
            rates=LABEL['rates']%q['rates'] if any(q['rates']) else ''
            if q.get('mastery'):
                rates+='   Ustalık %%%d'%q['mastery']
            self.text('rates',rates,x,self.h-226,19,limit=self.w*.88)
        risk=LABEL['risk'].format(q['unknown']) if q['unknown'] else LABEL['checked']
        self.text('quote',price,x,self.h-186,29,limit=self.w*.88)
        self.text('risk',risk,x,self.h-144,22,GOLD,limit=self.w*.9)
        y=self.h-84
        if g.sale.armed:
            self.text('sell','E / Sol tık   ·   '+LABEL['sell'],x-145,y,23)
            self.image('Cancel',x+3,y,122)
            self.text('cancel',LABEL['cancel'],x+117,y,23)
        else:
            self.prompt(LABEL['release'],y)

    def _action(self,g,hint):
        y=self.h/2+65
        if getattr(getattr(g.campaign,'gallery',None),'pointed',None):
            y=self.h-55
        if g.order:
            y=self.h-78
        if hint.startswith('Tab   Vardiya'):
            return
        if hint.startswith('E   /   Ustteki'):
            self.prompt(LABEL['take'],y,True)
        elif hint.startswith('E    Presi'):
            self.prompt(LABEL['press'],y,True)
        elif hint.startswith('E  /  SOL'):
            self.prompt(LABEL['tray'],y,True)
        elif hint.startswith('SOL TIK  /'):
            self.prompt(LABEL['lever'],y,True)
        elif hint.startswith('SOL TIK / E'):
            self.prompt(LABEL['peel'],y)
        elif hint.startswith('GISE 1    /    E'):
            self.prompt(LABEL['offer'],y,True)
        elif hint.startswith('E '):
            self.prompt(hint[1:].lstrip(' /'),y,True)
        else:
            self.prompt(LABEL['hints'].get(hint,hint),y)

    def draw(self,g,hint):
        """Render only visible cues. Mouse movement never changes persistent anchors."""
        self.resize(g)
        self.frame=set()
        c=g.campaign
        if g.active!=self.room:
            self.room=g.active
            self.until=g.clock+2.5
        if g.ui and c.page!='postbox':
            placing=getattr(c,'placement',None)
            link=getattr(c,'link',None)
            if not c.page and link and link.active:
                title,result,controls=link.labels()
                self.image('Aim',self.w/2,self.h/2,16)
                self.text('beltTitle',title,self.w/2,60,24,CREAM,limit=self.w*.9)
                self.text('beltResult',result,self.w/2,self.h-126,24,GOLD if link.reason else CREAM,limit=self.w*.93)
                self.text('beltKeys',controls,self.w/2,self.h-62,20,CREAM,limit=self.w*.94)
            elif not c.page and placing and placing.active:
                title,result,controls=placing.labels()
                tone=(1.,.36,.25) if placing.reason else GOLD if placing.dropped else (.5,1.,.78)
                self.image('Aim',self.w/2,self.h/2,16)
                self.text('moveTitle',title,self.w/2,60,24,CREAM,limit=self.w*.9)
                self.text('moveResult',result,self.w/2,self.h-126,24,tone,limit=self.w*.93)
                self.text('moveKeys',controls,self.w/2,self.h-62,20,CREAM,limit=self.w*.94)
            elif not c.page:
                self._play(g,hint)
            if c.notice and c.until>g.clock and not (g.order or g.sale.busy):
                self.text('notice',c.notice,self.w/2,self.h-(52 if c.page else 177 if placing and placing.active else 95),
                          22,GOLD,limit=self.w*.9)
            elif c.page:
                tip=FollowGuide.cue(c)
                if tip:
                    self._lesson(g,tip)
        for name in self.visible-self.frame:
            self.widgets[name][0].set_visibility(HIDDEN)
        self.visible=self.frame

    def _play(self,g,hint):
        x,y=self.w/2,self.h/2
        amount=f'{g.till.count} / {g.till.capacity}'
        self.icon_x=133+max(0,len(amount)-5)*15
        self.image('Stamp',self.w-self.icon_x,62,46)
        self.text('count',amount,self.w-44,62,26,CREAM,1)
        if not g.order and not g.sale.busy:
            self.image('Aim',x,y,16)
        cue=g.guide.cue
        if cue=='complete' and not g.sale.busy:
            cue=None
        tip=FollowGuide.cue(g.campaign)
        if tip:
            self._lesson(g,tip)
        elif cue and g.sale.state!='quote':
            self._guide(g,cue)
        elif g.active and g.clock<self.until:
            count=number(sum(a.remain() for a in g.runs[g.active]))
            self.text('room',LABEL['room'].format(g.active,count),48,60,23,CREAM,0)
        if g.sale.busy or g.sale.state=='paid':
            self._sale(g,hint)
        elif not cue or cue in ('archived','complete'):
            if tip and tip.target=='second':
                self.prompt('İkinci zarfı al',self.h-78,True)
            elif tip and tip.target=='lobby' and hint.startswith('E   /   Ustteki'):
                aimed=g.lobby.find(g.eye,g.look)
                if aimed and tip.step==FollowGuide.TOTAL and not FollowGuide.pair_available(aimed):
                    self.prompt('Burada tek zarf var. İşaretli istife bak.',y,False)
                elif aimed:
                    self.prompt('İki zarfı al' if tip.step==FollowGuide.TOTAL else LABEL['take'],y,True)
            elif not (tip and (tip.target=='drawer' or hint=='Gişe 1   /   Çekmecede bir defter var')):
                self._action(g,hint)
            for i,label in enumerate(g.campaign.stations.lines):
                self.text('station'+str(i),label,x,y+106+30*i,20,
                          GOLD if not i else CREAM,limit=self.w*.88)
        if not (g.sale.busy or g.order or cue or tip) and getattr(g.campaign,'gallery',None):
            status=g.campaign.gallery.status(hint)
            if status:
                self.text('galleryAlarm',status,48,103,20,GOLD,0,limit=self.w*.67)
        if g.active and not g.runs[g.active][-1].data.powered:
            self.text('blackout',LABEL['dark'],x,self.h-148,22,GOLD)

