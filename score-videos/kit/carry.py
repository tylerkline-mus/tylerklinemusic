"""An updated score for a piece that's already been timed: no matching needed, even if systems moved.
Put the stored work/project.json in old.json and marks.json beside it (if there is one), the new files in in/, start cfg.json from old.json's cfg, then: python3 carry.py
Writes ref.json, onsets.json and cfg keep, trim, front. Then crop, data.py, bars.py as usual. Bars are recognized by their music, so renumbering is fine."""
from lib import *
from bars import prints
import difflib,os
O=json.load(open('old.json'));K=json.load(open('marks.json')) if os.path.exists('marks.json') else None
if K and K.get('made',1)!=O.get('made',1): K=None
n=len(O['sys']);T=K['m'] if K else [s['t'] for s in O['sys']];OK=K['ok'] if K else [int(bool(s.get('ok'))) for s in O['sys']]
SH={};cnt={}
for s,t,ok in zip(O['sys'],T,OK): SH[(s['mov'],s['bar'])]=(t,ok,s['why'])
out=[];keep=[];base=0;changed=[];moved=0
for mi,mv in enumerate(movements()):
    d=load(mv['xml'],mv.get('repeats',C.get('repeats',True)),mv.get('bars'));new=prints(d);old=[b for b in O['bars'] if b[2]==mi];to={}
    for a,b,k in difflib.SequenceMatcher(None,[b[4] for b in old],new,autojunk=False).get_matching_blocks():
        for j in range(k): to[b+j]=a+j
    # a changed bar between two known bars keeps its place when the count is the same
    i=0;odd=set()
    while i<len(new):
        if i in to: i+=1;continue
        j=i
        while j<len(new) and j not in to: j+=1
        a=to.get(i-1,-1)+1;b=to.get(j,len(old));odd|=set(range(i,j))
        if b-a==j-i:
            for z in range(i,j): to[z]=a+z-i
        i=j
    end=O['bars'].index(old[-1]);last=old[-1][3]+3
    qs=[b[1] for b in d['bars']];kn=sorted(to);tm=lambda i:old[to[i]][3] if i in to else float(np.interp(qs[i],[qs[k] for k in kn],[old[to[k]][3] for k in kn]))
    changed+=[(mv['name'],d['bars'][i][0]) for i in sorted(odd)];at={round(q,3):i for i,q in enumerate(qs)}
    for k,s in enumerate(d['shows']):
        i=at[round(s['q'],3)];name=s['bar']+(' (repeat)' if s['rep'] else '');o=old[to[i]] if i in to else None;q=o and SH.get((mi,o[0]+(' (repeat)' if o[1]>1 else '')));t=round(tm(i),2)
        if i not in to: ok,why=0,'New music here: placed between the bars around it'
        elif q: t,ok,why=q;why=why if not ok else ''
        else: ok,why=0,'This bar starts a system now: placed from the earlier timing';moved+=1
        if i in odd and i in to: ok=0;why='The music in this bar changed: check that it still fits'
        out.append(dict(show=len(out)+1,mov=mi,first=k==0,sys=base+s['sys'],bar=s['bar'],rep=s['rep'],t0=t,fit=t,snap=t,st=0,kind='note',res=0,sp=0));keep.append(dict(bar=name,mov=mi,t=t,ok=int(bool(ok)),why=why))
    base+=0 if mv.get('bars') else d['nsys']
json.dump(out,open('ref.json','w'));json.dump([[o,1] for o in O['on']],open('onsets.json','w'))
c=json.load(open('cfg.json'));c['keep']=keep;c['man']={}
if K: c['trim']={k:K[k] for k in('a','b','fi','fo') if k in K};c['next']=bool(K.get('next',O.get('next')));c['front']=K.get('front')
json.dump(c,open('cfg.json','w'),indent=1)
print(len(out),'turns,',sum(k['ok'] for k in keep),'already checked,',moved,'at new places; bars with changed music:',changed or 'none','; music bars before/after:',len(O['bars']),sum(1 for _ in changed))
