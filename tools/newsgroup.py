"""Put articles about the same event together and choose which one leads. WalesOnline leads only when nobody else has the story."""
import re,datetime as dt,unicodedata,collections,math
FIRST=['Scarlets','BBC','Nation.Cymru','Swansea Bay News','Herald.Wales','Llanelli Standard','Sky Sports','The Rugby Paper','Planet Rugby','RugbyPass']; LAST=['Yahoo Sport','WalesOnline']
rank=lambda s:FIRST.index(s) if s in FIRST else 100+LAST.index(s) if s in LAST else 50
def fold(t): return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',re.sub(r"['’]s\b|['’‘]",'',t.lower()).replace('artificial intelligence','ai')).encode('ascii','ignore').decode()).strip()
STOP=set('a an and are as at be been but by for from get gets has have he her his how i in into is it its of off on or our out over that the their them they this to up us v vs was we what when where who why will with after ahead before against back more new now first day week season game match rugby union united championship urc bkt challenge cup scarlets scarlet llanelli parc y wales welsh club side team player players star stars says say said look looks set next big massive home away win wins loss defeat ready return returns face faces boxing festive derby west east december january february march april may june july august september october november sign signs signing signed loan deal joins forward back row rower prop hooker international'.split())
RESULT=re.compile(r"\b\d{1,3} ?[-–] ?\d{1,3}\b|\b(beat|beats|beaten|thrash|sink|sweep|swept|shut out|overcome|overpowered|topple|scrape|hat ?-?trick|defeated|defeat|put welsh|draw a blank|on top as|on the rampage|recap|can.?t live|one-sided|winless|victory|edge|hammer|stun|grind out|get past)\b",re.I)
SIDE=re.compile(r"\b(ratings|winners and losers|reflects|critical|reaction|says|under pressure|spiralling|message|positive despite|tickets?|hospitality|flashback|what.?s on|under-?20s|u1[89]s|u20s|young star|thunder)\b",re.I)
NAMED=re.compile(r"\bname(s|d)? (side|team|xv)|\bteam news|\brecalled|\bstars? return|\binternationals return|\bstars return|makes? \w+ (\w+ )?changes|\bis back for|\bset for return|\bweapon back|\bannounce team|\bline up for\b",re.I)
DEAL=re.compile(r"\b(sign|signs|signed|signing|loan|joins|bring in|bolster|off to scarlets|announce \w+ (loan )?signing)\b",re.I); RUMOUR=re.compile(r"\b(close in|closing in|linked|target|eye|eyeing|set to sign|interest)\b",re.I)
def group(N,matches):
    T=[dt.datetime.fromisoformat(n['d']) for n in N]; F=[fold(n['t']) for n in N]; W=[{w for w in f.split() if w not in STOP and len(w)>1} for f in F]
    df=collections.Counter(w for ws in W for w in ws); idf=lambda w:math.log((len(N)+1)/df[w])
    # the match, if any, that each article reports on or names the team for
    ev=[]
    for n,t,f in zip(N,T,F):
        e=None
        if not SIDE.search(n['t']):
            for m in matches:
                try: k=dt.datetime.fromisoformat(m['d']+'T'+(m.get('ko') or '15:00'))
                except ValueError: continue
                h=(t-k).total_seconds()/3600; opp=fold(m['o'].replace('-',' ')).split()[0]; about=opp in f.split() or opp.rstrip('s') in f.split()
                if 'f' in m and -16<h<72 and RESULT.search(n['t']) and (about or n['s']=='Scarlets' or 'winless' in f): e=('result',m['id'])
                elif -100<h<1 and NAMED.search(n['t']) and (about or n['s'] in('Scarlets','WalesOnline','BBC','Swansea Bay News')): e=('team',m['id'])
                if e: break
        ev.append(e)
    deal=[bool(DEAL.search(n['t'])) and not RUMOUR.search(n['t']) for n in N]; par=list(range(len(N)))
    def top(i):
        while par[i]!=i: i=par[i]
        return i
    def same(i,j):
        gap=abs((T[i]-T[j]).total_seconds())/3600
        if F[i]==F[j] and gap<96: return True
        if ev[i] or ev[j]: return ev[i]==ev[j]
        if SIDE.search(N[i]['t']) or SIDE.search(N[j]['t']): return False
        both=W[i]&W[j]
        if deal[i] and deal[j] and gap<96: return bool(both-{'leinster','ospreys','dragons','cardiff','munster','ulster','connacht'})
        if deal[i]!=deal[j] or gap>72 or N[i]['s']==N[j]['s']: return False
        s=sum(map(idf,both)); return len(both)>=2 and s/max(1e-9,min(sum(map(idf,W[i])),sum(map(idf,W[j]))))>.5
    for i in range(len(N)):
        for j in range(i):
            if same(i,j): par[top(i)]=top(j)
    # "Scarlets announce loan signing" with no name: goes with the only signing announced that day
    size=collections.Counter(top(i) for i in range(len(N)))
    for i in range(len(N)):
        if deal[i] and size[top(i)]==1 and N[i]['s']!='Scarlets' and re.search(r'\b(announce|confirm|complete|sign)s?\b',F[i]):
            c={top(j) for j in range(len(N)) if j!=i and deal[j] and size[top(j)]>1 and abs((T[i]-T[j]).total_seconds())<12*3600}
            if len(c)==1 and not {w for w in re.findall(r"(?<!^)(?<![:.] )\b[A-Z][a-z]+",N[i]['t']) if w.lower() not in STOP}: par[i]=c.pop()
    G=collections.defaultdict(list)
    for i in range(len(N)): G[top(i)].append(i)
    out=[]
    for g in G.values():
        g.sort(key=lambda i:(rank(N[i]['s']),-T[i].timestamp())); a=dict(N[g[0]])
        if g[1:]: a['also']=[N[i] for i in g[1:]]
        out.append(a)
    return sorted(out,key=lambda n:n['d'],reverse=True)
