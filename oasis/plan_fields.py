"""Climate fields across a floor plan: a value at every point of every room, not one per room.

EnergyPlus treats each room's air as fully mixed, so humidity stays one value per room. Four
things are spread across a room here, from the same EnergyPlus run (build_layout_idf with
field_outputs=True):

  radiant   mean radiant temperature at a seated person (0.6 m): every wall, window, door, floor
            and ceiling patch weighted by how much of the person's view it fills (solid angle /
            4 pi, no blocking inside the room), at its simulated inside face temperature; plus the
            direct sun on the person where the beam comes through a window (SolarCal, ASHRAE 55
            Appendix C, pythermalcomfort.solar_gain).
  air speed wind through the plan: a 2D lattice Boltzmann flow (D2Q9) on a 0.1 m grid, walls
            solid, doors open, each window pushing in or drawing out the air EnergyPlus's
            AirflowNetwork sends through it that hour (speed = flow / open area). Plus the ceiling
            fan's downdraught where it runs (power on), shaped as a bell around the fan and scaled
            so the room's mean matches the room model's 0.4 m/s (metrics.FAN_AIR_SPEED_MS).
            A screening map: 2D, laminar, speeds scaled linearly; not a validated 3D CFD.
  felt heat NWS heat index of the room's air, moved by half the point's radiant difference from
            the room's mean (operative temperature at low air speed) and lowered by the cooling
            effect of the point's air speed (ASHRAE 55, as metrics.fan_credit_c does per room).
            At the room's mean radiant temperature and 0.4 m/s it equals the room value.
  air temp  steady heat transport in the same 2D wind (air_field): outdoor air in at the windows,
            mixing (more under a fan), convection to every wall, floor and ceiling at its simulated
            temperature; each room's mean then set to EnergyPlus's room air temperature.

fields(path, hour) -> grids; render(...) -> a PNG in the manner of a CFD plan.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config
from oasis.build_layout import (DOOR_HEIGHT_M, OPENING_KINDS, build_layout_idf, load_layout, seg_name,
                                split_party, wall_segments, windowless_party, zone_id)
from oasis.metrics import FAN_AIR_SPEED_MS, FAN_CLO, FAN_MET, heat_index_c
from oasis.params import BASELINE
from oasis.simulate import run

DX = 0.1              # m, grid of the maps and the flow
PATCH = 0.2           # m, surface patches for the view factors
SEATED_Z = 0.6        # m, centre of a seated person (ASHRAE 55 radiant temperature height)
FAN_BELL_M = 1.0      # m, radius of the fan's downdraught bell (1.2 m fan; chosen)
FAN_BASE = 0.3        # share of the fan's peak speed left far from it (chosen)
STILL_MS = 0.1        # still air (ASHRAE 55)
GLASS_BEAM_T = 0.8    # beam transmittance of the single clear glass (= build_idf.GLASS_SHGC)
BODY_ABS = 0.7        # body short-wave absorptance (ASHRAE 55 default)
LBM_TAU = 0.56        # lattice relaxation time (viscosity (tau - 0.5) / 3)
LBM_U = 0.06          # lattice speed of the fastest window
LBM_STEPS, LBM_AVG = 5000, 1500
OUT = config.OUT / "plan_fields"
INWARD = {"north": (0, -1), "south": (0, 1), "east": (-1, 0), "west": (1, 0)}


# --- Simulation -------------------------------------------------------------------
def simulate(path, p=None, epw=None, party=None, lock=None):
    """One EnergyPlus run of the plan with the field outputs (cached by plan + settings).
    lock: held while the model is written (eppy is not thread-safe)."""
    lay = load_layout(path)
    p = dict(BASELINE, **(p or {}), airflow_model="afn", field_outputs=True)
    if party:
        p["party_walls"] = party
    key = json.dumps([str(path), Path(path).stat().st_mtime, p, str(epw)], sort_keys=True, default=str)
    work = OUT / hashlib.sha1(key.encode()).hexdigest()[:12]
    csv = work / "run" / "eplusout.csv"
    if not csv.exists():
        if lock:
            with lock:
                idf = build_layout_idf(lay, p, work / "plan.idf")
        else:
            idf = build_layout_idf(lay, p, work / "plan.idf")
        run(idf, work / "run", epw or config.EPW)
    df = pd.read_csv(csv)
    df.columns = [c.strip() for c in df.columns]
    return lay, p, df


def col(df, key, variable):
    c = f"{key.upper()}:{variable}"
    return df[c].to_numpy() if c in df else None


# --- Grid --------------------------------------------------------------------------
def segments(lay, p):
    segs = split_party(wall_segments(lay["rooms"]), lay.get("party_walls", []))
    if p.get("party_walls") == "windowless":
        segs = windowless_party(segs, lay["openings"])
    return segs


def make_grid(lay):
    rects = [r for room in lay["rooms"].values() for r in room["rects"]]
    x0, y0 = min(r[0] for r in rects) - 3 * DX, min(r[1] for r in rects) - 3 * DX
    x1, y1 = max(r[2] for r in rects) + 3 * DX, max(r[3] for r in rects) + 3 * DX
    nx, ny = int(np.ceil((x1 - x0) / DX)), int(np.ceil((y1 - y0) / DX))
    xc = x0 + (np.arange(nx) + 0.5) * DX
    yc = y0 + (np.arange(ny) + 0.5) * DX
    X, Y = np.meshgrid(xc, yc)                 # [row = y, col = x]
    room = np.full(X.shape, "", dtype=object)
    for name, r in lay["rooms"].items():
        for a, b, c, d in r["rects"]:
            room[(X > a) & (X < c) & (Y > b) & (Y < d)] = name
    return {"x0": x0, "y0": y0, "X": X, "Y": Y, "room": room}


def line_cells(g, side, fixed, a0, a1):
    """Grid cells on a wall line: (rows, cols) of the one cell thick wall."""
    X, Y = g["X"], g["Y"]
    if side in ("north", "south"):
        j = int(np.floor((fixed - g["y0"]) / DX))
        cols = np.where((X[0] >= a0 - DX / 2) & (X[0] <= a1 + DX / 2))[0]
        return np.full(len(cols), j), cols, X[0][cols]
    i = int(np.floor((fixed - g["x0"]) / DX))
    rows = np.where((Y[:, 0] >= a0 - DX / 2) & (Y[:, 0] <= a1 + DX / 2))[0]
    return rows, np.full(len(rows), i), Y[:, 0][rows]


# --- Radiant temperature -------------------------------------------------------------
def room_patches(lay, segs, room):
    """Patches of every surface around the room: centre (x, y, z), normal into the room, area, surface name."""
    H = lay["height_m"]
    out = []

    def add(name, centres, normal, area):
        for c in centres:
            out.append((c, normal, area, name))

    holes = {}    # wall seg -> [(lo, hi, z0, z1, surface)]
    for i, o in enumerate(lay["openings"]):
        if o["room"] == room:
            k = OPENING_KINDS[o["kind"]]
            holes.setdefault(o["wall"], []).append((*o["span"], k["sill"], k["sill"] + k["height"],
                                                    f"{o['kind']}_{room}_{i}"))
    for i, d in enumerate(lay["doors"]):
        if room in d["rooms"]:
            other = [r for r in d["rooms"] if r != room][0]
            for side in ("north", "south", "east", "west"):
                span = d["span_x"] if side in ("north", "south") else d["span_y"]
                holes.setdefault(("door", side), []).append((min(span), max(span), 0.0, DOOR_HEIGHT_M,
                                                             f"door_{room}_{other}_{i}", other))
    n_a = lambda a0, a1: max(1, int(round((a1 - a0) / PATCH)))
    n_z = max(1, int(round(H / PATCH)))
    zs = (np.arange(n_z) + 0.5) * H / n_z
    for r_, side, fixed, a0, a1, other in segs:
        if r_ != room:
            continue
        prefix = "ew" if other is None else "pw" if other == "party" else "iw"
        wall = seg_name(prefix, room, side, a0)
        na = n_a(a0, a1)
        as_ = a0 + (np.arange(na) + 0.5) * (a1 - a0) / na
        area = (a1 - a0) / na * H / n_z
        nx, ny = INWARD[side]
        for a in as_:
            for z in zs:
                name = wall
                for h in holes.get(side, []) if other is None else []:
                    if h[0] <= a <= h[1] and h[2] <= z <= h[3]:
                        name = h[4]
                for h in holes.get(("door", side), []) if other not in (None, "party") else []:
                    if h[5] == other and h[0] <= a <= h[1] and h[2] <= z <= h[3]:
                        name = h[4]
                xy = (a, fixed) if side in ("north", "south") else (fixed, a)
                out.append(((xy[0], xy[1], z), (nx, ny, 0.0), area, name))
    for a, b, c, d in lay["rooms"][room]["rects"]:
        tag = f"{room}_{a:.2f}_{b:.2f}"
        nxp, nyp = max(1, int(round((c - a) / PATCH))), max(1, int(round((d - b) / PATCH)))
        xs = a + (np.arange(nxp) + 0.5) * (c - a) / nxp
        ys = b + (np.arange(nyp) + 0.5) * (d - b) / nyp
        area = (c - a) / nxp * (d - b) / nyp
        for x in xs:
            for y in ys:
                out.append(((x, y, H), (0.0, 0.0, -1.0), area, f"roof_{tag}"))
                out.append(((x, y, 0.0), (0.0, 0.0, 1.0), area, f"floor_{tag}"))
    return out


def view_weights(points, patches):
    """Share of a small sphere's view filled by each surface: points (n, 3) -> (n, surfaces), names."""
    names = sorted({p[3] for p in patches})
    idx = {n: i for i, n in enumerate(names)}
    C = np.array([p[0] for p in patches])
    N = np.array([p[1] for p in patches])
    A = np.array([p[2] for p in patches])
    S = np.zeros((len(patches), len(names)))
    S[np.arange(len(patches)), [idx[p[3]] for p in patches]] = 1.0
    W = np.zeros((len(points), len(names)))
    for k in range(0, len(points), 400):
        P = points[k:k + 400]
        d = C[None, :, :] - P[:, None, :]
        r2 = np.maximum((d ** 2).sum(-1), 1e-4)
        cos = np.clip(-(d * N[None]).sum(-1) / np.sqrt(r2), 0, None)
        w = A[None] * cos / r2
        W[k:k + 400] = w @ S
    W /= W.sum(1, keepdims=True)
    return W, names


def sun_on_point(points, room, lay, p, alt, az_bldg):
    """True where the sun's beam reaches the point through one of the room's windows."""
    if alt <= 0:
        return np.zeros(len(points), bool)
    a, z = np.radians(az_bldg), np.radians(alt)
    s = np.array([np.sin(a) * np.cos(z), np.cos(a) * np.cos(z), np.sin(z)])
    H = lay["height_m"]
    bal = {(b["room"], b["wall"]): b["depth_m"] for b in lay.get("balconies", [])}
    lit = np.zeros(len(points), bool)
    for o in lay["openings"]:
        k = OPENING_KINDS[o["kind"]]
        if o["room"] != room or k["surface"] != "Window":
            continue
        side, (lo, hi) = o["wall"], o["span"]
        out_n = -np.array(INWARD[side] + (0,), float)
        sn = s @ out_n
        if sn <= 1e-6:
            continue
        rect = lay["rooms"][room]["rects"]
        fixed = {"north": max(r[3] for r in rect), "south": min(r[1] for r in rect),
                 "east": max(r[2] for r in rect), "west": min(r[0] for r in rect)}[side]
        P = points
        dist = (fixed - (P[:, 1] if side in ("north", "south") else P[:, 0])) * (1 if side in ("north", "east") else -1)
        t = dist / sn
        hit = P + t[:, None] * s
        along = hit[:, 0] if side in ("north", "south") else hit[:, 1]
        ok = (t > 0) & (along >= lo) & (along <= hi) & (hit[:, 2] >= k["sill"]) & (hit[:, 2] <= k["sill"] + k["height"])
        depth = bal.get((room, side), 0.0) + p.get("shading_depth_m", 0.0)
        if depth > 0:           # overhang at the ceiling line, as build_layout_idf puts it
            ok &= hit[:, 2] + depth / sn * s[2] >= H
        lit |= ok
    return lit


def solar_delta_mrt(alt, dni):
    """Rise in radiant temperature of a seated person in the direct beam (SolarCal, direct only)."""
    from pythermalcomfort.models import solar_gain
    if alt <= 0 or dni <= 0:
        return 0.0
    g = solar_gain(sol_altitude=min(alt, 90), sharp=45, sol_radiation_dir=dni, sol_transmittance=GLASS_BEAM_T,
                   f_svv=0.0, f_bes=1.0, asw=BODY_ABS, posture="sitting")
    return float(g.delta_mrt)


# --- Air flow --------------------------------------------------------------------------
C9 = np.array([(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)])
W9 = np.array([4 / 9] + [1 / 9] * 4 + [1 / 36] * 4)
OPP9 = [0, 3, 4, 1, 2, 7, 8, 5, 6]


def feq(rho, ux, uy):
    cu = 3 * (C9[:, 0, None, None] * ux + C9[:, 1, None, None] * uy)
    return rho * W9[:, None, None] * (1 + cu + 0.5 * cu ** 2 - 1.5 * (ux ** 2 + uy ** 2))


def lbm(fluid, inlets, outlets):
    """Steady 2D flow: fluid mask, inlets {cells: (ux, uy)} in lattice units, outlets (pressure).
    Returns time-averaged ux, uy (lattice units)."""
    ny, nx = fluid.shape
    solid = ~fluid
    ux, uy = np.zeros((ny, nx)), np.zeros((ny, nx))
    f = feq(np.ones((ny, nx)), ux, uy)
    in_r, in_c, in_ux, in_uy = inlets
    out_r, out_c, out_nr, out_nc = outlets
    sx, sy = np.zeros((ny, nx)), np.zeros((ny, nx))
    for step in range(LBM_STEPS):
        rho = f.sum(0)
        ux = (f * C9[:, 0, None, None]).sum(0) / rho
        uy = (f * C9[:, 1, None, None]).sum(0) / rho
        f = np.where(solid[None], f, f - (f - feq(rho, ux, uy)) / LBM_TAU)
        ramp = min(1.0, step / 1000)
        if len(in_r):
            f[:, in_r, in_c] = feq(np.ones((1, len(in_r))), ramp * in_ux[None], ramp * in_uy[None])[:, 0]
        if len(out_r):
            f[:, out_r, out_c] = feq(np.ones((1, len(out_r))), ux[out_nr, out_nc][None], uy[out_nr, out_nc][None])[:, 0]
        for i in range(1, 9):
            f[i] = np.roll(np.roll(f[i], C9[i, 0], axis=1), C9[i, 1], axis=0)
        f[:, solid] = f[OPP9][:, solid]
        if step >= LBM_STEPS - LBM_AVG:
            sx += ux
            sy += uy
    sx[solid] = sy[solid] = 0
    return sx / LBM_AVG, sy / LBM_AVG


def flow_field(g, lay, segs, df, hour):
    """Wind through the plan at the hour, m/s (ux east, uy north), from the openings' AFN flows."""
    room = g["room"]
    fluid = room != ""
    for r_, side, fixed, a0, a1, other in segs:       # walls are solid
        rr, cc, _ = line_cells(g, side, fixed, a0, a1)
        fluid[rr, cc] = False
    for d in lay["doors"]:                             # doors between rooms are open
        a, c = d["rooms"]
        for r_, side, fixed, a0, a1, other in segs:
            if r_ == a and other == c:
                span = d["span_x"] if side in ("north", "south") else d["span_y"]
                lo, hi = min(span), max(span)
                if a0 - 1e-6 <= lo and hi <= a1 + 1e-6:
                    rr, cc, s = line_cells(g, side, fixed, lo, hi)
                    keep = (s > lo) & (s < hi)
                    fluid[rr[keep], cc[keep]] = True
    inl, outl = [], []
    for i, o in enumerate(lay["openings"]):
        k = OPENING_KINDS[o["kind"]]
        if not k["opens"]:
            continue
        name = f"{o['kind']}_{o['room']}_{i}"
        q12, q21 = col(df, name, "AFN Linkage Node 1 to Node 2 Volume Flow Rate [m3/s](Hourly)"), \
                   col(df, name, "AFN Linkage Node 2 to Node 1 Volume Flow Rate [m3/s](Hourly)")
        if q12 is None:
            continue
        q_in = q21[hour] - q12[hour]                   # node 1 is the room, node 2 outdoors
        lo, hi = o["span"]
        area = (hi - lo) * k["height"] * k["opens"]
        host = [s for s in segs if s[0] == o["room"] and s[1] == o["wall"] and s[5] is None
                and s[3] - 1e-6 <= lo and hi <= s[4] + 1e-6]
        if not host:
            continue
        rr, cc, s = line_cells(g, o["wall"], host[0][2], lo, hi)
        keep = (s > lo) & (s < hi)
        rr, cc = rr[keep], cc[keep]
        nx_, ny_ = INWARD[o["wall"]]
        fluid[rr, cc] = True
        if q_in >= 0:
            inl.append((rr, cc, q_in / area * nx_, q_in / area * ny_))
        else:
            outl.append((rr, cc, rr + ny_, cc + nx_))
    inlet = np.zeros(room.shape, bool)                # window cells where outdoor air comes in
    for rr, cc, vx, vy in inl:
        if np.hypot(vx, vy) > 1e-3:
            inlet[rr, cc] = True
    if not inl:
        return np.zeros(room.shape), np.zeros(room.shape), fluid, inlet
    v_max = max(np.hypot(a[2], a[3]) for a in inl)
    if v_max < 1e-3:
        return np.zeros(room.shape), np.zeros(room.shape), fluid, inlet
    scale = LBM_U / v_max
    cat = lambda L, k: np.concatenate([np.atleast_1d(np.broadcast_to(x[k], x[0].shape)) for x in L]) if L else np.zeros(0, int)
    inlets = (cat(inl, 0), cat(inl, 1), cat(inl, 2) * scale, cat(inl, 3) * scale)
    outlets = (cat(outl, 0), cat(outl, 1), cat(outl, 2), cat(outl, 3))
    ux, uy = lbm(fluid, inlets, outlets)
    return ux / scale, uy / scale, fluid, inlet


def fan_field(g, lay, room_fan_on):
    """The ceiling fans' air speed at seat height, m/s: a bell under each running fan, scaled so
    the room's mean is the room model's FAN_AIR_SPEED_MS."""
    v = np.zeros(g["X"].shape)
    for name, r in lay["rooms"].items():
        if not (r["fan"] and room_fan_on):
            continue
        a, b, c, d = max(r["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        cx, cy = (a + c) / 2, (b + d) / 2
        m = g["room"] == name
        bell = FAN_BASE + (1 - FAN_BASE) * np.exp(-((g["X"] - cx) ** 2 + (g["Y"] - cy) ** 2) / FAN_BELL_M ** 2)
        v[m] = bell[m] * FAN_AIR_SPEED_MS / bell[m].mean()
    return v


# --- Air temperature -------------------------------------------------------------------
H_WALL = 3.0          # W/m2K, inside convection at a wall (still air, ISO 6946 / ASHRAE natural convection; chosen)
H_HORIZ = 1.5         # W/m2K each for floor and ceiling (weak, stratified; chosen)
H_FAN_X = 2.0         # convection multiplied by this under a running fan (forced; chosen)
K_STILL = 0.005       # m2/s, eddy diffusivity of room air with no fan (chosen)
K_FAN = 0.05          # m2/s, with the ceiling fan running: it mixes the room (chosen)
RHO_CP = 1.2 * 1005   # J/m3K, air


def air_field(g, lay, fluid, inlet, ux, uy, t_out, wall_t, horiz_t, fan_rooms, zone_t):
    """Air temperature across the plan, °C: steady heat transport in the 2D wind field.

    Each cell's air is carried by the plan's wind (upwind advection), spread by mixing (eddy
    diffusivity, larger under a running fan) and pulled towards the temperature of the walls it
    touches and of the floor and ceiling above and below it (convection). Outdoor air comes in at
    the inflowing windows. Each room's mean is then set to EnergyPlus's room air temperature, so
    the room value and its energy balance stay EnergyPlus's; the map shows only where in the room
    the air is warmer or cooler. A screening map, not 3D CFD.
    wall_t / horiz_t: arrays over the grid (nan where none), fan_rooms: rooms whose fan runs."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve
    H = lay["height_m"]
    ny, nx = fluid.shape
    idx = -np.ones((ny, nx), int)
    cells = np.argwhere(fluid)
    idx[fluid] = np.arange(len(cells))
    fan = np.isin(g["room"], list(fan_rooms))
    rows, cols, vals = [], [], []
    b = np.zeros(len(cells))
    for n, (i, j) in enumerate(cells):
        if inlet[i, j]:                                   # outdoor air coming in
            rows.append(n); cols.append(n); vals.append(1.0); b[n] = t_out
            continue
        k = K_FAN if fan[i, j] else K_STILL
        hx = H_FAN_X if fan[i, j] else 1.0
        diag = 0.0
        walls = 0
        for di, dj, u in ((0, -1, ux[i, j]), (0, 1, -ux[i, j]), (-1, 0, uy[i, j]), (1, 0, -uy[i, j])):
            ii, jj = i + di, j + dj
            if not (0 <= ii < ny and 0 <= jj < nx) or not fluid[ii, jj]:
                walls += 1
                continue
            m = idx[ii, jj]
            c = k / DX ** 2 + max(u, 0.0) / DX           # mixing, + upwind carry when the air comes from there
            rows.append(n); cols.append(m); vals.append(-c)
            diag += c
        a_w = H_WALL * hx * walls / (RHO_CP * DX) if not np.isnan(wall_t[i, j]) else 0.0
        a_h = 2 * H_HORIZ * hx / (RHO_CP * H) if not np.isnan(horiz_t[i, j]) else 0.0
        diag += a_w + a_h
        b[n] = (a_w * wall_t[i, j] if a_w else 0.0) + (a_h * horiz_t[i, j] if a_h else 0.0)
        if diag == 0:                                     # an isolated cell: hold it at the room value
            diag, b[n] = 1.0, zone_t.get(g["room"][i, j], t_out)
        rows.append(n); cols.append(n); vals.append(diag)
    A = coo_matrix((vals, (rows, cols)), shape=(len(cells), len(cells))).tocsr()
    T = np.full((ny, nx), np.nan)
    T[fluid] = spsolve(A, b)
    for name, tz in zone_t.items():                     # the room mean is EnergyPlus's
        m = (g["room"] == name) & ~np.isnan(T)
        if m.any():
            T[m] += tz - T[m].mean()
    T[g["room"] == ""] = np.nan
    return T


# --- All fields ----------------------------------------------------------------------
def cooling_table(t, mrt_range, v_range, rh):
    """ASHRAE 55 cooling effect over a small table of radiant temperatures and air speeds."""
    from pythermalcomfort.models import cooling_effect
    M, V = np.meshgrid(mrt_range, v_range, indexing="ij")
    n = M.size
    ce = cooling_effect(tdb=np.full(n, t), tr=M.ravel(), vr=V.ravel(), rh=np.full(n, rh),
                        met=np.full(n, FAN_MET), clo=np.full(n, FAN_CLO)).ce
    return np.nan_to_num(np.asarray(ce, float), nan=0.0).reshape(M.shape)


def fields(path, hour, p=None, epw=None, party=None, cut_hours=None, lock=None):
    """Every field at one hour of the scored period (0 = 00:00 on its first day)."""
    from scipy.interpolate import RegularGridInterpolator
    lay, p, df = simulate(path, p, epw, party, lock)
    hour = int(min(max(hour, 0), len(df) - 1))
    segs = segments(lay, p)
    g = make_grid(lay)
    hod = hour % 24
    cut = hod in (cut_hours if cut_hours is not None else range(config.CUT_START_HOUR, config.CUT_END_HOUR))
    alt = df["Environment:Site Solar Altitude Angle [deg](Hourly)"].to_numpy()[hour]
    az = df["Environment:Site Solar Azimuth Angle [deg](Hourly)"].to_numpy()[hour]
    dni = df["Environment:Site Direct Solar Radiation Rate per Area [W/m2](Hourly)"].to_numpy()[hour]
    az_b = (az - p.get("orientation_deg", 0.0)) % 360     # sun azimuth in the plan's axes
    d_sun = solar_delta_mrt(alt, dni)

    shape = g["X"].shape
    mrt, t_air, rh, sun = (np.full(shape, np.nan) for _ in range(4))
    room_vals, surf_pts = {}, {}
    for name in lay["rooms"]:
        m = g["room"] == name
        if not m.any():
            continue
        pts = np.column_stack([g["X"][m], g["Y"][m], np.full(m.sum(), SEATED_Z)])
        patches = room_patches(lay, segs, name)
        W, names = view_weights(pts, patches)
        T = []
        for n in names:
            v = col(df, n, "Surface Inside Face Temperature [C](Hourly)")
            T.append(v[hour] if v is not None else np.nan)
        T = np.array(T)
        t_of = dict(zip(names, T))
        surf_pts[name] = [(c, nrm, t_of[n]) for c, nrm, _, n in patches if not np.isnan(t_of[n])]
        ok = ~np.isnan(T)
        surf = (W[:, ok] @ T[ok]) / W[:, ok].sum(1)
        lit = sun_on_point(pts, name, lay, p, alt, az_b)
        mrt[m] = surf + lit * d_sun
        sun[m] = lit
        z = zone_id(name)
        t_air[m] = df[f"{z}:Zone Mean Air Temperature [C](Hourly)"].to_numpy()[hour]
        rh[m] = df[f"{z}:Zone Air Relative Humidity [%](Hourly)"].to_numpy()[hour]
        room_vals[name] = {"t": float(t_air[m][0]), "rh": float(rh[m][0]),
                           "mrt_room": float(df[f"{z}:Zone Mean Radiant Temperature [C](Hourly)"].to_numpy()[hour]),
                           "mrt_mean": float(mrt[m].mean()), "mrt_min": float(mrt[m].min()),
                           "mrt_max": float(mrt[m].max())}

    ux, uy, fluid, inlet = flow_field(g, lay, segs, df, hour)
    v_fan = fan_field(g, lay, not cut)
    # surface temperatures next to each cell: the nearest wall patch (averaged over the wall's height)
    # and the floor and ceiling patches above and below it
    from scipy.spatial import cKDTree
    wall_t, horiz_t = np.full(shape, np.nan), np.full(shape, np.nan)
    for name, sp in surf_pts.items():
        m = g["room"] == name
        xy = np.column_stack([g["X"][m], g["Y"][m]])
        vert = [(c[:2], t) for c, nrm, t in sp if nrm[2] == 0]
        hor = [(c[:2], t) for c, nrm, t in sp if nrm[2] != 0]
        if vert:
            keys = sorted({tuple(np.round(c, 3)) for c, _ in vert})
            col_t = {k: [] for k in keys}
            for c, t in vert:
                col_t[tuple(np.round(c, 3))].append(t)
            tree = cKDTree(np.array(keys))
            _, k_ = tree.query(xy)
            wall_t[m] = np.array([np.mean(col_t[keys[q]]) for q in range(len(keys))])[k_]
        if hor:
            tree = cKDTree(np.array([c for c, _ in hor]))
            _, k_ = tree.query(xy, k=min(2, len(hor)))     # the floor and the ceiling patch at the point
            ht = np.array([t for _, t in hor])
            horiz_t[m] = ht[k_].mean(1) if k_.ndim == 2 else ht[k_]
    fan_rooms = [n for n, r in lay["rooms"].items() if r["fan"] and not cut]
    t_air = air_field(g, lay, fluid, inlet, ux, uy,
                      float(df["Environment:Site Outdoor Air Drybulb Temperature [C](Hourly)"].to_numpy()[hour]),
                      wall_t, horiz_t, fan_rooms, {n: v["t"] for n, v in room_vals.items()})
    wind = np.hypot(ux, uy)
    speed = np.hypot(wind, v_fan)
    inside = g["room"] != ""
    speed[~inside] = np.nan
    wind[~inside] = np.nan

    felt = np.full(shape, np.nan)
    for name, rv in room_vals.items():
        m = g["room"] == name
        lo, hi = np.floor(mrt[m].min()) - 1, np.ceil(mrt[m].max()) + 1
        mr = np.linspace(lo, hi, 8)
        vr = np.array([0.1, 0.2, 0.4, 0.7, 1.0, 1.5, 2.0, 3.0, 4.0])
        tab = RegularGridInterpolator((mr, vr), cooling_table(rv["t"], mr, vr, rv["rh"]))
        v_pt = np.clip(speed[m], STILL_MS, vr[-1])
        ce = tab(np.column_stack([mrt[m], v_pt]))
        felt[m] = heat_index_c(rv["t"] + 0.5 * (mrt[m] - rv["mrt_room"]) - ce, rv["rh"])
        rv.update(speed_mean=float(speed[m].mean()), felt_mean=float(felt[m].mean()),
                  felt_min=float(felt[m].min()), felt_max=float(felt[m].max()))
    return {"lay": lay, "segs": segs, "grid": g, "hour": hour, "cut": cut,
            "sun": {"alt": float(alt), "az": float(az), "dni": float(dni), "delta_mrt": d_sun},
            "outdoor": {"t": float(df["Environment:Site Outdoor Air Drybulb Temperature [C](Hourly)"].to_numpy()[hour]),
                        "wind_ms": float(df["Environment:Site Wind Speed [m/s](Hourly)"].to_numpy()[hour]),
                        "wind_deg": float(df["Environment:Site Wind Direction [deg](Hourly)"].to_numpy()[hour])},
            "air": t_air, "rh": rh, "mrt": mrt, "sun_patch": sun, "ux": ux, "uy": uy, "speed": speed, "wind": wind,
            "felt": felt, "rooms": room_vals}


# --- Pictures ----------------------------------------------------------------------------
KINDS = {
    "speed": {"label": "Air speed", "unit": "[m s$^{-1}$]", "lo": 0.0, "hi": 2.0, "arrows": True},
    "wind": {"label": "Wind (no fans)", "unit": "[m s$^{-1}$]", "lo": 0.0, "hi": 1.0, "arrows": True},
    "mrt": {"label": "Radiant temperature", "unit": "[°C]", "lo": None, "hi": None, "arrows": False},
    "felt": {"label": "Felt heat (heat index)", "unit": "[°C]", "lo": 30.0, "hi": 50.0, "arrows": False},
    "air": {"label": "Air temperature", "unit": "[°C]", "lo": None, "hi": None, "arrows": False},
    "rh": {"label": "Relative humidity", "unit": "[%]", "lo": None, "hi": None, "arrows": False},
}


def hour_label(hour):
    day = config.RUN_START[1] + hour // 24
    return f"{day} May, {hour % 24:02d}:00"


def render(F, kind, out_png, title=None, levels=15):
    """A CFD-style plan: filled contours, black walls, windows and doors, arrows, scale on the left."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import colors

    g, lay, segs = F["grid"], F["lay"], F["segs"]
    k = KINDS[kind]
    Z = np.ma.masked_invalid(F[kind])
    vals = F[kind]
    if kind in ("mrt", "felt") and np.nansum(F["sun_patch"]) > 0:
        vals = np.where(F["sun_patch"] == 1, np.nan, vals)     # the scale for the shade; sun patches go off the top
    lo = k["lo"] if k["lo"] is not None else np.floor(np.nanmin(vals))
    hi = k["hi"] if k["hi"] is not None else np.ceil(np.nanmax(vals)) + 1
    if hi - lo < 1:
        lo, hi = lo - 0.5, hi + 0.5
    lv = np.linspace(lo, hi, levels)
    cmap = plt.get_cmap("jet", levels - 1)
    norm = colors.BoundaryNorm(lv, cmap.N)

    X, Y = g["X"], g["Y"]
    w, h = X.max() - X.min(), Y.max() - Y.min()
    fw, fh = 2.2 + w * 0.9, 1.3 + h * 0.9
    fig = plt.figure(figsize=(fw, fh), dpi=170)
    L = 1.9 / fw
    ax = fig.add_axes([L, 0.07, 0.98 - L, 0.84])
    ax.contourf(X, Y, np.clip(Z, lo, hi), levels=lv, cmap=cmap, norm=norm, extend="neither")
    if k["arrows"]:
        step = 4
        U, V = F["ux"][::step, ::step], F["uy"][::step, ::step]
        S = np.hypot(U, V)
        m = (S > 0.02) & (g["room"][::step, ::step] != "")
        ax.quiver(X[::step, ::step][m], Y[::step, ::step][m], (U / np.maximum(S, 1e-9))[m],
                  (V / np.maximum(S, 1e-9))[m], scale=55, width=0.0018, headwidth=4, color="#222")

    # walls, openings, doors
    holes = []
    for i, o in enumerate(lay["openings"]):
        holes.append((o["room"], o["wall"], *o["span"], o["kind"]))
    for d in lay["doors"]:
        holes.append((d["rooms"][0], None, d["span_x"], d["span_y"], "door", d["rooms"][1]))
    for room, side, fixed, a0, a1, other in segs:
        if other not in (None, "party") and room > other:
            continue
        lw = 4.5 if other in (None, "party") else 2.5
        cuts = []
        for hh in holes:
            if hh[4] == "door":
                if other is None or other == "party" or {room, other} != {hh[0], hh[5]}:
                    continue
                span = hh[2] if side in ("north", "south") else hh[3]
                cuts.append((min(span), max(span), "door"))
            elif hh[0] == room and hh[1] == side and other is None:
                cuts.append((hh[2], hh[3], hh[4]))
        pos = a0
        for c0, c1, kd in sorted(cuts):
            if c0 < a0 - 1e-6 or c1 > a1 + 1e-6:
                continue
            _wall(ax, side, fixed, pos, c0, lw)
            if kd in ("window", "ventilator"):
                for off in (-0.05, 0.05):
                    _wall(ax, side, fixed + off, c0, c1, 0.8, "#111")
            elif kd == "balcony_door":
                _wall(ax, side, fixed, c0, c1, 0.8, "#111", ls=(0, (2, 2)))
            pos = c1
        _wall(ax, side, fixed, pos, a1, lw)
    for bal in lay.get("balconies", []):
        x0, y0, x1, y1 = lay["rooms"][bal["room"]]["rects"][0]
        dpt = bal["depth_m"]
        rect = {"north": (x0, y1, x1 - x0, dpt), "south": (x0, y0 - dpt, x1 - x0, dpt),
                "east": (x1, y0, dpt, y1 - y0), "west": (x0 - dpt, y0, dpt, y1 - y0)}[bal["wall"]]
        ax.add_patch(plt.Rectangle(rect[:2], rect[2], rect[3], fill=False, hatch="....", lw=0.6, ec="#888"))
    for name, rv in F["rooms"].items():
        r = max(lay["rooms"][name]["rects"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        ax.text((r[0] + r[2]) / 2, r[3] - 0.25, name.replace("_", " "), ha="center", va="top", fontsize=7,
                color="#111", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))
    ax.set_aspect("equal")
    ax.set_xlim(X.min() - 0.3, X.max() + 0.3)
    ax.set_ylim(Y.min() - 0.3, Y.max() + 0.3)
    ax.axis("off")
    # north arrow and scale bar
    rot = np.radians(lay.get("orientation_deg", 0.0) or 0.0)
    nx0, ny0 = X.max() - 0.2, Y.min() + 0.2
    ax.annotate("N", xy=(nx0 - 0.6 * np.sin(-rot), ny0 + 0.6 * np.cos(rot)), xytext=(nx0, ny0),
                ha="center", fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.plot([X.min(), X.min() + 2], [Y.min() - 0.1] * 2, color="k", lw=1.2)
    ax.text(X.min() + 1, Y.min() - 0.2, "2 m", ha="center", va="top", fontsize=6)

    cax = fig.add_axes([0.25 / fw, 0.25, 0.22 / fw, 0.55])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, ticks=lv)
    cb.ax.yaxis.set_ticks_position("right")
    ticks = [f"{v:.2f}" if kind in ("speed", "wind") else f"{v:.1f}" for v in lv]
    if np.nanmax(F[kind]) > hi + 1e-6:
        ticks[-1] = "≥ " + ticks[-1]
    cb.ax.set_yticklabels(ticks, fontsize=7)
    if kind == "felt":                        # the 41 C safe limit
        cb.ax.axhline(41.0, color="black", lw=2)
        cb.ax.text(-0.3, 41.0, "41 limit", transform=cb.ax.get_yaxis_transform(), ha="right", va="center", fontsize=6)
    fig.text(0.2 / fw, 0.83, k["label"], fontsize=9)
    fig.text(0.2 / fw, 0.20, k["unit"], fontsize=8)
    sub = (f"{hour_label(F['hour'])}   outdoor {F['outdoor']['t']:.1f} °C, wind {F['outdoor']['wind_ms']:.1f} m/s "
           f"from {F['outdoor']['wind_deg']:.0f}°   {'fans not included' if kind == 'wind' else 'power cut: fans off' if F['cut'] else 'fans on'}")
    fig.text(L, 0.965, title or lay["name"], fontsize=10, weight="bold")
    fig.text(L, 0.935, sub, fontsize=7, color="#444")
    note = {"wind": "2D flow on a 0.1 m grid driven by the window flows of EnergyPlus's AirflowNetwork (screening, not 3D CFD)",
            "speed": "2D flow on a 0.1 m grid driven by EnergyPlus window flows + ceiling fans (screening, not 3D CFD)",
            "mrt": "Seated person, 0.6 m: surface temperatures by view, + sun through the windows (SolarCal)",
            "felt": "Heat index of the room air, with the point's radiant temperature and air speed (ASHRAE 55)",
            "air": "Air carried by the 2D wind, mixed (fans), warmed or cooled by each surface; room mean = EnergyPlus (screening)",
            "rh": "Zone relative humidity, one value per room (EnergyPlus, well mixed)"}[kind]
    fig.text(L, 0.02, note, fontsize=6, color="#666")
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor="white")
    plt.close(fig)
    return out_png


def _wall(ax, side, fixed, a0, a1, lw, color="black", ls="-"):
    if a1 - a0 <= 1e-6:
        return
    if side in ("north", "south"):
        ax.plot([a0, a1], [fixed, fixed], color=color, lw=lw, solid_capstyle="projecting", ls=ls)
    else:
        ax.plot([fixed, fixed], [a0, a1], color=color, lw=lw, solid_capstyle="projecting", ls=ls)


def grids_json(F, kinds=("speed", "wind", "mrt", "felt", "air", "rh"), step=1):
    """The fields for the web tool: plan origin, cell size, rows of values (null outside rooms)."""
    g = F["grid"]
    def rows(a):
        a = np.round(a[::step, ::step], 2)
        return [[None if np.isnan(v) else float(v) for v in r] for r in a]
    out = {"x0": g["x0"], "y0": g["y0"], "dx": DX * step, "ny": g["X"][::step].shape[0], "nx": g["X"][0, ::step].shape[0],
           "hour": F["hour"], "label": hour_label(F["hour"]), "cut": F["cut"], "sun": F["sun"], "outdoor": F["outdoor"],
           "rooms": F["rooms"], "fields": {k: rows(F[k]) for k in kinds}}
    ux, uy = F["ux"][::step, ::step], F["uy"][::step, ::step]
    out["flow"] = {"ux": np.round(ux, 3).tolist(), "uy": np.round(uy, 3).tolist()}
    return out
