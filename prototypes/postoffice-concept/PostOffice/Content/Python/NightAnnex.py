# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a player read a winding empty office by light and material alone?
# Date: 2026-12-29
"""The night annex. All dimensions are in centimetres from the entrance."""

def fittings(s):
    """Shared architecture and light fixtures for the two night routes."""
    box, cyl, light = s.box, s.cyl, s.light
    # Build wall details in local coordinates. The local normal faces the visitor.
    def face(x,y,nx,ny):
        def part(u,v,z,w,d,h,mat,solid=False):
            size = (w,d,h) if ny else (d,w,h)
            box((x+ny*u+nx*v,y-nx*u+ny*v,z),size,mat,solid=solid)
        return part

    def wall(x,y,nx,ny,span):
        p=face(x,y,nx,ny)
        p(0,-10,156,span,20,312,'plaster',True)
        p(0,.6,69,span,1.4,138,'teal')
        for z,d,h,mat in [(7,4,14,'darkstone'),(15,3,2,'ebony'),(137,3,5,'oak'),
                          (140,2.7,1.4,'brass'),(302,6,6,'chalk'),(308,10,8,'chalk')]:
            p(0,d/2,z,span,d,h,mat)

    def door(x,y,nx,ny,code,yaw,leak=False):
        p=face(x,y,nx,ny)
        p(0,3,126,138,6,252,'ebony')
        p(0,7,108,105,3,215,'walnut')
        for a in [-1,1]:
            p(60*a,8,125,12,12,250,'oak')
            p(66*a,10,125,2,10,250,'walnut')
            p(55*a,12,124,2,6,248,'ebony')
            p(60*a,9,14,15,14,28,'darkstone')
            for z in (26,179):
                p(52*a,10,z,2,3,9,'brass')
        p(0,9,249,142,14,10,'oak')
        p(0,8,256,150,18,5,'walnut')
        p(0,7,232,103,6,24,'glass')
        p(0,9,218,116,10,7,'oak')
        p(0,10,156,83,4,95,'frosted' if leak else 'glass')
        for a in (-1,1):
            p(42*a,12,156,4,5,100,'oak')
            p(21*a,12,56,35,4,64,'ebony')
            p(21*a,14,56,31,3,59,'walnut')
            p(21*a,15.6,56,26,1,54,'oak')
        for z in (107,205):
            p(0,12,z,88,5,5,'oak')
        p(0,13,156,3,4,96,'oak')
        p(0,12,10,98,3,13,'brass')
        p(-43,12,95,7,4,20,'brass')
        p(-43,17,98,3,10,4,'brass')
        p(-36,22,98,16,3,3,'brass')
        p(0,15,157,35,4,22,'brass')
        p(0,17,157,32,1,19,'ebony')
        s.text((x+nx*18.5,y+ny*18.5,157),code,13,yaw,'#E6C488')
        if leak:
            p(0,16,1.4,99,.7,1.9,'bulb')
            light((x+nx*32,y+ny*32,8),'#FFD395',2.1,132,7,False)

    def glazing(x,y,nx,ny,n):
        p=face(x,y,nx,ny)
        width=n*89+8
        p(0,4,192,width,8,157,'ebony')
        p(0,11,113,width+8,25,6,'darkstone')
        for i in range(n):
            u=(i-(n-1)/2)*89
            p(u,8,192,82,4,142,'frosted' if i%3==1 else 'glass')
            p(u,12,223,85,6,6,'iron')
            for a in range(-3,4):
                p(u+10*a,11,170,1,2,96,'iron')
            p(u,13,171,82,3,1,'iron')
        for i in range(n+1):
            p((i-n/2)*89,10,191,6,8,150,'oak')
        for z in (118,266):
            p(0,11,z,width,10,7,'walnut')

    def strips(x,y,cd,color):
        box((x,y,306),(152,27,10),'iron')
        box((x,y,299),(153,30,4),'chalk')
        for k in (-1,1):
            box((x+72*k,y,293),(6,25,8),'darkstone')
            cyl((x,y+7*k,293),3.7,141,'tube' if cd else 'glass',rot=(90,0,0))
        if cd:
            light((x,y,268),color,cd,485,23)
    return face,wall,door,glazing,strips

def build(s):
    """Enclose a dogleg and an accessible circuit around the records room."""
    box, cyl, light = s.box, s.cyl, s.light
    face,wall,door,glazing,strips=fittings(s)
    # Main passage on the -Y side. The office island splits the far gallery.
    box((1110,295,-12),(2740,1060,24),'tile',solid=True)
    box((1110,295,324),(2740,1060,24),'plaster',solid=True)
    # Set into the floor, never a collision lip at the turn.
    for x,y,w,d in [(306,-7,1086,318),(955,295,210,990),(1540,-42,960,270),
                    (1540,671,960,210),(2230,295,420,990)]:
        box((x,y,.07),(w,d,.14),'terrazzo')
        if w>d:
            for side in (-1,1):
                box((x,y+side*(d/2-7),.17),(w,3,.07),'darkstone')
        else:
            for side in (-1,1):
                box((x+side*(w/2-7),y,.17),(3,d,.07),'darkstone')

    wall(-240,-15,1,0,400)
    wall(1110,-215,0,1,2740)
    wall(280,185,0,-1,1040)
    wall(800,495,1,0,620)
    wall(1630,805,0,-1,1700)
    wall(2460,295,-1,0,1060)
    wall(1540,130,0,-1,860)
    wall(1540,537,0,1,860)
    wall(1110,333.5,-1,0,407)
    wall(1970,333.5,1,0,407)

    door(517,185,0,-1,'01',-90)
    door(1110,331,-1,0,'02',180)
    door(1514,-215,0,1,'03',90)
    door(2460,45,-1,0,'04',180,True)
    door(2270,805,0,-1,'05',-90)
    door(1350,537,0,1,'06',90)
    door(800,656,1,0,'07',0,True)

    # Five connected service windows. The sill projects over a recessed plinth.
    p=face(526,-176,0,1)
    p(0,-13,156,900,26,312,'ebony',True)
    p(0,8,53,900,20,105,'walnut')
    p(0,12,9,900,28,17,'darkstone')
    p(0,21,95,906,53,9,'ebony',True)
    p(0,46,96,906,4,5,'brass')
    p(0,16,267,900,17,88,'oak')
    p(0,21,246,906,18,8,'ebony')
    p(0,22,224,906,22,6,'walnut')
    p(0,23,292,906,22,9,'walnut')
    p(0,19,299,910,36,5,'ebony')
    p(0,19,302,910,35,1,'brass')
    for j in range(6):
        u=-450+j*180
        p(u,14,160,13,26,295,'oak')
        p(u,28,158,9,4,280,'walnut')
        p(u,30,161,1.4,1.5,119,'brass')
        for z in (105,219,288):
            p(u,19,z,19,30,7,'ebony')
            p(u,22,z+4,20,25,1,'brass')
    for j in range(5):
        u=-360+j*180
        p(u,20,54,153,5,63,'ebony')
        p(u,22.5,54,148,3,58,'oak')
        p(u,24,54,136,2,47,'walnut')
        p(u,18,269,157,4,34,'glass')
        p(u,12,163,165,8,116,'glass' if j in (0,2,4) else 'frosted')
        for i in range(-3,4):
            p(u+i*22,21,269,2.5,5,36,'oak')
        for i in range(-9,10):
            p(u+8.6*i,17.3,165,.48,1.4,110,'iron')
        for i in range(12):
            p(u,17.4,116+8.5*i,162,1.5,.5,'iron')
        for i in (-1,1):
            p(u+51*i,20,163,4,8,119,'oak')
        p(u,19,182,162,7,4,'walnut')
        p(u,19,128,63,5,54,'ebony')
        p(u,22,127,58,3,49,'black')
        for i in range(-3,4):
            p(u+8*i,24,135,1,2,32,'brass')
        p(u,28,111,59,8,3,'brass')
        p(u,25,112,55,3,2.5,'ebony')
        p(u,28,210,88,3,20,'brass')
        p(u,30,210,85,2,17,'ebony')
        s.text((526+u,-144,210),'POSTA   '+str(j+1),12,90,'#E5CC95')
    # The lone warm pool hangs above the second bay.
    cyl((346,-103,264),2.2,95,'iron')
    cyl((346,-103,307),16,8,'iron')
    cyl((346,-103,223),9,13,'brass')
    for z,d,h,m in [(218,17,5,'jade'),(215,25,4,'jade'),(212,33,4,'jade'),
                    (210,35,1.4,'brass'),(209,30,1,'bulb'),(206,9,5,'bulb')]:
        cyl((346,-103,z),d,h,m)
    light((346,-104,193),'#FFC27C',31,295,10)
    light((346,-121,221),'#FFCD94',4,135,6,False)

    # The far passage has numbered, shuttered glass bays and a dark fanlight.
    glazing(45,185,0,-1,3)
    glazing(1520,805,0,-1,5)
    glazing(2108,-215,0,1,4)
    glazing(-240,-20,1,0,3)
    glazing(2460,533,-1,0,4)

    # Dropped concrete beams, conduit saddles, service pipes and aging fluorescents.
    for x in (-138,238,654,1058,1470,1900,2322):
        box((x,295,300),(28,1020,24),'plaster')
        box((x,295,288),(31,1020,3),'chalk')
    for y in (114,126,704):
        cyl((1110,y,281),4.5,2700,'iron',rot=(90,0,0))
        for x in (-138,238,654,1058,1470,1900,2322):
            cyl((x,y,281),7.1,7,'brass',rot=(90,0,0))
            box((x,y,287),(4,4,11),'iron')
    for x,y in ((715,163),(740,163),(1180,780),(1940,780),(1940,-194)):
        cyl((x,y,152),8.4,304,'iron')
        for z in (16,75,156,274):
            cyl((x,y,z),11,6,'iron')
            cyl((x,y,z+3.5),11.2,1.6,'brass')
    strips(45,-7,60,'#CEE6F3')
    strips(447,-7,0,'')
    strips(854,-7,77,'#C3E6DA')
    strips(1270,-44,0,'')
    strips(1672,-44,49,'#CCE1ED')
    strips(2115,-44,0,'')
    strips(2115,655,88,'#D9E4CE')
    strips(1640,655,0,'')
    strips(1230,655,48,'#B7DAE3')
    light((2335,538,193),'#9BC7E8',30,450,20)
    light((965,376,185),'#D1E0E3',10,335,16,False)
    light((2200,-125,188),'#839FB7',19,395,20,False)
    light((1230,-77,208),'#ABCDD8',8,345,16,False)
