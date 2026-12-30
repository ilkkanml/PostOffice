# PROTOTYPE - NOT FOR PRODUCTION
# Question: Do both articulated vacuum shoes follow the very same moving load?
"""Unit-free timing and centimetre geometry shared by Blender and the runtime."""
import math


def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def point(p,yaw,x,y,z):
    a=math.radians(yaw)
    c,s=math.cos(a),math.sin(a)
    return (p[0]+x*c-y*s,p[1]+x*s+y*c,z)


def blend(p,q,t):
    return tuple(a+(b-a)*t for a,b in zip(p,q))


def reach(p,q):
    x,y,z=(b-a for a,b in zip(p,q))
    return math.degrees(math.atan2(y,x)),math.degrees(math.atan2(z,math.hypot(x,y))),math.dist(p,q)/20.


def sample(mail,xy,yaw,base,count,station,angle,t,inbound):
    """Lift straight off the stop, pass above the back rail, lower vertically."""
    home=point(xy,yaw,-7 if mail else 0,0,46+.2*base if mail else 28+6*base)
    h=(.2 if mail else 6)*count
    t=t if inbound else 1.-t
    swing=ease((t-.31)/.38)
    # Keep the glass head outside the travel arc. Cases pass the 53 cm crosspiece.
    crest=max(56.,home[2]+9,station[2]+8)
    z=station[2]+(crest-station[2])*ease((t-.16)/.19)+(home[2]-crest)*ease((t-.65)/.19)
    x,y,_=blend(station,home,swing)
    bottom=(x,y,z)
    turn=math.remainder(angle-yaw,360.)
    heading=yaw+turn*(1.-swing)
    clamp=ease(t/.16)*ease((1.-t)/.16)
    arms=[]
    for sign in (-1,1):
        # Keep the mechanism folded beyond the side cover until the lift starts.
        shoulder=point(xy,yaw,12.5,sign*16.,43.)
        rest=point(xy,yaw,18.8 if mail else 4.,sign*(15.4 if mail else 12.9),28.8 if mail else 32.7)
        # Hold the same two points on the lid during label rotation.
        pad=point(bottom,heading,0,sign*(6.35 if mail else 5.9),z+h)
        # Retract the shoes before slewing over the tray.
        shoe=blend(rest,pad,clamp)
        rise=math.sin(math.pi*clamp)
        shoe=point(shoe,yaw,0,sign*rise*9,shoe[2]+rise*max(14.,(pad[2]-rest[2])*.52))
        wrist=(*shoe[:2],shoe[2]+3.1)
        fold=point(xy,yaw,2.4 if mail else .39,sign*(17.91 if mail else 20.74),32.4 if mail else 37.35)
        # Keep each elbow outside the head and above the payload while loaded.
        ex,ey,_=blend(shoulder,wrist,.60)
        stagger=sign*4.*max(0.,-math.cos(math.radians(heading-yaw)))
        raised=point((ex,ey),yaw,0,sign*10.,max(53.,wrist[2]+8.+stagger))
        elbow=blend(fold,raised,clamp)
        arms.append((shoulder,elbow,wrist,shoe))
    return bottom,heading,arms

