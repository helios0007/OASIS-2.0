"""The colony's distribution transformer: how hot it runs under the flats' load, and when it fails.

Part 2 of the OASIS pipeline: AC -> grid demand -> power cut. The research report ("Chennai grid
demand and social data") finds Chennai's heatwave cuts are local transformer and cable failures
under the night AC load (Perumbakkam among the localities, engineers on watch 18:00-24:00), not
a shortage of generation. So the cut is modelled from the local load, not from the state grid.

Thermal model: IEC 60076-7 (loading guide for oil-immersed power transformers), exponential
(difference-equation) solution for an ONAN distribution transformer, hour by hour:
    top-oil rise     d_oil -> D_OIL_RATED * ((1 + R K^2) / (1 + R))^X   with time constant TAU_OIL
    hot-spot rise    H_GR * K^Y   (winding time constant 4 min: reached within the hour)
    hot spot         ambient (the street air, so the AC heat loop warms it too) + both rises
K = load / rating. Values: IEC 60076-7 Table for distribution transformers ONAN (to check against
the standard): x = 0.8, y = 1.6, R = 5, top-oil rise 55 K and hot-spot gradient 23 K at rated load
(98 C hot spot at 20 C ambient), oil time constant 180 min.

Failure rule (chosen, stated): the transformer is lost when its hot spot passes the IEC long-time
emergency limit of 140 C (bubbling and insulation damage risk; in practice the LV fuse or cable
goes first). The flats are then without power for REPAIR_H hours (assumed; the report's night
outages last hours and the watch window is 18:00-24:00), after which the load returns, with the
inverters' recharge on top. Hours above 120 C (the IEC normal cyclic limit) are reported as at risk.

Rating (assumed, the one number no public source gives: TNPDCL feeder data needed): the transformer
is sized so that the colony as it is (AC in 4 % of flats) at the peak of a typical May week loads it
to DESIGN_LOADING of its rating. The result is shown for 0.5 / 0.7 / 0.9 (summary.json).
"""
import numpy as np

X_OIL, Y_WINDING, R_LOSS = 0.8, 1.6, 5.0
D_OIL_RATED_K, H_GR_K = 55.0, 23.0
TAU_OIL_MIN = 180.0
POWER_FACTOR = 0.9                 # assumed, domestic fans + compressors
LIMIT_FAIL_C = 140.0               # IEC 60076-7 long-time emergency hot spot
LIMIT_RISK_C = 120.0               # IEC 60076-7 normal cyclic hot spot
REPAIR_H = 3                       # assumed: hours without power after a failure
DESIGN_LOADING = 0.7               # assumed: today's typical-May peak / rating
DESIGN_LOADINGS = (0.5, 0.7, 0.9)  # tested


def rating_kva_per_flat(design_peak_kw_per_flat, design_loading=DESIGN_LOADING):
    """kVA of transformer per flat it serves, from the sizing rule above."""
    return design_peak_kw_per_flat / POWER_FACTOR / design_loading


def hot_spot(load_kw, ambient_c, kva, d_oil0=None):
    """Hot-spot temperature (C) hour by hour for a load (kW) in an ambient (C) on a rating (kVA)."""
    k = np.asarray(load_kw, float) / POWER_FACTOR / kva
    amb = np.asarray(ambient_c, float)
    ultimate = D_OIL_RATED_K * ((1 + R_LOSS * k ** 2) / (1 + R_LOSS)) ** X_OIL
    f = 1 - np.exp(-60.0 / TAU_OIL_MIN)
    d_oil = np.empty_like(k)
    d = ultimate[:24].mean() if d_oil0 is None else d_oil0          # start near the first day's level
    for i, u in enumerate(ultimate):
        d += (u - d) * f
        d_oil[i] = d
    return amb + d_oil + H_GR_K * k ** Y_WINDING, k


def outages(load_fn, ambient_c, kva):
    """Walk the hours: when the hot spot passes LIMIT_FAIL_C the power goes for REPAIR_H hours.
    load_fn(cut) -> hourly load (kW) given the boolean cut mask so far (the load falls in a cut
    and the inverters recharge after it). Returns (cut mask, hot spot, loading K) of the final pass."""
    n = len(ambient_c)
    cut = np.zeros(n, bool)
    i = 0
    while i < n:
        theta, k = hot_spot(load_fn(cut), ambient_c, kva)
        over = np.nonzero((theta >= LIMIT_FAIL_C) & ~cut)[0]
        over = over[over >= i]
        if not len(over):
            break
        j = over[0]
        cut[j:j + REPAIR_H] = True
        i = j + REPAIR_H
    theta, k = hot_spot(load_fn(cut), ambient_c, kva)
    return cut, theta, k
