import json,numpy as np,soundfile as sf,pypdfium2 as pdfium,pdfplumber,cv2,os,shutil,glob
R=json.load(open('ref.json'));on=[o[0] for o in json.load(open('onsets.json'))];C={c['n']:c for c in json.load(open('crops.json'))}
CFG=json.load(open('cfg.json'));man={int(k):v for k,v in CFG.get('man',{}).items()} # turn: [seconds, why it needs a look or null]
MV=CFG.get('movements');os.makedirs('work/sys',exist_ok=True);os.makedirs('work/front',exist_ok=True)
prev={(s['bar'],s.get('mov',0)):s for s in CFG.get('keep',[])} # timings Tyler already checked, by bar
S=[]
for f in glob.glob('work/sys/*.png'): os.remove(f)
for i,r in enumerate(R,1):
    t,w=r['snap'],''
    if i in man: t=man[i][0];w=man[i][1] or ''
    c=C[r['sys']];shutil.copy(f"crops/{r['sys']:02d}.png",f"work/sys/{r['sys']:02d}.png")
    q=prev.get((r['bar']+(' (repeat)' if r['rep'] else ''),r.get('mov',0)))
    if q: t=q['t'];w=q.get('why','')
    S.append(dict(n=i,mov=r.get('mov',0),bar=r['bar']+(' (repeat)' if r['rep'] else ''),t=round(t,2),why=w,first=r.get('first',i==1),w=c['w'],h=c['h'],img=r['sys'],ok=bool(q and q.get('ok',1))))
assert all(a['t']<b['t'] for a,b in zip(S,S[1:]))
pl=pdfplumber.open('in/score.pdf');pd=pdfium.PdfDocument('in/score.pdf');F=[]
for k in range(min(c['page'] for c in C.values())-1):
    if k+1 in CFG.get('skip_front',[]): continue
    p=pl.pages[k];a=np.array(pd[k].render(scale=4,grayscale=True).to_pil().convert('L'))<200
    if not a.any(): continue
    y=np.flatnonzero(a.any(1))/4;x=np.flatnonzero(a.any(0))/4;y0,y1,x0,x1=y[0]-6,y[-1]+6,x[0]-6,x[-1]+6;s=min(1740/(x1-x0),1010/(y1-y0),2.5)
    im=np.array(pd[k].render(scale=s,grayscale=True).to_pil().convert('L'))[max(0,int(y0*s)):int(y1*s),max(0,int(x0*s)):int(x1*s)];n=len(F)+1;cv2.imwrite(f'work/front/{n}.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9])
    F.append(dict(n=n,page=k+1,sec=int(min(12,max(5,round(len((p.extract_text() or '').split())/22)))),w=im.shape[1],h=im.shape[0]))
if CFG.get('front') and len(CFG['front'])==len(F): # pages he had switched off or retimed
    for f,o in zip(F,CFG['front']): f['sec']=o['sec'];f['on']=o['on']
W=(glob.glob('in/recording.*')+['work/audio.mp3'])[0]
y,sr=sf.read(W,dtype='float32');dur=len(y)/sr;y=np.abs(y).max(1);k=sr//100;y=y[:len(y)//k*k].reshape(-1,k).max(1)
import time
# same turns as last time: keep the stamp, or the page drops the markers he has moved
try: OLD=json.load(open('work/project.json'))
except Exception: OLD=None
MADE=OLD['made'] if OLD and [(q['bar'],q['t']) for q in OLD['sys']]==[(q['bar'],q['t']) for q in S] else int(time.time())
json.dump(dict(id=CFG['id'],title=CFG['title'],made=MADE,dur=dur,movs=[m['name'] for m in MV] if MV else [''],sys=S,trim=CFG['trim'],next=CFG.get('next',False),mb=round(os.path.getsize('work/audio.mp3')/1e6),on=on,peaks=np.round(255*(y/y.max())**.6).astype(int).tolist(),front=F,cfg=CFG,**({'bars':OLD['bars']} if OLD and MADE==OLD['made'] and 'bars' in OLD else {})),open('work/project.json','w'),separators=(',',':'))
print(len(S),'shows',sum(bool(s['why']) for s in S),'flagged',F);print([(s['n'],s['bar'],s['t']) for s in S])
g=[cv2.copyMakeBorder(cv2.imread(f"work/front/{f['n']}.png",0),0,1010-f['h'],0,20,cv2.BORDER_CONSTANT,value=150) for f in F];cv2.imwrite('front.png',cv2.resize(np.hstack(g),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA))
