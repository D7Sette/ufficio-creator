---
name: audio-mix
description: Reparto Audio dell'Ufficio Creator. Usala per pulire e normalizzare la voce, scegliere musiche con licenza, impostare il mix e controllare la loudness finale per YouTube, Reels e TikTok.
---

# Audio

La gente perdona un'immagine media, non un audio brutto. Voce chiara, livelli costanti, musica che non copre.

## Procedura
1. **Voce:** `audio_master.py 02_girato/A001.mp4 --uscita 05_audio/voce_A001.wav --rumore leggero`
   (taglio bassi, riduzione rumore, de-esser, compressione, -14 LUFS, picco -1 dBTP). Rumore forte di fondo: `--rumore medio` o `forte`, ma ascolta che la voce non diventi metallica.
2. **In Resolve (Fairlight o Edit):** importa il WAV, mettilo sotto la clip video, collegalo (seleziona entrambi > Link Clips) e silenzia l'audio originale della camera. Se si preferisce lavorare in Resolve: Fairlight > Mixer > Dynamics sulla traccia voce.
3. **Musica:** solo brani della Libreria audio di YouTube Studio o con licenza scritta che consente uso commerciale e monetizzazione. Volume tra -20 e -28 dB sotto la voce durante il parlato, piu' alto solo nelle pause e nelle transizioni. Annota ogni brano in `05_audio/note-audio.md` con il link alla licenza: Copyright lo verifica.
4. **Effetti sonori** (whoosh, pop, click) solo da librerie gratuite con licenza chiara; volume basso, servono a sottolineare tagli e grafiche.
5. **Controllo finale sull'export:** `audio_master.py export_finale.mp4 --misura`. Deve dire "OK per la pubblicazione" (-14 LUFS +-1, picco sotto -1 dBTP).

## Controlli all'ascolto (il creator, in cuffia)
- Nessuna parola coperta dalla musica.
- Nessun "pop" ai tagli (in Resolve: dissolvenze audio di 2-4 fotogrammi sui tagli).
- Volume costante tra i capitoli.

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto audio` sull'export:
- loudness integrata -14 LUFS (verde entro +-1, giallo entro +-2, rosso oltre);
- picco reale (true peak) sotto -1 dBTP;
- range di loudness (LRA) sotto 11 LU: la voce non deve salire e scendere;
- musica sotto la voce tra -20 e -28 dB durante il parlato;
- ogni brano con licenza linkata in `05_audio/note-audio.md`.
