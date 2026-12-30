# PROTOTYPE - NOT FOR PRODUCTION
# Question: What if the visitor walks away but her reflection stays at the glass?
# Date: 2026-12-29
"""Two panes. One remembered pose in the coordinate frame of the glass."""
import math
import ShiftLayout as L

# View reflected across the plane of a window: each point projects halfway
# between the eye and the corresponding point of the reflected body.
class Reflection:
    def __init__(self):
        self.pose=None
        self.held=False
        self.anchor=None
        self.age=0.

    def leave(self):
        """An interrupted glance may be retried. A settled reflection stays behind."""
        if not self.held:
            self.pose=self.anchor=None
            self.age=0.

    def step(self,dt,x,y,z,dx,dy,dz,light):
        if self.held:
            return
        # Distance along pane, distance to it, normal facing, tangent facing.
        rear=(x,y,-dy,-dx,785,1094)
        side=(y,1148-x,dx,dy,52,270)
        choices=(rear,side)
        if self.pose and self.age>=.20:
            pane=self.pose[0]
            along,depth,face,turn,lo,hi=choices[pane]
            delta=along-self.anchor[0]
            retreat=depth-self.anchor[1]
            if abs(delta)>=36 or retreat>=23:
                self.held=True
                return
            if depth<self.anchor[1]:
                self.anchor=along,depth
            # Turning around while still at the glass leaves a last visible pose.
            if face<.24:
                return
        else:
            pane=0 if rear[2]>=side[2] else 1
            along,depth,face,turn,lo,hi=choices[pane]
            if not (lo<along<hi and 30<depth<310 and face>.55):
                self.leave()
                return
            if not self.pose or self.pose[0]!=pane:
                self.age=0.
            self.anchor=along,depth
        self.age+=dt
        self.pose=(pane,max(lo,min(hi,along)),.5*(z+164),turn,dz,float(light))


# Embed the visitor in the old frosted glass. Its dirt, brass dividers,
# wet streaks and all real foreground objects remain in front of her.
_PORTRAIT="""
float4 pane = float4(c*tint*max(.07,bright),rough);
float lateral = (axis.y > axis.x ? xyz.x : -xyz.y);
float2 q=float2(lateral-Tint.x, xyz.z-Tint.y)*2.0;
float pupil=Finish.y;
q.x += .52*(runoff-.5)+.47*(fleck-.5);
q.y += .42*(m-.5);
float turn=Tint.z;
float2 head=q-float2(2.6*turn,1.5*pupil);
float face=length((head-float2(1.6*turn,-.4))/float2(8.7,11.9));
float hair=length((head-float2(-1.3*turn,3.))/float2(10.5,11.6));
float bun=length((head-float2(-6.-3.*turn,10.4))/float2(5.9,5.));
float neck=max(abs(q.x)/5.45,abs(q.y+12.)/7.);
float braid=length((head-float2(-8.7,-6.))/float2(3.25,12.));
float collar=max(abs(q.x)/10.6,abs(q.y+15.+.16*q.x)/5.);
float shoulderTop=-12.7-.19*abs(q.x)-.0055*q.x*q.x;
float coat=max((q.y-shoulderTop)*.14+1.,abs(q.x)/max(1.,min(22.5-.085*q.y,21.-.15*(q.y+17.))));
float dist=min(min(min(hair,bun),min(face,braid)),min(min(neck,collar),coat));
float mask=(1.-smoothstep(.85,1.14,dist))*saturate(Finish.x);
float cheek=saturate((1.-face)*3.)*smoothstep(.78,1.11,hair)*.09;
float lapel=(1.-smoothstep(.22,.98,abs(abs(q.x)-max(0.,7.8+.21*(q.y+20.)))))*step(q.y,-14.);
float tagShape=max(abs((q.x+10.7)/4.25),abs((q.y+29.+q.x*.08)/2.35));
float card=1.-smoothstep(.87,1.16,tagShape);
float3 shadow=float3(.013,.024,.034)+float3(.07,.065,.06)*(1.-smoothstep(.62,1.17,face))*cheek;
shadow+=float3(.15,.14,.11)*card + float3(.032,.04,.045)*lapel;
float clarity=.84+.09*m+.05*runoff;
pane.rgb=lerp(pane.rgb,shadow,mask*clarity);
float lamp=length(q-float2(16.,-23.+pupil*7.));
pane.rgb+=float3(1.,.83,.53)*saturate(Finish.z)*mask*(1.3*exp(-lamp*.86)+.2*exp(-lamp*.23));
pane.a=lerp(pane.a,.67,mask);
return pane;
"""


def build(s,tag):
    """Build a dedicated pane material using the archive's existing patina graph."""
    import unreal as u
    import NightMaterials as finish
    name='M_ArchiveMemory'
    path=finish.ROOT+'/'+name
    if finish.A.does_asset_exist(path):
        mat=u.load_asset(path)
    else:
        mat=u.AssetToolsHelpers.get_asset_tools().create_asset(
            name,finish.ROOT,u.Material,u.MaterialFactoryNew())
        code=finish.CODE.split('return float4(c*tint*max')[0]
        code=code.replace('float family=Finish.r, rough=Finish.g;', 'float family=6., rough=.34;')
        code=code.replace('float3 c=Tint.rgb;', 'float3 c=float3(.307,.511,.673);')
        code+='float runoff=g.noise(uv*float2(1.7,.032));\n'+_PORTRAIT
        finish.build_graph(mat,code)
        finish.E.recompile_material(mat)
        if not finish.A.save_loaded_asset(mat,False):
            raise RuntimeError('Could not save memory glass')
    for i,(p,size) in enumerate((((939.5,11.85,287.5),(343,.26,367)),
                                  ((1136.15,161,309.5),(.26,254,323)))):
        a=s.box(p,size,'frosted')
        a.static_mesh_component.set_material(0,mat)
        tag(a,'echo_pane'+str(i),True)


class Glass:
    def __init__(self,actors):
        import unreal as u
        self.state=Reflection()
        self.panes=[]
        self.previous=None
        for i in range(2):
            mesh=actors['echo_pane'+str(i)].static_mesh_component
            mat=mesh.create_dynamic_material_instance(0)
            mat.set_scalar_parameter_value('Glow',1.38)
            mat.set_scalar_parameter_value('Alloy',.10)
            mat.set_vector_parameter_value('Finish',u.LinearColor(0.,0.,0.,1.))
            self.panes.append(mat)

    def draw(self):
        import unreal as u
        pose=self.state.pose
        if pose==self.previous:
            return
        if self.previous and (not pose or self.previous[0]!=pose[0]):
            self.panes[self.previous[0]].set_vector_parameter_value('Finish',u.LinearColor(0.,0.,0.,1.))
        if pose:
            i,along,z,turn,nod,lamp=pose
            p=L.world(L.ROOMS[6],along,along)
            self.panes[i].set_vector_parameter_value('Tint',u.LinearColor(p[0] if not i else -p[1],z,turn,1.))
            self.panes[i].set_vector_parameter_value('Finish',u.LinearColor(1.,nod,lamp,1.))
        self.previous=pose
