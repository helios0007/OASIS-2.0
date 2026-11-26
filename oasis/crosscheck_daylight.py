"""Cross-check of the daylight pipeline (oasis/daylight_rad.py) against exact answers, in the spirit
of CIE 171:2006 (test cases for lighting programs): sky light through unglazed openings in a room
with black surfaces, so every lux comes straight from the sky or the sun and the answer can be
computed exactly.

The Radiance side is OASIS's own pipeline: the same sky (daylight_rad.SKY: ground + Reinhart 145
patches), rfluxmtx with the same RAD_PARAMS, the same RGB->lux weights. The exact side integrates the
sky luminance seen through the opening (a 400 x 400 grid on the opening: E = sum L cos(t_point)
cos(t_opening) dA / r^2), independent of Radiance.

  roof     6 x 6 x 3 m room, 1.5 x 1.5 m opening in the middle of the ceiling; points along the
           centre line 0.8 m above the floor (CIE 171 5.9 type: sky component under a roof opening)
  facade   2 x 1.5 m opening in the south wall, sill 1.0 m; points 0.5-5.5 m into the room on its
           centre line (CIE 171 5.11 type: sky component of a facade opening)
  skies    uniform (CIE 171's uniform sky) and CIE standard overcast (L = Lz (1 + 2 sin a) / 3)
  sun      the roof room with the noon sun of 21 March in Chennai (gendaymtx, direct only): the mean
           illuminance over the floor must equal the sun's unobstructed horizontal lux (same sun
           vector, one point under an open sky) x opening area / floor area. The
           point values are not compared: the two-phase method spreads the sun over its Reinhart
           patch (about 12 degrees), which is the method's known limit for sun patches.

Daylight factor (DF, %) = indoor / unobstructed horizontal illuminance under the same sky.
"""
import math
import tempfile
from pathlib import Path

import numpy as np

from oasis import daylight_rad as dr

L_ROOM, W_ROOM, H_ROOM = 6.0, 6.0, 3.0
Z_WP = 0.8
ROOF = (2.25, 3.75, 2.25, 3.75)          # x0, x1, y0, y1 of the ceiling opening
FACADE = (2.0, 4.0, 1.0, 2.5)            # x0, x1, z0, z1 of the south-wall (y = 0) opening
BLACK = "void plastic black\n0\n0\n5 0 0 0 0 0\n"


def holed(name, plane, a0, a1, b0, b1, hole):
    """A rectangle with a rectangular hole, as four polygons. plane(a, b) -> (x, y, z)."""
    h0, h1, k0, k1 = hole
    parts = [(a0, h0, b0, b1), (h1, a1, b0, b1), (h0, h1, b0, k0), (h0, h1, k1, b1)]
    return "".join(dr.rect(f"{name}{i}", "black", [plane(a, b) for a, b in ((p0, q0), (p1, q0), (p1, q1), (p0, q1))])
                   for i, (p0, p1, q0, q1) in enumerate(parts) if p1 > p0 and q1 > q0)


def room(case):
    L, W, H = L_ROOM, W_ROOM, H_ROOM
    s = BLACK + dr.rect("floor", "black", [(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)])
    walls = {"north": [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)], "east": [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
             "west": [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)], "south": [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)]}
    for n, pts in walls.items():
        if case == "facade" and n == "south":
            s += holed("south", lambda a, b: (a, 0.0, b), 0, L, 0, H, FACADE)
        else:
            s += dr.rect(n, "black", pts)
    if case == "roof":
        s += holed("ceiling", lambda a, b: (a, b, H), 0, L, 0, W, ROOF)
    else:
        s += dr.rect("ceiling", "black", [(0, 0, H), (L, 0, H), (L, W, H), (0, W, H)])
    return s


def points(case):
    if case == "roof":
        return [(x, 3.0, Z_WP) for x in np.arange(3.0, 5.51, 0.5)]
    return [(3.0, y, Z_WP) for y in np.arange(0.5, 5.51, 0.5)]


def coefficients(scene, pts):
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "scene.rad").write_text(scene)
        Path(tmp, "sky.rad").write_text(dr.SKY)
        stdin = "".join(f"{x:.4f} {y:.4f} {z:.4f} 0 0 1\n" for x, y, z in pts).encode()
        raw = dr.run_tool(["rfluxmtx", "-faa", "-I+", "-y", len(pts), *dr.RAD_PARAMS, "-", "sky.rad", "scene.rad"], stdin=stdin, cwd=tmp)
    return dr.read_matrix(raw)                                   # (points, 146, 3)


def lux(dc, sky):
    """dc (points, 146, 3) x sky (146, 3) -> lux."""
    return dr.EFFICACY * sum(w * dc[:, :, c] @ sky[:, c] for c, w in enumerate(dr.LUM))


def overcast_rel(alt):
    return (1 + 2 * np.sin(alt)) / 3


def exact_df(case, p, sky, n=400):
    """Daylight factor (%) at point p: the sky seen through the opening, integrated on a fine grid."""
    x, y, z = p
    if case == "roof":
        x0, x1, y0, y1 = ROOF
        u, v = np.meshgrid(np.linspace(x0, x1, n + 1)[:-1] + (x1 - x0) / n / 2, np.linspace(y0, y1, n + 1)[:-1] + (y1 - y0) / n / 2)
        dx, dy, dz = u - x, v - y, np.full_like(u, H_ROOM - z)
        da = (x1 - x0) * (y1 - y0) / n / n
        cos_o = dz
    else:
        x0, x1, z0, z1 = FACADE
        u, w = np.meshgrid(np.linspace(x0, x1, n + 1)[:-1] + (x1 - x0) / n / 2, np.linspace(z0, z1, n + 1)[:-1] + (z1 - z0) / n / 2)
        dx, dy, dz = u - x, np.full_like(u, -y), w - z
        da = (x1 - x0) * (z1 - z0) / n / n
        cos_o = -dy
    r = np.sqrt(dx * dx + dy * dy + dz * dz)
    alt = np.arcsin(dz / r)
    rel = np.ones_like(r) if sky == "uniform" else overcast_rel(alt)
    e = np.sum(rel * (dz / r) * (cos_o / r) * da / r ** 2)
    e_open = math.pi if sky == "uniform" else 7 * math.pi / 9      # unobstructed horizontal, same luminance scale
    return 100 * e / e_open


def sky_vector(sky):
    """(146, 3) radiance of each patch, ground 0, and its unobstructed horizontal illuminance (lux)."""
    if sky == "uniform":
        v = np.ones((146, 3)); v[0] = 0
        return v, dr.EFFICACY * math.pi
    v = dr.read_matrix(dr.run_tool(["genskyvec", "-m", "1"], stdin=dr.run_tool(["gensky", "3", "21", "12", "-c", "-B", "55.866"])))[:, 0, :]
    v = v.copy(); v[0] = 0
    return v, dr.OVERCAST_LUX


def sun_check():
    """Floor-mean illuminance from the noon sun through the roof opening vs flux / floor area."""
    lat, lon, mer, dni = 13.0, 80.2, 82.5, 800.0
    wea = f"place chennai\nlatitude {lat}\nlongitude {-lon}\ntime_zone {-mer}\nsite_elevation 0\nweather_data_file_units 1\n3 21 12.0 {dni} 0\n"
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "sun.wea").write_text(wea)
        sun = dr.read_matrix(dr.run_tool(["gendaymtx", "-m", "1", "-d", "sun.wea"], cwd=tmp))[:, 0, :]
        info = dr.run_tool(["gensky", "3", "21", "12", "-a", str(lat), "-o", str(-lon), "-m", str(-mer)]).decode(errors="replace")
    alt = next(float(l.split()[-2]) for l in info.splitlines() if "Solar altitude" in l)
    g = np.arange(0.125, L_ROOM, 0.25)
    pts = [(x, y, 0.01) for x in g for y in g]
    e = lux(coefficients(room("roof"), pts), sun)
    # the sun's lux on an unobstructed horizontal plane, from the same sun vector (gendaymtx turns
    # direct normal W/m2 into luminance with the Perez efficacy, then divides by 179)
    open_h = float(lux(coefficients(BLACK
                                    + dr.rect("far", "black", [(-1, -1, -50), (1, -1, -50), (1, 1, -50), (-1, 1, -50)]), [(0, 0, 0)]), sun)[0])
    x0, x1, y0, y1 = ROOF
    exact = open_h * (x1 - x0) * (y1 - y0) / (L_ROOM * W_ROOM)
    return {"solar_altitude_deg": round(alt, 1), "direct_normal_w_m2": dni, "unobstructed_horizontal_lux": round(open_h),
            "direct_efficacy_lm_w": round(open_h / (dni * math.sin(math.radians(alt))), 1), "floor_mean_lux_radiance": round(float(e.mean())),
            "floor_mean_lux_exact": round(exact), "diff_pct": round(100 * (e.mean() - exact) / exact, 1),
            "peak_lux_radiance": round(float(e.max())), "peak_lux_exact": round(open_h)}


def check():
    rows = []
    for case in ("roof", "facade"):
        pts = points(case)
        dc = coefficients(room(case), pts)
        for sky in ("uniform", "overcast"):
            vec, e_h = sky_vector(sky)
            df_rad = 100 * lux(dc, vec) / e_h
            for p, d in zip(pts, df_rad):
                ex = exact_df(case, p, sky)
                rows.append({"case": case, "sky": sky, "x_m": round(p[0], 2), "y_m": round(p[1], 2),
                             "df_radiance": round(float(d), 3), "df_exact": round(ex, 3), "diff_df": round(float(d) - ex, 3),
                             "diff_pct": round(100 * (float(d) - ex) / ex, 1) if ex > 0.05 else None})
    big = [r for r in rows if r["df_exact"] >= 0.5]
    return {"reference": "exact integration of the sky through the opening (CIE 171:2006 test-case style: black room, unglazed opening)",
            "radiance": f"OASIS pipeline: rfluxmtx {' '.join(dr.RAD_PARAMS)}, Reinhart 145 sky patches",
            "rows": rows, "max_abs_diff_df": round(max(abs(r["diff_df"]) for r in rows), 3),
            "mean_abs_diff_pct_df_over_0_5": round(float(np.mean([abs(r["diff_pct"]) for r in big])), 1),
            "max_abs_diff_pct_df_over_0_5": round(float(max(abs(r["diff_pct"]) for r in big)), 1), "n": len(rows),
            "sun": sun_check()}


if __name__ == "__main__":
    import json
    r = check()
    for x in r["rows"]:
        print(x)
    print({k: v for k, v in r.items() if k != "rows"})
