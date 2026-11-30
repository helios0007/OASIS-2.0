"""Part 2B: climate when PMAY was launched and designed vs now, and vs the design weather file.

A scheme does not design to the weather of its launch year: designers use a weather file (or a
code climate zone). So two comparisons are reported:
    (a) the design weather file's May (TMYx, May taken from 1946) vs recorded Mays      <- the argument
    (b) the launch years: 2015 (PMAY-U), 2020-21 (Chennai Light House Project designed and built,
        a stand-in for the case block, whose design year is UNVERIFIED), 2024 (PMAY-U 2.0)
All values are for May, at Chennai Meenambakkam (airport), measured; ERA5 only where a station
value does not exist (2015 felt heat). Felt heat = US NWS heat index, danger at 41 C.

Outputs: outputs/analysis/tables/2B_then_now.csv, figures/2B_01_may_danger_hours.png

    python scripts/analysis/p2b_climate_then_now.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from oasis import climate
from oasis import climate_plots as cp
from oasis.metrics import SAFE_LIMIT_C, heat_index_c
from scripts.analysis.p1a_longterm import THEME, FIG, OUT, STATION, STATION_NAME, TAB, era5_hourly, save, source_line, station_daily

MARKS = {2015: "PMAY-U launched (25 Jun 2015)", 2017: "Case block built (TNSCB, under way May 2017)",
         2020: "Chennai LHP designed (foundation 1 Jan 2021)",
         2024: "PMAY-U 2.0 approved (9 Aug 2024)"}
WARM_NIGHT_C, HOT_DAY_C = 28.0, 40.0


def may_stats_hourly(f):
    """Per May: days whose peak felt heat reaches the limit, hours at or above it, and the means."""
    f = f[f.index.month == 5].copy()
    f["hi_c"] = heat_index_c(f["temp_c"].values, f["rh"].values)
    g = f.groupby(f.index.normalize())
    d = pd.DataFrame({"hi_max": g["hi_c"].max(), "n": g["hi_c"].count(), "tmax": g["temp_c"].max(),
                      "tmin": g["temp_c"].min(), "rh": g["rh"].mean()})
    d = d[d["n"] >= 20]                                      # a day needs most of its hours
    y = d.groupby(d.index.year)
    hours = f.groupby(f.index.year)["hi_c"].apply(lambda x: int((x >= SAFE_LIMIT_C).sum()))
    return pd.DataFrame({"days": y.size(), "danger_days": y["hi_max"].apply(lambda x: int((x >= SAFE_LIMIT_C).sum())),
                         "danger_hours": hours, "tmax_mean": y["tmax"].mean(), "tmin_mean": y["tmin"].mean(),
                         "rh_mean": y["rh"].mean()})


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    # station hourly (2016 on), with the humidity check used everywhere
    st = climate.read_station(STATION, 5.5)
    bad = climate.dew_point_c(st["temp_c"].values, st["rh"].values) > climate.DEW_POINT_MAX_C
    st.loc[bad, "rh"] = np.nan
    hourly = may_stats_hourly(st)
    e5 = may_stats_hourly(era5_hourly())
    tmy = climate.read_epw(config.TMYX_EPW)
    design = may_stats_hourly(tmy).iloc[0]
    daily = station_daily()
    may = daily[daily.index.month == 5]
    dy = may.groupby(may.index.year).agg(tmax_mean=("tmax", "mean"), tmin_mean=("tmin", "mean"),
                                         hot_days=("tmax", lambda x: int((x >= HOT_DAY_C).sum())),
                                         warm_nights=("tmin", lambda x: int((x >= WARM_NIGHT_C).sum())),
                                         n_tmax=("tmax", "count"), n_tmin=("tmin", "count"))

    rows = [{"case": "Design weather file (TMYx, May from 1946)", "year": 1946,
             "may_mean_daily_max_c": round(design["tmax_mean"], 1), "may_mean_daily_min_c": round(design["tmin_mean"], 1),
             "may_hot_days_40": int((tmy[tmy.index.month == 5]["temp_c"].resample("D").max() >= HOT_DAY_C).sum()),
             "may_warm_nights_28": int((tmy[tmy.index.month == 5]["temp_c"].resample("D").min() >= WARM_NIGHT_C).sum()),
             "may_danger_days": int(design["danger_days"]), "may_danger_hours": int(design["danger_hours"]),
             "felt_heat_source": "design file"}]
    for year, label in MARKS.items():
        measured = year in hourly.index and hourly.loc[year, "days"] >= 28
        src = hourly if measured else e5
        rows.append({"case": label, "year": year,
                     "may_mean_daily_max_c": round(float(dy.loc[year, "tmax_mean"]), 1),
                     "may_mean_daily_min_c": round(float(dy.loc[year, "tmin_mean"]), 1) if dy.loc[year, "n_tmin"] >= 25 else None,
                     "may_hot_days_40": int(dy.loc[year, "hot_days"]),
                     "may_warm_nights_28": int(dy.loc[year, "warm_nights"]) if dy.loc[year, "n_tmin"] >= 25 else None,
                     "may_danger_days": int(src.loc[year, "danger_days"]), "may_danger_hours": int(src.loc[year, "danger_hours"]),
                     "felt_heat_source": "station (measured)" if measured else "ERA5 (no station hours; undercounts)"})
    table = pd.DataFrame(rows)
    table.to_csv(TAB / "2B_then_now.csv", index=False)

    # chart: days in May with felt heat at or above the limit, every measured year + the design file
    years = [y for y in hourly.index if hourly.loc[y, "days"] >= 28 and 2016 <= y <= 2025]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.bar([0], [design["danger_hours"]], color=cp.T["context"], width=0.7)
    xs = np.arange(2, 2 + len(years))
    colours = [cp.S(2) if y in MARKS else cp.S(1) for y in years]
    ax.bar(xs, [hourly.loc[y, "danger_hours"] for y in years], color=colours, width=0.7)
    for x, y in zip(xs, years):
        ax.text(x, hourly.loc[y, "danger_hours"] + 6, f"{hourly.loc[y, 'danger_hours']}", ha="center", fontsize=7, color=cp.T["muted"])
    ax.text(0, design["danger_hours"] + 6, f"{int(design['danger_hours'])}", ha="center", fontsize=7, color=cp.T["muted"])
    ax.set_xticks([0] + list(xs), ["Design\nfile"] + [str(y) for y in years])
    ax.set_ylim(0, 744 * 0.65)
    ax.set_ylabel(f"Hours in May with felt heat ≥ {SAFE_LIMIT_C:g} °C")
    from matplotlib.patches import Patch
    handles = [Patch(color=cp.T["context"], label="Design weather file (May from 1946)"),
               Patch(color=cp.S(1), label="Recorded May (station)"),
               Patch(color=cp.S(2), label="Policy / build year: case block built (2017), Chennai LHP designed (2020), PMAY-U 2.0 (2024)")]
    ax.legend(handles=handles, loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.5))
    cp.title(ax, f"Hours in May with dangerous felt heat outdoors (heat index ≥ {SAFE_LIMIT_C:g} °C), out of 744")
    source_line(fig, f"Meteostat hourly, {STATION_NAME}, WMO {STATION} (2016-2025; 2015 has no station hours); "
                     "TMYx chennai.epw (climate.onebuilding.org). Heat index after US NWS.")
    save(fig, "2B_01_may_danger_hours")
    summary = {"table": rows, "danger_days_by_year": {int(y): int(hourly.loc[y, "danger_days"]) for y in years},
               "danger_hours_by_year": {int(y): int(hourly.loc[y, "danger_hours"]) for y in years},
               "design_file_danger_days": int(design["danger_days"])}
    (OUT / "summary_2B.json").write_text(json.dumps(summary, indent=2, default=str))
    pd.set_option("display.width", 250)
    print(table.to_string(index=False))
    print(summary["danger_days_by_year"])


if __name__ == "__main__":
    main()
