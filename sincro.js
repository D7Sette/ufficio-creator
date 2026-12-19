// La Plancia si aggiorna da sola: Claude Code (reparto Analytics) apre YouTube Studio nel Chrome di Damiano
// con l'estensione "Claude in Chrome", legge i numeri, scarica l'export dei contenuti e li scrive in .ufficio/canale.json.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");

const ISTRUZIONI = (office, dl) => `Sei il reparto Analytics dell'Ufficio Creator. Lavori da solo, senza fare domande.
Usa Chrome (strumenti Claude in Chrome): Damiano e' gia' collegato a YouTube. SOLO LETTURA: non modificare, pubblicare o cancellare nulla su YouTube.
1. Apri https://studio.youtube.com (il canale e' "Damiano Sette"). Leggi gli iscritti attuali e, se c'e', il numero di visualizzazioni in tempo reale delle ultime 48 ore.
2. Apri la pagina Guadagni (Earn / Monetizzazione): leggi se il canale e' gia' nel Programma partner e i numeri di avanzamento (iscritti, ore di visualizzazione pubbliche negli ultimi 365 giorni, views degli Shorts negli ultimi 90 giorni).
3. Apri Analytics > Mostra altro (modalita' avanzata) > scheda Contenuti, periodo "Ultimi 365 giorni" > Esporta > "Valori separati da virgola (.csv)". Il file finisce in ${dl}.
4. Aggiorna il file ${path.join(office, ".ufficio", "canale.json")} (JSON): imposta "iscritti", "ore12m", "shorts90", "giaPartner" (true/false), "livelloPartner" ("base" se ha solo abbonamenti/Super, "completo" se ha anche gli annunci, null se non e' nel programma), "tempoReale48h" (numero o null), "aggiornato" (ora ISO) e in "storico" sostituisci o aggiungi la riga di oggi {"data":"AAAA-MM-GG","iscritti":N,"ore12m":N,"shorts90":N}. Se non sei riuscito a scaricare l'export, aggiorna anche "video" con i video dell'ultimo anno letti dalle pagine di Studio, ognuno come {"id","titolo","data":"AAAA-MM-GG","durata":secondi,"views":N,"tipo":"lungo" o "short"}. Non toccare gli altri campi. Usa numeri semplici (2523, non "2,5K"). Se il file non esiste crealo con {"versione":1,"cadenza":{"lunghi":1,"shorts":3},"video":[],"giornaliero":[],"storico":[]} piu' i campi sopra.
Rispondi alla fine con una sola riga: iscritti, ore12m, shorts90, giaPartner, export scaricato si/no.`;

let corrente = null;
function aggiorna({ bin, env, office, model, onStato = () => {}, onFine = () => {} }) {
  if (corrente) return { ok: false, gia: true };
  const dl = path.join(os.homedir(), "Downloads");
  const inizio = Date.now();
  const args = ["-p", ISTRUZIONI(office, dl), "--chrome", "--output-format", "json", "--permission-mode", "acceptEdits",
    "--allowedTools", "mcp__claude-in-chrome__*", "Read", "Edit", "Write"];
  if (model) args.push("--model", model);
  onStato("Paolo sta leggendo YouTube Studio…");
  const p = spawn(bin, args, { cwd: office, env, stdio: ["ignore", "pipe", "pipe"] });
  corrente = p;
  let out = "", err = "";
  p.stdout.on("data", (d) => (out += d));
  p.stderr.on("data", (d) => (err += d));
  const timer = setTimeout(() => { try { p.kill("SIGTERM"); } catch {} }, 12 * 60e3);
  p.on("close", (code) => {
    clearTimeout(timer); corrente = null;
    let j = null; try { j = JSON.parse(out); } catch {}
    const zip = ultimoExport(dl, inizio - 60e3);
    onFine({ ok: code === 0 && j && !j.is_error, testo: j?.result || err.slice(-400), zip });
  });
  return { ok: true };
}

// l'export di YouTube Studio piu' recente in Download (zip con i CSV dei contenuti)
function ultimoExport(dir, dopo = 0) {
  try {
    return fs.readdirSync(dir).filter((f) => /\.zip$/i.test(f) && !/^Ufficio-Creator/i.test(f))
      .map((f) => ({ f: path.join(dir, f), t: fs.statSync(path.join(dir, f)).mtimeMs }))
      .filter((x) => x.t >= dopo).sort((a, b) => b.t - a.t)[0]?.f || null;
  } catch { return null; }
}

module.exports = { aggiorna, ultimoExport, inCorso: () => !!corrente };
