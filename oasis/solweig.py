"""Street-level radiant temperature (Tmrt) and UTCI across a zone with SOLWEIG.

SOLWEIG (Lindberg, Holmer & Thorsson 2008; UMEP) is the standard model for the 3D radiation a
standing person receives in a street: sun and shade from buildings and trees, the sky view, and
the long-wave heat of the ground and walls. OASIS runs SOLWEIG-GPU (Kamath et al. 2026, JOSS,
GPL-3.0) as a separate program in its own conda environment (config.SOLWEIG_PYTHON,
oasis/solweig_worker.py); this module only writes its inputs and reads its outputs.

Inputs, on a 2 m grid in UTM 44N around the site (the same square as urban_heights):
    Building_DSM  ground + building height: Google Open Buildings 2.5D (0.5 m pixels; a 2 m cell is a
                  building where at least half its pixels are built, at their mean height)
    DEM           flat ground at 0 m (chosen: Chennai's ground varies by a few metres over a zone)
    Trees         canopy height, Meta / WRI 1 m canopy map, cells at least TREE_MIN_M tall
    Landcover     ESA WorldCover 2021 in UMEP's classes (paved, buildings, grass, bare soil, water)
    met.txt       the average day of the weather case's scored week (air, humidity, wind, sunlight),
                  dated 4 May 2024 for the sun's path, as zone_maps does
    wind          the station's 10 m wind scaled cell by cell by SOLWEIG-GPU's directional wind-extension
                  coefficients (wakes of the buildings and trees, every 30 degrees), with the airport's
                  open-terrain roughness (Z0_REF_M) as the reference
Outputs: Tmrt, UTCI and wind each hour; buildings and cells outside the zone are left out. The run
folder also keeps Lup, Ldown and Kup, which oasis/coupling.py turns into the flat's ground and
surrounding-surface conditions in EnergyPlus.
"""
import base64
import hashlib
import json
import math
import os
import subprocess
import time
from pathlib import Path

import numpy as np

import config
from oasis import urban_env, urban_heights

CELL_M = 2.0
DATE = "2024-05-04"             # the sun's path: middle of the recorded heatwave week (urban_env.SUN_DAY)
DOY = 125
BUILT_SHARE = 0.5               # a 2 m cell is a building when half its 0.5 m pixels are built (chosen)
MIN_BUILDING_M = 2.5            # lower than this is not a building (walls, sheds) (chosen)
MAP_HOURS = (9, 11, 12, 15, 18, 21)
EXTREME_UTCI_C = 46.0           # UTCI extreme heat stress (Broede et al. 2012)
Z0_REF_M = 0.03                 # roughness where the wind was measured: airport, open terrain (WMO; SOLWEIG-GPU's fallback)
VERSION = 3                     # 2: wind field (2026-11-24); 3: Lup / Ldown / Kup for the indoor coupling (2026-12-02)
UMEP_CLASS = {50: 1, 10: 5, 95: 5, 20: 5, 30: 5, 40: 5, 90: 5, 60: 6, 80: 7}   # WorldCover -> UMEP (1 paved, 2 building, 5 grass, 6 bare soil, 7 water)
OUT = config.OUT / "solweig"
WORKER = Path(__file__).with_name("solweig_worker.py")


def available():
    return Path(config.SOLWEIG_PYTHON).exists()


def _blocks(a, k, how):
    n = a.shape[0] // k
    b = a[:n * k, :n * k].reshape(n, k, n, k)
    return getattr(b, how)(axis=(1, 3))


def rasters(lat, lon, radius_m, folder):
    """Write the input GeoTIFFs; return (building mask, notes)."""
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject

    half = radius_m + urban_heights.MARGIN_M
    presence, height = urban_heights.read_window(lat, lon, half)                 # 0.5 m
    k = int(CELL_M / urban_heights.PIXEL_M)
    built_px = presence >= urban_heights.PRESENCE_MIN
    share = _blocks(built_px.astype(np.float32), k, "mean")
    hsum = _blocks(np.where(built_px, height, 0).astype(np.float32), k, "sum")
    hmean = hsum / np.maximum(_blocks(built_px.astype(np.float32), k, "sum"), 1)
    building = (share >= BUILT_SHARE) & (hmean >= MIN_BUILDING_M)
    bh = np.where(building, hmean, 0).astype(np.float32)
    n = bh.shape[0]
    canopy = urban_env.canopy_metres(lat, lon, half)                             # 1 m
    tree = _blocks(canopy, int(CELL_M), "max")[:n, :n]
    tree = np.where((tree >= urban_env.TREE_MIN_M) & ~building, tree, 0).astype(np.float32)
    cx, cy = urban_heights.utm44(lat, lon)
    tf = from_origin(cx - half, cy + half, CELL_M, CELL_M)
    prof = dict(driver="GTiff", height=n, width=n, count=1, dtype="float32", crs="EPSG:32644", transform=tf)
    dem = np.zeros((n, n), np.float32)
    for name, arr in (("Building_DSM.tif", dem + bh), ("DEM.tif", dem), ("Trees.tif", tree)):
        with rasterio.open(folder / name, "w", **prof) as dst:
            dst.write(arr, 1)
    notes = [f"{int(building.sum())} building cells of 2 m, {int((tree > 0).sum())} tree cells"]
    try:                                                                          # land cover is optional
        cov = urban_env.land_cover(lat, lon, radius_m)
        w, s, e, nn = cov["bounds"]
        src = np.array(cov["classes"], np.float32)
        lc = np.zeros((n, n), np.float32)
        reproject(src, lc, src_transform=rasterio.transform.from_bounds(w, s, e, nn, src.shape[1], src.shape[0]), src_crs="EPSG:4326",
                  dst_transform=tf, dst_crs="EPSG:32644", resampling=Resampling.nearest)
        lc = np.vectorize(lambda c: UMEP_CLASS.get(int(c), 1))(lc).astype(np.float32)
        lc[building] = 2
        with rasterio.open(folder / "Landcover.tif", "w", **prof) as dst:
            dst.write(lc, 1)
        notes.append("land cover from ESA WorldCover 2021")
    except Exception as error:
        notes.append(f"no land cover ({str(error).splitlines()[0]}): SOLWEIG's paved default")
    return building, notes


def met_file(epw, path, start=config.RUN_START, end=config.RUN_END):
    """The average day of the scored week in UMEP's met format (24 hours)."""
    rows = [r.split(",") for r in Path(epw).read_text().splitlines()[8:] if r.strip()]
    keep = [r for r in rows if start <= (int(r[1]), int(r[2])) <= end]
    cols = {"t": 6, "rh": 8, "p": 9, "ghi": 13, "dni": 14, "dhi": 15, "wd": 20, "ws": 21}
    acc = {k: np.zeros(24) for k in cols}
    sx, sy, n = np.zeros(24), np.zeros(24), np.zeros(24)
    for r in keep:
        h = int(r[3]) - 1
        for k, i in cols.items():
            v = float(r[i])
            acc[k][h] += v if v < 9999 else 0
        a = math.radians(float(r[20]))
        sx[h] += math.sin(a); sy[h] += math.cos(a)
        n[h] += 1
    m = {k: v / np.maximum(n, 1) for k, v in acc.items()}
    wd = (np.degrees(np.arctan2(sx, sy)) + 360) % 360
    head = "iy id it imin Q* QH QE Qs Qf Wind RH Td press rain Kdn snow ldown fcld wuh xsmd lai_hr Kdiff Kdir Wd"
    lines = [head] + [f"2024 {DOY} {h} 0 -999 -999 -999 -999 -999 {max(m['ws'][h], 0.5):.2f} {m['rh'][h]:.2f} {m['t'][h]:.2f} {m['p'][h] / 1000:.2f} 0 "
                      f"{m['ghi'][h]:.2f} -999 -999 -999 -999 -999 -999 {m['dhi'][h]:.2f} {m['dni'][h]:.2f} {wd[h]:.1f}" for h in range(24)]
    Path(path).write_text("\n".join(lines) + "\n")
    return m


def _pack(grid):
    """A grid (NaN = left out) as base64 little-endian int16 of tenths of a degree; -32768 = none."""
    q = np.where(np.isfinite(grid), np.round(grid * 10), -32768).astype("<i2")
    return base64.b64encode(q.tobytes()).decode()


def run(lat, lon, radius_m, zone, epw, label):
    """SOLWEIG for the zone; cached per place, zone and weather file."""
    if not available():
        raise RuntimeError("SOLWEIG-GPU is not installed (config.SOLWEIG_PYTHON).")
    tag = hashlib.sha1(json.dumps([round(lat, 5), round(lon, 5), radius_m, zone, str(epw), int(Path(epw).stat().st_mtime), VERSION]).encode()).hexdigest()[:12]
    folder = OUT / tag
    done = folder / "result.json"
    if done.exists():
        out = json.loads(done.read_text())
        if "extreme_hours" not in out:                     # runs cached before the extras existed
            out |= extras(folder, radius_m, zone)
            done.write_text(json.dumps(out))
        return out
    folder.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    building, notes = rasters(lat, lon, radius_m, folder)
    met = met_file(epw, folder / "met.txt")
    with_lc = (folder / "Landcover.tif").exists()
    log = folder / "solweig.log"
    # UTF-8 output: SOLWEIG-GPU logs characters such as "→", which Windows' default cp1252 cannot
    # write to a redirected stdout (the wind-coefficient step then fails with UnicodeEncodeError)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    with open(log, "w", encoding="utf-8") as fh:
        proc = subprocess.run([config.SOLWEIG_PYTHON, str(WORKER), str(folder), DATE, "1" if with_lc else "0", str(Z0_REF_M)],
                              cwd=folder, stdout=fh, stderr=subprocess.STDOUT, timeout=3600, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"SOLWEIG-GPU failed (see {log}): " + log.read_text(encoding="utf-8", errors="replace")[-400:].replace("\n", " "))
    import rasterio
    utci_f = sorted(folder.glob("output_folder/**/UTCI_*.tif"))
    tmrt_f = sorted(folder.glob("output_folder/**/TMRT_*.tif"))
    if not utci_f:
        raise RuntimeError(f"SOLWEIG-GPU wrote no UTCI file (see {log}).")
    with rasterio.open(utci_f[0]) as src:
        utci = src.read().astype(np.float32)
    with rasterio.open(tmrt_f[0]) as src:
        tmrt = src.read().astype(np.float32)
    wind_f = sorted(folder.glob("output_folder/**/Wind_*.tif"))
    if wind_f:
        with rasterio.open(wind_f[0]) as src:
            wind = src.read().astype(np.float32)
    else:
        wind = np.ones_like(utci) * np.asarray(np.maximum(met["ws"], 0.5), np.float32)[:, None, None]
    n = building.shape[0]
    utci, tmrt, wind = utci[:, :n, :n], tmrt[:, :n, :n], wind[:, :n, :n]
    keep = urban_heights.grid_area(n, CELL_M, radius_m, zone) & ~building
    utci[:, ~keep] = np.nan
    tmrt[:, ~keep] = np.nan
    wind[:, ~keep] = np.nan
    mean_h = [round(float(np.nanmean(u)), 1) for u in utci]
    hot = int(np.nanargmax(mean_h))
    v = utci[hot][keep]
    bands = np.digitize(v, [26, 32, 38, 46])          # UTCI stress bands (Broede et al. 2012), as zone_maps
    names = ["no_heat_stress", "moderate", "strong", "very_strong", "extreme"]
    out = {
        "model": "SOLWEIG-GPU 2.0.1 (Kamath et al. 2026; SOLWEIG, Lindberg et al. 2008)", "cell_m": CELL_M, "rows": n,
        "half_m": radius_m + urban_heights.MARGIN_M, "weather": label, "date": DATE,
        "utci_by_hour": {str(h): _pack(utci[h]) for h in MAP_HOURS}, "tmrt_by_hour": {str(h): _pack(tmrt[h]) for h in MAP_HOURS},
        "wind_by_hour": {str(h): _pack(wind[h]) for h in MAP_HOURS},
        "utci_max": _pack(np.nanmax(utci, axis=0)), "tmrt_max": _pack(np.nanmax(tmrt, axis=0)),
        "summary": {"cells": int(keep.sum()), "hottest_hour": hot, "mean_utci_by_hour": mean_h,
                    "mean_tmrt_by_hour": [round(float(np.nanmean(t)), 1) for t in tmrt],
                    "mean_utci_at_hottest_c": mean_h[hot], "mean_tmrt_at_hottest_c": round(float(np.nanmean(tmrt[hot])), 1),
                    "bands_at_hottest": {k: round(float((bands == i).mean()), 3) for i, k in enumerate(names)},
                    "air_at_hottest_c": round(float(met["t"][hot]), 1),
                    "wind_field": bool(wind_f), "z0_ref_m": Z0_REF_M,
                    "station_wind_by_hour": [round(float(max(w, 0.5)), 2) for w in met["ws"]],
                    "mean_wind_by_hour": [round(float(np.nanmean(w)), 2) for w in wind],
                    "wind_at_hottest_ms": {"station": round(float(max(met["ws"][hot], 0.5)), 2),
                                           "mean": round(float(np.nanmean(wind[hot])), 2),
                                           "p10": round(float(np.nanpercentile(wind[hot], 10)), 2),
                                           "p90": round(float(np.nanpercentile(wind[hot], 90)), 2)}},
        "inputs": notes + ["flat ground (DEM 0 m)", "average day of the scored week, sun of 4 May 2024",
                            ("wind: station 10 m wind x SOLWEIG-GPU directional coefficients (buildings' and trees' wakes), "
                             f"z0_ref {Z0_REF_M} m" if wind_f else "wind: station wind everywhere (no wind field)")],
        "seconds": round(time.time() - t0),
        "request": {"lat": lat, "lon": lon, "radius_m": radius_m, "zone": zone, "epw": str(epw), "weather": label,
                    "version": VERSION},           # what oasis/coupling.py looks the run up by
    }
    out |= extras(folder, radius_m, zone)
    done.write_text(json.dumps(out))
    return out


def extras(folder, radius_m, zone):
    """From a finished run's files: hours of extreme felt heat per cell (all 24 hours), SOLWEIG's own
    2 m sky view factor, and the air temperature of each hour of the met file."""
    import rasterio
    with rasterio.open(folder / "Building_DSM.tif") as src:
        building = src.read(1) >= MIN_BUILDING_M
    with rasterio.open(sorted(folder.glob("output_folder/**/UTCI_*.tif"))[0]) as src:
        utci = src.read().astype(np.float32)
    n = min(building.shape[0], utci.shape[1])
    building, utci = building[:n, :n], utci[:, :n, :n]
    keep = urban_heights.grid_area(n, CELL_M, radius_m, zone) & ~building
    hours = np.where(keep, np.sum(utci >= EXTREME_UTCI_C, axis=0), np.nan).astype(np.float32)
    v = hours[keep]
    out = {"extreme_hours": _pack(hours),
           "extreme_summary": {"at_c": EXTREME_UTCI_C, "median_h": float(np.median(v)), "p90_h": float(np.percentile(v, 90)),
                               "max_h": float(v.max()), "share_6h_or_more": round(float((v >= 6).mean()), 3)}}
    svf_f = sorted(folder.glob("processed_inputs/SVF/SkyViewFactor_*.tif"))
    if svf_f:
        with rasterio.open(svf_f[0]) as src:
            svf = src.read(1).astype(np.float32)[:n, :n]
        svf = np.where(keep, svf, np.nan)
        out["svf_pct"] = _pack(svf * 100)                             # sky view in %, 0.1 % steps after unpacking
        out["svf_summary"] = {"mean": round(float(np.nanmean(svf)), 2), "p10": round(float(np.nanpercentile(svf, 10)), 2)}
    met = folder / "met.txt"
    if met.exists():
        rows = [r.split() for r in met.read_text().splitlines()[1:] if r.strip()]
        out["air_by_hour"] = [round(float(r[11]), 1) for r in rows]
    return out
