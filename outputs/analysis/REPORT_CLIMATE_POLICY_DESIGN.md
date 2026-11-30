# Local climate, PMAY history and design analysis: case block in Chennai

Status 30 Nov 2026: **Parts 1 and 2 done.** Part 3A drafted, waiting for confirmation of the geometry.
Case block: a TNUHDB tenement block, G+3, 6 flats a floor (the project's block Rhino file in `data/layouts/`).
Script: `scripts/analysis/p1a_longterm.py` (re-runnable; downloads cached in `data/weather/raw/`). Numbers: `summary_1A.json`, `tables/1A_*.csv`.

---

## Part 1A: long-term climate (1980–2024)

**Data used:**
- **Main source:** daily maximum and minimum temperature measured at Chennai Meenambakkam (airport) by Meteostat. It's the only measured record back to 1980.
  - Years where fewer than 80 % of Apr–Jun days were reported are greyed out and left out of trends. Night minimums are missing for most years from 1990 to 2014.
  - The Nungambakkam (city) daily file starts only in 2021, so it can't show a trend.
- **Hourly station data** exist only from 2016.
- **ERA5 reanalysis**, hourly, at the city point. It covers humidity and is the cross-check. It is a 25 km grid cell that is partly sea, so it smooths peaks.

### Headline
**The rise shows in humid heat and warm nights, not in daytime maximum temperature.**
- At the airport, daytime summer maximums have risen only slightly (+0.2 °C per decade). Temperature-only IMD heatwaves have not become more frequent.
- Hours of dangerous felt heat (heat index ≥ 41 °C) have doubled since 2016, from 590 to 1,369 h. Warm nights (≥ 28 °C) reached 67 in 2024.
- So the argument should rest on **humid heat and hot nights**. These are what a free-running flat can't shed, and they are exactly where the design weather file and the temperature-only heatwave definition fall short.

| # | Chart | Finding | What it means |
|---|---|---|---|
| 1 | ![](figures/1A_01_monthly_temperature.png) | May is the hottest month. Mean daily max is about 38 °C and mean daily min about 28 °C (1991–2020 normals). | The hot season is Apr–Jun, before the south-west monsoon. |
| 2a | ![](figures/1A_02a_monthly_humidity.png) | Humidity stays high even in May. | Sweat evaporates poorly, so humidity, not just temperature, makes the heat dangerous. |
| 2b | ![](figures/1A_02b_monthly_dew_point.png) | Dew point is about 24–26 °C from April to October. | Night air holds a lot of water, which limits how well the body cools at night. |
| 3a | ![](figures/1A_03a_trend_summer_max.png) | Summer daily max: **station +0.19 °C/decade** (42 years). ERA5 shows −0.32 °C/decade. | Daytime peaks at the airport have risen only slightly. **ERA5 disagrees in sign:** a sea-mixed grid cell isn't a good source for peak trends. Trust the station here. |
| 3b | ![](figures/1A_03b_trend_summer_night_min.png) | Summer night min: station +0.05 °C/decade, but only 19 usable years. ERA5 shows 0.0. | **No clear trend can be shown** for night minimums from 1980 data. |
| 4a | ![](figures/1A_04a_hot_days.png) | Days ≥ 40 °C, average per year: 12.6 in the 1980s, 8.1 in the 1990s, 14.7 in the 2000s, 18.9 in the 2010s, 13.2 in 2020–24. The peak years are 2012 (38) and 2019 (43). | More hot days in the 2010s, but no steady rise. |
| 4b | ![](figures/1A_04b_warm_nights.png) | Nights ≥ 28 °C: 34 a year in the 1980s, **48 a year in 2020–24, and 67 in 2024**. | The clearest change, but see the caution below. |
| 5a | ![](figures/1A_05a_heat_index_hours.png) | Hours with felt heat ≥ 41 °C at the station: **590 h (2016) → 1,369 h (2024)**. ERA5 gives about 200 h a year with no clear trend. | Dangerous humid heat is rising in the measured record. ERA5 undercounts by about 5 times, so measured weather should drive the risk numbers, not ERA5. |
| 5b | ![](figures/1A_05b_wet_bulb_max.png) | Highest hourly wet bulb: station 31.5–31.8 °C in 2019, 2022, 2023 and 2024. Hours ≥ 31 °C: 19 in 2022, 7 in 2024. ERA5's highest is 30.8 °C. | Some hours each year are past the 31 °C limit found for young adults (Vecellio 2022). No hour reaches the 35 °C survival limit. |
| 6 | `tables/1A_06_imd_heatwave_events.csv` | 38 heatwave events (54 days) by the IMD coastal rule, 1980–2024. The 2020s have only 2 events, and **none in 2022–2024**. | **IMD's temperature-only rule missed the 2024 heatwave**, the week OASIS uses (outdoor heat index averaged 45 °C). The official definition doesn't see humid heat. |
| 7 | ![](figures/1A_07_rain_monsoon.png) | Most rain falls Oct–Dec (north-east monsoon), with November about 400 mm. May is dry. | The hot season is dry, so evaporation from the ground doesn't cool the air. |
| 8 | ![](figures/1A_08_psychrometric.png) | 78 % of Apr–Jun hours (2015–2024) have relative humidity of 60 % or more. | Strategies that work in dry heat (evaporative cooling, thermal mass with day closure) suit Chennai less. Air movement and night ventilation fit better. The Givoni zones aren't drawn yet (see open questions). |

**Cautions:**
- **Warm nights:** the station's night minimums are nearly complete only from 2015 onward. Before that, most years had too few readings. A change in the data feed in 2015 can't be ruled out, so treat the 1980s-vs-2020s comparison of warm nights as indicative. ERA5 shows no trend in night minimums.
- **Heat-index hours:** measured hours exist only from 2016, so the doubling is over nine years and could partly be year-to-year swing. 2022–2024 are the three highest years.

---

## Part 1B: the weather homes are designed for vs the weather they get
Script: `scripts/analysis/p1b_weatherfile.py`. Numbers: `summary_1B.json`, `tables/1B_may_daily.csv`.

**The design weather file's May is taken from 1946.** Its header reads: "Period of Record=1944–2025; … May=1946". The TMYx method assembles a typical year from single historical months, and this file's May happens to come from 1946.

| | Design file (May 1946) | Measured May 2024 |
|---|---|---|
| Mean daily max | 36.8 °C | 37.0 °C |
| Mean night min (20:00–06:00) | 28.4 °C | **29.7 °C** |
| Mean humidity | 62.7 % | **71.4 %** |
| Mean daily peak felt heat | 43.7 °C | **48.6 °C** |
| Days with felt heat ≥ 41 °C | 22 | **30 of 31** |
| Nights that stay ≥ 28 °C | 22 | **28 of 31** |

| # | Chart | What it means |
|---|---|---|
| 1 | ![](figures/1B_01_daily_max.png) | Daytime maximums are almost the same in both. On temperature alone, the design file looks fine. |
| 2 | ![](figures/1B_02_night_min.png) | Real nights are 1.3 °C warmer, which leaves less relief for a flat that has to cool down at night. |
| 3 | ![](figures/1B_03_daily_max_felt_heat.png) | Humidity makes the difference: about 5 °C more felt heat every day, and danger on 30 of 31 days. |

**Data notes:**
- The airport reports whole degrees and whole-percent humidity. That is why the same daily peak repeats over 9–14 May 2024 (a flat line, not a data fault).
- The design file has a 65 °C felt-heat spike on 10 May. It comes from 41.1 °C at 58 % humidity at 17:00 in 1946, a dew point above the 31 °C limit OASIS treats as a reading error elsewhere. It's kept as the file has it, but it's probably an error in that 1946 record.

---

## Part 1C: a typical May day vs a heatwave day
Script: `scripts/analysis/p1c_days.py`. Numbers: `summary_1C.json`, `tables/1C_days_hourly.csv`.

- **Typical day:** 26 May 2023, the May day (2016–2024) whose mean felt heat is the median.
- **Heatwave day:** 6 May 2024, the hottest of 1–7 May 2024.
- **Data:** measured airport hours throughout. ERA5 was used only for sunlight, since 1A showed it smooths peaks.

| # | Chart | Finding | What it means |
|---|---|---|---|
| 1 | ![](figures/1C_01_felt_heat_by_hour.png) | Typical day: 8 h at or above 41 °C felt, peaking at 45.8 °C. Heatwave day: **all 24 h at or above 41 °C**, peaking at 54 °C, although its air peaked lower (38 vs 39 °C). | On a heatwave day there's no safe hour outdoors, even at night. Humidity, not air temperature, makes the difference. |
| 2 | ![](figures/1C_02_wind_direction_by_hour.png) ![](figures/1C_02b_wind_rose_day.png) ![](figures/1C_02c_wind_rose_night.png) | The sea breeze (wind from NE–S) arrives at a **median of 11:00** (310 May days, 12 days without). At night the wind stays mostly S–SW rather than turning to a westerly land breeze. | Openings facing south-east and south catch the breeze. The airport is about 12 km inland, so the stand-in site, 1.9 km from the coast, gets it earlier. |
| 3 | ![](figures/1C_03_sun_path.png) | 21 May: sunrise 05:42, sunset 18:28, the sun 82.6° up at noon and slightly **north** of overhead. | In May the roof takes the most sun, and north walls get sun too. |
| 4 | ![](figures/1C_04_sun_on_facades.png) | Heatwave day, sunlight per day (kWh/m²): **roof 6.7**, east 3.3, west 3.1, north 2.3, south 1.5. West peaks at 15:00 (553 W/m²). | The roof gets twice what any wall gets, so the top floor is the worst case. West sun peaks in the afternoon heat. The south wall gets the least in May. |
| 5 | ![](figures/1C_05_city_minus_airport.png) | The city centre was **cooler** than the airport by day (−2.2 to −3.0 °C at 11:00–14:00 on the heatwave day) and about the same at night (−0.6 to +0.6 °C). | No measured urban heat island at city-centre scale in daytime: Nungambakkam is nearer the sea. Street-level heat is a separate question (OASIS's street AC heat scenario). |
| 6 | ![](figures/1C_06_night_air.png) | During the 20:00–06:00 power-cut window the outdoor air never fell below 28.6 °C on the typical night and **31.0 °C on the heatwave night**. | On a heatwave night, opening windows can't flush the flat below about 31 °C, and with the fan off nothing else cools the occupants. |

---

## Part 1D: existing site conditions
Script: `scripts/analysis/p1d_site.py`. Numbers: `summary_1D.json`.

**Stand-in site:** the G+3 tenement blocks of the Kannagi Nagar TNUHDB colony, south Chennai (12.9329 N, 80.2414 E). Moved here on 30 Nov at your request from 12.9312 N, 80.2328 E, which read low-rise (median 5.9 m). The case block itself is in another city and is not placed on the map. Analysis circle: 250 m.

| # | Chart | Finding | What it means |
|---|---|---|---|
| 1 | ![](figures/1D_01_site_map.png) | 126 OSM buildings in the circle, nearly all long tenement blocks. The coast is **1.9 km east**. | Close enough for the sea breeze. |
| 2 | ![](figures/1D_02_orientation.png) ![](figures/1D_02b_spacing.png) | 61 % of long axes lie within 20° of N–S and 37 % within 20° of E–W. The median gap to the nearest building is **3.2 m** (middle half 2.3–4.6 m). | Most blocks run N–S, so their long faces take the east and west sun. The case block's assumed E–W axis is the minority here. Gaps of about 3 m between 13 m blocks block the breeze and shade only the lower floors. |
| 3 | ![](figures/1D_03_shadows_21_may.png) | Open ground in shade on 21 May: 32 % at 09:00, **5 % at noon**, 26 % at 15:00, 47 % at 17:00. | At midday nearly nothing is shaded. The blocks shade each other in the morning and late afternoon. |
| 4 | ![](figures/1D_04_surface_temperature.png) | Land surface temperature on 29 Apr 2024 at 10:27: **mean 46.0 °C** (42.5–47.6 °C) in the circle. | Roofs and ground are already at about 46 °C by mid-morning. |
| 5 | ![](figures/1D_05_ndvi.png) | Mean NDVI 0.21. Only **10 %** of the circle is above 0.3 (green plants). | Very little vegetation to cool the area. |
| 6 | ![](figures/1D_06_ground_surfaces.png) | WorldCover: built/paved **90 %**, grass 10 %, trees under 1 %. | Almost all hard surfaces, with practically no tree cover. |
| 7 | (number) | **Heat exposure index 6.6 of 10 ("High")** over 126 buildings (range 5.7–8.2). **All 126** are at or above the 5.5 decision gate. Main drivers: hot surfaces (2.9 of 3.3 points) and few trees (2.2 of 2.2). | OASIS 2.0's physical index on the OASIS/HVRA 1.0 scale, computed for this circle. It has no social factors. HVRA's own data cover Barcelona only, so no Chennai ward score exists. |

**Cautions:**
- **Heights:** the median building height in the circle is **13.6 m** (max 17.7 m), consistent with G+3 blocks. 124 heights come from satellite data, 1 from an OSM tag and 1 is assumed. OSM outlines cover 33 % of the circle.
- **Shadows:** they leave out trees and use convex outlines.
- **Surface temperature:** it is sensed at 100 m and resampled to 30 m.

## Part 2: PMAY history, and whether it treats climate as a design criterion
Scripts: `p2a_timeline.py`, `p2b_climate_then_now.py`, `p2c_policy_search.py`. The documents are in `data/reference/policy/`, downloaded on 30 Nov 2026 from pmay-urban.gov.in.

### 2A. Timeline
![](figures/2A_01_timeline.png)

Full table with a URL per event: `tables/2A_timeline.csv`.

| Date | Event | Source |
|---|---|---|
| 25 Jun 2015 | **PMAY-Urban launched** (MoHUPA), mission period 2015–2022. Components: ISSR, CLSS, AHP, BLC. EWS house up to **30 m² carpet** (para 2.2). About 2 crore houses planned. | PIB archive; scheme guidelines |
| Mar 2016 | Consolidated scheme guidelines. Minimum house size must "conform to the standards provided in NBC" (para 2.3). Technology Sub-Mission (para 9). | pmay-urban.gov.in |
| 15 Mar 2017 | NBC 2016 (SP 7:2016) released by BIS | BIS |
| 14 Dec 2018 | Eco-Niwas Samhita 2018, Part I (building envelope). A **voluntary** code. | IEA (PIB release UNVERIFIED) |
| 14 Jan 2019 | GHTC-India launched (MoHUA) | PMAY-U newsletter |
| 4 Feb 2019 | TN Combined Development and Building Rules 2019, G.O.(Ms) No. 18 | TN government |
| Mar 2019 | India Cooling Action Plan (MoEFCC). The exact day is UNVERIFIED. | IEA |
| 1 Jan 2021 | Foundation of six Light House Projects, including **Chennai (Perumbakkam, 1,152 flats, G+5, precast + AAC)** | PIB 1685349 |
| 1 Sep 2021 | TNSCB renamed **TNUHDB**, G.O.(Ms) No. 103 | TNUHDB policy note |
| 26 May 2022 | Chennai LHP inaugurated: 26.78 m² carpet per flat, ₹116.27 crore | PIB 1828574 |
| 9 Aug 2024 | **PMAY-U 2.0** approved: 1 crore houses in 5 years. Verticals BLC, AHP, ARH, ISS. | PIB |
| Sep 2024 | PMAY-U 2.0 guidelines: houses of **30–45 m² carpet** (para 1.4) | pmay-urban.gov.in |
| 2024 | ENS 2024. The month is UNVERIFIED, and BEE's file could not be reached. | — |
| 23 Mar 2026 | Greater Chennai Corporation: **1,00,519 PMAY-U houses sanctioned, 78,556 completed**. TN: 6,85,031 sanctioned, 6,20,420 completed. | Rajya Sabha RSUQ-3425 |
| 30 Apr 2026 | NBC 2016 listed as withdrawn, with SP 7:2026 named alongside (reading UNVERIFIED) | eGazette 272177 |

### 2B. Climate then vs now
**Which comparison the argument rests on:** designers don't design to the weather of the launch year. They use a weather file or a code climate zone (ENS 2018: "warm-humid"). So the argument rests on **(a) the design weather file vs recorded heat**. The launch years (b) are context only.

| | May mean daily max | May mean daily min | Hot days ≥ 40 °C | Warm nights ≥ 28 °C | **Hours with felt heat ≥ 41 °C** |
|---|---|---|---|---|---|
| (a) Design weather file (May from 1946) | 36.8 °C | 28.3 °C | 2 | 21 | **49** |
| (b) 2015, PMAY-U launched | 38.1 °C | 27.0 °C | 7 | 6 | 135* |
| (b) 2017, case block under construction (TNSCB) | 39.5 °C | 27.8 °C | 17 | 17 | **256** |
| (b) 2020, Chennai LHP designed | 38.5 °C | 28.4 °C | 7 | 22 | **340** |
| (b) 2024, PMAY-U 2.0 approved | 37.5 °C | 28.9 °C | 5 | 20 | **412** |

\*2015 has no station hours, so this value is ERA5, which undercounts.

**Case block's build year:** a Tamil news report of 5 May 2017 (Daily Thanthi) describes the colony's TNSCB flats as G+3 and under construction or nearly finished. A 2021 report (TrichyXpress) says the flats were allotted in 2018. So it was probably designed in about 2015–16, around the PMAY-U launch. Neither report names the funding scheme (UNVERIFIED). All values in the table are Chennai's (Meenambakkam). The case block itself stands in an inland city. As decided on 30 Nov, it is treated as a typical TNUHDB G+3 design placed in Chennai's climate, not at its real location.

![](figures/2B_01_may_danger_hours.png)

**What it means:** every measured May since 2016 had **102–412 hours** of dangerous outdoor felt heat (eight of the ten years above 250). The design file's May has **49**. A flat that is safe on the design file has been tested against a May about **7 times milder** in felt heat than 2024's. Daytime maximums barely differ (36.8 vs 37.5 °C); the difference is humidity and warm nights. A temperature-based check would miss it.

### 2C. Does PMAY treat climate as a design criterion?
Every page of six documents was searched for: climate, thermal, comfort, heat, ventilation, orientation, shading, insulation, ENS/Eco-Niwas, U-value, RETV, energy efficiency, green building, NBC. All hits are in `tables/2C_hits.csv` and the counts in `tables/2C_counts.csv`.

**Hit counts:**

| Term | PMAY-U 2016 guidelines | PMAY-U operational | PMAY-U 2.0 | AHP SOP | LHP booklet |
|---|---|---|---|---|---|
| Climate | 2 | 2 | 6 | 0 | 8 |
| Thermal / comfort | 0 | 0 | 4 / 4 | 0 | 3 / 4 |
| Heat, ventilation, shading, insulation | **0** | **0** | **0** | **0** | 1 / 1 / 1 / 2 |
| ENS / Eco-Niwas, U-value, RETV | **0** | **0** | **0** | **0** | **0** |
| NBC | 11 | 15 | 16 | 3 | 3 |

The 6 AHP SOP hits on "orientation" are "result-oriented", "Transit-Oriented" and beneficiary "orientation", so none is about building orientation.

**What the documents say:**

| Document | Mentions climate / thermal? | Exact quote | Para / page | Mandatory or advisory? |
|---|---|---|---|---|
| PMAY-U guidelines 2016 (= operational guidelines, same text) | Yes, as a Technology Sub-Mission task | "Technology Sub-Mission will also facilitate preparation and adoption of layout designs and building plans suitable for various geo-climatic zones." … "Simple concept of designs ensuring adequate sunlight and air should be adopted." | Para 9.1, 9.3 (PDF p. 20; operational guidelines PDF p. 31) | **Advisory.** It is a task for the sub-mission, not a requirement for a house. |
| PMAY-U guidelines 2016 | Only size, via NBC | "The minimum size of houses … should conform to the standards provided in National Building Code (NBC)." | Para 2.3 (PDF p. 7) | Mandatory, but for **size only**. A state can reduce it with beneficiary consent. |
| PMAY-U 2.0 guidelines 2024 | Yes | "States/UTs are **advised to create awareness** … on the use of innovative housing construction technologies and materials which enhance thermal comfort, energy efficiency…" | Para 4.13 (p. 5) | **Advisory** (awareness only) |
| PMAY-U 2.0 guidelines 2024 | Yes | "Projects of the AHP vertical **should promote** use of resource efficient, climate responsive… The project should also adopt green building norms in line with prevailing standards… to provide thermal comfort…" | Para 5.2.7 (p. 10) | **Advisory** ("should"). No standard, metric or ENS reference. |
| PMAY-U 2.0 guidelines 2024 | Yes | The sub-mission will work on "Thermally comfortable, climate smart buildings including simple concept of designs ensuring adequate sunlight and air." | Para 6.4 (iv) (p. 27) | **Advisory** (research and promotion task) |
| PMAY-U 2.0 guidelines 2024 | Yes | Extra grant (TIG) for "special innovative/demonstration projects built … using resource efficient, climate responsive… materials" | Para 6.9 (p. 28) | **Optional** incentive for demonstration projects |
| PMAY-U 2.0 guidelines 2024 | Yes | Checklist item: "Whether any Thermal Comfort / Passive design adopted in projects, details thereof" | Annexure-5D, item 29 (p. 74) | A **yes/no disclosure** for private AHP projects. Nothing is required either way. |
| PMAY-U 2.0 guidelines 2024 | Only size and safety, via NBC | Houses up to 45 m² "conforming to the building safety and design standards provided in National Building Code (NBC)" | Para 5.1.3 (p. 6) | Mandatory, for **safety and design standards** |
| AHP SOP | No | — | — | — |
| LHP Chennai booklet | Yes, as a selling point | "The thermal and acoustic insulation provided by the AAC block masonry, facilitates reduction in energy towards maintaining comfort level temperature" and "K value 0.122 kcal/h/m°C of AAC blocks" | PDF p. 13–14 | A **description** of the chosen technology. Not tested against any heat target. |

**Conclusion:**
- **Advisory only:** across the PMAY-U guidelines (2016 and the revised operational guidelines) and PMAY-U 2.0 (2024), climate and thermal comfort appear only as advice or optional incentives. They are things to "promote", be "aware" of, or "should" adopt, or a yes/no item on a checklist.
- **Nothing measurable:** none of the documents mentions Eco-Niwas Samhita, a U-value, RETV, ventilation, shading or insulation. None sets a measurable thermal or heat-safety requirement for the house.
- **The only binding reference is the NBC,** and it is invoked for house size (2015/16) and for "safety and design standards" (2.0), not for heat.
- **Climate wording is growing:** it rises from 2 mentions (2016) to 6, plus "thermal comfort" 4 times, in 2.0. It sits in the technology sub-mission and voluntary AHP clauses.
- **Even the showcase stops short:** the Chennai Light House Project markets AAC's insulation but reports no indoor-temperature result.

**On the evidence found, PMAY treats climate as an aspiration, not a design criterion.** No document requires a flat to be checked against heat.

**Limits:**
- **ENS 2024** couldn't be read: BEE's link returns "Page Not Found".
- **TNUHDB's design standards** aren't public.
- **TN adoption of ENS:** whether Tamil Nadu has notified ENS as mandatory is UNVERIFIED.
- **Missing documents:** any of these could change the conclusion for Chennai specifically.

---

## Part 3: Design analysis of the case block

The case block: a TNUHDB tenement block, G+3, 6 flats a floor, built about 2017. It is treated as a **typical TNUHDB design in Chennai's climate** (decided 30 Nov), not at its real inland location. Read from its Rhino model, which was drawn from the TNUHDB plate (unit plan 3700 × 7200 mm, room labels) and two photos. Script: `scripts/analysis/p3a_geometry.py`. Data: `unit.json`, `tables/3A_rooms.csv`, `tables/3A_openings.csv`.

### 3A. Geometry (draft, not yet confirmed)

![Unit plan](figures/3A_01_unit_plan.png)

*What this means:* the flat is one bedroom, a living-entrance room, a kitchen and a store in 21.2 m² of rooms. The bedroom's only outside opening is the door to the rear balcony.

![Block plan](figures/3A_02_block_plan.png)

*What this means:* the block is a walk-up with no corridor. Each stair core serves two flats a floor, so every flat has a front (south) face and a rear (north) face.

| Item | Value | Status |
|---|---|---|
| Storeys | 4 (G+3) | ASSUMED (photos) |
| Flats a floor / in total | 6 / 24 | FROM DRAWING / ASSUMED |
| Block length × depth | 29.70 × 7.20 m (+1.20 m front verandah) | FROM MODEL / FROM DRAWING |
| Access | stair core 2.5 m wide between each pair of flats; shared front verandah; no corridor, no lift | FROM DRAWING (width ASSUMED) |
| Floor to floor / slab / room height | 3.00 / 0.15 / 2.85 m | ASSUMED |
| Plinth / roof parapet | 0.45 m / 0.90 m | ASSUMED |
| Walls | 230 mm brick outside, 115 mm partitions | ASSUMED |
| Carpet area (sum of rooms) | 21.2 m² (model); 20.3 m² if the plate's room labels are used; plate plinth area 28 m² | FROM MODEL / FROM DRAWING |
| Bedroom | 1.97 × 3.49 m (plate label 3.25 × 2.1) | FROM MODEL |
| Living / entrance | 1.97 × 2.14 m (plate 2.1 × 2.1) | FROM MODEL |
| Store | 1.27 × 3.49 m (plate 3.25 × 1.25) | FROM MODEL |
| Kitchen | 1.27 × 2.14 m (plate 2.1 × 1.2) | FROM MODEL |
| Toilet | 1.25 × 2.36 m (plate 2.5 × 1) | FROM MODEL |
| Windows | kitchen S 0.70 m, living S 0.70 m, store N 0.80 m; all 1.2 m high, sill 0.9 m | width FROM MODEL, height ASSUMED |
| Ventilator | toilet N 0.75 × 0.60 m, sill 1.8 m | width FROM MODEL, height ASSUMED |
| Doors | entrance S 0.75 m; bedroom to balcony N 0.75 m; toilet to balcony W 0.70 m; internal 0.70–0.75 m; all 2.1 m high | width FROM MODEL, height ASSUMED |
| Rear balcony | 1.11 m deep, recessed; concrete jali at the toilets | FROM MODEL / photo |
| Sunshade (chajja) | none drawn: front openings under the verandah slab above, rear openings behind the recessed balcony | UNKNOWN |
| North | plan top (rear balcony side) faces north | ASSUMED |
| Spacing to the next blocks | not in the model | UNKNOWN |

The plate's room labels do not add up to its 3.70 m overall width: 1.25 + 2.1 = 3.35 m against 3.24 m between the outside walls. They probably include the walls, so the model's rooms are larger or smaller than the labels by up to 0.24 m.
