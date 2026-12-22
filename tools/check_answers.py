import pymupdf,glob,re
from PIL import Image
import numpy as np
AR='٠١٢٣٤٥٦٧٨٩'
def num(w):
    s=w.translate(str.maketrans(AR,'0123456789')).strip('-.')
    return int(s) if s.isdigit() else None
tot=0;bad=0
for f in sorted(glob.glob('/home/user/ias111-final/data/mid/T*.txt')):
    t=f.split('/')[-1][:4]; d=pymupdf.open(t+'.pdf')
    mine={}
    for line in open(f):
        p=line.split('|')
        if p[1]=='MC': mine[int(p[2])]=p[5].strip()
    found={}
    for pi,page in enumerate(d):
        pix=page.get_pixmap(dpi=100);im=np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w,pix.n)[:,:,:3].astype(int)
        sc=100/72
        W=page.get_text('words')
        letters=[w for w in W if w[4] in('A','B','C')]
        nums=[(w,num(w[4])) for w in W if num(w[4]) and 7<=num(w[4])<=35]
        for w in letters:
            x0,y0,x1,y1=w[:4]
            # same column: question numbers with x near letter x, above
            cands=[(n,nw) for nw,n in nums if abs((nw[0]+nw[2])/2-(x0+x1)/2)<25 and nw[1]<y0]
            if not cands: continue
            n,nw=max(cands,key=lambda c:c[1][1])
            # row region: from left of column to letter
            ya,yb=int(y0*sc),int(y1*sc)
            xa=int(max(0,x0-280)*sc); xb=int(x1*sc)
            reg=im[ya:yb,xa:xb]
            red=((reg[:,:,0]>170)&(reg[:,:,1]<110)&(reg[:,:,2]<110)).sum()
            yel=((reg[:,:,0]>200)&(reg[:,:,1]>200)&(reg[:,:,2]<120)).sum()
            found.setdefault(n,{})[w[4]]=red+yel
    for n,a in mine.items():
        tot+=1
        if n not in found or len(found[n])<3: print(t,n,'not found',found.get(n));continue
        g=max(found[n],key=found[n].get)
        if found[n][g]<5: print(t,n,'no mark',found[n]);continue
        if g!=a: bad+=1;print(t,n,'mine',a,'sheet',g,found[n])
print('checked',tot,'mismatch',bad)
