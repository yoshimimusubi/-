// node test.js — エンジンの動作確認
'use strict';
const assert = require('assert'), D = require('./data.js'), E = require('./engine.js');
const now = { y: 2026, m: 12, d: 26 };

// 暦
assert.equal(E.weekday({ y: 2024, m: 2, d: 29 }), '木');
assert.equal(E.weekday({ y: 1964, m: 10, d: 10 }), '土');
assert.equal(E.daysBetween({ y: 2000, m: 1, d: 1 }, { y: 2001, m: 1, d: 1 }), 366);
assert.equal(E.ageOn({ y: 2000, m: 2, d: 29 }, { y: 2026, m: 2, d: 28 }), 25);
for (const [d, p] of [[{ y: 2022, m: 11, d: 8 }, 180], [{ y: 2024, m: 4, d: 9 }, 0], [{ y: 2012, m: 5, d: 21 }, 0], [{ y: 2018, m: 1, d: 31 }, 180]]) {
  const x = E.sky(d).phase, diff = Math.min(Math.abs(x - p), 360 - Math.abs(x - p));
  assert(diff < 7, `月の形 ${JSON.stringify(d)} ${x}`);
}
assert.equal(E.term({ y: 2026, m: 12, d: 26 }), '冬至'); assert.equal(E.term({ y: 2026, m: 3, d: 25 }), '春分'); assert.equal(E.term({ y: 2026, m: 8, d: 10 }), '立秋');

// データの形
for (const s of D.PAST) { assert(s[1] <= s[2]); assert.equal(s[6].length, 3); for (const c of s[6]) assert(Object.keys(c[1]).every(k => D.TRAITS[k]) && c[2].length > 10, s[0]); }
for (const s of D.NEXT) { assert.equal(s[4].length, 3); for (const c of s[4]) assert(Object.keys(c[1]).every(k => D.TRAITS[k])); }
for (const k in D.LIKES) assert.equal(D.LIKES[k][5].length, 3);

// たくさんの人生を回す
const lk = [...Object.keys(D.LIKES), 'custom'], pick = (a, r) => a[Math.floor(r * a.length)];
const titles = {}, tops = {}, dens = [], sleepy = [], diffs = { gone: 0, born: 0, moved: 0, colors: 0, name: 0, n: 0 };
for (let t = 0; t < 4000; t++) {
  const y = 1926 + Math.floor(E.roll('y', t) * 101), mth = 1 + Math.floor(E.roll('m', t) * 12);
  const birth = { y, m: mth, d: 1 + Math.floor(E.roll('d', t) * E.lastDay(y, mth)) };
  if (E.utc(birth) > E.utc(now)) continue;
  const life = { birth, now, round: t % 3, past: [], likes: [], custom: '盆栽', future: [] };
  const plan = E.planPast(life);
  assert(plan.length >= 1 && plan.every((p, i) => !i || p.age >= plan[i - 1].age), '場面の並び');
  assert(plan.every(p => p.age <= E.ageOn(birth, now)));
  life.past = plan.map((p, i) => ({ ...p, c: Math.floor(E.roll('c', t, i) * 3) }));
  while (life.likes.length < 3) { const l = pick(lk, E.roll('l', t, life.likes.length, Math.random())); if (!life.likes.includes(l)) life.likes.push(l); }
  const nx = E.planNext(life); assert(nx.every(n => n.id && n.age <= n.to), JSON.stringify(nx));
  // 途中の結果は、あとの選択で書きかわらない
  life.future = nx.slice(0, 2).map((n, i) => ({ ...n, c: i }));
  const half = E.simulate(life), cut = nx[1].to;
  life.future = nx.map((n, i) => ({ ...n, c: i < 2 ? i : Math.floor(E.roll('f', t, i) * 3) }));
  const s = E.simulate(life);
  assert.deepEqual(half.years.slice(0, cut + 1), s.years.slice(0, cut + 1), '因果の向き');
  assert.deepEqual(s, E.simulate(life), '同じ人生は同じ結果');
  const ev = s.years.flatMap(v => v.events);
  for (const e of ev) assert(!/undefined|NaN|\{/.test(e.text + (e.more || '')), e.text);
  assert.equal(new Set(ev.map(e => e.key)).size, ev.length, '重複なし');
  tops[s.top] = (tops[s.top] || 0) + 1; titles[s.name] = 1; dens.push(ev.length / (s.END - s.A)); sleepy.push(s.asleep.length);
  const i = Math.floor(E.roll('alt', t) * plan.length), alt = E.simulate(E.altLife(life, i, (life.past[i].c + 1) % 3)), c = E.compare(s, alt);
  assert.deepEqual(s.years.slice(0, plan[i].age).map(v => v.dom), alt.years.slice(0, plan[i].age).map(v => v.dom), '変えた年より前は同じ');
  for (const k of ['gone', 'born', 'moved']) diffs[k] += c[k].length; diffs.colors += c.colors; diffs.name += s.name !== alt.name; diffs.n++;
}
const avg = a => (a.reduce((x, y) => x + y, 0) / a.length).toFixed(2);
console.log('OK', diffs.n, '人生 / 未来の名前', Object.keys(titles).length, '種');
console.log('くせの分布', tops, '1年あたりの出来事', avg(dens), 'まだ芽', avg(sleepy));
console.log('ひとつ変えたとき(平均): 消えた', (diffs.gone / diffs.n).toFixed(2), '生まれた', (diffs.born / diffs.n).toFixed(2), '時期がずれた', (diffs.moved / diffs.n).toFixed(2), '色が変わった年', (diffs.colors / diffs.n).toFixed(1), '名前が変わった割合', (diffs.name / diffs.n).toFixed(2));
