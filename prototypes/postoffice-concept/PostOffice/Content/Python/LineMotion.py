# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the player follow one delivery from the pile to both outputs?
# Date: 2026-12-28
"""Animate the baked mail actors after Courier.step, including its final delivery."""
import math

from Route import CAPACITY, DROP, SOURCES


GAP = .45
SCAN_END = 1.44
SHRED_END = 2.80


class Line:
    def __init__(self, items, u, put):
        self.u, self.put = u, put
        self.lift = items['PO_LiftPaper']
        self.papers = [items['PO_Stream'+str(i)] for i in range(CAPACITY)]
        self.stamps = [items['PO_Scan'+str(i)] for i in range(CAPACITY)]
        self.layers = {}
        for name, actor in items.items():
            if name.startswith('PO_Stack'):
                source, layer, _ = name[len('PO_Stack'):].split('_', 2)
                self.layers.setdefault((int(source), int(layer)), []).append(actor)
        self.reset()

    def reset(self):
        self.finished = self.scanned = self.delivered = 0
        self.batch = 0
        self.age = 0.
        self.visible = None
        self.lift.set_actor_hidden_in_game(True)
        for actors in self.layers.values():
            for actor in actors:
                actor.set_actor_hidden_in_game(False)
        for paper, stamp in zip(self.papers, self.stamps):
            paper.set_actor_hidden_in_game(True)
            stamp.set_actor_hidden_in_game(True)
            paper.set_actor_scale3d(self.u.Vector(.17, .26, .01))

    def _pickup(self, courier):
        loading = courier.state == 'loading'
        counts = list(courier.counts)
        if loading:
            i = courier.source
            counts[i] -= 1
        if self.visible != (counts, loading):
            self.visible = counts, loading
            for (source, layer), actors in self.layers.items():
                for actor in actors:
                    actor.set_actor_hidden_in_game(layer >= counts[source])
            self.lift.set_actor_hidden_in_game(not loading)
        if loading:
            # Both ends are aligned with the source pedestal and CartArt tray.
            t = courier.elapsed / courier.duration
            x, y = SOURCES[i]
            side = -1 if i % 2 == 0 else 1
            z = 27.5 + counts[i]*3.4
            end = 30.45 + courier.load*2.65
            self.put(self.lift, (x + side*(43.-51.*t), y,
                                 z + (end-z)*t + 31.*math.sin(math.pi*t)),
                     0., (i*4-6)*(1.-t))

    def _mail(self, i, t):
        paper, stamp = self.papers[i], self.stamps[i]
        # The whole delivery lands on the feed tray together. The rollers
        # take one envelope at a time, clearing the tray from the top.
        height = self.batch - i - 1
        if self.age < .36:
            q = self.age / .36
            z = (30.45+height*2.65)*(1.-q) + (46.7+height*1.1)*q
            p = (DROP[0], DROP[1]+8.-48.*q, z+23.*math.sin(math.pi*q))
        elif t < .59:
            q = max(0., (t-.36)/.23)
            above = max(0., min(height, (.36-t)/GAP))
            p = (-220., -176.-24.*q, 46.7+above*1.1)
        else:
            p = None

        if p:
            self.put(paper, p, 0., -90.)
            self.put(stamp, (p[0]+8., p[1]-4., p[2]+.81))
            return

        # The section inside the housing is occluded. The stamp comes out
        # on the left and pauses below the lens while the empty travels right.
        if t < .74:
            paper.set_actor_hidden_in_game(True)
            stamp.set_actor_hidden_in_game(True)
            return
        if t < SCAN_END:
            q = min(1., (t-.74)/.48)
            self.put(stamp, (-252.-49.*q, -216., 72.+2.3*q))
            stamp.set_actor_hidden_in_game(False)
        if t < 2.05:
            q = (t-.74)/1.31
            self.put(paper, (-192.+110.*q, -218., 70.6))
        elif t < 2.44:
            q = (t-2.05)/.39
            self.put(paper, (-82.+32.*q, -218., 70.6+17.9*q+14.*math.sin(math.pi*q)),
                     90.*q, -90.*q)
        else:
            length = 17.*(SHRED_END-t)/(SHRED_END-2.44)
            paper.set_actor_scale3d(self.u.Vector(length/100., .26, .01))
            self.put(paper, (-50., -218., 80.+length/2), 90., -90.)
        paper.set_actor_hidden_in_game(False)

    def step(self, dt, courier):
        """Return only the number shredded on this tick, including after 'done'."""
        self._pickup(courier)
        previous = self.finished
        self.age += dt
        if courier.delivered > self.delivered:
            self.batch = courier.delivered - self.delivered
            self.delivered = courier.delivered
            self.age = 0.
            for i in range(self.batch):
                self.papers[i].set_actor_scale3d(self.u.Vector(.17, .26, .01))
                self.papers[i].set_actor_hidden_in_game(False)
                self.stamps[i].set_actor_hidden_in_game(False)
        for i in range(self.batch):
            number = self.delivered - self.batch + i + 1
            if number <= self.finished:
                continue
            t = self.age - GAP*i
            if t >= SCAN_END and number > self.scanned:
                self.scanned = number
                self.stamps[i].set_actor_hidden_in_game(True)
            if t >= SHRED_END:
                self.finished = number
                self.papers[i].set_actor_hidden_in_game(True)
            else:
                self._mail(i, t)
        return self.finished - previous
