"""Crop systems from staff lines found in the PDF itself (works for any piece; needed for pieces read with pdf2xml.py).

Every mark on the page (note, dynamic, word, slur) is given to the system whose staves are nearest, so markings that sit
between two systems, even interleaved ones, are never cut: each crop shows only its own system's marks.
Page furniture is blanked first: page numbers, running titles and copyright lines above the first staff or below the last.

cfg: pages, staves, title, mask {page|"all": [[x0,y0,x1,y1],...]}, top {page: y}, bottom {page: y}, left, right,
     keep_page_numbers (true to leave them).
python3 crop_pdf.py   writes crops/NN.png and crops.json; ends with a CHECK line if any crop edge cuts through ink."""
import json,os,re,numpy as np,cv2,pdfplumber,pypdfium2 as pdfium
from pdf2xml import staves,C,NS
PX=3.12;Z=4;M=C.get('mask',{});pl=pdfplumber.open('in/score.pdf');pd=pdfium.PdfDocument('in/score.pdf')
X0=C.get('left',1);X1=C.get('right',float(pl.pages[C['pages'][0]-1].width)-1)
STRONG=re.compile(r'(©|copyright|ascap|bmi|socan|prs|all rights|reserved)',re.I)
TITLE=set(re.findall(r'\w+',(C.get('title') or '').lower()))|{'score','page','transposed','concert','pitch'}
short=lambda t:len(re.sub(r'\(cid:\d+\)','#',t))<=3

def _lines(p,S):
    t,b=S[0][0],S[-1][0]+4*S[-1][1];W=[w for w in p.extract_words() if w['bottom']<t-6 or w['top']>b+6];lines=[]
    for w in sorted(W,key=lambda w:w['top']):
        for L in lines:
            if abs(L[0]['top']-w['top'])<4: L.append(w);break
        else: lines.append([w])
    return lines
def _sig(L): x0,x1=min(w['x0'] for w in L),max(w['x1'] for w in L);return (L[0]['top'],(x0+x1)/2,x1-x0)
REPEAT=[]   # running heads and footers: the same wide line in the same place on several pages, whatever its font does to the text
for k in range(C['pages'][0],C['pages'][1]+1):
    S_=staves(pl.pages[k-1])
    if S_: REPEAT.append((k,[_sig(L) for L in _lines(pl.pages[k-1],S_)]))
def repeated(k,L):
    y,c,w=_sig(L)
    return w>30 and sum(any(abs(y-y2)<2 and abs(c-c2)<4 and abs(w-w2)<4 for y2,c2,w2 in sig) for k2,sig in REPEAT if k2!=k)>=1
def furniture(p,S):
    """Boxes (points) to blank: lines of text above the first staff or below the last that are page furniture."""
    t,b=S[0][0],S[-1][0]+4*S[-1][1];W=[w for w in p.extract_words() if w['bottom']<t-6 or w['top']>b+6];out=[]
    if C.get('keep_page_numbers'): W=[w for w in W if STRONG.search(w['text'])]
    lines=[]
    for w in sorted(W,key=lambda w:w['top']):
        for L in lines:
            if abs(L[0]['top']-w['top'])<4: L.append(w);break
        else: lines.append([w])
    boxed=lambda w:any(r['x0']-2<=w['x0'] and w['x1']<=r['x1']+2 and r['top']-2<=w['top'] and w['bottom']<=r['bottom']+2 for r in p.rects)
    cr=[]
    for L in lines:
        T=[w['text'] for w in L]
        junk=any(STRONG.search(x) for x in T) or any(0<L[0]['top']-c<18 for c in cr)        # copyright line, and the lines just under it
        if junk and L[0]['top']>b: cr.append(L[0]['top'])
        junk|=repeated(p.page_number,L)
        junk|=all(x.lower().strip('[]().,') in TITLE|{''} or re.fullmatch(r'-?\d{1,3}-?',x) for x in T) and not any(boxed(w) for w in L)
        for w in L:                                                                         # a lone short glyph near an edge: a page number
            near=w['x0']<60 or w['x1']>p.width-60 or abs((w['x0']+w['x1'])/2-p.width/2)<30
            alone=all(v is w or not(v['x1']>w['x0']-25 and v['x0']<w['x1']+25) for v in L)
            if near and alone and short(w['text']) and not boxed(w): out.append((w['x0']-2,w['top']-2,w['x1']+2,w['bottom']+2))
        if junk:
            # a lone digit that is a bar number sits right by the staff at the left edge; leave those
            if len(L)==1 and re.fullmatch(r'\d{1,3}',T[0]) and L[0]['x0']<90 and (t-L[0]['bottom']<14): continue
            out+=[(w['x0']-1.5,w['top']-1.5,w['x1']+1.5,w['bottom']+1.5) for w in L]   # word by word, so nothing between the words is touched
    return out

def page(k,S):
    a=np.array(pd[k-1].render(scale=Z,grayscale=True).to_pil().convert('L'))
    for x0,y0,x1,y1 in M.get('all',[])+M.get(str(k),[])+furniture(pl.pages[k-1],S): a[max(0,int(y0*Z)):int(y1*Z)+1,max(0,int(x0*Z)):int(x1*Z)+1]=255
    if str(k) in C.get('top',{}): a[:int(C['top'][str(k)]*Z)]=255
    if str(k) in C.get('bottom',{}): a[int(C['bottom'][str(k)]*Z):]=255
    a[:,:int(X0*Z)]=255;a[:,int(X1*Z):]=255
    return a

os.makedirs('crops',exist_ok=True);out=[];n=0
for pg in range(C['pages'][0],C['pages'][1]+1):
    p=pl.pages[pg-1];S=staves(p)
    if not S: continue
    sy=[S[i:i+NS] for i in range(0,len(S),NS)];band=[(u[0][0]*Z,(u[-1][0]+4*u[-1][1])*Z) for u in sy]
    g=page(pg,S);ink=(g<200).astype(np.uint8)
    # join the letters of a word and the dashes of a line, then label; each label goes to the nearest system
    grow=cv2.dilate(ink,cv2.getStructuringElement(cv2.MORPH_RECT,(int(3*Z),3)))
    nl,lab,st,_=cv2.connectedComponentsWithStats(grow,connectivity=8);lab=lab*ink
    own=np.zeros(nl,int)
    for i in range(1,nl):
        y,h=st[i,1],st[i,3];c=y+h/2
        ov=[max(0,min(y+h,b1)-max(y,b0)) for b0,b1 in band]
        own[i]=int(np.argmax(ov)) if max(ov)>0 else int(np.argmin([b0-c if c<b0 else c-b1 for b0,b1 in band]))
    for j,(b0,b1) in enumerate(band):
        n+=1;mine=np.flatnonzero(own==j);mine=mine[mine>0]
        ys=[st[i,1] for i in mine]+[b0];ye=[st[i,1]+st[i,3] for i in mine]+[b1]
        y0,y1=max(0,int(min(ys)-3*Z)),min(g.shape[0],int(max(ye)+3*Z))
        c=g[y0:y1].copy();L=lab[y0:y1]
        other=(L>0)&(own[L]!=j)
        if other.any(): c[cv2.dilate(other.astype(np.uint8),np.ones((3,3),np.uint8))>0]=255
        c=c[:,int(X0*Z):int(X1*Z)];c=cv2.resize(c,(round(c.shape[1]*PX/Z),round(c.shape[0]*PX/Z)),interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'crops/{n:02d}.png',c);out.append(dict(n=n,page=pg,w=c.shape[1],h=c.shape[0]))
json.dump(out,open('crops.json','w'));print(n,'systems',[o['h'] for o in out])
cut=[o['n'] for o in out if ((lambda i:(i[:2]<140).sum()>3 or (i[-2:]<140).sum()>3)(cv2.imread(f"crops/{o['n']:02d}.png",0)))]
if cut: print('CHECK: ink touches the top or bottom edge of systems',cut,'(something was cut through)')
