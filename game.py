"""Read local D2R resources, with an optional loose mod overlay."""
from view.lang import tr
import csv
import io
from pathlib import Path
from view.archive import Archive


class Game:
    def __init__(self,game,mod=None):
        self.root=Path(game).expanduser().resolve()
        self.archive=Archive(self.root/'data') if (self.root/'data/.build.config').is_file() else None
        self.mod=None
        if mod:
            path=Path(mod).expanduser().resolve()
            candidates=[path,path/(path.name+'.mpq'),path.parent.parent.parent]
            self.mod=next((x for x in candidates if (x/'data/global/excel').is_dir()),None)
            if not self.mod:
                raise ValueError(tr('Mod-Ordner mit data/global/excel auswählen.','Choose a mod folder containing data/global/excel.'))
        if not self.archive and not (self.root/'data/global/excel/skills.txt').is_file() and not self.mod:
            raise ValueError(tr('Kein statisches data-Archiv oder data/global/excel gefunden.','No static game archive or data/global/excel folder found.'))
        self.name=self.mod.stem if self.mod else ('Vanilla' if self.archive else tr('Lokale Tabellen','Local tables'))

    def read(self,name):
        if self.mod:
            file=(self.mod/name).resolve()
            if file.is_relative_to(self.mod) and file.is_file():
                return file.read_bytes()
        if not self.archive:
            for candidate in (name,name.replace('/strings/','/strings-legacy/')):
                file=(self.root/candidate).resolve()
                if file.is_relative_to(self.root) and file.is_file():
                    return file.read_bytes()
            raise KeyError(name)
        if name.startswith('data/local/lng/strings/') and name not in self.archive.files:
            name=name.replace('/strings/', '/strings-legacy/')
        return self.archive.read(name)

    def text(self,name):
        data=self.read('data/global/excel/'+name+'.txt')
        try:
            return data.decode('utf-8-sig')
        except UnicodeDecodeError:
            return data.decode('latin1')

    def rows(self,name):
        return csv.DictReader(io.StringIO(self.text(name)),delimiter='\t')

    def save_tables(self):
        names='charstats skilldesc skills raresuffix rareprefix magicprefix magicsuffix properties itemstatcost runes setitems uniqueitems itemtypes armor weapons misc gems'
        tables={name+'.txt':self.text(name) for name in names.split()}
        for name in ('item-gems','item-modifiers','item-nameaffixes','item-names','item-runes','skills'):
            try:
                tables[name+'.json']=self.read('data/local/lng/strings/'+name+'.json').decode('utf-8-sig')
            except KeyError:
                tables[name+'.json']='[]'
        return tables
