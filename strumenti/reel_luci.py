"""Reel 9:16 "si accendono le luci".  python3 reel_luci.py USCITA.mp4 LAMPADE FOTO1 FOTO2 FOTO3 FOTO4
LAMPADE: foto con punti luce ben staccati dal fondo (apre e chiude). Foto 9:16 gia' corrette.
Con --prova salva solo alcuni fotogrammi in USCITA (cartella)."""
import sys, os, subprocess, wave
import numpy as np, cv2
import musica
from PIL import Image, ImageDraw, ImageFilter
from genera import *
H,FPS=1920,30
ORO=(255,214,150)

def morbido(t): t=max(0.0,min(1.0,t)); return t*t*(3-2*t)

def carica(p):
    return cv2.resize(cv2.imread(p),(W,H),interpolation=cv2.INTER_LANCZOS4)

def muovi(im,z,dx=0.0,dy=0.0):
    m=np.float32([[z,0,(1-z)*W/2+dx],[0,z,(1-z)*H/2+dy]])
    return cv2.warpAffine(im,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)

def luce(im):
    return cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)/255

def notte(im,k=0.13):
    s=cv2.convertScaleAbs(im,alpha=k)
    s[:,:,0]=cv2.add(s[:,:,0],7)
    return s

def alone(im,mask,forza):
    p=cv2.resize(im,(W//4,H//4)).astype(np.float32)
    m=cv2.resize(mask,(W//4,H//4))
    p*=m[:,:,None]
    g=cv2.GaussianBlur(p,(0,0),14)*forza
    return cv2.resize(np.clip(g,0,255).astype(np.uint8),(W,H))

def mescola(a,b,m):
    return cv2.blendLinear(b,a,m,1-m)

def accendi(prima,dopo,p):
    """Il buio scende, poi della foto nuova arrivano prima le luci e infine il resto."""
    fondo=notte(prima,1-0.87*morbido(p/0.45))
    L=cv2.GaussianBlur(luce(dopo),(0,0),3)
    soglia=1.02-1.30*morbido((p-0.12)/0.88)
    m=np.clip((L-soglia)/0.22,0,1).astype(np.float32)
    out=mescola(fondo,dopo,m)
    picco=np.sin(np.pi*morbido(p))
    if picco>0.01:
        caldi=np.clip((L-0.80)/0.2,0,1)*m
        out=cv2.add(out,alone(dopo,caldi,1.6*picco))
    return out

def punti_luce(im,n=6):
    g=cv2.GaussianBlur(luce(im),(0,0),4)
    _,b=cv2.threshold((g*255).astype(np.uint8),232,255,cv2.THRESH_BINARY)
    k,_,st,c=cv2.connectedComponentsWithStats(b)
    pt=[(st[i,cv2.CC_STAT_AREA],tuple(c[i])) for i in range(1,k) if 150<st[i,cv2.CC_STAT_AREA]<40000]
    pt=[p for _,p in sorted(pt,reverse=True)[:n]]
    return sorted(pt,key=lambda p:p[1])

YY,XX=np.mgrid[0:H,0:W].astype(np.float32)

def disco(c,r,sfuma):
    d=np.sqrt((XX-c[0])**2+(YY-c[1])**2)
    return np.clip((r+sfuma-d)/sfuma,0,1)

# ---------- scritte ----------
def strato(disegna,ombra=True):
    s=Image.new("RGBA",(W,H),(0,0,0,0)); disegna(ImageDraw.Draw(s),s)
    if ombra:
        o=Image.new("RGBA",(W,H),(8,5,3,0))
        o.putalpha(s.getchannel("A").filter(ImageFilter.GaussianBlur(11)).point([min(235,int(v*2.4)) for v in range(256)]))
        o.alpha_composite(s); s=o
    a=np.array(s)
    ys,xs=np.nonzero(a[:,:,3]); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    a=a[y0:y1,x0:x1]
    return (y0,y1,x0,x1,a[:,:,2::-1].astype(np.float32),a[:,:,3:].astype(np.float32)/255)

def metti(img,s,al,dy=0):
    if al<=0.003: return
    y0,y1,x0,x1,col,a=s
    r=img[y0+dy:y1+dy,x0:x1]
    k=a*al
    r[:]=(r*(1-k)+col*k+0.5).astype(np.uint8)

def riga(testo,y,dim,font=None,col=CREMA_CHIARA):
    return strato(lambda d,s:d.text((W/2,y),testo,font=f(font or SERIF_IT,dim,400),fill=col+(255,),anchor="ma"))

def maiuscole(testo,y,dim,tr,col=CREMA_CHIARA):
    return strato(lambda d,s:sp_text(d,(W/2,y),testo,f(SANS,dim),col+(255,),tr,center=True))

def logo_strato(y,w):
    def dis(d,s):
        m=Image.new("L",(W,H),0); draw_logo(m,W/2,y,w,(255,255,255))
        c=Image.new("RGBA",(W,H),CREMA_CHIARA+(255,)); s.paste(c,(0,0),m)
    return strato(dis)

# ---------- scintille ----------
rng=np.random.default_rng(7)
SC=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(3,13),rng.uniform(28,90),rng.uniform(0,6.28),rng.uniform(0.25,0.8)) for _ in range(46)]
def sprite(r):
    n=int(r*3)*2+1; c=n//2
    y,x=np.mgrid[0:n,0:n]-c
    d=np.sqrt(x*x+y*y)
    a=np.clip((r-d)/(r*0.6)+0.15,0,1)*0.75+np.exp(-(d/(r*1.1))**2)*0.25
    return np.clip(a[:,:,None]*np.array([150,214,255]),0,255).astype(np.float32)
SPR=[sprite(s[2]) for s in SC]
def scintille(img,t,forza=1.0):
    for (x,y,r,v,fase,al),sp in zip(SC,SPR):
        px=int(x+26*np.sin(t*0.9+fase)); py=int((y-v*t)%H)
        n=sp.shape[0]; h=n//2
        x0,y0=px-h,py-h
        if x0<0 or y0<0 or x0+n>W or y0+n>H: continue
        k=al*forza*(0.65+0.35*np.sin(t*2.3+fase*3))
        reg=img[y0:y0+n,x0:x0+n]
        reg[:]=cv2.add(reg,(sp*k*0.55).astype(np.uint8))

# ---------- scene ----------
def costruisci(percorsi):
    lampade,*foto=[carica(p) for p in percorsi]
    pt=punti_luce(lampade)
    chiaro_base=luce(lampade)
    inizio=[0.10+i*0.27 for i in range(len(pt))]
    tutto=inizio[-1]+0.30 if pt else 0.3
    D0,D,TR,FINE=3.0,3.0,0.75,4.5
    n=len(foto); inizi=[D0+i*D for i in range(n)]; t_fine=D0+n*D; totale=t_fine+FINE

    domanda=riga("E quando fa buio?",1262,92)
    scritte=[riga(x,1300,66) for x in ("si accende il cortile","le luci si specchiano","il cielo diventa blu","la sera resta fuori","e dentro si fa festa")][:n]
    piccolo=logo_strato(1478,132)
    grande=logo_strato(800,320)
    nome=riga("Tenuta Bagnolasca",1020,82)
    luogo=maiuscole(LUOGO,1150,24,10)
    invito=riga("venite a vederla di sera",1300,54,col=ORO)

    def scena_lampade(t):
        z=1.10-0.07*morbido(t/D0)
        L=muovi(lampade,z)
        img=notte(L)
        chiaro=muovi(chiaro_base,z)
        m=np.zeros((H,W),np.float32); lampo=np.zeros((H,W),np.float32)
        for (x,y),t0 in zip(pt,inizio):
            u=t-t0
            if u<0: continue
            c=((x-W/2)*z+W/2,(y-H/2)*z+H/2)
            m=np.maximum(m,disco(c,10+90*morbido(u/0.6),340)**1.6*morbido(u/0.12))
            lampo=np.maximum(lampo,disco(c,30,40)*(1.0-0.55*morbido(u/0.45)))
        q=morbido((t-tutto)/0.55)
        m=np.maximum(m*(0.45+0.55*np.clip(chiaro*1.6,0,1)),q).astype(np.float32)
        img=mescola(img,L,m)
        return cv2.add(img,alone(L,lampo,2.6*(1-0.6*q)))

    def scena_foto(i,t):
        u=(t-inizi[i])/(D+TR)
        z=1.015+0.075*(u if i%2==0 else 1-u)
        return muovi(foto[i],z,dx=(18 if i%2 else -18)*(u-0.5))

    def fotogramma(t):
        if t<D0:
            img=scena_lampade(t)
        elif t<t_fine:
            i=int((t-D0)/D); loc=t-inizi[i]
            img=scena_foto(i,t)
            if loc<TR:
                prima=scena_foto(i-1,t) if i else scena_lampade(D0)
                img=accendi(prima,img,loc/TR)
        else:
            u=t-t_fine
            ultima=scena_foto(n-1,t_fine)
            sfondo=notte(muovi(lampade,1.04+0.02*u/FINE),0.22)
            if u<0.9: img=accendi(ultima,sfondo,u/0.9)
            else: img=sfondo
        scintille(img,t,1.0 if t<t_fine else 1.2)
        # scritte
        if t<D0:
            metti(img,domanda,1-morbido((t-D0+0.25)/0.25))
        elif t<t_fine:
            i=int((t-D0)/D); loc=t-inizi[i]
            a=morbido((loc-0.45)/0.35)*(1-morbido((loc-D+0.25)/0.25))
            metti(img,scritte[i],a,int(22*(1-morbido((loc-0.45)/0.5))))
        if t<t_fine:
            metti(img,piccolo,0.9*morbido((t-tutto)/0.5))
        else:
            u=t-t_fine
            metti(img,grande,morbido((u-0.55)/0.5),int(30*(1-morbido((u-0.55)/0.7))))
            metti(img,nome,morbido((u-0.95)/0.45))
            metti(img,luogo,morbido((u-1.25)/0.45))
            metti(img,invito,morbido((u-1.75)/0.45))
        return img

    eventi=inizio
    return fotogramma,totale,eventi

# ---------- suono originale: tappeto caldo e un rintocco a ogni accensione ----------
def suono(percorso,totale,eventi):
    sr=44100; n=int(totale*sr); t=np.arange(n)/sr
    x=np.zeros(n)
    accordi=[(146.83,220.0,293.66,369.99),(123.47,185.0,246.94,369.99),(196.0,246.94,293.66,392.0),(220.0,277.18,329.63,440.0)]
    durata=totale/len(accordi)
    for i,acc in enumerate(accordi):
        inv=np.clip((t-i*durata+0.6)/1.2,0,1)*np.clip(((i+1)*durata+0.6-t)/1.2,0,1)
        for fr in acc:
            x+=inv*0.045*(np.sin(2*np.pi*fr*t)+np.sin(2*np.pi*fr*1.003*t)+0.18*np.sin(4*np.pi*fr*t))
    note=[587.33,739.99,880.0,987.77,1174.66,880.0]
    for k,e in enumerate(eventi):
        s=int(e*sr); u=t[:n-s]
        fr=note[k%len(note)]
        x[s:]+=0.17*np.exp(-u*3.2)*np.clip(u/0.006,0,1)*(np.sin(2*np.pi*fr*u)+0.3*np.sin(2*np.pi*fr*2.76*u)*np.exp(-u*5))
    eco=x.copy()
    for rit,g in ((0.19,0.28),(0.37,0.16)):
        d=int(rit*sr); eco[d:]+=g*x[:-d]
    eco*=np.clip(t/0.15,0,1)*np.clip((totale-t)/1.4,0,1)
    eco=(eco/np.abs(eco).max()*0.7*32767).astype(np.int16)
    with wave.open(percorso,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(eco.tobytes())

def main():
    arg=sys.argv[1:]; prova="--prova" in arg
    arg=[a for a in arg if a!="--prova"]
    uscita,percorsi=arg[0],arg[1:]
    fotogramma,totale,eventi=costruisci(percorsi)
    if prova:
        os.makedirs(uscita,exist_ok=True)
        for t in (0.05,0.55,1.2,2.3,3.55,4.9,6.0,8.4,10.6,totale-3.0,totale-0.2):
            cv2.imwrite(f"{uscita}/{t:05.2f}.jpg",fotogramma(t))
        print(totale,[round(e,2) for e in eventi]); return
    wav=uscita+".wav"; musica.componi("lounge",totale,totale-4.5,wav,eventi)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",wav,"-shortest","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
        "-movflags","+faststart",uscita],stdin=subprocess.PIPE)
    for k in range(int(totale*FPS)):
        ff.stdin.write(fotogramma(k/FPS).tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg")
    os.remove(wav); print(round(totale,1),"s")

if __name__=="__main__": main()
