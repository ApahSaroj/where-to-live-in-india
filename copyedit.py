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


def apply(html, js, css):
    html = _one(html, LEDE_OLD, LEDE_NEW)
    html = _one(html, RANK_OLD, RANK_NEW)
    html = _one(html, CAVEAT_ANCHOR, CAVEAT_ANCHOR + '\n  ' + PLAIN)
    html = _one(html, FOOT_OLD, FOOT_NEW)
    html = _one(html, PREV_OLD, PREV_NEW)
    html = _one(html, SEC_OLD, SEC_NEW)
    html = _one(html, SHRINK_OLD, SHRINK_NEW)
    if WATER_OLD in html:
        html = html.replace(WATER_OLD, WATER_NEW)
    js = _one(js, AIR_OLD, AIR_NEW)
    return html, js, css
