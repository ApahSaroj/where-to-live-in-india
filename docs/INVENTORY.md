# Inventory: Instinct workspace vs GitHub repo

Taken from /downloads/wtl-app at HEAD 4fada9f. 84 tracked files, 6,493,797 bytes.

## 1. Tracked in git (git ls-files, 84 files)

```
       42  .gitignore
      916  AGENTS.md
     9271  BUILD-NOTES.md
     3298  LICENSE
     5297  README.md
     2758  copyedit.py
   677217  data/data_709.json
     4106  data_manifest.json
        0  docs/.nojekyll
    20234  docs/app.css
      631  docs/index.html
  1414651  docs/main.js
     4479  fetch_inputs.py
    18159  fixes46.py
    51755  make_source.py
    26802  rebuild_data.py
     5626  render_patch.js
     6166  report/AUDIT-NIGHT-REPORT.md
     4575  report/BATCH-1-REPORT.md
     1287  report/PLAN-NOTES.md
   351752  report/map_full.png
    99641  report/map_jk.png
   156599  report/map_parents.png
   150399  report/map_parents_zoom.png
     4372  reproduce.py
    25255  scratch/app_frame.json
     3425  scratch/assign_pgid_state.py
     4547  scratch/batch2_floors.py
    15724  scratch/batch2_patch.py
      622  scratch/cmp2b.js
      470  scratch/cmp3.js
     5997  scratch/decompose_water.py
     6896  scratch/gate_results.json
     4533  scratch/h.js
     8668  scratch/join_pgid.py
    76292  scratch/lgd_fixture.json
     1052  scratch/make_lgd_fixture.py
    20119  scratch/old_wq.json
     5538  scratch/parse_pgid.py
     1425  scratch/patch_js.py
   247385  scratch/pgid_joined.json
    13154  scratch/pgid_map.json
   264393  scratch/pgid_rows.json
     4870  scratch/rebuild_water_quality.py
      639  scratch/refresh_pgid_manifest.py
     4045  scratch/render_map_check.py
     1389  scratch/snapshot.js
   169649  scratch/staging.json
    10667  scratch/staging_datasets.py
     5330  scratch/test_output.txt
     1562  src/App.tsx
     9527  src/air.json
    13658  src/app.css
   116485  src/appData.ts
  1183070  src/appRuntime.ts
    72245  src/base_v35.html
    12288  src/bmad_section.py
   102377  src/card-preview.png
    93659  src/editorial.py
    25620  src/explain.html
     4523  src/explain.js
     1024  src/intro_block.py
     5501  src/jjm_tap.json
   111849  src/lgd_codes.json
    27613  src/lgd_neighbours.json
     1152  src/main.tsx
     2634  src/make_manifest.py
     3072  src/make_map.py
     8905  src/manifest.json
   408687  src/map_paths.json
   160840  src/pgid.json
      160  src/prev.json
     3335  src/repair_blocks.py
     8582  src/rewrites.py
     5872  src/rewrites2.py
      310  src/rewrites3.py
     3184  src/rewrites4.py
     1142  src/rewrites5.py
      478  src/style.css
    46539  src/water.json
    86734  src/water_quality.json
     4515  tests/harness.js
    10551  tests/test_dom_gates.py
    33987  tests/test_pmo_audit_gates.js
```

## 2. On the Instinct server, NOT in git

### 2a. Raw inputs: cache, all inside the v1.0-audit-rc1 release archive

| path | bytes | what it is |
|---|---|---|
| cgwb2025.pdf | 10954273 | CGWB 2025 ground water assessment, Annexure II |
| gw_quality_by_code.csv | 15442 | per-district water quality counts, derived |
| LGD_Districts.parquet | 34454472 | LGD district register |
| audit/pgid.pdf | 3133920 | Ministry of Education PGI-D 2025-26 |
| where-to-live-d65cb912.html | 545408 | original standalone app export; sliced by line number by make_source.py and reproduce.py |
| jjm/ | 352301135 | 34 FHTC state reports, 73 files including extracted .txt |
| nwdp/ | 37998033 | 63 CGWB water-quality state CSVs |

### 2b. Generated intermediates: rebuild inputs for one-off joins, not needed to reproduce

| path | bytes |
|---|---|
| gw_match.json | 46539 |
| gw_match2.json | 39158 |
| gw_final.json | 46538 |
| gw_stage.json | 53126 |
| gw_stage2.json | 47110 |
| jjm_rows.json | 24082 |
| jjm_by_code.json | 5501 |
| jjm_unmatched.json | 4214 |
| lgd_match.json | 48905 |
| lgd_match2.json | 87855 |
| lgd_match3.json | 90654 |
| lgd_districts.json | 71583 |
| lgd_neighbours.json | 27613 |
| power.js | 958 |
| djb.html | 75721 |
| djb_sample.pdf | 3678853 |
| amrut.html | 56447 |
| jjm.html | 96939 |

### 2c. Working copies, harnesses, scratch captures

| path | bytes | class |
|---|---|---|
| wtl-check/ | 22896707 | generated: earlier screenshot set |
| audit45/ | 12323532 | source: the CDP audit harness that runs the DOM gates |
| cloud-browser-*.png (24) | 2268050 | generated: scratch screenshots |
