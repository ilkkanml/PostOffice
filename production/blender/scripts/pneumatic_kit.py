"""Pneumatic post. Blender 4.5 background build, cm, X front, Y right and Z up.
Use -- --study for the blockout, or run without arguments for Blender + mesh JSON.
The mounting origins of the three compressor stages coincide with Central.
"""
import sys
from pathlib import Path
from math import cos, sin, radians, pi
import json

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from transfer_kit import B, pin, block, mount, pose, R

OUT = Path(__file__).resolve().parents[1] / "workshop" / "Pneumatic"
ZERO = (0, 0, 0)


def init():
    if not bpy.app.background:
        raise RuntimeError("Run with --background in a fresh Blender process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = B.scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    B.source = bpy.data.collections.new("Pnömatik posta")
    scene.collection.children.link(B.source)
    for name, values in B.SURFACES.items():
        mat = B._finish(name, *values[:5])
        if values[5]:
            bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            bs.inputs['Emission Color'].default_value = mat.diffuse_color
            bs.inputs['Emission Strength'].default_value = values[5]
        B.MATS[name] = mat


def studio(study):
    scene = B.scene
    def direct(title, data, p, aim):
        ob = bpy.data.objects.new(title, data)
        scene.collection.objects.link(ob)
        ob.location = B.vec(p)
        ob.rotation_euler = (B.vec(aim) - ob.location).to_track_quat('-Z', 'Y').to_euler()
        return ob
    mount("Backdrop", ZERO)
    block("Floor", (0, 0, -3), (2400, 2400, 6), "Rubber")
    block("Wall", (-65, 0, 248), (5, 2400, 500), "Night")
    cam = bpy.data.cameras.new("Standing viewpoint")
    cam.lens = 45
    scene.camera = direct("Lens", cam, (482, 221, 164), (0, 8, 113))
    for name, p, color, w, h, power in (
        ("Window", (173, -195, 339), (1,.9,.74), 214, 260, 2450000),
        ("Bounce", (212, 430, 236), (.86,.94,1), 196, 300, 1870000),
        ("Strip", (-42, 28, 366), (.73,.85,1), 304, 50, 1470000),
        ("Fill", (336, 18, 85), (.92,.97,1), 90, 185, 445000)):
        light = bpy.data.lights.new(name, 'AREA')
        light.shape = 'RECTANGLE'
        light.size, light.size_y = w, h
        light.energy, light.color = power, color
        direct(name, light, p, (0, 0, 115))
    scene.world = bpy.data.worlds.new("Archive skylight")
    scene.world.color = (.14, .16, .20)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 3 if study else 12
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1240
    scene.render.resolution_percentage = 40 if study else 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(OUT.with_name("PneumaticStudy" if study else "Pneumatic").with_suffix(".png"))
    if not study:
        scene.render.filepath = "//Pneumatic.png"
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix(".blend")), compress=True)
        scene.render.filepath = str(OUT.with_suffix(".png"))
    bpy.ops.render.render(write_still=True)


def study():
    mount("Central", (0, -52, 0))
    block("Cabinet", (0, -52, 85), (76, 179, 170), "Jade", 7, 2)
    block("Bank", (0, -52, 189), (87, 180, 38), "Night", 7, 2)
    pin("Gauge", (42, -52, 137), 50, 6, "Ivory", "X", 10)
    pin("Riser", (0, -52, 269), 26, 122, "Brass", "Z", 8)
    mount("Inlet", (0, 104, 0))
    block("Cabinet", (0, 104, 71), (44, 76, 142), "Jade", 5, 2)
    block("Belt", (24, 104, 83), (6, 38, 13), "Night")
    pin("Riser", (0, 104, 236), 26, 188, "Brass", "Z", 8)
    studio(True)


if __name__ == "__main__" and "--study" in sys.argv:
    init()
    study()


def wire(name, p, metal, rings, sections=20, closed=False):
    """Sweep a round section along sampled centre lines, in Blender coordinates."""
    points, faces = [], []
    for center, u, v in rings:
        for i in range(sections):
            t = 2*pi*i/sections
            points.append(Vector(center) + Vector(u)*cos(t) + Vector(v)*sin(t))
    for k in range(len(rings) if closed else len(rings)-1):
        a, b = k*sections, (k+1) % len(rings)*sections
        for i in range(sections):
            j = (i+1) % sections
            faces.append((a+i, a+j, b+j, b+i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    for f in mesh.polygons:
        f.use_smooth = True
    return B.add(name, mesh, metal, p)


def hoop(p, r, tube, metal):
    wire("Rolled ring", p, metal, [
        ((0, r*cos(a), r*sin(a)), (0, tube*cos(a), tube*sin(a)), (-tube, 0, 0))
        for a in (i*pi/16 for i in range(32))], 8, True)


def label(p, title, size, pigment="Bone"):
    # Enamel lettering is geometry so the same type survives the workshop import.
    c = bpy.data.curves.new("Nameplate", "FONT")
    c.body = title
    c.size = size
    c.space_character = 1.08
    c.align_x, c.align_y = 'CENTER', 'CENTER'
    c.fill_mode = 'FRONT'
    c.resolution_u = 2
    ob = bpy.data.objects.new("Stencil", c)
    # Use an unlinked source. Only the triangulated ink enters the final assembly.
    mesh = bpy.data.meshes.new_from_object(ob)
    from mathutils import Matrix
    B.add("Mark / "+title, mesh, pigment, p, Matrix(((0,0,1),(1,0,0),(0,1,0))))


def plate(x, y, z, w, h, mat, d=1.4, r=1.2):
    block("Pressed panel", (x, y, z), (d, w, h), mat, r, min(.26, d*.2), 3, "X")


def dial(x, y, z, d, reading):
    # x = face of the ivory scale. Clockwise graduation seen from +X.
    for off, ratio, depth, finish in [(-1.95,1.12,3.5,"Night"), (-.81,1.07,1.3,"Brass"),
                                       (-.45,1,.90,"Bone")]:
        pin("Manometer", (x+off,y,z), d*ratio, depth, finish, "X", 8, .22)
    hoop((x,y,z), d*.497, d*.022, "Edge")
    def radial(a, r, length, width, height, mat):
        a = radians(a)
        j, k = sin(a), cos(a)
        yy, zz = y-d*r*j, z+d*r*k
        # Single printed strip. Keep lettering and graduations planar and light.
        mesh = bpy.data.meshes.new("Index")
        mesh.from_pydata([(0, d*(v*j+u*k), d*(v*k-u*j))
                          for u,v in ((-width,-length),(width,-length),(width,length),(-width,length))],
                         [], [(0,1,2,3)])
        mesh.update()
        B.add("Index",mesh,mat,(x+height,yy,zz))
    for i in range(31):
        a = -120 + 8*i
        long = i % 5 == 0
        radial(a, .40 if long else .424, .06 if long else .036,
               .009 if long else .005, .025, 'Oxblood' if i>=25 else 'Black')
        if long:
            label((x+.03,y-.278*d*sin(radians(a)),z+.278*d*cos(radians(a))),
                  str(i//5),d*.119,"Black")
    label((x+.04,y,z-.21*d), "atm", d*.089, "Black")
    radial(reading, .145, .247, .016, .13, 'Oxblood')
    radial(reading, .17, .216, .004, .16, 'Black')
    pin("Spindle", (x+.17,y,z), d*.105, .37, "Black", "X", 4)
    pin("Spindle cap", (x+.43,y,z), d*.06, .28, "Brass", "X", 3)


def valve(x, y, z, r):
    pin("Valve gland", (x-4,y,z), 1.06*r, 5, "Oxide", "X", 4)
    pin("Valve stem", (x-2,y,z), .44*r, 5, "Steel", "X", 4)
    hoop((x,y,z),r,.128*r,"Oxblood")
    for a in (0,60,120):
        block("Spoke",(x,y,z),(r*.14,r*1.91,r*.16),"Oxblood",r*.065,.20,2,"Y",R("X",a))
    pin("Wheel nut",(x+.86,y,z),r*.36,1.6,"Edge","X",2,.15)


def riser(top):
    for offset, d, h, mat in [(-8,37,7,"Night"), (-4,32,3,"Oxide"),
                               (-2.5,26,5,"Brass"), (-1,30,2,"Edge")]:
        pin("Riser",(0,0,top+offset),d,h,mat,"Z",6,.26)


def lines():
    mount("Tube", ZERO)
    pin("Drawn tube",ZERO,26,100,"Brass","X",6,.08)
    mount("Collar", ZERO)
    for x,d,w,m in [(0,30,6,"Night"),(-3,29,1.6,"Edge"),(3,29,1.6,"Edge")]:
        pin("Compression joint",(x,0,0),d,w,m,"X",6,.19)
    mount("Elbow", ZERO)
    wire("Quarter bend",ZERO,"Brass", [
        ((-36+36*sin(a),0,36-36*cos(a)), (0,13,0), (-13*sin(a),0,13*cos(a)))
        for a in (k*pi/24 for k in range(13))], 24)
    mount("Lamp", ZERO)
    B.glass("Pilot",ZERO,2.3,1.26,"Ready")


def central():
    mount("Central", ZERO)
    # Cast foundation and arched control desk, with paired compressor bays.
    for z,d,w,h,metal in [(5,90,180,10,"Night"),(10.6,87,176,2.2,"Brass"),
                            (15,82,174,7,"Jade"),(91,65,106,147,"Jade"),
                            (165,81,172,6,"Night"),(168.4,84,175,1.4,"Edge"),
                            (187,87,180,36,"Jade"),(205,88,179,2.2,"Brass"),
                            (208,83,175,4.5,"Night")]:
        block("Cast pedestal",(0,0,z),(d,w,h),metal,6,min(1.6,h*.2),5)
    riser(220)
    plate(43.64,0,186,151,27,"Brass",.88,3.5)
    plate(44.16,0,186,148,24,"Night",.54,2.6)
    for i in range(14):
        pin("Annunciator bezel",(44.38,65-10*i,188),6.5,.44,"Brass","X",4,.06)
    for s in (-1,1):
        y = s*68
        pin("Receiver",(0,y,90),31,144,"Jade","Z",7,3.8)
        for h in (26,84,148):
            pin("Expansion band",(0,y,h),33,5,"Oxide","Z",6,.55)
            pin("Retaining hoop",(0,y,h),33.45,2.15,"Brass","Z",6,.25)
        for q in (-1,1):
            pin("Guard post",(q*28,y+12*s,90),6,144,"Night","Z",4,.4)
            for z in (22,158):
                pin("Post foot",(q*28,y+12*s,z),9,8,"Brass","Z",4,.4)
        plate(32.7,s*47,90,3,140,"Brass",1.8)
    plate(33.2,0,129,87,63,"Night",3.5,8)
    plate(35.1,0,129,84,60,"Brass",1.8,7.4)
    plate(36,0,129,81,57,"Jade",1.2,6.2)
    dial(39.7,0,131,39,-31)
    for s in (-1,1):
        dial(39.5,s*30,138,13,s*42)
        valve(42,s*30,117,7.8)
    label((36.72,0,105.7),"MERKEZ",5,"Edge")

    # Locked sales register and an exhaust grille.
    plate(33,0,64,84,53,"Night",2.8,4)
    for h in (50,75):
        plate(35,0,h,80,23,"Jade",3.5,2.6)
        plate(37,0,h,54,12,"Brass",1.1)
        plate(37.6,0,h,50,9,"Black",.6)
        for s in (-1,1):
            pin("Pull stem",(38,s*17,h),3,7.5,"Brass","X")
            pin("Lock",(37,s*33,h),5,2,"Oxide","X",4)
            plate(38.1,s*33,h,.87,2.6,"Black",.45,.32)
        pin("Drawer handle",(42,0,h),3.8,37,"Brass","Y",4,.46)
    for z in (23,27,31,35):
        plate(32.73,0,z,72,2.4,"Black",1)
        plate(33.4,0,z+1,73,.84,"Steel",1.7)
    for stage in (2,3,4):
        mount("Stage"+str(stage), ZERO)
        for s in (-1,1):
            y, z = s*68, 134-(stage-2)*44
            block("Compressor shoe",(22,y,z),(22,23,37),"Night",4,1.4,3,"X")
            block("Pressure relay",(33,y,z),(8,21,35),"Jade",3,1.1,4,"X")
            dial(40,y,z+6,14,stage*24-55)
            plate(37.5,y,z-8,15,6,"Brass",1.4)
            label((38.26,y,z-8), "P"+str(stage),4.9,"Night")
            pin("Return",(18,y+s*12,z),3.72,39,"Brass","Z",4,.38)


def inlet():
    mount("Inlet",ZERO)
    for x,z,d,w,h,m in [(-1,4,52,76,8,"Night"),(-1,9,50,74,2,"Brass"),
                         (-2,12,47,71,5,"Jade"),(-3,42,42,67,57,"Jade"),
                         (-1,71,48,73,5,"Night"),(-14,84,22,66,22,"Night"),
                         (-2,98,46,72,7,"Brass"),(-3,123,44,72,44,"Jade"),
                         (-3,145,48,76,3,"Night")]:
        block("Terminal",(x,0,z),(d,w,h),m,4.4,min(1.25,h*.2),4)
    riser(155)
    for s in (-1,1):
        block("Roller cheek",(10,s*27,84),(33,15,23),"Jade",2.9,1,3)
        for z in (77,92):
            pin("Idler bolt",(26.4,s*27,z),3.6,.9,"Brass","X",3)
        pin("Side pivot",(18,s*34.7,81),8,1.7,"Oxide","Y")
        pin("Bearing cap",(18,s*35.74,81),5.9,1.1,"Brass","Y")
        plate(21,s*19,84,1.1,18,"Brass",11.5)
    # Horizontal roller tangent is exactly the 83 cm belt plane.
    for x in (3,12,22):
        pin("Feed",(x,0,79),7.68,38,"Steel","Y",5,.25)
        for y in (-12,0,12):
            pin("Feed tread",(x,y,79),8,6,"Rubber","Y")
    plate(20,0,123,62,35,"Night",3.2,5.1)
    plate(21.7,0,123,59,32,"Brass",1.2,4.3)
    plate(22.5,0,123,57,30,"Jade",1,4)
    dial(26.17,11,123,22,-15)
    plate(23.45,-15,130,19,9,"Brass",1.3)
    label((24.2,-15,130),"HAT",5.9,"Black")
    for i,x in enumerate(("Black","Amber","Black")):
        pin("Tell-tale",(24,-9-6*i,116),5,2.6,"Brass","X",4)
        B.glass("Signal",(25.3,-9-6*i,116),1.87,1.33,x)

    plate(18.65,0,42,57,50,"Night",2.1,4)
    plate(20,0,42,54,47,"Jade",1.4,3.6)
    plate(21.15,0,59,29,12.1,"Brass",1.2)
    plate(21.65,0,59,26,10.8,"Night",.6)
    valve(25.12,0,38,10.6)
    for s in (-1,1):
        for i in range(6):
            plate(20.9,s*19,28+i*4,8,1.9,"Black",.67)
        for z in (21,62):
            pin("Panel stud",(20.9,s*22,z),1.55,.86,"Brass","X",2)


def export():
    # Preserve the material index encoded in the integral part of UV0.x.
    # The workshop's generic exporter maps 64 cm across a tile. Fit the wide
    # cabinet panels by shrinking shared local meshes and compensating object
    # scales. UVs survive restoration; mount locations and normals stay intact.
    from mathutils import Matrix
    changed = {}
    objects = {}
    for group in B.PARTS.values():
        for ob in group:
            objects.setdefault(ob.data, []).append(ob)
    for mesh, users in objects.items():
        extent = max((abs(v) for p in mesh.vertices for v in p.co), default=0)
        if extent > 31:
            k = extent/31
            changed[mesh] = k
            mesh.transform(Matrix.Scale(1/k, 4))
            for ob in users:
                ob.scale *= k
    try:
        groups = B.export(OUT.with_suffix(".json"))
    finally:
        for mesh,k in changed.items():
            mesh.transform(Matrix.Scale(k, 4))
            for ob in objects[mesh]:
                ob.scale /= k
    for name, grp in groups.items():
        bounds = [(round(min(ax),2), round(max(ax),2)) for ax in zip(*grp['vertices'])]
        print('PNEUMATIC',name,bounds,len(grp['triangles']))
    assert set(groups)=={'Central','Stage2','Stage3','Stage4','Tube','Elbow','Collar','Inlet','Lamp'}


def show():
    for name, ob in B.MOUNTS.items():
        if name in ('Tube','Elbow','Collar','Lamp'):
            ob.hide_render = True
            for part in B.PARTS[name]:
                part.hide_render = True
                part.hide_set(True)
        else:
            pose(ob,(0,104 if name=='Inlet' else -52,0))
    mount("Preview pipework",ZERO)
    for y,h in ((-52,220),(104,155)):
        pin("Pipe",(0,y,(h+310)*.5),26,310-h,"Brass","Z",6)
        pin("Seal",(0,y,h+14),30,5,"Night","Z",6)
    for i in range(14):
        y = 65-10*i-52
        B.glass("Lamp",(44.6,y,188),2.3,1.26,"Ready" if i<6 else "Amber" if i<9 else "Black")
        label((44.52,y,179.5),f"{i+1:02}",4.3)
    label((22.04,104,59.6),"03",9.0)
    studio(False)


if __name__ == "__main__" and "--study" not in sys.argv:
    init()
    central()
    inlet()
    lines()
    export()
    show()
