# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a letter tray fill without changing size or hiding the player's aim?
"""Local centimetres. The only readable letter and stamp are the actual top pair."""
from functools import lru_cache
from CharacterMotion import offset

PITCH=22.
ANCHOR=(55.,23.,-15.1)
STEP=.123
DESK_TOP=4
DESK_SCALE=(11.2/18.,22./31.,.86)
DIVIDERS=(68,69,591)
# These modest shifts break up the edges without accumulating down the pile.
DRIFT=((0.,0.),(.15,-.22),(-.17,.12),(.08,.24))

@lru_cache(maxsize=12)
def mesh(name):
    """Load the same Blender models on the desk, in hand and at machine exits."""
    import unreal as u
    asset=u.load_asset('/Game/Night/MailTray/SM_'+name)
    if not asset:
        raise RuntimeError('Missing mail tray model '+name)
    return asset

def top(n):
    """Centre of the .2 cm printed envelope above n folded paper layers."""
    return .11+n*STEP

def packets(n):
    """Up to four contact stacks, with exactly n lower envelopes."""
    for start in range(0,n,10):
        section=start//10
        x,y=DRIFT[section]
        yield section,'Mail'+str(min(10,n-start)),(x,y,start*STEP)

def carry(g,n):
    """Keep the metal foot still in camera space while the top sheet rises."""
    from ShiftPlay import point
    origin=point(g.eye,g.pitch,g.yaw,*offset(g.campaign.gait,ANCHOR))
    pitch=g.pitch+PITCH
    return point(origin,pitch,g.yaw,0.,0.,top(n)),g.yaw,pitch
