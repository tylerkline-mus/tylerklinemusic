from look import *
sh=[]
for mi,(d,F) in enumerate(M):
    for s in d['shows']: sh.append((d,F,s))
for k in map(int,sys.argv[1:]):
    d,F,s=sh[k-1];f=lambda z:float(np.median([g(z) for g in F]));e={}
    for x in d['notes']:
        r=x['q']-s['q']
        if -1.6<=r<3.1: e.setdefault(round(r,2),[]).append('VP'[x['part']]+('~' if x['tied'] else '')+('g' if x['grace'] else '')+str(int(x['m'])))
    print(k,'bar',s['bar'],' '.join(f"{q}[{f(d['sec'](s['q']+q)):.2f}]:{','.join(v)}" for q,v in sorted(e.items())))
