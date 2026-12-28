"""Solo, repeat-kill drop estimates from the selected local game tables."""
from collections import defaultdict
from functools import lru_cache
import csv
from html import escape
from PyQt6.QtWidgets import (QComboBox,QDialog,QHBoxLayout,QLabel,QPushButton,
                             QSpinBox,QTextBrowser,QVBoxLayout)
from boni import Bonuses
from simulator import num
from view.lang import tr

# MonStats ID, display name, area. Special spawns use SuperUniques and Levels.
PLACES={
 'bloodraven':(tr('Blutrabe','Blood Raven'),tr('Friedhof','Burial Grounds')),
 'griswold':('Griswold','Tristram'),
 'The Countess':(tr('Gräfin','Countess'),tr('Turmkeller 5','Tower Cellar 5')),
 'andariel':('Andariel',tr('Katakomben 4','Catacombs 4')),
 'radament':('Radament',tr('Kanalisation 3','Sewers 3')),
 'summoner':(tr('Geisterbeschwörer','Summoner'),tr('Geheime Zuflucht','Arcane Sanctuary')),
 'duriel':('Duriel',tr('Tal Rashas Kammer',"Tal Rasha’s Chamber")),
 'mephisto':('Mephisto',tr('Kerker des Hasses 3','Durance of Hate 3')),
 'izual':('Izual',tr('Ebene der Verzweiflung','Plains of Despair')),
 'diablo':('Diablo',tr('Chaos-Sanktuarium','Chaos Sanctuary')),
 'Pindleskin':(tr('Knochenhaut','Pindleskin'),tr('Nihlathaks Tempel','Nihlathak’s Temple')),
 'nihlathakboss':('Nihlathak',tr('Hallen von Vaught','Halls of Vaught')),
 'baalcrab':('Baal',tr('Weltsteinkammer','Worldstone Chamber'))}
SPECIAL={'Pindleskin':'121','The Countess':'25'}
DIFF=('Normal',tr('Alptraum','Nightmare'),tr('Hölle','Hell'))


def quality(row,kind,delta,mf,bonus):
    factor=250 if kind=='Unique' else 500
    effective=mf*factor//(mf+factor)
    raw=(num(row,kind)-int(delta/num(row,kind+'Divisor')))*128
    chance=max(num(row,kind+'Min'),raw*100//(100+effective))
    return 128/max(128,chance-chance*bonus//1024)


def append(left,right,room):
    # Distribution of misses by occupied slots. Success absorbs probability.
    # A nested class must stop at the remaining cap, even mid-sequence.
    out=defaultdict(float)
    for count,p in left.items():
        if count==room:
            out[room]+=p
        else:
            for n,q in right(room-count).items():
                out[count+n]+=p*q
    return dict(out)


class Drops:
    def __init__(self,model):
        self.model=model
        def rows(name):
            if hasattr(model,'game'):
                return list(model.game.rows(name))
            from simulator import DATA
            with (DATA/(name+'.txt')).open(encoding='latin1',newline='') as f:
                return list(csv.DictReader(f,delimiter='\t'))
        self.ratios={(int(r['Uber']),int(r['Class Specific'])):r for r in rows('itemratio') if r['Version']=='1'}
        self.tc={}
        for r in rows('treasureclassex'):
            name=r['Treasure Class']
            if not name:
                continue
            children=[(r['Item'+str(i)].split(',')[0],num(r,'Prob'+str(i))) for i in range(1,11) if r.get('Item'+str(i))]
            self.tc[name]=(num(r,'Picks'),num(r,'NoDrop'),num(r,'Unique'),num(r,'Set'),children)
        groups=defaultdict(list)
        for code,(table,r) in model.base.items():
            if table not in ('weapons','armor') or r.get('spawnable')!='1':
                continue
            typ=model.data.get('itemtypes:'+r.get('type',''),{})
            weight=num(typ,'rarity')
            if weight:
                groups[table[:4]+str(((num(r,'level')+2)//3)*3)].append((code,weight))
        for name,children in groups.items():
            self.tc.setdefault(name,(1,0,0,0,children))
        self.pool=defaultdict(list)
        for key,r in model.data.items():
            table=key.split(':')[0]
            if table in ('uniqueitems','setitems') and r.get('spawnable')=='1' and not num(r,'disabled') and 'firstladderseason' not in r:
                self.pool[table,r.get('item',r.get('code'))].append(r)
        mons={r['Id']:r for r in rows('monstats')}
        areas={r['Id']:r for r in rows('levels')}
        special={r['Superunique']:r for r in rows('superuniques')}
        self.sources=[]
        for key,(boss,area) in PLACES.items():
            for d,suffix in enumerate(('','(N)','(H)')):
                if key in SPECIAL:
                    r=special.get(key,{})
                    root=r.get('TC'+suffix)
                    level=(num(areas.get(SPECIAL[key],{}),'MonLvlEx'+suffix) if d else num(mons.get(r.get('Class'),{}),'Level'))+3
                else:
                    r=mons.get(key,{})
                    root=r.get('TreasureClass'+suffix)
                    level=num(r,'Level'+suffix)
                if root in self.tc and level:
                    self.sources.append((boss,area,DIFF[d],root,level))

    def share(self,table,code,target,level):
        pool=[r for r in self.pool[table,code] if num(r,'lvl')<=level]
        total=sum(num(r,'rarity') for r in pool)
        return sum(num(r,'rarity') for r in pool if r.get('*id')==target)/total if total else 0

    def rates(self,code,table,target,mfs):
        base=self.model.base[code][1]
        typ=self.model.data.get('itemtypes:'+base.get('type',''),{})
        ratio=self.ratios[bool(base.get('normcode',code)!=code),bool(typ.get('class'))]
        result=[]
        for boss,area,diff,root,level in self.sources:
            share=self.share(table,code,target,level) if table else 1
            if not share:
                continue
            delta=level-num(base,'level')
            def hit(unique,setbonus,mf):
                if not table:
                    return 1
                u=quality(ratio,'Unique',delta,mf,unique)
                return share*(u if table=='uniqueitems' else (1-u)*quality(ratio,'Set',delta,mf,setbonus))
            chances={}
            for mf in mfs:
                if mf not in chances:
                    chances[mf]=probability(self.tc,root,code,lambda u,s:hit(u,s,mf))
            if max(chances.values())>1e-14:
                result.append((boss,area,diff,tuple(chances[mf] for mf in mfs)))
        return sorted(result,key=lambda r:-r[3][1])


def probability(tc,root,code,hit):
    """Expand weighted draws and fixed sequences, keeping at most six items."""
    @lru_cache(None)
    def draw(name,u,s,room):
        if not room:
            return {0:1}
        if name not in tc:
            return {1:1-hit(u,s) if name==code else 1}
        picks,empty,unique,setbonus,children=tc[name]
        u,s=max(u,unique),max(s,setbonus)
        state={0:1}
        if picks<0:
            remaining=-picks
            for child,weight in children:
                for _ in range(min(weight,remaining)):
                    state=append(state,lambda n:draw(child,u,s,n),room)
                    remaining-=1
            return state
        total=empty+sum(w for _,w in children)
        if not total or not picks:
            return state
        def single(n):
            dist=defaultdict(float)
            if empty:
                dist[0]=empty/total
            for child,w in children:
                if w>0:
                    for k,p in draw(child,u,s,n).items():
                        dist[k]+=w*p/total
            return dist
        if picks>100 or total<0 or empty<0:
            raise ValueError(name)
        for _ in range(picks):
            state=append(state,single,room)
        return state
    try:
        return max(0,1-sum(draw(root,0,0,6).values()))
    finally:
        draw.cache_clear()


def percent(value):
    return (f'{value*100:.8f}'.rstrip('0').rstrip('.').replace('.',tr(',','.')) or '0')+' %'


def targets(item,name,model):
    _,_,r,_,steps,meta=item
    source=r.get('source',{})
    code=meta['base']
    if source.get('word') or '*rune name' in r:
        runes=source['sockets'] if source else steps[-1][2]
        return [(model.base[c][1]['name'],c,None,None) for c in dict.fromkeys(runes)]+[
            (model.base[code][1]['name'],code,None,None)]
    if '*id' in r and ('set' in r or 'code' in r):
        return [(name,code,'setitems' if 'set' in r else 'uniqueitems',r['*id'])]
    return [(model.base[code][1]['name'],code,None,None)] if code else []


def breakdown(w,gear):
    bonus=Bonuses(w.model)
    items=[w.items[k] for k in gear]
    sources=[]
    for uid,item in zip(gear,items):
        value=bonus.item(item)['mag%']
        if value:
            sources.append((w.info[uid].name,value))
    total=bonus.total(items)['mag%']
    sets=total-sum(v for _,v in sources)
    if sets:
        sources.append((tr('Setboni','Set bonuses'),sets))
    return int(total),' · '.join(f'{escape(name)} {val:+g}%' for name,val in sources) or '—'


class DropDialog(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.resize(1060,670)
        self.setWindowTitle(tr('Fundorte und Dropchancen','Drop locations and odds'))
        if not hasattr(w,'drop_model'):
            w.drop_model=Drops(w.model)
        self.engine=w.drop_model
        uid=w.preview
        self.options=targets(w.items[uid],w.info[uid].name,w.model)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(20,18,20,18)
        layout.setSpacing(12)
        top=QHBoxLayout()
        layout.addLayout(top)
        top.addWidget(QLabel(tr('Fundorte','Drop locations')))
        self.choice=QComboBox()
        self.choice.addItems([x[0] for x in self.options])
        top.addWidget(self.choice,1)
        top.addWidget(QLabel(tr('Zusätzliches MF, z. B. Charms','Extra MF, e.g. charms')))
        self.extra=QSpinBox()
        self.extra.setStyleSheet('QSpinBox { background:#272324; color:#f5eede; border:1px solid #937243; padding:6px; border-radius:4px }')
        self.extra.setMinimumWidth(118)
        self.extra.setRange(0,9999)
        self.extra.setSuffix(' %')
        self.extra.setKeyboardTracking(False)
        self.extra.setValue(getattr(w,'extra_mf',0))
        top.addWidget(self.extra)
        if len(self.options)>1:
            layout.addWidget(QLabel(tr('Runenwörter werden gebaut. Wähle eine Rune oder die Basis oben.',
                'Runewords must be assembled. Select a rune or the base above.')))
        self.mf=[]
        for title,gear in [(tr('Angelegt','Equipped'),w.gear),(tr('Vorschau','Preview'),w.drop_gear)]:
            mf,text=breakdown(w,gear)
            self.mf.append(mf)
            line=QLabel(f'<b style="color:#eac37e">{title} · {mf} % MF</b> &nbsp; {text}')
            line.setWordWrap(True)
            layout.addWidget(line)
        self.report=QTextBrowser()
        layout.addWidget(self.report,1)
        source=getattr(getattr(w.model,'game',None),'name','ReimaginedKaan5x')
        foot=QLabel(source+' · '+tr('Schätzung pro Kill · Solo · wiederholte Kills · keine Terrorzonen. Nur ausgewählte Gegner. Charms und externe Boni manuell ergänzen. Sonderbedingungen der Mod können abweichen.',
            'Estimated per kill · Solo · repeat kills · no Terror Zones. Selected enemies only. Add charms and external bonuses manually. Special mod conditions may differ.'))
        foot.setWordWrap(True)
        layout.addWidget(foot)
        close=QPushButton(tr('Schließen','Close'))
        close.clicked.connect(self.accept)
        close.setAutoDefault(False)
        layout.addWidget(close)
        self.choice.currentIndexChanged.connect(self.refresh)
        self.extra.valueChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        _,code,table,target=self.options[self.choice.currentIndex()]
        extra=self.extra.value()
        self.parent().extra_mf=extra
        current,preview=[v+extra for v in self.mf]
        if min(current,preview)<0:
            self.report.setPlainText(tr('Negatives MF wird nicht unterstützt.','Negative MF is unsupported.'))
            return
        try:
            rows=self.engine.rates(code,table,target,(0,current,preview) if table else (0,0,0))
        except (KeyError,ValueError,RecursionError,ArithmeticError):
            self.report.setPlainText(tr('Drop-Tabelle nicht unterstützt.','Unsupported drop table.'))
            return
        if not rows:
            self.report.setPlainText(tr('Kein passender Eintrag bei den geprüften Gegnern. Andere Quellen sind möglich.',
                'No match among the enemies checked. Other sources may exist.'))
            return
        boss,area,diff,(base,now,after)=rows[0]
        def gain(a,b):
            return f'{(b/a-1)*100:+.2f}'.replace('.',tr(',','.'))+' %' if a else '—'
        def odds(v):
            return '1 : '+f'{1/v:,.0f}'.replace(',',tr('.',',')) if v else '—'
        title=tr('Beste geprüfte Quelle mit aktueller Ausrüstung','Best source checked with equipped gear')
        html=f'<span style="color:#eac37e">{title}</span><h2>{boss} · {area} · {diff}</h2>'
        if table:
            html+=tr(f'MF-Effekt gegenüber 0 MF (relativ) <b>{gain(base,now)}</b> · Wechsel gegenüber angelegt <b>{gain(now,after)}</b>',
                f'MF gain over 0 MF (relative) <b>{gain(base,now)}</b> · Swap vs. equipped <b>{gain(now,after)}</b>')
        else:
            html+=tr('MF ändert die Rune oder Basis nicht. Alle Qualitäten und Sockelzahlen zusammen.',
                'MF does not affect the rune or base roll. All qualities and socket counts combined.')
        headers=[tr('Gegner und Gebiet','Enemy and area'),tr('Schwierigkeit','Difficulty'),'0 MF',
                 tr('Angelegt','Equipped')+f' · {current} MF',tr('Vorschau','Preview')+f' · {preview} MF']
        html+='<p></p><table width="100%" cellspacing="2" cellpadding="8"><tr>'+''.join(
            f'<td bgcolor="#403524"><b>{h}</b></td>' for h in headers)+'</tr>'
        for i,(boss,area,diff,values) in enumerate(rows):
            bg='#242c2a' if i%2==0 else '#211e1d'
            html+=f'<tr bgcolor="{bg}"><td><b>{boss}</b><br>{area}</td><td>{diff}</td>'
            for v,color in zip(values,('#ddd7cd','#70ebce','#efc57c')):
                html+=f'<td><b style="color:{color}">{percent(v)}</b><br>{odds(v)}</td>'
            html+='</tr>'
        self.report.setHtml(html+'</table>')
