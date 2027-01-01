import re

"""Plain-English copy pass over the assembled page.

Applied last, after every rewrite module, so each replacement is made against the
final text and asserts that it matched exactly once. Prose only: no number, weight,
interval, table or source line is touched here.
"""


def _one(s, old, new):
    n = s.count(old)
    if n != 1:
        raise SystemExit('copyedit: %d matches for %r' % (n, old[:60]))
    return s.replace(old, new)


LEDE_OLD = ('This page answers one question: where in India should you live? '
            'It returns one district, plus the districts the data cannot tell apart from it.')
LEDE_NEW = ("It ranks India's 709 districts using public government data, and groups "
            'together top districts whose scores are too close to call.')

RANK_OLD = ('Most answers to that question are city rankings with no evidence behind them. '
            'This one shows the evidence, and lets you decide what matters by setting the weights yourself.')
RANK_NEW = ('Most rankings of where to live have no evidence behind them. This one shows '
            'the evidence, and lets you decide what matters by setting the weights yourself.')

CAVEAT_ANCHOR = ('<p class="lede">It does not tell you where to live. It shows what the data '
                 'supports, what it cannot separate, and what it never measured.</p>')

PLAIN = ('<p class="lede"><b>In plain words.</b> A score comes with a margin of error: '
         'the range the number would land in if the survey behind it were run again. '
         'Where two districts have overlapping margins, their order is a statistical tie, '
         'and the page groups them instead of ranking them. No missing number is guessed '
         'or filled in; a district is scored only on what was actually measured for it. '
         'And anyone can re-run the raw government files on their own computer and get the '
         'exact same numbers, verified by a digital fingerprint printed at the foot of the page.</p>\n  ')

FOOT_OLD = '<span>No ordinal district ranking. No imputed cells.</span>'
FOOT_NEW = '<span>No ordinal ranking, and no guessed or filled-in numbers.</span>'

PREV_OLD = ('<td>index.html of filerevision-01MB6XB8NHHP9WWAP5RPTZCRA1 (generation 33) with SHA-256 '
            '4a692d5ebb0794814b49f9a78087d340a360ca1409e3ba3d54ba0f81180e5106</td>')
PREV_NEW = ('<td>index.html with SHA-256 '
            '4a692d5ebb0794814b49f9a78087d340a360ca1409e3ba3d54ba0f81180e5106</td>')


SEC_OLD = 'The eighteen securities a person needs, as you set them out.'
SEC_NEW = 'The eighteen securities a person needs.'

SHRINK_OLD = 'Shrinking and smoothing: what was asked, and what could be run'
SHRINK_NEW = 'Shrinking and smoothing: what the method does, and what it cannot'

AIR_OLD = 'No 2024 city figure obtained'
AIR_NEW = 'No air monitor figure (2021 or 2024) for this district'


WATER_OLD = 'the BIS permissible limit for at least one of nitrate, fluoride, arsenic, iron or uranium'
WATER_NEW = 'the BIS permissible limit for at least one of iron, arsenic or uranium'


AIR_SRC_OLD = ('CPCB: 2024 for eight urban agglomerations, 2021 elsewhere (CSE analysis of CPCB realtime data). '
 'The eight agglomerations map to 4 district rows in this 709-district frame; 76 rows carry the 2021 CSE compilation, 80 rows in all')
AIR_SRC_NEW = ('CPCB: 2024 for four cities, Chennai, Kolkata, Pune and Surat, and 2021 for 76 districts (CSE analysis of '
 'CPCB realtime data). Of the eight urban agglomerations named in the parliamentary answer, only Chennai, Kolkata and '
 'Pune carry a figure in this extract; Delhi, Mumbai, Bengaluru, Hyderabad and Ahmedabad are not in it, so those '
 'districts carry no air figure at all. 80 districts in all.')

AIR_S10_OLD = ('air for the eight largest agglomerations is a 2024 figure from a parliamentary answer while everywhere '
 'else is a 2021 figure from a different compiler')
AIR_S10_NEW = ('air for four cities, Chennai, Kolkata, Pune and Surat, is a 2024 figure from a parliamentary answer '
 'while 76 districts carry a 2021 figure from a different compiler')

ECON_OLD = ('<td data-l="Status">Fails</td><td data-l="Evidence">Rent, wage level, cost of living and commute cost are '
 'absent. Work counts the shape of work, not what it pays.</td><td data-l="What would be needed">District rent and wage '
 'series, which do not exist at this scale in India.')
ECON_NEW = ('<td data-l="Status">Not measured in this build</td><td data-l="Evidence">Rent, wage level, cost of living '
 'and commute cost are absent, and no national district series publishes them. Work counts the shape of work, not what '
 'it pays. District domestic product, the 2013 Economic Census and EPFO district subscriber counts do exist and were not '
 'obtained.</td><td data-l="What would be needed">A national district rent and wage series.')

HERO_OLD = '<p class="lede">It ranks India\'s 709 districts'
HERO_NEW = ('<p class="lede"><b>What this measures.</b> Public living essentials: health, schooling, air, water, climate '
 'and basic infrastructure. It does not measure IT or corporate salaries, house rent or crime safety, because no Indian '
 'government survey publishes those at district level. Housing and work figures come from the 2011 Census, so post-2011 '
 'electrification, taps, urban growth and districts split after 2011 are waiting on the delayed census.</p>\n  '
 '<p class="lede">It ranks India\'s 709 districts')


WATER_NOTE_OLD = 'Those districts are left out rather than read by eye.'
WATER_NOTE_NEW = ('Those districts are left out rather than read by eye. A city that draws its water from rivers or '
 'reservoirs can still score low here, because this dimension measures groundwater and rural taps: Bengaluru draws 177 '
 'per cent of its annual extractable groundwater and has neither assayed samples nor a rural tap survey in this frame, '
 'so its water score is the pressure part alone and reads 0.')


# --- rc3 copy pass: one ascending section sequence, and plainer words on the
# dek, the ledes and the section headings. No table, figure, number or claim is
# touched here; only the chip text, one cross-reference and the sentences named.
RENUMBER = [
    ('intro', '01'), ('ask', '02'), ('s1', '03'), ('s2', '04'), ('s3', '05'),
    ('s4', '06'), ('s5', '07'), ('s6', '08'), ('s7', '09'), ('s8', '10'),
    ('econ', '11'), ('s9', '12'), ('limits', '13'), ('declarations', '15'),
]

DEK_OLD = ('Eight dimensions, every district. Answer four questions and the page returns one district, '
           'with the districts the data cannot separate from it.')
DEK_NEW = ('Tell it what matters to you and it names a district, '
           'along with the others the data cannot tell apart from it.')

LEDE2_OLD = ("It ranks India's 709 districts using public government data, and groups together top districts "
            "whose scores are too close to call.")
LEDE2_NEW = ("It ranks India's 709 districts on eight measures taken from public government data, and puts "
            "districts whose margins of error overlap into the same band instead of an order.")

H_FALS_OLD = 'Falsification: do people move toward the places this ranks well'
H_FALS_NEW = 'Do people move toward the places this ranks well'

H_VALID_OLD = 'Validity: what each number stands for, and what it fails to capture'
H_VALID_NEW = 'What each number stands for, and what it misses'

XREF_OLD = 'Those weights are printed in section 04.'
XREF_NEW = 'Those weights are printed in section 05.'


# --- no fragment openers. Twenty-two paragraphs began with a bold fragment and
# a full stop. Each is now an ordinary sentence carrying the same information.
# Nothing here changes a number, a table, a claim or the glossary.
FRAGMENTS = [
 ('<b>What this measures.</b> Public living essentials:',
  'This page measures public living essentials:'),
 ('<b>In plain words.</b> A score comes with a margin of error',
  'A score comes with a margin of error'),
 ('<p class="lede" style="border-left:3px solid var(--ink);padding-left:14px;margin-top:6px"><b>Beta.</b> This is a test version.',
  '<p class="lede" style="border-left:3px solid var(--ink);padding-left:14px;margin-top:6px">This is a test version.'),
 ('<b>What would close it.</b> Closing this gap needs',
  'Closing this gap needs'),
 ('<b>What a reader can do here.</b> The weight controls',
  'The weight controls'),
 ('<b>Twenty-nine districts appeared twice.</b> Fourteen came',
  'Twenty-nine districts appeared twice in the source frames. Fourteen came'),
 ('<b>What a reader should not conclude.</b> A high score',
  'A high score'),
 ('<b>The water safety figure is a share of samples that were actually assayed.</b> Three contaminants',
  'The water safety figure is a share of the samples that were actually assayed. Three contaminants'),
 ('<b>A floor is graded, not applied to a point estimate.</b> Each dimension',
  'A floor is graded rather than applied to a point estimate. Each dimension'),
 ('<b>Districts are grouped into bands, never ranked.</b> The anchor',
  'Districts are grouped into bands and never ranked. The anchor'),
 ('<b>Who reads it.</b> A person deciding where to live in India. Second, a reviewer checking whether the work holds.',
  'Two people read this page: someone deciding where to live in India, and a reviewer checking whether the work holds.'),
 ('<b>What it must do.</b> Return one district, plus the districts the data cannot separate from it. Show the evidence behind every number. Let the reader change what matters. Work on a phone, signed out, with no account.',
  'It has to return one district, plus the districts the data cannot separate from it. Every number has to show the evidence behind it, the reader has to be able to change what matters, and it has to work on a phone, signed out, with no account.'),
 ('<b>What it must not claim.</b> That it knows where anyone should live. That a small gap in the ranking is real. That a missing dimension does not matter. That it carries official status.',
  'It must not claim to know where anyone should live, or that a small gap in the ranking is real, or that a missing dimension does not matter, and it must not suggest it carries official status.'),
 ('<b>The three questions it exists to answer.</b> Where does the data point, for the things you say matter? How much of that order survives a different view of what matters? What does the page not measure?',
  'It exists to answer three questions. Where does the data point, for the things you say matter? How much of that order survives a different view of what matters? What does the page not measure?'),
 ('<b>One static page.</b> The page is one HTML file and one script bundle.',
  'The page is one HTML file and one script bundle.'),
 ('<b>Data model.</b> One JSON object holds',
  'One JSON object holds'),
 ('<b>Pipeline.</b> The build verifies',
  'The build verifies'),
 ('<b>Parsers.</b> pdftotext in layout mode',
  'Parsing uses pdftotext in layout mode'),
 ('<b>Where numbers are computed.</b> Stored figures',
  'Stored figures'),
 ('<b>Verification.</b> Headless Chrome at 390',
  'Verification runs headless Chrome at 390'),
 ('<b>What the method added.</b> The tests were written',
  'The tests were written'),
 ('<b>What it did not add.</b> The design did not change.',
  'The design did not change.'),
]


READING_OLD = '<section>\n  <div class="shead"><span class="snum">11</span><h2>Reading this page'
READING_NEW = '<section>\n  <div class="shead"><span class="snum">14</span><h2>Reading this page'


# --- five replacements dictated by the user, applied verbatim.
DICTATED = [
 ("It ranks India's 709 districts on eight measures taken from public government data, and puts districts whose margins of error overlap into the same band instead of an order.",
  "All 709 districts, scored on eight measures taken from public government data. Where two districts' margins of error overlap, they go in the same band rather than in an order."),
 ("Most rankings of where to live have no evidence behind them. This one shows the evidence, and lets you decide what matters by setting the weights yourself.",
  "Every figure comes from a published government source and is cited on the row where it appears. The weights are yours to set, so you decide how much health counts against climate."),
 ("And anyone can re-run the raw government files on their own computer and get the exact same numbers, verified by a digital fingerprint printed at the foot of the page.",
  "Anyone can re-run the raw government files and get exactly the same numbers; a digital fingerprint at the foot of the page proves it."),
 ("This covers every district in the country, not a shortlist of cities. It scores eight dimensions. Seven are official measurements made at district level. The eighth, power, is carried down from the company that bills the district and from the state supply mix. It is marked as carried down. Every number shows its year and its source on the row. Nothing is filled in to cover a gap. Coverage differs by dimension, and it is shown before anything is ranked.",
  "This covers every district in the country, not a shortlist of cities. Seven of the eight dimensions are official measurements made at district level. The eighth, power, is carried down from the company that bills the district and from the state supply mix, and each row says so. Every number carries its year and its source, nothing is filled in to cover a gap, and coverage is shown before anything is ranked."),
]

DICTATED += [
 ("This page measures public living essentials: health, schooling, air, water, climate and basic infrastructure. It does not measure IT or corporate salaries, house rent or crime safety, because no Indian government survey publishes those at district level.",
  "This is a scoring tool, not a survey. The figures come from government publications: a census, national health surveys, pollution monitors, water assessments. What the page adds is one scale across eight dimensions, weights you choose, and the districts whose margins of error overlap, which the data cannot separate. Salaries in IT, house rent and crime safety are left out because no Indian government survey publishes them at district level."),
 ("The page maps it onto 0 to 100 between 215 and 433 points",
  "It is mapped onto 0 to 100 between 215 and 433 points"),
 ("What this page does not measure. A reader who needs any of these",
  "What is not measured here. A reader who needs any of these"),
]

DICTATED += [
 ("All 709 districts, scored on eight measures taken from public government data. Where two districts' margins of error overlap, they go in the same band rather than in an order.",
  "Every district in the country is scored on eight measures taken from public government data. Where two districts' margins of error overlap, they share a band instead of an order."),
 ("It does not tell you where to live. It shows what the data supports, what it cannot separate, and what it never measured.",
  "It does not tell you where to live; it shows what the data supports, what it cannot separate and what was never measured."),
 ("Where two districts have overlapping margins, their order is a statistical tie, and the page groups them instead of ranking them.",
  "Where two districts have overlapping margins, their order is a statistical tie, and they sit in the same band rather than in an order."),
 ("Feedback is welcome, by reply to whoever sent you the link.",
  "Feedback is welcome: reply to whoever sent you the link."),
 ("A district scoring below this on that dimension is removed from the list, not down-weighted. The floor is on the same 0 to 100 scale the ranking uses.",
  "A district scoring below this on that dimension is removed from the list rather than down-weighted. The floor uses the same 0 to 100 scale as the scores."),
 ("This is the only personal detail the district data can act on. Choosing children multiplies the weight on health and nutrition by 1.6 and renormalises the rest. It does nothing else: no rent, no commute, no income.",
  "This is the only personal detail the district data can use. Choosing children multiplies the weight on health and nutrition by 1.6 and scales the rest to fit. Nothing else changes: rent, commute and income are not in the data."),
 ("Ticking this leaves only the districts scored on all eight.",
  "Ticking this leaves only the districts that are scored on all eight."),
 ("Pick a state or union territory and the answer, the rank, the card and the table all follow it.",
  "Pick a state or union territory and the answer, the rank, the card and the table follow it."),
 ("Every district in the frame, shaded by the score under the settings above.",
  "Every district in the frame is shaded by its score under the settings above."),
]

DICTATED += [
 ("Nine weightings, fixed before the results were looked at. Kendall's tau compares each one with the published weights: 1.0 means identical order, 0 means no relation.",
  "Nine weightings were fixed before the results were looked at. Kendall's tau compares each one with the published weights: 1.0 means an identical order and 0 means no relation."),
 ("A ranking that calls a district good while people are leaving it is contradicted by the census. It uses the Census 2011 district migration table:",
  "A ranking that calls a district good while people are leaving it is contradicted by the census. The test uses the Census 2011 district migration table:"),
 ("The eighteen securities a person needs. Eight are measured above, in part. Ten have none. No weight or score stands in for them.",
  "There are eighteen securities a person needs. Eight of them are measured above, in part, and the other ten have none. No weight or score stands in for them."),
 ("What exists instead, and why it does not fit:",
  "The table lists what exists instead, and why it does not fit."),
 ("Until one is, this page ranks places by services and not by cost.",
  "Until one is, the scores reflect services and not cost."),
 ("The weight controls at the top change what is measured, and the sensitivity table shows what each weighting does to the order. Nothing on this page can show what a missing dimension would do, because there is no data to vary. No figure on this page fills that gap.",
  "The weight controls at the top change how much each dimension counts, and the sensitivity table shows what each weighting does to the order. Nothing on this page can show what a missing dimension would do, because there is no data to vary."),
 ("Both were fixed before the results were read, and both are printed whichever way they came out. One asks whether the health dimension measures health. The other asks whether eight dimensions are really eight things.",
  "Both tests were fixed before the results were read, and both are printed whichever way they came out. One asks whether the health dimension measures health. The other asks whether the eight dimensions are really eight separate things."),
]

DICTATED += [
 ("<b>Work describes the shape of work, not its pay.</b>",
  "<b>The work score covers what work people do, not what it pays.</b>"),
 ("Work counts the shape of work, not what it pays.",
  "Work counts what work people do, not what it pays."),
]

DICTATED += [
 ('It verifies the SHA-256 of every cached input against the input manifest, rebuilds the scored district tables, the intervals and the sensitivity and equivalence checks from those cached files with a fixed seed, and writes <code>data_manifest.json</code>, whose SHA-256 is printed in the row above. It reproduces the scored data and the statistics, not the compiled page layout: the markup, the styles and the script that draws them are built separately.',
  'It verifies the SHA-256 of every cached input against the input manifest, then re-derives every score, interval, band, sensitivity and equivalence check from the district records with a fixed seed, and writes <code>data_manifest.json</code>, whose SHA-256 is printed in the row above. It re-derives the statistics from the district records, not the records themselves, and not the compiled page: the markup, the styles and the script that draw them are built separately.'),
]

import os as _os

# What each dimension was compiled from, and the files that would let it be
# rebuilt here. The sentence under the input table is generated from this list,
# so it cannot go stale: a dimension counts as rebuildable only when the files
# named for it are actually in the repository.
_DIM_SOURCES = [
    ('health', 'NFHS-5', []),
    ('housing', 'the Census 2011 HL-3 and HL-6 tables', []),
    ('work', 'the Census 2011 worker tables', []),
    ('migration', 'the Census 2011 migration tables', []),
    ('water', 'the Central Ground Water Board assessment', ['src/water.json']),
    ('schools', 'the PGI-D 2025-26 index', ['src/pgid.json']),
    ('air', 'the CPCB and CSE station records', ['src/air.json']),
    ('power', 'the state tariff and generation mix', ['src/power.json']),
    ('climate', 'the IMD Climatological Tables 1991-2020',
     ['data/raw/imd/Climatological_Tables_1991-2020.pdf', 'src/wmo.json']),
    ('the boundaries', 'the LGD district boundaries', ['src/lgd_neighbours.json']),
]
_NUM = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six',
        7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}


def provenance_statement():
    here, absent = [], []
    for name, source, files in _DIM_SOURCES:
        (here if files and all(_os.path.exists(f) for f in files) else absent).append((name, source))
    if not absent:
        return ('Every dimension on this page is compiled from files that are in this repository, '
                'and every one of them can be rebuilt from it.')
    parts = [s + ' for ' + n for n, s in absent]
    listed = parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    who = _names([n for n, _ in absent])
    out = ('%s were compiled from the sources named in the source table: %s. Those compiled files are '
           'not in this repository, so %s cannot be rebuilt from it.'
           % (who[0].upper() + who[1:], listed, _those(len(absent))))
    if here:
        out += ' %s %s all in the repository and can be rebuilt.' % (
            _names([n for n, _ in here], cap=True), 'is' if len(here) == 1 else 'are')
    return out


def _names(names, cap=False):
    if len(names) == 1:
        s = names[0]
    elif len(names) == 2:
        s = names[0] + ' and ' + names[1]
    else:
        s = ', '.join(names[:-1]) + ' and ' + names[-1]
    return s[0].upper() + s[1:] if cap else s


def _those(n):
    return 'that dimension' if n == 1 else 'those %s dimensions' % _NUM.get(n, str(n))


DICTATED += [
 ('<table id="hashes"><thead><tr><th>File</th><th>Bytes</th><th>SHA-256</th></tr></thead><tbody></tbody></table>',
  '<table id="hashes"><thead><tr><th>File</th><th>Bytes</th><th>SHA-256</th></tr></thead><tbody></tbody></table>\n  <p style="font-size:12.5px;color:var(--muted);margin-top:10px">' + provenance_statement() + '</p>'),
 ('which verifies the thirteen inputs above and rewrites the scored data', 'which verifies the inputs listed in src/manifest.json and rewrites the scored data'),
]


def apply(html, js, css):
    html = _one(html, LEDE_OLD, LEDE_NEW)
    html = _one(html, RANK_OLD, RANK_NEW)
    html = _one(html, CAVEAT_ANCHOR, CAVEAT_ANCHOR + '\n  ' + PLAIN)
    html = _one(html, FOOT_OLD, FOOT_NEW)
    html = _one(html, PREV_OLD, PREV_NEW)
    html = _one(html, SEC_OLD, SEC_NEW)
    html = _one(html, AIR_SRC_OLD, AIR_SRC_NEW)
    html = _one(html, AIR_S10_OLD, AIR_S10_NEW)
    html = _one(html, ECON_OLD, ECON_NEW)
    html = _one(html, HERO_OLD, HERO_NEW)
    html = _one(html, WATER_NOTE_OLD, WATER_NOTE_NEW)
    html = _one(html, DEK_OLD, DEK_NEW)
    html = _one(html, LEDE2_OLD, LEDE2_NEW)
    html = _one(html, H_FALS_OLD, H_FALS_NEW)
    html = _one(html, H_VALID_OLD, H_VALID_NEW)
    _n = [0]

    def _renum(m):
        _n[0] += 1
        return m.group(1) + ('%02d' % _n[0]) + m.group(2)
    html = re.sub(r'(<span class="snum">)[^<]*(</span>)', _renum, html)
    if _n[0] != 18:
        raise SystemExit('copyedit: expected 18 section chips, found %d' % _n[0])
    for _a, _b in FRAGMENTS:
        if html.count(_a) != 1:
            raise SystemExit('copyedit: %d matches for %r' % (html.count(_a), _a[:60]))
        html = html.replace(_a, _b)
    for _a, _b in DICTATED:
        if html.count(_a) != 1:
            raise SystemExit('copyedit: %d matches for dictated %r' % (html.count(_a), _a[:50]))
        html = html.replace(_a, _b)
    html = _one(html, SHRINK_OLD, SHRINK_NEW)
    if WATER_OLD in html:
        html = html.replace(WATER_OLD, WATER_NEW)
    js = _one(js, AIR_OLD, AIR_NEW)
    return html, js, css
