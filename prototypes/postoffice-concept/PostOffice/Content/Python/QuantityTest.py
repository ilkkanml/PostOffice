# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do physical quantities also survive cancellation, collection and payment?
"""Isolated fixtures for -ShiftTest -QuantityTest only. No access to real player profiles."""
import math,re
import unreal as u
from ShiftGuideTest import _wait,_E,_RIGHT,_until

def check(g):
    cmd=u.SystemLibrary.get_command_line()
    assert '-ShiftTest' in cmd and '-QuantityTest' in cmd
    from Campaign import PATH
    assert PATH.name=='QuantityTest.json'
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    c=g.campaign
    c.book=g.guide.done=True
    c.save_delay=99999
    def shot(tag):
        yield from _wait(7)
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+tag+'.png'
        u.log('VOLUME '+tag+' '+str(g.eye)+' '+str(g.pitch)+' '+str(g.yaw))
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
        yield from _wait(5)
    yield from _wait(22)
    g.place((680,143,-16,85))
    yield from _wait(8)
    d=c.trade.data
    cash=c.money
    for n in (1,5,64,1000):
        d['store']['till']=[n//4+int(i<n%4) for i in range(4)]
        yield from _wait(4)
        yield _E
        yield from _until(g,lambda:g.sale.armed,'tray')
        assert g.sale.ticket['n']==n
        price=g.sale.ticket['total']
        assert len(g.sale.tray.parts)=={1:1,5:5,64:2,1000:8}[n]
        yield from shot('Sale'+str(n))
        yield _RIGHT if n<1000 else _E
        yield from _until(g,lambda:not g.sale.busy,'return')
        if n<1000:
            assert c.money==cash and sum(d['store']['till'])==n
        else:
            assert c.money==cash+price and not g.sale.tray.parts
        yield from _wait(3)
    yield from shot('Clear')
    k='0:0'
    for key in ('heater','separator','mill','case','basket','checker'):
        c.levels[key]=0
    c.apply()
    c.floor._dirty()
    c.save_delay=99999
    yield from _wait(8)
    art=c.floor.art
    rack=art.racks[k]
    def look(at,yaw,h=58):
        a=math.radians(yaw)
        x,y,z=at
        pitch=math.degrees(math.atan2(z-g.eye[2],h))
        g.place((x-h*math.cos(a),y-h*math.sin(a),pitch,yaw))
    u.log('VOLUME rack '+str((rack.centre,rack.yaw))+' inlets '+str([(r['base'],r['angle']) for r in art.hoppers]))
    look(rack.centre,rack.yaw)
    yield from shot('Empty')
    for n in (1,32,64):
        now=rack.last[1]
        assert c.trade.feed(c,[0]*(n-now),k,True,False)
        yield from _wait(2)
        assert rack.last==(1,n,64),rack.last
        yield from shot('Fill'+str(n))
    assert c.trade.feed(c,[1]*83,k,True,False)
    yield from shot('Queue')
    assert rack.last==(3,19,64),rack.last
    d['hand']=[dict(id=b['id'],n=b['n']) for b in c.trade.pickup(k,1)]
    g.place((680,143,-16,85))
    yield from shot('Hand')
    assert 34 in c.hands._visible and rack.last==(2,19,64)
    c.trade.deliver(c,c.trade._carrying(),False)
    d['hand']=[]
    line=c.factory.data['lines'][k]
    assert not line['on']
    for r in art.hoppers:
        if r['origin']!=k:
            continue
        name=r['kind']
        look(r['base'],r['angle'],57 if name=='ready' else 58)
        for n in (1,64,128):
            line[name]=n if name=='waste' else [0]*n
            yield from _wait(4)
            assert r['prior'][0]==n,r['prior']
            if name=='hopper' or n==128:
                yield from shot(name+str(n))
        line[name]=0 if name=='waste' else []
    out=next(a for a in art.drops if a['origin']==k and a['kind']=='warm')
    x,y,yaw=out['port']
    look((x,y,16),yaw+90,68)
    line['warm']=[0]*48
    yield from _until(g,lambda:out['count']==48 and not out['fall'],'basket')
    yield from shot('Basket')
    line['warm']=[]
    c.levels['tray']=2
    c.levels['hand']=5
    c.levels['bag']=6
    c.apply()
    g.place((680,143,-16,85))
    c.factory.data['carry']['warm']=[0]*30
    yield from shot('Carried')
    c.factory.data['carry']['warm']=[]
    g.bag[0]=29
    g.place((680,143,-49,85))
    yield from shot('Pouch')
    g.bag.clear()
    assert not art.warn and art.count<len(art.pool)
    u.log('VOLUME PASS / clear, paid, cancelled, loaded, queue, carried, inlets and bin')
