"""Sun and shade on the home's own walls and roof (the single-room model, oasis/build_idf.py).

Points every POINT_M over each outside wall and the roof. For every hour of the average day of
the scored heatwave week (sun positions on 4 May) a point is sunlit when
    - the sun is in front of its wall (or above the roof),
    - no neighbour blocks it: the satellite height grid of the zone (urban_heights) is walked
      from the point towards the sun, as in urban_env.sky_grids, from the flat's real height,
    - for window points, the overhang (shading_depth_m) does not cut it off.
Sunlight on a point = direct (the hour's direct sunlight x the angle) + diffuse (half the sky for
a wall, all of it for the roof) + light reflected from the ground (walls). Neighbours are not
taken off the diffuse part. Without a zone (no Neighbourhood site) only the building itself and
its overhangs shade.

The thermal model already gets the neighbours as shading planes (build_idf.add_neighbours) and
the overhang from EnergyPlus; this module draws where the sun lands, for the designer.
"""
import math

import numpy as np
import pandas as pd

from oasis import flat_geometry, urban_heights
from oasis.climate import sun_position

POINT_M = 0.5               # spacing of the points on walls and roof
STEP_M = 1.0                # walking step towards the sun over the height grid
REACH_M = 60.0              # how far a neighbour can shade (= urban_heights.MARGIN_M)
START_M = 2.0               # start the walk this far out, past the flat's own wall (chosen)
GROUND_REFLECTANCE = 0.2
FACING = {"north": 0, "east": 90, "south": 180, "west": 270}
SHOW_HOURS = (8, 10, 12, 14, 16, 17)


def frame(theta):
    """World (east, north) of the building's x axis (length) and y axis (width)."""
    t = math.radians(theta)
    return np.array([math.cos(t), -math.sin(t)]), np.array([math.sin(t), math.cos(t)])


def surfaces(p, floor_z, geom=None):
    """Each outside surface: name, grid of world points (rows top to bottom), normal azimuth,
    wall mask (False where the facade has no outside wall), window mask, window head height and
    overhang depth per point (above ground). geom: oasis/flat_geometry (default: the single room).
    A side of a plan is drawn over the outline's full width; each column shows the outermost
    outside wall on that side (a recessed wall behind it is not drawn, and the flat's own
    recesses do not shade it)."""
    geom = geom or flat_geometry.single_room(p)
    H = geom["height_m"]
    X0, Y0, X1, Y1 = geom["box"]
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    ex, ey = frame(p.get("orientation_deg", 0))

    def world(x, y):                                   # flat axes -> (east, north), from the outline's centre
        return (x - cx) * ex + (y - cy) * ey

    out = []
    for side in ("north", "east", "south", "west"):
        pieces = [w for w in geom["walls"] if w["side"] == side and w["kind"] == "outside"]
        if not pieces:
            continue
        span = X1 - X0 if side in ("north", "south") else Y1 - Y0
        n_u, n_z = max(2, int(round(span / POINT_M))), max(2, int(round(H / POINT_M)))
        u = (np.arange(n_u) + 0.5) * span / n_u           # left to right as seen from outside
        z = H - (np.arange(n_z) + 0.5) * H / n_z           # top to bottom
        a = {"south": X0 + u, "east": Y0 + u, "north": X1 - u, "west": Y1 - u}[side]
        outer = max if side in ("north", "east") else min
        fixed = []
        for aa in a:
            hit = [w["fixed"] for w in pieces if w["a0"] - 1e-6 <= aa <= w["a1"] + 1e-6]
            fixed.append(outer(hit) if hit else None)
        xy = np.zeros((n_z, n_u, 2))
        wall = np.zeros((n_z, n_u), bool)
        win = np.zeros((n_z, n_u), bool)
        head = np.full((n_z, n_u), np.nan)
        depth = np.zeros((n_z, n_u))
        for c, (aa, f) in enumerate(zip(a, fixed)):
            if f is None:
                xy[:, c] = world(*flat_geometry.local_xy(side, (Y0 if side == "south" else Y1 if side == "north"
                                                              else X0 if side == "west" else X1), aa))
                continue
            xy[:, c] = world(*flat_geometry.local_xy(side, f, aa))
            wall[:, c] = True
            for o in geom["openings"]:
                if o["glass"] and o["side"] == side and abs(o["fixed"] - f) < 1e-3 and o["lo"] <= aa <= o["hi"]:
                    rows = (z >= o["z0"]) & (z <= o["z1"])
                    win[rows, c] = True
                    head[rows, c] = floor_z + o["z1"]
                    depth[rows, c] = o["depth"]
        boxes = []                                       # each window as a box on the picture (fractions)
        for o in geom["openings"]:
            if not (o["glass"] and o["side"] == side):
                continue
            left = {"south": o["lo"] - X0, "east": o["lo"] - Y0, "north": X1 - o["hi"], "west": Y1 - o["hi"]}[side]
            boxes.append({"x": round(left / span, 4), "y": round((H - o["z1"]) / H, 4),
                          "w": round((o["hi"] - o["lo"]) / span, 4), "h": round((o["z1"] - o["z0"]) / H, 4)})
        zz = np.repeat(z[:, None], n_u, axis=1)
        out.append({"name": side, "xy": xy, "z": floor_z + zz, "azimuth": (FACING[side] + p.get("orientation_deg", 0)) % 360,
                    "wall": wall, "window": win, "head": head, "depth": depth, "boxes": boxes,
                    "span_m": span, "height_m": H})
    if geom["top"]:
        n_u, n_v = max(2, int(round((X1 - X0) / POINT_M))), max(2, int(round((Y1 - Y0) / POINT_M)))
        u = X0 + (np.arange(n_u) + 0.5) * (X1 - X0) / n_u
        v = Y1 - (np.arange(n_v) + 0.5) * (Y1 - Y0) / n_v       # rows from the building's north edge down
        uu, vv = np.meshgrid(u, v)
        xy = np.stack([world(x, y) for x, y in zip(uu.ravel(), vv.ravel())]).reshape(n_v, n_u, 2)
        roof = np.array([[flat_geometry.inside(geom, x, y) for x in u] for y in v])
        out.append({"name": "roof", "xy": xy, "z": np.full(uu.shape, floor_z + H), "azimuth": None,
                    "wall": roof, "window": np.zeros(uu.shape, bool), "head": np.full(uu.shape, np.nan),
                    "depth": np.zeros(uu.shape), "boxes": [], "span_m": X1 - X0, "height_m": Y1 - Y0})
    return out


def blocked(grid, cell_m, half_m, x0, y0, xy, z, alt, az):
    """True where the height grid rises above the line from the point to the sun."""
    if grid is None:
        return np.zeros(z.shape, bool)
    n = grid.shape[0]
    tan_alt = math.tan(math.radians(alt))
    dx, dy = math.sin(math.radians(az)), math.cos(math.radians(az))
    out = np.zeros(z.shape, bool)
    for d in np.arange(START_M, REACH_M + 0.1, STEP_M):
        ex_ = x0 + xy[..., 0] + d * dx
        ny_ = y0 + xy[..., 1] + d * dy
        col = np.floor((ex_ + half_m) / cell_m).astype(int)
        row = np.floor((half_m - ny_) / cell_m).astype(int)
        ok = (row >= 0) & (row < n) & (col >= 0) & (col < n)
        h = np.zeros(z.shape)
        h[ok] = grid[row[ok], col[ok]]
        out |= h > z + d * tan_alt
    return out


def analyse(p, profile, site=None, floor_z=0.0, geom=None):
    """Sun on each outside surface. profile: zone_maps.week_profile(epw) (hourly means of the week).
    site: {"lat", "lon", "radius_m", "x_m", "y_m"} to read the neighbours, or None.
    geom: oasis/flat_geometry description (default: the single room)."""
    grid, cell, half, x0, y0, lat, lon = None, urban_heights.CELL_M, 0.0, 0.0, 0.0, 13.08, 80.27
    if site:
        lat, lon = site["lat"], site["lon"]
        try:
            share, height = urban_heights.height_grid(lat, lon, site["radius_m"])
            grid = urban_heights.solid(share, height)
            half = site["radius_m"] + urban_heights.MARGIN_M
            x0, y0 = site.get("x_m") or 0.0, site.get("y_m") or 0.0
        except Exception:
            grid = None
    idx = pd.DatetimeIndex([pd.Timestamp(2024, 5, 4, hh) for hh in range(24)])
    alt, az, *_ = sun_position(idx, lat, lon, 5.5)
    surf = surfaces(p, floor_z, geom)
    result = {}
    for s in surf:
        sun_h = np.zeros(s["z"].shape)
        kwh = np.zeros(s["z"].shape)
        shade_at = {}
        nb_lost = 0.0
        for hh in range(24):
            if alt[hh] <= 2 or profile["ghi"][hh] <= 20:
                continue
            if s["azimuth"] is None:                                  # roof
                cos_i, front = math.sin(math.radians(alt[hh])), True
            else:
                cos_i = math.cos(math.radians(alt[hh])) * math.cos(math.radians(az[hh] - s["azimuth"]))
                front = cos_i > 0.01
            lit = s["wall"] & front
            if front:
                by_nb = blocked(grid, cell, half, x0, y0, s["xy"], s["z"], alt[hh], az[hh])
                nb_lost += float((lit & by_nb).sum())
                lit &= ~by_nb
                if s["window"].any() and (s["depth"] > 0).any():
                    rise = s["depth"] * math.tan(math.radians(alt[hh])) / max(math.cos(math.radians(az[hh] - s["azimuth"])), 1e-3)
                    lit &= ~(s["window"] & (s["depth"] > 0) & (s["z"] + rise < np.nan_to_num(s["head"], nan=-1e9)))
            direct = profile["dni"][hh] * max(cos_i, 0) * lit
            diffuse = profile["dhi"][hh] * (1.0 if s["azimuth"] is None else 0.5)
            reflected = 0 if s["azimuth"] is None else profile["ghi"][hh] * GROUND_REFLECTANCE * 0.5
            kwh += (direct + diffuse + reflected) * s["wall"] / 1000
            sun_h += lit
            if hh in SHOW_HOURS:
                shade_at[str(hh)] = (~lit).astype(int).tolist()
        win, on = s["window"], s["wall"]
        result[s["name"]] = {
            "rows": int(s["z"].shape[0]), "cols": int(s["z"].shape[1]), "span_m": round(s["span_m"], 2),
            "height_m": round(s["height_m"], 2), "azimuth": s["azimuth"],
            "sun_hours": np.round(sun_h, 1).tolist(), "kwh_m2_day": np.round(kwh, 2).tolist(),
            "window": win.astype(int).tolist(), "wall": on.astype(int).tolist(), "windows": s["boxes"], "shade_at": shade_at,
            "mean_sun_hours": round(float(sun_h[on].mean()), 1), "mean_kwh_m2_day": round(float(kwh[on].mean()), 2),
            "window_sun_hours": round(float(sun_h[win].mean()), 1) if win.any() else None,
            "window_kwh_m2_day": round(float(kwh[win].mean()), 2) if win.any() else None,
            "neighbour_shade_share": round(nb_lost / max(1.0, float(sun_h.sum()) + nb_lost), 3),
        }
    return {"surfaces": result, "show_hours": list(SHOW_HOURS), "point_m": POINT_M, "neighbours": grid is not None,
            "floor_z_m": round(floor_z, 1), "day": "4 May (sun positions), mean hourly sunlight of the scored week",
            "basis": "Horizon test over the satellite height grid (Google Open Buildings 2.5D), overhang profile angle, "
                     "direct + half-sky diffuse + ground reflection"}
