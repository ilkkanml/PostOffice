# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can Esc ever close a shift after a failed or blocked save?
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

import CampaignSave as M


class SaveMenu(TestCase):
    def setUp(self):
        self.g=NS(order=None,peeled=False,flying=False,press=NS(phase='idle'),
                  night=NS(events=NS(active=None)),sale=NS(busy=False))
        self.placement=NS(active=False)
        self.link=NS(active=False)
        self.page='pause'
        self.back=self.manual_save=self.toggle_display=self.exit_game=lambda:None
        self.events=[]
        self.message=self.events.append
        self.menu=M.Saves(Path('isolated-test-profile.json'),lambda:self.events.append('quit'))

    def test_busy_controls_stay_visible_and_inert(self):
        for obj,key,value in [(self.g,'order',True),(self.g,'flying',True),
                              (self.g.sale,'busy',True),(self.link,'active',True),
                              (self.placement,'active',True),(self.g.night.events,'active',4)]:
            with self.subTest(field=key),patch.object(obj,key,value),patch.object(M.S,'save') as save:
                rows=self.menu.rows(self)
                self.assertEqual(rows[0][0],'Devam et')
                self.assertEqual(rows[1],('Kaydet',None))
                self.assertEqual(rows[-1],('Kaydet ve çık',None))
                self.assertTrue(M.blocked(self))
                self.assertTrue(any(M.blocked(self)==text for text,_ in rows))
                self.assertFalse(self.menu.write(self,exit_after=True))
                save.assert_not_called()
                self.assertNotIn('quit',self.events)

    def test_failed_exit_can_retry(self):
        def write(path,data):
            self.events.append('saved')
        with patch.object(M.S,'encode',return_value={'v':1}),patch.object(M.S,'save',side_effect=PermissionError):
            self.assertFalse(self.menu.write(self,exit_after=True))
            self.assertEqual(self.page,'pause')
            self.assertFalse(self.menu.quitting)
            self.assertNotIn('quit',self.events)
            self.assertTrue(any('Kaydedilemedi' in text for text,_ in self.menu.rows(self)))
        with patch.object(M.S,'encode',return_value={'v':1}),patch.object(M.S,'save',side_effect=write):
            self.assertTrue(self.menu.write(self,exit_after=True))
            self.assertEqual(self.events[-2:],['saved','quit'])
            self.assertTrue(self.menu.quitting)
            self.assertFalse(self.menu.write(self,exit_after=True))
            self.assertEqual(self.events.count('quit'),1)

    def test_failed_autosave_never_exits_and_manual_save_succeeds(self):
        with patch.object(M.S,'encode',side_effect=ValueError),patch.object(M.S,'save') as save:
            self.assertFalse(self.menu.write(self,automatic=True))
            save.assert_not_called()
            self.assertGreater(self.save_delay,0)
        with patch.object(M.S,'encode',return_value={'v':1}),patch.object(M.S,'save') as save:
            self.assertTrue(self.menu.write(self))
            save.assert_called_once_with(self.menu.path,{'v':1})
            self.assertFalse(self.menu.failed)
        self.assertNotIn('quit',self.events)
        self.assertEqual(self.menu.rows(self)[2][1],self.toggle_display)
