"""Part 3A: geometry and dimensions of the case block, read from its Rhino model.

The case block: a TNUHDB tenement block, G+3, 6 flats a floor (its name is not used in outputs).
The model (data/layouts/, block file) was drawn from the TNUHDB plate (unit plan 3700 x 7200 mm,
room labels) and two photos; values the plate does not give were assumed when it was drawn
(data/typologies/, "assumed"). Every value below carries one of:
    FROM DRAWING   on the plate (overall sizes, room labels)
    FROM MODEL     scaled off the plate into the model (room rectangles, opening widths)
    ASSUMED        not on the plate or photos; needs the user's confirmation

Reads the OASIS:: layers (plan curves the energy model uses) with oasis/read_layout_3dm.py and
the Detail:: layers (slabs, floors, balconies) for heights.

Outputs: outputs/analysis/unit.json (draft, "confirmed": false),
         tables/3A_rooms.csv, 3A_openings.csv, figures/3A_01_unit_plan.png, 3A_02_block_plan.png

    python scripts/analysis/p3a_geometry.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import json
import shutil
from collections import defaultdict

import matplotlib.pyplot as plt
import pandas as pd
import rhino3dm
from matplotlib.patches import Rectangle

import config
from oasis import climate_plots as cp
from oasis.build_layout import DOOR_HEIGHT_M, OPENING_KINDS
from oasis.read_layout_3dm import block_context, extract_unit, list_units, read_layout_3dm
from scripts.analysis.p1a_longterm import THEME, FIG, OUT, TAB, save, source_line

BLOCK = config.ROOT / "data" / "layouts" / "sengulam_block.3dm"      # file name kept; not printed
WORK = OUT / "tmp_3a"
NAME = "Case block: TNUHDB tenement, G+3, 6 flats a floor"
SIDE_AZ = {"north": 0, "east": 90, "south": 180, "west": 270}
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
ROOM_COL = {"bedroom": "#d68c5a", "living": "#e2d6be", "kitchen": "#becdaa", "toilet": "#96aaaf", "other": "#c8c8c8"}
OPEN_COL = {"window": cp.S(1), "ventilator": cp.S(4), "balcony_door": cp.S(2), "entrance": "#3f3f46"}
OPEN_NAME = {"window": "window", "ventilator": "ventilator", "balcony_door": "door to balcony", "entrance": "entrance door"}


def facade(side, north_axis):
    az = (SIDE_AZ[side] + north_axis) % 360
    return COMPASS[int((az + 22.5) // 45) % 8], az


def detail_boxes():
    """Bounding boxes of the Detail:: objects, by layer (metres)."""
    m = rhino3dm.File3dm.Read(str(BLOCK))
    layer = {i: l.FullPath for i, l in enumerate(m.Layers)}
    out = defaultdict(list)
    for o in m.Objects:
        lp = layer[o.Attributes.LayerIndex]
        if lp.startswith("Detail::") and not isinstance(o.Geometry, rhino3dm.Text):
            b = o.Geometry.GetBoundingBox()
            out[lp].append(tuple(round(v, 3) for v in (b.Min.X, b.Min.Y, b.Min.Z, b.Max.X, b.Max.Y, b.Max.Z)))
    return out


def heights(det):
    """Floor levels, slab, room height and plinth from the floor and slab solids."""
    floors = sorted({b[2] for lp, bs in det.items() if lp.startswith("Detail::floors::") for b in bs})
    ff = round(floors[1] - floors[0], 3)
    slab = round(min(b[5] - b[2] for b in det["Detail::slabs"] if b[2] > 1), 3)
    plinth = round(floors[0], 2)
    roof_top = max(b[5] for b in det["Detail::slabs"])
    parapet = round(max(b[5] for b in det["Detail::roof"] if b[3] - b[0] > 20 or b[4] - b[1] > 7) - roof_top, 2)
    return {"floor_levels_m": floors, "floor_to_floor_m": ff, "slab_m": slab, "room_height_m": round(ff - slab, 3),
            "plinth_m": plinth, "roof_parapet_m": parapet, "storeys": len(floors)}


def unit_rows(units):
    rooms, opens, layouts = [], [], {}
    WORK.mkdir(parents=True, exist_ok=True)
    for u in units:
        p = WORK / f"{u['id']}.3dm"
        extract_unit(BLOCK, u["id"], p)
        lay = read_layout_3dm(p)
        layouts[u["id"]] = lay
        na = lay.get("orientation_deg", 0.0)
        for name, r in lay["rooms"].items():
            x0, y0, x1, y1 = r["rects"][0]
            rooms.append({"unit": u["id"], "position": u["position"], "room": name, "type": r["type"],
                          "width_m": round(x1 - x0, 2), "depth_m": round(y1 - y0, 2),
                          "area_m2": round(sum((c - a) * (d - b) for a, b, c, d in r["rects"]), 2), "status": "FROM MODEL"})
        for o in lay["openings"]:
            k = OPENING_KINDS[o["kind"]]
            w = o["span"][1] - o["span"][0]
            f, az = facade(o["wall"], na)
            opens.append({"unit": u["id"], "room": o["room"], "kind": o["kind"], "plan_wall": o["wall"], "facade": f,
                          "azimuth_deg": az, "width_m": round(w, 2), "height_m": k["height"], "sill_m": k["sill"],
                          "area_m2": round(w * k["height"], 2), "width_status": "FROM MODEL", "height_status": "ASSUMED"})
    shutil.rmtree(WORK, ignore_errors=True)
    return pd.DataFrame(rooms), pd.DataFrame(opens), layouts


def plan_curves():
    """OASIS:: plan curves of the block, by layer (for drawing)."""
    m = rhino3dm.File3dm.Read(str(BLOCK))
    layer = {i: l.FullPath for i, l in enumerate(m.Layers)}
    out = defaultdict(list)
    for o in m.Objects:
        lp = layer[o.Attributes.LayerIndex]
        g = o.Geometry
        if not lp.startswith("OASIS::") or not isinstance(g, rhino3dm.Curve):
            continue
        if isinstance(g, rhino3dm.LineCurve):
            pts = [(g.PointAtStart.X, g.PointAtStart.Y), (g.PointAtEnd.X, g.PointAtEnd.Y)]
        else:
            pl = g.TryGetPolyline()
            pts = [(pl[i].X, pl[i].Y) for i in range(pl.Count)]
        out[lp].append(pts)
    return out


def north(ax, x, y0, y1):
    ax.annotate("", (x, y1), (x, y0), arrowprops=dict(arrowstyle="-|>", color=cp.T["ink"], lw=1))
    ax.text(x, y1 + 0.15, "N", ha="center", va="bottom", fontsize=8, weight="bold", color=cp.T["ink"])


def dim(ax, a, b, off, text, vertical=False):
    """A dimension line from a to b (plan metres), offset sideways."""
    if vertical:
        ax.annotate("", (off, a), (off, b), arrowprops=dict(arrowstyle="<->", lw=0.6, color=cp.T["muted"]))
        ax.text(off - 0.12, (a + b) / 2, text, rotation=90, ha="right", va="center", fontsize=6.5, color=cp.T["ink"])
    else:
        ax.annotate("", (a, off), (b, off), arrowprops=dict(arrowstyle="<->", lw=0.6, color=cp.T["muted"]))
        ax.text((a + b) / 2, off - 0.12, text, ha="center", va="top", fontsize=6.5, color=cp.T["ink"])


def draw_unit(curves, rooms, opens, uid="U1"):
    fig, ax = plt.subplots(figsize=(6.4, 7.6))
    pre = f"OASIS::unit::{uid}::"
    for lp, items in curves.items():
        if lp.startswith(pre + "balcony"):
            for pts in items:
                xs, ys = zip(*pts)
                ax.fill(xs, ys, color=cp.T["context"], alpha=0.35, lw=0)
    for _, r in rooms[rooms["unit"] == uid].iterrows():
        pts = curves[pre + "room::" + r["room"]][0]
        xs, ys = zip(*pts)
        ax.fill(xs, ys, color=ROOM_COL[r["type"]], alpha=0.55, ec=cp.T["ink"], lw=0.8)
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        ax.text(cx, cy, f"{r['room']}\n{r['width_m']:.2f} × {r['depth_m']:.2f} m\n{r['area_m2']:.1f} m²",
                ha="center", va="center", fontsize=6.5, color=cp.T["ink"])
    for kind in OPEN_COL:
        for pts in curves.get(pre + kind, []):
            (ax0, ay0), (bx, by) = pts
            ax.plot([ax0, bx], [ay0, by], color=OPEN_COL[kind], lw=4, solid_capstyle="butt", zorder=4)
    for pts in curves.get(pre + "door", []):
        (ax0, ay0), (bx, by) = pts
        ax.plot([ax0, bx], [ay0, by], color=cp.T["bg"], lw=3, zorder=4)
    for pts in curves.get("OASIS::core", [])[:1]:
        xs, ys = zip(*pts)
        ax.fill(xs, ys, hatch="///", fc="none", ec=cp.T["muted"], lw=0.6)
        ax.text((min(xs) + max(xs)) / 2, 2.0, "stair core\n(shared)", ha="center", fontsize=6.5, color=cp.T["ink"],
                bbox=dict(fc=cp.T["bg"], ec="none", pad=1.5))
    ax.text(2.4, -0.75, "front verandah\n(shared, 1.20 m deep)", ha="center", fontsize=6.5, color=cp.T["muted"])
    ax.text(1.75, 6.65, "rear balcony (1.11 m deep)", ha="center", fontsize=6.5, color=cp.T["muted"])
    dim(ax, 0, 3.70, -1.75, "3.70 m (unit width, plate)")
    dim(ax, 0, 4.95, 7.75, "4.95 m (with toilet)")
    dim(ax, 0, 7.20, -0.55, "7.20 m (unit depth, plate)", vertical=True)
    north(ax, 6.2, 6.6, 7.6)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=c, lw=4, label=OPEN_NAME[k]) for k, c in OPEN_COL.items()]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=4, fontsize=6.5)
    ax.set_aspect("equal")
    ax.set_xlim(-1.3, 7.0)
    ax.set_ylim(-2.2, 8.2)
    ax.axis("off")
    cp.title(ax, f"Case block, end flat {uid}: rooms (inner faces) and openings, metres")
    source_line(fig, "Case block Rhino model, drawn from the TNUHDB plate (unit 3700 × 7200 mm, room labels) and photos. "
                     "Room rectangles and opening widths scaled off the plate; north = top of the plan (ASSUMED).")
    save(fig, "3A_01_unit_plan")


def draw_block(curves, ctx):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    for lp, items in curves.items():
        parts = lp.split("::")
        if len(parts) >= 5 and parts[3] == "room":
            typ = parts[4] if parts[4] in ROOM_COL else "other"
            for pts in items:
                xs, ys = zip(*pts)
                ax.fill(xs, ys, color=ROOM_COL[typ], alpha=0.55, ec=cp.T["ink"], lw=0.4)
        elif len(parts) >= 4 and parts[3] == "balcony":
            for pts in items:
                xs, ys = zip(*pts)
                ax.fill(xs, ys, color=cp.T["context"], alpha=0.35, lw=0)
        elif len(parts) >= 4 and parts[3] == "outline":
            xs, ys = zip(*items[0])
            ax.text((min(xs) + max(xs)) / 2, 3.3 if parts[2] in ("U1", "U3", "U5") else 1.2, parts[2],
                    ha="center", fontsize=8, weight="bold", color=cp.T["ink"])
    for pts in curves.get("OASIS::core", []):
        xs, ys = zip(*pts)
        ax.fill(xs, ys, hatch="///", fc="none", ec=cp.T["muted"], lw=0.6)
    dim(ax, 0, 29.7, -1.9, "29.70 m (6 flats, 3 stair cores)")
    dim(ax, 0, 9.9, 8.0, "9.90 m (pair of flats + core)")
    north(ax, 31.2, 5.0, 7.0)
    ax.set_aspect("equal")
    ax.set_xlim(-0.8, 32.0)
    ax.set_ylim(-2.6, 8.8)
    ax.axis("off")
    cp.title(ax, f"Case block, typical floor: 6 flats, a stair core between each pair ({ctx['storeys']} storeys)")
    source_line(fig, "Case block Rhino model (OASIS:: plan layers). Hatched: stair cores. Grey: verandahs and balconies.")
    save(fig, "3A_02_block_plan")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    units = list_units(BLOCK)
    rooms, opens, layouts = unit_rows(units)
    det = detail_boxes()
    h = heights(det)
    ctx = block_context(BLOCK)
    ctx["storeys"] = ctx.get("storeys") or h["storeys"]
    rooms.to_csv(TAB / "3A_rooms.csv", index=False)
    opens.to_csv(TAB / "3A_openings.csv", index=False)

    lay = layouts["U1"]
    carpet = rooms.groupby("unit")["area_m2"].sum().round(2)
    verandah = [b for b in det["Detail::balconies and verandahs"] if b[1] < 0 and b[2] in (3.3,)]
    doors = [{"rooms": d["rooms"], "kind": d["kind"], "width_m": round(d["span_x"][1] - d["span_x"][0], 2),
              "width_status": "FROM MODEL", "height_m": DOOR_HEIGHT_M, "height_status": "ASSUMED"} for d in lay["doors"]]
    unit = {
        "name": NAME, "confirmed": False,
        "status_key": {"FROM DRAWING": "on the TNUHDB plate", "FROM MODEL": "scaled off the plate into the Rhino model",
                       "ASSUMED": "not on the plate or photos; to confirm"},
        "coordinates": "metres; x east along the block, y = plan top (rear balcony side); origin = outer SW corner of U1",
        "block": {
            "storeys": {"value": ctx["storeys"], "status": "FROM NEWS", "note": "G+3: photos and Daily Thanthi, 5 May 2017"},
            "flats_per_floor": {"value": len(units), "status": "FROM DRAWING"},
            "flats_total": {"value": len(units) * ctx["storeys"], "status": "ASSUMED (storeys)"},
            "length_m": {"value": 29.7, "status": "FROM MODEL"}, "depth_m": {"value": 7.2, "status": "FROM DRAWING"},
            "access": {"value": "walk-up: a stair core between each pair of flats, no corridor; flats entered off a shared front verandah",
                       "status": "FROM DRAWING"},
            "corridor": {"value": "none (not single- or double-loaded)", "status": "FROM DRAWING"},
            "stair_cores": {"value": [[round(v, 2) for v in c] for c in ctx["cores"]], "width_m": 2.5, "status": "ASSUMED (width)"},
            "built": {"value": "under construction in 2017 by TNSCB, flats allotted in 2018; design year likely 2015-16",
                      "status": "FROM NEWS (design year ASSUMED)",
                      "sources": ["Daily Thanthi, 5 May 2017: 685 flats, G+3, Rs 46.35 crore, TNSCB, work under way / nearly done "
                                  "https://www.dailythanthi.com/Districts/Chennai/2017/05/06015620/Try-to-change-the-state-of-the-hut.vpf",
                                  "TrichyXpress, 16 Feb 2021: 642 flats allotted in 2018 https://trichyxpress.com/2021/02/16/824-3/"],
                      "scheme": "UNVERIFIED (the reports name TNSCB only, not JNNURM or PMAY)"},
            "lift": {"value": "none", "status": "ASSUMED (G+3 walk-up)"},
            "plan_north_axis_deg": {"value": lay.get("orientation_deg", 0.0), "status": "ASSUMED", "note": "north = plan top; not on the plate"},
            "spacing_to_neighbours_m": {"value": None, "status": "UNKNOWN", "note": "not in the model; stand-in site (Kannagi Nagar G+3 blocks) median gap 3.2 m, middle half 2.3-4.6 m (Part 1D)"},
        },
        "heights": {k: {"value": v, "status": "ASSUMED"} for k, v in h.items() if k != "floor_levels_m"},
        "walls": {"outside_mm": {"value": 230, "status": "ASSUMED"}, "partition_mm": {"value": 115, "status": "ASSUMED"}},
        "unit_types": {"value": "one type (1 room + kitchen + store + toilet), mirrored in pairs", "status": "FROM DRAWING"},
        "carpet_area_m2": {"value": float(carpet.iloc[0]), "status": "FROM MODEL",
                           "note": "sum of room rectangles (inner faces); plate gives plinth 28 m2 and verandah 6 m2"},
        "rooms": rooms[rooms["unit"] == "U1"].drop(columns=["unit", "position"]).to_dict("records"),
        "openings": opens[opens["unit"] == "U1"].drop(columns=["unit"]).to_dict("records"),
        "doors": doors,
        "balconies": [{"name": "rear balcony (wash area), recessed", "depth_m": 1.11, "status": "FROM MODEL"},
                      {"name": "front verandah, shared with the next flat and the stair", "depth_m": 1.2, "status": "FROM MODEL"}],
        "sunshades": {"value": "none drawn (no chajja); front openings under the verandah slab above, rear openings behind the recessed balcony",
                      "status": "UNKNOWN"},
        "jali": {"value": "concrete jali at the rear of the toilets, 0.75 x 0.60 m", "status": "FROM DRAWING (photo)"},
        "units": [{"id": u["id"], "position": u["position"], "party_walls": u["party_walls"], "next_to": u["next_to"]} for u in units],
        "materials": "Part 3B",
    }
    (OUT / "unit.json").write_text(json.dumps(unit, indent=2, default=float))
    draw_unit(plan_curves(), rooms, opens)
    draw_block(plan_curves(), ctx)

    pd.set_option("display.width", 220)
    print(h)
    print(rooms[rooms["unit"] == "U1"].to_string(index=False))
    print(opens[opens["unit"] == "U1"].to_string(index=False))
    print(doors)
    print("carpet per unit", carpet.to_dict(), "verandah slabs", verandah[:1])


if __name__ == "__main__":
    main()
