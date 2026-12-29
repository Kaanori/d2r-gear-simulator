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
from charakter import Character, Sheet, skills
import heroes
from heroes import tr, Bonuses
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
TITLES=['Helm',tr('Amulett','Amulet'),tr('Rüstung','Body armor'),tr('Gürtel','Belt'),tr('Stiefel','Boots'),tr('Handschuhe','Gloves'),tr('Waffe','Weapon'),tr('Schild','Shield'),tr('Ring rechts','Right ring'),tr('Ring links','Left ring')]
START=['setitems:80','setitems:77','setitems:79','setitems:76','uniqueitems:238','uniqueitems:106',
       'setitems:78','runes:L143@uit','uniqueitems:268','uniqueitems:268']
QUALITY={'uniqueitems':'Unique','setitems':'Set','runes':'Runeword'}
TYPES={'Unique':tr('Einzigartig','Unique'),'Set':'Set','Runeword':tr('Runenwort','Runeword'),'Normal':tr('Basis','Base')}
TEXT={'cast1':tr('Zauberrate %','Cast rate %'),'cast2':tr('Zauberrate %','Cast rate %'),'cast3':tr('Zauberrate %','Cast rate %'),
      'lifesteal':tr('Lebensabsaugung %','Life stolen per hit %'),'manasteal':tr('Manaabsaugung %','Mana stolen per hit %'),'mag%':tr('Magiefund %','Magic find %'),
      'balance1':tr('Treffererholung %','Hit recovery %'),'balance2':tr('Treffererholung %','Hit recovery %'),'move2':tr('Laufen %','Run/walk %'),
      'hp':tr('Leben','Life'),'mana':'Mana','hp%':tr('Leben %','Life %'),'mana%':'Mana %','fcr':tr('Zauberrate %','Cast rate %'),
      'sor':tr('Fertigkeiten der Zauberin','Sorceress skills'),'allskills':tr('Alle Fertigkeiten','All skills'),'all-stats':tr('Alle Attribute','All attributes'),
      'vit':tr('Vitalität','Vitality'),'enr':tr('Energie','Energy'),'enr%':tr('Energie %','Energy %'),'res-ltng':tr('Blitzwiderstand %','Lightning resistance %'),
      'res-all':tr('Alle Widerstände %','All resistances %'),'extra-elem':tr('Elementarschaden %','Elemental damage %'),'extra-ltng':tr('Blitzschaden %','Lightning damage %'),
      'extra-cold':tr('Kälteschaden %','Cold damage %'),'pierce-elem':tr('Elementardurchdringung %','Elemental pierce %'),'pierce-ltng':tr('Blitzdurchdringung %','Lightning pierce %'),
      'pierce-cold':tr('Kältedurchdringung %','Cold pierce %'),'regen-mana':tr('Manaregeneration %','Mana regeneration %'),'ease':tr('Anforderungen %','Requirements %'),
      'fireskill':tr('Feuerfertigkeiten','Fire skills'),'coldskill':tr('Kältefertigkeiten','Cold skills'),'lightningskill':tr('Blitzfertigkeiten','Lightning skills'),
      'hp/lvl':tr('Leben nach Stufe','Life based on level'),'mana/lvl':tr('Mana nach Stufe','Mana based on level'),'levelreq':tr('Zusätzliche Stufen','Extra levels'),
      'ac':tr('Verteidigung','Defense'),'ac%':tr('Verbesserte Verteidigung %','Enhanced defense %'),'dex':tr('Geschick','Dexterity'),'str':tr('Stärke','Strength'),
      'res-fire':tr('Feuerwiderstand %','Fire resistance %'),'res-cold':tr('Kältewiderstand %','Cold resistance %'),
      'res-pois':tr('Giftwiderstand %','Poison resistance %'),'skill-rand':tr('Zufallsfertigkeit','Random skill'),'mana-kill':tr('Mana pro Kill','Mana per kill'),
      'balance3':tr('Treffererholung %','Hit recovery %'),'red-mag':tr('Magieschaden reduziert','Magic damage reduced'),'ac-miss':tr('Verteidigung gegen Geschosse','Defense vs. missiles')}
METRICS=[('dps',tr('Schaden / s','Damage / s')),('fcr',tr('Zauberrate %','Cast rate %')),('frames',tr('Bilder / Zauber','Frames / cast')),('mana','Mana'),
         ('restmana',tr('Restmana','Mana left')),('hp',tr('Leben','Life')),('resthp',tr('Restleben','Life left')),('blitzres',tr('Blitzresistenz %','Lightning res. %'))]


def fmt(n):
    return f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.',tr('.,',',.')))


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
        top.addWidget(label(tr('Figur','Character'),'titel'))
        self.caption=label(tr('Zauberin  ·  Stufe 90  ·  Theorie','Sorceress  ·  Level 90  ·  Theory'),'untertitel')
        top.addWidget(self.caption)
        self.open_button=QPushButton(tr('Spielstand öffnen','Open save'))
        self.open_button.clicked.connect(self.open_save)
        top.addWidget(self.open_button)
        self.theory=QPushButton(tr('Zur Theorie','Theory mode'))
        self.theory.clicked.connect(lambda:self.switch_class(self.classes.currentIndex()))
        self.theory.hide()
        top.addWidget(self.theory)
        self.tree_button=QPushButton(tr('Skillbaum','Skill tree'))
        self.tree_button.clicked.connect(self.open_tree)
        top.addWidget(self.tree_button)
        top.addStretch()
        self.build=QComboBox()
        self.build.addItems(list(BUILDS))
        self.build.addItem(tr('Freie Skillwahl','Choose skill'))
        self.target=QComboBox()
        self.target.addItems([tr('Einzelziel','Single target'),tr('Gruppe (6)','Group (6)')])
        for widget in (self.build,self.target):
            top.addWidget(widget)
            widget.currentIndexChanged.connect(self.change_build if widget is self.build else self.render)
        self.default_weights=DEFAULT.copy()
        self.weights=DEFAULT.copy()
        self.weight_button=QPushButton(tr('Gewichtung','Weights'))
        self.weight_button.clicked.connect(self.edit_weights)
        top.addWidget(self.weight_button)
        self.suggest=QPushButton(tr('Beste Ausrüstung simulieren','Find best gear'))
        self.suggest.setProperty('art','haupt')
        self.suggest.setToolTip(tr('Heuristische Katalogsuche für den gewählten Build und das Ziel','Search the catalog for this build and target using a heuristic'))
        self.suggest.clicked.connect(self.recommend)
        top.addWidget(self.suggest)
        reset=QPushButton(tr('Zurücksetzen','Reset'))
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
        armor=Card(tr('Ausrüstung','Equipment'),padding=12,spacing=6)
        self.doll=Figure(tr('Ausrüstung','Equipment'),HERO)
        self.doll.setMaximumWidth(740)
        self.doll.selected=0
        self.doll.setCursor(Qt.CursorShape.PointingHandCursor)
        self.doll.chosen.connect(self.select)
        armor.add(self.doll)
        self.classes=QComboBox()
        self.classes.addItems(skills.KINDS)
        self.classes.setCurrentIndex(1)
        self.classes.setAccessibleName(tr('Klasse · Theorie','Class · Theory'))
        self.classes.setToolTip(tr('Klasse auswählen für eine Theoriefigur auf Stufe 90','Choose a class for a level 90 theory character'))
        self.classes.currentIndexChanged.connect(self.switch_class)
        self.attack=QComboBox()
        self.attack.setMinimumContentsLength(12)
        self.attack.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.attack.setAccessibleName(tr('Angriff für Modellvergleich','Attack for comparison'))
        self.attack.hide()
        self.attack.currentIndexChanged.connect(self.change_attack)
        selector=box(QHBoxLayout,6)
        selector.addWidget(self.classes,1)
        selector.addWidget(self.attack,1)
        left.addLayout(selector)
        left.addWidget(armor)
        self.bars=Bars()
        left.addWidget(self.bars,1)
        self.metrics=metrics=Card(tr('Kampfwerte  ·  10 Sekunden','Combat stats  ·  10 seconds'),padding=12,spacing=6)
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
        self.fight_options=metrics.add(QPushButton(tr('Schadensdetails und Gegner','Damage details and target')))
        self.fight_options.clicked.connect(self.damage_settings)
        self.fight_options.hide()
        self.casts=metrics.add(label('','klein',wrap=True))
        center.addWidget(metrics)
        choices=Card(tr('Gegenstände','Items'),padding=12,spacing=9)
        content.addWidget(choices,19)
        self.slot=choices.add(QComboBox())
        self.slot.addItems(TITLES)
        self.slot.currentIndexChanged.connect(self.select)
        self.query=choices.add(QLineEdit())
        self.query.setPlaceholderText(tr('Name, Basis oder ID suchen','Search name, base or ID'))
        self.query.setClearButtonEnabled(True)
        self.query.textChanged.connect(self.populate)
        self.kind=choices.add(QComboBox())
        self.kind.addItems([tr('Alle Qualitäten','All qualities'),*TYPES.values()])
        self.kind.currentIndexChanged.connect(self.populate)
        self.count=choices.add(label('','klein'))
        self.list=choices.add(QListWidget(),1)
        self.list.currentItemChanged.connect(self.chosen)
        self.list.itemDoubleClicked.connect(self.apply)
        detail=Card(tr('Gegenstandswerte','Item stats'),padding=14,spacing=9)
        content.addWidget(detail,20)
        self.name=detail.add(label('','marke',wrap=True))
        self.base=detail.add(label('','leise',wrap=True))
        self.details=detail.add(QTextBrowser(),1)
        self.details.setOpenLinks(False)
        self.drop_button=detail.add(QPushButton(tr('Fundorte und Dropchancen','Drop locations and odds')))
        self.drop_button.clicked.connect(self.open_drops)
        self.equip=detail.add(QPushButton(tr('Anlegen','Equip')))
        self.equip.setProperty('art','haupt')
        self.equip.clicked.connect(self.apply)
        self.status=label('','leise',wrap=True)
        layout.addWidget(self.status)
        self.select(0)

    def damage_settings(self):
        from PyQt6.QtWidgets import QFormLayout,QSpinBox,QDialogButtonBox,QCheckBox
        dialog=QDialog(self)
        dialog.setWindowTitle(self.fight_options.text())
        layout=QFormLayout(dialog)
        display=QTextBrowser()
        display.setMinimumSize(550,210)
        display.setPlainText(self.fight_options.toolTip())
        layout.addRow(display)
        fields={}
        for key,title,low,high in [('enemy_res',tr('Gegnerresistenz %','Enemy resistance %'),-100,100),
                ('accuracy',tr('Trefferchance Waffen / Diener %','Weapon / pet hit chance %'),0,100),
                ('pet_limit',tr('Aktive Diener je Typ (0 = Maximum)','Active pets per type (0 = maximum)'),0,999)]:
            control=QSpinBox()
            control.setStyleSheet('background:#292323;color:white;padding:6px')
            control.setRange(low,high)
            control.setValue(getattr(self.model,key))
            fields[key]=control
            layout.addRow(title,control)
        army=QCheckBox(tr('Weitere erlernte Diener mitzählen (ein Typ pro Dienergruppe)','Include other learned summons (one type per pet group)'))
        army.setChecked(self.model.army)
        layout.addRow(army)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec():
            self.model.army=army.isChecked()
            for key,control in fields.items():
                setattr(self.model,key,control.value())
            self.render()
        dialog.deleteLater()

    def open_drops(self):
        from drops import DropDialog
        try:
            dialog=DropDialog(self)
        except (KeyError,ValueError,IndexError,OSError,ArithmeticError):
            QMessageBox.warning(self,self.drop_button.text(),tr('Drop-Tabellen fehlen oder sind ungültig.','Missing or invalid drop tables.'))
            return
        dialog.exec()
        dialog.deleteLater()

    def open_tree(self):
        dialog=QDialog(self)
        dialog.setWindowTitle(tr('Skillbaum · Vorschau','Skill tree · Preview'))
        dialog.resize(1220,820)
        lay=QVBoxLayout(dialog)
        lay.addWidget(self.character)
        dialog.exec()
        self.character.setParent(None)

    def open_save(self):
        path,_=QFileDialog.getOpenFileName(self,tr('Spielstandkopie öffnen','Open a save copy'),str(Path.home()),'Diablo II (*.d2s *.D2S)',
                                           options=QFileDialog.Option.DontUseNativeDialog)
        if path:
            try:
                self.load_profile(spielstand.read(path,self.model.game))
            except Exception as e:
                QMessageBox.warning(self,tr('Spielstand konnte nicht geladen werden','Could not load save'),str(e))

    def change_build(self):
        if self.build.currentIndex()==2:
            self.switch_class(1)
        elif self.model.generic and self.classes.currentIndex()==1:
            self.load_profile(None)
        else:
            self.render()

    def switch_class(self,kind):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.load_profile(None if kind==1 and self.build.currentIndex()!=2 else heroes.theory(self.model,kind))
        finally:
            QApplication.restoreOverrideCursor()

    def change_attack(self):
        heroes.choose(self)
        self.weight_button.setText(tr('Gewichtung','Weights') if self.weights==self.default_weights else tr('Gewichtung ✓','Weights ✓'))
        self.render()

    def load_profile(self,p):
        kind=p['kind'] if p else 1
        character=Character(self.model,self.art,kind)
        if p:
            p['hard']={k:n for k,n in zip(character.keys,p['points']) if n}
        saved=spielstand.equipment(p,self.model,POSITIONS) if p else {}
        heroes.setup(self.model,p,character)
        if self.model.generic:
            entries,_=catalog(self.model)
            bonus=Bonuses(self.model)
            items={e['id']:heroes.decorate(self.model,it,bonus) for e,it in entries}
            items.update({k:heroes.decorate(self.model,it,bonus) for k,it in saved.items()})
            initial=list(saved)
            if p.get('theory'):
                for i,base in enumerate(('armor:cap',None,'armor:qui','armor:lbl','armor:lbt','armor:lgl',None,'armor:buc')):
                    if base in items and items[base][0]==POSITIONS[i]:
                        initial[i]=base
                weapon='weapons:'+heroes.WEAPON[kind]
                if weapon in items:
                    initial[6]=weapon
            from collections import Counter
            items['empty:7']=('shield',Counter(),{},Counter(),[],dict(base='',level=0,str=0,dex=0))
            info={k:self.describe(k,it) for k,it in items.items()}
        else:
            items=self.original_items.copy()
            info=self.original_info.copy()
            initial=self.start.copy()
            if p:
                initial=list(saved)
                items={k:it for k,it in items.items() if it[5]['level']<=p['level']}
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
        self.extra_mf=0
        self.items,self.info,self.initial=items,info,initial
        self.classes.blockSignals(True)
        self.classes.setCurrentIndex(kind)
        self.classes.blockSignals(False)
        self.classes.setVisible(not p or bool(p.get('theory')))
        if p and not p.get('theory'):
            self.caption.setText(f"{p['name']} · {skills.KINDS[kind]} · {p['level']} · "+tr('Kopie','Save'))
        else:
            self.caption.setText(skills.KINDS[kind]+tr(' · Stufe 90 · Theorie',' · Level 90 · Theory'))
        self.theory.setVisible(bool(p and not p.get('theory')))
        self.metrics.setVisible(True)
        self.fight_options.setVisible(self.model.generic)
        self.target.setVisible(True)
        self.build.blockSignals(True)
        if self.build.currentIndex()==2 and (not p or kind!=1 or not p.get('theory')):
            self.build.setCurrentIndex(0)
        self.build.blockSignals(False)
        self.build.setVisible(not p or (kind==1 and bool(p.get('theory'))))
        self.default_weights=DEFAULT.copy()
        self.weights=DEFAULT.copy()
        self.weight_button.setText(tr('Gewichtung','Weights'))
        self.suggestions=None
        self.weight_button.setEnabled(True)
        self.suggest.setEnabled(True)
        self.suggest.setToolTip(tr('Theoretische Katalogsuche für die angezeigte Figur','Search theoretical gear for this character'))
        self.slot.blockSignals(True)
        self.slot.setItemText(7,tr('Schild / Zweitwaffe','Shield / Off-hand') if kind in (4,6) else TITLES[7])
        self.slot.blockSignals(False)
        heroes.attacks(self)
        self.grid.itemAtPosition(0,2).widget().setText(tr('Treffer / 10 s','Hits / 10 s') if self.model.generic else METRICS[2][1])
        self.reset()

    def describe(self,uid,item):
        slot,s,r,_,steps,meta=item
        base=meta['base']
        if not base:
            return SimpleNamespace(name=tr('Leer','Empty'),raw='',quality='Normal',base='',number=None,sockets=[],details='',count=1,unknown=False)
        quality=QUALITY.get(uid.split(':')[0],'Normal')
        if 'source' in r:
            obj=r['source']
            quality='Runeword' if obj['word'] else {5:'Set',7:'Unique'}.get(obj['quality'],'Normal')
        name=r.get('index') or r.get('*rune name') or r.get('name') or uid
        base_name=self.model.base[base][1].get('name',base)
        sockets=[self.model.base[c][1]['name'] for c in steps[-1][2]] if quality=='Runeword' and steps else []
        if 'source' in r:
            sockets=[self.model.base[c][1]['name'] for c in r['source']['sockets']]
        lines=[tr(f"Stufe {meta['level']} · Stärke {meta['str']} · Geschick {meta['dex']}",f"Level {meta['level']} · Strength {meta['str']} · Dexterity {meta['dex']}")]
        data=self.model.base[base][1]
        if data.get('2handed')=='1':
            data=dict(data,mindam=data.get('2handmindam','0'),maxdam=data.get('2handmaxdam','0'))
        for lo,hi,title in [('minac','maxac',tr('Basisverteidigung','Base defense')),('mindam','maxdam',tr('Basisschaden','Base damage'))]:
            if lo in data and hi in data and data[hi]!='0':
                lines.append(f'{title} {data[lo]}–{data[hi]}')
        lines.extend(f'{v:+} {TEXT.get(k,k)}' for k,v in s.items() if v and not k.startswith('type:'))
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
            if not heroes.fits(self,i,uid,self.gear):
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
        self.count.setText(tr(f'{len(matches)} Treffer',f'{len(matches)} matches')+(tr('  ·  ✓ angelegt','  ·  ✓ equipped') if matches and not min(matches)[0] else ''))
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
        if uid and self.model.generic:
            new=heroes.swap(self,self.gear,i,uid)
            allowed=heroes.allowed(self,new)
        elif p and uid and not uid.startswith('save:'):
            req=self.items[uid][5]
            others=self.model.total([self.items[x] for j,x in enumerate(new) if j!=i])
            attrs=self.model.attributes(others,build)
            allowed=allowed and all(attrs[k][1]>=req[k]*(100+self.items[uid][1]['ease'])//100 for k in ('str','dex'))
        if not allowed:
            new=self.gear.copy()
        self.drop_gear=new.copy()
        self.drop_button.setEnabled(bool(uid and self.items[uid][5]['base']))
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
        for k,title in zip(a1,('Str',tr('Gesch','Dex'),'Vit','Ene')):
            compare(title,int(a1[k][1]),int(a2[k][1]))
        for k,title in zip(('fire','ltng','cold','pois'),(tr('Feuer','Fire'),tr('Blitz','Lightning'),tr('Kälte','Cold'),tr('Gift','Poison'))):
            compare(title,self.model.resistance(old,k),self.model.resistance(current,k))
        for key in damage:
            if key in old_damage and damage[key]!=old_damage[key]:
                compare(key+' Ø',round(sum(old_damage[key])/2),round(sum(damage[key])/2))
        self.comparison.setText((tr('Vorschau   ·   ','Preview   ·   ')+'  ·  '.join(changes) if changes else tr('Charakterwerte der Vorschau','Character preview')) if new!=self.gear else tr('Angelegte Ausrüstung','Equipped gear'))

        for k,(value,delta) in self.numbers.items():
            if self.model.generic and self.model.rank_only and k in ('frames','dps'):
                value.setText('—')
                delta.setText(' ')
                delta.setToolTip('')
                continue
            if self.model.generic and k=='frames':
                k='events'
            value.setText(fmt(now[k]))
            d=round(after[k]-now[k],2)
            delta.setText((('+' if d>0 else '')+fmt(d)) if d else ' ')
            delta.setToolTip(fmt(now[k])+' → '+fmt(after[k]))
            good=d<0 if k=='frames' else d>0
            delta.setStyleSheet('color:'+(theme.GOOD if good else theme.BAD))
        self.casts.setText(tr(f"Nova × {now['nova']}   ·   Orb × {now['orb']}   ·   Energieschild {now['es']} %   ·   Überlebt {fmt(now['sekunden'])} s",f"Nova × {now['nova']}   ·   Orb × {now['orb']}   ·   Energy Shield {now['es']} %   ·   Survived {fmt(now['sekunden'])} s"))
        self.equip.setEnabled(bool(uid and allowed and uid!=self.gear[i]))
        self.equip.setText(tr('Im Simulator anlegen','Equip in simulator') if self.equip.isEnabled() else
                           tr('Bereits angelegt','Equipped') if uid==self.gear[i] else tr('Nicht verfügbar','Unavailable'))
        self.status.setText(tr(f'{len(self.items):,} Kandidaten   ·   Offline   ·   ',f'{len(self.items):,} candidates   ·   Offline   ·   ').replace(',',tr('.',','))+
            (tr('Anforderungen oder Ringregel nicht erfüllt.','Requirements or ring restrictions prevent this switch.') if not allowed else
             tr('Keine Änderung der berechneten Kampfwerte.','No change to the simulated combat stats.') if self.equip.isEnabled() and now==after and not changes and before==panel.levels else
             tr('Vorschau mit diesem Gegenstand. Die farbigen Werte zeigen die Änderung.','Item preview. Colored values show the difference.') if self.equip.isEnabled()
             else tr('Platz anklicken und einen Gegenstand auswählen. Maus über dem Bild zeigt die Werte.','Click a slot to compare items. Hover over an equipped item to see its stats.')))
        if self.model.generic:
            self.casts.setText(heroes.describe(self.model,after))
            self.fight_options.setToolTip(heroes.details(self.model,now,after))
            if self.model.rank_only:
                self.casts.setText(tr('Skillstufe und Überleben · Schaden dieses Skills nicht modelliert','Skill level and survival · damage for this skill is not modeled'))
            if self.model.rank_only or self.model.attack in heroes.combat.PETS:
                self.target.hide()
            else:
                self.target.show()
            if not allowed:
                self.status.setText(tr('Anforderungen oder Belegung der Hände prüfen.','Check item requirements and hand slots.'))
            elif new[7]!=self.gear[7] and i==6:
                self.status.setText(tr('Zweihandwaffe · Schild wird abgelegt.','Two-handed weapon · removes the shield.'))
            elif p.get('theory'):
                self.status.setText(tr('Theorie · Hauptskill und Voraussetzungen gesetzt · weitere Skillpunkte frei. Attribute ohne Ausrüstungsboni geprüft.','Theory · primary skill and prerequisites allocated · other points unspent. Requirements use base attributes.'))
        elif p:
            self.status.setText(tr('Kopie · Ohne Charms · ','Save copy · Charms excluded · ')+self.status.text())
        if not uid:
            self.name.setText(tr('Keine Treffer','No matches'))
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
            block(tr('Gespeicherte Eigenschaften','Saved properties'),r['lines'])
        elif meta['base']:
            block(tr('Voraussetzungen','Requirements'),[obj.details.split(';')[0]])
        block(tr('Grundwerte','Base stats'),[t for t in obj.details.split(';') if t.startswith(tr('Basis','Base'))])
        if self.equip.isEnabled():
            block(tr('Ersetzt','Replaces'),[self.info[self.gear[i]].name])
        if obj.sockets:
            block(tr('Runenfolge','Rune order'),[' → '.join(n.replace(' Rune','') for n in obj.sockets)])
        block(tr('Im Modell','Included in simulation'),[f'{v:+}  {TEXT.get(k,k)}' for k,v in s.items() if v and not k.startswith('type:')])
        if 'set' in r:
            pieces={k for k in new if self.items[k][2].get('set')==r['set']}
            without=self.model.total([self.items[k] for k in new])
            for k in new:
                without.subtract(self.items[k][1])
            block(tr('Set in der Vorschau','Set preview'),[f"{r['set']}  ({len(pieces)}/{self.model.sizes[r['set']]})"])
            block(tr('Aktive Boni aller Sets','Active set bonuses'),[f'{v:+}  {TEXT.get(k,k)}' for k,v in without.items() if v])
        raw=[]
        for key,c,p,a,b in properties({} if 'source' in r else r,'t1' if obj.quality=='Runeword' else ''):
            bounds=a if a==b or not b else a+' … '+b
            raw.append('  '.join(x for x in (TEXT.get(c,c),p,bounds) if x))
        block(tr('Tabellenwerte · Min / Max','Table values · Min / Max'),raw)
        block(tr('Berechnung','Calculation'),[tr('Gespeicherte Werte. Nicht alle Effekte sind modelliert.','Saved values. Some effects are not simulated.') if 'source' in r else tr('Erster Tabellenwert. Nicht alle Effekte fließen in die Kampfwerte ein.','Uses the first table value. Some effects are not simulated.')])
        self.details.setHtml('<p>'+'</p><p>'.join(sections)+'</p>')

    def apply(self):
        if self.equip.isEnabled():
            self.gear=self.drop_gear.copy()
            self.select(self.doll.selected)

    def reset(self):
        self.gear=self.initial.copy()
        self.select(0)

    def edit_weights(self):
        editor=Editor(self)
        if editor.exec():
            self.weights=editor.values()
            self.suggestions=None
            self.weight_button.setText(tr('Gewichtung','Weights') if self.weights==self.default_weights else tr('Gewichtung ✓','Weights ✓'))
            self.status.setText(tr('Gewichtung übernommen. „Beste Ausrüstung simulieren“ startet die Suche.','Weights applied. Click Find best gear to run the search.'))
        editor.deleteLater()

    def recommend(self):
        if not self.suggest.isEnabled():
            return
        if self.model.generic:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                gear,old,best=heroes.search(self,Objective(self))
            finally:
                QApplication.restoreOverrideCursor()
            self.gear=gear
            self.select(0)
            output=(' · '+self.model.attack_label+' '+str(old[1]['rank'])+' → '+str(best[1]['rank']) if self.model.rank_only else
                    ' · DPS '+fmt(old[1]['dps'])+' → '+fmt(best[1]['dps']))
            self.status.setText(tr('Theoriesuche · Wertung ','Theory search · Score ')+fmt(old[0][1])+' → '+fmt(best[0][1])+
                output+tr(' · Restleben ',' · Life left ')+
                fmt(old[1]['resthp'])+' → '+fmt(best[1]['resthp']))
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
            self.suggest.setText(tr('Suche läuft …','Searching …'))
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
                self.suggest.setText(tr('Beste Ausrüstung simulieren','Find best gear'))
        picked=self.suggestions[key]['auswahl']
        candidate=[e['id'] for slot in dict.fromkeys(POSITIONS) for e in picked if self.items[e['id']][0]==slot]
        result=evaluate(candidate)
        if score(candidate,result)<=score(self.gear,old):
            self.status.setText(tr('Keine bessere Kombination gefunden. Deine Ausrüstung bleibt angelegt.','No better combination found. Your current gear stays equipped.'))
            return
        points=tr(f" · Wertung {fmt(score(self.gear,old)[1])} → {fmt(score(candidate,result)[1])}",f" · Score {fmt(score(self.gear,old)[1])} → {fmt(score(candidate,result)[1])}") if objective else ''
        changes=sum(a!=b for a,b in zip(self.gear,candidate))
        self.gear=candidate
        self.select(0)
        self.status.setText(tr(f"Theoretischer Vorschlag · {changes} Plätze geändert{points} · Schaden/s {fmt(old['dps'])} → {fmt(result['dps'])} · Restleben {fmt(old['resthp'])} → {fmt(result['resthp'])} · Zurücksetzen stellt die Ausgangsausrüstung wieder her.",f"Theoretical gear · {changes} slots changed{points} · DPS {fmt(old['dps'])} → {fmt(result['dps'])} · Life left {fmt(old['resthp'])} → {fmt(result['resthp'])} · Reset restores your starting gear."))


def main():
    import argparse
    from PyQt6.QtWidgets import QInputDialog
    parser=argparse.ArgumentParser()
    parser.add_argument('--lang',choices=('en','de'),help='Interface language (default: en)')
    parser.add_argument('--game',type=Path)
    parser.add_argument('--mod',type=Path)
    parser.add_argument('save',nargs='?',type=Path)
    args=parser.parse_args()
    app=QApplication([sys.argv[0]])
    game=args.game
    mod=args.mod
    if not game:
        folder=QFileDialog.getExistingDirectory(None,tr('Diablo II Resurrected – Installationsordner auswählen','Diablo II Resurrected – Choose installation folder'))
        if not folder:
            return 0
        game=Path(folder)
        if not mod:
            mods=sorted((game/'Mods').glob('*/*.mpq'))
            options=['Vanilla']+[m.stem for m in mods if (m/'data/global/excel').is_dir()]+[tr('Anderer Mod-Ordner …','Other mod folder …')]
            choice,ok=QInputDialog.getItem(None,'D2R Gear Simulator',tr('Datenquelle','Data source'),options,0,False)
            if not ok:
                return 0
            if choice==options[-1]:
                mod=QFileDialog.getExistingDirectory(None,tr('Mod-Ordner mit data/global/excel auswählen','Choose mod folder containing data/global/excel'),str(game))
                if not mod:
                    return 0
            elif choice!='Vanilla':
                mod=next(m for m in mods if m.stem==choice)
    try:
        window=Window(Game(game,mod))
    except Exception as exc:
        QMessageBox.warning(None,tr('Datenquelle nicht unterstützt','Unsupported data source'),tr('Spielordner, Mod und Tabellenversion prüfen.\n','Check the game folder, mod and table version.\n')+str(exc))
        return 1
    if args.save:
        try:
            window.load_profile(spielstand.read(args.save,window.model.game))
        except Exception as exc:
            QMessageBox.warning(window,tr('Spielstand konnte nicht geladen werden','Could not load save'),str(exc))
    window.show()
    return app.exec()


if __name__=='__main__':
    sys.exit(main())
