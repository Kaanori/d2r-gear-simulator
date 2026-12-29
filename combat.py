"""Frame-based estimates for the free skill selector, from local tables only."""
from collections import Counter
import ast
import csv
from functools import lru_cache
import math
import re
import struct
from simulator import num

FCR=((19,(7,14,22,32,48,68,99,152)),(13,(9,20,37,63,105,200)),
     (15,(9,18,30,48,75,125)),(15,(9,18,30,48,75,125)),
     (13,(9,20,37,63,105,200)),(18,(4,10,19,30,46,68,99,163)),
     (16,(8,16,27,42,65,102,174)),(15,(9,18,30,48,75,125)))
DUAL={'Double Swing','Double Throw','Dragon Claw','Frenzy'}
MELEE=DUAL|{'Jab','Guided Arrow','Multiple Shot','Strafe','Charge','Leap Attack','Cleave','Echoing Strike','Fury','Feral Rage','Fire Claws','Bash','Whirlwind','Sacrifice','Zeal','Concentrate','Stun','Berserk','Vengeance','Power Strike','Charged Strike','Lightning Strike','Fire Arrow','Cold Arrow','Lightning Fury','Lightning Bolt','Magic Arrow','Exploding Arrow','Freezing Arrow','Ice Arrow','Immolation Arrow','Fists of Fire','Claws of Thunder','Blades of Ice',''}
PETS={'Raise Skeleton','Raise Skeletal Mage','Clay Golem','BloodGolem','FireGolem','Summon Spirit Wolf','Summon Fenris','Summon Grizzly','Summon Goatman','Summon Tainted','Summon Defiler','Valkyrie','Raven'}
PHYSICAL={'War Cry','Tornado','Twister','Shock Wave','Mind Blast','Molten Boulder','Volcano','Armageddon'}
AOE={'Nova','Frost Nova','War Cry','Hurricane','Lightning Fury','Exploding Arrow','Freezing Arrow','Fire Ball','Glacial Spike','Lightning Sentry','Blessed Hammer','Bone Spear','Lightning','Chain Lightning','Tornado','Whirlwind','Eldritch Blast','Apocalypse'}
BONUSES=('dmg%','dmg-min','dmg-max','dmg-fire','dmg-cold','dmg-ltng','dmg-mag','swing','deadly','pierce-dmg')
PET_STATS={'extra_skelewarriors','extra_skelemages','extra_spirit_wolves','extra_dire_wolves','extra_grizzly_bears','extra_ravens','extra_traps','extra_firegolems','force_single_grizzly','ravensetwolf','ravendmg'}


def cast_frames(kind,fcr,key):
    start,limits=FCR[kind]
    if kind==1 and key in ('Lightning','Chain Lightning'):
        start,limits=19,(7,15,23,35,52,78,117,194)
    return start-sum(fcr>=x for x in limits)


def read_animations(data):
    pos=0
    animations={}
    for _ in range(256):
        count=struct.unpack_from('<I',data,pos)[0]
        pos+=4
        if count>(len(data)-pos)//160:
            raise ValueError('animdata')
        for _ in range(count):
            code,length,speed=struct.unpack_from('<8sII',data,pos)
            key=code.rstrip(b'\0').decode('latin1').upper()
            action=next((i for i,v in enumerate(data[pos+16:pos+160]) if v),0)
            if length and speed:
                animations[key]=(length,speed,action)
            pos+=160
    return animations


def load(m):
    if hasattr(m,'pet_rows'):
        return
    def rows(name):
        try:
            if hasattr(m,'game'):
                records=list(m.game.rows(name))
            else:
                from simulator import DATA
                with (DATA/(name+'.txt')).open(encoding='latin1',newline='') as f:
                    records=list(csv.DictReader(f,delimiter='\t'))
            return [{k.lower():v.strip() for k,v in row.items() if k and v} for row in records]
        except (KeyError,OSError):
            return []
    m.pet_rows={r['id'].lower():r for r in rows('monstats') if 'id' in r}
    m.pet_types={r['id'].lower():r for r in rows('monstats2') if 'id' in r}
    m.missiles={r['missile'].lower():r for r in rows('missiles') if 'missile' in r}
    m.pet_stat_ids={num(r,'*id'):r['stat'] for r in rows('itemstatcost') if r.get('stat') in PET_STATS}
    try:
        if hasattr(m,'game'):
            data=m.game.read('data/global/animdata.d2')
        else:
            from simulator import DATA
            from kontrollzentrum.archive import Archive
            path=DATA.parents[1]/'animdata.d2'
            data=path.read_bytes() if path.exists() else Archive(DATA.parents[5]/'data').read('data/global/animdata.d2')
        m.anim=read_animations(data)
    except (OSError,ValueError,KeyError,struct.error):
        m.anim={}
    m.enemy_res=50
    m.accuracy=100
    m.pet_limit=0


@lru_cache(maxsize=2048)
def parse(text):
    """Only integer operators, min/max and game references. No executable expressions."""
    if len(text)>1500:
        raise ValueError
    refs=[]
    def ref(match):
        refs.append(match.groups())
        return 'ref'+str(len(refs)-1)
    src=re.sub(r"(skill|stat)\('([^']+)'\.([a-z0-9]+)\)",ref,text,flags=re.I)
    return ast.parse(src.strip(),mode='eval').body,refs


class Rules:
    def __init__(self,m,s,attrs):
        self.m=m
        self.s=s
        self.attrs=attrs
        self.hard=m.profile['hard']
        self.levels={}
        self.partial=False

    def level(self,k):
        if k not in self.levels:
            from heroes import skill_level
            self.levels[k]=skill_level(self.m,self.s,k) if k in self.m.hero_rows else 0
        return self.levels[k]

    def value(self,key,field,depth=0):
        if depth>12:
            raise ValueError
        r=self.m.hero_rows.get(key,{})
        if field=='blvl':
            return self.hard.get(key,0)
        if field=='lvl':
            return self.level(key)
        if field.startswith('pa'):
            return num(r,'param'+field[2:].lstrip('r'))
        if field.startswith('clc'):
            column='calc'+('10' if field=='clc0' else field[3:])
            if column not in r:
                self.partial=True
            return self.formula(key,r.get(column,''),depth+1)
        if field.startswith(('ln','dm')) and len(field)==4:
            n=self.level(key)
            if not n:
                return 0
            a,b=(num(r,'param'+x) for x in field[-2:])
            return a+(n-1)*b if field.startswith('ln') else a+(b-a)*(110*n//(n+6))//100
        raise ValueError

    def formula(self,key,expression,depth=0):
        if not expression:
            return 0
        def visit(t):
            if isinstance(t,ast.Constant) and type(t.value)==int:
                return t.value
            if isinstance(t,ast.Name):
                if t.id.startswith('ref'):
                    typ,name,field=refs[int(t.id[3:])]
                    if typ.lower()=='skill':
                        return self.value(name,field.lower(),depth+1)
                    if name=='energy':
                        return int(self.attrs['enr'][1])
                    if name not in PET_STATS:
                        self.partial=True
                    return self.s[name]
                return self.value(key,t.id.lower(),depth+1)
            if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):
                return -visit(t.operand)
            if isinstance(t,ast.BinOp):
                a,b=visit(t.left),visit(t.right)
                if isinstance(t.op,ast.Add): return a+b
                if isinstance(t.op,ast.Sub): return a-b
                if isinstance(t.op,ast.Mult): return a*b
                if isinstance(t.op,ast.Div): return int(a/b)
            if isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and t.func.id in ('min','max'):
                return (min if t.func.id=='min' else max)(visit(x) for x in t.args)
            raise ValueError
        try:
            node,refs=parse(expression)
            return visit(node)
        except (ValueError,SyntaxError,ArithmeticError,IndexError,RecursionError):
            self.partial=True
            return 0


def damage(row,level,physical=False,missile=False):
    values=[]
    for bound in ('min','max'):
        base=bound+'dam' if physical else 'e'+bound
        step=bound+'levdam' if physical else bound+'elev' if missile else base+'lev'
        value=num(row,base)
        for i,(lo,hi) in enumerate(((1,8),(8,16),(16,22),(22,28),(28,999)),1):
            value+=max(0,min(level,hi)-lo)*num(row,step+str(i))
        values.append(value*2**(num(row,'hitshift')-8))
    return values


def resist(m,pierce=0):
    return min(2,max(0,(100-m.enemy_res+pierce)/100))


def pet_attack(ctx,key,n,r):
    m=ctx.m
    name=r['summon'].lower()
    monster=m.pet_rows.get(name,{})
    base=m.pet_types.get(name,{}).get('basew','hth')
    anim=m.anim.get((monster.get('code','')+'A1'+base).upper())
    if key=='Valkyrie' and (not anim or anim[0]<=2):
        anim=m.anim.get('AMA12HT')
        ctx.partial=True
    if not anim:
        ctx.partial=True
    length,speed,_=anim or (16,256,0)
    haste=0
    for i in ('1','2','3'):
        if r.get('aurastat'+i)=='attackrate':
            haste+=ctx.formula(key,r['aurastatcalc'+i])
    speed=max(1,speed*min(175,max(15,100+haste))//100)
    frames=math.ceil(length*256/speed)-1+num(monster,'aidel(h)')
    count=r.get('petmax','1')
    if key in ('Raise Skeleton','Raise Skeletal Mage') and '?' in count:
        count=n if n<4 else 2+n//3
    elif key=='Summon Grizzly' and '?' in count:
        count=1 if ctx.s['force_single_grizzly'] else min(1+n//10,num(r,'param3'))+ctx.s['extra_grizzly_bears']
    elif key.startswith('Summon ') and 'Demonic Mastery' in count and '?' in count:
        count=1+min(2,ctx.hard.get('Demonic Mastery',0)//5)
    else:
        count=ctx.formula(key,count)
    count=max(0,min(count,m.pet_limit or count))
    hits=[num(monster,'a1'+b+'d(h)') for b in ('min','max')]
    mastery=ctx.level('Skeleton Mastery')
    ed=0
    if key=='Raise Skeleton':
        if r.get('passivecalc2')=='pnma':
            hits=damage(r,n,True)
            ed=ctx.formula(key,r['aurastatcalc1'])
        else:
            add=mastery*num(m.hero_rows['Skeleton Mastery'],'param2')+damage(r,n)[0]
            hits=[x+add for x in hits]
            ed=max(0,n-3)*num(r,'param3')
    elif key=='Raise Skeletal Mage':
        names=[m.missiles.get(k,{}) for k in ('necromage_firebuff','necromage_lightbuff','necromagemagic')]
        # Average direct projectiles. Poison duration and overwrites are not direct hits.
        if not all(names):
            names=[m.missiles.get('necromage'+x,{}) for x in '234']
            n=mastery+max(0,(n-2)//2)
        hits=[0,0]
        for missile in names:
            bonus=ctx.formula(key,missile.get('edmgsympercalc'))
            for i,v in enumerate(damage(missile,n,missile=True)):
                hits[i]+=v*(1+bonus/100)/len(names)
        ctx.partial=True
    elif key in ('Summon Spirit Wolf','Summon Fenris','Summon Grizzly','Raven'):
        physical=not r.get('etype')
        hits=damage(r,n,physical)
        if physical and key!='Raven':
            ed=ctx.formula(key,r.get('passivecalc3'))
        else:
            ed=ctx.formula(key,r.get('dmgsympercalc' if physical else 'edmgsympercalc'))
    elif key in ('Clay Golem','BloodGolem','Summon Goatman') and r.get('mindam'):
        hits=damage(r,n,True)
        ed=ctx.formula(key,r.get('dmgsympercalc'))
        if key=='Summon Goatman':
            hits=[math.floor(v*(100+ed)/100) for v in hits]
            ed=ctx.formula(key,r.get('aurastatcalc1'))
    elif key in ('Clay Golem','BloodGolem'):
        ed=ctx.formula(key,r.get('passivecalc3'))
    elif key=='FireGolem':
        fire=damage(r,n)
        hits=[a+b*(1+ctx.formula(key,r.get('edmgsympercalc'))/100) for a,b in zip(hits,fire)]
        ctx.partial=True
    else:
        if key=='Valkyrie':
            ed=num(r,'param3')*(n-1)
        elif key=='Summon Defiler':
            ed=ctx.formula(key,r.get('passivecalc2'))
        elif key=='Summon Goatman':
            add=ctx.value(key,'ln34')
            hits=[v+add for v in hits]
            ed=ctx.value(key,'ln56')+ctx.value('Demonic Mastery','ln21')
        ctx.partial=True
    hits=[math.floor(x*(100+ed)/100) for x in hits]
    return hits,max(1,frames),count


def ieias(ias):
    return 120*max(0,ias)//(120+max(0,ias))


def weapon_frame(m,b,ias,ww=False,throw=False):
    token=('AM','SO','NE','PA','BA','DZ','AI','WA')[m.profile['kind']]
    wc=b.get('wclass','hth').upper()
    animation=token+('TH' if throw else 'A1')+wc
    length,speed,action=m.anim.get(animation,(16,256,7))
    accel=min(175,max(15,100+ieias(ias)-num(b,'speed')))
    speed=max(1,speed*accel//100)
    if ww:
        return max(4,(action or 7)*256//speed)
    start=1 if not throw and token in ('AM','SO') and wc in ('1HS','1HT','STF') else 0
    return max(1,math.ceil(256*(length-start)/speed)-1)


def legal_hand(m,item):
    code=item[5]['base']
    if not code or m.base[code][0]!='weapons':
        return False
    b=m.base[code][1]
    if m.hero_code=='bar':
        return b.get('wclass') in ('1hs','1ht') and (not num(b,'2handed') or num(b,'1or2handed'))
    return m.hero_code=='ass' and b['type'] in ('h2h','h2h2')


def melee(ctx,key,n,r,hands):
    m=ctx.m
    s=ctx.s
    if not hands or (key in DUAL and len(hands)!=2):
        return [],0
    if key not in DUAL|{'','Whirlwind'}:
        hands=hands[:1]
    data=[]
    for idx,(base,bonuses,types) in enumerate(hands):
        required=[v for k,v in r.items() if k.startswith('itype'+('b' if idx and key in DUAL else 'a')) and v!='none']
        if required and not any(k in types for k in required):
            return [],0
        if key=='Double Throw' and not num(base,'maxmisdam'):
            return [],0
        ias=bonuses['swing']+s['swing']
        throw=key in ('Lightning Fury','Lightning Bolt','Double Throw')
        frames=weapon_frame(m,base,ias,key=='Whirlwind',throw)
        if key not in DUAL and ('AM','SO','NE','PA','BA','DZ','AI','WA')[m.profile['kind']]+('TH' if throw else 'A1')+base.get('wclass','hth').upper() not in m.anim:
            ctx.partial=True
        if key in ('Jab','Guided Arrow','Charge','Leap Attack','Cleave','Echoing Strike','Feral Rage'):
            ed=ctx.formula(key,r.get('calc1'))
        elif key in ('Strafe','Multiple Shot','Fury'):
            ed=ctx.formula(key,r.get('calc5' if key=='Multiple Shot' else 'calc2'))
        elif key=='Zeal':
            ed=max(0,n-4)*num(r,'param4')+ctx.hard.get('Sacrifice',0)*num(r,'param8')
        elif key in DUAL|{'Whirlwind','Bash','Sacrifice','Concentrate','Stun','Berserk'}:
            ed=ctx.formula(key,r.get('calc1'))
        else:
            ed=0
        if r.get('aurastat1')=='damagepercent' and key in ('Vengeance','Concentrate','Stun'):
            ed=ctx.formula(key,r.get('aurastatcalc1'))
        crit=0
        mapping=[('swor','Blade Mastery'),('axe','Axe Mastery'),('blun','Mace Mastery'),('h2h','Claw Mastery'),('spea','Spear Mastery'),('pole','Pole Arm Mastery'),('mele','Melee Mastery')]
        if throw:
            mapping=[('thro','Throwing Mastery')]
        for typ,mastery in mapping:
            if typ in types and ctx.level(mastery):
                row=m.hero_rows[mastery]
                ed+=ctx.formula(mastery,row.get('passivecalc2'))
                crit=ctx.formula(mastery,row.get('passivecalc3'))
                break
        stats=sum(num(base,attr+'bonus')*ctx.attrs[attr][1] for attr in ('str','dex'))/100
        deadly=min(100,max(0,bonuses['deadly']+s['deadly']))
        chance=deadly+(100-deadly)*min(100,max(0,crit))/100
        vengeance=sum(ctx.formula(key,r.get('calc'+i)) for i in '123') if key=='Vengeance' and not r.get('aurastat1') else 0
        hits=[]
        base_hits=[]
        for bound in ('min','max'):
            field=bound+'misdam' if key in ('Double Throw','Lightning Fury','Lightning Bolt') else bound+'dam'
            if num(base,'2handed') and not (m.hero_code=='bar' and num(base,'1or2handed')):
                field='2hand'+bound+'dam'
            amount=math.floor(num(base,field)*(100+bonuses['dmg%'])/100)
            amount+=bonuses['dmg-'+bound]+s['dmg-'+bound]
            base_hits.append(amount)
            hits.append(max(0,math.floor(amount*(100+ed+stats+s['dmg%'])/100)))
        added=sum(s['dmg-'+t]+bonuses['dmg-'+t] for t in ('fire','cold','ltng','mag'))
        physical=resist(m,s['pierce-dmg']+bonuses['pierce-dmg'])
        if key=='Berserk':
            physical=resist(m,s['pierce-mag'])
        mean=sum(hits)/2*(1+chance/100)*physical+(added+sum(base_hits)*vengeance/200)*resist(m)
        if key=='Echoing Strike':
            flat=damage(r,n,True)
            synergy=ctx.formula(key,r.get('dmgsympercalc'))
            mean+=sum(flat)*.5*(1+synergy/100)*resist(m)
            frames=cast_frames(m.profile['kind'],s['fcr'],key)
            ctx.partial=True
        if key in ('Cleave','Feral Rage','Leap Attack','Charge','Fire Claws'):
            ctx.partial=True
        source=num(r,'srcdam') if r.get('srcdam','').isdigit() else 128
        data.append((hits,mean*source/128*m.accuracy/100,frames,ieias(ias)-num(base,'speed')))
    if key in ('Zeal','Strafe','Fury','Jab'):
        strikes=max(1,ctx.formula(key,r.get('calc1')))
        first=data[0]
        if key=='Jab':
            strikes=3
            frames=math.ceil(18*100/max(15,min(175,100+first[3])))
        else:
            frames=first[2]+(strikes-1)*math.ceil(first[2]/2)
        data=[(first[0],first[1]*strikes,first[2],first[3])]
        ctx.partial=True
    elif key in DUAL:
        eias=sum(d[3] for d in data)//2
        if key=='Frenzy':
            eias+=ctx.value(key,'dm56')
        elif key=='Double Swing':
            eias+=num(r,'param5')
        speed=256*max(15,min(175,100+eias))//100
        frames=math.ceil(256*{'Double Throw':12,'Dragon Claw':12}.get(key,17)/speed)
    elif key=='Whirlwind':
        frames=math.ceil(sum(d[2] for d in data)/len(data))
    else:
        frames=sum(d[2] for d in data)
    return data,frames


def spell_hit(ctx,key,n,r):
    s=ctx.s
    physical=key in PHYSICAL and 'mindam' in r
    element=r.get('etype','')
    out=[0.,0.]
    mean=0.
    if physical:
        bonus=ctx.formula(key,r.get('dmgsympercalc'))
        for i,v in enumerate(damage(r,n,True)):
            out[i]=v*(1+bonus/100)
        mean=sum(out)/2*resist(ctx.m,s['pierce-dmg'])
    if element and 'emax' in r:
        extra=s['extra-'+element]
        pierce=s['pierce-'+element]
        if element in ('fire','cold','ltng'):
            extra+=s['extra-elem']
            pierce+=s['pierce-elem']
        mastery={'fire':'Fire Mastery','cold':'Cold Mastery','ltng':'Lightning Mastery'}.get(element)
        if mastery and ctx.level(mastery):
            row=ctx.m.hero_rows[mastery]
            for i in ('1','2'):
                stat=row.get('passivestat'+i,'')
                v=ctx.formula(mastery,row.get('passivecalc'+i))
                if stat.endswith('mastery'):
                    extra+=v
                if stat.endswith('pierce'):
                    pierce+=v
        synergy=ctx.formula(key,r.get('edmgsympercalc'))
        for i,v in enumerate(damage(r,n)):
            amount=v*(1+synergy/100)*(1+extra/100)
            out[i]+=amount
            mean+=amount*.5*resist(ctx.m,pierce)
    return out,mean


def simulate(m,s,attrs,mana,seconds,targets,sheet):
    ctx=Rules(m,s,attrs)
    key=m.attack
    n=ctx.level(key)
    r=m.hero_rows.get(key,{})
    hands=getattr(s,'hands',[])
    cap=min(250,int(seconds*25))
    cost=max(num(r,'minmana'),(num(r,'mana')+max(0,n-1)*num(r,'lvlmana'))*2**(num(r,'manashift')-8))
    regen=mana/max(1,num(m.hero_char,'manaregen'))*(1+s['regen-mana']/100)/25
    frames=cast_frames(m.profile['kind'],s['fcr'],key)
    hits=[0,0]
    usable=not key or n>0
    events=0
    left=mana
    pets=0
    parts=[]
    total=0.
    army=[]
    if m.rank_only:
        frames=0
    elif key in PETS:
        hits,frames,pets=pet_attack(ctx,key,n,r)
        events=(cap//frames)*pets
        total=events*sum(hits)/2*resist(m)*m.accuracy/100
        usable=pets>0
        army.append((key,pets,frames,round(total/10,2)))
    else:
        area=targets if key in AOE else 1
        hand_data=[]
        if key in MELEE:
            hand_data,frames=melee(ctx,key,n,r,hands)
            usable=usable and bool(hand_data)
            if hand_data:
                hits=hand_data[0][0].copy()
                parts=[(d[0],0.) for d in hand_data]
        spell,mean=spell_hit(ctx,key,n,r) if key else ([0,0],0)
        if key in MELEE and key not in ('Fire Claws','Strafe','Lightning Fury','Lightning Bolt','Magic Arrow','Fire Arrow','Cold Arrow','Exploding Arrow','Freezing Arrow','Ice Arrow','Immolation Arrow','Power Strike','Charged Strike','Lightning Strike','Fists of Fire','Claws of Thunder','Blades of Ice'):
            mean=0
            spell=[0,0]
        hits=[a+b for a,b in zip(hits,spell)]
        if key in ('Frenzy','Dragon Claw','Double Throw','Whirlwind','Double Swing','Fury','Strafe','Zeal','Frozen Orb','Charged Strike','Lightning Fury'):
            ctx.partial=True
        if key in ('Multiple Shot','Cleave') and hand_data:
            factor=min(targets,max(1,ctx.formula(key,r.get('calc1')))) if key=='Multiple Shot' else targets
            hand_data=[(pair,amount*factor,f,rate) for pair,amount,f,rate in hand_data]
        if key=='Lightning Sentry':
            # Lay traps sequentially. Limit shots per trap and replace depleted traps.
            frames=math.ceil(16*100/max(15,min(175,100+ieias(s['swing']+sum(x[1]['swing'] for x in hands))-num(hands[0][0],'speed') if hands else 100)))
            maximum=max(0,ctx.formula(key,r['petmax']))
            shots=max(1,ctx.formula(key,r.get('calc4')) or num(r,'param1'))
            end=[]
            for t in range(frames,cap+1,frames):
                left=min(mana,left+regen*frames)
                end=[last for last in end if last>t]
                if left>=cost and len(end)<maximum:
                    left-=cost
                    end.append(t+31*shots)
                    pets=max(pets,len(end))
                    events+=min(shots,(cap-t)//31)
            total=events*area*mean
            left=min(mana,left+regen*(cap%frames))
        elif key=='Hurricane':
            if left>=cost and cap>=frames:
                left-=cost
                duration=ctx.formula(key,r.get('auralencalc')) or cap
                events=min(cap-frames,duration)//max(1,num(r,'param4'))
                total=mean*events*area
                left=min(mana,left+regen*(cap-frames))
            frames=num(r,'param4')
        elif usable and frames:
            delay=max(num(r,'localdelay'),num(r,'globaldelay'))
            period=max(frames,delay)
            if key=='Whirlwind':
                cost*=frames/25
            tick=0
            while tick+frames<=cap:
                if left>=cost:
                    left-=cost
                    total+=mean*area
                    events+=(3 if key=='Jab' else max(1,ctx.formula(key,r.get('calc1')))
                             if key in ('Strafe','Zeal','Fury') else max(1,len(hand_data)))
                    for i,(_,amount,_,_) in enumerate(hand_data):
                        parts[i]=(parts[i][0],parts[i][1]+amount)
                        total+=amount
                elapsed=min(cap-tick,period)
                left=min(mana,left+regen*elapsed)
                tick+=elapsed
            left=min(mana,left+regen*(cap-tick))
    if not usable:
        hits=[0,0]
    primary=total
    if not m.rank_only and usable and getattr(m,'army',False):
        occupied={r.get('pettype')} if key in PETS else set()
        for other in sorted(PETS.intersection(ctx.hard)):
            row=m.hero_rows.get(other,{})
            family=row.get('pettype')
            if not family or family in occupied or not ctx.level(other):
                continue
            pair,duration,amount=pet_attack(ctx,other,ctx.level(other),row)
            if not amount:
                continue
            occupied.add(family)
            portion=(cap//duration)*amount*sum(pair)/2*resist(m)*m.accuracy/100
            total+=portion
            army.append((other,amount,duration,round(portion/10,2)))
    if sheet is not None and not m.rank_only:
        sheet[m.attack_label]=tuple(round(v) for v in hits)
    return dict(dps=round(total/10,2),frames=frames,events=events,usable=usable,
                restmana=round(left,1),rank=n,partial=ctx.partial,pets=pets,
                hand_dps=tuple(round(v/10,2) for _,v in parts),
                hand_hits=tuple(tuple(v) for v,_ in parts),
                army=army,pet_dps=round(primary/10/pets,2) if pets and key in PETS else 0)


def capture_hands(m,stats,items):
    stats.hands=[]
    for item in items:
        hand=item[5].get('hand')
        if hand:
            stats.hands.append(hand)
            for k in BONUSES:
                if k in hand[1]:
                    stats[k]-=hand[1][k]


def skill_supported(key,row):
    return key in PETS|MELEE or (key in PHYSICAL and 'mindam' in row) or (
        row.get('etype') in ('fire','cold','ltng','mag') and num(row,'emax')>0)
