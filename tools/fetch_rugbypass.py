"""Collect Scarlets match pages from RugbyPass. usage: fetch_rugbypass.py OUTDIR [max_seconds] [--refresh id,id]"""
import json,sys,os,re,time,html,urllib.request,concurrent.futures as cf
out=sys.argv[1]; os.makedirs(out+'/g',exist_ok=True); limit=int(sys.argv[2]) if len(sys.argv)>2 else 90
B='https://www.rugbypass.com'; dec=json.JSONDecoder()
def get(u):
    for i in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}),timeout=30)
            return r.read().decode('utf8','replace')
        except Exception as e: err=e; time.sleep(2*(i+1))
    print('fail',u,err); return ''
def blobs(h):
    o={}
    for n in('game','stats','lastFiveGames'):
        for m in re.finditer(r'\b'+n+r'\s*[:=]\s*(?=[\[{])',h):
            try: v,e=dec.raw_decode(h[m.end():])
            except Exception: continue
            if e>1500: o[n]=v; break
    return o
def slim(b):
    s=b.get('stats') or {}
    return {'game':b['game'],'stats':{k:s.get(k) for k in('keyEvents','teamStats','substitutions','playerStats','standings','headToHead','winProbability','attackRadar','defenceRadar','gameCards')},
      'last':[ (x.get('game') or x) for x in (b.get('lastFiveGames') or [])]}
def grab(i,uri):
    f=f'{out}/g/{i}.json'
    if os.path.exists(f):
        o=json.load(open(f))
        if o['game'].get('finished'): return o
    b=blobs(get(f'{B}/live/{uri}/?g={i}'))
    if 'game' not in b: return None
    if str(b['game'].get('id'))!=str(i): print('id mismatch',i,b['game'].get('id')); return None
    o=slim(b); json.dump(o,open(f,'w')); return o
if __name__=='__main__':
    t0=time.time(); h=get(B+'/teams/scarlets/fixtures-results')
    todo={i:u for u,i in re.findall(r'/live/([a-z0-9\-]*scarlets[a-z0-9\-]*)/\?g=(\d+)',html.unescape(h))}; done=set()
    while time.time()-t0<limit:
        batch=[(i,u) for i,u in todo.items() if i not in done][:12]
        if not batch: break
        with cf.ThreadPoolExecutor(4) as x: rs=list(x.map(lambda a:grab(*a),batch))
        for (i,u),o in zip(batch,rs):
            done.add(i)
            for g in (o or {}).get('last',[]):
                n=(g.get('basePath') or '').strip('/').split('/')[-1]
                if 'scarlets' in n and str(g.get('id')) not in todo: todo[str(g['id'])]=n
    print('known',len(todo),'done',len(done),round(time.time()-t0),'s')
