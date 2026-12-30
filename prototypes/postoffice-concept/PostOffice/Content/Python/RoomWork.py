# PROTOTYPE - NOT FOR PRODUCTION
# Question: How much of a room's mail has actually had its stamp removed?
"""Room work for the next key. A letter keeps its origin until separation.

The pile counts, carried letters and queues already persist. Only mixed-origin
queues need a second list, parallel to the stamp IDs. Untagged old batches
use the room of their machine, and robot loads always belong to their lane.
"""


def _room(key):
    return int(key.split(':',1)[0])


def _insert(batch,field,key,stamps,origins=None,front=False):
    if not stamps:
        return
    items=batch[field]
    index=0 if front else len(items)
    tag=field+'_rooms'
    labels=batch.get(tag)
    if labels is None and origins is not None:
        local=_room(key)
        if any(n!=local for n in origins):
            labels=batch[tag]=[local]*len(items)
    if labels is not None:
        labels[index:index]=origins if origins is not None else [_room(key)]*len(stamps)
    items[index:index]=stamps


def load_hand(c,k,b):
    """Capture the lead and extra origins before unloading clears the hand."""
    origins=None
    if c.g.order:
        origins=[c.g.order[0].r['n']]+[item[0] for item in c.hands.extra]
    _insert(b,'hopper',k,c.hands.unload(c),origins)


def consume(batch,field,count):
    """Remove only the accepted prefix, keeping any blocked mail in place."""
    del batch[field][:count]
    tag=field+'_rooms'
    if tag in batch:
        del batch[tag][:count]
        if not batch[tag]:
            del batch[tag]


def transfer(src,field,dst,target,count,key,origin=None,front=False):
    """Move a FIFO prefix, including a partial handoff or a return to the front."""
    items=src[field][:count]
    if not items:
        return
    tag=field+'_rooms'
    origins=src[tag][:count] if tag in src else None
    if origins is None and origin and origin!=key:
        origins=[_room(origin)]*len(items)
    _insert(dst,target,key,items,origins,front)
    consume(src,field,len(items))


def _pending(batch,field,local,n):
    labels=batch.get(field+'_rooms')
    if labels is not None:
        return labels.count(n)
    return len(batch[field]) if n==local else 0


def processed(c,n):
    """Return completed separations for numbered room n, excluding all in-flight mail."""
    g=c.g
    if n not in g.runs:
        return 0
    lanes=g.runs[n]
    removed=lanes[0].r['count']-sum(lane.remain() for lane in lanes)
    if removed<=0:
        return 0
    waiting=sum(item[0]==n for item in c.hands.desk)
    waiting+=sum(item[0]==n for item in c.hands.extra)
    if g.order and g.order[0] and not g.peeled and g.order[0].r['n']==n:
        waiting+=1
    data=c.factory.data
    hand=data['carry']
    if hand['warm']:
        waiting+=_pending(hand,'warm',_room(hand['origin']),n)
    for key,b in data['lines'].items():
        local=_room(key)
        if local==n:
            waiting+=sum(len(cart['load']) for cart in b['cart'])
        for field in ('hopper','warm','ready'):
            waiting+=_pending(b,field,local,n)
    return max(0,removed-waiting)

