#!/usr/bin/env python3
"""Controllo qualita' automatico dell'Ufficio Creator: misura il lavoro di ogni reparto
con criteri numerici e dice VERDE / GIALLO / ROSSO. Il Direttore lo lancia a ogni
decisione (D1-D4) e prima della revisione finale: un ROSSO rimanda il lavoro al reparto.

Uso:
  python controllo_qualita.py video/VIDEO-2026-001_slug            # tutti i reparti
  python controllo_qualita.py video/VIDEO-2026-001_slug --reparto audio copertine
  python controllo_qualita.py --file 06_grafica/thumb_A.jpg        # un solo file

Scrive anche `controllo-qualita.md` nella cartella del video. Esce con codice 1 se c'e'
almeno un ROSSO, cosi' si puo' usare in uno script.

Criteri (fonti: Guida di YouTube, standard di loudness per lo streaming, linee guida
sottotitoli professionali). Le soglie sono in SOGLIE, qui sotto: cambiale li' se la
Bibbia del brand decide altro.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SOGLIE = {
    "lufs": (-14.0, 1.0, 2.0),          # obiettivo, tolleranza verde, tolleranza gialla
    "true_peak_max": -1.0,              # dBTP
    "lra_max": 11.0,                    # LU, parlato
    "silenzio_iniziale_s": 0.6,         # nessuna pausa piu' lunga nei primi 30 s
    "nero_max_s": 0.5,                  # frame neri in mezzo al video
    "luce_media": (70, 170),            # luminanza media 0-255
    "bruciato_max": 0.03,               # quota di pixel >= 250
    "chiuso_max": 0.05,                 # quota di pixel <= 6
    "saturazione_max": 0.62,            # media HSV, oltre sembra "colorato" e finto
    "srt_caratteri_riga": 42, "srt_righe": 2, "srt_cps": 20, "srt_durata": (0.8, 7.0),
    "thumb_min_w": 1280, "thumb_consigliata_w": 1920, "thumb_mb_max": 50, "thumb_mb_compat": 2,
    "thumb_contrasto_168": 0.19,        # contrasto RMS a 168 px (barra laterale)
    "thumb_varianti_diff": 12.0,        # differenza media tra varianti (0-255)
    "titolo_verde": 60, "titolo_giallo": 70, "titolo_max": 100,
    "tag_max": 500, "capitoli_min": 3, "capitolo_min_s": 10,
    "short_max_s": 180, "short_ideale_s": 60,
}

VERDE, GIALLO, ROSSO = "VERDE", "GIALLO", "ROSSO"
risultati = []


def esito(reparto, controllo, stato, valore, soglia, consiglio=""):
    risultati.append(dict(reparto=reparto, controllo=controllo, stato=stato, valore=valore, soglia=soglia, consiglio=consiglio))


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True).stderr


def sonda(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], capture_output=True, text=True)
    return json.loads(out.stdout or "{}")


def video_info(p):
    d = sonda(p)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(d.get("format", {}).get("duration", 0) or 0)
    fps = 0
    if v and v.get("avg_frame_rate", "0/0") != "0/0":
        n, m = v["avg_frame_rate"].split("/"); fps = float(n) / float(m or 1)
    return dict(w=v and v["width"], h=v and v["height"], fps=fps, dur=dur, audio=a is not None, video=v is not None)


# ---------- audio ----------
def controlla_audio(p, reparto="Audio"):
    err = ff(["-i", str(p), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    m_i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err); m_tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err); m_lra = re.findall(r"LRA:\s+([\d.]+) LU", err)
    if not m_i:
        esito(reparto, f"Loudness {p.name}", ROSSO, "nessun audio", "-14 LUFS"); return
    i, tp, lra = float(m_i[-1]), float(m_tp[-1]) if m_tp else 0.0, float(m_lra[-1]) if m_lra else 0.0
    t, tv, tg = SOGLIE["lufs"]
    stato = VERDE if abs(i - t) <= tv else GIALLO if abs(i - t) <= tg else ROSSO
    esito(reparto, f"Loudness integrata · {p.name}", stato, f"{i:.1f} LUFS", f"{t} ± {tv}", "Rilancia audio_master.py" if stato != VERDE else "")
    stato = VERDE if tp <= SOGLIE["true_peak_max"] else GIALLO if tp <= -0.3 else ROSSO
    esito(reparto, f"Picco reale · {p.name}", stato, f"{tp:.1f} dBTP", f"<= {SOGLIE['true_peak_max']}", "Abbassa il limiter (audio_master.py)" if stato != VERDE else "")
    stato = VERDE if lra <= SOGLIE["lra_max"] else GIALLO if lra <= 15 else ROSSO
    esito(reparto, f"Dinamica (LRA) · {p.name}", stato, f"{lra:.1f} LU", f"<= {SOGLIE['lra_max']}", "Voce troppo irregolare: livella di piu'" if stato != VERDE else "")


# ---------- montaggio ----------
def controlla_montaggio(p, reparto="Montaggio"):
    info = video_info(p)
    if not info["video"]:
        esito(reparto, f"File video · {p.name}", ROSSO, "non leggibile", "mp4/mov"); return info
    stato = VERDE if info["h"] >= 1080 else GIALLO if info["h"] >= 720 else ROSSO
    esito(reparto, f"Risoluzione · {p.name}", stato, f"{info['w']}x{info['h']}", ">= 1920x1080")
    esito(reparto, f"Audio presente · {p.name}", VERDE if info["audio"] else ROSSO, "si" if info["audio"] else "no", "si")
    err = ff(["-t", "30", "-i", str(p), "-vn", "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"])
    pause = [float(x) for x in re.findall(r"silence_duration:\s*([\d.]+)", err)]
    lunga = max(pause or [0])
    stato = VERDE if lunga <= SOGLIE["silenzio_iniziale_s"] else GIALLO if lunga <= 1.0 else ROSSO
    esito(reparto, f"Pause nei primi 30 s · {p.name}", stato, f"pausa max {lunga:.2f} s", f"<= {SOGLIE['silenzio_iniziale_s']} s", "Taglia le pause dell'hook" if stato != VERDE else "")
    err = ff(["-i", str(p), "-an", "-vf", "blackdetect=d=0.2:pix_th=0.08", "-f", "null", "-"])
    neri = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    in_mezzo = [(a, b) for a, b in neri if a > 1.0 and b < info["dur"] - 2.0 and b - a > SOGLIE["nero_max_s"]]
    esito(reparto, f"Frame neri in mezzo · {p.name}", ROSSO if in_mezzo else VERDE, f"{len(in_mezzo)} buchi" + (f" (primo a {in_mezzo[0][0]:.1f} s)" if in_mezzo else ""), "0", "Un buco nero nella timeline: controlla i tagli" if in_mezzo else "")
    return info


# ---------- colore ----------
def frame_campione(p, n=12):
    from PIL import Image
    import io
    info = video_info(p); out = []
    for k in range(n):
        t = info["dur"] * (k + .5) / n
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=320:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        if r.stdout:
            out.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    return out


def controlla_colore(p, reparto="Colore"):
    try:
        import numpy as np
    except ImportError:
        esito(reparto, "Analisi colore", GIALLO, "numpy mancante", "", "pip install numpy"); return
    frames = frame_campione(p)
    if not frames:
        esito(reparto, f"Frame · {p.name}", ROSSO, "nessuno", ""); return
    Y, bru, chi, sat, medie = [], [], [], [], []
    for f in frames:
        a = np.asarray(f).astype(float)
        y = .2126 * a[..., 0] + .7152 * a[..., 1] + .0722 * a[..., 2]
        Y.append(y.mean()); bru.append((y >= 250).mean()); chi.append((y <= 6).mean())
        hsv = np.asarray(f.convert("HSV")).astype(float); sat.append(hsv[..., 1].mean() / 255)
        medie.append(a.reshape(-1, 3).mean(0))
    lo, hi = SOGLIE["luce_media"]; ym = float(np.mean(Y))
    esito(reparto, f"Luminosita' media · {p.name}", VERDE if lo <= ym <= hi else GIALLO if lo - 15 <= ym <= hi + 15 else ROSSO, f"{ym:.0f}/255", f"{lo}-{hi}", "Troppo scuro" if ym < lo else "Troppo chiaro" if ym > hi else "")
    b = float(np.max(bru)); esito(reparto, f"Alte luci bruciate · {p.name}", VERDE if b <= SOGLIE["bruciato_max"] else GIALLO if b <= .08 else ROSSO, f"{b * 100:.1f}% nel frame peggiore", f"<= {SOGLIE['bruciato_max'] * 100:.0f}%", "Recupera le alte luci" if b > SOGLIE["bruciato_max"] else "")
    c = float(np.max(chi)); esito(reparto, f"Ombre chiuse · {p.name}", VERDE if c <= SOGLIE["chiuso_max"] else GIALLO if c <= .12 else ROSSO, f"{c * 100:.1f}% nel frame peggiore", f"<= {SOGLIE['chiuso_max'] * 100:.0f}%", "Apri le ombre" if c > SOGLIE["chiuso_max"] else "")
    s = float(np.mean(sat)); esito(reparto, f"Saturazione media · {p.name}", VERDE if s <= SOGLIE["saturazione_max"] else GIALLO if s <= .72 else ROSSO, f"{s:.2f}", f"<= {SOGLIE['saturazione_max']}", "Colori troppo carichi: deve sembrare naturale" if s > SOGLIE["saturazione_max"] else "")
    salto = float(np.max(np.abs(np.diff(np.array(Y))))) if len(Y) > 1 else 0
    esito(reparto, f"Coerenza tra le scene · {p.name}", VERDE if salto <= 45 else GIALLO if salto <= 70 else ROSSO, f"salto max {salto:.0f}", "<= 45", "Le clip non si somigliano: uniforma luce e colore" if salto > 45 else "")


# ---------- sottotitoli ----------
def tc(s):
    h, m, r = s.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(r)


def controlla_srt(p, reparto="Montaggio"):
    blocchi = re.split(r"\n\s*\n", p.read_text(encoding="utf-8", errors="ignore").strip())
    lunghe = troppe = veloci = durate = sovrap = 0; fine_prec = 0
    for b in blocchi:
        r = b.strip().splitlines()
        if len(r) < 3 or "-->" not in r[1]:
            continue
        a, z = [tc(x.strip()) for x in r[1].split("-->")]
        testo = r[2:]
        lunghe += any(len(t) > SOGLIE["srt_caratteri_riga"] for t in testo)
        troppe += len(testo) > SOGLIE["srt_righe"]
        d = max(z - a, .01); veloci += len("".join(testo)) / d > SOGLIE["srt_cps"]
        durate += not (SOGLIE["srt_durata"][0] <= d <= SOGLIE["srt_durata"][1])
        sovrap += a < fine_prec - .01; fine_prec = z
    n = len(blocchi); tot = lunghe + troppe + veloci + durate + sovrap
    stato = VERDE if tot == 0 else GIALLO if tot <= max(2, n * .05) else ROSSO
    esito(reparto, f"Sottotitoli · {p.name}", stato, f"{n} blocchi, {lunghe} righe lunghe, {veloci} troppo veloci, {durate} durate fuori, {sovrap} sovrapposti",
          f"<= {SOGLIE['srt_caratteri_riga']} car/riga, <= {SOGLIE['srt_cps']} car/s", "Spezza le righe e allunga i blocchi veloci" if tot else "")


# ---------- copertine ----------
def controlla_copertine(files, reparto="Copertine"):
    from PIL import Image, ImageOps
    import numpy as np
    piccole = []
    for p in files:
        im = Image.open(p); w, h = im.size; mb = p.stat().st_size / 1e6
        ok_ratio = abs(w / h - 16 / 9) < .01
        stato = ROSSO if not ok_ratio or w < SOGLIE["thumb_min_w"] else GIALLO if w < SOGLIE["thumb_consigliata_w"] else VERDE
        esito(reparto, f"Formato · {p.name}", stato, f"{w}x{h}", "16:9, consigliato 1920x1080 o 3840x2160", "Esporta piu' grande (YouTube accetta fino a 4K)" if stato == GIALLO else "")
        stato = VERDE if mb <= SOGLIE["thumb_mb_compat"] else GIALLO if mb <= SOGLIE["thumb_mb_max"] else ROSSO
        esito(reparto, f"Peso · {p.name}", stato, f"{mb:.2f} MB", f"<= {SOGLIE['thumb_mb_compat']} MB (massimo YouTube {SOGLIE['thumb_mb_max']} MB)")
        mini = ImageOps.grayscale(im.convert("RGB")).resize((168, 94), Image.LANCZOS)
        a = np.asarray(mini).astype(float) / 255; rms = float(a.std())
        stato = VERDE if rms >= SOGLIE["thumb_contrasto_168"] else GIALLO if rms >= .14 else ROSSO
        esito(reparto, f"Leggibilita' a 168 px · {p.name}", stato, f"contrasto {rms:.2f}", f">= {SOGLIE['thumb_contrasto_168']}", "Da telefono si confonde: piu' contrasto tra soggetto, testo e sfondo" if stato != VERDE else "")
        piccole.append(np.asarray(im.convert("RGB").resize((160, 90))).astype(float))
    if len(files) >= 2:
        diffs = [np.abs(piccole[i] - piccole[j]).mean() for i in range(len(piccole)) for j in range(i + 1, len(piccole))]
        dmin = float(min(diffs))
        esito(reparto, "Varianti davvero diverse", VERDE if dmin >= SOGLIE["thumb_varianti_diff"] else GIALLO, f"differenza minima {dmin:.0f}", f">= {SOGLIE['thumb_varianti_diff']:.0f}", "Due varianti quasi uguali: per Test & Compare servono idee diverse" if dmin < SOGLIE["thumb_varianti_diff"] else "")
    else:
        esito(reparto, "Numero di varianti", GIALLO, f"{len(files)}", ">= 2 (fino a 3 per Test & Compare)")


# ---------- pacchetto ----------
def sezione(md, titolo):
    m = re.search(rf"^##\s*{titolo}.*?$(.*?)(?=^##\s|\Z)", md, re.S | re.M | re.I)
    return m.group(1).strip() if m else ""


def controlla_pacchetto(p, durata=None, reparto="Titoli e SEO"):
    md = p.read_text(encoding="utf-8", errors="ignore")
    titoli = [re.split(r"\s*(?:→|->|\s\|\s)", re.sub(r"^\d+\.\s*", "", r))[0].strip(" *_\"«»") for r in sezione(md, "Titoli").splitlines() if re.match(r"^\d+\.\s*\S", r.strip())]
    if not titoli:
        esito(reparto, "Titoli", ROSSO, "nessuno", "da 1 a 3"); return
    for t in titoli:
        n = len(t)
        stato = VERDE if n <= SOGLIE["titolo_verde"] else GIALLO if n <= SOGLIE["titolo_giallo"] else ROSSO
        esito(reparto, f"Lunghezza titolo «{t[:40]}{'…' if n > 40 else ''}»", stato, f"{n} caratteri", f"<= {SOGLIE['titolo_verde']} (da telefono si taglia)", "Accorcia: la parola forte deve stare nei primi 40 caratteri" if stato != VERDE else "")
    if len({t.lower() for t in titoli}) < len(titoli):
        esito(reparto, "Titoli diversi tra loro", ROSSO, "doppioni", "tutti diversi")
    princ = re.search(r"Principale:\s*([^·,;|\n]+)", md, re.I)
    kw = princ.group(1).strip(" *_`\"'").lower() if princ else ""
    desc = sezione(md, "Descrizione")
    prime = " ".join(desc.splitlines()[:2]).lower()
    if kw:
        parole = [w for w in re.findall(r"\w+", kw) if len(w) >= 4] or [kw]
        def copre(testo):
            testo = testo.lower()
            return kw in testo or sum(w[:-1] in testo for w in parole) / len(parole) >= 0.75
        ok_desc = copre(prime); ok_tit = any(copre(t) for t in titoli)
        esito(reparto, "Parola chiave nelle prime 2 righe", VERDE if ok_desc else GIALLO, "si" if ok_desc else "no", f"«{kw}»", "" if ok_desc else "Mettila nella prima frase della descrizione")
        esito(reparto, "Parola chiave nel titolo", VERDE if ok_tit else GIALLO, "si" if ok_tit else "no", f"«{kw}»", "" if ok_tit else "Almeno un titolo deve contenere le parole della ricerca")
    else:
        esito(reparto, "Parola chiave principale", GIALLO, "non indicata", "Principale: ...")
    caps = sezione(md, "Capitoli")
    tempi = [tc(("0:" if x.count(":") == 1 else "") + x) for x in re.findall(r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)", caps, re.M)]
    if tempi:
        problemi = []
        if tempi[0] != 0: problemi.append("non parte da 00:00")
        if len(tempi) < SOGLIE["capitoli_min"]: problemi.append(f"meno di {SOGLIE['capitoli_min']}")
        if any(b - a < SOGLIE["capitolo_min_s"] for a, b in zip(tempi, tempi[1:])): problemi.append(f"un capitolo sotto {SOGLIE['capitolo_min_s']} s")
        if any(b <= a for a, b in zip(tempi, tempi[1:])): problemi.append("non in ordine")
        if durata and tempi[-1] > durata - SOGLIE["capitolo_min_s"]: problemi.append("l'ultimo supera la durata")
        esito(reparto, "Capitoli validi per YouTube", ROSSO if problemi else VERDE, ", ".join(problemi) or f"{len(tempi)} capitoli", "00:00, >= 3, >= 10 s l'uno", "YouTube non li mostra se non rispettano le regole" if problemi else "")
    tag = sezione(md, "Tag") or sezione(md, "Parole chiave")
    voci = [v.strip(" -*_`\"'") for v in re.split(r"[,·;\n]", re.sub(r"(?i)(principale|secondarie|tag)\s*:", ",", tag))]
    voci = [v for v in voci if v]
    lunghezza_tag = sum(len(v) + (2 if " " in v else 0) for v in voci) + max(len(voci) - 1, 0)
    if not voci:
        esito(reparto, "Tag / parole chiave", GIALLO, "nessuno", "sezione «## Tag» o «## Parole chiave»"); return
    esito(reparto, "Lunghezza tag", VERDE if lunghezza_tag <= SOGLIE["tag_max"] else ROSSO, f"{lunghezza_tag} caratteri", f"<= {SOGLIE['tag_max']}")


# ---------- short ----------
def controlla_short(p, reparto="Short"):
    info = video_info(p)
    vert = info["w"] and info["h"] > info["w"]
    esito(reparto, f"Verticale 9:16 · {p.name}", VERDE if vert and abs(info["w"] / info["h"] - 9 / 16) < .01 and info["h"] >= 1920 else GIALLO if vert else ROSSO, f"{info['w']}x{info['h']}", "1080x1920")
    d = info["dur"]
    esito(reparto, f"Durata · {p.name}", VERDE if d <= SOGLIE["short_ideale_s"] else GIALLO if d <= SOGLIE["short_max_s"] else ROSSO, f"{d:.1f} s", f"<= {SOGLIE['short_ideale_s']} s ideale, {SOGLIE['short_max_s']} s massimo")
    if info["audio"]:
        controlla_audio(p, reparto)


# ---------- documenti e copyright ----------
def controlla_documenti(cartella):
    for md in sorted(cartella.rglob("*.md")):
        t = md.read_text(encoding="utf-8", errors="ignore")
        vuoti = len(re.findall(r"\(da compilare\)|\(data\)|VIDEO-AAAA-NNN", t))
        if vuoti:
            esito("Direttore", f"Documento incompleto · {md.relative_to(cartella)}", GIALLO, f"{vuoti} campi vuoti", "0")
    rep = cartella / "08_legale" / "report-copyright.md"
    if rep.exists():
        t = rep.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"Esito[^:\n]*:\s*\**\s*(VERDE|GIALLO|ROSSO)", t, re.I)
        stato = m.group(1).upper() if m else GIALLO
        esito("Copyright", "Esito del report", stato, stato if m else "non indicato", "VERDE", "Sostituisci il materiale indicato nel report" if stato != VERDE else "")


def cerca(cartella, *pattern):
    out = []
    for pat in pattern:
        out += sorted(cartella.glob(pat))
    return [p for p in dict.fromkeys(out) if p.is_file()]


def principale(cartella):
    """Il video da controllare: il finale se c'e', altrimenti l'anteprima piu' recente."""
    c = cerca(cartella, "03_montaggio/*finale*.mp4", "03_montaggio/*master*.mp4", "03_montaggio/*anteprima*.mp4", "03_montaggio/*.mp4", "03_montaggio/*.mov")
    return max(c, key=lambda p: p.stat().st_mtime) if c else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cartella", nargs="?", type=Path)
    ap.add_argument("--reparto", nargs="*", choices=["montaggio", "colore", "audio", "sottotitoli", "copertine", "pacchetto", "short", "documenti"])
    ap.add_argument("--file", type=Path, nargs="*", help="controlla solo questi file (tipo dedotto dall'estensione)")
    a = ap.parse_args()
    if a.file:
        img = [p for p in a.file if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        if img: controlla_copertine(img)
        for p in a.file:
            s = p.suffix.lower()
            if s in (".wav", ".m4a", ".mp3", ".aac"): controlla_audio(p)
            elif s == ".srt": controlla_srt(p)
            elif s == ".md": controlla_pacchetto(p)
            elif s in (".mp4", ".mov"):
                i = video_info(p)
                (controlla_short(p) if i["h"] and i["w"] and i["h"] > i["w"] else (controlla_montaggio(p), controlla_colore(p), controlla_audio(p, "Audio")))
    else:
        if not a.cartella or not a.cartella.is_dir():
            sys.exit("Indica la cartella del video oppure --file")
        c = a.cartella; rep = set(a.reparto or ["montaggio", "colore", "audio", "sottotitoli", "copertine", "pacchetto", "short", "documenti"])
        vid = principale(c); dur = None
        if vid and "montaggio" in rep: dur = controlla_montaggio(vid)["dur"]
        if vid and "colore" in rep: controlla_colore(vid)
        if "audio" in rep:
            for w in cerca(c, "05_audio/*.wav")[:3]: controlla_audio(w)
            if vid: controlla_audio(vid, "Audio")
        if "sottotitoli" in rep:
            for s in cerca(c, "03_montaggio/*.srt"): controlla_srt(s)
        if "copertine" in rep:
            # se ci sono le 3 scelte per Test & Compare (thumb_A/B/C) si controllano quelle
            th = cerca(c, "06_grafica/thumb_[ABC].jpg", "06_grafica/thumb_[ABC].png") or cerca(c, "06_grafica/thumb*.jpg", "06_grafica/thumb*.png", "06_grafica/copertina*.jpg")
            if th: controlla_copertine(th[:6])
            else: esito("Copertine", "Copertine presenti", ROSSO, "nessuna", ">= 2 varianti")
        if "pacchetto" in rep and (c / "07_pacchetto" / "pacchetto.md").exists():
            controlla_pacchetto(c / "07_pacchetto" / "pacchetto.md", dur)
        if "short" in rep:
            for s in cerca(c, "09_distribuzione/*.mp4"): controlla_short(s)
        if "documenti" in rep: controlla_documenti(c)

    icona = {VERDE: "🟢", GIALLO: "🟡", ROSSO: "🔴"}
    rossi = [r for r in risultati if r["stato"] == ROSSO]; gialli = [r for r in risultati if r["stato"] == GIALLO]
    verdetto = "DA RIFARE" if rossi else "PASSA CON NOTE" if gialli else "PASSA"
    righe = [f"# Controllo qualita'\n", f"**Verdetto: {verdetto}** · {len(risultati) - len(rossi) - len(gialli)} verdi, {len(gialli)} gialli, {len(rossi)} rossi\n",
             "| Reparto | Controllo | Esito | Misura | Obiettivo | Cosa fare |", "| --- | --- | --- | --- | --- | --- |"]
    for r in risultati:
        righe.append(f"| {r['reparto']} | {r['controllo']} | {icona[r['stato']]} {r['stato']} | {r['valore']} | {r['soglia']} | {r['consiglio']} |")
    if rossi:
        righe.append("\n## Da rimandare ai reparti")
        for rep_ in dict.fromkeys(r["reparto"] for r in rossi):
            righe.append(f"- **{rep_}**: " + "; ".join(f"{r['controllo']} ({r['valore']})" + (f": {r['consiglio']}" if r["consiglio"] else "") for r in rossi if r["reparto"] == rep_))
    testo = "\n".join(righe)
    print(testo)
    if a.cartella and a.cartella.is_dir():
        (a.cartella / "controllo-qualita.md").write_text(testo + "\n", encoding="utf-8")
    sys.exit(1 if rossi else 0)


if __name__ == "__main__":
    main()
