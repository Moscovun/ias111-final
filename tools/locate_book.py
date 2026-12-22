import json, re, os, math, difflib, sys
from collections import defaultdict
S = '/tmp/claude-0/s/648425673359/scratchpad'
import glob
D=[];_i=1000
for fn in sorted(glob.glob('/home/user/ias111-final/data/mid/T*.txt')):
    t=os.path.basename(fn)[:-4]
    for l in open(fn):
        l=l.rstrip('\n')
        if not l.strip(): continue
        f=l.split('|');_i+=1
        q={'u':int(f[0]),'t':t,'n':int(f[2]),'q':f[3],'id':_i}
        if f[1]=='TF': q['k']='tf';rest=f[5:]
        else: q['k']='mc';q['o']=f[4].split('@');q['a']='ABC'.index(f[5].strip());rest=f[6:]
        if rest and rest[0].strip(): q['pg']=rest[0].strip()
        D.append(q)
URANGE = {1: (16, 41), 2: (42, 64), 3: (70, 76), 4: (77, 104), 5: (105, 118)}
OFF = 3  # book page = pdf page + 3

TASH = re.compile('[\u064B-\u065F\u0670\u0640]')
def norm(s):
    s = TASH.sub('', s)
    s = re.sub('[أإآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    s = re.sub('[^\u0621-\u064A ]', ' ', s)
    return s
STOP = set(norm(w) for w in 'في من على أن إلى عن ما لا هو هي التي الذي الذين ذلك هذا هذه كل قد كان لم لن ثم أو أم بل إن به بها له لها هم فيه فيها عند مع بين كما وهو وهي ولا وما ومن تعالى قال الله صلى عليه وسلم'.split())
def stem(w):
    for p in ('وال', 'بال', 'فال', 'كال', 'لل', 'ال'):
        if w.startswith(p) and len(w) - len(p) >= 3:
            w = w[len(p):]; break
    else:
        if len(w) >= 5 and w[0] in 'وفب':
            w = w[1:]
    if len(w) >= 5 and w.endswith(('ون', 'ين', 'ات', 'ها', 'هم')):
        w = w[:-2]
    return w
def toks(s):
    return [stem(w) for w in norm(s).split() if len(w) >= 2 and w not in STOP]

# load lines
pages = {}
for f in sorted(os.listdir(S + '/tsv2')):
    pdf = int(re.findall(r'\d+', f)[0])
    if not 13 <= pdf <= 113: continue
    bp = pdf + 1 if pdf <= 66 else (68 if pdf == 67 else pdf + 2)
    rows = [l.rstrip('\n').split('\t') for l in open(S + '/tsv2/' + f)][1:]
    L = defaultdict(lambda: [[], 1e9, 1e9, 0, 0])
    for r in rows:
        if len(r) < 12 or r[0] != '5' or not r[11].strip(): continue
        k = (int(r[2]), int(r[3]), int(r[4]))
        x, y, w, h = map(int, r[6:10])
        e = L[k]; e[0].append(r[11]); e[1] = min(e[1], x); e[2] = min(e[2], y); e[3] = max(e[3], x + w); e[4] = max(e[4], y + h)
    lines = sorted(L.values(), key=lambda e: e[2])
    pages[bp] = [dict(t=' '.join(e[0]), x0=e[1], y0=e[2], x1=e[3], y1=e[4], tk=toks(' '.join(e[0]))) for e in lines if e[4] - e[2] > 8]

ACT = defaultdict(list)
for f in []:
    pdf = int(re.findall(r'\d+', f)[0]); bp = pdf + 3 if pdf <= 224 else (229 if pdf == 225 else pdf + 4)
    for r in [l.rstrip('\n').split('\t') for l in open(S + '/tsv/' + f)][1:]:
        if len(r) >= 12 and r[0] == '5' and re.search('نشاط|تعليمي|تعليعي', r[11]): ACT[bp].append(int(r[7]))
BAD = {14, 15, 65, 66, 67, 68, 69}
for bp in list(pages):
    if bp in BAD: del pages[bp]; continue
    ls = pages[bp]; cut = None; act = -99
    for k, l in enumerate(ls):
        l['pen'] = 1.0
        if 'الأهداف التعليمية' in l['t'] or 'الاهداف التعليمية' in l['t']: cut = k
        if cut is not None and k >= cut: l['pen'] = 0.0
        if re.search('نشاط', l['t']): act = k
        if 0 <= k - act <= 5: l['pen'] = min(l['pen'], 0.6)
        if any(0 < l['y0'] - yh < 520 for yh in ACT.get(bp, [])): l['pen'] = min(l['pen'], 0.45)
df = defaultdict(int); N = 0
for bp, ls in pages.items():
    for l in ls:
        N += 1
        for t in set(l['tk']): df[t] += 1
vocab = list(df)
def idf(t): return math.log((N + 1) / (df.get(t, 0) + 1))

EX = re.compile(norm('^\\W*(اذكر|قارن|ناقش|ميز|ابحث|وضح|علل|تحدث|استنتج|تلخص|تقارن|تستنتج|تصنف|تبين|تحرص|تبني|تعرف|أي العبارات|ما دلائل|اختر|صنف|استخرج|بين)'))
cache = {}
def fuzzy(t):
    if t in cache: return cache[t]
    m = {t} if t in df else set()
    if len(t) >= 4:
        m |= set(difflib.get_close_matches(t, vocab, n=4, cutoff=0.8))
    cache[t] = m; return m

def score_window(qw, ls, i, j):
    have = set()
    for l in ls[i:j]: have.update(l['tk'])
    s = 0
    for t, w in qw.items():
        ms = fuzzy(t)
        if t in have: s += w * idf(t)
        elif ms & have: s += 0.8 * w * idf(t)
    return s

FORCE={1195:83,1180:81,1104:48,1053:88,1102:20,1168:20}
out = {}
for q in D:
    if q['id'] in FORCE: q['pg']=str(FORCE[q['id']])
    qw = {}
    for t in toks(q['q']): qw[t] = max(qw.get(t, 0), 1.0)
    if q['k'] == 'mc':
        for t in toks(q['o'][q['a']]): qw[t] = max(qw.get(t, 0), 1.0)
    for t in toks(q.get('note', '') or ''): qw.setdefault(t, 0.4)
    pg = [int(x) for x in re.findall(r'\d+', q.get('pg') or '')]
    a, b = URANGE[q['u']]
    cands = {}
    for p in range(a - 2, b + 3): cands[p] = 0.8 if not pg else 0.5
    if q['id'] in FORCE: cands={}
    for p in pg:
        for d in (-1, 1): cands[p + d] = max(cands.get(p + d, 0), 0.85)
        cands[p] = 1.0
    best = None; scores = []
    for p, f in cands.items():
        ls = pages.get(p)
        if not ls: continue
        for i in range(len(ls)):
            for W in (2, 3, 4):
                if i + W > len(ls): continue
                s = score_window(qw, ls, i, i + W) * f * (1 - 0.06 * (W - 2))
                if any(EX.search(norm(l['t'])) for l in ls[i:i + W]): s *= 0.55
                s *= min(l['pen'] for l in ls[i:i + W])
                scores.append((s, p, i, i + W))
    scores.sort(reverse=True)
    if pg:
        onpg = [x for x in scores if x[1] in pg]
        if onpg and onpg[0][0] * 1.5 >= scores[0][0]: scores = onpg + [x for x in scores if x[1] not in pg]
    s, p, i, j = scores[0]
    second = next((x for x in scores if x[1] != p or abs(x[2] - i) > 4), (0,))[0]
    maxs = sum(w * idf(t) for t, w in qw.items()) or 1
    ls = pages[p]
    out[q['id']] = dict(p=p, i=i, j=j, y0=ls[i]['y0'], y1=ls[j - 1]['y1'], conf=round(s / maxs, 2), gap=round(s - second, 2), pg=q.get('pg'), txt=' / '.join(l['t'] for l in ls[i:j]))
    print(q['id'], q.get('pg'), '->', p, out[q['id']]['conf'], out[q['id']]['gap'], file=sys.stderr)
import pickle;pickle.dump(pages,open(S+'/pages_m.pkl','wb'))
json.dump(out, open(S + '/loc_m.json', 'w'), ensure_ascii=False, indent=0)
