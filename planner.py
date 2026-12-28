#!/usr/bin/env python3
"""Katalogsuche und gemeinsame, rückwärts geplante Zutatenbilanz."""
import argparse
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
from game import Game
from simulator import Model, BUILDS, SLOTS, num, omissions, convert


def freeze(bag):
    return tuple(sorted((k,v) for k,v in bag.items() if v))


class Budget:
    """Nur echte Defizite ersetzen. Abhängigkeiten bilden einen DAG."""
    def __init__(self,m,stock):
        self.stock=convert(m,stock,[])[0]
        self.rules=defaultdict(list)
        self.count=0
        for key,r in m.data.items():
            if not m.kaan or not key.startswith('cubemain:L') or not r.get('description','').startswith(
                    ('RUNE UPGRADE','RUNE DOWNGRADE')):
                continue
            match=re.fullmatch(r'(r\d\d)(?:,qty=(\d+))?',r.get('input 1',''))
            if not match or not re.fullmatch(r'r\d\d',r.get('output','')):
                continue
            src,n=match.groups()
            book=r.get('input 2')
            line=int(key.split(':L')[1])
            n=int(n or 1)
            # Die vorhandene Vorwärtssimulation prüft auch Aktivierung und Rückgabe.
            convert(m,{src:n,**({book:1} if book else {})},[line])
            self.count+=1
            if not book or self.stock[book]:
                self.rules[r['output']].append((src,n,line,book))
        self.weights={}
        for target in self.rules:
            weights={target:1}
            for _ in range(len(self.rules)+1):
                changed=False
                for out,rules in self.rules.items():
                    if out not in weights:
                        continue
                    for src,n,_,_ in rules:
                        value=weights[out]/n
                        if value>weights.get(src,0):
                            weights[src]=value
                            changed=True
                if not changed:
                    break
            self.weights[target]=weights

    def solve(self,cost):
        return self._solve(freeze(cost))

    @lru_cache(maxsize=40000)
    def _solve(self,key):
        shortage=Counter(dict(key))
        shortage.subtract(self.stock)
        if any(n>0 and k not in self.rules for k,n in shortage.items()):
            return None
        # Eine Instanz kann nur einmal vorkommen. Für die Rezepte zählen nur Runen.
        initial={k:n for k,n in shortage.items() if re.fullmatch('r[0-9]{2}',k) and n}
        if sum(initial.values())>0:
            return None
        for target,amount in initial.items():
            if amount>0 and sum(v*self.weights[target].get(k,0) for k,v in initial.items())>1e-10:
                return None
        failed=set()

        def recurse(balance,edges):
            targets=[k for k,n in balance.items() if n>0]
            if not targets:
                return ()
            state=freeze(balance),edges
            if state in failed:
                return None
            target=min(targets,key=lambda k:(len(self.rules.get(k,())),k))
            # Ein zusätzlicher Pfeil Quelle -> Ziel darf keinen Kreis schließen.
            downstream={target}
            for _ in range(len(edges)):
                reached=downstream | {b for a,b in edges if a in downstream}
                if reached==downstream:
                    break
                downstream=reached
            choices=sorted(self.rules.get(target,()),key=lambda x:(balance.get(x[0],0)>=0,x[1]))
            for src,n,line,book in choices:
                if src in downstream or sum(balance.values())+n-1>0:
                    continue
                nxt=balance.copy()
                nxt[target]-=1
                nxt[src]=nxt.get(src,0)+n
                path=recurse(nxt,edges|{(src,target)})
                if path is not None:
                    return path+((line,src,n,target,book),)
            failed.add(state)
            return None
        return recurse(initial,frozenset())

    def receipt(self,m,cost):
        path=self.solve(cost)
        if path is None:
            raise ValueError('Zutaten fehlen')
        bag,steps=convert(m,{k:v for k,v in self.stock.items() if not k.startswith('#')},
                          [step[0] for step in path])
        bag.update({k:v for k,v in self.stock.items() if k.startswith('#')})
        if not cost<=bag:
            raise AssertionError('Zutatenbilanz')
        return dict(umwandlungen=steps,einsatz=dict(cost),rest=dict(bag-cost))


def catalog(m):
    rows=Counter()
    valid=Counter()
    rejected=Counter()
    slots=Counter()
    words=set()
    bases=[]
    entries=[]
    def add(e,t):
        try:
            item=m.item(e)
        except ValueError:
            rejected[t]+=1
            return
        slots[item[0]]+=1
        valid[t]+=1
        entries.append((e,item))
        if t=='runes':
            words.add(e['id'].split('@')[0])
        if t in ('armor','weapons') and num(item[5],'level')<=90:
            bases.append(item[5]['base'])
    for k,r in m.data.items():
        t=k.split(':')[0]
        if t not in ('uniqueitems','setitems','armor','weapons','misc','runes'):
            continue
        rows[t]+=1
        if t=='runes':
            continue
        if r.get('spawnable')!='1' or num(r,'disabled') or 'firstladderseason' in r:
            rejected['inaktiv/bedingt/'+t]+=1
            continue
        add({'id':k},t)
    for k in m.data:
        if k.startswith('runes:'):
            for b in bases:
                add({'id':k+'@'+b},'runes')
    report=dict(zeilen=rows,zulaessig=valid,plaetze=slots,runenwoerter_mit_basis=len(words),
                abgelehnt=rejected,kandidaten=len(entries),rezepte=Budget(m,{}).count,
                grenzen=['Zauberin Stufe 90, Einhand und Schild, feste Attribute',
                         'Runenwortzahlen zählen Basispaare. Ablehnung nach Typ, Level, Attributen oder Sockeln',
                         'Keine generierten Affixe, Charms oder weiteren Sonderrezepte'])
    report['einzelrunen']=sum(bool(re.fullmatch(r'gems:r\d\d',k)) for k in m.data)
    return entries,report


def inventory(m,config):
    if not config.get('source') or not isinstance(config.get('budget'),dict):
        raise ValueError('Quelle und Zutatenbudget erforderlich')
    budget=Budget(m,config['budget'])
    result=[]
    report=Counter()
    words=[k for k in m.data if k.startswith('runes:')]
    for original in config['items']:
        e=dict(original)
        if not isinstance(e.get('instance'),str) or not e.get('instance') or 'rolls' not in e or set(e)-{
                'id','instance','rolls','holes','ilvl','sockets'}:
            raise ValueError('Ungültiger Bestandsdatensatz')
        token='#'+e['instance']
        if token in budget.stock:
            raise ValueError('Doppelte Instanz '+token)
        budget.stock[token]=1
        table=e['id'].split(':')[0]
        if table not in ('uniqueitems','setitems','armor','weapons','misc','runes'):
            raise ValueError(e['id'])
        current=m.item(e)
        if current[2].get('firstladderseason'):
            raise ValueError(e['id'])
        # Das bereits getragene Stück enthält seine bisherigen Zutaten.
        current[3].clear()
        current[3][token]=1
        current[4].clear()
        result.append((e,current))
        report['bestand']+=1
        if table=='runes' or e.get('sockets'):
            continue

        def offer(candidate,label,base=None):
            try:
                item=m.item(candidate)
            except ValueError:
                return False
            if base:
                item[3].subtract([base])
                if item[3][base]!=0:
                    raise AssertionError('Basisverbrauch')
                del item[3][base]
            if budget.solve(item[3]) is None:
                report['budget_gesperrt']+=1
                return False
            report[label]+=1
            result.append((candidate,item))
            return True

        plans=[e]
        if table in ('uniqueitems','setitems'):
            first=680+(2 if table=='uniqueitems' else 0)+(4 if current[0]=='weapon' else 0)
            for chain in ([first],[first+1],[first,first+1]):
                variant=dict(e,upgrade=chain)
                if offer(variant,'aufwertungen'):
                    plans.append(variant)
        if config.get('single_runes') and (e.get('holes') or budget.stock['oos']):
            if 'ilvl' not in e:
                raise ValueError('ilvl fehlt für '+e['id'])
            for variant in plans:
                for key in m.data:
                    if not re.fullmatch(r'gems:r\d\d',key):
                        continue
                    rune=key[5:]
                    if budget.solve(Counter({rune:1})) is not None:
                        offer(dict(variant,sockets=[rune],orb=not e.get('holes')),
                              'einzelrunen')
        if table in ('armor','weapons'):
            code=current[5]['base']
            holes=e.get('holes',0)
            if 'ilvl' not in e:
                raise ValueError('ilvl fehlt für '+e['id'])
            for word in words:
                seq=[v for k,v in m.data[word].items() if re.fullmatch('rune[1-6]',k)]
                if holes and holes!=len(seq):
                    continue
                args=dict(instance=e['instance'],ilvl=e['ilvl'])
                if holes:
                    offer(dict(args,id=word+'@'+code,holes=holes),'runenwort',code)
                elif budget.stock['oos']:
                    offer(dict(args,id=word+'@'+code,orb=True),'zufall_sockel',code)
                elite=m.base[code][1].get('ultracode')
                if (not holes and elite in m.base and budget.stock['ooi']
                        and not num(m.base[code][1],'throwable')
                        and m.base[code][1].get('type') not in ('tkni','taxe','jave')):
                    offer(dict(id=word+'@'+elite,instance=e['instance'],infuse=code),
                          'infusion',code)
    if not report['bestand']:
        raise ValueError('Leerer Bestand')
    return result,budget,report


def rank(s):
    # Sortierhilfe für begrenzte Suche. Endwertung immer mit beiden Kampfsimulationen.
    skills=s['sor']+s['allskills']+s['lightningskill']+.4*s['coldskill']
    life=s['hp']+s['hp/lvl']+2.5*s['vit']
    mana=s['mana']+s['mana/lvl']+2.5*s['enr']+6*s['mana%']
    return (skills*16+min(s['fcr'],105)*.55+min(75,s['res-ltng']+s['res-all'])*.2+
            life*.035+mana*.025+s['Nova']*8+s['Frozen Orb']*4+
            s['pierce-elem']*1.5+s['extra-elem']*.7+s['pierce-ltng']+
            s['pierce-cold']*.5+s['extra-ltng']*.5+s['extra-cold']*.3)


def optimize(m,entries,budget=None,width=32,objective=None,focus=None):
    if width<0:
        raise ValueError('Breite')
    extra=objective.extra if objective else None
    if objective:
        entries=[(e,objective.enrich(item)) for e,item in entries]
    slots=defaultdict(list)
    seen=set()
    for i,(e,item) in enumerate(entries):
        slot,s,r,*_=item
        if budget is None:
            signature=(slot,freeze(s),r.get('set'),r.get('*id') if 'set' in r else None,r.get('carry1'))
            if signature in seen:
                continue
            seen.add(signature)
        slots[slot].append(i)
    order=sorted(set(SLOTS),key=lambda k:(len(slots[k]),k))
    order.remove('ring')
    order+=['ring','ring']
    states=[((),Counter())]
    cuts=0
    trace=[]
    for pos,slot in enumerate(order):
        candidates=[]
        denied=0
        for pick,cost in states:
            for i in slots[slot]:
                item=entries[i][1]
                if pos==9:
                    prev=entries[pick[-1]][1]
                    if i<pick[-1] or (num(item[2],'carry1') and item[2]['carry1']==prev[2].get('carry1')):
                        continue
                total=cost+item[3]
                if budget and budget.solve(total) is None:
                    denied+=1
                    continue
                path=pick+(i,)
                score=0
                if width and pos<9:
                    partial=m.total([entries[j][1] for j in path],extra)
                    score=rank(partial)
                    if objective:
                        score=objective.partial(partial,focus[0],score)
                candidates.append((score,path,total))
        if not candidates:
            raise ValueError('Keine Kombination für '+slot+' bei dieser Suchbreite und diesem Budget')
        if width and pos<9 and len(candidates)>width:
            cuts+=len(candidates)-width
            candidates.sort(key=lambda t:-t[0])
            del candidates[width:]
        states=[(p,c) for _,p,c in candidates]
        trace.append(dict(platz=slot,varianten=len(slots[slot]),behalten=len(states),budgetstopps=denied))
    best={}
    for path,cost in states:
        gear=[entries[j][1] for j in path]
        stats=m.total(gear,extra)
        for build,n in ([focus] if focus else product(BUILDS,(1,6))):
            key=build+' x'+str(n)
            r=m.fight(stats,build,n)
            score=(r['resthp']>0,r['dps'],r['resthp'],r['restmana'])
            if objective:
                score=objective.score(stats,build,r)
            if key not in best or score>best[key][0]:
                best[key]=(score,r,path,cost)
    results={}
    for k,(_,r,path,cost) in best.items():
        gear=[entries[j][0] for j in path]
        r['auswahl']=[dict(e,name=entries[j][1][2].get('index') or
                           entries[j][1][2].get('*rune name') or entries[j][1][2].get('name'),
                           schritte=entries[j][1][4]) for e,j in zip(gear,path)]
        r['offene_effekte']=omissions(m,gear)
        if budget:
            r['bilanz']=budget.receipt(m,cost)
        results[k]=r
    return dict(suche='Heuristik' if cuts else 'vollständig im Modellpool',
                verworfene_teilkombinationen=cuts,vollstaendige_kombinationen=len(states),
                verlauf=trace,ergebnisse=results)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=Path,required=True)
    parser.add_argument('--mod',type=Path)
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--width',type=int,default=32)
    parser.add_argument('--report',action='store_true')
    args=parser.parse_args()
    m=Model(Game(args.game,args.mod))
    if args.plan and not m.kaan:
        parser.error('Automatische Rezeptketten erfordern Kaan5x.')
    if args.plan:
        config=json.loads(args.plan.read_text())
        entries,budget,report=inventory(m,config)
        out=dict(quelle=config['source'],abdeckung=report,runenrezepte=budget.count)
        if not args.report:
            baseline=[(e,it) for e,it in entries if not it[4]]
            out['bestand']=optimize(m,baseline,budget,args.width)
    else:
        entries,report=catalog(m)
        budget=None
        out=dict(quelle='Theorie',abdeckung=report)
        if args.width==0 and not args.report:
            parser.error('Unbegrenzte Suche nur mit --plan')
    if not args.report:
        out.update(optimize(m,entries,budget,args.width))
    print(json.dumps(out,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
