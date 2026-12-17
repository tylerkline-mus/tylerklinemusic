import sys;sys.path.insert(0,'reel')
from geo import *
import cv2,pdfplumber
pl=pdfplumber.open('in/score.pdf')
T={150:466.02,151:467.39,152:468.80,153:470.69,154:472.10,155:473.51,156:475.46,157:476.98,158:478.45,159:479.87,160:481.32,161:482.76,162:484.18,163:485.62,164:487.05,165:488.44,166:489.95,167:491.49,168:493.01,169:494.51}
SY=[(24,0,150),(24,1,153),(24,2,155),(25,0,158),(25,1,161),(25,2,164)]
R={pg:ren(pg,k) for pg in(24,25)};B={}
def wipe(pg,x0,y0,x1,y1): R[pg][int(y0*k):int(y1*k),int(x0*k):int(x1*k)]=255
wipe(24,36,71.06-38,66.5,71.06-9.5);wipe(24,276,589.94-38,302,589.94-11)  # rehearsal boxes 150 and 156
for v in(71.06,330.69,589.94): # bar numbers touch the lower treble clef: use the clean one from the staff above
    a=R[25];c=lambda y0,y1:(slice(int(y0*k),int(y0*k)+int((y1-y0)*k)),slice(int(47*k),int(62.8*k)));dy=46.12
    q=a[c(v+69.4-7,v+69.4+25)].copy();a[c(v+69.4-7+dy,v+69.4+25+dy)]=q
for i,(pg,j,b0) in enumerate(SY):
    v=[71.06,330.69,589.94][j];r=v+69.4;l=v+115.5;a=R[pg]
    ok=(a[int((r+.6)*k):int((l+16)*k)]<190).mean(0)>.985;X=[]
    for x in np.flatnonzero(ok):
        if not X or x-X[-1][-1]>16: X.append([x])
        else: X[-1].append(x)
    X=[float(np.mean(q))/k for q in X];b1=SY[i+1][2] if i+1<len(SY) else 169
    ys=np.flatnonzero((a[int((v-45 if j else v-60)*k):int((l+75)*k),int(60*k):int(590*k)]<150).any(1))/k-(45 if j else 60)
    g=np.flatnonzero(np.diff(ys)>4);print(b0,'bars',b1-b0,'lines',[round(x,1) for x in X],'ink',ys[0],ys[-1],[(round(ys[q],1),round(ys[q+1],1)) for q in g])
    B[i]=dict(pg=pg,v=v,l=l,r=r,X=X[:b1-b0]+[X[-1] if b0==164 else X[-1]],b0=b0)
B[2]['X']=[43.5,283.9,436.8,575.7];B[2]['E']=[281.4+3.4,436.8,575.7]
import bisect
def sysof(b): return max(i for i in B if B[i]['b0']<=b)
OUT=3.0;Y0,Y1=-38,173
def cut(i,x0,x1):
    s=B[i];im=R[s['pg']][int((s['v']+Y0)*k):int((s['v']+Y1)*k),int(x0*k):int(x1*k)].copy()
    if x0<50:
        f=lambda y:max(0,int((y-Y0)*k));e=int((48.8-x0)*k);im[:f(-1),:e]=255;im[:f(-15),:int((64-x0)*k)]=255
        L=s['l']-s['v'];im[f(L+17.4):f(L+32),:int((47.2-x0)*k if s['pg']==25 else (51-x0)*k)]=255
        if x1<70: # a clef borrowed for a later bar: keep only the staves, brace and barline
            c=int((47-x0)*k);im[:f(-7),:]=255;im[f(23):f(69.4-6),c:]=255;im[f(69.4+24):f(L-6),c:]=255;im[f(L+26):]=255;im[:f(-1),int((58.5-x0)*k):]=255
    return im
def xs(b):
    i=sysof(b);s=B[i];j=b-s['b0'];a,e=s['X'][j],s['X'][j+1];n=12 if b in(152,155) else 9
    c=sorted(q['x0'] for q in pl.pages[s['pg']-1].chars if q['text'] in 'œ˙‰ŒÓO' and q['size']>8 and a+4<(q['x0']+q['x1'])/2<e-2 and s['v']-30<(q['top']+q['bottom'])/2<s['l']+45)
    g=[]
    for x in c:
        if not g or x-g[-1]>5: g.append(x)
    ok=len(g)==n
    if not ok: x0=g[0] if g else a+10;g=[x0+(e-6-x0)*h/n for h in range(n)]
    w=(T[b+1]-T[b])/n
    return ok,[(T[b]+h*w,x) for h,x in enumerate(g)],e
G=[[150,151],[152],[153],[154],[155],[156,157],[158],[159,160],[161],[162,163],[164,165],[166,167,168]];ROWS=[]
for g in G:
    i=sysof(g[0]);s=B[i];j=g[0]-s['b0'];e=s.get('E',s['X'][1:])[g[-1]-s['b0']]+(1.2 if g[-1]!=168 else 5)
    if j==0: im=cut(i,37.5,e);off=37.5
    else:
        q=3 if g[0]==156 else i;p0=cut(q,37.5,62.8);a0=s['X'][j]+1.0;im=np.hstack([p0,cut(i,a0,e)]);off=a0-p0.shape[1]/k
    xt={152:592,154:568}.get(g[-1]) # words above the staff that run past the barline
    if xt: t=cut(i,e,xt);t[int((-12-Y0)*k):]=255;im=np.hstack([im,t])
    if g==[153]: im[:int((-14-Y0)*k),-int(6*k):]=255
    z=float(np.clip(1000/(im.shape[1]/k),2.72,2.95));im=255-cv2.resize(im,None,fx=z/k,fy=z/k,interpolation=cv2.INTER_AREA);im=np.clip(im.astype(float)*1.12,0,255).astype('uint8')
    P=[];oks=[]
    for b in g:
        ok,pp,e2=xs(b);oks.append(ok);P+=[(t,(x-off)*z) for t,x in pp]
    P.append((T[g[-1]+1],im.shape[1]+20));ROWS.append(dict(g=g,im=im,P=P,z=z,t0=T[g[0]],t1=T[g[-1]+1]));print(g,im.shape,round(z,2),oks)
