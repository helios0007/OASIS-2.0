"""Part 1C: a typical May day vs a heatwave day, hour by hour.

    typical day    the May day (2016-2024, measured at the airport, all 24 hours present) whose
                   daily mean felt heat is the median of all such May days
    heatwave day   the day of 1-7 May 2024 with the highest daily mean felt heat
Measured station hours are used instead of ERA5 (the brief's choice for the median day) because
1A showed ERA5 smooths the peaks; ERA5 gives only the sunlight.

Charts -> outputs/analysis/figures/1C_*.png
    1C_01 felt heat by hour (temperature and humidity in the table)
    1C_02 wind direction by hour (sea breeze), 1C_02b/c wind roses May day / night
    1C_03 sun path at the site, 21 May marked (pvlib)
    1C_04 sunlight on the roof and each facade by hour, heatwave day (ERA5 + pvlib)
    1C_05 city centre minus airport, same days (Nungambakkam reports every 3 h)
    1C_06 night air after 20:00, power-cut window 20:00-06:00 shaded

    python scripts/analysis/p1c_days.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pvlib

from oasis import climate
from oasis import climate_plots as cp
from oasis.metrics import SAFE_LIMIT_C, heat_index_c
from scripts.analysis.p1a_longterm import THEME, ACCESSED, FIG, OUT, STATION, STATION_NAME, TAB, save, source_line

SITE = {"label": "stand-in site: a TNUHDB tenement colony, south Chennai", "lat": 12.9329, "lon": 80.2414}
CITY = "43278"                               # Nungambakkam, 3-hourly reports
TZ = "Asia/Kolkata"
YEARS = (2016, 2024)
HEATWAVE = ("2024-05-01", "2024-05-07")
SUN_DAY = "2024-05-21"
CUT = (20, 6)                               # night power cut window shaded on 1C_06
WARM_NIGHT_C = 28.0
SEA_SECTORS = (45, 180)                     # wind from NE through S = off the Bay of Bengal (coast runs N-S)
FACADES = {"Roof": (0, 0), "North": (90, 0), "East": (90, 90), "South": (90, 180), "West": (90, 270)}


def station(sid):
    f = climate.read_station(sid, 5.5)
    bad = climate.dew_point_c(f["temp_c"].values, f["rh"].values) > climate.DEW_POINT_MAX_C
    f.loc[bad, "rh"] = np.nan
    f["hi_c"] = heat_index_c(f["temp_c"].values, f["rh"].values)
    return f


def pick_days(f):
    may = f[(f.index.month == 5) & (f.index.year >= YEARS[0]) & (f.index.year <= YEARS[1])]
    g = may.groupby(may.index.normalize())
    d = pd.DataFrame({"hi_mean": g["hi_c"].mean(), "n": g["hi_c"].count()})
    d = d[d["n"] == 24]
    med = d["hi_mean"].median()
    typical = (d["hi_mean"] - med).abs().idxmin()
    hw = d.loc[HEATWAVE[0]:HEATWAVE[1], "hi_mean"].idxmax()
    return typical, hw, d


def day(f, ts):
    x = f.loc[ts:ts + pd.Timedelta(hours=23)]
    x.index = x.index.hour
    return x


def chart_felt(f, typ, hw):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    for ts, c, lab in ((typ, cp.T["context"], "Typical May day"), (hw, cp.S(2), "Heatwave day")):
        x = day(f, ts)
        ax.plot(x.index, x["hi_c"], color=c, marker="o", ms=2.5, label=f"{lab} ({ts:%d %b %Y})")
    ax.axhline(SAFE_LIMIT_C, color=cp.T["critical"], ls="--", lw=1, label=f"{SAFE_LIMIT_C:g} °C: danger (US NWS)")
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_ylabel("Felt heat, heat index (°C)")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.42))
    cp.title(ax, "Outdoor felt heat hour by hour")
    source_line(fig, f"Meteostat hourly, {STATION_NAME}, WMO {STATION}; heat index after US NWS.")
    save(fig, "1C_01_felt_heat_by_hour")


def chart_wind_dir(f, typ, hw):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.axhspan(*SEA_SECTORS, color=cp.S(1), alpha=0.08, lw=0, label="Wind from the sea (NE to S)")
    for ts, c, lab in ((typ, cp.T["context"], "Typical May day"), (hw, cp.S(2), "Heatwave day")):
        x = day(f, ts)
        ax.plot(x.index, x["wind_dir_deg"], "o", color=c, ms=4, label=f"{lab} ({ts:%d %b %Y})")
    ax.set_ylim(0, 360)
    ax.set_yticks([0, 90, 180, 270, 360], ["N", "E", "S", "W", "N"])
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_ylabel("Wind comes from")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.42))
    cp.title(ax, "Wind direction hour by hour: when the sea breeze arrives")
    source_line(fig, f"Meteostat hourly, {STATION_NAME}, WMO {STATION}. The airport is about 12 km inland.")
    save(fig, "1C_02_wind_direction_by_hour")


def sea_breeze_onset(f):
    """Per May day: first hour from 09:00 with wind from the sea sector; median over days."""
    may = f[(f.index.month == 5) & (f.index.year >= YEARS[0])]
    out = []
    for d, g in may.groupby(may.index.normalize()):
        g = g[(g.index.hour >= 9) & (g.index.hour <= 20)]
        sea = g[(g["wind_dir_deg"] >= SEA_SECTORS[0]) & (g["wind_dir_deg"] <= SEA_SECTORS[1]) & (g["wind_ms"] > 0.5)]
        if len(g) >= 10:
            out.append(sea.index.hour.min() if len(sea) else np.nan)
    s = pd.Series(out)
    return {"median_onset_hour": float(s.median()), "days": int(s.size), "days_without": int(s.isna().sum())}


def chart_rose(f, night):
    may = f[(f.index.month == 5) & (f.index.year >= YEARS[0])].dropna(subset=["wind_dir_deg", "wind_ms"])
    h = may.index.hour
    sel = may[(h >= 20) | (h < 6)] if night else may[(h >= 10) & (h < 18)]
    sectors = ((sel["wind_dir_deg"] + 11.25) % 360 // 22.5).astype(int)
    bins = [0.5, 2, 4, 6, np.inf]
    fig = plt.figure(figsize=(4.8, 4.6))
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    width = np.radians(22.5) * 0.9
    base = np.zeros(16)
    for (lo, hi), c in zip(zip(bins[:-1], bins[1:]), cp.T["wind"]):
        m = (sel["wind_ms"] >= lo) & (sel["wind_ms"] < hi)
        share = np.bincount(sectors[m], minlength=16)[:16] / len(sel) * 100
        lab = f"{lo:g}-{hi:g} m/s" if np.isfinite(hi) else f"{lo:g}+ m/s"
        ax.bar(np.radians(np.arange(16) * 22.5), share, width=width, bottom=base, color=c, label=lab)
        base += share
    ax.set_xticks(np.radians(np.arange(0, 360, 45)), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax.tick_params(labelsize=7)
    rings = np.arange(5, base.max() + 5, 5)
    ax.set_yticks(rings, [f"{v:.0f} %" for v in rings], fontsize=6)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.32), fontsize=7)
    when = "night (20:00-06:00)" if night else "day (10:00-18:00)"
    ax.set_title(f"Wind rose, May {when}, {YEARS[0]}-{YEARS[1]}\n(% of hours)", fontsize=9, fontweight="bold")
    source_line(fig, f"Meteostat hourly, {STATION_NAME}, WMO {STATION}.")
    save(fig, "1C_02c_wind_rose_night" if night else "1C_02b_wind_rose_day")


def chart_sun_path():
    days = {"21 Jun (longest day)": "2024-06-21", "21 Mar / 23 Sep (equinox)": "2024-03-21",
            "21 Dec (shortest day)": "2024-12-21", "21 May": SUN_DAY}
    fig = plt.figure(figsize=(5.4, 5.2))
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    info = {}
    for (lab, d), c in zip(days.items(), (cp.S(4), cp.T["context"], cp.S(1), cp.S(2))):
        t = pd.date_range(f"{d} 05:00", f"{d} 19:00", freq="5min", tz=TZ)
        sp = pvlib.solarposition.get_solarposition(t, SITE["lat"], SITE["lon"])
        up = sp[sp["apparent_elevation"] > 0]
        ax.plot(np.radians(up["azimuth"]), 90 - up["apparent_elevation"], color=c, lw=2.2 if d == SUN_DAY else 1.2,
                label=lab)
        if d == SUN_DAY:
            hrs = up[up.index.minute == 0]
            ax.plot(np.radians(hrs["azimuth"]), 90 - hrs["apparent_elevation"], "o", color=c, ms=3)
            for ts, r in hrs.iterrows():
                if ts.hour % 2 == 0:
                    ax.text(np.radians(r["azimuth"]), 90 - r["apparent_elevation"] + 5, f"{ts.hour}h",
                            fontsize=6, color=cp.T["muted"], ha="center")
            rs = pvlib.solarposition.sun_rise_set_transit_spa(pd.DatetimeIndex([pd.Timestamp(d, tz=TZ)]),
                                                              SITE["lat"], SITE["lon"])
            noon = sp["apparent_elevation"].idxmax()
            info = {"sunrise": str(rs["sunrise"].iloc[0].strftime("%H:%M")),
                    "sunset": str(rs["sunset"].iloc[0].strftime("%H:%M")),
                    "max_elevation_deg": round(float(sp["apparent_elevation"].max()), 1),
                    "azimuth_at_noon_deg": round(float(sp.loc[noon, "azimuth"]), 1),
                    "note": "At 12.9 N the sun passes almost overhead in late April and mid-August; "
                            "on 21 May it is slightly north of overhead at noon."}
    ax.set_rlim(0, 90)
    ax.set_rticks([0, 30, 60, 90], ["90°", "60°", "30°", "0°"], fontsize=6)
    ax.set_rlabel_position(160)
    ax.set_xticks(np.radians(np.arange(0, 360, 45)), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax.tick_params(labelsize=7)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.3), fontsize=7)
    ax.set_title("Sun path at the site (rings = height above the horizon)", fontsize=9, fontweight="bold")
    source_line(fig, f"pvlib {pvlib.__version__} solar position (NREL SPA), {SITE['lat']} N {SITE['lon']} E; "
                     f"21 May: sunrise {info['sunrise']}, sunset {info['sunset']}, highest {info['max_elevation_deg']}°.")
    save(fig, "1C_03_sun_path")
    return info


def chart_facades(hw_day):
    era5, _ = climate.read_era5(13.08, 80.27)
    e = era5.loc[hw_day:hw_day + pd.Timedelta(hours=23)].copy()
    times = e.index.tz_localize(TZ) + pd.Timedelta(minutes=30)          # sun at mid-hour (hour starting)
    sp = pvlib.solarposition.get_solarposition(times, SITE["lat"], SITE["lon"])
    out = {}
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for (name, (tilt, az)), c in zip(FACADES.items(), (cp.S(8), cp.S(1), cp.S(4), cp.S(3), cp.S(2))):
        poa = pvlib.irradiance.get_total_irradiance(tilt, az, sp["apparent_zenith"].values, sp["azimuth"].values,
                                                    e["dni_wm2"].fillna(0).values, e["ghi_wm2"].fillna(0).values,
                                                    e["dhi_wm2"].fillna(0).values, albedo=0.2, model="isotropic")
        v = np.clip(np.nan_to_num(poa["poa_global"]), 0, None)
        out[name] = {"kwh_m2_day": round(float(v.sum() / 1000), 2), "peak_wm2": round(float(v.max())),
                     "peak_hour": int(e.index[int(np.argmax(v))].hour)}
        ax.plot(e.index.hour, v, color=c, label=f"{name}: {out[name]['kwh_m2_day']} kWh/m² a day")
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_ylabel("Sunlight on the surface (W/m²)")
    ax.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.45))
    cp.title(ax, f"Sunlight on the roof and each facade, heatwave day ({hw_day:%d %b %Y})")
    source_line(fig, "ERA5 direct and diffuse sunlight (Open-Meteo, 13.08 N 80.27 E) on surfaces facing each way, "
                     f"pvlib isotropic sky, ground reflectance 0.2; sun at the site. No shading by neighbours.")
    save(fig, "1C_04_sun_on_facades")
    return out


def chart_city(air, city, typ, hw):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    res = {}
    for ts, c, lab in ((typ, cp.T["context"], "Typical May day"), (hw, cp.S(2), "Heatwave day")):
        a, b = day(air, ts), day(city, ts)
        diff = (b["temp_c"] - a["temp_c"]).dropna()
        ax.plot(diff.index, diff.values, "o-", color=c, ms=4, label=f"{lab} ({ts:%d %b %Y})")
        res[lab] = {int(h): round(float(v), 1) for h, v in diff.items()}
    ax.axhline(0, color=cp.T["axis"], lw=1)
    ax.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    ax.set_xlim(-0.5, 23.5)
    ax.set_ylabel("City centre minus airport (°C)")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.42))
    cp.title(ax, "Air temperature: city centre (Nungambakkam) minus airport (Meenambakkam)")
    source_line(fig, f"Meteostat hourly, WMO {CITY} (reports every 3 h, other hours left out) and WMO {STATION}. "
                     "Positive = city centre warmer.")
    save(fig, "1C_05_city_minus_airport")
    return res


def chart_night(f, typ, hw):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    res = {}
    for ts, c, lab in ((typ, cp.T["context"], "Typical May night"), (hw, cp.S(2), "Heatwave night")):
        x = f.loc[ts + pd.Timedelta(hours=18):ts + pd.Timedelta(hours=31), "temp_c"]
        ax.plot(range(len(x)), x.values, "o-", color=c, ms=2.5, label=f"{lab} (from {ts:%d %b %Y} 18:00)")
        n = x[(x.index.hour >= CUT[0]) | (x.index.hour < CUT[1])]
        res[lab] = {"min_c": float(n.min()), "mean_c": round(float(n.mean()), 1),
                    "hours_at_or_above_28": int((n >= WARM_NIGHT_C).sum()), "hours": int(n.size)}
    ax.axvspan(CUT[0] - 18, CUT[1] + 24 - 18, color=cp.T["critical"], alpha=0.07, lw=0, label="Power cut window 20:00-06:00")
    ax.axhline(WARM_NIGHT_C, color=cp.T["serious"], ls="--", lw=1, label=f"{WARM_NIGHT_C:g} °C (warm-night line)")
    hours = [(18 + i) % 24 for i in range(14)]
    ax.set_xticks(range(0, 14, 2), [f"{h:02d}:00" for h in hours[::2]])
    ax.set_ylabel("Outdoor air (°C)")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.48))
    cp.title(ax, "Night air: how cool does it get after 20:00?")
    source_line(fig, f"Meteostat hourly, {STATION_NAME}, WMO {STATION}.")
    save(fig, "1C_06_night_air")
    return res


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    air, city = station(STATION), station(CITY)
    typ, hw, days = pick_days(air)
    print("typical", typ.date(), "heatwave", hw.date())
    chart_felt(air, typ, hw)
    chart_wind_dir(air, typ, hw)
    chart_rose(air, night=False)
    chart_rose(air, night=True)
    sun = chart_sun_path()
    fac = chart_facades(hw)
    cityd = chart_city(air, city, typ, hw)
    night = chart_night(air, typ, hw)
    tab = pd.concat({f"typical_{typ:%Y-%m-%d}": day(air, typ)[["temp_c", "rh", "hi_c", "wind_ms", "wind_dir_deg"]],
                     f"heatwave_{hw:%Y-%m-%d}": day(air, hw)[["temp_c", "rh", "hi_c", "wind_ms", "wind_dir_deg"]]},
                    axis=1).round(1)
    tab.to_csv(TAB / "1C_days_hourly.csv")
    summary = {"site": SITE, "typical_day": str(typ.date()), "heatwave_day": str(hw.date()),
               "median_may_hi_mean_c": round(float(days["hi_mean"].median()), 1),
               "typical": {"tmax": float(day(air, typ)["temp_c"].max()), "hi_max": round(float(day(air, typ)["hi_c"].max()), 1),
                           "hours_hi_41": int((day(air, typ)["hi_c"] >= SAFE_LIMIT_C).sum())},
               "heatwave": {"tmax": float(day(air, hw)["temp_c"].max()), "hi_max": round(float(day(air, hw)["hi_c"].max()), 1),
                            "hours_hi_41": int((day(air, hw)["hi_c"] >= SAFE_LIMIT_C).sum())},
               "sea_breeze": sea_breeze_onset(air), "sun_21_may": sun, "facades_heatwave_day": fac,
               "city_minus_airport": cityd, "night": night}
    (OUT / "summary_1C.json").write_text(json.dumps(summary, indent=2))
    src = json.loads((OUT / "sources_1A.json").read_text())
    src["pvlib"] = {"name": f"pvlib python {pvlib.__version__} (solar position NREL SPA; isotropic sky)",
                    "url": "https://pvlib-python.readthedocs.io", "accessed": ACCESSED,
                    "used_for": "Sun path, sunlight on each facade"}
    src["station_city"] = {"name": "Meteostat bulk hourly data, Chennai Nungambakkam, WMO 43278 (3-hourly reports)",
                           "url": climate.STATION_URL.format(CITY), "accessed": ACCESSED,
                           "used_for": "City centre vs airport"}
    (OUT / "sources_1A.json").write_text(json.dumps(src, indent=2))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
