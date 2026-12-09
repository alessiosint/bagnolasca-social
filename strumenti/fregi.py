"""Cornice stretta con ghirigori in trasparenza (stile scelto da Alessio il 9/12/2026)."""
import math
from PIL import Image, ImageDraw, ImageChops, ImageOps, ImageFilter
ORO=(238,214,170)
L,S=290,4

def _bez(p,n=220):
    a,b,c,e=p
    return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*e[k] for k in (0,1)) for t in (i/n for i in range(n+1))]

def _angolo():
    """Fregio dell'angolo in alto a sinistra, simmetrico sulla diagonale."""
    im=Image.new("L",(L*S,L*S),0); d=ImageDraw.Draw(im)
    def tratto(p,w0,w1):
        pts=_bez(p)
        for i,(x,y) in enumerate(pts):
            w=(w0+(w1-w0)*i/len(pts))*S/2
            d.ellipse([x*S-w,y*S-w,x*S+w,y*S+w],fill=255)
    def foglia(x,y,ang,lung):
        a=math.radians(ang); ux,uy=math.cos(a),math.sin(a)
        alto,basso=[],[]
        for i in range(25):
            t=i/24; h=math.sin(math.pi*t)*lung*0.19
            px,py=x+ux*lung*t,y+uy*lung*t
            alto.append(((px-uy*h)*S,(py+ux*h)*S)); basso.append(((px+uy*h)*S,(py-ux*h)*S))
        d.polygon(alto+basso[::-1],fill=255)
    def punto(x,y,r): d.ellipse([(x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S],fill=255)
    rami=[ ([(16,16),(80,-2),(140,44),(204,24)],3.4,1.6),
           ([(204,24),(244,10),(262,40),(240,46)],1.6,1.3),
           ([(240,46),(226,48),(226,32),(238,33)],1.3,1.0),
           ([(30,26),(52,70),(112,76),(122,48)],2.8,1.5),
           ([(122,48),(128,30),(102,26),(100,42)],1.5,1.2),
           ([(100,42),(100,52),(112,52),(112,45)],1.2,1.0),
           ([(140,30),(160,52),(186,50),(188,40)],1.5,0.8)]
    foglie=[(58,17,-28,24),(86,19,34,22),(116,28,-12,23),(160,34,50,20),(186,27,-36,21),(66,57,62,19)]
    punti=[(268,22,2.4),(280,22,1.6),(134,60,2.2)]
    for p,a,b in rami:
        tratto(p,a,b); tratto([(y,x) for x,y in p],a,b)
    for x,y,ang,l in foglie:
        foglia(x,y,ang,l); foglia(y,x,90-ang,l)
    for x,y,r in punti: punto(x,y,r); punto(y,x,r)
    foglia(24,24,45,40); punto(72,72,3)
    return im.resize((L,L),Image.LANCZOS)

ANGOLO=_angolo()
_DIST=None
def _distanza():
    global _DIST
    if _DIST is None:
        _DIST=Image.new("L",(L,L))
        _DIST.putdata([min(255,int(math.hypot(x,y)*255/(L*1.2))) for y in range(L) for x in range(L)])
    return _DIST

def strato(dim, box, quanto=1.0, forza=0.82):
    """Maschera L grande quanto la pagina con filo interno e quattro fregi.
    quanto 0..1: i tratti si disegnano partendo dagli angoli."""
    W,H=dim; x0,y0,x1,y1=box
    m=Image.new("L",dim,0); d=ImageDraw.Draw(m)
    q=max(0.0,min(1.0,quanto))
    # filo: cresce dagli angoli verso il centro
    a,b,c,e=x0+16,y0+16,x1-17,y1-17
    lx,ly=(c-a)/2*q,(e-b)/2*q
    for x,sx in ((a,1),(c,-1)):
        for y,sy in ((b,1),(e,-1)):
            if q>0:
                d.line([x,y,x+sx*lx,y],fill=150,width=1); d.line([x,y,x,y+sy*ly],fill=150,width=1)
    fr=ANGOLO
    if q<1:
        soglia=q*255
        riv=_distanza().point([max(0,min(255,int((soglia-v)*14))) for v in range(256)])
        fr=ImageChops.multiply(ANGOLO,riv)
    for im,pos in ((fr,(x0+6,y0+6)),(ImageOps.mirror(fr),(x1-6-L,y0+6)),
                   (ImageOps.flip(fr),(x0+6,y1-6-L)),(ImageOps.flip(ImageOps.mirror(fr)),(x1-6-L,y1-6-L))):
        m.paste(255,pos,im)
    return m.point([int(v*forza) for v in range(256)])

def applica(img, box, quanto=1.0):
    m=strato(img.size,box,quanto)
    ombra=m.filter(ImageFilter.GaussianBlur(2.5)).point([int(v*0.45) for v in range(256)])
    img.paste((30,18,10),(1,2),ombra)
    img.paste(ORO,(0,0),m)
    return img
