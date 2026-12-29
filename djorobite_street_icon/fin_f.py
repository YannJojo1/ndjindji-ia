# Étalonnage final 1080x1920 : ff/ -> pf/  puis encodage. python3 fin_f.py grade [indices] | encode
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool
W,H=1080,1920; F=lambda s:ImageFont.truetype('v/f/M5.ttf',s); BAR=4*60/123.02
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); V=np.clip(1-.34*np.clip(((xx/W-.5)*1.5)**2+((yy/H-.5)*1.15)**2,0,1)**1.1*2,.3,1)[...,None]
FOG=[(6.5,9),(15.6,20.63),(24.6,28.2),(32.2,33.17),(34.4,36.9),(39,42.15)]
def one(f):
    if os.path.exists(f'pf/{f:04d}.jpg'): return
    t=f/30; im=Image.open(f'ff/{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,70,2)); a=np.asarray(im).astype(np.float32)/255
    l=.07 if any(x<=t<y for x,y in FOG) else .02; a=np.clip((a-l)/(1-l),0,1)**1.1; a=np.clip(a*(1+.7*a*(1-a)),0,1)
    b=np.asarray(Image.fromarray((np.clip(a-.6,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(36))).astype(np.float32)/255; a=1-(1-a)*(1-b*.6); a*=V
    dark=t<.47 or 36.9<=t<37.97 or t>=46.45
    if not dark: a=a+np.random.default_rng(f).normal(0,.014,(H,W,1)).astype(np.float32)
    im=Image.fromarray((np.clip(a,0,1)*255).astype('uint8')); d=ImageDraw.Draw(im); c=(214,214,222) if not 5.57<=t<6.5 else (10,10,12)
    if not dark and t<46.3: d.text((56,60),'DJOROBITÉ',font=F(24),fill=c); d.text((W-56,60),f'{int(t/BAR)+1:02d}/24',font=F(24),fill=c,anchor='ra')
    s=max(0,min(1,(t-44.75)/.25))*max(0,min(1,(46.35-t)/.1))
    if s>0:
        o=Image.new('RGBA',(W,H)); e=ImageDraw.Draw(o); e.text((W/2,1580),'ZIKMU ORIGINALS',font=F(34),fill=(242,242,246,int(255*s)),anchor='ma'); e.text((W/2,1636),'Conception & réalisation – Yann Junior NGOUBOU',font=F(26),fill=(215,215,222,int(255*s)),anchor='ma'); im.paste(o,(0,0),o)
    im.save(f'pf/{f:04d}.jpg',quality=96,subsampling=0)
def wm():
    S=2400; o=Image.new('L',(S,S)); d=ImageDraw.Draw(o); f=ImageFont.truetype('v/f/A100.ttf',40)
    for j,y in enumerate(range(0,S,230)):
        for x in range(-600+(j%2)*330,S,660): d.text((x,y),'Yann Junior NGOUBOU',font=f,fill=33)  # 13 %
    m=o.rotate(30,Image.BICUBIC).crop(((S-W)//2,(S-H)//2,(S+W)//2,(S+H)//2)); w=Image.new('RGBA',(W,H),(255,255,255,0)); w.putalpha(m); w.save('wm.png')
def enc():
    wm(); X='-r 30 -c:v libx264 -preset fast -crf 19 -maxrate 15M -bufsize 30M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart'.split()
    I='ffmpeg -y -v error -framerate 30 -i pf/%04d.jpg -i mix.wav'.split(); c='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
    subprocess.run(I+['-vf',c]+X+['DJOROBITE_StreetIcon_original.mp4'],check=True)
    subprocess.run(I+['-i','wm.png','-filter_complex',f'[0:v]format=gbrp[a];[a][2:v]overlay=format=gbrp,{c}[v]','-map','[v]','-map','1:a']+X+['DJOROBITE_StreetIcon_filigrane.mp4'],check=True)
if __name__=='__main__':
    os.makedirs('pf',exist_ok=True)
    if sys.argv[1]=='encode': enc()
    else:
        fs=[int(x) for x in sys.argv[2:]] or sorted(int(x[:4]) for x in os.listdir('ff') if 'tmp' not in x); Pool(4).map(one,fs,chunksize=8); print(len(fs))
