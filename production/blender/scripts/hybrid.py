"""Build the merged C design, three fill states and a detail view in Blender."""
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as studio
import stacks


def place(key, count, offset):
    group = bpy.data.collections.new(key)
    studio.scene.collection.children.link(group)
    group['count'] = count
    group['presentation_offset_x_cm'] = offset
    for obj in stacks.build('C', count):
        if not obj:
            continue
        for src in list(obj.users_collection):
            src.objects.unlink(obj)
        group.objects.link(obj)
        if not obj.parent:
            obj.location.x += offset
        obj['variant'] = 'C'
    return group


def present():
    studio.draft = '--draft' in sys.argv
    studio.folder = studio.HERE.parents[2] / '.codex-tmp/tmp' if studio.draft else studio.HERE.parent
    studio.setup(studio.draft)
    studio.backdrop()
    light = studio.light
    light('Window', (61, 34, 120), (0, 0, 78), 39, 120, 115000, (.49, .73, 1))
    light('Lamp', (-54, -42, 140), (0, 0, 82), 59, 54, 103000, (1, .77, .5))
    light('Lower rail', (-51, 13, 40), (0, 0, 42), 32, 67, 51000, (1, .56, .27))
    light('Fill', (15, -74, 66), (0, 0, 48), 90, 77, 34500, (.77, .84, 1))
    full = place('C · 750', 750, -30)
    place('C · 375', 375, 0)
    place('C · 1', 1, 30)
    bpy.context.view_layer.update()
    top = next(obj for obj in full.objects if 'letter' in obj.name).location.z
    whole = studio.camera('C · stock', (64, -335, 170), (0, 0, 55), 88, .05)
    upper = studio.camera('C · top', (-11, -39, top+33), (-30, 0, top-1.7), 54, .26)
    edge = studio.camera('C · packets', (0, -66, top+11), (-30, 0, top-13), 59, .14)
    studio.render('HybridTop', upper, (1600, 1050))
    studio.render('Hybrid', edge, (1360, 1440))
    studio.render('HybridProgress', whole, (1440, 1600))
    studio.save('Hybrid')


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Use a fresh background session')
    present()
