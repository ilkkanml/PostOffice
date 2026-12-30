# PROTOTYPE - NOT FOR PRODUCTION
# Question: How much mail is left in each receiving tray?
"""Presentation only. Local offsets and dimensions in centimetres."""
from functools import lru_cache
from CampaignStore import CONFIG
from FloorPlan import point

# service_ports.Heater rollers, line_kit._sorter brass tray and _mill feed bed.
# Leave clearance below the cutter disks whose lowest point is at Z=90.
# machine, stock, local centre XY, base Z, rotation, maximum exposed height
TRAYS=(('heater','hopper',-36.,0.,83.22,0.,13.),
       ('separator','ready',-74.,0.,46.27,0.,16.),
       ('mill','waste',0.,-39.,82.10,90.,6.8))


@lru_cache(maxsize=6)
def mesh(name):
    """Return a stock-independent, single-section paper asset."""
    import unreal as u
    folder='Quantities' if name in ('Letters','Spent','Stamps') else 'PostalRobots'
    path='/Game/Night/'+folder+'/SM_'+name
    asset=u.load_asset(path)
    if not asset:
        raise RuntimeError('Missing paper mesh '+path)
    return asset


def build(art,c,origin,frame,plan,owned):
    """Reserve one non-solid pooled mesh for each installed inlet in view."""
    from ShiftRoute import show
    records=[]
    if getattr(c,'factory',None) is None:
        return records
    for unit,kind,dx,dy,z,angle,maximum in TRAYS:
        if unit not in owned:
            continue
        actor=art._actor()
        if actor is None:
            break
        show(actor,False)
        pose=plan['units'][unit]
        if kind=='ready' and not frame.n:
            # The lobby line is fed from the side. The normal low receiving
            # shelf faces directly into the mail stacks here.
            dx,dy,z,angle=-47.,60.,93.16,-90.
        records.append(dict(actor=actor,origin=origin,unit=unit,kind=kind,
                            base=frame.world(*point(pose,dx,dy),z),
                            angle=frame.angle(pose[2]+angle),maximum=maximum,
                            prior=None,shape=None))
    return records


def update(record,c):
    """Display committed stock only after the robot finishes its delivery."""
    kind=record['kind']
    origin=record['origin']
    plant=c.factory
    stock=plant.data['lines'][origin][kind]
    count=stock if kind=='waste' else len(stock)
    if count and kind=='hopper':
        for motion in plant.handling.values():
            if motion.key==origin and motion.event and not motion.event[-1]:
                count=max(0,count-motion.event[2])
    tier=c.level(record['unit'])
    state=count,tier
    if record['prior']==state:
        return
    record['prior']=state
    import unreal as u
    from ShiftRoute import show,put
    actor=record['actor']
    if not count or tier<0:
        show(actor,False)
        return
    x,y,z=record['base']
    if count==1:
        name='SpentLetter' if kind=='waste' else 'WarmLetter'
        scale=(1.,1.,1.)
    else:
        name='Spent' if kind=='waste' else 'Letters'
        limit=CONFIG['line']['hopper'][tier]
        h=.33+(record['maximum']-.33)*min(1.,(count-2)/(limit-2))
        z+=h*.5
        scale=(11.2/13.,22./21.,h)
    if record['shape']!=name:
        component=actor.static_mesh_component
        model=mesh(name)
        component.set_static_mesh(model)
        component.set_material(0,model.get_material(0))
        record['shape']=name
    actor.set_actor_scale3d(u.Vector(*scale))
    put(actor,(x,y,z),record['angle'])
    show(actor,True)
