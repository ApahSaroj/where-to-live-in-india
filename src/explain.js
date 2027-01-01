function renderWorked(){
  const el = document.getElementById('worked'); if(!el) return;
  const w = {}; DIMS.forEach(d=>{ w[d.k] = d.w; });
  const LAB = {health:'Health',shelter:'Housing',edu:'Schools',air:'Air',climate:'Climate',livelihood:'Work',power:'Power'};
  const KB = {stunt:'stunting',underw:'underweight',anaemia:'anaemia in women',inst:'institutional births',
    latrine:'latrine within premises',tap:'tap water',water_in:'water within premises',elec:'electricity for lighting',
    wpr:'work participation',nonagri:'non-farm share',rate:'energy charge',nonfossil:'non-fossil share'};
  const ranked = DATA.districts.map(function(r){ const c=composite(r,w); return {r:r, s:c.score, cov:c.cov}; })
    .filter(function(x){ return x.s!==null && x.cov===DIMS.length; }).sort(function(a,b){ return b.s-a.s; });
  if(!ranked.length){ el.innerHTML=''; return; }
  const r = ranked[0].r;
  function raw(key,v){
    if(key==='rate') return 'Rs '+v.toFixed(2)+' a unit';
    if(key==='nonfossil') return Math.round(v*100)+' per cent';
    return v;
  }
  function row(k){
    const g = r[k];
    let detail = '';
    if(k==='health' || k==='shelter' || k==='livelihood' || k==='power'){
      if(!g) return '';
      const lw = DATA.latent[k].weights;
      detail = Object.keys(lw).map(function(key){
        const sc = IND_SCALE[key];
        return KB[key]+' '+raw(key,g[key])+' &rarr; '+scale(g[key],sc[0],sc[1],sc[2]).toFixed(0);
      }).join(' &middot; ');
    } else if(k==='edu'){
      if(!g) return '';
      detail = 'school system score '+g.score+' of 600 on the Ministry of Education index &rarr; '+scale(g.score,DATA.pgid.lo,DATA.pgid.hi).toFixed(0);
    } else if(k==='water'){
      if(!g) return '';
      detail = 'stage of extraction '+g.stage+' per cent &rarr; '+scale(g.stage,0,150,true).toFixed(0)+' (scale reversed: less drawn is better)';
    } else if(k==='air'){
      if(!g) return '';
      detail = 'PM2.5 '+g.pm25+' &micro;g/m&sup3; &rarr; '+scale(g.pm25,15,120,true).toFixed(0)+' (scale reversed: less is better)';
    } else if(k==='climate'){
      if(!g) return '';
      const hot = Math.max(0,g.hot-33)*6, cold = Math.max(0,12-g.cold)*6;
      detail = 'hottest month '+g.hot+'&deg;C and coldest '+g.cold+'&deg;C &rarr; 100 &minus; '+hot.toFixed(0)+' &minus; '+cold.toFixed(0);
    }
    const s = dimScore(r,k,0);
    if(s===null) return '';
    return '<tr><td>'+LAB[k]+'</td><td>'+detail+'</td><td class="n">'+s.toFixed(1)+'</td><td class="n">'+w[k].toFixed(2)+'</td><td class="n">'+(w[k]*s).toFixed(2)+'</td></tr>';
  }
  let rows = '', parts = [], weights = [], sum = 0, wsum = 0;
  DIMS.forEach(function(d){
    const s = dimScore(r,d.k,0);
    if(s===null) return;
    sum += w[d.k]*s; wsum += w[d.k];
    parts.push(w[d.k].toFixed(2)+' &times; '+s.toFixed(1));
    weights.push(w[d.k].toFixed(2));
  });
  DIMS.forEach(function(d){ rows += row(d.k); });
  const total = wsum ? sum/wsum : 0;
  const iv = bootstrap(r, 200, w);
  el.innerHTML =
    '<h4 style="font-size:13px;margin:26px 0 8px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)">One district, worked end to end</h4>'+
    '<p class="lede" style="margin-bottom:12px">'+r.district+' ('+r.state+') is the district this page answers with under the published weights, and it carries all seven dimensions, so nothing is left out of the arithmetic below. Every figure here comes from the same tables the ranking uses.</p>'+
    '<table><thead><tr><th style="width:70px">Dimension</th><th>Raw figure &rarr; 0-100</th><th style="width:46px">Score</th><th style="width:46px">Wt</th><th style="width:58px">Wt &times; score</th></tr></thead><tbody>'+rows+'</tbody></table>'+
    '<p class="formula">score = ('+parts.join(' + ')+') &divide; ('+weights.join(' + ')+') = '+sum.toFixed(1)+' &divide; '+wsum.toFixed(2)+' = <b>'+total.toFixed(1)+'</b></p>'+
    '<p>Running the same calculation 200 times, nudging each dimension by its error width, puts this district between <b>'+iv.lo.toFixed(1)+'</b> and <b>'+iv.hi.toFixed(1)+'</b> on 90 per cent of draws. That range is what the page prints under the score, and it is why two districts whose ranges overlap are described as level rather than ordered.</p>'+
    '<div class="note"><b>What this arithmetic does not do.</b> It does not price rent, wages, safety or a family network, it does not adjust for how old each source is, and it treats every district as if the survey measured it equally well. Those limits are set out in sections 05 to 07.</div>';
}
