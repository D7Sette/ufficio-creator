// Dati del canale per la Plancia: export di YouTube Studio, numeri a mano, calendario editoriale.
// Tutto resta nella cartella dell'ufficio: .ufficio/canale.json (lo puo' aggiornare anche il reparto Analytics).
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const FILE = (office) => path.join(office, ".ufficio", "canale.json");
const VUOTO = () => ({ versione: 1, aggiornato: null, iscritti: null, ore12m: null, shorts90: null, viewsTotali: null,
  giaPartner: null, cadenza: { lunghi: 1, shorts: 3 }, storico: [], video: [], giornaliero: [], fonte: null });

function leggi(office) {
  if (!office) return VUOTO();
  try { return { ...VUOTO(), ...JSON.parse(fs.readFileSync(FILE(office), "utf8")) }; } catch { return VUOTO(); }
}
function scrivi(office, dati) {
  fs.mkdirSync(path.dirname(FILE(office)), { recursive: true });
  dati.aggiornato = new Date().toISOString();
  fs.writeFileSync(FILE(office), JSON.stringify(dati, null, 2));
  return dati;
}
// una "foto" al giorno dei numeri principali: serve a calcolare il ritmo di crescita
function foto(dati) {
  const oggi = new Date().toISOString().slice(0, 10);
  const f = { data: oggi, iscritti: dati.iscritti, ore12m: dati.ore12m, shorts90: dati.shorts90 };
  if (f.iscritti == null && f.ore12m == null) return;
  dati.storico = (dati.storico || []).filter((s) => s.data !== oggi);
  dati.storico.push(f);
  dati.storico.sort((a, b) => a.data.localeCompare(b.data));
}
function salva(office, patch) {
  const d = leggi(office);
  for (const k of ["iscritti", "ore12m", "shorts90", "viewsTotali"]) if (k in patch) d[k] = patch[k] === "" || patch[k] == null ? null : Number(patch[k]);
  if ("giaPartner" in patch) d.giaPartner = patch.giaPartner;
  if (patch.cadenza) d.cadenza = { lunghi: Number(patch.cadenza.lunghi) || 0, shorts: Number(patch.cadenza.shorts) || 0 };
  foto(d);
  return scrivi(office, d);
}

// ------------------------------------------------------------------ CSV di YouTube Studio
function csv(testo) {
  testo = testo.replace(/^\uFEFF/, "");
  const righe = []; let riga = [], campo = "", q = false;
  for (let i = 0; i < testo.length; i++) {
    const c = testo[i];
    if (q) { if (c === '"') { if (testo[i + 1] === '"') { campo += '"'; i++; } else q = false; } else campo += c; continue; }
    if (c === '"') q = true;
    else if (c === ",") { riga.push(campo); campo = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && testo[i + 1] === "\n") i++; riga.push(campo); righe.push(riga); riga = []; campo = ""; }
    else campo += c;
  }
  if (campo || riga.length) { riga.push(campo); righe.push(riga); }
  return righe.filter((r) => r.some((x) => x.trim()));
}
const COLONNE = {
  titolo: ["video title", "titolo del video", "titolo"],
  id: ["content", "contenuti", "contenuto"],
  data: ["video publish time", "ora di pubblicazione del video", "data di pubblicazione", "publish time"],
  durata: ["duration", "durata"],
  views: ["views", "visualizzazioni"],
  ore: ["watch time (hours)", "tempo di visualizzazione (ore)"],
  iscritti: ["subscribers", "iscritti"],
  impressioni: ["impressions", "impressioni"],
  ctr: ["impressions click-through rate (%)", "percentuale di clic per impressioni (%)", "ctr"],
  avd: ["average view duration", "durata media di visualizzazione"],
  perc: ["average percentage viewed (%)", "percentuale media visualizzata (%)"],
  giorno: ["date", "data"],
};
function mappa(intest) {
  const basse = intest.map((h) => h.toLowerCase().trim());
  const m = {};
  for (const [k, nomi] of Object.entries(COLONNE)) {
    let i = basse.findIndex((h) => nomi.includes(h));
    if (i < 0) i = basse.findIndex((h) => nomi.some((n) => h.startsWith(n)));
    if (i >= 0) m[k] = i;
  }
  return m;
}
function num(v) {
  if (v == null) return null;
  v = String(v).trim().replace("%", "");
  if (!v) return null;
  if (v.includes(":")) return v.split(":").reduce((a, x) => a * 60 + Number(x), 0);
  if (/^\d+,\d+$/.test(v)) v = v.replace(",", ".");
  else v = v.replace(/,/g, "");
  const n = Number(v); return Number.isFinite(n) ? n : null;
}
const MESI = { jan: 0, gen: 0, feb: 1, mar: 2, apr: 3, may: 4, mag: 4, jun: 5, giu: 5, jul: 6, lug: 6, aug: 7, ago: 7, sep: 8, set: 8, oct: 9, ott: 9, nov: 10, dec: 11, dic: 11 };
function data(v) {
  if (!v) return null; v = String(v).trim();
  let m = /^(\d{4})-(\d{2})-(\d{2})/.exec(v); if (m) return `${m[1]}-${m[2]}-${m[3]}`;
  m = /^([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})/.exec(v); // Dec 5, 2025
  if (m && MESI[m[1].toLowerCase()] != null) return iso(+m[3], MESI[m[1].toLowerCase()], +m[2]);
  m = /^(\d{1,2}) ([A-Za-z]{3})[a-z]*\.? (\d{4})/.exec(v); // 5 dic 2025
  if (m && MESI[m[2].toLowerCase()] != null) return iso(+m[3], MESI[m[2].toLowerCase()], +m[1]);
  m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(v); if (m) return iso(+m[3], +m[2] - 1, +m[1]);
  return null;
}
const iso = (y, mo, d) => `${y}-${String(mo + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;

function leggiTabella(righe) {
  const m = mappa(righe[0]);
  if (m.views == null || (m.titolo == null && m.id == null)) return null;
  const out = [];
  for (const r of righe.slice(1)) {
    const id = m.id != null ? r[m.id] : "";
    const titolo = m.titolo != null ? r[m.titolo] : id;
    if (!titolo || /^(total|totale)$/i.test(String(id || titolo).trim())) continue;
    const v = { id: id || titolo, titolo, data: data(r[m.data]), durata: num(r[m.durata]), views: num(r[m.views]), ore: num(r[m.ore]),
      iscritti: num(r[m.iscritti]), impressioni: num(r[m.impressioni]), ctr: num(r[m.ctr]), avd: num(r[m.avd]), perc: num(r[m.perc]) };
    v.tipo = v.durata != null && v.durata <= 180 ? "short" : "lungo";
    out.push(v);
  }
  return out;
}
function leggiGrafico(righe) {
  const m = mappa(righe[0]);
  if (m.giorno == null || m.views == null) return null;
  return righe.slice(1).map((r) => ({ data: data(r[m.giorno]), views: num(r[m.views]), ore: m.ore != null ? num(r[m.ore]) : null, iscritti: m.iscritti != null ? num(r[m.iscritti]) : null }))
    .filter((x) => x.data && x.views != null);
}

function importa(office, file) {
  let testi = [];
  if (/\.zip$/i.test(file)) {
    const elenco = execFileSync("unzip", ["-Z1", file], { encoding: "utf8" }).split("\n").filter((f) => /\.csv$/i.test(f));
    testi = elenco.map((f) => ({ nome: f, testo: execFileSync("unzip", ["-p", file, f], { encoding: "utf8", maxBuffer: 64 << 20 }) }));
  } else testi = [{ nome: path.basename(file), testo: fs.readFileSync(file, "utf8") }];
  const d = leggi(office);
  let nuovi = null, grafico = null, totali = null;
  for (const t of testi) {
    const righe = csv(t.testo); if (righe.length < 2) continue;
    const tab = leggiTabella(righe); if (tab && tab.length) { nuovi = tab; const tot = righe.find((r, i) => i && /^(total|totale)$/i.test((r[0] || "").trim())); if (tot) totali = { righe: [righe[0], tot] }; continue; }
    const g = leggiGrafico(righe); if (g && g.length) grafico = g;
  }
  if (!nuovi && !grafico) throw new Error("Nel file non trovo le colonne di YouTube Studio (titolo, visualizzazioni…). Serve l'export della scheda Contenuti.");
  if (nuovi) {
    const per = Object.fromEntries((d.video || []).map((v) => [v.id, v]));
    for (const v of nuovi) per[v.id] = { ...(per[v.id] || {}), ...Object.fromEntries(Object.entries(v).filter(([, x]) => x != null)) };
    d.video = Object.values(per).sort((a, b) => String(b.data).localeCompare(String(a.data)));
    // ore e Shorts dell'export: valgono come "ultimi 12 mesi" solo se il periodo esportato copre circa un anno
    const anno = Date.now() - 400 * 864e5;
    const nelPeriodo = nuovi.filter((v) => v.data && Date.parse(v.data) > anno);
    if (nelPeriodo.length) d.ore12mExport = Math.round(nuovi.filter((v) => v.tipo === "lungo").reduce((a, v) => a + (v.ore || 0), 0));
  }
  if (grafico) {
    const per = Object.fromEntries((d.giornaliero || []).map((g) => [g.data, g]));
    for (const g of grafico) per[g.data] = g;
    d.giornaliero = Object.values(per).sort((a, b) => a.data.localeCompare(b.data)).slice(-730);
  }
  d.fonte = { file: path.basename(file), il: new Date().toISOString(), video: nuovi ? nuovi.length : 0, giorni: grafico ? grafico.length : 0 };
  // copia l'export in analisi/ cosi' anche il reparto Analytics lo trova
  try { const dest = path.join(office, "analisi", "export-studio"); fs.mkdirSync(dest, { recursive: true }); fs.copyFileSync(file, path.join(dest, `${new Date().toISOString().slice(0, 10)}_${path.basename(file)}`)); } catch {}
  foto(d);
  scrivi(office, d);
  return { ok: true, video: d.fonte.video, giorni: d.fonte.giorni };
}

// ------------------------------------------------------------------ calendario-editoriale.md
function calendario(office) {
  let testo = null;
  for (const p of ["calendario-editoriale.md", "canale/calendario-editoriale.md"]) { try { testo = fs.readFileSync(path.join(office, p), "utf8"); break; } catch {} }
  if (!testo) return { cadenza: null, righe: [], idee: [] };
  const cad = /Cadenza obiettivo:\s*(.+)/i.exec(testo);
  const righe = [], idee = []; let sez = "cal";
  for (const l of testo.split("\n")) {
    if (/^##\s*Idee/i.test(l)) sez = "idee";
    if (!l.startsWith("|") || l.includes("---")) continue;
    const c = l.trim().replace(/^\||\|$/g, "").split("|").map((x) => x.trim());
    if (/^(settimana|#)$/i.test(c[0])) continue;
    if (sez === "cal" && c[0]) righe.push({ settimana: c[0], lungo: c[1] || "", stato: c[2] || "", shorts: c[3] || "", note: c[4] || "" });
    if (sez === "idee" && c[1]) idee.push({ n: c[0], idea: c[1], segnale: c[2] || "", punteggio: c[3] || "" });
  }
  return { cadenza: cad ? cad[1].trim() : null, righe, idee };
}

function tutto(office) {
  return { canale: leggi(office), calendario: office ? calendario(office) : { righe: [], idee: [] } };
}

module.exports = { leggi, salva, importa, tutto, csv, leggiTabella, leggiGrafico, num, data };
