# PROTOTYPE - NOT FOR PRODUCTION
# Question: Does the corridor filter protect structural and gameplay meshes?
from collections import namedtuple
import unittest
from SurfaceBudget import is_trim

V=namedtuple('Vector','x y z')


class SurfaceBudgetCheck(unittest.TestCase):
    def test_corridor_details(self):
        self.assertTrue(is_trim('SM_railx_26b3d25faf','MI_darkstone',V(5167,-77,7),V(2999,2,7)))
        self.assertTrue(is_trim('Cylinder','MI_iron',V(5377,203,281),V(3209,2.25,2.25)))
        self.assertTrue(is_trim('Cube','MI_goldtile',V(5303.5,-487,.22),V(3193.5,1,.1)))

    def test_other_meshes(self):
        centre=V(5167,-77,7)
        rail=V(2999,2,7)
        for mesh,material,origin,extent in (
                ('Cube','MI_plaster',centre,rail),
                ('Cube','MI_ebony',centre,V(2999,2,155)),
                ('Cube','MI_brass',centre,V(23,2,3)),
                ('Cylinder','MI_iron',V(5167,341,281),rail),
                ('Cube','MI_goldtile',centre,V(2,2999,7)),
                ('SM_Envelope','MI_goldtile',centre,rail)):
            self.assertFalse(is_trim(mesh,material,origin,extent))

