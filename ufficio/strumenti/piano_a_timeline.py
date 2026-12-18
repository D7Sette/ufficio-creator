#!/usr/bin/env python3
"""Trasforma un piano di montaggio (JSON scritto da Claude) in una timeline per
DaVinci Resolve, anche nella versione GRATUITA.

Produce:
  <piano>.fcpxml        timeline: File > Import > Timeline... in Resolve
  <piano>.marker.edl    marker della timeline: tasto destro sulla timeline nel
                        Media Pool > Timelines > Import > Timeline Markers from EDL
  <piano>.riepilogo.md  elenco leggibile dei tagli, durata totale, avvisi
  <piano>.srt           (con --trascrizioni) sottotitoli gia' a tempo con il montaggio

Formato del piano (vedi modelli/video/03_montaggio/piano-montaggio.json):
{
  "titolo": "VIDEO-2027-001 rough cut v1",
  "fps": 25, "larghezza": 1920, "altezza": 1080,
  "sorgenti": {"A": "../02_girato/A001.mp4", "BR1": "../02_girato/broll_01.mp4"},
  "clip":  [{"sorgente": "A", "in": 12.40, "out": 20.10, "nota": "hook, take 2"}],
  "broll": [{"sorgente": "BR1", "in": 3.0, "out": 6.5, "a": 4.0, "nota": "copre il taglio"}],
  "marker": [{"tempo": 0.0, "nome": "HOOK", "colore": "Blue", "nota": "primi 30 secondi"}]
}
  clip   = la linea principale, in ordine. "in"/"out" in secondi del file sorgente.
  broll  = clip collegate sopra la principale. "a" = secondo della timeline in cui parte.
  marker = "tempo" in secondi della timeline. Colori: Blue, Cyan, Green, Yellow,
           Red, Pink, Purple, Fuchsia, Rose, Lavender, Sky, Mint, Lemon, Sand, Cocoa, Cream.

Uso:
  python piano_a_timeline.py 03_montaggio/piano-montaggio.json
"""
import argparse
import json
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from _comune import errore, fps_razionale, secondi_a_tc, sonda, tc_breve

COLORI = {"blue", "cyan", "green", "yellow", "red", "pink", "purple", "fuchsia", "rose",
          "lavender", "sky", "mint", "lemon", "sand", "cocoa", "cream"}


class Tempo:
    """Converte secondi in tempi razionali FCPXML allineati al fotogramma."""

    def __init__(self, fps: Fraction):
        self.fps = fps
        self.fd = 1 / fps  # durata di un fotogramma

    def fotogrammi(self, sec: float) -> int:
        return round(Fraction(str(sec)) * self.fps)

    def fcp(self, fotogrammi: int) -> str:
        # forma "N/den s" non ridotta, come la scrivono Final Cut e auto-editor
        if fotogrammi == 0:
            return "0s"
        return f"{fotogrammi * self.fd.numerator}/{self.fd.denominator}s"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("piano", type=Path)
    p.add_argument("--trascrizioni", type=Path, help="cartella con i <nome>.parole.json di trascrivi.py: crea i sottotitoli del montaggio")
    p.add_argument("--tc-inizio", default="00:00:00:00", help="timecode di partenza dei marker EDL (Resolve spesso usa 01:00:00:00)")
    a = p.parse_args()

    if not a.piano.exists():
        errore(f"piano non trovato: {a.piano}")
    piano = json.loads(a.piano.read_text(encoding="utf-8"))
    base = a.piano.parent
    fps = fps_razionale(piano.get("fps", 25))
    T = Tempo(fps)
    W, H = int(piano.get("larghezza", 1920)), int(piano.get("altezza", 1080))
    titolo = piano.get("titolo", a.piano.stem)
    avvisi = []

    # --- sorgenti
    sorgenti = {}
    for chiave, rel in piano.get("sorgenti", {}).items():
        percorso = (base / rel).resolve()
        if not percorso.exists():
            errore(f"sorgente '{chiave}' non trovata: {percorso}")
        info = sonda(percorso)
        if info["fps"] and abs(info["fps"] - float(fps)) > 0.01:
            avvisi.append(f"La sorgente {chiave} e' a {info['fps']:.3f} fps, la timeline a {float(fps):.3f}: Resolve la adattera'.")
        sorgenti[chiave] = {"percorso": percorso, **info}

    # --- clip principali
    clip = []
    pos = 0
    for i, c in enumerate(piano.get("clip", []), 1):
        s = sorgenti.get(c.get("sorgente"))
        if s is None:
            errore(f"clip {i}: sorgente '{c.get('sorgente')}' non dichiarata in 'sorgenti'")
        fin, fout = T.fotogrammi(c["in"]), T.fotogrammi(c["out"])
        if fout <= fin:
            errore(f"clip {i}: 'out' ({c['out']}) deve essere dopo 'in' ({c['in']})")
        max_f = T.fotogrammi(s["durata"])
        if fout > max_f:
            avvisi.append(f"Clip {i}: 'out' {c['out']}s oltre la fine della sorgente ({s['durata']:.2f}s), accorciata.")
            fout = max_f
        clip.append({"n": i, "chiave": c["sorgente"], "in": fin, "dur": fout - fin, "offset": pos,
                     "nota": c.get("nota", ""), "broll": [], "marker": []})
        pos += fout - fin
    if not clip:
        errore("il piano non contiene clip")
    totale = pos

    def clip_al_tempo(f):
        for c in clip:
            if c["offset"] <= f < c["offset"] + c["dur"]:
                return c
        return clip[-1]

    # --- b-roll come clip collegate
    for j, b in enumerate(piano.get("broll", []), 1):
        s = sorgenti.get(b.get("sorgente"))
        if s is None:
            errore(f"broll {j}: sorgente '{b.get('sorgente')}' non dichiarata")
        fa = T.fotogrammi(b["a"])
        if fa >= totale:
            avvisi.append(f"B-roll {j} parte a {b['a']}s, oltre la fine della timeline: ignorato.")
            continue
        madre = clip_al_tempo(fa)
        fin, fout = T.fotogrammi(b["in"]), T.fotogrammi(b["out"])
        madre["broll"].append({"chiave": b["sorgente"], "in": fin, "dur": fout - fin,
                               "offset_src": madre["in"] + (fa - madre["offset"]), "a": fa, "nota": b.get("nota", "")})

    # --- marker
    marker = []
    for m in piano.get("marker", []):
        f = T.fotogrammi(m["tempo"])
        colore = str(m.get("colore", "Blue")).capitalize()
        if colore.lower() not in COLORI:
            avvisi.append(f"Colore marker '{colore}' non valido, uso Blue.")
            colore = "Blue"
        mk = {"f": f, "nome": m.get("nome", "Marker"), "colore": colore, "nota": m.get("nota", "")}
        marker.append(mk)
        madre = clip_al_tempo(f)
        madre["marker"].append({**mk, "src": madre["in"] + (f - madre["offset"])})

    # --- FCPXML (stessa struttura che Resolve accetta da auto-editor)
    root = ET.Element("fcpxml", version="1.11")
    res = ET.SubElement(root, "resources")
    ET.SubElement(res, "format", id="r1", name="FFVideoFormatRateUndefined", frameDuration=T.fcp(1),
                  width=str(W), height=str(H), colorSpace="1-1-1 (Rec. 709)")
    ids = {}
    for n, (chiave, s) in enumerate(sorgenti.items(), 2):
        ids[chiave] = f"r{n}"
        attr = {"id": f"r{n}", "name": s["percorso"].stem, "start": "0s", "format": "r1",
                "duration": T.fcp(T.fotogrammi(s["durata"]))}
        if s["video"]:
            attr["hasVideo"] = "1"
        if s["audio"]:
            attr.update(hasAudio="1", audioSources="1", audioChannels=str(s["canali"]))
        asset = ET.SubElement(res, "asset", **attr)
        ET.SubElement(asset, "media-rep", kind="original-media", src=s["percorso"].as_uri())
    lib = ET.SubElement(root, "library")
    ev = ET.SubElement(lib, "event", name="Ufficio Creator")
    prj = ET.SubElement(ev, "project", name=titolo)
    seq = ET.SubElement(prj, "sequence", format="r1", tcStart="0s", tcFormat="NDF", audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(seq, "spine")
    for c in clip:
        el = ET.SubElement(spine, "asset-clip", name=sorgenti[c["chiave"]]["percorso"].stem, ref=ids[c["chiave"]],
                           offset=T.fcp(c["offset"]), duration=T.fcp(c["dur"]), start=T.fcp(c["in"]), tcFormat="NDF")
        for mk in c["marker"]:
            ET.SubElement(el, "marker", start=T.fcp(mk["src"]), duration=T.fcp(1), value=mk["nome"], note=mk["nota"])
        for b in c["broll"]:
            ET.SubElement(el, "asset-clip", name=sorgenti[b["chiave"]]["percorso"].stem, ref=ids[b["chiave"]], lane="1",
                          offset=T.fcp(b["offset_src"]), duration=T.fcp(b["dur"]), start=T.fcp(b["in"]), tcFormat="NDF")
    ET.indent(root, space="  ")
    out_xml = a.piano.with_suffix(".fcpxml")
    with open(out_xml, "w", encoding="utf-8") as fh:
        fh.write("<?xml version='1.0' encoding='utf-8'?>\n<!DOCTYPE fcpxml>\n")
        fh.write(ET.tostring(root, encoding="unicode"))
        fh.write("\n")

    # --- EDL dei marker per Resolve
    h, m_, s_, f_ = (int(x) for x in a.tc_inizio.split(":"))
    off = (h * 3600 + m_ * 60 + s_) + f_ / float(fps)
    edl = [f"TITLE: {titolo}", "FCM: NON-DROP FRAME", ""]
    for i, mk in enumerate(sorted(marker, key=lambda x: x["f"]), 1):
        t0 = mk["f"] / float(fps) + off
        tc0, tc1 = secondi_a_tc(t0, fps), secondi_a_tc(t0 + 1 / float(fps), fps)
        edl.append(f"{i:03d}  001      V     C        {tc0} {tc1} {tc0} {tc1}  ")
        nome = mk["nome"] + (f" - {mk['nota']}" if mk["nota"] else "")
        edl.append(f" |C:ResolveColor{mk['colore']} |M:{nome} |D:1")
        edl.append("")
    a.piano.with_suffix(".marker.edl").write_text("\n".join(edl), encoding="utf-8")

    # --- riepilogo
    r = [f"# Riepilogo timeline: {titolo}", "",
         f"Durata totale: **{tc_breve(totale / float(fps))}** · {len(clip)} clip · "
         f"{sum(len(c['broll']) for c in clip)} b-roll · {len(marker)} marker · {float(fps):g} fps · {W}x{H}", "",
         "| # | Timeline | Sorgente | In | Out | Durata | Nota |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in clip:
        r.append(f"| {c['n']} | {tc_breve(c['offset'] / float(fps))} | {c['chiave']} | {tc_breve(c['in'] / float(fps))} | "
                 f"{tc_breve((c['in'] + c['dur']) / float(fps))} | {c['dur'] / float(fps):.1f}s | {c['nota']} |")
    if avvisi:
        r += ["", "## Avvisi", ""] + [f"- {x}" for x in avvisi]
    a.piano.with_suffix(".riepilogo.md").write_text("\n".join(r) + "\n", encoding="utf-8")

    if a.trascrizioni:
        n = sottotitoli(a, clip, sorgenti, T, fps)
        print(f"Sottotitoli: {a.piano.with_suffix('.srt')} ({n} righe)")

    print(f"Timeline: {out_xml}")
    print(f"Marker:   {a.piano.with_suffix('.marker.edl')}")
    print(f"Durata:   {tc_breve(totale / float(fps))} con {len(clip)} clip")
    for x in avvisi:
        print(f"AVVISO: {x}")


def sottotitoli(a, clip, sorgenti, T, fps, max_car=42, max_dur=4.0):
    """Rimette a tempo le parole trascritte sulle clip del montaggio e le raggruppa in righe."""
    parole_tl = []
    for c in clip:
        f = a.trascrizioni / f"{sorgenti[c['chiave']]['percorso'].stem}.parole.json"
        if not f.exists():
            continue
        t_in, t_out = c["in"] / float(fps), (c["in"] + c["dur"]) / float(fps)
        t_off = c["offset"] / float(fps)
        for seg in json.loads(f.read_text(encoding="utf-8"))["segmenti"]:
            for w in seg["parole"]:
                if w["inizio"] >= t_in - 0.05 and w["fine"] <= t_out + 0.05:
                    parole_tl.append((max(w["inizio"] - t_in, 0) + t_off, min(w["fine"], t_out) - t_in + t_off, w["p"]))
    righe, cur = [], []
    for w in parole_tl:
        testo = " ".join(x[2] for x in cur + [w])
        if cur and (len(testo) > max_car or w[1] - cur[0][0] > max_dur or w[0] - cur[-1][1] > 0.6):
            righe.append(cur); cur = []
        cur.append(w)
        if w[2][-1:] in ".?!":
            righe.append(cur); cur = []
    if cur:
        righe.append(cur)
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    out = []
    for i, r in enumerate(righe, 1):
        out += [str(i), f"{ts(r[0][0])} --> {ts(r[-1][1])}", " ".join(x[2] for x in r), ""]
    a.piano.with_suffix(".srt").write_text("\n".join(out), encoding="utf-8")
    return len(righe)


if __name__ == "__main__":
    main()
