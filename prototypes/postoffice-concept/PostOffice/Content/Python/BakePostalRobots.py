# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can two carriers share one material without sharing a moving pivot?
"""Import the Blender robot assemblies with -PostBuild -ExecutePythonScript in Unreal."""
import hashlib
import json
from pathlib import Path
import unreal as u
import BakePressBody as baker
from PostalRobots import ROOT as PREFIX

A=u.EditorAssetLibrary
E=u.MaterialEditingLibrary
ROOT=PREFIX.rsplit('/',1)[0]+'/'
SOURCE=Path(__file__).resolve().parents[2]/'SourceArt'/'PostalRobots'/'Robots.json'

# The UV strip carries centimetres within a surface class. Scuffs and brush
# marks travel with the individual shaft, tyre or enamel panel, never the camera.
WEAR="""
float2 p=(float2(frac(ST.x),ST.y)-.5)*64.;
float2 cell=floor(p*13.);
float2 h=frac(cell*float2(.1031,.11369));
h+=dot(h,h.yx+33.33);
float grain=(frac(h.x*h.y*5.91)-.5);
float stain=sin(p.x*1.73+.87*sin(2.3*p.y))*cos(p.y*1.255+.57*sin(2.91*p.x));
float brushing=sin(65.*(p.y+.029*p.x)+2.*sin(p.x*.31));
float patina=stain*.46+grain*.48+brushing*.12;
float3 c=finish.rgb;
float rough=finish.a;
if(k<=2) {
    c*=1.+.115*stain+.088*grain;
    rough+=.092*patina;
} else if(k>=5 && k<=8) {
    c*=1.+.36*patina;
    rough+=.15*patina;
} else if(k==3 || k==4) {
    c*=1.+.17*stain+.22*grain;
    rough+=.093*patina;
} else if(k>=18) {
    c*=.93+.07*sin(p.y*42.)+.058*grain;
} else if(k<11 || k==17) {
    c*=1.+.15*patina;
}
return float4(saturate(c),clamp(rough,.1,.96));
"""

def linear(s):
    def convert(v):
        a=int(v,16)/255.
        return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    return [convert(s[i:i+2]) for i in (0,2,4)]


def material(palette):
    """One opaque lit material and one draw section for every mount."""
    kinds=list(palette)
    assert kinds[:9]==['Jade','Oxblood','Night','Rubber','Tread','Brass','Edge','Oxide','Steel']
    colour='int k=int(floor(ST.x));\nfloat4 finish=float4(0.,0.,0.,.5);\n'
    metal='int k=int(floor(ST.x));\n'
    lamp='int k=int(floor(ST.x));\n'
    for i,(hexcode,r,m,variation,grain,strength) in enumerate(palette.values()):
        rgb=','.join('%.7f'%x for x in linear(hexcode))
        colour+='if(k==%d) finish=float4(%s,%.4f);\n'%(i,rgb,r)
        metal+='if(k==%d) return %.4f;\n'%(i,m)
        if strength:
            lamp+='if(k==%d) return float3(%s)*%.5f;\n'%(i,rgb,strength)
    lamp+='return float3(0.,0.,0.);'
    colour+=WEAR
    metal+='return 0.;'
    name='M_Posta_'+hashlib.sha256((colour+metal+lamp).encode()).hexdigest()[:10]
    if A.does_asset_exist(ROOT+name):
        return u.load_asset(ROOT+name)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,ROOT.rstrip('/'),u.Material,u.MaterialFactoryNew())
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
    for obj,prop in ((rgb,'BASE_COLOR'),(rough,'ROUGHNESS'),(expr(metal,1,60),'METALLIC'),
                     (expr(lamp,3,340),'EMISSIVE_COLOR')):
        if not E.connect_material_property(obj,'',getattr(u.MaterialProperty,'MP_'+prop)):
            raise ValueError(prop)
    errors=E.recompile_material(mat)
    if errors or not A.save_loaded_asset(mat,False):
        raise RuntimeError(str(errors or 'Material save failed'))
    return mat


def bake():
    """Reject incomplete kits or mismatched mount conventions before importing."""
    source=json.loads(SOURCE.read_text(encoding='utf-8'))
    assert (source['units'],source['front'],source['up'])==('cm','+X','+Z')
    expected={role+part for role in ('Mail','Sale') for part in ('Head','Body','ArmL','ArmR')}
    assert set(source['groups'])==expected|{'TyreL','TyreR','MailLoad'}
    mat=material(source['finish'])
    for name,group in source['groups'].items():
        mesh=baker.register(name,group,path=PREFIX+name,finish='teal')
        if mesh.get_material(0)!=mat:
            mesh.set_material(0,mat)
            if not A.save_loaded_asset(mesh,False):
                raise RuntimeError(name)
        assert mesh.get_num_sections(0)==1 and mesh.get_material(0)==mat
    u.log('POSTAL ROBOTS READY '+str(len(source['groups']))+' '+mat.get_name())


if __name__=='__main__':
    bake()

