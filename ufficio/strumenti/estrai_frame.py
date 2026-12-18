#!/usr/bin/env python3
"""Trova i fotogrammi migliori per la thumbnail: nitidi, ben esposti e diversi tra loro.

Uso:
  python estrai_frame.py 02_girato/A001.mp4 --uscita 06_grafica/frame --quanti 12
  python estrai_frame.py girato.mp4 --da 30 --a 240     # solo tra il secondo 30 e 240

Consiglio: durante le riprese registra 10 secondi di espressioni forti guardando in
camera (sorpresa, dubbio, entusiasmo): saranno i frame migliori per le copertine.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

from _comune import errore, richiedi, sonda


def punteggio(img: Image.Image) -> float:
    piccola = img.convert("L").resize((480, 270))
    nitidezza = ImageStat.Stat(piccola.filter(ImageFilter.FIND_EDGES)).var[0]
    luma = ImageStat.Stat(piccola).mean[0]
    esposizione = 1 - min(abs(luma - 125) / 125, 1)
    contrasto = ImageStat.Stat(piccola).stddev[0] / 64
    return nitidezza ** 0.5 * (0.5 + esposizione) * (0.5 + min(contrasto, 1.5))


def impronta(img: Image.Image):
    return list(img.convert("L").resize((16, 9)).tobytes())


def distanza(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", type=Path)
    p.add_argument("--uscita", type=Path, default=Path("frame"))
    p.add_argument("--quanti", type=int, default=12)
    p.add_argument("--ogni", type=float, default=1.0, help="secondi tra i campioni")
    p.add_argument("--da", type=float, default=0)
    p.add_argument("--a", type=float, default=None)
    a = p.parse_args()
    richiedi("ffmpeg")
    if not a.video.exists():
        errore(f"file non trovato: {a.video}")
    durata = sonda(a.video)["durata"]
    fine = min(a.a or durata, durata)

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(a.da), "-to", str(fine), "-i", str(a.video),
                        "-vf", f"fps=1/{a.ogni},scale=960:-2", str(Path(tmp) / "c_%05d.jpg")], check=True)
        candidati = []
        for f in sorted(Path(tmp).glob("c_*.jpg")):
            n = int(f.stem.split("_")[1])
            t = a.da + (n - 1) * a.ogni
            img = Image.open(f)
            candidati.append((punteggio(img), t, impronta(img)))
    candidati.sort(reverse=True)
    scelti = []
    for c in candidati:
        if all(distanza(c[2], s[2]) > 12 for s in scelti):
            scelti.append(c)
        if len(scelti) >= a.quanti:
            break

    a.uscita.mkdir(parents=True, exist_ok=True)
    for i, (sc, t, _) in enumerate(scelti, 1):
        nome = a.uscita / f"frame_{i:02d}_t{int(t // 60):02d}m{t % 60:04.1f}s.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(a.video),
                        "-frames:v", "1", str(nome)], check=True)
        print(f"{i:2d}. t={t:7.1f}s  punteggio={sc:6.1f}  -> {nome.name}")
    print(f"\n{len(scelti)} frame a piena risoluzione in {a.uscita}/")


if __name__ == "__main__":
    main()
