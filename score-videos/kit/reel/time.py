from lib import *
C=json.load(open('cfg.json'));m=C['movements'][3];d=load(m['xml'],m.get('repeats'),m.get('bars'))
n=d['notes'];print(d['bars'][:3],n[0]);import librosa
bq={}
for x in n: bq.setdefault(str(x['bar']),[]).append(x['q'])
import xml.etree.ElementTree as ET
# bar starts in quarters
pos=0;bs={}
for e in ET.parse(m['xml']).getroot().find('part').findall('measure'):
    t=e.find('attributes/time')
    if t is not None: L=4*int(t.findtext('beats'))/int(t.findtext('beat-type'))
    b=int(e.get('number'))
    if 136<=b<=168: bs[b]=pos;pos+=L
bs[169]=pos;print(pos,d['length'],[(b,round(q,2)) for b,q in bs.items() if b>=149])
A={145:458.35,147:461.64,150:466.02,153:470.7,155:473.52,158:478.47,161:482.73,164:487.07}
ks=sorted(A)
for a,b in zip(ks,ks[1:]): print(a,b,'sec per eighth',round((A[b]-A[a])/(bs[b]-bs[a])/2,4))
# attacks by pitch
import soundfile as sf
y,sr=librosa.load('mono.wav',sr=22050,offset=462,duration=40);H=128
K=np.log1p(80*np.abs(librosa.cqt(y,sr=sr,hop_length=H,fmin=librosa.midi_to_hz(24),n_bins=84,filter_scale=.4))/1);N=np.maximum(0,K[:,6:]-K[:,:-6]);N=np.pad(N,((0,0),(3,3)))
T=462+np.arange(N.shape[1])*H/sr
bars=range(150,169);G={}
def occ(b,t,w): # sum of attack strength for the bar's notes
    s=0;c=0
    for x in n:
        if int(x['bar'])==b and not x['tied'] and not x['grace']:
            tt=t+(x['q']-bs[b])*2*w;i=np.searchsorted(T,tt);s+=N[int(x['m'])-24,max(0,i-2):i+3].max();c+=1
    return s/max(c,1)
# dynamic program: bar start times with bar length free between .85 and 1.3 of local
w0=.1545;cand={}
g=np.arange(465.8,498,.01);best=None;prev=None
for b in bars:
    Lb=(bs[b+1]-bs[b])*2;sc=np.full((len(g),),-1e9);bp=np.zeros(len(g),int)
    ws=np.arange(.138,.19,.002);V=np.array([[occ(b,t,w) for w in ws] for t in g[::1]]) if False else None
    cand[b]=Lb
json.dump(dict(bs=bs),open('reel/bs.json','w'))
def note_attacks(b,t,w):
    return occ(b,t,w)
# beam search
beam=[(0,[466.02],.1545)]
for b in bars:
    Lb=cand[b];nx=[]
    for s,tt,w in beam:
        for nw in np.arange(max(.14,w-.014),min(.2,w+.0141),.0015):
            t2=tt[-1]+Lb*nw;nx.append((s+occ(b,tt[-1],nw)*Lb-40*abs(nw-w),tt+[t2],nw))
    nx.sort(key=lambda z:-z[0]);seen=set();beam=[]
    for z in nx:
        q=(round(z[1][-1],2),round(z[2],3))
        if q not in seen: seen.add(q);beam.append(z)
        if len(beam)>=60: break
z=beam[0];print([(b,round(t,2)) for b,t in zip(range(150,170),z[1])])
