"""Menù in una pagina + pagine di racconto, con una freccia continua in basso.

  python3 serie.py dati.json CARTELLA [--verticale] [--senza-freccia]

dati: {"occhiello":"","titolo":"","sezioni":[{"nome":"","piatti":[{"nome":"","nota":""}]}],
       "prezzo":"","compreso":"",
       "pagine":[{"occhiello":"","titolo":"","testo":["paragrafo", ...]}]}
--senza-freccia: solo la pagina del menù (per Facebook).
"""
import argparse, json, os
from PIL import Image, ImageDraw
from genera import *
import fregi

def foglio(H):
    img = Image.new("RGB", (W, H), CREMA); d = ImageDraw.Draw(img)
    d.rectangle([15, 15, W-16, H-16], outline=LINEA_SCURA, width=1)
    m = fregi.strato((W, H), (34, 34, W-34, H-34), 1.0, 1.0)
    m.paste(0, (0, H//4, W, H))                 # ghirigori solo in alto: in basso passa la freccia
    img.paste(LINEA_SCURA, (0, 0), m)
    return img, d

def freccia_continua(d, H, i, n):
    y = H-62
    x0, x1 = (90 if i == 0 else 0), (W-90 if i == n-1 else W)
    d.line([x0, y, x1, y], fill=TERRA, width=2)
    if i == 0: d.ellipse([x0-5, y-5, x0+5, y+5], fill=TERRA)
    punta = x1 if i == n-1 else W-46
    d.line([punta-16, y-10, punta, y], fill=TERRA, width=3)
    d.line([punta-16, y+10, punta, y], fill=TERRA, width=3)
    if i < n-1: sp_text(d, (W-232, y-34), "CONTINUA", f(SANS, 17), TERRA, 6)

def centrato(d, y, testo, font, colore, passo, larg=W-2*M):
    for r in wrap(d, testo, font, larg):
        d.text((W/2, y), r, font=font, fill=colore, anchor="ma"); y += passo
    return y

def menu(H, dati):
    img, d = foglio(H)
    sp_text(d, (W/2, 92), dati["occhiello"].upper(), f(SANS, 21), TERRA, 9, center=True)
    d.text((W/2, 130), dati["titolo"], font=f(SERIF_IT, 70, 400), fill=TERRA_SCURO, anchor="ma")
    filetto(d, W/2-46, 238, TERRA)
    fn, fp, fi = f(SANS, 18), f(SERIF, 32, 400), f(SERIF_IT, 24, 400)
    righe = []                                  # (testo, font, colore, altezza)
    for s in dati["sezioni"]:
        righe.append((s["nome"].upper(), fn, TERRA, 34))
        for p in s["piatti"]:
            righe += [(r, fp, TERRA_SCURO, 41) for r in wrap(d, p["nome"], fp, W-200)]
            righe += [(r, fi, TERRA, 31) for r in wrap(d, p.get("nota", ""), fi, W-170)]
            righe.append(("", None, None, 5))
        righe.append(("", None, None, 17))
    alto, basso = 262, H-282
    tot = sum(r[3] for r in righe[:-1])
    if tot > basso-alto: raise SystemExit("menù troppo lungo per una pagina: %d su %d" % (tot, basso-alto))
    y = alto + (basso-alto-tot)//2
    for testo, font, colore, alt in righe:
        if font is fn: sp_text(d, (W/2, y), testo, font, colore, 8, center=True)
        elif font: d.text((W/2, y), testo, font=font, fill=colore, anchor="ma")
        y += alt
    d.text((W/2, H-268), dati["prezzo"], font=f(SERIF, 46, 400), fill=TERRA_SCURO, anchor="ma")
    d.text((W/2, H-206), dati["compreso"], font=f(SERIF_IT, 25, 400), fill=TERRA, anchor="ma")
    draw_logo(img, W/2, H-122, 70, TERRA)
    return img, d

def racconto(H, p):
    img, d = foglio(H)
    ft, fb = f(SERIF, 70, 400), f(SANS, 33)
    titolo = wrap(d, p["titolo"], ft, W-2*M)
    corpo = [wrap(d, t, fb, W-2*M) for t in p["testo"]]
    alt = 60 + 86*len(titolo) + 90 + sum(54*len(c)+30 for c in corpo)
    y = (H-110-alt)//2
    sp_text(d, (W/2, y), p["occhiello"].upper(), f(SANS, 21), TERRA, 9, center=True); y += 60
    for r in titolo: d.text((W/2, y), r, font=ft, fill=TERRA_SCURO, anchor="ma"); y += 86
    y += 26; filetto(d, W/2-46, y, TERRA); y += 64
    for t in p["testo"]: y = centrato(d, y, t, fb, TERRA_SCURO, 54) + 30
    draw_logo(img, W/2, H-140, 80, TERRA)
    return img, d

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("dati"); a.add_argument("uscita")
    a.add_argument("--verticale", action="store_true"); a.add_argument("--senza-freccia", action="store_true")
    o = a.parse_args(); H = 1440 if o.verticale else 1350
    dati = json.load(open(o.dati)); os.makedirs(o.uscita, exist_ok=True)
    fogli = [menu(H, dati)] + ([] if o.senza_freccia else [racconto(H, p) for p in dati["pagine"]])
    for i, (img, d) in enumerate(fogli):
        if not o.senza_freccia: freccia_continua(d, H, i, len(fogli))
        img.save(os.path.join(o.uscita, f"{i+1:02d}.jpg"), quality=93)
