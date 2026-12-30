# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the physical die clear the raised print through the whole stroke?
"""Engine-free checks for the exported press, in centimetres. Run with python -B."""
import json
import math
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

import PressBody as body
import ShiftPress as press
import ShiftPressArt as art
import StampPeel

EXPORT = Path(__file__).resolve().parents[2] / 'SourceArt/Press/PressBody.json'
# ShiftBuild.hud builds the hand box and each strip from 100-unit engine cubes.
HAND = (18., 31., .2)
STRIP = .07
DIE = next(art._lid())
WIDTH, LENGTH, THICKNESS = DIE[1]


def _clip(poly, rect):
    """Clip a triangle to the vertical prism above a rectangle, retaining Z."""
    for i, bound in enumerate(rect):
        if not poly:
            break
        axis, sign = i // 2, 1 if i % 2 == 0 else -1
        result = []
        a = poly[-1]
        for b in poly:
            da, db = sign*(a[axis]-bound), sign*(b[axis]-bound)
            if (da >= 0) != (db >= 0):
                result.append(tuple(x+(y-x)*da/(da-db) for x, y in zip(a, b)))
            if db >= 0:
                result.append(b)
            a = b
        poly = result
    return poly


def _area(poly):
    """Signed XY area, positive for the top of the plate in Blender winding."""
    return sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(poly, poly[1:]+poly[:1])) / 2


def _boxes():
    """At yaw 90 and pitch zero, ShiftPlay.point maps local (x,y,z) to (-y,x,z)."""
    bx, by, bz = press.BED
    yield 'Hand', (bx, by, bz), HAND
    for name, x, y, z, sx, sy, _ in StampPeel.PIECES:
        x, z, tilt = StampPeel.curl(x, z, 0.)
        if tilt:
            raise ValueError('Unexpected curl before peeling: '+name)
        yield name, (bx-y, by+x, bz+z), (sx, sy, STRIP)


class PressBodyTests(unittest.TestCase):
    def test_die(self):
        """Measure the actual normalized mesh, including the opening in its underside."""
        mesh = body.plate()
        vertices = [(x*WIDTH/100, y*LENGTH/100, (z+50)*THICKNESS/100)
                    for x, y, z in mesh['vertices']]
        left, right, front, back, depth = body.POCKET
        self.assertEqual(body.POCKET, (-13.75, -7.5, 1.05, 7.55, .22))
        self.assertEqual((WIDTH, LENGTH, THICKNESS), (34., 21., .84))
        for values, lo, hi in zip(zip(*vertices), (-17, -10.5, 0), (17, 10.5, .84)):
            self.assertAlmostEqual(min(values), lo, places=5)
            self.assertAlmostEqual(max(values), hi, places=5)
        # Downward-facing lower triangles must leave an actual hole under the recess.
        bottom = ceiling = top = 0.
        edges = Counter()
        for tri in mesh['triangles']:
            points = [vertices[i] for i in tri]
            edges.update(zip(points, points[1:]+points[:1]))
            area = _area(points)
            if abs(area) < 1e-8:
                continue  # vertical wall
            z = points[0][2]
            self.assertTrue(all(abs(p[2]-z) < 1e-6 for p in points))
            inside = _area(_clip(points, body.POCKET[:4]))
            if abs(z) < 1e-6:
                self.assertLess(area, 0)
                self.assertAlmostEqual(inside, 0., places=5)
                bottom -= area
            elif abs(z-depth) < 1e-6:
                self.assertLess(area, 0)
                self.assertAlmostEqual(inside, area, places=5)
                ceiling -= area
            else:
                self.assertAlmostEqual(z, THICKNESS, places=5)
                self.assertGreater(area, 0)
                top += area
        self.assertAlmostEqual(ceiling, (right-left)*(back-front), places=5)
        self.assertAlmostEqual(top, WIDTH*LENGTH, places=5)
        self.assertAlmostEqual(bottom+ceiling, top, places=5)
        # Weld by position across UV seams. Missing or inverted pocket walls fail.
        for a, b in edges:
            self.assertNotEqual(a, b)
            self.assertEqual(edges[b, a], 1, (a, b))

    def test_stroke(self):
        """Check all eight corners of every box with a margin between angle samples."""
        self.assertEqual(len(StampPeel.PIECES), 31)
        self.assertEqual(art._OPEN, 61.)
        left, right, front, back, depth = body.POCKET
        poses = [next(art._swing((DIE,), i/610)) for i in range(611)]
        for name, (x, y, z), (sx, sy, sz) in _boxes():
            corners = [(x+a*sy/2, y+b*sx/2, z+c*sz/2)
                       for a, b, c in product((-1, 1), repeat=3)]
            if name != 'Hand':
                bx, by, bz = press.BED
                self.assertTrue(all(abs(u-bx) < HAND[1]/2 and abs(v-by) < HAND[0]/2
                                    and w > bz+HAND[2]/2 for u, v, w in corners), name)
            # Bounding arc length over half a step covers both directions continuously.
            radius = max(math.hypot(v-art._PIVOT[1], w-art._PIVOT[2]) for _, v, w in corners)
            margin = radius*math.radians(.05)
            for (cx, cy, cz), _, _, (_, _, angle) in poses:
                s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
                # Inverse of art._swing. Measure height from the lower face.
                xs, ys, zs = zip(*((u-cx, (v-cy)*c-(w-cz)*s,
                                   (v-cy)*s+(w-cz)*c+THICKNESS/2) for u, v, w in corners))
                if max(zs)+margin < 0:
                    continue
                self.assertLess(angle, art._OPEN, 'Feed obstructed: '+name)
                self.assertTrue(left < min(xs) and max(xs) < right
                                and front < min(ys)-margin and max(ys)+margin < back
                                and max(zs)+margin < depth, (name, angle, max(zs)))
        # Feed only changes X, along the hinge axis. The open die clears the
        # envelope and all strips without relying on the recess during travel.
        self.assertEqual(press.TRAY[1:], press.BED[1:])
        self.assertLess(press.TRAY[0], press.BED[0])

    def test_feed(self):
        """Clip every exported triangle to the complete swept tray-to-bed footprint."""
        ox, oy, oz = body.ORIGIN
        bx, by, bz = press.BED
        self.assertEqual(body.ORIGIN, (477., 234., 106.3))
        self.assertEqual((bx, by), (ox, oy))
        rect = (press.TRAY[0]-ox-HAND[1]/2, bx-ox+HAND[1]/2,
                by-oy-HAND[0]/2, by-oy+HAND[0]/2)
        groups = json.loads(EXPORT.read_text(encoding='utf-8'))['groups']
        self.assertEqual(len(groups), 5)
        peaks = {}
        for key, group in groups.items():
            vertices = group['vertices']
            for tri in group['triangles']:
                section = _clip([vertices[i] for i in tri], rect)
                if section:
                    peaks[key] = max(peaks.get(key, -math.inf), max(p[2] for p in section))
        for key in ('brass', 'black'):  # feed lip and pad
            self.assertAlmostEqual(oz+peaks[key], 110.86, places=4)
        self.assertAlmostEqual(bz-HAND[2]/2-(oz+max(peaks.values())), .04, places=4)


if __name__ == '__main__':
    unittest.main()
