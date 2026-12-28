"""What she and her mercenary wear, and the skill tree, on the game's own panels."""
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QSizePolicy, QWidget

from . import theme
from .lang import tr
from .tip import Hover, game_font, item_lines, paint_sockets, skill_lines

A = Qt.AlignmentFlag
# Panel, the part of it that is shown, and the slots in the panel's own dots.
HERO = ('panel/inventory/background', (60, 150, 1042, 740), {
    'right hand': (100, 226, 212, 404), 'left hand': (852, 226, 212, 404), 'head': (476, 182, 208, 206), 'neck': (710, 344, 114, 114),
    'torso': (476, 420, 208, 308), 'gloves': (100, 662, 212, 208), 'feet': (852, 662, 212, 208), 'right ring': (336, 762, 112, 108),
    'left ring': (710, 762, 112, 108), 'waist': (476, 762, 208, 108)})
MERCENARY = ('panel/hireling/hirelingpanel', (60, 80, 1042, 740), {
    'right hand': (100, 148, 212, 402), 'left hand': (852, 148, 212, 402), 'head': (472, 100, 210, 208), 'neck': (712, 264, 112, 114),
    'torso': (472, 342, 210, 308), 'gloves': (100, 584, 212, 208), 'feet': (852, 584, 212, 208), 'right ring': (336, 682, 114, 110),
    'left ring': (712, 682, 114, 110), 'waist': (472, 682, 210, 110)})
FIELDS = {'right hand': (2, 4), 'left hand': (2, 4), 'head': (2, 2), 'neck': (1, 1), 'torso': (2, 3), 'gloves': (2, 2), 'feet': (2, 2),
          'right ring': (1, 1), 'left ring': (1, 1), 'waist': (2, 1)}
SHADOW = {'head': 'headarmor', 'neck': 'amulet', 'torso': 'chestarmor', 'gloves': 'glove', 'feet': 'boots', 'right ring': 'ring', 'left ring': 'ring',
          'waist': 'belt', 'right hand': 'weapon', 'left hand': 'shield'}
SWAP = {'right hand': (98, 174), 'left hand': (850, 174)}  # The strips above the hands: first and second set of weapons.


class Panel(Hover, QWidget):
    """A picture of the game's that keeps its shape."""
    part = (0, 0, 100, 100)

    def __init__(self, name):
        super().__init__()
        self.art = self.tables = None
        self.setMouseTracking(True)
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setFixedHeight(round(self.width() * self.part[3] / self.part[2]))

    @property
    def scale(self):
        return self.width() / self.part[2]

    def at(self, x, y, w, h):
        """A rectangle in the panel's dots, on screen."""
        s = self.scale
        return QRectF((x - self.part[0]) * s, (y - self.part[1]) * s, w * s, h * s)

    def mouseMoveEvent(self, e):
        self.point_at(e.position())

    def picture(self, p, name, rect, **more):
        picture = self.art.pixmap(name, rect.width(), rect.height(), self.devicePixelRatioF(), **more) if name else None
        if picture:
            size = picture.deviceIndependentSize()
            p.drawPixmap(rect.center() - QPointF(size.width() / 2, size.height() / 2), picture)
        return bool(picture)


class Doll(Panel):
    def __init__(self, name, shape):
        super().__init__(name)
        self.ground, self.part, self.slots = shape
        self.worn, self.second = {}, False
        self.fit, self.aim = (), ''  # While something is dragged: the slots it fits, and the one below the mouse.

    def set(self, worn, art, tables):
        """worn: slot -> thing; the second set of weapons as 'swap right hand', 'swap left hand'."""
        if (worn, art, tables) != (self.worn, self.art, self.tables):
            self.point_away()
            self.worn, self.art, self.tables = worn, art, tables
            self.update()

    def offer(self, slots):
        self.fit, self.aim = tuple(slots), ''
        self.update()

    def aim_at(self, point):
        """The slot below a dragged thing, by name, or ''. Over a tab it turns to that set of weapons."""
        point = QPointF(point)
        for r, second in self._tabs():
            if r.contains(point) and second != self.second:
                self.second = second
        slot = next((s for s, r in self.slots.items() if self.at(*r).contains(point)), '')
        if slot != self.aim:
            self.aim = slot
        self.update()
        return f'swap {slot}' if slot in SWAP and self.second else slot

    def here(self, slot):
        return self.worn.get(f'swap {slot}' if self.second and slot in SWAP else slot)

    def hot_at(self, point):
        for slot, r in self.slots.items():
            if self.at(*r).contains(QPointF(point)) and (i := self.here(slot)):
                return slot, self.at(*r), item_lines(i)
        return None

    def _tabs(self):
        """(rectangle, whether it is the second set) of the four little tabs."""
        if self.slots is not HERO[2]:
            return []
        return [(self.at(x + k * 108, y, 106, 46), bool(k)) for x, y in SWAP.values() for k in (0, 1)]

    def mousePressEvent(self, e):
        for r, second in self._tabs():
            if r.contains(e.position()) and second != self.second:
                self.point_away()
                self.second = second
                self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.art is None:
            return
        self.picture(p, self.ground, QRectF(self.rect()), crop=self.part)
        for r, second in self._tabs():
            p.fillRect(r, QColor('#3a332c' if second == self.second else '#0d0c0c'))
            p.setPen(QColor(theme.BRASS_LIGHT if second == self.second else theme.FAINT))
            p.setFont(game_font(max(9, round(26 * self.scale))))
            p.drawText(r, A.AlignCenter, 'II' if second else 'I')
        for slot, r in self.slots.items():
            rect, i = self.at(*r).adjusted(3, 3, -3, -3), self.here(slot)
            if self.fit or self.aim == slot:
                good = slot in self.fit
                if good or self.aim == slot:
                    p.fillRect(rect, theme.color(theme.GOOD if good else theme.BAD, 120 if self.aim == slot else 45))
            if i is None:
                p.setOpacity(.55)
                self.picture(p, f'panel/inventory/inventory_paperdoll_{SHADOW[slot]}', rect)
                p.setOpacity(1)
                continue
            p.fillRect(rect, theme.color(theme.QUALITY.get(i.quality, theme.DIM), 60 if slot == self.hot else 26))
            kind = self.tables.kinds.get(i.number) if self.tables else None
            fields = (min(2, kind.width), min(4, kind.height)) if kind else FIELDS[slot]
            cell = min(rect.width() / FIELDS[slot][0], rect.height() / FIELDS[slot][1])
            mine = QRectF(0, 0, cell * fields[0], cell * fields[1])
            mine.moveCenter(rect.center())
            if not self.picture(p, self.art.item(i, kind), mine):
                p.setPen(QColor(theme.QUALITY.get(i.quality, theme.TEXT)))
                p.setFont(theme.font(11))
                p.drawText(rect, A.AlignCenter | Qt.TextFlag.TextWordWrap, i.name)
            if slot == self.hot:
                paint_sockets(p, i, mine, fields, self.art, self.tables, self.devicePixelRatioF())


COLUMNS, ROWS = (187, 449, 709), (200, 380, 557, 737, 917, 1093)


class SkillTree(Panel):
    """The three pages of a class. Their pictures stand in the game's order: page 3 at the left."""
    part = (64, 16, 897, 1276)
    turned = pyqtSignal(int)

    def __init__(self):
        super().__init__(tr('Fähigkeitenbaum', 'Skill tree'))
        self.tree = self.points = self.levels = None
        self.page, self.own = 1, False

    def set(self, tree, points, art, levels=None):
        if (tree, points, art, levels) != (self.tree, self.points, self.art, self.levels):
            self.point_away()
            if tree and points and (not self.tree or tree.kind != self.tree.kind):
                spent = lambda page: sum(n for s, n in zip(tree.skills, points.spent) if s.page == page)
                self.page = max((1, 2, 3), key=spent)
            self.tree, self.points, self.art, self.levels = tree, points, art, levels
            self.update()

    def _spots(self):
        for s, n in zip(self.tree.skills, self.points.spent) if self.tree and self.points else ():
            if s.page == self.page:
                x, y = COLUMNS[s.column - 1] + 64, ROWS[s.row - 1] + 16
                yield s, n, self.at(x - 66, y - 65, 132, 130), self.at(x + 82, y + 18, 54, 54)

    def _tabs(self):
        return [(self.at(64 + k * 300, 16, 296, 84), 3 - k) for k in range(3)]

    def hot_at(self, point):
        return next(((s.name, r, skill_lines(s, n, None if self.levels is None else self.levels.get(s.number, 0))) for s, n, r, _ in self._spots() if r.contains(QPointF(point))), None)

    def mousePressEvent(self, e):
        for r, page in self._tabs():
            if r.contains(e.position()) and page != self.page:
                self.point_away()
                self.page = page
                self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.art is None or not (self.tree and self.points):
            return
        self.picture(p, 'spells/skill_trees/panel_skilltreebg', QRectF(self.rect()), crop=self.part)
        high = self.art.shape(self.tree.ground)[1]
        self.picture(p, self.tree.ground, self.at(64, 16, 897, high), frame=3 - self.page)
        for r, page in self._tabs():
            p.setPen(QColor(theme.TEXT if page == self.page else theme.DIM))
            p.setFont(game_font(max(8, round(27 * self.scale))))
            p.drawText(r.adjusted(4, 0, -4, 0), A.AlignCenter | Qt.TextFlag.TextWordWrap, self.tree.tabs[page - 1])
        for s, n, r, box in self._spots():
            p.setOpacity(1 if n else .38)
            if not self.picture(p, self.tree.sheet, r, frame=s.icon):
                p.setPen(QColor(theme.TEXT))
                p.setFont(theme.font(10))
                p.drawText(r,A.AlignCenter | Qt.TextFlag.TextWordWrap,s.name)
            p.setOpacity(1)
            if s.name == self.hot:
                p.setPen(QColor(theme.BRASS_LIGHT))
                p.drawRect(r)
            if n:
                p.setPen(QColor('#9aa0ff'))
                p.setFont(theme.font(max(9, round(38 * self.scale))))
                p.drawText(box, A.AlignCenter, str(n))
        p.setPen(QColor(theme.TEXT))
        p.setFont(game_font(max(9, round(30 * self.scale))))
        p.drawText(self.at(64, 1222, 897, 66), A.AlignCenter, tr(f'{sum(self.points.spent)} Punkte vergeben', f'{sum(self.points.spent)} points spent'))
