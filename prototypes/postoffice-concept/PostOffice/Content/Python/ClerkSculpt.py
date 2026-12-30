# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do hand silhouettes and contact points survive the usual first-person poses?
"""Centimetre, right-handed modelling space. Only build() is public.
All hand poses use the same control topology. Palm, webs, digits and thumb
form one closed surface. Garment layers and fasteners have independent seams.
"""
from math import cos, sin, sqrt, pi, tau


def _add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def _sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def _mul(v,k):
    return tuple(x*k for x in v)


def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def _cross(a,b):
    x,y,z=a
    u,v,w=b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


def _unit(v):
    return _mul(v,1./sqrt(_dot(v,v)))


def _mean(seq):
    return tuple(sum(axis)/len(axis) for axis in zip(*seq))


def _point(p,*coords):
    for axis,distance in coords:
        p=_add(p,_mul(axis,distance))
    return p


def _frame(direction,ref):
    f=_unit(direction)
    v=_unit(_cross(f,ref))
    return f,_cross(v,f),v


def _ring(center,u,v,w,h,n=16,phase=0):
    return [_point(center,(u,w*cos(i*tau/n+phase)),(v,h*sin(i*tau/n+phase)))
            for i in range(n)]


class _Mesh:
    def __init__(self):
        self.verts=[]
        self.faces=[]

    def vertex(self,p):
        self.verts.append(p)
        return len(self.verts)-1

    def loop(self,points):
        return [self.vertex(p) for p in points]

    def bridge(self,a,b,skip=()):
        assert len(a)==len(b)
        for j in range(len(a)):
            if j not in skip:
                k=(j+1)%len(a)
                self.faces.append((a[j],a[k],b[k],b[j]))

    def loft(self,rings):
        first=prev=None
        for points in rings:
            loop=self.loop(points)
            if prev:
                self.bridge(prev,loop)
            else:
                first=loop
            prev=loop
        for rim in (first[::-1],prev):
            center=self.vertex(_mean(self.verts[i] for i in rim))
            for j,v in enumerate(rim):
                self.faces.append((rim[j-1],v,center))

    def subdivide(self):
        # One Catmull-Clark step keeps web and thumb junctions tangent-continuous.
        pts=self.verts
        centers=[_mean(pts[i] for i in face) for face in self.faces]
        edges={}
        neighbors=[[] for p in pts]
        attached=[[] for p in pts]
        def edge(a,b):
            return (a,b) if a<b else (b,a)
        for row,face in enumerate(self.faces):
            for j,v in enumerate(face):
                k=face[j-1]
                edges.setdefault(edge(v,k),[]).append(row)
                attached[v].append(centers[row])
                neighbors[v].append(pts[k])
        out=[]
        for p,nb,fc in zip(pts,neighbors,attached):
            n=len(nb)
            # The central sample of the thumb opening has no adjacent faces.
            out.append(_mul(_point(_add(_mean(fc),_mean(nb)),(p,n-2)),1./n) if n else None)
        mids={}
        for (i,j),(a,b) in edges.items():
            mids[i,j]=len(out)
            out.append(_mean((pts[i],pts[j],centers[a],centers[b])))
        quads=[]
        for c,face in zip(centers,self.faces):
            k=len(out)
            out.append(c)
            for j,b in enumerate(face):
                a,d=face[j-1],face[(j+1)%len(face)]
                quads.append((b,mids[edge(b,d)],k,mids[edge(a,b)]))
        ids={i:j for j,i in enumerate(k for k,v in enumerate(out) if v is not None)}
        self.verts=[out[i] for i in ids]
        self.faces=[tuple(ids[j] for j in face) for face in quads]

    def data(self):
        tris=[]
        for f in self.faces:
            for j in range(1,len(f)-1):
                tris.append((f[0],f[j],f[j+1]))
        return dict(vertices=self.verts,triangles=tris)


# Mid-knuckle point, hand direction, radial (thumb-side) direction, forearm
# direction toward the wrist, thumb base-to-tip path and section radii.
_POSES={
    'letter':((-.19,.38,-1.72),(.956,-.29,.107),(.29,.956,0),
              (.86,-.47,-.08),
              [(-4.26,5.44,-.99,1.95),(-3.43,5.12,.19,1.82),
               (-2.52,4.51,1.11,1.64),(-1.75,3.96,1.52,1.46),
               (-1.32,3.68,1.64,1.36),(-.83,3.37,1.67,1.31),
               (.42,2.66,1.39,1.15),(.95,2.37,1.20,1.16),
               (1.36,2.16,1.11,1.05),(2.28,1.65,.94,1.01),
               (2.93,1.31,.89,.85),(3.32,1.06,.91,.47)]),
    'support':((-.84,-.88,-1.75),(.54,-.84,.23),(.84,.54,0),
               (.839,-.39,.38),
               [(1.09,5.72,-1.92,1.48),(1.68,4.89,-1.02,1.34),
                (2.29,4.11,-.11,1.25),(2.68,3.58,.56,1.18),
                (2.88,3.28,.93,1.07),(3.10,2.92,1.36,1.11),
                (3.58,2.04,2.56,1.00),(3.68,1.69,3.15,1.07),
                (3.7,1.51,3.51,.98),(3.72,1.12,4.50,.96),
                (3.7,.99,5.16,.77),(3.69,1.00,5.55,.42)]),
    'relaxed':((4.4,-.77,.72),(.98,-.14,.12),(-.2,-.39,.89),
               (.92,-.32,.22),
               [(.54,-2.11,4.57,1.5),(1.36,-2.88,4.91,1.32),
                (2.45,-3.68,5.21,1.24),(3.36,-4.09,5.31,1.16),
                (3.82,-4.24,5.34,1.07),(4.31,-4.38,5.36,1.09),
                (5.84,-4.72,5.18,1.0),(6.43,-4.78,5.04,1.05),
                (6.87,-4.81,4.9,.96),(7.9,-4.92,4.47,.98),
                (8.46,-5.02,4.14,.77),(8.79,-5.09,3.95,.42)])
}

def _transport(u,a,b):
    # Shortest rotation between neighbouring tangent planes.
    q=_cross(a,b)
    r=_cross(q,u)
    return _add(_add(u,r),_mul(_cross(q,r),1./(1.+_dot(a,b))))


def _palm(mesh,pose):
    at,forward,side,elbow,_=_POSES[pose]
    f,u,v=_frame(forward,side)
    rings=[]
    # Wrist bones, thenar and hypothenar pads, metacarpals, knuckles.
    spans=[(-12.,2.7,1.95),(-10.,2.78,1.86),(-8.45,3.03,1.94),
           (-6.65,3.47,2.07),(-4.85,3.79,1.94),(-3.32,3.86,1.74),
           (-2.38,3.92,1.59),(-1.47,3.98,1.64),(-.63,3.97,1.5),(0,3.93,1.29)]
    for j,(s,w,h) in enumerate(spans):
        center=_point(at,(f,s))
        # Distributed material at the ends, leaving four 8-edge finger sockets.
        pts=[]
        for i in range(20):
            side=1 if i<=10 else -1
            k=i if i<=10 else 20-i
            t=(1,.975,.776,.49,.24,-.025,-.28,-.53,-.756,-.975,-1)[k]
            height=(0,.57,.87,.972,1.,1.,1.,.95,.84,.54,0)[k]
            fan=max(0.,1+s/6.)
            t=t*fan+(1-fan)*cos(k*pi/10)
            dz=(height*fan+(1.-fan)*sin(k*pi/10))*side*h
            if side==1:
                relief=max(0.,1.-abs(s+4)/5.)
                dz-=.53*(1.-t*t)**3*relief
                # Broad thenar pad and softer hypothenar mound taper toward the web.
                dz+=((.54 if t>0 else .31)*max(0.,1.-((abs(t)-.54)/.49)**2)**2)*relief
                dz+=.18*t*max(0,1.-abs(s+6.)/3.)
            elif j>3 and k in (2,4,6,8):
                dz-=.16*fan
            ds=fan*(-1.13*max(0.,-t)**2-.43*max(0.,t)**2+.15*(k%2==0))
            p=_point(center,(f,ds),(u,t*w),(v,dz))
            if pose!='relaxed' and p[0]>-2.5 and (pose=='letter' or p[1]<.8):
                p=(*p[:2],min(p[2],-.16))
            pts.append(p)
        loop=mesh.loop(pts)
        if rings:
            mesh.bridge(rings[-1],loop,(19,0) if j in (3,4) else ())
        rings.append(loop)
    mesh.faces.append(tuple(reversed(rings[0])))
    end=rings[-1]
    webs=[end[0]]
    for j in (3,5,7):
        p=_mean([mesh.verts[end[j]],mesh.verts[end[20-j]]])
        webs.append(mesh.vertex(_point(p,(f,-.33))))
    webs.append(end[10])
    sockets=[]
    for i in range(4):
        k=1+i*2
        sockets.append([webs[i],end[k],end[k+1],end[k+2],
                        webs[i+1],end[18-k],end[19-k],end[20-k]])
    a,b,c=rings[2:5]
    thumb=[a[0],a[1],b[1],c[1],c[0],c[-1],b[-1],a[-1]]
    return (at,f,u,v),sockets,thumb


# Fractions along the finger. Local joint swelling and pad compression.
_PROFILE=((.062,1.),(.18,.94),(.347,.88),(.407,.91),(.445,.90),
          (.485,.84),(.605,.797),(.685,.783),(.718,.838),(.755,.82),
          (.79,.767),(.86,.78),(.907,.745),(.956,.65),(.984,.425),(.998,.18))


def _finger(pose,index,root,f,u,v):
    length=(7.15,7.8,7.33,6.13)[index]
    spread=(.079,.012,-.061,-.139)[index]
    width=(.96,1.,.945,.825)[index]
    start=(.065,.108,.165,.225)[index]
    pts=[]
    p=root
    before=0.
    for t,r in _PROFILE:
        curl=start+(.45+.1*index)*min(1.,max(0.,(t-.352)/.18))
        curl+=(.245+.055*index)*min(1.,max(0.,(t-.67)/.14))
        if pose!='relaxed':
            curl=0.
        delta=length*(t-before)
        p=_point(p,(f,delta*cos(curl)),(u,delta*spread),(v,delta*sin(curl)))
        if pose!='relaxed':
            depth=(.76,.77,.75,.674)[index]
            depth+=.34*(1-t)+.26*sin(pi*t)**2
            depth+=(.22*index if pose=='letter' else .065*index)*t
            depth+=.10*max(0.,t-.91)*10.
            p=(*p[:2],-depth)
        pts.append((p,width*r,width*r*.905))
        before=t
    return pts


def _digit(mesh,socket,samples,tangent,side,thumb_pad=None):
    prev=socket
    start=_mean(mesh.verts[j] for j in prev)
    frames=[]
    for j,(p,x,y) in enumerate(samples):
        a=samples[j-1][0] if j else start
        b=samples[j+1][0] if j+1<len(samples) else p
        old=tangent
        tangent=_unit(_sub(b,a))
        side=_unit(_transport(side,old,tangent))
        if thumb_pad and j>=2:
            desired=_unit(_cross(thumb_pad,tangent))
            blend=min(1.,(j-1)/5.)
            side=_unit(_add(_mul(side,1.-blend),_mul(desired,blend)))
        pad=_cross(tangent,side)
        row=mesh.loop(_ring(p,side,pad,x,y,8))
        mesh.bridge(prev,row)
        prev=row
        frames.append((p,tangent,side,pad,x,y))
    mesh.faces.append(tuple(prev))
    return frames


def _nail(mesh,frames,thumb):
    # Shallow convex nail plate, rounded cuticle and short free edge.
    j=-3 if thumb else -5
    p,f,u,v,w,h=frames[j]
    origin=_point(p,(v,-h*(.936 if thumb else .914)),(f,.04 if thumb else .006))
    length=1.12 if thumb else 1.03*w/.7
    rows=[]
    for t,breadth in [(-.53,.29),(-.46,.7),(-.32,.95),(.16,1.),(.37,.94),(.47,.78),(.5,.46)]:
        top=_point(origin,(f,t*length),(v,.078*t*t*4.))
        def section(a):
            lateral=cos(a)*breadth
            return _point(top,(u,lateral*w*.74),(v,.159*lateral*lateral+.061*sin(a)))
        rows.append([section(k*tau/12) for k in range(12)])
    mesh.loft(rows)


def _band(mesh,frames):
    p,f,u,v,w,h=frames[1]
    rings=[]
    for x,extra in [(-.238,.005),(-.22,.063),(-.18,.095),(-.14,.107),
                    (.14,.107),(.18,.095),(.22,.063),(.238,.005),
                    (.217,-.145),(-.217,-.145)]:
        center=_point(p,(f,x))
        rings.append(mesh.loop(_ring(center,u,v,w+extra-.09*x,h+extra-.09*x,24)))
    for i in range(len(rings)):
        mesh.bridge(rings[i-1],rings[i])


def _hands(groups,pose,bare):
    skin=groups['hand']
    (at,f,u,v),sockets,thumb=_palm(skin,pose)
    for i,base in enumerate(sockets):
        root=_mean(skin.verts[j] for j in base)
        path=_finger(pose,i,root,f,u,v)
        frames=_digit(skin,base,path,f,u)
        if bare:
            _nail(groups['trim'],frames,False)
            if i==2:
                # The palm closes farther on a thin letter. The ring rests
                # against the base of that finger, just clear of the web.
                _band(groups['ring'],[frames[0]]+frames if pose=='letter' else frames)
    pts=list(_POSES[pose][4])
    if pose=='relaxed':
        pts[0]=(-.2,-2.3,4.95,1.44)
    thumb_dir={'letter':(0,0,-1),'support':(0,-1,0),'relaxed':(0,-.85,-.4)}[pose]
    frames=_digit(skin,thumb,[(p[:3],p[3]*.955,p[3]*.881) for p in pts],
                  u,_mul(f,-1),thumb_dir)
    if bare:
        _nail(groups['trim'],frames,True)
    skin.subdivide()
    # Subdivision pulls pads away from the support. Close the final millimetre
    # against the contact planes, leaving the thumb outside the right rim.
    if pose=='support':
        def contact(x,y,z):
            y-=.185*max(0.,min(1.,z*.35))
            z+=.14*max(0.,min(1.,1.-y*.55)) if z<-.18 else 0.
            return x,y,z
        for group in ('hand','trim','ring'):
            if group in groups:
                part=groups[group]
                part.verts=[contact(*p) for p in part.verts]
    elif pose=='letter':
        def contact(x,y,z):
            pressure=max(0.,min(1.,(x+1.)*.5))
            return x,y,z-pressure*(.081 if z>0 else -.084)
        for group in ('hand','trim','ring'):
            if group in groups:
                part=groups[group]
                part.verts=[contact(*p) for p in part.verts]
    return _point(at,(f,-9.1)),u

def _cord(mesh,path,ref,r,closed=False,sides=6):
    rings=[]
    for i,p in enumerate(path):
        a=path[i-1] if i or closed else p
        b=path[(i+1)%len(path)] if i+1<len(path) or closed else p
        f,u,v=_frame(_sub(b,a),ref)
        rings.append(_ring(p,u,v,r,r,sides))
    if closed:
        ids=[mesh.loop(row) for row in rings]
        for i in range(len(ids)):
            mesh.bridge(ids[i-1],ids[i])
    else:
        mesh.loft(rings)


def _cloth(groups,pose,wrist,radial,bare):
    f,u,v=_frame(_POSES[pose][3],radial)
    # Cuff and coat are fitted on independent profiles. Wrinkle ridges change
    # height and angle around the arm, with deeper gathering at the wrist.
    count=32
    angles=[tau*j/count for j in range(count)]
    def warp(a,d,amt):
        shift=amt*(.45*sin(3*a+.28*d)+.44*cos(a-.44*d))
        return _point(wrist,(f,d+shift),(u,.002*d*d),(v,.001*d*d))
    def surface(d,w,h,amt,a):
        fold=amt*(.16*cos(a*7+.19*d)+.14*sin(a*4-.25*d)+.1*sin(10*a-.07*d))
        return _point(warp(a,d,amt),(u,(w+fold)*cos(a)),(v,(h+fold)*sin(a)))
    def garment(key,profile):
        groups[key].loft([[surface(d,w,h,amp,a) for a in angles] for d,w,h,amp in profile])
    garment('sleeve',[(-42.,6.2,5.9,.35),(-38.,6.08,5.7,.43),(-29.,5.86,5.48,.48),
            (-22.,5.57,5.15,.4),(-18.,5.46,4.94,.59),(-16.1,5.53,4.8,.72),
            (-14.7,5.58,4.95,.85),(-13.7,5.38,4.82,.82),(-12.8,5.05,4.55,.83),
            (-12.1,5.,4.51,.76),(-11.6,5.19,4.66,.86),(-11.,5.37,4.76,.92),
            (-10.4,5.35,4.79,.92),(-9.6,5.1,4.52,.79),(-8.8,4.74,4.27,.63),
            (-8.3,4.85,4.41,.64),(-7.9,5.06,4.45,.62),(-7.4,5.12,4.51,.55),
            (-6.9,5.,4.45,.45),(-6.36,4.7,4.2,.36),(-5.86,4.36,3.93,.18),
            (-5.35,3.54,3.12,.08)])
    garment('cuff',[(-6.05,3.66,3.24,0),(-5.94,4.22,3.66,0),(-5.83,4.42,3.91,0),
            (-5.65,4.44,3.92,0),(-5.44,4.37,3.83,0),(-4.45,4.23,3.7,0),
            (-2.1,3.95,3.36,0),(-1.51,3.88,3.31,0),(-1.31,3.91,3.33,0),
            (-1.18,3.86,3.28,0),(-1.11,3.27,2.74,0)])
    garment('seam',[(-1.26,3.45,2.84,0),(-1.04,3.6,2.93,0),(-.54,3.49,2.83,0),
            (-.3,3.46,2.79,0),(-.185,3.39,2.73,0),(-.125,3.1,2.42,0)])
    for d,w,h in ((-5.37,4.36,3.82),(-1.65,3.9,3.32)):
        _cord(groups['seam'],[surface(d,w,h,0,a) for a in angles],f,.044,True)
    # One overlap with a stitched return. Buttons sit tangent to the band.
    from math import atan2
    a=atan2(v[2],u[2])+.35
    def cuff(d,ang):
        extra=(-d-1.6)*.135
        return surface(d,3.94+extra,3.36+extra,0,ang)
    _cord(groups['seam'],[cuff(-5.52+.4*i,a-.26) for i in range(11)],u,.064)
    for d in (-4.48,-2.48):
        p=cuff(d,a)
        axis,horiz,vert=_frame(_add(_mul(u,cos(a)),_mul(v,sin(a))),f)
        profile=[(-.1,.36),(.015,.53),(.095,.57),(.172,.565),(.22,.5),(.21,.41),(.167,.35)]
        groups['brass'].loft([_ring(_point(p,(axis,k)),horiz,vert,r,r,16) for k,r in profile])
        for j in (-1,1):
            q=_point(p,(axis,.168),(vert,.132*j))
            groups['seam'].loft([_ring(_point(q,(axis,k)),horiz,vert,r,r,8)
                                 for k,r in ((-.06,.076),(.012,.074),(.032,.055))])
    if not bare:
        # Raised welt at the glove opening and curved double row of stitching.
        garment('hand',[(-.51,3.06,2.47,0),(-.32,3.28,2.65,0),(.02,3.31,2.72,0),
                        (.33,3.22,2.56,0),(.79,3.12,2.44,0),(1.13,2.83,2.23,0)])
        for d,w,h in ((.25,3.26,2.59),(.58,3.2,2.53)):
            _cord(groups['seam'],[surface(d,w,h,0,a) for a in angles],f,.048,True)


def build(pose,bare=True):
    """Return material-indexed buffers in cm, before UE axis/winding conversion."""
    if pose not in _POSES:
        raise ValueError('Unknown clerk pose: '+str(pose))
    keys=('hand','cuff','sleeve','seam','brass')+(('trim','ring') if bare else ())
    groups={name:_Mesh() for name in keys}
    wrist,radial=_hands(groups,pose,bare)
    _cloth(groups,pose,wrist,radial,bare)
    return {name:mesh.data() for name,mesh in groups.items()}

