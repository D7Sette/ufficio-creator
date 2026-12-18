// Simulazione (non usa Claude) e finta API per l'anteprima nel browser.
import REP from "./reparti.js";

const CHAIN = [
  ["1", "Strategia", "str"], ["D1", "Direttore: idea", "dir"], ["2", "Script", "scr"], ["D2", "Direttore: script", "dir"],
  ["3", "Creator: riprese", "tu"], ["4", "Montaggio", "mon"], ["5", "Colore", "col"], ["6", "Audio", "aud"], ["D3", "Direttore: taglio", "dir"],
  ["7", "Copertine", "cop"], ["8", "Titoli e SEO", "seo"], ["9", "Copyright", "cpy"], ["10", "Repurposing", "sho"], ["D4", "Direttore: pacchetto", "dir"],
  ["11", "Creator: revisione finale", "tu"], ["12", "Distribuzione", "dis"], ["13", "Analytics", "ana"],
];

function video(states, extra = {}) {
  return {
    cartella: "VIDEO-2026-002_pista-coppa-del-mondo-bici-economica", path: null, id: "VIDEO-2026-002",
    titolo: "Pista di Coppa del Mondo con la bici piu' economica", fase: extra.fase || "", prossima: extra.prossima || "",
    chi: extra.chi || "Direttore", uscita: "venerdi' 18:00",
    catena: CHAIN.map(([fase, reparto, id], i) => ({ fase, reparto, id, stato: states[i] || "da_fare", decisione: fase.startsWith("D") })),
    modificato: Date.now(),
  };
}
const st = (n, cur = "in_corso") => CHAIN.map((_, i) => (i < n ? "fatto" : i === n ? cur : "da_fare"));

export function simulation(emit, nameOf = (k) => k) {
  let stopped = false; const timers = [];
  let t = 0; let id = 0;
  const at = (ms, fn) => { t += ms; timers.push(setTimeout(() => !stopped && fn(), t)); };
  const agent = (k, desc, tools, ms = 1400) => {
    const aid = "sim" + ++id;
    at(400, () => emit({ t: "agent-start", k, id: aid, description: desc }));
    for (const s of tools) { const tid = "sim" + ++id; at(ms, () => emit({ t: "tool", k, id: tid, name: "Bash", summary: s })); at(200, () => emit({ t: "tool-end", k, id: tid, ok: true })); }
    at(ms, () => emit({ t: "agent-end", k, id: aid, ok: true }));
  };
  const para = (jobs) => { // reparti in parallelo
    const ids = jobs.map(() => "sim" + ++id);
    at(400, () => jobs.forEach(([k, desc], i) => emit({ t: "agent-start", k, id: ids[i], description: desc })));
    const maxSteps = Math.max(...jobs.map((j) => j[2].length));
    for (let s = 0; s < maxSteps; s++) at(1500, () => jobs.forEach(([k, , tools]) => tools[s] && emit({ t: "tool", k, id: "x" + ++id, name: "Bash", summary: tools[s] })));
    at(1400, () => jobs.forEach(([k], i) => emit({ t: "agent-end", k, id: ids[i], ok: true })));
  };
  const say = (ms, text) => at(ms, () => emit({ t: "sim-say", text }));
  const vid = (ms, states, extra) => at(ms, () => emit({ t: "sim-videos", videos: [video(states, extra)] }));
  const dirTool = (ms, s) => at(ms, () => emit({ t: "tool", k: "dir", id: "d" + ++id, name: "Bash", summary: s }));

  at(200, () => emit({ t: "sim-user", text: "Direttore, nuovo video: la pista di Coppa del Mondo con la bici piu' economica" }));
  vid(300, st(0), { fase: "Strategia", prossima: "Strategia valuta l'idea" });
  say(900, `Ricevuto. Apro la cartella **VIDEO-2026-002** e faccio partire ${nameOf("str")} di Strategia.`);
  agent("str", "Valuta l'idea e altre 4, scrive il brief", ["Cerco online: trend downhill bici economica", "Pagella: 18/20 domanda reale", "Scrivo 00_brief.md"]);
  dirTool(800, "D1: approvo l'idea (18/20)"); vid(200, st(2), { fase: "Script", prossima: "Script scrive gancio e scheda riprese" });
  agent("scr", "Gancio, struttura e scheda riprese", ["Studio i tuoi 3 video migliori", "Gancio: «300 euro contro la pista piu' dura d'Italia»", "Scrivo la scheda riprese (12 inquadrature)"]);
  dirTool(800, "D2: script approvato"); vid(200, st(4), { fase: "Riprese", prossima: "Gira seguendo la scheda riprese", chi: "Creator" });
  say(700, `**Script pronto e approvato.** Tocca a te: gira seguendo la scheda riprese (12 inquadrature, circa 40 minuti) e metti i file in \`02_girato\`.\n\nProssimo passo: quando hai girato scrivi “Vai avanti”.`);
  at(4500, () => emit({ t: "sim-user", text: "Fatto, ho messo i file in 02_girato. Vai avanti" }));
  vid(300, st(5), { fase: "Montaggio", prossima: "Montaggio taglia il girato" });
  agent("mon", "Trascrive, taglia pause ed errori, timeline per Resolve", ["Lancio trascrivi.py (18 min di girato)", "Tolgo 6 min di pause e 4 take sbagliate", "Creo timeline .fcpxml e marker", "Anteprima del montaggio: 9:42"], 1600);
  vid(200, st(6), { fase: "Colore e audio", prossima: "Colore e Audio in parallelo" });
  para([["col", "Uniforma le camere e crea la LUT", ["Analizzo 3 camere: GoPro troppo fredda", "Correggo bilanciamento", "Creo look_canale.cube"]],
        ["aud", "Pulisce la voce, -14 LUFS", ["Tolgo vento e rumore della catena", "Voce a -14 LUFS / -1 dBTP", "Esporto voce_master.wav"]]]);
  dirTool(900, "Lancio controllo_qualita.py: 31 verdi, 2 gialli"); dirTool(900, "D3: taglio approvato");
  vid(200, st(9), { fase: "Pacchetto", prossima: "Copertine, titoli e copyright" });
  para([["cop", "3 copertine diverse per Test & Compare", ["Estraggo i 12 frame piu' nitidi", "Copertina A: tu + bici + pista", "Le provo a 168 px nel feed"]],
        ["seo", "Titolo, descrizione, capitoli e 3 titoli da testare", ["Titolo: «300€ di bici sulla pista di Coppa del Mondo»", "Capitoli e descrizione", "3 titoli per Test & Compare"]],
        ["cpy", "Musica, marchi e regole YouTube", ["Musica: libreria audio YouTube", "Marchi bici: ok, nessuna sponsorizzazione", "Esito: VERDE"]]]);
  agent("sho", "2 Short verticali con gancio", ["Trovo i 2 momenti migliori", "crea_short.py: 2 Short 1080x1920"], 1300);
  dirTool(900, "D4: pacchetto approvato · 38 verdi, 1 giallo");
  vid(300, st(14), { fase: "Revisione finale", prossima: "Guarda il video finito e dimmi: va bene o da rifare?", chi: "Creator" });
  say(600, `**Revisione finale pronta.** Controllo qualita': PASSA · 38 verdi, 1 giallo (il cielo nel minuto 4 e' un po' bruciato).\n\n| | |\n|---|---|\n| Video | 9:42, colore e audio finiti |\n| Copertina | A (B e C in Test & Compare) |\n| Titolo | 300€ di bici sulla pista di Coppa del Mondo |\n| Short | 2 pronti |\n\nProssimo passo: rispondi **va bene** o **da rifare** con le tue note.`);
  at(800, () => emit({ t: "sim-end" }));
  return () => { stopped = true; timers.forEach(clearTimeout); emit({ t: "sim-end" }); };
}

export function createDemoApi() {
  const handlers = [];
  const emit = (e) => handlers.forEach((h) => h(e));
  const R = Object.fromEntries(REP.reparti.map((r) => [r.id, r]));
  return {
    demo: true,
    checkSetup: async () => ({ claude: null, office: true, reparti: true, demo: true }),
    ping: async () => ({ ok: false, error: "Anteprima nel browser" }),
    installClaude: async () => {}, login: async () => {}, chooseFolder: async () => null,
    installReparti: async () => ({ ok: true, files: [] }), setSettings: async (s) => s,
    say: async () => {
      setTimeout(() => emit({ t: "sim-say", text: "Questa e' l'anteprima nel browser: qui non sono collegato a Claude. Nell'app **Ufficio Creator** sul tuo Mac ti rispondo davvero e faccio lavorare i reparti. Intanto premi **Simulazione** in alto." }), 600);
      setTimeout(() => emit({ t: "result", ok: true, subtype: "success" }), 700);
      return true;
    },
    stop: async () => true, reset: async () => true,
    videos: async () => [video(st(4), { fase: "Riprese", prossima: "Gira seguendo la scheda riprese", chi: "Creator" })],
    worker: async (id) => ({ id, nome: R[id].nome, modello: "inherit", istruzioni: "", materiali: [], memoria: "",
      skill: `# ${R[id].ruolo}\n\nNell'app sul Mac qui leggi e modifichi la skill vera del reparto (.claude/skills/${R[id].skill || ""}/SKILL.md).` }),
    saveWorker: async (id, d) => ({ id, ...d }), restoreWorker: async (id) => ({ id }),
    addMaterial: async (id) => ({ id, materiali: [] }), removeMaterial: async (id) => ({ id, materiali: [] }),
    attach: async () => [], open: async () => false, openExternal: async (u) => window.open(u, "_blank"),
    canale: async () => ({ canale: { video: [], storico: [], cadenza: { lunghi: 1, shorts: 3 } }, calendario: { righe: [] } }),
    saveCanale: async () => null, importCanale: async () => ({ ok: false, error: "Nell'anteprima non posso leggere file: usa l'app sul Mac." }),
    onClaude: (fn) => handlers.push(fn), onVideos: () => {}, onCanale: () => {}, onSync: () => {}, syncInfo: async () => ({ auto: true }), syncCanale: async () => ({ ok: false, error: "Nell'anteprima non posso aprire YouTube Studio" }),
  };
}
