# PROTOTYPE - NOT FOR PRODUCTION
"""Host-owned manual shift, independent of cameras, animations and sockets."""
from copy import deepcopy

from CampaignStore import ITEMS
from CounterTrade import Trade
from EnvelopeMix import Mix
import ShiftLayout as layout
import ShiftLobbyPlan as lobby
from StampStock import Stock

DESK = 5
ROOM = layout.piles(layout.ROOMS[0], 0)
CAPACITY = ITEMS['bag'][4][ITEMS['bag'][3]]
PLAYERS = ('host', 'guest')
SOURCES = {'D': ((0,0,0), DESK)}
for prefix, key, rows in [('L', (0,1), lobby.CELLS), ('R', (1,0), ROOM)]:
    for index, row in enumerate(rows):
        SOURCES[prefix+str(index)] = ((*key,index), row[2])


def depth(data, pile):
    """Sparse counts keep a million lobby envelopes out of the wire format."""
    return data['piles'].get(pile, SOURCES[pile][1])


def top(data, pile, count, mix, stock):
    """A returned envelope can occupy a different depth after a concurrent draw."""
    custom = data['returns'].get(pile, {}).get(str(count))
    if custom:
        return custom
    key = SOURCES[pile][0]
    return mix.face(*key,count), stock.peek(*key,count)


class Ledger:
    """Only the host may apply transactions. A new process recovers all reservations."""
    def __init__(self, saved=None):
        if saved is not None and saved.get('coop') != 1:
            raise ValueError('Ortak vardiya kaydı bu sürümle uyumlu değil')
        self.mix = Mix(saved['mix'] if saved else None)
        self.stock = Stock(seed=saved['stock'] if saved else None)
        self.data = deepcopy(saved) if saved else dict(
            coop=1, rev=0, mix=self.mix.seed, stock=self.stock.seed,
            piles={}, returns={}, hands={}, press=None, phase='idle',
            till=None, bag=[], money=0, sold=0, fraction=0)
        if saved:
            # Return the last draw first so that a simultaneous shutdown preserves order.
            for who in sorted(PLAYERS, key=lambda p:self.data['hands'].get(p,{}).get('id',0), reverse=True):
                self.disconnect(who)

    def snapshot(self):
        """Make an independent JSON-safe checkpoint before acknowledging a change."""
        return deepcopy(self.data)

    def _restore(self, who):
        d = self.data
        item = d['hands'].pop(who)
        pile = item['pile']
        count = depth(d,pile)+1
        d['piles'][pile] = count
        key = SOURCES[pile][0]
        pair = [item['face'],item['stamp']]
        original = [self.mix.face(*key,count),self.stock.peek(*key,count)]
        if pair != original:
            d['returns'].setdefault(pile,{})[str(count)] = pair

    def disconnect(self, who):
        """Release only this player's resources, never refund a peeled envelope."""
        d = self.data
        if who not in d['hands'] and who not in (d['press'],d['till']):
            return False
        if d['till'] == who:
            d['till'] = None
        if who in d['hands']:
            if d['press'] == who and d['phase'] == 'dispatch':
                d['hands'].pop(who)
            else:
                self._restore(who)
        if d['press'] == who:
            d.update(press=None, phase='idle')
        d['rev'] += 1
        return True

    def act(self, who, action, token=0, pile='D'):
        """Apply one validated edge. Clients never provide a price, stamp or new balance."""
        if who not in PLAYERS or type(token) is not int or token < 0 or not isinstance(action,str):
            return False
        d = self.data
        item = d['hands'].get(who)
        if action == 'pick':
            if (item or d['till'] == who or len(d['bag']) >= CAPACITY or
                    not isinstance(pile,str) or pile not in SOURCES or
                    not token or token != depth(d,pile)):
                return False
            face,stamp = top(d,pile,token,self.mix,self.stock)
            returned = d['returns'].get(pile)
            if returned:
                returned.pop(str(token),None)
                if not returned:
                    d['returns'].pop(pile)
            d['piles'][pile] = token-1
            d['hands'][who] = dict(id=d['rev']+1,pile=pile,face=face,stamp=stamp)
        elif action in ('quote','sell','cancel'):
            if item or token != d['sold'] or not d['bag']:
                return False
            if action == 'quote':
                if d['till'] is not None:
                    return False
                d['till'] = who
            elif d['till'] != who:
                return False
            else:
                if action == 'sell':
                    # Match the campaign's uninspected bag and its fractional carry.
                    trade = Trade()
                    trade.data.update(fraction=d['fraction'],sold=d['sold'])
                    amount = trade.quote(None,d['bag'])
                    trade.sold(self,d['bag'])
                    d.update(money=d['money']+amount, bag=[], sold=trade.data['sold'],
                             fraction=trade.data['fraction'])
                d['till'] = None
        elif not item or item['id'] != token:
            return False
        elif action == 'return':
            if d['press'] == who:
                if d['phase'] == 'dispatch':
                    return False
                d.update(press=None,phase='idle')
            self._restore(who)
        elif action == 'tray':
            if d['press'] or len(d['bag']) >= CAPACITY:
                return False
            d.update(press=who,phase='tray')
        elif d['press'] != who:
            return False
        elif action == 'press' and d['phase'] == 'tray':
            d['phase'] = 'press'
        elif action == 'lever' and d['phase'] == 'press':
            d['phase'] = 'lever'
        elif action == 'peel' and d['phase'] == 'lever' and len(d['bag']) < CAPACITY:
            d['bag'].append(item['stamp'])
            d['phase'] = 'dispatch'
        elif action == 'done' and d['phase'] == 'dispatch':
            d.update(press=None,phase='idle')
            d['hands'].pop(who)
        else:
            return False
        d['rev'] += 1
        return True

    def message(self, text):
        """Trade's campaign milestone is advisory. All payments use the shared HUD."""
