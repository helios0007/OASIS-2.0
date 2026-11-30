"""The time the home is tested over, chosen by the user.

A period is a dict {"source": "recorded" | "typical", "start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}:

    recorded  the dates as measured at Meenambakkam airport (WMO 43279, Meteostat) with ERA5
              sunlight, written to an .epw the same way as the recorded heatwave (scripts/data/get_heatwave.py).
              Any dates from 2016 (start of the full hourly record) to the last day the station has.
    typical   the TMYx typical year (config.TMYX_EPW): months stitched from different years.
              Only the month and day are used; the year is ignored.

Every run starts SPINUP_DAYS before the first scored day (clipped to 1 January, EnergyPlus
also runs its own warm-up days) so the concrete carries the heat of the days before; the
spin-up rows are dropped after the run (simulate.run reads the scored start from the
RunPeriod name that build_idf writes).

The default period is the recorded heatwave, 1-7 May 2024 (config.EPW), so a request
without a period gives exactly the results it gave before.
"""
from datetime import date, timedelta

import config

SPINUP_DAYS = config.SPINUP_DAYS
MAX_DAYS = 92            # a whole hot season (Apr-Jun); chosen to keep a live run under a few minutes
FIRST_YEAR = 2016        # the station's full hourly record starts here (get_heatwave.YEARS)
FOLDER = config.OUT / "weather_periods"   # recorded periods as .epw, made once each

DEFAULT = {"source": "recorded", "start": "2024-05-01", "end": "2024-05-07"}
SOURCES = {
    "recorded": {"label": "Recorded", "source": "Measured",
                 "note": "Meenambakkam airport as measured (Meteostat), ERA5 sunlight (Open-Meteo)."},
    "typical": {"label": "Typical year", "source": "Standard",
                "note": "TMYx typical year for Chennai: each month picked from one year (1946-2006) as the most average, "
                        "which smooths out heatwaves and humidity."},
}

_last_day = []           # last day the station file covers, read once


def last_recorded_day():
    if not _last_day:
        from scripts.data import get_heatwave
        _last_day.append(get_heatwave.station().index.max().date() - timedelta(days=1))
    return _last_day[0]


def normalise(period):
    """Check a period and return it with dates as date objects; ValueError with a plain message."""
    period = dict(DEFAULT, **(period or {}))
    source = period["source"]
    if source not in SOURCES:
        raise ValueError(f"Unknown period source '{source}' (recorded or typical).")
    try:
        start, end = date.fromisoformat(period["start"]), date.fromisoformat(period["end"])
    except (TypeError, ValueError):
        raise ValueError("Dates must be written YYYY-MM-DD.")
    if end < start:
        raise ValueError("The last day is before the first day.")
    if start.year != end.year:
        raise ValueError("The period must stay inside one calendar year.")
    days = (end - start).days + 1
    if days > MAX_DAYS:
        raise ValueError(f"The period is {days} days; at most {MAX_DAYS} days (a whole season) can be run live.")
    if (2, 29) in ((start.month, start.day), (end.month, end.day)):   # the .epw layout has no leap day
        raise ValueError("29 February is not in the weather files; start or end on another day.")
    if source == "recorded":
        if start.year < FIRST_YEAR:
            raise ValueError(f"The station's full hourly record starts in {FIRST_YEAR}.")
        if end > last_recorded_day():
            raise ValueError(f"The station data runs to {last_recorded_day():%d %b %Y}.")
    return {"source": source, "start": start, "end": end}


def is_default(period):
    p = normalise(period)
    return p["source"] == DEFAULT["source"] and str(p["start"]) == DEFAULT["start"] and str(p["end"]) == DEFAULT["end"]


def run_dates(period):
    """(run_start, run_end, score_from) as (month, day) for build_idf."""
    p = normalise(period)
    first = max(p["start"] - timedelta(days=SPINUP_DAYS), date(p["start"].year, 1, 1))
    return (first.month, first.day), (p["end"].month, p["end"].day), (p["start"].month, p["start"].day)


def apply(p, period):
    """Put the period's run dates into a parameter dict (nothing for the default period)."""
    if period is None or is_default(period):
        return p
    run_start, run_end, score_from = run_dates(period)
    return dict(p, run_start=run_start, run_end=run_end, score_from=score_from)


def days(period):
    p = normalise(period)
    return (p["end"] - p["start"]).days + 1


def label(period):
    p = normalise(period)
    s, e = p["start"], p["end"]
    if p["source"] == "typical":
        return f"{s:%d %b} to {e:%d %b}, typical year"
    return f"{s:%d %b} to {e:%d %b %Y}, recorded"


def weather(period):
    """The .epw that holds the period (and its spin-up days)."""
    p = normalise(period)
    if p["source"] == "typical":
        return config.TMYX_EPW
    if is_default(period):
        return config.EPW
    first = max(p["start"] - timedelta(days=SPINUP_DAYS), date(p["start"].year, 1, 1))
    out = FOLDER / f"recorded_{p['start']}_{p['end']}.epw"
    if out.exists():
        return out
    import pandas as pd
    from scripts.data import get_heatwave
    from oasis.weather_file import make_epw
    w = get_heatwave.station()
    span = w.loc[pd.Timestamp(first): pd.Timestamp(p["end"]) + pd.Timedelta(hours=23)].copy()
    e = get_heatwave.era5_sunlight(str(first), str(p["end"] + timedelta(days=1)))
    span["ghi_wm2"] = e["shortwave_radiation"].reindex(span.index)
    missing = make_epw("Chennai", span, out,
                       source="Chennai Meenambakkam WMO 43279 (Meteostat) + ERA5 sunlight (Open-Meteo)")
    need = int((pd.Timestamp(p["end"]) + pd.Timedelta(days=1) - pd.Timestamp(first)) / pd.Timedelta(hours=1))
    if len(missing) > 0.05 * need:
        out.unlink(missing_ok=True)
        raise ValueError(f"The station is missing {len(missing)} of {need} hours in this period "
                         "(more than 5 %); pick other dates.")
    return out


def describe():
    """For /api/options: the default, the limits and the sources."""
    try:
        last = str(last_recorded_day())
    except Exception:            # station file not downloaded yet
        last = None
    return {"default": DEFAULT, "max_days": MAX_DAYS, "first_recorded": f"{FIRST_YEAR}-01-01",
            "last_recorded": last, "spinup_days": SPINUP_DAYS,
            "sources": [{"key": k, **v} for k, v in SOURCES.items()]}
