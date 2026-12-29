"""Itemwerte für die Rangfolge. Keine zusätzlichen Schadensannahmen."""
from view.lang import tr
from collections import Counter
import re
from simulator import properties, LEVEL, num

GROUPS={
tr('Waffen','Weapons'):{
 'base-min':tr('Waffe · Grundschaden min.','Weapon · Minimum base damage'), 'base-max':tr('Waffe · Grundschaden max.','Weapon · Maximum base damage'),
 'swing':tr('Angriffsgeschwindigkeit % (IAS)','Increased attack speed % (IAS)'),'dmg%':tr('Erhöhter Schaden % (ED)','Enhanced damage % (ED)'),
 'dmg-min':tr('Zusatzschaden min.','Added minimum damage'),'dmg-max':tr('Zusatzschaden max.','Added maximum damage'),
 'att':tr('Angriffswert (AR)','Attack rating (AR)'),'att%':tr('Angriffswert %','Attack rating %'),'dmg-demon':tr('Schaden gegen Dämonen %','Damage to demons %'),
 'dmg-undead':tr('Schaden gegen Untote %','Damage to undead %'),'crush':tr('Vernichtender Schlag % (CB)','Crushing blow % (CB)'),
 'deadly':tr('Todesschlag % (DS)','Deadly strike % (DS)'),'openwounds':tr('Offene Wunden %','Open wounds %'),'pierce':tr('Durchbohren %','Pierce %'),
 'ignore-ac':tr('Zielverteidigung ignorieren','Ignore target defense'),'reduce-ac':tr('Zielverteidigung senken %','Reduce target defense %'),
 'slow':tr('Gegner verlangsamen %','Slow target %'),'knock':tr('Rückstoß','Knockback'),'noheal':tr('Monsterheilung verhindern','Prevent monster heal'),
 'freeze':tr('Ziel einfrieren','Freeze target'),'lifesteal':tr('Lebensabsaugung %','Life stolen per hit %'),'manasteal':tr('Manaabsaugung %','Mana stolen per hit %')},
tr('Zauber und Elemente','Spells and elements'):{
 'allskills':tr('Alle Fertigkeiten','All skills'),'sor':tr('Alle Zauberinnenfertigkeiten','All Sorceress skills'),'fireskill':tr('Feuerfertigkeiten','Fire skills'),
 'coldskill':tr('Kältefertigkeiten','Cold skills'),'lightningskill':tr('Blitzfertigkeiten','Lightning skills'),
 'pierce-dmg':tr('Physische Resistenz des Gegners senken %','Reduce enemy physical resistance %')},
tr('Schutz','Defense'):{
 'base-ac':tr('Basisverteidigung min.','Minimum base defense'),'ac':tr('Zusätzliche Verteidigung','Added defense'),'ac%':tr('Verbesserte Verteidigung %','Enhanced defense %'),
 'ac-miss':tr('Verteidigung gegen Geschosse','Defense vs. missiles'),'ac-hth':tr('Verteidigung im Nahkampf','Defense vs. melee'),
 'block':tr('Blockchance %','Chance to block %'),'blockrate':tr('Blockgeschwindigkeit % (FBR)','Faster block rate % (FBR)'),
 'balance':tr('Treffererholung % (FHR)','Faster hit recovery % (FHR)'),'red-dmg':tr('Physische Schadensreduktion','Physical damage reduction'),
 'red-dmg%':tr('Physische Schadensreduktion %','Physical damage reduction %'),'red-mag':tr('Magieschaden reduziert','Magic damage reduced'),
 'res-mag':tr('Magieresistenz %','Magic resistance %'),'nofreeze':tr('Einfrieren unmöglich','Cannot be frozen'),'half-freeze':tr('Halbe Erstarrungsdauer','Half freeze duration'),
 'res-pois-len':tr('Giftdauer reduziert %','Poison length reduced %'),'thorns':tr('Schaden an Angreifern','Attacker takes damage')},
tr('Versorgung und Fund','Sustain and loot'):{
 'regen':tr('Leben auffüllen','Replenish life'),'regen-mana':tr('Manaregeneration %','Mana regeneration %'),'mana-kill':tr('Mana pro Kill','Mana per kill'),
 'heal-kill':tr('Leben pro Kill','Life per kill'),'hp%':tr('Maximales Leben %','Maximum life %'),'mana%':tr('Maximales Mana %','Maximum mana %'),
 'dmg-to-mana':tr('Schaden zu Mana %','Damage taken goes to mana %'),'move':tr('Schneller gehen und rennen % (FRW)','Faster run/walk % (FRW)'),
 'mag%':tr('Magiefund % (Magic Find, MF)','Magic find % (MF)'),'gold%':tr('Goldfund % (GF)','Gold find % (GF)'),'addxp':tr('Erfahrung %','Experience %'),
 'cheap':tr('Händlerpreise reduziert %','Reduced vendor prices %'),'indestruct':tr('Unzerstörbar','Indestructible'),'light':tr('Lichtradius','Light radius')},
}
for element,title in [('fire',tr('Feuer','Fire')),('ltng',tr('Blitz','Lightning')),('cold',tr('Kälte','Cold')),('pois',tr('Gift','Poison')),('mag',tr('Magie','Magic'))]:
    group=GROUPS[tr('Zauber und Elemente','Spells and elements')]
    group['extra-'+element]=title+tr('schaden der Fertigkeiten %',' skill damage %')
    group['pierce-'+element]=title+tr('resistenz des Gegners senken %',' resistance reduction vs. enemies %')
    if element!='pois':
        group['dmg-'+element]=title+tr('schaden der Waffe Ø',' weapon damage (average)')
        GROUPS[tr('Schutz','Defense')]['abs-'+element]=title+tr('absorption',' absorption')
        GROUPS[tr('Schutz','Defense')]['abs-'+element+'%']=title+tr('absorption %',' absorption %')
    if element!='mag':
        GROUPS[tr('Schutz','Defense')]['res-'+element+'-max']='Max. '+title+tr('resistenz %',' resistance %')

STATIC={k for group in GROUPS.values() for k in group}
TRIGGERS={'aura':'Aura','oskill':tr('Fremdfertigkeit','Off-class skill'),'hit-skill':tr('Bei Treffer %','On striking %'),'gethit-skill':tr('Bei erlittenem Treffer %','When struck %'),
          'att-skill':tr('Bei Angriff %','On attack %'),'kill-skill':tr('Bei Kill %','On kill %'),'death-skill':tr('Bei Tod %','On death %'),'levelup-skill':tr('Bei Stufenaufstieg %','On level up %')}
SAVED={16:'ac%',17:'dmg%',19:'att',20:'block',21:'dmg-min',22:'dmg-max',27:'regen-mana',
       31:'ac',32:'ac-miss',33:'ac-hth',34:'red-dmg',35:'red-mag',36:'red-dmg%',37:'res-mag',
       40:'res-fire-max',42:'res-ltng-max',44:'res-cold-max',46:'res-pois-max',60:'lifesteal',
       62:'manasteal',74:'regen',76:'hp%',77:'mana%',78:'thorns',79:'gold%',80:'mag%',81:'knock',
       85:'addxp',86:'heal-kill',87:'cheap',89:'light',93:'swing',96:'move',99:'balance',
       102:'blockrate',110:'res-pois-len',114:'dmg-to-mana',115:'ignore-ac',116:'reduce-ac',117:'noheal',
       118:'half-freeze',119:'att%',121:'dmg-demon',122:'dmg-undead',127:'allskills',134:'freeze',
       135:'openwounds',136:'crush',138:'mana-kill',141:'deadly',142:'abs-fire%',143:'abs-fire',
       144:'abs-ltng%',145:'abs-ltng',146:'abs-mag%',147:'abs-mag',148:'abs-cold%',149:'abs-cold',
       150:'slow',152:'indestruct',153:'nofreeze',156:'pierce',329:'extra-fire',330:'extra-ltng',
       331:'extra-cold',332:'extra-pois',333:'pierce-fire',334:'pierce-ltng',335:'pierce-cold',
       336:'pierce-pois',357:'extra-mag',358:'pierce-mag',366:'pierce-dmg'}
PER_LEVEL={218:'dmg-max',219:'dmg%',234:'abs-cold',235:'abs-fire',236:'abs-ltng',239:'gold%',
           240:'mag%',243:'dmg-demon',244:'dmg-undead',248:'openwounds',250:'deadly'}
EVENT={195:'att-skill',196:'kill-skill',197:'death-skill',198:'hit-skill',199:'levelup-skill',201:'gethit-skill'}
MULTI={k:[k.split('-')[0]+'-'+e for e in ('fire','ltng','cold','pois')] for k in ('extra-elem','pierce-elem')}
MULTI['abs-all%']=['abs-'+e+'%' for e in ('fire','ltng','cold','mag')]
MULTI['res-all-max']=['res-'+e+'-max' for e in ('fire','ltng','cold','pois')]


class Bonuses:
    def __init__(self,model):
        self.model=model
        self.level=model.profile['level'] if model.profile else LEVEL
        self.names={r['*id']:r['skill'] for k,r in model.data.items() if k.startswith('skills:') and '*id' in r and 'skill' in r}

    def row(self,r,prefix=''):
        result=Counter()
        for _,code,param,lo,hi in properties(r,prefix):
            if code.endswith('/lvl'):
                code={'dmg/lvl':'dmg-max'}.get(code,code[:-4])
                if code in STATIC and param.lstrip('-').isdigit():
                    result[code]+=self.level*int(param)//8
                continue
            if not lo.lstrip('-').isdigit():
                continue
            a=int(lo)
            b=int(hi) if hi.lstrip('-').isdigit() else a
            if code in TRIGGERS:
                result[code+':'+self.names.get(param,param)]+=a
                continue
            if code in ('dmg-fire','dmg-cold','dmg-ltng','dmg-mag','dmg-elem'):
                for element in (('fire','cold','ltng') if code=='dmg-elem' else [code[4:]]):
                    result['dmg-'+element]+=(a+b)/2
                continue
            if code=='dmg':
                amount=a if self.model.roll=='min' else b
                result['dmg-min']+=amount
                result['dmg-max']+=amount
                continue
            if code=='dmg-norm':
                result['dmg-min']+=a
                result['dmg-max']+=b
                continue
            if code in ('cold-min','cold-max','fire-min','fire-max','ltng-min','ltng-max'):
                result['dmg-'+code.split('-')[0]]+=a/2
                continue
            if code=='skilltab':
                code={'3':'fireskill','4':'lightningskill','5':'coldskill'}.get(param,code)
            if re.fullmatch('(swing|move|block|balance)[123]',code):
                code='blockrate' if code.startswith('block') else code[:-1]
            for k in MULTI.get(code,[code]):
                if k in STATIC:
                    result[k]+=a if self.model.roll=='min' else b
        return result

    def saved(self,obj):
        result=Counter()
        for number,values in obj['mods']:
            if not values:
                continue
            if number==111:
                result['dmg-min']+=values[0]
                result['dmg-max']+=values[0]
            elif number in SAVED:
                result[SAVED[number]]+=values[0]
            elif number in PER_LEVEL:
                result[PER_LEVEL[number]]+=values[0]*self.level//8
            elif number in (48,50,52,54):
                result[{48:'dmg-fire',50:'dmg-ltng',52:'dmg-mag',54:'dmg-cold'}[number]]+=sum(values[:2])/2
            elif number==83 and values[0]==1:
                result['sor']+=values[-1]
            elif number==188 and values[1]==1 and values[0] in range(3):
                result[('fireskill','lightningskill','coldskill')[values[0]]]+=values[-1]
            elif number==126 and values[0] in (1,2,4):
                result[{1:'fireskill',2:'lightningskill',4:'coldskill'}[values[0]]]+=values[-1]
            elif number in (151,97):
                code='aura' if number==151 else 'oskill'
                result[code+':'+self.names.get(str(values[0]),str(values[0]))]+=values[-1]
            elif number in EVENT and len(values)==3:
                result[EVENT[number]+':'+self.names.get(str(values[1]),str(values[1]))]+=values[2]
        return result

    def item(self,item):
        slot,_,r,_,steps,meta=item
        if not meta['base']:
            return Counter()
        base=self.model.base[meta['base']][1]
        if 'source' in r:
            out=self.saved(r['source'])
        else:
            out=self.row(r,'t1' if '*rune name' in r else '')
            if steps and isinstance(steps[-1][2],list) and steps[-1][0]==meta['base']:
                prefix=['weaponmod','helmmod','shieldmod'][num(base,'gemapplytype')]
                for gem in steps[-1][2]:
                    out.update(self.row(self.model.data['gems:'+gem],prefix))
        if slot=='weapon':
            out['base-min']=num(base,'mindam')
            out['base-max']=num(base,'maxdam')
        else:
            out['base-ac']=num(base,'minac')
        return out

    def total(self,items):
        bonuses=Counter()
        for item in items:
            bonuses.update(self.item(item))
        for row,prefix in self.model.set_rows(items):
            bonuses.update(self.row(row,prefix))
        return bonuses
