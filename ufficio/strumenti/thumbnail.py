#!/usr/bin/env python3
"""Copertine YouTube 1280x720 professionali, gratis, da un frame del video.

Tre comandi:

  ritocco   rifinisce un'immagine fatta con Gemini (metodo del canale): formato 1280x720,
            split freddo/caldo per il prima/dopo, vignettatura, 1-2 parole grandi
            bianche o gialle con contorno nero, e tutte le varianti per Test & Compare.
  crea      compone una thumbnail da un frame, con testo grande, parola evidenziata,
            sfondo migliorato e lato del testo scurito.
  confronta mette 2-3 thumbnail una accanto all'altra come appaiono nel feed
            (grande, mobile, barra laterale) per scegliere quale testare.

Esempi:
  python thumbnail.py crea --sfondo frame_03.png --testo "HO SBAGLIATO TUTTO" \
      --evidenzia 3 --lato sinistra --accento "#FFD400" --uscita 06_grafica/thumb_A.png
  python thumbnail.py crea --sfondo frame_07.png --soggetto io_scontornato.png \
      --testo "50€ VS 5000€" --lato destra --badge "TEST" --uscita 06_grafica/thumb_B.png
  python thumbnail.py confronta 06_grafica/thumb_A.png 06_grafica/thumb_B.png \
      --titoli "Titolo A" "Titolo B" --uscita 06_grafica/confronto.png

  python thumbnail.py ritocco --immagine 06_grafica/gemini/unione.png --split \
      --parole PRIMA DOPO --varianti --uscita 06_grafica/thumb

Regole che lo strumento applica: massimo 4 parole consigliate, testo che occupa
circa un terzo dell'immagine, contrasto forte, una sola parola di colore.
Font: usa --font con un .ttf/.otf (gratuiti consigliati: Anton, Bebas Neue,
Montserrat Black da Google Fonts). Senza --font cerca Arial Black o Impact sul Mac.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

W, H = 1280, 720
FONT_CANDIDATI = [
    "/System/Library/Fonts/Supplemental/Arial Black.ttf", "/Library/Fonts/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/opentype/inter/Inter-Black.otf",
]


def trova_font(percorso):
    if percorso:
        if not Path(percorso).exists():
            sys.exit(f"ERRORE: font non trovato: {percorso}")
        return percorso
    for f in FONT_CANDIDATI:
        if Path(f).exists():
            return f
    sys.exit("ERRORE: nessun font grassetto trovato, passa --font percorso/font.ttf")


def colore(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def sfondo(path, fuoco_x, fuoco_y, vivacita):
    img = Image.open(path).convert("RGB")
    img = ImageOps.fit(img, (W, H), Image.LANCZOS, centering=(fuoco_x, fuoco_y))
    img = ImageEnhance.Contrast(img).enhance(1.0 + 0.15 * vivacita)
    img = ImageEnhance.Color(img).enhance(1.0 + 0.25 * vivacita)
    img = ImageEnhance.Sharpness(img).enhance(1.0 + 0.6 * vivacita)
    return img


def scurisci_lato(img, lato, forza):
    """Sfumatura scura dal lato del testo per staccarlo dallo sfondo."""
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for i in range(W):
        if lato == "sinistra":
            v = max(0, 1 - i / (W * 0.62))
        elif lato == "destra":
            v = max(0, (i - W * 0.38) / (W * 0.62))
        else:
            v = 0
        d.line([(i, 0), (i, H)], fill=int(255 * forza * v ** 1.3))
    if lato == "basso":
        for j in range(H):
            v = max(0, (j - H * 0.45) / (H * 0.55))
            d.line([(0, j), (W, j)], fill=int(255 * forza * v ** 1.2))
    nero = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(nero, img, mask)


def vignetta(img, forza=0.35):
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(160))
    scuro = ImageEnhance.Brightness(img).enhance(1 - forza)
    return Image.composite(img, scuro, mask)


def impagina(testo, font_path, box_w, box_h):
    """Sceglie la dimensione massima del font che fa stare il testo nel riquadro (max 3 righe)."""
    parole = testo.split()
    migliori = None
    for size in range(220, 40, -4):
        font = ImageFont.truetype(font_path, size)
        spazio = font.getlength(" ")
        # prova a distribuire le parole su 1-3 righe
        for n_righe in (1, 2, 3):
            if n_righe > len(parole):
                break
            righe = dividi(parole, n_righe, font)
            larg = max(sum(font.getlength(p) for p in r) + spazio * (len(r) - 1) for r in righe)
            alt = n_righe * size * 1.02
            if larg <= box_w and alt <= box_h:
                migliori = (font, righe, size)
                break
        if migliori:
            return migliori
    font = ImageFont.truetype(font_path, 44)
    return font, [parole], 44


def dividi(parole, n, font):
    if n == 1:
        return [parole]
    best, best_w = None, 1e9
    import itertools
    for tagli in itertools.combinations(range(1, len(parole)), n - 1):
        pezzi, prec = [], 0
        for t in list(tagli) + [len(parole)]:
            pezzi.append(parole[prec:t]); prec = t
        w = max(font.getlength(" ".join(p)) for p in pezzi)
        if w < best_w:
            best, best_w = pezzi, w
    return best


def scrivi(img, testo, font_path, lato, accento, evidenzia, maiuscolo):
    if maiuscolo:
        testo = testo.upper()
    margine = 56
    if lato in ("sinistra", "destra"):
        box_w, box_h = W * 0.52, H * 0.78
        x0 = margine if lato == "sinistra" else W - margine - box_w
        y0 = (H - box_h) / 2
    else:
        box_w, box_h = W - 2 * margine, H * 0.36
        x0, y0 = margine, H - margine - box_h
    font, righe, size = impagina(testo, font_path, box_w, box_h)
    d = ImageDraw.Draw(img)
    alt_tot = len(righe) * size * 1.02
    y = y0 + (box_h - alt_tot) / 2
    indice = 0
    ombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(ombra)
    disegni = []
    for riga in righe:
        larg = font.getlength(" ".join(riga))
        if lato == "sinistra":
            x = x0
        elif lato == "destra":
            x = x0 + box_w - larg
        else:
            x = (W - larg) / 2
        for p in riga:
            indice += 1
            pw = font.getlength(p)
            disegni.append((x, y, p, indice in evidenzia, pw))
            ds.text((x + 6, y + 8), p, font=font, fill=(0, 0, 0, 170))
            x += pw + font.getlength(" ")
        y += size * 1.02
    ombra = ombra.filter(ImageFilter.GaussianBlur(6))
    img.paste(ombra, (0, 0), ombra)
    stroke = max(4, size // 14)
    for x, y, p, ev, pw in disegni:
        if ev:
            pad = size * 0.08
            bb = d.textbbox((x, y), p, font=font)
            d.rounded_rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], radius=int(size * 0.12), fill=accento)
            d.text((x, y), p, font=font, fill=(10, 10, 10))
        else:
            d.text((x, y), p, font=font, fill=(255, 255, 255), stroke_width=stroke, stroke_fill=(0, 0, 0))
    return img


def badge(img, testo, font_path, accento, lato):
    font = ImageFont.truetype(font_path, 46)
    d = ImageDraw.Draw(img)
    tw = font.getlength(testo)
    x = W - tw - 90 if lato != "destra" else 40
    d.rounded_rectangle([x, 34, x + tw + 50, 34 + 76], radius=14, fill=accento)
    d.text((x + 25, 44), testo, font=font, fill=(10, 10, 10))


def soggetto(img, path, lato, altezza):
    s = Image.open(path).convert("RGBA")
    h = int(H * altezza)
    s = s.resize((int(s.width * h / s.height), h), Image.LANCZOS)
    # contorno chiaro attorno al soggetto: stacca dallo sfondo
    alpha = s.split()[3]
    bordo = alpha.filter(ImageFilter.MaxFilter(13))
    alone = Image.new("RGBA", s.size, (255, 255, 255, 0))
    alone.putalpha(bordo.point(lambda v: 230 if v > 20 else 0))
    x = W - s.width + 20 if lato == "sinistra" else -20
    if lato == "basso":
        x = (W - s.width) // 2
    y = H - s.height
    img.paste(alone, (x, y), alone)
    img.paste(s, (x, y), s)
    return img


def _tinta(img, r, g, b):
    """Moltiplica i canali: r,g,b vicini a 1 (es. 0.92, 0.98, 1.08 = piu' freddo)."""
    ch = img.split()
    ch = [c.point(lambda v, k=k: max(0, min(255, int(v * k)))) for c, k in zip(ch, (r, g, b))]
    return Image.merge("RGB", ch)


def split_freddo_caldo(img, forza=1.0, morbidezza=0.18):
    """Meta' sinistra fredda e spenta (prima/abbandonato), meta' destra calda (dopo/sistemato)."""
    f = forza
    freddo = _tinta(ImageEnhance.Color(img).enhance(1 - 0.28 * f), 1 - 0.07 * f, 1 - 0.01 * f, 1 + 0.08 * f)
    freddo = ImageEnhance.Brightness(freddo).enhance(1 - 0.06 * f)
    caldo = _tinta(ImageEnhance.Color(img).enhance(1 + 0.12 * f), 1 + 0.06 * f, 1 + 0.01 * f, 1 - 0.07 * f)
    mask = Image.new("L", (W, H))
    m = int(W * morbidezza / 2)
    px = [0 if x < W / 2 - m else 255 if x > W / 2 + m else int(255 * (x - (W / 2 - m)) / (2 * m)) for x in range(W)]
    mask.putdata(px * H)
    return Image.composite(caldo, freddo, mask)


def parola_grande(img, testo, font_path, pos, colore_testo, altezza=0.2, max_w=0.44):
    """Una parola grande con contorno nero spesso e ombra, nello stile delle miniature del canale."""
    size = int(H * altezza)
    font = ImageFont.truetype(font_path, size)
    while font.getlength(testo) > W * max_w and size > 40:
        size -= 4
        font = ImageFont.truetype(font_path, size)
    larg = font.getlength(testo)
    marg = 48
    x = {"sinistra": marg, "destra": W - marg - larg, "centro": (W - larg) / 2}[pos[0]]
    y = {"alto": marg - size * 0.12, "basso": H - marg - size * 1.08}[pos[1]]
    ombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ombra).text((x + 7, y + 9), testo, font=font, fill=(0, 0, 0, 190), stroke_width=max(6, size // 11), stroke_fill=(0, 0, 0, 190))
    ombra = ombra.filter(ImageFilter.GaussianBlur(7))
    img.paste(ombra, (0, 0), ombra)
    ImageDraw.Draw(img).text((x, y), testo, font=font, fill=colore_testo, stroke_width=max(6, size // 11), stroke_fill=(0, 0, 0))
    return img


def ritocco(a):
    global W, H
    W, H = a.larghezza, round(a.larghezza * 9 / 16)
    font = trova_font(a.font)
    originale = Image.open(a.immagine).convert("RGB")
    if originale.width < W:
        print(f"AVVISO: l'immagine e' larga {originale.width} px, meno di {W}: chiedi a Gemini la versione piu' grande.")
    base = ImageOps.fit(originale, (W, H), Image.LANCZOS, centering=(a.fuoco_x, a.fuoco_y))
    parole = a.parole or []
    gialla = colore(a.giallo)
    def costruisci(split, colore_k, contrasto_k, con_scritte, zoom=1.0, forza=None, vign=None):
        img = base.copy()
        if zoom > 1.0:
            # stringe l'inquadratura sul soggetto: a telefono il viso conta piu' dello sfondo
            cw, ch = round(W / zoom), round(H / zoom)
            x = round((W - cw) * a.fuoco_x); y = round((H - ch) * a.fuoco_y)
            img = img.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS)
        img = ImageEnhance.Contrast(img).enhance(contrasto_k)
        img = ImageEnhance.Color(img).enhance(colore_k)
        img = ImageEnhance.Sharpness(img).enhance(1.3)
        if split:
            img = split_freddo_caldo(img, a.forza_split if forza is None else forza)
        img = vignetta(img, a.vignetta if vign is None else vign)
        if con_scritte and parole:
            if len(parole) == 1:
                img = parola_grande(img, parole[0].upper(), font, (a.lato, a.altezza_testo), (255, 255, 255), 0.24, 0.62)
            else:
                img = parola_grande(img, parole[0].upper(), font, ("sinistra", a.altezza_testo), (255, 255, 255))
                img = parola_grande(img, parole[1].upper(), font, ("destra", a.altezza_testo), gialla)
        return img
    if a.varianti:
        # ogni variante cambia DAVVERO qualcosa (colore, taglio, scritte): varianti quasi uguali sprecano il test
        piano = [("scritte", a.split, 1.08, 1.06, True, {}),
                 ("senza-scritte", a.split, 1.08, 1.06, False, {}),
                 ("vivace", a.split, 1.35, 1.18, True, {"forza": a.forza_split * 1.4, "vign": a.vignetta + 0.12}),
                 ("naturale", a.split, 0.92, 0.97, True, {"forza": a.forza_split * 0.45, "vign": a.vignetta * 0.5}),
                 ("vicina", a.split, 1.12, 1.08, True, {"zoom": 1.22})]
        if a.split:
            piano.append(("senza-split", False, 1.08, 1.06, True, {}))
    else:
        piano = [("", a.split, 1.08, 1.06, True, {})]
    a.uscita.parent.mkdir(parents=True, exist_ok=True)
    for nome, split, ck, kk, sc, extra in piano:
        out = a.uscita.with_name(a.uscita.stem + (f"_{nome}" if nome else "") + ".jpg")
        img = costruisci(split, ck, kk, sc, **extra)
        q = 92
        img.save(out, quality=q, optimize=True)
        while out.stat().st_size > 1_900_000 and q > 60:
            q -= 8
            img.save(out, quality=q, optimize=True)
        print(f"Copertina: {out} ({out.stat().st_size // 1024} KB)")
    if len(parole) > 2:
        print("AVVISO: piu' di 2 parole. Nel metodo del canale ne bastano una o due.")


def crea(a):
    font = trova_font(a.font)
    acc = colore(a.accento)
    img = sfondo(a.sfondo, a.fuoco_x, a.fuoco_y, a.vivacita)
    img = vignetta(img, 0.3)
    img = scurisci_lato(img, a.lato, a.scurisci)
    if a.soggetto:
        img = soggetto(img, a.soggetto, a.lato, a.altezza_soggetto)
    img = scrivi(img, a.testo, font, a.lato, acc, set(a.evidenzia or []), not a.no_maiuscolo)
    if a.badge:
        badge(img, a.badge.upper(), font, acc, a.lato)
    a.uscita.parent.mkdir(parents=True, exist_ok=True)
    img.save(a.uscita, optimize=True)
    kb = a.uscita.stat().st_size // 1024
    parole = len(a.testo.split())
    print(f"Thumbnail: {a.uscita} ({kb} KB)")
    if parole > 4:
        print(f"AVVISO: {parole} parole. Sopra le 4 la copertina si legge male da telefono.")
    if kb > 2000:
        print("AVVISO: oltre 2 MB, YouTube la rifiuta. Salvala come .jpg")


def confronta(a):
    if len(a.immagini) < 2:
        sys.exit("ERRORE: servono almeno 2 immagini")
    font_path = trova_font(a.font)
    titoli = a.titoli or [p.stem for p in a.immagini]
    tf = ImageFont.truetype(font_path, 22)
    sf = ImageFont.truetype(font_path, 18)
    col_w, pad = 420, 30
    tot_w = pad + len(a.immagini) * (col_w + pad)
    tot_h = 56 + int(col_w * 9 / 16) + 100 + 138 + 24
    for tema, sf_col, txt in (("scuro", (15, 15, 15), (241, 241, 241)), ("chiaro", (255, 255, 255), (15, 15, 15))):
        tela = Image.new("RGB", (tot_w, tot_h), sf_col)
        d = ImageDraw.Draw(tela)
        d.text((pad, 14), f"Confronto copertine · tema {tema}", font=tf, fill=txt)
        for i, p in enumerate(a.immagini):
            x = pad + i * (col_w + pad)
            img = Image.open(p).convert("RGB")
            grande = img.resize((col_w, int(col_w * 9 / 16)), Image.LANCZOS)
            tela.paste(grande, (x, 56))
            titolo = titoli[i] if i < len(titoli) else ""
            righe, cur = [], ""
            for parola in titolo.split():
                prova = (cur + " " + parola).strip()
                if tf.getlength(prova) <= col_w:
                    cur = prova
                else:
                    righe.append(cur); cur = parola
            righe.append(cur)
            if len(righe) > 2:  # come nel feed: due righe e puntini
                righe = [righe[0], righe[1]]
                while tf.getlength(righe[1] + "...") > col_w:
                    righe[1] = righe[1][:-1]
                righe[1] += "..."
            for r_i, r in enumerate(righe):
                d.text((x, 56 + grande.height + 10 + r_i * 28), r, font=tf, fill=txt)
            y_mini = 56 + grande.height + 70
            d.text((x, y_mini), "Feed da telefono e barra laterale:", font=sf, fill=(140, 140, 140))
            mob = img.resize((246, 138), Image.LANCZOS)
            lat = img.resize((168, 94), Image.LANCZOS)
            tela.paste(mob, (x, y_mini + 30))
            tela.paste(lat, (x + 246 + 6, y_mini + 30))
        out = a.uscita.with_name(f"{a.uscita.stem}_{tema}{a.uscita.suffix or '.png'}")
        out.parent.mkdir(parents=True, exist_ok=True)
        tela.save(out)
        print(f"Confronto: {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("crea")
    c.add_argument("--sfondo", type=Path, required=True)
    c.add_argument("--testo", required=True)
    c.add_argument("--evidenzia", type=int, nargs="*", help="numero delle parole da evidenziare col colore accento (da 1)")
    c.add_argument("--lato", choices=["sinistra", "destra", "basso"], default="sinistra", help="dove va il testo")
    c.add_argument("--accento", default="#FFD400")
    c.add_argument("--badge")
    c.add_argument("--soggetto", type=Path, help="PNG scontornato (sfondo trasparente) da mettere in primo piano")
    c.add_argument("--altezza-soggetto", type=float, default=0.95)
    c.add_argument("--fuoco-x", type=float, default=0.5, help="0 = tieni il lato sinistro del frame, 1 = il destro")
    c.add_argument("--fuoco-y", type=float, default=0.4)
    c.add_argument("--vivacita", type=float, default=1.0)
    c.add_argument("--scurisci", type=float, default=0.65)
    c.add_argument("--font")
    c.add_argument("--no-maiuscolo", action="store_true")
    c.add_argument("--uscita", type=Path, default=Path("thumbnail.png"))
    r = sub.add_parser("ritocco", help="rifinisce un'immagine di Gemini e crea le varianti")
    r.add_argument("--immagine", type=Path, required=True, help="immagine finale unita da Gemini")
    r.add_argument("--parole", nargs="*", help="1 o 2 parole: con 2, la prima va a sinistra in bianco e la seconda a destra in giallo")
    r.add_argument("--split", action="store_true", help="sinistra fredda e spenta, destra calda (prima/dopo)")
    r.add_argument("--forza-split", type=float, default=1.0)
    r.add_argument("--vignetta", type=float, default=0.32)
    r.add_argument("--lato", choices=["sinistra", "destra", "centro"], default="sinistra", help="posizione con una sola parola")
    r.add_argument("--altezza-testo", choices=["alto", "basso"], default="alto")
    r.add_argument("--giallo", default="#FFD400")
    r.add_argument("--fuoco-x", type=float, default=0.5)
    r.add_argument("--fuoco-y", type=float, default=0.45)
    r.add_argument("--varianti", action="store_true", help="crea anche: senza scritte, piu' vivace, naturale, piu' vicina, senza split")
    r.add_argument("--larghezza", type=int, default=1920, help="1920 (consigliato) o 3840 per il 4K; minimo 1280")
    r.add_argument("--font")
    r.add_argument("--uscita", type=Path, default=Path("thumb"))
    k = sub.add_parser("confronta")
    k.add_argument("immagini", type=Path, nargs="+")
    k.add_argument("--titoli", nargs="*")
    k.add_argument("--font")
    k.add_argument("--uscita", type=Path, default=Path("confronto.png"))
    a = ap.parse_args()
    {"crea": crea, "confronta": confronta, "ritocco": ritocco}[a.comando](a)


if __name__ == "__main__":
    main()
