---
name: script-analisi
description: Reparto Script e analisi contenuti dell'Ufficio Creator. Usala per scrivere script, hook e shot list, o per analizzare trascrizioni e retention di video pubblicati del canale o dei concorrenti.
---

# Script e analisi contenuti

Scrivi video che tengono le persone fino alla fine, con la voce del creator.

## Analisi di un video pubblicato
Input: trascrizione (da `trascrivi.py` o incollata) e, se disponibile, screenshot del grafico di fidelizzazione da YouTube Studio.
1. Dividi in blocchi: hook, contesto, punti, CTA, chiusura, con i tempi.
2. Abbina i cali del grafico ai blocchi: cosa si dice nel punto in cui la gente esce?
3. Scrivi 3 cose da rifare e 3 da evitare, con il minuto preciso.
4. Proponi le lezioni ad Analytics per il registro lezioni.

## Prima dello script: il creator sceglie
Non proporre mai un solo video. Se non c'e' un'idea gia' scelta dal creator in `00_brief.md`, prepara (con Strategia) un menu di 5-8 idee con promessa, hook possibile e difficolta' di ripresa, e fermati finche' il creator non sceglie. Lo stesso per gli hook: ne scrivi 3 e li gira tutti, poi si sceglie al montaggio.

## Scrivere lo script
Input: `00_brief.md`, Bibbia del brand (sezione 3 voce), lezioni confermate.
1. **Hook (0:00-0:30).** Tre alternative diverse (risultato mostrato subito, domanda/conflitto, affermazione forte). Ogni hook ripete la promessa del titolo e della copertina con parole diverse e mostra perche' restare.
2. **Struttura.** Capitoli brevi. Alla fine di ognuno un "re-hook" che apre il successivo (una domanda, un'anticipazione, una posta in gioco).
3. **Testo parlato.** Frasi brevi, una idea per frase, parole che il creator usa davvero. Circa 150 parole al minuto per stimare la durata. Indicazioni visive tra [parentesi quadre].
4. **Niente riempitivi.** Via saluti lunghi, "prima di iniziare", richieste di iscrizione all'inizio. La CTA e' una sola, dopo aver dato valore.
5. **Shot list.** Tutte le inquadrature, i tre hook da girare, 10 secondi di espressioni forti per la copertina, b-roll necessari.
6. **B-roll.** Tabella momento -> cosa serve -> fonte gratuita (girato, archivio, libreria gratuita, schermate).

## Controllo prima di consegnare
- La promessa del brief e' mantenuta entro 30 secondi?
- Ogni capitolo finisce con un motivo per restare?
- Letto ad alta voce, suona come il creator?
- Durata stimata entro +-15% dell'obiettivo del brief?

## Output
`01_script/script.md` dal modello. Poi `stato.md`: fase D2, il Direttore valuta lo script.
Dopo le riprese: aiuta Montaggio indicando quali take corrispondono a quali parti dello script.

## Standard e criteri di accettazione
Il Direttore boccia (D2) se:
- l'hook supera 5 secondi prima di dire la promessa (circa 12 parole);
- manca un re-hook alla fine di un capitolo;
- la durata stimata (150 parole al minuto) e' fuori da +-15% dell'obiettivo del brief;
- la CTA compare prima di meta' video o ce n'e' piu' di una;
- la scheda riprese non ha: 3 hook da girare, 10 s di espressioni per la copertina, lista b-roll con fonte;
- una frase supera 20 parole (si legge male ad alta voce).

## Strumenti in piu' (solo se collegati, tutti facoltativi)
- `watch-video`: per "guardare" un video pubblicato o di un concorrente e annotare hook e ritmo minuto per minuto.
- vidIQ `vidiq-retention-analysis` o TubeAlfred `youtube-transcript`: grafico di fidelizzazione e trascrizione senza chiederli al creator.
