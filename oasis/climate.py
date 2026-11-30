"""Climate analysis for a location (the Climate tab). No EnergyPlus: weather data only.

Sources, all hourly, local time, hour starting:
    station   nearest Meteostat stations within STATION_RADIUS_KM (bulk hourly files,
              https://bulk.meteostat.net). Some stations only report every 3 h
              (SYNOP_ONLY): the other hours in the bulk file are model fill and are dropped.
    era5      ERA5 reanalysis at the point (Open-Meteo archive API): gap-free, and the
              only source of sunlight. A 25 km grid cell, so it smooths the city and the sea.
    typical   a "typical year" .epw within reach (TMYx), for comparison only.

The analysis runs on the primary source: the first full-hour station with enough data
(MIN_COVERAGE), else ERA5. Sunlight always comes from ERA5. Years: YEARS.

What it gives (analyse()): monthly climate, the hot season, the day by month,
heat-index bands, hot nights, the hottest week of each year (the heatwave list the
Scenario tab picks from), IMD heatwave days, the trend, wind roses, sunlight on the
roof and each wall, comfort with and without a fan, a source comparison, and
plain suggestions, each with the numbers behind it and its basis.

    python scripts/simulate/run_climate.py --name Chennai --lat 13.08 --lon 80.27 --coastal
"""
import gzip
import json
import math
import urllib.request

import numpy as np
import pandas as pd
from pythermalcomfort.models import adaptive_ashrae, solar_gain, utci

import config
from oasis.metrics import BANDS, SAFE_LIMIT_C, heat_index_c
from oasis.weather_file import SITES, split_sunlight

RAW = config.ROOT / "data" / "weather" / "raw"
STATIONS_URL = "https://bulk.meteostat.net/v2/stations/lite.json.gz"
STATION_URL = "https://bulk.meteostat.net/v2/hourly/{}.csv.gz"
STATION_COLUMNS = "date hour temp dwpt rhum prcp snow wdir wspd wpgt pres tsun coco".split()
ERA5_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat:.4f}&longitude={lon:.4f}"
            "&start_date={start}&end_date={end}&hourly=temperature_2m,relative_humidity_2m,"
            "dew_point_2m,wind_speed_10m,wind_direction_10m,shortwave_radiation,direct_normal_irradiance,"
            "diffuse_radiation,precipitation,cloud_cover&wind_speed_unit=ms&timezone=auto")

YEARS = range(2016, 2026)          # Meteostat's full hourly record for Indian stations starts in 2016
STATION_RADIUS_KM = 50             # chosen: farther stations describe another place
MAX_STATIONS = 3
MIN_COVERAGE = 0.7                 # share of hours a station needs to be the primary source (chosen)
DEW_POINT_MAX_C = 31.0             # station humidity above this dew point is taken as a reading error (chosen:
                                   # Chennai's 99.9th percentile is 29 C; a few hours show 36 C at 95 % RH)
SYNOP_ONLY = {"43278": (0, 3, 6, 9, 12, 15)}   # Nungambakkam: observed hours (UTC); the rest is model fill
TYPICAL_REACH_KM = 30
# Typical-year files on disk: (label, path, lat, lon)
TYPICAL = [("Chennai TMYx 2009-2023", config.TMYX_EPW, SITES["Chennai"][2], SITES["Chennai"][3])]

WEEK_DAYS = 7                      # heatwave week length (as scripts/data/get_heatwave.py)
MIN_HOURS_PER_DAY = 22
HOT_NIGHT_C = 28.0                 # a night that never drops below this (chosen; IMD has no fixed value)
NIGHT_HOURS = (20, 6)              # 20:00 to 06:00
DAY_HOURS = (8, 18)
FAN_SPEED_MS = 1.2                 # ceiling fan / breeze, ASHRAE 55 adaptive model's upper air speed
GROUND_REFLECTANCE = 0.2
WALLS = {"north": 0, "east": 90, "south": 180, "west": 270}
# IMD heatwave criteria (IMD, "Heat wave", FAQ and SOP): Tmax at least 40 C on the plains
# (37 C at coastal stations) and at least 4.5 C above normal (severe: 6.5 C), or 45 C
# regardless (47 C severe). Normal here = this record's mean for that day of the year,
# not IMD's 30-year normal: a shorter, warmer base, so it undercounts.
IMD = {"plains_c": 40.0, "coastal_c": 37.0, "departure_c": 4.5, "severe_departure_c": 6.5,
       "absolute_c": 45.0, "severe_absolute_c": 47.0}
WIND_SPEED_BINS = [0.5, 2, 4, 6, np.inf]   # m/s; below 0.5 = calm
SECTORS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# A place we know: its stations and settings (a preset fills what a user would not know)
PRESETS = {
    "chennai": {"name": "Chennai", "lat": 13.08, "lon": 80.27, "coastal": True,
                "stations": ["43279", "43278"],
                "station_names": {"43279": "Airport (Meenambakkam)", "43278": "City centre (Nungambakkam)"}},
}


# ---------------------------------------------------------------- data

def download(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "oasis-research-script"})
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
    return path


def km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(a))


def stations_near(lat, lon, wanted=None):
    """Meteostat stations with hourly data near the point, nearest first.
    wanted: station ids to use instead of a search (a preset)."""
    path = download(STATIONS_URL, RAW / "meteostat_stations_lite.json.gz")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        stations = json.load(f)
    out = []
    for s in stations:
        loc, inv = s.get("location") or {}, (s.get("inventory") or {}).get("hourly") or {}
        if loc.get("latitude") is None or not inv.get("end"):
            continue
        if wanted is not None and s["id"] not in wanted:
            continue
        d = km(lat, lon, loc["latitude"], loc["longitude"])
        if wanted is None and (d > STATION_RADIUS_KM or inv["end"][:4] < str(YEARS[0])):
            continue
        out.append({"id": s["id"], "name": (s.get("name") or {}).get("en", s["id"]),
                    "lat": loc["latitude"], "lon": loc["longitude"], "elevation_m": loc.get("elevation"),
                    "distance_km": round(d, 1), "hourly_from": inv.get("start"), "hourly_to": inv["end"]})
    out.sort(key=lambda s: s["distance_km"])
    return out[:MAX_STATIONS]


def read_station(sid, utc_offset_h):
    """Hourly station weather, local time, hour starting. Synoptic-only stations
    keep their observed hours (the rest stays empty)."""
    d = pd.read_csv(download(STATION_URL.format(sid), RAW / f"meteostat_{sid}_hourly.csv.gz"),
                    header=None, names=STATION_COLUMNS)
    if sid in SYNOP_ONLY:
        d = d[d["hour"].isin(SYNOP_ONLY[sid])]
    t = pd.to_datetime(d["date"]) + pd.to_timedelta(d["hour"], unit="h") + pd.Timedelta(hours=utc_offset_h)
    d.index = pd.DatetimeIndex(t).floor("h")
    d = d[(d.index.year >= YEARS[0]) & (d.index.year <= YEARS[-1])]
    w = pd.DataFrame({"temp_c": d["temp"], "rh": d["rhum"], "wind_ms": d["wspd"] / 3.6,
                      "wind_dir_deg": d["wdir"]})
    return w.groupby(level=0).mean()


def read_era5(lat, lon):
    """ERA5 at the point, YEARS, local time. Returns (frame, utc offset in hours)."""
    start, end = f"{YEARS[0]}-01-01", f"{YEARS[-1]}-12-31"
    path = RAW / f"era5_{lat:.2f}_{lon:.2f}_{YEARS[0]}_{YEARS[-1]}_v2.json"
    e = json.loads(download(ERA5_URL.format(lat=lat, lon=lon, start=start, end=end), path).read_text())
    h = pd.DataFrame(e["hourly"])
    h.index = pd.DatetimeIndex(pd.to_datetime(h["time"]))
    w = pd.DataFrame({"temp_c": h["temperature_2m"], "rh": h["relative_humidity_2m"],
                      "wind_ms": h["wind_speed_10m"], "wind_dir_deg": h["wind_direction_10m"]}, index=h.index)
    w["dewpoint_c"] = h["dew_point_2m"]
    w["cloud_pct"] = h["cloud_cover"]
    # sunlight and rain at time t are the mean / sum of the hour before: hour starting t - 1 h
    before = h.index - pd.Timedelta(hours=1)
    for col, src in (("ghi_wm2", "shortwave_radiation"), ("dni_wm2", "direct_normal_irradiance"),
                     ("dhi_wm2", "diffuse_radiation"), ("precip_mm", "precipitation")):
        w[col] = pd.Series(h[src].values, index=before).reindex(w.index)
    return w, e.get("utc_offset_seconds", 0) / 3600


def read_epw(path):
    """A .epw: local time, hour starting. A file of one real year keeps its year; a typical
    year (months from different years) goes on a fixed non-leap year (2001)."""
    rows = [r.split(",") for r in path.read_text(errors="replace").splitlines()[8:] if r.strip()]
    fixed = None if len({r[0] for r in rows}) == 1 else 2001
    if fixed:
        rows = [r for r in rows if not (r[1] == "2" and r[2] == "29")]     # 2001 has no 29 February
    idx = pd.DatetimeIndex([pd.Timestamp(fixed or int(r[0]), int(r[1]), int(r[2])) + pd.Timedelta(hours=int(r[3]) - 1)
                            for r in rows])
    num = lambda i: np.array([float(r[i]) for r in rows])
    return pd.DataFrame({"temp_c": num(6), "rh": num(8), "ghi_wm2": num(13),
                         "wind_dir_deg": num(20), "wind_ms": num(21)}, index=idx)


def load_sources(loc):
    """{key: {label, kind, note, frame, ...}} and the primary key."""
    era5, offset = read_era5(loc["lat"], loc["lon"])
    sources = {}
    preset = loc.get("stations")
    for s in stations_near(loc["lat"], loc["lon"], preset):
        f = read_station(s["id"], offset)
        bad = pd.Series(dew_point_c(f["temp_c"], f["rh"]), index=f.index) > DEW_POINT_MAX_C
        f.loc[bad, "rh"] = np.nan                        # keep the temperature, drop the humidity
        hours = len(pd.date_range(f"{YEARS[0]}-01-01", f"{YEARS[-1]}-12-31 23:00", freq="h"))
        synop = s["id"] in SYNOP_ONLY
        sources[f"station_{s['id']}"] = {
            "label": (loc.get("station_names") or {}).get(s["id"], s["name"]), "kind": "Measured", "station": s, "frame": f,
            "coverage": round(float(f["temp_c"].notna().sum() / hours), 3), "synoptic_only": synop,
            "humidity_dropped_h": int(bad.sum()),
            "note": f"Meteostat station {s['id']}, {s['distance_km']} km away"
                    + (": 3-hourly reports only (the other hours are model fill and were dropped)" if synop else "")}
    sources["era5"] = {"label": "ERA5 reanalysis", "kind": "Reanalysis", "frame": era5, "coverage": 1.0,
                       "synoptic_only": False,
                       "note": "Open-Meteo archive, 25 km grid cell at the point; the only source of sunlight"}
    for label, path, lat, lon in TYPICAL:
        d = km(loc["lat"], loc["lon"], lat, lon)
        if path.exists() and d <= TYPICAL_REACH_KM:
            sources["typical"] = {"label": label, "kind": "Typical year", "frame": read_epw(path),
                                  "coverage": 1.0, "synoptic_only": False,
                                  "note": f"{path.name}, {d:.0f} km away: months picked from different years, "
                                          "used for design; compared only"}
    up = loc.get("uploaded_epw")
    if up and up.exists():
        sources["uploaded"] = {"label": loc.get("uploaded_name") or "Uploaded file", "kind": "Uploaded file",
                               "frame": read_epw(up), "coverage": 1.0, "synoptic_only": False,
                               "note": f"{loc.get('uploaded_name') or up.name}, uploaded by the user"}
    primary = next((k for k, s in sources.items() if k.startswith("station_") and not s["synoptic_only"]
                    and s["coverage"] >= MIN_COVERAGE), "era5")
    if up and loc.get("uploaded_is_main") and "uploaded" in sources:
        primary = "uploaded"
    return sources, primary, offset


# ---------------------------------------------------------------- analysis helpers

def with_heat_index(f):
    f = f.copy()
    f["hi_c"] = heat_index_c(f["temp_c"].values, f["rh"].values)
    return f


def band_of(hi):
    """NWS band key for each heat index value (metrics.BANDS)."""
    keys = np.array([k for k, _ in BANDS], dtype=object)
    edges = np.array([lo for _, lo in BANDS][1:])
    out = keys[np.searchsorted(edges, np.nan_to_num(hi, nan=-99), side="right")]
    return np.where(np.isnan(hi), None, out)


def hot_season(monthly_hi):
    """The three months in a row (wrapping past December) with the highest mean heat index."""
    best = max(range(12), key=lambda m: sum(monthly_hi[(m + i) % 12] for i in range(3)))
    return [(best + i) % 12 + 1 for i in range(3)]


def is_night(index):
    return (index.hour >= NIGHT_HOURS[0]) | (index.hour < NIGHT_HOURS[1])


def is_day(index):
    return (index.hour >= DAY_HOURS[0]) & (index.hour < DAY_HOURS[1])


def r1(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 1)


def monthly(f):
    """Twelve rows: means, daily max / min, heat-index band hours per month (average year)."""
    day = f["temp_c"].resample("1D")
    d = pd.DataFrame({"tmax": day.max(), "tmin": day.min(), "n": day.count()})
    d = d[d["n"] >= MIN_HOURS_PER_DAY]
    bands = pd.Series(band_of(f["hi_c"].values), index=f.index)
    years = f.index.year.nunique()
    rows = []
    for m in range(1, 13):
        fm, dm = f[f.index.month == m], d[d.index.month == m]
        n_years = max(1, fm.index.year.nunique())
        counts = bands[bands.index.month == m].value_counts()
        rows.append({"month": m, "name": MONTHS[m - 1],
                     "mean_temp_c": r1(fm["temp_c"].mean()), "mean_rh_pct": r1(fm["rh"].mean()),
                     "mean_heat_index_c": r1(fm["hi_c"].mean()),
                     "mean_daily_max_c": r1(dm["tmax"].mean()), "mean_daily_min_c": r1(dm["tmin"].mean()),
                     "bands_h": {k: r1(counts.get(k, 0) / n_years) for k, _ in BANDS}})
    return rows, years


def diurnal(f, months=None):
    """Mean by month (rows) and hour (columns): temp, RH, heat index."""
    g = f.groupby([f.index.month, f.index.hour])
    out = {}
    for col, key in (("temp_c", "temp_c"), ("rh", "rh_pct"), ("hi_c", "heat_index_c")):
        t = g[col].mean().unstack()
        out[key] = [[r1(v) for v in t.loc[m].reindex(range(24))] if m in t.index else [None] * 24
                    for m in range(1, 13)]
    return out


def nights(f):
    """Per night (20:00-06:00): minimum temperature; key = the evening's date."""
    n = f[is_night(f.index)]
    key = (n.index - pd.Timedelta(hours=6)).normalize()
    g = n.groupby(key)["temp_c"]
    s = pd.DataFrame({"tmin": g.min(), "n": g.count()})
    return s[s["n"] >= 8]["tmin"]


def heatwave_weeks(f, season):
    """The hottest 7 days (mean heat index) of each year within the hot season."""
    day = pd.DataFrame({"hi": f["hi_c"].resample("1D").mean(), "tmax": f["temp_c"].resample("1D").max(),
                        "t": f["temp_c"].resample("1D").mean(), "rh": f["rh"].resample("1D").mean(),
                        "n": f["temp_c"].resample("1D").count()})
    day = day[day.index.month.isin(season)]
    rows = []
    for y in YEARS:
        r = day[day.index.year == y].rolling(WEEK_DAYS)
        s = pd.DataFrame({"hi": r["hi"].mean(), "tmax": r["tmax"].mean(), "t": r["t"].mean(),
                          "rh": r["rh"].mean(), "n": r["n"].min()}).dropna()
        s = s[s["n"] >= MIN_HOURS_PER_DAY]
        if s.empty:
            continue
        end = s["hi"].idxmax()
        b = s.loc[end]
        rows.append({"year": int(y), "start": str((end - pd.Timedelta(days=WEEK_DAYS - 1)).date()),
                     "end": str(end.date()), "mean_heat_index_c": r1(b["hi"]),
                     "mean_daily_max_c": r1(b["tmax"]), "mean_temp_c": r1(b["t"]), "mean_rh_pct": r1(b["rh"])})
    ranked = sorted(rows, key=lambda r: -r["mean_heat_index_c"])
    for i, r in enumerate(ranked):
        r["rank"] = i + 1
    return sorted(rows, key=lambda r: r["year"])


def imd_heatwave_days(f, coastal):
    """Days meeting the IMD heatwave criteria, per year. See IMD above for the caveat."""
    day = f["temp_c"].resample("1D")
    d = pd.DataFrame({"tmax": day.max(), "n": day.count()})
    d = d[d["n"] >= MIN_HOURS_PER_DAY]
    doy = np.minimum(d.index.dayofyear.values, 365)
    clim = d.groupby(doy)["tmax"].mean().reindex(range(1, 366))
    # smooth the normal over 31 days, wrapping round the year
    normal = pd.concat([clim.iloc[-15:], clim, clim.iloc[:15]]).rolling(31, center=True, min_periods=10).mean()
    normal = normal.iloc[15:-15]
    normal.index = range(1, 366)
    dep = d["tmax"].values - normal.reindex(doy).values
    base = IMD["coastal_c"] if coastal else IMD["plains_c"]
    hw = ((d["tmax"].values >= base) & (dep >= IMD["departure_c"])) | (d["tmax"].values >= IMD["absolute_c"])
    severe = ((d["tmax"].values >= base) & (dep >= IMD["severe_departure_c"])) | (d["tmax"].values >= IMD["severe_absolute_c"])
    s = pd.DataFrame({"hw": hw, "severe": severe}, index=d.index)
    per_year = s.groupby(s.index.year).sum()
    return [{"year": int(y), "days": int(r["hw"]), "severe_days": int(r["severe"])} for y, r in per_year.iterrows()]


def trend(rows, key):
    """Least-squares slope per decade over the years given."""
    pts = [(r["year"], r[key]) for r in rows if r.get(key) is not None]
    if len(pts) < 5:
        return None
    x, y = np.array(pts, dtype=float).T
    return r1(np.polyfit(x, y, 1)[0] * 10)


def wind_rose(f, mask):
    """Share of hours per sector and speed bin, plus the calm share."""
    w = f[mask][["wind_ms", "wind_dir_deg"]].dropna()
    if w.empty:
        return None
    calm = w["wind_ms"] < WIND_SPEED_BINS[0]
    m = w[~calm]
    sector = ((m["wind_dir_deg"] % 360 + 11.25) // 22.5).astype(int) % 16
    speed = np.digitize(m["wind_ms"], WIND_SPEED_BINS[1:-1])
    table = np.zeros((16, len(WIND_SPEED_BINS) - 1))
    for s, v in zip(sector, speed):
        table[s, v] += 1
    table /= len(w)
    by_sector = table.sum(axis=1)
    top = int(by_sector.argmax())
    return {"sectors": SECTORS, "speed_bins_ms": [b for b in WIND_SPEED_BINS if np.isfinite(b)],
            "share": [[round(float(v), 4) for v in row] for row in table],
            "calm_share": round(float(calm.mean()), 3), "hours": int(len(w)),
            "prevailing": SECTORS[top], "prevailing_share": round(float(by_sector[top]), 3),
            "mean_speed_ms": r1(w["wind_ms"].mean()),
            "prevailing_mean_speed_ms": r1(m["wind_ms"][sector == top].mean())}


def sun_position(index, lat, lon, tz):
    """(altitude deg, azimuth deg from north, clockwise) at the middle of each hour.
    Same equations as weather_file.sun_cos_zenith."""
    mid = index + pd.Timedelta(minutes=30)
    n = mid.dayofyear.values
    b = 2 * np.pi * (n - 81) / 364
    eot_min = 9.87 * np.sin(2 * b) - 7.53 * np.cos(b) - 1.5 * np.sin(b)
    decl = np.radians(23.45) * np.sin(2 * np.pi * (284 + n) / 365)
    solar_h = mid.hour.values + mid.minute.values / 60 + (4 * (lon - 15 * tz) + eot_min) / 60
    h = np.radians(15 * (solar_h - 12))
    phi = np.radians(lat)
    cos_z = np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.cos(h)
    alt = np.degrees(np.arcsin(np.clip(cos_z, -1, 1)))
    az = (np.degrees(np.arctan2(np.sin(h), np.cos(h) * np.sin(phi) - np.tan(decl) * np.cos(phi))) + 180) % 360
    return alt, az, cos_z, n, np.degrees(decl)


def sunlight(f, lat, lon, tz, season):
    """Sunlight on the roof and each wall (isotropic sky, Erbs split), kWh/m2."""
    g = f["ghi_wm2"].dropna()
    alt, az, cos_z, n, _ = sun_position(g.index, lat, lon, tz)
    if "dni_wm2" in f and f["dni_wm2"].reindex(g.index).notna().all():
        dni, dhi = f["dni_wm2"].reindex(g.index).values, f["dhi_wm2"].reindex(g.index).values   # ERA5's own split
        split = "ERA5 direct and diffuse"
    else:
        dni, dhi, _ = split_sunlight(g.values, cos_z, n)
        split = "Erbs split of the total"
    up = cos_z > 0
    surf = {"roof": g.values}
    hot = g.index.month.isin(season)
    n_days = max(1, g.index[hot].normalize().nunique())
    rose = []
    for k in range(16):                # a wall facing each of the 16 compass directions
        cos_i = np.cos(np.radians(alt)) * np.cos(np.radians(az - k * 22.5))
        v = np.where(up, dni * np.clip(cos_i, 0, None), 0) + dhi * 0.5 + g.values * GROUND_REFLECTANCE * 0.5
        rose.append(round(float(v[hot].sum() / n_days / 1000), 2))
    for wall, face in WALLS.items():
        cos_i = np.cos(np.radians(alt)) * np.cos(np.radians(az - face))
        surf[wall] = np.where(up, dni * np.clip(cos_i, 0, None), 0) + dhi * 0.5 + g.values * GROUND_REFLECTANCE * 0.5
    s = pd.DataFrame(surf, index=g.index)
    years = max(1, s.index.year.nunique())
    month = s.groupby(s.index.month).sum() / years / 1000
    days_hot = s[s.index.month.isin(season)]
    per_day = days_hot.sum() / max(1, days_hot.index.normalize().nunique()) / 1000
    by_hour = days_hot.groupby(days_hot.index.hour).mean()
    return {"split": split, "rose_kwh_m2_day": {"directions": SECTORS, "hot_season": rose},
            "monthly_kwh_m2": {k: [r1(v) for v in month[k].reindex(range(1, 13))] for k in s.columns},
            "hot_season_kwh_m2_day": {k: round(float(per_day[k]), 2) for k in s.columns},
            "hot_season_by_hour_wm2": {k: [r1(v) for v in by_hour[k].reindex(range(24))] for k in s.columns},
            "peak_hour": {k: int(by_hour[k].idxmax()) for k in s.columns}}


def sun_path(lat, lon, tz, months=(3, 6, 9, 12, 5)):
    """Sun positions on the 21st of some months, every 30 minutes (for the sun-path chart)."""
    out = {}
    for m in months:
        idx = pd.date_range(f"2024-{m:02d}-21 00:00", periods=48, freq="30min") - pd.Timedelta(minutes=30)
        alt, az, *_ = sun_position(idx, lat, lon, tz)
        keep = alt > 0
        out[MONTHS[m - 1]] = {"time": [t.strftime("%H:%M") for t in (idx + pd.Timedelta(minutes=30))[keep]],
                              "altitude_deg": [r1(v) for v in alt[keep]], "azimuth_deg": [r1(v) for v in az[keep]]}
    return out


def comfort(f, season):
    """Each hour, outdoor air in the shade, sorted into what it would take to be comfortable:
    danger (heat index >= 41 C), comfortable in still air, comfortable with a fan / breeze
    (ASHRAE 55 adaptive model, 80 % acceptability, air speed FAN_SPEED_MS), too hot, too cool.
    Prevailing mean = mean of the 7 previous daily means, clipped to the model's 10-33.5 C range."""
    daily = f["temp_c"].resample("1D").mean()
    prevailing = daily.shift(1).rolling(7, min_periods=4).mean().clip(10, 33.5)
    t_rm = prevailing.reindex(f.index.normalize()).values
    t = f["temp_c"].values
    ok = ~np.isnan(t) & ~np.isnan(t_rm)
    still = adaptive_ashrae(tdb=t[ok], tr=t[ok], t_running_mean=t_rm[ok], v=np.full(ok.sum(), 0.1), limit_inputs=False)
    fan = adaptive_ashrae(tdb=t[ok], tr=t[ok], t_running_mean=t_rm[ok], v=np.full(ok.sum(), FAN_SPEED_MS), limit_inputs=False)
    cls = np.full(len(f), None, dtype=object)
    c = np.where(f["hi_c"].values[ok] >= SAFE_LIMIT_C, "danger",
        np.where(t[ok] < np.asarray(still.tmp_cmf_80_low), "cool",
        np.where(t[ok] <= np.asarray(still.tmp_cmf_80_up), "comfortable",
        np.where(t[ok] <= np.asarray(fan.tmp_cmf_80_up), "fan", "hot"))))
    cls[ok] = c
    s = pd.Series(cls, index=f.index).dropna()
    order = ["cool", "comfortable", "fan", "hot", "danger"]
    share = lambda x: {k: round(float((x == k).mean()), 3) for k in order}
    hot = s[s.index.month.isin(season)]
    by_month = [share(s[s.index.month == m]) for m in range(1, 13)]
    return {"classes": order, "year": share(s), "hot_season": share(hot),
            "hot_season_night": share(hot[is_night(hot.index)]), "hot_season_day": share(hot[is_day(hot.index)]),
            "by_month": by_month}


def season_stats(f, season):
    """One source over the hot season: the numbers the source table compares."""
    h = f[f.index.month.isin(season)]
    day = h["temp_c"].resample("1D")
    d = pd.DataFrame({"tmax": day.max(), "tmin": day.min(), "n": day.count()})
    d = d[(d["n"] >= MIN_HOURS_PER_DAY) & d.index.month.isin(season)]
    years = max(1, h.index.year.nunique())
    return {"hours": int(h["temp_c"].notna().sum()),
            "mean_temp_c": r1(h["temp_c"].mean()), "mean_rh_pct": r1(h["rh"].mean()),
            "mean_heat_index_c": r1(h["hi_c"].mean()),
            "mean_daily_max_c": r1(d["tmax"].mean()) if len(d) else None,
            "mean_daily_min_c": r1(d["tmin"].mean()) if len(d) else None,
            "danger_share": round(float((h["hi_c"] >= SAFE_LIMIT_C).mean()), 3),
            "mean_wind_ms": r1(h["wind_ms"].mean()),
            "by_hour_temp_c": [r1(v) for v in h.groupby(h.index.hour)["temp_c"].mean().reindex(range(24))],
            "by_hour_heat_index_c": [r1(v) for v in h.groupby(h.index.hour)["hi_c"].mean().reindex(range(24))]}


def difference(f, ref, season):
    """f minus ref at the hours both have, hot season, by day and by night."""
    j = f[["temp_c", "rh"]].join(ref[["temp_c", "rh"]], rsuffix="_ref", how="inner").dropna()
    j = j[j.index.month.isin(season)]
    if len(j) < 100:
        return None
    dt, drh = j["temp_c"] - j["temp_c_ref"], j["rh"] - j["rh_ref"]
    return {"hours": int(len(j)), "temp_c": r1(dt.mean()), "rh_pct": r1(drh.mean()),
            "day_temp_c": r1(dt[is_day(j.index)].mean()), "night_temp_c": r1(dt[is_night(j.index)].mean())}


def wet_bulb_c(t, rh):
    """Wet-bulb temperature, Stull (2011) fit (RH 5-99 %, -20 to 50 C; error under 1 C)."""
    t, rh = np.asarray(t, float), np.asarray(rh, float)
    return (t * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(t + rh) - np.arctan(rh - 1.676331)
            + 0.00391838 * rh ** 1.5 * np.arctan(0.023101 * rh) - 4.686035)


def dew_point_c(t, rh):
    """Magnus formula (Alduchov & Eskridge 1996 constants)."""
    t = np.asarray(t, float)
    g = np.log(np.clip(np.asarray(rh, float), 1, 100) / 100) + 17.625 * t / (243.04 + t)
    return 243.04 * g / (17.625 - g)


def design_conditions(f):
    """Annual cooling design conditions in the style of the ASHRAE Handbook (Fundamentals, ch. 14):
    the dry bulb, wet bulb and dew point exceeded 0.4 / 1 / 2 % of the year, each with the mean
    coincident value. From YEARS only (ASHRAE uses up to 25 years), so a first reading."""
    h = f[["temp_c", "rh"]].dropna().copy()
    h["wb"] = wet_bulb_c(h["temp_c"], h["rh"])
    h["dp"] = dew_point_c(h["temp_c"], h["rh"])
    out = {"hours": int(len(h))}

    def coincident(col, value, other):
        near = h[(h[col] - value).abs() <= 0.25]
        if len(near) < 20:
            near = h[(h[col] - value).abs() <= 0.5]
        return r1(near[other].mean())

    for pct in (0.4, 1.0, 2.0):
        q = 1 - pct / 100
        db, wb, dp = h["temp_c"].quantile(q), h["wb"].quantile(q), h["dp"].quantile(q)
        out[f"{pct:g}%"] = {"dry_bulb_c": r1(db), "mean_coincident_wet_bulb_c": coincident("temp_c", db, "wb"),
                            "wet_bulb_c": r1(wb), "mean_coincident_dry_bulb_c": coincident("wb", wb, "temp_c"),
                            "dew_point_c": r1(dp), "dew_point_mean_coincident_dry_bulb_c": coincident("dp", dp, "temp_c")}
    yearly_max = h["temp_c"].groupby(h.index.year).max()
    out["extreme_annual_max_c"] = {"mean": r1(yearly_max.mean()), "sd": r1(yearly_max.std())}
    out["max_wet_bulb_c"] = r1(h["wb"].max())
    out["hours_wet_bulb_over_28c_per_year"] = r1((h["wb"] >= 28).sum() / max(1, h.index.year.nunique()))
    return out


def degree_days(f, bases=(18.3, 24.0)):
    """Cooling degree days from daily means (ASHRAE base 18.3 C; 24 C closer to a fan-cooled home, chosen)."""
    day = f["temp_c"].resample("1D")
    d = pd.DataFrame({"t": day.mean(), "n": day.count()})
    d = d[d["n"] >= MIN_HOURS_PER_DAY]
    years = max(1, d.index.year.nunique())
    out = {}
    for b in bases:
        cdd = (d["t"] - b).clip(lower=0)
        out[f"{b:g}"] = {"per_year": round(float(cdd.sum() / years)),
                         "by_month": [round(float(cdd[cdd.index.month == m].sum() / years)) for m in range(1, 13)]}
    return out


def koppen(monthly_t, monthly_p, lat):
    """Koppen-Geiger class from mean monthly temperature (C) and rainfall (mm), Peel et al. (2007) rules."""
    t, p = np.array(monthly_t, float), np.array(monthly_p, float)
    if np.isnan(t).any() or np.isnan(p).any():
        return None
    summer = [3, 4, 5, 6, 7, 8] if lat >= 0 else [9, 10, 11, 0, 1, 2]     # Apr-Sep in the north (0-based months)
    winter = [m for m in range(12) if m not in summer]
    mat, map_ = t.mean(), p.sum()
    ps, pw = p[summer].sum(), p[winter].sum()
    pth = 2 * mat + (28 if ps >= 0.7 * map_ else 0 if pw >= 0.7 * map_ else 14)       # Peel 2007: B if MAP < 10 x this
    names = {"Af": "Tropical rainforest", "Am": "Tropical monsoon", "Aw": "Tropical savanna, dry winter",
             "As": "Tropical savanna, dry summer", "BWh": "Hot desert", "BWk": "Cold desert",
             "BSh": "Hot semi-arid", "BSk": "Cold semi-arid"}
    if map_ < 10 * pth:
        code = ("BW" if map_ < 5 * pth else "BS") + ("h" if mat >= 18 else "k")
    elif t.min() >= 18:
        pdry = p.min()
        if pdry >= 60:
            code = "Af"
        elif pdry >= 100 - map_ / 25:
            code = "Am"
        else:
            code = "As" if int(p.argmin()) in summer else "Aw"
    else:
        hot, cold = t.max(), t.min()
        first = "E" if hot < 10 else ("C" if cold > 0 else "D")
        if first == "E":
            code = "ET" if hot > 0 else "EF"
        else:
            psd, pwd, psw, pww = p[summer].min(), p[winter].min(), p[summer].max(), p[winter].max()
            second = "s" if (psd < 40 and psd < pww / 3) else "w" if pwd < psw / 10 else "f"
            warm = int((t > 10).sum())
            third = "a" if hot >= 22 else "b" if warm >= 4 else ("d" if cold < -38 else "c")
            code = first + second + third
    return {"code": code, "name": names.get(code, code), "annual_rain_mm": round(float(map_)),
            "mean_temp_c": r1(mat), "basis": "Peel, Finlayson & McMahon (2007) rules on this record"}


UTCI_BANDS = [(-1e9, "no_heat_stress"), (26, "moderate"), (32, "strong"), (38, "very_strong"), (46, "extreme")]
UTCI_SHARP_DEG = 90          # sun from the side of the body (chosen)
UTCI_BODY_ABSORPTANCE = 0.7  # SolarCal default


def outdoor_stress(f, tz, lat, lon, season):
    """UTCI outdoors (Broede et al. 2012, pythermalcomfort), in the shade (radiant = air temperature)
    and in full sun (radiant temperature raised by the SolarCal model, ASHRAE 55 Appendix C).
    Wind: the source's 10 m wind, clipped to UTCI's 0.5-17 m/s range. Adds utci_shade_c and
    utci_sun_c columns to f (for the charts)."""
    h = f[["temp_c", "rh", "wind_ms"]].dropna()
    if h.empty:
        return None
    v = h["wind_ms"].clip(0.5, 17).values
    shade = np.asarray(utci(tdb=h["temp_c"].values, tr=h["temp_c"].values, v=v, rh=h["rh"].values,
                            limit_inputs=False).utci, float)
    alt, *_ = sun_position(h.index, lat, lon, tz)
    dni = f["dni_wm2"].reindex(h.index).fillna(0).values if "dni_wm2" in f else np.zeros(len(h))
    up = (alt > 0) & (dni > 0)
    d_mrt = np.zeros(len(h))
    if up.any():
        g = solar_gain(sol_altitude=alt[up], sharp=np.full(up.sum(), UTCI_SHARP_DEG), sol_radiation_dir=dni[up],
                       sol_transmittance=1, f_svv=1, f_bes=1, asw=UTCI_BODY_ABSORPTANCE, posture="standing")
        d_mrt[up] = np.asarray(g.delta_mrt, float)
    sun = np.asarray(utci(tdb=h["temp_c"].values, tr=h["temp_c"].values + d_mrt, v=v, rh=h["rh"].values,
                          limit_inputs=False).utci, float)
    edges = [lo for lo, _ in UTCI_BANDS[1:]]
    keys = [k for _, k in UTCI_BANDS]
    hot_mask = h.index.month.isin(season)
    out = {"bands": keys, "edges_c": edges}
    for name, val in (("shade", shade), ("sun", sun)):
        band = pd.Series(np.array(keys, dtype=object)[np.searchsorted(edges, np.nan_to_num(val, nan=-99), side="right")],
                         index=h.index)
        hot = band[hot_mask]
        out[name] = {"hot_season": {k: round(float((hot == k).mean()), 3) for k in keys},
                     "by_month": [{k: round(float((band[band.index.month == m] == k).mean()), 3) for k in keys}
                                  for m in range(1, 13)],
                     "hot_season_max_c": r1(np.nanmax(val[hot_mask])),
                     "hot_season_day_mean_c": r1(np.nanmean(val[hot_mask & is_day(h.index)]))}
    f.loc[h.index, "utci_shade_c"] = shade
    f.loc[h.index, "utci_sun_c"] = sun
    return out


def rain_and_cloud(f):
    """Monthly rain (mm, average year) and cloud cover (%), from ERA5."""
    if "precip_mm" not in f or f["precip_mm"].isna().all():
        return None
    years = max(1, f.index.year.nunique())
    rain = [round(float(f["precip_mm"][f.index.month == m].sum() / years)) for m in range(1, 13)]
    cloud = [r1(f["cloud_pct"][f.index.month == m].mean()) for m in range(1, 13)] if "cloud_pct" in f else None
    return {"rain_mm": rain, "annual_rain_mm": int(sum(rain)), "cloud_pct": cloud,
            "rain_days_per_year": r1((f["precip_mm"].resample("1D").sum() >= 2.5).sum() / years),
            "basis": "ERA5 (rain day = 2.5 mm or more, IMD's definition)"}


# ---------------------------------------------------------------- suggestions

def suggestions(a):
    """Plain advice from the numbers. Each: title, text, evidence (numbers), basis (source)."""
    out = []
    hs, c, sun = a["hot_season"], a["comfort"], a["sunlight"]["hot_season_kwh_m2_day"]
    m = {r["month"]: r for r in a["monthly"]}
    season_rows = [m[x] for x in hs["months"]]
    rng = np.mean([r["mean_daily_max_c"] - r["mean_daily_min_c"] for r in season_rows])
    rh = np.mean([r["mean_rh_pct"] for r in season_rows])
    danger_year = sum(sum(v for k, v in r["bands_h"].items() if k in ("danger", "extreme_danger")) for r in a["monthly"])

    out.append({"key": "danger_outdoors", "title": "The outdoor air itself is dangerous",
                "text": f"About {danger_year:.0f} hours a year feel like {SAFE_LIMIT_C:g} °C or more even in the shade, "
                        f"{100 * c['hot_season']['danger']:.0f} % of the hot season. A home that only follows the outdoor air "
                        "is in danger then, so the walls and roof must keep the inside from heating above it by day.",
                "evidence": {"danger_hours_per_year": round(danger_year), "hot_season_danger_share": c["hot_season"]["danger"]},
                "basis": "US NWS heat index, Danger band (41 °C), on the primary source"})
    fan_gain = c["hot_season"]["fan"]
    out.append({"key": "air_movement", "title": "Move the air first",
                "text": f"With a ceiling fan or a breeze ({FAN_SPEED_MS} m/s), another {100 * fan_gain:.0f} % of hot-season "
                        f"hours become acceptable ({100 * c['hot_season']['comfortable']:.0f} % already are in still air). "
                        "Plan for ceiling fans in every room and openings on two sides for cross-ventilation.",
                "evidence": {"comfortable_still": c["hot_season"]["comfortable"], "comfortable_with_fan": fan_gain},
                "basis": "ASHRAE 55 adaptive model, 80 % acceptability, elevated air speed"})
    if rng < 8:
        out.append({"key": "warm_nights", "title": "Nights stay warm: thermal mass helps less",
                    "text": f"In the hot season the air swings only {rng:.1f} °C between day and night "
                            f"(nights reach about {np.mean([r['mean_daily_min_c'] for r in season_rows]):.0f} °C), and "
                            f"{a['hot_nights']['per_year_mean']:.0f} nights a year never drop below {HOT_NIGHT_C:g} °C. "
                            "Heavy walls that store the day's heat cannot release it to cool night air. Keep mass shaded and "
                            "light-coloured, and let night air through.",
                    "evidence": {"hot_season_daily_range_c": r1(rng), "hot_nights_per_year": a["hot_nights"]["per_year_mean"]},
                    "basis": "Warm-humid climate guidance (NBC 2016 Part 11; Koenigsberger et al., Manual of Tropical Housing)"})
    if rh > 60:
        out.append({"key": "humid", "title": "Too humid for evaporative coolers",
                    "text": f"Hot-season air holds {rh:.0f} % relative humidity on average. Desert coolers add more moisture "
                            "and raise the felt heat; shade, air movement and a cool roof work instead.",
                    "evidence": {"hot_season_rh_pct": r1(rh)},
                    "basis": "Givoni bioclimatic chart: evaporative cooling zone needs dry air"})
    walls = {k: sun[k] for k in WALLS}
    worst = max(walls, key=walls.get)
    out.append({"key": "roof", "title": "The roof takes the most sun",
                "text": f"In the hot season the roof gets {sun['roof']:.1f} kWh/m² a day, {sun['roof'] / walls[worst]:.1f} times "
                        f"the sunniest wall ({worst}). On a top floor, a white roof coating and roof insulation come first.",
                "evidence": {"roof_kwh_m2_day": sun["roof"], **{f"{k}_kwh_m2_day": v for k, v in walls.items()}},
                "basis": f"ERA5 sunlight ({a['sunlight']['split']}), isotropic sky"})
    north = a["sun"]["hot_season_sun_north_share"]
    ew = (walls["east"] + walls["west"]) / 2
    out.append({"key": "shade", "title": "Shade the east and west windows" + (", and the north" if north > 0.3 else ""),
                "text": f"The east wall gets {walls['east']:.1f} kWh/m² a day and the west {walls['west']:.1f}, against "
                        f"{walls['south']:.1f} on the south: low morning "
                        "and afternoon sun reaches far into the room, so use vertical fins or deep shading there."
                        + (f" On {100 * north:.0f} % of hot-season days the midday sun stands to the north, so north windows "
                           "need a small overhang too." if north > 0.3 else ""),
                "evidence": {"east_west_kwh_m2_day": r1(ew), "south_kwh_m2_day": walls["south"],
                             "hot_season_sun_north_share": north},
                "basis": "Sun position for the latitude; sunlight as above"})
    ev = a["wind"]["hot_season_night"]
    if ev and ev["calm_share"] < 0.6:
        out.append({"key": "wind", "title": f"Open towards the {ev['prevailing']} at night",
                    "text": f"On hot-season evenings and nights the wind comes most often from the {ev['prevailing']} "
                            f"({100 * ev['prevailing_share']:.0f} % of hours, about {ev['prevailing_mean_speed_ms']} m/s at the "
                            f"station; calm {100 * ev['calm_share']:.0f} %). Put the larger openings on that side and an outlet opposite.",
                    "evidence": {k: ev[k] for k in ("prevailing", "prevailing_share", "prevailing_mean_speed_ms", "calm_share")},
                    "basis": "Station wind, 10 m in an open field: lower and turned in a street"})
    o = a.get("outdoor_stress")
    if o:
        sun_bad = o["sun"]["hot_season"]["very_strong"] + o["sun"]["hot_season"]["extreme"]
        shade_bad = o["shade"]["hot_season"]["very_strong"] + o["shade"]["hot_season"]["extreme"]
        out.append({"key": "outdoor_shade", "title": "Shade the spaces around the home",
                    "text": f"Outdoors in the hot season, {100 * sun_bad:.0f} % of hours bring very strong or extreme heat "
                            f"stress in the sun, against {100 * shade_bad:.0f} % in the shade (UTCI). Balconies, courtyards, "
                            "access corridors and the walk home need trees or roofs over them.",
                    "evidence": {"sun_very_strong_or_extreme": round(sun_bad, 3),
                                 "shade_very_strong_or_extreme": round(shade_bad, 3)},
                    "basis": "UTCI (Bröde et al. 2012), sun via SolarCal (ASHRAE 55 Appendix C)"})
    dc = a.get("design_conditions")
    if dc and (dc["hours_wet_bulb_over_28c_per_year"] or 0) >= 10:
        out.append({"key": "wet_bulb", "title": "Humid heat limits sweating",
                    "text": f"The wet-bulb temperature reaches 28 °C or more for about {dc['hours_wet_bulb_over_28c_per_year']:.0f} "
                            f"hours a year (highest {dc['max_wet_bulb_c']} °C). Sweat then evaporates poorly, so older people "
                            "and anyone working hard need a cooler refuge during those hours.",
                    "evidence": {k: dc[k] for k in ("hours_wet_bulb_over_28c_per_year", "max_wet_bulb_c")},
                    "basis": "Stull (2011) wet bulb; 28 °C chosen as a level where heat illness rises (cf. Vecellio et al. 2022)"})
    t = a["heatwaves"]["trend_c_per_decade"]
    if t is not None:
        out.append({"key": "trend", "title": "Heatwaves: " + ("getting hotter" if t > 0.3 else "no clear trend yet"),
                    "text": f"The hottest week of each year changed by {t:+.1f} °C per decade in felt heat over "
                            f"{len(a['heatwaves']['weeks'])} years. That is a short record: treat it as a sign, not a projection. "
                            f"The hottest was {a['heatwaves']['hottest']['start']} ({a['heatwaves']['hottest']['mean_heat_index_c']} °C).",
                    "evidence": {"trend_c_per_decade": t, "years": len(a["heatwaves"]["weeks"])},
                    "basis": "Least-squares line through the yearly hottest weeks"})
    shares = {s["label"]: s["hot_season"]["danger_share"] for s in a["sources"].values()
              if s["hot_season"]["danger_share"] is not None and not s.get("synoptic_only")}
    if len(shares) > 1 and max(shares.values()) - min(shares.values()) >= 0.05:      # 5 points: worth saying (chosen)
        listed = ", ".join(f"{k} {100 * v:.0f} %" for k, v in sorted(shares.items(), key=lambda kv: -kv[1]))
        out.append({"key": "sources", "title": "The weather file changes the answer",
                    "text": f"Share of hot-season hours that feel dangerous outdoors: {listed}. Typical-year and reanalysis "
                            "files are smoother and drier than the station record, so a home tested only on them "
                            "looks safer than it is. Test on recorded weather.",
                    "evidence": shares, "basis": "Hot-season heat index of each source, same years"})
    for key, s in a["sources"].items():
        d = s.get("minus_primary")
        if (d and key != a["primary"] and s["kind"] == "Measured" and None not in (d["day_temp_c"], d["night_temp_c"])
                and max(abs(d["day_temp_c"]), abs(d["night_temp_c"])) >= 0.5):      # 0.5 C: worth saying (chosen)
            out.append({"key": f"source_{key}", "title": f"Where the weather is measured matters ({s['label']})",
                        "text": f"Against {a['sources'][a['primary']]['label']}, {s['label']} reads {d['day_temp_c']:+.1f} °C by day "
                                f"and {d['night_temp_c']:+.1f} °C at night, {d['rh_pct']:+.0f} % humidity, in the hot season. "
                                "The same flat can score differently on each file.",
                        "evidence": d, "basis": "Same hours, both stations"})
    return out


# ---------------------------------------------------------------- whole analysis

def analyse(loc):
    """Everything the Climate tab shows. Returns (data, frames for the charts)."""
    sources, primary, tz = load_sources(loc)
    for s in sources.values():
        s["frame"] = with_heat_index(s["frame"])
    f = sources[primary]["frame"].copy()
    era5 = sources["era5"]["frame"]
    for col in ("ghi_wm2", "dni_wm2", "dhi_wm2", "precip_mm", "cloud_pct"):    # what only ERA5 has
        if col in era5:
            f[col] = era5[col].reindex(f.index)

    mon, years = monthly(f)
    season = hot_season([r["mean_heat_index_c"] or -99 for r in mon])
    night_min = nights(f)
    hot = night_min[night_min >= HOT_NIGHT_C]
    weeks = heatwave_weeks(f, season)
    imd = imd_heatwave_days(f, bool(loc.get("coastal")))
    hot_mask = f.index.month.isin(season)
    _, _, _, _, decl = sun_position(pd.date_range(f"2024-{season[0]:02d}-01", f"2024-{season[-1]:02d}-28", freq="1D")
                                    + pd.Timedelta(hours=12), loc["lat"], loc["lon"], tz)

    a = {
        "location": {k: loc[k] for k in ("name", "lat", "lon") if k in loc} | {"coastal": bool(loc.get("coastal")),
                                                                              "utc_offset_h": tz},
        "years": [int(YEARS[0]), int(YEARS[-1])], "years_with_data": years, "primary": primary,
        "monthly": mon,
        "hot_season": {"months": season, "names": [MONTHS[m - 1] for m in season]},
        "diurnal": diurnal(f),
        "hot_nights": {"threshold_c": HOT_NIGHT_C, "per_year_mean": r1(len(hot) / max(1, years)),
                       "by_year": {int(y): int(n) for y, n in hot.groupby(hot.index.year).size().items()},
                       "by_month_mean": [r1((hot.index.month == m).sum() / max(1, years)) for m in range(1, 13)],
                       "hot_season_night_min_c": r1(night_min[night_min.index.month.isin(season)].mean())},
        "heatwaves": {"weeks": weeks, "hottest": max(weeks, key=lambda r: r["mean_heat_index_c"]) if weeks else None,
                      "trend_c_per_decade": trend(weeks, "mean_heat_index_c"),
                      "trend_daily_max_c_per_decade": trend(weeks, "mean_daily_max_c"),
                      "imd_days": imd, "imd_days_per_year_mean": r1(np.mean([r["days"] for r in imd])) if imd else None,
                      "imd_rule": IMD | {"coastal": bool(loc.get("coastal")),
                                         "note": "normal = this record's mean for the day of the year, not IMD's 30-year normal"}},
        "wind": {"year": wind_rose(f, np.ones(len(f), bool)),
                 "hot_season_day": wind_rose(f, hot_mask & is_day(f.index)),
                 "hot_season_night": wind_rose(f, hot_mask & is_night(f.index))},
        "sunlight": sunlight(f, loc["lat"], loc["lon"], tz, season),
        "sun": {"path": sun_path(loc["lat"], loc["lon"], tz),
                "hot_season_sun_north_share": round(float((decl > loc["lat"]).mean()), 2)},
        "comfort": comfort(f, season),
        "outdoor_stress": outdoor_stress(f, tz, loc["lat"], loc["lon"], season),
        "design_conditions": design_conditions(f),
        "degree_days": degree_days(f),
        "rain": rain_and_cloud(f),
        "sources": {},
    }
    years_era5 = max(1, era5.index.year.nunique())
    rain_month = (era5["precip_mm"].groupby(era5.index.month).sum() / years_era5).reindex(range(1, 13)).values         if "precip_mm" in era5 else [np.nan] * 12
    a["koppen"] = koppen([r["mean_temp_c"] for r in mon], rain_month, loc["lat"])
    for key, s in sources.items():
        a["sources"][key] = {k: v for k, v in s.items() if k != "frame"} | {
            "hot_season": season_stats(s["frame"], season),
            "minus_primary": None if key == primary or s["kind"] == "Typical year"
                             else difference(s["frame"], sources[primary]["frame"], season)}
    a["suggestions"] = suggestions(a)
    frames = {"primary": f, **{k: s["frame"] for k, s in sources.items()}}
    return a, frames


def future_base(loc, uploaded):
    """The recorded file the future weather is made from: the recorded heatwave near Chennai,
    else an uploaded file. Returns (path, scored week as ('MM-DD', 'MM-DD')) or (None, None)."""
    c = SITES["Chennai"]
    if km(loc["lat"], loc["lon"], c[2], c[3]) <= TYPICAL_REACH_KM and config.EPW.exists():
        return config.EPW, (f"{config.RUN_START[0]:02d}-{config.RUN_START[1]:02d}",
                            f"{config.RUN_END[0]:02d}-{config.RUN_END[1]:02d}")
    if uploaded and uploaded.exists():
        f = with_heat_index(read_epw(uploaded))
        week = f["hi_c"].resample("1D").mean().rolling(WEEK_DAYS).mean().idxmax()
        start = week - pd.Timedelta(days=WEEK_DAYS - 1)
        return uploaded, (start.strftime("%m-%d"), week.strftime("%m-%d"))
    return None, None


def run(p):
    """Climate stage of a project (oasis.project): analysis, charts, future weather, saved."""
    from oasis import climate_plots, future, project
    loc = dict(project.get(p, "location"))
    up = project.file_of(p, "location", "uploaded_epw")
    loc["uploaded_epw"] = up
    a, frames = analyse(loc)
    folder = project.stage_dir(p, "climate")
    files = {}
    base, week = future_base(loc, up)
    if base is not None:
        try:
            made, summary = future.make(base, loc["lat"], loc["lon"], folder / "future", week=week,
                                        hot_months=tuple(a["hot_season"]["months"]))
            a["future"] = summary
            files |= {f"future_{k}": f"climate/future/{v.name}" for k, v in made.items()}
        except OSError as error:                 # the climate service is down: the rest still stands
            a["future"] = {"error": f"Future weather not made ({error})"}
    else:
        a["future"] = {"error": "No recorded heatwave file for this place: upload a .epw to make future weather."}
    charts = climate_plots.all_charts(a, frames, folder)
    (folder / "climate.json").write_text(json.dumps(a, indent=1, default=str), encoding="utf-8")
    inputs = {"lat": loc["lat"], "lon": loc["lon"], "coastal": bool(loc.get("coastal")),
              "years": a["years"], "stations": loc.get("stations"), "uploaded": bool(up)}
    p = project.set_stage(p, "climate", a, inputs=inputs,
                          files={k: f"climate/{v}" for k, v in charts.items()} | files | {"data": "climate/climate.json"})
    project.set_current(p["id"])
    return p
