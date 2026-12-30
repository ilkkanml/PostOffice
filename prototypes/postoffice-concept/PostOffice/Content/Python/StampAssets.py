# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can 416 stamp prints share a single material on the existing peel rig?
# Date: 2026-12-29
"""Editor-only print importer. No level or movement changes."""
from pathlib import Path
import unreal as u

DEST = '/Game/Night/Stamps'
SOURCE = Path(__file__).resolve().parents[2] / 'SourceArt' / 'Stamps'
E, A = u.MaterialEditingLibrary, u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()

CODE = r'''
float2 pieceUV = float2((XY.y - 10.6 + (TexUV.y - .5)*WH.y)/5.15 + .5,
                        (4.275 - XY.x + (.5 - TexUV.x)*WH.x)/5.406 + .5);
float2 q = saturate(lerp(TexUV, pieceUV, Hand));
float2 tile = float2(fmod(Cell,8.),floor(Cell/8.));
float2 dx = ddx(q*256.);
float2 dy = ddy(q*256.);
// Keep lettering crisp on the narrow moving strips. Distant stacks still use mips.
float footprint = .5*log2(max(1.,max(dot(dx,dx),dot(dy,dy))));
float lod = clamp(footprint-lerp(.25,.6,Hand),0.,lerp(5.,1.,Hand));
float pad = max(1.5, .51*exp2(ceil(lod))) / 256.;
float2 p = (tile + clamp(q,pad,1.-pad)) * .125;
float3 c = Texture2DSampleLevel(Atlas,AtlasSampler,p,lod).rgb;
float2 edge = min(q-float2(.080,.164),float2(.920,.827)-q);
float foil = saturate(Holo)*smoothstep(.0,.012,min(edge.x,edge.y));
float viewAngle = 1.-saturate(dot(normalize(EyeDir.xyz),normalize(NormWS.xyz)));
float drift = Clock*.72 + viewAngle*5.1;
float diag = dot(q,float2(.81,.44));
float3 hue = .52+.48*cos(6.2831853*(diag*1.61+.18*drift+float3(.04,.73,.39)));
float wave = diag-.62-.52*sin(drift);
float gloss = exp(-wave*wave*108.);
float3 shine = hue*(.12+.38*gloss) + float3(.13,.105,.065)*gloss;
c += foil*shine*(.35+.65*sqrt(saturate(c)));
// The cube's transformed local Z is the front of each moving paper strip.
float facing = dot(normalize(NormWS.xyz), normalize(FaceAxis.xyz));
float3 stock = float3(.73,.598,.408) * (.92+.08*saturate(-facing));
c = lerp(stock, c, smoothstep(.18,.65,facing));
return c*lerp(1.48,3.2,Hand);
'''


def page(i):
    """Import exactly one numbered PNG into its stable runtime path."""
    name = 'T_Page%d' % i
    key = DEST + '/' + name
    if not A.does_asset_exist(key) or 'ReimportPrints' in u.SystemLibrary.get_command_line():
        src = SOURCE / ('Page%d.png' % i)
        if not src.is_file():
            raise FileNotFoundError(str(src))
        task = u.AssetImportTask()
        task.automated = True
        task.save = True
        task.replace_existing = True
        task.filename = str(src)
        task.destination_path = DEST
        task.destination_name = name
        TOOLS.import_asset_tasks([task])
        u.log('PRINT import ' + str(list(task.imported_object_paths)))
    tex = u.load_asset(key)
    if not isinstance(tex,u.Texture2D):
        raise RuntimeError('Missing texture ' + key)
    # UE cannot infer the atlas subregion used by each custom-sampled thin strip.
    # Keep all seven compressed pages resident instead of starting at a partial mip.
    if not tex.get_editor_property('never_stream'):
        tex.set_editor_property('never_stream', True)
        if not A.save_loaded_asset(tex, False):
            raise RuntimeError('Cannot save full resolution for ' + key)
    assert tex.get_editor_property('never_stream')
    u.log('PRINT resident ' + key)
    return tex


def build(first):
    """Create a single shared print shader. The source art stays untouched."""
    key = DEST + '/M_Print'
    if A.does_asset_exist(key):
        m = u.load_asset(key)
        if not isinstance(m,u.Material):
            raise TypeError(key)
        E.delete_all_material_expressions(m)
    else:
        m = TOOLS.create_asset('M_Print',DEST,u.Material,u.MaterialFactoryNew())
    if not m:
        raise RuntimeError(key)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    inputs = []

    def node(pin,cls,param=False):
        n = E.create_material_expression(m,cls,-720,len(inputs)*155-620)
        if param:
            n.set_editor_property('parameter_name',pin)
        args = u.CustomInput()
        args.set_editor_property('input_name',pin)
        inputs.append((pin,n,args))
        return n

    node('TexUV',u.MaterialExpressionTextureCoordinate)
    atlas = node('Atlas',u.MaterialExpressionTextureObjectParameter,True)
    atlas.set_editor_property('texture',first)
    for key in ('Cell','Holo','Hand'):
        node(key,u.MaterialExpressionScalarParameter,True).set_editor_property('default_value',0.)
    for key in ('XY','WH'):
        node(key,u.MaterialExpressionVectorParameter,True).set_editor_property('default_value',u.LinearColor(0.,0.,0.,1.))
    node('EyeDir',u.MaterialExpressionCameraVectorWS)
    node('NormWS',u.MaterialExpressionPixelNormalWS)
    node('FaceAxis',u.MaterialExpressionObjectOrientation)
    node('Clock',u.MaterialExpressionTime)
    out = E.create_material_expression(m,u.MaterialExpressionCustom,-300,0)
    out.set_editor_property('inputs',[a for _,_,a in inputs])
    out.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    out.set_editor_property('code',CODE)
    for pin,n,_ in inputs:
        if not E.connect_material_expressions(n,'',out,pin):
            raise RuntimeError('Missing input ' + pin)
    if not E.connect_material_property(out,'',u.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError('Emissive connection failed')
    errors = E.recompile_material(m)
    if errors:
        raise RuntimeError(str(errors))
    if not A.save_loaded_asset(m,False):
        raise RuntimeError('Cannot save M_Print')


def verify():
    """Exercise the actual UE component/MID interface on transient meshes only."""
    from types import SimpleNamespace
    from StampPrint import Prints, PIECES
    cube = u.load_asset('/Engine/BasicShapes/Cube')

    def part():
        c = u.StaticMeshComponent()
        c.set_static_mesh(cube)
        return SimpleNamespace(static_mesh_component=c)

    ink = [(part(),x,y,z) for _,x,y,z,*_ in PIECES]
    pool = Prints(ink)
    top = part()
    for i in range(416):
        pool.stack(top,i)
        mid = top.static_mesh_component.get_material(0)
        assert mid.get_scalar_parameter_value('Hand') == 0
        assert mid.get_scalar_parameter_value('Cell') == i % 64
        assert mid.get_scalar_parameter_value('Holo') == float(i >= 409)
        assert mid.get_texture_parameter_value('Atlas') == pool.pages[i // 64]
    for i in (0,3,4,63,64,408,409,415,0):
        pool.hand(i)
        pool.stack(top,i)
        assert top.static_mesh_component.get_material(0) == pool.cache[i]
        for mid, (_,x,y,_,sx,sy,_) in zip(pool.strips,PIECES):
            xy = mid.get_vector_parameter_value('XY')
            wh = mid.get_vector_parameter_value('WH')
            assert max(abs(a-b) for a,b in zip((xy.r,xy.g,wh.r,wh.g),(x,y,sx,sy))) < .0001
            assert mid.get_scalar_parameter_value('Hand') == 1
            assert mid.get_scalar_parameter_value('Cell') == i % 64
            assert mid.get_scalar_parameter_value('Holo') == float(i >= 409)
            assert mid.get_texture_parameter_value('Atlas') == pool.pages[i // 64]
    u.log('PRINT verified %d stack MIDs and %d hand pieces' % (len(pool.cache), len(pool.strips)))


pages = [page(i) for i in range(7)]
build(pages[0])
if 'VerifyPrints' in u.SystemLibrary.get_command_line():
    verify()
u.log('PRINT complete: 7 pages, 416 prints, M_Print')
