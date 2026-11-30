# Sources

| Key | Dataset / document | URL | Accessed | Used for |
|---|---|---|---|---|
| station_daily | Meteostat bulk daily data, Chennai Meenambakkam (airport), WMO 43279 | https://bulk.meteostat.net/v2/daily/43279.csv.gz | 2026-11-30 | Monthly normals, summer trends, hot days, warm nights, IMD heatwave days, rain |
| station_hourly | Meteostat bulk hourly data, Chennai Meenambakkam (airport), 2016-2025 | https://bulk.meteostat.net/v2/hourly/43279.csv.gz | 2026-11-30 | Measured heat index hours, to check ERA5 |
| era5 | ERA5 reanalysis (ECMWF/Copernicus) via Open-Meteo Historical Weather API, 13.08 N 80.27 E | https://open-meteo.com/en/docs/historical-weather-api | 2026-11-30 | Humidity, dew point, heat index and wet-bulb hours 1980-2024; trend cross-check |
| nws | US National Weather Service heat index (Rothfusz regression) and its bands | https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml | 2026-11-30 | Felt heat; 41 °C = Danger band (oasis/metrics.py) |
| stull | Stull, R. (2011). Wet-bulb temperature from relative humidity and air temperature. J. Appl. Meteor. Climatol. 50, 2267-2269 | https://doi.org/10.1175/JAMC-D-11-0143.1 | 2026-11-30 | Wet-bulb temperature |
| vecellio | Vecellio, D. J. et al. (2022). Evaluating the 35 °C wet-bulb temperature adaptability threshold for young, healthy subjects (PSU HEAT Project). J. Appl. Physiol. 132, 340-345 | https://doi.org/10.1152/japplphysiol.00738.2021 | 2026-11-30 | 31 °C wet-bulb line |
| sherwood | Sherwood, S. C. & Huber, M. (2010). An adaptability limit to climate change due to heat stress. PNAS 107, 9552-9555 | https://doi.org/10.1073/pnas.0913352107 | 2026-11-30 | 35 °C wet-bulb line |
| imd | IMD heat wave criteria (coastal stations: Tmax >= 37 °C and >= 4.5 °C above normal; >= 6.5 °C severe; or Tmax >= 45 °C), as coded in oasis/climate.py | UNVERIFIED (IMD heat wave FAQ / SOP: exact page to be cited) | 2026-11-30 | Heatwave days and events |
| monsoon | IMD season definitions: south-west monsoon Jun-Sep, north-east monsoon Oct-Dec | UNVERIFIED (IMD seasons page to be cited) | 2026-11-30 | Monsoon shading on the rain chart |
| pvlib | pvlib python 0.16.1 (solar position NREL SPA; isotropic sky) | https://pvlib-python.readthedocs.io | 2026-11-30 | Sun path, sunlight on each facade |
| station_city | Meteostat bulk hourly data, Chennai Nungambakkam, WMO 43278 (3-hourly reports) | https://bulk.meteostat.net/v2/hourly/43278.csv.gz | 2026-11-30 | City centre vs airport |
| osm | OpenStreetMap contributors (ODbL): building outlines, roads, coastline | https://www.openstreetmap.org | 2026-11-30 | Site map, orientation, spacing, shadows, distance to coast |
| open_buildings | Google Open Buildings 2.5D Temporal (2023 layer) | https://sites.research.google/gr/open-buildings/ | 2026-11-30 | Building heights for shadows (oasis/urban_heights.py) |
| landsat | USGS Landsat 8/9 Collection 2 Level-2 (surface temperature, surface reflectance) via Microsoft Planetary Computer | https://planetarycomputer.microsoft.com/dataset/landsat-c2-l2 | 2026-11-30 | Surface temperature and NDVI |
| worldcover | ESA WorldCover 2021 v200, 10 m | https://esa-worldcover.org | 2026-11-30 | Ground surfaces |
| pmay_2016 | PMAY-U (HFA) scheme guidelines, March 2016 (consolidated 2015 guidelines), MoHUPA | https://pmay-urban.gov.in/uploads/guidelines/18HFA_guidelines_March2016-English.pdf | 2026-11-30 | 2A timeline, 2C text search |
| pmay_og | PMAY-U operational guidelines (revised edition), MoHUA | https://pmay-urban.gov.in/uploads/guidelines/Operational-Guidelines-of-PMAY-U.pdf | 2026-11-30 | 2C text search |
| pmay2_og | PMAY-U 2.0 scheme / operational guidelines, MoHUA, 2024 | https://pmay-urban.gov.in/uploads/guidelines/Operational-Guidelines-of-PMAY-U-2.pdf | 2026-11-30 | 2A timeline, 2C text search |
| pmay_ahp_sop | PMAY-U 2.0 Affordable Housing in Partnership (AHP) SOP, MoHUA | https://pmay-urban.gov.in/uploads/guidelines/AHP-SOP.pdf | 2026-11-30 | 2C text search |
| lhp_booklet | Light House Project Chennai booklet, MoHUA, 15 Feb 2021 (copy from ilide.info; official URL UNVERIFIED) | UNVERIFIED | 2026-11-30 | 2C text search, 2A |
| ens2018 | Eco-Niwas Samhita 2018 Part I: Building Envelope, BEE | https://beeindia.gov.in (file in data/reference/policy/) | 2026-11-30 | 2C reference code |
| timeline_web | Timeline sources (PIB PRID 1685349 and 1828574; PIB doc 2024/aug/doc202481362701; BIS promotional activities report; TN urban tree portal (TNCDBR); TNUHDB policy note 2023-24; Rajya Sabha RSUQ-3425; IEA policy pages for ENS 2018 and ICAP; eGazette 272177) | see outputs/analysis/tables/2A_timeline.csv | 2026-11-30 | 2A timeline |
| news_2017 | Daily Thanthi, 5 May 2017 (Tamil): TNSCB flats of the case block's colony, G+3, under construction | https://www.dailythanthi.com/Districts/Chennai/2017/05/06015620/Try-to-change-the-state-of-the-hut.vpf | 2026-11-30 | 2B / 3A build year, storeys |
| news_2021 | TrichyXpress, 16 Feb 2021 (Tamil): flats allotted in 2018 | https://trichyxpress.com/2021/02/16/824-3/ | 2026-11-30 | 2B / 3A allotment year |
| exposure | OASIS 2.0 heat exposure index (oasis/exposure.py), computed for the 1D circle | local | 2026-11-30 | 1D_07 exposure of the area |
