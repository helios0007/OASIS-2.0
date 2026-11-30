"""Model against measurement, for the web tool's Validation view.

Reads what the calibration scripts already wrote (nothing is re-run):
  outputs/evidence/model_evening_hourly.csv  hourly modelled vs logged indoor air, per home (scripts/checks/check_evening.py)
  outputs/calibration/homes/afn/summary.json  Dhaka fit (scripts/calibration/calibrate_homes.py --airflow afn, adopted settings)
  outputs/calibration/homes/afn_validate_delhi/summary.json  Delhi check with the Dhaka settings
  outputs/evidence/summary.json  the evening (power-cut hour) check
"""
import json

import numpy as np
import pandas as pd

import config

HOURLY = config.OUT / "evidence" / "model_evening_hourly.csv"
FIT = config.OUT / "calibration" / "homes" / "afn" / "summary.json"
CHECK = config.OUT / "calibration" / "homes" / "afn_validate_delhi" / "summary.json"
EVENING = config.OUT / "evidence" / "summary.json"
SERIES_DAYS = 10          # hours of the time series sent per home (from the first logged day)


def _json(path):
    return json.loads(path.read_text()) if path.exists() else None


def _stats(sim, meas):
    """Error statistics in ASHRAE Guideline 14 terms (hourly), plus the plain ones."""
    err = sim - meas
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mean_meas = float(np.mean(meas))
    return {"hours": int(len(err)), "rmse_c": round(rmse, 2), "bias_c": round(float(np.mean(err)), 2),
            "mae_c": round(float(np.mean(np.abs(err))), 2),
            "cv_rmse_pct": round(100 * rmse / mean_meas, 1), "nmbe_pct": round(100 * float(np.sum(err)) / (len(err) * mean_meas), 1),
            "r2": round(float(np.corrcoef(sim, meas)[0, 1] ** 2), 3) if len(err) > 2 else None,
            "within_1c": round(float(np.mean(np.abs(err) <= 1.0)), 3)}


def summary():
    """Everything the Validation view draws. None for parts not yet computed."""
    out = {"fit": _json(FIT), "check": _json(CHECK), "evening": _json(EVENING), "homes": [], "cities": {},
           "guideline": {"name": "ASHRAE Guideline 14-2014, hourly calibration",
                         "cv_rmse_pct_max": 30, "nmbe_pct_max": 10}}
    if not HOURLY.exists():
        return out
    df = pd.read_csv(HOURLY, index_col=0, parse_dates=True).dropna(subset=["t_sim", "t_meas"])
    df["hour"] = df.index.hour
    for city, part in df.groupby("city"):
        out["cities"][city] = _stats(part["t_sim"].to_numpy(), part["t_meas"].to_numpy())
        out["cities"][city]["homes"] = int(part["logger"].nunique())
    rng = np.random.default_rng(2026)
    for (city, logger), part in df.groupby(["city", "logger"]):
        part = part.sort_index()
        prof = part.groupby("hour")[["t_sim", "t_meas", "t_out"]].mean().round(2)
        first = part.index[0].normalize()
        series = part[part.index < first + pd.Timedelta(days=SERIES_DAYS)]
        pick = rng.choice(len(part), size=min(160, len(part)), replace=False)       # a sample of hours for the scatter
        out["homes"].append({
            "city": city, "logger": str(logger), **_stats(part["t_sim"].to_numpy(), part["t_meas"].to_numpy()),
            "from": str(part.index[0].date()), "to": str(part.index[-1].date()),
            "profile": {k: prof[k].tolist() for k in ("t_sim", "t_meas", "t_out")},
            "series": {"start": str(series.index[0]), "t_sim": series["t_sim"].round(2).tolist(),
                       "t_meas": series["t_meas"].round(2).tolist(), "t_out": series["t_out"].round(2).tolist()},
            "scatter": [[round(float(part["t_meas"].iloc[i]), 2), round(float(part["t_sim"].iloc[i]), 2)] for i in sorted(pick)],
        })
    return out
