# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a verified stamp travel to the till while its print stays on display?
"""Only the paper original is merchandise. A display print never credits the till.

Alarm and outlet entries pair the unique stamp ID with its physical output port.
An alarm owns both items. Acknowledging it releases the original and hands over
the print. With automation the drawer takes the print immediately. All queues
are persisted in the existing trade save and old album entries are already hung.
"""
from StampStock import ORDINARY, FIRST_WONDER, PER_PAGE


def _trade(c):
    return getattr(getattr(c,'trade',None),'data',{})


def _read(c):
    return _trade(c).get('prints',{})


def _write(c):
    data=c.trade.data
    if 'prints' not in data:
        data['prints']=dict(alarms={},outlet={},drawers={},held=[])
    return data['prints']


def _province(stamp):
    return (stamp-ORDINARY)//PER_PAGE+1


def complete(c):
    """Return true only when every slot of one province has been filled."""
    counts={}
    for stamp in getattr(c,'album',()):
        if ORDINARY<=stamp<FIRST_WONDER:
            n=_province(stamp)
            counts[n]=counts.get(n,0)+1
            if counts[n]==PER_PAGE:
                return True
    return False


def auto(c):
    """Ownership persists across shifts, while prints start afresh."""
    return getattr(c,'levels',{}).get('autoPrint',-1)>=0


def alarm(c,origin):
    """Return the next stamp to acknowledge on this machine, or None."""
    queue=_read(c).get('alarms',{}).get(origin)
    return queue[0][0] if queue else None


def busy(c,origin):
    """An original awaiting collection or free output space holds the machine."""
    d=_read(c)
    return bool(d and (d['alarms'].get(origin) or d['outlet'].get(origin)))


def origins(c):
    """Return only machines where a physical print awaits collection."""
    d=_read(c)
    return list(dict.fromkeys(k for name in ('alarms','drawers')
                              for k,v in d.get(name,{}).items() if v))


def drawer(c,origin):
    """Return this machine's automatic collection in discovery order."""
    return list(_read(c).get('drawers',{}).get(origin,()))


def held(c):
    """Prints in the archive sleeve do not occupy the bag or hand cassette."""
    return list(_read(c).get('held',()))


def pending(c):
    """Count originals outside regular stock, cassettes and transit slips."""
    d=_read(c)
    return len(_trade(c).get('province',()))+sum(len(v) for name in ('alarms','outlet')
                                                for v in d.get(name,{}).values())


def discovered(c):
    """Each stamp can make exactly one print, including those in old albums."""
    d=_read(c)
    seen=set(getattr(c,'album',()))
    seen.update(d.get('held',()))
    for queue in d.get('alarms',{}).values():
        seen.update(s for s,port in queue)
    for queue in d.get('drawers',{}).values():
        seen.update(queue)
    return seen


def lost(c):
    """Only originals sold before inspection. Never grant a display print."""
    return set(_trade(c).get('lostProvince',()))


def record_sale(c,raw):
    sold={stamp for stamp in raw if ORDINARY<=stamp<FIRST_WONDER}
    if sold:
        c.trade.data['lostProvince']=sorted(lost(c) | (sold-discovered(c)))
        _changed(c)


def restore_losses(c):
    """Reconstruct legacy unique originals once at a safe save boundary.

    The removed pile entry alone is insufficient. Its letter may be on a
    robot or heating, or its original and print may already be separate.
    """
    trade=c.trade.data
    if 'lostProvince' in trade:
        return
    stock=c.g.stock
    live=set(stock.positions) | stock.unchecked | discovered(c)
    live.update(c.g.bag)
    live.update(item[-1] for item in c.hands.desk)
    factory=c.factory.data
    live.update(factory['carry']['warm'])
    for line in factory['lines'].values():
        for key in ('hopper','warm','ready'):
            live.update(line[key])
        for cart in line['cart']:
            live.update(cart['load'])
    for key in ('raw','province'):
        live.update(trade.get(key,()))
    for _,work in c.trade.inspections():
        live.update(work['queue'])
        live.update(work['waiting'])
    for boxes in [*trade['out'].values(),trade['transit'].values()]:
        for box in boxes:
            live.update(box['raw'])
            live.update(box.get('province',()))
    trade['lostProvince']=[s for s in range(ORDINARY,FIRST_WONDER) if s not in live]


def _changed(c):
    if hasattr(c,'save_delay'):
        c.save_delay=.1


def release(c,origin):
    """Retry only pending originals. A full tray never repeats a discovery."""
    blocked=_read(c).get('outlet',{})
    queue=blocked.get(origin)
    while queue:
        stamp,port=queue[0]
        if not c.trade._print_original(c,origin,stamp,port):
            return
        queue.pop(0)
        _changed(c)
    blocked.pop(origin,None)


def retry(c):
    """Also serve manual workstations and stopped lines as exits become free."""
    for origin in tuple(_read(c).get('outlet',{})):
        release(c,origin)


def inspect(c,origin,stamp,port):
    """Commit a verified province stamp once, after the input is accepted."""
    if not ORDINARY<=stamp<FIRST_WONDER or stamp in discovered(c):
        return
    d=_write(c)
    if auto(c):
        d['drawers'].setdefault(origin,[]).append(stamp)
        d['outlet'].setdefault(origin,[]).append([stamp,port])
        release(c,origin)
    else:
        d['alarms'].setdefault(origin,[]).append([stamp,port])
    _changed(c)


def enable(c):
    """A purchased upgrade clears existing alarms into their own drawers."""
    if not auto(c):
        return
    d=_write(c)
    for origin,orders in d['alarms'].items():
        d['drawers'].setdefault(origin,[]).extend(entry[0] for entry in orders)
        d['outlet'].setdefault(origin,[]).extend(orders)
    d['alarms'].clear()
    retry(c)
    _changed(c)


def take(c,origin):
    """Acknowledge one alarm, or empty the selected machine's print drawer."""
    if not _read(c):
        return []
    d=_write(c)
    queue=d['alarms'].get(origin)
    if queue:
        entry=queue.pop(0)
        if not queue:
            del d['alarms'][origin]
        d['outlet'].setdefault(origin,[]).append(entry)
        release(c,origin)
        items=[entry[0]]
    else:
        items=d['drawers'].pop(origin,[])
    if items:
        d['held'].extend(items)
        _changed(c)
    return items


def place(c,province):
    """Hang the carried prints of one province only. Plate numbers start at 1."""
    items=[s for s in held(c) if _province(s)==province]
    if items:
        d=_write(c)
        c.album.update(items)
        d['held']=[s for s in d['held'] if _province(s)!=province]
        _changed(c)
    return items
