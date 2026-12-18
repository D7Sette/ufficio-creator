# Ufficio Creator · l'app per Mac

Apri l'app e sei nel tuo ufficio: vedi i 13 dipendenti alle loro scrivanie, a destra parli con **Marco, il Direttore**.
Quando gli chiedi qualcosa, lui passa il lavoro ai reparti: li vedi alzarsi, lavorare e consegnare, e a sinistra si aggiorna la catena del video.

L'app usa **Claude Code** con il tuo account Claude (lo stesso abbonamento che usi gia'): non serve nessuna chiave e nessun costo in piu'.

## 1. Scarica lo zip giusto
- Mac con chip Apple (M1, M2, M3, M4…): `Ufficio-Creator-1.1.0-mac-arm64.zip`
- Mac con processore Intel: `Ufficio-Creator-1.1.0-mac-x64.zip`

Non sai quale hai? Menu  › Informazioni su questo Mac: se c'e' scritto "Chip Apple", prendi arm64.

## 2. Installa
1. Doppio clic sullo zip: compare **Ufficio Creator**.
2. Trascinalo nella cartella **Applicazioni**.
3. **Sblocca l'app (una volta sola).** L'app non e' firmata da Apple (costa 99 dollari l'anno), quindi il Mac dice "Apple non è in grado di verificare…". Premi **Fine** (non Cestino), poi scegli uno dei due modi:
   - **Il piu' rapido:** apri il Terminale (Cmd+Spazio, scrivi "Terminale", Invio), incolla questo e premi Invio:
     ```
     xattr -cr "/Applications/Ufficio Creator.app"
     ```
     Poi apri l'app normalmente.
   - **Senza Terminale:** Impostazioni di Sistema › Privacy e sicurezza › scorri in fondo › **Apri comunque** accanto a "Ufficio Creator", conferma con la password del Mac.

## 3. Il primo avvio (una volta sola, 2 minuti)
L'app fa 4 controlli e per ognuno ha il suo pulsante:
1. **Claude Code sul Mac.** Se manca, premi *Installa*: si apre il Terminale con il comando ufficiale di Anthropic. Aspetta che finisca, poi *Ricontrolla*.
   **Se il Terminale non si apre:** sotto i pulsanti compare il comando con il tasto *Copia*. Apri tu l'app Terminale (Cmd+Spazio, scrivi "Terminale", Invio), incolla con Cmd+V e premi Invio. Il comando per installare è:
   `curl -fsSL https://claude.ai/install.sh | bash`
2. **Accesso.** Premi *Accedi*: nel Terminale scrivi `/login` se te lo chiede e accedi col tuo account Claude nel browser. Poi *Prova*. Se il Terminale non si apre, aprilo tu e scrivi `cd ~/Documents/"Ufficio Creator" && ~/.local/bin/claude`.
   Se il Terminale dice **command not found: claude**, incolla una volta questo e poi `claude` funziona sempre:
   `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc`
3. **Cartella dell'ufficio.** La trova da sola (Documenti › Ufficio Creator). Se no, *Scegli*.
4. **Reparti.** Premi *Installa*: copia nella cartella i 12 dipendenti, le loro skill e i permessi. Non tocca i tuoi video, la Bibbia del brand o i file che hai gia'.

## 4. Come si usa
- **Scrivi al Direttore** a destra, come in chat. Bottoni rapidi: *Nuovo video*, *Vai avanti*, *A che punto siamo?*, *5 idee*, *Riepilogo*.
- **Parla con un reparto:** scrivi il nome, es. "Sofia, rifai la copertina B piu' scura". Il Direttore le passa il lavoro.
- **＋** aggiunge file: il girato va dritto in `02_girato` del video in corso, gli export di YouTube Studio in `analisi`.
- **Clicca un dipendente** (doppio clic per avvicinarti) per la sua scheda:
  - *Profilo*: nome e "cervello" (Opus per i lavori creativi, Sonnet o Haiku per quelli meccanici).
  - *Istruzioni*: le tue regole personali per lui. Hanno la precedenza su tutto.
  - *Skill*: il suo manuale completo, modificabile. *Ripristina l'originale* se esageri.
  - *Materiali*: esempi da imitare (copertine che ti piacciono, script riusciti, una LUT…).
  - *Cosa ha imparato*: il suo quaderno. Ogni volta che lo correggi, se lo segna.
- **In produzione** (a sinistra): ogni video con la sua catena colorata e chi deve agire. Se tocca a te, lo vedi in giallo e il tuo personaggio al set ti chiama.
- **Simulazione**: guardi un video di prova attraversare tutti i reparti, senza usare Claude.
- **⚙ Impostazioni**: autonomia del Direttore (Standard consigliata), cervello del Direttore, nuova conversazione.

## 4b. La Plancia del canale
In alto passa da **Ufficio** a **Plancia**. Ci trovi:
- i numeri principali (iscritti, ore di visione degli ultimi 12 mesi, quanto fa di solito un tuo video, CTR e % vista);
- i **traguardi** con la data stimata in cui li sblocchi (monetizzazione, fan funding, 3.000 e 5.000 iscritti…). Attenzione: dal 1 febbraio 2027 per entrare nel Programma partner servono 8.000 ore invece di 4.000;
- il **piano delle uscite** delle prossime 8 settimane, con la stima delle views di ogni video in produzione. Clic su uno slot libero per chiedere un'idea a Strategia;
- la **proiezione a 12 mesi** e l'**analisi dei video fatti**: ognuno confrontato con la tua mediana, i 3 migliori, i 3 da capire e cosa sembra funzionare.

Per riempirla, la prima volta: YouTube Studio › Analytics › **Mostra altro** › scheda **Contenuti** › periodo **Ultimi 365 giorni** › **Esporta** › **Valori separati da virgola (.csv)**. Poi nella Plancia premi **Importa da YouTube Studio** e scegli lo zip. Iscritti e ore li puoi anche scrivere a mano con **Inserisci numeri** (li trovi in Studio › Guadagni). Rifallo ogni 2-4 settimane: le stime migliorano.

## 5. Cosa succede dietro
- Il Direttore e' una sessione di Claude Code aperta nella cartella dell'ufficio. La conversazione resta anche se chiudi l'app.
- I reparti sono subagent di Claude Code (`.claude/agents/*.md`), ognuno con la sua skill (`.claude/skills/`), la sua memoria (`.claude/agent-memory/`) e il suo modello.
- In autonomia Standard il Direttore puo' modificare i file e lanciare solo i comandi dell'ufficio (strumenti, ffmpeg, python…). Non pubblica, non manda email e non spende soldi.
- Gli stessi dipendenti funzionano anche nella scheda Code dell'app Claude, se apri la cartella dell'ufficio.

## 6. Se qualcosa non va
- *"Serve l'accesso"*: ⚙ › Collegamento › Accedi.
- *Il Direttore dice che un comando e' stato negato*: e' fuori dalla lista dei permessi. Puoi aggiungerlo in `.claude/settings.json` o scegliere autonomia Totale (solo se ti fidi).
- *Limite di utilizzo raggiunto*: e' il limite del tuo abbonamento Claude; il Direttore riprende quando si libera.
- *Lo voglio fermare*: tasto **Ferma** sotto la chat.
