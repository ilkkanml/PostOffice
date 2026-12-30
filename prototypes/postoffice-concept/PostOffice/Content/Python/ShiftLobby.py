# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the arcade be a source of letters without adding a fifteenth room?
"""One million ordinary letters. The press, hand, sales and archive keep their own rules."""
from random import Random
from types import SimpleNamespace
import unreal as u
import ShiftLobbyPlan as plan
from ShiftRoute import Run, show


def build(s,tag):
    """Editor only. Build three shared-material primitives per pile, never per letter."""
    rng=Random(21951)
    for i,(x,y,n) in enumerate(plan.CELLS):
        h=plan.height(i,n)
        k='LobbyP%d'%i
        angle=rng.uniform(-2.8,2.8)
        tag(s.box((x,y,h/2),(22,11.2,h),'sheet%d'%rng.randrange(5),(0,angle,0),True),k)
        top=angle+rng.uniform(-3.1,3.1)+rng.choice((0,180))
        tag(s.box((x+.25,y-.16,h+.075),(22,11.2,.15),'sheet3',(0,top,0)),k+'t')
        tag(s.box((x+7.5,y-2.7,h+.19),(3.3,3,.06),'teal',(0,top,0)),k+'s')
    u.log('LOBBY built %d piles, %d letters'%(len(plan.CELLS),plan.TOTAL))


class Lobby(Run):
    """Share Run's printed tops and stock changes. No equipment or robot scheduler."""
    def __init__(self,g):
        self.r,self.side={'n':0},1
        self.mix,self.prints=g.mix,g.stack_prints
        self.stamps,self.stamp_prints=g.stock,g.prints
        self.start=plan.CELLS
        self.data=SimpleNamespace(piles=[list(p) for p in self.start])
        self.visible=True
        self.mirror=self.staged=False
        self.manual=0
        self.remaining=plan.TOTAL
        self.stock=[]
        for i,(_,_,count) in enumerate(self.start):
            group=[g.actors['lobbyp%d'%i+suffix] for suffix in ('','t','s')]
            for part in group[1:]:
                part.set_actor_enable_collision(False)
            self.stock.append((group,[a.get_actor_rotation().yaw for a in group],count))
            self.restock(i,True)

    def position(self,x,y,z):
        return x,y,z

    def height(self,i):
        return plan.height(i,self.data.piles[i][2])

    def find(self,eye,look):
        if self.visible and self.remaining:
            i=plan.target(self.data.piles,eye,look,getattr(self,'reach',1.))
            if i is not None:
                return self,i
        return None

    def restock(self,i,force=False):
        self.remaining+=self.data.piles[i][2]-self.stock[i][2]
        super().restock(i,force)

    def remain(self):
        return self.remaining

    def display(self,value):
        self.visible=value
        for group,_,n in self.stock:
            for j,actor in enumerate(group):
                show(actor,value and n>0,j==0)
