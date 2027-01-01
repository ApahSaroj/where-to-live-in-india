# Product and PMO-audit invariants (non-negotiable)

1. Output Contract: Return one district, the equivalence set of districts statistically indistinguishable from it, and the score interval. Never rank districts whose intervals overlap.
2. Non-Compensatory Vetoes: "Will not compromise" rules must act as hard filters (accounting for measurement intervals), never offset by additive weights elsewhere.
3. Provenance & Reproducibility: Every displayed figure must resolve to an official Indian government publication/portal, exact table/series ID, reference period, ISO access date (YYYY-MM-DD), raw file SHA-256 hash, and LGD join rule. One deterministic command with a pinned seed must rebuild every score from cached raw files.
4. Honest Scope & Self-Published Failures: The UI and methodology exhibit must explicitly state what each input does NOT measure and log datasets tried and excluded with exact reasons.
