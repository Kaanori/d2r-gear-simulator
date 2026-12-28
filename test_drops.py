"""Small exhaustive roll checks plus optional tests with installed tables."""
from itertools import product
import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from drops import probability, quality, DropDialog, targets, breakdown


class DropRules(unittest.TestCase):
    def test_six_drop_limit(self):
        tc={'top':(7,1,0,0,[('other',1),('wanted',1)])}
        outcomes=list(product(' ox',repeat=7))
        expected=sum('x' in ''.join(seq).replace(' ','')[:6] for seq in outcomes)/len(outcomes)
        self.assertAlmostEqual(probability(tc,'top','wanted',lambda u,s:1),expected)

    def test_fixed_then_nested(self):
        tc={'top':(-6,0,800,0,[('other',5),('sub',1)]),
            'sub':(3,1,0,900,[('other',1),('wanted',1)])}
        expected=sum(''.join(seq).lstrip().startswith('x') for seq in product(' ox',repeat=3))/27
        self.assertAlmostEqual(probability(tc,'top','wanted',lambda u,s:int((u,s)==(800,900))),expected)

    def test_quality(self):
        row={'Unique':'400','UniqueDivisor':'1','UniqueMin':'6400'}
        self.assertEqual(quality(row,'Unique',0,0,0),1/400)
        self.assertEqual(quality(row,'Unique',0,250,0),128/22755)
        self.assertEqual(quality(row,'Unique',390,100,0),128/6400)
        self.assertEqual(quality(row,'Unique',390,100,1024),1)


@unittest.skipUnless(os.getenv('D2R_GAME'),'Local game tables required')
class DropUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from figur import QApplication,Window
        from game import Game
        cls.app=QApplication.instance() or QApplication([])
        cls.w=Window(Game(os.environ['D2R_GAME'],os.getenv('D2R_MOD')))

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def test_comparison(self):
        w=self.w
        w.select(0)
        w.query.setText("Griffon's")
        self.assertTrue(w.drop_button.isEnabled())
        d=DropDialog(w)
        self.addCleanup(d.close)
        self.assertIn('Baal',d.report.toPlainText())
        self.assertNotIn('Mephisto',d.report.toPlainText())
        engine=d.engine
        self.assertAlmostEqual(engine.share('uniqueitems','ci3','336',99),0.2 if w.model.kaan else 1)
        self.assertEqual(engine.share('uniqueitems','ci3','336',83),0)
        before=d.report.toPlainText()
        d.extra.setValue(110)
        self.assertNotEqual(before,d.report.toPlainText())
        w.query.setText('Harlequin Crest')
        other=DropDialog(w)
        self.addCleanup(other.close)
        self.assertEqual(other.extra.value(),110)
        self.assertGreater(other.mf[1],other.mf[0])
        if w.model.kaan:
            self.assertEqual(other.mf,[265,315])
        self.assertTrue(engine.rates('xsk','setitems','80',(0,200,300)))
        w.query.setText('no-such-item-xyz')
        self.assertFalse(w.drop_button.isEnabled())
        w.query.clear()

    def test_components(self):
        w=self.w
        item=next(it for uid,it in w.items.items() if uid.endswith('@uit') and it[2].get('*rune name')=='Spirit')
        components=targets(item,'Spirit',w.model)
        self.assertEqual([x[1] for x in components],['r07','r10','r09','r11','uit'])
        from drops import Drops
        rows=Drops(w.model).rates('r07',None,None,(0,100,200))
        self.assertTrue(rows)
        self.assertTrue(all(a==b==c for _,_,_,(a,b,c) in rows))

    @unittest.skipUnless(os.getenv('D2R_COPY'),'Optional local save copy')
    def test_save(self):
        import spielstand
        w=self.w
        profile=spielstand.read(os.environ['D2R_COPY'],w.model.game)
        w.load_profile(profile)
        self.addCleanup(w.load_profile,None)
        self.assertGreaterEqual(breakdown(w,w.gear)[0],0)
        for uid in w.gear:
            if w.items[uid][5]['base']:
                self.assertTrue(targets(w.items[uid],w.info[uid].name,w.model))
