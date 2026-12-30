# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can two knee hinges hold a shoe against the floor during a stride?
"""Local X faces the counter. Y points right. Z is vertical in centimetres."""
import math

def rotate(p,pitch,roll):
    """UE roll and pitch, before the common rotation around the waist."""
    a,b=math.radians(pitch),math.radians(roll)
    x,y,z=p
    y,z=y*math.cos(b)+z*math.sin(b),z*math.cos(b)-y*math.sin(b)
    return x*math.cos(a)-z*math.sin(a),y,x*math.sin(a)+z*math.cos(a)


def anchored(target,bind,pitch=0.,roll=0.):
    """Pivot a part authored in the shared standing pose about the given joint."""
    rot=rotate(bind,pitch,roll)
    return (tuple(x-y for x,y in zip(target,rot)),pitch,roll)


def stance(phase,weight,forward,side):
    """Two-bone solve in the plane of travel, with independent heel and toe roll."""
    w=min(1.,weight)
    drop=w*(4.5+1.35*math.cos(phase*2.))
    hips=90.5-drop
    parts={'body':((0.,0.,hips-91.),0.,0.)}
    for sign,name in ((-1,'left'),(1,'right')):
        t=(phase/math.pi+(1 if sign<0 else 0))%2.
        # Slow planted leg, faster return. Heel meets the floor ahead of the hip.
        sweep=1.-2*t if t<=1. else -math.cos(math.pi*(t-1.))
        lift=max(0.,-math.sin(math.pi*t))
        x=sign*1.9*(1.-w)+forward*w*(30.*sweep-3.*lift)
        y=sign*10.
        lateral=side*w*6.*sweep
        a=w*forward*(9.*max(0.,math.cos(math.pi*t))**6-
                     18.*max(0.,-math.cos(math.pi*t))**4)
        foot=8.+(7. if a>0 else 19.)*abs(math.sin(math.radians(a)))+10.*w*lift
        roll=-math.degrees(math.asin(lateral/83.))
        cs=math.cos(math.radians(roll))
        d=min(82.999,math.hypot(x,hips-foot)/cs)
        aim=math.atan2(x,hips-foot)
        thigh=math.degrees(aim+math.acos((42**2+d*d-41**2)/(84*d)))
        shin=math.degrees(aim-math.acos((41**2+d*d-42**2)/(82*d)))
        hip=(0.,y,hips)
        knee=tuple(p+s for p,s in zip(hip,rotate((0,0,-42.),thigh,roll)))
        ankle=tuple(p+s for p,s in zip(knee,rotate((0,0,-41.),shin,roll)))
        parts[name]=anchored(hip,(0.,y,91.),thigh,roll)
        parts[name+'Shin']=anchored(knee,(0.,y,49.),shin,roll)
        parts[name+'Shoe']=anchored(ankle,(0.,y,8.),a)
    return parts

