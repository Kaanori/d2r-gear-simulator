from dataclasses import dataclass

@dataclass(frozen=True)
class Kind:
    name: str
    width: int
    height: int
    quest: bool  # A quest or event item, the cube, or a tome.
    shelf: str = ''  # Which of the three tables: weapon, armor, misc.
    code: str = ''
    locs: tuple = ()  # Where it is worn, in the game's words: 'rarm', 'larm'.
    tier: str = 'normal'  # normal, uber, ultra: exceptional and elite ones may look different.


@dataclass(frozen=True)
class Tables:
    kinds: dict
    grids: dict  # 'bag', 'stash', 'cube' -> (columns, rows)

GRIDS = {'bag': (13, 10), 'stash': (16, 13), 'cube': (12, 8)}
GRID_ROWS = {'bag': 'Amazon', 'stash': 'Big Bank Page 1', 'cube': 'Transmogrify Box Page 1'}


def table_rows(source):
    return source[0].rows(source[1].removesuffix('.txt'))


def read_tables(folder):
    """The kinds of things by the number the game gives them (weapons, armour, the rest, in one row), or None."""
    kinds, n = {}, 0
    locs = {d.get('Code'): tuple(dict.fromkeys(x for x in (d.get('BodyLoc1'), d.get('BodyLoc2')) if x)) for d in table_rows((folder,'itemtypes.txt')) if d.get('Body') == '1'}
    for file in ('weapons.txt', 'armor.txt', 'misc.txt'):
        before = n
        for d in table_rows((folder,file)):
            if d.get('name')=='Expansion': continue
            w, h = d.get('invwidth', ''), d.get('invheight', '')
            if w.isdigit() and h.isdigit() and 1 <= int(w) <= 4 and 1 <= int(h) <= 6:
                kinds[n] = Kind(d.get('name', ''), int(w), int(h), d.get('type') in ('ques', 'book') or d.get('quest', '') not in ('', '0'),
                                {'weapons.txt': 'weapon', 'armor.txt': 'armor'}.get(file, 'misc'), code := d.get('code', ''), locs.get(d.get('type'), ()),
                                next((t for t in ('uber', 'ultra') if code and code == d.get(f'{t}code')), 'normal'))
            n += 1
        if n == before:
            return None  # (Without one of them all the numbers after it are wrong.)
    grids, rows = dict(GRIDS), {d.get('class'): d for d in table_rows((folder,'inventory.txt'))}
    for key, name in GRID_ROWS.items():
        size = [rows.get(name, {}).get(k, '') for k in ('gridX', 'gridY')]
        if all(s.isdigit() and 0 < int(s) <= 40 for s in size):
            grids[key] = int(size[0]), int(size[1])
    return Tables(kinds, grids)
