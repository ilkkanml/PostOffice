# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the fifth stamp enter the bag before the last envelope is disposed of?
# Date: 2026-12-28
from Hand import Hand
import Shredder
from Route import Courier

def check():
    Shredder.desktop()
    eye = (-147., 0., 167.)
    direction = tuple(x-y for x,y in zip(Shredder.SLOT,eye))
    assert Shredder.hits_machine(eye,direction)
    assert not Shredder.hits_machine(eye,(133.,0.,-76.))
    h=Hand()
    for n in range(5):
        assert h.step(True,True,True,False,0)=='lift'
        assert h.step(True,False,False,False,0) is None
        assert h.step(False,True,True,False,1)==('bell' if n==4 else 'stamp')
        assert h.empty and 5-h.left==n+1
        assert h.step(True,True,True,False,0,False) is None and h.empty
        assert h.step(False,True,True,False,0,True)=='feed' and not h.empty
    print('PASS: desktop target, separate paper, five stamps, final feed')
    for x,y in [(-232,158),(-180,-50),(-270,90)]:
        c=Courier()
        c.start(x,y)
        for tick in range(1600):
            c.step(1/30)
            assert sum(c.counts)+c.load+c.delivered==7
            if c.state=='done':
                break
        assert c.delivered==7 and c.state=='done'
    print('PASS: all loads delivered, three placements')

if __name__ == '__main__':
    check()
