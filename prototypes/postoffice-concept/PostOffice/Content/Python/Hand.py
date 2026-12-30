# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""State of a single, top-only stack. Counts change only on a full peel."""

class Hand:
    def __init__(self):
        self.left = 5
        self.progress = 0.
        self.held = False
        self.armed = False
        self.empty = False  # A peeled envelope in the player's hand.

    def step(self, target, pressed, down, cancel, travel, feeder=False):
        if self.empty:
            if pressed and feeder:
                self.empty = False
                return 'feed'
            return
        if not self.held:
            if self.left and target and pressed:
                self.held = True
                return 'lift'
            return
        if cancel:
            self.held = self.armed = False
            self.progress = 0.
            return 'return'
        if not down:
            self.armed = True
        if self.armed and down:
            self.progress = min(1., self.progress + max(0., travel))
            if self.progress >= 1.:
                self.left -= 1
                self.empty = True
                self.held = self.armed = False
                self.progress = 0.
                return 'stamp' if self.left else 'bell'
