"""Future weather by morphing a recorded weather file (Belcher, Hacker & Powell 2005).

The method of CCWorldWeatherGen and the Future Weather Generator, with newer climate models:
    climate change   CMIP6 HighResMIP models (25-50 km), daily, from the Open-Meteo climate API
                     (https://open-meteo.com/en/docs/climate-api). These runs follow the
                     high-emissions path (SSP5-8.5) and stop in 2050: an upper case.
    change           each model's monthly mean of PERIODS minus the same model's BASELINE years,
                     so each model's own bias cancels; the ensemble mean is applied, the
                     spread between models is reported.
    morphing         air temperature: shift + stretch  T' = T + dTmean + a (T - <T>m),
                     a = (dTmax - dTmin) / (<Tmax>m - <Tmin>m)   (keeps the daily swing honest)
                     relative humidity: shift; dew point recomputed from T' and RH'
                     sunlight (total, direct, diffuse): scaled by the change in daily sunlight
                     wind speed: scaled
The hour-to-hour pattern of the recorded week stays: the future file is "the same heatwave in a
warmer climate", not a new weather sequence.

    future.make(base_epw, lat, lon, out_dir)  ->  {period: path}, summary
"""
import json
import math
import urllib.request

import numpy as np
import pandas as pd

import config

RAW = config.ROOT / "data" / "weather" / "raw"
API = ("https://climate-api.open-meteo.com/v1/climate?latitude={lat:.4f}&longitude={lon:.4f}"
       "&start_date=2015-01-01&end_date=2050-12-31&models={models}&daily=temperature_2m_mean,"
       "temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,shortwave_radiation_sum,wind_speed_10m_mean")
MODELS = ["CMCC_CM2_VHR4", "FGOALS_f3_H", "HiRAM_SIT_HR", "MRI_AGCM3_2_S", "EC_Earth3P_HR", "MPI_ESM1_2_XR", "NICAM16_8S"]
BASELINE = (2015, 2024)            # the decade the recorded weather comes from
PERIODS = {"2030": (2026, 2035), "2050": (2041, 2050)}
VARS = {"t": "temperature_2m_mean", "tmax": "temperature_2m_max", "tmin": "temperature_2m_min",
        "rh": "relative_humidity_2m_mean", "sw": "shortwave_radiation_sum", "wind": "wind_speed_10m_mean"}
STRETCH_MAX = 0.5                  # cap on the stretch factor a (chosen: keeps a model quirk from inflating the swing)


def download(lat, lon):
    path = RAW / f"cmip6_{lat:.2f}_{lon:.2f}_2015_2050.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(API.format(lat=lat, lon=lon, models=",".join(MODELS)),
                                     headers={"User-Agent": "oasis-research-script"})
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
    return json.loads(path.read_text())


def monthly_changes(lat, lon):
    """{period: {model: DataFrame(12 months x [dt, dtmax, dtmin, drh, sw_ratio, wind_ratio])}}"""
    d = download(lat, lon)["daily"]
    idx = pd.DatetimeIndex(pd.to_datetime(d["time"]))
    out = {p: {} for p in PERIODS}
    for model in MODELS:
        cols = {k: f"{v}_{model}" for k, v in VARS.items()}
        if cols["t"] not in d:
            continue
        f = pd.DataFrame({k: pd.to_numeric(pd.Series(d[c]), errors="coerce").values if c in d else np.nan
                          for k, c in cols.items()}, index=idx)
        if f["t"].isna().mean() > 0.2:
            continue

        def clim(years):
            g = f[(f.index.year >= years[0]) & (f.index.year <= years[1])]
            return g.groupby(g.index.month).mean()

        base = clim(BASELINE)
        for p, years in PERIODS.items():
            fut = clim(years)
            out[p][model] = pd.DataFrame({
                "dt": fut["t"] - base["t"], "dtmax": fut["tmax"] - base["tmax"], "dtmin": fut["tmin"] - base["tmin"],
                "drh": fut["rh"] - base["rh"], "sw_ratio": fut["sw"] / base["sw"], "wind_ratio": fut["wind"] / base["wind"]})
    return out


def read_epw(path):
    lines = path.read_text().splitlines()
    return lines[:8], [l.split(",") for l in lines[8:] if l.strip()]


def dew_point(t, rh):
    g = np.log(np.clip(rh, 1, 100) / 100) + 17.625 * t / (243.04 + t)
    return 243.04 * g / (17.625 - g)


def morph(base_epw, change, out_path, label):
    """Apply one set of monthly changes (DataFrame indexed 1-12) to a .epw; returns the new rows' frame."""
    head, rows = read_epw(base_epw)
    month = np.array([int(r[1]) for r in rows])
    day = np.array([int(r[2]) for r in rows])
    t = np.array([float(r[6]) for r in rows])
    rh = np.array([float(r[8]) for r in rows])
    # the base file's own monthly mean, daily max and daily min
    frame = pd.DataFrame({"m": month, "d": day, "t": t})
    daily = frame.groupby(["m", "d"])["t"].agg(["max", "min"]).reset_index()
    mon = pd.DataFrame({"mean": frame.groupby("m")["t"].mean(),
                        "max": daily.groupby("m")["max"].mean(), "min": daily.groupby("m")["min"].mean()})
    c = change.reindex(mon.index)
    swing = (mon["max"] - mon["min"]).clip(lower=1.0)
    alpha = ((c["dtmax"] - c["dtmin"]) / swing).clip(-STRETCH_MAX, STRETCH_MAX).fillna(0)
    t_new = t + c["dt"].reindex(month).fillna(0).values + alpha.reindex(month).values * (t - mon["mean"].reindex(month).values)
    rh_new = np.clip(rh + c["drh"].reindex(month).fillna(0).values, 1, 100)
    td_new = dew_point(t_new, rh_new)
    sw = c["sw_ratio"].reindex(month).fillna(1).clip(0.7, 1.3).values
    wind = c["wind_ratio"].reindex(month).fillna(1).clip(0.7, 1.3).values
    for i, r in enumerate(rows):
        r[6], r[7], r[8] = f"{t_new[i]:.1f}", f"{td_new[i]:.1f}", f"{rh_new[i]:.0f}"
        for col in (13, 14, 15):                        # global, direct normal, diffuse horizontal
            v = float(r[col])
            if v < 9999:
                r[col] = f"{v * sw[i]:.0f}"
        v = float(r[21])
        if v < 999:
            r[21] = f"{v * wind[i]:.1f}"
    head = list(head)
    head[5] = (f"COMMENTS 2,Morphed to {label} (Belcher et al. 2005) with CMIP6 HighResMIP changes via Open-Meteo; "
               f"base {base_epw.name}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(head + [",".join(r) for r in rows]) + "\n")
    return pd.DataFrame({"m": month, "d": day, "h": [int(r[3]) for r in rows], "t": t_new, "rh": rh_new})


def week_stats(frame, start, end):
    """Mean temperature, humidity and heat index over the scored week (month-day strings 'MM-DD')."""
    from oasis.metrics import heat_index_c
    md = frame["m"].map("{:02d}".format) + "-" + frame["d"].map("{:02d}".format)
    w = frame[(md >= start) & (md <= end)]
    return {"mean_temp_c": round(float(w["t"].mean()), 1), "mean_rh_pct": round(float(w["rh"].mean()), 1),
            "mean_heat_index_c": round(float(heat_index_c(w["t"].values, w["rh"].values).mean()), 1),
            "max_temp_c": round(float(w["t"].max()), 1)}


def make(base_epw, lat, lon, out_dir, week=("05-01", "05-07"), hot_months=(4, 5, 6)):
    """Future versions of base_epw. Returns ({period: path}, summary for the Climate tab)."""
    changes = monthly_changes(lat, lon)
    _, rows = read_epw(base_epw)
    base = pd.DataFrame({"m": [int(r[1]) for r in rows], "d": [int(r[2]) for r in rows],
                         "t": [float(r[6]) for r in rows], "rh": [float(r[8]) for r in rows]})
    summary = {"method": "Belcher et al. (2005) morphing, CMIP6 HighResMIP (SSP5-8.5), Open-Meteo climate API",
               "baseline_years": list(BASELINE), "base_file": base_epw.name, "week": list(week),
               "today": week_stats(base, *week), "periods": {}}
    files = {}
    for p, years in PERIODS.items():
        models = changes[p]
        if not models:
            continue
        stack = pd.concat(models.values(), keys=models.keys())
        mean = stack.groupby(level=1).mean()
        path = out_dir / f"heatwave_{p}.epw"
        frame = morph(base_epw, mean, path, f"{years[0]}-{years[1]}")
        files[p] = path
        hot = stack[stack.index.get_level_values(1).isin(hot_months)].groupby(level=0)["dt"].mean()
        summary["periods"][p] = {
            "years": list(years), "models": list(models), "file": path.name,
            "week": week_stats(frame, *week),
            "hot_season_warming_c": {"mean": round(float(hot.mean()), 2), "min": round(float(hot.min()), 2),
                                     "max": round(float(hot.max()), 2)},
            "by_month": {k: [round(float(v), 2) for v in mean[k].reindex(range(1, 13))] for k in ("dt", "dtmax", "dtmin", "drh")},
            "by_model_hot_season_c": {m: round(float(v), 2) for m, v in hot.items()},
        }
    return files, summary
