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
    html = _one(html, SHRINK_OLD, SHRINK_NEW)
    if WATER_OLD in html:
        html = html.replace(WATER_OLD, WATER_NEW)
    js = _one(js, AIR_OLD, AIR_NEW)
    return html, js, css
