// ---------------- Map (home): the urban analysis laid out on the zone, as OASIS 1.0 did ----------------
// MapLibre map of the city (OpenFreeMap streets, Overture building footprints). The zone (a circle or a
// polygon drawn on the map) is read by the server: /api/urban/map (satellite heights, sky view, sun, land
// cover, Landsat surface), /api/urban/exposure (OASIS 1.0's index, per building), /api/urban/outdoor
// (UTCI and shade by hour). Buildings in the zone are coloured by score, the ground layer is clipped to it,
// and the side panel counts the zone: mean, tiers, drivers, decision gate, the selected building.
let Z = null, MAP = null, MAPDIV = null, mapReady = false, SITE = null, OVERTURE = null;
const KY = 110540, kx = lat => 111320 * Math.cos(lat * Math.PI / 180);
const toLngLat = (x, y, p) => [p.lon + x / kx(p.lat), p.lat + y / KY];
const toLocal = ([lon, lat], p) => [(lon - p.lon) * kx(p.lat), (lat - p.lat) * KY];
function inPoly(x, y, ring){
  let ins = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++){
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) ins = !ins;
  }
  return ins;
}
const zoneOf = () => Z && Z.place.zone;                      // corners in metres from the place's centre, or null (circle)
const zin = (x, y) => zoneOf() ? inPoly(x, y, zoneOf()) : Math.hypot(x, y) <= Z.place.radius_m;
const ringOf = () => zoneOf() || Array.from({ length: 96 }, (_, k) => [Z.place.radius_m * Math.cos(k * Math.PI / 48), Z.place.radius_m * Math.sin(k * Math.PI / 48)]);
const polyArea = r => Math.abs(r.reduce((a, [x, y], i) => { const [x2, y2] = r[(i + 1) % r.length]; return a + x * y2 - x2 * y; }, 0) / 2);
const EXP_STOPS = [[0, [255, 255, 204]], [3, [255, 237, 160]], [4, [254, 178, 76]], [5, [253, 141, 60]], [6, [252, 78, 42]], [7, [227, 26, 28]], [8.5, [177, 0, 38]], [10, [128, 0, 38]]];
function stopRgb(stops, v){
  v = Math.max(stops[0][0], Math.min(stops[stops.length - 1][0], v));
  for (let i = 1; i < stops.length; i++) if (v <= stops[i][0]){ const [a, ca] = stops[i - 1], [b, cb] = stops[i], u = (v - a) / (b - a || 1); return ca.map((c, k) => Math.round(c + (cb[k] - c) * u)); }
  return stops[stops.length - 1][1];
}
const expRgb = s => stopRgb(EXP_STOPS, s);
const HEIGHT_STOPS = [[0, [253, 224, 176]], [9, [243, 156, 79]], [18, [212, 84, 31]], [36, [122, 35, 6]]];
const rgbCss = c => `rgb(${c.join(",")})`;
const stopsCss = stops => `linear-gradient(90deg,${stops.map(([t, c]) => `${rgbCss(c)} ${(t - stops[0][0]) / (stops[stops.length - 1][0] - stops[0][0]) * 100}%`).join(",")})`;
// the colour keys of the current tool (urban.js RAMPS, COVER, UTCI_STEPS), so both tools read the same
const RAMPS = { sky: [[0, [44, 18, 84]], [0.5, [176, 68, 120]], [1, [255, 236, 170]]], sun: [[0, [28, 52, 110]], [0.5, [92, 160, 190]], [0.8, [250, 214, 110]], [1, [255, 140, 40]]], surface: [[0, [255, 240, 170]], [0.5, [244, 130, 50]], [1, [120, 12, 20]]] };
const COVER = { 10: ["Trees", [27, 127, 59]], 20: ["Low green", [155, 211, 107]], 30: ["Low green", [155, 211, 107]], 40: ["Low green", [155, 211, 107]], 50: ["Built", [200, 194, 188]], 60: ["Bare ground", [222, 200, 140]], 80: ["Water", [59, 143, 217]], 90: ["Low green", [155, 211, 107]], 95: ["Trees", [27, 127, 59]] };
const UTCI_STEPS = [[26, [233, 228, 212], "No heat stress"], [32, [241, 210, 122], "Moderate"], [38, [233, 162, 59], "Strong"], [46, [200, 69, 45], "Very strong"], [null, [79, 21, 21], "Extreme"]];
const utciRgb = v => UTCI_STEPS.find(([hi]) => hi === null || v < hi)[1];
const hourLabel = h => h === "max" ? "hottest of the day" : h === "sun" ? "sun hours, whole day" : `${String(h).padStart(2, "0")}:00`;
const meanOf = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : NaN;
const pctOf = v => `${Math.round(v * 100)} %`;

// SOLWEIG grids come as base64 int16 tenths of a degree (oasis/solweig.py): rows of a Float32Array, NaN = left out
function unpack(b64, n){
  const bin = atob(b64), a = new Int16Array(bin.length / 2), dv = new DataView(new ArrayBuffer(bin.length));
  for (let i = 0; i < bin.length; i++) dv.setUint8(i, bin.charCodeAt(i));
  for (let i = 0; i < a.length; i++) a[i] = dv.getInt16(2 * i, true);
  const f = Float32Array.from(a, v => v === -32768 ? NaN : v / 10);
  return Array.from({ length: n }, (_, i) => f.subarray(i * n, (i + 1) * n));
}
const SOL_HOURS = ["9", "11", "12", "15", "18", "21", "max"];
const TMRT_STOPS = [[25, [255, 240, 170]], [45, [244, 130, 50]], [60, [200, 40, 30]], [75, [90, 10, 20]]];
const WIND_STOPS = [[0, [70, 40, 110]], [1, [60, 110, 170]], [2.5, [90, 180, 190]], [5, [225, 245, 230]]];
const useSol = () => Z && Z.sol && (S.zsrc || "solweig") === "solweig";
// One ground layer: its grid (row 0 = north), where it lies (metres from the centre), colours and key
function groundLayer(name){
  const sq = (half, v) => ({ v, x0: -half, x1: half, y0: -half, y1: half });
  if ((name === "utci" || name === "tmrt") && useSol()){ const o = Z.sol, h = SOL_HOURS.includes(S.zhour) ? S.zhour : String(o.summary.hottest_hour), tm = name === "tmrt";
    const g = (tm ? o.tmrt : o.utci)[h] || (tm ? o.tmrt : o.utci).max, sq0 = { v: g, x0: -o.half_m, x1: o.half_m, y0: -o.half_m, y1: o.half_m };
    return { ...sq0, col: v => Number.isNaN(v) ? null : tm ? stopRgb(TMRT_STOPS, v) : utciRgb(v), label: tm ? "Radiant temperature (Tmrt)" : "Outdoor heat (UTCI)", hours: SOL_HOURS, hour: h, src: "SOLWEIG",
      key: tm ? `<div class="lramp"><span>25 °C</span><i style="background:${stopsCss(TMRT_STOPS)}"></i><span>75 °C</span></div>` : `<div class="lkey">${UTCI_STEPS.map(([, c, t2]) => `<span><i style="background:${rgbCss(c)}"></i>${t2}</span>`).join("")}</div>`,
      note: `${o.model}. 2 m cells, ${hourLabel(h)} of the average day of the heatwave week (airport air, sun of ${o.date}): sun and shade from buildings and trees, sky view, long-wave from ground and walls. Inputs: ${o.inputs.join("; ")}.`,
      stat: v => tm ? [[`Mean, ${hourLabel(h)}`, `${meanOf(v).toFixed(1)} °C`], ["Air temperature at the hottest hour", `${o.summary.air_at_hottest_c} °C`]]
                    : [[`Mean, ${hourLabel(h)}`, `${meanOf(v).toFixed(1)} °C`], ["Ground in extreme heat stress", pctOf(v.filter(x => x >= 46).length / v.length)]] }; }
  if (name === "wind" && Z && Z.sol && Z.sol.wind){ const o = Z.sol, hs = SOL_HOURS.filter(h => h !== "max"), h = hs.includes(S.zhour) ? S.zhour : String(o.summary.hottest_hour), w = o.summary.wind_at_hottest_ms || {};
    return { v: o.wind[h], x0: -o.half_m, x1: o.half_m, y0: -o.half_m, y1: o.half_m, col: v => Number.isNaN(v) ? null : stopRgb(WIND_STOPS, v), label: "Wind at street level (10 m equivalent)", hours: hs, hour: h, src: "SOLWEIG",
      key: `<div class="lramp"><span>0 m/s</span><i style="background:${stopsCss(WIND_STOPS)}"></i><span>5 m/s</span></div>`,
      note: `The airport's 10 m wind (average day of the heatwave week) slowed cell by cell in the wakes of buildings and trees: SOLWEIG-GPU's directional wind coefficients (every 30°, reference roughness ${o.summary.z0_ref_m} m, open airport). This wind feeds the UTCI map. Not a CFD wind field: no channelling or corner speed-up.`,
      stat: v => [[`Mean, ${hourLabel(h)}`, `${meanOf(v).toFixed(1)} m/s`], ["Airport station, same hour", `${o.summary.station_wind_by_hour[+h]} m/s`], ["Hottest hour: 10 % / 90 % of the ground", `${w.p10} / ${w.p90} m/s`]] }; }
  if (name === "tmrt" || name === "wind") return null;
  if (name === "utci" && Z.utci){ const hs = Object.keys(Z.utci.hours).concat("max"), h = hs.includes(S.zhour) ? S.zhour : String(Z.utci.hottest), g = h === "max" ? Z.utci.max : Z.utci.hours[h];
    return { ...sq(Z.utci.half, g), col: v => v === null ? null : utciRgb(v), label: "Outdoor heat (UTCI), screening", hours: hs, hour: h, src: "screening",
      key: `<div class="lkey">${UTCI_STEPS.map(([, c, t]) => `<span><i style="background:${rgbCss(c)}"></i>${t}</span>`).join("")}</div>`,
      note: `Felt outdoor heat for a person on the open ground, 4 m cells, average day of the heatwave week (airport air), ${hourLabel(h)}. Screening map: shade from the satellite heights and tree canopy, ground heat from Landsat.`,
      stat: v => [[`Mean, ${hourLabel(h)}`, `${meanOf(v).toFixed(1)} °C`], ["Ground in extreme heat stress", pctOf(v.filter(x => x >= 46).length / v.length)]] }; }
  if (name === "shade" && Z.shade){ const hs = Object.keys(Z.shade.hours).concat("sun"), h = hs.includes(S.zshade) ? S.zshade : hs[Math.min(1, hs.length - 1)], sun = h === "sun", g = sun ? Z.shade.sun : Z.shade.hours[h], sr = RAMPS.sun.map(([t, c]) => [t * 13, c]);
    return { ...sq(Z.shade.half, g), col: v => v === null ? null : sun ? stopRgb(sr, v) : v ? [38, 60, 110] : [250, 214, 110], label: "Shade", hours: hs, hour: h,
      key: sun ? `<div class="lramp"><span>0 h</span><i style="background:${stopsCss(sr)}"></i><span>13 h</span></div>` : `<div class="lkey"><span><i style="background:rgb(250,214,110)"></i>Sun</span><span><i style="background:rgb(38,60,110)"></i>Shade</span></div>`,
      note: sun ? "Hours of direct sun on each 4 m cell over 4 May." : `Shade on the open ground at ${hourLabel(h)} on 4 May, from the buildings and tree crowns.`,
      stat: v => sun ? [["Mean sun on the ground", `${meanOf(v).toFixed(1)} h`]] : [[`Open ground in shade, ${hourLabel(h)}`, pctOf(v.filter(Boolean).length / v.length)]] }; }
  if (name === "sky" && Z.sky) return { ...sq(Z.sky.half_m, Z.sky.sky_view_pct), col: v => v < 0 ? null : stopRgb(RAMPS.sky.map(([t, c]) => [t * 100, c]), v), label: "Sky view",
    key: `<div class="lramp"><span>0 %</span><i style="background:${stopsCss(RAMPS.sky)}"></i><span>100 %</span></div>`,
    note: "How much sky a point on the ground sees, 4 m cells, from the satellite heights and tree crowns. Low values hold heat at night.", stat: v => [["Mean sky view of the open ground", `${meanOf(v).toFixed(0)} %`]] };
  if (name === "sun" && Z.sky) return { ...sq(Z.sky.half_m, Z.sky.sun_hours), col: v => v < 0 ? null : stopRgb(RAMPS.sun.map(([t, c]) => [t * Z.sky.day_hours, c]), v), label: "Sun hours",
    key: `<div class="lramp"><span>0 h</span><i style="background:${stopsCss(RAMPS.sun)}"></i><span>${Z.sky.day_hours} h</span></div>`, note: "Hours of direct sun on the ground on 4 May, 4 m cells.", stat: v => [["Mean direct sun", `${meanOf(v).toFixed(1)} of ${Z.sky.day_hours} h`]] };
  if (name === "surface" && Z.surface){ const s = Z.surface, c = s.corners.map(q => toLocal(q, Z.place)), xs = c.map(q => q[0]), ys = c.map(q => q[1]);
    return { v: s.temp_c, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), col: v => v === null ? null : stopRgb(RAMPS.surface.map(([t, k]) => [s.low_c + t * (s.high_c - s.low_c), k]), v), label: "Ground temperature",
      key: `<div class="lramp"><span>${s.low_c} °C</span><i style="background:${stopsCss(RAMPS.surface)}"></i><span>${s.high_c} °C</span></div>`,
      note: `Roof and ground surface temperature, Landsat ${s.date} at ${s.local_time}, 30 m squares: mid-morning surfaces, not the air.`, stat: v => [["Mean surface", `${meanOf(v).toFixed(1)} °C`]] }; }
  if (name === "cover" && Z.cover){ const c = Z.cover, [w, so, e, n] = c.bounds, sw = toLocal([w, so], Z.place), ne = toLocal([e, n], Z.place), seen = [...new Map(Object.values(COVER).map(([l, rgb]) => [l, rgb])).entries()];
    return { v: c.classes, x0: sw[0], x1: ne[0], y0: sw[1], y1: ne[1], col: v => COVER[v] ? COVER[v][1] : null, label: "Land cover",
      key: `<div class="lkey">${seen.map(([l, rgb]) => `<span><i style="background:${rgbCss(rgb)}"></i>${l}</span>`).join("")}</div>`,
      note: `ESA WorldCover ${c.year}, 10 m squares. Street trees inside built squares are missed: read the green as a lower bound.`,
      stat: v => { const by = {}; v.forEach(x => { const l = (COVER[x] || ["Other"])[0]; by[l] = (by[l] || 0) + 1; }); return Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([l, k]) => [l, pctOf(k / v.length)]); } }; }
  return null;
}
function groundValues(L){
  const rows = L.v.length, cols = L.v[0].length, cwd = (L.x1 - L.x0) / cols, chh = (L.y1 - L.y0) / rows, out = [];
  for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++){
    const v = L.v[i][j]; if (v === null || v === undefined || Number.isNaN(v) || L.col(v) === null) continue;
    if (zin(L.x0 + (j + .5) * cwd, L.y1 - (i + .5) * chh)) out.push(v);
  }
  return out;
}
const GPX = 1400;
function groundImage(L, op){
  const half = Z.place.radius_m + 90, cv = document.createElement("canvas"); cv.width = cv.height = GPX;
  const ctx = cv.getContext("2d"), k = GPX / (2 * half), px = x => (x + half) * k, py = y => (half - y) * k;
  if (L){
    const rows = L.v.length, cols = L.v[0].length, sm = document.createElement("canvas"); sm.width = cols; sm.height = rows;
    const sc = sm.getContext("2d"), img = sc.createImageData(cols, rows);
    L.v.forEach((row, i) => row.forEach((v, j) => { const c = v === null || v === undefined || Number.isNaN(v) ? null : L.col(v), p = 4 * (i * cols + j); if (c){ img.data[p] = c[0]; img.data[p + 1] = c[1]; img.data[p + 2] = c[2]; img.data[p + 3] = Math.round(255 * op); } }));
    sc.putImageData(img, 0, 0); ctx.imageSmoothingEnabled = false;
    ctx.drawImage(sm, px(L.x0), py(L.y1), (L.x1 - L.x0) * k, (L.y1 - L.y0) * k);
    ctx.globalCompositeOperation = "destination-in";
    ctx.beginPath(); ringOf().forEach(([x, y], i) => i ? ctx.lineTo(px(x), py(y)) : ctx.moveTo(px(x), py(y))); ctx.closePath(); ctx.fill();
  }
  return { url: cv.toDataURL(), coordinates: [[-half, half], [half, half], [half, -half], [-half, -half]].map(([x, y]) => toLngLat(x, y, Z.place)) };
}
function zoneStats(){
  const b = Z.basis, inz = Z.zone.filter(x => x.s !== null && zin(x.x, x.y));
  if (!inz.length) return null;
  const sc = inz.map(x => x.s), m = meanOf(sc), tiers = {};
  b.tiers.forEach(t => tiers[t.name] = 0); inz.forEach(x => tiers[x.t]++);
  const drivers = b.factors.map(f => ({ factor: f.factor, label: f.label, rule: f.rule, max: f.weight * 10, points: meanOf(inz.map(x => (x.f[f.factor] || [0])[0])) })).sort((a, c) => c.points - a.points);
  return { n: inz.length, mean: m, min: Math.min(...sc), max: Math.max(...sc), tiers, over: inz.filter(x => x.s >= b.gate).length, highest: inz.reduce((a, c) => c.s > a.s ? c : a).id, drivers, tier: b.tiers.find(t => m < t.below) };
}

// ---- the map ----
const EMPTY = { type: "FeatureCollection", features: [] };
function initMap(){
  MAPDIV = document.createElement("div"); MAPDIV.className = "zmap";
  if (!window.maplibregl){ MAPDIV.innerHTML = `<p class="note" style="padding:20px">The map library did not load (no internet?).</p>`; return; }
  const overture = !!window.pmtiles && !!OVERTURE;
  if (overture) maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile);
  const p = SITE;
  MAP = new maplibregl.Map({ container: MAPDIV, center: [p.lon, p.lat], zoom: 15.6, pitch: 55, bearing: -20, maxPitch: 75, attributionControl: { compact: true },
    style: { version: 8, glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
      light: { anchor: "map", position: [1.5, 215, 38], intensity: .45 },
      sources: { city: { type: "vector", url: "https://tiles.openfreemap.org/planet" },
        ...(overture ? { overture: { type: "vector", attribution: "Buildings © Overture Maps Foundation", url: `pmtiles://https://overturemaps-extras-us-west-2.s3.amazonaws.com/tiles/${OVERTURE}/buildings.pmtiles` } } : {}) },
      layers: [
        { id: "ground", type: "background", paint: { "background-color": "#0e131b" } },
        { id: "green", type: "fill", source: "city", "source-layer": "landcover", filter: ["in", ["get", "class"], ["literal", ["wood", "grass", "wetland"]]], paint: { "fill-color": "#122019" } },
        { id: "park", type: "fill", source: "city", "source-layer": "park", paint: { "fill-color": "#122019" } },
        { id: "water", type: "fill", source: "city", "source-layer": "water", paint: { "fill-color": "#0f2236" } },
        { id: "roads", type: "line", source: "city", "source-layer": "transportation", minzoom: 12, paint: { "line-color": "#1d2532", "line-width": ["interpolate", ["linear"], ["zoom"], 13, 1, 17, 8] } },
        overture ? { id: "city", type: "fill-extrusion", source: "overture", "source-layer": "building", minzoom: 13,
            paint: { "fill-extrusion-color": "#273141", "fill-extrusion-opacity": .95, "fill-extrusion-height": ["coalesce", ["get", "height"], ["*", 3, ["coalesce", ["get", "num_floors"], 2]]] } }
          : { id: "city", type: "fill-extrusion", source: "city", "source-layer": "building", minzoom: 13, paint: { "fill-extrusion-color": "#273141", "fill-extrusion-height": ["coalesce", ["get", "render_height"], 6] } },
        { id: "places", type: "symbol", source: "city", "source-layer": "place", minzoom: 11, layout: { "text-field": ["coalesce", ["get", "name:en"], ["get", "name"]], "text-font": ["Noto Sans Regular"], "text-size": 11 }, paint: { "text-color": "#64748b", "text-halo-color": "#0e131b", "text-halo-width": 1.2 } },
      ] } });
  MAP.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
  MAP.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");
  MAP.on("load", () => {
    for (const id of ["zb", "zline", "zdraw", "trees"]) MAP.addSource(id, { type: "geojson", data: EMPTY });
    MAP.addSource("gimg", { type: "image", url: groundBlank(), coordinates: [[p.lon - .001, p.lat + .001], [p.lon + .001, p.lat + .001], [p.lon + .001, p.lat - .001], [p.lon - .001, p.lat - .001]] });
    MAP.addLayer({ id: "gimg", type: "raster", source: "gimg", paint: { "raster-opacity": 1, "raster-resampling": "nearest", "raster-fade-duration": 0 } }, "city");
    MAP.addLayer({ id: "zline", type: "line", source: "zline", paint: { "line-color": "#ef6a4d", "line-width": 2, "line-dasharray": [2, 1.5] } });
    MAP.addLayer({ id: "zb", type: "fill-extrusion", source: "zb", paint: { "fill-extrusion-color": ["get", "c"], "fill-extrusion-height": ["get", "h"], "fill-extrusion-opacity": 1 } });
    MAP.addLayer({ id: "trees", type: "fill-extrusion", source: "trees", paint: { "fill-extrusion-color": "#2f7a45", "fill-extrusion-height": ["get", "h"], "fill-extrusion-base": ["-", ["get", "h"], 4] } });
    MAP.addLayer({ id: "zdraw-line", type: "line", source: "zdraw", paint: { "line-color": "#ef6a4d", "line-width": 2.5 } });
    MAP.addLayer({ id: "zdraw-pt", type: "circle", source: "zdraw", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-radius": 6, "circle-color": "#fff", "circle-stroke-color": "#ef6a4d", "circle-stroke-width": 2 } });
    mapReady = true; paintMap(true);
    if (!Z) analyse({ name: SITE.name, lat: SITE.lat, lon: SITE.lon, radius_m: SITE.radius_m || 250, default_storeys: SITE.default_storeys || 3, zone: null });
  });
  MAP.on("click", e => {
    if (S.zdraw){ S.zdraw.push([e.lngLat.lng, e.lngLat.lat]); return zUpdate(false); }
    if (S.zmove){ S.zmove = false; return analyse({ name: "Site", lat: +e.lngLat.lat.toFixed(5), lon: +e.lngLat.lng.toFixed(5), radius_m: 250, default_storeys: 3, zone: null }); }
    const hit = MAP.queryRenderedFeatures(e.point, { layers: ["zb"] })[0];
    if (hit){ const b = Z.byId.get(hit.properties.bid); S.zpick = b && b.s !== null ? b.id : null; zUpdate(false); }
  });
  MAP.on("dblclick", e => { if (S.zdraw){ e.preventDefault(); zFinish(); } });
  MAP.on("mousemove", "zb", e => { const b = Z && Z.byId.get(e.features[0].properties.bid), t = $("ztip"); if (!b || !t) return;
    t.hidden = false; t.style.left = e.point.x + 14 + "px"; t.style.top = e.point.y + 14 + "px";
    t.innerHTML = b.s === null ? `${b.h} m · outside the zone` : `<b>${b.s.toFixed(1)}</b> / 10 · ${b.t}<br><span>${b.h} m${b.g ? " (assumed)" : ""} · click for its factors</span>`; MAP.getCanvas().style.cursor = "pointer"; });
  MAP.on("mouseleave", "zb", () => { if ($("ztip")) $("ztip").hidden = true; MAP.getCanvas().style.cursor = ""; });
}
function groundBlank(){ const c = document.createElement("canvas"); c.width = c.height = 2; return c.toDataURL(); }

// Overture footprints inside the area, at the satellite height of the 4 m cells they cover (as urban.js does)
function footprints(p, g){
  const c = g.cell_m, half = g.half_m, n = g.heights.length, byId = new Map();
  for (const f of MAP.querySourceFeatures("overture", { sourceLayer: "building" })){
    const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.type === "MultiPolygon" ? f.geometry.coordinates : [];
    for (const poly of polys){
      const ring = poly[0].map(q => toLocal(q, p)), xs = ring.map(q => q[0]), ys = ring.map(q => q[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      if (Math.hypot((x0 + x1) / 2, (y0 + y1) / 2) > p.radius_m + 40) continue;
      const id = f.properties.id || String(f.id), box = (x1 - x0) * (y1 - y0), prev = byId.get(id);
      if (prev && prev.box >= box) continue;
      const b = { id, ring: poly[0], box, sum: 0, built: 0, cells: 0, sx: 0, sy: 0, mid: [(x0 + x1) / 2, (y0 + y1) / 2] };
      for (let i = Math.max(0, Math.floor((half - y1) / c)); i <= Math.min(n - 1, Math.floor((half - y0) / c)); i++)
        for (let j = Math.max(0, Math.floor((x0 + half) / c)); j <= Math.min(n - 1, Math.floor((x1 + half) / c)); j++){
          const x = -half + (j + .5) * c, y = half - (i + .5) * c;
          if (!inPoly(x, y, ring)) continue;
          b.cells++; b.sx += x; b.sy += y; if (g.heights[i][j] > 0){ b.sum += g.heights[i][j]; b.built++; }
        }
      byId.set(id, b);
    }
  }
  const inArea = (x, y) => p.zone ? inPoly(x, y, p.zone) : Math.hypot(x, y) <= p.radius_m;
  return [...byId.values()].map(b => { [b.x, b.y] = b.cells ? [b.sx / b.cells, b.sy / b.cells] : b.mid; b.g = !b.built; b.h = b.built ? Math.round(b.sum / b.built * 10) / 10 : 3; return b; }).filter(b => inArea(b.x, b.y));
}
const idle = () => new Promise(r => MAP.loaded() && MAP.areTilesLoaded() ? r() : MAP.once("idle", r));
let ZTOK = 0;            // the latest place asked for: an older analysis still running drops its results
async function analyse(place){
  const tok = ++ZTOK, stale = () => tok !== ZTOK;
  S.zstate = "Reading the place (satellite heights, sky, sun, land cover, Landsat)…"; S.zpick = null;
  MAP.jumpTo({ center: [place.lon, place.lat], zoom: place.radius_m > 350 ? 15 : 15.6 });
  zUpdate(false);
  try {
    const m = await post("/api/urban/map", place), e = m.env || {};
    if (stale()) return;
    Z = { place, grid: m.grid, form: m.form, sky: e.sky, cover: e.cover, surface: e.surface, canopy: e.canopy, zone: [], byId: new Map(), notes: m.notes };
    paintMap(true);
    await idle(); await new Promise(r => setTimeout(r, 400)); await idle();
    if (stale()) return;
    if (!m.grid) throw new Error("No satellite heights here.");
    const fp = MAP.getSource("overture") ? footprints(place, m.grid) : [];
    S.zstate = `Scoring ${fp.length} buildings (heat exposure index)…`; zUpdate(false);
    const x = await post("/api/urban/exposure", { ...place, buildings: fp.map(b => ({ id: String(b.id), x_m: +b.x.toFixed(1), y_m: +b.y.toFixed(1), height_m: b.h, height_assumed: b.g })) });
    if (stale()) return;
    const ex = new Map(x.buildings.map(b => [b.id, b]));
    Z.zone = fp.map(b => { const e2 = ex.get(String(b.id)); return { id: String(b.id), h: b.h, g: b.g, x: b.x, y: b.y, ring: b.ring, s: e2 ? e2.score : null, t: e2 ? e2.tier : null,
      f: e2 ? Object.fromEntries(Object.entries(e2.factors).map(([k, v]) => [k, [v.points, v.value]])) : {} }; });
    Z.byId = new Map(Z.zone.map(b => [b.id, b])); Z.summary = x.summary; Z.basis = x.basis;
    S.zstate = "Outdoor heat across the zone (UTCI, shade)…"; paintMap(true); zUpdate(true);
    const o = await post("/api/urban/outdoor", { ...place, weather: "airport" });
    if (stale()) return;
    Z.utci = { half: o.half_m, hours: o.utci_by_hour, max: o.utci_max, hottest: o.hottest_hour, summary: o.summary };
    Z.shade = { half: o.half_m, hours: o.shade_by_hour, sun: o.sun_hours };
    S.zstate = "SOLWEIG: street-level radiant heat at 2 m (about a minute the first time)…"; zUpdate(true);
    try {
      const sw = await post("/api/urban/solweig", { ...place, weather: "airport" });
      if (stale()) return;
      if (Z.place === place){
        const un = obj => Object.fromEntries(Object.entries(obj).map(([h, b]) => [h, unpack(b, sw.rows)]));
        Z.sol = { ...sw, utci: { ...un(sw.utci_by_hour), max: unpack(sw.utci_max, sw.rows) }, tmrt: { ...un(sw.tmrt_by_hour), max: unpack(sw.tmrt_max, sw.rows) },
                  wind: sw.wind_by_hour ? un(sw.wind_by_hour) : null };
      }
    } catch (err){ if (stale()) return; toast(`SOLWEIG: ${err.message}. The screening map is shown.`); }
    S.zstate = null;
  } catch (err){ if (stale()) return; S.zstate = null; toast(`The zone could not be read: ${err.message}`); }
  paintMap(true); zUpdate(true);
}
function paintMap(ground){
  if (!mapReady || !Z) return;
  const mode = S.zbuild || "exposure";
  MAP.getSource("zb").setData({ type: "FeatureCollection", features: Z.zone.map(b => ({ type: "Feature", geometry: { type: "Polygon", coordinates: [b.ring] },
    properties: { bid: b.id, h: Math.max(3, b.h), c: b.id === S.zpick ? "#38bdf8" : b.s !== null && zin(b.x, b.y) ? rgbCss(mode === "height" ? stopRgb(HEIGHT_STOPS, b.h) : expRgb(b.s)) : "#3a4658" } })) });
  if (MAP.getLayer("city")) MAP.setFilter("city", Z.zone.length ? ["!", ["in", ["get", "id"], ["literal", Z.zone.map(b => b.id)]]] : null);
  const ring = ringOf().map(([x, y]) => toLngLat(x, y, Z.place));
  MAP.getSource("zline").setData(S.zdraw ? EMPTY : { type: "Feature", geometry: { type: "LineString", coordinates: [...ring, ring[0]] }, properties: {} });
  const d = S.zdraw || [];
  MAP.getSource("zdraw").setData({ type: "FeatureCollection", features: [...(d.length > 1 ? [{ type: "Feature", geometry: { type: "LineString", coordinates: d }, properties: {} }] : []), ...d.map(q => ({ type: "Feature", geometry: { type: "Point", coordinates: q }, properties: {} }))] });
  if (ground){ const L = (S.zground || "utci") === "none" ? null : groundLayer(S.zground || "utci"), img = groundImage(L, S.zop ?? .85); MAP.getSource("gimg").updateImage(img); drawTrees(); }
}
function drawTrees(){
  const c = Z && Z.canopy, feats = [];
  if (c){ const s = c.cell_m, half = c.half_m, n = c.share_pct.length;
    for (let i = 0; i + 1 < n; i += 2) for (let j = 0; j + 1 < n; j += 2){
      const cells = [[i, j], [i, j + 1], [i + 1, j], [i + 1, j + 1]];
      if (cells.reduce((a, [p, q]) => a + c.share_pct[p][q], 0) / 4 < 50) continue;
      const h = Math.max(4, ...cells.map(([p, q]) => c.height_m[p][q] || 0)), x = -half + (j + 1) * s, y = half - (i + 1) * s;
      if (!zin(x, y)) continue;
      feats.push({ type: "Feature", geometry: { type: "Polygon", coordinates: [Array.from({ length: 9 }, (_, k) => toLngLat(x + 3.4 * Math.sin(k * Math.PI / 4), y + 3.4 * Math.cos(k * Math.PI / 4), Z.place))] }, properties: { h } });
    } }
  MAP.getSource("trees").setData({ type: "FeatureCollection", features: feats });
}
function zFinish(){
  const pts = (S.zdraw || []).filter((q, i, all) => i === 0 || Math.hypot(q[0] - all[i - 1][0], q[1] - all[i - 1][1]) > 1e-6); S.zdraw = null;
  if (!pts || pts.length < 3){ zUpdate(false); paintMap(false); return; }
  const lons = pts.map(q => q[0]), lats = pts.map(q => q[1]), c = { lat: +((Math.min(...lats) + Math.max(...lats)) / 2).toFixed(5), lon: +((Math.min(...lons) + Math.max(...lons)) / 2).toFixed(5) };
  const local = pts.map(q => toLocal(q, c).map(v => Math.round(v * 10) / 10)), reach = Math.max(...local.map(([x, y]) => Math.hypot(x, y)));
  if (reach > 500){ toast(`That zone is too large: keep it within 1 km across (it reaches ${Math.round(reach)} m from its middle).`); zUpdate(false); paintMap(false); return; }
  analyse({ name: "Drawn zone", lat: c.lat, lon: c.lon, radius_m: Math.min(500, Math.max(100, Math.ceil(reach / 10) * 10)), default_storeys: 3, zone: local });
}

function renderMap(){
  if (!MAPDIV) initMap();
  $("main").innerHTML = `<div class="zws"><section class="zvp" id="zvp"><div class="vp-over" id="zover"></div><div class="ztip" id="ztip" hidden></div><div id="zsrch"></div></section><aside class="zpanel" id="zpanel" aria-label="Zone analysis"></aside></div>`;
  $("zvp").prepend(MAPDIV);
  if (MAP){ MAP.resize(); setMapView(); }
  zUpdate(false); zSearchRender();
}
function setMapView(){ if (!MAP) return; const top = S.mapView === "top"; MAP.easeTo({ pitch: top ? 0 : 55, bearing: top ? 0 : -20, duration: 500 }); }
function zUpdate(ground){
  if (!$("zover")) return;
  const L = Z && (S.zground || "utci") !== "none" ? groundLayer(S.zground || "utci") : null, st = Z && Z.basis ? zoneStats() : null, d = S.zdraw;
  if (Z) paintMap(ground);
  $("zover").innerHTML = `
    <div class="vp-tools"><div class="seg" role="group" aria-label="Map view"><button class="${S.mapView !== "top" ? "on" : ""}" data-mapv="3d">3D</button><button class="${S.mapView === "top" ? "on" : ""}" data-mapv="top">Top view</button><button data-act="classic" title="The painted map is in the current tool">Pixel Chennai ↗</button></div>
      <div class="seg" role="group" aria-label="Zone">${d ? `<button class="on" data-zact="finish" ${d.length < 3 ? "disabled" : ""}>✓ Finish zone (${d.length})</button><button data-zact="cancel">Cancel</button>`
        : `<button data-zact="draw">✎ Draw a zone</button><button data-zact="circle" class="${Z && !zoneOf() ? "on" : ""}">${Z ? Z.place.radius_m : 250} m circle</button><button class="${S.zmove ? "on" : ""}" data-zact="move">⌖ Move the site</button>`}</div></div>
    ${d ? `<div class="zhint">Click the corners of the zone on the map. Double-click or Enter to finish, Esc to cancel.</div>` : S.zmove ? `<div class="zhint">Click the map where the new site should be.</div>` : S.zstate ? `<div class="zhint busy">${esc(S.zstate)}</div>` : ""}
    <div class="zlayers">
      <div class="zrow"><span>Buildings</span><div class="seg" role="group" aria-label="Buildings coloured by">${[["exposure", "Heat exposure"], ["height", "Height"]].map(([k, l]) => `<button class="${(S.zbuild || "exposure") === k ? "on" : ""}" data-zb="${k}">${l}</button>`).join("")}</div></div>
      <div class="zrow"><span>Ground</span><div class="seg" role="group" aria-label="Ground layer">${[["utci", "Outdoor heat"], ["tmrt", "Radiant (Tmrt)"], ["wind", "Wind"], ["shade", "Shade"], ["sky", "Sky view"], ["sun", "Sun hours"], ["surface", "Surface temp."], ["cover", "Land cover"], ["none", "None"]].map(([k, l]) => `<button class="${(S.zground || "utci") === k ? "on" : ""}" data-zg="${k}">${l}</button>`).join("")}</div></div>
      ${Z && Z.sol && ["utci", "tmrt"].includes(S.zground || "utci") ? `<div class="zrow"><span>Model</span><div class="seg" role="group" aria-label="Outdoor heat model"><button class="${useSol() ? "on" : ""}" data-zsrc="solweig">SOLWEIG · 2 m</button><button class="${!useSol() ? "on" : ""}" data-zsrc="screen" ${S.zground === "tmrt" ? "disabled" : ""}>Screening · 4 m</button></div></div>` : ""}
      ${L && L.hours ? `<div class="zrow"><span>Hour</span><div class="seg" role="group" aria-label="Hour">${L.hours.map(h => `<button class="${L.hour === h ? "on" : ""}" data-zh="${h}">${h === "max" ? "Hottest" : h === "sun" ? "Whole day" : String(h).padStart(2, "0") + ":00"}</button>`).join("")}</div></div>` : ""}
      ${L ? `<div class="zrow"><span>Opacity</span><input type="range" min="20" max="100" value="${Math.round((S.zop ?? .85) * 100)}" data-zop aria-label="Ground layer opacity"></div>` : ""}
    </div>`;
  $("zpanel").innerHTML = zPanel(st, L);
}
// ---- search the map by place name (/api/geocode, OpenStreetMap) or "lat, lon" ----
const ZS = { q: "", busy: false, hits: null, err: null };
function zSearchBox(){
  const list = ZS.hits ? (ZS.hits.length ? ZS.hits.map((h, i) => `<button role="option" data-zgo="${i}"><b>${esc(h.name)}</b><span>${esc(h.label)}</span></button>`).join("")
    : `<p class="note">No place found. Try a fuller name (area, city), or "13.08, 80.27".</p>`) : ZS.err ? `<p class="note">${esc(ZS.err)}</p>` : "";
  return `<form class="zsearch" data-zsearch role="search" onsubmit="return false">
    <input type="search" id="zq" value="${esc(ZS.q)}" placeholder="Search a place: Sengulam, T. Nagar, Chennai…" aria-label="Search a place by name" autocomplete="off">
    <button type="submit" class="btn" ${ZS.busy ? "disabled" : ""}>${ZS.busy ? "…" : "Search"}</button>
    ${list ? `<div class="zhits" role="listbox">${list}</div>` : ""}</form>`;
}
async function zSearch(q){
  ZS.q = q = q.trim(); ZS.err = null; ZS.hits = null;
  if (!q) return zSearchRender();
  const ll = q.match(/^\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*$/);
  if (ll && Math.abs(+ll[1]) <= 90 && Math.abs(+ll[2]) <= 180){ ZS.hits = [{ name: `${(+ll[1]).toFixed(5)}, ${(+ll[2]).toFixed(5)}`, label: "Coordinates (lat, lon)", lat: +ll[1], lon: +ll[2] }]; return zSearchRender(); }
  ZS.busy = true; zSearchRender();
  try { ZS.hits = (await api(`/api/geocode?q=${encodeURIComponent(q)}${MAP ? `&lat=${MAP.getCenter().lat.toFixed(2)}&lon=${MAP.getCenter().lng.toFixed(2)}` : ""}`)).results; }
  catch (e){ ZS.err = e.message; }
  ZS.busy = false; zSearchRender();
  const first = document.querySelector(".zhits button"); if (first) first.focus();
}
function zGo(h){
  ZS.hits = null; ZS.err = null; ZS.q = h.name; zSearchRender(); S.zdraw = null; S.zmove = false;
  analyse({ name: h.name, lat: +(+h.lat).toFixed(5), lon: +(+h.lon).toFixed(5), radius_m: 250, default_storeys: 3, zone: null });
}
document.addEventListener("submit", e => { if (!e.target.matches("[data-zsearch]")) return; e.preventDefault(); zSearch($("zq").value); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && ZS.hits && e.target.closest && e.target.closest(".zsearch")){ ZS.hits = null; ZS.err = null; zSearchRender(); } });
document.addEventListener("input", e => { if (e.target.id === "zq") ZS.q = e.target.value; });
function zSearchRender(){ const el = $("zsrch"); if (el) el.innerHTML = zSearchBox(); }

function zPanel(s, L){
  if (!Z) return `<div class="ih"><h2>Reading the zone…</h2><p>${esc(S.zstate || "")}</p></div>`;
  const b = Z.basis, ring = ringOf(), f = Z.form || {};
  let h = `<div class="ih"><div class="sec" style="padding:0 0 4px">Zone</div><h2>${esc(Z.place.name)}</h2><p>${Z.place.lat.toFixed(4)} °N, ${Z.place.lon.toFixed(4)} °E · ${(polyArea(ring) / 1e4).toFixed(1)} ha · ${s ? s.n : 0} buildings scored</p></div>`;
  if (f.site_coverage) h += `<div class="box"><div class="now"><div><b>${Math.round(f.site_coverage * 100)} %</b><span>ground built over</span></div><div><b>${f.mean_height_m} m</b><span>mean building height</span></div></div></div>`;
  if (!b) return h + `<div class="box"><p class="note">${esc(S.zstate || "Not read yet.")}</p></div>`;
  if (!s) return h + `<div class="box"><p class="note">No scored building has its centre in this zone.</p></div>`;
  const verdict = s.mean < b.safe_below ? `Below ${b.safe_below}: the zone is not heat-exposed as built. No urban measure is called for.`
    : s.mean < b.gate ? `Between ${b.safe_below} and ${b.gate}: street measures (trees, shade) first. ${s.over} building${s.over === 1 ? "" : "s"} at ${b.gate} or more should still be assessed as homes.`
    : `At ${b.gate} or more: urban measures alone are unlikely to be enough. ${s.over} of ${s.n} buildings are over the gate and should be assessed as homes.`;
  h += `<div class="box"><h3>Heat exposure of this zone</h3>
      <div class="now"><div><b style="color:${rgbCss(expRgb(s.mean))}">${s.mean.toFixed(1)}<small style="font-size:11px;color:var(--tx3)"> / 10</small></b><span>${s.tier.name} · ${s.min.toFixed(1)} to ${s.max.toFixed(1)}</span></div><div><b>${s.over}<small style="font-size:11px;color:var(--tx3)"> of ${s.n}</small></b><span>over the gate (${b.gate})</span></div></div>
      <div class="ztiers">${b.tiers.map(t => `<span title="${esc(t.action)}"><i style="background:${rgbCss(expRgb(Math.min(9, t.below - .7)))}"></i>${t.name} <b>${s.tiers[t.name]}</b></span>`).join("")}</div>
      <div class="lramp" style="margin-top:8px"><span>0</span><i style="background:${stopsCss(EXP_STOPS)}"></i><span>10</span></div></div>
    <div class="box"><h3>What drives it</h3><ul class="zdrv">${s.drivers.map(d => `<li title="${esc(d.rule)}"><span>${esc(d.label)}</span><i><u style="width:${(d.points / d.max * 100).toFixed(0)}%"></u></i><b>${d.points.toFixed(1)}<small> of ${d.max.toFixed(1)}</small></b></li>`).join("")}</ul>
      <p class="note" style="margin:6px 0 0">Points each factor adds to the zone's mean score, against the most it can add.</p></div>
    <div class="box"><div class="zgate"><b>Decision gate.</b> ${verdict}</div><button class="btn" style="width:100%;margin-top:10px" data-zact="highest">Select the most exposed building</button></div>`;
  const p = S.zpick && Z.byId.get(S.zpick);
  if (p && p.s !== null){
    const fmt = { surface: v => `${v} °C surface`, city_delta: v => `${v > 0 ? "+" : ""}${v} °C vs the city`, trees: v => `${Math.round(v * 100)} % trees within 50 m`, canyon: v => `height ÷ width ${v}`, roof: v => `${v} storey${v === 1 ? "" : "s"} under the roof` };
    h += `<div class="box"><h3>Selected building</h3><div class="zscore"><i style="background:${rgbCss(expRgb(p.s))}"></i><b>${p.s.toFixed(1)}</b><span> / 10 · ${p.t} · ${p.h} m${p.g ? " (assumed)" : ""}</span></div>
      <ul class="zdrv">${b.factors.filter(f2 => p.f[f2.factor]).map(f2 => { const [pts, v] = p.f[f2.factor]; return `<li title="${esc(f2.rule)}"><span>${esc(f2.label)}<small>${(fmt[f2.factor] || (x => x))(v)}</small></span><i><u style="width:${(pts / (f2.weight * 10) * 100).toFixed(0)}%"></u></i><b>${pts.toFixed(1)}</b></li>`; }).join("")}</ul>
      <p class="note" style="margin:6px 0 0">${p.s >= b.gate ? `At ${b.gate} or more: assess a home in this building.` : `Below the gate of ${b.gate}.`}</p>
      <button class="btn primary" style="width:100%;margin-top:10px" data-view="model">Assess a home: open the block →</button></div>`;
  }
  if (L){ const v = groundValues(L);
    const both = Z.sol && Z.utci && (S.zground || "utci") === "utci" ? `<div class="row"><span>Zone mean at ${Z.sol.summary.hottest_hour}:00 · SOLWEIG / screening</span><b>${Z.sol.summary.mean_utci_at_hottest_c} / ${Z.utci.summary.mean_utci_at_hottest_c} °C</b></div>` : "";
    h += `<div class="box"><h3>Ground · ${esc(L.label)}${L.hour ? " · " + hourLabel(L.hour) : ""}</h3>${L.key}${v.length ? L.stat(v).map(([a, x]) => `<div class="row"><span>${a}</span><b>${x}</b></div>`).join("") : ""}${both}<p class="note" style="margin:6px 0 0">${esc(L.note)}</p></div>`; }
  else if ((S.zground || "utci") !== "none") h += `<div class="box"><p class="note">${esc(S.zstate || "This layer was not read for the zone.")}</p></div>`;
  h += `<div class="box"><button class="btn primary" style="width:100%" data-view="model">Open the Sengulam block in the model →</button><button class="btn" style="width:100%;margin-top:8px" data-view="climate">Climate of this place</button><p class="note" style="margin:8px 0 0">${esc(b.left_out)}</p></div>`;
  return h;
}
document.addEventListener("click", e => {
  const go = e.target.closest("[data-zgo]"); if (go && ZS.hits) return zGo(ZS.hits[+go.dataset.zgo]);
  const el = e.target.closest("[data-zb],[data-zg],[data-zh],[data-zsrc],[data-zact]"); if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.zb){ S.zbuild = d.zb; return zUpdate(false); }
  if (d.zg){ S.zground = d.zg; return zUpdate(true); }
  if (d.zh){ if (S.zground === "shade") S.zshade = d.zh; else S.zhour = d.zh; return zUpdate(true); }
  if (d.zsrc){ S.zsrc = d.zsrc; return zUpdate(true); }
  if (d.zact === "draw"){ S.zdraw = []; S.zmove = false; S.zpick = null; return zUpdate(false); }
  if (d.zact === "finish") return zFinish();
  if (d.zact === "cancel"){ S.zdraw = null; return zUpdate(false); }
  if (d.zact === "move"){ S.zmove = !S.zmove; return zUpdate(false); }
  if (d.zact === "circle" && Z){ const p = Z.place; return analyse({ name: p.name === "Drawn zone" ? "Site" : p.name, lat: p.lat, lon: p.lon, radius_m: 250, default_storeys: 3, zone: null }); }
  if (d.zact === "highest"){ const s = zoneStats(); if (s){ S.zpick = s.highest; zUpdate(false); const b = Z.byId.get(s.highest); MAP.easeTo({ center: toLngLat(b.x, b.y, Z.place), duration: 600 }); } }
});
document.addEventListener("input", e => { if (e.target.matches("[data-zop]")){ S.zop = e.target.value / 100; paintMap(true); } });
document.addEventListener("keydown", e => {
  if (S.view !== "map" || !S.zdraw) return;
  if (e.key === "Escape"){ S.zdraw = null; zUpdate(false); }
  if (e.key === "Enter" && S.zdraw.length >= 3) zFinish();
});
async function loadSite(){
  const u = await api("/api/urban");
  OVERTURE = u.overture_release;
  const s = u.site || u.places[0];
  SITE = { name: s.name, lat: s.lat, lon: s.lon, radius_m: s.radius_m || 250, default_storeys: s.default_storeys || 3 };
}
