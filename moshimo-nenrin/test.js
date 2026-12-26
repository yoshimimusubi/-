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

// ---- しらべもの係 ----
const L = require('./lab.js');
{
  for (const c in D.CATS) { const v = D.CATS[c]; assert.equal(v[6].length, 3, c); assert.equal(v[7].length, 2); assert(v[6].every(r => D.TRAITS[r[0]]) && v[3].every(k => D.TRAITS[k]), c); }
  const life = { birth: { y: 1988, m: 7, d: 14 }, now, round: 0, past: [], likes: [], custom: '', future: [], me: { place: '青森県弘前市', work: '看護師', with: '祖母、犬のタロ', kids: [{ age: 8, likes: 'マインクラフト、折り紙' }, { age: 5, likes: '' }] }, items: [{ id: 'a1', kind: 'like', t: 'ポケモン 赤・緑', cat: 'game', st: 's1' }, { id: 'a2', kind: 'like', t: '給食の揚げパン', cat: 'food', st: 's1' }] };
  life.items = L.buildItems(life);
  assert.deepEqual(life.items.map(i => i.kind), ['year', 'place', 'work', 'kidage', 'kidage', 'like', 'like', 'kid', 'kid'], '入力ぜんぶが調べものになる');
  life.items[5].res = { state: 'done' }; assert.equal(L.buildItems(life)[5].res.state, 'done', '調べた結果は作りなおしても残る');
  life.past = E.planPast(life).map(p => ({ ...p, c: 0 })); assert.equal(life.past.length, 5);
  // 検索つきの問い合わせに、個人の情報が入らない
  for (const it of life.items) {
    const p = L.researchPrompt(life, it, { max: 5 });
    assert(p.includes(it.t), it.t);
    for (const ng of ['7月14日', '1988年7月', '38歳', '8歳', '5歳', '祖母', 'タロ', ...life.past.map(x => E.pastScene(x.id)[6][x.c][0])]) assert(!p.includes(ng), `${it.id} に「${ng}」`);
    if (it.kind !== 'place') assert(!p.includes('弘前')); if (it.kind !== 'work') assert(!p.includes('看護師'));
    if (it.kind !== 'year') assert(!p.includes('1988'), it.id);
    assert(!/undefined|NaN/.test(p));
  }
  life.items[5].res = undefined;
  const wp = L.whyPrompt(life, E.lovedOf(life)); assert(wp.includes('ポケモン') && wp.includes('祖母') && wp.includes('マインクラフト') && !/undefined|NaN/.test(wp)); assert(!/undefined|NaN/.test(L.rootPrompt(life)));
  // 答えの読みとり
  const got = L.parse('調べます。{これは違う} \n```json\n{"found":true,"what":"<cite index="1-2">ゲーム</cite>","facts":[{"text":"1996年に発売 {初代}","year":1996,"url":"https://a.example/x"},{"text":"うそのリンク","year":"199","sure":false,"url":"https://evil.example/"},{"text":"危ない","url":"javascript:alert(1)"}],"appeal":["交換"]}\n```おわり', 'found');
  const r = L.cleanResearch(got, [{ url: 'https://a.example/x/', title: 'A' }, { url: 'javascript:1', title: 'B' }], true);
  assert.deepEqual([r.what, r.facts.map(f => f.u), r.facts[1].y, r.facts[1].sure, r.src.length, r.web], ['ゲーム', ['https://a.example/x', '', ''], null, false, 1, true]);
  assert.throws(() => L.parse('JSONではない', 'found'));
  const why = L.cleanWhy({ items: [{ id: 'a1', reasons: [{ trait: '変', text: 'x' }, { trait: 'hi', text: 'y' }, null], future: ['f1', 3] }, { id: 'zz', reasons: [] }] }, E.lovedOf(life));
  assert.deepEqual(Object.keys(why), ['a1']); assert.equal(why.a1.reasons.length, 2); assert(D.TRAITS[why.a1.reasons[0].trait]);
  // 理由えらびが未来に効く。好きなものを消した未来とも比べられる
  E.lovedOf(life).forEach(it => { it.why = L.spareWhy(it); it.pick = it.why.reasons[0]; }); life.items[5].why = { reasons: [], future: ['しらべてできた未来。', '遠い未来。'] };
  life.future = E.planNext(life).map(n => ({ ...n, c: 1 }));
  const s = E.simulate(life), ev = s.years.flatMap(y => y.events), it = ev.filter(e => e.type === 'item' || e.type === 'kid');
  assert(it.length >= 5 && ev.some(e => e.text === 'しらべてできた未来。') && ev.every(e => !/undefined|NaN|\{/.test(e.text)));
  assert(s.years.some(y => y.notes.some(n => /1人目のお子さんが20歳/.test(n))));
  const c = E.compare(s, E.simulate(E.dropItem(life, 'a1'))); assert(c.gone.some(e => e.key.startsWith('item:a1')));
  // いろいろな年齢で
  for (let t = 0; t < 600; t++) {
    const y = 1926 + t % 101, l = { birth: { y, m: 1, d: 1 }, now, round: 0, past: [], likes: [], custom: '', future: [], me: { kids: [] }, items: [] };
    const st = E.stagesOf(l); assert(st.every(x => x.lo <= x.hi));
    const cats = Object.keys(D.CATS); for (let i = 0; i < 1 + t % 40; i++) l.items.push({ id: 'a' + i, kind: 'like', t: 'もの' + i, cat: cats[(i * 5 + t) % cats.length], st: st[i % st.length].id, pick: { trait: E.TK[(i + t) % 6], text: '' } });
    l.items = L.buildItems(l); l.past = E.planPast(l).map(p => ({ ...p, c: 1 })); l.future = E.planNext(l).map(n => ({ ...n, c: 2 }));
    const q = E.simulate(l); assert(q.cat && q.parts[1] === D.CATS[q.cat][2]); for (const i of l.items) assert(!/undefined|NaN/.test(L.researchPrompt(l, i)));
  }
  console.log('OK しらべもの係');
}

// ---- 当時の流行と予想 ----
{
  const R = require('./era.js'), L = require('./lab.js'), names = new Set();
  for (const x of R.ITEMS) {
    assert(x.t && x.t.length <= 24 && !names.has(x.t), x.t); names.add(x.t); assert(D.CATS[x.c], x.t); assert(/^[a-z]*$/.test(x.tags) && x.tags, x.t); assert(!/[<>"「」、,，]/.test(x.t), x.t);
    for (const [a, b] of [...(x.w || [])]) assert(a >= 1900 && a <= now.y && b >= a, `${x.t} ${a}-${b}`); for (const [a, b] of x.ages) assert(a >= 0 && b >= a && b <= 99, x.t);
  }
  // どの生まれ年、どの時期でも選択肢が出て、流行した年と年齢が合っている
  for (let y = 1912; y <= now.y; y++) for (const s of E.stagesOf({ birth: { y, m: 1, d: 1 }, now })) {
    const o = R.options(y, s.lo, s.hi), g = R.guess(o, 6); assert(o.length >= 6 && g.length === 6, `${y} ${s.name} ${o.length}`); assert(new Set(g.map(x => x.c)).size >= (s.hi < 2 ? 2 : 4), `${y} ${s.name}`);
    for (const x of o) { const it = R.ITEMS.find(q => q.t === x.t), hit = Array.from({ length: s.hi - s.lo + 1 }, (_, i) => s.lo + i).some(a => it.ages.some(([p, q]) => Math.min(a, 95) >= p && Math.min(a, 95) <= q) && (!it.w || it.w.some(([p, q]) => y + a >= p && y + a <= q))); assert(hit, `${y} ${s.name} ${x.t}`); if (x.y) assert(x.y <= y + s.hi && !it.dim); }
  }
  const has = (b, lo, hi, t) => R.options(b, lo, hi).some(x => x.t === t);
  assert(has(1988, 7, 12, 'たまごっち') && has(1975, 7, 12, 'ファミコン') && has(1960, 7, 12, 'ウルトラマン') && has(1960, 11, 12, '仮面ライダー') && !has(1960, 7, 12, 'ファミコン') && !has(1988, 7, 12, 'だっこちゃん'));
  // えらんだものに近いものが上がる
  const at = (chosen, t) => R.options(1977, 7, 12, { chosen }).findIndex(x => x.t === t); assert(at([{ t: 'キン消し', cat: 'game' }, { t: 'チョロQ', cat: 'game' }], 'ビックリマンチョコ') <= at([], 'ビックリマンチョコ')); assert(R.options(1977, 7, 12, { chosen: [{ t: 'キン消し', cat: 'game' }] }).some(x => x.kin && x.kin.t === 'キン消し' && x.kin.same));
  for (let a = 0; a < 100; a++) assert(R.work(a).length >= 3);
  // 流行の検索に、月日・年齢の数字・家族・生まれた年を入れない
  const life = { birth: { y: 1987, m: 7, d: 14 }, now, round: 0, past: [], likes: [], custom: '', future: [], me: { place: '青森県弘前市', work: '看護師', with: '祖母、犬', kids: [{ age: 8, likes: 'スクイーズ、謎のもの' }] }, items: [{ id: 'a1', kind: 'like', t: 'ミニ四駆', cat: 'game', st: 's1' }] };
  for (const s of E.stagesOf(life)) { const p = L.guessPrompt(life, s.id, { max: 5 }); assert(p.includes('ミニ四駆') && p.includes('青森県') && !/undefined|NaN/.test(p)); for (const ng of ['1987', '7月14日', '39歳', '8歳', '祖母', '犬', '看護師', '弘前']) assert(!p.includes(ng), `${s.id} に ${ng}`); }
  const g = L.cleanGuess({ items: [{ name: 'ミニ四駆', cat: 'game' }, { name: 'たまごっち', cat: '変', year: 1996, why: 'w', url: 'https://a.example/' }, { name: 'x'.repeat(40), cat: 'food', year: 3000, url: 'javascript:1' }, null, { name: 'たまごっち' }] }, [{ url: 'https://a.example', title: '' }], life);
  assert.deepEqual(g.list.map(x => [x.c, x.y, x.u]), [['game', 1996, 'https://a.example/'], ['food', null, '']]); assert.throws(() => L.cleanGuess({ items: [] }, [], life));
  assert.deepEqual(L.buildItems(life).filter(i => i.kind === 'kid').map(i => i.cat), ['game', 'other']);
  console.log(`OK 流行と予想 ${R.ITEMS.length}件`);
}
