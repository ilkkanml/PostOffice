# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a thirty-minute study run without overwriting a player's save?
import ast
from pathlib import Path
import unittest
from unittest.mock import patch

from FirstShiftStudy import DURATION, profile


class StudyChecks(unittest.TestCase):
    default=Path('Saved/PostOffice/Vardiya.json')
    pilot=['-Campaign','-First30Profile=V42','-First30Pilot','-RenderOffscreen']
    verify=['-Campaign','-First30Profile=R42','-First30Verify','-RenderOffscreen']

    def test_normal_new_campaign_only(self):
        with patch.object(Path,'exists',return_value=False):
            self.assertEqual(profile(self.default,self.pilot),self.default.with_name('Ilk30_V42.json'))
            for flag in ('-RoomPreview','-RestoreCampaign','-ShiftTest','-First30Profile=V42','-First30Verify'):
                with self.assertRaises(ValueError):
                    profile(self.default,self.pilot+[flag])
            for name in ('../Vardiya','OdaTesti','', 'V4','v42','V420','V42.saving'):
                with self.assertRaises(ValueError):
                    profile(self.default,['-First30Profile='+name])
            with self.assertRaises(ValueError):
                profile(self.default,['-First30Pilot'])

    def test_exclusive_creation(self):
        for suffix in ('.saving','.json'):
            with patch.object(Path,'exists',lambda p:p.suffix==suffix):
                with self.assertRaises(FileExistsError):
                    profile(self.default,self.pilot)
        with self.assertRaises(FileExistsError):
            profile(self.default,self.pilot[:-1])

    def test_load_only(self):
        with patch.object(Path,'is_file',return_value=True):
            self.assertEqual(profile(self.default,self.verify),self.default.with_name('Ilk30_R42.json'))
            with self.assertRaises(ValueError):
                profile(self.default,self.verify[:-1])
        with patch.object(Path,'is_file',return_value=False):
            with self.assertRaises(ValueError):
                profile(self.default,self.verify)

    def test_no_shortcuts(self):
        self.assertEqual(DURATION,1800)
        for f in ('FirstShiftRoute.py','FirstShiftLine.py'):
            tree=ast.parse(Path(__file__).with_name(f).read_text(encoding='utf8'))
            for n in ast.walk(tree):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute):
                    self.assertNotIn(n.func.attr,('travel','place','set_actor_location','set_actor_transform',
                        'execute_console_command','set_actor_location_and_rotation','credit','set_game_paused',
                        'set_global_time_dilation','manual_save','restore','spawn_actor_from_class'))
                if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Store):
                    self.assertIsInstance(n.value,ast.Name)
                    self.assertEqual(n.value.id,'self')
                if isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store):
                    self.assertIsInstance(n.value,ast.Name)
                    self.assertEqual(n.value.id,'seen')

