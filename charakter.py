"""Charaktertafel und Fertigkeiten der simulierten Zauberin."""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QColor
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QTextBrowser
from view import skills, sources, theme
from view.doll import SkillTree
from view.tip import game_font
from view.widgets import Card, label
from simulator import LEVEL, properties

GOLD='#e4c27e'
BLUE='#a5afff'


class Sheet(QWidget):
    def __init__(self,art):
        super().__init__()
        self.art=art
        self.values=None
        self.setMinimumWidth(260)
        self.setAccessibleName('Charakterwerte')

    def paintEvent(self,event):
        if not self.values:
            return
        model,build,s,fight,damage=self.values
        p=QPainter(self)
        scale=min(self.width()/581,self.height()/754)
        p.translate((self.width()-581*scale)/2,(self.height()-754*scale)/2)
        p.scale(scale,scale)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        picture=self.art.pixmap('panel/character_sheet/character_background',1162,1507)
        if picture:
            p.drawPixmap(0,0,581,754,picture)

        def text(x,y,width,value,size=17,color='#f7f0e7',classic=False):
            p.setPen(QColor(color))
            font=game_font(size) if classic else theme.font(size)
            p.setFont(font)
            while p.fontMetrics().horizontalAdvance(str(value))>width-4 and size>10:
                size-=1
                font.setPixelSize(size)
                p.setFont(font)
            p.drawText(QRectF(x,y-15,width,30),Qt.AlignmentFlag.AlignCenter,str(value))

        text(32,47,516,'Charakter',24,GOLD,True)
        profile=model.profile
        text(46,93,185,profile['name'] if profile else build,21,'white',True)
        text(289,93,245,(skills.KINDS[profile['kind']]+' · Stufe '+str(profile['level'])) if profile else 'Zauberin · Stufe '+str(LEVEL),17)
        text(42,136,500,'Grundwert  +  Ausrüstung',15,GOLD)
        for (k,(base,total)),name,y in zip(model.attributes(s,build).items(),
                ('Stärke','Geschick','Vitalität','Energie'),(211,339,467,548)):
            text(44,y,122,name,17,'white',True)
            text(171,y,44,int(total),18,BLUE if total!=base else 'white')
            text(42,y+32,177,f'{base}  {int(total)-base:+d}',14,theme.DIM)

        def span(name):
            return '–'.join(map(str,damage[name])) if name in damage else '—'
        rows=[('Nova',span('Nova'),'#ffeb69'),
              ('Orb je Splitter',span('Frozen Orb'),'#98d4ff') if 'Frozen Orb' in damage else
              ('Energieschild',str(fight['es'])+' %',BLUE),
              ('Zauberrate',str(fight['fcr'])+' %',GOLD),
              ('Bilder je Zauber',fight['frames'],'white'),
              ('Schaden / s',f"{fight['dps']:,.0f}".replace(',','.'),'#98da80'),
              ('Restleben',round(fight['resthp']),'#f39c91'),
              ('Leben',round(fight['hp']),'#f39c91'),
              ('Mana',round(fight['mana']),BLUE)]
        if profile and profile['kind']!=1:
            a=profile['attrs']
            rows=[('Erfahrung',a.get('experience',0),GOLD),('Skillpunkte',sum(profile['points']),BLUE),
                  ('Zauberrate',str(fight['fcr'])+' %',GOLD),('Freie Skills',a.get('newskills',0),BLUE),
                  ('Leben aktuell',a.get('current_hp',0),'#f39c91'),('Mana aktuell',a.get('current_mana',0),BLUE),
                  ('Leben Basis',a['max_hp'],'#f39c91'),('Mana Basis',a['max_mana'],BLUE)]
        for (title,v,color),y in zip(rows,(185,234,292,340,394,442,491,543)):
            text(264,y,155,title)
            text(423,y,109,v,18,color)
        for element,name,x,y in [('fire','Feuer',44,608),('ltng','Blitz',295,608),
                                 ('cold','Kälte',44,644),('pois','Gift',295,644)]:
            v=model.resistance(s,element)
            text(x,y,147,name+'resistenz',16)
            text(x+150,y,88,str(v)+' %',17,GOLD if v>=75 else theme.BAD if v<0 else 'white')
        free=profile['attrs'].get('statpts',0) if profile else 0
        text(36,701,505,f'{free} freie Attributpunkte',17,GOLD,True)
        p.end()


class Character(QWidget):
    def __init__(self,model,art,kind=1):
        super().__init__()
        self.model=model
        self.art=art
        rows=list(model.game.rows('skills'))
        strings={x['Key']:x.get('deDE') or x.get('enUS','') for x in art.json('data/local/lng/strings/skills.json')}
        self.tree=skills.read_tree(kind,rows,model.game.rows('skilldesc'),strings)
        self.keys=[rows[skill.number]['skill'] for skill in self.tree.skills]
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(14)
        self.sheet=Sheet(art)
        layout.addWidget(self.sheet,43)
        self.panel=SkillTree()
        self.panel.setMinimumWidth(310)
        layout.addWidget(self.panel,37,Qt.AlignmentFlag.AlignCenter)
        card=Card('Fertigkeiten',padding=12)
        layout.addWidget(card,24)
        card.add(label('Vergeben → mit Ausrüstung','klein',wrap=True))
        self.list=card.add(QTextBrowser(),1)
        self.free=card.add(label('','leise',wrap=True))
        card.add(label('Schaden je Treffer vor Gegnerresistenz. Restleben und Schaden/s aus dem 10-Sekunden-Vergleich.','klein',wrap=True))

    def resizeEvent(self,event):
        self.panel.setFixedWidth(max(310,min(int(self.width()*.36),int((self.height()-4)*897/1276))))
        super().resizeEvent(event)

    def show_gear(self,items,build,targets):
        model=self.model
        stats=model.total(items)
        damage={}
        fight=model.fight(stats,build,targets,damage)
        self.sheet.values=model,build,stats,fight,damage
        self.sheet.update()
        profile=model.profile
        hard=profile['hard'] if profile else model.builds[build]
        points=skills.Points(self.tree.kind,profile['level'] if profile else LEVEL,tuple(hard.get(k,0) for k in self.keys))
        levels={}
        direct={}
        for _,bonuses,r,*_ in items:
            if 'source' in r:
                for number,values in r['source']['mods']:
                    if number==107 and values[0] in [sk.number for sk in self.tree.skills]:
                        key=self.keys[[sk.number for sk in self.tree.skills].index(values[0])]
                        direct[key]=direct.get(key,0)+values[-1]
                continue
            for _,code,param,lo,hi in properties(r,'t1' if '*rune name' in r else ''):
                if code=='skill' and param in self.keys:
                    direct[param]=direct.get(param,0)+int(lo)
        sections=[]
        for page,title in enumerate(self.tree.tabs,1):
            lines=[]
            for key,skill,n in zip(self.keys,self.tree.skills,points.spent):
                if skill.page!=page:
                    continue
                specific=direct.get(key,0)
                tree=('fireskill','lightningskill','coldskill')[page-1]
                total=n+specific+stats['sor' if self.tree.kind==1 else 'classskills']+stats['allskills']+stats[tree] if n or specific else 0
                levels[skill.number]=total
                if total:
                    lines.append(f'<tr><td>{skill.name}</td><td align="right" style="color:{BLUE}">{n} → {total}</td></tr>')
            if lines:
                sections.append(f'<b style="color:{GOLD}">{title}</b><table width="100%">'+''.join(lines)+'</table>')
        self.list.setHtml('<br>'.join(sections))
        self.free.setText(f'{sum(points.spent)} Punkte vergeben')
        self.panel.set(self.tree,points,self.art,levels)
