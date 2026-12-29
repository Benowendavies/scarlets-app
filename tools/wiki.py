"""Parse Wikipedia Scarlets season pages into matches, tables, player stats, transfers, season facts."""
import re,datetime as dt
from bs4 import BeautifulSoup
def tx(c):
    for x in c.select('sup.reference,style,.sortkey'): x.decompose()
    for b in c.find_all('br'): b.replace_with(' ')
    return re.sub(r'\s+',' ',re.sub(r'\[[^\]]{1,3}\]','',c.get_text('',strip=False))).strip()
def grid(t):
    """expand row/colspans"""
    out=[];carry={}
    for r in t.find_all('tr'):
        row=[];ci=0;cells=r.find_all(['td','th'],recursive=False);k=0
        while k<len(cells) or ci in carry:
            if ci in carry:
                v,n=carry[ci]; row.append(v)
                if n>1: carry[ci]=(v,n-1)
                else: del carry[ci]
                ci+=1; continue
            c=cells[k];k+=1; v=tx(c)
            def num(a):
                m=re.match(r'\d+',c.get(a) or '1'); return int(m[0]) if m else 1
            for _ in range(num('colspan')):
                row.append(v)
                if num('rowspan')>1: carry[ci]=(v,num('rowspan')-1)
                ci+=1
        out.append(row)
    return out
def pdate(s):
    m=re.search(r'(\d{1,2}) (\w+) (\d{4})',s)
    return dt.datetime.strptime(' '.join(m.groups()),'%d %B %Y').date().isoformat() if m else None
def comp(h):
    h=h.lower()
    if 'friendl' in h or 'pre-season' in h: return 'friendly'
    if 'rainbow' in h: return 'rainbow'
    if 'challenge' in h: return 'challenge'
    if 'champions cup' in h: return 'champions'
    if 'heineken' in h: return 'heineken'
    if 'edf' in h or 'anglo-welsh' in h or 'lv' in h: return 'angwelsh'
    if any(k in h.replace('pro 1','pro1') for k in('celtic league','magners','pro12','pro14','united rugby','rabodirect','pro 12','league')): return 'league'
    return None
def n(x):
    m=re.match(r'\d+',x.replace(',','')); return int(m[0]) if m else 0
def parse(html,year):
    s=BeautifulSoup(html,'lxml'); b=s.select_one('.mw-parser-output')
    R=dict(year=year,matches=[],tables=[],players=[],transfers=dict(out=[],loan=[],**{'in':[]}),facts=[])
    ib=b.select_one('.infobox')
    if ib:
        for r in ib.find_all('tr'):
            a,d=r.find('th'),r.find('td')
            if a and d:
                for x in d.find_all('br'): x.replace_with('; ')
                v=tx(d)
                if '←' not in v: R['facts'].append([tx(a),v])
    h2=h3=''
    for e in b.find_all(['h2','h3','h4','table']):
        if e.name=='h2': h2=tx(e);h3='';continue
        if e.name[0]=='h': h3=tx(e);continue
        if e.find_parent('table') or 'wikitable' not in (e.get('class') or []): continue
        flags=[(c.find('img') or {}).get('alt') or '' for r in e.find_all('tr') for c in [r.find_all(['td','th'])[1:2]] for c in (c or [BeautifulSoup('<i></i>','lxml')])]
        g=grid(e)
        if not g: continue
        hd=[x.lower() for x in g[0]]
        if 'opponents' in hd and 'date' in hd:
            ix={k:i for i,k in enumerate(hd)}
            def col(r,*ks):
                for k in ks:
                    for q,i in ix.items():
                        if q.startswith(k) and i<len(r): return r[i]
                return ''
            for r in g[1:]:
                d=pdate(col(r,'date'))
                if not d: continue
                res=col(r,'result'); m=re.search(r'(\d+)\s*[–\-]\s*(\d+)',res)
                R['matches'].append(dict(d=d,o=col(r,'opponents'),v=(col(r,'h / a','h/a','venue') or '?')[:1].upper(),res=res,f=int(m[1]) if m else None,a=int(m[2]) if m else None,
                    comp=comp(h2) or h2,rnd=col(r,'round'),scr=col(r,'scorers'),att=n(col(r,'attendance')) or None,pos=col(r,'table position','pool position')))
        elif hd[:2] in(['pos','team'],) or hd[0].startswith('team') or (hd[0]=='pos' and hd[1].startswith('team')):
            i0=[i for i,x in enumerate(hd) if x.startswith('team')][0]; rows=[]
            H=['Pos' if x=='pos' else ('Team' if i==i0 else g[0][i]) for i,x in enumerate(hd)]
            for r in g[1:]:
                if len(r)>=8 and re.match(r'\d+$',r[i0+1] or ''): rows.append(r[:len(H)])
            keep=[i for i,x in enumerate(H) if not x.lower().startswith('qualif')]
            if rows: R['tables'].append(dict(comp=comp(h2) or h2,title=h3,head=[H[i] for i in keep],rows=[[r[i] if i<len(r) else '' for i in keep] for r in rows]))
        elif 'name' in hd and 'total' in hd:
            comps=[];[comps.append(x) for x in g[0] if x not in comps]
            for k,r in enumerate(g[2:]):
                if len(r)<len(hd)-2 or not r[1] or r[1].lower() in('name','player','total'): continue
                p=dict(n=re.sub(r'\s*\((c|vc)\)','',r[1]).strip(' †*'),pos=r[0],nat=flags[k+2] if k+2<len(flags) else '',c={})
                for i,x in enumerate(hd):
                    if x in('pos.','pos','name'): continue
                    if x=='discipline': p.setdefault('disc',[]).append(n(r[i]) if i<len(r) else 0)
                    else: p['c'].setdefault(g[0][i],[]).append(r[i] if i<len(r) else '0')
                R['players'].append(p)
        elif any(x.startswith('pos') for x in hd) and 'name' in hd and ('from' in hd or 'to' in hd):
            k='in' if h3.lower()=='in' else 'loan' if 'loan' in h3.lower() else ('in' if 'from' in hd and 'to' not in hd else 'out')
            i,j=hd.index('name'),hd.index('from' if 'from' in hd else 'to'); q=[z for z,x in enumerate(hd) if x.startswith('pos')][0]
            for r in g[1:]:
                if len(r)>max(i,j): R['transfers'][k].append([r[q],r[i],r[j]])
    return R
if __name__=='__main__':
    import sys,glob,collections
    opp=collections.Counter()
    for f in sorted(glob.glob(sys.argv[1]+'/*.html')):
        y=int(re.search(r'(\d{4})-',f)[1]); r=parse(open(f).read(),y)
        c=collections.Counter(m['comp'] for m in r['matches']); opp.update(m['o'] for m in r['matches'])
        print(y,dict(c),'unplayed',sum(m['f'] is None for m in r['matches']),'tables',len(r['tables']),'players',len(r['players']),'apps0',sum(sum(n(q) for q in re.findall(r'\d+',list(p['c'].values())[-1][0])) for p in r['players']),{k:len(v) for k,v in r['transfers'].items()})
    print(opp)
