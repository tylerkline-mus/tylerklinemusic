import sys;sys.path.insert(0,'reel')
from rows import *
import subprocess,asyncio
from playwright.async_api import async_playwright
import base64,os
W,H,FPS=1080,1920,60;A,Z=465.9,498.6;SL=(205,835);TY=1490
TG='/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-regular.otf'
async def title():
    async with async_playwright() as pw:
        b=await pw.chromium.launch();g=await b.new_page(viewport=dict(width=W,height=170))
        f=base64.b64encode(open(TG,'rb').read()).decode()
        await g.set_content(f"<style>@font-face{{font-family:H;src:url(data:font/otf;base64,{f})}}body{{margin:0;background:#000;width:1080px}}text{{font-family:H;fill:#fff;stroke:#000}}</style><svg width=1080 height=170 style='display:block'><text x=40 y=66 font-size=68 letter-spacing=-2.4 stroke-width=1.5>Eight Aspects</text><text x=42 y=122 font-size=34 letter-spacing=-.6 stroke-width=.5 style='fill:#b9b9b9'>iv. GULFS &#160;/&#160; Tyler Kline</text></svg>")
        await g.evaluate('document.fonts.ready');await g.wait_for_timeout(300);await g.screenshot(path='reel/title.png');await b.close()
asyncio.run(title());TI=cv2.imread('reel/title.png',0)
DIM=.48;EDGE=46
def canvas(im):
    c=np.zeros((im.shape[0],W),np.uint8);x=(W-im.shape[1])//2;c[:,max(0,x):max(0,x)+im.shape[1]]=im[:,:W];return c,x
for r in ROWS:
    r['c'],r['x']=canvas(r['im']);r['d']=cv2.convertScaleAbs(r['c'],alpha=DIM);r['T']=np.array([p[0] for p in r['P']]);r['X']=np.array([p[1] for p in r['P']])+max(0,r['x'])
ramp=np.linspace(1,DIM,EDGE)
def lit(r,t):
    if t<=r['t0']-.12: return r['d']
    if t>=r['t1']+.05: return r['c']
    tt=t+.03;e=np.interp(tt,r['T'],r['X'])+26 if tt>=r['t0'] else r['X'][0]+26-(r['t0']-tt)*(r['X'][0]/.15)
    e=int(e);o=r['d'].copy();a=max(0,e-EDGE//2);b=min(W,e+EDGE//2);o[:,:a]=r['c'][:,:a]
    if b>a: q=ramp[a-(e-EDGE//2):a-(e-EDGE//2)+b-a];o[:,a:b]=np.clip(r['c'][:,a:b]*q[None],0,255).astype('uint8')
    return o
def frame(t):
    f=np.zeros((H,W),np.uint8)
    for s in(0,1):
        ids=range(s,len(ROWS),2);cur=ids[0]
        for q in ids[1:]:
            if t>=ROWS[q-1]['t0']+.2: cur=q
        im=lit(ROWS[cur],t)
        if cur>1:
            u=(t-(ROWS[cur-1]['t0']+.2))/.4
            if u<1: 
                p=lit(ROWS[cur-2],t);h=min(len(p),len(im))
                # old row fades out, then the new one fades in
                im=cv2.convertScaleAbs(p,alpha=1-2*u) if u<.5 else cv2.convertScaleAbs(im,alpha=2*u-1)
        f[SL[s]:SL[s]+im.shape[0]]=cv2.max(f[SL[s]:SL[s]+im.shape[0]],im)
    f[TY:TY+170]=cv2.max(f[TY:TY+170],TI);k2=min(1,(Z-t)/.9)
    return cv2.convertScaleAbs(f,alpha=max(0,k2)) if k2<1 else f
if __name__=='__main__':
    if sys.argv[1]=='look':
        S=[frame(t)[180:1660] for t in(466.6,472.9,476.3,484)];cv2.imwrite('q.png',cv2.resize(np.hstack(S),None,fx=.55,fy=.55,interpolation=cv2.INTER_AREA))
    else:
        n=round((Z-A)*FPS);g=float(sys.argv[3]) if len(sys.argv)>3 else 0
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','1080x1920','-r',str(FPS),'-i','-','-ss',str(A),'-t',str(Z-A),'-i','in/recording.flac','-af',f'volume={g}dB,afade=t=in:d=0.1,afade=t=out:st={Z-A-1.6:.3f}:d=1.6','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(n): p.stdin.write(frame(A+i/FPS).tobytes())
        p.stdin.close();print(p.wait(),n/FPS)
