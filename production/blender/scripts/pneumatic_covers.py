"""Post office archive dust sheets. Run Blender in background for the kit.
Pass -- --study to inspect the drape alone. Coordinates in cm, +X faces the player.
The layout uses the same mount and unit conventions as pneumatic_kit.
"""
import sys
from pathlib import Path
from math import atan2, sin, cos, exp, pi, sqrt
from bisect import bisect_right
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
from mathutils import Vector, Matrix
from pneumatic_kit import init, B, mount, pose, pin, block, ZERO

OUT = Path(__file__).resolve().parents[1] / "workshop" / "PneumaticCovers"
STUDY = "--study" in sys.argv


def make_mesh(name, points, faces, surface, smooth=True):
    geom = bpy.data.meshes.new(name)
    geom.from_pydata(points, [], faces)
    geom.update()
    for poly in geom.polygons:
        poly.use_smooth = smooth
    return B.add(name, geom, surface, ZERO)


def sweep(name, rows, surface="Parchment", wrap=True):
    n = len(rows[0])
    faces = []
    for i in range(len(rows)-1):
        for j in range(n-int(not wrap)):
            a, b = i*n+j, i*n+(j+1)%n
            faces.extend(((a,b,b+n),(a,b+n,a+n)))
    return make_mesh(name,[p for row in rows for p in row],faces,surface)


def ease(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)


def perimeter(x,y,r,n,m):
    # Equally spaced warp threads on each panel; extra resolution at corner pleats.
    for side in range(4):
        dx, dy, div = (x,y,n) if side%2==0 else (y,x,m)
        for j in range(div+5):
            if j<div:
                u, v = dx, (dy-r)*(2*j/div-1)
                a = 0
            else:
                a = pi*(j-div)/10
                u, v = dx+r*(cos(a)-1), dy+r*(sin(a)-1)
            yield (*((u,v),(-v,u),(-u,-v),(v,-u))[side], a+side*pi/2)


def wrinkle(x):
    return 1.46*exp(-x*x)-.54*exp(-.36*(x-1.7)**2)


class Sheet:
    def __init__(self, name, x, y, shoulder, coupling, n, m, seed):
        mount(name,ZERO)
        self.x,self.y,self.h,self.z = x,y,shoulder,coupling
        self.cols,self.step = n, 2*(y-6)/n
        self.border = list(perimeter(x,y,6,n,m))
        self.seed = seed
        # More samples near the seam and the floor where excess fabric pools.
        self.levels = [0,.8,2,3.8,6,9] + [12+i*5 for i in range(int((shoulder-20)/5))]
        self.levels.extend([shoulder-7,shoulder-4,shoulder-2,shoulder])
        self.rows = [[self.drape(j,z) for j in range(len(self.border))] for z in self.levels]
        sweep("Canvas skirt",self.rows+self.cap())
        if not STUDY:
            details(self)

    def drape(self,j,z):
        x,y,a = self.border[j]
        n = len(self.border)
        u, t = j*2*pi/n, z/self.h
        drop = 1-t
        s = self.seed
        clearance = min(self.x-abs(x),self.y-abs(y))
        corner = exp(-((self.x-abs(x)+self.y-abs(y))/21)**2)
        # Slack follows gravity below the overhang; the bulges grow toward the hem.
        float_y = 1.2*sin(4*u+s)*sin(t*pi)
        slant = drop*(2.1*sin(5*u+s)+.9*sin(9*u-s)) + .26*sin(7*t+u*4)
        v = u+slant/13
        soft = (1.75*sin(9*v+s)+1.15*sin(15*v+2.7+s)+.65*cos(23*v+4*t))
        soft += .79*sin(5*u+s+5*t)
        # Long, narrow tucks drawn out from each corner.
        pleat = 0
        for k in [self.cols+2, n//2-3, n//2+self.cols+2, n-3]:
            distance = ((j-k+n/2)%n-n/2)*self.step
            lean = (.28+sin(k+s))*drop*13
            pleat += 3.45*wrinkle((distance+lean)/4)
            pleat += 2.8*wrinkle((-distance-lean-8-drop*12)/3.6)
            pleat += 1.7*wrinkle((distance+lean-9-drop*8)/3.5)
            # Lines of tension fan down from the shoulders and turn at the hem.
            w = 7+drop*(23+4*sin(k+s))
            pleat += 2.2*wrinkle((abs(distance)-w)/3.7)*sin(pi*t)
            pleat += 1.65*wrinkle((distance+15+drop*38)/4.2)*sin(pi*t)
        # Curved swags near each top corner and soft pooling creases below.
        ridge = self.h-z-5-abs(x*y)/(self.x*self.y)*16
        swag = .9*wrinkle((ridge+6*sin(4*u+s))/3.5)
        hem = (1-t)**9
        pool = 1.75*wrinkle((z-8+3.7*sin(8*u)+2*sin(19*u+s))/3.4)
        spread = ease(drop*8)
        broad = spread*(1.2 + soft*(.39+.62*drop) + pleat*(.24+.76*ease(drop*3.2)) + swag)
        r = broad + pool + hem*(3+1.2*sin(14*u+s))
        r += .31*cos(31*u+4*t)*(.26+corner+hem)*spread
        if clearance > .01:
            r = max(-2.7, r)
        h = z + min(1,z/5)*(.64*sin(11*u+s)+1.34*sin(4*u+3*t+s))*(1-.86*t)
        return Vector((x+r*cos(a),y+r*sin(a)+float_y,h))


    def cap(self):
        rows = []
        for i,(inset,rise) in enumerate([(0.6,2.3),(2.3,4.3),(5,5.4)]):
            row = []
            for j,(x,y,a) in enumerate(self.border):
                p = self.rows[-1][j]
                row.append(p+Vector((-inset*cos(a),-inset*sin(a),rise)))
            rows.append(row)
        # Transfer folds between the rectangular eaves and the circular sleeve.
        n = len(self.border)
        angles = []
        for j,p in enumerate(rows[-1]):
            theta = atan2(p.y,p.x)
            wrap = (j-self.cols/2)*2*pi/n
            theta = (theta-wrap+pi)%(2*pi)-pi+wrap
            angles.append(.67*theta+.33*wrap)
        self.angles = angles
        for t in (.25,.53,.75,.9,1):
            row = []
            for j,a in enumerate(angles):
                p = rows[2][j]
                k = .42*sin(12*a)+.55*cos(17*a+self.seed)
                q = Vector(((20+k)*cos(a),(20+k)*sin(a),self.z-4+k))
                point = p.lerp(q,t)
                point.z += (.64*sin(8*a+self.seed)+.7*sin(14*a)-1.1)*sin(pi*t)
                row.append(point)
            rows.append(row)
        for r,h,k in [(18,-2,.9),(16.9,1,.95),(15.3,3,.35),(15,4,.26),
                      (16,5.25,.67),(16.4,7,.88),(15.7,8,.92),(11.65,8,.8)]:
            rows.append([Vector(((r+k*sin(18*a))*cos(a),(r+k*sin(18*a))*sin(a),
                                 self.z+h+k*(.48*sin(5*a)+.4*cos(13*a)))) for a in angles])
        return rows


def scene(study):
    ctx = B.scene
    for name,ob in B.MOUNTS.items():
        pose(ob,(0,104 if name=='InletCover' else -52,0))
    mount("Study only", ZERO)
    block("Archive floor", (0, 0, -2), (2300,2200,4), "Rubber")
    block("Wall", (-75,0,290), (5,2100,580), "Night")
    for y,z in [(104,155),(-52,220)]:
        pin("Feed pipe",(0,y,z+80),26,160,"Brass","Z",8)
        pin("Seal",(0,y,z+14),30,5,"Night","Z",6)
    def direct(title,data,p):
        ob = bpy.data.objects.new(title,data)
        ctx.collection.objects.link(ob)
        ob.location = B.vec(p)
        ob.rotation_euler = (B.vec((0,8,113))-ob.location).to_track_quat('-Z','Y').to_euler()
        return ob
    cam = bpy.data.cameras.new("Standing viewpoint")
    cam.lens = 45
    ctx.camera = direct("Lens",cam,(482,221,164))
    for title,pos,rgb,w,h,power in (
        ("Window",(146,-195,327),(1,.9,.74),184,228,1750000),
        ("Bounce",(172,439,240),(.86,.94,1),170,300,1250000),
        ("Strip",(-54,20,361),(.73,.85,1),284,48,1370000)):
        lamp = bpy.data.lights.new(title,'AREA')
        lamp.shape = 'RECTANGLE'
        lamp.size,lamp.size_y = w,h
        lamp.energy,lamp.color = power,rgb
        direct(title,lamp,pos)
    ctx.world = bpy.data.worlds.new("Archive skylight")
    ctx.world.color = (.14,.16,.20)
    ctx.render.engine = 'CYCLES'
    ctx.cycles.samples = 4 if study else 13
    ctx.cycles.max_bounces = 4
    ctx.cycles.use_denoising = True
    ctx.render.resolution_x,ctx.render.resolution_y = 1800,1240
    ctx.render.resolution_percentage = 52 if study else 100
    ctx.view_settings.view_transform = 'AgX'
    ctx.view_settings.look = 'AgX - Medium High Contrast'
    ctx.render.image_settings.file_format = 'PNG'
    if not study:
        ctx.render.filepath = "//"+OUT.name+".png"
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix(".blend")),compress=True)
    ctx.render.filepath = str(OUT.with_suffix(".study.png" if study else ".png"))
    bpy.ops.render.render(write_still=True)


def build():
    init()
    Sheet('InletCover',28.3,39.5,143,155,40,24,1.72)
    Sheet('CentralCover',46,91.4,206.5,220,74,36,3.25)
    if not STUDY:
        export()
    scene(STUDY)


if __name__ == "__main__" and STUDY:
    build()


def on_canvas(sheet,y,z,relief):
    # Barycentric coordinates follow the exact diagonal in sweep(), so archiving
    # marks are deformed by the cloth and never float over a valley in a fold.
    gx = y/sheet.step+sheet.cols/2
    i,j = int(gx),bisect_right(sheet.levels,z)-1
    assert 0<=i<sheet.cols and 0<=j<len(sheet.levels)-1
    u = gx-i
    v = (z-sheet.levels[j])/(sheet.levels[j+1]-sheet.levels[j])
    a,c = sheet.rows[j][i],sheet.rows[j+1][i+1]
    if v < u:
        p = a*(1-u)+sheet.rows[j][i+1]*(u-v)+c*v
    else:
        p = a*(1-v)+sheet.rows[j+1][i]*(v-u)+c*u
    return p+Vector((relief,0,0))


def piping(sheet):
    # Rolled selvage and two edge stitches above the hem.
    def welt(height,depth):
        return [Vector((x+depth*cos(a),y+depth*sin(a),z)) for (x,y,z),(_,_,a)
                in zip((v.lerp(w,height) for v,w in zip(sheet.rows[2],sheet.rows[3])), sheet.border)]
    sweep("Bound hem",[welt(t,d) for t,d in [(0,.02),(.32,.34),(.8,.31),(1,.02)]],"Parchment")
    sweep("Linen thread",[welt(.3,.38),welt(.43,.38)],"Etch")
    # The two raised lap seams run across the full height with waxed topstitching.
    for s in (-1,1):
        y = (sheet.cols//2-3)*sheet.step*s
        rows = [[on_canvas(sheet,y+dy,z,d) for dy,d in
                [(-1.28,.035),(-1,.34),(.95,.36),(1.26,.05)]]
                for z in sheet.levels[3:-1]]
        sweep("Felled side seam",rows,"Parchment",False)
        points,faces = [],[]
        for i in range(5,int(sheet.h-4),2):
            j = len(points)
            points.extend(on_canvas(sheet,y+dy,i+dz,.42) for dy,dz in
                          [(.55,0),(.77,0),(.77,1.19),(.55,1.19)])
            faces.append((j,j+1,j+2,j+3))
        make_mesh("Topstitch",points,faces,"Oxide",False)


def drawcord(sheet):
    z = sheet.z
    for k in range(2):
        coords = []
        for i in range(9):
            a = 2*pi*i/8
            coords.append([Vector(((15.73+.25*sin(18*b)+.48*cos(a))*cos(b),
                                   (15.73+.25*sin(18*b)+.48*cos(a))*sin(b),
                                   z+3+k+.48*sin(a)+.2*sin(5*b))) for b in sheet.angles[::2]])
        sweep("Gathering cord",coords,"Oxide")
    for side in (-1,1):
        path = [(15.95,0,3.7),(17,side*1.3,3.5),(18,side*2,1.8),
                (19.5,side*3,.1),(21,side*3.3,-1.9),(23,side*4,-3.2),
                (25.4+side,side*4.1,-3.95)]
        from pneumatic_kit import wire
        rings = []
        for i,(x,y,h) in enumerate(path):
            w = Vector(path[min(i+1,len(path)-1)])-Vector(path[max(i-1,0)])
            u,v = w.to_track_quat('Z','Y').to_matrix().col[:2]
            rings.append(((x,y,z+h),u*.52,v*.52))
        rings.append((Vector((x,y,z+h))+w.normalized()*.31,u*.02,v*.02))
        wire("Tag end",ZERO,"Oxide",rings,7)
    pin("Knotted end",(16,0,z+3.6),2.9,2.5,"Oxide","X",3,.65)


def postmark(sheet):
    # Rubber handstamp, in panel space. Broken ink, rings, wings, envelope and
    # a short curved title keep the mark legible at a standing player's distance.
    r = 13.2 if sheet.x<32 else 19.3
    z0, twist = sheet.h*.72, -.14 if sheet.x<32 else .085
    points,faces = [],[]
    def project(y,z):
        u = r*(y*cos(twist)-z*sin(twist))
        h = r*(y*sin(twist)+z*cos(twist))
        return on_canvas(sheet,u,z0+h,.185)
    def face(*coords):
        base = len(points)
        points.extend(project(*p) for p in coords)
        faces.append(tuple(range(base,len(points))))
    def strip(a,b,thick):
        x,y = a
        u,v = b
        length = sqrt((u-x)**2+(v-y)**2)
        count = int(length*r/.66)+1
        tx,ty = (y-v)*thick/length/2,(u-x)*thick/length/2
        def at(i,k):
            return x+(u-x)*i/count+k*tx,y+(v-y)*i/count+k*ty
        for i in range(count):
            face(at(i,-1),at(i+1,-1),at(i+1,1),at(i,1))
    for rho,w in ((1,.036),(.913,.016)):
        for i in range(144):
            if sin(i*2.7)*cos(i*.81+rho*2)>.91:
                continue
            a,b = i*pi/72,(i+1)*pi/72
            face((rho*cos(a),rho*sin(a)),(rho*cos(b),rho*sin(b)),
                 ((rho-w)*cos(b),(rho-w)*sin(b)),((rho-w)*cos(a),(rho-w)*sin(a)))
    strip((-.37,.145),(.37,.145),.038)
    strip((-.37,-.319),(.37,-.319),.039)
    for s in [-1,1]:
        strip((s*.37,-.319),(s*.37,.145),.042)
        strip((s*.37,.145),(0,-.13),.042)
        strip((s*.37,-.319),(s*.088,-.07),.03)
        for k in range(3):
            strip((s*.445,.094-k*.121),(s*(.82-.073*k),.18-k*.143),.056)
    for i in range(3):
        w = .42-.13*i
        strip((-w,-.47-.095*i),(w,-.47-.095*i),.036)
    for i,letter in enumerate("POSTA"):
        a = (i-2)*.408
        c = bpy.data.curves.new("Stamp type","FONT")
        c.body = letter
        c.size = .434
        c.align_x,c.align_y = 'CENTER','CENTER'
        c.fill_mode = 'FRONT'
        c.resolution_u = 3
        src = bpy.data.objects.new("Stamp type",c)
        g = bpy.data.meshes.new_from_object(src)
        g.calc_loop_triangles()
        def letter_point(index):
            x,y,_ = g.vertices[index].co
            y += .586
            return (x*cos(a)+y*sin(a),y*cos(a)-x*sin(a))
        for t in g.loop_triangles:
            face(*(letter_point(k) for k in t.vertices))
    make_mesh("Archive ink",points,faces,"Oxide",False)


def details(sheet):
    piping(sheet)
    drawcord(sheet)
    postmark(sheet)


def export():
    # The workshop packing uses a 64 cm UV tile per finish. Keep the original
    # in-game dimensions while bringing large panels inside one material tile.
    scales = {}
    for group in B.PARTS.values():
        for ob in group:
            mesh = ob.data
            if mesh not in scales:
                k = max(1,max(abs(x) for p in mesh.vertices for x in p.co)/31)
                scales[mesh] = k
                mesh.transform(Matrix.Scale(1/k,4))
            ob.scale *= scales[mesh]
    try:
        result = B.export(OUT.with_suffix(".json"))
    finally:
        for mesh,k in scales.items():
            mesh.transform(Matrix.Scale(k,4))
        for group in B.PARTS.values():
            for ob in group:
                ob.scale /= scales[ob.data]
    assert set(result)=={'InletCover','CentralCover'}
    for name,group in result.items():
        bounds = [(round(min(a),2),round(max(a),2)) for a in zip(*group['vertices'])]
        print('COVER',name,bounds,len(group['triangles']))


if __name__ == "__main__" and not STUDY:
    build()
