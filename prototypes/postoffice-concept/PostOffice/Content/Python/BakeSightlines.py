# PROTOTYPE - NOT FOR PRODUCTION
"""Extend just the existing campaign's display slots. Never rebake Studio."""
from collections import Counter
import unreal as u
from CampaignBake import DEST, floor_actor
from Sightlines import POOLS
import AlignmentRefresh


def validate(actors,full):
    scene=actors.get_all_level_actors()
    AlignmentRefresh.align(scene,inspect=True,require_current=True)
    tags=Counter(str(a.tags[1]).lower() for a in scene if len(a.tags)>1 and str(a.tags[0]).lower()=='shiftprop')
    states=[]
    for group,(before,after) in POOLS.items():
        prefix='cp_'+group
        found={k for k in tags if k.startswith(prefix)}
        if any(tags[k]!=1 for k in found):
            raise RuntimeError('Duplicate '+prefix)
        if found=={prefix+str(i) for i in range(after)}:
            states.append(True)
        elif not full and found=={prefix+str(i) for i in range(before)}:
            states.append(False)
        else:
            raise RuntimeError('Unexpected '+prefix+' set of '+str(len(found)))
    if len(set(states))!=1:
        raise RuntimeError('Partially extended campaign')
    return states[0]


def extend():
    level=u.EditorLoadingAndSavingUtils.load_map(DEST)
    if not level or level.get_name()!=DEST.rsplit('/',1)[-1]:
        raise RuntimeError('Wrong level')
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    if not validate(actors,False):
        cube=u.load_asset('/Engine/BasicShapes/Cube')
        if not cube:
            raise RuntimeError('Lost cube asset')
        for group,(first,end) in POOLS.items():
            for i in range(first,end):
                floor_actor(actors,cube,group,i)
        validate(actors,True)
        if not u.EditorLoadingAndSavingUtils.save_map(level,DEST):
            raise RuntimeError('Campaign save failed')
        u.log('SIGHTLINES extended')
    u.log('SIGHTLINES ready '+str(POOLS))


if __name__=='__main__':
    extend()
