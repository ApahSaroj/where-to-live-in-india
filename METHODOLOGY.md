# Methodology

How the 707 active district scores are made, from the published source to the number on the page. Part 1 is for a reader deciding where to live. Part 2 is for an auditor who wants to check the arithmetic.

Everything here is implemented in `rebuild_data.py`, and `reproduce.py` re-runs it from the inputs listed in `src/manifest.json` and prints the seal the page prints.

## Part 1, in plain words

**What is being ranked.** India's 707 active districts (plus 2 undivided parent outlines held out of scoring), on eight things that shape how a place is to live in: health, housing, schools, air, climate, work, power and water. Each district gets a score from 0 to 100 on each dimension it has data for, and the eight scores are combined into one, using weights you can change.

**Why some things are missing.** Rent, wages, safety and whether your family is nearby are not measured for Indian districts by anyone, so they are not in the score. A missing dimension is not a zero: a district is scored on what exists, and the page shows how many of the eight it covers before it ranks anything.

**What the score does not mean.** A high score does not mean the district suits you, and a low one does not mean it is bad. It says the published data, weighted the way you set, puts that district high or low.

**Bands, or why two districts are a tie.** Every score comes with a margin of error, because most of these figures come from surveys rather than censuses. Where two districts' margins overlap, their order is not established by the data, so they are put in the same band (B1, B2 and so on) rather than given an order the evidence does not support. The bands run from B1, the strongest, to B11 (over the 638 districts carrying at least 6 of 8 measured dimensions; 69 partial-coverage districts stay scored on the map and search but are held out of national bands). Where a band holds several districts, the page shows the one with the highest lower bound as the answer, and says so.

**The margin of error.** The whole calculation is repeated 200 times, nudging each measured dimension by a plausible amount each time, and the interval is where the middle 90 per cent of those 200 results land. It is not a confidence interval in the survey-sampling sense; it is a statement about how much the answer moves when the inputs move within their known error.

## Part 2, for auditors

### The inputs

`src/manifest.json` lists each file with its publisher, the year it covers, its byte count and its SHA-256. `reproduce.py` refuses to run if any of them has changed. All 19 manifest entries (18 sealed in `data_manifest.json` plus the 34 JJM FHTC state reports checked by directory) are verified by `fetch_inputs.py` against the `v1.0` release archive `raw-inputs-v1.0.tar.gz`.

### The eight dimensions

Each indicator is mapped onto a fixed 0 to 100 scale between fixed endpoints, so a district's score does not move when another district is added. The endpoints are in `IND_SCALE` in `rebuild_data.py`:

| indicator | low | high | direction |
|---|---|---|---|
| stunting | 5 | 55 | lower is better |
| underweight | 5 | 45 | lower is better |
| anaemia | 20 | 80 | lower is better |
| institutional births | 40 | 100 | higher is better |
| latrine | 5 | 95 | higher is better |
| tap as main source | 2 | 95 | higher is better |
| water within premises | 2 | 90 | higher is better |
| electricity | 20 | 99 | higher is better |
| work participation | 28 | 60 | higher is better |
| non-agricultural workers | 12 | 90 | higher is better |
| domestic tariff | 2 | 9 | lower is better |
| non-fossil share | 0 | 1 | higher is better |

- **Health** is the mean of four scaled indicators: stunting, underweight, anaemia, institutional births (NFHS-5, 2019 to 2021).
- **Housing** is the mean of four scaled indicators: latrine, tap, water within premises, electricity (Census 2011).
- **Schools** is one indicator, the Ministry of Education PGI-D 2025-26 district score out of 600, scaled to 0 to 100.
- **Air** is annual mean PM2.5 on an inverted scale. Four cities (Chennai, Kolkata, Pune, Surat) carry a 2024 figure from the Lok Sabha Q.1438 annexure; 76 districts carry a 2021 figure from a research compilation of CPCB realtime data; the rest have no figure and are not scored on air.
- **Climate** starts at 100 and loses 6 points for each degree the hottest month's mean daily maximum exceeds 33 degrees, and 6 for each degree the coldest month's mean daily minimum falls below 12 (IMD 1991 to 2020 normals across 405 geocoded observatories matched strictly by LGD polygon centroid, max 163 km).
- **Work** is the mean of two scaled indicators: work participation rate and the non-agricultural share of workers (Census 2011).
- **Power** is the equal-weighted (50/50) mean of two scaled indicators: the domestic tariff for 200 units a month (FY 2026-27) and the non-fossil share of the state supply mix (CEA).
- **Water** is described below.

### Water, in full

Three parts, renormalised over whichever parts a district has:

1. **Pressure, weight 0.5.** Stage of groundwater extraction, the share of the annual extractable resource a district draws, from the CGWB 2025 assessment, Annexure II, scaled so 0 per cent scores 100 and 150 per cent scores 0. The pages of that assessment that carry 71 districts have no text layer, so those districts carry no pressure figure rather than a figure read by eye.
2. **Safety, weight 0.3.** The share of a district's own assayed samples that are above the BIS IS 10500:2012 permissible limit for at least one contaminant, from the CGWB analyses collected on the National Water Data Portal: 174,635 raw station rows across 584 districts, deduplicated to 167,017 rows after removing 7,618 exact 2019-to-2020 portal clones. A district needs at least 30 assayed samples before this part counts; below that it is scored on the other parts and marked.
3. **Working taps, weight 0.2.** The share of surveyed rural households reporting a working tap connection in the Jal Jeevan Mission 2024 functionality assessment: 2,37,608 households in 19,812 villages that the Mission's own system already recorded as fully covered. It measures whether installed taps work, not how much of a district is covered, and it is not comparable with the 2022 round because the design changed.

Census 2011 tap coverage is not part of the water score. It is an indicator inside **housing**, where it describes the household's main water source in 2011. The two are different questions and are kept apart deliberately.

Three contaminants carry data: iron, arsenic and uranium. The nitrate and fluoride columns exist in the source files and are empty on all 174,635 rows, so no exceedance share can be computed for them and they are not claimed. The limits applied are the BIS IS 10500:2012 ceilings: iron 1.0 mg/L (Amendment 1, June 2015, no relaxation), arsenic 0.01 mg/L (no relaxation), and uranium 0.03 mg/L (Amendment 3, February 2021). A sample with no assay is not evidence of safety, so a district's rate is computed only over samples that actually carry a result.

### The composite

The composite is the weighted mean of the dimension scores a district actually has, renormalised over the measured dimensions only. A missing dimension contributes nothing at all: no midpoint, no zero, no draw. The formula is the sum of weight times score over the measured dimensions, divided by the sum of those weights. The same rule is used for the 200 draws, so a point score always sits inside its own interval; that was checked across all 707 active districts. A district with fewer than eight dimensions is labelled X of 8 measured, and its score is a mean over what exists. The published default weights are in `BASE` in `rebuild_data.py`: health 0.18, housing 0.15, schooling 0.15, climate 0.14, air 0.11, work 0.10, power 0.09, water 0.08. Nine alternative weightings are computed as a sensitivity test, each putting 0.32 to 0.40 on one dimension and sharing the rest; they were fixed in the script before any output was inspected.

### The intervals and the bands

Each dimension is nudged by a normal draw in each of 200 redraws, with a fixed width per dimension: 2.5 points for health, 2.0 for schooling, 15 per cent for air, 1.0 degree for climate, 3.0 points for work, 0 for housing (Census 2011 is a full enumeration), independent draws of 0.35 rupees a unit and 4 percentage points on the supply mix for power, and independent draws for water pressure (5.0 pp), safety (3.0 pp), and rural taps (3.0 pp). The generator is seeded from the district's LGD register code, not its name, so a spelling correction cannot move an interval. Census counts are treated as exact because a census counts everyone rather than sampling.

The interval is the 5th to 95th percentile of the 200 composites, each computed over the same measured dimensions as the point score. Two districts whose intervals overlap are placed in the same equivalence band; bands are assigned by sweeping the order and starting a new band wherever the interval no longer overlaps the running band. No ordinal place is printed anywhere on the page. The top-tenth probability is the share of the 200 draws in which the district lands in the top tenth.

### Smoothing

An ICAR-style neighbour average runs over districts that share a boundary: three passes at weight 0.35. It is reported beside the unsmoothed score and never replaces it. The unsmoothed score is the one ranked.

### PCA, and what it is and is not

Principal component analysis is used twice and is not used to build the composite.

- **As a structure test.** A PCA on the districts that carry every dimension reports the first two components, their loadings and the share of variance the first component explains. It answers "is this one thing or eight things", and it does not feed any score.
- **For indicator weights inside a dimension.** Inside the four-indicator dimensions (health and housing), indicators are weighted by their loading on the dimension's first principal component over complete cases. Two-indicator dimensions (work and power) are equal-weighted (50/50), because any 2x2 correlation matrix produces equal loading magnitudes. Schooling, air, and climate carry one indicator each.

The composite itself is the weighted mean above. There is no factor score and no component used as a dimension.

### What is excluded

- Rent, wages, safety and family proximity: not measured at district level in India.
- Fluoride and nitrate as separate water-safety belts: the sample rows carry them, but the exceedance share is computed across the retained contaminant set rather than per contaminant, so no separate belt is published.
- Housing after 2011 and most survey series after 2021.
- The lived quality of a school system. The schooling dimension is the Ministry's own index, built from data districts upload themselves, and the Ministry's disclaimer puts accuracy with the district education officer.
- Where a person will be happy.

### Scripts

`scripts/README.md` maps each extraction script to the input it produces. Scripts that produced nothing that reaches the inputs listed in `src/manifest.json` are described there and not committed.
