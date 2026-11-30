"""Street-level heat maps of the stand-in colony for the Review 4 deck: the web tool's SOLWEIG-GPU
run (/api/urban/solweig, oasis/solweig.py) on the 250 m circle, drawn in the same CFD-style look as
the flat's plan field maps (oasis/plan_fields.py: filled jet contours, white ground, scale on the left).

    .venv\\Scripts\\python.exe scripts/analysis/p1e_street_heat.py

Weather: the airport case (recorded 2024 heatwave week, average day, sun of 4 May). Writes
outputs/analysis/figures_street/*.png and outputs/analysis/summary_1E.json.
"""
import hashlib
import json
import sys
import textwrap
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import rasterio  # noqa: E402
from matplotlib import colors  # noqa: E402

from oasis import scenario, solweig, urban_heights  # noqa: E402

SITE = {"lat": 12.9329, "lon": 80.2414}     # stand-in colony (p1d_site.py)
RADIUS_M = 250
WEATHER = "airport"
EXTREME_C = 46.0                             # UTCI extreme heat stress (Broede et al. 2012)
VERY_STRONG_C = 38.0
OUT = ROOT / "outputs" / "analysis" / "figures_street"
SUMMARY = ROOT / "outputs" / "analysis" / "summary_1E.json"


def folder_for(epw):
    """The SOLWEIG cache folder, named as oasis/solweig.run names it."""
    tag = hashlib.sha1(json.dumps([round(SITE["lat"], 5), round(SITE["lon"], 5), RADIUS_M, None, str(epw),
                                   int(Path(epw).stat().st_mtime), solweig.VERSION]).encode()).hexdigest()[:12]
    return solweig.OUT / tag


def read(pattern, folder):
    f = sorted(folder.glob(pattern))[0]
    with rasterio.open(f) as src:
        return src.read().astype(np.float32)


def _map(ax, Z, building, trees, lv, cmap, norm, lo, hi, fs=8):
    """The zone map: filled contours, buildings, trees, the analysis circle, north arrow and scale."""
    n = Z.shape[0]
    half = n * solweig.CELL_M / 2
    xs = (np.arange(n) + 0.5) * solweig.CELL_M - half
    X, Y = np.meshgrid(xs, -xs)
    ax.contourf(X, Y, np.clip(np.ma.masked_invalid(Z), lo, hi), levels=lv, cmap=cmap, norm=norm)
    ax.contourf(X, Y, building.astype(float), levels=[0.5, 1.5], colors=["#3a3a3a"])
    ax.contour(X, Y, building.astype(float), levels=[0.5], colors="black", linewidths=0.4)
    ty, tx = np.nonzero(trees)
    ax.scatter(X[ty, tx], Y[ty, tx], s=0.6, c="#0a5d2a", marker="s", lw=0)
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


def draw(Z, building, trees, title, sub, label, unit, lo, hi, levels, out, line=None, line_label=None, note="", fmt="{:.0f}"):
    """Two PNGs: the full figure (title, scale on the left, note) and a compact one for slide panels
    (map + horizontal scale, <out>_c.png)."""
    lv = np.linspace(lo, hi, levels)
    cmap = plt.get_cmap("jet", levels - 1)
    norm = colors.BoundaryNorm(lv, cmap.N)
    labels = [fmt.format(v) for v in lv]
    if np.nanmax(Z) > hi + 1e-6:
        labels[-1] = "≥ " + labels[-1]
    OUT.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(7.4, 6.4), dpi=170)
    L = 0.2
    _map(fig.add_axes([L, 0.07, 0.78, 0.82]), Z, building, trees, lv, cmap, norm, lo, hi)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.05, 0.25, 0.03, 0.55]), ticks=lv)
    cb.ax.set_yticklabels(labels, fontsize=7)
    if line is not None:
        cb.ax.axhline(line, color="black", lw=2)
        cb.ax.text(-0.4, line, line_label, transform=cb.ax.get_yaxis_transform(), ha="right", va="center", fontsize=6, rotation=90)
    fig.text(0.03, 0.85, label, fontsize=9)
    fig.text(0.03, 0.20, unit, fontsize=8)
    fig.text(L, 0.955, title, fontsize=10, weight="bold")
    fig.text(L, 0.925, sub, fontsize=7, color="#444")
    fig.text(L, 0.01, "\n".join(textwrap.wrap(note, 125)), fontsize=6, color="#666")
    fig.savefig(OUT / f"{out}.png", facecolor="white")
    plt.close(fig)

    fig = plt.figure(figsize=(5.0, 5.75), dpi=200)
    _map(fig.add_axes([0.01, 0.15, 0.98, 0.84]), Z, building, trees, lv, cmap, norm, lo, hi, fs=10)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.08, 0.075, 0.84, 0.03]),
                      ticks=lv[::2], orientation="horizontal")
    cb.ax.set_xticklabels(labels[::2], fontsize=9)
    if line is not None:
        cb.ax.axvline(line, color="black", lw=2.5)
    fig.text(0.5, 0.01, f"{label.replace(chr(10), ' ')}, {unit}" + (f"   (black line: {line_label})" if line is not None else ""),
             ha="center", fontsize=9)
    fig.savefig(OUT / f"{out}_c.png", facecolor="white")
    plt.close(fig)


LC_COLOURS = {1: ("#c9c3b8", "paved"), 5: ("#b9d98c", "grass"), 6: ("#e8d3a3", "bare soil"), 7: ("#9cc8e8", "water")}


def draw_site(dsm, building, trees, lc, circle):
    """The colony as SOLWEIG reads it: buildings coloured by height on the land cover, trees green
    (compact panel, site_c.png, and full figure, site.png)."""
    n = dsm.shape[0]
    half = n * solweig.CELL_M / 2
    xs = (np.arange(n) + 0.5) * solweig.CELL_M - half
    X, Y = np.meshgrid(xs, -xs)
    lv = np.arange(0, 33, 3)
    cmap = plt.get_cmap("jet", len(lv) - 1)
    norm = colors.BoundaryNorm(lv, cmap.N)
    ground = np.full(lc.shape + (3,), 1.0)
    for k, (c, _) in LC_COLOURS.items():
        ground[lc == k] = colors.to_rgb(c)
    ground[~circle] = 0.5 + 0.5 * ground[~circle]          # fade outside the circle
    for out, size, fs in (("site", (7.4, 6.4), 8), ("site_c", (5.0, 5.75), 10)):
        fig = plt.figure(figsize=size, dpi=200 if out.endswith("_c") else 170)
        ax = fig.add_axes([0.01, 0.15, 0.98, 0.84] if out.endswith("_c") else [0.2, 0.07, 0.78, 0.82])
        ax.imshow(ground, extent=(xs[0] - 1, xs[-1] + 1, xs[0] - 1, xs[-1] + 1), origin="upper", interpolation="nearest")
        H = np.ma.masked_where(~building, np.clip(dsm, 0, lv[-1] - 0.01))
        ax.pcolormesh(X, Y, H, cmap=cmap, norm=norm, shading="auto")
        ax.contour(X, Y, building.astype(float), levels=[0.5], colors="black", linewidths=0.4)
        ty, tx = np.nonzero(trees)
        ax.scatter(X[ty, tx], Y[ty, tx], s=1.2, c="#0a5d2a", marker="s", lw=0)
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
        if out.endswith("_c"):
            cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.08, 0.075, 0.5, 0.03]),
                              ticks=lv[::2], orientation="horizontal")
            cb.ax.tick_params(labelsize=9)
            fig.text(0.33, 0.01, "Building height, m", ha="center", fontsize=9)
            for i, (c, name) in enumerate(list(v_ for k_, v_ in LC_COLOURS.items() if k_ in (1, 5, 6)) + [("#0a5d2a", "trees")]):
                fig.patches.append(plt.Rectangle((0.64 + (i % 2) * 0.17, 0.085 - (i // 2) * 0.045), 0.025, 0.025,
                                                 transform=fig.transFigure, fc=c, ec="#555", lw=0.4))
                fig.text(0.67 + (i % 2) * 0.17, 0.097 - (i // 2) * 0.045, name, fontsize=8.5, va="center")
        else:
            cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([0.05, 0.25, 0.03, 0.55]), ticks=lv)
            cb.ax.tick_params(labelsize=7)
            fig.text(0.03, 0.85, "Building\nheight", fontsize=9)
            fig.text(0.03, 0.20, "m", fontsize=8)
            fig.text(0.2, 0.955, "The colony as the street-heat model reads it", fontsize=10, weight="bold")
            fig.text(0.2, 0.925, "Google Open Buildings 2.5D heights, Meta/WRI tree canopy, ESA WorldCover 2021 ground; 2 m cells",
                     fontsize=7, color="#444")
        fig.savefig(OUT / f"{out}.png", facecolor="white")
        plt.close(fig)


def main():
    epw = scenario.weather_file(WEATHER)
    r = solweig.run(SITE["lat"], SITE["lon"], RADIUS_M, None, epw, WEATHER)     # cached after the first run
    folder = folder_for(epw)
    utci = read("output_folder/**/UTCI_*.tif", folder)
    tmrt = read("output_folder/**/TMRT_*.tif", folder)
    wind = read("output_folder/**/Wind_*.tif", folder)
    with rasterio.open(folder / "Building_DSM.tif") as s:
        dsm = s.read(1)
    with rasterio.open(folder / "Trees.tif") as s:
        trees = s.read(1) > 0
    n = r["rows"]
    building = dsm[:n, :n] >= solweig.MIN_BUILDING_M
    trees = trees[:n, :n] & ~building
    keep = urban_heights.grid_area(n, solweig.CELL_M, RADIUS_M, None) & ~building
    utci, tmrt, wind = (a[:, :n, :n].copy() for a in (utci, tmrt, wind))
    for a in (utci, tmrt, wind):
        a[:, ~keep] = np.nan
    met = r["summary"]
    air = solweig.met_file(epw, folder / "met_check.txt")["t"]

    note = ("SOLWEIG-GPU 2.0.1, 2 m cells, standing person; average day of the recorded 1–7 May 2024 week (airport air), "
            "sun of 4 May; buildings grey, trees green; dashed: 250 m analysis circle")
    for h in (9, 12, 15, 18, 21):
        draw(utci[h], building, trees, "Felt heat on the street (UTCI)",
             f"{h:02d}:00   air {air[h]:.1f} °C, station wind {met['station_wind_by_hour'][h]:.1f} m/s   street mean {met['mean_utci_by_hour'][h]:.1f} °C",
             "Felt heat\n(UTCI)", "°C", 30, 54, 13, f"utci_{h:02d}", line=EXTREME_C, line_label="46 extreme", note=note)
    draw(tmrt[12], building, trees, "Radiant heat on the street (mean radiant temperature)",
         f"12:00   air {air[12]:.1f} °C   street mean {met['mean_tmrt_by_hour'][12]:.1f} °C", "Radiant\ntemperature", "°C",
         30, 75, 16, "tmrt_12", note=note)
    draw(wind[15], building, trees, "Wind on the street",
         f"15:00   station {met['station_wind_by_hour'][15]:.1f} m/s at 10 m (open airport)   street mean {met['mean_wind_by_hour'][15]:.2f} m/s",
         "Wind speed", "m/s", 0, 4, 17, "wind_15",
         note="SOLWEIG-GPU directional wind coefficients (wakes of buildings and trees), "
              "z0 0.03 m reference; screening, not CFD", fmt="{:.2f}")
    hrs = np.where(keep, np.sum(utci >= EXTREME_C, axis=0), np.nan).astype(float)
    draw(hrs, building, trees, "Hours of extreme felt heat on the street",
         f"Hours of the average heatwave day with UTCI ≥ {EXTREME_C:.0f} °C   street median {np.nanmedian(hrs):.0f} h",
         "Hours of\nextreme heat", "h of 24", 0, 12, 13, "extreme_hours", note=note)

    # the site as SOLWEIG reads it: building heights, land cover, trees, sky view
    svf = read("processed_inputs/SVF/SkyViewFactor_*.tif", folder)[0][:n, :n]
    with rasterio.open(folder / "Landcover.tif") as s:
        lc = s.read(1)[:n, :n]
    circle = urban_heights.grid_area(n, solweig.CELL_M, RADIUS_M, None)
    draw(np.where(keep, svf, np.nan), building, trees, "Sky view from the street",
         "Share of the sky a person sees: 1 = open ground, low = narrow gaps between blocks", "Sky view\nfactor", "0–1",
         0.2, 1.0, 17, "svf", note=note, fmt="{:.2f}")
    draw_site(dsm[:n, :n], building, trees, lc, circle)
    v = hrs[keep]
    sv = svf[keep]
    terc = np.percentile(sv, [33.3, 66.7])
    u12 = utci[12][keep]
    shade = (tmrt[12] < np.nanpercentile(tmrt[12], 20))[keep]
    out = {
        "weather": WEATHER, "radius_m": RADIUS_M, "cells": int(keep.sum()), "date": solweig.DATE,
        "hottest_hour": met["hottest_hour"], "mean_utci_by_hour": met["mean_utci_by_hour"],
        "mean_tmrt_by_hour": met["mean_tmrt_by_hour"], "mean_wind_by_hour": met["mean_wind_by_hour"],
        "air_by_hour": [round(float(a), 1) for a in air],
        "utci_12": {"mean": round(float(np.mean(u12)), 1), "p10": round(float(np.percentile(u12, 10)), 1),
                    "p90": round(float(np.percentile(u12, 90)), 1),
                    "share_extreme": round(float((u12 >= EXTREME_C).mean()), 3),
                    "shade_mean": round(float(u12[shade].mean()), 1), "sun_mean": round(float(u12[~shade].mean()), 1)},
        "tmrt_12": {"mean": round(float(np.nanmean(tmrt[12])), 1), "p10": round(float(np.nanpercentile(tmrt[12], 10)), 1),
                    "p90": round(float(np.nanpercentile(tmrt[12], 90)), 1)},
        "utci_21": {"mean": round(float(np.nanmean(utci[21])), 1), "share_very_strong": round(float((utci[21][keep] >= VERY_STRONG_C).mean()), 3)},
        "extreme_hours": {"median": float(np.median(v)), "p10": float(np.percentile(v, 10)), "p90": float(np.percentile(v, 90)),
                          "max": float(v.max()), "min": float(v.min())},
        "wind_15": {"station": met["station_wind_by_hour"][15], "mean": round(float(np.nanmean(wind[15])), 2),
                    "share_below_1": round(float((wind[15][keep] < 1).mean()), 3)},
        "site": {"building_share": round(float(building[circle].mean()), 3), "tree_share": round(float(trees[circle].mean()), 4),
                 "building_cell_height_median_m": round(float(np.median(dsm[:n, :n][building & circle])), 1),
                 "paved_share_open": round(float((lc[keep] == 1).mean()), 3),
                 "svf_median": round(float(np.median(sv)), 2),
                 "extreme_hours_by_svf": {"narrow (lowest third)": round(float(v[sv <= terc[0]].mean()), 1),
                                          "middle third": round(float(v[(sv > terc[0]) & (sv <= terc[1])].mean()), 1),
                                          "open (highest third)": round(float(v[sv > terc[1]].mean()), 1)},
                 "svf_terciles": [round(float(t_), 2) for t_ in terc]},
        "inputs": r["inputs"], "model": r["model"],
    }
    SUMMARY.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("inputs",)}, indent=1))


if __name__ == "__main__":
    main()
