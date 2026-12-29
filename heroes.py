"""Class-aware comparison. The specialized Nova model stays separate."""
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
        if code==m.hero_code:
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
    for k in ('dmg%','dmg-min','dmg-max','dmg-fire','dmg-cold','dmg-ltng','dmg-mag','extra-fire','extra-mag','pierce-fire','pierce-mag'):
        if raw[k]:
            s[k]=raw[k]
    if slot=='weapon':
        b=m.base[meta['base']][1]
        prefix='2hand' if num(b,'2handed') else ''
        for key in ('mindam','maxdam'):
            s[key]=num(b,prefix+key)
        for key in ('strbonus','dexbonus'):
            s[key]=num(b,key)
        for code in weapon_types(m,b):
            s['type:'+code]=1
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
    m.hero_char=next(r for k,r in m.data.items() if k.startswith('charstats:') and r.get('class')==NAMES[p['kind']])
    m.hero_rows={r['skill']:r for k,r in m.data.items() if k.startswith('skills:') and r.get('charclass')==m.hero_code}
    m.pages={key:sk.page for key,sk in zip(character.keys,character.tree.skills)}
    m.skill_ids={num(r,'*id'):key for key,r in m.hero_rows.items()}
    m.attack=''
    m.attack_label=ATTACK
    m.rank_only=False


def choose(w):
    m=w.model
    if not getattr(m,'generic',False):
        return
    key=w.attack.currentData() or ''
    m.attack=key
    r=m.hero_rows.get(key,{})
    m.rank_only=bool(key and not direct(key,r))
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


def direct(key,row):
    return key in ('Whirlwind','Bash') or (row.get('etype') in ('fire','cold','ltng','mag')
           and num(row,'emax')>0 and not key.startswith(('Summon ','FireGolem')))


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
            box.addItem(sk.name if direct(k,r) else sk.name+tr(' · Stufe',' · Level'),k)
        if p.get('theory'):
            idx=box.findData(FOCUS[p['kind']])
        else:
            idx=max(range(box.count()),key=lambda i:p['hard'].get(box.itemData(i),0))
        box.setCurrentIndex(max(0,idx))
        choose(w)
    box.blockSignals(False)


def tier(r,key,n):
    value=num(r,key)
    for i,(start,end) in enumerate(zip((1,8,16,22,28),(8,16,22,28,999)),1):
        value+=max(0,min(n,end)-start)*num(r,key+'lev'+str(i))
    return value*2**(num(r,'hitshift')-8)


def compare(m,s,build,targets,sheet):
    p=m.profile
    c=m.hero_char
    a=m.attributes(s,build)
    def pool(k,attr,scale):
        base,total=a[attr]
        return max(0,(p['attrs']['max_'+k]+s[k])*(1+s[k+'%']/100)+s[k+'/lvl']+(total-base)*num(c,scale)/4)
    hp=pool('hp','vit','lifepervitality')
    mana=pool('mana','enr','manapermagic')
    key=m.attack
    r=m.hero_rows.get(key,{})
    n=skill_level(m,s,key) if key else 0
    permitted=[v for k,v in r.items() if k.startswith('itypea') and v!='none']
    usable=not permitted or any(s['type:'+v] for v in permitted)
    cost=max(0,(num(r,'mana')+max(0,n-1)*num(r,'lvlmana'))*2**(num(r,'manashift')-8))
    if m.rank_only:
        hits=[0,0]
        pierce=0
        cost=0
        usable=True
    elif not key or key in ('Bash','Whirlwind'):
        ed=(num(r,'param1')+(n-1)*num(r,'param2')) if n else 0
        multiplier=(1+s['dmg%']/100)*(1+ed/100+(s['strbonus']*a['str'][1]+s['dexbonus']*a['dex'][1])/10000)
        added=sum(s['dmg-'+t] for t in ('fire','cold','ltng','mag'))
        hits=[max(0,s[t+'dam']*multiplier+s['dmg-'+t]+added) for t in ('min','max')]
        pierce=0
        if key!='Whirlwind':
            targets=1
    else:
        element=r['etype']
        extra=s['extra-'+element]+(s['extra-elem'] if element!='mag' else 0)
        pierce=s['pierce-'+element]+(s['pierce-elem'] if element!='mag' else 0)
        hits=[tier(r,t,n)*(1+extra/100) for t in ('emin','emax')]
    if not usable or (key and not n):
        hits=[0,0]
    if sheet is not None and not m.rank_only:
        sheet[m.attack_label]=tuple(round(v) for v in hits)
    res=m.resistance(s,'ltng')
    loss=80*(1-res/100)
    time=min(10,hp/loss) if loss else 10
    left=mana
    count=0
    # Fixed one event per second to compare unlike attacks without inventing breakpoints.
    for _ in range(int(time)):
        if usable and left>=cost and max(hits)>0:
            left-=cost
            count+=1
        left=min(mana,left+mana/max(1,num(c,'manaregen'))*(1+s['regen-mana']/100))
    dealt=sum(hits)/2*min(2,max(0,(50+pierce)/100))*targets*count
    return dict(dps=round(dealt/10,2),hp=round(hp,1),mana=round(mana,1),resthp=round(max(0,hp-10*loss),1),
                restmana=round(left,1),fcr=s['fcr'],frames=25,blitzres=res,sekunden=round(time,2),
                es=0,nova=0,orb=0,events=count,rank=n,usable=usable)


def two_handed(m,it):
    return bool(it[5]['base'] and num(m.base[it[5]['base']][1],'2handed'))


def swap(w,gear,i,uid):
    result=gear.copy()
    result[i]=uid
    if i==6 and two_handed(w.model,w.items[uid]):
        result[7]='empty:7'
    return result


def allowed(w,gear):
    m=w.model
    its=[w.items[k] for k in gear]
    if two_handed(m,its[6]) and its[7][5]['base'] and gear[6:8]!=w.initial[6:8]:
        return False
    if its[8][2].get('carry1') and its[8][2].get('*id')==its[9][2].get('*id') and its[8][2].get('*id') is not None:
        return False
    base=m.profile['base']
    if its[7][5]['base'] and m.base[its[7][5]['base']][0]=='weapons' and gear[6:8]!=w.initial[6:8]:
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
    for _ in range(2):
        previous=gear
        for i in (6,7,0,1,2,3,4,5,8,9):
            start=gear
            for uid,it in w.items.items():
                if it[0]!=SLOTS[i] or (uid.startswith('save:') and uid!=w.initial[i]):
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
