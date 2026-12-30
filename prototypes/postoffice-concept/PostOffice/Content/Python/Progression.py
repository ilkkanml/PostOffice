# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk see what a key needs and which upgrade helps next?
"""Shared shop rules and advice. A recommendation never changes a purchase."""
import json
from pathlib import Path
from ArchiveStory import BOOK
from EconomyPlan import advice
from CampaignStore import ITEMS
from RoomWork import processed
from ShiftLayout import ROOMS
from StampStock import PAGES_PER_ROOM, PER_PAGE, WONDER_PAIRS

DATA=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
LABELS=DATA['labels']


def _num(n):
    return f'{n:,}'.replace(',','.')


def target(room):
    """Use the full original stock, rounding up any fractional envelope."""
    return (ROOMS[room-1]['count']*DATA['percent'][room-1]+99)//100


def can_buy_key(c):
    """Only the previous room can supply the next free key."""
    n=c.unlocked
    return 1<=n<len(ROOMS) and processed(c,n)>=target(n)


def suggested(c):
    """Consult the same per-tier route as the economy simulation."""
    _,k=advice(c)
    if k:
        return k
    return 'key' if c.unlocked<len(ROOMS) else None


def memo(c,k):
    """Show the clerk's note for this tool and the current stage of ownership."""
    if c.level(k)>ITEMS[k][3] and k in DATA['later']:
        return DATA['later'][k]
    return DATA['notes'].get(k,ITEMS[k][6])


def _album(room):
    start=sum(PAGES_PER_ROOM[:room-1])
    provinces=BOOK['provinces']
    count=PAGES_PER_ROOM[room-1]
    return f"{provinces[start]} – {provinces[start+count-1]}   /   {count*PER_PAGE} il pulu"


def _wonder(n):
    for i,pair in enumerate(WONDER_PAIRS):
        if n in pair:
            return f"{BOOK['wonders'][i]}   /   {pair[0]:02d} veya {pair[1]:02d}"
    return BOOK['wonders'][-1] if n==len(ROOMS) else ''


def key_rows(c):
    """Explain the current source, exact goal and next room without revealing a draw."""
    n=c.unlocked
    if n>=len(ROOMS):
        return 'Kapı anahtarı',[('Tüm odalar açık',None)]
    done,need=processed(c,n),target(n)
    pct=DATA['percent'][n-1]
    ready=can_buy_key(c)
    action='Anahtarı al' if ready else 'Anahtar kilitli'
    remaining=max(0,need-done)
    work=f"{n:02d}   İşlenen zarf   {_num(done)} / {_num(need)}   (hedef %{pct})"
    if remaining:
        info=f"{n:02d} istiflerinden {_num(remaining)} zarf daha işle."
    else:
        info=f"{n:02d} tamam. Anahtar alınabilir."
    return f'Oda {n+1:02d} anahtarı',[
        (f'{action}   /   Ücretsiz',c.buy_key if ready else None),
        (work,None),(info,None),
        ('Elle veya makineyle işle. Salon zarfları sayılmaz.',None),
        (f"{n+1:02d}   /   {DATA['highlights'][n]}",None),
        (_album(n+1),None),(_wonder(n+1),None),
        ('Önceki odalara her zaman dönebilirsin.',None)]


def key_label(c):
    """Keep the next key and its live work count within the shift menu row."""
    n=c.unlocked
    count,need=processed(c,n),target(n)
    label=f'Oda {n+1:02d} anahtarı  ·  Ücretsiz'
    if count>=need:
        return label
    return f'{label}  ·  {_num(count)}/{_num(need)}'

