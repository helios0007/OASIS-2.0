// OASIS 2.0 — the five steps: Place → Building → Flat → Test → Improve.
//
// Each step hands its result down: the place gives the weather, the building
// its neighbours, height and outline, the flat its storey and shared walls.
// Values handed down are tagged "From map"; values the user changes "You set".
// The context line under the title bar always says what the flat is, and each
// part of it jumps back to its step.
// Uses app.js ($, esc, state, model, result, OPT, tab, setTab, syncForm, simulate,
// controlHtml, SECTIONS, ORIENTATION, cutLabel, weatherOf), urban.js (setMode,
// urban, place, toLocal) and climate.js (climate).

// The board's pipeline: where -> its climate -> which flat -> 1 normal -> 2 power cut and grid ->
// 3 heatwave -> 4 heatwave with the cut -> 5 strategies -> the report.
// A step with `scenario` sets the period and power cut when it opens (the user can still change
// them there; each step keeps its own) and keeps its own result for the report.
const HEATWAVE_PERIOD = { source: "recorded", start: "2024-05-01", end: "2024-05-07" };
const NORMAL_PERIOD = { source: "typical", start: "2001-05-01", end: "2001-05-07" };   // same days, typical year
const STEPS = [
  { key: "building", mode: "urban", title: "Location", hint: "Where: pick a place or draw a zone on the map. The map is read (buildings, heights, trees, ground heat) and a building is picked; its neighbours shade it and its street sets the outdoor air." },
  { key: "place", mode: "climate", title: "Climate", hint: "The climate of that location: the weather record, the heatwaves and the weather files to test with." },
  { key: "flat", mode: "home", title: "Flat", hint: "Pick any flat on any storey: click it in the 3D block (the others stay see-through, so the walls it shares show). Then its rooms, materials and dimensions." },
  { key: "normal", mode: "home", kind: "test", part: 1, title: "Normal", hint: "Part 1 · a typical hot week (1–7 May of the typical year): no heatwave, no power cut. The flat's own climate room by room on the plan, and the household's body check (JOS-3).",
    scenario: { period: NORMAL_PERIOD, cut_start_hour: null, cut_length_h: 1 } },
  { key: "block", mode: "block", part: 2, title: "Power cut & grid", hint: "Part 2 · every flat of the block: the heat brings AC on, the AC heats the street and loads the grid, the grid cuts the power; with and without an inverter." },
  { key: "heatwave", mode: "home", kind: "test", part: 3, title: "Heatwave", hint: "Part 3 · the recorded heatwave of 1–7 May 2024 (Meenambakkam), no power cut: the same flat, room by room, and the household's body check.",
    scenario: { period: HEATWAVE_PERIOD, cut_start_hour: null, cut_length_h: 1 } },
  { key: "test", mode: "home", kind: "test", part: 4, title: "Heatwave + cut", hint: "Part 4 · the heatwave with the evening power cut every day (fans off 20:00–21:00, the measured load-shedding hour). Change the cut's hour or length here.",
    scenario: { period: HEATWAVE_PERIOD, cut_start_hour: 20, cut_length_h: 1 } },
  { key: "improve", mode: "home", part: 5, title: "Strategies", hint: "Part 5 · each design change simulated on its own under the heatwave with the cut, ranked by the safe hours it adds. Apply one to make it the new design." },
  { key: "report", mode: "report", title: "Report", hint: "Every part side by side, with the plan diagrams, and a report to download." },
];
const SIDES = ["north", "east", "south", "west"];
const DEFAULT_STOREYS = 4;          // a typical PMAY block, when no building has been picked (assumed)
const BASE_ORIENTATIONS = ORIENTATION.options.slice();

let step = "building";
// What the building gave, and who set each value: "map" (from the Building step), "assumed" or "you"
let flat = { buildingKey: null, storeys: DEFAULT_STOREYS, from: { storeys: "assumed", storey: "assumed", shared: "assumed", orientation: "assumed" } };

const stepOf = key => STEPS.find(s => s.key === key) || STEPS[0];
const siteBuilding = () => (typeof urban !== "undefined" && urban.site?.building) || OPT?.site?.building || null;
const siteName = () => (typeof urban !== "undefined" && urban.site?.name) || OPT?.site?.name || null;
const tagHtml = who => who === "map" ? `<span class="tagline mapped">From map</span>`
  : who === "plan" ? `<span class="tagline mapped">From plan</span>`
  : who === "you" ? `<span class="tagline chosen">You set</span>` : `<span class="tagline assumed">Assumed</span>`;

// ---------------------------------------------------------------- steps
let scenStep = "test";                       // the scenario step whose period and cut are in `state` (the default: Part 4)
const stepScen = {};                         // each scenario step's own period and cut, once changed
const stepRuns = {};                         // each step's last result: {result, text} (the report)
const scenOf = () => ({ period: { ...(state.period || HEATWAVE_PERIOD) }, cut_start_hour: state.cut_start_hour, cut_length_h: state.cut_length_h });

function useScenario(key) {
  const s = stepOf(key), src = s.scenario ? key : key === "improve" ? "test" : null;
  if (!src || src === scenStep) return;
  if (scenStep) stepScen[scenStep] = scenOf();
  const want = stepScen[src] || stepOf(src).scenario;
  state.period = { ...want.period };
  state.cut_start_hour = want.cut_start_hour;
  state.cut_length_h = want.cut_length_h;
  scenStep = src;
  if (typeof syncForm === "function" && OPT) syncForm();
}

// A finished run belongs to the scenario step it was run for
function stepRan(res, text) {
  if (scenStep) stepRuns[scenStep] = { result: res, text };
  if (step === "improve") stepRuns.improve = { result: res, text };
}

function setStep(key) {
  const s = stepOf(key);
  step = s.key;
  useScenario(step);
  setMode(s.mode);                           // calls stepsModeChanged
  if (s.mode === "home") {
    if (step === "improve") setTab("changes");
    else if (tab === "changes") setTab("summary");
    if (typeof showDiagrams === "function") showDiagrams(s.kind === "test" && !!model?.plan_id);
    const stale = !result || JSON.stringify(payload()) !== ranFor;
    if ((s.kind === "test" || step === "improve") && stale && model) simulate();
  }
}

// Called by setMode: a jump into a mode from elsewhere lands on that mode's first step
function stepsModeChanged(mode) {
  if (stepOf(step).mode !== mode) step = STEPS.find(s => s.mode === mode).key;
  $("app").dataset.step = step;
  $("app").dataset.kind = stepOf(step).kind || step;
  document.querySelectorAll(".steps .mode").forEach(b => {
    b.setAttribute("aria-selected", String(b.dataset.step === step));
    b.classList.toggle("done", stepDone(b.dataset.step));
  });
  if (mode === "home") {
    const s = stepOf(step), i = STEPS.indexOf(s);
    $("step-title").textContent = s.part ? `Part ${s.part} · ${s.title}` : `${i + 1} · ${s.title}`;
    $("step-hint").textContent = s.hint;
    const next = STEPS[i + 1];
    $("step-next-btn").hidden = !next;
    if (next) { $("step-next-btn").dataset.next = next.key; $("step-next-btn").textContent = `Next: ${next.part ? `part ${next.part}, ` : ""}${next.title.toLowerCase()}`; }
    renderFlat();
  }
  renderContext();
}

function stepDone(key) {
  if (key === "place") return typeof cData === "function" && !!cData();
  if (key === "building") return !!siteBuilding();
  if (key === "flat") return !!state.storey || flat.from.shared === "you";
  if (stepOf(key).scenario) return !!stepRuns[key];
  if (key === "improve") return !!stepRuns.improve;
  if (key === "block") return typeof blockData !== "undefined" && !!blockData;
  return false;
}

// ---------------------------------------------------------------- the context line
function renderContext() {
  const el = $("context");
  if (!el || !OPT) return;
  const b = siteBuilding(), zone = siteName();
  const where = (typeof climate !== "undefined" && climate.project?.name) || OPT.scenario.city;
  const bldg = b ? `${zone ? `${esc(zone)} · ` : ""}building ${Math.round(b.height_m)} m, ${b.storeys} storey${b.storeys > 1 ? "s" : ""}`
    : zone ? `${esc(zone)} · no building picked` : "no building picked";
  const w = weatherOf(state.weather);
  const test = `${esc(periodText())} · ${esc(w.label.toLowerCase())} air · ${cutLabel(state.cut_start_hour, state.cut_length_h)}`;
  const score = !result ? "not run yet"
    : `${result.summary.safe_hours} of ${result.summary.hours_total} h safe${JSON.stringify(payload()) !== ranFor ? " (last run; changed since)" : ""}`;
  const parts = [["building", bldg], ["place", esc(where)], ["flat", flatText()], [scenStep || "test", test], [scenStep || "test", score]];
  el.innerHTML = parts.map(([k, text]) =>
    `<button type="button" class="ctx${k === step ? " on" : ""}" data-go="${k}" title="${stepOf(k).title}"><span>${text}</span></button>`).join("<i>›</i>");
}

function flatText() {
  const n = flat.storeys, s = state.storey;
  const level = s ? `storey ${s} of ${n}${s === n ? " (top)" : s === 1 ? " (ground)" : ""}` : state.floor === "top" ? "top floor" : "middle floor";
  const shared = model?.plan_id ? "plan's party walls" : state.shared_walls?.length ? `${state.shared_walls.join(" + ")} wall${state.shared_walls.length > 1 ? "s" : ""} shared` : "no shared walls";
  const room = model ? esc(model.report.file) : `${state.length_m.toFixed(1)} × ${state.width_m.toFixed(1)} m room`;
  return `${level} · ${shared} · ${room}`;
}

// ---------------------------------------------------------------- the Flat step: where the flat sits
// Walls with glass cannot be shared (the window would open into the next flat)
function glazedSides() {
  const areas = model?.geometry?.window_area_m2;
  if (areas) return SIDES.filter(s => areas[s] > 0);
  return state.wwr > 0 ? ["north", "south"] : [];
}

// A new building from the map: its storeys, the flat on the top storey, the outline's angle
function applyBuilding(b) {
  flat.buildingKey = `${b.x_m},${b.y_m}`;
  if (flat.from.storeys === "plan") return;     // a block drawn flat by flat (Sengulam) keeps its own storeys
  flat.storeys = Math.max(1, b.storeys);
  flat.from.storeys = "map";
  setStorey(flat.storeys, "map");
  if (!model) {
    if (b.orientation_deg !== undefined && b.orientation_deg !== null) {
      setOrientations(b.orientation_deg);
      state.orientation_deg = b.orientation_deg;
      flat.from.orientation = "map";
    }
    // a block of flats: the typical PMAY flat sits in the middle of a row, end walls shared (assumed)
    state.shared_walls = flat.storeys > 1 ? ["east", "west"].filter(s => !glazedSides().includes(s)) : [];
    flat.from.shared = "assumed";
  }
}

function setStorey(n, who) {
  state.storey = Math.min(Math.max(1, n), flat.storeys);
  state.floor = state.storey === flat.storeys ? "top" : "middle";     // only the top storey has the roof
  flat.from.storey = who;
}

// The orientation choices, plus "along the building" when the outline is turned
function setOrientations(deg) {
  ORIENTATION.options = BASE_ORIENTATIONS.slice();
  if (deg !== null && deg % 90 !== 0) ORIENTATION.options.push({ value: deg, label: `Along the building (${deg}°)` });
  $("ctl-geometry").innerHTML = SECTIONS["ctl-geometry"].map(controlHtml).join("");
}

function renderFlat() {
  const box = $("ctl-flat");
  if (!box || !OPT) return;
  const b = siteBuilding();
  if (b && flat.buildingKey !== `${b.x_m},${b.y_m}`) { applyBuilding(b); syncForm(); }
  const n = flat.storeys, s = state.storey || (state.floor === "top" ? n : Math.ceil(n / 2));
  const glazed = glazedSides(), shared = state.shared_walls || [];
  const head = b
    ? `<p class="sm flat-bldg">${tagHtml("map")}${siteName() ? `${esc(siteName())}: ` : ""}the building picked on the map, ${Math.round(b.height_m)} m, about ${b.storeys} storey${b.storeys > 1 ? "s" : ""}${b.orientation_deg !== undefined ? `, long side turned ${b.orientation_deg}° from east-west` : ""}.</p>`
    : `<p class="sm flat-bldg muted">No building picked on the map, so the building is assumed. <button type="button" class="link sm" data-go="building">Pick it in step 2</button></p>`;
  const storeyOpts = Array.from({ length: n }, (_, i) => i + 1).reverse().map(k =>
    `<option value="${k}" ${k === s ? "selected" : ""}>${k}${k === n ? " · top, under the roof" : k === 1 ? " · ground" : ""}</option>`).join("");
  const sideBoxes = SIDES.map(side => {
    const glass = glazed.includes(side);
    return `<label class="flat-side${glass ? " off" : ""}" title="${glass ? "This wall has the window, so it faces outside" : `The ${side} wall touches the next flat`}">
      <input type="checkbox" data-side="${side}" ${shared.includes(side) ? "checked" : ""} ${glass ? "disabled" : ""}><span>${side[0].toUpperCase() + side.slice(1)}${glass ? " · window" : ""}</span></label>`;
  }).join("");
  const preset = JSON.stringify([...shared].sort());
  const presets = [["Stand-alone", []], ["End of a row", ["east"]], ["Middle of a row", ["east", "west"]]].map(([label, sides]) => {
    const ok = sides.filter(x => !glazed.includes(x));
    return `<button type="button" class="chip-btn" data-preset="${ok.join(",")}" aria-pressed="${JSON.stringify(ok.sort()) === preset}">${label}</button>`;
  }).join("");
  const turned = state.orientation_deg ? ` The wall names are for the room before it is turned ${state.orientation_deg}°.` : "";
  box.innerHTML = `${head}
    <label class="prop"><span>Storeys in the building ${tagHtml(flat.from.storeys)}</span><span class="unit"><input type="number" id="f-storeys" min="1" max="40" step="1" value="${n}"></span></label>
    <label class="control"><span class="control-label">The flat is on storey ${tagHtml(state.storey ? flat.from.storey : "assumed")}</span>
      <select class="select" id="f-storey">${storeyOpts}</select></label>
    <p class="hint sm muted">${s === n ? "Top storey: the sun on the roof heats the flat." : "The flat above shades the ceiling, so the roof choices do not apply."}
      ${s === 1 && n > 1 ? " Storey 1: the floor slab sits on the ground (EnergyPlus, monthly ground temperature at 0.5 m from the weather file)." : ""}
      ${b ? `Floor ${((s - 1) * state.height_m).toFixed(1)} m up, which sets how much the neighbours shade it.` : ""}</p>
    ${model?.plan_id ? `<p class="hint sm muted">The imported plan sets which walls are shared (its party walls). The neighbours shade each side of its outline, and the sun and daylight maps cover every room.</p>`
      : `<div class="control"><span class="control-label">Walls shared with the next flat ${tagHtml(flat.from.shared)}</span>
      <div class="chip-row">${presets}</div>
      <div class="flat-sides">${sideBoxes}</div></div>
    <p class="hint sm muted">A shared wall gets no sun or wind and loses no heat to the outside: the flat next door is taken at the same temperature.${turned}</p>`}
    ${b && flat.from.orientation !== "you" && !model && b.orientation_deg !== undefined && state.orientation_deg !== b.orientation_deg
      ? `<p class="hint sm"><button type="button" class="link sm" id="f-follow">Turn the flat along the building (${b.orientation_deg}°)</button></p>` : ""}
    ${b && (flat.from.storeys === "you" || flat.from.storey === "you") ? `<p class="hint sm"><button type="button" class="link sm" id="f-reset">Back to the map's values</button></p>` : ""}`;
}

document.addEventListener("change", e => {
  const t = e.target;
  if (!t.closest?.("#ctl-flat")) {
    if (t.name === "orientation_deg") { flat.from.orientation = "you"; renderFlat(); }
    return;
  }
  if (t.id === "f-storeys") {
    flat.storeys = Math.min(40, Math.max(1, Math.round(+t.value || 1)));
    flat.from.storeys = "you";
    setStorey(Math.min(state.storey || flat.storeys, flat.storeys), state.storey ? flat.from.storey : "assumed");
  } else if (t.id === "f-storey") {
    setStorey(+t.value, "you");
  } else if (t.dataset.side) {
    const set = new Set(state.shared_walls || []);
    t.checked ? set.add(t.dataset.side) : set.delete(t.dataset.side);
    state.shared_walls = SIDES.filter(x => set.has(x));
    flat.from.shared = "you";
  }
  syncForm();
  renderFlat();
});

document.addEventListener("click", e => {
  const t = e.target.closest?.("[data-go], [data-next], [data-preset], #f-follow, #f-reset");
  if (!t) return;
  if (t.dataset.go) { setStep(t.dataset.go); return; }
  if (t.dataset.next) {
    const to = t.dataset.next;               // read first: setStep relabels this same button
    setStep(to);
    if (to === "test" && !model && (!result || JSON.stringify(payload()) !== ranFor)) simulate();
    return;
  }
  if (t.dataset.preset !== undefined) {
    state.shared_walls = t.dataset.preset ? t.dataset.preset.split(",") : [];
    flat.from.shared = "you";
  } else if (t.id === "f-follow") {
    const b = siteBuilding();
    setOrientations(b.orientation_deg);
    state.orientation_deg = b.orientation_deg;
    flat.from.orientation = "map";
  } else if (t.id === "f-reset") {
    flat.buildingKey = null;                 // applyBuilding runs again in renderFlat
  }
  syncForm();
  renderFlat();
});

// ---------------------------------------------------------------- the building's outline → the flat's orientation
// Minimum-area rectangle around the outline: its long side is the way the row of flats runs.
// Returned as the flat's orientation_deg (0 = long side east-west, 90 = north-south).
function footprintAngle(b) {
  const ring = b?.pieces?.[0];
  if (!ring || ring.length < 4) return null;
  const p = place(), pts = ring.map(pt => toLocal(pt, p));
  let best = null;
  for (let i = 0; i < pts.length - 1; i++) {
    const dx = pts[i + 1][0] - pts[i][0], dy = pts[i + 1][1] - pts[i][1];
    if (Math.hypot(dx, dy) < 0.5) continue;
    const a = Math.atan2(dy, dx), c = Math.cos(a), s = Math.sin(a);
    const us = pts.map(([x, y]) => x * c + y * s), vs = pts.map(([x, y]) => -x * s + y * c);
    const du = Math.max(...us) - Math.min(...us), dv = Math.max(...vs) - Math.min(...vs);
    if (!best || du * dv < best.area) best = { area: du * dv, along: du >= dv ? a : a + Math.PI / 2 };
  }
  if (!best) return null;
  return Math.round(((-best.along * 180 / Math.PI) % 180 + 180) % 180) % 180;
}

stepsModeChanged(stepOf(step).mode);         // urban.js opened step 1 before this file was loaded
