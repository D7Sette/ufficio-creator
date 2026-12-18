#!/usr/bin/env python3
"""Crea il LUT del "look" del canale (.cube), da caricare in DaVinci Resolve gratuito.

Il LUT va applicato DOPO la correzione di base (esposizione e bilanciamento del
bianco), su un nodo separato: Color > tasto destro sul nodo > LUTs.
Installazione: Resolve > Project Settings > Color Management > Open LUT Folder,
copia il .cube nella cartella, poi "Update Lists".

Uso:
  python crea_lut.py --preset caldo-cinematico --uscita look_canale.cube
  python crea_lut.py --contrasto 1.15 --saturazione 1.1 --temperatura 0.04 --uscita mio_look.cube
  python crea_lut.py --preset vivace-vlog --anteprima frame.jpg   # salva frame_vivace-vlog.jpg

Parametri (0 = neutro, salvo dove indicato):
  --contrasto   1.0 neutro, 1.1-1.25 piu' deciso, curva a S morbida attorno al grigio medio
  --saturazione 1.0 neutro
  --temperatura positivo = piu' caldo, negativo = piu' freddo (es. 0.03)
  --tinta       positivo = verso magenta, negativo = verso verde
  --ombre-blu   aggiunge freddo nelle ombre (look "teal & orange" se con temperatura > 0)
  --nero        solleva il nero (effetto "film" opaco), es. 0.03
"""
import argparse
from pathlib import Path

PRESET = {
    "naturale":         dict(contrasto=1.05, saturazione=1.03, temperatura=0.0, tinta=0.0, ombre_blu=0.0, nero=0.0),
    "caldo-cinematico": dict(contrasto=1.15, saturazione=0.95, temperatura=0.035, tinta=0.0, ombre_blu=0.04, nero=0.025),
    "freddo-tech":      dict(contrasto=1.12, saturazione=0.92, temperatura=-0.035, tinta=-0.005, ombre_blu=0.02, nero=0.01),
    "vivace-vlog":      dict(contrasto=1.10, saturazione=1.18, temperatura=0.015, tinta=0.0, ombre_blu=0.0, nero=0.0),
    "documentario":     dict(contrasto=1.08, saturazione=0.85, temperatura=0.01, tinta=0.0, ombre_blu=0.015, nero=0.03),
}


def clamp(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def curva_s(x, k):
    # contrasto attorno a 0.45 (grigio medio in gamma video), con spalle morbide
    y = 0.45 + (x - 0.45) * k
    if k > 1:
        y = y * 0.85 + (x * x * (3 - 2 * x)) * 0.15  # ammorbidisce i bordi
    return y


def trasforma(r, g, b, p):
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # saturazione
    r, g, b = (luma + (c - luma) * p["saturazione"] for c in (r, g, b))
    # temperatura e tinta
    r += p["temperatura"]; b -= p["temperatura"]
    g -= p["tinta"]
    # ombre fredde: pesa di piu' dove e' scuro
    peso = (1 - luma) ** 2
    b += p["ombre_blu"] * peso; r -= p["ombre_blu"] * 0.5 * peso
    # contrasto
    r, g, b = (curva_s(c, p["contrasto"]) for c in (r, g, b))
    # nero sollevato
    r, g, b = (p["nero"] + c * (1 - p["nero"]) for c in (r, g, b))
    return clamp(r), clamp(g), clamp(b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=PRESET, default="naturale")
    for nome in ("contrasto", "saturazione", "temperatura", "tinta", "ombre-blu", "nero"):
        ap.add_argument(f"--{nome}", type=float)
    ap.add_argument("--dimensione", type=int, default=33)
    ap.add_argument("--uscita", type=Path)
    ap.add_argument("--anteprima", type=Path, help="immagine su cui provare il LUT (serve ffmpeg)")
    a = ap.parse_args()

    p = dict(PRESET[a.preset])
    for k in p:
        v = getattr(a, k)
        if v is not None:
            p[k] = v
    n = a.dimensione
    uscita = a.uscita or Path(f"look_{a.preset}.cube")
    righe = [f'TITLE "Ufficio Creator - {a.preset}"', f"# parametri: {p}", f"LUT_3D_SIZE {n}",
             "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    for bi in range(n):          # nel formato .cube il rosso varia piu' velocemente
        for gi in range(n):
            for ri in range(n):
                r, g, b = trasforma(ri / (n - 1), gi / (n - 1), bi / (n - 1), p)
                righe.append(f"{r:.6f} {g:.6f} {b:.6f}")
    uscita.write_text("\n".join(righe) + "\n", encoding="utf-8")
    print(f"LUT creato: {uscita} ({n}x{n}x{n})")

    if a.anteprima:
        import subprocess
        out = a.anteprima.with_name(f"{a.anteprima.stem}_{uscita.stem}.jpg")
        lut = str(uscita.resolve()).replace("\\", "/").replace(":", "\\:")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(a.anteprima),
                        "-vf", f"lut3d=file='{lut}'", str(out)], check=True)
        print(f"Anteprima: {out}")


if __name__ == "__main__":
    main()
