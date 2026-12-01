"""Measured outdoor felt heat for the 'What is heat stress?' slide (Review 4 deck).

Reads the recorded heatwave file (Meenambakkam station hours, scripts/data/get_heatwave.py) for 1-7 May 2024
and applies the tool's heat index (oasis/metrics.py). Writes docs/deck/outdoor_heat.json, read by
review4_build.py (which runs on a Python without the OASIS dependencies).

    .venv\\Scripts\\python.exe docs/deck/outdoor_heat.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from oasis.metrics import SAFE_LIMIT_C, heat_index_c  # noqa: E402

w = pd.read_csv(ROOT / "data/weather/chennai_heatwave.epw", skiprows=8, header=None)
w = w[(w[1] == 5) & (w[2] <= 7)]                     # EPW hour h = h-1 to h, so row i is hour i to i+1
hi = [round(float(heat_index_c(t, rh)), 2) for t, rh in zip(w[6], w[8])]
assert len(hi) == 168, len(hi)
out = {"source": "data/weather/chennai_heatwave.epw (Meenambakkam station, 1-7 May 2024), US NWS heat index",
       "safe_limit_c": SAFE_LIMIT_C, "heat_index_c": hi,
       "safe_hours": sum(h < SAFE_LIMIT_C for h in hi)}
(ROOT / "docs/deck/outdoor_heat.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(f"{out['safe_hours']} of 168 hours below {SAFE_LIMIT_C} °C; peak {max(hi):.1f} °C")
