# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can each hand animate its Blender shape keys without spawning physics actors?
"""Load the six cuffed hands in UE via Geometry Script. Does not write the map."""
import gzip
import json
from pathlib import Path
import unreal as u
import BakePressBody as baker
from GulserenRig import HANDS,ROOT

A=u.EditorAssetLibrary
E=u.MaterialEditingLibrary
SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'Gulseren'/'EllerB.json.gz'

# Local coordinates follow the textured skin through the grip. Dropping the
# normal map at this scale avoids flashing highlights when the camera turns.
SHADE="""
float id=floor(ST.x);
float3 p=float3((frac(ST.x)-.5)/.006,(ST.y-.5)/.008,ZB.y);
float2 uv=float2(p.x+.32*p.z,p.y+.83*p.z);
float2 st=frac(float2(.1031,.11369)*floor(uv*25.));
st+=dot(st,st.yx+33.33);
float grain=frac((st.x+st.y)*st.x)-.5;
float b=sin(p.x*1.79+cos(p.y*1.43))*cos(p.z*1.64+.57*p.x+.89*p.y);
float3 c=float3(.017,.033,.05);
float r=.8;
if(id<.5){
  float x=p.x, y=abs(p.y), z=p.z;
  float3 base=float3(.409,.199,.125);
  float mottling=sin(4.5*uv.y+1.3*sin(uv.x*2.7)+.2*b)*cos(4.2*uv.x+sin(uv.y*.81));
  float redness=pow(abs(sin(uv.x*1.52+uv.y*.61)),4.);
  base+=float3(.015,-.006,-.002)*redness;
  base*=1.+.068*b+.032*mottling+.076*grain;
  float fold=x+.44*y+.17*sin(z*2.7)+.08*cos(6.*y);
  float crease=pow(saturate(cos(fold*3.25+.22*b)),105.);
  float small=pow(saturate(sin(uv.y*39.+1.4*uv.x+sin(3.*uv.x))),12.);
  base*=1.-.072*crease-.018*small;
  float freckle=saturate((grain-.468)*34.)*saturate((mottling-.47)*4.);
  c=base*(1.-.23*freckle);
  r=.63+.12*grain+.025*b;
}else if(id<1.5){c=float3(.76,.69,.54);}
else if(id<2.5){c=float3(.014,.028,.046);}
else if(id<3.5){c=float3(.49,.427,.34);}
else if(id<4.5){c=float3(.205,.118,.054);r=.42;}
else if(id<5.5){c=float3(.53,.274,.207)*(1.+.024*b+.023*grain);r=.445;}
else{c=float3(.86,.519,.169);r=.264;}
if(r>.7)c*=1.+.059*b+.13*grain+.048*cos(uv.x*22.+uv.y*20.);
return float4(c,r);
"""


def material():
    """The vertex stage interpolates the actual sculpted finger deltas in local space."""
    name='M_HandB'
    if A.does_asset_exist(ROOT+name):
        return u.load_asset(ROOT+name)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,ROOT.rstrip('/'),u.Material,u.MaterialFactoryNew())
    def node(kind,x,y,**props):
        result=E.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for k,v in props.items():
            result.set_editor_property(k,v)
        return result
    def wire(a,b,pin=''):
        if not E.connect_material_expressions(a,'',b,pin):
            raise RuntimeError('Connection failed '+pin)
    def expr(code,typ,links,y):
        inputs=[]
        for key in links:
            arg=u.CustomInput()
            arg.set_editor_property('input_name',key)
            inputs.append(arg)
        obj=node('Custom',-700,y,code=code,inputs=inputs,
                 output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(typ)))
        for key,val in links.items():
            wire(val,obj,key)
        return obj
    uv=node('TextureCoordinate',-1100,-350)
    xy=node('TextureCoordinate',-1100,280,coordinate_index=2)
    z=node('TextureCoordinate',-1100,30,coordinate_index=3)
    t=node('ScalarParameter',-1100,500,parameter_name='Grip',default_value=0.)
    offset=expr('return TransformLocalVectorToWorld(Parameters,float3(DXY,DZ.x)*saturate(Bend));',
                3,{'DXY':xy,'DZ':z,'Bend':t},420)
    surface=expr(SHADE,4,{'ST':uv,'ZB':z},-350)
    rgb=node('ComponentMask',-430,-400,r=True,g=True,b=True,a=False)
    rough=node('ComponentMask',-430,-180,r=False,g=False,b=False,a=True)
    wire(surface,rgb)
    wire(surface,rough)
    metal=expr('float m=floor(ST.x);return m==6.?0.76:(m==4.?0.33:0.);',1,{'ST':uv},70)
    fill=node('Multiply',-230,120)
    glow=node('ScalarParameter',-490,200,parameter_name='Bounce',default_value=.026)
    wire(rgb,fill,'A')
    wire(glow,fill,'B')
    for obj,prop in ((rgb,'BASE_COLOR'),(rough,'ROUGHNESS'),(metal,'METALLIC'),
                     (offset,'WORLD_POSITION_OFFSET'),(fill,'EMISSIVE_COLOR')):
        if not E.connect_material_property(obj,'',getattr(u.MaterialProperty,'MP_'+prop)):
            raise RuntimeError(prop)
    E.recompile_material(mat)
    if not A.save_loaded_asset(mat,False):
        raise RuntimeError(name)
    return mat


def build():
    with gzip.open(SOURCE,'rt',encoding='utf8') as src:
        data=json.load(src)
    assert data['format']=='EllerB/1' and data['cm'] and set(HANDS)==set(data['groups'])
    mat=material()
    for key in HANDS:
        group=data['groups'][key]
        assert len(group['vertices'])==len(group['morph'])
        mesh=baker.register(key,group,path=ROOT+'SM_B_'+key,finish='teal')
        if mesh.get_material(0)!=mat:
            mesh.set_material(0,mat)
            assert A.save_loaded_asset(mesh,False)
        channels=baker.M.get_num_uv_channels(mesh,0)
        assert channels>=4,(key,channels)
        u.log('HANDS B '+key+' UVs='+str(channels))
    u.log('HANDS B IMPORTED')


if __name__=='__main__':
    build()
