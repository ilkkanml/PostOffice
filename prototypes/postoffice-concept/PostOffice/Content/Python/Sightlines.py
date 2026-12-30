# PROTOTYPE - NOT FOR PRODUCTION
"""Share a door's visible set between floor geometry and its controls."""
from ShiftLayout import AXES, ROOMS

# Original map slots, extended slots. The last ten floor actors are diagrams.
POOLS={'floor':(450,1440),'port':(0,96)}


def capacity(c,group):
    small,full=POOLS[group]
    return full if 'cp_'+group+str(full-1) in getattr(c.g,'actors',{}) else small


def zones(c):
    """Cull behind the solid corridor partition, never at the room threshold.

    Only rendering uses this set. Interaction, staged equipment, unlocks and
    power consumption continue to use the campaign's own rules.
    """
    g=c.g
    result={g.active}
    if not hasattr(c,'unlocked') or capacity(c,'floor')==POOLS['floor'][0]:
        return frozenset(result)
    x,y=g.eye[:2]
    # Room 14 faces the open concourse. Its opposite wall and the hub are
    # visible together, including when looking back through the doorway.
    result.add(0)
    if x<2800 and c.unlocked>=14:
        result.add(14)
    if x>1640:
        side=1 if y>sum(AXES)/2 else -1
        for r in ROOMS[:min(c.unlocked,13)]:
            if side==r['side'] and abs(x-r['centre'])<1050:
                result.add(r['n'])
    return frozenset(result)
