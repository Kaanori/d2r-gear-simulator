"""Class-aware comparison. The specialized Nova model stays separate."""
import combat
from collections import Counter
from simulator import num, properties, LEVEL
from boni import Bonuses
from view.lang import tr

CODES=('ama','sor','nec','pal','bar','dru','ass','war')
NAMES=('Amazon','Sorceress','Necromancer','Paladin','Barbarian','Druid','Assassin','Warlock')
FOCUS=('Lightning Fury','Fire Ball','Bone Spear','Blessed Hammer','Whirlwind','Hurricane','Lightning Sentry','Eldritch Blast')
WEAPON=('jav','sst','wnd','gsc','hax','clb','ktr','ssd')
SLOTS='head neck tors belt feet glov weapon shield ring ring'.split()
ATTACK=tr('Waffenangriff','Weapon attack')


def theory(m,kind):
    c=next(r for k,r in m.data.items() if k.startswith('charstats:') and r.get('class')==NAMES[kind])
    base=dict(str=156,dex=150 if kind==0 else 110,vit=num(c,'vit'),enr=50)
    base['vit']+=sum(num(c,k) for k in ('str','dex','vit','int'))+5*(LEVEL-1)+15-sum(base.values())
    hp=num(c,'vit')+num(c,'hpadd')+((LEVEL-1)*num(c,'lifeperlevel')+(base['vit']-num(c,'vit'))*num(c,'lifepervitality'))/4
    mana=num(c,'int')+((LEVEL-1)*num(c,'manaperlevel')+(base['enr']-num(c,'int'))*num(c,'manapermagic'))/4
    return dict(name=NAMES[kind],kind=kind,level=LEVEL,base=base,theory=True,items=[],
                attrs=dict(max_hp=hp,max_mana=mana),points=[0]*30)


def skill_level(m,s,key):
    p=m.profile
    n=p['hard'].get(key,0)+s['skill:'+key]
    if not n:
        return 0
    element=m.hero_rows[key].get('etype')
    extra=s[{'fire':'fireskill','ltng':'lightningskill','cold':'coldskill'}.get(element,'-')]
    return n+s['classskills']+s['allskills']+s['tab:'+str(m.pages[key])]+extra


def class_mods(m,r,prefix=''):
    out=Counter()
    for _,code,param,lo,hi in properties(r,prefix):
        v=lo if m.roll=='min' else hi or lo
        if not v.lstrip('-').isdigit():
            continue
        if code in combat.PET_STATS:
            out[code]+=int(v)
        elif code==m.hero_code:
            out['classskills']+=int(v)
        elif code=='skilltab' and param.isdigit() and int(param)//3==m.profile['kind']:
            out['tab:'+str(int(param)%3+1)]+=int(v)
        elif code=='skill' and param in m.hero_rows:
            out['skill:'+param]+=int(v)
        elif code=='skilltab' and param in ('3','4','5'):
            # Remove the Sorceress tab alias from elemental bonuses.
            out[('fireskill','lightningskill','coldskill')[int(param)-3]]-=int(v)
    return out


def decorate(m,item,bonus):
    slot,s,r,cost,steps,meta=item
    s=s.copy()
    if not meta['base']:
        return item
    if 'source' in r:
        for number,values in r['source']['mods']:
            if number in m.pet_stat_ids and values:
                s[m.pet_stat_ids[number]]+=values[-1]
            if number==107 and values and values[0] in m.skill_ids:
                s['skill:'+m.skill_ids[values[0]]]+=values[-1]
            if number==188 and len(values)>=3 and values[1]==m.profile['kind'] and values[0] in range(3):
                s['tab:'+str(values[0]+1)]+=values[-1]
                s[('fireskill','lightningskill','coldskill')[values[0]]]-=values[-1]
    else:
        prefix='t1' if '*rune name' in r else ''
        s.update(class_mods(m,r,prefix))
        for _,code,param,_,_ in properties(r,prefix):
            if code in ('hp/lvl','mana/lvl'):
                s[code]=m.profile['level']*int(param)//8
    raw=bonus.item(item)
    for k in combat.BONUSES+('extra-mag','pierce-mag'):
        if raw[k]:
            s[k]=raw[k]
    # The bonus catalog expands all-element affixes. Keep fire separate here.
    for k in ('extra-','pierce-'):
        if raw[k+'fire']:
            s[k+'fire']=raw[k+'fire']-s[k+'elem']
    if m.base[meta['base']][0]=='weapons':
        b=m.base[meta['base']][1]
        meta=dict(meta,hand=(b,raw,weapon_types(m,b)))
    return slot,s,r,cost,steps,meta


def weapon_types(m,b):
    found=set()
    todo=[b['type']]
    while todo:
        key=todo.pop()
        if key in found:
            continue
        found.add(key)
        r=m.data['itemtypes:'+key]
        todo.extend(r[k] for k in ('equiv1','equiv2') if k in r)
    return found


def setup(m,p,character):
    m.profile=p
    m.generic=bool(p and (p.get('theory') or p['kind']!=1 or not p['hard'].get('Nova')))
    m.hero_code=CODES[p['kind']] if p else 'sor'
    if not m.generic:
        return
    combat.load(m)
    m.hero_char=next(r for k,r in m.data.items() if k.startswith('charstats:') and r.get('class')==NAMES[p['kind']])
    m.hero_rows={r['skill']:r for k,r in m.data.items() if k.startswith('skills:') and r.get('charclass')==m.hero_code}
    m.pages={key:sk.page for key,sk in zip(character.keys,character.tree.skills)}
    m.skill_ids={num(r,'*id'):key for key,r in m.hero_rows.items()}
    m.attack=''
    m.army=False
    m.attack_label=ATTACK
    m.rank_only=False


def choose(w):
    m=w.model
    if not getattr(m,'generic',False):
        return
    key=w.attack.currentData() or ''
    m.attack=key
    r=m.hero_rows.get(key,{})
    m.rank_only=bool(key and not combat.skill_supported(key,r))
    if w.weights==getattr(w,'default_weights',{}):
        w.weights={}
    w.default_weights={key:100.0,'survive':True} if m.rank_only else {'dps':1.0,'survive':True}
    if not w.weights:
        w.weights=w.default_weights.copy()
    elif m.rank_only and w.weights.get('dps'):
        w.weights={k:v for k,v in w.weights.items() if k!='dps'}
        w.weights.setdefault(key,100.0)
    m.attack_label=w.attack.currentText()
    p=m.profile
    if p.get('theory'):
        hard={}
        def learn(name):
            if name in hard or name not in m.hero_rows:
                return
            hard[name]=1
            for k,v in m.hero_rows[name].items():
                if k.startswith('reqskill'):
                    learn(v)
        focus=key or FOCUS[p['kind']]
        learn(focus)
        if focus in hard:
            hard[focus]=min(num(m.hero_rows[focus],'maxlvl'),LEVEL+1-num(m.hero_rows[focus],'reqlevel'))
        p['hard']=hard
        p['points']=[hard.get(k,0) for k in w.character.keys]
        p['attrs']['newskills']=LEVEL+11-sum(p['points'])
    w.suggestions=None


def attacks(w):
    m=w.model
    box=w.attack
    box.blockSignals(True)
    box.clear()
    box.setVisible(m.generic)
    if m.generic:
        p=m.profile
        box.addItem(ATTACK,'')
        for k,sk in zip(w.character.keys,w.character.tree.skills):
            r=m.hero_rows[k]
            if not p.get('theory') and not p['hard'].get(k):
                continue
            box.addItem(sk.name if combat.skill_supported(k,r) else sk.name+tr(' · Stufe',' · Level'),k)
        if p.get('theory'):
            idx=box.findData(FOCUS[p['kind']])
        else:
            idx=max(range(box.count()),key=lambda i:p['hard'].get(box.itemData(i),0))
        box.setCurrentIndex(max(0,idx))
        choose(w)
    box.blockSignals(False)


def compare(m,s,build,targets,sheet):
    p=m.profile
    c=m.hero_char
    a=m.attributes(s,build)
    def pool(k,attr,scale):
        base,total=a[attr]
        return max(0,(p['attrs']['max_'+k]+s[k])*(1+s[k+'%']/100)+s[k+'/lvl']+(total-base)*num(c,scale)/4)
    hp=pool('hp','vit','lifepervitality')
    mana=pool('mana','enr','manapermagic')
    res=m.resistance(s,'ltng')
    loss=80*(1-res/100)
    time=min(10,hp/loss) if loss else 10
    result=combat.simulate(m,s,a,mana,time,targets,sheet)
    result.update(hp=round(hp,1),mana=round(mana,1),resthp=round(max(0,hp-10*loss),1),
                  fcr=s['fcr'],blitzres=res,sekunden=round(time,2),es=0,nova=0,orb=0)
    return result


def fits(w,i,uid,gear):
    it=w.items[uid]
    if uid.startswith('save:') and uid!=w.initial[i]:
        return False
    if i==7 and it[0]=='weapon':
        return combat.legal_hand(w.model,w.items[gear[6]]) and combat.legal_hand(w.model,it)
    return it[0]==SLOTS[i]


def two_handed(m,it):
    return bool(it[5]['base'] and num(m.base[it[5]['base']][1],'2handed') and not combat.legal_hand(m,it))


def blocks_offhand(m,weapon,offhand):
    if not two_handed(m,weapon):
        return False
    if m.hero_code=='war' and offhand[5]['base']:
        return m.base[offhand[5]['base']][1].get('type')!='grim'
    return True


def swap(w,gear,i,uid):
    result=gear.copy()
    result[i]=uid
    if i==6 and (blocks_offhand(w.model,w.items[uid],w.items[result[7]]) or
            (w.items[result[7]][5].get('hand') and not combat.legal_hand(w.model,w.items[uid]))):
        result[7]='empty:7'
    return result


def allowed(w,gear):
    m=w.model
    its=[w.items[k] for k in gear]
    if blocks_offhand(m,its[6],its[7]) and its[7][5]['base'] and gear[6:8]!=w.initial[6:8]:
        return False
    if its[8][2].get('carry1') and its[8][2].get('*id')==its[9][2].get('*id') and its[8][2].get('*id') is not None:
        return False
    base=m.profile['base']
    if its[7][5].get('hand') and gear[6:8]!=w.initial[6:8]:
        if not all(combat.legal_hand(m,it) for it in its[6:8]):
            return False
        if gear[6]==gear[7] and (gear[6].startswith('save:') or its[6][2].get('carry1')):
            return False
    for uid,it in zip(gear,its):
        if uid.startswith('save:'):
            continue
        if any(it[5][k]*(100+it[1]['ease'])//100>base[k] for k in ('str','dex')):
            return False
    return True


def search(w,obj):
    m=w.model
    target=(1,6)[w.target.currentIndex()]
    build=w.build.currentText()
    enriched={k:obj.enrich(it) for k,it in w.items.items()}
    def rate(gear):
        s=m.total([enriched[k] for k in gear],obj.extra)
        r=m.fight(s,build,target)
        return obj.score(s,build,r),r
    gear=w.gear.copy()
    old=best=rate(gear)
    if m.attack in combat.DUAL and not best[1]['usable']:
        # A pair must be evaluated together even when neither single swap works.
        for uid,it in w.items.items():
            if it[0]!='weapon' or uid.startswith('save:') or not combat.legal_hand(m,it):
                continue
            pair=gear.copy()
            pair[6:8]=[uid,uid]
            if allowed(w,pair):
                value=rate(pair)
                if value[1]['usable']:
                    gear,best=pair,value
                    break
    for _ in range(2):
        previous=gear
        for i in (6,7,0,1,2,3,4,5,8,9):
            start=gear
            for uid,it in w.items.items():
                if not fits(w,i,uid,start):
                    continue
                candidate=swap(w,start,i,uid)
                if candidate==gear or not allowed(w,candidate):
                    continue
                value=rate(candidate)
                if value[1]['usable'] and (not best[1]['usable'] or value[0]>best[0]):
                    gear,best=candidate,value
        if gear==previous:
            break
    return gear,old,best


def describe(m,r):
    if not r['usable']:
        if m.attack in combat.PETS:
            return tr('Keine aktiven Diener','No active pets')
        return tr('Benötigte Waffe oder Zweitwaffe fehlt','Required weapon or off-hand missing')
    prefix=tr('Schätzung','Estimate')+' · '+str(r['frames'])+tr(' Bilder',' frames')
    if m.attack in combat.PETS:
        prefix+=' · '+str(r['pets'])+' × '+str(r['pet_dps'])+' DPS'
    elif r['hand_dps']:
        prefix+=' · '+tr('Waffen ','Weapons ')+' + '.join(map(str,r['hand_dps']))+' DPS'
    elif r['pets']:
        prefix+=' · '+str(r['pets'])+tr(' Fallen',' traps')
    else:
        prefix+=' · '+str(r['events'])+tr(' Anwendungen',' uses')
    if m.army and r['army']:
        prefix+=tr(' · Armee',' · Army')
    return prefix+(' · '+tr('Teilmodell','Partial') if r['partial'] else '')


def details(m,now,after):
    lines=[m.attack_label]
    for title,r in ((tr('Angelegt','Equipped'),now),(tr('Vorschau','Preview'),after)):
        lines.append(title+' · '+str(r['dps'])+' DPS · '+describe(m,r))
        for name,count,frames,dps in r['army']:
            lines.append(f'{name} × {count} · {frames} '+tr('Bilder','frames')+f' · {dps} DPS')
        for hand,values in enumerate(r['hand_hits']):
            lines.append(tr('Haupthand','Main hand') if not hand else tr('Zweithand','Off-hand'))
            lines.append(str(values[0])+'–'+str(values[1])+tr(' physisch · ',' physical · ')+str(r['hand_dps'][hand])+' DPS')
    lines.append(tr('10 Sekunden · 25 Bilder/s · 80 eingehender Blitzschaden/s.','10 seconds · 25 frames/s · 80 incoming lightning damage/s.'))
    lines.append(tr('Diener sind bereits beschworen und in Reichweite. Ohne Laufwege, Auslöser und besondere KI-Angriffe.',
                    'Minions are already summoned and in range. Movement, triggers and special AI attacks excluded.'))
    lines.append(tr('DPS als Mittel über 10 s. Gruppen setzen passende Ziele in Reichweite voraus. Waffen-DPS enthält keine separaten Skill-Projektile.',
                    'DPS averaged over 10 s. Groups assume targets in range. Weapon DPS excludes separate skill projectiles.'))
    if after['partial']:
        lines.append(tr('Spezialeffekte, Trefferfolgen oder Animationen sind teilweise angenähert.','Special effects, hit sequences or animation timings are approximate.'))
    return '\n'.join(lines)
