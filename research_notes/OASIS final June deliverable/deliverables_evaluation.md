# Final deliverables, evaluation and communication for an AI-for-architecture simulation + ML decision-support thesis (OASIS 2.0, IAAC MaAI, June 2027)

Research date: 2026-12-03. About 20 web searches and fetches. Points from memory that I could not check against a source are listed under Gaps or Inferences, not under Cited Findings.

## 1. What do IAAC MaAI (and peer programme) final theses deliver, and what are the jury norms?

### Takeaway
IAAC MaAI final work is published as short project posts on blog.iaac.net, written by course or thesis. These posts are mostly prototypes plus a narrative: tools, web apps, frameworks. Rigorous validation is rare among them, so OASIS can stand out on ground truth and evaluation rather than on more features. I found no published MaAI jury rubric.

### Cited Findings
- The IAAC blog MaAI archive (page 1, 2025-26 cohort) shows 16 projects posted 13 Jun to 1 Jul 2026, so final posts appear in the last two weeks of June. Labels include "Research Project Studio", "AI Theory", "Hardware III", "Open Source Communities" and "Smart Construction Masterclass". Some are marked as final thesis, with defense images and "This thesis" wording. — [IAAC Blog MaAI archive](https://blog.iaac.net/projects/maai-master-in-ai-for-architecture-and-the-built-environment/)
- Climate, energy and heat projects in the 2025-26 cohort:
  - "Go Passive": a web app for passive cooling in Mediterranean climates, using a knowledge graph and Claude AI.
  - "Assess Through Perspective": predicts urban heat from street-level surface data.
  - "Energy Networks".
  - "SURROUND": Kraków air pollution modelled from urban form, using a CRISP-DM workflow.
  - "Architecture Intelligence for AI Infrastructure": a thesis-style working prototype with a named advisor.
  
  None of the page-1 posts mentions surrogate models. — [IAAC Blog MaAI archive](https://blog.iaac.net/projects/maai-master-in-ai-for-architecture-and-the-built-environment/)
- Earlier peer examples at IAAC:
  - "Adapt_ai" (MaAI 2024-25): a sustainable design copilot for operational carbon from heating, cooling and lighting.
  - "FormOpt-AI" (MaCAD 2024-25 final thesis): graph neural networks predict environmental performance of residential designs, then optimise façades and unit layouts for performance and resident comfort.
  
  — [IAAC Blog search results](https://blog.iaac.net/formopt-ai/); [MaAI archive](https://blog.iaac.net/projects/maai-master-in-ai-for-architecture-and-the-built-environment/)
- IAAC's annual exhibition "Prototyping the Future" (July 2025) showed over 100 research prototypes from 12 master's programmes and included awards for outstanding projects in each programme. A former MAA02 student reports an IAAC Excellence Award for a thesis. This comes from secondary sources: a personal blog and LinkedIn. — [Prototyping the Future 2025 (secondary)](https://sites.google.com/view/makercommunityworld/portfolio/prototyping-the-future-2025)
- The MaAI programme runs October to July. The 2025-26 edition lists course dates of October 2025 to July 2026. It is run jointly with EADA Business School, which explains the business-innovation framing of some theses. — [Dezeen course listing](https://www.dezeen.com/?p=2198930)

### Inferences
- The visible MaAI norm is a blog post (problem, method, prototype screenshots, video or GIF) plus a final presentation and an exhibition prototype. OASIS should plan four outputs:
  1. A blog-ready post with a project map diagram.
  2. A 2-3 min video of the workspace (Map, Model, Simulate, Results going red in 2050).
  3. A live demo or hosted static tool.
  4. A written thesis or paper.
- Few peer projects validate against measured data or run user tests. The Dhaka/Delhi calibration, BESTEST cross-checks and a small architect study would be the differentiator. Reviewers have asked for "ground truth before adding people", which points the same way.
- The EADA co-run programme suggests juries value a decision or business angle. Cost per safe hour and a policy hook (PMAY / TNUHDB) fit that.

### Gaps
- I found no published IAAC MaAI jury rubric, grading criteria or written jury feedback. Ask faculty directly.
- I did not research the deliverable norms of MIT, ETH ITA, Bartlett B-Pro, Harvard GSD or TU Delft (the time budget ran out). Harvard GSD has a thesis project-type archive at [gsd.harvard.edu](https://www.gsd.harvard.edu/project_type/thesis/), not reviewed.
- Pages 2-5 of the MaAI archive (2024-25 and older theses) were not reviewed.

## 2. How are design-support simulation tools evaluated with users?

### Takeaway
There is an established usability-testing framework for building performance simulation (BPS) tools (USER-FIT, Attia et al.), a pilot study design with future users (Cozza et al. 2018), and a classic controlled study of designers using live surrogate feedback (Brown and Mueller: 34 participants). A small task-based study with architects, measuring usability plus design outcomes, is the accepted pattern.

### Cited Findings
- **USER-FIT** (Attia and colleagues) is a six-step usability testing framework for BPS tools built through a Delphi process. The authors note there is "no consensus on usability testing for simulation in architectural design" and present it as a formal reporting framework for workplace and lab settings. A 2024 Journal of Building Performance Simulation version grounds usability in ISO definitions. — [USER-Fit report (ULiège)](https://orbi.uliege.be/bitstream/2268/310019/1/USER-Fit%20Report%20VERSION%202.pdf); [Usability and fitness testing for BPS tools](https://orbi.uliege.be/bitstream/2268/316181/1/Usability%20and%20fitness%20testing%20for%20building%20performance%20simulation%20tools%20%281%29.pdf)
- **Cozza, Jusselme and Andersen (2018, EPFL)** describe and evaluate a usability assessment method for a new low-carbon design tool with a population of future users. It covers usability, reliability and usefulness, and found that quantitative and qualitative results were both insightful for tool development. — [Cozza et al. 2018 (EPFL Infoscience)](https://infoscience.epfl.ch/record/257139)
- **Architect-friendliness**: an earlier comparison of simulation tools (Weytjens, Attia, Hensen et al.) found that architects need a comprehensible graphical representation and simple navigation. — [Attia/Hensen "Architect Friendly" comparison](https://www.researchgate.net/profile/Jan_Hensen3/publication/47801430_Architect_Friendly_A_Comparison_of_Ten_Different_Building_Performance_Simulation_Tools/links/0deec52b30c5146a88000000.pdf)
- **Brown and Mueller**, "Design performance and designer preference in an interactive, data-driven conceptual building design scenario": 34 participants worked with live feedback from structural and energy surrogate models. The study compared design environments (parametric model with live feedback vs. interactive gradient-based optimisation) in randomised order and tracked design histories, favourite designs and surveys. — [Penn State Pure listing](https://pure.psu.edu/en/publications/design-performance-and-designer-preference-in-an-interactive-data/); [IASS 2019 abstract](https://congress.cimne.com/Formandforce2019/admin/files/fileabstract/a598.pdf); [Brown MIT dissertation](https://dspace.mit.edu/handle/1721.1/123573)
- **Further Brown work**: Brown, Jusiega and Mueller (2020, Automation in Construction) on a flexible toolbox approach to data-driven parametric building design. A related NSF-funded dissertation ran four studies (pre-design students, mixed architecture and engineering teams, self-built parametric models, practitioners with cognitive-load comparison). — [Scribd copy of 2020 paper](https://www.scribd.com/document/726105234/2020-Implementing-data-driven-parametric-building-design-with-a-flexible); [NSF PAR dissertation](https://par.nsf.gov//servlets/purl/10647292)
- **Interactive optimisation evidence**: in a 14-person user study, designer interaction with an automated optimiser balanced exploration and computation time better than full automation. This is from software architecture, but the method transfers. — [arXiv 2308.15084](https://arxiv.org/html/2308.15084v2)

### Inferences
- A feasible June study is 6-10 architects or architecture students, ideally including some from Chennai or Indian practice, using a within-subjects design:
  - **Task A:** improve a given TNUHDB flat without OASIS (rules of thumb).
  - **Task B:** improve the same flat with OASIS.
  - **Measures:** safe hours achieved (verified by full EnergyPlus), time taken, SUS questionnaire, short think-aloud, and a post-task interview.
  
  This mirrors the Brown and Mueller design (performance plus preference) and USER-FIT reporting.
- A case-study redesign ("before/after" of one real Kannagi Nagar flat) together with 2-3 expert interviews (TNUHDB engineer, a practising architect, a public-health or heat-action-plan person) gives "evidence of usefulness" without a large sample.
- Report the study through the USER-FIT steps to make it publishable in JBPS or Building Simulation.

### Gaps
- No primary source was retrieved for SUS (Brooke 1996; score 68 = average). That benchmark is from memory, so verify before citing.
- I found no published user studies of ClimateStudio, Ladybug, cove.tool or Sefaira in this session, so none are cited here.

## 3. How do surrogate/ML papers in early design present accuracy, uncertainty and fallback to simulation?

### Takeaway
The standard reference is Westermann and Evins (2019). Current practice adds distribution-free prediction intervals (split or quantile conformal prediction) and SHAP for explanation. Explicit "when to fall back to full simulation" rules are rare and would be a contribution.

### Cited Findings
- **Westermann and Evins (2019)**, "Surrogate modelling for sustainable building design – A review", Energy and Buildings 198:170-186, doi:10.1016/j.enbuild.2019.05.057. It covers surrogate use in conceptual design, sensitivity analysis, uncertainty analysis and optimisation, with recommendations on model choice and implementation, and is intended as a practical guide. A later review notes that most examples used surrogates for sensitivity or uncertainty analysis via factorial or Latin hypercube sampling. — [CAS catalogue record](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi...........8caaada4be6b0e180872cb5d2bc93896); [Westermann PhD thesis, UVic](https://dspace.library.uvic.ca/items/4ce2d9ae-b7f8-43ce-958b-c678dcb7741e)
- **Borrotti (2024, Energies 17(17):4348)** applies split conformal prediction to heating and cooling load predictions of simulated buildings. CP "can be applied to any pre-trained model", giving statistically rigorous intervals without distributional assumptions. — [MDPI Energies 17/4348](https://www.mdpi.com/1996-1073/17/17/4348)
- **Von Krannichfeldt, Orehounig and Fink (arXiv 2507.17526)** say most studies put CP on top of deterministic models, which gives constant-width intervals and limited conditional coverage. They find quantile conformal prediction effective for calibrating indoor-temperature quantiles, and describe the surrogate-replacing-simulator setting. — [arXiv 2507.17526](https://arxiv.org/html/2507.17526v1)
- **Conformal calibration on gradient-boosting quantile forecasts** raised prediction-interval coverage (PICP) from 82.22% to 87.28% against a 90% target. — [ETASR paper](https://etasr.com/index.php/ETASR/article/download/19588/6951)
- **SHAP in early-design surrogates**:
  - An MDPI Buildings paper uses SHAP to show how different surrogate types prioritise design parameters. It notes that explainable ML (SHAP, permutation importance) is "rarely combined" with parametric sensitivity analysis for early design. — [MDPI Buildings 15/13/2361](https://www.mdpi.com/2075-5309/15/13/2361/html)
  - A 2026 MDPI Buildings paper builds an interpretable ML surrogate for hourly indoor temperature and discomfort in naturally ventilated dwellings, explained with SHAP. This is the closest analogue to OASIS. — [MDPI Buildings 16/6/1245](https://www.mdpi.com/2075-5309/16/6/1245)

### Inferences
Recommended presentation for OASIS (MAE 2.4 safe hours of 168):

1. **Parity plot plus error by subgroup.** Show the error by air case, floor, orientation and room size, and state the error relative to the decision. Example: "an intervention's gain must exceed about 2× MAE to be ranked confidently".
2. **Split-conformal 90% intervals.** Report them on held-out random rooms, with empirical coverage. For XGBoost, CQR (quantile XGBoost + conformal) gives intervals of varying width.
3. **A fallback rule for full EnergyPlus.** Run the full simulation when any of these holds:
   - the conformal interval straddles a decision threshold (for example, two interventions' intervals overlap);
   - the inputs fall outside the training hull (distance or novelty check);
   - the design is the final, reported design.
   
   The web tool already has live EnergyPlus, so this is cheap to implement and easy to show.
4. **SHAP summary and dependence plots.** Show them next to the physics, for example roof reflectance dominating top-floor flats. This connects the ML to what architects already understand.

### Gaps
- Mehraban et al. 2025 and Tian et al. were not retrieved. Verify the exact citations before using them.
- I found no paper giving a standard "fallback threshold" rule. This appears to be an open gap and a framing opportunity, but that is unverified.

## 4. How can future weather show "going red" in 2030/2050 credibly?

### Takeaway
Morphing an observed file is the standard. The Future Weather Generator (Rodrigues et al. 2023, open-source, CMIP6 SSPs, Python wrapper pyfwg) is the current open tool. The known weakness is that morphing typical years under-represents heatwaves. OASIS should therefore morph the recorded May 2024 heatwave week itself, and report the spread across scenarios and models rather than a single number.

### Cited Findings
- **Future Weather Generator (FWG)**: Rodrigues, Fernandes and Carvalho (2023), Building and Environment, "Future weather generator for building performance research: an open-source morphing tool and an application". The paper notes that CCWorldWeatherGen is the most widely used of the three morphing tools available to researchers. — [Rodrigues et al. 2023 PDF (UC repository)](https://estudogeral.sib.uc.pt/bitstream/10316/105477/1/Rodrigues__Fernandes__Carvalho_-_2023_-_Future_weather_generator_for_building_performance_research_An_open-source_morphing_tool_and_an_a.pdf)
- **pyfwg** drives the FWG Java .jar from Python. Outputs are named by scenario and year, for example ssp126_2050 and ssp585_2050. `accim` uses ssp126/245/370/585 × 2050/2080. — [pyfwg docs](https://pyfwg.readthedocs.io/en/latest/tutorials/morphingworkflow_global_europe_example.html); [accim morphing source](https://accim.readthedocs.io/en/master/_modules/accim/data/morphing.html)
- **epwshiftr** (R package) builds future EPWs directly from CMIP6 data. — [epwshiftr vignette (CRAN)](https://stat.ethz.ch/CRAN/web/packages/epwshiftr/vignettes/paper.html)
- **Reolon, Marengo and Picco (2026)** benchmark morphed files from FWG, Meteonorm and PROMETHEUS. Predicted building performance is "highly sensitive to the choice of baseline weather data, emissions scenario, and transformation method". — [Reolon et al. (UCLan)](https://knowledge.lancashire.ac.uk/id/eprint/59441/)
- **Typical-year limitation**: standard future files built from typical-year averages exclude extreme events and underestimate peaks. This source is a lecture deck, so lower quality. — [U. Idaho lecture deck](https://www.webpages.uidaho.edu/arch463Bruce/FallPPTs/FutureClimates.pdf)
- **Heatwaves drive overheating**: bedroom overheating is mainly driven by heatwave episodes, and current weather files cannot clearly categorise heatwaves. — [Din, London Met (WC16)](https://repository.londonmet.ac.uk/1048/1/WC16_Din.pdf)
- **CIBSE files**: CIBSE commissioned UKCP18-based future files, and overheating results were compared against the older UKCP09 files. — [Exeter study](https://ore.exeter.ac.uk/rest/bitstreams/201221/retrieve)
- **Power-interrupted heatwaves**: a Building Simulation journal study modelled power-interrupted heatwaves for the 2020s and 2050s (cold climate), found modern airtight buildings more vulnerable, and found solar-controlled windows cut hot discomfort by 34% in a future power-interrupted heatwave. This is the closest analogue to the OASIS power-cut framing. — [LBL-hosted Building Simulation paper](https://eta-publications.lbl.gov/sites/default/files/2026-08/s12273-025-1371-2.pdf); [eScholarship](https://escholarship.org/content/qt2r03p5qj/qt2r03p5qj.pdf)

### Inferences
- "Going red" protocol for OASIS:
  1. Morph the recorded 1–7 May 2024 heatwave EPW (FWG via pyfwg) for SSP2-4.5 and SSP5-8.5 in 2030s/2050s/2080s.
  2. Report the ensemble range, since FWG uses a multi-GCM mean.
  3. Show the safe-hours change of the baseline and of each intervention package as a red-shift strip or map.
  4. Add a simple "+ΔT uniform shift" sensitivity as a transparent cross-check.
  5. State clearly that morphing shifts the mean and does not create new heatwave shapes.
- Present a "robust design" message: the package that still delivers the most safe hours in 2050 under SSP5-8.5. This answers the reviewers' 2030/2050 request with a decision, not just alarm.

### Gaps
- I did not verify which CMIP6 GCM ensemble FWG uses, or whether it covers Chennai's grid cell well. Check adai.pt.
- Belcher et al. (2005) morphing, CCWorldWeatherGen's HadCM3 basis, Meteonorm and WeatherShift details were not retrieved in this session.

## 5. Communication, publication and open-source release

### Takeaway
The most relevant paper venue, Building Simulation 2027 (Vienna, 29 Aug–1 Sep 2027), has already closed abstracts (15 Aug 2026). The realistic routes are a journal paper (JBPS, Building and Environment, Energy and Buildings) or the next IBPSA regional or architecture conferences. For release, use GitHub plus a Zenodo DOI per release, with a CITATION.cff.

### Cited Findings
- **Building Simulation 2027** (IBPSA), TU Wien, Vienna, 29 Aug–1 Sep 2027. Theme: "Rethinking Building Performance for a Resilient Future". Topics include climate adaptation and resilience, indoor environment and occupant health, urban and district scale, and simulation methods and new tools.
  - Abstract deadline: **15 Aug 2026 (passed)**.
  - Acceptance notice: 25 Oct 2026.
  - Full paper deadline: 15 Jan 2027.
  - Review notice: 22 Mar 2027.
  - Categories: research papers, practice papers (applied projects and case studies), workshop proposals.
  - Submission via conftool.pro/bs2027; site bs2027.org.
  
  — [bldg-sim mailing list announcement](https://onebuilding.org/archive-part2/bldg-sim-onebuilding.org/2026-June/005271.html); [IBPSA BS27 call for proposals](https://ibpsa.org/wp-content/uploads/2023/12/BS27-Call-for-Proposals.pdf)
- **PLEA**: the 2026 edition is in Costa Rica (27–31 July 2026); PLEA 2024 was in Wrocław. No PLEA 2027 host or deadline was found. — [PLEA conferences page](https://www.plea-arch.org/conferences/); [IAU listing PLEA 2026](https://iau-hesd.net/action/plea-2026-sustainable-architecture-conference)
- **Other 2026–27 events found**:
  - BauSIM 2026: 9–11 Sep 2026.
  - BSA 2026 (unibz).
  - 29th International Passive House Conference: Innsbruck, 2–3 April 2027.
  
  — [BauSIM 2026](https://cenergie.hm.edu/news_und_events_cenergie/news_bausim26.de.html); [BSA 2026 call](https://bsa.events.unibz.it/bsa-2026/call-for-papers/); [IPHC 2027](https://www.uibk.ac.at/en/energy-efficient-building/news/the-29th-international-passive-house-conference-iphc-2027-in-inn/)
- **Zenodo + GitHub**:
  - Zenodo mints a DOI for each GitHub release and uses CITATION.cff to fill in the record.
  - GitHub renders "Cite this repository" from CITATION.cff.
  - You cannot reserve a DOI before the release.
  - Test on the Zenodo Sandbox first, because published records cannot be deleted.
  - One guide says .zenodo.json overrides CITATION.cff and that licence info in those files overrides the LICENSE file. This is not confirmed in Zenodo's own docs.
  
  — [Zenodo help: CITATION.cff](https://help.zenodo.org/docs/github/describe-software/citation-file/); [GitHub docs: citation files](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files); [Leeds ARC guide](https://arc.leeds.ac.uk/knowledge-centre/how-to-make-your-research-software-citable/); [Zenodo-GitHub integration notes](https://rue-a.github.io/github-zenodo-integration/documentation)

### Inferences
- **Licence constraint**: SOLWEIG-GPU is GPL-3.0. OASIS only calls it as a separate program, but releasing the coupling code under a permissive licence (MIT or BSD) needs a check. Separate-process use generally keeps OASIS outside the GPL, but confirm this before release.
- **Paper path**: target a journal (JBPS or Building and Environment) with a submission around June–Sept 2027. Possible titles: "Safe hours under heatwave + power cut: a surrogate-assisted design tool for affordable housing in Chennai", or a validation/evaluation paper. The next IBPSA regional events (for example IBPSA-India or an Asian regional conference) were not researched.
- **Decision-oriented outputs juries understand**:
  - a one-page "flat report card" (safe hours now / 2050, top 3 fixes, cost per safe hour gained);
  - an intervention-package ranking (not just single measures);
  - a typology catalogue page for the one TNUHDB typology the reviewers asked for;
  - the project map diagram as the thesis's first figure.
- **Hosted demo**: freeze the static HTML tool (surrogate-backed, no server) as the always-on public demo, for example on GitHub Pages. Keep the FastAPI workspace as the live-jury demo plus a recorded video.

### Gaps
- No verified data on cost-per-safe-hour presentation in the literature. Costs for Indian materials (cool roof coatings, insulation) need a local source such as CPWD Schedule of Rates (not retrieved).
- Deadlines for CAADRIA 2027, eCAADe 2027, ACADIA 2027 and PLEA 2027 were not found or not searched.
- Special issues in JBPS or Building and Environment for 2027 were not checked.

## 6. Scope management for the last 6 months

### Takeaway
I found no direct source on scope management. The guidance below is inferred from the reviewer requests and evaluation norms above.

### Cited Findings
- Usability literature for BPS tools stresses comprehensible graphics and simple navigation over feature breadth. — [Attia/Hensen "Architect Friendly"](https://www.researchgate.net/profile/Jan_Hensen3/publication/47801430_Architect_Friendly_A_Comparison_of_Ten_Different_Building_Performance_Simulation_Tools/links/0deec52b30c5146a88000000.pdf)
- Future-weather performance is highly sensitive to the choice of method, so a single well-documented pipeline with a reported spread is preferable to many tools. — [Reolon et al.](https://knowledge.lancashire.ac.uk/id/eprint/59441/)

### Inferences
- **Freeze by about February 2027**: the core engine (IDF builder, calibrated DEFAULTS, safe-hours metric), the surrogate training set and model version, the one typology (Kannagi Nagar TNUHDB G+3 flat), and the web workspace's view set.
- **Build March–April**:
  - future-weather "going red" runs;
  - conformal intervals and the fallback rule;
  - the field logger check (ground truth in Chennai), if loggers can be deployed in April–May before the June jury; May is the hot season, which matches the heatwave framing;
  - the user study (6–10 participants).
- **Cut or park as future work**: the JOS-3 body model (the reviewers said ground truth before people), multi-city expansion, extra typologies, more front ends (the Streamlit app could be retired), SOLWEIG coupling beyond step 1, and Radiance daylight beyond a supporting check.
- **May–June**: write-up, blog post, video, Zenodo release, and paper draft (journal).

### Gaps
- I found no published scope-management guidance specific to architecture or AI theses. These recommendations are inferences from the reviewer comments and the evaluation literature.
