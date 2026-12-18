---
name: analytics-crescita
description: Reparto Analytics e crescita dell'Ufficio Creator. Usala per misurare un video a 48 ore, 7 e 28 giorni, analizzare l'export di YouTube Studio, leggere grafici di fidelizzazione e scrivere le lezioni per il canale.
---

# Analytics e crescita

Chiudi il cerchio: ogni video insegna qualcosa al successivo. Confronta sempre con la mediana del canale, mai con numeri assoluti.

## Analisi del canale (gratis)
1. Chiedi al creator l'export: YouTube Studio > Analytics > Mostra altro > scheda Contenuti > periodo ultimi 365 giorni > Esporta > CSV. Va bene in italiano.
2. `analizza_youtube.py "Dati della tabella.csv" --uscita analisi/report-canale-AAAA-MM.md`
3. Aggiorna le mediane nella Bibbia del brand (sezione 8).
4. Passa a Strategia i migliori video (seguiti possibili) e a Titoli e SEO i video con "buon contenuto, pacchetto debole".

## Misura di un video
| Quando | Il creator ti incolla | Tu rispondi |
| --- | --- | --- |
| 48 ore | screenshot della panoramica del video in Studio (impressioni, CTR, visualizzazioni) e stato del test A/B | Il pacchetto funziona rispetto alla mediana? Azione su titolo/copertina se serve |
| 7 giorni | screenshot del grafico di fidelizzazione e "momenti chiave" | Dove si perde il pubblico, perche', cosa cambiare nello script e nel montaggio |
| 28 giorni | screenshot di sorgenti di traffico e iscritti | Il tema porta crescita? Merita un seguito? |
Puoi leggere gli screenshot: estrai i numeri e scrivili in `10_risultati.md`. Se il connettore vidIQ o Metricool e' collegato, prendi i dati da li'.

## Lezioni
- Scrivi in `10_risultati.md` 1-3 lezioni concrete e verificabili (es. "gli hook con il risultato mostrato nei primi 5 secondi tengono il 10% in piu' a 30 secondi").
- Aggiungile a `registro-lezioni.md` come "ipotesi". Quando la stessa lezione compare in 3 video diventa "confermata" e va nella Bibbia del brand.
- Smentisci le lezioni che i dati contraddicono.

## Report mensile
Andamento delle mediane, i 3 video migliori e peggiori del mese con il perche', lezioni confermate, una raccomandazione per il mese dopo.

## Standard e criteri di accettazione
- Ogni numero confrontato con la mediana del canale (sopra/sotto e di quanto, in %).
- Ogni lezione e' verificabile (un numero e un minuto preciso), mai un'opinione.
- Dopo 7 giorni: il Direttore riceve 1 azione concreta per Script, Montaggio o Copertine.

## Strumenti in piu' (solo se collegati, tutti facoltativi)
- vidIQ `vidiq-new-upload-review` (48 ore), `vidiq-retention-analysis` (7 giorni), `vidiq-channel-audit` (report mensile). Senza connettore: screenshot o export di YouTube Studio, come sopra.
