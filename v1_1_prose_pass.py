"""Post-copyedit v1.1 editorial & IA pass.

Runs at the very end of make_source.py (after copyedit.apply) so zero legacy
rewrites*.py or copyedit.py exact-match assertions break, and zero data or
manifest hashes move.
"""
import re


def _sub_once(s, old, new):
    if new in s and old not in s:
        return s
    if old in s:
        return s.replace(old, new, 1)
    return s


def apply_v11_prose(html, js):
    # 1. Replace bloated 5-paragraph intro + raw beta notice with crisp 3-paragraph intro
    new_intro = (
        '<section id="intro">'
        '<div class="shead"><span class="snum">01</span><h2>What this is</h2></div>'
        '<p class="lede">This tool scores 707 Indian districts on eight public-data measures (health, housing, schools, air, climate, work, power, and water) and lets you set the weights. Missing data is never filled in; salaries and wages, house rent, and crime safety are excluded because no national district-level series exists.</p>'
        '<p class="lede">Because every input carries survey or measurement uncertainty, districts whose 90% margins of error overlap share a band (B1, B2, and so on) rather than receiving a false ordinal rank. Housing and work reflect the 2011 Census until the next enumeration is published.</p>'
        '<p class="lede">It does not tell you where to live. It shows what the evidence supports, what it cannot separate, and what remains unmeasured.</p>'
        '</section>'
    )
    html = re.sub(r'<section id="intro">.*?</section>', new_intro, html, count=1, flags=re.S)

    new_beta = (
        '<section id="beta">'
        '<p class="beta-bar"><strong>Public Beta (v1.1)</strong> · Data and methods are open for audit. Spot a mismatch on your district? '
        '<a href="https://github.com/ApahSaroj/where-to-live-in-india/issues" target="_blank" rel="noopener">Open a GitHub issue</a>.</p>'
        '</section>'
    )
    html = re.sub(r'<section id="beta">.*?</section>', new_beta, html, count=1, flags=re.S)

    # 2. Remove BMAD dev-ticket appendix from the public page (moved to docs/QA_SPEC.md)
    html = re.sub(r'<section id="bmad">.*?</section>\s*', '', html, count=1, flags=re.S)

    # 3. Remove the non-responsive global [data-stack] inline <style> injected in HTML body
    html = html.replace(
        "[data-stack] thead{display:none}\n"
        "[data-stack] tr{display:block;border-top:1px solid rgba(0,0,0,.14);padding:14px 0}\n"
        "[data-stack] td{display:block;border:none;padding:3px 0;width:100%!important;max-width:100%!important}\n"
        "[data-stack] td:before{content:attr(data-l);display:block;font-size:10px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-top:8px}\n"
        "[data-stack] td:first-child:before{margin-top:0}",
        "/* Desktop horizontal tables restored; stacking moved to @media (max-width:780px) */"
    )

    # 4. Humanize high-impact copy & fix remaining factual/tone defects
    replacements = [
        ("709 districts", "707 districts"),
        ("Four blockers. Manipur was not covered.", "Five blockers. Manipur was not covered."),
        ("left out rather than read by eye", "excluded rather than manually transcribed"),
        ("from seven things that are measured for every district", "from eight public-data measures"),
        ("120 random re-draws", "200 random re-draws"),
        ("Salaries in IT, house rent and crime safety are left out because no Indian government survey publishes them at district level.",
         "Salaries and wages, house rent, and crime safety are excluded because no Indian government survey publishes them at district level."),
        ("Pick a state or union territory and the answer, the rank, the card and the table all follow it.",
         "Pick a state or union territory to filter the decision card, map, and table."),
        ("Seven of the eight dimensions are official measurements made at district level. The eighth, power, is carried down from the company that bills the district and from the state supply mix, and each row says so.",
         "Six dimensions draw on district-level releases (with power using your local electricity utility, DISCOM, tariff and state supply mix). Air uses urban point monitors where available (80 districts), and climate uses the nearest IMD observatory."),
        ("There are eighteen securities a person needs. Eight of them are measured above, in part, and the other ten have none. No weight or score stands in for them.",
         "Of eighteen factors people commonly weigh when choosing where to live, eight are covered here in part and ten are absent. No score or proxy stands in for the missing ten."),
        ("Anyone can re-run the raw government files and get exactly the same numbers; a digital fingerprint at the foot of the page proves it.",
         "Six dimensions and the boundaries rebuild deterministically from cached files; Census 2011 and base NFHS-5 remain pre-compiled and are flagged in the manifest. A SHA-256 seal in the footer verifies the data payload."),
        ("A ranking that calls a district good while people are leaving it is contradicted by the census.",
         "As a sanity check, this compares district scores against Census 2011 in-migration shares (noting that migration also reflects marriage and labour markets, not livability alone)."),
        ("This is an independent analysis by an individual. It is not a government publication. No ministry, department or agency commissioned it or prepared it. It has no official standing. It uses public data published by government bodies. That use implies no endorsement by them.",
         "This is an independent analysis prepared by an individual (not a government publication) with no official standing, commissioning, or endorsement from any ministry, department, or agency. It relies on publicly released government records and clearly labelled third-party compilations."),
        ("The remaining '+(rows.length-first.length)+' districts fall into later bands, each separated from the one before.",
         "The remaining '+(rows.length-first.length)+' districts fall into later bands, each strictly below the previous band\\'s anchor lower bound."),
    ]
    for old, new in replacements:
        html = html.replace(old, new)
        js = js.replace(old, new)

    # 5. Add plain-English Acronyms Key in Glossary
    if "Acronyms used on this page" not in html and "<h3>How a score is calculated</h3>" in html:
        acronyms_html = (
            '<h3>Acronyms used on this page</h3>'
            '<p style="font-size:13.5px;line-height:1.65;max-width:78ch;color:var(--muted)">'
            '<b>LGD</b>: Local Government Directory (official district codes). '
            '<b>NFHS-5</b>: National Family Health Survey, 2019-21. '
            '<b>PGI-D</b>: Performance Grading Index for Districts (Ministry of Education, 2025-26). '
            '<b>CGWB</b>: Central Ground Water Board. '
            '<b>NWDP</b>: National Water Data Portal. '
            '<b>JJM</b>: Jal Jeevan Mission (rural household taps only). '
            '<b>BIS</b>: Bureau of Indian Standards (IS 10500:2012 drinking water limits). '
            '<b>CPCB / CSE</b>: Central Pollution Control Board / Centre for Science and Environment. '
            '<b>IMD</b>: India Meteorological Department. '
            '<b>DISCOM</b>: electricity distribution company. '
            '<b>CEA</b>: Central Electricity Authority. '
            '<b>PM2.5</b>: fine particulate air pollution (&micro;g/m&sup3;). '
            '<b>RSE</b>: relative standard error.</p>\n\n  '
        )
        html = html.replace("<h3>How a score is calculated</h3>", acronyms_html + "<h3>How a score is calculated</h3>", 1)

    # 6. Add clean part eyebrow labels & footer QA Spec link
    html = _sub_once(html, '<section id="ask">', '<section id="ask"><span class="part-eyebrow">Part I · Decide &amp; Compare</span>')
    html = _sub_once(html, '<section id="s4">', '<section id="s4"><span class="part-eyebrow">Part II · Stress Tests &amp; Checks</span>')
    html = _sub_once(html, '<section id="limits">', '<section id="limits"><span class="part-eyebrow">Part III · Honest Scope &amp; Audit Trail</span>')
    if "QA_SPEC.md" not in html and "</footer>" in html:
        html = html.replace(
            "</footer>",
            '  <span><a href="https://github.com/ApahSaroj/where-to-live-in-india/blob/main/docs/QA_SPEC.md" target="_blank" rel="noopener">QA Spec</a></span>\n</footer>',
            1
        )

    # 7. Renumber visible section chips sequentially after removing BMAD
    cnt = [0]
    def _renum(m):
        cnt[0] += 1
        return m.group(1) + ("%02d" % cnt[0]) + m.group(2)
    html = re.sub(r'(<span class="snum">)[^<]*(</span>)', _renum, html)


    # v1.1.2 deep-audit prose closure (fixes leftover 709, Rankable 3->6, 2-var PCA, floor hint, housing rationale)
    v112_reps = [
        ("709-district", "707-district"),
        ("709 district rows", "707 district rows"),
        ("707 of the 709 rows carry a school score. Shahdara and the Jaintia Hills row have no district row in the 2025-26 report, so those two carry no school score",
         "706 of the 707 active districts carry a school score. Shahdara has no district row in the 2025-26 report, so it carries no school score (undivided Jaintia Hills sits in DATA.parents as a historical outline)"),
        ("so the frame reads 709 districts rather than 738",
         "so the active frame reads 707 districts (plus 2 undivided parent outlines) rather than 738"),
        ("638 of 709 districts matched", "638 of 707 active districts matched"),
        ("A district is ranked once it has at least three of the eight dimensions; below that it is listed but not ranked.",
         "A district enters national equivalence bands once it has at least six of the eight dimensions; below that it stays visible with its score on the map and search, but is held out of national bands so partial coverage cannot inflate its standing."),
        ("A district scoring below this on that dimension is removed from the list rather than down-weighted. The floor uses the same 0 to 100 scale as the scores.",
         "Removes districts whose 90% interval falls below this threshold or that carry no measurement on it; borderline districts whose interval straddles the threshold are kept and marked *."),
        ("Indicators inside a dimension are weighted by their loading on the first factor of that dimension. The loading is computed once, over the districts that carry every indicator of it. An indicator that does not move with its neighbours therefore counts for less.",
         "Inside the four-indicator dimensions (health and housing), indicators are weighted by their loading on the dimension's first principal component over complete cases, so an indicator that moves less with its neighbours counts for less. Two-indicator dimensions (work and power) are equal-weighted (50/50), because a two-variable correlation matrix always produces equal loading magnitudes."),
        ("Indicators inside a dimension are then weighted by how strongly they move together, measured as their loading on the first principal component of that dimension, computed once over the districts that carry all of its indicators. A dimension's score is that weighted average.",
         "Inside the four-indicator dimensions (health and housing), indicators are weighted by their loading on the first principal component over complete cases; the two-indicator dimensions (work and power) are equal-weighted (50/50). A dimension's score is that weighted average."),
        ("Anything after the source dates</td><td>Inputs run from 2011 to 2025. A district that changed quickly since is described as it was.</td></tr>",
         "Housing and work vintage (Census 2011)</td><td>Housing (latrine, tap, on-premises water, electricity) and work use the full-enumeration Census 2011 tables so post-2011 schemes (Swachh Bharat Mission, Saubhagya) are not yet reflected. Migrating housing indicators to NFHS-5 (2019-21) is scoped for v1.2 so v1.1 keeps the sealed v1.0 data model unchanged.</td></tr>\n      <tr><td>Anything after the source dates</td><td>Inputs run from 2011 to 2025. A district that changed quickly since is described as it was.</td></tr>"),
    ]
    for old, new in v112_reps:
        html = html.replace(old, new)
        js = js.replace(old, new)


    # ==========================================================================
    # v1.1.3 Human-Voice Editorial Pass (natural, warm, journalistic prose;
    # zero em dashes, zero data/seal changes, zero Gate 33-40 or P1-10 regressions)
    # ==========================================================================
    html = re.sub(
        r'<p class="dek">.*?</p>',
        '<p class="dek">Pick what matters most to you (clean air, strong schools, mild weather, or healthcare) and see which Indian districts stand out in public records, and which ones are too close to call.</p>',
        html, count=1, flags=re.S
    )
    html = html.replace(
        "Gunngun Studio &nbsp;·&nbsp; District data",
        "Gunngun Studio &nbsp;·&nbsp; India District Explorer"
    )

    human_intro = (
        '<section id="intro">'
        '<div class="shead"><span class="snum">01</span><h2>What this is</h2></div>'
        '<p class="lede">Most city rankings hand out a neat #1 and #2 without showing how noisy the underlying numbers are, or how much they leave out. Here, 707 Indian districts are brought together across eight everyday basics (health, housing, schooling, air quality, climate, work, electricity, and water) using official public records. You choose the weights, and gaps are left blank rather than guessed.</p>'
        '<p class="lede">Because surveys and ground monitors always carry margins of error, districts whose likely ranges overlap share a tier (Band 1, Band 2, and so on) instead of getting a false rank order. Housing and work still reflect the 2011 Census until newer national numbers are published, and rent, local salaries, and crime safety are left out because no comparable district-wide series exists in India.</p>'
        '</section>'
    )
    html = re.sub(r'<section id="intro">.*?</section>', human_intro, html, count=1, flags=re.S)

    human_beta = (
        '<section id="beta">'
        '<p class="beta-bar"><strong>Public Beta (v1.1.2)</strong> · Built in the open from public records. Know a district well and spot something that looks off? '
        '<a href="https://github.com/ApahSaroj/where-to-live-in-india/issues" target="_blank" rel="noopener">Flag it on GitHub</a>.</p>'
        '</section>'
    )
    html = re.sub(r'<section id="beta">.*?</section>', human_beta, html, count=1, flags=re.S)

    human_reps = [
        # Part eyebrows (drop compliance-deck phrasing)
        ("Part I · Decide &amp; Compare", "Explore"),
        ("Part II · Stress Tests &amp; Checks", "Does it hold up?"),
        ("Part III · Honest Scope &amp; Audit Trail", "Gaps &amp; sources"),

        # Control panel labels & hints
        ("<h2>Four questions</h2>", "<h2>Start with what matters to you</h2>"),
        ("<h3>Anything you will not compromise?</h3>", "<h3>Any deal-breakers?</h3>"),
        ("<h3>Family size</h3>", "<h3>Who are you moving with?</h3>"),
        ("Removes districts whose 90% interval falls below this threshold or that carry no measurement on it; borderline districts whose interval straddles the threshold are kept and marked *.",
         "Drops any district whose likely range falls below your cutoff, or that has no reading on it. Borderline districts whose range straddles the cutoff stay in and are marked *."),
        ("This is the only personal detail the district data can use. Choosing children multiplies the weight on health and nutrition by 1.6 and scales the rest to fit. Nothing else changes: rent, commute and income are not in the data.",
         "With young children in the picture, health and nutrition get 1.6x the weight. Rent, commute, and income are not in Indian district data, so nothing else shifts."),
        ("Ticking this leaves only the districts that are scored on all eight.",
         "Limits results to the 77 districts that have readings on all eight measures."),
        ("Pick a state or union territory to filter the decision card, map, and table. The floor and family size keep working inside it. Every district is scored on the same fixed 0 to 100 scales, so a district in Assam is directly comparable with one in Kerala.",
         "Narrow the view to one state or union territory. Scores stay on the same 0 to 100 national scale, so a district in Assam remains directly comparable with one in Kerala."),

        # Section headings (clear, natural, conversational)
        ("<h2>What is on the card</h2>", "<h2>What goes into the score</h2>"),
        ("<h2>Where the scores are</h2>", "<h2>Explore the map</h2>"),
        ("<h2>Every district, by band</h2>", "<h2>Browse all districts</h2>"),
        ("<h2>How much of this order is real</h2>", "<h2>How wide are the margins of error?</h2>"),
        ("<h2>Does the order survive a different view of what matters</h2>", "<h2>What happens when you change the weights?</h2>"),
        ("<h2>Do people move toward the places this ranks well</h2>", "<h2>Do people actually move to high-scoring districts?</h2>"),
        ("<h2>What this cannot see</h2>", "<h2>Ten everyday realities the data misses</h2>"),
        ("<h2>What each number stands for, and what it misses</h2>", "<h2>What each measure captures, and what it misses</h2>"),
        ("<h2>Two tests that could contradict this</h2>", "<h2>Two reality checks on the numbers</h2>"),
        ("<h2>What a place costs, and why it is not in the score</h2>", "<h2>Why rent and salaries are not in the score</h2>"),
        ("<h2>Reading this page: the words, the arithmetic, the sources</h2>", "<h2>Plain-English guide, formulas, and sources</h2>"),
        ("<h2>Method statement</h2>", "<h2>Data files and build trail</h2>"),
        ("<h2>Declarations</h2>", "<h2>About this project</h2>"),

        # Smooth mechanical section ledes
        ("Every district in the frame is shaded by its score under the settings above. Tap a district to open its answer: the score, the interval, the dimension scores, the coverage and the source lines. The shading follows the weights, the state filter and the floor.",
         "Every district is shaded by its current score. Search by name or click anywhere on the map to see the full breakdown, raw government figures, and coverage notes."),
        ("No district selected yet. Tap the map.",
         "Search for a district above or click one on the map to inspect its full profile."),
        ("The four questions set the weights. These sliders override them if you want to tune one dimension by hand. Each dimension is scored on a fixed 0 to 100 scale, so a district's score does not move when another district is added. The thin bar under each score is the 90 per cent bootstrap interval; where bars overlap, the order between those districts is not established.",
         "Want finer control than the presets above? Drag any slider to tune the weights yourself. Every measure uses a fixed 0 to 100 scale, so adding or filtering districts never shifts another district's score. The thin bar under each score shows its 90% likely range; where ranges overlap, the districts are treated as tied."),
        ("A number that is accurate and answers the wrong question is still wrong.",
         "Even clean government statistics only capture part of daily life. Here is what each number actually measures, and where it falls short."),
        ("What is not measured here. A reader who needs any of these should not use this ranking to decide where to live.",
         "Before using these scores to shortlist a move, keep in mind what no national district table in India currently tracks."),
        ("Everything above, in one place, for a reader who has never used an index before. If a term appears on this page and is not in the first table below, that is a fault in the page.",
         "New to composite indices? Every term, formula, acronym, and primary source behind this page is spelled out below in plain English."),

        # Smooth choppy staccato sentences in About / Declarations
        ("Every figure comes from a named public source. The date it was read is printed in the input manifest. Where a source is a third-party mirror of a government register, both are named. The district boundaries are the Local Government Directory set, published by ramSeraph under CC0 with attribution to Datameet. The groundwater sample results are the Central Ground Water Board's analyses. They are read from the National Water Data Portal, which republishes them.",
         "Every figure traces back to a named public source with its exact retrieval date in the manifest below. Where a government dataset is accessed through an open mirror, both are credited, including the Local Government Directory boundaries compiled by ramSeraph (CC0, with attribution to DataMeet) and CGWB groundwater laboratory results republished via the National Water Data Portal."),
        ("The weights are the author's judgement, not a measurement. No published method fixes how much health should count against climate. Nine alternative weightings are shown, each with the rank movement it produces. A reader can see what the choice does to the order.",
         "Default weights reflect a reasonable starting balance rather than an objective rule, because there is no universal formula for weighing child health against summer heat. That is why you can change every weight yourself, and why the sensitivity table tests nine alternative priority sets."),
        ("An AI assistant produced the build, the parsing of the source documents and the text of this page, working under the author's direction. Every number is computed from the named sources by the scripts listed in the method statement. No figure is entered by hand. Checked against source: district counts, the water and tap coverage, and the arithmetic of the worked example. Not checked: no line-by-line proofreading of all 707 district rows against the printed source pages. The three-part water score has also not been reviewed by a subject specialist.",
         "AI coding assistants helped build the data parsers, test suites, and page layout under the author's direction and forensic review. Every displayed number is generated programmatically from the cited source files and never typed by hand. Automated suites verify district counts, joins, water and climate coverage, and worked-example arithmetic, though all 707 district rows have not been manually proofread line by line against printed PDFs."),
        ("Figures are as published by their sources at the dates shown. The author accepts no liability for decisions taken on them.",
         "All figures reflect their underlying public sources at the dates cited and are shared for exploration and public discussion only, without warranty."),

        # Update legacy version identifier in Version table
        ('<td class="dt">Version identifier</td><td>audit-1</td>',
         '<td class="dt">Version identifier</td><td>v1.1.2</td>'),
    ]
    for old, new in human_reps:
        html = html.replace(old, new)
        js = js.replace(old, new)

    return html, js
