"""Merge all sources into the page's data files. usage: build.py RAWDIR OUTDIR [--live]   (--live: rebuild only the seasons present in RAWDIR, keep the rest)"""
import sys,os,re,json,glob,unicodedata,collections,datetime as dt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import wiki
raw,out=sys.argv[1:3]; LIVE='--live' in sys.argv; os.makedirs(out,exist_ok=True)
J=lambda p:json.load(open(p))
def norm(s): return re.sub(r'[^a-z ]','',unicodedata.normalize('NFKD',s.replace('-',' ').replace('’',"'")).encode('ascii','ignore').decode().lower()).strip()
TEAMS=[('ospreys','Ospreys','ospreys'),('ulster','Ulster','ulster'),('leinster','Leinster','leinster'),('munster','Munster','munster'),('edinburgh','Edinburgh','edinburgh'),('cardiff','Cardiff','cardiff'),('dragons','Dragons','dragons'),('connacht','Connacht','connacht'),('glasgow','Glasgow Warriors','glasgow'),('zebre','Zebre Parma','zebre'),('benetton','Benetton','benetton|treviso'),('bath','Bath','bath'),('leicester','Leicester Tigers','leicester'),('londonirish','London Irish','london irish'),('exeter','Exeter Chiefs','exeter'),('saracens','Saracens','saracens'),('toulon','Toulon','toulon'),('harlequins','Harlequins','harlequins'),('northampton','Northampton Saints','northampton'),('sharks','Sharks','sharks'),('sale','Sale Sharks','^sale'),('clermont','Clermont Auvergne','clermont'),('gloucester','Gloucester','gloucester'),('kings','Southern Kings','kings'),('cheetahs','Cheetahs','cheetahs'),('lions','Lions','lions'),('bulls','Bulls','^(vodacom )?bulls|blue bulls'),('stormers','Stormers','stormers'),('bristol','Bristol Bears','bristol'),('bayonne','Bayonne','bayonn'),('wasps','Wasps','wasps'),('brive','Brive','brive'),('aironi','Aironi','aironi'),('castres','Castres','castres'),('racing','Racing 92','racing 92|racing metro|racing'),('worcester','Worcester Warriors','worcester'),('border','Border Reivers','border'),('toulouse','Toulouse','toulous'),('leeds','Leeds Carnegie','leeds|yorkshire'),('barbarians','Barbarians','barbarian'),('stade','Stade Français','stade fran|paris'),('perpignan','Perpignan','perpignan'),('londonwelsh','London Welsh','london welsh'),('bordeaux','Bordeaux Bègles','bordeaux'),('blacklion','Black Lion','black lion'),('carmarthen','Carmarthen Quins','carmarthen'),('newcastle','Newcastle Red Bulls','newcastle'),('neath','Neath','neath'),('rotherham','Rotherham Titans','rotherham'),('narbonne','Narbonne','narbonne'),('jersey','Jersey Reds','jersey'),('bedford','Bedford Blues','bedford'),('select','Scarlets Premiership Select','premiership select|premier.* select'),('larochelle','La Rochelle','rochel'),('nottingham','Nottingham','nottingham'),('vannes','Vannes','vannes'),('llandovery','Llandovery','llandovery'),('pau','Pau','^pau|section paloise'),('lyon','Lyon','lyon'),('biarritz','Biarritz','biarritz'),('agen','Agen','^(su )?agen'),('bourgoin','Bourgoin','bourgoin'),('colomiers','Colomiers','colomiers'),('calvisano','Calvisano','calvisano'),('pontypridd','Pontypridd','pontypridd'),('ebbwvale','Ebbw Vale','ebbw vale'),('swansea','Swansea RFC','^swansea'),('newport','Newport RFC','^newport( rfc)?$'),('pontypool','Pontypool','pontypool'),('crosskeys','Cross Keys','cross keys'),('bridgend','Bridgend','bridgend'),('narberth','Narberth','narberth'),('whitland','Whitland','whitland'),('dunvant','Dunvant','dunvant')]
ORDER=sorted(TEAMS,key=lambda t:t[0] not in('newcastle','narbonne'))
def team(name):
    q=norm(name)
    for k,n,p in ORDER:
        if k=='sharks' and 'sale' in q: continue
        if re.search(p,q): return k
    return None
NAMES={k:n for k,n,_ in TEAMS}
LEAGUE={**{y:'Celtic League' for y in range(2001,2006)},**{y:'Magners League' for y in range(2006,2011)},2011:'RaboDirect Pro12',2012:'RaboDirect Pro12',2013:'RaboDirect Pro12',**{y:'Guinness Pro12' for y in(2014,2015,2016)},**{y:'Guinness Pro14' for y in(2017,2018,2019,2020)},**{y:'United Rugby Championship' for y in range(2021,2040)}}
CN={'challenge':'Challenge Cup','champions':'Champions Cup','heineken':'Heineken Cup','angwelsh':'Anglo-Welsh Cup','rainbow':'Rainbow Cup','friendly':'Friendly'}
def cname(c,y): return LEAGUE[y] if c=='league' else CN.get(c,c)
day=lambda s:dt.date.fromisoformat(s)
SCHED=[]; warn=[]
DFIX={(2010,'2011-12-18'):'2010-12-18',(2014,'2013-09-20'):'2014-09-20'}
# ---------- sources
W={}
for f in glob.glob(raw+'/wiki/*.html'):
    y=int(re.match(r'\d{4}',os.path.basename(f))[0]); W[y]=wiki.parse(open(f).read(),y)
OFF=J(raw+'/official.json'); IDX=J(raw+'/espn/events.json'); ESP={}
for i in IDX:
    p=f'{raw}/espn/sum/{i}.json'
    if not os.path.exists(p): continue
    d=J(p); k=d['header']['competitions'][0]; c={t['team']['id']:t for t in k['competitors']}
    if '25966' not in c: continue
    me=c.pop('25966'); o=next(iter(c.values()))
    ESP[i]=dict(id=i,d=k['date'][:10],iso=k['date'],o=team(o['team']['displayName']),f=int(me.get('score') or 0),a=int(o.get('score') or 0),v='N' if k.get('neutralSite') else 'H' if me['homeAway']=='home' else 'A',done=bool(k['status']['type'].get('completed')) and k['status']['type'].get('name')!='STATUS_POSTPONED',lg=IDX[i][0],raw=d,ht=[(x.get('linescores') or [{}])[0].get('displayValue') for x in(me,o)])
RPG={}
for f in glob.glob(raw+'/rp/g/*.json'):
    g=J(f); q=g['game']; h=team(q['homeTeam']['name']) or 'scarlets'; a=team(q['awayTeam']['name']) or 'scarlets'
    side='home' if 'carlets' in q['homeTeam']['name'] else 'away'
    RPG[str(q['id'])]=dict(id=str(q['id']),d=q['date'][:10],iso=q['date'],o=a if side=='home' else h,side=side,g=g,done=q.get('finished'))
def near(pool,d,o,days=2,f=None,a=None):
    c=[e for e in pool if e['o']==o and abs((day(e['d'])-day(d)).days)<=days]
    return min(c,key=lambda e:abs((day(e['d'])-day(d)).days)) if c else None
ES,RS=list(ESP.values()),list(RPG.values())
# ---------- matches: official list is the spine, Wikipedia adds competition/scorers, plus any it misses
M=[]
for y in sorted(set(W)|{int(q) for q in OFF}):
    used=set(); wm=[dict(m,o0=m['o'],o=team(m['o']),d=DFIX.get((y,m['d']),m['d'])) for m in W.get(y,{}).get('matches',[])]
    for r in OFF.get(str(y),[]):
        c=r['cells']; si=[i for i,x in enumerate(c) if re.fullmatch(r'\d+ ?- ?\d+|V|v|P ?- ?P|C ?- ?C',x)]
        if not si: warn.append(f'official row {y} {c}'); continue
        i=si[0]; L,R=' '.join(c[:i]),' '.join(c[i+1:i+3]); home='carlets' in L and 'elect' not in L; o=team(R if home else L)
        if not o: warn.append(f'team? {y} {c}'); continue
        s=re.match(r'(\d+) ?- ?(\d+)',c[i]); f=a=None
        if s: f,a=(int(s[1]),int(s[2])) if home else (int(s[2]),int(s[1]))
        att=[int(x) for x in c[i+1:] if re.fullmatch(r'\d{3,6}',x)]
        m=dict(s=y,d=r['d'],ko=r['ko'],o=o,v='H' if home else 'A',f=f,a=a,att=att[0] if att else None,offc=c[-1])
        cand=[(abs((day(x['d'])-day(m['d'])).days),j) for j,x in enumerate(wm) if j not in used and x['o']==o and (x['d']==m['d'] or (x['f'],x['a'])==(f,a) and f is not None or abs((day(x['d'])-day(m['d'])).days)<=9)]
        if cand:
            j=min(cand)[1]; used.add(j); x=wm[j]; m.update(comp=x['comp'],rnd=x['rnd'],scr=x['scr'],v='N' if x['v']=='N' else m['v'],pos=x['pos'],wf=(x['f'],x['a']),wd=x['d']); m['att']=x['att'] or m['att']
        else: m['comp']='friendly' if 'riendl' in c[-1] or (day(m['d']).month in(8,) and y==2006) else None
        M.append(m)
    for j,x in enumerate(wm):
        if j in used or not x['o']: continue
        if x['f'] is None and not near(ES,x['d'],x['o'],1) and day(x['d'])<dt.date.today(): continue
        m=dict(s=y,d=x['d'],ko=None,o=x['o'],v=x['v'],f=x['f'],a=x['a'],att=x['att'],comp=x['comp'],rnd=x['rnd'],scr=x['scr'],pos=x['pos'],only='wiki'); M.append(m)
LG={270557:'league',272073:'challenge',236461:'angwelsh'}
seenE=set()
for m in M:
    e=near(ES,m['d'],m['o'],2)
    if e: seenE.add(e['id']); m['e']=e
    r=near(RS,m['d'],m['o'],2)
    if r: m['r']=r
    if e and m.get('comp') is None: m['comp']=LG.get(e['lg'],'heineken' if m['s']<2014 else 'champions')
    if e and e['done'] and m['f'] is None: m['f'],m['a']=e['f'],e['a']
    votes=collections.Counter(x for x in [(m['f'],m['a']) if m.get('only')!='wiki' else None,m.get('wf') or (m['f'],m['a']),(e['f'],e['a']) if e and e['done'] else None,(r['g']['game'][r['side']+'Team']['score'],r['g']['game'][('away' if r['side']=='home' else 'home')+'Team']['score']) if r and r['done'] else None] if x and x[0] is not None)
    if len(votes)>1:
        best=votes.most_common(1)[0]
        warn.append(f"score {m['d']} {m['o']} votes {dict(votes)} -> {best[0]}")
        if best[1]>1: m['f'],m['a']=best[0]
    elif votes and m['f'] is None: m['f'],m['a']=next(iter(votes))
for e in ES:
    if e['id'] in seenE or not e['done']: continue
    y=IDX[e['id']][1]-1
    if y not in W and str(y) not in OFF: continue
    if any(x['o']==e['o'] and (x['f'],x['a']) in((e['f'],e['a']),(e['a'],e['f'])) and x['s']==y for x in M): continue
    warn.append(f"espn-only {e['d']} {e['o']} {e['f']}-{e['a']}"); M.append(dict(s=y,d=e['d'],ko=None,o=e['o'],v=e['v'],f=e['f'],a=e['a'],att=None,comp=LG.get(e['lg'],'champions'),scr='',e=e))
today=dt.date.today().isoformat()
M=[m for m in M if not(m['f'] is None and m['d']<today)]
best={}
for m in M:
    if m['f']==0 and m['a']==0 and not m.get('e') and not m.get('scr'): continue   # cancelled
    k=(m['d'],m['o']); b=best.get(k)
    sc=(bool(m.get('scr')),bool(m.get('rnd')),m.get('only')!='wiki',-m['s'])
    if b is None or sc>b[0]: best[k]=(sc,m)
M=[b[1] for b in best.values()]
M.sort(key=lambda m:m['d'])
for m in M:
    if m['comp'] is None: warn.append(f"comp? {m['d']} {m['o']} {m.get('offc')}"); m['comp']='friendly'
    m['id']=m['d'].replace('-','')
# ---------- match detail
ST=['pts','t','tk','mt','car','met','cb','db','off','pas','ta','tw','tc','pc','yc','rc']
EM=dict(pts='points',t='tries',tk='tackles',mt='missedTackles',car='runs',met='metres',cb='cleanBreaks',db='defendersBeaten',off='offload',pas='passes',ta='tryAssists',tc='turnoversConceded',pc='penaltiesConceded',yc='yellowCards',rc='redCards')
RM=dict(pts='points',t='tries',tk='completed_tackles',mt='missed_tackles',car='carries',met='carries_metres',cb='clean_breaks',db='defenders_beaten',off='offloads',pas='passes',ta='try_assists',tw='turnovers_won',tc='turnovers_conceded',pc='penalties_conceded',yc='yellow_cards',rc='red_cards')
KIND={'try':'T','penalty try':'PT','conversion':'C','penalty goal':'P','penalty':'P','drop goal':'D','dropgoal':'D','drop-goal':'D','yellow card':'Y','red card':'R','yellow-card':'Y','red-card':'R','yellow':'Y','red':'R','penalty-try':'PT','second yellow card':'R'}
kinds=collections.Counter()
def espn_detail(e):
    R=e['raw'].get('rosters') or []; T={}
    for r in R:
        side='us' if r['team']['id']=='25966' else 'them'; L=[]
        for p in r.get('roster') or []:
            s={x['name']:float(x.get('value') or 0) for x in p.get('stats') or [] if x.get('name')}
            for x in p.get('stats') or []:
                if x.get('value') is None:
                    try: s[x['name']]=float(x.get('displayValue') or 0)
                    except ValueError: s[x['name']]=0
            act=sum(s.get(k,0) for k in('tackles','missedTackles','runs','passes','metres','points','penaltiesConceded','kicksFromHand','rucksWon','lineoutsWon'))
            no=int(re.sub(r'\D','',str(p.get('jersey') or '0')) or 0); start=bool(p.get('starter')) or 1<=no<=15
            L.append(dict(no=no,n=p['athlete']['displayName'],c=int(bool(p.get('captain'))),st=int(start),pl=int(start or bool(p.get('subbedIn')) or act>0),x=[int(s.get(EM.get(k,''),0)) for k in ST] if s else None,g=[int(s.get('conversionGoals',0)),int(s.get('penaltyGoals',0)),int(s.get('dropGoalsConverted',0))]))
        if L: T[side]=sorted(L,key=lambda p:p['no'])
    ev=[];SB={'sub':{},'pla':{}}
    for q in e['raw']['header']['competitions'][0].get('details') or []:
        t=(q['type'].get('text') or '').lower(); kinds[t]+=1
        if t in('substitute on','player substituted'):
            for x in q.get('participants') or []: SB[t[:3]][norm(x.get('athlete',{}).get('displayName') or '')]=int(re.match(r'\d+',q['clock'].get('displayValue') or '0')[0])
        if t in KIND:
            ps=[x.get('athlete',{}).get('displayName') for x in q.get('participants') or []]
            ev.append([int(re.match(r'\d+',q['clock'].get('displayValue') or '0')[0]),KIND[t],int(q.get('team',{}).get('id')=='25966'),(ps or [''])[0] or ''])
    for L in T.values():
        for p in L:
            w=norm(p['n'])
            if w in SB['sub'] and not p['st']: p['on']=SB['sub'][w]; p['pl']=1
            if w in SB['pla']: p['off']=SB['pla'][w]
    return T,ev
def rp_detail(r):
    q=r['g']['game']; s=r['g']['stats']; PS=((s.get('playerStats') or {}).get('stats') or {}); T={};ev=[]
    for side in('home','away'):
        us=side==r['side']; V=collections.defaultdict(dict)
        for k,key in RM.items():
            for x in PS.get(key) or [] if isinstance(PS.get(key),list) else []:
                if bool(x.get('home'))==(side=='home'): V[norm(x['name'])][k]=int(float(x.get('total') or 0))
        L=[]
        for p in q.get(side+'Players') or []:
            on=[z['minute'] for z in p.get('subEvents') or [] if z['type']=='sub-on']; off=[z['minute'] for z in p.get('subEvents') or [] if z['type']=='sub-off']; no=int(p['shirt'] or 0); st=int(no<=15); g=[0,0,0]
            for z in p.get('events') or []:
                kinds['rp '+z['type']]+=1; t=KIND.get(z['type'].lower())
                if t: ev.append([z['minute'] or 0,t,int(us),p['fname']])
                if t in('C','P','D'): g['CPD'.index(t)]+=1
            v=V.get(norm(p['fname']),{})
            L.append(dict(no=no,n=p['fname'],c=0,st=st,pl=int(bool(st or on or sum(v.values()))),on=on[0] if on else None,off=off[0] if off else None,ps=p.get('pos'),x=[v.get(k,0) for k in ST] if PS else None,g=g))
        if L: T['us' if us else 'them']=L
    ev.sort(key=lambda z:z[0]); return T,ev
WANT={'Possession':'Possession','Territory':'Territory','Carries':'Carries','Line Breaks':'Line breaks','Tackles':'Tackles made','Tackles Missed':'Tackles missed','Turnovers Won':'Turnovers won','Turnovers Lost':'Turnovers lost','Passes':'Passes','Penalties Conceded':'Penalties conceded','Scrum Win %':'Scrum success','Lineout Win %':'Lineout success','Total Kicks':'Kicks','Yellow Cards':'Yellow cards','Red Cards':'Red cards'}
def rp_team(r):
    ts=r['g']['stats'].get('teamStats') or {}; o=[];seen=set()
    for k,v in ts.items():
        if isinstance(v,list):
            for x in v:
                if x.get('title') in WANT and x['title'] not in seen and x.get('home') not in(None,''):
                    seen.add(x['title']); h,a=x['home'],x['away']; o.append([WANT[x['title']]]+([h,a] if r['side']=='home' else [a,h]))
    return sorted(o,key=lambda z:list(WANT.values()).index(z[0]))
def total(T):
    o=[]
    if all(T.get(s) and T[s][0].get('x') for s in('us','them')):
        for k,l in(('car','Carries'),('met','Metres made'),('cb','Line breaks'),('db','Defenders beaten'),('off','Offloads'),('pas','Passes'),('tk','Tackles made'),('mt','Tackles missed'),('tc','Turnovers lost'),('pc','Penalties conceded')):
            i=ST.index(k); a,b=[sum(p['x'][i] for p in T[s] if p['x']) for s in('us','them')]
            if a or b: o.append([l,str(a),str(b)])
    return o
D={}
for m in M:
    e,r=m.get('e'),m.get('r'); T,ev,ts={},[],[]
    if e: T,ev=espn_detail(e)
    if r:
        T2,ev2=rp_detail(r)
        if T2.get('us') and (len(T2['us'])>=20): 
            cap={norm(p['n']) for p in T.get('us',[])+T.get('them',[]) if p['c']}
            for s in T2.values():
                for p in s: p['c']=int(norm(p['n']) in cap)
            T=T2
        if len(ev2)>=len(ev): ev=ev2
        ts=rp_team(r); g=r['g']['game']; m['ref']=g.get('referee') or None; m['ven']=g.get('venue') or None
        if not m.get('rnd') and g.get('roundTitle') and m['comp']=='league': m['rnd']='Round '+str(g['roundTitle']) if str(g['roundTitle']).isdigit() else g['roundTitle']
    if not ts: ts=total(T)
    if e:
        m['ven']=m.get('ven') or (e['raw'].get('gameInfo',{}).get('venue') or {}).get('fullName'); 
        if e['ht'][0] is not None and e['done'] and e['ht']!=['0','0']: m['ht']=e['ht']
    m['T']=T
    if m['f'] is None: ev=[]
    d={}
    if T.get('us'): d['us']=T['us']
    if T.get('them'): d['them']=T['them']
    if ev: d['ev']=ev
    if ts and m['f'] is not None: d['ts']=ts
    if d: D[m['id']]=d
# ---------- players
P={}; bykey=collections.defaultdict(list)
ALIAS={'andrew fenby':'Andy Fenby','damian welch':'Damien Welch','jonathan edwards':'Johnathan Edwards','nick reynolds':'Nic Reynolds','rhys m thomas':'Rhys Thomas','steffan evans':'Steff Evans','mo schwalger':'Mahonri Schwalger','viliami iongi':'Viliame Iongi','tomas vallejos cinalli':'Tomás Vallejos','joseph powell':'Joseff Powell','james rheon':'Rheon James'}
def real(n,y):
    n=n.strip(' *†'); q=norm(n)
    if q in ALIAS: return ALIAS[q]
    if q=='carwyn jones' and y>=2024: return 'Carwyn Leggatt-Jones'
    if q=='daniel jones' and y==2015: return 'Dan Jones'
    if q=='daniel thomas' and y<2015: return 'Dan Thomas (flanker, 2011–14)'
    if q=='dan thomas' and y<2015: return 'Dan Thomas (flanker, 2011–14)'
    return n
def slug(n): return norm(n).replace(' ','-')
NICK={'mike':'michael','matt':'matthew','rob':'robert','sam':'samson','dan':'daniel','joe':'joseph','ben':'benjamin','steff':'steffan','josh':'joshua','alex':'alexander','ed':'edward','phil':'philip','tom':'thomas','will':'william','jon':'jonathan','nick':'nicholas','chris':'christopher','dai':'david','stephen':'steve','gary':'gareth','iestyn':'iestyn','rhys':'rhys','jac':'jac','manny':'emmanuel','tommy':'thomas'}
def fn(x): x=x.split()[0]; return NICK.get(x,x)
def find(name,y):
    name=real(name,y)
    q=norm(name)
    if not q: return None
    if slug(name) in P: return slug(name)
    w=re.sub(r' [a-z] ',' ',q).split()
    if '-'.join(w) in P: return '-'.join(w)
    c=[k for k,p in P.items() if norm(p['n']).split()[-1]==w[-1] and any(abs(int(s)-y)<=2 for s in p['s'])]
    e=[k for k in c if fn(norm(P[k]['n']))==fn(q)] or [k for k in c if (lambda a,b:a.startswith(b) or b.startswith(a))(norm(P[k]['n']).split()[0],w[0]) and min(len(w[0]),len(norm(P[k]['n']).split()[0]))>=1]
    return e[0] if len(e)==1 else None
def apps(s): return [int(x) for x in (re.findall(r'\d+',s)+['0','0'])[:2]]
LINE={2009}|set(range(2025,2060))
if LIVE:
    for p in J(out+'/players.json'):
        for f in('s','x'): p[f]={y:v for y,v in p.get(f,{}).items() if int(y) not in W}
        P[p.pop('k')]=p
for y in sorted(W):
    for p in W[y]['players']:
        p['n']=real(p['n'],y); k=slug(p['n']); q=P.setdefault(k,dict(n=p['n'],nat=p['nat'],s={}))
        if p['nat']: q['nat']=p['nat']
        q['pos']=p['pos'] or q.get('pos','')
        if y in LINE: q['s'].setdefault(str(y),None); continue
        cs=[(n,v) for n,v in p['c'].items() if n.lower()!='total']; tot=[v for n,v in p['c'].items() if n.lower()=='total']
        tv=tot[0] if tot else ['0']*6; a=apps(tv[0]); num=[wiki.n(x) for x in tv[1:6]]; num+=[0]*(5-len(num)); dc=(p.get('disc') or [0,0])[:2]
        if a[0]+a[1]==0 and not sum(num): 
            if not q['s']: P.pop(k)
            continue
        q['s'][str(y)]=a+num+(dc+[0,0])[:2]
unm=collections.Counter()
Y=collections.defaultdict(lambda:[0]*9); 
for m in M:
    if m['f'] is None or m['comp']=='friendly': 
        for p in (D.get(m['id'],{}).get('us') or []):
            k=find(p['n'],m['s']); p['k']=k
        continue
    for p in D.get(m['id'],{}).get('us') or []:
        k=find(p['n'],m['s'])
        if not k:
            k=slug(real(p['n'],m['s'])); P[k]=dict(n=real(p['n'],m['s']),nat='',pos=p.get('ps') or '',s={str(m['s']):None}); unm[(p['n'],m['s'])]+=1
        p['k']=k; q=P[k]
        if not p['pl']: continue
        x=p.get('x'); ag=q.setdefault('x',{}).setdefault(str(m['s']),[0]*(len(ST)+1)) if x else None
        if x:
            ag[0]+=1
            for i,v in enumerate(x): ag[i+1]+=v
        if m['s'] in LINE:
            z=Y[(k,m['s'])]; z[0 if p['st'] else 1]+=1
            ev=[w for w in D[m['id']].get('ev',[]) if w[2] and norm(w[3])==norm(p['n'])]; cnt=collections.Counter(w[1] for w in ev)
            vals=[cnt['T'],cnt['C'],cnt['P'],cnt['D']]
            if x and x[1]>cnt['T']: vals[0]=x[1]
            for i,g in enumerate(p['g']): vals[i+1]=max(vals[i+1],g)
            for i,v in enumerate(vals): z[2+i]+=v
            z[6]+=5*vals[0]+2*vals[1]+3*vals[2]+3*vals[3]
            z[7]+=max(cnt['Y'],x[14] if x else 0); z[8]+=max(cnt['R'],x[15] if x else 0)
for (k,y),z in Y.items(): P[k]['s'][str(y)]=z
# 2006-07: scorers text only (no published appearance table)
def scorers(t):
    o=[]
    for lab,body in re.findall(r'(Tries|Try|Conversions?|Penalties|Penalty|Drop goals?)\s*:\s*(.*?)(?=(?:Tries|Try|Conversions?|Penalties|Penalty|Drop goals?)\s*:|$)',t or ''):
        k='T' if lab[:3]=='Tri' or lab=='Try' else 'C' if lab[0]=='C' else 'D' if lab[0]=='D' else 'P'
        for w in re.sub(r"\d+\+?\d*'(?: ?[cm]\b)?",'',body).split(','):
            w=w.strip(' ,;');q=re.match(r"(.+?)\s*(?:\((\d+)\))?$",w)
            if q and re.search('[A-Za-z]{2}',w): o.append((k,q[1].strip(),int(q[2] or 1)))
    return o
S06=collections.defaultdict(lambda:[0]*4)
for m in M:
    if m['s']==2006 and m['comp']!='friendly':
        for k,n,c in scorers(m.get('scr')): S06[n]['TCPD'.index(k)]+=c
F06={'Daniel':'Darren Daniel','S. Jones':'Stephen Jones','Peel':'Dwayne Peel','Gav. Evans':'Gavin Evans','C. Thomas':'Ceiron Thomas','Easterby':'Simon Easterby','King':'Regan King','James':'Dafydd James','Afeaki':'Inoke Afeaki','B. Davies':'Barry Davies','N. Thomas':'Nathan Thomas','M. Jones':'Mark Jones','I. Thomas':'Iestyn Thomas','MacLeod':'Scott MacLeod','Popham':'Alix Popham','Stoddart':'Morgan Stoddart','G. Thomas':'Gavin Thomas','D. Jones':'Dafydd Jones','Bater':'James Bater','Rees':'Matthew Rees','L. Davies':'Liam Davies','Owens':'Ken Owens'}
for n,(t,c,pn,dg) in S06.items():
    if n=='Penalty try': continue
    n=F06.get(n,n); k=slug(n); q=P.setdefault(k,dict(n=n,nat='',s={})); q['s']['2006']=[None,None,t,c,pn,dg,5*t+2*c+3*pn+3*dg,None,None]
for k in list(P):
    P[k]['s']={y:v for y,v in P[k]['s'].items() if v}
    if not P[k]['s'] and not P[k].get('x'): P.pop(k)
print('kinds',dict(kinds)); print('unmatched to wiki',[u for u in unm.items() if u[0][1] not in(2026,)]); print(len(warn),'warnings'); print('\n'.join(warn))
# ---------- write
def strip(o): return {k:v for k,v in o.items() if v not in(None,'',[])}
rows=[strip(dict(id=m['id'],s=m['s'],d=m['d'],ko=m.get('ko') if m.get('ko')!='00:00' else None,c=m['comp'],cn=cname(m['comp'],m['s']),r=m.get('rnd'),o=m['o'],v=m['v'],f=m['f'],a=m['a'],ht=m.get('ht'),att=m.get('att'),ven=m.get('ven'),ref=m.get('ref'),sc=m.get('scr'),x=1 if m['id'] in D and m['f'] is not None else None,lu=1 if (D.get(m['id']) or {}).get('us') and m['f'] is None else None)) for m in M]
def dump(n,a): open(f'{out}/{n}','w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in a)+'\n]\n')
if LIVE:   # a source that failed today must not wipe what an earlier run had
    OLD={(m['d'],m['o']):m for m in J(out+'/matches.json')}
    for m in rows:
        for k,v in OLD.get((m['d'],m['o']),{}).items():
            if k in('r','sc','att','ven','ref','ht','ko') or (k in('c','cn') and v!=m.get('c') and m['c']=='friendly'): m.setdefault(k,v) if k not in('c','cn') else m.__setitem__(k,v)
    rows=[m for m in J(out+'/matches.json') if m['s'] not in W]+rows
dump('matches.json',rows)
by=collections.defaultdict(list)
for m in M:
    if m['id'] in D:
        d=D[m['id']]; z={'id':m['id']}
        for s in('us','them'):
            if d.get(s): z[s]=[[p['no'],p['n'],p['c'],p['st'],p['pl'],p.get('on'),p.get('off'),p.get('k') if s=='us' else None,p.get('x')] for p in d[s]]
        for k in('ev','ts'):
            if d.get(k): z[k]=d[k]
        by[m['s']].append(z)
for y,a in by.items(): dump(f'detail-{y}.json',a)
dump('players.json',[dict(k=k,**{a:b for a,b in p.items() if a in('n','nat','pos','s','x','pre') and (b or a=='s')}) for k,p in sorted(P.items(),key=lambda z:z[1]['n'])])
if RPG:   # live league table
    r=max((x for x in RPG.values() if ((x['g']['stats'].get('standings') or {}).get('standings') or None) and 'nited' in x['g']['game']['compTitle']),key=lambda x:x['d'],default=None); y=max(W)
    if r and r['d']>f'{y}-08':
        t=[[str(z['position']),NAMES.get(team(z['name']),z['name'])]+[str(z[k]) for k in('played','won','drawn','lost','pointsFor','pointsAgainst')]+[f"{z['pointsDifference']:+d}"]+[str(z[k]) for k in('triesFor','triesAgainst','tryBonusPoints','loosingBonusPoints','points')] for z in r['g']['stats']['standings']['standings']]
        W[y]['tables']=[dict(comp='league',title='Table',head='Pos Team Pld W D L PF PA PD TF TA TB LB Pts'.split(),rows=t)]+[q for q in W[y]['tables'] if q['comp']!='league' or 'hield' in q['title']]
if LIVE:
    for z in J(out+'/seasons.json'):
        w=W.get(z['y'])
        if w:
            for a,b in(('facts','facts'),('tables','tables')): w[a]=w[a] or z[b]
            have={q['comp'] for q in w['tables']}; w['tables']+=[q for q in z['tables'] if q['comp'] not in have]
            if not any(w['transfers'].values()): w['transfers']=z['tr']
dump('seasons.json',([z for z in J(out+'/seasons.json') if z['y'] not in W] if LIVE else [])+[dict(y=y,facts=W[y]['facts'],tables=W[y]['tables'],tr=W[y]['transfers']) for y in sorted(W)])
print('matches',len(rows),'played',sum('f' in r for r in rows),'detail',len(D),'players',len(P)); print({f:os.path.getsize(out+'/'+f)//1024 for f in sorted(os.listdir(out))})
for y in sorted(W): print(y,sum(1 for r in rows if r['s']==y and 'f' in r and r['c']!='friendly'),'comp', sum(1 for r in rows if r['s']==y and r.get('x')),'detail','apps/m',round(sum(sum([v or 0 for v in p['s'].get(str(y),[0,0])[:2]]) for p in P.values())/max(1,sum(1 for r in rows if r['s']==y and 'f' in r and r['c']!='friendly')),1), 'topT',sorted(((p['s'][str(y)][2],p['n']) for p in P.values() if str(y) in p['s']),reverse=True)[:2])
