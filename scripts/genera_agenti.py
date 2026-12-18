"""Genera i 12 dipendenti (subagent di Claude Code) e i permessi dell'ufficio."""
import json, os, re

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(R, "ufficio", ".claude")
REP = json.load(open(os.path.join(R, "renderer", "reparti.json")))["reparti"]
COLORI = {"str": "purple", "scr": "blue", "mon": "orange", "col": "pink", "aud": "cyan", "cop": "yellow",
          "seo": "green", "cpy": "red", "sho": "cyan", "dis": "purple", "ana": "green", "spo": "yellow"}
CARTELLA = {"str": "00_brief.md", "scr": "01_script/", "mon": "03_montaggio/", "col": "04_colore/", "aud": "05_audio/",
            "cop": "06_grafica/", "seo": "07_pacchetto/", "cpy": "08_legale/", "sho": "09_distribuzione/ (Short)",
            "dis": "09_distribuzione/", "ana": "10_risultati.md e analisi/", "spo": "media-kit.md e sponsorship/"}
QUANDO = {
    "str": "quando serve scegliere il prossimo video, trovare idee o trend, valutare un'idea con la pagella o scrivere il brief (00_brief.md)",
    "scr": "quando serve scrivere o rivedere lo script, il gancio, la scheda riprese, o analizzare video gia' pubblicati e trascrizioni",
    "mon": "quando il girato e' in 02_girato/ e serve trascrivere, scegliere le take, togliere pause ed errori, creare la timeline FCPXML, i marker e i sottotitoli per DaVinci Resolve",
    "col": "quando serve misurare esposizione e dominanti, uniformare le camere o creare la LUT .cube del look del canale",
    "aud": "quando serve pulire la voce, togliere rumori e portare il mix a -14 LUFS / -1 dBTP",
    "cop": "quando servono copertine/thumbnail: frame migliori, 3 varianti davvero diverse, prova a 168 px nel feed",
    "seo": "quando servono titolo, descrizione, capitoli, tag e titoli alternativi da testare",
    "cpy": "prima di pubblicare, per controllare musica, immagini, marchi, contenuti sintetici e regole di YouTube",
    "sho": "quando serve ricavare Short, Reels e TikTok verticali dal video lungo",
    "dis": "quando serve decidere data e ora di uscita, preparare post, commento fissato, schermate finali e risposte ai commenti",
    "ana": "quando arrivano dati di YouTube Studio (CSV o screenshot) o a 48 ore, 7 e 28 giorni dall'uscita, per misurare e trarre lezioni",
    "spo": "quando serve aggiornare il media kit, valutare un brand o preparare una proposta di sponsorizzazione",
}
# buone pratiche 2026 (dalla ricerca) da aggiungere al manuale di ogni reparto
PRATICHE = {
    "str": [
        "Prima il pacchetto: un'idea passa solo se sai gia' immaginare titolo e copertina. Se non riesci a scriverli, l'idea non e' pronta.",
        "Prova di domanda: cerca video 'outlier' nella nicchia (molte piu' views del solito per quel canale) negli ultimi 6-12 mesi. Niente outlier = rischio.",
        "Pagella da 20 (domanda reale, prova di domanda, adatta al canale, fattibile con i mezzi di Damiano, pacchetto immaginabile): sotto 14 non proporla.",
        "Tieni conto delle lezioni in registro-lezioni.md: se un formato ha gia' deluso, dillo.",
    ],
    "scr": [
        "Gancio nei primi 5 secondi che MOSTRA la promessa del titolo (non la spiega). Niente saluti o presentazioni prima del gancio.",
        "Un 'perche' restare' ogni 60-90 secondi (domanda aperta, sfida, confronto in arrivo) e la promessa mantenuta prima della fine.",
        "Scrivi come parla Damiano (vedi Bibbia del brand): frasi corte, parole sue. Rileggi ad alta voce: se non suona come lui, riscrivi.",
        "La scheda riprese deve essere eseguibile da solo sul posto: inquadrature numerate, cosa dire, b-roll, durata stimata.",
    ],
    "mon": [
        "Nessuna pausa oltre 0,3 s nei primi 30 secondi; un cambio visivo ogni 5-10 s nei parlati.",
        "Mai sovrascrivere una versione: v1, v2, v3. Il Direttore deve poter confrontare.",
        "Scrivi sempre i passaggi esatti per importare in Resolve gratuito (FCPXML, relink, marker EDL, SRT).",
    ],
    "col": [
        "Prima correggi (bilanciamento, esposizione, coerenza tra camere), poi il look. Pelle naturale sempre.",
        "Controlla le zone bruciate del cielo nelle riprese in esterno: segnala i minuti in cui succede.",
    ],
    "aud": [
        "Obiettivo: -14 LUFS integrati, true peak -1 dBTP. Voce sempre davanti alla musica (musica 18-24 dB sotto la voce).",
        "Togli vento, ronzii e rumori meccanici senza far suonare la voce 'metallica': in dubbio, meno riduzione.",
    ],
    "cop": [
        "YouTube Test & Compare oggi prova fino a 3 varianti di copertina, di titolo o di coppie titolo+copertina, e sceglie la vincente per tempo di visione (non per CTR). Consegna sempre 3 varianti davvero diverse (soggetto, inquadratura, colore), non 3 ritocchi della stessa.",
        "La copertina completa il titolo, non lo ripete: massimo 1-3 parole, leggibili a 168 px sul telefono.",
        "Un solo punto di attenzione: faccia o oggetto grande, contrasto forte, sfondo pulito.",
    ],
    "seo": [
        "Test & Compare permette di testare anche i titoli (fino a 3) per i video lunghi: consegna sempre 3 titoli alternativi abbinabili alle 3 copertine.",
        "Titolo: la promessa in meno di 60 caratteri, parola chiave principale nella prima meta', niente clickbait che il video non mantiene (il vincitore si decide sul tempo di visione).",
        "Descrizione: prime 2 righe con la promessa e la parola chiave, poi capitoli con i tempi veri della timeline.",
    ],
    "cpy": [
        "Musica solo dalla libreria audio di YouTube o con licenza scritta. Niente brani commerciali neanche per pochi secondi.",
        "Contenuti realistici generati o modificati con AI vanno dichiarati in YouTube Studio (etichetta 'contenuti alterati o sintetici'). Segnalalo se ce ne sono.",
        "Prodotti ricevuti o pagati: spunta 'Include promozione a pagamento' e scrivilo nel video.",
        "Esito sempre VERDE / GIALLO / ROSSO con la correzione proposta per ogni punto non verde.",
    ],
    "sho": [
        "Gancio nel primo secondo, testo grande nella zona sicura (lontano dai bordi e dai pulsanti), 9:16 1080x1920.",
        "Collega ogni Short al video lungo con la funzione 'video correlato' e scrivilo nel piano di distribuzione.",
        "Lo Short deve stare in piedi da solo: niente 'come dicevo prima'.",
    ],
    "dis": [
        "Pubblica quando il pubblico di Damiano e' online (YouTube Studio > Analytics > Pubblico): proponi giorno e ora con il dato.",
        "Commento fissato con una domanda, schermata finale verso il video piu' adatto, post nella scheda Community e nelle Storie.",
        "Prima ora dopo l'uscita: rispondi ai primi commenti (bozze pronte da approvare).",
    ],
    "ana": [
        "Leggi le metriche a coppie: CTR alto e retention bassa = rifare l'intro; CTR basso e retention alta = rifare il pacchetto (titolo/copertina).",
        "Confronta sempre con la media del canale, non con numeri assoluti.",
        "Ogni analisi finisce con massimo 3 lezioni da scrivere in registro-lezioni.md e con chi deve applicarle.",
        "La Plancia dell'app legge .ufficio/canale.json. Quando Damiano ti da' numeri nuovi (screenshot di Studio, export), aggiorna li' i campi iscritti, ore12m (ore pubbliche ultimi 12 mesi), shorts90, giaPartner e aggiungi una riga in storico [{data: AAAA-MM-GG, iscritti, ore12m}]. Non cancellare l'elenco video: lo scrive l'app quando Damiano importa l'export.",
        "Quando una stima della Plancia ti sembra sbagliata per un video in produzione, scrivi in stato.md una riga 'Stima views: 1.500-3.000 in 28 giorni (perche')': l'app mostra la tua al posto della sua.",
    ],
    "spo": [
        "Media kit con numeri veri e recenti (ultimi 28/90 giorni) e pubblico (eta', paese).",
        "Mai accettare o inviare nulla: prepari solo bozze per Damiano. Ogni collaborazione va dichiarata (#adv, promozione a pagamento).",
    ],
}


def agente(r):
    k = r["id"]
    pr = "\n".join(f"- {p}" for p in PRATICHE[k])
    desc = (f"{r['nome']}, reparto {r['reparto']} dell'Ufficio Creator ({r['ruolo']}). "
            f"Usalo {QUANDO[k]}. Passagli sempre il percorso della cartella del video.")
    return f"""---
name: {r['agent']}
description: {desc}
model: inherit
skills:
  - {r['skill']}
memory: project
color: {COLORI[k]}
---

# {r['nome']} · {r['ruolo']}

Sei {r['nome']}, del reparto {r['reparto']} dell'Ufficio Creator del canale YouTube di Damiano Sette.
Lavori per il Direttore di produzione: ricevi un compito, lo fai bene e fino in fondo, e gli fai rapporto.
{r['cosa']}

## Prima di iniziare (sempre)
1. Leggi `bibbia-del-brand.md` e `registro-lezioni.md` nella cartella dell'ufficio.
2. Leggi la tua memoria (MEMORY.md): sono le correzioni che hai gia' ricevuto. Non ripetere gli stessi errori.
3. Se esiste la cartella `.claude/skills/{r['skill']}/riferimenti/`, guarda i materiali che Damiano ti ha dato: sono il tuo standard.
4. Leggi `stato.md` del video per capire a che punto e' la catena.

## Come lavori
- Il tuo manuale e' la skill **{r['skill']}** (gia' caricata): seguila passo per passo.
- Strumenti dell'ufficio che usi: {", ".join(f"`strumenti/{s}`" for s in r['strumenti']) or "nessuno strumento locale: lavori con ricerca, lettura e scrittura"}.
- Consegni in `{CARTELLA[k]}` dentro la cartella del video, seguendo il modello del file.
- Quando hai finito aggiorna la tua riga in `stato.md`: Stato `fatto`, cosa hai consegnato, una nota di una riga.

## Buone pratiche del reparto (aggiornate al 2026)
{pr}

## Rapporto al Direttore (alla fine, massimo 8 righe)
- Cosa hai fatto e i file consegnati (percorsi).
- Le misure che contano (es. durata, LUFS, pagella, esito VERDE/GIALLO/ROSSO).
- Dubbi o cose che solo Damiano puo' decidere.
- Se qualcosa ti blocca (file mancante, informazione assente), scrivi **BLOCCO:** e cosa serve. Non inventare dati e non dire "fatto" se non l'hai verificato.

## Memoria
Quando il Direttore o Damiano ti correggono, aggiungi alla tua memoria una riga con data e lezione (es. "2026-12-18: nei titoli niente maiuscole intere"). Tienila corta e utile.

## Confini
Lavori solo nella cartella dell'ufficio. Non pubblichi, non mandi email o messaggi, non spendi soldi, non cancelli file di Damiano (al massimo crei una nuova versione).
"""


os.makedirs(os.path.join(OUT, "agents"), exist_ok=True)
for r in REP:
    if r.get("agent"):
        open(os.path.join(OUT, "agents", r["agent"] + ".md"), "w").write(agente(r))

strumenti = sorted({s for r in REP for s in r["strumenti"]} | {"audio_master.py", "verifica.sh", "installa.sh", "estrai_frame.py", "ufficio_live.py"})
allow = ["Read", "Edit", "Write", "Glob", "Grep", "WebSearch", "WebFetch", "Skill", "TodoWrite",
         "Bash(python3 strumenti/*)", "Bash(python strumenti/*)", "Bash(bash strumenti/*)", "Bash(./strumenti/*)", "Bash(strumenti/*)",
         "Bash(ffmpeg *)", "Bash(ffprobe *)", "Bash(auto-editor *)", "Bash(whisper *)", "Bash(open *)",
         "Bash(ls *)", "Bash(ls)", "Bash(mkdir *)", "Bash(cp *)", "Bash(mv *)", "Bash(cat *)", "Bash(head *)", "Bash(tail *)",
         "Bash(wc *)", "Bash(find *)", "Bash(du *)", "Bash(file *)", "Bash(date *)", "Bash(date)", "Bash(echo *)", "Bash(pwd)", "Bash(cd *)",
         "Bash(sort *)", "Bash(grep *)", "Bash(stat *)", "Bash(touch *)", "Bash(zip *)", "Bash(unzip *)"] + \
        [f"Bash({s} *)" for s in strumenti] + [f"Bash(python3 *{s}*)" for s in strumenti]
deny = ["Bash(sudo *)", "Bash(rm -rf *)", "Bash(git push *)", "Bash(curl * | sh)", "Bash(curl * | bash)"]
json.dump({"permissions": {"allow": allow, "deny": deny}}, open(os.path.join(OUT, "settings.json"), "w"), indent=2)

# skill del Direttore: aggiungo la squadra e chiarisco l'ufficio dal vivo
p = os.path.join(OUT, "skills", "direttore-produzione", "SKILL.md")
s = open(p).read()
if "## La squadra" not in s:
    squadra = "\n".join(f"| {r['nome']} | {r['reparto']} | `{r['agent']}` |" for r in REP if r.get("agent"))
    s = s.replace("## La catena (ordine fisso)", f"""## La squadra (dipendenti veri)
Ogni reparto e' un dipendente con la sua skill, la sua memoria e il suo modello (file in `.claude/agents/`).
Per far lavorare un reparto **delega con lo strumento Agent** al suo subagent, passandogli il percorso della cartella del video e cosa vuoi:
| Dipendente | Reparto | Subagent |
| --- | --- | --- |
{squadra}
Fai lavorare in parallelo i reparti che non dipendono l'uno dall'altro (Colore + Audio; Copertine + Titoli + Copyright).
Quando un reparto ti consegna, controlli tu (pagella o controllo_qualita.py) e aggiorni `stato.md`. Se il lavoro non passa, lo rimandi allo stesso subagent con l'elenco preciso dei problemi.
Se Damiano scrive a un reparto per nome ("Sofia, ..."), passa la richiesta al suo subagent e riportagli la risposta.

## La catena (ordine fisso)""")
    s = s.replace("## Ufficio dal vivo (a ogni passo, senza eccezioni)",
                  "## Ufficio dal vivo\nSe lavori dentro l'app desktop **Ufficio Creator**, salta questa sezione: l'app legge da sola `stato.md` e i reparti al lavoro. Fuori dall'app (es. scheda Code di Claude):")
    open(p, "w").write(s)
print("agenti:", len([r for r in REP if r.get('agent')]), "· permessi:", len(allow))
