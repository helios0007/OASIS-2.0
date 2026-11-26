// OASIS 2.0 — the Report step: every part of the board's pipeline side by side for the flat
// picked, with the climate diagrams on its plan, and the same report as a file to download
// (a standalone .html, which the browser can also print to PDF).
//
// Parts 1, 3 and 4 are the flat's own runs (steps.js stepRuns), Part 2 is the block analysis
// (run_block.py, /api/block), Part 5 the single changes of the Part 4 run (or Strategies).
// Nothing here is computed afresh except sums and counts of those results.
// Uses app.js ($, esc, api, result, HOURS, model, state, limit, pad), steps.js (stepRuns,
// stepOf, flat, siteName), plan_diagrams.js (planSvg, roomName) and block.js (blockData).

const R_RUNS = [["normal", 1, "Normal week", "#4575b4"], ["heatwave", 3, "Heatwave", "#f46d43"], ["test", 4, "Heatwave + cut", "#a50026"]];

// planSvg and the other helpers read the global result: draw with another run's for a moment
function withRun(res, fn) {
  const keep = result, keepH = HOURS;
  result = res; HOURS = res.heat_index.length;
  try { return fn(); } finally { result = keep; HOURS = keepH; }
}
const rRun = key => stepRuns[key]?.result || null;
const hottestHour = r => r.heat_index.indexOf(Math.max(...r.heat_index));

async function reportShown() {
  if (typeof blockData !== "undefined" && !blockData) {
    try { blockData = await api("/api/block"); } catch (_) { /* no block run: Part 2 shows as missing */ }
  }
  renderReport();
}

function renderReport() {
  $("r-page").innerHTML = reportBody(false);
  const n = R_RUNS.filter(([k]) => rRun(k)).length + (blockData ? 1 : 0) + (rChanges() ? 1 : 0);
  $("r-count").textContent = `${n} of 5 parts`;
  const missing = [...R_RUNS.filter(([k]) => !rRun(k)).map(([k, p, t]) => [k, p, t]), ...(blockData ? [] : [["block", 2, "Power cut & grid"]])];
  $("r-side").innerHTML = `
    <p class="sm">The report gathers the parts run so far for this flat. Each part's numbers come from its own simulation; the plans are the same diagrams as in each part.</p>
    ${missing.length ? `<p class="sm"><b>Still to run</b></p><div class="r-go">${missing.map(([k, p, t]) =>
      `<button type="button" class="btn btn-outline u-wide" data-go="${k}" style="margin-bottom:6px">Part ${p} · ${esc(t)}</button>`).join("")}</div>` : `<p class="sm">All parts have been run.</p>`}
    <button type="button" class="btn btn-primary u-wide" id="r-download" style="margin-top:10px">Download report (.html)</button>
    <button type="button" class="btn btn-outline u-wide" id="r-print" style="margin-top:6px">Print or save as PDF</button>
    <p class="hint sm muted" style="margin-top:8px">The file opens in any browser, works offline and prints on A4.</p>`;
}

function rChanges() {
  const r = rRun("improve") || rRun("test");
  return r?.changes?.length ? r : null;
}

// ---------------------------------------------------------------- the content (screen and file)
function reportBody(print) {
  const runs = R_RUNS.filter(([k]) => rRun(k));
  const any = runs[0] ? rRun(runs[0][0]) : result;
  const who = model?.unit ? `${model.unit.id}, storey ${state.storey || "?"} of ${flat.storeys}` : model?.report?.file || "Single room";
  const where = siteName() || OPT?.scenario?.city || "Chennai";
  const date = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const head = `<h2>OASIS 2.0 · ${esc(who)}</h2>
    <p class="r-lead">${esc(model?.report?.file || "")}${model?.report?.file ? " · " : ""}${esc(where)} · ${esc(date)}. Safe hour: felt heat (NWS heat index, with the fan's cooling while the power is on) below ${limit()} °C where the household is: the living room by day, the hottest bedroom at night.</p>`;
  if (!any) return head + `<p>No part has been run yet. Pick a flat in step 3 and open Part 1.</p>`;

  return head
    + rCards(print)
    + rCompare(runs)
    + rChart(runs, print)
    + rPlans(runs, print)
    + rPeople(runs)
    + rBlock()
    + rStrategies()
    + rDesign(any)
    + rBasis(any);
}

function rCards() {
  const card = (part, title, num, unit, note, ok = true) =>
    `<div class="r-part${ok ? "" : " missing"}"><span class="r-k">Part ${part} · ${esc(title)}</span><b class="r-num">${num}<small style="font-size:13px;font-weight:400"> ${unit}</small></b><span class="sm muted">${note}</span></div>`;
  const run = k => rRun(k)?.summary;
  const s1 = run("normal"), s3 = run("heatwave"), s4 = run("test");
  const b = blockData?.summary?.results?.heatwave?.evening;
  const ch = rChanges(), best = ch?.changes[0];
  return `<h3>The five parts</h3><div class="r-parts">
    ${card(1, "Normal", s1 ? s1.safe_hours : "–", s1 ? `of ${s1.hours_total} h safe` : "", s1 ? `peak felt ${s1.max_heat_index_c} °C` : "not run yet", !!s1)}
    ${card(2, "Power cut & grid", b ? b.no_ac_mean : "–", b ? `h safe, block mean` : "", b ? `heatwave + evening cut, 24 flats: ${b.no_ac_min}–${b.no_ac_max} h` : "not run yet", !!b)}
    ${card(3, "Heatwave", s3 ? s3.safe_hours : "–", s3 ? `of ${s3.hours_total} h safe` : "", s3 ? `peak felt ${s3.max_heat_index_c} °C` : "not run yet", !!s3)}
    ${card(4, "Heatwave + cut", s4 ? s4.safe_hours : "–", s4 ? `of ${s4.hours_total} h safe` : "", s4 ? `${s4.cut_hours_in_danger} cut hours unsafe` : "not run yet", !!s4)}
    ${card(5, "Strategies", best ? `+${best.safe_hours_gained}` : "–", best ? "h safe" : "", best ? `${esc(best.title)}: ${esc(best.label)}` : "not run yet", !!best)}
  </div>`;
}

function rCompare(runs) {
  if (!runs.length) return "";
  const rows = [
    ["Safe hours", s => `${s.safe_hours} of ${s.hours_total}`],
    ["Unsafe hours (felt ≥ 41 °C)", s => s.danger_hours],
    ["Unsafe hours during the power cut", s => s.cut_hours_in_danger],
    ["Peak felt heat", s => `${s.max_heat_index_c} °C`],
    ["Peak indoor air", s => `${s.max_indoor_temp_c} °C`],
    ["Mean indoor air", s => `${s.mean_indoor_temp_c} °C`],
    ["Degree-hours over 41 °C", s => s.degree_hours_over_limit],
    ["Heat dose (felt heat over 27 °C, summed)", s => `${Math.round(s.hazard_hours_ch).toLocaleString()} °C·h`],
  ];
  const scen = r => `${esc(r.scenario.period_label || "")}${r.scenario.cut_hours?.length ? ` · cut ${pad(r.scenario.cut_hours[0])}:00, ${r.scenario.cut_hours.length} h` : " · no cut"}`;
  return `<h3>The flat in each condition</h3>
    <table class="r-table"><thead><tr><th></th>${runs.map(([k, p, t]) => `<th>Part ${p} · ${esc(t)}</th>`).join("")}</tr></thead><tbody>
    <tr><td class="muted">Conditions</td>${runs.map(([k]) => `<td class="sm">${scen(rRun(k))}</td>`).join("")}</tr>
    ${rows.map(([label, f]) => `<tr><td>${esc(label)}</td>${runs.map(([k]) => `<td class="n">${f(rRun(k).summary)}</td>`).join("")}</tr>`).join("")}
    </tbody></table>`;
}

// Felt heat where the household is, hour by hour, one line per part
function rChart(runs, print) {
  if (!runs.length) return "";
  const W = 900, H = 240, L = 44, R = 12, T = 14, B = 28;
  const n = Math.max(...runs.map(([k]) => rRun(k).heat_index.length));
  const all = runs.flatMap(([k]) => rRun(k).heat_index);
  const lo = Math.floor(Math.min(25, ...all)), hi = Math.ceil(Math.max(limit() + 4, ...all));
  const x = h => L + (h / (n - 1)) * (W - L - R), y = v => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const ink = print ? "#374151" : "var(--muted-fg)", grid = print ? "#e5e7eb" : "var(--border)";
  const cutRun = rRun("test");
  const bands = cutRun ? cutRun.cut.map((c, h) => c ? `<rect x="${x(h).toFixed(1)}" y="${T}" width="${((W - L - R) / (n - 1)).toFixed(1)}" height="${H - T - B}" style="fill:${print ? "#111827" : "var(--fg)"};opacity:.08"/>` : "").join("") : "";
  const ticks = [];
  for (let v = Math.ceil(lo / 5) * 5; v <= hi; v += 5) ticks.push(`<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" style="stroke:${grid}"/><text x="${L - 6}" y="${y(v) + 4}" style="fill:${ink};font-size:11px;text-anchor:end">${v}</text>`);
  for (let d = 0; d * 24 < n; d++) ticks.push(`<text x="${x(d * 24 + 12)}" y="${H - 8}" style="fill:${ink};font-size:11px;text-anchor:middle">day ${d + 1}</text>`);
  const lines = runs.map(([k, , , col]) => `<polyline points="${rRun(k).heat_index.map((v, h) => `${x(h).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" style="fill:none;stroke:${col};stroke-width:1.6"/>`).join("");
  const lim = `<line x1="${L}" x2="${W - R}" y1="${y(limit())}" y2="${y(limit())}" style="stroke:${print ? "#111827" : "var(--fg)"};stroke-dasharray:5 4"/><text x="${W - R}" y="${y(limit()) - 5}" style="fill:${ink};font-size:11px;text-anchor:end">${limit()} °C safe limit</text>`;
  const key = runs.map(([, p, t, col]) => `<span style="margin-right:14px"><i style="display:inline-block;width:14px;height:3px;background:${col};vertical-align:middle;margin-right:5px"></i>Part ${p} · ${esc(t)}</span>`).join("")
    + (cutRun ? `<span><i style="display:inline-block;width:12px;height:10px;background:${print ? "#111827" : "var(--fg)"};opacity:.15;vertical-align:middle;margin-right:5px"></i>power cut (Part 4)</span>` : "");
  return `<h3>Felt heat where the household is, hour by hour <span class="muted" style="font-weight:400">°C</span></h3>
    <div class="r-figs" style="grid-template-columns:1fr"><figure><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Felt heat over the period for each part">${bands}${ticks.join("")}${lim}${lines}</svg>
    <figcaption>${key}</figcaption></figure></div>`;
}

// The plan diagrams of each part: hours unsafe in each room, and felt heat at the hottest hour
function rPlans(runs, print) {
  const plans = runs.filter(([k]) => rRun(k).unit?.geometry && !rRun(k).unit.single_room);
  if (!plans.length) return "";
  const figs = plans.flatMap(([k, p, t]) => {
    const r = rRun(k), hh = hottestHour(r);
    return withRun(r, () => [
      `<figure>${planSvg("over", 0, { print })}<figcaption>Part ${p} · ${esc(t)}: hours each room is at or above ${limit()} °C felt.</figcaption></figure>`,
      `<figure>${planSvg("felt", hh, { print })}<figcaption>Part ${p} · ${esc(t)}: felt heat in each room at the hottest hour (${esc(hourName(hh))}).</figcaption></figure>`,
    ]);
  });
  const last = plans[plans.length - 1], lr = rRun(last[0]);
  const extra = withRun(lr, () => {
    const h = hottestHour(lr), night = lr.heat_index.findIndex((_, i) => i % 24 === 2 && i >= 24 * 3);
    const out = [`<figure>${sectionSvg("felt", h, "x", { print })}<figcaption>Part ${last[1]}: section A–A at the hottest hour (${esc(hourName(h))}), the flat's storey among the block's, with the sun.</figcaption></figure>`,
      `<figure>${sectionSvg("felt", h, "y", { print })}<figcaption>Part ${last[1]}: section B–B at the same hour.</figcaption></figure>`,
      `<figure>${planSvg("radiant", h, { print })}<figcaption>Part ${last[1]}: radiant temperature at the hottest hour: the warm surfaces.</figcaption></figure>`];
    if (lr.unit.rooms[Object.keys(lr.unit.rooms)[0]]?.ach) out.push(`<figure>${planSvg("flow", night >= 0 ? night : h, { print })}<figcaption>Part ${last[1]}: air flow at 02:00 on day 4, with the wind outside (AirflowNetwork air changes).</figcaption></figure>`);
    if (typeof dgDaylight === "function" && dgDaylight()) out.push(`<figure>${planSvg("daylight", 0, { print })}<figcaption>Daylight factor over the floor (Radiance, overcast sky).</figcaption></figure>`);
    return out;
  });
  return `<h3>On the plan</h3><div class="r-figs">${figs.join("")}${extra.join("")}</div>`;
}

function rPeople(runs) {
  const rows = runs.flatMap(([k, p, t]) => (rRun(k).agents || []).map(a => ({ p, t, a })));
  if (!rows.length) return "";
  const names = [...new Set(rows.map(r => r.a.name))];
  return `<h3>The household (JOS-3 body model)</h3>
    <table class="r-table"><thead><tr><th>Person</th>${runs.map(([k, p, t]) => `<th>Part ${p} · ${esc(t)}</th>`).join("")}</tr></thead><tbody>
    ${names.map(nm => {
      const one = rows.find(r => r.a.name === nm).a;
      return `<tr><td>${esc(nm)} <span class="muted sm">${one.age}, ${esc(one.role || "")}</span></td>${runs.map(([k]) => {
        const a = (rRun(k).agents || []).find(x => x.name === nm), s = a?.summary;
        return `<td class="sm">${!s ? "–" : a.modelled ? `${s.danger_hours} h unsafe · core up to ${s.max_core_c ?? "–"} °C` : `${s.danger_hours} h in an unsafe room (felt heat; no child body model)`}</td>`;
      }).join("")}</tr>`;
    }).join("")}</tbody></table>
    <p class="sm muted">Unsafe: a JOS-3 core temperature or skin wettedness past its limit (adults), or the felt heat of the room they are in at or above ${limit()} °C (children).</p>`;
}

function rBlock() {
  const s = blockData?.summary;
  if (!s) return "";
  const res = s.results, c = s.checks;
  const row = (label, w, cut) => { const v = res[w]?.[cut]; return v ? `<tr><td>${esc(label)}</td><td class="n">${v.no_ac_mean}</td><td class="n">${v.no_ac_min}–${v.no_ac_max}</td><td class="sm">${esc(v.worst_flat)}</td></tr>` : ""; };
  const air = s.street_air || {};
  return `<h3>Part 2 · Power cut and grid, every flat of the block</h3>
    <table class="r-table"><thead><tr><th>Case (24 flats, no AC)</th><th>Mean safe h</th><th>Range</th><th>Worst flat</th></tr></thead><tbody>
    ${row("Normal week, no cut", "normal", "none")}${row("Heatwave, no cut", "heatwave", "none")}
    ${row("Heatwave, cut 20:00–21:00", "heatwave", "evening")}${row("Heatwave, cut 21:00–24:00", "heatwave", "overload")}
    ${row("Heatwave + AC heat in the street (50 % of flats), evening cut", "heatwave_ac50", "evening")}</tbody></table>
    <p class="sm">The loop: hotter flats → AC on (${Math.round(s.shares.ac_today * 100)} % of flats today, tested up to ${Math.round(s.shares.ac_uptake.at(-1) * 100)} %) → AC waste heat warms the street air
      (${Object.values(air).map(a => `+${a.night_c} °C at night at ${Math.round(a.ac_share * 100)} %`).join(", ")}) → more demand on the grid → the evening cut.
      A flat without AC uses ${c.flat_kwh_month_model} kWh a month (reported ${c.flat_kwh_month_reported}); an AC draws ${c.ac.mean_draw_running_kw} kW while running (measured ${c.ac.measured_draw_kw}).
      Block demand peaks at ${pad(c.demand.heatwave.peak_hour)}:00. Open: the model's demand does not rise on hotter nights (${c.demand.peak_per_c_tmin_pct} % per °C, reported ${c.demand.reported_tn_pct_per_c} % for Tamil Nadu), as AC hours are fixed.</p>`;
}

function rStrategies() {
  const r = rChanges();
  if (!r) return "";
  const top = r.changes.slice(0, 8);
  // every run simulates every single change, so each condition has its own gain for the same change
  const conds = R_RUNS.filter(([k]) => rRun(k)?.changes?.length);
  const gain = (k, c) => {
    const m = rRun(k).changes.find(x => x.parameter === c.parameter && x.value === c.value);
    return m ? `${m.safe_hours_gained > 0 ? "+" : ""}${m.safe_hours_gained}` : "–";
  };
  return `<h3>Part 5 · Strategies, each on its own, under every condition <span class="muted" style="font-weight:400">ranked by Part 4</span></h3>
    <table class="r-table"><thead><tr><th>Change</th>${conds.map(([, p, t]) => `<th>Part ${p} · ${esc(t)}<br><span class="muted sm">safe h gained</span></th>`).join("")}<th>Peak felt heat (Part 4)</th><th>Cost</th></tr></thead><tbody>
    ${top.map(c => `<tr><td>${esc(c.title)}: ${esc(c.label)}</td>${conds.map(([k]) => `<td class="n">${gain(k, c)}</td>`).join("")}<td class="n">${c.max_heat_index_c ?? "–"} °C</td><td class="sm">${!c.cost_inr ? "–" : c.cost_inr < 0 ? `₹${Math.round(-c.cost_inr).toLocaleString("en-IN")} cheaper` : `₹${Math.round(c.cost_inr).toLocaleString("en-IN")}`}</td></tr>`).join("")}
    </tbody></table>
    <p class="sm muted">A change that helps in the heatwave can matter little in a normal week (few unsafe hours to win back), or less when the fan is cut. Each figure is its own EnergyPlus run of the flat with that one change.</p>
    ${(r.packages || []).length ? `<p class="sm">Best together: ${esc(r.packages.at(-1).label)}, ${r.packages.at(-1).safe_hours} safe hours (+${r.packages.at(-1).safe_hours_gained}).</p>` : ""}`;
}

// Rooms against NBC 2016 Part 3 (minimum room sizes, and openings of at least 1/6 of the floor
// in a warm-humid climate). A screening check from the drawn plan, not a compliance statement.
const NBC = {
  bedroom: { area: 7.5, width: 2.1, label: "habitable room (second room: 7.5 m², 2.1 m wide; the first 9.5 m², 2.4 m)" },
  living: { area: 9.5, width: 2.4, label: "habitable room (main: 9.5 m², 2.4 m wide)" },
  kitchen: { area: 5.0, width: 1.8, label: "kitchen (5.0 m², 1.8 m wide)" },
  bath: { area: 1.8, width: 1.2, label: "bathroom (1.8 m², 1.2 m wide)" },
  toilet: { area: 2.8, width: 1.2, label: "bath and WC together (2.8 m², 1.2 m wide)" },
};
const OPENING_SHARE = 1 / 6;     // NBC 2016 Part 3: openings for a warm-humid climate, habitable rooms and kitchens

function rDesign(r) {
  const g = r.unit?.geometry;
  if (!g || r.unit.single_room) return "";
  const rows = Object.entries(g.rooms).map(([name, room]) => {
    const area = room.rects.reduce((s, [a, b, c, d]) => s + (c - a) * (d - b), 0);
    const width = Math.min(...room.rects.map(([a, b, c, d]) => Math.min(c - a, d - b)));
    const glass = g.walls.filter(w => w.room === name).flatMap(w => w.holes).filter(o => o.kind === "window" || o.kind === "ventilator" || o.kind === "balcony_door")
      .reduce((s, o) => s + (o.hi - o.lo) * (o.z1 - o.z0), 0);
    const type = room.type === "bathroom" ? "bath" : room.type === "wc" ? "toilet" : room.type;
    const rule = NBC[type];
    const okSize = rule ? area >= rule.area - 0.05 && width >= rule.width - 0.02 : null;
    const needs = ["bedroom", "living", "kitchen"].includes(type);
    const okOpen = needs ? glass / area >= OPENING_SHARE - 0.005 : null;
    const mark = ok => ok === null ? `<span class="muted">–</span>` : ok ? "meets" : `<b style="color:#dc2626">below</b>`;
    return `<tr><td>${esc(roomName(name))} <span class="muted sm">${esc(room.type)}</span></td><td class="n">${area.toFixed(1)} m²</td><td class="n">${width.toFixed(2)} m</td><td class="sm">${rule ? `${mark(okSize)} · ${esc(rule.label)}` : "–"}</td>
      <td class="n">${glass.toFixed(2)} m² (${area ? Math.round(glass / area * 100) : 0} %)</td><td class="sm">${needs ? `${mark(okOpen)} · 1/6 of the floor = ${(area * OPENING_SHARE).toFixed(2)} m²` : "–"}</td></tr>`;
  }).join("");
  return `<h3>Design check against the standards <span class="muted" style="font-weight:400">NBC 2016 Part 3, screening</span></h3>
    <table class="r-table"><thead><tr><th>Room</th><th>Floor</th><th>Narrowest</th><th>Room size</th><th>Openings</th><th>Light and air (warm-humid)</th></tr></thead><tbody>${rows}</tbody></table>
    <p class="sm muted">From the plan as drawn (inside dimensions of the room rectangles; openings: windows, ventilators and balcony doors, frame sizes from the model). Minimum sizes as NBC 2016 Part 3 (Development Control Rules); openings at least 1/6 of the floor for a warm-humid climate. A screening check to be read against the clauses, not a compliance statement.</p>`;
}

function rBasis(r) {
  return `<h3>How it was worked out</h3>
    <p class="sm">EnergyPlus 26.2, one zone per room, AirflowNetwork (windows open as the household opens them, wind and stack), the calibrated settings (Dhaka homes, checked on Delhi).
      Felt heat: NWS heat index with the ceiling fan's cooling while the power is on; safe below ${limit()} °C. The body check: JOS-3 for adults.
      Normal week: the typical year (TMYx) for the same days. Heatwave: Meenambakkam station, 1–7 May 2024, with ERA5 sunlight. Each run starts ${OPT.scenario.spinup_days} days early to warm the building up.
      Part 2: every flat of the block run the same way, with measured AC draw, monthly use and load-shedding hours as targets (run_block.py).</p>`;
}

// ---------------------------------------------------------------- the file
function reportFile() {
  const css = `body{font-family:Inter,Segoe UI,Arial,sans-serif;color:#111827;background:#fff;margin:0}
    main{max-width:960px;margin:0 auto;padding:28px 24px 48px}h2{font-size:22px;margin:0 0 4px}h3{font-size:15px;margin:28px 0 8px;break-after:avoid}
    .r-lead{color:#4b5563;margin:0 0 16px;font-size:13px}.sm{font-size:12px}.muted{color:#6b7280}
    .r-parts{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}.r-part{border:1px solid #e5e7eb;border-radius:8px;padding:10px}
    .r-part b.r-num{font-size:24px;display:block}.r-k{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:#6b7280}.r-part.missing{opacity:.5}
    .r-figs{display:grid;grid-template-columns:1fr 1fr;gap:10px}figure{margin:0;border:1px solid #e5e7eb;border-radius:8px;padding:6px;break-inside:avoid}
    figure svg{width:100%;height:auto;display:block}figcaption{font-size:11px;color:#6b7280;padding:4px 2px 0}
    table{width:100%;border-collapse:collapse;font-size:12px;break-inside:avoid}th,td{padding:5px 7px;border-bottom:1px solid #e5e7eb;text-align:left}th{color:#6b7280;font-weight:500}td.n{text-align:right;font-variant-numeric:tabular-nums}
    @page{size:A4;margin:14mm}@media print{main{padding:0}}`;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>OASIS 2.0 report</title><style>${css}</style></head><body><main>${reportBody(true)}
    <p class="sm muted" style="margin-top:28px">Made with OASIS 2.0 (Overheating Assessment System for Intervention Strategies), IAAC Master in AI for Architecture and the Built Environment.</p></main></body></html>`;
}

document.addEventListener("click", e => {
  if (e.target.closest?.("#r-download")) {
    const blob = new Blob([reportFile()], { type: "text/html" });
    const a = document.createElement("a");
    const who = (model?.unit?.id ? `${model.unit.id}_storey${state.storey || ""}` : "flat").replace(/[^\w-]/g, "");
    a.href = URL.createObjectURL(blob);
    a.download = `OASIS_report_${who}.html`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  if (e.target.closest?.("#r-print")) {
    const w = window.open("", "_blank");
    if (!w) { toast("The browser blocked the new window", { type: "error", detail: "Allow pop-ups for this page, or download the file and print it." }); return; }
    w.document.write(reportFile());
    w.document.close();
    w.onload = () => w.print();
  }
});
