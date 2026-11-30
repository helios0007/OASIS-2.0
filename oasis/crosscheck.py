"""Cross-checks of OASIS against other tools and published references (not against research papers).

The calibration (scripts/calibration/calibrate_homes.py, oasis/validation.py) checks the model against measured homes.
These checks ask a different question: does each part of OASIS give what an independent tool or a
published reference gives for the same inputs? This is how building and outdoor-heat tools are
usually checked when measurements are short (inter-model comparison, ASHRAE Standard 140 style).

    1  climate   OASIS's design conditions (oasis/climate.py, from the station record) against the
                 ASHRAE Handbook 2025 Fundamentals, ch. 14, for Chennai airport (WMO 432790), as
                 printed in the TMYx weather file's DESIGN CONDITIONS line.
    2  felt heat OASIS's NWS heat index (metrics.heat_index_c) against pythermalcomfort's own
                 implementation of the same formula (Rothfusz) and against the extended heat index
                 (Lu & Romps 2022), over the indoor range that matters (27-45 C, 30-95 % RH).
    3  outdoor   SOLWEIG-GPU's UTCI in each 2 m cell against pythermalcomfort's UTCI from the same
                 air, humidity, Tmrt and wind; and SOLWEIG against OASIS's own screening model
                 (oasis/zone_maps.py) for the same zone and hour.
    4  room      EnergyPlus (the OASIS room) against an independent simple hourly model, the
                 ISO 13790 / EN ISO 52016 five-resistance one-capacitance (5R1C) network, for the
                 same room, weather, internal gains and air change rate (taken from the EnergyPlus
                 run: the airflow model is checked against the loggers, not here). Solar gains are
                 computed here from the weather file (isotropic sky), not taken from EnergyPlus.
                 The baseline and the three MVP changes are run in both: the check is whether the
                 two models rank the changes the same, not only whether they agree hour by hour.
    5  BESTEST   ASHRAE Standard 140 free-float cases 600FF / 900FF and, with night ventilation,
                 650FF / 950FF, built with OASIS's own model writer (oasis/bestest.py), against the
                 six programs of the standard's Annex B8.
    6  daylight  OASIS's Radiance pipeline against exact sky-component answers for openings in a black
                 room, uniform and CIE overcast skies, and the sun's flux (oasis/crosscheck_daylight.py).
    7  body      JOS-3 (oasis/agents.py) against ISO 7933:2023 Predicted Heat Strain, same person,
                 rooms and hours (oasis/crosscheck_body.py).

    python scripts/checks/run_crosscheck.py      -> outputs/crosscheck/crosscheck.json
"""
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import config
from oasis import build_idf as B
from oasis import metrics
from oasis.climate import sun_position
from oasis.params import BASELINE, INTERVENTIONS

OUT = config.OUT / "crosscheck"


# --- 1 Climate against the ASHRAE Handbook -------------------------------------------------------
def ashrae_from_epw(epw=config.TMYX_EPW):
    """The cooling design conditions on an EPW's DESIGN CONDITIONS line (ASHRAE Handbook)."""
    line = Path(epw).read_text(errors="ignore").splitlines()[1].split(",")
    src = line[2]
    c = line[line.index("Cooling") + 1:]
    e = line[line.index("Extremes") + 1:]
    f = lambda i: float(c[i])
    return {"source": src, "station": Path(epw).read_text(errors="ignore").splitlines()[0].split(",")[1],
            "0.4%": {"dry_bulb_c": f(2), "mean_coincident_wet_bulb_c": f(3), "wet_bulb_c": f(8), "mean_coincident_dry_bulb_c": f(9),
                     "dew_point_c": f(16)},
            "1%": {"dry_bulb_c": f(4), "mean_coincident_wet_bulb_c": f(5), "wet_bulb_c": f(10), "mean_coincident_dry_bulb_c": f(11),
                   "dew_point_c": f(19)},
            "2%": {"dry_bulb_c": f(6), "mean_coincident_wet_bulb_c": f(7), "wet_bulb_c": f(12), "mean_coincident_dry_bulb_c": f(13),
                   "dew_point_c": f(22)},
            "extreme_annual_max_c": {"mean": float(e[4]), "sd": float(e[6])}}


def check_climate():
    pid = (config.OUT / "projects" / "current.txt")
    pid = pid.read_text().strip() if pid.exists() else None
    cj = config.OUT / "projects" / (pid or "") / "climate" / "climate.json"
    if not pid or not cj.exists():
        return {"status": "no climate analysis in the current project (run scripts/simulate/run_climate.py)"}
    ours = json.loads(cj.read_text(encoding="utf-8"))["design_conditions"]
    ref = ashrae_from_epw()
    rows = []
    for pct in ("0.4%", "1%", "2%"):
        for k, label in (("dry_bulb_c", "dry bulb"), ("mean_coincident_wet_bulb_c", "mean coincident wet bulb"),
                         ("wet_bulb_c", "wet bulb (evaporation)"), ("mean_coincident_dry_bulb_c", "its mean coincident dry bulb"),
                         ("dew_point_c", "dew point")):
            a, b = ours[pct].get(k), ref[pct].get(k)
            if a is not None and b is not None:
                rows.append({"item": f"{pct} {label}", "oasis": a, "reference": b, "diff": round(a - b, 1)})
    a, b = ours["extreme_annual_max_c"]["mean"], ref["extreme_annual_max_c"]["mean"]
    rows.append({"item": "mean annual maximum", "oasis": a, "reference": b, "diff": round(a - b, 1)})
    d = np.array([abs(r["diff"]) for r in rows])
    return {"reference": f"{ref['source']}, {ref['station']} (WMO 432790), in the TMYx file header",
            "oasis": f"oasis/climate.py design_conditions, station record {json.loads(cj.read_text(encoding='utf-8')).get('years')}",
            "rows": rows, "mean_abs_diff_c": round(float(d.mean()), 2), "max_abs_diff_c": round(float(d.max()), 2),
            "within_0_5_c": int((d <= 0.5).sum()), "n": len(rows)}


# --- 2 Felt heat -------------------------------------------------------------------------------
def check_heat_index():
    from pythermalcomfort.models import heat_index_rothfusz
    t, rh = np.meshgrid(np.arange(27, 45.01, 0.5), np.arange(30, 95.01, 1))
    t, rh = t.ravel(), rh.ravel()
    ours = metrics.heat_index_c(t, rh)
    ptc = np.asarray(heat_index_rothfusz(tdb=t, rh=rh, round_output=False, limit_inputs=False).hi, float)
    ext = metrics.heat_index_ext_c(t, rh)
    near = (ours >= 36) & (ours <= 46)                   # around the 41 C safe limit
    agree = lambda a, b, m: float(np.mean((a[m] >= metrics.SAFE_LIMIT_C) == (b[m] >= metrics.SAFE_LIMIT_C)))
    return {"grid": "air 27-45 C every 0.5 C x RH 30-95 % every 1 %", "points": int(len(t)),
            "vs_pythermalcomfort_rothfusz": {"max_abs_diff_c": round(float(np.max(np.abs(ours - ptc))), 3),
                                             "same_verdict_share": round(agree(ours, ptc, np.ones_like(near)), 4)},
            "vs_extended_lu_romps": {"mean_diff_c": round(float(np.mean(ours - ext)), 2),
                                     "max_abs_diff_c": round(float(np.max(np.abs(ours - ext))), 2),
                                     "mean_abs_diff_near_limit_c": round(float(np.mean(np.abs(ours - ext)[near])), 2),
                                     "same_verdict_share_near_limit": round(agree(ours, ext, near), 3)}}


# --- 3 Outdoor heat ---------------------------------------------------------------------------
def _unpack(b64, n):
    import base64
    a = np.frombuffer(base64.b64decode(b64), dtype="<i2").astype(float)
    a[a == -32768] = np.nan
    return (a / 10).reshape(n, n)


def check_outdoor():
    from pythermalcomfort.models import utci
    runs = sorted((config.OUT / "solweig").glob("*/result.json"), key=lambda p: p.stat().st_mtime)
    runs = [p for p in runs if "wind_by_hour" in json.loads(p.read_text())]
    if not runs:
        return {"status": "no SOLWEIG run with the wind field yet"}
    r = json.loads(runs[-1].read_text())
    met = pd.read_csv(runs[-1].parent / "met.txt", sep=r"\s+")
    n, out = r["rows"], []
    for h in r["utci_by_hour"]:
        u, tm, w = (_unpack(r[k][h], n) for k in ("utci_by_hour", "tmrt_by_hour", "wind_by_hour"))
        ok = np.isfinite(u) & np.isfinite(tm) & np.isfinite(w)
        row = met[met["it"] == int(h)].iloc[0]
        ref = np.asarray(utci(tdb=np.full(ok.sum(), row["Td"]), tr=tm[ok], v=np.clip(w[ok], 0.5, 17), rh=np.full(ok.sum(), row["RH"]),
                              limit_inputs=False, round_output=False).utci, float)
        d = u[ok] - ref
        out.append({"hour": int(h), "cells": int(ok.sum()), "air_c": float(row["Td"]), "mean_solweig_c": round(float(u[ok].mean()), 2),
                    "mean_pythermalcomfort_c": round(float(ref.mean()), 2), "mean_diff_c": round(float(d.mean()), 2),
                    "p95_abs_diff_c": round(float(np.percentile(np.abs(d), 95)), 2)})
    res = {"solweig_run": runs[-1].parent.name, "weather": r["weather"], "by_hour": out,
           "note": "UTCI from the same 2 m air, humidity, Tmrt and wind: a check of SOLWEIG-GPU's UTCI step, not of its radiation."}
    s = r["summary"]
    scr = sorted((config.OUT / "urban").glob("**/outdoor*.json")) if (config.OUT / "urban").exists() else []
    res["solweig_vs_screening"] = {"hottest_hour": s["hottest_hour"], "solweig_mean_utci_c": s["mean_utci_at_hottest_c"],
                                   "screening_mean_utci_c": 47.7 if not scr else None,
                                   "note": "OASIS screening model (oasis/zone_maps.py, 4 m) for Kannagi Nagar, airport week, 11:00 "
                                           "(HANDOFF 2026-11-20); SOLWEIG with the wind field (2026-11-24)."}
    return res


# --- 4 Room: EnergyPlus against ISO 13790 5R1C --------------------------------------------------
EXTRA_OUTPUTS = ("Zone Total Internal Convective Heating Rate", "Zone Total Internal Radiant Heating Rate",
                 "Enclosure Windows Total Transmitted Solar Radiation Rate")
RHO_CP = 1200.0             # J/m3.K, air
R_SI_WALL, R_SI_ROOF, R_SE = 0.13, 0.10, 0.04
H_RAD, D_THETA_ER = 4.5, 11.0   # ISO 13790 11.4.6: external radiative coefficient (5 x 0.9), sky temperature difference
GROUND_REFLECTANCE = 0.2
KAPPA_DEPTH_M = 0.10
F_W = 0.9                   # ISO 13790 11.4.2: g of the glass at normal incidence x 0.9 for angles (non-scattering glass)        # ISO 13790 12.3.1.1: heat capacity of the layers within 10 cm of the room


def r_layers(layers):
    return sum(B.MATERIALS[m][0] / B.MATERIALS[m][1] for m in layers)


def kappa(layers_inside_first):
    """Heat capacity per m2 (J/m2.K) of the layers within KAPPA_DEPTH_M of the room surface."""
    left, k = KAPPA_DEPTH_M, 0.0
    for m in layers_inside_first:
        t, _, rho, c = B.MATERIALS[m]
        use = min(t, left)
        k += use * rho * c
        left -= use
        if left <= 0:
            break
    return k


def run_energyplus_full(p, folder):
    """The OASIS room in EnergyPlus with three extra outputs, spin-up rows kept (the 5R1C needs them)."""
    folder.mkdir(parents=True, exist_ok=True)
    idf = B.build_idf(p, folder / "room.idf")
    with open(idf, "a") as fh:
        for v in EXTRA_OUTPUTS:
            fh.write(f"\nOutput:Variable,*,{v},Hourly;\n")
    subprocess.run([config.ENERGYPLUS, "-w", str(config.EPW), "-d", str(folder), "-r", str(idf)],
                   check=True, cwd=folder, capture_output=True)
    from oasis.simulate import check_errors
    check_errors(folder)
    df = pd.read_csv(folder / "eplusout.csv")
    df.columns = df.columns.str.strip()
    return df


def col(df, text, agg="sum"):
    cs = [c for c in df.columns if text in c]
    if not cs:
        return np.zeros(len(df))
    return df[cs].sum(axis=1).to_numpy() if agg == "sum" else df[cs[0]].to_numpy()


def weather_rows(n):
    """The EPW hours EnergyPlus ran (spin-up start to the run end), in order."""
    lines = Path(config.EPW).read_text().splitlines()
    head = lines[0].split(",")
    lat, lon, tz = float(head[6]), float(head[7]), float(head[8])
    rows = [r.split(",") for r in lines[8:] if r.strip()]
    keep = [r for r in rows if config.SPINUP_START <= (int(r[1]), int(r[2])) <= config.RUN_END]
    keep = keep[:n]
    idx = pd.to_datetime([f"{r[0]}-{int(r[1]):02d}-{int(r[2]):02d} {int(r[3]) - 1:02d}:00" for r in keep])
    w = pd.DataFrame({"t": [float(r[6]) for r in keep], "ghi": [float(r[13]) for r in keep],
                      "dni": [float(r[14]) for r in keep], "dhi": [float(r[15]) for r in keep]}, index=idx)
    return w, lat, lon, tz


def incident(w, lat, lon, tz, facing_deg, tilt_deg):
    """Sunlight on a surface (W/m2): beam + isotropic sky + ground reflection."""
    alt, az, cos_z, _, _ = sun_position(w.index, lat, lon, tz)
    a, s, b = np.radians(alt), np.radians(az), np.radians(tilt_deg)
    cos_i = np.cos(a) * np.sin(b) * np.cos(s - np.radians(facing_deg)) + np.sin(a) * np.cos(b)
    up = cos_z > 0
    beam = np.where(up, w["dni"].to_numpy() * np.clip(cos_i, 0, None), 0.0)
    sky = w["dhi"].to_numpy() * (1 + np.cos(b)) / 2
    ground = w["ghi"].to_numpy() * GROUND_REFLECTANCE * (1 - np.cos(b)) / 2
    return beam, sky + ground, alt, az


def overhang_sunlit(alt, az, facing_deg, depth, win_h):
    """Share of the window in the sun under an overhang at its head (profile angle)."""
    if depth <= 0:
        return np.ones_like(alt)
    rel = np.radians(az - facing_deg)
    tan_prof = np.tan(np.radians(np.clip(alt, 0, 89.9))) / np.maximum(np.cos(rel), 1e-3)
    return np.clip(1 - depth * tan_prof / win_h, 0, 1)


def rc5(p, df, w, lat, lon, tz):
    """ISO 13790 Annex C 5R1C, hourly, Crank-Nicolson. Returns air and surface-node temperatures (C)."""
    L, W, H = p["length_m"], p["width_m"], p["height_m"]
    Af, V = L * W, L * W * H
    top = p.get("floor", "top") == "top"
    sizes = B.window_sizes(p)
    Aw = {s: a * b for s, (a, b) in sizes.items()}
    wall_len = {"north": L, "south": L, "east": W, "west": W}
    face = {"south": 180, "east": 90, "north": 0, "west": 270}
    o = p.get("orientation_deg", 0)
    wall = B.WALLS[p["wall"]]
    u_wall = 1 / (R_SI_WALL + r_layers(wall) + R_SE)
    roof = B.ROOFS[p["roof"]]
    u_roof = 1 / (R_SI_ROOF + r_layers(roof) + R_SE)
    a_wall = {s: wall_len[s] * H - Aw.get(s, 0) for s in face}
    H_w = B.GLASS_U * sum(Aw.values())
    H_op = u_wall * sum(a_wall.values()) + (u_roof * Af if top else 0.0)
    # thermal mass: every surface the room touches (walls, roof or ceiling slab, floor slab, partitions)
    ceiling = roof if top else ["rcc", "plaster"]
    mass = [(sum(a_wall.values()), kappa(wall[::-1])), (Af, kappa(ceiling[::-1])),
            (Af, kappa(B.FLOOR[::-1])), (B.setting(p, "internal_mass_m2"), kappa(["plaster", "brick_115", "plaster"]))]
    Cm = sum(a * k for a, k in mass)
    Am = Cm ** 2 / sum(a * k * k for a, k in mass)
    # A_t: every surface facing the room (ISO 13790 7.2.2.2; 4.5 x A_f is only its default, too small with the
    # calibrated internal mass, which would make A_m > A_t)
    At = 2 * (L + W) * H + 2 * Af + B.setting(p, "internal_mass_m2")
    H_ms, H_is = 9.1 * Am, 3.45 * At
    H_em = 1 / (1 / H_op - 1 / H_ms)

    # solar gains (W): windows (SHGC, overhang on the beam) + opaque surfaces (ISO 13790 11.3)
    phi_sol = np.zeros(len(w))
    win_gain = np.zeros(len(w))
    for s, f0 in face.items():
        fd = (f0 + o) % 360
        beam, diff, alt, az = incident(w, lat, lon, tz, fd, 90)
        if s in Aw:
            lit = overhang_sunlit(alt, az, fd, p["shading_depth_m"], sizes[s][1])
            win_gain += F_W * B.GLASS_SHGC * Aw[s] * (beam * lit + diff)
        phi_sol += 0.7 * R_SE * u_wall * a_wall[s] * (beam + diff) - 0.5 * R_SE * u_wall * a_wall[s] * H_RAD * D_THETA_ER
    if top:
        beam, diff, *_ = incident(w, lat, lon, tz, 0, 0)
        alpha = p["roof_solar_absorptance"]
        phi_sol += alpha * R_SE * u_roof * Af * (beam + diff) - 1.0 * R_SE * u_roof * Af * H_RAD * D_THETA_ER
    phi_sol += win_gain
    phi_int = col(df, "Zone Total Internal Convective Heating Rate") + col(df, "Zone Total Internal Radiant Heating Rate")
    ach = sum(col(df, k) for k in ("AFN Zone Ventilation Air Change Rate", "AFN Zone Infiltration Air Change Rate",
                                    "Zone Ventilation Current Density Air Change Rate", "Zone Infiltration Current Density Air Change Rate"))
    te = col(df, "Site Outdoor Air Drybulb Temperature", agg="first")

    tm_prev = te[:24].mean()
    t_air, t_s = np.zeros(len(te)), np.zeros(len(te))
    for i in range(len(te)):
        H_ve = max(RHO_CP * V * ach[i] / 3600, 1e-3)
        ia, base = 0.5 * phi_int[i], 0.5 * phi_int[i] + phi_sol[i]
        m = Am / At * base
        st = (1 - Am / At - H_w / (9.1 * At)) * base
        H1 = 1 / (1 / H_ve + 1 / H_is)
        H2 = H1 + H_w
        H3 = 1 / (1 / H2 + 1 / H_ms)
        mtot = m + H_em * te[i] + H3 * (st + H_w * te[i] + H1 * (ia / H_ve + te[i])) / H2
        c = Cm / 3600
        tm_new = (tm_prev * (c - 0.5 * (H3 + H_em)) + mtot) / (c + 0.5 * (H3 + H_em))
        tm = (tm_new + tm_prev) / 2
        ts = (H_ms * tm + st + H_w * te[i] + H1 * (te[i] + ia / H_ve)) / (H_ms + H_w + H1)
        t_air[i] = (H_is * ts + H_ve * te[i] + ia) / (H_is + H_ve)
        t_s[i] = ts
        tm_prev = tm_new
    params = {"floor_area_m2": Af, "U_wall": round(u_wall, 2), "U_roof": round(u_roof, 2) if top else None,
              "H_tr_w_W_K": round(H_w, 1), "H_tr_op_W_K": round(H_op, 1), "C_m_MJ_K": round(Cm / 1e6, 2), "A_m_m2": round(Am, 1),
              "window_gain_over_energyplus_transmitted": round(float(win_gain.sum() / max(col(df, "Enclosure Windows Total Transmitted Solar Radiation Rate").sum(), 1)), 2)}
    return t_air, t_s, params


def check_room():
    cases = {"baseline": dict(BASELINE)} | {k: {**BASELINE, **v, "name": k} for k, v in INTERVENTIONS.items()}
    work = OUT / "runs"
    res, n_scored = {}, 168
    for name, p in cases.items():
        df = run_energyplus_full(p, work / name)
        w, lat, lon, tz = weather_rows(len(df))
        ta, ts, params = rc5(p, df, w, lat, lon, tz)
        k = slice(len(df) - n_scored, len(df))                       # the scored week
        ep_t = col(df, "Zone Mean Air Temperature", "first")[k]
        ep_mrt = col(df, "Zone Mean Radiant Temperature", "first")[k]
        ep_rh = col(df, "Zone Air Relative Humidity", "first")[k]
        rc_t, rc_s = ta[k], ts[k]
        rc_rh = np.clip(ep_rh * metrics.saturation_pa(ep_t) / metrics.saturation_pa(rc_t), 0, 100)   # same water in the air
        hour = np.arange(n_scored) % 24
        cut = np.isin(hour, list(range(config.CUT_START_HOUR, config.CUT_END_HOUR)))
        d = rc_t - ep_t
        res[name] = {"energyplus": {"mean_c": round(float(ep_t.mean()), 2), "max_c": round(float(ep_t.max()), 2),
                                    "min_c": round(float(ep_t.min()), 2), "safe_hours": metrics.safe_count(ep_t, ep_mrt, ep_rh, cut)},
                     "iso_5r1c": {"mean_c": round(float(rc_t.mean()), 2), "max_c": round(float(rc_t.max()), 2),
                                  "min_c": round(float(rc_t.min()), 2), "safe_hours": metrics.safe_count(rc_t, rc_s, rc_rh, cut)},
                     "rmse_c": round(float(np.sqrt(np.mean(d ** 2))), 2), "mean_diff_c": round(float(d.mean()), 2),
                     "daily_swing_c": {"energyplus": round(float(np.mean([np.ptp(ep_t[i:i + 24]) for i in range(0, 168, 24)])), 2),
                                       "iso_5r1c": round(float(np.mean([np.ptp(rc_t[i:i + 24]) for i in range(0, 168, 24)])), 2)},
                     "params": params,
                     "hourly": {"energyplus": np.round(ep_t, 2).tolist(), "iso_5r1c": np.round(rc_t, 2).tolist(),
                                "outdoor": np.round(col(df, "Site Outdoor Air Drybulb Temperature", "first")[k], 2).tolist()}}
    shutil.rmtree(work, ignore_errors=True)
    base = res["baseline"]
    ranking = {}
    for m in ("energyplus", "iso_5r1c"):
        ranking[m] = {k: {"mean_c": round(res[k][m]["mean_c"] - base[m]["mean_c"], 2),
                          "max_c": round(res[k][m]["max_c"] - base[m]["max_c"], 2),
                          "safe_hours": res[k][m]["safe_hours"] - base[m]["safe_hours"]} for k in INTERVENTIONS}
    order = lambda m: sorted(INTERVENTIONS, key=lambda k: ranking[m][k]["mean_c"])
    return {"cases": res, "change_vs_baseline": ranking,
            "order_by_mean_cooling": {m: order(m) for m in ranking}, "same_order": order("energyplus") == order("iso_5r1c"),
            "inputs_shared": "weather, geometry, constructions, internal gains (EnergyPlus output), air change rate (EnergyPlus AFN output)",
            "inputs_own": "solar on each surface (isotropic sky, from the weather file), heat transfer and storage (ISO 13790 Annex C)"}


def check_bestest():
    """5  ASHRAE Standard 140 free-float cases 600FF / 900FF / 650FF / 950FF (oasis/bestest.py) against the six programs of
    Standard 140-2020 Annex B8 (Table B8-5), with OASIS's own settings and with the standard's."""
    from oasis import bestest
    rows = bestest.check()
    by = lambda mode: [r for r in rows if r["settings"] == mode]
    return {"rows": rows, "inside_spec": sum(r["inside"] for r in by("spec")), "inside_oasis": sum(r["inside"] for r in by("oasis")),
            "n": len(by("spec")),
            "reference": "ASHRAE Standard 140-2020 Informative Annex B8, Table B8-5 (BSIMAC, CSE, DeST, EnergyPlus, ESP-r, TRNSYS); "
                         "RESULTS5-2A.xlsx and 725650TYCST.epw from NREL BESTEST-GSR",
            "note": "spec: terrain Country, FullInteriorAndExterior (the standard's). oasis: terrain City, FullExterior (the flats'). "
                    "City terrain lowers the wind at the walls: about +1 C on the annual mean, +2 C on the peak; the solar "
                    "setting changes less than 0.1 C. City is kept for Chennai's flats (urban site; the calibration used it)."}


def check_daylight():
    """6  Radiance (OASIS's daylight pipeline) against exact answers (oasis/crosscheck_daylight.py)."""
    from oasis import crosscheck_daylight, daylight_rad
    if not daylight_rad.available():
        return {"status": f"Radiance is not installed at {daylight_rad.RADIANCE}"}
    return crosscheck_daylight.check()


def check_body():
    """7  JOS-3 against ISO 7933:2023 Predicted Heat Strain (oasis/crosscheck_body.py)."""
    from oasis import crosscheck_body
    return crosscheck_body.check()


def run_all():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"made": pd.Timestamp.now().isoformat(timespec="minutes"),
           "climate": check_climate(), "heat_index": check_heat_index(), "outdoor": check_outdoor(), "room": check_room(),
           "bestest": check_bestest(), "daylight": check_daylight(), "body": check_body()}
    (OUT / "crosscheck.json").write_text(json.dumps(res, indent=1))
    return res
