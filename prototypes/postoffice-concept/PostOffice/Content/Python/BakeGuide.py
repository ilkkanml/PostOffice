# PROTOTYPE - NOT FOR PRODUCTION
# Question: Is one unlit, masked atlas enough for the optional clerk guide?
"""Run in the UE editor with -PostBuild. Build only the two tutorial assets."""
from pathlib import Path
import unreal as u

ROOT='/Game/Night/Tutorial'
SRC=Path(__file__).resolve().parents[2]/'SourceArt'/'Tutorial'/'T_FirstSale.png'
A,E=u.EditorAssetLibrary,u.MaterialEditingLibrary
TOOLS=u.AssetToolsHelpers.get_asset_tools()
CODE="""
float2 q = float2(TexUV.y,1.-TexUV.x);
q = clamp(q, float2(.002,.007),float2(.998,.993));
if(Cell>24.5) q.x=.25+.5*q.x;
float2 where=float2(fmod(Cell,4.),floor(Cell/4.));
float2 coord=(q+where)/float2(4.,8.);
float4 ink=Texture2DSampleLevel(Atlas,AtlasSampler,coord,1.);
return float4(ink.rgb*4.45,ink.a);
"""


def bake(series='FirstSale'):
    """Leave the original HUD materials and the current map untouched."""
    task=u.AssetImportTask()
    task.automated=True
    task.save=True
    task.replace_existing=True
    task.filename=str(SRC.with_name('T_'+series+'.png'))
    task.destination_path=ROOT
    task.destination_name='T_'+series
    TOOLS.import_asset_tasks([task])
    tex=u.load_asset(ROOT+'/T_'+series)
    assert isinstance(tex,u.Texture2D)
    tex.set_editor_property('never_stream',True)
    assert A.save_loaded_asset(tex,False)
    name='M_'+series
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
                     ('Cell',u.MaterialExpressionScalarParameter)):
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
