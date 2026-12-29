#!/usr/bin/env python3
"""Offline-Vergleich für Diablo II Resurrected. Nur lesende Eingaben."""
import re
from collections import Counter, defaultdict
from functools import lru_cache

TABLES = 'armor weapons misc uniqueitems setitems sets runes gems magicprefix magicsuffix automagic qualityitems rareprefix raresuffix cubemain itemtypes properties skills charstats'.split()
SLOTS = 'head neck tors belt feet glov weapon shield ring ring'.split()
LEVEL = 90
BUILDS = {
    'NovaOrb': {'Ice Bolt':1,'Frost Nova':1,'Frozen Orb':20,'Cold Mastery':15},
    'NovaES': {'Charged Bolt':1,'Lightning':1,'Chain Lightning':1,'Energy Shield':15,'Telekinesis':20},
}
for build in BUILDS.values():
    for name in ['Static Field','Nova','Lightning Mastery']:
        build[name] = 20
    for name in ['Teleport','Warmth','Telekinesis']:
        build.setdefault(name,1)


def num(row,key):
    return int(row.get(key) or 0)


def load(path):
    catalog = {}
    for table in TABLES:
        for i,row in enumerate(path.rows(table),2):
            r = {k.lower():v.strip() for k,v in row.items() if k and v and v.strip()}
            if not r or r.get('index')=='Expansion':
                continue
            key = (r.get('*id') if table in ('uniqueitems','setitems') else
                   r.get('code') if table in ('armor','weapons','misc','gems','itemtypes') else None)
            uid = table+':'+(key or 'L'+str(i))
            if uid in catalog:
                raise ValueError(uid)
            catalog[uid] = r
    return catalog


def properties(r, prefix=''):
    for key,code in r.items():
        if not key.startswith(prefix):
            continue
        tail = key[len(prefix):]
        if tail.startswith('prop'):
            n = tail[4:]
            keys = ['par'+n,'min'+n,'max'+n]
        elif tail.startswith('code') and tail[4:5].isdigit():
            keys = [x+tail[4:] for x in ('param','min','max')]
        elif tail.endswith('code') and tail[:-4].isdigit():
            keys = [tail[:-4]+x for x in ('param','min','max')]
        else:
            continue
        yield key,code,*(r.get(prefix+x,'') for x in keys)


def stats(r,prefix='',roll='min',values=None):
    out = Counter()
    for key,c,p,a,b in properties(r,prefix):
        if c in ('hp/lvl','mana/lvl'):
            out[c] += LEVEL*int(p)//8
            continue
        if c.startswith('cast') and c in ('cast1','cast2','cast3'):
            c='fcr'
        if c=='skill':
            c=p
        if c=='skilltab':
            c={'3':'fireskill','4':'lightningskill','5':'coldskill'}.get(p,c)
        if c not in MODELED:
            continue
        lo,hi=int(a),int(b or a)
        if values is not None and lo!=hi:
            v=values[key]
            if type(v)!=int or not min(lo,hi)<=v<=max(lo,hi):
                raise ValueError(key)
        else:
            v=lo if roll=='min' else hi
        out[c]+=v
    return out


MODELED = set('levelreq lightningskill coldskill hp/lvl mana/lvl fcr allskills sor fireskill hp mana hp% mana% vit enr enr% all-stats regen-mana res-ltng res-all extra-ltng extra-cold extra-elem pierce-ltng pierce-cold pierce-elem ease'.split()) | {
    'Nova','Frozen Orb','Lightning Mastery','Cold Mastery','Energy Shield','Warmth'}


DISPLAY_STATS=set('str dex str% dex% res-fire res-cold res-pois res-fire-max res-cold-max res-pois-max'.split())
MODELED.update(DISPLAY_STATS | {'vit%','res-all-max','res-ltng-max'})


class Model:
    hero_code="sor"
    generic=False
    profile=None
    def __init__(self,path,roll='min'):
        self.game=path
        self.data=load(path)
        self.roll=roll
        self.base={}
        self.skills={}
        self.sizes=Counter()
        self.sets={}
        for uid,r in self.data.items():
            t=uid.split(':')[0]
            if t in ('armor','weapons','misc') and 'code' in r:
                self.base[r['code']]=(t,r)
            if t=='skills' and r.get('charclass')=='sor':
                self.skills[r['skill']]=r
            if t=='charstats' and r.get('class')=='Sorceress':
                self.char=r
            if t=='sets' and 'index' in r:
                self.sets[r['index']]=r
            if t=='setitems' and r.get('spawnable')=='1':
                self.sizes[r['set']]+=1
        self.builds={name:dict(build) for name,build in BUILDS.items()}
        self.classic=self.skills['Lightning Mastery'].get('passivecalc1')=='ln12'
        self.kaan=self.data.get('cubemain:L261',{}).get('input 2')=='oos' and self.data.get('cubemain:L683',{}).get('input 1')=='armo,exc,uni'
        if self.classic:
            self.builds['NovaOrb'].update({'Ice Blast':1,'Glacial Spike':1,'Blizzard':1,'Cold Mastery':12})
        for build in self.builds.values():
            if sum(build.values())>LEVEL-1+12:
                raise ValueError(build)
            for name,n in build.items():
                r=self.skills[name]
                if n>min(num(r,'maxlvl'),LEVEL-num(r,'reqlevel')+1) or any(
                    v not in build for k,v in r.items() if k.startswith('reqskill')):
                    raise ValueError(name)

    def item(self,entry):
        uid=entry['id']
        key,_,base=uid.partition('@')
        r=self.data[key]
        table=key.split(':')[0]
        if table in ('uniqueitems','setitems') and not base:
            if r.get('spawnable')!='1' or num(r,'disabled'):
                raise ValueError(uid)
            base=r.get('item') or r['code']
        elif table=='runes' and r.get('complete')=='1' and base:
            pass
        elif table in ('armor','weapons','misc') and not base:
            base=r['code']
        else:
            raise ValueError(uid)
        kind,b=self.base[base]
        typ=self.data['itemtypes:'+b['type']]
        types=set()
        todo=[b['type']]
        while todo:
            code=todo.pop()
            if code in types:
                continue
            types.add(code)
            tr=self.data['itemtypes:'+code]
            if tr.get('class',self.hero_code)!=self.hero_code:
                raise ValueError(uid)
            todo.extend(tr[k] for k in ('equiv1','equiv2') if k in tr)
        slot='weapon' if kind=='weapons' else 'shield' if 'shld' in types else typ.get('bodyloc1')
        if slot=='rrin':
            slot='ring'
        if table=='runes' and (num(r,'disallowcraftinginnonladder') or b.get('spawnable')!='1'):
            raise ValueError(uid)
        if table in ('armor','weapons','misc') and b.get('spawnable')!='1':
            raise ValueError(uid)
        if slot not in SLOTS or (num(b,'2handed') and not self.generic) or typ.get('body')!='1':
            raise ValueError(uid)
        values=entry.get('rolls')
        s=stats(r,'t1' if table=='runes' else '',self.roll,values)
        costs=Counter()
        steps=[]
        quality={'uniqueitems':'uni','setitems':'set'}.get(table,'nor')
        def recipe(line):
            if not self.kaan:
                raise ValueError('Kaan5x-Rezept nicht verfügbar')
            x=self.data['cubemain:L'+str(line)]
            if x.get('enabled')!='1':
                raise ValueError(line)
            inputs=[x['input '+str(i)] for i in range(2,num(x,'numinputs')+1)]
            costs.update(inputs)
            steps.append([line,x['description'],inputs])
            return x

        penalty=0
        for line in entry.get('upgrade',[]):
            if line not in (680,681,682,683,686,687,688,689):
                raise ValueError(line)
            x=recipe(line)
            group,tier,q=x['input 1'].split(',')
            if group not in types or q!=quality or base!=b[{'bas':'normcode','exc':'ubercode'}[tier]]:
                raise ValueError(uid)
            elite=x['output']=='useitem,mod,eli'
            target=b['ultracode' if elite else 'ubercode']
            if target==base:
                raise ValueError(uid)
            penalty+=7 if elite else 5
            steps[-1].extend([base,target])
            base=target
            b=self.base[base][1]
            if b['type']!=typ['code']:
                raise ValueError(uid)
        if entry.get('corrupt100'):
            if base!='amu' or quality not in ('uni','set'):
                raise ValueError(uid)
            dummy=recipe(5 if quality=='uni' else 4)
            costs.subtract([dummy['output b']])
            success=recipe(104)
            s[success['mod 1']]+=num(success,'mod 1 min')
        req=max(num(b,'levelreq'),num(r,'lvl req'))+penalty
        ilvl=entry.get('ilvl',99)
        if not 1<=ilvl<=99:
            raise ValueError(uid)
        tier=1 if ilvl<=num(typ,'maxsocketslevelthreshold1') else 2 if ilvl<=num(typ,'maxsocketslevelthreshold2') else 3
        cap=min(num(b,'gemsockets'),num(typ,'maxsockets'+str(tier)))
        sockets=entry.get('sockets',[])
        count=entry.get('holes',len(sockets))
        if table=='runes':
            if not any(v in types for k,v in r.items() if k.startswith('itype')) or any(
                    v in types for k,v in r.items() if k.startswith('etype')):
                raise ValueError(uid)
            sequence=[r[k] for k in ('rune'+str(i) for i in range(1,7)) if k in r]
            if len(sequence)<2 or sockets and sockets!=sequence or entry.get('holes',len(sequence))!=len(sequence):
                raise ValueError(uid)
            sockets=sequence
            count=len(sequence)
        if entry.get('infuse'):
            src=entry['infuse']
            line={'weapon':472,'head':473,'tors':474,'shield':475}[slot]
            x=recipe(line)
            if quality!='nor' or self.base[src][1].get('ultracode')!=base or x['input 1'] not in types or ilvl!=99 or count!=min(cap,int(x['output'].split('sock=')[1])) or not cap or entry.get('orb'):
                raise ValueError(uid)
            costs[src]+=1
            steps[-1].extend([src,base,cap])
        if entry.get('orb'):
            x=recipe(262 if kind=='weapons' else 261)
            cap=min(cap,num(x,'mod 1 max'))
            if not 1<=count<=cap:
                raise ValueError(uid)
            steps[-1].append({'min':1,'max':cap,'angenommen':count})
        elif quality!='nor' and count:
            cap=min(cap,1)
        if count and any(v=='sock' for v in r.values()) or not len(sockets)<=count<=cap:
            raise ValueError(uid)
        for gem in sockets:
            req=max(req,num(self.base[gem][1],'levelreq'))
            prefix=['weaponmod','helmmod','shieldmod'][num(b,'gemapplytype')]
            s.update(stats(self.data['gems:'+gem],prefix,self.roll))
        if sockets:
            steps.append([base,count,sockets,r.get('*rune name')])
            costs.update(sockets)
        if table=='runes' and not entry.get('infuse'):
            costs[base]+=1
        if entry.get('instance'):
            costs['#'+entry['instance']]+=1
        req+=s['levelreq']
        limits=self.profile['base'] if self.generic else {'str':156,'dex':80}
        if req>(self.profile['level'] if self.generic else LEVEL) or any(
                num(b,'req'+k)*(100+s['ease'])//100>limits[k] for k in ('str','dex')):
            raise ValueError(uid)
        return slot,s,r,costs,steps,dict(base=base,level=req,str=num(b,"reqstr"),dex=num(b,"reqdex"),ac=[b.get("minac"),b.get("maxac")])

    def set_rows(self,items):
        parts=defaultdict(dict)
        for _,bonuses,r,*_ in items:
            if 'set' in r:
                parts[r['set']][r['*id']]=r
        for name,pieces in parts.items():
            n=len(pieces)
            for r in pieces.values():
                if r.get('add func')=='2':
                    for i in range(1,n):
                        yield {k:v for k,v in r.items() if k[1:-1].endswith(str(i))},'a'
            r=self.sets[name]
            for i in range(2,n+1):
                yield {k:v for k,v in r.items() if k[:-1].endswith(str(i))},'p'
            if n==self.sizes[name]:
                yield r,'f'

    def total(self,items,extra=None):
        s=Counter()
        for item in items:
            s.update(item[1])
        if self.generic:
            from combat import capture_hands
            capture_hands(self,s,items)
        for row,prefix in self.set_rows(items):
            s.update(stats(row,prefix,self.roll))
            if self.generic:
                from heroes import class_mods
                s.update(class_mods(self,row,prefix))
            if extra:
                s.update(extra(row,prefix))
        return s

    @lru_cache(maxsize=512)
    def spell(self,name,lvl):
        r=self.skills[name]
        def damage(key):
            value=num(r,key)
            for i,(start,end) in enumerate(zip((1,8,16,22,28),(8,16,22,28,999)),1):
                value+=max(0,min(lvl,end)-start)*num(r,key+'lev'+str(i))
            return value*2**(num(r,'hitshift')-8)
        return (damage('emin'),damage('emax'),
                (num(r,'mana')+(lvl-1)*num(r,'lvlmana'))*2**(num(r,'manashift')-8))

    def attributes(self,s,build):
        energy=105 if build=='NovaOrb' else 250
        vitality=80+5*(LEVEL-1)+15-156-80-energy
        base=self.profile['base'] if self.profile else dict(str=156,dex=80,vit=vitality,enr=energy)
        return {k:(v,v+s[k]+s['all-stats']+v*s[k+'%']/100) for k,v in base.items()}

    def resistance(self,s,element):
        k='res-'+element
        return max(-100,min(95,75+s['res-all-max']+s[k+'-max'],-70+s['res-all']+s[k]))

    def fight(self,s,build,targets,sheet=None):
        if self.generic:
            from heroes import compare
            return compare(self,s,build,targets,sheet)
        h=self.profile['hard'] if self.profile else self.builds[build]
        bonus=s['allskills']+s['sor']
        def lvl(name):
            tree='coldskill' if name in ('Frozen Orb','Cold Mastery') else 'lightningskill'
            return h.get(name,0)+bonus+s[name]+(0 if name=='Warmth' else s[tree])
        def hit(name,element,mastery,synergy,hits):
            r=self.skills[mastery]
            p=[num(r,'param'+str(i)) for i in range(1,7)]
            hard=h.get(mastery,0)
            soft=lvl(mastery)-hard if hard or s[mastery] else 0
            extra=s['extra-'+element]+s['extra-elem']
            pierce=s['pierce-'+element]+s['pierce-elem']
            if self.classic:
                value=p[0]+(hard+soft-1)*p[1] if hard+soft else 0
                if element=='cold':
                    pierce+=value
                else:
                    extra+=value
            else:
                extra+=hard*p[0]+min(soft*p[1],p[2])
                pierce+=hard*p[3]+min(soft//p[4],p[5])
            lo,hi,cost=self.spell(name,lvl(name))
            factor=1+synergy*num(self.skills[name],'param8')/100
            if sheet is not None:
                sheet[name]=tuple(int(d*factor*(1+extra/100)) for d in (lo,hi))
            dmg=(lo+hi)/2*factor
            return dmg*(1+extra/100)*min(2,(50+pierce)/100)*hits,cost
        nova,ncost=hit('Nova','ltng','Lightning Mastery',h.get('Static Field',0)+(0 if self.classic else h.get('Thunder Storm',0)),targets) if h.get('Nova') else (0,float('inf'))
        orb=ocost=0
        absorb=ratio=0
        if 'Frozen Orb' in h:
            orb,ocost=hit('Frozen Orb','cold','Cold Mastery',h.get('Ice Bolt',0)+(0 if self.classic else h.get('Frost Nova',0)),5 if targets==1 else 10)
        if h.get('Energy Shield'):
            es=self.skills['Energy Shield']
            absorb=min(num(es,'param4') or 95,self.spell('Energy Shield',lvl('Energy Shield'))[0])/100
            ratio=(num(es,'param5')-h.get('Telekinesis',0))/16
        c=self.char
        attributes=self.attributes(s,build)
        energy,total_energy=attributes['enr']
        vitality,total_vitality=attributes['vit']
        hp_scale=num(c,'lifepervitality')/4
        mana_scale=num(c,'manapermagic')/4
        hp0=num(c,'vit')+num(c,'hpadd')+(LEVEL-1)*num(c,'lifeperlevel')/4
        hp=(hp0+(vitality-10)*hp_scale+s['hp'])*(1+s['hp%']/100)+s['hp/lvl']+(total_vitality-vitality)*hp_scale
        mana0=35+(LEVEL-1)*num(c,'manaperlevel')/4
        mana=(mana0+(energy-35)*mana_scale+s['mana'])*(1+s['mana%']/100)+s['mana/lvl']
        mana+=mana_scale*(total_energy-energy)
        if self.profile:
            a=self.profile['attrs']
            hp=(a['max_hp']+s['hp'])*(1+s['hp%']/100)+s['hp/lvl']+(total_vitality-vitality)*hp_scale
            mana=(a['max_mana']+s['mana'])*(1+s['mana%']/100)+s['mana/lvl']+(total_energy-energy)*2.5
        warmth=lvl('Warmth')+s['fireskill'] if h.get('Warmth') or s['Warmth'] else 0
        warm=self.skills['Warmth']
        recovery=num(warm,'param1')+(warmth-1)*num(warm,'param2') if warmth else 0
        regen=mana/num(c,'manaregen')*(1+(s['regen-mana']+recovery)/100)
        res=self.resistance(s,'ltng')
        frames=13-sum(s['fcr']>=v for v in (9,20,37,63,105,200))
        life,pool=hp,mana
        dealt=ready=t=nc=oc=0
        while t<250 and life>0:
            dt=min(frames,250-t)
            if dt==frames and orb>nova and t>=ready and pool>=ocost:
                dealt+=orb
                pool-=ocost
                ready=t+num(self.skills['Frozen Orb'],'localdelay')
                oc+=1
            elif dt==frames and pool>=ncost:
                dealt+=nova
                pool-=ncost
                nc+=1
            raw=dt*80/25
            blocked=min(raw*absorb,pool/ratio) if ratio else 0
            life-=(raw-blocked)*(1-res/100)
            pool=min(mana,pool-blocked*ratio+dt*regen/25)
            t+=dt
        return dict(dps=round(dealt/10,2),fcr=s['fcr'],frames=frames,mana=round(mana,1),
                    restmana=round(pool,1),hp=round(hp,1),resthp=round(max(0,life),1),
                    sekunden=t/25,blitzres=res,nova=nc,orb=oc,es=round(absorb*100))


def convert(m,budget,lines):
    bag=Counter(budget)
    if any(type(v)!=int or v<0 or k.startswith('#') for k,v in bag.items()):
        raise ValueError('Budget')
    steps=[]
    for line in lines:
        r=m.data['cubemain:L'+str(line)]
        match=re.fullmatch(r'(r[0-9]{2})(?:,qty=(\d+))?',r.get('input 1',''))
        if not (match and r.get('enabled')=='1' and 'op' not in r and
                re.fullmatch('r[0-9]{2}',r.get('output','')) and
                r['description'].startswith(('RUNE UPGRADE','RUNE DOWNGRADE'))):
            raise ValueError(line)
        code,n=match.groups()
        need=Counter({code:int(n or 1)})
        if 'input 2' in r:
            book=r['input 2']
            if r.get('output b','').split(',')[0]!=book:
                raise ValueError(line)
            need[book]+=1
        if sum(need.values())!=num(r,'numinputs') or not need<=bag:
            raise ValueError(line)
        bag[code]-=need[code]
        bag[r['output']]+=1
        steps.append([line,dict(need),r['output'],r.get('output b')])
    return bag,steps


def omissions(m,entries):
    missing=set()
    for e in entries:
        item=m.item(e)
        r=item[2]
        sources=[(r,'t1' if '*rune name' in r else ''),(r,'a')]
        if 'set' in r:
            sources.extend((m.sets[r['set']],prefix) for prefix in ('p','f'))
            if r.get('add func') not in (None,'2'):
                missing.add('add func '+r['add func'])
        gems=e.get('sockets',[])
        if '*rune name' in r:
            gems=[r['rune'+str(i)] for i in range(1,7) if 'rune'+str(i) in r]
        prefix=['weaponmod','helmmod','shieldmod'][num(m.base[item[5]['base']][1],'gemapplytype')]
        sources.extend((m.data['gems:'+gem],prefix) for gem in gems)
        for row,prefix in sources:
            for _,code,param,_,_ in properties(row,prefix):
                if code=='skill':
                    code=param
                if code=='skilltab' and param in ('3','4','5'):
                    continue
                if code not in MODELED and code not in ('cast1','cast2','cast3'):
                    missing.add(code)
    return sorted(missing)
