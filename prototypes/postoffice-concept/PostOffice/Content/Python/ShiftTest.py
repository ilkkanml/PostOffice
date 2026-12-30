# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a player walk the full sorting archive and watch its first delivery?
# Date: 2026-12-29
"""In-engine camera and swept capsule checks for the explicit -ShiftTest run."""
import math
import unreal as u
import ShiftLayout as L


def _pose(n, depth=72, pitch=-6, offset=0):
    x, y, _, yaw = L.waypoint(L.ROOMS[n-1], depth)
    return x, y, pitch, yaw+offset


VIEWS = (
    ('Hall', L.START_POSE), ('Desk', (451, 131, -18, 79)),
    ('01', _pose(1, 75, -9)), ('06', _pose(6, 83, -6, 5)),
    ('07', _pose(7, 70, 0, 7)), ('08', _pose(8, 74, -5)),
    ('11', _pose(11, 70, -6, -7)), ('14', _pose(14)),
    ('14Open', _pose(14)), ('Corridor', (2286, 65, 0, 10))
)


def _move(game, p, sweep):
    game.pawn.set_actor_location(u.Vector(p[0], p[1], 100.), sweep, True)
    loc = game.pawn.get_actor_location()
    return math.hypot(loc.x-p[0], loc.y-p[1])


def _both(game, path, title):
    misses = []
    for i, route in enumerate((path, path[::-1])):
        _move(game, route[0], False)
        for j, dest in enumerate(route[1:]):
            miss = _move(game, dest, True)
            if miss > 1.:
                misses.append((i, j, dest[:2], round(miss)))
                _move(game, dest, False)
    u.log('SHIFT sweep %s clear=%s misses=%s' % (title, not misses, misses))
    return not misses


def _path(r, staged=False):
    mid, depth = r['w']/2, r['d']
    aisle = mid if r['lanes']==2 else (90.5 if r['mode']<0 else 585.5)
    rear = min(r['back']/2, 120)
    local = [(mid, depth-100)]
    if staged:
        local += [(177, depth-100), (177, 850), (mid, 850)]
    elif aisle != mid:
        local.append((aisle, depth-100))
    local.append((aisle, rear))
    if aisle != mid:
        local.append((mid, rear))
    return [L.entry(r)[:2]] + [L.world(r, x, y)[:2] for x, y in local]


def _validate(game):
    # Walk from the arcade, around the full U, then right through the final portal.
    a, b = L.AXES
    corridor = [(0, a), (L.TURN, a), (L.TURN, b), L.entry(L.ROOMS[-1])[:2]]
    connected = _both(game, corridor, 'hall_corridors')
    clear, blocked = 0, 0
    for r in L.ROOMS:
        path = _path(r)
        clear += _both(game, path, 'room%02d' % r['n'])
        _move(game, path[-1], False)
        stop = _move(game, L.world(r, r['w']/2, -220), True)
        if stop > 180:
            blocked += 1
        else:
            u.log_error('SHIFT rear wall failed %02d' % r['n'])
    u.log('SHIFT archive connected=%s both_ways=%s/14 rear_blocked=%s/14' %
          (connected, clear, blocked))
    game.place(_pose(14))
    game.preview(True)
    game.travel(1)
    run = game.runs[1][0]
    lane = run.data
    def stock():
        return sum(p[2] for p in lane.piles)+lane.load+lane.delivered
    before, first = stock(), lane.delivered
    run.enabled = True
    run.advance(25., True)
    ok = lane.delivered>first and lane.processed>0 and before==stock()
    u.log('SHIFT line01 delivery=%s delivered=%d processed=%d conservation=%s' %
          (ok, lane.delivered, lane.processed, before==stock()))
    if clear!=14 or blocked!=14 or not connected or not ok:
        u.log_error('SHIFT validation failed')


def _shot(game,name):
    if '-StudioRecord' in u.SystemLibrary.get_command_line():
        name='Studio_'+name
    dest=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/'+name+'.png'
    u.SystemLibrary.execute_console_command(game.w,'HighResShot 1280x720 filename='+dest)


def _drag(game,amount,button='LeftMouseButton'):
    game.control(.04,set(),{button},(0.,amount*23.))


def _release(game):
    game.control(.04,set(),set())


def _operate_press(game):
    """Walk the reserved letter through tray, focus, heat and automatic lift."""
    assert game.press.phase=='carry' and game.order and not game.peeled
    saved=(game.order,game.face,game.stamp,game.stamps)
    game.place((470,156,-27,90))
    # These substeps run within one test frame, before the camera manager refreshes.
    game.eye=(470.,156.,165.)
    game.pitch,game.yaw=-27.,90.
    for _ in range(9):
        _release(game)
    for button,phase,steps in (('LeftMouseButton','tray',11),
                               ('E','lever',28),
                               ('LeftMouseButton','peel',61)):
        game.control(.04,{button},{button})
        for _ in range(steps):
            _release(game)
        assert game.press.phase==phase,(phase,game.press.phase)
        assert saved==(game.order,game.face,game.stamp,game.stamps)
        assert not game.drag and not game.peeled and not game.timer
    assert game.lift==1.


def _finish_auto(game,protected=False):
    """Tick without player input until the letter is shredded or archived."""
    total=game.stamps
    shredding=game.timer>0
    for _ in range(50):
        if game.order is None and not game.flying:
            break
        _release(game)
        if game.flying:
            game.fly(.04)
        shredding=shredding or game.timer>0
        assert game.stamps==total,'automatic feed awarded a second stamp'
    assert shredding!=protected,('unexpected shredder state',protected,shredding)
    assert game.order is None and not game.flying and not game.peeled and not game.timer


def _sell_one(game):
    """Check the one-slot barrier, then free it through the real transaction API."""
    till=game.till
    total,balance,bag=game.stamps,till.money,dict(game.bag)
    assert till.full and till.count==sum(bag.values())==1 and not till.offer
    assert balance+1==total and game.order is None
    if game.intro:
        # All five starter letters are ordinary. Neither input may reserve the
        # next one before the player chooses to sell the previous stamp.
        count=game.intro
        top=game.stock.peek(0,0,0,count)
        game.take((None,count-1))
        assert game.order is None and game.intro==count
        for key in ('E','LeftMouseButton'):
            game.control(.04,{key},{key})
            _release(game)
            assert game.order is None and game.intro==count
        assert game.stock.peek(0,0,0,count)==top and game.press.phase=='idle'
        assert game.bag==bag and till.money==balance and not till.offer
    opened=till.begin()
    assert opened and till.offer==1 and till.money==balance and game.bag==bag
    paid=till.confirm()
    assert paid==1 and till.money==balance+1 and game.stamps==total
    assert not till.offer and not till.full and not till.count and not sum(game.bag.values())


def _begin(game):
    lane,i=game.find()
    key=(0,0,0,game.intro) if lane is None else (lane.r['n'],lane.side,i,lane.data.piles[i][2])
    stamp=game.stock.peek(*key)
    expected=(game.mix.face(0,0,0,game.intro) if lane is None else
              game.mix.face(lane.r['n'],lane.side,i,lane.data.piles[i][2]))
    game.control(.04,{'E'},{'E'})
    assert game.order and not game.peeled
    assert expected==game.face
    assert stamp==game.stamp
    _drag(game,1.,'E')
    assert game.drag==0.,'pickup press peeled the stamp'
    _operate_press(game)
    for key in ('E','LeftMouseButton'):
        for _ in range(130):
            _drag(game,0.,key)
        assert game.drag==0. and not game.peeled,'holding a still button peeled the stamp'
        _release(game)


def _face_stack(game,run):
    i=next(j for j in range(4,len(run.stock)) if run.available(j))
    _,y=run.locate(i)
    x0,y0,_=run.position(109,y,0)
    x1,y1,_=run.position(42.5,y,0)
    game.place((x0,y0,-22,math.degrees(math.atan2(y1-y0,x1-x0))))


def _manual(game,n,f):
    # Exercise the real hit test, reservation and control path in the dark rooms too.
    if f==0:
        if not n:
            game.place((470,156,-27,90))
        else:
            _face_stack(game,game.runs[n][-1])
    if f==4:
        _shot(game,'StackFace%02d'%n)
    if f==6:
        target=game.find()
        assert target and (target[0] is game.runs[n][-1] if n else target==(None,4)),(n,target)
        _begin(game)
    if f==19:
        assert game.lift==1.
        if not n:
            _shot(game,'ShiftPeelStart')
    if f==22:
        _drag(game,.5)
        _release(game)
    if f==29:
        assert math.isclose(game.drag,.5) and not game.peeled
        _shot(game,'ShiftPeel%02d'%n)
    if f==32:
        _drag(game,.4,'E')
        _release(game)
    if f==38:
        assert math.isclose(game.drag,.9) and not game.peeled
        if not n:
            _shot(game,'ShiftPeelTip')
    if f==41:
        lane,i=game.order
        count=lane.data.piles[i][2] if lane else game.intro
        game.control(.04,{'RightMouseButton'},{'RightMouseButton'})
        assert game.order is None and game.stamps==0 and not game.flying
        assert (lane.data.piles[i][2] if lane else game.intro)==count+1
        key=(0,0,0) if lane is None else (lane.r['n'],lane.side,i)
        assert game.mix.face(*key,count+1)==game.face
        assert game.stock.peek(*key,count+1)==game.stamp
        u.log('SHIFT peel %02d still/drag/pause/regrip/return OK'%n)


def _room_finish(game,n,f):
    run=game.runs[n][-1]
    if f==0:
        for line in game.runs[n]:
            line.enabled=False
        _face_stack(game,run)
    if f==5:
        before=run.remain()
        _begin(game)
        assert game.order[0] is run and run.remain()==before-1
        _drag(game,.64)
        _release(game)
        _drag(game,.4,'E')
        assert game.flying and game.peeled and not game.timer
        _finish_auto(game)
        assert run.manual==1 and game.order is None and game.stamps==(2 if n==1 else 3)
        _sell_one(game)
        u.log('SHIFT peel %02d one stamp, one empty via automatic desk shredder OK'%n)


def tick(game):
    """Place, settle, capture, and validate before terminating only this test session."""
    if game.frames < 36:
        return
    at=game.frames-36
    if '-StampTest' in u.SystemLibrary.get_command_line():
        import StampTest
        StampTest.tick(game,at)
        return
    if at<3*44:
        _manual(game,(0,1,14)[at//44],at%44)
        return
    i, f = divmod(at-3*44, 16)
    if i < len(VIEWS):
        name, pose = VIEWS[i]
        if f == 0:
            if name == '14Open':
                if not _both(game, _path(L.ROOMS[-1], True), 'room14_staged'):
                    u.log_error('SHIFT staged route failed')
                game.place(pose)
                game.preview(False)
            else:
                game.place(pose)
                if name == '14':
                    game.preview(True)
        if f == 12:
            dest = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())
            dest += 'Screenshots/Shift'+name+'.png'
            u.SystemLibrary.execute_console_command(game.w,'HighResShot 1440x810 filename='+dest)
            u.log('SHIFT capture '+name)
    elif i == len(VIEWS) and f == 2:
        _validate(game)
    elif i == len(VIEWS) and f == 4:
        game.place((470,156,-27,90))
    elif i == len(VIEWS) and f == 9:
        target=game.find()
        assert target==(None,4),target
        _begin(game)
        _drag(game,.48)
        _release(game)
    elif i == len(VIEWS)+1 and f == 3:
        dest = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/ShiftHand.png'
        u.SystemLibrary.execute_console_command(game.w,'HighResShot 1440x810 filename='+dest)
    elif i == len(VIEWS)+1 and f == 6:
        _drag(game,.53)
        assert game.peeled and game.flying and game.stamps==1
        _drag(game,.5)
        assert not game.timer and game.stamps==1
        _release(game)
        assert game.flying
    elif i == len(VIEWS)+1 and f == 9:
        assert game.flying and game.peeled and game.stamps==1
        # The first border strip is centred horizontally on the stamp.
        tip=game.ink[0][0].get_actor_location()
        yaw=math.radians(game.yaw)
        side=(tip.y-game.eye[1])*math.cos(yaw)-(tip.x-game.eye[0])*math.sin(yaw)
        assert side>9.,'stamp should move right towards the counter'
        u.log('SHIFT peel counter right=%.3f count=%d'%(side,game.stamps))
        _shot(game,'ShiftPeelFlight')
    elif i == len(VIEWS)+1 and f == 11:
        _shot(game,'ShiftPeelTarget')
    elif i == len(VIEWS)+1 and f == 12:
        _finish_auto(game)
        assert game.stamps==1 and game.order is None
        _sell_one(game)
        u.log('SHIFT desk take/return/tray/press/peel/auto-shred OK')
        game.travel(1)
        game.runs[1][0].enabled=False
        game.runs[1][0].advance(1.,True)
        game.place((*L.world(L.ROOMS[0],480,740)[:2],-19,103))
    elif i == len(VIEWS)+2 and f == 3:
        dest = u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/ShiftRobot.png'
        u.SystemLibrary.execute_console_command(game.w,'HighResShot 1440x810 filename='+dest)
    elif i == len(VIEWS)+2 and f == 6:
        game.travel(14)
    elif i == len(VIEWS)+2 and f == 11:
        for a in game.runs[14]:
            a.enabled=True
        game.simulate(12.,*L.entry(L.ROOMS[13])[:2])
        u.log('SHIFT staged trip remaining=%d state=%s'%(game.cross.remaining,game.runs[14][1].data.state))
    elif i==len(VIEWS)+3 and f==1:
        left,right=game.runs[14]
        assert game.cross.remaining<32160
        game.simulate(9500.,*L.entry(L.ROOMS[13])[:2])
        assert not left.staged and not game.cross.active
        assert game.cross.remaining==0
        assert sum(a.remain()+a.data.load+a.data.delivered for a in (left,right))==185000
        assert sum(bool(a.queue) for a in game.lines())==18
        u.log('SHIFT 14 cleared front, no losses, second line installed, 18 queue pockets')
        game.control(.02,{'P'},set())
        assert not any(a.spare for a in game.lines())
        game.control(.02,{'P'},set())
        game.control(.02,{'G'},set())
        assert not game.furnished
        for r in L.ROOMS:
            assert _both(game,_path(r),'room%02d_empty'%r['n'])
        assert _both(game,_path(L.ROOMS[-1],True),'room14_empty_machine')
        game.control(.02,{'G'},set())
        assert game.furnished
        u.log('SHIFT spare and empty toggles OK')
    elif i in (len(VIEWS)+4,len(VIEWS)+5):
        _room_finish(game,1 if i==len(VIEWS)+4 else 14,f)
    elif i==len(VIEWS)+6 and f==1:
        game.place((470,156,-27,90))
        game.sampled={game.mix.face(0,0,0,5)}
    elif len(VIEWS)+7<=i<=len(VIEWS)+10:
        if f==0:
            _begin(game)
            game.sampled.add(game.face)
        if f==9:
            assert game.lift==1.
            _shot(game,'EnvelopeFace%d'%game.face)
        if f==12:
            _drag(game,1.)
            assert game.peeled and game.flying
            _finish_auto(game)
            _sell_one(game)
            if game.intro==2:
                assert game.sampled=={0,1,2}
    elif i>len(VIEWS)+10:
        assert game.stamps==7 and game.intro==0 and game.order is None
        assert not game.till.count and game.till.money==7
        u.log('SHIFT one-slot bag blocked extra pickups, 7 manual sales paid once each')
        u.log('SHIFT mixed 3 prints, 5 desk and 2 room envelopes processed OK')
        u.SystemLibrary.execute_console_command(game.w,'Quit')
