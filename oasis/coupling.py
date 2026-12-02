"""SOLWEIG -> EnergyPlus: what the street around the flat passes to the flat's simulation.

SOLWEIG (oasis/solweig.py) works out the street's radiation on a 2 m grid. The flat's EnergyPlus run
otherwise sees an open, flat world: half of each wall's view is sky, half is ground at the outdoor
air temperature reflecting 20 % of the sun. This module replaces that, wall direction by wall
direction, with what is actually in front of the flat:

  view      rays from points 0.5 m in front of the flat's building, at the flat's own height, over
            the half of the sky and ground a wall sees (cosine-weighted, 10 degree steps), traced
            through SOLWEIG's building heights (Building_DSM, 2 m). Each ray ends on the sky, on
            the ground or on a building -> sky, ground and building view factors.
  ground    the ground cells those rays hit: surface temperature from SOLWEIG's up-going long-wave,
            Tg = (Lup / (e sigma))^0.25 (e = 0.95, SOLWEIG's ground emissivity; SOLWEIG's Lup is the
            ground's own emission e sigma (Ta + Tg_excess x sunlit)^4, with no reflected sky term),
            and reflectance = reflected sun (Kup) / sun on open ground (the met file's global),
            so shaded ground reflects less. Hour by hour on SOLWEIG's average day, passed on as
            the ground's excess over the air temperature, added to every hour of the run's
            own weather file (so the day-to-day weather stays the run's).
  buildings the neighbours' walls: at the outdoor air temperature (SOLWEIG writes no wall
            temperature; stated as an assumption).

EnergyPlus objects, per outside wall and every window or door in it (build_layout.add_street_coupling):
SurfaceProperty:LocalEnvironment -> SurfaceProperty:SurroundingSurfaces (sky view factor, the
neighbours' view factor and temperature) and SurfaceProperty:GroundSurfaces (ground view factor,
temperature and reflectance schedules).

Every value carries its source, how it was sampled, where it goes in EnergyPlus and a range check
(manifest()); a value that fails its check is not passed on and EnergyPlus keeps its own default.
Not passed yet: the street wind (step 2: needs the AirflowNetwork on per-facade pressure inputs).
"""
import json
import math
from pathlib import Path

import numpy as np

from oasis import solweig

EPS_GROUND = 0.95          # ground long-wave emissivity (SOLWEIG's default)
SIGMA = 5.670374e-8
SECTORS = list(range(0, 360, 45))       # wall directions worked out (world azimuth, degrees from north)
D_ANGLE = 10                            # ray step, degrees
RAY_M = 200.0                           # how far a ray is followed
STEP_M = 1.0
MAX_ORIGINS = 40
MATCH_M = 60.0                          # a SOLWEIG run counts for the site within this distance
CHECKS = {"tg_c": (10.0, 80.0), "tg_minus_air_c": (-10.0, 35.0), "reflectance": (0.0, 0.6), "vf_sum": (0.98, 1.02)}
VERSION = 1


# --- Finding the run ---------------------------------------------------------------------
def find_run(lat, lon, weather=None):
    """The newest SOLWEIG run at this site with the coupling outputs: (folder, result) or (None, why)."""
    best = None
    for f in sorted(solweig.OUT.glob("*/result.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            r = json.loads(f.read_text())
        except ValueError:
            continue
        q = r.get("request") or {}
        if q.get("version", 0) < 3 or "lat" not in q:
            continue
        d = math.hypot((q["lat"] - lat) * 111_320, (q["lon"] - lon) * 111_320 * math.cos(math.radians(lat)))
        if d > MATCH_M:
            continue
        score = (q.get("weather") == weather, -d)
        if best is None or score > best[0]:
            best = (score, f.parent, r)
    if best is None:
        return None, "no SOLWEIG run with ground radiation at this site (Map -> Outdoor heat -> SOLWEIG, 2 m)"
    return best[1], best[2]


def _tif(folder, prefix):
    import rasterio
    hits = [f for f in folder.glob("output_folder/**/*.tif") if f.name.lower().startswith(prefix.lower() + "_")]
    if not hits:
        return None
    with rasterio.open(hits[0]) as src:
        return src.read().astype(np.float32)


def _met(folder):
    rows = [r.split() for r in (folder / "met.txt").read_text().splitlines()[1:] if r.strip()]
    return np.array([float(r[11]) for r in rows]), np.array([float(r[14]) for r in rows])   # air (C), global sun (W/m2)


# --- Geometry ------------------------------------------------------------------------------
def _target(building, site_xy, cell):
    """Cells of the building the flat is in: the one at (or nearest to) the site point."""
    from scipy import ndimage
    n = building.shape[0]
    c = (n - 1) / 2
    r0, c0 = int(round(c - site_xy[1] / cell)), int(round(c + site_xy[0] / cell))
    lab, _ = ndimage.label(building)
    if not (0 <= r0 < n and 0 <= c0 < n):
        return None
    if not building[r0, c0]:
        rr, cc = np.nonzero(building)
        if not len(rr):
            return None
        k = np.argmin((rr - r0) ** 2 + (cc - c0) ** 2)
        if math.hypot(rr[k] - r0, cc[k] - c0) * cell > 30:
            return None
        r0, c0 = rr[k], cc[k]
    return lab == lab[r0, c0]


def _origins(target, building, az, cell):
    """Points 0.5 m in front of the target building's faces that look towards az (x east, y north, m)."""
    n = target.shape[0]
    c = (n - 1) / 2
    nx, ny = math.sin(math.radians(az)), math.cos(math.radians(az))
    rr, cc = np.nonzero(target)
    fr = np.clip(np.round(rr - ny).astype(int), 0, n - 1)
    fc = np.clip(np.round(cc + nx).astype(int), 0, n - 1)
    face = ~building[fr, fc]
    rr, cc = rr[face], cc[face]
    if not len(rr):
        return np.zeros((0, 2))
    x, y = (cc - c) * cell, (c - rr) * cell
    pts = np.column_stack([x + nx * (cell / 2 + 0.5), y + ny * (cell / 2 + 0.5)])
    if len(pts) > MAX_ORIGINS:
        pts = pts[np.linspace(0, len(pts) - 1, MAX_ORIGINS).astype(int)]
    return pts


def _directions(az):
    """Ray directions over the half-space a wall facing az sees, with their view-factor weights."""
    a = np.arange(-90 + D_ANGLE / 2, 90, D_ANGLE)
    dphi, el = np.meshgrid(np.radians(a), np.radians(a), indexing="ij")
    w = np.cos(el) ** 2 * np.cos(dphi)
    phi = math.radians(az) + dphi
    d = np.stack([np.cos(el) * np.sin(phi), np.cos(el) * np.cos(phi), np.sin(el)], -1).reshape(-1, 3)
    return d, (w / w.sum()).ravel()


def view(dsm, target, az, z, cell):
    """Sky, ground and building view factors of a wall facing az at height z, and the ground
    cells it sees with their weights."""
    n = dsm.shape[0]
    c = (n - 1) / 2
    pts = _origins(target, dsm > 0, az, cell)
    if not len(pts):
        return None
    d, w = _directions(az)
    s = np.arange(0.5, RAY_M, STEP_M)
    X = pts[:, None, None, 0] + d[None, :, None, 0] * s[None, None, :]
    Y = pts[:, None, None, 1] + d[None, :, None, 1] * s[None, None, :]
    Z = z + d[None, :, None, 2] * s[None, None, :]
    col = np.round(X / cell + c).astype(int)
    row = np.round(c - Y / cell).astype(int)
    inside = (col >= 0) & (col < n) & (row >= 0) & (row < n)
    h = np.where(inside, dsm[np.clip(row, 0, n - 1), np.clip(col, 0, n - 1)], 0.0)
    hit_b = inside & (h > Z) & (Z >= 0)
    hit_g = Z < 0
    first = np.where(hit_b | hit_g, np.arange(len(s))[None, None, :], len(s)).min(-1)        # (origins, dirs)
    k = np.clip(first, 0, len(s) - 1)
    o_i, d_i = np.indices(first.shape)
    is_b = (first < len(s)) & hit_b[o_i, d_i, k]
    is_g = ((first < len(s)) & ~is_b) | ((first == len(s)) & (d[None, :, 2] < 0))
    wf = np.broadcast_to(w[None, :], first.shape) / len(pts)
    sky = float(wf[~is_b & ~is_g].sum())
    bld = float(wf[is_b].sum())
    gnd = float(wf[is_g].sum())
    # the ground cell each ground ray lands on (rays that leave the grid end on its edge)
    dz = d[d_i, 2]
    reach = np.where(dz < 0, z / np.maximum(-dz, 1e-6), RAY_M)
    gx = pts[o_i, 0] + d[d_i, 0] * reach
    gy = pts[o_i, 1] + d[d_i, 1] * reach
    gc = np.clip(np.round(gx / cell + c).astype(int), 0, n - 1)
    gr = np.clip(np.round(c - gy / cell).astype(int), 0, n - 1)
    cells = gr[is_g] * n + gc[is_g]
    return {"sky": sky, "ground": gnd, "buildings": bld, "origins": int(len(pts)),
            "cells": cells, "weights": wf[is_g]}


# --- The coupling ----------------------------------------------------------------------------
def build(lat, lon, storey, height_m, weather=None, site_xy=(0.0, 0.0)):
    """What SOLWEIG passes to a flat on this storey: one record per wall direction, plus the checks.
    Returns a JSON-able dict; 'used' False (with 'why') when there is nothing to pass."""
    folder, r = find_run(lat, lon, weather)
    if folder is None:
        return {"used": False, "why": r, "version": VERSION}
    import rasterio
    with rasterio.open(folder / "Building_DSM.tif") as src:
        dsm = src.read(1).astype(np.float32)
    lup, ldown, kup = _tif(folder, "Lup"), _tif(folder, "Ldown"), _tif(folder, "Kup")
    if lup is None or ldown is None:
        return {"used": False, "why": f"the SOLWEIG run in {folder.name} has no Lup / Ldown rasters", "version": VERSION}
    n = min(dsm.shape[0], lup.shape[1])
    dsm, lup, ldown = dsm[:n, :n], lup[:, :n, :n], ldown[:, :n, :n]
    kup = kup[:, :n, :n] if kup is not None else None
    dsm = np.where(dsm >= solweig.MIN_BUILDING_M, dsm, 0.0)
    cell = solweig.CELL_M
    target = _target(dsm > 0, site_xy, cell)
    if target is None:
        return {"used": False, "why": "no building at the site point in SOLWEIG's building heights", "version": VERSION}
    air, ghi = _met(folder)
    tg = (np.maximum(lup, 1.0) / (EPS_GROUND * SIGMA)) ** 0.25 - 273.15      # (24, n, n): Lup is emission only (solweig_gpu/solweig.py)
    floor_z = (max(int(storey or 1), 1) - 1) * height_m
    z = floor_z + height_m / 2
    sectors = []
    for az in SECTORS:
        v = view(dsm, target, az, z, cell)
        if v is None:
            sectors.append({"az": az, "used": False, "why": "no face of the building looks this way"})
            continue
        rec = {"az": az, "used": True, "sky": round(v["sky"], 3), "ground": round(v["ground"], 3),
               "buildings": round(v["buildings"], 3), "origins": v["origins"]}
        if v["weights"].sum() > 0:
            wt = v["weights"] / v["weights"].sum()
            flat = tg.reshape(24, -1)[:, v["cells"]]
            t_g = flat @ wt
            rec["ground_cells"] = int(len(np.unique(v["cells"])))
            rec["tg_c"] = [round(float(t), 2) for t in t_g]
            rec["tg_minus_air_c"] = [round(float(t - a), 2) for t, a in zip(t_g, air)]
            if kup is not None:
                k = kup.reshape(24, -1)[:, v["cells"]] @ wt
                day = ghi > 50
                refl = np.where(day, k / np.maximum(ghi, 1), np.nan)
                mean_day = float(np.nanmean(refl)) if day.any() else 0.2
                rec["reflectance"] = [round(float(x if np.isfinite(x) else mean_day), 3) for x in refl]
        sectors.append(rec)
    out = {"used": True, "version": VERSION, "solweig_run": folder.name, "solweig_weather": r["request"].get("weather"),
           "solweig_date": r.get("date"), "site": {"lat": lat, "lon": lon}, "storey": storey, "z_m": round(z, 2),
           "air_by_hour_c": [round(float(a), 2) for a in air], "sectors": sectors}
    out["checks"] = check(out, weather)
    return out


def check(c, weather):
    """Range checks on every value passed on; a sector that fails one is dropped."""
    notes = []
    if weather and c["solweig_weather"] != weather:
        notes.append({"level": "note", "what": "weather",
                      "text": f"SOLWEIG ran with '{c['solweig_weather']}' weather and the flat with '{weather}': "
                              "the ground's excess over the air is carried over, the air itself is the flat's"})
    for s in c["sectors"]:
        if not s.get("used"):
            continue
        bad = []
        tot = s["sky"] + s["ground"] + s["buildings"]
        if not CHECKS["vf_sum"][0] <= tot <= CHECKS["vf_sum"][1]:
            bad.append(f"view factors add up to {tot:.3f}")
        if "tg_c" in s:
            lo, hi = min(s["tg_c"]), max(s["tg_c"])
            if lo < CHECKS["tg_c"][0] or hi > CHECKS["tg_c"][1]:
                bad.append(f"ground {lo:.1f}-{hi:.1f} C outside {CHECKS['tg_c']}")
            ex = max(s["tg_minus_air_c"])
            if not CHECKS["tg_minus_air_c"][0] <= ex <= CHECKS["tg_minus_air_c"][1]:
                bad.append(f"ground {ex:.1f} C over the air")
        else:
            bad.append("no ground cell seen")
        if "reflectance" in s and not all(CHECKS["reflectance"][0] <= x <= CHECKS["reflectance"][1] for x in s["reflectance"]):
            s["reflectance"] = [min(max(x, 0.0), CHECKS["reflectance"][1]) for x in s["reflectance"]]
            notes.append({"level": "note", "what": f"{s['az']} deg", "text": "ground reflectance clipped to 0-0.6"})
        if bad:
            s["used"] = False
            s["why"] = "; ".join(bad)
            notes.append({"level": "dropped", "what": f"{s['az']} deg", "text": s["why"] + ": EnergyPlus keeps its default"})
    return notes


def for_side(c, side_az):
    """The sector record nearest a wall's world azimuth (None if not usable)."""
    if not c or not c.get("used"):
        return None
    best = min(c["sectors"], key=lambda s: abs(((s["az"] - side_az + 180) % 360) - 180))
    return best if best.get("used") else None


def run_series(c, epw, p):
    """The run's hourly air temperature from its own weather file (spin-up included), which the ground
    excess is added to. Stored in the coupling so build_layout needs no weather file."""
    from oasis.build_idf import run_days
    want = {(m, d) for m, d in run_days(p)}
    t = {}
    for r in Path(epw).read_text().splitlines()[8:]:
        f = r.split(",")
        if len(f) > 6 and (int(f[1]), int(f[2])) in want:
            t[(int(f[1]), int(f[2]), int(f[3]))] = float(f[6])
    c["run_air_c"] = [t.get((m, d, h), np.nan) for m, d in run_days(p) for h in range(1, 25)]
    return c


# --- Explaining it ------------------------------------------------------------------------------
NAMES = {0: "north", 45: "north-east", 90: "east", 135: "south-east", 180: "south", 225: "south-west", 270: "west", 315: "north-west"}


def manifest(c, orientation_deg=0.0):
    """Every value handed to EnergyPlus: source, sampling, EnergyPlus field, value, check. Plus the
    walls of the flat and which record each one took, in plain words."""
    if not c or not c.get("used"):
        return {"used": False, "why": (c or {}).get("why", "not asked for"),
                "items": [], "sentences": ["EnergyPlus uses its defaults: half sky and half ground for every wall, the ground at the air temperature reflecting 20 %."]}
    items, sentences = [], []
    for side, facing in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        az = (facing + orientation_deg) % 360
        s = for_side(c, az)
        if s is None:
            sentences.append(f"The plan's {side} walls (facing {az:.0f} deg) keep EnergyPlus's defaults.")
            continue
        name = NAMES[s["az"]]
        hot = int(np.argmax(s["tg_minus_air_c"]))
        items += [
            {"wall": side, "quantity": "sky view factor", "value": s["sky"], "unit": "-",
             "source": "rays through SOLWEIG's Building_DSM (2 m) from the flat's height",
             "target": "SurfaceProperty:SurroundingSurfaces . Sky View Factor"},
            {"wall": side, "quantity": "neighbouring walls view factor", "value": s["buildings"], "unit": "-",
             "source": "same rays, ending on a building", "target": "SurfaceProperty:SurroundingSurfaces . Surrounding Surface 1 View Factor",
             "note": "their temperature: the run's outdoor air (SOLWEIG writes none for walls)"},
            {"wall": side, "quantity": "ground view factor", "value": s["ground"], "unit": "-",
             "source": "same rays, ending on the ground", "target": "SurfaceProperty:GroundSurfaces . Ground Surface 1 View Factor"},
            {"wall": side, "quantity": "ground surface temperature", "value": f"air + {min(s['tg_minus_air_c']):.1f} to {max(s['tg_minus_air_c']):.1f}", "unit": "C",
             "source": f"SOLWEIG Lup / Ldown of the {s['ground_cells']} ground cells the rays hit, average day",
             "target": "SurfaceProperty:GroundSurfaces . Ground Surface 1 Temperature Schedule"},
        ]
        if "reflectance" in s:
            day = [x for x, g in zip(s["reflectance"], s["tg_minus_air_c"])]
            items.append({"wall": side, "quantity": "ground reflectance", "value": f"{min(day):.2f}-{max(day):.2f}", "unit": "-",
                          "source": "SOLWEIG Kup / sun on open ground (shaded ground reflects less)",
                          "target": "SurfaceProperty:GroundSurfaces . Ground Surface 1 Reflectance Schedule"})
        sentences.append(f"The plan's {side} walls face {name} ({az:.0f} deg). At {c['z_m']:.1f} m they see "
                         f"{s['sky'] * 100:.0f} % sky, {s['buildings'] * 100:.0f} % neighbouring walls and {s['ground'] * 100:.0f} % ground; "
                         f"that ground is {max(s['tg_minus_air_c']):.0f} C above the air at {hot:02d}:00.")
    return {"used": True, "solweig_run": c["solweig_run"], "storey": c["storey"], "z_m": c["z_m"],
            "items": items, "sentences": sentences, "checks": c.get("checks", []),
            "not_passed": ["street wind (step 2: the window ventilation still uses the station wind with EnergyPlus's terrain profile)",
                           "the neighbours' wall temperatures (taken as the outdoor air)",
                           "the roof (top floor: it sees open sky)",
                           "night heat from the ground: SOLWEIG warms the ground only in sun hours, so at night it is at the air temperature (heat stored by day and given off at night is missed)"]}
