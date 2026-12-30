# PROTOTYPE - NOT FOR PRODUCTION
# Question: Which postal architecture conveys an empty night shift at walking speed?
# Date: 2026-12-29
"""Produce a separate three-hall comparison map. Run only via the editor."""
import math
import unreal as u
import NightMaterials as finish
import NightArcade, NightAnnex, NightDepot, NightCounter

V,R=u.Vector,u.Rotator
A=u.get_editor_subsystem(u.EditorActorSubsystem)
world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
if not world:
    raise RuntimeError('New map failed')
mats={k:u.load_asset(finish.ROOT+'/MI_'+k) for k in finish.SWATCH}
if not all(mats.values()):
    raise RuntimeError('Generate NightMaterials before building')
meshes=[u.load_asset('/Engine/BasicShapes/'+m) for m in ['Cube','Cylinder']]
studio=None
if '-WorkshopKit' in u.SystemLibrary.get_command_line():
    from WorkshopBake import Workshop
    studio=Workshop(mats)
def spawn(cls,pos,rotation=(0,0,0)):
    return A.spawn_actor_from_class(cls,V(*pos),R(pitch=rotation[0],yaw=rotation[1],roll=rotation[2]))

class Hall:
    kit=studio
    scope=None
    def __init__(self,origin,yaw=0):
        self.x,self.y=origin
        self.yaw=yaw
        self.sn,self.cs=math.sin(math.radians(yaw)),math.cos(math.radians(yaw))
    def xyz(self,p):
        x,y,z=p
        return self.x+x*self.cs-y*self.sn,self.y+y*self.cs+x*self.sn,z
    def shape(self,kind,p,size,m,rot,solid):
        a=spawn(u.StaticMeshActor,self.xyz(p),(rot[0],rot[1]+self.yaw,rot[2]))
        c=a.static_mesh_component
        model=None
        if studio and self.scope is not None:
            model=studio.profile(self.scope,kind,p,size,m,rot,solid)
        c.set_static_mesh(model or meshes[kind])
        c.set_material(0,mats[m])
        c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS if solid else u.CollisionEnabled.NO_COLLISION)
        if m in ('bulb','tube') or min(size)<.5:
            c.set_cast_shadow(False)
        a.set_actor_scale3d(V(*(d*.01 for d in size)))
        return a
    def box(self,p,size,m,rot=(0,0,0),solid=False):
        return self.shape(0,p,size,m,rot,solid)
    def cyl(self,p,d,h,m,rot=(0,0,0),solid=False):
        return self.shape(1,p,(d,d,h),m,rot,solid)
    def text(self,p,string,height,yaw,code):
        actor=spawn(u.TextRenderActor,self.xyz(p),(0,yaw+self.yaw,0))
        t=actor.get_component_by_class(u.TextRenderComponent)
        t.set_text(string)
        t.set_world_size(height)
        t.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
        t.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
        t.set_text_render_color(u.Color(*[int(code[i:i+2],16) for i in (1,3,5)],255))
        return actor
    def light(self,p,code,cd,radius,source=12,shadow=True):
        actor=spawn(u.PointLight,self.xyz(p))
        t=actor.get_component_by_class(u.PointLightComponent)
        t.set_mobility(u.ComponentMobility.MOVABLE)
        t.set_editor_property('intensity_units',u.LightUnits.CANDELAS)
        t.set_attenuation_radius(radius)
        t.set_intensity(cd)
        t.set_source_radius(source)
        t.set_light_color(finish.color(code))
        t.set_cast_shadows(shadow)
        t.set_indirect_lighting_intensity(.67)
    def counter(self,x,y,yaw,width):
        origin=self.xyz((x,y,0))
        counter=Hall(origin[:2],self.yaw+yaw)
        counter.scope=self.scope
        NightCounter.build(counter,width)

spawn(u.PlayerStart,(0,0,103))
pp=spawn(u.PostProcessVolume,(0,0,125))
pp.set_editor_property('unbound',True)
settings=pp.get_editor_property('settings')
for name,value in [('auto_exposure_min_brightness',2.75),('auto_exposure_max_brightness',2.75),
                   ('auto_exposure_bias',0.),('motion_blur_amount',0.),('vignette_intensity',.49),
                   ('bloom_intensity',.31),('film_grain_intensity',.08)]:
    settings.set_editor_property('override_'+name,True)
    settings.set_editor_property(name,value)
pp.set_editor_property('settings',settings)
fog=spawn(u.ExponentialHeightFog,(0,0,44)).get_component_by_class(u.ExponentialHeightFogComponent)
fog.set_fog_density(.014)
fog.set_fog_height_falloff(.21)
fog.set_fog_inscattering_color(u.LinearColor(.019,.031,.05,1.))
fog.set_volumetric_fog(True)
if 'PostShift' in u.SystemLibrary.get_command_line():
    import ShiftBuild, ShiftLayout
    target=ShiftLayout.MAP
    hall=Hall((0,0))
    hall.scope='hall'
    NightArcade.build(hall,through=True,shift=True)
    hall.scope=None
    ShiftBuild.build(hall,Hall,mats)
    if '-NightShift' in u.SystemLibrary.get_command_line():
        import ShiftHauntArt, ShiftNightLights, ShiftNightFoley
        target += 'Night'
        for r in ShiftLayout.ROOMS:
            local_hall=Hall(ShiftLayout.world(r,0,0)[:2],180 if r['side']==1 else 0)
            ShiftHauntArt.build(local_hall,r,ShiftBuild.tag)
        ShiftNightLights.build(spawn,ShiftBuild.tag)
        ShiftNightFoley.build()
        u.log('NIGHT flashlight, foley and archive events ready')
        if '-RoomEchoes' in u.SystemLibrary.get_command_line():
            import ShiftEchoArt, ShiftLookingGlass, ShiftEchoFoley
            target+='Echo'
            for r in ShiftLayout.ROOMS:
                local_hall=Hall(ShiftLayout.world(r,0,0)[:2],180 if r['side']==1 else 0)
                ShiftEchoArt.build(local_hall,r,ShiftBuild.tag)
                if r['n']==7:
                    ShiftLookingGlass.build(local_hall,ShiftBuild.tag)
            ShiftEchoFoley.build()
            u.log('ECHO additional ten rooms built')
            if '-LobbyMail' in u.SystemLibrary.get_command_line():
                import ShiftLobby
                ShiftLobby.build(hall,ShiftBuild.tag)
                target+='Lobby'
elif 'ArchiveWalk' in u.SystemLibrary.get_command_line():
    import NightArchive
    target='ArchiveHall'
    hall=Hall((0,0))
    NightArcade.build(hall,through=True)
    NightArchive.build(hall)
else:
    target='NightHalls'
    for i,hall in enumerate([NightArcade,NightAnnex,NightDepot]):
        hall.build(Hall((0,6400*i)))
        u.log('NIGHT built '+hall.__name__)
if studio:
    assert target=='ArchiveShiftTillNightEchoLobby'
    studio.verify()
    target+='Studio'
if not u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Night/'+target):
    raise RuntimeError('Save failed')
u.log('NIGHT saved '+target)
