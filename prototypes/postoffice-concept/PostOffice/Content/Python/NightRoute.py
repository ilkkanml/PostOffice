# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a visitor reach every numbered threshold and return from either direction?
# Date: 2026-12-29
"""Eye-level checks for the two connected passages. Only used by -NightTest."""
from NightArchive import AXES, BAYS, WIDTH, TURN

def circuit():
    # Every door gets a sidestep towards its plaque and a return to the main walk.
    path=[(0,0),(1850,91),(2125,91),(2220,91)]
    for side,axis in enumerate(AXES):
        if side:
            path.extend([(TURN,AXES[0]),(TURN,axis)])
        for x in (reversed(BAYS) if side else BAYS):
            path.extend([(x,axis),(x,axis+(1-2*side)*(WIDTH/2-84)),(x,axis)])
    return path+[(2210,-366),(2080,-366),(1840,-366),(0,-366),(0,0)]

def stops():
    for side,axis in enumerate(AXES):
        for x in BAYS:
            yield (x,axis),(x,axis+(1-2*side)*(WIDTH/2+115))
    yield (TURN,AXES[0]),(6320,AXES[0])
    yield (TURN,AXES[1]),(6320,AXES[1])
    yield (2700,AXES[0]),(2700,AXES[1])

def views(start):
    return [(0,start,'JoinedHall'),
            (0,(1600,55,3,5),'JoinedThreshold'),
            (0,(2210,83,0,1),'JoinedWing'),
            (0,(2280,65,0,42),'Joined01'),
            (0,(4430,52,0,5),'Joined07'),
            (0,(5780,83,0,-112),'JoinedTurn'),
            (0,(4330,-362,0,180),'JoinedReturn'),
            (0,(2460,-321,2,-166),'JoinedExit'),
            (0,(1745,-304,4,150),'JoinedDesk')]
