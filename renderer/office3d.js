// Ufficio 3D: carica ambiente e personaggi fatti in Blender e li anima in base a cosa fanno davvero.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const B = (x, y) => new THREE.Vector3(x, 0, -y); // coordinate Blender (x, y pavimento) -> three
const FRONT_AISLE = -7.4;
const ASSETS = window.UC_ASSETS || "../assets/";
const EXT = window.UC_MODEL_EXT || ".glb";

export class Office3D {
  constructor(container, reparti, { onPick, onReady, quality = "alta" } = {}) {
    this.el = container; this.reparti = reparti; this.onPick = onPick; this.onReady = onReady;
    this.chars = {}; this.clock = new THREE.Timer(); this.hits = [];
    this.quality = quality;
    this.init();
  }

  init() {
    const w = this.el.clientWidth, h = this.el.clientHeight;
    const r = (this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" }));
    r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    r.setSize(w, h);
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.el.appendChild(r.domElement);
    this.labels = new CSS2DRenderer(); this.labels.setSize(w, h);
    Object.assign(this.labels.domElement.style, { position: "absolute", inset: "0", pointerEvents: "none" });
    this.el.appendChild(this.labels.domElement);

    const s = (this.scene = new THREE.Scene());
    s.background = new THREE.Color("#0b0d14");
    s.fog = new THREE.Fog("#0b0d14", 38, 70);
    const pm = new THREE.PMREMGenerator(r);
    s.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    s.environmentIntensity = 0.32;

    this.camera = new THREE.PerspectiveCamera(32, w / h, 0.1, 200);
    this.home = { pos: new THREE.Vector3(7, 25, 29), target: new THREE.Vector3(0.6, 0, 0.4) };
    this.camera.position.copy(this.home.pos);
    const c = (this.controls = new OrbitControls(this.camera, r.domElement));
    c.target.copy(this.home.target); c.enableDamping = true; c.dampingFactor = 0.08;
    c.minDistance = 5; c.maxDistance = 55;
    c.addEventListener("start", () => (this.moved = true)); c.maxPolarAngle = 1.25; c.screenSpacePanning = false;

    s.add(new THREE.HemisphereLight("#cfe0ff", "#3b2a1f", 0.75));
    const key = new THREE.DirectionalLight("#ffe7c7", 1.8);
    key.position.set(10, 22, 12); key.castShadow = true;
    key.shadow.mapSize.set(this.quality === "alta" ? 4096 : 2048, this.quality === "alta" ? 4096 : 2048);
    Object.assign(key.shadow.camera, { left: -18, right: 18, top: 14, bottom: -14, near: 1, far: 60 });
    key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02;
    s.add(key);
    const fill = new THREE.DirectionalLight("#9db4ff", 0.5); fill.position.set(-20, 10, -4); s.add(fill);

    this.composer = new EffectComposer(r);
    this.composer.addPass(new RenderPass(s, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.42, 0.35, 1.05);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    new ResizeObserver(() => this.resize()).observe(this.el);
    r.domElement.addEventListener("pointermove", (e) => this.hover(e));
    r.domElement.addEventListener("click", (e) => this.click(e));
    r.domElement.addEventListener("dblclick", (e) => this.click(e, true));
    this.raycaster = new THREE.Raycaster(); this.mouse = new THREE.Vector2();
    this.load();
    r.setAnimationLoop(() => this.tick());
  }

  async load() {
    const loader = new GLTFLoader();
    const [office, people] = await Promise.all([loader.loadAsync(ASSETS + "office" + EXT), loader.loadAsync(ASSETS + "characters" + EXT)]);
    this.office = office.scene; this.office.updateMatrixWorld(true);
    this.anchors = {}; this.visits = {};
    this.office.traverse((o) => {
      if (o.name.startsWith("anchor_")) this.anchors[o.name.slice(7)] = o;
      if (o.name.startsWith("visit_")) this.visits[o.name.slice(6)] = o;
    });
    this.scene.add(this.mergeStatic(this.office));
    this.addLamps();
    people.scene.updateMatrixWorld(true);
    for (const rep of this.reparti) {
      const root = people.scene.getObjectByName("char_" + rep.id);
      if (!root) continue;
      root.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; m.userData.charId = rep.id; } });
      this.scene.add(root);
      this.setupChar(rep, root);
    }
    this.onReady && this.onReady();
  }

  // unisco tutta la geometria ferma per materiale: poche chiamate di disegno, ufficio fluido
  mergeStatic(root) {
    const groups = new Map();
    root.traverse((o) => {
      if (!o.isMesh) return;
      const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
      for (const k of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(k)) g.deleteAttribute(k);
      if (!g.attributes.uv) g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
      if (!g.index) { const idx = []; for (let i = 0; i < g.attributes.position.count; i++) idx.push(i); g.setIndex(idx); }
      const key = o.material.uuid;
      if (!groups.has(key)) groups.set(key, { mat: o.material, geos: [] });
      groups.get(key).geos.push(g);
    });
    const out = new THREE.Group();
    for (const { mat, geos } of groups.values()) {
      const merged = mergeGeometries(geos, false);
      if (!merged) continue;
      const mesh = new THREE.Mesh(merged, mat);
      const transparent = mat.transparent || mat.opacity < 1;
      mesh.castShadow = !transparent && !mat.emissiveMap; mesh.receiveShadow = true;
      if (mat.name === "neon_logo") mat.emissiveIntensity *= 0.3;
      if (mat.name === "lamp_glow") mat.emissiveIntensity *= 0.5;
      if (mat.name === "glass") { mat.transparent = true; mat.opacity = 0.16; mat.depthWrite = false; mesh.castShadow = false; }
      if (mat.emissive && (mat.emissiveIntensity > 0 || mat.emissiveMap)) mesh.castShadow = false;
      out.add(mesh);
    }
    return out;
  }

  addLamps() {
    for (const [x, y] of [[-13.5, 3.2], [8, 3.6], [-8.6, -7]]) {
      const l = new THREE.PointLight("#ffcf94", 2.5, 7, 1.8); l.position.copy(B(x, y)).setY(1.55); this.scene.add(l);
    }
    const neon = new THREE.PointLight("#ffd9a8", 4, 9, 1.8); neon.position.copy(B(0, 9.3)).setY(2.4); this.scene.add(neon);
    const dirL = new THREE.PointLight("#f5b942", 2.5, 7, 1.8); dirL.position.copy(B(11, -4)).setY(2.3); this.scene.add(dirL);
  }

  setupChar(rep, root) {
    const id = rep.id;
    const get = (n) => root.getObjectByName(`${id}_${n}`);
    const ch = {
      id, rep, root, legL: get("legL"), legR: get("legR"), armL: get("armL"), armR: get("armR"),
      head: get("head"), torso: get("torso"), mode: "seated", activity: "idle", t: Math.random() * 10,
      path: null, speed: 2.4, bubbleUntil: 0, doneUntil: 0, phase: Math.random() * 6,
    };
    const a = this.anchors[id];
    if (a) {
      const p = new THREE.Vector3(); a.getWorldPosition(p);
      const q = new THREE.Quaternion(); a.getWorldQuaternion(q);
      ch.seat = { pos: p, quat: q.clone(), y: id === "tu" ? 0.0 : 0.06 };
      root.position.copy(p).setY(ch.seat.y); root.quaternion.copy(q);
      if (id === "tu") { ch.mode = "standing"; }
    }
    // cartellino col nome e nuvoletta
    const tag = document.createElement("div");
    tag.className = "tag3d";
    tag.innerHTML = `<div class="bubble3d"></div><div class="name3d"><i style="background:${rep.colore}"></i><b></b><span>${rep.reparto}</span></div>`;
    tag.querySelector("b").textContent = rep.nome;
    const obj = new CSS2DObject(tag); obj.position.set(0, 1.95, 0); root.add(obj);
    ch.tag = tag; ch.bubble = tag.querySelector(".bubble3d"); ch.nameEl = tag.querySelector("b");
    // anello di stato sul pavimento
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.68, 48), new THREE.MeshBasicMaterial({ color: rep.colore, transparent: true, opacity: 0, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2; ring.position.copy(root.position).setY(0.03);
    this.scene.add(ring); ch.ring = ring;
    // zona cliccabile
    const hit = new THREE.Mesh(new THREE.BoxGeometry(1.4, 2.0, 1.4), new THREE.MeshBasicMaterial({ visible: false }));
    hit.position.copy(root.position).setY(1.0); hit.userData.charId = id; this.scene.add(hit); this.hits.push(hit);
    root.traverse((m) => { if (m.isMesh) this.hits.push(m); });
    this.chars[id] = ch;
  }

  setName(id, nome) { const c = this.chars[id]; if (c) c.nameEl.textContent = nome; }

  // --------------------------------------------------------------- stati pilotati dall'app
  say(id, text, ms = 6000) {
    const c = this.chars[id]; if (!c) return;
    c.bubble.textContent = text; c.bubble.classList.add("on"); c.bubbleUntil = performance.now() + ms;
  }
  setWorking(id, on, text) {
    const c = this.chars[id]; if (!c) return;
    c.activity = on ? "working" : "idle";
    if (on && text) this.say(id, text, 60000);
    if (!on) { c.bubble.classList.remove("on"); }
    c.tag.classList.toggle("working", on);
  }
  setDone(id, ok = true) {
    const c = this.chars[id]; if (!c) return;
    c.activity = "done"; c.doneUntil = performance.now() + 3500;
    this.say(id, ok ? "Consegnato ✓" : "Problema, lo segnalo al Direttore", 3500);
    c.tag.classList.remove("working"); c.tag.classList.add(ok ? "done" : "error");
    setTimeout(() => c.tag.classList.remove("done", "error"), 3600);
  }
  setWaiting(id, text) {
    const c = this.chars[id]; if (!c) return;
    c.activity = text ? "waiting" : "idle";
    if (text) this.say(id, text, 1e9); else c.bubble.classList.remove("on");
    c.tag.classList.toggle("waiting", !!text);
  }
  setStatus(map) { // stati dalla catena di stato.md: fatto / in_corso / da_fare / rifare
    for (const [id, c] of Object.entries(this.chars)) {
      const st = map[id];
      c.tag.dataset.stato = st || "";
    }
  }

  // il Direttore va alla scrivania di un reparto e poi torna
  visit(id, thenText) {
    const d = this.chars.dir, v = this.visits[id];
    if (!d || !v || id === "dir") return;
    const vp = new THREE.Vector3(); v.getWorldPosition(vp);
    const start = d.root.position.clone();
    const zone = this.anchors[id]; const zp = new THREE.Vector3(); zone.getWorldPosition(zp);
    const cx = zp.x + 2.3;
    const pts = [start, B(start.x, FRONT_AISLE), B(cx, FRONT_AISLE), new THREE.Vector3(cx, 0, vp.z), vp];
    const back = [...pts].reverse(); back[back.length - 1] = d.seat.pos.clone();
    d.queue = [{ path: pts, face: id, text: thenText }, { wait: 2600 }, { path: back, sit: true }];
    if (d.mode === "seated") this.standUp(d);
    this.nextStep(d);
  }
  standUp(c) { c.mode = "standing"; c.root.position.y = 0; }
  nextStep(c) {
    const s = c.queue && c.queue.shift();
    if (!s) return;
    if (s.path) { c.mode = "walking"; c.path = s.path.map((p) => p.clone().setY(0)); c.pi = 1; c.after = s; }
    if (s.wait) { c.mode = "standing"; c.activity = "talking"; c.waitUntil = performance.now() + s.wait; }
  }

  // --------------------------------------------------------------- animazione
  tick() {
    if (this.paused) return;
    this.clock.update(); const dt = Math.min(this.clock.getDelta(), 0.05), now = performance.now();
    for (const c of Object.values(this.chars)) this.animate(c, dt, now);
    this.controls.update();
    if (this.camAnim) this.stepCam(dt);
    this.composer.render();
    this.labels.render(this.scene, this.camera);
  }

  animate(c, dt, now) {
    c.t += dt;
    const t = c.t, sin = Math.sin;
    if (c.bubbleUntil && now > c.bubbleUntil) { c.bubble.classList.remove("on"); c.bubbleUntil = 0; }
    if (c.activity === "done" && now > c.doneUntil) c.activity = "idle";
    const ringTarget = c.activity === "working" ? 0.55 + 0.35 * sin(t * 4) : c.activity === "waiting" ? 0.5 + 0.4 * sin(t * 3) : c.activity === "done" ? 0.9 : 0;
    c.ring.material.opacity += (ringTarget - c.ring.material.opacity) * Math.min(1, dt * 6);
    if (c.activity === "done") c.ring.material.color.set("#3ddc84"); else c.ring.material.color.set(c.rep.colore);

    if (c.mode === "walking" && c.path) {
      const target = c.path[c.pi], pos = c.root.position;
      const dir = target.clone().sub(pos); dir.y = 0;
      const dist = dir.length();
      if (dist < 0.05) {
        c.pi++;
        if (c.pi >= c.path.length) {
          c.path = null; const s = c.after;
          if (s.sit) { c.mode = "seated"; c.root.position.copy(c.seat.pos).setY(c.seat.y); c.root.quaternion.copy(c.seat.quat); }
          else { c.mode = "standing"; if (s.face) this.faceTo(c, this.chars[s.face]?.root.position); if (s.text) this.say(c.id, s.text, 3000); }
          this.nextStep(c);
        }
      } else {
        dir.normalize(); pos.addScaledVector(dir, Math.min(dist, c.speed * dt));
        const yaw = Math.atan2(dir.x, dir.z);
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, yaw, 0));
        c.root.quaternion.slerp(q, Math.min(1, dt * 10));
      }
      c.ring.position.copy(c.root.position).setY(0.03);
      const sw = sin(t * 9);
      c.legL.rotation.x = sw * 0.55; c.legR.rotation.x = -sw * 0.55;
      c.armL.rotation.x = -sw * 0.45; c.armR.rotation.x = sw * 0.45; c.armL.rotation.z = 0; c.armR.rotation.z = 0;
      c.root.position.y = Math.abs(sin(t * 9)) * 0.035;
      c.head.rotation.set(0, 0, 0);
      return;
    }
    if (c.mode === "standing") {
      if (c.waitUntil && now > c.waitUntil) { c.waitUntil = 0; c.activity = "idle"; this.nextStep(c); }
      c.legL.rotation.x = 0; c.legR.rotation.x = 0; c.root.position.y = 0;
      c.ring.position.copy(c.root.position).setY(0.03);
      if (c.activity === "talking" || c.activity === "waiting") {
        c.armR.rotation.x = -1.2 + sin(t * 5) * 0.35; c.armR.rotation.z = -0.25;
        c.armL.rotation.x = -0.3 + sin(t * 3) * 0.1; c.armL.rotation.z = 0.05;
        c.head.rotation.y = sin(t * 1.3) * 0.25;
      } else if (c.activity === "working") {
        c.armL.rotation.x = -1.3; c.armR.rotation.x = -1.35 + sin(t * 2) * 0.1; c.head.rotation.x = 0.15;
      } else {
        c.armL.rotation.x = sin(t * 1.4) * 0.05; c.armR.rotation.x = -sin(t * 1.4) * 0.05; c.armL.rotation.z = 0.08; c.armR.rotation.z = -0.08;
        c.head.rotation.y = sin(t * 0.5 + c.phase) * 0.35; c.head.rotation.x = 0;
      }
      c.torso.scale.y = 1 + sin(t * 2) * 0.012;
      return;
    }
    // seduto
    c.legL.rotation.x = -1.45; c.legR.rotation.x = -1.45;
    c.torso.scale.y = 1 + sin(t * 2 + c.phase) * 0.012;
    if (c.activity === "working") {
      c.armL.rotation.x = -1.15 + sin(t * 22) * 0.07; c.armR.rotation.x = -1.15 + sin(t * 22 + 1.6) * 0.07;
      c.armL.rotation.z = -0.12; c.armR.rotation.z = 0.12;
      c.head.rotation.x = 0.12 + sin(t * 3) * 0.03; c.head.rotation.y = sin(t * 0.7) * 0.18;
    } else if (c.activity === "done") {
      c.armR.rotation.x = -2.9; c.armR.rotation.z = -0.25 + sin(t * 10) * 0.12; c.armL.rotation.x = -0.9; c.head.rotation.x = -0.1;
    } else {
      const look = sin(t * 0.35 + c.phase);
      c.armL.rotation.x = -0.95 + sin(t * 1.1 + c.phase) * 0.03; c.armR.rotation.x = -0.95; c.armL.rotation.z = -0.05; c.armR.rotation.z = 0.05;
      c.head.rotation.y = look > 0.8 ? 0.5 : look < -0.85 ? -0.45 : 0; c.head.rotation.x = 0.05;
    }
  }

  faceTo(c, p) { if (!p) return; const d = p.clone().sub(c.root.position); c.root.quaternion.setFromEuler(new THREE.Euler(0, Math.atan2(d.x, d.z), 0)); }

  // --------------------------------------------------------------- camera e interazione
  focus(id) {
    const c = this.chars[id]; if (!c) return;
    const p = c.root.position.clone();
    this.camAnim = { pos: p.clone().add(new THREE.Vector3(3.2, 4.2, 5.2)), target: p.clone().setY(0.9) };
  }
  resetView() { this.camAnim = { pos: this.home.pos.clone(), target: this.home.target.clone() }; }
  stepCam(dt) {
    const k = Math.min(1, dt * 3.2);
    this.camera.position.lerp(this.camAnim.pos, k); this.controls.target.lerp(this.camAnim.target, k);
    if (this.camera.position.distanceTo(this.camAnim.pos) < 0.05) this.camAnim = null;
  }
  pick(e) {
    const r = this.renderer.domElement.getBoundingClientRect();
    this.mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this.raycaster.setFromCamera(this.mouse, this.camera);
    const hit = this.raycaster.intersectObjects(this.hits, false)[0];
    return hit ? hit.object.userData.charId : null;
  }
  hover(e) {
    const id = this.pick(e);
    this.renderer.domElement.style.cursor = id ? "pointer" : "grab";
    for (const c of Object.values(this.chars)) c.tag.classList.toggle("hover", c.id === id);
  }
  click(e, dbl) { const id = this.pick(e); if (id) { if (dbl) this.focus(id); this.onPick && this.onPick(id); } }
  fitHome() { // distanza che fa stare in vista circa 24 metri di ufficio, qualunque sia la finestra
    const hf = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * this.camera.aspect);
    const d = THREE.MathUtils.clamp(12 / Math.tan(hf / 2), 26, 46);
    const dir = new THREE.Vector3(7, 25, 29).normalize();
    this.home.pos.copy(this.home.target).addScaledVector(dir, d);
  }
  resize() {
    const w = this.el.clientWidth, h = this.el.clientHeight; if (!w || !h) return;
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
    const wasHome = !this.moved; this.fitHome(); if (wasHome) { this.camera.position.copy(this.home.pos); this.controls.target.copy(this.home.target); }
    this.renderer.setSize(w, h); this.composer.setSize(w, h); this.labels.setSize(w, h);
  }
}
