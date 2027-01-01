# The composite rule, and the day the page stopped agreeing with its seal

Written 1 January 2027. This records an inconsistency that was live on the
published page, how it was found, what closed it, and the check that would catch
it again. It is kept because the repository should show the fault and the fix,
not only the result.

## The two rules

**Renormalise over measured dimensions.** A dimension a district does not have
contributes nothing. The weighted mean is taken over the dimensions that are
measured, divided by the sum of their weights. `rebuild_data.py` has always
computed this, so it is what `data/data_709.json` carries and what the data seal
covers.

**Carry a missing dimension at the midpoint.** A dimension a district does not
have contributes the midpoint of that dimension's measured 5th to 95th percentile
band, at full weight. Until this evening the page's runtime computed this, in
`composite`, `bootstrap` and `simulate` alike.

## What that cost

The page prints the runtime's number. The seal covers the payload's. So for every
district missing at least one dimension the page printed a score the seal did not
cover: 621 of 709 districts, median gap 1.66 points, 90th percentile 3.56, largest
9.61 (Punch, sealed 27.3 against a printed 36.9). The page was internally
consistent, because its intervals were drawn under the same midpoint rule, and it
was consistent with its own prose, which had been rewritten to describe the
midpoint rule. It was inconsistent with the scored data and with the release note,
which both state the renormalising rule.

Ten districts had a second symptom: taking the sealed payload as the point
estimate, their score fell outside the interval the page printed for them.

## How it was found

By comparing the number a reader sees against `data/data_709.json`, district by
district. The earlier check compared `window.__rows[i].r.score`, which is the
payload copied into the row object, against the payload file. That is the payload
compared with itself, and it passed while the page disagreed with its seal for 621
districts. Two checks in one day passed for that reason.

## What closed it

`editorial.py` now drops a missing dimension in `composite`, `bootstrap` and
`simulate`, and renormalises the weights over the measured ones. The prose in
`fixes46.py` that had been rewritten to describe the midpoint rule is back to the
renormalising rule and its formula, which is what the original standalone build
said. Gate B4 now asserts that a dimension weighted but unmeasured gives the same
score as the same dimension dropped, and that the score sits inside its own
interval.

Measured after the change, on the rebuilt page:

- rendered score against the sealed payload: 0 mismatches of 709
- score inside its own interval: 0 outside of 709, including the ten that were
- displayed scores that move: 619 of 709, median 1.68, 90th percentile 3.61,
  largest 9.59
- equivalence bands: 8 to 11, 644 districts change band, and the top ten set
  changes at its tail

## The check that stays

On every deploy, compare the rendered text of each row against
`data/data_709.json`, district by district, all 709, before the seal string, the
row count or anything cosmetic. Not `r.score`, which is the payload against
itself: the number the reader sees.
