"""OASIS against the Climate Trends / SRIHER Chennai indoor study (Oct 2025 - Apr 2026).

The study (Climate Trends 2026, "Nighttime Thermal Stress in Low- and Middle-Income
Housing in India") logged indoor air temperature and humidity every minute in 50
Chennai homes, almost all with concrete roofs. Only summary numbers are published
(no raw data, no outdoor data, floors not given). This script runs the calibrated
OASIS flat over the same months on recorded weather and puts its numbers beside
the published ones, so the gap can be read either way.

Published numbers compared (report pages, section):
    mean indoor 00:00-06:00          33.8 - 34.0 C      p8, 3.1 (diurnal profile)
    hour and value of the evening peak  20:00-21:00, ~34.7 C  p8, 3.1
    night mean 20:00-06:00 (NHRI)    31.2 - 32.0 C      p14, 3.5
    mean indoor RH                   76 - 77 %          p14, 3.5
    hours >= 32 C over the study     3,000 - 5,000 (most homes), 5,700-5,800 worst  p9, 3.2

Weather: Chennai Meenambakkam (WMO 43279, Meteostat) as in scripts/data/get_heatwave.py.
The Meteostat file ends on 19 Feb 2026, so 19 Feb - 30 Apr 2026 is ERA5 at the airport
(Open-Meteo), corrected by the mean station - ERA5 difference for each hour of the day
in the same weeks of 2023-2025 (temperature and dew point; wind scaled). That part is
marked in the output.

Model: oasis.params.BASELINE (calibrated, windows open day and night, ceiling fan),
top and middle floor. EnergyPlus runs stay inside one calendar year, so two runs:
24 Sep - 31 Dec 2025 (scored from 1 Oct) and 1 Jan - 30 Apr 2026 (EnergyPlus warm-up only).

    python scripts/checks/check_climate_trends.py
Outputs: outputs/climate_trends/summary.json, monthly.csv, hourly.csv, compare.png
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
from oasis.build_idf import build_idf
from oasis.metrics import column
from oasis.params import BASELINE
from oasis.simulate import run
from oasis.weather_file import SITES, make_epw
from scripts.data import get_heatwave

OUT = config.OUT / "climate_trends"
RAW = get_heatwave.RAW
STUDY = ("2025-10-01", "2026-04-30")
ERA5_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}"
            "&start_date={start}&end_date={end}&hourly=temperature_2m,dew_point_2m,"
            "wind_speed_10m,wind_direction_10m,surface_pressure,shortwave_radiation"
            "&wind_speed_unit=ms&timezone=Asia%2FKolkata")
FIT_YEARS = (2023, 2024, 2025)          # years used to correct ERA5 for 19 Feb - 30 Apr

# Published by the study (Climate Trends 2026), as ranges (low, high)
REPORTED = {
    "early_morning_mean_c": (33.8, 34.0),     # 00:00-06:00 on the diurnal profile
    "evening_peak_c": (34.7, 34.7),           # "close to 34.7 C"
    "evening_peak_hour": (20, 20),            # "between 20:00 and 21:00"
    "night_mean_c": (31.2, 32.0),             # NHRI, 20:00-06:00
    "mean_rh_pct": (76, 77),
    "hours_over_32c": (3000, 5000),           # "large majority of the households"
}

DESIGNS = {"top floor": {"floor": "top"}, "middle floor": {"floor": "middle"}}
RUNS = {   # name: (run start, run end, first scored day)
    "2025": ((9, 24), (12, 31), (10, 1)),
    "2026": ((1, 1), (4, 30), (1, 1)),
}


def era5(start, end):
    _, _, lat, lon, _, _ = SITES["Chennai"]
    path = RAW / f"era5_full_chennai_{start}_{end}.json"
    e = json.loads(get_heatwave.download(ERA5_URL.format(lat=lat, lon=lon, start=start, end=end), path).read_text())
    e = pd.DataFrame(e["hourly"])
    # instantaneous values at hh:00 -> hour starting hh:00 is close enough for air;
    # sunlight is the mean of the hour before, as in get_heatwave.era5_sunlight
    e.index = pd.to_datetime(e["time"])
    return e


def rh_from(t, td):
    """Relative humidity (%) from air and dew-point temperature (Magnus)."""
    a, b = 17.625, 243.04
    return (100 * np.exp(a * td / (b + td)) / np.exp(a * t / (b + t))).clip(0, 100)


def weather():
    """Hourly weather 24 Sep 2025 - 30 Apr 2026: station, then corrected ERA5."""
    st = get_heatwave.station()
    last = st.index.max().floor("D")                         # last full station day starts here
    e = era5("2025-09-20", "2026-04-30")
    w = st.loc["2025-09-20": last - pd.Timedelta(hours=1)].copy()

    # Correction per hour of the day from the same weeks of earlier years
    diffs = []
    for y in FIT_YEARS:
        ey = era5(f"{y}-{last.month:02d}-{last.day:02d}", f"{y}-04-30")
        sy = st.loc[f"{y}-{last.month:02d}-{last.day:02d}": f"{y}-04-30 23:00"]
        j = sy.join(ey, how="inner")
        diffs.append(pd.DataFrame({"dt": j["temp_c"] - j["temperature_2m"],
                                   "dtd": j["dewpoint_c"] - j["dew_point_2m"],
                                   "ws": j["wind_ms"], "we": j["wind_speed_10m"]}, index=j.index))
    d = pd.concat(diffs)
    by_hour = d.groupby(d.index.hour)[["dt", "dtd"]].mean()
    wind_scale = d["ws"].mean() / d["we"].mean()

    f = e.loc[last:].copy()
    h = f.index.hour
    t = f["temperature_2m"].values + by_hour.loc[h, "dt"].values
    td = f["dew_point_2m"].values + by_hour.loc[h, "dtd"].values
    fill = pd.DataFrame({"temp_c": t, "dewpoint_c": td, "rh": rh_from(t, td),
                         "wind_ms": f["wind_speed_10m"].values * wind_scale,
                         "wind_dir_deg": f["wind_direction_10m"].values,
                         "pressure_pa": f["surface_pressure"].values * 100}, index=f.index)
    w = pd.concat([w, fill])
    w = w[~w.index.duplicated()].asfreq("h")
    ghi = e["shortwave_radiation"].copy()
    ghi.index = ghi.index - pd.Timedelta(hours=1)            # mean of the hour before -> hour starting
    w["ghi_wm2"] = ghi.reindex(w.index)
    info = {"station_until": str(last.date()), "era5_from": str(last.date()),
            "era5_correction_years": list(FIT_YEARS),
            "era5_temp_correction_c_by_hour": by_hour["dt"].round(2).tolist(),
            "era5_dewpoint_correction_c_by_hour": by_hour["dtd"].round(2).tolist(),
            "era5_wind_scale": round(float(wind_scale), 2)}
    return w, info


def simulate(w):
    """Top and middle floor, both years. Returns hourly frame (local time, hour starting)."""
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for year, (rs, re_, sf) in RUNS.items():
        span = w.loc[f"{year}-{rs[0]:02d}-{rs[1]:02d}": f"{year}-{re_[0]:02d}-{re_[1]:02d} 23:00"]
        epw = OUT / f"chennai_{year}.epw"
        missing = make_epw("Chennai", span, epw,
                           source="Meenambakkam WMO 43279 (Meteostat) + ERA5 (Open-Meteo), corrected")
        if len(missing):
            print(f"{year}: {len(missing)} hours still missing after filling short gaps")
        for dname, change in DESIGNS.items():
            p = dict(BASELINE, **change, name=f"CT {year} {dname}", run_start=rs, run_end=re_, score_from=sf)
            tag = f"{year}_{dname.split()[0]}"
            jobs.append((year, dname, sf, epw, build_idf(p, OUT / "runs" / f"{tag}.idf"), OUT / "runs" / tag))
    with ThreadPoolExecutor(max_workers=4) as pool:
        csvs = list(pool.map(lambda j: run(j[4], j[5], j[3]), jobs))

    frames = []
    for (year, dname, sf, *_), csv in zip(jobs, csvs):
        df = pd.read_csv(csv)
        idx = pd.date_range(f"{year}-{sf[0]:02d}-{sf[1]:02d}", periods=len(df), freq="h")
        frames.append(pd.DataFrame({"design": dname, "t_in": column(df, "Zone Mean Air Temperature").values,
                                    "rh_in": column(df, "Zone Air Relative Humidity").values,
                                    "t_out": column(df, "Site Outdoor Air Drybulb Temperature").values},
                                   index=idx))
    shutil.rmtree(OUT / "runs", ignore_errors=True)
    h = pd.concat(frames)
    h = h[(h.index >= STUDY[0]) & (h.index <= STUDY[1] + " 23:00")]
    h.index.name = "time"
    return h


def metrics(t, rh=None):
    """The study's indicators for one hourly series (local time, hour starting)."""
    hour = t.index.hour
    prof = t.groupby(hour).mean()
    night = (hour >= 20) | (hour < 6)
    evening = prof.loc[17:23]
    m = {"mean_c": t.mean(), "early_morning_mean_c": t[hour < 6].mean(),
         "night_mean_c": t[night].mean(), "evening_peak_c": evening.max(),
         "evening_peak_hour": int(evening.idxmax()), "daily_peak_hour": int(prof.idxmax()),
         "profile_range_c": prof.max() - prof.min(),
         "hours_over_32c": int((t >= 32).sum()), "hours_over_35c": int((t >= 35).sum()),
         "share_night_hours_below_31c_pct": 100 * (t[night] < 31).mean(),
         "hours_in_period": int(t.notna().sum())}
    if rh is not None:
        m["mean_rh_pct"] = rh.mean()
        m["night_mean_rh_pct"] = rh[night].mean()
    return {k: round(float(v), 1) if isinstance(v, float) else v for k, v in m.items()}


def plot(h, png):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    ax = axes[0]
    out = h[h["design"] == "top floor"]["t_out"]
    for dname, c in (("top floor", "#c0392b"), ("middle floor", "#2980b9")):
        t = h[h["design"] == dname]["t_in"]
        ax.plot(range(24), t.groupby(t.index.hour).mean(), color=c, lw=2, label=f"OASIS {dname}")
    ax.plot(range(24), out.groupby(out.index.hour).mean(), color="grey", ls="--", label="outdoor air (airport)")
    ax.fill_between(range(0, 7), 33.8, 34.0, color="#f39c12", alpha=0.5, label="study, 00-06 h: 33.8-34.0 °C")
    ax.scatter([20.5], [34.7], color="#f39c12", edgecolor="k", zorder=5, s=60, label="study, peak 20-21 h: 34.7 °C")
    ax.set(xlabel="hour of the day", ylabel="indoor air temperature (°C)", xticks=range(0, 24, 3),
           title="Average day, 1 Oct 2025 - 30 Apr 2026")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3)

    ax = axes[1]
    months = pd.period_range("2025-10", "2026-04", freq="M")
    x = np.arange(len(months))
    for k, (dname, c) in enumerate((("top floor", "#c0392b"), ("middle floor", "#2980b9"))):
        t = h[h["design"] == dname]["t_in"]
        nm = t[(t.index.hour >= 20) | (t.index.hour < 6)].groupby(t[(t.index.hour >= 20) | (t.index.hour < 6)].index.to_period("M")).mean()
        ax.bar(x + (k - 0.5) * 0.38, nm.reindex(months).values, 0.38, color=c, label=f"OASIS {dname}")
    o = out[(out.index.hour >= 20) | (out.index.hour < 6)]
    ax.plot(x, o.groupby(o.index.to_period("M")).mean().reindex(months).values, "k--o", ms=4, label="outdoor air")
    ax.axhspan(31.2, 32.0, color="#f39c12", alpha=0.45, label="study, night mean 31.2-32.0 °C (whole period)")
    ax.set(xticks=x, xticklabels=[m.strftime("%b") for m in months], ylim=(18, 36),
           ylabel="night mean 20:00-06:00 (°C)", title="Night mean by month")
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(alpha=0.3, axis="y")
    fig.suptitle("OASIS (calibrated flat, recorded weather) vs Climate Trends 2026 Chennai homes (published summary)",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(png, dpi=150)
    plt.close(fig)


def main():
    w, info = weather()
    h = simulate(w)
    out = h[h["design"] == "top floor"]["t_out"]
    res = {"outdoor air (airport)": metrics(out)}
    for dname in DESIGNS:
        d = h[h["design"] == dname]
        res[f"OASIS {dname}"] = metrics(d["t_in"], d["rh_in"])

    rows = []
    for dname in DESIGNS:
        d = h[h["design"] == dname]
        for m, g in d.groupby(d.index.to_period("M")):
            mm = metrics(g["t_in"], g["rh_in"])
            rows.append({"design": dname, "month": str(m), **{k: mm[k] for k in (
                "mean_c", "night_mean_c", "early_morning_mean_c", "evening_peak_c", "evening_peak_hour",
                "hours_over_32c", "mean_rh_pct")}, "outdoor_night_mean_c": round(float(
                    g["t_out"][(g.index.hour >= 20) | (g.index.hour < 6)].mean()), 1)})
    monthly = pd.DataFrame(rows)

    OUT.mkdir(parents=True, exist_ok=True)
    h.round(2).to_csv(OUT / "hourly.csv")
    monthly.to_csv(OUT / "monthly.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps({
        "study": "Climate Trends (2026), Nighttime Thermal Stress in Low- and Middle-Income Housing in India; "
                 "50 Chennai homes, 1-min logging, Oct 2025 - Apr 2026; summary numbers only",
        "period": STUDY, "weather": info, "reported": REPORTED, "results": res}, indent=2))
    plot(h, OUT / "compare.png")

    pd.set_option("display.width", 200)
    keys = ["early_morning_mean_c", "night_mean_c", "evening_peak_c", "evening_peak_hour", "daily_peak_hour",
            "hours_over_32c", "hours_over_35c", "mean_rh_pct", "share_night_hours_below_31c_pct", "hours_in_period"]
    table = pd.DataFrame({k: {kk: v.get(kk, "") for kk in keys} for k, v in res.items()})
    table["study (reported)"] = [f"{REPORTED[k][0]}-{REPORTED[k][1]}" if k in REPORTED else "" for k in keys]
    print(table.to_string())
    print(monthly.to_string(index=False))


if __name__ == "__main__":
    main()
