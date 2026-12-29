"""Small independent combat checks plus native table and UI integration."""
from collections import Counter
import os
from types import SimpleNamespace
import unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from figur import Window,QApplication
from game import Game
import combat
import heroes


class Arithmetic(unittest.TestCase):
    def test_breakpoints(self):
        for kind,bp,before in [(0,99,13),(1,105,9),(2,125,10),(3,75,11),
                               (4,63,10),(5,99,12),(6,102,11),(7,75,11)]:
            self.assertEqual(combat.cast_frames(kind,bp-1,''),before)
            self.assertEqual(combat.cast_frames(kind,bp,''),before-1)
        self.assertEqual(combat.cast_frames(1,117,'Lightning'),12)

    def test_table_steps(self):
        row={'hitshift':'8','mindam':'1','maxdam':'2','minlevdam1':'2','minlevdam2':'3',
             'minlevdam3':'5','minlevdam4':'7','minlevdam5':'11'}
        self.assertEqual(combat.damage(row,30,True),[1+7*2+8*3+6*5+6*7+2*11,2])
        self.assertEqual(combat.damage({'emin':'4','hitshift':'7','eminlev1':'2'},4),[5,0])

    def test_formula_scope(self):
        m=SimpleNamespace(profile={'hard':{'A':4}},hero_rows={'A':{'param8':'7'}})
        ctx=combat.Rules(m,Counter(),{'enr':(20,25)})
        self.assertEqual(ctx.formula('A',"skill('A'.blvl)*par8+stat('energy'.accr)/5"),33)
        self.assertFalse(ctx.partial)
        self.assertEqual(ctx.formula('A','unsupported(2)'),0)
        self.assertTrue(ctx.partial)

    def test_independent_hands(self):
        m=SimpleNamespace(profile={'kind':4,'hard':{}},hero_code='bar',hero_rows={},anim={},accuracy=100,enemy_res=0)
        ctx=combat.Rules(m,Counter(),{'str':(0,0),'dex':(0,0)})
        b=dict(mindam=10,maxdam=20,wclass='1hs')
        first=(b,Counter({'dmg%':100,'swing':20}),{'mele'})
        second=(b,Counter({'dmg-min':3}),{'mele'})
        pair,f= combat.melee(ctx,'Double Swing',1,{},[first,second])
        self.assertEqual(pair[0][:2],([20,40],30))
        self.assertEqual(pair[1][:2],([13,20],16.5))
        self.assertEqual(f,16)
        self.assertFalse(combat.melee(ctx,'Double Swing',1,{},[first])[0])

    def test_cast_and_mana(self):
        m=SimpleNamespace(profile={'kind':2,'hard':{'Spell':1}},attack='Spell',hero_rows={
            'Spell':dict(etype='mag',emin=10,emax=20,hitshift=8,mana=5,manashift=8)},
            hero_char={'manaregen':100000},pages={'Spell':1},rank_only=False,
            accuracy=100,enemy_res=0)
        a=combat.simulate(m,Counter(),{},200,10,1,None)
        self.assertEqual((a['frames'],a['events'],a['dps']),(15,16,24))
        b=combat.simulate(m,Counter(fcr=125),{},11,10,6,None)
        self.assertEqual((b['frames'],b['events'],b['dps']),(9,2,3))


@unittest.skipUnless(os.getenv('D2R_GAME'),'Local game tables required')
class CombatUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.w=Window(Game(os.environ['D2R_GAME'],os.getenv('D2R_MOD')))
        cls.w.show()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def test_skeletons(self):
        w=self.w
        w.classes.setCurrentIndex(2)
        w.attack.setCurrentIndex(w.attack.findData('Raise Skeleton'))
        m=w.model
        self.assertIn('SKA11HS',m.anim)
        p=m.profile
        p['hard']={'Raise Skeleton':20,'Skeleton Mastery':10}
        ctx=combat.Rules(m,Counter(),{})
        hits,frames,count=combat.pet_attack(ctx,'Raise Skeleton',20,m.hero_rows['Raise Skeleton'])
        if m.hero_rows['Raise Skeleton'].get('mindam'):
            self.assertIn('extra_skelewarriors',m.pet_stat_ids.values())
            self.assertEqual(count,20)
            self.assertEqual(hits,[int((1+7+8+4*5)*1.4),int((2+7+8+4*6)*1.4)])
            self.assertEqual(frames,18)
        else:
            self.assertEqual((count,frames),(8,33))
            self.assertEqual(hits,[int(37*2.19),int(38*2.19)])
        m.pet_limit=2
        w.render()
        one=w.sheet.values[3]
        self.assertEqual(one['pets'],2)
        self.assertAlmostEqual(one['dps'],round(sum(hits)*.25*one['events']/10,2))
        m.accuracy=50
        w.render()
        self.assertAlmostEqual(w.sheet.values[3]['dps'],one['dps']/2,delta=.011)
        m.accuracy=100
        p['hard']['Raise Skeletal Mage']=8
        m.army=True
        w.render()
        combined=w.sheet.values[3]
        self.assertEqual(len(combined['army']),2)
        self.assertAlmostEqual(sum(x[3] for x in combined['army']),combined['dps'],delta=.011)
        m.army=False
        m.pet_limit=0

    def test_pair_search(self):
        w=self.w
        for kind,key in ((4,'Frenzy'),(6,'Dragon Claw')):
            w.classes.setCurrentIndex(kind)
            w.attack.setCurrentIndex(w.attack.findData(key))
            self.assertFalse(w.sheet.values[3]['usable'])
            w.recommend()
            self.assertTrue(heroes.allowed(w,w.gear))
            r=w.sheet.values[3]
            self.assertEqual(len(r['hand_dps']),2)
            self.assertAlmostEqual(sum(r['hand_dps']),r['dps'],delta=.011)
            self.assertGreater(min(r['hand_dps']),0)
            w.select(7)
            w.query.setText('weapons:ktr' if kind==6 else 'weapons:hax')
            self.assertGreater(w.list.count(),0)
            w.equip.click()
            self.assertTrue(w.items[w.gear[7]][5].get('hand'))
            if kind==6:
                self.assertFalse(heroes.fits(w,7,'weapons:hax',w.gear))
            w.reset()
            self.assertEqual(w.gear,w.initial)
