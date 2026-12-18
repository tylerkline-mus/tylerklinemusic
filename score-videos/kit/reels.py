"""Reels: 1080x1920, white notation on black. Rows of bars light up with the sound.
cfg "reels": [{"n":1,"mov":3,"bars":[150,168],"label":"The end of GULFS"}]  optional per reel: rep (showing), rows ([[150,151],[152]]), tail (seconds kept after the last bar), sub
cfg "reel" (optional): clef (width of the clef area in points), wipe [[page,x0,y0,x1,y1]], lines {"system":[barline x]}, min (smallest size), z (size), credit
python3 reels.py look N   draws q.png;   python3 reels.py make [N ...]   writes out/reel-N.mp4 and work/… nothing else"""
import sys,json,cv2,numpy as np,pypdfium2 as pdfium,pdfplumber,subprocess,asyncio,base64,os,glob,html
C=json.load(open('cfg.json'));G=C.get('reel',{});k=8;W,H,FPS=1080,1920,60;TOP,BOT,TY=200,1475,1490;DIM=.48;EDGE=46
PD=pdfium.PdfDocument('in/score.pdf');PL=pdfplumber.open('in/score.pdf');CR=json.load(open('crops.json'));NS=C['staves'];_pg={}
P=json.load(open('work/project.json'));BARS=P['bars']
BARS=[b[:3]+[G.get('times',{}).get(b[0],b[3])]+b[4:] for b in BARS]  # cfg reel.times: when a row starts away from a printed bar
SPLIT=G.get('split',{})  # cfg reel.split {"bar":[[x in points, start time],...]}: rows inside a long bar, cut where a gesture ends
def _split(BARS):
    out=[]
    for b in BARS:
        sp=SPLIT.get(b[0]) if b[1]==1 else None
        if not sp: out.append(b);continue
        ts=[b[3]]+[t for _,t in sp]+[1e9]
        for k in range(len(ts)-1):
            nt=[q for q in (b[5] if len(b)>5 else []) if ts[k]-.05<=q[1]<ts[k+1]-.05]
            out.append([b[0]+('' if k==0 else chr(97+k)),b[1],b[2],ts[k],b[4]+str(k)]+([nt] if len(b)>5 else [])+b[6:])
    return out
BARS=_split(BARS)
def staves(a):
    f=a[:,120*k:500*k]<150;r=np.flatnonzero(f.mean(1)>.8);L=[]
    for v in r:
        if not L or v-L[-1][-1]>2: L.append([v])
        else: L[-1].append(v)
    L=np.array([np.mean(x)/k for x in L]);S=[]
    for t in L:
        for q in L[(L>t+2.3)&(L<t+8)]:
            sp=q-t;hit=[L[np.argmin(abs(L-(t+i*sp)))] for i in range(5)]
            if all(abs(h-(t+i*sp))<.3 for i,h in enumerate(hit)) and (not S or t-S[-1][0]>4*S[-1][1]+2): S.append((t,(hit[4]-t)/4));break
    return S
def page(pg):
    if pg in _pg: return _pg[pg]
    a=np.array(PD[pg-1].render(scale=k,grayscale=True).to_pil().convert('L'));M=C.get('mask',{})
    for x0,y0,x1,y1 in M.get('all',[])+M.get(str(pg),[])+[w[1:] for w in G.get('wipe',[]) if w[0]==pg]: a[max(0,int(y0*k)):int(y1*k),max(0,int(x0*k)):int(x1*k)]=255
    S=staves(a);ns=sum(c['page']==pg for c in CR);S=[tuple(x) for x in G.get('staves',{}).get(str(pg),S)]
    if len(S)!=ns*NS: raise SystemExit(f'page {pg}: found {len(S)} staves, expected {ns*NS}: {[(round(t,1),round(s,2)) for t,s in S]}. Give them in cfg reel.staves')
    sy=[S[i*NS:(i+1)*NS] for i in range(ns)];ink=(a[:,20*k:592*k]<150).any(1);cuts=[0]
    for u,v in zip(sy,sy[1:]):
        y0=int((u[-1][0]+4*u[-1][1])*k);y1=int(v[0][0]*k);e=np.flatnonzero(~ink[y0:y1]);run=max(np.split(e,np.flatnonzero(np.diff(e)>1)+1),key=len);cuts.append((y0+(run[0]+run[-1])/2)/k)
    cuts.append(a.shape[0]/k);o=[]
    for i,s in enumerate(sy):
        # rehearsal numbers in boxes
        ya=int(cuts[i]*k);yb=int((s[0][0]-1)*k);z=a[ya:yb];n_,l_,st,_=cv2.connectedComponentsWithStats((z<170).astype('uint8'),connectivity=8)
        for q in range(1,n_):
            x,y,w,h,_a=st[q]
            if 9*k<w<34*k and 9*k<h<22*k:
                m=l_[y:y+h,x:x+w]==q;e=max(2,k//4)
                if all(v.any(ax).mean()>.97 for v,ax in((m[:e],0),(m[-e:],0),(m[:,:e],1),(m[:,-e:],1))): z[max(0,y-2):y+h+2,max(0,x-2):x+w+2]=255
        ok=np.ones(a.shape[1],bool)
        for t,sp in s:
            c=(a[int((t+.3)*k):int((t+4*sp-.3)*k)]<190).mean(0)>.98
            if NS==1: c&=~(a[int((t-2.2)*k):int((t-.9)*k)]<150).any(0)&~(a[int((t+4*sp+.9)*k):int((t+4*sp+2.2)*k)]<150).any(0)
            ok&=c
        X=[]
        for x in np.flatnonzero(ok):
            if not X or x-X[-1][-1]>5*k: X.append([x])
            else: X[-1].append(x)
        o.append(dict(pg=pg,s=s,y0=cuts[i],y1=cuts[i+1],X=[(x[0]/k,x[-1]/k) for x in X]))
    _pg[pg]=(a,o);return _pg[pg]
def system(n):
    c=next(c for c in CR if c['n']==n);i=[q['n'] for q in CR if q['page']==c['page']].index(n);a,o=page(c['page']);return a,o[i]
SYSBARS={}  # bars of each system, in score order
def sysbars():
    from lib import load,movements
    for mi,m in enumerate(movements()):
        d=load(m['xml'],False,m.get('bars'));sh=d['shows'];base=0 if m.get('bars') else max(SYSBARS,default=0)
        for i,s in enumerate(sh):
            q1=sh[i+1]['q'] if i+1<len(sh) else d['length']+1;SYSBARS[base+s['sys']]=(mi,[b[0] for b in d['bars'] if s['q']-1e-6<=b[1]<q1-1e-6])
sysbars()
for _n,(_m,_bs) in list(SYSBARS.items()): SYSBARS[_n]=(_m,[q for b in _bs for q in ([b]+[b+chr(97+k) for k in range(1,len(SPLIT.get(b,[]))+1)])])
def comps(im,x): # marks touching column x: (first, last column) each
    n,l,st,_=cv2.connectedComponentsWithStats((im<170).astype('uint8'),connectivity=8);return l,st,[i for i in range(1,n) if st[i,0]<=x<=st[i,0]+st[i,2]]
def build(r):
    mv=r['mov'];want=list(map(str,r['bars']));rep=r.get('rep',1);M=[b for b in BARS if b[2]==mv];i0=next(i for i,b in enumerate(M) if b[0]==want[0] and b[1]==rep);i1=next(i for i in range(i0,len(M)) if M[i][0]==want[1])
    B=M[i0:i1+1];end=M[i1+1][3] if i1+1<len(M) else B[-1][3]+r.get('last',max(.8,float(np.median(np.diff([b[3] for b in B])))))
    where={b:(n,i) for n,(m,bs) in SYSBARS.items() if m==mv for i,b in enumerate(bs)}
    bars=[dict(b=b[0],nt=b[5] if len(b)>5 else [],t=b[3],t1=(B[i+1][3] if i+1<len(B) else end),n=where[b[0]][0],i=where[b[0]][1]) for i,b in enumerate(B)]
    for n in dict.fromkeys(b['n'] for b in bars):
        a,s=system(n);nb=len(SYSBARS[n][1]);X=[tuple(x) if isinstance(x,(list,tuple)) else (x,x) for x in G.get('lines',{}).get(str(n),s['X'])]
        if NS==1 and len(X)==nb: # a single staff has no line at its left edge
            t,sp=s['s'][0];f=np.flatnonzero((a[int((t+sp)*k)-2:int((t+sp)*k)+3]<150).any(0));X=[(f[0]/k,)*2]+X
        if len(X)>nb+1 and X[-1][1]-X[-2][0]<12: X=X[:-2]+[(X[-2][0],X[-1][1])]
        if SPLIT and len(X)==len([b for b in SYSBARS[n][1] if not b[-1].isalpha()])+1:
            Y=[];bs=[b for b in SYSBARS[n][1] if not b[-1].isalpha()]
            for i,b in enumerate(bs): Y.append(X[i]);Y+=[(x,x) for x,_ in SPLIT.get(b,[])]
            X=Y+[X[-1]]
        if len(X)!=nb+1: raise SystemExit(f"system {n} (page {s['pg']}): {len(X)} barlines for {nb} bars {SYSBARS[n][1]}: {[(round(x,1),round(y,1)) for x,y in X]}. Give them in cfg reel.lines")
        s['L']=X
    for b in bars: s=system(b['n'])[1];b['x0'],b['x1']=s['L'][b['i']],s['L'][b['i']+1]
    SP=max(sp for n in {b['n'] for b in bars} for _,sp in system(n)[1]['s'])
    up=dn=0
    for b in bars:
        a,s=system(b['n']);y=np.flatnonzero((a[int(s['y0']*k):int(s['y1']*k),int(b['x0'][0]*k):int(b['x1'][1]*k)]<150).any(1))/k+s['y0'];
        if len(y): up=max(up,s['s'][0][0]-y[0]);dn=max(dn,y[-1]-s['s'][-1][0])
    span=max(system(b['n'])[1]['s'][-1][0]-system(b['n'])[1]['s'][0][0] for b in bars);band=up+span+dn+4
    best=None
    for R in(1,):  # one row at a time (Tyler, Dec 18)
        z=min(((BOT-TOP)/R-18)/band,G.get('z',16.5/SP))
        if z>=.86*G.get('z',16.5/SP) or R==1: best=(R,z)
    R,z=best;pre=G.get('clef',4.75*SP)+6
    # rows: as few as fit in each system, evenly filled
    rows=r.get('rows') and [[next(b for b in bars if b['b']==str(q)) for q in g] for g in r['rows']]
    if not rows:
        rows=[];i=0
        while i<len(bars):
            j=i
            while j+1<len(bars) and bars[j+1]['n']==bars[i]['n'] and bars[j+1]['i']==bars[j]['i']+1: j+=1
            S=bars[i:j+1];wid=lambda g:(pre if g[0]['i'] else 6)+g[-1]['x1'][1]-g[0]['x0'][0];lim=1012/(z*.9)
            opt=[None]*(len(S)+1);opt[0]=(0,0,[])
            for e in range(1,len(S)+1):
                for s0 in range(e):
                    w=wid(S[s0:e]);o=opt[s0]
                    if o is None or (w>lim and e-s0>1): continue
                    c=(o[0]+1,o[1]+w*w,o[2]+[S[s0:e]])
                    if opt[e] is None or c[:2]<opt[e][:2]: opt[e]=c
            rows+=opt[-1][2];i=j+1
    out=[]
    for g in rows:
        a,s=system(g[0]['n']);top=s['s'][0][0];bot=s['s'][-1];L0=s['L'][0][0];x0=g[0]['x0'];xe=g[-1]['x1'][1]+.9;y0,y1=top-up-2,bot[0]+dn+2
        def cut(xa,xb):
            c=a[max(0,int(y0*k)):int(y1*k),int(xa*k):int(xb*k)].copy();n=int((y1-y0)*k);p=max(0,-int(y0*k));c=cv2.copyMakeBorder(c,p,max(0,n-len(c)-p),0,0,cv2.BORDER_CONSTANT,value=255)[:n]
            o=np.arange(n)/k+y0;c[(o<s['y0'])|(o>s['y1'])]=255;return c
        Y=lambda y:max(0,int((y-y0)*k));xl=L0-G.get('pad',6.2 if NS>2 else 1.2);clef=L0+G.get('clef',4.75*SP)
        # the clefs: from this row's own system, or the next one where a clef changes at the barline (cfg row_clef)
        src=system(G.get('row_clef',{}).get(g[0]['b'],g[0]['n']));a_=a;sv=s
        if src[1] is not s: # shift a neighbor's clef area to this system's position
            q=src[1];dy=top-q['s'][0][0];h=cv2.warpAffine(src[0],np.float32([[1,0,(L0-q['L'][0][0])*k],[0,1,dy*k]]),(src[0].shape[1],src[0].shape[0]),borderValue=255);keep=(y0,y1);a=h
        c=cut(xl,clef);f=lambda x:max(0,int((x-xl)*k));c[:Y(top-1),:f(L0+3.6*SP)]=255;c[Y(bot[0]+4*bot[1]+.9):,:f(L0+1.05*SP)]=255
        n_,l_,st,_=cv2.connectedComponentsWithStats((c<200).astype('uint8'),connectivity=8);yb=Y(bot[0]+4*bot[1]+.5) # bar numbers below
        for q in range(1,n_):
            if st[q,1]>yb and st[q,1]+st[q,3]<yb+16*k and st[q,3]<9*k and st[q,2]<9*k: c[l_==q]=255
        c[Y(bot[0]+4*bot[1]+.9):Y(bot[0]+4*bot[1]+16),:f(L0+1.05*SP)]=255
        for (t,sp) in s['s'][-1:]: # bar numbers can touch the lowest clef: borrow an identical clef from a staff above
            for (u,su) in s['s'][:-1][::-1]:
                if abs(su-sp)<.06:
                    e=f(L0+1.05*SP);A=c[Y(u):Y(u)+int(4*sp*k),e:];Bq=c[Y(t):Y(t)+int(4*sp*k),e:]
                    if A.shape==Bq.shape and np.mean(cv2.absdiff(cv2.blur(A,(7,7)),cv2.blur(Bq,(7,7)))>110)<.02: d=c[Y(u-1.9*sp):Y(u-1.9*sp)+int(7.9*sp*k),e:].copy();v=Y(t-1.9*sp);d=d[:c.shape[0]-v];c[v:v+len(d),e:]=d
                    break
        a=a_
        if g[0]['i']==0:
            im=cut(xl,xe);m=c.copy();h_=Y(top-1);cz=f(L0+3.6*SP);im[h_:,:m.shape[1]]=m[h_:]
            n2,l2,s2,_=cv2.connectedComponentsWithStats((im[:h_]<170).astype('uint8'),connectivity=8) if h_>2 else (0,0,0,0)
            grp=list(range(n2)) # letters of one word or line belong together
            def root(q):
                while grp[q]!=q: q=grp[q]
                return q
            for p_ in range(1,n2):
                for q in range(p_+1,n2):
                    A_,B_=s2[p_],s2[q]
                    if max(A_[0],B_[0])-min(A_[0]+A_[2],B_[0]+B_[2])<3.2*k and min(A_[1]+A_[3],B_[1]+B_[3])-max(A_[1],B_[1])>0: grp[root(q)]=root(p_)
            right={}
            for q in range(1,n2): r_=root(q);right[r_]=max(right.get(r_,0),s2[q,0]+s2[q,2])
            for q in range(1,n2): # bar numbers in the corner, not words that run on from it
                if right[root(q)]<=cz: im[:h_][l2==q]=255
            off=xl
        else:
            for i,(t,sp) in enumerate(s['s']): # between the staves keep only the brace and barline
                lo=Y(t+6.3*sp);hi=Y(s['s'][i+1][0]-1.9*sp) if i+1<len(s['s']) else len(c);c[lo:hi,f(L0+1):]=255
            c[:Y(top-1.9*s['s'][0][1])]=255;im=cut(x0[1]+.6,xe)
            # words above the staff that spill over from the bar before
            h=Y(top-3);l,st,ids=comps(im[:h],1) if h>4 else (0,0,[])
            for q in ids:
                if st[q,2]<45*k and st[q,2]>2: im[:h][l==q]=255
            off=x0[1]+.6-c.shape[1]/k;im=np.hstack([c,im])
        # words above the staff that run past the last barline
        h=Y(top-3*s['s'][0][1]);nx=cut(xe,min(xe+40,a.shape[1]/k))
        if h>4 and nx.shape[1]>8*k:
            full=np.hstack([im[:h,-12*k:],nx[:h]])<170;cx=12*k;col=full.any(0);touch=col[cx-3*k:cx+6*k].any();e=cx
            while e<len(col) and col[e:e+5*k].any(): e+=1
            if touch and e<len(col)-k and e-cx>4*k: t=nx[:,:e-cx+2*k].copy();t[h:]=255;im=np.hstack([im,t])
            elif touch:
                l,st,ids=comps(im[:h],im.shape[1]-2)
                for q in ids:
                    if st[q,2]<14*k: im[:h][l==q]=255
        # scraps cut off at the row's edges (words, slurs crossing a barline) that touch no staff line
        lines=np.zeros(len(im),bool)
        for t,sp in s['s']:
            for i in range(5): y=Y(t+i*sp);lines[max(0,y-k//2):y+k//2+1]=True
        n_,l_,st,_=cv2.connectedComponentsWithStats((im<170).astype('uint8'),connectivity=8);e0=c.shape[1] if g[0]['i'] else -99;W_=im.shape[1]
        small=[q for q in range(1,n_) if st[q,3]<3*SP*k and st[q,2]<40*k and not lines[st[q,1]:st[q,1]+st[q,3]].any()]
        gone={q for q in small if abs(st[q,0]-e0)<=2 or st[q,0]+st[q,2]>=W_-2 or (st[q,0]<=2 and g[0]['i'])};grow=True
        while grow: # the rest of a cut word: neighbors on the same line
            grow=False
            for q in small:
                if q in gone: continue
                x,y,w,h,_a=st[q]
                for p in list(gone):
                    X,Yq,Wq,Hq,_b=st[p]
                    if max(x,X)-min(x+w,X+Wq)<3.2*k and min(y+h,Yq+Hq)-max(y,Yq)>.3*min(h,Hq) and h<2.6*SP*k: gone.add(q);grow=True;break
        if gone:
            m=np.isin(l_,list(gone)).astype('uint8');m=cv2.dilate(m,np.ones((2*k//2+1,)*2,np.uint8));im[(m>0)&((im>=140)|np.isin(l_,list(gone)))]=255
        zz=min(z,1012/(im.shape[1]/k));v=255-cv2.resize(im,None,fx=zz/k,fy=zz/k,interpolation=cv2.INTER_AREA);v=cv2.convertScaleAbs(v,alpha=1.12)
        pts=[]
        for b in g:
            pts+=[(t_,(x-off)*zz) for t_,x in heads(b,s)]
        pts.append((g[-1]['t1'],im.shape[1]/k*zz+20))
        out.append(dict(im=v,P=pts,t0=g[0]['t'],t1=g[-1]['t1'],g=[b['b'] for b in g],z=zz))
    return out,R,bars
_on={}
def heads(b,s):
    """(seconds, x) of each note start in a bar: when it sounds (bars.py) and where its notehead is printed"""
    from lib import load,movements
    if not _on:
        for mi,m in enumerate(movements()):
            d=load(m['xml'],False,m.get('bars'));e=[q[1] for q in d['bars'][1:]]+[d['length']]
            for (num,q,_),q1 in zip(d['bars'],e): _on[(mi,num)]=sorted({round((x['q']-q)/(q1-q),4) for x in d['notes'] if q-1e-6<=x['q']<q1-1e-6 and not x['grace']}) # tied notes are printed too
    a,e=b['x0'][1],b['x1'][0];on=_on.get((SYSBARS[b['n']][0],b['b']),[]);top,bot=s['s'][0][0]-40,s['s'][-1][0]+50
    c=sorted((q['x0'],q['matrix'][0]) for q in PL.pages[s['pg']-1].chars if q['text'] in 'œ˙wO\ue0a4\ue0a3\ue0a2' and a+3<(q['x0']+q['x1'])/2<e-1 and top<(q['top']+q['bottom'])/2<bot)
    big=max([z for _,z in c],default=0);g=[]
    for x,z in c:
        if z<.8*big: continue # grace notes
        if not g or x-g[-1]>4.5: g.append(x)
    nt=b['nt'];T=lambda f:float(np.interp(f,[0]+[q[0] for q in nt if q[0]>.001]+[1],[b['t']]+[q[1] for q in nt if q[0]>.001]+[b['t1']]))
    STAT['bars']+=1
    if on and g:
        x0=g[0] if on[0]<.02 else a+9;L=[x0+(e-7-x0)*f for f in on]
        if len(g)==len(on): X=g;STAT['exact']+=1
        else: # pair what can be paired, in order
            n,m=len(on),len(g);K=np.full((n+1,m+1),1e9);K[0]=np.arange(m+1)*6.;W_={}
            for i in range(1,n+1):
                K[i,0]=i*14
                for j in range(1,m+1):
                    o=[(K[i-1,j-1]+abs(L[i-1]-g[j-1]),'m'),(K[i-1,j]+14,'s'),(K[i,j-1]+6,'g')];K[i,j],W_[i,j]=min(o)
            X=[None]*n;i,j=n,m
            while i and j:
                w=W_[i,j]
                if w=='m': X[i-1]=g[j-1];i-=1;j-=1
                elif w=='s': i-=1
                else: j-=1
            kn=[(f,x) for f,x in zip(on,X) if x is not None]+[(1,e)];X=[float(np.interp(f,[0]*(kn[0][0]>0)+[k[0] for k in kn],[a+9]*(kn[0][0]>0)+[k[1] for k in kn])) for f in on]
        P_=[(T(f),x) for f,x in zip(on,X)]
        if on[0]>.02: P_=[(b['t'],a+6)]+P_
    else: P_=[(T(f),a+9+(e-16-a)*f) for f in np.arange(8)/8]
    o=[]
    for t,x in P_:
        if not o or (t>o[-1][0]+.005 and x>=o[-1][1]): o.append((t,x))
    return o
STAT=dict(bars=0,exact=0)
TG='/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-regular.otf'
async def _title(sub):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b=await pw.chromium.launch();g=await b.new_page(viewport=dict(width=W,height=200));f=base64.b64encode(open(TG,'rb').read()).decode();t=C['title'];cr=G.get('credit') or (C.get('credit') or '')
        await g.set_content(f"<style>@font-face{{font-family:H;src:url(data:font/otf;base64,{f})}}body{{margin:0;background:#000;width:1080px}}text{{font-family:H;fill:#fff;stroke:#000}}</style><svg width=1080 height=200 style='display:block'><text id=t x=40 y=66 font-size=68 letter-spacing=-2.4 stroke-width=1.5>{html.escape(t)}</text><text class=s x=42 y=122 font-size=34 letter-spacing=-.6 stroke-width=.5 style='fill:#b9b9b9'>{html.escape(sub)}</text><text class=s x=42 y=166 font-size=28 letter-spacing=-.4 stroke-width=.3 style='fill:#8f8f8f'>{html.escape(cr)}</text></svg>")
        await g.evaluate("document.fonts.ready.then(()=>{for(const t of document.querySelectorAll('text')){const w=t.getBBox().width,f=+t.getAttribute('font-size');if(w>900)t.setAttribute('font-size',f*900/w)}})");await g.wait_for_timeout(300);await g.screenshot(path='title.png');await b.close()
    return cv2.imread('title.png',0)
class Reel:
    def __init__(s,r):  # starts a second early so the sound fades in before the first note, and rings out at the end (Tyler, Dec 18)
        s.r=r;s.rows,s.R,s.bars=build(r);mv=P['movs'][r['mov']];s.TI=asyncio.run(_title(r.get('sub') or ((mv+' \u00a0/\u00a0 ') if mv else '')+'Tyler Kline'))
        s.A=max(0.,s.rows[0]['t0']-G.get('lead',1.0));s.Z=s.rows[-1]['t1']+r.get('tail',2.6);h=max(q['im'].shape[0] for q in s.rows);gap=((BOT-TOP)-s.R*h)/max(1,s.R);s.y=[int(TOP+gap/2+i*(h+gap)) for i in range(s.R)]
        for q in s.rows:
            c=np.zeros((q['im'].shape[0],W),np.uint8);x=max(0,(W-q['im'].shape[1])//2);i=q['im'][:,:W];c[:,x:x+i.shape[1]]=i;q['c']=c;q['d']=cv2.convertScaleAbs(c,alpha=DIM);q['T']=[p[0] for p in q['P']];q['X']=[p[1]+x for p in q['P']]
        s.ramp=np.linspace(1,DIM,EDGE)
    def lit(s,q,t):
        return q['c']  # no moving light (Tyler, Dec 18)
        if t<=q['t0']-.12: return q['d']
        if t>=q['t1']+.05: return q['c']
        tt=t+.03;e=int(np.interp(tt,q['T'],q['X'])+26 if tt>=q['t0'] else (q['X'][0]+26)*(1-(q['t0']-tt)/.15));o=q['d'].copy();a=max(0,e-EDGE//2);b=min(W,e+EDGE//2);o[:,:a]=q['c'][:,:a]
        if b>a: w=s.ramp[a-(e-EDGE//2):a-(e-EDGE//2)+b-a];o[:,a:b]=(q['c'][:,a:b]*w[None]).astype('uint8')
        return o
    def frame(s,t):
        f=np.zeros((H,W),np.uint8)
        for j in range(s.R):
            ids=list(range(j,len(s.rows),s.R))
            if not ids: continue
            cur=ids[0];sw=lambda q:s.rows[q-s.R+1]['t0']+.2 if s.R>1 else s.rows[q]['t0']-.15
            for q in ids[1:]:
                if t>=sw(q): cur=q
            im=s.lit(s.rows[cur],t)
            if cur>=s.R:
                D=.4 if s.R>1 else .16;u=(t-sw(cur))/D
                if u<1: im=cv2.convertScaleAbs(s.lit(s.rows[cur-s.R],t),alpha=1-2*u) if u<.5 else cv2.convertScaleAbs(im,alpha=2*u-1)
            f[s.y[j]:s.y[j]+len(im)]=cv2.max(f[s.y[j]:s.y[j]+len(im)],im[:H-s.y[j]])
        f[TY:TY+200]=cv2.max(f[TY:TY+200],s.TI);q=min((s.Z-t)/1.8,(t-s.A)/.4);return cv2.convertScaleAbs(f,alpha=max(0,q)) if q<1 else f
    def make(s,to):
        W_=glob.glob('in/recording.*')[0];L=s.Z-s.A;e=subprocess.run(['ffmpeg','-hide_banner','-ss',f'{s.A:.3f}','-t',f'{L:.3f}','-i',W_,'-af','volumedetect','-f','null','-'],capture_output=True,text=True).stderr;pk=float(e.split('max_volume:')[1].split('dB')[0]);gain=float(np.clip(-1.2-pk,-3,9))
        fo=min(3.2,s.r.get('tail',2.6)+.6);p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-ss',f'{s.A:.3f}','-t',f'{L:.3f}','-i',W_,'-af',f'volume={gain:.2f}dB,afade=t=in:d=0.55,afade=t=out:st={L-fo:.3f}:d={fo}','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',to],stdin=subprocess.PIPE)
        for i in range(round(L*FPS)): p.stdin.write(s.frame(s.A+i/FPS).tobytes())
        p.stdin.close();return p.wait(),round(L,1),round(gain,1)
if __name__=='__main__':
    R=C['reels'];sel=list(map(int,sys.argv[2:])) or [r['n'] for r in R];os.makedirs('out',exist_ok=True);pics=[]
    for r in R:
        if r['n'] not in sel: continue
        x=Reel(r);print(r['n'],r['label'],'rows at once',x.R,'size %.2f'%x.rows[0]['z'],[(q['g'],round(q['z'],2)) for q in x.rows],'%.1f s'%(x.Z-x.A),STAT,flush=True)
        if sys.argv[1]=='look':
            c=[x.frame(x.rows[i]['t0']+.45*(x.rows[i]['t1']-x.rows[i]['t0'])) for i in sorted({min(x.R-1,len(x.rows)-1),min(2*x.R-1,len(x.rows)-1),min(3*x.R-1,len(x.rows)-1),len(x.rows)-1})];pics.append(np.hstack([cv2.copyMakeBorder(q[180:1690],0,0,0,10,cv2.BORDER_CONSTANT,value=110) for q in c]))
        else: print('   ',x.make(f"out/reel-{r['n']}.mp4"),flush=True)
    if pics: w=max(q.shape[1] for q in pics);q=np.vstack([cv2.copyMakeBorder(q,0,14,0,w-q.shape[1],cv2.BORDER_CONSTANT,value=110) for q in pics]);s=min(1,2400/w,2400/len(q));cv2.imwrite('q.png',cv2.resize(q,None,fx=s,fy=s,interpolation=cv2.INTER_AREA))
