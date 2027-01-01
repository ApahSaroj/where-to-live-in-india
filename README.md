# Where to live in India, measured honestly

It ranks India's 707 districts using public government data, and groups together top districts whose scores are too close to call. Eight dimensions: health, housing, schools, air, climate, work, power and water. Every number comes from a published government source, and nothing is filled in where a source is silent.

Live page: https://apahsaroj.github.io/where-to-live-in-india/

## What it does

You set what matters to you: four questions on weights, a floor on anything you will not compromise, and an optional state. The page then returns one district, together with the districts the data cannot tell apart from it.

It does not tell you where to live. It shows what the data supports, what it cannot separate, and what it never measured. A high score does not mean a district is good for you, and a low score does not mean it is bad.

## The numbers, in plain words

- **Margins of error and statistical ties.** Each score comes with a margin of error: the range the number would land in if the survey behind it were run again. Where two districts' margins overlap, their order is a statistical tie, so the page groups them rather than pretending one is ahead. Two or three places apart is usually not a real difference.
- **No guessed numbers.** A missing number is left missing. A district is scored on the dimensions that were actually measured for it, and the coverage is shown before anything is ranked.
- **Reproducible, with a digital fingerprint.** Anyone can re-run the raw government files on their own computer and get the exact same numbers. A SHA-256 hash, printed in the page footer, is the fingerprint that proves the rebuild matches this build.

## What the index does not measure

- Rent, wages, safety, and a family network. None is measured at district level in India, and none is in the score.
- Water safety beyond iron, arsenic and uranium. Fluoride and nitrate are empty on all 174,635 sampled rows, so fluoride belts and nitrate plumes sit outside the water dimension.
- Anything after 2011 in housing, and anything after 2021 in most survey series. Each figure carries its year on the row.
- The quality of the school system as children experience it. The schooling dimension is the Ministry of Education's own district index, which districts upload themselves.
- Where a person will be happy. That is not a district-level measurement.

## Rebuilding it yourself

Three commands on a machine with Python 3 and nothing else installed:

```
python3 fetch_inputs.py
python3 reproduce.py
python3 make_source.py
```

`fetch_inputs.py` downloads the raw-input archive from this repository's `v1.0` release, 358.4 MB (358,387,067 bytes), checks its SHA-256 before unpacking it into `inputs/` beside the scripts, and then verifies every input listed in `src/manifest.json` by hash and byte count. Nothing outside the clone is written to. `reproduce.py` rebuilds the scored data from those files and prints the payload hash and the seal. The sealed inputs are the tables that live in this repository plus the fetched files; the Jal Jeevan Mission state reports are covered by a directory check, and `src/power.json` is verified separately so that the published seal does not move. `make_source.py` rebuilds the page source from the scored data and the manifest.

A correct run ends with:

```
OK: 18 inputs verified, 707 districts, 707 with a score
payload sha256: b75aaae6ed258ac42e6209de2a51e43728c4611220e2c2210947df92daf7bdba
manifest seal: 05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418
```

## For auditors and developers

| | |
|---|---|
| Git tag | `v1.0` |
| Raw-input archive | `raw-inputs-v1.0.tar.gz`, 358,387,067 bytes (358.4 MB), 81 members |
| Archive SHA-256 | `926491a7885430399c6b6e5fad3fb65b6d8462ae7dd1292c7ebc914e245c9235` |
| Input manifest digest, as the page prints it (`src/manifest.json`, canonical entries) | `2c4d4db0981479c6e8d3b1d158e6079a9570bf9a193e603824c19eac14d43a0e` |
| The same file, hashed as bytes | `3d43e3a05c6c82ed8af852a32daee11b3ff4a47a7a84350549a56f57665b6967` |
| Scored data payload (`data/data_709.json`) | `b75aaae6ed258ac42e6209de2a51e43728c4611220e2c2210947df92daf7bdba` |
| Data seal (`data_manifest.json`) | `05b04ba82896de86225d2d85b88b8a2f89022cacddb57a7e444d5fda22782418` |

The seal is the SHA-256 of the body of `data_manifest.json`, which is the manifest without its own `seal` field, serialised with sorted keys and no whitespace. The page prints it in the footer and in the Version table. If your rebuild prints a different seal, the rebuild is not this build.

Two test suites, both runnable offline once the inputs are in place:

```
node tests/test_pmo_audit_gates.js        # the source gates over the assembled page and the data
python3 tests/test_dom_gates.py <url>     # the whole-DOM gates against a served copy, headless Chrome
```

The source gates cover the input manifest, the district frame, the scoring arithmetic, the interval draws, the coverage counts, the prose claims that must match the data, and the seal. The DOM gates cover the whole assembled document: no stale prose strings anywhere, the uncertainty anchor agreeing with the answer block, the empty-state behaviour when no district survives a filter, zero chip text collisions across four viewport widths, the map legend accounting for all 707 rows, and the seal matching the footer.

## Licence and provenance

Code: MIT, copyright 2027 ApahSaroj and Gunngun Studio. See `LICENSE`.

Data provenance, in full: government open data under GODL-India (NFHS-5, Census 2011, CGWB, IMD, CPCB, Ministry of Education, Jal Jeevan Mission); district boundaries from Datameet and ramSeraph under CC0; water safety thresholds from BIS IS 10500:2012.
