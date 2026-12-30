# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the eight-stage purchase path fit normal stamp sales alone?
"""Advisory route and offline targets. Never grant money or restrict a purchase."""
from collections import Counter
import json
from pathlib import Path

from CampaignStore import ITEMS
from Pneumatic import CONFIG as PIPES
from ShiftTill import UNIT_PRICE

PLAN=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
STAGES=PLAN['stages']


def _route():
    # Repeated purchases advance the next tier, separately for every panel.
    counts=Counter()
    for stage in STAGES:
        actions=[]
        for entry in stage['buys']:
            item,_,zone=entry.partition(':')
            room=int(zone) if zone else None
            counts[entry]+=1
            if item=='tube':
                actions.append((item,room,1,PIPES['fee']))
            else:
                tier=ITEMS[item][3]+counts[entry]
                actions.append((item,room,tier,ITEMS[item][5][counts[entry]-1]))
        yield tuple(actions)


ROUTE=tuple(_route())


def advice(c):
    """Show the reached stage. Higher-tier purchases are still available early."""
    here=c.g.active
    reached=max(i for i,s in enumerate(STAGES) if min(s['rooms'])<=c.unlocked)
    for i,actions in enumerate(ROUTE):
        for item,room,tier,_ in actions:
            if room is not None and room!=here:
                continue
            if item=='tube':
                if not c.pipes.paid(room):
                    return min(i,reached),item
            elif c.level(item)<tier:
                return min(i,reached),item
    return reached,None


def warning(c,item):
    """Name affected boards on one line, even when several rooms share an upgrade."""
    risks=c.factory.overloads(item)
    if not risks:
        return ''
    areas=['%s %d/%d'%('Salon' if n==0 else '%02d'%n,demand,limit)
           for n,demand,limit in risks[:2]]
    more=f' +{len(risks)-2}' if len(risks)>2 else ''
    return 'Güç aşımı   ·   '+'   ·   '.join(areas)+more


def budget():
    """Replay planned volume using live costs, carrying hundredths between stages."""
    balance=carry=mastery=0
    for index,(stage,actions) in enumerate(zip(STAGES,ROUTE)):
        if index==0:
            # Historical first till, hand-carried cassette and first robot payment.
            revenue=PLAN['opening']['cash']
        else:
            count=stage['minutes']*stage['soldPerMinute']
            revenue,carry=divmod(carry+count*UNIT_PRICE*(100+stage['combo']+mastery),100)
        cost=sum(price for _,_,_,price in actions)
        balance+=revenue-cost
        yield revenue,cost,balance,carry
        for item,_,tier,_ in actions:
            if item=='mastery':
                mastery=ITEMS[item][4][tier]
