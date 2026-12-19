// Stime della Plancia: tutte calcolate dai video passati del canale, con un intervallo (prudente / probabile / ottimo).
// Modello semplice e dichiarato: ogni video raccoglie views secondo una curva 1 - e^(-giorni/tau).
// Dai video passati si ricava il "potenziale" di ognuno, e da quelli si stima il prossimo.

export const DAY = 864e5;
export const TAU = { lungo: 60, short: 12 };
export const CAMBIO_YPP = "2027-02-01"; // dal 1 feb 2027 per entrare servono 8.000 ore (fonte: blog YouTube, 10 ago 2026)

export const curva = (giorni, tipo = "lungo") => (giorni <= 0 ? 0 : 1 - Math.exp(-giorni / TAU[tipo]));
export const giorni = (a, b = Date.now()) => (b - Date.parse(a)) / DAY;
export function quantile(arr, q) {
  const s = arr.filter((x) => Number.isFinite(x)).sort((a, b) => a - b);
  if (!s.length) return null;
  const i = (s.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i);
  return s[lo] + (s[hi] - s[lo]) * (i - lo);
}
export const mediana = (a) => quantile(a, 0.5);

// potenziale di un video = numeri attuali / quanto della curva ha gia' percorso
export function potenziale(v, campo = "views", oggi = Date.now()) {
  if (!v.data || v[campo] == null) return null;
  const g = giorni(v.data, oggi);
  if (g < (v.tipo === "short" ? 3 : 7) || g > 400) return null; // troppo nuovo per dire qualcosa, o fuori dal periodo esportato
  return v[campo] / curva(g, v.tipo);
}

export function base(video, tipo = "lungo", n = 20, oggi = Date.now()) {
  const recenti = video.filter((v) => v.tipo === tipo && v.data).sort((a, b) => b.data.localeCompare(a.data));
  const usati = recenti.map((v) => ({ v, p: potenziale(v, "views", oggi) })).filter((x) => x.p != null).slice(0, n);
  const pot = (campo) => usati.map((x) => potenziale(x.v, campo, oggi)).filter((x) => x != null);
  return {
    n: usati.length, tipo,
    views: { lo: quantile(usati.map((x) => x.p), 0.25), mid: mediana(usati.map((x) => x.p)), hi: quantile(usati.map((x) => x.p), 0.75) },
    ore: mediana(pot("ore")), iscritti: mediana(pot("iscritti")),
    ctr: mediana(usati.map((x) => x.v.ctr)), perc: mediana(usati.map((x) => x.v.perc)), durata: mediana(usati.map((x) => x.v.durata)),
  };
}

export function stimaVideo(b, g = 28) {
  if (!b || !b.n || b.views.mid == null) return null;
  const f = curva(g, b.tipo);
  return { lo: b.views.lo * f, mid: b.views.mid * f, hi: b.views.hi * f, giorni: g, n: b.n };
}

// confronto di ogni video con la mediana del canale, a parita' di eta'
// rende uniformi i dati scritti a mano o da Analytics (nomi dei campi, durate "12:34", numeri "9,6K")
const numero = (x) => {
  if (x == null || x === "") return null;
  if (typeof x === "number") return x;
  let t = String(x).trim().toLowerCase().replace(/\s/g, "");
  let m = 1;
  if (/(k|mila)$/.test(t)) { m = 1e3; t = t.replace(/(k|mila)$/, ""); } else if (/(m|mln|mio)$/.test(t)) { m = 1e6; t = t.replace(/(m|mln|mio)$/, ""); }
  if (m > 1) t = t.replace(",", "."); else t = t.replace(/\.(?=\d{3}\b)/g, "").replace(",", ".");
  const n = Number(t); return Number.isFinite(n) ? n * m : null;
};
const secondi = (x) => (typeof x === "string" && x.includes(":") ? x.split(":").reduce((a, v) => a * 60 + Number(v), 0) : numero(x));
export function normalizza(canale) {
  if (!canale) return canale;
  const video = (canale.video || []).map((v) => {
    const durata = secondi(v.durata ?? v.duration ?? v.durataSec);
    const d = v.data || v.date || v.pubblicato || v.publishedAt || null;
    const tipo = v.tipo === "short" || v.tipo === "lungo" ? v.tipo : /short/i.test(v.tipo || v.formato || "") ? "short" : durata != null && durata <= 180 ? "short" : "lungo";
    return { ...v, titolo: v.titolo || v.title || v.id, data: d ? String(d).slice(0, 10) : null, durata, tipo,
      views: numero(v.views ?? v.visualizzazioni), ore: numero(v.ore ?? v.oreVisione), iscritti: numero(v.iscritti), ctr: numero(v.ctr), perc: numero(v.perc) };
  }).map((v) => (v.ore == null && v.views != null && v.durata ? { ...v, ore: (v.views * v.durata * (v.tipo === "short" ? 0.8 : 0.38)) / 3600, oreStimate: true } : v));
  return { ...canale, iscritti: numero(canale.iscritti), ore12m: numero(canale.ore12m), shorts90: numero(canale.shorts90), tempoReale48h: numero(canale.tempoReale48h), video };
}

export function analisi(video, oggi = Date.now()) {
  const out = { lunghi: [], shorts: [] };
  for (const tipo of ["lungo", "short"]) {
    const lista = video.filter((v) => v.tipo === tipo && v.data).map((v) => ({ ...v, pot: potenziale(v, "views", oggi), eta: giorni(v.data, oggi) }));
    const med = mediana(lista.map((v) => v.pot));
    for (const v of lista) v.vsMediana = med && v.pot != null ? v.pot / med - 1 : null;
    out[tipo === "lungo" ? "lunghi" : "shorts"] = lista.sort((a, b) => b.data.localeCompare(a.data));
    out["med_" + tipo] = med;
  }
  out.indizi = indizi(out.lunghi);
  return out;
}
function indizi(lista) {
  const ok = lista.filter((v) => v.vsMediana != null);
  if (ok.length < 8) return [];
  const res = [];
  const prova = (nome, campo, fmt) => {
    const con = ok.filter((v) => v[campo] != null);
    if (con.length < 8) return;
    const soglia = mediana(con.map((v) => v[campo]));
    const sopra = con.filter((v) => v[campo] > soglia), sotto = con.filter((v) => v[campo] <= soglia);
    if (sopra.length < 4 || sotto.length < 4) return;
    const a = mediana(sopra.map((v) => v.pot)), b = mediana(sotto.map((v) => v.pot));
    if (!a || !b) return;
    const d = a / b - 1;
    if (Math.abs(d) < 0.15) return;
    res.push({ testo: `${nome} sopra ${fmt(soglia)}: ${d > 0 ? "+" : ""}${Math.round(d * 100)}% di views rispetto agli altri`, forza: Math.abs(d), n: con.length });
  };
  prova("Video con durata", "durata", (s) => `${Math.round(s / 60)} min`);
  prova("Video con CTR", "ctr", (s) => `${s.toFixed(1)}%`);
  prova("Video con % vista", "perc", (s) => `${Math.round(s)}%`);
  return res.sort((a, b) => b.forza - a.forza);
}

// ------------------------------------------------------------------ proiezione: iscritti e ore negli ultimi 12 mesi, giorno per giorno
export function proiezione({ canale, futuri = [], giorniAvanti = 730, oggi = Date.now() }) {
  const video = (canale.video || []).filter((v) => v.data);
  const bL = base(video, "lungo", 20, oggi), bS = base(video, "short", 30, oggi);
  const t0 = oggi;
  // potenziali dei video gia' usciti (quelli troppo vecchi o troppo nuovi prendono la mediana)
  const pot = (v, campo, b) => potenziale(v, campo, oggi) ?? (b && b[campo]) ?? 0;
  const esistenti = video.map((v) => {
    const b = v.tipo === "short" ? bS : bL;
    return { p: Date.parse(v.data), tipo: v.tipo, ore: pot(v, "ore", b), iscr: pot(v, "iscritti", b), views: potenziale(v, "views", oggi) ?? (b.views.mid || 0) };
  });
  const nuovi = futuri.map((f) => {
    const b = f.tipo === "short" ? bS : bL;
    return { p: Date.parse(f.data), tipo: f.tipo, ore: b.ore || 0, iscr: b.iscritti || 0, views: b.views.mid || 0 };
  });
  const tutti = esistenti.concat(nuovi);
  const finestra = (T, campo, giorniF, filtro = () => true) => tutti.filter(filtro).reduce((a, v) => {
    if (v.p > T) return a;
    const fine = curva((T - v.p) / DAY, v.tipo), inizio = curva(Math.max(0, (T - giorniF * DAY - v.p) / DAY), v.tipo);
    return a + v[campo] * (fine - inizio);
  }, 0);
  const cumul = (T, campo) => tutti.reduce((a, v) => (v.p > T ? a : a + v[campo] * (curva((T - v.p) / DAY, v.tipo) - curva(Math.max(0, (t0 - v.p) / DAY), v.tipo))), 0);

  // calibrazione sulle cifre vere (se Damiano le ha inserite)
  const ore0 = canale.ore12m ?? canale.ore12mExport ?? null;
  const mod0 = finestra(t0, "ore", 365, (v) => v.tipo === "lungo");
  const kOre = ore0 != null && mod0 > 0 ? Math.min(3, Math.max(0.33, ore0 / mod0)) : 1;
  const iscr0 = canale.iscritti;

  // se c'e' lo storico, uso il ritmo vero degli iscritti come base minima
  const st = (canale.storico || []).filter((s) => s.iscritti != null);
  let ritmoIscr = null;
  if (st.length >= 2) {
    const a = st[0], z = st[st.length - 1], gg = (Date.parse(z.data) - Date.parse(a.data)) / DAY;
    if (gg >= 14) ritmoIscr = (z.iscritti - a.iscritti) / gg;
  }

  const serie = [];
  for (let g = 0; g <= giorniAvanti; g += 1) {
    const T = t0 + g * DAY;
    const ore = finestra(T, "ore", 365, (v) => v.tipo === "lungo") * kOre;
    const sh90 = finestra(T, "views", 90, (v) => v.tipo === "short");
    let isc = iscr0 != null ? iscr0 + cumul(T, "iscr") : null;
    if (isc != null && ritmoIscr != null) isc = Math.max(isc, iscr0 + ritmoIscr * g);
    serie.push({ g, t: T, ore, sh90, iscritti: isc });
  }
  return { serie, kOre, ritmoIscr, bL, bS, calibrata: ore0 != null };
}

export function quando(serie, cond) {
  const x = serie.find((s) => cond(s));
  return x ? x.t : null;
}

// slot futuri: cadenza dichiarata + video in produzione + righe del calendario
export function piano({ canale, calendario, videos, settimane = 8, oggi = new Date() }) {
  const lun = new Date(oggi); lun.setHours(0, 0, 0, 0); lun.setDate(lun.getDate() - ((lun.getDay() + 6) % 7));
  const sett = [];
  for (let i = 0; i < settimane; i++) {
    const a = new Date(lun.getTime() + i * 7 * DAY);
    sett.push({ inizio: a, fine: new Date(a.getTime() + 6 * DAY), voci: [] });
  }
  const dove = (d) => sett.find((s) => d >= s.inizio && d <= new Date(s.fine.getTime() + DAY - 1));
  const daProgrammare = [];
  for (const v of videos || []) {
    const fatto = /pubblicat|uscit|online|chiuso/i.test(v.fase || "");
    if (fatto) continue;
    const d = leggiData(v.uscita, oggi);
    const fatti = (v.catena || []).filter((c) => /fatto|ok|approvato/.test(c.stato)).length;
    const voce = { tipo: /short/i.test(v.formato || "") ? "short" : "lungo", titolo: v.titolo, fase: v.fase, prog: v.catena?.length ? fatti / v.catena.length : 0, video: v, data: d, stima: v.stima };
    const s = d && dove(d);
    if (s) s.voci.push(voce); else daProgrammare.push(voce);
  }
  for (const r of calendario?.righe || []) {
    const d = leggiData(r.settimana, oggi);
    const s = d && dove(d);
    if (!s) continue;
    if (r.lungo && !s.voci.some((x) => x.titolo && r.lungo && x.titolo.toLowerCase().includes(r.lungo.toLowerCase().slice(0, 12)))) s.voci.push({ tipo: "lungo", titolo: r.lungo, fase: r.stato, dalCalendario: true, data: d });
    const ns = parseInt(r.shorts, 10);
    if (ns > 0) for (let k = 0; k < ns; k++) s.voci.push({ tipo: "short", titolo: "Short", fase: r.stato, dalCalendario: true, data: d });
  }
  const cad = canale.cadenza || { lunghi: 1, shorts: 3 };
  for (const s of sett) {
    const L = s.voci.filter((x) => x.tipo === "lungo").length, Sh = s.voci.filter((x) => x.tipo === "short").length;
    for (let k = L; k < (cad.lunghi || 0); k++) s.voci.push({ tipo: "lungo", libero: true });
    s.shortsLiberi = Math.max(0, (cad.shorts || 0) - Sh);
  }
  // date dei video futuri per la proiezione: uscite previste, poi la cadenza
  const futuri = [];
  for (const s of sett) {
    let i = 0;
    for (const v of s.voci) if (v.tipo === "lungo") futuri.push({ tipo: "lungo", data: new Date(s.inizio.getTime() + (4 + i++) * DAY).toISOString() });
    for (let k = 0; k < (cad.shorts || 0); k++) futuri.push({ tipo: "short", data: new Date(s.inizio.getTime() + (1 + 2 * k) * DAY).toISOString() });
  }
  const ultima = sett[sett.length - 1].inizio.getTime();
  for (let w = 1; w <= 96; w++) {
    const t = ultima + w * 7 * DAY;
    for (let k = 0; k < (cad.lunghi || 0); k++) futuri.push({ tipo: "lungo", data: new Date(t + (4 + k) * DAY).toISOString() });
    for (let k = 0; k < (cad.shorts || 0); k++) futuri.push({ tipo: "short", data: new Date(t + (1 + 2 * k) * DAY).toISOString() });
  }
  return { settimane: sett, daProgrammare, futuri: futuri.filter((f) => Date.parse(f.data) > oggi.getTime()) };
}

const MESI = { gen: 0, feb: 1, mar: 2, apr: 3, mag: 4, giu: 5, lug: 6, ago: 7, set: 8, ott: 9, nov: 10, dic: 11 };
const GIORNI = { lun: 1, mar: 2, mer: 3, gio: 4, ven: 5, sab: 6, dom: 0 };
export function leggiData(t, oggi = new Date()) {
  if (!t) return null;
  t = String(t).toLowerCase();
  let m = /(\d{4})-(\d{2})-(\d{2})/.exec(t); if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
  m = /(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?/.exec(t);
  if (m) { let y = m[3] ? +m[3] : oggi.getFullYear(); if (y < 100) y += 2000; const d = new Date(y, +m[2] - 1, +m[1]); if (!m[3] && d < new Date(oggi.getTime() - 60 * DAY)) d.setFullYear(y + 1); return d; }
  m = /(\d{1,2})\s+(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]*\.?(?:\s+(\d{4}))?/.exec(t);
  if (m) { const y = m[3] ? +m[3] : oggi.getFullYear(); const d = new Date(y, MESI[m[2]], +m[1]); if (!m[3] && d < new Date(oggi.getTime() - 60 * DAY)) d.setFullYear(y + 1); return d; }
  m = /(?:w|sett\.?|settimana)\s*(\d{1,2})/.exec(t);
  if (m) { const y = oggi.getFullYear(); const j = new Date(y, 0, 4); const lun = new Date(j.getTime() - ((j.getDay() + 6) % 7) * DAY); let d = new Date(lun.getTime() + (+m[1] - 1) * 7 * DAY); if (d < new Date(oggi.getTime() - 60 * DAY)) d = new Date(d.getTime() + 364 * DAY); return d; }
  for (const [k, wd] of Object.entries(GIORNI)) if (new RegExp(`\\b${k}`).test(t)) { const d = new Date(oggi); d.setHours(12); d.setDate(d.getDate() + ((wd - d.getDay() + 7) % 7)); return d; }
  return null;
}

// ------------------------------------------------------------------ traguardi
export function traguardi({ canale, pro, oggi = Date.now() }) {
  const out = [];
  const isc = canale.iscritti;
  const ore = pro.serie[0]?.ore;
  const sh = pro.serie[0]?.sh90;
  const prima = (t) => t && t < Date.parse(CAMBIO_YPP);
  const soloBase = canale.giaPartner === true && canale.livelloPartner !== "completo" && (canale.livelloPartner === "base" || (ore != null && ore < 4000));
  if (canale.giaPartner !== true || soloBase) {
    // Programma partner completo: 1.000 iscritti + 4.000 ore (dal 1/2/2027: 8.000 ore) oppure 10M (poi 20M) views Shorts in 90 giorni
    const t4 = quando(pro.serie, (s) => (s.iscritti ?? isc ?? 0) >= 1000 && s.ore >= 4000);
    const t8 = quando(pro.serie, (s) => (s.iscritti ?? isc ?? 0) >= 1000 && s.ore >= 8000 && s.t >= Date.parse(CAMBIO_YPP));
    const entroCambio = prima(t4);
    const serve = oreServeEntro(pro, Date.parse(CAMBIO_YPP) - DAY, 4000);
    const sett = Math.max(1, Math.round((Date.parse(CAMBIO_YPP) - oggi) / DAY / 7));
    out.push({ id: "ypp", nome: soloBase ? "Annunci (Programma partner completo)" : "Monetizzazione (Programma partner)", icona: "€",
      dettaglio: entroCambio ? "1.000 iscritti + 4.000 ore di visualizzazione negli ultimi 12 mesi" : "Dal 1 feb 2027: 1.000 iscritti + 8.000 ore negli ultimi 12 mesi",
      valore: ore, obiettivo: entroCambio ? 4000 : 8000, unita: "ore", quando: entroCambio ? t4 : t8,
      avviso: entroCambio ? "Entri con le regole di oggi: dal 1 febbraio 2027 per chi non e' ancora dentro serviranno 8.000 ore."
        : !serve ? null
        : serve.videoInPiu && serve.videoInPiu <= 6 ? `Fino al 31 gennaio 2027 bastano 4.000 ore: ne mancano ~${serve.mancano.toLocaleString("it-IT")}, cioe' circa ${serve.videoInPiu} video lunghi in piu' del piano.`
        : `Fino al 31 gennaio 2027 bastano 4.000 ore, ma ne mancano ~${serve.mancano.toLocaleString("it-IT")} in ${sett} settimane: senza un video che esplode non ci si arriva, quindi qui conto le nuove 8.000.`,
      condIscritti: isc != null ? isc >= 1000 : null });
    if (!soloBase) out.push({ id: "fan", nome: "Fan funding (abbonamenti al canale, Super Thanks)", icona: "♥",
      dettaglio: "500 iscritti + 3.000 ore negli ultimi 12 mesi (oppure 3 milioni di views Shorts in 90 giorni)",
      valore: ore, obiettivo: 3000, unita: "ore", quando: quando(pro.serie, (s) => (s.iscritti ?? isc ?? 0) >= 500 && (s.ore >= 3000 || s.sh90 >= 3e6)) });
  }
  if (isc != null) {
    const soglie = [1000, 2000, 3000, 5000, 10000, 25000, 50000, 100000, 1000000].filter((x) => x > isc).slice(0, 3);
    for (const x of soglie) out.push({ id: "isc" + x, nome: x === 100000 ? "100.000 iscritti · Silver Button" : `${x.toLocaleString("it-IT")} iscritti`, icona: x === 100000 ? "▶" : "★",
      valore: isc, obiettivo: x, unita: "iscritti", quando: quando(pro.serie, (s) => s.iscritti >= x) });
  }
  if (sh != null && pro.bS.n && sh >= 1e6) out.push({ id: "sh", nome: "10 milioni di views Shorts in 90 giorni", icona: "⚡", dettaglio: "Strada alternativa alla monetizzazione (dal 1 feb 2027 diventano 20 milioni)",
    valore: sh, obiettivo: 1e7, unita: "views", quando: quando(pro.serie, (s) => s.sh90 >= 1e7) });
  return out;
}
function oreServeEntro(pro, T, obiettivo) {
  const s = pro.serie.find((x) => x.t >= T) || pro.serie[pro.serie.length - 1];
  if (!s || s.ore >= obiettivo) return null;
  const mancano = obiettivo - s.ore;
  const perVideo = (pro.bL.ore || 0) * pro.kOre * curva((T - Date.now()) / DAY / 2, "lungo");
  return { mancano: Math.round(mancano), videoInPiu: perVideo > 0 ? Math.ceil(mancano / perVideo) : null };
}

// ------------------------------------------------------------------ formattazione
export const nf = (n, d = 0) => (n == null || !Number.isFinite(n) ? "–" : n.toLocaleString("it-IT", { maximumFractionDigits: d, minimumFractionDigits: d }));
export function compatto(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e6) return (n / 1e6).toLocaleString("it-IT", { maximumFractionDigits: 1 }) + " Mln";
  if (a >= 1e4) return Math.round(n / 1e3).toLocaleString("it-IT") + "k";
  if (a >= 1e3) return (n / 1e3).toLocaleString("it-IT", { maximumFractionDigits: 1 }) + "k";
  return Math.round(n).toLocaleString("it-IT");
}
export const dataIt = (t, opz = { day: "numeric", month: "short", year: "numeric" }) => (t ? new Date(t).toLocaleDateString("it-IT", opz) : "–");
