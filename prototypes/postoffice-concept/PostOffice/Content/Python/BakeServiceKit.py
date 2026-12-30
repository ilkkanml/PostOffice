# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can articulated tools and plant parts reuse the workshop surface library?
"""Build only missing immutable workshop parts using the verified Blender importer."""
import json
import unreal as u
from BakePostalRobots import SOURCE, PREFIX, material, baker, A

def bake():
    seen=set()
    for kit in ('Handling','Ports','Conveyor','Junction','Charging','Pneumatic','PneumaticCovers','InputKit'):
        file=SOURCE.with_name(kit+'.json')
        if not file.is_file():
            continue
        data=json.loads(file.read_text(encoding='utf-8'))
        assert (data['units'],data['front'],data['up'])==('cm','+X','+Z')
        finish=material(data['finish'])
        for name,group in data['groups'].items():
            assert name not in seen and name.isalnum()
            seen.add(name)
            mesh=baker.register(name,group,path=PREFIX+name,finish='teal')
            if mesh.get_material(0)!=finish:
                mesh.set_material(0,finish)
                if not A.save_loaded_asset(mesh,False):
                    raise RuntimeError(name)
            assert mesh.get_num_sections(0)==1 and mesh.get_material(0)==finish
        u.log('POSTAL ROBOTS '+kit+' ready '+str(len(data['groups'])))

if __name__=='__main__':
    bake()
