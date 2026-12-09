"""Reel animato 9:16.  python3 reel.py USCITA.mp4 --titolo T --occhiello O FOTO1 FOTO2 ..."""
import argparse, subprocess
from PIL import Image, ImageDraw, ImageOps, ImageFilter
from genera import *
import fregi
H,FPS=1920,30
BOX=(0,0,W,H)                      # foto a tutto schermo: Instagram taglia i lati sui telefoni alti
SICURA=(96,300,W-96,1600)          # ghirigori, titolo e logo stanno qui dentro (feed 4:5, didascalia, tasti)
BW,BH=BOX[2]-BOX[0],BOX[3]-BOX[1]
DUR,SFUMA,FINE=3.0,0.55,2.8

def morbido(t): t=max(0,min(1,t)); return t*t*(3-2*t)

def prepara(p):
    im=ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    k=max(BW/im.width,BH/im.height)*1.14
    return im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS)

def inquadra(im,i,t):
    """Zoom lento, alternando avvicinamento e allontanamento, con lieve scorrimento."""
    z=1.0+0.10*(t if i%2==0 else 1-t)
    w,h=BW*1.14/z,BH*1.14/z
    if im.width>BW*1.6:   # foto orizzontale: panoramica lungo la scena invece di un ritaglio fisso
        a0,a1=(0.15,0.80) if i%2==0 else (0.85,0.20)
        dx=(im.width-w)*(a0+(a1-a0)*morbido(t))
    else:
        dx=(im.width-w)*(0.5+(0.22 if i%4<2 else -0.22)*(t-0.5))
    w,h=min(w,im.width),min(h,im.height)
    dx=max(0,min(dx,im.width-w)); dy=(im.height-h)*0.5
    return im.resize((BW,BH),Image.BICUBIC,box=(dx,dy,dx+w,dy+h))

def marchio():
    """Logo e luogo in chiaro, con ombra, sopra la foto."""
    m=Image.new("L",(W,H),0); draw_logo(m,W/2,1446,112,(255,255,255))
    t=Image.new("RGBA",(W,H),CREMA_CHIARA+(0,)); t.putalpha(m)
    sp_text(ImageDraw.Draw(t),(W/2,1524),LUOGO,f(SANS,18),CREMA_CHIARA+(255,),8,center=True)
    o=Image.new("RGBA",(W,H),(10,6,2,0))
    o.putalpha(t.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point([min(255,int(v*2.2)) for v in range(256)]))
    o.alpha_composite(t); return o

def titolo_strato(titolo,occhiello):
    s=Image.new("RGBA",(W,H),(0,0,0,0)); o=Image.new("RGBA",(W,H),(0,0,0,0))
    for img,col in ((o,(10,6,20,210)),(s,CREMA_CHIARA+(255,))):
        d=ImageDraw.Draw(img)
        if occhiello: sp_text(d,(W/2,430),occhiello.upper(),f(SANS,24),col,10,center=True)
        dim=76
        while d.textlength(titolo,font=f(SERIF_IT,dim,400))>SICURA[2]-SICURA[0]-120 and dim>40: dim-=2
        d.text((W/2,480),titolo,font=f(SERIF_IT,dim,400),fill=col,anchor="ma")
    o=o.filter(ImageFilter.GaussianBlur(9)); o.alpha_composite(s); return o

def chiusura(q):
    img=Image.new("RGB",(W,H),CREMA); d=ImageDraw.Draw(img)
    m=fregi.strato((W,H),SICURA,morbido(q/0.7),1.0)
    img.paste(LINEA_SCURA,(0,0),m)
    a=int(255*morbido((q-0.15)/0.45))
    draw_logo(img,W/2,790,330,TERRA,a)
    t=Image.new("RGBA",(W,H),(0,0,0,0)); dt=ImageDraw.Draw(t)
    dt.text((W/2,1090),"Tenuta Bagnolasca",font=f(SERIF_IT,72,400),fill=TERRA_SCURO+(255,),anchor="ma")
    sp_text(dt,(W/2,1210),LUOGO,f(SANS,22),TERRA+(255,),10,center=True)
    t.putalpha(t.getchannel("A").point([int(v*morbido((q-0.35)/0.45)) for v in range(256)]))
    img.paste(t,(0,0),t); return img

def main():
    a=argparse.ArgumentParser(); a.add_argument("uscita"); a.add_argument("foto",nargs="+")
    a.add_argument("--titolo"); a.add_argument("--occhiello"); a=a.parse_args()
    ims=[prepara(p) for p in a.foto]; n=len(ims)
    logo=marchio()
    tit=titolo_strato(a.titolo,a.occhiello) if a.titolo else None
    passo=DUR-SFUMA; inizio_fine=n*passo; totale=inizio_fine+FINE
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-shortest","-c:v","libx264","-preset","medium","-crf","20",
        "-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",a.uscita],stdin=subprocess.PIPE)
    pieno=fregi.strato((W,H),SICURA)
    ombra=pieno.filter(ImageFilter.GaussianBlur(2.5)).point([int(v*0.45) for v in range(256)])
    for k in range(int(totale*FPS)):
        t=k/FPS
        i=min(n-1,int(t/passo)); loc=t-i*passo
        foto=inquadra(ims[i],i,min(1,loc/DUR))
        if i>0 and loc<SFUMA:
            prima=inquadra(ims[i-1],i-1,min(1,(loc+passo)/DUR))
            foto=Image.blend(prima,foto,morbido(loc/SFUMA))
        q=morbido(t/1.6)
        img=foto.copy()
        if q<1: fregi.applica(img,SICURA,q)
        else: img.paste((30,18,10),(1,2),ombra); img.paste(fregi.ORO,(0,0),pieno)
        img.paste(logo,(0,0),logo)
        if tit:
            al=morbido((t-0.5)/0.7)*(1-morbido((t-passo*1.0)/0.5))
            if al>0:
                s=tit.copy()
                if al<1: s.putalpha(s.getchannel("A").point([int(v*al) for v in range(256)]))
                img.paste(s,(0,0),s)
        u=t-inizio_fine
        if u>-0.0:
            c=chiusura(u/FINE*1.25)
            img=Image.blend(img,c,morbido(u/0.6)) if u<0.6 else c
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg")
    print(round(totale,1),"s")

if __name__=="__main__": main()
