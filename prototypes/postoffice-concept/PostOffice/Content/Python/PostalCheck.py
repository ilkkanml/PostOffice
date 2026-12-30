# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Run with Unreal's bundled Python. No editor or external packages needed."""
from Hand import Hand

def check():
    h = Hand()
    assert not h.step(False, True, True, False, 0.)
    assert not h.held
    assert h.step(True, True, True, False, 0.) == 'lift'
    assert not h.step(True, False, True, False, 1.)
    assert h.progress == 0.
    assert h.step(True, False, False, True, 0.) == 'return'
    # The first letter cannot be fed before peeling, even with the machine targeted.
    assert not h.step(False, True, True, False, 0., feeder=True)
    for remaining in range(4, -1, -1):
        assert h.step(True, True, True, False, 0.) == 'lift'
        assert not h.step(False, False, True, False, 0., feeder=True)
        h.step(False, False, False, False, 0.)
        h.step(False, True, True, False, .45)
        h.step(False, False, False, False, 0.)
        assert h.progress == .45 and h.held and h.left == remaining + 1
        event = h.step(False, True, True, False, .65)
        assert event == ('bell' if remaining == 0 else 'stamp')
        assert h.left == remaining and not h.held and h.empty
        # Finishing a drag, aiming back at the pile or cancelling cannot lose an empty.
        assert not h.step(False, False, True, False, .7, feeder=True)
        assert not h.step(True, True, True, False, 0.)
        assert not h.step(False, False, False, True, 0.)
        assert h.empty and h.left == remaining
        assert h.step(False, True, True, False, 0., feeder=True) == 'feed'
        assert not h.empty and not h.held and h.left == remaining
        assert not h.step(False, True, True, False, 0., feeder=True)
    assert not h.step(True, True, True, False, 1.)
    assert h.left == 0 and not h.held
    from Shredder import hits_machine, cutting_pose
    eye = (-147.,0.,167.)
    # Block both the former desk location and feeding across the room.
    assert not hits_machine(eye, (151.,37.,-51.))
    assert not hits_machine(eye, (155.,158.,-51.))
    near = (-145.,105.,167.)
    assert hits_machine(near,(153.,53.,-51.))
    assert hits_machine(near,(153.,53.,-40.))
    assert hits_machine(near,(145.,45.,-70.))
    assert not hits_machine(near,(145.,45.,-141.))  # Legs are solid but not an intake.
    assert not hits_machine(eye, (133.,0.,-75.))
    assert not hits_machine(eye, (-151.,-37.,51.))
    assert not hits_machine((-300.,37.,110.), (1.,0.,0.))
    # The visible bottom edge never protrudes into the collection bin.
    for fraction in (0.,.1,.6,1.):
        z,length = cutting_pose(fraction)
        assert abs(z - length / 2 - 116.) < .001
        assert 0. <= length <= 19.
    assert cutting_pose(1.)[1] == 0.
    print('PASS: no target, cancel, click guard, partial peel, five manual feeds, one bell, empty stack, aim, feed travel')

if __name__ == '__main__':
    check()
