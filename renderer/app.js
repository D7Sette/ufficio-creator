import REP from "./reparti.js";
import { Office3D } from "./office3d.js";
import { marked } from "./vendor/marked.esm.js";
import DOMPurify from "./vendor/purify.es.mjs";
import { createDemoApi, simulation } from "./demo.js";
import { Plancia } from "./plancia.js";

const api = window.ufficio || createDemoApi();
const R = Object.fromEntries(REP.reparti.map((r) => [r.id, { ...r }]));
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const md = (s) => DOMPurify.sanitize(marked.parse(s || "", { breaks: true }));
const S = { busy: false, setup: null, videos: [], current: null, work: null, stopSim: null, diary: 0 };

// ------------------------------------------------------------------ avatar (ritratti renderizzati in Blender)
function avatarSrc(id) { return `${window.UC_ASSETS || "../assets/"}ritratti/${id}.png`; }
function fallbackAvatar(id) {
  const r = R[id], ini = (r.nome || "?").slice(0, 1).toUpperCase();
  return "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"><rect width="80" height="80" rx="18" fill="${r.colore}"/><text x="40" y="52" font-size="34" font-family="Helvetica" font-weight="700" text-anchor="middle" fill="#14161f">${ini}</text></svg>`);
}
function hydrateAvatars(root = document) {
  root.querySelectorAll("img.avatar[data-id]").forEach((img) => {
    if (img.dataset.done) return; img.dataset.done = 1;
    img.onerror = () => { img.onerror = null; img.src = fallbackAvatar(img.dataset.id); };
    img.src = avatarSrc(img.dataset.id);
  });
}

// ------------------------------------------------------------------ ufficio 3D
const office = new Office3D($("#stage"), REP.reparti, {
  onPick: (id) => openWorker(id),
  onReady: () => { $("#loading").classList.add("gone"); applyNames(); refreshVideos(); },
});
function applyNames() { window.UC_NOMI = Object.fromEntries(Object.values(R).map((r) => [r.id, r.nome])); for (const r of Object.values(R)) office.setName(r.id, r.nome); $("#dir-name").textContent = R.dir.nome; }

// ------------------------------------------------------------------ diario
function diary(id, text) {
  const li = document.createElement("li");
  const d = new Date();
  li.innerHTML = `<time>${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}</time><i style="background:${R[id]?.colore || "#888"}"></i><span><b>${esc(R[id]?.nome || "")}</b> ${esc(text)}</span>`;
  const ol = $("#diary-list"); ol.prepend(li);
  while (ol.children.length > 120) ol.lastChild.remove();
  $("#diary-count").textContent = ++S.diary;
}

// ------------------------------------------------------------------ chat
const box = $("#messages");
function scroll() { box.scrollTop = box.scrollHeight; }
function addMsg(cls, html) { const d = document.createElement("div"); d.className = "msg " + cls; d.innerHTML = html; box.appendChild(d); scroll(); return d; }
let live = null; // bolla del Direttore che si sta scrivendo
function liveAppend(t) {
  if (!live) { live = addMsg("dir typing", ""); live._raw = ""; }
  live._raw += t; live.innerHTML = md(live._raw); scroll();
}
function liveClose(full) {
  if (!live && full) { live = addMsg("dir", ""); live._raw = ""; }
  if (!live) return;
  live._raw = full ?? live._raw; live.innerHTML = md(live._raw); live.classList.remove("typing"); live = null; scroll();
}
function workLog() {
  if (!S.work) {
    const d = document.createElement("details"); d.className = "work"; d.open = true;
    d.innerHTML = `<summary><span>L'ufficio al lavoro</span><span class="n">0 passi</span></summary><ul></ul>`;
    box.appendChild(d); S.work = { el: d, n: 0, items: {} };
  }
  return S.work;
}
function workItem(id, k, text, agent) {
  const w = workLog();
  const li = document.createElement("li"); if (agent) li.className = "agent";
  li.innerHTML = `<i style="background:${R[k]?.colore || "#888"}"></i><span><b>${esc(R[k]?.nome || "")}</b> · ${esc(text)}</span>`;
  w.el.querySelector("ul").appendChild(li); w.items[id] = li;
  w.el.querySelector(".n").textContent = `${++w.n} passi`;
  if (live) liveClose(); else scroll();
}
function setBusy(b, label) {
  S.busy = b;
  $("#btn-send").classList.toggle("hidden", b); $("#btn-stop").classList.toggle("hidden", !b);
  const st = $("#dir-state"); st.textContent = b ? (label || "al lavoro") : "in ufficio"; st.classList.toggle("busy", b);
}

async function sendText(text) {
  text = text.trim(); if (!text) return;
  if (S.stopSim) { S.stopSim(); S.stopSim = null; }
  addMsg("me", esc(text));
  S.work = null; setBusy(true, "legge…");
  office.setWorking("dir", true, "Ci penso…");
  const ok = await api.say(text);
  if (!ok) { setBusy(false); office.setWorking("dir", false); }
}

// ------------------------------------------------------------------ eventi da Claude Code (o dalla simulazione)
function onEvent(e) {
  switch (e.t) {
    case "starting": pill("busy", "Avvio il Direttore…"); break;
    case "init": pill("ok", "Collegato a Claude" + (e.model ? " · " + shortModel(e.model) : "")); break;
    case "status": if (e.status === "requesting") setBusy(true, "pensa…"); break;
    case "thinking": if (e.k === "dir") office.say("dir", "Ci penso…", 4000); break;
    case "delta": if (e.k === "dir" && !e.sub) { liveAppend(e.text); setBusy(true, "scrive…"); office.setWorking("dir", true); } break;
    case "text":
      if (e.k === "dir" && !e.sub) liveClose(e.text);
      else if (e.sub) office.say(e.k, e.text.replace(/[#*`|]/g, "").slice(0, 140), 7000);
      break;
    case "agent-start":
      workItem(e.id, e.k, e.description || "al lavoro", true);
      office.setWorking(e.k, true, e.description || "Al lavoro"); office.visit(e.k, "Ti passo il lavoro");
      diary(e.k, "inizia: " + (e.description || "")); break;
    case "tool":
      workItem(e.id, e.k, e.summary);
      if (e.k !== "dir") { office.setWorking(e.k, true, e.summary); } else office.say("dir", e.summary, 5000);
      break;
    case "tool-end": { const li = S.work?.items[e.id]; if (li && e.ok) li.classList.add("ok"); break; }
    case "agent-end": {
      const li = S.work?.items[e.id]; if (li) li.classList.add(e.ok ? "ok" : "bad");
      office.setDone(e.k, e.ok); diary(e.k, e.ok ? "ha consegnato" : "ha avuto un problema"); refreshVideos(); break;
    }
    case "result":
      liveClose(); setBusy(false); office.setWorking("dir", false);
      for (const r of Object.values(R)) if (r.id !== "tu") office.setWorking(r.id, false);
      if (S.work) { S.work.el.open = false; S.work = null; }
      if (!e.ok && e.subtype !== "success") addMsg("err", esc("Il Direttore si e' fermato: " + (e.subtype || "errore") + (e.text ? "\n" + e.text : "")));
      refreshVideos(); break;
    case "exit":
      liveClose(); setBusy(false); office.setWorking("dir", false);
      if (e.code && e.code !== 0 && !/SIG/.test(e.signal || "")) {
        const login = /log ?in|auth|api key|credential|401/i.test(e.stderr || "");
        addMsg("err", esc(login ? "Claude Code chiede di fare l'accesso. Apri Impostazioni › Collegamento e premi “Accedi”." : "Il Direttore si e' interrotto.\n" + (e.stderr || "").slice(-600)));
        pill("err", login ? "Serve l'accesso" : "Interrotto");
      } else pill("ok", "Collegato a Claude");
      break;
    case "error": addMsg("err", esc(e.text)); break;
    case "need-setup": openSetup(); break;
    case "limits": if (e.info && e.info.status && e.info.status !== "allowed") addMsg("sys", "Limite di utilizzo di Claude raggiunto: il Direttore riprende quando si libera."); break;
    case "sim-say": addMsg("dir", md(e.text)); break;
    case "sim-user": addMsg("me", esc(e.text)); break;
    case "sim-videos": S.videos = e.videos; renderVideos(); break;
    case "sim-end": setBusy(false); office.setWorking("dir", false); S.stopSim = null; toast("Simulazione finita"); break;
  }
}
api.onClaude(onEvent);
const shortModel = (m) => (m || "").replace(/^claude-/, "").replace(/-\d{8}$/, "");

// ------------------------------------------------------------------ video in produzione
async function refreshVideos() { try { S.videos = await api.videos(); renderVideos(); } catch (e) { console.error(e); } }
api.onVideos((v) => { S.videos = v; renderVideos(); });
function statusMap(v) {
  const pr = { in_corso: 4, rifare: 3, bloccato: 3, da_fare: 1, fatto: 2 };
  const m = {};
  for (const c of v?.catena || []) { if (!c.id) continue; if (!m[c.id] || (pr[c.stato] || 0) > (pr[m[c.id]] || 0)) m[c.id] = c.stato; }
  return m;
}
function renderVideos() {
  plancia.setVideos(S.videos);
  const list = $("#video-list");
  if (!S.videos.length) { list.innerHTML = `<p class="muted">Nessun video ancora. Scrivi al Direttore: “Nuovo video”.</p>`; office.setWaiting("tu", null); return; }
  list.innerHTML = "";
  S.videos.slice(0, 8).forEach((v, i) => {
    const tocca = /creator|damiano|\btu\b/i.test(v.chi || "");
    const d = document.createElement("div"); d.className = "video";
    d.innerHTML = `<b>${esc(v.titolo)}</b><div class="fase">${esc(v.fase || "")}${v.uscita ? " · esce " + esc(v.uscita) : ""}</div>
      <div class="chain">${v.catena.filter((c) => !c.decisione).map((c) => `<span class="${esc(c.stato)}" title="${esc(c.fase + " · " + c.reparto + " · " + c.stato.replace("_", " "))}"></span>`).join("")}</div>
      ${v.prossima ? `<div class="next ${tocca ? "tu" : ""}">${tocca ? "Tocca a te: " : "Prossimo: "}${esc(v.prossima)}</div>` : ""}`;
    d.onclick = () => api.open("video/" + v.cartella);
    list.appendChild(d);
    if (i === 0) {
      S.current = v; office.setStatus(statusMap(v));
      office.setWaiting("tu", tocca ? "Tocca a te: " + (v.prossima || "").slice(0, 80) : null);
    }
  });
}

// ------------------------------------------------------------------ stato del collegamento
function pill(cls, text) { const p = $("#pill-claude"); p.className = "pill " + cls; p.querySelector("span").textContent = text; }
async function checkSetup(open) {
  const s = (S.setup = await api.checkSetup());
  if (api.demo) { pill("warn", "Anteprima: non collegata"); return s; }
  if (!s.claude) pill("err", "Claude Code non installato");
  else if (!s.office) pill("err", "Scegli la cartella dell'ufficio");
  else if (!s.reparti) pill("warn", "Reparti da installare");
  else pill("ok", "Pronto · " + (s.version || "Claude Code").replace(/\s*\(Claude Code\)/, ""));
  if (s.officeDir) $("#office-name").textContent = s.officeDir.split("/").pop();
  if (open || !s.claude || !s.office || !s.reparti) openSetup();
  return s;
}

// ------------------------------------------------------------------ modali
function modal(html, cls) {
  const m = $("#modal"), sh = $("#sheet"); sh.innerHTML = html; sh.className = "sheet " + (cls || ""); m.classList.remove("hidden");
  hydrateAvatars(sh);
  sh.querySelectorAll("[data-close]").forEach((b) => (b.onclick = closeModal));
  return sh;
}
function closeModal() { $("#modal").classList.add("hidden"); }
$("#modal").addEventListener("mousedown", (e) => { if (e.target.id === "modal") closeModal(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });
function toast(t) { const el = $("#toast"); el.textContent = t; el.classList.remove("hidden"); clearTimeout(el._t); el._t = setTimeout(() => el.classList.add("hidden"), 2600); }

async function openSetup() {
  const s = S.setup || (await api.checkSetup());
  const step = (n, ok, title, desc, btns) => `<div class="step ${ok ? "ok" : "bad"}"><span class="n">${ok ? "✓" : n}</span><div><b>${title}</b><small>${desc}</small></div><div class="row">${btns || ""}</div></div>`;
  const sh = modal(`<header><span class="logo">UC</span><div><h2>Collegamento dell'ufficio</h2><p>Quattro controlli, una volta sola.</p></div><button class="icon close" data-close>✕</button></header>
  <div class="body"><div class="steps">
    ${step(1, !!s.claude, "Claude Code sul Mac", s.claude ? `Trovato: ${esc(s.version || s.claude)}` : "Il Direttore lavora con Claude Code. Si installa con un comando ufficiale nel Terminale.",
      s.claude ? "" : `<button class="primary" id="s-inst">Installa</button><button class="ghost" id="s-re">Ricontrolla</button>`)}
    ${step(2, S.pingOk, "Accesso al tuo account Claude", S.pingOk ? "Collegato: il Direttore risponde." : "Usa il tuo abbonamento Claude: nessuna chiave da copiare.",
      `<button class="ghost" id="s-ping">Prova</button><button class="ghost" id="s-login">Accedi</button>`)}
    ${step(3, !!s.office, "Cartella dell'ufficio", s.officeDir ? esc(s.officeDir) : "Di solito e' Documenti › Ufficio Creator.", `<button class="ghost" id="s-folder">${s.officeDir ? "Cambia" : "Scegli"}</button>`)}
    ${step(4, !!s.reparti, "Reparti come dipendenti", s.reparti ? "Installati: 12 reparti con skill, memoria e permessi." : "Copia nella cartella i 12 dipendenti (.claude/agents) e le loro skill. Non tocca i tuoi video.",
      `<button class="${s.reparti ? "ghost" : "primary"}" id="s-rep">${s.reparti ? "Aggiorna" : "Installa"}</button>`)}
  </div><p class="muted" id="s-msg" style="margin-top:12px"></p>
  <div id="s-cmd" style="display:none;margin-top:8px"><small class="muted">Se il Terminale non si apre: apri tu l'app <b>Terminale</b> (Launchpad › Altro, oppure Cmd+Spazio e scrivi "Terminale"), incolla questo comando e premi Invio.</small>
  <div class="row" style="margin-top:6px"><code id="s-cmd-t" style="flex:1;user-select:all;padding:8px;border-radius:8px;background:rgba(255,255,255,.06);font-size:12px;word-break:break-all"></code><button class="ghost" id="s-copy">Copia</button></div></div></div>`);
  const showCmd = (r) => { if (!r || !r.cmd) return; $("#s-cmd", sh).style.display = "block"; $("#s-cmd-t", sh).textContent = r.cmd; };
  $("#s-copy", sh).onclick = async () => { try { await navigator.clipboard.writeText($("#s-cmd-t", sh).textContent); $("#s-copy", sh).textContent = "Copiato ✓"; } catch (e) {} };
  const msg = (t) => ($("#s-msg", sh).textContent = t);
  $("#s-inst", sh) && ($("#s-inst", sh).onclick = async () => { showCmd(await api.installClaude()); msg("Si e' aperto il Terminale: aspetta che finisca, poi premi Ricontrolla."); });
  $("#s-re", sh) && ($("#s-re", sh).onclick = async () => { S.setup = await api.checkSetup(); openSetup(); });
  $("#s-login", sh).onclick = async () => { showCmd(await api.login()); msg("Nel Terminale segui l'accesso (si apre il browser). Poi chiudi il Terminale e premi Prova."); };
  $("#s-ping", sh).onclick = async () => {
    msg("Provo a parlare con Claude…"); const r = await api.ping();
    S.pingOk = r.ok; if (r.ok) { msg("Funziona: Claude ha risposto."); pill("ok", "Collegato a Claude"); setTimeout(openSetup, 600); }
    else msg((r.login ? "Serve l'accesso: premi Accedi. " : "Non risponde. ") + "Dettaglio: " + (r.error || "nessun messaggio"));
  };
  $("#s-folder", sh).onclick = async () => { const p = await api.chooseFolder(); if (p) { S.setup = await checkSetup(); openSetup(); refreshVideos(); } };
  $("#s-rep", sh).onclick = async () => {
    const r = await api.installReparti(false);
    msg(r.ok ? `Fatto: ${r.files.length} file aggiunti o aggiornati.` : r.error); S.setup = await checkSetup(); setTimeout(openSetup, 900); loadNames();
  };
}

async function openSettings() {
  const s = S.setup || (await api.checkSetup());
  const sh = modal(`<header><span class="logo">UC</span><div><h2>Impostazioni</h2><p>Come lavora il Direttore.</p></div><button class="icon close" data-close>✕</button></header>
  <div class="body">
    <div class="field"><label>Autonomia</label><select id="o-perm">
      <option value="acceptEdits">Standard: lavora sui file e usa gli strumenti dell'ufficio</option>
      <option value="bypassPermissions">Totale: puo' lanciare qualsiasi comando (solo se ti fidi)</option>
      <option value="plan">Solo piani: propone ma non modifica nulla</option></select>
      <small>In Standard il Direttore puo' lanciare solo i comandi della lista in .claude/settings.json (strumenti, ffmpeg, python…).</small></div>
    <div class="field"><label>Cervello del Direttore</label><select id="o-model">
      <option value="">Quello predefinito del tuo account</option><option value="opus">Opus (il piu' bravo)</option>
      <option value="sonnet">Sonnet (veloce)</option><option value="haiku">Haiku (rapidissimo, per prove)</option></select>
      <small>Ogni dipendente puo' avere il suo: lo scegli nella sua scheda.</small></div>
    <div class="field"><label><input type="checkbox" id="o-browser"> Puo' usare il mio browser (Chrome)</label>
      <small>Il Direttore usa Chrome con l'estensione "Claude in Chrome" (gratis, dal Chrome Web Store): apre YouTube Studio, legge i numeri, compila pagine. Ti chiede il permesso per ogni sito nuovo, tranne in autonomia Totale.</small></div>
    <div class="field"><label><input type="checkbox" id="o-sync"> Aggiorna la Plancia da sola ogni 4 ore</label>
      <small>Paolo (Analytics) apre YouTube Studio nel tuo Chrome, legge iscritti, ore e video, e li porta nella Plancia. Solo lettura: non tocca niente su YouTube.</small></div>
    <div class="field"><label>Versione dell'app</label><div class="row"><span id="o-ver">${esc(s.versione || "")}</span><button class="ghost" id="o-upd">Cerca aggiornamenti</button></div></div>
    <div class="row end"><button class="ghost" id="o-setup">Collegamento</button><button class="ghost" id="o-new">Nuova conversazione</button><button class="primary" id="o-save">Salva</button></div>
  </div>`);
  $("#o-perm", sh).value = s.permissionMode || "acceptEdits"; $("#o-model", sh).value = s.model || ""; $("#o-browser", sh).checked = !!s.browser;
  api.syncInfo?.().then((i) => { $("#o-sync", sh).checked = i?.auto !== false; });
  $("#o-sync", sh).onchange = (e) => api.setAutoSync?.(e.target.checked);
  $("#o-upd", sh).onclick = async () => {
    $("#o-upd", sh).textContent = "Controllo…"; const r = await (api.checkUpdate?.() || null);
    if (!r || r.errore) { $("#o-upd", sh).textContent = "Non riesco a controllare"; toast(r?.errore || "Aggiornamenti non disponibili qui"); return; }
    if (r.disponibile) { $("#o-upd", sh).textContent = "Installa la " + r.nuova; $("#o-upd", sh).onclick = () => api.installUpdate(); }
    else $("#o-upd", sh).textContent = "Sei gia' all'ultima versione";
  };
  $("#o-setup", sh).onclick = () => openSetup();
  $("#o-new", sh).onclick = async () => { await api.reset(); box.innerHTML = ""; addMsg("sys", "Nuova conversazione col Direttore."); closeModal(); };
  $("#o-save", sh).onclick = async () => { S.setup = await api.setSettings({ permissionMode: $("#o-perm", sh).value, model: $("#o-model", sh).value, browser: $("#o-browser", sh).checked }); toast("Salvato"); closeModal(); };
}

function openTeam() {
  const sh = modal(`<header><span class="logo">UC</span><div><h2>La squadra</h2><p>Clicca un dipendente per istruirlo: skill, istruzioni, materiali e cervello.</p></div><button class="icon close" data-close>✕</button></header>
  <div class="body"><div class="team">${Object.values(R).map((r) => `<button data-id="${r.id}"><img class="avatar" data-id="${r.id}"><div><b>${esc(r.nome)}</b><small>${esc(r.ruolo)}</small></div></button>`).join("")}</div></div>`);
  sh.querySelectorAll(".team button").forEach((b) => (b.onclick = () => openWorker(b.dataset.id)));
}

async function openWorker(id, tab = "profilo") {
  const r = R[id]; if (!r) return;
  office.focus(id);
  let w = (await api.worker(id)) || {};
  const tabs = id === "tu" ? ["profilo"] : r.agent ? ["profilo", "istruzioni", "skill", "materiali", "memoria"] : ["profilo", "istruzioni", "skill", "materiali"];
  const label = { profilo: "Profilo", istruzioni: "Istruzioni", skill: "Skill", materiali: "Materiali", memoria: "Cosa ha imparato" };
  const sh = modal(`<header><img class="avatar" data-id="${id}"><div><h2>${esc(w.nome || r.nome)}</h2><p>${esc(r.ruolo)}</p></div><button class="icon close" data-close>✕</button></header>
    <nav class="tabs">${tabs.map((t) => `<button data-t="${t}" class="${t === tab ? "on" : ""}">${label[t]}</button>`).join("")}</nav><div class="body" id="w-body"></div>`);
  const body = $("#w-body", sh);
  const show = (t) => {
    sh.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("on", b.dataset.t === t));
    if (t === "profilo") {
      body.innerHTML = `<dl class="kv"><dt>Cosa fa</dt><dd>${esc(r.cosa)}</dd>
        ${r.strumenti.length ? `<dt>Strumenti</dt><dd class="chips">${r.strumenti.map((s) => `<span>${esc(s)}</span>`).join("")}</dd>` : ""}
        ${r.skill ? `<dt>Skill</dt><dd><code>${esc(r.skill)}</code></dd>` : ""}${r.agent ? `<dt>Dipendente Claude</dt><dd><code>.claude/agents/${esc(r.agent)}.md</code></dd>` : ""}</dl>
        <div class="field"><label>Nome</label><input id="w-nome" value="${esc(w.nome || r.nome)}"></div>
        ${r.agent ? `<div class="field"><label>Cervello</label><select id="w-model"><option value="inherit">Come il Direttore</option><option value="opus">Opus (massima qualita')</option><option value="sonnet">Sonnet (equilibrato)</option><option value="haiku">Haiku (veloce ed economico)</option></select><small>Per lavori creativi (script, titoli, copertine) conviene Opus; per lavori meccanici basta Sonnet o Haiku.</small></div>` : ""}
        <div class="row end">${id !== "tu" ? `<button class="ghost" id="w-talk">Parla con ${esc(w.nome || r.nome)}</button>` : ""}<button class="primary" id="w-save">Salva</button></div>`;
      if ($("#w-model", body)) $("#w-model", body).value = w.modello || "inherit";
      $("#w-save", body).onclick = async () => {
        const data = { nome: $("#w-nome", body).value.trim() || r.nome };
        if ($("#w-model", body)) data.modello = $("#w-model", body).value;
        w = await api.saveWorker(id, data); r.nome = data.nome; applyNames(); toast("Salvato"); $("h2", sh).textContent = r.nome;
      };
      $("#w-talk", body) && ($("#w-talk", body).onclick = () => { closeModal(); const i = $("#input"); i.value = id === "dir" ? "" : `${r.nome} (${r.reparto}), `; i.focus(); });
    }
    if (t === "istruzioni") {
      body.innerHTML = `<div class="field"><label>Istruzioni personali per ${esc(r.nome)}</label>
        <textarea id="w-istr" placeholder="Es.: Nei titoli non usare mai maiuscole intere. Il gancio deve mostrare la bici nei primi 2 secondi. Preferisci colori caldi.">${esc(w.istruzioni || "")}</textarea>
        <small>Hanno la precedenza sulla skill. Le legge a ogni lavoro.</small></div><div class="row end"><button class="primary" id="w-save2">Salva istruzioni</button></div>`;
      $("#w-save2", body).onclick = async () => { w = await api.saveWorker(id, { istruzioni: $("#w-istr", body).value }); toast("Istruzioni salvate"); };
    }
    if (t === "skill") {
      body.innerHTML = `<div class="field"><label>Skill: il manuale del reparto</label><textarea class="big" id="w-skill">${esc(w.skill || "")}</textarea>
        <small>Il metodo di lavoro completo. Cambialo con calma: e' quello che rende il reparto bravo.</small></div>
        <div class="row end"><button class="ghost" id="w-restore">Ripristina l'originale</button><button class="primary" id="w-save3">Salva skill</button></div>`;
      $("#w-save3", body).onclick = async () => { w = await api.saveWorker(id, { skill: $("#w-skill", body).value }); toast("Skill salvata"); };
      $("#w-restore", body).onclick = async () => { w = await api.restoreWorker(id); show("skill"); toast("Skill originale ripristinata"); };
    }
    if (t === "materiali") {
      body.innerHTML = `<p class="muted">Esempi e riferimenti che ${esc(r.nome)} consulta prima di lavorare: copertine che ti piacciono, script riusciti, la tua LUT preferita, linee guida di un brand…</p>
        <ul class="files">${(w.materiali || []).map((f) => `<li><span>${esc(f.nome)} <small class="muted">${f.kb} KB</small></span><button class="ghost" data-rm="${esc(f.nome)}">Togli</button></li>`).join("") || `<li class="muted">Ancora nessun materiale.</li>`}</ul>
        <div class="row end"><button class="primary" id="w-add">Aggiungi file</button></div>`;
      $("#w-add", body).onclick = async () => { w = await api.addMaterial(id); show("materiali"); };
      body.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = async () => { w = await api.removeMaterial(id, b.dataset.rm); show("materiali"); }));
    }
    if (t === "memoria") {
      body.innerHTML = w.memoria ? `<div class="msg dir" style="max-width:100%">${md(w.memoria)}</div>` :
        `<p class="muted">${esc(r.nome)} tiene un quaderno delle lezioni imparate (.claude/agent-memory/${esc(r.agent)}/MEMORY.md). Si riempie lavorando: ogni volta che correggi qualcosa, se lo segna.</p>`;
    }
  };
  sh.querySelectorAll(".tabs button").forEach((b) => (b.onclick = () => show(b.dataset.t)));
  show(tab);
}

async function loadNames() {
  for (const r of Object.values(R)) { try { const w = await api.worker(r.id); if (w && w.nome) r.nome = w.nome; } catch {} }
  applyNames();
}

// ------------------------------------------------------------------ comandi
$("#composer").onsubmit = (e) => { e.preventDefault(); const i = $("#input"); const t = i.value; i.value = ""; autosize(); sendText(t); };
const input = $("#input");
function autosize() { input.style.height = "auto"; input.style.height = Math.min(160, input.scrollHeight) + "px"; }
input.addEventListener("input", autosize);
input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("#composer").requestSubmit(); } });
$("#quick").onclick = (e) => { const q = e.target.dataset.q; if (q) sendText(q); };
$("#btn-stop").onclick = () => { if (S.stopSim) { S.stopSim(); S.stopSim = null; setBusy(false); return; } api.stop(); addMsg("sys", "Hai fermato il Direttore."); };
$("#btn-attach").onclick = async () => {
  const files = await api.attach(S.current?.path || null);
  if (files && files.length) { input.value = (input.value ? input.value + "\n" : "") + `Ho aggiunto ${files.length === 1 ? "il file" : "i file"}: ${files.join(", ")}`; autosize(); input.focus(); }
};
$("#btn-team").onclick = openTeam;
$("#btn-settings").onclick = openSettings;
$("#pill-claude").onclick = () => openSetup();
$("#btn-folder").onclick = () => api.open("");
$("#btn-view").onclick = () => { vista("ufficio"); office.resetView(); };

// ------------------------------------------------------------------ plancia del canale
const plancia = new Plancia($("#plancia"), {
  api, toast,
  chiedi: (t) => { const input = $("#input"); input.value = t; autosize(); input.focus(); toast("Messaggio pronto per il Direttore: premi Invia"); },
  apriVideo: (v) => api.open("video/" + v.cartella),
});
function vista(v) {
  document.querySelectorAll("#seg button").forEach((b) => b.classList.toggle("on", b.dataset.v === v));
  $("#app").classList.toggle("pl", v === "plancia");
  $("#plancia").classList.toggle("hidden", v !== "plancia");
  office.paused = v === "plancia";
  if (v === "plancia") plancia.carica();
  else window.dispatchEvent(new Event("resize"));
}
document.querySelectorAll("#seg button").forEach((b) => (b.onclick = () => vista(b.dataset.v)));
api.onCanale?.((d) => plancia.set(d));
api.onSync?.((d) => {
  plancia.setSync(d);
  office.setWorking?.("ana", d.stato === "in_corso");
  if (d.stato === "in_corso") diary("ana", "legge i numeri da YouTube Studio");
  if (d.stato === "fatto") diary("ana", "ha aggiornato la Plancia" + (d.importati ? ` (${d.importati} video)` : ""));
  if (d.stato === "errore") diary("ana", "non e' riuscito ad aggiornare la Plancia");
});
addEventListener("resize", () => { if (plancia.visibile) plancia.render(); });
api.onUpdate?.((u) => {
  if (u.stato) { pill("busy", u.stato === "installo" ? "Aggiorno l'app…" : u.stato); return; }
  if (u.disponibile) addMsg("sys", `<b>Nuova versione ${esc(u.nuova)} pronta.</b> <button class="primary" id="upd-now">Aggiorna ora</button> <small>L'app si chiude e si riapre da sola.</small>`)
    .querySelector("#upd-now").onclick = () => api.installUpdate();
});
$("#btn-sim").onclick = () => {
  if (S.stopSim) { S.stopSim(); S.stopSim = null; setBusy(false); return; }
  S.work = null; setBusy(true, "simulazione");
  S.stopSim = simulation(onEvent, (n) => R[n]?.nome);
  addMsg("sys", "Simulazione: un video di prova attraversa tutti i reparti. Non usa Claude e non tocca i tuoi file.");
};

// ------------------------------------------------------------------ avvio
hydrateAvatars();
addMsg("dir", md(api.demo
  ? `Ciao Damiano, sono **${R.dir.nome}**, il tuo Direttore di produzione. Questa e' l'anteprima dell'ufficio: premi **Simulazione** in alto per vedere i reparti lavorare su un video di prova. Nell'app sul Mac qui parli davvero con me.`
  : `Ciao Damiano, sono **${R.dir.nome}**. Dimmi cosa facciamo: un video nuovo, a che punto siamo, o un reparto da istruire. Clicca un dipendente per la sua scheda.`));
checkSetup(false).then(() => loadNames());
