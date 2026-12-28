"""Portable tests. No game files or saved characters are distributed."""
import os
import unittest
from collections import Counter
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from game import Game
from simulator import Model, stats
from planner import catalog, optimize
from boni import Bonuses


class Unit(unittest.TestCase):
    def test_rolls(self):
        src=dict(prop1='cast3',min1='25',max1='35')
        self.assertEqual(stats(src)['fcr'],25)
        self.assertEqual(stats(src,roll='max')['fcr'],35)
        self.assertRaises(ValueError,stats,src,values={'prop1':36})

    def test_capped_resistance(self):
        m=Model.__new__(Model)
        self.assertEqual(m.resistance(Counter({'res-all':180}),'cold'),75)
        self.assertEqual(m.resistance(Counter({'res-all':180,'res-cold-max':10}),'cold'),85)

    def test_skill_tabs(self):
        self.assertEqual(stats(dict(prop1='skilltab',par1='4',min1='2'))['lightningskill'],2)


@unittest.skipUnless(os.getenv('D2R_GAME'),'Set D2R_GAME for integration tests')
class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from figur import QApplication, Window
        cls.app=QApplication.instance() or QApplication([])
        cls.game=Game(os.environ['D2R_GAME'],os.getenv('D2R_MOD'))
        cls.w=Window(cls.game)

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def setUp(self):
        self.w.load_profile(None)
        self.w.build.setCurrentIndex(0)
        self.w.target.setCurrentIndex(0)

    def test_language(self):
        from gewichtung import Editor
        de=os.getenv("D2R_LANG")=="de"
        self.assertEqual(self.w.open_button.text(),"Spielstand öffnen" if de else "Open save")
        self.assertEqual(self.w.suggest.text(),"Beste Ausrüstung simulieren" if de else "Find best gear")
        editor=Editor(self.w)
        self.addCleanup(editor.close)
        self.assertEqual(editor.tabs.tabText(1),"Waffen- und Ausrüstungsboni" if de else "Weapon and gear bonuses")

    def test_slots(self):
        self.assertEqual(len(self.w.gear),10)
        self.assertEqual(len(self.w.character.keys),30)
        self.assertTrue(all(k in self.w.items for k in self.w.gear))
        self.w.show()
        self.app.processEvents()
        self.assertFalse(self.w.grab().isNull())

    def test_mod_rules(self):
        m=self.w.model
        if not os.getenv('D2R_MOD'):
            self.assertTrue(m.classic)
            self.assertIn('Blizzard',m.builds['NovaOrb'])
            self.assertFalse(m.kaan)
        elif m.kaan:
            self.assertEqual(m.item(dict(id='runes:L143@uit'))[1]['fcr'],35)
            self.assertEqual(m.item(dict(id='uniqueitems:210',upgrade=[683]))[5]['base'],'uea')
            self.assertEqual(self.w.sheet.values[-2]['dps'],9986.0)

    def test_search(self):
        for build in ('NovaES','NovaOrb'):
            self.w.build.setCurrentText(build)
            self.w.recommend()
            self.assertGreater(self.w.sheet.values[-2]['dps'],0)

    def test_runes(self):
        m=self.w.model
        spirit=next(uid for uid,it in self.w.items.items() if it[2].get('*rune name')=='Spirit' and uid.endswith('@uit'))
        self.assertRaises(ValueError,m.item,dict(id=spirit,holes=3))
        self.assertRaises(ValueError,m.item,dict(id=spirit,sockets=['r10','r07','r09','r11']))
        self.assertGreater(Bonuses(m).item(self.w.items[spirit])['balance'],0)

    @unittest.skipUnless(os.getenv('D2R_COPY'),'Optional v105 save copy')
    def test_import(self):
        import spielstand
        self.w.load_profile(spielstand.read(os.environ['D2R_COPY'],self.game))
        self.assertEqual(len(self.w.model.profile['points']),30)
