"""A rough MusicXML from a Finale PDF, for pieces with no Finale file.
Reads the music font's symbols: noteheads, clefs, accidentals, plus staff lines and barlines.
Pitch comes from staff position and clef; rhythm from spacing (Finale spaces notes by length),
so durations are only roughly right. Good enough for matching to the recording and for reels.
python3 pdf2xml.py   (cfg: pages [first, last], staves per system, pdf2xml: {clefs: {"part": "treble"}, skip_heads: []})
writes in/xml-01.musicxml and prints what it found per system."""
import json,collections,pdfplumber,numpy as np,xml.sax.saxutils as X
C=json.load(open('cfg.json'));P2=C.get('pdf2xml',{});NS=C['staves']
HEADS={'œ':'q','˙':'h','w':'w','W':'w','Ó':'q','Ò':'h','Ï':'q','Î':'h','˜':'q','Ú':'q'}  # Maestro: filled, half, whole, x and diamond heads
CLEF={'&':'treble','?':'bass','B':'c'}
STEP0={'treble':(4,2),'bass':(2,4),'alto':(3,3),'tenor':(3,1)}  # bottom line: (octave, step index C=0..B=6)
NAMES='CDEFGAB';SEMI=[0,2,4,5,7,9,11]
pdf=pdfplumber.open('in/score.pdf');a,b=C['pages']
def staves(p):
    L=[l for l in p.lines if abs(l['top']-l['bottom'])<.6 and l['x1']-l['x0']>120]
    ys=sorted({round(l['top'],1) for l in L});S=[]
    for y in ys:
        five=[q for q in ys if y-.3<=q<=y+30]
        if len(five)>=5:
            d=np.diff(five[:5])
            if d.max()-d.min()<.6 and 3<d.mean()<12 and (not S or y>S[-1][0]+4*S[-1][1]+1):
                xs=[l for l in L if abs(l['top']-y)<.6];S.append((y,float(d.mean()),min(l['x0'] for l in xs),max(l['x1'] for l in xs)))
    return S
def main():
    global systems,report
    systems=[];report=[]
    for pg in range(a,b+1):
        p=pdf.pages[pg-1];H=p.height;S=staves(p)
        if not S: continue
        if len(S)%NS: raise SystemExit(f'page {pg}: {len(S)} staves, not a multiple of {NS}. Set cfg staves or pdf2xml.staves')
        V=[l for l in p.lines if abs(l['x0']-l['x1'])<.6]
        ch=[c for c in p.chars if 'Maestro' in c['fontname'] or 'Finale' in c['fontname']]
        for i in range(0,len(S),NS):
            st=S[i:i+NS];top=st[0][0];bot=st[-1][0]+4*st[-1][1]
            # barlines: vertical lines covering a whole staff
            bx=sorted({round(l['x0'],1) for l in V if all(abs(l['top']-y)<1.2 and abs(l['bottom']-(y+4*sp))<1.2 for y,sp,_,_ in st[:1]) or (NS>1 and l['top']<=top+1.2 and l['bottom']>=bot-1.2 and l['bottom']-l['top']<bot-top+2.5)})  # stems run past the staff; barlines stop at it
            merged=[]
            for x in bx:
                if not merged or x-merged[-1]>3: merged.append(x)
            x0,x1=st[0][2],st[0][3]
            if not merged or merged[0]>x0+3: merged=[x0]+merged
            if merged[-1]<x1-3: merged.append(x1)
            parts=[]
            for k,(y,sp,_,_) in enumerate(st):
                lo,hi=y-6*sp,y+10*sp
                if k: lo=max(lo,(st[k-1][0]+4*st[k-1][1]+y)/2)
                if k+1<NS: hi=min(hi,(y+4*sp+st[k+1][0])/2)
                mine=[c for c in ch if lo<=H-c['matrix'][5]<=hi]
                cl=[(c['x0'],c['text'],H-c['matrix'][5]) for c in mine if c['text'] in CLEF and c['size']>=.6*max(cc['size'] for cc in mine)];notes=[];acc=[]
                for c in mine:
                    yy=H-c['matrix'][5];step=round((y+4*sp-yy)/(sp/2))
                    if c['text'] in 'b#nµ∫‹' and c['size']>0: acc.append((c['x0'],step,{'b':-1,'#':1,'n':0,'µ':-2,'∫':-2,'‹':2}.get(c['text'],0)))
                    if c['text'] in HEADS: notes.append(dict(x=c['x0'],step=step,grace=c['size']<.8*max(cc['size'] for cc in mine)))
                def clef_at(x):
                    prev=[q for q in cl if q[0]<=x+1] or cl[:1] or [(0,'&',y+3*sp)]
                    _,t,yy=max(prev);
                    if t=='B': return 'alto' if abs(yy-(y+2*sp))<sp*.6 else 'tenor'
                    return CLEF[t]
                out=[]
                for n in notes:
                    o,s0=STEP0[clef_at(n['x'])];d=s0+n['step'];oc=o+d//7;st7=d%7
                    al=[q[2] for q in acc if 0<n['x']-q[0]<14 and q[1]==n['step']]
                    if al: alter=al[-1]
                    else: # earlier accidental on this line in the same bar
                        bar=[m for m in merged if m<=n['x']][-1];prev=[q for q in acc if bar<q[0]<n['x'] and q[1]==n['step']];alter=prev[-1][2] if prev else 0
                    tr=P2.get('transpose',{}).get(str(k+1),0)  # sounding = written + semitones (horn in F: -7)
                    m_=12*(oc+1)+SEMI[st7]+alter+tr;o2,r2=divmod(m_,12);sp_=[(0,0),(0,1),(1,0),(1,1),(2,0),(3,0),(3,1),(4,0),(4,1),(5,0),(5,1),(6,0)][r2]
                    out.append(dict(n,oct=o2-1,st=sp_[0],alter=sp_[1],midi=m_))
                parts.append(out)
            fx=min([n['x'] for q in parts for n in q] or [merged[0]])  # the clef and key take room, not time
            if len(merged)>1 and merged[0]<fx-1<merged[1]: merged[0]=fx-1
            systems.append(dict(pg=pg,bars=merged,parts=parts))
            report.append((pg,len(merged)-1,[len(q) for q in parts],[f"{NAMES[m['st']]}{'b#'[m['alter']>0] if m['alter'] else ''}{m['oct']}" for m in sorted(parts[0],key=lambda m:m['x'])[:6]]))
    UNIT=2.0  # one division per 2 points of width
    parts=[[] for _ in range(NS)];nb=0
    for si,s in enumerate(systems):
        for bi,(b0,b1) in enumerate(zip(s['bars'],s['bars'][1:])):
            nb+=1;L=max(1,round((b1-b0)/UNIT))
            for k in range(NS):
                ev=collections.OrderedDict()
                for n in sorted(s['parts'][k],key=lambda n:n['x']):
                    if b0-1<=n['x']<b1-1: ev.setdefault(round((n['x']-b0)/UNIT),[]).append(n)
                xs=list(ev);m=[f'<measure number="{nb}">']
                if bi==0: m.append('<print new-system="yes"/>' if si else '')
                if nb==1: m.append('<attributes><divisions>4</divisions></attributes><direction><sound tempo="TEMPO"/></direction>')
                pos=0
                for j,x in enumerate(xs):
                    x=min(max(x,pos),L-1)
                    if x>pos: m.append(f'<forward><duration>{x-pos}</duration></forward>');pos=x
                    d=max(1,(min(xs[j+1],L) if j+1<len(xs) else L)-pos)
                    for c,n in enumerate(sorted({(q['oct'],q['st'],q['alter']):q for q in ev[xs[j]]}.values(),key=lambda q:q['midi'])):
                        g='<grace/>' if n['grace'] else ''
                        m.append(f"<note>{g}{'<chord/>' if c else ''}<pitch><step>{NAMES[n['st']]}</step>{f'<alter>{n[chr(97)+chr(108)+chr(116)+chr(101)+chr(114)]}</alter>' if n['alter'] else ''}<octave>{n['oct']}</octave></pitch>{'' if n['grace'] else f'<duration>{d}</duration>'}</note>")
                    if not ev[xs[j]][0]['grace']: pos+=d
                if pos<L: m.append(f'<forward><duration>{L-pos}</duration></forward>')
                m.append('</measure>');parts[k].append(''.join(m))
    tot=sum(round((b1-b0)/UNIT) for s in systems for b0,b1 in zip(s['bars'],s['bars'][1:]))/4  # quarters
    import glob,soundfile as sf
    rec=glob.glob('in/recording.*')[0];T=sf.info(rec).duration;tempo=round(tot*60/max(1,T*.92),2)
    xml=['<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><identification><encoding><software>pdf2xml (Claude, from the PDF)</software></encoding></identification><part-list>']
    xml+= [f'<score-part id="P{k+1}"><part-name>staff {k+1}</part-name></score-part>' for k in range(NS)]+['</part-list>']
    for k in range(NS): xml.append(f'<part id="P{k+1}">'+''.join(parts[k]).replace('TEMPO',str(tempo))+'</part>')
    xml.append('</score-partwise>');open('in/xml-01.musicxml','w').write(''.join(xml))
    for r in report: print(r)
    print(len(systems),'systems',nb,'bars','tempo',tempo,'notes',sum(len(q) for s in systems for q in s['parts']))

if __name__=='__main__': main()
