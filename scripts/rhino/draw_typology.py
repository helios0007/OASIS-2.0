# Detailed Rhino model of a housing typology (data/typologies/<name>.json): the unit
# alone, or the whole block (all units, every storey, stair cores, verandahs, roof).
# Runs INSIDE Rhino (IronPython 2.7), e.g. from the Rhino MCP or EditPythonScript:
#     TYPOLOGY = r"D:\IAAC\OASIS 2.0\data\typologies\sengulam.json"
#     MODE = "unit"      # or "block"
#     execfile(r"D:\IAAC\OASIS 2.0\rhino\draw_typology.py")
#
# Layers the energy model reads (oasis/read_layout_3dm.py), plan curves at z = 0:
#   MODE "unit":  OASIS::room::<name>, OASIS::window / ventilator / balcony_door / entrance,
#                 OASIS::door, OASIS::balcony, OASIS::party_wall (as a middle unit), OASIS::north
#   MODE "block": the same per unit under OASIS::unit::<id>::..., plus OASIS::unit::<id>::outline
#                 (closed footprint, user text unit / pair / mirror / storeys) and OASIS::core.
#                 No party walls are drawn: the tool finds them from the units next door.
# Everything else is on Detail:: layers (looking only, not read).
import rhinoscriptsyntax as rs, json, io

T = json.load(io.open(TYPOLOGY, encoding="utf-8"))
try:
    MODE
except NameError:
    MODE = "block"

TE, TI, SLAB = 0.23, 0.115, 0.15            # outside wall, partition, slab (m)
FF = T["floor_to_floor_m"]; WH = FF - SLAB  # floor to floor, wall height
PL = T["plinth_m"]; NS = T["storeys"]; PW = T["pair_width_m"]
UW, UD = T["unit_width_m"], T["unit_depth_m"]
PARAPET_H, PARAPET_T, ROOF_PARAPET = 1.0, 0.10, 0.9
KIND = {"window": (0.9, 1.2), "ventilator": (1.8, 0.6), "balcony_door": (0.0, 2.1),
        "entrance": (0.0, 2.1), "door": (0.0, 2.1), "doorway": (0.0, 2.1)}   # sill, height
NORMAL = {"south": (0, -1), "north": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
SWAP = {"east": "west", "west": "east"}
ROOM_COL = {"bedroom": (214, 140, 90), "living": (226, 214, 190), "kitchen": (190, 205, 170),
            "toilet": (150, 170, 175), "other": (200, 200, 200)}
OPEN_COL = {"window": (2, 132, 199), "ventilator": (56, 189, 248), "balcony_door": (234, 88, 12),
            "entrance": (63, 63, 70), "door": (161, 98, 7)}
OUTLINE = [(0, 0), (UW, 0), (UW, 4.38), (4.95, 4.38), (4.95, UD), (0, UD)]   # unit footprint, as drawn


# ---------- helpers ----------
def layer(path, color=None):
    parts = path.split("::")
    for i in range(1, len(parts) + 1):
        p = "::".join(parts[:i])
        if not rs.IsLayer(p):
            rs.AddLayer(parts[i - 1], color if (i == len(parts) and color) else None,
                        parent=("::".join(parts[:i - 1]) or None))
    return path


def clear():
    for lp in sorted([l for l in rs.LayerNames() if l.startswith("OASIS") or l.startswith("Detail")],
                     key=lambda s: -s.count("::")):
        objs = rs.ObjectsByLayer(lp)
        if objs:
            rs.DeleteObjects(objs)
        rs.DeleteLayer(lp)


def box(x0, x1, y0, y1, z0, z1, lp=None):
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1)
    b = rs.AddBox([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    if lp:
        rs.ObjectLayer(b, lp)
    return b


def poly(pts, lp, z=0.0):
    c = rs.AddPolyline([(x, y, z) for x, y in pts] + [(pts[0][0], pts[0][1], z)])
    rs.ObjectLayer(c, lp)
    return c


def edges(r):
    x0, y0, x1, y1 = r
    return {"south": (y0, x0, x1), "north": (y1, x0, x1), "west": (x0, y0, y1), "east": (x1, y0, y1)}


def across(side, fixed, a0, a1, t0, t1, z0, z1, lp=None):
    """Box along a wall line: a0..a1 along it, t0..t1 across it (outward positive)."""
    nx, ny = NORMAL[side]
    if side in ("north", "south"):
        return box(a0, a1, fixed + ny * t0, fixed + ny * t1, z0, z1, lp)
    return box(fixed + nx * t0, fixed + nx * t1, a0, a1, z0, z1, lp)


# ---------- one unit placed in the block ----------
def place(inst):
    dx = inst["pair"] * PW
    m = inst["mirror"]
    fx = lambda x: dx + (PW - x if m else x)
    rect = lambda r: (min(fx(r[0]), fx(r[2])), r[1], max(fx(r[0]), fx(r[2])), r[3])
    rooms = dict((n, {"type": r["type"], "fan": r["fan"], "label": r.get("label", n),
                      "rects": [rect(q) for q in r["rects"]]}) for n, r in T["rooms"].items())
    ops = []
    for o in T["openings"]:
        w = SWAP.get(o["wall"], o["wall"]) if m else o["wall"]
        lo, hi = (sorted([fx(o["lo"]), fx(o["hi"])]) if o["wall"] in ("north", "south") else (o["lo"], o["hi"]))
        ops.append({"room": o["room"], "wall": w, "lo": lo, "hi": hi, "kind": o["kind"]})
    doors = [{"rooms": d["rooms"], "kind": d["kind"], "line": [(fx(x), y) for x, y in d["line"]]} for d in T["doors"]]
    bals = [{"name": b["name"], "rect": rect(b["rect"])} for b in T["balconies"]]
    party = [[(fx(x), y) for x, y in ln] for ln in T["party_walls_as_middle_unit"]]
    outline = [(fx(x), y) for x, y in OUTLINE]
    if m:
        outline.reverse()
    return {"id": inst["id"], "pair": inst["pair"], "mirror": m, "fx": fx, "rooms": rooms,
            "openings": ops, "doors": doors, "balconies": bals, "party": party, "outline": outline}


def opening_line(u, o):
    for x0, y0, x1, y1 in u["rooms"][o["room"]]["rects"]:
        if o["wall"] in ("north", "south") and x0 - 1e-6 <= o["lo"] and o["hi"] <= x1 + 1e-6:
            y = y1 if o["wall"] == "north" else y0
            return (o["lo"], y), (o["hi"], y)
        if o["wall"] in ("east", "west") and y0 - 1e-6 <= o["lo"] and o["hi"] <= y1 + 1e-6:
            x = x1 if o["wall"] == "east" else x0
            return (x, o["lo"]), (x, o["hi"])
    raise ValueError("opening off its room: %s" % o)


# ---------- OASIS plan layers (what the tool reads) ----------
def draw_oasis(u, prefix, with_party):
    for name, r in u["rooms"].items():
        lp = layer(prefix + "::room::" + name, ROOM_COL.get(r["type"]))
        for q in r["rects"]:
            c = poly([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], lp)
            rs.ObjectName(c, name)
            rs.SetUserText(c, "type", r["type"]); rs.SetUserText(c, "fan", "yes" if r["fan"] else "no")
            rs.SetUserText(c, "unit", u["id"])
    for o in u["openings"]:
        lp = layer(prefix + "::" + o["kind"], OPEN_COL[o["kind"]])
        (a, b), (c, d) = opening_line(u, o)
        ln = rs.AddLine((a, b, 0), (c, d, 0)); rs.ObjectLayer(ln, lp)
        rs.SetUserText(ln, "room", o["room"]); rs.SetUserText(ln, "wall", o["wall"])
    lp = layer(prefix + "::door", OPEN_COL["door"])
    for d in u["doors"]:
        (a, b), (c, e) = d["line"]
        ln = rs.AddLine((a, b, 0), (c, e, 0)); rs.ObjectLayer(ln, lp)
        rs.SetUserText(ln, "rooms", ",".join(d["rooms"])); rs.SetUserText(ln, "kind", d["kind"])
    lp = layer(prefix + "::balcony", (120, 113, 108))
    for b in u["balconies"]:
        x0, y0, x1, y1 = b["rect"]
        c = poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], lp); rs.ObjectName(c, b["name"])
    if with_party:
        lp = layer(prefix + "::party_wall", (220, 38, 38))
        for (a, b), (c, d) in u["party"]:
            rs.ObjectLayer(rs.AddLine((a, b, 0), (c, d, 0)), lp)
    lp = layer(prefix + "::outline", (60, 60, 60))
    c = poly(u["outline"], lp); rs.ObjectName(c, u["id"])
    for k, v in (("unit", u["id"]), ("pair", str(u["pair"])), ("mirror", "yes" if u["mirror"] else "no"),
                 ("storeys", str(NS)), ("floor_to_floor_m", str(FF)), ("typology", T["name"])):
        rs.SetUserText(c, k, v)


# ---------- detailed walls, openings, glass, doors, floors of one unit ----------
def segments(rooms):
    out = []
    for name, r in rooms.items():
        for rect in r["rects"]:
            for side, (fixed, a0, a1) in edges(rect).items():
                cover = []
                for other, o in rooms.items():
                    for q in o["rects"]:
                        if q is rect:
                            continue
                        of, b0, b1 = edges(q)[OPP[side]]
                        if abs(of - fixed) < 1e-6 and min(a1, b1) - max(a0, b0) > 1e-6:
                            cover.append((max(a0, b0), min(a1, b1), other))
                cover.sort()
                pos = a0
                for c0, c1, other in cover:
                    if c0 - pos > 1e-6:
                        out.append((name, side, fixed, pos, c0, None))
                    out.append((name, side, fixed, c0, c1, other))
                    pos = max(pos, c1)
                if a1 - pos > 1e-6:
                    out.append((name, side, fixed, pos, a1, None))
    return [s for s in out if s[5] != s[0]]


def overlaps(b1, b2):
    return all(b1[0][i] < b2[6][i] - 1e-6 and b2[0][i] < b1[6][i] - 1e-6 for i in range(3))


def draw_unit_detail(u, zb):
    """Walls zb..zb+WH with the openings cut, glass, jali, door leaves, floor finishes."""
    segs = segments(u["rooms"])
    walls, cuts = [], []
    for room, side, fixed, a0, a1, other in segs:
        if other is None:
            walls.append(across(side, fixed, a0 - TE, a1 + TE, 0, TE, zb, zb + WH, L["ext"]))
        elif room < other:
            walls.append(across(side, fixed, a0 - TI / 2, a1 + TI / 2, -TI / 2, TI / 2, zb, zb + WH, L["int"]))
    for o in u["openings"]:
        host = [s for s in segs if s[0] == o["room"] and s[1] == o["wall"] and s[5] is None
                and s[3] - 1e-6 <= o["lo"] and o["hi"] <= s[4] + 1e-6][0]
        side, fixed = host[1], host[2]
        sill, h = KIND[o["kind"]]
        z0, z1 = zb + sill, zb + sill + h
        cuts.append(across(side, fixed, o["lo"], o["hi"], -0.05, TE + 0.05, z0, z1))
        if o["kind"] == "window":
            across(side, fixed, o["lo"], o["hi"], TE / 2 - 0.003, TE / 2 + 0.003, z0, z1, L["glass"])
            for k in range(1, 6):                                   # MS grille bars
                a = o["lo"] + (o["hi"] - o["lo"]) * k / 6.0
                across(side, fixed, a - 0.006, a + 0.006, TE - 0.02, TE - 0.008, z0, z1, L["frame"])
            across(side, fixed, o["lo"] - 0.05, o["hi"] + 0.05, TE, TE + 0.05, z0 - 0.05, z0, L["frame"])   # sill
        elif o["kind"] == "ventilator":
            across(side, fixed, o["lo"], o["hi"], TE - 0.08, TE, z0, z1, L["jali"])
        else:
            across(side, fixed, o["lo"], o["hi"], 0.0, 0.035, z0, z1, L["door"])
    for d in u["doors"]:
        (ax, ay), (bx, by) = d["line"]
        vertical = abs(ax - bx) < 1e-6
        at, lo, hi = (ax, min(ay, by), max(ay, by)) if vertical else (ay, min(ax, bx), max(ax, bx))
        for room, side, fixed, a0, a1, other in segs:
            if room == d["rooms"][0] and other == d["rooms"][1] and abs(fixed - at) < 1e-6 \
                    and a0 - 1e-6 <= lo and hi <= a1 + 1e-6:
                cuts.append(across(side, fixed, lo, hi, -TI / 2 - 0.05, TI / 2 + 0.05, zb, zb + 2.1))
                if d["kind"] == "door":                          # leaf left ajar against the wall
                    across(side, fixed, lo, hi, TI / 2, TI / 2 + 0.035, zb, zb + 2.1, L["door"])
                break
    failed = 0
    for w in walls:
        wb = rs.BoundingBox(w)
        mine = [c for c in cuts if overlaps(wb, rs.BoundingBox(c))]
        if not mine:
            continue
        lp = rs.ObjectLayer(w)
        res = rs.BooleanDifference([w], [rs.CopyObject(c) for c in mine], True)
        if res:
            for r in res:
                rs.ObjectLayer(r, lp)
        else:
            failed += 1
    rs.DeleteObjects(cuts)
    for name, r in u["rooms"].items():                     # floor finish, coloured by room type
        for x0, y0, x1, y1 in r["rects"]:
            s = rs.AddSrfPt([(x0, y0, zb + 0.005), (x1, y0, zb + 0.005), (x1, y1, zb + 0.005), (x0, y1, zb + 0.005)])
            rs.ObjectLayer(s, layer("Detail::floors::" + r["type"], ROOM_COL.get(r["type"])))
    # rear balcony: parapet, and the side wall that closes it on the unit's outer side
    fx = u["fx"]
    across("north", UD, min(fx(0.23), fx(3.24)), max(fx(0.23), fx(3.24)), -PARAPET_T, 0, zb, zb + PARAPET_H, L["bal"])
    box(fx(0.0), fx(0.23), 6.09, UD, zb, zb + WH, L["ext"])
    return failed


def draw_labels(u, z):
    for name, r in u["rooms"].items():
        x0, y0, x1, y1 = r["rects"][0]
        t = rs.AddText(name.replace("_", " "), ((x0 + x1) / 2, (y0 + y1) / 2, z), 0.18, justification=2 + 131072)
        rs.ObjectLayer(t, L["label"])


# ---------- block parts ----------
def slab_parts(z0, z1, pairs, whole_roof=False):
    """Floor slab of one storey for every pair: the two units, the strip behind the core
    (toilets) and the front landing; the stair well stays open below the roof."""
    out = []
    for p in range(pairs):
        X = p * PW
        if whole_roof:
            out.append(box(X, X + PW, 0, UD, z0, z1, L["slab"]))
            continue
        out.append(box(X, X + UW, 0, UD, z0, z1, L["slab"]))
        out.append(box(X + PW - UW, X + PW, 0, UD, z0, z1, L["slab"]))
        cx0, cy0, cx1, cy1 = T["block"]["core"]
        out.append(box(X + cx0, X + cx1, cy1, UD, z0, z1, L["slab"]))
        out.append(box(X + cx0, X + cx1, cy0, cy0 + 0.9, z0, z1, L["slab"]))
    return out


def draw_stair(X, zb):
    """Dog-leg stair in the core: up along +y on the west half, landing at the back, up along -y."""
    cx0, cy0, cx1, cy1 = T["block"]["core"]
    n, rise, tread = 9, FF / 18.0, 0.25
    xm = X + (cx0 + cx1) / 2
    y_start = cy0 + 0.9
    for i in range(n):
        y = y_start + i * tread
        box(X + cx0, xm - 0.05, y, y + tread, zb + i * rise, zb + (i + 1) * rise, L["stair"])
    yl = y_start + n * tread
    box(X + cx0, X + cx1, yl, cy1, zb + FF / 2 - SLAB, zb + FF / 2, L["stair"])     # mid landing
    for i in range(n):
        y = yl - (i + 1) * tread
        box(xm + 0.05, X + cx1, y, y + tread, zb + FF / 2 + i * rise, zb + FF / 2 + (i + 1) * rise, L["stair"])
    box(xm - 0.05, xm + 0.05, y_start, yl, zb, zb + FF, L["stair"])                 # centre wall
    rs.ObjectLayer(rs.AddLine((xm - 0.6, y_start + 0.1, zb + 1.0), (xm - 0.6, yl - 0.1, zb + FF / 2 + 1.0)), L["frame"])


def draw_verandah(X, zb, ground):
    vx0, vy0, vx1, vy1 = T["block"]["verandah"]
    if ground:
        box(X + vx0, X + vx1, vy0, vy1, 0, zb, L["bal"])                            # raised plinth
        box(X + vx0, X + vx1, vy0 - 0.3, vy0, 0, zb / 2, L["bal"])                  # step
        return
    box(X + vx0, X + vx1, vy0, vy1, zb - SLAB, zb, L["bal"])
    box(X + vx0, X + vx1, vy0, vy0 + PARAPET_T, zb, zb + PARAPET_H, L["bal"])
    box(X + vx0, X + vx0 + PARAPET_T, vy0, vy1, zb, zb + PARAPET_H, L["bal"])
    box(X + vx1 - PARAPET_T, X + vx1, vy0, vy1, zb, zb + PARAPET_H, L["bal"])


def draw_block():
    units = [place(i) for i in T["block"]["units"]]
    pairs = 1 + max(i["pair"] for i in T["block"]["units"])
    for u in units:
        draw_oasis(u, "OASIS::unit::" + u["id"], with_party=False)
    lp = layer("OASIS::core", (120, 120, 120))
    cx0, cy0, cx1, cy1 = T["block"]["core"]
    for p in range(pairs):
        c = poly([(p * PW + cx0, cy0), (p * PW + cx1, cy0), (p * PW + cx1, cy1), (p * PW + cx0, cy1)], lp)
        rs.SetUserText(c, "kind", "stair core, open to the front verandah")
    # typical floor once (ground storey), then copied up
    failed = 0
    floor0 = []
    before = set(rs.AllObjects() or [])
    for u in units:
        failed += draw_unit_detail(u, PL)
    for p in range(pairs):
        draw_stair(p * PW, PL)
    floor0 = [o for o in (rs.AllObjects() or []) if o not in before]
    for s in range(1, NS):
        rs.CopyObjects(floor0, (0, 0, s * FF))
    box(0, pairs * PW, 0, UD, 0, PL, L["slab"])                                     # plinth
    for s in range(1, NS + 1):
        slab_parts(PL + s * FF - SLAB, PL + s * FF, pairs, whole_roof=(s == NS))
    for p in range(pairs):
        for s in range(NS):
            draw_verandah(p * PW, PL + s * FF, ground=(s == 0))
        box(p * PW + T["block"]["verandah"][0], p * PW + T["block"]["verandah"][2],
            T["block"]["verandah"][1], 0, PL + NS * FF - SLAB, PL + NS * FF, L["slab"])   # roof over the top verandah
    top = PL + NS * FF
    W = pairs * PW
    for x0, x1, y0, y1 in ((0, W, 0, 0.12), (0, W, UD - 0.12, UD), (0, 0.12, 0, UD), (W - 0.12, W, 0, UD)):
        box(x0, x1, y0, y1, top, top + ROOF_PARAPET, L["roof"])
    for p in range(pairs):                                                         # stair room on the roof
        box(p * PW + cx0, p * PW + cx1, cy0 + 0.9, cy1, top, top + 2.4, L["roof"])
    for u in units:
        x0 = min(x for x, y in u["outline"]); x1 = max(x for x, y in u["outline"])
        t = rs.AddText(u["id"], ((x0 + x1) / 2, UD / 2, top + 0.05), 1.0, justification=2 + 131072)
        rs.ObjectLayer(t, L["label"])
        draw_labels(u, 0.02)
    return units, failed


def draw_single():
    u = place({"id": "U", "pair": 0, "mirror": False})
    draw_oasis(u, "OASIS", with_party=True)
    failed = draw_unit_detail(u, PL)
    box(0, UW, 0, UD, 0, PL, L["slab"]); box(UW, 4.95, 4.38, UD, 0, PL, L["slab"])
    for z0 in (PL + FF - SLAB,):
        box(0, UW, 0, UD, z0, z0 + SLAB, L["slab"]); box(UW, 4.95, 4.38, UD, z0, z0 + SLAB, L["slab"])
    vx0, vy0, vx1, vy1 = T["block"]["verandah"]
    box(vx0, 4.95, vy0, vy1, PL - SLAB, PL, L["bal"])
    box(vx0, 4.95, vy0, vy0 + PARAPET_T, PL, PL + PARAPET_H, L["bal"])
    box(vx0, 4.95, vy0, vy1, PL + FF - SLAB, PL + FF, L["slab"])
    draw_labels(u, PL + 0.02)
    return [u], failed


clear()
L = {"ext": layer("Detail::walls::outside 230 brick", (236, 222, 170)),
     "int": layer("Detail::walls::partition 115 brick", (214, 205, 180)),
     "glass": layer("Detail::glass", (125, 211, 252)),
     "frame": layer("Detail::grilles and sills", (60, 60, 60)),
     "jali": layer("Detail::jali", (196, 112, 90)),
     "door": layer("Detail::doors", (150, 85, 40)),
     "slab": layer("Detail::slabs", (175, 172, 165)),
     "bal": layer("Detail::balconies and verandahs", (225, 205, 150)),
     "stair": layer("Detail::stair", (160, 160, 155)),
     "roof": layer("Detail::roof", (200, 195, 185)),
     "label": layer("Detail::labels", (40, 40, 40))}
m = rs.AddMaterialToLayer(L["glass"]); rs.MaterialColor(m, (125, 211, 252)); rs.MaterialTransparency(m, 0.6)

units, failed = draw_block() if MODE == "block" else draw_single()
lp = layer("OASIS::north", (0, 0, 0))
Xn = (max(x for u in units for x, y in u["outline"]) + 1.5)
ar = rs.AddLine((Xn, UD - 1.5, 0), (Xn, UD, 0)); rs.ObjectLayer(ar, lp)          # tail -> tip
rs.ObjectLayer(rs.AddPolyline([(Xn - 0.25, UD - 0.4, 0), (Xn, UD, 0), (Xn + 0.25, UD - 0.4, 0)]), lp)
rs.ObjectLayer(rs.AddText("N", (Xn, UD + 0.3, 0), 0.4, justification=2 + 131072), lp)
rs.ZoomExtents(all=True)
print("%s drawn: %d unit(s), failed booleans %d" % (MODE, len(units), failed))
