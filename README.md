# Where to live in India, measured honestly

It ranks India's 709 districts using public government data, and groups together top districts whose scores are too close to call. Eight dimensions: health, housing, schools, air, climate, work, power and water. Every number comes from a published government source, and nothing is filled in where a source is silent.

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

`fetch_inputs.py` downloads the raw-input archive from this repository's `v1.0-audit-rc1` release, 355.8 MB (355,769,435 bytes), checks its SHA-256 before unpacking it into `inputs/` beside the scripts, and then verifies all fifteen manifest entries by hash and byte count. Nothing outside the clone is written to. `reproduce.py` rebuilds the scored data from those files and prints the payload hash and the seal. The thirteen sealed inputs are the seven tables already in the repository and six fetched files; the thirty-four Jal Jeevan Mission reports are covered by a directory check, and `src/power.json` is verified separately so that the published seal does not move. `make_source.py` rebuilds the page source from the scored data and the manifest.

A correct run ends with:

```
OK: 13 inputs verified, 709 districts, 709 with a score
payload sha256: 88750a424d718437011a525b9dc15117afcca496788c9043abebb5c5a3d00820
manifest seal: fccd7d253729470b3f183a57b8771d8b1766c2605b2df08e18edcf9072adffaf
```

## For auditors and developers

| | |
|---|---|
| Git tag | `v1.0-audit-rc1` |
| Raw-input archive | `raw-inputs-v1.0.tar.gz`, 355,769,435 bytes (355.8 MB), 79 members |
| Archive SHA-256 | `08c3e851e309250f00ab2e023bd21a97f01be578161147e8e2d3886fc59d4299` |
| Input manifest digest, as the page prints it (`src/manifest.json`, canonical entries) | `f964ab674af3515eba8ccc77add42a878af3f6a033cb8c788a02f5f8e25a366e` |
| The same file, hashed as bytes | `b1313ef1388ce2f48f287ec0e5c3a03ad1809005b641993c5d55b57f801c64fa` |
| Scored data payload (`data/data_709.json`) | `88750a424d718437011a525b9dc15117afcca496788c9043abebb5c5a3d00820` |
| Data seal (`data_manifest.json`) | `fccd7d253729470b3f183a57b8771d8b1766c2605b2df08e18edcf9072adffaf` |

The seal is the SHA-256 of the body of `data_manifest.json`, which is the manifest without its own `seal` field, serialised with sorted keys and no whitespace. The page prints it in the footer and in the Version table. If your rebuild prints a different seal, the rebuild is not this build.

Two test suites, both runnable offline once the inputs are in place:

```
node tests/test_pmo_audit_gates.js        # 30 source gates over the assembled page and the data
python3 tests/test_dom_gates.py <url>     # 8 whole-DOM gates against a served copy, headless Chrome
```

The source gates cover the input manifest, the district frame, the scoring arithmetic, the interval draws, the coverage counts, the prose claims that must match the data, and the seal. The DOM gates cover the whole assembled document: no stale prose strings anywhere, the uncertainty anchor agreeing with the answer block, the empty-state behaviour when no district survives a filter, zero chip text collisions across four viewport widths, the map legend accounting for all 709 rows, and the seal matching the footer.

## Licence and provenance

Code: MIT, copyright 2027 ApahSaroj and Gunngun Studio. See `LICENSE`.

Data provenance, in full: government open data under GODL-India (NFHS-5, Census 2011, CGWB, IMD, CPCB, Ministry of Education, Jal Jeevan Mission); district boundaries from Datameet and ramSeraph under CC0; water safety thresholds from BIS IS 10500:2012.
