// OASIS 2.0 — Climate tab (oasis/climate.py, saved in the project file, oasis/project.py).
// Location -> POST /api/projects (new project) -> POST /api/projects/{id}/climate -> charts + numbers.
// The project id is remembered in this browser so the next tabs can read the same project.
// Uses the helpers of app.js ($, api, esc, toast).

const climate = { project: null, tab: "overview", running: false };
const C_KEY = "oasis-project";

// Chart groups shown as tabs over the gallery: [key, label, [chart key, caption]]
const C_TABS = [
  ["overview", "Overview", [
    ["monthly", "Temperature, humidity and felt heat through the year. The shaded band is the hot season."],
    ["diurnal", "The average day of each month, coloured by the heat index bands."],
    ["bands", "Hours in each heat index band, month by month: how often the shade itself is dangerous."]]],
  ["hourly", "Every hour", [
    ["annual", "Every hour of the year of the hottest week: each row is an hour of the day, each column a day."]]],
  ["heat", "Heatwaves", [
    ["heatwaves", "The hottest week of each year (the weeks the Scenario step will offer) and the IMD heatwave days."],
    ["hot_nights", "Nights that never cool below the threshold: no relief for the body or the building."]]],
  ["sun", "Sun", [["sun", "Where the sun is, how hot the air is at that moment, and how much sunlight each surface receives."]]],
  ["wind", "Wind", [["wind", "Wind direction and speed at the station, by day and at night in the hot season, and over the year."]]],
  ["comfort", "Comfort", [
    ["comfort", "Outdoor air in the shade: comfortable as it is, with a fan, too hot, or dangerous."],
    ["outdoor", "Outdoor heat stress (UTCI) in the shade and in full sun."],
    ["psychro", "Every hot-season hour on the psychrometric chart, with the heat index limits."]]],
  ["rain", "Rain & cooling", [["rain", "Rain, cloud and cooling degree days."]]],
  ["sources", "Sources", [["sources", "The same average hot-season day from each weather source."]]],
  ["future", "Future", [["future", "The recorded heatwave week in the climate of 2030 and 2050 (CMIP6 models, morphed). These files are weather choices in the Home tab."]]],
];

const cIsDark = () => {
  const t = document.documentElement.dataset.theme;
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
};
const cFile = name => `/api/projects/${climate.project.id}/files/climate/${cIsDark() ? name.replace(/\.png$/, ".dark.png") : name}`;
const cPct = x => `${Math.round(100 * x)} %`;
const cData = () => climate.project?.stages?.climate?.status === "empty" ? null : climate.project?.stages?.climate?.data;

function cLocation() {
  return { name: $("c-name").value.trim() || "Location", lat: parseFloat($("c-lat").value),
           lon: parseFloat($("c-lon").value), coastal: $("c-coastal").checked };
}

function cFill(loc) {
  $("c-name").value = loc.name; $("c-lat").value = loc.lat; $("c-lon").value = loc.lon;
  $("c-coastal").checked = !!loc.coastal;
}

function cPlaceChanged() {
  const v = $("c-place").value;
  if (v === "chennai") cFill({ name: "Chennai", lat: 13.08, lon: 80.27, coastal: true });
  if (v === "site") {
    const lat = parseFloat($("u-lat").value), lon = parseFloat($("u-lon").value);
    if (Number.isFinite(lat) && Number.isFinite(lon)) cFill({ name: $("u-name").value || "Site", lat, lon, coastal: true });
    else toast("Place the site on the Neighbourhood map first", { type: "error" });
  }
}

// Same place as the project already holds? Then re-use it (the later tabs keep their link to it).
function cSamePlace(loc) {
  const l = climate.project?.stages?.location?.data;
  return l && Math.abs(l.lat - loc.lat) < 1e-4 && Math.abs(l.lon - loc.lon) < 1e-4 && !!l.coastal === loc.coastal;
}

async function cRun() {
  if (climate.running) return;
  const loc = cLocation();
  if (!Number.isFinite(loc.lat) || !Number.isFinite(loc.lon)) return toast("Type a latitude and a longitude", { type: "error" });
  climate.running = true;
  const btn = $("c-run");
  btn.disabled = true; btn.textContent = "Analysing…";
  $("c-run-note").textContent = "Reading the weather data and drawing the charts. The first run for a place downloads about 10 years of hourly data.";
  status("Analysing the climate", "busy");
  try {
    if (!cSamePlace(loc)) {
      const body = $("c-place").value === "chennai" ? { preset: "chennai" } : loc;
      climate.project = await api("/api/projects", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      try { localStorage.setItem(C_KEY, climate.project.id); } catch (_) {}
    }
    climate.project = await api(`/api/projects/${climate.project.id}/climate`, { method: "POST" });
    cRender();
    await cRefreshWeathers();
    toast(`Climate of ${loc.name} analysed`, { type: "success" });
    status("Ready", "ok");
  } catch (e) {
    toast("The climate analysis failed", { type: "error", detail: e.message });
    status("Climate analysis failed", "error");
  } finally {
    climate.running = false;
    btn.disabled = false; btn.textContent = "Analyse the climate";
    $("c-run-note").textContent = "Weather stations within 50 km, ERA5 reanalysis 2016–2025 and the typical-year file.";
  }
}

// New weather (2030, 2050, uploaded) shows up in the Home tab and the outdoor heat map
async function cRefreshWeathers() {
  try {
    OPT = await api("/api/options");
    if (typeof renderScenario === "function") { renderScenario(); syncForm(); }
    if (typeof outdoorWeathers === "function") outdoorWeathers();
  } catch (_) {}
}

async function cUpload(file) {
  if (!file) return;
  if (!climate.project) {                     // the file needs a project: start one at the typed place
    const loc = cLocation();
    const body = $("c-place").value === "chennai" ? { preset: "chennai" } : loc;
    climate.project = await api("/api/projects", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    try { localStorage.setItem(C_KEY, climate.project.id); } catch (_) {}
  }
  const form = new FormData();
  form.append("file", file);
  $("c-epw-note").textContent = `Uploading ${file.name}…`;
  try {
    climate.project = await api(`/api/projects/${climate.project.id}/weather?main=${$("c-epw-main").checked}`, { method: "POST", body: form });
    $("c-epw-note").innerHTML = `<span class="tagline measured">Uploaded</span>${esc(file.name)}. Press <b>Analyse the climate</b> to add it to the charts and make it a Home weather choice.`;
    toast(`${file.name} uploaded`, { type: "success" });
    await cRefreshWeathers();
  } catch (e) {
    $("c-epw-note").textContent = `Not uploaded: ${e.message}`;
    toast("The weather file was not accepted", { type: "error", detail: e.message });
  }
}

function cFuture(a) {
  const f = a.future;
  if (!f) return "";
  if (!f.periods) return `<div><h3>Future weather</h3><p class="hint sm muted">${esc(f.error || "Not made.")}</p></div>`;
  const rows = Object.entries(f.periods).map(([p, v]) => `<tr><td>${p}</td><td>${v.week.mean_heat_index_c} °C</td><td>${v.week.mean_temp_c} °C</td>
      <td>+${v.hot_season_warming_c.mean} (${v.hot_season_warming_c.min} to ${v.hot_season_warming_c.max})</td></tr>`).join("");
  return `<div><h3>Future weather (Home tab choices)</h3>
    <table class="c-table sm"><thead><tr><th>Week</th><th>Feels like</th><th>Air</th><th>Hot season warming, °C (models)</th></tr></thead>
    <tbody><tr><td>Today</td><td>${f.today.mean_heat_index_c} °C</td><td>${f.today.mean_temp_c} °C</td><td>recorded</td></tr>${rows}</tbody></table>
    <p class="hint sm muted">${esc(f.method)}. The same week (${f.week[0]} to ${f.week[1]}) in a warmer climate; high-emissions path, so an upper case. ${Object.values(f.periods)[0].models.length} models.</p></div>`;
}

function cTabs() {
  $("c-tabs").innerHTML = C_TABS.map(([key, label]) =>
    `<button type="button" role="tab" class="c-tab" data-ctab="${key}" aria-selected="${key === climate.tab}">${label}</button>`).join("");
}

// charts drawn with several panels side by side take the full row; the others sit two to a row on wide screens
const C_WIDE = new Set(["annual", "wind", "sun", "rain", "heatwaves", "hot_nights", "sources", "future"]);

function cGallery() {
  const a = cData();
  if (!a) return;
  const files = climate.project.stages.climate.files || {};
  const group = C_TABS.find(t => t[0] === climate.tab) || C_TABS[0];
  const cards = group[2].filter(([key]) => files[key]).map(([key, caption]) => {
    const src = cFile(files[key].replace(/^climate\//, ""));
    return `<figure class="c-fig${C_WIDE.has(key) ? " wide" : ""}"><a href="${src}" target="_blank" rel="noopener" title="Open full size"><img src="${src}" alt="${esc(caption)}" loading="lazy"></a>
      <figcaption class="sm muted">${esc(caption)}</figcaption></figure>`;
  });
  $("c-gallery").innerHTML = cards.join("") || `<p class="c-empty muted">No chart for this part.</p>`;
}

function cSources(a) {
  $("c-sources").innerHTML = Object.entries(a.sources).map(([key, s]) => {
    const tag = s.kind === "Measured" ? "measured" : s.kind === "Typical year" ? "assumed" : "chosen";
    const main = key === a.primary ? " · <b>main source</b>" : "";
    const dropped = s.humidity_dropped_h ? ` ${s.humidity_dropped_h} humidity readings dropped as errors.` : "";
    return `<li><span class="tagline ${tag}">${esc(s.kind)}</span><b>${esc(s.label)}</b>${main}<br>
      <span class="muted">${esc(s.note)}. ${cPct(s.coverage)} of hours.${dropped}</span></li>`;
  }).join("");
}

function cDesignTable(d) {
  if (!d) return "";
  const rows = ["0.4%", "1%", "2%"].filter(k => d[k]).map(k => `<tr><td>${k}</td>
      <td>${d[k].dry_bulb_c} / ${d[k].mean_coincident_wet_bulb_c}</td>
      <td>${d[k].wet_bulb_c} / ${d[k].mean_coincident_dry_bulb_c}</td>
      <td>${d[k].dew_point_c} / ${d[k].dew_point_mean_coincident_dry_bulb_c}</td></tr>`).join("");
  return `<div><h3>Cooling design conditions</h3>
    <table class="c-table sm"><thead><tr><th>Exceeded</th><th>Dry bulb / mean wet bulb</th><th>Wet bulb / mean dry bulb</th><th>Dew point / mean dry bulb</th></tr></thead>
    <tbody>${rows}</tbody></table>
    <p class="hint sm muted">°C, share of the year's hours above the value (ASHRAE Handbook method, ${d.hours.toLocaleString()} hours of ${climate.project.stages.climate.data.years.join("–")}; ASHRAE uses up to 25 years). Hottest hour of a year: ${d.extreme_annual_max_c.mean} °C on average.</p></div>`;
}

function cResult(a) {
  const hw = a.heatwaves.hottest, k = a.koppen, dd = a.degree_days?.["18.3"], r = a.rain;
  const danger = a.monthly.reduce((sum, m) => sum + (m.bands_h.danger || 0) + (m.bands_h.extreme_danger || 0), 0);
  const o = a.outdoor_stress;
  const stat = (label, value, unit, note) => `<div class="stat"><span>${label}</span><b>${value}<small>${unit}</small></b>${note ? `<em>${note}</em>` : ""}</div>`;
  $("c-result").innerHTML = `
    <div><h3>${esc(a.location.name)} · ${a.location.lat.toFixed(2)}°, ${a.location.lon.toFixed(2)}°</h3>
      <div class="stats">
        ${k ? stat("Climate type", k.code, "", esc(k.name)) : ""}
        ${stat("Hot season", a.hot_season.names.join("–"), "", "highest felt heat")}
        ${stat("Danger in the shade", Math.round(danger).toLocaleString(), " h a year", `heat index ≥ ${41} °C`)}
        ${hw ? stat("Hottest week", hw.mean_heat_index_c, " °C", `${hw.start} to ${hw.end}`) : ""}
        ${stat("Hot nights", a.hot_nights.per_year_mean, " a year", `never below ${a.hot_nights.threshold_c} °C`)}
        ${o ? stat("Very strong heat in the sun", cPct(o.sun.hot_season.very_strong + o.sun.hot_season.extreme), "", "hot-season hours, UTCI") : ""}
        ${dd ? stat("Cooling degree days", dd.per_year.toLocaleString(), " °C·d", "base 18.3 °C") : ""}
        ${r ? stat("Rain", r.annual_rain_mm.toLocaleString(), " mm a year", `${r.rain_days_per_year} rain days`) : ""}
      </div></div>
    <div><h3>What this climate asks of a home</h3>
      <ol class="c-sugg">${a.suggestions.map(s => `<li><b>${esc(s.title)}</b><p>${esc(s.text)}</p><span class="muted sm">${esc(s.basis)}</span></li>`).join("")}</ol></div>
    ${cFuture(a)}
    ${cDesignTable(a.design_conditions)}
    <div><h3>Heatwave weeks (for the Scenario step)</h3>
      <ul class="u-list">${[...a.heatwaves.weeks].sort((x, y) => y.mean_heat_index_c - x.mean_heat_index_c).slice(0, 5)
        .map(w => `<li><b>${w.start} to ${w.end}</b> · feels like ${w.mean_heat_index_c} °C on average, daily highs ${w.mean_daily_max_c} °C</li>`).join("")}</ul>
      <p class="hint sm muted">Trend of the hottest week: ${a.heatwaves.trend_c_per_decade > 0 ? "+" : ""}${a.heatwaves.trend_c_per_decade} °C per decade over ${a.heatwaves.weeks.length} years (a short record). IMD heatwave days: ${a.heatwaves.imd_days_per_year_mean} a year (${a.heatwaves.imd_rule.coastal ? "coastal" : "plains"} rule; normal taken from this record).</p></div>`;
}

function cRender() {
  const a = cData();
  $("c-project").textContent = climate.project ? climate.project.id : "";
  cTabs();
  if (!a) return;
  cSources(a);
  cResult(a);
  cGallery();
  const l = climate.project.stages.location.data;
  cFill({ name: l.name, lat: l.lat, lon: l.lon, coastal: l.coastal });
}

// Called by setMode (urban.js) when the tab opens
function climateShown() {
  cTabs();
  if (cData()) { cGallery(); return; }
  const site = (typeof urban !== "undefined" && urban.site) || OPT?.site;      // step 1's place comes down to the climate
  if (site && $("c-place").value !== "site") { $("c-place").value = "site"; cPlaceChanged(); }
}

async function startClimate() {
  cTabs();
  $("c-tabs").addEventListener("click", e => {
    const b = e.target.closest("[data-ctab]");
    if (!b) return;
    climate.tab = b.dataset.ctab;
    cTabs(); cGallery();
  });
  $("c-place").addEventListener("change", cPlaceChanged);
  for (const id of ["c-lat", "c-lon"]) $(id).addEventListener("change", () => { $("c-place").value = "custom"; });
  $("c-run").addEventListener("click", cRun);
  $("c-epw-pick").addEventListener("click", () => $("c-epw").click());
  $("c-epw").addEventListener("change", e => { cUpload(e.target.files[0]); e.target.value = ""; });
  // charts follow the light / dark theme
  new MutationObserver(() => cData() && cGallery()).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => cData() && cGallery());
  let id = null;
  try { id = localStorage.getItem(C_KEY); } catch (_) {}
  try {
    if (!id) id = (await api("/api/projects")).projects.find(p => p.stages.climate !== "empty")?.id;
    if (id) { climate.project = await api(`/api/projects/${id}`); cRender(); }
  } catch (_) {
    try { localStorage.removeItem(C_KEY); } catch (_) {}
  }
}

startClimate();
