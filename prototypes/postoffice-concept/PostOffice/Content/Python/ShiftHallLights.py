# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can we skip hidden shadow casters without changing the arcade?
"""Manage only the render visibility of fixed contents behind the side portals."""
import ShiftLayout as L

# In centimetres along the corridor. Even at the hard limit a ray through
# the widest opening penetrates <160 cm (400 * (574+100) / (1800-100)).
# The nearest two portals and the direct lobby portal stay fully populated.
NEAR,PREPARE,RELEASE=1800.,2400.,3000.
BATCH=64


def fixtures(run):
    for group,_,_ in run.stock:
        yield from group
    yield from run.equipment
    yield from run.queue


class Room:
    def __init__(self,r,runs):
        self.centre=r['centre']
        self.parts=[]
        for lane in runs:
            for actor in fixtures(lane):
                centre,extent=actor.get_actor_bounds(False)
                depth=(centre.y-r['edge'])*r['side']-extent.y
                part=actor.static_mesh_component
                if depth>=192 and part.get_editor_property('visible'):
                    self.parts.append(part)
        self.hidden=0
        self.want=True

    def change(self,budget):
        # This flag is independent of the game-owned actor hidden/collision flags.
        # Reverse direction from the current prefix if the player doubles back.
        old=self.hidden
        end=max(0,old-budget) if self.want else min(len(self.parts),old+budget)
        for i in range(min(old,end),max(old,end)):
            self.parts[i].set_visibility(self.want,False)
        self.hidden=end
        return abs(end-old)


class ShadowRooms:
    def __init__(self,runs,x):
        self.rooms=[Room(r,runs[r['n']]) for r in L.ROOMS if 2<=r['n']<=12]
        for room in self.rooms:
            if abs(room.centre-x)>RELEASE:
                room.want=False
                room.change(len(room.parts))

    def count(self):
        return sum(room.hidden for room in self.rooms)

    def arrive(self,x):
        # Quick travel must restore nearby contents before moving the pawn.
        for room in self.rooms:
            if abs(room.centre-x)<=PREPARE:
                room.want=True
                room.change(room.hidden)

    def step(self,x):
        budget=BATCH
        for room in self.rooms:
            dx=abs(room.centre-x)
            if dx<=PREPARE:
                room.want=True
            elif dx>RELEASE:
                room.want=False
            if room.hidden and dx<=NEAR:
                room.change(room.hidden)
            elif budget and room.want and room.hidden:
                budget-=room.change(budget)
        if budget:
            for room in self.rooms:
                if not room.want and room.hidden<len(room.parts):
                    budget-=room.change(budget)
                    if not budget:
                        break
