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
    T=K['m'] if K and len(K['m'])==len(P['sys']) else [s['t'] for s in P['sys']];B=[];k0=0;dev=[]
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
        # every note start: a path through the real attacks that stays close to the shape of the matching, pinned at his markers
        bt=[r[3] for r in row];bq=[b[1] for b in d['bars']];fb=[f(q) for q in bq];EV=[q for q in qs if round(f(q),2) is not None]
        def guess(q):
            i=max(0,min(len(bq)-1,int(np.searchsorted(bq,q+1e-6))-1));t0=bt[i]
            if i+1<len(bq): fr=(q-bq[i])/(bq[i+1]-bq[i]);g=(f(q)-fb[i])/max(1e-6,fb[i+1]-fb[i]);return t0+(bt[i+1]-t0)*float(np.clip(.5*fr+.5*g,0,1))
            return t0+f(q)-fb[i]
        pin={round(q,3):t for q,t in zip(aq,at_)};G=[guess(q) for q in EV];R_=int(.95*fps);off_=np.arange(-R_,R_+1,2)/fps;step=off_[1]-off_[0];cost=None;back=[];FL=N.shape[1]-1
        def sounding(xs,c): # how present each pitch is around c, 0 to 1, against its own surroundings
            a=max(0,int((c-2.2)*fps));z=min(FL,int((c+3.4)*fps));o=0
            for x in xs:
                k=int(round(2*(x['m']-LO)));e=Q[max(0,k-1):k+2,a:z].max(0);l,h=np.percentile(e,25),np.percentile(e,96);o=o+np.clip((e-l)/max(h-l,.25),0,1)
            return a,o/len(xs)
        cumP=None
        for j,q in enumerate(EV):
            xs=ev[q];T_=G[j]+off_;i=np.clip((T_*fps).astype(int),0,FL);v=val(xs);a,pr=sounding(xs,G[j]);cs=np.concatenate([[0],np.cumsum(pr)])
            S=lambda t:np.interp(t*fps-a,np.arange(len(cs)),cs)
            rise=(S(T_+.13)-S(T_+.01))/(.12*fps)-(S(T_-.02)-S(T_-.14))/(.12*fps) # silent before, sounding after
            e=-.8*np.minimum(v[i],3)-2.2*np.clip(rise,-.5,1)+.5*(off_/.55)**2
            if round(q,3) in pin: e=e+60*np.maximum(0,np.abs(T_-pin[round(q,3)])-.03)
            if cost is None: cost=e;back.append(None)
            else:
                g=max(.04,G[j]-G[j-1]);D=off_[None,:]-off_[:,None];w=np.where(g+D<.025,50,.9*np.log(np.maximum(g+D,.02)/g)**2+.6*D**2)
                # the note before should be sounding for most of the time it's given
                t0=(G[j-1]+off_)[:,None];t1=T_[None,:];u=np.minimum(t1,t0+.6);w=w-3*((cumP(u)-cumP(t0))/fps-.45*(u-t0))
                c=cost[:,None]+w;k=c.argmin(0);back.append(k);cost=c[k,np.arange(len(off_))]+e
            cumP=(lambda a,cs:lambda t:np.interp(t*fps-a,np.arange(len(cs)),cs))(a,cs)
        k=int(cost.argmin());tt=[0]*len(EV)
        for j in range(len(EV)-1,-1,-1):
            tt[j]=float(G[j]+off_[k]);k=int(back[j][k]) if back[j] is not None else k
        for i,r in enumerate(row): # a bar that opens on a rest or a held note: from the notes around it
            if not any(abs(a-bq[i])<1e-3 for a in aq) and not any(abs(q-bq[i])<1e-3 for q in EV) and EV[0]<bq[i]<EV[-1]: r[3]=round(float(np.interp(bq[i],EV,tt)),2)
        for i,r in enumerate(row):
            q0=bq[i];q1=bq[i+1] if i+1<len(bq) else d['length'];n_=[(round((q-q0)/(q1-q0),4),round(t,3)) for q,t in zip(EV,tt) if q0-1e-6<=q<q1-1e-6]
            if n_ and n_[0][0]<.001 and not any(abs(a-q0)<1e-3 for a in aq): r[3]=round(n_[0][1],2)
            r.append(n_)
            dev+=[(t-(r[3]+(( row[i+1][3] if i+1<len(row) else r[3]+3)-r[3])*fr),r[0]) for fr,t in n_]
        B+=row
    P['bars']=B;P['cfg']=C;json.dump(P,open('work/project.json','w'),separators=(',',':'));v=np.abs([a for a,_ in dev]);print(len(B),'bars',len(v),'notes; off the even spread by: half under %.2f, one in ten over %.2f, most %.2f'%(np.median(v),np.percentile(v,90),v.max()))
