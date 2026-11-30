"""Score OASIS against temperature / humidity loggers in Chennai flats (docs/field_protocol.md).

    python run_server.py                                   (in another window: the checks run through /api/assess)
    python scripts/checks/run_field_check.py [data/field]                 -> outputs/field/summary.json, field_<logger>.png

Inputs in the field folder:
    sites.csv          one row per logger:
                       logger,unit,storey,room,start,end[,cut_start_hour,cut_length_h,block]
                       e.g. L01,U3,4,Bedroom,2027-04-20,2027-05-10,20,1,sengulam_block
                       unit / storey / room as the block plan names them (the /sim Model view);
                       start / end: the days to score (at most 92); cut: the usual daily power cut
                       (leave empty for none). block: a sample block name (default sengulam_block).
    loggers/<logger>.csv   the logger's export (HOBO, Elitech, EasyLog...): a date-time column and
                       columns whose names contain "temp" and "rh" / "humid". Local time (IST).
    power_cuts.csv     optional: date,start,end (HH:MM, IST) of each cut as logged by the residents;
                       the hours inside a cut are scored separately.

For every logger: the flat is run room by room for the recorded weather of those days (Meenambakkam
+ ERA5, oasis/period.py, with spin-up), the room's hourly air temperature and humidity are compared
with the logger's hourly means, in ASHRAE Guideline 14 terms (oasis/validation._stats: RMSE, bias,
CV(RMSE) <= 30 %, NMBE within +-10 %), plus the error at the hottest hours and in the logged cuts.
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

import config
from oasis.validation import _stats

API = "http://127.0.0.1:8000"
OUT = config.OUT / "field"


def read_logger(path):
    """Any common logger export -> hourly DataFrame (index: local hour) with t, rh."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    head = next(i for i, line in enumerate(text) if "temp" in line.lower())    # HOBO puts a title line first
    sep = max((",", ";", "	"), key=text[head].count)
    raw = pd.read_csv(path, sep=sep, skiprows=head, encoding="utf-8-sig", encoding_errors="replace")
    cols = {str(c).lower(): c for c in raw.columns}
    tcol = next(c for k, c in cols.items() if "temp" in k)
    hcol = next((c for k, c in cols.items() if "rh" in k.split() or "rh" in k or "humid" in k), None)
    dcol = next(c for k, c in cols.items() if "date" in k or "time" in k)
    df = pd.DataFrame({"time": pd.to_datetime(raw[dcol], dayfirst=True, errors="coerce"),
                       "t": pd.to_numeric(raw[tcol], errors="coerce"),
                       "rh": pd.to_numeric(raw[hcol], errors="coerce") if hcol is not None else np.nan}).dropna(subset=["time", "t"])
    if "f" in str(tcol).lower().replace("temp", "").replace("°", "") and df.t.median() > 60:
        df["t"] = (df.t - 32) / 1.8                                    # a Fahrenheit export
    return df.set_index("time").resample("1h").mean()


def read_cuts(path):
    if not path.exists():
        return set()
    hours = set()
    for r in pd.read_csv(path).itertuples(index=False):
        a, b = pd.Timestamp(f"{r.date} {r.start}"), pd.Timestamp(f"{r.date} {r.end}")
        hours |= set(pd.date_range(a.floor("1h"), b - pd.Timedelta(seconds=1), freq="1h"))
    return hours


def plan_id(block, unit, cache={}):
    if (block, unit) not in cache:
        b = requests.post(f"{API}/api/rhino/sample", params={"name": block}, timeout=120).json()["block"]
        u = requests.post(f"{API}/api/rhino/unit", json={"block_id": b["id"], "unit": unit, "file": b["file"]}, timeout=120).json()
        cache[(block, unit)] = u["plan_id"]
    return cache[(block, unit)]


def run_flat(site, storeys=4):
    cut = site.get("cut_start_hour")
    body = {"weather": "airport", "period": {"source": "recorded", "start": site["start"], "end": site["end"]},
            "plan_id": plan_id(site.get("block") or "sengulam_block", site["unit"]), "storey": int(site["storey"]),
            "floor": "top" if int(site["storey"]) == storeys else "middle",
            "cut_start_hour": None if pd.isna(cut) else int(cut), "cut_length_h": int(site.get("cut_length_h") or 1)}
    r = requests.post(f"{API}/api/assess", json=body, timeout=3600)
    if not r.ok:
        raise RuntimeError(r.json().get("detail", r.text))
    return r.json()


def score(site, a, meas, cuts):
    rooms = {k.lower(): v for k, v in a["unit"]["rooms"].items() if not k.startswith("_")}
    if str(site["room"]).lower() not in rooms:
        raise ValueError(f"room {site['room']} is not in the plan ({', '.join(rooms)})")
    room = rooms[str(site["room"]).lower()]
    idx = pd.date_range(pd.Timestamp(site["start"]), periods=len(room["t"]), freq="1h")
    sim = pd.DataFrame({"t": room["t"], "rh": room.get("rh"), "t_out": a["outdoor_temp"]}, index=idx)
    j = sim.join(meas.add_suffix("_meas"), how="inner").dropna(subset=["t", "t_meas"])
    if len(j) < 24:
        raise ValueError(f"only {len(j)} hours overlap the logger: check the dates and the logger's clock")
    out = {"air": _stats(j.t.to_numpy(), j.t_meas.to_numpy())}
    h = j.dropna(subset=["rh", "rh_meas"])
    if len(h) >= 24:
        out["humidity"] = _stats(h.rh.to_numpy(), h.rh_meas.to_numpy())
    hot = j[j.t_meas >= j.t_meas.quantile(0.9)]
    out["hottest_10pct"] = {"hours": len(hot), "bias_c": round(float((hot.t - hot.t_meas).mean()), 2)}
    in_cut = j[j.index.isin(cuts)]
    if len(in_cut):
        out["logged_cuts"] = {"hours": len(in_cut), "bias_c": round(float((in_cut.t - in_cut.t_meas).mean()), 2)}
    prof = j.groupby(j.index.hour)[["t", "t_meas", "t_out"]].mean()
    out["peak_hour_sim"], out["peak_hour_meas"] = int(prof.t.idxmax()), int(prof.t_meas.idxmax())
    out["pass_guideline_14"] = abs(out["air"]["nmbe_pct"]) <= 10 and out["air"]["cv_rmse_pct"] <= 30
    return out, j, prof


def plot(name, j, prof, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from oasis.climate_plots import set_theme, THEMES
    set_theme("light")
    c = THEMES["light"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 3.8), gridspec_kw={"width_ratios": [3, 1]})
    ax[0].plot(j.index, j.t_out, color=c["context"], lw=1.2, ls="--", label="Outdoor (airport)")
    ax[0].plot(j.index, j.t_meas, color=c["s"][0], label="Measured indoor")
    ax[0].plot(j.index, j.t, color=c["s"][1], label="OASIS")
    ax[0].set_ylabel("°C"); ax[0].set_title(f"Logger {name}", loc="left")
    ax[0].legend(loc="upper center", bbox_to_anchor=(.5, -.12), ncol=3)
    for col, k, lab in (("t_out", "context", "Outdoor"), ("t_meas", None, "Measured"), ("t", None, "OASIS")):
        ax[1].plot(prof.index, prof[col], color=c[k] if k else c["s"][0 if col == "t_meas" else 1], ls="--" if k else "-")
    ax[1].set_title("Average day", loc="left"); ax[1].set_xticks([0, 6, 12, 18, 23])
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def main(folder):
    folder = Path(folder)
    sites = pd.read_csv(folder / "sites.csv", dtype={"logger": str})
    if sites.empty:
        print(f"No loggers in {folder / 'sites.csv'} yet: see docs/field_protocol.md.")
        return
    cuts = read_cuts(folder / "power_cuts.csv")
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for site in sites.to_dict("records"):
        name = site["logger"]
        try:
            meas = read_logger(next((folder / "loggers").glob(f"{name}.*")))
            a = run_flat(site)
            s, j, prof = score(site, a, meas, cuts)
            plot(name, j, prof, OUT / f"field_{name}.png")
            res[name] = {**{k: site[k] for k in ("unit", "storey", "room", "start", "end")}, **s}
            ai = s["air"]
            print(f"{name} {site['unit']} storey {site['storey']} {site['room']:8s} {ai['hours']:4d} h  RMSE {ai['rmse_c']} C  "
                  f"bias {ai['bias_c']:+} C  CV(RMSE) {ai['cv_rmse_pct']} %  NMBE {ai['nmbe_pct']} %  "
                  f"peak {s['peak_hour_sim']}:00 vs {s['peak_hour_meas']}:00  {'pass' if s['pass_guideline_14'] else 'FAIL'}")
        except Exception as e:                                       # one bad file should not stop the rest
            res[name] = {"error": f"{e.__class__.__name__}: {e}"}
            print(f"{name}: {e.__class__.__name__}: {e}")
    ok = [v for v in res.values() if "air" in v]
    if ok:
        err = np.array([v["air"]["rmse_c"] for v in ok])
        res["_all"] = {"loggers": len(ok), "mean_rmse_c": round(float(err.mean()), 2),
                       "mean_bias_c": round(float(np.mean([v["air"]["bias_c"] for v in ok])), 2),
                       "pass_guideline_14": sum(v["pass_guideline_14"] for v in ok)}
        print("All:", res["_all"])
    (OUT / "summary.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else config.ROOT / "data" / "field")
