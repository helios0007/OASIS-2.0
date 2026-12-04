"""Why is OASIS cooler at night, and why does it peak earlier, than the Chennai homes?

scripts/checks/check_climate_trends.py found that the calibrated flat on recorded weather
(Oct 2025 - Apr 2026) has a night mean (20:00-06:00) of 30.2 C (top floor) against
31.2-32.0 C in the Climate Trends 2026 homes, and peaks at 14-17 h against 20-21 h.
This script tests the likely causes one at a time and together:

    windows    shut by day, open 18:00-06:00 (heat, dust, privacy) / open by day, shut at night
               (mosquitoes, security) / instead of open day and night (baseline)
    cooking    LPG stove, 1.5 kW evening meal 19-21 h + breakfast (oasis/build_idf.py: add_cooking)
    city air   measured city-centre offsets (Nungambakkam - airport, season profile) / street AC heat
    neighbours east and west walls shared with flats at the same temperature (mid-row flat)

Each change is scored against the study's published numbers (night mean, evening peak hour,
00-06 h mean, RH). The study's own numbers do not fully agree with each other, so the
target is a direction, not a fit.

Rule: a change to the physics (cooking) must not spoil the measured-home calibration, so it
is re-run on the 12 Dhaka homes and the Delhi homes (calibrate_homes.py settings, no refit).
Behaviour (window hours) and weather do not enter that check: the Dhaka/Delhi homes use
their surveyed window habits and their own measured weather.

    python scripts/checks/check_behaviour.py            Chennai + Dhaka/Delhi check
    python scripts/checks/check_behaviour.py --chennai  Chennai only
Outputs: outputs/behaviour/chennai.csv, monthly.csv, measured_homes.json, behaviour.png
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from oasis.ac_heat import add_ac_heat, city_centre
from oasis.build_idf import build_idf
from oasis.metrics import column
from oasis.params import BASELINE
from oasis.simulate import run
from oasis.weather_file import make_epw
from scripts.checks import check_climate_trends as ct

OUT = config.OUT / "behaviour"
SHUT_BY_DAY = [(6, 1.0), (18, 0.0), (24, 1.0)]        # open 18:00-06:00
SHUT_AT_NIGHT = [(6, 0.0), (22, 1.0), (24, 0.0)]      # open 06:00-22:00
COOKING = {"cooking_w": 1500}
NEIGHBOURS = {"shared_walls": ["east", "west"]}

# name: (parameter changes, weather case)
CASES = {
    "baseline (windows open day and night)": ({}, "airport"),
    "windows shut by day, open 18-06 h": ({"windows_open_steps": SHUT_BY_DAY}, "airport"),
    "windows open by day, shut at night": ({"windows_open_steps": SHUT_AT_NIGHT}, "airport"),
    "cooking 1.5 kW evening": (COOKING, "airport"),
    "city-centre air": ({}, "city"),
    "street AC heat (+1 C nights)": ({}, "street_ac"),
    "neighbours on east and west": (NEIGHBOURS, "airport"),
    "shut by day + cooking": ({"windows_open_steps": SHUT_BY_DAY, **COOKING}, "airport"),
    "shut by day + cooking + city air": ({"windows_open_steps": SHUT_BY_DAY, **COOKING}, "city"),
    "shut by day + cooking + city air + neighbours": (
        {"windows_open_steps": SHUT_BY_DAY, **COOKING, **NEIGHBOURS}, "city"),
    "open day+night + cooking + city air + neighbours": ({**COOKING, **NEIGHBOURS}, "city"),
    "shut at night + city air": ({"windows_open_steps": SHUT_AT_NIGHT}, "city"),
    "shut at night + cooking + city air": ({"windows_open_steps": SHUT_AT_NIGHT, **COOKING}, "city"),
}
# Windows shut at dusk (mosquitoes): open 06:00 until the hour given, then shut
for close in (18, 19, 20, 21):
    CASES[f"shut from {close} h + cooking + city air"] = (
        {"windows_open_steps": [(6, 0.0), (close, 1.0), (24, 0.0)], **COOKING}, "city")
FLOORS = ("top", "middle")
MIDDLE_CASES = ("baseline (windows open day and night)", "shut at night + cooking + city air",
                *(f"shut from {c} h + cooking + city air" for c in (18, 19, 20, 21)), "shut by day + cooking + city air + neighbours",
                "open day+night + cooking + city air + neighbours")
TARGET = {"night_mean_c": 31.6, "evening_peak_hour": 20}   # mid-points of the published ranges


def weather_files():
    """Base .epw per year (as check_climate_trends) and the city / street-AC versions."""
    w, info = ct.weather()
    city = json.loads((config.OUT / "city_weather" / "summary.json").read_text())["profile_24h"]["season"]
    files = {}
    for year, (rs, re_, _) in ct.RUNS.items():
        span = w.loc[f"{year}-{rs[0]:02d}-{rs[1]:02d}": f"{year}-{re_[0]:02d}-{re_[1]:02d} 23:00"]
        base = OUT / "weather" / f"chennai_{year}_airport.epw"
        base.parent.mkdir(parents=True, exist_ok=True)
        make_epw("Chennai", span, base, source="Meenambakkam (Meteostat) + corrected ERA5")
        files[(year, "airport")] = base
        files[(year, "city")] = city_centre(base, base.with_name(f"chennai_{year}_city.epw"), city)
        files[(year, "street_ac")] = add_ac_heat(base, base.with_name(f"chennai_{year}_street_ac.epw"))
    return files, info


def chennai():
    files, info = weather_files()
    jobs = []
    for case, (change, wcase) in CASES.items():
        for floor in FLOORS:
            if floor == "middle" and case not in MIDDLE_CASES:
                continue          # middle floor only for the baseline and the combined cases
            for year, (rs, re_, sf) in ct.RUNS.items():
                p = dict(BASELINE, **change, floor=floor, name=f"behaviour {len(jobs)}",
                         run_start=rs, run_end=re_, score_from=sf)
                tag = f"{len(jobs)}"
                jobs.append((case, floor, year, sf, files[(year, wcase)],
                             build_idf(p, OUT / "runs" / f"{tag}.idf"), OUT / "runs" / tag))
    print(f"Chennai: {len(jobs)} EnergyPlus runs ...")
    with ThreadPoolExecutor(max_workers=8) as pool:
        csvs = list(pool.map(lambda j: run(j[5], j[6], j[4]), jobs))

    frames = []
    for (case, floor, year, sf, *_), csv in zip(jobs, csvs):
        df = pd.read_csv(csv)
        idx = pd.date_range(f"{year}-{sf[0]:02d}-{sf[1]:02d}", periods=len(df), freq="h")
        frames.append(pd.DataFrame({"case": case, "floor": floor,
                                    "t_in": column(df, "Zone Mean Air Temperature").values,
                                    "rh_in": column(df, "Zone Air Relative Humidity").values,
                                    "t_out": column(df, "Site Outdoor Air Drybulb Temperature").values}, index=idx))
    shutil.rmtree(OUT / "runs", ignore_errors=True)
    h = pd.concat(frames)
    h = h[(h.index >= ct.STUDY[0]) & (h.index <= ct.STUDY[1] + " 23:00")]

    rows, monthly = [], []
    for (case, floor), g in h.groupby(["case", "floor"], sort=False):
        m = ct.metrics(g["t_in"], g["rh_in"])
        prof = g["t_in"].groupby(g.index.hour).mean()
        rows.append({"case": case, "floor": floor, **{k: m[k] for k in (
            "night_mean_c", "early_morning_mean_c", "evening_peak_c", "evening_peak_hour", "daily_peak_hour",
            "profile_range_c", "hours_over_32c", "mean_rh_pct")},
            "night_gap_c": round(m["night_mean_c"] - TARGET["night_mean_c"], 1),
            "t_at_20h_minus_14h_c": round(float(prof[20] - prof[14]), 2)})
        for mon, gm in g.groupby(g.index.to_period("M")):
            n = gm[(gm.index.hour >= 20) | (gm.index.hour < 6)]
            monthly.append({"case": case, "floor": floor, "month": str(mon),
                            "night_mean_c": round(float(n["t_in"].mean()), 1),
                            "peak_hour": int(gm["t_in"].groupby(gm.index.hour).mean().idxmax())})
    table = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "chennai.csv", index=False)
    pd.DataFrame(monthly).to_csv(OUT / "monthly.csv", index=False)
    plot(h, OUT / "behaviour.png")
    pd.set_option("display.width", 250)
    print(table.to_string(index=False))
    return table, info


def plot(h, png):
    show = ["baseline (windows open day and night)", "windows shut by day, open 18-06 h",
            "cooking 1.5 kW evening", "city-centre air",
            "windows open by day, shut at night", "shut from 20 h + cooking + city air"]
    colours = ["#555555", "#2980b9", "#e67e22", "#16a085", "#c0392b", "#8e44ad"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for case, c in zip(show, colours):
        g = h[(h["case"] == case) & (h["floor"] == "top")]["t_in"]
        ax.plot(range(24), g.groupby(g.index.hour).mean(), color=c, lw=2, label=case)
    ax.fill_between(range(0, 7), 33.8, 34.0, color="#f39c12", alpha=0.5, label="study 00-06 h: 33.8-34.0 °C")
    ax.axhspan(31.2, 32.0, xmin=0, xmax=1, color="#f39c12", alpha=0.15, label="study night mean 31.2-32.0 °C")
    ax.scatter([20.5], [34.7], color="#f39c12", edgecolor="k", s=60, zorder=5, label="study peak 20-21 h: 34.7 °C")
    ax.set(xlabel="hour of the day", ylabel="indoor air temperature (°C)", xticks=range(0, 24, 3),
           title="Top floor, average day 1 Oct 2025 - 30 Apr 2026: what moves OASIS towards the Chennai homes")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig(png, dpi=150)
    plt.close(fig)


def measured_homes():
    """Dhaka (fit city) and Delhi (check) homes with and without the cooking gain."""
    from scripts.calibration import calibrate_homes as ch
    fitted = json.loads((ch.OUT / "afn" / "summary.json").read_text())
    best, target = fitted.get("adopted", fitted["best"]), fitted["target"]
    out = {}
    for city in ("Dhaka", "Delhi"):
        year, run_start, fit, check, epw, homes, ind, params = ch.prepare(city, "afn")
        for label, extra in (("as calibrated", {}), ("+ cooking 1.5 kW", COOKING)):
            designs = [dict(p, **best, **extra, name=f"home {i}") for i, p in enumerate(params)]
            sims = ch.simulate(designs, OUT / "runs_homes", epw, year, run_start)
            table = ch.score_rows([(i, best) for i in range(len(params))], sims, homes, ind, fit, check, target)
            d = ch.describe(table, target)
            out[f"{city}, {label}"] = {k: d[k] for k in ("fit_rmse_c", "fit_bias_c", "check_rmse_c", "check_bias_c",
                                                          "peak_hour_sim", "peak_hour_meas")} | {"homes": len(homes)}
            print(f"{city:5s} {label:18s} {out[f'{city}, {label}']}")
    (OUT / "measured_homes.json").write_text(json.dumps({"settings": best, "results": out}, indent=2))
    return out


def headline():
    """What the closest habit does to the headline: safe hours in the 1-7 May 2024 heatwave
    with the 20-21 h power cut (same scoring as scripts/simulate/run_heatwave.py)."""
    from datetime import date, timedelta
    from oasis import scenario
    from oasis.metrics import safe_hours
    first = date(2024, 5, 1)
    start, end = first - timedelta(days=config.SPINUP_DAYS), first + timedelta(days=6)
    habits = {"baseline (open day and night)": {},
              "shut from 20 h + cooking": {"windows_open_steps": [(6, 0.0), (20, 1.0), (24, 0.0)], **COOKING}}
    jobs = []
    for hname, change in habits.items():
        for floor in FLOORS:
            for wcase in ("airport", "city"):
                p = dict(BASELINE, **change, floor=floor, name=f"headline {len(jobs)}",
                         run_start=(start.month, start.day), run_end=(end.month, end.day),
                         score_from=(first.month, first.day))
                tag = f"h{len(jobs)}"
                jobs.append((hname, floor, wcase, scenario.weather_file(wcase),
                             build_idf(p, OUT / "runs" / f"{tag}.idf"), OUT / "runs" / tag))
    with ThreadPoolExecutor(max_workers=8) as pool:
        csvs = list(pool.map(lambda j: run(j[4], j[5], j[3]), jobs))
    rows = []
    for (hname, floor, wcase, *_), csv in zip(jobs, csvs):
        sm, _ = safe_hours(csv)
        rows.append({"habit": hname, "floor": floor, "air": wcase, "safe_hours": sm["safe_hours"],
                     "max_heat_index_c": sm.get("max_heat_index_c")})
    shutil.rmtree(OUT / "runs", ignore_errors=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "headline.csv", index=False)
    print(t.to_string(index=False))
    return t


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table, info = chennai()
    head = headline()
    saved = OUT / "measured_homes.json"
    if "--chennai" in sys.argv:          # keep the last measured-home check
        homes = json.loads(saved.read_text())["results"] if saved.exists() else None
    else:
        homes = measured_homes()
    (OUT / "summary.json").write_text(json.dumps({
        "target": TARGET, "weather": info, "chennai": table.to_dict("records"),
        "heatwave_headline": head.to_dict("records"), "measured_homes": homes}, indent=2))


if __name__ == "__main__":
    main()
