from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame,QLabel,QHBoxLayout,QVBoxLayout
def label(text='', role='', tone='', wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if role:
        w.setProperty('rolle', role)
    if tone:
        w.setProperty('ton', tone)
    w.setWordWrap(wrap)
    return w


def box(layout_type, spacing=8, margins=(0, 0, 0, 0)):
    lay = layout_type()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    return lay

class Card(QFrame):
    def __init__(self, title='', icon='', extra=None, padding=18, spacing=12):
        super().__init__()
        self.setObjectName('karte')
        self.body = box(QVBoxLayout, spacing, (padding, padding - 2, padding, padding))
        self.setLayout(self.body)
        if title:
            head = box(QHBoxLayout, 9)
            self.title = label(title, 'kartentitel')
            head.addWidget(self.title)
            head.addStretch(1)
            if extra:
                head.addWidget(extra)
            self.body.addLayout(head)

    def add(self, thing, stretch=0):
        self.body.addLayout(thing, stretch) if hasattr(thing, 'addWidget') else self.body.addWidget(thing, stretch)
        return thing
