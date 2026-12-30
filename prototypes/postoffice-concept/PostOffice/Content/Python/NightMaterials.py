# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can one weathered architectural palette give three empty halls distinct ages?
# Date: 2026-12-29
"""World-space centimetre materials; same grain scale regardless of wall mesh size."""
import unreal as u
from math import pow

ROOT='/Game/Night/Surfaces'
E=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
P=u.MaterialProperty
# Albedo under white light, family, roughness, metal, self-light
SWATCH={
 'stone':     ('#A99780',1,.66,0,0), 'darkstone':('#383331',1,.41,0,0),
 'plaster':   ('#AFA490',2,.85,0,0), 'teal':('#345347',2,.49,0,0),
 'chalk':     ('#D0C4AE',2,.65,0,0), 'walnut':('#653E27',3,.39,0,0),
 'oak':       ('#875735',3,.43,0,0), 'ebony':('#34241D',3,.30,0,0),
 'iron':      ('#394044',4,.39,.53,0), 'brass':('#B48846',4,.32,.72,0),
 'glass':     ('#638CAE',5,.22,.18,.52), 'frosted':('#95BCD5',6,.34,.10,1.38),
 'tile':      ('#514B44',7,.17,.14,0), 'terrazzo':('#908575',7,.19,.10,0),
 'brick':     ('#86432D',8,.83,0,0), 'black':('#171718',4,.57,.09,0),
 'bulb':      ('#FFBF76',9,.24,0,22), 'tube':('#C1E8DA',9,.24,0,14),
 'jade':      ('#195633',4,.19,.06,1.3),
 'inlay':     ('#2C2C2C',7,.22,.08,0), 'goldtile':('#8D7654',7,.25,0,0)
}
CODE="""
struct Grain {
 float h(float2 p) {
     float3 v=frac(float3(p.xyx)*float3(.1031,.1030,.0973));
     v+=dot(v,v.yzx+33.33);
     return frac((v.x+v.y)*v.z);
 }
 float noise(float2 p) {
     float2 q=floor(p), a=frac(p);
     a=a*a*(3.-2.*a);
     return lerp(lerp(h(q),h(q+float2(1,0)),a.x),
                 lerp(h(q+float2(0,1)),h(q+1.),a.x),a.y);
 }
 float grime(float2 p) {
     return .49*noise(p)+.26*noise(p*2.17+7.)+.15*noise(p*5.1)+.10*noise(p*13.57);
 }
};
Grain g;
float3 xyz=(float3)Position;
float3 axis=abs(cross(ddx(xyz),ddy(xyz)));
float2 uv=axis.z>max(axis.x,axis.y)?xyz.xy:(axis.y>axis.x?xyz.xz:xyz.yz);
float family=Finish.r, rough=Finish.g;
float3 c=Tint.rgb;
float n=g.grime(uv*.025), m=g.noise(uv*.56);
float fleck=g.h(floor(uv*3.));
float chips=g.noise(uv*1.94);
float filth=.44*n+.26*g.noise(uv*.15)+.17*m+.13*chips;
float low=saturate((88.-xyz.z)/90.);
float tide=step(xyz.z,64.+8.*(g.grime(uv*float2(.017,.003))-.5)+4.*m+fleck);
float scar=saturate((filth-.59)*6.);
float3 tint=1.;
float bright=.72+.44*n+.15*(m-.5)+.12*(fleck-.5);
float seam=0.;
if(family<2.5) {
    bright*=1.-.30*tide-.17*low;
    float border=137.+26.*(g.grime(uv*float2(.022,.003))-.5)+6.*(m-.5)+3.*fleck;
    float salt=border-xyz.z;
    if (family>1.5 && abs(axis.z)<max(axis.x,axis.y)){
        float fault=smoothstep(-.9,2.,salt)*(1.-smoothstep(2.,30.,salt+filth*6.));
        bright*=1.-fault*(.24+.35*filth)-.11*step(0.,salt);
        bright+=.17*smoothstep(.65,.78,filth)*step(-2.,salt);
    }
    bright*=.95+.8*(filth-.48)-.20*step(.92,chips);
    float stain=g.grime(uv*float2(.064,.005));
    tint=lerp(float3(1,1,1),float3(.55,.48,.38),saturate((stain-.56)*4.2+scar*.32));
    if(family<1.5 && axis.z<max(axis.x,axis.y)){
        float2 b=uv/float2(86.,39.);
        b.x+=.5*floor(b.y);
        float2 v=abs(frac(b)-.5);
        seam=smoothstep(.489,.499,max(v.x,v.y));
        bright*=.89+.25*g.h(floor(b));
    }else if(family>1.5){
        bright*=1.-.25*scar;
        c=lerp(c,float3(.165,.141,.098),smoothstep(.705,.76,filth+tide*.042));
    }
} else if(family<3.5){
    float2 grain=uv*float2(.21,.012);
    grain.x+=.66*g.noise(uv*.019)+1.12*g.noise(uv*.006);
    float rings=.5+.5*sin(11.*grain.x+g.noise(grain)*7.);
    bright*=.52+.33*rings+.49*g.noise(grain*float2(4.,3.))+.25*n;
    bright*=1.-.35*low;
    rough+=.07*rings;
} else if(family<4.5){
    bright*=.9+.24*m-.5*scar;
    rough+=.15*scar;
} else if(family<6.5){
    float run=g.noise(uv*float2(1.7,.032));
    float drop=smoothstep(.65,.79,g.noise(uv*float2(.95,.57)));
    float mottled=g.grime(uv*.009+7.);
    bright*=.11+1.31*mottled*mottled+.16*run+.24*drop+.2*fleck;
    bright*=.42+.61*saturate(xyz.z*.003);
    if(family>5.5){
        float2 v=abs(frac(float2(uv.x+uv.y,uv.x-uv.y)/5.)-.5);
        bright*=.78+.22*abs(sin(uv.x*4.))-.38*step(.475,max(v.x,v.y));
    }
    rough+=run*.1;
} else if(family<7.5){
    float2 p=uv/54.;
    float2 v=abs(frac(p)-.5);
    seam=smoothstep(.49,.499,max(v.x,v.y));
    float wet=smoothstep(.422,.554,g.grime(uv*.013)+.055*(chips-.5)+.04*(m-.5));
    float sand=g.h(floor(uv*1.2)+.5);
    bright*=.80+.34*g.h(floor(p))+.14*fleck+.40*(sand-.5)-.5*step(.905,chips);
    bright*=1.-.27*wet;
    rough+=.115-.29*wet+.055*(m-.5);
} else if(family<8.5){
    float2 b=uv/float2(25.,7.8);
    b.x+=floor(b.y)*.5;
    float2 v=abs(frac(b)-.5);
    float mortar=smoothstep(.425,.46,max(v.x,v.y-.028)+.025*m);
    c=lerp(c,float3(.135,.111,.09),mortar);
    bright*=.54+.54*g.h(floor(b))+.19*chips-.17*low;
}
bright*=1.-seam*.65;
rough=clamp(rough+seam*.3+.12*(m-.5)+.18*(n-.5)+.06*(fleck-.5),.085,1.);
return float4(c*tint*max(.07,bright),rough);
"""

def color(hexcode):
    return u.LinearColor(*(pow(int(hexcode[i:i+2],16)/255.,2.2) for i in (1,3,5)),1.)

def palette():
    tools=u.AssetToolsHelpers.get_asset_tools()
    def obtain(name,cls,factory):
        path=ROOT+'/'+name
        if A.does_asset_exist(path):
            return u.load_asset(path)
        return tools.create_asset(name,ROOT,cls,factory())
    base=obtain('M_Patina',u.Material,u.MaterialFactoryNew)
    # Keep the authored graph connected on subsequent editor runs.
    existing=next((o for o in u.ObjectIterator(u.MaterialExpressionCustom)
                   if o.get_path_name().startswith(base.get_path_name()+':')),None)
    if existing:
        existing.set_editor_property('code',CODE)
    else:
        build_graph(base)
    return save_palette(obtain,base)

def build_graph(base,surface_code=CODE):
    def node(kind,x,y,**attrs):
        obj=E.create_material_expression(base,getattr(u,'MaterialExpression'+kind),x,y)
        for key,value in attrs.items():
            obj.set_editor_property(key,value)
        return obj
    def wire(src,dst,pin):
        if not E.connect_material_expressions(src,'',dst,pin):
            raise RuntimeError('Wire failed '+pin)
    def output(src,attr):
        if not E.connect_material_property(src,'',getattr(P,'MP_'+attr)):
            raise RuntimeError('Output failed '+attr)
    pos=node('WorldPosition',-1250,-420)
    col=node('VectorParameter',-1250,-160,parameter_name='Tint',default_value=color('#947558'))
    style=node('VectorParameter',-1250,120,parameter_name='Finish',default_value=u.LinearColor(1.,.45,0.,1.))
    glow=node('ScalarParameter',-600,480,parameter_name='Glow',default_value=0.)
    metal=node('ScalarParameter',-320,660,parameter_name='Alloy',default_value=0.)
    inputs=[]
    for label in ['Position','Tint','Finish']:
        p=u.CustomInput()
        p.set_editor_property('input_name',label)
        inputs.append(p)
    patina=node('Custom',-840,-230,inputs=inputs,code=surface_code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT4)
    for p,label in zip([pos,col,style],['Position','Tint','Finish']):
        wire(p,patina,label)
    rgb=node('ComponentMask',-540,-90,r=True,g=True,b=True,a=False)
    alpha=node('ComponentMask',-540,140,r=False,g=False,b=False,a=True)
    wire(patina,rgb,'')
    wire(patina,alpha,'')
    lit=node('Multiply',-245,320)
    wire(rgb,lit,'A')
    wire(glow,lit,'B')
    for src,attr in [(rgb,'BASE_COLOR'),(alpha,'ROUGHNESS'),(metal,'METALLIC'),(lit,'EMISSIVE_COLOR')]:
        output(src,attr)

def save_palette(obtain,base):
    errors=E.recompile_material(base)
    if errors:
        u.log_warning('NIGHT MATERIAL '+str(errors))
    if not A.save_loaded_asset(base,False):
        raise RuntimeError('Unable to save patina')
    mats={}
    for name,(tint,group,rough,met,em) in SWATCH.items():
        inst=obtain('MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
        E.set_material_instance_parent(inst,base)
        E.set_material_instance_vector_parameter_value(inst,'Tint',color(tint))
        E.set_material_instance_vector_parameter_value(inst,'Finish',u.LinearColor(group,rough,0.,1.))
        E.set_material_instance_scalar_parameter_value(inst,'Glow',em)
        E.set_material_instance_scalar_parameter_value(inst,'Alloy',met)
        E.update_material_instance(inst)
        if not A.save_loaded_asset(inst,False):
            raise RuntimeError(name)
        mats[name]=inst
    u.log('NIGHT surfaces '+str(len(mats)))
    return mats

if __name__=='__main__':
    palette()
