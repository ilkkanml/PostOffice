# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the registered press remain aligned through every handoff?
"""Fit the Blender base to the published night desk without rebuilding the map."""

import ShiftPress as P

ROOT = '/Game/Night/PressBody'
SURFACES = '/Game/Night/Surfaces'
FINISHES = ('teal','iron','brass','black','chalk')
ORIGIN = P.BODY_ORIGIN
# X0, X1, Y0, Y1 on the iron die's lower face, then relief depth in centimetres.
POCKET = (-13.75,-7.5,1.05,7.55,.22)


def plate():
    """Closed die with a shallow recess for the raised stamp. Retain the cube pivot."""
    x0,x1,y0,y1,depth = POCKET
    xs = (-17.,x0,x1,17.)
    ys = (-10.5,y0,y1,10.5)
    z0,z1 = -.42,.42
    pos, normals, uv, faces = [],[],[],[]

    def face(points,normal):
        origin = len(pos)
        for x,y,z in points:
            pos.append((100*x/34,100*y/21,100*z/.84))
            normals.append(normal)
        uv.extend(((0.,0.),(1.,0.),(1.,1.),(0.,1.)))
        faces.extend([(origin,origin+1,origin+2),(origin,origin+2,origin+3)])

    def wall(a,b,bottom,top,normal):
        face([(*a,bottom),(*b,bottom),(*b,top),(*a,top)],normal)

    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        wall((l,ys[0]),(r,ys[0]),z0,z1,(0,-1,0))
        wall((r,ys[-1]),(l,ys[-1]),z0,z1,(0,1,0))
        for j,(a,b) in enumerate(zip(ys,ys[1:])):
            z = z0+depth if i==j==1 else z0
            face([(l,a,z1),(r,a,z1),(r,b,z1),(l,b,z1)],(0,0,1))
            face([(l,b,z),(r,b,z),(r,a,z),(l,a,z)],(0,0,-1))
    for a,b in zip(ys,ys[1:]):
        wall((xs[0],b),(xs[0],a),z0,z1,(-1,0,0))
        wall((xs[-1],a),(xs[-1],b),z0,z1,(1,0,0))
    wall((x0,y0),(x0,y1),z0,z0+depth,(1,0,0))
    wall((x1,y1),(x1,y0),z0,z0+depth,(-1,0,0))
    wall((x1,y0),(x0,y0),z0,z0+depth,(0,1,0))
    wall((x0,y1),(x1,y1),z0,z0+depth,(0,-1,0))
    return dict(vertices=pos,normals=normals,uv=uv,triangles=faces)


def fit(actors):
    """Reuse the existing base actors. Never replace a lever, cue, paper or joint."""
    import unreal as u
    from ShiftRoute import put
    if '-LegacyPress' in u.SystemLibrary.get_command_line():
        u.log('PRESS PARTS original')
        return ()
    names=['deskpress_'+str(i+1) for i in range(40)]
    if not all(k in actors for k in names):
        raise RuntimeError('Incomplete desk press assembly')
    parts={k:u.load_asset(ROOT+'/SM_Press_'+k) for k in (*FINISHES,'die')}
    colors={k:u.load_asset(SURFACES+'/MI_'+k) for k in FINISHES}
    if not all(parts.values()) or not all(colors.values()):
        raise RuntimeError('Press components missing. Run BakePressBody.py first.')
    for key,finish in zip(names,FINISHES):
        actor=actors[key]
        comp=actor.static_mesh_component
        comp.set_mobility(u.ComponentMobility.MOVABLE)
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        if not comp.set_static_mesh(parts[finish]):
            raise RuntimeError('Press body attachment failed: '+finish)
        comp.set_material(0,colors[finish])
        comp.set_cast_shadow(finish!='chalk')
        actor.set_actor_scale3d(u.Vector(1.,1.,1.))
        put(actor,ORIGIN)

    # The moving shoe is an engine detail: keep its dimensions, actor and Motion track.
    die=actors['desklid_1'].static_mesh_component
    if not die.set_static_mesh(parts['die']):
        raise RuntimeError('Press shoe attachment failed')
    die.set_material(0,colors['iron'])
    replaced=[]
    # G reveals every desk actor in the live index. Keep unused shells out of it.
    for key in names[len(FINISHES):]:
        actor=actors.pop(key)
        actor.set_actor_enable_collision(False)
        actor.set_actor_hidden_in_game(True)
        replaced.append(actor)
    u.log('PRESS PARTS Blender fixed=5 retired=%d shoe=relief'%(len(replaced)))
    return tuple(replaced)
