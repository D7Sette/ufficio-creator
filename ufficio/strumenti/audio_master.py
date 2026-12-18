#!/usr/bin/env python3
"""Pulisce e normalizza la voce per YouTube, Reels e TikTok, gratis con ffmpeg.

Catena: taglio dei bassi (rumble) -> riduzione rumore -> de-esser leggero ->
compressione -> loudness a -14 LUFS integrati, picco massimo -1 dBTP (due passaggi).

Uso:
  python audio_master.py 02_girato/A001.mp4 --uscita 05_audio/voce_master.wav
  python audio_master.py export_finale.mp4 --misura          # misura soltanto
  python audio_master.py voce.wav --lufs -16 --rumore forte  # podcast / ambiente rumoroso

Il WAV prodotto si importa in DaVinci Resolve (anche gratuito) e si mette al
posto dell'audio della camera, oppure si usa per controllare il mix finale.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

from _comune import errore, richiedi

RUMORE = {"nessuno": "", "leggero": "afftdn=nr=8:nf=-40,", "medio": "afftdn=nr=12:nf=-35,", "forte": "afftdn=nr=20:nf=-30,"}


def misura(sorgente: Path, filtri: str, lufs: float, tp: float) -> dict:
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(sorgente), "-vn",
           "-af", f"{filtri}loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True)
    blocco = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", out.stderr, re.S)
    if not blocco:
        errore("misura della loudness non riuscita:\n" + out.stderr[-800:])
    return json.loads(blocco[-1])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sorgente", type=Path)
    p.add_argument("--uscita", type=Path)
    p.add_argument("--lufs", type=float, default=-14.0, help="obiettivo loudness integrata (YouTube/IG/TikTok: -14)")
    p.add_argument("--tp", type=float, default=-1.0, help="true peak massimo in dBTP")
    p.add_argument("--rumore", choices=RUMORE, default="leggero")
    p.add_argument("--misura", action="store_true", help="misura e basta, senza creare file")
    a = p.parse_args()
    richiedi("ffmpeg")
    if not a.sorgente.exists():
        errore(f"file non trovato: {a.sorgente}")

    if a.misura:
        m = misura(a.sorgente, "", a.lufs, a.tp)
        print(f"Loudness integrata: {m['input_i']} LUFS (obiettivo {a.lufs})")
        print(f"True peak:          {m['input_tp']} dBTP (massimo {a.tp})")
        print(f"Range dinamico:     {m['input_lra']} LU")
        ok = abs(float(m["input_i"]) - a.lufs) <= 1 and float(m["input_tp"]) <= a.tp + 0.1
        print("ESITO: OK per la pubblicazione" if ok else "ESITO: da correggere prima di pubblicare")
        return

    catena = ("highpass=f=80," + RUMORE[a.rumore] +
              "deesser=i=0.4,"
              "acompressor=threshold=-20dB:ratio=3:attack=8:release=180:makeup=2,")
    print("Passaggio 1/3: misuro il livello di partenza...")
    m0 = misura(a.sorgente, catena, a.lufs, a.tp)
    # porta il livello vicino all'obiettivo e limita i picchi, cosi' loudnorm resta lineare (nessun "pompaggio")
    guadagno = max(min(a.lufs - float(m0["input_i"]), 40.0), -20.0)
    catena += f"volume={guadagno:.2f}dB,alimiter=limit={10 ** ((a.tp - 1.5) / 20):.3f}:attack=5:release=60:level=false,"
    print("Passaggio 2/3: misuro dopo il limiter...")
    m = misura(a.sorgente, catena, a.lufs, a.tp)
    norm = (f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    uscita = a.uscita or a.sorgente.with_name(a.sorgente.stem + "_voce_master.wav")
    uscita.parent.mkdir(parents=True, exist_ok=True)
    print("Passaggio 3/3: elaboro...")
    out = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(a.sorgente), "-vn",
                          "-af", catena + norm, "-ar", "48000", "-c:a", "pcm_s24le", str(uscita)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        errore(out.stderr[-800:])
    finale = misura(uscita, "", a.lufs, a.tp)
    print(f"Fatto: {uscita}")
    print(f"Prima: {m0['input_i']} LUFS · Dopo: {finale['input_i']} LUFS, picco {finale['input_tp']} dBTP")


if __name__ == "__main__":
    main()
