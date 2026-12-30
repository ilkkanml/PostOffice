# PROTOTYPE - NOT FOR PRODUCTION
# Question: How far does normal unaccelerated play get in thirty minutes?
"""Opt-in input/observation harness. No writes to player state. No OS input."""
import json
import math
from pathlib import Path
import re
import time
import traceback

DURATION=1800.


def profile(default,args):
    names=[a for a in args if a.startswith('-First30Profile=')]
    if len(names)!=1 or any(a in args for a in ('-ShiftTest','-RoomPreview','-RestoreCampaign')):
        raise ValueError('An isolated normal campaign is required')
    code=names[0].split('=',1)[1]
    if not re.fullmatch('[A-Z][0-9]{2}',code):
        raise ValueError('Invalid study number')
    path=default.with_name('Ilk30_'+code+'.json')
    if '-First30Verify' in args:
        if '-First30Pilot' in args or '-RenderOffscreen' not in args or not path.is_file():
            raise ValueError('Restore checks require an existing isolated offscreen profile')
    if '-First30Pilot' in args:
        if '-RenderOffscreen' not in args or path.exists() or path.with_suffix('.saving').exists():
            raise FileExistsError('A fresh offscreen session is required')
    return path


class Pilot:
    def __init__(self,g,path):
        import unreal as u
        from FirstShiftRoute import Driver
        self.u,self.g,self.c=u,g,g.campaign
        self.start=None
        self.path=path
        if not re.fullmatch('Ilk30_[A-Z][0-9]{2}',path.stem) or path.exists():
            raise ValueError('Not an empty pilot profile')
        self.folder=path.parents[1]/'Screenshots'/path.stem
        self.folder.mkdir(parents=True,exist_ok=False)
        self.log=(path.parents[1]/'Logs'/(path.stem+'.jsonl')).open('x',encoding='utf8',buffering=1)
        self.last={}
        self.seen=set()
        self.shots=set()
        self.route=Driver(self)
        self.inputs=self.route.run()
        self.next_sample=self.distance=self.paid=self.elapsed=0.
        self.xy=None
        self.finished=self.failed=False
        self.resume_at=0.

    def event(self,name,**more):
        g,c=self.g,self.c
        data=dict(at=round(self.elapsed,3),clock=round(g.clock,3),event=name,frame=g.frames,
                  money=c.money,earned=c.trade.data['sold'],stamps=g.stamps,bag=g.till.count,door=c.unlocked,
                  room=g.active,page=c.page,phase=g.press.phase,sale=g.sale.state,
                  pos=[round(n,1) for n in (*g.eye[:2],g.pitch,g.yaw)])
        data.update(more)
        self.log.write(json.dumps(data,ensure_ascii=False,default=str)+'\n')
        if name not in ('tick','control','station','press'):
            self.u.log('FIRST30 %7.2f %s / money=%d sold=%d'%(self.elapsed,name,c.money,c.trade.data['sold']))

    def shot(self,name):
        name=re.sub('[^0-9A-Za-z_-]','',name)
        if name in self.shots or len(self.shots)>55:
            return
        self.shots.add(name)
        target=(self.folder/(name+'.png')).as_posix()
        self.u.SystemLibrary.execute_console_command(self.g.w,'Shot ShowUI -nosuffix filename='+target)

    def mark(self,name,**more):
        if name not in self.seen:
            self.seen.add(name)
            self.event(name,**more)

    def read(self,dt):
        if self.start is None:
            if self.g.frames<9:
                return set(),None
            self.start=time.monotonic()
            g,c=self.g,self.c
            assert c.unlocked==1 and not c.book and not g.guide.done and not c.money
            assert g.till.capacity==c.value('hand')==1 and g.intro==5 and g.stamps==0
            self.event('start',stock=g.total(),hand=c.value('hand'),pocket=g.till.capacity,seed=g.stock.seed)
        self.elapsed=time.monotonic()-self.start
        self.route.dt=dt
        if self.finished or self.elapsed>=DURATION:
            if not self.finished:
                self.event('finish',distance=round(self.distance/100,1),payments=self.paid,
                           levels=self.c.levels,automatic=self.c.seller.data['cycle'],markers=sorted(self.seen))
                self.shot('End')
                self.finished=True
            if self.elapsed>=DURATION+1.5:
                self.u.SystemLibrary.execute_console_command(self.g.w,'Quit')
            return set(),None
        try:
            if self.failed:
                if self.elapsed<self.resume_at:
                    return set(),None
                # Only a changed test driver can resume after an automation error.
                # It must work from the same pawn, state, clock and physical location.
                self.resume_at=self.elapsed+2
                if self.route.version()==self.version:
                    return set(),None
                import importlib,FirstShiftRoute
                importlib.invalidate_caches()
                self.route=importlib.reload(FirstShiftRoute).Driver(self)
                self.inputs=self.route.run()
                self.failed=False
                self.event('pilot_resumed')
            key=next(self.inputs)
            if key is None:
                return set(),None
            if isinstance(key,tuple):
                return {key[0]},key[1]
            return {key},None
        except Exception:
            self.event('pilot_block',trace=traceback.format_exc(),msg=self.c.notice)
            self.shot('Block'+str(int(self.elapsed)))
            self.failed=True
            self.version=self.route.version()
            self.resume_at=self.elapsed+2
            return set(),None

    def observe(self,hint):
        if self.start is None or self.finished:
            return
        g,c=self.g,self.c
        previous=self.last
        b=c.factory.data['lines']['0:0']
        courier=c.seller.data
        xy=g.eye[:2]
        if self.xy and not g.sale.busy and not g.view_start and c.pace>4:
            self.distance+=min(math.dist(xy,self.xy),.08*c.pace)
        self.xy=xy
        sold=c.trade.data['sold']
        stats=dict(page=c.page,room=g.active,cue=g.guide.cue,book=c.book,unlocked=c.unlocked,
                   levels=c.levels.copy(),cycle=courier['cycle'],sold=sold,reason=b['reason'],
                   state=g.sale.state,manual=g.stamps,power=b['on'],factory=b['done'],
                   outage=g.night.events.active,echoes=sorted(g.night.echoes.visit.seen))
        changed={k:v for k,v in stats.items() if previous.get(k)!=v}
        if 'cycle' in changed and courier['cycle'] and courier['count'] and self.c.money>previous.get('money',0):
            self.event('robot_payment',amount=c.money-previous['money'],cycle=courier['cycle'])
            self.mark('robot_first_payment',count=courier['count'])
            self.shot('AutomaticPayment')
        if 'state' in changed and g.sale.state=='paid':
            self.paid+=1
            self.event('counter_payment',amount=g.sale.paid,visit=self.paid)
        if 'levels' in changed:
            changes={k:v for k,v in c.levels.items() if previous.get('levels',{}).get(k)!=v}
            if previous:
                self.event('purchase',changes=changes,cost=previous['money']-c.money)
        if 'unlocked' in changed or 'room' in changed or 'book' in changed or 'outage' in changed or 'echoes' in changed:
            self.event('milestone',book=c.book,echoes=stats['echoes'],outage=stats['outage'])
        if 'page' in changed or 'cue' in changed:
            self.event('control',cue=g.guide.cue)
        if 'reason' in changed and b['on']:
            self.event('station',reason=b['reason'])
        if g.guide.done:
            self.mark('tutorial_complete')
        if c.book:
            self.mark('book_collected')
        if g.stamps:
            self.mark('first_peel')
        if b['on']:
            self.mark('line_on')
        if b['cart'] and any(cart.get('load') for cart in b['cart']):
            self.mark('robot_pickup')
        if b['hopper'] or b['ready'] or b['warm'] or b['done']:
            self.mark('heater_input')
        if b['warm'] or b['ready'] or b['done']:
            self.mark('heater_output')
        if b['done']:
            self.mark('first_machine_stamp')
        if self.elapsed>=self.next_sample:
            self.next_sample=self.elapsed+5.
            self.event('tick',desk=len(c.hands.desk),intro=g.intro,m=round(self.distance/100,1),
                       line=[b['on'],b['done'],b['reason'],len(b['hopper']),len(b['ready']),b['paper']],
                       saleRobot=courier['mode'],hint=hint,cue=g.guide.cue,paused=self.failed,
                       order=bool(g.order),cart=[a['mode'] for a in b['cart']],notice=c.notice if g.clock<c.until else '')
        stats['money']=c.money
        self.last=stats


class Verify:
    """Check the restored state before simulation, then observe the actual spawn."""
    def __init__(self,g,path):
        import CampaignStore as store
        import unreal as u
        self.g,self.u=g,u
        self.path=path
        # Only on disposable restore copies, optionally observe the game's
        # normal first autosave to test another round trip with no movement.
        self.autosave='-First30ObserveAutosave' in u.SystemLibrary.get_command_line().split()
        self.folder=path.parents[1]/'Screenshots'/path.stem
        self.folder.mkdir(parents=True,exist_ok=False)
        self.expected=store.load(path)
        state=json.loads(json.dumps(store.encode(g.campaign)))
        self.diff=sorted(k for k in self.expected if k!='coord' and self.expected[k]!=state.get(k))
        u.log('FIRST30 restore snapshot '+json.dumps(dict(differences=self.diff,rooms=state['unlocked'],
              money=state['money'],sold=state['trade']['sold'],stamps=state['stamps'],stock=g.total(),
              bag=state['bag'],cycles=state['seller']['cycle'],machine=state['factory']['lines']['0:0']['done'])))

    def observe(self):
        g=self.g
        if g.frames==10:
            import ShiftLayout as layout
            x,y,pitch,yaw=self.expected['coord']
            room=layout.inside(x,y)
            delta=math.dist((x,y),g.eye[:2])
            angle=max(abs(g.pitch-pitch),abs((yaw-g.yaw+180.)%360.-180.))
            ok=not self.diff and delta<5 and angle<1 and g.active==(room['n'] if room else 0)
            pawn=g.pawn.get_actor_location()
            self.u.log('FIRST30 restore pose '+json.dumps(dict(ok=ok,room=g.active,cm=delta,angle=angle,
                saved=[x,y],capsule=[pawn.x,pawn.y],camera=list(g.eye[:2]))))
            target=(self.folder/'Restored.png').as_posix()
            self.u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+target)
        if g.frames>=15 and (not self.autosave or g.clock>=4.):
            self.u.SystemLibrary.execute_console_command(g.w,'Quit')

