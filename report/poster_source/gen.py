N,GO,R,GR,OR='#0b2261','#ffc20e','#c00000','#2e7d4f','#b45f06'
BC=dict(A='#fdd98c',C='#b9dcf5',G='#c5e8b7',T='#e6c7ef')
def cod(c,z,bad=-1):return '<span class=cod>'+''.join(f'<i style="width:{z}px;height:{z}px;font-size:{z*.6:.0f}px;background:{R if k==bad else BC[b]};color:{"#fff" if k==bad else N}">{b}</i>' for k,b in enumerate(c))+'</span>'
AR='<svg class=ar viewBox="0 0 60 24"><path d="M2 12H48" stroke="currentColor" stroke-width="5"/><path d="M42 2L58 12L42 22Z" fill="currentColor"/></svg>'
def sec(t,b,c=''):return f'<section class="{c}"><h2>{t}</h2><div class=b>{b}</div></section>'
# ---- datapath
def box(x,y,w,h,a,b='',f='#eaf0fa',s=N,c=N):
    m=y+h/2;t=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{f}" stroke="{s}" stroke-width="2.5"/>'
    if b:t+=f'<text x="{x+w/2}" y="{m-5}" class=t1 fill="{c}">{a}</text><text x="{x+w/2}" y="{m+23}" class=t2 fill="{c}">{b}</text>'
    else:t+=f'<text x="{x+w/2}" y="{m+8}" class=t1 fill="{c}">{a}</text>'
    return t
def ln(p,c=N,e=1,w=3.5):return f'<path d="{p}" fill="none" stroke="{c}" stroke-width="{w}" {"marker-end='url(#"+("g" if c==GR else "r" if c==R else "n")+")'" if e else ""}/>'
DEF='<defs>'+''.join(f'<marker id="{i}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="4.6" markerHeight="4.6" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{c}"/></marker>' for i,c in(('n',N),('g',GR),('r',R)))+'</defs>'
X=[0,212,424,636,848];W=170
s=f'<svg viewBox="0 0 1020 560" class=dia>{DEF}'
for k,(x,t) in enumerate(zip(X,('Read','Group','Compare','Record','Decide'))):s+=f'<circle cx="{x+22}" cy="24" r="21" fill="{R}"/><text x="{x+22}" y="32" class=t1 fill="#fff">{k+1}</text><text x="{x+54}" y="33" class=t0 fill="{N}">{t}</text>'
Y=[66,196,326];H=94
s+=box(X[0],Y[0],W,H,'Healthy ROM','256 × 2',"#e0f2e6",GR)+box(X[1],Y[0],W,H,'Shift register','6 bits',"#e0f2e6",GR)+box(X[2],Y[0],W+60,H,'ATG comparator','finds the start codon',"#e0f2e6",GR)
for k in(1,2):s+=box(X[0],Y[k],W,H,f'Copy {k} ROM','2048 × 2')+box(X[1],Y[k],W,H,'Shift register','6 bits')+box(X[2],Y[k],W,H,f'Classifier {k}','code ROM 64 × 5','#fff1cf',GO)+box(X[3],Y[k],W,H,f'Recorder {k}','place, count, type','#fff1cf',GO)
s+=box(X[4],Y[1],W,Y[2]+H-Y[1],'','','#fbdcdc',R)
s+=f'<text x="{X[4]+85}" y="{Y[1]+38}" class=t1 fill="{N}">Decoder</text>'+''.join(f'<text x="{X[4]+85}" y="{Y[1]+86+i*48}" class=t3 fill="{c}">{t}</text>' for i,(t,c) in enumerate((('NORMAL',GR),('CARRIER',OR),('AFFECTED',R))))
for k in range(3):s+=ln(f'M{W} {Y[k]+47+(18 if 0 else 0)}H{X[1]-3}',GR if k==0 else N)
s+=ln(f'M{X[1]+W} {Y[0]+47}H{X[2]-3}',GR)
s+=ln(f'M{X[1]+W+20} {Y[0]+47}V{Y[2]+24}H{X[2]-3}',GR)+ln(f'M{X[1]+W+20} {Y[1]+24}H{X[2]-3}',GR)
for k in(1,2):
    s+=ln(f'M{X[1]+W} {Y[k]+66}H{X[2]-3}')+ln(f'M{X[2]+W} {Y[k]+47}H{X[3]-3}')+ln(f'M{X[3]+W} {Y[k]+47}H{X[4]-3}')
s+=box(0,470,1018,78,'Control unit: five-state FSM, address counter, mod-3 counter','',N,N,'#fff')
for x in X:s+=ln(f'M{x+85} 470V{Y[2]+H+4}')
s+='</svg>';DP=s
# ---- FSM
s=f'<svg viewBox="0 0 1020 258" class=dia>{DEF}'
S=(('IDLE','000','waits for Start'),('SEARCH','001','looks for ATG'),('READ','010','checks codons'),('STOP FOUND','011','ends reading'),('REPORT','100','shows the result'))
for k,(a,b,c) in enumerate(S):
    x=88+k*211;f=R if k==4 else N
    s+=f'<ellipse cx="{x}" cy="138" rx="78" ry="58" fill="{f}"/><text x="{x}" y="136" class=t1 style="font-size:{21 if k==3 else 25}px" fill="#fff">{a}</text><text x="{x}" y="164" class=t2 fill="#fff">{b}</text><text x="{x}" y="232" class=t2 fill="{N}">{c}</text>'
    if k<4:s+=ln(f'M{x+79} 138H{x+130}')+f'<text x="{x+105}" y="122" class=t2 fill="{R}" font-weight="700">{("Start","ATG","End","")[k]}</text>'
s+=ln('M932 79V34H88V77')+f'<text x="510" y="24" class=t2 fill="{R}" font-weight="700">Reset</text></svg>';FS=s
# ---- result pieces
V=dict(NORMAL='vn',CARRIER='vc',AFFECTED='va')
T='<table><tr><th>No.<th class=l>Patient<th>Copy 1<th>Copy 2<th>Result</tr>'
for k,(a,b,c,v) in enumerate((('Healthy','no change','no change','NORMAL'),('Harmless change','codon 6, silent','no change','NORMAL'),('Sickle cell carrier','codon 6, missense','no change','CARRIER'),('Sickle cell disease','codon 6, missense','codon 6, missense','AFFECTED'),('β-thalassaemia carrier','codon 15, nonsense','no change','CARRIER'),('β-thalassaemia major','codon 15, nonsense','codon 15, nonsense','AFFECTED'),('Sickle + β-thalassaemia','codon 6, missense','codon 15, nonsense','AFFECTED'),('HbE + β-thalassaemia','codon 15, nonsense','codon 26, missense','AFFECTED'))):T+=f'<tr><td>{k}<td class=l>{a}<td>{b}<td>{c}<td><b class={V[v]}>{v}</b></tr>'
T+='</table>'
B=''
for l,p in(('1st letter',(8,134,8)),('2nd letter',(0,148,2)),('3rd letter',(108,38,4))):
    B+=f'<div class=br><span>{l}</span><div>'+''.join(f'<i style="flex:{n};background:{c}">{n if n>9 else ""}</i>' for n,c in zip(p,(GR,OR,R)) if n)+'</div></div>'
typ=''.join(f'<div><h4 style="color:{c}">{t}</h4>{cod(a,41)}{AR}{cod(b,41,m)}<p>{d}</p><b class={v}>{w}</b></div>' for t,a,b,m,d,w,v,c in(('Silent','GAG','GAA',-1,'Same amino acid','Harmless','vn',GR),('Missense','GAG','GTG',1,'Different amino acid','Harmful','va',R),('Nonsense','TGG','TAG',1,'Becomes a STOP codon','Harmful','va',R)))
L=sec('Introduction','<p>Sickle cell disease is an inherited blood disorder caused by a change in one gene, <em>HBB</em> [1], [2]. India’s national mission aims to eliminate it by 2047. By June 2026 about <b>7 crore</b> people had been screened, and over <b>20 lakh</b> carriers were found [3].</p><p>DNA is written with four letters and read three at a time. Each group of three is a <b>codon</b>. Our circuit checks every codon in both copies of a patient’s gene against the healthy gene.</p>')
L+=sec('Problem Definition','<p>Not every DNA change causes disease. A circuit that only compares letters raises <b>false alarms</b> for harmless changes. It also cannot tell a carrier from a patient. A circuit is needed that checks the <b>effect</b> of each change in <b>both copies</b>.</p>')
L+=sec('Objectives','<ol><li>Read DNA as binary data and group it into codons.</li><li>Convert codons to amino acids and classify every change.</li><li>Report Normal, Carrier or Affected.</li><li>Show the position, number and type of changes.</li><li>Verify all 450 possible single-letter changes.</li></ol>')
L+=sec('Methodology',f'<p class=enc><b>Binary code:</b> A = 00, &nbsp;C = 01, &nbsp;G = 10, &nbsp;T = 11. One codon is 6 bits.</p>{DP}<p class=cap>Fig. 1. Datapath. The healthy codon (green) goes to both classifiers.</p><div class=typ>{typ}</div><p class=cap>Fig. 2. How the classifier sorts each change.</p>{FS}<p class=cap>Fig. 3. Control unit: a five-state Moore machine.</p>','grow')
Q=sec('Tools and Components','<ul><li><b>Logisim-evolution:</b> circuit design and simulation [5].</li><li><b>State table and K-maps:</b> FSM designed by hand [6].</li><li><b>Python:</b> independent program that checks every result.</li><li><b>Components:</b> ROMs, shift registers, counters, comparators, flip-flops, logic gates, hex displays and LEDs.</li></ul>')
Q+=sec('Results and Discussion',f'<div class=st><div><b>450</b>single-letter changes</div><div><b>5,000</b>random patients</div><div class=z><b>0</b>wrong results</div><div><b>168</b>clocks for a full scan</div></div>{T}<p class=cap>Table 1. Result for each of the eight stored example patients.</p><div class=two><figure><img src=panel.png><figcaption>Fig. 4. Logisim panel for patient 7.</figcaption></figure><figure><img src=site.png><figcaption>Fig. 5. Website showing codon 6 of patient 3.</figcaption></figure></div><div class=ch><div class=bars>{B}<div class=lg><span style="--c:{GR}">116 silent</span><span style="--c:{OR}">320 missense</span><span style="--c:{R}">14 nonsense</span></div></div><p><b>25.8% fewer alarms.</b> 116 of the 450 changes are harmless, and our circuit ignores them. </p></div><p class=cap>Fig. 6. The 450 changes, by position of the changed letter in the codon.</p>','grow')
Q+=sec('Conclusions','<p>A small digital circuit can read DNA and decide whether a change is harmful, <b>without a processor or software</b>. Testing exposed an error in version 1, which stopped too early in 1.82% of random patients. A separate stop flag for each copy fixed it.</p>')
Q+=sec('Outcome and Future Scope','<ul><li><b>Outcome:</b> a working Logisim circuit, with a website for demonstration.</li><li><b>Limits:</b> stored DNA, first 50 codons, changed letters only. Not a medical device.</li><li><b>Future:</b> hardware kit, input from a DNA sequencer, full gene.</li></ul>')
Q+=sec('References','<p>[1] G. J. Kato et al., “Sickle cell disease,” <em>Nat. Rev. Dis. Primers</em>, vol. 4, 18010, 2018. &ensp;[2] V. M. Ingram, <em>Nature</em>, vol. 178, pp. 792–794, 1956. &ensp;[3] Press Information Bureau, Govt. of India, PRID 2146906 (2025) and 2275074 (2026). &ensp;[4] NCBI RefSeq NM_000518.5, <em>HBB</em> mRNA. &ensp;[5] Logisim-evolution, github.com/logisim-evolution. &ensp;[6] M. M. Mano and M. D. Ciletti, <em>Digital Design</em>, 6th ed., 2018.</p>','ref')
Q=Q.replace('eight stored example patients.','eight stored example patients. Healthy sequence from [4].')
hero=f'''<div class=hero><div class=hl><h3>One wrong letter causes the disease</h3>
<div class=row><span>Healthy</span>{cod("GAG",84)}{AR}<b>Glutamate</b><img src=round.jpg></div>
<div class=row><span>Sickle cell</span>{cod("GTG",84,1)}{AR}<b>Valine</b><img src=sickle.jpg></div></div>
<div class=hr><h3>Our circuit finds it and gives one result</h3><div class=vs><div class=vn><b>NORMAL</b>No harmful copy</div><div class=vc><b>CARRIER</b>One harmful copy</div><div class=va><b>AFFECTED</b>Two harmful copies</div></div>
<p>Built only from gates, flip-flops, counters and memory</p></div></div>'''
css=f'''@page{{size:594mm 841mm;margin:0}}*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:2245px;height:3177px;font:400 29.5px/1.33 Lato;color:{N};background:#dfe7f5;-webkit-print-color-adjust:exact;display:flex;flex-direction:column;overflow:hidden}}
header{{background:#fff;padding:34px 56px 30px;display:flex;align-items:center;gap:50px;border-bottom:10px solid {GO}}}header img{{width:220px}}header div{{flex:1;text-align:center;padding-right:0}}
h1{{white-space:nowrap;font:800 63px/1.12 Lato;color:{R};margin:8px 0 14px;letter-spacing:-.5px}}.col{{font-weight:700;font-size:36px}}.tm{{font-size:32px;font-weight:600}}.tm span{{margin:0 18px}}.gd{{font-size:28px;margin-top:4px}}header em{{position:absolute;right:50px;top:24px;color:#4b2a7b;font-size:28px;font-weight:600}}
.hero{{background:{N};color:#fff;padding:32px 56px;display:grid;grid-template-columns:1.12fr 1fr;gap:64px;align-items:center}}h3{{font:700 42px/1.2 Lato;margin-bottom:20px}}
.row{{display:flex;align-items:center;gap:22px;margin-top:14px;font-size:32px}}.row>span:first-child{{width:178px;font-weight:600}}.row>b{{width:176px}}.row img{{height:124px;width:290px;object-fit:cover;border-radius:12px;margin-left:auto}}
.cod{{display:inline-flex;gap:5px;vertical-align:middle}}.cod i{{font-style:normal;font-weight:800;border-radius:8px;display:flex;align-items:center;justify-content:center}}.ar{{width:54px;height:24px;vertical-align:middle;margin:0 8px;flex:none}}
.vs{{display:flex;gap:18px}}.vs div{{flex:1;border-radius:16px;padding:26px 8px;text-align:center;font-size:27px}}.vs b{{display:block;font-size:37px;font-weight:800;margin-bottom:4px}}.hr p{{margin-top:22px;font-size:30px}}
.vn{{background:#d9f0e1;color:#1d5c38}}.vc{{background:#ffebb8;color:#7a4300}}.va{{background:#fbd9d9;color:#a00000}}
main{{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:28px;padding:28px 36px 30px;min-height:0}}.c{{display:flex;flex-direction:column;gap:20px;min-height:0}}
section{{background:#fff;border-radius:16px;overflow:hidden}}section.grow{{flex:1;display:flex;flex-direction:column}}section.grow .b{{flex:1;display:flex;flex-direction:column;justify-content:space-between}}
h2{{background:{GO};font:800 35px/1.15 Lato;padding:8px 28px;color:{N}}}.b{{padding:14px 28px 16px}}.b p+p{{margin-top:12px}}
ol,ul{{padding-left:40px}}li{{margin:5px 0}}li::marker{{color:{R};font-weight:800}}
.dia{{width:100%;display:block}}text{{text-anchor:middle;font-family:Lato}}.t0{{text-anchor:start;font-size:27px;font-weight:800}}.t1{{font-size:21.5px;font-weight:700}}.t2{{font-size:19.5px}}.t3{{font-size:25px;font-weight:800}}
.b p.cap,figcaption{{font-size:23px;text-align:center;font-style:italic;margin:4px 0 0}}
.typ{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;text-align:center}}.typ>div{{border:2.5px solid #cfd9ec;border-radius:14px;padding:12px 4px 14px;font-size:26px}}.typ h4{{font-size:30px;margin-bottom:6px}}.typ .cod i{{border-radius:6px}}.typ .cod{{gap:3px}}.typ .ar{{width:28px;margin:0 3px}}.typ p{{margin:8px 0}}.typ b{{padding:3px 22px;border-radius:20px}}
.tools{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.tools div{{background:#eef3fb;border-radius:12px;padding:10px 18px;font-size:26px}}.tools b{{display:block;font-size:29px}}.b p.comp{{margin-top:14px}}
.st{{display:flex;gap:16px}}.st div{{flex:1;text-align:center;font-size:25px;background:#eef3fb;border-radius:14px;padding:8px}}.st b{{display:block;font:800 62px/1.1 Lato}}.st .z{{background:{GR};color:#fff}}
table{{border-collapse:collapse;width:100%;font-size:24.5px}}th{{background:{N};color:#fff;padding:7px}}td{{padding:3px 6px;text-align:center;border-bottom:1.5px solid #d5deef}}.l{{text-align:left}}td b{{display:block;border-radius:8px;padding:1px 0}}
.two{{display:grid;grid-template-columns:.8fr 1fr;gap:20px;align-items:end;width:97%;margin:0 auto}}.two img{{width:100%;display:block;border:2px solid #cfd9ec;border-radius:10px}}
.ch{{display:grid;grid-template-columns:1.35fr 1fr;gap:26px;align-items:center;font-size:27px}}.br{{display:flex;align-items:center;margin-bottom:8px;font-size:24px}}.br span{{width:132px}}.br div{{flex:1;display:flex;height:46px;gap:3px}}.br i{{font-style:normal;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center}}
.lg{{display:flex;gap:18px;margin-left:100px;font-size:22px;white-space:nowrap}}.lg span::before{{content:"";display:inline-block;width:18px;height:18px;border-radius:4px;background:var(--c);margin-right:7px}}
.ref p{{font-size:21px;line-height:1.36}}'''
open('poster.html','w').write(f'''<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Digital Logic-Based DNA Mutation Detector for Sickle Cell Disease</title><style>{css}</style><body><header><em>Go, change the world</em><img src=logo.png><div><p class=col>RV College of Engineering, Bengaluru – 560059</p><h1>Digital Logic-Based DNA Mutation Detector for Sickle Cell Disease</h1><p class=tm><span>Lakkuru Ramteja (1RV25CS093)</span><span>Kushal M R (1RV25CS091)</span><span>Manas Saxena (1RV25CS096)</span></p><p class=gd>Department of Computer Science and Engineering &ensp;|&ensp; Guide: Dr. Ramesh K B</p></div></header>{hero}<main><div class=c>{L}</div><div class=c>{Q}</div></main></body></html>''')
