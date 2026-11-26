"""One OASIS project: the file that carries data from one tab to the next.

    location -> climate -> site -> building -> scenario -> results

Each stage writes its own block into outputs/projects/<id>/project.json and
the next stage reads it. When a stage is written again, every stage after it
is marked stale (its inputs changed), so the tool can say "re-run". Charts
and other files a stage makes live in outputs/projects/<id>/<stage>/.

Only the location and climate stages are filled so far (oasis/climate.py);
the Neighbourhood (oasis/urban.py) and Home (oasis/assess.py, oasis/unit.py)
tabs still keep their own state and are to be moved onto this file.

A stage block:
    {"status": "empty" | "done" | "stale", "updated": ISO time,
     "inputs": {...what it was run with...}, "data": {...}, "files": {name: path in the project folder}}
"""
import hashlib
import json
import re
import os
import shutil
import threading
import time
from datetime import datetime, timezone

import config

ROOT = config.OUT / "projects"
STAGES = ("location", "climate", "site", "building", "scenario", "results")
ID_PATTERN = r"^[a-z0-9-]{1,48}-[0-9a-f]{6}$"
# One project file, many server threads (the main tool and /sim save to it at the same time): reads and
# writes go one at a time. On Windows a file another process still has open cannot be replaced, so the
# swap is retried for a moment before giving up.
LOCK = threading.RLock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def folder(pid):
    if not re.match(ID_PATTERN, pid or ""):
        raise ValueError(f"Not a project id: {pid!r}")
    return ROOT / pid


def empty_stage():
    return {"status": "empty", "updated": None, "inputs": {}, "data": {}, "files": {}}


def new(name, lat, lon, **location):
    """A new project at a location. location: optional extras (elevation_m,
    coastal, country...) kept as given."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48] or "project"
    pid = f"{slug}-{hashlib.sha1(f'{name}{lat}{lon}{now()}'.encode()).hexdigest()[:6]}"
    p = {"id": pid, "name": name, "created": now(), "updated": now(),
         "stages": {s: empty_stage() for s in STAGES}}
    set_stage(p, "location", {"name": name, "lat": float(lat), "lon": float(lon), **location})
    return p


def load(pid):
    path = folder(pid) / "project.json"
    if not path.exists():
        raise FileNotFoundError(f"No project {pid}")
    with LOCK:
        return json.loads(path.read_text(encoding="utf-8"))


def save(p):
    d = folder(p["id"])
    d.mkdir(parents=True, exist_ok=True)
    p["updated"] = now()
    tmp = d / f"project.json.{os.getpid()}.{threading.get_ident()}.tmp"
    with LOCK:
        tmp.write_text(json.dumps(p, indent=2, default=str), encoding="utf-8")
        for attempt in range(20):                # never leave a half-written file
            try:
                tmp.replace(d / "project.json")
                break
            except PermissionError:
                if attempt == 19:
                    tmp.unlink(missing_ok=True)
                    raise
                time.sleep(0.05)
    return p


def listing():
    """[{id, name, updated, stages: {stage: status}}], newest first."""
    out = []
    for f in ROOT.glob("*/project.json") if ROOT.exists() else []:
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"id": p["id"], "name": p["name"], "updated": p["updated"],
                    "stages": {s: p["stages"][s]["status"] for s in STAGES}})
    return sorted(out, key=lambda r: r["updated"], reverse=True)


def stage_dir(p, stage):
    """Folder for a stage's files (charts, weather files)."""
    d = folder(p["id"]) / stage
    d.mkdir(parents=True, exist_ok=True)
    return d


def set_stage(p, stage, data, inputs=None, files=None):
    """Write one stage and mark the later ones stale. Saves the project."""
    if stage not in STAGES:
        raise ValueError(f"Unknown stage {stage}")
    p["stages"][stage] = {"status": "done", "updated": now(), "inputs": inputs or {},
                          "data": data, "files": files or {}}
    for later in STAGES[STAGES.index(stage) + 1:]:
        if p["stages"][later]["status"] == "done":
            p["stages"][later]["status"] = "stale"
    return save(p)


def get(p, stage):
    """The data of a stage, or None if it was never run."""
    s = p["stages"][stage]
    return None if s["status"] == "empty" else s["data"]


def delete(pid):
    shutil.rmtree(folder(pid), ignore_errors=True)


CURRENT = ROOT / "current.txt"


def set_current(pid):
    """The project the other tabs (Home, Scenario) read: the last one opened or run."""
    folder(pid)                                  # checks the id
    ROOT.mkdir(parents=True, exist_ok=True)
    CURRENT.write_text(pid)


def current():
    """The current project, or None."""
    try:
        return load(CURRENT.read_text().strip())
    except (OSError, ValueError):
        return None


def file_of(p, stage, key):
    """Absolute path of a file a stage listed (files[key]), or None."""
    rel = (p["stages"][stage].get("files") or {}).get(key) if p else None
    path = folder(p["id"]) / rel if rel else None
    return path if path and path.exists() else None
