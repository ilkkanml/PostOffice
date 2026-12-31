# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a clerk see what a key needs and which upgrade helps next?
"""Shared shop rules and advice. A recommendation never changes a purchase."""
import json
from pathlib import Path
from ArchiveStory import BOOK
from EconomyPlan import advice
from CampaignStore import ITEMS
import PrintLedger as Prints
from ShiftLayout import ROOMS
from StampStock import ORDINARY, PAGES_PER_ROOM, PER_PAGE, WONDER_PAIRS

DATA=json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))
LABELS=DATA['labels']


def _num(n):
    return f'{n:,}'.replace(',','.')


def room_stamps(room):
    """Province originals have a stable, contiguous catalogue range per room."""
    if not 1<=room<=len(PAGES_PER_ROOM):
        raise ValueError('Invalid collection room')
    start=ORDINARY+sum(PAGES_PER_ROOM[:room-1])*PER_PAGE
    return range(start,start+PAGES_PER_ROOM[room-1]*PER_PAGE)


def collection(c,room):
    ids=set(room_stamps(room))
    hung=ids.intersection(c.album)
    lost=(ids & Prints.lost(c))-hung
    return len(hung),len(lost),len(ids)


def can_buy_key(c):
    """Each original must have a mounted print or an irreversible raw sale."""
    if not 1<=c.unlocked<len(ROOMS):
        return False
    hung,lost,total=collection(c,c.unlocked)
    return hung+lost==total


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
    hung,lost,total=collection(c,n)
    pending=len(Prints.discovered(c).intersection(room_stamps(n)))-hung
    remaining=total-hung-lost
    action='Anahtar kilitli' if remaining else 'Anahtarı al'
    if not remaining:
        info=f'{n:02d} tamam. Anahtar alınabilir.'
    elif pending:
        info=f'{pending} baskı bekliyor. Alıp il tablolarına yerleştir.'
    else:
        info=f'{n:02d} numaralı odada {remaining} il pulu kaldı.'
    return f'Oda {n+1:02d} anahtarı',[
        (f'{action}   /   Ücretsiz',None if remaining else c.buy_key),
        (f'Oda {n:02d}   /   İl pulları   {hung+lost}/{total}',None),
        (info,None),
        (f'Tabloda {hung}   /   Kayıp {lost}   /   Kalan {remaining}',None),
        ('Kontrolsüz satılanlar sayılır, albümde boş kalır.',None),
        (f"{n+1:02d}   /   {DATA['highlights'][n]}",None),
        (_album(n+1),None),(_wonder(n+1),None)]


def key_label(c):
    """Keep the previous collection count visible from the shift menu."""
    n=c.unlocked
    hung,lost,total=collection(c,n)
    label=f'Oda {n+1:02d} anahtarı  ·  Ücretsiz'
    if hung+lost==total:
        return label
    return f'{label}  ·  {hung+lost}/{total}'

