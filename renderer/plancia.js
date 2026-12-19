// La Plancia: numeri del canale, piano delle uscite, stime, traguardi, analisi dei video fatti.
import * as K from "./stime.js";

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const C = { blu: "#338ced", aran: "#e76624", verde: "#0aac23", giallo: "#d28e05", grid: "rgba(255,255,255,.07)", testo: "#eef0f6", muto: "#9aa1b4" };
const SVGNS = "http://www.w3.org/2000/svg";

export class Plancia {
  constructor(el, { api, chiedi, toast, apriVideo }) {
    this.el = el; this.api = api; this.chiedi = chiedi; this.toast = toast || (() => {}); this.apriVideo = apriVideo || (() => {});
    this.dati = null; this.videos = []; this.esempio = !!api.demo;
    this.tip = document.createElement("div"); this.tip.className = "pl-tip hidden"; document.body.appendChild(this.tip);
    el.addEventListener("click", (e) => this.click(e));
  }
  set(dati) { if (dati) this.dati = dati; this.render(); }
  setVideos(v) { this.videos = v || []; if (this.visibile) this.render(); }
  async carica() { try { this.dati = await this.api.canale(); this.syncInfo = await this.api.syncInfo?.(); } catch { this.dati = this.dati || null; } this.render(); }
  setSync(s) { this.sync = s; if (s.stato !== "in_corso") this.api.syncInfo?.().then((i) => { this.syncInfo = i; this.render(); }); else this.render(); }
  get visibile() { return !this.el.classList.contains("hidden"); }

  canale() {
    if (this.esempio) return esempio();
    return K.normalizza(this.dati?.canale || { video: [], storico: [], cadenza: { lunghi: 1, shorts: 3 } });
  }

  render() {
    if (!this.visibile) return;
    const canale = this.canale();
    const cal = this.esempio ? { righe: [] } : this.dati?.calendario || { righe: [] };
    const videos = this.esempio ? esempioProduzione() : this.videos;
    const vuoto = !(canale.video || []).length && canale.iscritti == null && canale.ore12m == null;
    const pi = K.piano({ canale, calendario: cal, videos });
    const pro = K.proiezione({ canale, futuri: pi.futuri, giorniAvanti: 730 });
    const tr = K.traguardi({ canale, pro });
    const an = K.analisi(canale.video || []);
    const bL = pro.bL;
    this.ultimo = { canale, pi, pro, tr, an };

    this.el.innerHTML = `
    <div class="pl-wrap">
      <div class="pl-head">
        <div><h1>Plancia del canale</h1><p class="muted">${this.fonte(canale)}</p></div>
        <div class="row">
          ${this.esempio ? `<button class="ghost" data-a="esci-esempio">Torna ai tuoi dati</button>` : ""}
          <button class="ghost" data-a="importa" title="Importa a mano un export di YouTube Studio">Importa file</button>
          <button class="ghost" data-a="numeri">Numeri e cadenza</button>
          <button class="primary" data-a="sync" ${this.sync?.stato === "in_corso" ? "disabled" : ""}>${this.sync?.stato === "in_corso" ? "Aggiorno…" : "Aggiorna da YouTube Studio"}</button>
        </div>
      </div>
      ${vuoto && !this.esempio ? this.benvenuto() : `
      ${this.kpi(canale, pro, bL, an)}
      <div class="pl-grid2">
        <section class="pl-card"><h3>Traguardi <small>quando li sblocchiamo, al ritmo del piano</small></h3>${this.traguardi(tr)}</section>
        <section class="pl-card"><h3>Piano delle uscite <small>prossime 8 settimane</small></h3>${this.piano(pi, bL, pro)}</section>
      </div>
      <section class="pl-card"><h3>Proiezione a 12 mesi <small>se pubblichi con la cadenza del piano</small></h3>
        <div class="pl-grid2 tight"><div><h4>Iscritti</h4><div class="pl-chart" id="ch-isc"></div></div><div><h4>Ore di visualizzazione negli ultimi 12 mesi</h4><div class="pl-chart" id="ch-ore"></div></div></div>
        <p class="muted small">Stima dal rendimento dei tuoi ultimi ${bL.n || 0} video lunghi${pro.calibrata ? ", allineata alle ore vere che hai inserito" : ""}. Ogni video in piu' nel piano sposta le date: prova a cambiare la cadenza in "Inserisci numeri".</p>
      </section>
      <section class="pl-card"><h3>Analisi dei video fatti <small>ogni video confrontato con la tua mediana, a parita' di eta'</small></h3>${this.analisi(an)}</section>`}
    </div>`;
    if (!vuoto || this.esempio) this.grafici(pro, canale);
  }

  fonte(c) {
    if (this.esempio) return `<span class="tag warn">Dati di esempio</span> numeri inventati per farti vedere la plancia`;
    const f = c.fonte;
    const agg = c.aggiornato ? `aggiornati il ${K.dataIt(c.aggiornato, { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}` : "";
    const s = this.sync;
    const auto = this.syncInfo?.auto !== false ? "si aggiorna da sola ogni 4 ore" : "aggiornamento automatico spento";
    if (s?.stato === "in_corso") return `<span class="tag warn">● ${esc(window.UC_NOMI?.ana || "Paolo")} sta leggendo YouTube Studio nel tuo Chrome…</span>`;
    const err = s?.stato === "errore" || (this.syncInfo?.ultima && !this.syncInfo.ultima.ok) ? ` · <span class="down">ultimo aggiornamento non riuscito</span>` : "";
    if (f || c.iscritti != null) return `Dati da YouTube Studio${f ? ` (${f.video} video)` : ""} · ${agg} · ${auto}${err}`;
    return `Nessun dato ancora · ${auto}${err}`;
  }

  benvenuto() {
    return `<section class="pl-card pl-hello">
      <h2>Colleghiamo i numeri del tuo canale</h2>
      <p>La plancia usa i tuoi dati veri per stimare le views dei prossimi video e quando sblocchi i traguardi. Il modo piu' semplice: ${esc(window.UC_NOMI?.ana || "Paolo")} (Analytics) apre YouTube Studio nel tuo Chrome e legge tutto da solo, poi lo rifa' ogni 4 ore.</p>
      <p><button class="primary" data-a="sync">Aggiorna da YouTube Studio</button> <small class="muted">Serve l'estensione "Claude in Chrome" e YouTube aperto col tuo account. Altrimenti usa uno dei due modi qui sotto.</small></p>
      <div class="pl-grid2">
        <div class="pl-way"><b>1 · Export di YouTube Studio</b> <span class="tag">consigliato</span>
          <ol><li>Apri <a href="#" data-a="studio">YouTube Studio</a> › <b>Analytics</b> › <b>Mostra altro</b> (in alto a destra).</li>
          <li>Resta sulla scheda <b>Contenuti</b>, periodo <b>Ultimi 365 giorni</b>.</li>
          <li>Icona <b>Esporta</b> (freccia in giu') › <b>Valori separati da virgola (.csv)</b>: scarica uno zip.</li>
          <li>Premi qui sotto e scegli quello zip.</li></ol>
          <button class="primary" data-a="importa">Importa lo zip</button></div>
        <div class="pl-way"><b>2 · Solo i numeri principali</b>
          <p class="muted">Iscritti e ore di visualizzazione li trovi in YouTube Studio › <b>Guadagni</b>: c'e' la barra di avanzamento verso la monetizzazione.</p>
          <button class="ghost" data-a="numeri">Inserisci a mano</button>
          <p class="muted small" style="margin-top:14px">Vuoi prima vedere come viene?</p>
          <button class="ghost" data-a="esempio">Mostra con dati di esempio</button></div>
      </div>
    </section>`;
  }

  kpi(c, pro, bL, an) {
    const st = (c.storico || []).filter((s) => s.iscritti != null);
    let delta = "";
    if (st.length >= 2) { const z = st[st.length - 1], a = [...st].reverse().find((s) => K.giorni(s.data) >= 25) || st[0]; const d = z.iscritti - a.iscritti; if (a !== z) delta = `${d >= 0 ? "+" : ""}${K.nf(d)} dal ${K.dataIt(a.data, { day: "numeric", month: "short" })}`; }
    const ore = pro.serie[0]?.ore;
    const obOre = Date.now() < Date.parse(K.CAMBIO_YPP) ? 4000 : 8000;
    const g28 = (c.giornaliero || []).filter((g) => K.giorni(g.data) <= 28);
    const v28 = g28.length >= 20 ? g28.reduce((a, g) => a + g.views, 0) : null;
    const s28 = K.stimaVideo(bL, 28);
    const tile = (lab, val, sub, extra = "") => `<div class="pl-kpi"><small>${lab}</small><b>${val}</b><span class="muted">${sub || "&nbsp;"}</span>${extra}</div>`;
    const bar = (v, ob) => v == null ? "" : `<i class="pl-mini"><i style="width:${Math.min(100, (v / ob) * 100)}%"></i></i>`;
    return `<div class="pl-kpis">
      ${tile("Iscritti", K.nf(c.iscritti), delta || (c.iscritti == null ? "inseriscili in 'Inserisci numeri'" : ""))}
      ${tile("Ore · ultimi 12 mesi", K.nf(ore), ore != null ? `${Math.round((ore / obOre) * 100)}% delle ${K.nf(obOre)} per monetizzare` : "", bar(ore, obOre))}
      ${v28 != null ? tile("Views ultimi 28 giorni", K.compatto(v28), "dal grafico di YouTube Studio") : tile("Video analizzati", K.nf(bL.n), "video lunghi, ultimi 12 mesi")}
      ${tile("Video lungo tipico", s28 ? K.compatto(s28.mid) : "–", s28 ? `in 28 giorni · tra ${K.compatto(s28.lo)} e ${K.compatto(s28.hi)}` : "servono almeno 3 video")}
      ${c.tempoReale48h != null ? tile("Views ultime 48 ore", K.compatto(c.tempoReale48h), "in tempo reale da Studio") : ""}
      ${tile("CTR tipico", bL.ctr != null ? K.nf(bL.ctr, 1) + "%" : "–", "percentuale di clic sulle copertine")}
      ${tile("% vista tipica", bL.perc != null ? K.nf(bL.perc, 0) + "%" : "–", bL.durata ? `su video di ~${Math.round(bL.durata / 60)} min` : "")}
    </div>`;
  }

  traguardi(tr) {
    if (!tr.length) return `<p class="muted">Inserisci iscritti e ore per vedere i traguardi.</p>`;
    return `<div class="pl-goals">${tr.map((t) => {
      const fatto = t.valore != null && t.valore >= t.obiettivo && (t.condIscritti !== false);
      const pct = t.valore != null ? Math.min(100, (t.valore / t.obiettivo) * 100) : 0;
      const quando = fatto ? `<span class="ok">✓ Raggiunto</span>` : t.quando ? `<b>${cap(K.dataIt(t.quando, { month: "long", year: "numeric" }))}</b><small>${tra(t.quando)}</small>` : `<b>oltre 2 anni</b><small>al ritmo attuale</small>`;
      return `<div class="pl-goal ${fatto ? "done" : ""}">
        <span class="ico">${t.icona}</span>
        <div class="txt"><b>${esc(t.nome)}</b>${t.dettaglio ? `<small>${esc(t.dettaglio)}</small>` : ""}
          <i class="pl-bar"><i style="width:${pct}%"></i></i>
          <small class="muted">${K.nf(t.valore)} / ${K.nf(t.obiettivo)} ${t.unita}${t.condIscritti === false ? " · servono anche 1.000 iscritti" : ""}</small>
          ${t.avviso ? `<small class="warn">⚠ ${esc(t.avviso)}</small>` : ""}
        </div>
        <div class="when">${quando}</div></div>`;
    }).join("")}</div>`;
  }

  piano(pi, bL, pro) {
    const s28 = K.stimaVideo(bL, 28);
    const voce = (v) => {
      if (v.libero) return `<button class="pl-slot free" data-a="riempi" data-sett="${esc(K.dataIt(v._sett, { day: "numeric", month: "long" }))}">＋ Slot libero<small>chiedi un'idea a Strategia</small></button>`;
      const st = v.stima ? esc(v.stima) : v.tipo === "lungo" && s28 ? `${K.compatto(s28.lo)}–${K.compatto(s28.hi)} views in 28 gg` : "";
      return `<div class="pl-slot ${v.tipo}" ${v.video ? `data-a="video" data-cart="${esc(v.video.cartella)}"` : ""}>
        <b>${v.tipo === "short" ? "▮ " : ""}${esc(v.titolo || "Video")}</b>
        <small>${esc(v.fase || (v.dalCalendario ? "dal calendario" : ""))}</small>
        ${v.prog ? `<i class="pl-bar thin"><i style="width:${Math.round(v.prog * 100)}%"></i></i>` : ""}
        ${st ? `<small class="est">≈ ${st}</small>` : ""}</div>`;
    };
    const oggi = new Date();
    const sett = pi.settimane.map((s) => {
      for (const v of s.voci) v._sett = s.inizio;
      const now = oggi >= s.inizio && oggi <= new Date(s.fine.getTime() + K.DAY);
      const shorts = s.voci.filter((v) => v.tipo === "short");
      return `<div class="pl-week ${now ? "now" : ""}"><header>${now ? "Questa settimana" : K.dataIt(s.inizio, { day: "numeric", month: "short" }) + " – " + K.dataIt(s.fine, { day: "numeric", month: "short" })}</header>
        ${s.voci.filter((v) => v.tipo === "lungo").map(voce).join("")}
        ${shorts.length ? shorts.map(voce).join("") : ""}
        ${s.shortsLiberi ? `<small class="muted">+ ${s.shortsLiberi} short da fare</small>` : ""}</div>`;
    }).join("");
    const dp = pi.daProgrammare.length ? `<div class="pl-unsched"><small class="muted">In produzione senza data di uscita:</small> ${pi.daProgrammare.map((v) => `<button class="tag" data-a="video" data-cart="${esc(v.video.cartella)}">${esc(v.titolo)}</button>`).join(" ")}</div>` : "";
    return `<div class="pl-weeks">${sett}</div>${dp}`;
  }

  analisi(an) {
    const L = an.lunghi;
    if (!L.length) return `<p class="muted">Importa l'export di YouTube Studio per vedere come sono andati i tuoi video.</p>`;
    const ok = L.filter((v) => v.vsMediana != null);
    const top = [...ok].sort((a, b) => b.vsMediana - a.vsMediana).slice(0, 3), flop = [...ok].sort((a, b) => a.vsMediana - b.vsMediana).slice(0, 3);
    const riga = (v) => `<li><span class="pct ${v.vsMediana >= 0 ? "up" : "down"}">${v.vsMediana >= 0 ? "▲ +" : "▼ "}${Math.round(v.vsMediana * 100)}%</span><span>${esc(v.titolo)}</span><small class="muted">${K.compatto(v.views)} views · CTR ${K.nf(v.ctr, 1)}% · ${K.nf(v.perc, 0)}% vista</small></li>`;
    const ind = an.indizi.length ? `<div class="pl-hints"><b>Cosa sembra funzionare</b> <small class="muted">(indizi dai tuoi dati, da confermare)</small><ul>${an.indizi.map((i) => `<li>${esc(i.testo)}</li>`).join("")}</ul></div>` : "";
    return `
      <div class="pl-chart tall" id="ch-video"></div>
      <div class="pl-legend"><span><i style="background:${C.blu}"></i>sopra la tua mediana</span><span><i style="background:${C.aran}"></i>sotto la tua mediana</span><span class="muted">altezza = quanto sopra/sotto, gia' corretto per l'eta' del video</span></div>
      <div class="pl-grid3">
        <div><h4>I 3 migliori</h4><ul class="pl-list">${top.map(riga).join("")}</ul></div>
        <div><h4>I 3 da capire</h4><ul class="pl-list">${flop.map(riga).join("")}</ul></div>
        <div>${ind}<button class="ghost" data-a="analisi">Fai analizzare a ${esc(window.UC_NOMI?.ana || "Paolo")} (Analytics)</button></div>
      </div>
      <details class="pl-table"><summary>Tutti i video (${L.length + an.shorts.length})</summary>
        <table><thead><tr><th>Uscito</th><th>Titolo</th><th>Tipo</th><th class="n">Views</th><th class="n">vs mediana</th><th class="n">CTR</th><th class="n">% vista</th><th class="n">Iscritti</th></tr></thead>
        <tbody>${[...L, ...an.shorts].sort((a, b) => b.data.localeCompare(a.data)).map((v) => `<tr><td>${K.dataIt(v.data, { day: "numeric", month: "short", year: "2-digit" })}</td><td>${esc(v.titolo)}</td><td>${v.tipo === "short" ? "Short" : "Lungo"}</td><td class="n">${K.nf(v.views)}</td><td class="n ${v.vsMediana >= 0 ? "up" : "down"}">${v.vsMediana == null ? "–" : (v.vsMediana >= 0 ? "+" : "") + Math.round(v.vsMediana * 100) + "%"}</td><td class="n">${v.ctr != null ? K.nf(v.ctr, 1) + "%" : "–"}</td><td class="n">${v.perc != null ? K.nf(v.perc, 0) + "%" : "–"}</td><td class="n">${K.nf(v.iscritti)}</td></tr>`).join("")}</tbody></table>
      </details>`;
  }

  // ------------------------------------------------------------------ grafici (SVG, con tooltip)
  grafici(pro, canale) {
    const anno = pro.serie.filter((s) => s.g <= 365 && s.g % 3 === 0);
    if (canale.iscritti != null) {
      const soglie = [1000, 2000, 3000, 5000, 10000, 25000, 50000, 100000].filter((x) => x > canale.iscritti && x < (anno[anno.length - 1].iscritti || 0) * 1.15).slice(0, 2);
      linea(this.el.querySelector("#ch-isc"), anno.map((s) => ({ x: s.t, y: s.iscritti })), { soglie: soglie.map((y) => ({ y, nome: K.nf(y) })), fmt: (v) => K.nf(v), tip: this.tip, nome: "iscritti" });
    } else this.el.querySelector("#ch-isc").innerHTML = `<p class="muted small">Inserisci gli iscritti per vedere la curva.</p>`;
    const sogOre = [{ y: 4000, nome: "4.000 ore" }];
    if (anno.some((s) => s.t >= Date.parse(K.CAMBIO_YPP))) sogOre.push({ y: 8000, nome: "8.000 ore (dal 1/2/2027)", da: Date.parse(K.CAMBIO_YPP) });
    linea(this.el.querySelector("#ch-ore"), anno.map((s) => ({ x: s.t, y: s.ore })), { soglie: canale.giaPartner ? [] : sogOre, fmt: (v) => K.nf(v) + " ore", tip: this.tip, nome: "ore", marcatore: canale.giaPartner ? null : { x: Date.parse(K.CAMBIO_YPP), nome: "nuove regole" } });
    const L = (this.ultimo.an.lunghi || []).filter((v) => v.vsMediana != null).slice(0, 24).reverse();
    const el = this.el.querySelector("#ch-video");
    if (el) barre(el, L, this.tip);
  }

  // ------------------------------------------------------------------ azioni
  async click(e) {
    const b = e.target.closest("[data-a]"); if (!b) return;
    e.preventDefault();
    const a = b.dataset.a;
    if (a === "sync") { this.sync = { stato: "in_corso" }; this.render(); const r = await this.api.syncCanale?.(); if (!r?.ok) { this.sync = null; this.render(); this.toast(r?.error || "Aggiornamento gia' in corso"); } }
    if (a === "importa") {
      const r = await this.api.importCanale();
      if (r?.ok) { this.esempio = false; this.dati = r.dati; this.render(); this.toast(`Importati ${r.video} video${r.giorni ? ` e ${r.giorni} giorni di grafico` : ""}.`); }
      else if (r?.error) this.toast(r.error);
    }
    if (a === "numeri") this.modaleNumeri();
    if (a === "esempio") { this.esempio = true; this.render(); }
    if (a === "esci-esempio") { this.esempio = false; this.render(); }
    if (a === "studio") this.api.openExternal("https://studio.youtube.com/");
    if (a === "riempi") this.chiedi(`Strategia, proponimi 3 idee per il video lungo della settimana del ${b.dataset.sett}, con il segnale di domanda di ognuna. Poi aggiorna calendario-editoriale.md con quella che consigli.`);
    if (a === "analisi") this.chiedi(`Analytics, guarda .ufficio/canale.json e l'ultimo export in analisi/: dimmi perche' i 3 video migliori hanno funzionato, cosa e' andato storto nei 3 peggiori e 3 azioni concrete per il prossimo video. Aggiorna registro-lezioni.md.`);
    if (a === "video") { const v = this.videos.find((x) => x.cartella === b.dataset.cart); if (v) this.apriVideo(v); }
  }

  modaleNumeri() {
    const c = this.dati?.canale || {};
    const cad = c.cadenza || { lunghi: 1, shorts: 3 };
    const m = document.createElement("div"); m.className = "pl-modal";
    m.innerHTML = `<form class="sheet small">
      <header><div><h2>Numeri del canale</h2><p class="muted">Li trovi in YouTube Studio › Guadagni (barra verso la monetizzazione) e nella Dashboard.</p></div><button type="button" class="icon" data-x>✕</button></header>
      <div class="body">
        <label>Iscritti oggi <input name="iscritti" type="number" min="0" value="${c.iscritti ?? ""}" placeholder="es. 2520"></label>
        <label>Ore di visualizzazione pubbliche, ultimi 12 mesi <input name="ore12m" type="number" min="0" value="${c.ore12m ?? ""}" placeholder="es. 1850"></label>
        <label>Views Shorts, ultimi 90 giorni <small class="muted">(facoltativo)</small><input name="shorts90" type="number" min="0" value="${c.shorts90 ?? ""}"></label>
        <label>Sei gia' nel Programma partner (monetizzato)?
          <select name="giaPartner"><option value="">Non lo so</option><option value="no" ${c.giaPartner === false ? "selected" : ""}>No, non ancora</option><option value="si" ${c.giaPartner === true ? "selected" : ""}>Si'</option></select></label>
        <div class="row2"><label>Video lunghi a settimana <input name="lunghi" type="number" min="0" max="7" value="${cad.lunghi}"></label>
        <label>Shorts a settimana <input name="shorts" type="number" min="0" max="21" value="${cad.shorts}"></label></div>
        <p class="muted small">Ogni volta che aggiorni i numeri la plancia salva una "foto": dopo un paio di settimane usa il tuo ritmo vero di crescita.</p>
      </div>
      <footer><button type="button" class="ghost" data-x>Annulla</button><button class="primary">Salva</button></footer></form>`;
    document.body.appendChild(m);
    const chiudi = () => m.remove();
    m.querySelectorAll("[data-x]").forEach((x) => (x.onclick = chiudi));
    m.onclick = (e) => { if (e.target === m) chiudi(); };
    m.querySelector("form").onsubmit = async (e) => {
      e.preventDefault();
      const f = new FormData(e.target);
      const gp = f.get("giaPartner");
      const patch = { iscritti: f.get("iscritti"), ore12m: f.get("ore12m"), shorts90: f.get("shorts90"), giaPartner: gp === "si" ? true : gp === "no" ? false : null,
        cadenza: { lunghi: f.get("lunghi"), shorts: f.get("shorts") } };
      const r = await this.api.saveCanale(patch);
      if (r) this.dati = r; else this.toast("Prima scegli la cartella dell'ufficio.");
      this.esempio = false; chiudi(); this.render();
    };
  }
}

const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
function tra(t) {
  const g = Math.round((t - Date.now()) / K.DAY);
  if (g <= 0) return "a giorni";
  if (g < 14) return `tra ${g} giorni`;
  if (g < 60) return `tra ${Math.round(g / 7)} settimane`;
  return `tra ${Math.round(g / 30.4)} mesi`;
}

// ------------------------------------------------------------------ mini libreria grafici
function svg(tag, attr = {}, parent) { const n = document.createElementNS(SVGNS, tag); for (const [k, v] of Object.entries(attr)) n.setAttribute(k, v); if (parent) parent.appendChild(n); return n; }
function mostraTip(tip, e, html) {
  tip.innerHTML = html; tip.classList.remove("hidden");
  const r = tip.getBoundingClientRect();
  let x = e.clientX + 14, y = e.clientY + 14;
  if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 14;
  if (y + r.height > innerHeight - 8) y = e.clientY - r.height - 14;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const nascondiTip = (tip) => tip.classList.add("hidden");
const tick = (min, max, n = 4) => {
  const span = max - min || 1, step0 = span / n, mag = 10 ** Math.floor(Math.log10(step0)), step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= step0);
  const out = []; for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(v); return out;
};

function linea(el, punti, { soglie = [], fmt, tip, nome, marcatore }) {
  el.innerHTML = "";
  const W = el.clientWidth || 420, H = 190, m = { l: 48, r: 12, t: 12, b: 24 };
  const pts = punti.filter((p) => p.y != null && Number.isFinite(p.y));
  if (pts.length < 2) { el.innerHTML = `<p class="muted small">Servono piu' dati.</p>`; return; }
  const x0 = pts[0].x, x1 = pts[pts.length - 1].x;
  const ys = pts.map((p) => p.y).concat(soglie.map((s) => s.y));
  let y0 = Math.min(...pts.map((p) => p.y)), y1 = Math.max(...ys);
  y0 = Math.max(0, y0 - (y1 - y0) * 0.1); y1 = y1 * 1.04;
  const X = (x) => m.l + ((x - x0) / (x1 - x0)) * (W - m.l - m.r), Y = (y) => H - m.b - ((y - y0) / (y1 - y0 || 1)) * (H - m.t - m.b);
  const s = svg("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": nome }, el);
  for (const t of tick(y0, y1)) { svg("line", { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), stroke: C.grid }, s); const tx = svg("text", { x: m.l - 6, y: Y(t) + 4, "text-anchor": "end", class: "ax" }, s); tx.textContent = K.compatto(t); }
  for (let i = 0; i <= 4; i++) { const t = x0 + ((x1 - x0) * i) / 4; const tx = svg("text", { x: X(t), y: H - 6, "text-anchor": i === 0 ? "start" : i === 4 ? "end" : "middle", class: "ax" }, s); tx.textContent = K.dataIt(t, { month: "short", year: "2-digit" }); }
  if (marcatore && marcatore.x > x0 && marcatore.x < x1) { svg("line", { x1: X(marcatore.x), x2: X(marcatore.x), y1: m.t, y2: H - m.b, stroke: C.muto, "stroke-dasharray": "2 3" }, s); const tx = svg("text", { x: X(marcatore.x) + 4, y: H - m.b - 6, class: "ax" }, s); tx.textContent = marcatore.nome; }
  for (const so of soglie) {
    if (so.y > y1) continue;
    const xa = so.da ? Math.max(x0, so.da) : x0;
    svg("line", { x1: X(xa), x2: W - m.r, y1: Y(so.y), y2: Y(so.y), stroke: C.giallo, "stroke-dasharray": "5 4", "stroke-width": 1.5 }, s);
    const tx = svg("text", { x: W - m.r - 2, y: Y(so.y) - 5, "text-anchor": "end", class: "ax goal" }, s); tx.textContent = "◆ " + so.nome;
  }
  const d = pts.map((p, i) => `${i ? "L" : "M"}${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`).join("");
  svg("path", { d: d + `L${X(x1)},${H - m.b}L${X(x0)},${H - m.b}Z`, fill: "url(#g-" + nome + ")" }, s);
  const gr = svg("linearGradient", { id: "g-" + nome, x1: 0, x2: 0, y1: 0, y2: 1 }, svg("defs", {}, s));
  svg("stop", { offset: 0, "stop-color": C.blu, "stop-opacity": 0.28 }, gr); svg("stop", { offset: 1, "stop-color": C.blu, "stop-opacity": 0 }, gr);
  svg("path", { d, fill: "none", stroke: C.blu, "stroke-width": 2, "stroke-linejoin": "round" }, s);
  const cross = svg("line", { y1: m.t, y2: H - m.b, stroke: C.muto, opacity: 0 }, s), dot = svg("circle", { r: 5, fill: C.blu, stroke: "#171a25", "stroke-width": 2, opacity: 0 }, s);
  const hit = svg("rect", { x: m.l, y: 0, width: W - m.l - m.r, height: H, fill: "transparent" }, s);
  hit.addEventListener("mousemove", (e) => {
    const r = s.getBoundingClientRect(), xv = x0 + ((e.clientX - r.left - m.l) / (W - m.l - m.r)) * (x1 - x0);
    const p = pts.reduce((a, b) => (Math.abs(b.x - xv) < Math.abs(a.x - xv) ? b : a));
    cross.setAttribute("x1", X(p.x)); cross.setAttribute("x2", X(p.x)); cross.setAttribute("opacity", 0.6);
    dot.setAttribute("cx", X(p.x)); dot.setAttribute("cy", Y(p.y)); dot.setAttribute("opacity", 1);
    mostraTip(tip, e, `<small>${K.dataIt(p.x, { day: "numeric", month: "long", year: "numeric" })}</small><b>${fmt(p.y)}</b><small class="muted">stima</small>`);
  });
  hit.addEventListener("mouseleave", () => { cross.setAttribute("opacity", 0); dot.setAttribute("opacity", 0); nascondiTip(tip); });
}

function barre(el, video, tip) {
  el.innerHTML = "";
  if (!video.length) return;
  const W = el.clientWidth || 700, H = 220, m = { l: 44, r: 8, t: 10, b: 10 };
  const vals = video.map((v) => v.vsMediana);
  const lim = Math.max(0.5, ...vals.map(Math.abs)) * 1.05;
  const Y = (v) => m.t + ((lim - v) / (2 * lim)) * (H - m.t - m.b);
  const s = svg("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "video rispetto alla mediana" }, el);
  for (const t of [-1, -0.5, 0, 0.5, 1, 2, 3].filter((t) => Math.abs(t) <= lim)) {
    svg("line", { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), stroke: t === 0 ? "rgba(255,255,255,.35)" : C.grid }, s);
    const tx = svg("text", { x: m.l - 6, y: Y(t) + 4, "text-anchor": "end", class: "ax" }, s); tx.textContent = t === 0 ? "mediana" : (t > 0 ? "+" : "") + Math.round(t * 100) + "%";
  }
  const bw = (W - m.l - m.r) / video.length, w = Math.max(4, Math.min(28, bw - 4));
  video.forEach((v, i) => {
    const x = m.l + i * bw + (bw - w) / 2, y = Y(Math.max(0, v.vsMediana)), h = Math.max(2, Math.abs(Y(v.vsMediana) - Y(0)));
    const up = v.vsMediana >= 0, r = Math.min(4, w / 2, h);
    const p = up ? `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`
      : `M${x},${Y(0)}V${Y(0) + h - r}Q${x},${Y(0) + h} ${x + r},${Y(0) + h}H${x + w - r}Q${x + w},${Y(0) + h} ${x + w},${Y(0) + h - r}V${Y(0)}Z`;
    svg("path", { d: p, fill: up ? C.blu : C.aran }, s);
    const hit = svg("rect", { x: m.l + i * bw, y: 0, width: bw, height: H, fill: "transparent" }, s);
    hit.addEventListener("mousemove", (e) => mostraTip(tip, e, `<b>${esc(v.titolo)}</b><small>${K.dataIt(v.data)} · ${Math.round(v.eta)} giorni fa</small>
      <span>${K.nf(v.views)} views · <b class="${up ? "up" : "down"}">${up ? "+" : ""}${Math.round(v.vsMediana * 100)}%</b> vs mediana</span>
      <small>CTR ${K.nf(v.ctr, 1)}% · ${K.nf(v.perc, 0)}% vista · ${K.nf(v.iscritti)} iscritti</small>`));
    hit.addEventListener("mouseleave", () => nascondiTip(tip));
  });
}

// ------------------------------------------------------------------ dati di esempio (inventati, dichiarati come tali)
let _es = null;
function esempio() {
  if (_es) return _es;
  let seme = 7; const rnd = () => ((seme = (seme * 16807) % 2147483647) / 2147483647);
  const temi = ["Pista di Coppa del Mondo con la bici piu' economica", "Ho provato le gomme da 50 euro", "Enduro sotto la neve", "Setup sospensioni in 10 minuti", "Bike park di Pila: prima volta", "Vs mio padre in discesa", "La salita piu' dura delle Alpi", "eMTB contro muscolare", "Ho rotto il telaio", "Trail abbandonato: lo sistemo io", "Freni: quali comprare nel 2026", "Primo drop da 2 metri", "Ho seguito un pro per un giorno", "Bici da 300 vs 3000 euro", "Tutto il mio equipaggiamento", "Notturna in MTB", "Gara enduro: com'e' andata", "Riparo una bici trovata nel bosco"];
  const video = []; const oggi = Date.now();
  for (let i = 0; i < 26; i++) {
    const eta = 6 + i * 13 + Math.floor(rnd() * 5), q = Math.exp((rnd() - 0.45) * 1.6) * (1 + (26 - i) / 40);
    const pot = 1500 * q, views = Math.round(pot * K.curva(eta)), dur = 480 + Math.floor(rnd() * 600), perc = 32 + rnd() * 22;
    video.push({ id: "v" + i, titolo: temi[i % temi.length] + (i >= temi.length ? " (parte 2)" : ""), data: new Date(oggi - eta * K.DAY).toISOString().slice(0, 10), tipo: "lungo", durata: dur, views,
      ore: Math.round((views * dur * perc) / 100 / 3600), iscritti: Math.round(views * (0.006 + rnd() * 0.01)), ctr: +(3 + rnd() * 5 + (q > 1.4 ? 1.5 : 0)).toFixed(1), perc: +perc.toFixed(1) });
  }
  for (let i = 0; i < 40; i++) {
    const eta = 2 + i * 8, views = Math.round(2500 * Math.exp((rnd() - 0.5) * 2) * K.curva(eta, "short"));
    video.push({ id: "s" + i, titolo: "Short · " + temi[(i * 5) % temi.length], data: new Date(oggi - eta * K.DAY).toISOString().slice(0, 10), tipo: "short", durata: 30 + Math.floor(rnd() * 30), views, ore: Math.round(views * 0.006), iscritti: Math.round(views * 0.002), ctr: null, perc: 70 + rnd() * 30 });
  }
  const st = [{ data: new Date(oggi - 45 * K.DAY).toISOString().slice(0, 10), iscritti: 2380, ore12m: 2850 }, { data: new Date(oggi).toISOString().slice(0, 10), iscritti: 2520, ore12m: 3050 }];
  _es = { esempio: true, iscritti: 2520, ore12m: 3050, giaPartner: false, cadenza: { lunghi: 1, shorts: 3 }, storico: st, video, giornaliero: [] };
  return _es;
}
function esempioProduzione() {
  const d = (g) => { const x = new Date(Date.now() + g * K.DAY); return `${x.getDate()}/${x.getMonth() + 1}/${x.getFullYear()}`; };
  const cat = (n, f) => Array.from({ length: n }, (_, i) => ({ stato: i < f ? "fatto" : "da_fare" }));
  return [
    { cartella: "es1", titolo: "Pista di Coppa del Mondo con la bici piu' economica", fase: "Montaggio", uscita: d(5), catena: cat(10, 6) },
    { cartella: "es2", titolo: "Ho seguito un pro per un giorno", fase: "Script", uscita: d(13), catena: cat(10, 2) },
    { cartella: "es3", titolo: "Bike park di Pila: seconda volta", fase: "Idea approvata", uscita: "", catena: cat(10, 1) },
  ];
}
