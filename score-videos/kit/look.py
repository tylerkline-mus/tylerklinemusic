from align import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
R=json.load(open('ref.json'));C2=C;H=256;CQ=np.abs(librosa.cqt(y,sr=sr,hop_length=H,fmin=librosa.midi_to_hz(LO+TU),n_bins=NH,bins_per_octave=24,tuning=0,filter_scale=.6)).astype('f');Q=np.log1p(CQ/np.percentile(CQ,60))
M=[]
L2=feats(2048)
for mv in movements():
    d=load(mv['xml'],mv.get('repeats',REP),mv.get('bars'));F=[run(d,L2,2048,mv['start'],mv['end'],*c)[0] for c in CF[:5]];M.append((d,F))
def pic(ks,fn,w=2.6):
    fig,ax=plt.subplots((len(ks)+2)//3,3,figsize=(30,5.2*((len(ks)+2)//3)))
    for a,k in zip(ax.flat,ks):
        r=R[k-1];d,F=M[r['mov']];f=lambda s:float(np.median([g(s) for g in F]));c=r['t0'];t0,t1=max(0,c-w),c+w;i0,i1=int(t0*sr/H),int(t1*sr/H);a.imshow(Q[:,i0:i1],origin='lower',aspect='auto',cmap='Greys',extent=[t0,t1,LO-.25,LO+NB-.25],vmax=np.percentile(Q[:,i0:i1],99.3))
        q0=d['shows'][k-1-sum(len(M[z][0]['shows']) for z in range(r['mov']))]['q']
        for x in d['notes']:
            if x['grace'] or abs(x['q']-q0)>14: continue
            s,e=f(d['sec'](x['q'])),f(d['sec'](x['q']+x['d']))
            if e<t0 or s>t1: continue
            col='rbgmcy'[x['part']%6];a.plot([s,e],[x['m']]*2,color=col,lw=3,alpha=.4)
            if not x['tied'] and x['on']: a.plot(s,x['m'],'o',color=col,ms=7)
        a.axvline(r['fit'],color='m',lw=2);a.axvline(r['snap'],color='c',lw=2,ls='--');a.set_title(f"{k}: bar {r['bar']} {r['kind']} fit(m) {r["fit"]:.2f} snap(c) {r['snap']:.2f}",size=17);a.set_xlim(t0,t1);a.set_ylim(C2.get('ylo',36),C2.get('yhi',96));a.set_xticks(np.arange(np.ceil(t0*2)/2,t1,.5));a.tick_params(labelsize=12)
    plt.tight_layout();plt.savefig(fn,dpi=62);plt.close()
def zoom(segs,fn,lo=34,hi=96):
    fig,ax=plt.subplots(len(segs),1,figsize=(26,6.4*len(segs)))
    for a,(t0,t1) in zip(np.atleast_1d(ax),segs):
        s=y[int(max(0,t0-1)*sr):int((t1+1)*sr)];c=np.abs(librosa.cqt(s,sr=sr,hop_length=128,fmin=librosa.midi_to_hz(LO+TU),n_bins=NH,bins_per_octave=24,filter_scale=.45));c=c[:,int(min(1,t0)*sr/128):-int(sr/128)]
        a.imshow(np.log1p(c/np.percentile(c,65)),origin='lower',aspect='auto',cmap='Greys',extent=[t0,t1,LO-.25,LO+NB-.25]);a.set_ylim(lo,hi);a.set_xticks(np.arange(np.ceil(t0*4)/4,t1,.25));a.grid(axis='x',alpha=.3)
    plt.tight_layout();plt.savefig(fn,dpi=60);plt.close()
if __name__=='__main__': # python3 look.py 1 2 3 ...  (turn numbers), eight to a picture
    v=list(map(int,sys.argv[1:])) or [r['show'] for r in R]
    for i in range(0,len(v),15): pic(v[i:i+15],f'look{i//15+1}.png')
