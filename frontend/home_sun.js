// OASIS 2.0 — Home tab, "Sun & daylight" results (oasis/building_sun.py, EnergyPlus daylight point).
// Each outside wall and the roof drawn as an elevation, coloured by the sunlight it gets on the
// average day of the heatwave week, with the zone's neighbours and the overhang shading it.
// Uses app.js globals: $, esc, pad, result, OPT, state, payload, api, toast.

const SUN_RAMP = [[0, [38, 60, 110]], [0.45, [233, 162, 59]], [1, [200, 69, 45]]];
const SUN_NAMES = { north: "North wall", east: "East wall", south: "South wall", west: "West wall", roof: "Roof" };
let sunView = "kwh";          // "kwh" | "hours" | an hour "8".."17" for the shade at that hour

function sunColour(t) {
  t = Math.max(0, Math.min(1, t));
  const k = Math.max(1, SUN_RAMP.findIndex(([at]) => at >= t));
  const [t0, a] = SUN_RAMP[k - 1], [t1, b] = SUN_RAMP[k];
  const f = (t - t0) / (t1 - t0 || 1);
  return a.map((v, i) => Math.round(v + f * (b[i] - v)));
}

// One surface as a picture: a pixel per point, scaled up crisply by CSS; the window outlined
function sunPicture(s, view, top) {
  const canvas = document.createElement("canvas");
  canvas.width = s.cols; canvas.height = s.rows;
  const ctx = canvas.getContext("2d"), img = ctx.createImageData(s.cols, s.rows);
  for (let r = 0; r < s.rows; r++) for (let c = 0; c < s.cols; c++) {
    let rgb;
    if (view === "kwh") rgb = sunColour(s.kwh_m2_day[r][c] / top);
    else if (view === "hours") rgb = sunColour(s.sun_hours[r][c] / 13);
    else rgb = s.shade_at[view] ? (s.shade_at[view][r][c] ? [38, 60, 110] : [250, 214, 110]) : [120, 120, 120];
    const i = 4 * (r * s.cols + c);
    img.data[i] = rgb[0]; img.data[i + 1] = rgb[1]; img.data[i + 2] = rgb[2];
    img.data[i + 3] = s.wall && !s.wall[r][c] ? 0 : 255;          // a plan: no outside wall in this column
  }
  ctx.putImageData(img, 0, 0);
  // window outlines: each window from the server, else the bounding box of the window points
  let boxes = s.windows;
  if (!boxes) {
    const rows = s.window.map((row, r) => row.some(Boolean) ? r : -1).filter(r => r >= 0);
    const cols = s.window[0].map((_, c) => s.window.some(row => row[c]) ? c : -1).filter(c => c >= 0);
    boxes = rows.length ? [{ x: cols[0] / s.cols, y: rows[0] / s.rows, w: (cols.at(-1) - cols[0] + 1) / s.cols, h: (rows.at(-1) - rows[0] + 1) / s.rows }] : [];
  }
  return { url: canvas.toDataURL(), boxes };
}

function sunLegend(view, top) {
  const grad = `linear-gradient(90deg, ${SUN_RAMP.map(([t, c]) => `rgb(${c.join(",")}) ${t * 100}%`).join(", ")})`;
  if (view === "kwh") return `<span class="nb-scale"><span>0</span><i style="background:${grad}"></i><span>${top.toFixed(1)} kWh/m² a day</span></span>`;
  if (view === "hours") return `<span class="nb-scale"><span>0 h</span><i style="background:${grad}"></i><span>13 h of direct sun</span></span>`;
  return `<span class="nb-scale"><span><i class="sw" style="background:rgb(250,214,110)"></i>Sun</span><span><i class="sw" style="background:rgb(38,60,110)"></i>Shade</span></span>`;
}

function daylightHtml() {
  const d = result.summary.daylight, lux = result.daylight_lux;
  if (!d) return `<p class="muted sm">The EnergyPlus daylight point is for the single room; the Radiance map covers every room of the plan.</p>${radianceHtml()}`;
  let bars = "";
  if (lux) {                                          // average day, 06-19 h
    const day = Array.from({ length: 24 }, (_, h) => { const v = lux.filter((_, i) => i % 24 === h); return v.reduce((a, b) => a + b, 0) / v.length; });
    const hours = day.map((v, h) => [h, v]).filter(([h]) => h >= 6 && h <= 19);
    const max = Math.max(d.target_lux * 2, ...hours.map(([, v]) => v));
    const W = 340, H = 90, bw = (W - 30) / hours.length, y = v => 8 + (H - 26) * (1 - v / max);
    bars = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Daylight at the room centre by hour">
      <line x1="28" x2="${W}" y1="${y(d.target_lux)}" y2="${y(d.target_lux)}" stroke="var(--accent)" stroke-dasharray="3 3"/>
      <text x="26" y="${y(d.target_lux) + 3}" text-anchor="end" font-size="9" fill="var(--muted-fg)">${d.target_lux}</text>
      ${hours.map(([h, v], i) => `<rect x="${30 + i * bw + 1}" y="${y(v)}" width="${bw - 2}" height="${Math.max(0, H - 18 - y(v))}" fill="var(--safe-warm)"><title>${pad(h)}:00 ${Math.round(v)} lux</title></rect>
        ${h % 3 === 0 ? `<text x="${30 + i * bw + bw / 2}" y="${H - 5}" text-anchor="middle" font-size="9" fill="var(--muted-fg)">${pad(h)}</text>` : ""}`).join("")}
    </svg>`;
  }
  return `<div class="stats">
      <div class="stat"><span>Mean daylight, 08-18 h</span><b>${Math.round(d.mean_lux).toLocaleString()}<small> lux</small></b><em>room centre, 0.8 m</em></div>
      <div class="stat"><span>Hours at ${d.target_lux} lux or more</span><b>${Math.round(d.share_over_target * 100)}<small> %</small></b><em>${d.meets_en17037_target ? "meets" : "misses"} EN 17037 (half the hours)</em></div>
      <div class="stat"><span>Useful daylight</span><b>${Math.round(d.udi_useful * 100)}<small> %</small></b><em>100-3,000 lux</em></div>
      <div class="stat"><span>Too bright / too dark</span><b>${Math.round(d.udi_too_bright * 100)} / ${Math.round(d.udi_too_dark * 100)}<small> %</small></b><em>above 3,000 / below 100 lux</em></div>
    </div>
    <h3 class="h">Average day <span class="muted">dashed: ${d.target_lux} lux target</span></h3>${bars}
    <p class="muted sm">EnergyPlus split-flux daylight at one point in the middle of the room, single clear glass (visible transmittance 0.88). The Radiance map below covers the whole floor.</p>
    ${radianceHtml()}`;
}

// ---------------------------------------------------------------- Radiance daylight map (/api/daylight)
const RAD_RAMP = [[0, [28, 36, 84]], [0.5, [42, 150, 140]], [1, [250, 224, 96]]];
const RAD_VIEWS = {
  df: { label: "Daylight factor", unit: " %", top: 10, note: "overcast sky, share of the light outside" },
  da: { label: "Daylight autonomy", unit: " %", top: 100, note: "hours a year with 300 lux or more, 08-18 h" },
  udi: { label: "Useful daylight", unit: " %", top: 100, note: "hours a year at 100-3,000 lux" },
  bright: { label: "Too bright", unit: " %", top: 50, note: "hours a year above 3,000 lux (glare, sun on the desk)" },
  week: { label: "Heatwave week", unit: " lux", top: 3000, note: "mean daylight 08-18 h over the scored week" },
};
let radView = "df", radMap = null, radBusy = false;
const radKey = () => { const q = payload(); delete q.agents; return JSON.stringify(q); };

function radColour(t) {
  t = Math.max(0, Math.min(1, t));
  const k = Math.max(1, RAD_RAMP.findIndex(([at]) => at >= t));
  const [t0, a] = RAD_RAMP[k - 1], [t1, b] = RAD_RAMP[k];
  const f = (t - t0) / (t1 - t0 || 1);
  return a.map((v, i) => Math.round(v + f * (b[i] - v)));
}

// The floor seen from above, north wall at the top, west on the left; windows as bars on the edges
function radPlan(m, view) {
  const v = RAD_VIEWS[view], grid = m.maps[view];
  const canvas = document.createElement("canvas");
  canvas.width = m.cols; canvas.height = m.rows;
  const ctx = canvas.getContext("2d"), img = ctx.createImageData(m.cols, m.rows);
  grid.forEach((row, r) => row.forEach((val, c) => img.data.set(val === null ? [0, 0, 0, 0] : [...radColour(val / v.top), 255], 4 * (r * m.cols + c))));
  ctx.putImageData(img, 0, 0);
  const bars = m.windows.map(w => {
    const pos = w.height === 0 ? `left:${w.left}%;top:calc(${w.top}% - 3px);width:${w.width}%;height:6px`
                               : `left:calc(${w.left}% - 3px);top:${w.top}%;height:${w.height}%;width:6px`;
    return `<i class="rad-win" style="${pos}" title="${w.side} window"></i>`;
  }).join("");
  const rooms = (m.rooms || []).length > 1 ? m.rooms.map(r =>
    `<i class="rad-room" style="left:${r.left}%;top:${r.top}%;width:${r.width}%;height:${r.height}%" title="${esc(r.name)}"></i>`).join("") : "";
  const cells = grid.flat().filter(x => x !== null), mean = cells.reduce((x, y) => x + y, 0) / cells.length;
  const shown = view === "week" ? Math.round(mean).toLocaleString() : mean.toFixed(view === "df" ? 1 : 0);
  const grad = RAD_RAMP.map(([t, c]) => `rgb(${c.join(",")}) ${t * 100}%`).join(", ");
  return `<div class="rad-plan" style="aspect-ratio:${m.cols}/${m.rows}"><img src="${canvas.toDataURL()}" alt="${v.label} over the floor">${rooms}${bars}
      <span class="rad-n">N${m.orientation_deg ? ` (turned ${m.orientation_deg}°)` : ""}</span></div>
    <p class="sm" style="margin:6px 0"><span class="nb-scale"><span>0</span><i style="background:linear-gradient(90deg, ${grad})"></i><span>${v.top.toLocaleString()}${v.unit} or more</span></span>
      <span class="muted">${v.note}; floor mean ${shown}${v.unit}</span></p>`;
}

function radianceHtml() {
  if (!OPT.radiance) return `<p class="muted sm">Radiance is not installed, so there is no daylight map.</p>`;
  const fresh = radMap && radMap.key === radKey();
  const btn = `<button type="button" class="btn btn-outline" id="rad-run" ${radBusy ? "disabled" : ""}>${radBusy ? "Running Radiance…" : fresh ? "Run again" : "Make the daylight map"}</button>`;
  const title = `<h3 class="h">Daylight map <span class="muted">Radiance</span></h3>`;
  if (!fresh) return `${title}<p class="muted sm">${radMap ? "The design has changed since the last map. " : ""}Light over the whole floor at desk height: the daylight factor, and how many hours a year it is bright enough (daylight autonomy, useful daylight). About 10 s.</p>${btn}`;
  const m = radMap.data, s = m.summary;
  const views = Object.entries(RAD_VIEWS).filter(([k]) => m.maps[k]);
  const view = m.maps[radView] ? radView : "df";
  return `${title}
    <div class="stats">
      <div class="stat"><span>Mean daylight factor</span><b>${s.mean_df.toFixed(1)}<small> %</small></b><em>median ${s.median_df.toFixed(1)} %</em></div>
      <div class="stat"><span>Floor daylit (sDA 300/50)</span><b>${Math.round(s.sda * 100)}<small> %</small></b><em>${s.sda >= 0.55 ? "meets" : "misses"} LEED's 55 %</em></div>
      <div class="stat"><span>Useful daylight</span><b>${Math.round(s.udi_useful * 100)}<small> %</small></b><em>too bright ${Math.round(s.udi_too_bright * 100)} % · too dark ${Math.round(s.udi_too_dark * 100)} %</em></div>
      ${s.mean_lux_week !== undefined ? `<div class="stat"><span>Heatwave week</span><b>${Math.round(s.mean_lux_week).toLocaleString()}<small> lux</small></b><em>${Math.round(s.week_over_target * 100)} % of hours at 300+ lux</em></div>` : ""}
    </div>
    <div class="seg sun-views" role="radiogroup" aria-label="Daylight map">${views.map(([k, v]) =>
      `<label><input type="radio" name="rad-view" value="${k}" ${k === view ? "checked" : ""}><span>${v.label}</span></label>`).join("")}</div>
    ${radPlan(m, view)}
    ${Object.keys(m.per_room || {}).length > 1 ? `<table class="rad-rooms sm"><thead><tr><th>Room</th><th>Daylight factor</th><th>Daylit (sDA)</th><th>Useful daylight</th></tr></thead><tbody>${
      Object.entries(m.per_room).map(([n, r]) => `<tr><td>${esc(n)}</td><td>${r.mean_df.toFixed(1)} %</td><td>${Math.round(r.sda * 100)} %</td><td>${Math.round(r.udi_useful * 100)} %</td></tr>`).join("")}</tbody></table>` : ""}
    <p class="muted sm">Plan from above, north at the top; blue bars are the windows${(m.rooms || []).length > 1 ? ", thin lines the rooms" : ""}. ${m.neighbours.used ? `Neighbours from ${esc(m.neighbours.site || "the zone")} (${m.neighbour_cells} height cells), floor ${m.floor_z_m} m up.` : "No neighbours."}
      Year: ${esc(m.annual_weather)} (typical year)${m.week_weather ? `; week: ${esc(m.week_weather)}` : ""}. Room centre over the year: ${Math.round(s.centre_lux_year).toLocaleString()} lux. ${esc(m.basis)}</p>
    ${btn}`;
}

async function runRadiance() {
  radBusy = true; renderSun();
  const key = radKey(), q = payload();
  delete q.agents;
  try {
    radMap = { key, data: await api("/api/daylight", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(q) }) };
  } catch (e) {
    toast("The daylight map failed", { type: "error", detail: e.message });
  }
  radBusy = false; renderSun();
  if (typeof renderDiagrams === "function") renderDiagrams();
}

function renderSun() {
  const panel = $("sun-panel");
  if (!panel || !result) return;
  const sun = result.sun;
  if (!sun || sun.error || !sun.surfaces) {
    panel.innerHTML = `<p class="muted sm">${esc(sun?.error ? `Sun analysis not available: ${sun.error}` : "Run the simulation to see sun and shade on the walls.")}</p>
      <h3 class="h">Daylight</h3>${daylightHtml()}`;
    return;
  }
  const list = Object.entries(sun.surfaces);
  const top = Math.max(0.5, ...list.flatMap(([, s]) => s.kwh_m2_day.flat()));
  const nb = result.neighbours || {};
  const scale = Math.max(...list.map(([, s]) => s.span_m));
  const views = [["kwh", "Sunlight"], ["hours", "Sun hours"], ...sun.show_hours.map(h => [String(h), `Shade ${pad(h)}:00`])];
  panel.innerHTML = `
    <p class="muted sm lead">${nb.used ? `Shade from the buildings around <b>${esc(nb.site || "the site")}</b> (satellite heights, the Neighbourhood zone), this flat's own height (${sun.floor_z_m} m up) and its overhangs.`
      : nb.available ? "Neighbour shading is switched off under Scenario: only the building itself and its overhangs shade." : "No Neighbourhood zone yet: only the building itself and its overhangs shade. Pick a building in the Neighbourhood tab to add its neighbours."} ${esc(sun.day)}.</p>
    <div class="seg sun-views" role="radiogroup" aria-label="What the walls show">${views.map(([k, label]) =>
      `<label><input type="radio" name="sun-view" value="${k}" ${k === sunView ? "checked" : ""}><span>${label}</span></label>`).join("")}</div>
    <p class="sm" style="margin:8px 0">${sunLegend(sunView, top)}</p>
    <div class="sun-grid">${list.map(([name, s]) => {
      const pic = sunPicture(s, sunView, top);
      const w = Math.max(30, 100 * s.span_m / scale);
      return `<figure class="sun-fig"><div class="sun-pic" style="width:${w}%;aspect-ratio:${s.cols}/${s.rows}">
          <img src="${pic.url}" alt="${esc(SUN_NAMES[name])}">${pic.boxes.map(b => `<i class="sun-win" style="left:${b.x * 100}%;top:${b.y * 100}%;width:${b.w * 100}%;height:${b.h * 100}%"></i>`).join("")}</div>
        <figcaption><b>${SUN_NAMES[name]}</b>${s.azimuth !== null ? ` <span class="muted">faces ${Math.round(s.azimuth)}°</span>` : ""}<br>
          <span class="muted sm">${s.mean_kwh_m2_day} kWh/m² a day · ${s.mean_sun_hours} h sun${s.window_sun_hours !== null ? ` · window ${s.window_sun_hours} h` : ""}${s.neighbour_shade_share > 0.005 ? ` · ${Math.round(s.neighbour_shade_share * 100)} % lost to neighbours` : ""}</span></figcaption></figure>`;
    }).join("")}</div>
    <p class="muted sm">Seen from outside; outlined boxes are the windows.${model?.plan_id ? " A plan's side is drawn over the whole outline: each column shows the outermost outside wall, blank where that side has none (shared or no wall). The flat's own recesses are not counted as shade." : ""} ${esc(sun.basis)}.</p>
    <h3 class="h">Daylight inside</h3>${daylightHtml()}`;
}

document.addEventListener("change", e => {
  if (e.target.name === "sun-view") { sunView = e.target.value; renderSun(); }
  if (e.target.name === "rad-view") { radView = e.target.value; renderSun(); }
});
document.addEventListener("click", e => { if (e.target.closest("#rad-run") && !radBusy) runRadiance(); });
