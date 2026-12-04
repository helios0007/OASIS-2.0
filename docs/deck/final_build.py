"""Semester final review deck (15 Dec 2026, max 10 minutes), built on the Review 4 deck as presented.

The brief asks for: problem insights (+ user interviews), a plain project statement, a state-of-the-art
map (matrix + 2-3 in depth), a diagram of the solution (components + data pipeline, input -> output),
and experiments with results. This script keeps the strongest Review 4 slides for the problem and the
results, adds the missing sections as new slides, and drops everything else.

Same rules as review4_build.py: Review 3 template theme and sizes, one metric a slide, every number
labelled (OASIS 2.0 run / OASIS analysis / Data), the case block never named, no Phoenix papers.

    python docs/deck/final_build.py [review4.pptx] [out.pptx]
Needs python-pptx (system Python). The helpers and data come from review4_build.py (its part above
"build the new slides"), so the two decks stay in one style.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRES = Path(r"D:\IAAC\THESIS_WORK\PRESENTATIONS")
REVIEW4 = Path(sys.argv[1]) if len(sys.argv) > 1 else PRES / "REVIEW_4_02-12-2026.pptx"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else PRES / "FINAL_REVIEW_15-12-2026.pptx"

# ---- helpers, palette, icons and data from the Review 4 builder (template = Review 3, for icons/logo)
_src = (HERE / "review4_build.py").read_text(encoding="utf-8")
_head = _src.split("# ================= build the new slides")[0]
_argv = sys.argv
sys.argv = [str(HERE / "review4_build.py"), str(PRES / "REVIEW_3_17-11-2026_Final.pptx"), str(OUT)]
exec(compile(_head, "review4_build.py (head)", "exec"))
sys.argv = _argv

# Work on the deck as presented (it has hand edits the generator does not reproduce)
prs = Presentation(str(REVIEW4))
BLANK = prs.slide_layouts[6]
OLD = list(prs.slides)


def old(n, must):
    """Review 4 slide n (1-based), checked by a piece of its text so a changed deck fails loudly."""
    s = OLD[n - 1]
    txt = " ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
    if must and must not in txt:
        raise SystemExit(f"Review 4 slide {n} no longer contains {must!r}: update final_build.py")
    return s


def arrow(slide, x, y, w=0.32, h=0.32, color=MUTED):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = rgb(color); a.line.fill.background(); a.shadow.inherit = False
    return a


ORDER = []
add = ORDER.append

# ================= 1 Cover
s = new_slide()
text(s, 1.6, 2.3, 10.1, 1.8, [[("India is building ", {}), H("millions of homes"), (" for a ", {}), H("climate"),
                              (" that ", {}), H("no longer exists"), (".", {})]],
     size=SZ_STAT, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 1.6, 4.3, 10.1, 0.5, "OASIS 2.0 · Overheating Assessment System for Intervention Strategies", size=SZ_BOARD,
     bold=True, color=RED, align=PP_ALIGN.CENTER)
text(s, 1.6, 4.75, 10.1, 0.4, "Final review · 15 December 2026", size=SZ_BODY, bold=True, align=PP_ALIGN.CENTER)
text(s, 1.6, 5.15, 10.1, 0.4, "Nithik Vairamuthu · Master in AI for Architecture and the Built Environment · IAAC Barcelona",
     size=SZ_CAP, italic=True, color=MUTED, align=PP_ALIGN.CENTER)
add(s)

# ================= 2 Problem insights (Review 4 slides, one metric each)
# cut for time (2026-12-03): old 6, the pixel map of Chennai; slide 3 opens the problem as well
add(old(2, "1 crore"))          # we are building homes at scale
add(old(23, "1946"))            # ... designed with 1946 weather
add(old(10, "92 %"))            # no AC: fans only
add(old(53, "4.4 a week"))      # ... and the evening power cut stops the fan
add(old(37, "Eco-Niwas"))       # no heat rule in PMAY

# User insights: interviews are not in the repo yet -> clearly marked boxes to fill, beside the measured study
s = new_slide(); board(s, "Problem . What people told us")
text(s, 0.6, 1.0, 7.6, 0.5, "From the interviews", size=SZ_STAT, bold=True)
WHO = [("Residents", "TO FILL · one quote on nights in the flat (when it is hottest, what they do in a cut)"),
       ("Architect / housing board", "TO FILL · one quote on how heat is (not) checked when a block is designed"),
       ("Insight", "TO FILL · the one thing the interviews changed in OASIS (e.g. windows open day and night)")]
for i, (head, body_t) in enumerate(WHO):
    y = 1.6 + i * 1.65
    box(s, 0.6, y, 7.6, 1.45)
    text(s, 0.8, y + 0.15, 7.2, 0.35, head, size=SZ_BOARD, bold=True, color=GOLD)
    text(s, 0.8, y + 0.6, 7.2, 0.8, body_t, size=SZ_BODY, italic=True, color=RED)
text(s, 8.7, 1.0, 4.1, 0.5, "What Chennai homes measure", size=SZ_STAT, bold=True)
stat(s, 8.7, 1.6, 4.1, "34.7 °C", "indoor peak at 8–9 pm in Chennai homes, when cuts come and the fan stops", h=1.45)
stat(s, 8.7, 3.25, 4.1, "75 %+", "indoor humidity: sweat can't dry, so a fan is the only relief", h=1.45)
stat(s, 8.7, 4.9, 4.1, "31 °C", "indoors rarely falls below this, even at night", h=1.45)
source(s, "Interviews: TO FILL · Data · Climate Trends & SRIHER (2026), 50 low- and middle-income Chennai homes, 7 months")
add(s)

# ================= 3 Project statement
s = new_slide(); board(s, "The proposal")
text(s, 1.0, 1.15, 11.33, 1.9,
     [[("OASIS lets an architect check a new affordable flat ", {}), H("before it is built"),
       (": how many hours a family stays ", {}), H("safe from heat"),
       (" in a real Chennai heatwave with the evening power cut, and which ", {}), H("low-cost design changes"),
       (" add the most safe hours.", {})]],
     size=SZ_STAT + 2, italic=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
CARDS = [("For whom", "Architects and housing boards designing PMAY / TNUHDB flats in hot-humid cities."),
         ("One number", "Safe hours: hours in a heatwave week (of 168) when felt heat indoors stays below 41 °C."),
         ("When", "At the design stage, when a white roof or a wider window costs least to change."),
         ("Aim", "Every new flat checked against today's heat and 2030's, not the 1946 weather it is designed with.")]
for i, (head, body_t) in enumerate(CARDS):
    x = 0.6 + i * 3.1
    box(s, x, 3.55, 2.9, 2.0)
    text(s, x + 0.2, 3.72, 2.5, 0.35, head, size=SZ_BOARD, bold=True, color=RED)
    text(s, x + 0.2, 4.1, 2.5, 1.4, body_t, size=SZ_BODY, italic=True)
caption(s, 0.6, 5.85, 12.1, "Felt heat = air temperature + humidity (US NWS heat index). 41 °C is the danger line used throughout.")
add(s)

# ================= 4 State of the art: matrix, then three in depth
Y, P, N = "●", "◐", "–"
COLS = ["Project / tool", "Inside the home", "Humid heat", "Power cut", "Ranks design fixes",
        "Checked vs measured or BESTEST", "Indian homes", "Answer in seconds"]
ROWS = [("Infrared City", N, P, N, P, N, N, Y),
        ("Sunny Lives (SEEDS, Microsoft)", Y, N, N, N, P, Y, Y),
        ("Ladybug Tools / DesignBuilder", Y, P, P, P, Y, N, N),
        ("Mehraban et al. 2025 (AI, US)", Y, P, Y, P, N, N, Y),
        ("Chen et al. 2024 (Guangzhou)", Y, Y, N, P, Y, N, N),
        ("Wu, Malik, Hong et al. 2025 (Jodhpur)", Y, Y, N, Y, P, Y, N),
        ("Cooling shelters, LBNL 2025", Y, Y, N, Y, N, Y, N),
        ("Jaipur roof study (MIT, MNIT)", Y, N, N, Y, Y, Y, N),
        ("OASIS 2.0", Y, Y, Y, Y, Y, Y, Y)]
s = new_slide(); board(s, "State of the art . Who covers what")
rows = [COLS] + [list(r) for r in ROWS]
fills = [[None] * len(COLS) for _ in rows]
fills[-1] = [RED] * len(COLS)
t = table(s, rows, 0.6, 1.2, [3.25] + [1.27] * 7, 4.6, size=SZ_CAP + 1, fills=fills)
for r in range(1, len(rows)):
    for c in range(1, len(COLS)):
        p = t.cell(r, c).text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        for run in p.runs:
            run.font.size = Pt(SZ_BOARD)
            run.font.color.rgb = rgb(CREAM if r == len(rows) - 1 else (GOLD if run.text == Y else MUTED))
for c in range(1, len(COLS)):
    t.cell(0, c).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
t.rows[0].height = Inches(0.62)
for r in range(len(rows)):
    if r:
        t.rows[r].height = Inches(0.44)
    for c in range(len(COLS)):
        t.cell(r, c).vertical_anchor = MSO_ANCHOR.MIDDLE
        t.cell(r, c).margin_top = t.cell(r, c).margin_bottom = Inches(0.03)
text(s, 0.6, 6.3, 12.1, 0.6, [[("● covered   ◐ in part (outdoors only, by hand, or one case)   – not in published material.   ", {}),
                               ("Nobody puts the three together: inside a home, humid heat, with the power cut, as a design check.",
                                {"bold": True, "italic": False})]], size=SZ_CAP, italic=True)
source(s, "Data · published papers and project pages (references at the end); columns = what OASIS has to do")
add(s)

s = new_slide(); board(s, "State of the art . Three in depth")
DEEP = [("Mehraban et al. 2025", "14 US climates · Buildings 15",
         "Trains an AI model (XGBoost) on 16,856 power-outage simulations; predicts indoor heat in seconds.",
         "The AI step: OASIS's own XGBoost on 6,036 Chennai runs.",
         "US timber houses: the roof is 1 % of the envelope effect there, 30 % in a Chennai concrete flat."),
        ("Wu, Malik, Hong et al. 2025", "Jodhpur · Building Simulation 18",
         "Counts 'danger hours' indoors with the heat index and WBGT; fans and ventilation cut them 21–22 %.",
         "Counting hours, not degrees; single fixes first, then packages.",
         "Hot-dry Jodhpur, one study: no tool an architect can run on their own plan."),
        ("Chen et al. 2024", "Guangzhou · urban village to new housing",
         "Links EnergyPlus to a body model: indoor heat index against core temperature and water loss.",
         "The yardstick: felt heat and heat dose tied to the body, not to comfort.",
         "Chinese housing types; no fixes ranked for a designer.")]
for i, (name, where, does, takes, misses) in enumerate(DEEP):
    x = 0.6 + i * 4.1
    box(s, x, 1.2, 3.9, 5.6)
    text(s, x + 0.2, 1.35, 3.5, 0.4, name, size=SZ_BOARD + 1, bold=True, color=RED)
    text(s, x + 0.2, 1.75, 3.5, 0.3, where, size=SZ_CAP, italic=True, color=MUTED)
    for j, (lab, body_t, col) in enumerate([("What it does", does, CREAM), ("What OASIS takes", takes, GOLD),
                                            ("What it misses for Chennai", misses, RED)]):
        yy = 2.25 + j * 1.5
        text(s, x + 0.2, yy, 3.5, 0.3, lab, size=SZ_CAP, bold=True, color=MUTED)
        text(s, x + 0.2, yy + 0.3, 3.5, 1.15, body_t, size=SZ_BODY, italic=True, color=col)
source(s, "Data · Mehraban et al. (2025) Buildings 15, 3950 · Wu, Malik, Hong et al. (2025) Building Simulation 18 · Chen et al. (2024)")
add(s)

# ================= 5 The solution: components and data pipeline, input -> output
s = new_slide(); board(s, "The tool . From input to answer")
COLW, GAPX, X0 = 2.25, 0.33, 0.45
LANES = [("1 . The architect gives", GOLD,
          ["Site · a point on the map", "Flat plan · Rhino .3dm or a typology", "Design choices · roof, walls, windows, shades, night ventilation, floor, facing",
           "Scenario · outdoor air, power-cut hour, year 2024 / 2030 / 2050"]),
         ("2 . OASIS fetches", CREAM,
          ["Recorded heatwave · station hours (Meteostat) + ERA5 sun", "Future weather · 2030 / 2050",
           "Neighbours · footprints, heights, Landsat ground heat", "Street heat · SOLWEIG-GPU"]),
         ("3 . Simulates", CREAM,
          ["Model builder · Python (eppy), calibrated defaults", "EnergyPlus 26.2 + airflow network · room by room, fans, the cut",
           "Radiance · daylight", "AI surrogate · XGBoost on 6,036 runs, answer in seconds"]),
         ("4 . Measures", CREAM,
          ["Felt heat every hour (heat index)", "Safe hours · below 41 °C, of 168", "Heat dose · degree-hours above 27 °C",
           "Body model · JOS-3 (next)"]),
         ("5 . The architect gets", GOLD,
          ["Safe hours for the flat and each room", "The week, hour by hour", "Fixes ranked by safe hours gained, with cost",
           "Every flat in the block, cuts and backup"])]
for i, (head, col, items) in enumerate(LANES):
    x = X0 + i * (COLW + GAPX)
    text(s, x, 1.0, COLW, 0.35, head, size=SZ_BOARD - 1, bold=True, color=RED if col == GOLD else CREAM)
    for j, it in enumerate(items):
        y = 1.45 + j * 1.08
        box(s, x, y, COLW, 0.95, fill=GREEN if col == GOLD else PANEL, line=None)
        name, _, rest = it.partition(" · ")
        text(s, x + 0.12, y + 0.08, COLW - 0.24, 0.85,
             [[(name, {"bold": True, "italic": False})], [(rest, {"size": SZ_CAP})]] if rest else [[(name, {"bold": True, "italic": False})]],
             size=SZ_CAP + 1, italic=True, anchor=MSO_ANCHOR.MIDDLE)
    if i < len(LANES) - 1:
        arrow(s, x + COLW + 0.01, 3.05, w=0.31, h=0.36, color=RED)
# validation loop under the engine
box(s, X0 + (COLW + GAPX), 5.85, 3 * COLW + 2 * GAPX, 0.75, line=GOLD)
text(s, X0 + (COLW + GAPX) + 0.15, 5.9, 3 * COLW + 2 * GAPX - 0.3, 0.65,
     [[("Checked against  ", {"bold": True, "italic": False, "color": GOLD}),
       ("ASHRAE 140 BESTEST 12 / 12 · 12 measured Dhaka homes, 1.0 °C hourly error · 50 Chennai homes (Climate Trends 2026) · DesignBuilder next", {})]],
     size=SZ_CAP, italic=True, anchor=MSO_ANCHOR.MIDDLE)
text(s, X0, 5.9, COLW, 0.7, "Web tool: Map · Climate · Model · Results · Compare · Validation", size=SZ_CAP, italic=True, color=MUTED,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, X0 + 4 * (COLW + GAPX), 5.9, COLW, 0.7, "Change a design, run again: the ranking updates.", size=SZ_CAP, italic=True,
     color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
source(s, "OASIS 2.0 · oasis/ (build_idf, simulate, metrics, block, solweig, daylight_rad), backend/main.py, frontend/")
add(s)

# ================= 6 Experiments and results
# Adviser's framing (2026-12-03): one flat, one decision, same recorded weather, with and without
# the evening cut; safe hours AND the evening peak; Dhaka kept apart; 41 C shown as a chosen line.
# Numbers: scripts/simulate/run_decision.py (outputs/decision/).
from pptx.enum.chart import XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
DEC = pd.read_csv(ROOT / "outputs/decision/results.csv").set_index(["design", "power_cut"])
EVE = pd.read_csv(ROOT / "outputs/decision/evening.csv")
AB, WR, NC, CT = "as built", "white roof coating", "no power cut", "power cut 20-21 h"
d = lambda des, cut, col="safe_hours": DEC.loc[(des, cut), col]
SRC_DEC = "OASIS 2.0 run · scripts/simulate/run_decision.py: top-floor flat, windows open, no AC, recorded heatwave 1–7 May 2024 (Meenambakkam + ERA5)"

def lines(slide, x, y, w, h, cats, series, title, ymin=None):
    """Line chart in the template style; series = (name, values, colour, dashed)."""
    box(slide, x, y, w, h, fill=PANEL, line=None, radius=0.03)
    text(slide, x + 0.25, y + 0.15, w - 0.5, 0.3, title, size=SZ_CAP, bold=True)
    cd = CategoryChartData(); cd.categories = cats
    for name, vals, *_ in series:
        cd.add_series(name, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.LINE, Inches(x + 0.15), Inches(y + 0.5), Inches(w - 0.3), Inches(h - 0.6), cd)
    style_chart(gf.chart, legend=True)
    for i, (_, _, col, dash) in enumerate(series):
        ln = gf.chart.plots[0].series[i]
        ln.format.line.color.rgb = rgb(col); ln.format.line.width = Pt(1.25 if dash == "thin" else 2.5)
        if dash:
            ln.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        ln.smooth = False; ln.marker.style = XL_MARKER_STYLE.NONE
    if ymin is not None:
        gf.chart.value_axis.minimum_scale = ymin
    return gf.chart

# A . the decision, in safe hours
s = new_slide(); board(s, "One flat . One decision")
text(s, 0.6, 1.0, 12.1, 0.5, "Should the top-floor flat get a white reflective roof coating?", size=SZ_STAT, bold=True)
rows = [["Top-floor flat, safe hours of 168", "No power cut", "Power cut 20–21 h", "What the cut costs"],
        ["As built", d(AB, NC), d(AB, CT), f"{d(AB, CT) - d(AB, NC):+d} h"],
        ["White roof coating", d(WR, NC), d(WR, CT), f"{d(WR, CT) - d(WR, NC):+d} h"],
        ["What the roof adds", f"{d(WR, NC) - d(AB, NC):+d} h", f"{d(WR, CT) - d(AB, CT):+d} h", ""]]
fl = [[None] * 4 for _ in rows]; fl[3] = [PANEL, GOLD, GOLD, PANEL]
t = table(s, rows, 0.6, 1.7, [4.1, 2.67, 2.67, 2.67], 2.6, size=SZ_STAT - 2, fills=fl)
for r in range(4):
    t.rows[r].height = Inches(0.65)
    for c in range(1, 4):
        t.cell(r, c).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        t.cell(r, c).vertical_anchor = MSO_ANCHOR.MIDDLE
    t.cell(r, 0).vertical_anchor = MSO_ANCHOR.MIDDLE
text(s, 0.6, 4.6, 12.1, 1.3, [[("Same flat, same recorded week, one simulation per design. ", {"bold": True, "italic": False}),
     ("The heatwave sets how many hours are unsafe; the one-hour cut only takes away 3 or 4 of them. "
      "So in hours the cut looks small. The next slide shows why it isn't.", {})],
     [("41 °C is the line chosen for this analysis. ", {"bold": True, "italic": False}),
      (f"Under the extended heat index (Lu & Romps 2022) the roof still adds "
       f"{d(WR, CT, 'safe_hours_extended_hi') - d(AB, CT, 'safe_hours_extended_hi'):+d} h instead of {d(WR, CT) - d(AB, CT):+d} h "
       f"with the cut: the decision holds.", {})]], size=SZ_BODY, italic=True)
caption(s, 0.6, 6.0, 12.1, "Safe hour = felt heat indoors (US NWS heat index, with the ceiling fan's cooling) below 41 °C. "
        "EnergyPlus does not model the fan: in the cut hour the fan's cooling is removed.")
source(s, SRC_DEC)
add(s)

# B . the evening peak
s = new_slide(); board(s, "One flat . The evening")
hrs = list(range(17, 24))
ev = lambda des, cut, col="heat_index": [float(EVE[(EVE.design == des) & (EVE.power_cut == cut) & (EVE.hour == h_)][col].iloc[0]) for h_ in hrs]
lines(s, 0.6, 1.3, 8.4, 5.6, [f"{h_:02d}:00" for h_ in hrs],
      [("As built, no cut", ev(AB, NC), MUTED, True), ("As built, cut 20–21 h", ev(AB, CT), RED, False),
       ("White roof, no cut", ev(WR, NC), CREAM, True), ("White roof, cut 20–21 h", ev(WR, CT), GOLD, False),
       ("41 °C danger line", [SAFE_LIMIT_C] * len(hrs), AXIS, "thin")],
      "Felt heat indoors, top-floor flat, mean of the 7 heatwave evenings (°C)", ymin=38)
stat(s, 9.4, 1.3, 3.4, f"{d(AB, NC, 'evening_20h_mean_hi_c'):.1f} → {d(AB, CT, 'evening_20h_mean_hi_c'):.1f} °C",
     "felt heat at 20:00 when the fan stops, as built: the cut costs 3 hours but adds 6.6 °C", h=1.35)
stat(s, 9.4, 2.85, 3.4, f"{d(WR, CT, 'evening_20h_mean_hi_c'):.1f} °C",
     f"with the white roof: 1.6 °C lower, still above 41 °C on {d(WR, CT, 'nights_20h_in_danger')} of 7 evenings", h=1.35)
caption(s, 9.4, 4.4, 3.4, "The roof is worth doing (+39 safe hours), but it can't stand in for the fan at 20:00. "
        "The worst hour of the day needs a cooler room before the cut, or power for the fan.")
source(s, SRC_DEC + " · evening = hourly means over 1–7 May")
add(s)

# C . 41 C is a chosen line: the alternative heat index
s = new_slide(); board(s, "One flat . A different heat index")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.4, 5.6, ["As built", "White roof coating"],
      [("US NWS heat index (used here)", [d(AB, CT), d(WR, CT)]),
       ("Extended heat index (Lu & Romps 2022)", [d(AB, CT, "safe_hours_extended_hi"), d(WR, CT, "safe_hours_extended_hi")])],
      [RED, GOLD], legend=True, gap=80, overlap=-5, title="Safe hours of 168 (below 41 °C), power cut 20–21 h")
g_n, g_e = d(WR, CT) - d(AB, CT), d(WR, CT, "safe_hours_extended_hi") - d(AB, CT, "safe_hours_extended_hi")
stat(s, 9.4, 1.3, 3.4, "41 °C", "the danger line used in this analysis: a chosen limit (NWS 'Danger' band), not fitted", h=1.25, color=CREAM)
stat(s, 9.4, 2.7, 3.4, f"{d(AB, CT)} vs {d(AB, CT, 'safe_hours_extended_hi')} h",
     "as built: the extended index counts more hours safe", h=1.25)
stat(s, 9.4, 4.1, 3.4, f"{g_n:+d} vs {g_e:+d} h", "what the white roof adds under each index: the decision holds", h=1.25)
caption(s, 9.4, 5.5, 3.4, "The count of safe hours moves with the index, so read it as a comparison between designs, not an absolute.")
source(s, SRC_DEC + " · oasis/metrics.py heat_index_c and heat_index_ext_c")
# cut for time (2026-12-03): its one number is now a line on "One flat . One decision"

# D0 . code-to-code: the same flat in DesignBuilder (outputs/designbuilder/, 2026-12-03)
DB = pd.read_csv(ROOT / "outputs/designbuilder/safe_hours_both_tools.csv", index_col=0)
db = lambda case, col="safe_cut": int(DB.loc[case, col])
CAL = ROOT / "outputs/calibration/homes"
DCP = {k: J(CAL / f"afn_validate_dhaka_cp_{k}/summary.json") for k in ("surface_average", "designbuilder")}
s = new_slide(); board(s, "Model check . The same flat in DesignBuilder")
chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.6, 1.3, 8.4, 5.6, ["As built", "White roof coating"],
      [("OASIS", [db("OASIS | as built"), db("OASIS | white roof")]),
       ("DesignBuilder, same wind pressures", [db("DB aligned | as built"), db("DB aligned | white roof")]),
       ("DesignBuilder, its default wind pressures", [db("DB default | as built"), db("DB default | white roof")])],
      [RED, GOLD, MUTED], legend=True, gap=70, overlap=-5,
      title="Top-floor flat, safe hours of 168 (below 41 °C), power cut 20–21 h, same recorded week")
gain = lambda tool: db(f"{tool} | white roof") - db(f"{tool} | as built")
stat(s, 9.4, 1.3, 3.4, "0.01 °C", "mean difference in room air when both tools get the same inputs: OASIS builds its model correctly", h=1.25, color=CREAM)
stat(s, 9.4, 2.7, 3.4, f"{gain('OASIS'):+d} / {gain('DB aligned'):+d} / {gain('DB default'):+d} h",
     "what the white roof adds in each run: the decision holds", h=1.25)
fs, fd = DCP["surface_average"], DCP["designbuilder"]
stat(s, 9.4, 4.1, 3.4, f"{fs['fit_bias_c']:+.2f} vs {fd['fit_bias_c']:+.2f} °C",
     "model error in 12 measured Dhaka homes, OASIS's vs DesignBuilder's wind pressures: the data can't tell them apart", h=1.25)
caption(s, 9.4, 5.5, 3.4, "One setting, the wind pressure on the walls, moves the as-built count from "
        f"{db('OASIS | as built')} to {db('DB default | as built')} h. Read the baseline as a range; the difference between designs is robust.")
source(s, "OASIS 2.0 run · DesignBuilder 2025.1 (EnergyPlus 23.1), gbXML import, scored with oasis/metrics.py (outputs/designbuilder/) · "
          "Dhaka: calibrate_homes.py --validate Dhaka --cp, Tasgaonkar et al. 2022 loggers")
add(s)

# D . Dhaka, kept apart: how the model responds in the evening
EVD = J(ROOT / "outputs/evidence/summary.json")["groups"]["Dhaka"]
s = new_slide(); board(s, "Model check . Dhaka homes, not Chennai")
prof = R3["dhaka_profile"]
lines(s, 0.6, 1.3, 8.4, 5.6, [f"{h_:02d}" for h_ in range(24)],
      [("Measured indoors", prof["t_meas"], GOLD, False), ("OASIS indoors", prof["t_sim"], RED, False),
       ("Outdoors", prof["t_out"], MUTED, True)],
      "Average day in 12 measured Dhaka homes (hot-humid, 2016), indoor air °C", ymin=26)
stat(s, 9.4, 1.3, 3.4, f"{EVD['peak_sim_median']:02.0f}:00 vs {EVD['peak_meas_median']:02.0f}:00",
     "median hour of each home's daily peak, model vs measured: about 3 h early, an open limitation", h=1.25)
stat(s, 9.4, 2.7, 3.4, f"{EVD['evening_err_c']:+.2f} °C", "mean model error 19:00–22:00, when the fans switch off", h=1.25)
stat(s, 9.4, 4.1, 3.4, f"{EVD['excess_cut_sim_c']:.1f} vs {EVD['excess_cut_meas_c']:.1f} °C",
     "indoors above outdoors at 20:00: model vs measured", h=1.25)
caption(s, 9.4, 5.5, 3.4, "A check of the model's evening response in real homes. These are not Chennai flats: no Chennai logger yet.")
source(s, "OASIS 2.0 run · calibration round 4 (AirflowNetwork) and scripts/checks/check_evening.py against Tasgaonkar et al. 2022 loggers, Dhaka")
add(s)

add(old(68, "2050"))            # going red: 59 -> 28 -> 0

s = new_slide(); board(s, "Experiment . An answer in seconds")
IMP = [("night_vent", "Windows open at night"), ("weather", "Outdoor air case"), ("wwr", "Window size"),
       ("orientation_deg", "Facing"), ("roof_solar_absorptance", "Roof colour"), ("floor", "Floor level"),
       ("roof", "Roof build-up"), ("wall", "Wall material")]
imp = SURR["importance_mae_rise_h"]
chart(s, XL_CHART_TYPE.BAR_CLUSTERED, 0.6, 1.3, 7.6, 5.6, [lab for _, lab in IMP][::-1],
      [("Error added (h)", [round(imp[k], 1) for k, _ in IMP][::-1])], [GOLD], fmt='0.0', gap=45,
      title="What the AI model leans on: safe-hours error added when one input is shuffled (h)")
stat(s, 8.6, 1.3, 4.1, f"{SURR['mae_hours']:.1f} h", f"mean error of the AI model, of 168 safe hours, on {SURR['designs_test']:,} designs it never saw", h=1.25)
stat(s, 8.6, 2.7, 4.1, f"R² {SURR['r2']:.3f}", f"against EnergyPlus; {SURR['designs_total']:,} simulated designs, three outdoor-air cases", h=1.25)
es = SURR["envelope_share_pct"]
stat(s, 8.6, 4.1, 4.1, f"{es['Windows']:.0f} / {es['Roof']:.0f} / {es['Walls']:.0f} %",
     "windows / roof / walls in Chennai; Mehraban's US homes: 74 / 1 / 4 %", h=1.25)
caption(s, 8.6, 5.5, 4.1, f"Odd-sized rooms are harder: {SURR['by_source']['random rooms']['mae_hours']:.1f} h mean error. "
        "The AI ranks options while you design; EnergyPlus confirms the final one.")
source(s, "OASIS 2.0 run · scripts/surrogate/train_surrogate.py (outputs/surrogate_metrics.json): sweeps + random rooms, 80 / 20 split")
add(s)

# Gaps folded into Next (cut for time, 2026-12-03): each step carries what is still not known
s = new_slide(); board(s, "Next . The order from the review")
STEPS = [("1", "One typology", "TNUHDB G+3 block, top and middle floor", "DONE",
          "Open: walls, roof and windows are assumed (230 mm brick, bare RCC); the board's bills of quantities are not public."),
         ("2", "Ground truth", "DesignBuilder: same answer with the same inputs. Chennai loggers next", "IN PROGRESS",
          "Open: wind pressure on the walls moves the as-built count; only measured Chennai flats can settle it."),
         ("3", "Passive fixes", "with and without the cut, 2024, 2030 and 2050", "DONE",
          "Open: the future runs use SSP5-8.5 only; a milder SSP2-4.5 case is next."),
         ("4", "People", "JOS-3 bodies by age, only after step 2 passes", "LATER",
          "Open: fans help older people less in extreme heat (Meade 2024); a separate limit for them is still to set.")]
for i, (n, head, body_t, st, gap) in enumerate(STEPS):
    x = 0.6 + i * 3.1
    box(s, x, 1.3, 2.9, 4.6)
    text(s, x + 0.2, 1.5, 2.5, 0.3, st, size=SZ_CAP, bold=True, color=GOLD if st == "DONE" else RED)
    text(s, x + 0.2, 1.85, 2.5, 0.7, n, size=SZ_BIG, bold=True, color=RED)
    text(s, x + 0.2, 2.7, 2.5, 0.4, head, size=SZ_BOARD, bold=True)
    text(s, x + 0.2, 3.15, 2.5, 1.1, body_t, size=SZ_BODY, italic=True)
    text(s, x + 0.2, 4.45, 2.5, 1.35, gap, size=SZ_CAP, italic=True, color=MUTED)
caption(s, 0.6, 6.15, 12.1, "Then 3B materials, the ENS checks (openable area ≥ 16.66 %, RETV ≤ 15 W/m², roof U ≤ 1.2 W/m²K; "
        "ENS 2018, as BEE's 2024 file could not be reached) and one free-running baseline run of the case block. "
        "Semester finals 15 Dec 2026 · thesis finals June 2027.")
source(s, "German's review, 29 Nov 2026 · ENS 2018 Part I (BEE), Tables 1 and 3, sections 3.3.2 and 3.4.2 · open questions: outputs/analysis/OPEN_QUESTIONS.md")
add(s)
add(old(76, "Chen"))            # references
add(old(77, "Meteostat"))

# ================= order and save (same method as review4_build.py)
sldIdLst = prs.slides._sldIdLst
by_part = {prs.part.related_part(sid.rId): sid for sid in list(sldIdLst)}
keep = [by_part[sl.part] for sl in ORDER]
for sid in list(sldIdLst):
    sldIdLst.remove(sid)
for sid in keep:
    sldIdLst.append(sid)
for part, sid in by_part.items():
    if sid not in keep:
        prs.part.drop_rel(sid.rId)
prs.save(str(OUT))
print("wrote", OUT, len(keep), "slides")
