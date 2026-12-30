# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does one sale per ordinary letter make the first bag upgrade desirable?
"""Gişe 1 manual sales for design/game-brief.md, Kişisel ekipman · Pul çantası."""
from StampStock import FIRST_WONDER, ORDINARY

CAPACITY = 1
UNIT_PRICE = 1


class Till:
    """Quote the player's current bag without reserving or selling robot output."""

    def __init__(self, bag, stock):
        self._bag = bag
        self._stock = stock
        self._quote = {}
        self._money = 0
        self.capacity=CAPACITY
        self.campaign=None

    def _contents(self):
        # Ordinary and uninspected city stamps have the same price. Protected
        # letters stay with the archive even if one appears in the input bag.
        return {stamp: n for stamp, n in self._bag.items()
                if n > 0 and 0 <= stamp < FIRST_WONDER}

    @property
    def count(self):
        """Current number of sellable stamps."""
        return sum(self._contents().values())

    @property
    def full(self):
        """Whether another manually peeled stamp would exceed capacity."""
        return self.count >= self.capacity

    @property
    def money(self):
        """Funds earned in this session, credited only on confirmation."""
        return self._money

    @property
    def offer(self):
        """Price of the open quote, or zero outside a transaction."""
        if self.campaign and self._quote:
            return self.campaign.trade.quote(self.campaign,self._stamps())
        return sum(self._quote.values()) * UNIT_PRICE

    def _stamps(self):
        return [s for s,count in self._quote.items() for _ in range(count)]

    def begin(self):
        """Open a nonempty quote once, leaving the bag and stock unchanged."""
        if self._quote:
            return False
        self._quote = self._contents()
        return bool(self._quote)

    def cancel(self):
        """Discard a pending offer without changing ownership."""
        self._quote = {}

    def confirm(self):
        """Consume exactly the quoted stamps once. Reject a stale or closed quote."""
        if not self._quote or self._quote != self._contents():
            self.cancel()
            return 0
        payout = self.offer
        if self.campaign:
            self.campaign.trade.sold(self.campaign,self._stamps())
            self.campaign.save_delay=.1
        for stamp in self._quote:
            del self._bag[stamp]
            if stamp >= ORDINARY:
                self._stock.unchecked.discard(stamp)
        self.cancel()
        self._money += payout
        return payout
