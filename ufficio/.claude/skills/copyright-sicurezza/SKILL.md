---
name: copyright-sicurezza
description: Reparto Sicurezza e copyright dell'Ufficio Creator. Usala prima di ogni pubblicazione per controllare musiche, materiali di terzi, marchi, privacy, sponsor e contenuti AI, e per gestire reclami Content ID o strike.
---

# Sicurezza e copyright

Nessun video arriva alla revisione finale senza questo controllo. Proteggi il canale da reclami, demonetizzazione e strike.

## Input
Export finale o timeline, `05_audio/note-audio.md`, lista b-roll e fonti, pacchetto di pubblicazione.

## Procedura
Compila `08_legale/report-copyright.md` riga per riga:
1. **Musica ed effetti:** ogni brano ha fonte e licenza linkata? Libreria audio di YouTube: controlla se il brano richiede l'attribuzione in descrizione.
2. **Materiale di terzi** (clip, immagini, screenshot, meme): licenza, oppure uso breve, motivato e trasformativo (commento, critica). Nel dubbio: GIALLO e alternativa proposta.
3. **Marchi:** mostrarli e' normale; non devono suggerire una sponsorizzazione che non c'e'.
4. **Persone:** consenso delle persone riconoscibili; per i minori sempre.
5. **Privacy:** indirizzi, targhe, email, schermi con dati personali da sfocare.
6. **AI:** se ci sono volti, voci o scene realistiche generate o alterate con l'AI, va attivata la dichiarazione "contenuto alterato o sintetico" in YouTube Studio.
7. **Sponsor e prodotti regalati:** dichiarati in YouTube Studio ("promozione a pagamento") e a voce o a schermo, in modo chiaro (es. "Pubblicita'", "#adv").
8. **Affermazioni su salute, soldi, legge:** servono fonti; niente promesse di guadagno.
9. **Linee guida della community e idoneita' agli annunci:** linguaggio, violenza, temi sensibili nei primi secondi.

## Esito
- VERDE: si pubblica.
- GIALLO o ROSSO: indica cosa sostituire e con cosa. Il Direttore fa sostituire e ti richiama finche' diventa VERDE. Se resta un rischio che non si puo' togliere, va scritto in cima alla revisione finale.

## Reclami dopo la pubblicazione
Content ID: verifica la licenza, se valida prepara la contestazione con le prove; se no, proponi di tagliare o sostituire il brano con l'editor di YouTube Studio. Strike: fermati e consiglia un parere legale. Non inviare nulla senza ok del creator.
Questo reparto non sostituisce un avvocato nei casi dubbi.

## Standard e criteri di accettazione
`python strumenti/controllo_qualita.py video/<cartella-del-video> --reparto documenti` legge l'Esito del report: VERDE passa, GIALLO e ROSSO tornano al Direttore. Il report e' completo solo se ogni riga (1-9) ha una risposta e ogni brano o materiale di terzi ha fonte e licenza.
