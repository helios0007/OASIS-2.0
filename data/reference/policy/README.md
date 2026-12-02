# Housing policy documents

Six PMAY / LHP / BEE files came with `scripts/analysis/p2c_policy_search.py` (30 Nov 2026, sources in its DOCS).
Added 2026-12-02: NBC 2016 and the 2015 guidelines; the other five were re-downloaded and matched byte for byte.

| File | Document | Source |
|---|---|---|
| `NBC_2016_SP7_vol1.pdf`, `NBC_2016_SP7_vol2.pdf` | National Building Code of India 2016 (SP 7:2016), digital edition, 1,226 + 1,026 PDF pp | Internet Archive `nationalbuilding01` / `nationalbuilding02` (BIS public-resource copy) |
| `NBC_2016_SP7_amendment1_2021.pdf` | SP 7:2016 Amendment No. 1 (2021) | Internet Archive `nationalbuilding01` |
| `PMAY-U_HFA_guidelines_2015.pdf` | PMAY (U) Housing for All Scheme Guidelines, 2015 (original) | pmaymis.gov.in/PDF/HFA_Guidelines/hfa_Guidelines.pdf |
| `PMAY-U_HFA_guidelines_2016-03.pdf` | PMAY (U) Scheme Guidelines, March 2016 | mohua.gov.in .../18HFA_guidelines_March2016-English.pdf (dead now; same file as the Wayback 2020-02-06 copy) |
| `PMAY-U_operational_guidelines.pdf` | PMAY-U Scheme Guidelines, January 2021 | pmay-urban.gov.in (pmaymis.gov.in hosts a 92-page variant of the same edition) |
| `PMAY-U2_operational_guidelines_2024.pdf` | PMAY-U 2.0 Scheme (Operational) Guidelines, September 2024 | pmaymis.gov.in/PMAYMIS2_2024/Operational-Guidelines-of-PMAY-U-2.pdf |
| `PMAY-U_AHP_SOP.pdf` | PMAY-U 2.0 Affordable Housing in Partnership SOP | pmaymis.gov.in/PMAYMIS2_2024/PDF/AHP-SOP.pdf |
| `LHP_Chennai_booklet_2021-02-15.pdf` | Light House Project at Chennai, Tamil Nadu (GHTC-India, 15 Feb 2021) | ghtc-india.gov.in/Content/pdf/16022021/02_LHP_Chennai_Booklet_15Feb2021_final.pdf (site unreachable from here; Wayback 2021-06-24) |
| `BEE_Eco-Niwas_Samhita_2018_Part1.pdf` | Eco-Niwas Samhita 2018 Part I | see p2c_policy_search.py |

`text/` holds the pypdf text of each PDF (`=== page n ===` markers = PDF page numbers).
`search_terms.py` searches the PMAY / LHP texts for heat and thermal-comfort wording -> `search_results.md`.

## PMAY-U 2.0 (Sept 2024) paras cited in the thesis (verbatim)

- **4.13** States/UTs are advised to create awareness among various stakeholders including beneficiaries on the use of innovative housing construction technologies and materials which enhance thermal comfort, energy efficiency, disaster resilience and are cost effective.
- **5.1.3** (BLC) The beneficiaries under this vertical may be allowed to construct all-weather pucca house of minimum 30 sqm. and maximum of 45 sqm. carpet area, conforming to the building safety and design standards provided in National Building Code (NBC).
- **5.2.7** (AHP) Projects of the AHP vertical should promote use of resource efficient, climate responsive, disaster resilient, eco-friendly and sustainable building materials, technologies and processes. The project should also adopt green building norms in line with prevailing standards and specifications including sustainable construction practices to provide thermal comfort, reduce energy use and environmental impact.
- **6.4 (iv)** (TISM) Thermally comfortable, climate smart buildings including simple concept of designs ensuring adequate sunlight and air.
- **6.9** Under PMAY-U 2.0, special innovative/demonstration projects built or constructed using resource efficient, climate responsive, disaster resilient, eco-friendly and sustainable building materials, construction technologies and processes may be sanctioned and ... (continues on PDF p42)
- **Annexure-5D, item 29** (whitelisting checklist for private AHP projects, filled by ULBs): "Whether any Thermal Comfort / Passive design adopted in projects, details". A yes/no-and-details field; no metric or threshold.

Earlier wording: 2016 guidelines para 9.3 (Technology Sub-Mission) only says "Simple concept of designs ensuring adequate sunlight and air should be adopted"; neither the 2016 nor the 2021 guidelines mention thermal comfort or heat.
