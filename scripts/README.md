# Scripts that build the inputs

Each script here turns a published source into a file that `src/manifest.json` lists. They are kept so the extraction can be audited and re-run, not because the build needs them: `reproduce.py` reads only the finished tables.

| script | reads | writes | where it lives now |
|---|---|---|---|
| `fetch_power.js` | `power.pras.fun` `discoms.json` and `supply.json` | per-district tariff and the non-fossil share | `src/power.json` |
| `../scratch/parse_pgid.py` | Ministry of Education PGI-D 2025-26 PDF, Annexure-1 | per-district PGI rows | `scratch/pgid_rows.json`, then `src/pgid.json` |
| `../scratch/join_pgid.py` | those rows and the district frame | the joined PGI table | `src/pgid.json` |
| `../scratch/rebuild_water_quality.py` | the 63 CGWB state CSVs on the National Water Data Portal | sample counts and exceedance shares | `gw_quality_by_code.csv`, then `src/water_quality.json` |
| `../scratch/staging_datasets.py` | the CGWB assessment, the water-quality CSVs and the FHTC reports | the staged water, quality and tap tables | `src/water.json`, `src/jjm_tap.json` |
| `../scratch/assign_pgid_state.py` | the PGI rows | state assignment for folded districts | `src/pgid.json` |

Left out on purpose, because they produced nothing that reaches the fifteen manifest entries: one-off probes of the tariff and safety inputs, the readability and viewport measurements, and the trial rebuilds used to check what a dimension contributed. `METHODOLOGY.md` says what each was for.
