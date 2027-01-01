# Data dictionary

Both CSVs carry the same **707 active districts** (the 2 undivided parent outlines — Warangal and Jaintia Hills — sit in `DATA['parents']` inside `data/data_709.json` and are excluded from active scoring). Filenames retain the historical `_709` suffix so existing external links do not break.

`districts_709.csv` is a deterministic flat mirror of `data/data_709.json` written by `reproduce.py`. `published_ranking_709.csv` is generated directly from the browser runtime's seeded draws by `tools/make_published_csv.js`: the **638 districts** with `dimensions_measured >= 6` carry bands (`B1` to `B11`), `display_order`, intervals, and top-tenth probabilities; the **69 partial-coverage districts** (`dimensions_measured < 6`) keep their scores and intervals but leave `display_order`, `band`, and `top_tenth_probability` blank.

## `districts_709.csv`

| column | meaning |
|---|---|
| `lgd` | Local Government Directory district code (unique non-null join key for all 707 active districts) |
| `state` | state or union territory name (canonical spelling) |
| `district` | district name |
| `score_default` | composite score 0 to 100 under published default weights (weighted mean over measured dimensions only; no imputation) |
| `score_smoothed` | neighbour-smoothed score (3 passes, weight 0.35 over LGD polygon adjacency; diagnostic only) |
| `rank_default` | ordinal position among districts with `dimensions_measured >= 6` (blank when `dimensions_measured < 6`; never displayed as an ordinal rank on the live page) |
| `dimensions_measured` | how many of the eight dimensions carry a measurement (4 to 8) |
| `population_2011` | Census 2011 population (used as weight in spatial diagnostic only, never in the score) |
| `school_footprint` | `current`, `folded_children`, or `residual_current_boundary` (boundary footprint of the PGI-D school score) |
| `dim_health` | Health dimension score 0 to 100 (null when unmeasured) |
| `dim_shelter` | Housing & sanitation dimension score 0 to 100 (null when unmeasured) |
| `dim_edu` | Schooling (MoE PGI-D) dimension score 0 to 100 (null when unmeasured) |
| `dim_air` | Air quality (PM2.5) dimension score 0 to 100 (null when unmeasured) |
| `dim_climate` | Climate dimension score 0 to 100 (null when unmeasured) |
| `dim_livelihood` | Work & livelihood dimension score 0 to 100 (null when unmeasured) |
| `dim_power` | Power dimension score 0 to 100 (null when unmeasured) |
| `dim_water` | Water dimension score 0 to 100 (null when unmeasured) |
| `ind_stunt` | children under five stunted, per cent (NFHS-5, 2019-21) |
| `ind_underw` | children under five underweight, per cent (NFHS-5, 2019-21) |
| `ind_anaemia` | women 15 to 49 anaemic, per cent (NFHS-5, 2019-21) |
| `ind_inst` | births in an institution, per cent (NFHS-5, 2019-21) |
| `ind_latrine` | households with a latrine within premises, per cent (Census 2011) |
| `ind_tap_census2011` | households whose main drinking water source is a tap, per cent (Census 2011 — feeds Housing, not Water) |
| `ind_water_in` | households with drinking water source within premises, per cent (Census 2011) |
| `ind_elec` | households with electricity for lighting, per cent (Census 2011) |
| `ind_wpr` | work participation rate, per cent of population (Census 2011) |
| `ind_nonagri` | non-agricultural workers, per cent of workers (Census 2011) |
| `ind_rate` | domestic electricity tariff at 200 units/month, Rs/unit (DISCOM tariff orders via power.pras.fun, FY 2026-27) |
| `ind_nonfossil` | non-fossil share of state electricity supply mix, 0 to 1 (CEA via power.pras.fun, estimated) |
| `ind_stage` | stage of groundwater extraction, per cent of annual extractable resource (CGWB 2025, Annexure II) |
| `ind_water_within_bis_pct` | share of assayed CGWB NWDP groundwater samples **within** BIS IS 10500 ceilings (Iron 1.0 mg/L per Amendment 1, Arsenic 0.01 mg/L, Uranium 0.03 mg/L per Amendment 3; exact 2019->2020 clones deduplicated; requires >= 30 valid assays; higher is cleaner) |
| `ind_tap_jjm2024` | share of surveyed rural households with a working tap connection, per cent (JJM Functionality Assessment 2024, rural only) |
| `water_source` | water source tag: `cgwb` (stage and/or NWDP assays present) or `jjm` (JJM rural tap only) |

## `published_ranking_709.csv`

| column | meaning |
|---|---|
| `display_order` | row order on the default page (1 to 638 for banded districts, alphabetical inside each band; blank for the 69 partial-coverage districts with `dimensions_measured < 6`) |
| `lgd` | LGD district code |
| `state` | state or union territory |
| `district` | district name |
| `score_default` | composite score at published default weights (exact match to `data/data_709.json`) |
| `interval_low` | 5th percentile of 200 seeded bootstrap draws (independent dimension/sub-indicator draws) |
| `interval_high` | 95th percentile of 200 seeded bootstrap draws |
| `band` | equivalence band `B1` to `B11` (blank for `dimensions_measured < 6`; every district in `B(n+1)` has `interval_high` strictly below `B(n)`'s anchor lower bound) |
| `top_tenth_probability` | share of the 200 seeded draws in which the district lands in the top decile (blank for `dimensions_measured < 6`) |
| `dimensions_measured` | how many of the eight dimensions carry a measurement (4 to 8) |
| `anchor_district` | `True` for the Band 1 anchor district (highest lower bound), `False` otherwise |

Default weights (`BASE` in `rebuild_data.py`): health 0.18, housing 0.15, schooling 0.15, climate 0.14, air 0.11, work 0.10, power 0.09, water 0.08.
