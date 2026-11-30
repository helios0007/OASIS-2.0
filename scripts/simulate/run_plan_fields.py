"""Plan field maps (oasis/plan_fields.py) as images, CFD-plot style.

    python scripts/simulate/run_plan_fields.py data/layouts/amudha_3bhk.json            # hottest afternoon, cut hour, night
    python scripts/simulate/run_plan_fields.py data/layouts/amudha_3bhk.json --hours 111 116
    python scripts/simulate/run_plan_fields.py <plan> --floor middle --weather city

Writes outputs/plan_fields/<plan>/<kind>_<day>_<hh>.png for air speed (wind + fans), wind
alone, radiant temperature, felt heat, air temperature and humidity, and fields.json with
each room's spread.
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import argparse
import json
from pathlib import Path

import numpy as np

import config
from oasis import plan_fields as pf
from oasis import scenario

KINDS = ("speed", "wind", "mrt", "felt", "air", "rh")


def default_hours(df):
    """The hottest afternoon hour of the week, that evening's power-cut hour and the night after."""
    t = df["Environment:Site Outdoor Air Drybulb Temperature [C](Hourly)"].to_numpy()
    hot = int(np.argmax(t))
    day = hot // 24
    return [hot, day * 24 + config.CUT_START_HOUR, min(len(t) - 1, day * 24 + 24 + 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--hours", type=int, nargs="*", help="hours of the scored week (0 = 00:00 on day one)")
    ap.add_argument("--floor", default="top", choices=["top", "middle", "ground"])
    ap.add_argument("--weather", default=scenario.DEFAULT_WEATHER, choices=list(scenario.WEATHERS))
    ap.add_argument("--kinds", nargs="*", default=list(KINDS))
    a = ap.parse_args()

    p = {"floor": a.floor}
    epw = scenario.weather_file(a.weather)
    lay, _, df = pf.simulate(a.plan, p, epw)
    hours = a.hours or default_hours(df)
    out = config.OUT / "plan_fields" / Path(a.plan).stem
    summary = {}
    for h in hours:
        F = pf.fields(a.plan, h, p, epw)
        tag = f"{config.RUN_START[1] + h // 24:02d}may_{h % 24:02d}h"
        for k in a.kinds:
            png = pf.render(F, k, out / f"{k}_{tag}.png",
                            title=f"{lay['name']}: {a.floor} floor, {scenario.WEATHERS[a.weather]['label'].lower()} air")
            print(png)
        summary[tag] = {"hour": h, "cut": F["cut"], "sun": F["sun"], "outdoor": F["outdoor"],
                        "rooms": {n: {k: round(v, 2) for k, v in r.items()} for n, r in F["rooms"].items()}}
    (out / "fields.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(out / "fields.json")


if __name__ == "__main__":
    main()
