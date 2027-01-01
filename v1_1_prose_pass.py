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

    return html, js
