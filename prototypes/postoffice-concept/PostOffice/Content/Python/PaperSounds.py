# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Original, short nonmusical foley for the postage table."""
from array import array
import math
import os
import random
import wave
import unreal as u

RATE=44100

def press_signal(kind):
    """Mechanical transients and a quiet heater bed for the service desk."""
    from ShiftPress import TIMES
    phase={'PressDown':'closing','PressHeat':'heating','PressUp':'opening'}[kind]
    duration=TIMES[phase]
    rng=random.Random(724)
    low=mid=0.
    for i in range(round(duration*RATE)):
        t=i/RATE
        unit=t/duration
        white=rng.uniform(-1.,1.)
        low=.95*low+.05*white
        mid=.59*mid+.41*white
        if phase=='heating':
            # A relay closes, paper settles and faint transformer vibration remains.
            w=math.tau*100*t
            v=.08*math.sin(w)+.028*math.sin(2.01*w)+.06*(white-mid)
            v*=min(1.,t/.04,(duration-t)/.09)
            v+=(.26*(mid-low)+.12*math.sin(7*w))*math.exp(-120*t)
        else:
            down=phase=='closing'
            # Spring tension rises on descent, releases on the way back up.
            f=420+(-190 if down else 190)*unit
            v=(.31*(mid-low)+.025*math.sin(math.tau*f*t))*math.sin(math.pi*unit)
            hit=t-(duration-.055 if down else .005)
            if hit>=0:
                w=math.tau*(186 if down else 313)*hit
                v+=(.36*math.sin(w)+.16*math.sin(w*3.78)+.28*white)*math.exp(-69*hit)
        yield round(32000*max(-1.,min(1.,v))*min(t/.001,1.,(duration-t)/.012))

def signal(kind):
    if kind=='TillLatch':
        # Two contacts in a single dry drawer-latch strike. No bell on payment.
        rng=random.Random(537)
        for i in range(round(.15*RATE)):
            t=i/RATE
            v=0.
            for at,pitch,level in ((0.,410.,.68),(.031,218.,1.)):
                a=t-at
                if a<0:
                    continue
                w=math.tau*pitch*a
                v+=level*(.36*rng.uniform(-1.,1.)*math.exp(-200*a)+
                          .30*math.sin(w)*math.exp(-52*a)+
                          .19*math.sin(4.7*w)*math.exp(-89*a))
            yield round(31500*min(1.,(.15-t)/.012)*max(-1.,min(1.,v)))
        return
    if kind.startswith('Press'):
        yield from press_signal(kind)
        return
    rng=random.Random(19)
    bell=kind=='CounterBell'
    motor=kind=='PaperMill'
    duration=.62 if motor else (.94 if bell else (.15 if kind=='PaperLift' else .055))
    prev=0.
    body=0.
    for i in range(round(duration*RATE)):
        t=i/RATE
        n=rng.uniform(-1.,1.)
        if motor:
            # Paper catches, rollers spin up, intermittent shears then a quick stop.
            phase=math.tau*(81.*t+24.*t*t)
            body=.82*body+.18*n
            grip=.18*math.exp(-36.*t)*(n-prev)
            cut=(.15+.85*max(0.,math.sin(phase/5.))**4)
            v=grip+(.14*math.sin(phase)+.065*math.sin(2.03*phase)+
                    .43*body+cut*(.14*n-.10*prev))*min(1.,t/.048,(duration-t)/.105)
        elif bell:
            # Inharmonic modes of one metal shell, with a short striker transient.
            v=.13*n*math.exp(-210*t)
            for f,a,d in [(1688,.39,4.8),(3207,.17,8),(4192,.11,12),(6719,.05,20)]:
                v+=a*math.sin(math.tau*f*t)*math.exp(-d*t)
        else:
            env=math.sin(math.pi*t/duration)**.72
            burst=(.42+.58*math.sin(72*t)**4) if kind=='PaperLift' else (.18+.82*rng.random()**10)
            v=(.35*n-.27*prev)*env*burst
        prev=n
        yield round(32000*v*min(t/.002,1.)*min((duration-t)/.025,1.))

def bake():
    for name in ['PaperLift','PaperTear','CounterBell','PaperMill','PressDown','PressHeat','PressUp','TillLatch']:
        dest='/Game/Postal/Sounds'
        if u.EditorAssetLibrary.does_asset_exist(dest+'/'+name):
            continue
        path=os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()),name+'.wav')
        with wave.open(path,'wb') as out:
            out.setparams((1,2,RATE,0,'NONE',''))
            out.writeframes(array('h',signal(name)).tobytes())
        task=u.AssetImportTask()
        task.automated=True
        task.save=True
        task.filename=path
        task.destination_path=dest
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        if not u.EditorAssetLibrary.does_asset_exist(dest+'/'+name):
            raise RuntimeError('Foley import failed for '+name)
