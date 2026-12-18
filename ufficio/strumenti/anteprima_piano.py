#!/usr/bin/env python3
"""Renderizza un'anteprima MP4 del piano di montaggio, senza aprire DaVinci Resolve.

Serve per guardare subito il rough cut (anche dal telefono) prima di importarlo in
Resolve, e per far controllare a Claude durata, ritmo e b-roll.

Uso:
  python anteprima_piano.py 03_montaggio/piano-montaggio.json
  python anteprima_piano.py piano.json --lut look_canale.cube --audio A=05_audio/voce_A001.wav --loudnorm
  python anteprima_piano.py piano.json --altezza 540 --sottotitoli finale.srt

--audio CHIAVE=file   usa la voce masterizzata al posto dell'audio della sorgente (stessa durata)
--lut                 applica il look del canale (.cube)
--loudnorm            porta il risultato a -14 LUFS
--sottotitoli         brucia un .srt con i tempi della timeline (es. creato da Claude dal piano)
"""
import argparse
import json
import subprocess
from pathlib import Path

from _comune import errore, richiedi, sonda, tc_breve


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("piano", type=Path)
    p.add_argument("--correzione", help="filtro ffmpeg per simulare il nodo di bilanciamento, es. \"eq=brightness=0.08:gamma=1.15\"")
    p.add_argument("--lut", type=Path)
    p.add_argument("--audio", action="append", default=[], help="CHIAVE=file.wav")
    p.add_argument("--loudnorm", action="store_true")
    p.add_argument("--sottotitoli", type=Path)
    p.add_argument("--altezza", type=int, default=720)
    p.add_argument("--uscita", type=Path)
    a = p.parse_args()
    richiedi("ffmpeg")
    piano = json.loads(a.piano.read_text(encoding="utf-8"))
    base = a.piano.parent
    fps = float(piano.get("fps", 25))
    W = int(piano.get("larghezza", 1920) * a.altezza / piano.get("altezza", 1080)) // 2 * 2
    H = a.altezza
    sorg = {k: (base / v).resolve() for k, v in piano.get("sorgenti", {}).items()}
    audio = {}
    for x in a.audio:
        k, _, f = x.partition("=")
        audio[k] = Path(f).resolve()
    for k, f in list(sorg.items()) + list(audio.items()):
        if not f.exists():
            errore(f"file non trovato: {f}")

    ingressi, filtri, etichette = [], [], []
    def ingresso(f):
        ingressi.extend(["-i", str(f)])
        return len(ingressi) // 2 - 1

    for n, c in enumerate(piano["clip"]):
        s = sorg[c["sorgente"]]
        iv = ingresso(s)
        filtri.append(f"[{iv}:v]trim=start={c['in']}:end={c['out']},setpts=PTS-STARTPTS,scale={W}:{H},fps={fps},format=yuv420p[v{n}]")
        if c["sorgente"] in audio:
            ia = ingresso(audio[c["sorgente"]])
        elif sonda(s)["audio"]:
            ia = iv
        else:
            ia = None
        if ia is None:
            filtri.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{c['out'] - c['in']}[a{n}]")
        else:
            filtri.append(f"[{ia}:a]atrim=start={c['in']}:end={c['out']},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
                          f"afade=t=in:d=0.02,afade=t=out:st={max(c['out'] - c['in'] - 0.03, 0)}:d=0.03[a{n}]")
        etichette.append(f"[v{n}][a{n}]")
    filtri.append(f"{''.join(etichette)}concat=n={len(etichette)}:v=1:a=1[vc][ac]")
    ultimo = "vc"
    for j, b in enumerate(piano.get("broll", [])):
        ib = ingresso(sorg[b["sorgente"]])
        d = b["out"] - b["in"]
        filtri.append(f"[{ib}:v]trim=start={b['in']}:end={b['out']},setpts=PTS-STARTPTS+{b['a']}/TB,scale={W}:{H},format=yuv420p[b{j}]")
        filtri.append(f"[{ultimo}][b{j}]overlay=enable='between(t,{b['a']},{b['a'] + d})':eof_action=pass[o{j}]")
        ultimo = f"o{j}"
    post = []
    if a.correzione:
        post.append(a.correzione)
    if a.lut:
        post.append("lut3d=file='" + str(a.lut.resolve()).replace(":", "\\:") + "'")
    if a.sottotitoli:
        post.append("subtitles='" + str(a.sottotitoli.resolve()).replace(":", "\\:") +
                    "':force_style='FontSize=18,Bold=1,Outline=2,MarginV=30'")
    if post:
        filtri.append(f"[{ultimo}]{','.join(post)}[vf]")
        ultimo = "vf"
    filtri.append("[ac]" + ("loudnorm=I=-14:TP=-1:LRA=11," if a.loudnorm else "") + "aresample=48000[af]")
    uscita = a.uscita or a.piano.with_name(a.piano.stem + "_anteprima.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ingressi, "-filter_complex", ";".join(filtri),
           "-map", f"[{ultimo}]", "-map", "[af]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(uscita)]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        errore(out.stderr[-1500:])
    print(f"Anteprima: {uscita} ({tc_breve(sonda(uscita)['durata'])}, {W}x{H})")


if __name__ == "__main__":
    main()
