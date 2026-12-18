"""Crop systems from staff lines found in the PDF itself (for pieces read with pdf2xml.py).
Cuts at the widest blank band between systems. cfg: pages, staves, mask, top {page: y}, bottom {page: y}, left, right.
python3 crop_pdf.py   writes crops/NN.png, crops.json and sh.png"""
import json,os,numpy as np,cv2,pdfplumber,pypdfium2 as pdfium
from pdf2xml import staves,C,NS
PX=3.12;Z=4;M=C.get('mask',{});pl=pdfplumber.open('in/score.pdf');X0,X1=C.get('left',1),C.get('right',float(pl.pages[C['pages'][0]-1].width)-1);pd=pdfium.PdfDocument('in/score.pdf');os.makedirs('crops',exist_ok=True);out=[];n=0
def ren(k,s):
    a=np.array(pd[k-1].render(scale=s,grayscale=True).to_pil().convert('L'))
    for x0,y0,x1,y1 in M.get('all',[])+M.get(str(k),[]): a[max(0,int(y0*s)):int(y1*s),max(0,int(x0*s)):int(x1*s)]=255
    return a
for pg in range(C['pages'][0],C['pages'][1]+1):
    p=pl.pages[pg-1];S=staves(p)
    if not S: continue
    sy=[S[i:i+NS] for i in range(0,len(S),NS)];ink=(ren(pg,Z)<200)[:,int(X0*Z):int(X1*Z)].any(1)
    cuts=[C.get('top',{}).get(str(pg),40)]
    for u,v in zip(sy,sy[1:]):
        a=int((u[-1][0]+4*u[-1][1]+2)*Z);b=int((v[0][0]-2)*Z);e=np.flatnonzero(~ink[a:b])
        runs=np.split(e,np.flatnonzero(np.diff(e)>1)+1) if len(e) else [];r=max(runs,key=len) if runs else np.array([ (b-a)//2 ])
        cuts.append((a+(r[0]+r[-1])/2)/Z)
    cuts.append(C.get('bottom',{}).get(str(pg),p.height-40));hi=ren(pg,PX)
    for i in range(len(sy)):
        n+=1;y0,y1=cuts[i],cuts[i+1];r=np.flatnonzero(ink[int(y0*Z):int(y1*Z)]);y0,y1=(y0+r[0]/Z-3,y0+r[-1]/Z+3) if len(r) else (y0,y1)
        c=hi[max(0,int(y0*PX)):int(y1*PX),int(X0*PX):int(X1*PX)];cv2.imwrite(f'crops/{n:02d}.png',c);out.append(dict(n=n,page=pg,w=c.shape[1],h=c.shape[0]))
json.dump(out,open('crops.json','w'));print(n,'systems',[o['h'] for o in out])
