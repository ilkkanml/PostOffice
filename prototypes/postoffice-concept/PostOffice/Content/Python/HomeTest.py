# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can all N actions be reached without scrolling, including the conditional key?
import re
import unreal as u
from ShiftGuideTest import _wait

def check(g):
    """Exercise actual campaign callbacks in the isolated test profile."""
    cmd=u.SystemLibrary.get_command_line()
    assert '-ShiftTest' in cmd and '-RestoreCampaign' not in cmd
    run=re.search(r'-QuietId=(\w+)',cmd)[1]
    c=g.campaign
    c.save_delay=99999
    yield from _wait(25)
    w,h=g.pc.get_viewport_size()
    k=min(w/1600.,h/900.)
    def act(button,point=None):
        yield (button,point)
        yield None
    def click(x,y):
        yield from act('LeftMouseButton',(x*k,h/2+(y-450)*k))
    def shot(name):
        yield from _wait(4)
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Quiet'+run+name+'.png'
        u.SystemLibrary.execute_console_command(g.w,'Shot ShowUI -nosuffix filename='+path)
        yield from _wait(4)
    yield from act('N')
    home=g.shift_home
    assert c.page=='home' and len(c.home_entries())==4
    assert not c.hud.live and home.signature
    g.guide.done=True
    yield None
    assert len(c.home_entries())==5
    yield from shot('Guide')
    c.book=True
    c.credit(5-c.money)
    yield None
    assert len(c.home_entries())==10
    yield from click(1123,520)
    yield from act('MouseScrollDown')
    assert c.page=='home' and c.cursor==0 and not g.order
    yield from shot('Key')
    def verify_back(i,page):
        assert c.page==page and not home.signature,(c.page,page)
        yield from act('RightMouseButton')
        assert c.page=='home' and home.signature and not c.hud.live and c.cursor==i,(page,c.cursor)
    yield from click(318,325)
    yield from verify_back(1,'key')
    assert c.money==5 and c.unlocked==1
    for _ in range(5):
        yield from act('Down')
    assert c.cursor==6
    yield from shot('Story')
    yield from act('E')
    yield from verify_back(6,'story')
    yield from act('N')
    assert not c.page and not home.signature
    c.unlocked=14
    c.apply()
    yield from act('N')
    assert len(c.home_entries())==9 and c.cursor==0
    yield from shot('Home')
    for i,page in enumerate(('book','orders','depot','plant','floor','story','album')):
        yield from click(262,275+i*58.5)
        yield from verify_back(i,page)
    yield from click(442,775)
    yield from verify_back(8,'pause')
    yield from click(175,775)
    assert c.page=='home' and c.cursor==7 and c.notice=='Vardiya kaydedildi'
    yield from shot('Save')
    yield from click(558,80)
    assert not c.page and not home.signature and not g.pc.get_editor_property('show_mouse_cursor')
    yield from act('N')
    yield from act('RightMouseButton')
    assert not c.page and c.money==5 and not g.order
    u.log('QUIET N root passed: 4/5/9/10 actions, all submenus and focus, save, pause, close')

