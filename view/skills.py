"""The skill trees from the game's tables, and the points she has put into them from her save. The save is only ever read. No Qt here."""
from dataclasses import dataclass
import re

from .lang import tr

CLASSES = ('ama', 'sor', 'nec', 'pal', 'bar', 'dru', 'ass', 'war')  # In the order of the save.
SHORT = ('Am', 'So', 'Ne', 'Pa', 'Ba', 'Dr', 'As', 'Wa')
FOLDERS = ('amazon', 'sorceress', 'necromancer', 'paladin', 'barbarian', 'druid', 'assassin', 'warlock')
KINDS = (tr('Amazone', 'Amazon'), tr('Zauberin', 'Sorceress'), 'Necromancer', 'Paladin', tr('Barbar', 'Barbarian'), tr('Druide', 'Druid'), tr('Assassine', 'Assassin'), 'Warlock')


@dataclass(frozen=True)
class Skill:
    name: str
    text: str
    page: int
    row: int
    column: int
    icon: int
    level: int  # Of the character, for the first point.
    most: int
    needs: tuple = ()  # Names of the skills before it.
    number: int = -1  # The game's own, from the table.


@dataclass(frozen=True)
class Tree:
    kind: int
    tabs: tuple  # The names of the three pages: 1, 2, 3.
    skills: tuple  # The 30, in the order of the save.

    @property
    def sheet(self):
        return f'spells/{FOLDERS[self.kind]}/{SHORT[self.kind].lower()}skillicon'

    @property
    def ground(self):
        return f'spells/skill_trees/{SHORT[self.kind].lower()}skilltree'


@dataclass(frozen=True)
class Points:
    kind: int
    level: int
    spent: tuple


def _words(text):
    return re.sub(r'\s*-?\n\s*', ' ', re.sub(r'ÿc.', '', text)).strip()


def read_tree(kind, skills, descriptions, strings, one_line=_words):
    """skills, descriptions: rows of the tables; strings: key -> text. None when they do not hold 30 skills with a place each."""
    said = {k.lower(): v for k, v in strings.items()}
    about = {d.get('skilldesc', '').lower(): d for d in descriptions}
    mine = [s for s in skills if s.get('charclass') == CLASSES[kind]]
    numbers = {s['skill']: n for n, s in enumerate(skills)}
    named = lambda s: one_line(said.get(about.get(s.get('skilldesc', '').lower(), {}).get('str name', '').lower(), '')) or s['skill']
    names = {s['skill'].lower(): named(s) for s in mine}
    found = []
    for s in mine:
        d = about.get(s.get('skilldesc', '').lower(), {})
        where = [d.get(k, '') for k in ('SkillPage', 'SkillRow', 'SkillColumn', 'IconCel')]
        if not all(w.isdigit() for w in where) or not (1 <= int(where[0]) <= 3 and 1 <= int(where[1]) <= 6 and 1 <= int(where[2]) <= 3):
            return None
        number = lambda k: int(s[k]) if s.get(k, '').isdigit() else 0
        text = re.sub(r'ÿc.', '', said.get(d.get('str long', '').lower(), '')).strip()
        found.append(Skill(names[s['skill'].lower()], text, *map(int, where), number('reqlevel'), number('maxlvl'),
                           tuple(names[n.lower()] for k in ('reqskill1', 'reqskill2', 'reqskill3') if (n := s.get(k)) and n.lower() in names), numbers[s['skill']]))
    if len(found) != 30:
        return None
    # (The names of the pages are counted from the other end, but not for the Warlock.)
    tabs = tuple(re.sub(r'-\s*\n\s*', '', strings.get(f'SkillCategory{SHORT[kind]}{p if kind == 7 else 4 - p}', '')).strip() or tr(f'Seite {p}', f'Page {p}') for p in (1, 2, 3))
    return Tree(kind, tabs, tuple(found))
