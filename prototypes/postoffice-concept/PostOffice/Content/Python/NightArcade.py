# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the double-height arcade conceal the route without obscuring the exits?
# Date: 2026-12-29
"""Twin stone naves and an empty bank of old postal windows."""
import math

def build(s,through=False,shift=False):
    b=s.box
    def arc(x,y,z,r,t,depth,mat='stone',perp=False,n=20):
        for i in range(n):
            angle=math.pi*(i+.5)/n
            advance=math.cos(angle)*r
            b((x if perp else x+advance,y+advance if perp else y,z+r*math.sin(angle)),
              (2*(r+t*.5)*math.tan(math.pi/(2*n))+.12,depth,t),mat,
              rot=(math.degrees(angle)-90,90 if perp else 0,0))
    # Front to back, 5 bays. Preserve wide passages on both sides of the arcade.
    b((940,-112,-14),(2470,1025,28),'terrazzo',solid=True)
    b((940,-112,681),(2470,1025,28),'plaster',solid=True)
    for y in (-610,386):
        if shift and y<0:
            for lo,hi in [(-285,1340),(1500,2165)]:
                b(((lo+hi)/2,y,335),(hi-lo,28,670),'plaster',solid=True)
            b((1420,y,455),(160,28,430),'plaster',solid=True)
        else:
            b((940,y,335),(2450,28,670),'plaster',solid=True)
    for x in (-274,2154):
        if through and x>0:
            for lo,hi in [(-606,-490),(-242,-33),(215,382)]:
                b((x,(lo+hi)/2,147),(28,hi-lo,294),'plaster',solid=True)
            b((x,-112,482),(28,988,376),'plaster',solid=True)
        else:
            b((x,-112,335),(28,988,670),'plaster',solid=True)
    for y in (-587,363):
        for z,h,d,m in [(36,72,14,'stone'),(11,22,20,'darkstone'),(76,8,24,'stone'),
                        (372,28,18,'teal'),(352,10,26,'darkstone'),(393,13,35,'stone'),
                        (408,16,23,'stone'),(594,28,30,'stone')]:
            if shift and y<0 and z<300:
                for lo,hi in [(-260,1340),(1500,2140)]:
                    b(((lo+hi)/2,y,z),(hi-lo,d,h),m)
            else:
                b((940,y,z),(2400,d,h),m)
    for y in (-535,-510,-228,-201,-75,-50,232,256):
        b((940,y,.11),(2398,10 if y%2 else 4,.19),'inlay')
    for i in range(6):
        x=-260+480*i
        for y in (-366,91):
            b((x,y,.24),(12,338,.12),'inlay')
        for y in (-581,-141,354):
            # Foot, shaft, stepped springer and cap of each pier.
            for z,wd,ht,m in [(12,96,24,'darkstone'),(58,84,70,'stone'),
                              (98,92,10,'darkstone'),(108,85,10,'stone'),
                              (239,69,252,'stone'),(370,77,10,'stone'),
                              (382,84,14,'darkstone'),(395,94,12,'stone'),(407,98,12,'stone')]:
                b((x,y,z),(wd,wd,ht),m,solid=ht>=70)
        for y,r in ((-361,218),(106.5,245)):
            arc(x,y,410,r,36,68,'stone',True,26)
            arc(x,y,410,r-20,7,55,'darkstone',True,26)
        if i==5:
            continue
        xx=x+240
        arc(xx,-141,410,240,42,62,n=26)
        arc(xx,-141,410,218,8,54,'stone',n=26)
        # Fine border and eight-pointed floor medallions, flush with the terrazzo.
        for y in (-366,91):
            for angle in (0,45):
                b((xx,y,.33),(68,68,.11),'inlay',rot=(0,angle,0))
                b((xx,y,.42),(39,39,.06),'goldtile',rot=(0,angle,0))
        for n in range(11):
            b((x+28+42*n,351.8,372),(13,4,13),'stone',rot=(45,0,0))
        # Wall and sill. Slender glass strips fill the arched head exactly.
        cut=shift and i==3
        b((xx,-577,324 if cut else 238),(271,18,130 if cut else 304),'ebony')
        b((xx,-565,319 if cut else 234),(254,8,120 if cut else 290),'frosted')
        b((xx,-560,258 if cut else 83),(278,42,12),'stone')
        for j in range(17):
            d=(j-8)*15.
            ht=math.sqrt(127.5**2-d*d)
            b((xx+d,-565,379+ht*.5),(15.05,8,ht+.15),'frosted')
        for sign in (-1,1):
            b((xx+sign*137,-562,233),(22,33,298),'stone')
            b((xx+sign*128,-548,233),(8,15,298),'ebony')
        for off in (-83,-42,0,42,83):
            b((xx+off,-555,319 if cut else 234),(4.3,11,120 if cut else 288),'iron')
        for z in (100,187,281,374):
            if cut and z<250:
                continue
            b((xx,-552,z),(256,13,6),'ebony')
        for j in range(1,6):
            angle=j*math.pi/6
            b((xx+62*math.cos(angle),-554,378+62*math.sin(angle)),(127,10,4),'iron',
              rot=(30*j,0,0))
        arc(xx,-560,378,139,22,31,'stone',n=23)
        arc(xx,-552,378,126,7,12,'ebony',n=23)
        s.light((xx,-518,258),'#91BFF5',[95,270,98,142,53][i],810,source=42)
        # Brass pendant on a chain.
        if i in (0,2,4):
            for z,d,h,m in [(533,2.7,267,'iron'),(404,21,9,'brass'),
                            (398,48,5,'iron'),(394,51,4,'brass'),
                            (388,40,9,'bulb'),(382,31,5,'bulb'),(378,16,4,'brass')]:
                s.cyl((xx,104,z),d,h,m)
            s.light((xx,104,367),'#FFD196',[63,0,92,0,31][i],735,source=17)
    # Timber service windows, separated from the locked far door.
    s.counter(460,314,90,702)
    for xx in (1180,1660):
        b((xx,334,162),(390,55,324),'walnut',solid=True)
        for z,h,d,m in [(10,20,74,'ebony'),(110,9,84,'darkstone'),(288,7,72,'oak'),(321,13,79,'ebony')]:
            b((xx,333,z),(395,d,h),m)
        for i in range(-1,2):
            x=xx+i*126
            b((x,301,196),(114,15,158),'ebony')
            b((x,292,196),(102,4,147),'glass')
            for j in range(7):
                b((x-43+j*14.3,287,196),(2,3,147),'iron')
            for z in (153,220,260):
                b((x,286,z),(105,4,2.5),'walnut')
            b((x,305,60),(114,8,64),'ebony')
            b((x,300,60),(104,5,54),'walnut')
    # Tall paneled entrance leaves and the single lit door down the public bay.
    for x,sign in [(2136,-1),(-256,1)]:
        if through and x>0:
            continue
        for y in (92,-362):
            b((x,y,170),(17,187,340),'ebony',solid=True)
            b((x+sign*10,y,155),(10,153,304),'walnut')
            for j in (-1,1):
                for z,h in [(62,91),(181,123)]:
                    b((x+sign*16,y+37*j,z),(6,64,h),'ebony')
                    b((x+sign*20,y+37*j,z),(4,54,h-10),'oak')
                b((x+sign*24,y+j*13,108),(6,3,28),'brass')
            b((x+sign*18,y,280),(5,147,46),'glass')
            for j in (-2,-1,0,1,2):
                b((x+sign*22,y+28*j,280),(8,3,48),'iron')
            b((x+sign*13,y,331),(28,192,16),'walnut')
            b((x+sign*23,y,217),(6,65,34),'ebony')
    if not through:
        s.text((2108,92,217),'01',21,180,'#D8B476')
        b((2109,92,1.1),(4,143,1.9),'bulb')
        s.light((2055,86,34),'#FFB367',9,212,source=6,shadow=False)
    s.light((1880,227,260),'#D4BB88',32,531,source=19)
    s.light((534,202,260),'#FFC176',36,484,source=13)
    s.light((-101,76,232),'#91B3DC',24,525,source=36,shadow=False)
