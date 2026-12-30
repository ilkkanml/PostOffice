# PROTOTYPE - NOT FOR PRODUCTION
# Question: Are the physical controls playable before and after belts?
import math
import re
import unreal as u
from ShiftGuideTest import _wait,_until
from MachineStation import HEIGHT,DESK


def check(g):
    cmd=u.SystemLibrary.get_command_line()
    assert '-ShiftTest' in cmd and '-RestoreCampaign' not in cmd
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    c=g.campaign
    k='0:0'
    f,t=c.factory,c.trade
    b=f.data['lines'][k]
    c.save_delay=99999
    yield from _wait(25)
    def act(button):
        yield button,None
        yield from _wait(2)
    def aim(part,x,y,desk=False):
        if desk:
            p=DESK[part]
        else:
            p=c.floor.pose(k,part)
            p=(*p[:2],p[2]+HEIGHT.get(part,0))
        pitch=math.degrees(math.atan2(p[2]-166,math.hypot(p[0]-x,p[1]-y)))
        yaw=math.degrees(math.atan2(p[1]-y,p[0]-x))
        g.place((x,y,pitch,yaw))
        yield from _wait(8)
        result=c.stations.focus(c,f.carry()[0])
        u.log(f'CAMPAIGN target {part} {g.eye} -> {result}')
        assert result==('desk' if desk else k,part),(part,result,g.eye,g.look,p,f.carry())
    def shot(name):
        c.until=0.
        yield from _wait(4)
        if 'RenderOffscreen' in cmd:
            path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+name+'.png'
            u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
            yield from _wait(5)
    g.guide.done=True
    g.guide.cue=None
    c.book=True
    c.credit(500)
    c.go('machine')
    c.cursor=13
    yield from shot('Book')
    yield from act('E')
    assert c.page=='item/heater'
    yield from act('E')
    assert c.level('heater')==0 and c.level('separator')==-1
    c.go(None)
    c.purchase('separator')
    c.purchase('mill')
    yield from aim('heater',210,40)
    yield from shot('Heater')
    yield from act('E')
    assert b['on']
    g.place((460.,-319.,-4.,-90.))
    yield from _wait(8)
    stock=g.lobby.remain()
    yield from act('E')
    yield from _until(g,lambda:g.press.released,'real envelope')
    assert c.hands.count(c)==1 and g.lobby.remain()==stock-1
    actual=g.stamp
    yield from aim('heater',210,40)
    yield from act('X')
    assert not g.order and b['hopper']==[actual]
    # Keep the real copy behind the known first stamp in this isolated fixture.
    b['hopper'][:0]=[1,0,3]
    yield from _until(g,lambda:len(b['warm'])>=1,'heat')
    yield from aim('warm',216,-60)
    yield from shot('Floor')
    c.purchase('basket')
    yield from aim('warm',216,-60)
    yield from shot('Basket')
    yield from act('E')
    assert f.carry()==('warm',1) and not g.order
    yield from act('RightMouseButton')
    assert f.carry()==('',0) and b['warm'][0]==1
    yield from act('E')
    yield from aim('separator',455,-160)
    yield from shot('Pickup')
    yield from act('E')
    assert f.carry()==('',0)
    yield from _until(g,lambda:b['paper']==1,'separate')
    yield from aim('waste',455,-99)
    yield from act('E')
    assert f.carry()==('paper',1)
    yield from aim('mill',455,-40)
    yield from shot('Mill')
    yield from act('E')
    yield from _until(g,lambda:not b['waste'],'shred')
    assert not f.carry()[1]
    yield from aim('separator',455,-160)
    yield from act('E')
    assert g.bag[1]==1 and not t.pending(k)
    c.purchase('checker')
    c.purchase('sorter')
    yield from aim('checker',490,122,True)
    yield from shot('Checker')
    yield from act('E')
    yield from _until(g,lambda:t.data['waiting'],'inspect')
    yield from aim('sorter',454,124,True)
    yield from act('E')
    assert t.data['started'] and t._pool('desk')[1]==1
    yield from act('Right')
    yield from act('E')
    assert t._selection('desk')[1]==1
    yield from shot('Sort')
    yield from act('X')
    assert t.pending('desk')==1
    yield from act('O')
    assert t.data['hand'] and not c.page
    g.place((680,143,-16,85))
    yield from _wait(6)
    before=c.money
    yield from act('E')
    yield from _until(g,lambda:g.sale.armed,'counter')
    yield from act('E')
    yield from _until(g,lambda:not g.sale.busy,'paid')
    assert c.money==before+1 and not t.data['hand']
    c.purchase('case')
    g.bag.update([3])
    yield from aim('case',119,-215)
    yield from act('E')
    assert t.pending(k)==1 and not g.bag
    yield from shot('Cassette')
    yield from act('E')
    assert t.data['hand'] and not t.pending(k)
    yield from aim('checker',425,-270)
    yield from act('E')
    yield from _until(g,lambda:t.data['waiting'],'case inspection')
    assert not t.data['hand'] and not t.data['transit']
    yield from act('E')
    assert t._pool(k)[3]==1
    yield from act('M')
    assert b['raw']
    yield from act('M')
    assert not b['raw']
    yield from act('Y')
    yield from act('X')
    assert t._carrying()[0]['plain'][3]==1 and not t.origins()
    yield from act('R')
    assert t.data['parked'][k]['n']==1
    yield from act('R')
    yield from aim('case',119,-215)
    yield from act('E')
    assert t.origins()==[k] and not t.data['hand']
    c.purchase('belt')
    b['hopper']=[1]*8
    yield from aim('heater',170,63)
    yield from shot('Line')
    yield from _until(g,lambda:b['done']>1,'belt',limit=12.)
    assert b['paper']==0 and b['warm']==[0,3,actual]
    assert t.pending(k)>=2
    # No belt on an independent line. Exhaust the full basket, empty and resume.
    other='1:0'
    c.levels['belt']=-1
    g.travel(1)
    yield from _wait(8)
    assert g.active==1
    b2=f.data['lines'][other]
    b2.update(on=True,hopper=[3],warm=[2]*48)
    f._work(other,1,b2,c.lanes[other],2.)
    assert b2['hopper']==[3] and len(b2['warm'])==48
    x,y,z=c.floor.pose(other,'warm')
    g.place((x-85,y,-58,0.))
    yield from _wait(5)
    assert f.take(other,'warm')
    f._work(other,1,b2,c.lanes[other],2.)
    assert b2['hopper']==[3]
    x,y,z=c.floor.pose(other,'separator')
    g.place((x-100,y,-35,0.))
    yield from _wait(6)
    assert f.give(other)
    f._work(other,1,b2,c.lanes[other],2.)
    assert not b2['hopper'] and len(b2['warm'])==48 and b2['warm'][-1]==3
    u.log('CAMPAIGN StationTest passed: all physical actions, checked sale, partial cassette and retained outputs')


