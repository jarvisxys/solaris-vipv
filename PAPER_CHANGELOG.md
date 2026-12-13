# Paper changelog

Every decision that changes a number, claim or reference in the journal paper,
newest first, with date and reason.

## 2026-12-13 · P9 / external pre-submission review: wording, figures, 8-page fit (no new numbers)

The authors pasted an outside review (minor revision). Each point was checked against the
results before acting; only the valid ones were applied. No experiment was rerun.

**Applied (text)**
- Abstract: the curb result now carries its E12 stall range (0.25–0.35), says
  "loses most through parking shade", and states that the 100 W figures are for direct charging.
- f_ss is defined at first use as annual on-board harvest over annual demand.
- §VI-A explains why f_ss falls less than F_geo: the Faiman gain and the
  suspension and thermoelectric terms (about 3.4% of the harvest) do not depend on orientation.
- §V-C defines P_f (from Eqs. 1 and 5) and calls P_tr the pack-side power.
- §VI-D gives the buffer losses at 100 W next to those at 25 W.
- §VIII: Fig. 11 is cited together with Fig. 10a. One clause says why SRRL was used:
  it measures vertical planes, and measured components drive the transposition.
- Conclusion: "for a car at the selected downtown curb"; the wake-up loss is
  stated as a share of the delivered energy.

**Not changed (checked)**
- P5 roof size: already 3 m × 6 m, 4 m high in §IV-B.
- A2 buffer 0.2256 vs direct 0.2263 at 100 W: the two values are close by coincidence,
  confirmed in `results/e9`.
- The buffer crossover sentence is kept, because it is backed by E9.
- Ref. [1] and the first-page footnote now say "presented at" instead of "accepted for
  presentation". ITEC-AP took place on 1–4 Dec 2026, and the authors confirmed the paper
  was presented there. The same change is made in CITATION.cff, the README BibTeX, the
  cover letter and SUBMISSION.md.

**Figures (`src/solaris/paper.py`, `configs/paper.yaml`, Fig. 5 TikZ)**
- Fig. 5: labels at \scriptsize. The "HV bus" label no longer overlaps the
  wake label, which now reads "woken to charge: P_wake". The buffer-transfer arrow is labelled P_tr above and η_tr below,
  clear of the LV buffer box.
- Fig. 9: wider end-label spacing, so the B0 Scen. I/II labels and the A4/A2 labels
  no longer touch. Height 1.8 → 1.7 in.
- Fig. 11: the one-column Unity crop is scaled to 1400 px (400 dpi at column width;
  IEEE asks for 300 dpi) so the PNG stays under the repository's 1 MB file limit.
- References: TNO [34] now follows SRRL [33], so references are numbered in order of first citation.
- Fig. 10: (c) label split over three lines, clear of the data; the caption says the label
  scores the hourly mean of the three planes (so its RMSE is below each plane's); (d) bar values centred in
  the bars, clear of the reference lines. Height 3.1 → 2.95 in.
- Fig. 11: crop 80 px less sky and 29 px less road. The car and the credit are unchanged.
- Fig. 1: boxes 2.1 → 1.85 cm high, with the check row moved up to match. The study-area map is untouched.

**8-page fit**
- The edits above pushed the paper to 9 pages. It is back to 8 after:
  - shorter SRRL, Discussion (charging-path) and Conclusion sentences;
  - dropping the 700 W buffer example (shown in Fig. 7);
  - a shorter Table II note;
  - removing the Fig. 10 caption clause;
  - a shorter Mapillary reference;
  - a tighter AI-disclosure sentence (same content).
- 0 overfull boxes, 0 undefined references.

**Code hygiene (ruff, before commit)**
- `experiments/e11_sensitivity/run.py`: the inner `fss()` now binds its loop variables, and `zip(..., strict=True)` is used.
- `src/solaris/paper.py`: long label lines are split, and `zip(..., strict=True)` is used.
- E11 was rerun with `--forcerun`. `results/e11/*` is byte-identical.

## 2026-12-13 · P9 / review follow-up: E9 no-cooling variant, E12 parking-stall spread

The authors approved the recommended options from the simulated review:
- rerun the power path without the parked-cooling waiver;
- sample several stalls per parking setting;
- keep the title.

E0–E8, E10 and E11 results are unchanged; E11 tables are byte-identical after the E9 rerun.

**E9 (`configs/experiments/e9.yaml`, `experiments/e9_powerpath/run.py`)**
- The config flag `hv_awake_when_cooling` was never read by the code. It is now
  wired into `awake_steps`.
- New `variant_no_cooling_wake: true` adds `direct_nocool` and `buffer_nocool`
  rows at P_wake 25, 100 and 700 W; in these rows the HV system is awake only
  while driving.
- New output `park_energy_share_cooling`: the share of parked PV energy that
  arrives while the conference load cools the cabin.
- All existing E9 numbers are unchanged. Only the second stage reran; the first
  stage (`fine.npz`, `summary_e9_fine.json`) was marked current with `--touch`,
  because it never reads the new keys.
- Results:
  - cooling holds the HV system awake for 52–66% of the parked harvest;
  - without it, direct charging at 100 W loses 14% (A1) and 26% (A2) of the
    delivered energy;
  - the buffer still keeps f_ss = 0.449 and 0.226.
- Paper: one sentence in §VI-D, a pointer in §IX, and the cooling limitation
  shortened accordingly.

**E12 (new rule `e12_parking_spread`, `configs/experiments/e12.yaml`)**
- Draws up to 20 stalls per setting, at least 10 m apart and with seed 12,
  using the same selection rules as P1–P3; P5 is the roof over each P1 stall.
  The curb rule yields only 16 stalls.
- Each stall uses the E4 arithmetic (5-min steps, 4 headings, τ = 0.03).
- Each reference stall reproduces `results/e4/table_e4.csv` within 1e-6.
  - The first run compared against the 4-decimal `summary_e4.json` and failed
    its own check, so the comparison now uses the table (6 digits).
- Interquartile ranges of F_park: P1 0.93–0.95, P2 0.34–0.47, P3 0.38–0.60,
  P5 0.63–0.66.
- The reference stalls sit inside their IQR except P2: only 3 of 16 curb stalls
  receive less, so A2 is a pessimistic case.
- Through Eq. (11), the IQR moves the final f_ss over 0.252–0.346 (A2) and
  0.496–0.546 (A1).
- Paper: an IQR column in Table II and one sentence in §VI-B. The limitation
  "each parking setting is one site" was removed.

**Space.** Kept at 8 pages with prose trims:
- the intro, the city model, the routes and parking-site sentence, §VI-A and the
  waterfall total (the grid charges are in Table III);
- the buffer sentence, the Mapillary deck sentence, the design-equation test and
  the conclusion opening;
- the Table II note.

Four single-column plots (waterfall, F_mm, power path, sensitivity) lost 0.1 in
of height. The study-area map is unchanged.

## 2026-12-13 · P9 / simulated T-TE review, text corrections (no new numbers)

A five-seat simulated review (journal fit, methodology, VIPV domain, urban
modelling, devil's advocate) ran on the 8-page build. Every reviewer recommended
major revision. The corrections below were applied because they fix statements
the results files contradict or overstate. No result, macro value or experiment
changed. All new text uses existing macros.

- **Wake-load basis.** §VI-D and the conclusion called the E9 losses (7/11/13% at
  100 W) shares "of f_ss". The E9 code computes 1 − delivered/ideal-delivered
  (and the converter loss over the harvest). The text now says "of the energy
  delivered on the ideal path" and "of the harvest".
- **SRRL 1.6%.** E10 `vertical_mean` is the hourly mean of the E/S/W planes, and
  its errors partly cancel. The abstract and conclusion now give the per-plane
  bias (1.0–2.2%). §VIII gives both. The Fig. 10c label now reads "3-plane mean"
  (src/solaris/paper.py), and the caption says so. The text notes that no north
  plane was available.
- **Abstract and conclusion.** The phrase "mostly through parking shade" was
  true only for A2; for A1, facet orientation (0.159) exceeds parking shade
  (0.125). It now applies to the curb only. "Usually" became "often".
- **κ_pv.** It is defined as in [1]: a real-world derating that includes the
  converter, for an unshaded skin, so mismatch is not counted twice.
- **P5 geometry.** The text said "4 m × 3 m". It now says "3 m × 6 m, 4 m high",
  as in configs/site/phoenix.yaml.
- **Parking-site rule.** One sentence now says that each site meets a fixed SVF
  and distance rule around a hand-placed seed, as in the released configuration.
- **Eq. (11).** F_k was described as "the route factor of Table II". It is now
  described as the annual factor of the route over the archetype's trip hours,
  because E9 computes it that way.
- **Design equation.** The text now states that the 2.6% check is in-sample:
  the factors come from the same simulation.
- **Validation wording.**
  - Unity and SOLWEIG test the code on the same surface model; only the
    panoramas observe the city.
  - The Mapillary bias is now reported (+0.033 sky).
  - The side-to-roof comparison is labelled a plausibility check (the
    measurements come from higher latitudes) and was moved from §VI-B into §VIII.
  - The text now states that no independent check covers the parking sites.
- **Sensitivity.** "City-model inputs matter least" is now limited to the
  factors varied.
- **Discussion.**
  - The P_wake ranking is limited to the 25–700 W range tested.
  - London is "likely an upper bound".
  - New limitations: the HV system is awake during parked cooling above 28 °C;
    the wake-up model has no wake energy or minimum on-time (so its losses are a
    lower bound); each parking setting is one site; neighbouring cars, fine
    overhangs and facade reflections are not modeled.
- **Space.** Kept at 8 pages by tightening the contributions list, the intro,
  the annual mapping, the waterfall, the power-path results and the Unity
  horizon-band sentence. The D_max line was dropped from the Table III note
  (Table I defines D_max).
- **Bibliography** (pre-review check, same day).
  - Reordered by first citation (IEEE numbering), 35 references.
  - Shortened three entries: the Mapillary licence text, the word "version" on
    Zenodo, and the NAIP host.

## 2026-12-12 · P9 / pre-submission revision (power path, validation levels, sensitivity)

Sources: new rules `e6_holdout`, `e9_powerpath`, `e10_fetch`, `e10_srrl`, `e11_sensitivity`;
revised `e8_mapillary_*`; `src/solaris/powerpath.py`, `src/solaris/paper.py`,
`configs/paper.yaml`, `paper/main.tex`. Prompted by the co-author pre-review (EV charging
contribution, more modelling, PV power path, validation of the shading engine). E0–E7
results unchanged; E5 final f_ss reproduced exactly by the ideal path of E9.

- **Title.** "An Urban Digital Twin for Shading-Aware Energy Assessment of
  Vehicle-Integrated Photovoltaics in Electric Vehicles" ("heavy" dropped: in T-TE it means
  trucks and buses). The digital twin is defined after Kritzinger et al. (2018): digital
  shadow of the city plus digital model of the vehicle.
- **E9 power path (new).** Per-facet MPPT part-load loss (p0 = 0.5 %, k = 2 %, only the
  part-load ratio added to κ = 0.80), direct-to-HV charging above a wake-up load P_wake and a
  1 kWh LV buffer (η 0.95/0.95, 2 kW transfers, Yavasoglu 2025). The car is awake while
  driving and while parked cabin cooling runs (T > 28 °C). P_wake swept 0–700 W (Peibst
  2022, Kutter 2021, Karoui 2023). Closure against the hourly E5 CSV (table_e5.csv rounds to
  6 significant digits): 3e-7. At 100 W direct: A1 0.479 (−7 %), A2 0.226 (−13 %); buffer
  better from 25 W (A2) to 100 W (A1, A4). Table III gains a 100 W column.
- **F_sh composition (new Eq. 11).** F_sh = Σ w_k F_k with open-sky energy weights, exact by
  construction and tested (`tests/test_fsh_composition.py`). The planned elasticity equation
  was dropped: in the conference model f_ss is linear in harvest, so it is trivial.
- **E10 NREL SRRL (new).** 2023 one-minute BMS data, snow days (albedo > 0.4 or depth > 3 cm
  by daytime median; sentinels dropped) and inconsistent records removed, 3,006 h. Vertical
  E/S/W MBE 1.0–2.2 %, RMSE 5.4–8.2 %; 40° S MBE 0.1 %.
- **E6 holdout (new).** Mismatch fit scored on R-MIXED, R-OPEN, P1, P5: energy-weighted
  error 0.5 % (worst case a 7 Wh December trip, −15.6 %).
- **E8 Mapillary expanded.** R-OPEN added, 40 per route, 75 m separation (override file
  `configs/experiments/e8_mapillary.yaml`, so the Unity rules do not rerun). The deck panorama
  is now excluded automatically (DSM − DEM above camera height), not by ID: n = 19 of 20,
  MAE 0.071, r = 0.89.
- **Side/roof field comparison (new).** From `table_e3_trips.csv`: 0.46 (0.40–0.50 by route)
  against Wetzel 2022 (0.43) and TNO SolarMoves 2025 (0.46).
- **E11 sensitivity (new).** One-at-a-time swings of final f_ss: wake-up load 13.8 pp (A1),
  chain efficiency 9.7, cell temperature 3.3, mismatch 3.2 (6.9 for A3), heading 1.7; weather
  year, tree τ and traffic each < 0.5 pp.
- **Structure and space (8 pages).** Validation in three levels (Table IV with a Level column,
  Fig. 10 now 2×2); power-path TikZ diagram (Fig. 5) and figures 7 (power path) and 8
  (tornado); Fig. 11 cropped to one column (`fig_render_col.png`, cropped by `paper.figures`).
  To fit: prior-work table turned into a sentence, Nomenclature removed (symbols defined in
  the text), time-of-day figure (old Fig. 5) removed (still built), design table merged into
  Table III, four secondary references removed (Samadi, Jakubiec, UMEP, Middel), captions and
  prose tightened. New references: Wetzel 2022, TNO 2025, Peibst 2022, Karoui 2023, Kutter
  2021, Hayakawa 2022, Kritzinger 2018, SRRL (Stoffel & Andreas).
- **Text.** Units in Eqs. (1), (2); annual mapping t_d = 3600 s · D/(n_trip v̄); the 17:00
  trip replays the 16:00 traces; Faiman justified by Hayakawa 2022; limitation that parking
  shade also lowers the cooling load (penalty overstated); London baseline an upper bound.

## 2026-11-03 · P9 / submission version (v2.0.0-journal)

Sources: `src/solaris/paper.py`, `configs/paper.yaml`, `paper/main.tex` (rules
`paper_macros`, `paper_figures`, `paper`). Two review rounds of the manuscript (an external
draft review against the T-TE rules, then a final pre-submission check), worked out in a
separate copy and brought back here. No result, configuration of an experiment or frozen
input changed; `snakemake -n` reruns only the three paper rules.

- **Numbers.** No result changed. New macros only: `EtwoIINonPv` (thermoelectric and
  suspension share of demand, 0.029, from `table_e2.csv`) explains why f_ss 0.836 × F_geo
  0.805 is not 0.678 (F_geo scales PV only: (0.836 − 0.029) × 0.805 + 0.029 = 0.679);
  `Gap*Two` prints the TMY gap at two decimals (0.11 = 0.06 + 0.05, as in the conference
  paper); R-TUNNEL covered/total seconds (62/199, 71/381) and ratios (0.67, 0.79) from
  `summary_e3.json`; status columns of Table V from the summary pass flags (the Unity trips
  target is reported as not met: one trip at 2.37 pp in the ±1° band).
- **Claims corrected.** The abstract quotes the waterfall value (0.677, archetype trip hours)
  instead of E2 (conference trip hours). Mismatch range and grid-charge rise are given for
  A1–A3 and for A4 separately; A4's F_mm (0.98) is above the curb value because it never parks
  at P3. Brito's 25 % applies to R-OPEN and R-MIXED only (R-DENSE keeps 0.71). Parking is the
  largest loss for A2 and A3 and second to orientation for A1 and A4 (0.079 vs 0.074). On
  covered road all four irradiance terms are 0. The 3.3 % (mass fixed) is stated as outside
  the 3 % target. Fig. 5 labelled 21 Sep as 22 Sep (fixed).
- **Figures.** One style (Times/STIX, Okabe–Ito colours per archetype and per loss cause,
  TrueType fonts). Fig. 1 redrawn in TikZ; Fig. 2 coloured by the 10 m SVF of route
  selection (reads `data/derived/dem.tif`, `routes/arterial_points_v2.csv.gz` and the route
  GeoJSON, now Snakefile inputs); Fig. 3 drawn from the facets of `solaris_p0.yaml` (sample
  dots no longer show through the roof); Fig. 9 is the Unity render
  `paper/figures/fig_render.png` (an input of rule `paper`).
- **Front matter and T-TE rules.** 8 pages, abstract 178 words, 5 keywords, 35 references in
  citation order (43 cut to 34 at the author's request, plus the Zenodo archive), no page or
  line numbers (T-TE Author Guidelines 10-2024), first-page footnote with the ITEC-AP 2026
  presentation, corresponding author's postal address and phone, and "no external funding".
- **Code availability.** Release v2.0.0-journal archived on Zenodo, DOI
  10.5281/zenodo.23896001 (reserved before the release; ref. [35]); `CITATION.cff` v2.0.0 with
  the three authors.

## 2026-10-31 · P9 / E7 design inversion and the journal manuscript

Sources: `configs/experiments/e7.yaml`, `src/solaris/design.py`,
`experiments/e7_inversion/run.py`, `results/e7/` (rules `e7_facets`, `e7_inversion`),
`configs/paper.yaml`, `src/solaris/paper.py`, `paper/main.tex` (rules `paper_macros`,
`paper_figures`, `paper`).

- **E7 per-facet harvest reuses E5 unchanged.** `e7_facets` reruns the E5 driving, parking
  and archetype code once per facet (a one-facet vehicle config) and keeps the chain,
  facets, trees and mismatch steps per facet and hour. Facet sums reproduce
  `table_e5.csv` to 3.6e-6 (annual, tolerance 1e-5) and the E5 hourly series to 5.0e-5
  (tolerance 1e-4). PV energy is linear in area and κ_pv, mismatch included, so other
  areas and allocations are the per-facet series scaled by A/A0 over the allocated
  facets (area spread in proportion to the assumed layout).
- **Extended Eq. (2).** A_req = (D c + E_aux)/(η PSH κ f_T F_geo F_sh F_mm) with
  F_geo = E_facets/E_chain, F_sh = E_trees/E_facets, F_mm = E_mismatch/E_trees from each
  archetype's annual harvest. Checked against the hour-by-hour SoC loop solved for
  f_ss = 1 (brentq) with vehicle mass fed back at 3.5 kg/m² around the 11.6 m² design
  mass. Grid: 4 archetypes × roof / roof+hood / full skin × κ_pv 0.60–0.80 (60 cases).
  Largest error 2.65 % (gate 3 %), 3.26 % with the mass held fixed. Full skin at κ 0.80:
  A1 24.1 m² (sim. 23.6), A2 51.3 (51.5), A3 38.0 (37.7), A4 48.8 (48.9) against the
  conference 14.4 m²; D_max on 11.6 m² is 17.8, 1.9, 6.8 and 15.5 km/day against 37.5.
  The area sweep 8/11.6/15/20 m² is in `table_e7_sweep.csv`.
- **Layout wording.** `configs/vehicle/solaris_p0.yaml` status `placeholder` →
  `assumed_design_layout`, header comment reworded; geometry untouched (author decision,
  P9 brief). E2 was rerun: `table_e2.csv` and `table_e2_facets.csv` byte-identical, only
  `summary_e2.json` "layout" changed. `twin/exchange/facet_samples.csv` regenerated to
  scratch and byte-identical; E3–E8 outputs touched, not rerun.
- **Every number in `paper/` is a macro.** `paper_macros` writes
  `paper/generated/macros.tex` from `results/` (and the conference Wh/km from
  `solaris.core`); `tests/test_paper.py` fails if `main.tex` uses an undefined result
  macro. Hand-typed counts were replaced (Mapillary points, survey marks); the render
  placeholder no longer quotes shadow fractions. Remaining literals are model inputs,
  method settings and cited literature values.
- **Mapillary exclusion.** Panorama 1752691012354126 (taken on the overpass deck the route
  passes beneath) is excluded from the kept SVF metrics in `configs/paper.yaml`; the paper
  reports both the kept and all-point MAE.
- **Build.** `snakemake -c1 paper` runs pdflatex three times (no latexmk/Perl on this
  machine); MiKTeX needs `initexmf --set-config-value=[MPM]AutoInstall=1` or the first
  run hangs on a hidden package dialog. Figures are re-plotted at IEEE column widths.
- **Placeholders left for the authors.** Corresponding author's postal address and phone,
  and the Unity render (Fig. 9). ORCIDs are entered in ScholarOne at submission, not in
  the manuscript; Arjun Deo's is still missing.

## 2026-10-31 · P1–P7 / E0, E2, E5, E6 rework to conference v1.1.0

Sources: `src/solaris/legacy/solaris_v110.py` (github.com/Anandsagar18/Solaris @ 8201cee,
SHA-256 `2603b4b6a2786fbab62f2431873f0498f0ce907c44f55a3aa640510b61807142`),
`data/conference/` (weather files, exact upstream bytes), `configs/base.yaml`,
`configs/experiments/e0.yaml`, `src/solaris/core/`, `results/e0/`, `results/e2/`,
`results/e5/`, `results/e6/` (rules `legacy_sha256`, `e0_measured`, `e2_facets`,
`e6_mismatch`, `e5_annual`).

- **Baseline is now the final conference paper (SOLARIS__Final) and toolkit v1.1.0.**
  The freeze was lifted for E0/E2/E5/E6 only (author decision, 2026-10-29). v1.0 stays at
  tag `v1.0.0-conference`. `solaris.core` reproduces all 160 values v1.1.0 emits within
  1e-9, and all 155 numbers printed in the final paper pass for both engines.
- **What v1.1.0 changes in the model.**
  - Demand uses the battery-side Wh/km once; v1.0 divided it by η_dt a second time.
  - Periodic year: the SoC loop runs one warm-up year and reports the second, so the pack
    no longer runs a year-end deficit.
  - Grid relief = (harvest − curtailed)/demand. The balanced definition adopted on
    2026-10-16 is now the conference definition; the separate "balanced" columns are gone.
  - TMY loader rolls UTC-stamped files to local time (Local Time Zone − Time Zone, or the
    configured UTC offset) instead of rejecting them.
  - WLTC High phase 7.162 km (official total 23.266 km); the reconstructed trace is
    unchanged. Aptera reference 65 Wh/km.
  - Tariffs in local currency with FX: Phoenix 0.1576 USD, Lucknow 6.50 INR (94.5975
    INR/USD), London 0.2632 GBP (1.3373 USD/GBP).
  - Pareto: PV priced at 3060/11.6 USD/m², packs 150–300 kWh, vehicle mass fed back into
    consumption, one TMY year without seed averaging, relief column added.
  - New analyses: TMY release robustness (2022–2025), gap decomposition, design levers on
    the TMY.
- **Weather files (`data/conference/`, gitignored, SHA-256 in `configs/experiments/e0.yaml`).**
  NSRDB TMY Phoenix 2022/2023/2024/2025 (UTC), NSRDB international TMY Lucknow, PVGIS
  TMY London 2005–2023. Phoenix E0 keeps the local-time file `a7e851c3…`, so P2's weather
  check is not restaled; a test proves it equals the conference TMY-2023 after the roll.
- **Table B0 now covers all three cities (satellite TMY).** London is no longer skipped;
  the 2026-10-16 decision to drop its measured-hourly values is superseded.

  | | Phoenix II | Phoenix I | Lucknow II | Lucknow I | London II | London I |
  |---|---|---|---|---|---|---|
  | f_ss, old | 0.779 | 0.389 | — | — | — | — |
  | f_ss, new | **0.832** | **0.419** | **0.713** | **0.363** | **0.517** | **0.248** |
  | Charges/yr (no solar), new | 5 (27) | 31 (54) | 8 (27) | 35 (53) | 12 (24) | 39 (50) |
  | Grid relief, new | 82.0 % | 41.9 % | 71.3 % | 36.3 % | 51.7 % | 24.8 % |
  | A_req (m²), new | 14.44 | 28.78 | 16.93 | 33.39 | 23.89 | 50.17 |
  | D_max (km/day), new | 37.50 | 33.60 | 29.58 | 26.58 | 20.45 | 18.72 |
  | Payback full / PV-only (yr) | 15.2 / 7.1 | 14.9 / 7.0 | 39.2 / 18.3 | 39.0 / 18.2 | 11.9 / 5.6 | 11.9 / 5.5 |

  - Phoenix old (v1.0): II 6 charges, A_req 15.43 m², D_max 34.5 km/day, balanced relief
    77.9 %, payback 14.7 / 6.9 yr; I 35 charges, A_req 31.01 m².
  - Payback rises in Phoenix despite the higher f_ss because the tariff is now 0.1576 USD/kWh.
  - TMY releases 2022–2025 (Phoenix): f_ss 0.832–0.840 (II), 0.419–0.422 (I).
  - Area for f_ss = 1 in Phoenix II: 14.06 m².
- **Sec. IX-A decomposition resolved.** v1.1.0 defines the magnitude step as the synthetic
  climate rescaled to the TMY's own GHI and mean T, the definition this changelog
  reconstructed on 2026-10-16. Scenario II split (magnitude + distribution = total):
  Phoenix 0.058 + 0.047 = 0.106, Lucknow 0.030 + 0.027 = 0.058, London −0.030 + 0.022 =
  −0.009. The open "state which definition" item is closed.
- **E2 (Phoenix, satellite TMY).** Facet geometry is unchanged (F_geo 2c 0.805, 2d 0.380);
  the gate 2b vs 2a passes (−0.03 %).

  | Case | II old | II new | I old | I new |
  |---|---|---|---|---|
  | 2a conference flat | 0.779 | **0.832** | 0.389 | **0.419** |
  | 2c facet skin | 0.635 | **0.678** | 0.317 | **0.342** |
  | 2d roof only | 0.314 | **0.335** | 0.157 | **0.170** |

  Charges/yr (II): 2a 5, 2c 9, 2d 18 (old 6, 10, 20).
- **E5 waterfall.** Every step moves up with B0; the losses per step are unchanged in kind
  (facets −0.16, A4 −0.08; parking −0.07 to −0.37; driving shade 0.01–0.02; trees < 0.002).

  | Step | A1 | A2 | A3 | A4 |
  |---|---|---|---|---|
  | Table B0 | 0.832 | 0.832 | 0.832 | 0.419 |
  | + facets | 0.677 | 0.678 | 0.676 | 0.345 |
  | + parking shade | 0.552 | 0.308 | 0.420 | 0.271 |
  | + electrical mismatch, final (old) | **0.512** (0.479) | **0.256** (0.239) | **0.335** (0.313) | **0.257** (0.239) |
  | Charges/yr, B0 → final (old) | 5 → 13 (6 → 15) | 5 → 20 (6 → 22) | 5 → 18 (6 → 20) | 31 → 41 (35 → 44) |
  | Relief, final | 51.2 % | 25.6 % | 33.5 % | 25.7 % |
  | Grid energy, final kWh/yr (old) | 2300 (2666) | 3540 (3908) | 3172 (3540) | 7251 (7779) |

  Energy balance closes to 1.1e-14. The F_mm fit uses only E6 and is unchanged.
- **E6 unchanged.** Rerun with `--forcerun`; every output, figures included, is
  byte-identical (E6 imports no model parameter that v1.1.0 changed).
- **E1, E3, E4, E8 proven unchanged.** All 368 files under `results/`, `routes/` and
  `twin/exchange/` were hashed before the rework. Afterwards only the E0, E2 and E5 outputs
  and `results/p0/legacy_sha256.ok` differ. E3 and E4 were rerun into a scratch directory
  with the new parameters and are byte-identical to the frozen results; `snakemake -n`
  schedules nothing. Their PV path reads only η_pv, κ, β and the cell-temperature rise,
  which v1.1.0 does not change.
- **Proposed** for the journal: quote the v1.1.0 numbers above throughout; describe B0 as
  "satellite-derived hourly TMY" for all three cities.

## 2026-10-25 · P8 / E8 Mapillary SVF, P8-visual, Figure 3

Sources: `results/e8/{table_e8_svf.csv, summary_e8_svf.json, fig13b_svf.png}` (rules
`e8_mapillary_fetch`, `e8_mapillary_svf`, frozen `configs/experiments/e8.yaml`),
`twin/visual/`, `twin/unity/SOLARIS-Twin/Assets/SolarisTwin/Visual/`, `twin/unity/CREDITS.md`.

- **Mapillary SVF run: 8 panoramas, not 30.** Only 7 on R-DENSE and 1 on R-MIXED are within
  10 m of the route and at least 250 m apart. The limit is coverage: R-DENSE's 140 nearby
  panoramas sit in 7 clusters, R-MIXED's 6 in one. All 8 carry Mapillary's sky segmentation
  and were captured in January 2026. The config was not changed.
- **Result (buildings + trees, camera 2.0 m above the DEM).**

  | Set | n | MAE | RMSE | Bias (engine − image) | r |
  |---|---|---|---|---|---|
  | All panoramas | 8 | 0.171 | 0.360 | −0.134 | 0.29 |
  | Without the bridge-deck panorama | 7 | **0.054** | **0.088** | −0.011 | **0.92** |

  - Buildings only differs by less than 0.001; the 1.5–2.5 m height sweep by less than 0.01.
  - **The one miss is explained, not an engine error.** At Central Avenue, lat 33.429, the
    panorama (SVF 0.993) was taken on the deck of bridge way 37439183 (DSM 6.4 m above the
    DEM). R-DENSE passes underneath: the frozen trace has `z_road` = DEM and `covered`
    there. The engine, evaluated at DEM + 2 m, sees the deck (SVF 0.003), which is right
    for the route.
  - The largest remaining gap is 0.21 (one R-DENSE point, engine more obstructed).
  - **Proposed:** "Against eight Mapillary street-level panoramas, the engine's sky view
    factor has MAE 0.054 and r = 0.92 (n = 7); the eighth panorama was taken on an overpass
    the route passes under." Small n: report it as a plausibility check, not a validation.
  - Attribution: imagery and segmentation © Mapillary contributors, CC BY-SA 4.0.
- **P8-visual (display only; no number changes).** The Playback scene gained a dashboard,
  maps, SUMO background traffic and signals, sound, camera modes, a trip picker, sky with a
  sun disc and a photo mode. Background traffic comes from a visual-only SUMO re-run that
  reproduces every frozen R-DENSE ego row exactly. Car models: "Generic passenger car pack"
  by comrade1280 (CC BY 4.0); signal kit built in Blender. Credits in `twin/unity/CREDITS.md`.
  `twin/visual/verify_frozen.py` proved after every change that tests, Snakemake and the
  TwinBatch output were unchanged.
- **Figure 3 moment fixed.** "Unity render of R-DENSE with shadows on the skin": R-DENSE
  forward 08:00, medium traffic, 21 December, 08:03:52 MST. Building shadow covers 42 % of
  the roof, 69 % of the right side and 30 % of the tailgate (frozen E8 visibility); sun 5.7°
  in the ESE. Rendered with the analysis geometry in shadows-only mode under Google tiles;
  the caption must credit Google and Cesium (shown in the image).

## 2026-10-19 · P8 / E8 Unity twin and validation

Sources: `twin/unity/SOLARIS-Twin/Assets/SolarisTwin/`, `twin/unity/README.md` (Section 6
walkthrough), `src/solaris/twin_io/`, `src/solaris/imagery/mapillary.py`,
`configs/experiments/e8.yaml`, `results/e8/` (rules `e8_export`, `e8_unity`,
`e8_twin_agreement`, `e8_mapillary_fetch`, `e8_mapillary_svf`).

- **Unity twin built headless (author decision).** Unity 6000.3.6f1 from the Universal 3D
  (URP) template, with Cesium for Unity 1.26.0, glTFast 6.20.0 and Recorder 5.1.7.
  - The P3 tiles are imported as assets with glTFast (author decision, guide step 5): 140
    surface + 140 tree tiles around R-DENSE plus the 1 km shading reach.
  - glTFast mirrors the x axis on import; the scene root undoes it with a 180° turn. The
    flip is detected from the tile bounding boxes, not assumed.
  - `Library/` is a junction outside OneDrive.
  - PhysX warns about Delatin triangles longer than 500 m on 8 flat tiles. The Embree
    comparison below shows it does not affect the rays.
- **Ground control passes.** At five NGS pavement marks in the corridor, Unity's surface
  lies within 0.14 m of the lidar DSM (limit 0.5 m). It equals the Embree height of the
  same meshes to the millimetre.
- **E8 Unity vs Python (120 R-DENSE trip-dates, 15.5 M sample-seconds valid in both).**

  | Pair | Per-sample agreement | Trips within 2 pp | Max lit-fraction difference |
  |---|---|---|---|
  | Python raster vs Unity | **99.14 %** (gate ≥ 97 %) | 119 / 120 | 2.37 pp |
  | Embree on the same meshes vs Unity | 99.994 % | 120 / 120 | 0.02 pp |
  | Python raster vs Unity, beyond ±1° of the horizon line | 99.69 % | 120 / 120 | 0.65 pp |

  - **The one trip outside 2 pp is explained.** R-DENSE southbound at 14:00 on 21 March
    differs by 2.37 pp; three more southbound 14:00 trips sit at 1.5–2.0 pp.
  - The cause is surface representation, not Unity: Embree on the same meshes reproduces
    Unity to 0.02 pp.
  - Mechanism: the raster engine treats each 0.5 m pixel as a flat-topped column, while the
    mesh interpolates between pixel centres and so rounds roof edges by up to half a pixel.
  - Rays that graze a roof edge change state between the two. Mostly the raster says
    building and the mesh says lit (58 % of disagreements, against 25 % the other way), so
    Unity's lit fraction is on average 0.38 pp higher.
  - The ±1° horizon-line band (E1's convention) is 3.2 % of sample-seconds but holds 65 %
    of the disagreements. On the afternoon southbound trips the car drives along building
    shadow edges for long stretches, which doubles its share of the band.
  - Outside the band every trip is within 0.65 pp.
  - The paper should report both rows and this mechanism. **Proposed:** "Unity and Python
    agree on 99.1 % of sample-seconds; trip lit fractions agree within 2.4 pp, and within
    0.65 pp outside ±1° of the horizon line."
- **Mapillary SVF comparison: built, not yet run** (run 2026-10-25, see above). The module,
  rules and tests exist.
  - Panoramas come from Graph API v4, 15 per route on R-DENSE and R-MIXED.
  - The sky mask comes from Mapillary's own `nature--sky` segmentation (vector tiles, decoded
    in-repo).
  - SVF is computed with the same cosine-weighted definition as the engine.
  - The live fetch needs `MAPILLARY_TOKEN` (open). E8's "SVF error reported" item is
    pending until then.
- **Open author items (not computable here).** The literature bracket (Hoth et al., Berlin;
  San José et al.; refs [12], [14]); and asking ASU's heat-research groups for a mobile
  radiation transect in the AOI. Until measured data exist the paper says "cross-verified,
  simulation-based digital twin", not "physically validated".
- **Render inputs exported.** The HUD PV for R-DENSE 08:00 on 21 December (TMY, case C) has
  a mean of 46 W and a peak of 78 W. Display only.

## 2026-10-18 · P7 / E5, E6 annual waterfall and electrical mismatch

Sources: `configs/schedules/archetypes.yaml`, `configs/experiments/e5.yaml`, `e6.yaml`,
`configs/vehicle/electrical_p0.yaml`, `src/solaris/trajectory/schedules.py`, `src/solaris/annual.py`,
`src/solaris/pv/{electrical,series}.py`, `src/solaris/shading/parked.py`, `results/e5/`,
`results/e6/` (rules `e6_mismatch`, `e5_annual`).

- **Archetypes (author decisions).** Each archetype keeps the demand of its B0 scenario, driven
  every day, so the waterfall changes only the harvest:
  - A1–A3 use Scenario II (50 km/day, WLTP city) with trips at 08:00 and 17:00, and start from
    B0 II (f_ss 0.779).
  - A4 uses Scenario I (100 km/day, WLTP combined) with trips at 08, 10, 12, 14 and 16 h, and
    starts from B0 I (0.389).
  - On weekends, daytime parking moves to the evening site.
  - The 17:00 trip replays the frozen 16:00 SUMO traces one hour later (P6 stays frozen).
  - Each trip hour drives the conference time split, drive_fraction × 3600 s, so driving and
    parked seconds close to 3600 in every hour. The routes share that time in order; each
    replays its medium-demand trace, out then back.
  - Parked headings are averaged: P2 (curb) N/S, the other sites N/E/S/W.
- **E6 string model (placeholder layout).**
  - Each facet is one module on its own MPPT input. A cell is one 0.25 m facet sample, and the
    cells form three bypass-diode substrings.
  - Cell parameters: CEC SunPower SPR-X22-360 (22.1 %), per cell and area-scaled; pvlib
    bishop88 with reverse-bias breakdown.
  - **Gate passes:** under uniform light the string MPP equals n_cells × the cell MPP within
    7 × 10⁻⁵ (limit 10⁻³).
- **E6 result: mismatch is the steepest loss per shaded cell.**
  - One shaded cell already sends its substring through the bypass diode: F_mm is about 0.73
    at s ≈ 0.03 and falls to about 0.3 at s = 0.3–0.6.
  - Fit (energy-weighted, driving and parking weighted equally; R² 0.84):
    F_mm = 1 − 1.490 s^0.462 (1 − s)^0.578.
  - A two-parameter polynomial, 1 − s(1 − s)(a + bs), was tried first and rejected. It missed
    the shoulder at small s and understated the loss by 0.6 points (driving) and 1.2 points
    (parking).
  - Energy-weighted F_mm: R-DENSE trips 0.958; P2 curb 0.96; P3 tree-dappled driveway 0.56–0.73.
  - **The size depends on the placeholder layout** (three bypass diodes per facet module,
    0.25 m cells). The paper must state this. More diodes or per-substring MPPT would reduce it.
- **E5 energy balance closes.** Three checks run for every archetype × weather × step:
  1 s / 5 min energy vs hourly bins; driving + parked seconds = 3600 in every hour; and the SoC
  loop's pack balance. The worst residual is 1 × 10⁻¹⁴ (limit 10⁻³). Step B0 reproduces Table B0
  exactly.
- **E5 headline waterfall (Phoenix, measured TMY), f_ss:**

  | Step | A1 commuter | A2 downtown street | A3 downtown shade canopy | A4 fleet 100 km |
  |---|---|---|---|---|
  | Table B0 | 0.779 | 0.779 | 0.779 | 0.389 |
  | + trip hours | 0.780 | 0.780 | 0.780 | 0.390 |
  | + Perez chain, Faiman | 0.782 | 0.782 | 0.782 | 0.394 |
  | + facets (schedule headings) | 0.634 | 0.634 | 0.632 | 0.320 |
  | + parking shade | 0.517 | 0.288 | 0.393 | 0.252 |
  | + driving buildings | 0.509 | 0.272 | 0.377 | 0.243 |
  | + driving trees | 0.507 | 0.271 | 0.376 | 0.242 |
  | + electrical mismatch | **0.479** | **0.239** | **0.313** | **0.239** |
  | Charges/yr, B0 → final | 6 → 15 | 6 → 22 | 6 → 20 | 35 → 44 |
  | Balanced relief, final | 47.9 % | 23.9 % | 31.3 % | 23.9 % |
  | Grid energy, final (kWh/yr) | 2666 | 3908 | 3540 | 7779 |

  - Facets (−0.15) and parking (−0.12 to −0.35) carry the loss, as the guide expected (risk
    table: "facets and parking carry C1–C3").
  - Driving shade costs 0.01–0.02 and trees under 0.002.
  - Grid energy is not monotonic in harvest (A4: mismatch 7779 < trees 7797 kWh) because of
    the recharge-to-80 % policy (see the B0 note).
- **Sub-hourly sensitivity (A1, A2; final f_ss).**

  | Run | A1 | A2 |
  |---|---|---|
  | TMY, hourly | 0.479 | 0.239 |
  | NSRDB 2023 averaged to hours | 0.476 | 0.238 |
  | NSRDB 2023 at 5 min | 0.477 | 0.239 |

  - Year effect: +0.003 / +0.002.
  - TMY interpolation limit: hourly data understates f_ss by 0.001 (final step) and by at most
    0.004 at the open-sky chain step (0.5 %), because each hour's DNI is held while the sun
    moves.
  - Hourly TMY is adequate for the annual waterfall.

## 2026-10-18 · P6 / E3, E4 routes, traffic, driving and parking shading

Sources: `routes/select_routes.py`, `routes/v2/` (MANIFEST), `src/solaris/trajectory/`,
`results/p6/`, `results/e3/`, `results/e4/`, `results/p3/freshness_applied.json`
(rules `routes_select`, `sumo_traces`, `e3_driving`, `e4_parking`).

- **Finding, power lines in the DSM (P3 corrected).** E3 showed 15–27 % beam shading on the
  most open route at noon. The cause was overhead power lines, poles and signal arms along
  the arterials. The lidar sees them as 1-pixel lines about 10 m up; joined into long blobs,
  they passed the 4 m² filter and acted as walls. Height-rule structures narrower than
  1.5 m are no longer buildings (morphological opening; footprint buildings and strips
  joined to them are kept). Every P3 product, E1 and the routes were rebuilt. "Demolished"
  freshness candidates fell from 102 to 57.
  The author's 26 confirmations carry over:
  - Most matched a candidate within 1–20 m.
  - One rejection lost its candidate, so there is nothing to apply.
  - Two demolitions use the lidar blob at the confirmed spot, because their candidates fell
    below the thresholds once the wires were removed.

  The re-mapping is logged in `results/p3/freshness_applied.json`. Reason: a classification
  artefact that biased every shading result on arterials.
- **Routes v2 (v1 superseded).** routes/v1 had been selected on the DSM with power-line
  walls. routes/v2 applies the same rule to the corrected DSM: every named trunk / primary
  / secondary arterial in the AOI, 45,601 points at 10 m, 128 candidate 8 km windows.
  - **Open:** Southern Ave (E–W, mean SVF 0.961).
  - **Dense:** Central Ave (N–S, 0.740; overlaps 57 % of the guide's seed loop).
  - **Mixed:** 19th Ave (N–S, mean 0.902, highest variance in the median band).
  - **R-TUNNEL:** the I-10 Deck Park Tunnel (5.6 km, 822 m covered), a covered-segment check
    outside the E3 matrix.

  v1 picked the same three streets, so the selection is robust to the fix. The guide's seeds
  (Baseline Rd, Camelback Rd) were not the metric's extremes, and the paper uses the
  measured choice.
- **Parking sites** (chosen from SVF by the guide's criteria):

  | Site | Description | SVF |
  |---|---|---|
  | P1 | open lot near Chase Field | 0.95 |
  | P2 | Central Ave west curb between Adams and Monroe, a car-width off the building face | 0.336 |
  | P3 | Encanto–Palmcroft driveway, canopy 2.5 m away | 0.48 |
  | P4 | top deck of a 19 m downtown garage | 0.91 |
  | P5 | the P1 stall under a modelled 4 m × 3 m × 6 m shade roof | — |

  P2 needed three corrections: open ground only, a minimum 4 m off the building face, and
  the avenue's own axis (OSM merges ways that jog onto couplets). Without them, the
  minimum-SVF rule had picked points inside arcades and on sidewalks hugging walls.
- **SUMO traces.** SUMO 1.28 runs in its own conda env. The network comes from OSM
  (motorway to tertiary, guessed signals), with three demand seeds (randomTrips periods 6,
  3 and 1.5 s) and 5 departures from 08:00 to 16:00, giving 120 ego traces at 1 Hz with 0
  teleports. Ego routes chain shortest paths between via points every 400 m along the
  frozen route. sumolib's map matching gave undrivable edge sequences through downtown
  couplets: 70–90 min trips with 300 s teleports. Trip times vary only modestly across demand seeds
  (a few percent to ~9 %), so the arterials stay below saturation even at high demand; the paper
  states this.
- **E3 driving (360 trips: 3 routes × 2 directions × 5 departures × 4 days × 3 demand seeds;
  1 Hz).** PV energy relative to open sky, matching TMY day (clear sky in brackets):

  | Route | Buildings (B / A) | Buildings + trees, τ = 0.03 (C / A) | Beam-shaded time (C) |
  |---|---|---|---|
  | R-OPEN | 0.93 (0.91) | 0.91 (0.89) | 10 % |
  | R-MIXED | 0.90 (0.88) | 0.90 (0.87) | 12 % |
  | R-DENSE | 0.72 (0.68) | 0.71 (0.67) | 32 % |

  - Trees cost a further 0.5–2 %; raising τ to 0.3 recovers less than half of that.
  - Shading peaks at the 08:00 and 16:00 departures and on 21 December. On R-OPEN at noon it
    is 2–5 % (intersections, overpasses).
  - R-TUNNEL's covered seconds (62–71 s) block beam and sky as designed.
  - Correction during the run: case B had treated trees as opaque for the beam. It now
    ignores trees (τ = 1), and a test asserts A ≥ B ≥ C on every trip.
- **E4 parking passes.** SOLWEIG agreement at P1–P3 is ≥ 96.7 % (required ≥ 95 %). Annual
  F_park, averaged over headings (τ = 0.03):

  | Site | F_park |
  |---|---|
  | P1 open lot | 0.94 |
  | P2 canyon curb | 0.32 |
  | P3 tree-shaded driveway | 0.45 |
  | P4 garage deck | 0.88 |
  | P5 shade canopy | 0.64 |

  Heading moves F_park by up to 0.05 at P2 and 0.10 at P3.

## 2026-10-18 · P5 / E2 facet orientation, open sky

Sources: `configs/vehicle/solaris_p0.yaml`, `src/solaris/vehicle/`, `src/solaris/pv/`,
`tests/test_vehicle.py`, `results/e2/table_e2.csv`, `results/e2/table_e2_facets.csv`,
`results/e2/summary_e2.json`, `twin/exchange/facet_samples.csv` (rules `e2_facets`, `facet_samples`).

- **Skin layout: the guide's placeholder (author decision).** Roof 4.4 m² at 2°, hood 1.6 m²
  at 10°, tailgate glass 0.6 m² at 60°, two side panels of 2.5 m² at 85°, sampled on a
  0.25 m grid. The intended layout is unconfirmed, so the paper must label this layout a
  placeholder and report case 2d (roof only) as the bound.
- **E2 gate passes.** Case 2b, the 11.6 m² skin laid horizontal through the new irradiance
  chain, equals 2a within −0.031 % PV energy and −0.030 % f_ss in both scenarios (limit
  ±0.5 %). The chain is pvlib Perez G_f at the TMY's own stamps, with solar position from SPA.
- **Definition of 2b (author decision).** 2b keeps the conference cell-temperature rule
  (T + 25 K per kW/m²). Faiman cell temperature enters as its own step, 2b+F: +0.55 %
  (Scenario II) and +0.60 % (Scenario I) PV energy, because pvlib's open-rack coefficients
  (u0 25, u1 6.84) plus vehicle speed cool the cells more than the conference rule. With
  Faiman inside 2b the gate would be missed by 0.02–0.06 points. Reason: the gate tests the
  irradiance chain, and the E5 waterfall must show the thermal change separately.
- **The headline correction: facet orientation.** On the measured TMY, with the
  heading-averaged placeholder skin (case 2c):

  | Scenario | f_ss, conference flat GHI (2a) | f_ss, facet skin (2c) | f_ss, roof only (2d) | Charges/yr (2a → 2c → 2d) |
  |---|---|---|---|---|
  | II, 50 km/day | 0.779 | **0.635** | 0.314 | 6 → 10 → 20 |
  | I, 100 km/day | 0.389 | **0.317** | 0.157 | 35 → 39 → 48 |

  F_geo = E_facets / E_flat = 0.805. Balanced grid relief (Scenario II) falls from 77.9 % to
  63.5 %. Each facet's incident irradiation relative to GHI, averaged over headings:
  roof 1.00, hood 0.99, tailgate 0.74, side panels 0.56. Parked or driven facing N or S, f_ss
  is 0.652; facing E or W, 0.616. Reason: workflow guide Sec. 0, item 2 (a vertical panel is
  not GHI).
- **Thermal sensitivity.** Body-bonded coefficients lower 2c's f_ss (Scenario II) to 0.627
  (close-mount, u0 20, u1 6) or 0.591 (semi-integrated, u0 20, u1 0). The journal default
  stays pvlib's Faiman default, as the guide specifies.
- **Headings in 2c.** 2c averages 36 headings because schedules A1–A4 arrive in P7, which
  will replace this with schedule headings (author decision).
- **Core extension.** `core.simulate` gained `pv_kwh=`, an 8760-h PV series that replaces
  the flat-GHI model. Without it the core is unchanged: Table B0 regenerates byte-identical,
  and a test checks the hook bit-identical against the conference formula.

## 2026-10-18 · P4 / E1 shading engines verified

Sources: `src/solaris/shading/`, `src/solaris/pv/irradiance.py`, `configs/experiments/e1.yaml`,
`tests/test_shading.py`, `results/e1/table_e1.csv`, `results/e1/summary_e1.json`
(rule `e1_verification`).

- **E1 passes: 40 of 40 checks.** The guide's E1 thresholds are all met (Sec. 5):
  - **Sun position.** pvlib SPA is within 2 × 10⁻⁶° of the NREL SPA reference vector. Against
    NOAA's solar-calculator algorithm at five Phoenix times it is within 0.008° (angle
    between the sun vectors).
  - **Transposition.** An unshaded horizontal facet returns GHI to 1 × 10⁻¹³ W/m², and a
    vertical south facet matches pvlib's Perez total to 3 × 10⁻¹³ W/m².
  - **Shadow length.** At α = 15°, 30° and 60°, points at H/tan α ± 1 m from a 20 m box are
    classified correctly by the raster horizon engine, the raster shadow map and the mesh engine.
  - **Canyon SVF.** At H/W = 0.5, 1 and 2 the raster engine is within 0.002 of
    cos(arctan(2H/W)) and the mesh engine within 0.004 (tolerance 0.01).
  - **Raster vs mesh**, on 1,000 random downtown points (1 km², Central Ave towers) under 43 sun
    positions across the solstices and equinoxes: beam agreement is 99.6 %, against ≥ 98 %
    required, after excluding 3 % of cases within 1° of a horizon line. Mean |ΔSVF| is 0.008
    (median 0.005, p95 0.023), against < 0.02 required.
  - **SOLWEIG** (UMEP 3.0 Shadow Generator) on the same 1 km² at 08:00, 12:00 and 16:00 on the
    four days: pixel agreement is 98.0–99.3 %, against ≥ 95 % required. Our engine shades
    −0.03 to +1.0 percentage points more pixels than SOLWEIG.

  Reason: the E1 gate; annual runs may now start (CLAUDE.md).
- **Method: raster engine.** The engine marches horizons over dsm.tif (buildings, terrain,
  bridges) and over max(dsm, dem + cdsm) (trees opaque). It uses 360 azimuth bins with a
  0.5° elevation mask, out to 1,000 m, in half-pixel steps to 50 m and then steps of 0.5 % of
  the distance. Azimuths are rotated per point by the meridian convergence (−0.59° downtown).
  The mesh engine casts Embree rays against the P3 .glb tiles in the true-north ENU frame. It
  needs no convergence correction, so the cross-engine agreement checks the correction independently.
- **Interpretation of "|ΔSVF| < 0.02".** It is applied to the mean over the 1,000 points.
  Individual points differ by up to 0.16. Reason: the guide does not say whether the
  threshold is per point or on average.
- **Cross-engine sample: points 1 m or more from any building.** A point within 0.5 m of a
  facade sits inside the mesh's wall slope: heightfield vertices lie at pixel centres, so
  every upward ray hits the wall and the mesh reports SVF 0 where the raster gives up to
  0.39. No vehicle roof can be that close to a wall. The same exclusion must apply in E8
  (Unity uses these meshes). Reason: a mesh-representation artefact, not a shading difference.
- **SOLWEIG setup.** `solweig` is not on PyPI, so the reference is UMEP for Processing 3.0 in
  QGIS 3.44, run through `qgis_process`. UMEP's daily-shading routine fails under QGIS's
  numpy 2.4.6; two lines were patched locally, as recorded in `shading/solweig.py`. SOLWEIG
  uses 3 % canopy transmissivity and a 25 % trunk zone, and our shadow map uses the same
  trunk zone for this comparison.

## 2026-10-18 · P3 freshness confirmed

Sources: `configs/site/freshness_v1.yaml`, `results/p3/summary_geometry.json` (rule `geom_dsm`).

- **City model updated to the present.** The author checked the 45 tallest and largest of the
  204 freshness candidates against current imagery (Esri World Imagery, QGIS):
  - **14 buildings added.** They are burnt into `dsm.tif` as footprint × floors × 3.5 m.
    Among them are a 23-floor tower at 33.4572, −112.0758 and an 18-floor block at
    33.4549, −112.0732, both on R-DENSE.
  - **12 structures demolished**, lowered to the DEM. One of them is a 2020–21 tower crane
    whose 110 m jib the lidar recorded beside a building under construction (33.4473, −112.0702).
  - **19 rejected:** standing bridges and their railings, parking decks, dense trees, a
    glass roof and a tall palm.
  - **159 candidates were not reviewed** and stay as in the lidar.

  The meshes were rebuilt from the updated `dsm.tif`. Reason: guide Sec. 2 step 8; the
  paper reports this list.
- **Method change.** A confirmed addition only raises the DSM, as max(lidar DSM, ground +
  floors × 3.5 m). It never lowers taller lidar structures inside its footprint: candidate
  A-E400317-N3706332 holds a 38.9 m parking structure inside a 4-floor footprint. Reason:
  the step 8 burn must not delete standing structures.
- **Finding, freshness detector.** Of the 16 rejected "demolished" candidates, 8 are bridges
  or bridge railings. The OSM bridge polygons, buffered to tag widths, are narrower than the
  lidar decks, so deck edges survive the bridge mask. Shading is unaffected, since bridges
  stay in the DSM; only the candidate list is noisier.

## 2026-10-16 · P3 geometry

Sources: `src/solaris/geometry/`, `geom/README.md`, `tests/test_geometry.py`,
`results/p3/summary_geometry.json`, `results/p3/table_ground_control.csv`,
`results/p3/table_freshness.csv`, `twin/exchange/enu_origin.json` (rules `geom_*`).

- **City model built.** The AOI is the bounding box of the seed routes and parking sites
  plus 1 km: 238 km², 952 tiles of 500 m (author decision: full box rather than corridors).
  USGS 3DEP AZ_MaricopaPinal_2020 gives 5.28 billion points after noise and withheld
  points are removed, 22.2 points/m². `dsm.tif`, `cdsm.tif` and `dem.tif` are 0.5 m,
  EPSG:26912 + NAVD88. Classes: 25.4 % building, 4.4 % tree, 70.2 % ground. DSM holes
  (no return) cover 0.75 % and take the DEM, flagged in `dsm_holes.tif`. Sources: NAIP
  2021 (flown 14 Oct–12 Nov 2021, matching the lidar), Overture release 2026-09-23.1
  (135,145 buildings), OSM covered ways (911 bridges, 481 covered, 364 tunnels).
- **Vertical datum checked.** The EPT carries NAVD88 heights, not ellipsoidal ones (ground
  downtown 331.7 m). Against 87 NGS marks with adjusted heights, DEM − mark has median
  −0.11 m and MAD 0.14 m; 69 % agree within 0.5 m. The 22 marks off by more than 1 m sit on
  structures or have hand-held positions; they are flagged in the table, not dropped.
- **Unity frame.** The ENU origin is Central Ave & Washington St: ground 331.66 m NAVD88,
  301.74 m ellipsoidal (GEOID18). The meshes have 193 M surface faces and 55 M tree faces
  (0.25 m Delatin error), 5.3 GB of `.glb`. Raycasts under bridges need
  `Physics.queriesHitBackfaces`.
- **Deviation from the guide, tree height cap.** Pixels taller than 35 m are never trees.
  NAIP's relief displacement paints tower walls green, which produced "trees" of up to
  77 m downtown; the tallest real trees here are palms of ~33 m. Reason: step 4 as written
  misclassifies tower edges.
- **Deviation from the guide, DSM gridding.** The DSM and HAG keep each return in its own
  0.5 m cell (PDAL binmode). PDAL's default search radius spreads roof maxima into
  neighbouring cells, which widens every building by 0.5 m. Reason: footprint accuracy for shading.
- **Deviation from the guide, covered points.** A point driving on a bridge is not covered
  by that bridge, and the DSM − DTM rule measures from the road surface: the bridge deck
  for a point on a bridge. Taken literally, step 6 would tag every bridge crossing as a
  tunnel. Reason: step 6 is ambiguous for vehicles on overpasses.
- **Freshness list (step 8), pending author confirmation.** 204 candidates in 250 m route
  corridors, all at least 8 m tall: 102 *added* (current footprint, little lidar height
  under it; the largest is a 76 m tower on R-DENSE at 33.4572, −112.0758) and 102
  *demolished* (lidar structure ≥ 400 m² outside every footprint, grown by 3 m, and every
  bridge; many will be unmapped parking garages that still stand). Thresholds were set
  on a ten-tile trial, where the raw comparison flagged 464 blobs downtown, mostly shade
  canopies, rooftop structures and tower edges. `dsm.tif` equals the lidar-epoch DSM until
  confirmations are entered in `configs/site/freshness_v1.yaml`. The confirmed list is
  reported in the paper.

## 2026-10-16 · P2 weather

Sources: `src/solaris/weather/`, `tests/test_weather.py`, `results/p2/summary_weather.json`
(rules `weather_tmy`, `weather_conus_5min`, `weather_check`).

- **Weather inputs downloaded and pinned.** NSRDB GOES TMY v4 tmy-2023 (cell 323705,
  hourly, SHA-256 `a44db2d2…ca9a`) and GOES CONUS v4 2023 5-min (SHA-256 `256f0e8a…feca`),
  both PSM v4.0.1 in local standard time, cached in `data/raw/nsrdb/`. The downloaded TMY's
  GHI, DNI, DHI and temperature are identical to the file behind Table B0, so B0 stands.
  Reason: P2; the E5 sub-hourly sensitivity needs the 5-min year.
- **The 5-min year comes from a neighbouring cell.** The CONUS v4 grid cell nearest the site
  is 518064 at 33.46/−112.07, about 1.4 km from the TMY cell 323705. Its 2023 GHI is
  2132.9 kWh/m², against 2110.0 for the TMY. The E5 sensitivity must state both the cell
  and the year. Reason: NSRDB serves the two products on different grids.
- **Time convention fixed.** All series use America/Phoenix (UTC−7 all year). Stamps keep
  NSRDB's Minute column: :30 for the TMY and :00…:55 for the 5-min year. pvlib SPA at those
  stamps reproduces NSRDB's own solar zenith within 0.06° (5-min) and 0.24° (TMY), while a
  5-min slip gives ≥1.5° and a 30-min slip ≥6.8°. TMY rows are relabelled onto 2023; the
  TMY months come from 2014–2023. Reason: workflow guide, weather timestamp convention.
- **Finding, TMY month seams.** NSRDB stitches TMY months in UTC. In the local-time file the
  last local hours of some months come from another source day: 32 of 8760 rows, sun
  position off by up to 0.24°. The irradiance values are unchanged. No effect on hourly
  energy totals; noted for the E5 interpolation-limit statement.

## 2026-10-16 · P1 / E0 author decisions

- **Grid relief: energy-balanced definition adopted.** The journal reports relief as
  (harvest − curtailed)/demand, which closes the pack energy balance, instead of the
  conference (demand − grid)/demand. Table B0, measured: 77.9 % (Scen. II, 4055 kWh/yr) and
  38.9 % (Scen. I). Paybacks on the balanced savings are now in B0:
  full 14.7 yr / PV-only 6.9 yr for both scenarios (conference definition: 14.4 / 6.7 and
  14.3 / 6.7). Reason: author decision; the conference definition counts the pack's
  year-end deficit (94 kWh) as solar.
- **London measured-hourly values dropped.** The PVGIS London TMY will not be supplied. The
  5 London measured-hourly values (Table IV T2 0.48/0.23, PVGIS GHI 1050.7,
  −6.2 %/12.1 % MAPE) stay unverified and are not carried into the journal. Reason: author
  decision; the journal baseline is Phoenix only.

## 2026-10-16 · P1 / E0 reproduce and reconcile

Sources: `configs/experiments/e0.yaml` (printed values), `tests/test_regression_v1.py`,
`results/e0/table_b0.csv`, `results/e0/table_b0_pareto.csv` (rule `e0_measured`).

- **Conference paper reproduced.** 98 numbers printed in the paper (Tables I–VI, TEG,
  WLTP, Table IV, Sec. IX-A, design inversion, Pareto, sensitivities, Sec. XVIII) are
  asserted against the legacy module and the refactored `solaris.core`. 93 pass to
  the printed precision. 5 London measured-hourly values (Table IV T2 0.48/0.23,
  PVGIS GHI 1050.7, synthetic error −6.2 %/12.1 % MAPE) are skipped until the
  PVGIS 5.2 London TMY (51.526/−0.129, 2005–2023) is supplied. Reason: E0 pass condition.
- **Refactor is bit-identical.** `solaris.core` reproduces every legacy output, including
  all 8760-h SoC traces, with maximum difference 0.0 (test tolerance 1e-9).
- **Measured input pinned.** NSRDB TMY-2023 local-time file, SHA-256
  `a7e851c33c58b88cd18459321a4630bfc4486297e518e18fbeccd21d6a3e687a` (2110.0 kWh/m²,
  5.781 PSH, 23.2 °C). A UTC-stamped copy of the same data, shifted by 7 h, is rejected
  by `core.load_tmy`. Reason: the SoC loop indexes local hours, and the legacy loader
  would silently accept UTC stamps.
- **Sec. IX-A decomposition explained.** The printed split (0.055 magnitude + 0.045
  distribution) was not emitted by `solaris.py`. It reproduces (0.0549 + 0.0447) when the
  magnitude step rescales the synthetic climate to the TMY's own annual PSH and mean T
  (5.781, 23.2 °C). With the Global Solar Atlas values (5.807, 23.1 °C) the split is
  0.050 + 0.049. It is now emitted by `conference_values()`. The journal must state which
  definition it uses.
- **Correction, Sec. XIII η_regen.** "0.60 → 0.72 shifts f_ss by < 0.03" holds only for
  Scenario I (combined cycle; 0.011–0.021). For Scenario II (city cycle) the shift is
  0.033–0.054 (Phoenix 0.054), larger than the suspension sweep (0.019). The lever ordering
  "κ_pv ≫ η_regen ≈ suspension" is wrong for light use; it should be
  κ_pv ≫ η_regen > suspension.
- **Table B0 frozen (Phoenix, measured hourly TMY).** These replace the synthetic-climate
  values the conference paper used as headline numbers:

  | Metric | Conference (synthetic) | B0, Scen. II 50 km/day | B0, Scen. I 100 km/day |
  |---|---|---|---|
  | f_ss | 0.88 / 0.44 | 0.779, moderately solar-assisted | 0.389, grid-dependent |
  | charges/yr (no solar) | 6 (28) / 32 (57) | 6 (28), −79 % | 35 (57), −39 % |
  | grid energy, kWh/yr | — | 1058 | 6298 |
  | relief, conference definition | 80 %, 4198 kWh | 79.7 %, 4150 kWh | 39.8 % |
  | relief, energy-balanced | — | 77.9 % | 38.9 % |
  | payback full / PV-only, yr | 14.2 / 6.6 | 14.4 / 6.7 | 14.3 / 6.7 |
  | A_req (Eq. 2), m² | 13.6 / 27.3 | 15.4 | 31.0 |
  | D_max, km/day | 40.6 | 34.5 | 30.9 |
  | f_ss at κ_pv = 0.60 | 0.67 | 0.59 | 0.30 |
  | f_ss at 15 m² (Sec. XII) | 1.13 | 1.00 (0.999, quasi-self-sufficient) | — |

  Synthetic-climate values to replace or relabel in the journal: Sec. XVIII example
  (0.88, 6), Table VI, Sec. X (13.6 m², 40.6 km), Sec. XII (1.13, ~850, 853 → 705 kWh),
  Sec. XIII κ_pv range (0.67–0.88). On measured data the 15 m² grid energy is
  319/427/180 kWh for 150/200/250 kWh packs. That is not monotonic in capacity, because
  of the recharge-to-80 % policy, so the "+100 kWh of pack saves ~17 %" claim does not carry over.
- **Finding, grid-relief accounting.** The conference relief, (demand − grid)/demand,
  ignores the pack's net change in stored energy over the year. The pack ends 94 kWh
  (measured) or 161 kWh (synthetic) below its initial 90 % SoC, and that energy is counted
  as solar. This is why measured relief (79.7 %) exceeds measured f_ss (0.779), which
  contradicts Sec. XI. B0 now also reports an energy-balanced relief, (harvest − curtailed)/demand,
  and `core.simulate` reports curtailment; a test checks that the pack balance closes.
  **Proposed** for the journal, pending author decision: report the balanced relief.
- **Finding, climate vs grid energy.** In Scenario II the measured climate never fills the
  pack (0 kWh curtailed), whereas the synthetic climate curtails 581 kWh. The 0.10 drop in
  f_ss therefore costs only about 2 kWh/yr of extra grid energy and no extra charges.
  Relief and charge reduction are nearly unchanged by the measured climate; f_ss and the
  design inversion are not.

## 2026-10-15 · P0 bootstrap

- **Conference code frozen.** The conference `solaris.py` was copied byte-identical to
  `src/solaris/legacy/solaris_v1.py`: 28,334 bytes, LF line endings, no BOM,
  SHA-256 `7b30b213d8d89addfe7edcc6a1621caf94505f28ecbdd4eb26badc39152a96d5`.
  Reason: it is the E0 regression baseline. The hash is guarded by
  `tests/test_legacy.py`, the Snakemake rule `legacy_sha256` and a pre-commit hook.
- **Code-availability URL.** The conference paper (Code Availability, ref. [1]) cites
  `github.com/anandsagar-g/solaris-vipv`, which does not exist. The journal version cites
  `github.com/jarvisxys/solaris-vipv`. The legacy module's docstring still carries the old
  URL and stays unchanged under the byte-identity rule. Reason: the placeholder never resolved.
- **Conference parameters recorded.** `configs/base.yaml` holds the constants and defaults of
  `solaris_v1.py`; `tests/test_legacy.py` asserts that each introspectable value equals the
  module. Frozen from this date. Reason: the refactored core (P1) reads parameters from config.
