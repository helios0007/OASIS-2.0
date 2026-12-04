# Surrogate v2: an hourly surrogate for OASIS (plan, 2026-12-02)

## Why a new surrogate

**v1 today** (`scripts/surrogate/train_surrogate.py`, `oasis/surrogate.py`):
- XGBoost trained on 6,036 EnergyPlus runs: the 1,512-design sweep in each of three outdoor-air cases, plus 1,500 random rooms.
- Accuracy: R² 0.987, MAE 2.4 safe hours (5.1 h on random rooms, worst 28 h).
- It predicts **two numbers**, safe hours and heat dose, for **one week** (1–7 May 2024) and **one cut hour** (20–21 h).
- Any new period, city, future climate, cut hour or metric (night mean, hours ≥ 32 °C) means new sweeps and retraining.
- Window habits and cooking are not inputs, so v1 cannot be used to calibrate.

**v2 predicts the hourly indoor climate** (air temperature, radiant temperature, humidity) from the design, the household's habits and the weather of the past days. All metrics are then computed by the existing `oasis/metrics.py`, exactly as for an EnergyPlus run:
- safe hours with any cut hour or outage pattern
- heat dose
- night mean
- hours ≥ 32 °C
- JOS-3 inputs

The surrogate replaces only the EnergyPlus call; nothing downstream changes.

## What it is for, in thesis order

1. **Instant answers** in the web tool for any period, with an error band. EnergyPlus stays available as the "verify" button.
2. **Calibration in seconds.** Window hours, cooking and airflow become inputs, so thousands of habit combinations can be scored against measured homes (Dhaka, Delhi, Climate Trends Chennai if the data comes) without thousands of runs.
3. **Design search.** An optimiser (Optuna or pymoo NSGA-II) for the most safe hours per rupee within PMAY cost and NBC rules.
4. **Future climate and other cities.** Feed 2030/2050 or Kolkata/Mumbai weather with no new sweep. This holds only inside the trained weather range, so check it (see below).

## What the behaviour test changed (2026-12-02, `scripts/checks/check_behaviour.py`)

- **Window habit is the strongest input after floor level.**
  - Same flat, 1–7 May 2024 heatwave, top floor: 59 safe hours with windows open day and night, 4 with windows shut from 20 h plus cooking.
  - The dusk-closing case is also the one that matches the Chennai homes' 20–21 h peak.
- So the **window close hour (and open hour) must be a continuous input**, not a yes/no `night_vent`. Cooking power is a second, weaker input.
- The surrogate's first use after the tool is **fitting these habits to measured homes**.

## Inputs and outputs

**Static inputs (one per run):**
- design: length, width, height, orientation, floor (top / middle / ground), wall, roof, roof absorptance, window-to-wall ratio, overhang, occupants
- neighbours: shared walls
- **habits:** window-open pattern (open hour, close hour, or day+night), cooking power and timing
- calibration settings: internal mass, wall leakage; mostly fixed, varied only in the calibration sample

**Weather inputs, for each hour:**
- outdoor air temperature, dew point, global sunlight, wind speed and direction
- hour of the day (sine and cosine) and sun height
- **memory of the past:** running means of air temperature and sunlight over 3, 12, 24, 72 and 168 h. These stand in for the concrete storing heat, compactly and in a physically sensible way. Raw lags of 1–6 h are added for the fast part.

**Outputs, for each hour:** indoor air temperature, mean radiant temperature, indoor RH.

The prediction is **not recursive**: each hour comes from weather and design only, never from the model's own previous guess. Errors therefore cannot pile up over a long period.

## Training data

New script: `scripts/simulate/run_hourly_sample.py`.
- **Designs:** about 2,500, drawn with a Sobol / Latin hypercube over the inputs above (ranges as in `run_sample.py`, plus habits).
- **Weather:** each run gets a random 28-day window (plus 7 spin-up days) from:
  - Chennai 2016–2025 recorded, airport, as the main source
  - the city-centre and street-AC versions
  - Oct 2025 – Apr 2026 (Climate Trends period)
  - later, 2030/2050 future-weather files

  Every season is used, not only April–June: winter and monsoon teach the model the low end.
- **Size:** 2,500 runs × 672 h ≈ 1.7 M hourly rows. `run_sample.py` does 1,500 two-week runs in about 5 min on the 24 cores, so this is likely under an hour of compute. Check with a 200-run pilot first.
- **Storage:** a Parquet file in `outputs/surrogate_v2/` (regenerable).

## Model

- **Step A (start here):** gradient boosting (XGBoost on the GPU, or LightGBM), one model per output, on the tabular features above. It is fast, explainable (feature importance, SHAP) and reuses what v1 already does.
- **Step B (only if A misses the evening peak or the slow build-up over a heatwave):** a small temporal network (1D CNN / TCN) over a 168-hour weather window, with the design as a side input, trained on the RTX 5070 Ti. PyTorch would need adding to `.venv`; ask before installing.
- **Uncertainty:** an ensemble of 5 models with different seeds, or quantile models for the 10th / 50th / 90th percentile. Every answer carries a band. Outside the training ranges the tool says so and falls back to EnergyPlus; v1 already has an `outside` check.

## How it is tested (honest numbers only)

| Test | Held back | Pass mark (proposed) |
|---|---|---|
| New designs | 20 % of designs | hourly RMSE ≤ 0.4 °C vs EnergyPlus |
| **New year** | all of 2024, including the 1–7 May heatwave | heatwave safe hours within ±3 h of EnergyPlus; same ranking of design changes (Spearman ≥ 0.95) |
| Extreme heat | hottest 5 % of hours | bias within ±0.3 °C (no flattening of peaks) |
| Evening peak | the 18–22 h hours | peak hour matches EnergyPlus |
| Measured homes | Dhaka 12 homes, Delhi | surrogate vs logger RMSE within 0.1 °C of EnergyPlus vs logger |
| New climate (later) | Delhi or a 2050 file | reported, not required: shows where it stops being valid |

## Active learning (the "gets smarter with use" step)

1. Train the ensemble.
2. Draw 10,000 candidate designs × weeks and score where the ensemble members disagree most.
3. Run EnergyPlus on the 200 most uncertain, add them, retrain.
4. Repeat until the held-out error stops improving (likely 2–4 rounds).

Log each round, so the thesis can show the error falling with each round.

## Milestones

| When | Step | Output |
|---|---|---|
| until 15 Dec | Sem finals. Settle which habits are inputs (from `check_behaviour.py`) | habit ranges fixed |
| 16–31 Dec | **M1** `run_hourly_sample.py` + 200-run pilot (timing, file size) | pilot dataset, timing |
| Jan wk 1–2 | **M2** full dataset; step A models; test report | `outputs/surrogate_v2/metrics.json`, check plots |
| Jan wk 3–4 | **M3** ensemble band + 2–4 active-learning rounds; `oasis/surrogate.py` v2 behind `/api/assess` as instant mode | tool shows instant estimate + band |
| Feb | **M4** calibrate habits with the surrogate (Dhaka / Delhi now, Chennai when data arrives); optimiser (safe hours vs cost) | calibration + Pareto front figures |
| Mar | **M5** step B only if needed; optional room-by-room surrogate for plans (`build_layout` runs) | decision note |

## Decisions needed from you

- Which habits become inputs. Proposed: window pattern and cooking. This depends on the behaviour test results.
- Whether 2024 is held out entirely. Proposed: yes; it is the strongest honest test because the headline week is never seen in training.
- Whether PyTorch can be added to `.venv`. Only needed for step B.
- Whether v1 stays for the static HTML tool. Proposed: yes, until v2 passes its tests.
