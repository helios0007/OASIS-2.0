# Validating an indoor-overheating simulation tool (OASIS vs DesignBuilder, field loggers, surrogate) and the landscape of comparable tools

Research notes, 3 Dec 2026. These notes came from about 20 web searches and fetches. Several primary PDFs could not be fetched: the Annex 80 KPI report on iris.polito.it and two MDPI papers returned HTTP 403. Points that come from background knowledge and have no retrieved source are under **Inferences** or **Gaps**, never under Cited Findings.

## Q1. Accepted acceptance criteria (ASHRAE G14, IPMVP, ASHRAE 140, IEA Annexes, CIBSE) and thresholds used for free-running indoor temperature

### Takeaway
ASHRAE Guideline 14 sets hourly limits of CV(RMSE) ≤ 30% and NMBE ≤ ±10%, and monthly limits of 15% and ±5%. Those limits were written for whole-building energy, not indoor temperature. Free-running temperature studies either reuse the indices (stricter, roughly 20% CVRMSE) or add absolute limits of about 1–1.5 °C RMSE, and several authors warn that RMSE and MBE miss errors in profile shape and timing. No standard sets a temperature acceptance threshold, so OASIS has to state its own criteria and justify them.

### Cited Findings
- Guideline 14 tolerances: CV(RMSE) 30% and NMBE ±10% for hourly data, 15% and ±5% for monthly data. — [Burman/Jain 2020 SimBuild (UCL)](https://discovery-pp.ucl.ac.uk/10117731/3/Burman_2020_BPA_SimBuild_JainN.pdf); [NREL 2019](https://www.nrel.gov:443/docs/fy19osti/70865.pdf)
- NREL notes that the hourly targets are meant for whole-building energy consumption data. Guideline 14 itself covers measurement of energy and demand savings, so applying it to indoor temperature is an extrapolation. — [NREL 2019](https://www.nrel.gov:443/docs/fy19osti/70865.pdf); [EVO IPMVP Q&A on calibration tolerance](https://evo-world.org/en/contact-us-mainmenu/questions-answers/1374-recent-acceptable-calibration-tolerance-in-ipmvp)
- ORNL work argues that Guideline 14 indices are deterministic, so they cannot show that several different calibrated solutions may exist (equifinality). — [ORNL, Suitability of ASHRAE Guideline 14 metrics for calibration](https://impact.ornl.gov/en/publications/suitability-of-ashrae-guideline-14-metrics-for-calibration/); [New et al. 2016](https://web.eecs.utk.edu/~jnew1/publications/2016_ASHRAE_G14.pdf)
- One EnergyPlus model was calibrated to hourly space air temperatures with MBE within ±5% and CV(RMSE) under 10%, stricter than Guideline 14. It came within ±1.5 °C for 99.5% of hours and within ±1 °C for 93.2%. This is a useful way to report "percent of hours within ±1 °C". — [OSTI 1236174](https://www.osti.gov/servlets/purl/1236174)
- Clima 2022, free-running Montreal dwellings: the models met MBE ±10% and CVRMSE < 20%, and calibration stopped once RMSE fell below 1.5 °C. — [Clima 2022 proceedings (TU Delft)](https://proceedings.open.tudelft.nl/clima2022/article/download/340/319/328)
- Thounaojam, Vaidya, Singh and Prakash (IIHS, BSO 2022), Bengaluru, India: a passive mixed-mode experimental building modelled in DesignBuilder/EnergyPlus and calibrated on one month of hourly air and surface temperatures.
  - It met Guideline 14 thresholds (MBE 9%, RMSE 14%).
  - The authors flag "the inability of the MBE and RMSE to capture significant errors in the shape of the indoor temperature profiles", and stress that window operation is key when calibrating a passive building.
  - Changing global horizontal radiation in the on-site AMY weather file had no effect on results, which exposed a problem in the measured data. — [Thounaojam et al. 2022, BSO](https://www.bath.ac.uk/publications/full-papers-bso-2022/attachments/Calibrated_model_of_an_experimental_building_to_test_passive_thermal_comfort_solutions_for_the_Global_South.pdf)
- A Zagreb case reported RMSE 0.79 °C and cvRMSE 3.58% for temperature, and called this "well below" the guideline limits. Percent CV(RMSE) on temperature in °C is a much easier test than on energy. — [Chiesa 2023 / iris.polito](https://iris.polito.it/bitstream/11583/2988176/1/Chiesa_2023_J._Phys.__Conf._Ser._2600_092022%20%282%29.pdf) (as summarised in search results)
- One living-lab study argues that free-floating validation should compare operative temperature, not only air temperature. Another recommends calibrating fabric in an unoccupied free-running period so that occupancy and window behaviour are separated out. — [e3sconf IAQVEC 2023 (polito)](https://iris.polito.it/bitstream/11583/2980628/1/e3sconf_iaqvec2023_04002.pdf); [Clima 2022](https://proceedings.open.tudelft.nl/clima2022/article/download/340/319/328)
- IEA EBC Annex 80 (Resilient Cooling) has:
  - a Dynamic Simulation Guideline (DCE Technical Report 299, 2021; Version 2 as DCE Report 306, Feb 2023), which sets common boundary conditions, reference buildings, present and future weather and KPIs for summer overheating and resilience; [DCE 306](https://vbn.aau.dk/ws/files/514931326/Dynamic_simulation_guideline_DCE_report_No.306.pdf); [DTU Orbit](https://orbit.dtu.dk/en/publications/iea-ebc-annex-80-dynamic-simulation-guideline-for-the-performance/)
  - a KPI report (May 2024, DOI 10.52776/RHET5776). [Annex 80 KPI report (polito)](https://iris.polito.it/handle/11583/2990562); [ULiège record](https://orbi.uliege.be/handle/2268/319823)
- Annex 80 resilience KPIs named in the literature:
  - IOD (Indoor Overheating Degree): indoor temperature excess above comfort limits.
  - AWD (Ambient Warmness Degree): severity of outdoor heat.
  - Overheating escalation factor α (≈ IOD/AWD): near 0 means no added risk, 0–1 means slight, ≥ 1 means significant.
  - HE (hours of exceedance) and DoS (degree of shock).
  - [ULiège: Resilient passive cooling strategies during heat waves](https://orbi.uliege.be/bitstream/2268/328301/1/Resilient%20passive%20cooling%20strategies%20during%20heat%20waves%20-%20Aquantitative%20assessment%20in%20different%20climates.pdf); [AAU MRD 2025 glossary](https://projekter.aau.dk/projekter/files/764738113/Resilient_Cooling_Strategies_MRD_Jan25.pdf); [multi-criteria thermal resilience certification scheme](https://orbi.uliege.be/bitstream/2268/317854/1/Multi-criteria%20thermal%20resilience%20certification%20scheme%202.pdf)
- Attia et al. 2021 (Energy and Buildings 239, 110869) set the conceptual basis.
  - Heat waves and power outages are the two disruptors.
  - Resilience criteria are vulnerability, resistance, robustness and recoverability.
  - Key issues include the resilience timeline, its stages, and critical indoor limits. — [Attia et al. 2021 (ULiège PDF)](https://orbi.uliege.be/bitstream/2268/257863/1/Final_01.pdf); [SINTEF record](https://sintef.no/en/publications/publication/1897324)
- A Carleton University paper notes that heat waves often coincide with grid disruptions, and uses thermal resilience metrics during heat waves. — [eScholarship](https://escholarship.org/content/qt3mx9t3xc/qt3mx9t3xc.pdf)

### Inferences
- A defensible OASIS validation table could report all of the following:
  - RMSE (°C), MBE (°C), NMBE/CV(RMSE) (%) "for comparability with Guideline 14", and R².
  - Percent of hours within ±1 °C and ±2 °C.
  - Error in daily max, daily min and daily range.
  - Peak-timing lag in hours, from cross-correlation (OASIS already has `check_lag.py`).
  - Agreement on the decision metric itself: safe hours and the ranking of interventions.
- The Dhaka result (RMSE about 1.0 °C, bias +0.24 °C) fits within the published free-running practice (RMSE < 1–1.5 °C). The 3 h early peak is exactly the "shape" error that Thounaojam et al. say Guideline 14 indices miss. Report it openly as a known limitation, with a lag metric.
- Annex 80's IOD, AWD and α could be computed alongside safe hours to make OASIS speak the resilient-cooling KPI language. The thesis's "heatwave + power cut" scenario maps directly onto Attia's two disruptors.

### Gaps
- Could not fetch the full Annex 80 KPI report (403), so no exact definitions of outage-specific KPIs (for example thermal autonomy during an outage, or SET-based "habitability hours"). Check the report directly.
- CIBSE TM63 (2025 guidance on overheating assessment for domestic buildings) and CIBSE TM59/TM52: no validation thresholds retrieved.
- IEA EBC Annex 58 (full-scale dynamic testing, Holzkirchen twin-house empirical validation) and Annex 71: not retrieved in this session. Annex 58 is the main empirical-validation precedent and should be cited from its final reports.
- IPMVP: no specific temperature tolerances found. It defers to Guideline 14-type indices for energy.

## Q2. Code-to-code comparison: DesignBuilder vs native EnergyPlus (and IES/TRNSYS); sources of discrepancy and fair setup

### Takeaway
The best-documented inter-model overheating study is EnergyPlus vs IES VE on London flats, not DesignBuilder. The main finding is that **wind-driven natural ventilation (AFN vs MacroFlo) and surface convection algorithms** cause most disagreement. EnergyPlus predicted high TM59 overheating risk in 7 of 9 variants where IES predicted low risk in all 9. DesignBuilder's "Calculated" natural ventilation is EnergyPlus AirflowNetwork, so OASIS vs DesignBuilder is mainly a test of input translation and defaults, not of the solver.

### Cited Findings
- Petrou, Mavrogianni, Mylona, Raslan, Virk and Davies (2019), BSERT 40(1):30–46, DOI 10.1177/0143624418792340. They modelled 9 variants of a naturally ventilated London flat. EnergyPlus predicted high TM59 overheating risk in 7 of 9 variants, while IES VE predicted low risk in all. Wind-driven ventilation and surface convection algorithms were the main sources of discrepancy. They conclude that the choice of tool "could greatly impact the predicted risk of overheating" and call for empirical validation of naturally ventilated homes. — [UCL Discovery AAM](https://discovery.ucl.ac.uk/10075254/1/Davies_Inter-model%20comparison%20of%20indoor%20overheating%20risk%20prediction%20for%20English%20dwellings_AAM2.pdf); [AIVC](https://www.aivc.org/resource/inter-model-comparison-indoor-overheating-risk-prediction-english-dwellings)
- Petrou et al. 2017 poster (Nottingham):
  - Natural ventilation was modelled with EnergyPlus AFN and with IES MacroFlo.
  - IES flow rates exceeded EnergyPlus by up to 135%.
  - With wind speed set to zero, flows agreed closely, so the gap is wind-driven.
  - Mean indoor temperature in EnergyPlus was 0.64 °C higher than in IES. — [UCL poster](https://discovery.ucl.ac.uk/10058392/1/Petrou-Poster-nottingham-2017.pdf)
- DesignBuilder's support article says its "Calculated" natural ventilation option uses EnergyPlus AirflowNetwork (AIRNET). Users set opening and crack sizes, pressure coefficients and control strategies, and EnergyPlus computes wind- and buoyancy-driven flows between zones. This is a vendor statement, not a validation. — [DesignBuilder support: Is DesignBuilder suitable for modelling natural ventilation?](https://support.designbuilder.co.uk/support/solutions/articles/103000181419-is-designbuilder-suitable-for-modelling-natural-ventilation-)
- Winkler et al. (NREL) compared EnergyPlus AFN with CONTAM and an AIM-2 EMS implementation for residential infiltration and reported good agreement. — [NREL 70230](https://www.nrel.gov/docs/fy18osti/70230.pdf)
- EnergyPlus AFN has been compared with CFD for cross-ventilation (Cruz-Salas 2025). The numerical results were not retrieved. — [Revista Ingeniería UNAM 2025](https://www.revistaingenieria.unam.mx/numeros/2025/v26n1-06.pdf)

### Inferences
These are recommendations for a fair OASIS vs DesignBuilder comparison, based on the discrepancy sources above and known EnergyPlus behaviour. They are not taken from a retrieved source.
1. **Same engine version, same weather.** Run DesignBuilder on the same .epw (`chennai_heatwave.epw`) with the same run period and spin-up. Be aware that DesignBuilder may bundle a different EnergyPlus version than 26.2.
2. **Export DesignBuilder's IDF and diff it against the OASIS IDF**, object by object. Most differences will be defaults rather than physics:
   - SurfaceConvectionAlgorithm:Inside/Outside (DesignBuilder often uses TARP/DOE-2 or "Adaptive"),
   - Timestep (DesignBuilder default is often 4–6 per hour; check OASIS),
   - ground and floor boundary (adiabatic vs Site:GroundTemperature vs Kiva),
   - window model (simple U/SHGC vs layered glazing, frame and divider),
   - window opening control (temperature- or schedule-based AFN venting, discharge coefficient, openable fraction),
   - wind pressure coefficients (surface-averaged vs user CP), terrain and wind-profile settings,
   - internal mass, infiltration (AFN cracks vs ZoneInfiltration), occupancy, lighting and equipment schedules,
   - shading and solar distribution (FullExterior vs FullInteriorAndExterior),
   - ceiling-fan handling: DesignBuilder has no "fan cooling credit", so compare air temperature and RH first and compute heat index and safe hours identically outside both tools.
3. **Tiered comparison.** (a) A matched "simple ventilation" case with fixed ACH and both tools forced to identical inputs. This should agree to about 0.1–0.3 °C if the inputs truly match. (b) Each tool's native natural-ventilation mode. (c) Apply one change at a time (convection algorithm, wind on/off, ground model) to attribute the gap. This mirrors Petrou et al.'s wind-off test.
4. **Report:** hourly overlays, RMSE/MBE/max absolute difference, daily max/min, AFN air-change rates per hour, surface temperatures and mean radiant temperature, safe hours, and whether the **intervention ranking** is preserved (Spearman rank correlation of intervention gains). The decision-level agreement matters most for a design tool.

### Gaps
- No published DesignBuilder-vs-native-EnergyPlus overheating comparison was found. A search for "DesignBuilder AIRNET validation" or BESTEST results for DesignBuilder could fill this.
- TRNSYS vs EnergyPlus free-running comparisons were not retrieved.

## Q3. Why free-running models peak early vs measurements, and published fixes

### Takeaway
An early modelled peak usually points to too little effective thermal capacitance (furniture and contents, partitions, unmodelled mass) or wrong mass coupling, plus behaviour and sensor effects. The standard fix is to calibrate internal mass or a zone capacitance multiplier against measured air temperature. No retrieved paper explicitly documents fixing peak timing this way.

### Cited Findings
- EnergyPlus offers two internal-mass approaches: the InternalMass object, which changes both the time constant and the steady state, and the zone air capacitance multiplier. There is "a lack of guidance on selecting reasonable values for internal mass parameters". — [OSTI 2530625: Hybrid internal mass modelling in EnergyPlus](https://www.osti.gov/servlets/purl/2530625); [LBNL Hybrid Modeling](https://buildings.lbl.gov/sites/default/files/Hybrid%20Modeling.pdf)
- Furniture made up 7.4% of the effective thermal capacitance of a typical Greek house, and can increase the building time constant and thermal delay by up to 15%. — cited within [LBNL/eScholarship](https://escholarship.org/content/qt7c75472m/qt7c75472m.pdf?t=nx6yrp) (search-result summary)
- LBNL's inverse model (Building and Environment 2019) derives the effective internal thermal mass and infiltration by inverting the zone air heat balance with measured zone air temperature. It was validated in FLEXLAB. — [LBNL inverse model paper](https://simulationresearch.lbl.gov/sites/all/files/validation_of_an_inverse_model_of_zone_air_heat_balance.pdf)
- NREL studied the effect of furniture and contents on peak cooling load. — [NREL research hub](https://research-hub.nrel.gov/en/publications/effects-of-furniture-and-contents-on-peak-cooling-load-2/)
- Window operation dominated calibration of a passive Indian building, and measured-data problems (pyranometer) were found through the model. — [Thounaojam et al. 2022](https://www.bath.ac.uk/publications/full-papers-bso-2022/attachments/Calibrated_model_of_an_experimental_building_to_test_passive_thermal_comfort_solutions_for_the_Global_South.pdf)
- Chennai field evidence from Climate Trends (2026, 50 homes): indoor peak heat came around 20:00–21:00, much later than the outdoor peak. Indoor temperature rarely fell below about 31 °C and RH stayed above 75%. — [Down to Earth](https://www.downtoearth.org.in/climate-change/new-study-sheds-light-on-indoor-nighttime-heat-retention-in-indian-homes); [Free Press Journal](https://www.freepressjournal.in/india/indias-urban-poor-face-dangerous-indoor-heat-at-night-chennai-study-warns)

### Inferences
- Likely causes in OASIS, to test one at a time with `check_lag.py`:
  - **Internal mass:** furniture, stored goods, water storage and partitions are common in Indian homes. Increase the InternalMass area or use heavier materials, and try a zone capacitance multiplier of 2–10.
  - **Roof and slab mass coupling:** check whether the top-floor concrete roof slab is modelled with its real thickness. The roof dominates the afternoon peak.
  - **Occupant behaviour:** cooking at 18:00–20:00 (gas stove heat and moisture), evening occupancy, and windows or curtains closed in the afternoon. All of these push the measured peak later.
  - **Sensor placement and radiant effects:** loggers mounted on walls or near the ceiling read closer to surface temperature, which lags air. Compare measured values against modelled operative or surface temperature, not only zone air.
  - **Weather offset:** airport vs local station, and solar timestamp conventions. EPW hour-ending and an ERA5 UTC shift can cause a 1 h offset; a 5:30 IST offset misapplied is a classic bug.
- The Chennai observation of a 20–21 h peak supports treating peak timing as decision-critical for OASIS, because the power-cut hour is 20:00–21:00.

### Gaps
- No retrieved paper quantifies a specific peak-lag correction (for example "internal mass ×N shifted the peak by X h") in hot-humid housing.

## Q4. Field monitoring protocols in Indian / South Asian homes

### Takeaway
The recent evidence is low-cost temperature/RH loggers in tens of homes over months, reporting night-time heat retention. Published monitoring durations run from one month (for calibration) to more than six months (for exposure). Peer-reviewed details on logger models and placement were not retrieved in this session.

### Cited Findings
- Climate Trends study, released May 2026 at the India Heat Summit: 50 low- and middle-income homes in Chennai monitored from Oct 2025 to Apr 2026, described as seven months (one outlet says six).
  - Indoor temperature rarely dropped below about 31 °C, the peak came around 20:00–21:00, and RH stayed above 75%.
  - All high-income homes had AC; low-income homes had fans only.
  - The study recommends indoor monitoring in Heat Action Plans (300+ in India, none require it).
  - SRIHER's involvement is reported by only one aggregator. — [Down to Earth](https://www.downtoearth.org.in/climate-change/new-study-sheds-light-on-indoor-nighttime-heat-retention-in-indian-homes); [Free Press Journal](https://www.freepressjournal.in/india/indias-urban-poor-face-dangerous-indoor-heat-at-night-chennai-study-warns)
  - An aggregator reports an indoor peak of 34.7 °C and sensors costing about ₹500 each. **Unverified.** — [academicjobs.com](https://www.academicjobs.com/in/research-publication-news/chennai-indoor-heat-nights-as-hot-as-days-or-study-19780)
- A South Asia indoor-heat dataset (2016–2018) is on PMC. This appears to be the Tasgaonkar et al. 2022 Dhaka/Delhi logger dataset that OASIS uses. — [PMC9184534](https://pmc.ncbi.nlm.nih.gov/articles/PMC9184534)
- Princeton has a wearable-sensor heat exposure project in Chennai and Delhi. — [Princeton SPIA](https://international.princeton.edu/news/measuring-human-impacts-extreme-heat-guide-cities-climate-action-plans)
- IIHS Bengaluru calibration: a weather station on the building, plus indoor air temperature, RH and interior/exterior surface temperatures via IoT, over one month of hourly data. — [Thounaojam et al. 2022](https://www.bath.ac.uk/publications/full-papers-bso-2022/attachments/Calibrated_model_of_an_experimental_building_to_test_passive_thermal_comfort_solutions_for_the_Global_South.pdf)

### Inferences
- For an OASIS field check (`docs/field_protocol.md`), good practice from these studies:
  - Log at least 2–4 weeks at 5–15 min intervals, including a hot spell.
  - Use a central room logger at about 1.1 m, away from walls and sun, preferably shielded. Add an outdoor shaded logger and, ideally, one surface-temperature probe on the roof underside or slab.
  - Keep an occupant diary: window and door state, fan, cooking, power cuts.
  - Capture metadata: floor level, roof type, orientation.
- Ask Climate Trends for the hourly data (a request email is already drafted in `docs/notes`). Its 20–21 h peak is direct evidence against which to test OASIS's lag.

### Gaps
- CEPT (Ahmedabad) and IIT field protocols, and the logger models used in the 2026 Chennai study: not retrieved.

## Q5. Surrogate/ML validation practice in building performance

### Takeaway
The reviews agree that validation is often poorly documented. Good practice is held-out and out-of-distribution test sets, reporting error on the decision metric, uncertainty intervals and explainability. Conformal prediction is emerging in building applications, but its marginal coverage does not guarantee coverage under distribution shift.

### Cited Findings
- Westermann and Evins 2019, "Surrogate modelling for sustainable building design – A review", Energy and Buildings 198:170–186. It covers surrogates for conceptual design, sensitivity/uncertainty analysis and optimisation, and gives recommendations on model choice. — [CAS catalogue record](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi...........8caaada4be6b0e180872cb5d2bc93896); [UVic thesis/papers](https://dspace.library.uvic.ca/items/4ce2d9ae-b7f8-43ce-958b-c678dcb7741e/full)
- Westermann and Evins 2021 (Energy and AI) benchmark Bayesian deep-learning surrogates against non-Bayesian models, including the quality of the uncertainty estimates. — [UVic dspace](https://dspace.library.uvic.ca/bitstreams/b9002d8f-634e-4822-94a8-f7abd7d7e26a/download)
- Hou and Evins propose a development and evaluation protocol for neural-network building-energy surrogates. Their review of 68 papers finds a lack of documented validation. — [UVic dspace](https://dspace.library.uvic.ca/bitstreams/43795df6-cc1e-4478-ac2d-68677df126de/download)
- Borrotti 2024 (Energies 17:4348) applies split conformal prediction to heating and cooling load surrogates from simulated buildings (random forest), with no distribution-shift test. — [Energies](https://www.mdpi.com/1996-1073/17/17/4348); [Borrotti PDF](https://boa.unimib.it/retrieve/e4bc8b5c-e692-46c6-ba3f-90e8298b9505/Borrotti-2024-Energies-VoR.pdf)
- Von Krannichfeldt, Orehounig and Fink (arXiv 2507.17526) use quantile conformal prediction for indoor-temperature forecasts and find it well calibrated. Plain conformal prediction around deterministic models gives constant-width intervals with limited conditional coverage. A physics-hybrid model behaved more plausibly out of distribution. — [arXiv 2507.17526](https://arxiv.org/html/2507.17526v1)
- Gopakumar et al.: conformal prediction gives marginal coverage for neural PDE surrogates regardless of model, including out-of-training-distribution cases. The guarantee is marginal, not conditional. — [arXiv 2408.09881](https://arxiv.org/pdf/2408.09881v3)
- Mehraban et al. 2025 (Buildings 15(21):3950), "AI-Driven Prediction of Building Energy Performance and Thermal Resilience During Power Outages: A BIM-Simulation Machine Learning Workflow". It combines BIM residential models, automated EnergyPlus and supervised ML to predict indoor conditions during heat plus power outage. The full text was blocked (403), so its accuracy figures and algorithms are unverified. — [MDPI Buildings](https://www.mdpi.com/2075-5309/15/21/3950)
- A 2026 Buildings article (16(6):1245) on ML surrogates for indoor temperature in naturally ventilated Mexican social housing (overheating) is a close analogue to OASIS. Its details are unverified (403). — [MDPI Buildings 16/6/1245](https://www.mdpi.com/2075-5309/16/6/1245)
- A 2025 Energy and Buildings review from Grolinger's group covers ML surrogates for design optimisation. — [Western University PDF](https://eng.uwo.ca/Electrical/faculty/grolinger_k/docs/AI-driven-design-optimization-for-sustainable-buildings.pdf)

### Inferences
- For OASIS's XGBoost surrogate (MAE 2.4 h of 168), a thesis-grade validation could include:
  1. a random held-out test set (already done);
  2. a **grouped / out-of-distribution test**: hold out whole outdoor-air cases, room sizes or orientations, or the extreme corners of the design space;
  3. **decision-level checks**: rank correlation of intervention gains between surrogate and EnergyPlus, and the share of cases where the top-ranked intervention matches;
  4. **split-conformal intervals** (for example 90%) on safe hours, with coverage reported on the held-out and OOD sets;
  5. SHAP or permutation importance compared with the physics (the roof should dominate top-floor flats);
  6. **fresh EnergyPlus runs** on designs the surrogate never saw, such as a DesignBuilder-matched flat and Rhino samples;
  7. an applicability-domain flag in the tool UI when inputs fall outside the training ranges.

### Gaps
- No building-surrogate paper using SHAP or conformal prediction specifically for overheating hours was retrieved and read in full.

## Q6. Landscape of existing overheating / heat-resilience design tools

### Takeaway
Commercial whole-building tools (DesignBuilder, IES VE) do detailed dynamic overheating checks (TM59 in the UK sense). Climate and outdoor-comfort tools (CBE Clima, Infrared City, Forma) do not simulate indoor heat during a heatwave. India's official tool (Eco Niwas Samhita) is an envelope-compliance score (RETV). SEEDS' Sunny Lives is a satellite/ML map of slum heat risk. No retrieved tool combines **recorded heatwave + power cut + humid heat index + Indian affordable housing design interventions**, which is OASIS's niche.

### Cited Findings
- **DesignBuilder:** an EnergyPlus GUI whose "Calculated" natural ventilation uses AirflowNetwork. — [DesignBuilder support](https://support.designbuilder.co.uk/support/solutions/articles/103000181419-is-designbuilder-suitable-for-modelling-natural-ventilation-)
- **IES VE:** natural ventilation via MacroFlo. It predicted lower TM59 overheating than EnergyPlus for the same London flats. — [Petrou et al. 2019](https://discovery.ucl.ac.uk/10075254/1/Davies_Inter-model%20comparison%20of%20indoor%20overheating%20risk%20prediction%20for%20English%20dwellings_AAM2.pdf)
- **CBE Clima Tool** (Betti, Tartarini, Nguyen, Schiavon; Building Simulation 2023, DOI 10.1007/s12273-023-1090-5): free, open-source web app. It analyses any EPW and computes outdoor and indoor comfort indices, sun diagrams and natural-ventilation potential. It is climate analysis, not building simulation. — [CBE](https://cbe.berkeley.edu/research/clima-tool); [eScholarship](https://escholarship.org/uc/item/6f73c7wv)
- **Infrared City:** cloud ML tool for outdoor thermal comfort (UTCI), with plug-ins for Revit, Rhino, SketchUp and Grasshopper. It provides a Thermal Comfort Index and annual heat-stress statistics. Its speed claims are from the vendor. — [FFG project record](https://projekte.ffg.at/projekt/5131187/pdf); [AEC Mag directory](https://aidirectory.aecmag.com/?p=324)
- **Autodesk Forma:** early-stage microclimate analysis of perceived outdoor temperature. — [Autodesk Forma blog](https://blogs.autodesk.com/forma/?p=501)
- **Eco Niwas Samhita (BEE, ENS 2024):** India's residential energy code. It sets RETV limits for the envelope (excluding the roof) across climate zones. BEE offers an ENS Code Compliance Tool and Eco Niwas web tools (Basic, Advanced Performance Analysis, Optimisation). Compliance reports are point-based (for example 191/220 points, minimum 70). — [BEE ENS 2024](https://www.beeindia.gov.in/sites/default/files/BEE_ENS_2024.pdf); [BEE tools page](https://beeindia.gov.in/en/node/38863); [sample compliance report](https://cdnbbsr.s3waas.gov.in/s3f80ff32e08a25270b5f252ce39522f72/uploads/2023/04/2023041365.pdf)
- **SEEDS Sunny Lives** (with Microsoft AI for Good, and Gramener for the pipeline):
  - building-level heat-risk map driven by roof type classified from satellite imagery, plus built-up density, vegetation and distance to water;
  - trained on monitored homes with different roofs;
  - covers about 125,000 people in Delhi slums and Nagpur, with advisories to 50,000 families (2021).
  - It is a risk map, not a design tool. — [Microsoft Source Asia](https://news.microsoft.com/source/asia/features/ai-is-helping-vulnerable-communities-in-india-better-understand-heat-wave-dangers/); [PreventionWeb](https://www.preventionweb.net/news/india-using-ai-and-satellites-map-urban-heat-vulnerability-down-building-level); [YourStory 2021](https://yourstory.com/2021/07/microsoft-seeds-ai-heatwave-risk-india)
- **Research workflows close to OASIS:** Mehraban et al. 2025 (BIM + EnergyPlus + ML for power-outage resilience) and the 2026 Mexican social-housing surrogate. — [MDPI 15/21/3950](https://www.mdpi.com/2075-5309/15/21/3950); [MDPI 16/6/1245](https://www.mdpi.com/2075-5309/16/6/1245)

### Inferences
These come from background knowledge and should be verified before citing.
- **Ladybug/Honeybee** (open-source Grasshopper with EnergyPlus/OpenStudio/Radiance) can compute adaptive and PMV comfort maps and hours of thermal autonomy. It is the closest flexible peer to OASIS but needs scripting expertise and has no Indian heatwave or power-cut presets.
- **ClimateStudio** (Solemma) and **cove.tool** focus on daylight and energy.
- **Andrew Marsh's** web tools are sun and psychrometric explainers.
- **CityBES and URBANopt** (LBNL/NREL) do urban-scale energy and resilience scenarios.
- **eQUEST** and **Sefaira** (Sefaira was discontinued by Trimble) are energy-centric.
- A positioning table for the thesis could have these columns: engine | indoor free-running? | heatwave/recorded weather | power cut | humid-heat metric (HI/WBGT/SET) | Indian housing defaults | speed/surrogate | open source. On that table OASIS is the only entry ticking all columns. This claim rests on not finding a counter-example, not on proof.

### Gaps
- Not retrieved or verified this session: IES VE TM59 module details, ClimateStudio, cove.tool, Sefaira status, Ladybug/Honeybee thermal-autonomy components, Andrew Marsh tools, CEPT tools, "Smart Ghar", eQUEST-India, the IIT "Thermal Comfort Calculator", and LBNL CityBES/URBANopt resilience features. Each needs a targeted search or a vendor page before being cited in the thesis.
