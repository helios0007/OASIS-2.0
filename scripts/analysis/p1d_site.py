"""Part 1D: existing site conditions at the stand-in site.

The case block's own location is not used in outputs; the analysis runs on the stand-in site
chosen by the user on 30 Nov 2026: the G+3 tenement blocks of the Kannagi Nagar TNUHDB colony, south Chennai
(12.9329 N, 80.2414 E; moved from 12.9312 N, 80.2328 E, which read low-rise), the same kind of block. Analysis circle: RADIUS_M around that point.

    1D_01 site map: building outlines, roads, the circle; distance to the coast (OSM via osmnx)
    1D_02 orientation of the buildings (long side), 1D_02b gap to the nearest building
    1D_03 shadows on 21 May at 09:00 / 12:00 / 15:00 / 17:00 (OSM outlines, heights from
          Google Open Buildings 2.5D via oasis/urban_heights.py)
    1D_04 land surface temperature, clearest Landsat 8/9 pass Apr-May 2024 (oasis/urban_env.py)
    1D_05 green cover: NDVI from the same Landsat pass (red and near-infrared, 30 m)
    1D_06 ground surfaces: ESA WorldCover 2021 (10 m) classes (oasis/urban_env.py)
    1D_07 heat exposure index of the area (OASIS 2.0 oasis/exposure.py, OASIS/HVRA 1.0 scale)

    python scripts/analysis/p1d_site.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import math

import matplotlib.pyplot as plt
import numpy as np
import osmnx as ox
import pandas as pd
import pvlib
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

from oasis import climate_plots as cp
from oasis import urban, urban_env, urban_heights
from scripts.analysis.p1a_longterm import THEME, ACCESSED, FIG, OUT, TAB, save, source_line

SITE = {"label": "Stand-in site: Kannagi Nagar TNUHDB G+3 tenement blocks", "lat": 12.9329, "lon": 80.2414}
RADIUS_M = 250
CONTEXT_M = 500
TZ = "Asia/Kolkata"
SHADOW_DAY = "2024-05-21"
SHADOW_HOURS = (9, 12, 15, 17)
LANDSAT_SCALE, LANDSAT_OFFSET = 0.0000275, -0.2          # Collection 2 Level-2 surface reflectance
COVER_COLOURS = {"built": "#9a9a9a", "tree": "#2e7d32", "grass": "#9ccc65", "bare": "#d7b98e",
                 "water": "#4f8fd6", "other": "#e0e0e0"}
EXPOSURE_NOTE = ("Physical exposure only (no social factors); OASIS 1.0 (HVRA) scale and tiers 4.0 / 5.5 / 7.0. "
                 "The HVRA repository holds Barcelona data only, so no Chennai ward score exists there.")


def local_xy(lat, lon):
    kx, ky = 111_320 * math.cos(math.radians(SITE["lat"])), 110_540
    return (np.asarray(lon) - SITE["lon"]) * kx, (np.asarray(lat) - SITE["lat"]) * ky


def buildings():
    """OSM outlines within CONTEXT_M as shapely polygons (metres), with a height each."""
    raw = urban.fetch_buildings(SITE["lat"], SITE["lon"], CONTEXT_M)
    share, height = urban_heights.height_grid(SITE["lat"], SITE["lon"], CONTEXT_M)
    sat, _ = urban_heights.on_footprints(raw, share, height)
    rows = []
    for b, h_sat in zip(raw, sat):
        poly = Polygon(b["xy"]).buffer(0)
        if poly.is_empty or poly.area < 4:
            continue
        h, src = (b["height_tag"], "OSM tag") if b["height_tag"] else ((h_sat, "satellite") if h_sat else (3.0, "assumed 1 storey"))
        c = poly.centroid
        rows.append({"poly": poly, "height_m": float(h), "height_source": src,
                     "in_circle": math.hypot(c.x, c.y) <= RADIUS_M})
    return rows


def roads_and_coast():
    g = ox.graph_from_point((SITE["lat"], SITE["lon"]), dist=CONTEXT_M, network_type="all", simplify=True)
    edges = ox.graph_to_gdfs(g, nodes=False)
    coast = ox.features_from_point((SITE["lat"], SITE["lon"]), tags={"natural": "coastline"}, dist=8000)
    best = None
    for geom in coast.geometry:
        xs, ys = local_xy(np.array(geom.coords)[:, 1], np.array(geom.coords)[:, 0]) if geom.geom_type == "LineString" else (None, None)
        if xs is None:
            continue
        d = float(np.min(np.hypot(xs, ys)))
        best = d if best is None else min(best, d)
    return edges, best


def circle(ax, r=RADIUS_M):
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(r * np.cos(t), r * np.sin(t), color=cp.S(2), lw=1.2, ls="--", label=f"Analysis circle, {r} m")


def north(ax, x, y):
    ax.annotate("N", xy=(x, y), xytext=(x, y - 60), ha="center", fontsize=8, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=cp.T["ink"], lw=1))


def frame(ax, half):
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xlabel("Metres east of the site point")
    ax.set_ylabel("Metres north")


def chart_map(blds, edges, coast_m):
    fig, ax = plt.subplots(figsize=(6.4, 6.4))
    for _, e in edges.iterrows():
        xs, ys = local_xy(np.array(e.geometry.coords)[:, 1], np.array(e.geometry.coords)[:, 0])
        ax.plot(xs, ys, color=cp.T["axis"], lw=0.8, zorder=1)
    for b in blds:
        x, y = b["poly"].exterior.xy
        ax.fill(x, y, color=cp.S(1) if b["in_circle"] else cp.T["context"], alpha=0.85 if b["in_circle"] else 0.45, lw=0, zorder=2)
    circle(ax)
    ax.plot([], [], color=cp.T["axis"], lw=0.8, label="Roads and lanes (OSM)")
    ax.fill([], [], color=cp.S(1), label="Buildings in the circle")
    ax.fill([], [], color=cp.T["context"], alpha=0.45, label="Buildings around it")
    frame(ax, CONTEXT_M)
    north(ax, CONTEXT_M - 60, CONTEXT_M - 30)
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.3))
    cp.title(ax, f"Site map, stand-in site (coast {coast_m / 1000:.1f} km east)" if coast_m else "Site map, stand-in site")
    source_line(fig, f"OpenStreetMap contributors (ODbL), via osmnx {ox.__version__}, accessed {ACCESSED}. "
                     "Coast = nearest OSM natural=coastline. The case block's own position is not shown.")
    save(fig, "1D_01_site_map")


def orientation_and_gaps(blds):
    inside = [b for b in blds if b["in_circle"]]
    polys = [b["poly"] for b in blds]
    tree = STRtree(polys)
    bearings, gaps = [], []
    for b in inside:
        r = b["poly"].minimum_rotated_rectangle
        pts = np.array(r.exterior.coords)[:4]
        sides = [pts[(i + 1) % 4] - pts[i] for i in range(2)]
        long_side = max(sides, key=lambda v: np.hypot(*v))
        bearings.append(math.degrees(math.atan2(long_side[0], long_side[1])) % 180)   # 0 = N-S long axis
        near = [p for p in tree.query(b["poly"].buffer(60), predicate="intersects") if polys[p] is not b["poly"]]
        d = min((b["poly"].distance(polys[p]) for p in near), default=np.nan)
        gaps.append(d)
    return np.array(bearings), np.array(gaps), inside


def chart_orientation(bearings):
    fig = plt.figure(figsize=(4.8, 4.6))
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    bins = np.arange(0, 181, 15)
    counts, _ = np.histogram(bearings, bins)
    for mirror in (0, 180):           # a long axis has two ends
        ax.bar(np.radians(bins[:-1] + 7.5 + mirror), counts, width=np.radians(13.5), color=cp.S(1))
    ax.set_xticks(np.radians(np.arange(0, 360, 45)), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ax.tick_params(labelsize=7)
    ax.set_title(f"Long axis of the {len(bearings)} buildings in the circle\n(bar length = number of buildings)",
                 fontsize=9, fontweight="bold")
    source_line(fig, "OSM outlines, long side of each outline's smallest enclosing rectangle.")
    save(fig, "1D_02_orientation")


def chart_gaps(gaps):
    g = gaps[~np.isnan(gaps)]
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    ax.hist(g, bins=np.arange(0, 32, 1.5), color=cp.S(1), rwidth=0.85, label="Buildings in the circle")
    ax.axvline(np.median(g), color=cp.S(2), ls="--", lw=1.2, label=f"Median gap {np.median(g):.1f} m")
    ax.set_xlabel("Gap to the nearest building (m)")
    ax.set_ylabel("Buildings")
    ax.legend(loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.45))
    cp.title(ax, "Spacing: gap from each building to its nearest neighbour")
    source_line(fig, "OSM outlines (edge to edge). Gaps under about 1 m are usually touching or shared walls.")
    save(fig, "1D_02b_spacing")


def shadow(poly, h, az, el):
    if el <= 2:
        return None
    L = min(h / math.tan(math.radians(el)), 200)
    dx, dy = -L * math.sin(math.radians(az)), -L * math.cos(math.radians(az))
    return poly.union(affinity.translate(poly, dx, dy)).convex_hull


def chart_shadows(blds):
    t = pd.DatetimeIndex([pd.Timestamp(f"{SHADOW_DAY} {h:02d}:00", tz=TZ) for h in SHADOW_HOURS])
    sp = pvlib.solarposition.get_solarposition(t, SITE["lat"], SITE["lon"])
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 7.6))
    disc = Point(0, 0).buffer(RADIUS_M)
    ground = disc.difference(_union([b["poly"] for b in blds]).intersection(disc))
    shares = {}
    for ax, (ts, r) in zip(axes.flat, sp.iterrows()):
        shades = [s for s in (shadow(b["poly"], b["height_m"], r["azimuth"], r["apparent_elevation"]) for b in blds) if s]
        sh = _union(shades) if shades else Polygon()
        share = ground.intersection(sh).area / ground.area if shades else 0.0
        shares[f"{ts:%H:%M}"] = {"sun_elevation_deg": round(float(r["apparent_elevation"]), 1),
                                 "sun_azimuth_deg": round(float(r["azimuth"]), 1), "open_ground_in_shade": round(share, 3)}
        for s in shades:
            for g in getattr(s, "geoms", [s]):
                x, y = g.exterior.xy
                ax.fill(x, y, color=cp.T["ink"], alpha=0.18, lw=0)
        for b in blds:
            x, y = b["poly"].exterior.xy
            ax.fill(x, y, color=cp.S(1), lw=0)
        t_ = np.linspace(0, 2 * np.pi, 100)
        ax.plot(RADIUS_M * np.cos(t_), RADIUS_M * np.sin(t_), color=cp.S(2), lw=1, ls="--")
        ax.set_xlim(-RADIUS_M - 20, RADIUS_M + 20)
        ax.set_ylim(-RADIUS_M - 20, RADIUS_M + 20)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"{ts:%H:%M}: sun {r['apparent_elevation']:.0f}° up, from {r['azimuth']:.0f}°\n"
                     f"{share:.0%} of open ground in shade", fontsize=8)
    fig.suptitle("Building shadows on 21 May (blue = buildings, grey = shadow, dashed = 250 m circle; north up)",
                 fontsize=9, fontweight="bold", x=0.02, ha="left")
    source_line(fig, "Outlines: OSM; heights: OSM tag, else Google Open Buildings 2.5D (2023), else 3 m assumed; "
                     "sun: pvlib. Trees not included.")
    save(fig, "1D_03_shadows_21_may")
    return shares


def _union(polys):
    from shapely.ops import unary_union
    return unary_union(polys)


def to_local_extent(corners):
    lons = [c[0] for c in corners]
    lats = [c[1] for c in corners]
    x0, y0 = local_xy(min(lats), min(lons))
    x1, y1 = local_xy(max(lats), max(lons))
    return [float(x0), float(x1), float(y0), float(y1)]


def chart_lst(blds):
    s = urban_env.surface_temp(SITE["lat"], SITE["lon"], RADIUS_M)
    grid = np.array([[np.nan if v is None else v for v in row] for row in s["temp_c"]], float)
    fig, ax = plt.subplots(figsize=(6.4, 5.8))
    im = ax.imshow(grid, extent=to_local_extent(s["corners"]), cmap="YlOrRd", origin="upper")
    for b in blds:
        x, y = b["poly"].exterior.xy
        ax.plot(x, y, color=cp.T["ink"], lw=0.25, alpha=0.6)
    circle(ax)
    frame(ax, RADIUS_M + 60)
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label("Land surface temperature (°C)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22))
    cp.title(ax, f"Ground and roof surface temperature, {s['date']} at {s['local_time']} (mean {s['mean_c']} °C in the circle)")
    source_line(fig, f"Landsat 8/9 Collection 2 Level-2 surface temperature (USGS), scene {s['scene']}, "
                     f"via Microsoft Planetary Computer; 30 m (thermal band sensed at 100 m). Black lines = OSM outlines.")
    save(fig, "1D_04_surface_temperature")
    return {k: s[k] for k in ("date", "local_time", "mean_c", "min_c", "max_c", "scene", "scene_cloud_pct")}


def ndvi():
    """NDVI on the Landsat pass used for surface temperature (red + near-infrared)."""
    cache = TAB / f"1D_ndvi_cache_{SITE['lat']:.4f}_{SITE['lon']:.4f}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    import rasterio
    from rasterio.warp import transform, transform_bounds
    from rasterio.windows import from_bounds
    half = RADIUS_M + urban_heights.MARGIN_M
    bounds = urban_env.box(SITE["lat"], SITE["lon"], half)
    scene = urban_env.clearest_scene(bounds)
    bands = {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for name in ("red", "nir08"):
            with rasterio.open(urban_env.signed(scene["assets"][name]["href"])) as src:
                w = from_bounds(*transform_bounds("EPSG:4326", src.crs, *bounds), src.transform).round_offsets().round_lengths()
                bands[name] = src.read(1, window=w).astype(float)
                left, bottom, right, top = src.window_bounds(w)
                crs = src.crs
    red, nir = (bands[k] * LANDSAT_SCALE + LANDSAT_OFFSET for k in ("red", "nir08"))
    v = np.where((nir + red) > 0, (nir - red) / (nir + red), np.nan)
    lons, lats = transform(crs, "EPSG:4326", [left, right, right, left], [top, top, bottom, bottom])
    out = {"scene": scene["id"], "date": scene["properties"]["datetime"][:10],
           "corners": [[lo, la] for lo, la in zip(lons, lats)], "ndvi": np.round(v, 3).tolist()}
    cache.write_text(json.dumps(out))
    return out


def chart_ndvi(blds):
    n = ndvi()
    grid = np.array(n["ndvi"], float)
    ext = to_local_extent(n["corners"])
    fig, ax = plt.subplots(figsize=(6.4, 5.8))
    im = ax.imshow(grid, extent=ext, cmap="Greens", vmin=0, vmax=0.6, origin="upper")
    for b in blds:
        x, y = b["poly"].exterior.xy
        ax.plot(x, y, color=cp.T["ink"], lw=0.25, alpha=0.5)
    circle(ax)
    frame(ax, RADIUS_M + 60)
    cb = fig.colorbar(im, ax=ax, pad=0.02)
    cb.set_label("NDVI (green plants: above about 0.3)")
    rows, cols = grid.shape
    xs = np.linspace(ext[0], ext[1], cols)
    ys = np.linspace(ext[3], ext[2], rows)
    X, Y = np.meshgrid(xs, ys)
    inside = np.hypot(X, Y) <= RADIUS_M
    mean, green = float(np.nanmean(grid[inside])), float(np.nanmean(grid[inside] >= 0.3))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22))
    cp.title(ax, f"Green cover (NDVI), {n['date']}: mean {mean:.2f}, {green:.0%} of the circle above 0.3")
    source_line(fig, f"Landsat 8/9 Collection 2 Level-2 surface reflectance (USGS), scene {n['scene']}, red and near-infrared, "
                     "30 m, via Microsoft Planetary Computer. Threshold 0.3 chosen.")
    save(fig, "1D_05_ndvi")
    return {"date": n["date"], "mean_ndvi": round(mean, 2), "share_ndvi_0_3_or_more": round(green, 3)}


def chart_cover(blds):
    c = urban_env.land_cover(SITE["lat"], SITE["lon"], RADIUS_M)
    classes = np.array(c["classes"])
    groups = np.vectorize(lambda k: urban_env.COVER_GROUPS.get(int(k), "other"))(classes)
    names = list(COVER_COLOURS)
    idx = np.vectorize(names.index)(groups)
    from matplotlib.colors import ListedColormap
    west, south, east, north_ = c["bounds"]
    x0, y0 = local_xy(south, west)
    x1, y1 = local_xy(north_, east)
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    ax.imshow(idx, extent=[float(x0), float(x1), float(y0), float(y1)], cmap=ListedColormap(list(COVER_COLOURS.values())),
              vmin=0, vmax=len(names) - 1, origin="upper", interpolation="nearest")
    circle(ax)
    for g in names:
        if g in c["shares"]:
            ax.fill([], [], color=COVER_COLOURS[g], label=f"{g.capitalize()}: {c['shares'][g]:.0%}")
    frame(ax, RADIUS_M + 60)
    ax.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.3))
    cp.title(ax, "Ground surfaces (share of the circle)")
    source_line(fig, f"ESA WorldCover {c['year']} v200, 10 m (CC BY 4.0). 'Built' includes paved ground; trees under 10 m wide "
                     "are often missed (the 1 m Meta/WRI canopy map gives more).")
    save(fig, "1D_06_ground_surfaces")
    return c["shares"]


def exposure_index(inside):
    """OASIS 2.0 heat exposure index (oasis/exposure.py) of the buildings in the circle."""
    from oasis import exposure
    rows = [{"id": str(i), "x_m": b["poly"].centroid.x, "y_m": b["poly"].centroid.y, "height_m": b["height_m"],
             "height_assumed": b["height_source"].startswith("assumed")} for i, b in enumerate(inside)]
    r = exposure.score_buildings(SITE["lat"], SITE["lon"], RADIUS_M, None, rows)
    s = r["summary"]
    return {"buildings": s["buildings"], "mean": s["mean"], "tier": s["tier"], "range": [s["min"], s["max"]],
            "at_or_above_gate_5_5": s["over_gate"], "drivers": s["drivers"], "notes": r["notes"], "note": EXPOSURE_NOTE}


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    blds = buildings()
    edges, coast_m = roads_and_coast()
    chart_map(blds, edges, coast_m)
    bearings, gaps, inside = orientation_and_gaps(blds)
    chart_orientation(bearings)
    chart_gaps(gaps)
    shades = chart_shadows(blds)
    lst = chart_lst(blds)
    nd = chart_ndvi(blds)
    cover = chart_cover(blds)
    heights = pd.Series([b["height_m"] for b in inside])
    srcs = pd.Series([b["height_source"] for b in inside]).value_counts().to_dict()
    summary = {
        "site": SITE, "radius_m": RADIUS_M, "coast_km": round(coast_m / 1000, 2) if coast_m else None,
        "buildings_in_circle": len(inside), "height_m": {"median": float(heights.median()), "max": float(heights.max())},
        "height_sources": srcs,
        "built_cover_osm": round(sum(b["poly"].intersection(Point(0, 0).buffer(RADIUS_M)).area for b in blds)
                                 / (math.pi * RADIUS_M ** 2), 3),
        "orientation_long_axis_deg": {"median": round(float(np.median(bearings)), 0),
                                      "share_within_20_of_EW": round(float(np.mean(np.abs(bearings - 90) <= 20)), 2),
                                      "share_within_20_of_NS": round(float(np.mean((bearings <= 20) | (bearings >= 160))), 2)},
        "gap_to_nearest_m": {"median": round(float(np.nanmedian(gaps)), 1), "p25": round(float(np.nanpercentile(gaps, 25)), 1),
                             "p75": round(float(np.nanpercentile(gaps, 75)), 1)},
        "shadows_21_may": shades, "surface_temperature": lst, "ndvi": nd, "ground_cover": cover,
        "exposure_index": exposure_index(inside),
    }
    (OUT / "summary_1D.json").write_text(json.dumps(summary, indent=2, default=str))
    src = json.loads((OUT / "sources_1A.json").read_text())
    src.update({
        "osm": {"name": "OpenStreetMap contributors (ODbL): building outlines, roads, coastline", "url": "https://www.openstreetmap.org",
                "accessed": ACCESSED, "used_for": "Site map, orientation, spacing, shadows, distance to coast"},
        "open_buildings": {"name": "Google Open Buildings 2.5D Temporal (2023 layer)", "url": "https://sites.research.google/gr/open-buildings/",
                           "accessed": ACCESSED, "used_for": "Building heights for shadows (oasis/urban_heights.py)"},
        "landsat": {"name": "USGS Landsat 8/9 Collection 2 Level-2 (surface temperature, surface reflectance) via Microsoft Planetary Computer",
                    "url": "https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2", "accessed": ACCESSED,
                    "used_for": "Surface temperature and NDVI"},
        "worldcover": {"name": "ESA WorldCover 2021 v200, 10 m", "url": "https://esa-worldcover.org", "accessed": ACCESSED,
                       "used_for": "Ground surfaces"},
        "exposure": {"name": "OASIS 2.0 heat exposure index (oasis/exposure.py), computed for the circle",
                     "url": "local", "accessed": ACCESSED, "used_for": "1D_07 one-number exposure of the area"},
    })
    (OUT / "sources_1A.json").write_text(json.dumps(src, indent=2))
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
