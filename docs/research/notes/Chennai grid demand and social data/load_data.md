# Measured residential electricity load data for Chennai / Tamil Nadu (calibration targets for a neighbourhood grid-demand model)

Scope note: research done 2026-11-22 with ~18 web searches/fetches. Several primary portals (tn.gov.in policy note PDF, IEEFA) refused automated fetch, so some figures come via news reports that cite SLDC data. "MEASURED" = metered/SCADA/SLDC data; "MODELLED" = forecast or scenario; "REPORTED" = news citing utility.

## 1. Hourly / 15-min state and city load curves (TN SLDC, Grid-India, CEA)

### Takeaway
Measured state-level peaks and daily energy for Tamil Nadu and Chennai in the 2024 heatwave are well documented (TN record 20,830 MW on 2 May 2024; Chennai 4,590 MW on 6 May 2024, then 4,769 MW on 31 May 2024). Hourly state demand exists in Grid-India/SRLDC daily PSP reports (PDF, per day) but no clean downloadable hourly CSV for TN or Chennai was found. A downloadable hourly dataset exists only at all-India level.

### Cited Findings
- MEASURED (official): TN all-time maximum demand 20,830 MW on 2 May 2024; maximum daily consumption 454.32 MU on 30 Apr 2024 — [TN Energy Dept Policy Note 2024-25](https://cms.tn.gov.in/cms_migrated/document/docfiles/energy_e_pn_2024_25.pdf) (as summarised by search; direct fetch refused). Some news gives 20,840 MW for the same day — conflict noted ([search summary, DT Next coverage](https://www.dtnext.in/news/chennai/peak-power-demand-in-chennai-hits-record-4809-mw-amid-outages)).
- REPORTED (DT Next citing TNPDCL/SLDC), Chennai city: 4,590 MW all-time high on Mon 6 May 2024, 97.77 MU daily consumption; previous record 4,470 MW and 97.43 MU on 3 May 2024; 2023 Chennai max 4,300 MW and 92.7 MU. TN same day (6 May 2024): 20,142 MW and 441.192 MU — [DT Next, 8 May 2024](https://www.dtnext.in/amp/story/news/chennai/city-power-demands-peaks-at-4590-mw-783610)
- Earlier 2024 step: Chennai all-time high 4,368 MW on 25 Apr 2024 — [DT Next (title)](https://www.dtnext.in/amp/story/news/tamilnadu/chennai-power-demand-touches-all-time-high-of-4368-mw-on-april-25-781658)
- REPORTED: Chennai 4,769 MW / 101.755 MU on 31 May 2024 (stood as record until 2026) — [DT Next 2026](https://www.dtnext.in/news/chennai/peak-power-demand-in-chennai-hits-record-4809-mw-amid-outages); policy-note date 31.05.2024 per search summary.
- REPORTED: Chennai new record 4,809 MW at 22:00 on Wed 20 May 2026 (note: NIGHT peak at 10 pm, residential-AC driven), with outages in several localities — [DT Next, 21 May 2026](https://www.dtnext.in/news/chennai/peak-power-demand-in-chennai-hits-record-4809-mw-amid-outages)
- REPORTED: TN state new records April 2026: 21,211 MW (28 Apr), 21,307 MW and 471.456 MU (29 Apr), 21,326 MW (30 Apr) — [The Statesman / DT Next search summary](https://www.thestatesman.com/india/heatwave-pushes-tn-power-demand-to-record-20974-mw-consumption-peaks-at-460-million-units-1503583138.html); 20,974 MW / 460 MU on 16 Apr 2026 — [DT Next](https://www.dtnext.in/amp/story/news/tamilnadu/tns-power-demand-peaks-at-20974-mw-on-april-16)
- Ratio useful for downscaling: Chennai ≈ 22.8% of TN peak on 6 May 2024 (4,590/20,142) and ≈ 22.2% of daily energy (97.77/441.19 MU) — computed from [DT Next](https://www.dtnext.in/amp/story/news/chennai/city-power-demands-peaks-at-4590-mw-783610)
- MEASURED (SLDC, via Auroville Consulting ToU study): TN gross load annual peaks/valleys — 2020: 15,565 MW (16 Mar 19:00) / 6,518 MW (15 Nov 05:00); 2021: 16,845 MW (10 Apr 12:00) / 5,459 MW (15 Jan 03:00); 2022: 17,516 MW (29 Apr 15:00) / 6,394 MW (10 Dec 04:00). MODELLED 2024: 20,340 MW peak (27 Apr 13:00), valley 7,719 MW; avg daily energy 370.5 MU. Shape: no-ToU gross load has morning and evening humps at 08:00 and 20:00; summer upper-range peaks (20–23 GW) at 11:00–15:00 (agriculture + commercial + solar-hour pumping); net load (minus RE) peaks 19:00–21:00; valleys 03:00–05:00. Existing TN ToU peak windows 06–10 h and 18–22 h; off-peak 22–05 h — [Auroville Consulting, Modelling ToU tariffs for Tamil Nadu](https://www.slideshare.net/AurovilleConsulting/modelling-timeofuse-electricity-tariffs-for-tamil-nadu)
- Daily state PSP reports (state-wise demand met, energy met, hourly all-India demand) archived as PDFs by date, path pattern `report.grid-india.in/ReportData/Daily Report/PSP Report/<FY>/<Month Year>/DD.MM.YY_NLDC_PSP.pdf` — [Grid-India example 11.06.22](https://report.grid-india.in/ReportData/Daily%20Report/PSP%20Report/2022-2023/June%202022/11.06.22_NLDC_PSP.pdf)
- CEA monthly Power Supply Position (peak) PDFs give state-wise peak demand vs peak met (incl. TN) per month — [CEA PSP Dec 2023](https://cea.nic.in/wp-content/uploads/power_supply/2023/12/PSPPeakDec2023.pdf), [CEA Jan 2025](https://cea.nic.in/wp-content/uploads/power_supply/2025/01/peak_PSP_January25_Provisional.pdf)
- Downloadable hourly dataset (CC BY 4.0): Grid-India PMU all-India demand + solar + wind, 1-hour, Sep 2021–Jun 2025 (v2, DOI 10.17632/y58jknpgs8.2); national only, no TN/state column — [Mendeley Data](https://data.mendeley.com/datasets/y58jknpgs8/2)
- Older: UCI "Tamilnadu Electricity Board Hourly Readings" dataset (dated, not documented as SLDC hourly demand) — [UCI](https://archive.ics.uci.edu/dataset/290/tamilnadu+electricity+board+hourly+readings)
- SRLDC flagged severe low voltages in TN amid record demand (2024) — [inkl / The Hindu](https://inkl.com/news/srldc-flags-the-issue-of-severe-low-voltages-in-tamil-nadu-amid-soaring-power-demand)

### Inferences
- Calibration targets for 1–7 May 2024 heatwave: TN peak ~20.1–20.8 GW, daily ~441–454 MU; Chennai peak ~4.47–4.59 GW, daily ~97.4–97.8 MU. Chennai load factor on 6 May 2024 ≈ 97.77 MU / (24 h × 4.59 GW) ≈ 0.89 — very flat, implying strong night-time (AC) load; consistent with the 2026 record being at 22:00.
- For a residential neighbourhood, the TN state shape (midday peak from agriculture/solar pumping) is NOT a good proxy; the Chennai city curve (evening/night peak) is closer. Hourly TN demand for each day can be scraped from SRLDC/Grid-India daily PDFs; Chennai hourly is not public.

### Gaps
- No public hourly CSV for TN state or Chennai region found; tnsldc.in direct access not tested (fetch blocked on tn.gov.in). Exact time-of-day of the 2 May 2024 TN peak and the 6 May 2024 Chennai peak not found.
- Chennai hourly load curve (shape) for May 2024: not found in public sources.

## 2. Residential share of load, daily load shape, per-connection consumption by slab

### Takeaway
Domestic is ~30% of TN sales (30,602 MU of ~103,600 MU in 2022-23). TN gives 100 free units per bimonth to all domestic consumers. Slab-wise consumer counts for Chennai were not retrievable in this pass; they sit in TNERC tariff orders/ARR petitions. Indian household surveys give 90 kWh/month national average and 60 kWh/month for a basic urban household.

### Cited Findings
- MEASURED: TN domestic sales 30,602 MU = 29.55% of total sales in 2022-23 (agriculture 14,174 MU, 13.69%; commercial 11,479 MU, 11.09%) — [TN Statistical Handbook, Electricity chapter](https://des.tn.gov.in/sites/default/files/2025-07/10.%20ELECTRICITY.pdf)
- 2023-24 total sales 93,380 MU for Rs 71,614 crore revenue (ARR) — [DT Next](https://www.dtnext.in/news/tamilnadu/96-jump-in-power-revenue-after-back-to-back-tariff-hikes-826555) (note: inconsistent with 2022-23 total implied by handbook; check scope, e.g. HT/LT or licensee-only).
- Average domestic energy charge rose from Rs 3.43/kWh (2021-22) to Rs 5.18/kWh (2023-24); domestic subsidy FY 2024-25 Rs 7,452.91 crore — [DT Next](https://www.dtnext.in/news/tamilnadu/96-jump-in-power-revenue-after-back-to-back-tariff-hikes-826555), [DT Next subsidy](https://www.dtnext.in/amp/story/news/tamilnadu/tamil-nadu-govts-electricity-subsidy-burden-goes-up-by-rs-51925-crore-post-tariff-hike-799833)
- Tariff structure: first 100 units per bimonthly cycle free for all domestic consumers; 2024 order raised slab rates by Rs 0.20–0.50/unit, effective 1 Jul 2024 — [TNERC T.O. No. 6 of 2024](https://www.tnerc.tn.gov.in/Orders/files/TO-Order%20No%206150720240650.pdf), [TNERC T.O. 2025](https://tnerc.tn.gov.in/Orders/files/TO-Order%20No%20270320251635.pdf), [TNERC tariff orders index](https://www.tnerc.tn.gov.in/website/TariffOrders.aspx)
- TNERC subsidy orders contain slab-wise tables (0–100 bimonthly etc.) with MU and subsidy by slab — [Subsidy Order 2019-20 (Scribd)](https://www.scribd.com/document/475668240/SubsidyOrder-2019-20-pdf)
- Survey (India): national average household use ~90 kWh/month; UP/Maharashtra surveys 100–200 kWh/month; Pune basic household ~60 kWh/month vs ~348 kWh/month with AC/water heater — [Prayas, Residential electricity consumption in India](https://energy.prayaspune.org/images/pdf/residential_electricity_consumption_in_india.pdf), [Prayas 2-states report](https://energy.prayaspune.org/images/pdf/energy-consumption-patterns-2-states-report.pdf), [Prayas 3-cities report (income categories)](https://energy.prayaspune.org/images/pdf/energy-consumption-patterns-3-cities-report.pdf)
- Most Indian households consume < 50 kWh/month — [CPR–Prayas, Plugging In (2017)](https://cprindia.org/wp-content/uploads/2022/01/Plugging-In-Residential-Electricity-in-India_CPR-Prayas-2017.pdf)
- CLASP/BEE 2024 survey of 4,321 households in 20 states: cooling devices ~40% of household electricity — [Down To Earth](https://www.downtoearth.org.in/energy/cooling-appliances-now-drive-indias-household-electricity-use)
- AC ownership: 4.9% of Indian households (2020-21) → ~8% (2024); IEA: 24% owned air cooler or AC in 2021 — [Down To Earth](https://www.downtoearth.org.in/energy/cooling-appliances-now-drive-indias-household-electricity-use), [IEA Energy Efficiency 2023](https://www.iea.org/reports/energy-efficiency-2023/can-efficient-cooling-help-manage-fast-rising-electricity-demand-in-india-and-achieve-thermal-comfort-for-all)
- Measured AC vs non-AC Indian dwellings variation study — [Oxford Brookes RADAR](https://radar.brookes.ac.uk/radar/file/b4988545-d335-44d7-9129-4216da43a844/1/Examining%20the%20magnitude%20and%20causes%20of%20variation%20in%20electricity%20use%20in%20a%20sample%20of%20Indian%20dwellings%20with%20and%20without%20air%20conditioning.pdf)

### Inferences
- For TNUHDB tenements (fans, lights, TV, fridge; low AC ownership), a plausible per-flat target is ~50–100 kWh/month (≈100–200 units per bimonthly bill, i.e. largely in/near the free-100 slab), rising in summer. This is an inference from national/Pune surveys, not Chennai measurement.

### Gaps
- Chennai-specific slab-wise domestic consumer counts and kWh (needs TNERC ARR/tariff petition tables; not extracted).
- No measured residential-only daily load shape for TN/Chennai found.
- Measured bills of Kannagi Nagar / Perumbakkam households: not found.

## 3. Measured temperature/heat-index vs electricity demand (TN / Indian cities)

### Takeaway
Few published MW-per-°C numbers for TN. Best TN-specific result: cooling electricity sensitivity ~2.3% (per °C) and TN peak demand responds more to minimum (night) temperature than maximum. Delhi: >100 MW per °C of Tmax (Grid-India). All-India: demand +11% or more on >30 °C days vs 21–24 °C.

### Cited Findings
- Jain, Sarangi & Das (2023), Climate Change Economics 14(3): six states incl. TN; TN cooling-electricity temperature sensitivity ~2.3% (Punjab 8.2%, UP 1.2%); TN peak demand more sensitive to minimum temperature than maximum — [IDEAS/RePEc](https://ideas.repec.org/a/wsi/ccexxx/v14y2023i03ns2010007823500136.html), [EBSCO](https://www.ebsco.com/articles/earth-and-atmospheric-sciences/b23ac4fe-bfa3-5380-b84b-97abc5bd83f7/climate-sensitivity-of-electricity-consumption-and-peak-demand-in-india-case-of-heterogeneous-climate-zones) (units of the 2.3% — per °C — per search summary; verify in paper).
- India-wide: electricity demand rises ≥11% on days above 30 °C relative to 21–24 °C, with large state heterogeneity — [Energy Policy 140 (2020), IDEAS](https://ideas.repec.org/a/eee/enepol/v140y2020ics0301421520301981.html) (also arXiv [1908.08570](https://arxiv.org/pdf/1908.08570.pdf))
- Delhi: peak demand +>100 MW per °C of Tmax in hot months (Grid-India Electricity Demand Pattern Analysis 2016, cited by IEEFA) — [IEEFA](https://ieefa.org/resources/heat-moment-indias-shifting-patterns-power-use) (page blocked; from search summary)
- IEA: on a hot June day, hourly India demand rose ~28% 2019→2023, mainly from AC ownership; cooling demand peaks late evening/night — [IEA](https://www.iea.org/reports/energy-efficiency-2023/can-efficient-cooling-help-manage-fast-rising-electricity-demand-in-india-and-achieve-thermal-comfort-for-all); chart of daily load vs temperature — [IEA chart](https://www.iea.org/data-and-statistics/charts/daily-electricity-load-versus-temperature-in-india-may-to-september-2019-and-2023)
- TN anecdote (REPORTED): July 2025 temperature drop to ~31 °C coincided with TN peak falling 18,853 → 17,001 MW (−1,852 MW), attributed to less AC and pump use — [Lokmat/IANS](https://www.lokmattimes.com/national/power-demand-drops-in-tn-amid-cool-overcast-weather/amp)
- Delhi hourly load + weather dataset, 1 Jan 2018–25 Mar 2025 (city aggregate, usable to fit a hot-humid-ish analog) — [IEEE DataPort](https://ieee-dataport.org/documents/multi-year-hourly-electricity-demand-and-weather-dataset-probabilistic-load-forecasting)
- TN forecasting papers with weather inputs (monthly peaks Apr 2006–Mar 2023, temperature/humidity/rain/wind) — [Springer EDS 2024](https://link.springer.com/10.1007/s10668-024-04826-9), [IJEECS](https://ijeecs.iaescore.com/index.php/IJEECS/article/download/39547/19127); none report a clean MW/°C slope in excerpts.
- India-wide temperature–demand analysis (Hunt 2025) — [Environ. Res.: Energy 2 025003](https://centaur.reading.ac.uk/122151/11/Hunt_2025_Environ._Res.__Energy_2_025003.pdf) (not read in full).

### Inferences
- With TN peak ~20 GW, a 2.3%/°C sensitivity ≈ ~450 MW/°C statewide; scaled to Chennai (~4.5 GW) ≈ ~100 MW/°C. Derived, not measured. Night-time minimum temperature (Tmin) is the better driver for TN peak — aligns with OASIS night-time focus.
- One can derive a Chennai slope directly: regress reported daily Chennai peaks (Apr–May 2024: 4,368 → 4,470 → 4,590 → 4,769 MW) on Meenambakkam Tmin/HI already in the project.

### Gaps
- No peer-reviewed Chennai MW/°C or heat-index–demand slope found. Grid-India demand pattern analysis TN chapter not retrieved.

## 4. Feeder/substation data, smart meters, household hourly datasets

### Takeaway
No public Chennai feeder/substation hourly load data found. Indian household smart-meter data is scarce: closest public options are BEE's NEEM portal (13 cities), I-BLEND (Delhi campus, 1-min), and an 11-home Hyderabad summer AC dataset. Prayas ESMI records voltage only, so it cannot directly yield load.

### Cited Findings
- NEEM (BEE National Energy End-use Monitoring) public smart-meter data across 13 Indian cities; used in an Energy Policy 2022 lockdown/NILM study — [PMC9022708](https://pmc.ncbi.nlm.nih.gov/articles/PMC9022708/), [Caltech](https://resolver.caltech.edu/CaltechAUTHORS:20220317-376372000)
- I-BLEND: 52-month, 1-minute data from 7 buildings (commercial + residential) at IIIT-Delhi — [Scientific Data 2019](https://www.nature.com/articles/sdata201915)
- Hyderabad: 11 homes, 19 summer days (May 2019), AC-event focused — [Energy Informatics 2022](https://link.springer.com/article/10.1186/s42162-022-00225-4)
- Grid-India daily VDI/reliability indices (regional, not feeder) — [POSOCO](https://posoco.in/en/reports/system-reliability-indices/daily-vdittcatc/daily-vdittcatc-2017-18)
- CEA status of metering/smart-meter report (RDSS), 31 Mar 2025 — [CEA DPT report](https://cea.nic.in/wp-content/uploads/2025/05/DPT-Report-on-status-of-Metering-as-on-31st-March-2025.pdf)

### Inferences
- Prayas ESMI (voltage, 1-min) can be used only as a proxy: voltage dips at a monitored location track local feeder loading, so sag depth vs time-of-day can validate the SHAPE/timing of a neighbourhood peak, not its kW magnitude (inference; ESMI publishes no current/power).
- NEEM portal is the best route to measured hourly household profiles in a southern Indian city (check whether Chennai is among the 13 cities).

### Gaps
- Whether NEEM includes Chennai, its resolution and access terms: not confirmed.
- TANGEDCO smart-meter pilot (T. Nagar) data: no public dataset found.

## 5. Outages vs peak demand in TN (SAIDI/SAIFI, May 2024)

### Takeaway
Utility statements and press coverage tie heatwave-night outages in Chennai to distribution overload (transformer faults, cable burn-outs from AC load) rather than generation shortfall. No published TNPDCL/Chennai SAIDI/SAIFI figures were found.

### Cited Findings
- May–June 2024: night-time cuts in Chennai; officials blamed transformer faults and damaged cables, with AC load adding stress; 60 special task forces deployed in Chennai; TANGEDCO identified ~20 "black spots" (Arumbakkam to Perambur) — [ThePrint](https://theprint.in/india/from-arumbakkam-to-perambur-chennai-sweats-due-to-power-cuts-tangedco-identifies-20-black-spots/2957487/), [Citizen Matters](https://citizenmatters.in/power-cuts-chennai-people-protest-tneb-tangedco-health-gcc)
- Official quoted: "when the power cable cannot handle the overload, they get burnt or cause power cuts"; Thiruvottiyur resident reported 4–6 h cuts daily; Nesapakkam night protest 3 Jun 2024 — [Citizen Matters](https://citizenmatters.in/power-cuts-chennai-people-protest-tneb-tangedco-health-gcc) (via search summary)
- 9 Jun 2026: night outages in Madipakkam, Pallikaranai, **Perumbakkam** (adjacent to Kannagi Nagar / Semmencheri TNUHDB area) from transformer faults; engineers posted at substations 18:00–24:00; 95 staff deployed — [DT Next, 10 Jun 2026](https://www.dtnext.in/news/chennai/why-are-chennai-residents-facing-night-time-power-outages-heres-what-the-electricity-board-said)
- 20 May 2026: Chennai record 4,809 MW at 22:00 coincided with outages; minister cited >160 underground cable damage incidents in a year, transformer faults, infrastructure constraints — [DT Next](https://www.dtnext.in/news/chennai/peak-power-demand-in-chennai-hits-record-4809-mw-amid-outages)
- India-wide May 2024: long blackouts as heatwave pushed demand to records — [BNN Bloomberg, 23 May 2024](https://www.bnnbloomberg.ca/long-blackouts-hit-india-as-heatwave-stokes-power-consumption-1.2076449)
- TNERC reliability regulations define SAIFI/SAIDI computed by stacking all 11/22 kV feeders monthly — [TNERC Reg 2024](https://www.tnerc.tn.gov.in/Regulation/files/Reg-110320241136Eng.pdf); TNPDCL FY2023-24 true-up order may contain indices — [TNERC TO-MP 13/04/2025](https://www.tnerc.tn.gov.in/Orders/files/TO-MP%20No%201300420251931.pdf)

### Inferences
- The mechanism is local: night peak (21–23 h, AC) → distribution transformer/cable overload → localized outages. This supports modelling outage probability as a function of neighbourhood transformer loading at night rather than state supply–demand balance. Perumbakkam-area evidence makes this directly relevant to the Kannagi Nagar site.

### Gaps
- Published SAIDI/SAIFI for TNPDCL or Chennai circles 2016–2025: not found.
- No quantitative dataset linking daily peak demand to outage counts/duration in TN; would need Minnagam complaint data (not public) or project-held ESMI outage records cross-tabulated with SLDC daily peaks.
