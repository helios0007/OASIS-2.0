"""Ground maps of the stand-in colony in the street-heat look (p1e_street_heat.py): white ground,
banded colour scale, buildings from the SOLWEIG run's 2 m grid, the 250 m circle, north arrow, 50 m bar.

    1. Land surface temperature: the clearest Landsat 8/9 pass Apr-May 2024 (oasis/urban_env.py),
       30 m pixels (thermal band sensed at 100 m) smoothed onto the 2 m grid. Roofs are kept (Landsat sees them);
       buildings are drawn as outlines only.
    2. Green cover (NDVI) from the same pass, red + near-infrared, 30 m, smoothed the same way.
    3. Ground surfaces as SOLWEIG reads them: ESA WorldCover 2021 + Meta/WRI 1 m tree canopy, 2 m cells.

Smoothing makes the map readable; it adds no detail finer than the satellite pixel (30 m, 100 m for heat).
Run after p1d_site.py (caches the Landsat pass) and p1e_street_heat.py (the SOLWEIG run):

    .venv\\Scripts\\python.exe scripts/analysis/p1e_ground_maps.py

Writes outputs/analysis/figures_street/{lst,ndvi,ground}.png and *_c.png (compact slide panels),
and outputs/analysis/summary_1E_ground.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import rasterio  # noqa: E402
from matplotlib import colors  # noqa: E402
from scipy.interpolate import RegularGridInterpolator  # noqa: E402

from oasis import scenario, solweig, urban_env, urban_heights  # noqa: E402
from scripts.analysis.p1e_street_heat import (LC_COLOURS, OUT, RADIUS_M, SITE, WEATHER,  # noqa: E402
                                              folder_for)

TAB = ROOT / "outputs" / "analysis" / "tables"
SUMMARY = ROOT / "outputs" / "analysis" / "summary_1E_ground.json"
GREEN_NDVI = 0.3                         # "green plants" threshold used on slide 1D_05
TREE = "#0a5d2a"


def grid_xy(n):
    """Cell centres of the SOLWEIG grid in metres east / north of the site point (rows run north to south)."""
    xs = (np.arange(n) + 0.5) * solweig.CELL_M - n * solweig.CELL_M / 2
    return np.meshgrid(xs, -xs)


def to_grid(values, corners, X, Y):
    """Landsat pixels (rows north to south) onto the 2 m grid by linear interpolation between pixel centres."""
    kx, ky = 111_320 * math.cos(math.radians(SITE["lat"])), 110_540
    lons, lats = [c[0] for c in corners], [c[1] for c in corners]
    x0, x1 = (min(lons) - SITE["lon"]) * kx, (max(lons) - SITE["lon"]) * kx
    y0, y1 = (min(lats) - SITE["lat"]) * ky, (max(lats) - SITE["lat"]) * ky
    rows, cols = values.shape
    px, py = (x1 - x0) / cols, (y1 - y0) / rows
    xc = x0 + (np.arange(cols) + 0.5) * px
    yc = y0 + (np.arange(rows) + 0.5) * py           # south to north
    f = RegularGridInterpolator((yc, xc), values[::-1], bounds_error=False, fill_value=None)
    return f(np.stack([Y.ravel(), X.ravel()], axis=1)).reshape(X.shape)


def frame(ax, fs):
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(RADIUS_M * np.cos(t), RADIUS_M * np.sin(t), color="black", lw=0.8, ls="--")
    r = RADIUS_M + 8
    ax.set_xlim(-r, r)
    ax.set_ylim(-r, r)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.annotate("N", xy=(r - 15, -r + 45), xytext=(r - 15, -r + 12), ha="center", fontsize=fs,
                arrowprops=dict(arrowstyle="->", lw=0.9))
    ax.plot([-r + 5, -r + 55], [-r + 6] * 2, color="k", lw=1.4)
    ax.text(-r + 30, -r + 10, "50 m", ha="center", va="bottom", fontsize=fs - 1)


def draw(Z, X, Y, building, title, sub, label, unit, lv, cmap_name, out, note, fmt="{:.0f}", line=None, line_label=None):
    """Full figure (<out>.png) and compact slide panel (<out>_c.png), as p1e_street_heat.draw."""
    cmap = plt.get_cmap(cmap_name, len(lv) - 1)
    norm = colors.BoundaryNorm(lv, cmap.N)
    labels = [fmt.format(v) for v in lv]
    if np.nanmax(Z) > lv[-1] + 1e-6:
        labels[-1] = "≥ " + labels[-1]
    if np.nanmin(Z) < lv[0] - 1e-6:
        labels[0] = "≤ " + labels[0]
    Zc = np.clip(np.ma.masked_invalid(Z), lv[0], lv[-1])

    def body(ax, fs):
        ax.contourf(X, Y, Zc, levels=lv, cmap=cmap, norm=norm)
        ax.contour(X, Y, building.astype(float), levels=[0.5], colors="black", linewidths=0.45)
        frame(ax, fs)

    fig = plt.figure(figsize=(7.4, 6.4), dpi=170)
    L = 0.2
    body(fig.add_axes([L, 0.07, 0.78, 0.82]), 8)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.05, 0.25, 0.03, 0.55]), ticks=lv)
    cb.ax.set_yticklabels(labels, fontsize=7)
    if line is not None:
        cb.ax.axhline(line, color="black", lw=2)
    fig.text(0.03, 0.85, label, fontsize=9)
    fig.text(0.03, 0.20, unit, fontsize=8)
    fig.text(L, 0.955, title, fontsize=10, weight="bold")
    fig.text(L, 0.925, sub, fontsize=7, color="#444")
    fig.text(L, 0.01, note, fontsize=6, color="#666", wrap=True)
    fig.savefig(OUT / f"{out}.png", facecolor="white")
    plt.close(fig)

    fig = plt.figure(figsize=(5.0, 5.75), dpi=200)
    body(fig.add_axes([0.01, 0.15, 0.98, 0.84]), 10)
    step = 2 if len(lv) > 9 else 1
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.08, 0.075, 0.84, 0.03]),
                      ticks=lv[::step], orientation="horizontal")
    cb.ax.set_xticklabels(labels[::step], fontsize=9)
    if line is not None:
        cb.ax.axvline(line, color="black", lw=2.5)
    fig.text(0.5, 0.01, f"{label.replace(chr(10), ' ')}, {unit}" + (f"   (black line: {line_label})" if line_label else ""),
             ha="center", fontsize=9)
    fig.savefig(OUT / f"{out}_c.png", facecolor="white")
    plt.close(fig)


def pct(v):
    return f"{v:.0%}" if v >= 0.01 else f"{v:.1%}"


def draw_ground(lc, building, trees, circle, X, Y, shares):
    """Ground surfaces as SOLWEIG reads them: land cover classes, trees, buildings grey."""
    ground = np.full(lc.shape + (3,), 1.0)
    for k, (c, _) in LC_COLOURS.items():
        ground[lc == k] = colors.to_rgb(c)
    ground[trees] = colors.to_rgb(TREE)
    ground[building] = colors.to_rgb("#3a3a3a")
    ground[~circle] = 0.45 + 0.55 * ground[~circle]          # fade outside the circle
    ext = (X[0, 0] - 1, X[0, -1] + 1, Y[-1, 0] - 1, Y[0, 0] + 1)
    keys = [("#3a3a3a", "buildings", "building")] + [(c, n, n) for k, (c, n) in LC_COLOURS.items() if k in (1, 5, 6, 7)] \
        + [(TREE, "trees", "trees")]
    keys = [k for k in keys if shares.get(k[2], 0) >= 0.001]
    for out, size, fs in (("ground", (7.4, 6.4), 8), ("ground_c", (5.0, 5.75), 10)):
        compact = out.endswith("_c")
        fig = plt.figure(figsize=size, dpi=200 if compact else 170)
        ax = fig.add_axes([0.01, 0.15, 0.98, 0.84] if compact else [0.2, 0.07, 0.78, 0.82])
        ax.imshow(ground, extent=ext, origin="upper", interpolation="nearest")
        ax.contour(X, Y, building.astype(float), levels=[0.5], colors="black", linewidths=0.4)
        frame(ax, fs)
        for i, (c, name, key) in enumerate(keys):
            if compact:
                x, y = 0.06 + (i % 3) * 0.31, 0.095 - (i // 3) * 0.05
            else:
                x, y = 0.03, 0.80 - i * 0.05
            fig.patches.append(plt.Rectangle((x, y - 0.012), 0.025, 0.025, transform=fig.transFigure, fc=c, ec="#555", lw=0.4))
            fig.text(x + 0.035, y, f"{name} {pct(shares[key])}", fontsize=8.5 if compact else 8, va="center")
        if not compact:
            fig.text(0.03, 0.85, "Share of\nthe circle", fontsize=9)
            fig.text(0.2, 0.955, "Ground surfaces in the 250 m circle", fontsize=10, weight="bold")
            fig.text(0.2, 0.925, "ESA WorldCover 2021 (10 m) ground, Meta/WRI 1 m tree canopy, Open Buildings outlines; 2 m cells",
                     fontsize=7, color="#444")
        fig.savefig(OUT / f"{out}.png", facecolor="white")
        plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    folder = folder_for(scenario.weather_file(WEATHER))
    with rasterio.open(folder / "Building_DSM.tif") as s:
        dsm = s.read(1)
    with rasterio.open(folder / "Trees.tif") as s:
        trees = s.read(1) > 0
    with rasterio.open(folder / "Landcover.tif") as s:
        lc = s.read(1)
    n = min(dsm.shape[0], dsm.shape[1])
    dsm, trees, lc = dsm[:n, :n], trees[:n, :n], lc[:n, :n]
    building = dsm >= solweig.MIN_BUILDING_M
    trees = trees & ~building
    circle = urban_heights.grid_area(n, solweig.CELL_M, RADIUS_M, None)
    X, Y = grid_xy(n)

    # 1. land surface temperature (roofs included)
    s = urban_env.surface_temp(SITE["lat"], SITE["lon"], RADIUS_M)
    lst = np.array([[np.nan if v is None else v for v in row] for row in s["temp_c"]], float)
    lst = np.where(np.isnan(lst), np.nanmean(lst), lst)          # cloud gaps (none in the circle) for interpolation only
    L = np.where(circle, to_grid(lst, s["corners"], X, Y), np.nan)
    lo, hi = math.floor(np.nanpercentile(L, 1)), math.ceil(np.nanpercentile(L, 99))
    sat = (f"Landsat 8/9 Collection 2 Level-2 (USGS), scene {s['scene']}, via Microsoft Planetary Computer; "
           "30 m pixels (heat sensed at 100 m) smoothed onto 2 m for reading, no finer detail; outlines: Open Buildings")
    draw(L, X, Y, building, "Ground and roof surface temperature",
         f"{s['date']} at {s['local_time']}, clearest pass of April–May 2024   circle mean {s['mean_c']} °C",
         "Surface\ntemperature", "°C", np.arange(lo, hi + 0.01, 0.5), "jet", "lst", sat, fmt="{:.0f}")

    # 2. green cover (NDVI)
    nd = json.loads((TAB / f"1D_ndvi_cache_{SITE['lat']:.4f}_{SITE['lon']:.4f}.json").read_text())
    v = np.array(nd["ndvi"], float)
    v = np.where(np.isnan(v), 0.0, v)
    N = np.where(circle, to_grid(v, nd["corners"], X, Y), np.nan)
    draw(N, X, Y, building, "Green cover (NDVI)",
         f"{nd['date']}   circle mean {np.nanmean(N):.2f}   {np.nanmean(N[circle] >= GREEN_NDVI):.0%} above {GREEN_NDVI} (green plants)",
         "Green cover\n(NDVI)", "0–1", np.round(np.arange(0, 0.61, 0.05), 2), "BrBG", "ndvi",
         sat.replace("Level-2", "Level-2 surface reflectance, red + near-infrared,"), fmt="{:.1f}",
         line=GREEN_NDVI, line_label=f"{GREEN_NDVI}+ = green plants")

    # 3. ground surfaces as SOLWEIG reads them
    cells = circle.sum()
    open_ = circle & ~building
    shares = {"building": float((circle & building).sum() / cells), "trees": float((open_ & trees).sum() / cells)}
    for k, (_, name) in LC_COLOURS.items():
        shares[name] = float((open_ & ~trees & (lc == k)).sum() / cells)
    draw_ground(lc, building, trees, circle, X, Y, shares)

    out = {"lst": {k: s[k] for k in ("date", "local_time", "mean_c", "min_c", "max_c", "scene")},
           "ndvi": {"date": nd["date"], "mean": round(float(np.nanmean(N)), 2),
                    "share_green": round(float(np.nanmean(N[circle] >= GREEN_NDVI)), 3)},
           "ground_shares": {k: round(v_, 3) for k, v_ in shares.items()}}
    SUMMARY.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
