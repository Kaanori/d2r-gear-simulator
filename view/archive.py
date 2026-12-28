"""Reads single files out of the game's own archive (CASC, static container). Only ever reads."""
from pathlib import Path
import re
import struct
import zlib


def blte(data):
    """Unpacks one BLTE block list."""
    if data[:1] == b'\x78':  # (The tables lie there bare.)
        return zlib.decompress(data)
    if data[:4] != b'BLTE':
        raise ValueError('not BLTE')
    head = int.from_bytes(data[4:8], 'big')
    if not head:
        return _chunk(data[8:])
    count, at, out = int.from_bytes(data[9:12], 'big'), head, []
    for i in range(count):
        size = int.from_bytes(data[12 + 24 * i:16 + 24 * i], 'big')
        out.append(_chunk(data[at:at + size]))
        at += size
    return b''.join(out)


def _chunk(c):
    if c[:1] == b'N':
        return c[1:]
    if c[:1] == b'Z':
        return zlib.decompress(c[1:])
    raise ValueError(f'chunk kind {c[:1]!r}')


class Archive:
    def __init__(self, folder):
        self.folder = Path(folder)
        config = (self.folder / '.build.config').read_text()
        self.files = {}
        for m in re.finditer(r'^vfs-(\d+) = \w+ (\w+)$', config, re.M):
            size = re.search(rf'^vfs-{m[1]}-size = \d+ (\d+)$', config, re.M)
            self._table(blte(self._raw(bytes.fromhex(m[2]), int(size[1]))))

    def _raw(self, key, size):
        # The key says where it lies: storage, archive, offset.
        with open(self.folder / f'{key[9]:02x}-{key[10]:08x}.data', 'rb') as f:
            f.seek(int.from_bytes(key[11:16], 'big'))
            return f.read(size)

    def _table(self, d):
        if d[:4] != b'TVFS':
            raise ValueError('not TVFS')
        keysize = d[6]
        paths, pathsize, spans, _, blobs, blobsize = struct.unpack('>6I', d[12:36])
        width = 4 if blobsize > 0xffffff else 3 if blobsize > 0xffff else 2 if blobsize > 0xff else 1

        def file(name, value):
            at, parts = spans + value, []
            for i in range(d[at]):
                p = at + 1 + i * (8 + width)
                blob = blobs + int.from_bytes(d[p + 8:p + 8 + width], 'big')
                parts.append((d[blob:blob + keysize], int.from_bytes(d[blob + keysize:blob + keysize + 4], 'big')))
            self.files[name.lower()] = parts

        def walk(at, end, path):
            start = path
            while at < end:
                if d[at] == 0:
                    path, at = path + '/', at + 1
                if at < end and d[at] != 0xff:
                    n = d[at]
                    path, at = path + d[at + 1:at + 1 + n].decode('latin-1'), at + 1 + n
                if at < end and d[at] == 0:
                    path, at = path + '/', at + 1
                if at < end and d[at] == 0xff:
                    value, at = int.from_bytes(d[at + 1:at + 5], 'big'), at + 5
                    if value & 0x80000000:
                        size = (value & 0x7fffffff) - 4
                        walk(at, at + size, path)
                        at += size
                    else:
                        file(path, value)
                    path = start
                elif path[-1:] != '/':
                    path += '/'
        walk(paths, paths + pathsize, '')

    def read(self, name):
        return b''.join(blte(self._raw(k, n)) for k, n in self.files[name.lower()])
