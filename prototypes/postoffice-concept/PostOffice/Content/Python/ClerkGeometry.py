# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can folded cloth, nails and the brass ring use one draw call per limb?
"""Bake only. Keep hand, uniform and prop vertices in the game's centimetres."""
import math

SURFACES=('hand','cuff','sleeve','seam','brass','trim','ring','pants','shoe','sole','lapel','id','ink')
PARTS=('body','left','right','leftShin','rightShin','leftShoe','rightShoe',
       'letterL','letterR','supportL','supportR','relaxedL','relaxedR')
ROOT='/Game/Night/Clerk/'


def mesh_path(key):
    name='letterGrip'+key[-1] if key.startswith('letter') else key
    return ROOT+'SM_Clerk_'+name


def geometry(key):
    """Use the same grip for both hands. Only the right hand has the ring."""
    if key[-1] in ('L','R'):
        from ClerkSculpt import build
        groups=build(key[:-1],bare=True)
        if key.endswith('L'):
            groups.pop('ring',None)
        return groups
    from ClerkUniform import build
    return build(key)


def combine(key):
    """Store finish, fine local grain and printed badge coordinates in UV0."""
    verts,uv,faces=[],[],[]
    mirror=key.endswith('L')
    for tag,m in geometry(key).items():
        start=len(verts)
        code=SURFACES.index(tag)
        for x,y,z in m['vertices']:
            verts.append((x,-y if mirror else y,z))
            if tag=='id':
                s=(y+13.6)/8.2
                t=(138.75-z-.36*s)/5.2
                uv.append((code+.1+.8*s,1.-t))
            else:
                uv.append((code+.5+(x*.84+y*.51)*.005,1.-(z+y*.87-x*.14)*.025))
        for i,j,k in m['triangles']:
            if mirror:
                j,k=k,j
            faces.append((i+start,j+start,k+start))
    normals=[[0.,0.,0.] for p in verts]
    for i,j,k in faces:
        p,q,r=verts[i],verts[j],verts[k]
        ax,ay,az=(q[t]-p[t] for t in range(3))
        bx,by,bz=(r[t]-p[t] for t in range(3))
        x,y,z=ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx
        length=math.hypot(x,y,z)
        if length<1e-8:
            raise ValueError((key,'collapsed face',i,j,k))
        for idx in (i,j,k):
            n=normals[idx]
            n[0]+=x/length
            n[1]+=y/length
            n[2]+=z/length
    unit=[tuple(v/math.hypot(*n) for v in n) for n in normals]
    return dict(vertices=verts,uv=uv,normals=unit,triangles=faces)

