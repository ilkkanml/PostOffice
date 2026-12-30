"""Blender study for the 750-letter lobby stack. One scene unit is one cm.

The paper block, removable letter and stamp are separate objects. The block
keeps the folds in a single mesh, with one material shared across all packets.
"""
from math import cos, pi, radians, sin
from random import Random

import bpy

# Linear stock samples from PaperWorkshop's archive paper.
IVORY = (.88, .778, .588)
STRAW = (.66, .478, .32)
ASH = (.59, .642, .614)
HALF_WIDTH, HALF_DEPTH = 11., 5.6
_TURN_SIN = sin(radians(2.8))


def _paper():
    name = "Archive paper | folded edges"
    cached = bpy.data.materials.get(name)
    if cached:
        return cached
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .89

    def node(kind, x, y):
        item = tree.nodes.new("ShaderNode" + kind)
        item.location = (x, y)
        return item

    link = tree.links.new
    coord = node("TexCoord", -1120, 10)
    stock = node("VertexColor", -690, 480)
    stock.layer_name = "Stock"
    weather = node("TexNoise", -880, 190)
    weather.inputs["Scale"].default_value = .68
    weather.inputs["Detail"].default_value = 4.
    link(coord.outputs["Object"], weather.inputs["Vector"])
    stains = node("ValToRGB", -640, 170)
    stains.color_ramp.elements[0].position = .28
    stains.color_ramp.elements[0].color = (.59, .51, .44, 1.)
    stains.color_ramp.elements[1].position = .65
    link(weather.outputs["Fac"], stains.inputs["Fac"])
    mix = node("MixRGB", -335, 290)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = .65
    link(stock.outputs["Color"], mix.inputs[1])
    link(stains.outputs["Color"], mix.inputs[2])
    link(mix.outputs[0], shader.inputs["Base Color"])

    grain = node("TexNoise", -880, -180)
    grain.inputs["Scale"].default_value = 30.
    grain.inputs["Detail"].default_value = 2.
    link(coord.outputs["Object"], grain.inputs["Vector"])
    bump = node("Bump", -340, -130)
    bump.inputs["Strength"].default_value = .16
    bump.inputs["Distance"].default_value = .009
    link(grain.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def _object(name, vertices, faces, uv, mats, colors=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for mat in mats:
        mesh.materials.append(mat)
    if colors:
        data = mesh.color_attributes.new(name="Stock", type='FLOAT_COLOR', domain='POINT')
        data.data.foreach_set("color", colors)
    mapping = mesh.uv_layers.new(name="UVMap")
    mapping.data.foreach_set("uv", uv)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# Winding seen from above. More samples near the spine and dog ears.
_X = (-1., -.88, -.48, 0., .48, .88, 1.)
_RIM = ([(x, -1.) for x in _X] + [(1., 0.)] +
        [(x, 1.) for x in reversed(_X)] + [(-1., 0.)])


def _packet_poses(loose, count):
    """Grouped offsets, shear within a packet, and occasional slipped singles."""
    rng = Random(7543 if loose else 4507)
    level = 0.
    i = 0
    while i < count:
        # Short fans break up the broader packets at irregular intervals.
        span = rng.randint(*rng.choice(((5, 10), (16, 24), (40, 72)))) if loose else rng.randint(26, 68)
        bx = rng.uniform(-1.7, 1.7) if loose else rng.uniform(-.52, .52)
        by = rng.uniform(-1., 1.) if loose else rng.uniform(-.36, .36)
        turn = rng.uniform(-13., 13.) if loose else rng.uniform(-3., 3.)
        fan = rng.uniform(-16., 16.) if loose else rng.uniform(-3., 3.)
        base = rng.choice((IVORY, IVORY, STRAW, ASH))
        for j in range(min(span, count - i)):
            t = min(1., i / 749.)
            q = j / span - .5
            if loose:
                x = -3.5*t + 1.25*sin(3*pi*t) + bx + 1.6*q
                y = by + .83*sin(4*pi*t) - .5*q
            else:
                x = 3.8*t + .34*sin(6*pi*t) + bx + .45*q
                y = by - .65*t + .16*sin(8*pi*t)
            slip = rng.random() < (.047 if loose else .022)
            rag = (1.65 if loose else .87) if slip else (.24 if loose else .11)
            x += rng.uniform(-rag, rag)
            y += rng.uniform(-rag, rag)
            yaw = turn + fan*q + rng.uniform(-rag, rag)*5.
            pitch = (.164 if loose else .153)*rng.uniform(.78, 1.22)
            ink = base if rng.random() < .62 else rng.choice((IVORY, STRAW, ASH))
            fade = rng.uniform(.52, .94)
            stock = tuple((.38*a + .62*b)*fade for a, b in zip(IVORY, ink))
            yield x, y, radians(yaw), level, pitch, stock
            level += pitch
            i += 1


def _fit_slot(x, y, yaw, dx, dy):
    """Limit only the offset and angle, never the paper dimensions.

    For a point (p, q), the rotated X cannot exceed |p| + sin(2.8°)|q|
    at any allowed turn. Check all four corners with 0.02 cm spare.
    """
    def inside(factor):
        c, s = cos(yaw*factor), sin(yaw*factor)
        for u, v in ((dx, dy), (-dx, dy), (-dx, -dy), (dx, -dy)):
            p = abs(factor*x + c*u - s*v)
            q = abs(factor*y + s*u + c*v)
            if p + _TURN_SIN*q > 12.48 or q + _TURN_SIN*p > 6.98:
                return False
        return True

    if inside(1.):
        return x, y, yaw
    low, high = 0., 1.
    for _ in range(14):
        mid = (low + high)*.5
        if inside(mid):
            low = mid
        else:
            high = mid
    return low*x, low*y, low*yaw


def _freedom(i, count):
    # Weight near the base damps the fanning of the lower third.
    t = max(0., i/max(1, count-1) - .22) / .78
    return .42 + .58*t*t*(3.-2.*t)


def _hybrid_poses(count):
    """A compressed foot, loose fans, and occasional displaced singles."""
    rng = Random(14581)
    level = 0.
    i = 0
    while i < count:
        span = rng.randint(*rng.choice(((4, 11), (13, 26), (30, 47), (50, 68))))
        bx, by = rng.uniform(-.86, .86), rng.uniform(-.39, .39)
        turn = rng.uniform(-3.35, 3.35)
        fan = rng.uniform(-5.6, 5.6)
        drift = rng.uniform(-1.1, 1.1)
        base = rng.choice((IVORY, IVORY, IVORY, STRAW, ASH))
        for j in range(min(span, count-i)):
            freedom = _freedom(i, count)
            q = j/span - .5
            # Coarse, off-centre bends span several packets. Keep fine
            # irregularities independent, including on the compressed base.
            spillage = rng.random() < .057
            rag = .84 if spillage else .155
            x = freedom*(bx + drift*q + .33*sin(.023*i)) + rng.uniform(-rag, rag)
            y = freedom*(by - .22*q + .12*sin(.041*i)) + rng.uniform(-rag, rag)*.63
            yaw = radians(freedom*(turn + fan*q) + rng.uniform(-rag, rag)*3.5)
            pitch = (.146 + .017*freedom)*rng.uniform(.8, 1.20)
            ink = base if rng.random() < .7 else rng.choice((IVORY, STRAW))
            fade = rng.uniform(.63, .98)
            stock = tuple((.50*a + .50*b)*fade for a, b in zip(IVORY, ink))
            yield x, y, yaw, level, pitch, stock
            i += 1
            level += pitch


def _slope(k, total, loose, hybrid=False):
    # An interface is a shared plane, even where the adjacent packets
    # splice at different angles. Flatten gradually at the support planes.
    edge = min(1., k / 56., (total-1-k) / 56.)
    if hybrid:
        edge *= _freedom(k, total)
        return (edge*(.038*sin(.035*k) + .009*sin(.071*k)),
                edge*(.046*sin(.052*k) + .011*sin(.028*k)))
    return (edge*(.047 if loose else .019)*sin(.035*k),
            edge*(.059 if loose else .025)*sin(.052*k))


def _block(poses, loose, hybrid=False):
    """Close each sheet around a narrow folded lip. The shared deflection
    field flattens at the floor and at the removable letter's contact plane.
    """
    vertices, faces, uv, colors = [], [], [], []
    rng = Random(31029)
    n = len(_RIM)
    for i, (cx, cy, yaw, level, pitch, stock) in enumerate(poses[:-1]):
        dx = HALF_WIDTH*rng.uniform(.981, 1.012)
        dy = HALF_DEPTH*rng.uniform(.977, 1.012)
        if hybrid:
            cx, cy, yaw = _fit_slot(cx, cy, yaw, dx, dy)
        c, s = cos(yaw), sin(yaw)
        phase = rng.uniform(0., 2*pi)
        bottom = _slope(i, len(poses), loose, hybrid)
        top = _slope(i+1, len(poses), loose, hybrid)
        start = len(vertices)
        for layer, (inset, height, shade) in enumerate((
                (.026, 0., .47), (0., .68, 1.), (.023, 1., .87))):
            roll, dip = (a+(b-a)*height for a,b in zip(bottom, top))
            # Recess both rims into their own sheet. This preserves a fine
            # shadow line without pushing corners through adjacent sheets.
            sign = 1-layer if 0 < i+height < len(poses)-1 else 0
            for u, v in _RIM:
                lx, ly = (dx-inset)*u, (dy-inset)*v
                x = cx + c*lx - s*ly
                y = cy + s*lx + c*ly
                ripple = .013 + .011*sin(phase + 5*u + 2*v)
                z = level + height*pitch + roll*x + dip*y + sign*ripple
                vertices.append((x, y, z))
                colors.extend((*[a*shade for a in stock], 1.))
            if layer:
                lower = start + (layer-1)*n
                for j in range(n):
                    a, b = lower+j, lower+(j+1) % n
                    faces.append((a, b, b+n, a+n))
                    uv.extend((0., 0., 1., 0., 1., 1., 0., 1.))
        # A triangle fan keeps the contour of the folded corners intact.
        for offset, direction, h, (roll, dip) in (
                (start, -1, 0., bottom), (start+2*n, 1, pitch, top)):
            center = len(vertices)
            vertices.append((cx, cy, level+h + roll*cx + dip*cy))
            colors.extend((*stock, 1.))
            for j in range(n):
                k = (j + direction) % n
                faces.append((center, offset+j, offset+k))
                uv.extend((.5, .5, *[(v+1.)*.5 for v in (*_RIM[j], *_RIM[k])]))
    return vertices, faces, uv, colors


def _curl(x, y, loose):
    # Raised front left corner with a softened diagonal crease, then a
    # shallow return at the opposite lip. Keep the stamp area planar.
    distance = .66*(x + HALF_WIDTH) + .82*(y + HALF_DEPTH)
    fold = max(0., 1. - distance / (4.8 if loose else 3.6))
    lip = max(0., 1. - (HALF_WIDTH - x + y + HALF_DEPTH) / 3.7)
    wave = max(0., -y / HALF_DEPTH)**3
    return ((1.34 if loose else .79)*fold**2 + .12*lip**2 +
            wave*(.033 + .026*sin(.83*x)))


def _letter(loose, pitch):
    """Printed UVs above, neutral paper below, continuous closed edge."""
    vertices, faces, uv, colors = [], [], [], []
    nx, ny = 48, 26
    stride = nx + 1
    cap = stride*(ny + 1)
    for side in (0, 1):
        for j in range(ny+1):
            for i in range(nx+1):
                x = HALF_WIDTH*(2*i/nx - 1)
                y = HALF_DEPTH*(2*j/ny - 1)
                curl = _curl(x, y, loose)
                vertices.append((x + .135*curl*curl, y + .106*curl*curl, curl - side*pitch))
                colors.extend((*IVORY, 1.))
        for j in range(ny):
            for i in range(nx):
                a = side*cap + j*stride + i
                face = (a, a+1, a+1+stride, a+stride)
                faces.append(face[::-1] if side else face)
                for v in faces[-1]:
                    uv.extend((v % stride/nx, (v % cap // stride)/ny))
    ring = (list(range(nx)) + [j*stride+nx for j in range(ny)] +
            [ny*stride+i for i in range(nx, 0, -1)] +
            [j*stride for j in range(ny, 0, -1)])
    for a, b in zip(ring, ring[1:]+ring[:1]):
        faces.append((cap+a, cap+b, b, a))
        uv.extend((0., 0., 1., 0., 1., 1., 0., 1.))
    return vertices, faces, uv, colors, nx*ny


def build(variant, count=750):
    """Return (paper block, upper letter, stamp) in cm, +Y at the far edge.
    With a single letter the paper block is None. No scene setup is required.
    """
    from surface import prints

    if variant not in ("A", "B", "C") or not isinstance(count, int) or count < 1:
        raise ValueError("Expected variant A, B or C and a positive integer count")
    loose = variant in ("B", "C")
    hybrid = variant == "C"
    poses = list(_hybrid_poses(count) if hybrid else _packet_poses(loose, count))
    paper = _paper()
    face_mat, stamp_mat = prints()
    name = f"Archive {variant} {count}"
    body = None
    if count > 1:
        verts, faces, uv, colors = _block(poses, loose, hybrid)
        body = _object(name + " | packets", verts, faces, uv, [paper], colors)
    x, y, yaw, z, pitch, _ = poses[-1]
    if count == 1:
        x = y = yaw = 0.
    elif hybrid:
        # Present the loose corner against the last packet. The curl moves
        # the left corner inwards, but the right lip adds a fraction of a mm.
        px, py, turn = poses[-2][:3]
        x, y, yaw = _fit_slot(.56 - .36*px, -.42 - .25*py,
                              radians(-2.7 if turn >= 0 else 2.7),
                              HALF_WIDTH + .01, HALF_DEPTH + .01)
    else:
        # Make the accessible letter clearly distinct from the packet below.
        x, y, yaw = poses[-2][:3]
        x += .76 if loose else .34
        y -= 1.07 if loose else .53
        yaw += radians(-10. if loose else 4.5)
    verts, faces, uv, colors, front = _letter(loose, pitch)
    letter = _object(name + " | letter", verts, faces, uv, [face_mat, paper], colors)
    for poly in letter.data.polygons:
        poly.material_index = int(poly.index >= front)
        poly.use_smooth = poly.index < 2*front
    letter.location = (x, y, z + pitch)
    letter.rotation_euler.z = yaw

    # Local stamp coordinates, with a slight hand-applied skew.
    corners = [(-1.8, -1.58, 0.), (1.8, -1.58, 0.), (1.8, 1.58, 0.), (-1.8, 1.58, 0.)]
    stamp = _object(name + " | stamp", corners, [(0, 1, 2, 3)],
                    [0., 0., 1., 0., 1., 1., 0., 1.], [stamp_mat])
    stamp.parent = letter
    stamp.location = (7.73, 2.87, .009)
    stamp.rotation_euler.z = radians(-3.5)
    return body, letter, stamp
