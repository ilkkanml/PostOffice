# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the silhouette suggest individual loose envelopes with one mesh per pile?
"""Geometry in 22 x 11.2 cm stationery units, returned in the original cube's local space."""
from math import sin,cos,radians,hypot
from random import Random

ROOT='/Game/Night/LooseMail'
# Name, number of independent profiles, representative height, number of bundles.
TIERS=(('Tall',8,146.,98),('Half',4,52.,40),('Low',3,13.,12),('Last',1,1.,0))


def profile(n,room,lane,index):
    """Select a stable profile for each address, including when a letter is returned."""
    tier=0 if n>=390 else 1 if n>=122 else 2 if n>=12 else 3
    k=hash((room,lane,index,7321))%TIERS[tier][1]
    return tier,k


class Surface:
    """Independent face vertices provide sharp creases and one UV strip per packet."""
    def __init__(self):
        self.vertices=[]
        self.triangles=[]
        self.normals=[]
        self.uv=[]
        self.attributes=[]

    def quad(self,points,seed,sheets):
        a,b,_,d=points
        x,y,z=(p-q for p,q in zip(b,a))
        i,j,k=(p-q for p,q in zip(d,a))
        norm=(y*k-z*j,z*i-x*k,x*j-y*i)
        length=hypot(*norm)
        assert length>1.e-7
        self.normals.extend([tuple(v/length for v in norm)]*4)
        offset=len(self.vertices)
        self.vertices.extend(points)
        # UE considers the clockwise winding front-facing.
        self.triangles.extend(((offset,offset+2,offset+1),(offset,offset+3,offset+2)))
        self.uv.extend(((0,0),(1,0),(1,1),(0,1)))
        self.attributes.extend([(seed,sheets)]*4)

    def packet(self,low,high,seed,sheets):
        for a in range(len(low)):
            b=(a+1)%len(low)
            self.quad((low[a],low[b],high[b],high[a]),seed,sheets)
        if len(low)==6:
            panels=((0,1,4,5),(1,2,3,4))
        else:
            panels=((0,1,2,3),)
        for ids in panels:
            self.quad([high[i] for i in ids],seed,0.)
            self.quad([low[i] for i in reversed(ids)],seed,-1.)


def geometry(tier,variant,distant=False):
    """Several envelopes form a packet. Fine layers peek out from its uneven edges."""
    rng=Random(9024+variant*444+tier*31)
    _,_,height,divisions=TIERS[tier]
    mesh=Surface()
    phase=rng.random()*6.28
    warp=rng.random()*6.28
    if distant:
        divisions=max(1,round(divisions*.58))
    pieces=[]
    if tier==3:
        pieces=[(1.,False)]
    else:
        # Isolated thin sheets catch the light between randomly sized, compressed groups.
        for k in range(divisions):
            pieces.append((rng.uniform(.34,1.54)*height/divisions,False))
            if rng.random()<(.09 if distant else .22):
                pieces.append((rng.uniform(.16,.29),True))
        pieces.extend((rng.uniform(.16,.24),True) for _ in range(2 if distant else rng.randint(5,7)))
    fine=not distant and tier!=3
    xy=((-1,-1),(0,-1),(1,-1),(1,1),(0,1),(-1,1)) if fine else ((-1,-1),(1,-1),(1,1),(-1,1))
    total=sum(w for w,_ in pieces)
    bottom=0.
    waves=[0.]*len(xy)
    for k,(weight,thin) in enumerate(pieces):
        t=bottom/total
        end=(bottom+weight)/total
        settle=sin(t*3.14159)
        jitter=1. if thin else .44
        cx=.70*settle*sin(7.*t+phase)+rng.uniform(-.94,.94)*jitter
        cy=.53*settle*cos(10.*t+warp)+rng.uniform(-.83,.83)*jitter
        turn=radians(1.9*sin(16.*t+phase)+rng.uniform(-5.2,5.2)*jitter)
        hw=rng.uniform(10.48,10.96)
        hd=rng.uniform(5.25,5.59)
        if tier==3:
            hw,hd,cx,cy,turn=10.75,5.45,0.,0.,0.
        if thin:
            cx+=rng.choice((-1,1))*.55
        s,c=sin(turn),cos(turn)
        seed=rng.random()
        # The same warped boundary joins the two packets. A small overlap closes
        # grazing gaps at their common edge while leaving the overhang exposed.
        lift=rng.choice((0,2,3,5) if fine else (0,1,2,3))
        slope=.19*sin(t*32.+phase)+rng.uniform(-.085,.085)
        bow=rng.uniform(-.11,.16)
        low,high=[],[]
        for a,(sx,sy) in enumerate(xy):
            x=hw*sx
            y=hd*sy
            px=max(-12.14,min(12.14,cx+x*c-y*s))
            py=max(-6.81,min(6.81,cy+x*s+y*c))
            x0=px*100/22
            y0=py*100/11.2
            last=waves[a]
            rise=slope*sx+bow*sy+(.17 if a==lift else 0.)-.12*(1-abs(sx))
            if thin:
                rise=last+(.145 if a==lift else -.028)
            rise=max(last-weight*height/total*.6,min(.33,rise))
            if k==len(pieces)-1:
                rise=0.
            waves[a]=max(-.30,min(rise,(1.-end)*height*.56))
            lo=max(0.,t+(last-(.023 if k else 0.))/height)
            hi=min(1.,end+waves[a]/height)
            assert hi>lo
            low.append((x0,y0,(lo-.5)*100.))
            high.append((x0,y0,(hi-.5)*100.))
        mesh.packet(low,high,seed,1 if thin else max(1,round(weight*height/total/.24)))
        bottom+=weight
    return mesh


# Corner rise in centimetres converted to the top sheet's 0.15 cm scale below.
# Keep the entire upper-right postage quadrant (+X, -Y) undisturbed.
CORNERS=((-1,-1,.69),(-1,1,.93),(1,1,.76),(-1,1,.46))


def loose_corner(variant, corners=CORNERS):
    """Bend a free corner of the existing print. UVs match the engine cube top."""
    sx,sy,amount=corners[variant]
    g=Surface()
    def cuts(sign,steps):
        return sorted(v if sign<0 else 1.-v for v in steps)
    xs=cuts(sx,(0,.06,.145,.24,.37,1))
    ys=cuts(sy,(0,.12,.27,.44,.70,1))

    def point(x,y,up):
        dx=(x if sx<0 else 1.-x)*22.
        dy=(y if sy<0 else 1.-y)*11.2
        t=max(0.,1.-dx/7.3-dy/6.4)
        bend=amount*t*t
        return ((x-.5)*100.-sx*bend*.31,(y-.5)*100.-sy*bend*.46,
                (up-.5)*100.+bend*100./.15)

    def panel(coords):
        g.quad([point(*v) for v in coords],0.,0.)
        g.uv[-4:]=[(x+(1.-2*x)*.006*(1-up),y+(1.-2*y)*.009*(1-up))
                   for x,y,up in coords]
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(ys,ys[1:]):
            panel(((a,c,1),(b,c,1),(b,d,1),(a,d,1)))
            panel(((a,d,0),(b,d,0),(b,c,0),(a,c,0)))
        panel(((a,0,0),(b,0,0),(b,0,1),(a,0,1)))
        panel(((b,1,0),(a,1,0),(a,1,1),(b,1,1)))
    for c,d in zip(ys,ys[1:]):
        panel(((0,d,0),(0,c,0),(0,c,1),(0,d,1)))
        panel(((1,c,0),(1,d,0),(1,d,1),(1,c,1)))
    return g
