(async () => {
  const base = "https://power.pras.fun/data/05b324baf3/";
  const d = await (await fetch(base + "discoms.json")).json();
  const s = await (await fetch(base + "supply.json")).json();
  const dis = {};
  d.discoms.forEach(x => {
    dis[x.id] = {
      n: x.short || x.name,
      rate: (x.tariff && x.tariff.typicalRsPerUnit != null) ? x.tariff.typicalRsPerUnit : null,
      at: (x.tariff && x.tariff.atUnits) || null,
      fy: (x.tariff && x.tariff.fy) || null,
      st: x.states || []
    };
  });
  const states = {};
  Object.keys(s.states).forEach(k => {
    const v = s.states[k];
    const mix = {};
    (v.mix || []).forEach(m => { mix[m.fuel] = (mix[m.fuel] || 0) + m.share; });
    states[k] = { name: v.name, mix: mix, basis: v.mixBasis || null, gwh: (v.demand && v.demand.energyGWh) || null };
  });
  return JSON.stringify({ generated: s.generated, period: s.period, dis: dis, byDistrict: d.byDistrict, states: states });
})()
