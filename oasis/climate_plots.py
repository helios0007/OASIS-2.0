"""Charts for the Climate tab (oasis/climate.py). Every chart has a legend or a colour bar.

Each chart is drawn twice, for the tool's light and dark theme: <name>.png and <name>.dark.png.

One look with the web charts (frontend/viz.css, after the dataviz method):
  - colour by the job it does: the kit's categorical slots in fixed order for series (S1, S2, ...),
    one context grey for reference marks (hot-season band, trends), status red only for the
    41 °C danger limit; sequential scales for magnitudes (heat index bands, wind speed)
  - one y-axis per chart: a second measure gets its own panel, never a twin axis
  - thin marks: 1.6 pt lines, slim bars with a surface-coloured gap, hairline solid grid on y only,
    no top / right / left frame, legends without a box
One heat scale everywhere: the US NWS heat index bands (metrics.BANDS), in a lightness-ordered
palette (pale -> amber -> terracotta -> dark red) so the order also reads in colour-blind vision
(Crameri et al. 2020). Continuous maps use perceptually even colour maps (inferno, viridis, cividis).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap, Normalize
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from oasis.metrics import BANDS, SAFE_LIMIT_C, heat_index_c

BAND_COLOURS = {"below_caution": "#e9e4d4", "caution": "#f1d27a", "extreme_caution": "#e9a23b",
                "danger": "#c8452d", "extreme_danger": "#4f1515"}
BAND_NAMES = {"below_caution": "Below caution (< 27 °C)", "caution": "Caution (27-32 °C)",
              "extreme_caution": "Extreme caution (32-41 °C)", "danger": "Danger (41-54 °C)",
              "extreme_danger": "Extreme danger (≥ 54 °C)"}
COMFORT_COLOURS = {"cool": "#9cc3d5", "comfortable": "#8db596", "fan": "#f1d27a", "hot": "#e9a23b", "danger": "#c8452d"}
COMFORT_NAMES = {"cool": "Too cool", "comfortable": "Comfortable, still air", "fan": "Comfortable with a fan or breeze",
                 "hot": "Too hot even with a fan", "danger": f"Danger (heat index ≥ {SAFE_LIMIT_C:g} °C)"}
UTCI_COLOURS = {"no_heat_stress": "#e9e4d4", "moderate": "#f1d27a", "strong": "#e9a23b",
                "very_strong": "#c8452d", "extreme": "#4f1515"}
UTCI_NAMES = {"no_heat_stress": "No heat stress (< 26 °C)", "moderate": "Moderate (26-32 °C)",
              "strong": "Strong (32-38 °C)", "very_strong": "Very strong (38-46 °C)", "extreme": "Extreme (≥ 46 °C)"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# The tool's card and text colours (frontend/style.css --card, --fg, --muted-fg) and the chart kit's
# tokens (frontend/viz.css: categorical slots s1-s8, context grey, status colours), per theme.
THEMES = {
    "light": {"bg": "#ffffff", "ink": "#191919", "muted": "#5f6670", "grid": "#e7e7e7", "axis": "#c2c2c2",
              "line": "#e3e5e8", "context": "#8a919b", "season": "#8a919b",
              "s": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
              "critical": "#dc3c3d", "serious": "#f18a59", "extreme": "#7a2020",
              "wind": ["#c6dcf5", "#86b4ea", "#3f86d9", "#1c4f94"]},
    "dark": {"bg": "#15181d", "ink": "#e8edf4", "muted": "#94a3b8", "grid": "#263041", "axis": "#3a4658",
             "line": "#2b313a", "context": "#7b8799", "season": "#94a3b8",
             "s": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
             "critical": "#dc3c3d", "serious": "#f18a59", "extreme": "#f3b3a0",
             "wind": ["#1d3d63", "#2c69ad", "#5a9be0", "#a9cdf2"]},
    # Review deck palette (docs/deck/review3_build.js): warm charcoal panel, cream text, gold and terracotta
    "deck": {"bg": "#2A2724", "ink": "#F1E8D2", "muted": "#A39A88", "grid": "#3D3833", "axis": "#5A534C",
             "line": "#3D3833", "context": "#8C8478", "season": "#A39A88",
             "s": ["#E9C46A", "#E0603F", "#3FA37C", "#F08A4B", "#D98BA3", "#8FBF6A", "#A493E8", "#EB6263"],
             "critical": "#E0603F", "serious": "#F08A4B", "extreme": "#F3B3A0",
             "wind": ["#4A3A22", "#8A6A2E", "#C9A044", "#F1D58A"]},
}
T = {}
LW = 1.6          # line width, points (the web kit's 2 px at the tool's display size)


def set_theme(name):
    T.clear()
    T.update(THEMES[name])
    plt.rcParams.update({
        "font.family": "sans-serif", "font.size": 9, "figure.dpi": 150,
        "figure.facecolor": T["bg"], "axes.facecolor": T["bg"], "savefig.facecolor": T["bg"],
        "text.color": T["ink"], "axes.labelcolor": T["muted"], "axes.titlecolor": T["ink"],
        "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlepad": 10, "axes.labelsize": 8,
        "axes.edgecolor": T["axis"], "xtick.color": T["muted"], "ytick.color": T["muted"],
        "xtick.labelsize": 8, "ytick.labelsize": 8, "ytick.major.size": 0, "xtick.major.size": 3,
        "xtick.major.width": 0.6, "axes.linewidth": 0.8,
        "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
        "grid.color": T["grid"], "grid.linewidth": 0.6, "grid.linestyle": "-",
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "legend.frameon": False, "legend.labelcolor": T["muted"], "legend.fontsize": 8,
        "legend.handlelength": 1.6, "legend.columnspacing": 1.4,
        "lines.linewidth": LW, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "patch.linewidth": 0,
    })


def S(i):
    """Categorical slot i (1-based), fixed order, never cycled."""
    return T["s"][i - 1]


def save(fig, folder, name, theme):
    for ax in fig.axes:
        if ax.name == "rectilinear" and ax.get_label() != "<colorbar>" and not ax.images:
            ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    file = f"{name}.png" if theme == "light" else f"{name}.dark.png"
    fig.savefig(folder / file, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return f"{name}.png"


def source_name(a):
    return a["sources"][a["primary"]]["label"]


def title(ax, text):
    ax.set_title(text, loc="left")


def shade_season(ax, a):
    """The hot season as a quiet context band (red is kept for the danger limit)."""
    m = a["hot_season"]["months"]
    ax.axvspan(m[0] - 0.5, m[-1] + 0.5, color=T["season"], alpha=0.10 if T["bg"] == "#ffffff" else 0.07, lw=0, label="Hot season", zorder=0)


def limit_line(ax, label=True):
    ax.axhline(SAFE_LIMIT_C, color=T["critical"], lw=1.1, zorder=4,
               label=f"Danger limit {SAFE_LIMIT_C:g} °C" if label else None)


def legend_below(ax, ncol=3, handles=None, y=-0.13):
    kw = dict(loc="upper center", bbox_to_anchor=(0.5, y), ncol=ncol)
    return ax.legend(handles=handles, **kw) if handles else ax.legend(**kw)


def bars(ax, x, h, width=0.62, **kw):
    """Slim bars with a 1 pt surface-coloured gap between stacked or adjacent fills."""
    return ax.bar(x, h, width=width, edgecolor=T["bg"], linewidth=0.8, **kw)


def band_cmap():
    keys = [k for k, _ in BANDS]
    edges = [-50] + [lo for _, lo in BANDS][1:] + [80]
    return ListedColormap([BAND_COLOURS[k] for k in keys]), BoundaryNorm(edges, len(keys))


def band_colour(v):
    _, norm = band_cmap()
    keys = [k for k, _ in BANDS]
    return BAND_COLOURS[keys[min(len(keys) - 1, int(norm(v)))]]


def utci_cmap(a):
    keys = a["outdoor_stress"]["bands"]
    edges = [-50] + a["outdoor_stress"]["edges_c"] + [70]
    return ListedColormap([UTCI_COLOURS[k] for k in keys]), BoundaryNorm(edges, len(keys))


def heatmap_axes(ax):
    ax.grid(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)


def colourbar(fig, im, ax, label=None, **kw):
    cb = fig.colorbar(im, ax=ax, **kw)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=7, length=0, colors=T["muted"])
    if label:
        cb.set_label(label, fontsize=7.5, color=T["muted"])
    return cb


def polar(ax):
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_facecolor(T["bg"])
    ax.tick_params(colors=T["muted"], labelsize=8)
    ax.grid(True, color=T["grid"], lw=0.6)
    ax.spines["polar"].set_color(T["axis"])
    ax.spines["polar"].set_linewidth(0.6)


# ---------------------------------------------------------------- charts

def monthly(a, frames, folder, theme):
    """Temperature and feels-like on one °C axis; humidity in its own panel below (no twin axis)."""
    r = a["monthly"]
    x = np.arange(1, 13)
    fig, (ax, hx) = plt.subplots(2, 1, figsize=(7.5, 4.3), sharex=True, gridspec_kw={"height_ratios": [3, 1.25], "hspace": 0.32})
    shade_season(ax, a)
    ax.fill_between(x, [v["mean_daily_min_c"] for v in r], [v["mean_daily_max_c"] for v in r],
                    color=S(1), alpha=0.16, lw=0, label="Daily min to max (mean)")
    ax.plot(x, [v["mean_temp_c"] for v in r], color=S(1), label="Air temperature (mean)")
    ax.plot(x, [v["mean_heat_index_c"] for v in r], color=S(2), label="Feels like (heat index, mean)")
    ax.set_ylabel("°C")
    title(ax, f"The year, {a['years'][0]}-{a['years'][1]} ({source_name(a)})")
    shade_season(hx, a)
    hx.plot(x, [v["mean_rh_pct"] for v in r], color=S(3), marker="o", ms=3.5, mec=T["bg"], mew=1, label="Relative humidity (mean)")
    hx.set_ylim(0, 100)
    hx.set_yticks([0, 50, 100])
    hx.set_ylabel("RH %")
    hx.set_xticks(x, MONTHS)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = hx.get_legend_handles_labels()
    hx.legend(h1 + h2[1:], l1 + l2[1:], loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3)
    return save(fig, folder, "monthly", theme)


def bands(a, frames, folder, theme):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    x = np.arange(1, 13)
    bottom = np.zeros(12)
    for key, _ in BANDS:
        v = np.array([r["bands_h"][key] or 0 for r in a["monthly"]])
        bars(ax, x, v, bottom=bottom, color=BAND_COLOURS[key], label=BAND_NAMES[key])
        bottom += v
    ax.set_xticks(x, MONTHS)
    ax.set_ylabel("Hours in an average month")
    legend_below(ax)
    title(ax, "How the outdoor air feels, hour by hour (US NWS heat index bands, in the shade)")
    return save(fig, folder, "bands", theme)


def diurnal(a, frames, folder, theme):
    hi = np.array([[np.nan if v is None else v for v in row] for row in a["diurnal"]["heat_index_c"]])
    cmap, norm = band_cmap()
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.imshow(hi, aspect="auto", cmap=cmap, norm=norm, origin="upper", extent=(-0.5, 23.5, 12.5, 0.5))
    heatmap_axes(ax)
    for m in range(12):
        for h in range(0, 24, 3):
            if not np.isnan(hi[m, h]):
                ax.text(h, m + 1, f"{hi[m, h]:.0f}", ha="center", va="center", fontsize=6,
                        color="white" if hi[m, h] >= SAFE_LIMIT_C else "#101216")
    ax.set_yticks(range(1, 13), MONTHS)
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_xlabel("Hour of the day")
    legend_below(ax, handles=[Patch(color=BAND_COLOURS[k], label=BAND_NAMES[k]) for k, _ in BANDS], y=-0.2)
    title(ax, "The average day of each month: feels like (heat index, °C)")
    return save(fig, folder, "diurnal", theme)


def annual(a, frames, folder, theme):
    """Every hour of one year (the year of the hottest week), Ladybug-style: day of the year x hour."""
    f = frames["primary"]
    year = a["heatwaves"]["hottest"]["year"] if a["heatwaves"]["hottest"] else a["years"][1]
    y = f[f.index.year == year]
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="1D")
    panels = [("temp_c", "Air temperature, °C", "inferno", Normalize(20, 42)),
              ("rh", "Relative humidity, %", "cividis", Normalize(20, 100)),
              ("hi_c", "Feels like (heat index), °C", *band_cmap()),
              ("ghi_wm2", "Sunlight on the ground, W/m²", "inferno", Normalize(0, 1000)),
              ("wind_ms", "Wind speed, m/s", "viridis", Normalize(0, 8))]
    if "utci_sun_c" in y and a.get("outdoor_stress"):
        panels.append(("utci_sun_c", "Outdoor heat stress in the sun (UTCI), °C", *utci_cmap(a)))
    fig, axes = plt.subplots(len(panels), 1, figsize=(9, 1.55 * len(panels)), sharex=True)
    for ax, (col, name, cmap, norm) in zip(axes, panels):
        grid = np.full((24, len(days)), np.nan)
        if col in y:
            s = y[col].dropna()
            grid[s.index.hour, (s.index.normalize() - days[0]).days] = s.values
        im = ax.imshow(grid, aspect="auto", cmap=cmap, norm=norm, origin="lower", interpolation="nearest",
                       extent=(0, len(days), 0, 24))
        heatmap_axes(ax)
        ax.set_yticks([0, 6, 12, 18, 24], ["0", "6", "12", "18", "24"])
        ax.set_ylabel("Hour", fontsize=7)
        ax.set_title(name, loc="left", fontsize=8, pad=4)
        colourbar(fig, im, ax, pad=0.01, fraction=0.03)
    starts = [(pd.Timestamp(year, m, 1) - days[0]).days for m in range(1, 13)]
    axes[-1].set_xticks(starts, MONTHS)
    fig.suptitle(f"Every hour of {year} ({source_name(a)}; sunlight from ERA5). Colour bars show each scale.",
                 x=0.02, ha="left", fontsize=10, fontweight="bold")
    fig.tight_layout()
    return save(fig, folder, "annual", theme)


def heatwaves(a, frames, folder, theme):
    w, imd = a["heatwaves"]["weeks"], a["heatwaves"]["imd_days"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [3, 2], "wspace": 0.28})
    years = [r["year"] for r in w]
    hi = [r["mean_heat_index_c"] for r in w]
    bars(ax, years, hi, color=[band_colour(v) for v in hi])
    hottest = a["heatwaves"]["hottest"]
    for yr, v in zip(years, hi):
        if yr == hottest["year"]:
            ax.text(yr, v + 0.3, f"{v:.1f} °C", ha="center", fontsize=7.5, color=T["ink"], fontweight="bold")
    if len(years) >= 5:
        k, b = np.polyfit(years, hi, 1)
        ax.plot(years, np.polyval([k, b], years), color=T["context"], lw=1.2, ls=(0, (4, 3)),
                label=f"Trend {a['heatwaves']['trend_c_per_decade']:+.1f} °C per decade")
    limit_line(ax)
    ax.set_ylim(min(hi) - 4, max(hi) + 4)
    ax.set_ylabel("Mean feels-like over the week, °C")
    ax.set_xticks(years, [str(y) for y in years], rotation=45)
    legend_below(ax, ncol=2, y=-0.22)
    title(ax, f"Hottest week of each year ({a['hot_season']['names'][0]}-{a['hot_season']['names'][-1]})")
    if imd:
        yrs = [r["year"] for r in imd]
        bars(bx, yrs, [r["days"] - r["severe_days"] for r in imd], color=BAND_COLOURS["extreme_caution"], label="Heatwave days")
        bars(bx, yrs, [r["severe_days"] for r in imd], bottom=[r["days"] - r["severe_days"] for r in imd],
             color=BAND_COLOURS["danger"], label="Severe heatwave days")
        bx.set_xticks(yrs, [str(y)[2:] for y in yrs])
        bx.set_ylabel("Days a year")
        bx.set_ylim(0, max(r["days"] for r in imd) * 1.35 + 1)
        legend_below(bx, ncol=2, y=-0.13)
        rule = a["heatwaves"]["imd_rule"]
        title(bx, f"IMD heatwave days ({'coastal' if rule['coastal'] else 'plains'} rule)")
    else:
        bx.set_visible(False)
    return save(fig, folder, "heatwaves", theme)


def hot_nights(a, frames, folder, theme):
    n = a["hot_nights"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"wspace": 0.25})
    yrs = sorted(n["by_year"])
    bars(ax, yrs, [n["by_year"][y] for y in yrs], color=S(2))
    ax.set_xticks(yrs, [str(y)[2:] for y in yrs])
    ax.set_ylabel("Nights a year")
    title(ax, f"Nights that stay ≥ {n['threshold_c']:g} °C, per year")
    shade_season(bx, a)
    bars(bx, range(1, 13), n["by_month_mean"], color=S(2))
    bx.set_xticks(range(1, 13), [m[0] for m in MONTHS])
    bx.legend(loc="upper left")
    title(bx, "When they happen, average month")
    return save(fig, folder, "hot_nights", theme)


def wind(a, frames, folder, theme):
    roses = [("Hot season, day (08-18 h)", a["wind"]["hot_season_day"]),
             ("Hot season, evening and night (20-06 h)", a["wind"]["hot_season_night"]),
             ("Whole year", a["wind"]["year"])]
    fig = plt.figure(figsize=(12, 4))
    colours = T["wind"]                         # wind speed is a magnitude: one hue, light to dark
    for i, (name, r) in enumerate(roses):
        ax = fig.add_subplot(1, 3, i + 1, projection="polar")
        polar(ax)
        if not r:
            ax.set_title(f"{name}\nno wind data", fontsize=9)
            continue
        share = np.array(r["share"]) * 100
        theta = np.radians(np.arange(16) * 22.5)
        bottom = np.zeros(16)
        bins = r["speed_bins_ms"]
        labels = [f"{bins[j]:g}-{bins[j + 1]:g} m/s" for j in range(len(bins) - 1)] + [f"> {bins[-1]:g} m/s"]
        for j in range(share.shape[1]):
            ax.bar(theta, share[:, j], width=np.radians(19), bottom=bottom, color=colours[min(j, len(colours) - 1)],
                   edgecolor=T["bg"], lw=0.6, label=labels[j])
            bottom += share[:, j]
        ax.set_xticks(theta[::2], r["sectors"][::2])
        ax.set_yticklabels([])
        ax.set_title(f"{name}\ncalm {100 * r['calm_share']:.0f} % of hours", fontsize=9, fontweight="bold")
        if i == 2:
            leg = ax.legend(loc="center left", bbox_to_anchor=(1.1, 0.5), title="Wind speed")
            leg.get_title().set_color(T["muted"])
            leg.get_title().set_fontsize(8)
    fig.suptitle(f"Where the wind comes from ({source_name(a)}), share of hours %", x=0.02, y=1.06, ha="left",
                 fontsize=10, fontweight="bold")
    return save(fig, folder, "wind", theme)


def sun(a, frames, folder, theme):
    fig = plt.figure(figsize=(15, 4.6))
    fig.subplots_adjust(wspace=0.55)
    ax = fig.add_subplot(1, 3, 1, projection="polar")
    polar(ax)
    style = {"Jun": "-", "May": "-", "Mar": (0, (4, 3)), "Sep": (0, (1, 2)), "Dec": "-"}
    names = {"Jun": "21 June", "May": "21 May", "Mar": "21 March", "Sep": "21 September", "Dec": "21 December"}
    norm = Normalize(22, 40)
    sc = None
    for m, p in a["sun"]["path"].items():
        az, zen = np.radians(p["azimuth_deg"]), 90 - np.array(p["altitude_deg"], float)
        ax.plot(az, zen, color=T["context"], ls=style.get(m, "-"), lw=1, label=names.get(m, m))
        temps = a["diurnal"]["temp_c"][MONTHS.index(m)]
        c = [temps[int(t[:2]) % 24] for t in p["time"]]
        sc = ax.scatter(az, zen, c=c, cmap="inferno", norm=norm, s=12, zorder=3, edgecolors=T["bg"], linewidths=0.4)
    ax.set_rlim(0, 90)
    ax.set_yticks([0, 30, 60, 90], ["90°", "60°", "30°", "0°"], fontsize=7)
    ax.set_xticks(np.radians([0, 90, 180, 270]), ["N", "E", "S", "W"])
    ax.legend(loc="upper left", bbox_to_anchor=(0.92, 1.12), fontsize=7)
    colourbar(fig, sc, ax, "Mean air temperature at that hour, °C", pad=0.1, fraction=0.035, location="left")
    ax.set_title("Sun path, coloured by the air temperature", fontsize=9, pad=16, fontweight="bold")

    rx = fig.add_subplot(1, 3, 2, projection="polar")
    polar(rx)
    rose = a["sunlight"]["rose_kwh_m2_day"]
    theta = np.radians(np.arange(16) * 22.5)
    rx.bar(theta, rose["hot_season"], width=np.radians(19), color=S(4), edgecolor=T["bg"], lw=0.6,
           label="Sun on a wall facing that way")
    rx.set_xticks(theta[::2], rose["directions"][::2])
    rx.tick_params(axis="y", labelsize=6)
    rx.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06))
    rx.set_title("Sunlight on walls by direction\nkWh/m² per day, hot season", fontsize=9, pad=12, fontweight="bold")

    bx = fig.add_subplot(1, 3, 3)
    bx.grid(True, axis="x")
    bx.grid(False, axis="y")
    bx.spines["left"].set_visible(True)
    bx.spines["bottom"].set_visible(False)
    bx.tick_params(axis="y", length=0)
    s = a["sunlight"]["hot_season_kwh_m2_day"]
    order = ["roof", "east", "west", "south", "north"]
    bx.barh(order[::-1], [s[k] for k in order[::-1]], height=0.55, color=S(4))    # one measure, one colour
    for i, k in enumerate(order[::-1]):
        bx.text(s[k] + 0.05, i, f"{s[k]:.1f}", va="center", fontsize=8, color=T["ink"])
    bx.set_xlabel("Sunlight reaching the surface,\nkWh per m² per day, hot season")
    bx.set_title(f"Roof and the four walls ({a['sunlight'].get('split', '')})", loc="left", fontsize=9)
    return save(fig, folder, "sun", theme)


def stacked_months(ax, rows, keys, colours, names, x, width=0.62, label=True):
    bottom = np.zeros(12)
    for k in keys:
        v = np.array([100 * m[k] for m in rows])
        bars(ax, x, v, width=width, bottom=bottom, color=colours[k], label=names[k] if label else None)
        bottom += v


def comfort(a, frames, folder, theme):
    c = a["comfort"]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    stacked_months(ax, c["by_month"], c["classes"], COMFORT_COLOURS, COMFORT_NAMES, np.arange(1, 13))
    ax.set_xticks(np.arange(1, 13), MONTHS)
    ax.set_ylabel("Share of hours %")
    ax.set_ylim(0, 100)
    legend_below(ax)
    title(ax, "What outdoor air in the shade would need (ASHRAE 55 adaptive, 80 % acceptability)")
    return save(fig, folder, "comfort", theme)


def outdoor(a, frames, folder, theme):
    o = a.get("outdoor_stress")
    if not o:
        return None
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    x = np.arange(1, 13)
    stacked_months(ax, o["shade"]["by_month"], o["bands"], UTCI_COLOURS, UTCI_NAMES, x - 0.2, width=0.36)
    stacked_months(ax, o["sun"]["by_month"], o["bands"], UTCI_COLOURS, UTCI_NAMES, x + 0.2, width=0.36, label=False)
    ax.set_xticks(x, MONTHS)
    for xi in x:
        ax.text(xi - 0.2, 101, "shade", ha="center", fontsize=5, color=T["muted"], rotation=90, va="bottom")
        ax.text(xi + 0.2, 101, "sun", ha="center", fontsize=5, color=T["muted"], rotation=90, va="bottom")
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("Share of hours %")
    legend_below(ax)
    title(ax, "Outdoor heat stress (UTCI): left bar in the shade, right bar in full sun")
    return save(fig, folder, "outdoor", theme)


def rain(a, frames, folder, theme):
    """Rain, cloud and cooling degree days: three measures, three panels (no twin axis)."""
    r, dd = a.get("rain"), a.get("degree_days")
    cloud = bool(r and r.get("cloud_pct"))
    widths = ([1] if r else []) + ([0.8] if cloud else []) + ([1.2] if dd else [])
    fig, axes = plt.subplots(1, max(len(widths), 1), figsize=(10.5 if len(widths) == 3 else 9, 3.3),
                             gridspec_kw={"width_ratios": widths or [1], "wspace": 0.3}, squeeze=False)
    axes = list(axes[0])
    x = np.arange(1, 13)
    letters = [m[0] for m in MONTHS]
    if r:
        ax = axes.pop(0)
        bars(ax, x, r["rain_mm"], color=S(1))
        ax.set_ylabel("mm per month")
        ax.set_xticks(x, letters)
        title(ax, f"Rain, {r['annual_rain_mm']:,} mm a year (ERA5)")
    if cloud:
        cx = axes.pop(0)
        cx.plot(x, r["cloud_pct"], color=T["context"], marker="o", ms=3.5, mec=T["bg"], mew=1)
        cx.set_ylim(0, 100)
        cx.set_ylabel("% of the sky")
        cx.set_xticks(x, letters)
        title(cx, "Cloud cover (ERA5)")
    if dd:
        bx = axes.pop(0)
        for i, (base, v) in enumerate(dd.items()):
            bars(bx, x + (i - 0.5) * 0.38, v["by_month"], width=0.36, color=S(i + 1),
                 label=f"Base {base} °C: {v['per_year']:,} a year")
        bx.set_xticks(x, letters)
        bx.set_ylabel("Cooling degree days (°C·day)")
        legend_below(bx, ncol=1, y=-0.13)
        title(bx, "Cooling degree days, average month")
    return save(fig, folder, "rain", theme)


def humidity_ratio(t, rh, p=101325.0):
    """g of water per kg of dry air."""
    pv = rh / 100 * 610.94 * np.exp(17.625 * t / (t + 243.04))
    return 1000 * 0.622 * pv / (p - pv)


def psychro(a, frames, folder, theme):
    f = frames["primary"]
    h = f[f.index.month.isin(a["hot_season"]["months"])][["temp_c", "rh"]].dropna()
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    ax.grid(False)
    ax.spines["left"].set_visible(True)
    t = np.linspace(15, 45, 121)
    for rh in range(10, 101, 10):
        ax.plot(t, humidity_ratio(t, rh), color=T["line"] if rh < 100 else T["axis"], lw=0.6 if rh < 100 else 1.1, zorder=1)
        y = humidity_ratio(44.0, rh)
        if rh in (20, 40, 60) and y < 29:
            ax.text(44.0, y + 0.4, f"{rh} %", fontsize=6, color=T["muted"], ha="right")
    rhs = np.linspace(5, 100, 96)
    grid = np.linspace(15, 50, 701)
    for lim, col, lab in ((32, T["serious"], "Feels like 32 °C (extreme caution)"),
                          (SAFE_LIMIT_C, T["critical"], f"Feels like {SAFE_LIMIT_C:g} °C (danger)"),
                          (54, T["extreme"], "Feels like 54 °C (extreme danger)")):
        ts = []
        for rh in rhs:
            hi = heat_index_c(grid, np.full_like(grid, rh))
            i = np.argmax(hi >= lim)
            ts.append(grid[i] if hi[i] >= lim else np.nan)
        ts = np.array(ts)
        ax.plot(ts, humidity_ratio(ts, rhs), color=col, label=lab, zorder=3)
    hb = ax.hexbin(h["temp_c"], humidity_ratio(h["temp_c"].values, h["rh"].values), gridsize=40,
                   cmap="Greys" if theme == "light" else "Greys_r", mincnt=1, extent=(15, 45, 0, 30), zorder=2,
                   alpha=0.9, linewidths=0.2, edgecolors=T["bg"])
    colourbar(fig, hb, ax, "Hours (hot season, all years)", pad=0.01)
    ax.set_xlim(15, 45)
    ax.set_ylim(0, 30)
    ax.set_xlabel("Air temperature °C")
    ax.set_ylabel("Water in the air, g/kg")
    ax.legend(loc="upper left")
    title(ax, f"Psychrometric chart: every hot-season hour ({source_name(a)}); thin lines = 10-100 % RH")
    return save(fig, folder, "psychro", theme)


def sources(a, frames, folder, theme):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"wspace": 0.22})
    hours = np.arange(24)
    for i, (key, s) in enumerate(a["sources"].items()):
        hs = s["hot_season"]
        kw = dict(color=S(min(i + 1, 8)), label=f"{s['label']} ({s['kind'].lower()})")
        t = np.array([np.nan if v is None else v for v in hs["by_hour_temp_c"]])
        hi = np.array([np.nan if v is None else v for v in hs["by_hour_heat_index_c"]])
        if s.get("synoptic_only"):
            for x, v in ((ax, t), (bx, hi)):
                x.plot(hours, v, ls="none", marker="o", ms=5, mec=T["bg"], mew=1, **kw)
        else:
            style = dict(lw=LW + 0.6 if key == a["primary"] else LW - 0.3,
                         ls=(0, (4, 3)) if s["kind"] == "Typical year" else "-")
            ax.plot(hours, t, **style, **kw)
            bx.plot(hours, hi, **style, **kw)
    for x, name in ((ax, "Air temperature"), (bx, "Feels like (heat index)")):
        x.set_xticks(range(0, 24, 3), [f"{h:02d}" for h in range(0, 24, 3)])
        x.set_xlabel("Hour of the day")
        x.set_ylabel("°C")
        title(x, f"{name}, average hot-season day")
    limit_line(bx)
    bx.legend(loc="upper center", bbox_to_anchor=(-0.12, -0.2), ncol=3)
    return save(fig, folder, "sources", theme)


def future(a, frames, folder, theme):
    fu = a.get("future") or {}
    if not fu.get("periods"):
        return None
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [2, 3], "wspace": 0.28})
    names = ["Today (recorded)"] + [f"{p}" for p in fu["periods"]]
    vals = [fu["today"]["mean_heat_index_c"]] + [v["week"]["mean_heat_index_c"] for v in fu["periods"].values()]
    bars(ax, names, vals, width=0.5, color=[band_colour(v) for v in vals])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.2, f"{v:.1f}", ha="center", fontsize=8, color=T["ink"])
    limit_line(ax)
    ax.set_ylim(min(vals) - 6, max(vals) + 2)
    ax.set_ylabel("Mean feels-like over the week, °C")
    ax.legend(loc="lower right")
    w = fu["week"]
    ax.set_title(f"The same heatwave week ({w[0]} to {w[1]}) in a warmer climate", loc="left", fontsize=9)
    x = np.arange(1, 13)
    for i, (p, v) in enumerate(fu["periods"].items()):
        r = v["hot_season_warming_c"]
        bx.plot(x, v["by_month"]["dt"], color=S(i + 1), marker="o", ms=3.5, mec=T["bg"], mew=1,
                label=f"{v['years'][0]}-{v['years'][1]}: hot season +{r['mean']:.2f} °C (models {r['min']:+.2f} to {r['max']:+.2f})")
    bx.axhline(0, color=T["axis"], lw=0.8)
    bx.set_xticks(x, [m[0] for m in MONTHS])
    bx.set_ylabel("Warming against 2015-2024, °C")
    bx.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12))
    bx.set_title(f"Monthly warming, mean of {len(next(iter(fu['periods'].values()))['models'])} CMIP6 models (SSP5-8.5)",
                 loc="left", fontsize=9)
    return save(fig, folder, "future", theme)


CHARTS = {"monthly": monthly, "bands": bands, "diurnal": diurnal, "annual": annual, "heatwaves": heatwaves,
          "hot_nights": hot_nights, "wind": wind, "sun": sun, "comfort": comfort, "outdoor": outdoor,
          "rain": rain, "psychro": psychro, "sources": sources, "future": future}


def all_charts(a, frames, folder):
    """{chart key: light file name}; the dark copy has the same name ending .dark.png."""
    out = {}
    for theme in ("light", "dark"):
        set_theme(theme)
        for key, draw in CHARTS.items():
            name = draw(a, frames, folder, theme)
            if name:
                out[key] = name
    set_theme("light")
    return out


set_theme("light")
