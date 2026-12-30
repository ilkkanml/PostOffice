# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do quiet room tones make a single unexplained sound easier to locate?
# Date: 2026-12-29
"""Original room tones and mechanical effects for the archive's quieter rooms."""
from array import array
import math
import os
import random
import wave

import unreal as u

from ShiftNightFoley import RATE, ROOT

CLIPS={'Rain':7., 'Building':6., 'Timber':.79, 'Cubbies':.89, 'Shoe':.52,
       'WetHeel':.67, 'Duct':1.11, 'Hatch':.48, 'Cart':2.34}
BEDS={1:('Rain',.127), 7:('Rain',.145), 8:('Building',.083), 12:('Building',.108)}
CUES={2:('Cubbies',.18), 4:('Shoe',.215), 6:('WetHeel',.21),
      9:('Duct',.17), 10:('Hatch',.19), 13:('Cart',.20)}
OVERLAP=.63
PREFIX='ShiftEcho'


def _samples(key):
    """Generate finite mono PCM. Impacts excite short resonances in the surface."""
    rng=random.Random(403+list(CLIPS).index(key))
    seconds=CLIPS[key]
    length=round(RATE*seconds)
    air=mid=low=drop=0.
    drop_phase=0.
    drop_pitch=0.
    for i in range(length):
        t=i/RATE
        x=rng.uniform(-1.,1.)
        air+=.017*(x-air)
        low+=.088*(x-low)
        mid+=.49*(x-mid)
        rough=mid-low
        soft=low-air
        k=i/(length-1)
        arch=math.sin(math.pi*k)
        if key=='Rain':
            # Broad wash outside the window and occasional drops catching the metal sill.
            if rng.random()<41/RATE:
                drop=rng.uniform(.04,.20)
                drop_pitch=math.tau*rng.uniform(520,1930)/RATE
                drop_phase=0.
            drop_phase+=drop_pitch
            drop*=.9968
            wind=.89+.10*math.sin(1.7*t)
            v=(.24*rough+.45*low+.06*x)*wind+drop*math.sin(drop_phase)
        elif key=='Building':
            motor=math.tau*49.9*t+.09*math.sin(4.3*t)
            v=.62*air+.14*soft+.047*math.sin(motor)+.036*math.sin(2*motor)
        elif key=='Timber':
            strain=math.sin(15*t+24*t*t)**4
            v=(.53*low+.33*air+.13*math.sin(math.tau*(179*t-42*t*t)))*arch*strain
        elif key=='Cubbies':
            slip=math.sin(19*t+4*math.sin(9*t))**4
            v=(.53*rough+.19*(x-mid)+.26*soft)*(.13+.75*slip)*arch
        elif key in ('Shoe','WetHeel'):
            # Weight on the heel followed by a softer contact at the toe.
            v=0.
            for start,weight in ((.012,1.),(.155,.58)):
                a=t-start
                if a>=0:
                    pulse=math.exp(-22*a)*min(1.,a/.008)
                    v+=weight*pulse*(1.06*low+.31*math.sin(math.tau*94*a))
            if key=='WetHeel':
                v+=.40*rough*math.sin(35*t)**4*arch
                for at in (.23,.335,.41):
                    a=t-at
                    if a>=0:
                        v+=.155*math.exp(-72*a)*math.sin(math.tau*(438*a+7230*a*a))
        elif key=='Duct':
            v=(.57*soft+.25*rough)*arch*(.73+.27*math.sin(70*t+25*t*t))
            for at in (.016,.34,.92):
                a=t-at
                if a>=0:
                    v+=math.exp(-38*a)*(.33*math.sin(math.tau*277*a)+.27*rough)
        elif key=='Hatch':
            v=.36*mid*math.exp(-95*t)
            for freq,decay,gain in ((387,24,.31),(911,27,.23),(2075,49,.19)):
                v+=gain*math.sin(math.tau*freq*t)*math.exp(-decay*t)
        else:
            # Uneven wheels slow over stone seams before the frame settles.
            wheel=math.tau*(5.2*t-1.04*t*t)
            v=(.95*air+.35*low)*arch*(.75+.25*math.sin(wheel))
            for at in (.09,.36,.68,1.06,1.55,2.04,2.13):
                a=t-at
                if 0<=a<.19:
                    v+=math.exp(-29*a)*(.28*math.sin(math.tau*127*a)+.69*soft+.24*rough)
        if key in ('Rain','Building'):
            edge=min(t,(length-1-i)/RATE)
            fade=math.sin(math.pi*.5*min(1.,edge/OVERLAP))
        else:
            fade=min(1.,t/.003,(length-1-i)/(.021*RATE))
        yield round(30000*fade*max(-1.,min(1.,v)))


def build():
    """Import missing clips once in the Unreal editor, leaving existing assets intact."""
    saved=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
    for key in CLIPS:
        name=PREFIX+key
        if u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            continue
        path=os.path.join(saved,name+'.wav')
        with wave.open(path,'wb') as out:
            out.setparams((1,2,RATE,0,'NONE',''))
            out.writeframes(array('h',_samples(key)).tobytes())
        task=u.AssetImportTask()
        task.automated=True
        task.save=True
        task.filename=path
        task.destination_path=ROOT.rstrip('/')
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        if not u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            raise RuntimeError('Echo foley import failed for '+name)


class Foley:
    """Room tones overlap only at their soft edges. Point sounds use world centimetres."""

    def __init__(self,game):
        self.world=game.w
        self.clips={k:u.load_asset(ROOT+PREFIX+k) for k in CLIPS}
        self.attenuation=u.SoundAttenuation()
        self.beds=[]
        self.spots=[]
        self.room=0
        self.dim=False
        self.plan=0.
        self.restart=0.
        self.timber=3.1
        self.cart=None
        self.rolling=0.

    def cue(self,n,xyz):
        """Trigger a single spatial event, or let the sound drop away over the plan."""
        if n==12:
            self.plan=4.8
        elif n in CUES:
            key,level=CUES[n]
            if self.clips[key]:
                self.spots.append(u.GameplayStatics.spawn_sound_at_location(
                    self.world,self.clips[key],u.Vector(*xyz),u.Rotator(),level,1.,0.,self.attenuation))
                if n==13:
                    self.cart=self.spots[-1]
                    self.rolling=0.

    def update(self,room,dt,held):
        """Follow real time, independent of the simulated conveyor speed."""
        if self.room!=room:
            for component in self.beds+self.spots:
                if component and u.SystemLibrary.is_valid(component):
                    component.fade_out(.19,0.)
            self.beds.clear()
            self.spots.clear()
            self.cart=None
            self.room=room
            self.restart=0.
            self.timber=3.1
            if room!=12:
                self.plan=0.
        if room==13 and self.cart and u.SystemLibrary.is_valid(self.cart):
            import ShiftLayout as L
            self.rolling=min(1.,self.rolling+dt/CLIPS['Cart'])
            y=34+425*(1.-self.rolling)**1.33
            self.cart.set_world_location(u.Vector(*L.world(L.ROOMS[12],574,y,11)),False,True)
        if room not in BEDS:
            return
        self.plan=max(0.,self.plan-dt)
        if room==1 and self.timber>0.:
            self.timber-=dt
            if self.timber<=0. and self.clips['Timber']:
                self.spots.append(u.GameplayStatics.spawn_sound2d(self.world,self.clips['Timber'],.101))
        key,level=BEDS[room]
        self.restart-=dt
        new=self.restart<=0.
        if new:
            self.beds=[b for b in self.beds if b and u.SystemLibrary.is_valid(b)]
            if self.clips[key]:
                self.beds.append(u.GameplayStatics.spawn_sound2d(self.world,self.clips[key],level))
            self.restart=CLIPS[key]-OVERLAP
        dim=(room==7 and held) or (room==12 and self.plan>0.)
        if new or dim!=self.dim:
            self.dim=dim
            for component in self.beds:
                if component and u.SystemLibrary.is_valid(component):
                    component.set_low_pass_filter_frequency(680. if dim else 20000.)
                    component.set_low_pass_filter_enabled(dim)
                    component.adjust_volume(.26,.26 if dim else 1.)
