# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which card groups consume the campaign's surface-cache budget?
"""Run only with -Campaign -ShiftTest -SurfaceAudit=Name -RenderOffscreen."""
from collections import defaultdict,Counter
import math
import re
import time
import unreal as u
import ShiftLayout as L

CMD=u.SystemLibrary.get_command_line()
ID=re.search(r'-SurfaceAudit=(\w+)',CMD)[1]
POSE=(289.43545,-379.65707,-15.1256,-34.825)
VIEWS={'Window':POSE,'Hall':L.START_POSE,'Desk':(458,139,-24,90),
       'Door':(1470,-435,-5,-74),'Cross':(1420,0,-2,0),
       'Stacks':(127,-18,-25,-130),'Gate':(1910,91,-3,0),'Room':L.waypoint(L.ROOMS[0],90),
       'Aisle':(5450,91,0,0),'Turn':(8340,91,-4,-90),'End':L.waypoint(L.ROOMS[-1],82)}

def wait(n):
    for _ in range(n):
        yield None

def group(g):
    sets=defaultdict(list)
    names=Counter()
    for actor in u.GameplayStatics.get_all_actors_of_class(g.w,u.StaticMeshActor):
        comp=actor.static_mesh_component
        mesh=comp.static_mesh
        if not mesh or not comp.get_editor_property('affect_dynamic_indirect_lighting'):
            continue
        tags=[str(t).lower() for t in actor.tags]
        key=tags[1] if len(tags)>1 and tags[0]=='shiftprop' else ''
        name=mesh.get_name()
        part=re.fullmatch(r'(lobby|l\d+_[01]_)p\d+([ts]?)',key)
        if part:
            cat=('hall' if part[1]=='lobby' else 'room')+{'t':'Face','s':'Stamp','':'Body'}[part[2]]
        elif key.startswith('cp_'):
            cat='pool'
        elif key:
            cat='otherProps'
        elif name.startswith('SM_voussoir'):
            cat='arch'
        else:
            origin,extent=actor.get_actor_bounds(False)
            dims=sorted([extent.x,extent.y,extent.z])
            cat='large' if dims[-1]>280 else 'trim' if dims[0]<5 else 'medium'
            if '-StudyStructure' in CMD:
                if cat!='large':
                    continue
                mat=comp.get_material(0)
                material=mat.get_name() if mat else 'none'
                if dims[-1]>2700:
                    cat='longDecor' if dims[1]<50 else 'longPanel'
                elif origin.x<2165 and -620<origin.y<420:
                    cat='hallSkin' if dims[0]<11 else 'hallShell'
                else:
                    cat='baySkin' if dims[0]<9 else 'bayShell'
                if dims[-1]>2700:
                    u.log('STRUCT %s %s %s %s %s'%(cat,name,material,origin,extent))
        names[cat+'_'+name.split('_')[min(1,name.count('_'))]]+=1
        sets[cat].append(comp)
    u.log('SURF groups '+str({k:len(v) for k,v in sets.items()}))
    u.log('SURF assets '+str(names.most_common(40)))
    return sets

def survey(g):
    assert '-ShiftTest' in CMD and '-RestoreCampaign' not in CMD
    def cmd(s):
        u.SystemLibrary.execute_console_command(g.w,s)
    def stats(label):
        u.log('SURF point '+label)
        cmd('r.LumenScene.DumpStats 1')
        yield from wait(5)
    def capture(label):
        path=u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())+'Screenshots/Lum'+ID+label+'.png'
        cmd('Shot ShowUI -nosuffix filename='+path)
        yield from wait(8)
    def reset():
        cmd('r.LumenScene.SurfaceCache.Reset 1')
        yield from wait(180)
    c=g.campaign
    g.pc.set_ignore_look_input(True)
    g.pc.set_ignore_move_input(True)
    c.save_delay=99999
    g.guide.done=True
    c.book=True
    g.place(VIEWS['Door'] if '-StudyStructure' in CMD else POSE)
    yield from wait(30)
    opts={k:u.SystemLibrary.get_console_variable_float_value(k) for k in
          ('t.MaxFPS','r.VSync','r.ScreenPercentage','r.Lumen.HardwareRayTracing','r.LumenScene.SurfaceCache.AtlasSize','r.LumenScene.SurfaceCache.CardMaxTexelDensity')}
    u.log('SURF config '+str(g.pc.get_viewport_size())+' '+str(opts))
    if '-StudyGroups' in CMD or '-StudyStructure' in CMD:
        sets=group(g)
        yield from reset()
        yield from stats('stock')
        yield from capture('Window')
        cmd('r.LumenScene.SurfaceCache.AtlasSize 6144')
        yield from reset()
        yield from stats('full')
        for name,parts in sorted(sets.items()):
            for comp in parts:
                comp.set_affect_dynamic_indirect_lighting(False)
            yield from reset()
            yield from stats(name)
            for comp in parts:
                comp.set_affect_dynamic_indirect_lighting(True)
            yield from wait(4)
        yield from reset()
        yield from stats('restored')
    else:
        views=VIEWS
        if '-WideAtlas' in CMD:
            cmd('r.LumenScene.SurfaceCache.AtlasSize 6144')
        if '-SurveyRoute' in CMD:
            views={'X%dY%d'%(x,y):(x,y,-2,0) for y in (91,-370)
                   for x in (450,950,1400,1650,1800,1900,2000,2100,2300,2600,3200,4400,6100,8150)}
            views.update({'Room' if i==0 else 'Room%d'%(i+1):L.waypoint(room,120)
                          for i,room in enumerate(L.ROOMS)})
        if '-RepeatHall' in CMD:
            import SurfaceBudget
            parts=list(SurfaceBudget.trims(g.w))
            assert len(parts)==24
            views={mode+str(i):L.START_POSE for i,mode in enumerate('ABBA'+'BAAB')}
            views.update(PeakOld=(1900,-370,-2,0),PeakNew=(1900,-370,-2,0),Return=(450,-370,-2,0))
        for name,pose in views.items():
            if '-RepeatHall' in CMD:
                for comp in parts:
                    comp.set_affect_dynamic_indirect_lighting(name.startswith('A') or name=='PeakOld')
            if name=='Room':
                c.unlocked=14
                c.apply()
                c.save_delay=99999
            g.place(pose)
            yield from wait(90 if '-SurveyRoute' in CMD else 190)
            yield from stats(name)
            if '-Gallery' in CMD or name.startswith('Peak'):
                yield from capture(name)
            if (('-Measure' in CMD and name in ('Window','Hall','Room')) or
                    ('-RepeatHall' in CMD and name[0] in 'AB')):
                yield from wait(20)
                times=[time.perf_counter()]
                while times[-1]-times[0]<(5 if '-RepeatHall' in CMD else 8):
                    yield None
                    times.append(time.perf_counter())
                ms=sorted((b-a)*1000 for a,b in zip(times,times[1:]))
                u.log('SURF perf %s %.2f fps %.3f ms p95'%(name,1000*len(ms)/sum(ms),ms[math.ceil(len(ms)*.95)-1]))
    u.log('SURF finished '+ID)

