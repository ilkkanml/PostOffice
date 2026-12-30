"""Blender study for Gülseren B. Generate smooth pose cages and editable finger keys.

All dimensions are centimetres. A relaxed wrist is at the origin, +X points to
the fingers, +Z towards the palm. Letter and support use the project prop pivots.
"""
from pathlib import Path
from types import ModuleType
from math import cos, exp, pi, sin

import bpy

_ROOT = Path(__file__).resolve().parents[3]
_SOURCE = (_ROOT / '.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice'
           / 'Content/Python/ClerkSculpt.py')
# Private copy of the project's closed web, cuff and fingernail loft functions.
# Loading directly leaves the runtime module and the user's Python path alone.
S = ModuleType('_gulseren_cage')
exec(compile(_SOURCE.read_text(encoding='utf8'), str(_SOURCE), 'exec'), S.__dict__)
S._PROFILE = (S._PROFILE[:3]+((.382,.906),(.415,.966),(.44,.944),(.459,.879),
              (.477,.91),(.495,.851),(.636,.808),(.684,.791),(.712,.854),
              (.733,.835),(.746,.784),(.758,.817))+S._PROFILE[-6:])

# Thenar, metacarpal and interphalangeal sections. The letter rests at z=0;
# the underside of the tray is z=0 and its outside wall is at y=0.
_THUMBS = {
    'relaxed': [(2.88,4.03,.53,1.51), (3.55,4.46,.93,1.40),
                (4.42,4.72,1.29,1.26), (5.47,4.89,1.60,1.11),
                (5.79,4.92,1.70,1.14), (6.19,4.96,1.80,1.06),
                (7.63,5.01,2.04,.94), (8.02,4.99,2.12,1.01),
                (8.34,4.96,2.20,.92), (9.47,4.77,2.58,.91),
                (10.21,4.54,2.89,.70), (10.55,4.37,3.04,.38)],
    'letter': [(-5.26,5.31,-.49,1.52), (-4.59,5.33,.16,1.47),
               (-3.90,4.56,.61,1.32), (-3.21,3.88,.84,1.30),
               (-2.89,3.63,1.04,1.27), (-2.49,3.39,1.17,1.16),
               (-1.03,2.48,1.10,.99), (-.58,2.22,1.06,1.12),
               (-.19,1.99,1.01,.98), (1.20,1.18,.83,.93),
               (1.95,.85,.81,.78), (2.46,.69,.85,.41)],
    'support': [(.73,5.13,-1.99,1.55), (1.40,4.58,-1.10,1.40),
                (2.00,3.86,-.12,1.26), (2.52,3.24,.72,1.12),
                (2.75,2.97,1.02,1.16), (2.93,2.70,1.38,1.06),
                (3.12,1.94,2.53,.96), (3.22,1.63,3.06,1.04),
                (3.29,1.41,3.46,.94), (3.42,1.01,4.50,.94),
                (3.51,.90,5.06,.78), (3.55,.91,5.48,.44)]
}

_FABRICS = {
    'hand': ((.416,.209,.143), .59, 0.),
    'trim': ((.59,.312,.226), .39, 0.),
    'ring': ((.79,.50,.185), .31, .85),
    'cuff': ((.76,.68,.56), .78, 0.),
    'seam': ((.51,.47,.37), .85, 0.),
    'brass': ((.21,.146,.10), .49, .34),
    'sleeve': ((.017,.033,.061), .85, 0.)
}


def _fabric(tag):
    material = bpy.data.materials.get(tag)
    if material:
        return material
    color, roughness, metal = _FABRICS[tag]
    material = bpy.data.materials.new(tag)
    material.diffuse_color = (*color, 1.)
    material.roughness, material.metallic = roughness, metal
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metal
    if tag in ('hand', 'cuff', 'sleeve'):
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.location = (-570, -170)
        noise.inputs['Scale'].default_value = 166.
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-280,-170)
        bump.inputs['Strength'].default_value = .19
        bump.inputs['Distance'].default_value = .012
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return material


def _path(index, root, action, inward):
    length = (7.15,7.83,7.23,5.96)[index]
    spread = (.002,-.002,.009,.028)[index]
    radius = (.947,.974,.912,.795)[index]
    curl = (.074,.123,.183,.24)[index] + action*.14
    lateral = spread + inward*(.006-index*.003)
    p, previous = root, 0.
    samples = []
    for t, profile in S._PROFILE:
        angle = curl
        angle += (.27+.045*index+action*.38)*min(1.,max(0.,(t-.35)/.14))
        angle += (.16+.020*index+action*.21)*min(1.,max(0.,(t-.66)/.11))
        delta = length*(t-previous)
        previous = t
        p = S._add(p,(delta*cos(angle),delta*lateral,delta*sin(angle)))
        samples.append((p, radius*profile, radius*profile*.920))
    return samples


def _cuticle(mesh, frames, thumb):
    # Low convex plates with round proximal edges, a short flat tip and no polish.
    p,f,u,v,w,h = frames[-3 if thumb else -5]
    origin = S._point(p,(v,-h*.962),(f,.01 if thumb else -.042))
    length = 1.24 if thumb else 1.08*w/.7
    rows = []
    for t,breadth in [(-.57,.24),(-.51,.65),(-.39,.90),(-.23,.99),(.21,1.),
                      (.33,.96),(.46,.78),(.49,.38)]:
        top = S._point(origin,(f,t*length),(v,.087*t*t*4.))
        def section(a):
            lateral = cos(a)*breadth
            return S._point(top,(u,lateral*w*.712),
                            (v,.152*lateral*lateral+.083*sin(a)+.007))
        rows.append([section(i*pi/8) for i in range(16)])
    mesh.loft(rows)


def _ease_web(mesh,pose):
    # Relax the web in a local neighbourhood, away from nails and contacts.
    neighbours = [set() for _ in mesh.verts]
    for face in mesh.faces:
        for j,i in enumerate(face):
            neighbours[i].update((face[j-1],face[(j+1)%len(face)]))
    centre = {'letter':(-3.6,4.,-.4), 'support':(1.,4.5,-1.2), 'relaxed':(3.,4.,.6)}[pose]
    weights = []
    for i,p in enumerate(mesh.verts):
        d = S._sub(p,centre)
        w = max(0.,1.-S._dot(d,d)/18.)
        if w>0:
            weights.append((i, w*.72))
    for _ in range(14):
        updated = list(mesh.verts)
        for i,w in weights:
            avg = S._mean(mesh.verts[j] for j in neighbours[i])
            updated[i] = S._add(S._mul(mesh.verts[i],1.-w),S._mul(avg,w))
        mesh.verts = updated


def _sculpt(pose, side, action):
    if pose == 'relaxed':
        S._POSES[pose] = ((9.1,0,0), (1,0,0), (0,1,0), (1,0,0), [])
    groups = {tag:S._Mesh() for tag in _FABRICS}
    skin = groups['hand']
    (at, f, u, v), sockets, thumb = S._palm(skin,pose)
    if pose == 'letter':
        # Roll the thumb base around its web so it grows out of the thenar
        # mound instead of protruding from the edge like a separate cylinder.
        for j,(x,y,z) in enumerate(skin.verts):
            strength = exp(-((x+5.4)**2/8+(y-5.9)**2/3.6))
            skin.verts[j] = (x+.13*strength,y-.95*strength,z+1.23*strength)
    if pose == 'relaxed':
        # Subtle dorsal extensor relief running up to the four knuckles.
        for j,(x,y,z) in enumerate(skin.verts):
            if z >= -.2:
                continue
            swell = .066*sum(exp(-((y-k*(.61+x*.045))/.43)**2) for k in (2.9,1.,-1.,-2.95))
            skin.verts[j] = (x,y,z-swell*max(0.,sin(x*pi/9.5)))
    for i, socket in enumerate(sockets):
        root = S._mean(skin.verts[k] for k in socket)
        if pose=='relaxed':
            samples = _path(i,root,action,1. if side=='R' else -.6)
        else:
            samples = S._finger(pose,i,root,f,u,v)
        frames = S._digit(skin,socket,samples,f,u)
        _cuticle(groups['trim'],frames,False)
        if i==2 and side=='R':
            S._band(groups['ring'],[frames[0]]+frames if pose=='letter' else frames)
    samples=[]
    for j,(x,y,z,r) in enumerate(_THUMBS[pose]):
        effort = action*(j/11.)**1.45
        if pose=='relaxed':
            y -= .59*effort
            z += .76*effort
        elif pose=='letter':
            z += 2.24*effort
            y += 1.15*effort
        else:
            y += 2.1*effort
            z -= .93*effort
        samples.append(((x,y,z),.957*r,.881*r))
    pad = {'letter':(0,0,-1),'support':(0,-1,0),'relaxed':(0,-1,.35)}[pose]
    frames = S._digit(skin,thumb,samples,u,S._mul(f,-1),pad)
    _cuticle(groups['trim'],frames,True)
    skin.subdivide()
    _ease_web(skin,pose)
    if pose!='relaxed':
        def seat(x,y,z):
            if pose=='letter':
                w = min(1.,max(0.,(x+1.)*.5))
                z += w*(.084 if z<0 else -.066)
            else:
                y -= .168*max(0.,min(1.,z*.35))
                if z<-.18:
                    z += .14*max(0.,min(1.,1.-y*.55))
            return x,y,z
        for tag in ('hand','trim','ring'):
            obj = groups[tag]
            obj.verts = [seat(*p) for p in obj.verts]
    if not action:
        S._cloth(groups,pose,S._point(at,(f,-9.1)),u,True)
        if pose=='relaxed':
            # Leave the sleeve continuous past the lower edge of a downward view.
            for tag in ('sleeve','brass','seam','cuff'):
                obj=groups[tag]
                obj.verts=[(x,y-.16*max(0.,-x-5.),z) for x,y,z in obj.verts]
    if side=='L':
        for obj in groups.values():
            obj.verts = [(x,-y,z) for x,y,z in obj.verts]
            obj.faces = [face[::-1] for face in obj.faces]
    return {tag:part for tag,part in groups.items() if part.verts}


def build(pose,side):
    """Link individual mesh objects in canonical grip coordinates. Return those objects.

    Set Gather (idle) or Release (prop) in [0,1] to audition deformations.
    These keys are intentionally unanimated for independent timing in the host.
    """
    if pose not in _THUMBS or side not in ('L','R'):
        raise ValueError((pose,side))
    cage = _sculpt(pose,side,0.)
    motion = _sculpt(pose,side,1.)
    result = []
    for tag,group in cage.items():
        name = 'B_'+pose+side+'_'+tag
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(group.verts, [], group.faces)
        mesh.materials.append(_fabric(tag))
        for face in mesh.polygons:
            face.use_smooth = True
        mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        if tag in motion:
            obj.shape_key_add(name='Basis',from_mix=False)
            key = obj.shape_key_add(name='Gather' if pose=='relaxed' else 'Release',from_mix=False)
            key.data.foreach_set('co',[k for point in motion[tag].verts for k in point])
        result.append(obj)
    return result
