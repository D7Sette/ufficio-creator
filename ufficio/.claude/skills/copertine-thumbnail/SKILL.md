---
name: copertine-thumbnail
description: Reparto Copertine dell'Ufficio Creator. Usala per ideare e creare le thumbnail YouTube con il metodo del canale (immagini semi-realistiche fatte con Gemini in 3 passaggi, poi ritocco e varianti per Test & Compare).
---

# Copertine e grafica

Lo stile del canale e' la copertina **semi-realistica**: una scena che sembra una foto vera ma piu' bella del vero, con il creator vero in primo piano, attrezzatura vera e un concetto che si capisce in 1 secondo da telefono. Le immagini si fanno con **Gemini** (gratis, nel browser, con l'account Google del canale), il ritocco con `thumbnail.py ritocco`.

## Input
`00_brief.md`, `01_script/script.md`, titolo scelto o in lavorazione, girato, Bibbia del brand (sezione 5 e scheda "Dettagli veri per le copertine").

## 1. Il concetto (prima di aprire Gemini)
Scrivi in `06_grafica/brief-copertine.md` UNA idea forte, non tre colori della stessa:
- **Prima / dopo diviso in due** (il piu' forte per trasformazioni): sinistra = prima, colori freddi e spenti, si deve capire il problema (es. trail abbandonato: tronchi e foglie in mezzo); destra = dopo, luce calda, risultato pulito. Il creator al centro, a cavallo delle due meta'.
- **POV frontale impattante**: grandangolo davanti al soggetto (es. dal manubrio), il creator in primo piano che guarda in camera, la scena dietro. E' la prospettiva della miniatura della Val di Sole: usala come riferimento di inquadratura.
- **Momento d'azione esagerato**: il salto o il gesto piu' spettacolare del video, ripreso dal basso, controluce.
Il concetto promette solo cio' che il video mantiene. Il titolo e la copertina si completano, non si ripetono.

## 2. I dettagli veri (lista di controllo)
Prima di scrivere i prompt, copia dalla Bibbia del brand la scheda "Dettagli veri per le copertine" (bici, sospensioni, casco, dove sta la GoPro, abbigliamento) e guarda 2-3 frame del video (`estrai_frame.py`) per luce, posto e vestiti di quel giorno. Ogni dettaglio sbagliato si nota e fa sembrare la copertina finta: es. la forcella e' a **piastra singola** (Fox 38), non a doppia piastra; la GoPro e' **sotto** l'aletta del casco, non sopra.

## 3. Gemini in 3 passaggi (sempre nella stessa chat)
Gemini lavora meglio separando le parti, e non accetta di "mettere un volto reale" partendo da zero: per questo il volto si passa con **foto di riferimento caricate nella stessa chat** (2-3 foto nitide del creator, frontali, buona luce; prese da un video o dal telefono). Di' sempre a Gemini che i pezzi verranno uniti dopo.

**Passaggio 1, solo lo sfondo.** Modello:
> Crea un'immagine semi-realistica 16:9 per una miniatura YouTube. SOLO SFONDO, senza persone: [scena precisa, es. un trail di mountain bike nel bosco in autunno visto frontalmente, diviso a meta': a sinistra abbandonato con tronchi caduti, rami e foglie in mezzo, luce fredda e spenta; a destra lo stesso trail pulito e curato con luce calda del tramonto]. Prospettiva [frontale grandangolo, dal basso]. Lascia libero il centro: in un secondo passaggio ci metteremo il soggetto in primo piano e uniremo le due immagini. Stile fotografico, colori ricchi, contrasto alto, niente testo.

**Passaggio 2, solo il soggetto.** Carica nella chat le foto di riferimento del volto (e, se serve, la miniatura da cui prendere l'inquadratura). Modello:
> Ora crea SOLO il soggetto, su sfondo neutro, che poi uniremo allo sfondo di prima. E' la persona delle foto che ti ho caricato: stesso viso, stessi lineamenti, stessa barba e capelli. [Azione e inquadratura, es. in sella verso la camera, POV frontale grandangolo dal manubrio, guarda in camera con espressione decisa]. Attrezzatura esatta: [dalla scheda dei dettagli veri, es. bici Lapierre Spicy Team rossa, forcella Fox 38 Kashima a piastra singola, ammortizzatore Fox DHX2 a molla, casco aperto MET Terranova nero con bordo giallo fluo, GoPro HERO12 Black montata SOTTO l'aletta del casco]. Luce coerente con lo sfondo: [direzione e colore]. Stile semi-realistico come lo sfondo.

**Passaggio 3, l'unione.** Modello:
> Unisci il soggetto e lo sfondo che hai creato: il soggetto in primo piano al centro, grande, che occupa circa meta' dell'altezza, integrato nella luce della scena (ombre, riflessi, colore della luce) come se fosse stato fotografato li'. Non cambiare il viso ne' l'attrezzatura. Formato 16:9, niente testo: le scritte le aggiungo io dopo.

Se Gemini ridà la stessa immagine dopo una richiesta di modifica, non insistere: fai la modifica nel ritocco (passo 5). Se il viso non somiglia, carica foto piu' nitide e rigenera solo il passaggio 2, poi il 3.

Chi lo fa: se hai il browser o il controllo del computer, apri tu Gemini con l'account del canale e segui i passaggi; altrimenti prepara i 3 prompt compilati in `brief-copertine.md` e chiedi al creator di incollarli e scaricare l'immagine finale in `06_grafica/gemini/`.

## 4. Controllo prima del ritocco
Guarda l'immagine (leggila) e verifica punto per punto la scheda dei dettagli veri, il viso, le mani, le ruote e il testo spurio. Un errore = si rigenera, non si nasconde.

## 5. Ritocco e varianti
`python strumenti/thumbnail.py ritocco --immagine 06_grafica/gemini/unione.png --split --parole PRIMA DOPO --varianti --uscita 06_grafica/thumb`
- `--split`: sinistra piu' fredda e spenta, destra piu' calda (`--forza-split` per dosarlo).
- `--parole`: una o due parole grandi con contorno nero; con due, la prima va a sinistra in bianco e la seconda a destra in giallo. Con una sola usa `--lato`.
- `--varianti`: crea anche la versione senza scritte, una piu' vivace, una naturale, una piu' vicina (inquadratura stretta sul viso) e una senza split. Tutte in 1920x1080 (`--larghezza 3840` per il 4K) e sotto 2 MB.
Le varianti di colore servono a scegliere la versione migliore di UN concetto. Per Test & Compare servono 3 concetti diversi (es. prima/dopo, POV frontale, azione dal basso): ripeti i passaggi 3-5 per ogni concetto.

## 6. Confronto e consegna
`thumbnail.py confronta 06_grafica/thumb_A.jpg 06_grafica/thumb_B.jpg 06_grafica/thumb_C.jpg --titoli "..." "..." "..." --uscita 06_grafica/confronto.png`
Consegna le 3 al Direttore (decisione D4): la principale va nella revisione finale, le altre due nel Test & Compare di YouTube (vince per tempo di visione, non per clic).

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto copertine`:
- 16:9, 1920x1080 consigliato (1280x720 minimo), .jpg sotto 2 MB;
- leggibile a 168x94 px (miniatura del telefono): contrasto >= 0,19;
- le 3 copertine di Test & Compare devono essere davvero diverse (differenza >= 12): tre concetti, non tre colori.
Poi a occhio, con `confronta` (tema chiaro e scuro): si capisce in 1 secondo? Il viso e' riconoscibile? I dettagli veri (bici, forcella, casco, GoPro) sono giusti?

## Strumenti in piu' (solo se collegati, tutti facoltativi)
- vidIQ `vidiq-packaging-studio` per idee di titolo e copertina e `vidiq-packaging-comparison` per confrontare le 3 coppie titolo+copertina prima del test.

## Regole
- Una o due parole, mai la ripetizione del titolo. Bianco o giallo con contorno nero spesso.
- Un solo punto focale: il creator grande e leggibile, occhi visibili, espressione vera.
- Volto sempre del creator, mai di un'altra persona. Se Gemini rifiuta, servono le foto di riferimento nella stessa chat.
- Attrezzatura e luoghi veri: niente pezzi inventati.
- Ispirarsi a formati che funzionano (es. le miniature divise in due prima/dopo) va bene; copiare la miniatura di un altro canale no.
- Formato finale 1920x1080 (minimo 1280x720), .jpg sotto 2 MB. YouTube oggi accetta fino a 3840x2160 e 50 MB, ma 2 MB resta il limite sicuro per tutte le piattaforme.
- Metodo alternativo se Gemini non e' disponibile: `thumbnail.py crea` su un frame del video con il soggetto scontornato (Anteprima > Strumenti > Rimuovi sfondo).
