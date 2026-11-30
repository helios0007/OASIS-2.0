"""Part 1A: long-term climate of Chennai, the "climate has changed" evidence.

Sources (all recorded in outputs/analysis/sources_1A.json):
    station daily   Meteostat bulk daily file for Chennai Meenambakkam (WMO 43279), 1901-2026,
                    daily max / min temperature and rain. Only source that reaches back to 1980 as
                    measurements. Years with too few reported days are kept out of trends.
    station hourly  Meteostat bulk hourly (43279), 2016-2025 (oasis/climate.read_station): heat index
                    hours as measured, to show how far ERA5 is off.
    ERA5            Open-Meteo archive API, hourly, 1980-2024, at the city point (13.08 N, 80.27 E):
                    gap-free humidity, dew point, wet bulb, heat index. A 25 km grid cell that
                    smooths the sea and the city, so it is used for trends and humidity, not for
                    absolute peaks.

Charts (one metric each, 300 dpi, source line under each) -> outputs/analysis/figures/1A_*.png
Tables -> outputs/analysis/tables/1A_*.csv

    python scripts/analysis/p1a_longterm.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from oasis import climate
from oasis import climate_plots as cp
from oasis.metrics import SAFE_LIMIT_C, heat_index_c

ACCESSED = "2026-11-30"
LAT, LON = 13.08, 80.27                     # Chennai city point (climate.PRESETS["chennai"])
STATION = "43279"                           # Meenambakkam (airport); Nungambakkam's daily file starts 2021
STATION_NAME = "Chennai Meenambakkam (airport)"
YEARS = (1980, 2024)
NORMALS = (1991, 2020)                      # WMO standard normal period
SUMMER = (4, 5, 6)                          # Apr-Jun, as the brief asks
MIN_SEASON_COVERAGE = 0.8                   # share of Apr-Jun days with a reading (chosen)
MIN_MONTH_COVERAGE = 0.9                    # share of a month's days with rain reported (chosen)
HOT_DAY_C = 40.0                            # brief's threshold
WARM_NIGHT_C = 28.0                         # brief's threshold (also climate.HOT_NIGHT_C)
WET_BULB_LIMITS = {31.0: "31 °C: limit found for young adults in humid heat (Vecellio et al. 2022)",
                   35.0: "35 °C: theoretical limit of human survival (Sherwood & Huber 2010)"}
MONSOON = {"South-west monsoon (Jun-Sep)": (6, 9), "North-east monsoon (Oct-Dec)": (10, 12)}

RAW = config.ROOT / "data" / "weather" / "raw"
OUT = config.OUT / "analysis"
# OASIS_FIG_THEME=deck redraws every chart in the Review deck's dark palette into figures_deck/
THEME = __import__("os").environ.get("OASIS_FIG_THEME", "light")
FIG, TAB = OUT / ("figures" if THEME == "light" else f"figures_{THEME}"), OUT / "tables"
DAILY_URL = "https://bulk.meteostat.net/v2/daily/{}.csv.gz"
ERA5_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat:.4f}&longitude={lon:.4f}"
            "&start_date={start}&end_date={end}&hourly=temperature_2m,relative_humidity_2m,dew_point_2m,"
            "precipitation&timezone=Asia%2FKolkata")

SOURCES = {
    "station_daily": {"name": f"Meteostat bulk daily data, {STATION_NAME}, WMO {STATION}",
                      "url": DAILY_URL.format(STATION), "accessed": ACCESSED,
                      "used_for": "Monthly normals, summer trends, hot days, warm nights, IMD heatwave days, rain"},
    "station_hourly": {"name": f"Meteostat bulk hourly data, {STATION_NAME}, 2016-2025",
                       "url": climate.STATION_URL.format(STATION), "accessed": ACCESSED,
                       "used_for": "Measured heat index hours, to check ERA5"},
    "era5": {"name": "ERA5 reanalysis (ECMWF/Copernicus) via Open-Meteo Historical Weather API, 13.08 N 80.27 E",
             "url": "https://open-meteo.com/en/docs/historical-weather-api", "accessed": ACCESSED,
             "used_for": "Humidity, dew point, heat index and wet-bulb hours 1980-2024; trend cross-check"},
    "nws": {"name": "US National Weather Service heat index (Rothfusz regression) and its bands",
            "url": "https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml", "accessed": ACCESSED,
            "used_for": "Felt heat; 41 °C = Danger band (oasis/metrics.py)"},
    "stull": {"name": "Stull, R. (2011). Wet-bulb temperature from relative humidity and air temperature. "
                      "J. Appl. Meteor. Climatol. 50, 2267-2269", "url": "https://doi.org/10.1175/JAMC-D-11-0143.1",
              "accessed": ACCESSED, "used_for": "Wet-bulb temperature"},
    "vecellio": {"name": "Vecellio, D. J. et al. (2022). Evaluating the 35 °C wet-bulb temperature adaptability "
                         "threshold for young, healthy subjects (PSU HEAT Project). J. Appl. Physiol. 132, 340-345",
                 "url": "https://doi.org/10.1152/japplphysiol.00738.2021", "accessed": ACCESSED,
                 "used_for": "31 °C wet-bulb line"},
    "sherwood": {"name": "Sherwood, S. C. & Huber, M. (2010). An adaptability limit to climate change due to heat "
                         "stress. PNAS 107, 9552-9555", "url": "https://doi.org/10.1073/pnas.0913352107",
                 "accessed": ACCESSED, "used_for": "35 °C wet-bulb line"},
    "imd": {"name": "IMD heat wave criteria (coastal stations: Tmax >= 37 °C and >= 4.5 °C above normal; "
                    ">= 6.5 °C severe; or Tmax >= 45 °C), as coded in oasis/climate.py",
            "url": "UNVERIFIED (IMD heat wave FAQ / SOP: exact page to be cited)", "accessed": ACCESSED,
            "used_for": "Heatwave days and events"},
    "monsoon": {"name": "IMD season definitions: south-west monsoon Jun-Sep, north-east monsoon Oct-Dec",
                "url": "UNVERIFIED (IMD seasons page to be cited)", "accessed": ACCESSED,
                "used_for": "Monsoon shading on the rain chart"},
}


# ---------------------------------------------------------------- data

def station_daily():
    """Daily max / min temperature and rain at the station, local dates."""
    path = climate.download(DAILY_URL.format(STATION), RAW / f"meteostat_{STATION}_daily.csv.gz")
    d = pd.read_csv(path, header=None, usecols=[0, 1, 2, 3, 4], names=["date", "tavg", "tmin", "tmax", "prcp"])
    d.index = pd.DatetimeIndex(pd.to_datetime(d.pop("date")))
    return d


def era5_hourly():
    """ERA5 hourly at the city point, YEARS, local time; fetched a decade at a time and cached."""
    parts = []
    for start in range(YEARS[0], YEARS[1] + 1, 10):
        end = min(start + 9, YEARS[1])
        path = RAW / f"era5_long_{LAT:.2f}_{LON:.2f}_{start}_{end}.json"
        url = ERA5_URL.format(lat=LAT, lon=LON, start=f"{start}-01-01", end=f"{end}-12-31")
        h = pd.DataFrame(json.loads(climate.download(url, path).read_text())["hourly"])
        h.index = pd.DatetimeIndex(pd.to_datetime(h.pop("time")))
        parts.append(h)
    h = pd.concat(parts)
    f = pd.DataFrame({"temp_c": h["temperature_2m"], "rh": h["relative_humidity_2m"],
                      "dewpoint_c": h["dew_point_2m"], "precip_mm": h["precipitation"]}, index=h.index)
    f["hi_c"] = heat_index_c(f["temp_c"].values, f["rh"].values)
    f["wb_c"] = climate.wet_bulb_c(f["temp_c"].values, f["rh"].values)
    return f


def station_hourly_hi():
    """Measured heat index hours a year at the station, 2016-2025, with hour coverage."""
    f = climate.read_station(STATION, 5.5)
    # same humidity check as the Climate tab: a dew point above DEW_POINT_MAX_C is a reading error
    bad = climate.dew_point_c(f["temp_c"].values, f["rh"].values) > climate.DEW_POINT_MAX_C
    f.loc[bad, "rh"] = np.nan
    f = f.dropna(subset=["temp_c", "rh"])
    hi = pd.Series(heat_index_c(f["temp_c"].values, f["rh"].values), index=f.index)
    wb = pd.Series(climate.wet_bulb_c(f["temp_c"].values, f["rh"].values), index=f.index)
    g = pd.DataFrame({"hours_over": (hi >= SAFE_LIMIT_C).groupby(hi.index.year).sum(),
                      "hours": hi.groupby(hi.index.year).size(),
                      "max_wet_bulb_c": wb.groupby(wb.index.year).max().round(1),
                      "wb_hours_over_31": (wb >= 31).groupby(wb.index.year).sum()})
    g["coverage"] = g["hours"] / g.index.map(lambda y: 8784 if y % 4 == 0 else 8760)
    return g


# ---------------------------------------------------------------- analysis

def season_years(d):
    """Per year: Apr-Jun mean daily max and min, coverage of each, hot days, warm nights."""
    s = d[d.index.month.isin(SUMMER)]
    days = 91
    g = s.groupby(s.index.year)
    out = pd.DataFrame({
        "summer_tmax_c": g["tmax"].mean(), "summer_tmin_c": g["tmin"].mean(),
        "tmax_coverage": g["tmax"].count() / days, "tmin_coverage": g["tmin"].count() / days,
    })
    yr = d.groupby(d.index.year)
    out["hot_days"] = yr["tmax"].apply(lambda x: int((x >= HOT_DAY_C).sum()))
    out["warm_nights"] = yr["tmin"].apply(lambda x: int((x >= WARM_NIGHT_C).sum()))
    # hot days and warm nights happen in the hot season, so the season's coverage decides if a count is usable
    out = out.loc[YEARS[0]:YEARS[1]]
    out["tmax_ok"] = out["tmax_coverage"] >= MIN_SEASON_COVERAGE
    out["tmin_ok"] = out["tmin_coverage"] >= MIN_SEASON_COVERAGE
    return out


def slope_per_decade(years, values):
    """Least-squares slope in units per decade, and the number of years behind it."""
    ok = ~np.isnan(values)
    if ok.sum() < 10:
        return np.nan, int(ok.sum())
    return float(np.polyfit(years[ok], values[ok], 1)[0] * 10), int(ok.sum())


def era5_years(f):
    s = f[f.index.month.isin(SUMMER)]
    day = s.resample("D").agg({"temp_c": ["max", "min"]}).dropna()
    day.columns = ["tmax", "tmin"]
    g = day.groupby(day.index.year)
    y = f.groupby(f.index.year)
    return pd.DataFrame({"summer_tmax_c": g["tmax"].mean(), "summer_tmin_c": g["tmin"].mean(),
                         "hi_hours_over_41": y["hi_c"].apply(lambda x: int((x >= SAFE_LIMIT_C).sum())),
                         "max_wet_bulb_c": y["wb_c"].max(),
                         **{f"wb_hours_over_{int(k)}": y["wb_c"].apply(lambda x, k=k: int((x >= k).sum()))
                            for k in WET_BULB_LIMITS}})


def imd_events(d):
    """IMD heatwave days at the station (coastal rule) grouped into events of consecutive days.
    Normal = the station's 1991-2020 mean Tmax for that day of the year, smoothed over 15 days."""
    t = d["tmax"]
    base = t[(t.index.year >= NORMALS[0]) & (t.index.year <= NORMALS[1])]
    doy = base.groupby(base.index.dayofyear).mean().reindex(range(1, 367)).interpolate()
    normal_doy = pd.concat([doy.iloc[-7:], doy, doy.iloc[:7]]).rolling(15, center=True).mean().iloc[7:-7]
    normal_doy.index = range(1, 367)
    t = t.loc[f"{YEARS[0]}":f"{YEARS[1]}"].dropna()
    normal = t.index.dayofyear.map(normal_doy)
    dep = t - normal.values
    rule = climate.IMD
    hw = ((t >= rule["coastal_c"]) & (dep >= rule["departure_c"])) | (t >= rule["absolute_c"])
    severe = ((t >= rule["coastal_c"]) & (dep >= rule["severe_departure_c"])) | (t >= rule["severe_absolute_c"])
    days = pd.DataFrame({"tmax_c": t, "normal_c": normal.values.round(1), "departure_c": dep.round(1),
                         "severe": severe})[hw]
    events, cur = [], []
    for day in days.index:
        if cur and (day - cur[-1]).days > 1:
            events.append(cur)
            cur = []
        cur.append(day)
    if cur:
        events.append(cur)
    rows = []
    for e in events:
        x = days.loc[e]
        rows.append({"start": e[0].date(), "end": e[-1].date(), "days": len(e),
                     "max_tmax_c": x["tmax_c"].max(), "max_departure_c": x["departure_c"].max(),
                     "severe_days": int(x["severe"].sum())})
    return days, pd.DataFrame(rows)


# ---------------------------------------------------------------- charts

def source_line(fig, text):
    """Kept on the figure and placed under everything else (legend included) when saved."""
    fig._oasis_source = "Source: " + text


def save(fig, name):
    for ax in fig.axes:
        if ax.name == "rectilinear" and ax.get_label() != "<colorbar>" and not ax.images:
            ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    src = getattr(fig, "_oasis_source", None)
    if src:
        fig.canvas.draw()
        bottom = fig.get_tightbbox(fig.canvas.get_renderer()).y0 / fig.get_figheight()
        fig.text(0.0, bottom - 0.03, src, fontsize=6.5, color=cp.T["muted"], ha="left", va="top", wrap=True)
    fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("  ", name)


def chart_normals(d):
    n = d[(d.index.year >= NORMALS[0]) & (d.index.year <= NORMALS[1])]
    m = n.groupby(n.index.month).agg(tmax=("tmax", "mean"), tmin=("tmin", "mean"), tavg=("tavg", "mean"))
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    x = np.arange(1, 13)
    ax.fill_between(x, m["tmin"], m["tmax"], color=cp.S(2), alpha=0.18, lw=0, label="Range: mean daily min to mean daily max")
    ax.plot(x, m["tmax"], color=cp.S(2), label="Mean daily max")
    ax.plot(x, m["tavg"], color=cp.T["context"], ls="--", label="Daily mean")
    ax.plot(x, m["tmin"], color=cp.S(1), label="Mean daily min")
    ax.set_xticks(x, cp.MONTHS)
    ax.set_ylabel("Air temperature (°C)")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.38))
    cp.title(ax, f"Monthly air temperature, normals {NORMALS[0]}-{NORMALS[1]}")
    source_line(fig, SOURCES["station_daily"]["name"] + f". Daily mean = Meteostat tavg.")
    save(fig, "1A_01_monthly_temperature")
    return m.round(1)


def chart_monthly(f, col, label, name, title_text, colour):
    n = f[(f.index.year >= NORMALS[0]) & (f.index.year <= NORMALS[1])]
    m = n.groupby(n.index.month)[col].agg(["mean", lambda x: x.quantile(0.1), lambda x: x.quantile(0.9)])
    m.columns = ["mean", "p10", "p90"]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    x = np.arange(1, 13)
    ax.fill_between(x, m["p10"], m["p90"], color=colour, alpha=0.18, lw=0, label="10th to 90th percentile of hours")
    ax.plot(x, m["mean"], color=colour, label="Monthly mean")
    ax.set_xticks(x, cp.MONTHS)
    ax.set_ylabel(label)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.32))
    cp.title(ax, title_text)
    source_line(fig, SOURCES["era5"]["name"] + f", hourly, {NORMALS[0]}-{NORMALS[1]}.")
    save(fig, name)
    return m.round(1)


def chart_trend(st, e5, col, ok_col, name, title_text):
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    years = st.index.values.astype(float)
    v = st[col].where(st[ok_col]).values
    s_slope, s_n = slope_per_decade(years, v)
    ax.plot(years, v, "o-", color=cp.S(2), ms=3, label=f"Station (measured): {s_slope:+.2f} °C/decade, {s_n} years")
    gap = st.index[~st[ok_col]]
    if len(gap):
        ax.plot(gap, st.loc[gap, col], "o", color=cp.T["context"], ms=3, mfc="none",
                label=f"Station, under {MIN_SEASON_COVERAGE:.0%} of days reported (left out)")
    ey = e5.index.values.astype(float)
    e_slope, e_n = slope_per_decade(ey, e5[col].values)
    ax.plot(ey, e5[col], color=cp.S(1), label=f"ERA5 (25 km grid): {e_slope:+.2f} °C/decade")
    for yy, vv, c in ((years, v, cp.S(2)), (ey, e5[col].values, cp.S(1))):
        ok = ~np.isnan(vv)
        p = np.polyfit(yy[ok], vv[ok], 1)
        ax.plot(yy, np.polyval(p, yy), color=c, lw=0.8, ls=":")
    ax.set_ylabel("Apr-Jun mean (°C)")
    ax.legend(loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.5))
    cp.title(ax, title_text)
    source_line(fig, f"{SOURCES['station_daily']['name']}; {SOURCES['era5']['name']}. "
                     "Dotted = least-squares trend line.")
    save(fig, name)
    return {"station_per_decade": round(s_slope, 2), "station_years": s_n,
            "era5_per_decade": round(e_slope, 2), "era5_years": e_n}


def chart_counts(st, col, ok_col, name, title_text, label, colour):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ok = st[ok_col]
    ax.bar(st.index[ok], st.loc[ok, col], color=colour, width=0.75, label="Season mostly reported")
    ax.bar(st.index[~ok], st.loc[~ok, col], color=cp.T["context"], alpha=0.45, width=0.75,
           label=f"Under {MIN_SEASON_COVERAGE:.0%} of Apr-Jun days reported (count too low)")
    ax.set_ylabel(label)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.3))
    cp.title(ax, title_text)
    source_line(fig, SOURCES["station_daily"]["name"] + ".")
    save(fig, name)


def chart_hi_hours(e5, st_h):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.bar(e5.index, e5["hi_hours_over_41"], color=cp.S(1), width=0.75, label="ERA5 (25 km grid, smooths peaks)")
    ok = st_h[st_h["coverage"] >= 0.7]
    ax.plot(ok.index, ok["hours_over"], "o-", color=cp.S(2), ms=3.5, label="Station, measured (2016 onward)")
    ax.set_ylabel(f"Hours a year, felt heat ≥ {SAFE_LIMIT_C:g} °C")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.3))
    cp.title(ax, f"Hours a year with outdoor felt heat (heat index) at or above {SAFE_LIMIT_C:g} °C, danger")
    source_line(fig, f"{SOURCES['era5']['name']}; {SOURCES['station_hourly']['name']}; "
                     "heat index after US NWS (Rothfusz).")
    save(fig, "1A_05a_heat_index_hours")


def chart_wet_bulb(e5, st_h):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.plot(e5.index, e5["max_wet_bulb_c"], "o-", color=cp.S(1), ms=3, label="Highest hour of the year, ERA5 (smooths peaks)")
    ok = st_h[st_h["coverage"] >= 0.7]
    ax.plot(ok.index, ok["max_wet_bulb_c"], "o-", color=cp.S(2), ms=3.5, label="Highest hour of the year, station (measured, 2016 onward)")
    for (lim, lab), c in zip(WET_BULB_LIMITS.items(), (cp.T["serious"], cp.T["critical"])):
        ax.axhline(lim, color=c, ls="--", lw=1, label=lab)
    ax.set_ylabel("Wet-bulb temperature (°C)")
    ax.legend(loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.48))
    cp.title(ax, "Highest wet-bulb temperature of each year")
    source_line(fig, f"{SOURCES['era5']['name']}; {SOURCES['station_hourly']['name']}; wet bulb after {SOURCES['stull']['name']}.")
    save(fig, "1A_05b_wet_bulb_max")


def chart_rain(d, f):
    p = d["prcp"]
    p = p[(p.index.year >= NORMALS[0]) & (p.index.year <= NORMALS[1])]
    mon = p.resample("MS").agg(["sum", "count"])
    mon["days"] = mon.index.days_in_month
    full = mon[mon["count"] >= MIN_MONTH_COVERAGE * mon["days"]]
    st = full.groupby(full.index.month)["sum"].mean()
    n_months = full.groupby(full.index.month).size()
    e = f["precip_mm"]
    e = e[(e.index.year >= NORMALS[0]) & (e.index.year <= NORMALS[1])].resample("MS").sum()
    e = e.groupby(e.index.month).mean()
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    for (lab, (a, b)), c in zip(MONSOON.items(), (cp.S(1), cp.S(3))):
        ax.axvspan(a - 0.5, b + 0.5, color=c, alpha=0.09, lw=0)
        ax.text((a + b) / 2, 1.0, lab, transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                fontsize=7, color=cp.T["muted"])
    ax.bar(st.index, st.values, color=cp.S(1), width=0.6, label="Station (complete months only)")
    ax.plot(e.index, e.values, "o", color=cp.S(2), ms=4, label="ERA5 (grid cell)")
    ax.set_xticks(range(1, 13), cp.MONTHS)
    ax.set_ylabel("Rain (mm per month)")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.3))
    cp.title(ax, f"Monthly rain, mean {NORMALS[0]}-{NORMALS[1]}")
    source_line(fig, f"{SOURCES['station_daily']['name']}; {SOURCES['era5']['name']}; seasons: IMD.")
    ax.set_title(ax.get_title(), pad=18)
    save(fig, "1A_07_rain_monsoon")
    return pd.DataFrame({"station_mm": st.round(0), "station_complete_months": n_months,
                         "era5_mm": e.round(0)})


def chart_psychro(f):
    """Hot-season hours on a psychrometric chart, with the felt-heat lines (Givoni zones: open)."""
    h = f[(f.index.month.isin(SUMMER)) & (f.index.year >= 2015)][["temp_c", "rh"]].dropna()
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    ax.grid(False)
    ax.spines["left"].set_visible(True)
    t = np.linspace(15, 45, 121)
    for rh in range(10, 101, 10):
        ax.plot(t, cp.humidity_ratio(t, rh), color=cp.T["line"] if rh < 100 else cp.T["axis"],
                lw=0.6 if rh < 100 else 1.1, zorder=1)
    rhs = np.linspace(5, 100, 96)
    grid = np.linspace(15, 50, 701)
    for lim, col, lab in ((32, cp.T["serious"], "Felt heat 32 °C (extreme caution)"),
                          (SAFE_LIMIT_C, cp.T["critical"], f"Felt heat {SAFE_LIMIT_C:g} °C (danger)")):
        ts = []
        for rh in rhs:
            hi = heat_index_c(grid, np.full_like(grid, rh))
            i = np.argmax(hi >= lim)
            ts.append(grid[i] if hi[i] >= lim else np.nan)
        ts = np.array(ts)
        ax.plot(ts, cp.humidity_ratio(ts, rhs), color=col, label=lab, zorder=3)
    hb = ax.hexbin(h["temp_c"], cp.humidity_ratio(h["temp_c"].values, h["rh"].values), gridsize=40,
                   cmap="Greys", mincnt=1, extent=(15, 45, 0, 30), zorder=2, linewidths=0.2, edgecolors="white")
    cb = fig.colorbar(hb, ax=ax, pad=0.01)
    cb.set_label("Hours, Apr-Jun 2015-2024")
    ax.set_xlim(15, 45)
    ax.set_ylim(0, 30)
    ax.set_xlabel("Air temperature (°C)")
    ax.set_ylabel("Water in the air (g per kg of dry air)")
    ax.legend(loc="upper left")
    cp.title(ax, "Every Apr-Jun hour on a psychrometric chart; thin lines = 10-100 % relative humidity")
    source_line(fig, f"{SOURCES['era5']['name']}. Givoni strategy zones not drawn yet: "
                     "zone limits to be taken from Givoni (1992) itself (OPEN_QUESTIONS).")
    save(fig, "1A_08_psychrometric")
    hot = h
    share_hum = float((hot["rh"] >= 60).mean())
    return {"hours": len(hot), "share_rh_60_or_more": round(share_hum, 3)}


# ---------------------------------------------------------------- main

def main():
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    print("Loading data ...")
    d = station_daily()
    f = era5_hourly()
    st_h = station_hourly_hi()
    st = season_years(d)
    e5 = era5_years(f).loc[YEARS[0]:YEARS[1]]

    print("Charts:")
    normals = chart_normals(d)
    rh = chart_monthly(f, "rh", "Relative humidity (%)", "1A_02a_monthly_humidity",
                       f"Monthly relative humidity, {NORMALS[0]}-{NORMALS[1]}", cp.S(1))
    dp = chart_monthly(f, "dewpoint_c", "Dew point (°C)", "1A_02b_monthly_dew_point",
                       f"Monthly dew point, {NORMALS[0]}-{NORMALS[1]}", cp.S(3))
    t_max = chart_trend(st, e5, "summer_tmax_c", "tmax_ok", "1A_03a_trend_summer_max",
                        f"Summer (Apr-Jun) mean daily maximum, {YEARS[0]}-{YEARS[1]}")
    t_min = chart_trend(st, e5, "summer_tmin_c", "tmin_ok", "1A_03b_trend_summer_night_min",
                        f"Summer (Apr-Jun) mean night minimum, {YEARS[0]}-{YEARS[1]}")
    chart_counts(st, "hot_days", "tmax_ok", "1A_04a_hot_days",
                 f"Hot days a year (daily maximum ≥ {HOT_DAY_C:g} °C)", "Days a year", cp.S(2))
    chart_counts(st, "warm_nights", "tmin_ok", "1A_04b_warm_nights",
                 f"Warm nights a year (daily minimum ≥ {WARM_NIGHT_C:g} °C)", "Nights a year", cp.S(8))
    chart_hi_hours(e5, st_h)
    chart_wet_bulb(e5, st_h)
    hw_days, hw_events = imd_events(d)
    rain = chart_rain(d, f)
    psy = chart_psychro(f)

    # tables
    normals.join(rh["mean"].rename("rh_pct")).join(dp["mean"].rename("dew_point_c")).to_csv(TAB / "1A_01_monthly_normals.csv")
    st.round(2).join(e5.round(2), rsuffix="_era5").to_csv(TAB / "1A_03_yearly.csv")
    hw_days.to_csv(TAB / "1A_06_imd_heatwave_days.csv")
    hw_events.to_csv(TAB / "1A_06_imd_heatwave_events.csv", index=False)
    rain.to_csv(TAB / "1A_07_rain.csv")
    st_h.to_csv(TAB / "1A_05_station_heat_index_hours.csv")

    def per_decade(col):
        a = e5[col]
        return {f"{y}s": round(float(a[(a.index >= y) & (a.index < y + 10)].mean()), 1) for y in range(1980, 2030, 10)}

    def per_decade_station(col, ok):
        a = st[col].where(st[ok])
        return {f"{y}s": (round(float(a[(a.index >= y) & (a.index < y + 10)].mean()), 1)
                          if a[(a.index >= y) & (a.index < y + 10)].notna().sum() >= 5 else None)
                for y in range(1980, 2030, 10)}

    summary = {
        "years": YEARS, "normals": NORMALS, "station": STATION_NAME,
        "trend_summer_max": t_max, "trend_summer_night_min": t_min,
        "hot_days_by_decade_station": per_decade_station("hot_days", "tmax_ok"),
        "warm_nights_by_decade_station": per_decade_station("warm_nights", "tmin_ok"),
        "heat_index_hours_by_decade_era5": per_decade("hi_hours_over_41"),
        "max_wet_bulb_era5": {"value_c": round(float(e5["max_wet_bulb_c"].max()), 1),
                              "year": int(e5["max_wet_bulb_c"].idxmax())},
        "wet_bulb_hours_over_31_era5": int(e5["wb_hours_over_31"].sum()),
        "imd_heatwave_events": len(hw_events), "imd_heatwave_days": len(hw_days),
        "imd_events_by_decade": {f"{y}s": int(sum(1 for s in hw_events["start"] if y <= s.year < y + 10))
                                 for y in range(1980, 2030, 10)} if len(hw_events) else {},
        "psychrometric_hot_season": psy,
        "station_heat_index_hours_2016_2025": st_h["hours_over"].to_dict(),
        "station_max_wet_bulb_2016_2025": st_h["max_wet_bulb_c"].to_dict(),
        "station_wet_bulb_hours_over_31_2016_2025": st_h["wb_hours_over_31"].to_dict(),
    }
    (OUT / "summary_1A.json").write_text(json.dumps(summary, indent=2, default=str))
    (OUT / "sources_1A.json").write_text(json.dumps(SOURCES, indent=2))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
