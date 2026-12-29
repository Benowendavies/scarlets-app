"""Refresh the live season. usage: update.py SITEDIR   (SITEDIR/data holds the published data files; raw downloads go to SITEDIR/raw)"""
import sys,os,subprocess,datetime as dt,json,re,html,urllib.request,time,shutil
site=os.path.abspath(sys.argv[1]); T=os.path.dirname(os.path.abspath(__file__)); raw,data=site+'/raw',site+'/data'
n=dt.date.today(); y=n.year if n.month>=7 else n.year-1
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf8','replace')
        except Exception as e: err=e; time.sleep(4*(i+1))
    print('FAIL',u,err); return ''
before={m['id']:m for m in json.load(open(data+'/matches.json'))}; bak=site+'/backup'; shutil.rmtree(bak,ignore_errors=True); shutil.copytree(data,bak)
os.makedirs(raw+'/wiki',exist_ok=True); os.makedirs(raw+'/espn',exist_ok=True); os.makedirs(raw+'/rp',exist_ok=True)
h=get(f'https://en.wikipedia.org/wiki/{y}%E2%80%93{(y+1)%100:02d}_Scarlets_season')
if len(h)>50000: open(f'{raw}/wiki/{y}-Scarlets.html','w').write(h)
elif not os.path.exists(f'{raw}/wiki/{y}-Scarlets.html'): open(f'{raw}/wiki/{y}-Scarlets.html','w').write('<div class="mw-parser-output"></div>'); print('no Wikipedia page for',y,'- tables and scorers will be missing')
def run(*a):
    r=subprocess.run([sys.executable,*a],cwd=site,capture_output=True,text=True); print('--',os.path.basename(a[0]),'rc',r.returncode); print((r.stdout+r.stderr)[-1500:]); return r.returncode
run(T+'/fetch_official.py',raw+'/official.json',str(y)); run(T+'/fetch_espn.py',raw+'/espn',str(y+1)); run(T+'/fetch_rugbypass.py',raw+'/rp','75')
for f in os.listdir(raw+'/rp/g'):   # keep only this season's detail
    g=json.load(open(f'{raw}/rp/g/{f}'))['game']
    if g['date'][:10]<f'{y}-07-15': os.remove(f'{raw}/rp/g/{f}')
bad=run(T+'/build.py',raw,data,'--live')
now=json.load(open(data+'/matches.json'))
if bad or len(now)<len(before)-12: shutil.rmtree(data); shutil.copytree(bak,data); sys.exit('BUILD FAILED - published data restored, publish nothing')
if not os.path.exists(raw+'/results.json') or True: run(T+'/fetch_ratings.py',raw+'/results.json')
run(T+'/predict.py',raw,data)
try:
    P=json.loads(get('https://www.scarlets.wales/wp-json/wp/v2/article?per_page=40&orderby=date&order=desc&_fields=date,link,title,content')); P=[p for p in P if '/cy/' not in p['link'] and 'lang=cy' not in p['link']]; P.sort(key=lambda p:p['date'],reverse=True)
    N=[dict(d=p['date'][:16],t=html.unescape(re.sub('<[^>]+>','',p['title']['rendered'])),u=p['link']) for p in P]
    json.dump(N,open(raw+'/club.json','w'),ensure_ascii=False)
    from collections import Counter
    dor=Counter(' '.join(m) for p in P for m in re.findall(r"Scarlets [Dd]irector of [Rr]ugby ([A-Z][\w'’-]+) ([A-Z][\w'’-]+)",re.sub('<[^>]+>',' ',p['content']['rendered']))).most_common(1)
    if dor and dor[0][1]>1:   # Wikipedia's season page only lists head coach and chairman
        S=json.load(open(data+'/seasons.json')); L=[s for s in S if s['y']==y]
        if L: L[0]['facts']=[['Director of rugby',dor[0][0]]]+[f for f in L[0].get('facts',[]) if f[0]!='Director of rugby']; json.dump(S,open(data+'/seasons.json','w'),ensure_ascii=False,separators=(',',':'))
    TN=[p for p in P if re.search(r'team news|team (to|named|for)|line-?up|side to face|xv|changes',p['title']['rendered'],re.I)][:3]
    TN=[p for p in TN if (n-dt.date.fromisoformat(p['date'][:10])).days<6]
    for p in TN: print('TEAM NEWS?',p['date'],p['link']); print(re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',p['content']['rendered'])))[:1800])
except Exception as e: print('news failed',e)
run(T+'/news.py',raw+'/club.json',data)
up=[m for m in now if 'f' not in m]; new=[m for m in now if 'f' in m and 'f' not in before.get(m['id'],{'f':1})]
json.dump(dict(at=dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes'),season=y),open(data+'/meta.json','w'))
print('\nSUMMARY season',y,'| new results:',[(m['d'],m['o'],m['f'],m['a']) for m in new],'| next:',up[0] if up else None,'| lineup published:',bool(up and up[0].get('lu')))
print('PUBLISH: data/matches.json data/players.json data/seasons.json data/detail-%d.json data/predict.json data/odds-log.json data/news.json data/meta.json'%y)
