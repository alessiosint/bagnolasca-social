"""Musiche originali per i Reel, una per tema. componi(stile, durata, finale, percorso)
Stili: valzer, spensierato, marimba, carillon, festa, lounge."""
import numpy as np, wave
SR=44100
rng=np.random.default_rng(3)
BPM=dict(valzer=120,spensierato=96,marimba=100,carillon=72,festa=104,lounge=80)

def hz(m): return 440*2**((m-69)/12)
def asse(d): return np.arange(int(d*SR))/SR
def attacco(t,a=0.004): return np.clip(t/a,0,1)*np.clip((t[-1]-t)/0.02,0,1)

def corda(m,d=1.4,smorza=0.996):
    """Corda pizzicata (Karplus-Strong): ukulele, chitarra, arpa."""
    n=int(d*SR); p=max(2,int(SR/hz(m)))
    y=np.zeros(n+p); seme=rng.uniform(-1,1,p); y[:p]=(seme+np.roll(seme,1))/2
    for i in range(p,n,p):
        pre=y[i-p:i]
        y[i:i+p]=smorza**(p/60)*0.5*(pre+np.concatenate([[y[i-p-1] if i-p-1>=0 else 0],pre[:-1]]))
    y=y[:n]; t=asse(d)[:n]
    return y*attacco(t)
def piano(m,d=1.2):
    t=asse(d); f=hz(m)
    return sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*(2.2+k*0.9)) for k,a in ((1,1),(2,0.35),(3,0.12),(4,0.05)))*attacco(t)
def elettrico(m,d=2.4):
    t=asse(d); f=hz(m)
    mod=np.sin(2*np.pi*f*t)*1.6*np.exp(-t*3)
    return np.sin(2*np.pi*f*t+mod)*np.exp(-t*1.1)*(1+0.12*np.sin(2*np.pi*4.5*t))*attacco(t,0.008)
def marimba(m,d=0.8):
    t=asse(d); f=hz(m)
    return (np.sin(2*np.pi*f*t)*np.exp(-t*6)+0.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*22))*attacco(t,0.002)
def carillon(m,d=2.2):
    t=asse(d); f=hz(m)
    return (np.sin(2*np.pi*f*t)*np.exp(-t*2.4)+0.28*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*7)+0.12*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*14))*attacco(t,0.002)
def fischio(m,d):
    t=asse(d); f=hz(m)
    vib=0.006*np.sin(2*np.pi*5.5*t)*np.clip((t-0.15)/0.2,0,1)
    fase=2*np.pi*np.cumsum(f*(1+vib))/SR
    return (np.sin(fase)+0.03*rng.uniform(-1,1,len(t)))*np.clip(t/0.05,0,1)*np.clip((d-t)/0.08,0,1)
def tappeto(m,d):
    t=asse(d); f=hz(m)
    return (np.sin(2*np.pi*f*t)+np.sin(2*np.pi*f*1.004*t)+0.2*np.sin(4*np.pi*f*t))*np.clip(t/0.7,0,1)*np.clip((d-t)/0.7,0,1)/2
def basso(m,d=0.5):
    t=asse(d); f=hz(m)
    return (np.sin(2*np.pi*f*t)+0.3*np.sin(4*np.pi*f*t))*np.exp(-t*3)*attacco(t,0.008)
def cassa():
    t=asse(0.3); return np.sin(2*np.pi*np.cumsum(48+90*np.exp(-t*30))/SR)*np.exp(-t*11)*attacco(t,0.002)
def rumore(d,calo,alto=True):
    t=asse(d); n=rng.uniform(-1,1,len(t))
    n=np.diff(n,prepend=0) if alto else np.convolve(n,np.ones(6)/6,mode="same")
    return n*np.exp(-t*calo)*attacco(t,0.001)
def clap():
    x=rumore(0.2,28,False)
    for r in (0.011,0.022): x[int(r*SR):]+=x[:-int(r*SR)]*0.7
    return np.diff(x,prepend=0)*2

def componi(stile,durata,finale,percorso,segnali=()):
    n=int(durata*SR); mix=np.zeros((n,2)); b=60/BPM[stile]
    def metti(t,x,vol,pan=0.0):
        s=int(max(0,t)*SR)
        if s>=n: return
        x=x[:n-s]
        mix[s:s+len(x),0]+=x*vol*min(1,1-pan); mix[s:s+len(x),1]+=x*vol*min(1,1+pan)
    batt=3 if stile=="valzer" else 4
    barra=batt*b
    giri=dict(
      valzer=[(43,[59,62,67]),(40,[59,64,67]),(36,[60,64,67]),(38,[57,62,66])],
      spensierato=[(36,[60,64,67,72]),(43,[59,62,67,71]),(45,[60,64,69,72]),(41,[60,65,69,72])],
      marimba=[(38,[62,66,69,74]),(45,[61,64,69,73]),(35,[62,66,71,74]),(43,[62,67,71,74])],
      carillon=[(45,[57,60,64]),(41,[57,60,65]),(36,[55,60,64]),(43,[55,59,62])],
      festa=[(38,[60,65,69]),(43,[59,65,69]),(36,[59,64,67]),(45,[61,64,67])],
      lounge=[(41,[57,60,64,67]),(40,[55,59,62,64]),(38,[53,57,60,64]),(36,[55,59,62,64])])[stile]
    melodie=dict(
      valzer=[[(0,79),(1,83),(2,86)],[(0,88),(2,83)],[(0,84),(1,88),(2,91)],[(0,90),(1,86),(2,81)]],
      spensierato=[[(0,76,.5),(.5,79,.5),(1,84,1),(2.5,83,.5),(3,79,1)],[(0,74,1),(1,79,1),(2,83,1.5)],
                   [(0,81,.5),(.5,84,.5),(1,88,1),(2.5,86,.5),(3,84,1)],[(0,81,1),(1,77,1),(2,76,.5),(2.5,74,1.3)]],
      carillon=[[(0,81),(.5,88),(1,84),(1.5,88),(2,81),(3,76)],[(0,77),(.5,84),(1,81),(2,84),(3,81)],
                [(0,76),(.5,84),(1,79),(1.5,84),(2,88),(3,84)],[(0,86),(1,83),(2,79),(3,74)]],
      lounge=[[(0.5,76),(2,79),(3,81)],[(1,79),(2.5,76)],[(0.5,77),(1.5,81),(3,84)],[(1,83),(2,79)]])
    barre=int(np.ceil(finale/barra))
    for k in range(barre):
        t0=k*barra; radice,acc=giri[k%4]; ultimo=k>=barre-1
        if stile=="valzer":
            metti(t0,basso(radice,1.2),0.5)
            for q in (1,2):
                for i,m in enumerate(acc): metti(t0+q*b+i*0.008,piano(m,0.7),0.11,(i-1)*0.4)
            for q,m in melodie["valzer"][k%4]: metti(t0+q*b,carillon(m),0.2,0.25)
            if k%2: metti(t0+2.5*b,carillon(acc[2]+24),0.07,-0.4)
        elif stile=="spensierato":
            for q,v,su in ((0,1,0),(1,.8,0),(1.5,.55,1),(2.5,.55,1),(3,.8,0),(3.5,.55,1)):
                for i,m in enumerate(acc[::-1] if su else acc): metti(t0+q*b+i*0.014,corda(m,0.9,0.99),0.14*v,-0.35)
            metti(t0,basso(radice),0.5); metti(t0+2*b,basso(radice+7),0.42)
            for q in (1,3): metti(t0+q*b,rumore(0.09,55,False),0.34,0.2)
            for q in range(8): metti(t0+q*b/2,rumore(0.07,60),0.05 if q%2 else 0.025,0.5)
            if k>=1:
                for q,m,d in melodie["spensierato"][k%4]: metti(t0+q*b,fischio(m,d*b),0.13,0.15)
        elif stile=="marimba":
            giro=[acc[0],acc[2],acc[1],acc[3],acc[2],acc[3],acc[1],acc[2]]
            for q,m in enumerate(giro):
                metti(t0+q*b/2,marimba(m+(12 if k%4==3 and q>3 else 0)),0.26 if q%2==0 else 0.18,0.35 if q%2 else -0.35)
            for i,m in enumerate(acc[:3]): metti(t0,tappeto(m,barra+0.3),0.045,(i-1)*0.5)
            if k>=1:
                for q in (0,2): metti(t0+q*b,cassa(),0.4)
                for q in range(8): metti(t0+q*b/2+b/4,rumore(0.06,70),0.05,-0.4)
            for q in (0,1.5,3): metti(t0+q*b,basso(radice,0.45),0.4)
            if k%2: metti(t0+3.5*b,carillon(acc[3]+12),0.09,0.3)
        elif stile=="carillon":
            for i,m in enumerate(acc): metti(t0,tappeto(m,barra+0.8),0.07,(i-1)*0.6)
            metti(t0,basso(radice,2.5),0.28)
            for q,m in melodie["carillon"][k%4]: metti(t0+q*b+rng.uniform(0,0.012),carillon(m),0.2,float(rng.uniform(-0.3,0.3)))
        elif stile=="festa":
            for q in range(4):
                if not ultimo or q==0: metti(t0+q*b,cassa(),0.55)
                metti(t0+q*b+b/2,rumore(0.14,28),0.09,0.35)
                metti(t0+q*b,basso(radice,0.28),0.34); metti(t0+q*b+b/2,basso(radice+12,0.24),0.26)
            for q in (1,3): metti(t0+q*b,clap(),0.2)
            for q in (0.5,1.5,2.75,3.5):
                for i,m in enumerate(acc): metti(t0+q*b,elettrico(m+12,0.22),0.09,(i-1)*0.5)
            if k>=1:
                for q,i in ((0,2),(.75,1),(1.5,2),(2,0),(2.5,1)): metti(t0+q*b,marimba(acc[i]+24,0.5),0.15,-0.2)
        else:  # lounge
            for i,m in enumerate(acc):
                metti(t0+i*0.03,elettrico(m,barra),0.11,(i-1.5)*0.35)
                metti(t0+2.5*b+i*0.02,elettrico(m,1.2),0.05,(i-1.5)*0.35)
            metti(t0,basso(radice,1.4),0.42); metti(t0+2*b,basso(radice+7,1.0),0.3); metti(t0+3.5*b,basso(radice+10,0.4),0.22)
            if k>=1:
                for q in (1,3): metti(t0+q*b,rumore(0.22,14,False),0.2,0.25)
                for q in range(8): metti(t0+(q//2+(q%2)*0.64)*b,rumore(0.05,80),0.035,0.45)
            for q,m in melodie["lounge"][k%4]: metti(t0+q*b,carillon(m),0.11,-0.25)
    # accordo di chiusura
    radice,acc=giri[0]
    metti(finale,basso(radice,3.0),0.45)
    for i,m in enumerate(acc+[acc[0]+12,acc[1]+12]):
        voce={"spensierato":corda(m,3.0,0.998),"marimba":marimba(m,1.6),"lounge":elettrico(m,4.0),"festa":elettrico(m+12,2.0)}.get(stile)
        metti(finale+i*0.09,voce if voce is not None else carillon(m+12,3.5),0.17,(i-2)*0.2)
    for e in segnali: metti(e,carillon(giri[0][1][-1]+24,1.4),0.07)
    # riverbero
    t=asse(1.5)
    for c in range(2):
        r=rng.uniform(-1,1,len(t))*np.exp(-t*4.2); r=np.convolve(r,np.ones(8)/8,mode="same")
        L=n+len(r); N=1<<int(np.ceil(np.log2(L)))
        w=np.fft.irfft(np.fft.rfft(mix[:,c],N)*np.fft.rfft(r,N),N)[:n]
        mix[:,c]+=w*0.055
    tt=np.arange(n)/SR
    mix*=(np.clip(tt/0.02,0,1)*np.clip((durata-tt)/1.2,0,1))[:,None]
    mix/=np.abs(mix).max(); mix=np.tanh(mix*1.5)/np.tanh(1.5)*0.82
    with wave.open(percorso,"wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix*32767).astype(np.int16).tobytes())
