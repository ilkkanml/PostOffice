# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a 66 cm walnut case read as one province at eye height in a dark hall?
"""Blender 4.5, background --factory-startup --python ProvinceGallery.py.

Lengths in centimeters. Back at X=0, observer on +X. The single-section transfer
uses the same UV-tiled finish palette as BakeCassette and BakeQuantities.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

DEST = Path(__file__).resolve().parent
SEATS = [(-17, 4), (0, 4), (17, 4), (-8.5, -11.5), (8.5, -11.5)]
# Fixed first eight slots match the physical cassette's shared varnish shader.
PALETTE = {
    'Enamel': ('28534A', .85, 0),
    'Edge': ('336354', .74, 0),
    'Rim': ('162E29', .92, 0),
    'Gasket': ('23140F', .68, .02),
    'Brass': ('BD8F4E', .39, .69),
    'Bright': ('F0CB85', .29, .78),
    'Patina': ('836034', .48, .62),
    'Paper': ('DACE9F', .72, 0),
    'Walnut': ('63331C', .41, .02),
    'Cut': ('905531', .43, .02),
    'Glaze': ('412017', .36, .02),
    'Etch': ('806C49', .66, .12),
    'Plaque': ('E3BD73', .39, .45),
}
ROMAN = ['I', 'II', 'III', 'IV', 'V']


class Mount:
    """Build physical profiles, wells and small fittings as one Blender mesh."""
    def __init__(self):
        self.v, self.faces, self.materials = [], [], []

    def loop(self, points):
        ids = list(range(len(self.v), len(self.v) + len(points)))
        self.v.extend(points)
        return ids

    def face(self, ids, mat):
        self.faces.append(tuple(ids))
        self.materials.append(list(PALETTE).index(mat))

    def bridge(self, a, b, mat):
        for i in range(len(a)):
            self.face((a[i-1], a[i], b[i], b[i-1]), mat)

    def mould(self, cy, cz, width, height, rings, cut=0, cap=None, back=None):
        """Mitered rectangular section, ring profile running from outside to inside."""
        prev = None
        for inset, x, mat in rings:
            w, h = width / 2 - inset, height / 2 - inset
            if cut:
                yz = [(-w+cut,-h), (w-cut,-h), (w,-h+cut), (w,h-cut),
                      (w-cut,h), (-w+cut,h), (-w,h-cut), (-w,-h+cut)]
            else:
                yz = [(-w,-h), (w,-h), (w,h), (-w,h)]
            ids = self.loop([(x, cy+y, cz+z) for y,z in yz])
            if prev:
                self.bridge(prev, ids, mat)
            elif back:
                self.face(reversed(ids), back)
            prev = ids
        if cap:
            self.face(prev, cap)

    def leaf(self, x, cy, cz, w, h, angle, mat):
        """Slender chased brass lance with an embossed center spine."""
        c, s = math.cos(angle), math.sin(angle)
        ring = self.loop([(x,cy+u*c-v*s,cz+u*s+v*c)
                          for u,v in [(-w/2,0),(0,-h/2),(w/2,0),(0,h/2)]])
        peak = self.loop([(x+.053,cy,cz)])[0]
        for j in range(4):
            self.face((ring[j-1],ring[j],peak),mat)

    def screw(self, x, cy, cz, angle):
        last = None
        for r, d, mat in [(.55,.005,''), (.47,.072,'Patina'), (.37,.12,'Bright')]:
            ids = self.loop([(x+d,cy+r*math.cos(i*math.pi/5),cz+r*math.sin(i*math.pi/5))
                             for i in range(10)])
            if last:
                self.bridge(last,ids,mat)
            last = ids
        self.face(last,'Brass')
        self.leaf(x+.126,cy,cz,.74,.16,angle,'Gasket')

    def stroke(self, cy, cz, dy, dz):
        y,z = cy + dy, cz + dz
        h = .095
        self.face(self.loop([(1.228,u,v) for u,v in [(cy-h,cz),(cy+h,cz),(y+h,z),(y-h,z)]]),'Etch')

    def numeral(self, y, z, value):
        size = sum(1.55 if q=='V' else .72 for q in value)
        y -= size/2
        for q in value:
            w = 1.55 if q=='V' else .72
            if q=='I':
                self.stroke(y+w/2,z-.84,0,1.68)
                for edge in (-.9,.9):
                    self.mould(y+w/2,z+edge,.53,.14,[(0,1.23,'')],cap='Etch')
            else:
                for d in (-1,1):
                    self.stroke(y+w/2+d*.106,z-.91,d*.545,1.82)
            y += w

    def build(self):
        self.mould(0,0,66,48,[
            (0,0,''), (0,2.14,'Glaze'), (.15,2.45,'Walnut'),
            (.43,2.69,'Cut'), (.6,2.7,'Walnut'), (.74,2.5,'Glaze'),
            (.91,2.52,'Gasket'), (1.13,3.17,'Walnut'), (1.46,3.63,'Cut'),
            (1.87,3.8,'Walnut'), (2.18,3.73,'Walnut'), (2.46,3.49,'Glaze'),
            (2.72,2.83,'Glaze'), (2.84,2.65,'Gasket'), (3.04,2.71,'Cut'),
            (3.17,2.84,'Bright'), (3.39,2.83,'Brass'), (3.52,2.56,'Patina'),
            (3.57,1.58,'Glaze'), (3.76,1.23,'Gasket'), (3.84,1.02,'Rim')
        ],cap='Enamel',back='Glaze')
        self.mould(0,0,56.8,38.9,[(0,1.037,''),(.13,1.037,'Brass')],cut=.72)
        for sy in (-1,1):
            for sz in (-1,1):
                self.leaf(1.05,sy*27.25,sz*18.3,1.12,.46,sy*sz*.785,'Bright')
                for u,v,angle in [(25.88,18.83,0),(27.82,16.96,1.57)]:
                    self.leaf(1.05,sy*u,sz*v,1.55,.28,angle,'Brass')
            self.leaf(1.05,sy*26,4,3.8,.65,math.pi/2,'Brass')
            self.leaf(1.05,sy*26,4,1.05,.48,0,'Bright')
            for arm in (-1,1):
                self.leaf(1.05,sy*26,4+arm*3.95,3.2,.19,math.pi/2,'Patina')
            # Fan-shaped corner ornaments in the free areas beside the low row.
            y = sy*21.5
            for j in range(-2,3):
                angle = math.pi/2+j*.58
                self.leaf(1.06,y+2.12*math.cos(angle),-12.2+2.12*math.sin(angle),
                          3.28 if j%2==0 else 2.46,.69,angle,'Brass')
            self.leaf(1.08,y,-12.48,2.1,.82,0,'Bright')
            self.leaf(1.08,y,-14.27,2.8,.41,math.pi/2,'Brass')
            for j in (-1,1):
                self.leaf(1.08,y+j*1.16,-13.6,1.52,.43,-j*.8,'Patina')
        # Plate face is 48.96 x 5.46. Leave a clear 43 cm run between the screws.
        self.mould(0,15.8,50,6.5,[
            (0,1.025,''),(0,1.4,'Patina'),(.22,1.66,'Bright'),
            (.34,1.67,'Brass'),(.43,1.55,'Patina'),(.52,1.65,'Brass')
        ],cut=.82,cap='Plaque')
        self.screw(1.65,-23,15.8,.28)
        self.screw(1.65,23,15.8,-.46)
        for i,(y,z) in enumerate(SEATS):
            self.mould(y,z,13.83,13.83,[
                (0,1.027,''), (0,1.39,'Rim'), (.22,1.57,'Edge'),
                (.38,1.59,'Brass'), (.49,1.53,'Bright'), (.57,1.23,'Patina'),
                (.62,1.20,'Gasket')
            ],cap='Rim')
            self.numeral(y,z,ROMAN[i])
        mesh = bpy.data.meshes.new('SM_ProvinceFrame')
        mesh.from_pydata(self.v, [], self.faces)
        assert not mesh.validate()
        mesh.update()
        obj = bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        for name,(colour,rough,metal) in PALETTE.items():
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            node = mat.node_tree.nodes.get('Principled BSDF')
            color = tuple((v/255.)**2.2 for v in bytes.fromhex(colour))+(1.,)
            node.inputs['Base Color'].default_value = color
            mat.diffuse_color = color
            node.inputs['Metallic'].default_value = metal
            node.inputs['Roughness'].default_value = rough
            mesh.materials.append(mat)
        for face,material in zip(mesh.polygons,self.materials):
            face.material_index = material
        return obj

def export(obj):
    """Split the loop normals and UV tile boundaries for the single Unreal section."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    layer = mesh.uv_layers.new(name='Finish')
    group = dict(vertices=[],normals=[],uv=[],triangles=[])
    index = {}
    for poly in mesh.polygons:
        axis = max(range(3),key=lambda a:abs(poly.normal[a]))
        for li in poly.loop_indices:
            point = mesh.vertices[mesh.loops[li].vertex_index].co
            u,v = [p for a,p in enumerate(point) if a!=axis]
            layer.data[li].uv = (poly.material_index+.5+u/72., .5+v/72.)
    for tri in mesh.loop_triangles:
        assert tri.area > 0.00001
        face = []
        for li in tri.loops:
            e = mesh.loops[li].vertex_index
            # Looking at +X, screen right is +Y in Blender and -Y in Unreal.
            # Mirror the lettering too, then compensate the reflected winding.
            normal = tuple(round(-x if a==1 else x,7) for a,x in enumerate(tri.normal))
            uv = tuple(round(x,7) for x in layer.data[li].uv)
            key = e,normal,uv
            if key not in index:
                index[key] = len(index)
                group['vertices'].append([round(-x if a==1 else x,6)
                                          for a,x in enumerate(mesh.vertices[e].co)])
                group['normals'].append(normal)
                group['uv'].append(uv)
            face.append(index[key])
        group['triangles'].append([face[0],face[2],face[1]])
    bounds = [[min(axis),max(axis)] for axis in zip(*group['vertices'])]
    assert bounds==[[0,3.8],[-33,33],[-24,24]],bounds
    data = dict(units='cm',up='+Z',front='+X',bounds=bounds,
                plate=[1.76,0,15.8],seats=[[1.3,-y,z] for y,z in SEATS],
                printSize=12,finish=PALETTE,mesh=group)
    (DEST/'Frame.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    print('FRAME',bounds,len(index),'vertices',len(group['triangles']),'triangles')


def preview(scene):
    """Check the near-player view with diffuse fill and warm reflected light."""
    def aim(obj):
        obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(102,-19,11))
    scene.camera=cam=bpy.context.object
    cam.data.lens=46
    aim(cam)
    for pos,power,size,col in [((55,-15,45),127000,63,(1,.85,.66)),
                               ((34,42,2),54000,39,(.65,.79,1))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        light=bpy.context.object
        aim(light)
        light.data.energy=power
        light.data.size=size
        light.data.color=col
    scene.world=bpy.data.worlds.new('GalleryLight')
    scene.world.color=(.18,.19,.21)
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.resolution_percentage=100
    scene.render.resolution_x=960
    scene.render.resolution_y=720
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(DEST/'FramePreview.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    frm=Mount().build()
    export(frm)
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'Frame.blend'))
    preview(scene)
