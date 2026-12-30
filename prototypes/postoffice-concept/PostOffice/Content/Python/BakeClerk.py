# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the first person clerk be authored without changing the level or starter pawn?
"""Run through the full UE editor with -PostBuild -ExecutePythonScript."""
import unreal as u
import BakePressBody as baker
import ClerkGeometry as geo
from ClerkFootsteps import build as import_steps

E=u.MaterialEditingLibrary
A=u.EditorAssetLibrary

# Each UV island encodes an integer finish. The remaining coordinates follow
# the model so weave, leather and mottling never swim when the player turns.
SHADER="""
float sw=floor(ClerkUV.x);
float2 p=float2((frac(ClerkUV.x)-.5)*200.,ClerkUV.y*40.);
float2 st=frac(float2(.1031,.11369)*floor(p*8.));
st+=dot(st,st.yx+33.33);
float grain=frac((st.x+st.y)*st.x)-.5;
float broad=sin(p.x*1.4+cos(p.y*1.73))*sin(p.y*.82);
float weave=cos(p.x*27.+p.y*22.)*cos(p.y*21.-p.x*27.);
float rough=.78;
float3 c=float3(.014,.046,.064);
if (sw<.5) {
  c=float3(.54,.279,.171)*(1.+.049*broad+.046*grain);
  c+=float3(.013,-.003,-.003)*sin(p.x*1.4+p.y*.8);
  rough=.57+grain*.09;
} else if(sw<1.5) {
  c=float3(.79,.698,.526);rough=.75;
} else if(sw<2.5) {
  c=float3(.025,.076,.101);
} else if(sw<3.5) {
  c=float3(.082,.152,.17);
} else if(sw<4.5) {
  c=float3(.69,.372,.102);rough=.36;
} else if(sw<5.5) {
  c=float3(.68,.34,.259);rough=.37;
} else if(sw<6.5) {
  c=float3(.94,.588,.15);rough=.23;
} else if(sw<7.5) {
  c=float3(.042,.049,.056);
} else if(sw<8.5) {
  c=float3(.085,.035,.019)*(1.+.16*broad);rough=.414;
} else if(sw<9.5) {
  c=float3(.018,.012,.011);rough=.66;
} else if(sw<10.5) {
  c=float3(.043,.107,.127);
} else if(sw<11.5) {
  float2 q=float2((frac(ClerkUV.x)-.1)/.8,ClerkUV.y);
  c=float3(.84,.731,.536);
  float3 blue=float3(.011,.049,.075);
  if(q.y<.21||q.y>.90)c=blue;
  if(q.y>.68 && q.y<.75 && q.x>.13 && q.x<.87)c=blue;
  float2 a=(q-float2(.09,.268))*float2(79.,23.);
  if(a.x>=0. && a.x<66. && a.y>=0. && a.y<9.) {
    int col=int(floor(a.x)), row=int(floor(a.y));
    int letter=col/6;
    int bit=col%6;
    int bits=0;
    GLYPHS
    if (bit<5 && ((bits>>(4-bit))&1)==1)c=blue;
  }
  rough=.54;
} else {
  c=float3(.01,.017,.021);
}
if(rough>.7)c*=1.+.06*broad+.13*grain+.065*weave;
return float4(c,rough);
"""


def letters():
    """A short printed label that needs no font, text actor or extra texture."""
    alphabet={'M':[0,17,27,21,21,17,17,17,0],'Ü':[10,0,17,17,17,17,17,14,0],
              'Z':[0,31,1,2,4,8,16,31,0],'E':[0,31,16,16,30,16,16,31,0],
              'A':[0,14,17,17,31,17,17,17,0],'R':[0,30,17,17,30,20,18,17,0],
              'Ş':[0,15,16,16,14,1,1,30,4],'İ':[4,0,14,4,4,4,4,14,0],
              'V':[0,17,17,17,17,17,10,4,0]}
    out=[]
    for i,ch in enumerate('MÜZE ARŞİVİ'):
        if ch!=' ':
            expr=''.join(f'row=={j}?{v}:' for j,v in enumerate(alphabet[ch]) if v)
            out.append(f'if(letter=={i}) bits={expr}0;')
    return '\n'.join(out)


def surface():
    name='M_ArchiveClerk'
    path=geo.ROOT+name
    if A.does_asset_exist(path):
        return u.load_asset(path)
    base=u.AssetToolsHelpers.get_asset_tools().create_asset(name,geo.ROOT.rstrip('/'),u.Material,u.MaterialFactoryNew())
    def node(kind,x,y,**attrs):
        obj=E.create_material_expression(base,getattr(u,'MaterialExpression'+kind),x,y)
        for key,value in attrs.items():
            obj.set_editor_property(key,value)
        return obj
    def wire(src,dst,pin):
        assert E.connect_material_expressions(src,'',dst,pin),pin
    uv=node('TextureCoordinate',-1170,0)
    def code(source,kind,x,y):
        p=u.CustomInput()
        p.set_editor_property('input_name','ClerkUV')
        expr=node('Custom',x,y,inputs=[p],code=source,output_type=kind)
        wire(uv,expr,'ClerkUV')
        return expr
    fabric=code(SHADER.replace('GLYPHS',letters()),u.CustomMaterialOutputType.CMOT_FLOAT4,-880,-220)
    metal=code('float i=floor(ClerkUV.x); return i==4.||i==6.?0.72:0.;',u.CustomMaterialOutputType.CMOT_FLOAT1,-870,320)
    rgb=node('ComponentMask',-530,-220,r=True,g=True,b=True,a=False)
    alpha=node('ComponentMask',-530,30,r=False,g=False,b=False,a=True)
    wire(fabric,rgb,'')
    wire(fabric,alpha,'')
    lit=node('Multiply',-240,320)
    glow=node('ScalarParameter',-540,470,parameter_name='Bounce',default_value=.055)
    wire(rgb,lit,'A')
    wire(glow,lit,'B')
    for val,output in [(rgb,'BASE_COLOR'),(alpha,'ROUGHNESS'),(metal,'METALLIC'),(lit,'EMISSIVE_COLOR')]:
        assert E.connect_material_property(val,'',getattr(u.MaterialProperty,'MP_'+output))
    E.recompile_material(base)
    assert A.save_loaded_asset(base,False)
    return base


def build():
    """Create missing props with the registered no-collision, full precision mesh pipeline."""
    import_steps()
    material=surface()
    total=0
    for key in geo.PARTS:
        data=geo.combine(key)
        mesh=baker.register(key,data,path=geo.mesh_path(key),finish='teal')
        if mesh.get_material(0)!=material:
            mesh.set_material(0,material)
            assert A.save_loaded_asset(mesh,False)
        total+=len(data['triangles'])
    u.log(f'CLERK BAKED parts={len(geo.PARTS)} tris={total}')


if __name__=='__main__':
    build()


