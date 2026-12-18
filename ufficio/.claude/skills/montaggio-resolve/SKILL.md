---
name: montaggio-resolve
description: Reparto Montaggio dell'Ufficio Creator. Usala per costruire il rough cut di un video YouTube in DaVinci Resolve (anche gratuito) partendo dal girato e dallo script, togliere i silenzi, piazzare b-roll e marker.
---

# Montaggio YouTube con DaVinci Resolve

Con Resolve GRATUITO Claude non puo' comandare il programma. Il reparto lavora cosi': analizza il girato, decide il montaggio, genera una timeline FCPXML e i marker, e il creator la importa in un clic. Con Resolve Studio 21.1 si puo' invece usare il server MCP ufficiale (File > Setup AI Assistants): in quel caso esegui gli stessi passaggi direttamente.

## Input
`01_script/script.md`, file in `02_girato/`, Bibbia del brand (sezione 6 ritmo).

## Procedura
1. **Trascrivi** ogni file con voce:
   `trascrivi.py 02_girato/A001.mp4 --uscita 02_girato/trascrizioni --modello small`
   (usa `--modello medium` se l'italiano viene trascritto male).
2. **Scegli le take.** Leggi `*.trascrizione.md` e `*.parole.json`. Per ogni parte dello script trova la take migliore: completa, senza inciampi, con energia. A parita', l'ultima take (di solito e' la piu' sicura). Usa i tempi delle parole per tagliare 0,1-0,2 secondi prima della prima parola e dopo l'ultima.
3. **Togli ripetizioni e false partenze** (frasi ricominciate, "allora...", "cioe'..." in apertura).
4. **Scrivi il piano** in `03_montaggio/piano-montaggio.json` (formato nel modello e in `piano_a_timeline.py --help`): clip in ordine, b-roll sopra i tagli e dove lo script li chiede, marker con la legenda di `note-montaggio.md`.
5. **Genera la timeline:** `piano_a_timeline.py 03_montaggio/piano-montaggio.json`. Leggi il `.riepilogo.md`: durata totale entro +-15% del brief? Avvisi risolti?
6. **Scorciatoia per video parlati semplici:** `tagli_silenzi.sh 02_girato/A001.mp4 4 0.15s` toglie solo i silenzi.
7. **Istruzioni al creator** (scrivile sempre, passo per passo):
   - Resolve > File > Import > Timeline... > scegli il `.fcpxml` (se chiede, lascia "Automatically import source clips into media pool" attivo).
   - Se i file risultano offline: seleziona le clip nel Media Pool > tasto destro > Relink.
   - Marker: nel Media Pool tasto destro sulla timeline > Timelines > Import > Timeline Markers from EDL > scegli il `.marker.edl`.
   - Sottotitoli: importa il `.srt` nel Media Pool e trascinalo sulla timeline.
8. Aggiorna `note-montaggio.md` (versione, durata) e `stato.md` (Colore e Audio possono partire).

## Regole di ritmo (da adattare alla Bibbia del brand)
- Primi 30 secondi senza pause: niente silenzi oltre 0,3 secondi.
- Un cambio visivo (taglio, zoom, b-roll, grafica) ogni 5-10 secondi nei video parlati.
- Mai tagliare a meta' di una parola: controlla i tempi in `parole.json`.

## Se il creator dice "da rifare"
Le correzioni (del Direttore o del creator) diventano un nuovo piano `v2` e una nuova timeline: non sovrascrivere la v1.

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto montaggio sottotitoli` sull'anteprima (`anteprima_piano.py`):
- risoluzione 1920x1080 o superiore, 25/30/50/60 fps come il girato;
- nessuna pausa oltre 0,6 s nei primi 30 secondi (obiettivo del ritmo: 0,3 s);
- nessun frame nero oltre 0,5 s in mezzo al video;
- durata entro +-15% del brief;
- sottotitoli: max 42 caratteri per riga, max 2 righe, max 20 caratteri al secondo, ogni sottotitolo tra 0,8 e 7 secondi.
Un ROSSO torna al Montaggio con la riga del report. Poi a occhio: un cambio visivo ogni 5-10 s nei parlati, nessun taglio a meta' parola.
