"""The scenario a design is tested in: which outdoor air, and when the power cut falls.

Weather cases (all on the recorded heatwave, 1-7 May 2024):
    airport   Meenambakkam station as measured (config.EPW): the default
    city      + the measured city-centre offsets (Nungambakkam minus airport,
              same week; scripts/checks/check_city_weather.py)
    street_ac + 1 C at night beside AC outdoor units: literature upper case,
              not measured in Chennai (oasis/ac_heat.py)
    site      the airport week passed through the urban weather model for one
              place (oasis/urban.py); web tool only, not in WEATHERS

Power cut: a list of hours of the day with no fan ([] = no cut), made by
metrics.cut_hours_list from a start hour and a length (CUT_LENGTHS).
"""
import json
from pathlib import Path

import config
from oasis.ac_heat import STREET_AC_NIGHT_C, add_ac_heat, city_centre

CASES = config.OUT / "weather_cases"
CITY = config.OUT / "city_weather" / "summary.json"
CITY_PROFILE = "heatwave_week"

WEATHERS = {
    "airport": {"label": "Airport", "source": "Measured",
                "note": "Meenambakkam station as recorded (inland, the cautious case)."},
    "city": {"label": "City centre", "source": "Measured",
             "note": "Airport week shifted by the measured Nungambakkam minus airport difference "
                     "(cooler by day from the sea breeze, more humid, less wind)."},
    "street_ac": {"label": "Street AC heat", "source": "Literature",
                  "note": f"Airport week + {STREET_AC_NIGHT_C:g} °C at night beside AC outdoor units. "
                          "An upper case from Paris and Phoenix studies, not measured in Chennai."},
}
# Weather made by the Climate tab for the current project (oasis/project.py, oasis/future.py)
PROJECT_WEATHERS = {
    "future_2030": {"label": "2030 (same heatwave, warmer)", "source": "Projected",
                    "note": "The recorded week morphed with CMIP6 HighResMIP changes for 2026-2035 against 2015-2024 "
                            "(high-emissions path; Belcher et al. 2005).", "file": "future_2030"},
    "future_2050": {"label": "2050 (same heatwave, warmer)", "source": "Projected",
                    "note": "The recorded week morphed with CMIP6 HighResMIP changes for 2041-2050 against 2015-2024 "
                            "(high-emissions path; an upper case).", "file": "future_2050"},
    "uploaded": {"label": "Uploaded weather file", "source": "Uploaded",
                 "note": "The .epw uploaded in the Climate tab. It must cover the run period (24 April to 7 May).",
                 "file": "uploaded_epw"},
}
DEFAULT_WEATHER = "airport"
# How long the daily cut lasts. One hour is Chennai's evening load shedding; the
# long cases follow the outage studies (Chen 2024: days; Mehraban 2025: 72 h;
# Shi 2025: 7 days). The cut only removes the fan, so one simulation serves all.
CUT_LENGTHS = [
    {"hours": 1, "label": "1 hour", "note": "load shedding"},
    {"hours": 4, "label": "4 hours", "note": "evening outage"},
    {"hours": 10, "label": "10 hours", "note": "through the night"},
    {"hours": 24, "label": "All day", "note": "no power all week"},
]
DEFAULT_CUT_HOURS = list(range(config.CUT_START_HOUR, config.CUT_END_HOUR))


def city_summary():
    return json.loads(CITY.read_text()) if CITY.exists() else None


def available():
    """Weather keys that can be run now (the city case needs scripts/checks/check_city_weather.py)."""
    return [k for k in WEATHERS if k != "city" or CITY.exists()] + [k for k in PROJECT_WEATHERS if project_weather(k)]


def project_weather(key):
    """Path of a weather file the current project holds, or None."""
    from oasis import project
    p = project.current()
    if not p:
        return None
    stage = "location" if key == "uploaded" else "climate"
    if p["stages"][stage]["status"] == "empty":
        return None
    return project.file_of(p, stage, PROJECT_WEATHERS[key]["file"])


def listed():
    """Every weather case with its availability, for /api/options."""
    return ([{"key": k, **v, "available": k in available()} for k, v in WEATHERS.items()]
            + [{"key": k, **{f: v[f] for f in ("label", "source", "note")}, "available": bool(project_weather(k))}
               for k, v in PROJECT_WEATHERS.items()])


def weather_file(key, period=None):
    """The .epw for a weather case, written once into outputs/weather_cases/.
    period (oasis/period.py): the dates tested; None = the recorded heatwave week.
    The city and street-AC cases are applied on top of the period's own weather;
    the neighbourhood and future cases exist only for the heatwave week."""
    from oasis import period as periods
    if period is not None and not periods.is_default(period):
        return period_weather_file(key, period)
    if key == "airport":
        return config.EPW
    if key == "site":                     # the place set in the urban tab (oasis/urban.py)
        from oasis import urban
        site = urban.site()
        if site is None:
            raise ValueError("No neighbourhood has been set. Run the urban model first.")
        return Path(site["epw_path"])
    if key in PROJECT_WEATHERS:
        path = project_weather(key)
        if path is None:
            raise ValueError("This weather is made in the Climate tab: run the climate analysis first.")
        return path
    if key not in WEATHERS:
        raise ValueError(f"Unknown weather case '{key}'.")
    CASES.mkdir(parents=True, exist_ok=True)
    out = CASES / f"chennai_heatwave_{key}.epw"
    newest_input = max(config.EPW.stat().st_mtime, CITY.stat().st_mtime if CITY.exists() else 0)
    if out.exists() and out.stat().st_mtime >= newest_input:
        return out
    if key == "city":
        summary = city_summary()
        if summary is None:
            raise ValueError("Run scripts/checks/check_city_weather.py first (measured city-centre offsets).")
        return city_centre(config.EPW, out, summary["profile_24h"][CITY_PROFILE])
    return add_ac_heat(config.EPW, out)


def period_weather_file(key, period):
    """A weather case for a user-chosen period (oasis/period.py)."""
    from oasis import period as periods
    base = periods.weather(period)
    if key == "airport":
        return base
    if key == "uploaded":                  # the user's own file: it must cover the dates itself
        return weather_file(key)
    if key not in ("city", "street_ac"):
        raise ValueError(f"'{key}' weather is made for the 1-7 May 2024 heatwave only; "
                         "pick Airport, City centre or Street AC heat for other dates.")
    p = periods.normalise(period)
    CASES.mkdir(parents=True, exist_ok=True)
    out = CASES / f"{p['source']}_{p['start']}_{p['end']}_{key}.epw"
    if out.exists() and out.stat().st_mtime >= base.stat().st_mtime:
        return out
    if key == "city":
        summary = city_summary()
        if summary is None:
            raise ValueError("Run scripts/checks/check_city_weather.py first (measured city-centre offsets).")
        # Outside the heatwave week: the measured April-June mean difference
        return city_centre(base, out, summary["profile_24h"]["season"])
    return add_ac_heat(base, out)
