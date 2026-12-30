# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do individual edges read in the hall and at arm's length?
"""Visual-only replacements for the original body component. Top and stamp stay attached."""
import unreal as u
from PaperLayers import profile

if '-LegacyStacks' in u.SystemLibrary.get_command_line():
    from PaperLayers import ROOT,TIERS,CORNERS
else:
    from PaperHybrid import ROOT,TIERS,CORNERS


def asset(key):
    mesh=u.load_asset(ROOT+'/'+key)
    if not mesh:
        raise RuntimeError('Missing paper asset '+key+' (run PaperWorkshop.py)')
    return mesh


class SharedPaper:
    def __init__(self):
        self.material=asset('M_ArchiveEdges')
        self.shapes=[[asset('SM_%s%d'%(name,i)) for i in range(count)]
                     for name,count,_,_ in TIERS]
        self.corners=[asset('SM_Corner%d'%i) for i in range(len(CORNERS))]
        self.assigned={}
        u.log('PAPER active '+ROOT)

    def dress(self,group,room,lane,index,n):
        """Only replace geometry when crossing a height band. Reuse the original collider."""
        address=room,lane,index
        current=profile(n,*address)
        if self.assigned.get(address)==current:
            return
        body,top,_=group
        if address not in self.assigned:
            slots=len(self.corners)+(2 if ROOT.endswith('/LooseMail') else 0)
            corner=hash((index,room,lane,589))%slots
            if corner<len(self.corners):
                top.static_mesh_component.set_static_mesh(self.corners[corner])
        tier,variant=current
        component=body.static_mesh_component
        shape=self.shapes[tier][variant]
        if not component.set_static_mesh(shape):
            raise RuntimeError('Failed to attach '+shape.get_name())
        component.set_material(0,self.material)
        self.assigned[address]=current
