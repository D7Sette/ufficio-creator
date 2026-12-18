---
name: color-correction
description: Reparto Color correction dell'Ufficio Creator. Usala per controllare esposizione e bilanciamento delle clip, pareggiare le camere, creare o applicare il look (LUT) del canale in DaVinci Resolve.
---

# Color correction

Obiettivo: pelle naturale, clip coerenti tra loro, look riconoscibile del canale. Prima la correzione tecnica, poi il look.

## Input
Clip del girato o export di revisione, Bibbia del brand (sezione 5 look).

## Procedura
1. **Diagnosi:** `analizza_colore.py 02_girato/*.mp4 --uscita 04_colore/report-colore.md`. Leggi il report: esposizione, zone bruciate, neri chiusi, dominanti, differenze tra camere.
2. **Look del canale** (una volta sola, poi si riusa): proponi 2-3 preset di `crea_lut.py` provandoli su un frame reale con `--anteprima`, mostra i confronti al creator, salva i parametri scelti nella Bibbia del brand.
   `crea_lut.py --preset caldo-cinematico --anteprima 06_grafica/frame/frame_01.png --uscita look_canale.cube`
3. **Istruzioni per Resolve** (pagina Color), scritte per clip in base al report:
   - Nodo 1 Bilanciamento: Primaries, contagocce sul bianco o grigio neutro, poi Lift/Gamma/Gain finche' la forma d'onda sta tra 0 e 1023 senza tagli.
   - Nodo 2 Correzioni locali: qualificatore sulla pelle se serve, finestre per cielo o sfondo.
   - Nodo 3 Look: tasto destro > LUTs > look_canale (installazione: Project Settings > Color Management > Open LUT Folder, copia il file, Update Lists).
   - Nodo 4 Vignettatura leggera, se nello stile del canale.
   - Pareggio camere: seleziona la clip di riferimento, poi sulle altre tasto destro > Shot Match to This Clip, e rifinisci a mano.
4. Compila `04_colore/note-colore.md`.

## Controlli
- La pelle sta sulla linea dell'incarnato nel vettorscopio (Skin Tone Indicator).
- Nessun salto di colore tra due inquadrature consecutive.
- Il look non deve mai coprire un problema tecnico non corretto.

## Limiti
In Resolve gratuito alcune funzioni AI (es. Magic Mask, alcune Resolve FX) sono solo in Studio: non proporle come necessarie.

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto colore` (12 frame campione):
- luminosita' media tra 70 e 170 (su 255): ne' scuro ne' slavato;
- pixel bruciati (bianco pieno) sotto il 3% del frame, neri chiusi sotto il 5%;
- saturazione media sotto 0,62 (oltre la pelle diventa arancione);
- nessun salto forte di colore o luce tra due frame vicini della stessa scena.
A occhio: pelle sulla linea dell'incarnato nel vettorscopio, forma d'onda tra 0 e 1023 senza tagli.
