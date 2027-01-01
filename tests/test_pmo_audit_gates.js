#!/usr/bin/env node
/**
 * PMO audit gates, run against the CURRENT build. Read-only.
 *
 * These tests are written to fail where the app falls short. Nothing in this file
 * changes the app: it loads src/appRuntime.ts through tests/harness.js and asserts
 * on what the current code actually does.
 *
 * Gate A  No secret ranking inside indistinguishable intervals.
 * Gate B  Hard floors are non-compensatory, including for unmeasured dimensions.
 * Gate C  Provenance completeness and label correctness on every source row.
 * Gate D  LGD join integrity and how post-2011 split districts inherit 2011 figures.
 *
 * Run: node tests/test_pmo_audit_gates.js
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { loadApp, ROOT } = require('./harness.js');

const results = [];
function test(gate, name, fn) {
  let out;
  try { out = fn(); } catch (e) { out = { pass: false, detail: 'threw: ' + (e && e.message || e) }; }
  results.push({ gate, name, pass: !!out.pass, detail: out.detail || '' });
  const tag = out.pass ? 'PASS' : 'FAIL';
  console.log(`${tag}  ${gate}  ${name}\n        ${out.detail || ''}`);
}
const pass = (detail) => ({ pass: true, detail });
const fail = (detail) => ({ pass: false, detail });

const app = loadApp();
const DATA = app.DATA;

function renderWith(opts) {
  app.setFloor('', 0);
  app.setCov(false);
  app.setState('');
  app.setKids(false);
  app.setPrio('balanced');
  if (opts) {
    if (opts.floor) app.setFloor(opts.floor[0], opts.floor[1]);
    if (opts.cov) app.setCov(true);
  }
  app.render();
  return app.__ctx.window.__rows || [];
}

function overlaps(a, b) { return a.lo <= b.hi && a.hi >= b.lo; }

// ---------------------------------------------------------------- GATE A
console.log('\n=== GATE A: no secret ranking ===');
const rowsA = renderWith();
const top = rowsA.slice(0, 60).map(x => ({ x, b: app.bootstrap(x.r) }));

test('A', 'A1 the list prints no ordinal rank number', () => {
  const html = app.rowHtml(rowsA[0], 0);
  const m = html.match(/class="rk[^"]*">([^<]*)</);
  if (!m) return pass('no rank cell in row markup');
  if (/^\s*\d+\s*$/.test(m[1])) return fail(`row markup prints ordinal rank "${m[1].trim()}" at rowHtml() -> <span class="rk num"> (appRuntime.ts:647)`);
  return pass(`rank cell reads "${m[1]}"`);
});

test('A', 'A2 bands partition the pool, never overlap by construction, and read alphabetically', () => {
  const bands = {};
  rowsA.forEach(x => { (bands[x.band] = bands[x.band] || []).push(x); });
  const keys = Object.keys(bands).map(Number).sort((a, b) => a - b);
  const notAlpha = [];
  keys.forEach(b => {
    const names = bands[b].map(x => x.r.district);
    const sorted = names.slice().sort((p, q) => p.localeCompare(q));
    if (names.join('|') !== sorted.join('|')) notAlpha.push('band ' + b);
  });
  const bad = [];
  for (let i = 0; i < keys.length - 1; i++) {
    const anchorLo = Math.max.apply(null, bands[keys[i]].map(x => x.lo));
    const nextMaxHi = Math.max.apply(null, bands[keys[i + 1]].map(x => x.hi));
    if (!(nextMaxHi < anchorLo)) bad.push(`band ${keys[i + 1]} reaches ${nextMaxHi.toFixed(1)}, at or above the anchor lower bound ${anchorLo.toFixed(1)} of band ${keys[i]}`);
  }
  const inOneBand = rowsA.every(x => x.band >= 1);
  if (!inOneBand) return fail('a district has no band');
  if (notAlpha.length) return fail(`${notAlpha.length} bands are not alphabetical inside: ${notAlpha.slice(0, 4).join(', ')}`);
  if (bad.length) return fail(bad.slice(0, 2).join('; '));
  return pass(`${keys.length} bands covering all ${rowsA.length} districts, alphabetical inside, each band strictly above the next band's ceiling`);
});

test('A', 'A3 the answer is the band-1 anchor, with every inseparable peer named', () => {
  const ans = app.answerUnder(rowsA.map(x => ({ r: x.r })), app.W);
  if (!ans) return fail('answerUnder returned null');
  const cand = rowsA.slice(0, 80).map(x => {
    const b = app.bootstrap(x.r, 0, app.W);
    return { name: x.r.district, lo: b.lo, hi: b.hi, score: x.score };
  });
  const maxLo = Math.max.apply(null, cand.map(o => o.lo));
  const anchor = cand.filter(o => o.lo === maxLo).sort((a, b) => a.name.localeCompare(b.name))[0];
  const set = cand.filter(o => o.hi >= maxLo);
  const missingPeers = set.filter(o => o.name !== ans.district && ans.peers.indexOf(o.name) < 0);
  if (ans.district !== anchor.name) return fail(`answerUnder returns ${ans.district}, but the highest lower bound belongs to ${anchor.name} (${maxLo.toFixed(1)})`);
  if (missingPeers.length) return fail(`${missingPeers.length} districts reach the anchor's lower bound but are not named as peers`);
  if (!(ans.lo <= ans.hi)) return fail('interval is inverted');
  return pass(`${ans.district}, lower bound ${ans.lo.toFixed(1)}, interval to ${ans.hi.toFixed(1)}, ${ans.peers.length} inseparable peers`);
});

// ---------------------------------------------------------------- GATE B
console.log('\n=== GATE B: floors are non-compensatory ===');
const noAir = DATA.districts.filter(r => !r.air || r.air.pm25 === null || r.air.pm25 === undefined);
const noWater = DATA.districts.filter(r => !r.water || (r.water.stage == null && r.water.safety == null && r.water.tap == null));

test('B', 'B0 how many districts carry no air measurement at all', () => {
  return pass(`${noAir.length} of ${DATA.districts.length} districts have air === null; ${DATA.counts.air} carry a figure`);
});

test('B', 'B1 an air floor does not admit districts with no air measurement', () => {
  const rows = renderWith({ floor: ['air', 50] });
  const leaks = rows.filter(x => !x.r.air || x.r.air.pm25 === null || x.r.air.pm25 === undefined);
  if (leaks.length) return fail(`${leaks.length} districts with no air measurement survive an air floor of 50, e.g. ${leaks.slice(0, 5).map(x => x.r.district).join(', ')}; appRuntime.ts:586 and :593 skip the floor when dimScore() returns null`);
  return pass('no unmeasured district survives the air floor');
});

test('B', 'B2 a water floor does not admit districts with no water measurement', () => {
  const rows = renderWith({ floor: ['water', 50] });
  const leaks = rows.filter(x => !x.r.water || (x.r.water.stage == null && x.r.water.safety == null && x.r.water.tap == null));
  if (leaks.length) return fail(`${leaks.length} districts with no water measurement survive a water floor of 50, e.g. ${leaks.slice(0, 5).map(x => x.r.district).join(', ')}; same null-skip at appRuntime.ts:586`);
  return pass('no unmeasured district survives the water floor');
});

test('B', 'B3 a district with no air is flagged as unmeasured, not shown as clean', () => {
  const rows = renderWith();
  const one = rows.filter(x => x.missing && x.missing.indexOf('air') >= 0)[0];
  if (!one) return fail('no air-less district in the default pool to inspect');
  const html = app.rowHtml(one, 0);
  const tail = html.split('unmeasured')[1] || '';
  if (!/unmeasured/i.test(html)) return fail(`${one.r.district} has no air figure and its row carries no unmeasured flag`);
  if (!/Air/i.test(tail)) return fail(`${one.r.district} is flagged but the flag does not name air`);
  if (!/<b class="unv">/.test(html)) return fail('the flag is not marked up for the reader');
  return pass(`${one.r.district} carries an unmeasured flag naming air, and its score is ${one.score.toFixed(1)} on ${one.cov} of 8 dimensions with air carried at the measured midpoint`);
});

test('B', 'B4 a missing dimension contributes nothing and is recorded on the row', () => {
  const one = DATA.districts.filter(r => (!r.air || r.air.pm25 == null) && r.health && r.shelter && r.edu)[0];
  if (!one) return pass('no district to test');
  const c = app.composite(one, app.W);
  if (!c.missing || c.missing.indexOf('air') < 0) return fail(`${one.district} has no air figure but composite() does not record air as missing`);
  const wNoAir = Object.assign({}, app.W); wNoAir.air = 0;
  const a = app.composite(one, app.W).score, b = app.composite(one, wNoAir).score;
  if (Math.abs(a - b) > 1e-9) return fail(`${one.district}: score ${a.toFixed(4)} with air weighted but unmeasured against ${b.toFixed(4)} with air dropped, so a missing dimension is still being carried at a value`);
  const iv = app.bootstrap(one, 0, app.W);
  if (!(a >= iv.lo - 1e-9 && a <= iv.hi + 1e-9)) return fail(`${one.district}: score ${a.toFixed(2)} sits outside its own interval ${iv.lo.toFixed(2)} to ${iv.hi.toFixed(2)}`);
  return pass(`${one.district}: air is recorded missing, the score is ${a.toFixed(2)} whether air is weighted-but-unmeasured or dropped, and it sits inside its own interval ${iv.lo.toFixed(1)} to ${iv.hi.toFixed(1)}`);
});

// ---------------------------------------------------------------- GATE C
console.log('\n=== GATE C: provenance and labels ===');
const MAN = app.MANIFEST;
const need = {
  publisher: e => e.publisher,
  table_id: e => e.table_id || e.series_id || e.table,
  reference_period: e => e.reference_period || e.period,
  spatial_grain_and_join: e => e.grain || e.lgd_join || e.join_rule,
  access_date_iso: e => e.retrieved,
  raw_sha256: e => e.sha256
};

test('C', 'C1 every manifest entry carries the six provenance fields', () => {
  const missing = {};
  MAN.entries.forEach(e => {
    Object.keys(need).forEach(k => { if (!need[k](e)) { missing[k] = (missing[k] || 0) + 1; } });
  });
  const bad = Object.keys(missing);
  if (bad.length) return fail(`${MAN.entries.length} manifest entries; missing ${bad.map(k => `${k} on ${missing[k]}`).join(', ')}. Present: publisher, retrieved, bytes, sha256, note (appRuntime.ts:7-110)`);
  return pass('all six fields present on every entry');
});

test('C', 'C2 sha256 and access date are well formed', () => {
  const badHash = MAN.entries.filter(e => !/^[0-9a-f]{64}$/.test(e.sha256 || ''));
  const badDate = MAN.entries.filter(e => !/^\d{4}-\d{2}-\d{2}$/.test(e.retrieved || ''));
  if (badHash.length || badDate.length) return fail(`${badHash.length} entries with a malformed hash, ${badDate.length} with a non-ISO date: ${badHash.concat(badDate).map(e => e.file).join(', ')}`);
  return pass(`${MAN.entries.length} entries, all hashes 64 hex, all dates ISO`);
});

test('C', 'C3 the air series has a manifest entry with a raw file hash', () => {
  const air = MAN.entries.filter(e => /air|pm2|cpcb|cse/i.test(e.file + ' ' + e.publisher));
  if (!air.length) return fail('no manifest entry covers the air series, so the PM2.5 figures have no raw file and no hash; the manifest lists ' + MAN.entries.map(e => e.file).join(', '));
  return pass(`${air.length} entries cover air`);
});

test('C', 'C4 air rows are attributed to the right publisher per vintage', () => {
  const years = {};
  DATA.districts.forEach(r => { if (r.air) years[r.air.year] = (years[r.air.year] || 0) + 1; });
  const cse = DATA.districts.filter(r => r.air && String(r.air.year) === '2021');
  const cpcb = DATA.districts.filter(r => r.air && String(r.air.year) === '2024');
  if (!cse.length && !cpcb.length) return pass('no air rows to check: ' + JSON.stringify(years));
  if (cse.length) {
    const lab = app.basis('air', cse[0])[0];
    if (!/CSE/i.test(lab)) return fail(`${cse.length} districts carry 2021 air from the CSE compilation but the chip says "${lab}"`);
    if (/^CPCB$/i.test(lab)) return fail('the 2021 rows are still attributed to CPCB alone');
  }
  if (cpcb.length) {
    const lab = app.basis('air', cpcb[0])[0];
    if (!/CPCB/i.test(lab)) return fail(`${cpcb.length} districts carry the 2024 CPCB annexure but the chip says "${lab}"`);
  }
  return pass(`${cse.length} districts attributed to the CSE compilation of CPCB data, ${cpcb.length} to the CPCB annexure; years present ${JSON.stringify(years)}`);
});

const base = fs.readFileSync(path.join(ROOT, 'src/base_v35.html'), 'utf8');
const trs = base.split('<tr>').map(s => s.split('</tr>')[0].replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim());
const pageText = base.replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&deg;/g, 'deg').replace(/\s+/g, ' ');

test('C', 'C5 the Jal Jeevan row says the coverage is rural only', () => {
  const rows = trs.filter(t => /Jal Jeevan/i.test(t));
  if (!rows.length) return fail('no Jal Jeevan row found in the sources table');
  const rural = rows.filter(t => /rural/i.test(t));
  if (rural.length === rows.length) return pass(`${rows.length} Jal Jeevan rows, all name rural`);
  return fail(`${rows.length} rows mention Jal Jeevan and ${rows.length - rural.length} do not say rural. First: "${rows[0].slice(0, 240)}"; JJM covers rural households only, so a district tap figure read as all households is overstated`);
});

test('C', 'C6 the power rows say tariff, and never claim outage hours', () => {
  const rows = trs.filter(t => /tariff|electricity|CEA|supply mix/i.test(t));
  if (!rows.length) return fail('no power rows found');
  const saysTariff = rows.filter(t => /tariff/i.test(t)).length;
  const claimsOutage = rows.filter(t => /outage|SAIDI|SAIFI|reliab/i.test(t)).length;
  if (claimsOutage) return fail(`${claimsOutage} power rows claim outage or reliability data`);
  if (!saysTariff) return fail('power rows do not say tariff');
  return pass(`${saysTariff} rows name tariff, none claim outage hours`);
});

test('C', 'C7 the water rows name the BIS limit class they use', () => {
  const rows = trs.filter(t => /10500|BIS|water quality/i.test(t));
  const txt = rows.join(' ');
  const acc = /acceptable/i.test(txt), perm = /permissible/i.test(txt);
  if (!rows.length) return fail('no water-quality row found');
  if (!acc && !perm) return fail(`${rows.length} water rows, none names a BIS limit class: "${rows[0].slice(0, 240)}"`);
  if (!acc && perm) return fail(`the water rows say "permissible" but never "acceptable"; BIS IS 10500 sets both classes and the exceedance share depends on which is applied`);
  return pass('both classes named');
});

test('C', 'C8 the water row prints the sample-year range the data actually has', () => {
  const st = path.join(ROOT, 'scratch/staging.json');
  if (!fs.existsSync(st)) return fail('scratch/staging.json missing; run scratch/staging_datasets.py');
  const w = JSON.parse(fs.readFileSync(st, 'utf8')).water;
  const row = trs.find(t => /Ground Water Quality/i.test(t));
  if (!row) return fail('no ground water quality row found');
  const m = row.match(/(\d{4})\s*to\s*(\d{4})/);
  if (!m) return pass('row prints no year range');
  if (Number(m[1]) !== w.year_min || Number(m[2]) !== w.year_max) {
    return fail(`the row prints "${m[1]} to ${m[2]}"; the cached ${w.rows.toLocaleString()} samples run ${w.year_min} to ${w.year_max} (base_v35.html, ground water quality row)`);
  }
  return pass(`row prints ${m[1]} to ${m[2]}, matching the cache`);
});

test('C', 'C9 the method prose states the arithmetic the code actually runs', () => {
  const explain = fs.readFileSync(path.join(ROOT, 'src/explain.html'), 'utf8').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  const prose = pageText + ' ' + explain;
  const problems = [];
  if (!/repeating that whole calculation 200 times/.test(prose)) problems.push('the prose does not state the draw count');
  if (app.DRAWS !== 200) problems.push('the code uses ' + app.DRAWS + ' draws, the prose says 200');
  if (!/5th and 95th percentile of that dimension's measured districts/.test(prose)) problems.push('the prose does not state the missing-dimension rule');
  if (!/unverified/.test(prose) || !/borderline/.test(prose)) problems.push('the prose does not state the floor grades');
  if (!/highest lower bound/.test(prose) || !/alphabetical/.test(prose)) problems.push('the prose does not state the band rule');
  if (!/register code, not its name/.test(prose)) problems.push('the prose does not state what the seed is');
  const b = app.MISS_BOUNDS.air;
  if (!(b && b.hi > b.lo)) problems.push('the missing-dimension bounds are not a range');
  if (problems.length) return fail(problems.join('; '));
  return pass('draw count, missing-dimension rule, floor grades, band rule and seed all stated and matching the runtime');
});

test('C', 'C10 the page logs what it tried and did not use', () => {
  const sec = base.slice(base.indexOf('Tried and not used'), base.indexOf('</section>', base.indexOf('Tried and not used')));
  const text = sec.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  if (!text) return fail('no "Tried and not used" log on the page');
  const need = {
    PLFS: /PLFS 2025/, '585 districts': /585 districts/, '47 pooled cells': /47 cells/, 'six UTs': /[Ss]ix union territories/,
    'NFHS-6': /NFHS-6/, Manipur: /Manipur/, 'Andhra 13': /13 districts/, anaemia: /ICMR/,
    NCRB: /NCRB/, TRAI: /TRAI/, PRANA: /PRANA/, UDISE: /UDISE/, AMRUT: /AMRUT/, ASUSE: /ASUSE/
  };
  const missing = Object.keys(need).filter(k => !need[k].test(text));
  if (missing.length) return fail('the log is missing: ' + missing.join(', '));
  return pass('the log names every dataset that was tried and left out, with the PLFS counts and the NFHS-6 blockers');
});

test('C', 'C11 the page claims only the contaminants the extract actually carries', () => {
  const wq = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/water_quality.json'), 'utf8'));
  const meta = wq.meta || {};
  const empty = meta.empty_parameters || {};
  const text = pageText + ' ' + trs.join(' ');
  const problems = [];
  if (!/iron/.test(text) || !/arsenic/.test(text) || !/uranium/.test(text)) problems.push('the three assayed contaminants are not all named');
  if (empty.fluoride !== 0 || empty.nitrate !== 0) problems.push('the empty columns are not recorded as empty in the data');
  if (!/fluoride/i.test(text)) problems.push('the page does not name fluoride as unmeasured');
  if (!/nitrate/i.test(text)) problems.push('the page does not name nitrate as unmeasured');
  if (/five contaminants|5 contaminants|five parameters/i.test(text)) problems.push('the page still claims five contaminants');
  if (!/at least one valid assay|samples with at least one valid assay/i.test(text)) problems.push('the denominator is not stated');
  if (!/effective coverage through 2023/i.test(text)) problems.push('the effective end of the series is not stated');
  const q = meta.quarantined || {};
  if (!q.total) problems.push('quarantine counts are missing from the data');
  if (problems.length) return fail(problems.join('; '));
  return pass(`three contaminants named, fluoride and nitrate declared unmeasured, denominator and 2023 end stated, ${q.total} cells quarantined in the data`);
});

test('C', 'C12 a district with no assay shows no safety rate, never zero per cent', () => {
  const rows = renderWith();
  const zero = rows.filter(x => x.r.water && (x.r.water.assayed || []).length === 0);
  const withRate = rows.filter(x => x.r.water && x.r.water.safety != null && (x.r.water.assayed || []).length === 0);
  if (withRate.length) return fail(`${withRate.length} districts carry a safety rate without naming a single assayed contaminant`);
  if (!zero.length) return pass('no zero-assay district in the current frame');
  const html = app.rowHtml(zero[0], 0) + app.detail(zero[0].r);
  if (!/no contaminant assayed/i.test(html)) return fail(`${zero[0].r.district} has no assay but neither its row nor its card says so`);
  const s = zero[0].r.water.safety;
  if (s !== null && s !== undefined) return fail(`${zero[0].r.district} has no assay yet carries safety ${s}`);
  return pass(`${zero.length} zero-assay districts carry no safety rate and read "no contaminant assayed"; e.g. ${zero[0].r.district}`);
});

test('C', 'C13 the schooling source is complete in the manifest and matches the bytes on disk', () => {
  const crypto = require('crypto');
  const mf = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/manifest.json'), 'utf8'));
  const need = ['publisher', 'retrieved', 'bytes', 'sha256', 'table_id', 'reference_period', 'grain', 'note'];
  const problems = [];
  for (const f of ['pgid.pdf', 'src/pgid.json']) {
    const e = mf.entries.find(x => x.file === f);
    if (!e) { problems.push(f + ' is not in the manifest'); continue; }
    for (const k of need) if (!e[k]) problems.push(f + ' carries no ' + k);
    if (e.reference_period !== '2025-26') problems.push(f + ' does not carry the 2025-26 reference period');
    if (f === 'src/pgid.json') {
      const h = crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, f))).digest('hex');
      if (h !== e.sha256) problems.push('the manifest hash for src/pgid.json does not match the file on disk');
      if (e.bytes !== fs.statSync(path.join(ROOT, f)).size) problems.push('the manifest byte count for src/pgid.json is wrong');
    }
  }
  const pg = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/pgid.json'), 'utf8'));
  if (pg.meta.rows_parsed !== 784) problems.push('the parsed row count is ' + pg.meta.rows_parsed + ', not 784');
  if (pg.meta.categories_max.overall !== 600) problems.push('the overall maximum is not recorded as 600');
  if (problems.length) return fail(problems.join('; '));
  return pass(`pgid.pdf and src/pgid.json carry all six provenance fields, the hash matches the file, ${pg.meta.rows_parsed} rows parsed, overall out of ${pg.meta.categories_max.overall}`);
});

test('C', 'C14 the page carries the Ministry caveat that districts report this data themselves', () => {
  const text = pageText + ' ' + trs.join(' ');
  const problems = [];
  if (!/upload/i.test(text)) problems.push('no text says the data is uploaded by districts');
  if (!/district education officer/i.test(text)) problems.push('the Ministry disclaimer is not quoted');
  if (!/Reported by districts/i.test(base)) problems.push('the PGI-D source row does not mark the figure as reported by districts');
  const rows = renderWith();
  const withEdu = rows.filter(x => x.r.edu && x.r.edu.score != null);
  if (!withEdu.length) return fail('no district carries a school score');
  const card = app.detail(withEdu[0].r);
  if (!/upload/i.test(card)) problems.push(`${withEdu[0].r.district}'s card does not repeat the caveat`);
  if (!/of 600/.test(card)) problems.push('the card does not give the score against its 600-point maximum');
  if (problems.length) return fail(problems.join('; '));
  return pass(`caveat on the source row, in the method note and on the district card; e.g. ${withEdu[0].r.district} at ${withEdu[0].r.edu.score} of 600`);
});

test('C', 'C15 every rolled-up child is listed and no report row is counted twice', () => {
  const pg = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/pgid.json'), 'utf8'));
  const problems = [];
  let rolled = 0;
  for (const [key, d] of Object.entries(pg.districts)) {
    if (d.n_rows !== d.rows.length) problems.push(`${key} says ${d.n_rows} rows but lists ${d.rows.length}`);
    const vals = d.rows.map(r => r.score);
    const mean = Math.round(vals.reduce((a, b) => a + b, 0) / vals.length * 100) / 100;
    if (Math.abs(mean - d.score) > 0.011) problems.push(`${key} score ${d.score} is not the mean of its rows (${mean})`);
    if (Math.min(...vals) !== d.min || Math.max(...vals) !== d.max) problems.push(`${key} spread does not match its rows`);
    for (const c of d.rolled_up) {
      rolled++;
      if (!d.rows.some(r => r.name === c)) problems.push(`${key} lists ${c} as rolled up but carries no row for it`);
    }
    if (d.rolled_up.length && d.n_rows !== d.rolled_up.length + (d.rows.some(r => !d.rolled_up.includes(r.name)) ? 1 : 0)) {
      problems.push(`${key} has ${d.n_rows} rows and ${d.rolled_up.length} rolled-up children`);
    }
  }
  const acc = pg.meta.rows_joined + pg.meta.held_out_count + pg.meta.excluded.length;
  if (acc !== pg.meta.rows_parsed) problems.push(`the accounting does not balance: ${pg.meta.rows_joined} joined + ${pg.meta.held_out_count} held out + ${pg.meta.excluded.length} excluded is ${acc}, not ${pg.meta.rows_parsed}`);
  if (!new RegExp(pg.meta.held_out_count + ' of those report rows').test(pageText)) problems.push(`the page does not state that ${pg.meta.held_out_count} report rows are held out`);
  if (problems.length) return fail(problems.slice(0, 6).join('; '));
  return pass(`${Object.keys(pg.districts).length} districts, ${rolled} rolled-up rows all listed with their own score, ${pg.meta.rows_joined} joined + ${pg.meta.held_out_count} held out + ${pg.meta.excluded.length} excluded = ${pg.meta.rows_parsed}`);
});

// ---------------------------------------------------------------- GATE D
console.log('\n=== GATE D: LGD join and split districts ===');
const fixturePath = path.join(ROOT, 'scratch/lgd_fixture.json');
const fx = fs.existsSync(fixturePath) ? JSON.parse(fs.readFileSync(fixturePath, 'utf8')) : null;
const codes = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/lgd_codes.json'), 'utf8'));

test('D', 'D1 every district resolves to a polygon through an explicit key', () => {
  if (!fx) return fail('scratch/lgd_fixture.json missing; run scratch/make_lgd_fixture.py');
  const lgdSet = new Set(fx.rows.filter(r => r.lgd).map(r => String(r.lgd)));
  const paths = app.MAP_PATHS.paths;
  const noKey = DATA.districts.filter(r => !r.mapkey && r.lgd == null && !r.parent_of);
  const notInRegister = DATA.districts.filter(r => r.lgd != null && !lgdSet.has(String(r.lgd)));
  const notDrawn = DATA.districts.filter(r => {
    if (r.parent_of) return false;
    const k = String(r.mapkey != null ? r.mapkey : r.lgd);
    return !paths[k];
  });
  if (noKey.length || notInRegister.length || notDrawn.length) {
    return fail(`${noKey.length} districts have no key (${noKey.slice(0, 5).map(r => r.district).join(', ')}), ${notInRegister.length} carry a code absent from the register, ${notDrawn.length} have no polygon (${notDrawn.slice(0, 5).map(r => r.district).join(', ')})`);
  }
  const parents = DATA.districts.filter(r => r.parent_of);
  return pass(`${DATA.districts.length} districts, every one keyed and drawn; ${parents.length} are undivided parents drawn as outlines (${parents.map(r => r.district + ' -> ' + r.mapkey).join(', ')})`);
});

test('D', 'D2 matched LGD codes stay inside the district\'s own state', () => {
  if (!fx) return fail('fixture missing');
  const byCode = new Map(fx.rows.filter(r => r.lgd).map(r => [String(r.lgd), r]));
  const words = s => String(s).toLowerCase().replace(/&/g, ' and ').split(/[^a-z]+/).filter(w => w && w !== 'and' && w !== 'the');
  const nameDiff = [];
  const stateJump = [];
  DATA.districts.forEach(r => {
    if (r.lgd == null) return;
    const f = byCode.get(String(r.lgd));
    if (!f) return;
    const a = words(f.state), b = words(r.state);
    if (!a.some(w => b.includes(w))) stateJump.push(`${r.district}: ${r.state} -> ${f.state}`);
    const norm = s => String(s).toLowerCase().replace(/[^a-z]/g, '');
    if (norm(f.name) !== norm(r.district)) nameDiff.push(`${r.district} -> ${f.name}`);
  });
  if (stateJump.length) return fail(`${stateJump.length} codes point at a district in another state, e.g. ${stateJump.slice(0, 5).join('; ')}`);
  return pass(`no code crosses a state line; ${nameDiff.length} districts carry a different spelling or a post-2011 rename in the register, e.g. ${nameDiff.slice(0, 6).join(', ')}`);
});

test('D', 'D3 post-2011 districts carrying Census 2011 figures', () => {
  if (!fx) return fail('fixture missing');
  const post2011 = new Set(fx.rows.filter(r => r.lgd && r.year_stat && !/^2011_c$/.test(r.year_stat) && !/^2011$/.test(r.year_stat)).map(r => String(r.lgd)));
  const affected = DATA.districts.filter(r => r.lgd != null && post2011.has(String(r.lgd)));
  const byState = {};
  affected.forEach(r => { byState[r.state] = (byState[r.state] || 0) + 1; });
  const carryCensus = affected.filter(r => r.shelter || r.livelihood).length;
  return pass(`${affected.length} districts have a boundary whose year_stat is later than 2011, and ${carryCensus} of them carry Census 2011 housing or work figures; by state: ${Object.entries(byState).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([s, n]) => `${s} ${n}`).join(', ')}`);
});

test('D', 'D4 split districts inherit by duplication, not by re-derivation', () => {
  const key = r => [r.shelter && JSON.stringify(r.shelter), r.livelihood && JSON.stringify(r.livelihood)].join('|');
  const groups = {};
  DATA.districts.forEach(r => {
    if (!r.shelter && !r.livelihood) return;
    const k = r.state + '::' + key(r);
    (groups[k] = groups[k] || []).push(r.district);
  });
  const dups = Object.entries(groups).filter(([, v]) => v.length > 1);
  const states = {};
  dups.forEach(([k, v]) => { const s = k.split('::')[0]; states[s] = (states[s] || 0) + v.length; });
  const focus = ['Telangana', 'Andhra Pradesh', 'Assam', 'Rajasthan'].map(s => `${s} ${states[s] || 0}`).join(', ');
  if (dups.length) return fail(`${dups.length} groups of districts share byte-identical Census 2011 housing and work figures, which is what a split looks like when both halves inherit the parent's row rather than being re-derived: ${focus}. e.g. ${dups.slice(0, 3).map(([, v]) => v.join(' = ')).join('; ')}`);
  return pass('no duplicated Census rows');
});

test('D', 'D5 no two boundary polygons share one map key', () => {
  if (!fx) return fail('fixture missing');
  const keys = Object.keys(app.MAP_PATHS.paths);
  const kinds = app.MAP_PATHS.kinds || {};
  const parentKeys = Object.keys(kinds).filter(k => kinds[k] === 'parent');
  const codes = fx.rows.map(r => String(r.lgd)).filter(c => c && c !== '0');
  const dupes = codes.filter((c, i) => codes.indexOf(c) !== i);
  if (dupes.length) return fail(`${dupes.length} boundary rows share a register code: ${dupes.join(', ')}`);
  if (keys.length !== fx.rows.length + parentKeys.length) {
    return fail(`${fx.rows.length} boundary rows plus ${parentKeys.length} parent outlines should give ${fx.rows.length + parentKeys.length} keys, found ${keys.length}`);
  }
  const zero = fx.rows.filter(r => !r.lgd || r.lgd === 0);
  const zeroKeys = zero.map(r => Object.keys(app.MAP_PATHS.paths).filter(k => k.indexOf('X-') === 0 && k.toLowerCase().indexOf(String(r.name).toLowerCase().split(' ')[0]) >= 0));
  if (zero.length && zeroKeys.some(k => k.length === 0)) return fail(`${zero.length} rows carry code 0 and one of them has no distinct key: ${zero.map(r => r.name).join(', ')}`);
  return pass(`${fx.rows.length} register polygons with distinct keys, plus ${parentKeys.length} parent outlines (${parentKeys.join(', ')}); the ${zero.length} code-0 rows (${zero.map(r => r.name).join(', ')}) each have their own key`);
});

test('M', 'M1 the map draws every polygon and names the uncovered ones', () => {
  const paths = app.MAP_PATHS.paths;
  const kinds = app.MAP_PATHS.kinds || {};
  const dataKeys = new Set(DATA.districts.filter(r => r.mapkey != null).map(r => String(r.mapkey)));
  const uncovered = Object.keys(paths).filter(k => !kinds[k] && !dataKeys.has(k));
  const html = app.__els['mapsvg'] ? app.__els['mapsvg'].innerHTML : '';
  if (!html) return fail('renderMap produced no markup');
  const drawn = (html.match(/<path /g) || []).length;
  if (drawn !== Object.keys(paths).length) return fail(`${Object.keys(paths).length} paths in MAP_PATHS but ${drawn} drawn`);
  if (!/No public survey coverage/.test(html)) return fail('no polygon is marked as having no public survey coverage');
  if (!/data-k="parent"/.test(html)) return fail('parent outlines are not drawn as parent outlines');
  return pass(`${drawn} polygons drawn, ${Object.keys(kinds).length} parent outlines, ${uncovered.length} marked as no public survey coverage`);
});

// ---------------------------------------------------------------- GATE R
console.log('\n=== GATE R: reproducibility and the data seal ===');
test('R', 'R1 a cold rerun reproduces the payload and the manifest byte for byte, and the page prints the seal', () => {
  const { execFileSync } = require('child_process');
  const crypto = require('crypto');
  const run = () => execFileSync('python3', ['reproduce.py'], { cwd: ROOT, stdio: 'pipe' });
  const mf = path.join(ROOT, 'data_manifest.json');
  const pl = path.join(ROOT, 'data/data_709.json');
  run();
  const m1 = fs.readFileSync(mf), p1 = fs.readFileSync(pl);
  run();
  const m2 = fs.readFileSync(mf), p2 = fs.readFileSync(pl);
  if (!m1.equals(m2)) return fail('a second cold run produced a different data_manifest.json');
  if (!p1.equals(p2)) return fail('a second cold run produced a different data/data_709.json');
  const dm = JSON.parse(m2.toString());
  if (!/^[0-9a-f]{64}$/.test(dm.seal || '')) return fail('the manifest carries no sha256 seal');
  const payloadSha = crypto.createHash('sha256').update(p2).digest('hex');
  if (payloadSha !== dm.payload.sha256) return fail('the payload hash in the manifest does not match data/data_709.json');
  const app = fs.readFileSync(path.join(ROOT, 'src/appData.ts'), 'utf8');
  const m = app.match(/APP_HTML_B64 =\s*'([^']+)'/);
  if (!m) return fail('src/appData.ts carries no page body');
  const html = Buffer.from(m[1], 'base64').toString('utf8');
  if (!html.includes(dm.seal)) return fail('the page does not print the data manifest seal');
  if (/\{\{[A-Z_]+\}\}/.test(html)) return fail('the built page still carries an unfilled placeholder');
  if (!/python3 reproduce\.py/.test(html)) return fail('the page does not state the reproduce command');
  return pass(`two cold runs byte-identical, ${dm.checks.districts} districts, seal ${dm.seal.slice(0, 16)} printed on the page`);
});

// ---------------------------------------------------------------- GATE R2
test('R', 'R2 no document states a count that disagrees with src/manifest.json', () => {
  const man = JSON.parse(fs.readFileSync(path.join(ROOT, 'src/manifest.json'), 'utf8')).entries;
  const n = man.length;
  const sealed = man.filter(e => !e.file.startsWith('FHTC') && e.file !== 'src/power.json').length;
  const districts = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/data_709.json'), 'utf8')).districts.length;
  const docs = ['README.md', 'RELEASE-NOTES.md', 'METHODOLOGY.md', 'data/README.md', 'scripts/README.md', 'PROVENANCE.md'];
  const words = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
    eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19, twenty: 20 };
  const num = '(\\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)';
  const bad = []; let checked = 0;
  for (const f of docs) {
    const text = fs.readFileSync(path.join(ROOT, f), 'utf8');
    const re = new RegExp('\\b' + num + '\\s+((?:[a-z-]+\\s+){0,2}?)(inputs|entries)\\b', 'gi');
    let m;
    while ((m = re.exec(text))) {
      const v = /^\d+$/.test(m[1]) ? +m[1] : words[m[1].toLowerCase()];
      const tail = text.slice(m.index + m[0].length, m.index + m[0].length + 10);
      const want = (/sealed/i.test(m[0]) || /^\s+verified/i.test(tail)) ? sealed : n;
      checked++;
      if (v !== want) bad.push(f + ': "' + m[0].trim() + '" should read ' + want);
    }
    const rp = text.match(/OK:\s*(\d+)\s+inputs verified,\s*(\d+)\s+districts,\s*(\d+)\s+with a score/);
    if (rp) {
      checked += 3;
      if (+rp[1] !== sealed) bad.push(f + ': "' + rp[1] + ' inputs verified" should read ' + sealed);
      if (+rp[2] !== districts) bad.push(f + ': "' + rp[2] + ' districts" should read ' + districts);
      if (+rp[3] !== districts) bad.push(f + ': "' + rp[3] + ' with a score" should read ' + districts);
    }
  }
  if (bad.length) return fail(bad.join(' | '));
  return pass(`manifest lists ${n} inputs, ${sealed} of them sealed; ${checked} stated counts across ${docs.length} documents, all agree`);
});

// ---------------------------------------------------------------- summary
const byGate = {};
results.forEach(r => { byGate[r.gate] = byGate[r.gate] || { pass: 0, fail: 0 }; byGate[r.gate][r.pass ? 'pass' : 'fail']++; });
console.log('\n=== SUMMARY ===');
Object.keys(byGate).sort().forEach(g => console.log(`Gate ${g}: ${byGate[g].pass} pass, ${byGate[g].fail} fail`));
const totalFail = results.filter(r => !r.pass).length;
console.log(`${results.length - totalFail} of ${results.length} checks pass, ${totalFail} fail`);
fs.writeFileSync(path.join(ROOT, 'scratch/gate_results.json'), JSON.stringify({ generated: new Date().toISOString(), results }, null, 1));
process.exit(totalFail ? 1 : 0);
