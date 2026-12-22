import re, subprocess, json, os
from PIL import Image
S='/tmp/claude-0/s/648425673359/scratchpad/mid'; OUT='/home/user/ias111-final/od'
os.makedirs(OUT,exist_ok=True)
DPI=150; K=DPI/72
import glob
D=[];_i=1000
for fn in sorted(glob.glob('/home/user/ias111-final/data/mid/T*.txt')):
    t=os.path.basename(fn)[:-4]
    for l in open(fn):
        if not l.strip(): continue
        f=l.rstrip('\n').split('|');_i+=1
        D.append({'t':t,'n':int(f[2]),'k':'tf' if f[1]=='TF' else 'mc','id':_i})
tr=str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')
res={}; report=[]
for term in sorted(set(q['t'] for q in D)):
    pdf=f'{S}/{term}.pdf'
    xml=subprocess.run(['pdftotext','-bbox',pdf,'-'],capture_output=True,text=True).stdout
    pages=xml.split('<page ')[1:]
    need={q['n']:q for q in D if q['t']==term}
    cands={}; WORDS={}
    for pi,pg in enumerate(pages,1):
        words=[(float(a),float(b),float(c),float(d),t.strip()) for a,b,c,d,t in re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>',pg)]
        WORDS[pi]=words
        for w in words:
            t=w[4].translate(tr).strip('-')
            if re.fullmatch(r'[1-9][0-9]?',t) and int(t) in need and (pi>1 or w[1]>170):
                cands.setdefault(int(t),[]).append((pi,w))
    imgs={}
    for n,q in sorted(need.items()):
        cs=cands.get(n,[])
        cs.sort(key=lambda z:(0 if (z[0]==1)==(q['k']=='tf') else 1, -z[1][2]))
        ok=False
        for pi,w in cs:
            if pi not in imgs:
                p=f'{S}/o-{term}-{pi}.png'
                if not os.path.exists(p): subprocess.run(['pdftoppm','-r',str(DPI),'-png','-f',str(pi),'-l',str(pi),'-singlefile',pdf,p[:-4]])
                im=Image.open(p).convert('RGB'); imgs[pi]=(im,im.convert('L').load(),im.size)
            im,px,(W,H)=imgs[pi]
            dark=lambda x,y:0<=x<W and 0<=y<H and px[x,y]<140
            cx=int((w[0]+w[2])/2*K); cy=int((w[1]+w[3])/2*K)
            def hl(y,x,span=12):
                return sum(1 for d in range(-span,span+1) if dark(x+d,y) or dark(x+d,y+1))>=2*span-1
            def vl(x,ya,yb):
                if yb-ya<6: return False
                return sum(1 for y in range(ya,yb) if dark(x,y) or dark(x+1,y))>=0.85*(yb-ya)
            yt=next((yy for yy in range(cy-8,max(0,cy-70),-1) if hl(yy,cx)),None)
            yb=next((yy for yy in range(cy+8,min(H,cy+90)) if hl(yy,cx)),None)
            if yt is None or yb is None: continue
            # vertical lines left/right of number cell
            ya,yb2=yt+3,yb-2
            v0=next((x for x in range(cx+3,cx+80) if vl(x,ya,yb2)),None)
            v1=next((x for x in range(cx-3,cx-80,-1) if vl(x,ya,yb2)),None)
            if v0 is None or v1 is None: continue
            if q['k']=='tf':
                gap=0;x=cx;xL=cx
                while x>0:
                    if dark(x,yt) or dark(x,yt+1) or dark(x,yt-1): gap=0;xL=x
                    else:
                        gap+=1
                        if gap>5: break
                    x-=1
                y1=yb; xR=v0
            else:
                v2=next((x for x in range(v1-30,max(0,v1-900),-1) if vl(x,ya,yb2)),None)
                if v2 is None: continue
                xL=v2; xR=v0
                # find 'C' letter below in the same number column
                cw=[x for x in WORDS[pi] if x[4] in ('C','c','ج') and abs((x[0]+x[2])/2*K-cx)<25 and 0<x[1]*K-cy<420]
                if not cw: continue
                c3=min(cw,key=lambda x:x[1]); ccy=int((c3[1]+c3[3])/2*K)
                y1=next((yy for yy in range(ccy+6,min(H,ccy+60)) if hl(yy,cx)),None)
                if y1 is None: continue
            c=im.crop((max(0,xL-3),max(0,yt-3),min(W,xR+4),min(H,y1+4)))
            if c.width>820: c=c.resize((820,round(c.height*820/c.width)),Image.LANCZOS)
            c.save(f"{OUT}/{q['id']}.webp",'WEBP',quality=72,method=6); res[q['id']]=pi; ok=True; break
        if not ok: report.append((term,n,q['k']))
print(report)
json.dump(res,open('/home/user/ias111-final/data/mid/od.json','w')); print(len(res))
