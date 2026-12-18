#!/usr/bin/env python3
"""Controllo tecnico del colore: per ogni clip misura esposizione, zone bruciate,
neri chiusi e dominanti di colore, e dice cosa correggere in DaVinci Resolve.

Uso:
  python analizza_colore.py 02_girato/*.mp4 --uscita 04_colore/report-colore.md
  python analizza_colore.py export_finale.mp4 --ogni 5
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageStat

from _comune import errore, richiedi, sonda, tc_breve


def campiona(video: Path, ogni: float, cartella: Path):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf", f"fps=1/{ogni},scale=320:-2",
                    str(cartella / "f_%04d.png")], check=True)
    return sorted(cartella.glob("f_*.png"))


def misura(img: Image.Image) -> dict:
    rgb = img.convert("RGB")
    st = ImageStat.Stat(rgb)
    r, g, b = st.mean
    luma = rgb.convert("L")
    hist = luma.histogram()
    tot = sum(hist)
    return {"luma": ImageStat.Stat(luma).mean[0], "r": r, "g": g, "b": b,
            "bruciato": sum(hist[250:]) / tot * 100, "chiuso": sum(hist[:6]) / tot * 100}


def diagnosi(m: dict) -> list:
    note = []
    if m["luma"] < 70:
        note.append("sottoesposto: alza Gain/Offset sulle ruote Primaries")
    elif m["luma"] > 170:
        note.append("sovraesposto: abbassa Gain, recupera le alte luci con Highlights")
    if m["bruciato"] > 3:
        note.append(f"{m['bruciato']:.1f}% di zone bruciate: Highlights in negativo o curva sulle alte")
    if m["chiuso"] > 8:
        note.append(f"{m['chiuso']:.1f}% di neri chiusi: alza Lift o Shadows")
    media = (m["r"] + m["g"] + m["b"]) / 3
    if media > 20:
        if m["b"] - m["r"] > 0.08 * media:
            note.append("dominante fredda (blu): aumenta Temp o usa il contagocce del bilanciamento")
        elif m["r"] - m["b"] > 0.15 * media:
            note.append("dominante calda (arancio): diminuisci Temp, se non e' voluta")
        if m["g"] - (m["r"] + m["b"]) / 2 > 0.08 * media:
            note.append("dominante verde (luci LED o fluorescenti): Tint verso magenta")
        if (m["r"] + m["b"]) / 2 - m["g"] > 0.10 * media:
            note.append("dominante magenta: Tint verso verde")
    return note


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", type=Path, nargs="+")
    p.add_argument("--ogni", type=float, default=3.0, help="secondi tra un campione e l'altro")
    p.add_argument("--uscita", type=Path)
    a = p.parse_args()
    richiedi("ffmpeg")

    righe = ["# Report colore", "",
             "| Clip | Luminosita' media (0-255) | Bruciato | Neri chiusi | R / G / B | Cosa fare |",
             "| --- | --- | --- | --- | --- | --- |"]
    riepilogo = []
    for v in a.video:
        if not v.exists():
            errore(f"file non trovato: {v}")
        with tempfile.TemporaryDirectory() as tmp:
            frame = campiona(v, a.ogni, Path(tmp))
            if not frame:
                continue
            misure = [misura(Image.open(f)) for f in frame]
        m = {k: sum(x[k] for x in misure) / len(misure) for k in misure[0]}
        note = diagnosi(m)
        # variazione di esposizione nella clip (luce che cambia)
        lumi = [x["luma"] for x in misure]
        if max(lumi) - min(lumi) > 45:
            note.append("l'esposizione cambia molto nella clip: valuta keyframe o tagli in piu' punti")
        righe.append(f"| {v.name} | {m['luma']:.0f} | {m['bruciato']:.1f}% | {m['chiuso']:.1f}% | "
                     f"{m['r']:.0f} / {m['g']:.0f} / {m['b']:.0f} | {'; '.join(note) or 'ok, solo il look del canale'} |")
        riepilogo.append((v.name, m["luma"], m["r"] / max(m["b"], 1)))

    if len(riepilogo) > 1:
        lum = [x[1] for x in riepilogo]
        calore = [x[2] for x in riepilogo]
        righe += ["", "## Coerenza tra clip", ""]
        if max(lum) - min(lum) > 25:
            righe.append(f"- Luminosita' diversa tra le clip ({min(lum):.0f}-{max(lum):.0f}): usa Shot Match o pareggia il Gain partendo dalla clip principale.")
        if max(calore) - min(calore) > 0.15:
            righe.append("- Temperatura diversa tra le clip (camere o luci diverse): bilancia ogni camera prima di applicare il look.")
        if righe[-1] == "":
            righe.append("- Le clip sono coerenti tra loro.")
    righe += ["", "Ordine dei nodi consigliato in Resolve: 1 Bilanciamento ed esposizione · 2 Correzioni locali (pelle, cielo) · 3 Look del canale (LUT) · 4 Vignettatura leggera."]
    testo = "\n".join(righe) + "\n"
    if a.uscita:
        a.uscita.parent.mkdir(parents=True, exist_ok=True)
        a.uscita.write_text(testo, encoding="utf-8")
        print(f"Report salvato in {a.uscita}")
    print(testo)


if __name__ == "__main__":
    main()
