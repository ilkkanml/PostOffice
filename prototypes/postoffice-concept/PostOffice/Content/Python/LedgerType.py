# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is one unlit, masked atlas enough for the optional clerk guide?
"""Run in the UE editor with -PostBuild. Build only the two tutorial assets."""
from pathlib import Path
import unreal as u

ROOT='/Game/Night/Tutorial'
SRC=Path(__file__).resolve().parents[2]/'SourceArt'/'Tutorial'/'T_Ledger.png'
A,E=u.EditorAssetLibrary,u.MaterialEditingLibrary
TOOLS=u.AssetToolsHelpers.get_asset_tools()
CODE="""
float2 q = float2(TexUV.y,1.-TexUV.x);
float3 codes[8]={P0,P1,P2,P3,P4,P5,P6,P7};
float gx = clamp(q.x,0.,.9999)*max(Cell,1.);
int ix = int(gx);
float bits=codes[ix/9][(ix/3)%3];
float k=fmod(floor(bits/exp2(8*(ix%3))),256.);
float2 at=float2(fmod(k,16.),floor(k/16.));
float2 uv=(at+float2(.5+(frac(gx)-.5)*.49,clamp(q.y,.04,.96)))/16.;
float ink=Texture2DSampleLevel(Atlas,AtlasSampler,uv,0.).r;
return float4(ink*Tint.rgb,ink*2.4);
"""


def bake():
    """Leave the original HUD materials and the current map untouched."""
    task=u.AssetImportTask()
    task.automated=True
    task.save=True
    task.replace_existing=True
    task.filename=str(SRC)
    task.destination_path=ROOT
    task.destination_name='T_Ledger'
    TOOLS.import_asset_tasks([task])
    tex=u.load_asset(ROOT+'/T_Ledger')
    assert isinstance(tex,u.Texture2D)
    tex.set_editor_property('never_stream',True)
    assert A.save_loaded_asset(tex,False)
    name='M_Ledger'
    path=ROOT+'/'+name
    if A.does_asset_exist(path):
        material=u.load_asset(path)
        E.delete_all_material_expressions(material)
    else:
        material=TOOLS.create_asset(name,ROOT,u.Material,u.MaterialFactoryNew())
    material.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
    args=[]
    for pin,kind in (('TexUV',u.MaterialExpressionTextureCoordinate),
                     ('Atlas',u.MaterialExpressionTextureObjectParameter),
                     ('Cell',u.MaterialExpressionScalarParameter),('Tint',u.MaterialExpressionVectorParameter),\
                     *[('P'+str(i),u.MaterialExpressionVectorParameter) for i in range(8)]):
        node=E.create_material_expression(material,kind,-970,215*len(args)-210)
        if pin!='TexUV':
            node.set_editor_property('parameter_name',pin)
        if pin=='Atlas':
            node.set_editor_property('texture',tex)
        arg=u.CustomInput()
        arg.set_editor_property('input_name',pin)
        args.append((pin,node,arg))
    out=E.create_material_expression(material,u.MaterialExpressionCustom,-570,0)
    out.set_editor_property('inputs',[arg for _,_,arg in args])
    out.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT4)
    out.set_editor_property('code',CODE)
    for pin,node,_ in args:
        assert E.connect_material_expressions(node,'',out,pin)
    for mask,pin in ((False,u.MaterialProperty.MP_EMISSIVE_COLOR),(True,u.MaterialProperty.MP_OPACITY_MASK)):
        node=E.create_material_expression(material,u.MaterialExpressionComponentMask,-260,160 if mask else 0)
        for channel in 'rgba':
            node.set_editor_property(channel,mask==(channel=='a'))
        assert E.connect_material_expressions(out,'',node,'')
        assert E.connect_material_property(node,'',pin)
    errors=E.recompile_material(material)
    if errors:
        raise RuntimeError(str(errors))
    assert A.save_loaded_asset(material,False)
    u.log('GUIDE atlas and material saved')


if __name__=='__main__':
    bake()
