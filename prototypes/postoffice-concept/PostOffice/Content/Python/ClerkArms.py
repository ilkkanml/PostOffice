# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the items move with the player without a visible avatar?
"""Keep the camera, carried objects and footsteps independent of character art."""
import unreal as u
from ClerkFootsteps import Steps

# Former avatar slots remain unused between doors and the two lanes of robots.
SLOTS=(255,256,257,294,295,296,297,298,299)


class Clerk:
    def __init__(self,c):
        self.steps=Steps(c.g)
        camera=c.g.pawn.get_component_by_class(u.CameraComponent)
        self.mail=[c.g.actors['hand'],c.g.dot]+[a for a,*_ in c.g.ink]
        self.in_hand=None
        if not camera or not all(self.steps.clips):
            raise RuntimeError('Missing camera or footsteps')
        # Suppress the template's first-person mesh and third-person shadow
        # without hiding the pawn, attached items, or disabling its capsule.
        self.mannequins=c.g.pawn.get_components_by_class(u.SkeletalMeshComponent)
        for component in self.mannequins:
            component.set_hidden_in_game(True,False)
            component.set_cast_hidden_shadow(False)
            component.set_cast_shadow(False)
        self.pool=[c.pool('extra',i) for i in SLOTS]
        for actor in self.pool:
            actor.set_actor_hidden_in_game(True)
            actor.set_actor_enable_collision(False)
        keep=u.AttachmentRule.KEEP_WORLD
        for i in (*range(34,70),232,*range(575,600)):
            obj=c.pool('extra',i)
            if obj.get_attach_parent_actor()!=c.g.pawn:
                if not obj.attach_to_component(camera,'',keep,keep,keep,False):
                    raise RuntimeError('Could not attach first-person prop')
        u.log('VIEW ready / no avatar / carried objects and footsteps active')

    def tick(self,c,dt):
        """Update after the press and the room's one-shot scares have resolved."""
        g,m=c.g,c.gait
        held=bool(g.order and g.press.phase=='carry')
        if held!=self.in_hand:
            # Resolve the live component once per pickup. A cached Python
            # wrapper can become invalid between two carry interactions.
            if held:
                camera=g.pawn.get_component_by_class(u.CameraComponent)
                if not camera:
                    raise RuntimeError('Missing camera for carried mail')
            keep=u.AttachmentRule.KEEP_WORLD
            release=u.DetachmentRule.KEEP_WORLD
            for obj in self.mail:
                if held:
                    if not obj.attach_to_component(camera,'',keep,keep,keep,False):
                        raise RuntimeError('Could not attach carried mail')
                elif obj.get_attach_parent_actor()==g.pawn:
                    obj.detach_from_actor(release,release,release)
            self.in_hand=held
        self.steps.tick(g,m.contact,c.pace,c.can_step and not c.page and not g.sale.busy)


