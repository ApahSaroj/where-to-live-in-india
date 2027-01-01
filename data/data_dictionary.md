# Data dictionary

Both CSVs carry the same 709 districts. `districts_709.csv` copies the payload; `published_ranking_709.csv` is computed output from the page's seeded draws.

## districts_709.csv

| column | meaning |
|---|---|
| `lgd` | Local Government Directory district code, the join key for every source |
| `state` | state or union territory name, as published |
| `district` | district name, with known spellings corrected |
| `score_default` | composite score 0 to 100 under the published default weights, null when no dimension is measured |
| `score_smoothed` | the same score after the neighbour smoothing described in METHODOLOGY.md |
| `rank_default` | place in the default order, 1 highest |
| `dimensions_measured` | how many of the eight dimensions carry a measurement, 0 to 8 |
| `population_2011` | Census 2011 population, a weight in the spatial panel only, never in the score |
| `school_footprint` | `current`, `folded_children` or `residual_current_boundary`, saying what boundary the schooling figure covers |
| `dim_health` | dimension score 0 to 100, null when unmeasured |
| `dim_shelter` | dimension score 0 to 100, null when unmeasured |
| `dim_edu` | dimension score 0 to 100, null when unmeasured |
| `dim_air` | dimension score 0 to 100, null when unmeasured |
| `dim_climate` | dimension score 0 to 100, null when unmeasured |
| `dim_livelihood` | dimension score 0 to 100, null when unmeasured |
| `dim_power` | dimension score 0 to 100, null when unmeasured |
| `dim_water` | dimension score 0 to 100, null when unmeasured |
| `ind_stunt` | children under five stunted, per cent (NFHS-5) |
| `ind_underw` | children under five underweight, per cent (NFHS-5) |
| `ind_anaemia` | women 15 to 49 anaemic, per cent (NFHS-5) |
| `ind_inst` | births in an institution, per cent (NFHS-5) |
| `ind_latrine` | households with a latrine, per cent (Census 2011) |
| `ind_tap` | households whose main water source is a tap, per cent (Census 2011) |
| `ind_water_in` | households with water inside the premises, per cent (Census 2011) |
| `ind_elec` | households with electricity, per cent (Census 2011) |
| `ind_wpr` | worker participation rate, per cent (Census 2011) |
| `ind_nonagri` | workers outside agriculture, per cent (Census 2011) |
| `ind_rate` | domestic tariff, rupees per unit (power.pras.fun, FY 2026-27) |
| `ind_nonfossil` | non-fossil share of the state supply mix, 0 to 1 (CEA) |
| `ind_stage` | stage of groundwater extraction, share of annual extractable resource (CGWB 2025) |
| `ind_safety` | share of the district's assayed samples above the BIS limit for iron, arsenic or uranium, per cent (CGWB NWDP) |
| `water_source` | water source tag: `cgwb`, `census` or `jjm` |

## published_ranking_709.csv

| column | meaning |
|---|---|
| `row_order` | position in the page's default order |
| `lgd` | LGD district code |
| `state` | state or union territory |
| `district` | district name |
| `score_default` | composite at the published default weights, full precision |
| `interval_low` | lower bound of the 90 per cent interval, from 200 seeded draws |
| `interval_high` | upper bound of the 90 per cent interval |
| `band` | equivalence band B1 to B8; districts in one band have overlapping intervals, so their order is a statistical tie |
| `top_tenth_probability` | share of the 200 draws in which the district lands in the top tenth |
| `dimensions_measured` | how many of the eight dimensions carry a measurement |
| `anchor_district` | true for the district the answer block anchors to: the highest lower bound in the leading band |

The weights behind `score_default` are read from `BASE` in `rebuild_data.py`: health 0.18, shelter 0.15, schooling 0.15, climate 0.14, air 0.11, livelihood 0.10, power 0.09, water 0.08.
