# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do the rolled rim and irregular paper folds read at first-person scale?
"""Blender 4.5 in background mode. Rebuild the Unreal source next to this file."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
PALETTE=json.loads((ROOT.parent/'Volumes'/'Spent.json').read_text('utf8'))['finish']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
materials=[]
for name,(hexcode,rough,metal,*_) in PALETTE.items():
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*[(int(hexcode[j:j+2],16)/255)**2.2 for j in (0,2,4)],1)
    mat.roughness=rough
    mat.metallic=metal
    materials.append(mat)

class Form:
    def __init__(self):
        self.points=[]
        self.faces=[]
        self.finish=[]
    def ring(self,pts):
        start=len(self.points)
        self.points.extend(pts)
        return list(range(start,len(self.points)))
    def face(self,ids,finish):
        self.faces.append(ids)
        self.finish.append(list(PALETTE).index(finish))
    def join(self,a,b,finish):
        for j in range(len(a)):
            self.face((a[j-1],a[j],b[j],b[j-1]),finish)
    def bevel(self,loc,size,finish,edge=.025,angle=0.,axis='z'):
        x,y,z=loc
        w,d,h=(v*.5 for v in size)
        edge=min(edge,w*.42,d*.42,h*.65)
        co,si=math.cos(angle),math.sin(angle)
        def pose(a,b,c):
            a,b=a*co-b*si,b*co+a*si
            if axis=='x':
                return x+c,y+a,z+b
            return x+a,y+b,z+c
        last=None
        for dz,shrink in ((-h,edge),(-h+edge,0),(h-edge,0),(h,edge)):
            ids=self.ring([pose(i*(w-shrink),j*(d-shrink),dz)
                           for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
            if last is None:
                self.face(ids[::-1],finish)
            else:
                self.join(last,ids,finish)
            last=ids
        self.face(last,finish)
    def stud(self,x,y,z,r):
        for j,(depth,rad) in enumerate(((-.058,.70),(-.034,1.),(.015,1.))):
            ids=self.ring([(x+depth,y+rad*r*math.cos(t*.628319),z+rad*r*math.sin(t*.628319)) for t in range(10)])
            if j:
                self.join(last,ids,'Brass')
            else:
                self.face(ids[::-1],'Bright')
            last=ids
        self.face(last,'Patina')
    def export(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        assert not mesh.validate(),name
        for mat in materials:
            mesh.materials.append(mat)
        for face,idx in zip(mesh.polygons,self.finish):
            face.material_index=idx
        mesh.update()
        mesh.calc_loop_triangles()
        ob=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(ob)
        data=dict(vertices=[],normals=[],triangles=[],uv=[])
        ids={}
        for tri in mesh.loop_triangles:
            n=tri.normal
            assert tri.area>1.e-7,(name,tri.index)
            uv_axes={0:(1,2),1:(0,2),2:(0,1)}[max(range(3),key=lambda k:abs(n[k]))]
            face=[]
            for i in tri.vertices:
                v=mesh.vertices[i].co
                normal=tuple(round(a,5) for a in n)
                key=(i,tri.material_index,normal)
                if key not in ids:
                    ids[key]=len(ids)
                    data['vertices'].append([round(a,5) for a in v])
                    data['normals'].append(normal)
                    u,t=uv_axes
                    data['uv'].append([round(tri.material_index+.5+v[u]/38,6),round(.5+v[t]/38,6)])
                face.append(ids[key])
            data['triangles'].append(face)
        print(name,len(data['triangles']),'triangles')
        return data

def outline(a,b,r,steps=6,front=()):
    for q,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(steps+1):
            t=(q+j/steps)*math.pi/2
            yield dx*(a-r)+r*math.cos(t),dy*(b-r)+r*math.sin(t)
        if q==1:
            for y in front:
                yield -a,y

def cradle():
    m=Form()
    # The web is drawn from a sheet, with an integral low thumb scoop and rolled edge.
    stations=[7,6.25,5.7,5.25,4.75,4,3,0,-3,-4,-4.75,-5.25,-5.7,-6.25,-7]
    def ring(inset,base,weight):
        for x,y in outline(10.65-inset,17.35-inset,1.22-inset*.58,8,stations):
            t=min(1.,max(0.,(abs(y)-3.)/4.))
            h=1.88 if x>0 else .43+1.45*t*t*(3.-2.*t)
            yield x,y,base+h*weight
    # Outside foot, pressed shoulder, double bead, inside wall and flat paper bed.
    last=None
    for inset,z,t,mat in ((.50,-.54,0,'Rim'),(.29,-.48,0,'Enamel'),(.17,-.35,0,'Edge'),
                          (.10,-.14,0,'Rim'),(.065,-.22,1,'Enamel'),(.015,-.19,1,'Patina'),
                          (-.03,-.11,1,'Brass'),(-.045,-.025,1,'Bright'),(-.005,.055,1,'Brass'),
                          (.085,.097,1,'Bright'),(.19,.085,1,'Patina'),(.248,.016,1,'Edge'),
                          (.35,.21,0,'Enamel'),(.46,.055,0,'Edge'),(.62,0,0,'Enamel')):
        current=m.ring(ring(inset,z,t))
        if last is None:
            # Use a centre fan so the straight front wall has no sliver triangles.
            hub=m.ring([(0,0,z)])[0]
            for j in range(len(current)):
                m.face((hub,current[j],current[j-1]),mat)
        else:
            m.join(last,current,mat)
        last=current
    hub=m.ring([(0,0,0)])[0]
    for j in range(len(last)):
        m.face((hub,last[j-1],last[j]),'Enamel')
    for sign in (-1,1):
        # Thin pressed ribs and worn brass shoulder pins.
        for z in (.29,1.14):
            m.bevel((-10.57,sign*11.55,z),(7.75,.083,.115),'Edge',.026,axis='x')
        for y in (7.78,15.18):
            m.stud(-10.657,sign*y,.72,.125)
        m.bevel((.15,sign*16.26,.069),(16.9,.13,.155),'Edge',.06)
        m.bevel((0,sign*16.68,-.545),(17.8,.44,.095),'Rim')
    # An inset index card with a red stripe, dark ruled lines and a folded mail emblem.
    m.bevel((-10.67,11.46,.72),(6.55,1.61,.19),'Patina',.072,axis='x')
    m.bevel((-10.776,11.46,.72),(6.38,1.47,.055),'Brass',axis='x')
    m.bevel((-10.81,11.46,.72),(5.84,1.09,.041),'Paper',.015,axis='x')
    m.bevel((-10.84,13.81,.72),(.39,1.08,.02),'Wine',axis='x')
    for z,length in ((.9,2.84),(.63,2.06),(.45,2.57)):
        m.bevel((-10.84,10.39+.5*length,z),(length,.062,.026),'Ink',axis='x')
    for sign in (-1,1):
        m.bevel((-10.84,9.43+sign*.33,.82),(.77,.105,.026),'Ink',angle=sign*.5,axis='x')
        m.bevel((-10.84,9.43+sign*.65,.72),(.083,.66,.026),'Ink',axis='x')
        m.bevel((-10.84,9.43,.72+sign*.31),(1.34,.085,.026),'Ink',axis='x')
    for w,z in ((4.9,.81),(3.8,.49),(2.7,.17)):
        m.bevel((-10.641,-11.45,z),(w,.094,.063),'Brass',axis='x')
    return m

def index():
    m=Form()
    # A slim kraft tab emerges between two bundles, with a vermilion end.
    m.bevel((0,0,0),(.98,3.5,.042),'Paper',.017)
    m.bevel((-.44,0,.008),(.15,3.47,.051),'Band',.013)
    m.bevel((-.18,.38,.023),(.065,1.77,.014),'Rule',.005)
    return m

def letters(n):
    m=Form()
    hues=['Leaf','Ivory','Paper','Ivory','Leaf','Paper','Leaf','Ivory','Ivory','Paper']
    for i in range(n):
        angle=math.radians([-.48,1.05,.37,-1.32,.53,.29,-.83,-.4,1.21,.63][i])
        dx=.205*math.sin(i*2.54+.61)
        dy=.262*math.sin(i*1.64+4.7)
        co,si=math.cos(angle),math.sin(angle)
        def sheet(inset,z):
            for u,v in outline(9.-inset,15.5-inset,.14,2,(11.,5.,0.,-6.,-12.)):
                wave=.012*math.sin(.55*v+1.25*i)+.007*math.cos(u*.68+v*.32)
                yield dx+u*co-v*si,dy+u*si+v*co,i*.123+z+wave
        for j,(inset,z,mat) in enumerate(((.042,.003,'Leaf'),(.006,.025,'EdgePaper'),
                                          (0.,.072,hues[i]),(.028,.104,hues[i]),(.050,.120,'Paper'))):
            current=m.ring(sheet(inset,z))
            if j:
                m.join(last,current,mat)
            else:
                hub=m.ring([(dx,dy,i*.123+z)])[0]
                for k in range(len(current)):
                    m.face((hub,current[k],current[k-1]),'EdgePaper')
            last=current
        hub=m.ring([(dx,dy,i*.123+.12)])[0]
        for k in range(len(last)):
            m.face((hub,last[k-1],last[k]),hues[i])
    return m

models={'Cradle':cradle().export('Cradle'),'Index':index().export('Index')}
for n in range(1,11):
    models['Mail'+str(n)]=letters(n).export('Mail'+str(n))
    scene.objects['Mail'+str(n)].hide_set(n!=10)
    scene.objects['Mail'+str(n)].hide_render=n!=10
scene.objects['Index'].location=(-9.34,0.,1.23)
(ROOT/'TrayMesh.json').write_text(json.dumps(dict(units='cm',models=models),separators=(',',':')),encoding='utf8')
