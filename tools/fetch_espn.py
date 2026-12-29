"""Download ESPN match summaries for every Scarlets match. usage: fetch_espn.py OUTDIR [first_season_end_year]"""
import json,sys,os,re,time,gzip,urllib.request,concurrent.futures as cf
TEAM=25966; LG=(270557,271937,272073,236461)
def get(u,n=3):
    for i in range(n):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u.replace('http:','https:'),headers={'User-Agent':'Mozilla/5.0'}),timeout=25)
            return json.load(r)
        except Exception as e: err=e; time.sleep(1+i)
    return {'error':str(err)}
def ev(a):
    l,y=a; d=get(f'https://sports.core.api.espn.com/v2/sports/rugby/leagues/{l}/seasons/{y}/teams/{TEAM}/events?limit=100',2)
    return l,y,[re.search(r'events/(\d+)',i['$ref'])[1] for i in d.get('items',[])],d.get('error')
if __name__=='__main__':
    out=sys.argv[1]; first=int(sys.argv[2]) if len(sys.argv)>2 else 2007
    os.makedirs(out+'/sum',exist_ok=True)
    idx={}
    p=out+'/events.json'
    if os.path.exists(p): idx=json.load(open(p))
    with cf.ThreadPoolExecutor(6) as x:
        for l,y,ids,e in x.map(ev,[(l,y) for l in LG for y in range(first,time.gmtime().tm_year+2)]):
            print(l,y,len(ids),e or '')
            for i in ids: idx[i]=[l,y]
    json.dump(idx,open(p,'w'))
    def one(i):
        f=f'{out}/sum/{i}.json'
        if os.path.exists(f) and first==2007: return 0
        d=get(f'https://site.api.espn.com/apis/site/v2/sports/rugby/{idx[i][0]}/summary?event={i}')
        if 'header' in d:
            for k in('news','standings','headToHeadGames','lastFiveGames'): d.pop(k,None)
            json.dump(d,open(f,'w'))
        else: print('fail',i,str(d)[:80])
    t0=time.time()
    with cf.ThreadPoolExecutor(8) as x: list(x.map(one,[i for i in idx if idx[i][1]>=first]))
    print(len(idx),'events',round(time.time()-t0),'s')
