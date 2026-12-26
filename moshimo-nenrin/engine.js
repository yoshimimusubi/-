// もしも年輪 — 計算エンジン（画面には触らない純粋な関数だけ）
//
// 考えかた
// ・6つの「くせ」が、選択のたびに少しずつ増える。
// ・選択はそれぞれ「芽」になり、いまの自分のくせと合っているほど早く育って、未来で咲く。
// ・「風」（運）は生まれた日と、同じ日で何回目に遊ぶかだけで決まる。だから過去の選択をひとつ変えて計算しなおすと、
//   同じ風のなかで、その選択だけがどう未来を変えたかを比べられる。
'use strict';
const DATA = typeof module !== 'undefined' ? require('./data.js')
  : { TRAITS, METERS, PAST, NEXT, LIKES, CUSTOM_LIKE, CLOUDS, CLOUD_BY, LAST, WORLD, AHEAD, REASON, STAGES, KID_AGES, CATS, KID_FUTURE };
const TK = Object.keys(DATA.TRAITS);
const DAY = 86400000;

// 選択肢ぜんたいで出やすい「くせ」と出にくい「くせ」の差をならす倍率
const EVEN = (() => {
  const t = Object.fromEntries(TK.map(k => [k, 0]));
  for (const s of DATA.PAST) for (const c of s[6]) for (const k in c[1]) t[k] += c[1][k] / DATA.PAST.length;
  for (const s of DATA.NEXT) for (const c of s[4]) for (const k in c[1]) t[k] += c[1][k] * .7 / DATA.NEXT.length;
  for (const id in DATA.LIKES) for (const k of DATA.LIKES[id][3]) t[k] += .9 / Object.keys(DATA.LIKES).length;
  const mean = TK.reduce((s, k) => s + t[k], 0) / TK.length;
  return Object.fromEntries(TK.map(k => [k, (mean / t[k]) ** 1.1]));
})();

// ---- 決まった種から決まった数が出る乱数 0..1 ----
function roll(...key) {
  let h = 2166136261;
  for (const ch of key.join('|')) h = Math.imul(h ^ ch.codePointAt(0), 16777619);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

// ---- 暦 ----
const utc = d => Date.UTC(d.y, d.m - 1, d.d);
const fromUtc = t => { const x = new Date(t); return { y: x.getUTCFullYear(), m: x.getUTCMonth() + 1, d: x.getUTCDate() }; };
const weekday = d => '日月火水木金土'[new Date(utc(d)).getUTCDay()];
const daysBetween = (a, b) => Math.round((utc(b) - utc(a)) / DAY);
const addDays = (d, n) => fromUtc(utc(d) + n * DAY);
const lastDay = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();
const ageOn = (b, n) => n.y - b.y - (n.m < b.m || (n.m === b.m && n.d < b.d) ? 1 : 0);

// 太陽と月の黄経（Meeus の略算式。日本時間の正午で計算）
function sky(d) {
  const r = Math.PI / 180, sin = x => Math.sin(x * r), mod = x => ((x % 360) + 360) % 360;
  const T = (utc(d) / DAY + 2440587.5 + 3 / 24 - 2451545) / 36525;
  const M = 357.52911 + 35999.05029 * T;
  const sun = 280.46646 + 36000.76983 * T + (1.914602 - 0.004817 * T) * sin(M) + 0.019993 * sin(2 * M) - 0.00569;
  const D = 297.8501921 + 445267.1114034 * T, A = 134.9633964 + 477198.8675055 * T, F = 93.272095 + 483202.0175233 * T;
  const moon = 218.3164477 + 481267.88123421 * T + 6.288774 * sin(A) + 1.274027 * sin(2 * D - A) + 0.658314 * sin(2 * D)
    + 0.213618 * sin(2 * A) - 0.185116 * sin(M) - 0.114332 * sin(2 * F) + 0.058793 * sin(2 * D - 2 * A)
    + 0.057066 * sin(2 * D - M - A) + 0.053322 * sin(2 * D + A) + 0.045758 * sin(2 * D - M);
  return { sun: mod(sun), phase: mod(moon - sun) };
}
const TERMS = '春分 清明 穀雨 立夏 小満 芒種 夏至 小暑 大暑 立秋 処暑 白露 秋分 寒露 霜降 立冬 小雪 大雪 冬至 小寒 大寒 立春 雨水 啓蟄'.split(' ');
const term = d => TERMS[Math.floor(sky(d).sun / 15) % 24];
function moonName(p) {
  if (p < 9 || p > 351) return '新月のころ';
  if (p < 62) return '夕方の細い月';
  if (p < 82) return '半月になる少し前の月';
  if (p < 98) return '上弦の半月';
  if (p < 169) return 'ふくらんでいく月';
  if (p < 191) return '満月のころ';
  if (p < 262) return '欠けていく月';
  if (p < 278) return '下弦の半月';
  return '明けがたの細い月';
}
// 節目の日（日数）
function milestones(b) {
  const out = [];
  for (let n = 10000; n <= 40000; n += 10000) out.push({ label: `生まれて${n / 10000}万日目`, date: addDays(b, n), n });
  return out;
}

// ---- 場面えらび ----
const seedOf = life => `${life.birth.y}-${life.birth.m}-${life.birth.d}#${life.round || 0}`;
function planPast(life) {
  const A = ageOn(life.birth, life.now), seed = seedOf(life);
  const ok = DATA.PAST.filter(s => s[1] <= A), n = Math.min(life.items ? 5 : 8, ok.length), out = [];
  let last = -1;
  for (let i = 0; i < n; i++) {
    // 年齢の並びをだいたい n 等分して、ひと区切りからひとつずつ
    const a = Math.floor(i * ok.length / n), b = Math.floor((i + 1) * ok.length / n) - 1;
    const s = ok[a + Math.floor(roll(seed, 'pick', i) * (b - a + 1))];
    const lo = Math.max(s[1], last + 1), hi = Math.max(lo, Math.min(s[2], A));
    const age = Math.min(A, lo + Math.floor(roll(seed, 'age', s[0]) * (hi - lo + 1)));
    last = age; out.push({ id: s[0], age });
  }
  return out;
}
function span(life) {
  const A = ageOn(life.birth, life.now), END = Math.max(100, A + 12), H = END - A;
  const cuts = H >= 60 ? [.09, .2, .36, .55, .77, 1] : H >= 32 ? [.12, .27, .48, .72, 1] : [.2, .42, .7, 1];
  return { A, END, H, stops: cuts.map(c => A + Math.max(1, Math.round(H * c))) };
}
function planNext(life) {
  const { A, stops } = span(life), seed = seedOf(life);
  const order = DATA.NEXT.map(s => s[0]).sort((a, b) => roll(seed, 'next', a) - roll(seed, 'next', b));
  return stops.map((to, i) => ({ id: order[i], age: (i ? stops[i - 1] : A) + (i ? 1 : 0), to }));
}
const pastScene = id => DATA.PAST.find(s => s[0] === id);
const nextScene = id => DATA.NEXT.find(s => s[0] === id);
const likeOf = (id, life) => id === 'custom' ? [life.custom, ...DATA.CUSTOM_LIKE.slice(1)] : DATA.LIKES[id];

// ---- 好きだったものノート ----
// life.items = [{ id, kind, t, cat, st, res, why, pick }]
//   kind: like=本人の好きなもの kid=お子さんの好きなもの / place work year kidage=くらしの土台(未来の計算には使わない)
const stagesOf = life => { const A = ageOn(life.birth, life.now); return [...DATA.STAGES.filter(s => s[1] <= A).map(([id, lo, hi, name]) => ({ id, lo, hi: Math.min(hi, A), name })), { id: 'now', lo: A, hi: A, name: 'いま' }]; };
const stageOf = (life, it) => stagesOf(life).find(s => s.id === it.st) || stagesOf(life).pop();
const itemAge = (life, it) => { const s = stageOf(life, it); return s.lo + Math.floor(roll(seedOf(life), 'item', it.id) * (s.hi - s.lo + 1)); };
const itemTrait = it => (it.pick && it.pick.trait) || DATA.CATS[it.cat][3][0];
const lovedOf = life => (life.items || []).filter(it => it.kind === 'like' || it.kind === 'kid');
const futureOf = it => { const f = (it.why && it.why.future) || [], d = it.kind === 'kid' ? DATA.KID_FUTURE : DATA.CATS[it.cat][7]; return [0, 1].map(i => f[i] || d[i].replaceAll('{w}', it.t)); };

// ---- シミュレーション本体 ----
function simulate(life) {
  const seed = seedOf(life), { A, END, H } = span(life);
  const w = Object.fromEntries(TK.map(k => [k, .8])), buds = [], years = [];
  const likes = life.likes.map(id => ({ id, L: likeOf(id, life), g: 0, stage: 0 }));
  const m = { link: 34, craft: 26, calm: 48 };
  const loved = lovedOf(life).map(it => ({ it, id: it.id, kind: 'item', age: itemAge(life, it) }));
  const picks = [...life.past.map(p => ({ ...p, kind: 'past' })), ...loved, ...life.future.map(p => ({ ...p, kind: 'next' }))];
  // 向かい風の年
  const clouds = new Map(), nc = Math.max(1, Math.round(H / 19));
  for (let i = 0; i < nc; i++) {
    const at = A + 2 + Math.floor((i + .15 + .7 * roll(seed, 'cloud', i)) * (H - 4) / nc);
    clouds.set(at, (Math.floor(roll(seed, 'cloud0') * 6) + i) % DATA.CLOUDS.length);
  }
  const gap = H > 45 && loved.length < 9 ? 2 : 1;
  let lastEvent = A - 1;
  for (let age = 0; age <= END; age++) {
    const Y = { age, year: life.birth.y + age, future: age > A, events: [], notes: [], picks: [] };
    for (const p of picks) if (p.age === age) {
      if (p.kind === 'item') {
        const it = p.it, t = itemTrait(it), cw = { [t]: it.pick ? 1.6 : .8 }, text = futureOf(it), when = it.kind === 'kid' ? 'お子さんの好きなもの' : stageOf(life, it).name;
        for (const k in cw) w[k] += cw[k];
        for (let i = 0; i < (loved.length > 12 ? 1 : 2); i++) buds.push({ key: `item:${it.id}:${i}`, id: it.id, kind: it.kind === 'kid' ? 'kid' : 'item', age, label: it.t, when, w: { [t]: 2 }, text: text[i], min: 0, r: 0, u: i ? .5 + .38 * roll(seed, 'bud', it.id, 1) : .03 + .5 * roll(seed, 'bud', it.id, 0) });
        Y.picks.push({ kind: 'item', id: it.id, label: it.t, trait: t, why: it.pick && it.pick.text });
        continue;
      }
      const s = p.kind === 'past' ? pastScene(p.id) : nextScene(p.id);
      const c = (p.kind === 'past' ? s[6] : s[4])[p.c];
      for (const k in c[1]) w[k] += c[1][k];
      buds.push({ key: `${p.id}:${p.c}`, id: p.id, kind: p.kind, age, label: c[0], when: p.kind === 'past' ? s[4] : s[2], w: c[1], text: c[2], min: c[3] || 0, r: 0, u: .06 + .78 * roll(seed, 'bud', p.id, p.c) });
      Y.picks.push({ kind: p.kind, id: p.id, label: c[0], trait: Object.keys(c[1]).sort((a, b) => c[1][b] - c[1][a])[0], wind: !!p.wind });
    }
    if (age === A) for (const l of likes) for (const k of l.L[3]) w[k] += .8;
    const sum = TK.reduce((s, k) => s + w[k] * EVEN[k], 0), sh = Object.fromEntries(TK.map(k => [k, w[k] * EVEN[k] / sum]));
    // その年にいちばん出たくせ: 同じ風でも、くせの割合がちがえば出る色が変わる
    let x = roll(seed, 'dom', age), dom = TK[5];
    for (const k of TK) { x -= sh[k] ** 1.6 / TK.reduce((s, j) => s + sh[j] ** 1.6, 0); if (x <= 0) { dom = k; break; } }

    if (age > A) {
      for (const b of buds) if (!b.done && b.age < age) {
        const n = Object.values(b.w).reduce((s, v) => s + v, 0);
        const fit = Object.entries(b.w).reduce((s, [k, v]) => s + sh[k] * v / n, 0);
        b.r += (.62 + 2.1 * fit) / (Math.max(4, END - Math.max(A, b.age)) * b.u);
      }
      for (const l of likes) {
        const fit = l.L[3].reduce((s, k) => s + sh[k], 0) / l.L[3].length;
        l.g += (.55 + 2.4 * fit) * (.85 + .3 * roll(seed, 'like', l.id, age)) / H;
      }
      if (clouds.has(age)) {
        const i = clouds.get(age);
        Y.cloud = true;
        Y.events.push({ key: `cloud:${age}`, type: 'cloud', text: DATA.CLOUDS[i], more: DATA.CLOUD_BY[dom], trait: dom });
        m[['link', 'craft', 'calm'][i % 3]] -= 15; lastEvent = age;
      } else if (age === END) {
        const t = TK.slice().sort((a, b) => sh[b] - sh[a])[0];
        Y.events.push({ key: 'last', type: 'last', text: DATA.LAST[t], trait: t });
      } else if (age - lastEvent >= gap) {
        const ready = buds.filter(b => !b.done && b.r >= 1 && age >= b.min).map(b => ({ b, over: b.r - 1 }));
        for (const l of likes) {
          const at = [.01 + .05 * likes.indexOf(l), .36, .72][l.stage] + [.02, .09, .09][l.stage] * roll(seed, 'stage', l.id, l.stage);
          if (l.stage < 3 && l.g >= at && !(l.stage === 2 && age < Math.max(20, l.L[6] || 0))) ready.push({ l, over: l.g - at + .02 });
        }
        ready.sort((a, b) => b.over - a.over);
        const e = ready[0];
        if (e && e.b) {
          const b = e.b; b.done = true; lastEvent = age;
          const t = Object.keys(b.w).sort((p, q) => b.w[q] - b.w[p])[0];
          Y.events.push({ key: b.key, type: b.kind, text: b.text.replaceAll('{n}', age - b.age), from: { age: b.age, when: b.when, label: b.label, id: b.id }, trait: t });
          m.link += 7 * (b.w.hi || 0) + 2 * (b.w.yu || 0); m.craft += 6 * (b.w.te || 0) + 5 * (b.w.ko || 0) + 3 * (b.w.yu || 0); m.calm += 7 * (b.w.sh || 0) + 3 * (b.w.yo || 0);
        } else if (e) {
          const l = e.l; lastEvent = age;
          Y.events.push({ key: `like:${l.id}:${l.stage}`, type: 'like', text: l.L[5][l.stage].replaceAll('{w}', life.custom || ''), like: l.L[0], stage: l.stage, trait: l.L[3][0] });
          l.stage++; m.craft += 12; m.calm += 5;
        }
      }
      if (DATA.AHEAD[Y.year]) Y.notes.push(DATA.AHEAD[Y.year]);
      ((life.me && life.me.kids) || []).forEach((k, i, all) => {
        const a = k.age + age - A, who = all.length > 1 ? `${i + 1}人目のお子さん` : 'お子さん';
        if (a === 20) Y.notes.push(`${who}が20歳になるころ`);
        if (a === A) Y.notes.push(`${who}が、いまのあなたと同じ${A}歳になるころ`);
      });
    }
    for (const ms of milestones(life.birth)) if (ageOn(life.birth, ms.date) === age && age > A) Y.notes.push(`${ms.date.y}年${ms.date.m}月${ms.date.d}日（${weekday(ms.date)}）、${ms.label}`);

    // 目盛りは、くせが決める居場所へ少しずつ戻りながら揺れる
    const aim = { link: 14 + 150 * sh.hi + 45 * sh.yu, craft: 12 + 105 * sh.te + 105 * sh.ko, calm: 16 + 150 * sh.sh + 55 * sh.yo };
    for (const k in m) m[k] = Math.max(4, Math.min(98, m[k] + (aim[k] - m[k]) * .16 + (roll(seed, k, age) - .5) * 7));
    Y.meters = { ...m }; Y.dom = dom; Y.share = sh;
    Y.width = (Y.cloud ? .5 : .78 + .5 * roll(seed, 'width', age)) + (Y.picks.length ? .7 : 0) + (Y.events.length && !Y.cloud ? .4 : 0);
    years.push(Y);
  }
  const share = years[END].share, top = TK.slice().sort((a, b) => share[b] - share[a])[0];
  const main = likes.slice().sort((a, b) => b.g - a.g || 0)[0];
  const cats = {};
  for (const { it } of loved) cats[it.cat] = (cats[it.cat] || 0) + (it.kind === 'kid' ? .4 : 1) * (.7 + 2 * share[itemTrait(it)]) + .01 * roll(seed, 'cat', it.cat);
  const cat = Object.keys(cats).sort((a, b) => cats[b] - cats[a])[0];
  const place = cat ? DATA.CATS[cat][2] : !main ? '年輪' : main.id === 'custom' ? `${life.custom}の部屋` : main.L[2];
  return {
    A, END, years, share, top, cat, main: main && main.id,
    name: DATA.TRAITS[top].title + place, parts: [DATA.TRAITS[top].title, place],
    desc: [DATA.TRAITS[top].desc, cat ? DATA.CATS[cat][4] : main ? main.L[4].replaceAll('{w}', life.custom || '') : ''],
    asleep: [...buds.filter(b => !b.done).map(b => ({ key: b.key, age: b.age, when: b.when, label: b.label })),
      ...likes.filter(l => l.stage < 3).map(l => ({ key: 'like:' + l.id, like: l.L[0], stage: l.stage }))],
  };
}

// 過去の選択 i を c に変えた人生
const altLife = (life, i, c) => ({ ...life, past: life.past.map((p, j) => j === i ? { ...p, c, wind: false } : p) });
// 「その好きなもの」に出会わなかった人生
const dropItem = (life, id) => ({ ...life, root: undefined, items: life.items.filter(it => it.id !== id) });
// ふたつの未来のちがい
function compare(a, b) {
  const list = s => new Map(s.years.flatMap(y => y.events.filter(e => e.type !== 'cloud' && e.type !== 'last').map(e => [e.key, { ...e, age: y.age, year: y.year }])));
  const x = list(a), y = list(b), out = { gone: [], born: [], moved: [], same: 0 };
  for (const [k, e] of x) { const f = y.get(k); if (!f) out.gone.push(e); else if (f.age !== e.age) out.moved.push({ ...f, was: e.age }); else out.same++; }
  for (const [k, e] of y) if (!x.has(k)) out.born.push(e);
  out.colors = a.years.filter((v, i) => v.future && v.dom !== b.years[i].dom).length;
  return out;
}

if (typeof module !== 'undefined') module.exports = { TK, roll, utc, weekday, daysBetween, addDays, lastDay, ageOn, sky, term, moonName, milestones, planPast, planNext, span, stagesOf, stageOf, itemAge, itemTrait, lovedOf, futureOf, simulate, altLife, dropItem, compare, pastScene, nextScene, likeOf };
