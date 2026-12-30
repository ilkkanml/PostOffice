# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk's dry footsteps leave room for the two impossible footsteps?
"""Character foley for the walking profile. The locomotion system owns stride timing."""
from array import array
import json
import math
from pathlib import Path
import random

ROOT='/Game/Night/Clerk/'
RATE=44100
# Duration (ms), heel mode (Hz), delay from heel to sole (ms).
TAKES=((164,119,62),(181,106,74),(152,126,56),(174,112,68))
NAMES=tuple(f'A_Step{i+1}' for i in range(len(TAKES)))


def samples(index):
    """Render one deterministic dry shoe contact as mono PCM16."""
    duration,hz,gap=TAKES[index]
    rng=random.Random(49219+index)
    count=round(duration*RATE/1000)
    data=[]
    slow=mid=fast=0.
    def ease(x):
        x=min(1.,max(0.,x))
        return x*x*(3.-2.*x)
    def hit(t,f):
        a=math.tau*f*t
        # Short, heavily damped resonances below the textured leather transient.
        tone=.37*math.sin(a)+.12*math.sin(1.64*a)
        return ease(t/.003)*((tone+2.6*slow)*math.exp(-50*t)
                +(1.3*(mid-slow)+.61*(fast-mid))*math.exp(-98*t))
    for i in range(count):
        noise=rng.uniform(-1.,1.)
        slow+=.041*(noise-slow)
        mid+=.145*(noise-mid)
        fast+=.45*(noise-fast)
        t=i/RATE
        sole=t-gap*.001
        y=hit(t,hz)
        if sole>0:
            y+=.5*hit(sole,hz*1.19)
        scuff=math.exp(-((sole-.016)/.029)**2)
        y+=scuff*(.106*(fast-mid)+.13*(mid-slow))
        env=ease(t/.003)*ease((count-1-i)/(.021*RATE))
        data.append((y,env))
    bias=sum(y*w for y,w in data)/sum(w for _,w in data)
    scale=23100/max(abs((y-bias)*w) for y,w in data)
    return array('h',(round((y-bias)*w*scale) for y,w in data))


def build():
    """Import missing clips through the Unreal editor, preserving existing packages."""
    import wave
    import unreal as u
    saved=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
    for i,name in enumerate(NAMES):
        if u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            continue
        path=saved/(name+'.wav')
        with wave.open(str(path),'wb') as wav:
            wav.setparams((1,2,RATE,0,'NONE',''))
            wav.writeframes(samples(i).tobytes())
        task=u.AssetImportTask()
        task.automated=True
        task.save=True
        task.filename=str(path)
        task.destination_path=ROOT.rstrip('/')
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        if not u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            raise RuntimeError('Could not import '+ROOT+name)


class Steps:
    """Play only new contacts. Discard muted ones instead of queuing them."""
    def __init__(self,g):
        import unreal as u
        self.u=u
        cfg=Path(__file__).with_name('CharacterMotion.json')
        p=json.loads(cfg.read_text(encoding='utf8')).get('footsteps',{}) if cfg.exists() else {}
        self.walk=p.get('walkCm',250.)
        self.span=max(1.,p.get('fastCm',450.)-self.walk)
        self.level=p.get('volumeWalk',.06)
        self.gain=p.get('volumeFast',.08)-self.level
        self.spread=p.get('pitchSpread',.03)
        self.fade=p.get('fadeSeconds',.04)
        self.windows={4:p.get('quiet04',.75),6:p.get('quiet06',.90)}
        self.clips=[u.load_asset(ROOT+name) for name in NAMES]
        self.playing=None
        self.last=-1
        self.rng=random.Random(2411)

    def tick(self,g,contact,pace,can_play):
        """Call after Night.step so the echo's first frame is already quiet."""
        e=getattr(g.night,'echoes',None)
        quiet=e and e.age<self.windows.get(e.active,0.)
        if can_play and not quiet and not contact:
            return
        comp=self.playing
        self.playing=None
        if comp and self.u.SystemLibrary.is_valid(comp):
            if quiet or not can_play:
                comp.fade_out(self.fade,0.)
            else:
                comp.stop()
        if quiet or not can_play:
            return
        i=self.rng.randrange(len(self.clips)-(self.last>=0))
        if 0<=self.last<=i:
            i+=1
        self.last=i
        clip=self.clips[i]
        if clip:
            gain=self.level+self.gain*min(1.,max(0.,(pace-self.walk)/self.span))
            pitch=1.+self.rng.uniform(-self.spread,self.spread)
            self.playing=self.u.GameplayStatics.spawn_sound2d(g.w,clip,gain,pitch)
