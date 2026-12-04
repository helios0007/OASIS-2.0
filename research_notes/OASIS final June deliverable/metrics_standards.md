# Metrics and standards for indoor heat safety / passive survivability (for OASIS 2.0, Chennai free-running flats)

Researcher notes, compiled 2026-12-03. About 18 tool calls. Several primary documents (PNNL-32737, the UCL 2026 review, BEE ENS 2024 PDF, IMAC-R paper) could not be read in full. Those points are listed under Gaps rather than guessed. Items marked "(background, unverified)" come from prior knowledge, not from a source fetched this session. The report writer should treat them as leads only.

## 1. LEED / RELi passive survivability: SET degree-hours and heat-index "hours of safety"

### Takeaway
The LEED pilot credit IPpc100 ("Passive Survivability and Back-up Power During Disruptions", Resilient Design Institute) defines "livable" as SET between 54 °F and 86 °F (12.2-30 °C). Over a 7-day extreme hot week with all mechanical systems lost, residential buildings may not exceed 216 °F·h SET above 86 °F (120 °C·h), and non-residential buildings may not exceed 432 °F·h. The credit sets no heat-index criterion. Heat index is used as an alternative "safety" metric in practitioner protocols and in LBNL studies.

### Cited Findings
- IPpc100's aim is to keep conditions "livable, not necessarily comfortable" for one week after all mechanical function is lost during an extreme temperature event. Livable means SET between 54 °F and 86 °F — [Building Enclosure, "Using SET to assess passive survivability"](https://buildingenclosureonline.com/articles/print/91328-using-standard-effective-temperatureto-assess-passive-survivability)
- The 7-day cumulative limits are: cooling, residential, ≤216 °F SET-hours above 86 °F; cooling, non-residential, ≤432 °F SET-hours; heating, all buildings, ≤216 °F SET-hours below 54 °F. The test uses an "extreme hot week" and an "extreme cold week", and the article does not name the weather file — [Building Enclosure](https://buildingenclosureonline.com/articles/print/91328-using-standard-effective-temperatureto-assess-passive-survivability); same thresholds in the [RDI LEED pilot credits PDF (Cambridge MA resilience task force)](https://www.cambridgema.gov:443/-/media/Files/CDD/ZoningDevel/OtherProjects/resiliencetaskforce/RDI_LEEDpilotcredits.pdf)
- The credit appears under two names, "Passive Survivability and Back-up Power During Disruptions" and "Passive Survivability and Functionality During Emergencies" — [LEEDuser pilot credit list](https://leeduser.buildinggreen.com/taxonomy/term/4964), [BuildingGreen news brief](https://www.buildinggreen.com/node/14162)
- A Passive House practitioner protocol uses heat index rather than SET as its main summer metric. The author argues that ASHRAE's SET hours "seem to be more aimed at a comfort setting rather than an accurate assessment of risk of hyperthermia and heat stroke" — [Passive House Accelerator, "Passive Building, Thermal Resilience, and Retrofits"](https://passivehouseaccelerator.com/articles/passive-building-thermal-resilience-and-retrofits)
- PNNL's "Efficiency for Building Resilience" reports (PNNL-32727 Rev1, PNNL-32737) use SET degree-hours and heat index for code-level resilience analysis. I could not extract the full text because the PDF exceeded the fetch size limit — [PNNL-32727 Rev1](https://www.energycodes.gov/sites/default/files/2023-07/Efficiency_for_Building_Resilience_PNNL-32727_Rev1.pdf), [PNNL-32737](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-32737.pdf)

### Inferences
- Converted, 216 °F·h above 86 °F equals 120 °C·h above 30 °C SET over 7 days, an average of about 0.71 °C above 30 °C SET in every hour. OASIS already computes SET for the fan credit, so it can report "SET-hours > 30 °C" at almost no extra cost. That would let the thesis state whether each design "passes the LEED/RELi residential passive survivability test", a recognisable benchmark for reviewers.
- The SET 86 °F limit is a comfort-oriented limit set for US climates and US occupants. In Chennai in May nearly every free-running flat will fail it by a wide margin. It works for comparing designs against each other, not as a pass/fail health threshold. This is the same argument the Passive House Accelerator author makes for using heat index.

### Gaps
- I did not confirm whether IPpc100 is still in the current LEED pilot library or which credit carries it forward in LEED v5 (2025). I also did not confirm whether RELi 2.0 kept the same 216/432 thresholds. The background (unverified) understanding is that RELi 2.0 has a passive survivability credit with SET and heat-index options. Check against the USGBC credit library.
- I did not fetch the original "Hours of Safety" definitions. The cold-weather version comes from Urban Green Council / RDI work, and the hot-weather heat-index version is used by LBNL.

## 2. US DOE / PNNL / LBNL thermal resilience metrics (hours of safety, heat-index hours, SET, IOD and others)

### Takeaway
LBNL work by Hong, Sun, Sheng and Lee reports several metrics together: SET degree-hours, heat-index hours or degree-hours by NWS category, and "hours of safety". The field has no consensus metric. Recent papers deliberately report a basket of metrics.

### Cited Findings
- Sheng, Reiner, Sun and Hong used three metrics: SET degree-hours, Heat Index, and Hours of Safety. They computed them with EnergyPlus for an assisted-living facility in Texas, across 13 efficiency measures, during a 6-day 2015 heatwave and a 3-day 2021 cold snap with power outages — [LBNL / eScholarship (search summary)](https://escholarship.org/content/qt3mx9t3xc/qt3mx9t3xc.pdf)
- Hong and Malik define thermal resilience as a building's ability to keep occupants in a comfortable and safe indoor environment during extreme weather or power outages — [eScholarship](https://escholarship.org/content/qt0n33s8zz/qt0n33s8zz.pdf)
- Lee, Bianchi and Carvallo (LBNL/NREL, *Building Simulation* 19(1), accepted Oct 2025) use five metrics: PMV-PPD, SET, the adaptive model, hours of safety (cold only) and heat index (heat only). Their heat-index bands are >26.7 °C caution, >32.2 °C extreme caution and >39.4 °C "Danger" (39.4-51.7 °C). They report "heat index caution degree-weighted hours (°C·h)" and combine all metrics into an "integrated comfort rating". Their hours-of-safety cold thresholds are <15.6 °C (mild), <10 °C (moderate) and <4.4 °C (severe) — [Lee et al. 2026, Building Simulation (LBNL PDF)](https://eta-publications.lbl.gov/sites/default/files/2026-08/s12273-025-1371-2.pdf)
- The same paper finds that the modern airtight, insulated 2019-vintage building overheats more than the pre-1980 one during a power-interrupted heatwave, with average SET in conference rooms above 31.5 °C in a 2054 heatwave. Solar-control windows cut hot discomfort by 34% — [Lee et al. 2026](https://eta-publications.lbl.gov/sites/default/files/2026-08/s12273-025-1371-2.pdf)
- Sun and Zhang evaluated 11 passive cooling measures for Fresno with four heat-resilience metrics, with and without grid power. The snippet did not name the metrics — [search summary, LBNL/eScholarship](https://escholarship.org/content/qt2r03p5qj/qt2r03p5qj.pdf)
- Commonly used heatwave metrics include Indoor Overheating Degree (IOD), Ambient Warmness Degree (AWD) and SET-based measures. Hours of Safety is mainly a cold-snap metric — [LBNL/OSTI paper (search summary)](https://www.osti.gov/servlets/purl/2397463)
- There is "still no consensus on modeling approaches or performance metrics for building thermal resilience" — [search summary of Ottawa-linked paper, MDPI Buildings 15(21) 3950](https://www.mdpi.com/2075-5309/15/21/3950/xml)
- Homaei and Hamdy (2021) proposed multi-phase thermal resilience curves for short events such as power failures. Hamdy's framework uses a 4-day power-failure test and a "Weighted Unmet Thermal Performance" (WUMTP) resilience label — [Hamdy AIVC slides](https://www.aivc.org/system/files/3_3.pdf); [Liège resilient-cooling paper](https://orbi.uliege.be/bitstream/2268/257863/1/Final_01.pdf)
- Mehraban et al. (2025) propose adding humidity, mould-risk and recovery-time indicators to temperature-only measures, and name the Passive Survivability Index and WUMTP as static metrics. Gortych et al. (2026, *Energies*) review resilience metrics for residential buildings — [MDPI Energies 19(13) 3006](https://www.mdpi.com/1996-1073/19/13/3006)

### Inferences
- The OASIS "safe hours" (heat index below a danger threshold) is the heat-side counterpart of LBNL's "hours of safety". Calling it "hours of safety (heat index)" and citing Sheng et al. and Lee et al. ties it to established practice.
- Recent studies report several metrics at once: a severity-duration metric (degree-hours), a count of hours above a threshold, and often a peak value or a time-to-threshold value. OASIS already has hours (safe hours) and degree-hours (heat dose). Adding a peak (max indoor HI or SET) and a "time to first unsafe hour after the outage starts" would cover what reviewers expect.

### Gaps
- I could not read PNNL-32737 (PDF too large) or the UCL 2026 review in *Sustainable Cities and Society* (HTTP 520). The UCL review is likely the most current synthesis of metric definitions. URL: https://discovery.ucl.ac.uk/id/eprint/10220731/1/1-s2.0-S2210670726000673-main.pdf
- I did not get exact IOD/AWD formulas (Hamdy et al. 2017) or the Attia et al. 2021 power-interrupted heatwave paper.

## 3. Heat index thresholds: the 41 °C question

### Takeaway
Current NWS charts put "Danger" at 103 °F (39.4 °C). Older charts, still reproduced by some agencies, put it at 105 °F (40.6 °C, about 41 °C). OASIS's 41 °C matches the older boundary. The thesis should say which chart it uses and ideally run a sensitivity check at 39.4 °C. India's IMD runs an experimental heat index based on the NWS equation, but with its own colour bands.

### Cited Findings
- NWS bands: Caution 80-90 °F (fatigue possible), Extreme Caution 90-103 °F (heat cramps or exhaustion possible), Danger 103-124 °F (cramps or exhaustion likely, heat stroke possible), Extreme Danger ≥125 °F (heat stroke highly likely) — [Cornell reproduction of the NWS chart](https://blogs.cornell.edu/heat/?p=394); [NWS heat index page](https://www.weather.gov/safety/heat-index)
- An older chart still in use has Extreme Caution 90-105 °F, Danger 105-129 °F and Extreme Danger ≥130 °F — [City of Pittsburgh heat index document](https://pittsburghpa.gov/files/assets/city/v/1/public-safety/documents/heat_index_and_heat_disorders.pdf)
- Heat index values assume shade and light wind. Full sun can raise them by up to 15 °F — [NWS (search summary)](https://www.weather.gov/safety/heat-index)
- LBNL's 2026 paper uses Danger >39.4 °C — [Lee et al. 2026](https://eta-publications.lbl.gov/sites/default/files/2026-08/s12273-025-1371-2.pdf)
- IMD launched an experimental heat index in 2023, computed with an equation "similar to what is used by" NWS/NOAA. Its colour bands are Green <35 °C, Yellow 36-45 °C, Orange 46-55 °C and Red >55 °C — [PIB / MoES Rajya Sabha reply, July 2023](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1941012); [MoES PDF](https://www.moes.gov.in/sites/default/files/PIB1941012.pdf); [Drishti IAS summary](https://www.drishtiias.com/daily-updates/daily-news-analysis/heat-waves-and-heat-index)

### Inferences
- 41 °C sits inside the current NWS "Danger" band (39.4-51.7 °C). A safe-hours count at 41 °C is therefore somewhat lenient compared with the current NWS chart. Reporting safe hours at both 39.4 °C and 41 °C, or citing the older 105 °F boundary explicitly, removes an easy reviewer objection.
- IMD's thresholds are much higher (Orange from 46 °C). An indoor limit of 41 °C is therefore conservative by Indian public-warning standards, which supports using it in a Chennai context. Citing IMD alongside NWS shows the threshold lies between the two.
- The NWS formula (Rothfusz regression with adjustments) is known to behave poorly at very high heat-and-humidity combinations. Lu and Romps (2022) extended it physically. OASIS's cross-check with the extended heat index is therefore worth keeping (background, unverified: Lu & Romps 2022, *J. Appl. Meteorol. Climatol.*). I did not fetch a source this session.

### Gaps
- I did not verify the exact Lu & Romps 2022 citation or the size of its divergence at typical Chennai indoor conditions (about 32-36 °C, 55-75% RH).
- I did not find an official NWS statement on the date the Danger boundary changed from 105 °F to 103 °F.

## 4. CIBSE TM52 / TM59 and UK Part O: suitability for fan-cooled Indian homes

### Takeaway
TM59 is the UK design-stage method for dwellings. Part O still requires the 2017 version, while CIBSE recommends the new 2026 version. Both are annual, comfort-based and calibrated to UK occupants and weather, so they do not fit a 7-day Indian heatwave safety question. They are useful only as a model of how to define a reporting protocol (fixed occupancy, window and internal-gain schedules; separate bedroom night criterion).

### Cited Findings
- TM59 (2017) bedroom criterion: bedrooms may not exceed 26 °C for more than 1% of annual hours between 22:00 and 07:00, which is 32 hours, so 33 hours or more is a fail. Criterion A (adaptive, after TM52) applies to living rooms, kitchens and bedrooms over May to September — [DesignBuilder TM59 help](https://designbuilder.co.uk/helpv2025.1/Content/CIBSETM59.htm); [MHCLG Research into overheating in new homes, phase 1](https://assets.publishing.service.gov.uk/media/5d91ca2ded915d556d8e7b64/Research_into_overheating_in_new_homes_-_phase_1.pdf)
- For homes with restricted windows or mechanical ventilation, occupied rooms should not exceed 26 °C operative for more than 3% of annual occupied hours — [Camden planning document](https://camdocs.camden.gov.uk/CMWebDrawer/Record/10009783/file/document)
- TM59 (2026) changes the bedroom test. Mean operative temperature during sleeping hours (now 23:00-08:00) must not exceed Tn on more than 4 nights, with Tn = 27 °C (Category II) or 26 °C (Category I, vulnerable occupants) — [CIBSE TM59 2026 page](https://cibse.org/knowledge-research/knowledge-portal/tm59-overheating-risk-in-dwellings-a-design-stage-methodology-2026/); [DesignBuilder](https://designbuilder.co.uk/helpv2025.1/Content/CIBSETM59.htm)
- CIBSE says TM59 (2017) is still required for Part O compliance but recommends TM59 (2026) as best practice, and is in talks with the Building Safety Regulator about bringing it into Approved Documents — [CIBSE](https://cibse.org/knowledge-research/knowledge-portal/tm59-overheating-risk-in-dwellings-a-design-stage-methodology-2026/)
- TM59 accepts that adaptive behaviour during sleep is limited and therefore uses a static bedroom threshold — [PMC article on bedroom overheating](https://pmc.ncbi.nlm.nih.gov/articles/PMC7680972)
- Window-opening assumptions in English overheating regulation strongly affect results — [Cui et al. 2025, UCL](https://discovery.ucl.ac.uk/10216633/1/Cui_cui%20et%20al.%20-%202025%20-%20implications%20of%20window%20opening%20assumptions%20in%20english%20overheating%20regulation%20on%20assessing%20residentia.pdf)

### Inferences
- TM59's 26/27 °C bedroom limits and its EN 16798 / TM52 adaptive bands would classify almost every Chennai flat in May as overheated all the time. They cannot tell designs apart at the safety end. TM59 also ignores humidity and air speed. Its useful lessons for OASIS are (a) a separate night or sleeping-hours criterion, which matters because the 20:00-21:00 power cut falls in the evening and sleep follows, and (b) a fixed, published schedule protocol (occupancy, windows, gains) so that results can be reproduced.
- The TM59 (2026) "count of nights above Tn" format could be adapted as "nights on which the mean bedroom HI or SET during sleeping hours exceeds X". That format is easy to explain to housing agencies.

### Gaps
- I did not fetch the TM52 three-criterion text. Background (unverified): Criterion 1 is hours of exceedance ≥1 K above the adaptive upper limit ≤3% of occupied hours; Criterion 2 is daily weighted exceedance ≤6; Criterion 3 is ΔT ≤4 K.

## 5. India: IMAC / IMAC-R, Eco-Niwas Samhita, NBC, heat action plans

### Takeaway
IMAC-R (residential) is the India-specific adaptive comfort model. It shows Indian residents are neutral over a much wider and warmer band (up to about 35 °C operative) than ASHRAE/EN models. It is the right comfort reference for a Chennai thesis, but it is a comfort model, not a safety threshold. Eco-Niwas Samhita (ENS) regulates envelope heat gain (RETV) and openable area (WFRop), not indoor temperature outcomes. No Indian standard or heat action plan found here sets an indoor heat-safety threshold.

### Cited Findings
- IMAC-R comes from yearlong surveys in 8 cities across 5 climate zones and covers mixed-mode and naturally ventilated homes. More than 80% of residents felt neutral at indoor operative temperatures of 16.3-35 °C, against 30-day outdoor running means of 5.5-33 °C. The IMAC-R neutral temperature is on average 2.9 °C warmer than IMAC mixed-mode and 2.1 °C warmer than IMAC naturally ventilated. PMV "under predicts the thermal adaptivity of Indian occupants" — [CEPT repository record](https://betarepo.cept.ac.in/items/4627365e-1a2f-4ef5-bc8e-f20578238111/full)
- IMAC (offices; Manu, Shukla, Rawal, Thomas, de Dear, *Building and Environment* 98, 2016): the naturally ventilated neutral temperature ranges from 19.6 to 28.5 °C for 30-day outdoor running means of 12.5-31 °C. Rawal's presentation gives the NV fit as Tn = 0.54·Tout + 12.83 and the AC fit as Tn = 0.078·Tout + 23.25. These are office coefficients, not IMAC-R — [Manu et al. 2016 (UTS)](https://opus.cloud1.lib.uts.edu.au/bitstream/10453/41878/1/Manu%20et%20al%20Thomas%20-%20Adaptive%20Model%20India%201-s2.0-S0360132315302171-main.pdf); [Rawal, ADB Asia Clean Energy Forum 2018](https://asiacleanenergyforum.adb.org/wp-content/uploads/2018/06/Rajan-Rawal-Adaptive-Thermal-Comfort_-Practices-and-Policies.pdf)
- ENS: RETV ≤15 W/m² in the composite, hot-dry, warm-humid and temperate zones (2018 edition), and Uroof ≤1.2 W/m²K. RETV is a weighted sum of wall conduction, window conduction and solar gain per unit envelope area — [Studio Matrx ENS guide (secondary)](https://www.studiomatrx.org/guides/eco-niwas-samhita-guide-india); [ENS 2018 PDF](https://policy.asiapacificenergy.org/sites/default/files/Eco-Niwas%20Samhita%202018%20%28Energy%20Conservation%20Building%20Code%20for%20Residential%20Buildings%29.pdf)
- ENS 2024 (BEE) keeps the RETV section (9.5) and a minimum openable window-to-floor ratio (WFRop) table (Table 8). Secondary sources give the minimum WFRop as 12.5% (a Faridabad compliance report passes at 12.95%) — [BEE ENS 2024](https://www.beeindia.gov.in/sites/default/files/BEE_ENS_2024.pdf); [MIT-WPU student paper](https://abhivruddhi.mituniversity.ac.in/wp-content/uploads/2023/08/rp-by-vishal-pdf-1.pdf); [Haryana compliance report](https://cdnbbsr.s3waas.gov.in/s3f80ff32e08a25270b5f252ce39522f72/uploads/2023/04/2023041378.pdf)
- Tamil Nadu notified heatwaves as a state-specific disaster in 2024 and published a Heat Mitigation Strategy (State Planning Commission, 6 March 2024). City heat action plans for Chennai, Coimbatore and Madurai were announced. The documents I found give no indoor temperature thresholds — [TN Heat Mitigation Strategy 2024 (OpenCity)](https://data.opencity.in/dataset/beating-the-heat-tamil-nadu-heat-mitigation-strategy-2024); [DT Next](https://www.dtnext.in/amp/story/news/tamilnadu/as-summer-approaches-tamil-nadu-readies-heatwave-action-plan-to-prevent-deaths-823240); [TN State Action Plan on Climate Change and Human Health (NCDC)](https://ncdc.mohfw.gov.in/wp-content/uploads/2025/01/27_SAPCCHH_Tamil-Nadu_21-10-24.pdf)
- TN urban cooling guidelines (ICLEI South Asia, Feb 2026) — [TNGCC PDF](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)

### Inferences
- IMAC-R's upper band (about 35 °C operative at a running mean of about 33 °C, close to Chennai in May) is a credible "comfort ceiling" for Indian residents. OASIS could report IMAC-R exceedance hours as a comfort layer beneath the safety layer (HI < 41 °C). That puts the thesis in Indian literature (CEPT, BEE) as well as US literature.
- ENS compliance (RETV, WFRop) is an input-side check. OASIS could compute RETV for each design and show whether ENS-compliant designs actually gain safe hours. That is a policy-relevant result, since ENS applies to PMAY-type housing.
- Indian heat action plans run on outdoor triggers (IMD Tmax and departures, or the heat index). An indoor-threshold metric is a gap OASIS can claim to address.

### Gaps
- I could not find the IMAC-R equation coefficients. The paper is probably Rawal et al. 2022, *Building and Environment* / *Energy and Buildings*, but I did not verify this. Read the original before quoting the equation.
- I did not verify the ENS 2024 RETV numeric limit or whether WFRop varies by climate zone. Read Table 8 and section 9.5 of the BEE ENS 2024 PDF.
- I did not research: NBC 2016 Part 8 thermal comfort section, BEE "Thermal comfort for all" / Discomfort Degree Hours, the India Cooling Action Plan's thermal-comfort-for-all target, or the affordable-housing "thermal comfort hours" studies (Smart Ghar, Indo-Swiss BEEP, Asrani et al.).
- I found no text of the NDMA heat wave guidelines (2016/2019 revisions) on indoor advice.

## 6. Physiological thresholds: wet-bulb, WBGT, UTCI, PHS, core-temperature models

### Takeaway
Lab evidence (PSU HEAT) puts the critical environmental limit for young, healthy adults at low activity near 30-31 °C wet-bulb in warm-humid air, well below the theoretical 35 °C. Older people are more vulnerable. A heat index of 41 °C at Chennai-like humidity corresponds to a wet-bulb of roughly 28-29 °C (background, unverified). The OASIS limit therefore sits below the young-adult physiological ceiling, which fits a "safety" claim, but it may not protect the elderly.

### Cited Findings
- Vecellio et al. 2022, *J. Appl. Physiol.* 132(2): in young (18-34 yr) healthy adults at low activity, uncompensable heat stress in humid conditions begins at wet-bulb temperatures "significantly lower than 35 °C". The paper cautions that no single wet-bulb threshold applies to all climatic conditions — [PSU Pure](https://pure.psu.edu/en/publications/evaluating-the-35c-wet-bulb-temperature-adaptability-threshold-fo/); [PMC8799385](https://pmc.ncbi.nlm.nih.gov/articles/PMC8799385)
- The press release gives about 31 °C wet-bulb (87 °F at 100% RH). Critical wet-bulb was 25-28 °C in hot-dry conditions and 30-31 °C in warm-humid conditions — [EurekAlert / PSU](https://www.eurekalert.org/news-releases/944592)
- Follow-up PSU HEAT work finds individual characteristics have "relatively minor influence" on critical limits in young adults — [PSU Pure](https://pure.psu.edu/en/publications/relatively-minor-influence-of-individual-characteristics-on-criti/)
- Wet-bulb and heat-stress limits are being extended to older adults and global maps — [Nature Comms Earth & Environment s43247-023-01159-9](https://www.nature.com/articles/s43247-023-01159-9.pdf)

### Inferences
- OASIS already runs JOS-3 against ISO 7933 PHS (crosscheck). For the final deliverable, a small table should give, for the baseline and the best design on the worst day, (a) peak HI, (b) peak indoor wet-bulb, (c) predicted core temperature from JOS-3 or PHS for a 70-year-old, sedentary, with and without fan. This links "safe hours" to physiology.
- WBGT and UTCI are mainly outdoor or occupational indices (UTCI needs outdoor mean radiant temperature and wind). They suit the street-level SOLWEIG layer rather than indoor flats.

### Gaps
- I did not fetch an older-adult critical-limit paper (e.g. Wolf et al. 2023, PSU HEAT older adults). Background (unverified): older adults reach limits about 1-2 °C wet-bulb lower.
- I did not check the HI-to-wet-bulb conversion numerically. Compute it in OASIS from the hourly outputs (psychrometrics) rather than relying on the estimate above.

## 7. Fan effects: ASHRAE 55 elevated air speed and the fan-safety debate

### Takeaway
ASHRAE 55 credits elevated air speed through SET (the method OASIS uses). Physiology papers disagree on whether fans help or harm above about 35-39 °C. Fans are clearly beneficial in humid heat below those limits, while older adults gain little at extreme heat. The 20:00-21:00 power cut matters most where fans would otherwise be giving their largest credit.

### Cited Findings
- Morris/Ravanelli et al. 2021, *Lancet Planetary Health* 5(6):e368-e377, biophysical model: fans reduce heat strain below humidity-dependent thresholds. The simplified thresholds are about 39 °C for healthy young adults, 38 °C for healthy older adults and 37 °C for older adults on anticholinergic medication. The paper notes that agencies routinely advise against fans above 35 °C on little evidence — [PubMed 34119011](https://pubmed.ncbi.nlm.nih.gov/34119011/); [University of Sydney release](https://www.sydney.edu.au/news-opinion/news/2021/06/11/air-conditioning-unnecessary-in-majority-of-heatwave-conditions-.html)
- Meade et al. 2024, *Lancet Planetary Health* critical review: fans improve sweat evaporation, but the gain is too small to reduce core temperature meaningfully above 35 °C air temperature. Agencies should keep advising against fans above 35 °C, especially for people aged 65+ — [PubMed 38580427](https://pubmed.ncbi.nlm.nih.gov/38580427/); [heathealth.info PDF](https://heathealth.info/wp-content/uploads/PIIS2542519624000305.pdf)
- JAMA RCT in older adults: fan use did not lower peak core temperature under extreme indoor heat, so the data do not support fans as a standalone cooling measure for older adults — [JAMA](https://jamanetwork.com/journals/jama/fullarticle/2825091)
- SEforALL lists fans among the low-energy cooling options — [SEforALL Chilling Prospects](https://www.seforall.org/index%2Ephp/chilling-prospects-special-edition-data-story/low-energy-solutions)

### Inferences
- OASIS's fan credit (SET cooling effect) should be capped or switched off when indoor air temperature exceeds about 35 °C (Meade, agency guidance) or about 38 °C (Morris, healthy older adults), at least for an "elderly occupant" variant. Otherwise the safe hours may overstate protection for the most vulnerable. Reporting safe hours with and without the fan credit (the power-cut hour is already a natural "no fan" case) would make the fan's contribution visible.
- In Chennai flats indoor air temperatures in May are mostly below 35-36 °C (top floor may exceed this), so fans probably help most of the time. Stating that, backed by OASIS hourly output, defends the method.

### Gaps
- I did not fetch the ASHRAE 55-2023 text. Background (unverified): elevated air speed is credited via SET above 0.2 m/s; without occupant control the limit is 0.8 m/s; the comfort-zone cooling-effect calculation is defined in Appendix D/Normative.

## 8. Metric combinations recommended in recent papers (2022-2026) for outage resilience

### Takeaway
Recent studies converge on a basket rather than a single metric. They typically report (i) a hazard-weighted cumulative metric (SET degree-hours or HI degree-hours), (ii) a duration or threshold count (hours of safety, or hours in HI categories), (iii) sometimes a resilience-curve or recovery metric (time to threshold, WUMTP), and (iv) increasingly humidity- and vulnerability-aware indicators.

### Cited Findings
- LBNL 2026 combines PMV-PPD, SET, adaptive, hours of safety and heat index into an integrated rating — [Lee et al. 2026](https://eta-publications.lbl.gov/sites/default/files/2026-08/s12273-025-1371-2.pdf)
- Sheng et al. use SET degree-hours, heat index and hours of safety — [eScholarship](https://escholarship.org/content/qt3mx9t3xc/qt3mx9t3xc.pdf)
- Homaei and Hamdy use resilience curves and WUMTP. Mehraban et al. 2025 add humidity, mould risk and recovery time — [AIVC](https://www.aivc.org/system/files/3_3.pdf); [MDPI Buildings 15(21) 3950](https://www.mdpi.com/2075-5309/15/21/3950/xml)
- Gortych et al. 2026 (*Energies*) review metrics for residential buildings — [MDPI Energies 19(13) 3006](https://www.mdpi.com/1996-1073/19/13/3006)
- No consensus exists on metrics — [MDPI Buildings](https://www.mdpi.com/2075-5309/15/21/3950/xml)

### Inferences (recommended reporting set for the OASIS final deliverable)
1. **Primary safety metric:** hours with indoor HI below the threshold ("hours of safety, heat"). Report it at 41 °C (the older NWS Danger boundary, conservative relative to IMD) and at 39.4 °C (the current NWS Danger boundary), and cross-check with the extended HI.
2. **Severity metric:** heat-index degree-hours above 27 °C (Chen et al. 2024 dose), plus SET degree-hours above 30 °C, so the result can be compared directly with the LEED/RELi 120 °C·h residential limit.
3. **Peak metrics:** maximum indoor HI, wet-bulb and SET on the worst day, and the JOS-3 or PHS core temperature for an elderly sedentary occupant.
4. **Comfort context:** IMAC-R exceedance hours (Indian adaptive model).
5. **Night / outage metric:** HI at the end of the 20:00-21:00 power cut and the number of nights with mean sleeping-hours HI above the threshold (TM59-2026 style).
6. **Fan sensitivity:** safe hours with no fan credit, and with the fan credit capped above 35 °C air, for an elderly-occupant variant.
7. **Policy link:** ENS RETV and WFRop for each design, to test whether code compliance predicts safety.

### Gaps
- I could not read the newest synthesis (UCL 2026, *Sustainable Cities and Society*), so I cannot confirm its specific recommendations.
- I found no paper that sets a standard metric basket for Indian free-running housing. This is a gap OASIS can claim to fill.
