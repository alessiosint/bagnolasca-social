"""Reel 9:16 a tema.  python3 reel_stile.py TEMA CARTELLA_FOTO USCITA.mp4 [--prova]
Temi: tavola, pulmino, luce, inverno, cinquanta. Immagine piena dal primo fotogramma,
parole una alla volta, un passaggio diverso per tema, finale che torna all'inizio."""
import sys, os, subprocess, wave
import numpy as np, cv2
import musica
from PIL import Image, ImageDraw
from genera import *
from reel_luci import strato, metti, riga, maiuscole, logo_strato, morbido, ORO
H,FPS=1920,30
SCENA,PASSA,APRI,FINE=2.0,0.6,2.2,2.6
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)

def esce(t): t=max(0.0,min(1.0,t)); return 1-(1-t)**3

# ---------- foto ----------
class Foto:
    """Riempie lo schermo; scorre in orizzontale se la foto e' larga."""
    def __init__(self,p,da=0.5,a=0.5,z0=1.0,z1=1.08,cy=0.5,fx=None,fy=None):
        im=cv2.imread(p); h,w=im.shape[:2]
        k=max(W/w,H/h)*1.0
        self.im=cv2.resize(im,(max(W,round(w*k)),max(H,round(h*k))),interpolation=cv2.INTER_LANCZOS4)
        self.p=(da,a,z0,z1,cy); self.fuoco=(fx,fy)
    def __call__(self,u,spinta=0.0):
        da,a,z0,z1,cy=self.p
        u=max(0.0,min(1.15,u))
        z=z0+(z1-z0)*u+spinta
        h,w=self.im.shape[:2]
        cx=W/2+(w-W)*(da+(a-da)*min(1,u)); y=H/2+(h-H)*cy
        if self.fuoco[0] is not None: cx=self.fuoco[0]*w+(u-0.5)*30
        if self.fuoco[1] is not None: y=self.fuoco[1]*h
        cx=min(max(cx,W/2/z),w-W/2/z); y=min(max(y,H/2/z),h-H/2/z)
        m=np.float32([[z,0,W/2-z*cx],[0,z,H/2-z*y]])
        return cv2.warpAffine(self.im,m,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)

# ---------- passaggi ----------
def piatto(a,b,p,t):
    """La foto nuova si apre in un cerchio con un filo d'oro, come il bordo di un piatto."""
    q=morbido(p); r=q*1250
    d=np.sqrt((XX-W/2)**2+(YY-H*0.46)**2)
    m=np.clip(r-d,0,1).astype(np.float32)
    out=cv2.blendLinear(b,a,m,1-m)
    for rr,s,k in ((r,5,1.0),(r+26,2,0.6)):
        anello=(np.clip(s-np.abs(d-rr),0,1)*k*(1-morbido((p-0.8)/0.2))).astype(np.float32)
        oro=np.full_like(out,(150,205,245))
        out=cv2.blendLinear(oro,out,anello,1-anello)
    return out

def corsa(a,b,p,t):
    """Panoramica veloce con scia, come un mezzo che passa."""
    q=morbido(p); dx=int(q*W)
    striscia=np.concatenate([a,b],axis=1)[:,dx:dx+W]
    k=int(np.sin(np.pi*q)*170)
    return cv2.blur(striscia,(k|1,1)) if k>2 else striscia.copy()

def sole(a,b,p,t):
    """Una lama di sole attraversa lo schermo e lascia la foto nuova."""
    asse=(XX+YY*0.35)
    pos=-500+morbido(p)*(W+H*0.35+1000)
    m=np.clip((pos-asse)/140+0.5,0,1).astype(np.float32)
    out=cv2.blendLinear(b,a,m,1-m)
    lama=np.exp(-((asse-pos)/130.0)**2)*np.sin(np.pi*p)*0.55
    caldo=np.dstack([lama*120,lama*200,lama*255]).astype(np.uint8)
    return cv2.add(out,caldo)

rng=np.random.default_rng(11)
def _rumore(sc):
    return cv2.resize(rng.random((H//sc,W//sc)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
NEBBIA=None
def nebbia(a,b,p,t):
    """La nebbia della pianura sale, e quando si apre c'e' la foto nuova."""
    global NEBBIA
    if NEBBIA is None:
        n=_rumore(240)*0.65+_rumore(80)*0.35; n=(n-n.min())/(n.max()-n.min()); NEBBIA=np.concatenate([n,n[:,::-1]],axis=1)
    x0=int(t*90)%W; n=NEBBIA[:,x0:x0+W]
    m=np.clip((morbido(p)*1.5-n)/0.5,0,1).astype(np.float32)
    out=cv2.blendLinear(b,a,m,1-m)
    velo=(np.sin(np.pi*p)*(0.35+0.55*n)).astype(np.float32)
    return cv2.blendLinear(np.full_like(out,(214,208,202)),out,velo,1-velo)

def scatto(a,b,p,t):
    """Stacco con avvicinamento e un lampo caldo."""
    if p<0.5:
        z=1+0.25*(p*2)**3
        out=cv2.warpAffine(a,np.float32([[z,0,(1-z)*W/2],[0,z,(1-z)*H/2]]),(W,H))
    else:
        z=1+0.18*(1-(p-0.5)*2)**3
        out=cv2.warpAffine(b,np.float32([[z,0,(1-z)*W/2],[0,z,(1-z)*H/2]]),(W,H))
    lampo=max(0,1-abs(p-0.5)*4)
    return cv2.add(out,(int(22*lampo),int(55*lampo),int(85*lampo),0))

# ---------- coriandoli ----------
COR=[(rng.uniform(0,W),rng.uniform(-H,0),rng.uniform(420,760),rng.uniform(8,17),rng.uniform(0,6.28),rng.integers(0,3)) for _ in range(150)]
TINTE=[(80,180,225),(150,215,245),(120,140,150)]
def coriandoli(img,t):
    for x,y,v,s,f0,c in COR:
        yy=y+v*t+250
        if not -20<yy<H+20: continue
        xx=x+40*np.sin(t*2+f0)
        box=((float(xx),float(yy)),(float(s),float(s*0.55*abs(np.cos(t*6+f0))+2)),float((t*160+f0*57)%360))
        cv2.fillConvexPoly(img,cv2.boxPoints(box).astype(np.int32),TINTE[c],cv2.LINE_AA)

# ---------- parole ----------
def parole(testo,y,dim):
    """Una riga per elemento di testo; ogni parola e' uno strato a se'."""
    d=ImageDraw.Draw(Image.new("L",(8,8))); font=f(SERIF_IT,dim,500)
    out=[]
    for n,linea in enumerate(testo.split("|")):
        tot=d.textlength(linea,font=font); x=W/2-tot/2
        for p in linea.split(" "):
            out.append(strato(lambda dr,s,x=x,p=p,n=n:dr.text((x,y+n*dim*1.18),p,font=font,fill=CREMA_CHIARA+(255,))))
            x+=d.textlength(p+" ",font=font)
    return out

def scrivi(img,ps,loc,dura,ritardo=0.12,passo=0.11):
    fuori=1-morbido((loc-dura+0.2)/0.2)
    for i,s in enumerate(ps):
        q=(loc-ritardo-i*passo)/0.28
        metti(img,s,morbido(q)*fuori,int(34*(1-esce(q))))

OMBRA=(1-0.46*np.exp(-((YY[:,:1]-1370)/270.0)**2)).astype(np.float32)
def ombra_testo(img,k=1.0):
    y0,y1=500,1920
    fatt=1-(1-OMBRA[y0:y1,0])*k
    tab=img[y0:y1].astype(np.uint16)*(fatt*256).astype(np.uint16)[:,None,None]
    img[y0:y1]=(tab>>8).astype(np.uint8)

# ---------- temi ----------
D=dict
TEMI={
 "tavola":D(passa=piatto,musica="valzer",battute=6,coda=4.5,gancio="Dove vi|sedete?",
   scene=[("01.jpg",D(z0=1.0,z1=1.07),None),
          ("01.jpg",D(z0=1.5,z1=1.66,fx=0.5,fy=0.3),"I fiori|al centro"),
          ("01.jpg",D(z0=1.62,z1=1.48,fx=0.3,fy=0.62),"Ogni posto|preparato"),
          ("02.jpg",D(z0=1.12,z1=1.0),"O sotto le|vetrate?"),
          ("02.jpg",D(z0=1.45,z1=1.62,fx=0.34,fy=0.8),"Una lunga|tavolata"),
          ("02.jpg",D(z0=1.6,z1=1.44,fx=0.52,fy=0.22),"Con il sole|in sala")],
   invito="la apparecchiamo con voi"),
 "pulmino":D(passa=corsa,musica="spensierato",battute=4,coda=4.8,gancio="Guardate|chi arriva",
   scene=[("03.jpg",D(z0=1.0,z1=1.25),None),
          ("01.jpg",D(da=0.12,a=0.5),"Verde, con|i nastri bianchi"),
          ("01.jpg",D(z0=1.2,z1=1.34,fx=0.34,fy=0.3),"I fiori sul|cruscotto"),
          ("02.jpg",D(da=0.75,a=0.35),"Le porte|aperte"),
          ("02.jpg",D(z0=1.3,z1=1.18,fx=0.44,fy=0.42),"I sedili|color sabbia"),
          ("04.jpg",D(z0=1.14,z1=1.0),"E i fiori|ad aspettarlo")],
   invito="venite a vedere il cortile"),
 "luce":D(passa=sole,musica="marimba",battute=4,coda=4.8,gancio="Quanta luce|entra?",
   scene=[("02.jpg",D(z0=1.0,z1=1.1),None),
          ("02.jpg",D(z0=1.5,z1=1.62,fx=0.55,fy=0.8),"Il sole sul|pavimento"),
          ("02.jpg",D(z0=1.55,z1=1.42,fx=0.5,fy=0.2),"Il legno|sopra la testa"),
          ("01.jpg",D(da=0.6,a=0.4),"Le vetrate|sul cortile"),
          ("03.jpg",D(z0=1.1,z1=1.0),"I tavoli|pronti in sala"),
          ("03.jpg",D(z0=1.35,z1=1.5,fx=0.3,fy=0.6),"Le tovaglie|bianche"),
          ("04.jpg",D(da=0.2,a=0.8,z0=1.0,z1=1.03),"E la cascina|nel verde")],
   invito="venite a vederla di giorno"),
 "inverno":D(passa=nebbia,musica="carillon",battute=4,coda=3.7,gancio="E in|inverno?",
   scene=[("01.jpg",D(z0=1.0,z1=1.09),None),
          ("01.jpg",D(z0=1.45,z1=1.62,fx=0.33,fy=0.43),"I rami|spogli"),
          ("02.jpg",D(z0=1.1,z1=1.0),"Il cortile|libero"),
          ("02.jpg",D(z0=1.5,z1=1.36,fx=0.85,fy=0.22),"I mattoni e|la lanterna"),
          ("03.jpg",D(z0=1.0,z1=1.1),"La sera si|accendono i lampioni"),
          ("03.jpg",D(z0=1.5,z1=1.68,fx=0.38,fy=0.5),"Il giardino|illuminato")],
   invito="venite a vedere il giardino"),
 "cinquanta":D(passa=scatto,musica="festa",battute=4,coda=4.6,gancio="Cinquant'anni|da festeggiare?",
   scene=[("01.jpg",D(z0=1.0,z1=1.1),None),
          ("01.jpg",D(z0=1.45,z1=1.58,fx=0.7,fy=0.64),"Il numero|giusto"),
          ("01.jpg",D(z0=1.55,z1=1.42,fx=0.25,fy=0.4),"L'arco di|palloncini"),
          ("02.jpg",D(z0=1.12,z1=1.0),"La sala|pronta"),
          ("02.jpg",D(z0=1.45,z1=1.62,fx=0.55,fy=0.36),"Palloncini|oro"),
          ("03.jpg",D(z0=1.0,z1=1.1),"Tavoli tondi,|sedie trasparenti"),
          ("03.jpg",D(z0=1.4,z1=1.55,fx=0.45,fy=0.58),"Mancate|solo voi")],
   invito="e la vostra festa?"),
}

def costruisci(nome,cartella):
    T=TEMI[nome]; passa=T["passa"]
    foto=[Foto(os.path.join(cartella,fl),**kw) for fl,kw,_ in T["scene"]]
    SCENA=T["battute"]*60/musica.BPM[T["musica"]]; APRI=SCENA; FINE=T["coda"]
    durate=[SCENA]*len(foto)
    inizi=list(np.cumsum([0]+durate[:-1])); t_fine=sum(durate); totale=t_fine+FINE
    gancio=parole(T["gancio"],1220,100)
    testi=[parole(x,1262,86) if x else None for _,_,x in T["scene"]]
    piccolo=logo_strato(1550,100)
    grande=logo_strato(790,320); nomet=riga("Tenuta Bagnolasca",1010,82)
    luogo=maiuscole(LUOGO,1140,24,10); invito=riga(T["invito"],1300,56,col=ORO)

    def base(i,t):
        u=(t-inizi[i])/(durate[i]+PASSA)
        loc=t-inizi[i]
        return foto[i](max(0,u+(PASSA/2/(durate[i]+PASSA) if i else 0)),0.07*(1-esce((loc+PASSA/2)/0.9)) if i else 0.0)

    def fotogramma(t):
        if t<t_fine:
            i=max(k for k,s in enumerate(inizi) if t+PASSA/2>=s); loc=t-inizi[i]+(PASSA/2 if i else 0)
            if i and loc<PASSA: img=passa(base(i-1,t),base(i,t),loc/PASSA,t)
            else: img=base(i,t)
            if nome=="cinquanta": coriandoli(img,t)
            ombra_testo(img)
            if i==0: scrivi(img,gancio,loc,durate[0],ritardo=-0.3,passo=0.16)
            else:
                scrivi(img,testi[i],loc,durate[i],ritardo=0.3)
            metti(img,piccolo,0.9*morbido((t-1.0)/0.5))
            return img
        u=t-t_fine
        ult=foto[-1](durate[-1]/(durate[-1]+PASSA))
        sfondo=cv2.convertScaleAbs(cv2.GaussianBlur(foto[0](0.0),(0,0),9),alpha=0.30)
        img=passa(base(len(foto)-1,t_fine),sfondo,u/PASSA,t) if u<PASSA else sfondo
        if nome=="cinquanta": coriandoli(img,u)
        via=1-morbido((u-FINE+0.45)/0.35)
        metti(img,grande,morbido((u-0.3)/0.4)*via,int(30*(1-esce((u-0.3)/0.6))))
        metti(img,nomet,morbido((u-0.6)/0.35)*via)
        metti(img,luogo,morbido((u-0.8)/0.35)*via)
        metti(img,invito,morbido((u-1.05)/0.35)*via)
        r=morbido((u-FINE+0.4)/0.4)
        if r>0:   # torna al primo fotogramma, cosi' il video gira senza stacco
            primo=fotogramma(0.0)
            img=cv2.addWeighted(primo,r,img,1-r,0)
        return img

    return fotogramma,totale,(T["musica"],t_fine)

def main():
    arg=[a for a in sys.argv[1:] if a!="--prova"]; prova="--prova" in sys.argv
    nome,cartella,uscita=arg
    fotogramma,totale,(stile,finale)=costruisci(nome,cartella)
    if prova:
        S_=finale/len(TEMI[nome]['scene']); momenti=[(k+0.6)*S_ for k in range(len(TEMI[nome]['scene']))]+[totale-1.0]
        S=np.concatenate([cv2.resize(fotogramma(t),(360,640)) for t in momenti],axis=1)
        cv2.imwrite(uscita,S); print(nome,round(totale,1)); return
    wav=uscita+".wav"; musica.componi(stile,totale,finale,wav)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",wav,"-shortest","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
        "-movflags","+faststart",uscita],stdin=subprocess.PIPE)
    for k in range(int(totale*FPS)):
        ff.stdin.write(fotogramma(k/FPS).tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg")
    os.remove(wav); print(nome,round(totale,1),"s")

if __name__=="__main__": main()
