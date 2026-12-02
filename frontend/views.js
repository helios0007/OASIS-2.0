// ---------------- Results, Compare, Validation ----------------
// Chart sizes: every chart is CH px high and as wide as its panel. Kit charts (lines, barsMarkup) refit
// themselves (viz.js); the others are wrapped in fitChart(fn), which draws fn() first at span * CW
// (a placeholder) and again at the box's real width once the page is on screen and on every resize:
// fn reads its width from cw(span), which returns the measured width while a refit runs.
const CW = 80, CH = 250;
let FIT_W = null, FIT_N = 1;
const FITS = new Map();
const cw = span => FIT_W ?? span * CW;
function fitChart(fn){ const id = FIT_N++; FITS.set(id, fn); return `<div class="fitc" data-fit="${id}">${fn()}</div>`; }
function refitAll(){
  document.querySelectorAll(".fitc[data-fit]").forEach(el => {
    const fn = FITS.get(+el.dataset.fit), W = Math.floor(el.clientWidth);
    if (!fn || W < 40 || +el.dataset.w === W) return;
    FIT_W = W;
    try { el.innerHTML = fn(); } finally { FIT_W = null; }
    el.dataset.w = W;
  });
  if (FITS.size > 300) for (const k of [...FITS.keys()]) if (!document.querySelector(`.fitc[data-fit="${k}"]`)) FITS.delete(k);
}
let fitT;
window.addEventListener("resize", () => { clearTimeout(fitT); fitT = setTimeout(refitAll, 150); });

function barsFlats(k, span = 4){
  const f = flats(k), ks = Object.keys(f).sort((a, b) => f[a][0] - f[b][0]), W = cw(span);
  return Viz.barsMarkup({ w: W, h: CH, hi: 168, unit: "h", valueName: "safe hours", aria: "Safe hours per flat",
    caption: W >= 330 ? "24 flats, fewest safe hours to most · click one" : "24 flats, fewest to most safe h",
    items: ks.map(x => ({ label: flatName(x), value: f[x][0], color: ramp(safeT(f[x][0])), ring: x === S.flat, attrs: `data-flat="${x}"` })) }).svg;
}
// numbers of the 24 flats as a legend beside an elevation: storeys down, flats across
function flatLegend(k, base){
  const f = flats(k), b = base && flats(base), G = D.geom;
  let s = `<table class="flegend"><tr><th></th>${UNITS.map(u => `<th>${u}</th>`).join("")}</tr>`;
  for (let st = G.storeys; st >= 1; st--){
    s += `<tr><th>${st}</th>${UNITS.map(u => { const fk = `${u}|${st}`, v = f[fk][0], d = b ? v - b[fk][0] : null;
      return `<td class="${S.flat === fk ? "on" : ""}" data-flat="${fk}" title="${esc(flatName(fk))}"><i style="background:${ramp(safeT(v))}"></i>${v}${d !== null && d !== 0 ? `<small class="${d > 0 ? "up" : "dn"}">${d > 0 ? "+" : ""}${d}</small>` : ""}</td>`; }).join("")}</tr>`;
  }
  return s + `</table>`;
}
const elevBlock = (k, base) => `<div class="elevrow"><div class="elev">${elevationSvg(k, { small: true, pick: true })}</div><div class="elevleg">${flatLegend(k, base)}
  <div class="lramp" style="margin-top:8px"><span>60 h</span><i style="background:linear-gradient(90deg,#800026,#e31a1c,#fd8d3c,#feb24c,#ffffcc)"></i><span>168 h safe</span></div>
  <p class="note" style="margin:4px 0 0">Safe hours of each flat${base ? "; small numbers: change against the first run" : ""}. Storey 4 is the top.</p></div></div>`;

function varsBar(){
  const seg = (name, opts, cur) => `<div class="seg" role="group">${opts.map(([a, b]) => `<button class="${cur === a ? "on" : ""}" data-pick="${name}:${a}">${b}</button>`).join("")}</div>`;
  return `<div class="vars"><div class="field"><label>Weather</label>${seg("week", [["normal", "Typical"], ["heatwave", "Heatwave"]], S.week)}</div>
      <div class="field"><label>Power cut</label>${seg("cut", [["none", "None"], ["evening", "20–21"], ["overload", "21–24"], ["grid", "Grid fails"]], S.cut)}</div>
      <div class="field"><label>Backup</label>${seg("backup", [["none", "None"], ["inverter", "Inverter"], ["generator", "Generator"]], S.cut === "none" ? "none" : S.backup)}</div>
      <div class="field"><label>Flats with AC</label>${seg("share", [["ac4", "4 %"], ["ac15", "15 %"], ["ac50", "50 %"]], S.share)}</div>
      <div class="field"><label>Outdoor air</label><div class="seg" role="group"><button class="${S.air === "airport" ? "on" : ""}" data-air="airport">Airport</button><button class="${S.air === "street" ? "on" : ""}" data-air="street">+ street AC heat</button></div></div></div>`;
}

function renderResults(){
  const k = key(), st = stats(k), r = hourly(), L = D.loop.find(x => Math.round(x.ac_share * 100) == S.share.slice(2)) || D.loop[0], f = flats(k)[S.flat];
  const dm = { ac4: D.demand.hw, ac15: D.demand.hw_ac15, ac50: D.demand.hw_ac50 }[S.share];
  const e = lines([{ v: D.demand.normal, c: "var(--viz-context)", dash: true, label: "Typical week, AC in 4 %" }, { v: dm, c: "var(--viz-s2)", label: `Heatwave, AC in ${S.share.slice(2)} %` }], { w: cw(7), h: CH, lo: 0, noDates: true, unit: "kW", digits: 2 });
  let h = `<div class="page">${urbanResults()}${varsBar()}
    <h2 class="sech">Block · Sengulam Colony, 24 flats <span>${esc(caseName(k))}</span></h2>
    <div class="grid">
      <div class="panel s3"><h4>Block mean</h4><div class="stat" style="color:${ramp(safeT(st.mean))}">${st.mean.toFixed(0)}<small>of 168 h safe</small></div><p class="sub">${st.min}–${st.max} h across 24 flats</p></div>
      <div class="panel s3"><h4>Worst flat</h4><div class="stat" style="color:${ramp(safeT(st.min))}">${st.min}<small>h</small></div><p class="sub">${flatName(st.worst)}</p></div>
      <div class="panel s3"><h4>${flatName(S.flat)}</h4><div class="stat" style="color:${ramp(safeT(f[0]))}">${f[0]}<small>h</small></div><p class="sub">${f[3]}–${f[4]} h within the model's error · peak felt ${f[1]} °C</p></div>
      <div class="panel s3"><h4>Colony transformer · heatwave, AC ${S.share.slice(2)} %</h4>${gauge(L.max_hot_spot_c, 180, D.block.grid.limit_fail_c || 140)}</div>
      <div class="panel s8"><h4>Front elevation · safe hours of each flat</h4>${elevBlock(k)}</div>
      <div class="panel s4"><h4>Safe hours per flat</h4>${barsFlats(k, 4)}</div>
      <div class="panel s7"><h4>Electricity the block draws (kW)</h4><svg ${e.attrs} viewBox="0 0 ${e.W} ${e.H}" role="img" aria-label="Electricity">${e.svg}</svg>${legendHtml([["var(--viz-context)", "Typical week, AC 4 %", true], ["var(--viz-s2)", `Heatwave, AC ${S.share.slice(2)} %`]])}</div>
      <div class="panel s5"><h4>All runs</h4><table><tr><th>Run</th><th>Mean</th><th>Worst</th></tr>${SAVED.map(x => { const s = stats(x); return `<tr class="${x === k ? "on" : ""}" data-load="${x}" style="cursor:pointer"><td>${esc(caseName(x))}</td><td class="n">${s.mean.toFixed(1)}</td><td class="n">${s.min}</td></tr>`; }).join("")}</table></div>
    </div>
    <h2 class="sech">Unit · ${esc(flatName(S.flat))} <span>room by room${r ? "" : " · not run yet"}</span></h2>`;
  if (!r) h += `<div class="panel">${runPrompt()}</div>`;
  else {
    const names = Object.keys(r.rooms), roomS = lines(names.map(n => ({ v: r.rooms[n].hi, c: roomColour(n), label: n })), { lo: 26, hi: 54, w: cw(8), h: CH, unit: "°C", limit: 41, limitLabel: "41 °C safe limit", noDates: S.week === "normal",
      bands: r.cut.map((x, i) => x ? [i, i + 1] : null).filter(Boolean) });
    const ppl = r.people.filter(p => p.modelled && p.t_core), pc = [1, 2, 3, 4].map(Viz.slot);
    const core = ppl.length ? lines(ppl.map((p, i) => ({ v: p.t_core, c: pc[i % 4], label: p.name })), { lo: 36.5, hi: 38.6, dp: 1, digits: 2, unit: "°C", w: cw(7), h: CH, limit: 38, limitLabel: "38.0 °C core limit", noDates: S.week === "normal" }) : null;
    const roomBars = () => { const W5 = cw(5), rb = Object.entries(r.rooms).sort((a, b) => a[1].safe - b[1].safe), bh = (CH - 40) / rb.length;
    return `<svg viewBox="0 0 ${W5} ${CH}" role="img" aria-label="Safe hours of each room">${rb.map(([n, x], i) => `<text x="0" y="${20 + i * bh + bh / 2 + 4}" font-size="12" fill="var(--viz-text-2)" font-family="Inter">${n}</text><rect x="80" y="${20 + i * bh + 4}" width="${(W5 - 150) * x.safe / 168}" height="${bh - 8}" rx="3" fill="${ramp(safeT(x.safe))}"/><text x="${86 + (W5 - 150) * x.safe / 168}" y="${20 + i * bh + bh / 2 + 4}" font-size="12" fill="var(--viz-text)" font-family="inherit">${x.safe} h</text>`).join("")}<text x="80" y="12" font-size="10" fill="var(--viz-text-2)" font-family="inherit">hours under 41 °C felt, of 168</text></svg>`; };
    const s = r.summary, ch = r.changes.slice().sort((a, b) => b.safe_hours_gained - a.safe_hours_gained);
    h += `<div class="grid">
      <div class="panel s3"><h4>Safe hours, room in use</h4><div class="stat" style="color:${ramp(safeT(s.safe_hours))}">${s.safe_hours}<small>of 168</small></div><p class="sub">${s.safe_hours_low}–${s.safe_hours_high} h within the model's error</p></div>
      <div class="panel s3"><h4>Peak felt heat</h4><div class="stat">${s.max_heat_index_c}<small>°C</small></div><p class="sub">indoor air up to ${s.max_indoor_temp_c} °C · ${s.cut_hours_in_danger} cut hours unsafe</p></div>
      <div class="panel s3"><h4>Household (JOS-3)</h4><div class="stat">${r.check.household_safe_hours}<small>h all safe</small></div><p class="sub">most affected: ${esc(r.check.most_affected || "–")}</p></div>
      <div class="panel s3"><h4>Best single change</h4><div class="stat">+${ch[0].safe_hours_gained}<small>h</small></div><p class="sub">${esc(ch[0].title)}: ${esc(ch[0].label)}${ch[0].cost_inr ? ` · ₹${ch[0].cost_inr.toLocaleString("en-IN")}` : ""}</p></div>
      <div class="panel s8"><h4>Felt heat of each room</h4><svg ${roomS.attrs} viewBox="0 0 ${roomS.W} ${roomS.H}" role="img" aria-label="Felt heat of each room">${roomS.svg}</svg>${legendHtml(names.map(n => [roomColour(n), n]))}</div>
      <div class="panel s4"><h4>Plan · safe hours of each room</h4><div class="uplan">${unitPlanSvg()}</div></div>
      <div class="panel s5"><h4>Safe hours of each room</h4>${fitChart(roomBars)}</div>
      <div class="panel s7"><h4>Core temperature of each person</h4>${core ? `<svg ${core.attrs} viewBox="0 0 ${core.W} ${core.H}" role="img" aria-label="Core temperature">${core.svg}</svg>${legendHtml(ppl.map((p, i) => [pc[i % 4], `${p.name} · ${p.age}`]))}` : `<p class="note">No adult modelled.</p>`}</div>
      <div class="panel s12"><h4>Design changes for this flat, one at a time</h4><table><tr><th>Change</th><th>Safe hours</th><th>Gain</th><th>If the model runs warm · cool</th><th>Cost</th><th>h per ₹1,000</th></tr>
        ${ch.map(c => `<tr><td>${esc(c.title)}: ${esc(c.label)}</td><td class="n">${c.safe_hours} h</td><td class="n ${c.safe_hours_gained > 0 ? "ok-t" : c.safe_hours_gained < 0 ? "bad-t" : ""}">${c.safe_hours_gained > 0 ? "+" : ""}${c.safe_hours_gained}</td><td class="n">${c.gain_if_warmer} · ${c.gain_if_cooler}</td><td class="n">${c.cost_inr == null ? "–" : (c.cost_inr < 0 ? "saves ₹" : "₹") + Math.abs(c.cost_inr).toLocaleString("en-IN")}${c.cost_is_estimate ? " (est.)" : ""}</td><td class="n">${c.safe_hours_per_1000_inr ?? "–"}</td></tr>`).join("")}
        ${(r.packages || []).map(p => `<tr class="on"><td><b>${esc(p.title)}</b>: ${esc(p.label)}</td><td class="n">${p.safe_hours} h</td><td class="n ok-t">+${p.safe_hours_gained}</td><td class="n">${p.gain_if_warmer} · ${p.gain_if_cooler}</td><td class="n">–</td><td class="n">–</td></tr>`).join("")}</table>
        <p class="note">Each change run on its own against this flat as it stands; packages combine the best ones. Gains in the "warm · cool" column are with the indoor air 0.6 °C warmer or cooler, the spread of the model's error across the monitored homes.</p></div>
      ${fieldPanel(r)}
      ${streetPanel(r)}
    </div>`;
  }
  const v = OPTIONS.calibration, vd = OPTIONS.validation;
  h += `<h2 class="sech">Is the model right?</h2><div class="panel valcard"><div><b>${v ? v.check_rmse_c : "–"} °C</b><span>hourly error, 12 homes in Dhaka (fit city)</span></div><div><b>${vd ? vd.check_rmse_c : "–"} °C</b><span>17 homes in Delhi, same settings, not fitted</span></div>
    <p class="note">Indoor air modelled hour by hour against loggers in real homes. <button class="btn" data-view="validation">Open Validation →</button></p></div></div>`;
  $("main").innerHTML = h;
  if (r) loadFields(r);
}

// ---------------- what the street passed to the flat (oasis/coupling.py: SOLWEIG -> EnergyPlus) ----------------
function streetPanel(r){
  const m = r.street;
  if (!m) return "";
  if (!m.used) return `<div class="panel s12"><h4>Street → flat · SOLWEIG not passed to EnergyPlus</h4><p class="sub">${esc(m.why || "")}. ${esc((m.sentences || [])[0] || "")}</p></div>`;
  const rows = m.items.map(i => `<tr><td>${esc(i.wall)}</td><td>${esc(i.quantity)}</td><td class="n">${typeof i.value === "number" ? (i.value * 100).toFixed(0) + " %" : esc(String(i.value)) + (i.unit === "C" ? " °C" : "")}</td><td>${esc(i.source)}</td><td><code>${esc(i.target)}</code>${i.note ? `<br><span class="note">${esc(i.note)}</span>` : ""}</td></tr>`).join("");
  const checks = (m.checks || []).length ? m.checks.map(c => `<li><b>${esc(c.level)}</b> · ${esc(c.what)}: ${esc(c.text)}</li>`).join("") : "<li>every value inside its check range</li>";
  return `<div class="panel s12"><h4>Street → flat · what SOLWEIG passed to EnergyPlus <span class="note">storey ${m.storey}, walls at ${m.z_m} m · SOLWEIG run ${esc(m.solweig_run)}</span></h4>
    <ul class="sub">${m.sentences.map(t => `<li>${esc(t)}</li>`).join("")}</ul>
    <table><tr><th>Wall</th><th>Quantity</th><th>Value</th><th>From</th><th>Into EnergyPlus</th></tr>${rows}</table>
    <p class="note">Checks:</p><ul class="note">${checks}</ul>
    <p class="note">Not passed yet: ${m.not_passed.map(esc).join(" · ")}.</p></div>`;
}

// ---------------- plan field maps (/api/plan_fields/png, oasis/plan_fields.py) ----------------
// The value at every 0.2 m of the plan at three hours: midday, the power cut (fans off), the night after.
// Pictures come from the server (same look as the deck); each is cached for the run.
const FIELD_KINDS = [["felt", "Felt heat"], ["mrt", "Radiant temperature"], ["speed", "Air speed"], ["air", "Air temperature"]];
const FIELD_PNG = {};
function fieldHours(r){
  const c = r.cut.indexOf(true), cut = c >= 0 ? c : 20;
  const lab = h => `${1 + Math.floor(h / 24)} May, ${String(h % 24).padStart(2, "0")}:00`;
  return [[13, `${lab(13)}, fans on`], [cut, `${lab(cut)}${c >= 0 ? ", power cut, fans off" : ""}`], [26, `${lab(26)}, fans on`]];
}
function fieldPanel(r){
  const kind = S.fieldKind || "felt";
  return `<div class="panel s12"><h4>${FIELD_KINDS.find(f => f[0] === kind)[1]} in the plan <span class="sub">at every 0.2 m · screening, not 3D CFD</span></h4>
    <div class="seg" role="group" aria-label="Field shown" style="margin-bottom:10px">${FIELD_KINDS.map(([k, l]) => `<button class="${k === kind ? "on" : ""}" data-field="${k}">${l}</button>`).join("")}</div>
    <div class="pfrow">${fieldHours(r).map(([h, l]) => `<figure><div class="pfimg" data-pfh="${h}"><span class="note"><span class="spin"></span> Drawing ${esc(l)}…</span></div><figcaption>${esc(l)}</figcaption></figure>`).join("")}</div>
    <p class="note">Radiant temperature from each surface EnergyPlus simulated plus the sun through the windows; air speed from a 2D flow driven by the window flows, plus the ceiling fans when the power is on; felt heat = the room's heat index moved by the point's radiant heat and air speed (ASHRAE 55). The first picture of a run takes a while; the rest are quick.</p></div>`;
}
// "U3: top floor, airport air", as in the deck
const fieldTitle = r => { const [u, st] = r.flat.split("|"), top = +st === D.geom.storeys;
  const air = { airport: "airport", city: "city centre", street_ac: "street AC" }[r.body.weather] || String(r.body.weather || "airport").replace(/_/g, " ");
  return `${u}: ${top ? "top floor" : st === "1" ? "ground floor" : `storey ${st}`}, ${air} air`; };
// one field picture (object URL), fetched once per run, kind and hour
async function fieldPng(r, kind, h){
  const id = `${runKey(r.case, r.flat)}|${kind}|${h}`;
  if (!FIELD_PNG[id]){
    const res = await fetch("/api/plan_fields/png", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...r.body, hour: h, kind, title: fieldTitle(r) }) });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
    FIELD_PNG[id] = URL.createObjectURL(await res.blob());
  }
  return FIELD_PNG[id];
}
async function loadFields(r){
  const kind = S.fieldKind || "felt";
  for (const [h] of fieldHours(r)){
    const el = () => document.querySelector(`.pfrow .pfimg[data-pfh="${h}"]`);
    try {
      const url = await fieldPng(r, kind, h);
      if (!el() || S.view !== "results" || (S.fieldKind || "felt") !== kind) return;      // the page moved on
      el().innerHTML = `<img src="${url}" alt="${kind} field at hour ${h}">`;
    } catch (e){ if (el()) el().innerHTML = `<span class="note">Could not draw this map: ${esc(e.message)}</span>`; }
  }
}
// Model view, Unit · Field map: the field at the clock's hour (scrub the timeline to move it)
let FIELD_WAIT = 0;
function unitFieldHtml(){
  if (!hourly()) return `<div class="pfimg" style="max-width:560px">${runPrompt("The field map needs the flat run room by room.")}</div>`;
  return `<div class="pfimg" id="vpfield"><span class="note"><span class="spin"></span> Drawing ${esc(clock(S.hour))}…</span></div>`;
}
async function loadUnitField(){
  const r = hourly(), el = $("vpfield");
  if (!r || !el) return;
  const kind = S.fieldKind || "felt", h = S.hour;
  try {
    const url = await fieldPng(r, kind, h);
    const now = $("vpfield");
    if (now && S.hour === h && (S.fieldKind || "felt") === kind) now.innerHTML = `<img src="${url}" alt="${kind} field at ${clock(h)}">`;
  } catch (e){ if ($("vpfield")) $("vpfield").innerHTML = `<span class="note">Could not draw this map: ${esc(e.message)}</span>`; }
}

// A minimal elevation for Compare: each flat one cell at its real place along the front, storeys up;
// the cell shows the flat's safe hours, or its change against the reference (base)
function miniElevSvg(k, base){
  const G = D.geom, N = G.storeys, f = flats(k), b = base && flats(base), sc = 8.5, ch = 26;
  const xs = Object.values(G.outline).flat().map(p => p[0]), X0 = Math.min(...xs), X1 = Math.max(...xs);
  const W = (X1 - X0) * sc, H = N * ch + 16, X = x => (x - X0) * sc;
  let s = `<line x1="0" x2="${W}" y1="${N * ch + .5}" y2="${N * ch + .5}" stroke="#3a4658"/>`;
  for (const u of Object.keys(G.units)){
    const fr = G.outline[u].filter(p => p[1] === 0).map(p => p[0]), x0 = Math.min(...fr), x1 = Math.max(...fr);
    for (let st = 1; st <= N; st++){
      const fk = `${u}|${st}`, v = f[fk][0], t = safeT(v), d = b ? v - b[fk][0] : null, y = (N - st) * ch;
      const txt = d === null ? v : d === 0 ? "·" : `${d > 0 ? "+" : ""}${d}`;
      s += `<g class="pick" data-flat="${fk}" style="cursor:pointer"><rect x="${X(x0) + 1}" y="${y + 1}" width="${(x1 - x0) * sc - 2}" height="${ch - 2}" rx="2" fill="${ramp(t)}"${S.flat === fk ? ' stroke="#ef6a4d" stroke-width="2"' : ""}><title>${esc(flatName(fk))}: ${v} h safe${d !== null ? ` (${d > 0 ? "+" : ""}${d} h)` : ""}</title></rect>
        <text x="${X((x0 + x1) / 2)}" y="${y + ch / 2 + 4}" text-anchor="middle" font-family="inherit" font-size="11" fill="${t > .55 ? "#fff" : "#1a1206"}">${txt}</text></g>`;
    }
  }
  s += `<text x="0" y="${H - 2}" font-family="inherit" font-size="9.5" fill="var(--viz-text-2)">front · storey 1 at the bottom</text>`;
  return `<svg class="minielev" viewBox="0 0 ${W} ${H}" role="img" aria-label="Safe hours of each flat, front elevation">${s}</svg>`;
}

// What the plan under each Compare card shows: the room-by-room run of the selected flat for that case,
// queued automatically (cmpQueue, app.js) when it has not been run yet
function cmpNote(k, base){
  if (hourly(k)) return base && hourly(base) ? "Each room: safe hours, and the change against the reference." : "Each room: safe hours of 168, room in use.";
  const why = caseParams(k).why, st = cmpState(k);
  if (why) return `${esc(why)} The plan stays grey for this case.`;
  if (st.failed) return `The run failed: ${esc(st.failed)} <button class="btn" data-cmprun="${k}">Try again</button>`;
  if (st.running) return `<span class="spin"></span> Simulating ${esc(flatName(S.flat))} room by room for this case (EnergyPlus, about 30 s)…`;
  return `Queued: ${esc(flatName(S.flat))} runs room by room for this case after the others.`;
}

function renderCompare(){
  const cols = S.cmp.map(k => ({ k, s: stats(k) })), base = cols[0].k;
  $("main").innerHTML = `<div class="page">
    <div class="chiprow">${SAVED.map(k => `<button class="${S.cmp.includes(k) ? "on" : ""}" data-cmp="${k}">${esc(caseName(k))}</button>`).join("")}<span class="note" style="align-self:center">pick up to three runs; the first is the reference</span></div>
    <div class="cmp-cols">${cols.map(({ k, s }, i) => { const d = s.mean - cols[0].s.mean; return `<div class="panel cmpcard">
      <h4>${i ? "" : `<span class="tag">Reference</span> `}${esc(caseName(k))}</h4>
      <div class="stat" style="color:${ramp(safeT(s.mean))}">${s.mean.toFixed(0)}<small>h safe, block mean</small></div>
      <p class="sub">${i ? `<b class="${d >= 0 ? "up" : "dn"}">${d > 0 ? "+" : ""}${d.toFixed(1)} h</b> against the reference · ` : ""}${s.min}–${s.max} h · worst ${esc(flatName(s.worst))}</p>
      ${miniElevSvg(k, i ? base : null)}
      ${i ? `<p class="note">Numbers: change in safe hours per flat (· = same).</p>` : `<p class="note">Numbers: safe hours per flat, of 168.</p>`}
      <h4 class="cmp-plan-h">Plan · ${esc(flatName(S.flat))}</h4>
      <div class="uplan cmp-plan">${unitPlanSvg(k, { compare: true, base: i ? base : null })}</div>
      <p class="note">${cmpNote(k, i ? base : null)}</p></div>`; }).join("")}</div>
    <div class="lramp" style="max-width:320px;margin-top:12px"><span>60 h</span><i style="background:linear-gradient(90deg,#800026,#e31a1c,#fd8d3c,#feb24c,#ffffcc)"></i><span>168 h safe</span></div>
    <p class="note" style="margin-top:10px">Block results from python scripts/simulate/run_block.py (EnergyPlus, 24 flats side by side, calibrated airflow network), flats without AC. Click a flat to open it in the model.</p></div>`;
  cmpQueue();
}

// ---------------- Validation: model against measured homes ----------------
function renderValidation(){
  if (S.vtab === "tools") return renderCrosscheck();
  if (!D.validation){ $("main").innerHTML = `<div class="boot"><p class="note">Reading the monitored homes…</p></div>`; loadValidation().then(() => S.view === "validation" && render()).catch(e => toast(e.message)); return; }
  const V = D.validation, cities = Object.keys(V.cities), city = S.vcity && V.cities[S.vcity] ? S.vcity : (cities.includes("Dhaka") ? "Dhaka" : cities[0]);
  const homes = V.homes.filter(x => x.city === city), home = homes.find(x => x.logger === S.vhome) || homes[0], C = V.cities[city], g = V.guideline;
  const pass = x => x.cv_rmse_pct <= g.cv_rmse_pct_max && Math.abs(x.nmbe_pct) <= g.nmbe_pct_max;
  // scatter: every home of the city
  const scatter = () => {
  const W6 = cw(6), pts = homes.flatMap(x => x.scatter), lo = Math.floor(Math.min(...pts.flat())), hi = Math.ceil(Math.max(...pts.flat()));
  const P = v => 40 + (v - lo) / (hi - lo) * (W6 - 60), Q = v => CH - 30 - (v - lo) / (hi - lo) * (CH - 50);
  let sc = `<polygon points="${P(lo)},${Q(lo + 1)} ${P(hi - 1)},${Q(hi)} ${P(hi)},${Q(hi)} ${P(hi)},${Q(hi - 1)} ${P(lo + 1)},${Q(lo)} ${P(lo)},${Q(lo)}" fill="#34d399" opacity=".08"/><line x1="${P(lo)}" y1="${Q(lo)}" x2="${P(hi)}" y2="${Q(hi)}" stroke="var(--viz-text-2)" stroke-dasharray="4 4"/>`;
  for (let v = lo; v <= hi; v += 2) sc += `<text x="${P(v)}" y="${CH - 14}" text-anchor="middle" font-size="10" fill="var(--viz-text-2)" font-family="inherit">${v}</text><text x="34" y="${Q(v) + 3}" text-anchor="end" font-size="10" fill="var(--viz-text-2)" font-family="inherit">${v}</text>`;
  homes.forEach(x => x.scatter.forEach(([m, s]) => sc += `<circle cx="${P(m).toFixed(1)}" cy="${Q(s).toFixed(1)}" r="${x === home ? 2.6 : 1.8}" fill="${x === home ? "#ef6a4d" : "var(--viz-s1)"}" opacity="${x === home ? .9 : .35}"/>`));
  sc += `<text x="${W6 - 20}" y="${CH - 2}" text-anchor="end" font-size="10.5" fill="var(--viz-text-2)" font-family="Inter">measured °C →</text><text x="44" y="12" font-size="10.5" fill="var(--viz-text-2)" font-family="Inter">↑ modelled °C</text>`;
    return `<svg viewBox="0 0 ${W6} ${CH}" role="img" aria-label="Scatter of modelled against measured">${sc}</svg>`;
  };
  // daily profile of the picked home
  const pr = home.profile, prof = lines([{ v: pr.t_out, c: "var(--viz-context)", dash: true, label: "Outdoor" }, { v: pr.t_meas, c: "var(--viz-s1)", label: "Measured indoor" }, { v: pr.t_sim, c: "var(--viz-s2)", label: "Modelled indoor" }],
    { w: cw(6), h: CH, unit: "°C", xTicks: [0, 6, 12, 18, 23].map(i => ({ at: i + 0.5, center: true, label: `${String(i).padStart(2, "0")}:00` })), xLabel: i => `${String(i).padStart(2, "0")}:00, average day` });
  // time series
  const se = home.series, ts = lines([{ v: se.t_out, c: "var(--viz-context)", dash: true, label: "Outdoor" }, { v: se.t_meas, c: "var(--viz-s1)", label: "Measured indoor" }, { v: se.t_sim, c: "var(--viz-s2)", label: "Modelled indoor" }], { w: cw(12), h: CH, noDates: true, unit: "°C",
    lo: Math.floor(Math.min(...se.t_out, ...se.t_meas, ...se.t_sim)) - 1, hi: Math.ceil(Math.max(...se.t_out, ...se.t_meas, ...se.t_sim)) + 1 });
  const kpi = (lab, v, unit, ok, note) => `<div class="panel s3"><h4>${lab}</h4><div class="stat ${ok === undefined ? "" : ok ? "ok-t" : "bad-t"}">${v}<small>${unit}</small></div><p class="sub">${note}</p></div>`;
  const ev = V.evening && V.evening.groups && V.evening.groups[city];
  $("main").innerHTML = `<div class="page">${valTabs()}
    <div class="vars"><div class="field"><label>Monitored homes</label><div class="seg" role="group">${cities.map(c => `<button class="${c === city ? "on" : ""}" data-vcity="${c}">${c} · ${V.cities[c].homes} homes</button>`).join("")}</div></div>
      <p class="note" style="max-width:720px;margin:0">Indoor air temperature modelled hour by hour for real homes with temperature loggers (Tasgaonkar et al. 2022). Series from scripts/checks/check_evening.py${V.evening && V.evening.settings ? ` (internal mass ${V.evening.settings.internal_mass_m2} m², appliances ${V.evening.settings.appliances_peak_w} W, leakage ${V.evening.settings.wall_leakage_cm2_per_m2} cm²/m²)` : ""}; the adopted fit gives ${V.fit ? V.fit.check_rmse_c : "–"} °C on the Dhaka check months. ${city === "Dhaka" ? "Dhaka is where the settings were fitted (May–June) and checked (July–August)." : "Delhi was not used for fitting: the Dhaka settings, applied blind."}</p></div>
    <div class="grid">
      ${kpi("Hourly error (RMSE)", C.rmse_c, "°C", undefined, `${C.hours.toLocaleString("en-IN")} hours, ${C.homes} homes · mean bias ${C.bias_c > 0 ? "+" : ""}${C.bias_c} °C`)}
      ${kpi("CV(RMSE)", C.cv_rmse_pct, "%", C.cv_rmse_pct <= g.cv_rmse_pct_max, `${g.name}: at most ${g.cv_rmse_pct_max} %`)}
      ${kpi("NMBE", C.nmbe_pct, "%", Math.abs(C.nmbe_pct) <= g.nmbe_pct_max, `within ±${g.nmbe_pct_max} % to pass`)}
      ${kpi("Hours within 1 °C", Math.round(C.within_1c * 100), "%", undefined, `R² ${C.r2} · the power-cut hour: ${ev ? `error ${ev.evening_err_c > 0 ? "+" : ""}${ev.evening_err_c} °C` : "–"}`)}
      <div class="panel s6"><h4>Modelled against measured, every home · shaded: within 1 °C</h4>${fitChart(scatter)}${legendHtml([["var(--viz-s1)", `${city}, a sample of hours from each home`], ["#ef6a4d", `logger ${home.logger}`]])}</div>
      <div class="panel s6"><h4>Average day · logger ${home.logger}</h4><svg ${prof.attrs} viewBox="0 0 ${prof.W} ${prof.H}" role="img" aria-label="Average day">${prof.svg}</svg>${legendHtml([["var(--viz-s1)", "Measured indoor"], ["var(--viz-s2)", "Modelled indoor"], ["var(--viz-context)", "Outdoor", true]])}</div>
      <div class="panel s12"><h4>First ${Math.round(se.t_sim.length / 24)} days · logger ${home.logger}, from ${home.from}</h4><svg ${ts.attrs} viewBox="0 0 ${ts.W} ${ts.H}" role="img" aria-label="Time series">${ts.svg}</svg>${legendHtml([["var(--viz-s1)", "Measured indoor"], ["var(--viz-s2)", "Modelled indoor"], ["var(--viz-context)", "Outdoor", true]])}</div>
      <div class="panel s12"><h4>Each home · click a row</h4><div style="overflow-x:auto"><table><tr><th>Logger</th><th>From – to</th><th>Hours</th><th>RMSE</th><th>Bias</th><th>CV(RMSE)</th><th>NMBE</th><th>R²</th><th>Guideline 14</th></tr>
        ${homes.map(x => `<tr class="${x === home ? "on" : ""}" data-vhome="${x.logger}" style="cursor:pointer"><td class="n">${x.logger}</td><td class="n">${x.from} – ${x.to}</td><td class="n">${x.hours}</td><td class="n">${x.rmse_c} °C</td><td class="n">${x.bias_c > 0 ? "+" : ""}${x.bias_c}</td><td class="n">${x.cv_rmse_pct} %</td><td class="n">${x.nmbe_pct} %</td><td class="n">${x.r2 ?? "–"}</td><td class="${pass(x) ? "ok-t" : "bad-t"}">${pass(x) ? "✓ pass" : "✗"}</td></tr>`).join("")}</table></div>
        <p class="note">ASHRAE Guideline 14 was written for energy use; applied here to hourly indoor temperature, as is common in overheating studies. It is a sanity check, not proof: the error that matters for OASIS is near 41 °C felt heat, in Chennai, on top floors, during power cuts. The hourly series come from scripts/checks/check_evening.py; the fitted settings from scripts/calibration/calibrate_homes.py --airflow afn.</p></div>
    </div></div>`;
}
// ---------------- Validation: OASIS against other tools and published references ----------------
function renderCrosscheck(){
  if (!D.crosscheck){ $("main").innerHTML = `<div class="page">${valTabs()}<p class="note">Reading the cross-checks…</p></div>`;
    loadCrosscheck().then(() => S.view === "validation" && render()).catch(e => { $("main").innerHTML = `<div class="page">${valTabs()}<p class="note">${esc(e.message)}</p></div>`; }); return; }
  const X = D.crosscheck, R = X.room, c = X.climate, h = X.heat_index, o = X.outdoor, b = R.cases.baseline;
  const sgn = v => `${v > 0 ? "+" : ""}${v}`;
  const card = (lab, v, unit, ok, note) => `<div class="panel s3"><h4>${lab}</h4><div class="stat ${ok === undefined ? "" : ok ? "ok-t" : "bad-t"}">${v}<small>${unit}</small></div><p class="sub">${note}</p></div>`;
  const hy = b.hourly, all = [...hy.energyplus, ...hy.iso_5r1c, ...hy.outdoor];
  const ts = lines([{ v: hy.outdoor, c: "var(--viz-context)", dash: true, label: "Outdoor" }, { v: hy.energyplus, c: "var(--viz-s2)", label: "EnergyPlus (OASIS)" }, { v: hy.iso_5r1c, c: "var(--viz-s1)", label: "ISO 13790 5R1C" }],
    { w: cw(8), h: CH, unit: "°C", lo: Math.floor(Math.min(...all)) - 1, hi: Math.ceil(Math.max(...all)) + 1 });
  const names = { cool_roof: "White roof", roof_insul: "Roof insulation", shading: "Window overhangs" };
  const ch = R.change_vs_baseline, ks = Object.keys(ch.energyplus);
  const changes = `<table><tr><th>Change</th><th>EnergyPlus</th><th>ISO 5R1C</th></tr>${ks.map(k => `<tr><td>${names[k] || k}</td><td class="n">${sgn(ch.energyplus[k].mean_c)} °C · ${sgn(ch.energyplus[k].safe_hours)} h</td><td class="n">${sgn(ch.iso_5r1c[k].mean_c)} °C · ${sgn(ch.iso_5r1c[k].safe_hours)} h</td></tr>`).join("")}</table>
    <p class="sub" style="margin-top:8px">${R.same_order ? "✓ Same order of the changes in both models" : "✗ The two models order the changes differently"} (by the week's mean room temperature).</p>`;
  const cell = r => r ? `<td class="n">${r.oasis} <span class="${Math.abs(r.diff) <= .5 ? "ok-t" : "bad-t"}">(${sgn(r.diff)})</span></td>` : `<td></td>`;
  const qty = c.rows ? [...new Set(c.rows.map(r => r.item.replace(/^[\d.]+% /, "")))] : [];
  const climRows = c.rows ? `<table><tr><th>Cooling design value · OASIS (minus Handbook), °C</th><th>0.4 %</th><th>1 %</th><th>2 %</th></tr>${qty.map(q => `<tr><td>${q}</td>${q === "mean annual maximum" ? cell(c.rows.find(r => r.item === q)) + "<td></td><td></td>" : ["0.4%", "1%", "2%"].map(p => cell(c.rows.find(r => r.item === `${p} ${q}`))).join("")}</tr>`).join("")}</table>` : `<p class="note">${esc(c.status || "")}</p>`;
  const ut = o.by_hour ? `<table><tr><th>Hour</th><th>SOLWEIG</th><th>pythermal&shy;comfort</th><th>95 % within</th></tr>${o.by_hour.map(x => `<tr><td class="n">${String(x.hour).padStart(2, "0")}:00</td><td class="n">${x.mean_solweig_c}</td><td class="n">${x.mean_pythermalcomfort_c}</td><td class="n">${x.p95_abs_diff_c} °C</td></tr>`).join("")}</table>` : `<p class="note">${esc(o.status || "")}</p>`;
  const maxP95 = o.by_hour ? Math.max(...o.by_hour.map(x => x.p95_abs_diff_c)) : null;
  const sv = o.solweig_vs_screening;
  $("main").innerHTML = `<div class="page">${valTabs()}
    <p class="note" style="max-width:780px;margin:0 0 12px">Each part of OASIS run against an independent tool or a published reference with the same inputs (inter-model comparison, as in ASHRAE Standard 140). It shows whether OASIS computes what it says it computes; the measured homes show whether that is what happens in a real home. From python scripts/checks/run_crosscheck.py, ${esc(X.made.replace("T", " "))}.</p>
    <div class="grid">
      ${card("Room · EnergyPlus vs ISO 5R1C", b.rmse_c, "°C RMSE", b.rmse_c <= 1.0, `baseline week, hourly · mean ${sgn(b.mean_diff_c)} °C (5R1C − E+)`)}
      ${card("Ranking of the changes", R.same_order ? "Same" : "Differs", "", R.same_order, "white roof, insulation, overhangs in both models")}
      ${card("Climate · vs ASHRAE Handbook", c.mean_abs_diff_c ?? "–", "°C mean |diff|", c.mean_abs_diff_c !== undefined ? c.mean_abs_diff_c <= 0.5 : undefined, c.rows ? `${c.within_0_5_c} of ${c.n} design values within 0.5 °C` : "")}
      ${card("Street UTCI · vs pythermalcomfort", maxP95 ?? "–", "°C", maxP95 !== null ? maxP95 <= 0.2 : undefined, "95 % of 2 m cells within, at every map hour")}
      <div class="panel s8"><h4>Room air, recorded heatwave week · baseline (top floor, windows open)</h4><svg ${ts.attrs} viewBox="0 0 ${ts.W} ${ts.H}" role="img" aria-label="EnergyPlus and ISO 5R1C room temperature">${ts.svg}</svg>
        ${legendHtml([["var(--viz-s2)", `EnergyPlus (OASIS) · ${b.energyplus.safe_hours} h safe`], ["var(--viz-s1)", `ISO 13790 5R1C · ${b.iso_5r1c.safe_hours} h safe`], ["var(--viz-context)", "Outdoor", true]])}
        <p class="note">Same weather, geometry, constructions, internal gains and air change rate (from the EnergyPlus airflow model). The 5R1C computes its own sunlight (isotropic sky) and heat flows. Peaks: E+ ${b.energyplus.max_c} °C, 5R1C ${b.iso_5r1c.max_c} °C. The safe-hours count moves a lot for a small shift because many hours sit near 41 °C felt: read the ${b.energyplus.safe_hours}–${b.iso_5r1c.safe_hours} h spread as the model-form uncertainty of the count.</p></div>
      <div class="panel s4 duo"><div><h4>Each design change · against the baseline</h4>${changes}</div>
        <div><h4>Outdoor heat · SOLWEIG-GPU's UTCI step</h4>${ut}
        <p class="note">${esc(o.note || "")}${sv ? ` Mean UTCI at ${sv.hottest_hour}:00: SOLWEIG (wind field) ${sv.solweig_mean_utci_c} °C, OASIS screening model ${sv.screening_mean_utci_c ?? "–"} °C.` : ""}</p></div></div>
      <div class="panel s12"><h4>Climate · OASIS station analysis vs ASHRAE Handbook 2025</h4>${climRows}
        <p class="note">OASIS: ${esc(c.oasis || "")}. Handbook: Chennai airport, WMO 432790, from the TMYx file header. Green: within 0.5 °C.</p></div>
      <div class="panel s12"><h4>Felt heat · the formula behind safe hours</h4>
        <p class="sub">OASIS's NWS heat index against pythermalcomfort's own code for the same formula: largest gap <b>${h.vs_pythermalcomfort_rothfusz.max_abs_diff_c} °C</b>, same safe / not safe verdict in <b>${(h.vs_pythermalcomfort_rothfusz.same_verdict_share * 100).toFixed(1)} %</b> of ${h.points.toLocaleString("en-IN")} points (${esc(h.grid)}). Against the extended heat index (Lu &amp; Romps 2022), a different model of the body: ${h.vs_extended_lu_romps.mean_abs_diff_near_limit_c} °C apart on average near the 41 °C limit, same verdict in ${(h.vs_extended_lu_romps.same_verdict_share_near_limit * 100).toFixed(0)} % of those points.</p></div>
      ${X.bestest ? `<div class="panel s12"><h4>ASHRAE Standard 140 · BESTEST free-floating cases, built by OASIS</h4>
        <table><tr><th>Case</th><th>Output</th><th>Six programs (Annex B8)</th><th>OASIS, standard's settings</th><th>OASIS, flats' settings</th></tr>${
          ["600FF", "900FF", "650FF", "950FF"].filter(cs => X.bestest.rows.some(x => x.case === cs)).flatMap(cs => ["max", "min", "mean"].map(op => { const r = m => X.bestest.rows.find(x => x.case === cs && x.output === op && x.settings === m);
            const td = x => `<td class="n"><span class="${x.inside ? "ok-t" : "bad-t"}">${x.oasis_c.toFixed(1)}</span>${x.inside ? "" : ` (+${x.outside_by_c})`}</td>`;
            return `<tr><td>${{ "600FF": "600FF light", "900FF": "900FF heavy", "650FF": "650FF light + night vent", "950FF": "950FF heavy + night vent" }[cs]}</td><td>${{ max: "Highest", min: "Lowest", mean: "Mean" }[op]} °C</td><td class="n">${r("spec").ref_low_c.toFixed(1)} to ${r("spec").ref_high_c.toFixed(1)}</td>${td(r("spec"))}${td(r("oasis"))}</tr>`; })).join("")}</table>
        <p class="note">${X.bestest.inside_spec} of ${X.bestest.n} inside the range with the standard's settings, ${X.bestest.inside_oasis} of ${X.bestest.n} with the flats'. ${esc(X.bestest.note)} ${esc(X.bestest.reference)}.</p></div>` : ""}
      ${dayPanel(X.daylight)}${bodyPanel(X.body)}
      <div class="panel s12"><h4>Not yet compared</h4><p class="sub">Airflow between rooms against NIST CONTAM · the Chennai flat in a second engine (ESP-r, IDA ICE or TRNSYS) · SOLWEIG's radiation against ENVI-met or measured globe temperature · indoor air against loggers in Chennai flats (the field protocol in docs/field_protocol.md; python scripts/checks/run_field_check.py scores the logs).</p></div>
    </div></div>`;
}
// 6 daylight: OASIS's Radiance pipeline against exact sky components (oasis/crosscheck_daylight.py)
function dayPanel(d){
  if (!d) return "";
  if (!d.rows) return `<div class="panel s6"><h4>Daylight · Radiance against exact answers</h4><p class="note">${esc(d.status || "")}</p></div>`;
  const rows = d.rows.filter(r => r.sky === "overcast"), dist = r => r.case === "roof" ? `${(r.x_m - 3).toFixed(1)} m off centre` : `${r.y_m.toFixed(1)} m from window`;
  return `<div class="panel s6"><h4>Daylight · OASIS's Radiance against exact answers</h4>
    <p class="sub">Daylight factor through an opening in a black room, so every lux comes straight from the sky: mean gap <b>${d.mean_abs_diff_pct_df_over_0_5} %</b> of the value (points with DF ≥ 0.5 %), largest <b>${d.max_abs_diff_df}</b> DF points, ${d.n} points, uniform and CIE overcast skies. Sun through a roof opening: floor-mean light ${d.sun.floor_mean_lux_radiance.toLocaleString("en-IN")} lux, exact ${d.sun.floor_mean_lux_exact.toLocaleString("en-IN")} (${d.sun.diff_pct > 0 ? "+" : ""}${d.sun.diff_pct} %).</p>
    <div style="overflow-x:auto"><table><tr><th>CIE overcast sky</th><th>Point</th><th>Radiance DF</th><th>Exact DF</th></tr>${rows.map(r => `<tr><td>${r.case === "roof" ? "Roof opening" : "Window"}</td><td class="n">${dist(r)}</td><td class="n">${r.df_radiance.toFixed(2)} %</td><td class="n">${r.df_exact.toFixed(2)} %</td></tr>`).join("")}</table></div>
    <p class="note">The Radiance side is OASIS's own pipeline (${esc(d.radiance)}); the exact side integrates the sky seen through the opening on a 400 × 400 grid (CIE 171:2006 test-case style). The sun's point values are not compared: the two-phase method spreads the sun over its sky patch (peak ${d.sun.peak_lux_radiance.toLocaleString("en-IN")} lux against ${d.sun.peak_lux_exact.toLocaleString("en-IN")} under an open sky), its known limit; the total light through the opening is kept.</p></div>`;
}
// 7 body: JOS-3 against ISO 7933 Predicted Heat Strain (oasis/crosscheck_body.py)
function bodyPanel(b){
  if (!b) return "";
  const w = b.week, h = w.hourly, p = b.person;
  const ch = lines([{ v: h.jos3, c: "var(--viz-s2)", label: "JOS-3 (OASIS)" }, { v: h.phs, c: "var(--viz-s1)", label: "ISO 7933 PHS" }],
    { w: cw(6), h: 200, unit: "°C", lo: 36.5, hi: Math.max(38.2, Math.ceil(Math.max(...h.jos3, ...h.phs) * 2) / 2) });
  const st = b.steady, airs = [...new Set(st.map(r => r.air_c))];
  const cell = (fan, rh, a) => { const r = st.find(x => x.fan === fan && x.rh_pct === rh && x.air_c === a); const hot = v => v >= 38 ? "bad-t" : "";
    return `<td class="n"><span class="${hot(r.jos3_core_c)}">${r.jos3_core_c.toFixed(1)}</span> / <span class="${hot(r.phs_rectal_c)}">${r.phs_rectal_c.toFixed(1)}</span></td>`; };
  return `<div class="panel s6"><h4>Body · JOS-3 against ISO 7933 Predicted Heat Strain</h4>
    <p class="sub">${esc(p.name)}, ${p.age}, seated, ${p.clothing_clo} clo, at home in the top-floor flat through the recorded heatwave week: core temperature ${w.rmse_c} °C apart (RMSE), highest ${w.max_jos3_c} °C (JOS-3) and ${w.max_phs_c} °C (PHS); hours at or over 38 °C: ${w.hours_over_38_jos3} and ${w.hours_over_38_phs}.</p>
    <svg ${ch.attrs} viewBox="0 0 ${ch.W} ${ch.H}" role="img" aria-label="Core temperature, JOS-3 and PHS">${ch.svg}</svg>${legendHtml([["var(--viz-s2)", "JOS-3 (OASIS), pelvis core"], ["var(--viz-s1)", "ISO 7933 PHS, rectal"]])}
    <div style="overflow-x:auto;margin-top:10px"><table><tr><th>4 h in a still room, core °C<br>JOS-3 / PHS</th>${airs.map(a => `<th>${a} °C</th>`).join("")}</tr>
      ${[["fan on", 50], ["fan on", 75], ["fan off", 50], ["fan off", 75]].map(([f, rh]) => `<tr><td>${f}, ${rh} % RH</td>${airs.map(a => cell(f, rh, a)).join("")}</tr>`).join("")}</table></div>
    <p class="note">Same safe / over 38 °C verdict in ${b.steady_same_verdict} of ${b.steady_n} steady rooms (radiant = air + 2 °C). Where it is hot and humid (39 °C and over at 75 %), PHS warms faster than JOS-3: it is an occupational standard fitted to working men, and conservative. Red: at or over 38 °C (ISO 7933's limit). PHS is chained hour by hour (core, skin and sweat state carried over) with JOS-3's own metabolic rate.</p></div>`;
}
const valTabs = () => `<div class="seg" role="group" aria-label="Validation" style="margin-bottom:12px"><button class="${S.vtab !== "tools" ? "on" : ""}" data-vtab="homes">Measured homes</button><button class="${S.vtab === "tools" ? "on" : ""}" data-vtab="tools">Other tools &amp; references</button></div>`;
document.addEventListener("click", e => {
  const el = e.target.closest("[data-vcity],[data-vhome],[data-vtab]"); if (!el) return;
  if (el.dataset.vtab){ S.vtab = el.dataset.vtab; return renderValidation(); }
  if (el.dataset.vcity){ S.vcity = el.dataset.vcity; S.vhome = null; }
  if (el.dataset.vhome) S.vhome = el.dataset.vhome;
  renderValidation();
});
