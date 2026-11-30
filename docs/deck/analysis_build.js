// Climate, policy and design analysis deck: every result of outputs/analysis/ (Parts 1A-3A).
// Figures from outputs/analysis/figures/, numbers from summary_*.json, tables/*.csv, unit.json, SOURCES.md.
// The case block is never named (user rule).
// Run: node docs/deck/analysis_build.js [output.pptx]   (needs pptxgenjs; PPTX_SKILL for the theme step)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.join(__dirname, "..", "..");
const A = path.join(ROOT, "outputs", "analysis");
const FIG = path.join(A, "figures");
const OUTFILE = process.argv[2] || path.join(ROOT, "docs", "OASIS_analysis_climate_policy_design.pptx");
const J = (f) => JSON.parse(fs.readFileSync(path.join(A, f), "utf8"));
const S1B = J("summary_1B.json"), S1D = J("summary_1D.json"), S2B = J("summary_2B.json"), UNIT = J("unit.json");

const THEME = {
  name: "OASIS Heat",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F1D1B", lt1: "FFFFFF", dk2: "4A4744", lt2: "F1EEEA",
    accent1: "C8452D", accent2: "E9A23B", accent3: "2D6A4F", accent4: "8C8782",
    accent5: "7A2E1F", accent6: "3D6B8C", hlink: "C8452D", folHlink: "7A2E1F",
  },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "OASIS 2.0: climate, policy and design analysis";
pres.author = "OASIS 2.0";
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.4, fontSize: 20, color: "E9A23B", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION_DARK", background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 2.3, y: 2.5, w: 10.2, h: 1.3, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 2.3, y: 3.95, w: 10.2, h: 1.6, fontSize: 18, color: "D8D2CB", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: "8C8782", align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: H.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.75, fontSize: 36, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "kicker", type: "body", x: 0.6, y: 1.07, w: 12.1, h: 0.45, fontSize: 16, italic: true, color: C.accent1, valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "source", type: "body", x: 0.6, y: 6.92, w: 11.3, h: 0.36, fontSize: 10, color: C.accent4, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: "8C8782", align: "right" },
});

// ---------- helpers ----------
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function fig(slide, name, x, y, w, h, alt) {
  const file = path.join(FIG, name + ".png");
  const s = pngSize(file);
  const k = Math.min(w / s.w, h / s.h);
  const iw = s.w * k, ih = s.h * k;
  slide.addImage({ path: file, x: x + (w - iw) / 2, y: y + (h - ih) / 2, w: iw, h: ih, altText: alt || name, objectName: name });
}
let currentSection = "";
function section(title) { pres.addSection({ title }); currentSection = title; }
function content(title, kicker, source, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: currentSection });
  s.addText(title, { placeholder: "title" });
  if (kicker) s.addText(kicker, { placeholder: "kicker" });
  if (source) s.addText("Source: " + source, { placeholder: "source" });
  if (notes) s.addNotes(notes);
  return s;
}
function divider(num, title, body, notes) {
  const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: currentSection });
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: 2.6, w: 1.2, h: 1.2, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "number circle" });
  s.addText(String(num), { x: 0.8, y: 2.6, w: 1.2, h: 1.2, fontSize: 40, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  s.addText(title, { placeholder: "title" });
  s.addText(body, { placeholder: "body" });
  if (notes) s.addNotes(notes);
  return s;
}
// Takeaway card: big number, its label, then short points
function card(slide, x, y, w, h, big, label, points) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "takeaway card" });
  let ty = y + 0.25;
  if (big) {
    slide.addText(big, { x: x + 0.25, y: ty, w: w - 0.5, h: 0.85, fontSize: 40, bold: true, color: C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "middle" });
    ty += 0.9;
  }
  if (label) {
    slide.addText(label, { x: x + 0.25, y: ty, w: w - 0.5, h: 0.65, fontSize: 14, bold: true, color: C.text1, isTextBox: true, margin: 0, valign: "top" });
    ty += 0.75;
  }
  if (points && points.length) {
    slide.addText(points.map((p, i) => ({ text: p, options: { bullet: true, breakLine: i < points.length - 1, paraSpaceAfter: 6 } })),
      { x: x + 0.25, y: ty, w: w - 0.5, h: y + h - ty - 0.2, fontSize: 14, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  }
}
function stat(slide, x, y, w, big, label, colour) {
  slide.addText(big, { x, y, w, h: 1.0, fontSize: 60, bold: true, color: colour || C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "bottom" });
  slide.addText(label, { x, y: y + 1.05, w, h: 1.1, fontSize: 16, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
}
const CHART_TEXT = { catAxisLabelColor: H.dk2, valAxisLabelColor: H.dk2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 12, dataLabelColor: H.dk2,
  titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: H.dk1, valGridLine: { color: "E2DED9", size: 0.5 }, catGridLine: { style: "none" } };
function tableRows(header, rows, opts = {}) {
  const head = header.map((t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: opts.headSize || 14 } }));
  return [head, ...rows.map((r, i) => r.map((t) => ({ text: String(t), options: { fontSize: opts.size || 14, color: C.text1, fill: { color: i % 2 ? C.background2 : C.background1 }, bold: false } })))];
}

// ================= Title =================
section("Opening");
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: currentSection });
  s.addText("Chennai heat, PMAY policy and a TNUHDB block", { placeholder: "title" });
  s.addText("OASIS 2.0 analysis: local climate, housing policy and design of a typical G+3 tenement block. Results to 30 Nov 2026 (Parts 1, 2 and 3A).", { placeholder: "body" });
  s.addNotes("Analysis run with Python scripts in scripts/analysis/ (p1a to p3a). Every number has a source in SOURCES.md, or is marked UNVERIFIED / ASSUMED in OPEN_QUESTIONS.md.");
}
{
  const s = content("The argument in three numbers", "Homes are checked against a May that no longer happens, and no rule asks them to be checked at all",
    "Meteostat hourly, Chennai Meenambakkam (WMO 43279); TMYx chennai.epw; PMAY-U guidelines 2016 and 2.0 (2024), full-text search.");
  stat(s, 0.6, 1.9, 3.7, "49 h", "of dangerous felt heat (heat index ≥ 41 °C) in the design weather file's May, taken from 1946");
  stat(s, 4.8, 1.9, 3.7, "412 h", "in May 2024, measured at the airport: about 7 times the design file");
  stat(s, 9.0, 1.9, 3.7, "0", "mentions of Eco-Niwas Samhita, U-value, RETV, ventilation or shading in the PMAY-U guidelines", C.text1);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.75, w: 12.1, h: 1.8, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "summary card" });
  s.addText([
    { text: "Climate: ", options: { bold: true } }, { text: "the rise is in humid heat and warm nights, not daytime maximums; IMD's temperature-only rule missed the 2024 heatwave.", options: { breakLine: true } },
    { text: "Policy: ", options: { bold: true } }, { text: "PMAY treats climate as advice (\"should promote\", \"create awareness\"), never as a measurable requirement.", options: { breakLine: true } },
    { text: "Design: ", options: { bold: true } }, { text: "the case block is a G+3 walk-up of 21 m² flats; its bedroom's only opening is a 0.75 m balcony door." },
  ], { x: 0.9, y: 4.9, w: 11.5, h: 1.5, fontSize: 16, color: C.text1, isTextBox: true, margin: 0, valign: "middle", paraSpaceAfter: 6 });
}
{
  const s = content("What was analysed", "Three parts, each with its own scripts, figures and sources",
    "Prompt: CLAUDE_CODE_PROMPT_CLIMATE_POLICY_DESIGN.md; outputs in outputs/analysis/.");
  const steps = [
    ["1", "Local climate and site", "1980–2024 record, design file vs 2024, a typical vs a heatwave day, the stand-in site"],
    ["2", "PMAY history", "Timeline 2015–2026, climate then vs now, full-text search of six policy documents"],
    ["3", "Design of the block", "Geometry (drafted, to confirm), materials, ENS checks, critique, baseline run"],
  ];
  steps.forEach(([n, head, body], i) => {
    const x = 0.6 + i * 4.15;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.9, w: 3.8, h: 4.4, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "part card " + n });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 2.2, w: 0.9, h: 0.9, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "number circle " + n });
    s.addText(n, { x: x + 0.3, y: 2.2, w: 0.9, h: 0.9, fontSize: 28, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
    s.addText(head, { x: x + 0.3, y: 3.35, w: 3.2, h: 0.6, fontSize: 20, bold: true, color: C.text1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
    s.addText(body, { x: x + 0.3, y: 4.0, w: 3.2, h: 2.0, fontSize: 16, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  });
  s.addText("Status: Parts 1 and 2 done · Part 3A drafted · 3B–3D next", { x: 0.6, y: 6.4, w: 12.1, h: 0.4, fontSize: 14, bold: true, color: C.accent3, isTextBox: true, margin: 0 });
}

// ================= Part 1 =================
section("Part 1 · Climate");
divider(1, "Local climate, 1980–2024", "Chennai Meenambakkam (airport) record, ERA5 for humidity, station hours from 2016. The rise shows in humid heat and warm nights.");
{
  const s = content("May is the peak of a dry hot season", "Mean daily max about 38 °C and min about 28 °C in May; the rain comes later, Oct–Dec",
    "Meteostat daily, Meenambakkam WMO 43279, 1991–2020 normals; rain from the same record.",
    "The hot season is April to June, before the south-west monsoon. May is dry, so evaporation from the ground doesn't cool the air.");
  fig(s, "1A_01_monthly_temperature", 0.6, 1.65, 6.0, 5.15);
  fig(s, "1A_07_rain_monsoon", 6.75, 1.65, 6.0, 5.15);
}
{
  const s = content("Humid even in the hottest month", "78 % of Apr–Jun hours have relative humidity of 60 % or more",
    "ERA5 via Open-Meteo, 13.08 N 80.27 E; station hours 2015–2024 for the psychrometric chart.",
    "Dew point about 24–26 °C from April to October. Strategies for dry heat (evaporative cooling, closed-up thermal mass) suit Chennai less; air movement and night ventilation fit better. Givoni zones not drawn yet.");
  fig(s, "1A_02a_monthly_humidity", 0.6, 1.65, 4.0, 2.45);
  fig(s, "1A_02b_monthly_dew_point", 0.6, 4.25, 4.0, 2.45);
  fig(s, "1A_08_psychrometric", 4.8, 1.65, 7.9, 5.15);
}
{
  const s = content("Daytime peaks have barely moved", "Summer daily max +0.19 °C a decade at the station; ERA5 disagrees in sign",
    "Meteostat daily 1980–2024 (years with < 80 % of Apr–Jun days greyed out); ERA5 hourly.",
    "Night minimum: +0.05 °C a decade from only 19 usable years, so no clear trend can be shown. ERA5's grid cell is partly sea and smooths peaks: trust the station for peak trends.");
  fig(s, "1A_03a_trend_summer_max", 0.6, 1.65, 6.0, 5.15);
  fig(s, "1A_03b_trend_summer_night_min", 6.75, 1.65, 6.0, 5.15);
}
{
  const s = content("Warm nights are the clearest change", "Nights ≥ 28 °C: 34 a year in the 1980s, 48 a year in 2020–24, 67 in 2024",
    "Meteostat daily, Meenambakkam. Night minimums are nearly complete only from 2015, so the decade comparison is indicative.",
    "Days at or above 40 °C: 12.6 a year in the 1980s, 18.9 in the 2010s, 13.2 in 2020-24, peaks 2012 (38) and 2019 (43). More hot days in the 2010s, but no steady rise.");
  fig(s, "1A_04a_hot_days", 0.6, 1.65, 6.0, 5.15);
  fig(s, "1A_04b_warm_nights", 6.75, 1.65, 6.0, 5.15);
}
{
  const s = content("Dangerous felt heat has doubled", "Hours with heat index ≥ 41 °C at the station: 590 (2016) to 1,369 (2024)",
    "Meteostat hourly 2016–2025 (dew-point check applied); ERA5; US NWS heat index; Vecellio et al. 2022 for the 31 °C wet-bulb limit.",
    "ERA5 gives about 200 h a year with no trend: it undercounts about 5 times, so measured weather drives the risk numbers. Highest wet bulb 31.5-31.8 °C in 2019, 2022-24; no hour near the 35 °C survival limit.");
  fig(s, "1A_05a_heat_index_hours", 0.6, 1.65, 8.3, 5.15);
  card(s, 9.2, 1.75, 3.5, 4.95, "2.3×", "more dangerous hours in nine years", ["2022–2024 are the three highest years", "Wet bulb passed 31 °C for 19 h in 2022, 7 h in 2024", "ERA5 undercounts about 5 times"]);
}
{
  const s = content("Wet bulb: past the limit for young adults", "Some hours each year are above 31 °C wet bulb; none reaches 35 °C",
    "Meteostat hourly (Stull 2011 wet bulb); limits from Vecellio et al. 2022 (31 °C) and Sherwood & Huber 2010 (35 °C).");
  fig(s, "1A_05b_wet_bulb_max", 0.6, 1.65, 8.3, 5.15);
  card(s, 9.2, 1.75, 3.5, 4.95, "31.8 °C", "highest hourly wet bulb measured", ["31.5–31.8 °C in 2019, 2022, 2023, 2024", "ERA5's highest is 30.8 °C", "One 35.3 °C reading in 2025 was a bad humidity value and is filtered out"]);
}
{
  // IMD heatwave events per decade, from the events table
  const rows = fs.readFileSync(path.join(A, "tables", "1A_06_imd_heatwave_events.csv"), "utf8").trim().split(/\r?\n/).slice(1);
  const dec = { "1980s": 0, "1990s": 0, "2000s": 0, "2010s": 0, "2020–24": 0 };
  rows.forEach((r) => { const y = +r.slice(0, 4); const k = y >= 2020 ? "2020–24" : `${Math.floor(y / 10) * 10}s`; dec[k] += 1; });
  const s = content("The official rule missed 2024", "IMD's temperature-only heatwave rule finds no event in 2022–2024",
    "Meenambakkam daily Tmax with the IMD coastal criteria (≥ 37 °C and +4.5 °C over normal; normal ASSUMED as the 1991–2020 day-of-year mean).",
    "The week OASIS uses, 1-7 May 2024, had an outdoor heat index averaging 45 °C, yet the temperature-only rule does not flag it. The official definition doesn't see humid heat.");
  s.addChart(pres.charts.BAR, [{ name: "Heatwave events", labels: Object.keys(dec), values: Object.values(dec) }], {
    x: 0.6, y: 1.7, w: 8.2, h: 5.0, barDir: "col", chartColors: [H.accent1], showValue: true, dataLabelPosition: "outEnd",
    showLegend: false, showTitle: true, title: `IMD heatwave events per decade, 1980–2024 (${rows.length} events)`, valAxisMinVal: 0, ...CHART_TEXT,
    objectName: "IMD events chart",
  });
  card(s, 9.2, 1.75, 3.5, 4.95, "0", "IMD heatwave events in 2022–2024", ["38 events (54 days) since 1980", "Only 2 in the 2020s", "Yet felt heat ≥ 41 °C every hour of 6 May 2024"]);
}
{
  const s = content("The design file is the problem", "Its May comes from 1946: same daytime maximum as 2024, much milder humid heat",
    "TMYx chennai.epw (climate.onebuilding.org), header 'May=1946'; Meteostat hourly May 2024.",
    "Daytime maximums are almost the same, so on temperature alone the design file looks fine. Real nights are 1.3 °C warmer and humidity adds about 5 °C of felt heat every day.");
  s.addTable(tableRows(["May", "Design file (1946)", "Measured 2024"], [
    ["Mean daily max", "36.8 °C", "37.0 °C"],
    ["Mean night min (20–06 h)", "28.4 °C", "29.7 °C"],
    ["Mean humidity", "62.7 %", "71.4 %"],
    ["Mean daily peak felt heat", "43.7 °C", "48.6 °C"],
    ["Days with felt heat ≥ 41 °C", "22", "30 of 31"],
    ["Nights that stay ≥ 28 °C", "22", "28 of 31"],
  ]), { x: 0.6, y: 1.75, w: 5.6, colW: [2.6, 1.5, 1.5], rowH: 0.5, border: { type: "none" }, objectName: "design file vs 2024 table" });
  fig(s, "1B_03_daily_max_felt_heat", 6.5, 1.65, 6.2, 5.15);
}
{
  const s = content("Same daytime heat, warmer nights", "Daily maximum (left) and night minimum (right), every day of May",
    "TMYx chennai.epw; Meteostat hourly May 2024. The airport reports whole degrees, hence the flat line over 9–14 May.",
    "The design file has a 65 °C felt-heat spike on 10 May 1946 at 17:00 (41.1 °C, 58 % RH): probably a reading error, kept as the file has it.");
  fig(s, "1B_01_daily_max", 0.6, 1.65, 6.0, 5.15);
  fig(s, "1B_02_night_min", 6.75, 1.65, 6.0, 5.15);
}
{
  const s = content("A heatwave day has no safe hour", "6 May 2024: all 24 hours at or above 41 °C felt, and the night air never below 31 °C",
    "Meteostat hourly, Meenambakkam: typical day 26 May 2023 (median May day 2016–2024), heatwave day 6 May 2024.",
    "Typical day: 8 h at or above 41 °C felt, peak 45.8 °C. Heatwave day peaked at 54 °C felt although its air peaked lower (38 vs 39 °C). In the 20:00-06:00 power-cut window the air never fell below 28.6 °C (typical) and 31.0 °C (heatwave).");
  fig(s, "1C_01_felt_heat_by_hour", 0.6, 1.65, 6.0, 5.15);
  fig(s, "1C_06_night_air", 6.75, 1.65, 6.0, 5.15);
}
{
  const s = content("The sea breeze arrives at 11:00", "Wind from NE–S by day; at night it stays S–SW instead of turning to a land breeze",
    "Meteostat hourly wind, Meenambakkam, May 2016–2024 (310 May days, 12 without a sea breeze). Sea-breeze sector 45–180° ASSUMED.",
    "Openings facing south-east and south catch the breeze. The airport is about 12 km inland, so the stand-in site, 1.9 km from the coast, gets it earlier.");
  fig(s, "1C_02_wind_direction_by_hour", 0.6, 1.65, 6.2, 5.15);
  fig(s, "1C_02b_wind_rose_day", 6.95, 1.65, 2.85, 5.15);
  fig(s, "1C_02c_wind_rose_night", 9.85, 1.65, 2.85, 5.15);
}
{
  const s = content("The roof takes twice any wall's sun", "Heatwave day sunlight: roof 6.7 kWh/m², east 3.3, west 3.1, north 2.3, south 1.5",
    "pvlib 0.16.1 (NREL SPA, isotropic sky) with ERA5 sunlight, 6 May 2024; sun path for 21 May at the stand-in site.",
    "21 May: sunrise 05:42, sunset 18:28, the sun 82.6 degrees up at noon and slightly north of overhead, so north walls get sun too. West peaks at 15:00 (553 W/m2) in the afternoon heat. The top floor is the worst case.");
  fig(s, "1C_03_sun_path", 0.6, 1.65, 4.3, 5.15);
  fig(s, "1C_04_sun_on_facades", 5.05, 1.65, 7.65, 5.15);
}
{
  const s = content("The city centre is cooler by day", "Nungambakkam minus the airport: −2.2 to −3.0 °C at 11:00–14:00 on the heatwave day",
    "Meteostat hourly, Nungambakkam (WMO 43278, 3-hourly) and Meenambakkam (43279).",
    "No measured urban heat island at city-centre scale in daytime: Nungambakkam is nearer the sea. At night the difference is -0.6 to +0.6 C. Street-level heat is a separate question (OASIS street AC scenario).");
  fig(s, "1C_05_city_minus_airport", 0.6, 1.65, 8.3, 5.15);
  card(s, 9.2, 1.75, 3.5, 4.95, "−3.0 °C", "city centre vs airport, midday", ["About the same at night (−0.6 to +0.6 °C)", "Nearer the sea: the breeze arrives first", "Street-level heat is a separate question"]);
}

section("Part 1D · Site");
divider("1D", "The stand-in site", "Kannagi Nagar TNUHDB G+3 tenement blocks, south Chennai (12.9329 N, 80.2414 E), chosen 30 Nov. The case block is treated as a typical design here, not at its real location.");
{
  const s = content("A colony of long G+3 blocks", `${S1D.buildings_in_circle} buildings in the 250 m circle, median height ${S1D.height_m.median} m; the coast is ${S1D.coast_km.toFixed(1)} km east`,
    "OpenStreetMap (ODbL) via osmnx 2.2.0; heights from Google Open Buildings 2.5D (2023), accessed 30 Nov 2026.");
  fig(s, "1D_01_site_map", 0.6, 1.65, 7.4, 5.15);
  card(s, 8.3, 1.75, 4.4, 4.95, `${S1D.height_m.median} m`, "median building height: G+3 blocks", [
    `${S1D.height_sources.satellite} of ${S1D.buildings_in_circle} heights from satellite data`,
    `OSM outlines cover ${Math.round(S1D.built_cover_osm * 100)} % of the circle`,
    `Coast ${S1D.coast_km.toFixed(1)} km east: within sea-breeze reach`,
    "Moved from 12.9312 N, 80.2328 E, which read low-rise (5.9 m)"]);
}
{
  const g = S1D.gap_to_nearest_m, o = S1D.orientation_long_axis_deg;
  const s = content("Blocks 3 m apart, mostly north–south", `Median gap ${g.median} m (middle half ${g.p25}–${g.p75} m); ${Math.round(o.share_within_20_of_NS * 100)} % of long axes within 20° of N–S`,
    "OpenStreetMap outlines in the 250 m circle; nearest-neighbour gap between outlines.",
    "Most blocks here run north-south, so their long faces take east and west sun. The case block's assumed east-west axis is the minority here. Gaps of about 3 m between 13 m blocks block the breeze and shade only the lower floors.");
  fig(s, "1D_02_orientation", 0.6, 1.65, 5.0, 5.15);
  fig(s, "1D_02b_spacing", 5.75, 1.65, 6.95, 5.15);
}
{
  const sh = S1D.shadows_21_may;
  const s = content("Almost no shade at noon", `Open ground in shade on 21 May: ${Math.round(sh["09:00"].open_ground_in_shade * 100)} % at 09:00, ${Math.round(sh["12:00"].open_ground_in_shade * 100)} % at noon, ${Math.round(sh["17:00"].open_ground_in_shade * 100)} % at 17:00`,
    "OSM outlines + Open Buildings heights; sun from pvlib; convex-hull shadows, trees not included.");
  fig(s, "1D_03_shadows_21_may", 0.6, 1.65, 7.4, 5.15);
  card(s, 8.3, 1.75, 4.4, 4.95, `${Math.round(sh["12:00"].open_ground_in_shade * 100)} %`, "of open ground shaded at noon", [
    `Sun ${sh["12:00"].sun_elevation_deg}° up at noon: shadows fall under the blocks`,
    "The blocks shade each other only in the morning and late afternoon",
    "Trees are left out: the real shade is a little higher"]);
}
{
  const t = S1D.surface_temperature, n = S1D.ndvi, c = S1D.ground_cover;
  const s = content("Hot, hard and treeless ground", `Surface ${t.mean_c} °C at ${t.local_time}; NDVI ${n.mean_ndvi}; ${Math.round(c.built * 100)} % built or paved, trees under 1 %`,
    `Landsat 8/9 C2 L2 (${t.scene}, ${t.date}) via Planetary Computer; ESA WorldCover 2021 v200, 10 m.`,
    "Roofs and ground are already at about 46 C by mid-morning. Only 10 % of the circle is above NDVI 0.3 (green plants).");
  fig(s, "1D_04_surface_temperature", 0.6, 1.65, 4.6, 5.15);
  fig(s, "1D_05_ndvi", 5.3, 1.65, 4.1, 5.15);
  fig(s, "1D_06_ground_surfaces", 9.5, 1.65, 3.2, 5.15);
}
{
  const e = S1D.exposure_index; const f1 = (v) => (+v).toFixed(1); const drv = [...e.drivers].reverse();
  const s = content("Every building is highly exposed", `Heat exposure index ${f1(e.mean)} of 10 (${e.tier}); all ${e.at_or_above_gate_5_5} buildings at or above the 5.5 gate`,
    "OASIS 2.0 heat exposure index (oasis/exposure.py), physical factors only, on the OASIS/HVRA 1.0 scale; computed for the 250 m circle.",
    e.note);
  s.addChart(pres.charts.BAR, [
    { name: "Points", labels: drv.map((d) => d.label), values: drv.map((d) => d.points) },
    { name: "Room left", labels: drv.map((d) => d.label), values: drv.map((d) => +(d.max_points - d.points).toFixed(2)) },
  ], { x: 0.6, y: 1.7, w: 8.2, h: 5.0, barDir: "bar", barGrouping: "stacked", chartColors: [H.accent1, "E2DED9"], showValue: false,
    showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 12, legendColor: H.dk2, showTitle: true,
    title: "What drives the score (points out of each factor's maximum)", ...CHART_TEXT, objectName: "exposure drivers chart" });
  card(s, 9.2, 1.75, 3.5, 4.95, f1(e.mean), `of 10, range ${f1(e.range[0])}–${f1(e.range[1])}`, ["Hot surfaces and few trees give most of the score", "No social factors: exposure, not vulnerability", "Not validated against any measurement"]);
}

// ================= Part 2 =================
section("Part 2 · Policy");
divider(2, "PMAY history and climate", "A timeline of the scheme and its codes, the climate it was designed in, and what six policy documents actually say about heat.");
{
  const s = content("Eleven years of PMAY-Urban", "From the 2015 launch to PMAY-U 2.0 and a possible new building code in 2026",
    "Per-event sources in tables/2A_timeline.csv (PIB, pmay-urban.gov.in, BIS, TN Government); ENS 2018 and ICAP dates secondary; ENS 2024 month and NBC withdrawal UNVERIFIED.",
    "Greater Chennai: 1,00,519 PMAY-U houses sanctioned, 78,556 completed (Rajya Sabha, 23 Mar 2026). TN: 6,85,031 sanctioned, 6,20,420 completed.");
  fig(s, "2A_01_timeline", 0.6, 1.65, 12.1, 5.15);
}
{
  const years = Object.keys(S2B.danger_hours_by_year);
  const labels = ["Design file", ...years];
  const marks = { 2017: true, 2020: true, 2024: true };
  const s = content("Real Mays are far hotter than the design one", "Hours in May with felt heat ≥ 41 °C: design file 49, measured Mays 102–412",
    "Meteostat hourly, Meenambakkam 2016–2025; TMYx chennai.epw (May from 1946). Heat index after US NWS.",
    "Designers use a weather file, not the launch year's weather, so the argument rests on the design file vs recorded heat. Case block built about 2017 (TNSCB, news report 5 May 2017); Chennai LHP designed 2020; PMAY-U 2.0 approved 2024.");
  s.addChart(pres.charts.BAR, [{ name: "Hours ≥ 41 °C felt", labels, values: [S2B.table[0].may_danger_hours, ...years.map((y) => S2B.danger_hours_by_year[y])] }], {
    x: 0.6, y: 1.7, w: 8.2, h: 5.0, barDir: "col", showValue: true, dataLabelPosition: "outEnd", showLegend: false, showTitle: true,
    title: "Hours in May with dangerous felt heat outdoors, out of 744", valAxisMinVal: 0,
    chartColors: ["8C8782", ...years.map((y) => (marks[y] ? H.accent1 : "E9A23B"))], ...CHART_TEXT, objectName: "danger hours chart",
  });
  card(s, 9.2, 1.75, 3.5, 4.95, "7×", "May 2024 vs the design file", ["Red bars: case block built (2017), Chennai LHP designed (2020), PMAY-U 2.0 (2024)", "Daytime maximums barely differ (36.8 vs 37.5 °C)", "A temperature-only check would miss it"]);
}
{
  const s = content("The words that never appear", "Full-text search of every page: hits per term and document",
    "pypdf full-text search of the PMAY-U 2016, operational and 2.0 (2024) guidelines, the AHP SOP and the Chennai LHP booklet; tables/2C_counts.csv.",
    "The 6 AHP SOP hits on 'orientation' are result-oriented, transit-oriented and beneficiary orientation: none is about building orientation.");
  s.addTable(tableRows(["Term", "PMAY-U 2016", "Operational", "PMAY-U 2.0", "AHP SOP", "LHP booklet"], [
    ["Climate", "2", "2", "6", "0", "8"],
    ["Thermal / comfort", "0", "0", "4 / 4", "0", "3 / 4"],
    ["Heat, ventilation, shading, insulation", "0", "0", "0", "0", "1 / 1 / 1 / 2"],
    ["ENS / Eco-Niwas, U-value, RETV", "0", "0", "0", "0", "0"],
    ["NBC", "11", "15", "16", "3", "3"],
  ], { size: 16, headSize: 16 }), { x: 0.6, y: 1.8, w: 12.1, colW: [4.1, 1.6, 1.6, 1.6, 1.5, 1.7], rowH: 0.62, border: { type: "none" }, align: "left", objectName: "hit counts table" });
  s.addText("No PMAY document ever names Eco-Niwas Samhita, a U-value or RETV.", { x: 0.6, y: 5.9, w: 12.1, h: 0.6, fontSize: 20, bold: true, color: C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
}
{
  const s = content("Climate appears only as advice", "Every climate clause in PMAY-U 2.0 is advisory or optional",
    "PMAY-U 2.0 operational guidelines (2024), paras 4.13, 5.2.7, 6.4(iv), 6.9, Annexure-5D item 29; PMAY-U guidelines 2016 paras 2.3, 9.1, 9.3.");
  const q = [
    ["Para 4.13", "\"States/UTs are advised to create awareness … technologies and materials which enhance thermal comfort\"", "Advisory"],
    ["Para 5.2.7", "AHP projects \"should promote use of resource efficient, climate responsive\" materials", "Advisory"],
    ["Para 6.4 (iv)", "Sub-mission to work on \"thermally comfortable, climate smart buildings\"", "Research task"],
    ["Para 6.9", "Extra grant for innovative or demonstration projects", "Optional"],
    ["Annex 5D, 29", "\"Whether any Thermal Comfort / Passive design adopted\"", "Yes/no box"],
    ["Para 5.1.3", "Houses conform to NBC \"building safety and design standards\"", "Mandatory: safety"],
  ];
  q.forEach(([para, text, kind], i) => {
    const col = i % 2, row = Math.floor(i / 2), x = 0.6 + col * 6.15, y = 1.75 + row * 1.65;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 1.5, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" }, objectName: "quote card " + para });
    s.addText(para, { x: x + 0.2, y: y + 0.12, w: 3.2, h: 0.35, fontSize: 14, bold: true, color: C.text1, isTextBox: true, margin: 0 });
    s.addText(kind, { x: x + 3.4, y: y + 0.12, w: 2.35, h: 0.35, fontSize: 14, bold: true, color: kind.startsWith("Mandatory") ? C.accent3 : C.accent1, align: "right", isTextBox: true, margin: 0 });
    s.addText(text, { x: x + 0.2, y: y + 0.5, w: 5.55, h: 0.9, fontSize: 14, italic: true, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  });
}
{
  const s = content("An aspiration, not a design criterion", "No PMAY document requires a flat to be checked against heat",
    "Part 2C conclusion, REPORT_CLIMATE_POLICY_DESIGN.md.",
    "Limits: ENS 2024 could not be read (BEE link returns Page Not Found); TNUHDB design standards are not public; whether Tamil Nadu has notified ENS as mandatory is UNVERIFIED. Any of these could change the conclusion for Chennai.");
  const pts = [
    ["Advisory only", "Climate and comfort are things to \"promote\", be \"aware\" of, or tick on a checklist."],
    ["Nothing measurable", "No ENS, U-value, RETV, ventilation, shading or insulation; no heat-safety target."],
    ["NBC binds size and safety", "The only binding code is used for house size and safety, not heat."],
    ["The showcase stops short", "Chennai's Light House Project markets AAC insulation but reports no indoor temperature."],
  ];
  pts.forEach(([h, b], i) => {
    const y = 1.8 + i * 1.2;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.1, w: 0.7, h: 0.7, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "point " + (i + 1) });
    s.addText(String(i + 1), { x: 0.6, y: y + 0.1, w: 0.7, h: 0.7, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle", isTextBox: true, margin: 0 });
    s.addText(h, { x: 1.6, y, w: 10.9, h: 0.45, fontSize: 20, bold: true, color: C.text1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
    s.addText(b, { x: 1.6, y: y + 0.48, w: 10.9, h: 0.5, fontSize: 16, color: C.text2, isTextBox: true, margin: 0 });
  });
}

// ================= Part 3 =================
section("Part 3 · Design");
divider(3, "The case block", "A TNUHDB tenement block, G+3, 6 flats a floor, built about 2017, analysed as a typical design in Chennai's climate. 3A geometry drafted; values marked ASSUMED wait for confirmation.");
{
  const b = UNIT.block;
  const s = content("A walk-up of six flats a floor", "A stair core between each pair of flats, a shared front verandah, no corridor and no lift",
    "Case block Rhino model (OASIS:: plan layers), drawn from the TNUHDB plate and photos; build year from Daily Thanthi (5 May 2017) and TrichyXpress (16 Feb 2021).",
    "Every flat has a front (south) face and a rear (north) face, if north is the plan top (ASSUMED). The news reports name TNSCB only: the funding scheme is UNVERIFIED.");
  fig(s, "3A_02_block_plan", 0.6, 1.65, 12.1, 3.0);
  const facts = [["G+3", "4 storeys, 24 flats"], ["29.7 × 7.2 m", "block length × depth"], ["~2017", "built by TNSCB, allotted 2018"], ["21.2 m²", "rooms per flat (plate plinth 28 m²)"]];
  facts.forEach(([big, label], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.85, w: 2.9, h: 1.85, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" }, objectName: "fact " + label });
    s.addText(big, { x: x + 0.2, y: 5.0, w: 2.5, h: 0.8, fontSize: 32, bold: true, color: C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0, valign: "middle" });
    s.addText(label, { x: x + 0.2, y: 5.85, w: 2.5, h: 0.7, fontSize: 14, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  });
}
{
  const s = content("One room, a living-entrance and a store", "The bedroom's only outside opening is a 0.75 m door to the rear balcony",
    "Case block Rhino model; room rectangles are inner faces, scaled off the plate. Opening heights ASSUMED (windows 1.2 m at 0.9 m sill, doors 2.1 m).");
  fig(s, "3A_01_unit_plan", 0.6, 1.65, 4.7, 5.15);
  const rooms = UNIT.rooms.map((r) => [r.room, `${r.width_m.toFixed(2)} × ${r.depth_m.toFixed(2)} m`, `${r.area_m2.toFixed(1)} m²`]);
  const plate = { bedroom: "3.25 × 2.1", living: "2.1 × 2.1", store: "3.25 × 1.25", kitchen: "2.1 × 1.2", toilet: "2.5 × 1" };
  s.addTable(tableRows(["Room", "Model", "Area", "Plate label"], rooms.map((r) => [...r, plate[r[0]] || "—"])),
    { x: 5.6, y: 1.75, w: 7.1, colW: [1.6, 2.2, 1.3, 2.0], rowH: 0.45, border: { type: "none" }, objectName: "room table" });
  s.addText([
    { text: "Openings: ", options: { bold: true } },
    { text: "kitchen and living windows 0.70 m (south), store window 0.80 m (north), toilet ventilator 0.75 × 0.6 m. ", options: {} },
    { text: "No sunshade is drawn: ", options: { bold: true } },
    { text: "the verandah slab shades the front, the 1.11 m recessed balcony the rear; the kitchen window has none.", options: {} },
  ], { x: 5.6, y: 4.75, w: 7.1, h: 1.95, fontSize: 14, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
}
{
  const s = content("Values to confirm before 3B", "The plate gives overall sizes and room labels; the rest was assumed when the model was drawn",
    "unit.json (status per value: FROM DRAWING / FROM MODEL / FROM NEWS / ASSUMED / UNKNOWN); OPEN_QUESTIONS.md.");
  const items = [
    ["Heights", "3.0 m floor to floor, 0.15 m slab, 2.85 m rooms, 0.45 m plinth, 0.9 m parapet"],
    ["Walls", "230 mm brick outside, 115 mm brick partitions"],
    ["Room sizes", "model vs plate labels differ by up to 0.24 m (21.2 vs 20.3 m²)"],
    ["Openings", "window, ventilator and door heights and sills"],
    ["Sunshades", "is there a chajja anywhere? none is drawn", "UNKNOWN"],
    ["North", "plan top (rear balcony) assumed to face north"],
  ];
  items.forEach(([h, b, tag], i) => {
    const col = i % 2, row = Math.floor(i / 2), x = 0.6 + col * 6.15, y = 1.75 + row * 1.65;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 1.5, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" }, objectName: "confirm " + h });
    s.addText(tag || "ASSUMED", { x: x + 4.2, y: y + 0.15, w: 1.55, h: 0.35, fontSize: 12, bold: true, color: C.accent1, align: "right", isTextBox: true, margin: 0 });
    s.addText(h, { x: x + 0.2, y: y + 0.12, w: 3.8, h: 0.45, fontSize: 20, bold: true, color: C.text1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
    s.addText(b, { x: x + 0.2, y: y + 0.62, w: 5.55, h: 0.8, fontSize: 14, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  });
}
{
  const s = content("What comes next", "Materials, the ENS checks and a first indoor run",
    "ENS 2018 Part I (BEE): WFRop ≥ 16.66 % warm-humid (Table 1), Uroof ≤ 1.2 W/m²K (3.3.2), RETV ≤ 15 W/m² (3.4.2), warm-humid coefficients a 5.15, b 1.31, c 65.21 (Table 3).");
  const steps = [
    ["3B", "Materials", "Each element's layers and thermal properties, cited (ENS 2018 Table 7, SP 41) and tagged by source"],
    ["3C", "Twelve analyses", "Window-to-wall, openable area vs 16.66 %, RETV vs 15 W/m², roof U vs 1.2, sun, cross-ventilation, compliance table, critique"],
    ["3D", "Baseline model", "One free-running EnergyPlus run, top vs middle flat, on a typical May week"],
  ];
  steps.forEach(([n, h, b], i) => {
    const x = 0.6 + i * 4.15;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.85, w: 3.8, h: 4.6, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" }, objectName: "next " + n });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 2.15, w: 0.95, h: 0.95, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "number circle " + n });
    s.addText(n, { x: x + 0.3, y: 2.15, w: 0.95, h: 0.95, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle", isTextBox: true, margin: 0 });
    s.addText(h, { x: x + 0.3, y: 3.3, w: 3.2, h: 0.55, fontSize: 20, bold: true, color: C.text1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
    s.addText(b, { x: x + 0.3, y: 3.9, w: 3.2, h: 2.4, fontSize: 16, color: C.text2, isTextBox: true, margin: 0, valign: "top" });
  });
}

// ================= Closing =================
section("Sources");
{
  const s = content("Limits and open questions", "Everything marked UNVERIFIED or ASSUMED is listed in OPEN_QUESTIONS.md",
    "OPEN_QUESTIONS.md, 30 Nov 2026.");
  const items = [
    ["ENS 2024", "BEE's file returns 'Page Not Found'; ENS 2018 used"],
    ["NBC 2016", "possibly withdrawn 30 Apr 2026 (reading of the gazette UNVERIFIED)"],
    ["TN and ENS", "whether Tamil Nadu made ENS mandatory: UNVERIFIED"],
    ["Night minimums", "station record sparse before 2015: decade comparison indicative"],
    ["Design file", "a 65 °C felt-heat spike on 10 May 1946 is probably a reading error"],
    ["Block geometry", "heights, walls, opening sizes, sunshades and north still ASSUMED"],
  ];
  s.addTable(tableRows(["Item", "Status"], items, { size: 16, headSize: 16 }), { x: 0.6, y: 1.8, w: 12.1, colW: [3.0, 9.1], rowH: 0.65, border: { type: "none" }, objectName: "open questions table" });
}
{
  const lines = fs.readFileSync(path.join(A, "SOURCES.md"), "utf8").split(/\r?\n/).filter((l) => l.startsWith("| ") && !l.startsWith("| Key") && !l.startsWith("|---"));
  const rows = lines.map((l) => l.split("|").slice(1, -1).map((c) => c.trim()));
  const per = Math.ceil(rows.length / 2);
  [rows.slice(0, per), rows.slice(per)].forEach((chunk, k) => {
    const s = content(`Sources (${k + 1} of 2)`, "Dataset or document, and what it was used for; full URLs and access dates in SOURCES.md",
      "outputs/analysis/SOURCES.md (all accessed 30 Nov 2026).");
    const body = chunk.map((r) => {
      const name = r[1].length > 95 ? r[1].slice(0, 92) + "…" : r[1];
      const url = /^https?:\/\//.test(r[2]) ? r[2] : null;
      return [{ text: name, options: { fontSize: 10, color: C.text1, hyperlink: url ? { url } : undefined, fill: { color: C.background1 } } },
              { text: r[4], options: { fontSize: 10, color: C.text2, fill: { color: C.background1 } } }];
    });
    s.addTable([[{ text: "Dataset / document", options: { bold: true, fontSize: 11, color: C.background1, fill: { color: C.text1 } } },
                 { text: "Used for", options: { bold: true, fontSize: 11, color: C.background1, fill: { color: C.text1 } } }], ...body],
      { x: 0.6, y: 1.7, w: 12.1, colW: [7.3, 4.8], rowH: 0.33, border: { type: "solid", pt: 0.5, color: "E2DED9" }, objectName: "sources table " + (k + 1) });
  });
}
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: currentSection });
  s.addText("Designed for 1946, lived in 2024", { placeholder: "title" });
  s.addText("Chennai's danger is humid heat and hot nights. PMAY never asks a flat to be checked against it. Part 3 tests what that means for one typical TNUHDB block.", { placeholder: "body" });
}

pres.writeFile({ fileName: OUTFILE }).then(async (f) => {
  if (process.env.PPTX_SKILL) {
    const { applyTheme } = require(path.join(process.env.PPTX_SKILL, "scripts", "apply_theme.js"));
    await applyTheme(f, THEME);
  }
  console.log("wrote", f);
});
