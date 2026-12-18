#!/usr/bin/env python3
"""Ufficio dal vivo: prepara i dati che l'ufficio 3D legge in tempo reale.

Uso (dalla cartella del canale):
  python3 strumenti/ufficio_live.py video/VIDEO-2026-001_manual-7-giorni
      -> stampa l'operazione db_write con lo stato vero del video
         (letto da stato.md + i file presenti in ogni cartella di reparto)
  python3 strumenti/ufficio_live.py evento VIDEO-2026-001 mon inizio "Taglio le pause del giorno 1"
      -> stampa l'operazione db_write per un evento del diario
  python3 strumenti/ufficio_live.py ora VIDEO-2026-001 mon "Taglio le pause" "Trascrizione|fatto" "Tagli|in corso" "Marker|da fare"
      -> stampa l'operazione db_write per "chi sta lavorando adesso e su cosa"

Il Direttore passa l'output a db_write (connettore Claude artifacts) sull'artifact
"Ufficio virtuale", slug 74ebd921-3c21-43cb-97b4-633d21b6cd75.
Tipi di evento: inizio, passo, fine, decisione, rimando, boss, blocco.
Reparti: dir str scr rip mon col aud cop seo cpy sho dis spo ana
"""
import json, os, re, sys, difflib
from datetime import datetime

SLUG = "74ebd921-3c21-43cb-97b4-633d21b6cd75"
REPARTI = {
    "strategia": "str", "script": "scr", "creator: riprese": "rip", "riprese": "rip",
    "montaggio": "mon", "colore": "col", "audio": "aud", "copertine": "cop",
    "titoli e seo": "seo", "copyright": "cpy", "repurposing": "sho", "short": "sho",
    "distribuzione": "dis", "pubblicazione": "dis", "analytics": "ana",
    "sponsorship": "spo", "creator: revisione finale": "rev", "revisione finale": "rev",
}
CARTELLE = {
    "00_brief.md": "str", "01_script": "scr", "02_girato": "rip", "03_montaggio": "mon",
    "04_colore": "col", "05_audio": "aud", "06_grafica": "cop", "07_pacchetto": "seo",
    "08_legale": "cpy", "09_distribuzione": "sho", "10_risultati.md": "ana",
    "11_revisione-finale.md": "rev", "controllo-qualita.md": "dir",
}
STATI = {"fatto": "fatto", "in corso": "in_corso", "da fare": "da_fare", "bloccato": "bloccato",
         "in attesa": "da_fare", "da rifare": "rifare", "rifare": "rifare"}
TIPI = {"inizio", "passo", "fine", "decisione", "rimando", "boss", "blocco"}
IDS = {"dir", "str", "scr", "rip", "mon", "col", "aud", "cop", "seo", "cpy", "sho", "dis", "spo", "ana", "rev"}


def adesso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def pulisci(s):
    return re.sub(r"[*`]", "", s).strip()


def reparto_id(nome):
    n = pulisci(nome).lower()
    if n.startswith("direttore"):
        return "dir"
    for k, v in REPARTI.items():
        if n.startswith(k):
            return v
    return None


def leggi_stato(cartella):
    testo = open(os.path.join(cartella, "stato.md"), encoding="utf-8").read()
    def campo(nome):
        m = re.search(rf"^{nome}:\s*(.+)$", testo, re.M)
        return pulisci(m.group(1)) if m else ""
    titolo = re.search(r"^# Stato:\s*(.+)$", testo, re.M)
    catena = []
    for riga in testo.splitlines():
        if not riga.startswith("|") or "---" in riga:
            continue
        c = [pulisci(x) for x in riga.strip().strip("|").split("|")]
        if len(c) < 5 or c[0].lower() == "fase":
            continue
        fase, rep, stato, consegnato, note = c[:5]
        catena.append({
            "fase": fase, "reparto": rep, "id": reparto_id(rep) or "",
            "stato": STATI.get(stato.lower(), stato.lower().replace(" ", "_")),
            "consegnato": consegnato, "note": note,
            "decisione": fase.upper().startswith("D"),
            "boss": rep.lower().startswith("creator"),
        })
    return {
        "titolo_stato": pulisci(titolo.group(1)) if titolo else "",
        "fase": campo("Fase attuale"), "prossima": campo("Prossima azione"),
        "chi": campo("Chi deve agire"), "uscita": campo("Uscita prevista"),
        "catena": catena,
    }


def leggi_brief(cartella):
    p = os.path.join(cartella, "00_brief.md")
    if not os.path.exists(p):
        return {}
    t = open(p, encoding="utf-8").read()
    out = {}
    m = re.search(r"## L'idea in una frase\s*\n(.+)", t)
    if m: out["promessa"] = pulisci(m.group(1))
    m = re.search(r"Titolo di lavoro:\s*(.+)", t)
    if m: out["titolo_lavoro"] = pulisci(m.group(1))
    m = re.search(r"Formato:\s*([^·\n]+)(?:·\s*Durata obiettivo:\s*(.+))?", t)
    if m: out["formato"] = pulisci(m.group(1)) + (f", {pulisci(m.group(2))}" if m.group(2) else "")
    return out


def e_modello(p, mod, vid):
    """True se il file e' ancora il modello vuoto (solo il codice video cambiato)."""
    if not os.path.exists(mod) or not p.endswith((".md", ".json", ".txt")):
        return False
    try:
        a = open(p, encoding="utf-8").read().replace(vid, "VIDEO-AAAA-NNN")
        b = open(mod, encoding="utf-8").read()
    except (UnicodeDecodeError, OSError):
        return False
    return difflib.SequenceMatcher(None, a, b).ratio() > 0.97


def elenco_file(cartella, modelli, vid):
    per = {}
    for radice, dirs, files in os.walk(cartella):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in sorted(files):
            if f.startswith(".") or f == "stato.md":
                continue
            p = os.path.join(radice, f)
            rel = os.path.relpath(p, cartella)
            rep = CARTELLE.get(rel.split(os.sep)[0])
            if not rep:
                continue
            mod = os.path.join(modelli, rel)
            vuoto = e_modello(p, mod, vid)
            st = os.stat(p)
            per.setdefault(rep, []).append({
                "nome": rel.replace(os.sep, "/"), "kb": round(st.st_size / 1024, 1),
                "modificato": datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="minutes"),
                "vuoto": vuoto,
            })
    return per


def op_video(cartella):
    cartella = cartella.rstrip("/")
    nome = os.path.basename(cartella)
    vid = nome.split("_")[0]
    canale = os.path.dirname(os.path.dirname(os.path.abspath(cartella)))
    stato = leggi_stato(cartella)
    brief = leggi_brief(cartella)
    slug_titolo = nome.split("_", 1)[1].replace("-", " ") if "_" in nome else nome
    dati = {
        "id": vid, "cartella": nome,
        "titolo": slug_titolo[:1].upper() + slug_titolo[1:],
        **brief, **stato,
        "file": elenco_file(cartella, os.path.join(canale, "modelli", "video"), vid),
        "aggiornato": adesso(),
    }
    return {"slug": SLUG, "ops": [{"op": "merge", "path": f"video/{vid}", "data": dati}]}


def op_evento(vid, rep, tipo, testo, extra=None):
    if rep not in IDS: sys.exit(f"Reparto sconosciuto: {rep}")
    if tipo not in TIPI: sys.exit(f"Tipo sconosciuto: {tipo} (usa {', '.join(sorted(TIPI))})")
    ora = adesso()
    eid = re.sub(r"\D", "", ora[:19]) + "-" + rep
    data = {"video": vid, "chi": rep, "tipo": tipo, "testo": testo, "ora": ora}
    if extra: data.update(extra)
    return {"slug": SLUG, "ops": [{"op": "set", "path": f"eventi/{eid}", "data": data}]}


def op_ora(vid, rep, attivita, passi):
    lista = []
    for p in passi:
        t, _, s = p.partition("|")
        lista.append({"t": t.strip(), "stato": STATI.get(s.strip().lower(), "da_fare")})
    data = {"ora": {"reparto": rep, "attivita": attivita, "passi": lista, "dal": adesso()}, "aggiornato": adesso()}
    if rep == "-":
        data["ora"] = {"reparto": "", "attivita": "", "passi": [], "dal": adesso()}
    return {"slug": SLUG, "ops": [{"op": "merge", "path": f"video/{vid}", "data": data}]}


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    if a[0] == "evento":
        vid, rep, tipo, testo = a[1:5]
        extra = {}
        for kv in a[5:]:
            k, _, v = kv.partition("=")
            extra[k] = int(v) if v.isdigit() else v
        out = op_evento(vid, rep, tipo, testo, extra)
    elif a[0] == "ora":
        out = op_ora(a[1], a[2], a[3] if len(a) > 3 else "", a[4:])
    else:
        out = op_video(a[0])
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
