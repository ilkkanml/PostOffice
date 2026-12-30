# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the first sale teach the clerk how to buy a real upgrade?
"""Campaign-only continuation. Existing save data also describes interrupted lessons."""
from typing import NamedTuple

from CampaignStore import ITEMS

TOTAL=8
KEYS=tuple(ITEMS)
GEAR=KEYS[KEYS.index('bag'):KEYS.index('press')]
PRICE=ITEMS['bag'][5][0]
CAPACITY=ITEMS['bag'][4][1]


class Cue(NamedTuple):
    step:int
    title:str
    detail:str
    target:str=''


def stage(c):
    # guide.done unlocks the drawer after payment. Keep that gate independent
    # of the lesson so old saves and the free Studio still work.
    if c.run!=1 or not c.g.guide.done:
        return 0
    if not c.book:
        return 7
    if any(c.panels) or any(c.levels[k]>item[3] for k,item in ITEMS.items()):
        return 0
    return TOTAL


def cue(c):
    step=stage(c)
    if not step:
        return None
    g,page=c.g,c.page
    if g.order or g.flying or g.sale.busy:
        return None
    if step==7:
        if page not in (None,'home'):
            return None
        if not c.at_till():
            return Cue(7,'Gişe 1’e dön','Memurun not defteri gişenin çekmecesinde.','till')
        if page=='home':
            return Cue(7,'Memurun not defterini al','“Çekmeceden not defterini al” satırını seç.','book')
        if g.bag:
            return Cue(7,'Memurun not defterini al','Tab ile vardiyayı aç ve çekmeceden defteri al.')
        return Cue(7,'Gişe 1  ·  Memurun not defteri','E / Sol tık  ·  Çekmeceden defteri al.','drawer')

    if page and page not in ('home','book','skill','gear','machine') and not page.startswith('item/'):
        return None
    title='İlk geliştirmeyi satın al'
    if c.money<PRICE:
        return Cue(TOTAL,title,('Tab ile kapat. ' if page else '')+
                   f'Pul çantası için Gişe 1’de {PRICE-c.money} P daha kazan.')
    if not page:
        return Cue(TOTAL,title,'Tab ile vardiyayı aç ve “Memurun not defteri”ni seç.')
    if page=='home':
        return Cue(TOTAL,title,'Memurun not defterini aç.','book')
    if page=='book':
        return Cue(TOTAL,title,'Pul çantası için “Fiziksel ekipmanlar” bölümünü aç.','contents')
    if page=='item/bag':
        return Cue(TOTAL,title,f'“Satın al” düğmesiyle {PRICE} P öde. Çantana {CAPACITY} pul sığacak.','buy')
    if page=='gear' and c.cursor==0:
        return Cue(TOTAL,title,f'Pul çantası için “İncele”yi seç. Ücreti {PRICE} P.','inspect')
    if page=='gear' or page.startswith('item/') and page[5:] in GEAR:
        return Cue(TOTAL,title,'Soldaki listeden “Pul çantası”nı seç.','bag')
    return Cue(TOTAL,title,'Pul çantası için “Ekipmanlar” sekmesini aç.','gear')

