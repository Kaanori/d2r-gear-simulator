"""Einstellbare Bewertung für die Ausrüstungssuche."""
from view.lang import tr
from PyQt6.QtWidgets import (QDialog,QDoubleSpinBox,QGridLayout,QHBoxLayout,QVBoxLayout,QPushButton,QCheckBox)
from PyQt6.QtWidgets import (QTabWidget,QWidget,QTableWidget,QTableWidgetItem,QHeaderView,
                             QAbstractItemView,QLineEdit,QComboBox)
from PyQt6.QtCore import Qt
from boni import Bonuses,GROUPS,TRIGGERS
from view.widgets import label,Card
from simulator import BUILDS,properties
from heroes import skill_level, tr

FIELDS={'str':tr('Stärke','Strength'),'dex':tr('Geschick','Dexterity'),'vit':tr('Vitalität','Vitality'),'enr':tr('Energie','Energy'),
        'fire':tr('Feuerresistenz','Fire resistance'),'cold':tr('Kälteresistenz','Cold resistance'),'ltng':tr('Blitzresistenz','Lightning resistance'),'pois':tr('Giftresistenz','Poison resistance'),
        'dps':tr('Schaden / s','Damage / s'),'fcr':tr('Zauberrate','Cast rate'),'hp':tr('Leben','Life'),'mana':'Mana','resthp':tr('Restleben','Life left'),'restmana':tr('Restmana','Mana left')}
DEFAULT={'dps':1.0,'survive':True}


class Editor(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle(tr('Gewichtung der Ausrüstung','Gear weights'))
        self.resize(1110,630)
        self.setStyleSheet('QDoubleSpinBox { background:#272124; border:1px solid #554941; border-radius:4px; padding:3px; }')
        layout=QVBoxLayout(self)
        layout.addWidget(label(tr('Gewichtung','Weights'),'titel'))
        layout.addWidget(label(tr('Punkte pro Einheit oder Skillstufe. Bei Schaden/s = 1 zählt eine Skillstufe mit Gewicht 500 wie 500 Schaden/s.','Points per unit or skill level. At a DPS weight of 1, a skill weight of 500 values one level as highly as 500 DPS.'),'leise',wrap=True))
        self.tabs=QTabWidget()
        self.tabs.setStyleSheet('''
            QTabWidget::pane {border: none; padding-top: 6px}
            QTabBar::tab {padding: 9px 22px; background:#242022; color:#d5c7be; border-radius:5px}
            QTabBar::tab:selected {background:#49381e; color:#f6cb84}
            QTableWidget {background:#191719; border:none}
        ''')
        layout.addWidget(self.tabs,1)
        basic=QWidget()
        self.tabs.addTab(basic,tr('Attribute und Skills','Stats and skills'))
        grid=QHBoxLayout(basic)
        self.fields={}
        tree=parent.character
        for page,title in enumerate((tr('Werte','Stats'),*tree.tree.tabs)):
            card=Card(title,padding=10,spacing=6)
            grid.addWidget(card,1)
            rows=QGridLayout()
            card.add(rows)
            names=FIELDS if not page else {k:s.name for k,s in zip(tree.keys,tree.tree.skills) if s.page==page}
            for row,(k,name) in enumerate(names.items()):
                spin=QDoubleSpinBox()
                spin.setRange(0,100000)
                spin.setDecimals(2)
                spin.setMaximumWidth(110)
                spin.setAccessibleName(name)
                rows.addWidget(label(name,'leise'),row,0)
                rows.addWidget(spin,row,1)
                self.fields[k]=spin
            card.body.addStretch()
        self.bonus_fields={}
        self.make_bonuses(parent)
        self.survive=QCheckBox(tr('Überleben hat Vorrang','Prioritize survival'))
        layout.addWidget(self.survive)
        actions=QHBoxLayout()
        layout.addLayout(actions)
        reset=QPushButton(tr('Standardwerte','Defaults'))
        reset.clicked.connect(lambda:self.fill(parent.default_weights))
        actions.addWidget(reset)
        actions.addStretch()
        cancel=QPushButton(tr('Abbrechen','Cancel'))
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        ok=QPushButton(tr('Gewichtung übernehmen','Apply weights'))
        ok.setProperty('art','haupt')
        ok.clicked.connect(self.accept)
        actions.addWidget(ok)
        self.fill(parent.weights)
        if parent.model.generic and parent.model.rank_only:
            self.fields['dps'].setEnabled(False)
            self.fields['dps'].setToolTip(tr('Nur Skillstufe modelliert','Only skill level is modeled'))

    def make_bonuses(self,parent):
        page=QWidget()
        self.tabs.addTab(page,tr('Waffen- und Ausrüstungsboni','Weapon and gear bonuses'))
        layout=QVBoxLayout(page)
        controls=QHBoxLayout()
        layout.addLayout(controls)
        self.find=QLineEdit()
        self.find.setClearButtonEnabled(True)
        self.find.setPlaceholderText(tr('Bonus suchen, z. B. Blitz, Angriff, Aura, MF oder mana-kill','Search bonuses, e.g. lightning, attack, aura, MF or mana-kill'))
        controls.addWidget(self.find,1)
        self.category=QComboBox()
        self.category.addItems([tr('Alle Gruppen','All categories'),*GROUPS,tr('Auren','Auras'),tr('Fremdfertigkeiten','Off-class skills'),tr('Auslöser','Triggers')])
        controls.addWidget(self.category)
        self.active=QCheckBox(tr('Nur gewichtet','Weighted only'))
        controls.addWidget(self.active)
        self.table=QTableWidget(0,5)
        layout.addWidget(self.table,1)
        self.table.setHorizontalHeaderLabels([tr('Gruppe','Category'),tr('Eigenschaft','Property'),tr('Angelegt','Equipped'),tr('Vorschau','Preview'),tr('Punkte je Einheit','Points per unit')])
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0,200)
        self.table.setColumnWidth(4,160)
        model=Bonuses(parent.model)
        worn=model.total([parent.items[k] for k in parent.gear])
        proposed=parent.drop_gear.copy()
        if parent.equip.isEnabled():
            proposed[parent.doll.selected]=parent.preview
        preview=model.total([parent.items[k] for k in proposed])
        codes=set()
        for item in parent.items.values():
            codes.update(model.item(item))
        codes.update(worn)
        codes.update(preview)
        codes.update(k[5:] for k in parent.weights if k.startswith('item:'))
        groups={name:dict(fields) for name,fields in GROUPS.items()}
        for name in (tr('Auren','Auras'),tr('Fremdfertigkeiten','Off-class skills'),tr('Auslöser','Triggers')):
            groups[name]={}
        if parent.model.generic:
            spells=next(fields for fields in groups.values() if 'sor' in fields)
            del spells['sor']
            spells['classskills']=tr('Klassenfertigkeiten','Class skills')
            for i,title in enumerate(parent.character.tree.tabs,1):
                spells['tab:'+str(i)]=title
            for bag,gear in [(worn,parent.gear),(preview,parent.drop_gear)]:
                stats=parent.model.total([parent.items[k] for k in gear])
                for code in ('classskills','tab:1','tab:2','tab:3'):
                    bag[code]=stats[code]
        for code in codes:
            kind,_,skill=code.partition(':')
            if kind in TRIGGERS:
                group={'aura':tr('Auren','Auras'),'oskill':tr('Fremdfertigkeiten','Off-class skills')}.get(kind,tr('Auslöser','Triggers'))
                groups[group][code]=TRIGGERS[kind]+' · '+skill
        self.rows=[]
        self.table.setRowCount(sum(map(len,groups.values())))
        for group,fields in groups.items():
            for code,title in sorted(fields.items(),key=lambda x:x[1].casefold()):
                row=len(self.rows)
                for col,value in enumerate((group,title,f'{worn[code]:g}',f'{preview[code]:g}')):
                    cell=QTableWidgetItem(value)
                    cell.setToolTip(title+'  ·  '+code)
                    if col>=2:
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    if col==3 and worn[code]!=preview[code]:
                        cell.setForeground(Qt.GlobalColor.cyan)
                    self.table.setItem(row,col,cell)
                spin=QDoubleSpinBox()
                spin.setDecimals(2)
                spin.setRange(-100000,100000)
                spin.setAccessibleName(title)
                self.table.setCellWidget(row,4,spin)
                self.bonus_fields['item:'+code]=spin
                self.rows.append((group,(group+' '+title+' '+code).casefold(),spin))
        self.matches=label('','leise')
        layout.addWidget(self.matches)
        layout.addWidget(label(tr('Positive Werte bevorzugen einen Bonus, negative meiden ihn. Auren zählen je Stufe, Auslöser je Prozentpunkt. Die Gewichtung ändert die Rangfolge, der berechnete Zauberschaden bleibt davon unabhängig.','Positive weights favor a bonus. Negative weights penalize it. Auras count per level and triggers per percentage point. Weights change the ranking without changing spell damage.'),'leise',wrap=True))
        self.category.currentIndexChanged.connect(self.filter)
        self.find.textChanged.connect(self.filter)
        self.active.toggled.connect(self.filter)
        self.filter()

    def filter(self):
        found=0
        terms=self.find.text().casefold().split()
        for row,(group,text,spin) in enumerate(self.rows):
            visible=((not self.category.currentIndex() or self.category.currentText()==group)
                     and (not self.active.isChecked() or spin.value()!=0)
                     and all(t in text for t in terms))
            self.table.setRowHidden(row,not visible)
            found+=int(visible)
        self.matches.setText(tr(f'{found} von {len(self.rows)} Boni',f'{found} of {len(self.rows)} bonuses'))

    def fill(self,values):
        for k,spin in (self.fields|self.bonus_fields).items():
            spin.setValue(values.get(k,0))
        self.survive.setChecked(values.get('survive',True))
        self.filter()

    def values(self):
        return dict({k:s.value() for k,s in (self.fields|self.bonus_fields).items() if s.value()},survive=self.survive.isChecked())


class Objective:
    def __init__(self,window):
        self.m=window.model
        self.w=window.weights
        self.bonuses=Bonuses(self.m)
        self.selected={k[5:] for k in self.w if k.startswith('item:')}
        self.skills={k:('fireskill','lightningskill','coldskill')[sk.page-1]
                     for k,sk in zip(window.character.keys,window.character.tree.skills) if self.w.get(k)}

    def select(self,values):
        return {'item:'+k:v for k,v in values.items() if k in self.selected and v}

    def extra(self,row,prefix):
        return self.select(self.bonuses.row(row,prefix)) if self.selected else {}

    def enrich(self,item):
        if not self.skills and not self.selected:
            return item
        slot,s,r,*rest=item
        s=s.copy()
        if self.selected:
            s.update(self.select(self.bonuses.item(item)))
        if not self.skills or self.m.generic:
            return slot,s,r,*rest
        if 'source' not in r:
            for _,code,name,lo,_ in properties(r,'t1' if '*rune name' in r else ''):
                if code=='skill' and name in self.skills:
                    s['direct:'+name]+=int(lo)
        else:
            for name in self.skills:
                s['direct:'+name]=s[name]
        return slot,s,r,*rest

    def bonus(self,s,build):
        hard=self.m.profile['hard'] if self.m.profile else self.m.builds[build]
        attrs=self.m.attributes(s,build)
        points=0
        for k,weight in self.w.items():
            if self.m.generic and k in ('item:classskills','item:tab:1','item:tab:2','item:tab:3'):
                points+=weight*s[k[5:]]
            elif k.startswith('item:'):
                points+=weight*s[k]
            elif k in attrs:
                points+=weight*attrs[k][1]
            elif k in ('fire','cold','ltng','pois'):
                points+=weight*self.m.resistance(s,k)
            elif k in self.skills and self.m.generic:
                points+=weight*skill_level(self.m,s,k)
            elif k in self.skills:
                n=hard.get(k,0)+s['direct:'+k]
                if n:
                    points+=weight*(n+s['sor']+s['allskills']+s[self.skills[k]])
        return points

    def partial(self,s,build,rank):
        extra=self.bonus(s,build)
        for k in ('fcr','hp','mana'):
            extra+=self.w.get(k,0)*s[k]
        return rank*(self.w.get('dps',0) or .001)+extra/25

    def score(self,s,build,r):
        points=self.bonus(s,build)+sum(self.w.get(k,0)*r[k] for k in ('dps','hp','mana','fcr','resthp','restmana'))
        return self.w['survive'] and r['resthp']>0,points,r['dps'],r['resthp'],r['restmana']
