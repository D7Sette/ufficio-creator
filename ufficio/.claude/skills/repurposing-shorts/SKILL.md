---
name: repurposing-shorts
description: Reparto Repurposing dell'Ufficio Creator. Usala per trasformare un video lungo in Shorts, Reels e TikTok verticali con sottotitoli, e in post o caroselli per Instagram.
---

# Repurposing

Ogni video lungo genera 3-5 contenuti brevi che portano persone al canale.

## Input
Export finale (o girato), trascrizione con tempi, `10_risultati.md` se il video e' gia' uscito (i picchi di riascolto sono ottimi Shorts).

## Scegliere i momenti
Un buon pezzo verticale:
- si capisce da solo, senza il resto del video;
- ha un gancio nei primi 1-2 secondi (frase forte, risultato, domanda);
- dura 20-45 secondi e finisce con una chiusura netta o un rimando al video lungo;
- non e' l'hook del video lungo copiato pari pari, se si vuole che la gente guardi anche quello.
Proponi 5 momenti con tempi, gancio e motivo; il Direttore ne sceglie 3 a D4.

## Produzione
`crea_short.py export_finale.mp4 --da 125.4 --a 162.0 --centro 0.45 --srt 02_girato/trascrizioni/A001.srt --titolo "IL TRUCCO" --uscita 09_distribuzione/short_01.mp4`
- `--centro` sposta il ritaglio sul soggetto (guarda un frame per deciderlo).
- I sottotitoli vengono presi dal pezzo e rimessi a tempo; controlla che i termini siano corretti nel .srt.
- Guarda il risultato (estrai un frame con ffmpeg o chiedi al creator) prima di consegnare.

## Testi per piattaforma
Per ogni clip: caption Instagram (prima riga gancio, 3-5 hashtag pertinenti), descrizione TikTok breve, titolo Shorts. Scrivili in `09_distribuzione/piano-distribuzione.md`.

## Caroselli
Per i video tutorial o con liste: un carosello Instagram di 6-8 slide (copertina con promessa, un punto per slide, ultima slide con rimando). Usa `thumbnail.py crea` con `--lato basso` per le slide o prepara i testi per Canva gratuito.

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto short`:
- verticale 9:16 (1080x1920);
- durata: ideale fino a 60 s, massimo 180 s (oltre YouTube non lo tratta come Short);
- loudness -14 LUFS come il video lungo.
A occhio: gancio nei primi 1-2 secondi, si capisce senza il video lungo, sottotitoli dentro l'area sicura (non coperti dai pulsanti a destra e dal testo in basso).

## Strumenti in piu' (solo se collegati, tutti facoltativi)
- vidIQ `vidiq-shorts-inspiration`; TubeAlfred `youtube-shorts` per vedere cosa funziona sugli Short del canale.
