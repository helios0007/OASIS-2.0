# Social / demographic data for heat vulnerability in Chennai (Kannagi Nagar / Sengulam / Perumbakkam / Semmenchery)

Research date: 22 Nov 2026. Session limits: data.opencity.in and data.humdata.org sit behind Cloudflare / return HTTP 403 to automated fetches, so file lists on those portals were confirmed only from search-result titles and snippets, not opened. rchiips.org failed TLS verification. WorldPop directory listings and the TN Urban Cooling Guidelines PDF were opened and read directly.

## 1. Census of India 2011: ward PCA, houselisting (HH/HL) tables, slum PCA, ward boundaries, Census 2027 status

### Takeaway
Ward and enumeration-block Census 2011 data for Chennai is downloadable as CSV from OpenCity. It covers the **old 155-ward Chennai Municipal Corporation**, though, and **all four study colonies lie in the 2011 expansion area** (the Sholinganallur side, then in Kancheepuram district). For them the Census 2011 unit is the village or census town (e.g. Perumbakkam village 629375), not a GCC ward. Census 2027 houselisting ran from April to September 2026 and population enumeration is due in February 2027, so no newer census data will be published before 2027–28.

### Cited Findings
- OpenCity has the dataset "Data from 2011 census for Chennai" (https://data.opencity.in/dataset/chennai-census-2011-data). Its resource "Chennai - Ward-wise Census Data - 2011" covers ward **and enumeration block** data for the **155 wards**. The licence is Public Domain, the format CSV, and it was last updated 25 Nov 2025. The same dataset holds "Housing and Houselisting Data - 2011" and "Chennai - ST Households Amenities and Assets 2011". — [OpenCity dataset](https://data.opencity.in/dataset/chennai-census-2011-data); [Ward-wise resource](https://data.opencity.in/dataset/chennai-census-2011-data/resource/14e58af6-7ed9-4445-bb47-acc931364c12); [Housing & Houselisting resource](https://data.opencity.in/dataset/chennai-census-2011-data/resource/7dee8eaa-e4d8-44af-a5de-4b8e96da0c95); [ST amenities & assets](https://data.opencity.in/dataset/chennai-census-2011-data/resource/3c3d42b0-e549-42d1-847e-a6a1e24cf166)
- The official Census NADA catalogue lists Chennai (M Corp.) wards with location codes, e.g. Ward 6 = `33 / 02 / 0000 / 40201000 / 6` (state 33, district 02, town 40201000). These codes can be used to join PCA rows to boundaries. — [censusindia.gov.in NADA catalog 20594](https://censusindia.gov.in/nada/index.php/catalog/20594)
- NADA also publishes "PCA TV: Primary census abstract at town, village and ward level" tables per district. A Puducherry/Karaikal example was confirmed; a Chennai entry was not confirmed. — [NADA catalog 6828](https://censusindia.gov.in/nada/index.php/catalog/6828)
- A NADA catalogue entry has a ward-number field alongside household counts of assets (radio, television, computer/laptop, telephone, bicycle, scooter, car). That is the houselisting amenities and assets layout at ward level. I did not confirm that this particular entry is for Tamil Nadu. — [NADA catalog 9297](https://censusindia.gov.in/nada/index.php/catalog/9297)
- HL-series tables (e.g. HL-02 B, wall material) are published at state and district level and list towns such as Avadi and Ambattur. — [NADA catalog 7980](https://censusindia.gov.in/nada/index.php/catalog/7980)
- District Census Handbooks (DCHB) Part B give village- and town-wise PCA plus amenities at the lowest administrative unit (Ramanathapuram example, PDF). The Chennai and Kancheepuram DCHBs follow the same format. — [DCHB Ramanathapuram Part B](https://new.census.gov.in/nada/index.php/catalog/1139/download/3570/DH_2011_3325_PART_B_DCHB_RAMANATHAPURAM.pdf); a Chennai DCHB PDF is mirrored on Zenodo: [CHENNAI_DC.pdf](https://zenodo.org/records/10634674/files/CHENNAI_DC.pdf)
- The Tamil Nadu Rural Development dept hosts the Census 2011 Kancheepuram district PDF, the district that contained Perumbakkam, Semmenchery and Okkiyam Thoraipakkam in 2011. — [tnrd.tn.gov.in 01-Kancheepuram.pdf](https://www.tnrd.tn.gov.in/databases/census_of_india_2011TN/pdf/01-Kancheepuram.pdf)
- Dataful offers Census 2011 PCA for Tamil Nadu at district, sub-district, town, village and **ward** level (last updated Feb 2023). — [Dataful dataset 282](https://dataful.in/datasets/282)
- Perumbakkam (Census 2011 village code 629375, Chennai area, St Thomas Mount / Thomas Malai block): 18,890 persons (9,491 M / 9,399 F) in 4,739 households, literacy 76.70 %. This is a secondary aggregator; check it against the official PCA. — [census2011.co.in Perumbakkam 629375](https://www.census2011.co.in/data/village/629375-perumbakkam-tamil-nadu.html); [villageinfo.org](https://villageinfo.org/village/629375)
- Chennai city total in 2011: 4,646,732 (secondary site). — [census2011.co.in Chennai](https://census2011.co.in/data/town/803339-chennai-tamil-nadu.html)
- Ward boundaries:
  - OpenCity has "Chennai GCC Ward Map - 2022" (200 wards, public domain) and per-ward "Area Sabha" maps (e.g. ward 200). The file format (shapefile, KML or PDF) was not confirmed. — [GCC Ward Map 2022](https://data.opencity.in/dataset/gcc-ward-information/resource/chennai-gcc-ward-map---2022); [Area Sabha map ward 200](https://data.opencity.in/dataset/chennai-ward-area-sabha-maps/resource/area-sabha-map-for-ward-200)
  - CivicDataLab CKAN: "Greater Chennai Corporation wards info". — [ndp.ckan.civicdatalab.in](https://ndp.ckan.civicdatalab.in/dataset/greater-chennai-corporation-wards-info)
  - GitHub mickeykedia/India-Maps holds Chennai ward geojson (vintage not stated). — [GitHub](https://github.com/mickeykedia/India-Maps)
  - GitHub suhairkilliyath/municipal_spatial_data. — [GitHub](https://github.com/suhairkilliyath/municipal_spatial_data)
  - Kaggle / Tumidata "chennaimapshapefiles". — [Tumidata](https://hub.tumidata.org/dataset/chennaimapshapefiles_chennai)
  - Princeton/NYU GeoData has Chennai ward boundaries **linked to PCA 2011**, but access is restricted. — [geo.nyu.edu princeton-3r074z39h](https://geo.nyu.edu/catalog/princeton-3r074z39h)
  - A Datameet thread found no shapefile of the pre-2011 boundaries. — [Datameet group](https://groups.google.com/g/datameet/c/GvLBHR2QIiA)
- Kannagi Nagar has a "Corporation Ward 196 Office" in Oggiam Thoraipakkam, Sholinganallur sub-district, PIN 600097. This comes from an aggregator, not GCC. — [publicservicesmap.in](https://publicservicesmap.in/aadhaar/centre/corporation-ward-office-kannagi-nagar--tactv)
- Census 2027:
  - Phase I (houselisting) ran 1 April – 30 September 2026, with each state choosing a 30-day window. Phase II (population enumeration) is due in February 2027 with reference date 00:00 h, 1 March 2027. It is the first digital census and includes caste enumeration. — [Business Standard](https://www.business-standard.com/india-news/census-2027-centre-notifies-first-phase-house-listing-april-1-126010701331_1.html); [PIB doc Apr 2026](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/apr/doc2026425856601.pdf); [The Wire](https://thewire.in/government/census-to-be-conducted-in-two-phases-starting-from-april-2026-and-ending-in-february-2027-says-govt)
  - Wikipedia gives 9–28 Feb 2027 for enumeration; that window is unconfirmed by official notification. — [Wikipedia 2027 census](https://en.wikipedia.org/wiki/2027_census_of_India)

### Inferences
- The 155-ward Census 2011 file predates the 2011 GCC expansion to 200 wards. The study colonies (Kannagi Nagar ≈ ward 196, and Semmenchery, both in the Sholinganallur zone) were enumerated in 2011 as Kancheepuram-district villages or census towns (Okkiyam Thoraipakkam, Semmenchery, Perumbakkam). Their PCA must therefore come from the **Kancheepuram DCHB / PCA village-town tables**, not the Chennai ward file.
- Perumbakkam TNUHDB tenements (approx. 20,000+ units, occupied after 2015–2017 eviction waves) did not exist in 2011. Census 2011 for Perumbakkam village (18,890 people) therefore **does not describe the resettled population**. Kannagi Nagar (built in the 2000s) is partly captured.
- The enumeration-block level in the OpenCity file is the finest official unit available. It covers only the old city core, which helps for comparison with origin slums (many Kannagi Nagar residents were evicted from core-city riverbank slums).
- Practical join: PCA column `TOT_P`, `P_06`, `P_SC`, `P_ST`, `P_LIT`, `TOT_WORK_P`, `MAINWORK_P`, `MARGWORK_P`, `NON_WORK_P`, `TOT_M/F` (standard PCA schema) → ward polygon → building via Google Open Buildings area weighting.
- Census 2027 Phase I houselisting data (housing condition, assets, possibly AC/cooler) might be released in 2027–28 and would be the first post-2011 refresh. Plan the tool's data loader to swap sources.

### Gaps
- I could not open the OpenCity resources (Cloudflare 403), so the exact column list of the ward-wise CSV and whether it includes 0–6 population, SC/ST, literacy and workers are unverified. The standard PCA schema suggests it does.
- I did not find a Chennai-specific **Slum PCA (2011)** download. Census 2011 published slum PCA for statutory towns, which would cover Chennai M Corp, but I did not locate the URL.
- Age tables C-13/C-14 by town (single-year age / 5-year age groups for Chennai UA) were not located in this session. They are expected in NADA under "C-13".
- Census 2011 disability tables (C-20 series) by town were not searched.
- Whether HH-series asset tables include "fan" or "cooler": I found no source. From memory, Census 2011 asset questions cover radio, TV, computer, telephone/mobile, bicycle, scooter, car, but **not fans or ACs**. Verify against the HH-14 questionnaire.
- I did not get an official GCC source confirming ward numbers for Kannagi Nagar (196 from an aggregator), Semmenchery, or Sengulam Colony. Perumbakkam TNUHDB is believed to sit outside GCC limits (Chengalpattu district, Perumbakkam panchayat), but this was not verified.

## 2. NFHS-5 (2019–21) district factsheets: Chennai / Chengalpattu

### Takeaway
NFHS-5 district factsheets exist for Chennai and are on data.gov.in (all-India district factsheet table) and in the Tamil Nadu state compendium PDF. Chengalpattu was carved out of Kancheepuram in 2019, so whether NFHS-5 reports Chengalpattu or still Kancheepuram is unconfirmed. The spatial unit is the district, too coarse for a ward score but usable as a prior for chronic-disease prevalence.

### Cited Findings
- data.gov.in resource "India districts factsheets – National Family Health Survey NFHS-5 2019-2021" (CSV / API, all districts). — [data.gov.in](https://www.data.gov.in/resource/india-districts-factsheets-national-family-health-survey-nfhs-5-2019-2021)
- A Tamil Nadu NFHS-5 state factsheet PDF (OpenCity mirror) lists Chennai as district 2, starting on page 13. — [tamil_nadu-nhfs.pdf (OpenCity)](https://data.opencity.in/dataset/530ee93a-d24c-43df-b90b-272a067d5a4e/resource/994c9ee4-803c-4891-8897-ab4db4a445ff/download/tamil_nadu-nhfs.pdf)
- The official district factsheet index is at rchiips.org (`districtfactsheet_NFHS-5.shtml`), but its TLS certificate failed verification in this session. — [rchiips.org NFHS-5](https://rchiips.org/NFHS/factsheet_NFHS-5.shtml); [rchiips nfhs5](https://www.rchiips.org/nfhs5.shtml)
- NFHS-5 Tamil Nadu state report (DHS mirror). — [FR374_TamilNadu.pdf](https://dhsprogram.com/pubs/pdf/FR374/FR374_TamilNadu.pdf); [Phase-II compendium](https://dhsprogram.com/pubs/pdf/OF43/NFHS-5_India_and_State_Factsheet_Compendium_Phase-II.pdf)
- A Mendeley Data "NFHS 5 district wise data" set is available (tabulated CSV). — [Mendeley t3s358sfzg](https://data.mendeley.com/datasets/t3s358sfzg)
- The Harvard Geographic Insights user guide covers NFHS-5 estimates at sub-district / parliamentary constituency level. — [Harvard GI](https://geographicinsights.iq.harvard.edu/resource/userguideandtechnicalnotesfeb72022pdf)

### Inferences
- Indicators useful for the heat score from the standard NFHS-5 district factsheet: % elevated blood pressure (men and women 15+), % high blood sugar, anaemia (women, children), BMI (under- and overweight), households with health insurance, households with electricity, clean cooking fuel, improved sanitation. These are applied as district-wide multipliers, not ward-level values.
- For Perumbakkam, Semmenchery and Kannagi Nagar the relevant district is probably Chennai (Kannagi Nagar, Semmenchery inside GCC) or Kancheepuram/Chengalpattu (Perumbakkam).

### Gaps
- I could not confirm whether NFHS-5 has a separate Chengalpattu factsheet.
- No NFHS-5 indicator values were extracted. The writer should not quote numbers without opening the PDF.
- NFHS-6 (2023–24) district factsheets: status not checked in this session.

## 3. Gridded population: WorldPop 100 m age/sex, Meta HRSL (30 m) demographic layers, GHSL, building allocation

### Takeaway
WorldPop R2025A gives **constrained 100 m age/sex rasters for India for 2015–2030**, including 2024 and projected 2027, with 5-year bands up to 90+. This is the best current proxy for elderly (65+) and under-5 counts per 100 m cell, and it can be dasymetrically pushed to buildings. Meta/HDX high-resolution maps (~30 m) have elderly 60+, children under 5, women 15–49 layers, but India's files date from 2021.

### Cited Findings
- WorldPop R2025A India 2024 100 m directory: `constrained/` (62 GeoTIFFs) and `constrained_U18/`, plus zips `ind_agesex_structures_2024_CN_100m_R2025A_v1.zip` (42 GB) and `ind_under_age_18_2024_CN_100m_R2025A_v1.zip` (2.0 GB). — [data.worldpop.org 2024/IND/100m](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2024/IND/v1/100m)
- File naming is `ind_{f|m|t}_{age}_2024_CN_100m_R2025A_v1.tif`, with ages 00, 01, 05 … 90 in 5-year steps (20 per sex series) plus `ind_T_F` / `ind_T_M` totals. Each national file is about 730–740 MB (e.g. `ind_t_65_…` for age 65–69, `ind_f_00_…` for age <1). — [constrained folder listing](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2024/IND/v1/100m/constrained/)
- The same R2025A tree has 2020, 2023 and 2027 folders. For 2020, `constrained_U18` (e.g. `ind_F_Under_18_2020_CN_100m_R2025A_v1.tif`, about 720 MB). — [2020 U18](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/IND/v1/100m/constrained_U18); [2027 folder](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2027/IND/v1/100m); [2023 folder](https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2023/IND/v1/100m)
- The older WorldPop 2020 India age/sex (UN-adjusted, constrained) is at hub.worldpop.org. — [hub summary id=50436](https://hub.worldpop.org/geodata/summary?id=50436); [listing id=87](https://hub.worldpop.org/geodata/listing?id=87)
- Google Earth Engine: `WorldPop/GP/100m/pop_age_sex_cons_unadj` (2020) avoids downloading national files. — [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/WorldPop_GP_100m_pop_age_sex_cons_unadj)
- Meta (Data for Good) High Resolution Population Density Maps:
  - About 30 m (1 arc-second) resolution, GeoTIFF and CSV (lat, lon, population), layers for children 0–5 and elderly 60+, among others. — [Meta HRSL documentation](https://ai.meta.com/ai-for-good/docs/high-resolution-population-density-maps-demographic-estimates-documentation/); [methodology](https://ai.meta.com/ai-for-good/docs/methodology-high-resolution-population-density-maps/)
  - HDX "Pakistan & India: High Resolution Population Density Maps" was added March 2021 and modified August 2021. — [HDX](https://data.humdata.org/dataset/pakistan-india_all-files-high-resolution-population-density-maps)
  - Also on AWS Open Data. — [AWS marketplace](https://aws.amazon.com/marketplace/pp/prodview-jf2hjpr2mrj4m)
  - India AIKosh hosts a training dataset. — [AIKosh](https://aikosh.indiaai.gov.in/home/datasets/details/high_resolution_population_density_maps_training_dataset.html)

### Inferences
- Recommended layer for the tool: WorldPop R2025A **2024 (or 2027 projected) constrained 100 m**. Elderly 65+ = sum of `t_65` … `t_90`; under-5 = `t_00` + `t_01`. Clip the national 730 MB GeoTIFF with a Chennai bbox through GDAL VSI /vsicurl/ or windowed rasterio reads to avoid the 42 GB zip.
- The age split in WorldPop India comes from Census 2011 age proportions scaled to UN projections. The **elderly share is therefore not locally observed** in resettlement colonies; it carries the 2011 subdistrict age structure.
- Building allocation: divide each 100 m cell's population by the building footprint area × floors inside it, using Google Open Buildings 2.5D heights (already used in `oasis/urban_heights.py`). TNUHDB blocks are uniform (G+7 / G+11 / ~26–30 m² flats), so a flat-count method (flats × household size 4–4.5) is likely more accurate than WorldPop there.

### Gaps
- I did not verify the exact names of the HDX India demographic files, or whether the elderly, under-5 and women layers exist for India specifically (HDX blocked fetches). Meta notes that some territories lack coverage.
- GHSL (GHS-POP R2023A, 100 m, 2020/2025/2030 epochs) was not checked in this session. It is a known JRC product with total population only, no age data.
- Google Open Buildings v3 (polygons with confidence) and Open Buildings 2.5D Temporal (heights 2016–2023) are already integrated in this project. I did not re-verify their URLs here.

## 4. TNUHDB resettlement colony surveys (Kannagi Nagar, Semmenchery, Perumbakkam, Sengulam)

### Takeaway
No public microdata exist. The usable evidence is PDF reports with summary statistics from IRCDUC, HLRN and Transparent Chennai, hosted mainly on OpenCity and hlrn.org.in. They give livelihood loss, commute and child-service figures, not per-household elderly or disability counts. TNUHDB enumeration and PMAY beneficiary lists are not openly downloadable.

### Cited Findings
- HLRN (2014) "Kannagi Nagar" report: about 80 % of respondents lost their employment immediately after relocation because of the distance to their workplaces. — [HLRN Kannagi_Nagar_Report_2.pdf](https://hlrn.org.in/documents/Kannagi_Nagar_Report_2.pdf)
- HLRN "Deluge to Displacement" (post-2015 flood evictions to Perumbakkam and other sites). — [HLRN Deluge_to_Displacement_Chennai.pdf](https://hlrn.org.in/documents/Deluge_to_Displacement_Chennai.pdf)
- "Resettled in the paths of floods" (Transparent Chennai / IRCDUC, PDF on OpenCity). — [OpenCity PDF](https://data.opencity.in/dataset/2c6c91d5-f616-425b-a7ba-1f96e7d0cbe1/resource/0d13a377-c100-446a-9553-d6a076b5b723/download/resettled-in-the-paths-of-floods-final.pdf)
- IRCDUC study (Feb 2021) of Perumbakkam: 48 % of resettled families faced long commutes to work. Women reported that nearby households refused to employ women from Perumbakkam because of the stigma attached to the site. The 2022 "Life on the margins" assessment covered Kannagi Nagar, Semmenchery and Perumbakkam and reported that residents were denied nearby jobs. — [Citizen Matters](https://citizenmatters.in/chennai-resettlement-colonies-ircduc-perumbakkam-semmenchery-study-39031)
- IRCDUC 2018 "Assessment report on access to services for children in relocation settlements" (Perumbakkam, Navalur, Gudapakkam). It surveyed 200 children, 46 % of them in Perumbakkam. — [OpenCity resource](https://data.opencity.in/dataset/assessment-report-on-access-to-services-for-children-in-relocation-settlements-by-ircduc/resource/84b62274-8fe2-4de3-a654-e5890adcec94/proxy)
- IRCDUC research (2024): 31.4 % of families (19,817 families, about 79,000 people) were evicted between 2015 and 2023. Its work covered nine sites, with Kannagi Nagar and Ezhil Nagar added in 2024. — [DT Next](https://www.dtnext.in/news/chennai/languishing-resettlement-sites-of-kannagi-nagar-semmenchery-perumbakkam-need-more-than-a-facelift-789914)
- DT Next (2022): "Resettled urban poor face grave issues". — [DT Next 2022](https://www.dtnext.in/city/2022/02/03/resettled-urban-poor-face-grave-issues)

### Inferences
- For a per-building score in the colonies, the realistic route is: tenement count per block (TNUHDB / Google Open Buildings) × household size (Census 2011 Kancheepuram urban average, or survey-reported). Add colony-wide flags from the IRCDUC/HLRN reports (high share of informal outdoor workers, long commutes, poor health access) as constant multipliers.
- The livelihood figures (80 % job loss, 48 % long commute) support treating resettlement colonies as a high "sensitivity / low adaptive capacity" class irrespective of the Census data.

### Gaps
- I found no published table of elderly, disabled or living-alone residents for Kannagi Nagar, Semmenchery, Perumbakkam or Sengulam.
- I found no TNUHDB enumeration or allotment dataset, and no PMAY-U beneficiary list at colony level, open for download.
- IIT Madras and MIDS studies on these colonies were not located in this session.
- I found no data on Sengulam Colony specifically.

## 5. Other: Chennai heat-risk mapping, disability, elderly living alone, health facilities, SECC

### Takeaway
The only published **ward-level heat risk index for all 200 GCC wards** is in ICLEI South Asia's Tamil Nadu Urban Cooling Guidelines (TNGCC, Feb 2026). It lists ward numbers per category and its indicators, sourced from "Municipal Corporation data". The far-south wards (193, 194, 198, 199, 200, likely around Semmenchery / Kannagi Nagar) rank **very high vulnerability** but **very low overall heat risk**, because hazard (LST) and exposure (density) are low there.

### Cited Findings
- TNGCC / ICLEI South Asia, "Urban Heat Island Assessment and Strategic Guidelines for Urban Cooling in Tamil Nadu" (Feb 2026, 124 pp. PDF). It gives a ward-level heat risk index for GCC (200 wards), Coimbatore, Tiruchirappalli and Tirunelveli, using the IPCC Hazard–Exposure–Vulnerability framework. — [TNGCC PDF](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf); [ICLEI news](https://southasia.iclei.org/news/institutionalising-urban-cooling-in-tamil-nadu-policy-framework-and-strategic-guidelines-for-heat-resilient-urban-development/)
  - Indicators (Table 1):
    - Hazard: LST (Landsat 8).
    - Exposure: population density, % built-up area, building density.
    - Vulnerability, adaptive capacity (inverse): parks per km², NDVI, road access, AWS per km², health centres per km², access to water sources.
    - Vulnerability, sensitivity (direct): share of population under 6, share over 60, share with chronic health conditions, total slum population, sex ratio.
    - Most data come from "Municipal Corporation data". Method: min–max normalisation, equal weights; the report prints "Risk score = 3/(H*E*V)", which is likely a typo for a harmonic or geometric combination. — [TNGCC PDF pp. 29–32](https://www.tngcc.tn.gov.in/wp-content/uploads/2026/02/TN-Urban-cooling-guidelines_ICLEISA-3_comp.pdf)
  - Very high vulnerability wards (Table 10): 21, 22, 23, 57, 60, 114, 159, 172, 183, 193, 194, 198, 199, 200. Wards 192, 195, 196, 197 are "High". — same source, p. 43
  - Very low heat risk index (Table 11): 197, 16, 200, 189, 174, 198, 17, 199, 15, 159, 192. Wards 193 and 196 are "Low"; 194 and 195 are "Medium". 50 wards (25 %) are very high risk, holding 30 % of GCC population on 12 % of its area. — same source, p. 47
  - Very high risk target wards for cool roofs: 73, 75, 44 (LST > 31 °C, NDVI about 0.12, slum concentration). — same source, p. 50
- CHAITRA (City Heat Action Intelligence and Risk Atlas, UC Berkeley IECC): a ward-level Google Earth Engine tool using public satellite data, population estimates and land cover. It has 7 layers, including population heat risk, dense/vulnerable housing and a composite risk index. — [IECC CHAITRA](https://iecc.gspp.berkeley.edu/resources/heat-action-planning-chaitra/)
- CEEW district heat-risk study: 35 indicators (hazard, exposure, vulnerability) using NFHS 2019–21 and Census 2011. — [CEEW](https://www.ceew.in/publications/mapping-climate-risks-and-impacts-of-extreme-heatwave-disaster-in-indian-districts)
- CPR review: only 2 of 37 Indian heat action plans include a vulnerability assessment. — summarised in [CEEW blog](https://www.ceew.in/blogs/scientific-heat-action-plans-indian-cities)
- Anna University CCCDM, Climate Risk Assessment & Adaptation Plan of Tamil Nadu (2024), cited by TNGCC. — [annauniv.edu cssuh.pdf](https://www.annauniv.edu/cccdm/reports/csreports/cssuh.pdf)
- OpenCity "Analysing the Sixth Economic Census Data for Chennai" (enterprise and employment data, which could proxy informal outdoor work). — [OpenCity blog](https://opencity.in/?p=10818)

### Inferences
- The ICLEI ward tables can be copied directly into a CSV (ward → H/E/V class) as a **ward-level social vulnerability baseline** for all 200 GCC wards. If Kannagi Nagar is ward 196 and Semmenchery is ward 198/199 (to verify), the colonies are flagged High / Very High vulnerability.
- The low overall risk for far-south wards comes from ward-averaged LST and density in mostly green/marsh wards. It hides dense G+7 resettlement blocks. This is a strong argument for OASIS's per-building approach.

### Gaps
- The ICLEI ward scores are published only as category lists and maps, with no raw indicator values. I found no shapefile or CSV release.
- I did not find a GCC Heat Action Plan (2024/2025) with its own vulnerability mapping. Only the TNGCC/ICLEI guideline was found.
- I did not search the Chennai Resilience Strategy (100RC, 2019) for data.
- LASI Wave 1 (2017–18) Tamil Nadu: the state report has elderly living-alone shares at state level only. Not verified here.
- SECC 2011 urban deprivation: the urban SECC data was never fully published. Not verified here.
- UDID disability card counts by district: not searched.
- Health facilities: OSM `amenity=hospital|clinic|doctors` via Overpass, and the GCC Urban Primary Health Centre list, are standard sources. URLs were not verified this session.
