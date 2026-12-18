"""Talks to Tyler's private score storage through the link he gave Claude.
python3 store.py list | pull ID | say ID '{"state":"working"}' | push ID work|video|thumb|reels
The link comes from link.txt in the working folder (never put that file in the repo)."""
import os,sys,json,time,glob,requests,urllib.parse as u
B=(os.environ.get('SCORES_LINK') or open('link.txt').read()).strip().rstrip('/')+'/api/';PART=16*1024*1024
def call(m,p,**k):
    for i in range(5):
        try:
            r=requests.request(m,B+p,timeout=300,**k)
            if r.status_code<500: break
        except requests.ConnectionError:
            if i==4: raise
        time.sleep(2*2**i)
    if not r.ok: raise SystemExit(f'{m} {p}: {r.status_code} {r.text[:200]}')
    return r
def stage(p):
    a,s,m=(p.get(k) or {} for k in('piece','status','marks'))
    if a.get('finished'): return 'finished'
    if not a.get('sent'): return 'draft'
    if s.get('for')!=a['sent']: return 'NEW: match it'
    if s.get('state')=='question': return 'waiting for his answer'
    if s.get('state')!='review': return 'NEW: match it (an earlier run stopped partway)'
    if not m.get('ready'): return 'he is reviewing'
    return 'done, with him' if (s.get('video') or {}).get('marks')==m.get('at') and 'out/video.mp4' in p['files'] else 'READY: make the video'
def pieces(): return call('GET','pieces').json()['pieces']
def one(i): return next(p for p in pieces() if p['id']==i)
def get(i,f,to):
    os.makedirs(os.path.dirname(to) or '.',exist_ok=True)
    with call('GET',f'file/{i}/{f}',stream=True) as r,open(to,'wb') as o:
        for c in r.iter_content(1<<20): o.write(c)
def put(i,f,src):
    n=os.path.getsize(src)
    if n<=PART: return call('PUT',f'file/{i}/{f}',data=open(src,'rb').read())
    k='id='+u.quote(call('POST',f'big/{i}/{f}').json()['id'],safe='');parts=[]
    with open(src,'rb') as o:
        while (b:=o.read(PART)): parts.append(call('PUT',f'big/{i}/{f}?{k}&part={len(parts)+1}',data=b).json())
    call('POST',f'big/{i}/{f}?{k}',json=parts)
def say(i,**v):
    """merge into status.json; "for" ties it to what he sent"""
    p=one(i);s={**(p.get('status') or {}),**v,'for':(p.get('piece') or {}).get('sent'),'at':int(time.time()*1000)};call('PUT',f'file/{i}/status.json',data=json.dumps(s));return s
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='list':
        for p in pieces():
            x=p.get('piece') or {};s=p.get('status') or {}
            link=x.get('youtube') and s.get('linked')!=x['youtube']
            print(f"{p['id']:40} {stage(p):45} {p['bytes']/1e6:.0f} MB  {x.get('title')} / {x.get('who')}"+(f"  THUMB: system {x['thumb']['sys']}" if x.get("thumb") and s.get("thumbFor")!=x["thumb"]["at"] else "")+("  REELS: "+(x["reels"].get("ask") or "make a set") if x.get("reels") and s.get("reelsFor")!=x["reels"]["at"] else "")+(f"  ADD LINK {x['youtube']}" if link else ''))
    elif a[0]=='pull':
        p=one(a[1]);json.dump(p,open('piece.json','w'),indent=1);print(json.dumps({k:p.get(k) for k in('piece','status')},indent=1))
        for f in p['files']:
            if f.startswith('in/') or f=='marks.json' or (f.startswith('work/') and len(a)>2): get(a[1],f,f);print(f,p['files'][f])
    elif a[0]=='say': print(say(a[1],**json.loads(a[2])))
    elif a[0]=='push':
        i=a[1]
        if a[2]=='work':
            for f in sorted(glob.glob('work/**/*.*',recursive=True),key=lambda f:f.endswith('project.json')): put(i,f,f) # project.json last
        elif a[2]=='flac': # lossless copy, then drop the original
            put(i,'in/recording.flac','in/recording.flac')
            for f in one(i)['files']:
                if f in('in/recording.wav','in/recording.aif','in/recording.aiff'): call('DELETE',f'file/{i}/{f}')
        elif a[2]=='reels': # replaces the whole set
            new=sorted(glob.glob('out/reel-*.mp4'))
            for f in new: put(i,f,f)
            for f in one(i)['files']:
                if f.startswith('out/reel-') and f not in new: call('DELETE',f'file/{i}/{f}')
        else: f={'video':'out/video.mp4','thumb':'out/thumbnail.png'}[a[2]];put(i,f,f)
        print('sent')
