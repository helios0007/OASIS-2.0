// OASIS 2.0 — climate diagrams on the floor plan, in the manner of DesignBuilder's result plans:
// each room filled by a simulated result with its value written in it, the walls (outside,
// shared, inside), windows and doors, north, a scale bar and a legend.
//
// Data, all from the run shown (nothing is drawn that was not simulated):
//   result.unit.geometry      rooms, walls with their openings (oasis/unit.py geometry)
//   result.unit.rooms[name]   hourly air t, radiant mrt, humidity rh, felt heat hi, air changes ach
//   result.unit.outdoor       hourly outdoor air, wind speed and direction (EnergyPlus Site outputs)
//   radMap (home_sun.js)      the Radiance daylight factor grid, when it has been made
// The hourly diagrams follow the timeline's hour (setHour calls renderDiagrams).
// Uses app.js ($, esc, result, hour, HOURS, limit, hourName, isCut, pad).

const DG_RAMPS = {
  heat: ["#313695", "#74add1", "#e0f3f8", "#fee090", "#f46d43", "#a50026"],     // OASIS 1.0 heatmap gradient
  hours: ["#1a9850", "#a6d96a", "#fee08b", "#f46d43", "#a50026"],
  air: ["#f7fbff", "#c6dbef", "#6baed6", "#2171b5", "#08306b"],
  wet: ["#fff7ec", "#c7e9c0", "#41ab5d", "#006d2c"],
  light: ["#1c2454", "#2a968c", "#fae060"],
  jet: ["#00007f", "#0000ff", "#007fff", "#00ffff", "#7fff7f", "#ffff00", "#ff7f00", "#ff0000", "#7f0000"],   // CFD plots
};
const DIAGRAMS = {
  felt: { label: "Felt heat", unit: "°C", hourly: true, ramp: "heat", lo: 26, hi: 52, mark: () => limit(),
    note: "NWS heat index of each room's air (with the fan's cooling while the power is on). The black tick on the scale is the 41 °C safe limit." },
  over: { label: "Hours unsafe", unit: "h", ramp: "hours", lo: 0, hi: () => HOURS,
    note: "Hours of the tested period with the room's felt heat at or above 41 °C (all hours, whether anyone is in the room or not)." },
  air: { label: "Air temperature", unit: "°C", hourly: true, ramp: "heat", lo: 26, hi: 42,
    note: "Zone mean air temperature (EnergyPlus)." },
  radiant: { label: "Radiant temperature", unit: "°C", hourly: true, ramp: "heat", lo: 26, hi: 42,
    note: "Zone mean radiant temperature: how warm the walls, floor and ceiling feel (EnergyPlus)." },
  rh: { label: "Humidity", unit: "%", hourly: true, ramp: "wet", lo: 40, hi: 90,
    note: "Zone air relative humidity (EnergyPlus)." },
  flow: { label: "Air flow", unit: "ach", hourly: true, ramp: "air", lo: 0, hi: 60,
    note: "Outdoor air through each room, air changes an hour (EnergyPlus AirflowNetwork: open windows and cracks, wind and stack). Arrows: the hour's wind outside, air coming in on the side it blows on and leaving on the far side." },
  wind: { label: "Wind (no fans)", unit: "m/s", hourly: true, ramp: "air", lo: 0, hi: 1, fieldOnly: true,
    note: "Wind through the flat with the fans off: field maps only." },
  daylight: { label: "Daylight", unit: "%", ramp: "light", lo: 0, hi: 10,
    note: "Daylight factor at desk height under an overcast sky (Radiance, the whole floor on a 0.25 m grid). 2 % is the usual minimum for a living room." },
};
let dgKind = "felt", dgShown = false, dgView = "plan";      // dgView: "plan", or a section "x" (A-A) / "y" (B-B)

// ---------------------------------------------------------------- field maps (/api/plan_fields)
// "room": one value per room (EnergyPlus zones). "field": a value at every 0.2 m (oasis/plan_fields.py):
// radiant temperature by view of each surface + sun patches, wind through the plan + fans, felt heat.
let dgDetail = "room", dgFields = {}, dgFieldBusy = null, dgFieldTimer = null;
const DG_FIELD = { felt: "felt", radiant: "mrt", flow: "speed", wind: "wind", air: "air", rh: "rh" };
const DG_FIELD_RANGE = { felt: [30, 50], speed: [0, 2], wind: [0, 1] };
const DG_FIELD_BANDS = 14;
const dgFieldKey = () => { if (!ranFor) return null; const q = JSON.parse(ranFor); delete q.agents; return JSON.stringify(q); };
const dgFieldAt = h => { const k = dgFieldKey(); return k && dgFields[k + "@" + h]; };
function dgFieldWant(h) {
  if (dgDetail !== "field" || !result?.unit?.geometry || result.unit.single_room || dgFieldAt(h)) return;
  clearTimeout(dgFieldTimer);
  dgFieldTimer = setTimeout(() => dgFieldFetch(h), 350);            // wait for the timeline to settle
}
async function dgFieldFetch(h) {
  const k = dgFieldKey();
  if (!k || dgFields[k + "@" + h] || dgFieldBusy === k + "@" + h) return;
  dgFieldBusy = k + "@" + h; renderDiagrams();
  try {
    dgFields[k + "@" + h] = await api("/api/plan_fields", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...JSON.parse(k), hour: h }) });
  } catch (e) {
    toast("The field map failed", { type: "error", detail: e.message });
  }
  if (dgFieldBusy === k + "@" + h) dgFieldBusy = null;
  renderDiagrams();
}
async function dgFieldPng(kind, h) {
  const k = dgFieldKey();
  if (!k) return;
  try {
    const res = await fetch("/api/plan_fields/png", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...JSON.parse(k), hour: h, kind }) });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await res.blob()), download: `oasis_${kind}_${hourName(h).replace(/[^0-9A-Za-z]+/g, "_")}.png` });
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  } catch (e) { toast("The picture failed", { type: "error", detail: e.message }); }
}
function dgFieldRange(fk, F) {
  if (DG_FIELD_RANGE[fk]) return DG_FIELD_RANGE[fk];
  const v = F.fields[fk].flat().filter(x => x !== null).sort((a, b) => a - b);
  const lo = Math.floor(v[0]), hi = Math.ceil(v[Math.floor(v.length * 0.97)]) + 1;     // sun patches go off the top
  return [lo, Math.max(hi, lo + 1)];
}
const dgBand = t => Math.min(DG_FIELD_BANDS - 1, Math.max(0, Math.floor(t * DG_FIELD_BANDS))) / (DG_FIELD_BANDS - 1);

const dgNum = v => typeof v === "function" ? v() : v;
function dgColour(ramp, t) {
  const c = DG_RAMPS[ramp], x = Math.max(0, Math.min(1, t)) * (c.length - 1), i = Math.min(Math.floor(x), c.length - 2), f = x - i;
  const hex = s => [1, 3, 5].map(k => parseInt(s.slice(k, k + 2), 16));
  const a = hex(c[i]), b = hex(c[i + 1]);
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * f)).join(",")})`;
}
const roomName = n => n.replace(/_/g, " ").replace(/\b\w/, ch => ch.toUpperCase());

// The value of one room for a diagram at hour h (null when the run has no such output)
function dgValue(kind, room, h) {
  const F = dgDetail === "field" && DG_FIELD[kind] ? dgFieldAt(h) : null, fr = F?.rooms?.[room];
  if (fr) return { felt: fr.felt_mean, radiant: fr.mrt_mean, flow: fr.speed_mean, wind: fr.speed_mean, air: fr.t, rh: fr.rh }[kind] ?? null;
  const r = result.unit.rooms[room];
  if (!r) return null;
  if (kind === "felt") return r.hi[h];
  if (kind === "air") return r.t[h];
  if (kind === "radiant") return r.mrt[h];
  if (kind === "rh") return r.rh[h];
  if (kind === "flow") return r.ach ? r.ach[h] : null;
  if (kind === "over") return r.hi.filter(v => v >= limit()).length;
  if (kind === "daylight") return dgDaylight()?.per_room?.[room]?.mean_df ?? null;
  return null;
}
function dgDaylight() {
  return typeof radMap !== "undefined" && radMap && radMap.key === radKey() && radMap.data.box ? radMap.data : null;
}
const dgFmt = (kind, v) => v === null || v === undefined ? "–" : kind === "over" ? String(v)
  : kind === "rh" ? String(Math.round(v)) : kind === "flow" ? v.toFixed(v < 10 ? 1 : 0) : v.toFixed(1);

// ---------------------------------------------------------------- the drawing
// Returns an SVG string. print: fixed colours (for the report file) instead of the theme's.
function planSvg(kind, h, { print = false, width = null } = {}) {
  const u = result?.unit, g = u?.geometry;
  if (!g || u.single_room) return "";
  const D = DIAGRAMS[kind];
  const C = print ? { ink: "#1f2937", soft: "#6b7280", party: "#9ca3af", glass: "#0ea5e9", bg: "#ffffff", label: "#111827", halo: "#ffffff" }
    : { ink: "var(--fg)", soft: "var(--muted-fg)", party: "var(--muted-fg)", glass: "#38bdf8", bg: "var(--card)", label: "#0b0f14", halo: "rgba(255,255,255,.75)" };
  const rects = Object.values(g.rooms).flatMap(r => r.rects);
  for (const b of g.balconies || []) rects.push(b.side === "south" ? [b.a0, b.fixed - b.depth, b.a1, b.fixed]
    : b.side === "north" ? [b.a0, b.fixed, b.a1, b.fixed + b.depth] : b.side === "west" ? [b.fixed - b.depth, b.a0, b.fixed, b.a1] : [b.fixed, b.a0, b.fixed + b.depth, b.a1]);
  const x0 = Math.min(...rects.map(r => r[0])), y0 = Math.min(...rects.map(r => r[1]));
  const x1 = Math.max(...rects.map(r => r[2])), y1 = Math.max(...rects.map(r => r[3]));
  const M = 2.7, LEG = 3.2;                                  // margin round the plan, legend band (m)
  const W = x1 - x0 + 2 * M, H = y1 - y0 + 2 * M + LEG;
  const X = x => (x - x0 + M).toFixed(3), Y = y => (y1 - y + M).toFixed(3);   // north up
  const F = dgDetail === "field" && DG_FIELD[kind] ? dgFieldAt(h) : null, fk = DG_FIELD[kind];
  const [lo, hi] = F ? dgFieldRange(fk, F) : [dgNum(D.lo), dgNum(D.hi)];
  const t = v => (v - lo) / (hi - lo || 1);
  const parts = [];

  // Rooms: filled by their value (daylight: the Radiance grid itself; field: the 0.2 m grid)
  const day = kind === "daylight" ? dgDaylight() : null;
  if (F) {
    F.fields[fk].forEach((row, ri) => row.forEach((val, ci) => {
      if (val === null) return;
      parts.push(`<rect x="${X(F.x0 + ci * F.dx)}" y="${Y(F.y0 + (ri + 1) * F.dx)}" width="${(F.dx + 0.012).toFixed(3)}" height="${(F.dx + 0.012).toFixed(3)}" style="fill:${dgColour("jet", dgBand(t(val)))}"/>`);
    }));
  }
  for (const [name, r] of Object.entries(g.rooms)) {
    const v = dgValue(kind, name, h);
    for (const [a, b, c, d] of r.rects) {
      const fill = day || F ? "none" : v === null ? (print ? "#f3f4f6" : "var(--muted)") : dgColour(D.ramp, t(v));
      parts.push(`<rect x="${X(a)}" y="${Y(d)}" width="${(c - a).toFixed(3)}" height="${(d - b).toFixed(3)}" style="fill:${fill}"/>`);
    }
  }
  if (day) {
    const m = day, [bx0, by0, bx1, by1] = m.box, cw = (bx1 - bx0) / m.cols, ch = (by1 - by0) / m.rows;
    m.maps.df.forEach((row, ri) => row.forEach((val, ci) => {
      if (val === null) return;
      parts.push(`<rect x="${X(bx0 + ci * cw)}" y="${Y(by1 - ri * ch)}" width="${(cw + 0.01).toFixed(3)}" height="${(ch + 0.01).toFixed(3)}" style="fill:${dgColour("light", t(val))}"/>`);
    }));
  }
  for (const b of g.balconies || []) {
    const r = b.side === "south" ? [b.a0, b.fixed - b.depth, b.a1, b.fixed] : b.side === "north" ? [b.a0, b.fixed, b.a1, b.fixed + b.depth]
      : b.side === "west" ? [b.fixed - b.depth, b.a0, b.fixed, b.a1] : [b.fixed, b.a0, b.fixed + b.depth, b.a1];
    parts.push(`<rect x="${X(r[0])}" y="${Y(r[3])}" width="${(r[2] - r[0]).toFixed(3)}" height="${(r[3] - r[1]).toFixed(3)}" style="fill:none;stroke:${C.soft};stroke-width:0.05;stroke-dasharray:0.2 0.15"/>`);
  }

  // Walls, with gaps at the openings; windows drawn as glass lines
  const seg = (w, a, b, style) => w.side === "north" || w.side === "south"
    ? `<line x1="${X(a)}" y1="${Y(w.fixed)}" x2="${X(b)}" y2="${Y(w.fixed)}" style="${style}"/>`
    : `<line x1="${X(w.fixed)}" y1="${Y(a)}" x2="${X(w.fixed)}" y2="${Y(b)}" style="${style}"/>`;
  for (const w of g.walls) {
    const style = w.kind === "exterior" ? `stroke:${C.ink};stroke-width:0.24`
      : w.kind === "party" ? `stroke:${C.party};stroke-width:0.3;stroke-dasharray:0.12 0.08` : `stroke:${C.ink};stroke-width:0.11`;
    const holes = [...w.holes].sort((p, q) => p.lo - q.lo);
    let at = w.a0;
    for (const o of holes) { if (o.lo > at) parts.push(seg(w, at, o.lo, style)); at = Math.max(at, o.hi); }
    if (w.a1 > at) parts.push(seg(w, at, w.a1, style));
    for (const o of holes) {
      const glass = o.kind === "window" || o.kind === "ventilator";
      parts.push(seg(w, o.lo, o.hi, glass ? `stroke:${C.glass};stroke-width:0.12` : `stroke:${C.soft};stroke-width:0.03`));
    }
  }

  // Field air flow: small arrows along the wind through the plan (direction only, as in CFD plots)
  if (F && (fk === "speed" || fk === "wind")) {
    const { ux, uy } = F.flow, every = 3, al = F.dx * every * 0.42;
    for (let ri = 1; ri < ux.length; ri += every) for (let ci = 1; ci < ux[ri].length; ci += every) {
      const a = ux[ri][ci], b = uy[ri][ci], sp = Math.hypot(a, b);
      if (sp < 0.02 || F.fields[fk][ri][ci] === null) continue;
      const cx = F.x0 + (ci + 0.5) * F.dx, cy = F.y0 + (ri + 0.5) * F.dx, dx = a / sp * al, dy = b / sp * al;
      const hx = cx + dx, hy = cy + dy, px = -dy * 0.45, py = dx * 0.45;
      parts.push(`<line x1="${X(cx - dx)}" y1="${Y(cy - dy)}" x2="${X(hx)}" y2="${Y(hy)}" style="stroke:#111;stroke-width:0.025"/>`
        + `<path d="M${X(hx)} ${Y(hy)} L${X(hx - dx * 0.5 + px)} ${Y(hy - dy * 0.5 + py)} L${X(hx - dx * 0.5 - px)} ${Y(hy - dy * 0.5 - py)} Z" style="fill:#111"/>`);
    }
  }
  // Air flow: the wind outside, in through the openings it blows on, out through the far ones
  const wind = u.outdoor?.wind_deg, ws = u.outdoor?.wind_ms;
  if (kind === "flow" && wind && !F) {
    const bearing = ((wind[h] - (g.orientation_deg || 0)) * Math.PI) / 180;      // plan bearing the wind comes from
    const from = [Math.sin(bearing), Math.cos(bearing)];
    const NORM = { north: [0, 1], south: [0, -1], east: [1, 0], west: [-1, 0] };
    const arrow = (ax, ay, bx, by, col, wd) => {
      const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, s = 0.28 + wd;
      return `<line x1="${X(ax)}" y1="${Y(ay)}" x2="${X(bx - ux * s * 0.8)}" y2="${Y(by - uy * s * 0.8)}" style="stroke:${col};stroke-width:${wd.toFixed(3)};stroke-linecap:round"/>`
        + `<path d="M${X(bx)} ${Y(by)} L${X(bx - ux * s - uy * s * 0.6)} ${Y(by - uy * s + ux * s * 0.6)} L${X(bx - ux * s + uy * s * 0.6)} ${Y(by - uy * s - ux * s * 0.6)} Z" style="fill:${col}"/>`;
    };
    if (ws[h] > 0.2) {
      for (const w of g.walls.filter(w => w.kind === "exterior")) {
        const n = NORM[w.side], face = n[0] * from[0] + n[1] * from[1];
        for (const o of w.holes.filter(o => o.kind !== "entrance")) {
          if (Math.abs(face) < 0.25) continue;
          const r = result.unit.rooms[w.room], ach = r?.ach ? r.ach[h] : 0, wd = 0.05 + Math.min(ach, 60) / 60 * 0.16;
          const mid = (o.lo + o.hi) / 2, px = w.side === "north" || w.side === "south" ? mid : w.fixed, py = w.side === "north" || w.side === "south" ? w.fixed : mid;
          const L = 1.1;
          parts.push(face > 0 ? arrow(px + n[0] * L, py + n[1] * L, px - n[0] * 0.35, py - n[1] * 0.35, "#0284c7", wd)
                              : arrow(px - n[0] * 0.2, py - n[1] * 0.2, px + n[0] * L, py + n[1] * L, "#0369a1", wd));
        }
      }
    }
    // the wind at the corner: an arrow blowing from its direction
    const cx = x1 + M * 0.62, cy = y1 + M * 0.1, len = 0.8;
    parts.push(arrow(cx + from[0] * len, cy + from[1] * len, cx - from[0] * len, cy - from[1] * len, C.ink, 0.07));
    parts.push(`<text x="${X(cx)}" y="${(+Y(cy) + 1.45).toFixed(3)}" style="fill:${C.ink};font-size:0.36px;text-anchor:middle">wind ${ws[h].toFixed(1)} m/s</text>`);
  }

  // Room labels: name and value
  for (const [name, r] of Object.entries(g.rooms)) {
    const big = r.rects.reduce((p, q) => (q[2] - q[0]) * (q[3] - q[1]) > (p[2] - p[0]) * (p[3] - p[1]) ? q : p);
    const cx = (big[0] + big[2]) / 2, cy = (big[1] + big[3]) / 2, wide = big[2] - big[0];
    const fs = Math.max(0.2, Math.min(0.42, wide / 7)), v = dgValue(kind, name, h);
    const halo = `paint-order:stroke;stroke:${C.halo};stroke-width:${(fs * 0.35).toFixed(3)}px;stroke-linejoin:round`;
    parts.push(`<text x="${X(cx)}" y="${(+Y(cy) - fs * 0.25).toFixed(3)}" style="fill:${C.label};font-size:${fs.toFixed(3)}px;text-anchor:middle;${halo}">${esc(roomName(name))}</text>`);
    const speedy = F && (kind === "flow" || kind === "wind"), unit = speedy ? "m/s" : D.unit;
    const shown = speedy && v !== null ? v.toFixed(2) : dgFmt(kind, v);
    parts.push(`<text x="${X(cx)}" y="${(+Y(cy) + fs * 1.05).toFixed(3)}" style="fill:${C.label};font-size:${(fs * 1.25).toFixed(3)}px;font-weight:700;text-anchor:middle;${halo}">${shown}<tspan style="font-size:${(fs * 0.8).toFixed(3)}px;font-weight:400"> ${unit}</tspan></text>`);
  }

  // The two section lines (A-A east-west, B-B north-south), as drawn by sectionSvg
  for (const axis of ["x", "y"]) {
    const s = sectionLine(g, axis), lab = axis === "x" ? "A" : "B";
    const [ax, ay, bx, by] = axis === "x" ? [x0 - 0.6, s.at, x1 + 0.6, s.at] : [s.at, y0 - 0.6, s.at, y1 + 0.6];
    parts.push(`<line x1="${X(ax)}" y1="${Y(ay)}" x2="${X(bx)}" y2="${Y(by)}" style="stroke:${C.soft};stroke-width:0.035;stroke-dasharray:0.35 0.12 0.06 0.12"/>`
      + [[ax, ay], [bx, by]].map(([px, py]) => `<text x="${X(px + (axis === "x" ? (px < x0 ? -0.25 : 0.25) : 0))}" y="${(+Y(py + (axis === "y" ? (py < y0 ? -0.3 : 0.3) : 0)) + 0.13).toFixed(3)}" style="fill:${C.soft};font-size:0.34px;font-weight:700;text-anchor:middle">${lab}</text>`).join(""));
  }

  // North arrow (true north, the plan turned by its orientation) and a 1 m / 5 m scale bar
  const nx = x0 - M * 0.55, ny = y1 + M * 0.2, rot = -(g.orientation_deg || 0);
  parts.push(`<g transform="translate(${X(nx)} ${Y(ny)}) rotate(${rot})"><circle r="0.55" style="fill:none;stroke:${C.ink};stroke-width:0.04"/>
    <path d="M0 -0.5 L0.22 0.3 L0 0.15 L-0.22 0.3 Z" style="fill:${C.ink}"/><text y="-0.68" style="fill:${C.ink};font-size:0.38px;text-anchor:middle;font-weight:700">N</text></g>`);
  const sx = x0, sy = y0 - M * 0.45, Lb = Math.min(5, Math.floor(x1 - x0));
  parts.push(`<g style="stroke:${C.ink};stroke-width:0.05"><line x1="${X(sx)}" y1="${Y(sy)}" x2="${X(sx + Lb)}" y2="${Y(sy)}"/>${Array.from({ length: Lb + 1 }, (_, i) =>
    `<line x1="${X(sx + i)}" y1="${(+Y(sy) - 0.12).toFixed(3)}" x2="${X(sx + i)}" y2="${(+Y(sy) + 0.12).toFixed(3)}"/>`).join("")}</g>
    <text x="${X(sx + Lb + 0.25)}" y="${(+Y(sy) + 0.13).toFixed(3)}" style="fill:${C.soft};font-size:0.32px">${Lb} m</text>`);

  // Legend: the ramp, its ends, the safe-limit tick
  const ly = y1 - y0 + 2 * M + 0.5, lx = M, lw = Math.min(W - 2 * M, 9), steps = 40;
  const ramp = F ? Array.from({ length: DG_FIELD_BANDS }, (_, i) => `<rect x="${(lx + (i * lw) / DG_FIELD_BANDS).toFixed(3)}" y="${ly.toFixed(3)}" width="${(lw / DG_FIELD_BANDS + 0.01).toFixed(3)}" height="0.38" style="fill:${dgColour("jet", i / (DG_FIELD_BANDS - 1))}"/>`).join("")
    : Array.from({ length: steps }, (_, i) => `<rect x="${(lx + (i * lw) / steps).toFixed(3)}" y="${ly.toFixed(3)}" width="${(lw / steps + 0.01).toFixed(3)}" height="0.38" style="fill:${dgColour(D.ramp, i / (steps - 1))}"/>`).join("");
  const mk = D.mark && (!F || fk === "felt") ? D.mark() : null;
  const tick = mk !== null && mk > lo && mk < hi ? `<line x1="${(lx + t(mk) * lw).toFixed(3)}" y1="${(ly - 0.12).toFixed(3)}" x2="${(lx + t(mk) * lw).toFixed(3)}" y2="${(ly + 0.5).toFixed(3)}" style="stroke:${C.ink};stroke-width:0.07"/>
    <text x="${(lx + t(mk) * lw).toFixed(3)}" y="${(ly + 0.95).toFixed(3)}" style="fill:${C.ink};font-size:0.3px;text-anchor:middle">${mk} limit</text>` : "";
  const when = D.hourly ? hourName(h) + (isCut(h) ? " · power cut" : "") : kind === "daylight" ? "typical year" : `whole period, ${HOURS} h`;
  const lab = F ? { felt: "Felt heat at each point", mrt: "Radiant temperature at each point", speed: "Air speed (wind + fans)", wind: "Wind through the flat (fans off)", air: "Air temperature", rh: "Humidity" }[fk] : D.label;
  const lunit = F && (fk === "speed" || fk === "wind") ? "m/s" : D.unit;
  parts.push(`<text x="${lx.toFixed(3)}" y="${(ly - 0.25).toFixed(3)}" style="fill:${C.ink};font-size:0.36px;font-weight:700">${esc(lab)} <tspan style="font-weight:400;fill:${C.soft}">(${lunit}) · ${esc(when)}</tspan></text>
    ${ramp}${tick}
    <text x="${lx.toFixed(3)}" y="${(ly + 0.85).toFixed(3)}" style="fill:${C.soft};font-size:0.3px">${lo}</text>
    <text x="${(lx + lw).toFixed(3)}" y="${(ly + 0.85).toFixed(3)}" style="fill:${C.soft};font-size:0.3px;text-anchor:end">${hi}${kind === "daylight" || F ? " or more" : ""}</text>`);

  const size = width ? `width="${width}"` : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W.toFixed(3)} ${H.toFixed(3)}" ${size} style="font-family:Inter,Segoe UI,sans-serif;background:${C.bg}" role="img" aria-label="${esc(D.label)} on the floor plan">${parts.join("")}</svg>`;
}

// ---------------------------------------------------------------- sections
// The cut: axis "x" runs east-west (section A-A) at plan y = at; "y" runs north-south (B-B) at
// plan x = at. Through the middle of the largest room, so it crosses the main rooms.
function sectionLine(g, axis) {
  const all = Object.entries(g.rooms).flatMap(([n, r]) => r.rects.map(q => ({ n, q })));
  const big = all.reduce((p, c) => (c.q[2] - c.q[0]) * (c.q[3] - c.q[1]) > (p.q[2] - p.q[0]) * (p.q[3] - p.q[1]) ? c : p);
  const at = axis === "x" ? (big.q[1] + big.q[3]) / 2 : (big.q[0] + big.q[2]) / 2;
  const cuts = all.filter(({ q }) => axis === "x" ? q[1] <= at && at <= q[3] : q[0] <= at && at <= q[2])
    .map(({ n, q }) => ({ room: n, a: axis === "x" ? q[0] : q[1], b: axis === "x" ? q[2] : q[3] })).sort((p, c) => p.a - c.a);
  return { at, cuts };
}

// Sun position at hour h of the run (hour-mean at the half hour, IST, solar time from the longitude)
function sunAt(h) {
  const lat = (typeof climate !== "undefined" && climate.project?.lat) || 13.08, lon = (typeof climate !== "undefined" && climate.project?.lon) || 80.27;
  const d = dayDate(Math.floor(h / 24)), n = Math.round((d - new Date(d.getFullYear(), 0, 0)) / 864e5);
  const rad = Math.PI / 180, dec = 23.45 * Math.sin(rad * 360 / 365 * (284 + n)) * rad;
  const B = rad * 360 / 365 * (n - 81), eot = 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
  const solar = (h % 24) + 0.5 + (4 * (lon - 82.5) + eot) / 60, ha = rad * 15 * (solar - 12), phi = lat * rad;
  const alt = Math.asin(Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.cos(ha));
  const az = Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(phi) - Math.tan(dec) * Math.cos(phi)) + Math.PI;   // from north, clockwise
  return { alt: alt / rad, az: az / rad };
}

function sectionSvg(kind, h, axis, { print = false } = {}) {
  const u = result?.unit, g = u?.geometry;
  if (!g || u.single_room) return "";
  const D = DIAGRAMS[kind];
  const C = print ? { ink: "#1f2937", soft: "#6b7280", ghost: "#d1d5db", glass: "#0ea5e9", bg: "#ffffff", label: "#111827", halo: "#ffffff", sun: "#f59e0b", ground: "#a8a29e" }
    : { ink: "var(--fg)", soft: "var(--muted-fg)", ghost: "var(--border)", glass: "#38bdf8", bg: "var(--card)", label: "#0b0f14", halo: "rgba(255,255,255,.75)", sun: "#fbbf24", ground: "var(--muted-fg)" };
  const { at, cuts } = sectionLine(g, axis);
  if (!cuts.length) return "";
  const storeys = Math.max(1, u.context?.storeys || 1), me = Math.min(storeys, Math.max(1, u.context?.storey || storeys));
  const Hc = g.height_m, SLAB = 0.15, FF = Hc + SLAB;               // ceiling, slab, floor to floor (m)
  const s0 = Math.min(...cuts.map(c => c.a)), s1 = Math.max(...cuts.map(c => c.b));
  const M = 3.4, LEG = 3.0, top = storeys * FF + 0.6;
  const W = s1 - s0 + 2 * M, Hh = top + 1.4 + LEG + 0.8;
  const X = s => (s - s0 + M).toFixed(3), Z = z => (top + 0.9 - z).toFixed(3);       // z up
  const lo = dgNum(D.lo), hi = dgNum(D.hi), t = v => (v - lo) / (hi - lo || 1);
  const sideOf = end => axis === "x" ? (end === "lo" ? "west" : "east") : (end === "lo" ? "south" : "north");
  const parts = [];
  // the wall at a cut boundary (east/west walls for A-A, north/south for B-B), and its openings at the cut
  const wallAt = (pos, room) => g.walls.filter(w => (axis === "x" ? ["east", "west"] : ["north", "south"]).includes(w.side)
    && Math.abs(w.fixed - pos) < 0.05 && w.a0 - 1e-6 <= at && at <= w.a1 + 1e-6 && (!room || w.room === room || w.other === room));
  const holesAt = (pos, room) => wallAt(pos, room).flatMap(w => w.holes.filter(o => o.lo - 1e-6 <= at && at <= o.hi + 1e-6).map(o => ({ ...o, wall: w })));

  // ground, and the storeys of the block: the flat's own storey filled, the others in outline
  parts.push(`<line x1="${X(s0 - M + 0.4)}" y1="${Z(0)}" x2="${X(s1 + M - 0.4)}" y2="${Z(0)}" style="stroke:${C.ground};stroke-width:0.06"/>`);
  for (let k = 1; k <= storeys; k++) {
    const z = (k - 1) * FF, mine = k === me;
    for (const c of cuts) {
      const v = mine ? dgValue(kind, c.room, h) : null;
      const fill = mine ? (v === null ? (print ? "#f3f4f6" : "var(--muted)") : dgColour(D.ramp, t(v))) : "none";
      parts.push(`<rect x="${X(c.a)}" y="${Z(z + Hc)}" width="${(c.b - c.a).toFixed(3)}" height="${Hc.toFixed(3)}" style="fill:${fill};stroke:${mine ? "none" : C.ghost};stroke-width:0.03"/>`);
    }
    parts.push(`<rect x="${X(s0 - 0.12)}" y="${Z(z + Hc + SLAB)}" width="${(s1 - s0 + 0.24).toFixed(3)}" height="${SLAB}" style="fill:${mine || k === me + 1 || (k === storeys && me === storeys) ? C.ink : C.ghost}"/>`);
    parts.push(`<text x="${X(s0 - 0.35)}" y="${Z(z + Hc / 2)}" style="fill:${mine ? C.ink : C.soft};font-size:0.3px;text-anchor:end;font-weight:${mine ? 700 : 400}">${k === storeys ? "roof · " : ""}storey ${k}${k === 1 ? " · ground" : ""}</text>`);
  }
  // the flat's walls: outside ends thick, inside walls thin, with gaps and glass where the cut meets openings
  const z0 = (me - 1) * FF;
  const bounds = [...new Set(cuts.flatMap(c => [c.a, c.b]).map(v => Math.round(v * 1000) / 1000))].sort((p, q) => p - q);
  for (const pos of bounds) {
    const outside = pos <= s0 + 1e-3 || pos >= s1 - 1e-3 || !cuts.some(c => c.a < pos - 1e-3 && c.b > pos + 1e-3) && cuts.filter(c => Math.abs(c.a - pos) < 1e-3 || Math.abs(c.b - pos) < 1e-3).length < 2;
    const w = outside ? 0.24 : 0.11, holes = holesAt(pos).sort((p, q) => p.z0 - q.z0);
    let z = 0;
    for (const o of holes) { if (o.z0 > z) parts.push(`<rect x="${(+X(pos) - w / 2).toFixed(3)}" y="${Z(z0 + o.z0)}" width="${w}" height="${(o.z0 - z).toFixed(3)}" style="fill:${C.ink}"/>`); z = Math.max(z, o.z1); }
    if (Hc > z) parts.push(`<rect x="${(+X(pos) - w / 2).toFixed(3)}" y="${Z(z0 + Hc)}" width="${w}" height="${(Hc - z).toFixed(3)}" style="fill:${C.ink}"/>`);
    for (const o of holes) if (o.kind === "window" || o.kind === "ventilator")
      parts.push(`<line x1="${X(pos)}" y1="${Z(z0 + o.z0)}" x2="${X(pos)}" y2="${Z(z0 + o.z1)}" style="stroke:${C.glass};stroke-width:0.09"/>`);
  }
  // room names and values
  for (const c of cuts) {
    const v = dgValue(kind, c.room, h), cx = (c.a + c.b) / 2, fs = Math.max(0.18, Math.min(0.36, (c.b - c.a) / 6));
    const halo = `paint-order:stroke;stroke:${C.halo};stroke-width:${(fs * 0.35).toFixed(3)}px;stroke-linejoin:round`;
    parts.push(`<text x="${X(cx)}" y="${Z(z0 + Hc * 0.62)}" style="fill:${C.label};font-size:${fs.toFixed(3)}px;text-anchor:middle;${halo}">${esc(roomName(c.room))}</text>
      <text x="${X(cx)}" y="${(+Z(z0 + Hc * 0.62) + fs * 1.35).toFixed(3)}" style="fill:${C.label};font-size:${(fs * 1.2).toFixed(3)}px;font-weight:700;text-anchor:middle;${halo}">${dgFmt(kind, v)}<tspan style="font-size:${(fs * 0.8).toFixed(3)}px;font-weight:400"> ${D.unit}</tspan></text>`);
  }

  // the sun at that hour, seen in the plane of the section
  const sun = sunAt(h), turn = g.orientation_deg || 0, azp = (sun.az - turn) * Math.PI / 180;
  const along = axis === "x" ? Math.sin(azp) : Math.cos(azp);          // + : the sun is on the east (A-A) / north (B-B) side
  if (sun.alt > 1) {
    const app = Math.atan(Math.tan(sun.alt * Math.PI / 180) / Math.max(Math.abs(along), 0.05));
    const fromHi = along > 0, ex = fromHi ? s1 : s0, ez = z0 + Hc * 0.55, L = 2.6;
    const sx = ex + (fromHi ? 1 : -1) * L * Math.cos(app), sz = ez + L * Math.sin(app);
    parts.push(`<line x1="${X(sx)}" y1="${Z(sz)}" x2="${X(ex)}" y2="${Z(ez)}" style="stroke:${C.sun};stroke-width:0.06;stroke-dasharray:0.2 0.1"/>
      <circle cx="${X(sx)}" cy="${Z(sz)}" r="0.28" style="fill:${C.sun}"/>
      <text x="${X(sx)}" y="${(+Z(sz) - 0.42).toFixed(3)}" style="fill:${C.ink};font-size:0.28px;text-anchor:middle">sun ${Math.round(sun.alt)}° up${Math.abs(along) < 0.2 ? ", almost along the cut" : ""}</text>`);
  } else {
    parts.push(`<text x="${X(s1 + M * 0.5)}" y="${Z(top)}" style="fill:${C.soft};font-size:0.28px;text-anchor:middle">sun down</text>`);
  }
  // outdoor air and, for the air flow diagram, the wind across the section
  const out = u.outdoor?.t?.[h], wd = u.outdoor?.wind_deg?.[h], ws = u.outdoor?.wind_ms?.[h];
  if (out !== undefined) parts.push(`<text x="${X(s0 - M * 0.55)}" y="${Z(-0.45)}" style="fill:${C.ink};font-size:0.3px;text-anchor:middle">outdoor ${out.toFixed(1)} °C</text>`);
  if (kind === "flow" && wd !== undefined && ws > 0.2) {
    const b = (wd - turn) * Math.PI / 180, comp = axis === "x" ? Math.sin(b) : Math.cos(b);   // + : wind from the east / north
    if (Math.abs(comp) > 0.15) {
      const zz = z0 + 1.5, inX = comp > 0 ? s1 : s0, outX = comp > 0 ? s0 : s1, dir = comp > 0 ? -1 : 1;
      const arr = (a, b2, col) => `<line x1="${X(a)}" y1="${Z(zz)}" x2="${X(b2 - dir * 0.25)}" y2="${Z(zz)}" style="stroke:${col};stroke-width:0.09"/><path d="M${X(b2)} ${Z(zz)} l${(-dir * 0.32).toFixed(2)} -0.2 l0 0.4 Z" style="fill:${col}"/>`;
      parts.push(arr(inX - dir * 1.6, inX - dir * 0.1, "#0284c7") + arr(outX + dir * 0.1, outX + dir * 1.6, "#0369a1"));
    }
    parts.push(`<text x="${X(s1 + M * 0.5)}" y="${Z(z0 + Hc + 0.6)}" style="fill:${C.ink};font-size:0.28px;text-anchor:middle">wind ${ws.toFixed(1)} m/s</text>`);
  }
  // title and legend
  const lab = axis === "x" ? "A–A, west to east" : "B–B, south to north";
  const ly = top + 1.6, lx = M, lw = Math.min(W - 2 * M, 8), steps = 40;
  const mk = D.mark ? D.mark() : null;
  const when = D.hourly ? hourName(h) + (isCut(h) ? " · power cut" : "") : kind === "daylight" ? "typical year" : `whole period, ${HOURS} h`;
  parts.push(`<text x="${lx}" y="${(ly - 0.3).toFixed(3)}" style="fill:${C.ink};font-size:0.32px;font-weight:700">Section ${lab} · ${esc(D.label)} (${D.unit})</text>`
    + `<text x="${lx}" y="${(ly + 1.3).toFixed(3)}" style="fill:${C.soft};font-size:0.28px">${esc(when)}</text>`
    + Array.from({ length: steps }, (_, i) => `<rect x="${(lx + i * lw / steps).toFixed(3)}" y="${ly.toFixed(3)}" width="${(lw / steps + 0.01).toFixed(3)}" height="0.34" style="fill:${dgColour(D.ramp, i / (steps - 1))}"/>`).join("")
    + (mk !== null && mk > lo && mk < hi ? `<line x1="${(lx + t(mk) * lw).toFixed(3)}" y1="${(ly - 0.1).toFixed(3)}" x2="${(lx + t(mk) * lw).toFixed(3)}" y2="${(ly + 0.45).toFixed(3)}" style="stroke:${C.ink};stroke-width:0.06"/>` : "")
    + `<text x="${lx}" y="${(ly + 0.8).toFixed(3)}" style="fill:${C.soft};font-size:0.28px">${lo}</text><text x="${(lx + lw).toFixed(3)}" y="${(ly + 0.8).toFixed(3)}" style="fill:${C.soft};font-size:0.28px;text-anchor:end">${hi}</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W.toFixed(3)} ${Hh.toFixed(3)}" style="font-family:Inter,Segoe UI,sans-serif;background:${C.bg}" role="img" aria-label="Section ${lab}, ${esc(D.label)}">${parts.join("")}</svg>`;
}

// A small table of every room for the diagram shown (the numbers behind the colours)
function dgTable(kind, h) {
  const rooms = Object.keys(result.unit.geometry.rooms);
  const D = DIAGRAMS[kind];
  return `<table class="dg-table sm"><thead><tr><th>Room</th><th>${esc(D.label)}</th><th>Peak felt</th><th>Hours ≥ ${limit()} °C</th></tr></thead><tbody>${rooms.map(n => {
    const r = result.unit.rooms[n];
    return `<tr><td>${esc(roomName(n))}</td><td class="mono">${dgFmt(kind, dgValue(kind, n, h))} ${D.unit}</td><td class="mono">${Math.max(...r.hi).toFixed(1)} °C</td><td class="mono">${r.hi.filter(v => v >= limit()).length}</td></tr>`;
  }).join("")}</tbody></table>`;
}

// The spread inside each room for the field shown
function dgFieldTable(F) {
  return `<table class="dg-table sm"><thead><tr><th>Room</th><th>Felt heat</th><th>Radiant</th><th>Air speed</th></tr></thead><tbody>${Object.entries(F.rooms).map(([n, r]) =>
    `<tr><td>${esc(roomName(n))}</td><td class="mono">${r.felt_min.toFixed(0)}–${r.felt_max > 55 ? "55+" : r.felt_max.toFixed(0)} °C</td><td class="mono">${r.mrt_min.toFixed(1)}–${r.mrt_max.toFixed(1)} °C</td><td class="mono">${r.speed_mean.toFixed(2)} m/s</td></tr>`).join("")}</tbody></table>
    <p class="muted sm">${Object.values(F.rooms).some(r => r.felt_max > 55) ? "55+: a sun patch, where the heat index formula is used far outside its range; read it as dangerous, not as a number. " : ""}Outdoor ${F.outdoor.t.toFixed(1)} °C, wind ${F.outdoor.wind_ms.toFixed(1)} m/s from ${Math.round(F.outdoor.wind_deg)}°; ${F.cut ? "power cut, fans off" : "fans on"}${F.sun.alt > 0 ? `; sun ${Math.round(F.sun.alt)}° up, ${Math.round(F.sun.dni)} W/m² beam (+${F.sun.delta_mrt.toFixed(1)} °C radiant where it lands)` : ""}.</p>`;
}

// ---------------------------------------------------------------- the view in the centre
function renderDiagrams() {
  const box = $("plan-dg");
  if (!box || !dgShown) return;
  if (!result?.unit?.geometry || result.unit.single_room) {
    box.innerHTML = `<div class="dg-empty"><p>The plan diagrams need a flat drawn room by room.</p><p class="muted sm">Pick a flat of the block in step 3 (or import a plan), then run it.</p></div>`;
    return;
  }
  const kind = dgKind === "daylight" || DIAGRAMS[dgKind] ? dgKind : "felt";
  const D = DIAGRAMS[kind];
  const needLight = kind === "daylight" && !dgDaylight();
  const fieldOn = dgDetail === "field" && !!DG_FIELD[kind];
  const view = kind === "daylight" || fieldOn ? "plan" : dgView;      // daylight and fields are floor grids: plan only
  if (fieldOn) dgFieldWant(hour);
  const F = fieldOn ? dgFieldAt(hour) : null, busy = fieldOn && !F;
  const detail = [["room", "Per room"], ["field", "Field"]].map(([k, l]) =>
    `<button type="button" class="tool" data-dgdetail="${k}" aria-pressed="${k === dgDetail}" title="${k === "field" ? "A value at every 0.2 m: radiant temperature, wind and fans, felt heat" : "One value per room (EnergyPlus zones)"}">${l}</button>`).join("");
  const tabs = Object.entries(DIAGRAMS).filter(([k, d]) => !d.fieldOnly || dgDetail === "field").map(([k, d]) => `<button type="button" class="tool" data-dg="${k}" aria-pressed="${k === kind}">${esc(d.label)}</button>`).join("");
  const views = [["plan", "Plan"], ["x", "Section A–A"], ["y", "Section B–B"]].map(([k, l]) =>
    `<button type="button" class="tool" data-dgview="${k}" aria-pressed="${k === view}" ${kind === "daylight" && k !== "plan" ? "disabled" : ""}>${l}</button>`).join("");
  const drawing = busy ? `<div class="dg-empty"><p>${dgFieldBusy ? "Working out the field at " + esc(hourName(hour)) + "…" : "Field map at " + esc(hourName(hour))}</p><p class="muted sm">EnergyPlus with each surface's temperature and each window's air flow, then the flow through the plan: about 20 s for a new hour.</p></div>`
    : needLight ? `<div class="dg-empty"><p>No daylight map yet.</p><p class="muted sm">Radiance works out the whole floor in about 10 s.</p>
        <button type="button" class="btn btn-outline" id="rad-run" ${typeof radBusy !== "undefined" && radBusy ? "disabled" : ""}>${typeof radBusy !== "undefined" && radBusy ? "Running Radiance…" : "Make the daylight map"}</button></div>`
    : view === "plan" ? planSvg(kind, hour) : sectionSvg(kind, hour, view);
  const png = F ? `<span class="u-sep"></span><button type="button" class="tool" data-dgpng="${DG_FIELD[kind]}" title="Download this field as a picture (PNG)">PNG</button>` : "";
  box.innerHTML = `<div class="dg-bar card-glass" role="toolbar" aria-label="Diagram">${detail}<span class="u-sep"></span>${views}<span class="u-sep"></span>${tabs}${png}</div>
    <div class="dg-body">
      <div class="dg-plan">${drawing}</div>
      <div class="dg-side">
        <p class="sm">${esc(F ? F.notes[DG_FIELD[kind]] || D.note : D.note)}</p>
        ${F ? dgFieldTable(F) : needLight || busy ? "" : dgTable(kind, hour)}
        <p class="muted sm">${D.hourly ? "Move the timeline below to see another hour." : ""} ${view === "plan" ? "Walls: black outside, dashed shared with the next flat, thin inside; blue lines are windows; A and B mark the sections." : "The flat's storey is filled, the other storeys of the block in outline; blue lines are windows; the dashed yellow line is the sun at that hour, in the plane of the cut."} ${esc(result.unit.geometry.name || "")}</p>
      </div>
    </div>`;
}

function showDiagrams(on) {
  dgShown = on;
  $("plan-dg").hidden = !on;
  $("stage").classList.toggle("dg-on", on);
  $("v3-view-dg")?.setAttribute("aria-pressed", String(on));
  if (on) { $("v3-view-3d").setAttribute("aria-pressed", "false"); $("v3-view-plan").setAttribute("aria-pressed", "false"); renderDiagrams(); }
}

document.addEventListener("click", e => {
  const b = e.target.closest?.("[data-dg]");
  if (b) { dgKind = b.dataset.dg; renderDiagrams(); return; }
  const dd = e.target.closest?.("[data-dgdetail]");
  if (dd) { dgDetail = dd.dataset.dgdetail; if (dgDetail === "room" && dgKind === "wind") dgKind = "flow"; renderDiagrams(); return; }
  const pg = e.target.closest?.("[data-dgpng]");
  if (pg) { dgFieldPng(pg.dataset.dgpng, hour); return; }
  const v = e.target.closest?.("[data-dgview]");
  if (v) { dgView = v.dataset.dgview; renderDiagrams(); return; }
  if (e.target.closest?.("#v3-view-dg")) { showDiagrams(true); return; }
  if (e.target.closest?.("#v3-view-3d, #v3-view-plan")) showDiagrams(false);
});
