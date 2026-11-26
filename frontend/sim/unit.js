// ---------------- the unit level: one flat, room by room ----------------
// After ▶ Simulate the selected flat has an hour-by-hour result for each of its rooms (EnergyPlus
// zones on the airflow network): felt heat, air and radiant temperature, humidity, air changes.
const ROOM_COLOURS = { living: "#fd8d3c", bedroom: "#60a5fa", kitchen: "#34d399", toilet: "#a78bfa", store: "#94a3b8" };
const roomColour = n => ROOM_COLOURS[n] || "#cbd5e1";
const ROOM_METRICS = { felt: ["hi", "Felt heat", "°C"], air: ["t", "Air temperature", "°C"], radiant: ["mrt", "Radiant temperature", "°C"], ach: ["ach", "Air changes", "/h"] };

function runPrompt(lead = ""){
  const why = caseParams(key()).why;
  return `<div class="runprompt"><p class="note">${lead ? esc(lead) + " " : ""}${why ? esc(why) + " Pick a case without backup to run one flat." : `Run ${esc(flatName(S.flat))} room by room for ${esc(caseName(key()).toLowerCase())}: EnergyPlus with the calibrated airflow model, then JOS-3. About 30 s.`}</p>
    ${why ? "" : `<button class="btn primary" data-act="simulate" ${S.running ? "disabled" : ""}>${S.running ? "Simulating…" : `▶ Simulate ${esc(flatName(S.flat))}`}</button>`}</div>`;
}

// The flat's plan, each room in its colour (safe hours, or felt heat at this hour)
function unitPlanSvg(){
  const [u, st] = S.flat.split("|"), U = D.geom.units[u], r = hourly(), byHour = S.colourBy === "hour";
  const all = Object.values(U.rooms).flat().concat(U.balconies);
  const x0 = Math.min(...all.map(q => q[0])), x1 = Math.max(...all.map(q => q[2])), y0 = Math.min(...all.map(q => q[1])), y1 = Math.max(...all.map(q => q[3]));
  const sc = 60, pad = 34, W = (x1 - x0) * sc + 2 * pad, H = (y1 - y0) * sc + 2 * pad + 34;   // two lines below: scale bar, then the caption
  const X = x => pad + (x - x0) * sc, Y = y => pad + (y1 - y) * sc;
  let s = "";
  U.balconies.forEach(([a, b, c, d]) => s += `<rect x="${X(a)}" y="${Y(d)}" width="${(c - a) * sc}" height="${(d - b) * sc}" fill="#11161f" stroke="#3a4658" stroke-dasharray="4 3"/>`);
  for (const [n, rects] of Object.entries(U.rooms)){
    const x = r && r.rooms[n], v = x ? (byHour ? x.hi[S.hour] : x.safe) : null;
    const fill = v === null ? "#2a3445" : ramp(byHour ? hiT(v) : safeT(v)), ink = v !== null && (byHour ? hiT(v) : safeT(v)) > .55 ? "#fff" : v === null ? "#cbd5e1" : "#1a1206";
    const on = S.unitRoom === n;
    rects.forEach(([a, b, c, d], i) => {
      s += `<g class="pick" data-room="${n}" role="button" tabindex="0" aria-label="${n}${v !== null ? `, ${v}${byHour ? " °C" : " safe hours"}` : ""}" style="cursor:pointer">
        <rect x="${X(a)}" y="${Y(d)}" width="${(c - a) * sc}" height="${(d - b) * sc}" fill="${fill}" stroke="${on ? "#ef6a4d" : "#e8edf4"}" stroke-width="${on ? 4 : 2.5}"/>
        ${i === 0 ? `<text x="${X((a + c) / 2)}" y="${Y((b + d) / 2) - 4}" text-anchor="middle" font-family="Inter" font-weight="600" font-size="13" fill="${ink}">${n[0].toUpperCase() + n.slice(1)}</text>
        <text x="${X((a + c) / 2)}" y="${Y((b + d) / 2) + 14}" text-anchor="middle" font-family="JetBrains Mono" font-size="12" fill="${ink}">${v === null ? `${((c - a) * (d - b)).toFixed(1)} m²` : byHour ? `${v} °C` : `${v} h safe`}</text>` : ""}</g>`;
    });
  }
  // openings on the outside walls, from the run's geometry (doors, windows)
  if (r && r.geometry && r.geometry.walls) r.geometry.walls.filter(w => w.kind === "exterior").forEach(w => w.holes.forEach(h => {
    const horiz = w.side === "north" || w.side === "south", col = h.kind === "window" ? "#60a5fa" : "#fbbf24";
    s += horiz ? `<line x1="${X(h.lo)}" x2="${X(h.hi)}" y1="${Y(w.fixed)}" y2="${Y(w.fixed)}" stroke="${col}" stroke-width="5"/>` : `<line y1="${Y(h.lo)}" y2="${Y(h.hi)}" x1="${X(w.fixed)}" x2="${X(w.fixed)}" stroke="${col}" stroke-width="5"/>`;
  }));
  s += `<g font-family="JetBrains Mono" font-size="11" fill="#94a3b8"><text x="${W - pad}" y="${pad - 12}" text-anchor="end">N ↑</text>
    <line x1="${pad}" x2="${pad + sc}" y1="${H - 30}" y2="${H - 30}" stroke="#94a3b8" stroke-width="2"/><text x="${pad + sc + 6}" y="${H - 26}">1 m</text>
    <text x="${pad}" y="${H - 8}">${r ? `<tspan fill="#60a5fa">━</tspan> window  <tspan fill="#fbbf24">━</tspan> door` : "▶ Simulate to colour each room"}</text></g>`;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Plan of ${esc(flatName(S.flat))}, rooms coloured">${s}</svg>`;
}

function unitBox(r){
  if (!r) return `<div class="box"><h3>Room by room</h3>${runPrompt()}</div>`;
  const f = flats(key())[S.flat], s = r.summary, rooms = Object.entries(r.rooms).sort((a, b) => a[1].safe - b[1].safe);
  return `<div class="box"><h3>Room by room · this run</h3><div class="big">${s.safe_hours}<small>of 168 h safe</small></div>
    <div class="row" style="margin-top:8px"><span>Within the model's error</span><b>${s.safe_hours_low}–${s.safe_hours_high} h</b></div>
    <div class="row"><span>Peak felt heat · indoor air</span><b>${s.max_heat_index_c} °C · ${s.max_indoor_temp_c} °C</b></div>
    ${f && !Object.keys(DESIGN).some(designChanged) && f[0] !== s.safe_hours ? `<div class="row"><span>Block run gave</span><b>${f[0]} h</b></div>` : ""}
    <div class="rlist">${rooms.map(([n, x]) => `<button class="rrow ${S.unitRoom === n ? "on" : ""}" data-room="${n}"><i style="background:${roomColour(n)}"></i><span>${n}</span><b>${x.safe} h</b><em>peak ${x.max.toFixed(1)} °C</em></button>`).join("")}</div>
    <p class="note" style="margin:6px 0 0">Safe hours of each room on its own felt heat. Rooms with a ceiling fan (${Object.entries(r.geometry.rooms).filter(([, g]) => g.fan).map(([n]) => n).join(", ") || "none"}) count the fan's cooling; the others do not. The flat's score follows the room the household is in.</p></div>`;
}

function roomsDock(){
  const r = hourly();
  if (!r) return runPrompt("Each room hour by hour: felt heat, air and radiant temperature, air changes.");
  const [field, label, unit] = ROOM_METRICS[S.rooms] || ROOM_METRICS.felt, names = Object.keys(r.rooms);
  const series = names.map(n => ({ v: r.rooms[n][field], c: roomColour(n), w: S.unitRoom === n ? 2.6 : S.unitRoom ? 1 : 1.6 }));
  const all = series.flatMap(x => x.v), lo = Math.floor(Math.min(...all) - 1), hi = Math.ceil(Math.max(...all) + 1);
  const bands = []; r.cut.forEach((c, i) => { if (c && !r.cut[i - 1]) bands.push([i, i + 1]); });
  const c = lines(series, { lo: field === "ach" ? 0 : lo, hi, h: 150, w: 1500, dp: field === "ach" ? 1 : 0, bands, playhead: S.hour, phId: "ph", noDates: S.week === "normal",
    ...(field === "hi" ? { limit: 41, limitLabel: "41 °C unsafe" } : {}) });
  return `<div class="transport"><div class="seg" role="group" aria-label="Show">${Object.entries(ROOM_METRICS).map(([k, [, l]]) => `<button class="${(S.rooms || "felt") === k ? "on" : ""}" data-rooms="${k}">${l}</button>`).join("")}</div>
      <span class="spacer"></span>${legendHtml(names.map(n => [roomColour(n), `${n} · ${r.rooms[n].safe} h safe`]))}</div>
    <svg class="tl" viewBox="0 0 ${c.W} ${c.H}" role="img" aria-label="${label} of each room">${c.svg}</svg>
    <p class="note">${label} (${unit}) of each room of ${esc(flatName(S.flat))}, ${esc(caseName(key()).toLowerCase())}. Felt heat counts the ceiling fan in the rooms that have one. Red bands: power cut (fans off). Click a room in the plan or the list to bring it forward.</p>`;
}
