import json,subprocess,numpy as np,cv2,soundfile as sf,librosa
P=json.load(open('work/project.json'));st=json.load(open('marks.json'));V='out/video.mp4';PRE=sum(f['sec'] for f in st['front'] if f['on'])
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',V],capture_output=True,text=True).stdout or 0);W,H=(240,136) if dur>600 else (480,270);p=subprocess.run(['ffmpeg','-v','error','-i',V,'-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout;A=np.frombuffer(p,np.uint8).reshape(-1,H,W);print('frames',len(A))
F=[cv2.resize(cv2.imread(f'fr/{i:03d}.png',0),(W,H),interpolation=cv2.INTER_AREA) for i in range(len(P['sys']))]
d=lambda a,b:float(np.abs(a.astype(int)-b).mean());bad=[]
for i in range(1,len(F)):
    lead=st['lead'] if P['sys'][i]['first'] else st['early'];f=round((PRE+st['m'][i]-lead-st['a'])*30);o=(i-1,i)
    b=np.argmin([d(A[f-2],F[j]) for j in o]);c=np.argmin([d(A[f+1],F[j]) for j in o])
    if (b,c)!=(0,1) or d(A[f+1],F[i])>2: bad.append(i+1)
print('turns wrong',bad,'last frame ok',d(A[-1],F[-1])<2)
subprocess.run(['ffmpeg','-v','error','-y','-i',V,'-ac','1','-ar','22050','v.wav']);v,_=sf.read('v.wav');m,_=sf.read('mono.wav');print('front silence peak',np.abs(v[:int((PRE-.05)*22050)]).max())
for t in[st['a']+(st['b']-st['a'])*q for q in(.15,.5,.85)]:
    x=m[int(t*22050):int((t+4)*22050)];k=int((t-st['a']+PRE)*22050);z=v[k-2205:k+len(x)+2205];c=np.correlate(z,x,'valid') if 0 else __import__('scipy.signal').signal.fftconvolve(z,x[::-1],'valid');print('audio offset ms',round((np.argmax(c)-2205)/22.05,2))
S=[A[int(q*(len(A)-1))] for q in np.linspace(.002,.999,12)];cv2.imwrite('check.png',np.vstack([np.hstack(S[i:i+4]) for i in(0,4,8)]))
