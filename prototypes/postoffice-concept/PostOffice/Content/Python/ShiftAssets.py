# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Isolated unlit lettering and stationery for a variable-light first-person view."""
import unreal as u

D='/Game/Night/Stationery'
E=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
P=u.MaterialProperty


def finish(m,out):
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    if not E.connect_material_property(out,'',P.MP_EMISSIVE_COLOR):
        raise ValueError('emissive')
    errors=E.recompile_material(m)
    if errors:
        raise ValueError(errors)
    if not A.save_loaded_asset(m,False):
        raise RuntimeError('Unable to save UI material')
    u.log('SHIFT material '+m.get_name())


def lettering():
    dst=D+'/M_ShiftType'
    if A.does_asset_exist(dst):
        return
    m=A.duplicate_asset('/Engine/EngineMaterials/DefaultTextMaterialOpaque',dst)
    if not m:
        raise RuntimeError(dst)
    opacity=E.get_material_property_input_node(m,P.MP_OPACITY_MASK)
    u.log('SHIFT type mask '+str(opacity))
    if not opacity:
        raise ValueError('Text mask')
    out=E.create_material_expression(m,u.MaterialExpressionConstant3Vector,-280,-330)
    out.set_editor_property('constant',u.LinearColor(6.8,5.6,3.87,1.))
    finish(m,out)


def art(name,code):
    path=D+'/'+name
    if A.does_asset_exist(path):
        return
    m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,D,u.Material,u.MaterialFactoryNew())
    tex=E.create_material_expression(m,u.MaterialExpressionTextureCoordinate,-700,0)
    out=E.create_material_expression(m,u.MaterialExpressionCustom,-420,0)
    arg=u.CustomInput()
    arg.set_editor_property('input_name','TexUV')
    out.set_editor_property('inputs',[arg])
    out.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    out.set_editor_property('code',code)
    if not E.connect_material_expressions(tex,'',out,'TexUV'):
        raise ValueError(name)
    finish(m,out)


lettering()
art('M_Envelope',"""
float2 p=TexUV;
float g=frac(sin(dot(floor(p*520.),float2(32.87,77.57)))*38211.);
float2 edge=min(p,1.-p);
float3 c=float3(1.,.84,.565)*(.85+.17*g);
float rim=min(edge.x,edge.y);
c*=.66+.34*smoothstep(.0,.052,rim);
float barber=frac((p.x+p.y)*17.);
if(rim<.031 && rim>.013 && frac(barber*2.)<.55)
    c*=barber>.5?float3(.58,.11,.08):float3(.085,.27,.31);
float2 post=p-float2(.74,.29);
float r=length(post*float2(1.7,1.));
if((abs(r-.105)<.005 || abs(r-.08)<.003 || (abs(post.x)<.084 && abs(abs(post.y)-.02)<.003)) && g>.14)c*=.35;
if(p.x>.11 && p.x<.32 && p.y>.78 && p.y<.86 && abs(frac(p.x*24.)-.5)>.414)c*=.6;
if(p.x>.11 && p.x<.32 && abs(abs(p.y-.82)-.04)<.003)c*=.53;
return c*3.4;
""")
art('M_Postage',"""
float2 p=TexUV;
float2 b=abs(p-.5);
float g=frac(sin(dot(floor(p*145.),float2(31.178,77.51)))*5312.);
float3 c=float3(.89,.77,.49);
if(max(b.x,b.y)<.444){
 c=float3(.38,.065,.045);
 if(max(b.x,b.y)<.383 && max(b.x,b.y)>.36)c=float3(1.,.82,.4);
 if(b.x<.326 && b.y<.318){
  c=float3(.045,.204,.19);
  if(length((p-float2(.5,.41))*float2(1.,.9))<.183)c=float3(.94,.61,.248);
  if(p.y>.57-.1*sin(p.x*9.+.2))c=float3(.085,.12,.091);
  if(p.y>.64 && abs(frac(7.*p.x)-.5)<.2)c=float3(.7,.42,.16);
 }
}
return c*(3.+g);
""")
