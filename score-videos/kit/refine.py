from align import *
from scipy.signal import find_peaks
H=256;CQ=np.abs(librosa.cqt(y,sr=sr,hop_length=H,fmin=librosa.midi_to_hz(LO+TU),n_bins=NH,bins_per_octave=24,tuning=0,filter_scale=.5)).astype('f');Q=np.log1p(CQ/np.percentile(CQ,55));fps=sr/H
g=4;N=np.zeros_like(Q);N[:,g:-g]=np.maximum(0,Q[:,2*g:]-Q[:,:-2*g]);flux=N.sum(0);flux/=np.percentile(flux,99.5)
pk,_=find_peaks(flux,height=.16,distance=int(.08*fps),prominence=.08);json.dump([[round(p/fps,3),1] for p in pk],open('onsets.json','w'));print(len(pk),'onsets')
L2=feats(2048)
def val(xs):
    b=[int(round(2*(x['m']-LO)))+o for x in xs for o in(-1,0,1)]+[int(round(2*(x['m']-LO+12)))+o for x in xs for o in(0,)]
    return N[[k for k in b if 0<=k<NH]].mean(0)/ (N.mean()*4)+.25*flux
def at(xs,t,lo=.28,hi=.28):
    i=max(0,int((t-lo)*fps));s=val(xs)[i:int((t+hi)*fps)];w=1-.35*(np.abs(np.arange(len(s))/fps-lo)/max(lo,hi));j=int(np.argmax(s*w));return (i+j)/fps,float(s[j])
out=[];base=0
for mi,mv in enumerate(movements()):
    d=load(mv['xml'],mv.get('repeats',REP),mv.get('bars'));R=[run(d,L2,2048,mv['start'],mv['end'],*c)[0] for c in CF[:5]];f=lambda s:float(np.median([r(s) for r in R]))
    ev={}
    for x in d['notes']:
        if not x['tied'] and x['on'] and not x['grace']: ev.setdefault(round(x['q'],3),[]).append(x)
    for k,s in enumerate(d['shows']):
        q=s['q'];E=[e for e in ev if abs(e-q)<=9];X=[];Y=[];W=[]
        for e in E:
            t,v=at(ev[e],f(d['sec'](e)));X.append(d['sec'](e)-d['sec'](q));Y.append(t);W.append(min(v,3)/(1+abs(e-q)/4))
        X,Y,W=map(np.array,(X,Y,W))
        for _ in range(12):
            ok_=np.isfinite(X)&np.isfinite(Y)&np.isfinite(W)&(W>0);X,Y,W=X[ok_],Y[ok_],W[ok_]  # a note with no sound to measure
            try: c=np.polyfit(X,Y,1,w=np.sqrt(W));r=Y-np.polyval(c,X);w=W/(1+(r/.05)**2);c=np.polyfit(X,Y,1,w=np.sqrt(w))
            except Exception: c=np.array([1.,np.nan]);w=W
            W=w if _==11 else W
            Yp=np.polyval(c,X)
        t0=f(d['sec'](q));p=float(np.polyval(c,0));p=p if np.isfinite(p) else t0;res=float(np.median(np.abs(Y-Yp))) if len(Y) and np.isfinite(Yp).all() else 9.;key=round(q,3)
        allq=[x for x in d['notes'] if abs(x['q']-q)<.01];held=any(x['tied'] for x in allq)
        if key in ev: sn,st=at(ev[key],t0,.3,.3);kind='note'
        else: sn,st=p,0;kind='held' if held else 'rest'
        gr=[x for x in allq if x['grace']]
        al=[r(d['sec'](q)) for r in R];out.append(dict(show=len(out)+1,mov=mi,first=k==0,sys=base+s['sys'],bar=s['bar'],rep=s['rep'],t0=t0,fit=p,snap=sn,st=st,kind=kind,res=res,sp=max(al)-min(al)))
        print(len(out),s['bar'],'R' if s['rep'] else ' ',kind,'match %.2f fit %.2f snap %.2f  d %+.2f str %.1f pace %.2f res %.3f'%(t0,p,sn,sn-p,st,c[0],res),'grace' if gr else '','<<<' if abs(sn-p)>.1 or abs(p-t0)>.25 else '')
    base+=0 if mv.get('bars') else d['nsys']
json.dump(out,open('ref.json','w'))
