import pypdfium2 as pdfium,pdfplumber,numpy as np,cv2,json
import os
C=json.load(open('cfg.json'));PX=3.12;Z=4;NS=C['staves'];X0,X1=C.get('left',1),C.get('right',593);TOP=C.get('top',{});BOT=C.get('bottom',768);os.makedirs('crops',exist_ok=True)
pl=pdfplumber.open('in/score.pdf');pd=pdfium.PdfDocument('in/score.pdf');out=[];n=0
for k,p in enumerate(pl.pages):
    a=np.array(pd[k].render(scale=Z,grayscale=True).to_pil().convert('L'));ink=a<150
    xs=ink[:,int(120*Z):int(560*Z)].mean(1);ys=[(r[0]+r[-1])/2/Z for r in np.split(np.flatnonzero(xs>.85),np.flatnonzero(np.diff(np.flatnonzero(xs>.85))>1)+1) if len(r)]
    st=[]
    for y in ys:
        if st and y-st[-1][-1]<6.5: st[-1].append(y)
        else: st.append([y])
    st=[s for s in st if len(s)==5]
    if len(st)<NS: continue
    assert len(st)%NS==0,(k+1,[len(st)]);sy=[(st[i][0],st[i+NS-1][-1]) for i in range(0,len(st),NS)]
    if str(k+1) in C.get('skip_pages',[]): continue
    top=TOP.get(str(k+1),TOP.get('default',28))
    vs=[w for w in p.extract_words() if '!!!' in w['text'] or w['text'].strip('().').upper()=='V.S']
    def clean(im,s):
        im=im.copy();im[:int(top*s)]=255
        im[int(BOT*s):]=255
        for w in vs: im[int((w['top']-3)*s):int((w['bottom']+6)*s),int((w['x0']-25)*s):int((w['x1']+8)*s)]=255
        return im
    c=clean(a,Z)<200;cuts=[top]
    for (a0,a1),(b0,b1) in zip(sy,sy[1:]):
        r=c[int((a1+2)*Z):int((b0-2)*Z),int(X0*Z):int(X1*Z)].sum(1);e=np.flatnonzero(r==0);run=max(np.split(e,np.flatnonzero(np.diff(e)>1)+1),key=len);cuts.append(a1+2+(run[0]+run[-1])/2/Z);print(k+1,'gap %.1f'%(len(run)/Z),end=' ')
    # below the last system: stop at the first big empty band (footer, V.S.)
    r=c[int((sy[-1][1]+2)*Z):].sum(1);e=np.flatnonzero(r==0);rr=[q for q in np.split(e,np.flatnonzero(np.diff(e)>1)+1) if len(q)>=C.get('foot_gap',6)*Z];end=sy[-1][1]+2+rr[0][len(rr[0])//2]/Z if rr else BOT
    below=np.flatnonzero(r[int((end-sy[-1][1]-2)*Z):]);print('| end %.0f ink below from %s'%(end,round(end+below[0]/Z) if len(below) else None))
    cuts.append(end);hi=clean(np.array(pd[k].render(scale=PX,grayscale=True).to_pil().convert('L')),PX)
    for q in range(len(sy)):
        n+=1;a0,b0=cuts[q],cuts[q+1];r=np.flatnonzero(c[int(a0*Z):int(b0*Z)].any(1));b1=a0+r[-1]/Z+3;a1=a0+r[0]/Z-3
        im=hi[int(a1*PX):int(b1*PX),int(X0*PX):int(X1*PX)];cv2.imwrite(f'crops/{n:02d}.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9]);out.append(dict(n=n,page=k+1,w=im.shape[1],h=im.shape[0]))
json.dump(out,open('crops.json','w'));print(len(out),[o['h'] for o in out])
F=[cv2.copyMakeBorder(cv2.resize(cv2.imread(f'crops/{i:02d}.png',0),None,fx=.42,fy=.42,interpolation=cv2.INTER_AREA),0,8,0,8,cv2.BORDER_CONSTANT,value=130) for i in range(1,n+1)]
for g,i0 in enumerate(range(0,n,21)):
    G=F[i0:i0+21];cols=[np.vstack(G[i:i+7]) for i in range(0,len(G),7)];H=max(x.shape[0] for x in cols);cv2.imwrite(f'sheet{g+1}.png',np.hstack([cv2.copyMakeBorder(x,0,H-x.shape[0],0,0,cv2.BORDER_CONSTANT,value=130) for x in cols]))
bad=[i for i in range(1,n+1) if (lambda m:m[:,:3].any() or m[:,-3:].any())(cv2.imread(f'crops/{i:02d}.png',0)<170)];print('ink at the side edge:',bad)
