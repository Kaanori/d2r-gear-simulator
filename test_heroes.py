"""Exercise the actual class selector, previews, rankings and save profiles."""
import os
import unittest
from collections import Counter
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from figur import QApplication,Window,Editor,Objective
from game import Game
import heroes


@unittest.skipUnless(os.getenv('D2R_GAME'),'Local game tables required')
class HeroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.w=Window(Game(os.environ['D2R_GAME'],os.getenv('D2R_MOD')))
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def test_all_classes(self):
        w=self.w
        self.assertEqual(w.classes.count(),8)
        for i in [0,2,3,4,5,6,7,1]:
            with self.subTest(kind=i):
                w.classes.setCurrentIndex(i)
                self.app.processEvents()
                m=w.model
                self.assertEqual(w.character.tree.kind,i)
                self.assertEqual(len(w.character.keys),30)
                self.assertTrue(w.metrics.isVisible() and w.suggest.isEnabled())
                self.assertGreater(w.sheet.values[3]['dps'],0)
                if i==1:
                    self.assertFalse(m.generic)
                    self.assertIsNone(m.profile)
                    continue
                self.assertEqual(w.attack.count(),31)
                self.assertEqual(m.attack,heroes.FOCUS[i])
                initial=w.attack.currentIndex()
                for j in range(w.attack.count()):
                    w.attack.setCurrentIndex(j)
                    self.assertLessEqual(sum(m.profile['points']),101)
                    self.assertGreaterEqual(w.sheet.values[3]['dps'],0)
                w.attack.setCurrentIndex(initial)
                self.assertGreater(m.profile['hard'][m.attack],0)
                for key in w.character.keys:
                    self.assertIn(key,m.hero_rows)
                for uid,it in w.items.items():
                    base=it[5]['base']
                    if base:
                        b=m.base[base][1]
                        self.assertEqual(m.data['itemtypes:'+b['type']].get('class',m.hero_code),m.hero_code)
                skill=m.attack
                w.weights={skill:250,'survive':True}
                objective=Objective(w)
                before=objective.bonus(Counter(),'')
                self.assertEqual(objective.bonus(Counter(classskills=1),'')-before,250)
                self.assertEqual(objective.bonus(Counter({'tab:'+str(m.pages[skill]):1}),'')-before,250)
                self.assertEqual(objective.bonus(Counter({'skill:'+skill:2}),'')-before,500)
                w.query.setText('Harlequin Crest')
                self.assertTrue(w.equip.isEnabled())
                w.equip.click()
                self.assertEqual(w.gear[0],'uniqueitems:248')
                w.reset()
                self.assertEqual(w.gear,w.initial)
                w.recommend()
                self.assertTrue(heroes.allowed(w,w.gear))
                self.assertTrue(w.sheet.values[3]['usable'])
                self.assertNotEqual(w.gear,w.initial)
                self.assertGreater(w.sheet.values[3]['rank'],m.profile['hard'][skill])
                w.target.setCurrentIndex(1)
                self.assertGreater(w.sheet.values[3]['dps'],0)
                w.target.setCurrentIndex(0)
                w.reset()
                if i==0:
                    uid=next(k for k,it in w.items.items() if it[0]=='weapon' and heroes.two_handed(m,it))
                    gear=heroes.swap(w,w.gear,6,uid)
                    self.assertEqual(gear[7],'empty:7')
                    self.assertTrue(heroes.allowed(w,gear))
                    gear[7]='armor:buc'
                    self.assertFalse(heroes.allowed(w,gear))
                if i==2:
                    w.attack.setCurrentIndex(w.attack.findData('Raise Skeleton'))
                    self.assertTrue(m.rank_only)
                    self.assertEqual(w.numbers['dps'][0].text(),'—')
                    editor=Editor(w)
                    self.assertIn('Raise Skeleton',editor.fields)
                    self.assertIn('item:classskills',editor.bonus_fields)
                    editor.close()
                    editor.deleteLater()
                w.weights=w.default_weights.copy()

    def test_sorceress_selection(self):
        w=self.w
        w.load_profile(None)
        w.build.setCurrentIndex(2)
        self.assertTrue(w.model.generic)
        self.assertEqual(w.attack.count(),31)
        self.assertEqual(w.model.attack,'Fire Ball')
        for i in range(w.attack.count()):
            w.attack.setCurrentIndex(i)
            self.assertLessEqual(sum(w.model.profile['points']),101)
        w.build.setCurrentIndex(0)
        self.assertFalse(w.model.generic)
        self.assertTrue(w.target.isVisible())

    def test_imported_profile(self):
        w=self.w
        p=heroes.theory(w.model,2)
        del p['theory']
        p['base']['dex']=25
        p['points'][4]=18
        p['points'][0]=1
        w.load_profile(p)
        self.addCleanup(w.load_profile,None)
        self.assertEqual(w.model.attack,'Raise Skeleton')
        self.assertTrue(w.model.rank_only)
        self.assertEqual(w.weights['Raise Skeleton'],100)
        self.assertFalse(w.classes.isVisible())
        self.assertTrue(w.suggest.isEnabled())
        w.recommend()
        self.assertGreater(w.sheet.values[3]['rank'],18)
        w.reset()
        self.assertEqual(w.sheet.values[3]['rank'],18)
