"""Colours, type and the one style sheet. Everything drawn by hand takes its colours from here too."""
from PyQt6.QtGui import QColor, QFont

BG, SIDE, CARD, RAISED, HOVER = '#121011', '#0d0b0c', '#1a1719', '#242022', '#2d282a'
LINE, LINE_STRONG = '#2c2729', '#443c3d'
TEXT, DIM, FAINT = '#efe9e2', '#b3a9a1', '#8a807a'
BRASS, BRASS_LIGHT, BRASS_DEEP = '#d0a15c', '#e6bd7e', '#3a2d1b'
BLOOD, MANA = '#b3282d', '#2f62c9'
GOOD, WARN, BAD = '#86bd74', '#e3ab45', '#ec6f5e'
GAME, STREAM = '#c98500', '#3987e5'
TONES = {'gut': GOOD, 'warn': WARN, 'schlecht': BAD, '': DIM}
QUALITY = {'Unique': '#cfa86a', 'Set': '#6cc563', 'Rare': '#ece070', 'Magic': '#8f97ff', 'Crafted': '#e59a4c', 'Runeword': '#d9b877'}

SERIF = 'Noto Serif Display, Noto Serif, DejaVu Serif, serif'
MONO = 'Adwaita Mono, DejaVu Sans Mono, monospace'


def color(name, alpha=255):
    c = QColor(name)
    c.setAlpha(alpha)
    return c


def font(px, weight=QFont.Weight.Normal, serif=False, mono=False):
    f = QFont()
    f.setFamilies([x.strip() for x in (SERIF if serif else MONO if mono else 'Noto Sans, Adwaita Sans, DejaVu Sans').split(',')])
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


SHEET = f'''
* {{ font-family: "Noto Sans", "Adwaita Sans", "DejaVu Sans"; font-size: 14px; color: {TEXT}; outline: none; }}
QMainWindow, QWidget#inhalt, QDialog {{ background: {BG}; }}
QWidget#seite, QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollArea {{ border: none; }}
QFrame#leiste {{ background: {SIDE}; border-right: 1px solid {LINE}; }}
QFrame#karte {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 10px; }}
QFrame#innen {{ background: {RAISED}; border: none; border-radius: 8px; }}
QFrame#strich {{ background: {LINE}; border: none; }}
QLabel {{ background: transparent; }}
QLabel[rolle="titel"] {{ font-family: "Noto Serif Display", "Noto Serif"; font-size: 28px; font-weight: 600; }}
QLabel[rolle="untertitel"] {{ color: {DIM}; }}
QLabel[rolle="kartentitel"] {{ font-size: 15px; font-weight: 600; }}
QLabel[rolle="leise"] {{ color: {DIM}; font-size: 13px; }}
QLabel[rolle="klein"] {{ color: {DIM}; font-size: 12px; }}
QLabel[rolle="zahl"] {{ font-family: "Noto Serif Display", "Noto Serif"; font-size: 26px; font-weight: 600; }}
QLabel[rolle="marke"] {{ font-family: "Noto Serif Display", "Noto Serif"; font-size: 19px; font-weight: 600; }}
QLabel[ton="gut"] {{ color: {GOOD}; }}
QLabel[ton="warn"] {{ color: {WARN}; }}
QLabel[ton="schlecht"] {{ color: {BAD}; }}

QPushButton {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; border-radius: 8px; padding: 9px 16px; font-weight: 500; }}
QPushButton:hover {{ background: {HOVER}; border-color: #5b5052; }}
QPushButton:pressed {{ background: {CARD}; }}
QPushButton:focus {{ border: 1px solid {BRASS}; }}
QPushButton:disabled {{ background: {CARD}; color: {FAINT}; border-color: {LINE}; }}
QPushButton[art="haupt"] {{ background: {BRASS}; color: #1b140a; border-color: {BRASS}; font-weight: 600; }}
QPushButton[art="haupt"]:hover {{ background: {BRASS_LIGHT}; }}
QPushButton[art="haupt"]:pressed {{ background: #b98c4b; }}
QPushButton[art="haupt"]:focus {{ border: 2px solid {TEXT}; padding: 8px 15px; }}
QPushButton[art="haupt"]:disabled {{ background: {CARD}; color: {FAINT}; border-color: {LINE}; }}
QPushButton[art="gefahr"] {{ color: {BAD}; border-color: #5a2f2b; }}
QPushButton[art="gefahr"]:hover {{ background: #33201f; border-color: #8a443c; }}
QPushButton[art="gefahr"]:focus {{ border: 1px solid {BAD}; }}
QPushButton[art="gefahr"]:disabled {{ color: {FAINT}; border-color: {LINE}; }}
QPushButton[art="still"] {{ background: transparent; border: 1px solid transparent; color: {DIM}; padding: 6px 10px; }}
QPushButton[art="still"]:hover {{ background: {RAISED}; color: {TEXT}; }}
QPushButton[art="still"]:focus {{ border: 1px solid {BRASS}; }}
QPushButton[art="wahl"] {{ background: transparent; border: 1px solid transparent; border-radius: 7px; color: {DIM}; padding: 6px 12px; }}
QPushButton[art="wahl"]:hover {{ color: {TEXT}; background: {RAISED}; }}
QPushButton[art="wahl"]:checked {{ background: {BRASS_DEEP}; color: {BRASS_LIGHT}; }}
QPushButton[art="wahl"]:focus {{ border: 1px solid {BRASS}; }}

QLineEdit, QComboBox {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; border-radius: 8px; padding: 7px 11px; min-height: 20px;
    selection-background-color: {BRASS}; selection-color: #1b140a; }}
QLineEdit:focus, QComboBox:focus {{ border-color: {BRASS}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}

QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; padding: 4px; selection-background-color: {BRASS_DEEP}; selection-color: {BRASS_LIGHT}; }}
QCheckBox {{ spacing: 8px; color: {DIM}; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {LINE_STRONG}; background: {RAISED}; }}
QCheckBox::indicator:checked {{ background: {BRASS}; border-color: {BRASS};  }}
QCheckBox:focus {{ color: {TEXT}; }}
QCheckBox::indicator:focus {{ border-color: {BRASS_LIGHT}; }}

QListView, QTableView {{ background: transparent; border: none; selection-background-color: {BRASS_DEEP}; selection-color: {TEXT}; }}
QTableView {{ gridline-color: transparent; alternate-background-color: #1e1b1d; }}
QTableView::item {{ padding: 0 10px; border: none; }}
QTableView::item:selected {{ background: {BRASS_DEEP}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: {CARD}; color: {DIM}; border: none; border-bottom: 1px solid {LINE}; padding: 7px 13px; font-size: 12px; font-weight: 600; }}
QHeaderView::section:hover {{ color: {TEXT}; }}
QTableCornerButton::section {{ background: transparent; }}

QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {LINE_STRONG}; border-radius: 4px; min-height: 36px; }}
QScrollBar::handle:vertical:hover {{ background: #635859; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {LINE_STRONG}; border-radius: 4px; min-width: 36px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; width: 0; height: 0; }}
QMenu {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE_STRONG}; padding: 5px; }}
QMenu::item {{ padding: 6px 26px 6px 14px; border-radius: 5px; }}
QMenu::item:selected {{ background: {BRASS_DEEP}; color: {BRASS_LIGHT}; }}
QMenu::item:disabled {{ color: {FAINT}; background: transparent; }}
QMenu::separator {{ height: 1px; background: {LINE_STRONG}; margin: 5px 8px; }}
QToolTip {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE_STRONG}; padding: 6px 8px; }}
'''
