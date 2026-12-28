#!/usr/bin/python3 -B
"""Lokaler Ausrüstungsvergleich mit der Figurenansicht für Diablo II Resurrected."""
import sys
from pathlib import Path
from types import SimpleNamespace
from html import escape

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QPushButton, QTextBrowser, QVBoxLayout,
    QWidget, QGridLayout, QFileDialog, QMessageBox, QDialog)

from simulator import Model, properties, BUILDS
from game import Game
from planner import catalog, optimize
from view import theme
from charakter import Character, Sheet
from balken import Bars
import spielstand
from gewichtung import Editor, Objective, DEFAULT
from view.art import Art
from view.doll import Doll, HERO
from view.sources import read_tables
from view.tip import take_font
from view.widgets import Card, label, box

POSITIONS=['head','neck','tors','belt','feet','glov','weapon','shield','ring','ring']
SLOTS=['head','neck','torso','waist','feet','gloves','right hand','left hand','right ring','left ring']
TITLES=['Helm','Amulett','Rüstung','Gürtel','Stiefel','Handschuhe','Waffe','Schild','Ring rechts','Ring links']
START=['setitems:80','setitems:77','setitems:79','setitems:76','uniqueitems:238','uniqueitems:106',
       'setitems:78','runes:L143@uit','uniqueitems:268','uniqueitems:268']
QUALITY={'uniqueitems':'Unique','setitems':'Set','runes':'Runeword'}
TYPES={'Unique':'Einzigartig','Set':'Set','Runeword':'Runenwort','Normal':'Basis'}
TEXT={'cast1':'Zauberrate %','cast2':'Zauberrate %','cast3':'Zauberrate %',
      'lifesteal':'Lebensabsaugung %','manasteal':'Manaabsaugung %','mag%':'Magiefund %',
      'balance1':'Treffererholung %','balance2':'Treffererholung %','move2':'Laufen %',
      'hp':'Leben','mana':'Mana','hp%':'Leben %','mana%':'Mana %','fcr':'Zauberrate %',
      'sor':'Fertigkeiten der Zauberin','allskills':'Alle Fertigkeiten','all-stats':'Alle Attribute',
      'vit':'Vitalität','enr':'Energie','enr%':'Energie %','res-ltng':'Blitzwiderstand %',
      'res-all':'Alle Widerstände %','extra-elem':'Elementarschaden %','extra-ltng':'Blitzschaden %',
      'extra-cold':'Kälteschaden %','pierce-elem':'Elementardurchdringung %','pierce-ltng':'Blitzdurchdringung %',
      'pierce-cold':'Kältedurchdringung %','regen-mana':'Manaregeneration %','ease':'Anforderungen %',
      'fireskill':'Feuerfertigkeiten','coldskill':'Kältefertigkeiten','lightningskill':'Blitzfertigkeiten',
      'hp/lvl':'Leben nach Stufe','mana/lvl':'Mana nach Stufe','levelreq':'Zusätzliche Stufen',
      'ac':'Verteidigung','ac%':'Verbesserte Verteidigung %','dex':'Geschick','str':'Stärke',
      'res-fire':'Feuerwiderstand %','res-cold':'Kältewiderstand %',
      'res-pois':'Giftwiderstand %','skill-rand':'Zufallsfertigkeit','mana-kill':'Mana pro Kill',
      'balance3':'Treffererholung %','red-mag':'Magieschaden reduziert','ac-miss':'Verteidigung gegen Geschosse'}
METRICS=[('dps','Schaden / s'),('fcr','Zauberrate %'),('frames','Bilder / Zauber'),('mana','Mana'),
         ('restmana','Restmana'),('hp','Leben'),('resthp','Restleben'),('blitzres','Blitzresistenz %')]


def fmt(n):
    return f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))


class Figure(Doll):
    chosen=pyqtSignal(int)

    def _tabs(self):
        return []

    def mousePressEvent(self,event):
        for i,k in enumerate(SLOTS):
            if self.at(*self.slots[k]).contains(event.position()):
                self.point_away()
                self.chosen.emit(i)
                break

    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setPen(QPen(QColor(theme.BRASS_LIGHT),2))
        p.drawRect(self.at(*self.slots[SLOTS[self.selected]]).adjusted(2,2,-2,-2))
        p.end()


class Window(QMainWindow):
    def __init__(self,game):
        super().__init__()
        self.setWindowTitle('D2R Gear Simulator · '+game.name)
        area=QApplication.primaryScreen().availableGeometry()
        self.resize(min(1820,area.width()-40),min(1050,area.height()-70))
        self.setMinimumSize(1080,720)
        self.setStyleSheet(theme.SHEET+'''
            QListWidget::item {padding: 6px 5px; border-radius:4px}
            QListWidget::item:hover {background:#30292a}
            QListWidget::item:selected {background:#483621;color:#ffe4b2}
            QTextBrowser {background:transparent; border:none}
            QLabel#metric {font-size:18px;font-weight:600}
        ''')
        self.model=Model(game)
        self.art=Art(game)
        self.tables=read_tables(game)
        self.codes={k.code:n for n,k in self.tables.kinds.items()}
        try:
            take_font(self.art.read('data/hd/ui/fonts/exocetblizzardot-medium.otf'))
        except (OSError,ValueError,KeyError):
            pass
        self.entries,self.report=catalog(self.model)
        self.items={e['id']:item for e,item in self.entries}
        self.info={uid:self.describe(uid,it) for uid,it in self.items.items()}
        self.start=[]
        for i,k in enumerate(START):
            if k.startswith('runes:'):
                k=next((uid for uid,it in self.items.items() if it[2].get('*rune name')=='Spirit' and it[5]['base']=='uit'),None)
            if k not in self.items or self.items[k][0]!=POSITIONS[i]:
                k=next(uid for uid,it in self.items.items() if it[0]==POSITIONS[i])
            self.start.append(k)
        self.gear=self.start.copy()
        self.suggestions=None
        self.preview=None
        root=QWidget()
        root.setObjectName('inhalt')
        self.setCentralWidget(root)
        layout=QVBoxLayout(root)
        layout.setContentsMargins(22,16,22,16)
        layout.setSpacing(14)
        top=box(QHBoxLayout,12)
        top.addWidget(label('Figur','titel'))
        self.caption=label('Zauberin  ·  Stufe 90  ·  Theorie','untertitel')
        top.addWidget(self.caption)
        self.open_button=QPushButton('Spielstand öffnen')
        self.open_button.clicked.connect(self.open_save)
        top.addWidget(self.open_button)
        self.theory=QPushButton('Zur Theorie')
        self.theory.clicked.connect(lambda:self.load_profile(None))
        self.theory.hide()
        top.addWidget(self.theory)
        self.tree_button=QPushButton('Skillbaum')
        self.tree_button.clicked.connect(self.open_tree)
        top.addWidget(self.tree_button)
        top.addStretch()
        self.build=QComboBox()
        self.build.addItems(list(BUILDS))
        self.target=QComboBox()
        self.target.addItems(['Einzelziel','Gruppe (6)'])
        for widget in (self.build,self.target):
            top.addWidget(widget)
            widget.currentIndexChanged.connect(self.render)
        self.weights=DEFAULT.copy()
        self.weight_button=QPushButton('Gewichtung')
        self.weight_button.clicked.connect(self.edit_weights)
        top.addWidget(self.weight_button)
        self.suggest=QPushButton('Beste Ausrüstung simulieren')
        self.suggest.setProperty('art','haupt')
        self.suggest.setToolTip('Heuristische Katalogsuche für den gewählten Build und das Ziel')
        self.suggest.clicked.connect(self.recommend)
        top.addWidget(self.suggest)
        reset=QPushButton('Zurücksetzen')
        reset.clicked.connect(self.reset)
        top.addWidget(reset)
        layout.addLayout(top)
        self.character=Character(self.model,self.art)
        self.initial=self.start.copy()
        self.original_items=self.items.copy()
        self.original_info=self.info.copy()
        content=box(QHBoxLayout,12)
        layout.addLayout(content,1)
        left=box(QVBoxLayout,10)
        content.addLayout(left,34)
        center=box(QVBoxLayout,10)
        content.addLayout(center,28)
        self.sheet=Sheet(self.art)
        center.addWidget(self.sheet,1)
        self.comparison=label('','leise',wrap=True)
        self.comparison.setTextFormat(Qt.TextFormat.RichText)
        center.addWidget(self.comparison)
        armor=Card('Ausrüstung',padding=12,spacing=6)
        self.doll=Figure('Ausrüstung',HERO)
        self.doll.setMaximumWidth(740)
        self.doll.selected=0
        self.doll.setCursor(Qt.CursorShape.PointingHandCursor)
        self.doll.chosen.connect(self.select)
        armor.add(self.doll)
        left.addWidget(armor)
        self.bars=Bars()
        left.addWidget(self.bars,1)
        self.metrics=metrics=Card('Kampfwerte  ·  10 Sekunden',padding=12,spacing=6)
        self.grid=QGridLayout()
        self.numbers={}
        for i,(k,title) in enumerate(METRICS):
            y,x=divmod(i,4)
            self.grid.addWidget(label(title,'klein'),y*3,x)
            value=label()
            value.setObjectName('metric')
            delta=label(' ','klein')
            self.numbers[k]=(value,delta)
            self.grid.addWidget(value,y*3+1,x)
            self.grid.addWidget(delta,y*3+2,x)
        metrics.add(self.grid)
        self.casts=metrics.add(label('','klein',wrap=True))
        center.addWidget(metrics)
        choices=Card('Gegenstände',padding=12,spacing=9)
        content.addWidget(choices,19)
        self.slot=choices.add(QComboBox())
        self.slot.addItems(TITLES)
        self.slot.currentIndexChanged.connect(self.select)
        self.query=choices.add(QLineEdit())
        self.query.setPlaceholderText('Name, Basis oder ID suchen')
        self.query.setClearButtonEnabled(True)
        self.query.textChanged.connect(self.populate)
        self.kind=choices.add(QComboBox())
        self.kind.addItems(['Alle Qualitäten',*TYPES.values()])
        self.kind.currentIndexChanged.connect(self.populate)
        self.count=choices.add(label('','klein'))
        self.list=choices.add(QListWidget(),1)
        self.list.currentItemChanged.connect(self.chosen)
        self.list.itemDoubleClicked.connect(self.apply)
        detail=Card('Gegenstandswerte',padding=14,spacing=9)
        content.addWidget(detail,20)
        self.name=detail.add(label('','marke',wrap=True))
        self.base=detail.add(label('','leise',wrap=True))
        self.details=detail.add(QTextBrowser(),1)
        self.details.setOpenLinks(False)
        self.equip=detail.add(QPushButton('Anlegen'))
        self.equip.setProperty('art','haupt')
        self.equip.clicked.connect(self.apply)
        self.status=label('','leise',wrap=True)
        layout.addWidget(self.status)
        self.select(0)

    def open_tree(self):
        dialog=QDialog(self)
        dialog.setWindowTitle('Skillbaum · Vorschau')
        dialog.resize(1220,820)
        lay=QVBoxLayout(dialog)
        lay.addWidget(self.character)
        dialog.exec()
        self.character.setParent(None)

    def open_save(self):
        path,_=QFileDialog.getOpenFileName(self,'Spielstandkopie öffnen',str(Path.home()),'Diablo II (*.d2s *.D2S)',
                                           options=QFileDialog.Option.DontUseNativeDialog)
        if path:
            try:
                self.load_profile(spielstand.read(path,self.model.game))
            except Exception as e:
                QMessageBox.warning(self,'Spielstand konnte nicht geladen werden',str(e))

    def load_profile(self,p):
        character=Character(self.model,self.art,p['kind'] if p else 1)
        items=self.original_items.copy()
        info=self.original_info.copy()
        initial=self.start.copy()
        if p:
            p['hard']={k:n for k,n in zip(character.keys,p['points']) if n}
            saved=spielstand.equipment(p,self.model,POSITIONS)
            initial=list(saved)
            items={k:it for k,it in items.items() if p['kind']==1 and it[5]['level']<=p['level']}
            for uid,it in list(items.items()):
                if it[1]['mana/lvl'] or it[1]['hp/lvl']:
                    bonuses=it[1].copy()
                    for _,prop,param,lo,hi in properties(it[2],'t1' if uid.startswith('runes:') else ''):
                        if prop in ('mana/lvl','hp/lvl'):
                            bonuses[prop]=p['level']*int(param)//8
                    items[uid]=(it[0],bonuses,*it[2:])
            info={k:self.describe(k,it) for k,it in items.items()}
            items.update(saved)
            info.update({k:self.describe(k,it) for k,it in saved.items()})
        self.character.deleteLater()
        self.character=character
        self.model.profile=p
        self.items,self.info,self.initial=items,info,initial
        self.caption.setText(f"{p['name']}  ·  Stufe {p['level']}  ·  Kopie" if p else 'Zauberin  ·  Stufe 90  ·  Theorie')
        self.theory.setVisible(bool(p))
        combat=not p or p['kind']==1
        self.metrics.setVisible(combat)
        self.target.setVisible(combat)
        self.build.setVisible(not p)
        self.suggestions=None
        self.weight_button.setEnabled(combat)
        self.suggest.setEnabled(combat and (not p or bool(p['hard'].get('Nova'))))
        self.suggest.setToolTip('Theoretische Katalogsuche für die angezeigte Figur' if self.suggest.isEnabled()
                                else 'Nur für Zauberinnen mit Nova verfügbar')
        self.reset()

    def describe(self,uid,item):
        slot,s,r,_,steps,meta=item
        base=meta['base']
        if not base:
            return SimpleNamespace(name='Leer',raw='',quality='Normal',base='',number=None,sockets=[],details='',count=1,unknown=False)
        quality=QUALITY.get(uid.split(':')[0],'Normal')
        if 'source' in r:
            obj=r['source']
            quality='Runeword' if obj['word'] else {5:'Set',7:'Unique'}.get(obj['quality'],'Normal')
        name=r.get('index') or r.get('*rune name') or r.get('name') or uid
        base_name=self.model.base[base][1].get('name',base)
        sockets=[self.model.base[c][1]['name'] for c in steps[-1][2]] if quality=='Runeword' and steps else []
        if 'source' in r:
            sockets=[self.model.base[c][1]['name'] for c in r['source']['sockets']]
        lines=[f"Stufe {meta['level']} · Stärke {meta['str']} · Geschick {meta['dex']}"]
        data=self.model.base[base][1]
        for lo,hi,title in [('minac','maxac','Basisverteidigung'),('mindam','maxdam','Basisschaden')]:
            if lo in data and hi in data and data[hi]!='0':
                lines.append(f'{title} {data[lo]}–{data[hi]}')
        lines.extend(f'{v:+} {TEXT.get(k,k)}' for k,v in s.items() if v)
        if 'source' in r:
            lines=r['lines'] or [base_name]
        if 'set' in r:
            lines.append(r['set'])
        return SimpleNamespace(name=name,raw=name,quality=quality,base=base_name,number=self.codes.get(base),
                               sockets=sockets,details=';'.join(lines),count=1,unknown=False)

    def select(self,i):
        self.doll.selected=i
        for widget in (self.slot,self.query,self.kind):
            widget.blockSignals(True)
        self.slot.setCurrentIndex(i)
        self.query.clear()
        self.kind.setCurrentIndex(0)
        for widget in (self.slot,self.query,self.kind):
            widget.blockSignals(False)
        self.populate()

    def populate(self):
        i=self.doll.selected
        query=self.query.text().casefold().strip()
        self.list.blockSignals(True)
        self.list.clear()
        matches=[]
        for uid,it in self.items.items():
            if it[0]!=POSITIONS[i] or (uid.startswith('save:') and uid!=self.initial[i]):
                continue
            obj=self.info[uid]
            if self.kind.currentIndex() and TYPES[obj.quality]!=self.kind.currentText():
                continue
            text=obj.name+(' · '+obj.base if obj.quality=='Runeword' else '')
            if query not in (text+' '+uid+' '+obj.base+' '+' '.join(obj.sockets)).casefold():
                continue
            matches.append((uid!=self.gear[i],text,uid))
        for other,text,uid in sorted(matches):
            row=QListWidgetItem(('' if other else '✓  ')+text)
            row.setData(Qt.ItemDataRole.UserRole,uid)
            row.setToolTip(text+' · '+uid)
            row.setForeground(QColor(theme.QUALITY.get(self.info[uid].quality,theme.TEXT)))
            self.list.addItem(row)
        self.count.setText(f'{len(matches)} Treffer'+('  ·  ✓ angelegt' if matches and not min(matches)[0] else ''))
        self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        self.chosen(self.list.currentItem())

    def chosen(self,row):
        self.preview=row.data(Qt.ItemDataRole.UserRole) if row else None
        self.render()

    def render(self):
        i=self.doll.selected
        uid=self.preview
        self.doll.set({s:self.info[k] for s,k in zip(SLOTS,self.gear) if self.info[k].base},self.art,self.tables)
        self.doll.update()
        build=self.build.currentText()
        targets=(1,6)[self.target.currentIndex()]
        def evaluate(gear):
            return self.model.fight(self.model.total([self.items[x] for x in gear]),build,targets)
        now=evaluate(self.gear)
        new=self.gear.copy()
        allowed=True
        if uid:
            new[i]=uid
            if i>=8:
                carry=self.items[uid][2].get('carry1')
                allowed=not carry or carry!=self.items[new[17-i]][2].get('carry1')
        p=self.model.profile
        if p and uid and not uid.startswith('save:'):
            req=self.items[uid][5]
            others=self.model.total([self.items[x] for j,x in enumerate(new) if j!=i])
            attrs=self.model.attributes(others,build)
            allowed=allowed and all(attrs[k][1]>=req[k]*(100+self.items[uid][1]['ease'])//100 for k in ('str','dex'))
        if not allowed:
            new=self.gear.copy()
        after=evaluate(new)
        self.character.show_gear([self.items[x] for x in self.gear],build,targets)
        panel=self.character.panel
        before=panel.levels.copy()
        _,_,old,_,old_damage=self.character.sheet.values
        self.character.show_gear([self.items[x] for x in new],build,targets)
        self.sheet.values=self.character.sheet.values
        self.sheet.update()
        self.bars.compare(panel.tree,panel.points,before,panel.levels)
        _,_,current,_,damage=self.sheet.values
        changes=[]
        def compare(title,a,b):
            if a!=b:
                color=theme.GOOD if b>a else theme.BAD
                changes.append(f'{title} <font color="{color}">{a} → {b}</font>')
        a1=self.model.attributes(old,build)
        a2=self.model.attributes(current,build)
        for k,title in zip(a1,('Str','Gesch','Vit','Ene')):
            compare(title,int(a1[k][1]),int(a2[k][1]))
        for k,title in zip(('fire','ltng','cold','pois'),('Feuer','Blitz','Kälte','Gift')):
            compare(title,self.model.resistance(old,k),self.model.resistance(current,k))
        for key in damage:
            if key in old_damage and damage[key]!=old_damage[key]:
                compare(key+' Ø',round(sum(old_damage[key])/2),round(sum(damage[key])/2))
        self.comparison.setText(('Vorschau   ·   '+'  ·  '.join(changes) if changes else 'Charakterwerte der Vorschau') if new!=self.gear else 'Angelegte Ausrüstung')

        for k,(value,delta) in self.numbers.items():
            value.setText(fmt(now[k]))
            d=round(after[k]-now[k],2)
            delta.setText((('+' if d>0 else '')+fmt(d)) if d else ' ')
            delta.setToolTip(fmt(now[k])+' → '+fmt(after[k]))
            good=d<0 if k=='frames' else d>0
            delta.setStyleSheet('color:'+(theme.GOOD if good else theme.BAD))
        self.casts.setText(f"Nova × {now['nova']}   ·   Orb × {now['orb']}   ·   Energieschild {now['es']} %   ·   Überlebt {fmt(now['sekunden'])} s")
        self.equip.setEnabled(bool(uid and allowed and uid!=self.gear[i]))
        self.equip.setText('Im Simulator anlegen' if self.equip.isEnabled() else
                           'Bereits angelegt' if uid==self.gear[i] else 'Nicht verfügbar')
        self.status.setText(f'{len(self.items):,} Kandidaten   ·   Offline   ·   '.replace(',','.')+
            ('Anforderungen oder Ringregel nicht erfüllt.' if not allowed else
             'Keine Änderung der berechneten Kampfwerte.' if self.equip.isEnabled() and now==after and not changes and before==panel.levels else
             'Vorschau mit diesem Gegenstand. Die farbigen Werte zeigen die Änderung.' if self.equip.isEnabled()
             else 'Platz anklicken und einen Gegenstand auswählen. Maus über dem Bild zeigt die Werte.'))
        if p and p['kind']!=1:
            self.status.setText('Spielstand · Ausrüstung und Fertigkeiten. Kampfvergleich bisher nur für Zauberinnen.')
        elif p:
            self.status.setText('Kopie · Ohne Charms · '+self.status.text())
        if not uid:
            self.name.setText('Keine Treffer')
            self.base.clear()
            self.details.clear()
            return
        obj=self.info[uid]
        slot,s,r,_,steps,meta=self.items[uid]
        self.name.setText(obj.name)
        self.name.setStyleSheet('color:'+theme.QUALITY.get(obj.quality,theme.TEXT))
        self.base.setText(f'{obj.base}  ·  {TYPES[obj.quality]}\n{uid}')
        sections=[]
        def block(title,lines):
            if lines:
                sections.append(f'<b style="color:{theme.BRASS_LIGHT}">{title}</b><br>'+
                                '<br>'.join(escape(x) for x in lines))
        if 'source' in r:
            block('Gespeicherte Eigenschaften',r['lines'])
        elif meta['base']:
            block('Voraussetzungen',[obj.details.split(';')[0]])
        block('Grundwerte',[t for t in obj.details.split(';') if t.startswith('Basis')])
        if self.equip.isEnabled():
            block('Ersetzt',[self.info[self.gear[i]].name])
        if obj.sockets:
            block('Runenfolge',[' → '.join(n.replace(' Rune','') for n in obj.sockets)])
        block('Im Modell',[f'{v:+}  {TEXT.get(k,k)}' for k,v in s.items() if v])
        if 'set' in r:
            pieces={k for k in new if self.items[k][2].get('set')==r['set']}
            without=self.model.total([self.items[k] for k in new])
            for k in new:
                without.subtract(self.items[k][1])
            block('Set in der Vorschau',[f"{r['set']}  ({len(pieces)}/{self.model.sizes[r['set']]})"])
            block('Aktive Boni aller Sets',[f'{v:+}  {TEXT.get(k,k)}' for k,v in without.items() if v])
        raw=[]
        for key,c,p,a,b in properties({} if 'source' in r else r,'t1' if obj.quality=='Runeword' else ''):
            bounds=a if a==b or not b else a+' … '+b
            raw.append('  '.join(x for x in (TEXT.get(c,c),p,bounds) if x))
        block('Tabellenwerte · Min / Max',raw)
        block('Berechnung',['Gespeicherte Werte. Nicht alle Effekte sind modelliert.' if 'source' in r else 'Erster Tabellenwert. Nicht alle Effekte fließen in die Kampfwerte ein.'])
        self.details.setHtml('<p>'+'</p><p>'.join(sections)+'</p>')

    def apply(self):
        if self.equip.isEnabled():
            self.gear[self.doll.selected]=self.preview
            self.select(self.doll.selected)

    def reset(self):
        self.gear=self.initial.copy()
        self.select(0)

    def edit_weights(self):
        editor=Editor(self)
        if editor.exec():
            self.weights=editor.values()
            self.suggestions=None
            self.weight_button.setText('Gewichtung' if self.weights==DEFAULT else 'Gewichtung ✓')
            self.status.setText('Gewichtung übernommen. „Beste Ausrüstung simulieren“ startet die Suche.')
        editor.deleteLater()

    def recommend(self):
        if not self.suggest.isEnabled():
            return
        profile=self.model.profile
        build=self.build.currentText()
        n=(1,6)[self.target.currentIndex()]
        key=build+' x'+str(n)
        def evaluate(gear):
            return self.model.fight(self.model.total([self.items[x] for x in gear]),build,n)
        objective=Objective(self) if self.weights!=DEFAULT else None
        def score(gear,r):
            if objective:
                stats=self.model.total([objective.enrich(self.items[k]) for k in gear],objective.extra)
                return objective.score(stats,build,r)
            return r['resthp']>0,r['dps'],r['resthp'],r['restmana']
        old=evaluate(self.gear)
        if self.suggestions is None or key not in self.suggestions:
            self.suggest.setText('Suche läuft …')
            self.suggest.repaint()
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                entries=self.entries
                if profile:
                    entries=[({'id':uid},it) for uid,it in self.items.items()
                             if not uid.startswith('save:') and all(
                             it[5][k]*(100+it[1]['ease'])//100<=profile['base'][k] for k in ('str','dex'))]
                self.suggestions=optimize(self.model,entries,objective=objective,focus=(build,n))['ergebnisse']
            except ValueError as exc:
                self.status.setText(str(exc))
                return
            finally:
                QApplication.restoreOverrideCursor()
                self.suggest.setText('Beste Ausrüstung simulieren')
        picked=self.suggestions[key]['auswahl']
        candidate=[e['id'] for slot in dict.fromkeys(POSITIONS) for e in picked if self.items[e['id']][0]==slot]
        result=evaluate(candidate)
        if score(candidate,result)<=score(self.gear,old):
            self.status.setText('Keine bessere Kombination gefunden. Deine Ausrüstung bleibt angelegt.')
            return
        points=f" · Wertung {fmt(score(self.gear,old)[1])} → {fmt(score(candidate,result)[1])}" if objective else ''
        changes=sum(a!=b for a,b in zip(self.gear,candidate))
        self.gear=candidate
        self.select(0)
        self.status.setText(f"Theoretischer Vorschlag · {changes} Plätze geändert{points} · Schaden/s {fmt(old['dps'])} → {fmt(result['dps'])} · Restleben {fmt(old['resthp'])} → {fmt(result['resthp'])} · Zurücksetzen stellt die Ausgangsausrüstung wieder her.")


def main():
    import argparse
    from PyQt6.QtWidgets import QInputDialog
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=Path)
    parser.add_argument('--mod',type=Path)
    parser.add_argument('save',nargs='?',type=Path)
    args=parser.parse_args()
    app=QApplication([sys.argv[0]])
    game=args.game
    mod=args.mod
    if not game:
        folder=QFileDialog.getExistingDirectory(None,'Diablo II Resurrected – Installationsordner auswählen')
        if not folder:
            return 0
        game=Path(folder)
        if not mod:
            mods=sorted((game/'Mods').glob('*/*.mpq'))
            options=['Vanilla']+[m.stem for m in mods if (m/'data/global/excel').is_dir()]+['Anderer Mod-Ordner …']
            choice,ok=QInputDialog.getItem(None,'D2R Gear Simulator','Datenquelle',options,0,False)
            if not ok:
                return 0
            if choice==options[-1]:
                mod=QFileDialog.getExistingDirectory(None,'Mod-Ordner mit data/global/excel auswählen',str(game))
                if not mod:
                    return 0
            elif choice!='Vanilla':
                mod=next(m for m in mods if m.stem==choice)
    try:
        window=Window(Game(game,mod))
    except Exception as exc:
        QMessageBox.warning(None,'Datenquelle nicht unterstützt','Spielordner, Mod und Tabellenversion prüfen.\n'+str(exc))
        return 1
    if args.save:
        try:
            window.load_profile(spielstand.read(args.save,window.model.game))
        except Exception as exc:
            QMessageBox.warning(window,'Spielstand konnte nicht geladen werden',str(exc))
    window.show()
    return app.exec()


if __name__=='__main__':
    sys.exit(main())
