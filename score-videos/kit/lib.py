"""Any number of parts; repeats are unrolled into playing order. Systems come out once per showing."""
import numpy as np,json,xml.etree.ElementTree as ET
C=json.load(open('cfg.json'));EXTRA=set(C.get('extra_systems',[])) # bars that start a system in the PDF but not in the MusicXML
S={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def load(path,repeats=True,bars=None):
    """bars=[first,last] takes one movement out of a file that holds several; system numbers stay those of the whole file"""
    P=[p.findall('measure') for p in ET.parse(path).getroot().findall('part')];NM=len(P[0])
    div=[1.]*len(P);tr=[0]*len(P);M=[];ss=[0]*NM;cur=-1
    for k in range(NM):
        m=P[0][k];pr=m.find('print')
        if k==0 or (pr is not None and 'yes' in (pr.get('new-page'),pr.get('new-system'))) or m.get('number') in EXTRA: cur+=1
        ss[k]=cur;L=0.;N=[];T=[];F=[];fw=bw=False
        for pi,part in enumerate(P):
            t=last=0.;trem={}
            for e in part[k]:
                if e.tag=='attributes':
                    if e.findtext('divisions'): div[pi]=float(e.findtext('divisions'))
                    if e.find('transpose') is not None: tr[pi]=int(e.findtext('transpose/chromatic'))+12*int(e.findtext('transpose/octave-change') or 0)
                elif e.tag=='backup': t-=float(e.findtext('duration'))/div[pi]
                elif e.tag=='forward': t+=float(e.findtext('duration'))/div[pi]
                elif e.tag=='barline' and e.find('repeat') is not None: 
                    if e.find('repeat').get('direction')=='forward': fw=True
                    else: bw=True
                if e.tag in('sound','direction'):
                    s=e if e.tag=='sound' else e.find('sound')
                    if s is not None and s.get('tempo'): T.append((t,float(s.get('tempo'))))
                if e.tag=='note':
                    d=float(e.findtext('duration') or 0)/div[pi];ch=e.find('chord') is not None;st=last if ch else t
                    if e.find('pitch') is not None:
                        q=e.find('pitch');mm=12*(int(q.findtext('octave'))+1)+S[q.findtext('step')]+float(q.findtext('alter') or 0)+tr[pi];ti=[x.get('type') for x in e.findall('tie')]
                        n=dict(q=st,d=d,m=mm,tied='stop' in ti,grace=e.find('grace') is not None,part=pi,bar=m.get('number'),on=True);N.append(n);tm=e.find('.//tremolo')
                        if tm is not None and tm.get('type')=='start': trem.setdefault('a',[]).append(n)
                        elif tm is not None and tm.get('type')=='stop' and trem.get('a'): trem.setdefault('b',[]).append(n)
                    if e.find('notations/fermata') is not None: F.append((st,max(d,1)))
                    if not ch: last=t;t+=d
                L=max(L,t)
            if trem.get('b'):
                a=min(n['q'] for n in trem['a']);b=max(n['q']+n['d'] for n in trem['b'])
                for n in trem['a']+trem['b']:
                    if n in trem['b']: n['on']=False
                    n['q'],n['d']=a,b-a
        M.append(dict(L=L,N=N,T=T,F=F,fw=fw,bw=bw,num=m.get('number')))
    nums=[m['num'] for m in M];k0=nums.index(str(bars[0])) if bars else 0;k1=nums.index(str(bars[1]))+1 if bars else NM
    order=[];k=k0;start=k0;done=set()
    while k<k1:
        if M[k]['fw']: start=k
        order.append(k)
        if M[k]['bw'] and k not in done:
            done.add(k)
            if (repeats if isinstance(repeats,bool) else repeats[len(done)-1]): k=start;continue
        if M[k]['bw']: start=k+1
        k+=1
    notes=[];shows=[];tempo=[];ferm=[];pos=0.;seen={};bars=[]
    for i,k in enumerate(order):
        seen[k]=seen.get(k,0)+1
        if i==0 or ss[k]!=ss[order[i-1]] or k<order[i-1]: shows.append(dict(sys=ss[k]+1,bar=M[k]['num'],q=pos,rep=seen[k]>1))
        bars.append((M[k]['num'],pos,seen[k]))
        notes+=[dict(n,q=pos+n['q']) for n in M[k]['N']];tempo+=[(pos+a,b) for a,b in M[k]['T']];ferm+=[(pos+a,b) for a,b in M[k]['F']];pos+=M[k]['L']
    tempo=sorted(set(tempo)) or [(0,60)]
    if tempo[0][0]>0: tempo.insert(0,(0,tempo[0][1]))
    def sec(q):
        s=0
        for i,(a,b) in enumerate(tempo):
            e=tempo[i+1][0] if i+1<len(tempo) else 1e9
            if q<=a: break
            s+=(min(q,e)-a)*60/b
        return s
    return dict(notes=notes,shows=shows,length=pos,sec=sec,tempo=tempo,ferm=ferm,bars=bars,nsys=cur+1)
C=json.load(open('cfg.json'))
def movements():
    """[{name,xml,start,end}] in seconds of the recording"""
    return C.get('movements') or [dict(name='',xml='in/xml-01.musicxml',start=C['start'],end=C['end'])]
if __name__=='__main__':
    for m in movements():
        for r in(False,True):
            d=load(m['xml'],r,m.get('bars'));print(m['name'],'repeats' if r else 'no repeats','sec %.1f'%d['sec'](d['length']),'systems',d['nsys'],'shows',len(d['shows']))
        print([(s['sys'],s['bar'],s['rep'],round(d['sec'](s['q']),1)) for s in d['shows']])
        for p in sorted({n['part'] for n in d['notes']}): v=[n['m'] for n in d['notes'] if n['part']==p];print('part',p,len(v),'notes, sounding',min(v),'to',max(v))
