"""Direkter Vergleich vergebener und zusätzlicher Stufen."""
from view.lang import tr
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter,QColor
from view import theme


class Bars(QWidget):
    def __init__(self):
        super().__init__()
        self.groups={}
        self.setMinimumHeight(232)
        self.setToolTip(tr('Farbe = vergebene Punkte · Hell = Ausrüstung · Zahlen = bisher → Vorschau','Color = allocated points · Light = gear · Numbers = current → preview'))

    def compare(self,tree,points,old,new):
        self.groups={i:[] for i in (2,3,1)}
        for sk,n in zip(tree.skills,points.spent):
            a,b=old.get(sk.number,0),new.get(sk.number,0)
            if a or b:
                self.groups[sk.page].append((sk.name,n,a,b))
        self.spent=sum(points.spent)
        self.names=tree.tabs
        self.update()

    def paintEvent(self,event):
        if not self.groups:
            return
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w,h=self.width(),self.height()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#0a1916'))
        p.drawRoundedRect(self.rect(),9,9)
        def txt(x,y,width,height,s,color,size,right=False):
            f=theme.font(size)
            p.setFont(f)
            while p.fontMetrics().horizontalAdvance(s)>width and size>11:
                size-=1
                f.setPixelSize(size)
                p.setFont(f)
            p.setPen(QColor(color))
            align=Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft
            p.drawText(QRectF(x,y,width,height),align|Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(s,Qt.TextElideMode.ElideRight,int(width)))
        txt(14,5,120,26,'Skills','#6ce7bc',19)
        txt(130,5,w-144,26,tr(f'{self.spent} Punkte',f'{self.spent} points'),'#afccc1',14,True)
        groups=[k for k,v in self.groups.items() if v]
        cols=[[],[]]
        for k in sorted(groups,key=lambda k:-len(self.groups[k])):
            min(cols,key=lambda col:sum(1+len(self.groups[i]) for i in col)).append(k)
        size=max(1,max(sum(len(self.groups[i])+1 for i in col) for col in cols))
        step=min(37,(h-61)/size)
        top=max([1]+[max(a,b) for group in self.groups.values() for _,_,a,b in group])
        width=(w-46)/2
        for column,group in enumerate(cols):
            x=14+column*(width+18)
            y=34
            for k in group:
                color={2:'#ffe361',3:'#68bdff',1:'#ff8b4e'}[k]
                txt(x,y,width,step,self.names[k-1],color,min(17,max(11,int(step*.73))))
                y+=step
                for title,n,a,b in sorted(self.groups[k],key=lambda t:-t[2]):
                    val=str(b) if a==b else f'{a} → {b}'
                    fg='#e1f4ec' if a==b else theme.GOOD if b>a else theme.BAD
                    font=min(16,max(10,int(step*.64)))
                    txt(x,y,width-(32 if a==b else 74),step-4,title,'#e1f4ec',font)
                    txt(x,y,width,step-4,val,fg,font,True)
                    for length,c in [(width,'#31403c'),(width*b/top,'#d7f6eb'),(width*n/top,color)]:
                        p.fillRect(QRectF(x,y+step-4,length,3),QColor(c))
                    y+=step
        txt(14,h-24,w-28,21,tr('Farbe = vergeben    ·    Hell = Ausrüstung    ·    Bisher → Vorschau','Color = allocated    ·    Light = gear    ·    Current → preview'),'#a8c6ba',12)
        p.end()
