"""Climate evidence deck (Review 4 style): published evidence for Chennai's past climate and the
Madurai vs Chennai check. Six slides, saved as their own file to paste into the Review 4 deck.

    1 cover
    2 CSE 2024 Urban Heat Stress Tracker: Chennai (Graphs 6 and 10, reproduced with acknowledgement)
    3 Climate Central 2026 dangerous humid heat days (data table, CC BY 4.0, chart redrawn)
    4 Madurai vs Chennai: dangerous felt-heat hours a year, measured 2016-2025   (OASIS analysis, Part 1F)
    5 when the danger falls: May felt heat by hour of day                          (OASIS analysis, Part 1F)
    6 summary table and what it means for the thesis

Inputs: data/evidence/ (CSE chart crops + report PDF, Climate Central xlsx), outputs/analysis/summary_1F.json
(python scripts/analysis/p1f_madurai_check.py).  Needs python-pptx, pandas, openpyxl, Pillow.

    python docs/deck/climate_evidence_build.py [template.pptx] [out.pptx]
"""
import io
import json
import sys
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "data" / "evidence"
TEMPLATE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\IAAC\THESIS_WORK\PRESENTATIONS\REVIEW_3_17-11-2026_Final.pptx")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else TEMPLATE.parent / "CLIMATE_EVIDENCE_Chennai_Madurai.pptx"
S1F = json.loads((ROOT / "outputs" / "analysis" / "summary_1F.json").read_text(encoding="utf-8"))
CH, MD = S1F["cities"]["Chennai"], S1F["cities"]["Madurai"]

# Review 4 palette and type (docs/deck/review4_build.py)
BG, GREEN, MUTED, RED, CREAM = "201E1C", "2D6A4F", "A39A88", "C8452D", "F1E8D2"
GOLD, GRID, AXIS = "E9C46A", "3D3833", "5A534C"
FONT = "Poppins"
SZ_BOARD, SZ_STAT, SZ_BIG, SZ_BODY, SZ_CAP, SZ_SRC = 13, 18, 40, 12, 9, 8
rgb = RGBColor.from_string

prs = Presentation(str(TEMPLATE))
N_TEMPLATE = len(prs.slides)
LOGO = next(sh for sh in list(prs.slides)[1].shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE and sh.name == "Picture 2")


# ---------------- helpers ----------------
def text(s, x, y, w, h, runs, size=SZ_BODY, color=CREAM, bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    """runs: a string, or a list of (text, overrides) for one paragraph."""
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    for t, o in ([(runs, {})] if isinstance(runs, str) else runs):
        r = p.add_run()
        r.text = t
        f = r.font
        f.name, f.size = FONT, Pt(o.get("size", size))
        f.bold, f.italic = o.get("bold", bold), o.get("italic", italic)
        f.color.rgb = rgb(o.get("color", color))


def rbox(s, x, y, w, h, fill=None, line=None, radius=0.06):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    b.adjustments[0] = radius
    if fill:
        b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else:
        b.fill.background()
    if line:
        b.line.color.rgb = rgb(line); b.line.width = Pt(0.75)
    else:
        b.line.fill.background()
    b.shadow.inherit = False


def new_slide(label=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = rgb(BG)
    lp = s.shapes.add_picture(io.BytesIO(LOGO.image.blob), Inches(12.30), Inches(7.15), Inches(0.92), Inches(0.19))
    for side in ("crop_left", "crop_right", "crop_top", "crop_bottom"):
        setattr(lp, side, getattr(LOGO, side))
    if label:
        w = 0.105 * len(label) + 0.55
        rbox(s, 0.153, 0.147, w, 0.54, fill=GREEN, radius=0.13)
        rbox(s, 0.203, 0.197, w - 0.1, 0.44, line=CREAM, radius=0.11)
        text(s, 0.28, 0.197, w - 0.25, 0.44, label, size=SZ_BOARD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return s


def source(s, t):
    text(s, 0.10, 7.22, 11.9, 0.2, t, size=SZ_SRC, color=MUTED, italic=True)


def heading(s, t, x=0.6, w=8.3):
    text(s, x, 1.0, w, 0.3, t, size=SZ_CAP, bold=True, color=MUTED)


def stat(s, x, y, w, big, label, h=1.15, color=RED):
    rbox(s, x, y, w, h, line=MUTED)
    text(s, x + 0.18, y + 0.12, w - 0.3, 0.42, big, size=SZ_STAT, bold=True, color=color, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.18, y + 0.56, w - 0.3, h - 0.6, label, size=SZ_CAP, italic=True)


def picture_card(s, path, x, y, w, h):
    """A published chart on a white card (the originals have white backgrounds)."""
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    rbox(s, px - 0.1, py - 0.1, pw + 0.2, ph + 0.2, fill="FFFFFF", radius=0.03)
    s.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


def chart(s, kind, x, y, w, h, cats, series, colours, ymax=None, yunit=None, ytitle=None, labels=True, legend=True):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals)
    ch = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.font.name, ch.font.size = FONT, Pt(SZ_CAP)
    ch.font.color.rgb = rgb(CREAM)
    ch.has_title = False
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
    plot = ch.plots[0]
    if kind == XL_CHART_TYPE.COLUMN_CLUSTERED:
        plot.gap_width, plot.overlap = 60, 0
    if labels:
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.font.size, dl.font.bold = Pt(SZ_CAP), True
        dl.font.color.rgb = rgb(CREAM)
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
    for ser, col in zip(plot.series, colours):
        if kind == XL_CHART_TYPE.LINE:
            ser.format.line.color.rgb = rgb(col); ser.format.line.width = Pt(2.5); ser.smooth = False
            ser.marker.style = None
            from pptx.enum.chart import XL_MARKER_STYLE
            ser.marker.style = XL_MARKER_STYLE.NONE
        else:
            ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(col)
    va = ch.value_axis
    if ymax is not None:
        va.maximum_scale = ymax
    if yunit is not None:
        va.major_unit = yunit
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb(GRID)
    va.format.line.fill.background()
    if ytitle:
        va.has_title = True
        va.axis_title.text_frame.text = ytitle
        f = va.axis_title.text_frame.paragraphs[0].runs[0].font
        f.size, f.bold, f.italic, f.name = Pt(SZ_CAP), False, True, FONT
        f.color.rgb = rgb(MUTED)
    ch.category_axis.format.line.color.rgb = rgb(AXIS)
    return ch


# ---------------- 1 cover ----------------
s = new_slide()
text(s, 1.6, 2.4, 10.1, 1.8, [("Chennai's danger is ", {}), ("humid heat", {"color": RED}), (" and ", {}),
                              ("hot nights", {"color": RED}), (". It has got worse, and it is worse than inland.", {})],
     size=SZ_STAT, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 1.6, 4.4, 10.1, 0.5, "OASIS 2.0 · Climate evidence · published studies and a second city", size=SZ_BOARD, bold=True,
     color=RED, align=PP_ALIGN.CENTER)
text(s, 1.6, 4.85, 10.1, 0.4, "CSE 2024 · Climate Central 2026 · Chennai and Madurai airports, measured 2016–2025",
     size=SZ_CAP, italic=True, color=MUTED, align=PP_ALIGN.CENTER)

# ---------------- 2 CSE 2024 ----------------
s = new_slide("2 . A past climate")
for x, big, label, img, title in (
        (0.55, "7 → 31 days", "a summer with daily felt heat (heat index) of 41 °C or more: the 2001–10 average against 2023. "
                              "Days with 37 °C+ air temperature did not rise.",
         "cse2024_chennai_danger_hi_days.png", "DAYS WITH FELT HEAT ≥ 41 °C, CHENNAI SUMMERS (MARCH–AUGUST)"),
        (6.78, "10.2 → 8.5 °C", "how much the city cools from day to night (land surface), the 2001–10 average against 2023. "
                                "Chennai's nights no longer cool as they did.",
         "cse2024_chennai_night_cooling.png", "DAY-TO-NIGHT COOLING OF THE GROUND, CHENNAI SUMMERS 2014–2023")):
    heading(s, title, x=x, w=6.0)
    picture_card(s, EV / img, x + 0.1, 1.45, 5.8, 3.75)
    stat(s, x, 5.55, 6.0, big, label)
source(s, "Data · Somvanshi & Kaur 2024, Urban Heat Stress Tracker: Chennai, Centre for Science and Environment (Graphs 6 and 10), "
          "from IMD stations and NASA MODIS · reproduced with acknowledgement")

# ---------------- 3 Climate Central 2026 ----------------
X = pd.read_excel(EV / "climate_central_2026_dangerous_humid_heat_days.xlsx", sheet_name=None, header=None)
cities, states, countries = (X[k].iloc[3:] for k in ("Global Cities", "Select StatesProvincesTerritori", "Countries"))


def cc_city(n):          # observed 1970-79, observed 2016-25, added by climate change 2016-25
    r = cities[(cities[0] == n) & (cities[2] == "India")].iloc[0]
    return int(r[4]), int(r[5]), int(r[7])


rows = [(n, cc_city(n)) for n in ("Chennai", "Tiruchirappalli", "Madurai")]
r = states[states[0] == "Tamil Nadu"].iloc[0]; rows.append(("Tamil Nadu", (int(r[4]), int(r[5]), int(r[7]))))
r = countries[countries[0] == "India"].iloc[0]; rows.append(("India", (int(r[3]), int(r[4]), int(r[6]))))
CC = dict(rows)

s = new_slide("2 . A past climate . Humid heat")
heading(s, "DAYS A YEAR WITH DANGEROUS HUMID HEAT (DAILY MAXIMUM WET BULB ≥ 25 °C)")
ch = chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.45, 8.3, 5.4, [n for n, _ in rows],
           [("1970–1979", [v[0] for _, v in rows]), ("2016–2025", [v[1] for _, v in rows])], (MUTED, RED),
           ymax=300, yunit=50, ytitle="days a year")
ch.plots[0].data_labels.font.size = Pt(SZ_BODY)
ch.category_axis.tick_labels.font.size = Pt(SZ_BODY)
c0, c1, cc = CC["Chennai"]
t0, t1, tc = CC["Tamil Nadu"]
stat(s, 9.4, 1.45, 3.4, f"{c0} → {c1} days", "a year of dangerous humid heat in Chennai, 1970s against the last ten years (2016–2025)")
stat(s, 9.4, 2.8, 3.4, f"{cc} days", f"of Chennai's {c1} a year are added by climate change; the rest would come without it")
stat(s, 9.4, 4.15, 3.4, f"{t0} → {t1} days", f"across Tamil Nadu. {tc} of the {t1} are added by climate change.")
text(s, 9.4, 5.55, 3.4, 1.3, "Wet bulb 25 °C is a lower bar than the 41 °C heat index used by OASIS: it counts days of humid heat, "
                             "not only the worst hours.", size=SZ_CAP, italic=True, color=MUTED)
source(s, "Data · Climate Central 2026, Global Analysis: Dangerous Humid Heat Rising Due to Climate Change (24 Jun 2026), "
          "ERA5 1970–2025, data table (CC BY 4.0) · chart redrawn")

# ---------------- 4 Madurai vs Chennai, hours a year ----------------
years = sorted(set(CH["by_year"]) & set(MD["by_year"]), key=int)
cm, mm = CH["mean"], MD["mean"]
s = new_slide("Madurai or Chennai?")
heading(s, "HOURS A YEAR WITH DANGEROUS FELT HEAT OUTDOORS (HEAT INDEX ≥ 41 °C), MEASURED AT THE AIRPORTS")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.45, 8.3, 5.4, [str(y) for y in years],
      [("Chennai", [CH["by_year"][y]["danger_hours_scaled"] for y in years]),
       ("Madurai", [MD["by_year"][y]["danger_hours_scaled"] for y in years])], (RED, GOLD),
      ymax=1500, yunit=250, ytitle="hours a year")
stat(s, 9.4, 1.45, 3.4, f"{cm['danger_hours_scaled']:.0f} h vs {mm['danger_hours_scaled']:.0f} h",
     "dangerous hours a year, Chennai against Madurai (2016–2025 average): Chennai has nearly twice as many")
stat(s, 9.4, 2.8, 3.4, f"{cm['danger_days']:.0f} vs {mm['danger_days']:.0f} days",
     "a year that reach 41 °C felt heat at some hour")
stat(s, 9.4, 4.15, 3.4, f"{mm['hot_days']:.0f} vs {cm['hot_days']:.0f} days", "a year at 40 °C air or more, Madurai against Chennai: "
     "Madurai's heat is drier and comes in the day", color=GOLD)
text(s, 9.4, 5.55, 3.4, 1.3, "Madurai 2025 has 270 full days; hours are scaled to a full year. Ten years compare the two "
                             "climates; they are too short for a trend.", size=SZ_CAP, italic=True, color=MUTED)
source(s, "OASIS analysis · Meteostat hourly, Chennai Meenambakkam WMO 43279 and Madurai airport WMO 43360, 2016–2025; "
          "felt heat = US NWS heat index (scripts/analysis/p1f_madurai_check.py)")

# ---------------- 5 by hour of day ----------------
hrs = [str(h) for h in range(24)]
s = new_slide("Madurai or Chennai? . The night")
heading(s, "FELT HEAT (HEAT INDEX) BY HOUR OF DAY, AVERAGE MAY 2016–2025, °C")
ch = chart(s, XL_CHART_TYPE.LINE, 0.6, 1.45, 8.3, 5.4, [f"{int(h):02d}" for h in hrs],
           [("Chennai", [CH["may_heat_index_by_hour"][h] for h in hrs]),
            ("Madurai", [MD["may_heat_index_by_hour"][h] for h in hrs]),
            ("Danger limit 41 °C", [41.0] * 24)], (RED, GOLD, MUTED), ymax=48, yunit=4, ytitle="°C", labels=False)
ch.value_axis.minimum_scale = 28
lim = ch.plots[0].series[2].format.line
lim.width, lim.dash_style = Pt(1.25), MSO_LINE_DASH_STYLE.DASH
ch.category_axis.tick_labels.font.size = Pt(SZ_CAP)
c20, m20 = CH["may_heat_index_by_hour"]["20"], MD["may_heat_index_by_hour"]["20"]
c5, m5 = CH["may_heat_index_by_hour"]["5"], MD["may_heat_index_by_hour"]["5"]
stat(s, 9.4, 1.45, 3.4, f"{c20:.1f} vs {m20:.1f} °C", "felt heat at 20:00 in May, Chennai against Madurai: the hour the "
     "power cut stops the fan")
stat(s, 9.4, 2.8, 3.4, f"{cm['night_danger_hours']:.0f} vs {mm['night_danger_hours']:.0f} h",
     "night hours a year (20:00–06:00) at 41 °C felt heat or more. Madurai's nights cool down; Chennai's do not.")
stat(s, 9.4, 4.15, 3.4, f"{cm['warm_nights']:.0f} vs {mm['warm_nights']:.0f} nights",
     "a year that never fall below 28 °C air, Chennai against Madurai")
text(s, 9.4, 5.55, 3.4, 1.3, f"Coolest hour (05:00): {c5:.1f} °C in Chennai, {m5:.1f} °C in Madurai. "
                             "A body in Chennai gets no cool hours to recover.", size=SZ_CAP, italic=True, color=MUTED)
source(s, "OASIS analysis · Meteostat hourly, WMO 43279 and 43360, every May 2016–2025, mean by local hour; "
          "felt heat = US NWS heat index (scripts/analysis/p1f_madurai_check.py)")

# ---------------- 6 summary ----------------
s = new_slide("Madurai or Chennai? . So what")
heading(s, "AVERAGE A YEAR, 2016–2025, MEASURED AT THE AIRPORTS", w=7.4)
metrics = [("Hours at felt heat ≥ 41 °C", "danger_hours_scaled", "Chennai"),
           ("Days reaching felt heat ≥ 41 °C", "danger_days", "Chennai"),
           ("Night hours (20–06 h) at ≥ 41 °C", "night_danger_hours", "Chennai"),
           ("Warm nights (never below 28 °C)", "warm_nights", "Chennai"),
           ("Days with wet bulb ≥ 25 °C", "wb25_days", "Chennai"),
           ("Hot days (air ≥ 40 °C)", "hot_days", "Madurai")]
tbl = s.shapes.add_table(len(metrics) + 2, 3, Inches(0.6), Inches(1.45), Inches(7.4), Inches(4.6)).table
tbl.columns[0].width, tbl.columns[1].width, tbl.columns[2].width = Inches(4.2), Inches(1.6), Inches(1.6)
cells = [("", "Chennai", "Madurai")] + [(lab, f"{cm[k]:.0f}", f"{mm[k]:.0f}") for lab, k, _ in metrics] + \
        [("Humid-heat days, 1970s → 2016–25 (Climate Central)", f"{CC['Chennai'][0]} → {CC['Chennai'][1]}",
          f"{CC['Madurai'][0]} → {CC['Madurai'][1]}")]
worse = [None] + [w for _, _, w in metrics] + ["Madurai"]
for i, row in enumerate(cells):
    for j, v in enumerate(row):
        c = tbl.cell(i, j)
        c.fill.solid(); c.fill.fore_color.rgb = rgb("2A2724" if i % 2 else BG)
        c.margin_left = c.margin_right = Inches(0.1)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = c.text_frame
        tf.text = v
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        f = p.runs[0].font if p.runs else p.font
        f.name, f.size = FONT, Pt(SZ_BODY if i else SZ_CAP)
        hot = i > 0 and j > 0 and row[0] and worse[i] == ("Chennai", "Madurai")[j - 1]
        f.bold = i == 0 or hot
        f.color.rgb = rgb(MUTED if i == 0 else (RED if hot else CREAM))
text(s, 0.6, 6.2, 7.4, 0.5, "Red: the worse of the two. The last row is ERA5 (Climate Central); the rest are station hours.",
     size=SZ_CAP, italic=True, color=MUTED)
stat(s, 8.6, 1.45, 4.2, "Keep Chennai", "Most dangerous hours, almost all of the dangerous nights, the 20:00 power-cut story, "
     "the most PMAY homes (78,556 in Greater Chennai) and the calibrated model.", h=1.55)
stat(s, 8.6, 3.2, 4.2, "Madurai: the trend", f"Humid heat is spreading inland: {CC['Madurai'][0]} → {CC['Madurai'][1]} days a year "
     "since the 1970s. One line in the story, not the case.", h=1.4, color=GOLD)
stat(s, 8.6, 4.8, 4.2, "Later: a second city", "Run the case block on Madurai weather. Expect roof and wall fixes to matter more, "
     "night ventilation less: a test that the tool is not tied to Chennai.", h=1.4, color=MUTED)
source(s, "OASIS analysis · Meteostat hourly WMO 43279, 43360 (2016–2025) · Climate Central 2026 (CC BY 4.0) · "
          "PMAY-U homes: Rajya Sabha unstarred question 3425, 23 Mar 2026")

# keep only the new slides
sld = prs.slides._sldIdLst
for sid in list(sld)[:N_TEMPLATE]:
    prs.part.drop_rel(sid.rId)
    sld.remove(sid)
prs.save(str(OUT))
print(OUT)
