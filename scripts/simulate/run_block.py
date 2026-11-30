"""Whole-block analysis of the Sengulam Colony block (G+3 as built): every flat on every storey.
Part 2 of the OASIS pipeline, as a loop: rise in temperature -> need for AC -> AC turned on ->
(a) its heat warms the street air (Urban Weather Generator) and (b) the block's load heats the
transformer -> the transformer fails -> power cut -> backup or none -> safe hours.

    python scripts/simulate/run_block.py            about 20-30 minutes (about 650 EnergyPlus runs + 7 UWG runs)
    python scripts/simulate/run_block.py --test 4   4 flats only, into outputs/block/sengulam_test/ (a quick check)

Steps (oasis/block.py and oasis/grid.py have every number and its source):
    1  every flat free-running (no AC), windows open day and night: the bedroom's felt heat
    2  each AC household (one random draw per flat, fixed seed) decides night by night from that
       heat; the switch-on threshold is fitted once on the typical May week (6.2 h a night)
    3  the AC flats re-run with those hours: their cooling -> electricity and the heat into the street
    4  the transformer under the block's expected load (AC in 4 / 15 / 50 % of flats) in the street
       air -> outages -> the AC flats re-run with the cut, and the outages checked again (rebound)
    5  every flat scored under: no cut / 20-21 h / 21-24 h / the grid's own cut, x no backup /
       inverter / generator, without and with the AC

Weathers: normal = typical year (TMYx) 1-7 May; heatwave = recorded 1-7 May 2024 (airport);
heatwave_acN = heatwave + street air with the AC heat of N % of flats (UWG, two passes).

Outputs (outputs/block/sengulam/):
    flats.csv     one row per flat x case: safe hours, night safe hours, heat dose, peak felt heat
    demand.csv    hourly grid draw of the block (24 flats) for each case, kW
    summary.json  block summaries, the loop (AC share -> street air -> load -> transformer -> cut ->
                  safe hours), the grid's cut hour by hour, checks against the report's targets,
                  the AC households, all inputs and their status
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import shutil

import numpy as np
import pandas as pd

import config
from oasis import block as B
from oasis import grid
from oasis import period as periods
from oasis import scenario, urban

NAME = "sengulam"
NORMAL = {"source": "typical", "start": "2001-05-01", "end": "2001-05-07"}
MAX_RERUNS = 4          # AC flats re-run with the grid cut until the outages stop changing
PLINTH_M2 = 28.0          # one flat's plinth area on the plate (data/typologies/sengulam.json source)


# --- Runs ----------------------------------------------------------------------------------------
def free_runs(flats, epw, work, period):
    return B.simulate([(i, f, B.design(f, period)) for i, f in enumerate(flats)], epw, work)


def ac_runs(case, flats, draws, work, cut=None, grid_cut=None, only=None):
    """The AC flats with each household's hours (minus the cut's); only: flat indices to run."""
    idx = range(len(flats)) if only is None else only
    jobs = [(i, flats[i], B.design(flats[i], case["period"], draws[i], case["on"][i], cut, grid_cut)) for i in idx]
    return B.simulate(jobs, case["epw"], work) if jobs else {}


def mean_cooling(res):
    """Mean cooling of the AC flats, hour by hour (W): the expected AC flat."""
    return np.mean([B.cooling_w(csv) for _, csv in res.values()], axis=0)


def mean_electric(res):
    """Mean AC electric draw of the AC flats, hour by hour (W)."""
    return np.mean([B.electric_w(csv) for _, csv in res.values()], axis=0)


def outdoor(res):
    df = pd.read_csv(next(iter(res.values()))[1])
    return df[[c for c in df.columns if "Outdoor Air Drybulb" in c][0]].to_numpy()


def new_case(name, epw, period, share, flats, draws, mu, work):
    """Steps 1-3 for one weather: free-running flats, the households' AC hours, the AC runs."""
    noac = free_runs(flats, epw, work / name / "noac", period)
    on = [B.ac_on_scored(B.bedroom_hi(*noac[i]), d, mu) for i, d in enumerate(draws)]
    case = {"name": name, "epw": epw, "period": period, "share": share, "noac": noac, "on": on,
            "t_out": outdoor(noac), "ac": {}}
    case["ac"]["none"] = ac_runs(case, flats, draws, work / name / "ac")
    return case


def add_fixed_cuts(case, flats, draws, work, cuts):
    """AC flats re-run where a fixed daily cut takes hours off their AC."""
    for cut in cuts:
        hrs = B.CUTS[cut]["hours"]
        hit = [i for i, d in enumerate(draws)
               if case["on"][i][np.isin(np.arange(len(case["on"][i])) % 24, hrs)].any() or B.asleep(np.array(hrs), d).any()]
        rerun = ac_runs(case, flats, draws, work / case["name"] / f"ac_{cut}", cut=cut, only=hit)
        case["ac"][cut] = {i: rerun.get(i, case["ac"]["none"][i]) for i in range(len(flats))}


# --- Load and the transformer --------------------------------------------------------------------
def flat_load_w(case, cut, ac_res, grid_cut=None):
    """Expected grid draw of one flat (W, hourly): (1 - share) without AC + share with it, each
    with the colony's backup mix (inverters in INVERTER_SHARE of flats, generators in GENERATOR_SHARE)."""
    n = len(case["t_out"])
    s = case["share"]
    cool = mean_electric(ac_res)
    cool_gen = mean_electric(case["ac"]["none"])
    total = np.zeros(n)
    for backup, share_b in (("none", 1 - B.INVERTER_SHARE - B.GENERATOR_SHARE),
                            ("inverter", B.INVERTER_SHARE), ("generator", B.GENERATOR_SHARE)):
        if share_b <= 0:
            continue
        no_ac = B.grid_w(n, cut, backup, None, grid_cut)
        with_ac = B.grid_w(n, cut, backup, cool_gen if backup == "generator" else cool, grid_cut)
        total += share_b * ((1 - s) * no_ac + s * with_ac)
    return total


def add_grid_cut(case, flats, draws, work, kva):
    """Step 4: outages from the transformer, the AC flats re-run with them, checked again (the AC
    pulls the rooms down again when the power returns). At most MAX_RERUNS re-runs."""
    ac_res = case["ac"]["none"]
    load_fn = lambda c: flat_load_w(case, "grid", ac_res, c) / 1000
    cut, theta, k = grid.outages(load_fn, case["t_out"], kva)
    first = cut.copy()
    passes, settled = 0, True
    while cut.any() and passes < MAX_RERUNS:
        passes += 1
        ac_res = ac_runs(case, flats, draws, work / case["name"] / f"ac_grid{passes}", cut="grid", grid_cut=cut)
        load_fn = lambda c, r=ac_res: flat_load_w(case, "grid", r, c) / 1000
        new, _, _ = grid.outages(load_fn, case["t_out"], kva)
        settled = bool((new == cut).all())
        if settled or passes == MAX_RERUNS:
            break
        cut = new | cut          # an outage once predicted stays (the run already has it)
    theta, k = grid.hot_spot(load_fn(cut), case["t_out"], kva)     # the transformer under the cut that was run
    case["ac"]["grid"] = ac_res
    case["grid_cut"] = cut
    case["grid"] = {"cut_hours": np.nonzero(cut)[0].tolist(), "first_pass_cut_hours": np.nonzero(first)[0].tolist(),
                    "reruns": passes, "settled": settled,
                    "hot_spot_c": np.round(theta, 1).tolist(), "loading": np.round(k, 3).tolist(),
                    "ambient_c": np.round(case["t_out"], 1).tolist(),
                    "max_hot_spot_c": round(float(theta.max()), 1), "max_loading": round(float(k.max()), 2),
                    "hours_at_risk": int((theta >= grid.LIMIT_RISK_C).sum()), "outage_hours": int(cut.sum()),
                    "outage_nights": int(len({h // 24 for h in np.nonzero(cut)[0]}))}


def sensitivity(case, design_peak_kw):
    """Outage hours for each tested rating (first pass, AC flats as without a cut)."""
    load_fn = lambda c: flat_load_w(case, "grid", case["ac"]["none"], c) / 1000
    out = {}
    for dl in grid.DESIGN_LOADINGS:
        cut, theta, _ = grid.outages(load_fn, case["t_out"], grid.rating_kva_per_flat(design_peak_kw, dl))
        out[str(dl)] = {"outage_hours": int(cut.sum()), "max_hot_spot_c": round(float(theta.max()), 1)}
    return out


# --- Scores ---------------------------------------------------------------------------------------
def score_case(flats, case, cuts):
    """Rows of flats.csv for one weather: every flat x AC x cut x backup."""
    rows, n = [], len(case["t_out"])
    for i, f in enumerate(flats):
        for ac in (False, True):
            for cut in cuts:
                mask = B.cut_mask(cut, n, case.get("grid_cut"))
                for backup in B.BACKUPS:
                    if cut == "none" and backup != "none":
                        continue
                    if not ac:
                        lay, csv = case["noac"][i]
                    elif backup == "generator" or cut == "none":
                        lay, csv = case["ac"]["none"][i]
                    else:
                        lay, csv = case["ac"][cut][i]
                    s, _ = B.score(lay, csv, mask if backup == "none" else np.zeros(n, bool))
                    rows.append({"weather": case["name"], "unit": f["unit"], "storey": f["storey"], "position": f["position"],
                                 "floor": f["floor"], "ac": ac, "cut": cut, "backup": backup,
                                 "safe_hours": s["safe_hours"], "night_safe_hours": s["night_safe_hours"],
                                 "hours_total": s["hours_total"], "hazard_hours_ch": s["hazard_hours_ch"],
                                 "max_heat_index_c": s["max_heat_index_c"], "max_indoor_temp_c": s["max_indoor_temp_c"],
                                 "safe_hours_low": s["safe_hours_low"], "safe_hours_high": s["safe_hours_high"],
                                 "ac_hours": int(case["on"][i].sum()) if ac else 0})
    return rows


def summarise(df, weather, ac_share):
    """Block numbers for one weather: worst / best flat per case, and the colony expectation."""
    out = {}
    for cut in B.CUTS:
        d = df[(df.weather == weather) & (df.cut == cut)]
        if d.empty:
            continue
        pick = lambda ac, backup: d[(d.ac == ac) & (d.backup == backup)].set_index(["unit", "storey"])["safe_hours"]
        none_na = pick(False, "none")
        if cut == "none":
            expected = (1 - ac_share) * none_na + ac_share * pick(True, "none")
        else:
            mix = lambda ac: ((1 - B.INVERTER_SHARE - B.GENERATOR_SHARE) * pick(ac, "none")
                              + B.INVERTER_SHARE * pick(ac, "inverter") + B.GENERATOR_SHARE * pick(ac, "generator"))
            expected = (1 - ac_share) * mix(False) + ac_share * mix(True)
        out[cut] = {"no_ac_mean": round(float(none_na.mean()), 1), "no_ac_min": int(none_na.min()),
                    "no_ac_max": int(none_na.max()),
                    "worst_flat": "{} storey {}".format(*none_na.idxmin()),
                    "best_flat": "{} storey {}".format(*none_na.idxmax()),
                    "expected_mean": round(float(expected.mean()), 1)}
    return out


def slope_pct_per_c(kw_series, t_series):
    """Daily peak against the day's minimum outdoor temperature: % of the mean peak per C."""
    peaks, tmins = [], []
    for kw, t in zip(kw_series, t_series):
        days = len(kw) // 24
        peaks += list(kw[:days * 24].reshape(days, 24).max(axis=1))
        tmins += list(t[:days * 24].reshape(days, 24).min(axis=1))
    slope = np.polyfit(tmins, peaks, 1)[0]
    return round(float(slope / np.mean(peaks) * 100), 1)


def demand_stats(kw):
    days = len(kw) // 24
    d = kw[:days * 24].reshape(days, 24)
    return {"peak_kw": round(float(d.max()), 2), "peak_hour": int(np.bincount(d.argmax(axis=1)).argmax()),
            "load_factor": round(float(d.mean() / d.max(axis=1).mean()), 2),
            "kwh_per_flat_month": round(float(kw.sum() / days * 30), 1)}


def main(test_flats=None):
    """test_flats: run only that many flats, into outputs/block/sengulam_test/ (a quick check)."""
    out_name = NAME if not test_flats else f"{NAME}_test"
    work = B.OUT / out_name / "runs"
    shutil.rmtree(work, ignore_errors=True)
    flats = B.flats(B.OUT / NAME)
    if test_flats:
        flats = flats[::max(len(flats) // test_flats, 1)][:test_flats]
    draws = B.ac_draws(len(flats))
    site = urban.site()
    if site is None:
        raise SystemExit("Set a neighbourhood first (Neighbourhood tab, or /api/urban/run): its form is used for the street air.")
    density = B.flats_per_m2(site["form"], PLINTH_M2)
    print(f"{len(flats)} flats; street air from '{site['name']}' form: {density * 1e4:.0f} flats a hectare", flush=True)
    today = B.AC_SHARE_TODAY

    # Step 1-2 on the typical week: fit the households' switch-on threshold to 6.2 h a night
    normal_epw = scenario.weather_file("airport", NORMAL)
    noac_n = free_runs(flats, normal_epw, work / "fit", NORMAL)
    mu, fitted_h = B.fit_threshold([B.bedroom_hi(*noac_n[i]) for i in range(len(flats))], draws)
    print(f"AC switch-on threshold: felt heat {mu} C (mean of the households) -> {fitted_h} h a night in a typical May week", flush=True)

    cases = {}
    cases["normal"] = new_case("normal", normal_epw, NORMAL, today, flats, draws, mu, work)
    cases["heatwave"] = new_case("heatwave", config.EPW, None, today, flats, draws, mu, work)
    for c in cases.values():
        add_fixed_cuts(c, flats, draws, work, ("evening", "overload"))

    # The transformer's rating: today's colony, typical-May peak, at DESIGN_LOADING
    design_peak = float(flat_load_w(cases["normal"], "none", cases["normal"]["ac"]["none"]).max()) / 1000
    kva = grid.rating_kva_per_flat(design_peak)
    print(f"transformer: {kva:.3f} kVA a flat (typical-May peak {design_peak:.3f} kW a flat at {grid.DESIGN_LOADING:.0%})", flush=True)
    for c in cases.values():
        add_grid_cut(c, flats, draws, work, kva)
        print(f"{c['name']}: {c['grid']['outage_hours']} outage hours, hot spot up to {c['grid']['max_hot_spot_c']} C", flush=True)

    # The AC heat into the street, two passes per uptake level
    street = {}
    heat = lambda res: mean_cooling(res) + mean_electric(res)   # condenser rejects cooling + electric
    q = heat(cases["heatwave"]["ac"]["none"])
    by_hour = lambda x: np.array([x[h::24].mean() for h in range(24)])
    for share in B.AC_UPTAKE:
        tag = f"ac{int(share * 100)}"
        extra = density * share * by_hour(q)
        epw1, _ = B.street_air(site, extra, work, f"{tag}_p1")
        p1 = new_case(f"heatwave_{tag}_p1", epw1, None, share, flats, draws, mu, work)
        extra = density * share * by_hour(heat(p1["ac"]["none"]))
        epw, delta = B.street_air(site, extra, work, f"{tag}_p2")
        c = new_case(f"heatwave_{tag}", epw, None, share, flats, draws, mu, work)
        add_fixed_cuts(c, flats, draws, work, ("evening",))
        add_grid_cut(c, flats, draws, work, kva)
        cases[c["name"]] = c
        street[tag] = {"ac_share": share, "waste_heat_w_m2_by_hour": np.round(extra, 2).tolist(),
                       "street_minus_airport_c_by_hour": delta.tolist(),
                       "night_c": round(float(delta[[20, 21, 22, 23, 0, 1, 2, 3, 4, 5]].mean()), 2),
                       "max_c": float(delta.max())}
        print(f"{tag}: street air +{street[tag]['night_c']} C at night; {c['grid']['outage_hours']} outage hours", flush=True)

    # Scores
    cuts_of = lambda name: tuple(B.CUTS) if name in ("normal", "heatwave") else ("none", "evening", "grid")
    rows = []
    for name, c in cases.items():
        rows += score_case(flats, c, cuts_of(name))
    df = pd.DataFrame(rows)
    out_dir = B.OUT / out_name
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "flats.csv", index=False)

    # Electricity of the block (24 flats)
    demand = {}
    for name, c in cases.items():
        for cut in cuts_of(name):
            res = c["ac"][cut] if cut != "none" else c["ac"]["none"]
            demand[f"{name}|{cut}|ac{int(c['share'] * 100)}"] = flat_load_w(c, cut, res, c.get("grid_cut")) * len(flats) / 1000
    pd.DataFrame({k: np.round(v, 3) for k, v in demand.items()}).to_csv(out_dir / "demand.csv", index_label="hour")

    # Checks against the report's targets
    hw = cases["heatwave"]
    ac_cool = np.concatenate([B.cooling_w(csv) for _, csv in hw["ac"]["none"].values()])
    ac_elec = np.concatenate([B.electric_w(csv) for _, csv in hw["ac"]["none"].values()])
    on_all = np.concatenate(hw["on"])
    slopes = {}
    for share in B.AC_UPTAKE:
        series = [flat_load_w(dict(c, share=share), "none", c["ac"]["none"]) for c in (cases["normal"], hw)]
        slopes[f"ac{int(share * 100)}"] = slope_pct_per_c(series, [cases["normal"]["t_out"], hw["t_out"]])
    per_flat = {w: demand[f"{w}|none|ac{int(today * 100)}"] / len(flats) for w in ("normal", "heatwave")}
    checks = {
        "flat_kwh_month_model": round(float(B.base_profile_w().sum() * 30 / 1000), 1),
        "flat_kwh_month_reported": B.FLAT_KWH_MONTH_REPORTED,
        "ac": B.ac_checks(ac_cool, ac_elec, on_all),
        "ac_typical_week_hours": fitted_h,
        "demand": {**{w: demand_stats(v) for w, v in per_flat.items()},
                   "peak_per_c_tmin_pct": slopes[f"ac{int(today * 100)}"], "peak_per_c_tmin_pct_by_share": slopes,
                   "reported_tn_pct_per_c": 2.3},
    }

    # The loop, one row per AC share in the heatwave
    loop = []
    for name in ["heatwave"] + [f"heatwave_ac{int(s * 100)}" for s in B.AC_UPTAKE]:
        c = cases[name]
        d = df[(df.weather == name) & ~df.ac & (df.backup == "none")]
        res = summarise(df, name, c["share"])
        tag = name.split("_")[1] if "_" in name else None
        kw = demand[f"{name}|none|ac{int(c['share'] * 100)}"] / len(flats)
        loop.append({"weather": name, "ac_share": c["share"],
                     "street_night_c": street[tag]["night_c"] if tag else 0.0,
                     "ac_hours_per_night": round(float(np.mean([o.sum() for o in c["on"]]) / (len(c["t_out"]) / 24)), 1),
                     "peak_kw_per_flat": round(float(kw.max()), 3), "peak_hour": demand_stats(kw)["peak_hour"],
                     "max_loading": c["grid"]["max_loading"], "max_hot_spot_c": c["grid"]["max_hot_spot_c"],
                     "outage_hours": c["grid"]["outage_hours"], "outage_nights": c["grid"]["outage_nights"],
                     "no_ac_safe_no_cut": round(float(d[d.cut == "none"].safe_hours.mean()), 1),
                     "no_ac_safe_grid_cut": round(float(d[d.cut == "grid"].safe_hours.mean()), 1),
                     "expected_safe_grid_cut": res.get("grid", {}).get("expected_mean")})

    summary = {
        "block": NAME, "flats": len(flats), "storeys": flats[0]["storeys"],
        "units": sorted({f["unit"] for f in flats}),
        "hours": {w: int(df[df.weather == w]["hours_total"].iloc[0]) for w in df.weather.unique()},
        "weathers": {"normal": periods.label(NORMAL), "heatwave": periods.label(None),
                     **{f"heatwave_{t}": f"{periods.label(None)} + street air, AC in {int(v['ac_share'] * 100)} % of flats"
                        for t, v in street.items()}},
        "cuts": {k: v["label"] for k, v in B.CUTS.items()}, "backups": B.BACKUPS,
        "shares": {"ac_today": today, "inverter": B.INVERTER_SHARE, "generator": B.GENERATOR_SHARE,
                   "ac_uptake": B.AC_UPTAKE},
        "results": {w: summarise(df, w, cases[w]["share"]) for w in df.weather.unique()},
        "loop": loop,
        "grid": {"rating_kva_per_flat": round(kva, 4), "design_peak_kw_per_flat": round(design_peak, 3),
                 "design_loading": grid.DESIGN_LOADING, "limit_fail_c": grid.LIMIT_FAIL_C,
                 "limit_risk_c": grid.LIMIT_RISK_C, "repair_h": grid.REPAIR_H,
                 "cases": {n: c["grid"] for n, c in cases.items()},
                 "sensitivity": {n: sensitivity(c, design_peak) for n, c in cases.items()}},
        "street_air": street,
        "street_air_site": {"name": site["name"], "form": site["form"], "flats_per_hectare": round(density * 1e4)},
        "checks": checks,
        "households": {"threshold_mean_c": mu, "threshold_sd_c": B.AC_THRESHOLD_SD_C, "seed": B.AC_SEED,
                       "draws": [dict(d, unit=f["unit"], storey=f["storey"],
                                      threshold_c=round(mu + B.AC_THRESHOLD_SD_C * d["z"], 1)) for d, f in zip(draws, flats)]},
        "inputs": {
            "ac": {"rooms": B.AC_ROOMS, "hours": "each night from the felt heat (households)",
                   "setpoint_c": B.AC_SETPOINT_C[0], "cop": B.AC_COP,
                   "cop_model": "rated at 35 C; DOE-2 single-speed DX curves: EIR with outdoor air, PLF = 0.85 + 0.15 PLR", "capacity_w": B.AC_COOL_CAPACITY_W,
                   "bedtime_h": B.AC_BEDTIME_H, "wake_h": B.AC_WAKE_H, "fit_target_h": B.AC_HOURS_TARGET},
            "flat_base_w_by_hour": np.round(B.base_profile_w(), 1).tolist(),
            "status": {"flat_energy": "Reported (one Perumbakkam flat, 90 kWh a month)",
                       "ac_draw": "Measured elsewhere (Prayas 2020, 1.16 kW while running)",
                       "ac_hours": "Fitted (6.2 h a night in a typical May week, monitored homes 2022)",
                       "ac_bedtime": "Measured elsewhere (on around 22:00, off around 06:00)",
                       "ac_setpoint": "Measured elsewhere (24 C central, 21-26 C)",
                       "ac_threshold_spread": "Chosen (1.5 C between households)",
                       "ac_cop": "Assumed", "ac_share": "Inferred from surveys (4 %)",
                       "inverter_share": "Assumed (8 %, range 5-15 %)", "uptake": "Assumed scenarios",
                       "overload_cut": "Inferred from reported night outages (21:00-24:00)",
                       "grid_cut": "Model (IEC 60076-7 transformer heating, fails above 140 C, 3 h repair: assumed)",
                       "transformer_rating": "Assumed (today's typical-May peak = 70 % of rating; 50 / 90 % tested)",
                       "street_heat": "Model (UWG; only the AC heat's change is applied)"},
        },
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(loop, indent=1))
    print(json.dumps(checks, indent=1))


if __name__ == "__main__":
    import sys
    main(int(sys.argv[sys.argv.index("--test") + 1]) if "--test" in sys.argv else None)
