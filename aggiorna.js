// Aggiornamenti automatici senza firma Apple: controlla l'ultima release su GitHub, scarica lo zip giusto,
// sostituisce l'app in /Applications e la riapre. Funziona con repository pubblico o privato
// (per il privato usa l'accesso di GitHub CLI del Mac: `gh auth token`).
const https = require("https");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFile, spawn } = require("child_process");

const REPO = "D7Sette/ufficio-creator";

function token(env) {
  return new Promise((res) => {
    if (process.env.GH_TOKEN) return res(process.env.GH_TOKEN);
    execFile("gh", ["auth", "token"], { env, timeout: 8000 }, (e, out) => res(e ? null : String(out).trim() || null));
  });
}
function richiesta(url, { tok, accept = "application/vnd.github+json", file } = {}, salti = 0) {
  return new Promise((res, rej) => {
    const u = new URL(url);
    const headers = { "User-Agent": "ufficio-creator-app", Accept: accept };
    if (tok && u.hostname === "api.github.com") headers.Authorization = `Bearer ${tok}`;
    https.get(u, { headers }, (r) => {
      if ([301, 302, 303, 307, 308].includes(r.statusCode) && r.headers.location && salti < 5) { r.resume(); return res(richiesta(r.headers.location, { tok, accept, file }, salti + 1)); }
      if (r.statusCode !== 200) { r.resume(); return rej(new Error(`GitHub ha risposto ${r.statusCode}`)); }
      if (file) { const out = fs.createWriteStream(file); r.pipe(out); out.on("finish", () => out.close(() => res(file))); out.on("error", rej); return; }
      let b = ""; r.setEncoding("utf8"); r.on("data", (c) => (b += c)); r.on("end", () => { try { res(JSON.parse(b)); } catch (e) { rej(e); } });
    }).on("error", rej);
  });
}
const confronta = (a, b) => { const x = a.split(".").map(Number), y = b.split(".").map(Number); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); return 0; };

async function controlla({ versione, env, repo = REPO }) {
  const tok = await token(env);
  const rel = await richiesta(`https://api.github.com/repos/${repo}/releases/latest`, { tok });
  const nuova = String(rel.tag_name || "").replace(/^v/, "");
  const arch = process.arch === "arm64" ? "arm64" : "x64";
  const asset = (rel.assets || []).find((a) => a.name.endsWith(`-mac-${arch}.zip`));
  return { versione, nuova, disponibile: !!nuova && confronta(nuova, versione) > 0 && !!asset, note: rel.body || "", asset: asset && { url: asset.url, nome: asset.name, size: asset.size }, tok: !!tok };
}

// scarica, prepara lo script di sostituzione e chiude l'app: lo script la riapre aggiornata
async function installa({ info, env, app, avanzamento = () => {} }) {
  if (process.platform !== "darwin") throw new Error("Aggiornamento automatico disponibile solo sul Mac");
  const tok = await token(env);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "uc-agg-"));
  const zip = path.join(dir, info.asset.nome);
  avanzamento("Scarico la nuova versione…");
  await richiesta(info.asset.url, { tok, accept: "application/octet-stream", file: zip });
  avanzamento("Preparo l'installazione…");
  await new Promise((res, rej) => execFile("/usr/bin/ditto", ["-x", "-k", zip, path.join(dir, "nuova")], (e) => (e ? rej(e) : res())));
  const nuovaApp = path.join(dir, "nuova", "Ufficio Creator.app");
  if (!fs.existsSync(nuovaApp)) throw new Error("Nello zip non trovo Ufficio Creator.app");
  // percorso dell'app in uso: .../Ufficio Creator.app/Contents/MacOS/Ufficio Creator
  const attuale = path.resolve(app.getPath("exe"), "../../..");
  const script = path.join(dir, "installa.sh");
  fs.writeFileSync(script, `#!/bin/bash
while kill -0 ${process.pid} 2>/dev/null; do sleep 0.5; done
rm -rf "${attuale}.vecchia"
mv "${attuale}" "${attuale}.vecchia" && /usr/bin/ditto "${nuovaApp}" "${attuale}" || { mv "${attuale}.vecchia" "${attuale}"; open "${attuale}"; exit 1; }
/usr/bin/xattr -cr "${attuale}" 2>/dev/null
rm -rf "${attuale}.vecchia"
open "${attuale}"
rm -rf "${dir}"
`, { mode: 0o755 });
  spawn("/bin/bash", [script], { detached: true, stdio: "ignore" }).unref();
  avanzamento("Riavvio…");
  setTimeout(() => app.quit(), 300);
  return true;
}

module.exports = { controlla, installa, REPO };
