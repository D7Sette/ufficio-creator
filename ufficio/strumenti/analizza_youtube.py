#!/usr/bin/env python3
"""Analisi gratuita dei video del canale dall'export di YouTube Studio.

Come ottenere il file (gratis):
  YouTube Studio > Analytics > Mostra altro (Advanced mode) > scheda "Contenuti"
  > scegli il periodo (es. ultimi 365 giorni) > icona Esporta (freccia in giu') > CSV.
  Nello zip c'e' "Dati della tabella.csv" / "Table data.csv": passa quello.

Lo script riconosce le colonne sia in italiano che in inglese, confronta ogni video
con la MEDIANA del canale e scrive un report con: video sopra e sotto media per
CTR, durata media di visualizzazione e iscritti, e le domande da girare a Strategia.

Uso:
  python analizza_youtube.py "Dati della tabella.csv" --uscita analisi/report-canale.md
"""
import argparse
import csv
import statistics
from pathlib import Path

from _comune import errore

COLONNE = {
    "titolo": ["video title", "titolo del video", "titolo"],
    "id": ["content", "contenuti", "contenuto"],
    "data": ["video publish time", "ora di pubblicazione del video", "data di pubblicazione"],
    "durata": ["duration", "durata"],
    "views": ["views", "visualizzazioni"],
    "ore": ["watch time (hours)", "tempo di visualizzazione (ore)"],
    "iscritti": ["subscribers", "iscritti"],
    "impressioni": ["impressions", "impressioni"],
    "ctr": ["impressions click-through rate (%)", "percentuale di clic per impressioni (%)", "ctr"],
    "avd": ["average view duration", "durata media di visualizzazione"],
    "perc": ["average percentage viewed (%)", "percentuale media visualizzata (%)"],
}


def trova(intestazioni):
    mappa = {}
    basse = {h.lower().strip(): h for h in intestazioni}
    for chiave, nomi in COLONNE.items():
        for n in nomi:
            if n in basse:
                mappa[chiave] = basse[n]
                break
        else:
            for h_low, h in basse.items():
                if any(n in h_low for n in nomi):
                    mappa[chiave] = h
                    break
    return mappa


def num(v):
    if v is None:
        return None
    v = str(v).strip().replace("%", "")
    if not v:
        return None
    if ":" in v:  # durata h:mm:ss
        parti = [float(x) for x in v.split(":")]
        tot = 0
        for p in parti:
            tot = tot * 60 + p
        return tot
    v = v.replace(".", "").replace(",", ".") if v.count(",") == 1 and v.count(".") >= 1 and v.rfind(",") > v.rfind(".") else v.replace(",", "")
    try:
        return float(v)
    except ValueError:
        return None


def mmss(s):
    return f"{int(s // 60)}:{int(s % 60):02d}" if s is not None else "-"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv", type=Path)
    p.add_argument("--uscita", type=Path)
    p.add_argument("--min-impressioni", type=int, default=500, help="ignora video con meno impressioni (dati poco affidabili)")
    a = p.parse_args()
    if not a.csv.exists():
        errore(f"file non trovato: {a.csv}")
    with open(a.csv, encoding="utf-8-sig", newline="") as fh:
        righe = list(csv.DictReader(fh))
    if not righe:
        errore("il CSV e' vuoto")
    col = trova(righe[0].keys())
    if "titolo" not in col:
        errore(f"non trovo la colonna del titolo. Colonne presenti: {list(righe[0].keys())}")

    video = []
    for r in righe:
        t = r.get(col["titolo"], "").strip()
        if not t or t.lower() in ("total", "totale"):
            continue
        v = {k: num(r.get(c)) for k, c in col.items() if k not in ("titolo", "id", "data")}
        v["titolo"] = t
        v["data"] = (r.get(col.get("data", ""), "") or "")[:12]
        if v.get("impressioni") is not None and v["impressioni"] < a.min_impressioni:
            continue
        video.append(v)
    if len(video) < 3:
        errore("servono almeno 3 video con abbastanza impressioni per un confronto")

    def mediana(k):
        val = [v[k] for v in video if v.get(k) is not None]
        return statistics.median(val) if val else None

    med = {k: mediana(k) for k in ("views", "ctr", "avd", "perc", "iscritti", "impressioni")}
    for v in video:
        for k in ("views", "ctr", "avd", "perc", "iscritti"):
            if v.get(k) is not None and med.get(k):
                v[f"i_{k}"] = v[k] / med[k]
        v["punteggio"] = sum(v.get(f"i_{k}", 1) for k in ("ctr", "perc", "iscritti")) / 3

    out = [f"# Report canale da YouTube Studio ({len(video)} video)", "",
           "Valori confrontati con la **mediana del canale**: 1,00 = nella media, 1,30 = 30% sopra.", "",
           "| Metrica | Mediana del canale |", "| --- | --- |"]
    if med["ctr"] is not None: out.append(f"| CTR impressioni | {med['ctr']:.1f}% |")
    if med["avd"] is not None: out.append(f"| Durata media di visualizzazione | {mmss(med['avd'])} |")
    if med["perc"] is not None: out.append(f"| Percentuale media visualizzata | {med['perc']:.0f}% |")
    if med["views"] is not None: out.append(f"| Visualizzazioni per video | {med['views']:.0f} |")
    if med["iscritti"] is not None: out.append(f"| Iscritti per video | {med['iscritti']:.0f} |")

    def tabella(titolo, lista):
        out.extend(["", f"## {titolo}", "", "| Video | Pubblicato | CTR | % vista | Durata media | Iscritti | Indice |",
                    "| --- | --- | --- | --- | --- | --- | --- |"])
        for v in lista:
            out.append(f"| {v['titolo'][:70]} | {v['data']} | {v.get('ctr') or 0:.1f}% ({v.get('i_ctr', 1):.2f}) | "
                       f"{v.get('perc') or 0:.0f}% ({v.get('i_perc', 1):.2f}) | {mmss(v.get('avd'))} | "
                       f"{v.get('iscritti') or 0:.0f} | **{v['punteggio']:.2f}** |")

    ordinati = sorted(video, key=lambda v: v["punteggio"], reverse=True)
    k = min(5, len(ordinati) // 2)
    tabella(f"I {k} migliori (da studiare e replicare)", ordinati[:k])
    tabella(f"I {k} peggiori (capire cosa non ha funzionato)", ordinati[-k:][::-1])

    pacchetto = [v for v in video if v.get("i_ctr", 1) < 0.8 and v.get("i_perc", 1) >= 1.0]
    contenuto = [v for v in video if v.get("i_ctr", 1) >= 1.1 and v.get("i_perc", 1) < 0.85]
    out += ["", "## Diagnosi automatica", ""]
    if pacchetto:
        out.append("**Buon contenuto, pacchetto debole** (CTR basso ma chi entra resta): rifare titolo e thumbnail e testarli con Test & Compare.")
        out += [f"- {v['titolo'][:80]}" for v in pacchetto[:8]]
        out.append("")
    if contenuto:
        out.append("**Pacchetto forte, contenuto che delude** (cliccano ma escono presto): la promessa del titolo non viene mantenuta nei primi 30 secondi.")
        out += [f"- {v['titolo'][:80]}" for v in contenuto[:8]]
        out.append("")
    out += ["## Domande per Strategia e Script", "",
            "- Cosa hanno in comune i 5 migliori (tema, formato, durata, tipo di titolo, volto in copertina)?",
            "- I peggiori hanno un problema di pacchetto (CTR) o di contenuto (% vista)?",
            "- Quale dei migliori merita un seguito o una versione aggiornata?"]
    testo = "\n".join(out) + "\n"
    if a.uscita:
        a.uscita.parent.mkdir(parents=True, exist_ok=True)
        a.uscita.write_text(testo, encoding="utf-8")
        print(f"Report salvato in {a.uscita}")
    print(testo)


if __name__ == "__main__":
    main()
