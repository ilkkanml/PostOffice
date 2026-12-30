"""Continuous transfer tables for the two Y junctions and the short lobby S turn."""
from pathlib import Path
import math, sys, bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from transfer_kit import B, args, init, export, stage, finish, pose, clone, mount, pin, block, R

def bridge(name,span,w,shift,flare):
    mount(name,(0,0,0))
    def y(x,s):
        t=x/span
        return shift*t*t*(3.-2.*t)+s*(w*.5+flare*t)
    def skin(a,b,s,inner,outer):
        points=[(a,s*inner),(b,s*inner),(b,s*outer),(a,s*outer)]
        xy=[(x,y(x,i)) for x,i in points]
        x0,y0=[sum(col)/4 for col in zip(*xy)]
        mesh=bpy.data.meshes.new('Guide table')
        coords=[B.vec((x-x0,py-y0,z)) for z in (-3.,3.) for x,py in xy]
        faces=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,4+(i+1)%4,(i+1)%4) for i in range(4)]
        if s<0:
            faces=[tuple(reversed(f)) for f in faces]
        mesh.from_pydata(coords,[],faces)
        mesh.update()
        B.add('Cast branch',mesh,'Rubber',(x0,y0,-3.16))
    for s in (-1,1):
        n=10 if shift else 2
        for i in range(n):
            a,b=span*i/n,span*(i+1)/n
            skin(a,b,s,0.,.5)
            skin(a,b,s,.5,1.)
            for z,width,h,material in ((-2.,2.32,7.4,'Jade'),(1.8,2.36,.69,'Brass')):
                B.link('Guide rail',(a,y(a,s)-s,z),(b,y(b,s)-s,z),h,width,material,.19,.06)
        for i in range(1,5):
            x=i*span/5.
            offset=y(x,0)+s*(w/2+4)*i/5. if flare else y(x,0)+s*w*.22
            pin('Flush steel ball',(x,offset,-.19),1.45,.49,'Steel','Z',3)
            pin('Ring',(x,offset,-.13),2.1,.26,'Oxide','Z',3)
    if flare:
        block('Divider',(span-.95,0,.26),(2.,5.,1.7),'Brass',.78,.24,2)

def make():
    for w in (18,28,60):
        bridge('Fork'+str(w),w*.57,w,0,w*.5+4)
    bridge('Offset60',35,60,-25,0)

if __name__=='__main__':
    opt=args()
    init()
    export(make,opt.data)
    from conveyor_kit import deck
    deck(60)
    stage(opt,(-125,-166,196),(12,0,80),43)
    pose(B.MOUNTS['Fork60'],(-24,0,83))
    pose(clone('Fork60','Birleşim'),(53,0,83),180)
    for sign in (-1,1):
        pose(clone('Bed60','Bant'),(14.5,34*sign,83),scale=(8.6/40.,1.,1.))
        pose(clone('Drive60','Mil'),(14.5,34*sign,80))
    finish(opt)

