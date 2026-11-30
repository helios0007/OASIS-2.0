"""Climate analysis for a location, saved as a project (oasis/project.py, oasis/climate.py).

    python scripts/simulate/run_climate.py --preset chennai
    python scripts/simulate/run_climate.py --name "Kannagi Nagar" --lat 12.958 --lon 80.236 --coastal
    python scripts/simulate/run_climate.py --project <id>          re-run the climate stage of a project

Outputs: outputs/projects/<id>/project.json, climate/climate.json, climate/*.png
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import argparse

from oasis import climate, project


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=sorted(climate.PRESETS))
    ap.add_argument("--project")
    ap.add_argument("--name")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--coastal", action="store_true", help="use IMD's coastal heatwave rule (37 C)")
    args = ap.parse_args()

    if args.project:
        p = project.load(args.project)
    elif args.preset:
        loc = dict(climate.PRESETS[args.preset])
        p = project.new(loc.pop("name"), loc.pop("lat"), loc.pop("lon"), **loc)
    elif args.name and args.lat is not None and args.lon is not None:
        p = project.new(args.name, args.lat, args.lon, coastal=args.coastal)
    else:
        ap.error("give --preset, --project, or --name with --lat and --lon")

    p = climate.run(p)
    a = project.get(p, "climate")
    print(f"Project {p['id']}  ->  {project.folder(p['id'])}")
    print(f"Primary source: {a['sources'][a['primary']]['label']}; hot season {'-'.join(a['hot_season']['names'])}")
    for key, s in a["sources"].items():
        h = s["hot_season"]
        print(f"  {s['label']:<32} {s['kind']:<13} coverage {s['coverage']:.0%}  hot season: "
              f"{h['mean_temp_c']} C, {h['mean_rh_pct']} % RH, feels {h['mean_heat_index_c']} C, danger {h['danger_share']:.0%}")
    hw = a["heatwaves"]
    print(f"Hottest week: {hw['hottest']['start']} to {hw['hottest']['end']} ({hw['hottest']['mean_heat_index_c']} C); "
          f"trend {hw['trend_c_per_decade']} C/decade; IMD heatwave days {hw['imd_days_per_year_mean']} a year")
    print("Suggestions:")
    for s in a["suggestions"]:
        print(f"  - {s['title']}: {s['text']}")


if __name__ == "__main__":
    main()
