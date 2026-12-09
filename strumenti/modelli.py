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

def altezza(verticale): return 1920 if verticale else 1350

def firma(img, d, H, piede=140):
    draw_logo(img, W/2, H-piede, 96, TERRA)

def foto(percorso, uscita, titolo=None, occhiello=None, verticale=False, finestra=False):
    H = altezza(verticale)
    img, d = base(H)
    alto = 210 if verticale else 84          # TikTok copre il bordo alto
    sotto = 330 if titolo else 215
    if verticale: sotto += 170               # e quello basso
    box_w, box_h = W-168, H-alto-sotto
    if finestra:                             # per i video: lascia il riquadro vuoto
        pw, ph, x, y = box_w, box_h, 84, alto
    else:
        im = ImageOps.exif_transpose(Image.open(percorso)).convert("RGB")
        r = im.width/im.height
        # si ritaglia al massimo il 20%; oltre, la foto tiene le sue proporzioni
        rb = min(max(box_w/box_h, r*0.8), r*1.25)
        pw, ph = (box_w, round(box_w/rb)) if rb >= box_w/box_h else (round(box_h*rb), box_h)
        x, y = (W-pw)//2, alto + (box_h-ph)//2
        img.paste(ImageOps.fit(im, (pw, ph), Image.LANCZOS, centering=(0.5, 0.45)), (x, y))
        d.rectangle([x-1, y-1, x+pw, y+ph], outline=LINEA_SCURA, width=1)
    base_y = alto+box_h
    if titolo:
        if occhiello: sp_text(d, (W/2, base_y+30), occhiello.upper(), f(SANS,19), TERRA, 8, center=True)
        dim = 56
        while d.textlength(titolo, font=f(SERIF_IT,dim,400)) > W-2*M and dim > 30: dim -= 2
        d.text((W/2, base_y+72), titolo, font=f(SERIF_IT,dim,400), fill=TERRA_SCURO, anchor="ma")
        draw_logo(img, W/2, base_y+210, 80, TERRA)
    else:
        draw_logo(img, W/2, base_y+80, 84, TERRA)
        sp_text(d, (W/2, base_y+148), LUOGO, f(SANS,17), TERRA, 8, center=True)
    if uscita: img.save(uscita, quality=93)
    return img, (x, y, pw, ph)

def video(percorso, uscita, titolo=None, occhiello=None):
    fondo, (x, y, w, h) = foto(None, None, titolo, occhiello, verticale=True, finestra=True)
    w -= w % 2; h -= h % 2
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "fondo.png"); fondo.save(p)
        filtro = (f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease[v];"
                  f"[0:v][v]overlay={x}+({w}-w)/2:{y}+({h}-h)/2:shortest=1,format=yuv420p[o]")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-i",p,"-i",percorso,
                        "-filter_complex",filtro,"-map","[o]","-map","1:a?","-r","30",
                        "-c:v","libx264","-crf","21","-c:a","aac","-movflags","+faststart",uscita], check=True)

def testata(img, d, dati, verticale):
    y = 230 if verticale else 124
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
    limite = H - (400 if verticale else 235)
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
        # il nome di una sezione non resta solo in fondo alla pagina
        serve = b[1] + (blocchi[i+1][1] if b[2] and i+1 < len(blocchi) else 0)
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
        basso = H - (270 if verticale else 150)
        firma(img, d, H, H-basso)
        if dati.get("piede") and n == len(gruppi):
            d.text((W/2, basso-92), dati["piede"], font=f(SERIF_IT,24,400), fill=TERRA, anchor="ma")
        p = os.path.join(cartella, f"{n:02d}.jpg"); img.save(p, quality=93); uscite.append(p)
    return uscite

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("tipo", choices=["foto","video","testo","menu"])
    a.add_argument("entrata"); a.add_argument("uscita"); a.add_argument("--titolo"); a.add_argument("--occhiello")
    a.add_argument("--verticale", action="store_true"); o = a.parse_args()
    if o.tipo == "foto": foto(o.entrata, o.uscita, o.titolo, o.occhiello, o.verticale)
    elif o.tipo == "video": video(o.entrata, o.uscita, o.titolo, o.occhiello)
    else: print("\n".join(pagine(json.load(open(o.entrata)), o.tipo, o.uscita, o.verticale)))
