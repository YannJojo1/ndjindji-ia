import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt
sr=44100; m,_=sf.read('a.wav'); n=int(round(1405/30*sr)); a=int(19.76*sr); m=m[a:a+n].copy(); fx=np.zeros((n,2)); rg=np.random.default_rng(1)
def bp(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=sr,output='sos'),x)
def T(d): return np.arange(int(d*sr))/sr
def put(x,t,g,pan=0):
    i=int(t*sr); x=x[:max(0,n-i)]; k=g/np.abs(x).max()
    fx[i:i+len(x),0]+=x*k*(1-max(0,pan)); fx[i:i+len(x),1]+=x*k*(1+min(0,pan))
def nz(d): return rg.normal(size=int(d*sr))
def shutter():
    x=nz(.16); t=T(.16); return bp(x,1500,9000)*(np.exp(-t/.008)+.7*np.exp(-np.abs(t-.075)/.006))
def boom(d=.9,f=52): t=T(d); return np.sin(2*np.pi*(f*t+18*(1-np.exp(-t*18))/18))*np.exp(-t/.25)
def metal(d=.7,f=900,s=0):
    t=T(d); r=np.random.default_rng(s); return sum(np.sin(2*np.pi*f*k*t+r.uniform(0,6))*np.exp(-t*(6+3*i)) for i,k in enumerate((1,1.51,2.27,2.93,4.16,5.43)))
def whoosh(d,lo=300,hi=4000): t=T(d); return bp(nz(d),lo,hi)*np.sin(np.pi*t/d)**2
put(shutter(),.03,.20); put(boom(),.03,.16); put(metal(.5,420),.47,.10); put(metal(.4,1500,2),1.40,.06)
put(bp(nz(.75),2500,8000)*(np.sin(2*np.pi*70*T(.75))>0),3.18,.045,.3)
for i in range(6): put(metal(.18,1800+230*i,i),4.42+.07*i,.045,(-1)**i*.4)
for t in(5.59,5.73,5.89): put(whoosh(.14,200,3000),t-.05,.07)
put(metal(.15,240,5),7.6,.08); put(whoosh(.7,80,900),8.35,.09); put(whoosh(1.9,150,1400),9.1,.05); put(whoosh(2.4,900,6000),11.3,.025)
put(boom(.5,80),15.02,.10); put(boom(.5,60),15.52,.12); put(whoosh(2.4,100,1800),17.6,.09); put(whoosh(1.6,200,2500),20.8,.06)
for i in range(7): put(metal(.6,1300*2**([0,2,4,7,9,12,14][i]/12),i),22.57+.18+.17*i+.2,.05,(-1)**i*.5)
for i in range(8): put(bp(nz(.03),1000,5000),24.85+.09*i,.05)
put(sum(np.pad(bp(nz(.35),80,1500)*np.exp(-T(.35)/.08),(int(j*.07*sr),int((8-j)*.07*sr))) for j in range(9)),26.65,.13); put(whoosh(2.7,300,5000),28.4,.06)
put(shutter(),31.2,.15); 
for t in(31.7,32.2,32.67,33.17,33.67): put(bp(nz(.05),800,7000),t,.06)
for t in(34.4,34.76,35.12,35.48,35.84,36.2): put(boom(.2,95),t,.07)
put(whoosh(.9,500,7000)*T(.9)**2,38.1,.09); put(shutter(),39.0,.2); put(boom(1.2,45),39.0,.16); put(metal(1.6,700,9),39.0,.13)
for i in range(14): put(metal(.3,2200+rg.uniform(0,2500),i),39.05+rg.uniform(0,.7),.03,rg.uniform(-.7,.7))
for t in(40.46,40.95,41.44): put(metal(.35,380,3),t,.09)
put(metal(.4,1500,2),41.62,.06); w=nz(1.9); t=T(1.9); put(bp(w,200,1600)*np.sin(np.pi*t/1.9)*(1+.6*np.sin(2*np.pi*7*t+3*np.sin(9*t))),42.3,.07); put(boom(.3,70),46.3,.07)
o=m*.92+fx*.8; k=int(.004*sr); o[:k]*=np.linspace(0,1,k)[:,None]; o[-k:]*=np.linspace(1,0,k)[:,None]
pk=np.abs(o).max(); print('peak',pk,'rms m',np.sqrt((m**2).mean()),'fx',np.sqrt((fx**2).mean())); o=np.tanh(o*1.0/.98)*.98 if pk>.98 else o; sf.write('mix.wav',o,sr)
