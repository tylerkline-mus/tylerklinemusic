"""Crop by page: systems per page come from the MusicXML, cuts go at the widest blank bands. For scores with partial staves.
cfg: "pages":[first,last], "skip":[pages with no music], "mask":{"all":[[x0,y0,x1,y1]],"7":[...]} in points"""
import pypdfium2 as pdfium,pdfplumber,numpy as np,cv2,json,os,xml.etree.ElementTree as ET
C=json.load(open('cfg.json'));PX=3.12;Z=4;X0,X1=C.get('left',1),C.get('right',593);BOT=C.get('bottom',768);os.makedirs('crops',exist_ok=True)
cnt=[]
for x in dict.fromkeys(m['xml'] for m in C['movements']):
    for i,m in enumerate(ET.parse(x).getroot().find('part').findall('measure')):
        q=m.find('print')
        if i==0 or (q is not None and q.get('new-page')=='yes'): cnt.append(1)
        elif (q is not None and q.get('new-system')=='yes') or m.get('number') in C.get('extra_systems',[]): cnt[-1]+=1
pages=[p for p in range(C['pages'][0],C['pages'][1]+1) if p not in C.get('skip',[])];assert len(pages)==len(cnt),(len(pages),len(cnt))
pd=pdfium.PdfDocument('in/score.pdf');pl=pdfplumber.open('in/score.pdf');out=[];n=0
for pg,k in zip(pages,cnt):
    M=C.get('mask',{}).get('all',[])+C.get('mask',{}).get(str(pg),[])+[[w['x0']-25,w['top']-3,w['x1']+8,w['bottom']+6] for w in pl.pages[pg-1].extract_words() if '!!!' in w['text']]
    def ren(s):
        a=np.array(pd[pg-1].render(scale=s,grayscale=True).to_pil().convert('L'))
        for x0,y0,x1,y1 in M: a[max(0,int(y0*s)):int(y1*s),max(0,int(x0*s)):int(x1*s)]=255
        a[int(BOT*s):]=255;return a
    c=ren(Z)[:,int(X0*Z):int(X1*Z)]<200;r=np.flatnonzero(c.any(1));g=np.diff(r);w=np.sort(np.argsort(-g)[:k-1]);cuts=[r[0]]+[v for i in w for v in(r[i],r[i+1])]+[r[-1]];gs=np.sort(g)[::-1]/Z
    if k>1 and gs[k-1]>.72*gs[k-2]: print('close call on page',pg,'gaps',gs[:k+1].round())
    hi=ren(PX)
    for i in range(k):
        n+=1;a,b=cuts[2*i]/Z-3,cuts[2*i+1]/Z+3;im=hi[max(0,int(a*PX)):int(b*PX),int(X0*PX):int(X1*PX)];cv2.imwrite(f'crops/{n:02d}.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9]);out.append(dict(n=n,page=pg,w=im.shape[1],h=im.shape[0]))
json.dump(out,open('crops.json','w'));print(len(out),[o['h'] for o in out]);print('ink at side edge',[i for i in range(1,n+1) if (lambda m:m[:,:3].any() or m[:,-3:].any())(cv2.imread(f'crops/{i:02d}.png',0)<170)])
F=[cv2.copyMakeBorder(cv2.resize(cv2.imread(f'crops/{i:02d}.png',0),None,fx=.36,fy=.36,interpolation=cv2.INTER_AREA),0,6,0,6,cv2.BORDER_CONSTANT,value=130) for i in range(1,n+1)]
for s,i0 in enumerate(range(0,n,40)):
    G=F[i0:i0+40];cols=[np.vstack(G[i:i+10]) for i in range(0,len(G),10)];H=max(x.shape[0] for x in cols);cv2.imwrite(f'sheet{s+1}.png',np.hstack([cv2.copyMakeBorder(x,0,H-x.shape[0],0,0,cv2.BORDER_CONSTANT,value=130) for x in cols]))
