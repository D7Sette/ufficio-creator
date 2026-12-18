---
name: titoli-seo-ctr
description: Reparto Titoli, SEO e CTR dell'Ufficio Creator. Usala per scrivere titoli da testare, descrizione, capitoli, tag, sottotitoli e impostazioni di pubblicazione di un video YouTube, o per riscrivere il pacchetto di un video con CTR basso.
---

# Titoli, SEO e CTR

Il pacchetto (titolo + copertina) decide se il video viene cliccato; la SEO aiuta a farlo trovare nel tempo.

## Input
Brief, script, montaggio finale (per i capitoli), 3 copertine, trascrizione finale.

## Titoli
1. Scrivi 10 titoli in stili diversi: risultato, curiosita', confronto, errore, numero, domanda, sfida.
2. Filtra: la promessa e' vera? Si capisce senza la copertina? La parola chiave principale e' nelle prime parole? Sta sotto i 60 caratteri circa (oltre rischia il taglio su telefono)?
3. Scegline 3 e abbinali alle copertine: titolo e copertina si completano, non si ripetono.
4. Il test si fa con **Test & Compare** di YouTube Studio (da computer): fino a 3 varianti; vince quella con piu' tempo di visione, non quella con piu' clic; dura da pochi giorni a 2 settimane; non vale per gli Shorts.

## Descrizione
- Prime 2 righe: cosa ottiene chi guarda, con la parola chiave in modo naturale.
- Capitoli: il primo a 00:00, almeno 3, ciascuno di almeno 10 secondi, titoli brevi e descrittivi (servono anche alla ricerca).
- Link utili, crediti musicali richiesti dalle licenze, dichiarazione sponsor se presente.

## Parole chiave e tag
Parola chiave principale + 3-5 secondarie, prese dall'autocompletamento di YouTube e dal brief. I tag contano poco: servono per errori di battitura e varianti.

## Sottotitoli
Carica il `.srt` corretto (da `trascrivi.py`, poi rivisto a mano per nomi e termini tecnici): aiutano accessibilita' e comprensione del contenuto.

## Impostazioni
Compila tutto `07_pacchetto/pacchetto.md`: categoria, lingua, contenuto sintetico realistico (si/no), promozione a pagamento, schermata finale, schede, commento fissato.

## Video con CTR basso (dal report di Analytics)
Se la % vista e' nella media ma il CTR e' sotto, proponi nuovo titolo e nuova copertina e un test con l'attuale come variante A.

## Standard e criteri di accettazione
Misurati in automatico da `python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto pacchetto`:
- titolo: verde fino a 60 caratteri, giallo fino a 70, rosso oltre; la parola forte nei primi 40;
- 3 titoli diversi tra loro (per Test & Compare);
- parola chiave principale nelle prime 2 righe della descrizione e in almeno un titolo;
- capitoli: primo a 00:00, almeno 3, ognuno di almeno 10 secondi, in ordine;
- tag: in tutto sotto 500 caratteri.
Scrivi la parola chiave cosi': `Principale: <parola> · Secondarie: <a>, <b>, <c>`.

## Strumenti in piu' (solo se collegati, tutti facoltativi)
- vidIQ `vidiq-packaging-studio` e `vidiq-packaging-comparison`; TubeAlfred `youtube-keyword-ideas` e `youtube-seo-audit` (per controllare un video gia' pubblicato).
