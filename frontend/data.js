// ---------------- data: everything the views draw, from the OASIS API ----------------
// /api/options      choices, calibration summary
// /api/block        24 flats x every case (python scripts/simulate/run_block.py), the grid loop, street air, checks
// /api/block/geometry  the block's rooms, balconies, cores (3D view, elevation, unit plan)
// /api/projects     the current project's climate analysis (climate.json)
// /api/assess       one flat, room by room, hour by hour (EnergyPlus + JOS-3): the unit level
// /api/validation   model against measured indoor air (Validation view)
const D = { flats: {}, ready: false };
const RUNS = {};          // unit-level runs: runKey -> result
let OPTIONS = null, PLANS = {}, BLOCK_FILE = null;

async function api(path, opts = {}){
  const r = await fetch(path, opts);
  if (!r.ok){ let msg = r.statusText; try { msg = (await r.json()).detail || msg; } catch {} throw new Error(msg); }
  return r.json();
}
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function blockToD(b){
  const s = b.summary;
  D.block = s; D.units = b.units; D.social = b.social;
  for (const f of b.flats){
    if (f.ac) continue;                                  // the flats without AC: what the block offers its people
    const k = `${f.weather}|${f.cut}|${f.backup}`;
    (D.flats[k] = D.flats[k] || {})[`${f.unit}|${f.storey}`] = [f.safe_hours, f.max_heat_index_c, Math.round(f.hazard_hours_ch), f.safe_hours_low, f.safe_hours_high, f.night_safe_hours];
  }
  const dm = b.demand;
  D.demand = { normal: dm["normal|none|ac4"], hw: dm["heatwave|none|ac4"], hw_ac15: dm["heatwave_ac15|none|ac15"] || dm["heatwave|none|ac4"], hw_ac50: dm["heatwave_ac50|none|ac50"] || dm["heatwave|none|ac4"] };
  const seen = new Set();
  D.loop = s.loop.filter(x => x.weather === "heatwave" || x.weather.startsWith("heatwave")).filter(x => { const k = Math.round(x.ac_share * 100); if (seen.has(k)) return false; seen.add(k); return true; });
  D.checks = s.checks;
  D.street = {};
  for (const [k, v] of Object.entries(s.street_air || {})){
    if (!v || !v.street_minus_airport_c_by_hour) continue;
    const h = v.street_minus_airport_c_by_hour, night = [20, 21, 22, 23, 0, 1, 2, 3, 4, 5].map(i => h[i]);
    D.street[k] = { night_c: night.reduce((a, c) => a + c, 0) / night.length, max_c: Math.max(...h) };
  }
}
function geomToD(g){
  D.geom = { units: {}, outline: {}, cores: g.cores, storeys: g.storeys || 4, ftf: g.ftf, plinth: g.plinth };
  for (const [u, rec] of Object.entries(g.units)){ D.geom.units[u] = { rooms: rec.rooms, balconies: rec.balconies }; D.geom.outline[u] = rec.outline; }
}
async function loadClimate(){
  try {
    const list = await api("/api/projects");
    const cur = list.current || (list.projects && list.projects[0] && list.projects[0].id);
    if (!cur) return null;
    D.project = await api(`/api/projects/${cur}`);
    D.climate = await api(`/api/projects/${cur}/files/climate/climate.json`);
  } catch (e){ D.climateError = e.message; }
}
async function loadCrosscheck(){ if (!D.crosscheck) D.crosscheck = await api("/api/crosscheck"); return D.crosscheck; }
async function loadValidation(){ if (!D.validation) D.validation = await api("/api/validation"); return D.validation; }

async function boot(){
  $("main").innerHTML = `<div class="boot"><b>OASIS</b><p class="note">Loading the block, the climate and the checks…</p></div>`;
  try {
    const [opt, block, geom] = await Promise.all([api("/api/options"), api("/api/block"), api("/api/block/geometry"), loadSite()]);
    OPTIONS = opt; blockToD(block); geomToD(geom);
    buildDesign(opt);
    await loadClimate();
    D.ready = true;
  } catch (e){
    $("main").innerHTML = `<div class="boot"><b>Could not load OASIS</b><p class="note">${esc(e.message)}. Is the server running (python run_server.py), and has python scripts/simulate/run_block.py been run?</p></div>`;
    return;
  }
  render();
}

// ---- the unit level: one flat run room by room ----
// the case as /api/assess takes it; null when that case cannot be run for one flat
function caseParams(k){
  const [w, c, b] = k.split("|");
  if (b !== "none") return { why: "A flat with an inverter or generator is only in the block run." };
  if (w !== "normal" && w !== "heatwave") return { why: "Street air with AC heat is only in the block run." };
  const p = { weather: "airport" };
  if (w === "normal") p.period = { source: "typical", start: "2024-05-01", end: "2024-05-07" };
  if (c === "none") p.cut_start_hour = null;
  else if (c === "evening"){ p.cut_start_hour = 20; p.cut_length_h = 1; }
  else if (c === "overload"){ p.cut_start_hour = 21; p.cut_length_h = 3; }
  else {                                                      // grid: the hours the transformer is off in the block run
    const cut = ((D.block.grid.cases || {})[w] || {}).cut_hours || [];
    if (cut.length) return { why: "The transformer's outage hours come from the block run; one flat alone cannot make them." };
    p.cut_start_hour = null;
  }
  return p;
}
const designParams = () => Object.fromEntries(Object.entries(DESIGN).filter(([n]) => designPick(n)).map(([n, d]) => [d.key, d.values[designPick(n)]]));
const runKey = (k = key(), flat = S.flat) => `${k}|${flat}|${JSON.stringify(designParams())}`;
async function planFor(unit){
  if (PLANS[unit]) return PLANS[unit];
  if (!BLOCK_FILE) BLOCK_FILE = (await api("/api/rhino/sample?name=sengulam_block", { method: "POST" })).block;
  const u = await post("/api/rhino/unit", { block_id: BLOCK_FILE.id, unit, file: BLOCK_FILE.file });
  return PLANS[unit] = u.plan_id;
}
async function runFlat(k = key(), flat = S.flat){
  const p = caseParams(k);
  if (p.why) throw new Error(p.why);
  const [u, st] = flat.split("|");
  const body = { ...p, ...designParams(), plan_id: await planFor(u), storey: +st, floor: +st === D.geom.storeys ? "top" : "middle" };
  const a = await post("/api/assess", body);
  const hi = a.heat_index, limit = a.unit.scenario.safe_limit_c || 41;
  const rooms = Object.fromEntries(Object.entries(a.unit.rooms).map(([n, r]) => [n, { ...r, safe: r.hi.filter(v => v < limit).length, max: Math.max(...r.hi) }]));
  return RUNS[runKey(k, flat)] = {
    flat, case: k, design: designParams(), body, summary: a.summary, hi, out: a.outdoor_temp, tin: a.indoor_temp, cut: a.cut, danger: hi.map(v => v >= limit),
    rooms, geometry: a.unit.geometry, occupied: a.unit.occupied_room, changes: a.changes, packages: a.packages, check: a.check,
    people: a.agents.map(p => ({ ...p, t_core: p.hourly && p.hourly.t_core })), scenario: a.scenario, street: a.street_coupling,
  };
}
