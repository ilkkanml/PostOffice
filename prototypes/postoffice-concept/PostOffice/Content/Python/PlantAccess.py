# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does buying a machine unlock installation without starting an entire factory?
"""Ownership lives in the notebook. Only individual commissioned units work."""

FIRST={key:(3 if key=='sorter' else 0)
       for key in ('heater','separator','mill','checker','sorter','case','dock')}


def physical(c,key):
    """Early sorting is performed in the checker drawer, before the floor model."""
    return key in FIRST and c.level(key)>=FIRST[key]


def installed(c,origin,key):
    """Only the pending operation may include an uncommitted model for collision tests."""
    return physical(c,key) and (getattr(c,'placing',None)==(origin,key) or
                                origin not in c.unplaced.get(key,()))


def level(c,origin,key):
    """Return an effective local tier without changing the global purchase."""
    tier=c.level(key)
    if (key in FIRST and tier>=FIRST[key] and origin not in ('desk','till',None)
            and hasattr(c,'installed') and not c.installed(origin,key)):
        return -1
    return tier


def value(c,origin,key):
    """Keep original table/fixture values, gate only standalone installations."""
    if key in FIRST and hasattr(c,'installed') and level(c,origin,key)<0:
        return 0
    return c.value(key)


def unlock(c,key):
    """A first purchase unlocks one copy per existing line, with no extra fee."""
    c.unplaced[key]=list(c.lanes)
    c.floor._dirty()


def fresh(c):
    """A new shift keeps purchase rights, while layouts start from empty floors."""
    return {k:list(c.lanes) for k in FIRST if physical(c,k)}

