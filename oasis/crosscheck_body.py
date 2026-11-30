"""Cross-check of the body model: JOS-3 (as OASIS runs it, oasis/agents.py) against ISO 7933:2023
Predicted Heat Strain (PHS, pythermalcomfort.models.phs), with the same person, room and hours.

PHS is the ISO standard for predicting rectal temperature and sweat loss in the heat: a two-node
model (core, skin) fitted to laboratory exposures, against JOS-3's 17-segment, 83-node body. They
should agree on whether a person's core crosses 38 C (ISO 7933's limit, agents.CORE_LIMIT_C), and
roughly on how high it goes. Two tests:

  steady    a fixed room held for 4 h: air 30-42 C, humidity 50 / 75 %, radiant = air + 2 C,
            fan on (0.8 m/s) or off (0.1 m/s), a seated adult (the father of the default household)
  week      the recorded heatwave week in the top-floor flat (outputs/heatwave/hourly.csv:
            scripts/simulate/run_heatwave.py), the same adult at home all week, seated, fan on except in the power cut

Both get the same metabolic rate: JOS-3's own heat production (W) / (58.15 W/m2 x its body area)
is passed to PHS hour by hour. PHS is chained hour by hour, each hour starting from the previous
hour's core, rectal and skin temperatures and sweat rate (its own inputs t_re, t_cr, t_sk, t_cr_eq,
t_sk_t_cr_wg, sweat_rate_watt; without the sweat rate each hour restarts dry and the core drifts up).
PHS's applicability limits are switched off (night hours have radiant below air temperature).
"""
import numpy as np
import pandas as pd
from pythermalcomfort.models import JOS3, phs

import config
from oasis import agents

PERSON = next(a for a in agents.DEFAULT_AGENTS if a["role"] == "worker")
SIT = agents.SIT
STEP_S = agents.STEP_S


def new_body(p=PERSON):
    b = JOS3(height=p["height_cm"] / 100, weight=p["weight_kg"], age=p["age"], sex=p["sex"])
    b.clo, b.posture, b.par = p["clothing_clo"], "sitting", SIT
    return b


def jos3_hour(body, tdb, tr, rh, v):
    """One hour of JOS-3; returns (pelvis core C, sweat g in the hour, metabolic rate in met)."""
    body.tdb, body.tr, body.rh, body.v = tdb, tr, rh, v
    body.simulate(times=3600 // STEP_S, dtime=STEP_S, output=True)
    r = body.dict_results()
    body._history = []
    met = float(r["q_thermogenesis_total"][-1]) / (58.15 * float(np.sum(body.bsa)))
    return float(r["t_core_pelvis"][-1]), 3600.0 * float(r["weight_loss_by_evap_and_res"][-1]), met


def phs_hour(state, tdb, tr, rh, v, met, p=PERSON):
    """One hour of ISO 7933 PHS from the previous state; returns (rectal C, sweat g, new state)."""
    r = phs(tdb=tdb, tr=tr, v=v, rh=rh, met=met, clo=p["clothing_clo"], posture="sitting", duration=60,
            weight=p["weight_kg"], height=p["height_cm"] / 100, limit_inputs=False, round_output=False, **state)
    new = {"t_re": float(r.t_re), "t_cr": float(r.t_cr), "t_sk": float(r.t_sk), "t_cr_eq": float(r.t_cr_eq),
           "t_sk_t_cr_wg": float(r.t_sk_t_cr_wg), "sweat_rate_watt": float(r.sweat_rate_watt)}
    return float(r.t_re), float(r.sweat_loss_g), new


def steady():
    rows = []
    for v, fan in ((agents.V_UNDER_FAN, "fan on"), (agents.V_STILL, "fan off")):
        for rh in (50, 75):
            for t in (30, 33, 36, 39, 42):
                body, state = new_body(), {}
                for _ in range(4):
                    jc, js, met = jos3_hour(body, t, t + 2, rh, v)
                    pr, ps, state = phs_hour(state, t, t + 2, rh, v, met)
                rows.append({"air_c": t, "rh_pct": rh, "fan": fan, "jos3_core_c": round(jc, 2), "phs_rectal_c": round(pr, 2),
                             "diff_c": round(jc - pr, 2), "same_verdict": (jc >= agents.CORE_LIMIT_C) == (pr >= agents.CORE_LIMIT_C)})
    return rows


def week():
    d = pd.read_csv(config.OUT / "heatwave" / "hourly.csv")
    d = d[d.weather.str.startswith("recorded") & (d.design == "top floor")].reset_index(drop=True)
    body, state, jc, pr, js, ps = new_body(), {}, [], [], [], []
    for r in d.itertuples(index=False):
        v = agents.V_STILL if r.cut else agents.V_IN_ROOM
        c, s, met = jos3_hour(body, r.t_in, r.t_mrt, r.rh_in, v)
        p, sp, state = phs_hour(state, r.t_in, r.t_mrt, r.rh_in, v, met)
        jc.append(c); js.append(s); pr.append(p); ps.append(sp)
    jc, pr = np.array(jc), np.array(pr)
    lim = agents.CORE_LIMIT_C
    return {"hours": len(d), "rmse_c": round(float(np.sqrt(np.mean((jc - pr) ** 2))), 2),
            "mean_diff_c": round(float(np.mean(jc - pr)), 2),
            "max_jos3_c": round(float(jc.max()), 2), "max_phs_c": round(float(pr.max()), 2),
            "hours_over_38_jos3": int((jc >= lim).sum()), "hours_over_38_phs": int((pr >= lim).sum()),
            "same_verdict_share": round(float(np.mean((jc >= lim) == (pr >= lim))), 3),
            "sweat_l_jos3": round(sum(js) / 1000, 1), "sweat_l_phs": round(sum(ps) / 1000, 1),
            "hourly": {"jos3": [round(x, 2) for x in jc], "phs": [round(x, 2) for x in pr], "t_in": d.t_in.round(1).tolist(),
                       "cut": d.cut.astype(bool).tolist()}}


def check():
    st = steady()
    return {"person": {k: PERSON[k] for k in ("name", "age", "sex", "height_cm", "weight_kg", "clothing_clo")},
            "reference": "ISO 7933:2023 Predicted Heat Strain, pythermalcomfort.models.phs (rectal temperature)",
            "steady": st, "steady_max_abs_diff_c": max(abs(r["diff_c"]) for r in st),
            "steady_same_verdict": sum(r["same_verdict"] for r in st), "steady_n": len(st),
            "week": week()}


if __name__ == "__main__":
    import json
    r = check()
    for x in r["steady"]:
        print(x)
    print(json.dumps({k: v for k, v in r["week"].items() if k != "hourly"}))
