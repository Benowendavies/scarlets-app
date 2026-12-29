"""Official Scarlets fixtures/results. usage: fetch_official.py OUT.json [first_start_year]"""
import sys,re,json,time,os,urllib.request,datetime as dt,concurrent.futures as cf
from bs4 import BeautifulSoup
out=sys.argv[1]; first=int(sys.argv[2]) if len(sys.argv)>2 else 2006
def f(y):
    h='';err='empty page'
    for k in range(3):
        try:
            h=urllib.request.urlopen(urllib.request.Request(f'https://www.scarlets.wales/fixtures/?season={y}-{y+1}',headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}),timeout=40).read().decode('utf8','replace'); break
        except Exception as e: err=e;time.sleep(3)
    s=BeautifulSoup(h,'lxml'); R={}
    for tr in s.find_all('tr'):
        c=[x.get_text(' ',strip=True) for x in tr.find_all('td')]
        m=re.search(r'(\d\d) ([A-Z]{3}) (\d{4}) KO (\d\d:\d\d)',tr.get_text(' ',strip=True)); g=re.search(r'GC (\d\d:\d\d)',tr.get_text(' ',strip=True))
        if not m: continue
        d=dt.datetime.strptime(' '.join(m.groups()[:3]).title(),'%d %b %Y').date().isoformat()
        R[d]=dict(d=d,ko=(g or [0,m[4]])[1],cells=c[1:])
    return y,list(R.values()),(h and '' or str(err))
if __name__=='__main__':
    old=json.load(open(out)) if os.path.exists(out) else {}
    with cf.ThreadPoolExecutor(3) as x:
        for y,r,e in x.map(f,range(first,time.gmtime().tm_year+(time.gmtime().tm_mon>6))):
            print(y,len(r),e,r[-1] if r else '')
            if r: old[str(y)]=r
    json.dump(old,open(out,'w'))
