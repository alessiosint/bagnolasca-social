"""Soli effetti sonori, agganciati agli effetti visivi dei Reel. La canzone di tendenza si aggiunge in app.
Uso: python3 sfx.py sera|tavola|pulmino|luce|inverno|cinquanta VIDEO_ENTRATA VIDEO_USCITA [FOTO_LAMPADE]"""
import sys, subprocess, wave
import numpy as np
import musica
SR=44100
rng=np.random.default_rng(11)
def t_(d): return np.arange(int(d*SR))/SR
def passa_basso(x,f):
    """filtro a un polo con frequenza che cambia nel tempo"""
    a=1-np.exp(-2*np.pi*np.broadcast_to(f,x.shape)/SR); y=np.empty_like(x); s=0.0
    for i in range(len(x)): s+=a[i]*(x[i]-s); y[i]=s
    return y
def soffio(d,f0,f1,picco=0.5):
    t=t_(d); u=t/d
    n=rng.uniform(-1,1,len(t))
    f=f0*(f1/f0)**u
    y=passa_basso(passa_basso(n,f),f); y-=passa_basso(y,f*0.25)
    inv=np.where(u<picco,(u/picco)**2.2,((1-u)/(1-picco))**1.6)
    y*=inv; return y/np.abs(y).max()
def scatto_luce():
    t=t_(0.09)
    return rng.uniform(-1,1,len(t))*np.exp(-t*220)+0.8*np.sin(2*np.pi*140*t)*np.exp(-t*60)
def tintinnio(f=2100,d=1.1):
    t=t_(d)
    return sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-t*c) for k,a,c in ((1,1,5),(1.51,0.5,7),(2.67,0.3,11),(3.9,0.15,16)))*np.clip(t/0.002,0,1)
def brillio(d=1.3,quante=16):
    x=np.zeros(int((d+0.6)*SR))
    for k in range(quante):
        s=int(d*k/quante*SR+rng.uniform(0,0.04)*SR)
        g=tintinnio(float(rng.uniform(2400,5200)),0.35)*(0.3+0.7*k/quante)
        x[s:s+len(g)]+=g[:len(x)-s]
    return x/np.abs(x).max()
def colpo():
    t=t_(0.7)
    return np.sin(2*np.pi*np.cumsum(38+70*np.exp(-t*16))/SR)*np.exp(-t*7)*np.clip(t/0.003,0,1)
def otturatore():
    x=np.zeros(int(0.22*SR))
    for r,v in ((0,1.0),(0.085,0.8)):
        g=scatto_luce(); s=int(r*SR); x[s:s+len(g)]+=v*g[:len(x)-s]
    return x
def scoppio():
    x=np.zeros(int(0.6*SR)); g=colpo()[:len(x)]*0.5; x+=g
    for _ in range(70):
        s=int(rng.exponential(0.09)*SR)
        if s<len(x)-400: x[s:s+300]+=rng.uniform(-1,1,300)*np.exp(-np.arange(300)/60)*rng.uniform(0.1,0.7)
    return x
def goccia(): 
    t=t_(0.12); return np.sin(2*np.pi*np.cumsum(500+900*t/0.12)/SR)*np.exp(-t*35)*np.clip(t/0.002,0,1)

def scrivi(percorso,durata,eventi):
    n=int(durata*SR); mix=np.zeros((n,2))
    for t0,x,vol,pan0,pan1 in eventi:
        s=int(max(0,t0)*SR)
        if s>=n: continue
        x=x[:n-s]; p=np.linspace(pan0,pan1,len(x))
        mix[s:s+len(x),0]+=x*vol*np.minimum(1,1-p); mix[s:s+len(x),1]+=x*vol*np.minimum(1,1+p)
    ir=t_(1.1)
    for c in range(2):
        r=rng.uniform(-1,1,len(ir))*np.exp(-ir*5); r=np.convolve(r,np.ones(8)/8,mode="same")
        N=1<<int(np.ceil(np.log2(n+len(r))))
        mix[:,c]+=np.fft.irfft(np.fft.rfft(mix[:,c],N)*np.fft.rfft(r,N),N)[:n]*0.04
    mix/=max(1e-6,np.abs(mix).max()); mix=np.tanh(mix*1.3)/np.tanh(1.3)*0.8
    with wave.open(percorso,"wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix*32767).astype(np.int16).tobytes())

def sera(lampade):
    import reel_luci as R
    pt=R.punti_luce(R.carica(lampade)); inizio=[0.10+i*0.27 for i in range(len(pt))]
    ev=[]
    for k,t0 in enumerate(inizio):
        ev+=[(t0,scatto_luce(),0.9,0,0),(t0,tintinnio(1200+170*k,0.8),0.28,-0.3,0.3)]
    tutto=inizio[-1]+0.30
    ev+=[(tutto,colpo(),0.8,0,0),(tutto,brillio(0.7,9),0.2,-0.6,0.6)]
    for i in range(5):
        t0=3.0+i*3.0; verso=1 if i%2 else -1
        ev+=[(t0-0.15,soffio(1.0,250,4500,0.55),0.5,-0.8*verso,0.8*verso),(t0+0.5,scatto_luce(),0.35,0,0),(t0+0.5,tintinnio(1500,0.9),0.14,0,0)]
    f=18.0
    ev+=[(f-0.1,soffio(1.1,3500,180,0.35),0.55,0,0),(f+0.55,colpo(),0.9,0,0),(f+0.55,brillio(1.5,18),0.32,-0.7,0.7),(f+1.75,tintinnio(2600,1.6),0.2,0,0)]
    return 22.5,ev

def tema(nome):
    import reel_stile as R
    T=R.TEMI[nome]; S=T["battute"]*60/musica.BPM[T["musica"]]; n=len(T["scene"]); P=R.PASSA; fine=n*S; tot=fine+T["coda"]
    ev=[(0.05,colpo(),0.55,0,0)]
    for i in range(n):
        if T["scene"][i][2] or i==0: ev.append((i*S+(0.35 if i else 0.2),goccia(),0.22,0,0))
    for i in list(range(1,n))+[n]:
        c=i*S if i<n else fine+P/2; verso=1 if i%2 else -1; d=P+0.35; a=c-d/2
        if nome=="tavola":
            ev+=[(a,soffio(d,400,3000),0.35,-0.5*verso,0.5*verso),(c,tintinnio(float(rng.uniform(1900,2500))),0.45,0.3*verso,0.3*verso),(c+0.07,tintinnio(2950,0.7),0.2,-0.3*verso,-0.3*verso)]
        elif nome=="pulmino":
            ev+=[(a,soffio(d,180,5500,0.6),0.85,-0.95,0.95),(c,colpo(),0.35,0,0)]
        elif nome=="luce":
            ev+=[(a,soffio(d,900,6500),0.28,-0.7*verso,0.7*verso),(a+0.1,brillio(d*0.7,10),0.35,-0.7*verso,0.7*verso)]
        elif nome=="inverno":
            ev+=[(a-0.3,soffio(d+0.8,260,1100),0.65,-0.6*verso,0.6*verso),(c+0.15,tintinnio(float(rng.uniform(3200,4200)),1.4),0.12,0.4*verso,0.4*verso)]
        else:
            ev+=[(a+0.1,soffio(c-a,500,5000,0.85),0.3,0,0),(c,otturatore(),0.75,0,0),(c+0.1,scoppio(),0.45,-0.4*verso,0.4*verso)]
    ev+=[(fine+0.5,colpo(),0.8,0,0),(fine+0.5,brillio(1.3,15),0.28,-0.6,0.6),(fine+1.7,tintinnio(2600,1.5),0.18,0,0)]
    return tot,ev

if __name__=="__main__":
    nome,entrata,uscita=sys.argv[1:4]
    tot,ev=sera(sys.argv[4]) if nome=="sera" else tema(nome)
    wav=uscita+".wav"; scrivi(wav,tot,ev)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",entrata,"-i",wav,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",uscita],check=True)
    import os; os.remove(wav); print(nome,round(tot,1),len(ev),"effetti")
