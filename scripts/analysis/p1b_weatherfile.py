"""Part 1B: the weather homes are designed for vs the weather they get.

    design file   the TMYx typical-year file for Chennai airport (climate.onebuilding.org,
                  config.TMYX_EPW). Its header says which year each month was taken from.
    reality       May 2024 measured at the same station (Meteostat hourly, Meenambakkam).

Daily max air temperature, night minimum (20:00-06:00), daily mean humidity and daily max felt
heat (heat index), May 1-31 in both. Charts -> outputs/analysis/figures/1B_*.png

    python scripts/analysis/p1b_weatherfile.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import config
from oasis import climate
from oasis import climate_plots as cp
from oasis.metrics import SAFE_LIMIT_C, heat_index_c
from scripts.analysis.p1a_longterm import THEME, ACCESSED, FIG, OUT, STATION, STATION_NAME, TAB, save, source_line

YEAR = 2024
NIGHT = (20, 6)


def design_file():
    """The typical-year file, its header facts and its hourly frame."""
    head = config.TMYX_EPW.read_text(errors="replace").splitlines()[:8]
    loc = head[0].split(",")
    comment = next(l for l in head if l.startswith("COMMENTS 1"))
    years = dict(re.findall(r"(\w{3})=(\d{4})", comment))
    period = re.search(r"Period of Record=(\d{4})-(\d{4})", comment)
    info = {"file": config.TMYX_EPW.name, "station": loc[1], "wmo": loc[5], "source": loc[4],
            "period_of_record": f"{period.group(1)}-{period.group(2)}" if period else "UNVERIFIED",
            "month_years": years, "may_from": years.get("May"),
            "comment": comment.split(",", 1)[1].strip('"')}
    return info, climate.read_epw(config.TMYX_EPW)


def measured_may():
    f = climate.read_station(STATION, 5.5)
    bad = climate.dew_point_c(f["temp_c"].values, f["rh"].values) > climate.DEW_POINT_MAX_C
    f.loc[bad, "rh"] = np.nan
    return f[(f.index.year == YEAR) & (f.index.month == 5)]


def daily(f):
    f = f.copy()
    f["hi_c"] = heat_index_c(f["temp_c"].values, f["rh"].values)
    night = f[(f.index.hour >= NIGHT[0]) | (f.index.hour < NIGHT[1])]
    # a night belongs to the evening it starts on
    night_day = (night.index - pd.Timedelta(hours=NIGHT[1])).normalize()
    d = pd.DataFrame({"tmax_c": f["temp_c"].resample("D").max(), "rh_mean_pct": f["rh"].resample("D").mean(),
                      "hi_max_c": f["hi_c"].resample("D").max(), "hours": f["temp_c"].resample("D").count()})
    d["night_min_c"] = night["temp_c"].groupby(night_day).min().reindex(d.index)
    d.index = d.index.day
    return d[d.index <= 31]


def chart(design, real, col, ylabel, title_text, name, info, limit=None):
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.plot(design.index, design[col], color=cp.T["context"], lw=1.8,
            label=f"Design weather file (TMYx): May taken from {info['may_from']}")
    ax.plot(real.index, real[col], color=cp.S(2), lw=1.8, marker="o", ms=2.5, label=f"Measured, May {YEAR}")
    if limit:
        ax.axhline(limit[0], color=cp.T["critical"], ls="--", lw=1, label=limit[1])
    ax.set_xlim(0.5, 31.5)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 31])
    ax.set_xlabel("Day of May")
    ax.set_ylabel(ylabel)
    ax.legend(loc="lower center", ncol=2 if not limit else 1, bbox_to_anchor=(0.5, -0.5 if limit else -0.42))
    cp.title(ax, title_text)
    source_line(fig, f"{info['file']} ({info['source']}, {STATION_NAME}; climate.onebuilding.org), header: "
                     f"\"{info['comment'][:120]}...\"; Meteostat hourly, WMO {STATION}, May {YEAR}.")
    save(fig, name)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    info, tmy = design_file()
    d_design = daily(tmy[tmy.index.month == 5])
    d_real = daily(measured_may())
    chart(d_design, d_real, "tmax_c", "Daily maximum (°C)", "Daily maximum air temperature, May",
          "1B_01_daily_max", info)
    chart(d_design, d_real, "night_min_c", "Night minimum (°C)", "Night minimum air temperature (20:00-06:00), May",
          "1B_02_night_min", info)
    chart(d_design, d_real, "hi_max_c", "Daily maximum felt heat (°C)", "Daily maximum felt heat (heat index), May",
          "1B_03_daily_max_felt_heat", info, limit=(SAFE_LIMIT_C, f"{SAFE_LIMIT_C:g} °C: danger (US NWS)"))
    table = pd.concat({"design_file": d_design, f"may_{YEAR}": d_real}, axis=1).round(1)
    table.to_csv(TAB / "1B_may_daily.csv")
    month = {k: {"tmax_mean_c": round(float(v["tmax_c"].mean()), 1),
                 "night_min_mean_c": round(float(v["night_min_c"].mean()), 1),
                 "rh_mean_pct": round(float(v["rh_mean_pct"].mean()), 1),
                 "hi_max_mean_c": round(float(v["hi_max_c"].mean()), 1),
                 "days_hi_over_41": int((v["hi_max_c"] >= SAFE_LIMIT_C).sum()),
                 "nights_min_28_or_more": int((v["night_min_c"] >= 28).sum())}
             for k, v in (("design_file", d_design), (f"may_{YEAR}", d_real))}
    summary = {"design_file": info, "may": month, "measured_days_with_24_h": int((d_real["hours"] >= 24).sum())}
    (OUT / "summary_1B.json").write_text(json.dumps(summary, indent=2))
    src = json.loads((OUT / "sources_1A.json").read_text())
    src["tmyx"] = {"name": f"TMYx typical-year weather file, {info['station']} (WMO {info['wmo']}), period of record "
                           f"{info['period_of_record']}; May from {info['may_from']}",
                   "url": "https://climate.onebuilding.org", "accessed": ACCESSED,
                   "used_for": "The design weather file, May compared with May 2024"}
    (OUT / "sources_1A.json").write_text(json.dumps(src, indent=2))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
