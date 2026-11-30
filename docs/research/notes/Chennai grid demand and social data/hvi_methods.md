# Heat Vulnerability Index (HVI) methods with social indicators: Chennai, India / South Asia, international

Purpose: inputs for the social block (40 %) of an OASIS 1.0-style building-scale HVI (building 35 %, social 40 %, thermal 25 %) for Chennai resettlement housing.

## 1. Indian / Chennai HVI studies: indicators and weights

### Takeaway
Two recent Indian HVIs cover Chennai and publish their full indicator lists. The Tamil Nadu / ICLEI ward-level Heat Risk Index for Greater Chennai Corporation (GCC) uses IPCC Hazard x Exposure x Vulnerability, min-max normalisation and equal weights across the three components. Its social sensitivity block is: share under 6, share over 60, chronic illness, slum population and sex ratio. The CEEW 2025 district HRI (734 districts, 35 indicators) uses AHP weights from 12 experts. Its sensitivity weights are about 11-12 % each for the elderly (65+), under-5s and non-communicable disease, with smaller weights for outdoor labour, SC/ST, sex ratio, disability and marginal workers. Neither study was validated against health outcomes.

### Cited Findings
**Tamil Nadu urban cooling guidelines, ICLEI South Asia for TN Green Climate Company (2025/26): ward-level HRI for GCC, Coimbatore, Tiruchirappalli and Tirunelveli**
- Framework: IPCC AR5 Hazard-Exposure-Vulnerability, with vulnerability split into sensitivity and adaptive capacity. Indicators were shortlisted from the literature and the Thane (CEEW 2024) and Ahmedabad (AMC 2015) heat action plans, then "finalized based on stakeholder discussions around data availability at the ward level". Data came from the municipal corporations — [TN Urban Cooling Guidelines, sec. 2.3.7 and Table 1](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- Hazard is Land Surface Temperature. Exposure is population density, % built-up area and building density (all direct). Adaptive capacity is parks per km², NDVI, road network access, automatic weather stations per km², health centres per km² and access to water sources (all inverse) — [same, Table 1](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- **Sensitivity (social) indicators, all direct:**
  - proportion of the population under 6 years
  - proportion over 60 years
  - proportion with chronic health conditions
  - total slum population
  - sex ratio ("women remain more vulnerable to disasters... gender-based inequalities in access to healthcare, education")
  - Source: [same, Table 1](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- Normalisation: min-max to 0-1, oriented by the direct or inverse relationship. Aggregation: "Equal weightages were used for each of three components (i.e. hazard, exposure, and vulnerability)". No indicator-level weights are reported, which implies equal weights within each component — [same, p.31 and sec. 3.7.4](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- GCC results:
  - 14 wards are "very high" vulnerability (21, 22, 23, 57, 60, 114, 159, 172, 183, 193, 194, 198, 199, 200), driven by "higher number of slum populations, inadequate road infrastructure, less NDVI, less parks, and limited medical facilities".
  - 50 wards (25 %) have very high heat risk. They hold 30 % of GCC's population on 12 % of its area.
  - Low-income and slum coastal pockets (wards 60, 114, 116, 120, 125; Nochikuppam near Marina) show very low NDVI (0-0.1) and high UHI.
  - Source: [same, sec. 3.7.3-3.7.4](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)

**CEEW (May 2025), "How Extreme Heat is Impacting India: Assessing District-level Heat Risk"**
- 734 districts and 35 indicators (hazard, exposure, vulnerability). 57 % of districts (417), home to more than 76 % of the population, are at high or very high risk — [CEEW press release](https://www.ceew.in/sites/default/files/ceew-how-extreme-heat-is-impacting-india-press-release.pdf); [CEEW report page](https://www.ceew.in/publications/mapping-climate-risks-and-impacts-of-extreme-heatwave-disaster-in-indian-districts)
- Weighting: Analytic Hierarchy Process (Saaty 1-9 scale) with 12 expert responses, combined by geometric mean. The consistency ratio was below 0.1 for all consolidated matrices — [CEEW full report, sec. 2.2](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- **Sensitivity indicators (weights in % within sensitivity, all direct):**

  | Code | Indicator | Weight |
  |---|---|---|
  | S1 | Agricultural workers and main cultivators (outdoor labour) | 7 |
  | S2 | Disastrous heatwave days with at least one death (IMD atlas) | 8 |
  | S3 | Land use / land cover change | 10 |
  | S4 | Population under 5 years | 12 |
  | S5 | Population 65+ | 11 |
  | S6 | Scheduled Caste | 7 |
  | S7 | Sex ratio | 8 |
  | S8 | Scheduled Tribe | 8 |
  | S9 | Household members with non-communicable disease (anaemia, hypertension, diabetes; NFHS-5) | 12 |
  | S10 | Persons with disability | 5 |
  | S11 | Marginal workers | 5 |
  | S12 | Temporary or semi-permanent houses (a proxy for slums) | 7 |
  | | Sum | 100 |

  Source: [CEEW full report, Table 5](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf). The S1-S3 order was confirmed in raw text extraction; S4-S12 follow the printed row order.
- **Adaptive capacity indicators (weights in %, all inverse):**

  | Code | Indicator | Weight |
  |---|---|---|
  | AC1 | Literacy | 10 |
  | AC2 | Households with electricity ("limited electricity restricts the use of cooling appliances") | 9 |
  | AC3 | Improved drinking water on premises | 15 |
  | AC4 | Green cover (NDVI) | 19 |
  | AC5 | Water bodies (MNDWI) | 8 |
  | AC6 | Healthcare centres per 1,000 people | 19 |
  | AC7 | MGNREGA workers | 9 |
  | AC8 | PMJAY health-insurance enrolment | 11 |

  Source: [CEEW full report, Table 5](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- Exposure weights: population density 46, building density 36, district GDP 18 — [same, Table 4](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- Method:
  - Min-max normalisation, reversed for inverse indicators.
  - Weighted sum within each sub-component, then the sub-component scores are **multiplied** (geometric-style aggregation) and min-max rescaled.
  - Classes come from natural breaks (scores 1-5).
  - Source: [same, sec. 2.5](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- Tamil Nadu: 76 % of districts are very high and 21 % high risk. Tamil Nadu's vulnerability "is linked to a high prevalence of non-communicable diseases such as anaemia, hypertension, and diabetes". Chennai had 4 additional very warm nights per year in the trend analysis — [same, state table and sec. on vulnerability](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)

**Azhar et al. 2017, "Heat Wave Vulnerability Mapping for India" (IJERPH 14:357), 640 districts**
- 17 variables:
  - Census 2011 / DLHS-3: elderly %, under-5 %, sex ratio, SC %, ST %, literacy %, workers %, lowest wealth quintile %, drinking water in premises %, "good house" %, mobile-only %, radio %, TV %, child immunisation %, villages with a sub-centre within 3 km
  - ISRO Bhuvan: vegetation fraction, NDVI
  - Source: [Azhar et al. 2017, PMC5409558](https://pmc.ncbi.nlm.nih.gov/articles/PMC5409558/)
- Method:
  - z-scores, oriented so that higher means more vulnerable.
  - PCA with varimax rotation, keeping 4 factors (demographic, socio-economic, environmental, health) that explain 78 % of the variance.
  - The HVI is the unweighted sum of factor scores ("We did not assign weights to individual variables").
  - Classes are standard-deviation bands: 10 districts above 2 SD, 97 between 1 and 2 SD.
  - Source: [same](https://pmc.ncbi.nlm.nih.gov/articles/PMC5409558/)
- Not validated against health outcomes, because district heat-death data was unavailable. The HVI correlated 0.42 with summer LST and above 0.70 with literacy, low income and water access — [same](https://pmc.ncbi.nlm.nih.gov/articles/PMC5409558/)

**Other Indian city HVIs (PCA-dominated, ward scale)**
- Jodhpur: two-step PCA of 11 socio-demographic and environmental indicators over 80 wards (25 high, 35 moderate, 20 low) — [Jodhpur HVI, PMC13184487](https://pmc.ncbi.nlm.nih.gov/articles/PMC13184487/)
- Madurai: a ward composite HVI with PCA weights (some studies combine PCA with AHP) — [Madurai, Sustainable Cities and Society](https://www.sciencedirect.com/science/article/abs/pii/S221067072300728X)
- Mumbai: an impact-based heat warning framework with PCA on ward census variables. 20.8 % of wards are "High" vulnerability — [Sci. Rep. 2026](https://www.nature.com/articles/s41598-026-38639-9)
- Delhi: intra-urban heat stress risk combining PCA-derived socio-economic vulnerability and exposure indices with WRF-UCM UTCI at 333 m — [Building and Environment 2024](https://www.sciencedirect.com/science/article/abs/pii/S036013232400739X)
- A review of Indian urban HVIs notes that additive overlay, weighted overlay and PCA are all used and that methods are "diverse and fragmented" — [JANS review](https://journals.ansfoundation.org/index.php/jans/article/download/5039/2593/13663)
- A 37-city Indian heat health hazard index ranks Chennai and Mumbai joint highest (0.66). It uses LST, solar radiation, population density and green cover, at city scale only — [World Development Sustainability, Dec 2024](https://doaj.org/article/fabc06e8d0f74954995e6d89bac7b06f)

**OASIS 1.0 (github.com/helios0007/HVRA, Barcelona), 12 factors**
- **Social block, 0.40 in total:**

  | Factor | Weight | Scoring | Data source |
  |---|---|---|---|
  | Population 65+ | 0.15 | Section share / 25 % cap | Idescat |
  | Inverse household income | 0.10 | Bands; high below 14k EUR, low above 23k EUR per capita | Renda 2022 |
  | Social isolation | 0.07 | Single-person households | Census 2021 |
  | No air conditioning | 0.05 | Share of dwellings without cooling | Census 2021 |
  | Disability | 0.03 | 8 % city constant, which does not differentiate buildings | INE EDAD |

  Source: [HVRA repo README](https://github.com/helios0007/HVRA)
- Building block, 0.35: construction era 0.15, roof type 0.10, street canyon H/W 0.05, green proximity 0.05. Thermal block, 0.25: LST 0.15, UHI delta 0.05, inverse NDVI 0.05. All factors are scored 0-1 with 1 meaning most vulnerable — [HVRA repo](https://github.com/helios0007/HVRA)

### Inferences
- Indicators that recur across the Chennai-relevant studies (TN/ICLEI, CEEW, Azhar 2017) are elderly share, young children, chronic illness (NCD), slum or kutcha housing, sex ratio / women, literacy, and outdoor or marginal work. Electricity access stands in for the ability to run fans or ACs. These form the defensible core for an Indian social block.
- For a resettlement-housing building index, the social block could map as below, keeping five factors like OASIS 1.0. The suggested weights are an adaptation of OASIS 1.0 ordering and CEEW's AHP relative magnitudes, not a published set.

  | Factor | Suggested weight | Note |
  |---|---|---|
  | 65+ (or 60+, the Indian census convention) | ≈0.12 | |
  | Under-5 | ≈0.06 | |
  | Chronic illness / NCD | ≈0.08 | Tamil Nadu NCD burden is high per CEEW |
  | Low income / informal or outdoor work | ≈0.08 | |
  | Living alone / elderly alone | ≈0.03 | |
  | No cooling (fan or cooler) or unreliable power | ≈0.03 | Arguably belongs in the building or thermal block, since OASIS simulates fans and power cuts |

- Slum share and population density are ward-level, not household-level, so for a single resettlement block they would be near-constant (the same problem as OASIS 1.0's disability constant).

### Gaps
- No Chennai-specific HVI by IIT Madras, Anna University or Care Earth with published weights was found. An Anna University climate report flags GCC as high hazard and exposure, but it was not opened: [annauniv.edu report](https://www.annauniv.edu/cccdm/reports/csreports/cssuh.pdf).
- The GCC / Chennai Heat Action Plan's indicator set was not found. NDMA's heat-action-plan guidance on vulnerability mapping was not retrieved.
- No HVIs were retrieved for Hyderabad, Bhubaneswar, Surat or Kolkata. A CSE Kolkata ward vulnerability assessment exists but was not opened: [CSE Kolkata](https://cdn.cseindia.org/attachments/0.91719500_1772510583_kolkata-va.pdf).
- The ward-level raw values behind the TN/ICLEI index are not published in the guideline.

## 2. International standard approaches and evidence for each social factor

### Takeaway
The PCA approach (Reid et al. 2009, replicated in Azhar 2017 for India) is the de facto standard, alongside the IPCC exposure-sensitivity-adaptive capacity framing used by both TN/ICLEI and CEEW. The best-supported individual social risk factors are older age, living alone or social isolation, lack of air conditioning, chronic illness and low education or income. Indian mortality evidence for age and gender is weaker and mixed.

### Cited Findings
- Conlon et al. 2020 (EHP, Detroit) followed Reid et al. 2009. The input variables included over 65, living alone, over 65 *and* living alone, less than high-school education, and land cover. The first PCA factor was "age/isolation" (loadings: over 65 0.76, living alone 0.91) — [Conlon et al. 2020, EHP 10.1289/EHP4030](https://escholarship.org/content/qt2zb3q1g4/qt2zb3q1g4.pdf)
- The same paper cites the literature for risk factors: older age, living alone and access to transportation (Semenza et al. 1996), and air-conditioning prevalence (O'Neill et al. 2005) — [Conlon et al. 2020](https://escholarship.org/content/qt2zb3q1g4/qt2zb3q1g4.pdf)
- Reid et al. 2009 called for local validation with health data, and a 2012 follow-up tested the HVI against hospitalisations and deaths on hot days — [PRISMA review, Energies 2022](https://www.mdpi.com/1996-1073/15/19/6998); [Bao et al. 2015 review, IJERPH](https://www.mdpi.com/1660-4601/12/7/7220)
- Wolf & McGregor 2013 (London) built an HVI and tested whether it predicted above-average mortality and ambulance call-outs during heatwaves, using skill scores on that binary outcome — [Durham repository](https://durham-repository.worktribe.com/OutputFile/1434949)
- **India, age:** across Indian studies, the heat effect on mortality was greatest in people over 64 — [Heat Stress in India: A Review, PMRR 2024](https://journals.lww.com/pmrr/fulltext/2024/01030/heat_stress_in_india__a_review.6.aspx)
- **India, gender (Ahmedabad May 2010, Azhar et al. 2014):**
  - Excess deaths were 705 for women and 639 for men. Heatwave-week ratios were 2.44 for women and 1.89 for men.
  - The authors call female excess "significantly more" in one place but say gender "differences were insignificant" in the limitations, so the evidence is inconsistent.
  - No age stratification was possible.
  - Source: [Azhar et al. 2014, PLoS One, PMC3954798](https://pmc.ncbi.nlm.nih.gov/articles/PMC3954798/)
- **India, Chennai:** a multi-city study (Delhi, Varanasi, Chennai) found all-cause mortality about 8.0 % higher on "sweltering" days in Chennai, with a 3-6 day lag — [IIT Delhi, EST 2023](https://web.iitd.ac.in/~sagnik/EST2023b.pdf)
- **Women in Chennai:** a qualitative piece based on interviews with 35 women links heat, lost income, water scarcity and domestic violence in poorer Chennai neighbourhoods — [The News Minute](https://www.thenewsminute.com/amp/story/tamil-nadu/heat-lost-income-and-violence-how-chennai-women-are-bearing-the-cost-of-a-hotter-city-2). This is journalism, not epidemiology.
- **Rationales in CEEW 2025:**
  - Outdoor labour: prolonged exposure.
  - SC/ST: socio-economic disadvantage and limited access to protective measures.
  - Low sex ratio: pregnant and elderly women face higher risk.
  - NCDs: less resilience.
  - Disability: reduced mobility.
  - Temporary housing: a proxy for slums.
  - Literacy: awareness.
  - Electricity: enables cooling appliances.
  - Source: [CEEW 2025, Table 5](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)

### Inferences
- For Chennai resettlement housing, "no AC" is near-universal and so has low discriminating power. Fan use during power cuts, and electricity reliability, are more relevant. OASIS already models these physically.
- Living alone or elderly living alone is the strongest Western predictor, but Indian evidence for it is thin. It deserves a modest weight.

### Gaps
- The full texts of Reid 2009, Cutter's SoVI and Harlan et al. were not retrieved this session. Reid 2009's exact factor structure (recalled as 10 variables and 4 factors explaining about 75 % of variance, summed with equal weight) is **unverified here**.
- No Indian study was found with quantitative relative risks for living alone, disability or literacy.

## 3. Weighting choices: equal, PCA, AHP or epidemiological

### Takeaway
All three Indian precedents use different weighting: TN/ICLEI uses equal weights, CEEW uses AHP with 12 experts, and Azhar 2017 uses an unweighted PCA sum. Validation studies show PCA HVIs are sensitive to inputs and scale. For a thesis, the most defensible route is an a priori expert or literature-based weighting (AHP-like, anchored to CEEW's published Indian AHP magnitudes), plus a sensitivity analysis against equal weights. PCA needs many spatial units, which a single building does not provide.

### Cited Findings
- CEEW: AHP over 12 experts, geometric-mean aggregation, consistency ratio below 0.1 — [CEEW 2025](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- TN/ICLEI: equal weights across hazard, exposure and vulnerability — [TN guidelines](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- Azhar 2017: PCA, with no weights on variables and an unweighted sum of factors — [PMC5409558](https://pmc.ncbi.nlm.nih.gov/articles/PMC5409558/)
- Conlon 2020 compared PCA approaches:
  - **Unsupervised** PCA (Reid-style, a priori variables): "Unsupervised HVI values were not associated with extreme heat mortality for either tracts or block groups."
  - **Supervised** PCA (only variables correlated with heat mortality, p < 0.20) explained 62 % of variance and was positively associated with the share of deaths on extreme-heat days at tract level, but could not be applied at block-group level.
  - Conclusion: "HVIs calculated using PCA are sensitive to input data and scale."
  - Source: [Conlon et al. 2020](https://escholarship.org/content/qt2zb3q1g4/qt2zb3q1g4.pdf)
- Epidemiological weighting: Fu et al. 2018 (published in **PLOS Medicine, not Lancet Planetary Health**; Million Death Study 2001-2013, case-crossover with DLNM) found extreme heat carries the highest relative risk per day but moderate cold causes more deaths. Its exposure data was coarse in spatial resolution. Age-specific RRs suitable as weights were not extracted — [Fu et al. 2018, PMC6057641](https://pmc.ncbi.nlm.nih.gov/articles/PMC6057641); [LSHTM](https://researchonline.lshtm.ac.uk/4648673)

### Inferences
- PCA is unsuitable for weighting a building-scale index with few units. It would also re-derive weights per dataset, which is not stable.
- A defensible thesis approach has three steps:
  1. Choose indicators from Indian precedents (sections 1-2).
  2. Set weights by literature or AHP, citing CEEW's relative weights, under which elderly (11), under-5 (12) and NCD (12) are about 1.5-2 times outdoor work (7), SC (7) or disability (5).
  3. Report rank stability under equal weights and ±50 % perturbations (Monte Carlo).
- Epidemiological RR weights would be ideal, but no Indian age-, sex- or comorbidity-specific heat RRs were found in a usable form.

### Gaps
- No Indian per-°C relative risks by age group or comorbidity were retrieved. The Fu 2018 and Indian multi-city papers were not read in full.

## 4. Normalisation, aggregation and validation

### Takeaway
Indian practice is min-max (0-1, reversed for inverse indicators), as in TN/ICLEI, CEEW and OASIS 1.0, or z-scores before PCA (Azhar 2017). Aggregation is additive within components. CEEW multiplies the components (geometric-style), while TN/ICLEI and OASIS 1.0 add them with weights. Validation against health outcomes is rare in India and weak internationally.

### Cited Findings
- Min-max with direct or inverse orientation, then weighted sum, then the product of sub-components, then min-max rescaling, then natural-breaks classes — [CEEW 2025, sec. 2.5](https://www.ceew.in/sites/default/files/ceew-madrehow-extreme-heat-is-impacting-india.pdf)
- TN/ICLEI: min-max 0-1 "based on the functional relationship between each indicator and vulnerability", then equal-weight combination — [TN guidelines](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
- Azhar 2017: z-scores, PCA, unweighted factor sum, SD-band classes — [PMC5409558](https://pmc.ncbi.nlm.nih.gov/articles/PMC5409558/)
- OASIS 1.0: capped linear or banded 0-1 scoring per factor (for example 65+ share / 25 % cap), then a weighted sum — [HVRA](https://github.com/helios0007/HVRA)
- Validation reviews:
  - Most studies show some increase in adverse health outcomes with a higher HVI, but the relationship "varied and was not strong". One tract-level analysis found R² of only 0.03 against heat mortality.
  - Mortality is the most frequently used validation outcome.
  - Sources: [Bao et al. 2015 review](https://www.mdpi.com/1660-4601/12/7/7220); [PRISMA review 2022](https://www.mdpi.com/1996-1073/15/19/6998). The R² figure comes from a search snippet and was not read in full.
- Ahmedabad 2010 heatwave (the basis of the Ahmedabad HAP):
  - 1,344 excess deaths in May 2010 (+43.1 %), and 800 excess deaths in 19-25 May.
  - RR 2.12 (95 % CI 2.03-2.21) against the same dates in 2009/2011.
  - Threshold at about 43 °C Tmax / 36 °C Tmean.
  - Source: [Azhar et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3954798/)
- A follow-up evaluated the Ahmedabad HAP's effect on all-cause mortality (2014-15 against 2007-10) — [Hess et al. 2018, PMC6236972](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6236972/)

### Inferences
- For OASIS, keep min-max or capped-linear 0-1 scoring with fixed, documented anchors (as in OASIS 1.0), not dataset-relative min-max. A building score should not change when other buildings are added.
- Additive aggregation keeps the 35/40/25 split interpretable. A geometric (CEEW-style) aggregation could be offered as a sensitivity check, because it penalises co-occurring high exposure and high vulnerability.
- Validation could be indirect: correlate the social block with ward-level outcomes if 108 or EMRI heat-call data can be obtained.

### Gaps
- No published analysis of Tamil Nadu 108 (EMRI / GVK EMRI) heat-related ambulance calls was found, and no Ahmedabad EMRI-based HVI validation was retrieved. Both would need direct data requests.
- No Indian HVI validated against mortality or morbidity was found in this session.
