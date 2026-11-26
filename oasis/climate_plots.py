"""Charts for the Climate tab (oasis/climate.py). Every chart has a legend or a colour bar.

Each chart is drawn twice, for the tool's light and dark theme: <name>.png and <name>.dark.png.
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
BLUE, AMBER, RED, GREEN = "#3b7ea1", "#e9a23b", "#c8452d", "#8db596"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# The tool's own colours (frontend/style.css tokens --card, --fg, --muted-fg, --border)
THEMES = {
    "light": {"bg": "#ffffff", "ink": "#101216", "muted": "#6a7280", "grid": "#d9dde3", "line": "#d8dde3", "neutral": "#8a8173"},
    "dark": {"bg": "#15181d", "ink": "#eceef1", "muted": "#8c95a3", "grid": "#2b313a", "line": "#333a45", "neutral": "#9a9284"},
}
T = dict(THEMES["light"])


def set_theme(name):
    T.update(THEMES[name])
    plt.rcParams.update({
        "font.family": "sans-serif", "font.size": 9, "figure.dpi": 150,
        "figure.facecolor": T["bg"], "axes.facecolor": T["bg"], "savefig.facecolor": T["bg"],
        "text.color": T["ink"], "axes.labelcolor": T["ink"], "axes.titlecolor": T["ink"],
        "axes.edgecolor": T["muted"], "xtick.color": T["muted"], "ytick.color": T["muted"],
        "grid.color": T["grid"], "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "legend.labelcolor": T["ink"],
    })


def save(fig, folder, name, theme):
    file = f"{name}.png" if theme == "light" else f"{name}.dark.png"
    fig.savefig(folder / file, bbox_inches="tight")
    plt.close(fig)
    return f"{name}.png"


def source_name(a):
    return a["sources"][a["primary"]]["label"]


def shade_season(ax, a):
    m = a["hot_season"]["months"]
    ax.axvspan(m[0] - 0.5, m[-1] + 0.5, color=RED, alpha=0.08, lw=0, label="Hot season")


def legend_below(ax, ncol=3):
    return ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=ncol, fontsize=8)


def band_cmap():
    keys = [k for k, _ in BANDS]
    edges = [-50] + [lo for _, lo in BANDS][1:] + [80]
    return ListedColormap([BAND_COLOURS[k] for k in keys]), BoundaryNorm(edges, len(keys))


def utci_cmap(a):
    keys = a["outdoor_stress"]["bands"]
    edges = [-50] + a["outdoor_stress"]["edges_c"] + [70]
    return ListedColormap([UTCI_COLOURS[k] for k in keys]), BoundaryNorm(edges, len(keys))


def polar(ax):
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_facecolor(T["bg"])
    ax.tick_params(colors=T["muted"])
    ax.grid(color=T["grid"])
    ax.spines["polar"].set_color(T["muted"])


# ---------------------------------------------------------------- charts

def monthly(a, frames, folder, theme):
    r = a["monthly"]
    x = np.arange(1, 13)
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    shade_season(ax, a)
    ax.fill_between(x, [v["mean_daily_min_c"] for v in r], [v["mean_daily_max_c"] for v in r],
                    color=AMBER, alpha=0.25, lw=0, label="Daily min to max (mean)")
    ax.plot(x, [v["mean_temp_c"] for v in r], color=AMBER, lw=2, label="Air temperature (mean)")
    ax.plot(x, [v["mean_heat_index_c"] for v in r], color=RED, lw=2, ls="--", label="Feels like (heat index, mean)")
    ax.set_ylabel("°C")
    ax.set_xticks(x, MONTHS)
    ax2 = ax.twinx()
    ax2.plot(x, [v["mean_rh_pct"] for v in r], color=BLUE, lw=1.5, marker="o", ms=3, label="Relative humidity (mean)")
    ax2.set_ylabel("Relative humidity %", color=BLUE)
    ax2.set_ylim(0, 100)
    ax2.spines["right"].set_visible(True)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8)
    ax.set_title(f"The year, {a['years'][0]}-{a['years'][1]} ({source_name(a)})", loc="left")
    return save(fig, folder, "monthly", theme)


def bands(a, frames, folder, theme):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    x = np.arange(1, 13)
    bottom = np.zeros(12)
    for key, _ in BANDS:
        v = np.array([r["bands_h"][key] or 0 for r in a["monthly"]])
        ax.bar(x, v, bottom=bottom, color=BAND_COLOURS[key], width=0.75, label=BAND_NAMES[key], edgecolor=T["bg"], lw=0.5)
        bottom += v
    ax.set_xticks(x, MONTHS)
    ax.set_ylabel("Hours in an average month")
    legend_below(ax)
    ax.set_title("How the outdoor air feels, hour by hour (US NWS heat index bands, in the shade)", loc="left")
    return save(fig, folder, "bands", theme)


def diurnal(a, frames, folder, theme):
    hi = np.array([[np.nan if v is None else v for v in row] for row in a["diurnal"]["heat_index_c"]])
    cmap, norm = band_cmap()
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.imshow(hi, aspect="auto", cmap=cmap, norm=norm, origin="upper", extent=(-0.5, 23.5, 12.5, 0.5))
    for m in range(12):
        for h in range(0, 24, 3):
            if not np.isnan(hi[m, h]):
                ax.text(h, m + 1, f"{hi[m, h]:.0f}", ha="center", va="center", fontsize=6,
                        color="white" if hi[m, h] >= SAFE_LIMIT_C else "#101216")
    ax.set_yticks(range(1, 13), MONTHS)
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_xlabel("Hour of the day")
    ax.legend(handles=[Patch(color=BAND_COLOURS[k], label=BAND_NAMES[k]) for k, _ in BANDS],
              loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8)
    ax.set_title("The average day of each month: feels like (heat index, °C)", loc="left")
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
    for ax, (col, title, cmap, norm) in zip(axes, panels):
        grid = np.full((24, len(days)), np.nan)
        if col in y:
            s = y[col].dropna()
            grid[s.index.hour, (s.index.normalize() - days[0]).days] = s.values
        im = ax.imshow(grid, aspect="auto", cmap=cmap, norm=norm, origin="lower", interpolation="nearest",
                       extent=(0, len(days), 0, 24))
        ax.set_yticks([0, 6, 12, 18, 24], ["0", "6", "12", "18", "24"])
        ax.set_ylabel("Hour", fontsize=7)
        ax.set_title(title, loc="left", fontsize=8)
        cb = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.03)
        cb.ax.tick_params(labelsize=6)
    starts = [(pd.Timestamp(year, m, 1) - days[0]).days for m in range(1, 13)]
    axes[-1].set_xticks(starts, MONTHS)
    fig.suptitle(f"Every hour of {year} ({source_name(a)}; sunlight from ERA5). Colour bars show each scale.",
                 x=0.02, ha="left", fontsize=10)
    fig.tight_layout()
    return save(fig, folder, "annual", theme)


def heatwaves(a, frames, folder, theme):
    w, imd = a["heatwaves"]["weeks"], a["heatwaves"]["imd_days"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [3, 2]})
    years = [r["year"] for r in w]
    hi = [r["mean_heat_index_c"] for r in w]
    _, norm = band_cmap()
    keys = [k for k, _ in BANDS]
    ax.bar(years, hi, color=[BAND_COLOURS[keys[min(len(keys) - 1, int(norm(v)))]] for v in hi], edgecolor=T["bg"])
    hottest = a["heatwaves"]["hottest"]
    for yr, v in zip(years, hi):
        ax.text(yr, v + 0.3, f"{v:.1f}", ha="center", fontsize=7, fontweight="bold" if yr == hottest["year"] else None)
    if len(years) >= 5:
        k, b = np.polyfit(years, hi, 1)
        ax.plot(years, np.polyval([k, b], years), color=T["ink"], lw=1, ls="--",
                label=f"Trend {a['heatwaves']['trend_c_per_decade']:+.1f} °C per decade")
    ax.axhline(SAFE_LIMIT_C, color=RED, lw=0.8, ls=":", label=f"Danger limit {SAFE_LIMIT_C:g} °C")
    ax.set_ylim(min(hi) - 4, max(hi) + 4)
    ax.set_ylabel("Mean feels-like over the week, °C")
    ax.set_xticks(years, [str(y) for y in years], rotation=45)
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    ax.set_title(f"Hottest week of each year ({a['hot_season']['names'][0]}-{a['hot_season']['names'][-1]})", loc="left")
    if imd:
        bx.bar([r["year"] for r in imd], [r["days"] - r["severe_days"] for r in imd], color=AMBER, label="Heatwave days")
        bx.bar([r["year"] for r in imd], [r["severe_days"] for r in imd],
               bottom=[r["days"] - r["severe_days"] for r in imd], color=RED, label="Severe heatwave days")
        bx.set_xticks([r["year"] for r in imd], [str(r["year"])[2:] for r in imd])
        bx.set_ylabel("Days a year")
        bx.set_ylim(0, max(r["days"] for r in imd) * 1.35 + 1)
        bx.legend(fontsize=8, loc="upper right")
        rule = a["heatwaves"]["imd_rule"]
        bx.set_title(f"IMD heatwave days ({'coastal' if rule['coastal'] else 'plains'} rule)", loc="left")
    return save(fig, folder, "heatwaves", theme)


def hot_nights(a, frames, folder, theme):
    n = a["hot_nights"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.2))
    yrs = sorted(n["by_year"])
    ax.bar(yrs, [n["by_year"][y] for y in yrs], color=RED, label=f"Nights that stay ≥ {n['threshold_c']:g} °C")
    ax.set_xticks(yrs, [str(y)[2:] for y in yrs])
    ax.set_ylabel("Nights a year")
    ax.legend(fontsize=8)
    ax.set_title("Hot nights per year", loc="left")
    shade_season(bx, a)
    bx.bar(range(1, 13), n["by_month_mean"], color=RED, label="Hot nights, average month")
    bx.set_xticks(range(1, 13), [m[0] for m in MONTHS])
    bx.legend(fontsize=8)
    bx.set_title("When they happen", loc="left")
    return save(fig, folder, "hot_nights", theme)


def wind(a, frames, folder, theme):
    roses = [("Hot season, day (08-18 h)", a["wind"]["hot_season_day"]),
             ("Hot season, evening and night (20-06 h)", a["wind"]["hot_season_night"]),
             ("Whole year", a["wind"]["year"])]
    fig = plt.figure(figsize=(12, 4))
    colours = ["#f1d27a", AMBER, RED, "#4f1515"]
    for i, (title, r) in enumerate(roses):
        ax = fig.add_subplot(1, 3, i + 1, projection="polar")
        polar(ax)
        if not r:
            ax.set_title(f"{title}\nno wind data")
            continue
        share = np.array(r["share"]) * 100
        theta = np.radians(np.arange(16) * 22.5)
        bottom = np.zeros(16)
        bins = r["speed_bins_ms"]
        labels = [f"{bins[j]:g}-{bins[j + 1]:g} m/s" for j in range(len(bins) - 1)] + [f"> {bins[-1]:g} m/s"]
        for j in range(share.shape[1]):
            ax.bar(theta, share[:, j], width=np.radians(20), bottom=bottom, color=colours[j], edgecolor=T["bg"], lw=0.4,
                   label=labels[j])
            bottom += share[:, j]
        ax.set_xticks(theta[::2], r["sectors"][::2])
        ax.set_yticklabels([])
        ax.set_title(f"{title}\ncalm {100 * r['calm_share']:.0f} % of hours", fontsize=9)
        if i == 2:
            ax.legend(loc="center left", bbox_to_anchor=(1.1, 0.5), fontsize=8, title="Wind speed")
    fig.suptitle(f"Where the wind comes from ({source_name(a)}), share of hours %", x=0.02, y=1.06, ha="left", fontsize=10)
    return save(fig, folder, "wind", theme)


def sun(a, frames, folder, theme):
    fig = plt.figure(figsize=(15, 4.6))
    fig.subplots_adjust(wspace=0.55)
    ax = fig.add_subplot(1, 3, 1, projection="polar")
    polar(ax)
    style = {"Jun": "-", "May": "-", "Mar": "--", "Sep": ":", "Dec": "-"}
    names = {"Jun": "21 June", "May": "21 May", "Mar": "21 March", "Sep": "21 September", "Dec": "21 December"}
    norm = Normalize(22, 40)
    sc = None
    for m, p in a["sun"]["path"].items():
        az, zen = np.radians(p["azimuth_deg"]), 90 - np.array(p["altitude_deg"], float)
        ax.plot(az, zen, color=T["neutral"], ls=style.get(m, "-"), lw=1, label=names.get(m, m))
        temps = a["diurnal"]["temp_c"][MONTHS.index(m)]
        c = [temps[int(t[:2]) % 24] for t in p["time"]]
        sc = ax.scatter(az, zen, c=c, cmap="inferno", norm=norm, s=10, zorder=3)
    ax.set_rlim(0, 90)
    ax.set_yticks([0, 30, 60, 90], ["90°", "60°", "30°", "0°"], fontsize=7)
    ax.set_xticks(np.radians([0, 90, 180, 270]), ["N", "E", "S", "W"])
    ax.legend(loc="upper left", bbox_to_anchor=(0.92, 1.12), fontsize=7)
    cb = fig.colorbar(sc, ax=ax, pad=0.1, fraction=0.035, location="left")
    cb.set_label("Mean air temperature at that hour, °C", fontsize=7)
    ax.set_title("Sun path, coloured by the air temperature", fontsize=9, pad=16)

    rx = fig.add_subplot(1, 3, 2, projection="polar")
    polar(rx)
    rose = a["sunlight"]["rose_kwh_m2_day"]
    theta = np.radians(np.arange(16) * 22.5)
    rx.bar(theta, rose["hot_season"], width=np.radians(20), color=AMBER, edgecolor=T["bg"],
           label="Sun on a wall facing that way")
    rx.set_xticks(theta[::2], rose["directions"][::2])
    rx.tick_params(axis="y", labelsize=6)
    rx.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), fontsize=8)
    rx.set_title("Sunlight on walls by direction\nkWh/m² per day, hot season", fontsize=9, pad=12)

    bx = fig.add_subplot(1, 3, 3)
    s = a["sunlight"]["hot_season_kwh_m2_day"]
    order = ["roof", "east", "west", "south", "north"]
    bx.barh(order[::-1], [s[k] for k in order[::-1]], color=[BLUE, T["neutral"], AMBER, AMBER, RED])
    for i, k in enumerate(order[::-1]):
        bx.text(s[k] + 0.05, i, f"{s[k]:.1f}", va="center", fontsize=8)
    bx.set_xlabel("Sunlight reaching the surface,\nkWh per m² per day, hot season")
    bx.set_title(f"Roof and the four walls ({a['sunlight'].get('split', '')})", loc="left", fontsize=9)
    return save(fig, folder, "sun", theme)


def stacked_months(ax, rows, keys, colours, names, x, width=0.75, label=True):
    bottom = np.zeros(12)
    for k in keys:
        v = np.array([100 * m[k] for m in rows])
        ax.bar(x, v, bottom=bottom, color=colours[k], width=width, label=names[k] if label else None,
               edgecolor=T["bg"], lw=0.5)
        bottom += v


def comfort(a, frames, folder, theme):
    c = a["comfort"]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    stacked_months(ax, c["by_month"], c["classes"], COMFORT_COLOURS, COMFORT_NAMES, np.arange(1, 13))
    ax.set_xticks(np.arange(1, 13), MONTHS)
    ax.set_ylabel("Share of hours %")
    ax.set_ylim(0, 100)
    legend_below(ax)
    ax.set_title("What outdoor air in the shade would need (ASHRAE 55 adaptive, 80 % acceptability)", loc="left")
    return save(fig, folder, "comfort", theme)


def outdoor(a, frames, folder, theme):
    o = a.get("outdoor_stress")
    if not o:
        return None
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    x = np.arange(1, 13)
    stacked_months(ax, o["shade"]["by_month"], o["bands"], UTCI_COLOURS, UTCI_NAMES, x - 0.2, width=0.38)
    stacked_months(ax, o["sun"]["by_month"], o["bands"], UTCI_COLOURS, UTCI_NAMES, x + 0.2, width=0.38, label=False)
    ax.set_xticks(x, MONTHS)
    for xi in x:
        ax.text(xi - 0.2, 101, "shade", ha="center", fontsize=5, color=T["muted"], rotation=90, va="bottom")
        ax.text(xi + 0.2, 101, "sun", ha="center", fontsize=5, color=T["muted"], rotation=90, va="bottom")
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("Share of hours %")
    legend_below(ax)
    ax.set_title("Outdoor heat stress (UTCI): left bar in the shade, right bar in full sun", loc="left")
    return save(fig, folder, "outdoor", theme)


def rain(a, frames, folder, theme):
    r, dd = a.get("rain"), a.get("degree_days")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.3))
    x = np.arange(1, 13)
    if r:
        ax.bar(x, r["rain_mm"], color=BLUE, label=f"Rain, mm (year: {r['annual_rain_mm']} mm)")
        ax.set_ylabel("mm per month")
        handles, labels = ax.get_legend_handles_labels()
        if r.get("cloud_pct"):
            a2 = ax.twinx()
            a2.plot(x, r["cloud_pct"], color=T["neutral"], marker="o", ms=3, label="Cloud cover, %")
            a2.set_ylim(0, 100)
            a2.spines["right"].set_visible(True)
            h2, l2 = a2.get_legend_handles_labels()
            handles, labels = handles + h2, labels + l2
        ax.legend(handles, labels, loc="upper left", fontsize=8)
        ax.set_xticks(x, [m[0] for m in MONTHS])
        ax.set_title("Rain and cloud (ERA5)", loc="left")
    if dd:
        for i, (base, v) in enumerate(dd.items()):
            bx.bar(x + (i - 0.5) * 0.38, v["by_month"], width=0.38, color=[AMBER, RED][i % 2],
                   label=f"Base {base} °C: {v['per_year']:,} a year")
        bx.set_xticks(x, [m[0] for m in MONTHS])
        bx.set_ylabel("Cooling degree days (°C·day)")
        bx.legend(fontsize=8)
        bx.set_title("Cooling degree days, average month", loc="left")
    return save(fig, folder, "rain", theme)


def humidity_ratio(t, rh, p=101325.0):
    """g of water per kg of dry air."""
    pv = rh / 100 * 610.94 * np.exp(17.625 * t / (t + 243.04))
    return 1000 * 0.622 * pv / (p - pv)


def psychro(a, frames, folder, theme):
    f = frames["primary"]
    h = f[f.index.month.isin(a["hot_season"]["months"])][["temp_c", "rh"]].dropna()
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    t = np.linspace(15, 45, 121)
    for rh in range(10, 101, 10):
        ax.plot(t, humidity_ratio(t, rh), color=T["line"] if rh < 100 else T["muted"], lw=0.7 if rh < 100 else 1.2, zorder=1)
        y = humidity_ratio(44.0, rh)
        if rh in (20, 40, 60) and y < 29:
            ax.text(44.0, y + 0.4, f"{rh} %", fontsize=6, color=T["muted"], ha="right")
    rhs = np.linspace(5, 100, 96)
    grid = np.linspace(15, 50, 701)
    for lim, col, lab in ((32, AMBER, "Feels like 32 °C (extreme caution)"),
                          (SAFE_LIMIT_C, RED, f"Feels like {SAFE_LIMIT_C:g} °C (danger)"),
                          (54, "#7a2020", "Feels like 54 °C (extreme danger)")):
        ts = []
        for rh in rhs:
            hi = heat_index_c(grid, np.full_like(grid, rh))
            i = np.argmax(hi >= lim)
            ts.append(grid[i] if hi[i] >= lim else np.nan)
        ts = np.array(ts)
        ax.plot(ts, humidity_ratio(ts, rhs), color=col, lw=1.8, label=lab, zorder=3)
    hb = ax.hexbin(h["temp_c"], humidity_ratio(h["temp_c"].values, h["rh"].values), gridsize=40,
                   cmap="Greys" if theme == "light" else "Greys_r", mincnt=1, extent=(15, 45, 0, 30), zorder=2, alpha=0.9)
    cb = fig.colorbar(hb, ax=ax, pad=0.01)
    cb.set_label("Hours (hot season, all years)")
    ax.set_xlim(15, 45)
    ax.set_ylim(0, 30)
    ax.set_xlabel("Air temperature °C")
    ax.set_ylabel("Water in the air, g/kg")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title(f"Psychrometric chart: every hot-season hour ({source_name(a)}); thin lines = 10-100 % RH", loc="left")
    return save(fig, folder, "psychro", theme)


def sources(a, frames, folder, theme):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4))
    hours = np.arange(24)
    colours = [T["ink"], RED, BLUE, T["neutral"], GREEN]
    for i, (key, s) in enumerate(a["sources"].items()):
        hs = s["hot_season"]
        kw = dict(color=colours[i % len(colours)], label=f"{s['label']} ({s['kind'].lower()})")
        t = np.array([np.nan if v is None else v for v in hs["by_hour_temp_c"]])
        hi = np.array([np.nan if v is None else v for v in hs["by_hour_heat_index_c"]])
        if s.get("synoptic_only"):
            for x, v in ((ax, t), (bx, hi)):
                x.plot(hours, v, ls="none", marker="o", ms=5, **kw)
        else:
            style = dict(lw=2 if key == a["primary"] else 1.3, ls="--" if s["kind"] == "Typical year" else "-")
            ax.plot(hours, t, **style, **kw)
            bx.plot(hours, hi, **style, **kw)
    for x, title in ((ax, "Air temperature"), (bx, "Feels like (heat index)")):
        x.set_xticks(range(0, 24, 3), [f"{h:02d}" for h in range(0, 24, 3)])
        x.set_xlabel("Hour of the day")
        x.set_ylabel("°C")
        x.set_title(f"{title}, average hot-season day", loc="left")
    bx.axhline(SAFE_LIMIT_C, color=RED, lw=0.8, ls=":", label=f"Danger limit {SAFE_LIMIT_C:g} °C")
    bx.legend(loc="upper center", bbox_to_anchor=(-0.15, -0.2), ncol=3, fontsize=8)
    return save(fig, folder, "sources", theme)


def future(a, frames, folder, theme):
    fu = a.get("future") or {}
    if not fu.get("periods"):
        return None
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [2, 3]})
    names = ["Today (recorded)"] + [f"{p}" for p in fu["periods"]]
    vals = [fu["today"]["mean_heat_index_c"]] + [v["week"]["mean_heat_index_c"] for v in fu["periods"].values()]
    _, norm = band_cmap()
    keys = [k for k, _ in BANDS]
    ax.bar(names, vals, color=[BAND_COLOURS[keys[min(len(keys) - 1, int(norm(v)))]] for v in vals], edgecolor=T["bg"])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.2, f"{v:.1f}", ha="center", fontsize=8)
    ax.axhline(SAFE_LIMIT_C, color=RED, lw=0.8, ls=":", label=f"Danger limit {SAFE_LIMIT_C:g} °C")
    ax.set_ylim(min(vals) - 6, max(vals) + 2)
    ax.set_ylabel("Mean feels-like over the week, °C")
    ax.legend(loc="lower right", fontsize=8)
    w = fu["week"]
    ax.set_title(f"The same heatwave week ({w[0]} to {w[1]}) in a warmer climate", loc="left", fontsize=9)
    x = np.arange(1, 13)
    for (p, v), col in zip(fu["periods"].items(), [AMBER, RED]):
        r = v["hot_season_warming_c"]
        bx.plot(x, v["by_month"]["dt"], color=col, lw=2, marker="o", ms=3,
                label=f"{v['years'][0]}-{v['years'][1]}: hot season +{r['mean']:.2f} °C (models {r['min']:+.2f} to {r['max']:+.2f})")
    bx.axhline(0, color=T["muted"], lw=0.6)
    bx.set_xticks(x, [m[0] for m in MONTHS])
    bx.set_ylabel("Warming against 2015-2024, °C")
    bx.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8)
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
