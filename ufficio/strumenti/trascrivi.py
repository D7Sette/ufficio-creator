#!/usr/bin/env python3
"""Trascrive un video o un audio in locale, gratis, con faster-whisper.

Produce tre file nella cartella di uscita:
  <nome>.srt               sottotitoli pronti da importare in DaVinci Resolve
  <nome>.trascrizione.md   testo con i tempi, da dare a Claude (Script, Montaggio, SEO)
  <nome>.parole.json       ogni parola con inizio e fine, per tagli precisi

Uso:
  python trascrivi.py 02_girato/A001.mp4 --uscita 01_script/trascrizioni
  python trascrivi.py girato.mov --modello medium --lingua it
"""
import argparse
import json
from pathlib import Path

from _comune import errore, tc_breve


def srt_tempo(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def spezza(testo: str, max_car: int) -> str:
    """Divide una riga lunga in massimo due righe bilanciate."""
    if len(testo) <= max_car:
        return testo
    parole = testo.split()
    meglio, diff = testo, 10**9
    for i in range(1, len(parole)):
        a, b = " ".join(parole[:i]), " ".join(parole[i:])
        if abs(len(a) - len(b)) < diff:
            meglio, diff = f"{a}\n{b}", abs(len(a) - len(b))
    return meglio


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("media", type=Path)
    p.add_argument("--uscita", type=Path, default=None, help="cartella di uscita (default: accanto al file)")
    p.add_argument("--modello", default="small", help="tiny, base, small, medium, large-v3 (piu' grande = piu' preciso e lento)")
    p.add_argument("--lingua", default="it")
    p.add_argument("--max-caratteri", type=int, default=42, help="caratteri per riga nei sottotitoli")
    a = p.parse_args()

    if not a.media.exists():
        errore(f"file non trovato: {a.media}")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        errore("manca faster-whisper. Esegui: pip install faster-whisper")

    uscita = a.uscita or a.media.parent
    uscita.mkdir(parents=True, exist_ok=True)
    nome = a.media.stem

    print(f"Carico il modello '{a.modello}' (la prima volta lo scarica, e' gratuito)...")
    try:
        modello = WhisperModel(a.modello, device="auto", compute_type="int8")
    except Exception as e:  # di solito: niente internet al primo download del modello
        errore(f"non riesco a caricare il modello '{a.modello}'. La prima volta serve internet "
               f"per scaricarlo da huggingface.co (poi funziona offline). Dettaglio: {e}")
    segmenti, info = modello.transcribe(str(a.media), language=a.lingua, word_timestamps=True, vad_filter=True)

    righe_md = [f"# Trascrizione: {a.media.name}", "",
                f"Lingua: {info.language} · durata: {tc_breve(info.duration)}", ""]
    righe_srt, dati = [], []
    for i, seg in enumerate(segmenti, 1):
        testo = seg.text.strip()
        righe_md.append(f"[{tc_breve(seg.start)} - {tc_breve(seg.end)}] {testo}")
        righe_srt += [str(i), f"{srt_tempo(seg.start)} --> {srt_tempo(seg.end)}", spezza(testo, a.max_caratteri), ""]
        dati.append({"inizio": round(seg.start, 3), "fine": round(seg.end, 3), "testo": testo,
                     "parole": [{"p": w.word.strip(), "inizio": round(w.start, 3), "fine": round(w.end, 3),
                                 "prob": round(w.probability, 3)} for w in (seg.words or [])]})
        print(f"  [{tc_breve(seg.start)}] {testo}")

    (uscita / f"{nome}.trascrizione.md").write_text("\n".join(righe_md) + "\n", encoding="utf-8")
    (uscita / f"{nome}.srt").write_text("\n".join(righe_srt), encoding="utf-8")
    (uscita / f"{nome}.parole.json").write_text(json.dumps({"file": a.media.name, "segmenti": dati}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nFatto: {len(dati)} frasi. File in {uscita}/")


if __name__ == "__main__":
    main()
