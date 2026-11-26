"""Cross-checks of OASIS against other tools and published references (oasis/crosscheck.py).

    python run_crosscheck.py     about 1 minute (4 EnergyPlus runs) -> outputs/crosscheck/crosscheck.json
"""
import json

from oasis import crosscheck

if __name__ == "__main__":
    r = crosscheck.run_all()
    c, h, o, room = r["climate"], r["heat_index"], r["outdoor"], r["room"]
    if "rows" in c:
        print(f"Climate vs {c['reference']}: mean |diff| {c['mean_abs_diff_c']} C, max {c['max_abs_diff_c']} C, "
              f"{c['within_0_5_c']}/{c['n']} within 0.5 C")
    print("Heat index:", json.dumps(h["vs_pythermalcomfort_rothfusz"]), json.dumps(h["vs_extended_lu_romps"]))
    if "by_hour" in o:
        for x in o["by_hour"]:
            print(f"UTCI {x['hour']:02d}:00  SOLWEIG {x['mean_solweig_c']}  pythermalcomfort {x['mean_pythermalcomfort_c']}  "
                  f"mean diff {x['mean_diff_c']}  p95 |diff| {x['p95_abs_diff_c']}")
    for k, v in room["cases"].items():
        print(f"Room {k:10s} E+ mean {v['energyplus']['mean_c']} max {v['energyplus']['max_c']} safe {v['energyplus']['safe_hours']} | "
              f"5R1C mean {v['iso_5r1c']['mean_c']} max {v['iso_5r1c']['max_c']} safe {v['iso_5r1c']['safe_hours']} | "
              f"RMSE {v['rmse_c']} | window gain 5R1C / E+ transmitted {v['params']['window_gain_over_energyplus_transmitted']}")
    print("Order of the changes:", room["order_by_mean_cooling"], "same:", room["same_order"])
