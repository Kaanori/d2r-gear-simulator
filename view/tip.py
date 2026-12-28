"""What a thing or a skill is, in the game's own look, beside the mouse. Drawn inside the window, so no window system can misplace it."""
import re

from PyQt6.QtCore import QPoint, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from . import theme
from .lang import tr


A = Qt.AlignmentFlag
WHITE, BLUE, GREY = '#f2f0ee', '#8088ff', '#9a9490'
PLAIN = re.compile(r'(Defense:|One-Hand|Two-Hand|Throw|Durability|Required|Weapon Speed|Chance to Block|Smite|Kick|Quantity|\()')
_game = {'family': None}


def take_font(data):
    """The game's own type, for as long as the program runs."""
    number = QFontDatabase.addApplicationFontFromData(data)
    families = QFontDatabase.applicationFontFamilies(number) if number >= 0 else []
    _game['family'] = families[0] if families else None


def game_font(px):
    f = theme.font(px)
    if _game['family']:
        f.setFamilies([_game['family'], *f.families()])
    return f


def item_lines(item):
    """(text, colour) for each line, as the game shows a thing."""
    lines = [(f'{item.count} × {item.name}' if item.count > 1 else item.name, theme.QUALITY.get(item.quality, WHITE))]
    if item.base and item.base != item.name:
        lines.append((item.base, GREY))
    details = [d.strip() for d in item.details.split(';') if d.strip()]
    inside = [s for s in item.sockets if s]
    if item.quality == 'Runeword' and inside:
        lines.append(("'" + ''.join(s.partition(' Rune')[0] for s in inside if ' Rune' in s) + "'", theme.QUALITY['Runeword']))
    last = [d for d in details if d.startswith('Socketed')]
    rest = [d for d in details if d not in last and not d.startswith('in its sockets')]
    lines += [(d, WHITE) for d in rest if PLAIN.match(d)] + [(d, BLUE) for d in rest if not PLAIN.match(d)] + [(d, BLUE) for d in last]
    if inside and item.quality != 'Runeword':
        lines.append((tr('In den Sockeln: ', 'In its sockets: ') + ', '.join(inside), GREY))
    if item.unknown:
        lines.append((tr('Nicht identifiziert', 'Not identified'), theme.BAD))
    return lines


def skill_lines(skill, points, level=None):
    """level: with what the equipment adds, None when unavailable."""
    lines = [(skill.name, theme.QUALITY['Set'])] + [(t, WHITE) for t in skill.text.split('\n') if t.strip()]
    lines.append((tr(f'Punkte: {points} von {skill.most}', f'Points: {points} of {skill.most}') if skill.most else tr(f'Punkte: {points}', f'Points: {points}'), BLUE if points else GREY))
    if level is not None and (level or points):
        lines.append((tr(f'Stufe mit Ausrüstung: {level}', f'Level with equipment: {level}'), BLUE))
    if skill.level > 1:
        lines.append((tr(f'Benötigte Stufe: {skill.level}', f'Required level: {skill.level}'), WHITE))
    if skill.needs:
        lines.append((tr('Braucht vorher: ', 'Needs first: ') + ', '.join(skill.needs), GREY))
    return lines


class Tip(QWidget):
    """One for each window."""

    def __init__(self, window):
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setObjectName('gametip')
        self.lines, self.px, self.high = [], 15, 20
        self.hide()

    @classmethod
    def of(cls, widget):
        window = widget.window()
        return window.findChild(cls, 'gametip', Qt.FindChildOption.FindDirectChildrenOnly) or cls(window)

    def show_at(self, widget, rect, lines):
        """rect: what it speaks of, in the widget's own dots."""
        window = self.parentWidget()
        most = min(460, window.width() - 24)
        for px in range(15, 8, -1):
            m = QFontMetrics(game_font(px))
            wrapped = [(part, c) for text, c in lines for part in self._wrap(text, m, most - 32)]
            high = round(m.height() * 1.12)
            if len(wrapped) * high + 22 <= window.height() - 16:
                break
        self.lines, self.px, self.high = wrapped, px, high
        w = min(most, max((m.horizontalAdvance(t) for t, _ in wrapped), default=0) + 34)
        h = len(wrapped) * high + 22
        self.resize(w, h)
        a = widget.mapTo(window, QPoint(int(rect.left()), int(rect.top())))
        x = a.x() + int(rect.width()) + 10
        if x + w > window.width() - 8:
            x = a.x() - w - 10
        x = max(8, min(x, window.width() - w - 8))
        y = max(8, min(a.y() + int(rect.height() / 2) - h // 2, window.height() - h - 8))
        self.move(x, y)
        self.raise_()
        self.show()
        self.update()

    @staticmethod
    def _wrap(text, m, wide):
        lines = ['']
        for word in text.split():
            longer = f'{lines[-1]} {word}'.strip()
            if lines[-1] and m.horizontalAdvance(longer) > wide:
                lines.append(word)
            else:
                lines[-1] = longer
        return lines

    def paintEvent(self, e):
        p = QPainter(self)
        p.setPen(QPen(QColor('#4a4140'), 1))
        p.setBrush(QColor(6, 5, 6, 240))
        p.drawRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5))
        p.setFont(game_font(self.px))
        for n, (text, color) in enumerate(self.lines):
            p.setPen(QColor(color))
            p.drawText(QRectF(0, 11 + n * self.high, self.width(), self.high), A.AlignCenter, text)


class Hover:
    """For widgets with things to point at: hot_at(point) gives (ident, rectangle, lines) or None."""
    hot = None

    def point_at(self, point):
        found = self.hot_at(point)
        ident = found[0] if found else None
        if ident != self.hot:
            self.hot = ident
            self.update()
            if found:
                Tip.of(self).show_at(self, found[1], found[2])
            else:
                Tip.of(self).hide()

    def point_away(self):
        if self.hot is not None:
            self.hot = None
            Tip.of(self).hide()
            self.update()

    def leaveEvent(self, e):
        self.point_away()
        super().leaveEvent(e)

    def hideEvent(self, e):
        self.point_away()
        super().hideEvent(e)

    def wheelEvent(self, e):
        self.point_away()
        super().wheelEvent(e)


def socket_spots(n, wide, high):
    """Where up to six sockets sit on a thing of so many fields: (column, row), both may be halves."""
    if wide < 2 or n <= high and n <= 3:
        return [((wide - 1) / 2, (high - n) / 2 + k) for k in range(n)] if n <= high else [((wide - 1) / 2, k * (high - 1) / max(1, n - 1)) for k in range(n)]
    rows = {2: (2,), 3: (2, 1), 4: (2, 2), 5: (2, 1, 2), 6: (2, 2, 2)}.get(n, (1,) * n)
    left = (wide - 2) / 2
    step = min(1, (high - 1) / max(1, len(rows) - 1))  # (Closer together when there are more rows than fields.)
    top = (high - 1 - step * (len(rows) - 1)) / 2
    return [(left + (k if many == 2 else .5), top + r * step) for r, many in enumerate(rows) for k in range(many)]


def paint_sockets(p, item, rect, fields, art, tables, ratio):
    """What is in its sockets, over the thing itself. fields: its columns and rows."""
    inside = item.sockets[:6]
    if not inside or art is None:
        return
    cell = min(rect.width() / fields[0], rect.height() / fields[1])
    left, top = rect.center().x() - cell * fields[0] / 2, rect.center().y() - cell * fields[1] / 2
    for what, (c, r) in zip(inside, socket_spots(len(inside), *fields)):
        spot = QRectF(left + c * cell, top + r * cell, cell, cell)
        for name in ('panel/gemsocket', art.filling(what, tables) if what else None):
            picture = name and art.pixmap(name, cell, cell, ratio)
            if picture:
                size = picture.deviceIndependentSize()
                p.drawPixmap(spot.center() - QRectF(0, 0, size.width(), size.height()).center(), picture)
