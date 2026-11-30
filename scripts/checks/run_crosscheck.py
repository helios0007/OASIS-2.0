"""Cross-checks of OASIS against other tools and published references (oasis/crosscheck.py).

    python scripts/checks/run_crosscheck.py     about 2 minutes (12 EnergyPlus runs, Radiance, JOS-3) -> outputs/crosscheck/crosscheck.json
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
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
    bt = r["bestest"]
    print(f"BESTEST 600FF/900FF/650FF/950FF: {bt['inside_spec']}/{bt['n']} inside the Annex B8 range with the standard's settings, "
          f"{bt['inside_oasis']}/{bt['n']} with OASIS's")
    for x in bt["rows"]:
        print(f"  {x['case']} {x['settings']:5s} {x['output']:4s} {x['oasis_c']:7.2f}  range {x['ref_low_c']} to {x['ref_high_c']}"
              f"  {'ok' if x['inside'] else 'outside by ' + str(x['outside_by_c'])}")
    d = r["daylight"]
    if "rows" in d:
        print(f"Daylight vs exact: mean |diff| {d['mean_abs_diff_pct_df_over_0_5']} % of DF (DF >= 0.5 %), "
              f"max {d['max_abs_diff_df']} DF points; sun floor flux {d['sun']['diff_pct']} %")
    bd = r["body"]
    print(f"JOS-3 vs ISO 7933 PHS: steady same verdict {bd['steady_same_verdict']}/{bd['steady_n']}, "
          f"week RMSE {bd['week']['rmse_c']} C, hours over 38 C {bd['week']['hours_over_38_jos3']} / {bd['week']['hours_over_38_phs']}")
