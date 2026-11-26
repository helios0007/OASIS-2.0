# What the TN HOUSING documents give OASIS

Read 2026-11-20 by Claude Code. Sources: the files in `C:\Users\nithi\Downloads\TN HOUSING\` and three web pages.
The OpenCity datajam page refused automated access (HTTP 403), so it is **not covered**.

---

## 1. Light House Project (LHP) Chennai: booklet (MoHUA, 15 Feb 2021) + NBM&CW article (BMTPC, Aug 2024)

This is the best design source so far. It is a **real TNSCB/TNUHDB PMAY-U flat with dimensioned drawings**. The block plan carries the stamp "State Level Nodal Authority (SLNA) – Tamil Nadu Slum Clearance Board".

### Project
| Item | Value |
|---|---|
| Location | Nukkampalayam Road, Perumbakkam, Chennai (18 m road on the south, 30 m road on the east) |
| Flats | 1,152 in 12 blocks, **G+5**, 96 flats per block, **16 flats per floor** |
| Block height | **18.30 m**. Six floors, so the floor-to-floor height is about **3.0 m** |
| Levels | Finished floor +100.50, ground +100.05, so a **0.45 m plinth** |
| Plot / built-up area | 29,222 m² / 43,439.76 m² |
| Carpet area per flat | **26.78 m²** (other sources say 413 sq ft built-up) |
| Contractor | B. G. Shirke Construction Technology ("3S" precast system) |
| Dates | Foundation stone 1 Jan 2021. Inaugurated 26 May 2022 (17 months). Reported cost ₹116.27 crore |
| Shared facilities | Anganwadi, shops, milk booth, library, ration shop, lifts, sewage treatment plant, rainwater harvesting, solar street lights |
| Rating | GRIHA 4-star (from other reports; not stated in the booklet) |

### Construction (outside to inside, as needed for `build_idf.py`)
- **Frame**: precast dense RCC hollow-core columns (filled on site with self-compacting concrete), precast T/L/rectangular beams, RCC shear walls, and a precast lift shaft.
- **Floor and roof slabs**: precast RCC solid slabs. The booklet's figure shows "precast rebar lattice girder composite slabs with an RCC topping". The alternative given is AAC slabs of Grade 1, 551–650 kg/m³ (IS 6073). **Neither source gives the slab thickness or the roof finish.**
- **Walls**: AAC blocks. **551–650 kg/m³ for external walls and 451–550 kg/m³ for internal walls** (IS 2185 Pt 3). The booklet mentions "150/100 mm AAC wall" in its acoustic test, which suggests **150 mm external and 100 mm internal walls** (an inference).
- **AAC conductivity**: k = 0.122 kcal/h·m·°C = **0.142 W/m·K**. For comparison, OASIS's brick wall is about 0.7–0.8 W/m·K.
- **Windows**: uPVC frames with glazed panels and wire-mesh shutters. Doors are pressed-steel frames with flush shutters.
- **Floors and finishes**: vitrified tiles in rooms and kitchen, Kota stone in common areas. External walls have weatherproof acrylic emulsion paint (colour/albedo not given). Internal walls have oil-bound distemper over putty.
- **Joints**: wet joints with dowel bars. CBRI ran a full-scale test for seismic Zone IV.

### Flat plan (booklet p.12, "EWS unit plan, carpet area 26.78 m²", sizes in mm)
| Space | Size (m) | Area (m²) |
|---|---|---|
| Bedroom | 2.725 × 2.825 | 7.70 |
| Hall | 3.175 × 3.025 | 9.60 |
| Kitchen | 1.80 × 2.80 | 5.04 |
| Bath | 1.00 × 1.40 | 1.40 |
| WC | 0.90 × 1.55 | 1.40 |
| Passage | 1.00 × 1.20 | 1.20 |
| Duct | 0.85 × 0.90 | — |

- Overall size: the front part (bedroom + hall) is **6.15 m internal (6.30 m to wall faces) × about 2.98–3.03 m deep**. The rear part (kitchen, bath, WC) is about **4.05 m wide × 2.80 m deep**. The total depth is about 6.0–6.1 m. Lofts sit over the passage and kitchen.
- **Openings**: the entrance door D1 opens from the **corridor into the passage between the bedroom and the hall**. The bedroom and hall each have one window (W) on the **side faces into the notches between flats**. The kitchen has KW on its side and W2 at the rear. The bath and WC have ventilators (V) at the rear. The 3D view shows a small utility balcony at the rear.
- The OASIS single zone is 6 × 5 m = 30 m² with a 2.9 m ceiling, a close match to the 26.78 m² carpet area. **The LHP shape is not a simple box.** It is an L/T shape with the front facing the corridor and windows in the notches.

### Block and site layout (booklet p.11–12)
- **Double-loaded central corridor**, 8 flats on each side per floor, a saw-tooth (notched) façade on both long sides, 2 lifts and 2 stairs per block.
- **What this means for heat**: each flat has **only one outside-facing side** (the notched long façade), and its other side is the internal corridor. Cross-ventilation exists only if the corridor door is left open. This is close to the single-sided ventilation case. Model it in OASIS with the `openable_fraction` / AFN settings.
- Site plan: 8 blocks have their **long axis roughly east–west** (façades face north and south), and 4 blocks run **north–south** (façades face east and west). The north arrow is rotated slightly. **Gaps between blocks are 7.20 m driveways plus 4.50 m margins (about 6–10 m between façades).** With 18.3 m tall blocks, that is a height-to-gap ratio of about 2–3. Neighbour shading on lower floors will be strong, which suits `urban_heights` / neighbour shading.
- Green belt of 1,413.82 m² and open space reservations (OSR) of 1,564.45 m² and 1,796.14 m². The site sits along a high-tension power line.

**Booklet images** (extracted, scratchpad): `C:\Users\nithi\AppData\Local\Temp\claude\84d5fa797fa65546\19f49740-3e11-410c-b199-6ba478d54e5f\scratchpad\lhp_img\` → `p12_1_Im1.jpg` (flat plan), `p11_0_Im0.png` (site layout), `p12_2_Im2.png` (typical floor plan), `p12_0_Im0.jpg` (3D view of the flat). Copy them into the repo if you want to keep them.

### Other LHPs (NBM&CW, for comparison)
Rajkot 1,144 flats S+13, tunnel formwork · Indore 1,024 flats S+8, steel frame + EPS-cement sandwich panels 50–250 mm · Lucknow 1,040 flats S+13, PVC stay-in-place formwork + light concrete (walls 64/126/166/206 mm) · Ranchi 1,008 flats G+8, 3D volumetric precast · Agartala 1,000 flats G+6, light-gauge steel + 20 mm precast panels.

---

## 2. Climate Trends + SRIHER (Down To Earth, 13 May 2026)
- Report: **"Night-time Thermal Stress in Low & Middle-Income Housing in India"**, released at the India Heat Summit 2026. PDF: https://drive.google.com/file/d/1lgry7AEQKZtN25V50bVnHaetyC4VkxL4/view. **It is 71 MB, too large to read through the connector. Download it by hand** and get the sensor type, logging interval, per-home data and storey/roof details.
- **50 low- and middle-income Chennai homes, Oct 2025–Apr 2026** (about 7 months, high-resolution sensors).
- Indoors rarely fell below **31 °C** and often stayed **above 34 °C for hours after sunset**, even in winter. It exceeded 35 °C in the warm months. **RH stayed above 75% throughout.**
- **The night peak came at 20:00–21:00, about 34.7 °C**, which the authors put down to concrete releasing stored heat. Early morning was still 33.8–34 °C.
- Nearly all homes had **concrete roofs**. Every low-income home had only a **ceiling fan**, and every high-income home had AC.
- They say AC does not remove the heat stored in the structure: it comes back when the AC is switched off.
- People named: Naveen Puttaswamy (SRIHER, co-author) and Aarti Khosla (Climate Trends).
- **Use for OASIS**: this is independent support for the evening peak and for the 20:00–21:00 power-cut hour. It is a check on the calibration shape (peak hour, night floor of about 31–34 °C), not winter-season data for the heatwave week.

---

## 3. Climate Risk Assessment and Adaptation Plan of Tamil Nadu: Sustainable Habitat (`cssuh.pdf`, Anna University CCCDM for DoECC, 2024)
- **Climate**: the state's mean annual maximum is 32.5 °C (district range 29.5–33.4 °C; Chennai, Kancheepuram, Chengalpattu and Thiruvallur are among the hottest). The mean minimum is 22.6 °C. Average temperature has risen about **1 °C since 1951**. Summer reaches up to 43 °C (April–June).
- **Projected rise in annual maximum temperature** (EC-Earth3, downscaled to 25 km, baseline 1985–2014):

| Period | SSP2-4.5 | SSP5-8.5 |
|---|---|---|
| 2021–2050 | +0.4 °C | +0.6 °C |
| 2051–2080 | +1.3 °C | +1.7 °C |
| 2081–2100 | +1.7 °C | +3.5 °C |

  Chennai is among the districts with the largest rise by 2100. **Use these as future-weather offsets** (morphing the EPW, or a simple +ΔT robustness case).
- **Heatwave days** (days above the 90th percentile of maximum temperature): Chennai 42 a year (1985–2014) → **81 a year (2021–2050)**. Tambaram 42 → 78, Avadi 43 → 80, Kancheepuram 39 → 74.
- **Thermal discomfort** (Thom DI = T − (0.55 − 0.0055·RH)(T − 14.5), discomfort band DI 27–29): the northern coast has 100–125 days a year now, rising to **200–250 days by 2021–2050**. The summary says 150 → 250.
- **Night warming**: the diurnal range is shrinking in every city because nights are warming faster. This supports the night-heat framing.
- **Chennai**: the **most exposed and highest-risk city** (with Avadi and Tambaram). It has the **least green cover of any city (2%)**: 8 km² exists against 79 km² recommended. It does not meet the WHO 9 m² per person. Built-up area tripled between 1991 and 2021. **36% of slums lie in flood-prone areas** (562 waterlogging spots covering 16.7% of the city). Flood hazard index rises from 3.99 to 4.35. Sea level rise is projected at 19.9 cm (near century, SSP2-4.5). Population density is 42,428 per km² (Census 2011, per the table).
- **Chennai Climate Action Plan** (13 Jun 2023, C40 + UMC): green cover to 35% by 2050, net zero by 2050, and "marking flood risk zones and rehabilitating the population from there". That last point ties back to TNUHDB resettlement.
- Recommendations: build green-building norms into the development control rules (GDCR) and by-laws, and set up green building cells in urban local bodies. Housing is not covered in detail.

---

## 4. India Cooling Action Plan (`30030931.pdf`, MoEFCC 2019) + ICAP operationalisation (`30030931-2.pdf`, about 2021)
**Policy hooks to cite:**
- In 2017, 272 M households, rising to 386 M by 2037. **AC ownership is 8% (2017), 21% (2027) and 40% (2037)**, so the **EWS/LIG majority will still depend on fans in 20 years**. This is the justification for OASIS's free-running assumption.
- About 60–70% of households have 1–2 rooms. About 70% of homes with AC also run fans. Fans use almost as much energy nationally as room ACs.
- **Fan data**: ordinary ceiling fans draw 70–80 W at 230–250 m³/min, 5-star fans 45–50 W, BLDC fans 30–35 W at 220–230 m³/min. **Relevant to the power-cut and battery-backup costing.**
- ICAP short-term recommendation 1: "Government support for affordable housing [PMAY] should include … **enforcing efficient building envelope guidelines from ECBC-R (Eco-Niwas Samhita) in EWS and LIG housing to enable thermal comfort for all**; funding cool-roof programmes … localized heat-action plans." Recommendation 11: urban heat action plans for all cities above 2.5 M people.
- Envelope measures (Table 3.1): insulation reduces cooling load by up to 8%; shading/glazing reduces daily cooling demand by up to 30%; cool and green roofs, orientation and window-to-wall ratio are listed.
- Climate table: warm-humid zone summer 25–35 °C, RH 70–90%.
- Operationalisation (Table 1, item 2b): PMAY-U projects under ISSR/AHP/ARHC/DHP should **write the ENS norms into feasibility reports and tender documents**. As of about 2021 the Energy Conservation Act had **not yet been amended** to include ENS, so ENS is still voluntary. ENS Part I (envelope) dates from 2019 and Part II from July 2021.
- Adaptive comfort: AC default setting of 24 °C since 1 Jan 2020, and a recommended 24–26 °C band.
- **Use for OASIS**: the policy gap. National policy calls for thermal comfort in PMAY housing, but nothing in the system checks it at design stage. That is the niche OASIS fills.

---

## 5. `DrawingStandard.xlsx`: CMDA/DTCP layer standard for automatic plan checking
These are the **CAD layer and colour conventions that Chennai (CMDA) plan-approval drawings must follow** for the automated rule check. Sheets: Commercial, Sub-occupancy, Room colour code, Land-use code, General Manual, Residential, Institutional, Transport Terminal and three industry sheets.

**Why it matters for OASIS**: a `.dxf` drawn to this standard can be read with no manual tagging, much as `run_rhino.py` reads layers. These are the layers OASIS would need (n = block, i = floor, k = room number):

| Need | Layer |
|---|---|
| Building footprint | `BLK_n_LVL_0_BLDG_FOOT_PRINT` |
| Floor built-up / carpet area | `BLK_n_FLR_i_BLT_UP_AREA`, `BLK_n_FLR_i_CARPET_AREA` |
| Rooms (polyline + height dimension) | `BLK_n_FLR_i_REGULAR_ROOM_k`, `BLK_n_FLR_i_AC_ROOM_k`, `BLK_n_FLR_i_KITCHEN`, `…_BATH`, `…_WATER_CLOSET`, `…_WC_BATH` |
| **Windows / ventilators** | `BLK_n_FLR_i_ROOM_k_LIGHT_VENTILATION_n` (polyline + depth/height dimension) |
| **Shading** | `BLK_n_FLR_i_CHAJJA` (overhang polyline), `BLK_n_SHADE_OVERHANG` (height) |
| Balcony | `BLK_n_FLR_i_BALCONY_k` (+ depth) |
| Building and floor heights | `BLK_n_HT_OF_BLDG`, `BLK_n_PLINTH_HT`, MTEXT `FLR_HT_M=…` on the stair layers, `BLK_n_PARAPET_HT` |
| Roof | `BLK_n_FLR_m_ROOF_AREA`, `SOLAR_PANEL` |
| Ventilation shaft | `BLK_n_FLR_i_VENTILATION_SHAFT` |
| North | `NORTH_DIRECTION` (north point with text "N") |
| Distance between blocks | `DIST_BETWEEN_BLK_n_BLK_m` |
| Plan info | `PLAN_INFO` MTEXT: `AREA_TYPE=EWS`, `LAND_USE_ZONE=RESIDENTIAL`, and others. Residential sub-occupancy codes: A-AS apartment, A-GH group housing |

**Next step**: check whether `MSB-Apartments.dxf` and `Stilt+4-Apartments.dxf` (same folder, not read yet) use these layers. If they do, a `run_dxf.py` reader (via `ezdxf`) would give room boxes, window areas and chajja depths straight from approval drawings.

---

## Changes to consider in OASIS
1. **Add an "LHP / AAC precast" construction case**: 150 mm AAC at about 600 kg/m³ with k ≈ 0.142 W/m·K, and a precast RCC slab (thickness to confirm, about 150 mm assumed). Compare it with the brick baseline.
2. **Use the LHP geometry as a second reference flat**: 26.78 m² carpet area, 3.0 m floor-to-floor, windows only on the notched sides and rear, entrance from the corridor, block-to-block gap of about 6–10 m, 18.3 m blocks, G+5.
3. **Add a future-climate case**: offsets of +0.4 / +1.3 / +1.7 °C (SSP2-4.5) and +0.6 / +1.7 / +3.5 °C (SSP5-8.5).
4. **Calibration cross-check**: the Climate Trends peak at 20:00–21:00 (about 34.7 °C) and RH above 75%. Get the full PDF.
5. **DXF reader** following the CMDA standard (above).
