# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the clerk see her coat and her own stride rather than the template mannequin?
"""Tailored surface buffers, centimetres in the pawn's floor frame. No engine dependency."""
from math import cos, sin, tau, sqrt, copysign, exp


def _sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def _cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def _unit(v):
    n=sqrt(sum(x*x for x in v))
    return tuple(x/n for x in v)


def _pow(v,p):
    return copysign(abs(v)**p,v)


def _mix(a,b,t):
    return [x+(y-x)*t for x,y in zip(a,b)]


class _Cut:
    def __init__(self):
        self.groups={}

    def surface(self,key,rows,wrap=True,caps=True):
        # Winding: azimuth x increasing station. End rings are split for flat caps.
        g=self.groups.setdefault(key,dict(vertices=[],triangles=[]))
        v,t=g['vertices'],g['triangles']
        n=len(rows[0])
        for j,row in enumerate(rows):
            i=len(v)
            v.extend(row)
            if j:
                for a in range(n if wrap else n-1):
                    b=(a+1)%n
                    t.extend(((i-n+a,i-n+b,i+a),(i+a,i-n+b,i+b)))
        if caps:
            for row in (list(reversed(rows[0])),rows[-1]):
                i=len(v)
                v.append(tuple(sum(x)/n for x in zip(*row)))
                v.extend(row)
                t.extend((i,i+1+a,i+1+(a+1)%n) for a in range(n))

    def cord(self,key,pts,r=.07,n=5):
        rows=[]
        ref=(0,0,1)
        for i,p in enumerate(pts):
            axis=_unit(_sub(pts[min(len(pts)-1,i+1)],pts[max(i-1,0)]))
            if abs(sum(x*y for x,y in zip(axis,ref)))>.995:
                ref=(1,0,0) if abs(axis[0])<.7 else (0,1,0)
            u=_unit(_cross(axis,ref))
            ref=_cross(u,axis)
            rows.append([tuple(p[m]+r*(cos(a*tau/n)*ref[m]+sin(a*tau/n)*u[m])
                               for m in range(3)) for a in range(n)])
        self.surface(key,rows)

    def patch(self,key,grid):
        # Intentional open sheet overlay, front faces point along +X.
        self.surface(key,grid,False,False)

    def button(self,x,y,z,r):
        rings=[(-.04,.77),(.07,.99),(.15,.98),(.21,.8),(.25,.42),(.26,.15)]
        self.surface('brass',[[(x+dx,y+r*s*cos(tau*i/16),z+r*s*sin(tau*i/16))
                                for i in range(16)] for dx,s in rings])


# Height, depth, half-width and forward shift, from hem to collar.
_COAT=[(83,11.9,20.2,-1.3),(83.5,12.1,20.3,-1.3),(85,12.,20.1,-1.25),
       (91,12.25,20.6,-1.2),(98,12.5,20.7,-1.4),(103,12.,19.5,-1.3),
       (108,11.2,18.1,-1.2),(111,10.7,17,-1.),(114,10.2,16.3,-.9),
       (117,10.25,16.3,-.84),(121,10.55,16.8,-.7),(125,11.25,17.5,-.45),
       (128,11.7,18.,-.28),(131,11.6,18.45,-.18),(134,11.1,18.75,-.27),
       (138,10.65,19.1,-.46),(141,10.22,19.75,-.78),(143,9.65,20.,-1.1),
       (145,8.6,18.4,-1.2),(146.5,7.8,14.,-1.28),(148,6.95,9.7,-1.28),
       (149,6.7,7.6,-1.28)]


def _drape(y,z):
    d=.075*sin(.91*y+.19*z)+.07*sin(.41*y-.31*z)
    d+=.22*cos(z*.94+.36*abs(y))*exp(-((z-113)/5)**2)
    d+=.16*cos(y*1.7+.04*z)*exp(-((z-87)/6)**2)
    return d


def _front(y,z,h=0.):
    for a,b in zip(_COAT,_COAT[1:]):
        if z<=b[0]:
            _,rx,ry,x=_mix(a,b,(z-a[0])/(b[0]-a[0]))
            return x+rx*max(0.,1.-abs(y/ry)**2.36)**(1./2.36)+_drape(y,z)+h
    raise ValueError(z)


def _panel(c,key,stations,h,count=9):
    # Position the panel in the locally curved coat surface.
    rows=[]
    for z,y0,y1 in stations:
        row=[]
        for i in range(count):
            y=y0+(y1-y0)*i/(count-1)
            row.append((_front(y,z,h),y,z))
        rows.append(row)
    c.patch(key,rows)
    return rows


def _badge(u,v,d=0.):
    # u = observer's right, v = down. Sleeve-side edge follows the chest.
    return 11.48+2.30*(u-.5)+2.21*(v-.5)+d,-13.6+8.2*u,138.75-5.2*v-.36*u


BADGE=tuple(_badge(u,v,.08) for u,v in ((0,0),(1,0),(1,1),(0,1)))


def _body(c):
    rings=[]
    for z,rx,ry,x in _COAT:
        row=[]
        for i in range(48):
            a=tau*i/48
            w=_pow(cos(a),2./2.36)
            y=ry*_pow(sin(a),2./2.36)
            row.append((x+rx*w+_drape(y,z)*abs(w),y,z))
        rings.append(row)
    c.surface('sleeve',rings)
    _panel(c,'cuff',[(122,-.25,.25),(125,-1.8,1.8),(130,-3.,3.),(134,-4.,4.),
                     (138,-5.75,5.75),(142,-6.6,6.6),(145,-6.4,6.4),(148,-5.5,5.5)],.26)
    _panel(c,'seam',[(83,-1.3,-.93),(91,-.84,-.47),(98,-.3,.07),(103,.23,.60),
                     (108,.59,.96),(112,.92,1.29),(118,1.13,1.5),(122,.26,.63)],.23,3)
    for z in (91.5,101.,110.5,120.):
        y=1.1+.04*(z-120)
        c.button(_front(y,z,.32),y,z,.85)
    for s in (-1,1):
        def side(key,r,h,count=8):
            return _panel(c,key,[(z,min(s*a,s*b),max(s*a,s*b)) for z,a,b in r],h,count)
        lapel=side('lapel',[(120,.2,.66),(123,.75,2.65),(126,1.48,4.84),
                   (130,2.52,7.7),(133,3.7,9.97),(135,4.34,11.6),(137,4.9,12.4),
                   (138,5.15,11.84),(139,5.3,8.49),(140,5.55,9.3),(141,5.74,10.61),
                   (143,5.9,9.8),(145,6.,8.61),(147,6.,7.1)],.52)
        c.cord('seam',[row[0 if s<0 else -1] for row in lapel],.085)
        side('cuff',[(137,4.65,4.95),(139,3.4,5.25),(141,2.12,5.74),
                     (144,.49,5.96),(147,.33,5.94),(148,1.,5.8)],.72)
        side('lapel',[(96,5.6,15.82),(97,5.3,16.4),(99,5.3,16.44),(99.4,5.4,16.25)],.34,12)
        pocket=[(.0,5.6+10.4*i/15,99.4-.17*i) for i in range(16)]
        c.cord('seam',[(_front(s*y,z,.39),s*y,z) for _,y,z in pocket],.10)
        dart=[]
        for z,_,_,_ in _COAT[1:-4]:
            y=s*(9.12+.12*abs(z-113))
            dart.append((_front(y,z,.086),y,z))
        c.cord('lapel',dart,.064)
    c.patch('id',[[_badge(u,v) for u in (0,1)] for v in (1,0)])
    border=[(-.014,-.02),(1.014,-.02),(1.014,1.02),(-.014,1.02),(-.014,-.02)]
    c.cord('brass',[_badge(u,v) for u,v in border],.125,8)
    c.patch('ink',[[_badge(u,v,.02) for u in (.37,.63)] for v in (.05,-.21)])
    c.cord('brass',[_badge(u,-.04,.16) for u in (.4,.6)],.095,8)


# Upper and lower sections meet in a rotating overlap behind the knee fold.
_UPPER=[(45.9,4.75,4.73,-.1),(46.81,5.45,5.51,.0),(48.4,6.04,6.09,.08),
        (50.3,6.42,6.40,.29),(51.7,6.34,6.46,.32),(53.1,6.2,6.51,.34),
        (54.3,6.7,6.74,.32),(56.1,6.58,6.8,.26),(58,6.86,6.97,.22),
        (62,7.01,7.31,.12),(69,7.65,7.95,.0),(77,8.59,8.76,-.26),
        (84,9.78,9.66,-.52),(88,10.62,10.02,-.77),(93,11.03,10.06,-.92),
        (96,10.32,9.67,-.96)]
_SHIN=[(7.7,6.71,5.66,.0),(8.04,6.86,5.69,.0),(8.64,6.93,5.73,.0),
       (10.1,6.71,5.66,.0),(11.15,6.95,5.76,.14),(12.31,6.57,5.52,.06),
       (13.6,6.68,5.72,-.05),(14.19,6.21,5.36,-.16),(15.87,6.47,5.43,-.34),
       (18.1,5.94,5.36,-.53),(21,5.97,5.38,-.72),(28,6.23,5.62,-.96),
       (33,6.47,5.83,-1.0),(37,6.43,5.97,-.84),(42,6.18,5.86,-.26),
       (45,6.12,5.83,-.12),(47,6.,5.85,.03),(48.3,5.78,5.67,.09),
       (50.9,5.3,5.31,.0),(52,4.82,4.9,.0)]


def _trouser(c,s,shin):
    rows=[]
    for z,rx,ry,x in (_SHIN if shin else _UPPER):
        row=[]
        for i in range(24):
            a=i*tau/24
            crease=.28*max(cos(a),0.)**90+.15*max(-cos(a),0.)**70
            pleat=.16*sin(a*5.+z*.045+s)+.07*cos(a*8.+.14*z)
            ridge=.52*cos(z*1.9+2.25*sin(a)+.26*s)*exp(-((z-52)/4.5)**2)
            ridge+=.44*sin(z*2.6+3.*cos(a)+.66*s)*exp(-((z-13)/4.)**2)
            edge=max(0.,1.-(z-8.)/6.)
            row.append((x+(rx+crease+pleat+ridge)*cos(a),
                        s*10.+(ry+.38*pleat+.36*ridge)*sin(a),
                        z+edge*(.98*cos(a)-.4*sin(a))))
        rows.append(row)
    c.surface('pants',rows)
    side=[r[6 if s>0 else 18] for r in rows]
    c.cord('seam',side,.074)
    if shin:
        c.cord('seam',rows[2]+rows[2][:1],.087)


# Perimeter, counter-clockwise viewed from overhead, toe at +X.
_SOLE=[(19.6,.1),(19.38,1.84),(18.57,3.18),(16.12,4.4),(12.75,5.1),
       (9.94,5.16),(7.1,4.86),(4.5,4.28),(1.91,3.97),(-1.98,4.13),
       (-4.1,3.89),(-5.87,3.21),(-6.68,1.81),(-6.98,0),(-6.65,-1.72),
       (-5.79,-3.24),(-3.71,-4.08),(-1.,-4.13),(3.,-4.13),(6.46,-4.67),
       (10.,-5.18),(13.21,-5.01),(16.00,-4.46),(17.96,-3.43),(19.16,-2.04)]


def _shoe(c,s):
    def at(x,y,z):
        return x,s*10.+y+s*x*.054,z

    def edge(scale,dz):
        out=[]
        for a,b in _SOLE:
            x=(a-5.)*scale+5.
            y=b*scale
            lift=1.72*max(0,min(1,(7-x)/8))+.77*max(0,(x-14.)/5.6)**2
            out.append(at(x,y,dz+lift))
        return out
    c.surface('sole',[edge(k,z) for k,z in ((.974,0.),(1,.21),(1,.96),(.989,1.25))])
    heel=[(2.5,-3.9),(2.5,3.86),(-1.,4.02),(-4.6,3.54),(-5.97,2.83),(-6.65,1.4),
          (-6.77,0.),(-6.55,-1.7),(-5.78,-2.94),(-4.11,-3.65),(-1.9,-3.91)]
    if s<0:
        # Worn outside-rear corner of Gülseren's left heel, also visible on the outsole.
        heel[7:10]=[(-6.58,-.51),(-3.48,-3.73)]
    c.surface('sole',[[at((x+2)*k-2,y*k,z) for x,y in heel]
                      for z,k in ((0.,.93),(.19,.994),(1.96,1.),(2.3,.955))])
    welt=edge(.985,1.29)
    c.cord('seam',welt+welt[:1],.112,6)
    upper=[edge(.956,1.21),edge(.95,1.42)]
    for k,h in ((.934,2.23),(.887,2.98),(.784,3.78),(.58,4.39),(.35,4.67)):
        row=[]
        for a,b in _SOLE:
            x=(a-5)*k+5.
            y=b*k
            z=h+max(0.,min(1.,(14.-x)/8.))*(h*.87)+.59*max(0.,(x-13)/5)**2
            row.append(at(x,y,z))
        upper.append(row)
    c.surface('shoe',upper)
    ankle=[]
    for z,dx,rx,ry in ((3.37,1.6,7.58,3.87),(5.1,1.44,7.32,3.72),
                       (6.98,1.04,6.54,3.63),(8.55,.58,5.41,3.6),
                       (10.6,.04,4.81,3.56),(11.,0.,4.73,3.43)):
        ankle.append([at(dx+rx*cos(i*tau/24),ry*sin(i*tau/24),z)
                      for i in range(24)])
    c.surface('shoe',ankle)
    # Sample the actual vamp instead of approximating the tongue with a plane.
    # This leaves the laces on the leather through the rounded instep.
    surface=c.groups['shoe']
    verts=surface['vertices']
    def inset(x,y,thickness):
        x,y,_=at(x,y,0.)
        top=0.
        for a,b,d in surface['triangles']:
            ax,ay,az=verts[a]
            bx,by,bz=verts[b]
            dx,dy,dz=verts[d]
            if x<min(ax,bx,dx) or x>max(ax,bx,dx) or y<min(ay,by,dy) or y>max(ay,by,dy):
                continue
            area=(bx-ax)*(dy-ay)-(by-ay)*(dx-ax)
            if area<=0.:
                continue
            u=((x-ax)*(dy-ay)-(y-ay)*(dx-ax))/area
            v=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/area
            if min(u,v,1-u-v)>=-1.e-7:
                top=max(top,az+u*(bz-az)+v*(dz-az))
        if not top:
            raise ValueError('Unattached shoe detail')
        return x,y,top+thickness
    c.cord('seam',[inset(13.85-.25*(y/8.)**2,y/2.,.036) for y in range(-8,9)],.069)
    c.cord('sole',ankle[-2]+ankle[-2][:1],.13)
    for i in range(4):
        x=6.6+1.21*i
        for side in (-1,1):
            c.cord('sole',[inset(x+.92*t,side*(1.9-3.8*t),
                                  .06+(.155*sin(t*3.14159)**6 if side>0 else 0.))
                           for t in (0.,.125,.25,.375,.5,.625,.75,.875,1.)],.138,6)


def build(part):
    """Build one bind-pose section. Pivot at z=91,49,8 and y=+/-10 for right/left."""
    c=_Cut()
    if part=='body':
        _body(c)
    elif part in ('left','right','leftShin','rightShin','leftShoe','rightShoe'):
        side=1 if part.startswith('right') else -1
        if part.endswith('Shoe'):
            _shoe(c,side)
        else:
            _trouser(c,side,part.endswith('Shin'))
    else:
        raise ValueError(part)
    return c.groups
