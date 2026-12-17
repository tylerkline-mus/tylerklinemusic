"""Where every bar starts in the recording, written into work/project.json as bars: [number, showing, movement, seconds, fingerprint of its music].
python3 bars.py [marks.json]   Tyler's checked markers are fixed points. Reels and score updates both use this."""
import sys,hashlib
from lib import *
def prints(d):
    """one fingerprint per bar, in playing order: pitches and rhythm only, so a new layout doesn't change it"""
    e=[b[1] for b in d['bars'][1:]]+[d['length']];o=[]
    N=sorted((round(x['q'],3),x['part'],round(x['m'],2),round(x['d'],3),x['grace']) for x in d['notes']);import bisect;Q=[n[0] for n in N]
    for (num,q,rep),q1 in zip(d['bars'],e):
        i,j=bisect.bisect_left(Q,q-1e-3),bisect.bisect_left(Q,q1-1e-3);o.append(hashlib.md5(repr((round(q1-q,3),[(round(n[0]-q,2),)+n[1:] for n in N[i:j]])).encode()).hexdigest()[:8])
    return o
if __name__=='__main__':
    from refine import *
    P=json.load(open('work/project.json'));K=json.load(open(sys.argv[1])) if len(sys.argv)>1 else None
    T=K['m'] if K and len(K['m'])==len(P['sys']) else [s['t'] for s in P['sys']];B=[];k0=0
    for mi,mv in enumerate(movements()):
        d=load(mv['xml'],mv.get('repeats',REP),mv.get('bars'));F=[run(d,L2,2048,mv['start'],mv['end'],*c)[0] for c in CF[:5]];f=lambda q:float(np.median([r(d['sec'](q)) for r in F]))
        n=len(d['shows']);aq=[s['q'] for s in d['shows']];at_=T[k0:k0+n];k0+=n
        off=[a-f(q) for a,q in zip(at_,aq)];est=lambda q:f(q)+float(np.interp(q,aq,off))
        ev={}
        for x in d['notes']:
            if not x['tied'] and x['on'] and not x['grace']: ev.setdefault(round(x['q'],3),[]).append(x)
        qs=sorted(ev);fp=prints(d);row=[]
        for (num,q,rep),h in zip(d['bars'],fp):
            j=[i for i,a in enumerate(aq) if abs(a-q)<1e-3]
            if j: t=at_[j[0]]
            else:
                e0=est(q);E=[e for e in qs if abs(e-q)<=4.6];X,Y,W=[],[],[]
                for e in E:
                    tt,v=at(ev[e],est(e),.16,.16);X.append(e-q);Y.append(tt);W.append(min(v,3)/(1+abs(e-q)/2))
                t=e0
                if len(X)>=4:
                    X,Y,W=map(np.array,(X,Y,W));w=W
                    for _ in range(12): c=np.polyfit(X,Y,1,w=np.sqrt(w));w=W/(1+((Y-np.polyval(c,X))/.05)**2)
                    if abs(c[1]-e0)<.3 and c[0]>0: t=float(c[1])
                if round(q,3) in ev:
                    tt,v=at(ev[round(q,3)],t,.12,.12)
                    if v>1.2: t=tt
            row.append([num,rep,mi,round(float(t),2),h])
        for a,b in zip(row,row[1:]): b[3]=max(b[3],round(a[3]+.05,2))
        B+=row
    P['bars']=B;P['cfg']=C;json.dump(P,open('work/project.json','w'),separators=(',',':'));print(len(B),'bars')
