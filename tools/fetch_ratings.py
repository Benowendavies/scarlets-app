"""All-club results from ESPN by month, for the Elo ratings. usage: fetch_ratings.py OUT.json [YYYYMM first month]"""
import json,sys,os,datetime as dt,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fetch_espn import get
out=sys.argv[1]; first=sys.argv[2] if len(sys.argv)>2 else '202209'
LG=(270557,271937,272073,267979,270559)
old=json.load(open(out)) if os.path.exists(out) else {}
y,m=int(first[:4]),int(first[4:]); now=dt.date.today(); ms=[]
while (y,m)<=(now.year,now.month): ms.append(f'{y}{m:02d}'); y,m=(y+1,1) if m==12 else (y,m+1)
ms=[q for q in ms if q[4:] not in('07','08')]
def f(a):
    l,q=a; r=[]
    for e in get(f'https://site.api.espn.com/apis/site/v2/sports/rugby/{l}/scoreboard?dates={q}&limit=100',2).get('events',[]):
        c=e['competitions'][0]
        if not c['status']['type'].get('completed'): continue
        h=[x for x in c['competitors'] if x['homeAway']=='home'][0]; a=[x for x in c['competitors'] if x['homeAway']=='away'][0]
        r.append((e['id'],[e['date'],l,h['team']['id'],h['team']['displayName'],int(h['score']),a['team']['id'],a['team']['displayName'],int(a['score']),bool(c.get('neutralSite'))]))
    return r
with cf.ThreadPoolExecutor(8) as x:
    for r in x.map(f,[(l,q) for l in LG for q in ms]): old.update(dict(r))
json.dump(old,open(out,'w')); print(len(old),'results')
