"""How much do the case flat's safe hours depend on how sheltered the site is?

The wind pressure on each wall (Cp) sets how much breeze crosses the flat. OASIS's default,
EnergyPlus's surface-average correlation, assumes an isolated building in open ground (and is
fed the flat's own proportions). A flat in a housing estate is surrounded by blocks of its own
height. This runs the case flat (U3, top storey, recorded heatwave 1-7 May 2024, airport air)
with each wind-pressure assumption:

    surface_average   EnergyPlus correlation, isolated building (OASIS default)
    exposed           AIVC low-rise wall table, open country
    semi_exposed      AIVC, obstructions lower than the building
    sheltered         AIVC, obstructions of the building's own height (= DesignBuilder's default)

each without and with the urban context from the Map step (neighbour shading from the zone's
heights + what SOLWEIG passes from the street, oasis/coupling.py), and each with and without
the 20:00-21:00 power cut. Every run also ranks the single design changes, so the script
shows whether the design advice holds at every exposure.

    .venv\\Scripts\\python.exe scripts/checks/check_exposure.py

Writes outputs/exposure/summary.json, exposure.csv and exposure.png. The block's file name is
used to load it only; it is never written to the outputs.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from backend.main import Building, UnitPick, assess_building, keep_plan, rhino_unit  # noqa: E402
from oasis import urban  # noqa: E402
from oasis.metrics import SAFE_LIMIT_C  # noqa: E402

BLOCK = ROOT / "data" / "layouts" / "sengulam_block.3dm"
OUT = ROOT / "outputs" / "exposure"
PERIOD = {"source": "recorded", "start": "2024-05-01", "end": "2024-05-07"}
CP = ["surface_average", "exposed", "semi_exposed", "sheltered"]
CP_LABEL = {"surface_average": "Isolated (E+ correlation, default)", "exposed": "Exposed (AIVC)",
            "semi_exposed": "Semi-exposed (AIVC)", "sheltered": "Sheltered (AIVC)"}
CONTEXT = {"alone": False, "in context": True}
CUTS = {"no cut": None, "cut 20-21": 20}
KEEP_CHANGES = 5


def hi_at(a, hour):
    """Mean household felt heat at one clock hour over the scored days."""
    hi = np.array(a["heat_index"], dtype=float)
    return float(np.round(hi[hour::24].mean(), 1))


def run_case(plan_id, cp, context, cut):
    body = {"plan_id": plan_id, "storey": 4, "floor": "top", "period": PERIOD, "weather": "airport",
            "cut_start_hour": cut, "cut_length_h": 1, "neighbours": context, "street_coupling": context,
            "cp_table": cp}
    a = json.loads(json.dumps(assess_building(Building(**body)), default=float))
    rooms = a["unit"]["rooms"]
    room_safe = {n: int(sum(1 for v in r["hi"] if v < SAFE_LIMIT_C)) for n, r in rooms.items() if "hi" in r}
    ach = {n: round(float(np.mean(r["ach"])), 1) for n, r in rooms.items() if r.get("ach")}
    changes = sorted(a["changes"], key=lambda c: -(c.get("safe_hours_gained") or 0))
    return {
        "safe_hours": a["summary"]["safe_hours"], "room_safe_hours": room_safe, "mean_ach": ach,
        "hi_20h": hi_at(a, 20), "hi_max": float(max(a["heat_index"])),
        "neighbours_used": (a.get("neighbours") or {}).get("used"),
        "street_coupling_used": (a.get("street_coupling") or {}).get("used"),
        "changes": [{"label": c.get("label") or c.get("title") or f"{c.get('parameter')}={c.get('value')}", "parameter": c.get("parameter"),
                     "value": c.get("value"), "gain": c.get("safe_hours_gained")} for c in changes],
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    block_id = keep_plan(BLOCK.read_bytes())
    plan_id = rhino_unit(UnitPick(block_id=block_id, unit="U3", file="block.3dm"))["plan_id"]
    site = urban.site() or {}
    results, rows = {}, []
    for cp in CP:
        for ctx_name, ctx in CONTEXT.items():
            for cut_name, cut in CUTS.items():
                key = f"{cp} | {ctx_name} | {cut_name}"
                print("running", key, "...", flush=True)
                r = run_case(plan_id, cp, ctx, cut)
                results[key] = r
                gains = {c["label"]: c["gain"] for c in r["changes"]}
                roof = next((c["gain"] for c in r["changes"] if c["parameter"] == "roof_solar_absorptance"), None)
                rows.append({"cp_table": cp, "context": ctx_name, "cut": cut_name, "household_safe_h": r["safe_hours"],
                             "bedroom_safe_h": r["room_safe_hours"].get("bedroom"),
                             "living_safe_h": r["room_safe_hours"].get("living"),
                             "bedroom_ach": r["mean_ach"].get("bedroom"), "living_ach": r["mean_ach"].get("living"),
                             "hi_20h_C": r["hi_20h"], "white_roof_gain_h": roof,
                             "top_changes": "; ".join(f"{k} {v:+.0f}" for k, v in list(gains.items())[:KEEP_CHANGES]
                                                     if v is not None)})
                print("  safe", r["safe_hours"], r["room_safe_hours"], "ach", r["mean_ach"], "20h", r["hi_20h"],
                      "white roof", roof, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "exposure.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps({
        "flat": "U3, top storey (4), case-study block", "weather": "recorded heatwave 1-7 May 2024, airport air",
        "limit_c": SAFE_LIMIT_C,
        "context": "in context = neighbour shading from the zone's heights + SOLWEIG street radiation (oasis/coupling.py)",
        "site_form": {k: (site.get("form") or {}).get(k) for k in ("site_coverage", "mean_height_m", "facade_to_site")},
        "cp_source": "AIVC low-rise wall tables (Liddament 1986, Air Infiltration Calculation Techniques), "
                     "square plan; 'sheltered' equals DesignBuilder's default",
        "cases": results}, indent=1))
    plot(df)
    print(df.drop(columns="top_changes").to_string(index=False))
    print("wrote", OUT)


def plot(df):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    x = np.arange(len(CP))
    for ax, cut in zip(axes, CUTS):
        for i, (ctx, colour) in enumerate(zip(CONTEXT, ("#8c8c8c", "#ef6a4d"))):
            d = df[(df.cut == cut) & (df.context == ctx)].set_index("cp_table").loc[CP]
            bars = ax.bar(x + (i - 0.5) * 0.38, d["household_safe_h"], 0.38, color=colour, label=f"flat {ctx}")
            ax.bar_label(bars, fmt="%d", fontsize=8)
            roof = d["household_safe_h"] + d["white_roof_gain_h"].fillna(0)
            ax.scatter(x + (i - 0.5) * 0.38, roof, marker="_", s=300, color="k", zorder=3,
                       label="with white roof" if i == 0 else None)
        ax.set_xticks(x, [CP_LABEL[c].replace(" (", "\n(") for c in CP], fontsize=8)
        ax.set_title(f"Household safe hours, {cut}")
        ax.set_ylim(0, 168)
    axes[0].set_ylabel("hours with felt heat < 41 C (of 168)")
    axes[0].legend(fontsize=8, loc="upper right")
    fig.suptitle("Case flat, top storey, recorded heatwave: effect of site exposure on wind pressure", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "exposure.png", dpi=150)


if __name__ == "__main__":
    main()
