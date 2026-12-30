# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can each kit replace static detail without altering the puzzle or the route?
"""Editor binding for the separate Studio map. No runtime spawning or asset writes."""
import hashlib
import json
from collections import Counter,defaultdict
from pathlib import Path

import unreal as u
import HouseParts
import BakePressBody

ROOT='/Game/Night/Workshop'
SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'Workshop'
COUNTERS={'DeskFeed':'tray','DeskTool':'desktop','DeskTillBody':'till'}
LINE=('checker','sorter','belt','mill','dock')
SOLIDS=(2,25,38,57,86,100)


def load(name):
    return json.loads((SOURCE/(name+'.json')).read_text(encoding='utf-8'))


class Workshop:
    """Share geometry across placements, retain separate triggers and motion pivots."""
    def __init__(self,mats):
        self.index=load('index')
        self.models={}
        self.instances=Counter()
        self.placed=defaultdict(Counter)
        self.hulls=Counter()
        self.replaced=Counter()
        self.visuals=Counter()
        self.omit={key for key in COUNTERS.values() if '-Original'+key.title() in u.SystemLibrary.get_command_line()}
        assert self.index['units']=='cm'
        def mesh(key,data,mat):
            assert mat in mats
            digest=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            path=ROOT+'/SM_'+key+'_'+digest[:10]
            return BakePressBody.register(key,data,path=path,finish=mat)
        for key,group in load('building').items():
            self.models[key]=mesh(key,group,'oak')
        for key in (*COUNTERS.values(),*LINE,'robot'):
            groups=load(key)
            assert set(groups)==set(self.index['models'][key]['surfaces'])
            self.models[key]={m:mesh(key+'_'+m,data,m) for m,data in groups.items()}
        u.log('STUDIO geometry verified and registered')

    def profile(self,scope,kind,p,size,m,rot,solid):
        """Only architecture can use a normalized profile. Keep existing collision boxes."""
        key=HouseParts.select(scope,kind,p,size,m,rot,solid)
        self.placed[str(scope)][key or '_reference']+=1
        if key:
            assert not solid
            return self.models[key]

    def place(self,group,tag,models):
        for key in models:
            self.instances[key]+=1
            if group.name in COUNTERS:
                pivot=tuple(self.index['origins'][key])
                if key=='till':
                    from ShiftTillArt import KIT_ORIGIN, SHIFT_Y
                    assert pivot==KIT_ORIGIN
                    pivot=(pivot[0],pivot[1]+SHIFT_Y,pivot[2])
                elif key in ('tray','desktop'):
                    import ShiftPress
                    pivot=(pivot[0],pivot[1]+ShiftPress.SHIFT_Y,pivot[2])
                assert pivot==tuple(group.o)
            for mat,mesh in self.models[key].items():
                a=group.s.shape(0,group.o,(100,100,100),mat,(0,0,0),False)
                c=a.static_mesh_component
                if not c.set_static_mesh(mesh):
                    raise RuntimeError('Cannot bind '+key+' '+mat)
                c.set_collision_profile_name('NoCollision')
                assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
                if group.rev:
                    a.set_actor_scale3d(u.Vector(-1.,1.,1.))
                assert c.get_material(0).get_name()=='MI_'+mat
                tag(a,group.name+'_kit_'+key+'_'+mat,group.moving)
                self.visuals[key]+=1

    def replace(self,group,tag,solid):
        """Preserve every old solid as an invisible, independently switchable collision hull."""
        name=group.name
        i=group.i+1
        if name in COUNTERS:
            if COUNTERS[name] in self.omit:
                return
            models=(COUNTERS[name],)
            assert not solid
        elif name.startswith('L') and name.endswith('_E'):
            models=LINE
            assert (i in SOLIDS)==bool(solid),(name,i)
        elif name.startswith('L') and name.endswith(('_R','_Q')):
            if name.endswith('_Q') and i>21:
                if i==25:
                    assert solid
                    self.hulls['spare']+=1
                    return 'collider'
                return
            models=('robot',)
            assert not solid
        else:
            return
        if i==1:
            self.place(group,tag,models)
        self.replaced[name]+=1
        if solid:
            self.hulls['stations']+=1
            return 'collider'
        return 'model'

    def verify(self):
        """Require every room to agree with its independent Blender scene inventory."""
        assert dict(self.placed)==self.index['architecture'],self.placed
        assert self.hulls=={'spare':18,'stations':108},self.hulls
        expected={v:1 for v in COUNTERS.values() if v not in self.omit}
        expected.update({k:18 for k in LINE},robot=36)
        assert self.instances==expected,self.instances
        for group,n in self.replaced.items():
            limit={'DeskFeed':13,'DeskTool':42,'DeskTillBody':59}.get(group)
            assert n==(limit or (135 if group.endswith('_E') else 21)),(group,n)
        detail=sum(n for row in self.placed.values() for key,n in row.items() if key!='_reference')
        u.log('STUDIO verified %d profiles, %d areas, 18 lines, 36 robots, 126 hulls, %d visible groups'%(
            detail,len(self.placed),sum(self.visuals.values())))

