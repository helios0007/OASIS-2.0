"""Locator maps for the deck, India -> Chennai -> wards, in the ward map's look (docs/deck/ward_map.py).

    .venv\\Scripts\\python.exe docs/deck/locator_maps.py

Sources:
- India and neighbours: Natural Earth 10 m admin 0, India's point of view (ne_10m_admin_0_countries_ind,
  India's official boundary incl. all of J&K and Ladakh), states: ne_10m_admin_1_states_provinces. Public domain.
- Coast round Chennai: Natural Earth 10 m land (public domain) joined with the OSM ward polygons.
- Wards and heat risk classes: as ward_map.py (OSM ward polygons, TNGCC + ICLEI 2026 Tables 8-11).

Writes to outputs/analysis/figures_deck/:
  loc_1_india.png       India, Tamil Nadu shaded, Chennai marked, box = panel 2
  loc_2_chennai.png     the Chennai coast, Greater Chennai Corporation filled, box = panel 3
  loc_3_wards.png       GCC wards by heat risk index, with the sea and the land around
  loc_strip.png         the three side by side with zoom lines
  loc_*_plain.png       the three maps with no text, marks, boxes, legend, scale or north arrow
"""
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
from shapely.geometry import box
from shapely.ops import unary_union

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import ConnectionPatch, Patch, Rectangle  # noqa: E402

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ward_map as wm  # noqa: E402

ROOT = wm.ROOT
GEO = ROOT / "data" / "evidence" / "geo"
OUT = wm.OUT
BG, PANEL, CREAM, MUTED, GRID = wm.BG, wm.PANEL, wm.CREAM, wm.MUTED, wm.GRID

SEA = "#1F2B30"        # cool dark slate: reads as water against the warm deck greys
SEA_TXT = "#5F7B83"
LAND = "#36312C"       # land outside the focus
LAND_EDGE = "#4A443D"
INDIA = "#4C463E"      # India in panel 1
TN = "#E07A3E"         # Tamil Nadu (the deck's "high" terracotta)
GCC = "#E9C46A"        # Greater Chennai Corporation (gold)

INDIA_EXT = (66.0, 99.0, 5.5, 37.8)          # lon0, lon1, lat0, lat1
REGION_EXT = (79.80, 80.55, 12.62, 13.42)
COAST_BBOX = (79.40, 12.30, 80.90, 13.70)    # W S E N, a bit larger than the region


def aspect(ax, lat):
    """Plate carree drawn with the right shape at this latitude."""
    ax.set_aspect(1 / np.cos(np.radians(lat)))


def frame(ax, ext):
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    aspect(ax, (ext[2] + ext[3]) / 2)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_facecolor(SEA)


def sea_label(ax, x, y, text, size=9, rot=0):
    ax.text(x, y, text, color=SEA_TXT, fontsize=size, style="italic", ha="center", va="center",
            rotation=rot, zorder=6)


def countries():
    return gpd.read_file(GEO / "ne_10m_admin_0_countries_ind.zip")


def states():
    s = gpd.read_file(GEO / "ne_10m_admin_1_states_provinces.zip")
    return s[s["adm0_a3"] == "IND"]


def coast_land(gcc):
    """Land round Chennai: Natural Earth 10 m land (coast good to ~1 km) joined with the GCC wards, whose
    OSM edge gives the city's own shoreline."""
    ne = gpd.read_file(GEO / "ne_10m_land.zip").clip(box(*COAST_BBOX)).geometry.union_all()
    # NE's coarse coast lies up to ~1 km off the wards' edge: within the city's latitudes, everything east of
    # the easternmost ward in each 200 m slice is sea
    x0, y0, x1, y1 = gcc.bounds
    cuts = []
    for ya in np.arange(y0, y1, 0.002):
        piece = gcc.intersection(box(x0, ya, x1, ya + 0.002))
        if piece.is_empty:
            continue
        cut = box(piece.bounds[2], ya, COAST_BBOX[2], ya + 0.002)
        strip = ne.intersection(cut)
        # only a thin sliver (< 1.5 km) is NE's error; wider land east of a ward is real land
        if strip.is_empty or strip.bounds[2] - piece.bounds[2] < 0.015:
            cuts.append(cut)
    return unary_union([ne.difference(unary_union(cuts)), gcc])


def india_map(ax, c, st, plain=False):
    frame(ax, INDIA_EXT)
    others = c[c["ADMIN"] != "India"]
    others.plot(ax=ax, color=LAND, edgecolor=LAND_EDGE, linewidth=0.4)
    india = c[c["ADMIN"] == "India"]
    india.plot(ax=ax, color=INDIA, edgecolor="none")
    st.boundary.plot(ax=ax, color=GRID, linewidth=0.35)
    st[st["name"] == "Tamil Nadu"].plot(ax=ax, color=TN, edgecolor="none")
    india.boundary.plot(ax=ax, color=MUTED, linewidth=0.6)
    if plain:
        return None
    lon, lat = wm.SITE
    ax.plot(lon, lat, marker="o", ms=6, color=CREAM, mec=BG, mew=1, zorder=7)
    ax.annotate("Chennai", xy=(lon, lat), xytext=(lon + 3.2, lat - 2.2), color=CREAM, fontsize=10,
                fontweight="bold", arrowprops=dict(arrowstyle="-", color=CREAM, lw=0.8), zorder=7)
    ax.annotate("Tamil Nadu", xy=(77.6, 10.6), xytext=(68.5, 10.0), color=TN, fontsize=9.5, fontweight="bold",
                va="center", arrowprops=dict(arrowstyle="-", color=TN, lw=0.8))
    ax.text(78.8, 22.5, "INDIA", color=CREAM, fontsize=13, fontweight="bold", ha="center", alpha=0.9)
    sea_label(ax, 88.5, 17.0, "Bay of Bengal", 10)
    sea_label(ax, 69.0, 17.0, "Arabian\nSea", 10)
    sea_label(ax, 80.0, 6.4, "Indian Ocean", 9)
    return box_on(ax, REGION_EXT, lw=1.0)


def region_map(ax, land, g, ward, plain=False):
    frame(ax, REGION_EXT)
    gpd.GeoSeries([land]).plot(ax=ax, color=LAND, edgecolor=LAND_EDGE, linewidth=0.5)
    gcc = g.geometry.union_all()
    gpd.GeoSeries([gcc]).plot(ax=ax, color=GCC, edgecolor=BG, linewidth=0.5)
    if plain:
        return None
    ward.boundary.plot(ax=ax, color=BG, linewidth=1.2)
    lon, lat = wm.SITE
    ax.plot(lon, lat, marker="o", ms=5, color=CREAM, mec=BG, mew=1, zorder=7)
    ax.annotate("Greater Chennai\nCorporation", xy=(80.14, 13.10), xytext=(79.84, 13.33), color=CREAM, fontsize=9,
                fontweight="bold", arrowprops=dict(arrowstyle="-", color=CREAM, lw=0.8))
    ax.annotate("stand-in colony", xy=(lon, lat), xytext=(lon + 0.06, lat - 0.14), color=CREAM, fontsize=8.5,
                arrowprops=dict(arrowstyle="-", color=CREAM, lw=0.8))
    sea_label(ax, 80.45, 13.0, "Bay of Bengal", 9.5, rot=-75)
    scale_bar(ax, REGION_EXT, 10)
    x0, y0, x1, y1 = gcc.bounds
    return box_on(ax, (x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02), lw=1.0)


def ward_panel(ax, land, g, n, plain=False):
    x0, y0, x1, y1 = g.total_bounds
    pad = 0.025
    west = 0.0 if plain else 0.10                                    # legend room on the west
    ext = (x0 - pad - west, x1 + pad + 0.035, y0 - pad, y1 + pad)   # a strip of sea on the east
    frame(ax, ext)
    gpd.GeoSeries([land]).plot(ax=ax, color=LAND, edgecolor=LAND_EDGE, linewidth=0.5)
    # GCC area with no ward polygon in OSM (6 wards) in the deck's "no data" grey, under the wards
    for c, colour in zip(wm.CLASSES, wm.COLOURS):
        sub = g[g["heat_risk_index"] == c]
        if len(sub):
            sub.plot(ax=ax, color=colour, edgecolor=PANEL, linewidth=0.4)
    g[g["heat_risk_index"].isna()].plot(ax=ax, color=GRID, edgecolor=PANEL, linewidth=0.4)
    if plain:
        return ext
    wm.draw_site(ax, g[g["ward"] == wm.SITE_WARD])
    sea_label(ax, x1 + 0.02, (y0 + y1) / 2 + 0.05, "Bay of Bengal", 9.5, rot=-80)
    ax.legend(handles=[Patch(color=c, label=f"{k}  ({n.get(k, 0)})") for k, c in zip(wm.CLASSES[::-1], wm.COLOURS[::-1])],
              title="Heat risk index (wards)", loc="lower left", bbox_to_anchor=(0.0, 0.11), frameon=False, fontsize=8.5, title_fontsize=9,
              labelcolor=CREAM).get_title().set_color(MUTED)
    scale_bar(ax, ext, 5)
    return ext


def box_on(ax, ext, lw=1.0):
    r = Rectangle((ext[0], ext[2]), ext[1] - ext[0], ext[3] - ext[2], fill=False, ec=CREAM, lw=lw, zorder=8)
    ax.add_patch(r)
    return ext


def scale_bar(ax, ext, km):
    """km-long bar in the lower left (1 deg lon = 111.32 cos(lat) km)."""
    lat = ext[2] + 0.05 * (ext[3] - ext[2])
    lon = ext[0] + 0.05 * (ext[1] - ext[0])
    dlon = km / (111.32 * np.cos(np.radians(lat)))
    ax.plot([lon, lon + dlon], [lat, lat], color=CREAM, lw=2, solid_capstyle="butt", zorder=8)
    ax.text(lon + dlon / 2, lat + 0.012 * (ext[3] - ext[2]), f"{km} km", color=CREAM, fontsize=8,
            ha="center", va="bottom", zorder=8)


def north(ax):
    ax.annotate("N", xy=(0.95, 0.95), xytext=(0.95, 0.87), xycoords="axes fraction", color=CREAM, fontsize=9,
                ha="center", fontweight="bold", arrowprops=dict(arrowstyle="-|>", color=CREAM, lw=1))


def unlabel(fig):
    for ax in fig.axes:          # geopandas writes CRS axis names after frame() ran
        ax.set_xlabel("")
        ax.set_ylabel("")


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, facecolor=PANEL)
    plt.close(fig)
    print("wrote", OUT / name)


def zoom_lines(fig, a, ext_a, b, ext_b):
    """Lines from the box's right corners on a to the left corners of panel b."""
    for ya, yb in ((ext_a[3], 1), (ext_a[2], 0)):
        fig.add_artist(ConnectionPatch(xyA=(ext_a[1], ya), coordsA=a.transData, xyB=(0, yb), coordsB=b.transAxes,
                                       color=CREAM, lw=0.7, alpha=0.6))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = ["Poppins", "DejaVu Sans"]
    c, st = countries(), states()
    india = c[c["ADMIN"] == "India"]
    g = wm.wards()
    land = coast_land(g.geometry.union_all())
    t = pd.read_csv(wm.EV / "tngcc_2026_gcc_ward_heat_risk.csv")
    t["heat_risk_index"] = t["heat_risk_index"].map(wm.first)
    g = g.merge(t[["ward", "heat_risk_index"]], on="ward", how="left")
    n = t["heat_risk_index"].value_counts()
    ward = g[g["ward"] == wm.SITE_WARD]

    # single panels
    for name, size, fn in (("loc_1_india.png", (6.2, 7.4), lambda ax: india_map(ax, c, st)),
                           ("loc_2_chennai.png", (6.2, 7.4), lambda ax: region_map(ax, land, g, ward)),
                           ("loc_3_wards.png", (6.2, 7.4), lambda ax: ward_panel(ax, land, g, n))):
        fig, ax = plt.subplots(figsize=size, facecolor=PANEL)
        fn(ax)
        north(ax)
        unlabel(fig)
        fig.tight_layout(pad=0.3)
        save(fig, name)

    # plain: the maps only, no text, marks, boxes, legend, scale or north arrow
    for name, fn in (("loc_1_india_plain.png", lambda ax: india_map(ax, c, st, plain=True)),
                     ("loc_2_chennai_plain.png", lambda ax: region_map(ax, land, g, ward, plain=True)),
                     ("loc_3_wards_plain.png", lambda ax: ward_panel(ax, land, g, n, plain=True))):
        fig, ax = plt.subplots(figsize=(6.2, 7.4), facecolor=PANEL)
        fn(ax)
        unlabel(fig)
        fig.tight_layout(pad=0.3)
        save(fig, name)

    # strip: India -> Chennai -> wards
    fig, axs = plt.subplots(1, 3, figsize=(15, 6.4), facecolor=PANEL, gridspec_kw={"width_ratios": [1, 1, 1]})
    box1 = india_map(axs[0], c, st)
    box2 = region_map(axs[1], land, g, ward)
    ward_panel(axs[2], land, g, n)
    for ax, title in zip(axs, ("India", "Chennai", "Wards of Greater Chennai")):
        ax.set_title(title, color=MUTED, fontsize=10, loc="left")
    north(axs[2])
    unlabel(fig)
    fig.tight_layout(pad=0.6, w_pad=3.0)
    zoom_lines(fig, axs[0], box1, axs[1], None)
    zoom_lines(fig, axs[1], box2, axs[2], None)
    save(fig, "loc_strip.png")


if __name__ == "__main__":
    main()
