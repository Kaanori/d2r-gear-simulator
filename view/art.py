"""The game's own pictures and words, the mod's before the game's. They stay on this computer: nothing of them is kept in the project."""
from collections import OrderedDict
import json
import re
import struct

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap


UI = 'data/hd/global/ui/'
WANTED = (UI, 'data/hd/items/', 'data/hd/ui/fonts/', 'data/local/lng/strings/')
KEEP = 400  # Pictures held ready.


def plain(name):
    return re.sub(r'[^a-z0-9]+', '_', re.sub(r"['’*]", '', name.lower())).strip('_')


def sprite(data):
    """The picture in a sprite file, all its frames beside each other, and how many they are."""
    if data[:4] != b'SpA1' or struct.unpack('<H', data[4:6])[0] != 31:
        raise ValueError('unknown kind of sprite')
    w, h, _, frames = struct.unpack('<4I', data[8:24])
    if not (0 < w <= 16384 and 0 < h <= 16384 and len(data) >= 40 + w * h * 4):
        raise ValueError('sprite cut short')
    return QImage(data[40:40 + w * h * 4], w, h, w * 4, QImage.Format.Format_RGBA8888).copy(), max(1, frames)


class Art:
    def __init__(self,game):
        self.game=game
        self.assets = {k: v['asset'] for k, v in self._pairs('items')}
        self.named = {'Unique': dict(self._pairs('uniques')), 'Set': dict(self._pairs('sets'))}
        self.ready, self.shapes, self.fillings = OrderedDict(), {}, {}

    def read(self, name):
        return self.game.read(name)

    def json(self, name):
        try:
            return json.loads(self.read(name).decode('utf-8-sig'))
        except KeyError:
            return []

    def _pairs(self, name):
        return [pair for entry in self.json(f'data/hd/items/{name}.json') for pair in entry.items()]

    def has(self, name):
        name = f'{UI}{name}.sprite'
        return bool((self.game.archive and name in self.game.archive.files)
                    or (self.game.mod and (self.game.mod/name).is_file())
                    or (self.game.root/name).is_file())

    def item(self, item, kind):
        """The name of a thing's picture, or None."""
        if kind is None or not kind.code:
            return None
        own = self.named.get(item.quality, {}).get(plain(item.raw or item.name), {}).get(kind.tier)
        for asset in (own, self.assets.get(kind.code)):
            if asset and self.has(name := f'items/{kind.shelf}/{asset}'):
                return name
        return None

    def filling(self, name, tables):
        """The picture of what sits in a socket, by its name: a rune, a gem, else a jewel."""
        if name not in self.fillings:
            sought = plain(re.sub(r' \(#\d+\)$', '', name))
            asset = next((self.assets.get(k.code) for k in (tables.kinds.values() if tables else ()) if k.shelf == 'misc' and plain(k.name) == sought), None)
            self.fillings[name] = f'items/misc/{asset or self.assets.get("jew")}'
        return self.fillings[name]

    def shape(self, name):
        """Width and height of one frame, in the picture's own dots."""
        if name not in self.shapes:
            try:
                w, h, _, frames = struct.unpack('<4I', self.read(f'{UI}{name}.sprite')[8:24])
                self.shapes[name] = w // max(1, frames), h
            except (OSError, KeyError, ValueError, struct.error):
                self.shapes[name] = 1, 1
        return self.shapes[name]

    def pixmap(self, name, width, height, ratio=1.0, frame=None, crop=None):
        """The picture as large as it fits into width x height, or None. crop: x, y, width, height in the picture's own dots."""
        key = name, round(width * ratio), round(height * ratio), ratio, frame, crop
        if key in self.ready:
            self.ready.move_to_end(key)
            return self.ready[key]
        try:
            image, frames = sprite(self.read(f'{UI}{name}.sprite'))
        except (OSError, KeyError, ValueError):
            picture = None
        else:
            if frame is not None:
                wide = image.width() // frames
                image = image.copy(wide * frame, 0, wide, image.height())
            if crop:
                image = image.copy(*crop)
            picture = QPixmap.fromImage(image.scaled(max(1, key[1]), max(1, key[2]), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            picture.setDevicePixelRatio(ratio)
        self.ready[key] = picture
        while len(self.ready) > KEEP:
            self.ready.popitem(last=False)
        return picture
