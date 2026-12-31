# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can three early upgrades be learned from one real two-letter sale?
"""Campaign-only tutorial. Observe the existing hand, press and payment events."""
import math
from typing import NamedTuple

from CampaignStore import ITEMS, CATALOG, CHAPTERS

LESSONS=('bag','hand','grab')
TOTAL=8+len(LESSONS)
DRAWER=(688.,191.,110.)


def facing(g,target,minimum=.62):
    delta=tuple(t-a for t,a in zip(target,g.eye))
    return sum(v*d for v,d in zip(g.look,delta))>minimum*math.hypot(*delta)


def pair_available(aimed):
    return bool(aimed and aimed[0] is not None and aimed[0].data.piles[aimed[1]][2]>=2)


class Cue(NamedTuple):
    step:int
    title:str
    detail:str
    target:str=''


def missing(c):
    return next((k for k in LESSONS if c.levels[k]==ITEMS[k][3]),None)


def restored(c,state):
    # No active press or pending quote can be saved. Resume the two safe pauses.
    if state is None:
        return 'ready'
    if 'lesson' not in state:
        return 'done' if c.unlocked>1 or not missing(c) else 'ready'
    phase=state['lesson']
    if phase=='done':
        return phase
    count=sum(c.g.bag.values())
    if phase=='parked' and count==1 and c.hands.desk:
        return phase
    if phase=='sell' and count>=2:
        return phase
    return 'ready'


def stage(c):
    # The first payment still unlocks the drawer independently of the notebook.
    if c.run!=1 or not c.g.guide.done or c.lesson=='done':
        return 0
    if not c.book:
        return 7
    key=missing(c)
    return 8+LESSONS.index(key) if key else TOTAL


def recommended(c):
    step=stage(c)
    return LESSONS[step-8] if 8<=step<TOTAL else None


def picked(c):
    """Called only on the first edge, before any additional hand pickups."""
    g=c.g
    if (getattr(c,'lesson',None)=='ready' and stage(c)==TOTAL and g.order[0] is g.lobby
            and c.hands.extra and not c.hands.desk and not g.bag):
        c.lesson='first'


def presented(c):
    if getattr(c,'lesson',None)=='parked':
        c.lesson='second'


def update(c):
    """A return, factory unload, inspected bag or split sale abandons this pair."""
    phase=c.lesson
    if phase in ('ready','done'):
        return
    g=c.g
    count=sum(g.bag.values())
    if phase in ('first','second'):
        if g.peeled:
            if phase=='first' and count==1 and c.hands.desk:
                c.lesson='parked'
            elif phase=='second' and count==2:
                c.lesson='sell'
            else:
                c.lesson='ready'
        elif not g.order:
            c.lesson='ready'
    elif phase=='parked':
        if count!=1 or not c.hands.desk or (g.order and not g.peeled):
            c.lesson='ready'
    elif phase=='sell' and count<2:
        c.lesson='ready'


def paid(c,ticket):
    # Only a confirmed Gişe 1 ticket counts. Equal motifs share a Counter key.
    if getattr(c,'lesson',None)=='sell' and sum(ticket['bag'].values())>=2:
        c.lesson='done'
        c.save_delay=.1
        c.message('Öğretici tamamlandı  ·  İki pulu birlikte sattın.')


def _practice(c):
    g=c.g
    if c.page:
        return None
    if g.order:
        if g.peeled:
            return None
        if c.lesson=='ready':
            if g.press.phase=='carry':
                return Cue(TOTAL,'Önce elini boşalt','Sağ tıkla geri koy veya Gişe 2’de işle.','tray')
            return None
        title=f'İki pulu ayır  ·  {sum(g.bag.values())}/2'
        if g.press.phase=='carry':
            return Cue(TOTAL,title,'İki zarfı Gişe 2’deki tepsiye birlikte bırak.','tray')
        if g.press.phase in ('place','tray'):
            return Cue(TOTAL,title,'E ile prese geç. Zarfları sırayla ısıt.','press')
        return Cue(TOTAL,title,'Her zarfı ısıtıp pulunu sürükleyerek ayır.')
    if c.lesson=='sell':
        return Cue(TOTAL,'İki pul hazır  ·  2/2','Gişe 1’de ikisini birlikte sat. Teklifi onayla.','till')
    if c.lesson=='parked':
        return Cue(TOTAL,'İki pulu ayır  ·  1/2','Gişe 2’de tepsiye bakıp E ile ikinci zarfı al.','tray')
    if g.bag:
        return Cue(TOTAL,'Çantada yer aç','Önce elindeki pulları Gişe 1’de sat.','till')
    if c.hands.desk:
        return Cue(TOTAL,'Önce tepsiyi boşalt','E ile bekleyen zarfı prese al.','tray')
    detail='Salondaki istiften E ile tek seferde iki zarf al.'
    if g.intro and c.at_desk():
        detail='Bu deste tek tek alınır. Salondaki istiften iki zarfı birlikte al.'
    return Cue(TOTAL,'Tek çekişte iki zarf',detail,'lobby')


def _earn(c,step,key,price):
    g=c.g
    gap=price-c.money
    n=sum(g.bag.values())
    title=f'{ITEMS[key][1]}  ·  {gap} P eksik'
    if c.page:
        return Cue(step,title,'Tab ile kapat. Gişe 1’de pul satarak para kazan.')
    if n and (n>=gap or n>=ITEMS['bag'][4][c.levels['bag']]):
        return Cue(step,title,'Gişe 1’de çantandaki pulları sat.','till')
    if c.hands.desk:
        return Cue(step,title,'Tepsideki zarfı E ile al ve pulunu ayır.','tray')
    if key=='grab' and not n and gap>=2:
        return Cue(step,title,'Salon istifinden iki zarfı sırayla al. Gişe 2’ye götür.','lobby')
    target='desk' if g.intro else 'lobby'
    source='Gişe 2’deki desteden' if g.intro else 'Salon istifinden'
    if n:
        return Cue(step,title,source+' bir zarf daha al. İki pulu birlikte sat.',target)
    return Cue(step,title,source+' bir zarf al ve pulunu ayır.',target)


def _purchase(c,step,key):
    page=c.page
    name,_,_,values,costs=ITEMS[key][1:6]
    price=costs[0]
    if c.money<price:
        return _earn(c,step,key,price)
    title=f'{name}  ·  {price} P'
    if not page:
        return Cue(step,title,'Tab ile vardiyayı aç ve “Memurun not defteri”ni seç.')
    if page=='home':
        return Cue(step,title,'Memurun not defterini aç.','book')
    gear=key=='bag'
    chapter='gear' if gear else 'skill'
    if page=='book':
        label='Fiziksel ekipmanlar' if gear else 'Kişisel beceriler'
        return Cue(step,title,f'“{label}” bölümünü aç.','contents' if gear else 'skills')
    if page=='item/'+key:
        effect={'bag':'Çantanda {} pul taşı.', 'hand':'Elinde {} zarf taşı.',
                'grab':'Tek çekişte {} zarf al.'}[key]
        return Cue(step,title,'“Satın al” düğmesine bas. '+effect.format(values[1]),'buy')
    offset=CHAPTERS[int(gear)]
    index=CATALOG.index(key)-offset
    if page==chapter and c.cursor==index:
        return Cue(step,title,'“İncele” düğmesini seç.','inspect')
    if page.startswith('item/'):
        pos=CATALOG.index(page[5:])-offset
        same=0<=pos<CHAPTERS[int(gear)+1]-offset
    else:
        same=page==chapter
        pos=c.cursor
    if same:
        if pos>=5:
            return Cue(step,title,'Sol okla ilk sayfaya dön.','prev')
        return Cue(step,title,f'Soldaki listeden “{name}” satırını seç.',key)
    label='Ekipmanlar' if gear else 'Beceriler'
    return Cue(step,title,f'“{label}” sekmesini aç.',chapter)


def cue(c):
    step=stage(c)
    if not step:
        return None
    g,page=c.g,c.page
    if g.flying or g.sale.busy:
        return None
    if step==TOTAL:
        return _practice(c)
    if g.order:
        if (step==10 and ITEMS['grab'][5][0]-c.money>=2 and g.press.phase=='carry'
                and g.order[0] is g.lobby and not g.bag and not c.hands.desk):
            if c.hands.extra:
                return Cue(step,'İki zarfı birlikte taşı','İkisini Gişe 2’deki tepsiye bırak.','tray')
            if g.lobby.find(g.eye,g.look):
                return Cue(step,'Eldeki zarf  ·  1/2','E’yi bırakıp yeniden bas. İkinci zarfı al.','second')
            if not c.at_desk():
                return Cue(step,'Eldeki zarf  ·  1/2','Salon istifinden bir zarf daha alabilirsin.','lobby')
        return None
    if step==7:
        if page not in (None,'home'):
            return None
        if not c.at_till():
            return Cue(7,'Gişe 1’e dön','Memurun not defteri gişenin çekmecesinde.','till')
        if not facing(g,DRAWER):
            return Cue(7,'Gişe 1  ·  Memurun not defteri',
                       ('Tab ile kapat. ' if page else '')+'Kasanın altındaki açık çekmeceye bak.','faceDrawer')
        if page=='home':
            return Cue(7,'Memurun not defterini al','“Çekmeceden not defterini al” satırını seç.','book')
        if g.bag:
            return Cue(7,'Memurun not defterini al','Tab ile vardiyayı aç ve çekmeceden defteri al.')
        return Cue(7,'Gişe 1  ·  Memurun not defteri','E / Sol tık  ·  Çekmeceden defteri al.','drawer')

    if page and page not in ('home','book','skill','gear','machine') and not page.startswith('item/'):
        return None
    return _purchase(c,step,LESSONS[step-8])

