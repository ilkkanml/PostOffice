# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the lesson stay readable without replacing any existing UI text?
"""Two retired address strokes are movable and no longer used by printed envelopes."""
import unreal as u
from ShiftRoute import put,show
from ShiftGuide import marker,CELLS


class Placard:
    """An unlit flat print in the same camera frame as the counter and other labels."""
    def __init__(self,obj,material,width,height):
        self.obj=obj
        self.cell=None
        self.depth=19.5
        obj.set_actor_enable_collision(False)
        c=obj.static_mesh_component
        c.set_cast_shadow(False)
        self.print=c.create_dynamic_material_instance(0,material)
        if not self.print:
            raise RuntimeError('Cannot bind the guide atlas')
        k=self.depth/2100.
        obj.set_actor_scale3d(u.Vector(k*height,k*width,.0001))
        show(obj,False)

    def draw(self,g,project,cell=None,x=0.,y=0.):
        if cell!=self.cell:
            self.cell=cell
            show(self.obj,cell is not None)
            if cell is not None:
                self.print.set_scalar_parameter_value('Cell',float(CELLS[cell]))
        if cell is not None:
            k=self.depth/21.
            p=project(g.eye,g.pitch,g.yaw,self.depth,x*k,y*k)
            put(self.obj,p,g.yaw,g.pitch+90.)


class TutorialHUD:
    """One step card and one small target label. Do not consume game input."""
    def __init__(self,g):
        mat=u.load_asset('/Game/Night/Tutorial/'+('M_WalkGuide' if g.w.get_name().endswith('Campaign') else 'M_FirstSale'))
        if not mat:
            raise RuntimeError('Run BakeGuide.py in the editor first')
        self.card=Placard(g.actors['line'],mat,13.6,3.4)
        self.pin=Placard(g.actors['line2'],mat,3.5,1.75)

    def draw(self,g,project):
        # Leave the handle and the entire envelope clear in the desk close-up.
        closeup=g.order and g.press.phase not in ('carry','place','tray')
        position=(0.,9.) if closeup else (-12.72,6.21)
        self.card.draw(g,project,g.guide.cue,*position)
        target=marker(g,g.guide.goal)
        self.pin.draw(g,project,*(target or (None,)))
