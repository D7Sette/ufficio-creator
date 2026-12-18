// Ufficio Creator · processo principale (Electron)
// Collega l'ufficio 3D a Claude Code sul Mac: il Direttore e' una sessione di Claude Code
// aperta nella cartella dell'ufficio, i reparti sono i suoi subagent (.claude/agents).
const { app, BrowserWindow, ipcMain, dialog, shell, nativeTheme } = require("electron");
const path = require("path");
const fs = require("fs");
const os = require("os");
const { spawn, execFile } = require("child_process");
const REPARTI = require("./renderer/reparti.json").reparti;
const CANALE = require("./canale.js");
const AGGIORNA = require("./aggiorna.js");
const SINCRO = require("./sincro.js");

const HOME = os.homedir();
const CONFIG_PATH = () => path.join(app.getPath("userData"), "config.json");
const TEMPLATE = path.join(__dirname, "ufficio");
let win = null;
let config = {};

// ------------------------------------------------------------------ config
function loadConfig() {
  try { config = JSON.parse(fs.readFileSync(CONFIG_PATH(), "utf8")); } catch { config = {}; }
  config.permissionMode ||= "acceptEdits";
  config.model ||= "";
  if (!config.officeDir) {
    for (const c of [path.join(HOME, "Documents", "Ufficio Creator"), path.join(HOME, "Documenti", "Ufficio Creator"),
                     path.join(HOME, "UfficioCreator"), path.join(HOME, "SISTEMA AGENTI AI per YT")]) {
      if (fs.existsSync(path.join(c, "CLAUDE.md"))) { config.officeDir = c; break; }
    }
  }
  return config;
}
function saveConfig() {
  fs.mkdirSync(path.dirname(CONFIG_PATH()), { recursive: true });
  fs.writeFileSync(CONFIG_PATH(), JSON.stringify(config, null, 2));
}
const send = (ch, data) => { if (win && !win.isDestroyed()) win.webContents.send(ch, data); };

// ------------------------------------------------------------------ ambiente della shell (PATH del Terminale)
let shellEnv = null;
function getShellEnv() {
  if (shellEnv) return Promise.resolve(shellEnv);
  const extra = [path.join(HOME, ".local", "bin"), path.join(HOME, ".claude", "local"), "/opt/homebrew/bin", "/usr/local/bin"];
  const base = { ...process.env, PATH: [...extra, process.env.PATH || "/usr/bin:/bin"].join(":") };
  return new Promise((resolve) => {
    if (process.platform === "win32") { shellEnv = base; return resolve(base); }
    const sh = process.env.SHELL || (process.platform === "darwin" ? "/bin/zsh" : "/bin/bash");
    execFile(sh, ["-ilc", 'printf "__UC__%s__UC__" "$PATH"'], { timeout: 6000, env: base }, (err, out) => {
      const m = /__UC__(.*)__UC__/.exec(out || "");
      shellEnv = { ...base, PATH: m ? [...extra, m[1]].join(":") : base.PATH };
      resolve(shellEnv);
    });
  });
}

async function findClaude() {
  if (config.claudePath && fs.existsSync(config.claudePath)) return config.claudePath;
  const env = await getShellEnv();
  for (const dir of env.PATH.split(":")) {
    const p = path.join(dir, "claude");
    try { fs.accessSync(p, fs.constants.X_OK); return p; } catch {}
  }
  return null;
}

// ------------------------------------------------------------------ istruzioni aggiunte al Direttore quando parla dall'app
function directorPrompt() {
  const staff = loadStaffNames();
  const elenco = REPARTI.filter((r) => r.agent).map((r) => `- ${staff[r.id] || r.nome} · ${r.ruolo}: subagent "${r.agent}"`).join("\n");
  return `Stai parlando con Damiano dall'app desktop "Ufficio Creator": lui vede l'ufficio in 3D e ogni reparto che lavora.
Sei il Direttore di produzione (${staff.dir || "Marco"}). Rispondi sempre in italiano, in modo diretto e breve, come un capo ufficio che fa rapporto.
I reparti sono dipendenti veri: quando serve il loro lavoro DELEGA con lo strumento Agent usando il loro subagent, invece di fare tu il lavoro:
${elenco}
Puoi far lavorare piu' reparti in parallelo quando non dipendono l'uno dall'altro (es. Colore e Audio).
Ogni volta che un reparto consegna o che prendi una decisione D1-D4, aggiorna subito stato.md del video: l'app lo legge e muove i personaggi.
Nell'app l'ufficio si aggiorna da solo: NON usare ufficio_live.py e NON scrivere sull'artifact "Ufficio virtuale" con db_write.
Quando Damiano chiede di parlare con un reparto ("chiedi a Sofia...", "Montaggio, ..."), passa la richiesta a quel subagent e riportagli la risposta.
La Plancia dell'app (numeri, traguardi, piano uscite, stime) legge .ufficio/canale.json, calendario-editoriale.md e le righe "Uscita prevista:" e "Stima views:" di ogni stato.md. Quando fissi una data di uscita scrivila come GG/MM/AAAA; nel calendario editoriale la colonna Settimana va scritta come data del lunedi' (GG/MM/AAAA). Per aggiornare i numeri del canale delega ad Analytics.
Chiudi ogni risposta lunga con una riga "Prossimo passo:".`;
}

// ------------------------------------------------------------------ sessione Claude Code
class Direttore {
  constructor() { this.proc = null; this.buf = ""; this.tools = new Map(); this.busy = false; }

  async start() {
    if (this.proc) return true;
    const bin = await findClaude();
    if (!bin) { send("claude:event", { t: "need-setup", what: "claude" }); return false; }
    if (!config.officeDir || !fs.existsSync(config.officeDir)) { send("claude:event", { t: "need-setup", what: "folder" }); return false; }
    const env = { ...(await getShellEnv()), CLAUDE_CODE_ENTRYPOINT: "ufficio-creator-app" };
    const args = ["-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
      "--include-partial-messages", "--permission-mode", config.permissionMode || "acceptEdits",
      "--append-system-prompt", directorPrompt()];
    if (config.model) args.push("--model", config.model);
    if (config.browser) args.push("--chrome");
    if (config.sessionId) args.push("--resume", config.sessionId);
    this.proc = spawn(bin, args, { cwd: config.officeDir, env, stdio: ["pipe", "pipe", "pipe"] });
    this.buf = "";
    let errBuf = "";
    this.proc.stdout.on("data", (d) => this.onData(d));
    this.proc.stderr.on("data", (d) => { errBuf += d.toString(); if (errBuf.length > 8000) errBuf = errBuf.slice(-8000); });
    this.proc.on("exit", (code, sig) => {
      const resumeFail = /No conversation found|session.*not found/i.test(errBuf);
      if (resumeFail) { config.sessionId = null; saveConfig(); }
      send("claude:event", { t: "exit", code, signal: sig, stderr: errBuf.slice(-1500), resumeFail });
      this.proc = null; this.busy = false;
    });
    this.proc.on("error", (e) => send("claude:event", { t: "error", text: String(e) }));
    send("claude:event", { t: "starting" });
    return true;
  }

  async say(text) {
    if (!this.proc && !(await this.start())) return false;
    this.busy = true;
    this.proc.stdin.write(JSON.stringify({ type: "user", message: { role: "user", content: text } }) + "\n");
    return true;
  }

  stop() { if (this.proc) { try { this.proc.kill("SIGINT"); } catch {} setTimeout(() => this.proc && this.proc.kill("SIGTERM"), 3000); } }
  reset() { config.sessionId = null; saveConfig(); this.stop(); }

  onData(d) {
    this.buf += d.toString();
    let i;
    while ((i = this.buf.indexOf("\n")) >= 0) {
      const line = this.buf.slice(0, i).trim(); this.buf = this.buf.slice(i + 1);
      if (!line) continue;
      let e; try { e = JSON.parse(line); } catch { continue; }
      try { this.handle(e); } catch (err) { console.error(err); }
    }
  }

  handle(e) {
    const parent = e.parent_tool_use_id || null;
    const who = parent ? (this.tools.get(parent)?.k || "dir") : "dir";
    if (e.type === "system" && e.subtype === "init") {
      if (e.session_id && e.session_id !== config.sessionId) { config.sessionId = e.session_id; saveConfig(); }
      send("claude:event", { t: "init", sessionId: e.session_id, model: e.model, agents: e.agents || [] });
      return;
    }
    if (e.type === "system" && e.subtype === "status") { send("claude:event", { t: "status", status: e.status }); return; }
    if (e.type === "stream_event") {
      const ev = e.event || {};
      if (ev.type === "content_block_delta" && ev.delta?.type === "text_delta") send("claude:event", { t: "delta", k: who, text: ev.delta.text, sub: !!parent });
      if (ev.type === "content_block_start" && ev.content_block?.type === "thinking") send("claude:event", { t: "thinking", k: who });
      return;
    }
    if (e.type === "assistant") {
      for (const c of e.message?.content || []) {
        if (c.type === "text" && c.text) send("claude:event", { t: "text", k: who, text: c.text, sub: !!parent });
        if (c.type === "tool_use") this.onToolUse(c, who, parent);
      }
      return;
    }
    if (e.type === "user") {
      const cont = e.message?.content;
      if (Array.isArray(cont)) for (const c of cont) {
        if (c.type !== "tool_result") continue;
        const t = this.tools.get(c.tool_use_id);
        if (!t) continue;
        if (t.agent) send("claude:event", { t: "agent-end", k: t.k, id: c.tool_use_id, ok: !c.is_error });
        else send("claude:event", { t: "tool-end", k: t.k, id: c.tool_use_id, ok: !c.is_error });
      }
      return;
    }
    if (e.type === "result") {
      this.busy = false;
      send("claude:event", { t: "result", ok: !e.is_error && e.subtype === "success", subtype: e.subtype, text: e.result, cost: e.total_cost_usd, ms: e.duration_ms });
      return;
    }
    if (e.type === "rate_limit_event") send("claude:event", { t: "limits", info: e.rate_limit_info });
  }

  onToolUse(c, who, parent) {
    const name = c.name, inp = c.input || {};
    if (name === "Agent" || name === "Task") {
      const k = deptFromAgent(inp.subagent_type, inp.description + " " + (inp.prompt || "").slice(0, 300));
      this.tools.set(c.id, { k, agent: true });
      send("claude:event", { t: "agent-start", k, id: c.id, description: inp.description || "", agent: inp.subagent_type });
      return;
    }
    let k = who;
    const sk = name === "Skill" ? deptFromSkill(inp.skill || inp.name || "") : null;
    if (sk) k = sk;
    if (name === "Bash" && who === "dir") k = deptFromCommand(inp.command || "") || who;
    this.tools.set(c.id, { k, agent: false });
    send("claude:event", { t: "tool", k, id: c.id, name, summary: summarize(name, inp), parent });
  }
}

function deptFromAgent(type, text) {
  const r = REPARTI.find((x) => x.agent && (x.agent === type || (type || "").endsWith(":" + x.agent)));
  if (r) return r.id;
  const t = (text || "").toLowerCase();
  for (const x of REPARTI) {
    if (!x.agent) continue;
    if (t.includes(x.agent) || t.includes(x.reparto.toLowerCase()) || t.includes(x.nome.toLowerCase())) return x.id;
  }
  return "dir";
}
function deptFromSkill(s) { const r = REPARTI.find((x) => x.skill && s.endsWith(x.skill)); return r ? r.id : null; }
function deptFromCommand(cmd) {
  for (const r of REPARTI) for (const s of r.strumenti) if (r.id !== "dir" && cmd.includes(s)) return r.id;
  return null;
}
const base = (p) => (p ? path.basename(String(p)) : "");
function summarize(name, i) {
  switch (name) {
    case "Read": return `Leggo ${base(i.file_path)}`;
    case "Write": return `Scrivo ${base(i.file_path)}`;
    case "Edit": case "MultiEdit": return `Modifico ${base(i.file_path)}`;
    case "Bash": {
      const m = /(?:^|\s|\/)([\w-]+\.(?:py|sh))/.exec(i.command || "");
      if (i.description) return i.description.slice(0, 80);
      return m ? `Lancio ${m[1]}` : `Comando: ${(i.command || "").slice(0, 60)}`;
    }
    case "Glob": case "Grep": return "Cerco nei file";
    case "WebSearch": return `Cerco online: ${(i.query || "").slice(0, 60)}`;
    case "WebFetch": return "Leggo una pagina web";
    case "Skill": return `Apro la skill ${i.skill || i.name || ""}`;
    case "TodoWrite": return "Aggiorno la lista dei compiti";
    default: return name.replace(/^mcp__[^_]+__/, "");
  }
}
const direttore = new Direttore();

// ------------------------------------------------------------------ cartella dell'ufficio: video e stato.md
const STATI = { "fatto": "fatto", "in corso": "in_corso", "da fare": "da_fare", "bloccato": "bloccato", "in attesa": "da_fare", "da rifare": "rifare", "rifare": "rifare" };
const REP_NOMI = { "strategia": "str", "script": "scr", "creator: riprese": "tu", "riprese": "tu", "montaggio": "mon", "colore": "col", "audio": "aud",
  "copertine": "cop", "titoli": "seo", "copyright": "cpy", "repurposing": "sho", "short": "sho", "distribuzione": "dis", "pubblicazione": "dis",
  "analytics": "ana", "sponsorship": "spo", "creator: revisione": "tu", "revisione": "tu", "direttore": "dir" };
const pulisci = (s) => String(s || "").replace(/[*`]/g, "").trim();
function repId(n) { n = pulisci(n).toLowerCase(); for (const [k, v] of Object.entries(REP_NOMI)) if (n.startsWith(k)) return v; return ""; }

function readVideo(dir) {
  const p = path.join(dir, "stato.md");
  const testo = fs.readFileSync(p, "utf8");
  const campo = (n) => { const m = new RegExp(`^${n}:\\s*(.+)$`, "mi").exec(testo); return m ? pulisci(m[1]) : ""; };
  const catena = [];
  for (const riga of testo.split("\n")) {
    if (!riga.startsWith("|") || riga.includes("---")) continue;
    const c = riga.trim().replace(/^\||\|$/g, "").split("|").map(pulisci);
    if (c.length < 3 || c[0].toLowerCase() === "fase") continue;
    const [fase, rep, stato, consegnato = "", note = ""] = c;
    catena.push({ fase, reparto: rep, id: repId(rep), stato: STATI[stato.toLowerCase()] || stato.toLowerCase().replace(/ /g, "_"),
      consegnato, note, decisione: /^D\d/i.test(fase) });
  }
  const nome = path.basename(dir);
  const t = /^# Stato:\s*(.+)$/m.exec(testo);
  return { cartella: nome, path: dir, id: nome.split("_")[0], titolo: t ? pulisci(t[1]) : nome.split("_").slice(1).join(" ").replace(/-/g, " "),
    fase: campo("Fase attuale"), prossima: campo("Prossima azione"), chi: campo("Chi deve agire"), uscita: campo("Uscita prevista"), stima: campo("Stima views"), formato: campo("Formato"),
    catena, modificato: fs.statSync(p).mtimeMs };
}
function readVideos() {
  const vdir = config.officeDir && path.join(config.officeDir, "video");
  if (!vdir || !fs.existsSync(vdir)) return [];
  const out = [];
  for (const d of fs.readdirSync(vdir)) {
    const full = path.join(vdir, d);
    if (fs.existsSync(path.join(full, "stato.md"))) { try { out.push(readVideo(full)); } catch (e) { console.error(e); } }
  }
  return out.sort((a, b) => b.modificato - a.modificato);
}
let watcher = null, watchTimer = null;
function watchOffice() {
  watchCanale();
  if (watcher) { try { watcher.close(); } catch {} watcher = null; }
  const vdir = config.officeDir && path.join(config.officeDir, "video");
  if (!vdir || !fs.existsSync(vdir)) return;
  try {
    watcher = fs.watch(vdir, { recursive: true }, () => {
      clearTimeout(watchTimer);
      watchTimer = setTimeout(() => send("office:videos", readVideos()), 400);
    });
  } catch (e) { console.error("watch", e); }
}

let wCanale = [], canaleTimer = null;
function watchCanale() {
  for (const w of wCanale) { try { w.close(); } catch {} }
  wCanale = [];
  if (!config.officeDir) return;
  const ping = (f) => { if (f && !/canale\.json|calendario-editoriale/.test(String(f))) return; clearTimeout(canaleTimer); canaleTimer = setTimeout(() => send("office:canale", CANALE.tutto(config.officeDir)), 500); };
  const uf = path.join(config.officeDir, ".ufficio");
  try { fs.mkdirSync(uf, { recursive: true }); } catch {}
  for (const d of [config.officeDir, uf]) { try { wCanale.push(fs.watch(d, (_ev, f) => ping(f))); } catch {} }
}

// ------------------------------------------------------------------ squadra: agent, skill, materiali, memoria
const STAFF_FILE = () => path.join(config.officeDir, ".ufficio", "squadra.json");
function loadStaffNames() {
  try { return JSON.parse(fs.readFileSync(STAFF_FILE(), "utf8")).nomi || {}; } catch { return {}; }
}
function saveStaffNames(nomi) {
  fs.mkdirSync(path.dirname(STAFF_FILE()), { recursive: true });
  let all = {}; try { all = JSON.parse(fs.readFileSync(STAFF_FILE(), "utf8")); } catch {}
  all.nomi = nomi; fs.writeFileSync(STAFF_FILE(), JSON.stringify(all, null, 2));
}
const rd = (p) => { try { return fs.readFileSync(p, "utf8"); } catch { return null; } };
function parseFront(md) {
  const m = /^---\n([\s\S]*?)\n---\n?([\s\S]*)$/.exec(md || "");
  if (!m) return { meta: {}, body: md || "" };
  const meta = {};
  for (const l of m[1].split("\n")) { const kv = /^(\w+):\s*(.*)$/.exec(l); if (kv) meta[kv[1]] = kv[2]; }
  return { meta, body: m[2] };
}
const NOTE_START = "<!-- ISTRUZIONI DI DAMIANO: inizio -->", NOTE_END = "<!-- ISTRUZIONI DI DAMIANO: fine -->";
function skillDir(r) { return path.join(config.officeDir, ".claude", "skills", r.skill); }
function agentFile(r) { return r.agent ? path.join(config.officeDir, ".claude", "agents", r.agent + ".md") : null; }
function getWorker(id) {
  const r = REPARTI.find((x) => x.id === id);
  if (!r || !config.officeDir) return null;
  const out = { id, nome: loadStaffNames()[id] || r.nome };
  if (r.skill) {
    const sd = skillDir(r);
    out.skill = rd(path.join(sd, "SKILL.md")) ?? rd(path.join(TEMPLATE, ".claude", "skills", r.skill, "SKILL.md")) ?? "";
    const rif = path.join(sd, "riferimenti");
    out.materiali = fs.existsSync(rif) ? fs.readdirSync(rif).filter((f) => !f.startsWith(".")).map((f) => ({ nome: f, kb: Math.round(fs.statSync(path.join(rif, f)).size / 1024) })) : [];
  }
  const af = agentFile(r) || (id === "dir" ? path.join(config.officeDir, "CLAUDE.md") : null);
  const txt = af ? rd(af) || "" : "";
  const { meta } = parseFront(txt);
  out.modello = (meta.model || "inherit").trim();
  const s = txt.indexOf(NOTE_START), e = txt.indexOf(NOTE_END);
  out.istruzioni = s >= 0 && e > s ? txt.slice(s + NOTE_START.length, e).trim() : "";
  if (r.agent) out.memoria = rd(path.join(config.officeDir, ".claude", "agent-memory", r.agent, "MEMORY.md")) || "";
  return out;
}
function saveWorker(id, data) {
  const r = REPARTI.find((x) => x.id === id);
  if (data.nome !== undefined) { const n = loadStaffNames(); n[id] = data.nome; saveStaffNames(n); }
  if (data.skill !== undefined && r.skill) {
    fs.mkdirSync(skillDir(r), { recursive: true });
    fs.writeFileSync(path.join(skillDir(r), "SKILL.md"), data.skill);
  }
  const af = agentFile(r) || (id === "dir" ? path.join(config.officeDir, "CLAUDE.md") : null);
  if (af && (data.istruzioni !== undefined || data.modello !== undefined)) {
    let txt = rd(af) || "";
    if (data.istruzioni !== undefined) {
      const blocco = `${NOTE_START}\n${data.istruzioni.trim()}\n${NOTE_END}`;
      const s = txt.indexOf(NOTE_START), e = txt.indexOf(NOTE_END);
      if (s >= 0 && e > s) txt = txt.slice(0, s) + blocco + txt.slice(e + NOTE_END.length);
      else txt = txt.trimEnd() + `\n\n## Istruzioni personali di Damiano (hanno la precedenza)\n${blocco}\n`;
    }
    if (data.modello !== undefined && r.agent) {
      if (/^model:.*$/m.test(txt)) txt = txt.replace(/^model:.*$/m, `model: ${data.modello}`);
      else txt = txt.replace(/^---\n/, `---\nmodel: ${data.modello}\n`);
    }
    fs.writeFileSync(af, txt);
  }
  return getWorker(id);
}

// ------------------------------------------------------------------ installazione dei reparti nella cartella dell'ufficio
const crypto = require("crypto");
const hash = (p) => crypto.createHash("sha1").update(fs.readFileSync(p)).digest("hex");
// Copia i file del modello. Un file gia' presente si aggiorna solo se Damiano non l'ha cambiato
// (stesso hash dell'ultima installazione); se c'era da prima, ne tengo una copia in .ufficio/backup.
function copyTree(src, dst, mode, log, manifest) {
  for (const f of fs.readdirSync(src)) {
    const s = path.join(src, f), d = path.join(dst, f);
    if (fs.statSync(s).isDirectory()) { fs.mkdirSync(d, { recursive: true }); copyTree(s, d, mode, log, manifest); continue; }
    const rel = path.relative(config.officeDir, d);
    const nuovo = hash(s);
    if (fs.existsSync(d)) {
      const ora = hash(d);
      if (ora === nuovo) { manifest[rel] = nuovo; continue; }
      if (mode === "solo-nuovi") continue;
      const toccato = manifest[rel] ? ora !== manifest[rel] : true;
      if (toccato && mode !== "forza") {
        if (manifest[rel]) continue; // l'ha personalizzato dall'app: non lo tocco
        const bk = path.join(config.officeDir, ".ufficio", "backup", new Date().toISOString().slice(0, 10), rel);
        fs.mkdirSync(path.dirname(bk), { recursive: true }); fs.copyFileSync(d, bk);
      }
    }
    fs.copyFileSync(s, d); manifest[rel] = nuovo; log.push(rel);
  }
}
function installReparti(overwrite = false) {
  if (!config.officeDir) return { ok: false, error: "Nessuna cartella dell'ufficio" };
  const log = [];
  const mf = path.join(config.officeDir, ".ufficio", "installati.json");
  let manifest = {}; try { manifest = JSON.parse(fs.readFileSync(mf, "utf8")); } catch {}
  const claudeDst = path.join(config.officeDir, ".claude");
  fs.mkdirSync(claudeDst, { recursive: true });
  for (const sub of ["agents", "skills"]) {
    const s = path.join(TEMPLATE, ".claude", sub);
    if (fs.existsSync(s)) { fs.mkdirSync(path.join(claudeDst, sub), { recursive: true }); copyTree(s, path.join(claudeDst, sub), overwrite ? "forza" : "aggiorna", log, manifest); }
  }
  // permessi: unisco la lista "allow" del modello a quella esistente
  const sp = path.join(claudeDst, "settings.json");
  let cur = {}; try { cur = JSON.parse(fs.readFileSync(sp, "utf8")); } catch {}
  const tpl = JSON.parse(fs.readFileSync(path.join(TEMPLATE, ".claude", "settings.json"), "utf8"));
  cur.permissions ||= {}; cur.permissions.allow = Array.from(new Set([...(cur.permissions.allow || []), ...tpl.permissions.allow]));
  cur.permissions.deny = Array.from(new Set([...(cur.permissions.deny || []), ...(tpl.permissions.deny || [])]));
  fs.writeFileSync(sp, JSON.stringify(cur, null, 2)); log.push(".claude/settings.json");
  // strumenti nuovi o aggiornati
  const st = path.join(TEMPLATE, "strumenti");
  if (fs.existsSync(st)) { fs.mkdirSync(path.join(config.officeDir, "strumenti"), { recursive: true }); copyTree(st, path.join(config.officeDir, "strumenti"), "solo-nuovi", log, manifest); }
  for (const d of ["video", "analisi"]) fs.mkdirSync(path.join(config.officeDir, d), { recursive: true });
  fs.mkdirSync(path.dirname(mf), { recursive: true }); fs.writeFileSync(mf, JSON.stringify(manifest, null, 1));
  return { ok: true, files: log };
}
function restoreSkill(id) {
  // ripristino = torno all'originale e lo segno come installato da me

  const r = REPARTI.find((x) => x.id === id);
  const src = path.join(TEMPLATE, ".claude", "skills", r.skill, "SKILL.md");
  if (r.skill && fs.existsSync(src)) { fs.mkdirSync(skillDir(r), { recursive: true }); fs.copyFileSync(src, path.join(skillDir(r), "SKILL.md")); }
  if (r.agent) { const s = path.join(TEMPLATE, ".claude", "agents", r.agent + ".md"); if (fs.existsSync(s)) fs.copyFileSync(s, agentFile(r)); }
  return getWorker(id);
}

// ------------------------------------------------------------------ controlli di avvio
async function checkSetup() {
  const bin = await findClaude();
  const office = !!(config.officeDir && fs.existsSync(path.join(config.officeDir, "CLAUDE.md")));
  const reparti = office && fs.existsSync(path.join(config.officeDir, ".claude", "agents", "montaggio.md"));
  let version = null;
  if (bin) version = await new Promise((res) => execFile(bin, ["--version"], { timeout: 8000, env: shellEnv }, (e, o) => res(e ? null : o.trim())));
  return { claude: bin, version, officeDir: config.officeDir || null, office, reparti, platform: process.platform,
    permissionMode: config.permissionMode, model: config.model, browser: !!config.browser, versione: app.getVersion(), sessionId: config.sessionId || null };
}
async function pingClaude() {
  const bin = await findClaude();
  if (!bin) return { ok: false, error: "Claude Code non trovato" };
  return new Promise((res) => {
    execFile(bin, ["-p", "Rispondi solo: OK", "--output-format", "json", "--model", "haiku"], { timeout: 90000, env: shellEnv, cwd: config.officeDir || HOME },
      (e, out, err) => {
        let j = null; try { j = JSON.parse(out); } catch {}
        if (j && !j.is_error) return res({ ok: true, text: j.result });
        const msg = (j && j.result) || err || (e && e.message) || "";
        res({ ok: false, login: /log ?in|auth|api key|credential/i.test(msg), error: String(msg).slice(0, 400) });
      });
  });
}
function openTerminal(cmd) {
  // Niente AppleScript: macOS blocca in silenzio i comandi verso il Terminale.
  // Scriviamo uno script .command e lo apriamo: il Mac lo esegue nel Terminale da solo.
  if (process.platform === "darwin") {
    const f = path.join(os.tmpdir(), `ufficio-creator-${Date.now()}.command`);
    fs.writeFileSync(f, `#!/bin/bash\nclear\n${cmd}\necho\necho "(Puoi chiudere questa finestra quando hai finito.)"\nexec $SHELL -l\n`, { mode: 0o755 });
    return shell.openPath(f).then((err) => {
      if (!err) return { ok: true, cmd };
      execFile("open", ["-a", "Terminal", f], (e) => {});
      return { ok: true, cmd, warn: err };
    });
  }
  shell.openExternal("https://code.claude.com/docs/en/setup");
  return Promise.resolve({ ok: false, cmd });
}

// ------------------------------------------------------------------ finestra e IPC
function createWindow() {
  nativeTheme.themeSource = "dark";
  win = new BrowserWindow({
    width: 1500, height: 920, minWidth: 1100, minHeight: 700, backgroundColor: "#0b0d14",
    title: "Ufficio Creator", titleBarStyle: process.platform === "darwin" ? "hiddenInset" : "default",
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: false },
  });
  win.loadFile(path.join(__dirname, "renderer", "index.html"));
  if (process.env.UC_SCREENSHOT) { // solo per i test automatici
    const shots = process.env.UC_SCREENSHOT.split(",");
    const wait = Number(process.env.UC_WAIT || 9000);
    if (process.env.UC_JS) win.webContents.on("did-finish-load", () => setTimeout(() => win.webContents.executeJavaScript(process.env.UC_JS).catch(console.error), wait / 2));
    shots.forEach((p, i) => setTimeout(async () => {
      const img = await win.webContents.capturePage(); fs.writeFileSync(p, img.toPNG());
      if (i === shots.length - 1) app.quit();
    }, wait * (i + 1)));
  }
  win.webContents.on("console-message", (_e, level, msg) => { if (process.env.UC_SCREENSHOT) console.log("[renderer]", msg); });
  win.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  win.webContents.on("will-navigate", (e, url) => { if (!url.startsWith("file://")) { e.preventDefault(); shell.openExternal(url); } });
}

ipcMain.handle("setup:check", () => checkSetup());
ipcMain.handle("setup:ping", () => pingClaude());
const PATH_FIX = `grep -q '.local/bin' ~/.zshrc 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc`;
ipcMain.handle("setup:install-claude", () => openTerminal(`curl -fsSL https://claude.ai/install.sh | bash && ${PATH_FIX} && echo && echo 'Fatto! Ora torna nell app e premi Ricontrolla, poi Accedi.'`));
ipcMain.handle("setup:login", async () => {
  const bin = (await findClaude()) || path.join(HOME, ".local/bin/claude");
  return openTerminal(`cd "${config.officeDir || HOME}" && "${bin}"`);
});
ipcMain.handle("setup:choose-folder", async () => {
  const r = await dialog.showOpenDialog(win, { title: "Scegli la cartella dell'ufficio", properties: ["openDirectory", "createDirectory"], defaultPath: config.officeDir || path.join(HOME, "Documents") });
  if (r.canceled || !r.filePaths[0]) return null;
  config.officeDir = r.filePaths[0]; config.sessionId = null; saveConfig(); direttore.stop(); watchOffice();
  return config.officeDir;
});
ipcMain.handle("setup:install-reparti", (_e, overwrite) => installReparti(!!overwrite));
ipcMain.handle("settings:set", (_e, s) => {
  for (const k of ["permissionMode", "model", "browser"]) if (s[k] !== undefined) config[k] = s[k];
  saveConfig(); direttore.stop(); return checkSetup();
});
let ultimoAgg = null;
async function controllaAggiornamenti(installaSubito) {
  try {
    const info = await AGGIORNA.controlla({ versione: app.getVersion(), env: await getShellEnv() });
    ultimoAgg = info;
    if (!info.disponibile) return info;
    if (installaSubito && !direttore.proc) { send("app:update", { ...info, stato: "installo" }); await AGGIORNA.installa({ info, env: await getShellEnv(), app, avanzamento: (t) => send("app:update", { ...info, stato: t }) }); }
    else send("app:update", info);
    return info;
  } catch (e) { console.error("aggiornamenti", e.message); return { errore: e.message }; }
}
// ------------------------------------------------------------------ Plancia: aggiornamento automatico da YouTube Studio
async function sincroPlancia(motivo) {
  if (!config.officeDir || SINCRO.inCorso()) return { ok: false };
  const bin = await findClaude(); if (!bin) return { ok: false, error: "Claude Code non trovato" };
  const env = await getShellEnv();
  return SINCRO.aggiorna({ bin, env, office: config.officeDir, model: config.modelSincro || "sonnet",
    onStato: (t) => send("canale:sync", { stato: "in_corso", testo: t, motivo }),
    onFine: (r) => {
      let importati = null;
      if (r.zip) { try { importati = CANALE.importa(config.officeDir, r.zip).video; } catch (e) { console.error("import", e.message); } }
      config.ultimaSincro = { il: new Date().toISOString(), ok: r.ok, testo: String(r.testo || "").slice(0, 300), importati }; saveConfig();
      send("canale:sync", { stato: r.ok ? "fatto" : "errore", ...config.ultimaSincro });
      send("office:canale", CANALE.tutto(config.officeDir));
    } });
}
ipcMain.handle("canale:sync", () => sincroPlancia("a mano"));
ipcMain.handle("canale:sync-info", () => ({ ultima: config.ultimaSincro || null, auto: config.autoPlancia !== false, inCorso: SINCRO.inCorso() }));
ipcMain.handle("canale:set-auto", (_e, v) => { config.autoPlancia = !!v; saveConfig(); return true; });
ipcMain.handle("app:check-update", () => controllaAggiornamenti(false));
ipcMain.handle("app:install-update", async () => {
  const info = ultimoAgg?.disponibile ? ultimoAgg : await AGGIORNA.controlla({ versione: app.getVersion(), env: await getShellEnv() });
  if (!info.disponibile) return { ok: false, info };
  direttore.stop();
  await AGGIORNA.installa({ info, env: await getShellEnv(), app, avanzamento: (t) => send("app:update", { ...info, stato: t }) });
  return { ok: true };
});
ipcMain.handle("claude:say", (_e, text) => direttore.say(text));
ipcMain.handle("claude:stop", () => { direttore.stop(); return true; });
ipcMain.handle("claude:reset", () => { direttore.reset(); return true; });
ipcMain.handle("office:videos", () => readVideos());
ipcMain.handle("canale:get", () => CANALE.tutto(config.officeDir));
ipcMain.handle("canale:save", (_e, patch) => { if (!config.officeDir) return null; CANALE.salva(config.officeDir, patch || {}); return CANALE.tutto(config.officeDir); });
ipcMain.handle("canale:import", async () => {
  if (!config.officeDir) return { ok: false, error: "Prima scegli la cartella dell'ufficio." };
  const r = await dialog.showOpenDialog(win, { title: "Export di YouTube Studio (zip o csv)", properties: ["openFile"], filters: [{ name: "Export YouTube Studio", extensions: ["zip", "csv"] }] });
  if (r.canceled || !r.filePaths[0]) return { ok: false };
  try { const out = CANALE.importa(config.officeDir, r.filePaths[0]); return { ...out, dati: CANALE.tutto(config.officeDir) }; }
  catch (e) { return { ok: false, error: e.message }; }
});
ipcMain.handle("office:worker", (_e, id) => getWorker(id));
ipcMain.handle("office:save-worker", (_e, id, data) => saveWorker(id, data));
ipcMain.handle("office:restore-worker", (_e, id) => restoreSkill(id));
ipcMain.handle("office:add-material", async (_e, id) => {
  const r = REPARTI.find((x) => x.id === id);
  const res = await dialog.showOpenDialog(win, { title: `Materiali per ${r.reparto}`, properties: ["openFile", "multiSelections"] });
  if (res.canceled) return getWorker(id);
  const dst = path.join(skillDir(r), "riferimenti"); fs.mkdirSync(dst, { recursive: true });
  for (const f of res.filePaths) fs.copyFileSync(f, path.join(dst, path.basename(f)));
  return getWorker(id);
});
ipcMain.handle("office:remove-material", (_e, id, nome) => {
  const r = REPARTI.find((x) => x.id === id);
  const p = path.join(skillDir(r), "riferimenti", path.basename(nome));
  if (fs.existsSync(p)) shell.trashItem(p);
  return new Promise((res) => setTimeout(() => res(getWorker(id)), 300));
});
ipcMain.handle("office:attach", async (_e, videoPath) => {
  const res = await dialog.showOpenDialog(win, { title: "Aggiungi file per l'ufficio", properties: ["openFile", "multiSelections"] });
  if (res.canceled) return [];
  const dst = videoPath ? path.join(videoPath, "02_girato") : path.join(config.officeDir, "analisi");
  fs.mkdirSync(dst, { recursive: true });
  const out = [];
  for (const f of res.filePaths) { const d = path.join(dst, path.basename(f)); fs.copyFileSync(f, d); out.push(path.relative(config.officeDir, d)); }
  return out;
});
ipcMain.handle("office:open", (_e, rel) => {
  const p = rel ? path.resolve(config.officeDir, rel) : config.officeDir;
  if (!p.startsWith(config.officeDir)) return false;
  shell.openPath(p); return true;
});
ipcMain.handle("app:open-external", (_e, url) => { if (/^https:\/\//.test(url)) shell.openExternal(url); });

app.whenReady().then(async () => {
  loadConfig(); saveConfig();
  await getShellEnv();
  createWindow();
  watchOffice();
  // aggiornamenti: all'avvio si installano da soli (non c'e' ancora lavoro in corso), poi controllo ogni 6 ore
  if (app.isPackaged && !process.env.UC_SCREENSHOT) {
    setTimeout(() => controllaAggiornamenti(true), 4000);
    setInterval(() => controllaAggiornamenti(false), 6 * 3600e3);
  }
  // Plancia: si aggiorna da sola poco dopo l'avvio e poi ogni 4 ore (se non e' gia' fresca)
  if (!process.env.UC_SCREENSHOT) {
    const giro = () => { if (config.autoPlancia === false) return; const u = config.ultimaSincro?.il ? Date.parse(config.ultimaSincro.il) : 0; if (Date.now() - u > 3.5 * 3600e3) sincroPlancia("automatico"); };
    setTimeout(giro, 90e3); setInterval(giro, 30 * 60e3);
  }
  // a ogni nuova versione dell'app aggiorna i reparti (tiene i file che Damiano ha personalizzato)
  try {
    if (config.officeDir && fs.existsSync(path.join(config.officeDir, ".ufficio", "installati.json")) && config.repartiVersione !== app.getVersion()) {
      installReparti(false); config.repartiVersione = app.getVersion(); saveConfig();
    }
  } catch (e) { console.error("aggiorna reparti", e); }
  app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});
app.on("window-all-closed", () => { direttore.stop(); if (process.platform !== "darwin") app.quit(); });
app.on("before-quit", () => direttore.stop());
