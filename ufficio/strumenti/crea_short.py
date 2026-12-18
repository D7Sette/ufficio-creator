#!/usr/bin/env python3
"""Ritaglia un momento del video lungo in uno Short / Reel / TikTok verticale 1080x1920,
con sottotitoli grandi bruciati nel video (opzionali).

Uso:
  python crea_short.py export_finale.mp4 --da 125.4 --a 171.0 --uscita 09_distribuzione/short_01.mp4
  python crea_short.py girato.mp4 --da 60 --a 95 --centro 0.42 --srt trascrizione.srt --titolo "IL TRUCCO"

--centro  posizione orizzontale del soggetto da 0 (sinistra) a 1 (destra), default 0.5
--srt     sottotitoli del video sorgente: lo strumento prende solo quelli del pezzo e li rimette a tempo
--titolo  scritta fissa in alto per i primi 3 secondi (gancio)
Durata consigliata: 20-45 secondi. Shorts accetta fino a 3 minuti.
"""
import argparse
import re
import subprocess
import tempfile
from pathlib import Path

from _comune import errore, richiedi, sonda

RX = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")


def sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def fmt(t):
    t = max(t, 0)
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def taglia_srt(srt: Path, da: float, a: float, uscita: Path):
    blocchi = re.split(r"\n\s*\n", srt.read_text(encoding="utf-8").strip())
    out, n = [], 0
    for b in blocchi:
        righe = b.strip().splitlines()
        tempi = next((RX.search(r) for r in righe if RX.search(r)), None)
        if not tempi:
            continue
        g = tempi.groups()
        t0, t1 = sec(*g[:4]), sec(*g[4:])
        if t1 <= da or t0 >= a:
            continue
        testo = " ".join(r for r in righe if not RX.search(r) and not r.strip().isdigit())
        n += 1
        out.append(f"{n}\n{fmt(max(t0, da) - da)} --> {fmt(min(t1, a) - da)}\n{testo.upper()}\n")
    uscita.write_text("\n".join(out), encoding="utf-8")
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", type=Path)
    p.add_argument("--da", type=float, required=True)
    p.add_argument("--a", type=float, required=True)
    p.add_argument("--centro", type=float, default=0.5)
    p.add_argument("--srt", type=Path)
    p.add_argument("--titolo")
    p.add_argument("--font", default="Arial Black", help="nome del font installato per sottotitoli e titolo")
    p.add_argument("--uscita", type=Path, default=Path("short.mp4"))
    a = p.parse_args()
    richiedi("ffmpeg")
    if not a.video.exists():
        errore(f"file non trovato: {a.video}")
    info = sonda(a.video)
    if a.a <= a.da:
        errore("--a deve essere dopo --da")
    if a.a - a.da > 180:
        print("AVVISO: oltre 3 minuti non e' piu' uno Short.")

    w, h = info["larghezza"], info["altezza"]
    crop_w = min(w, int(h * 9 / 16) // 2 * 2)
    x = int(max(0, min(w - crop_w, a.centro * w - crop_w / 2)))
    filtri = [f"crop={crop_w}:{h}:{x}:0", "scale=1080:1920:flags=lanczos", "setsar=1"]
    with tempfile.TemporaryDirectory() as tmp:
        if a.srt:
            sub = Path(tmp) / "pezzo.srt"
            n = taglia_srt(a.srt, a.da, a.a, sub)
            stile = (f"FontName={a.font},FontSize=13,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                     "BorderStyle=1,Outline=3,Shadow=0,Alignment=2,MarginV=70")
            percorso = str(sub).replace("\\", "/").replace(":", "\\:")
            filtri.append(f"subtitles='{percorso}':force_style='{stile}'")
            print(f"Sottotitoli nel pezzo: {n}")
        if a.titolo:
            t = a.titolo.replace("'", "’").replace(":", "\\:")
            filtri.append(f"drawtext=text='{t}':font='{a.font}\\:style=Bold':fontsize=120:fontcolor=black:"
                          f"box=1:boxcolor=0xFFD400:boxborderw=28:x=(w-text_w)/2:y=h*0.14:enable='lt(t,3)'")
        a.uscita.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(a.da), "-to", str(a.a), "-i", str(a.video),
               "-vf", ",".join(filtri), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
               "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(a.uscita)]
        out = subprocess.run(cmd, capture_output=True, text=True)
        if out.returncode != 0:
            errore(out.stderr[-1200:])
    print(f"Short creato: {a.uscita} ({a.a - a.da:.1f}s, 1080x1920)")


if __name__ == "__main__":
    main()
