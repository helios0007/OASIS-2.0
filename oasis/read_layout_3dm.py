"""Rhino plan (.3dm on the OASIS:: layers) -> layout for oasis/build_layout.py.

Layers (see scripts/rhino/draw_layout.py, which draws them from a plan JSON):
  OASIS::room::<name>   closed axis-aligned rectangle(s); user text type, fan (yes/no)
  OASIS::window, ::ventilator, ::balcony_door, ::entrance   line along an outside wall
  OASIS::door           line on a wall two rooms share; user text kind (door / doorway)
  OASIS::balcony        closed rectangle against a room's outside wall
  OASIS::party_wall     line along a wall shared with a neighbour flat or stair core
  OASIS::north          line drawn from tail to tip, pointing north (optional)

Only geometry decides which room and wall an opening, door or balcony belongs
to (user text on those is ignored), so a plan edited or drawn by hand in Rhino
works the same as one drawn by the script. Walls must run along x or y; turn
the building with the north arrow instead.
"""
import math
from pathlib import Path

import rhino3dm

SNAP_M = 0.30          # a line this close to a room edge belongs to it (a 230 mm wall drawn on either face)
OPENING_LAYERS = ("window", "ventilator", "balcony_door", "entrance")
UNIT_TO_M = {"Millimeters": 0.001, "Centimeters": 0.01, "Meters": 1.0, "Feet": 0.3048, "Inches": 0.0254}
ROOM_TYPES = ("bedroom", "living", "kitchen", "toilet", "pooja")


def _points(geom):
    """Corner points of a curve on the plan (z ignored)."""
    if isinstance(geom, rhino3dm.LineCurve):
        return [(geom.PointAtStart.X, geom.PointAtStart.Y), (geom.PointAtEnd.X, geom.PointAtEnd.Y)]
    if isinstance(geom, rhino3dm.PolylineCurve):
        return [(geom.Point(i).X, geom.Point(i).Y) for i in range(geom.PointCount)]
    ok, pl = geom.TryGetPolyline() if hasattr(geom, "TryGetPolyline") else (False, None)
    if ok:
        return [(pl[i].X, pl[i].Y) for i in range(pl.Count)]
    raise ValueError(f"cannot read a {type(geom).__name__} as plan lines")


def _rect(pts, where, tol=1e-3):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if any(min(abs(x - x0), abs(x - x1)) > tol or min(abs(y - y0), abs(y - y1)) > tol for x, y in pts):
        raise ValueError(f"{where}: not a rectangle along x and y (turn the plan with the north arrow instead)")
    return (x0, y0, x1, y1)


def _line(pts, where, tol=1e-3):
    (ax, ay), (bx, by) = pts[0], pts[-1]
    if abs(ax - bx) < tol:
        return "y", ax, min(ay, by), max(ay, by)      # runs along y at x = ax
    if abs(ay - by) < tol:
        return "x", ay, min(ax, bx), max(ax, bx)      # runs along x at y = ay
    raise ValueError(f"{where}: line is not along x or y")


def _room_edges(rooms):
    """Every room edge: (room, side, axis it runs along, fixed coordinate, start, end)."""
    for name, room in rooms.items():
        for x0, y0, x1, y1 in room["rects"]:
            yield name, "south", "x", y0, x0, x1
            yield name, "north", "x", y1, x0, x1
            yield name, "west", "y", x0, y0, y1
            yield name, "east", "y", x1, y0, y1


def _edges_holding(rooms, axis, at, lo, hi):
    """Room edges a line lies on (within SNAP_M across, fully inside along)."""
    tol = 1e-3
    return [(n, s, f) for n, s, ax, f, a0, a1 in _room_edges(rooms)
            if ax == axis and abs(f - at) <= SNAP_M and a0 - tol <= lo and hi <= a1 + tol]


def read_layout_3dm(path):
    """Return a layout in the form oasis.build_layout.load_layout gives (metres, y north)."""
    path = Path(path)
    model = rhino3dm.File3dm.Read(str(path))
    if model is None:
        raise ValueError(f"cannot open {path}")
    k = UNIT_TO_M.get(str(model.Settings.ModelUnitSystem).split(".")[-1], 1.0)
    layer_of = {i: l.FullPath for i, l in enumerate(model.Layers)}

    by_layer = {}
    for obj in model.Objects:
        lp = layer_of.get(obj.Attributes.LayerIndex, "")
        if not lp.startswith("OASIS::") or lp.startswith("OASIS::preview"):
            continue
        if not isinstance(obj.Geometry, rhino3dm.Curve):
            continue          # text, arrow heads drawn as other objects, ...
        pts = [(x * k, y * k) for x, y in _points(obj.Geometry)]
        by_layer.setdefault(lp, []).append((pts, obj.Attributes))

    # Rooms
    rooms = {}
    for lp, items in by_layer.items():
        if not lp.startswith("OASIS::room::"):
            continue
        name = lp.split("::")[2]
        for pts, attr in items:
            room = rooms.setdefault(name, {"rects": []})
            room["rects"].append(_rect(pts, lp))
            t = attr.GetUserString("type")
            if t:
                room["type"] = t
            fan = attr.GetUserString("fan")
            if fan:
                room["fan"] = fan.strip().lower() in ("yes", "true", "1")
    if not rooms:
        raise ValueError(f"{path.name}: no rooms on OASIS::room::<name> layers")
    for name, room in rooms.items():
        room.setdefault("type", next((t for t in ROOM_TYPES if name.startswith(t)), "other"))
        room.setdefault("fan", room["type"] in ("bedroom", "living"))

    # Party walls (read before openings so an opening on one is reported)
    party = [_line(pts, "OASIS::party_wall") for pts, _ in by_layer.get("OASIS::party_wall", [])]

    # Openings in outside walls
    openings = []
    for kind in OPENING_LAYERS:
        for pts, _ in by_layer.get(f"OASIS::{kind}", []):
            axis, at, lo, hi = _line(pts, f"OASIS::{kind}")
            held = _edges_holding(rooms, axis, at, lo, hi)
            outside = [h for h in held if not _shared(rooms, h[0], h[1], h[2], lo, hi)]
            if len(outside) != 1:
                raise ValueError(f"OASIS::{kind} at {_where(axis, at, lo, hi)}: on {len(outside)} outside room walls, "
                                 f"needs exactly one")
            room, side, _ = outside[0]
            openings.append({"room": room, "wall": side, "kind": kind, "span": (lo, hi)})

    # Doors between rooms
    doors = []
    for pts, attr in by_layer.get("OASIS::door", []):
        axis, at, lo, hi = _line(pts, "OASIS::door")
        held = sorted({h[0] for h in _edges_holding(rooms, axis, at, lo, hi)})
        if len(held) != 2:
            raise ValueError(f"OASIS::door at {_where(axis, at, lo, hi)}: touches rooms {held}, needs two")
        doors.append({"rooms": held, "kind": attr.GetUserString("kind") or "door",
                      "span_x": (lo, hi), "span_y": (lo, hi)})

    # Balconies: the room wall the rectangle touches best (largest share of its
    # length along the wall); depth across it
    balconies = []
    for pts, _ in by_layer.get("OASIS::balcony", []):
        bx0, by0, bx1, by1 = _rect(pts, "OASIS::balcony")
        found, best = None, 0.5
        for n, side, axis, f, a0, a1 in _room_edges(rooms):
            lo, hi = (bx0, bx1) if axis == "x" else (by0, by1)
            near = {"west": bx1, "east": bx0, "south": by1, "north": by0}[side]
            share = (min(a1, hi) - max(a0, lo)) / (hi - lo)
            if abs(near - f) <= SNAP_M and share > best:
                found, best = (n, side, (bx1 - bx0) if axis == "y" else (by1 - by0)), share
        if not found:
            raise ValueError("OASIS::balcony: does not touch a room's outside wall")
        balconies.append({"room": found[0], "wall": found[1], "depth_m": found[2]})

    lay = {"name": path.stem.replace("_", " "), "source": str(path), "height_m": 3.0, "rooms": rooms,
           "openings": openings, "doors": doors, "balconies": balconies, "party_walls": party}
    north = by_layer.get("OASIS::north", [])
    lines = [pts for pts, _ in north if len(pts) == 2]
    if lines:
        (ax, ay), (bx, by) = lines[0]
        theta = math.degrees(math.atan2(bx - ax, by - ay))      # north, clockwise from the plan's +y
        lay["orientation_deg"] = round((-theta) % 360, 1)       # EnergyPlus North_Axis of the plan
    return lay


def _shared(rooms, room, side, at, lo, hi):
    """True if another room sits across this edge over the line."""
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}[side]
    axis = "x" if side in ("north", "south") else "y"
    return any(n != room and s == opp and abs(f - at) < 1e-3 and min(a1, hi) - max(a0, lo) > 1e-3
               for n, s, ax, f, a0, a1 in _room_edges(rooms) if ax == axis)


def _where(axis, at, lo, hi):
    return f"{'y' if axis == 'x' else 'x'} = {at:.2f} m, {axis} {lo:.2f}–{hi:.2f} m"


# ---------------------------------------------------------------------------
# Block files: a whole floor with several flats, each on OASIS::unit::<id>::...
# (scripts/rhino/draw_typology.py MODE "block"). The tool lists the flats, the user
# picks one, and extract_unit writes that flat as an ordinary plan file with
# the walls it shares with the flats next door marked as party walls.
# ---------------------------------------------------------------------------
UNIT_PREFIX = "OASIS::unit::"
PARTY_GAP_M = 0.6      # inner faces of two flats this close across a wall = a shared wall (2 x 230 mm leaves)


def _block_objects(model):
    """{unit id: [(rest of layer path, object)]}, plus the shared OASIS:: objects (north, core)."""
    layer_of = {i: l.FullPath for i, l in enumerate(model.Layers)}
    units, shared = {}, []
    for obj in model.Objects:
        lp = layer_of.get(obj.Attributes.LayerIndex, "")
        if lp.startswith(UNIT_PREFIX):
            parts = lp[len(UNIT_PREFIX):].split("::", 1)
            if len(parts) == 2:
                units.setdefault(parts[0], []).append((parts[1], obj))
        elif lp.startswith("OASIS::"):
            shared.append((lp, obj))
    return units, shared


def _unit_rooms(items, k):
    rooms = {}
    for rest, obj in items:
        if rest.startswith("room::") and isinstance(obj.Geometry, rhino3dm.Curve):
            pts = [(x * k, y * k) for x, y in _points(obj.Geometry)]
            rooms.setdefault(rest.split("::")[1], {"rects": []})["rects"].append(_rect(pts, rest))
    return rooms


def _party_lines(rooms, others):
    """Outside edges of this flat's rooms that face another flat's room across a wall."""
    out = []
    for name, side, axis, f, a0, a1 in _room_edges(rooms):
        if _shared(rooms, name, side, f, a0, a1):
            continue
        outward = 1 if side in ("north", "east") else -1
        opp = {"north": "south", "south": "north", "east": "west", "west": "east"}[side]
        for unit, orooms in others.items():
            for n2, s2, ax2, f2, b0, b1 in _room_edges(orooms):
                gap = (f2 - f) * outward
                lo, hi = max(a0, b0), min(a1, b1)
                if s2 == opp and ax2 == axis and 1e-3 < gap <= PARTY_GAP_M and hi - lo > 0.05:
                    out.append({"room": name, "wall": side, "axis": axis, "at": f, "span": (lo, hi), "with": unit})
    return out


def list_units(path):
    """Flats in a block file: id, footprint, rooms, the flats it shares walls with. [] if not a block file."""
    model = rhino3dm.File3dm.Read(str(path))
    if model is None:
        return []
    k = UNIT_TO_M.get(str(model.Settings.ModelUnitSystem).split(".")[-1], 1.0)
    units, _ = _block_objects(model)
    rooms = {u: _unit_rooms(items, k) for u, items in units.items()}
    out = []
    for u in sorted(units):
        if not rooms[u]:
            continue
        outline, info = None, {}
        for rest, obj in units[u]:
            if rest == "outline" and isinstance(obj.Geometry, rhino3dm.Curve):
                outline = [(round(x * k, 3), round(y * k, 3)) for x, y in _points(obj.Geometry)]
                info = dict(obj.Attributes.GetUserStrings())
        party = _party_lines(rooms[u], {o: r for o, r in rooms.items() if o != u})
        rects = [r for room in rooms[u].values() for r in room["rects"]]
        out.append({
            "id": u,
            "rooms": sorted(rooms[u]),
            "floor_area_m2": round(sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in rects), 1),
            "outline": outline or [(min(r[0] for r in rects), min(r[1] for r in rects)),
                                   (max(r[2] for r in rects), max(r[3] for r in rects))],
            "next_to": sorted({p["with"] for p in party}),
            "party_walls": len(party),
            "position": "end of the row" if len({p["with"] for p in party}) < 2 else "middle of the row",
            "storeys": int(info["storeys"]) if info.get("storeys", "").isdigit() else None,
            "typology": info.get("typology"),
        })
    return out


def extract_unit(path, unit, out_path):
    """Write one flat of a block file as a plan file on the plain OASIS:: layers, with its
    party walls (walls shared with the flats next door) drawn on OASIS::party_wall.
    Returns the party walls found."""
    model = rhino3dm.File3dm.Read(str(path))
    if model is None:
        raise ValueError(f"cannot open {path}")
    k = UNIT_TO_M.get(str(model.Settings.ModelUnitSystem).split(".")[-1], 1.0)
    units, shared = _block_objects(model)
    if unit not in units:
        raise ValueError(f"no flat '{unit}' in this file (flats: {', '.join(sorted(units))})")
    rooms = {u: _unit_rooms(items, k) for u, items in units.items()}
    party = _party_lines(rooms[unit], {o: r for o, r in rooms.items() if o != unit})

    out = rhino3dm.File3dm()
    out.Settings.ModelUnitSystem = model.Settings.ModelUnitSystem
    ids = {}

    def layer(full):
        if full not in ids:
            parent, _, name = full.rpartition("::")
            lay = rhino3dm.Layer()
            lay.Name = name
            if parent:
                lay.ParentLayerId = out.Layers[layer(parent)].Id
            ids[full] = out.Layers.Add(lay)
        return ids[full]

    def copy(full, obj):
        attr = rhino3dm.ObjectAttributes()
        attr.LayerIndex = layer(full)
        attr.Name = obj.Attributes.Name or ""
        for key, value in obj.Attributes.GetUserStrings():
            attr.SetUserString(key, value)
        out.Objects.Add(obj.Geometry, attr)

    for rest, obj in units[unit]:
        copy("OASIS::" + rest, obj)
    for lp, obj in shared:
        if lp == "OASIS::north":
            copy(lp, obj)
    for p in party:
        lo, hi = p["span"]
        a, b = ((lo / k, p["at"] / k), (hi / k, p["at"] / k)) if p["axis"] == "x" else ((p["at"] / k, lo / k), (p["at"] / k, hi / k))
        attr = rhino3dm.ObjectAttributes()
        attr.LayerIndex = layer("OASIS::party_wall")
        attr.SetUserString("shared_with", p["with"])
        out.Objects.AddLine(rhino3dm.Point3d(a[0], a[1], 0), rhino3dm.Point3d(b[0], b[1], 0), attr)
    if not out.Write(str(out_path), 8):
        raise ValueError(f"could not write {out_path}")
    return party


def block_context(path):
    """The whole block for the 3D view: every flat's rooms and balconies, the stair cores and
    the storeys, in the block's own coordinates (the same as an extracted flat's plan)."""
    model = rhino3dm.File3dm.Read(str(path))
    if model is None:
        return None
    k = UNIT_TO_M.get(str(model.Settings.ModelUnitSystem).split(".")[-1], 1.0)
    units, shared = _block_objects(model)

    def bbox(obj):
        b = obj.Geometry.GetBoundingBox()
        return [round(b.Min.X * k, 3), round(b.Min.Y * k, 3), round(b.Max.X * k, 3), round(b.Max.Y * k, 3)]

    out = {"units": {}, "cores": [bbox(o) for lp, o in shared if lp.startswith("OASIS::core")]}
    storeys = None
    for u, items in units.items():
        rooms = _unit_rooms(items, k)
        if not rooms:
            continue
        balconies = [bbox(o) for rest, o in items if rest.split("::")[0] == "balcony"]
        for rest, o in items:
            if rest == "outline":
                n = dict(o.Attributes.GetUserStrings()).get("storeys", "")
                storeys = int(n) if n.isdigit() else storeys
        out["units"][u] = {"rooms": {n: [list(map(lambda v: round(v, 3), r)) for r in room["rects"]] for n, room in rooms.items()},
                           "balconies": balconies}
    out["storeys"] = storeys
    return out
