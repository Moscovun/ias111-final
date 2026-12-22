import json, pickle, os
from PIL import Image, ImageDraw
S='/tmp/claude-0/s/648425673359/scratchpad'
L=json.load(open(S+'/loc_m.json')); P=pickle.load(open(S+'/pages_m.pkl','rb'))
def pdf(bp): return bp-1 if bp<=67 else bp-2
os.makedirs('/home/user/ias111-final/bk',exist_ok=True)
meta={}
for k,v in L.items():
    ls=P[v['p']]; i,j=v['i'],v['j']
    im=Image.open(f"{S}/hi/p-{pdf(v['p']):03d}.png").convert('RGB'); W,H=im.size
    a=max(0,i-1); b=min(len(ls),j+1)
    y0=max(0,ls[a]['y0']-25); y1=min(H,ls[b-1]['y1']+25)
    if y1-y0<260: c=(y0+y1)//2; y0=max(0,c-130); y1=min(H,c+130)
    x0=max(0,min(l['x0'] for l in ls)-30); x1=min(W,max(l['x1'] for l in ls)+40)
    d=ImageDraw.Draw(im)
    my0=ls[i]['y0']-6; my1=ls[j-1]['y1']+6
    d.rounded_rectangle((x1-22,my0,x1-12,my1),radius=5,fill=(196,30,58))
    c=im.crop((x0,y0,x1,y1))
    if c.width>820: c=c.resize((820,round(c.height*820/c.width)),Image.LANCZOS)
    c.save(f'/home/user/ias111-final/bk/{k}.webp','WEBP',quality=62,method=6)
    yc=(my0+my1)/2/H
    meta[k]=[v['p'], 0 if yc<.36 else 1 if yc<.66 else 2]
json.dump(meta,open(S+'/bkmeta_m.json','w'))
