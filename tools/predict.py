"""Win chances for upcoming fixtures: Elo from all-club results + bookmaker odds. usage: predict.py RAWDIR OUTDIR"""
import sys,os,re,json,math,html,time,datetime as dt,urllib.request,statistics as st
raw,out=sys.argv[1:3]; ME='25966'
R=sorted(json.load(open(raw+'/results.json')).values()); today=dt.date.today().isoformat()
def run(K,HA,sc=400,score_from='2024-08'):
    E={};L=[];n=0;S=[]
    for d,l,h,hn,hs,a,an,as_,neu in R:
        eh,ea=E.get(h,1500),E.get(a,1500); x=eh-ea+(0 if neu else HA); p=1/(1+10**(-x/sc)); y=1 if hs>as_ else .5 if hs==as_ else 0
        if d>score_from: L.append((p-y)**2)
        if ME in(h,a): S.append((d,h,a,p if h==ME else 1-p,y if h==ME else 1-y))
        k=K*(1+math.log1p(abs(hs-as_))/2); E[h]=eh+k*(y-p); E[a]=ea-k*(y-p)
    return sum(L)/len(L),E,S,len(L)
b=min((run(K,H)[0],K,H) for K in(8,12,16,20,26) for H in(30,45,60,75,90)); brier,E,S,n=run(b[1],b[2])
rec=[s for s in S if s[0]>'2024-08' and s[4]!=.5]; hit=sum((s[3]>.5)==(s[4]==1) for s in rec)
print('Elo K,HA',b[1:],'brier',round(brier,4),'on',n,'; Scarlets picks right',hit,'of',len(rec),'rating',round(E[ME]))
NM={}
for r in R: NM[r[2]]=r[3]; NM[r[5]]=r[6]
sys.argv=['build','x','y']; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'build.py')).read()
ns={}; exec('import re,unicodedata\n'+src[src.index('def norm('):src.index('NAMES=')],ns); team=ns['team']
KE={team(v):k for k,v in NM.items() if team(v)}
# bookmaker odds
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}),timeout=30).read().decode('utf8','replace')
    except Exception as e: print('odds fetch failed',u,e); return ''
B='https://www.sportytrader.com'; links=set()
for u in('/en/odds/rugby/','/en/odds/rugby/europe/pro-12-60787/','/en/odds/rugby/europe/european-rugby-challenge-cup-knockout-stage-81420/','/en/odds/rugby/europe/european-rugby-champions-cup-47432/'):
    links|=set(re.findall(r'/en/odds/[a-z0-9\-]*scarlets[a-z0-9\-]*-\d+/',get(B+u)))
odds={}
from bs4 import BeautifulSoup
for l in links:
    h=get(B+l); s=BeautifulSoup(h,'lxml'); [x.decompose() for x in s(['script','style'])]; t=s.get_text(' | ',strip=True)
    m=re.search(r'\| (\d\d)/(\d\d)/(\d{4}) \|',t); i=t.find('Full Time Result'); j=min([z for z in(t.find('Draw No Bet',i),t.find('Half-time',i),t.find('Handicap',i)) if z>0] or [i+2500])
    if not m or i<0: continue
    T=[tuple(map(float,x)) for x in re.findall(r'(\d+\.\d\d) \| (\d+\.\d\d) \| (\d+\.\d\d)',t[i:j])]
    if not T: continue
    q=[[1/x/sum(1/z for z in r) for x in r] for r in T]; p=[st.mean(c) for c in zip(*q)]; home=l.split('/odds/')[1].startswith('scarlets')
    hc=re.search(r'Handicap ([+-]?\d+\.?\d*) \|',t[j:])
    odds[f'{m[3]}-{m[2]}-{m[1]}']=dict(w=round((p[0] if home else p[2])*100),dr=round(p[1]*100),l=100-round((p[0] if home else p[2])*100)-round(p[1]*100),n=len(T),best=[max(r[0 if home else 2] for r in T),max(r[1] for r in T),max(r[2 if home else 0] for r in T)],line=(float(hc[1])*(1 if home else -1)) if hc else None,url=B+l)
print('odds',odds)
M=json.load(open(out+'/matches.json')); hp=out+'/odds-log.json'; log=json.load(open(hp)) if os.path.exists(hp) else []
U=[]
for m in M:
    if 'f' in m or m['d']<today: continue
    k=KE.get(m['o']); u=dict(id=m['id'])
    if k:
        x=E[ME]-E[k]+({'H':b[2],'A':-b[2]}.get(m['v'],0)); u['m']=round(100/(1+10**(-x/400))); u['e']=[round(E[ME]),round(E[k])]
    o=odds.get(m['d'])
    if o: u['o']=dict(o,at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes'))
    else:
        prev=[z for z in log if z['id']==m['id'] and z.get('o')]
        if prev: u['o']=prev[-1]['o']
    e=dict(id=m['id'],day=today,m=u.get('m'),b=(u.get('o') or {}).get('w'),o=u.get('o')); log=[z for z in log if not(z['id']==m['id'] and z['day']==today)]+[e]; U.append(u)
open(hp,'w').write('[\n'+',\n'.join(json.dumps(z,separators=(',',':')) for z in log)+'\n]\n')
nm=[(round(E[KE[k]]),k) for k in KE if any(r[0]>'2026-08' and KE[k] in(r[2],r[5]) and r[1]==270557 for r in R)]
json.dump(dict(up=U,acc=[hit,len(rec)],brier=round(brier,3),n=n,k=b[1],ha=b[2],ratings=sorted(nm,reverse=True)),open(out+'/predict.json','w'),separators=(',',':'))
print(U[:4]); print(sorted(nm,reverse=True))
