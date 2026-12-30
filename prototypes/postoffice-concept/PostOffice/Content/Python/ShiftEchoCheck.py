# PROTOTYPE - NOT FOR PRODUCTION
# Question: Will the reflection stay behind when the player leaves?
# Date: 2026-12-29
"""Headless tests of room-local inputs, including walking out and returning."""
from ShiftLookingGlass import Reflection
from ShiftEcho import Visit

def check_glass():
    r=Reflection()
    for _ in range(15):
        r.step(.05,950,180,160,0,1,0,False)
    assert not r.pose
    for _ in range(15):
        r.step(.05,950,175,160,0,-1,0,False)
    assert r.pose and not r.held
    original=r.pose
    r.step(.05,963,149,165,.12,-.94,.2,True)
    assert r.pose!=original and not r.held
    for i in range(1,12):
        r.step(.05,963-i,149+i*6,165,0,-1,0,True)
    assert r.held
    left=r.pose
    r.leave()
    r.step(.05,911,100,154,.5,-.83,-.3,False)
    assert r.pose==left
    s=Reflection()
    for _ in range(12):
        s.step(.05,1015,125,164,1,0,0,False)
    for j in range(60):
        s.step(.05,1015,125+j*2,164,1,0,0,False)
    assert s.held and s.pose[0]!=left[0]

def check_visit():
    v=Visit()
    def stay(n,x,y,dx,dy,allowed=True,dz=0):
        return [v.step(n,.05,x,y,dx,dy,dz,allowed) for _ in range(30)].count(True)
    for n in (1,8,3,5,7,11,14):
        assert not stay(n,400,400,0,-1)
    assert not stay(2,572,604,1,0)
    assert stay(2,572,604,-1,0)==1
    assert not stay(2,572,604,-1,0)
    assert not stay(4,454,970,.94,-.33,False)
    assert stay(4,454,970,.94,-.33)==1
    assert not stay(6,540,945,0,-1)
    for i in range(17):
        assert not v.step(6,.05,540,944-6*i,0,-1,-.2,True)
    assert stay(6,540,848,0,-1,True,-.3)==1
    for n,x,y in ((9,579,215),(10,456,210),(12,574,220),(13,574,540)):
        assert not stay(n,x,y,0,1)
        assert stay(n,x,y,0,-1)==1
        assert not stay(n,x,y,0,-1)

if __name__=='__main__':
    check_glass()
    check_visit()
    print('ECHO tracking, still portrait, door exits, proximity, turn and extra step OK')
