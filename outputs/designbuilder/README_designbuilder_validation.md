# OASIS vs DesignBuilder: code-to-code check (3 Dec 2026)

**Question:** Is OASIS built correctly? Does an independent, widely used tool (DesignBuilder 2025.1, EnergyPlus 23.1) give the same answer for the same flat and the same weather?

## Case
- The OASIS baseline behind the decision slides is a 6 x 5 x 3 m top-floor room (30 m2).
  - Construction: 230 mm plastered brick walls, 150 mm RCC roof (solar absorptance 0.7), adiabatic floor.
  - Windows: single glass (U 5.8, SHGC 0.8), 15 % window-to-wall ratio on the north and south walls, 50 % of each window openable and open day and night.
  - Gains: 4 people at 100 W each, 100 W of appliances on the OASIS schedule, 320 m2 of internal mass (115 mm brick partition).
- **Weather:** `data/weather/chennai_heatwave.epw`, the same file in both tools. 7 spin-up days, then 1-7 May 2024 scored.
- **Geometry:** imported into DesignBuilder as gbXML (`oasis_box.xml`), so the wall, roof and window areas are identical.
- **Scoring:** both tools are scored with OASIS's own `metrics.py`: heat index below 41 C, ASHRAE 55 fan credit, fan off 20-21 h during the cut.

## Results
| Check | Air temp bias | RMSE | Safe hours, no cut / cut |
|---|---|---|---|
| OASIS (reference) | - | - | 62 / 59 |
| DesignBuilder, default settings | +0.57 C | 0.61 C | 23 / 22 |
| DesignBuilder, wind pressure set as in OASIS | +0.01 C | 0.01 C | 60 / 57 |
| Sealed room (windows shut), aligned | +0.03 C | 0.04 C | 0 / 0 |
| White roof (absorptance 0.2), aligned | +0.01 C | 0.01 C | 101 / 97 (OASIS 102 / 98) |
| White roof, DB default | - | - | 79 / 76 |

- The engine version makes no difference: OASIS's IDF gives identical results in EnergyPlus 23.1 and 26.2 (bias 0.00 C).
- The whole 0.57 C gap comes from one setting, the wind pressure coefficients.
  - DesignBuilder uses its own Cp table; OASIS uses EnergyPlus's surface-average correlation (Swami & Chandra).
  - DesignBuilder's Cp table gives about 30 % less airflow (1,500 vs 2,130 m3/h).
  - Volume, opening type and wall cracks together moved the result by less than 0.05 C (tested one at a time).
- **The decision holds in both tools.**
  - With the white roof: +40 safe hours in OASIS, +41 in DesignBuilder aligned, +56 in DesignBuilder default.
  - The cut raises the 20:00 heat index by about 6.5 C in every case.
  - The white roof alone never brings the 20:00 cut hour below 41 C.

## Part 2: the case-study unit (5 rooms, G+3 tenement)

**Model.** `OASIS_DB_sengulam_unit.dsb` (file name kept; the block is not named in outputs) was built in DesignBuilder from the OASIS plan (`sengulam_unit.xml`, gbXML).
- Inputs match OASIS: same weather, constructions, glazing, 4 overhangs, adiabatic floors and 230 mm party walls.
- Same people (4 in the bedroom at night, 4 in the living room by day), 50 W in each of the kitchen and living room, and the same internal mass per room.
- Windows and doors are always open; the entrance door is shut.
- Both runs are scored with the same OASIS code (`room_hourly`, `occupied_hourly`). Household = living room by day, worst bedroom at night.

| Case | Household safe hours, no cut / cut | Bedroom | Living | Air bias, bedroom / living | RMSE, bedroom / living | 20:00 heat index, no cut → cut |
|---|---|---|---|---|---|---|
| OASIS | **96 / 91** | 84 | 108 | - | - | 39.7 → 46.4 C |
| DesignBuilder as built (its default Cp) | 59 / 56 | 54 | 84 | +0.48 / +0.60 C | 0.53 / 0.72 C | 41.3 → 48.0 C |
| DesignBuilder, OASIS Cp only | **92 / 87** | 78 | 106 | +0.12 / +0.10 C | 0.15 / 0.13 C | 40.0 → 46.7 C |
| DesignBuilder, all inputs aligned | 89 / 84 | 75 | 104 | +0.15 / +0.11 C | 0.18 / 0.15 C | 40.0 → 46.7 C |

What the variants show:
- **Wind pressures (Cp) explain almost the whole gap again**, as in the box. On their own they close 33 of the 37 hours.
- The other settings move the result by 0–10 hours, tested one at a time on DesignBuilder's own file:
  - DesignBuilder's real opening type vs OASIS's simple opening: −10 h
  - roof cracks: 0 h
  - air volume: +1 h
- The engine version makes no difference: rerunning DesignBuilder's exported file in the container reproduces DesignBuilder exactly (59 / 56).

What is left after aligning (about 0.1 C, 4–7 hours) is geometry:
- DesignBuilder measures rooms to the inner wall faces, so the floor areas and volumes are 25–40 % smaller (bedroom 15.3 vs 20.6 m3).
- Doors start 0.16 m above the floor.
- The living-room window imported smaller (0.61 vs 0.84 m2).

**The cut effect agrees in both tools.** The cut costs 3–5 safe hours and raises the 20:00 household heat index by about 6.7 C in every case. The bedroom and living-room temperature curves have the same shape hour by hour (fig3).

Files:
- `sengulam_unit.xml`
- `designbuilder_unit_export.idf`
- `unit_hourly_all_cases.csv`
- `unit_safe_hours_both_tools.csv`
- `unit_evening_peak.csv`
- `fig3_unit_hourly_oasis_vs_designbuilder.png`
- `fig4_unit_safe_hours_both_tools.png`

## What this does and does not show
- It **does** show that OASIS builds and runs its EnergyPlus model correctly. The geometry, constructions, sun, internal gains and airflow solver match a commercial tool to 0.01 C once the inputs are the same.
- It does **not** show that the model matches real homes. That needs the measured data (Dhaka loggers, Chennai field loggers).
- **Main finding:** safe hours depend strongly on airflow. A 0.6 C warmer room (DB default) cuts the baseline from 62 to 23 safe hours. That is the same as OASIS's own error band (`safe_hours_low`: 28). Report the baseline as a range and lead with the *difference* between designs, which both tools agree on.

## Which wind pressures? (Dhaka check, 3 Dec 2026)
OASIS now has DesignBuilder's default wall table as an option (`cp_table: "designbuilder"` in `oasis/build_idf.py`; read from `designbuilder_export.idf`: 0.2 windward, 0.05 at 45°, -0.25 / -0.3 beyond).
- Test room: it reproduces DesignBuilder's default to 0.04 C (26 vs 23 safe hours, mean 35.91 vs 35.95 C).
- 12 measured Dhaka homes, adopted settings (`calibrate_homes.py --airflow afn --validate Dhaka --cp ...`):

| Wind pressures | May-June RMSE / bias | July-Aug RMSE / bias |
|---|---|---|
| OASIS (surface average) | 1.11 / +0.37 C | 1.05 / +0.32 C |
| DesignBuilder default | 1.12 / +0.39 C | 1.07 / +0.35 C |

- **The Dhaka data cannot tell the two apart** (0.02 C). They don't settle which table is right for a Chennai flat in a heatwave week, where the two differ by 0.5 C. Only Chennai loggers can. Until then the wind pressures are the largest known uncertainty in the baseline. Keep the error band, and lead with the difference between designs.

## Files
- `OASIS_DB_validation.dsb`: the DesignBuilder model (in `outputs/`)
- `oasis_box.xml`: the geometry handed to DesignBuilder
- `designbuilder_export.idf`: the EnergyPlus file DesignBuilder generated (evaluation licence, compressed)
- `hourly_air_temp_all_cases.csv`, `hourly_oasis_vs_db_default.csv`, `safe_hours_both_tools.csv`
- `fig1_hourly_oasis_vs_designbuilder.png`, `fig2_safe_hours_both_tools.png`

## Not done yet
- The aligned and white-roof DesignBuilder cases were produced by editing DesignBuilder's exported IDF and running it in EnergyPlus 23.1, not through the DesignBuilder interface.
- The case-study unit's aligned variants were made the same way (DesignBuilder's own exported IDF, edited, run in EnergyPlus 23.1). The "as built" case is the real DesignBuilder run.
