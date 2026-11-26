"""Daylight maps of the flat (single room or room-by-room plan) with Radiance (LBNL, rad6R0P3, D:\\IAAC\\RADIANCE).

The same room as the thermal model (oasis/build_idf.py): size, orientation, centred windows
(window_sizes), overhangs (shading_depth_m), at the flat's real height above the ground, with
the zone's neighbours as boxes from the satellite height grid (urban_heights, the cells within
REACH_M, as in oasis/building_sun.py).

Two-phase daylight coefficient method:
    1. rfluxmtx: light at each floor-grid point (0.8 m up) from each of the 145 Reinhart/Tregenza
       sky patches + the ground (146 columns), one Radiance run per geometry (cached),
    2. gendaymtx: the sky of every hour of a weather file split into the same patches,
    3. illuminance = coefficients x sky, x 179 lm/W (white-light luminous efficacy).
Outputs per point: daylight factor (CIE overcast sky), daylight autonomy at 300 lux and
useful daylight (100-3,000 lux) over a typical year (TMYx, 08-18 h), and the mean daylight
over the heatwave week of the chosen weather. Sun is spread over its sky patches (fine for
these hourly averages; not a sun-patch glare study).
"""
import hashlib
import json
import math
import os
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np

import config
from oasis import flat_geometry, urban_heights
from oasis.build_idf import GLASS_VT
from oasis.building_sun import REACH_M, START_M, frame

RADIANCE = Path(r"D:\IAAC\RADIANCE")
BIN, LIB = RADIANCE / "bin", RADIANCE / "lib"
CACHE = config.OUT / "daylight"
LOCK = threading.Lock()                # one Radiance run at a time

GRID_M = 0.5                           # sensor spacing on the work plane
WORK_PLANE_M = 0.8                     # desk height (as the EnergyPlus point, build_idf.DAYLIGHT_POINT_Z)
# Visible reflectances (chosen, typical): painted plaster walls, white ceiling, tiled/cement floor
REFLECT = {"wall": 0.6, "ceiling": 0.8, "floor": 0.3, "outside": 0.35, "ground": 0.2, "neighbour": 0.3}
RAD_PARAMS = ["-ab", "5", "-ad", "8192", "-lw", "5e-5"]   # ambient bounces, divisions, weight limit
DAY_HOURS = (8, 18)                    # occupied 08:00-18:00 (as metrics.daylight)
TARGET_LUX, UDI = 300, (100, 3000)
DA_SHARE = 0.5                         # sDA: share of the floor with >= 300 lux half the hours
OVERCAST_LUX = 10000                   # gensky -B 55.866 W/m2 x 179 = 10,000 lux outside horizontal
LUM = (0.265, 0.670, 0.065)            # RGB -> luminance weights (Radiance)
EFFICACY = 179


def available():
    return (BIN / "rfluxmtx.exe").exists()


def run_tool(args, stdin=None, cwd=None):
    """A Radiance program; bin on PATH (rfluxmtx calls rcontrib, oconv), lib on RAYPATH."""
    env = dict(os.environ, PATH=f"{BIN}{os.pathsep}{os.environ.get('PATH', '')}", RAYPATH=f".{os.pathsep}{LIB}")
    r = subprocess.run([str(BIN / f"{args[0]}.exe"), *map(str, args[1:])], input=stdin, capture_output=True,
                       cwd=cwd, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"{args[0]} failed: {r.stderr.decode(errors='replace').strip()[:400]}")
    return r.stdout


def read_matrix(raw):
    """A Radiance matrix (ascii or float) -> array (rows, cols, 3)."""
    head, _, body = raw.partition(b"\n\n")
    if not body:
        head, _, body = raw.partition(b"\r\n\r\n")
    info = dict(line.split("=", 1) for line in head.decode(errors="replace").splitlines() if "=" in line)
    rows, cols, comp = int(info["NROWS"]), int(info["NCOLS"]), int(info.get("NCOMP", 3))
    if info.get("FORMAT", "ascii").strip() == "float":
        data = np.frombuffer(body[:rows * cols * comp * 4], dtype="<f4")
    else:
        data = np.array(body.split(), dtype=float)
    return data.reshape(rows, cols, comp)


def glass_transmissivity(tn):
    """Radiance 'glass' wants transmissivity, not transmittance (Radiance reference manual)."""
    return (math.sqrt(0.8402528435 + 0.0072522239 * tn * tn) - 0.9166530661) / 0.0036261119 / tn


# ---------------------------------------------------------------- the scene
def rect(name, mat, pts):
    flat = " ".join(f"{v:.4f}" for p in pts for v in p)
    return f"{mat} polygon {name}\n0\n0\n{3 * len(pts)} {flat}\n"


def box(name, mat, x0, y0, x1, y1, z0, z1):
    """Four sides and a top (no bottom)."""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    out = rect(f"{name}_top", mat, [(x, y, z1) for x, y in c])
    for i in range(4):
        (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
        out += rect(f"{name}_s{i}", mat, [(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)])
    return out


def neighbour_cells(site, p, geom):
    """Solid cells of the height grid near the flat, relative to its outline's centre (east, north, height)."""
    if not site:
        return []
    share, height = urban_heights.height_grid(site["lat"], site["lon"], site["radius_m"])
    grid = urban_heights.solid(share, height)
    cell, half = urban_heights.CELL_M, site["radius_m"] + urban_heights.MARGIN_M
    x0, y0 = site.get("x_m") or 0.0, site.get("y_m") or 0.0
    ex, ey = frame(p.get("orientation_deg", 0))
    X0, Y0, X1, Y1 = geom["box"]
    out = []
    rows, cols = np.nonzero(grid > 0)
    for r, c in zip(rows, cols):
        e = c * cell - half + cell / 2 - x0            # cell centre, east of the flat's centre
        n = half - r * cell - cell / 2 - y0
        d = np.array([e, n])
        if np.hypot(*d) > REACH_M:
            continue
        a, b = d @ ex, d @ ey                          # in the flat's own axes
        if abs(a) <= (X1 - X0) / 2 + START_M and abs(b) <= (Y1 - Y0) / 2 + START_M:
            continue                                   # the flat's own building (as building_sun)
        out.append((round(float(e), 2), round(float(n), 2), round(float(grid[r, c]), 1)))
    return out


NORMAL = {"south": (0, -1), "north": (0, 1), "west": (-1, 0), "east": (1, 0)}


def wall_pieces(a0, a1, H, holes):
    """Rectangles (u0, u1, z0, z1) of a wall from a0 to a1, 0 to H, around the holes (lo, hi, z0, z1)."""
    cuts = sorted({a0, a1, *(min(a1, max(a0, v)) for h in holes for v in h[:2])})
    out = []
    for u0, u1 in zip(cuts, cuts[1:]):
        if u1 - u0 < 1e-6:
            continue
        mid, z = (u0 + u1) / 2, 0.0
        for z0, z1 in sorted((h[2], h[3]) for h in holes if h[0] <= mid <= h[1]):
            if z0 > z + 1e-6:
                out.append((u0, u1, z, z0))
            z = max(z, z1)
        if H > z + 1e-6:
            out.append((u0, u1, z, H))
    return out


def same_line(w, o):
    """An opening or doorway on this wall piece: same axis, same line, inside its length."""
    return ((w["side"] in ("north", "south")) == (o["side"] in ("north", "south")) and abs(w["fixed"] - o["fixed"]) < 1e-3
            and w["a0"] - 1e-6 <= o["lo"] and o["hi"] <= w["a1"] + 1e-6)


def scene(p, floor_z, cells, geom):
    """Radiance description of the flat (oasis/flat_geometry): floors and ceilings, every wall (outside,
    party and between rooms) cut around the glass and the open doorways, overhangs, the ground and
    the neighbours. World axes (east, north, up) from the outline's centre."""
    H = geom["height_m"]
    X0, Y0, X1, Y1 = geom["box"]
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    ex, ey = frame(p.get("orientation_deg", 0))

    def world(x, y, z):                                 # flat axes -> world (east, north, up)
        e, n = (x - cx) * ex + (y - cy) * ey
        return (e, n, floor_z + z)

    t = glass_transmissivity(GLASS_VT)
    rad = "".join(f"void plastic {m}\n0\n0\n5 {r} {r} {r} 0 0\n" for m, r in REFLECT.items())
    rad += f"void glass window_glass\n0\n0\n3 {t:.4f} {t:.4f} {t:.4f}\n"
    k = 0
    for name, rects in geom["rooms"].items():
        for x0, y0, x1, y1 in rects:
            rad += rect(f"floor_{k}", "floor", [world(x0, y0, 0), world(x0, y1, 0), world(x1, y1, 0), world(x1, y0, 0)])
            rad += rect(f"ceiling_{k}", "ceiling", [world(x0, y0, H), world(x1, y0, H), world(x1, y1, H), world(x0, y1, H)])
            k += 1
    for i, w in enumerate(geom["walls"]):
        side = w["side"]
        nx, ny = NORMAL[side]

        def at(u, z, out=0.0):
            x, y = flat_geometry.local_xy(side, w["fixed"], u)
            return world(x + out * nx, y + out * ny, z)
        holes = []
        if w["kind"] == "outside":
            for j, o in enumerate(geom["openings"]):
                if o["glass"] and same_line(w, o):
                    holes.append((o["lo"], o["hi"], o["z0"], o["z1"]))
                    rad += rect(f"window_{i}_{j}", "window_glass", [at(o["lo"], o["z0"]), at(o["hi"], o["z0"]), at(o["hi"], o["z1"]), at(o["lo"], o["z1"])])
                    if o["depth"] > 0:
                        rad += rect(f"overhang_{i}_{j}", "outside", [at(o["lo"], o["z1"]), at(o["hi"], o["z1"]),
                                                                    at(o["hi"], o["z1"], o["depth"]), at(o["lo"], o["z1"], o["depth"])])
        elif w["kind"] == "inner":
            holes = [(d["lo"], d["hi"], d["z0"], d["z1"]) for d in geom["doors"] if same_line(w, d)]   # doors stand open
        for m, (u0, u1, v0, v1) in enumerate(wall_pieces(w["a0"], w["a1"], H, holes)):
            rad += rect(f"wall_{i}_{m}", "wall", [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)])
    g = 400.0
    rad += rect("ground", "ground", [(-g, -g, -0.01), (g, -g, -0.01), (g, g, -0.01), (-g, g, -0.01)])
    for k, (e, n, h) in enumerate(cells):
        c = urban_heights.CELL_M / 2
        rad += box(f"nb{k}", "neighbour", e - c, n - c, e + c, n + c, 0, h)
    return rad


SKY = """#@rfluxmtx h=u u=+Y
void glow ground_glow
0
0
4 1 1 1 0
ground_glow source ground
0
0
4 0 0 -1 180
#@rfluxmtx h=r1 u=+Y
void glow sky_glow
0
0
4 1 1 1 0
sky_glow source skydome
0
0
4 0 0 1 180
"""


def sensor_grid(p, floor_z, geom):
    """Points every GRID_M over the outline (rows from the north edge down); only those inside a room
    are computed. Returns the world points, the mask (rows, cols) and each point's room."""
    X0, Y0, X1, Y1 = geom["box"]
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    ex, ey = frame(p.get("orientation_deg", 0))
    na, nb = max(1, int(round((X1 - X0) / GRID_M))), max(1, int(round((Y1 - Y0) / GRID_M)))
    a = X0 + (np.arange(na) + 0.5) * (X1 - X0) / na
    b = Y1 - (np.arange(nb) + 0.5) * (Y1 - Y0) / nb
    pts, mask, rooms = [], np.zeros((nb, na), bool), []
    for r, y in enumerate(b):
        for c, x in enumerate(a):
            room = flat_geometry.room_at(geom, x, y)
            if room is None:
                continue
            e, n = (x - cx) * ex + (y - cy) * ey
            pts.append((e, n, floor_z + WORK_PLANE_M))
            mask[r, c] = True
            rooms.append(room)
    return pts, mask, rooms


def coefficients(p, floor_z, site, geom):
    """Daylight coefficients (points, 146, 3), cached by the geometry."""
    cells = neighbour_cells(site, p, geom)
    rad = scene(p, floor_z, cells, geom)
    pts, mask, rooms = sensor_grid(p, floor_z, geom)
    key = hashlib.sha1(json.dumps([rad, pts, RAD_PARAMS]).encode()).hexdigest()[:16]
    folder = CACHE / "dc"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{key}.npy"
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            Path(tmp, "scene.rad").write_text(rad)
            Path(tmp, "sky.rad").write_text(SKY)
            stdin = "".join(f"{x:.4f} {y:.4f} {z:.4f} 0 0 1\n" for x, y, z in pts).encode()
            raw = run_tool(["rfluxmtx", "-faa", "-I+", "-y", len(pts), *RAD_PARAMS, "-", "sky.rad", "scene.rad"],
                           stdin=stdin, cwd=tmp)
        np.save(path, read_matrix(raw).astype(np.float32))
    return np.load(path), mask, rooms, len(cells)


def sky_matrix(epw, days=None):
    """Sky patches x hours (146, hours, 3) for the occupied hours of an EPW, cached; days = ((m, d), (m, d))."""
    epw = Path(epw)
    key = hashlib.sha1(f"{epw.resolve()}@{epw.stat().st_mtime}@{days}@{DAY_HOURS}".encode()).hexdigest()[:16]
    path = CACHE / "sky" / f"{key}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return np.load(path)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        run_tool(["epw2wea", str(epw), "all.wea"], cwd=tmp)
        lines = Path(tmp, "all.wea").read_text().splitlines()
        head, rows = lines[:6], []
        for line in lines[6:]:
            m, d, h = line.split()[:3]
            m, d, h = int(m), int(d), float(h)
            if not DAY_HOURS[0] <= h < DAY_HOURS[1]:
                continue
            if days and not days[0] <= (m, d) <= days[1]:
                continue
            rows.append(line)
        if not rows:
            raise ValueError("No daytime hours for those days in the weather file")
        Path(tmp, "sel.wea").write_text("\n".join(head + rows) + "\n")
        raw = run_tool(["gendaymtx", "-m", "1", "-of", "sel.wea"], cwd=tmp)
    sky = read_matrix(raw).astype(np.float32)
    np.save(path, sky)
    return sky


def illuminance(dc, sky):
    """Lux at each point (points, hours)."""
    return EFFICACY * sum(w * dc[:, :, c] @ sky[:, :, c] for c, w in enumerate(LUM))


def overcast():
    raw = run_tool(["genskyvec", "-m", "1"], stdin=run_tool(["gensky", "3", "21", "12", "-c", "-B", "55.866"]))
    return read_matrix(raw)


def drawing(geom):
    """Windows and rooms as boxes on the plan picture, in % of the outline (north at the top)."""
    X0, Y0, X1, Y1 = geom["box"]
    sx, sy = 100 / (X1 - X0), 100 / (Y1 - Y0)
    wins = []
    for o in geom["openings"]:
        if not o["glass"]:
            continue
        if o["side"] in ("north", "south"):
            wins.append({"side": o["side"], "left": round((o["lo"] - X0) * sx, 2), "top": round((Y1 - o["fixed"]) * sy, 2),
                         "width": round((o["hi"] - o["lo"]) * sx, 2), "height": 0})
        else:
            wins.append({"side": o["side"], "left": round((o["fixed"] - X0) * sx, 2), "top": round((Y1 - o["hi"]) * sy, 2),
                         "width": 0, "height": round((o["hi"] - o["lo"]) * sy, 2)})
    rooms = [{"name": n, "left": round((x0 - X0) * sx, 2), "top": round((Y1 - y1) * sy, 2),
              "width": round((x1 - x0) * sx, 2), "height": round((y1 - y0) * sy, 2)}
             for n, rects in geom["rooms"].items() for x0, y0, x1, y1 in rects]
    return wins, rooms


def run(p, site=None, floor_z=0.0, week_epw=None, annual_epw=None, geom=None):
    """Daylight maps of the flat (geom: oasis/flat_geometry; default the single room).
    site as building_sun.analyse (None: no neighbours)."""
    if not available():
        return {"error": f"Radiance is not installed at {RADIANCE}"}
    geom = geom or flat_geometry.single_room(p)
    annual_epw = Path(annual_epw or config.TMYX_EPW)
    with LOCK:
        dc, mask, rooms, n_cells = coefficients(p, floor_z, site, geom)
        df = illuminance(dc, overcast())[:, 0] / OVERCAST_LUX * 100
        year = illuminance(dc, sky_matrix(annual_epw))
        week = illuminance(dc, sky_matrix(week_epw, (config.RUN_START, config.RUN_END))) if week_epw else None
    da = (year >= TARGET_LUX).mean(axis=1)
    udi = ((year >= UDI[0]) & (year <= UDI[1])).mean(axis=1)
    bright = (year > UDI[1]).mean(axis=1)
    dark = (year < UDI[0]).mean(axis=1)
    rows, cols = mask.shape

    def grid(v, nd=1):                                 # the full outline grid, None outside the rooms
        full = np.full(mask.shape, np.nan)
        full[mask] = np.round(np.asarray(v, float), nd)
        return [[None if np.isnan(x) else float(x) for x in row] for row in full]

    X0, Y0, X1, Y1 = geom["box"]
    wins, outlines = drawing(geom)
    names = np.array(rooms)
    per_room = {n: {"mean_df": round(float(df[names == n].mean()), 2), "sda": round(float((da[names == n] >= DA_SHARE).mean()), 3),
                    "udi_useful": round(float(udi[names == n].mean()), 3), "points": int((names == n).sum())}
                for n in geom["rooms"] if (names == n).any()}
    pr, pc = np.nonzero(mask)                          # the point nearest the outline's centre
    centre = int(np.argmin((pr - (rows - 1) / 2) ** 2 + (pc - (cols - 1) / 2) ** 2))
    out = {
        "rows": rows, "cols": cols, "grid_m": GRID_M, "length_m": round(X1 - X0, 2), "width_m": round(Y1 - Y0, 2),
        "box": [round(float(v), 3) for v in (X0, Y0, X1, Y1)],      # plan metres, for the plan diagrams
        "orientation_deg": p.get("orientation_deg", 0), "windows": wins, "rooms": outlines, "per_room": per_room,
        "floor_z_m": round(floor_z, 1), "neighbour_cells": n_cells,
        "maps": {"df": grid(df, 2), "da": grid(da * 100, 0), "udi": grid(udi * 100, 0), "bright": grid(bright * 100, 0)},
        "summary": {
            "mean_df": round(float(df.mean()), 2), "median_df": round(float(np.median(df)), 2),
            "sda": round(float((da >= DA_SHARE).mean()), 3), "mean_da": round(float(da.mean()), 3),
            "udi_useful": round(float(udi.mean()), 3), "udi_too_bright": round(float(bright.mean()), 3),
            "udi_too_dark": round(float(dark.mean()), 3), "mean_lux_year": round(float(year.mean()), 0),
            "centre_lux_year": round(float(year[centre].mean()), 0),
        },
        "annual_weather": annual_epw.name,
        "basis": (f"Radiance {RAD_PARAMS} two-phase daylight coefficients (rfluxmtx, 145 sky patches + ground; "
                  f"gendaymtx). Reflectances: walls {REFLECT['wall']}, ceiling {REFLECT['ceiling']}, floor {REFLECT['floor']}, "
                  f"ground {REFLECT['ground']}, neighbours {REFLECT['neighbour']}; clear glass, visible transmittance {GLASS_VT}. "
                  f"Work plane {WORK_PLANE_M} m, grid {GRID_M} m, occupied {DAY_HOURS[0]:02d}-{DAY_HOURS[1]:02d} h"
                  + ("; doors between rooms open, outside doors shut." if len(geom["rooms"]) > 1 else ".")),
    }
    if week is not None:
        out["maps"]["week"] = grid(week.mean(axis=1), 0)
        out["summary"]["mean_lux_week"] = round(float(week.mean()), 0)
        out["summary"]["week_over_target"] = round(float((week >= TARGET_LUX).mean()), 3)
        out["week_weather"] = Path(week_epw).name
    return out
