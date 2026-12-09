"""Formati standard per foto, video, testi e menù di Tenuta Bagnolasca.

  python3 modelli.py foto  IMMAGINE USCITA [--titolo T] [--occhiello O] [--verticale]
  python3 modelli.py video FILMATO USCITA.mp4 [--titolo T] [--occhiello O]
  python3 modelli.py testo dati.json CARTELLA [--verticale]
  python3 modelli.py menu  dati.json CARTELLA [--verticale]

testo: {"occhiello":"","titolo":"","titolo_corsivo":"","paragrafi":["..."]}
menu:  {"occhiello":"","titolo":"","titolo_corsivo":"","sezioni":[{"nome":"","piatti":[{"nome":"","nota":""}]}],"piede":""}
I testi vanno riportati come li scrive Alessio. Le pagine in più si creano da sole.
"""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageOps
from genera import *
import fregi

# TikTok ritaglia le foto 9:16 sui telefoni alti: le pagine verticali sono 3:4.
def altezza(verticale): return 1440 if verticale else 1350

def firma(img, d, H, piede=140):
    draw_logo(img, W/2, H-piede, 96, TERRA)

def foto(percorso, uscita, titolo=None, occhiello=None, verticale=False, finestra=False, H=None):
    """Stile scelto il 9/12/2026: bordo stretto, foto grande, ghirigori in trasparenza."""
    H = H or altezza(verticale)
    img = Image.new("RGB", (W, H), CREMA); d = ImageDraw.Draw(img)
    d.rectangle([15, 15, W-16, H-16], outline=LINEA_SCURA, width=1)
    sotto = 270 if titolo else 190
    if H == 1920: sotto += 140               # video: TikTok copre il bordo basso
    x0, y0, x1, y1 = 34, 34, W-34, H-sotto
    if not finestra:
        im = ImageOps.exif_transpose(Image.open(percorso)).convert("RGB")
        r, rb = im.width/im.height, (x1-x0)/(y1-y0)
        if r > rb*1.6:                       # foto orizzontale: non si taglia oltre
            h = round((x1-x0)/(r/1.25)); y0 += (y1-y0-h)//2; y1 = y0+h
        img.paste(ImageOps.fit(im, (x1-x0, y1-y0), Image.LANCZOS, centering=(0.5, 0.5)), (x0, y0))
        fregi.applica(img, (x0, y0, x1, y1))
    base_y = H-sotto
    if titolo:
        if occhiello: sp_text(d, (W/2, base_y+26), occhiello.upper(), f(SANS,18), TERRA, 8, center=True)
        dim = 52
        while d.textlength(titolo, font=f(SERIF_IT,dim,400)) > W-2*M and dim > 30: dim -= 2
        d.text((W/2, base_y+60), titolo, font=f(SERIF_IT,dim,400), fill=TERRA_SCURO, anchor="ma")
        draw_logo(img, W/2, base_y+190, 80, TERRA)
    else:
        draw_logo(img, W/2, base_y+80, 84, TERRA)
        sp_text(d, (W/2, base_y+140), LUOGO, f(SANS,17), TERRA, 8, center=True)
    if uscita: img.save(uscita, quality=93)
    return img, (x0, y0, x1-x0, y1-y0)

def video(percorso, uscita, titolo=None, occhiello=None):
    fondo, (x, y, w, h) = foto(None, None, titolo, occhiello, verticale=True, finestra=True, H=1920)
    w -= w % 2; h -= h % 2
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "fondo.png"); fondo.save(p)
        sopra = Image.new("RGBA", fondo.size, fregi.ORO+(0,))
        sopra.putalpha(fregi.strato(fondo.size, (x, y, x+w, y+h)))
        q = os.path.join(tmp, "fregi.png"); sopra.save(q)
        filtro = (f"[1:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}[v];"
                  f"[0:v][v]overlay={x}:{y}:shortest=1[b];[b][2:v]overlay=0:0,format=yuv420p[o]")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-i",p,"-i",percorso,"-i",q,
                        "-filter_complex",filtro,"-map","[o]","-map","1:a?","-r","30",
                        "-c:v","libx264","-crf","21","-c:a","aac","-movflags","+faststart",uscita], check=True)

def testata(img, d, dati, verticale):
    y = 140 if verticale else 124
    if dati.get("occhiello"):
        sp_text(d, (W/2, y), dati["occhiello"].upper(), f(SANS,20), TERRA, 9, center=True); y += 52
    for chiave, font in (("titolo", SERIF), ("titolo_corsivo", SERIF_IT)):
        t = dati.get(chiave)
        if not t: continue
        dim = 72
        while d.textlength(t, font=f(font,dim,400)) > W-2*M and dim > 36: dim -= 2
        d.text((W/2, y), t, font=f(font,dim,400), fill=TERRA_SCURO, anchor="ma"); y += int(dim*1.22)
    y += 28; filetto(d, W/2-46, y, TERRA)
    return y + 52

def blocchi_testo(d, dati):
    ft = f(SANS,31); mw = W-2*M
    for par in dati["paragrafi"]:
        righe = []
        for r in par.split("\n"): righe += wrap(d, r, ft, mw)
        for i, r in enumerate(righe):
            yield ([(r, ft, TERRA_SCURO)], 52 + (34 if i == len(righe)-1 else 0), False)

def blocchi_menu(d, dati, k=1.0):
    mw = W-2*M-20
    fn, fp, fi = f(SANS,round(20*k)), f(SERIF,round(38*k),400), f(SERIF_IT,round(27*k),400)
    for s in dati["sezioni"]:
        if s.get("nome"): yield ([(s["nome"].upper(), fn, TERRA, 8)], round(54*k), True)
        for i, p in enumerate(s["piatti"]):
            righe = [(r, fp, TERRA_SCURO) for r in wrap(d, p["nome"], fp, mw)]
            righe += [(r, fi, TERRA) for r in wrap(d, p.get("nota",""), fi, mw)]
            alt = round(sum(50 if r[1] is fp else 38 for r in righe)*k + (52 if i == len(s["piatti"])-1 else 20)*k)
            yield (righe, alt, False)

def pagine(dati, tipo, cartella, verticale=False):
    H = altezza(verticale); os.makedirs(cartella, exist_ok=True)
    prova = ImageDraw.Draw(Image.new("RGB",(10,10)))
    limite = H - 235
    inizio = testata(*base(H), dati, verticale)
    k = 1.0
    if tipo == "menu":                      # se basta stringere un poco, una pagina sola
        for prova_k in (1.0, 0.92, 0.85, 0.78):
            if inizio + sum(b[1] for b in blocchi_menu(prova, dati, prova_k)) <= limite + 30:
                k = prova_k; limite += 30; break
        blocchi = list(blocchi_menu(prova, dati, k))
    else:
        blocchi = list(blocchi_testo(prova, dati))
    gruppi, g, y = [], [], inizio
    for i, b in enumerate(blocchi):
        # una sezione non si spezza tra due pagine, se in una pagina ci sta
        serve = b[1]
        if b[2]:
            j = i+1
            while j < len(blocchi) and not blocchi[j][2]: serve += blocchi[j][1]; j += 1
        if g and y+serve > limite: gruppi.append(g); g, y = [], inizio
        g.append(b); y += b[1]
    gruppi.append(g)
    uscite = []
    for n, g in enumerate(gruppi, 1):
        img, d = base(H); y0 = testata(img, d, dati, verticale)
        y = y0 + max(0, (limite-y0-sum(b[1] for b in g))//2)
        for righe, alt, _ in g:
            yy = y
            for r in righe:
                if len(r) == 4: sp_text(d, (W/2, yy), r[0], r[1], r[2], r[3], center=True); yy += round(40*k)
                else:
                    d.text((W/2, yy), r[0], font=r[1], fill=r[2], anchor="ma")
                    yy += 52 if tipo == "testo" else round((50 if r[1].size == round(38*k) else 38)*k)
            y += alt
        basso = H - 150
        firma(img, d, H, H-basso)
        if dati.get("piede") and n == len(gruppi):
            d.text((W/2, basso-108), dati["piede"], font=f(SERIF_IT,38,400), fill=TERRA_SCURO, anchor="ma")
        p = os.path.join(cartella, f"{n:02d}.jpg"); img.save(p, quality=93); uscite.append(p)
    return uscite

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("tipo", choices=["foto","video","testo","menu"])
    a.add_argument("entrata"); a.add_argument("uscita"); a.add_argument("--titolo"); a.add_argument("--occhiello")
    a.add_argument("--verticale", action="store_true"); o = a.parse_args()
    if o.tipo == "foto": foto(o.entrata, o.uscita, o.titolo, o.occhiello, o.verticale)
    elif o.tipo == "video": video(o.entrata, o.uscita, o.titolo, o.occhiello)
    else: print("\n".join(pagine(json.load(open(o.entrata)), o.tipo, o.uscita, o.verticale)))
