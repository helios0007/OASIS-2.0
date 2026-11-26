"""One description of the flat for the sun (oasis/building_sun.py) and daylight (oasis/daylight_rad.py)
modules, the same for the single room (oasis/build_idf.py) and a room-by-room plan (oasis/build_layout.py).

In the flat's own axes, metres, floor at z = 0: x runs along the length (east at orientation 0),
y north. The orientation turns the whole flat (building_sun.frame).

    rooms:     {name: [(x0, y0, x1, y1), ...]}      floor rectangles
    walls:     [{side, fixed, a0, a1, kind}]        kind: "outside", "party" (next flat) or "inner";
               fixed = y for north/south walls, x for east/west; a0..a1 along the wall (x or y)
    openings:  [{side, fixed, lo, hi, z0, z1, glass, depth}]   in outside walls; depth = overhang
    doors:     [{side, fixed, lo, hi, z0, z1}]      open doorways between rooms (holes, for daylight)
    height_m, top (the roof is outside), box (x0, y0, x1, y1)
"""
from oasis import build_layout as bl
from oasis.build_idf import window_sizes

SIDES = ("north", "east", "south", "west")


def single_room(p):
    """The box room: four walls (shared ones as party), the centred windows of window_sizes."""
    L, W, H = p["length_m"], p["width_m"], p["height_m"]
    shared = set(p.get("shared_walls", ()))
    fixed = {"south": 0.0, "north": W, "west": 0.0, "east": L}
    span = {"south": L, "north": L, "west": W, "east": W}
    walls = [{"side": s, "fixed": fixed[s], "a0": 0.0, "a1": span[s], "kind": "party" if s in shared else "outside"}
             for s in SIDES]
    openings = []
    for side, (w, h) in window_sizes(p).items():
        lo = (span[side] - w) / 2
        openings.append({"side": side, "fixed": fixed[side], "lo": lo, "hi": lo + w, "z0": (H - h) / 2,
                         "z1": (H + h) / 2, "glass": True, "depth": p.get("shading_depth_m", 0) or 0})
    return {"rooms": {"room": [(0.0, 0.0, L, W)]}, "walls": walls, "openings": openings, "doors": [],
            "height_m": H, "top": p.get("floor", "top") == "top", "box": (0.0, 0.0, L, W)}


def plan(path, p, party=None):
    """A room-by-room plan (.3dm or JSON), its walls split as build_layout does (party walls,
    'windowless' party mode), its windows, outside doors (opaque) and doorways between rooms."""
    lay = bl.load_layout(path)
    rooms, H = lay["rooms"], lay["height_m"]
    segs = bl.split_party(bl.wall_segments(rooms), lay.get("party_walls", []))
    if party == "windowless":
        segs = bl.windowless_party(segs, lay["openings"])
    walls = []
    for room, side, fixed, a0, a1, other in segs:
        if other is None:
            kind = "outside"
        elif other == "party":
            kind = "party"
        elif room < other:                   # an inner wall is listed once from each room: keep one
            kind = "inner"
        else:
            continue
        walls.append({"side": side, "fixed": fixed, "a0": a0, "a1": a1, "kind": kind})

    balcony = {(b["room"], b["wall"]): b["depth_m"] for b in lay.get("balconies", [])}
    openings = []
    for o in lay["openings"]:
        kind = bl.OPENING_KINDS[o["kind"]]
        lo, hi = o["span"]
        host = [s for s in segs if s[0] == o["room"] and s[1] == o["wall"] and s[5] is None
                and s[3] - 1e-6 <= lo and hi <= s[4] + 1e-6]
        if not host:
            continue                         # a shut entrance in a party wall: wall (as build_layout)
        openings.append({"side": o["wall"], "fixed": host[0][2], "lo": lo, "hi": hi, "z0": kind["sill"],
                         "z1": kind["sill"] + kind["height"], "glass": kind["surface"] == "Window",
                         "depth": balcony.get((o["room"], o["wall"]), 0.0) + (p.get("shading_depth_m", 0) or 0)})

    doors = []
    for d in lay["doors"]:
        a, c = d["rooms"]
        for room, side, fixed, a0, a1, other in segs:
            if room == a and other == c:
                lo, hi = d["span_x"] if side in ("north", "south") else d["span_y"]
                lo, hi = min(lo, hi), max(lo, hi)
                if a0 - 1e-6 <= lo and hi <= a1 + 1e-6:
                    doors.append({"side": side, "fixed": fixed, "lo": lo, "hi": hi, "z0": 0.0, "z1": bl.DOOR_HEIGHT_M})
                    break

    xs = [v for r in rooms.values() for rect in r["rects"] for v in (rect[0], rect[2])]
    ys = [v for r in rooms.values() for rect in r["rects"] for v in (rect[1], rect[3])]
    return {"rooms": {n: [tuple(r) for r in room["rects"]] for n, room in rooms.items()}, "walls": walls,
            "openings": openings, "doors": doors, "height_m": H, "top": p.get("floor", "top") == "top",
            "box": (min(xs), min(ys), max(xs), max(ys))}


def local_xy(side, fixed, a):
    """A point on a wall line (x, y) from its fixed coordinate and its position along the wall."""
    return (a, fixed) if side in ("north", "south") else (fixed, a)


def inside(geom, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for rects in geom["rooms"].values() for x0, y0, x1, y1 in rects)


def room_at(geom, x, y):
    for name, rects in geom["rooms"].items():
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in rects):
            return name
    return None
