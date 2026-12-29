// もしも年輪 — 年輪の描画（canvas）
// 選択は「節」になり、そこから外側の輪をすべて少しずつゆがませる
'use strict';
const STEPS = 96;
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const mix = (a, b, t) => { const p = hex(a), q = hex(b); return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * t))})`; };

function discGeo(sim) {
  const cum = [0], knots = [];
  for (const y of sim.years) {
    cum.push(cum[cum.length - 1] + y.width);
    for (const p of y.picks) { const it = p.kind === 'item'; knots.push({ age: y.age, ang: (knots.length * 2.399 + .6) % (Math.PI * 2), amp: (it ? .02 : .05) + (it ? .012 : .03) * roll('knot', p.id, p.label), sig: .3, trait: p.trait }); }
  }
  const at = a => { const i = Math.max(0, Math.min(cum.length - 1, a)), f = Math.floor(i); return f >= cum.length - 1 ? cum[cum.length - 1] : cum[f] + (cum[f + 1] - cum[f]) * (i - f); };
  const base = Array.from({ length: STEPS }, (_, j) => { const t = j / STEPS * Math.PI * 2; return .013 * Math.sin(2 * t + 1) + .009 * Math.sin(3 * t + 2.3) + .005 * Math.sin(5 * t + .7); });
  const bump = knots.map(k => Array.from({ length: STEPS }, (_, j) => { let d = Math.abs(j / STEPS * Math.PI * 2 - k.ang); d = Math.min(d, Math.PI * 2 - d); return k.amp * Math.exp(-((d / k.sig) ** 2)); }));
  return { at, knots, wob: (age, j) => { let v = 1 + base[j]; knots.forEach((k, i) => { if (age >= k.age) v += bump[i][j] / (1 + (age - k.age) * .05); }); return v; } };
}

function drawDisc(cv, sim, o) {
  const g = cv.getContext('2d'), S = cv.width, c = S / 2, geo = o.geo || (o.geo = discGeo(sim)), R = S * .435;
  const px = S / (o.css || S), scale = R / geo.at(o.view + 1), upto = Math.max(0, Math.min(sim.years.length - 1, o.upto));
  g.clearRect(0, 0, S, S);
  const ring = (age, outer, grow = 1, dx = 0) => {
    const r = geo.at(outer) * scale * grow; g.beginPath();
    for (let j = 0; j < STEPS; j++) { const t = j / STEPS * Math.PI * 2, q = r * geo.wob(age, j); g[j ? 'lineTo' : 'moveTo'](c + dx + Math.cos(t) * q, c + dx + Math.sin(t) * q); }
    g.closePath();
  };
  if (o.view > upto + 1) { g.setLineDash([3 * px, 7 * px]); g.lineWidth = 1.6 * px; g.strokeStyle = o.guide || 'rgba(255,255,255,.75)'; g.beginPath(); g.arc(c, c, R, 0, 7); g.stroke(); g.setLineDash([]); }
  const top = Math.floor(upto), bark = 1 + 7 * px / Math.max(20 * px, geo.at(upto + 1) * scale);
  if (!o.flat) { ring(top, upto + 1, bark, 6 * px); g.fillStyle = 'rgba(43,22,48,.22)'; g.fill(); }
  ring(top, upto + 1, bark); g.fillStyle = '#6b4326'; g.fill();
  ring(top, upto + 1, 1 + (bark - 1) * .45); g.fillStyle = '#a4663a'; g.fill();
  for (let a = top; a >= 0; a--) {
    const y = sim.years[a], col = TRAITS[y.dom].c, pick = y.picks.find(p => p.kind !== 'item') || y.picks[0], soft = pick && pick.kind === 'item';
    ring(a, a === top ? upto + 1 : a + 1);
    g.fillStyle = o.hi === a ? '#ffd35c' : pick ? (soft ? mix('#fff3df', TRAITS[pick.trait].c, .62) : TRAITS[pick.trait].c) : y.cloud ? '#d8c6bd' : mix(a % 2 ? '#fff3df' : '#ffe6c9', col, y.future ? .17 : .26);
    g.fill();
    const thick = (geo.at(a + 1) - geo.at(a)) * scale / px; // 輪が細いほど、線も控えめに
    g.globalAlpha = o.hi === a || y.events.length ? 1 : Math.min(1, .16 + thick * .09);
    g.lineWidth = (y.events.length ? Math.min(2.2, .8 + thick * .3) : .9) * px; g.strokeStyle = o.hi === a ? '#2b1630' : y.cloud ? '#9b8379' : col; g.stroke(); g.globalAlpha = 1;
    if (a === sim.A && top > sim.A) { g.lineWidth = 2.4 * px; g.strokeStyle = '#2b1630'; g.stroke(); }
  }
  for (const k of geo.knots) if (k.age <= top) {
    const j = Math.round(k.ang / (Math.PI * 2) * STEPS) % STEPS, w = (geo.at(k.age + 1) - geo.at(k.age)) * scale, r = (geo.at(k.age) + (geo.at(k.age + 1) - geo.at(k.age)) * .5) * scale * geo.wob(k.age, j);
    const s = Math.max(4 * px, Math.min(11 * px, w * .55)), x = c + Math.cos(k.ang) * r, y = c + Math.sin(k.ang) * r;
    g.beginPath(); g.ellipse(x, y, s * 1.35, s, k.ang + Math.PI / 2, 0, 7); g.fillStyle = '#fff3df'; g.fill();
    g.beginPath(); g.ellipse(x, y, s * .85, s * .6, k.ang + Math.PI / 2, 0, 7); g.fillStyle = TRAITS[k.trait].c; g.fill();
  }
  return { r: a => geo.at(a + 1) * scale / px };
}
