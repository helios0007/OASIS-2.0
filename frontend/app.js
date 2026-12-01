// ---------------- state ----------------
const S = { view: "map", mapView: "3d", zone: null, zdraw: null, zpick: null, zbuild: "exposure", zground: "utci", zhour: "11", zshade: "12", zop: .85, vmode: "3d", projMenu: false, editing: null, design: {}, air: "airport", rooms: "felt", unitRoom: null, week: "heatwave", cut: "evening", backup: "none", share: "ac4",
  draft: null, running: false, flat: "U3|4", hour: 68, playing: false, dock: "timeline", insp: "flat",
  colourBy: "safe", open: { 4: true, 3: false, 2: false, 1: false }, cmp: ["normal|none|none", "heatwave|none|none", "heatwave|evening|none"] };
const UNITS = ["U1", "U2", "U3", "U4", "U5", "U6"];
const WEEK = { normal: "Typical May week", heatwave: "Heatwave 1–7 May 2024" };
const CUT = { none: "No cut", evening: "Cut 20–21", overload: "Cut 21–24", grid: "Grid fails" };
const BACKUP = { none: "no backup", inverter: "inverter", generator: "generator" };
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const STNAME = s => s === 4 ? "top storey" : s === 1 ? "ground" : `storey ${s}`;
const flatName = k => { const [u, s] = k.split("|"); return `${u} · ${STNAME(+s)}`; };
// the block case shown: street air (Urban Weather Generator, AC heat of the share of flats) when it was run for this cut
const weatherKey = (w = S.week) => w === "heatwave" && S.air === "street" ? `heatwave_${S.share}` : w;
const key = (w = S.week, c = S.cut, b = S.backup) => { const k = `${weatherKey(w)}|${c}|${c === "none" ? "none" : b}`; return D.flats[k] ? k : `${w}|${c}|${c === "none" ? "none" : b}`; };
const caseName = k => { const [w, c, b] = k.split("|"); return `${w === "normal" ? "Typical week" : w.startsWith("heatwave_ac") ? `Heatwave, street air (AC ${w.slice(11)} %)` : "Heatwave"}${c === "none" ? "" : " + " + CUT[c].toLowerCase()}${c !== "none" && b !== "none" ? ", " + b : ""}`; };
const SAVED = ["normal|none|none", "normal|evening|none", "heatwave|none|none", "heatwave|evening|none", "heatwave|overload|none", "heatwave|grid|none", "heatwave|evening|inverter"];

function flats(k){ return D.flats[k]; }
function stats(k){
  const e = Object.entries(flats(k)), v = e.map(x => x[1][0]);
  const worst = e.reduce((a, b) => b[1][0] < a[1][0] ? b : a);
  return { mean: v.reduce((a, b) => a + b, 0) / v.length, min: Math.min(...v), max: Math.max(...v), worst: worst[0] };
}
// hour-by-hour results exist for a flat once it has been run room by room (unit level, ▶ Simulate)
function hourly(k = key(), flat = S.flat){ return RUNS[runKey(k, flat)] || null; }
// ColorBrewer YlOrRd, OASIS 1.0's data palette: kept for data only
const STOPS = [[0, "#ffffcc"], [.3, "#ffeda0"], [.4, "#feb24c"], [.5, "#fd8d3c"], [.6, "#fc4e2a"], [.7, "#e31a1c"], [.85, "#b10026"], [1, "#800026"]];
function ramp(t){
  t = Math.max(0, Math.min(1, t));
  for (let i = 1; i < STOPS.length; i++) if (t <= STOPS[i][0]) {
    const [a, ca] = STOPS[i - 1], [b, cb] = STOPS[i], u = (t - a) / (b - a);
    const p = c => [1, 3, 5].map(j => parseInt(c.slice(j, j + 2), 16));
    return "rgb(" + p(ca).map((x, j) => Math.round(x + (p(cb)[j] - x) * u)).join(",") + ")";
  }
  return STOPS[STOPS.length - 1][1];
}
const safeT = h => (168 - h) / 108;           // 168 h safe = pale, 60 h = deep red
const hiT = hi => (hi - 27) / 25;             // felt heat 27 °C pale, 52 °C deep red
const day = h => Math.floor(h / 24), hh = h => h % 24;
const clock = h => S.week !== "normal" ? `${["Wed", "Thu", "Fri", "Sat", "Sun", "Mon", "Tue"][day(h)]} ${day(h) + 1} May · ${String(hh(h)).padStart(2, "0")}:00` : `Day ${day(h) + 1} · ${String(hh(h)).padStart(2, "0")}:00`;

// ---------------- 3D block from the real plan (Three.js) ----------------
// D.geom: every flat's room rectangles, balconies, outline and the 3 stair cores, in metres
// (x along the block, y = plan's up = rear). Three.js: X = x, Y = height, Z = -y.
let VIEW = null, THUMBS = [];
function disposeViews(){ if (typeof ZVIEW !== "undefined" && ZVIEW){ ZVIEW.dispose(); ZVIEW = null; } if (VIEW){ VIEW.dispose(); VIEW = null; } THUMBS.forEach(v => v.dispose()); THUMBS = []; }
class BlockView {
  constructor(el, opts = {}){
    this.el = el; this.opts = opts; this.flats = {}; this.mode = "3d"; this.storey = 4;
    const G = D.geom, FTF = G.ftf, PL = G.plinth, RH = 2.85;
    const r = this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    r.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    el.appendChild(r.domElement); r.clippingPlanes = []; this.cut = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
    const scene = this.scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xcfe0ff, 0x0a0e14, 0.85));
    const sun = new THREE.DirectionalLight(0xffffff, 0.75); sun.position.set(-20, 40, 30); scene.add(sun);
    const xs = Object.values(G.outline).flat().map(p => p[0]), ys = Object.values(G.outline).flat().map(p => p[1]);
    this.cx = (Math.min(...xs) + Math.max(...xs)) / 2; this.cz = -(Math.min(...ys) + Math.max(...ys)) / 2;
    this.top = PL + G.storeys * FTF;
    const edgeMat = new THREE.LineBasicMaterial({ color: 0x0a0e14, transparent: true, opacity: .55 });
    const box = (x0, y0, x1, y1, z0, z1, mat, edges = true) => {
      const g = new THREE.BoxGeometry(x1 - x0, z1 - z0, y1 - y0), m = new THREE.Mesh(g, mat);
      m.position.set((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2);
      if (edges){ m.add(new THREE.LineSegments(new THREE.EdgesGeometry(g), edgeMat)); }
      return m;
    };
    const slabMat = new THREE.MeshLambertMaterial({ color: 0x3a4658, side: THREE.DoubleSide }), coreMat = new THREE.MeshLambertMaterial({ color: 0x1c2430 });
    const railMat = new THREE.MeshLambertMaterial({ color: 0x94a3b8, transparent: true, opacity: .18 });
    // ground and plinth
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(120, 80), new THREE.MeshLambertMaterial({ color: 0x0d1219 }));
    ground.rotation.x = -Math.PI / 2; ground.position.set(this.cx, -0.01, this.cz); scene.add(ground);
    scene.add(box(Math.min(...xs) - .3, Math.min(...ys) - 1.5, Math.max(...xs) + .3, Math.max(...ys) + .3, 0, PL, slabMat, false));
    G.cores.forEach(([x0, y0, x1, y1]) => scene.add(box(x0, y0 + 1.2, x1, y1, PL, this.top + .9, coreMat)));
    for (const u of Object.keys(G.units)){
      const U = G.units[u], ol = G.outline[u];
      for (let s = 1; s <= G.storeys; s++){
        const z0 = PL + (s - 1) * FTF, grp = new THREE.Group(), k = `${u}|${s}`, mats = [], rms = [];
        grp.userData.storey = s;
        // floor slab under the flat, from its outline
        const shape = new THREE.Shape(ol.map(([x, y]) => new THREE.Vector2(x, y)));
        const sg = new THREE.ExtrudeGeometry(shape, { depth: 0.15, bevelEnabled: false });
        const slab = new THREE.Mesh(sg, slabMat); slab.rotation.x = -Math.PI / 2; slab.position.y = z0; grp.add(slab);
        for (const [room, rects] of Object.entries(U.rooms)) rects.forEach(([x0, y0, x1, y1]) => {
          const mat = new THREE.MeshLambertMaterial({ color: 0x888888, transparent: true, opacity: room === "toilet" || room === "store" ? .82 : .95, side: THREE.DoubleSide });
          const m = box(x0, y0, x1, y1, z0 + .15, z0 + .15 + RH, mat); m.userData.flat = k; m.userData.room = room; mats.push(mat); rms.push(room); grp.add(m);
        });
        U.balconies.forEach(([x0, y0, x1, y1]) => { grp.add(box(x0, y0, x1, y1, z0, z0 + .12, slabMat, false)); grp.add(box(x0, y0, x1, y1, z0 + .12, z0 + 1.05, railMat, false)); });
        if (s === G.storeys){ const roof = new THREE.Mesh(sg, slabMat); roof.rotation.x = -Math.PI / 2; roof.position.y = z0 + .15 + RH; roof.userData.roof = true; grp.add(roof); this.roofs = (this.roofs || []).concat(roof); }
        scene.add(grp); this.flats[k] = { grp, mats, rms, edges: grp.children.filter(c => c.userData.flat).map(c => c.children[0]) };
      }
    }
    this.persp = new THREE.PerspectiveCamera(32, 1, .5, 400);
    this.ortho = new THREE.OrthographicCamera(-20, 20, 10, -10, .5, 200);
    this.cam = this.persp; this.home();
    if (opts.interactive){
      this.ctl = new THREE.OrbitControls(this.persp, r.domElement);
      this.ctl.target.set(this.cx, this.top * .45, this.cz); this.ctl.enableDamping = true; this.ctl.maxPolarAngle = Math.PI * .49;
      this.ctl.minDistance = 12; this.ctl.maxDistance = 120;
      let down = null;
      r.domElement.addEventListener("pointerdown", e => down = [e.clientX, e.clientY]);
      r.domElement.addEventListener("pointerup", e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 5) this.pick(e); down = null; });
    }
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(el); this.resize();
    const loop = () => { this.raf = requestAnimationFrame(loop); if (this.ctl) this.ctl.update(); r.render(scene, this.cam); };
    loop();
  }
  home(){
    this.persp.position.set(this.cx - 17, this.top + 13, this.cz + 36);
    this.persp.lookAt(this.cx, this.top * .45, this.cz);
    if (this.ctl){ this.ctl.target.set(this.cx, this.top * .45, this.cz); this.ctl.update(); }
  }
  resize(){
    const w = this.el.clientWidth || 300, h = this.el.clientHeight || 200;
    this.renderer.setSize(w, h, false); this.persp.aspect = w / h; this.persp.updateProjectionMatrix();
    this.aspect = w / h; this.fitOrtho();
  }
  fitOrtho(){
    const a = this.aspect || 2, o = this.ortho;
    // section: the whole height with room for the tools above and the legend below (40 % margin)
    if (this.mode === "section"){ const hv = Math.max(8.5, (this.top || 17) * .5 * 1.4), hw = 9; Object.assign(o, a * hv > hw ? { left: -hv * a, right: hv * a, top: hv, bottom: -hv } : { left: -hw, right: hw, top: hw / a, bottom: -hw / a }); }
    else { const half = 17; Object.assign(o, a > 2.2 ? { left: -half * .9 * a / 2.2 * 1.05, right: half * .9 * a / 2.2 * 1.05, top: half * .45, bottom: -half * .45 } : { left: -half, right: half, top: half / a, bottom: -half / a }); }
    o.updateProjectionMatrix();
  }
  // 3d: orbit · plan: from above, storeys over `storey` hidden · section: cut across the block through the flat's living room
  setMode(mode, storey, flat){
    this.mode = mode; this.storey = storey;
    for (const f of Object.values(this.flats)) f.grp.visible = mode !== "plan" || f.grp.userData.storey <= storey;
    (this.roofs || []).forEach(m => m.visible = mode !== "plan");
    this.renderer.clippingPlanes = [];
    if (mode === "plan"){
      this.cam = this.ortho; const y = D.geom.plinth + storey * D.geom.ftf + 20;
      this.ortho.position.set(this.cx, y, this.cz - .01); this.ortho.up.set(0, 0, -1); this.ortho.lookAt(this.cx, 0, this.cz);
      if (this.ctl) this.ctl.enabled = false;
    } else if (mode === "section"){
      const lv = D.geom.units[(flat || "U3|4").split("|")[0]].rooms.living[0], x = (lv[0] + lv[2]) / 2;
      this.cut.constant = x; this.renderer.clippingPlanes = [this.cut];   // keeps everything with plan x below the cut
      this.cam = this.ortho; this.ortho.up.set(0, 1, 0);
      this.ortho.position.set(x + 40, this.top * .5, this.cz); this.ortho.lookAt(x, this.top * .5, this.cz);
      if (this.ctl) this.ctl.enabled = false;
    } else { this.cam = this.persp; if (this.ctl) this.ctl.enabled = true; }
    this.fitOrtho();
  }
  paint(colourOf, selected){
    for (const [k, f] of Object.entries(this.flats)){
      const cv = colourOf(k), on = k === selected, c = typeof cv === "string" ? new THREE.Color(cv) : null;
      f.mats.forEach((m, i) => { m.color.copy(c || new THREE.Color(cv[f.rms[i]] || "#2a3445")); m.emissive && m.emissive.set(on ? 0x3a1208 : 0x000000); });
      f.edges.forEach(e => { e.material = on ? BlockView.selMat : BlockView.edgeMat; });
    }
  }
  pick(e){
    const b = this.renderer.domElement.getBoundingClientRect(), ray = new THREE.Raycaster();
    ray.setFromCamera({ x: (e.clientX - b.left) / b.width * 2 - 1, y: -(e.clientY - b.top) / b.height * 2 + 1 }, this.cam);
    const hit = ray.intersectObjects(Object.values(this.flats).filter(f => f.grp.visible).map(f => f.grp), true).find(h => h.object.userData.flat);
    if (hit && this.opts.onPick) this.opts.onPick(hit.object.userData.flat);
  }
  dispose(){ cancelAnimationFrame(this.raf); this.ro.disconnect(); this.renderer.dispose(); this.renderer.forceContextLoss && this.renderer.forceContextLoss(); this.renderer.domElement.remove(); }
}
BlockView.edgeMat = new THREE.LineBasicMaterial({ color: 0x0a0e14, transparent: true, opacity: .55 });
BlockView.selMat = new THREE.LineBasicMaterial({ color: 0xef6a4d });

// ---------------- front elevation from the real plan ----------------
// Looking at the block from the front (plan y = 0 side, where the verandahs are). Each flat is its front
// width (living + kitchen), one storey high, coloured by safe hours; windows from the rooms on the front.
function elevationSvg(k, opts = {}){
  const G = D.geom, FTF = G.ftf, PL = G.plinth, N = G.storeys, sc = 10, f = flats(k);
  const xs = Object.values(G.outline).flat().map(p => p[0]), X0 = Math.min(...xs), X1 = Math.max(...xs);
  const top = PL + N * FTF, H = (top + 1.4) * sc, W = (X1 - X0) * sc, LM = 26, BM = 22;
  const X = x => LM + (x - X0) * sc, Y = z => H - z * sc;
  let s = `<rect x="${X(X0) - 4}" y="${Y(PL)}" width="${W + 8}" height="${PL * sc}" fill="#283242"/>`;
  // stair cores: full height and a little over the roof, slit windows on each landing
  G.cores.forEach(([x0, , x1]) => {
    s += `<rect x="${X(x0)}" y="${Y(top + .9)}" width="${(x1 - x0) * sc}" height="${(top + .9 - PL) * sc}" fill="#151b24" stroke="#0a0e14" stroke-width="1"/>`;
    for (let i = 0; i < N; i++) s += `<rect x="${X((x0 + x1) / 2) - 3}" y="${Y(PL + i * FTF + 2.4)}" width="6" height="${1.2 * sc}" fill="#0a0e14"/>`;
  });
  for (const u of Object.keys(G.units)){
    const U = G.units[u], front = Object.values(U.rooms).flat().filter(r => r[1] < .5);
    const fx0 = Math.min(...G.outline[u].filter(p => p[1] === 0).map(p => p[0])), fx1 = Math.max(...G.outline[u].filter(p => p[1] === 0).map(p => p[0]));
    for (let st = 1; st <= N; st++){
      const z0 = PL + (st - 1) * FTF, fk = `${u}|${st}`, v = f[fk][0], t = safeT(v), on = opts.pick && S.flat === fk;
      const ink = t > .55 ? "#fff" : "#1a1206";
      s += `<g ${opts.pick ? `class="pick" data-flat="${fk}" tabindex="0" role="button" aria-label="${flatName(fk)}, ${v} safe hours"` : ""} style="${opts.pick ? "cursor:pointer" : ""}">`;
      s += `<rect x="${X(fx0)}" y="${Y(z0 + FTF)}" width="${(fx1 - fx0) * sc}" height="${FTF * sc}" fill="${ramp(t)}" stroke="${on ? "#ef6a4d" : "#0a0e14"}" stroke-width="${on ? 2.4 : 1}"><title>${flatName(fk)}: ${v} h safe</title></rect>`;
      front.forEach(([x0, , x1]) => { const w = (x1 - x0) * .55, c = (x0 + x1) / 2;
        s += `<rect x="${X(c - w / 2)}" y="${Y(z0 + .15 + 2.1)}" width="${w * sc}" height="${1.2 * sc}" fill="#0a0e14" opacity=".55"/>`; });
      // verandah: slab edge and rail across its width
      U.balconies.filter(b => b[1] < 0).forEach(([x0, , x1]) => {
        s += `<rect x="${X(x0)}" y="${Y(z0 + .12)}" width="${(x1 - x0) * sc}" height="1.6" fill="#3a4658"/>`;
        s += `<rect x="${X(x0)}" y="${Y(z0 + 1.05)}" width="${(x1 - x0) * sc}" height="${.93 * sc}" fill="#94a3b8" opacity=".16" stroke="#94a3b8" stroke-opacity=".35" stroke-width=".6"/>`; });
      if (!opts.small || opts.labels) s += `<text x="${X(fx0) + 4}" y="${Y(z0 + FTF) + 11}" font-family="Inter" font-weight="800" font-size="10.5" fill="${ink}">${v}</text>`;
      s += `</g>`;
    }
    s += `<text x="${X((fx0 + fx1) / 2)}" y="${H + 14}" text-anchor="middle" font-family="JetBrains Mono" font-size="9.5" fill="#8592a8">${u}</text>`;
  }
  s += `<rect x="${X(X0)}" y="${Y(top + .15)}" width="${W}" height="${.15 * sc}" fill="#3a4658"/>`;   // roof slab edge
  for (let st = 1; st <= N; st++) s += `<text x="${LM - 8}" y="${Y(PL + (st - .5) * FTF) + 3}" text-anchor="end" font-family="JetBrains Mono" font-size="9.5" fill="#8592a8">${st}</text>`;
  s += `<line x1="${LM - 6}" y1="${H}" x2="${LM + W + 6}" y2="${H}" stroke="#64748b"/>`;
  return `<svg viewBox="0 0 ${LM + W + 10} ${H + BM}" role="img" aria-label="Front elevation, 24 flats coloured by safe hours" style="width:100%;height:auto;display:block">${s}</svg>`;
}

// ---------------- charts ----------------
// Line charts through the shared kit (viz.js): same look, legend rules and hover as the main tool.
// series [{v, c, label, short, dash (context series), w (> 2: emphasised, < 1.5: dimmed)}]
// o: w, h, lo, hi, dp, unit, digits, bands [[from, to)], limit, limitLabel, playhead, phId, noDates, xLabel
let TL = null;                         // the timeline chart's x scale (tick() moves its playhead)
function lines(series, o = {}){
  const n = series[0].v.length, days = Math.ceil(n / 24);
  const dated = S.week === "heatwave" && !o.noDates;
  const m = Viz.lineMarkup({
    w: o.w || 1000, h: o.h || 150, lo: o.lo, hi: o.hi, yDigits: o.dp, fit: !o.phId, unit: o.unit ?? "", digits: o.digits ?? 1,
    series: series.map((x, i) => ({ label: x.label || `series ${i + 1}`, short: x.short, values: x.v, color: x.c, context: !!x.dash, dim: x.w !== undefined && x.w < 1.5 })),
    refs: o.limit ? [{ value: o.limit, label: o.limitLabel, inPlot: true }] : [],
    bands: (o.bands || []).map(([p, q]) => [p, q - 1]),
    xTicks: o.xTicks || (n >= 48 ? Array.from({ length: days }, (_, d) => ({ at: d * 24 + 12, center: true, label: dated ? `${d + 1} May` : `day ${d + 1}` })) : []),
    xGrid: Array.from({ length: Math.max(0, days - 1) }, (_, d) => (d + 1) * 24),
    xLabel: o.xLabel || (i => n === 168 ? clock(i) : `hour ${i}`), legend: false, endLabels: false, cursor: o.playhead,
  });
  const g = o.phId ? m.g.replace('class="v-play"', `class="v-play" id="${o.phId}"`) : m.g;
  return { svg: g, attrs: m.attrs, X: m.X, W: m.W, H: m.H, L: m.L, R: m.R };
}
// [colour, label, context?] -> the kit's legend
function legendHtml(items){ return Viz.legend(items.map(([c, t, dash]) => ({ label: t, color: c, kind: c === "var(--viz-band)" ? "band" : c === "var(--viz-critical)" ? "ref" : "line" }))); }
function bars24(k){
  const f = flats(k), ks = Object.keys(f).sort((a, b) => f[a][0] - f[b][0]);
  const m = Viz.barsMarkup({ w: 480, h: 150, hi: 168, unit: "h", valueName: "safe hours", aria: "Safe hours per flat",
    caption: "24 flats, fewest safe hours to most",
    items: ks.map(x => ({ label: flatName(x), value: f[x][0], color: ramp(safeT(f[x][0])), ring: x === S.flat })) });
  return m.svg;
}
function gauge(v, max, limit){
  const a0 = Math.PI * .8, a1 = Math.PI * 2.2, cx = 100, cy = 92, r = 74, A = t => a0 + (a1 - a0) * t;
  const arc = (t0, t1, c, w) => { const p = t => [cx + r * Math.cos(A(t)), cy + r * Math.sin(A(t))]; const [x0, y0] = p(t0), [x1, y1] = p(t1); return `<path d="M${x0},${y0} A${r},${r} 0 ${(t1 - t0) * (a1 - a0) > Math.PI ? 1 : 0} 1 ${x1},${y1}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`; };
  const t = Math.min(v / max, 1), lt = limit / max;
  const [lx, ly] = [cx + (r + 12) * Math.cos(A(lt)), cy + (r + 12) * Math.sin(A(lt))];
  return `<svg class="gauge" viewBox="0 0 200 170" role="img" aria-label="Transformer hot spot">${arc(0, 1, "#1e2734", 12)}${arc(0, t, t > .9 * lt ? "#fc4e2a" : "#feb24c", 12)}<line x1="${cx + (r - 10) * Math.cos(A(lt))}" y1="${cy + (r - 10) * Math.sin(A(lt))}" x2="${lx}" y2="${ly}" stroke="#f87171" stroke-width="2"/><text x="${cx}" y="${cy + 8}" text-anchor="middle" font-family="Inter" font-weight="800" font-size="34" fill="#e8edf4">${v}</text><text x="${cx}" y="${cy + 28}" text-anchor="middle" font-family="JetBrains Mono" font-size="11" fill="#94a3b8">°C hot spot · fails at ${limit}</text></svg>`;
}

// ---------------- design edits: the changes OASIS ranks (/api/options choices) ----------------
let DESIGN = {};
const DESIGN_KEYS = ["wall", "roof", "roof_solar_absorptance", "shading_depth_m", "night_vent"];
function buildDesign(opt){
  DESIGN = {};
  for (const c of opt.choices.filter(c => DESIGN_KEYS.includes(c.key))){
    const values = c.options.map(o => o.value), base = values.findIndex(v => v === opt.baseline[c.key]);
    DESIGN[c.key] = { title: c.title, key: c.key, values, labels: c.options.map(o => o.label), base: Math.max(0, base) };
  }
}
const designPick = n => S.design[n] ?? DESIGN[n].base;
const designChanged = n => designPick(n) !== DESIGN[n].base;
const designNote = () => Object.keys(DESIGN).filter(designChanged).map(n => `${DESIGN[n].title.toLowerCase()}: ${DESIGN[n].labels[designPick(n)]}`).join(", ");
// a design change that has not been run for this flat yet
const designDirty = () => Object.keys(DESIGN).some(designChanged) && !hourly();
// ---------------- header ----------------
function renderHeader(){
  const st = S.running ? `<span class="pill run">Simulating ${flatName(S.flat)}…</span>` : S.draft || designDirty() ? `<span class="pill stale">${designDirty() ? "Design changed" : "Settings changed"}</span>` : (hourly() ? `<span class="pill ok">● ${flatName(S.flat)} run room by room</span>` : `<span class="pill ok">● Block results</span>`);
  $("hdr").innerHTML = `<span class="logo">OASIS<small>2.0</small></span>
    <button class="proj" data-act="proj" aria-expanded="${S.projMenu}">Sengulam Colony block ▾</button>
    ${S.projMenu ? `<div class="projmenu" role="menu"><div class="sec" style="padding:4px 10px 6px">Projects</div>
      <button role="menuitem" data-act="proj"><b>Sengulam Colony block</b><small>Kannagi Nagar · G+3, 24 flats · open</small></button>
      <button role="menuitem" data-act="newproj"><b>+ New project</b><small>Pick a place on the map, then load a block</small></button></div>` : ""}
    <nav class="views" role="tablist">${[["map", "Map"], ["climate", "Climate"], ["model", "Model"], ["results", "Results"], ["compare", "Compare"], ["validation", "Validation"]].map(([v, l]) => `<button role="tab" class="${S.view === v ? "on" : ""}" data-view="${v}">${l}</button>`).join("")}</nav>
    <span class="spacer"></span><span class="case-chip">${esc(caseName(key()))}</span>${st}
    <button class="btn primary" data-act="simulate" ${S.running ? "disabled" : ""} title="Runs ${flatName(S.flat)} room by room in EnergyPlus, then JOS-3">▶ Simulate ${S.flat.split("|")[0]}·${S.flat.split("|")[1]}</button>`;
}

// ---------------- model view ----------------
function renderTree(){
  const f = flats(key());
  let s = `<div class="sec">Model</div>
    <button class="node" data-view="map"><span class="car">▸</span>Site · Kannagi Nagar area</button><button class="node" data-view="climate"><span class="car">▸</span>Climate · Chennai</button>
    <button class="node"><span class="car">▾</span>Sengulam Colony block <span class="v">G+3</span></button>`;
  [4, 3, 2, 1].forEach(st => {
    s += `<button class="node l1" data-open="${st}"><span class="car">${S.open[st] ? "▾" : "▸"}</span>${st === 4 ? "Storey 4 · top" : st === 1 ? "Storey 1 · ground" : "Storey " + st}</button>`;
    if (S.open[st]) UNITS.forEach(u => { const k = `${u}|${st}`, v = f[k][0];
      s += `<button class="node l2 ${S.flat === k ? "on" : ""}" data-flat="${k}"><span class="sw" style="background:${ramp(safeT(v))}"></span>${u}<span class="v">${v} h</span></button>`; });
  });
  s += `<button class="node l1" data-dock="people"><span class="car">▸</span>Households · 24</button>
    <button class="node l1" data-dock="grid"><span class="car">▸</span>Colony transformer</button>
    <div class="sec" style="margin-top:8px">Runs</div>`;
  SAVED.forEach(k => s += `<button class="node ${key() === k && !S.draft ? "on" : ""}" data-load="${k}"><span class="sw" style="background:${ramp(safeT(stats(k).mean))}"></span>${esc(caseName(k))}<span class="v">${stats(k).mean.toFixed(0)}</span></button>`);
  $("tree").innerHTML = s;
}
function renderViewport(){
  const m = S.vmode, field = m === "unit" && S.colourBy === "field", byHour = S.colourBy !== "safe", [u, st] = S.flat.split("|");
  const hint = m === "unit" ? "the flat's rooms · click a room" : m === "plan" ? "storeys above hidden · click a flat" : m === "section" ? `cut through ${u}'s living room · front ←→ rear` : "drag to orbit · click a flat";
  $("vpover").innerHTML = `
    <div class="vp-tools"><div class="seg" role="group" aria-label="View">
      <button class="${m === "3d" ? "on" : ""}" data-vmode="3d">3D</button><button class="${m === "plan" ? "on" : ""}" data-vmode="plan">Plan · storey ${st}</button><button class="${m === "section" ? "on" : ""}" data-vmode="section">Section · ${u}</button><button class="${m === "unit" ? "on" : ""}" data-vmode="unit">Unit · ${u}·${st}</button></div>
      <div class="seg" role="group" aria-label="Colour by"><button class="${!byHour ? "on" : ""}" data-colour="safe">Safe hours</button><button class="${S.colourBy === "hour" || (S.colourBy === "field" && m !== "unit") ? "on" : ""}" data-colour="hour">Felt heat at this hour</button>${m === "unit" ? `<button class="${field ? "on" : ""}" data-colour="field" title="Value at every 0.2 m of the plan, as in the deck">Field map</button>` : ""}</div>
      ${field ? `<div class="seg" role="group" aria-label="Field shown">${FIELD_KINDS.map(([k, l]) => `<button class="${k === (S.fieldKind || "felt") ? "on" : ""}" data-field="${k}">${l}</button>`).join("")}</div>` : ""}</div>
    <div class="vp-tools r"><button class="ib" data-act="resetcam" aria-label="Reset view" title="Reset view">⟲</button><button class="ib" data-act="fullscreen" aria-label="Full screen" title="Full screen">⤢</button></div>
    ${m === "section" ? `<div class="vp-sec"><span>Front · verandah</span><span>Rear · balcony</span></div>` : ""}
    <div class="vp-legend"${field ? " hidden" : ""}><span>${byHour ? "27 °C" : "168 h safe"}</span><span class="ramp"></span><span>${byHour ? "52 °C felt" : "60 h safe"}</span><span>· ${byHour && !hourly() ? "hourly after ▶ Simulate" : hint}</span></div>
    ${m === "unit" ? `<div class="vp-unit${field ? " field" : ""}" id="vpunit">${field ? unitFieldHtml() : unitPlanSvg()}</div>` : ""}
    <div class="vp-clock" id="vpclock">${clock(S.hour)}</div>
    ${S.draft || S.running || designDirty() ? `<div class="stale-veil"><div>${S.running ? `<b>Simulating ${flatName(S.flat)}</b><p class="note" style="margin:6px 0 0">EnergyPlus room by room with the calibrated airflow model, then JOS-3 for the household. About 30 s.</p>` : `<b>${designDirty() ? "Design changed" : esc(caseName(S.draft))}</b><p class="note" style="margin:6px 0 10px">${designDirty() ? esc(designNote()) + ". " : "Settings changed. "}${designDirty() ? "The block shows the design as drawn. " : ""}Run this flat to see it.</p><button class="btn primary" data-act="simulate">▶ Simulate</button>`}</div></div>` : ""}`;
  if ($("vpc")) $("vpc").style.visibility = m === "unit" ? "hidden" : "visible";
  if (VIEW){ VIEW.setMode(m === "unit" ? "3d" : m, +st, S.flat); VIEW.paint(flatColour(key(), byHour), S.flat); }
  if (field) loadUnitField();
}
function flatColour(k, byHour){
  return fk => {
    const r = hourly(k, fk);
    if (byHour) return r ? Object.fromEntries(Object.entries(r.rooms).map(([n, x]) => [n, ramp(hiT(x.hi[S.hour]))])) : "#2a3445";
    if (r) return Object.fromEntries(Object.entries(r.rooms).map(([n, x]) => [n, ramp(safeT(x.safe))]));
    return ramp(safeT(flats(k)[fk][0]));
  };
}

function timelineHtml(){
  const r = hourly();
  if (!r) return runPrompt();
  const bands = []; r.cut.forEach((c, i) => { if (c && !r.cut[i - 1]) bands.push([i, i + 1]); });
  const c = lines([{ v: r.out, c: "var(--viz-context)", dash: true, label: "Outdoor air" }, { v: r.hi, c: Viz.slot(2), label: "Felt heat indoors" }], { lo: 24, hi: 56, h: 150, w: 1500, unit: "°C", noDates: S.week === "normal", limit: 41, limitLabel: "41 °C safe limit", bands, playhead: S.hour, phId: "ph" });
  TL = c;
  let ticks = ""; r.danger.forEach((d, i) => { if (d) ticks += `<rect x="${c.X(i) - 1.6}" y="0" width="3.2" height="10" rx="1" fill="var(--viz-critical)"/>`; });
  let fans = ""; r.cut.forEach((x, i) => fans += `<rect x="${c.X(i) - 2.9}" y="0" width="5.6" height="8" fill="${x ? "var(--viz-critical)" : "var(--viz-grid)"}"/>`);
  return `<div class="transport">
      <button class="ib" data-step="-24" aria-label="Back one day">⏮</button><button class="ib" data-act="play" aria-label="${S.playing ? "Pause" : "Play"}">${S.playing ? "❚❚" : "▶"}</button><button class="ib" data-step="24" aria-label="Forward one day">⏭</button>
      <span class="readout" id="tlread">${clock(S.hour)} <span>·</span> indoor ${r.hi[S.hour]} °C <span>·</span> outdoor air ${r.out[S.hour]} °C <span>·</span> fans ${r.cut[S.hour] ? "off" : "on"}</span>
      <span class="spacer"></span>${legendHtml([[Viz.slot(2), `Felt heat indoors, room in use, ${flatName(S.flat)}`], ["var(--viz-context)", "Outdoor air"], ["var(--viz-critical)", "41 °C safe limit"], ["var(--viz-band)", "Power cut (fans off)"]])}</div>
    <div class="tlwrap"><svg class="tl" id="tl" ${c.attrs} viewBox="0 0 ${c.W} ${c.H + 34}" role="img" aria-label="Week timeline">${c.svg}
      <g transform="translate(0,${c.H + 4})"><text x="${c.L - 6}" y="9" text-anchor="end">unsafe</text>${ticks}</g>
      <g transform="translate(0,${c.H + 20})"><text x="${c.L - 6}" y="8" text-anchor="end">fans</text>${fans}</g></svg></div>`;
}
function dockBody(){
  const k = key(), st = stats(k), ck = D.checks;
  if (S.dock === "timeline") return timelineHtml();
  if (S.dock === "rooms") return roomsDock();
  if (S.dock === "results") return `<div class="grid"><div class="s7">${bars24(k)}</div><div class="s5"><table><tr><th>Run</th><th>Block mean</th><th>Range</th></tr>${SAVED.map(x => { const s = stats(x); return `<tr class="${x === k ? "on" : ""}"><td>${esc(caseName(x))}</td><td class="n">${s.mean.toFixed(1)} h</td><td class="n">${s.min}–${s.max}</td></tr>`; }).join("")}</table></div></div>`;
  if (S.dock === "people"){
    const r = hourly();
    if (!r) return runPrompt("JOS-3 runs with each flat: a household of four, each body hour by hour.");
    const ppl = r.people.filter(p => p.modelled), cols = ppl.map((p, i) => Viz.slot(i + 1));
    const c = lines(ppl.map((p, i) => ({ v: p.t_core, c: cols[i], label: p.name })), { lo: 36.6, hi: 38.3, dp: 1, digits: 2, unit: "°C", h: 120, limit: 38, limitLabel: "38.0 °C core limit", playhead: S.hour });
    return `<div class="grid"><div class="s7">${legendHtml(ppl.map((p, i) => [cols[i], p.name]))}<div class="tlwrap"><svg class="tl" ${c.attrs} viewBox="0 0 ${c.W} ${c.H}" role="img" aria-label="Core temperature">${c.svg}</svg></div></div>
      <div class="s5"><table><tr><th>Person</th><th>Unsafe h</th><th>Peak core</th><th>Sweat</th></tr>${r.people.map(p => p.modelled ? `<tr><td>${esc(p.name)} · ${p.age}</td><td class="n">${p.summary.danger_hours}</td><td class="n">${p.summary.max_core_temp_c} °C</td><td class="n">${p.summary.total_sweat_liters ?? "–"}${p.summary.total_sweat_liters != null ? " L" : ""}</td></tr>` : `<tr><td>${esc(p.name)} · ${p.age}</td><td colspan="3" class="note">Not modelled: JOS-3 is an adult model</td></tr>`).join("")}</table>
      <p class="note">Unsafe when the core reaches 38.0 °C (ISO 7933). Hours at home only.</p></div></div>`;
  }
  if (S.dock === "grid"){
    const L = D.loop.slice(1), hw = { ac4: D.demand.hw, ac15: D.demand.hw_ac15, ac50: D.demand.hw_ac50 }[S.share];
    const c = lines([{ v: D.demand.normal, c: "var(--viz-context)", dash: true, label: "Typical week, AC in 4 %" }, { v: hw, c: Viz.slot(2), label: `Heatwave, AC in ${S.share.slice(2)} %` }], { h: 120, lo: 0, noDates: true, unit: "kW", digits: 1 });
    return `<div class="grid"><div class="s7">${legendHtml([["var(--viz-context)", "Typical week, AC in 4 %"], [Viz.slot(2), `Heatwave, AC in ${S.share.slice(2)} %`]])}<div class="tlwrap"><svg class="tl" ${c.attrs} viewBox="0 0 ${c.W} ${c.H}" role="img" aria-label="Block electricity">${c.svg}</svg></div><span class="note">kW drawn by the 24 flats</span></div>
      <div class="s5"><table><tr><th>AC in</th><th>Street</th><th>kW/flat</th><th>Load</th><th>Hot spot</th><th>Cut</th></tr>${L.map(x => `<tr class="${Math.round(x.ac_share * 100) == S.share.slice(2) ? "on" : ""}"><td class="n">${Math.round(x.ac_share * 100)} %</td><td class="n">+${x.street_night_c}</td><td class="n">${x.peak_kw_per_flat.toFixed(2)}</td><td class="n">${Math.round(x.max_loading * 100)} %</td><td class="n">${x.max_hot_spot_c}</td><td class="n">${x.outage_hours} h</td></tr>`).join("")}</table>
      <p class="note">Heatwave week. The transformer fails above a 140 °C hot spot (IEC 60076-7); its rating is assumed until TNPDCL data arrives.</p></div></div>`;
  }
  if (S.dock === "checks"){
    const row = (l, m, t, src, ok) => `<tr><td>${l}</td><td class="n">${m}</td><td class="n">${t}</td><td>${src}</td><td class="${ok === undefined ? "" : ok ? "ok-t" : "bad-t"}">${ok === undefined ? "–" : ok ? "✓" : "✗"}</td></tr>`;
    return `<table><tr><th>Check</th><th>Model</th><th>Target</th><th>Source</th><th></th></tr>
      ${row("Flat without AC, kWh a month", ck.flat_kwh_month_model, ck.flat_kwh_month_reported, "Reported", true)}
      ${row("AC draw while running", ck.ac.mean_draw_running_kw + " kW", ck.ac.measured_draw_kw + " kW", "Measured", false)}
      ${row("AC hours a night, typical May", ck.ac_typical_week_hours, "6.2", "Measured (fitted)", true)}
      ${row("Peak per °C of night minimum, AC 4 %", ck.demand.peak_per_c_tmin_pct + " %", ck.demand.reported_tn_pct_per_c + " %", "Measured, Tamil Nadu", undefined)}
      ${row("Indoor air, 12 monitored homes (Dhaka), hourly RMSE", (OPTIONS.calibration ? OPTIONS.calibration.check_rmse_c : "–") + " °C", "–", "Measured loggers", undefined)}</table>
      <p class="note">Model against measured homes, hour by hour: <button class="btn" data-view="validation">Open Validation</button></p>`;
  }
}
function renderDock(){
  $("dock").innerHTML = `<div class="dtabs" role="tablist">${[["timeline", "Timeline"], ["rooms", "Rooms"], ["people", "People"], ["results", "Block"], ["grid", "Grid"], ["checks", "Checks"]].map(([a, b]) => `<button role="tab" class="${S.dock === a ? "on" : ""}" data-dock="${a}">${b}</button>`).join("")}</div><div class="dbody" id="dbody">${dockBody()}</div>`;
  const tl = $("tl");
  if (tl && S.dock === "timeline"){
    const seek = e => { const b = tl.getBoundingClientRect(), vb = tl.viewBox.baseVal, x = (e.clientX - b.left) / b.width * vb.width;
      S.hour = Math.max(0, Math.min(167, Math.floor((x - TL.L) / (vb.width - TL.L - TL.R) * 168))); tick(); };
    tl.onpointerdown = e => { tl.setPointerCapture(e.pointerId); seek(e); tl.onpointermove = seek; };
    tl.onpointerup = () => tl.onpointermove = null;
  }
}
function renderInspector(){
  const k = key(), f = flats(k)[S.flat], st = stats(k), [u, s] = S.flat.split("|"), r = hourly();
  const pos = (D.units.find(x => x.id === u) || {}).position || "";
  const area = (D.units.find(x => x.id === u) || {}).floor_area_m2;
  let body = "";
  if (S.insp === "flat"){
    body = `<div class="box"><h3>Block run · ${esc(caseName(k))}</h3><div class="big">${f[0]}<small>of 168 h safe</small></div>
        <div class="row" style="margin-top:8px"><span>Within the model's error</span><b>${f[3]}–${f[4]} h</b></div>
        <div class="row" style="margin-top:8px"><span>Peak felt heat</span><b>${f[1]} °C</b></div><div class="row"><span>Heat dose</span><b>${f[2].toLocaleString()} °C·h</b></div><div class="row"><span>Block mean · worst flat</span><b>${st.mean.toFixed(0)} h · ${flatName(st.worst)}</b></div></div>
      ${unitBox(r)}
      <div class="box"><h3 id="nowh">At ${clock(S.hour)}</h3>${r ? `<div class="now" id="nowbox">${nowBox(r)}</div>` : `<p class="note">Hour by hour after ▶ Simulate.</p>`}</div>
      <div class="box"><h3>Flat</h3>
        ${[["Rooms", `${Object.keys(D.geom.units[u].rooms).length} · ${area} m²`], ["Storey", `${s} of 4 · ${STNAME(+s)}`], ["Position", pos], ["Fan", "ceiling, off in a cut"], ["People", "4"]].map(([a, b]) => `<div class="row"><span>${a}</span><b>${b}</b></div>`).join("")}</div>
      <div class="box"><h3>Design</h3>${Object.entries(DESIGN).map(([n, d]) => {
        const i = designPick(n), roofless = (n === "roof" || n === "roof_solar_absorptance") && +s !== D.geom.storeys;
        return `<div class="row"><span>${esc(d.title)}</span><b class="${designChanged(n) ? "chg" : ""}">${roofless ? "flat above · " : ""}${esc(d.labels[i])}<button class="edit" data-edit="${n}" aria-expanded="${S.editing === n}">${S.editing === n ? "done" : "edit"}</button></b></div>${S.editing === n ? `<div class="opts" role="group" aria-label="${esc(d.title)}">${d.labels.map((o, j) => `<button class="${i === j ? "on" : ""}" data-design="${n}:${j}">${esc(o)}</button>`).join("")}</div>` : ""}`; }).join("")}
        <p class="note" style="margin:6px 0 0">A change is run for this flat with ▶ Simulate. The 24-flat block results are for the design as drawn (python scripts/simulate/run_block.py).</p></div>`;
  } else {
    const d = S.draft ? S.draft.split("|") : [S.week, S.cut, S.backup], seg = (name, opts, cur) => `<div class="seg" role="group">${opts.map(([a, b]) => `<button class="${cur === a ? "on" : ""}" data-draft="${name}:${a}">${b}</button>`).join("")}</div>`;
    body = `<div class="box">
      <div class="field"><label>Weather</label>${seg("week", [["normal", "Typical May week"], ["heatwave", "Heatwave 2024"]], d[0])}</div>
      <div class="field"><label>Power cut</label>${seg("cut", [["none", "None"], ["evening", "20–21"], ["overload", "21–24"], ["grid", "When grid fails"]], d[1])}</div>
      <div class="field"><label>Backup in the flat</label>${seg("backup", [["none", "None"], ["inverter", "Inverter"], ["generator", "Generator"]], d[1] === "none" ? "none" : d[2])}</div>
      <div class="field"><label>Flats with a bedroom AC (street heat, grid)</label><div class="seg" role="group">${[["ac4", "4 % today"], ["ac15", "15 %"], ["ac50", "50 %"]].map(([a, b]) => `<button class="${S.share === a ? "on" : ""}" data-share="${a}">${b}</button>`).join("")}</div></div>
      <div class="field"><label>Outdoor air</label><div class="seg" role="group"><button class="${S.air === "airport" ? "on" : ""}" data-air="airport">Airport, measured</button><button class="${S.air === "street" ? "on" : ""}" data-air="street">+ street AC heat</button></div>
        ${S.air === "street" && D.street[S.share] ? `<p class="note" style="margin:6px 0 0">Urban Weather Generator, AC in ${S.share.slice(2)} % of flats: street air ${D.street[S.share].night_c.toFixed(2)} °C warmer at night, ${D.street[S.share].max_c.toFixed(2)} °C at most. Block results with this air for the heatwave${S.cut === "overload" ? " (not run with the 21–24 cut: airport air shown)" : ""}; a single flat runs with airport air.</p>` : ""}</div>
      <button class="btn primary" style="width:100%" data-act="simulate" ${S.running ? "disabled" : ""}>▶ Simulate ${S.draft ? esc(caseName(S.draft)) : "again"}</button>
      <p class="note">▶ Simulate runs the selected flat room by room (EnergyPlus 26.2, calibrated airflow network, about 30 s), then JOS-3 for its household. The 24-flat block comes from python scripts/simulate/run_block.py.</p></div>`;
  }
  $("insp").innerHTML = `<div class="ih"><h2>${flatName(S.flat)}</h2><p>Sengulam Colony block · ${pos}</p></div>
    <div class="itabs" role="tablist"><button role="tab" class="${S.insp === "flat" ? "on" : ""}" data-insp="flat">Flat</button><button role="tab" class="${S.insp === "run" ? "on" : ""}" data-insp="run">Run settings</button></div>${body}`;
}
function nowBox(r){
  const v = r.hi[S.hour], bad = r.danger[S.hour];
  return `<div><b>${v} °C</b><span>indoor felt, room in use</span></div><div><b>${r.out[S.hour]} °C</b><span>outdoor air</span></div><div><b>${r.cut[S.hour] ? "Off" : "On"}</b><span>fans</span></div><div><b><span class="status ${bad ? "unsafe" : "safe"}">${bad ? "Unsafe" : "Safe"}</span></b><span>this hour</span></div>`;
}
function renderModel(){
  disposeViews();
  $("main").innerHTML = `<div class="ws"><aside class="tree" id="tree" aria-label="Model tree"></aside><section class="vp" id="vp"><div class="vp-canvas" id="vpc"></div><div class="vp-over" id="vpover"></div></section><section class="dock" id="dock"></section><aside class="insp" id="insp" aria-label="Inspector"></aside></div>`;
  VIEW = new BlockView($("vpc"), { interactive: true, onPick: fk => { S.flat = fk; S.open[+fk.split("|")[1]] = true; renderTree(); renderViewport(); renderDock(); renderInspector(); } });
  renderTree(); renderViewport(); renderDock(); renderInspector();
}
// cheap per-hour update while playing or scrubbing
function tick(){
  const r = hourly();
  if ($("vpclock")) $("vpclock").textContent = clock(S.hour);
  if ($("vpunit") && S.colourBy === "hour") $("vpunit").innerHTML = unitPlanSvg();
  if ($("vpunit") && S.colourBy === "field"){ clearTimeout(FIELD_WAIT); FIELD_WAIT = setTimeout(loadUnitField, S.playing ? 1e9 : 350); }   // drawn once the hour settles
  if (VIEW) VIEW.paint(flatColour(key(), S.colourBy !== "safe"), S.flat);
  if (r && $("ph")){
    const x = TL ? TL.X(S.hour) : 0;
    $("ph").setAttribute("x1", x); $("ph").setAttribute("x2", x); $("ph").setAttribute("visibility", "visible");
    if ($("tlread")) $("tlread").innerHTML =`${clock(S.hour)} <span>·</span> indoor ${r.hi[S.hour]} °C <span>·</span> outdoor air ${r.out[S.hour]} °C <span>·</span> fans ${r.cut[S.hour] ? "off" : "on"}`;
  } else if (S.dock === "people" && $("dbody")) $("dbody").innerHTML = dockBody();
  if ($("nowbox") && r) $("nowbox").innerHTML = nowBox(r);
  if ($("nowh")) $("nowh").textContent = "At " + clock(S.hour);
}

// Results, Compare, Climate, Validation, Map and the unit level are in their own files
// ---------------- render + actions ----------------
function render(){
  renderHeader();
  if (S.view !== "model") disposeViews();
  ({ map: renderMap, climate: renderClimate, model: renderModel, results: renderResults, compare: renderCompare, validation: renderValidation })[S.view]();
  requestAnimationFrame(refitAll);          // charts at their panel's real width (views.js)
}
let toastT;
function toast(m){ const t = $("toast"); t.textContent = m; t.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => t.hidden = true, 2600); }
let playT = null;
function setPlaying(on){ S.playing = on; clearInterval(playT); if (on) playT = setInterval(() => { S.hour = (S.hour + 1) % 168; tick(); }, 140); if (S.view === "model" && $("dock")) renderDock(); }
function applyKey(k){ const [w, c, b] = k.split("|"); S.week = w; S.cut = c; S.backup = b; S.draft = null; }
// Compare: run the selected flat room by room for every compared case that has no run yet, one at a time
// (the server runs one EnergyPlus batch at a time anyway and keeps each result in its cache)
const CMPQ = [], CMPFAIL = {}; let CMPRUN = null;
const cmpId = (k, flat = S.flat) => runKey(k, flat);
function cmpState(k){ const id = cmpId(k); return { running: CMPRUN === id, failed: CMPFAIL[id] }; }
function cmpQueue(){
  for (const k of S.cmp){
    const id = cmpId(k);
    if (hourly(k) || caseParams(k).why || CMPFAIL[id] || CMPRUN === id || CMPQ.some(q => q.id === id)) continue;
    CMPQ.push({ id, k, flat: S.flat });
  }
  cmpPump();
}
async function cmpPump(){
  if (CMPRUN || S.running || !CMPQ.length) return;
  const q = CMPQ.shift();
  if (RUNS[q.id] || q.id !== runKey(q.k, q.flat)) return cmpPump();      // done meanwhile, or the design changed
  CMPRUN = q.id; if (S.view === "compare") render();
  try { await runFlat(q.k, q.flat); }
  catch (e){ CMPFAIL[q.id] = e.message; }
  CMPRUN = null;
  if (S.view === "compare") render(); else cmpPump();
}

async function simulate(){
  if (S.running) return;
  if (S.draft) applyKey(S.draft);
  const part = () => { renderHeader(); if (S.view === "model"){ renderTree(); renderViewport(); renderDock(); renderInspector(); } else render(); };
  const why = caseParams(key()).why;
  if (why){ part(); return toast(why); }
  S.running = true; setPlaying(false); part();
  try { const r = await runFlat(); toast(`Finished ${flatName(S.flat)}: ${r.summary.safe_hours} of 168 h safe`); }
  catch (e){ toast(`The run failed: ${e.message}`); }
  S.running = false; part(); cmpPump();
}
document.addEventListener("click", e => {
  const el = e.target.closest("[data-view],[data-flat],[data-open],[data-dock],[data-insp],[data-load],[data-colour],[data-vmode],[data-mapv],[data-edit],[data-design],[data-air],[data-layer],[data-draft],[data-room],[data-rooms],[data-share],[data-pick],[data-cmp],[data-act],[data-step],[data-toast],[data-cmprun],[data-field]");
  if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.view){ S.view = d.view; setPlaying(false); return render(); }
  if (d.field){ S.fieldKind = d.field; return S.view === "model" ? renderViewport() : render(); }
  if (d.flat){ S.flat = d.flat; S.open[+d.flat.split("|")[1]] = true; if (S.view !== "model"){ S.view = "model"; return render(); } renderTree(); renderViewport(); renderDock(); renderInspector(); return; }
  if (d.open){ S.open[d.open] = !S.open[d.open]; return renderTree(); }
  if (d.dock){ S.dock = d.dock; if (S.view !== "model"){ S.view = "model"; return render(); } return renderDock(); }
  if (d.insp){ S.insp = d.insp; return renderInspector(); }
  if (d.load){ applyKey(d.load); if (S.view === "model"){ renderHeader(); renderTree(); renderViewport(); renderDock(); renderInspector(); return; } return render(); }
  if (d.colour){ S.colourBy = d.colour; return renderViewport(); }
  if (d.vmode){ S.vmode = d.vmode; return renderViewport(); }
  if (d.mapv){ S.mapView = d.mapv; return render(); }
  if (d.act === "resetcam"){ if (VIEW){ if (S.vmode !== "3d"){ S.vmode = "3d"; renderViewport(); } VIEW.home(); } return; }
  if (d.act === "fullscreen"){ const vp = $("vp"); if (document.fullscreenElement) document.exitFullscreen(); else if (vp && vp.requestFullscreen) vp.requestFullscreen(); return; }
  if (d.act === "proj"){ S.projMenu = !S.projMenu; return renderHeader(); }
  if (d.act === "newproj"){ S.projMenu = false; S.view = "map"; render(); return toast("New project: search a place or click the map, then load a block"); }
  if (d.layer){ S.layer = d.layer; if (S.mapView === "top" && d.layer !== "exposure") S.mapView = "3d"; return render(); }
  if (d.edit){ S.editing = S.editing === d.edit ? null : d.edit; return renderInspector(); }
  if (d.design){ const [n, j] = d.design.split(":"); S.design[n] = +j; renderHeader(); renderViewport(); renderDock(); return renderInspector(); }
  if (d.room){ S.unitRoom = S.unitRoom === d.room ? null : d.room; if (S.view === "model"){ renderViewport(); renderDock(); return; } return render(); }
  if (d.rooms){ S.rooms = d.rooms; return S.view === "model" ? renderDock() : render(); }
  if (d.air){ S.air = d.air; if (S.view === "model"){ renderHeader(); renderTree(); renderViewport(); renderDock(); return renderInspector(); } return render(); }
  if (d.share){ S.share = d.share; if (S.view === "model"){ renderInspector(); renderDock(); return; } return render(); }
  if (d.draft){ const [n, v] = d.draft.split(":"); const cur = (S.draft || key()).split("|"); const i = { week: 0, cut: 1, backup: 2 }[n]; cur[i] = v; if (cur[1] === "none") cur[2] = "none"; else if (n === "cut" && cur[2] === "none") cur[2] = "none";
    const k2 = cur.join("|"); S.draft = k2 === key() ? null : k2; S.insp = "run"; renderHeader(); renderTree(); renderViewport(); renderInspector(); return; }
  if (d.pick){ const [n, v] = d.pick.split(":"); if (n === "share") S.share = v; else { S[n] = v; if (S.cut === "none") S.backup = "none"; } return render(); }
  if (d.cmp){ const i = S.cmp.indexOf(d.cmp); if (i >= 0){ if (S.cmp.length > 1) S.cmp.splice(i, 1); } else { if (S.cmp.length >= 3) S.cmp.shift(); S.cmp.push(d.cmp); } return render(); }
  if (d.step){ S.hour = (S.hour + +d.step + 168) % 168; return tick(); }
  if (d.act === "play") return setPlaying(!S.playing);
  if (d.act === "simulate") return simulate();
  if (d.toast) return toast(d.toast);
  if (d.cmprun){ delete CMPFAIL[cmpId(d.cmprun)]; return render(); }
});
document.addEventListener("keydown", e => {
  if ((e.key === "Enter" || e.key === " ") && e.target.matches("g[role=button]")){ e.preventDefault(); e.target.dispatchEvent(new MouseEvent("click", { bubbles: true })); }
  if (S.view === "model" && !e.target.matches("input,select,textarea") && (e.key === "ArrowRight" || e.key === "ArrowLeft") && !e.target.closest(".views,[role=tablist]")){ S.hour = (S.hour + (e.key === "ArrowRight" ? 1 : -1) + 168) % 168; tick(); }
});
boot();
