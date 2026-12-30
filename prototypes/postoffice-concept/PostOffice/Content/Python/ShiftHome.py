# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can every shift action fit beside the live hall without scrolling?
"""Gece nöbeti. The Tab root uses the approved, left-anchored 1600 x 900 layout."""
from pathlib import Path
import unreal as u
from ClerkBook import MenuCanvas
import FollowGuide
from QuietHUD import HIDDEN, VISIBLE, number

IVORY=(.92,.82,.61)
GOLD=(.73,.49,.18)
FOCUS=(1.,.74,.37)
MUTED=(.61,.60,.48)


def regions(count):
    """One geometry for pointer and viewport. Last two actions are pinned."""
    n=count-2
    step=min(58.5,468./n)
    for i in range(n):
        yield i,65.,246.+i*step,510.,step
    yield n,76.,746.,234.,53.
    yield n+1,331.,746.,234.,53.
    yield 'close',530.,55.,57.,48.


def home_pointer(c,rows,point,press):
    """The hall and the gaps between controls have no click action."""
    w,h=c.g.pc.get_viewport_size()
    if not point or not w or not h or not c.g.ui:
        return None
    k=min(w/1600.,h/900.)
    x,y=point[0]/k,(point[1]-h*.5)/k+450.
    for i,l,t,width,height in regions(len(rows)):
        if l<=x<l+width and t<=y<t+height:
            if press:
                if i=='close':
                    c.go(None)
                else:
                    c.cursor=i
                    if rows[i][1]:
                        rows[i][1]()
            return i
    return None


class ShiftHome(MenuCanvas):
    """Keep one collapsed layer between visits, including after a new shift."""
    art=Path(__file__).resolve().parents[2]/'SourceArt'/'ShiftHome'
    origin=(0.,450.)

    def draw(self,c,hover):
        g=c.g
        if c.page!='home' or not g.ui:
            if self.signature:
                self.root.set_visibility(HIDDEN)
                self.signature=None
            return
        w,h=g.pc.get_viewport_size()
        if not w or not h:
            return
        dpi=max(.1,u.WidgetLayoutLibrary.get_viewport_scale(g.w))
        entries=c.home_entries()
        c.cursor=min(c.cursor,len(entries)-1)
        tip=FollowGuide.cue(c)
        highlight=bool(tip and tip.target=='book')
        state=(w,h,dpi,c.run,c.money,c.cursor,hover,highlight,tuple((key,label) for key,label,_ in entries))
        if self.signature==state:
            return
        self.world=g.w
        self.k=min(w/1600.,h/900.)/dpi
        self.cx,self.cy=0.,h*.5/dpi
        self.used=set()
        self.root.set_visibility(VISIBLE)
        width,height=w/dpi/self.k,h/dpi/self.k
        self.image('tint','Shade',800,450,1600,height,0)
        if width>1601:
            self.image('wide','Edge',(width+1600)*.5,450,width-1600,height,0)
        self.image('frame','FrameTab',325,450,650,900,2)
        self.text('run',f'{c.run:02d}',302,141,50,GOLD,230,0.,'Regular')
        self.text('cash',number(c.money)+' P',568,194,27,IVORY,289,1.)
        for i,x,y,rw,rh in regions(len(entries)):
            cy=y+rh*.5
            if hover==i:
                self.image('pointer','Hover',x+rw*.5,cy,rw,rh,3)
            if i=='close':
                continue
            key,label,action=entries[i]
            chosen=i==c.cursor
            if key in ('save','pause'):
                if chosen:
                    self.image('action','Active',x+rw*.5,cy,rw,rh,1)
                continue
            if chosen:
                self.image('stripe','Active',340,cy,548,rh,1)
                if action:
                    self.image('lamp','Lamp',308.5,cy,499,50,4)
            if highlight and key=='book':
                self.image('lesson','Line',83,cy,6,rh*.74,4,(1.,.72,.25,1.))
            color=FOCUS if chosen or (highlight and key=='book') else IVORY if action else MUTED
            self.image(key+'Rule','Line',341,y+rh,488,1.5,2)
            self.image(key+'Icon','sort' if key=='machines' else key,116,cy,33,33,4,(*((1.,.72,.28) if chosen else (.72,.60,.39)),1.))
            limit=354 if action else 399
            self.text(key,label,157,cy,24,color,limit,0.,'Bold' if chosen else 'Regular')
        for key in self.widgets.keys()-self.used:
            self.widgets[key][0].set_visibility(HIDDEN)
        self.signature=state

