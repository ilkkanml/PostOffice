"""P01 hot press study. Coordinates match ShiftPressArt.DeskPress in centimetres.

One Blender unit is one cm. Origin = (477, 246, 106.3) in the desk scene.
The operator is on -Y. Only the meshes in build()['body'] are export candidates.
The other collections provide fit and sightline references for the animated parts.
Run build() once, then pose(0..61) and heat(0..1) for absolute preview states.
"""

from math import cos, pi, radians, sin

import bpy


_PIVOT = (0, 12.8, 4.94)
_OPEN = 61.0
_PREVIEW = None


def _linear(hex_rgb):
    def channel(offset):
        value = int(hex_rgb[offset:offset + 2], 16) / 255
        return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4

    return tuple(channel(i) for i in (0, 2, 4)) + (1.0,)


def _finish(name, rgb, roughness, metallic, variation, grain):
    """NightMaterials colours with object-space mottling and fine surface grain."""
    mat = bpy.data.materials.new('P01_' + name)
    mat.use_nodes = True
    mat.diffuse_color = colour = _linear(rgb)
    mat.roughness = roughness
    mat.metallic = metallic
    tree = mat.node_tree
    shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Base Color'].default_value = colour
    if name == 'Pilot':
        shader.inputs['Emission Color'].default_value = colour
        shader.inputs['Emission Strength'].default_value = 1.6
        return mat

    def node(kind, x, y):
        item = tree.nodes.new('ShaderNode' + kind)
        item.location = (x, y)
        return item

    link = tree.links.new
    coords = node('TexCoord', -1180, 0)

    def noise(scale, row):
        tex = node('TexNoise', -950, row)
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 3.0
        tex.inputs['Roughness'].default_value = .66
        link(coords.outputs['Object'], tex.inputs['Vector'])
        return tex.outputs['Fac']

    wear = noise(.6, 280)
    tint = node('ValToRGB', -610, 300)
    for stop, delta in zip(tint.color_ramp.elements, (-variation, variation)):
        stop.position = .5 + (.21 if delta > 0 else -.21)
        stop.color = tuple(min(1.0, c * (1 + delta)) for c in colour[:3]) + (1.0,)
    link(wear, tint.inputs['Fac'])
    link(tint.outputs['Color'], shader.inputs['Base Color'])
    patina = node('MapRange', -530, -30)
    patina.inputs['To Min'].default_value = roughness + variation * .7
    patina.inputs['To Max'].default_value = roughness - variation * .7
    link(wear, patina.inputs['Value'])
    link(patina.outputs[0], shader.inputs['Roughness'])
    bump = node('Bump', -380, -350)
    bump.inputs['Distance'].default_value = .012
    bump.inputs['Strength'].default_value = grain
    link(noise(14, -240), bump.inputs['Height'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def _palette():
    return {
        'teal': _finish('Enamel', '345347', .49, 0, .17, .12),
        'iron': _finish('DarkSteel', '394044', .39, .53, .19, .09),
        'brass': _finish('Brass', 'B48846', .32, .72, .25, .08),
        'black': _finish('Bakelite', '171718', .57, .09, .12, .13),
        'chalk': _finish('DialInk', 'E6D9B8', .62, 0, .08, .06),
        'bulb': _finish('Pilot', 'FFBF76', .22, 0, 0, 0),
    }


def _outline(width, depth, radius, steps):
    """CCW rounded rectangle without duplicate vertices at capsule ends."""
    hx, hy = width / 2 - radius, depth / 2 - radius
    if hx < 1e-7 and hy < 1e-7:
        return [(radius * cos(i * pi / (2 * steps)), radius * sin(i * pi / (2 * steps)))
                for i in range(steps * 4)]
    result = []
    for quadrant, (cx, cy) in enumerate(((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy))):
        last = steps - int((hx if quadrant % 2 == 0 else hy) < 1e-7)
        for i in range(last + 1):
            angle = (quadrant + i / steps) * pi / 2
            result.append((cx + radius * cos(angle), cy + radius * sin(angle)))
    return result


def _solid(label, size, radius, edge, steps):
    """Closed manifold with rolled top and bottom edges, no pending modifiers."""
    w, d, h = size
    r = min(radius, w / 2, d / 2)
    roll = min(edge, r * .88, h * .45)
    profile = []
    for angle in (-90, -45, 0, 0, 45, 90):
        t = radians(angle)
        side = -1 if len(profile) < 3 else 1
        inset = roll * (1 - cos(t))
        z = side * (h / 2 - roll) + roll * sin(t)
        ring = _outline(w - 2 * inset, d - 2 * inset, r - inset, steps)
        profile.append([(x, y, z) for x, y in ring])
    count = len(profile[0])
    vertices = [pos for layer in profile for pos in layer]
    faces = [tuple(reversed(range(count)))]
    for i in range(len(profile) - 1):
        offset = i * count
        for j in range(count):
            a = offset + j
            b = offset + (j + 1) % count
            faces.append((a, b, b + count, a + count))
    faces.append(tuple(range(len(vertices) - count, len(vertices))))
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = poly.index != 0 and poly.index != len(faces) - 1
    return mesh


class _Parts:
    """Local mesh cache keeps repeated hardware linked within a single build."""

    def __init__(self, palette):
        self.materials = palette
        self.meshes = {}

    def group(self, name, collection, parent=None):
        self.name = 'P01_' + name + '_'
        self.collection = collection
        self.parent = parent

    def part(self, name, pos, size, mat, radius=.12, edge=.04, steps=3, rotation=(0, 0, 0)):
        label = self.name + name
        key = size, mat, radius, edge, steps
        if key not in self.meshes:
            mesh = _solid(label, size, radius, edge, steps)
            mesh.materials.append(self.materials[mat])
            self.meshes[key] = mesh
        obj = bpy.data.objects.new(label, self.meshes[key])
        self.collection.objects.link(obj)
        obj.parent = self.parent
        obj.location = pos
        obj.rotation_euler = rotation
        obj['exportable'] = self.collection['exportable']
        return obj

    def round(self, name, pos, diameter, length, mat, edge=.06, axle=False):
        return self.part(name, pos, (diameter, diameter, length), mat, diameter / 2,
                         edge, 9 if diameter > 2 else 6, (0, pi / 2 if axle else 0, 0))

    def screw(self, x, y, z, diameter, height, angle):
        self.round('Screw', (x, y, z), diameter, height, 'brass', .075)
        self.part('Slot', (x, y, z + height / 2), (diameter * .67, .09, .012),
                  'black', .045, .004, 2, (0, 0, radians(angle)))


def _base(p):
    b = p.part
    b('Foot', (3, 0, .55), (47, 37, 1.1), 'black', 2.55, .28, 8)
    b('Casting', (3, 0, 2.24), (49, 39, 2.28), 'teal', 2.85, .53, 9)
    b('Waist', (3, 0, 3.49), (49.2, 39.2, .22), 'brass', 2.95, .08, 9)
    b('Deck', (3, 0, 3.93), (48.6, 38.6, .66), 'iron', 2.68, .17, 9)
    b('Pad', (0, 0, 4.41), (36.8, 21.8, .3), 'black', .64, .065, 6)
    b('FeedLip', (-20.6, 0, 4.41), (4.2, 21.8, .3), 'brass', .31, .08, 5)
    # The top surface at Z=4.56 must remain clear along the entire tray path.
    for side in (-1, 1):
        for row in (-1, 1):
            p.screw(3 + side * 22.3, row * 17.5, 4.42, 1.38, .32, 19 * side + 41 * row)
        x = side * 17.8
        b('PillowBlock', (x, 14.25, 5), (4.1, 3.5, 1.9), 'teal', .55, .31, 5)
        p.round('Bearing', (x, 12.8, 5.2), 5, 4, 'teal', .31, True)
        for face in (-1, 1):
            p.round('Bush', (x + face * 2.025, 12.8, 4.94), 3.18, .16, 'brass', .05, True)
        for i in range(4):
            vent = (side * (9.9 + 1.6 * i), -16, 4.35)
            b('Louvre', vent, (.78, 4, .18), 'black', .39, .07, 4)
            b('LouvreLip', (vent[0], -15.83, 4.44), (.53, 3.55, .095), 'iron', .265, .04)
    p.round('PivotPin', (2, 12.8, 4.94), 2.76, 45, 'iron', .12, True)
    p.round('Hub', (22, 12.8, 4.94), 5.6, 4.4, 'brass', .24, True)
    p.round('EndCap', (24.6, 12.8, 4.94), 3.4, .95, 'black', .16, True)
    p.round('CapRivet', (25.09, 12.8, 4.94), 1.18, .12, 'brass', .05, True)
    # Flush inspection panel on the front skirt, tucked inside the brass outline.
    front = (pi / 2, 0, 0)
    b('Escutcheon', (0, -19.52, 2.23), (11.2, 1.24, .10), 'brass', .26, .026, 4, front)
    b('Inset', (0, -19.574, 2.23), (9.55, .91, .028), 'iron', .17, .009, 4, front)
    for side in (-1, 1):
        b('Rivet', (5.15 * side, -19.575, 2.23), (.31, .31, .05),
          'iron', .155, .021, 4, front)
        for row in (-1, 1):
            b('Bead', (13 * side, -19.53, 2.23 + row * .33), (11.2, .105, .12),
              'teal', .052, .038, 3, front)
    for i in (-1, 0, 1):
        b('Rule', (0, -19.593, 2.23 + i * .204), (5.8 - abs(i) * 1.7, .054, .012),
          'brass', .027, .005, 2, front)


def _dial(p):
    b = p.part
    b('Bezel', (0, -16.1, 4.51), (16, 4.5, .50), 'brass', .81, .18, 7)
    b('Scale', (0, -16.1, 4.85), (15.1, 3.64, .18), 'black', .53, .061, 6)
    for i in range(-5, 6):
        b('Graduation', (i * 1.25, -15.05, 4.99),
          (.15, 1.16 if i % 5 == 0 else .68, .1), 'chalk', .051, .025, 2)
        if i < 5:
            b('HalfStep', (i * 1.25 + .625, -14.98, 4.962),
              (.064, .32, .044), 'chalk', .031, .014, 2)
    b('NeedleTrack', (0, -17.1, 4.96), (13.7, .18, .04), 'iron', .09, .018)
    for x in (-7, 7):
        p.round('BezelRivet', (x, -16.1, 5), .37, .12, 'brass', .047)
    p.round('PilotSeat', (-17.8, -15.8, 4.66), 4.38, .8, 'brass', .14)
    p.round('Insulator', (-17.8, -15.8, 5.16), 3.34, .4, 'black', .11)


def _lid(p):
    # All centres are offsets from the shaft in the closed pose.
    b = p.part
    b('Die', (0, -12.8, .42), (34, 21, .84), 'iron', 1.29, .21, 7)
    b('Gasket', (0, -12.8, 1.01), (34.4, 21.4, .34), 'brass', 1.45, .11, 7)
    b('Shell', (0, -12.8, 2.26), (33.6, 20.6, 2.16), 'teal', 1.72, .68, 8)
    b('Flange', (0, -12.8, 3.54), (30, 17.6, .4), 'iron', 1.45, .15, 6)
    b('Cover', (0, -12.8, 3.92), (28.8, 16.4, .36), 'teal', 1.19, .14, 6)
    for side in (-1, 1):
        b('Strap', (side * 12, -2, 1.5), (3.3, 6, 2.2), 'iron', .37, .25, 5)
        b('Hinge', (side * 12, -.35, .35), (3.7, 4.3, 2.4), 'brass', .51, .43, 6)
        for y in (-19.1, -6.5):
            p.screw(side * 12.4, y, 4.19, .96, .18, 27 * side + y)
    for i in range(-3, 4):
        b('Vent', (2.35 * i, -12.8, 4.18), (.86, 9.1, .16), 'black', .43, .06, 4)


def _lever(p):
    b = p.part
    b('Mount', (22, -1.4, 3.1), (2.6, 3, 7), 'iron', .42, .32, 5)
    b('Arm', (22, -17.1, 6.44), (2.6, 33, 1.5), 'iron', .54, .32, 6)
    b('Spine', (22, -17.1, 7.26), (1.05, 30, .15), 'brass', .52, .066, 4)
    b('Boss', (22, -32.4, 7.8), (3.1, 3.6, 3.8), 'iron', .69, .48, 6)
    p.round('Spindle', (18, -32.4, 8.25), 2.3, 17, 'brass', .19, True)
    p.round('Handle', (14.6, -32.4, 8.25), 3.65, 11.7, 'black', .32, True)
    for x in (8.85, 20.35):
        p.round('Collar', (x, -32.4, 8.25), 3.9, .62, 'brass', .116, True)
    for x in (10, 11, 18.2, 19.2):
        p.round('Grip', (x, -32.4, 8.25), 3.87, .38, 'black', .14, True)


def pose(angle_degrees):
    """Open to an absolute angle from 0 to 61 degrees, matching _swing()."""
    if _PREVIEW is None:
        raise RuntimeError('Call build() first')
    angle = max(0., min(_OPEN, float(angle_degrees)))
    _PREVIEW['hinge'].rotation_euler = (-radians(angle), 0, 0)
    bpy.context.view_layer.update()


def heat(fraction):
    """Move the pointer from cold (+X) to hot (-X) and toggle the pilot."""
    if _PREVIEW is None:
        raise RuntimeError('Call build() first')
    value = max(0., min(1., float(fraction)))
    _PREVIEW['pointer'].location = (6.25 - 12.5 * value, -16.66, 5.05)
    lamp = _PREVIEW['lamp']
    lamp.hide_viewport = lamp.hide_render = value == 0.
    bpy.context.view_layer.update()


def build():
    """Add a new assembly. Return collections and animation handles for preview."""
    global _PREVIEW

    def collection(parent, name, export=False):
        group = bpy.data.collections.new(name)
        parent.children.link(group)
        group['exportable'] = export
        return group

    root = collection(bpy.context.scene.collection, 'P01_DeskPress')
    body = collection(root, 'P01_BODY', True)
    refs = {kind: collection(root, 'P01_REF_' + kind.upper())
            for kind in ('lid', 'lever', 'needle', 'pilot')}
    hinge = bpy.data.objects.new('P01_REF_HingeAxis', None)
    root.objects.link(hinge)
    hinge['exportable'] = False
    hinge.empty_display_type = 'PLAIN_AXES'
    hinge.empty_display_size = 2
    hinge.location = _PIVOT
    parts = _Parts(_palette())
    parts.group('Body', body)
    _base(parts)
    _dial(parts)
    parts.group('Lid', refs['lid'], hinge)
    _lid(parts)
    parts.group('Lever', refs['lever'], hinge)
    _lever(parts)
    parts.group('Needle', refs['needle'])
    pointer = parts.part('Pointer', (6.25, -16.66, 5.05), (.62, 2.1, .17), 'brass', .2, .065)
    parts.group('Pilot', refs['pilot'])
    lamp = parts.round('Lens', (-17.8, -15.8, 5.69), 2.63, .7, 'bulb', .29)
    _PREVIEW = dict(root=root, body=body, hinge=hinge, pointer=pointer, lamp=lamp, **refs)
    heat(0)
    pose(_OPEN)
    return _PREVIEW
