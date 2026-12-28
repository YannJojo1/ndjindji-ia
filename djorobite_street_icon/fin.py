import sys,numpy as np,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool
W,H=540,960; F=lambda s:ImageFont.truetype('v/f/M5.ttf',s); BAR=4*60/123.02
yy,xx=np.mgrid[0:H,0:W]; V=np.clip(1-.34*np.clip(((xx/W-.5)*1.5)**2+((yy/H-.5)*1.15)**2,0,1)**1.1*2,.3,1)[...,None]
FOG=[(6.5,9),(15.6,20.63),(24.6,28.2),(32.2,33.17),(34.4,36.9),(39,42.15)]
def one(f):
    t=f/30; im=Image.open(f'fr/{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS); a=np.asarray(im).astype(np.float32)/255
    l=.07 if any(x<=t<y for x,y in FOG) else .02; a=np.clip((a-l)/(1-l),0,1)**1.1; a=np.clip(a*(1+.7*a*(1-a)),0,1)
    b=np.asarray(Image.fromarray((np.clip(a-.6,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(18))).astype(np.float32)/255; a=1-(1-a)*(1-b*.6); a*=V
    dark=t<.47 or 36.9<=t<37.97 or t>=46.45
    if not dark: a=a+np.random.default_rng(f).normal(0,.013,(H,W,1))
    im=Image.fromarray((np.clip(a,0,1)*255).astype('uint8')); d=ImageDraw.Draw(im); c=(214,214,222) if not 5.57<=t<6.5 else (10,10,12)
    if not dark and t<46.3: d.text((28,30),'DJOROBITÉ',font=F(12),fill=c); d.text((W-28,30),f'{int(t/BAR)+1:02d}/24',font=F(12),fill=c,anchor='ra')
    s=max(0,min(1,(t-44.75)/.25))*max(0,min(1,(46.35-t)/.1))
    if s>0:
        o=Image.new('RGBA',(W,H)); e=ImageDraw.Draw(o); e.text((W/2,790),'ZIKMU ORIGINALS',font=F(17),fill=(242,242,246,int(255*s)),anchor='ma'); e.text((W/2,818),'Conception & réalisation – Yann Junior NGOUBOU',font=F(13),fill=(215,215,222,int(255*s)),anchor='ma'); im.paste(o,(0,0),o)
    im.save(f'po/{f:04d}.jpg',quality=94)
if __name__=='__main__':
    os.makedirs('po',exist_ok=True); fs=[int(x[:4]) for x in sorted(os.listdir('fr'))]; Pool(4).map(one,fs,chunksize=8); print(len(fs))
