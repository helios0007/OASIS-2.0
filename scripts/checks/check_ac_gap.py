"""Why does the modelled AC draw less than Prayas's measured 1.16 kW while running?

The block model (oasis/block.py) gives 0.80 kW while running: 2.37 kW of cooling at a mean COP of
2.97. The COP is not the gap: at 1.16 kW and COP 3 the AC would deliver about 3.5 kW of cooling.
So the question is the cooling the bedroom needs. This runs one Sengulam flat with the bedroom AC
on every night (22:00-06:00, windows shut, bedroom door shut) and changes one thing at a time:

  set-point   21 / 22 / 24 (base) / 26 C (households: 24 C central, 21-26 C)
  room size   the whole flat scaled so the bedroom is 10 / 12 / 14 m2 (Sengulam: 6.9 m2; homes
              with an AC in Prayas's survey are larger)
  leakage     wall leakage and infiltration x2 (a window AC gap, old frames)
  floor       top (base) vs middle storey
  moisture    sensible heat ratio 0.7 (base) vs 0.6 (more of the cooling goes to drying the air)

For each: mean cooling while running, electric draw (DOE-2 curves, rated COP 3.0), and the COP a
fleet would need to draw 1.16 kW for that cooling. Writes outputs/ac_gap/ac_gap.csv and .json.

    python scripts/checks/check_ac_gap.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import copy
import json

import numpy as np
import pandas as pd

import config
from oasis import block
from oasis.build_layout import build_layout_idf
from oasis.params import BASELINE
from oasis.simulate import run
from oasis.unit import plan_geometry

OUT = config.OUT / "ac_gap"
UNIT = "U3"                     # a middle unit of the block (party walls both sides)
DRAW = {"bed": 22, "wake": 6, "setpoint_c": 24.0, "z": 0.0}


def scaled(lay, k):
    """The flat scaled by k in plan (rooms, openings, doors, party walls); heights unchanged."""
    lay = copy.deepcopy(lay)
    for r in lay["rooms"].values():
        r["rects"] = [tuple(v * k for v in rect) for rect in r["rects"]]
    for o in lay["openings"]:
        o["span"] = tuple(v * k for v in o["span"])
    for d in lay["doors"]:
        d["span_x"] = tuple(v * k for v in d["span_x"])
        d["span_y"] = tuple(v * k for v in d["span_y"])
    lay["party_walls"] = [(ax, at * k, lo * k, hi * k) for ax, at, lo, hi in lay.get("party_walls", [])]
    return lay


def bedroom_m2(lay):
    return sum((c - a) * (d - b) for a, b, c, d in lay["rooms"]["bedroom"]["rects"])


def params(storey, setpoint=24.0, leak=1.0, shr=0.7):
    f = {"storey": storey, "floor": "top" if storey == 4 else "middle"}
    p = block.design(f)
    n_run = len(block.run_days(p)) * 24
    on = block.asleep(np.arange(n_run) % 24, DRAW)
    p.update(ac_rooms=block.AC_ROOMS, ac_on=on.astype(float).tolist(), ac_setpoint_c=setpoint, ac_shr=shr)
    if leak != 1.0:
        from oasis.build_idf import setting
        p["wall_leakage_cm2_per_m2"] = setting(p, "wall_leakage_cm2_per_m2") * leak
        p["infiltration_ach"] = setting(p, "infiltration_ach") * leak
    return p


def main():
    plan = config.OUT / "block" / "sengulam" / "plans" / f"{UNIT}.3dm"
    if not plan.exists():
        block.flats(config.OUT / "block" / "sengulam")
    lay0, _ = plan_geometry(plan)
    a0 = bedroom_m2(lay0)
    cases = [("base: top floor, 24 C, 6.9 m2", lay0, params(4))]
    for sp in (21, 22, 26):
        cases.append((f"set-point {sp} C", lay0, params(4, setpoint=sp)))
    for area in (10, 12, 14):
        cases.append((f"bedroom {area} m2 (flat scaled)", scaled(lay0, (area / a0) ** 0.5), params(4)))
    cases.append(("leakage x2", lay0, params(4, leak=2.0)))
    cases.append(("middle floor", lay0, params(2)))
    cases.append(("sensible heat ratio 0.6", lay0, params(4, shr=0.6)))
    cases.append(("bedroom 12 m2 + 22 C", scaled(lay0, (12 / a0) ** 0.5), params(4, setpoint=22)))
    cases.append(("bedroom 12 m2 + 22 C + SHR 0.6", scaled(lay0, (12 / a0) ** 0.5), params(4, setpoint=22, shr=0.6)))

    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(name, build_layout_idf(lay, p, OUT / f"{i}.idf"), OUT / str(i), lay) for i, (name, lay, p) in enumerate(cases)]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as pool:
        csvs = list(pool.map(lambda j: run(j[1], j[2], config.EPW), jobs))
    rows = []
    for (name, _, _, lay), csv in zip(jobs, csvs):
        cool = block.cooling_w(csv)
        elec = block.electric_w(csv)
        hour = np.arange(len(cool)) % 24
        on = block.asleep(hour, DRAW) & (cool > 1.0)
        q = cool[on].mean() / 1000
        e = elec[on].mean() / 1000
        rows.append({"case": name, "bedroom_m2": round(bedroom_m2(lay), 1), "cooling_kw": round(q, 2),
                     "draw_kw": round(e, 2), "kwh_per_night": round(elec.sum() / 1000 / (len(cool) / 24), 2),
                     "cop_for_1_16_kw": round(q / block.AC_DRAW_MEASURED_KW, 2),
                     "draw_vs_measured": round(e / block.AC_DRAW_MEASURED_KW, 2)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "ac_gap.csv", index=False)
    (OUT / "ac_gap.json").write_text(json.dumps({"measured_draw_kw": block.AC_DRAW_MEASURED_KW, "rated_cop": block.AC_COP,
                                                 "weather": "recorded heatwave 1-7 May 2024 (airport)", "unit": UNIT,
                                                 "rows": rows}, indent=1), encoding="utf-8")
    print(df.to_string(index=False))
    for i in range(len(cases)):
        import shutil
        shutil.rmtree(OUT / str(i), ignore_errors=True)


if __name__ == "__main__":
    main()
