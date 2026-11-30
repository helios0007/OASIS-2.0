"""Unit-level results of the case flat for the Review 4 deck: the web tool's own room-by-room
assessment (/api/assess with a plan, AirflowNetwork multi-room EnergyPlus model) run in-process
by calling the API functions directly, for every power-cut case.

    .venv\\Scripts\\python.exe scripts/analysis/p3x_unit_runs.py

Writes outputs/analysis/unit_runs.json: per case the summary, safe hours per room, the hourly
felt heat of the household, the ranked single changes, the packages and the JOS-3 check.
Neighbour shading is off (no Neighbourhood zone is assumed), so the result does not depend on the
server's last map pick.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fastapi import HTTPException  # noqa: E402

from backend.main import Building, UnitPick, assess_building, keep_plan, rhino_unit  # noqa: E402
from oasis.metrics import SAFE_LIMIT_C  # noqa: E402

BLOCK = ROOT / "data" / "layouts" / "sengulam_block.3dm"   # file name only; never shown in outputs
OUT = ROOT / "outputs" / "analysis" / "unit_runs.json"
REC = {"source": "recorded", "start": "2024-05-01", "end": "2024-05-07"}
TYP = {"source": "typical", "start": "2024-05-01", "end": "2024-05-07"}

# (key, flat, storey, floor, period, cut start, cut length, label)
CASES = [
    ("typical_cut",  "U3", 4, "top",    TYP, 20, 1,  "Typical-year week, cut 20:00-21:00"),
    ("hw_nocut",     "U3", 4, "top",    REC, None, 1, "Heatwave, no power cut"),
    ("hw_cut",       "U3", 4, "top",    REC, 20, 1,  "Heatwave, cut 20:00-21:00"),
    ("hw_peak",      "U3", 4, "top",    REC, 14, 1,  "Heatwave, cut at peak heat 14:00-15:00"),
    ("hw_late",      "U3", 4, "top",    REC, 21, 3,  "Heatwave, cut 21:00-24:00 (overload)"),
    ("hw_night",     "U3", 4, "top",    REC, 20, 10, "Heatwave, cut 20:00-06:00"),
    ("hw_allweek",   "U3", 4, "top",    REC, 0, 24,  "Heatwave, no power all week"),
    ("hw_cut_mid",   "U3", 2, "middle", REC, 20, 1,  "Heatwave, cut 20:00-21:00, first floor"),
    ("hw_cut_end",   "U1", 4, "top",    REC, 20, 1,  "Heatwave, cut 20:00-21:00, end flat"),
]


def main():
    block_id = keep_plan(BLOCK.read_bytes())
    plans = {}
    out = {"limit_c": SAFE_LIMIT_C, "neighbours": False, "cases": {}}
    for key, flat, storey, floor, per, start, length, label in CASES:
        if flat not in plans:
            plans[flat] = rhino_unit(UnitPick(block_id=block_id, unit=flat, file="block.3dm"))["plan_id"]
        body = {"plan_id": plans[flat], "storey": storey, "floor": floor, "period": per,
                "cut_start_hour": start, "cut_length_h": length, "neighbours": False}
        print("running", key, "...", flush=True)
        try:
            a = json.loads(json.dumps(assess_building(Building(**body)), default=float))
        except HTTPException as error:
            print("  failed", error.status_code, error.detail)
            continue
        rooms = a["unit"]["rooms"]
        room_safe = {n: int(sum(1 for v in rr["hi"] if v < SAFE_LIMIT_C)) for n, rr in rooms.items() if "hi" in rr}
        out["cases"][key] = {
            "label": label, "flat": flat, "storey": storey, "floor": floor,
            "summary": a["summary"], "room_safe_hours": room_safe,
            "heat_index": a["heat_index"], "cut": a["cut"],
            "occupied_room": a["unit"].get("occupied_room"),
            "changes": [{k: ch.get(k) for k in ("parameter", "value", "title", "label", "safe_hours", "safe_hours_gained",
                                                "cost_inr", "cost_per_flat_inr")} for ch in a["changes"]],
            "packages": [{k: p.get(k) for k in ("label", "safe_hours", "safe_hours_gained", "cost_inr")} for p in a["packages"]],
            "agents": [{k: v for k, v in g.items() if not isinstance(v, (list, dict))} for g in (a.get("agents") or [])],
            "check": a.get("check"),
        }
        print("  safe", a["summary"].get("safe_hours"), room_safe, flush=True)
    OUT.write_text(json.dumps(out, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
