import json,pypdfium2 as p,numpy as np
k=8;d=p.PdfDocument('in/score.pdf')
def ren(pg,k): return np.array(d[pg-1].render(scale=k,grayscale=True).to_pil().convert('L'))
def staves(a):
    f=a[:,150*k:520*k]<140;r=np.flatnonzero(f.mean(1)>.8);L=[]
    for v in r:
        if not L or v-L[-1][-1]>2: L.append([v])
        else: L[-1].append(v)
    L=[np.mean(x)/k for x in L];S=[]
    for t in L:
        if all(min(abs(np.array(L)-(t+i*3.56)))<.35 for i in range(5)) and (not S or t-S[-1]>14): S.append(t)
    return S
def systems(pg):
    a=ren(pg,k);S=staves(a);assert len(S)%3==0,(pg,S);o=[]
    for i in range(0,len(S),3):
        v,r,l=S[i:i+3];c=(a[int((r+.5)*k):int((l+13.6)*k)]<170).mean(0)>.97;X=[]
        for x in np.flatnonzero(c):
            if not X or x-X[-1][-1]>8*k/4: X.append([x])
            else: X[-1].append(x)
        o.append(dict(pg=pg,v=v,r=r,l=l,x=[round(float(np.mean(q))/k,1) for q in X]))
    return o
if __name__=='__main__':
    for pg in(24,25):
        for s in systems(pg): print({q:(np.round(w,1).tolist() if q!='x' else w) for q,w in s.items()})
