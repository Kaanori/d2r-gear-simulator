"""Liest eine ausgewählte lokale Kopie über das optionale d2s-Paket."""
from view.lang import tr, GERMAN
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
import base64
import shutil

SLOT_IDS=(1,2,3,8,9,10,4,5,6,7)
STAT={0:'str',1:'enr',2:'dex',3:'vit',7:'hp',9:'mana',27:'regen-mana',39:'res-fire',
      40:'res-fire-max',41:'res-ltng',42:'res-ltng-max',43:'res-cold',44:'res-cold-max',
      45:'res-pois',46:'res-pois-max',76:'hp%',77:'mana%',105:'fcr',127:'allskills',
      330:'extra-ltng',331:'extra-cold',334:'pierce-ltng',335:'pierce-cold'}


def read(path,game):
    path=Path(path)
    if path.suffix.lower()!='.d2s' or not path.is_file() or path.stat().st_size>4_000_000:
        raise ValueError(tr('Eine .d2s-Kopie bis 4 MB auswählen.','Choose a .d2s copy up to 4 MB.'))
    node=shutil.which('node')
    if not node or not Path(__file__).with_name('node_modules').joinpath('@d2runewizard','d2s').is_dir():
        raise ValueError(tr('Für Spielstände Node.js installieren und im Projekt npm ci --ignore-scripts ausführen.','Install Node.js and run npm ci --ignore-scripts in the project folder to load saves.'))
    request=dict(german=GERMAN,save=base64.b64encode(path.read_bytes()).decode(),tables=game.save_tables())
    run=subprocess.run([node,str(Path(__file__).with_name('lesen.cjs'))],
                       input=json.dumps(request).encode(),capture_output=True,timeout=20)
    if run.returncode:
        raise ValueError(run.stderr.decode(errors='replace')[:240])
    p=json.loads(run.stdout)
    if len(p['points'])!=30 or p['kind'] not in range(8) or not 1<=p['level']<=99:
        raise ValueError(tr('Unbekannte Klasse oder Fertigkeiten.','Unknown class or skills.'))
    a=p['attrs']
    p['base']={k:a[v] for k,v in zip(('str','dex','vit','enr'),('strength','dexterity','vitality','energy'))}
    return p


def equipment(p,model,positions):
    lookup={int(r['*id']):name for name,r in model.skills.items()}
    parts={i['slot']:i for i in p['items']}
    result={}
    for index,slot in enumerate(SLOT_IDS):
        obj=parts.get(slot)
        uid='save:'+str(index)
        s=Counter()
        if obj is None:
            result[uid]=(positions[index],s,{'name':tr('Leer','Empty')},Counter(),[],dict(base='',level=0,str=0,dex=0))
            continue
        base=obj['base']
        b=model.base[base][1]
        r={}
        for field,table in [('set','setitems'),('unique','uniqueitems')]:
            if field in obj:
                source=model.data.get(table+':'+str(obj[field]),{})
                if source.get('item',source.get('code'))==base:
                    r=dict(source)
        name=obj['name'] or b['name']
        if obj['word']:
            for key,word in model.data.items():
                if key.startswith('runes:') and [word.get('rune'+str(i)) for i in range(1,7) if word.get('rune'+str(i))]==obj['sockets']:
                    name=word.get('*rune name',name)
                    break
        r.update(index=name,source=obj,lines=[re.sub('ÿc.','',x).replace(';',',') for x in obj['lines']])
        for number,values in obj['mods']:
            if not values:
                continue
            value=values[-1]
            if number in STAT:
                s[STAT[number]]+=value
            elif number==83 and values[0]==p['kind']:
                s['classskills']+=value
                if p['kind']==1:
                    s['sor']+=value
            elif number==107 and values[0] in lookup and p['kind']==1:
                s[lookup[values[0]]]+=value
            elif number==188 and values[1]==p['kind'] and values[0] in range(3):
                s[('fireskill','lightningskill','coldskill')[values[0]]]+=value
            elif number==126 and values[0] in (1,2,4):
                s[{1:'fireskill',2:'lightningskill',4:'coldskill'}[values[0]]]+=value
            elif number in (216,217):
                s['hp/lvl' if number==216 else 'mana/lvl']+=p['level']*value//8
        meta=dict(base=base,level=int(b.get('levelreq',0)),str=int(b.get('reqstr',0)),dex=int(b.get('reqdex',0)))
        result[uid]=(positions[index],s,r,Counter(),[],meta)
    return result
