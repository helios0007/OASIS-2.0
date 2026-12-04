"""One flat, one design decision: as built vs white roof coating, with and without the evening cut.

The external adviser's framing for the final review (2026-12-03): one flat, one change, the same
recorded weather (1-7 May 2024, airport, 7 spin-up days), scored with the evening power cut
(20-21 h, fan off) and without it, so the cut's effect is told apart from the heatwave's. Reports
both the safe hours (heat index < 41 C) and the evening peak, plus the extended heat index
(Lu & Romps 2022) as the alternative threshold check.

EnergyPlus does not model the fan: the cut only removes the fan's cooling credit in its hour
(oasis/metrics.py), so each design is one simulation scored twice.

    python scripts/simulate/run_decision.py
Outputs: outputs/decision/results.csv, hourly.csv, evening.csv, summary.json
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd

import config
from oasis.build_idf import build_idf
from oasis.metrics import SAFE_LIMIT_C, safe_hours
from oasis.params import BASELINE, INTERVENTIONS
from oasis.simulate import run
from scripts.simulate.run_heatwave import INFO, SPINUP_DAYS

OUT = config.OUT / "decision"
EPW = config.ROOT / "data" / "weather" / "chennai_heatwave.epw"
FLAT = {"floor": "top"}                                   # the top-floor flat (worst case, roof exposed)
DESIGNS = {"as built": {}, "white roof coating": INTERVENTIONS["cool_roof"]}
CUTS = {"no power cut": [], "power cut 20-21 h": list(range(config.CUT_START_HOUR, config.CUT_END_HOUR))}
EVENING = list(range(17, 24))                             # hours shown on the evening chart


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    first = date.fromisoformat(json.loads(INFO.read_text())["week"]["start"])
    start, end = first - timedelta(days=SPINUP_DAYS), first + timedelta(days=6)
    jobs = []
    for i, (dname, change) in enumerate(DESIGNS.items()):      # eppy: build sequentially
        p = dict(BASELINE, **FLAT, **change, name=dname, run_start=(start.month, start.day),
                 run_end=(end.month, end.day), score_from=(first.month, first.day))
        jobs.append((dname, build_idf(p, OUT / "runs" / f"{i}.idf"), OUT / "runs" / str(i)))
    with ThreadPoolExecutor(max_workers=2) as pool:
        csvs = list(pool.map(lambda j: run(j[1], j[2], EPW), jobs))

    rows, hourly = [], []
    for (dname, *_), csv in zip(jobs, csvs):
        week = OUT / f"week_{len(rows)}.csv"
        pd.read_csv(csv).tail(7 * 24).reset_index(drop=True).to_csv(week, index=False)
        for cname, hours in CUTS.items():
            s, h = safe_hours(week, hours)
            ev = h[h["hour"] == config.CUT_START_HOUR]
            rows.append({"design": dname, "power_cut": cname, "safe_hours": s["safe_hours"],
                         "safe_hours_extended_hi": s["safe_hours_extended_hi"],
                         "evening_20h_mean_hi_c": round(float(ev["heat_index"].mean()), 1),
                         "evening_20h_max_hi_c": round(float(ev["heat_index"].max()), 1),
                         "evening_20h_mean_ext_hi_c": round(float(ev["heat_index_ext"].mean()), 1),
                         "evening_20h_mean_air_c": round(float(ev["t_in"].mean()), 1),
                         "nights_20h_in_danger": int((ev["heat_index"] >= SAFE_LIMIT_C).sum()),
                         "max_heat_index_c": s["max_heat_index_c"], "mean_indoor_temp_c": s["mean_indoor_temp_c"]})
            hourly.append(h.assign(design=dname, power_cut=cname))
        week.unlink()
    shutil.rmtree(OUT / "runs", ignore_errors=True)

    table = pd.DataFrame(rows)
    hh = pd.concat(hourly)
    evening = (hh[hh["hour"].isin(EVENING)].groupby(["design", "power_cut", "hour"])
               [["heat_index", "heat_index_ext", "t_in"]].mean().round(2).reset_index())
    table.to_csv(OUT / "results.csv", index=False)
    hh.round(2).to_csv(OUT / "hourly.csv", index=False)
    evening.to_csv(OUT / "evening.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps({
        "flat": "top floor, windows open day and night, no AC", "weather": "recorded heatwave 1-7 May 2024 (airport)",
        "limit_c": SAFE_LIMIT_C, "cut_hours": CUTS["power cut 20-21 h"], "results": rows}, indent=2))
    pd.set_option("display.width", 250)
    print(table.to_string(index=False))
    print(evening.pivot_table(index="hour", columns=["design", "power_cut"], values="heat_index").to_string())


if __name__ == "__main__":
    main()
