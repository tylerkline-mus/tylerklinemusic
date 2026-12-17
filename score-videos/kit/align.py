from lib import *
import sys,librosa
y,sr=librosa.load('mono.wav',sr=22050);LO=C.get('lo',26);NB=C.get('bins',80);TU=C.get('tuning',0);RING=set(C.get('ringing',[]));REP=C.get('repeats',True)
NH=NB*2
def feats(H):
    C=np.abs(librosa.cqt(y,sr=sr,hop_length=H,fmin=librosa.midi_to_hz(LO+TU),n_bins=NH,bins_per_octave=24,tuning=0))
    return np.log1p(C/np.percentile(C,55)).astype('f')
def fa(a,onw):
    X=a/(np.linalg.norm(a,axis=0)+4);O=np.maximum(0,np.diff(a,axis=1,prepend=a[:,:1]));O=O/(np.percentile(np.linalg.norm(O,axis=0),95)+1e-6)
    return np.vstack([X,onw*np.minimum(O,1)]).astype('f')
def fs(d,n,dt,onw,harm):
    P=np.zeros((NH,n),'f');O=np.zeros((NH,n),'f')
    for x in d['notes']:
        if x['grace']: continue
        a,b=d['sec'](x['q']),d['sec'](x['q']+x['d']);i=int(a/dt);j=max(i+1,int(b/dt))
        for h,w in harm:
            c=2*(x['m']-LO+12*np.log2(h))
            for k,f in ((int(np.floor(c+.5))-1,.35),(int(np.floor(c+.5)),1),(int(np.floor(c+.5))+1,.35)):
                if 0<=k<NH:
                    P[k,i:j]=np.maximum(P[k,i:j],w*f)
                    for u,g in enumerate((.5,.3,.2,.1) if x['part'] in RING else (.3,)):
                        if j+u<n: P[k,j+u]=max(P[k,j+u],w*f*g)
                    if not x['tied'] and x['on']: O[k,i:i+1]=np.maximum(O[k,i:i+1],w*f)
    return np.vstack([P/(np.linalg.norm(P,axis=0)+.15),onw*O*.5]).astype('f')
HA=((1,1),(2,.6),(3,.5),(4,.35),(5,.25));HB=((1,1),(2,.7),(3,.6),(4,.5),(5,.4),(6,.3))
def run(d,L,H,a,b,onw,res,harm,pen=.15):
    f0,f1=int(a*sr/H),int(b*sr/H);Xa=fa(L[:,f0:f1],onw);T=d['sec'](d['length']);n=int((f1-f0)*res);dt=T/n;Xs=fs(d,n,dt,onw,harm)
    D=((Xa**2).sum(0)[None]+(Xs**2).sum(0)[:,None]-2*Xs.T@Xa)
    c,wp=librosa.sequence.dtw(C=D,step_sizes_sigma=np.array([[1,1],[1,2],[2,1],[0,1],[1,0]]),weights_mul=np.array([1.5,2,2,1.4,1.4]),weights_add=np.array([0,0,0,pen,pen]),backtrack=True)
    wp=wp[::-1];us,ix=np.unique(wp[:,0]*dt,return_index=True);ai=(wp[:,1]+f0)*H/sr
    sp=np.diff(np.interp(np.arange(0,T,2),us,ai[ix]))/2
    return (lambda s:float(np.interp(s,us,ai[ix]))),c[-1,-1]/(f1-f0),sp
CF=[(.4,1,HA,.15),(0,1,HA,.15),(.9,1,HA,.15),(.4,.75,HB,.15),(.4,1.2,HB,.15),(.4,1,HA,.5)]
def nrep(x):
    import re;return len(re.findall(r'<repeat[^>]*backward',open(x).read().split('</part>')[0]))
if __name__=='__main__':
    L=feats(2048)
    if len(sys.argv)>1: # which repeats were played? lowest cost and steadiest pace wins
        for m in movements():
            n=nrep(m['xml'])
            for k in range(2**n):
                r=[bool(k>>i&1) for i in range(n)];d=load(m['xml'],r or True,m.get('bars'));f,c,sp=run(d,L,2048,m['start'],m['end'],.4,1,HA);print(m['name'],r,'cost %.4f'%c,'pace spread %.2f'%np.std(np.log(sp+.05)),'min %.2f max %.2f'%(sp.min(),sp.max()),flush=True)
        sys.exit()
    for m in movements():
        d=load(m['xml'],m.get('repeats',REP),m.get('bars'));R=[run(d,L,2048,m['start'],m['end'],*c) for c in CF]
        for i,s in enumerate(d['shows'],1):
            t=[r[0](d['sec'](s['q'])) for r in R];print(m['name'],i,'sys',s['sys'],'bar',s['bar'],'R' if s['rep'] else '',' '.join('%.2f'%x for x in t),'spread %.2f'%(max(t)-min(t)))
