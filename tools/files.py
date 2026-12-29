"""List every file the app keeps for offline use."""
import os,json
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','site')
L=sorted(os.path.relpath(os.path.join(d,f),S).replace(os.sep,'/') for d,_,fs in os.walk(S) for f in fs)
L=[f for f in L if f.split('/')[0] in('data','img','fonts','icons') and f!='data/odds-log.json']
json.dump(L,open(os.path.join(S,'files.json'),'w'))
