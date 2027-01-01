function render(){
  recomputeW();
  _bootCache = {};
  const all = DATA.districts.map(r=>{
    const c = composite(r,W);
    return {r, score:c.score, cov:c.cov};
  }).filter(x=>x.score!==null).sort((a,b)=>b.score-a.score);
  const keep = x=>{
    if(COV && x.cov < DIMS.length) return false;
    if(FLOOR_DIM){ const s = dimScore(x.r, FLOOR_DIM); if(s!==null && s < FLOOR_VAL) return false; }
    return true;
  };
  const pool = STATE ? all.filter(x=>stateOf(x.r)===STATE) : all;
  let removedFloor = 0, removedCov = 0;
  const rows = pool.filter(x=>{
    if(COV && x.cov < DIMS.length){ removedCov++; return false; }
    if(FLOOR_DIM){ const s = dimScore(x.r, FLOOR_DIM); if(s!==null && s < FLOOR_VAL){ removedFloor++; return false; } }
    return true;
  });
  const thin = rows.filter(x=>x.cov<6);
  const ranked = rows.filter(x=>x.cov>=6);
  rows.length = 0; ranked.forEach(x=>rows.push(x));
  const post = posteriorTop(rows);
  rows.forEach((x,i)=>{ x.p = post[i]; });
  rows.sort((a,b)=> (b.p-a.p) || (b.score-a.score));

  window.__rows = rows;
  _pool = rows; _painted = 0;
  const list = document.getElementById('rowlist');
  if(list) list.innerHTML = '';
  const old = document.getElementById('showmore');
  if(old) old.remove();

  renderResult(rows, removedFloor, removedCov);
  paintRows(FIRST_ROWS);
  const tail = document.getElementById('rows-tail');
  if(tail) tail.innerHTML =
    '<p class="lede" style="margin:10px 0 0;font-size:12.5px">† Work describes the shape of work, not its pay. No Indian district series measures wages or vacancies, so a high work score means the district has work outside farming that people take up, not that it pays well.</p>' +
    (thin.length ? '<p class="lede" style="margin:14px 0 0">Not banded nationally (partial coverage, fewer than 6 of '+DATA.counts.ndims+' dimensions measured, mostly post-2011 split districts missing Census 2011 housing and work): <b>' +
      thin.map(x=>x.r.district+', '+x.r.state+' ('+x.cov+'/8, '+x.score.toFixed(1)+')').join('; ') + '</b>.</p>' : '');

  window.__stateRows = STATE ? all.filter(keep) : rows;
  stateTable(window.__stateRows);
  renderSmallArea();
  scheduleUncertainty();
}
const FIRST_ROWS = 25, ROW_CHUNK = 100;
let _bootCache = {}, _pool = [], _painted = 0, _chunkTimer = null;
function bootOf(x){
  const k = x.r.district + '|' + x.r.state;
  let b = _bootCache[k];
  if(!b){ b = bootstrap(x.r); _bootCache[k] = b; }
  return b;
}
function rowHtml(x, i){
  const r = x.r;
  const boot = bootOf(x);
  const lo = boot.lo===null?x.score:boot.lo, hi = boot.hi===null?x.score:boot.hi;
  const left = Math.max(0,Math.min(100,lo)), right = Math.max(0,Math.min(100,hi));
  const chips = DIMS.map(d=>{
    const b = basis(d.k,r);
    const miss = !b[0] || b[0]==='not obtained';
    return '<div class="chip'+(miss?' miss':'')+'"><span class="k">'+d.label+'</span>'+
           '<span class="v">'+chipValue(d.k,r)+'</span>'+
           '<span class="b">'+(miss?'no figure':b[0]+' · '+b[1])+'</span></div>';
  }).join('');
  return '<div class="row" data-i="'+DATA.districts.indexOf(r)+'">'+
    '<span class="rk num">'+(i+1)+'</span>'+
    '<span class="place">'+r.district+'<small>'+r.state+'</small></span>'+
    '<span class="scorecell"><span class="score num">'+x.score.toFixed(1)+'</span>'+
      '<span class="p10">'+Math.round(x.p*100)+'% <i>top tenth</i></span>'+
      '<span class="ci"><span class="bar"></span><span class="range" style="left:'+left+'%;width:'+Math.max(1,right-left)+'%"></span><span class="pt" style="left:'+Math.max(0,Math.min(100,x.score))+'%"></span></span>'+
      '<span class="cov">'+x.cov+' of '+DATA.counts.ndims+' measured'+(x.r.livelihood?'<span class="dag">†</span>':'')+'</span></span>'+
    '<span class="chips">'+chips+'</span></div>'+
    '<div class="detail" id="d-'+DATA.districts.indexOf(r)+'">'+detail(r)+'</div>';
}
function paintMoreButton(){
  const box = document.getElementById('rows'); if(!box) return;
  let btn = document.getElementById('showmore');
  const left = _pool.length - _painted;
  if(left <= 0){ if(btn) btn.remove(); return; }
  if(!btn){
    btn = document.createElement('button');
    btn.id = 'showmore'; btn.className = 'btn';
    btn.style.cssText = 'margin:16px 0 0';
    btn.addEventListener('click', function(){
      if(_chunkTimer) return;
      btn.textContent = 'Showing the rest';
      const step = function(){
        paintRows(ROW_CHUNK);
        if(_painted < _pool.length){ _chunkTimer = setTimeout(step, 16); }
        else { _chunkTimer = null; }
      };
      step();
    });
    box.appendChild(btn);
  }
  btn.textContent = 'Show all ' + _pool.length + ' districts, ' + left + ' more';
}
function paintRows(n){
  const list = document.getElementById('rowlist'); if(!list) return;
  const slice = _pool.slice(_painted, _painted + n);
  if(!slice.length) return;
  list.insertAdjacentHTML('beforeend', slice.map(function(x,k){ return rowHtml(x, _painted + k); }).join(''));
  _painted += slice.length;
  paintMoreButton();
}
let _uncTimer = null, _uncDone = false;
function scheduleUncertainty(){
  if(_uncTimer) clearTimeout(_uncTimer);
  _uncTimer = setTimeout(function(){
    _uncTimer = null; _uncDone = true;
    updateUncertainty(window.__rows||[]);
  }, _uncDone ? 0 : 900);
}
document.getElementById('rows').addEventListener('click', function(e){
  const row = e.target && e.target.closest ? e.target.closest('.row') : null;
  if(!row) return;
  const d = document.getElementById('d-'+row.dataset.i); if(!d) return;
  const open = d.classList.contains('open');
  document.querySelectorAll('.detail').forEach(x=>x.classList.remove('open'));
  if(!open) d.classList.add('open');
});
