# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can shared paper meshes retain the exact walkable area of the old archive?
"""Editor commandlet. Produce reusable meshes and a single paper stock material."""
import unreal as u
if '-BuildHybrid' in u.SystemLibrary.get_command_line():
    import PaperHybrid as layers
else:
    import PaperLayers as layers

A=u.EditorAssetLibrary
E=u.MaterialEditingLibrary
C=u.GeometryScript_Collision
U=u.GeometryScript_NewAssetUtils


def dynamic(mesh):
    """Supply UV0 for edge distance, UV1 for stationery colour and local leaf count."""
    buffers=u.GeometryScriptSimpleMeshBuffers()
    buffers.vertices=[u.Vector(*p) for p in mesh.vertices]
    buffers.triangles=[u.IntVector(*p) for p in mesh.triangles]
    buffers.normals=[u.Vector(*p) for p in mesh.normals]
    buffers.uv0=[u.Vector2D(*p) for p in mesh.uv]
    buffers.uv1=[u.Vector2D(*p) for p in mesh.attributes]
    dm=u.DynamicMesh()
    dm.append_buffers_to_mesh(buffers)
    assert dm.get_triangle_count()==len(mesh.triangles)
    return dm


def models():
    """Copy the simple collision shape without fitting to any protruding corners."""
    box=C.get_simple_collision_from_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'))
    assert box.get_simple_collision_shape_count()==1
    options=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_nanite=False
    options.enable_recompute_tangents=True
    options.enable_recompute_normals=False
    options.enable_collision=True
    for tier,(label,count,_,_) in enumerate(layers.TIERS):
        for i in range(count):
            name='%s/SM_%s%d'%(layers.ROOT,label,i)
            if A.does_asset_exist(name):
                asset=u.load_asset(name)
            else:
                lods=[dynamic(layers.geometry(tier,i))]
                if tier<3:
                    lods.append(dynamic(layers.geometry(tier,i,True)))
                asset,outcome=U.create_new_static_mesh_asset_from_mesh_lods(lods,name,options)
                if not asset:
                    raise RuntimeError('%s %s'%(name,outcome))
                C.set_simple_collision_of_static_mesh(box,asset,u.GeometryScriptSetSimpleCollisionOptions())
                if not A.save_loaded_asset(asset,False):
                    raise RuntimeError('Unable to save '+name)
            assert C.get_simple_collision_from_static_mesh(asset).get_simple_collision_shape_count()==1
            bounds=asset.get_bounding_box()
            assert abs(bounds.min.z+50.)<.01 and abs(bounds.max.z-50.)<.01
            u.log('PAPER %s triangles=%s collision=1'%(name,asset.get_num_triangles(0)))


EDGE=r"""
float2 uv=saturate(TexUV.xy);
float3 p=(float3)Position;
float3 centre=(float3)PilePos;
float chip=frac(dot(frac(floor(centre.xy*.18)*float2(.1427,.3618)),float2(23.39,15.81)));
float seed=frac(PackUV.x+chip);
float count=round(PackUV.y);
float fleck=frac(52.982*frac(dot(floor(p*5.),float3(.06711,.00584,.311))));
float3 ivory=float3(.88,.778,.588);
float3 straw=float3(.66,.478,.32);
float3 ash=float3(.59,.642,.614);
float3 stock=lerp(ivory,straw,.40*smoothstep(.48,.92,seed)+.16*chip);
stock=lerp(stock,ash,.57*(1.-smoothstep(.10,.23,seed)));
float shade=.84+.135*fleck;
if (count>0.) {
    // A narrow shadow beneath each overhanging edge, independent of world height.
    float leaf=uv.y*count+.08*sin(p.x*.88+p.y*.44+seed*30.);
    float aa=1.-smoothstep(.29,1.32,fwidth(leaf));
    float rand=frac((floor(leaf)+31.7*seed)*.61803);
    float crest=smoothstep(.07,.30,frac(leaf));
    float rib=1.-smoothstep(.11,.50,abs(frac(leaf)-.70));
    float edgeTone=lerp(.86,.40+.43*crest+.36*rib+.37*(rand-.5),aa);
    float border=smoothstep(0.,1.25,(1.-uv.y)*count);
    float rim=1.-smoothstep(0.,.43,leaf);
    shade*=edgeTone*(.54+.46*border+.15*rim);
    if(count==1.) {
        shade=.89+.12*(fleck-.5)-.33*uv.y*uv.y;
        // Occasional air-mail edging on a single exposed leaf only.
        if(seed>.889) {
            float ink=frac((p.x+p.y)*.53+uv.y*.12);
            float3 dye=ink<.5 ? float3(.57,.145,.07) : float3(.08,.215,.35);
            stock=lerp(stock,dye,.80*smoothstep(.22,.40,frac(ink*2.)));
        }
    }
} else {
    float rim=min(min(uv.x,1.-uv.x)*.66,min(uv.y,1.-uv.y));
    shade*=count<0.?.46:.72-.37*smoothstep(0.,.08,rim);
}
return stock*float3(1.,.97,.95)*shade;
"""


def material():
    """The same card stock has a slightly different history in every bay."""
    name='M_ArchiveEdges'
    path=layers.ROOT+'/'+name
    if A.does_asset_exist(path):
        mat=u.load_asset(path)
        E.delete_all_material_expressions(mat)
    else:
        tools=u.AssetToolsHelpers.get_asset_tools()
        mat=tools.create_asset(name,layers.ROOT,u.Material,u.MaterialFactoryNew())
    def node(cls,x,y):
        return E.create_material_expression(mat,cls,x,y)
    uv=node(u.MaterialExpressionTextureCoordinate,-1060,-320)
    layer=node(u.MaterialExpressionTextureCoordinate,-1060,-100)
    layer.set_editor_property('coordinate_index',1)
    pos=node(u.MaterialExpressionWorldPosition,-1060,126)
    origin=node(u.MaterialExpressionObjectPositionWS,-1060,345)
    source=node(u.MaterialExpressionCustom,-620,-230)
    links=[(uv,'TexUV'),(layer,'PackUV'),(pos,'Position'),(origin,'PilePos')]
    ports=[]
    for _,key in links:
        arg=u.CustomInput()
        arg.set_editor_property('input_name',key)
        ports.append(arg)
    source.set_editor_property('inputs',ports)
    source.set_editor_property('code',EDGE)
    source.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    for src,key in links:
        if not E.connect_material_expressions(src,'',source,key):
            if not E.connect_material_expressions(src,'XYZ',source,key):
                raise RuntimeError('input '+key+' rejected')
    assert E.connect_material_property(source,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=node(u.MaterialExpressionConstant,-240,100)
    rough.set_editor_property('r',.87)
    assert E.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    soft=node(u.MaterialExpressionMultiply,-248,300)
    soft.set_editor_property('const_b',.018)
    assert E.connect_material_expressions(source,'',soft,'A')
    assert E.connect_material_property(soft,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    errors=E.recompile_material(mat)
    if errors:
        raise RuntimeError(str(errors))
    assert A.save_loaded_asset(mat,False)
    u.log('PAPER material ready')


def covers():
    """Print-ready corner variants. Collision stays exclusively on the body."""
    options=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_collision=False
    options.enable_nanite=False
    options.enable_recompute_tangents=True
    for i in range(len(layers.CORNERS)):
        path=layers.ROOT+'/SM_Corner%d'%i
        if not A.does_asset_exist(path):
            asset,outcome=U.create_new_static_mesh_asset_from_mesh(dynamic(layers.loose_corner(i)),path,options)
            if not asset or not A.save_loaded_asset(asset,False):
                raise RuntimeError('Corner mesh unavailable '+str(outcome))
        u.log('PAPER ready '+path)


if __name__=='__main__':
    models()
    material()
    covers()
