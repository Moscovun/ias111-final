import json,re,difflib,sys,glob,os
MID='--mid' in sys.argv
D='data/mid/' if MID else 'data/'
if MID:
    qs=[];i=1000
    for fn in sorted(glob.glob('data/mid/T*.txt')):
        t=os.path.basename(fn)[:-4]
        for l in open(fn):
            l=l.rstrip('\n')
            if not l.strip(): continue
            f=l.split('|');i+=1
            q={'u':int(f[0]),'t':t,'n':int(f[2]),'q':f[3].strip()}
            if f[1]=='TF':
                q['k']='tf';q['a']=f[4].strip()=='T';rest=f[5:]
            else:
                q['k']='mc';q['o']=[o.strip() for o in f[4].split('@')];q['a']='ABC'.index(f[5].strip());rest=f[6:]
            if rest and rest[0].strip(): q['pg']=rest[0].strip()
            q['id']=i;qs.append(q)
else:
    qs=json.load(open('data/questions.json'))
ex={}
for l in open(D+'explain.txt'):
    l=l.strip()
    if l: k,v=l.split('|',1); ex[k]=v
def norm(s):
    s=re.sub(r'[\u064B-\u065F\u0670\u0640]','',s)
    s=re.sub(r'[أإآ]','ا',s).replace('ة','ه').replace('ى','ي')
    s=re.sub(r'[^\w\s]',' ',s)
    return re.sub(r'\s+',' ',s).strip()
for q in qs:
    q['x']=ex[f"{q['t']}-{q['n']}"]
    q['_k']=norm(q['q']+(' '+str(q['a']) if q['k']=='tf' else ' => '+q['o'][q['a']]))
key=lambda q:f"{q['t']}-{q['n']}"
idx={key(q):i for i,q in enumerate(qs)}
EXCL=[] if MID else [{'T251-9','T241-9'}]
MANUAL=[] if MID else [['T243-8','T242-9'],['T241-27','T233-18'],['T252-4','T241-5'],['T251-19','T242-28'],['T252-8','T243-31'],
['T243-32','T242-33','T241-1'],['T241-26','T233-30'],['T252-6','T233-25'],
['T251-23','T233-29','T232-9'],['T241-30','T232-17'],['T242-21','T232-24'],['T251-20','T241-20','T233-28'],
['T243-30','T242-31'],['T251-33','T242-23','T232-35'],['T251-28','T243-33'],['T252-18','T243-35'],['T252-19','T233-19'],
['T243-18','T242-24'],['T243-4','T241-31'],['T243-20','T241-23','T252-3'],['T243-9','T232-25']]
# union-find groups within unit & same kind
par=list(range(len(qs)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
for i in range(len(qs)):
    for j in range(i+1,len(qs)):
        a,b=qs[i],qs[j]
        if a['u']!=b['u'] or a['k']!=b['k'] or a['t']==b['t']: continue
        if {key(a),key(b)} in EXCL: continue
        r=difflib.SequenceMatcher(None,a['_k'],b['_k']).ratio()
        if r>=0.80: par[f(i)]=f(j)
for grp in MANUAL:
    ids=[idx[k] for k in grp]
    for i in ids[1:]: par[f(i)]=f(ids[0])
from collections import defaultdict
G=defaultdict(list)
for i in range(len(qs)): G[f(i)].append(i)
gid=0
for root,mem in G.items():
    if len(mem)>1:
        gid+=1
        for i in mem: qs[i]['rep']=len(set(qs[k]['t'] for k in mem)); qs[i]['g']=gid
for q in qs: q.pop('_k')
BK=json.load(open(D+'bk.json')) if os.path.exists(D+'bk.json') else {}
for q in qs:
    m=BK.get(str(q['id']))
    if m: q['bp'],q['bz']=m
OD=json.load(open(D+'od.json')) if os.path.exists(D+'od.json') else {}
for q in qs:
    if str(q['id']) in OD: q['od']=1
if '--show' in sys.argv:
    for root,mem in G.items():
        if len(mem)>1:
            print('---',[qs[i]['t']+'Q'+str(qs[i]['n']) for i in mem]); 
            for i in mem: print('   ',qs[i]['q'][:90], qs[i]['a'] if qs[i]['k']=='tf' else qs[i]['o'][qs[i]['a']])
out=[{k:v for k,v in q.items() if v not in ('',None)} for q in qs]
data=json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
tpl=open('template.html').read()
topics=open(D+'topics.html').read()
extra=open(D+'extra.js').read().replace('</','<\\/')
cards=open(D+'cards.js').read()
FIN={'W':'فاينل','NQ':'35','NTF':'15','NMC':'20','NTW':'السبعة','UNITS':'للوحدات الثالثة والرابعة والخامسة',
 'UNITSC':'الوحدات الثالثة والرابعة والخامسة','PG':'من ص 121',
 'EXAMDIV':'<div class="exam"><span>السبت <b>10 رجب 1448</b></span><span><b>19 ديسمبر 2026</b></span><span>من <b>11</b> إلى <b>12</b> ظهرًا</span><span>مبنى <b>54</b></span></div>',
 'SWH':'mid.html','SWT':'مراجعة الميد (الوحدة 1 و2)'}
MIDC={'W':'ميد','NQ':'30','NTF':'10','NMC':'20','NTW':'الخمسة','UNITS':'للوحدتين الأولى والثانية',
 'UNITSC':'الوحدة الأولى والثانية','PG':'حتى ص 119','EXAMDIV':'','SWH':'index.html','SWT':'مراجعة الفاينل (الوحدة 3 و4 و5)'}
SPR={}
ART='--art' in sys.argv
if ART:
    from PIL import Image
    os.makedirs('art/sp',exist_ok=True)
    groups={}
    for q in qs:
        if 'bp' in q: groups.setdefault(('bk','u%d'%q['u']),[]).append(q['id'])
        if q.get('od'): groups.setdefault(('od',q['t']),[]).append(q['id'])
    pre='m' if MID else 'f'
    for (k,g),ids in groups.items():
        ims=[(i,Image.open(f'{k}/{i}.webp').convert('RGB')) for i in ids]
        chunks=[[]];hh=0
        for it in ims:
            if hh+it[1].height>16000: chunks.append([]);hh=0
            chunks[-1].append(it);hh+=it[1].height
        for ci,ch in enumerate(chunks):
            W=max(im.width for _,im in ch);H=sum(im.height for _,im in ch)
            A=Image.new('RGB',(W,H),'white');y=0;pos={}
            for i,im in ch: A.paste(im,(0,y));pos[i]=(y,im.width,im.height);y+=im.height
            fn=f'sp/{pre}-{k}-{g}-{ci}.webp';A.save('art/'+fn,'WEBP',quality=72 if k=='bk' else 78,method=6)
            for i,(y,w,h) in pos.items(): SPR[k+str(i)]=[fn,y,w,h,W,H]
tok=dict(MIDC if MID else FIN);tok['NB']=str(len(qs))
cfg={'p':'m_','ex':None,'odred':['T232','T233','T251']} if MID else {'p':'','ex':1797667200000,'odred':['T233','T242','T251']}
html=tpl.replace('__CARDS__',cards).replace('__TOPICS__',topics).replace('__DATA__',data).replace('__EXTRA__',extra).replace('__CFG__',json.dumps(cfg)).replace('__SPR__',json.dumps(SPR))
for k,v in tok.items(): html=html.replace('{{'+k+'}}',v)
left=re.findall(r'\{\{[A-Z]+\}\}',html)
assert not left,left
open(('art/' if ART else '')+('mid.html' if MID else 'index.html'),'w').write(html)
print('groups',gid,'bytes',len(html.encode()))
