"""Bande-son 100 % synthétisée (aucun échantillon tiers) : ambiance de rue, bruitages calés à l'image, musique originale."""
import numpy as np, sys
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 48000; N = SR*15; R = np.random.default_rng(4); T = np.arange(N)/SR
bp = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], 'band', fs=SR, output='sos'), x)
lp = lambda x, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
hp = lambda x, f, o=2: sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def put(bus, x, t, g=1., pan=0.):
    i = int(t*SR); 
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, bus.shape[1]-i)]; bus[0, i:i+len(x)] += x*g*np.cos((pan+1)*np.pi/4); bus[1, i:i+len(x)] += x*g*np.sin((pan+1)*np.pi/4)
new = lambda: np.zeros((2, N+SR*3))
def curve(k): return np.interp(np.arange(N+SR*3)/SR, *zip(*k))
# ---------- musique : 112 bpm, ré majeur, guitare « rumba » + balafon + basse + percussions ----------
BPM = 112; B = 60/BPM; mid = lambda m: 440*2**((m-69)/12)
def pluck(m, d=1.2, br=.5, seed=0):     # corde pincée (Karplus-Strong)
    f = mid(m); P = SR/f; n = int(d*SR); L = int(P); fr = P-L; b = lp(np.random.default_rng(seed+m).uniform(-1, 1, L+1), 2500+5500*br); y = np.zeros(n); y[:L+1] = b[:n]; g = .9965-.0006*(m-50)/12
    for i in range(L+1, n, L): j = np.arange(i, min(i+L, n)); a = y[j-L]*(1-fr)+y[j-L-1]*fr; a2 = y[j-L-1]*(1-fr)+y[np.maximum(j-L-2, 0)]*fr; y[j] = g*(.62*a+.38*a2)
    y *= np.minimum(1, (n-np.arange(n))/(.06*SR)); return y/np.max(np.abs(y))
def balafon(m, d=.6): f = mid(m); t = np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*f*t)*np.exp(-t*9)+.32*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*24)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*50))*np.minimum(1, t/.002)+.05*lp(R.normal(size=len(t)), 3000)*np.exp(-t*160)
def bass(m, d=.42): f = mid(m); t = np.arange(int(d*SR))/SR; return np.tanh(1.5*(np.sin(2*np.pi*f*t)+.25*np.sin(4*np.pi*f*t)*np.exp(-t*8)))*np.exp(-t*3.2)*np.minimum(1, t/.004)*np.minimum(1, (d-t)/.04)
def shaker(d=.07): t = np.arange(int(d*SR))/SR; return hp(R.normal(size=len(t)), 5500)*np.exp(-t*55)*np.minimum(1, t/.008)
def conga(f=200, d=.28, sl=0): t = np.arange(int(d*SR))/SR; return np.sin(2*np.pi*(f*t+f*.018*(1-np.exp(-t*40))))*np.exp(-t*15)+(.25+sl)*bp(R.normal(size=len(t)), 900, 4200)*np.exp(-t*85)
def pad(ch, d): 
    t = np.arange(int(d*SR))/SR; y = sum(np.sin(2*np.pi*mid(m)*t*(1+e)+p) + .35*np.sin(4*np.pi*mid(m)*t*(1-e)+p) for m in ch for e, p in ((.0015, 0), (-.0017, 1.7))); return lp(y, 1500)/len(ch)*np.minimum(1, t/.5)*np.minimum(1, (d-t)/.5)
mu = new(); CH = [(62, 66, 69), (67, 71, 74), (69, 73, 76), (62, 66, 69)]; BA = [38, 43, 45, 38]; pat = [0, 2, 1, 2, 0, 2, 1, 2]
bars = 7; vol = lambda t: float(np.interp(t, [0, 2.8, 3.2, 6, 10.4, 10.8, 13], [.75, .75, .85, .95, 1, 1.25, 1.1]))
for b in range(bars):
    t0 = b*4*B*1.0
    for h in range(2):
        c = CH[(b*2+h) % 4]; ts = t0+h*2*B; put(mu, pad([x-12 for x in c], 2*B+.45), ts, .055 if ts < 10.3 else .10)
        for s in range(8):
            tt = ts+s*B/4+(.012 if s % 2 else 0); 
            if tt > 13.6: break
            m = c[pat[s]]+(12 if s in (3, 6) else 0); put(mu, pluck(m, .8, .55, b*16+s), tt+R.normal()*.003, .13*vol(tt)*(1.25 if s % 4 == 0 else .85), -.35)
        for s, m in ((0, BA[(b*2+h) % 4]), (3, BA[(b*2+h) % 4]+7), (4, BA[(b*2+h) % 4]+12), (6, BA[(b*2+h) % 4]+7)):
            tt = ts+s*B/4
            if 2.0 < tt < 13.3: put(mu, bass(m, .36), tt, .20*vol(tt))
        for s in range(8):
            tt = ts+s*B/4
            if 3.0 < tt < 13.2: put(mu, shaker(), tt+(.01 if s % 2 else 0), .05*(1.3 if s % 2 == 0 else .7), .4)
            if 5.9 < tt < 13.2 and s in (0, 3, 6, 7): put(mu, conga(196 if s != 6 else 262, sl=.3*(s == 3)), tt, .13*(1.2 if s == 0 else .8), .2)
MEL = [(3.75, 74), (4.02, 78), (4.29, 81), (4.82, 78), (5.09, 76), (5.36, 74), (8.0, 74), (8.14, 78), (8.27, 81), (8.41, 86), (10.72, 86), (10.85, 83), (10.99, 81), (11.26, 83), (11.52, 86), (11.79, 90), (12.06, 88), (12.33, 86), (12.86, 81), (13.13, 83), (13.40, 86)]
for t, m in MEL: put(mu, balafon(m), t, .17, .3); put(mu, balafon(m-12), t+.004, .06, .1)
for i, m in enumerate((62, 69, 74, 78, 81, 86)): put(mu, pluck(m, 2.2, .5, 900+i), 13.93+i*.035, .17, -.2+i*.08)
put(mu, bass(38, .9), 13.93, .20)
# ---------- ambiance ----------
am = new(); L = N+SR*3; w = R.normal(size=(2, L)); br = np.stack([lp(np.cumsum(x-x.mean())*.002-lp(np.cumsum(x-x.mean())*.002, 20), 420) for x in w]); br /= np.abs(br).max(); am += br*.10+np.stack([hp(x, 2500) for x in w])*.0016
def voice(d, f0, seed, happy=1.):      # voyelles synthétiques : brouhaha inintelligible
    r = np.random.default_rng(seed); n = int(d*SR); t = np.arange(n)/SR; k = max(3, int(d*5)); pit = f0*np.interp(t, np.linspace(0, d, k), r.uniform(.86, 1.25, k)); ph = np.cumsum(pit)/SR; src = 2*(ph % 1)-1; src = lp(src, 3200)+.05*r.normal(size=n); y = np.zeros(n); seg = int(.13*SR)
    for a in range(0, n, seg): F = [(320, 2200), (550, 1800), (720, 1200), (450, 850), (380, 1000)][r.integers(5)]; e = np.hanning(int(seg*1.7))*r.uniform(.4, 1)*(r.random() > .18); z = src[a:a+len(e)]; e = e[:len(z)]; y[a:a+len(e)] += (bp(z, F[0]*.8, F[0]*1.25)+.55*bp(z, F[1]*.88, F[1]*1.12))*e
    return y/np.abs(y).max()
for i in range(24): put(am, lp(voice(R.uniform(1.2, 2.6), R.choice([115, 135, 190, 220]), 40+i), 2400), R.uniform(-.5, 14), .016*R.uniform(.5, 1.2), R.uniform(-.9, .9))
def engine(d, t0, tp, f=62): t = np.arange(int(d*SR))/SR; x = lp(sum(np.sin(2*np.pi*f*h*t*(1+.03*np.sin(t*2))+h)/h for h in range(1, 9))+.7*R.normal(size=len(t)), 520); g = np.exp(-((t-tp)/.75)**2); return x*g/np.abs(x).max()
put(am, engine(4, 0, 2.3), 0, .13, -.5); put(am, engine(3.2, 0, 1.45, 55), 3.0, .16, -.1); put(am, engine(4, 0, 2, 58), 8.5, .05, -.7)
for t, f in ((1.35, 415), (1.52, 415), (12.55, 392)): q = np.arange(int(.10*SR))/SR; put(am, lp(np.sign(np.sin(2*np.pi*f*q))+np.sign(np.sin(2*np.pi*f*1.26*q)), 1900)*np.minimum(1, q/.01)*np.minimum(1, (.1-q)/.02), t, .010, -.6)
def bird(f): t = np.arange(int(.09*SR))/SR; return np.sin(2*np.pi*(f*t+2500*t**2))*np.hanning(len(t))
for t in (.4, .55, .68, 4.9, 5.05, 9.2, 9.33, 13.4, 13.55): put(am, bird(R.uniform(2700, 3500)), t, .014, R.uniform(.2, .9))
# ---------- bruitages synchronisés (temps film) ----------
fx = new()
def step(soft=1.): t = np.arange(int(.14*SR))/SR; return (np.sin(2*np.pi*78*t)*np.exp(-t*50)*.8+bp(R.normal(size=len(t)), 350, 2600)*np.exp(-t*45)*.6*soft+.25*bp(R.normal(size=len(t)), 1500, 6000)*np.exp(-((t-.05)/.02)**2))
def rub(d, a=500, b=3500): t = np.arange(int(d*SR))/SR; return bp(R.normal(size=len(t)), a, b)*np.sin(np.pi*t/d)**2
def boing(f=175, d=.22): t = np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*f*t*(1+.35*np.exp(-t*30)))*np.exp(-t*20)+.4*np.sin(2*np.pi*f*2.3*t)*np.exp(-t*32)+.2*bp(R.normal(size=len(t)), 500, 3000)*np.exp(-t*90))
def tin(): t = np.arange(int(.5*SR))/SR; return sum(np.sin(2*np.pi*f*t+f)*np.exp(-t*k) for f, k in ((410, 14), (735, 17), (1190, 22), (1870, 30), (2650, 38)))*.25
def laugh(f0, n, seed, rate=.155, fall=.93):      # rire : syllabes voisées « ha » + souffle
    r = np.random.default_rng(seed); out = np.zeros(int((n*rate+.4)*SR))
    for i in range(n):
        d = .125; t = np.arange(int(d*SR))/SR; f = f0*(1.18 if i == 0 else 1.1)*fall**i*(1+r.normal()*.03); p = np.cumsum(f*(1.10-.22*t/d))/SR; g = (2*(p % 1)-1); g = lp(g, 3800)+.22*r.normal(size=len(t)); k = 1.28 if f0 > 250 else 1.; y = bp(g, 700*k, 980*k)+.6*bp(g, 1150*k, 1500*k)+.25*bp(g, 2500*k, 3100*k); e = np.minimum(1, t/.018)*np.exp(-t*13); a = int(i*rate*(1+r.normal()*.04)*SR); out[a:a+len(t)] += y*e*(1-.45*i/n)
        h = np.arange(int(.05*SR)); out[a+len(t):a+len(t)+len(h)] += bp(r.normal(size=len(h)), 900, 4500)*np.hanning(len(h))*.10
    return out/np.abs(out).max()
def gasp(f=430): d = .32; t = np.arange(int(d*SR))/SR; p = np.cumsum(f*(1+.45*t/d))/SR; g = lp(2*(p % 1)-1, 3500)*.35+.5*R.normal(size=len(t)); return (bp(g, 800, 1300)+.5*bp(g, 2300, 3300))*np.sin(np.pi*np.minimum(1, t/d))**1.3
def effort(f=360): d = .13; t = np.arange(int(d*SR))/SR; p = np.cumsum(f*(1.2-.4*t/d))/SR; return bp(lp(2*(p % 1)-1, 3000)+.2*R.normal(size=len(t)), 450, 1500)*np.sin(np.pi*t/d)
for t0 in (.12, .98, 1.72, 2.42):
    g = .55+.45*t0/2.42; put(fx, rub(.16), t0-.08, .05*g, .1); put(fx, effort(350+25*R.normal()), t0-.02, .11*g, .12); put(fx, step(), t0+.47, .26*g, .12); put(fx, step(), t0+.49, .16*g, .16)
for t in (3.10, 3.68, 4.26): put(fx, step(), t, .20, -.1)
put(fx, step(.6), 4.62, .12); 
for t in (6.12, 6.48, 6.80): put(fx, step(), t, .24, -.25)
for t in (6.32, 6.50): put(fx, step(.5), t, .10, .2)
put(fx, rub(.35), 7.15, .06); put(fx, tin(), 7.62, .10, .15); put(fx, boing(190), 7.63, .16, .1); put(fx, rub(.3, 300, 1800), 7.7, .05); put(fx, gasp(), 8.46, .16, .1)
put(fx, rub(.3), 9.1, .05); put(fx, boing(165), 9.78, .20); put(fx, boing(215), 9.86, .10, .1); put(fx, laugh(400, 4, 1, .14), 10.12, .15, .2)
for t0 in (10.247, 10.627): put(fx, step(), t0+.30, .26, .2); put(fx, step(), t0+.32, .15, .25)
put(fx, laugh(420, 5, 2, .14), 10.72, .14, .2)
for t in (10.98, 11.16): put(fx, step(), t, .16, .1)
put(fx, rub(.4, 250, 1600), 11.28, .14); put(fx, laugh(150, 7, 3, .165, .955), 11.42, .30, -.12); put(fx, laugh(390, 6, 5, .145), 11.62, .15, .2); put(fx, laugh(142, 4, 6, .17, .95), 12.55, .15, -.12)
for i in range(6): put(fx, step(.8), 13.12+i*.21, .17*(1-.10*i), .2+.1*i)
put(fx, laugh(410, 4, 8, .14), 13.2, .13, .35); put(fx, boing(170), 13.5, .05, .4)
for t in (14.12, 14.58): put(fx, step(), t, .13, -.05)
# ---------- mixage ----------
def reverb(x, d, w, f): n = int(d*SR); ir = np.stack([lp(R.normal(size=n), f)*np.exp(-np.arange(n)/SR*6.9/d) for _ in (0, 1)]); ir /= np.sqrt((ir**2).sum(1, keepdims=True)); return x+w*np.stack([fftconvolve(x[c], ir[c])[:x.shape[1]] for c in (0, 1)])
mu = reverb(mu, 1.1, .20, 5000)*curve([(0, .55), (.5, .85), (7.9, 1), (8.45, .72), (9, 1), (14.2, 1), (15, .55)]); fx = reverb(fx, .5, .13, 4500); am = am*curve([(0, 0), (.25, 1), (13.6, 1), (15, .25)])
mix = (.80*mu+1.75*fx+1.05*am)[:, :N]*np.interp(T, [0, .04, 14.45, 14.98, 15], [0, 1, 1, 0, 0]); mix = np.stack([hp(c, 32) for c in mix]); mix = np.tanh(mix/np.percentile(np.abs(mix), 99.7)*.55); mix *= .80/np.abs(mix).max()
wavfile.write(sys.argv[1], SR, (mix.T*32767).astype(np.int16)); print('audio', mix.shape[1]/SR, 's')
for n_, b_ in (('musique', mu), ('bruitages', fx), ('ambiance', am)): print(n_, 'RMS dB', round(20*np.log10(np.sqrt((b_**2).mean())+1e-9), 1), 'crête', round(float(np.abs(b_).max()), 2))
