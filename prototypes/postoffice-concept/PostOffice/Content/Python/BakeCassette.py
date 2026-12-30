# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the Blender colour palette and dry-brushed brass survive the handheld close-up?
"""Unreal full-editor bake, -PostBuild -ExecutePythonScript. Never writes to the map."""
import hashlib
import json
from pathlib import Path
import unreal as u
import BakePressBody as baker
import PostalCassette as case

A=u.EditorAssetLibrary
E=u.MaterialEditingLibrary
SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'Cassette'/'Cassette.json'

# Each finish occupies one UV tile. Coordinates are physical cm in the local
# projection, including on the moving lid. The glaze is continuous at rest and in hand.
WEAR="""
float2 p=(float2(frac(ST.x),ST.y)-.5)*32.;
float2 cell=floor(p*16.);
float2 h=frac(cell*float2(.1031,.11369));
h+=dot(h,h.yx+33.33);
float grain=(frac(h.x*h.y*5.91)-.5);
float stain=sin(p.x*2.39+.83*sin(3.87*p.y))*cos(p.y*2.21+.65*sin(p.x*5.2));
float brushing=sin((p.y+.029*p.x)*161.+sin(p.x*.7));
float patina=stain*.52+grain*.48+brushing*.08;
float3 c=finish.rgb;
float rough=finish.a;
if (k<=2) {
    c*=1.+.125*stain+.085*grain;
    rough+=patina*.075;
} else if (k>=4 && k<=6) {
    c*=1.+.32*patina;
    rough+=.14*patina;
} else if (k==7) {
    float border=saturate(max(abs(p.x+1.65)/4.4,abs(p.y-.1)/2.03));
    c*=1.+.10*grain+.04*stain-float3(.08,.14,.24)*pow(border,6.);
} else {
    c*=1.+.16*patina;
    rough+=.064*patina;
}
return float4(saturate(c),clamp(rough,.18,.96));
"""


def linear(s):
    def convert(v):
        a=int(v,16)/255.
        return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    return [convert(s[i:i+2]) for i in (0,2,4)]


def material(palette):
    """One opaque lit material and one draw section for every mount."""
    kinds=list(palette)
    assert kinds[:8]==['Enamel','Edge','Rim','Gasket','Brass','Bright','Patina','Paper']
    colour='int k=int(floor(ST.x));\nfloat4 finish=float4(0.,0.,0.,.5);\n'
    metal='int k=int(floor(ST.x));\n'
    for i,(hexcode,r,m,*_) in enumerate(palette.values()):
        rgb=','.join('%.7f'%x for x in linear(hexcode))
        colour+='if(k==%d) finish=float4(%s,%.4f);\n'%(i,rgb,r)
        metal+='if(k==%d) return %.4f;\n'%(i,m)
    colour+=WEAR
    metal+='return 0.;'
    name='M_Emaye_'+hashlib.sha256((colour+metal).encode()).hexdigest()[:10]
    if A.does_asset_exist(case.ROOT+name):
        return u.load_asset(case.ROOT+name)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,case.ROOT.rstrip('/'),u.Material,u.MaterialFactoryNew())
    def node(kind,x,y,**kwargs):
        obj=E.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for prop,val in kwargs.items():
            obj.set_editor_property(prop,val)
        return obj
    def wire(a,b,pin=''):
        if not E.connect_material_expressions(a,'',b,pin):
            raise ValueError(pin)
    uv=node('TextureCoordinate',-1180,0)
    def expr(code,n,y):
        arg=u.CustomInput()
        arg.set_editor_property('input_name','ST')
        value=node('Custom',-815,y,code=code,inputs=[arg],
                   output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(n)))
        wire(uv,value,'ST')
        return value
    finish=expr(colour,4,-390)
    rgb=node('ComponentMask',-390,-390,r=True,g=True,b=True,a=False)
    rough=node('ComponentMask',-390,-160,r=False,g=False,b=False,a=True)
    wire(finish,rgb)
    wire(finish,rough)
    for obj,prop in ((rgb,'BASE_COLOR'),(rough,'ROUGHNESS'),(expr(metal,1,60),'METALLIC')):
        if not E.connect_material_property(obj,'',getattr(u.MaterialProperty,'MP_'+prop)):
            raise ValueError(prop)
    errors=E.recompile_material(mat)
    if errors or not A.save_loaded_asset(mat,False):
        raise RuntimeError(str(errors or 'Material save failed'))
    return mat


def bake():
    """Check dimensions, source winding, collision and a single material binding."""
    source=json.loads(SOURCE.read_text(encoding='utf-8'))
    assert (source['units'],source['up'],source['front'])==('cm','+Z','-X')
    for pair,extent in zip(source['bounds'],(case.DEPTH,case.WIDTH,case.HEIGHT)):
        assert max(abs(abs(x)-.5*extent) for x in pair)<.08
    mat=material(source['finish'])
    mesh=baker.register('PulKaseti',source['mesh'],path=case.MODEL,finish='teal')
    if mesh.get_material(0)!=mat:
        mesh.set_material(0,mat)
        if not A.save_loaded_asset(mesh,False):
            raise RuntimeError('Unable to save case material binding')
    assert mesh.get_material(0)==mat and mesh.get_num_sections(0)==1
    u.log('KASET READY '+mesh.get_path_name()+' '+mat.get_name())


if __name__=='__main__':
    bake()

