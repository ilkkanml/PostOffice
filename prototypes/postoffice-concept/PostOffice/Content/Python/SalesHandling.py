# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the real cassette batch stay between the grippers at all three stops?
"""Visual sampling of a SalesCourier. No timers, inventory or routes live here."""
import math
from FloorPlan import point
from ShiftTillArt import TRAY


def _facing(xy,port):
    """The receiver sits behind the head. Back the rack towards the port."""
    return math.degrees(math.atan2(xy[1]-port[1],xy[0]-port[0]))


def _turn(start,end,t):
    t=max(0.,min(1.,t))
    return start+math.remainder(end-start,360.)*t*t*(3.-2.*t)


def _approach(d,port,reach):
    """Fold the turn into the last 85 cm of the path, even on a bent approach."""
    route=d['route']
    if not route:
        return 0.,_facing(d['pos'],port)
    end=route[-1]
    distance=math.dist(d['pos'],end)
    if distance>reach+85.:
        return distance,d['yaw']
    distance=math.dist(d['pos'],route[0])+sum(math.dist(a,b) for a,b in zip(route,route[1:]))
    return distance,_turn(d['yaw'],_facing(end,port),1.-(distance-reach)/85.)


def _available(c,key):
    """Preview the same sealed prefix as Trade.pickup without issuing any slip."""
    count=0
    for box in c.trade.data['out'].get(key,()):
        if count>=c.value('seller') or box['bag'] or not box['sealed']:
            break
        count+=1
    return count


class Handling:
    def __init__(self):
        self.exit=None
        self.paused=None
        self.progress=0.

    def pose(self,c,d,swap,till):
        """Return body yaw and optional (port bottom, angle, time, inbound, quantity)."""
        mode=d['mode']
        xy=d['pos']
        key=d['origin']
        yaw=d['yaw']
        transfer=None
        if mode!='load':
            self.paused=None
            self.progress=0.
        if mode=='sell':
            _,yaw=_approach(d,TRAY,0.)
        elif mode=='unload' and d['slips']:
            yaw=_facing(xy,TRAY)
            transfer=TRAY,90.,1.-d['pause']/swap,False,len(d['slips'])
        elif mode in ('empty','case','load'):
            frame=c.floor._frames[key]
            station=c.floor.pose(key,'case')
            if station:
                bottom=(*station[:2],82.)
                unit=c.floor.plan(key)['units']['case']
                if d['empty']:
                    # Park returns beside the live drawer, including mirrored lanes.
                    bottom=frame.world(*point(unit,-16.5,0.),82.17)
                near,yaw=_approach(d,bottom,65. if d['empty'] else 0.)
                if mode=='load':
                    count=_available(c,key)
                    if not c.factory.powered(frame.n):
                        # The live courier may poll the grid on a repeating .25s
                        # delay. Hold the pose instead of repeatedly snatching.
                        self.paused=(self.progress,max(.001,d['pause']))
                    elif self.paused:
                        t,span=self.paused
                        self.progress=max(t,1.-(1.-t)*d['pause']/span)
                    else:
                        self.progress=1.-d['pause']/swap
                    if count and (self.progress or c.factory.powered(frame.n)):
                        angle=frame.angle(unit[2])
                        transfer=bottom,angle,self.progress,True,count
                elif d['empty'] and near<65.:
                    angle=frame.angle(unit[2])
                    transfer=bottom,angle,1.-near/65.,False,d['empty']
        # A receipt is paid at the till, then its empty shell is pulled off
        # the tray on the first 60 cm of the return journey.
        if (mode=='empty' or mode=='wait' and d.get('resume')=='empty') and d['empty'] and not transfer:
            left=math.dist(xy,till)
            if left<60.:
                yaw=_facing(xy,TRAY)
                transfer=TRAY,90.,left/60.,True,d['empty']
        if transfer:
            self.exit=tuple(xy),yaw
        elif self.exit:
            previous,bearing=self.exit
            distance=math.dist(xy,previous)
            yaw=_turn(bearing,yaw,distance/55.)
            if distance>=55.:
                self.exit=None
        return yaw,transfer
