"""Lobby clearance in memory. Pass -- --c-only to skip historical A/B comparisons."""
import sys
from itertools import combinations
from math import cos, radians, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stacks
from surface import GAME

sys.path.insert(0, str(GAME / 'Content/Python'))
import ShiftLobbyPlan as plan


def rotations():
    # Replay only the random draws used to place the lobby piles in ShiftLobby.
    rng = Random(21951)
    for _ in plan.CELLS:
        angle = rng.uniform(-2.8, 2.8)
        rng.randrange(5)
        rng.uniform(-3.1, 3.1)
        rng.choice((0, 180))
        yield radians(-angle)


def cells():
    # 477 is on the aisle. Centre on 476 to include eight real neighbours.
    cx, cy, _ = plan.CELLS[476]
    for i, (angle, (x, y, count)) in enumerate(zip(rotations(), plan.CELLS)):
        if abs(x - cx) <= 25 and abs(y - cy) <= 14:
            # Match the stamp's +Y in Blender to -Y in ShiftLobby.
            place = Matrix.Translation((x-cx, cy-y, 0)) @ Matrix.Rotation(angle, 4, 'Z')
            yield i, (count, place)


def index(items, place):
    points, faces = [], []
    for obj in items:
        matrix = place @ obj.matrix_world
        first = len(points)
        points.extend(matrix @ v.co for v in obj.data.vertices)
        faces.extend(tuple(first+i for i in tri.vertices) for tri in obj.data.loop_triangles)
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


def historical(sites):
    cache = {}
    for key in 'AB':
        for i, (count, place) in sites.items():
            block, top, stamp = stacks.build(key, count)
            bpy.context.view_layer.update()
            cache[key, i] = index([block], place), index([top, stamp], place)
    for label, edge in [('all-A', ()), ('B477', (477,)), ('row-B', (467, 477, 487)), ('all-B', sites)]:
        bank = {i: cache['B' if i in edge else 'A', i] for i in sites}
        body_hits, top_hits = [], []
        for i, j in combinations(bank, 2):
            a, b = bank[i]
            c, d = bank[j]
            if a.overlap(c):
                body_hits.append((i, j))
            if a.overlap(d) or b.overlap(c) or b.overlap(d):
                top_hits.append((i, j))
        print('CHECK', label, 'of 36 pairs, body', len(body_hits), 'top', len(top_hits),
              'body pairs', body_hits, 'top pairs', top_hits)
    print('PASS completed nine-site geometry check')


def footprint(objects):
    """The convex hull preserves extrema under every planar rotation."""
    points = set()
    for obj in objects:
        if obj is None:
            continue
        matrix = obj.matrix_world
        for vertex in obj.data.vertices:
            p = matrix @ vertex.co
            points.add((p.x, p.y))

    def chain(ordered):
        hull = []
        for x, y in ordered:
            while len(hull) >= 2:
                a, b = hull[-2]
                c, d = hull[-1]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                hull.pop()
            hull.append((x, y))
        return hull[:-1]

    points = sorted(points)
    return chain(points) + chain(reversed(points))


def projected(hull, angle):
    c, s = cos(angle), sin(angle)
    return (max(abs(c*x-s*y) for x, y in hull),
            max(abs(s*x+c*y) for x, y in hull))


def all_sites(groups):
    """Use the actual C meshes, including the bent top and parented stamp.
    Check every recorded angle, plus a bound covering the continuous range.
    """
    angles = list(rotations())
    assert len(angles) == len(plan.CELLS) == 1204
    assert max(map(abs, angles)) <= radians(2.8)
    # Verify distinct 25 x 14 cm slots in the actual floor plan.
    ordered = sorted(plan.CELLS)
    for i, (x, y, _) in enumerate(ordered):
        for j in range(i+1, len(ordered)):
            other_x, other_y, _ = ordered[j]
            if other_x-x >= 25:
                break
            assert abs(other_y-y) >= 14, (x, y, other_x, other_y)
    limit = sin(radians(2.8))
    for count, group in groups.items():
        hull = footprint(group)
        # |sin(theta)| <= limit and |cos(theta)| <= 1 for the whole range.
        assert all(abs(x)+limit*abs(y) < 12.5 and abs(y)+limit*abs(x) < 7.
                   for x, y in hull), ('C turn envelope', count)
        if count in (750, 375, 1):
            widths, depths = zip(*(projected(hull, angle) for angle in angles))
            assert max(widths) < 12.5 and max(depths) < 7.
            print('CHECK C', count, 'at', len(angles), 'angles; minimum slot margins cm',
                  round(12.5-max(widths), 5), round(7.-max(depths), 5))


def hybrid(sites):
    # Reuse one object group per fill count. Build trees for only nine sites
    # at a time. A one-letter site has no body, just a letter and its stamp.
    counts = {n for n, _ in sites.values()} | {750, 375, 1}
    groups = {n: stacks.build('C', n) for n in sorted(counts)}
    bpy.context.view_layer.update()
    all_sites(groups)
    for fill in (None, 750, 375, 1):
        bank = {}
        for i, (count, place) in sites.items():
            body, letter, stamp = groups[fill or count]
            bank[i] = (index([body], place) if body is not None else None,
                       index([letter, stamp], place))
        body_hits, top_hits = [], []
        for i, j in combinations(bank, 2):
            a, b = bank[i]
            c, d = bank[j]
            if a is not None and c is not None and a.overlap(c):
                body_hits.append((i, j))
            if ((a is not None and a.overlap(d)) or
                    (c is not None and b.overlap(c)) or b.overlap(d)):
                top_hits.append((i, j))
        print('CHECK C', fill or 'actual stock', 'of 36 pairs, body',
              len(body_hits), 'top', len(top_hits), 'body pairs', body_hits, 'top pairs', top_hits)
        assert not body_hits and not top_hits, ('C intersections', fill)
    print('PASS C 4 x 36 neighbour pairs and 3 x 1204 rotated footprints')


def check():
    sites = dict(cells())
    assert len(sites) == 9 and sites[477][0] == 750
    if '--c-only' not in sys.argv:
        historical(sites)
    hybrid(sites)


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Use a fresh background session')
    check()
