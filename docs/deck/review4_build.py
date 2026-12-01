"""Review 4 deck, built on the Review 3 template (theme, logo, video and the slides made by hand).

Story follows German's review (memory 2026-11-29): the seven-slide arc first (housing -> past climate ->
heat deaths -> what is heat stress -> no AC + cuts -> electricity or passive? -> the tool), one metric
a slide, global and local never on one slide; then one typology -> ground truth -> with / without
passive fixes -> going red in 2030 / 2050 -> the block and the grid -> people later; materiality is a gap.
Never names the case block.

Every source line says where the number comes from:
    "OASIS 2.0 run"      EnergyPlus through the tool's engine (oasis/), outputs/...
    "OASIS analysis"     scripts/analysis/ (Parts 1-3A), OASIS chart kit + public data
    "Data"               published sources (literature, government)

    python docs/deck/review4_build.py [template.pptx] [out.pptx]
Needs python-pptx. Charts: outputs/analysis/figures_deck/ (OASIS_FIG_THEME=deck on scripts/analysis/*).
"""
import copy
import json
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\IAAC\THESIS_WORK\PRESENTATIONS\REVIEW_3_17-11-2026_Final.pptx")
OUTFILE = Path(sys.argv[2]) if len(sys.argv) > 2 else TEMPLATE.parent / "REVIEW_4_02-12-2026.pptx"
FIG = ROOT / "outputs" / "analysis" / "figures_deck"
A = ROOT / "outputs" / "analysis"

# Template palette and type (read from the template's slide XML)
BG, GREEN, MUTED, RED, CREAM = "201E1C", "2D6A4F", "A39A88", "C8452D", "F1E8D2"
GOLD, PANEL, GRID, AXIS = "E9C46A", "2A2724", "3D3833", "5A534C"
FONT = "Poppins"
SZ_BOARD, SZ_STAT, SZ_BIG, SZ_BODY, SZ_CAP, SZ_SRC = 13, 18, 40, 12, 9, 8


def rgb(h):
    return RGBColor.from_string(h)


# ---------------- data ----------------
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
D3 = J(ROOT / "docs/deck/deck_data.json")
R3 = J(ROOT / "docs/deck/review3_data.json")
S1B, S1D, S2B, UNIT = (J(A / f) for f in ("summary_1B.json", "summary_1D.json", "summary_2B.json", "unit.json"))
ROB = J(ROOT / "outputs/robustness/summary.json")
CROSS = J(ROOT / "outputs/crosscheck/crosscheck.json")
BLOCK = J(ROOT / "outputs/block/sengulam/summary.json")       # file name kept; the block is never named
FLATS = pd.read_csv(ROOT / "outputs/block/sengulam/flats.csv")
FUTURE = {"2024": (59, 104), "2030": (28, 81), "2050": (0, 12)}   # as built, white roof + AAC (HANDOFF 2026-11-20)
_h = pd.read_csv(ROOT / "outputs/scenarios/hourly.csv")
_h = _h[(_h["weather"] == "airport (measured)") & (_h["design"] == "top floor") & (_h["power_cut"] == "heatwave + power cut 20-21 h")]
HOURLY_SAFE = (~_h["danger"].astype(bool)).tolist()          # the baseline run, 168 hours

# Measured outdoor felt heat, 1-7 May 2024 (Meenambakkam station hours, the tool's heat index):
# docs/deck/outdoor_heat.py writes it. Row i = hour i to i+1.
_o = J(ROOT / "docs/deck/outdoor_heat.json")
SAFE_LIMIT_C, OUT_HI = _o["safe_limit_c"], _o["heat_index_c"]
OUT_SAFE = [h < SAFE_LIMIT_C for h in OUT_HI]                 # 168 measured hours
OUT_CUT = [OUT_HI[d * 24 + 20] for d in range(7)]             # 20:00-21:00, the power-cut hour
assert len(OUT_SAFE) == 168

prs = Presentation(str(TEMPLATE))
TPL = list(prs.slides)                        # template slides, 0-based
BLANK = prs.slide_layouts[6]


# ---------------- assets taken from the template ----------------
def find_pictures(slide):
    out = {}
    def walk(shapes):
        for sh in shapes:
            if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
                walk(sh.shapes)
            elif sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                out[sh.name] = sh
    walk(slide.shapes)
    return out

P2, P4, P6 = find_pictures(TPL[1]), find_pictures(TPL[3]), find_pictures(TPL[5])
LOGO = P2["Picture 2"]
ICON = {"bolt": P4["Picture 36"], "house": P4["Picture 58"], "drop": P4["Picture 46"], "thermo": P4["Image 1"],
        "sun": P6["Picture 7"], "book": P6["Picture 11"], "heart": P2["Picture 61"], "snow": P2["Picture 62"], "fan": P2["Picture 63"]}
import io


def put_picture(slide, src, x, y, w, h):
    """Copy a template picture (with its crop) onto a new slide."""
    pic = slide.shapes.add_picture(io.BytesIO(src.image.blob), Inches(x), Inches(y), Inches(w), Inches(h))
    for side in ("crop_left", "crop_right", "crop_top", "crop_bottom"):
        setattr(pic, side, getattr(src, side))
    return pic


# ---------------- drawing helpers ----------------
def new_slide():
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(BG)
    put_picture(s, LOGO, 12.30, 7.15, 0.92, 0.19)
    return s


def text(slide, x, y, w, h, runs, size=SZ_BODY, color=CREAM, bold=False, italic=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=None):
    """runs: a string, or a list of paragraphs, each a list of (text, overrides) or a string."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        for t in (para if isinstance(para, list) else [(para, {})]):
            if isinstance(t, str):
                t = (t, {})
            r = p.add_run()
            r.text = t[0]
            o = t[1]
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def board(slide, label):
    """The template's green street-name board, top left."""
    w = 0.105 * len(label) + 0.55
    o = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.153), Inches(0.147), Inches(w), Inches(0.54))
    o.adjustments[0] = 0.13
    o.fill.solid(); o.fill.fore_color.rgb = rgb(GREEN); o.line.fill.background(); o.shadow.inherit = False
    i = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.203), Inches(0.197), Inches(w - 0.1), Inches(0.44))
    i.adjustments[0] = 0.11
    i.fill.background(); i.line.color.rgb = rgb(CREAM); i.line.width = Pt(0.75); i.shadow.inherit = False
    text(slide, 0.28, 0.197, w - 0.25, 0.44, label, size=SZ_BOARD, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def source(slide, t):
    text(slide, 0.10, 7.22, 11.9, 0.2, t, size=SZ_SRC, color=MUTED, italic=True)


def box(slide, x, y, w, h, fill=None, line=MUTED, radius=0.06):
    b = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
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
    return b


def stat(slide, x, y, w, big, label, h=1.0, color=RED):
    """Template stat box: thin outline, terracotta number, small italic label."""
    box(slide, x, y, w, h)
    text(slide, x + 0.18, y + 0.12, w - 0.3, 0.42, big, size=SZ_STAT, bold=True, color=color, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.18, y + 0.55, w - 0.3, h - 0.6, label, size=SZ_CAP, italic=True)


def big_number(slide, number, label, icon=None, y=2.6):
    """One metric, centred (the arc slides)."""
    if icon:
        put_picture(slide, ICON[icon], 6.28, y - 1.05, 0.78, 0.78)
    text(slide, 1.5, y, 10.33, 1.0, number, size=SZ_BIG, bold=True, color=RED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 2.5, y + 1.05, 8.33, 0.8, label, size=SZ_STAT, italic=True, align=PP_ALIGN.CENTER)


def under(slide, t):
    """Small centred line under a big number."""
    text(slide, 2.5, 4.55, 8.33, 0.4, t, size=SZ_CAP, color=MUTED, italic=True, align=PP_ALIGN.CENTER)


def fig(slide, name, x, y, w, h):
    from PIL import Image
    f = FIG / f"{name}.png"
    iw, ih = Image.open(f).size
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    box(slide, px - 0.12, py - 0.12, pw + 0.24, ph + 0.24, fill=PANEL, line=None, radius=0.03)
    slide.shapes.add_picture(str(f), Inches(px), Inches(py), Inches(pw), Inches(ph))


def caption(slide, x, y, w, t):
    text(slide, x, y, w, 0.5, t, size=SZ_CAP, color=MUTED, italic=True)


def why(slide, x, y, w, head, runs):
    """'WHY IT MATTERS' block of the key-paper slides."""
    text(slide, x, y, w, 0.3, head, size=SZ_BOARD, bold=True, color=MUTED)
    text(slide, x, y + 0.38, w, 1.6, runs, size=SZ_BODY, italic=True)


def style_chart(ch, legend=False):
    ch.font.name = FONT
    ch.font.size = Pt(SZ_CAP)
    ch.font.color.rgb = rgb(CREAM)
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(SZ_CAP)
        ch.legend.font.color.rgb = rgb(CREAM)
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb(GRID)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(SZ_CAP); va.tick_labels.font.color.rgb = rgb(MUTED)
    ca = ch.category_axis
    ca.format.line.color.rgb = rgb(AXIS)
    ca.tick_labels.font.size = Pt(SZ_CAP); ca.tick_labels.font.color.rgb = rgb(MUTED)
    ca.has_major_gridlines = False


def chart(slide, kind, x, y, w, h, cats, series, colors, legend=False, labels=True, fmt='0', gap=60, overlap=None,
          point_colors=None, title=None):
    box(slide, x, y, w, h, fill=PANEL, line=None, radius=0.03)
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals)
    top = y + 0.1
    if title:
        text(slide, x + 0.25, y + 0.15, w - 0.5, 0.3, title, size=SZ_CAP, bold=True)
        top = y + 0.45
    gf = slide.shapes.add_chart(kind, Inches(x + 0.15), Inches(top), Inches(w - 0.3), Inches(y + h - top - 0.1), cd)
    ch = gf.chart
    ch.has_title = False
    style_chart(ch, legend)
    plot = ch.plots[0]
    plot.gap_width = gap
    if overlap is not None:
        plot.overlap = overlap
    for i, s in enumerate(plot.series):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(colors[i % len(colors)])
        s.format.line.fill.background()
        s.invert_if_negative = False
    if point_colors:
        for i, c in enumerate(point_colors):
            pt = plot.series[0].points[i]
            pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(c)
    if labels:
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.font.size = Pt(SZ_CAP); dl.font.color.rgb = rgb(CREAM); dl.number_format = fmt; dl.number_format_is_linked = False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
    return ch


def divider(label, sentence_runs):
    """Section opener in the style of template slide 8: one sentence, key words in terracotta."""
    s = new_slide()
    board(s, label)
    text(s, 2.4, 2.9, 8.5, 1.6, [sentence_runs], size=SZ_STAT, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    return s


H = lambda t: (t, {"bold": True, "italic": False, "color": RED, "size": 22})   # highlighted words


def heatmap(slide, safe, x, y, cell, gap=0.04, days=True, hours=True, title=None):
    """One square per hour, 7 days x 24 h (the mock deck's grid): gold safe, terracotta danger."""
    if title:
        text(slide, x, y - 0.32, 24 * (cell + gap), 0.28, title, size=SZ_CAP, bold=True)
    left = x + (0.62 if days else 0)
    for d in range(7):
        if days:
            text(slide, x, y + d * (cell + gap) + (cell - 0.17) / 2, 0.6, 0.2, f"{d + 1} May", size=SZ_SRC, color=MUTED, italic=True)
        for hh in range(24):
            sq = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left + hh * (cell + gap)), Inches(y + d * (cell + gap)),
                                        Inches(cell), Inches(cell))
            sq.fill.solid(); sq.fill.fore_color.rgb = rgb(GOLD if safe[d * 24 + hh] else RED)
            sq.line.fill.background(); sq.shadow.inherit = False
    if hours:
        for hh in (0, 6, 12, 18):
            text(slide, left + hh * (cell + gap), y + 7 * (cell + gap) + 0.02, 0.6, 0.2, f"{hh:02d}:00", size=SZ_SRC, color=MUTED, italic=True)
    return left


def key(slide, x, y, w=6.0):
    text(slide, x, y, w, 0.3, [[("■ ", {"color": GOLD, "italic": False}), ("safe hour   ", {}), ("■ ", {"color": RED, "italic": False}),
                                ("danger hour (felt heat 41 °C or more)", {})]], size=SZ_CAP, italic=True)


def table(slide, rows, x, y, widths, h, size=SZ_CAP + 1, fills=None):
    """Template-style table: green header, alternating dark rows; fills[r][c] overrides a cell colour."""
    tbl = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(sum(widths)), Inches(h)).table
    for c, wdt in enumerate(widths):
        tbl.columns[c].width = Inches(wdt)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            f = (fills[r][c] if fills and fills[r][c] else None) or (GREEN if r == 0 else (PANEL if r % 2 else BG))
            cell.fill.solid(); cell.fill.fore_color.rgb = rgb(f)
            cell.text = str(val)
            for run in cell.text_frame.paragraphs[0].runs:
                run.font.name = FONT; run.font.size = Pt(size); run.font.bold = r == 0 or c == 0
                run.font.color.rgb = rgb(BG if f == GOLD else CREAM)
    return tbl


SCEN = pd.read_csv(ROOT / "outputs/scenarios/hourly.csv")
SCEN_R = pd.read_csv(ROOT / "outputs/scenarios/results.csv")
OUTAGE = J(ROOT / "outputs/outages/summary.json")["hot_season"]
SURR = J(ROOT / "outputs/surrogate_metrics.json")
UR_FILE = A / "unit_runs.json"
UR = J(UR_FILE)["cases"] if UR_FILE.exists() else {}
PF = J(ROOT / "outputs/plan_fields/U3/fields.json")
CUTS = [("heatwave alone (no power cut)", "No cut"), ("heatwave + power cut 20-21 h", "Cut 20–21 h"),
        ("power cut at peak heat (14-15 h)", "Cut 14–15 h"), ("power cut 20-06 h (through the night)", "Cut 20–06 h"),
        ("no power all week", "No power all week")]
AIRS = [("airport (measured)", "Airport"), ("city centre (measured)", "City centre"),
        ("city-centre wind (measured)", "City-centre wind"), ("street beside AC units (+1 C at night, literature)", "Street beside AC units")]


def scen_safe(weather, design, cut):
    h = SCEN[(SCEN["weather"] == weather) & (SCEN["design"] == design) & (SCEN["power_cut"] == cut)]
    return (~h["danger"].astype(bool)).tolist()


def scen_row(weather, design, cut):
    return SCEN_R[(SCEN_R["weather"] == weather) & (SCEN_R["design"] == design) & (SCEN_R["power_cut"] == cut)].iloc[0]


def pic(slide, path, x, y, w, h, panel=PANEL):
    """A tool PNG (light background) fitted in a box."""
    from PIL import Image
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    pw, ph = iw * k, ih * k
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


# ================= build the new slides =================
ORDER = []          # final order: template slides (by index) and new slides


def add(s):
    ORDER.append(s)
    return s


# --- 1 Cover: German's entry line
s = add(new_slide())
text(s, 1.6, 2.5, 10.1, 1.8, [[("India is building ", {}), H("millions of homes"), (" for a ", {}), H("climate"),
                              (" that ", {}), H("no longer exists"), (".", {})]],
     size=SZ_STAT, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 1.6, 4.5, 10.1, 0.5, "OASIS 2.0 · Review 4 · 2 December 2026", size=SZ_BOARD, bold=True, color=RED, align=PP_ALIGN.CENTER)
text(s, 1.6, 4.95, 10.1, 0.4, "Nithik Vairamuthu · Master in AI for Architecture and the Built Environment · IAAC Barcelona",
     size=SZ_CAP, italic=True, color=MUTED, align=PP_ALIGN.CENTER)
add(TPL[2])                                    # Chennai pixel map

# --- the seven-slide arc, one metric each
s = add(new_slide()); board(s, "1 . Housing")
big_number(s, "1 crore", "affordable homes finished under PMAY-Urban, India's housing plan. That's 10 million homes.", "house")
under(s, "PMAY-Urban 2.0 adds as many again by 2029.")
source(s, "Data · DD India, Aug 2026 (1.25 crore sanctioned, over 1 crore finished) · Union Cabinet, 9 Aug 2024 (PMAY-U 2.0)")

s = add(new_slide()); board(s, "1 . Housing . Tamil Nadu")
big_number(s, "6,20,420", "PMAY-Urban homes finished in Tamil Nadu, of 6,85,031 sanctioned", "house")
under(s, "Greater Chennai alone: 78,556 finished of 1,00,519 sanctioned.")
source(s, "Data · Rajya Sabha unstarred question 3425, 23 Mar 2026 (pmay-urban.gov.in/PHQ/RSUQ-3425.pdf)")

s = add(new_slide()); board(s, "2 . A past climate")
years = list(S2B["danger_hours_by_year"].keys())
vals = [S2B["table"][0]["may_danger_hours"]] + [S2B["danger_hours_by_year"][y] for y in years]
ch = chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.4, 5.6, ["Design\nfile"] + years, [("Hours", vals)], [GOLD],
           point_colors=[MUTED] + [RED if y in ("2017", "2024") else GOLD for y in years],
           title="Hours in May with dangerous felt heat outdoors (heat index ≥ 41 °C), out of 744")
stat(s, 9.4, 1.3, 3.4, "49 h → 412 h", "design weather file's May (taken from 1946) against May 2024")
stat(s, 9.4, 2.5, 3.4, "7×", "more dangerous hours in a real May than in the May homes are designed for")
text(s, 9.4, 3.75, 3.4, 2.0, [[("Grey ", {"bold": True, "italic": False, "color": MUTED}), ("design file  ", {}),
                               ("Gold ", {"bold": True, "italic": False, "color": GOLD}), ("measured May  ", {}),
                               ("Red ", {"bold": True, "italic": False, "color": RED}), ("case block built (2017), PMAY-U 2.0 (2024)", {})]],
     size=SZ_CAP, italic=True)
source(s, "OASIS analysis · Meteostat hourly, Chennai Meenambakkam 2016–2025; TMYx chennai.epw (climate.onebuilding.org); US NWS heat index")

s = add(new_slide()); board(s, "3 . Heat deaths")
big_number(s, "546,000", "people die from heat every year, worldwide", "heart")
under(s, "Many of these deaths happen at home, at night, when the body cannot cool down.")
source(s, "Data · Lancet Countdown on health and climate change, 2025")

# 4a: the plain explanation German asked for (no data, three steps + one example)
s = add(new_slide()); board(s, "4 . What is heat stress?")
text(s, 1.0, 0.95, 11.33, 0.6, "Heat stress is when the body can't get rid of its heat", size=SZ_STAT + 4, bold=True,
     align=PP_ALIGN.CENTER)
STEPS = [("thermo", "1 . The body makes heat", "Even at rest, we have to lose heat all the time to stay at 37 °C."),
         ("drop", "2 . Sweat must dry to cool", "In humid air, like Chennai's, sweat can't dry. It drips off and doesn't cool."),
         ("heart", "3 . Heat builds up", "Tiredness and cramps, then heat exhaustion, then heat stroke. Worst at night, when there's no rest.")]
for i, (ic, head, body) in enumerate(STEPS):
    x = 0.9 + i * 4.0
    put_picture(s, ICON[ic], x + 1.36, 1.85, 0.78, 0.78)
    text(s, x, 2.8, 3.5, 0.4, head, size=SZ_STAT - 2, bold=True, align=PP_ALIGN.CENTER)
    text(s, x, 3.3, 3.5, 0.9, body, size=SZ_BODY, italic=True, align=PP_ALIGN.CENTER)
text(s, 1.0, 4.45, 11.33, 0.4, "Felt heat = air temperature + humidity. The same 35 °C day:", size=SZ_BODY, bold=True,
     align=PP_ALIGN.CENTER)
stat(s, 2.6, 4.95, 3.8, "feels 37 °C", "35 °C in dry air (40 % humidity)", h=1.0, color=GOLD)
stat(s, 6.93, 4.95, 3.8, "feels 50 °C", "35 °C in humid air (70 % humidity), like Chennai's", h=1.0)
text(s, 1.0, 6.2, 11.33, 0.4, [[("At 41 °C felt heat or more, the body can't cool itself. ", {"bold": True, "italic": False}),
                                ("That's the danger line used in this thesis.", {})]], size=SZ_BODY, italic=True,
     align=PP_ALIGN.CENTER)
source(s, "Data · US NWS heat index (felt heat; 'danger' band 39–51 °C: heat exhaustion likely, heat stroke possible); "
          "Vecellio et al. 2022, J Appl Physiol (humid heat limit for young adults)")

# 4b: what that looks like in Chennai, measured
s = add(new_slide()); board(s, "4 . Heat stress in Chennai")
text(s, 0.6, 1.0, 12.1, 0.5, "In the 2024 heatwave, the danger line was crossed almost all week", size=SZ_STAT, bold=True)
n_out = sum(OUT_SAFE)
text(s, 0.6, 2.3, 3.6, 1.2, [[(f"{n_out}", {"size": 66, "bold": True, "italic": False, "color": GOLD}),
                              (" / 168", {"size": 28, "bold": True, "italic": False, "color": MUTED})]], size=SZ_STAT)
text(s, 0.6, 3.7, 3.4, 1.3, "hours outdoors were below 41 °C felt heat in the 2024 heatwave, almost all before sunrise.",
     size=SZ_STAT, italic=True)
stat(s, 0.6, 5.25, 3.6, "34.7 °C indoors at 8–9 pm",
     "peak after dark in 50 Chennai homes with sensors (Oct 2025–Apr 2026); rarely below 31 °C, humidity above 75 %", h=1.25)
left = heatmap(s, OUT_SAFE, 4.55, 2.3, 0.29, gap=0.04)
key(s, left, 5.0)
n_cut = sum(h >= SAFE_LIMIT_C for h in OUT_CUT)
caption(s, left, 5.35, 7.9, f"One square is one hour, measured outdoors. At 8–9 pm, when the power cuts come, felt heat was "
        f"41 °C or more on {n_cut} of 7 nights (up to {max(OUT_CUT):.1f} °C). Week peak {max(OUT_HI):.0f} °C, mean {sum(OUT_HI) / 168:.0f} °C.")
source(s, "OASIS analysis · Meteostat hourly, Meenambakkam, 1–7 May 2024; US NWS heat index · Data · "
          "Climate Trends 2026, 50 Chennai homes (via Down To Earth)")

s = add(new_slide()); board(s, "5 . No AC, and power cuts")
big_number(s, "92 %", "of Indian homes have no air conditioner. A ceiling fan is what most families have, and a power cut stops it.", "fan")
source(s, "Data · Carbon Brief 2026 (about 8 % of homes had AC in 2024) · NSS Multiple Indicator Survey 2020–21 (4.9 %)")

s = add(new_slide()); board(s, "6 . Electricity or passive?")
text(s, 1.5, 1.7, 10.33, 0.6, "Cool the people with power, or cool the home with design?", size=SZ_STAT, bold=True, align=PP_ALIGN.CENTER)
put_picture(s, ICON["bolt"], 3.15, 2.75, 0.78, 0.78)
put_picture(s, ICON["sun"], 9.4, 2.75, 0.78, 0.78)
stat(s, 1.6, 3.75, 4.0, "21.7 GW", "record Tamil Nadu peak power demand: the evening AC peak is when cuts come", h=1.2)
stat(s, 7.7, 3.75, 4.0, "+45 h", "safe hours a week from a white roof + AAC walls, for about ₹1,000 a flat (OASIS)", h=1.2)
source(s, "Data · Lok Sabha, Aug 2025 (TN peak demand) · OASIS 2.0 run, top-floor flat, recorded heatwave 1–7 May 2024 · costs TN PWD SoR 2024–25 (roof); wall rates estimated")
add(TPL[5])                                    # reasons: code / PMAY / heat plans / power cuts

# --- 7 The tool
add(TPL[6]); add(TPL[8]); add(TPL[15])         # OASIS 2.0 title, definition, walkthrough video
add(TPL[10]); add(TPL[13]); add(TPL[14])       # key papers kept: Chen, Mehraban, Wu (Phoenix papers dropped)

# ================= Evidence: climate (Part 1) =================
add(divider("Evidence . Climate", [("The rise is in ", {}), H("humid heat"), (" and ", {}), H("warm nights"),
                                   (", not in daytime maximums.", {})]))
CLIM = [
    ("Climate . Season", "1A_01_monthly_temperature", "38 °C", "mean daily max in May, the hottest month (1991–2020)",
     "Mean daily min about 28 °C. The hot season, April to June, comes before the south-west monsoon.",
     "OASIS analysis · Meteostat daily, Meenambakkam WMO 43279, 1991–2020 normals"),
    ("Climate . Rain", "1A_07_rain_monsoon", "~400 mm", "rain in November; May is dry",
     "Most rain falls Oct–Dec (north-east monsoon). A dry hot season: no evaporation from wet ground to cool the air.",
     "OASIS analysis · Meteostat daily rain, Meenambakkam; ERA5 grid cell"),
    ("Climate . Humidity", "1A_08_psychrometric", "78 %", "of Apr–Jun hours have relative humidity of 60 % or more",
     "Dry-heat strategies (evaporative cooling, a closed-up heavy house) suit Chennai less. Air movement and night ventilation fit better.",
     "OASIS analysis · ERA5 via Open-Meteo, 13.08 N 80.27 E, Apr–Jun 2015–2024"),
    ("Climate . Daytime peaks", "1A_03a_trend_summer_max", "+0.19 °C", "a decade: summer daily maximum at the airport, 1980–2024",
     "ERA5 shows −0.32 °C a decade: a sea-mixed 25 km grid cell smooths peaks. Trust the station for peak trends.",
     "OASIS analysis · Meteostat daily 1980–2024 (years with < 80 % of Apr–Jun days greyed out); ERA5 hourly"),
    ("Climate . Warm nights", "1A_04b_warm_nights", "67", "nights at or above 28 °C in 2024 (34 a year in the 1980s)",
     "The clearest change. Night minimums are nearly complete only from 2015, so the decade comparison is indicative.",
     "OASIS analysis · Meteostat daily, Meenambakkam"),
    ("Climate . Hot days", "1A_04a_hot_days", "43", "days at or above 40 °C in 2019, the record year",
     "12.6 a year in the 1980s, 18.9 in the 2010s, 13.2 in 2020–24: more in the 2010s, but no steady rise.",
     "OASIS analysis · Meteostat daily, Meenambakkam"),
    ("Climate . Dangerous hours", "1A_05a_heat_index_hours", "590 → 1,369 h", "a year with felt heat ≥ 41 °C, 2016 to 2024 (measured)",
     "ERA5 gives about 200 h a year with no trend: it undercounts about 5 times, so measured weather drives the risk numbers.",
     "OASIS analysis · Meteostat hourly 2016–2025 (dew-point check); ERA5; US NWS heat index"),
    ("Climate . Wet bulb", "1A_05b_wet_bulb_max", "31.8 °C", "highest hourly wet bulb, past the 31 °C limit found for young adults",
     "31.5–31.8 °C in 2019, 2022, 2023 and 2024. No hour reaches the 35 °C survival limit.",
     "OASIS analysis · Meteostat hourly (Stull 2011); Vecellio et al. 2022; Sherwood & Huber 2010"),
]
CLIM.append(("Climate . A heatwave day", "1C_01_felt_heat_by_hour", "24 of 24 h",
             "at or above 41 °C felt outdoors on 6 May 2024, the hottest day of the recorded heatwave",
             "Felt heat = air temperature + humidity. The heatwave day's air peaked lower than the typical day's (38 vs 39 °C): humidity made the difference.",
             "OASIS analysis · Meteostat hourly, Meenambakkam: typical day 26 May 2023 (median May day 2016–2024), heatwave day 6 May 2024"))
for label, f, big, lab, cap, src in CLIM:
    s = add(new_slide()); board(s, label)
    fig(s, f, 0.6, 1.3, 8.3, 5.6)
    stat(s, 9.4, 1.3, 3.4, big, lab, h=1.25)
    caption(s, 9.4, 2.75, 3.4, cap)
    source(s, src)

# IMD rule (native chart from the events table)
ev = pd.read_csv(A / "tables" / "1A_06_imd_heatwave_events.csv")
dec = {"1980s": 0, "1990s": 0, "2000s": 0, "2010s": 0, "2020–24": 0}
for y in pd.to_datetime(ev["start"]).dt.year:
    dec["2020–24" if y >= 2020 else f"{y // 10 * 10}s"] += 1
s = add(new_slide()); board(s, "Climate . The official rule")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, list(dec), [("Events", list(dec.values()))], [RED],
      title=f"IMD heatwave events per decade, 1980–2024 ({len(ev)} events)")
stat(s, 9.4, 1.3, 3.4, "0", "IMD heatwave events in 2022–2024: the temperature-only rule missed the 2024 heatwave", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Yet on 6 May 2024 every hour was at or above 41 °C felt. The official definition doesn't see humid heat.")
source(s, "OASIS analysis · Meenambakkam daily Tmax, IMD coastal criteria (≥ 37 °C and +4.5 °C over normal; normal ASSUMED: 1991–2020 day-of-year mean)")

# Design file vs 2024
s = add(new_slide()); board(s, "Climate . The design weather file")
fig(s, "1B_03_daily_max_felt_heat", 0.6, 1.3, 8.3, 5.6)
stat(s, 9.4, 1.3, 3.4, "1946", "the year the design file's May comes from (TMYx header 'May=1946')", h=1.15)
stat(s, 9.4, 2.6, 3.4, "43.7 → 48.6 °C", "mean daily peak felt heat: design file vs May 2024", h=1.15)
caption(s, 9.4, 3.95, 3.4, "Daytime max is the same (36.8 vs 37.0 °C). Humidity 62.7 vs 71.4 %; danger on 22 vs 30 of 31 days.")
source(s, "OASIS analysis · TMYx chennai.epw (climate.onebuilding.org); Meteostat hourly May 2024")

s = add(new_slide()); board(s, "Climate . Nights")
fig(s, "1B_02_night_min", 0.6, 1.3, 8.3, 5.6)
stat(s, 9.4, 1.3, 3.4, "+1.3 °C", "warmer nights in May 2024 than in the design file (29.7 vs 28.4 °C, 20:00–06:00)", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Less relief for a flat that has to cool down at night.")
source(s, "OASIS analysis · TMYx chennai.epw; Meteostat hourly May 2024")

s = add(new_slide()); board(s, "Climate . The heatwave night")
fig(s, "1C_06_night_air", 0.6, 1.3, 8.3, 5.6)
stat(s, 9.4, 1.3, 3.4, "31.0 °C", "the lowest the air fell during the 20:00–06:00 power-cut window on the heatwave night", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Opening windows can't flush the flat below about 31 °C, and with the fan off nothing else cools the people.")
source(s, "OASIS analysis · Meteostat hourly, Meenambakkam, 6–7 May 2024 and 26–27 May 2023")

s = add(new_slide()); board(s, "Climate . Sea breeze")
fig(s, "1C_02_wind_direction_by_hour", 0.6, 1.3, 5.3, 5.6)
fig(s, "1C_02b_wind_rose_day", 6.35, 1.3, 2.55, 5.6)
stat(s, 9.4, 1.3, 3.4, "11:00", "median arrival of the sea breeze in May (310 days, 12 without)", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Wind from NE–S by day. At night it stays S–SW instead of turning to a land breeze. South-east and south openings catch it.")
source(s, "OASIS analysis · Meteostat hourly wind, Meenambakkam, May 2016–2024; sea-breeze sector 45–180° ASSUMED")

s = add(new_slide()); board(s, "Climate . Sun on the building")
fig(s, "1C_03_sun_path", 0.6, 1.3, 3.5, 5.6)
fig(s, "1C_04_sun_on_facades", 4.55, 1.3, 4.35, 5.6)
stat(s, 9.4, 1.3, 3.4, "6.7 kWh/m²", "sun on the roof on the heatwave day: twice any wall (east 3.3, west 3.1, north 2.3, south 1.5)", h=1.35)
caption(s, 9.4, 2.85, 3.4, "On 21 May the sun is 82.6° up at noon, slightly north of overhead. The top floor is the worst case.")
source(s, "OASIS analysis · pvlib 0.16.1 (NREL SPA, isotropic sky) with ERA5 sunlight, 6 May 2024; sun path at the stand-in site")

s = add(new_slide()); board(s, "Climate . Which weather?")
fig(s, "1C_05_city_minus_airport", 0.6, 1.3, 8.3, 5.6)
stat(s, 9.4, 1.3, 3.4, "−3.0 °C", "city centre against the airport at midday on the heatwave day", h=1.15)
stat(s, 9.4, 2.6, 3.4, "5×", "fewer danger hours in ERA5 than measured: the weather source changes the answer", h=1.15)
caption(s, 9.4, 3.95, 3.4, "Chennai's own spread of weather sources: airport, city centre, reanalysis. Which one a designer picks changes the verdict.")
source(s, "OASIS analysis · Meteostat hourly, Nungambakkam (WMO 43278, 3-hourly) and Meenambakkam (43279); ERA5 via Open-Meteo")

# Tamil Nadu treats heat as a disaster, just before the site. Replaces template slide 5 ("1st state in India ..."): Tamil Nadu
# was not the first (Odisha, Kerala, Rajasthan, Andhra Pradesh and others notified earlier; The News Minute, Oct 2024).
_n_out = sum(OUT_SAFE)
_x = J(A / "summary_1D.json")["exposure_index"]
s = add(new_slide()); board(s, "Evidence . Heat is now a disaster in Tamil Nadu")
text(s, 1.0, 0.95, 11.33, 0.6, "Tamil Nadu now treats a heatwave like a flood or a cyclone", size=SZ_STAT + 4, bold=True,
     align=PP_ALIGN.CENTER)
# timeline: three dated steps on one line
line = s.shapes.add_connector(1, Inches(1.4), Inches(2.25), Inches(11.93), Inches(2.25))
line.line.color.rgb = rgb(MUTED); line.line.width = Pt(1)
STEPS_TN = [("May 2024", "The heatwave", f"At the airport station, only {_n_out} of 168 hours in 1–7 May were below 41 °C felt heat outdoors.", RED),
            ("Oct 2024", "Declared a state disaster", "G.O.Ms. No. 419: relief from the State Disaster Response Fund, ₹4 lakh to the family of each heat death.", GOLD),
            ("Feb 2026", "Heat risk, ward by ward", "Urban cooling guidelines: the state's first ward-level heat risk index, Chennai included. Low-income wards come out at high risk.", GOLD)]
for i, (when, head, body, c) in enumerate(STEPS_TN):
    cx = 2.45 + i * 4.22
    d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - 0.12), Inches(2.13), Inches(0.24), Inches(0.24))
    d.fill.solid(); d.fill.fore_color.rgb = rgb(c); d.line.fill.background(); d.shadow.inherit = False
    text(s, cx - 1.9, 1.7, 3.8, 0.35, when, size=SZ_BOARD, bold=True, color=c, align=PP_ALIGN.CENTER)
    box(s, cx - 1.95, 2.6, 3.9, 1.5)
    text(s, cx - 1.75, 2.75, 3.5, 0.4, head, size=SZ_BODY + 1, bold=True)
    text(s, cx - 1.75, 3.2, 3.5, 0.85, body, size=SZ_CAP + 1, italic=True)
# what it means for the colony and the thesis
stat(s, 0.5, 4.55, 3.9, "₹4 lakh", "paid to the family after a heat death: the relief comes after the harm", h=1.25, color=GOLD)
stat(s, 4.72, 4.55, 3.9, f"{_x['mean']:.1f} of 10", f"heat exposure at the stand-in colony: \"{_x['tier']}\", all {_x['at_or_above_gate_5_5']} buildings at or over the 5.5 gate", h=1.25)
text(s, 9.14, 4.55, 3.7, 1.25, "The state now pays for heat deaths and maps heat by ward. This thesis asks what the flat itself can do before that.",
     size=SZ_BODY + 1, italic=True, anchor=MSO_ANCHOR.MIDDLE)
source(s, "Data · TN G.O.Ms. No. 419, Oct 2024 (Scroll, DT Next); TN Urban Cooling Guidelines, TNGCC + ICLEI South Asia, Feb 2026 · "
          "OASIS analysis · Meteostat, Meenambakkam; heat exposure index")

# Ward by ward: the state's heat risk index for Chennai's 200 wards, with the stand-in colony's ward (docs/deck/ward_map.py)
WM = J(ROOT / "docs/deck/ward_map.json")
s = add(new_slide()); board(s, "Evidence . Heat risk, ward by ward")
fig(s, "ward_heat_risk", 0.55, 1.0, 5.0, 6.0)
text(s, 6.0, 0.95, 6.9, 0.9, "The state's heat map puts the colony's ward at medium risk, but very high vulnerability",
     size=SZ_STAT + 2, bold=True)
_h = WM["hri_counts"]
stat(s, 6.0, 2.1, 3.3, f"{_h['very high']} of 200", "Chennai wards at very high heat risk, mostly dense north and central wards",
     h=1.25)
stat(s, 9.55, 2.1, 3.3, "30 %", "of Chennai's people live in those 50 wards, on 12 % of the city's area", h=1.25, color=GOLD)
_w = WM["site"]
rows = [["Ward 194 (stand-in colony)", "Class"],
        ["Hazard: land surface heat", _w["hazard_lst"]],
        ["Exposure: people and buildings", _w["exposure"]],
        ["Vulnerability: parks, trees, clinics, water", _w["vulnerability"]],
        ["Heat risk index", _w["heat_risk_index"]]]
table(s, rows, 6.0, 3.6, [4.6, 2.25], 1.7, size=SZ_BODY - 1, fills=[[None, None]] * 3 + [[None, RED], [None, None]])
text(s, 6.0, 5.5, 6.85, 0.9, f"Only {WM['vulnerability_counts']['very high']} wards rate very high vulnerability, and the colony's is one. "
     "The index reads the ground from a satellite; it cannot see the heat inside a top-floor flat.",
     size=SZ_BODY, italic=True)
source(s, "Data · TN Urban Cooling Guidelines, TNGCC + ICLEI South Asia, Feb 2026, Tables 8–11 · "
          "OASIS analysis · ward boundaries OpenStreetMap (194 of 200 wards)")

# ================= Evidence: site (1D) =================
add(divider("Evidence . Site", [("A colony of ", {}), H("G+3 blocks"), (", 3 m apart, on ", {}), H("hot, treeless ground"), (".", {})]))
g, o = S1D["gap_to_nearest_m"], S1D["orientation_long_axis_deg"]
sh, t, nd, cv, e = S1D["shadows_21_may"], S1D["surface_temperature"], S1D["ndvi"], S1D["ground_cover"], S1D["exposure_index"]
# site: the tool's SOLWEIG-GPU run on the 250 m circle when available (scripts/analysis/p1e_street_heat.py),
# else the outside-data site slides (p1d_site.py)
S1E_FILE = A / "summary_1E.json"
S1E = J(S1E_FILE) if S1E_FILE.exists() else None
if S1E:
    FS = ROOT / "outputs/analysis/figures_street"
    si = S1E["site"]
    src_sw = ("OASIS 2.0 run · street heat (/api/urban/solweig, oasis/solweig.py): SOLWEIG-GPU 2.0.1, 2 m cells; Open Buildings heights, "
              "Meta/WRI canopy, ESA WorldCover; average day of the recorded 1–7 May 2024 week, airport air")
    s = add(new_slide()); board(s, "Site . The colony in the model")
    for i, (f_, lab) in enumerate([("site_c", "Building heights and ground"), ("svf_c", "Sky seen from the street")]):
        x = 0.6 + i * 4.15
        box(s, x, 1.3, 3.95, 4.7, fill="FFFFFF", line=None, radius=0.03)
        pic(s, FS / f"{f_}.png", x + 0.05, 1.35, 3.85, 4.6)
        text(s, x, 6.1, 3.95, 0.3, lab, size=SZ_CAP, bold=True, align=PP_ALIGN.CENTER)
    stat(s, 9.4, 1.3, 3.4, f"{S1D['height_m']['median']} m · {g['median']} m", "median block height (G+3) and median gap to the nearest block", h=1.25)
    stat(s, 9.4, 2.7, 3.4, f"{round(si['paved_share_open'] * 100)} %", f"of the open ground paved; trees {si['tree_share'] * 100:.1f} % of the circle", h=1.25)
    caption(s, 9.4, 4.1, 3.4, f"Kannagi Nagar TNUHDB colony, south Chennai, {S1D['coast_km']:.1f} km from the coast. The case block is treated as a typical design, not at its real location.")
    source(s, src_sw + " · height and gap: OpenStreetMap outlines + Open Buildings (OASIS analysis)")

    # ground from the satellite, in the same look (scripts/analysis/p1e_ground_maps.py)
    GR_FILE = A / "summary_1E_ground.json"
    if GR_FILE.exists():
        GR = J(GR_FILE)
        gl, gn, gs = GR["lst"], GR["ndvi"], GR["ground_shares"]
        s = add(new_slide()); board(s, "Site . Hot, treeless ground")
        for i, (f_, lab) in enumerate([
                ("lst_c", f"Ground and roofs, {gl['local_time']} on 29 Apr 2024 · mean {gl['mean_c']:.0f} °C"),
                ("ndvi_c", f"Green cover · {round(gn['share_green'] * 100)} % of the circle green"),
                ("ground_c", f"Ground · {round(gs['paved'] * 100)} % paved, trees {gs['trees'] * 100:.1f} %")]):
            x = 0.6 + i * 4.15
            box(s, x, 1.3, 3.95, 4.7, fill="FFFFFF", line=None, radius=0.03)
            pic(s, FS / f"{f_}.png", x + 0.05, 1.35, 3.85, 4.6)
            text(s, x, 6.1, 3.95, 0.3, lab, size=SZ_CAP, bold=True, align=PP_ALIGN.CENTER)
        source(s, "Data · Landsat 8/9 C2 L2, 29 Apr 2024, 30 m (heat 100 m), smoothed to 2 m for reading · "
                  "ESA WorldCover 2021 · Meta/WRI canopy · OASIS analysis")

    s = add(new_slide()); board(s, "Site . Felt heat on the street")
    for i, (h_, lab) in enumerate([(9, "09:00"), (12, "12:00, the hottest hour"), (15, "15:00")]):
        x = 0.6 + i * 4.15
        box(s, x, 1.3, 3.95, 4.7, fill="FFFFFF", line=None, radius=0.03)
        pic(s, FS / f"utci_{h_:02d}_c.png", x + 0.05, 1.35, 3.85, 4.6)
        text(s, x, 6.1, 3.95, 0.3, f"{lab} · street mean {S1E['mean_utci_by_hour'][h_]:.1f} °C", size=SZ_CAP, bold=True, align=PP_ALIGN.CENTER)
    source(s, src_sw + " · UTCI 46 °C = extreme heat stress (Bröde et al. 2012)")

    s = add(new_slide()); board(s, "Site . Hours of extreme heat")
    box(s, 0.6, 1.3, 8.3, 5.6, fill="FFFFFF", line=None, radius=0.03)
    pic(s, FS / "extreme_hours.png", 0.65, 1.35, 8.2, 5.5)
    u12, eh, bs = S1E["utci_12"], S1E["extreme_hours"], si["extreme_hours_by_svf"]
    stat(s, 9.4, 1.3, 3.4, f"{eh['median']:.0f} h", f"a day of extreme felt heat (UTCI ≥ 46 °C) on the median street cell; up to {eh['max']:.0f} h in the open", h=1.35)
    stat(s, 9.4, 2.8, 3.4, f"{round(u12['share_extreme'] * 100)} %", "of the street in extreme heat at noon: with the sun overhead, the blocks cast almost no shade", h=1.35)
    caption(s, 9.4, 4.3, 3.4, f"Narrow gaps between blocks get {bs['narrow (lowest third)']:.1f} h, wider streets {bs['middle third']:.1f} h. "
                              f"Street wind {S1E['wind_15']['mean']:.1f} m/s against {S1E['wind_15']['station']:.1f} m/s at the airport; at 21:00 still {S1E['utci_21']['mean']:.0f} °C felt.")
    source(s, src_sw)
else:
    s = add(new_slide()); board(s, "Site . Stand-in colony")
    fig(s, "1D_01_site_map", 0.6, 1.3, 8.3, 5.6)
    stat(s, 9.4, 1.3, 3.4, f"{S1D['height_m']['median']} m", "median building height: G+3 tenement blocks", h=1.15)
    stat(s, 9.4, 2.6, 3.4, f"{S1D['coast_km']:.1f} km", "to the coast, within sea-breeze reach", h=1.15)
    caption(s, 9.4, 3.95, 3.4, "Kannagi Nagar TNUHDB colony, south Chennai (12.9329 N, 80.2414 E). The case block is treated as a typical design here, not at its real location.")
    source(s, "OASIS analysis · OpenStreetMap (ODbL) via osmnx 2.2.0; heights Google Open Buildings 2.5D (2023)")

    s = add(new_slide()); board(s, "Site . Spacing and orientation")
    fig(s, "1D_02_orientation", 0.6, 1.3, 3.8, 5.6)
    fig(s, "1D_02b_spacing", 4.85, 1.3, 4.05, 5.6)
    stat(s, 9.4, 1.3, 3.4, f"{g['median']} m", f"median gap to the nearest block (middle half {g['p25']}–{g['p75']} m)", h=1.15)
    stat(s, 9.4, 2.6, 3.4, f"{round(o['share_within_20_of_NS'] * 100)} %", "of long axes run north–south: long walls face east and west sun", h=1.15)
    source(s, "OASIS analysis · OpenStreetMap outlines in the 250 m circle")

    s = add(new_slide()); board(s, "Site . Shade")
    fig(s, "1D_03_shadows_21_may", 0.6, 1.3, 8.3, 5.6)
    stat(s, 9.4, 1.3, 3.4, f"{round(sh['12:00']['open_ground_in_shade'] * 100)} %", "of open ground in shade at noon on 21 May", h=1.15)
    caption(s, 9.4, 2.65, 3.4, f"{round(sh['09:00']['open_ground_in_shade'] * 100)} % at 09:00, {round(sh['17:00']['open_ground_in_shade'] * 100)} % at 17:00. Trees left out.")
    source(s, "OASIS analysis · OSM outlines + Open Buildings heights; sun from pvlib; convex-hull shadows")

    s = add(new_slide()); board(s, "Site . Ground")
    fig(s, "1D_04_surface_temperature", 0.6, 1.3, 4.15, 5.6)
    fig(s, "1D_05_ndvi", 5.2, 1.3, 3.7, 5.6)
    stat(s, 9.4, 1.3, 3.4, f"{t['mean_c']} °C", f"ground and roofs at {t['local_time']} on {t['date']}", h=1.15)
    stat(s, 9.4, 2.6, 3.4, f"{round(cv['built'] * 100)} %", f"built or paved; trees under 1 %, mean NDVI {nd['mean_ndvi']}", h=1.15)
    source(s, f"OASIS analysis · Landsat 8/9 C2 L2 ({t['scene']}) via Planetary Computer; ESA WorldCover 2021 v200")

s = add(new_slide()); board(s, "Site . Heat exposure")
drv = list(reversed(e["drivers"]))
ch = chart(s, XL_CHART_TYPE.BAR_STACKED, 0.6, 1.3, 8.3, 5.6, [d["label"] for d in drv],
           [("Points", [d["points"] for d in drv]), ("Room left", [round(d["max_points"] - d["points"], 2) for d in drv])],
           [RED, GRID], legend=True, labels=False, gap=50, overlap=100, title="What drives the score: points out of each factor's maximum")
stat(s, 9.4, 1.3, 3.4, f"{e['mean']:.1f} of 10", f"heat exposure index ({e['tier']}); all {e['at_or_above_gate_5_5']} buildings at or above the 5.5 gate", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Physical exposure only, no social factors. Not validated against measurement.")
source(s, "OASIS 2.0 · heat exposure index (oasis/exposure.py) on the OASIS/HVRA 1.0 scale, computed for the 250 m circle")

# ================= Evidence: policy (Part 2) =================
add(divider("Evidence . Policy", [("PMAY treats climate as an ", {}), H("aspiration"), (", not a ", {}), H("design criterion"), (".", {})]))
s = add(new_slide()); board(s, "Policy . Timeline")
fig(s, "2A_01_timeline", 0.6, 1.3, 12.1, 5.6)
source(s, "OASIS analysis · per-event sources in tables/2A_timeline.csv (PIB, pmay-urban.gov.in, BIS, TN Government); ENS 2024 month and NBC withdrawal UNVERIFIED")

s = add(new_slide()); board(s, "Policy . The words that never appear")
rows = [["Term", "PMAY-U 2016", "Operational", "PMAY-U 2.0", "AHP SOP", "LHP booklet"],
        ["Climate", "2", "2", "6", "0", "8"], ["Thermal / comfort", "0", "0", "4 / 4", "0", "3 / 4"],
        ["Heat, ventilation, shading, insulation", "0", "0", "0", "0", "1 / 1 / 1 / 2"],
        ["Eco-Niwas Samhita, U-value, RETV", "0", "0", "0", "0", "0"], ["NBC", "11", "15", "16", "3", "3"]]
tbl = s.shapes.add_table(len(rows), 6, Inches(0.6), Inches(1.4), Inches(8.3), Inches(3.6)).table
for c, wdt in enumerate([2.75, 1.1, 1.3, 1.1, 0.95, 1.1]):
    tbl.columns[c].width = Inches(wdt)
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = rgb(GREEN if r == 0 else (PANEL if r % 2 else BG))
        cell.text = val
        para = cell.text_frame.paragraphs[0]
        for run in para.runs:
            run.font.name = FONT; run.font.size = Pt(SZ_BODY); run.font.bold = r == 0
            run.font.color.rgb = rgb(RED if (r == 4 and c > 0) else CREAM)
stat(s, 9.4, 1.4, 3.4, "0", "mentions of Eco-Niwas Samhita, a U-value or RETV in any PMAY document", h=1.25)
caption(s, 9.4, 2.85, 3.4, "Every page of five documents searched. The only binding code, NBC, is used for house size and safety, not heat.")
source(s, "OASIS analysis · pypdf full-text search of PMAY-U 2016, operational and 2.0 (2024) guidelines, AHP SOP, Chennai LHP booklet")

s = add(new_slide()); board(s, "Policy . Advice only")
Q = [("Para 4.13", "\"States/UTs are advised to create awareness … materials which enhance thermal comfort\"", "Advisory"),
     ("Para 5.2.7", "AHP projects \"should promote use of resource efficient, climate responsive\" materials", "Advisory"),
     ("Para 6.4 (iv)", "Sub-mission to work on \"thermally comfortable, climate smart buildings\"", "Research task"),
     ("Para 6.9", "Extra grant for innovative or demonstration projects", "Optional"),
     ("Annex 5D, item 29", "\"Whether any Thermal Comfort / Passive design adopted\"", "Yes / no box"),
     ("Para 5.1.3", "Houses conform to NBC \"building safety and design standards\"", "Mandatory: safety")]
for i, (para, quote, kind) in enumerate(Q):
    x, y = 0.6 + (i % 2) * 6.15, 1.3 + (i // 2) * 1.85
    box(s, x, y, 5.95, 1.65)
    text(s, x + 0.2, y + 0.15, 3.5, 0.3, para, size=SZ_BOARD, bold=True)
    text(s, x + 3.6, y + 0.15, 2.15, 0.3, kind, size=SZ_CAP, bold=True, color=GOLD if kind.startswith("Mand") else RED, align=PP_ALIGN.RIGHT)
    text(s, x + 0.2, y + 0.6, 5.55, 0.95, quote, size=SZ_BODY, italic=True)
source(s, "OASIS analysis · PMAY-U 2.0 operational guidelines (2024), paras 4.13, 5.2.7, 6.4(iv), 6.9, 5.1.3, Annexure-5D item 29")

# ================= One typology (3A) =================
add(divider("1 . One typology", [("One ", {}), H("TNUHDB G+3 block"), (", six flats a floor, built about 2017, tested in ", {}), H("Chennai's climate"), (".", {})]))
s = add(new_slide()); board(s, "Typology . The block")
fig(s, "3A_02_block_plan", 0.6, 1.3, 12.1, 3.3)
for i, (big, lab) in enumerate([("G+3", "4 storeys, 24 flats, walk-up, no corridor, no lift"), ("29.7 × 7.2 m", "block length × depth"),
                                ("~2017", "built by TNSCB, flats allotted in 2018"), ("21.2 m²", "of rooms a flat (plate plinth area 28 m²)")]):
    stat(s, 0.6 + i * 3.1, 5.0, 2.9, big, lab, h=1.2)
source(s, "OASIS analysis · case block Rhino model (OASIS:: layers) from the TNUHDB plate and photos; build year: Daily Thanthi 5 May 2017, TrichyXpress 16 Feb 2021")

s = add(new_slide()); board(s, "Typology . The flat")
fig(s, "3A_01_unit_plan", 0.6, 1.3, 5.2, 5.6)
stat(s, 6.2, 1.3, 3.15, "0.75 m", "the bedroom's only outside opening: a door to the rear balcony", h=1.2)
stat(s, 9.55, 1.3, 3.15, "None", "sunshades drawn: the verandah slab shades the front, the recessed balcony the rear", h=1.2)
rooms = [["Room", "Model", "Area", "Plate label"]] + [[r["room"], f"{r['width_m']:.2f} × {r['depth_m']:.2f} m", f"{r['area_m2']:.1f} m²",
         {"bedroom": "3.25 × 2.1", "living": "2.1 × 2.1", "store": "3.25 × 1.25", "kitchen": "2.1 × 1.2", "toilet": "2.5 × 1"}[r["room"]]] for r in UNIT["rooms"]]
tbl = s.shapes.add_table(len(rooms), 4, Inches(6.2), Inches(2.75), Inches(6.5), Inches(2.6)).table
for c, wdt in enumerate([1.4, 2.0, 1.2, 1.9]):
    tbl.columns[c].width = Inches(wdt)
for r, row in enumerate(rooms):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid(); cell.fill.fore_color.rgb = rgb(GREEN if r == 0 else (PANEL if r % 2 else BG))
        cell.text = val
        for run in cell.text_frame.paragraphs[0].runs:
            run.font.name = FONT; run.font.size = Pt(SZ_CAP + 1); run.font.bold = r == 0; run.font.color.rgb = rgb(CREAM)
caption(s, 6.2, 5.6, 6.5, "Heights, walls (230 / 115 mm brick), opening heights and north are ASSUMED until confirmed. Materials (3B) are the next gap.")
source(s, "OASIS analysis · case block Rhino model; room rectangles are inner faces, scaled off the plate")

# ================= Ground truth =================
add(divider("2 . Ground truth", [("Validate the ", {}), H("space"), (" before adding ", {}), H("people"), (".", {})]))
cal = D3["calibration"]
s = add(new_slide()); board(s, "Ground truth . Measured homes")
prof = R3["dhaka_profile"]
cd = CategoryChartData(); cd.categories = [f"{h:02d}" for h in range(24)]
cd.add_series("Measured indoors", prof["t_meas"]); cd.add_series("OASIS indoors", prof["t_sim"]); cd.add_series("Outdoors", prof["t_out"])
box(s, 0.6, 1.3, 8.3, 5.6, fill=PANEL, line=None, radius=0.03)
text(s, 0.85, 1.45, 7.8, 0.3, "Average day in 12 Dhaka homes (hot-humid), indoor air °C", size=SZ_CAP, bold=True)
gf = s.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(0.75), Inches(1.8), Inches(8.0), Inches(5.0), cd)
style_chart(gf.chart, legend=True)
for i, c in enumerate([GOLD, RED, MUTED]):
    ln = gf.chart.plots[0].series[i]; ln.format.line.color.rgb = rgb(c); ln.format.line.width = Pt(2.25); ln.smooth = False
    ln.marker.style = None
    from pptx.enum.chart import XL_MARKER_STYLE
    ln.marker.style = XL_MARKER_STYLE.NONE
gf.chart.value_axis.minimum_scale = 26
stat(s, 9.4, 1.3, 3.4, f"{cal['check_rmse_c']:.1f} °C", f"hourly error on the check period, {cal['homes']} measured homes (bias +{cal['check_bias_c']} °C)", h=1.25)
caption(s, 9.4, 2.75, 3.4, "On most days the measured homes peak later than the model (median 17:00 vs 14:00): an open limitation; the lag test ruled out roof and mass.")
source(s, "OASIS 2.0 run · calibration round 4 (AirflowNetwork) against Tasgaonkar et al. 2022 loggers, Dhaka")

bt = CROSS["bestest"]; rm = CROSS["room"]["cases"]["baseline"]; body = CROSS["body"]["week"]; dl = CROSS["daylight"]
s = add(new_slide()); board(s, "Ground truth . Other tools")
CHECKS = [(f"{bt['inside_spec']} / {bt['n']}", "ASHRAE 140 BESTEST free-running results inside the reference range (600FF, 900FF, 650FF, 950FF)", "DONE"),
          (f"{rm['rmse_c']:.1f} °C", "gap to an independent simple model (ISO 13790 5R1C); same ranking of fixes", "DONE"),
          (f"{body['rmse_c']:.1f} °C", "JOS-3 body core vs ISO 7933 PHS over the heatwave week; same verdict every hour", "DONE"),
          (f"{dl['mean_abs_diff_pct_df_over_0_5']:.1f} %", "Radiance daylight factor vs exact sky integration", "DONE"),
          ("DesignBuilder", "same flat, same week, overlay hour by hour (30-day trial)", "NEXT"),
          ("Chennai loggers", "top, middle and ground floor through a heatwave week; protocol ready", "NEXT")]
for i, (big, lab, st) in enumerate(CHECKS):
    x, y = 0.6 + (i % 3) * 4.15, 1.4 + (i // 3) * 2.6
    box(s, x, y, 3.95, 2.35)
    text(s, x + 0.2, y + 0.15, 1.5, 0.3, st, size=SZ_CAP, bold=True, color=GOLD if st == "DONE" else RED)
    text(s, x + 0.2, y + 0.5, 3.55, 0.6, big, size=SZ_STAT, bold=True, color=RED)
    text(s, x + 0.2, y + 1.15, 3.55, 1.1, lab, size=SZ_CAP, italic=True)
source(s, "OASIS 2.0 run · scripts/checks/run_crosscheck.py (outputs/crosscheck/crosscheck.json); ASHRAE 140-2020 Annex B8; ISO 13790; ISO 7933:2023 via pythermalcomfort")

# ================= With and without passive fixes =================
add(divider("3 . With and without", [("Test the home in a ", {}), H("recorded heatwave"), (" with a ", {}), H("power cut"), (", then rank the fixes.", {})]))
add(TPL[16]); add(TPL[17])                     # MVP pipeline, training

# The surrogate's importance chart is on the template's Envelope observation slide (kept below)

HW = pd.read_csv(ROOT / "outputs/heatwave/hourly.csv")
s = add(new_slide()); board(s, "Results . The design week vs the heatwave")
for i, (w, wl) in enumerate([("typical year (TMYx 10-16 May)", "Design weather file week"), ("recorded (2024-05-01 to 2024-05-07)", "Recorded heatwave 2024")]):
    for j, (dsg, dl_) in enumerate([("top floor", "top floor"), ("middle floor", "middle floor")]):
        hh_ = HW[(HW["weather"] == w) & (HW["design"] == dsg)]
        safe = (~hh_["danger"].astype(bool)).tolist()
        x, y = 0.6 + j * 4.3, 1.6 + i * 2.75
        heatmap(s, safe, x, y, 0.125, gap=0.02, title=f"{wl}, {dl_}: {sum(safe)} safe h")
key(s, 0.6, 6.3)
stat(s, 9.4, 1.3, 3.4, "163 → 59 h", "safe hours, top-floor flat: design weather week against the recorded heatwave", h=1.25)
stat(s, 9.4, 2.75, 3.4, "166 → 95 h", "the same for a middle-floor flat (no roof over it)", h=1.25)
caption(s, 9.4, 4.2, 3.4, "A flat that passes on the design file fails in a real week. The roof is the difference between floors. Model error band, top floor 2024: 28–83 h.")
source(s, "OASIS 2.0 run · scripts/simulate/run_heatwave.py: TMYx 10–16 May vs recorded 1–7 May 2024 (Meenambakkam + ERA5 sun), cut 20:00–21:00, one square = one hour")

# Fixes ranking, with a legend (German)
eb = [r for r in ROB["error_band_2024"] if r["design"] != "baseline"]
NAMES = {"roof_solar_absorptance=0.2": "White roof coating", "roof=rcc_150_insul_50": "Roof + 50 mm insulation",
         "roof_solar_absorptance=0.4": "Light grey roof", "wall=aac_200": "200 mm AAC walls", "shading_depth_m=0.6": "0.6 m sunshades",
         "wall=brick_115": "115 mm brick walls", "night_vent=False": "Windows shut at night"}
eb = list(reversed(eb))
s = add(new_slide()); board(s, "Results . Fixes, one at a time")
ch = chart(s, XL_CHART_TYPE.BAR_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [NAMES[r["design"]] for r in eb],
           [("Gains", [max(r["gain"], 0) or None for r in eb]), ("Losses", [min(r["gain"], 0) or None for r in eb])],
           [GOLD, RED], legend=False, gap=45, overlap=100, fmt='+0;-0;0',
           title="Safe hours gained against the as-built flat (59 h), recorded 2024 week")
from pptx.enum.chart import XL_TICK_LABEL_POSITION
ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
text(s, 9.4, 3.85, 3.4, 0.3, [[("■ ", {"color": GOLD, "italic": False}), ("gains safe hours   ", {}), ("■ ", {"color": RED, "italic": False}),
                                 ("loses safe hours", {})]], size=SZ_CAP, italic=True)
stat(s, 9.4, 1.3, 3.4, "+39 h", "white reflective roof paint: the best single fix", h=1.15)
stat(s, 9.4, 2.6, 3.4, "−49 h", "shutting windows at night: the worst habit", h=1.15)
caption(s, 9.4, 3.95, 3.4, "Same order with the model's error band applied (warmer or cooler by 0.6 °C).")
source(s, "OASIS 2.0 run · scripts/checks/check_robustness.py, top-floor flat, windows open day and night, cut 20:00–21:00")

pk = R3["packages"]
s = add(new_slide()); board(s, "Results . Packages")
cats = ["As built", "White coating", "Slab + 50 mm insulation", "White + insulation", "White + 200 mm AAC", "White + AAC + 0.6 m shade"]
vals = [pk["baseline"], pk["singles"][0]["safe_hours"], pk["singles"][1]["safe_hours"], pk["naive"]["safe_hours"],
        pk["greedy"][0]["safe_hours"], pk["greedy"][1]["safe_hours"]]
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, cats, [("Safe hours of 168", vals)], [GOLD],
      point_colors=[MUTED, GOLD, GOLD, GOLD, RED, RED], title="Safe hours in the recorded week (of 168): single fixes and packages")
stat(s, 9.4, 1.3, 3.4, f"{pk['greedy'][0]['safe_hours']} h", "white coating + AAC walls: the best package (+45 h), about ₹1,000 a flat", h=1.25)
caption(s, 9.4, 2.75, 3.4, "Two good fixes don't add up: white + insulation gives 96 h, less than white + AAC. Insulation costs about ₹51,000 for 1 more hour.")
source(s, "OASIS 2.0 run · greedy package search; costs TN PWD SoR 2024–25 (roof items), wall rates estimated")

wk = ROB["weeks"]
s = add(new_slide()); board(s, "Results . Ten heatwaves")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [str(w["year"]) for w in wk],
      [("As built", [w["baseline_safe_hours"] for w in wk]), ("With white roof", [w["baseline_safe_hours"] + w["best_gain_h"] for w in wk])],
      [RED, GOLD], legend=True, gap=40, overlap=-10, title="Safe hours in the hottest week of each year, top-floor flat (of 168)")
stat(s, 9.4, 1.3, 3.4, "10 of 10", "years where the white roof is still the best fix (rank match with 2024: 0.95–1.0)", h=1.25)
caption(s, 9.4, 2.75, 3.4, "The ranking holds in every hottest week from 2016 to 2025, so a fix chosen for 2024 is not a fluke of one week.")
source(s, "OASIS 2.0 run · scripts/checks/check_robustness.py, hottest week of each year 2016–2025 (Meenambakkam)")
add(TPL[20])                                   # envelope observation

# ================= Power cuts =================
add(divider("3 . Power cuts", [("When the power goes, the ", {}), H("fan stops"), (" and the flat has only its ", {}), H("design"), (" left.", {})]))
s = add(new_slide()); board(s, "Power cuts . How often")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [f"{h:02d}" for h in range(24)],
      [("Cuts starting", OUTAGE["starts_by_hour"])], [RED], labels=False, gap=30,
      title=f"Power cuts by the hour they start, Chennai, hot seasons 2015–2018 ({OUTAGE['interruptions']:,} cuts, {OUTAGE['monitors']} monitors)")
stat(s, 9.4, 1.3, 3.4, f"{OUTAGE['interruptions_per_week']:.1f} a week", f"power cuts at a Chennai home in the hot season; {round(OUTAGE['share_of_days_with_cut'] * 100)} % of days have one", h=1.25)
stat(s, 9.4, 2.75, 3.4, f"{OUTAGE['duration_min_median']:.0f} min", f"median cut; 1 in 10 lasts over {OUTAGE['duration_min_p90']:.0f} min. Evening cuts on {round(OUTAGE['share_of_days_with_evening_cut'] * 100)} % of days", h=1.25)
caption(s, 9.4, 4.2, 3.4, "The tool's standard test is one cut a night, 20:00–21:00, when the evening peak comes and the fan is most needed. Longer cuts are tested next.")
source(s, "OASIS analysis · Prayas ESMI minute-wise voltage data (Harvard Dataverse doi:10.7910/DVN/CLLZZM), no supply < 130 V, cuts ≥ 2 min; Apr–Jun 2015–2018")

s = add(new_slide()); board(s, "Power cuts . Five cases, one flat")
for i, (ck, cl) in enumerate(CUTS):
    safe = scen_safe("airport (measured)", "top floor", ck)
    x, y = 0.6 + (i % 3) * 4.2, 1.65 + (i // 3) * 2.75
    heatmap(s, safe, x, y, 0.125, gap=0.022, title=f"{cl}: {sum(safe)} safe h")
key(s, 9.0, 4.75, 3.8)
caption(s, 9.0, 5.1, 3.8, "Top-floor flat, recorded heatwave, airport air. A cut through the night (20–06 h) costs more than half the safe hours; with no power at all, none are left.")
source(s, "OASIS 2.0 run · scripts/simulate/run_scenarios.py (outputs/scenarios/), fan off and no fan credit during the cut; one square = one hour")

s = add(new_slide()); board(s, "Power cuts . Which air?")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [cl for _, cl in CUTS],
      [(al, [int(scen_row(aw, "top floor", ck)["safe_hours"]) for ck, _ in CUTS]) for aw, al in AIRS],
      [GOLD, CREAM, MUTED, RED], legend=True, gap=50, overlap=-5, title="Safe hours, top-floor flat, by power-cut case and outdoor air (of 168)")
stat(s, 9.4, 1.3, 3.4, "59 → 34 h", "cut 20–21 h: airport air against a street beside AC units (+1 °C at night)", h=1.25)
stat(s, 9.4, 2.75, 3.4, "86 h", "with city-centre air (cooler midday, measured at Nungambakkam)", h=1.25)
caption(s, 9.4, 4.2, 3.4, "Which outdoor air is used moves the answer as much as the cut does. Middle floor, cut 20–21 h: 95 h (airport), 112 (city), 72 (street with AC).")
source(s, "OASIS 2.0 run · run_scenarios.py after check_city_weather.py; street AC +1 °C at night from the literature (ASSUMED profile)")

s = add(new_slide()); board(s, "Power cuts . Heat dose")
dose = [scen_row("airport (measured)", "top floor", ck) for ck, _ in CUTS]
el = [int(r_["hours_to_elderly_limit"]) if pd.notna(r_["hours_to_elderly_limit"]) else None for r_ in dose]
yg = [int(r_["hours_to_young_limit"]) if pd.notna(r_["hours_to_young_limit"]) else None for r_ in dose]
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [cl for _, cl in CUTS], [("Elderly limit", el), ("Young-adult limit", yg)],
      [RED, GOLD], legend=True, gap=60, overlap=-5, title="Hours into the heatwave week before the heat dose passes each limit, top-floor flat")
stat(s, 9.4, 1.3, 3.4, f"{el[1]} h", "into the week, an older person's heat dose passes its limit (cut 20–21 h): early on day 3", h=1.25)
stat(s, 9.4, 2.75, 3.4, f"{el[-1]} h", "with no power all week: before the end of day 2", h=1.0)
caption(s, 9.4, 3.95, 3.4, "Heat dose = degrees of felt heat above 27 °C, added up hour by hour. Limits 850 °C·h (older people) and 1,174 °C·h (young adults), after Chen et al. 2024.")
source(s, "OASIS 2.0 run · oasis/metrics.py heat dose (CAUTION_C 27, DOSE_LIMIT_ELDERLY_CH 850, DOSE_LIMIT_YOUNG_CH 1174), outputs/scenarios/")
add(TPL[18]); add(TPL[19]); add(TPL[21])       # template observations: dose, outage length, outdoor air

# ================= The flat, room by room =================
if UR:
    add(divider("3 . The flat, room by room", [("The whole flat as the tool sees it: ", {}), H("five rooms"), (", ", {}),
                                               H("air flowing between them"), (", every power-cut case.", {})]))
    base = UR["hw_cut"]
    ORDER_U = ["typical_cut", "hw_nocut", "hw_cut", "hw_peak", "hw_late", "hw_night", "hw_allweek"]
    SHORT = {"typical_cut": "Design week", "hw_nocut": "No cut", "hw_cut": "Cut 20–21 h", "hw_peak": "Cut 14–15 h",
             "hw_late": "Cut 21–24 h", "hw_night": "Cut 20–06 h", "hw_allweek": "No power"}
    s = add(new_slide()); board(s, "Flat . Every power-cut case")
    ks = [k for k in ORDER_U if k in UR]
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [SHORT[k] for k in ks],
          [("Safe hours", [UR[k]["summary"]["safe_hours"] for k in ks])], [GOLD],
          point_colors=[MUTED] + [RED if k in ("hw_night", "hw_allweek") else GOLD for k in ks[1:]],
          title="Household safe hours, top-floor middle flat, room by room (of 168)")
    stat(s, 9.4, 1.3, 3.4, f"{base['summary']['safe_hours']} h", "safe for the household: recorded heatwave, cut 20:00–21:00 (living room by day, worst bedroom at night)", h=1.35)
    if "hw_cut_mid" in UR and "hw_cut_end" in UR:
        stat(s, 9.4, 2.85, 3.4, f"{UR['hw_cut_mid']['summary']['safe_hours']} h · {UR['hw_cut_end']['summary']['safe_hours']} h",
             "same week and cut: the same flat on the first floor · the end flat on the top floor", h=1.25)
    caption(s, 9.4, 4.3, 3.4, "Grey: the design weather week. Red: long cuts. The whole flat scores higher than the single-room test case (59 h) because the rooms shade and ventilate each other.")
    source(s, "OASIS 2.0 run · web tool room-by-room assessment (oasis/unit.py assess_plan, AirflowNetwork), scripts/analysis/p3x_unit_runs.py; no neighbour shading")

    s = add(new_slide()); board(s, "Flat . Room by room")
    rnames = list(base["room_safe_hours"])
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [r_.capitalize() for r_ in rnames],
          [(UR[k]["label"].replace("Heatwave, ", ""), [UR[k]["room_safe_hours"].get(r_, 0) for r_ in rnames])
           for k in ("hw_nocut", "hw_cut", "hw_night") if k in UR],
          [GOLD, RED, MUTED], legend=True, gap=50, overlap=-5, title="Safe hours in each room, recorded heatwave, top-floor flat (of 168)")
    best_r = max(base["room_safe_hours"], key=base["room_safe_hours"].get)
    stat(s, 9.4, 1.3, 3.4, f"{base['room_safe_hours'][best_r]} h", f"{best_r}: the safest room (cut 20–21 h)", h=1.15)
    caption(s, 9.4, 2.6, 3.4, "Rooms with a ceiling fan (bedroom, living) get the fan's cooling credit; store, kitchen and toilet have none, so they are almost never safe.")
    source(s, "OASIS 2.0 run · room heat index from each room's air, humidity and radiant temperature; fan credit ASHRAE 55 (oasis/metrics.py)")

    s = add(new_slide()); board(s, "Flat . Felt heat in the plan")
    for i, (f_, lab) in enumerate([("felt_01may_13h", "1 May, 13:00, fans on"), ("felt_01may_20h", "1 May, 20:00, power cut, fans off"),
                                   ("felt_02may_02h", "2 May, 02:00, fans on")]):
        x = 0.6 + i * 4.15
        box(s, x, 1.3, 3.95, 5.25, fill="FFFFFF", line=None, radius=0.03)
        pic(s, ROOT / f"outputs/plan_fields/U3/{f_}.png", x + 0.05, 1.35, 3.85, 5.15)
        text(s, x, 6.62, 3.95, 0.3, lab, size=SZ_CAP, bold=True, align=PP_ALIGN.CENTER)
    src_pf = PF["01may_20h"]["rooms"]
    source(s, f"OASIS 2.0 run · plan field maps (oasis/plan_fields.py): radiant temperature from EnergyPlus surfaces + sun, 2D lattice-Boltzmann air speed; screening, not 3D CFD · "
              f"20:00 bedroom {src_pf['bedroom']['felt_mean']:.0f} °C felt")

    s = add(new_slide()); board(s, "Flat . Radiant heat and air")
    for i, (f_, lab) in enumerate([("mrt_01may_13h", "Radiant temperature, 13:00"), ("speed_01may_13h", "Air speed, 13:00"),
                                   ("speed_01may_20h", "Air speed, 20:00, fans off")]):
        x = 0.6 + i * 4.15
        box(s, x, 1.3, 3.95, 5.25, fill="FFFFFF", line=None, radius=0.03)
        pic(s, ROOT / f"outputs/plan_fields/U3/{f_}.png", x + 0.05, 1.35, 3.85, 5.15)
        text(s, x, 6.62, 3.95, 0.3, lab, size=SZ_CAP, bold=True, align=PP_ALIGN.CENTER)
    source(s, "OASIS 2.0 run · plan field maps, top-floor middle flat, recorded heatwave: sun patches through windows raise radiant heat; the fan sets the air speed in the middle of the room")

    s = add(new_slide()); board(s, "Flat . Fixes on the whole flat")
    chs = [c_ for c_ in base["changes"] if c_.get("safe_hours_gained") is not None]
    chs = sorted(chs, key=lambda c_: c_["safe_hours_gained"])
    chs = chs[:3] + chs[-7:] if len(chs) > 10 else chs
    ch = chart(s, XL_CHART_TYPE.BAR_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [f"{c_['title']}: {c_['label']}" for c_ in chs],
               [("Gains", [max(c_["safe_hours_gained"], 0) or None for c_ in chs]), ("Losses", [min(c_["safe_hours_gained"], 0) or None for c_ in chs])],
               [GOLD, RED], gap=45, overlap=100, fmt='+0;-0;0', title=f"Safe hours gained on the whole flat ({base['summary']['safe_hours']} h as built), heatwave + cut 20–21 h")
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    top = max(chs, key=lambda c_: c_["safe_hours_gained"])
    stat(s, 9.4, 1.3, 3.4, f"+{top['safe_hours_gained']} h", f"{top['title'].lower()}: {top['label']}, the best single fix for the flat", h=1.25)
    if base["packages"]:
        pk0 = max(base["packages"], key=lambda p_: p_["safe_hours_gained"])
        stat(s, 9.4, 2.75, 3.4, f"+{pk0['safe_hours_gained']} h", f"best package: {pk0['label']}", h=1.4)
    text(s, 9.4, 4.4, 3.4, 0.3, [[("■ ", {"color": GOLD, "italic": False}), ("gains safe hours   ", {}), ("■ ", {"color": RED, "italic": False}),
                                  ("loses safe hours", {})]], size=SZ_CAP, italic=True)
    source(s, "OASIS 2.0 run · every single change of the web tool on the multi-room model, then the greedy package search (oasis/assess.py)")

    cost = [["Change", "Safe hours", "Gain", "Cost (₹, this flat)"]] + [
        [f"{c_['title']}: {c_['label']}", c_["safe_hours"], f"{c_['safe_hours_gained']:+d}",
         f"{c_['cost_inr']:+,.0f}" if c_.get("cost_inr") is not None else "—"] for c_ in base["changes"]]
    cost += [[f"Package: {p_['label']}", p_["safe_hours"], f"{p_['safe_hours_gained']:+d}",
              f"{p_['cost_inr']:+,.0f}" if p_.get("cost_inr") is not None else "—"] for p_ in base["packages"]]
    s = add(new_slide()); board(s, "Flat . What each fix costs")
    table(s, cost, 0.6, 1.4, [4.6, 1.2, 1.0, 1.7], 0.42 * len(cost), size=SZ_CAP + 1)
    stat(s, 9.4, 1.3, 3.4, "₹6,300", "white roof coating on this flat's share of the roof: +12 h", h=1.15)
    stat(s, 9.4, 2.6, 3.4, "₹36,300", "roof insulation for the same +12 h: six times the price", h=1.15)
    caption(s, 9.4, 3.95, 3.4, "AAC walls cost less than brick (negative cost), so white roof + AAC is about free. Costs are rough: roof items TN PWD SoR 2024–25, wall rates estimated.")
    source(s, "OASIS 2.0 run · oasis/costs.py on this flat's own roof, wall and window areas (costs.plan_quantities)")

    ag, chk = base["agents"], base["check"]
    s = add(new_slide()); board(s, "Flat . People (preview)")
    rows = [["Person", "Age", "Role", "Body model"]] + [[g["name"], g["age"], g["role"], "JOS-3" if g["modelled"] else "room felt heat only"] for g in ag]
    table(s, rows, 0.6, 1.4, [2.9, 0.9, 1.6, 2.9], 0.45 * len(rows), size=SZ_BODY)
    caption(s, 0.6, 1.6 + 0.45 * len(rows), 8.3, "JOS-3 is an adult model; there is no validated child heat model, so the child is shown by the felt heat of the room they are in.")
    stat(s, 9.4, 1.3, 3.4, f"{chk['hours_agree']} of 168 h", "the body model and the felt-heat measure agree (core 38 °C vs 41 °C felt)", h=1.25)
    stat(s, 9.4, 2.75, 3.4, f"{chk['hi_danger_but_bodies_ok']} h", "felt heat says danger but the modelled bodies stay under 38 °C core: the 41 °C line is cautious", h=1.35)
    caption(s, 9.4, 4.3, 3.4, f"Most affected: {chk['most_affected']}. People come after the space is validated (German's order); shown here as a preview only.")
    source(s, "OASIS 2.0 run · JOS-3 (Takahashi et al. 2021) per person, room and hour from the household's day plan (oasis/agents.py, oasis/unit.py)")
else:
    print("no unit_runs.json: run scripts/analysis/p3x_unit_runs.py for the room-by-room slides")

# ================= Going red =================
add(divider("4 . Going red", [("Simulate the PMAY flat ", {}), H("3–5 years ahead"), (" and watch it ", {}), H("go red"), (".", {})]))
s = add(new_slide()); board(s, "Future . 2024 → 2030 → 2050")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, list(FUTURE),
      [("As built today", [v[0] for v in FUTURE.values()]), ("With white roof + AAC walls", [v[1] for v in FUTURE.values()])],
      [RED, GOLD], legend=True, gap=60, overlap=-10, title="Safe hours in one heatwave week, top-floor flat (of 168)")
stat(s, 9.4, 1.3, 3.4, "59 → 28 → 0", "safe hours as built: 2024, 2030, 2050", h=1.15)
stat(s, 9.4, 2.6, 3.4, "12 h", "left in 2050 even with the best package: design alone is not enough there", h=1.15)
caption(s, 9.4, 3.95, 3.4, "2030 is the same week warmed by seven CMIP6 models (SSP5-8.5, an upper case). Many hours sit just under 41 °C, so the drop is steep; error band 8–57 h.")
source(s, "OASIS 2.0 run · oasis/future.py: Belcher 2005 morphing with CMIP6 HighResMIP (7 models, SSP5-8.5, 2026–35 and 2041–50 vs 2015–24)")

# ================= The block and the grid =================
add(divider("5 . The block", [("Every flat on every floor, with ", {}), H("AC in a few"), (" and the ", {}), H("grid"), (" deciding the cuts.", {})]))
hw = FLATS[(FLATS["weather"] == "heatwave") & (FLATS["cut"] == "evening") & (FLATS["backup"] == "none") & (~FLATS["ac"])]
by = hw.groupby("storey")["safe_hours"].agg(["mean", "min", "max"]).reset_index()
s = add(new_slide()); board(s, "Block . 24 flats")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, ["Ground", "First", "Second", "Top"],
      [("Worst flat", by["min"].tolist()), ("Mean", [round(v) for v in by["mean"]]), ("Best flat", by["max"].tolist())],
      [RED, GOLD, MUTED], legend=True, gap=50, overlap=-5, title="Safe hours by storey, recorded heatwave, cut 20:00–21:00, no AC (of 168)")
r = BLOCK["results"]["heatwave"]
stat(s, 9.4, 1.3, 3.4, f"{r['evening']['no_ac_min']}–{r['evening']['no_ac_max']} h", f"safe hours across the 24 flats (mean {r['evening']['no_ac_mean']:.0f})", h=1.15)
stat(s, 9.4, 2.6, 3.4, f"{r['overload']['no_ac_mean']:.0f} h", "block mean when the cut moves to 21:00–24:00", h=1.15)
caption(s, 9.4, 3.95, 3.4, "Top-floor end flat is the worst, ground-floor middle flat the best. Whole flats (rooms and doors) score higher than the single-room test case.")
source(s, "OASIS 2.0 run · oasis/block.py, every flat as its own multi-room EnergyPlus model (AirflowNetwork)")

s = add(new_slide()); board(s, "Block . Every flat")
pv = hw.pivot(index="storey", columns="unit", values="safe_hours")
units = list(pv.columns)
rows = [["Storey"] + [f"Flat {u[1:]}" + (" (end)" if u in ("U1", "U6") else "") for u in units]]
fills = [[None] * (len(units) + 1)]
for st_, name in zip([4, 3, 2, 1], ["Top (3rd)", "2nd", "1st", "Ground"]):
    vals = [int(pv.loc[st_, u]) for u in units]
    rows.append([name] + vals)
    fills.append([None] + [RED if v < 95 else (GOLD if v >= 105 else PANEL) for v in vals])
table(s, rows, 0.6, 1.5, [1.7] + [1.1] * len(units), 3.0, size=SZ_BODY, fills=fills)
text(s, 0.6, 4.75, 8.3, 0.3, [[("■ ", {"color": RED, "italic": False}), ("under 95 h   ", {}), ("■ ", {"color": GOLD, "italic": False}),
                               ("105 h or more", {})]], size=SZ_CAP, italic=True)
caption(s, 0.6, 5.15, 8.3, "Safe hours of 168 in each of the 24 flats: recorded heatwave, cut 20:00–21:00, no AC. The flat studied room by room is Flat 3, top floor.")
stat(s, 9.4, 1.3, 3.4, f"{int(pv.values.min())} h", "the worst flat: top floor, end of the row (roof + one more outside wall)", h=1.25)
stat(s, 9.4, 2.75, 3.4, f"{int(pv.loc[4].mean())} vs {int(pv.loc[1].mean())} h", "top floor against ground floor, mean of six flats", h=1.25)
source(s, "OASIS 2.0 run · oasis/block.py: 24 multi-room AirflowNetwork models, each with its real neighbours (party walls) and storey")

bk = FLATS[(FLATS["weather"] == "heatwave") & (~FLATS["ac"])]
CUTB = [("none", "No cut"), ("evening", "Cut 20–21 h"), ("overload", "Cut 21–24 h (overload)")]
BACK = [("none", "No backup"), ("inverter", "Inverter (fans on)"), ("generator", "Generator")]
s = add(new_slide()); board(s, "Block . Cuts and backup")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.3, 5.6, [cl for _, cl in CUTB],
      [(bl, [round(m_) if pd.notna(m_ := bk[(bk["cut"] == c_) & (bk["backup"] == b_)]["safe_hours"].mean()) else None
             for c_, _ in CUTB]) for b_, bl in BACK],
      [RED, GOLD, MUTED], legend=True, gap=60, overlap=-5, title="Block mean safe hours, recorded heatwave, no AC (of 168)")
ov = round(bk[(bk["cut"] == "overload") & (bk["backup"] == "none")]["safe_hours"].mean())
stat(s, 9.4, 1.3, 3.4, f"108 → {ov} h", "block mean when the cut moves from none to 21:00–24:00", h=1.25)
stat(s, 9.4, 2.75, 3.4, "+7 h", "an inverter that keeps the fans running through the 20–21 h cut", h=1.25)
caption(s, 9.4, 4.2, 3.4, "A backup gives back what the cut took, no more: the design still sets the ceiling.")
source(s, "OASIS 2.0 run · oasis/block.py (outputs/block/), 24 flats × cut × backup; inverter and generator keep the fans on")

ck = BLOCK["checks"]; lp = BLOCK["loop"][0]
inv = FLATS[(FLATS["weather"] == "heatwave") & (FLATS["cut"] == "evening") & (FLATS["backup"] == "inverter") & (~FLATS["ac"])]["safe_hours"].mean()
per_c = ck["demand"]["peak_per_c_tmin_pct"]
s = add(new_slide()); board(s, "Block . AC and the grid")
stat(s, 0.6, 1.4, 3.9, f"{ck['ac']['mean_draw_running_kw']:.1f} kW", f"model AC draw while running, vs {ck['ac']['measured_draw_kw']} kW measured (Prayas)", h=1.3)
stat(s, 4.7, 1.4, 3.9, f"{ck['flat_kwh_month_model']:.0f} kWh", "a flat a month, matched to one reported Perumbakkam flat", h=1.3)
stat(s, 8.8, 1.4, 3.9, f"{lp['max_loading']:.2f}", "peak transformer loading with AC in 4 % of flats: no cut from overload", h=1.3)
stat(s, 0.6, 3.0, 3.9, f"{r['evening']['no_ac_mean']:.0f} → {inv:.0f} h", "block mean safe hours with an inverter keeping fans on", h=1.3)
stat(s, 4.7, 3.0, 3.9, "+0.17 °C", "street air at night if 50 % of flats run AC (waste heat, urban model)", h=1.3)
stat(s, 8.8, 3.0, 3.9, f"{per_c:.1f} %", "rise in peak demand per °C of night temperature, against 2.3 % for Tamil Nadu: AC use here barely follows the weather (open)", h=1.3)
caption(s, 0.6, 4.6, 12.1, "Households switch AC on night by night from the flat's own felt heat (Monte Carlo, fitted to 6.2 h a night); the cut follows the transformer's hot spot (IEC 60076-7, 140 °C).")
source(s, "OASIS 2.0 run · oasis/block.py, run_block.py (outputs/block/); AC draw Prayas ESMI; TN demand 2.3 % per °C")

# ================= Gaps and next =================
s = add(new_slide()); board(s, "Gaps . What is not known yet")
GAPS = [("Materiality", "Walls, roof, windows of the case block are ASSUMED (230 mm brick, bare RCC). TNUHDB BoQs not public; 3B next."),
        ("DesignBuilder", "the trusted-tool overlay is not run yet (30-day trial)."),
        ("Chennai loggers", "no measured Chennai flat yet; calibration is on Dhaka homes."),
        ("People", "JOS-3 bodies only after the space is validated (German's order)."),
        ("ENS 2024", "BEE's file unreachable; checks use ENS 2018. NBC 2016 may be withdrawn (UNVERIFIED)."),
        ("Climate path", "2030 / 2050 on SSP5-8.5 only; a milder SSP2-4.5 case is still to add.")]
for i, (head, body_t) in enumerate(GAPS):
    x, y = 0.6 + (i % 2) * 6.15, 1.3 + (i // 2) * 1.85
    box(s, x, y, 5.95, 1.65)
    text(s, x + 0.2, y + 0.15, 4.0, 0.35, head, size=SZ_BOARD, bold=True, color=RED)
    text(s, x + 0.2, y + 0.6, 5.55, 0.95, body_t, size=SZ_BODY, italic=True)
source(s, "outputs/analysis/OPEN_QUESTIONS.md · HANDOFF.md")

s = add(new_slide()); board(s, "Next . The order from the review")
STEPS = [("1", "One typology", "TNUHDB G+3 block, top and middle floor", "DONE"),
         ("2", "Ground truth", "DesignBuilder overlay and Chennai loggers", "IN PROGRESS"),
         ("3", "Passive fixes", "with and without, 2024, 2030 and 2050", "DONE"),
         ("4", "People", "JOS-3 bodies by age, only after step 2 passes", "LATER")]
for i, (n, head, body_t, st) in enumerate(STEPS):
    x = 0.6 + i * 3.1
    box(s, x, 1.6, 2.9, 3.6)
    text(s, x + 0.2, 1.8, 2.5, 0.3, st, size=SZ_CAP, bold=True, color=GOLD if st == "DONE" else RED)
    text(s, x + 0.2, 2.2, 2.5, 0.7, n, size=SZ_BIG, bold=True, color=RED)
    text(s, x + 0.2, 3.05, 2.5, 0.4, head, size=SZ_BOARD, bold=True)
    text(s, x + 0.2, 3.5, 2.5, 1.5, body_t, size=SZ_BODY, italic=True)
caption(s, 0.6, 5.5, 12.1, "Then 3B materials, the ENS checks (openable area ≥ 16.66 %, RETV ≤ 15 W/m², roof U ≤ 1.2 W/m²K) and one free-running baseline run of the case block. Semester finals 15 Dec 2026 · thesis finals June 2027.")
source(s, "German's review, 29 Nov 2026 · ENS 2018 Part I (BEE), Tables 1 and 3, sections 3.3.2 and 3.4.2")

# References: template slide minus the two Phoenix papers, then a second slide with the new sources
ref = TPL[22]
for shp in ref.shapes:
    if shp.has_text_frame:
        for p in list(shp.text_frame.paragraphs):
            if p.text.startswith(("Rajput", "Shi, Q.")):
                p._p.getparent().remove(p._p)
add(ref)
s = add(new_slide()); board(s, "Reference . Data and documents")
REFS = ["Meteostat bulk daily and hourly data, Chennai Meenambakkam (WMO 43279) and Nungambakkam (43278).",
        "ERA5 reanalysis (ECMWF / Copernicus) via Open-Meteo; TMYx chennai.epw (climate.onebuilding.org, May from 1946).",
        "USGS Landsat 8/9 Collection 2 Level-2 via Microsoft Planetary Computer; ESA WorldCover 2021; Google Open Buildings 2.5D; OpenStreetMap.",
        "MoHUA: PMAY-U guidelines (2016), operational guidelines, PMAY-U 2.0 operational guidelines (2024), AHP SOP; Chennai LHP booklet (2021).",
        "BEE (2018). Eco-Niwas Samhita 2018, Part I: Building Envelope. BIS (2016). National Building Code of India.",
        "IMD heat wave criteria; Rajya Sabha unstarred question 3425 (23 Mar 2026); Lancet Countdown 2025; Carbon Brief 2026.",
        "Vecellio, D. J. et al. (2022). J. Appl. Physiol. 132. Sherwood, S. C. & Huber, M. (2010). PNAS 107. Stull, R. (2011). J. Appl. Meteor. Climatol. 50.",
        "ASHRAE Standard 140-2020; ISO 13790; ISO 7933:2023; Belcher, S. et al. (2005). Building Serv. Eng. Res. Technol. 26.",
        "Daily Thanthi, 5 May 2017; TrichyXpress, 16 Feb 2021 (build and allotment year of the case block)."]
text(s, 0.15, 1.2, 11.5, 5.6, [[(r_, {})] for r_ in REFS], size=SZ_BODY, italic=True, color=MUTED, spacing=8)

# ================= order and save =================
sldIdLst = prs.slides._sldIdLst
by_part = {}
for sid in list(sldIdLst):
    by_part[prs.part.related_part(sid.rId)] = sid
keep = []
for sl in ORDER:
    keep.append(by_part[sl.part])
for sid in list(sldIdLst):
    sldIdLst.remove(sid)
for sid in keep:
    sldIdLst.append(sid)
for part, sid in by_part.items():
    if sid not in keep:
        prs.part.drop_rel(sid.rId)
prs.save(str(OUTFILE))
print("wrote", OUTFILE, len(keep), "slides; measured outdoor safe hours", n_out)
