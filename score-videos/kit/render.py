import json,cv2,numpy as np,subprocess,sys,glob
W=(glob.glob('in/recording.*')+['work/audio.mp3'])[0]
def fitin(im,W=1880,H=1060):
    f=min(1,W/im.shape[1],H/im.shape[0]);return im if f>=1 else cv2.resize(im,(int(im.shape[1]*f),int(im.shape[0]*f)),interpolation=cv2.INTER_AREA)
P=json.load(open('work/project.json')); st=json.load(open(sys.argv[1])) if len(sys.argv)>2 else dict(m=[s['t'] for s in P['sys']],early=0,lead=2,**P['trim'])
st.setdefault('front',[dict(on=f.get('on',True),sec=f['sec']) for f in P.get('front',[])]); st.setdefault('next',P.get('next',False)); FPS=30; a,b=st['a'],st['b']; N=round((b-a)*FPS)
eff=[a]+[st['m'][i]-(st['lead'] if P['sys'][i]['first'] else st['early']) for i in range(1,len(P['sys']))]
fr=[max(0,round((t-a)*FPS)) for t in eff]+[N]
import os; os.makedirs('fr',exist_ok=True); L=[]
for i,s in enumerate(P['sys']):
    two=st['next'] and i+1<len(P['sys']); H=540 if two else 1080; im=fitin(cv2.imread(f"work/sys/{s.get('img',s['n']):02d}.png",0),H=H-20); c=np.full((1080,1920),255,np.uint8); y,x=(H-im.shape[0])//2,(1920-im.shape[1])//2; c[y:y+im.shape[0],x:x+im.shape[1]]=im
    if two:
        nx=fitin(cv2.imread(f"work/sys/{P['sys'][i+1].get('img',P['sys'][i+1]['n']):02d}.png",0),H=520);x=(1920-nx.shape[1])//2; nx=255-((255-nx.astype(float))*.32).astype('uint8'); y=540+(540-nx.shape[0])//2; c[y:y+nx.shape[0],x:x+nx.shape[1]]=nx
    cv2.imwrite(f"fr/{i:03d}.png",c)
FR=[]
for f,o in zip(P.get('front',[]),st['front']):
    if o['on']:
        im=fitin(cv2.imread(f"work/front/{f['n']}.png",0)); c=np.full((1080,1920),255,np.uint8); y,x=(1080-im.shape[0])//2,(1920-im.shape[1])//2; c[y:y+im.shape[0],x:x+im.shape[1]]=im; FR.append((c.tobytes(),round(o['sec']*FPS)))
PRE=sum(n for _,n in FR); MS=round(PRE/FPS*1000)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','1920x1080','-r',str(FPS),'-i','-','-ss',str(a),'-t',str(b-a),'-i',W,'-filter:a',f"afade=t=in:d={st['fi']},afade=t=out:st={b-a-st['fo']}:d={st['fo']},adelay={MS}:all=1",'-c:v','libx264','-preset','ultrafast','-tune','stillimage','-crf','16','-g','300','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',sys.argv[-1]],stdin=subprocess.PIPE)
for d,n in FR:
    for _ in range(n): p.stdin.write(d)
for i in range(len(P['sys'])):
    d=cv2.imread(f'fr/{i:03d}.png',0).tobytes()
    for _ in range(fr[i+1]-fr[i]): p.stdin.write(d)
p.stdin.close(); print(p.wait(),(N+PRE)/FPS,'front',PRE/FPS)
