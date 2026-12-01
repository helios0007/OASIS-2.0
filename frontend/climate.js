// ---------------- Climate: the project's climate analysis (oasis/climate.py, climate.json) ----------------
// Every chart is drawn span * CW wide and CH high (views.js), so a row's charts line up.
const MON = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];
const COMFORT = { cool: ["Cool", "#60a5fa"], comfortable: ["Comfortable", "#34d399"], fan: ["Fan needed", "#fbbf24"], hot: ["Hot", "#fd8d3c"], danger: ["Danger, 41 °C+ felt", "#e31a1c"] };
const STRESS = { no_heat_stress: ["None", "#e9e4d4"], moderate: ["Moderate", "#f1d27a"], strong: ["Strong", "#e9a23b"], very_strong: ["Very strong", "#c8452d"], extreme: ["Extreme", "#4f1515"] };
const axisY = (W, L, R, Y, ticks, fmt = v => v) => ticks.map(v => `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#1e2734"/><text x="${L - 6}" y="${Y(v) + 3.5}" text-anchor="end" font-size="10" fill="#8592a8" font-family="JetBrains Mono">${fmt(v)}</text>`).join("");
const svgWrap = (W, s, label) => `<svg viewBox="0 0 ${W} ${CH}" role="img" aria-label="${esc(label)}">${s}</svg>`;

function chMonthly(c, span){
  const W = cw(span), L = 36, R = 10, T = 12, B = 26, m = c.monthly, lo = 18, hi = 52, Y = v => T + (CH - T - B) * (1 - (v - lo) / (hi - lo)), bw = (W - L - R) / 12;
  let s = axisY(W, L, R, Y, [20, 30, 40, 50]);
  s += `<line x1="${L}" x2="${W - R}" y1="${Y(41)}" y2="${Y(41)}" stroke="#e31a1c" stroke-dasharray="4 4"/><text x="${W - R - 2}" y="${Y(41) - 4}" text-anchor="end" font-size="10" fill="#f87171" font-family="JetBrains Mono">41 °C felt</text>`;
  m.forEach((x, i) => { const cx = L + (i + .5) * bw, hot = c.hot_season.months.includes(x.month);
    const bwid = Math.min(bw * .56, 28);   // bars stay bars on a wide screen
    s += `<rect x="${cx - bwid / 2}" y="${Y(x.mean_daily_max_c)}" width="${bwid}" height="${Y(x.mean_daily_min_c) - Y(x.mean_daily_max_c)}" rx="3" fill="${hot ? "#fd8d3c" : "#475569"}" opacity=".75"><title>${x.name}: ${x.mean_daily_min_c}–${x.mean_daily_max_c} °C</title></rect>
      <text x="${cx}" y="${CH - 9}" text-anchor="middle" font-size="10.5" fill="${hot ? "#e8edf4" : "#64748b"}" font-family="JetBrains Mono">${x.name}</text>`; });
  s += `<polyline points="${m.map((x, i) => `${L + (i + .5) * bw},${Y(x.mean_heat_index_c)}`).join(" ")}" fill="none" stroke="#e8edf4" stroke-width="2"/>${m.map((x, i) => `<circle cx="${L + (i + .5) * bw}" cy="${Y(x.mean_heat_index_c)}" r="3" fill="#e8edf4"/>`).join("")}`;
  return svgWrap(W, s, "Monthly temperature range and felt heat");
}
function chComfortMonths(c, span){
  const W = cw(span), L = 30, R = 6, T = 10, B = 26, bw = (W - L - R) / 12, Y = v => T + (CH - T - B) * (1 - v);
  let s = axisY(W, L, R, Y, [0, .5, 1], v => `${v * 100}%`);
  c.comfort.by_month.forEach((x, i) => { let acc = 0; Object.keys(COMFORT).forEach(k => { const v = x[k] || 0; const sw = Math.min(bw - 4, 36); s += `<rect x="${L + i * bw + (bw - sw) / 2}" y="${Y(acc + v)}" width="${sw}" height="${Y(acc) - Y(acc + v)}" fill="${COMFORT[k][1]}"><title>${MON[i]} ${COMFORT[k][0]}: ${Math.round(v * 100)} %</title></rect>`; acc += v; });
    s += `<text x="${L + (i + .5) * bw}" y="${CH - 9}" text-anchor="middle" font-size="10" fill="#8592a8" font-family="JetBrains Mono">${MON[i]}</text>`; });
  return svgWrap(W, s, "Comfort by month");
}
function chHeatmap(c, span){
  const W = cw(span), L = 36, T = 18, B = 6, R = 6, hiG = c.diurnal.heat_index_c, cwd = (W - L - R) / 24, chh = (CH - T - B) / 12;
  let s = "";
  hiG.forEach((row, m) => { s += `<text x="${L - 6}" y="${T + m * chh + chh / 2 + 3.5}" text-anchor="end" font-size="10" fill="#94a3b8" font-family="JetBrains Mono">${c.monthly[m].name}</text>`;
    row.forEach((v, h) => s += `<rect x="${L + h * cwd + .5}" y="${T + m * chh + .5}" width="${cwd - 1}" height="${chh - 1}" rx="2" fill="${ramp(hiT(v))}"><title>${c.monthly[m].name} ${String(h).padStart(2, "0")}:00 · felt ${v} °C</title></rect>`); });
  [0, 6, 12, 18, 23].forEach(h => s += `<text x="${L + (h + .5) * cwd}" y="${T - 6}" text-anchor="middle" font-size="10" fill="#94a3b8" font-family="JetBrains Mono">${String(h).padStart(2, "0")}</text>`);
  return svgWrap(W, s, "Felt heat by month and hour");
}
function chWind(c, span, which){
  const W = cw(span), w = c.wind[which], cx = W / 2, cy = CH / 2 + 4, R = CH / 2 - 26, tot = w.share.map(r => r.reduce((a, b) => a + b, 0)), mx = Math.max(...tot);
  const cols = ["#334155", "#64748b", "#fd8d3c", "#e31a1c"];
  let s = [.33, .66, 1].map(f => `<circle cx="${cx}" cy="${cy}" r="${R * f}" fill="none" stroke="#283242"/>`).join("");
  w.share.forEach((bins, i) => { let acc = 0; const a0 = (i * 22.5 - 90 - 9) * Math.PI / 180, a1 = (i * 22.5 - 90 + 9) * Math.PI / 180;
    bins.forEach((v, j) => { const r0 = acc / mx * R, r1 = (acc + v) / mx * R; acc += v; if (r1 - r0 < .3) return;
      s += `<path d="M${cx + r0 * Math.cos(a0)},${cy + r0 * Math.sin(a0)} L${cx + r1 * Math.cos(a0)},${cy + r1 * Math.sin(a0)} A${r1},${r1} 0 0 1 ${cx + r1 * Math.cos(a1)},${cy + r1 * Math.sin(a1)} L${cx + r0 * Math.cos(a1)},${cy + r0 * Math.sin(a1)} A${r0},${r0} 0 0 0 ${cx + r0 * Math.cos(a0)},${cy + r0 * Math.sin(a0)} Z" fill="${cols[j]}"/>`; }); });
  ["N", "E", "S", "W"].forEach((t, i) => { const a = (i * 90 - 90) * Math.PI / 180; s += `<text x="${cx + (R + 12) * Math.cos(a)}" y="${cy + (R + 12) * Math.sin(a) + 4}" text-anchor="middle" font-size="11" fill="#94a3b8" font-family="JetBrains Mono">${t}</text>`; });
  return svgWrap(W, s, "Wind rose") + legendHtml(w.speed_bins_ms.map((v, j) => [cols[j], `${j === 3 ? "≥ " : ""}${v}${j < 3 ? "–" + w.speed_bins_ms[j + 1] : ""} m/s`]));
}
function chHotNights(c, span){
  const W = cw(span), L = 34, R = 8, T = 18, B = 26, y = Object.entries(c.hot_nights.by_year), mx = Math.max(...y.map(x => x[1])) * 1.15, bw = (W - L - R) / y.length, Y = v => T + (CH - T - B) * (1 - v / mx);
  let s = axisY(W, L, R, Y, [0, 50, 100]);
  y.forEach(([yr, n], i) => s += `<rect x="${L + i * bw + bw * .18}" y="${Y(n)}" width="${bw * .64}" height="${Y(0) - Y(n)}" rx="3" fill="${ramp((n - 50) / 80)}"/><text x="${L + (i + .5) * bw}" y="${Y(n) - 5}" text-anchor="middle" font-size="10" fill="#e8edf4" font-family="JetBrains Mono">${n}</text><text x="${L + (i + .5) * bw}" y="${CH - 9}" text-anchor="middle" font-size="10" fill="#8592a8" font-family="JetBrains Mono">'${yr.slice(2)}</text>`);
  return svgWrap(W, s, "Hot nights by year");
}
function chHeatwaves(c, span){
  const W = cw(span), L = 46, R = 50, T = 8, B = 8, w = c.heatwaves.weeks.slice().sort((a, b) => a.year - b.year), bh = (CH - T - B) / w.length, lo = 36, hi = 46, X = v => L + (W - L - R) * (v - lo) / (hi - lo);
  let s = "";
  w.forEach((x, i) => { const top = x.rank === 1; s += `<text x="${L - 6}" y="${T + i * bh + bh / 2 + 4}" text-anchor="end" font-size="10.5" fill="${top ? "#e8edf4" : "#94a3b8"}" font-family="JetBrains Mono">${x.year}</text>
    <rect x="${L}" y="${T + i * bh + 3}" width="${X(x.mean_heat_index_c) - L}" height="${bh - 6}" rx="3" fill="${ramp(hiT(x.mean_heat_index_c))}" ${top ? 'stroke="#ef6a4d" stroke-width="2"' : ""}><title>${x.start} to ${x.end}</title></rect>
    <text x="${X(x.mean_heat_index_c) + 5}" y="${T + i * bh + bh / 2 + 4}" font-size="10.5" fill="#e8edf4" font-family="JetBrains Mono">${x.mean_heat_index_c}°</text>`; });
  return svgWrap(W, s, "Hottest week of each year");
}
function chFacades(c, span){
  const W = cw(span), L = 46, R = 40, T = 10, B = 10, d = c.sunlight.hot_season_kwh_m2_day, ks = ["roof", "east", "west", "north", "south"], bh = (CH - T - B) / ks.length, mx = Math.max(...ks.map(k => d[k]));
  return svgWrap(W, ks.map((k, i) => `<text x="${L - 6}" y="${T + i * bh + bh / 2 + 4}" text-anchor="end" font-size="11" fill="#94a3b8" font-family="Inter">${k[0].toUpperCase() + k.slice(1)}</text><rect x="${L}" y="${T + i * bh + 5}" width="${(W - L - R) * d[k] / mx}" height="${bh - 10}" rx="3" fill="${k === "roof" ? "#e31a1c" : "#fd8d3c"}" opacity="${k === "roof" ? 1 : .55 + .45 * d[k] / mx}"/><text x="${L + (W - L - R) * d[k] / mx + 5}" y="${T + i * bh + bh / 2 + 4}" font-size="11" fill="#e8edf4" font-family="JetBrains Mono">${d[k]}</text>`).join(""), "Sun on each face of a building, hot season");
}
function chSunPath(c, span){
  const W = cw(span), cx = W / 2, cy = CH / 2, R = CH / 2 - 18, P = (alt, az) => { const r = R * (1 - alt / 90), a = (az - 90) * Math.PI / 180; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; };
  let s = [0, 30, 60].map(a => `<circle cx="${cx}" cy="${cy}" r="${R * (1 - a / 90)}" fill="none" stroke="#283242"/>`).join("") + `<line x1="${cx - R}" x2="${cx + R}" y1="${cy}" y2="${cy}" stroke="#283242"/><line y1="${cy - R}" y2="${cy + R}" x1="${cx}" x2="${cx}" stroke="#283242"/>`;
  const cols = { Mar: "#94a3b8", Jun: "#e31a1c", Sep: "#64748b", Dec: "#60a5fa", May: "#fd8d3c" };
  Object.entries(c.sun.path).forEach(([m, p]) => s += `<polyline points="${p.altitude_deg.map((a, i) => P(Math.max(0, a), p.azimuth_deg[i]).map(v => v.toFixed(1)).join(",")).join(" ")}" fill="none" stroke="${cols[m] || "#94a3b8"}" stroke-width="${m === "May" ? 2.4 : 1.4}"/>`);
  ["N", "E", "S", "W"].forEach((t, i) => { const a = (i * 90 - 90) * Math.PI / 180; s += `<text x="${cx + (R + 10) * Math.cos(a)}" y="${cy + (R + 10) * Math.sin(a) + 4}" text-anchor="middle" font-size="10.5" fill="#94a3b8" font-family="JetBrains Mono">${t}</text>`; });
  return svgWrap(W, s, "Sun path") + legendHtml(Object.keys(c.sun.path).map(m => [cols[m] || "#94a3b8", m]));
}
function chStress(c, span){
  const W = cw(span), L = 64, R = 8, T = 16, B = 16, rows = [["In shade", c.outdoor_stress.shade.hot_season], ["In sun", c.outdoor_stress.sun.hot_season]], bh = (CH - T - B) / 2;
  let s = "";
  rows.forEach(([lab, x], i) => { let acc = 0; s += `<text x="${L - 8}" y="${T + i * bh + bh / 2 + 4}" text-anchor="end" font-size="11" fill="#94a3b8" font-family="Inter">${lab}</text>`;
    Object.keys(STRESS).forEach(k => { const v = x[k] || 0, x0 = L + (W - L - R) * acc; acc += v;
      if (v > 0) s += `<rect x="${x0}" y="${T + i * bh + 10}" width="${(W - L - R) * v}" height="${bh - 20}" fill="${STRESS[k][1]}"><title>${lab}, ${STRESS[k][0]}: ${Math.round(v * 100)} %</title></rect>${v > .08 ? `<text x="${x0 + (W - L - R) * v / 2}" y="${T + i * bh + bh / 2 + 4}" text-anchor="middle" font-size="10.5" fill="${k === "extreme" || k === "very_strong" ? "#fff" : "#1a1206"}" font-family="JetBrains Mono">${Math.round(v * 100)}%</text>` : ""}`; }); });
  return svgWrap(W, s, "Outdoor heat stress, hot season") + legendHtml(Object.values(STRESS).map(([t, c]) => [c, t]));
}
function chFuture(c, span){
  const f = c.future, W = cw(span), L = 70, R = 60, T = 14, B = 26, rows = [["Today", f.today.mean_heat_index_c, null], ...Object.entries(f.periods).map(([y, p]) => [y, p.week.mean_heat_index_c, p])];
  const lo = 40, hi = 50, X = v => L + (W - L - R) * (v - lo) / (hi - lo), bh = (CH - T - B) / rows.length;
  let s = [40, 45, 50].map(v => `<line x1="${X(v)}" x2="${X(v)}" y1="${T}" y2="${CH - B}" stroke="#1e2734"/><text x="${X(v)}" y="${CH - 9}" text-anchor="middle" font-size="10" fill="#8592a8" font-family="JetBrains Mono">${v} °C</text>`).join("");
  rows.forEach(([lab, v, p], i) => s += `<text x="${L - 8}" y="${T + i * bh + bh / 2 + 4}" text-anchor="end" font-size="11.5" fill="#e8edf4" font-family="Inter">${lab}</text><rect x="${L}" y="${T + i * bh + 8}" width="${X(v) - L}" height="${bh - 16}" rx="3" fill="${ramp(hiT(v))}"/><text x="${X(v) + 6}" y="${T + i * bh + bh / 2 + 4}" font-size="11" fill="#e8edf4" font-family="JetBrains Mono">${v}°${p ? ` · +${p.hot_season_warming_c.mean} °C` : ""}</text>`);
  return svgWrap(W, s, "The recorded heatwave week today and morphed to 2030 and 2050");
}

function renderClimate(){
  const c = D.climate;
  if (!c){ $("main").innerHTML = `<div class="boot"><b>No climate analysis yet</b><p class="note">${esc(D.climateError || "")} Run python scripts/simulate/run_climate.py --preset chennai, or the Climate step of the current tool.</p></div>`; return; }
  const loc = c.location, hn = c.hot_nights, dc = c.design_conditions, hw = c.heatwaves, danger = (c.suggestions.find(x => x.key === "danger_outdoors") || {}).evidence || {};
  const windKey = S.cwind || "hot_season_day", w = c.wind[windKey];
  const kpi = (lab, v, unit, sub) => `<div class="panel s3"><h4>${lab}</h4><div class="stat">${v}<small>${unit}</small></div><p class="sub">${sub}</p></div>`;
  $("main").innerHTML = `<div class="page">
    <h2 class="sech">Climate · ${esc(loc.name)} <span>${loc.lat} °N, ${loc.lon} °E · ${c.years[0]}–${c.years[1]}, ${c.years_with_data} years · ${esc((c.sources[c.primary] || {}).label || c.primary)}</span></h2>
    <div class="grid">
      ${kpi("Climate", c.koppen.code, "Köppen", `${esc(c.koppen.name)} · ${c.koppen.mean_temp_c} °C mean, ${c.koppen.annual_rain_mm} mm rain`)}
      ${kpi("Hours felt 41 °C or more", danger.danger_hours_per_year ?? Math.round(c.comfort.year.danger * 8760), "h a year", `${Math.round((danger.hot_season_danger_share ?? c.comfort.hot_season.danger) * 100)} % of the hot season (${c.hot_season.names.join(", ")}), in the shade`)}
      ${kpi("Hot nights", Math.round(hn.per_year_mean), "a year", `nights not below ${hn.threshold_c} °C · ${Object.values(hn.by_year).slice(-1)[0]} in ${Object.keys(hn.by_year).slice(-1)[0]}`)}
      ${kpi("Design day (0.4 %)", dc["0.4%"].dry_bulb_c, "°C", `wet bulb ${dc["0.4%"].wet_bulb_c} °C · ${Math.round(dc.hours_wet_bulb_over_28c_per_year)} h a year above 28 °C wet bulb`)}
      <div class="panel s8"><h4>Each month: daily low to high (bars) and mean felt heat (line)</h4>${fitChart(() => chMonthly(c, 8))}${legendHtml([["#fd8d3c", "Hot season, daily range"], ["#475569", "Other months"], ["#e8edf4", "Mean felt heat (NWS heat index)"]])}</div>
      <div class="panel s4"><h4>Comfort through the year</h4>${fitChart(() => chComfortMonths(c, 4))}${legendHtml(Object.values(COMFORT).map(([t, c]) => [c, t]))}</div>
      <div class="panel s8"><h4>Felt heat by month and hour of the day</h4>${fitChart(() => chHeatmap(c, 8))}<div class="lramp" style="margin-top:6px"><span>27 °C</span><i style="background:linear-gradient(90deg,#ffffcc,#feb24c,#fc4e2a,#b10026,#800026)"></i><span>52 °C felt</span></div></div>
      <div class="panel s4"><h4>Wind · ${windKey === "year" ? "whole year" : windKey === "hot_season_day" ? "hot-season days" : "hot-season nights"}</h4>
        <div class="seg" role="group" style="margin-bottom:6px">${[["hot_season_day", "Hot days"], ["hot_season_night", "Hot nights"], ["year", "Year"]].map(([k, l]) => `<button class="${windKey === k ? "on" : ""}" data-cwind="${k}">${l}</button>`).join("")}</div>
        ${fitChart(() => chWind(c, 4, windKey))}<p class="sub">from the ${w.prevailing}, ${Math.round(w.prevailing_share * 100)} % of hours · ${w.mean_speed_ms} m/s mean · calm ${Math.round(w.calm_share * 100)} %</p></div>
      <div class="panel s6"><h4>Hot nights each year</h4>${fitChart(() => chHotNights(c, 6))}</div>
      <div class="panel s6"><h4>The hottest week of each year (mean felt heat)</h4>${fitChart(() => chHeatwaves(c, 6))}<p class="sub">hottest: ${hw.hottest.start} to ${hw.hottest.end}, the week OASIS tests · IMD heatwave days ${hw.imd_days_per_year_mean} a year</p></div>
      <div class="panel s4"><h4>Sun on each face, hot season (kWh/m² a day)</h4>${fitChart(() => chFacades(c, 4))}</div>
      <div class="panel s4"><h4>Sun path · ${loc.lat} °N</h4>${fitChart(() => chSunPath(c, 4))}<p class="sub">${Math.round(c.sun.hot_season_sun_north_share * 100)} % of hot-season sun hours from the north side</p></div>
      <div class="panel s4"><h4>Outdoor heat stress, hot season (UTCI)</h4>${fitChart(() => chStress(c, 4))}<p class="sub">up to ${c.outdoor_stress.sun.hot_season_max_c} °C in the sun, ${c.outdoor_stress.shade.hot_season_max_c} °C in the shade</p></div>
      <div class="panel s6"><h4>The tested heatwave week, today and warmer</h4>${fitChart(() => chFuture(c, 6))}<p class="sub">${esc(c.future.method)}</p></div>
      <div class="panel s6"><h4>Design conditions</h4><table><tr><th></th><th>Dry bulb</th><th>Coincident wet bulb</th><th>Wet bulb</th><th>Dew point</th></tr>
        ${["0.4%", "1%", "2%"].map(p => `<tr><td>${p} of hours above</td><td class="n">${dc[p].dry_bulb_c} °C</td><td class="n">${dc[p].mean_coincident_wet_bulb_c} °C</td><td class="n">${dc[p].wet_bulb_c} °C</td><td class="n">${dc[p].dew_point_c} °C</td></tr>`).join("")}
        <tr><td>Hottest day of the year</td><td class="n">${dc.extreme_annual_max_c.mean} ± ${dc.extreme_annual_max_c.sd} °C</td><td></td><td class="n">max ${dc.max_wet_bulb_c} °C</td><td></td></tr></table>
        <p class="sub">Cooling degree days: ${c.degree_days["24"].per_year} a year above 24 °C · ${c.rain.annual_rain_mm} mm rain</p></div>
      <div class="panel s12"><h4>What this climate asks of a home</h4><div class="sugg">${c.suggestions.map(x => `<div><b>${esc(x.title)}</b><p>${esc(x.text)}</p>${x.basis ? `<small>${esc(x.basis)}</small>` : ""}</div>`).join("")}</div></div>
    </div></div>`;
}
document.addEventListener("click", e => { const el = e.target.closest("[data-cwind]"); if (!el) return; S.cwind = el.dataset.cwind; renderClimate(); });
