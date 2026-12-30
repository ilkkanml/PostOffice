# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can players take and peel five stamps by hand?
# Date: 2026-12-28
"""Build the isolated PostOffice practice map through Unreal Editor's asset tools."""
import unreal as u
import math
from random import Random

V, R = u.Vector, u.Rotator
tools = u.AssetToolsHelpers.get_asset_tools()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
map_path = '/Game/Postal/SortingRoom'
trial='PostTrial' in u.SystemLibrary.get_command_line()
if trial:
    map_path+='Trial'
palette = {}
meshes = {name: u.load_asset('/Engine/BasicShapes/' + src)
          for name, src in [('box','Cube'),('cylinder','Cylinder'),('sphere','Sphere')]}
colors = {}
rng = Random(41023)

def linear(hex_color):
    rgb = [int(hex_color[i:i+2],16) / 255.0 for i in (1,3,5)]
    return u.LinearColor(*[pow(c,2.2) for c in rgb],1)

def paint(code):
    if code in palette:
        return palette[code]
    name='MI_Paper_'+code[1:]
    folder='/Game/Postal/Inks'
    if assets.does_asset_exist(folder+'/'+name):
        inst = u.load_asset(folder+'/'+name)
        palette[code]=inst
        return inst
    inst=tools.create_asset(name,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    parent=u.load_asset('/Engine/BasicShapes/BasicShapeMaterial')
    edit.set_material_instance_parent(inst,parent)
    edit.set_material_instance_vector_parameter_value(inst,'Color',linear(code))
    edit.update_material_instance(inst)
    assets.save_loaded_asset(inst)
    palette[code]=inst
    return inst

def make(cls,name,pos,rot):
    obj=actors.spawn_actor_from_class(cls,V(*pos),rot)
    obj.set_actor_label(name)
    if name.startswith('PO_'):
        obj.set_editor_property('tags',['PostProp',name])
        obj.root_component.set_mobility(u.ComponentMobility.MOVABLE)
    return obj

def shape(name,kind,pos,size,color,yaw=0,solid=False):
    rot=yaw if isinstance(yaw,R) else R(yaw=yaw)
    a=make(u.StaticMeshActor,name,pos,rot)
    c=a.static_mesh_component
    c.set_static_mesh(meshes[kind])
    c.set_material(0,paint(color))
    c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS if solid else u.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(V(*(d/100.0 for d in size)))
    return a

def label(name,text,pos,height,color,yaw=180):
    if trial and name=='Branch':
        text='01'
    a=make(u.TextRenderActor,name,pos,yaw if isinstance(yaw,R) else R(yaw=yaw))
    c=a.get_component_by_class(u.TextRenderComponent)
    c.set_text(text)
    c.set_world_size(height)
    c.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
    c.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
    c.set_text_render_color(u.Color(*[int(color[i:i+2],16) for i in (1,3,5)],255))
    return a

def light(name,xyz,watts,color,reach,source):
    a=make(u.PointLight,name,xyz,R())
    c=a.get_component_by_class(u.PointLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units',u.LightUnits.CANDELAS)
    c.set_intensity(watts)
    c.set_attenuation_radius(reach)
    c.set_light_color(linear(color))
    c.set_editor_property('source_radius',source)

def begin():
    global world
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:
        raise RuntimeError('New map failed')
    # Fail early if a required asset, class or key is unavailable.
    make(u.PlayerStart,'Start',(-134,0,100),R())
    shape('SortingPad','box',(-12,0,86.4),(58,92,0.8),'#183D39')
    # Signage belongs to the room layout.
    light('DeskLight',(-52,10,263),245 if trial else 430,'#FFE5BD',605,32)
    k=u.Key()
    k.import_text('LeftMouseButton')
    u.log('POSTBUILD: key '+str(k)+' '+str(u.InputLibrary.key_get_display_name(k)))
    u.log('POSTBUILD: world '+str(world))

def finish():
    if not u.EditorLoadingAndSavingUtils.save_map(world,map_path):
        raise RuntimeError('Map save failed')
    u.log('POSTBUILD: saved '+map_path)

def tabletop():
    import PostalRoom
    import Shredder, ShredderModel
    PostalRoom.build(shape,label)
    if trial:
        Shredder.desktop()
    # Keep both a clear approach in front and a straight feed lane behind the rollers.
    def station(name,kind,pos,size,color,yaw=0,solid=False):
        if trial and pos[2]<85 and not name.startswith('PO_'):
            return
        rotation = yaw if isinstance(yaw,R) else R(yaw=yaw)
        rot = R(pitch=rotation.pitch,yaw=rotation.yaw+Shredder.HEADING,roll=rotation.roll)
        return shape(name,kind,Shredder.world_at(*pos),size,color,rot,solid)
    ShredderModel.build(station,label,R)
    Shredder.parts(station,R)
    # A single blocking hull keeps the pawn out of the leg bracing and the rollers.
    if not trial:
        hull=station('MillBounds','box',(4,37,58),(45,56,116),'#154744',solid=True)
        hull.set_actor_hidden_in_game(True)
        hull.static_mesh_component.set_visibility(False)
    else:
        import TrialArt
        TrialArt.build(shape,label,make,light,u)
    paint('#60EDAF')
    light('WindowLight',(-65,-280,197),350 if trial else 640,'#C0E6FF',640,64)
    light('CabinetLight',(95,102,228),240,'#FFE3BA',455,30)
    light('Fill',(-233,96,197),145 if trial else 240,'#FFE7DA',620,60)
    shape('MatHem','box',(-12,0,86.87),(56,90,.13),'#CAA16B')
    shape('MatField','box',(-12,0,86.98),(55,89,.15),'#226158')
    for i in range(5):
        shade=['#E6BB85','#FAE1AB','#DFC192','#FFF1D4','#F9DFB4'][i]
        yaw=[-6,4,2,-4,0][i]
        shape('PO_Mail'+str(i),'box',(-14,-.35*(i%2),87.58+i*1.03),(19,32,1),shade,yaw)
    for side,count in [(-1,14),(1,10)]:
        y=-67 if side<0 else 80
        for i in range(count):
            shape('Bundle','box',(1+rng.uniform(-.55,.55),y+rng.uniform(-1,1),86.55+1.1*i),(19,29,1.08),
                  rng.choice(['#F6ECD1','#DAB57D','#F6DBAB','#C19B71','#EFCFB1']),rng.uniform(-5,5))
        h=1.1*count
        shape('Ribbon','box',(1,y,86+h*.5),(21,2.45,h+.6),'#A0392B')
        shape('Crossband','box',(1,y,86.4+h*.5),(2.35,32,h+.25),'#AF4C38')
    for i in range(3):
        shape('Box','box',(30,74,91+i*10),(22,39,9.7),'#B58156')
        shape('BoxLid','box',(30,74,95+i*10),(23,40,2.1),'#794331')
        shape('BoxID','box',(18.95,74,90+i*10),(.2,12,4),'#F6E6C9')
        if not trial:
            shape('DeskPen','cylinder',(-25,30+i*3,87.75),(1.35,1.35,18-i),'#832F26' if i==1 else '#E7AC50',R(pitch=90,yaw=-12+i*4))
    for z,r,h,col in [(87,12,2,'#5A4236'),(88.4,10,1,'#D6953E'),(104,1.7,31,'#C5883D'),(120,3,4,'#BC7936')]:
        shape('Lamp','cylinder',(28,-63,z),(r,r,h),col)
    shape('LampShade','sphere',(23,-63,124),(17,29,13),'#115948')
    shape('LampLip','box',(23,-63,120),(17,28,1.2),'#D9AC60')
    light('ReadingLight',(19,-61,114),46,'#FFCC80',112,6)
    for j,(z,w,h,col) in enumerate([(88,15,1.8,'#522B18'),(89,14,1,'#F5BD60'),(89.7,13,.75,'#432518'),
                                 (90.2,12,.6,'#CF893A'),(96.2,1,2,'#8C5328'),(97.1,4,.9,'#FCD07F')]):
        shape('PO_Bell'+str(j),'cylinder',(-14,0,z),(w,w,h),col)
    shape('PO_BellDome','sphere',(-14,0,90),(12,12,11.2),'#E6A23F')
    def ink(name,x,y,sx,sy,code,lift=.575):
        shape('PO_Ink'+name,'box',(-14+x,y,91.7+lift),(sx,sy,.07),code)
    for i in range(10):
        for j in (-1,1):
            ink('Edge%d_%d'%(i,j),8.15*j,-13.9+i*3.08,.52,1.95,'#BC493B' if i%2 else '#204A64')
    for i,width in enumerate([10,14,12,7.5]):
        ink('Text'+str(i),-1.15-1.34*i,-9+width/2,.28,width,'#63594B')
    for i,width in enumerate([6,4.8]):
        ink('From'+str(i),5.94-i*1.07,-13.3+width/2,.32,width,'#934335')
    for i in range(12):
        x=6.75-.45*i
        ink('Peel%02d_border'%i,x,10.6,.456,5.15 if i%2==0 else 4.81,'#FFFAE4',.596)
        if i in (0,11):
            continue
        ink('Peel%02d_field'%i,x,10.6,.458,4.34,'#B63228',.682)
        if 1<=i<=6:
            width=[.85,1.52,1.86,1.86,1.52,.85][i-1]
            ink('Peel%02d_sun'%i,x,10.8,.459,width,'#FBC34F',.77)
        if i in (8,9):
            ink('Peel%02d_line'%i,x,10.6,.452,3.12 if i==8 else 1.8,'#FFF0C9',.77)
    ink('Peel00_lip',6.9,10.6,.3,4.8,'#FCD97B',.78)
    shape('PO_Focus','sphere',(-220,0,165),(.29,.29,.29),'#FFF1CD')

if 'PostSoundOnly' not in u.SystemLibrary.get_command_line():
    begin()
    tabletop()
    finish()

if not trial:
    import PaperSounds
    PaperSounds.bake()
