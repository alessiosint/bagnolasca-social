# Estratto di genera.py del progetto: modelli copertina, voce, chiusura e TikTok.
from PIL import Image, ImageDraw, ImageFont
import os, sys, json
QUI=os.path.dirname(os.path.abspath(__file__))
CREMA=(245,238,222); TERRA=(110,67,39); TERRA_SCURO=(74,44,24); CREMA_CHIARA=(251,246,236)
LINEA=(206,185,157); LINEA_SCURA=(176,148,122)
F=os.path.join(QUI,"assets","fonts")
SERIF=os.path.join(F,"Lora-Variable.ttf"); SERIF_IT=os.path.join(F,"Lora-Italic-Variable.ttf"); SANS=os.path.join(F,"Poppins-Light.ttf")
LUOGO="BAGNOLO CREMASCO"; W,M=1080,128
def f(path,size,wght=None):
    ft=ImageFont.truetype(path,size)
    if wght:
        try: ft.set_variation_by_axes([wght])
        except Exception: pass
    return ft
def logo_mask():
    im=Image.open(os.path.join(QUI,"assets","logo.jpeg")).convert("L").resize((1600,1600),Image.LANCZOS)
    def conv(v):
        a=max(0,min(255,int((245-v)*255/(245-118))))
        return 0 if a<26 else a
    px=im.point(conv); return px.crop(px.getbbox())
LOGO=logo_mask()
def draw_logo(img,cx,cy,w,colore,opacity=255):
    m=LOGO.copy(); h=int(w*m.height/m.width); m=m.resize((w,h),Image.LANCZOS)
    if opacity<255: m=m.point(lambda v:int(v*opacity/255))
    img.paste(Image.new("RGB",m.size,colore),(int(cx-w/2),int(cy-h/2)),m)
def sp_text(d,xy,t,font,colore,tr,center=False):
    larg=sum(d.textlength(c,font=font)+tr for c in t)-tr; x,y=xy
    if center: x-=larg/2
    for c in t:
        d.text((x,y),c,font=font,fill=colore); x+=d.textlength(c,font=font)+tr
    return larg
def wrap(d,t,font,mw):
    righe,riga=[],""
    for p in t.split():
        prova=(riga+" "+p).strip()
        if d.textlength(prova,font=font)<=mw or not riga: riga=prova
        else: righe.append(riga); riga=p
    if riga: righe.append(riga)
    return righe
def para(d,x,y,t,font,colore,mw,lh,center=False):
    for r in wrap(d,t,font,mw):
        d.text((x,y),r,font=font,fill=colore,anchor="ma" if center else "la"); y+=lh
    return y
def base(H,scuro=False):
    img=Image.new("RGB",(W,H),TERRA if scuro else CREMA); d=ImageDraw.Draw(img); col=LINEA_SCURA if scuro else LINEA
    d.rectangle([46,46,W-47,H-47],outline=col,width=2); d.rectangle([57,57,W-58,H-58],outline=col,width=1)
    return img,d
def filetto(d,x,y,c,w=92): d.line([x,y,x+w,y],fill=c,width=2)
def freccia(d,x,y,c):
    d.line([x,y,x+46,y],fill=c,width=2); d.line([x+34,y-9,x+46,y],fill=c,width=2); d.line([x+34,y+9,x+46,y],fill=c,width=2)
def s_copertina(H,occ,t1,t2):
    img,d=base(H); draw_logo(img,W/2,H*0.215,250,TERRA); b=H-116
    larg=sp_text(d,(M,b),"SCORRI",f(SANS,20),TERRA,8); freccia(d,M+larg+26,b+13,TERRA); filetto(d,M,b-48,TERRA)
    dim=96
    while dim>54:
        ft=f(SERIF,dim,400); fi=f(SERIF_IT,dim,400)
        if max(d.textlength(t1,font=ft),d.textlength(t2,font=fi))<=W-2*M: break
        dim-=4
    passo=int(dim*1.15)
    d.text((M,b-208),t2,font=fi,fill=TERRA_SCURO); d.text((M,b-208-passo),t1,font=ft,fill=TERRA_SCURO)
    sp_text(d,(M,b-392),occ,f(SANS,21),TERRA,9); return img
def s_voce(H,numero,titolo,corpo,scuro=False):
    img,d=base(H,scuro); testo=CREMA_CHIARA if scuro else TERRA_SCURO; acc=CREMA_CHIARA if scuro else TERRA
    fb=f(SANS,30); ft=f(SERIF,70,400); mw=W-2*M-40
    rt=wrap(d,titolo,ft,mw); rc=wrap(d,corpo,fb,mw)
    alt=60+len(rt)*88+74+60+len(rc)*54; y=int((H-alt)/2)-20
    sp_text(d,(M,y),numero,f(SANS,21),acc,9); y+=74
    for r in rt: d.text((M,y),r,font=ft,fill=testo); y+=88
    y+=52; filetto(d,M,y,acc); y+=62; para(d,M,y,corpo,fb,testo,mw,54)
    draw_logo(img,W/2,H-118,98,acc,205); return img
def s_tk_cop(H,testo):
    img,d=base(H); mw=W-2*M; dim=130; ft=f(SERIF,dim,400); righe=wrap(d,testo,ft,mw)
    while dim>50 and len(righe)>4:
        dim-=4; ft=f(SERIF,dim,400); righe=wrap(d,testo,ft,mw)
    lh=int(dim*1.18); y=int((H-len(righe)*lh)/2)
    for r in righe: d.text((W/2,y),r,font=ft,fill=TERRA_SCURO,anchor="ma"); y+=lh
    b=H-116; larg=sp_text(d,(M,b),"SCORRI",f(SANS,20),TERRA,8); freccia(d,M+larg+26,b+13,TERRA); return img
def s_tk_voce(H,titolo,corpo,scuro=False):
    img,d=base(H,scuro); testo=CREMA_CHIARA if scuro else TERRA_SCURO; acc=CREMA_CHIARA if scuro else TERRA
    fb=f(SANS,34); ft=f(SERIF,76,400); mw=W-2*M-40
    rt=wrap(d,titolo,ft,mw); rc=wrap(d,corpo,fb,mw); y=int((H-(len(rt)*90+40+62+len(rc)*58))/2)
    for r in rt: d.text((M,y),r,font=ft,fill=testo); y+=90
    y+=40; filetto(d,M,y,acc); y+=62; para(d,M,y,corpo,fb,testo,mw,58); return img
def s_chiusura(H,t1,t2,corpo):
    img,d=base(H); fb=f(SANS,30); righe=len(wrap(d,corpo,fb,640))
    y=int((H-(300+40+200+54+righe*54+76))/2); draw_logo(img,W/2,y+150,296,TERRA); y+=344
    dim=72
    while max(d.textlength(t1,font=f(SERIF,dim,400)),d.textlength(t2,font=f(SERIF_IT,dim,400)))>W-2*M: dim-=2
    d.text((W/2,y),t1,font=f(SERIF,dim,400),fill=TERRA_SCURO,anchor="ma"); y+=96
    d.text((W/2,y),t2,font=f(SERIF_IT,dim,400),fill=TERRA_SCURO,anchor="ma"); y+=124
    filetto(d,W/2-46,y,TERRA); y+=54; y=para(d,W/2,y,corpo,fb,TERRA_SCURO,640,54,center=True)+46
    sp_text(d,(W/2,y),"LINK IN BIO · "+LUOGO,f(SANS,21),TERRA,8,center=True); return img
