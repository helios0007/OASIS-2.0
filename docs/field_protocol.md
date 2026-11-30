# Field checks in Chennai: what to measure and how OASIS scores it

The instruments, sites and household survey are in `chennai_field_and_data_research.md` (sections 1C and 2). This page sets out what the scoring scripts need, so that the measurements can be compared with OASIS hour by hour.

## 1. Indoor air in flats (scored by `scripts/checks/run_field_check.py`)

**Where**
- 5–10 loggers in one block that the tool has as a plan. The Sengulam block (U1–U6) is the plan the scripts use by default. For another block, load its Rhino file in /sim and put its name in the `block` column.
- Pair top-floor flats with middle-floor flats on the same side.
- One logger per flat, in the room where people spend the evening: hang it 1.1–1.5 m above the floor, away from direct sun, the fan motor, the stove and the fridge.
- Write down which room each logger is in, using the plan's own names: Bedroom, Living, Kitchen, Store or Toilet.

**When**
- From the last week of April to mid-May: at least 14 days, and ideally 21–28.
- Logging every 15 minutes, with the logger clock set to IST.
- The tool reads airport weather (Meteostat) for those dates. It only has dates up to the last day the station file covers (`oasis.period.last_recorded_day()`), so run the check after that file has been updated.

**What else to log**
- **Power cuts:** the date, start and end of every cut, as a household records them. These go in `power_cuts.csv`.
- **Window and door habits** (the survey in section 2). Write the usual opening and closing hours in the notes. Hours that differ from the model's defaults are the first thing to check if the error is large.
- **One outdoor logger in the shade** (north balcony or a terrace mast). It shows how far the street air is from the airport's, and is what the Map view's "street air" option models.

**Files** (folder `data/field/`)

```
sites.csv        logger,unit,storey,room,start,end,cut_start_hour,cut_length_h,block
                 L01,U3,4,Bedroom,2027-04-25,2027-05-15,20,1,sengulam_block
loggers/L01.csv  the logger's own export (HOBO, Elitech, EasyLog...: date-time, temperature, RH columns)
power_cuts.csv   date,start,end      2027-05-02,20:05,21:10
```

**Run it**

```
python run_server.py                 (in one window)
python scripts/checks/run_field_check.py            -> outputs/field/summary.json, field_<logger>.png
```

**How each logger is scored**
- **Error measures (ASHRAE Guideline 14):** hourly RMSE and bias. To pass, CV(RMSE) must be at most 30 % and NMBE must be within ±10 %. These are the same measures as the Validation view's Dhaka and Delhi homes.
- **Hottest hours:** the bias in the hottest 10 % of hours. Safe hours depend on these.
- **Power-cut hours:** the bias during the logged cuts.
- **Timing:** the hour of the peak on the average day, model against measured. The Dhaka homes peak three hours later than the model, and this is the check that would confirm or settle that.

## 2. Street heat (the SOLWEIG check)

SOLWEIG predicts the mean radiant temperature (Tmrt) 2 m above the ground. To check it, measure the same quantity on a street walk.

- **Kit:** a 40 mm black globe thermometer (grey or black table-tennis ball, matt black paint, a thermistor inside), plus an air temperature/humidity probe in a shaded radiation shield, plus a hand anemometer. Hold everything at 1.1 m.
- **Route:** 8–12 fixed points in the zone shown on the Map, mixing open sun, the shade of buildings, the shade of trees, a narrow lane and a wide road. Record each point's GPS position.
- **Times:** 11:00 and 15:00 on two or three clear days, plus 21:00 once. At each point, wait 5 minutes for the globe to settle, then take a reading every 30 seconds for 2 minutes.
- **Tmrt from the globe** (ISO 7726, forced convection):
  Tmrt = [(Tg + 273)^4 + 1.1e8 · v^0.6 / (ε · D^0.4) · (Tg − Ta)]^0.25 − 273,
  where ε = 0.95 and D = 0.04 m.
- **Comparing:** compare with the SOLWEIG Tmrt cell at the same point and hour, for the same weather day. Run the zone with that period's weather. Expect a scatter of a few °C; what matters is the bias and whether the open, building-shade and tree-shade points come out in the same order.

## 3. What each check proves

| Check | Shows | Where |
|---|---|---|
| Measured homes in Dhaka and Delhi | The calibrated airflow and thermal model in real homes, but not in Chennai | Validation, Measured homes |
| Chennai loggers (this page) | The tool on the homes it is meant for | `scripts/checks/run_field_check.py` |
| ASHRAE 140 tests 600FF, 900FF, 650FF and 950FF | OASIS writes and runs EnergyPlus models correctly, including night ventilation | `scripts/checks/run_crosscheck.py` |
| ISO 13790 5R1C | The ranking of the changes does not depend on the engine | `scripts/checks/run_crosscheck.py` |
| Radiance against exact answers | The daylight maps | `scripts/checks/run_crosscheck.py` |
| JOS-3 against ISO 7933 | The body model's 38 °C verdicts | `scripts/checks/run_crosscheck.py` |
| Street walk (section 2) | SOLWEIG's street heat | Section 2 above (compared by hand for now) |
