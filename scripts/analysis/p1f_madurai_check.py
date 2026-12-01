"""Part 1F: is Madurai a harder case than Chennai? Measured felt heat at both airports, 2016-2025.

Why: Climate Central (2026) shows Madurai's humid-heat days (wet bulb >= 25 C, ERA5) rising
57 -> 200 a year since the 1970s, against Chennai's 205 -> 257. This checks the danger OASIS
uses (US NWS heat index >= 41 C) on measured station hours, same data and checks as Part 2B.

    Chennai  Meenambakkam airport, WMO 43279
    Madurai  Madurai airport, WMO 43360 (43359 is 0.5 km from town but has gaps; 2025 ends in Jun)
Data: Meteostat bulk hourly (oasis/climate.read_station), humidity dropped above DEW_POINT_MAX_C.

Outputs: outputs/analysis/tables/1F_madurai_vs_chennai.csv, outputs/analysis/summary_1F.json

    python scripts/analysis/p1f_madurai_check.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root
import json

import numpy as np
import pandas as pd

import config
from oasis import climate
from oasis.metrics import SAFE_LIMIT_C, heat_index_c

STATIONS = {"Chennai": "43279", "Madurai": "43360"}
OUT = config.OUT / "analysis"
WB_DAY_C = 25.0            # Climate Central's dangerous humid-heat day (daily maximum wet bulb)
WARM_NIGHT_C, HOT_DAY_C = 28.0, 40.0
MIN_DAY_HOURS = 20         # a day needs most of its hours to count


def load(sid):
    st = climate.read_station(sid, 5.5)
    bad = climate.dew_point_c(st["temp_c"].values, st["rh"].values) > climate.DEW_POINT_MAX_C
    st.loc[bad, "rh"] = np.nan
    st = st.dropna(subset=["temp_c", "rh"]).copy()
    st["hi"] = heat_index_c(st["temp_c"].values, st["rh"].values)
    st["wb"] = climate.wet_bulb_c(st["temp_c"].values, st["rh"].values)
    return st


def per_year(st):
    rows = {}
    for y, f in st.groupby(st.index.year):
        days = f.groupby(f.index.normalize())
        full = days.filter(lambda d: len(d) >= MIN_DAY_HOURS)
        d = full.groupby(full.index.normalize())
        night = f[(f.index.hour >= 20) | (f.index.hour < 6)]
        danger = f["hi"] >= SAFE_LIMIT_C
        rows[y] = {"hours_observed": len(f), "danger_hours": int(danger.sum()),
                   "danger_hours_scaled": int(round(danger.mean() * 8760)),   # gaps filled at the year's rate
                   "danger_days": int((d["hi"].max() >= SAFE_LIMIT_C).sum()),
                   "night_danger_hours": int((night["hi"] >= SAFE_LIMIT_C).sum()),
                   "wb25_days": int((d["wb"].max() >= WB_DAY_C).sum()),
                   "warm_nights": int((d["temp_c"].min() >= WARM_NIGHT_C).sum()),
                   "hot_days": int((d["temp_c"].max() >= HOT_DAY_C).sum()),
                   "full_days": int(d.ngroups)}
    return pd.DataFrame(rows).T


def main():
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    tables, summary = {}, {"stations": STATIONS, "limit_c": SAFE_LIMIT_C, "cities": {}}
    for city, sid in STATIONS.items():
        st = load(sid)
        t = per_year(st)
        tables[city] = t
        may = st[st.index.month == 5]
        summary["cities"][city] = {
            "mean": {k: round(float(t[k].mean()), 1) for k in t.columns},
            "by_year": {int(y): {k: int(v) for k, v in r.items()} for y, r in t.iterrows()},
            "share_hours_danger_by_month_pct": {int(m): round(float(v), 1) for m, v in
                                                 st.groupby(st.index.month)["hi"].apply(lambda x: (x >= SAFE_LIMIT_C).mean() * 100).items()},
            "may_heat_index_by_hour": {int(h): round(float(v), 1) for h, v in may.groupby(may.index.hour)["hi"].mean().items()},
            "may_temp_by_hour": {int(h): round(float(v), 1) for h, v in may.groupby(may.index.hour)["temp_c"].mean().items()},
            "may_rh_by_hour": {int(h): round(float(v), 1) for h, v in may.groupby(may.index.hour)["rh"].mean().items()},
            "apr_jun_mean_temp_c": round(float(st[st.index.month.isin([4, 5, 6])]["temp_c"].mean()), 1),
            "apr_jun_mean_rh": round(float(st[st.index.month.isin([4, 5, 6])]["rh"].mean()), 1),
        }
        print(f"== {city} (WMO {sid})\n{t.to_string()}")
    pd.concat(tables, names=["city", "year"]).to_csv(OUT / "tables" / "1F_madurai_vs_chennai.csv")
    (OUT / "summary_1F.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    for k in ("danger_hours_scaled", "danger_days", "night_danger_hours", "wb25_days", "warm_nights", "hot_days"):
        print(f"{k:22s}", *(summary["cities"][c]["mean"][k] for c in STATIONS))


if __name__ == "__main__":
    main()
