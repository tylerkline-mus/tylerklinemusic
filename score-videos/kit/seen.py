"""python3 seen.py N t0 t1 ...: the sound as a picture, with the notes where the reel lights them"""
from look import *
B=json.load(open('work/project.json'))['bars'];a=list(map(float,sys.argv[1:]));segs=list(zip(a[::2],a[1::2]))
fig,ax=plt.subplots(len(segs),1,figsize=(26,6.2*len(segs)))
for A_,(t0,t1) in zip(np.atleast_1d(ax),segs):
    s=y[int((t0-1)*sr):int((t1+1)*sr)];c=np.abs(librosa.cqt(s,sr=sr,hop_length=128,fmin=librosa.midi_to_hz(LO+TU),n_bins=NH,bins_per_octave=24,filter_scale=.45));c=c[:,int(sr/128):-int(sr/128)]
    A_.imshow(np.log1p(c/np.percentile(c,65)),origin='lower',aspect='auto',cmap='Greys',extent=[t0,t1,LO-.25,LO+NB-.25]);A_.set_ylim(34,98);A_.set_xlim(t0,t1);A_.set_xticks(np.arange(np.ceil(t0*2)/2,t1,.5))
    for mi,(d,F) in enumerate(M):
        bq=[b[1] for b in d['bars']];R_=[b for b in B if b[2]==mi]
        for x in d['notes']:
            if x['tied'] or x['grace'] or not x['on']: continue
            i=int(np.searchsorted(bq,x['q']+1e-6))-1;q1=bq[i+1] if i+1<len(bq) else d['length'];f=round((x['q']-bq[i])/(q1-bq[i]),4);t=next((t for g,t in R_[i][5] if abs(g-f)<2e-4),None)
            if t is not None and t0<t<t1: A_.plot([t],[x['m']],'o',color='rb'[x['part']%2],ms=9,mfc='none',mew=2.4)
        for b in R_:
            if t0<b[3]<t1: A_.axvline(b[3],color='m',lw=1);A_.text(b[3],96,b[0],size=15,color='m')
plt.tight_layout();plt.savefig('seen.png',dpi=62)
