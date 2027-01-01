
/* ==== v1.1 Product UX & Decision Card Layer (zero data/seal mutations) ==== */
(function(){
  /* ---- T1-1: Independent Gaussian draws for power (fixes 84% sign cancellation) ---- */
  var _origDimScore = typeof dimScore === 'function' ? dimScore : null;
  if(_origDimScore){
    dimScore = function(r, k, j){
      if(k === 'power' && j){
        var pw = r && r.power;
        if(!pw || pw.rate === null || pw.rate === undefined || pw.nonfossil === null || pw.nonfossil === undefined) return null;
        var lw = (DATA.latent && DATA.latent.power && DATA.latent.power.weights) || { rate: 0.5, nonfossil: 0.5 };
        var jr = gauss() * 0.35;
        var jn = gauss() * 0.04;
        var sr = scale(pw.rate + jr, IND_SCALE.rate[0], IND_SCALE.rate[1], IND_SCALE.rate[2]);
        var sn = scale(pw.nonfossil + jn, IND_SCALE.nonfossil[0], IND_SCALE.nonfossil[1], IND_SCALE.nonfossil[2]);
        var wsum = (lw.rate || 0.5) + (lw.nonfossil || 0.5);
        return wsum ? ((lw.rate || 0.5) * sr + (lw.nonfossil || 0.5) * sn) / wsum : null;
      }
      return _origDimScore(r, k, j);
    };
    if(typeof window !== 'undefined') window.dimScore = dimScore;
  }

  var _MED_CACHE = { comp: null, dims: {} };
  function _computeMedians(){
    if(_MED_CACHE.comp !== null) return _MED_CACHE;
    var allComp = DATA.districts.filter(function(r){ return (r.cov || 0) >= 6; })
      .map(function(r){ return composite(r, W).score; })
      .filter(function(v){ return v !== null && !isNaN(v); }).sort(function(a,b){ return a-b; });
    _MED_CACHE.comp = allComp.length ? allComp[Math.floor(allComp.length/2)] : 50;
    DIMS.forEach(function(d){
      var vals = DATA.districts.map(function(r){ return dimScore(r, d.k, 0); })
        .filter(function(v){ return v !== null && !isNaN(v); }).sort(function(a,b){ return a-b; });
      _MED_CACHE.dims[d.k] = vals.length ? vals[Math.floor(vals.length/2)] : 50;
    });
    return _MED_CACHE;
  }
  function _resetMedians(){ _MED_CACHE.comp = null; _MED_CACHE.dims = {}; }

  function _rating(s){
    if(s === null || s === undefined || isNaN(s)) return { cls:'miss', txt:'No data' };
    if(s >= 65) return { cls:'strong', txt:'Strong' };
    if(s >= 45) return { cls:'mid', txt:'Moderate' };
    return { cls:'weak', txt:'Weak' };
  }

  function _esc(s){
    return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }

  function _rawShort(k, r){
    var c = chipValue(k, r);
    return (c && c !== 'n/a') ? c : 'not measured';
  }

  function _verdictBullets(r, cov, missing){
    var scored = DIMS.map(function(d){ return { k:d.k, label:d.label, s:dimScore(r, d.k, 0) }; })
      .filter(function(o){ return o.s !== null && !isNaN(o.s); })
      .sort(function(a,b){ return b.s - a.s; });
    var lines = [];
    if(scored.length >= 2){
      lines.push('<strong>Stands out for:</strong> ' + _esc(scored[0].label) + ' (' + scored[0].s.toFixed(0) + ') and ' + _esc(scored[1].label) + ' (' + scored[1].s.toFixed(0) + ').');
    } else if(scored.length === 1){
      lines.push('<strong>Stands out for:</strong> ' + _esc(scored[0].label) + ' (' + scored[0].s.toFixed(0) + ').');
    }
    if(scored.length >= 2){
      var low = scored[scored.length - 1];
      lines.push('<strong>Watch out for:</strong> ' + _esc(low.label) + ' (' + low.s.toFixed(0) + ' of 100).');
    }
    if(missing && missing.length){
      lines.push('<strong>No reading here:</strong> ' + missing.map(dimLabel).map(_esc).join(', ') + ' (excluded from average, not treated as clean).');
    }
    lines.push('<strong>Not in the numbers:</strong> rent, local salaries, crime, and commute. Housing &amp; work still reflect Census 2011.');
    return lines;
  }

  function _peerTableHtml(band, top){
    if(!band || band.length <= 1) return '';
    var hdr = '<th>District</th><th>Score</th><th>90% interval</th><th>Cov.</th>' +
      DIMS.map(function(d){ return '<th>' + _esc(d.label) + '</th>'; }).join('');
    var body = band.slice().sort(function(a,b){ return a.r.district.localeCompare(b.r.district); }).map(function(x){
      var isA = (x === top);
      var cells = DIMS.map(function(d){
        var s = dimScore(x.r, d.k, 0);
        var rt = _rating(s);
        return '<td><span class="sc-badge ' + rt.cls + '">' + (s===null?'&mdash;':s.toFixed(0)) + '</span></td>';
      }).join('');
      return '<tr class="' + (isA?'is-anchor':'') + '">' +
        '<td>' + _esc(x.r.district) + (isA?' <span class="dc-pill soft" style="font-size:9px;padding:1px 6px">band lead</span>':'') +
        '<br><span style="font-size:11px;color:var(--muted)">' + _esc(x.r.state) + '</span></td>' +
        '<td class="n">' + x.score.toFixed(1) + '</td>' +
        '<td class="n">' + x.lo.toFixed(1) + '&ndash;' + x.hi.toFixed(1) + '</td>' +
        '<td class="n">' + x.cov + '/8</td>' + cells + '</tr>';
    }).join('');
    return '<div class="dc-peers">' +
      '<h4 class="dc-h4">Compare all ' + band.length + ' districts in Band 1 side by side</h4>' +
      '<p class="dc-peers-note">These ' + band.length + ' districts are statistically tied overall, so they appear in alphabetical order rather than a forced ranking. Scan the columns below to see which tradeoffs suit you best.</p>' +
      '<div class="table-scroll"><table class="peer-tbl"><thead><tr>' + hdr + '</tr></thead><tbody>' + body + '</tbody></table></div>' +
      '</div>';
  }

  function _updateAirHint(){
    var fdim = document.getElementById('fdim');
    var fval = document.getElementById('fval');
    if(!fdim || !fval || !fval.closest) return;
    var el = document.getElementById('air-floor-hint');
    if(!el){
      el = document.createElement('p');
      el.id = 'air-floor-hint';
      el.className = 'air-hint';
      var row = fval.closest('.floorrow');
      if(row && row.parentNode) row.parentNode.insertBefore(el, row.nextSibling);
    }
    if(fdim.value === 'air'){
      var t = parseFloat(fval.value || '40');
      var pm = 120 - (t / 100) * 105;
      el.textContent = 'Floor ' + t + ' is approx. PM2.5 <= ' + pm.toFixed(0) + ' ug/m3 (drops 627 districts without air monitors).';
      el.hidden = false;
    } else if(fdim.value === 'water'){
      el.textContent = 'Removes districts whose water interval fails or lacks measurement.';
      el.hidden = false;
    } else {
      el.textContent = '';
      el.hidden = true;
    }
  }
  var _fdEl = document.getElementById('fdim');
  var _fvEl = document.getElementById('fval');
  if(_fdEl && _fdEl.addEventListener) _fdEl.addEventListener('change', _updateAirHint);
  if(_fvEl && _fvEl.addEventListener) _fvEl.addEventListener('input', _updateAirHint);

  /* ---- Override: Editorial 1080x1350 PNG Share Card ---- */
  drawCard = function(r, score, why, cov, years, level, lead, dims, npass, prob){
    var c = document.getElementById('card');
    if(!c || !c.getContext) return;
    var stalePng = document.getElementById('card-png');
    if(stalePng && stalePng.remove) stalePng.remove();
    var staleHint = document.getElementById('card-png-hint');
    if(staleHint && staleHint.remove) staleHint.remove();
    if(c.style) c.style.display = '';
    var ctx = c.getContext('2d');
    var Wc = 1080, Hc = 1350;
    c.width = Wc; c.height = Hc;
    var med = _computeMedians();

    ctx.fillStyle = '#f6f2e8';
    ctx.fillRect(0, 0, Wc, Hc);
    ctx.fillStyle = '#fffdf8';
    ctx.fillRect(48, 48, Wc - 96, Hc - 96);
    ctx.strokeStyle = '#d6cebd';
    ctx.lineWidth = 2;
    ctx.strokeRect(48, 48, Wc - 96, Hc - 96);
    ctx.fillStyle = '#181611';
    ctx.fillRect(48, 48, Wc - 96, 8);

    ctx.fillStyle = '#6d2f27';
    ctx.font = '700 20px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('WHERE TO LIVE IN INDIA  \u00b7  DISTRICT SNAPSHOT', 92, 114);

    var matchRow = (window.__rows || []).filter(function(x){ return x.r === r; })[0];
    var bandNo = matchRow && matchRow.band ? matchRow.band : 1;
    var nBands = window.__bands || 11;
    var nPeers = (level ? level.length + 1 : 1);
    var pillTxt = 'BAND ' + bandNo + ' OF ' + nBands + (nPeers > 1 ? ' \u00b7 ' + nPeers + ' TIED' : '');
    ctx.font = '700 18px ui-monospace, SFMono-Regular, Menlo, monospace';
    var pw = (ctx.measureText(pillTxt).width || 180) + 34;
    ctx.fillStyle = '#181611';
    ctx.fillRect(Wc - 92 - pw, 88, pw, 36);
    ctx.fillStyle = '#fffdf8';
    ctx.fillText(pillTxt, Wc - 92 - pw + 17, 113);

    ctx.fillStyle = '#181611';
    var dname = r.district || '';
    ctx.font = dname.length > 18 ? '600 56px Georgia, serif' : '600 72px Georgia, serif';
    ctx.fillText(dname, 92, 206);
    ctx.fillStyle = '#625b4d';
    ctx.font = '600 24px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText((r.state || '').toUpperCase() + '   \u00b7   ' + r.cov + ' OF 8 DIMENSIONS MEASURED', 92, 250);

    ctx.strokeStyle = '#e5decb'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(92, 286); ctx.lineTo(Wc - 92, 286); ctx.stroke();

    ctx.fillStyle = '#181611';
    ctx.font = '600 96px Georgia, serif';
    var scoreStr = score.toFixed(1);
    ctx.fillText(scoreStr, 92, 392);
    var scoreW = (ctx.measureText(scoreStr).width || 195);
    ctx.fillStyle = '#625b4d';
    ctx.font = '500 28px ui-monospace, Menlo, monospace';
    ctx.fillText('/ 100', Math.max(250, 92 + scoreW + 14), 390);

    var lo = lead && lead.lo != null ? lead.lo : score;
    var hi = lead && lead.hi != null ? lead.hi : score;
    ctx.fillStyle = '#2e2a22';
    ctx.font = '500 23px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('90% margin of error: ' + lo.toFixed(1) + ' to ' + hi.toFixed(1), 460, 344);
    ctx.fillStyle = '#625b4d';
    ctx.font = '400 21px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('India median: ' + med.comp.toFixed(1) + '  \u00b7  ' + Math.round((prob||0)*100) + '% top-tenth draws', 460, 380);

    var rx = 92, ry = 432, rw = Wc - 184;
    ctx.fillStyle = '#e6dfd1';
    ctx.fillRect(rx, ry, rw, 16);
    var ix0 = rx + Math.max(0, Math.min(100, lo))/100 * rw;
    var ix1 = rx + Math.max(0, Math.min(100, hi))/100 * rw;
    ctx.fillStyle = 'rgba(109,47,39,0.38)';
    ctx.fillRect(ix0, ry, Math.max(6, ix1 - ix0), 16);
    var mx = rx + Math.max(0, Math.min(100, med.comp))/100 * rw;
    ctx.fillStyle = '#625b4d';
    ctx.fillRect(mx - 2, ry - 8, 4, 32);
    var px = rx + Math.max(0, Math.min(100, score))/100 * rw;
    ctx.fillStyle = '#6d2f27';
    ctx.beginPath(); ctx.arc(px, ry + 8, 12, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#847c6d';
    ctx.font = '500 16px ui-monospace, Menlo, monospace';
    ctx.fillText('0', rx, ry + 40);
    ctx.fillText('INDIA MEDIAN', Math.max(rx+40, Math.min(rx+rw-140, mx - 58)), ry + 40);
    ctx.fillText('100', rx + rw - 36, ry + 40);

    ctx.fillStyle = '#625b4d';
    ctx.font = '700 18px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('DIMENSION SCORES (0-100, TICK = INDIA MEDIAN)', 92, 526);

    var y = 576;
    DIMS.forEach(function(d){
      var s = dimScore(r, d.k, 0);
      var dm = med.dims[d.k] || 50;
      var rt = _rating(s);
      var col = rt.cls === 'strong' ? '#265942' : (rt.cls === 'mid' ? '#9a6318' : (rt.cls === 'weak' ? '#a33428' : '#b8b0a0'));

      ctx.fillStyle = '#181611';
      ctx.font = '600 24px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
      ctx.fillText(d.label, 92, y);

      ctx.fillStyle = '#625b4d';
      ctx.font = '400 17px ui-monospace, Menlo, monospace';
      ctx.fillText(_rawShort(d.k, r).slice(0, 32), 92, y + 24);

      var bx = 430, bw = 420, bh = 18;
      ctx.fillStyle = '#ece6d8';
      ctx.fillRect(bx, y - 16, bw, bh);
      if(s !== null){
        ctx.fillStyle = col;
        ctx.fillRect(bx, y - 16, Math.max(4, Math.min(100, s)/100 * bw), bh);
      }
      var dmx = bx + dm/100 * bw;
      ctx.fillStyle = '#181611';
      ctx.fillRect(dmx - 1.5, y - 21, 3, bh + 10);

      ctx.fillStyle = col;
      ctx.font = '700 24px ui-monospace, Menlo, monospace';
      ctx.fillText(s === null ? 'n/a' : s.toFixed(0), bx + bw + 24, y);
      ctx.font = '600 16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
      ctx.fillText(rt.txt.toUpperCase(), bx + bw + 24, y + 22);

      y += 74;
    });

    ctx.fillStyle = '#f6f2e8';
    ctx.fillRect(92, 1172, Wc - 184, 72);
    ctx.fillStyle = '#6d2f27';
    ctx.fillRect(92, 1172, 6, 72);
    ctx.fillStyle = '#2e2a22';
    ctx.font = '600 18px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('Not measured: rent, wages, crime safety, commute.  Housing & work use Census 2011.', 116, 1203);
    ctx.fillStyle = '#625b4d';
    ctx.font = '400 17px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    ctx.fillText('Independent public-data synthesis. Check coverage before comparing districts.', 116, 1229);

    var sealEl = document.querySelector ? document.querySelector('footer code') : null;
    var sealShort = sealEl ? sealEl.textContent.trim().slice(0, 12) : '05b04ba82896';
    ctx.fillStyle = '#847c6d';
    ctx.font = '500 17px ui-monospace, Menlo, monospace';
    ctx.fillText('apahsaroj.github.io/where-to-live-in-india   \u00b7   v1.1.2   \u00b7   seal ' + sealShort, 92, 1282);
  };
  if(typeof window !== 'undefined') window.drawCard = drawCard;

  /* ---- Override: Redesigned Decision Card (Gate 34/35 selector safe) ---- */
  renderResult = function(rows, removedFloor, removedCov){
    var box = document.getElementById('result');
    if(!box) return;
    _resetMedians();
    var med = _computeMedians();
    if(!rows.length){
      box.innerHTML = '<div class="dc-card"><div class="dc-kicker-row"><span class="dc-pill warn">0 matches</span></div>' +
        '<h3 class="a-name" style="font-size:28px">No district passes these settings</h3>' +
        '<p class="lede" style="margin:8px 0 0">Loosen the minimum floor, switch off "Only all eight measured", or clear the state filter to bring districts back.' +
        (removedFloor ? ' (' + removedFloor + ' removed by the floor.)' : '') + '</p></div>';
      return;
    }
    var band = rows.filter(function(x){ return x.band === 1; });
    var top = band.filter(function(x){ return x.anchor; })[0] || band[0];
    var r = top.r;
    var bandSpan = {
      lo: Math.min.apply(null, band.map(function(x){ return x.lo; })),
      hi: Math.max.apply(null, band.map(function(x){ return x.hi; }))
    };
    var level = band.filter(function(x){ return x !== top; }).map(function(x){ return x.r.district; });
    var gap = top.score - med.comp;
    var gapTxt = (gap >= 0 ? '+' + gap.toFixed(1) + ' above' : gap.toFixed(1) + ' below') + ' India median (' + med.comp.toFixed(1) + ')';

    var barsHtml = DIMS.map(function(d){
      var s = dimScore(r, d.k, 0);
      var dm = med.dims[d.k] || 50;
      var rt = _rating(s);
      return '<div class="dbar">' +
        '<div class="dbar-label">' + _esc(d.label) + '</div>' +
        '<div class="dbar-mid">' +
          '<div class="dbar-track ' + (s===null?'miss':'') + '">' +
            (s!==null ? '<div class="dbar-fill ' + rt.cls + '" style="width:' + Math.max(2, Math.min(100, s)).toFixed(1) + '%"></div>' : '') +
            '<div class="dbar-medtick" style="left:' + dm.toFixed(1) + '%" title="India median ' + dm.toFixed(0) + '"></div>' +
          '</div>' +
          '<div class="dbar-raw">' + _esc(_rawShort(d.k, r)) + '</div>' +
        '</div>' +
        '<div class="dbar-val ' + rt.cls + '">' + (s===null?'n/a':s.toFixed(0)) +
          '<span class="dbar-tag ' + rt.cls + '">' + rt.txt + '</span></div>' +
      '</div>';
    }).join('');

    var bullets = _verdictBullets(r, top.cov, top.missing || []).map(function(b){ return '<li>' + b + '</li>'; }).join('');
    var stateBlock = STATE ? (stateRanking(rows) + stateStability(rows, top.r.district)) : '';
    var mapHtml = (typeof cardMap === 'function') ? cardMap(r) : '';
    var filterMeta = rows.length + ' districts' + (STATE ? ' in ' + STATE : ' banded') +
      (removedFloor ? ' \u00b7 ' + removedFloor + ' removed by floor' : '') +
      (window.__floor && window.__floor.unverified ? ' (' + window.__floor.unverified + ' unmeasured)' : '') +
      (removedCov ? ' \u00b7 ' + removedCov + ' below 8-of-8' : '');

    box.innerHTML = '<div class="dc-card">' +
      '<div class="dc-top">' +
        '<div>' +
          '<div class="dc-kicker-row">' +
            '<span class="dc-pill">Top Tier &middot; Band 1 of ' + (window.__bands||11) + '</span>' +
            '<span class="dc-pill soft">' + band.length + (band.length===1?' district':' districts tied') + '</span>' +
            '<span class="dc-pill soft">' + top.cov + ' of 8 measured</span>' +
            ((top.missing && top.missing.length) ? '<span class="dc-pill warn">Missing: ' + top.missing.map(dimLabel).map(_esc).join(', ') + '</span>' : '') +
          '</div>' +
          '<div class="a-name">' + _esc(r.district) + '</div>' +
          '<div class="a-state">' + _esc(r.state) + ' \u00b7 leads Band 1 with the strongest floor</div>' +
        '</div>' +
        '<div class="dc-scorebox">' +
          '<div class="a-score"><b>' + top.score.toFixed(1) + '</b><small class="outof">/ 100</small>' +
            '<span class="interval-line">Likely range (90% interval ' + top.lo.toFixed(1) + ' to ' + top.hi.toFixed(1) + ') \u00b7 top 10% in ' + Math.round((top.p||0)*100) + '% of draws</span>' +
          '</div>' +
        '</div>' +
      '</div>' +

      '<div class="dc-ruler">' +
        '<div class="dc-ruler-head"><span>How <strong>' + _esc(r.district) + '</strong> compares with the rest of India</span><span><strong>' + gapTxt + '</strong> \u00b7 Band 1 spans ' + bandSpan.lo.toFixed(1) + '&ndash;' + bandSpan.hi.toFixed(1) + '</span></div>' +
        '<div class="dc-track">' +
          '<div class="dc-track-iv" style="left:' + Math.max(0,top.lo).toFixed(1) + '%;width:' + Math.max(1,top.hi-top.lo).toFixed(1) + '%"></div>' +
          '<div class="dc-track-med" style="left:' + med.comp.toFixed(1) + '%"></div>' +
          '<div class="dc-track-dot" style="left:' + Math.max(0,Math.min(100,top.score)).toFixed(1) + '%"></div>' +
        '</div>' +
        '<div class="dc-ruler-labels"><span class="rl-l">0</span><span class="rl-m" style="left:' + med.comp.toFixed(1) + '%">median ' + med.comp.toFixed(0) + '</span><span class="rl-r">100</span></div>' +
      '</div>' +

      '<div class="dc-body">' +
        '<div><h4 class="dc-h4">Score breakdown (black tick = India median)</h4><div class="dim-bars">' + barsHtml + '</div></div>' +
        '<aside class="dc-aside">' +
          mapHtml +
          '<h4 class="dc-h4" style="margin:0">Quick read</h4>' +
          '<ul class="dc-verdict-list">' + bullets + '</ul>' +
          '<div class="dc-actions">' +
            '<button type="button" class="btn-primary" id="toggle-card-btn">Preview Share Card</button>' +
            '<button type="button" class="btn-secondary" id="save">Download PNG</button>' +
          '</div>' +
          '<p style="font-size:11px;color:var(--faint);margin:0">' + _esc(filterMeta) + '</p>' +
        '</aside>' +
      '</div>' +

      '<div class="dc-share-drawer" id="share-drawer" hidden>' +
        '<canvas id="card" width="1080" height="1350"></canvas>' +
        '<div class="dc-share-meta"><h4 class="dc-h4">Shareable snapshot</h4>' +
          '<p>1080&times;1350 PNG built directly in your browser from the live score and India medians. Right-click or use Download PNG to save.</p>' +
          '<p>Includes the Band badge, 90% interval, all 8 dimension bars, and the honest-scope disclaimer.</p>' +
        '</div>' +
      '</div>' +

      _peerTableHtml(band, top) +
      (stateBlock ? '<div class="dc-peers">' + stateBlock + '</div>' : '') +
    '</div>';

    var yearsList = yearsOf(r);
    var covTxt = (yearsList.length === DATA.counts.ndims) ? 'All 8 measured' : (yearsList.length + ' of 8 measured');
    var dimStrip = DIMS.map(function(d){ return { k:d.k, label:d.label, v:dimScore(r, d.k, 0) }; });
    drawCard(r, top.score, whyLine(r), covTxt, yearsList, level, {lo:top.lo, hi:top.hi}, dimStrip, rows.length, top.p);

    var tbtn = document.getElementById('toggle-card-btn');
    var drawer = document.getElementById('share-drawer');
    if(tbtn && drawer && tbtn.addEventListener){
      tbtn.addEventListener('click', function(){
        var isHidden = drawer.hasAttribute('hidden');
        if(isHidden){ drawer.removeAttribute('hidden'); tbtn.textContent = 'Hide Share Card'; }
        else { drawer.setAttribute('hidden',''); tbtn.textContent = 'Preview Share Card'; }
      });
    }
    var sbtn = document.getElementById('save');
    if(sbtn && sbtn.addEventListener){
      sbtn.addEventListener('click', function(){
        if(drawer) drawer.removeAttribute('hidden');
        var c = document.getElementById('card');
        if(!c || !c.toBlob) return;
        c.toBlob(function(blob){
          var a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = (r.district||'district').toLowerCase().replace(/[^a-z0-9]+/g,'-') + '-india-score.png';
          document.body.appendChild(a); a.click(); document.body.removeChild(a);
        });
      });
    }
  };
  if(typeof window !== 'undefined') window.renderResult = renderResult;

  /* ---- Override: Explorer Row with Mini Score Bars (Gate A1, B3, 37 safe) ---- */
  rowHtml = function(x, i){
    var r = x.r;
    var lo = (x.lo===undefined)?x.score:x.lo, hi = (x.hi===undefined)?x.score:x.hi;
    var left = Math.max(0,Math.min(100,lo)), right = Math.max(0,Math.min(100,hi));
    var chips = DIMS.map(function(d){
      var b = basis(d.k, r);
      var s = dimScore(r, d.k, 0);
      var rt = _rating(s);
      var miss = !b[0] || b[0]==='not obtained' || s===null;
      return '<div class="chip' + (miss?' miss':'') + '">' +
        '<div class="chip-top"><span class="k">' + _esc(d.label) + '</span>' +
          '<span class="chip-sc ' + rt.cls + '">' + (s===null?'n/a':s.toFixed(0)) + '</span></div>' +
        '<div class="chip-bar">' + (s!==null?'<span class="' + rt.cls + '" style="width:' + Math.max(2,Math.min(100,s)).toFixed(0) + '%"></span>':'') + '</div>' +
        '<span class="v">' + _esc(chipValue(d.k, r)) + (d.k==='edu' && r.school_footprint==='residual_current_boundary' ? '<i class="bd" title="School score covers the district as drawn today; districts created after this frame are not folded in">&#8225;</i>' : '') + '</span>' +
        '<span class="b">' + (miss?'no figure':_esc(b[0]+' \u00b7 '+b[1])) + '</span></div>';
    }).join('');
    var unvHtml = (x.missing && x.missing.length) ? ' \u00b7 <b class="unv">unmeasured: ' + x.missing.map(dimLabel).map(_esc).join(', ') + '</b>' : '';
    return '<div class="row" data-i="' + DATA.districts.indexOf(r) + '">' +
      '<span class="rk num">B' + x.band + (x.floor==='borderline'?'<i class="bd" title="Interval straddles floor">*</i>':'') + '</span>' +
      '<span class="place">' + _esc(r.district) + '<small>' + _esc(r.state) + '</small></span>' +
      '<span class="scorecell"><span class="score num">' + x.score.toFixed(1) + '</span>' +
        '<span class="p10">' + Math.round((x.p||0)*100) + '% <i>top tenth</i></span>' +
        '<span class="ci"><span class="bar"></span><span class="range" style="left:' + left + '%;width:' + Math.max(1,right-left) + '%"></span><span class="pt" style="left:' + Math.max(0,Math.min(100,x.score)) + '%"></span></span>' +
        '<span class="cov">' + x.cov + ' of ' + DATA.counts.ndims + ' measured' + (r.livelihood?'<span class="dag">&dagger;</span>':'') + unvHtml + '</span></span>' +
      '<span class="chips">' + chips + '</span></div>' +
      '<div class="detail" id="d-' + DATA.districts.indexOf(r) + '">' + detail(r) + '</div>';
  };
  if(typeof window !== 'undefined') window.rowHtml = rowHtml;

  /* ---- Override: Clear, Honest Map Legend ---- */
  var _prevRenderMap = typeof renderMap === 'function' ? renderMap : null;
  renderMap = function(){
    if(_prevRenderMap) _prevRenderMap();
    var lg = document.getElementById('maplegend');
    if(!lg || typeof MAP_PATHS === 'undefined') return;
    var paths = MAP_PATHS.paths;
    var scored = {};
    (window.__rows || []).forEach(function(x){
      var k = String(x.r.mapkey!=null?x.r.mapkey:(x.r.lgd!=null?x.r.lgd:''));
      if(k) scored[k] = x.score;
    });
    var _mk = function(r){ return String(r.mapkey!=null?r.mapkey:(r.lgd!=null?r.lgd:'')); };
    var nScored = Object.keys(scored).length;
    var nPale = DATA.districts.filter(function(r){ return _mk(r) && paths[_mk(r)] && scored[_mk(r)]===undefined; }).length;
    var nNoPoly = DATA.districts.filter(function(r){ return !_mk(r) || !paths[_mk(r)]; }).length;
    var _has = {}; DATA.districts.forEach(function(r){ var k=_mk(r); if(k) _has[k]=1; });
    var nOutside = Object.keys(paths).filter(function(c){ return !(MAP_PATHS.kinds && MAP_PATHS.kinds[c]) && !_has[c]; }).length;
    lg.innerHTML = '<div class="legend-box">' +
      '<div class="mkey">' + [0,0.2,0.4,0.6,0.8,1].map(function(t){ return '<span style="background:' + mapFill(25+65*t) + '"></span>'; }).join('') + '</div>' +
      '<div class="mkl"><span>25 (lower)</span><span>Composite score</span><span>90 (higher)</span></div>' +
      '<p class="lede"><strong>' + nScored + '</strong> districts shaded in bands under your current settings. <strong>' + nPale + '</strong> districts stay pale (held out because fewer than 6 of 8 dimensions are measured, or excluded by your filters).' +
      (nNoPoly ? ' <strong>' + nNoPoly + '</strong> lack a boundary polygon.' : '') +
      ' Another <strong>' + nOutside + '</strong> boundary areas have no public survey rows in this ' + DATA.districts.length + '-district set and stay unfilled. Total active frame: <strong>' + (nScored + nPale + nNoPoly) + '</strong> districts.</p></div>';
  };
  if(typeof window !== 'undefined') window.renderMap = renderMap;

  /* ---- District Search Box above Map ---- */
  function _installSearch(){
    if(document.getElementById('dist-search-go')) return;
    var mw = document.getElementById('mapwrap');
    if(!mw || !mw.parentNode) return;
    var wrap = document.createElement('div');
    wrap.className = 'search-bar';
    wrap.innerHTML = '<label for="dist-search">Find your district</label>' +
      '<input type="search" id="dist-search" list="dist-datalist" placeholder="Type a district (e.g. Pune, Ernakulam, Cuttack, Una)..." autocomplete="off">' +
      '<datalist id="dist-datalist"></datalist>' +
      '<button type="button" class="btn-secondary" id="dist-search-go">Inspect</button>' +
      '<span class="search-status" id="dist-search-status"></span>';
    mw.parentNode.insertBefore(wrap, mw);
    var dl = document.getElementById('dist-datalist');
    if(dl){
      dl.innerHTML = DATA.districts.slice().sort(function(a,b){ return a.district.localeCompare(b.district); })
        .map(function(r){ return '<option value="' + _esc(r.district + ' - ' + r.state) + '"></option>'; }).join('');
    }
    function jump(){
      var inp = document.getElementById('dist-search');
      var st = document.getElementById('dist-search-status');
      var val = inp ? (inp.value || '').trim().toLowerCase() : '';
      if(!val) return;
      var hit = DATA.districts.filter(function(r){ return (r.district + ' - ' + r.state).toLowerCase() === val; })[0]
             || DATA.districts.filter(function(r){ return r.district.toLowerCase() === val; })[0]
             || DATA.districts.filter(function(r){ return (r.district + ' ' + r.state).toLowerCase().indexOf(val) >= 0; })[0];
      if(!hit){ if(st) st.textContent = 'No match in the ' + DATA.districts.length + '-district frame.'; return; }
      var k = canonicalKey(hit);
      if(typeof markSelected === 'function') markSelected(k);
      if(typeof mapOpen === 'function') mapOpen(k);
      if(st) st.textContent = 'Showing ' + hit.district + ', ' + hit.state + ' below the map.';
      var mc = document.getElementById('mapcard');
      if(mc && mc.scrollIntoView) mc.scrollIntoView({ behavior:'smooth', block:'nearest' });
    }
    var btn = document.getElementById('dist-search-go');
    var inp = document.getElementById('dist-search');
    if(btn && btn.addEventListener) btn.addEventListener('click', jump);
    if(inp && inp.addEventListener) inp.addEventListener('change', jump);
  }

  /* ---- 6 Clean Jump Pills instead of 12 ---- */
  initNav = function(){
    var old = document.getElementById('idx');
    if(old && old.remove) old.remove();
    var items = [
      ['ask', 'Explore'],
      ['mapsec', 'Map & Search'],
      ['s2', 'Full List'],
      ['s4', 'Sanity Checks'],
      ['limits', "What's Missing"],
      ['declarations', 'Sources & Method']
    ];
    var nav = document.createElement('nav');
    nav.id = 'idx';
    if(nav.setAttribute) nav.setAttribute('aria-label', 'Sections');
    nav.innerHTML = items.map(function(it){ return '<a href="#' + it[0] + '" data-t="' + it[0] + '">' + it[1] + '</a>'; }).join('');
    var header = document.querySelector ? document.querySelector('header') : null;
    var wrap = (document.querySelector ? document.querySelector('.wrap') : null) || document.body;
    if(wrap && wrap.insertBefore){
      if(header && header.nextSibling) wrap.insertBefore(nav, header.nextSibling);
      else wrap.insertBefore(nav, wrap.firstChild);
    }
    if(nav.addEventListener){
      nav.addEventListener('click', function(e){
        var a = e.target && e.target.closest ? e.target.closest('a') : null; if(!a) return;
        var el = document.getElementById(a.getAttribute('data-t')); if(!el) return;
        var _d = el; while(_d){ if(_d.tagName==='DETAILS') _d.open = true; _d = _d.parentElement; }
        e.preventDefault();
        window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 62, behavior:'smooth' });
        nav.querySelectorAll('a').forEach(function(x){ x.classList.toggle('on', x === a); });
      });
    }
  };
  if(typeof window !== 'undefined') window.initNav = initNav;

  try { _installSearch(); } catch(_e){}
  try { _updateAirHint(); } catch(_e){}
  try { initNav(); } catch(_e){}
})();
