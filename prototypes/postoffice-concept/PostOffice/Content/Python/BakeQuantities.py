# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do paper layers retain the brass aperture and paper detail at actual scale?
"""Use -PostBuild and -ExecutePythonScript from a full editor. No level writes."""
import json
from pathlib import Path
import unreal as u
import BakeCassette as palette
import BakePressBody as bake

SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'Volumes'
NAMES=('Sight','Load1','Load2','Load3','Load4','Load5','Load6','Stamps','Letters','Spent')

def build():
    finish=mat=None
    for name in NAMES:
        data=json.loads((SOURCE/(name+'.json')).read_text(encoding='utf8'))
        if mat is None:
            finish=data['finish']
            mat=palette.material(finish)
        assert data['finish']==finish and data['units']=='cm'
        if name.startswith('Load'):
            assert all(-4.8<x<4.15 and -8.4<y<8.4 and -.501<=z<=.503
                       for x,y,z in data['mesh']['vertices'])
        mesh=bake.register(name,data['mesh'],path='/Game/Night/Quantities/SM_'+name,finish='chalk')
        if mesh.get_material(0)!=mat:
            mesh.set_material(0,mat)
            if not u.EditorAssetLibrary.save_loaded_asset(mesh,False):
                raise RuntimeError('Material save failed '+name)
        assert mesh.get_material(0)==mat and mesh.get_num_sections(0)==1
    u.log('QUANTITY complete: '+str(len(NAMES))+' collision-free single-section assets')

if __name__=='__main__':
    build()
