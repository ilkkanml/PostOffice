# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the two glass contacts and the distant shred identify different rooms?
# Date: 2026-12-29
"""Small, original mechanical sounds for the archive. Import only in the map bake."""
from array import array
import math
import os
import random
import wave

import unreal as u

from PaperSounds import RATE, signal

ROOT='/Game/Postal/Sounds/'
CLIPS={'ShiftRingTap':.27, 'ShiftWallMill':.72, 'ShiftWireDrag':1.13, 'ShiftTorchClick':.10}
# Time against the light/prop animation, clip, level, pitch. The shutter stays silent.
CUES={
    3: ((.55,'ShiftRingTap',.24,1.),(.92,'ShiftRingTap',.19,.97)),
    5: ((1.10,'ShiftWallMill',.22,.94),),
    11: ((1.70,'ShiftWireDrag',.18,1.),),
}


def _signal(name):
    """Return repeatable mono PCM. The shred is the existing machine heard through masonry."""
    length=round(RATE*CLIPS[name])
    rng=random.Random(9912)
    mill=iter(signal('PaperMill')) if name=='ShiftWallMill' else None
    low=mid=0.
    for i in range(length):
        t=i/RATE
        noise=rng.uniform(-1.,1.)
        if mill is not None:
            sample=next(mill,0)/32768
            low+=.21*(sample-low)
            mid+=.12*(low-mid)
            v=1.43*mid+.09*sample
        elif name=='ShiftRingTap':
            # A blunt impact and three damped, inharmonic modes of a wire-reinforced pane.
            v=.34*noise*math.exp(-490*t)
            for freq,gain,decay in ((617,.41,43),(1795,.25,26),(3210,.11,53)):
                v+=gain*math.exp(-decay*t)*math.sin(math.tau*freq*t)
        elif name=='ShiftWireDrag':
            # A taut wire slips past three clips with increasingly close friction pulses.
            low+=.09*(noise-low)
            mid+=.48*(noise-mid)
            drag=math.sin(math.pi*i/length)**.75
            grit=.28+.72*math.sin(54*t+31*t*t)**4
            v=.68*(mid-low)*drag*grit
            for start in (.05,.48,.82):
                age=t-start
                if age>=0.:
                    v+=(.19*math.sin(math.tau*1289*age)+.18*noise)*math.exp(-56*age)
        else:
            v=0.
            for start,level in ((0.,.61),(.027,.37)):
                age=t-start
                if age>=0.:
                    v+=level*math.exp(-141*age)*(.76*noise+.41*math.sin(math.tau*428*age))
        fade=min(1.,t/.0008,(length-1-i)/(.014*RATE))
        yield round(31500*fade*max(-1.,min(1.,v)))


def build():
    """Import only missing clips, using the same Unreal asset pipeline as PaperSounds."""
    saved=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
    for name in CLIPS:
        if u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            continue
        path=os.path.join(saved,name+'.wav')
        with wave.open(path,'wb') as out:
            out.setparams((1,2,RATE,0,'NONE',''))
            out.writeframes(array('h',_signal(name)).tobytes())
        task=u.AssetImportTask()
        task.automated=True
        task.save=True
        task.filename=path
        task.destination_path=ROOT.rstrip('/')
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        if not u.EditorAssetLibrary.does_asset_exist(ROOT+name):
            raise RuntimeError('Archive foley import failed for '+name)


class Foley:
    """One set of sound cues per outage, driven by the room clock rather than line speed."""

    def __init__(self,game):
        self.world=game.w
        self.clips={name:u.load_asset(ROOT+name) for name in CLIPS}
        self.playing=[]
        self.next_cue=0

    def switch(self):
        """Play a quiet mechanical detent on a torch toggle."""
        click=self.clips['ShiftTorchClick']
        if click:
            u.GameplayStatics.play_sound2d(self.world,click,.15)

    def pose(self,n,t,duration):
        """Release active audio on room exit without firing the remaining cues."""
        if t>=duration:
            for component in self.playing:
                if component and u.SystemLibrary.is_valid(component):
                    component.fade_out(.045,0.)
            self.playing.clear()
            self.next_cue=0
            return
        cues=CUES.get(n,())
        while self.next_cue<len(cues) and t>=cues[self.next_cue][0]:
            _,name,volume,pitch=cues[self.next_cue]
            self.next_cue+=1
            sound=self.clips[name]
            if sound:
                self.playing.append(u.GameplayStatics.spawn_sound2d(self.world,sound,volume,pitch))
