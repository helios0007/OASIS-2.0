"""Whole-block analysis of a TNUHDB block (Sengulam Colony, G+3 as built): every flat on
every storey, normal weather and the recorded heatwave, power cuts with and without backup,
air conditioners in some flats, the heat they throw into the street and the electricity the
block draws. Run by scripts/simulate/run_block.py; results in outputs/block/<name>/.

Where each number comes from (research report "Chennai grid demand and social data",
docs/research/reports/ and docs/research/notes/; status as in that report):

    Flat electricity without AC   one fan running where people are, two in the evening, a fridge,
                                  tube lights, a TV; scaled to the documented Perumbakkam TNUHDB flat,
                                  about 90 kWh a month (Reported, one household, DT Next 2023).
    AC                            a 1.5 TR split in the bedroom (68 % of units, Prayas 2020), rated
                                  COP 3.0 at 35 C outdoor (Assumed); the electric draw follows the
                                  outdoor air at the condenser and the part load (DOE-2 single-speed
                                  DX curves, see ac_electric_w). Used as the weather asks (report: Monte Carlo draws, not
                                  a fixed schedule): each AC flat has its own bedtime (22:00 +- 1 h),
                                  wake-up (06:00 +- 0.5 h), set-point (24 C, 21-26 C) and felt-heat
                                  threshold; on a night the AC goes on from the first hour after
                                  bedtime that the free-running bedroom's heat index reaches the
                                  threshold, and stays on until wake-up (windows shut and the bedroom
                                  door closed while it runs). The thresholds' mean is fitted so that a
                                  typical May week gives the measured 6.2 h a night (monitored homes,
                                  Energy Informatics 2022); hotter nights then switch on more ACs,
                                  earlier. Checks: mean draw while running against Prayas's 1.16 kW,
                                  demand per C of night minimum against Tamil Nadu's 2.3 %.
    Power cut from the grid       oasis/grid.py: the colony's transformer heats under the hourly load
                                  in the street air (IEC 60076-7) and fails above a 140 C hot spot;
                                  the flats are then without power for 3 h (fans off unless an
                                  inverter, AC off unless a generator). Its rating is the one number
                                  no public source gives (assumed: today's typical-May peak = 70 %).
    AC share of flats             4 % today (Inferred from surveys: CLASP/BEE 2024, lower-income homes);
                                  15 % and 50 % as uptake scenarios (Assumption, report).
    Inverter share                8 % (Assumption: 5-15 %, nothing local). An inverter keeps the fans
                                  and lights on through a cut (900 VA, 150 Ah: 6-8 h of fans), then
                                  recharges from the grid. A generator (user's choice; none in the
                                  government blocks) also keeps the AC on.
    Power cuts                    20:00-21:00 every evening (the OASIS stress case) and 21:00-24:00
                                  (local transformer overload: the measured Chennai night peak is at
                                  22:00 and officials watch 18:00-24:00; report).
    AC heat into the street       Q_cool + electric draw from every AC flat, as W per m2 of site from the
                                  zone's satellite form, added to UWG's street heat; street air =
                                  airport + (UWG with the AC heat - UWG without), two passes
                                  (the AC load is re-run in the warmer street air).
"""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import config
from oasis import period as periods
from oasis import scenario, urban
from oasis.build_idf import run_days
from oasis.build_layout import AC_COOL_CAPACITY_W, build_layout_idf
from oasis.metrics import SAFE_LIMIT_C, heat_index_c
from oasis.params import BASELINE
from oasis.read_layout_3dm import extract_unit, list_units
from oasis.simulate import run
from oasis.unit import occupied_hourly, plan_geometry, room_hourly, summary_of

OUT = config.OUT / "block"
BLOCK_FILE = config.ROOT / "data" / "layouts" / "sengulam_block.3dm"
TYPOLOGY = config.ROOT / "data" / "typologies" / "sengulam.json"

# --- AC -------------------------------------------------------------------------------
AC_ROOMS = ["bedroom"]
AC_HOURS = [22, 23, 0, 1, 2, 3, 4, 5]  # the old fixed schedule (kept for reference in summary.json)
AC_COP = 3.0                          # rated, at 35 C outdoor / 19.4 C indoor wet-bulb (Assumed)
# Electric draw of a single-speed split AC off its rating (the DOE-2 / EnergyPlus default curves of
# Coil:Cooling:DX:SingleSpeed): EIR(T) biquadratic in indoor wet-bulb x and outdoor dry-bulb y, and
# the part-load factor PLF = 0.85 + 0.15 PLR (compressor cycling). electric = Q x EIR(T) / (COP x PLF).
AC_EIR_FT = (0.342414409, 0.034885008, -0.000623700, 0.004977216, 0.000437951, -0.000728028)
AC_CAP_FT = (0.942587793, 0.009543347, 0.000683770, -0.011042676, 0.000005249, -0.000009720)
AC_PLF = (0.85, 0.15)
AC_INDOOR_WB_C = 19.4                 # indoor wet-bulb held at the rating point (bedroom ~25 C, 55 % RH)
AC_DRAW_MEASURED_KW = 1.16            # Prayas 2020: 1,250 kWh over 1,077 h a year
AC_HOURS_MEASURED = (5.4, 6.2)        # h a day: Delhi survey (Khosla 2021), monitored homes (2022)
AC_HOURS_TARGET = 6.2                 # h a night in a typical May week: the fit target (monitored summer homes)
AC_BEDTIME_H = (22.0, 1.0)            # mean, sd (report: on around 22:00 +- 1 h)
AC_WAKE_H = (6.0, 0.5)                # mean, sd (report: off around 06:00)
AC_SETPOINT_C = (24.0, 1.5, 21.0, 26.0)   # mean, sd, min, max (report: 24 C central, 21-26 C)
AC_THRESHOLD_SD_C = 1.5               # spread of the switch-on felt heat between households (chosen)
AC_SEED = 2026                        # fixed, so every run draws the same households


def ac_draws(n_flats, seed=AC_SEED):
    """One household per flat: bedtime and wake-up hour, set-point, and a standard-normal score for
    its switch-on threshold (threshold = fitted mean + AC_THRESHOLD_SD_C x score)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_flats):
        bed = int(np.clip(round(rng.normal(*AC_BEDTIME_H)), 20, 24)) % 24   # 0 = midnight
        wake = int(np.clip(round(rng.normal(*AC_WAKE_H)), 5, 7))
        sp = float(np.clip(rng.normal(*AC_SETPOINT_C[:2]), *AC_SETPOINT_C[2:]))
        out.append({"bed": bed, "wake": wake, "setpoint_c": round(sp, 1), "z": float(rng.normal())})
    return out


def asleep(hour, d):
    """True in the hours household d is in bed (bedtime to wake-up)."""
    if d["bed"] == 0:
        return hour < d["wake"]
    return (hour >= d["bed"]) | (hour < d["wake"])


def ac_on_scored(bed_hi, d, mean_threshold_c):
    """AC on (True) hour by hour over the scored days: from the first hour in bed that the
    free-running bedroom's heat index reaches the household's threshold, until wake-up."""
    theta = mean_threshold_c + AC_THRESHOLD_SD_C * d["z"]
    hour = np.arange(len(bed_hi)) % 24
    on = np.zeros(len(bed_hi), bool)
    latched = False
    for i, h in enumerate(hour):
        if not asleep(h, d):
            latched = False
            continue
        latched = latched or bed_hi[i] >= theta
        on[i] = latched
    return on


def fit_threshold(bed_his, draws, target_h=AC_HOURS_TARGET):
    """Mean switch-on threshold (heat index, C) that gives target_h AC hours a night on average
    over the flats (bed_his: each flat's free-running bedroom heat index over the scored days)."""
    nights = len(bed_his[0]) / 24
    hours = lambda mu: np.mean([ac_on_scored(hi, d, mu).sum() / nights for hi, d in zip(bed_his, draws)])
    lo, hi = 20.0, 50.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if hours(mid) > target_h else (lo, mid)
    mu = (lo + hi) / 2
    return round(mu, 2), round(float(hours(mu)), 2)


def bedroom_hi(lay, csv):
    """The AC room's heat index (fans on, no cut) hour by hour from a free-running run."""
    rooms_h, _ = room_hourly(csv, lay, [])
    return rooms_h[AC_ROOMS[0]]["hi"]

# --- Shares (report table) ---------------------------------------------------------------
AC_SHARE_TODAY = 0.04
AC_UPTAKE = [0.04, 0.15, 0.50]
INVERTER_SHARE = 0.08
GENERATOR_SHARE = 0.0                 # government blocks: none (user)

# --- Flat electricity without AC (W by hour of the day), scaled to 90 kWh a month ----------
FLAT_KWH_MONTH_REPORTED = 90.0
FAN_W, FRIDGE_W, LIGHT_W, TV_W = 60.0, 35.0, 20.0, 70.0


def base_profile_w():
    """Grid draw of a flat without AC for each hour of the day (W), before any cut."""
    w = np.full(24, FRIDGE_W)
    for h in range(24):
        living = 6 <= h < 24          # people in the living room / entrance room by day and evening
        bed = h >= 21 or h < 6        # bedroom fan from 21:00
        w[h] += FAN_W * (living + bed)
        if 18 <= h < 23:
            w[h] += 2 * LIGHT_W
        if h == 5:
            w[h] += LIGHT_W
        if 18 <= h < 22:
            w[h] += TV_W
    return w * FLAT_KWH_MONTH_REPORTED / (w.sum() * 30 / 1000)   # scaled to the reported month


def backed_up_w(base):
    """What an inverter carries in a cut: the fans and lights, not the fridge or the TV (W by hour)."""
    return np.clip(base - FRIDGE_W - TV_W * np.isin(np.arange(24), range(18, 22)), 0, None)


CUTS = {
    "none": {"label": "No power cut", "hours": []},
    "evening": {"label": "Cut 20:00-21:00", "hours": [20]},
    "overload": {"label": "Cut 21:00-24:00", "hours": [21, 22, 23]},
    "grid": {"label": "Cut when the transformer fails (from the load)", "hours": None},   # hours from oasis/grid.py
}


def cut_mask(cut, n, grid_cut=None):
    """Boolean mask of the cut over n hours: a fixed daily cut, or the grid's predicted outages."""
    if CUTS[cut]["hours"] is None:
        return np.zeros(n, bool) if grid_cut is None else np.asarray(grid_cut, bool)
    return np.isin(np.arange(n) % 24, CUTS[cut]["hours"])
BACKUPS = {"none": "No backup", "inverter": "Inverter (fans on)", "generator": "Generator (fans and AC on)"}
INVERTER_EFFICIENCY = 0.8             # battery round trip, chosen
RECHARGE_HOURS = 3


# --- Flats ---------------------------------------------------------------------------------
def flats(work):
    """Every flat of the block: (unit, storey) with its plan file, position and floor."""
    units = list_units(BLOCK_FILE)
    out = []
    for u in units:
        plan = work / "plans" / f"{u['id']}.3dm"
        plan.parent.mkdir(parents=True, exist_ok=True)
        if not plan.exists():
            extract_unit(BLOCK_FILE, u["id"], plan)
        storeys = u["storeys"] or json.loads(TYPOLOGY.read_text())["storeys"]
        for s in range(1, storeys + 1):
            out.append({"unit": u["id"], "storey": s, "storeys": storeys, "position": u["position"],
                        "floor": "top" if s == storeys else "middle", "plan": plan})
    return out


def design(f, period=None, draw=None, on_scored=None, cut=None, grid_cut=None):
    """Model parameters of one flat. With draw and on_scored (the household and its AC hours over the
    scored days): the bedroom AC runs in those hours, off in the cut's hours (no generator). The
    spin-up days before take the household's every-night schedule."""
    p = dict(BASELINE, airflow_model="afn", storey=f["storey"], floor=f["floor"])
    p = periods.apply(p, period) if period else p
    if draw is None:
        return p
    n_run = len(run_days(p)) * 24
    n = len(on_scored)
    hour = np.arange(n_run) % 24
    on = np.concatenate([asleep(hour[:n_run - n], draw), on_scored]).astype(bool)
    if cut and cut != "none":
        c = cut_mask(cut, n_run) if CUTS[cut]["hours"] is not None else \
            np.concatenate([np.zeros(n_run - n, bool), cut_mask(cut, n, grid_cut)])
        on &= ~c
    p.update(ac_rooms=AC_ROOMS, ac_on=on.astype(float).tolist(), ac_setpoint_c=draw["setpoint_c"])
    return p


def simulate(jobs, epw, work):
    """jobs: [(key, flat, params)] -> {key: eplusout.csv}. Models written one by one, run side by side."""
    work.mkdir(parents=True, exist_ok=True)
    built = []
    for i, (key, f, p) in enumerate(jobs):
        lay, _ = plan_geometry(f["plan"])
        built.append((key, lay, build_layout_idf(lay, p, work / f"{i}.idf"), work / str(i)))
    with ThreadPoolExecutor(max_workers=8) as pool:
        csvs = list(pool.map(lambda j: run(j[2], j[3], epw), built))
    return {key: (lay, csv) for (key, lay, *_), csv in zip(built, csvs)}


def biquad(c, x, y):
    return c[0] + c[1] * x + c[2] * x * x + c[3] * y + c[4] * y * y + c[5] * x * y


def ac_electric_w(cool_w, t_out_c, cop=AC_COP, wb_c=AC_INDOOR_WB_C):
    """Hourly electric draw (W) of the split AC delivering cool_w (W) with the condenser in
    t_out_c (C): Q x EIR(T) / (COP x PLF(PLR)), PLR = Q / capacity at that temperature."""
    q = np.asarray(cool_w, float)
    t = np.asarray(t_out_c, float)
    cap = AC_COOL_CAPACITY_W * biquad(AC_CAP_FT, wb_c, t)
    plr = np.clip(q / cap, 0.0, 1.0)
    plf = np.maximum(AC_PLF[0] + AC_PLF[1] * plr, 0.7)
    return np.where(q > 0, q * biquad(AC_EIR_FT, wb_c, t) / (cop * plf), 0.0)


def electric_w(csv):
    """Hourly AC electric draw (W) from an AC flat's run (its own outdoor air)."""
    df = pd.read_csv(csv)
    df.columns = df.columns.str.strip()
    t = df[[c for c in df.columns if "Outdoor Air Drybulb" in c][0]].to_numpy()
    return ac_electric_w(cooling_w(csv), t)


def cooling_w(csv):
    """Hourly AC cooling delivered (W) from an AC flat's run."""
    df = pd.read_csv(csv)
    df.columns = df.columns.str.strip()
    cols = [c for c in df.columns if "Ideal Loads Zone Total Cooling Energy" in c]
    return (df[cols].sum(axis=1) / 3600).to_numpy() if cols else np.zeros(len(df))


def score(lay, csv, cut_hours):
    rooms_h, cut = room_hourly(csv, lay, cut_hours)
    h = occupied_hourly(rooms_h, lay, cut)
    s = summary_of(h)
    hour = np.arange(len(h)) % 24
    night = (hour >= 22) | (hour < 6)
    s["night_safe_hours"] = int((~h["danger"].to_numpy(bool) & night).sum())
    return s, h


# --- Street air with the AC heat --------------------------------------------------------------
def flats_per_m2(form, plinth_m2):
    """Flats per m2 of site from the zone's satellite form: built share x storeys / flat footprint."""
    storeys = max(form["mean_height_m"] / json.loads(TYPOLOGY.read_text())["floor_to_floor_m"], 1.0)
    return form["site_coverage"] * storeys / plinth_m2


def street_air(site, extra_w_m2, work, tag):
    """Airport heatwave + (UWG with the extra heat - UWG without): only the AC heat's effect is added,
    not UWG's own city offset (which has the wrong sign near the coast, HANDOFF)."""
    base = work / "uwg_base.epw"
    if not base.exists():
        urban.urban_air(site["form"], site["tree_cover"], site["grass_cover"], base, "no_ac", site["street_heat_w_m2"])
    hot = work / f"uwg_{tag}.epw"
    urban.urban_air(site["form"], site["tree_cover"], site["grass_cover"], hot, "no_ac", site["street_heat_w_m2"],
                    extra_heat_w_m2=list(extra_w_m2))
    from oasis.ac_heat import rh_from_dewpoint
    a, b0, b1 = (x.read_text().splitlines() for x in (config.EPW, base, hot))
    out, delta = [], np.zeros(24)
    n = np.zeros(24)
    for i, line in enumerate(a):
        f = line.split(",")
        if i >= 8 and len(f) > 20 and b0[i] != b1[i]:
            g0, g1 = b0[i].split(","), b1[i].split(",")
            dt, dd = float(g1[6]) - float(g0[6]), float(g1[7]) - float(g0[7])
            t, td = float(f[6]) + dt, min(float(f[7]) + dd, float(f[6]) + dt)
            f[6], f[7], f[8] = f"{t:.1f}", f"{td:.1f}", f"{rh_from_dewpoint(t, td):.0f}"
            h = int(f[3]) - 1
            delta[h] += dt
            n[h] += 1
        out.append(",".join(f))
    epw = work / f"street_{tag}.epw"
    epw.write_text("\n".join(out) + "\n")
    return epw, np.round(delta / np.maximum(n, 1), 2)


# --- Electricity ------------------------------------------------------------------------------
def grid_w(hours, cut, backup, ac_elec=None, grid_cut=None):
    """Hourly grid draw of one flat (W) over the scored hours: base load, nothing in a cut, an
    inverter's recharge after each cut, the AC's electric draw (ac_electric_w) when it has grid power.
    cut: a CUTS key; for "grid", grid_cut is the outage mask from oasis/grid.py."""
    hod = np.arange(hours) % 24
    base = base_profile_w()[hod]
    cut_on = cut_mask(cut, hours, grid_cut)
    w = np.where(cut_on, 0.0, base)
    if backup == "inverter" and cut_on.any():
        backed = backed_up_w(base_profile_w())[hod]
        i = 0
        while i < hours:                  # each cut: the battery's energy back over the next hours
            if not cut_on[i]:
                i += 1
                continue
            j = i
            while j < hours and cut_on[j]:
                j += 1
            used = backed[i:j].sum() / INVERTER_EFFICIENCY
            after = [k for k in range(j, min(j + RECHARGE_HOURS, hours)) if not cut_on[k]]
            w[after] += used / max(len(after), 1)
            i = j
    if ac_elec is not None:
        w = w + np.where(cut_on & (backup != "generator"), 0.0, ac_elec)
    return w


def ac_checks(ac_cool, ac_elec, on_hours):
    """ac_cool / ac_elec: hourly cooling and electric draw of the AC flats, end to end; on_hours:
    their hours with the AC on."""
    on = np.asarray(on_hours, bool) & (ac_cool > 1.0)
    days = len(ac_cool) / 24
    return {"mean_draw_running_kw": round(float(ac_elec[on].mean()) / 1000, 2) if on.any() else 0.0,
            "mean_draw_running_kw_fixed_cop": round(float((ac_cool[on] / AC_COP).mean()) / 1000, 2) if on.any() else 0.0,
            "mean_cop_running": round(float(ac_cool[on].sum() / ac_elec[on].sum()), 2) if on.any() else 0.0,
            "mean_cooling_running_kw": round(float(ac_cool[on].mean()) / 1000, 2) if on.any() else 0.0,
            "measured_draw_kw": AC_DRAW_MEASURED_KW,
            "hours_on_per_day": round(float(np.sum(on_hours) / days), 1), "measured_hours_per_day": list(AC_HOURS_MEASURED),
            "kwh_per_night": round(float(ac_elec.sum() / 1000 / days), 2)}
