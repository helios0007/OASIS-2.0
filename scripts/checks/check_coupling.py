"""SOLWEIG -> EnergyPlus coupling (oasis/coupling.py): one block flat with and without what the
street passes to it, on the recorded heatwave with the 20-21 h cut.

    python scripts/checks/check_coupling.py [plan.3dm] [--storey 4]

Needs a SOLWEIG run at the site (Map -> Outdoor heat -> SOLWEIG). Prints what was passed (the
manifest's sentences and checks) and, per room, safe hours and peak heat index both ways.
Writes outputs/coupling/check.json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import argparse      # noqa: E402
import json          # noqa: E402
import shutil        # noqa: E402

import numpy as np   # noqa: E402

import config        # noqa: E402
from oasis import coupling, scenario, urban   # noqa: E402
from oasis.build_layout import build_layout_idf, load_layout, zone_id   # noqa: E402
from oasis.metrics import heat_index_c   # noqa: E402
from oasis.params import BASELINE   # noqa: E402
from oasis.simulate import run       # noqa: E402

OUT = config.OUT / "coupling"


def flat_run(lay, p, epw, tag):
    d = OUT / "runs" / tag
    shutil.rmtree(d, ignore_errors=True)
    idf = build_layout_idf(lay, dict(p, airflow_model="afn"), d / "in.idf")
    import pandas as pd
    df = pd.read_csv(run(idf, d, epw=epw))
    df.columns = [c.strip() for c in df.columns]
    out = {}
    for name in lay["rooms"]:
        z = zone_id(name)
        t = df[f"{z}:Zone Mean Air Temperature [C](Hourly)"].to_numpy()
        rh = df[f"{z}:Zone Air Relative Humidity [%](Hourly)"].to_numpy()
        hi = np.array([heat_index_c(a, b) for a, b in zip(t, rh)])
        out[name] = {"safe_h": int((hi < 41).sum()), "max_hi": round(float(hi.max()), 2), "mean_t": round(float(t.mean()), 2)}
    return out, (d / "eplusout.err").read_text(errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", nargs="?", default=None)
    ap.add_argument("--storey", type=int, default=4)
    a = ap.parse_args()
    plan = Path(a.plan) if a.plan else max((config.OUT / "plans").glob("*.3dm"), key=lambda f: f.stat().st_mtime)
    lay = load_layout(plan)
    s = urban.site()
    epw = scenario.weather_file("airport")
    p = dict(BASELINE, storey=a.storey, floor="top" if a.storey == 4 else "middle", height_m=lay["height_m"])
    c = coupling.build(s["lat"], s["lon"], a.storey, lay["height_m"], "airport")
    if not c.get("used"):
        sys.exit(f"nothing to pass: {c['why']}")
    coupling.run_series(c, epw, p)
    m = coupling.manifest(c, p.get("orientation_deg", 0.0))
    print("\n".join(m["sentences"]))
    print("checks:", m["checks"] or "all passed")
    base, _ = flat_run(lay, p, epw, "without")
    with_c, err = flat_run(lay, dict(p, street_coupling=c), epw, "with")
    warn = [l for l in err.splitlines() if "Warning" in l and ("Surrounding" in l or "Ground" in l or "LocalEnv" in l)]
    print(f"\n{'room':12s} {'safe h':>14s} {'max HI':>16s}")
    for r in base:
        print(f"{r:12s} {base[r]['safe_h']:5d} -> {with_c[r]['safe_h']:4d}   {base[r]['max_hi']:6.1f} -> {with_c[r]['max_hi']:6.1f}")
    print("EnergyPlus warnings on the coupling objects:", warn[:5] or "none")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check.json").write_text(json.dumps({"plan": plan.name, "storey": a.storey, "manifest": m,
                                                "without": base, "with": with_c, "warnings": warn}, indent=1))


if __name__ == "__main__":
    main()
