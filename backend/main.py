"""OASIS back end: a small web API around the simulation pipeline.

Run from the project folder:
    python run_server.py
then open http://127.0.0.1:8000

Routes
    GET  /api/health    is the server up?
    GET  /api/options   the choices the front end offers, and the scenario
    POST /api/rhino     upload a .3dm file -> room size and windows
                        (a block file with several flats -> the list of flats to pick from)
    POST /api/rhino/unit   one flat of a block file -> the same answer as /api/rhino for that flat
    POST /api/assess    building parameters -> safe hours + ranked changes + packages
    POST /api/predict   building parameters -> instant surrogate estimate (single room only)
    A room-by-room plan (.3dm on the OASIS:: layers) imported through /api/rhino is
    kept on the server (outputs/plans/); /api/assess with its plan_id then runs the
    multi-room model and also returns 'unit' for the 3D tab.
    Projects (oasis/project.py: one file carrying data from tab to tab)
    GET  /api/projects                     list
    POST /api/projects                     new project at a location (or a preset)
    GET  /api/projects/{id}                the project file
    POST /api/projects/{id}/climate        run the climate analysis (oasis/climate.py)
    GET  /api/projects/{id}/files/{path}   a chart or data file of the project
    GET  /              the simulation workspace (files in frontend/)
"""
import hashlib
import json
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

import config
from oasis.agents import (
    CORE_CAUTION_C, CORE_CRITICAL_C, CORE_LIMIT_C, DEFAULT_AGENTS, MIN_AGE,
    V_IN_ROOM, V_STILL, V_UNDER_FAN, compare_with_heat_index, simulate_household,
)
from oasis import period, scenario
from oasis import building_sun, climate, daylight_rad, flat_geometry, plan_fields, project, zone_maps
from oasis.assess import assess, assess_packages, single_changes
from oasis import costs
from oasis import outages
from oasis import urban
from oasis import exposure
from oasis import urban_env
from oasis import urban_heights
from oasis.box_view import box_unit
from oasis.build_idf import (
    ACTIVITY_W, APPLIANCES_PEAK_W, GLASS_SHGC, GLASS_U,
    INFILTRATION_ACH, MATERIALS, ROOFS, WALLS,
)
from oasis.from_rhino import read_model
from oasis.read_layout_3dm import block_context, extract_unit, list_units
from oasis.labels import LABELS
from oasis.metrics import (BANDS, CAUTION_C, DOSE_LIMIT_ELDERLY_CH, DOSE_LIMIT_YOUNG_CH, FAN_AIR_SPEED_MS,
                           FAN_CREDIT_C, HI_MAX_LIMIT_C, SAFE_LIMIT_C, TEMP_ERROR_C, cut_hours_list, peaks)
from oasis.params import BASELINE, SWEEP_LEVELS
from oasis import surrogate
from oasis.unit import assess_plan, plan_geometry

app = FastAPI(title="OASIS 2.0 Workbench")


@app.middleware("http")
async def disable_static_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# One simulation batch at a time: the model writer (eppy) is not thread-safe.
SIMULATION_LOCK = threading.Lock()
CACHE = {}            # parameters (as text) -> result, so repeats are instant
CACHE_LIMIT = 200
BODY_CACHE = {}       # building + household -> JOS-3 results (~3 s to compute)
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
SAMPLE_RHINO = config.ROOT / "data" / "rhino" / "sample_flat.3dm"
LAYOUT_DIR = config.ROOT / "data" / "layouts"      # bundled room-by-room plans
PLAN_DIR = config.OUT / "plans"                     # imported plans, by content hash


def u_value(layers, r_si=0.13, r_se=0.04):
    """Thermal transmittance U (W/m²·K) of a multi-layer construction."""
    r_layers = sum(MATERIALS[m][0] / MATERIALS[m][1] for m in layers)
    return round(1.0 / (r_si + r_layers + r_se), 2)


def heat_capacity_kj(layers):
    """Areal heat capacity (kJ/m²·K) of a multi-layer construction."""
    cap = sum(MATERIALS[m][0] * MATERIALS[m][2] * MATERIALS[m][3] for m in layers)
    return round(cap / 1000.0, 1)


def load_json_if_exists(path: Path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def period_is_default(chosen):
    try:
        return period.is_default(chosen)
    except ValueError:
        return False


class Building(BaseModel):
    """What the front end sends. Limits keep the model physically sensible."""
    length_m: float = Field(BASELINE["length_m"], ge=2, le=30)    # east-west
    width_m: float = Field(BASELINE["width_m"], ge=2, le=30)      # north-south
    height_m: float = Field(BASELINE["height_m"], ge=2.2, le=6)
    orientation_deg: float = Field(0, ge=0, lt=360)
    floor: str = BASELINE["floor"]
    wall: str = BASELINE["wall"]
    roof: str = BASELINE["roof"]
    roof_solar_absorptance: float = Field(BASELINE["roof_solar_absorptance"], ge=0.05, le=0.95)
    wwr: float = Field(BASELINE["wwr"], ge=0.0, le=0.6)
    shading_depth_m: float = Field(BASELINE["shading_depth_m"], ge=0, le=2)
    night_vent: bool = BASELINE["night_vent"]
    occupants: int = Field(BASELINE["occupants"], ge=1, le=12)
    # Glass area per wall, from a Rhino model. Replaces wwr when given.
    window_area_m2: Optional[dict[str, float]] = None
    # Household for the JOS-3 body model (the check measure), see oasis/agents.py
    agents: Optional[list[dict]] = None
    # A room-by-room plan imported through /api/rhino (then geometry comes from the plan)
    plan_id: Optional[str] = Field(None, pattern=r"^[0-9a-f]{16}$")
    party_walls: Optional[str] = None      # None: as drawn; "windowless": every windowless wall shared
    # Scenario (oasis/scenario.py): outdoor air, the hour the daily power cut starts
    # (None: no cut) and how many hours it lasts (24: no power all week)
    weather: str = scenario.DEFAULT_WEATHER
    # The days tested (oasis/period.py): {"source": "recorded"|"typical", "start", "end"}; None = 1-7 May 2024
    period: Optional[dict] = None
    neighbours: bool = True               # shade from the Neighbourhood zone (any weather), when there is one
    street_coupling: bool = True          # what SOLWEIG passes to a plan flat (oasis/coupling.py), when there is a run
    # Wind pressures on the walls (build_idf.WALL_CP): EnergyPlus's correlation for an isolated
    # building, or the AIVC low-rise table for the site's exposure (sheltered: blocks of the same height around)
    cp_table: str = Field("surface_average", pattern="^(surface_average|exposed|semi_exposed|sheltered)$")
    # Where the flat sits in its building (the Flat step): storey 1 = ground level; None = guessed from
    # the floor level (top: building height minus one storey; middle: half way). Walls shared with other flats.
    storey: Optional[int] = Field(None, ge=1, le=60)
    shared_walls: Optional[list[str]] = None
    cut_start_hour: Optional[int] = Field(config.CUT_START_HOUR, ge=0, le=23)
    cut_length_h: int = Field(1, ge=1, le=24)


def check_choices(b: Building):
    """Reject values the model builder does not know."""
    if b.floor not in ("top", "middle"):
        raise HTTPException(422, f"Unknown floor level '{b.floor}'.")
    if b.wall not in WALLS:
        raise HTTPException(422, f"Unknown wall type '{b.wall}'.")
    if b.roof not in ROOFS:
        raise HTTPException(422, f"Unknown roof type '{b.roof}'.")
    if b.weather not in scenario.available() and not (b.weather == "site" and urban.site()):
        raise HTTPException(422, f"Weather case '{b.weather}' is not available.")
    if b.party_walls not in (None, "windowless"):
        raise HTTPException(422, "party_walls must be empty or 'windowless'.")
    if b.plan_id and not (PLAN_DIR / f"{b.plan_id}.3dm").exists():
        raise HTTPException(404, "The imported plan is no longer on the server. Import it again.")
    if any(side not in ("north", "south", "east", "west") for side in (b.shared_walls or [])):
        raise HTTPException(422, "Shared walls must be north, south, east or west.")
    glazed = {k for k, v in (b.window_area_m2 or {}).items() if v > 0} if b.window_area_m2 else ({"north", "south"} if b.wwr > 0 else set())
    if set(b.shared_walls or []) & glazed and not b.plan_id:
        raise HTTPException(422, f"A shared wall cannot have a window: {', '.join(sorted(set(b.shared_walls) & glazed))}.")
    for side, area in (b.window_area_m2 or {}).items():
        if side not in ("north", "south", "east", "west") or area < 0:
            raise HTTPException(422, "Window areas must be per wall "
                                     "(north, south, east, west) and not negative.")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/options")
def options():
    """Everything the front end needs to draw its form."""
    return {
        "baseline": {**{k: BASELINE[k] for k in Building.model_fields if k in BASELINE},
                     "weather": scenario.DEFAULT_WEATHER, "cut_start_hour": config.CUT_START_HOUR,
                     "cut_length_h": 1},
        "choices": [
            {"key": key, "title": title,
             "options": [{"value": value, "label": labels[value]}
                         for value in SWEEP_LEVELS[key]]}
            for key, (title, labels) in LABELS.items()
        ],
        "scenario": {
            "city": "Chennai",
            "first_day": config.RUN_START[1], "last_day": config.RUN_END[1],
            "month": "May",
            "cut_start_hour": config.CUT_START_HOUR,
            "cut_end_hour": config.CUT_END_HOUR,
            "safe_limit_c": SAFE_LIMIT_C,
            "temp_error_c": TEMP_ERROR_C,   # model error band on every score (metrics.TEMP_ERROR_C)
            "cut_lengths": scenario.CUT_LENGTHS,
            # measured outage profile (scripts/data/get_outages.py); None until the ESMI files are supplied
            "measured_outages": outages.measured(),
            "dose": {"caution_c": CAUTION_C, "elderly_ch": DOSE_LIMIT_ELDERLY_CH,
                     "young_ch": DOSE_LIMIT_YOUNG_CH, "hi_max_c": HI_MAX_LIMIT_C,
                     "bands": [{"key": k, "from_c": None if lo == float("-inf") else lo} for k, lo in BANDS]},
            "fan_credit_c": FAN_CREDIT_C,
            "fan_air_speed_ms": FAN_AIR_SPEED_MS,
            "spinup_days": config.SPINUP_DAYS,
            "period": period.describe(),      # the days a home can be tested over (oasis/period.py)
            "weathers": scenario.listed()
                        + ([{"key": "site", **urban.site_weather(), "available": True}] if urban.site() else []),
        },
        "evidence": {
            "heatwave": load_json_if_exists(config.ROOT / "data" / "weather" / "chennai_heatwave.json"),
            "city": scenario.city_summary(),
            "measured_evening": load_json_if_exists(config.OUT / "evidence" / "summary.json"),
        },
        "physics": {
            "walls": {
                k: {"u_value": u_value(layers), "heat_capacity_kj": heat_capacity_kj(layers), "layers": layers}
                for k, layers in WALLS.items()
            },
            "roofs": {
                k: {"u_value": u_value(layers, r_si=0.10, r_se=0.04), "heat_capacity_kj": heat_capacity_kj(layers), "layers": layers}
                for k, layers in ROOFS.items()
            },
            "glass_u": GLASS_U,
            "glass_shgc": GLASS_SHGC,
            "activity_w": ACTIVITY_W,
            "appliances_peak_w": APPLIANCES_PEAK_W,
            "infiltration_ach": INFILTRATION_ACH,
        },
        "has_sample_rhino": SAMPLE_RHINO.exists(),
        "radiance": daylight_rad.available(),
        "site": ({"name": urban.site()["name"], "shading": bool(urban.surroundings_for_home()),
                  "building": urban.site().get("building"),
                  "project": urban.site().get("project")} if urban.site() else None),
        "surrogate": load_json_if_exists(config.OUT / "surrogate_metrics.json"),
        "calibration": load_json_if_exists(config.OUT / "calibration" / "homes" / "afn" / "summary.json"),
        "validation": load_json_if_exists(config.OUT / "calibration" / "homes" / "afn_validate_delhi" / "summary.json"),
        "default_agents": DEFAULT_AGENTS,
        "body_model": {
            "core_caution_c": CORE_CAUTION_C, "core_limit_c": CORE_LIMIT_C,
            "core_critical_c": CORE_CRITICAL_C, "min_age": MIN_AGE,
            "v_under_fan": V_UNDER_FAN, "v_in_room": V_IN_ROOM, "v_still": V_STILL,
        },
    }


def keep_plan(data):
    """Store an imported plan by content, so /api/assess can run it later."""
    plan_id = hashlib.sha1(data).hexdigest()[:16]
    PLAN_DIR.mkdir(parents=True, exist_ok=True)
    (PLAN_DIR / f"{plan_id}.3dm").write_bytes(data)
    return plan_id


def rhino_response(path, name):
    units = list_units(path)
    if units:      # a whole floor: the user picks the flat first (/api/rhino/unit)
        return {"block": {"id": keep_plan(Path(path).read_bytes()), "file": name, "units": units}}
    geometry, report = read_model(path)
    report["file"] = name
    out = {"geometry": geometry, "report": report}
    if report.get("plan"):
        out["plan_id"] = keep_plan(Path(path).read_bytes())
    return out


@app.get("/api/block")
def block_results(name: str = "sengulam"):
    """The whole-block analysis written by scripts/simulate/run_block.py (oasis/block.py): summary, one row per
    flat x case, and the block's hourly grid draw for each case. 404 until it has been run."""
    if not re.fullmatch(r"[a-z0-9_]+", name):
        raise HTTPException(400, "Bad block name.")
    folder = config.OUT / "block" / name
    if not (folder / "summary.json").exists():
        raise HTTPException(404, f"No block analysis yet: run python scripts/simulate/run_block.py")
    import pandas as pd
    flats = pd.read_csv(folder / "flats.csv")
    demand = pd.read_csv(folder / "demand.csv").drop(columns="hour")
    from oasis import block as block_model
    units = [{"id": u["id"], "position": u["position"], "x0": min(x for x, _ in u["outline"]),
              "x1": max(x for x, _ in u["outline"]), "floor_area_m2": u["floor_area_m2"]}
             for u in list_units(block_model.BLOCK_FILE)]
    from oasis import social
    summary = json.loads((folder / "summary.json").read_text())
    soc = social.block_scores(name, [{"unit": u["id"], "storey": k, "storeys": summary["storeys"]}
                                     for u in units for k in range(1, summary["storeys"] + 1)])
    return {"summary": summary, "units": units, "social": soc,
            "flats": flats.to_dict(orient="records"),
            "demand": {k: demand[k].dropna().round(3).tolist() for k in demand.columns}}


@app.get("/api/block/geometry")
def block_geometry():
    """The bundled block for the 3D view (frontend/sim): every flat's rooms, balconies and
    outline, the stair cores, the storeys, floor-to-floor height and plinth."""
    from oasis import block as block_model
    ctx = block_context(block_model.BLOCK_FILE)
    if not ctx:
        raise HTTPException(404, "Block file not found.")
    outlines = {u["id"]: [list(p) for p in u["outline"]] for u in list_units(block_model.BLOCK_FILE)}
    typ = load_json_if_exists(config.ROOT / "data" / "typologies" / "sengulam.json") or {}
    for u, rec in ctx["units"].items():
        rec["outline"] = outlines.get(u)
    return dict(ctx, ftf=typ.get("floor_to_floor_m", 3.0), plinth=typ.get("plinth_m", 0.45))


@app.get("/api/validation")
def validation_summary():
    """Model against measured indoor air in the monitored homes (oasis/validation.py)."""
    from oasis import validation
    return validation.summary()


@app.get("/api/crosscheck")
def crosscheck_summary():
    """OASIS against other tools and published references (oasis/crosscheck.py, scripts/checks/run_crosscheck.py)."""
    path = config.OUT / "crosscheck" / "crosscheck.json"
    if not path.exists():
        raise HTTPException(404, "No cross-check yet: run python scripts/checks/run_crosscheck.py")
    return json.loads(path.read_text())


@app.get("/api/samples")
def samples():
    """Bundled models: the single-room sample and the room-by-room plans."""
    out = [{"id": "sample_flat", "name": "Sample room"}] if SAMPLE_RHINO.exists() else []
    return out + [{"id": f.stem, "name": f.stem.replace("_", " ").title().replace("Bhk", "BHK")}
                  for f in sorted(LAYOUT_DIR.glob("*.3dm"))]


@app.post("/api/rhino/sample")
def rhino_sample(name: Optional[str] = None):
    """Load a bundled model (default: the single-room sample)."""
    path = SAMPLE_RHINO if not name or name == "sample_flat" else LAYOUT_DIR / f"{Path(name).name}.3dm"
    if not path.exists():
        raise HTTPException(404, "Sample model not found.")
    try:
        return rhino_response(path, path.name)
    except Exception as error:
        raise HTTPException(400, f"Could not read sample model: {error}")


class UnitPick(BaseModel):
    """One flat of a block file kept by /api/rhino."""
    block_id: str = Field(..., pattern=r"^[0-9a-f]{16}$")
    unit: str = Field(..., pattern=r"^[A-Za-z0-9_-]{1,32}$")
    file: str = Field("block.3dm", max_length=120)


@app.post("/api/rhino/unit")
def rhino_unit(pick: UnitPick):
    """Pick one flat of a block file: it becomes an ordinary plan, with the walls it
    shares with the flats next door as party walls."""
    block = PLAN_DIR / f"{pick.block_id}.3dm"
    if not block.exists():
        raise HTTPException(404, "Block file not found: import it again.")
    info = next((u for u in list_units(block) if u["id"] == pick.unit), None)
    if info is None:
        raise HTTPException(404, f"No flat {pick.unit} in this file.")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "unit.3dm"
        party = extract_unit(block, pick.unit, path)
        out = rhino_response(path, f"{Path(pick.file).stem} · {pick.unit}")
    out["unit"] = dict(info, block_id=pick.block_id,
                       shared=[{"room": p["room"], "wall": p["wall"], "with": p["with"]} for p in party])
    if out.get("plan_id"):           # the rest of the block, for the 3D view of this flat (assess adds it to the context)
        (PLAN_DIR / f"{out['plan_id']}.block.json").write_text(json.dumps(dict(block_context(block) or {}, unit=pick.unit)))
    return out


@app.post("/api/rhino")
async def rhino(file: UploadFile = File(...)):
    """Read the room and windows from an uploaded Rhino model."""
    name = Path(file.filename or "model.3dm").name
    if not name.lower().endswith(".3dm"):
        raise HTTPException(400, "Please upload a Rhino .3dm file.")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The file is larger than 50 MB.")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "model.3dm"
        path.write_bytes(data)
        try:
            return rhino_response(path, name)
        except ValueError as error:
            raise HTTPException(400, str(error))
        except Exception:
            raise HTTPException(400, "This file could not be read as a Rhino model.")


class Place(BaseModel):
    """The analysis area on the map (urban tab): a circle, or a zone drawn inside it."""
    name: str = Field("Site", max_length=80)
    lat: float = Field(..., ge=12.6, le=13.5)          # Chennai and its suburbs
    lon: float = Field(..., ge=79.9, le=80.4)
    radius_m: float = Field(250, ge=100, le=500)
    default_storeys: float = Field(3, ge=1, le=30)     # for buildings with no height on the map
    # corners of a drawn zone, metres east / north of (lat, lon); None = the circle. radius_m must reach every corner
    zone: Optional[List[List[float]]] = None

    @field_validator("zone")
    @classmethod
    def check_zone(cls, zone):
        if zone is None:
            return None
        if not 3 <= len(zone) <= 60 or any(len(pt) != 2 or max(abs(pt[0]), abs(pt[1])) > 500 for pt in zone):
            raise ValueError("A zone needs 3 to 60 corners within 500 m of its centre.")
        return [[round(float(x), 1), round(float(y), 1)] for x, y in zone]


class UrbanRun(Place):
    """The urban form to run (read from the map, then edited by the user if needed)."""
    site_coverage: float = Field(..., ge=0.05, le=0.9)
    mean_height_m: float = Field(..., ge=3, le=100)
    facade_to_site: float = Field(..., ge=0.05, le=4)
    tree_cover: float = Field(0.1, ge=0, le=0.8)
    grass_cover: float = Field(0.05, ge=0, le=0.8)
    buildings: Optional[int] = None
    height_tagged_share: float = Field(0, ge=0, le=1)
    source: str = Field("map", pattern="^(map|satellite|typed)$")
    green_source: str = Field("typed", pattern="^(satellite|typed)$")   # where tree and grass cover came from
    # the building picked on the map (metres east / north of the centre); None = the site centre
    focus_x_m: Optional[float] = Field(None, ge=-560, le=560)
    focus_y_m: Optional[float] = Field(None, ge=-560, le=560)
    building_height_m: Optional[float] = Field(None, ge=2, le=200)
    building_orientation_deg: Optional[float] = Field(None, ge=0, lt=180)   # long side of the outline, as the flat's orientation_deg
    homes: str = Field(urban.DEFAULT_HOMES, pattern="^(no_ac|us_ac)$")      # the homes around the site (urban.CITY_HOMES)
    street_heat_w_m2: float = Field(urban.SENS_ANTH_W_M2, ge=0, le=150)   # traffic and other street heat


@app.get("/api/urban")
def urban_state():
    """Preset places and the neighbourhood currently handed to the home model."""
    return {"places": urban.PLACES, "site": urban.site(), "floor_m": urban.FLOOR_M,
            "homes": urban.CITY_HOMES, "default_homes": urban.DEFAULT_HOMES, "street_heat_w_m2": urban.SENS_ANTH_W_M2, "carto_key": urban.carto_key(),
            "overture_release": urban.overture_release()}


# Place search for the map (OpenStreetMap Nominatim). Its usage policy: an application User-Agent,
# at most one request a second, no search-as-you-type; so the page asks on Enter and results are cached.
GEOCODE_CACHE = {}
GEOCODE_LOCK = threading.Lock()
GEOCODE_LAST = [0.0]


@app.get("/api/geocode")
def geocode(q: str, lat: Optional[float] = None, lon: Optional[float] = None):
    """Places matching a name, best first: [{name, label, lat, lon, kind}]. lat/lon (the map's
    centre) only ranks places within about 1° first; places further away are still found."""
    import time
    import requests
    q = " ".join(q.split())[:200]
    if len(q) < 2:
        return {"results": []}
    near = (round(lat, 1), round(lon, 1)) if lat is not None and lon is not None else None
    key = (q.lower(), near)
    if key in GEOCODE_CACHE:
        return {"results": GEOCODE_CACHE[key]}
    with GEOCODE_LOCK:
        wait = 1.0 - (time.time() - GEOCODE_LAST[0])
        if wait > 0:
            time.sleep(wait)
        try:
            reply = requests.get("https://nominatim.openstreetmap.org/search", timeout=15,
                                 params={"q": q, "format": "jsonv2", "limit": 6, "addressdetails": 0,
                                         **({"viewbox": f"{near[1] - 1},{near[0] + 1},{near[1] + 1},{near[0] - 1}", "bounded": 0} if near else {})},
                                 headers={"User-Agent": "OASIS-heat-tool/2.0 (thesis research tool)", "Accept-Language": "en"})
            GEOCODE_LAST[0] = time.time()
            reply.raise_for_status()
            rows = reply.json()
        except (requests.RequestException, ValueError) as e:
            raise HTTPException(502, f"The place search did not answer ({e.__class__.__name__}). Try again, or click the map.")
    out = [{"name": r.get("name") or r["display_name"].split(",")[0], "label": r["display_name"],
            "lat": round(float(r["lat"]), 5), "lon": round(float(r["lon"]), 5), "kind": r.get("type", "")} for r in rows]
    if len(GEOCODE_CACHE) > 500:
        GEOCODE_CACHE.clear()
    GEOCODE_CACHE[key] = out
    return {"results": out}


@app.post("/api/urban/map")
def urban_map(place: Place):
    """The place as the data shows it: urban form and neighbours from the satellite
    building heights, street-map footprints for the drawing. If the satellite data
    cannot be read, the street map gives the form (with typed-in storeys)."""
    notes, buildings, grid, around, roof_m = [], [], None, None, None
    try:
        buildings = urban.fetch_buildings(place.lat, place.lon, place.radius_m)
        osm_form = urban.morphology(buildings, place.radius_m, place.default_storeys)
    except Exception as error:
        osm_form = None
        notes.append(f"Street map not available ({str(error).splitlines()[0]}).")
    try:
        share, height = urban_heights.height_grid(place.lat, place.lon, place.radius_m)
        form = urban_heights.form(share, height, place.radius_m, place.zone)
        around = urban_heights.obstructions(share, height)
        grid = {"cell_m": urban_heights.CELL_M, "half_m": place.radius_m + urban_heights.MARGIN_M,
                "heights": [[int(round(v)) for v in row] for row in urban_heights.solid(share, height)]}
        if buildings:                        # for the drawing: heights on the real outlines, cells where no outline exists
            roof_m, loose = urban_heights.on_footprints(buildings, share, height)
            grid["loose"] = [[int(round(v)) for v in row] for row in loose]
    except Exception as error:
        notes.append(f"Satellite building heights not available ({str(error).splitlines()[0]}).")
        form = osm_form
    if form is None:
        raise HTTPException(502, " ".join(notes))
    env, env_notes = urban_env.read_all(place.lat, place.lon, place.radius_m, place.zone)    # sky view, sun, land cover, surface temperature, NDVI
    if grid is None:
        env["sky"] = None                                                         # needs the satellite heights
        env_notes = [n for n in env_notes if not n.startswith("Sky view")]
    notes += env_notes
    save_site(place, "map", {"form": form, "notes": notes, "environment": env_summary(env)})
    return {"form": form, "osm_form": osm_form, "grid": grid, "surroundings": around, "notes": notes, "env": env,
            "roughness": urban_heights.roughness(form),
            "buildings": [{"xy": [[round(x, 1), round(y, 1)] for x, y in b["xy"]], "height_m": b.get("height_m"),
                           "tagged": b["height_tag"] is not None, "inside": b.get("inside", False),
                           "sat_height_m": roof_m[i] if roof_m else None} for i, b in enumerate(buildings)]}


class ExposureBuilding(BaseModel):
    id: str = Field(..., max_length=80)
    x_m: float = Field(..., ge=-600, le=600)
    y_m: float = Field(..., ge=-600, le=600)
    height_m: float = Field(..., ge=0, le=300)
    height_assumed: bool = False      # no building in the satellite layer here: the drawn height is a guess


class ExposureRequest(Place):
    """The buildings drawn in the analysis area, to be scored (oasis/exposure.py)."""
    buildings: List[ExposureBuilding] = Field(..., max_length=4000)


@app.post("/api/urban/exposure")
def urban_exposure(req: ExposureRequest):
    """Heat exposure index 0-10 for each building: the physical part of OASIS 1.0's index."""
    try:
        return exposure.score_buildings(req.lat, req.lon, req.radius_m, req.zone, [b.model_dump() for b in req.buildings])
    except Exception as error:
        raise HTTPException(502, f"The exposure index could not be worked out: {str(error).splitlines()[0]}")


@app.post("/api/urban/run")
def urban_run(run: UrbanRun):
    """Run the urban weather model for this form and make it the "site" weather case."""
    form = {"source": run.source, "site_coverage": run.site_coverage, "mean_height_m": run.mean_height_m,
            "facade_to_site": run.facade_to_site, "buildings": run.buildings,
            "height_tagged_share": run.height_tagged_share}
    around = None
    try:                                     # neighbours come from the cached satellite grid of this place
        around = urban_heights.obstructions(*urban_heights.height_grid(run.lat, run.lon, run.radius_m),
                                            run.focus_x_m or 0.0, run.focus_y_m or 0.0)
    except Exception:
        pass
    building = None
    if run.focus_x_m is not None and run.focus_y_m is not None and run.building_height_m:
        building = {"x_m": run.focus_x_m, "y_m": run.focus_y_m, "height_m": run.building_height_m,
                    "storeys": max(1, round(run.building_height_m / urban.FLOOR_M))}
        if run.building_orientation_deg is not None:
            building["orientation_deg"] = round(run.building_orientation_deg)
    with SIMULATION_LOCK:
        try:
            site = urban.make_site(run.name, run.lat, run.lon, run.radius_m, form,
                                   run.tree_cover, run.grass_cover, run.default_storeys, around, run.green_source, building,
                                   run.homes, run.street_heat_w_m2)
        except Exception as error:
            raise HTTPException(500, f"The urban model failed: {str(error).splitlines()[0]}")
    p = project_for(run)
    copy = project.stage_dir(p, "site") / "street_air.epw"
    shutil.copyfile(config.OUT / "weather_cases" / site["epw"], copy)
    save_site(run, "street_air", site, files={"street_air_epw": "site/street_air.epw"})
    return {"site": site, "weather": {"key": "site", **urban.site_weather(), "available": True}}


class OutdoorRequest(Place):
    weather: str = Field(scenario.DEFAULT_WEATHER, max_length=32)


SOLWEIG_LOCK = threading.Lock()       # one SOLWEIG-GPU run at a time (one GPU)


@app.post("/api/urban/solweig")
def urban_solweig(req: OutdoorRequest):
    """Street-level mean radiant temperature and UTCI across the zone with SOLWEIG-GPU
    (oasis/solweig.py): 2 m cells, every hour of the average day of the heatwave week.
    Cached per place, zone and weather file; the first run takes about a minute."""
    from oasis import solweig
    if not solweig.available():
        raise HTTPException(501, "SOLWEIG-GPU is not installed on this machine (config.SOLWEIG_PYTHON).")
    try:
        epw = scenario.weather_file(req.weather)
    except ValueError as error:
        raise HTTPException(422, str(error))
    with SOLWEIG_LOCK:
        try:
            return solweig.run(req.lat, req.lon, req.radius_m, req.zone, epw, req.weather)
        except Exception as error:
            raise HTTPException(500, f"SOLWEIG could not be run: {str(error).splitlines()[0][:300]}")


@app.post("/api/urban/outdoor")
def urban_outdoor(req: OutdoorRequest):
    """Outdoor heat across the zone (oasis/zone_maps.py): UTCI, shade and sun hours for every
    4 m cell of open ground, hour by hour, on the average day of the heatwave week in the
    weather case asked for. Saved in the project (site stage)."""
    try:
        epw = scenario.weather_file(req.weather)
    except ValueError as error:
        raise HTTPException(422, str(error))
    p = project_for(req)
    tag = f"{req.lat:.5f}_{req.lon:.5f}_{int(req.radius_m)}{urban_heights.zone_tag(req.zone)}_{req.weather}_{int(Path(epw).stat().st_mtime)}"
    cache = project.stage_dir(p, "site") / f"outdoor_{hashlib.sha1(tag.encode()).hexdigest()[:10]}.json"
    if cache.exists():
        out = json.loads(cache.read_text())
    else:
        try:
            out = zone_maps.maps(req.lat, req.lon, req.radius_m, req.zone, Path(epw), req.weather)
        except Exception as error:
            raise HTTPException(502, f"The outdoor heat map could not be made: {str(error).splitlines()[0]}")
        cache.write_text(json.dumps(out))
    save_site(req, f"outdoor_{req.weather}", out["summary"] | {"weather": req.weather, "file": f"site/{cache.name}"})
    return out


def env_summary(env):
    """The means of the environment layers, for the project file (the grids stay in the cache)."""
    e = env or {}
    out = {}
    if e.get("sky"):
        out |= {k: e["sky"][k] for k in ("mean_sky_view", "mean_sun_hours", "day_hours", "shaded_share")}
    if e.get("canopy"):
        out["tree_cover"] = e["canopy"].get("tree_cover")
    if e.get("cover"):
        out["land_cover"] = e["cover"].get("shares")
    if e.get("surface"):
        out["surface"] = {k: e["surface"][k] for k in ("mean_c", "min_c", "max_c", "date", "local_time")}
    if e.get("green"):
        out["green"] = {k: e["green"][k] for k in ("mean", "share_green", "green_at", "date")}
    return out


def project_for(place):
    """The current project; a new one at this place if there is none (the zone starts a project)."""
    p = project.current()
    if p is None:
        p = project.new(getattr(place, "name", "Site") or "Site", place.lat, place.lon, coastal=True)
        project.set_current(p["id"])
    return p


def save_site(place, part, data, files=None):
    """One part of the site stage (map reading, street air, outdoor heat) into the current project.
    A different place or zone starts the site stage afresh."""
    p = project_for(place)
    where = {"name": getattr(place, "name", None), "lat": place.lat, "lon": place.lon,
             "radius_m": place.radius_m, "zone": getattr(place, "zone", None)}
    s = dict(project.get(p, "site") or {})
    if s.get("place") and (abs(s["place"]["lat"] - where["lat"]) > 1e-5 or abs(s["place"]["lon"] - where["lon"]) > 1e-5
                           or s["place"].get("zone") != where["zone"] or s["place"].get("radius_m") != where["radius_m"]):
        s = {}
    kept = {} if not s else dict(p["stages"]["site"].get("files") or {})
    s["place"] = where
    s[part] = data
    project.set_stage(p, "site", s, inputs=where, files=kept | (files or {}))


@app.post("/api/predict")
def predict_building(b: Building):
    """Instant estimate from the surrogate (oasis/surrogate.py), before the simulation
    is run. The standard evening cut only; None for a room-by-room plan or without
    trained models."""
    check_choices(b)
    if (b.plan_id or cut_hours_list(b.cut_start_hour, b.cut_length_h) != scenario.DEFAULT_CUT_HOURS
            or (b.period and not period_is_default(b.period))):
        return {"estimate": None}      # the surrogate was trained on the heatwave week only
    p = dict(BASELINE, **b.model_dump(exclude_none=True))
    return {"estimate": surrogate.predict(p, b.weather)}


@app.post("/api/assess")
def assess_building(b: Building):
    """Simulate the building and each single design change (main measure: heat index
    safe hours), then run the household through JOS-3 (check measure)."""
    check_choices(b)
    dumped = b.model_dump(exclude_none=True)
    custom_agents = dumped.pop("agents", None)
    plan_id, party = dumped.pop("plan_id", None), dumped.pop("party_walls", None)
    weather, cut_start = dumped.pop("weather"), dumped.pop("cut_start_hour", None)
    use_neighbours = dumped.pop("neighbours", True)
    cut_hours = cut_hours_list(cut_start, dumped.pop("cut_length_h", 1))
    chosen = dumped.pop("period", None)
    try:
        epw = scenario.weather_file(weather, chosen)
        days = period.days(chosen)
    except ValueError as error:
        raise HTTPException(422, str(error))
    # cut_hours already holds start and length; the file name tells one neighbourhood from the next
    # the file's path and age are in the key: a project's 2050 file differs from another project's,
    # and a re-run climate analysis rewrites it
    scen = {"weather": weather, "cut_hours": cut_hours,
            "weather_file": f"{Path(epw).resolve()}@{int(Path(epw).stat().st_mtime)}",
            "period": {k: str(v) for k, v in period.normalise(chosen).items()},
            "period_label": period.label(chosen), "days": days}
    p = period.apply(dict(BASELINE, **dumped), chosen)
    around = urban.surroundings_for_home() if use_neighbours else None
    if around:
        p["surroundings"] = around                             # neighbour shading from the zone, whatever the weather
    want_coupling = p.pop("street_coupling", True)
    if plan_id:
        cpl, cpl_manifest = street_coupling(p, weather, epw, want_coupling)
        if cpl:
            p["street_coupling"] = cpl
        out = dict(assess_plan_building(p, plan_id, party, custom_agents or DEFAULT_AGENTS, epw, scen))
        out["street_coupling"] = cpl_manifest
        ctx_file = PLAN_DIR / f"{plan_id}.block.json"
        if ctx_file.exists():          # a flat picked from a block: the other flats, cores and storeys
            out["unit"] = dict(out["unit"], context=dict(out["unit"].get("context") or {}, block=json.loads(ctx_file.read_text())))
        out["sun"] = sun_on_home(p, epw, around, plan_geom(p, plan_id, party))
        out["neighbours"] = {"used": bool(around), "available": bool(urban.surroundings_for_home()),
                             "site": (urban.site() or {}).get("name")}
        return out
    key = json.dumps([p, scen], sort_keys=True)

    if key in CACHE:
        summary, hourly, changes, packages = CACHE[key]
    else:
        with SIMULATION_LOCK:
            try:
                summary, hourly, changes = assess(p, epw, cut_hours)
                packages = assess_packages(p, summary, changes, epw, cut_hours)
            except Exception as error:
                raise HTTPException(500, f"The simulation failed: {error}")
        if len(CACHE) >= CACHE_LIMIT:
            CACHE.pop(next(iter(CACHE)))
        CACHE[key] = (summary, hourly, changes, packages)

    roster = custom_agents or DEFAULT_AGENTS
    body_key = key + json.dumps(roster, sort_keys=True)
    if body_key not in BODY_CACHE:
        if len(BODY_CACHE) >= CACHE_LIMIT:
            BODY_CACHE.pop(next(iter(BODY_CACHE)))
        try:
            people = simulate_household(roster, hourly)
        except (KeyError, TypeError, ValueError) as error:
            raise HTTPException(422, f"Check the household details: {error}")
        BODY_CACHE[body_key] = (people, compare_with_heat_index(people, hourly))
    agents_out, check = BODY_CACHE[body_key]

    out = response(summary, hourly, changes, agents_out, check, box_unit(p, hourly, agents_out), packages, p, scen)
    out["sun"] = sun_on_home(p, epw, around)
    out["neighbours"] = {"used": bool(around), "available": bool(urban.surroundings_for_home()),
                         "site": (urban.site() or {}).get("name")}
    return out


def home_site(p, around):
    """Where the room sits in the zone: the site for the height grid (None without neighbours)
    and the flat's floor height above the ground."""
    s = urban.site() if around else None
    if not s:
        return None, 0.0
    b = s.get("building") or {}
    site = {"lat": s["lat"], "lon": s["lon"], "radius_m": s["radius_m"], "x_m": b.get("x_m"), "y_m": b.get("y_m")}
    if p.get("storey"):
        floor_z = (p["storey"] - 1) * p["height_m"]           # the storey the user placed the flat on
    else:
        floor_z = max(around["building_m"] - p["height_m"], 0) * (1.0 if p.get("floor", "top") == "top" else 0.5)
    return site, floor_z


COUPLING_CACHE = {}


def street_coupling(p, weather, epw, wanted=True):
    """SOLWEIG -> EnergyPlus for a plan flat (oasis/coupling.py): the coupling record to put in p
    (None when there is nothing to pass) and the manifest the front end shows."""
    from oasis import coupling
    s = urban.site()
    if not wanted or not s:
        c = {"used": False, "why": "switched off" if not wanted else "no site on the map"}
        return None, coupling.manifest(c)
    b = s.get("building") or {}
    key = (round(s["lat"], 5), round(s["lon"], 5), b.get("x_m"), b.get("y_m"), p.get("storey"), p.get("height_m"), weather,
           max((f.stat().st_mtime for f in coupling.solweig.OUT.glob("*/result.json")), default=0))
    if key not in COUPLING_CACHE:
        COUPLING_CACHE[key] = coupling.build(s["lat"], s["lon"], p.get("storey") or 1, p.get("height_m", 3.0), weather,
                                             site_xy=(b.get("x_m") or 0.0, b.get("y_m") or 0.0))
    c = json.loads(json.dumps(COUPLING_CACHE[key]))
    if not c.get("used"):
        return None, coupling.manifest(c)
    coupling.run_series(c, epw, p)
    return c, coupling.manifest(c, p.get("orientation_deg", 0.0))


def plan_geom(p, plan_id, party):
    """An imported plan as oasis/flat_geometry, for the sun and daylight modules."""
    return flat_geometry.plan(PLAN_DIR / f"{plan_id}.3dm", p, party)


def sun_on_home(p, epw, around, geom=None):
    """Sun and shade on the flat's walls and roof (oasis/building_sun.py), from the zone's heights.
    geom: a plan's oasis/flat_geometry (None: the single room)."""
    site, floor_z = home_site(p, around)
    try:
        return building_sun.analyse(p, zone_maps.week_profile(Path(epw)), site, floor_z, geom)
    except Exception as error:
        return {"error": str(error).splitlines()[0]}


@app.post("/api/daylight")
def daylight_map(b: Building):
    """Radiance daylight maps of the single room or the room-by-room plan (oasis/daylight_rad.py):
    daylight factor, daylight autonomy and useful daylight over a typical year, and the heatwave
    week of the chosen weather. Same flat, neighbours and floor height as /api/assess."""
    check_choices(b)
    dumped = b.model_dump(exclude_none=True)
    plan_id, party = dumped.get("plan_id"), dumped.get("party_walls")
    for k in ("agents", "plan_id", "party_walls", "cut_start_hour", "cut_length_h", "period", "street_coupling"):
        dumped.pop(k, None)
    weather, use_neighbours = dumped.pop("weather"), dumped.pop("neighbours", True)
    try:
        epw = scenario.weather_file(weather)
    except ValueError as error:
        raise HTTPException(422, str(error))
    p = dict(BASELINE, **dumped)
    around = urban.surroundings_for_home() if use_neighbours else None
    site, floor_z = home_site(p, around)
    try:
        out = daylight_rad.run(p, site, floor_z, epw, geom=plan_geom(p, plan_id, party) if plan_id else None)
    except Exception as error:
        raise HTTPException(500, f"Radiance failed: {str(error).splitlines()[0]}")
    if "error" in out:
        raise HTTPException(503, out["error"])
    out["neighbours"] = {"used": bool(site), "site": (urban.site() or {}).get("name") if site else None}
    return out


def series(hourly):
    """The hourly lines the front end draws for a changed design."""
    return {"heat_index": hourly["heat_index"].round(1).tolist(),
            "indoor_temp": hourly["t_in"].round(1).tolist(),
            "humidity": hourly["rh_in"].round(0).tolist()}


def response(summary, hourly, changes, agents_out, check, unit, packages, p, scen, areas=None):
    """What the front end gets back from /api/assess.
    areas: roof / wall / window areas for the costs (oasis.costs); default the
    single room p, a room-by-room plan passes its own (costs.plan_quantities)."""
    def cost(parts, gain):
        return costs.cost_fields(p, [(c["parameter"], c["value"]) for c in parts], gain, areas)
    unit["design"] = {k: p[k] for k in ("floor", "roof", "roof_solar_absorptance", "wall", "shading_depth_m")}
    unit["context"] = {"storey": p.get("storey"), "shared_walls": p.get("shared_walls", [])}   # the Flat step, for the 3D view
    return {
        "summary": summary,
        "scenario": scen,
        "cut": [bool(x) for x in hourly["cut"]],
        "heat_index": hourly["heat_index"].round(1).tolist(),
        "outdoor_temp": hourly["t_out"].round(1).tolist(),
        "indoor_temp": hourly["t_in"].round(1).tolist(),
        "humidity": hourly["rh_in"].round(0).tolist(),
        "daylight_lux": hourly["daylight_lux"].round(0).tolist() if "daylight_lux" in hourly else None,
        "peaks": peaks(hourly),
        "agents": agents_out,
        "check": check,
        "changes": [
            {**{k: v for k, v in change.items() if k != "hourly"},
             "title": LABELS[change["parameter"]][0],
             "label": LABELS[change["parameter"]][1][change["value"]],
             **cost([change], change["safe_hours_gained"]),
             **series(change["hourly"])}
            for change in changes
        ],
        # The best single changes applied together (oasis.assess.assess_packages)
        "packages": [
            {**{k: v for k, v in pack.items() if k not in ("hourly", "changes")},
             "title": f"Package of {len(pack['changes'])}",
             "label": " + ".join(LABELS[c["parameter"]][1][c["value"]] for c in pack["changes"]),
             "changes": [{**c, "title": LABELS[c["parameter"]][0],
                          "label": LABELS[c["parameter"]][1][c["value"]]} for c in pack["changes"]],
             **cost(pack["changes"], pack["safe_hours_gained"]),
             **series(pack["hourly"])}
            for pack in packages
        ],
        "unit": unit,
        "cost_basis": costs.basis(),
    }


def assess_plan_building(p, plan_id, party, roster, epw, scen):
    """A room-by-room plan: the same results, on the multi-room model."""
    key = json.dumps([p, plan_id, party, roster, scen], sort_keys=True)
    if key not in CACHE:
        try:
            out = assess_plan(p, PLAN_DIR / f"{plan_id}.3dm", agents=roster, party=party,
                              lock=SIMULATION_LOCK, options=single_changes(p),
                              epw=epw, cut_hours=scen["cut_hours"])
        except (KeyError, TypeError, ValueError) as error:
            raise HTTPException(422, f"Check the plan or the household: {error}")
        except Exception as error:
            raise HTTPException(500, f"The simulation failed: {error}")
        if len(CACHE) >= CACHE_LIMIT:
            CACHE.pop(next(iter(CACHE)))
        areas = costs.plan_quantities(*plan_geometry(PLAN_DIR / f"{plan_id}.3dm", party))
        CACHE[key] = response(*out, p, scen, areas)
    return CACHE[key]



# ---------------------------------------------------------------- plan fields
class FieldRequest(Building):
    hour: int = Field(0, ge=0, le=24 * 60)          # hour of the tested period (0 = 00:00 on day one)
    kind: Optional[str] = None                      # for /api/plan_fields/png: speed, wind, mrt, felt, air, rh
    title: Optional[str] = Field(None, max_length=80)   # heading of the PNG (default: the plan's name)


FIELD_CACHE = {}


def field_inputs(b: FieldRequest):
    """The plan, settings, weather and cut hours of a field request, as /api/assess reads them."""
    check_choices(b)
    if not b.plan_id:
        raise HTTPException(422, "The field maps need a flat drawn room by room (a plan).")
    dumped = b.model_dump(exclude_none=True)
    for k in ("agents", "plan_id", "party_walls", "hour", "kind", "title"):
        dumped.pop(k, None)
    weather, cut_start = dumped.pop("weather"), dumped.pop("cut_start_hour", None)
    use_neighbours = dumped.pop("neighbours", True)
    cut_hours = cut_hours_list(cut_start, dumped.pop("cut_length_h", 1))
    chosen = dumped.pop("period", None)
    try:
        epw = scenario.weather_file(weather, chosen)
    except ValueError as error:
        raise HTTPException(422, str(error))
    want_coupling = dumped.pop("street_coupling", True)
    p = period.apply(dict(BASELINE, **dumped), chosen)
    around = urban.surroundings_for_home() if use_neighbours else None
    if around:
        p["surroundings"] = around
    cpl, _ = street_coupling(p, weather, epw, want_coupling)     # the same street as /api/assess
    if cpl:
        p["street_coupling"] = cpl
    return PLAN_DIR / f"{b.plan_id}.3dm", p, epw, b.party_walls, cut_hours


def field_result(b: FieldRequest):
    path, p, epw, party, cut_hours = field_inputs(b)
    key = json.dumps([str(path), p, str(epw), party, list(cut_hours), b.hour], sort_keys=True, default=str)
    if key not in FIELD_CACHE:
        try:
            F = plan_fields.fields(path, b.hour, p, epw, party, cut_hours, lock=SIMULATION_LOCK)
        except Exception as error:
            raise HTTPException(500, f"The field maps failed: {error}")
        if len(FIELD_CACHE) >= 40:        # each holds the full grids
            FIELD_CACHE.pop(next(iter(FIELD_CACHE)))
        FIELD_CACHE[key] = F
    return key, FIELD_CACHE[key]


@app.post("/api/plan_fields")
def plan_field_maps(b: FieldRequest):
    """Radiant temperature, air speed (wind through the plan + fans), felt heat, air and humidity at
    every 0.2 m of a room-by-room plan, at one hour (oasis/plan_fields.py)."""
    _, F = field_result(b)
    out = plan_fields.grids_json(F, step=2)
    out["notes"] = {k: v for k, v in {
        "mrt": "Seated person (0.6 m): every surface's simulated temperature weighted by how much of the view it fills, plus the sun through the windows (SolarCal).",
        "speed": "Wind through the plan (2D flow driven by EnergyPlus's window flows) plus the ceiling fans' downdraught where the power is on. Screening, not 3D CFD.",
        "wind": "Wind alone: 2D lattice Boltzmann flow on a 0.1 m grid, each window pushing in or drawing out the air EnergyPlus sends through it that hour. Screening, not 3D CFD.",
        "air": "Air carried by the 2D wind through the plan, mixed by the fans, warmed or cooled by each wall, floor and ceiling at its simulated temperature; outdoor air at the open windows. Each room's mean is EnergyPlus's room air temperature. Screening, not 3D CFD.",
        "felt": "Heat index of the room's air, moved by half the point's radiant difference from the room mean and lowered by the cooling of the point's air speed (ASHRAE 55).",
    }.items()}
    return out


@app.post("/api/plan_fields/png")
def plan_field_png(b: FieldRequest):
    """One field as a CFD-style picture (PNG) for reports."""
    if b.kind not in plan_fields.KINDS:
        raise HTTPException(422, f"kind must be one of {', '.join(plan_fields.KINDS)}.")
    key, F = field_result(b)
    png = plan_fields.OUT / "png" / f"{hashlib.sha1((key + (b.title or '')).encode()).hexdigest()[:12]}_{b.kind}.png"
    if not png.exists():
        plan_fields.render(F, b.kind, png, title=b.title)
    return FileResponse(png, media_type="image/png", filename=f"oasis_{b.kind}_{F['hour']:03d}h.png")


# ---------------------------------------------------------------- projects

CLIMATE_LOCK = threading.Lock()     # one climate run at a time (downloads, ~1 min)


class NewProject(BaseModel):
    name: str = Field("Project", min_length=1, max_length=80)
    lat: Optional[float] = Field(None, ge=-60, le=60)
    lon: Optional[float] = Field(None, ge=-180, le=180)
    coastal: bool = False
    preset: Optional[str] = Field(None, pattern=r"^[a-z_]{1,32}$")


def open_project(pid):
    try:
        return project.load(pid)
    except (ValueError, FileNotFoundError):
        raise HTTPException(404, "No such project.")


@app.get("/api/projects")
def projects():
    cur = project.current()
    return {"projects": project.listing(), "presets": climate.PRESETS, "current": cur["id"] if cur else None}


@app.post("/api/projects")
def new_project(n: NewProject):
    if n.preset:
        if n.preset not in climate.PRESETS:
            raise HTTPException(422, f"Unknown preset {n.preset}.")
        loc = dict(climate.PRESETS[n.preset])
        p = project.new(loc.pop("name"), loc.pop("lat"), loc.pop("lon"), **loc)
    elif n.lat is None or n.lon is None:
        raise HTTPException(422, "Give a preset, or lat and lon.")
    else:
        p = project.new(n.name, n.lat, n.lon, coastal=n.coastal)
    project.set_current(p["id"])
    return p


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    return open_project(pid)


@app.post("/api/projects/{pid}/climate")
def run_climate(pid: str):
    p = open_project(pid)
    with CLIMATE_LOCK:
        try:
            p = climate.run(p)
        except OSError as error:            # a download failed (no network, source down)
            raise HTTPException(502, f"Could not get the weather data: {error}")
        except Exception as error:
            raise HTTPException(500, f"The climate analysis failed: {str(error).splitlines()[0]}")
    return p


MAX_EPW_BYTES = 10 * 1024 * 1024


@app.post("/api/projects/{pid}/weather")
async def upload_weather(pid: str, file: UploadFile = File(...), main: bool = False):
    """The user's own .epw for this project: one more source in the climate analysis (the main
    one if main=true) and a weather choice in the Home tab. The climate stage turns stale."""
    p = open_project(pid)
    name = Path(file.filename or "weather.epw").name
    if not name.lower().endswith(".epw"):
        raise HTTPException(400, "Please upload an EnergyPlus weather file (.epw).")
    data = await file.read()
    if len(data) > MAX_EPW_BYTES:
        raise HTTPException(413, "The file is larger than 10 MB.")
    folder = project.folder(pid) / "weather"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "uploaded.epw"
    path.write_bytes(data)
    try:
        frame = climate.read_epw(path)
        if len(frame) < 24 * 14 or frame["temp_c"].isna().all():
            raise ValueError("fewer than 14 days of hours")
    except Exception as error:
        path.unlink(missing_ok=True)
        raise HTTPException(400, f"This file could not be read as an .epw ({str(error).splitlines()[0]}).")
    loc = dict(project.get(p, "location"), uploaded_name=name, uploaded_is_main=main)
    files = dict(p["stages"]["location"].get("files") or {}, uploaded_epw="weather/uploaded.epw")
    p = project.set_stage(p, "location", loc, files=files)
    project.set_current(pid)
    return p


@app.post("/api/projects/{pid}/current")
def make_current(pid: str):
    open_project(pid)
    project.set_current(pid)
    return {"current": pid}


@app.get("/api/projects/{pid}/files/{path:path}")
def project_file(pid: str, path: str):
    base = project.folder(pid).resolve() if re.match(project.ID_PATTERN, pid) else None
    target = (base / path).resolve() if base else None
    if not target or base not in target.parents or not target.is_file():
        raise HTTPException(404, "No such file.")
    return FileResponse(target)


# The front end: the simulation workspace (frontend/). Old /sim/ links still land on it.
@app.get("/sim", include_in_schema=False)
@app.get("/sim/", include_in_schema=False)
def old_sim_address():
    return RedirectResponse("/")


# Mounted last, so the /api routes above win.
app.mount("/", StaticFiles(directory=config.ROOT / "frontend", html=True), name="frontend")
