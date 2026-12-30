"""Collect Scarlets headlines. usage: news.py CLUB.json DATADIR
Club articles, two direct feeds and Google News searches (which carry BBC, WalesOnline, Planet Rugby and others). Keeps 30 days in DATADIR/news.json."""
import sys,os,re,json,html,time,datetime as dt,urllib.request,urllib.parse,unicodedata,concurrent.futures as cf
from email.utils import parsedate_to_datetime
club,data=sys.argv[1:3]; NOW=dt.datetime.now(dt.timezone.utc); DAYS=30
# outlets we trust, by domain. Anything else in the search results (spam copies, betting sites) is dropped.
OK={'bbc.co.uk':'BBC','bbc.com':'BBC','walesonline.co.uk':'WalesOnline','nation.cymru':'Nation.Cymru','herald.wales':'Herald.Wales','swanseabaynews.com':'Swansea Bay News','llanellistandard.com':'Llanelli Standard','carmarthenshirenewsonline.com':'Carmarthenshire News','westerntelegraph.co.uk':'Western Telegraph','southwalesguardian.co.uk':'South Wales Guardian','wales247.co.uk':'Wales 247','itv.com':'ITV','s4c.cymru':'S4C','golwg.360.cymru':'Golwg360','theguardian.com':'The Guardian','telegraph.co.uk':'The Telegraph','thetimes.com':'The Times','independent.co.uk':'The Independent','skysports.com':'Sky Sports','tntsports.co.uk':'TNT Sports','espn.co.uk':'ESPN','espn.com':'ESPN','planetrugby.com':'Planet Rugby','rugbypass.com':'RugbyPass','rugbyworld.com':'Rugby World','ruck.co.uk':'Ruck','therugbypaper.co.uk':'The Rugby Paper','talkingrugbyunion.co.uk':'Talking Rugby Union','readrugbyunion.com':'Read Rugby Union','unitedrugby.com':'URC','epcrugby.com':'EPCR','wru.wales':'WRU','ospreysrugby.com':'Ospreys','cardiffrugby.wales':'Cardiff Rugby','dragonsrfc.wales':'Dragons','munsterrugby.ie':'Munster','leinsterrugby.ie':'Leinster','ulsterrugby.com':'Ulster','connachtrugby.ie':'Connacht','glasgowwarriors.org':'Glasgow Warriors','edinburghrugby.org':'Edinburgh','rte.ie':'RTÉ','irishtimes.com':'The Irish Times','independent.ie':'Irish Independent','irishexaminer.com':'Irish Examiner','irishmirror.ie':'Irish Mirror','sportsjoe.ie':'SportsJOE','balls.ie':'Balls.ie','the42.ie':'The 42','uk.sports.yahoo.com':'Yahoo Sport'}
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; RSS reader)'}),timeout=25).read().decode('utf8','replace')
        except Exception as e: err=e; time.sleep(2*(i+1))
    print('NEWS FAIL',urllib.parse.urlsplit(u).netloc,err); return ''
def items(x):
    for i in re.findall(r'<item>(.*?)</item>',x,re.S):
        t=lambda k:html.unescape(re.sub(r'<!\[CDATA\[|\]\]>','',(re.search(rf'<{k}\b[^>]*>(.*?)</{k}>',i,re.S) or ['',''])[1])).strip()
        m=re.search(r'<source url="([^"]+)"',i)
        try: d=parsedate_to_datetime(t('pubDate')).astimezone(dt.timezone.utc)
        except Exception: continue
        yield d,re.sub(r'\s+',' ',re.sub('<[^>]+>','',t('title'))),t('link'),m and m[1],t('source')
def outlet(u):
    h=(urllib.parse.urlsplit(u).hostname or '').removeprefix('www.')
    while h:
        if h in OK: return OK[h]
        h=h.partition('.')[2]
def fold(s): return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()).strip()
season=NOW.year if NOW.month>=7 else NOW.year-1
try: squad={fold(p['n']) for p in json.load(open(data+'/players.json')) if str(season) in (p.get('s') or {})}
except Exception: squad=set()
squad={n for n in squad if ' ' in n}
NAME=re.compile(r"\b(scarlets|sgarlets|llanelli rfc|parc y scarlets)\b",re.I)
JUNK=re.compile(r"\b(odds|bet|betting|tips|bookies|summary|match stats|commentary|live stream|how to watch|tv channel|fixtures|h2h|predictions?|livestreams?|listen|listen live|statistics|related matches|live rugby|latest news and match coverage|tables)\b|stats:|radio (5|wales|cymru)|- live$|\[|^scarlets( rugby)?$|^[\w ]+ vs?\.? [\w ]+$|\|",re.I)
def wanted(t):
    f=' '+fold(t)+' '; return len(f.split())>3 and not JUNK.search(t) and bool(NAME.search(t) or any(' '+n+' ' in f for n in squad))
G=lambda q:'https://news.google.com/rss/search?'+urllib.parse.urlencode(dict(q=q,hl='en-GB',gl='GB',ceid='GB:en'))
S=lambda *a:'Scarlets rugby ('+' OR '.join('site:'+x for x in a)+f') when:{DAYS}d'
Q=[G('"Scarlets" rugby when:14d'),G('"Scarlets" rygbi when:30d'),G(S('bbc.co.uk','bbc.com')),G(S('walesonline.co.uk')),G(S('planetrugby.com','rugbypass.com')),G(S('skysports.com','theguardian.com','telegraph.co.uk','independent.co.uk','itv.com')),
   G(S('nation.cymru','herald.wales','swanseabaynews.com','llanellistandard.com','wales247.co.uk','carmarthenshirenewsonline.com')),G(S('therugbypaper.co.uk','talkingrugbyunion.co.uk','ruck.co.uk','rugbyworld.com')),G(S('unitedrugby.com','wru.wales','epcrugby.com'))]
D=[('https://nation.cymru/feed.xml','Nation.Cymru'),('https://www.rugbyworld.com/tag/scarlets/feed','Rugby World')]
new=[]
if os.path.exists(club): new+=[dict(n,s='Scarlets') for n in json.load(open(club))]
with cf.ThreadPoolExecutor(4) as ex: pages=list(ex.map(get,[u for u,_ in D]+Q))
stamp=lambda d:d.strftime('%Y-%m-%dT%H:%M')
for (u,s),x in zip(D,pages): new+=[dict(d=stamp(d),t=t,u=l,s=s) for d,t,l,_,_ in items(x) if wanted(t)]
for x in pages[len(D):]:
    for d,t,l,src,nm in items(x):
        s=outlet(src or '')
        if nm and t.endswith(' - '+nm): t=t[:-len(nm)-3].strip()
        if s and wanted(t): new.append(dict(d=stamp(d),t=t,u=l,s=s))
try: old=json.load(open(data+'/news.json'))
except Exception: old=[]
old=[dict(d=v['d'],t=v['t'],u=v['u'],s=v.get('s','Scarlets')) for n in old for v in [n]+n.get('also',[])]   # open up earlier groups
old=[n for n in old if n['s']=='Scarlets' or wanted(n['t'])]
lo=stamp(NOW-dt.timedelta(days=DAYS)); hi=stamp(NOW+dt.timedelta(hours=2)); seen=set(); out=[]
for n in new+old:   # direct links first, so they win over the Google copy
    k=(n['s'],fold(n['t']))
    if k in seen or not n['u'].startswith('https://') or not lo<=n['d']<=hi: continue
    seen.add(k); out.append({a:n[a] for a in 'dtus'})
from newsgroup import group
try: ms=json.load(open(data+'/matches.json'))
except Exception: ms=[]
total=len(out); out=group(out,ms)[:200]
if out: json.dump(out,open(data+'/news.json','w'),ensure_ascii=False,separators=(',',':'))
from collections import Counter; print('NEWS',total,'articles,',len(out),'stories',dict(Counter(n['s'] for n in out).most_common()))
