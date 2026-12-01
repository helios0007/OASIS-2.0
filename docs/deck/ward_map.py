"""Chennai ward heat risk map for the Review 4 deck (slide after "Heat is now a disaster in Tamil Nadu").

Ward classes: TNGCC + ICLEI South Asia (Feb 2026), Urban Cooling Guidelines, Tables 8-11
(data/evidence/tngcc_2026_gcc_ward_heat_risk.csv). Ward boundaries: OpenStreetMap (boundary=administrative,
admin_level 10, names "Ward<n>"), cached in data/evidence/gcc_wards_osm.geojson. OSM numbering is the 2022
200-ward GCC map; check it against GCC's own ward map before quoting a ward number.

    .venv\\Scripts\\python.exe docs/deck/ward_map.py

Writes outputs/analysis/figures_deck/ward_heat_risk.png (deck dark palette), ward_vulnerability.png,
and docs/deck/ward_map.json (counts, read by review4_build.py).
"""
import json
import re
from pathlib import Path

import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "data" / "evidence"
CACHE = EV / "gcc_wards_osm.geojson"
OUT = ROOT / "outputs" / "analysis" / "figures_deck"
SITE = (80.2414, 12.9329)            # stand-in colony (oasis/urban.py PLACES[0])
SITE_WARD = 194

# deck palette (review4_build.py)
BG, PANEL, CREAM, MUTED, GRID = "#201E1C", "#2A2724", "#F1E8D2", "#A39A88", "#3D3833"
CLASSES = ["very low", "low", "medium", "high", "very high"]
COLOURS = ["#3E6B57", "#8A9A6A", "#E9C46A", "#E07A3E", "#C8452D"]   # green -> gold -> terracotta


def wards():
    """GCC ward polygons from OSM, cached."""
    if CACHE.exists():
        return gpd.read_file(CACHE)
    import osmnx as ox
    g = ox.features_from_place("Chennai, Tamil Nadu, India", {"boundary": "administrative", "admin_level": "10"})
    g = g[g.geometry.type.isin(["Polygon", "MultiPolygon"])].reset_index()
    # only "Ward <n>" polygons: OSM also tags the 15 zones ("Zone 15 Sholinganallur") at this level
    g["ward"] = g["name"].astype(str).str.extract(r"^\s*Ward\s*(\d+)\s*$")[0].astype(float)
    g = g.dropna(subset=["ward"])
    g["ward"] = g["ward"].astype(int)
    g = g[(g["ward"] >= 1) & (g["ward"] <= 200)].dissolve(by="ward").reset_index()[["ward", "name", "geometry"]]
    g.to_file(CACHE, driver="GeoJSON")
    return g


def first(v):
    """'a/b' (the source lists the ward in two classes) -> the higher class; NaN stays NaN."""
    if not isinstance(v, str) or not v:
        return None
    parts = [p.strip() for p in v.split("/")]
    return max(parts, key=CLASSES.index)


def draw(g, col, title, fname, n, mark=True):
    """n: class counts over all 200 wards (the report's tables), not only the wards OSM maps."""
    fig, ax = plt.subplots(figsize=(6.2, 7.4), facecolor=PANEL)
    ax.set_facecolor(PANEL)
    for c, colour in zip(CLASSES, COLOURS):
        sub = g[g[col] == c]
        if len(sub):
            sub.plot(ax=ax, color=colour, edgecolor=PANEL, linewidth=0.4)
    g[g[col].isna()].plot(ax=ax, color=GRID, edgecolor=PANEL, linewidth=0.4)
    w = g[g["ward"] == SITE_WARD]
    if mark:
        draw_site(ax, w)
    _finish(fig, ax, g, col, title, fname, n)


def draw_site(ax, w):
    """Outline the stand-in colony's ward and label it."""
    w.boundary.plot(ax=ax, color=CREAM, linewidth=1.6)
    ax.plot(*SITE, marker="o", ms=6, color=CREAM, mec=BG, mew=1)
    cx, cy = w.geometry.iloc[0].centroid.x, w.geometry.iloc[0].centroid.y
    ax.annotate(f"Ward {SITE_WARD}\nstand-in colony", xy=SITE, xytext=(cx + 0.045, cy - 0.01), color=CREAM,
                fontsize=9, fontweight="bold", arrowprops=dict(arrowstyle="-", color=CREAM, lw=0.8))


def _finish(fig, ax, g, col, title, fname, n):
    ax.legend(handles=[Patch(color=c, label=f"{k}  ({n.get(k, 0)})") for k, c in zip(CLASSES[::-1], COLOURS[::-1])],
              title=title, loc="upper left", frameon=False, fontsize=8.5, title_fontsize=9,
              labelcolor=CREAM).get_title().set_color(MUTED)
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / fname, dpi=220, facecolor=PANEL)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = ["Poppins", "DejaVu Sans"]
    g = wards()
    t = pd.read_csv(EV / "tngcc_2026_gcc_ward_heat_risk.csv")
    for c in ["hazard_lst", "exposure", "vulnerability", "heat_risk_index"]:
        t[c] = t[c].map(first)
    g = g.merge(t, on="ward", how="left")
    missing = sorted(set(range(1, 201)) - set(g["ward"]))
    draw(g, "heat_risk_index", "Heat risk index (wards)", "ward_heat_risk.png", t["heat_risk_index"].value_counts())
    draw(g, "heat_risk_index", "Heat risk index (wards)", "ward_heat_risk_plain.png", t["heat_risk_index"].value_counts(), mark=False)
    draw(g, "vulnerability", "Vulnerability (wards)", "ward_vulnerability.png", t["vulnerability"].value_counts())
    draw(g, "vulnerability", "Vulnerability (wards)", "ward_vulnerability_plain.png", t["vulnerability"].value_counts(), mark=False)
    site = t[t["ward"] == SITE_WARD].iloc[0].to_dict()
    out = {"wards_mapped": int(g["heat_risk_index"].notna().sum()), "wards_missing_in_osm": missing,
           "hri_counts": {k: int((t["heat_risk_index"] == k).sum()) for k in CLASSES},
           "vulnerability_counts": {k: int((t["vulnerability"] == k).sum()) for k in CLASSES},
           "site_ward": SITE_WARD, "site": site}
    (ROOT / "docs/deck/ward_map.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
