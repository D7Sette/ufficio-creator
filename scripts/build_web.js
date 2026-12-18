// Prepara l'anteprima web (senza Electron): stessi file dell'app, solo le dipendenze usate.
const fs = require("fs"), path = require("path");
const R = path.join(__dirname, ".."), SRC = path.join(R, "renderer"), OUT = path.join(R, "dist-web");
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
const MAP = { three: "vendor/three/three.module.js", "three/addons/": "vendor/three/jsm/" };
const seen = new Set();
function resolve(spec, from) {
  if (spec === "three") return path.join(SRC, MAP.three);
  if (spec.startsWith("three/addons/")) return path.join(SRC, MAP["three/addons/"], spec.slice(13));
  return path.resolve(path.dirname(from), spec);
}
function crawl(file) {
  if (seen.has(file)) return; seen.add(file);
  const src = fs.readFileSync(file, "utf8");
  const re = /(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\s*['"]([^'"]+)['"]/g;
  let m; while ((m = re.exec(src))) crawl(resolve(m[1] || m[2], file));
}
crawl(path.join(SRC, "app.js"));
// le librerie (three, marked, DOMPurify) nell'anteprima arrivano dal CDN jsdelivr, versioni fisse
const V = (n) => require(path.join(R, "node_modules", n, "package.json")).version;
const CDN = { three: `https://cdn.jsdelivr.net/npm/three@${V("three")}/`, marked: `https://cdn.jsdelivr.net/npm/marked@${V("marked")}/lib/marked.esm.js`, purify: `https://cdn.jsdelivr.net/npm/dompurify@${V("dompurify")}/dist/purify.es.mjs` };
for (const f of [...seen]) if (f.includes(path.sep + "vendor" + path.sep)) seen.delete(f);
for (const f of seen) { const d = path.join(OUT, path.relative(SRC, f)); fs.mkdirSync(path.dirname(d), { recursive: true }); fs.copyFileSync(f, d); }
fs.copyFileSync(path.join(SRC, "style.css"), path.join(OUT, "style.css"));
const appjs = path.join(OUT, "app.js");
fs.writeFileSync(appjs, fs.readFileSync(appjs, "utf8").replace("./vendor/marked.esm.js", CDN.marked).replace("./vendor/purify.es.mjs", CDN.purify));
let html = fs.readFileSync(path.join(SRC, "index.html"), "utf8");
html = html.replace('"three": "./vendor/three/three.module.js", "three/addons/": "./vendor/three/jsm/"', `"three": "${CDN.three}build/three.module.js", "three/addons/": "${CDN.three}examples/jsm/"`);
html = html.replace("<title>Ufficio Creator</title>", `<title>Ufficio Creator</title>
<meta name="claude:search" content="Anteprima dell'app Ufficio Creator: un ufficio 3D con tredici assistenti AI per un canale YouTube, ognuno alla sua scrivania. Si guarda una simulazione in cui un video passa da strategia, script, montaggio, colore, audio, copertine, titoli e copyright, e si apre la scheda di ogni dipendente. Somiglia a un gioco gestionale isometrico.">
<link rel="artifact-thumbnail" href="assets/thumb.jpg">
<script>window.UC_ASSETS = "assets/"; window.UC_MODEL_EXT = ".gltf.json";</script>`);
fs.writeFileSync(path.join(OUT, "index.html"), html);
fs.cpSync(path.join(R, "assets"), path.join(OUT, "assets"), { recursive: true });
// GLB -> glTF incorporato (JSON con i dati in base64): stesso modello, formato servibile come .json
for (const n of ["office", "characters"]) {
  const g = path.join(OUT, "assets", n + ".glb"), buf = fs.readFileSync(g);
  const jsonLen = buf.readUInt32LE(12), json = JSON.parse(buf.slice(20, 20 + jsonLen).toString("utf8"));
  const binStart = 20 + jsonLen + 8, binLen = buf.readUInt32LE(20 + jsonLen);
  json.buffers[0].uri = "data:application/octet-stream;base64," + buf.slice(binStart, binStart + binLen).toString("base64");
  fs.writeFileSync(path.join(OUT, "assets", n + ".gltf.json"), JSON.stringify(json)); fs.rmSync(g);
}
console.log("web:", seen.size, "moduli");
