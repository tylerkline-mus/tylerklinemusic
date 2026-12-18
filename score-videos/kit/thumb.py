import json
"""YouTube thumbnail, 1280x720: whole systems on white, brand gradient strip below.
music(pdf, page, staff_left, staff_right, [(top,bottom) of each system], all in points)"""
import asyncio,base64,cv2,numpy as np,pypdfium2 as pdfium
from playwright.async_api import async_playwright
SH,M=196,48   # strip height, side margin
GRAD='#3b5561 0%,#6B8A9A 55%,#C4933F 100%'
def music(pdf,pg,x0,x1,rows,bold=1.0,left=14):
    """staves run margin to margin; left = points kept outside the staff (0.6 drops instrument names)"""
    W,H=1280,720-SH;s=(W-2*M)/(x1-x0);k=4;n=int(round(bold*k))
    a=np.array(pdfium.PdfDocument(pdf)[pg-1].render(scale=s*k,grayscale=True).to_pil().convert('L'))
    M_=json.load(open('cfg.json')).get('mask',{})
    for x0_,y0_,x1_,y1_ in M_.get('all',[])+M_.get(str(pg),[]): a[int(y0_*s*k):int(y1_*s*k),int(x0_*s*k):int(x1_*s*k)]=255
    B=[]
    for y0,y1 in rows:
        r=a[int(y0*s*k):int(y1*s*k)].copy();r[:,:int((x0-left)*s*k)]=255;r=cv2.erode(r,np.ones((n,n),np.uint8))
        o=int(round((x0-M/s)*s*k));r=cv2.copyMakeBorder(r,0,0,max(0,-o),W*k,cv2.BORDER_CONSTANT,value=255);o=max(o,0);r=r[:,o:o+W*k]
        r=cv2.resize(r,(W,round((y1-y0)*s)),interpolation=cv2.INTER_AREA);t=np.flatnonzero((r<200).any(1));B.append(r[t[0]:t[-1]+1])
        e=np.flatnonzero((r<200).any(0));print(pg,'ink',e[0],W-1-e[-1],'rows',t[0],len(r)-1-t[-1])
    gap=(H-sum(map(len,B)))/(len(B)+1)
    if gap<16:  # tall system: shrink to fit and centre
        f=(H-16*(len(B)+1))/sum(map(len,B));B=[cv2.resize(x,(int(W*f),max(1,int(len(x)*f))),interpolation=cv2.INTER_AREA) for x in B];gap=(H-sum(map(len,B)))/(len(B)+1)
    print('gap',gap);c=np.full((H,W),255,np.uint8);y=gap
    for x in B: o=(W-x.shape[1])//2;c[int(y):int(y)+len(x),o:o+x.shape[1]]=x;y+=len(x)+gap
    return 'data:image/png;base64,'+base64.b64encode(cv2.imencode('.png',c)[1]).decode()
TG='/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-regular.otf'
ID='/usr/share/fonts/opentype/inter/InterDisplay-%s.otf'
def face(n,f): return f"@font-face{{font-family:{n};src:url(data:font/otf;base64,{base64.b64encode(open(f,'rb').read()).decode()})}}"
CSS=face('H',TG)+"*{margin:0}body{width:1280px;height:720px;position:relative;overflow:hidden;background:#fff}img,svg{position:absolute;left:0;top:0}"
def page(im,title,sub,size,v):
    fam,thin,ls=('H',size*.022,-.04) if v=='a' else ('I',0,-.015)
    T=lambda x,y,s,t,w:f"<text x='{x}' y='{y}' style='font-kerning:normal' font-family='{fam}' font-size='{s}' letter-spacing='{s*ls}' fill='#fff' stroke='#000' stroke-width='{w}' stroke-linejoin='round'>{t}</text>"
    cut=.5 if v=='a' else 0
    base=524+(112 if size>110 else 100)
    return f"<style>{CSS}</style><img src='{im}'><div style='position:absolute;left:0;right:0;bottom:0;height:{SH}px;background:linear-gradient(90deg in oklab,{GRAD})'></div><svg width=1280 height=720><mask id=m maskUnits='userSpaceOnUse' x=0 y=0 width=1280 height=720>{T(M-size*.05,base,size,title,thin)}{T(M-2,692,43,sub,cut)}</mask><rect width=1280 height=720 fill='#fff' mask='url(#m)'/></svg>"
# cfg thumb: {"page":12,"left":36,"right":575.8,"rows":[[36,146],[198,279]],"bold":1.0,"keep":14,"size":128}
import json,os
C=json.load(open('cfg.json'));t=C['thumb'];os.makedirs('out',exist_ok=True)
if 'sys' in t: # chosen on the page by system number: find that system on its PDF page
    cr=next(c for c in json.load(open('crops.json')) if c['n']==t['sys']);PX=3.12
    P=np.array(pdfium.PdfDocument('in/score.pdf')[cr['page']-1].render(scale=PX,grayscale=True).to_pil().convert('L'));T=cv2.imread(f"crops/{t['sys']:02d}.png",0)
    if T is None: T=cv2.imread(f"work/sys/{t['sys']:02d}.png",0)
    _,_,_,(x,y)=cv2.minMaxLoc(-cv2.matchTemplate(P.astype('float32'),T.astype('float32'),cv2.TM_SQDIFF));R=P[y:y+T.shape[0]]<150
    rows=np.flatnonzero(R.mean(1)>.5);ends=[(np.flatnonzero(R[q])[[0,-1]]) for q in rows]
    t.update(page=cr['page'],left=float(np.median([e[0] for e in ends]))/PX,right=float(np.median([e[1] for e in ends]))/PX,rows=[[y/PX-2,(y+T.shape[0])/PX+2]],keep=t.get('keep',2.5),size=t.get('size',128 if len(C['title'])<=16 else 86))
    print('system',t['sys'],{k:t[k] for k in('page','left','right','rows')})
im=music('in/score.pdf',t['page'],t['left'],t['right'],t['rows'],t.get('bold',1.0),t.get('keep',14))
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch();g=await b.new_page(viewport=dict(width=1280,height=720));await g.set_content(page(im,C['title'],'Tyler Kline &#160;/&#160; '+C['who']+' with score',t['size'],'a'));await g.evaluate("document.fonts.ready");await g.wait_for_timeout(300);await g.screenshot(path='out/thumbnail.png');await b.close()
asyncio.run(main())
