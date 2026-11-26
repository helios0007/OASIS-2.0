// OASIS 2.0 — step 5, Block: every flat of the block on every storey (run_block.py, /api/block).
// Canvas: the street elevation of the block, each flat coloured by its safe hours, and the
// electricity the block draws hour by hour. Sidebar: the case (weather, cut, backup, AC), the
// block's numbers, the checks against measured targets and where each input comes from.
// Uses app.js ($, esc, api, pad).

let blockData = null;
let bcase = { weather: "heatwave", cut: "evening", backup: "none", ac: false };
let bpick = null;                  // the flat clicked: "U3|2"

// OASIS 1.0's heat scale, cool (all hours safe) to hot (none safe)
const B_SCALE = ["#313695", "#74add1", "#fee090", "#f46d43", "#a50026"];
function bColour(share) {
  const t = Math.max(0, Math.min(1, 1 - share)) * (B_SCALE.length - 1), i = Math.min(Math.floor(t), B_SCALE.length - 2);
  const mix = (a, b, f) => Math.round(a + (b - a) * f);
  const hex = c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16));
  const [a, b] = [hex(B_SCALE[i]), hex(B_SCALE[i + 1])], f = t - i;
  return `rgb(${mix(a[0], b[0], f)},${mix(a[1], b[1], f)},${mix(a[2], b[2], f)})`;
}

async function blockShown() {
  if (!blockData) {
    try { blockData = await api("/api/block"); }
    catch (_) { $("b-empty").hidden = false; document.querySelector(".b-canvas").hidden = true; $("b-side").innerHTML = ""; return; }
    $("b-empty").hidden = true; document.querySelector(".b-canvas").hidden = false;
  }
  renderBlock();
}

const bWeathers = () => Object.entries(blockData.summary.weathers);
const bCutsFor = w => w.startsWith("heatwave_ac") ? ["none", "evening", "grid"] : Object.keys(blockData.summary.cuts);
const bShareTag = w => w.startsWith("heatwave_ac") ? w.split("_")[1] : `ac${Math.round(blockData.summary.shares.ac_today * 100)}`;
const bCutLabel = k => k === "none" ? "None" : k === "grid" ? "Grid fails" : blockData.summary.cuts[k].replace("Cut ", "");
// hours of the cut in the scored week: fixed every day, or the transformer's own outages (oasis/grid.py)
function bCutHours(w, cut, n) {
  if (cut === "none") return [];
  if (cut === "grid") return blockData.summary.grid?.cases?.[w]?.cut_hours || [];
  const daily = { evening: [20], overload: [21, 22, 23] }[cut] || [];
  return [...Array(n).keys()].filter(i => daily.includes(i % 24));
}
const bRows = () => blockData.flats.filter(r => r.weather === bcase.weather && r.cut === bcase.cut
  && r.backup === (bcase.cut === "none" ? "none" : bcase.backup) && !!r.ac === bcase.ac);
const bShort = w => w === "normal" ? "Normal week" : w === "heatwave" ? "Heatwave" : `Heatwave + AC heat ${w.split("_ac")[1]} %`;

function bSeg(name, options, value) {
  return `<div class="b-seg" role="radiogroup" data-name="${name}">${options.map(([v, l]) =>
    `<button type="button" role="radio" aria-checked="${v === value}" data-v="${v}">${esc(l)}</button>`).join("")}</div>`;
}

function renderBlock() {
  const S = blockData.summary;
  if (!bCutsFor(bcase.weather).includes(bcase.cut)) bcase.cut = "grid";
  const rows = bRows(), hours = rows[0]?.hours_total || 168;
  $("b-title").textContent = `Sengulam Colony block · G+${S.storeys - 1} · ${S.flats} flats`;
  $("b-sub").textContent = ` · ${S.weathers[bcase.weather]} · ${bcase.cut === "grid" ? "cut when the transformer fails" : S.cuts[bcase.cut]}${bcase.cut !== "none" ? " · " + S.backups[bcase.backup].toLowerCase() : ""}${bcase.ac ? " · flats with AC" : ""}`;
  $("b-count").textContent = `${S.flats} flats`;
  renderElevation(rows, hours);
  renderDemand();
  renderBlockSide(rows, hours);
}

// ---------------------------------------------------------------- the elevation
function renderElevation(rows, hours) {
  const S = blockData.summary, units = blockData.units, ns = S.storeys;
  const W = 29.7, FL = 3.0, PL = 0.45, PAR = 1.0, k = 30;            // m -> px
  const w = W * k, h = (PL + ns * FL + PAR) * k + 30;
  const y = s => h - 30 - (PL + s * FL) * k;                          // top of storey s (1 = ground)
  let g = `<line class="b-ground" x1="-20" x2="${w + 20}" y1="${h - 30}" y2="${h - 30}"/>`;
  g += `<rect class="b-plinth" x="0" y="${h - 30 - PL * k}" width="${w}" height="${PL * k}"/>`;
  g += `<rect class="b-parapet" x="0" y="${y(ns) - PAR * k}" width="${w}" height="${PAR * k}"/>`;
  const byKey = Object.fromEntries(rows.map(r => [`${r.unit}|${r.storey}`, r]));
  units.forEach((u, i) => {
    const coreLeft = i % 2 === 1, x0 = u.x0 * k, x1 = u.x1 * k, core = 1.25 * k;
    const fx0 = coreLeft ? x0 + core : x0, fx1 = coreLeft ? x1 : x1 - core;
    g += `<rect class="b-core" x="${coreLeft ? x0 : x1 - core}" y="${y(ns)}" width="${core}" height="${ns * FL * k}"/>`;
    for (let s = 1; s <= ns; s++) {
      const r = byKey[`${u.id}|${s}`];
      if (!r) continue;
      const share = r.safe_hours / hours, picked = bpick === `${u.id}|${s}`;
      g += `<g class="b-flat${picked ? " on" : ""}" data-k="${u.id}|${s}" tabindex="0">
        <rect x="${fx0 + 2}" y="${y(s) + 2}" width="${fx1 - fx0 - 4}" height="${FL * k - 4}" rx="4" fill="${bColour(share)}"/>
        <rect class="b-win" x="${(fx0 + fx1) / 2 - 14}" y="${y(s) + FL * k * 0.3}" width="28" height="${FL * k * 0.36}" rx="2"/>
        <text x="${(fx0 + fx1) / 2}" y="${y(s) + FL * k * 0.24}" class="b-num">${r.safe_hours}</text>
        <text x="${(fx0 + fx1) / 2}" y="${y(s) + FL * k - 9}" class="b-lab">${u.id} · ${s === ns ? "top" : s === 1 ? "ground" : "storey " + s}</text></g>`;
    }
  });
  $("b-elev").innerHTML = `<svg viewBox="-30 0 ${w + 60} ${h}" preserveAspectRatio="xMidYMid meet">${g}</svg>`;
  $("b-key").innerHTML = `<span>Safe hours of ${hours}</span><i style="background:linear-gradient(90deg, ${B_SCALE.slice().reverse().join(",")})"></i>
    <span class="mono">0</span><span class="mono">${hours}</span><span class="muted">· the core between each pair of flats is the open stair</span>`;
  $("b-elev").querySelectorAll(".b-flat").forEach(el => {
    el.addEventListener("click", () => { bpick = el.dataset.k; renderBlock(); });
    el.addEventListener("pointermove", e => bTip(e, byKey[el.dataset.k], hours));
    el.addEventListener("pointerleave", () => { $("b-tip").hidden = true; });
  });
}

function bTip(e, r, hours) {
  const tip = $("b-tip"), box = document.querySelector(".b-canvas").getBoundingClientRect();
  tip.innerHTML = `<b>${r.unit} · storey ${r.storey}</b> <span class="muted">${esc(r.position)}</span>
    <div><span class="mono">${r.safe_hours}</span> of ${hours} h safe <span class="muted">(likely ${r.safe_hours_low}–${r.safe_hours_high})</span></div>
    <div>Nights: <span class="mono">${r.night_safe_hours}</span> safe hours · peak felt heat <span class="mono">${r.max_heat_index_c}</span> °C</div>
    <div>Heat dose <span class="mono">${Math.round(r.hazard_hours_ch).toLocaleString()}</span> °C·h</div>`;
  tip.hidden = false;
  tip.style.left = `${Math.min(e.clientX - box.left + 14, box.width - 250)}px`;
  tip.style.top = `${e.clientY - box.top + 14}px`;
}

// ---------------------------------------------------------------- the demand chart
function bDemandKey() {
  const D = blockData.demand, w = bcase.weather, k = `${w}|${bcase.cut}|${bShareTag(w)}`;
  return D[k] ? k : null;
}

function renderDemand() {
  const D = blockData.demand, key = bDemandKey(), S = blockData.summary;
  const today = `ac${Math.round(S.shares.ac_today * 100)}`;
  const lines = [];
  if (key) lines.push({ key, cls: "b-l-main", label: bShort(bcase.weather) });
  if (bcase.weather !== "normal" && D[`normal|${bcase.cut}|${today}`] && !bcase.weather.startsWith("heatwave_ac"))
    lines.push({ key: `normal|${bcase.cut}|${today}`, cls: "b-l-ref", label: "Normal week" });
  if (bcase.weather.startsWith("heatwave_ac") && D[`heatwave|${bcase.cut}|${today}`])
    lines.push({ key: `heatwave|${bcase.cut}|${today}`, cls: "b-l-ref", label: `Heatwave, AC in ${Math.round(S.shares.ac_today * 100)} % of flats` });
  const el = $("b-demand");
  if (!lines.length) { el.innerHTML = `<p class="muted sm">Not run for this case.</p>`; return; }
  const W = el.clientWidth || 800, H = 170, L = 40, R = 10, T = 10, B = 22;
  const n = D[lines[0].key].length, top = Math.max(...lines.flatMap(l => D[l.key])) * 1.1 || 1;
  const x = i => L + (i + 0.5) / n * (W - L - R), yv = v => T + (1 - v / top) * (H - T - B);
  let g = "";
  const cut = new Set(bCutHours(bcase.weather, bcase.cut, n));
  for (let i = 0; i < n; i++) if (cut.has(i)) g += `<rect class="cutband" x="${x(i) - (W - L - R) / n / 2}" y="${T}" width="${(W - L - R) / n}" height="${H - T - B}"/>`;
  for (let v = 0; v <= top; v += Math.max(1, Math.ceil(top / 4))) g += `<line class="grid" x1="${L}" x2="${W - R}" y1="${yv(v)}" y2="${yv(v)}"/><text x="${L - 6}" y="${yv(v) + 4}" text-anchor="end">${v}</text>`;
  for (let d = 0; d < n / 24; d++) g += `<text x="${x(d * 24)}" y="${H - 6}">day ${d + 1}</text>`;
  for (const l of lines) g += `<path class="${l.cls}" d="${D[l.key].map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${yv(v).toFixed(1)}`).join("")}"/>`;
  el.innerHTML = `<svg width="${W}" height="${H}">${g}<text x="${L}" y="${T + 2}" class="b-unit">kW</text></svg>
    <div class="legend">${lines.map(l => `<span><i class="${l.cls}"></i>${esc(l.label)}</span>`).join("")}<span><i class="cutband"></i>power cut</span></div>
    ${transformerSvg(W, n, x, cut)}`;
  $("b-demand-sub").textContent = ` · ${S.flats} flats, AC in ${bcase.weather.startsWith("heatwave_ac") ? bcase.weather.split("_ac")[1] : Math.round(S.shares.ac_today * 100)} % of them, inverters in ${Math.round(S.shares.inverter * 100)} %`;
}

// ---------------------------------------------------------------- the sidebar
function renderBlockSide(rows, hours) {
  const S = blockData.summary, R = S.results[bcase.weather]?.[bcase.cut], C = S.checks;
  const safe = rows.map(r => r.safe_hours), mean = safe.reduce((a, b) => a + b, 0) / (safe.length || 1);
  const worst = rows.reduce((a, b) => (b.safe_hours < a.safe_hours ? b : a), rows[0] || {});
  const best = rows.reduce((a, b) => (b.safe_hours > a.safe_hours ? b : a), rows[0] || {});
  const pick = bpick && rows.find(r => `${r.unit}|${r.storey}` === bpick);
  const ring = Math.round(mean / hours * 100), Cc = 2 * Math.PI * 28;
  const dk = bDemandKey(), d = dk ? blockData.demand[dk] : null;
  const peak = d ? Math.max(...d) : null, peakAt = d ? d.indexOf(peak) % 24 : null;
  const street = bcase.weather.startsWith("heatwave_ac") ? S.street_air[bcase.weather.split("_")[1]] : null;
  const chk = (label, model, target, status, ok) => `<tr><td>${label}</td><td class="mono">${model}</td><td class="mono">${target}</td>
    <td><span class="tagline ${status.toLowerCase().split(" ")[0]}">${esc(status)}</span>${ok === undefined ? "" : ok ? " ✓" : " ✗"}</td></tr>`;
  const ac = C.ac, dm = C.demand;
  $("b-side").innerHTML = `
    <div class="b-sec">
      <h3 class="b-h">The case</h3>
      <label class="b-lbl">Weather</label>${bSeg("weather", bWeathers().map(([k]) => [k, bShort(k)]), bcase.weather)}
      <label class="b-lbl">Power cut</label>${bSeg("cut", bCutsFor(bcase.weather).map(k => [k, bCutLabel(k)]), bcase.cut)}
      <p class="muted sm">${bcase.cut === "grid" ? "From the load: the colony's transformer heats under the flats' draw in the street air and fails above a 140 °C hot spot; 3 h without power each time." : bcase.cut === "none" ? "" : "Fixed, every day: a stress case."}</p>
      ${bcase.cut !== "none" ? `<label class="b-lbl">Backup in the flat</label>${bSeg("backup", Object.entries(S.backups).map(([k, v]) => [k, v.split(" (")[0]]), bcase.backup)}` : ""}
      <label class="b-lbl">The flats</label>${bSeg("ac", [["0", "No AC (as most)"], ["1", "With a bedroom AC"]], bcase.ac ? "1" : "0")}
    </div>
    <div class="b-sec b-score">
      <svg viewBox="0 0 64 64" width="96" height="96" aria-hidden="true"><circle cx="32" cy="32" r="28" fill="none" stroke="var(--muted)" stroke-width="7"/>
        <circle cx="32" cy="32" r="28" fill="none" stroke="${bColour(mean / hours)}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${Cc.toFixed(1)}" stroke-dashoffset="${(Cc * (1 - mean / hours)).toFixed(1)}" transform="rotate(-90 32 32)"/>
        <text x="32" y="36" text-anchor="middle" font-size="12" font-weight="800" fill="currentColor">${ring}%</text></svg>
      <div><div class="b-big">${Math.round(mean)}<small> / ${hours} h safe</small></div>
        <p class="muted">mean of the ${rows.length} flats · ${Math.min(...safe)} to ${Math.max(...safe)} h</p>
        <p class="sm">Worst <b>${worst.unit} storey ${worst.storey}</b> (${worst.safe_hours} h), best <b>${best.unit} storey ${best.storey}</b> (${best.safe_hours} h)</p></div>
    </div>
    ${pick ? `<div class="b-sec b-pick"><h3 class="b-h">${pick.unit} · storey ${pick.storey} <span class="muted">${esc(pick.position)}</span></h3>
      <div class="stat-grid">
        <div class="stat-cell"><b>${pick.safe_hours}</b><span>safe h</span></div>
        <div class="stat-cell"><b>${pick.night_safe_hours}</b><span>safe night h</span></div>
        <div class="stat-cell"><b>${pick.max_heat_index_c}</b><span>peak felt °C</span></div>
        <div class="stat-cell"><b>${Math.round(pick.hazard_hours_ch).toLocaleString()}</b><span>dose °C·h</span></div></div></div>` : ""}
    ${R && !bcase.ac ? `<div class="b-sec"><h3 class="b-h">The colony as it is</h3>
      <p class="sm">With AC in ${Math.round(S.shares.ac_today * 100)} % of flats${bcase.cut !== "none" ? ` and inverters in ${Math.round(S.shares.inverter * 100)} %` : ""}, a flat can expect
      <b class="mono">${R.expected_mean}</b> safe hours (no-AC flats alone: ${R.no_ac_mean}).</p></div>` : ""}
    <div class="b-sec"><h3 class="b-h">Electricity</h3>
      <div class="stat-grid">
        <div class="stat-cell"><b>${peak !== null ? peak.toFixed(1) : "–"}</b><span>block peak kW</span></div>
        <div class="stat-cell"><b>${peakAt !== null ? pad(peakAt) + ":00" : "–"}</b><span>peak hour</span></div>
        <div class="stat-cell"><b>${d ? (d.reduce((a, b) => a + b, 0) / S.flats / (d.length / 24) * 30).toFixed(0) : "–"}</b><span>kWh a flat a month</span></div>
        <div class="stat-cell"><b>${d ? (d.reduce((a, b) => a + b, 0) / d.length / peak).toFixed(2) : "–"}</b><span>load factor</span></div></div>
      ${street ? `<p class="sm" style="margin-top:10px">The AC units of ${Math.round(street.ac_share * 100)} % of flats warm the street air by <b class="mono">${street.night_c >= 0 ? "+" : ""}${street.night_c}</b> °C at night (up to ${street.max_c >= 0 ? "+" : ""}${street.max_c}). Urban Weather Generator, ${esc(S.street_air_site.name)} form, ${S.street_air_site.flats_per_hectare} flats a hectare.</p>` : ""}
    </div>
    <div class="b-sec"><h3 class="b-h">Checks against measured targets</h3>
      <table class="b-checks"><thead><tr><th></th><th>Model</th><th>Target</th><th></th></tr></thead><tbody>
        ${chk("Flat without AC, kWh a month", C.flat_kwh_month_model, C.flat_kwh_month_reported, "Reported", Math.abs(C.flat_kwh_month_model - C.flat_kwh_month_reported) < 5)}
        ${chk("AC draw while running, kW", ac.mean_draw_running_kw, ac.measured_draw_kw, "Measured", Math.abs(ac.mean_draw_running_kw / ac.measured_draw_kw - 1) < 0.2)}
        ${C.ac_typical_week_hours !== undefined ? chk("AC hours a night, typical May (fitted)", C.ac_typical_week_hours, "6.2", "Measured", Math.abs(C.ac_typical_week_hours - 6.2) < 0.3) : ""}
        ${chk("AC hours a night, heatwave", ac.hours_on_per_day, ac.measured_hours_per_day.join("–"), "Model", undefined)}
        ${chk("Peak per °C of night minimum (AC 4 %)", dm.peak_per_c_tmin_pct + " %", dm.reported_tn_pct_per_c + " %", "Measured TN", undefined)}
        ${dm.peak_per_c_tmin_pct_by_share ? Object.entries(dm.peak_per_c_tmin_pct_by_share).filter(([k]) => k !== "ac4").map(([k, v]) =>
          chk(`… with AC in ${k.slice(2)} % of flats`, v + " %", dm.reported_tn_pct_per_c + " %", "Measured TN", undefined)).join("") : ""}
        ${chk("Peak hour, heatwave", pad(dm.heatwave.peak_hour) + ":00", "22:00", "Reported", Math.abs(dm.heatwave.peak_hour - 22) <= 1)}
      </tbody></table>
      <p class="muted sm">Targets from the research report (Chennai grid demand and social data). The per-°C figure is for the whole state; its unit is still to be checked in the paper.</p>
    </div>
    ${loopHtml()}
    ${socialHtml()}
    <details class="b-sec"><summary class="b-h">Inputs and where they come from</summary>
      <ul class="b-inputs">${Object.entries(S.inputs.status).map(([k, v]) => `<li><span>${esc(k.replace(/_/g, " "))}</span><span class="muted">${esc(v)}</span></li>`).join("")}</ul>
      <p class="muted sm">AC: ${S.inputs.ac.rooms.join(", ")}, ${S.inputs.ac.setpoint_c} °C, ${pad(S.inputs.ac.hours[0])}:00–${pad((S.inputs.ac.hours.at(-1) + 1) % 24)}:00, COP ${S.inputs.ac.cop}, ${(S.inputs.ac.capacity_w / 3517).toFixed(1)} TR.</p>
    </details>`;
  $("b-side").querySelectorAll(".b-seg").forEach(seg => seg.addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    const name = seg.dataset.name;
    bcase[name] = name === "ac" ? b.dataset.v === "1" : b.dataset.v;
    renderBlock();
  }));
}

// The transformer under the load (oasis/grid.py): hot spot hour by hour, the 120 / 140 °C limits
function transformerSvg(W, n, x, cut) {
  const G = blockData.summary.grid?.cases?.[bcase.weather];
  if (!G || bcase.cut !== "grid") return "";
  const H = 120, T = 8, B = 20, th = G.hot_spot_c, top = Math.max(150, ...th) + 5, lo = Math.min(...th) - 5;
  const y = v => T + (1 - (v - lo) / (top - lo)) * (H - T - B);
  let g = "";
  for (let i = 0; i < n; i++) if (cut.has(i)) g += `<rect class="cutband" x="${x(i) - (W - 50) / n / 2}" y="${T}" width="${(W - 50) / n}" height="${H - T - B}"/>`;
  for (const [v, cls, lab] of [[blockData.summary.grid.limit_fail_c, "b-lim-fail", "fails"], [blockData.summary.grid.limit_risk_c, "b-lim-risk", "at risk"]])
    if (v < top && v > lo) g += `<line class="${cls}" x1="40" x2="${W - 10}" y1="${y(v)}" y2="${y(v)}"/><text x="${W - 12}" y="${y(v) - 3}" text-anchor="end">${v} °C ${lab}</text>`;
  g += `<path class="b-l-main" d="${th.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join("")}"/>`;
  return `<h4 class="b-h" style="margin-top:12px">Transformer hot spot <span class="muted">· up to ${G.max_hot_spot_c} °C, loading up to ${Math.round(G.max_loading * 100)} % · ${G.outage_hours} h without power</span></h4>
    <svg width="${W}" height="${H}">${g}<text x="40" y="${T + 8}" class="b-unit">°C</text></svg>`;
}

// Part 2 as a loop: AC share -> street air -> load -> transformer -> cut -> safe hours (run_block.py)
function loopHtml() {
  const L = blockData.summary.loop;
  if (!L) return "";
  const row = r => `<tr${r.weather === bcase.weather ? ' class="on"' : ""}><td class="mono">${Math.round(r.ac_share * 100)} %${r.weather === "heatwave" ? " <span class=\"muted\">(airport air)</span>" : ""}</td>
    <td class="mono">${r.street_night_c >= 0 ? "+" : ""}${r.street_night_c}</td><td class="mono">${r.ac_hours_per_night}</td>
    <td class="mono">${r.peak_kw_per_flat.toFixed(2)}</td><td class="mono">${Math.round(r.max_loading * 100)} %</td>
    <td class="mono">${r.max_hot_spot_c}</td><td class="mono">${r.outage_hours}</td>
    <td class="mono">${r.no_ac_safe_no_cut} → ${r.no_ac_safe_grid_cut}</td></tr>`;
  return `<div class="b-sec"><h3 class="b-h">The loop · AC → street heat → load → transformer → cut</h3>
    <table class="b-checks b-loop"><thead><tr><th>AC</th><th>Street °C</th><th>AC h</th><th>kW / flat</th><th>Load</th><th>Hot spot</th><th>Cut h</th><th>Safe h, no AC</th></tr></thead>
    <tbody>${L.map(row).join("")}</tbody></table>
    <p class="muted sm">Heatwave week. AC: share of flats with one; street: the AC heat's warming of the night air; AC h: hours a night the households run it (from the felt heat); load: transformer peak against its rating; cut h: hours without power from its failures; safe h: mean of the flats without AC or backup, no cut → this cut.</p></div>`;
}

// The social block (oasis/social.py): which factors have data, and the score once half the weight does
function socialHtml() {
  const so = blockData.social;
  if (!so) return "";
  const f = so.flats.find(x => `${x.unit}|${x.storey}` === bpick) || so.flats[0];
  const rows = Object.entries(so.factors).map(([k, v]) => {
    const st = so.status[k] || { status: "Pending" };
    return `<tr><td>${esc(v.label)}</td><td class="mono">${v.weight.toFixed(2)}</td>
      <td class="mono">${f.factors[k] !== undefined ? f.factors[k].toFixed(2) : "–"}</td>
      <td><span class="tagline ${st.status.toLowerCase()}" title="${esc(st.candidate || st.note || "")}">${esc(st.status)}</span></td></tr>`;
  }).join("");
  return `<div class="b-sec"><h3 class="b-h">Social block · 40 % of the index</h3>
    <table class="b-checks"><thead><tr><th>Factor</th><th>Weight</th><th>${bpick ? esc(f.unit + " s" + f.storey) : "Score"}</th><th></th></tr></thead><tbody>${rows}</tbody></table>
    <p class="muted sm">${f.score === null ? `Not scored yet: data for ${(f.weight_used / f.weight_total * 100).toFixed(0)} % of the weight (the stairs, from the model). No public data describe Sengulam; the survey or WorldPop / NFHS-5 fill the rest (hover a status for the source).` : `Score ${f.score.toFixed(2)} of 1, on ${(f.weight_used / f.weight_total * 100).toFixed(0)} % of the weight.`} Weights are a thesis proposal (OASIS 1.0 order, CEEW 2025 magnitudes).</p></div>`;
}

window.addEventListener("resize", () => { if (blockData && !$("block").hidden) renderDemand(); });
