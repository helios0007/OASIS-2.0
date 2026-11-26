"""Outdoor heat across a drawn zone, cell by cell and hour by hour (OASIS 1.0's heat map, rebuilt).

For every 4 m cell of open ground in the zone and every hour of the average day of the scored
heatwave week:
    shade        sun blocked by buildings (satellite heights) or tree crowns (1 m canopy map),
                 the same horizon test as urban_env.sky_grids, at the sun's position that hour
    sky view     urban_env's sky view factor (buildings and trees)
    radiant      mean radiant temperature (MRT) of a standing person, simplified:
                   long-wave: half from above (sky by Swinbank 1963 where the cell sees sky,
                   walls elsewhere), half from the ground;
                   ground temperature in sun = air + the Landsat surface excess of this zone at
                   its pass time, scaled by the sunlight of the hour; in shade air + GROUND_SHADE_C;
                   short-wave: the SolarCal equations (ASHRAE 55 Appendix C) with the hour's direct
                   sunlight if the cell is sunlit, diffuse sunlight times the sky view, and light
                   reflected from the ground
    wind         the weather file's 10 m wind times PEDESTRIAN_WIND (chosen)
    UTCI         Broede et al. 2012 (pythermalcomfort), with the air temperature and humidity
                 of the weather case the user picked (airport, site air, 2030, 2050...)
This is a screening map, not a validated microclimate model (ENVI-met, SOLWEIG): it puts the
measured and computed pieces together the simple way, and every chosen number is named here.
"""
import math

import numpy as np
from pythermalcomfort.models import solar_gain, utci

import config
from oasis import urban_env, urban_heights
from oasis.climate import UTCI_BANDS, sun_position

CELL_M = urban_heights.CELL_M
SIGMA = 5.67e-8
EMISSIVITY = 0.95
PEDESTRIAN_WIND = 0.5       # pedestrian wind / 10 m station wind in a street (chosen; 0.3-0.7 in the literature)
GROUND_SHADE_C = 2.0        # shaded ground above the air, daytime (chosen)
GROUND_NIGHT_C = 1.0        # ground above the air at night (chosen)
GROUND_SUN_DEFAULT_C = 15.0 # sunlit ground above the air at full sun if Landsat is not available (chosen)
WALL_DAY_C = 3.0            # walls above the air by day, and at night (chosen)
WALL_NIGHT_C = 1.0
GROUND_REFLECTANCE = 0.2    # asphalt and concrete
BODY_ABSORPTANCE = 0.7      # SolarCal default
F_EFF, H_R = 0.725, 6.012   # standing person: effective radiating area, radiative heat transfer coefficient
MAP_HOURS = (9, 12, 15, 18, 21)


def week_profile(epw, start=config.RUN_START, end=config.RUN_END):
    """Mean of each hour of the day over the scored week: air temp, RH, sunlight, wind."""
    rows = [r.split(",") for r in epw.read_text().splitlines()[8:] if r.strip()]
    keep = [r for r in rows if start <= (int(r[1]), int(r[2])) <= end]
    out = {k: np.zeros(24) for k in ("t", "rh", "ghi", "dni", "dhi", "wind")}
    n = np.zeros(24)
    for r in keep:
        h = int(r[3]) - 1
        vals = (float(r[6]), float(r[8]), float(r[13]), float(r[14]), float(r[15]), float(r[21]))
        for k, v in zip(out, vals):
            out[k][h] += v if v < 9999 else 0
        n[h] += 1
    return {k: v / np.maximum(n, 1) for k, v in out.items()}


def projected_area(alt):
    """SolarCal's projected area factor (A_p/A_D * f_bes) for a standing person, sun from the side."""
    g = solar_gain(sol_altitude=max(alt, 1.0), sharp=90, sol_radiation_dir=1000.0, sol_transmittance=1,
                   f_svv=0, f_bes=1, asw=0.95, posture="standing", floor_reflectance=0)
    return float(np.asarray(g.erf).ravel()[0]) / 1000.0


def ground_excess(lat, lon, radius_m, zone, prof):
    """(sunlit ground minus air at full sun in C, basis): from the zone's Landsat surface temperature."""
    try:
        s = urban_env.surface_temp(lat, lon, radius_m, zone)
        h = int(s["local_time"][:2])
        excess = s["mean_c"] - prof["t"][h]
        scale = prof["ghi"].max() / max(prof["ghi"][h], 50)
        return float(np.clip(excess * scale, 5, 25)), f"Landsat {s['date']} {s['local_time']}: surfaces {excess:+.1f} °C above the week's air at that hour"
    except Exception:
        return GROUND_SUN_DEFAULT_C, "Landsat not available: chosen value"


def maps(lat, lon, radius_m, zone, epw, label):
    """Hourly UTCI, shade and radiant maps for the zone. Grids are lists (rows north to south),
    None outside the zone or on buildings."""
    share, height = urban_heights.height_grid(lat, lon, radius_m)
    h = urban_heights.solid(share, height)
    ground = h == 0
    inside = urban_heights.grid_area(h.shape[0], CELL_M, radius_m, zone) & ground
    if not inside.any():
        raise ValueError("No open ground inside this area.")
    cover = np.zeros_like(h)
    tall = np.zeros_like(h)
    try:
        trees = urban_env.canopy(lat, lon, radius_m, zone)
        cover = np.array(trees["share_pct"], np.float32) / 100 * ground
        tall = np.where(cover >= 0.5, np.array(trees["height_m"], np.float32), 0.0)
    except Exception:
        trees = None
    obst = np.maximum(h, tall)
    svf, _, _ = urban_env.sky_grids(obst, lat, cover)
    prof = week_profile(epw)
    g_sun, g_basis = ground_excess(lat, lon, radius_m, zone, prof)

    import pandas as pd
    idx = pd.DatetimeIndex([pd.Timestamp(2024, 5, 4, hh) for hh in range(24)])
    alt, az, *_ = sun_position(idx, lat, lon, 5.5)

    cells = inside
    sv = svf[cells]
    under = cover[cells] >= 0.5
    hourly = {"utci": [], "sunlit": [], "mrt": []}
    for hh in range(24):
        ta, rh = prof["t"][hh], prof["rh"][hh]
        up = alt[hh] > 2 and prof["ghi"][hh] > 20
        if up:
            lit = (urban_env.horizon_tan(obst, az[hh]) < math.tan(math.radians(alt[hh])))[cells] & ~under
        else:
            lit = np.zeros(cells.sum(), bool)
        sun_frac = prof["ghi"][hh] / max(prof["ghi"].max(), 1)
        tg = np.where(lit, ta + g_sun * sun_frac, ta + (GROUND_SHADE_C if up else GROUND_NIGHT_C))
        tw = ta + (WALL_DAY_C if up else WALL_NIGHT_C)
        tsky = 0.0552 * (ta + 273.15) ** 1.5                       # Swinbank (1963), K
        l_down = sv * SIGMA * tsky ** 4 + (1 - sv) * EMISSIVITY * SIGMA * (tw + 273.15) ** 4
        l_up = EMISSIVITY * SIGMA * (tg + 273.15) ** 4
        mrt = ((l_down + l_up) / (2 * EMISSIVITY * SIGMA)) ** 0.25 - 273.15
        if up:
            fp = projected_area(alt[hh])
            ground_light = np.where(lit, prof["ghi"][hh], prof["dhi"][hh] * sv)
            erf = (0.5 * F_EFF * sv * (prof["dhi"][hh] + ground_light * GROUND_REFLECTANCE)
                   + fp * prof["dni"][hh] * lit) * (BODY_ABSORPTANCE / EMISSIVITY)
            mrt = mrt + erf / (F_EFF * H_R)
        v = np.full(mrt.shape, max(0.5, prof["wind"][hh] * PEDESTRIAN_WIND))
        u = np.asarray(utci(tdb=np.full(mrt.shape, ta), tr=mrt, v=v, rh=np.full(mrt.shape, rh), limit_inputs=False).utci, float)
        hourly["utci"].append(u)
        hourly["sunlit"].append(lit)
        hourly["mrt"].append(mrt)

    def grid(values, digits=1):
        out = np.full(h.shape, np.nan)
        out[cells] = values
        return [[None if np.isnan(x) else round(float(x), digits) for x in row] for row in out]

    u = np.array(hourly["utci"])                     # 24 x cells
    edges = [lo for lo, _ in UTCI_BANDS[1:]]
    keys = [k for _, k in UTCI_BANDS]
    very = (u >= 38).sum(axis=0)                     # hours a day in very strong or extreme heat stress
    day = np.array([alt[hh] > 2 and prof["ghi"][hh] > 20 for hh in range(24)])
    lit_hours = np.array(hourly["sunlit"]).sum(axis=0)

    def band_share(row):
        b = np.array(keys, dtype=object)[np.searchsorted(edges, row, side="right")]
        return {k: round(float((b == k).mean()), 3) for k in keys}

    hot = int(np.argmax(u.mean(axis=1)))
    return {
        "weather": label, "cell_m": CELL_M, "half_m": radius_m + urban_heights.MARGIN_M,
        "map_hours": list(MAP_HOURS), "hottest_hour": hot,
        "utci_by_hour": {str(hh): grid(u[hh]) for hh in MAP_HOURS + (hot,)},
        "shade_by_hour": {str(hh): grid(~hourly["sunlit"][hh] * 1.0, 0) for hh in MAP_HOURS if day[hh]},
        "utci_max": grid(u.max(axis=0)), "very_strong_hours": grid(very, 0), "sun_hours": grid(lit_hours, 0),
        "summary": {
            "cells": int(cells.sum()), "area_m2": int(cells.sum() * CELL_M ** 2),
            "mean_utci_by_hour": [round(float(x), 1) for x in u.mean(axis=1)],
            "hottest_hour": hot, "mean_utci_at_hottest_c": round(float(u[hot].mean()), 1),
            "sunlit_mean_at_hottest_c": round(float(u[hot][hourly["sunlit"][hot]].mean()), 1) if hourly["sunlit"][hot].any() else None,
            "shaded_mean_at_hottest_c": round(float(u[hot][~hourly["sunlit"][hot]].mean()), 1) if (~hourly["sunlit"][hot]).any() else None,
            "bands_at_hottest": band_share(u[hot]),
            "very_strong_hours_mean": round(float(very.mean()), 1),
            "share_shaded_at_hottest": round(float((~hourly["sunlit"][hot]).mean()), 3),
            "tree_cover": round(float(cover[cells].mean()), 3), "mean_sky_view": round(float(sv.mean()), 2),
            "ground_sun_excess_c": round(g_sun, 1), "ground_basis": g_basis,
            "air_c_at_hottest": round(float(prof["t"][hot]), 1), "rh_at_hottest": round(float(prof["rh"][hot]), 0),
            "trees_read": trees is not None,
        },
        "assumptions": {"pedestrian_wind": PEDESTRIAN_WIND, "ground_shade_c": GROUND_SHADE_C, "wall_day_c": WALL_DAY_C,
                        "ground_reflectance": GROUND_REFLECTANCE, "body_absorptance": BODY_ABSORPTANCE,
                        "method": "Screening map: horizon shading + SolarCal + Swinbank sky + UTCI (Bröde 2012)"},
    }
