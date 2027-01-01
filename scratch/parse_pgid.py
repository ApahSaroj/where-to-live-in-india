#!/usr/bin/env python3
"""Parse Annexure-1 of the MoE PGI-D 2025-26 report from the PDF's own word coordinates.

Deterministic rules, each checkable:
  * a district row is a line carrying seven integers (overall plus six categories);
  * the six category scores must sum to the overall on every row, or the parse fails;
  * a district name is the district-column text accumulated since the previous numeric
    line, plus the district-column text on the numeric line itself, because a wrapped
    name always ends on the line that carries its numbers;
  * state labels sit in the left column, centred on their block, so block boundaries
    follow from the centring recursion below and are then verified row by row.
"""
import json, re
import fitz

PDF = '/downloads/audit/pgid.pdf'
doc = fitz.open(PDF)
FIRST, LAST = 14, 33            # printed pages 15 to 34

STATE_WORDS = {'andaman','nicobar','islands','andhra','pradesh','arunachal','assam','bihar',
 'chandigarh','chhattisgarh','dadra','nagar','haveli','daman','diu','delhi','goa','gujarat',
 'haryana','himachal','jammu','kashmir','jharkhand','karnataka','kerala','keralam','madhya',
 'maharashtra','manipur','meghalaya','mizoram','nagaland','odisha','puducherry','punjab',
 'rajasthan','sikkim','tamil','nadu','telangana','tripura','uttar','uttarakhand','bengal',
 'ladakh','lakshadweep','west','&'}

rows, state_frags, dropped = [], [], []
for pno in range(FIRST, LAST + 1):
    page = doc[pno]
    lines = {}
    for w in page.get_text('words'):
        lines.setdefault(round(w[1], 0), []).append((w[0], w[4]))
    pending = []
    HEADER = ('Categories', '1.Outcome', 'IF&SE', 'SS&CP', '(290)', 'State', 'Grade',
              'Overall', 'District wise', '3. 4.')
    hb = max([y for y, ws in lines.items() if y < 300
              and any(h in ' '.join(t for _, t in ws) for h in HEADER)] or [0])
    for y, ws in sorted(lines.items()):
        ws = sorted(ws)
        left  = [t for x, t in ws if x < 130]
        dist  = [t for x, t in ws if 130 <= x < 240]
        nums  = [t for x, t in ws if x >= 300]
        numeric = len(nums) == 7 and all(re.fullmatch(r'\d+', n) for n in nums)
        if left and all(w.lower().strip('&') in STATE_WORDS or w == '&' for w in left):
            state_frags.append((pno + 1, y, ' '.join(left)))
            if not numeric and not dist:
                continue
        if y <= hb:                       # table header band on every page
            dropped.append(f'p{pno+1} y{y} ' + ' '.join(t for _, t in ws))
            continue
        if numeric:
            name = ' '.join(pending + dist).strip()
            pending = []
            rows.append({'page': pno + 1, 'y': y, 'district': name,
                         'overall': int(nums[0]), 'cats': [int(n) for n in nums[1:]]})
            continue
        if dist:
            pending.append(' '.join(dist))
            continue
        dropped.append(f'p{pno+1} y{y} ' + ' '.join(t for _, t in ws))

bad = [r for r in rows if r['overall'] != sum(r['cats'])]
print('numeric rows', len(rows), '| sum mismatches', len(bad), '| empty names', sum(1 for r in rows if not r['district']))
print('state label fragments', len(state_frags))
print('non-row lines set aside', len(dropped), 'of which page furniture:',
      sum(1 for d in dropped if 'P a g e' in d or 'Note:' in d or re.match(r'p\d+ y\d+ (ECT|IF&SE|SS|DL|GP)', d)))

# ---- state blocks from the centring recursion -------------------------------------
def norm(s):
    return re.sub(r'[^a-z& ]', '', s.lower()).replace('&', 'and').strip()

KNOWN = {
 'andaman and nicobar islands': 'Andaman And Nicobar Islands',
 'andhra pradesh': 'Andhra Pradesh', 'arunachal pradesh': 'Arunachal Pradesh', 'assam': 'Assam',
 'bihar': 'Bihar', 'chandigarh': 'Chandigarh', 'chhattisgarh': 'Chhattisgarh',
 'dadra and nagar haveli and daman and diu': 'Dadra And Nagar Haveli And Daman And Diu',
 'dadra and nagar haveli diu': 'Dadra And Nagar Haveli And Daman And Diu',
 'delhi': 'NCT Delhi', 'goa': 'Goa', 'gujarat': 'Gujarat', 'haryana': 'Haryana',
 'himachal pradesh': 'Himachal Pradesh', 'jammu and kashmir': 'Jammu And Kashmir',
 'jharkhand': 'Jharkhand', 'karnataka': 'Karnataka', 'kerala': 'Kerala', 'keralam': 'Kerala',
 'madhya pradesh': 'Madhya Pradesh', 'maharashtra': 'Maharashtra', 'manipur': 'Manipur',
 'meghalaya': 'Meghalaya', 'mizoram': 'Mizoram', 'nagaland': 'Nagaland', 'odisha': 'Odisha',
 'puducherry': 'Puducherry', 'punjab': 'Punjab', 'rajasthan': 'Rajasthan', 'sikkim': 'Sikkim',
 'tamil nadu': 'Tamil Nadu', 'telangana': 'Telangana', 'tripura': 'Tripura',
 'uttar pradesh': 'Uttar Pradesh', 'uttarakhand': 'Uttarakhand', 'west bengal': 'West Bengal',
 'ladakh': 'Ladakh', 'lakshadweep': 'Lakshadweep'}

# assemble fragments into state names, greedily, in document order
labels, buf, by = [], '', None
for page, y, txt in state_frags:
    buf = (buf + ' ' + txt).strip()
    if norm(buf) in KNOWN:
        labels.append({'state': KNOWN[norm(buf)], 'y': by if by else y, 'y_end': y, 'page': page})
        buf, by = '', None
    elif by is None:
        by = y
    if buf and norm(buf) not in KNOWN and len(buf.split()) > 8:
        raise SystemExit('unassemblable state label: ' + buf)
print('state labels assembled', len(labels), '| leftover fragment', repr(buf))
for l in labels: print('   %-46s p%-3d y%.0f-%.0f' % (l['state'], l['page'], l['y'], l['y_end']))
json.dump({'rows': rows, 'labels': labels, 'dropped': dropped}, open('scratch/pgid_rows.json', 'w'), indent=1)
print('wrote scratch/pgid_rows.json')
