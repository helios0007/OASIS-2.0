# Coupled building-energy / urban-climate methods for the AC -> urban heat -> more AC loop (for a calibrated OASIS neighbourhood module, Chennai)

Scope note: about 20 search/fetch calls. Several primary PDFs (Takane 2019 on nature.com/Reading, Salamanca 2014 on core.ac.uk) were blocked (403, bot wall, redirect). Their numbers below come from abstracts, the ASU press release and conference listings, as marked. Items marked "background knowledge, not verified this session" are leads to check, not citable facts.

## 1. Coupled studies: methods, tools and how the loop is closed

### Takeaway
Every quantified study closes the loop the same way: an urban canopy model (BEP, TEB, UWG, or a Japanese canopy model) gives canyon air temperature and humidity to a building energy model (BEM, TEB-BEM, CM-BEM). The building model returns the AC heat rejected (cooling load + compressor electricity) to the canyon energy balance at every timestep. Nobody found used a separate offline "UWG <-> EnergyPlus until convergence" loop. Tight timestep coupling inside one code is the norm. UWG already contains this loop internally, with simple DOE-reference building models.

### Cited Findings
- **Salamanca et al. 2014 (Phoenix, JGR-Atmospheres, doi 10.1002/2013JD021225):** WRF + Noah LSM coupled to the multilayer BEP canopy scheme with the BEM building energy model. The run covered 10 extreme-heat days (10–19 July 2009) and was evaluated against 10 AZMET stations + 1 NWS station. AC waste heat was largest by day, but its mean near-surface effect was negligible by day. At night it raised mean 2 m air temperature by more than 1 °C at some urban locations and changed boundary-layer stratification, promoting vertical mixing at night. Including AC waste heat improved 2 m temperature agreement with observations. — [ADS abstract](https://ui.adsabs.harvard.edu/abs/2014JGRD..119.5949S); [ASU news](https://news.asu.edu/20140514-ac-nighttime-temps)
- Salamanca coupling, as described: "the atmospheric model supplies outdoor air temperature and humidity; the building model returns AC heat fluxes", dynamically at each step. The press release also says AC can be over 50% of total electricity during extreme heat in Phoenix, and puts savings from a 1 °C night-time UHI reduction at 1,200–1,300 MWh/day for the metro area. — [ASU news](https://news.asu.edu/20140514-ac-nighttime-temps)
- Companion paper, Salamanca et al. 2013 (Environ. Res. Lett. 8 034022): evaluated WRF-BEP+BEM simulated AC electricity in Phoenix against observed utility data. — [ASU repository listing](https://keep.lib.asu.edu/system/files/2022-05/salamanca_2013_environ._res._lett._8_034022_0.pdf) (PDF text could not be extracted). Chow et al. 2014 (Atmos. Environ.) used WRF-BEP+BEM to estimate Phoenix summer anthropogenic heat flux. — [search listing](https://ui.adsabs.harvard.edu/abs/2014JGRD..119.5949S)
- **de Munck et al. 2013 (Paris, Int. J. Climatol. 33:210–227, doi 10.1002/joc.3415):** MESO-NH mesoscale model + TEB (with building energy). Four AC scenarios, including the current systems and a doubling of AC power. Street air warming: about 0.5 °C for current releases, about 1 °C if all current releases were sensible (dry air-cooled condensers, no wet towers), about 2 °C for the doubled future. Warming is larger at night (shallow boundary layer). — [CNRM PDF](https://www.cnrm-game-meteo.fr/IMG/pdf/demunck_2013_ijc.pdf); [Météo-France library](https://bibliotheque.meteo.fr/pub/DOC00018024-how-much-can-air-conditioning-increase-air-tempera.html); numbers from a secondary listing, [synapsesocial](https://synapsesocial.com/papers/W2051060520). Schoetter et al. 2017 summarise it as a UHI intensification of 0.25–1 K despite low AC prevalence ([GMD 10:2801](https://gmd.copernicus.org/articles/10/2801/2017/gmd-10-2801-2017.pdf)). A review puts Paris at 0.5–2 K depending on AC type ([PMC review](https://pmc.ncbi.nlm.nih.gov/articles/PMC7369797)).
- Tremeac et al. 2012 (Applied Energy 95:102–110): TEB + MESO-NH study of AC management and street temperature in Paris in the August 2003 heatwave. — [CNRM PDF](https://www.cnrm-game-meteo.fr/IMG/pdf/tremeac_eatl_2012.pdf); [IDEAS](https://ideas.repec.org/a/eee/appene/v95y2012icp102-110.html)
- **Tokyo office areas (JAMC 2007, doi 10.1175/JAM2441.1):** a canopy model coupled with a building energy model. AC exhaust heat raised weekday air temperature in Tokyo office districts by about 1–2 °C or more. On holidays the effect was negligible because buildings were not operating. The model matched observed air temperature on a weekday when waste heat came from the computed cooling load. — [zendy record](https://zendy.io/title/10.1175/jam2441.1); [AMS confex paper](https://ams.confex.com/ams/pdfpapers/79856.pdf). Author attribution conflict: the search summary listed "Kondo, Kikegawa, Yoshikado, Hirano", while the user and the DOI point to Ohashi et al. 2007. Check the DOI before citing.
- **Takane, Kikegawa, Hara & Grimmond 2019 (Osaka, npj Clim. Atmos. Sci. 2:39, CC-BY):** WRF coupled to a canopy model + building energy model (CM-BEM) at 1 km, with pseudo-global-warming runs (RCP8.5). AC anthropogenic heat rises almost linearly with global warming ΔT_GW and causes extra urban warming. This feedback reaches about 20% of ΔT_GW in residential areas (about 20% at +3 °C). The feedback in the July 2018 Japanese heatwave is 0.11 °C. — [Reading CentAUR record](https://centaur.reading.ac.uk/87076); [EGU2018 abstract](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-12848.pdf); [ADS EGU abstract](https://ui.adsabs.harvard.edu/abs/2018EGUGA..2012848T/abstract). Citing work reports about +0.6 °C extra warming on August early mornings at +3 °C (secondary; [AMS 2020 handout](https://ams.confex.com/ams/2020Annual/webprogram/Handout/Paper370615/ams_takane_2020.01.17.pdf)).
- **UWG (Bueno et al. 2012, J. Building Performance Simulation, doi 10.1080/19401493.2012.718797):** computes canyon air temperature from a rural/airport station. Evaluated against Basel and Toulouse field data. — [core.ac.uk thesis/paper](https://core.ac.uk/download/10129373.pdf); [T&F](https://informahealthcare.com/doi/abs/10.1080/19401493.2012.718797). A later Toulouse evaluation found MBE 0.02 °C and RMSE 1.73 °C, with UWG better in dense areas and weak sensitivity to surface parameters in less urbanised areas. — [Applied Sciences 2024, 14(1):185](https://doi.org/10.3390/app14010185)
- **UWG internals (ladybug-tools/uwg, building.py), the in-model AC -> canyon loop:**
  - Cooling electricity `coolConsump = max(sensCoolDemand + dehumDemand, 0) / cop`, with a fixed nominal COP and no part-load or temperature correction.
  - For an AIR condenser, `sensWaste = max(sensCoolDemand + dehumDemand, 0) + coolConsump`, i.e. **Q_waste = Q_cool·(1 + 1/COP)**, all sensible, `latWaste = 0`.
  - For a WATER condenser, the waste splits by `evapEff` into sensible and latent parts (code comment: "Not sure if this works well").
  - Dehumidification load = `VolCool·ρ·L_v·(w_in − 0.9·0.0078)`.
  - Default cooling setpoint is 297 K (24 °C) day and night. The default indoor humidity is 0.012 kg/kg.
  - [building.py](https://raw.githubusercontent.com/ladybug-tools/uwg/master/uwg/building.py)
- UWG inputs relevant to the loop:
  - `h_mix` is the fraction of building HVAC waste heat released to the street canyon (0–1, default 1). The rest goes out at roof level.
  - `sensanth` is street-level non-building sensible heat (traffic, people, street cooking), default 20 W/m².
  - `bld` is a list of (DOE building type, era, fraction) that must sum to 1, with default 0.4 large office / 0.6 midrise apartment.
  - `ref_bem_vector` / `ref_sch_vector` override the reference buildings with custom BEMDef objects and schedules.
  - [uwg.py](https://github.com/ladybug-tools/uwg/blob/master/uwg/uwg.py)
- **Mao (MIT thesis, UWG calibration, Abu Dhabi 2017):** 30 candidate inputs (meteorology, urban form, vegetation, building systems). Method: global sensitivity analysis, then Monte Carlo filtering, then evolutionary-algorithm calibration. The result matched measured outdoor air temperature for some periods of the year. — [DSpace@MIT 1721.1/120873](https://dspace.mit.edu/handle/1721.1/120873)
- **Singapore:**
  - ETH / Future Cities Lab built an integrated UHI tool modelling how split-type AC condensers reject heat into streets ([ETH research collection](https://www.research-collection.ethz.ch/handle/20.500.11850/125532)).
  - NUS CFD work found condenser emission position and building porosity matter for removing AC heat from the canyon ([NUS UCDL](https://cde.nus.edu.sg/arch-ucdl/researches/street-canyon-temperature-due-to-ac-building-scale/)).
  - A PLEA 2009 paper cites building geometry and condenser placement as drivers of outdoor temperature ([PLEA 2009](https://web.faaad.ulaval.ca/plea2009/Papers/1.CHALLENGE/1.2%20City/ORAL/1-2-06-PLEA2009Quebec.pdf)).
  - ETH work estimates building energy use as anthropogenic heat in Singapore ([ETH](https://www.research-collection.ethz.ch/entities/publication/4a5c91ea-e8f4-419d-b3b8-5a4f3a6ed2f2)).

### Inferences
- For OASIS, the cheapest defensible design copies UWG's own form:
  1. Compute AC heat rejection per flat from EnergyPlus as Q_rej = Q_cool_sens + Q_cool_lat + P_elec = Q_cool·(1 + 1/COP).
  2. Scale it to W/m² of neighbourhood plan area (see section 3).
  3. Put it into UWG, either through the building-stock waste heat (custom BEMDef with an AC fraction) or by adding it to `sensanth` with an hourly `schtraffic`-style schedule.
  4. Re-run EnergyPlus with the new UWG .epw.
  5. Iterate the offline loop 2–3 times; it should converge fast, since the published effects are below 1–2 °C and the demand response is sub-linear.
- Split ACs on a façade put condenser heat at the window, mostly into the canyon. So h_mix near 1 is right for Chennai flats (Singapore CFD notes the placement sensitivity).
- Takane's "20% of ΔT" and de Munck's 0.5 °C at low Paris AC prevalence bracket what a low-AC Chennai neighbourhood can expect: probably tenths of a degree today, growing with adoption. The feedback is worth modelling as an adoption scenario, not as a present-day correction. That is an inference, not a measured result.
- Background knowledge, not verified this session: Bueno et al. 2014 (Building and Environment), "Computationally efficient prediction of canopy level urban air temperature at the neighbourhood scale", is the UWG v2 paper with the rural/urban boundary-layer split. Nakano et al. 2015 (MIT, UWG v4 with the Rhino/Grasshopper workflow) is also a lead. Check both before citing.

### Gaps
- Could not get Salamanca 2014's table of AC electricity increase due to its own waste heat (the paper is understood to report a few percent of extra demand). The PDF was blocked, so the number is not reported here.
- Takane's full text (W/m² of AC heat and the electricity increase per °C) was not reachable. Only the ratio (about 20% of ΔT_GW) and 0.11 °C were confirmed.
- Found no published "°C per W/m²" coefficient in the fetched sources. Hong / CityBES / URBANopt coupled UWG-EnergyPlus calibration papers were not reached in this session.
- Found no coupled AC-feedback study for an Indian city (Delhi, Ahmedabad, Kolkata, Chennai).

## 2. Magnitude of the feedback and iteration schemes

### Takeaway
Published street-air warming from AC waste heat is 0.1–2 °C. It is largest at night and in dense, high-AC districts, and scales roughly linearly with heat released. The closed-loop amplification, i.e. the extra warming due to the feedback itself, is reported at about 20% of the driving temperature rise (Osaka).

### Cited Findings
- Phoenix (dry, high AC): more than 1 °C at night at some locations, daytime mean negligible. — [ADS](https://ui.adsabs.harvard.edu/abs/2014JGRD..119.5949S)
- Paris (low AC): 0.5 °C now, 1 °C if all heat were sensible (all dry condensers), 2 °C with AC power doubled. Larger at night. — [synapsesocial listing](https://synapsesocial.com/papers/W2051060520); [CNRM PDF](https://www.cnrm-game-meteo.fr/IMG/pdf/demunck_2013_ijc.pdf)
- Tokyo offices: 1–2 °C or more on weekdays, negligible on holidays. — [zendy](https://zendy.io/title/10.1175/jam2441.1)
- Osaka: feedback about 20% of ΔT_GW in residential areas. AC heat rises almost linearly with ΔT_GW. Feedback of 0.11 °C in the July 2018 heatwave. — [CentAUR](https://centaur.reading.ac.uk/87076); [EGU2018](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-12848.pdf)
- Mechanism (the ASU summary of Salamanca): hot nights raise AC demand, which adds waste heat, which raises demand further. — [ASU news](https://news.asu.edu/20140514-ac-nighttime-temps)

### Inferences
- Iteration scheme for OASIS (offline fixed point):
  1. T_urban(0) = UWG with no AC waste heat (today's "Site" air).
  2. Run EnergyPlus for each archetype and AC state to get hourly Q_rej.
  3. Aggregate to q_AC(t) in W/m² of site.
  4. Run UWG with q_AC added to get T_urban(1).
  5. Repeat until max |ΔT| < 0.05 °C, typically 2–3 passes.

  A relaxation factor of about 0.5 avoids oscillation. The gain per pass is about 0.2 (Takane), so the series converges geometrically: total ≈ first-pass ΔT / (1 − 0.2).
- Because effects concentrate at night, a nightly 20:00–21:00 power cut temporarily removes the AC heat at exactly the hour when it would matter most. A design point: a cut lowers street air slightly while removing indoor cooling.

### Gaps
- No source fetched gives demand elasticity per °C of street air from these coupled models, e.g. "% extra cooling electricity per °C". Use utility regressions (section 5) or derive it from EnergyPlus directly.

## 3. Scaling one flat to a neighbourhood and calibrating against measured load

### Takeaway
The standard path is: archetypes (UWG `bld` fractions or UBEM templates) × adoption share × stochastic or diversity-adjusted usage schedules. Calibrate against measured feeder or whole-building energy using ASHRAE Guideline 14: hourly CV(RMSE) ≤ 30% and NMBE ≤ ±10%; monthly 15% / ±5%. Indian residential evidence shows AC use concentrated at night (about 22:00–06:00), averaging 5–6 h/day.

### Cited Findings
- ASHRAE Guideline 14 / FEMP: hourly CV(RMSE) 30% and NMBE ±10%; monthly 15% and ±5%; IPMVP uses 20% CV(RMSE) with no NMBE limit. These targets apply to whole-building energy. Applying them to 15-minute data is stricter. — [NREL fy19osti/70865](https://www.nrel.gov:443/docs/fy19osti/70865.pdf); [ORNL G14 2016](https://web.eecs.utk.edu/~jnew1/publications/2016_ASHRAE_G14.pdf); [LBNL M&V 2.0](https://buildings.lbl.gov/sites/default/files/LBNL%20Guidance%20on%20M%26V%202.0%20savings%20claims%202019-06-30.pdf)
- Indian EnergyPlus calibration example: an IIHS Bengaluru experimental building (432 m², DesignBuilder/EnergyPlus) was calibrated on one month of hourly data, with MBE 9% and RMSE 14% against G14. — [BSO 2022 paper](https://www.bath.ac.uk/publications/full-papers-bso-2022/attachments/Calibrated_model_of_an_experimental_building_to_test_passive_thermal_comfort_solutions_for_the_Global_South.pdf)
- Ahmedabad UBEM (Mathur, Fennell, Rawal, Korolija 2021): 0.3 km² city-scale model. The authors conclude occupancy needs a higher level of detail. — [core.ac.uk](https://core.ac.uk/download/437264986.pdf)
- Smart-meter occupancy calibration for UBEM by clustering measured data (El Kontar & Rakha 2018, Austin, TX). — [par.nsf.gov](https://par.nsf.gov/servlets/purl/10097237)
- Indian AC usage evidence:
  - 25 urban homes in a wet-and-dry Indian climate were monitored for 9 months in 2019. Peak AC use was in sleep hours (about 22:00–06:00), with an average 6.2 h run and 26.9 °C indoor while the AC was on. — [Energy Informatics 2022](https://link.springer.com/10.1186/s42162-022-00228-1)
  - Average AC use of 5.4 h/day, much less than the India Cooling Action Plan assumes. — [Cool Coalition 2021](https://coolcoalition.org/?p=3476)
  - About 70% of respondents set ACs at ≤23 °C, with 6–12 h/day use in summer (AEEE survey, seen via a Scribd copy, so check the original). — [Scribd copy](https://www.scribd.com/document/719955084/Behaviour-Change-Report)
  - Variation in electricity use in Indian dwellings with vs without AC. — [Oxford Brookes RADAR](https://radar.brookes.ac.uk/radar/file/b4988545-d335-44d7-9129-4216da43a844/1/Examining%20the%20magnitude%20and%20causes%20of%20variation%20in%20electricity%20use%20in%20a%20sample%20of%20Indian%20dwellings%20with%20and%20without%20air%20conditioning.pdf)
- Stochastic AC behaviour: Ren et al. 2017 built a stochastic AC-usage model from three families (not India). A review noted it was too complex to predict on/off timing well. — [PMC review](https://pmc.ncbi.nlm.nih.gov/articles/PMC7797516)
- The CLASP/BEE national household survey (2024 fieldwork) covers appliance ownership and behaviour. AC hours and setpoints were not visible in the excerpt. — [BEE PDF](https://beeindia.gov.in/WriteReadData/L45218/2878513814676762.pdf)

### Inferences
- Suggested OASIS neighbourhood scaling:
  - **Load per building:** N_flats × [s_AC · P_AC(t | T_site, schedule) + fans + base]. Here s_AC is the AC adoption share, a scenario input (e.g. 0.1 / 0.3 / 0.6).
  - **AC state:** a Bernoulli draw per flat per night for "AC on", with on-time drawn around 22:00 ± 1 h and off-time around 06:00 (Energy Informatics 2022). Setpoint drawn around 24–26 °C, or ≤23 °C for about 70% of users if AEEE holds.
  - **Diversity:** Monte Carlo over about 100 draws gives a diversity factor directly, with no fixed coincidence factor needed.
  - **Calibration:** calibrate against a TANGEDCO/TNPDCL feeder or distribution-transformer hourly series if one can be obtained, using G14 hourly CV(RMSE) ≤ 30% and NMBE ≤ 10%. Without it, calibrate shape against city-level demand (section 5) and single-home AC logs.

### Gaps
- No CEPT or IIT stochastic Indian AC-use model was found. Yan / IEA-EBC Annex 66 occupant models were not fetched.
- No feeder-level calibrated residential UBEM in India was found. CityBES and URBANopt calibration case numbers were not retrieved.

## 4. Inverter / battery backup and outage modelling (India)

### Takeaway
No peer-reviewed building-simulation study of household inverter batteries during outages in India was found. Only vendor rules of thumb are available, which OASIS can apply as a simple energy-balance submodel: fans on battery during the cut.

### Cited Findings
- Fan draw: about 50–75 W for a conventional ceiling fan, 25–35 W for a BLDC fan. Start-up surge is quoted at 2× or 3–5× (sources disagree). — [Desi Utility calculator](https://desiutility.com/inverter-battery-backup-calculator); [Bajaj Finserv](https://www.bajajfinserv.in/inverters-for-small-home)
- Backup formula: t = (Ah × V × η_inverter) / P_load. Some guides add a 0.8 depth-of-discharge/derating factor. Example: a 12 V, 650 W, 4 h backup needs about 135 Ah. A 150 Ah tubular battery with a 750–1,100 VA inverter gives about 4–5 h at 350 W. — [Bajaj Finserv backup time](https://www.bajajfinserv.in/how-to-calculate-inverter-battery-backup-time); [Luminous guide](https://www.luminousindia.com/blogs/how-choose-best-inverter-home-complete-buying-guide); [Desi Utility](https://desiutility.com/home-ups-sizing-calculator)
- Load-shedding context: up to 14 h/day reported on rural eastern UP feeders in May–June 2025 (self-reported, from a guide). — [studiomatrx guide](https://www.studiomatrx.org/guides/home-battery-backup-power-india)

### Inferences
- In EnergyPlus, model "fans on battery" as a schedule override. The fan stays on during the cut while the battery state of charge, SOC(t) = SOC0 − Σ P_fan·Δt/(V·Ah·η·DoD), stays above zero. One 12 V 150 Ah battery at 0.8 DoD and η 0.85 holds about 1.2 kWh, which runs two 70 W fans for over 8 h. A 1 h nightly cut is therefore trivially covered, and the battery also blocks the AC loop because ACs cannot run on a typical home inverter.

### Gaps
- No peer-reviewed Indian study coupling outage, inverter and indoor heat simulation was found.

## 5. Grid demand vs outdoor temperature (utility-style regressions)

### Takeaway
Indian city demand is well explained by simple temperature or heat-index regressions: Delhi peak rose by more than 100 MW/°C of Tmax in hot months (2014–16), and night minimum temperature explains more variance than the maximum. Chennai set successive records during the April–May 2024 heatwave, the OASIS reference week, which gives a usable validation series.

### Cited Findings
- Delhi:
  - Peak demand rose by more than 100 MW per extra °C of Tmax in hot months (2014–16). The winter slope was less than half. — [IEEFA](https://ieefa.org/resources/heat-moment-indias-shifting-patterns-power-use)
  - For 2022–May 2023, Tmin explained 88% of daily energy variation versus 60% for Tmax, and 67% vs 60% for peak demand. On the hottest, most humid days, year-on-year peak growth was 711 MW, 3.8× that of moderate days. — [IEEFA](https://ieefa.org/media/4621/download)
  - Heat index explains about 67% of daily peak demand (CSE, 2021–25, CPCB station weather). — [CSE](https://www.cseindia.org/sharp-rise-in-summer-heat-and-humidity-in-delhi-jacks-up-cooling-demand-and-electricity-consumption-cse-12857)
  - Aggregate demand rises by 30% or more above 30 °C (Harish, Singh, Tongia, Energy Policy 140, 2020, household micro-data). — [IDEAS](https://ideas.repec.org/a/eee/enepol/v140y2020ics0301421520301981.html)
- Tamil Nadu / Chennai 2024:
  - TN all-time peak 20,701 MW on 30 Apr 2024, after 20,583 MW on 26 Apr. First crossed 20,000 MW on 8 Apr. Chennai peak 4,383 MW on 30 Apr 2024. Officials attributed the rise to AC use. — [DT Next 2 May 2024](https://www.pressreader.com/india/dt-next/20240502/281608130508463); [DT Next 28 Apr 2024](https://www.pressreader.com/india/dt-next/20240428/281745569454570)
  - Chennai later reached 4,590 MW (6 May), then 4,648 MW and 4,769 MW, with more than 100 MU/day in late May. The year is inferred to be 2024; confirm. — [DT Next](https://www.dtnext.in/amp/story/news/chennai/reeling-under-heatwave-chennai-records-highest-ever-power-consumption-787768); [DT Next](https://www.dtnext.in/amp/story/news/chennai/chennais-power-demand-touches-all-time-high-of-4648-mw-787939); [DT Next](https://www.dtnext.in/amp/story/news/chennai/chennais-energy-consumption-hits-century-mark-on-may-31-788061)
  - TN record of 21,724 MW on 14 July 2026, linked to warm nights and a weak monsoon. — [DT Next](https://www.dtnext.in/amp/story/news/tamilnadu/heat-pushes-power-demand-in-tamil-nadu-to-record-july-high)
- Method reference: global urban cooling/heating electricity trends. — [Columbia QSEL PDF](https://qsel.columbia.edu/assets/uploads/blog/2019/publications/global-trends-in-urban-electricity-demands-for-cooling-and-heating.pdf)

### Inferences
- Fit an OASIS-side check as a piecewise-linear model, D = a + b·max(0, T − T_base) (or the heat index, or Tmin), on daily Chennai peak or MU against Meenambakkam/Nungambakkam weather. Use it to sanity-check the bottom-up per-°C slope from EnergyPlus × adoption. The bottom-up module should reproduce the night-time (Tmin) sensitivity that the Delhi data show.

### Gaps
- No published Chennai/TANGEDCO MW-per-°C coefficient was found. A daily demand series (SLDC/Grid-India reports) would need to be compiled.
