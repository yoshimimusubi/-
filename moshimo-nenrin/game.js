// もしも年輪 — 画面・操作・音
'use strict';
{
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const panel = $('#panel'), stage = $('#stage'), cv = $('#cv'), still = matchMedia('(prefers-reduced-motion: reduce)');
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* 保存できない環境でも遊べる */ } },
};
const today = () => { const n = new Date(); return { y: n.getFullYear(), m: n.getMonth() + 1, d: n.getDate() }; };
const jd = d => `${d.y}年${d.m}月${d.d}日（${weekday(d)}）`;
const nameHtml = s => s.parts.map(p => `<span>${esc(p)}</span>`).join('');
// 選択肢の引用。ラベル自体がかぎかっこなら重ねない
const quote = t => /^「[^」]*」$/.test(t) ? t : `「${t.replaceAll('「', '『').replaceAll('」', '』')}」`;
const num = n => n.toLocaleString('ja-JP');

// 見本の人生（タイトル画面の年輪）
const DEMO = (() => {
  const l = { birth: { y: 1990, m: 4, d: 4 }, now: { y: 2026, m: 12, d: 26 }, round: 0, past: [], likes: ['star', 'cook', 'talk'], custom: '', future: [] };
  l.past = planPast(l).map((p, i) => ({ ...p, c: i % 3 })); l.future = planNext(l).map((p, i) => ({ ...p, c: (i + 1) % 3 })); return l;
})();

let S = { step: 'title', life: null }, busy = false, alt = null, dl = null;

function okLife(l) {
  try {
    return !!(l && l.birth.y > 1900 && l.now.y && l.past.every(p => pastScene(p.id)[6][p.c]) && l.future.every(p => nextScene(p.id)[4][p.c])
      && l.likes.every(k => k === 'custom' ? l.custom : LIKES[k]) && (!l.items || l.items.every(i => i.id && i.t && CATS[i.cat])));
  } catch { return false; }
}
function save() { store.set('nenrin.now', S.step === 'title' ? null : S); }
function go(step) { stop(); S.step = step; alt = null; save(); render(); }
// 途中で閉じた調べものは「まだ」にもどす。前の版で保存した人生も、そのまま続けられるようにする
function revive(s) {
  const l = s.life; if (l && l.items) for (const it of l.items) { if (it.res && it.res.state === 'busy') it.res = undefined; if (it.why && it.why.state === 'busy') it.why = undefined; }
  if (s.step === 'likes') { l.items = l.items || []; l.likes = []; s.step = 'me'; }
  return s;
}

// ---------- 音 ----------
let audio = null, sound = store.get('nenrin.sound', true);
const PITCH = { yo: 587.33, hi: 493.88, te: 440, sh: 392, yu: 659.25, ko: 329.63 };
function pluck(f, vol = .16, len = .9, delay = 0) {
  if (!sound) return;
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    if (audio.state === 'suspended') audio.resume();
    const t = audio.currentTime + delay;
    for (const [k, v, type] of [[1, 1, 'triangle'], [2.01, .28, 'sine'], [4.03, .1, 'sine']]) {
      const o = audio.createOscillator(), g = audio.createGain();
      o.type = type; o.frequency.value = f * k; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol * v, t + .008); g.gain.exponentialRampToValueAtTime(.0001, t + len / k ** .5);
      o.connect(g).connect(audio.destination); o.start(t); o.stop(t + len);
    }
  } catch { /* 音が出せなくても続ける */ }
}
function soundLabel() { const b = $('#sound'); b.textContent = sound ? '音 あり' : '音 なし'; b.setAttribute('aria-pressed', sound); }
$('#sound').onclick = () => { sound = !sound; store.set('nenrin.sound', sound); soundLabel(); pluck(PITCH.sh); };
soundLabel();

// ---------- 舞台 ----------
const view = { sim: simulate(DEMO), view: 100, upto: 100, hi: -1 }, geos = new WeakMap();
let size = 300, anim = 0, radius = null, where = { age: 0, coat: '#f07fab' };
const geo = sim => { if (!geos.has(sim)) geos.set(sim, discGeo(sim)); return geos.get(sim); };
const paint = () => { radius = drawDisc(cv, view.sim, { ...view, css: size, geo: geo(view.sim), guide: 'rgba(255,255,255,.8)' }).r; };
function discTo(o, ms = 900) {
  cancelAnimationFrame(anim);
  const from = { view: view.view, upto: view.upto }, to = { view: o.view ?? view.view, upto: o.upto ?? view.upto };
  if (o.sim) view.sim = o.sim; view.hi = o.hi ?? -1;
  if (still.matches || document.hidden || !ms) { Object.assign(view, to); return paint(); }
  const t0 = performance.now(), f = t => {
    const p = Math.min(1, (t - t0) / ms), e = 1 - (1 - p) ** 3;
    view.view = from.view + (to.view - from.view) * e; view.upto = from.upto + (to.upto - from.upto) * e; paint();
    if (p < 1) anim = requestAnimationFrame(f);
  };
  anim = requestAnimationFrame(f);
}
const ridge = x => .56 + .2 * Math.sin(x * 5.4 + .5) + .05 * Math.sin(x * 12);
const SCENERY = [
  [.1, 74, '<path d="M8 40L48 12l40 28v44H8z" fill="#fff3df"/><path d="M48 12l40 28v44H48z" fill="#ead0c0"/><path d="M0 44L48 8l48 36-6 8-42-32L6 52z" fill="#b0170f"/><path d="M20 58h16v26H20z" fill="#6b4326"/><path d="M58 52h18v16H58z" fill="#ffd35c"/><path d="M72 14h9v16h-9z" fill="#6b4326"/>'],
  [.3, 40, '<path d="M48 84V-30M26-18h44M32-4h32" stroke="#4a3350" stroke-width="6"/>'],
  [.5, 84, '<path d="M48 84V44" stroke="#6b4326" stroke-width="10"/><circle cx="30" cy="34" r="22" fill="#2f8a4e"/><circle cx="58" cy="20" r="26" fill="#3da574"/><circle cx="68" cy="40" r="20" fill="#2f8a4e"/>'],
  [.7, 40, '<path d="M48 84V-30M26-18h44M32-4h32" stroke="#4a3350" stroke-width="6"/>'],
  [.91, 70, '<path d="M20 48h56v36H20z" fill="#e6dfe9"/><path d="M48 48h28v36H48z" fill="#c9bed0"/><path d="M16 50a32 32 0 0 1 64 0z" fill="#fff"/><path d="M48 18a32 32 0 0 1 32 32H48z" fill="#ddd2e2"/><path d="M44 22l22-20 8 9-22 20z" fill="#b0170f"/><path d="M36 62h16v22H36z" fill="#6b4326"/>'],
];
function layout() {
  const w = stage.clientWidth, h = stage.clientHeight, wide = innerWidth >= 900, fh = h * (wide ? .2 : .24); layout.h = h;
  size = Math.round(wide ? Math.min(w * .88, h * .74) : Math.min(w * .84, h * .88));
  stage.style.setProperty('--d', size + 'px');
  const dpr = Math.min(2, devicePixelRatio || 1); cv.width = cv.height = Math.round(size * dpr);
  let d = 'M0 200'; for (let i = 0; i <= 40; i++) d += `L${i * 25} ${(200 * (1 - ridge(i / 40))).toFixed(1)}`;
  $('#ridge').setAttribute('d', d + 'L1000 200z');
  $('#scenery').innerHTML = SCENERY.map(([x, s, p]) => `<svg viewBox="0 0 96 84" width="${s * (wide ? 1.5 : 1)}" style="left:${x * 100}%;bottom:${fh * ridge(x) - 5}px;overflow:visible">${p}</svg>`).join('');
  if (!$('#stars').childElementCount) $('#stars').innerHTML = Array.from({ length: 46 }, (_, i) => { const r = 2 + 2.4 * roll('s', i); return `<i style="left:${roll('x', i) * 100}%;top:${roll('y', i) * 62}%;width:${r}px;height:${r}px"></i>`; }).join('');
  place(); paint();
}
function place(age = where.age, coat = where.coat) {
  const el = $('#walker'), fh = stage.clientHeight * (innerWidth >= 900 ? .2 : .24), x = .06 + .88 * Math.min(1, age / 100);
  if (age !== where.age && !still.matches) { el.classList.add('walk'); clearTimeout(place.t); place.t = setTimeout(() => el.classList.remove('walk'), 1300); }
  where = { age, coat };
  el.innerHTML = walker(age, coat); el.style.left = x * 100 + '%'; el.style.bottom = fh * ridge(x) - 6 + 'px';
}
function hud(age, year) {
  $('#age').textContent = age == null ? '' : typeof age === 'string' ? age : `${age}歳`; $('#year').textContent = year ? `${year}年` : '';
  const l = S.life, kids = l && l.me && l.me.kids && typeof age === 'number' ? l.me.kids.map(k => k.age + age - ageOn(l.birth, l.now)).filter(a => a >= 0) : [];
  $('#kidage').textContent = kids.length && S.step !== 'title' ? `お子さん ${kids.join('、')}歳` : '';
}
const coatOf = (sim, age) => TRAITS[Object.keys(sim.years[age].share).sort((a, b) => sim.years[age].share[b] - sim.years[age].share[a])[0]].c;
addEventListener('resize', () => { clearTimeout(layout.t); layout.t = setTimeout(() => { layout(); if (S.step === 'end') waves(); }, 120); });

// ---------- 画面 ----------
function show(sky, html) {
  document.body.dataset.sky = sky; document.body.dataset.step = S.step; busy = false; if (layout.h && layout.h !== stage.clientHeight) layout();
  panel.className = ''; panel.innerHTML = html; void panel.offsetWidth; panel.className = 'in';
  scrollTo(0, 0);
}
const focusHead = () => { const h = panel.querySelector('h1,h2'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } };
let first = true;
function render() {
  cv.style.transform = ''; $('#arm').style.opacity = 0; cv.style.cursor = '';
  ({ title, birth, me, notes, past, why, future, run, end })[S.step](); pill();
  if (!first) focusHead(); first = false;
}

function title() {
  const now = today(), saved = store.get('nenrin.now', null), shelf = store.get('nenrin.shelf', []).filter(okLife);
  show('dawn', `<h1>もしも年輪</h1>
<p>生まれた年から、当時流行っていたものを予想して並べます。好きだったものを、えらべるだけえらんでください。ひとつずつ本当にしらべて、「なぜ好きだったのか」を提案します。その答えと小さな選択で年輪が育ち、100歳までの未来が見えてきます。</p>
<form id="f"><fieldset class="date"><legend>生まれた日</legend>
<select id="by" aria-label="年"><option value="">年</option>${Array.from({ length: now.y - 1909 }, (_, i) => `<option>${now.y - i}</option>`).join('')}</select>
<select id="bm" aria-label="月"><option value="">月</option>${Array.from({ length: 12 }, (_, i) => `<option>${i + 1}</option>`).join('')}</select>
<select id="bd" aria-label="日"></select></fieldset>
<p class="err" id="err" role="alert"></p>
<p class="row" style="margin-top:18px"><button class="go">年輪を育てる</button>${saved && saved.step !== 'title' && okLife(saved.life) ? '<button class="line" type="button" id="resume">つづきから</button>' : ''}</p></form>
<p class="small">占いや予測ではなく、あそびです。書いたことは、このブラウザに残ります。しらべものをするときだけ、必要な分を Claude に送ります。</p>
${shelf.length ? `<section class="sec"><h3>これまでの年輪</h3><ul class="shelf">${shelf.map((_, i) => `<li><button type="button" data-i="${i}"><canvas width="280" height="280"></canvas><span></span></button></li>`).join('')}</ul><button class="line" type="button" id="wipe">棚を空にする</button></section>` : ''}`);
  view.hi = -1; discTo({ sim: simulate(DEMO), view: 100, upto: 100 }, 0); place(6, TRAITS.yo.c); hud();
  const Y = $('#by'), M = $('#bm'), D = $('#bd');
  const days = () => { const n = lastDay(+Y.value || 2000, +M.value || 1), v = D.value; D.innerHTML = '<option value="">日</option>' + Array.from({ length: n }, (_, i) => `<option>${i + 1}</option>`).join(''); D.value = v && v <= n ? v : ''; };
  days(); Y.onchange = M.onchange = days;
  $('#f').onsubmit = e => {
    e.preventDefault();
    const miss = [Y, M, D].find(x => !x.value), b = { y: +Y.value, m: +M.value, d: +D.value }, n = today();
    if (miss) { $('#err').textContent = `${miss.getAttribute('aria-label')}を選んでください。`; return miss.focus(); }
    if (utc(b) > utc(n)) { $('#err').textContent = 'まだ来ていない日です。今日までの日を選んでください。'; return Y.focus(); }
    const same = shelf.filter(l => utc(l.birth) === utc(b));
    S.life = { birth: b, now: n, round: same.length ? Math.max(...same.map(l => l.round)) + 1 : 0, past: [], likes: [], custom: '', future: [], me: { kids: [] }, items: [] };
    Lab.reset(); S.wi = 0; S.order = null; pluck(PITCH.sh); pluck(PITCH.yo, .12, 1.2, .12); go('birth');
  };
  if ($('#resume')) $('#resume').onclick = () => { S = revive(saved); render(); if (S.life.lab) Lab.start(); };
  $$('.shelf button').forEach(b => { const l = shelf[b.dataset.i], s = simulate(l); drawDisc(b.firstChild, s, { view: s.END, upto: s.END, css: 140, flat: true }); b.lastChild.textContent = s.name; b.onclick = () => { Lab.reset(); S = revive({ step: 'title', life: l }); go('end'); }; });
  if ($('#wipe')) $('#wipe').onclick = e => { if (e.target.dataset.sure) { store.set('nenrin.shelf', []); render(); } else { e.target.dataset.sure = 1; e.target.textContent = '本当に空にする（もとに戻せません）'; } };
}

function moonSvg(p) {
  const wax = p <= 180, q = wax ? p : 360 - p, rx = Math.abs(Math.cos(q * Math.PI / 180)) * 44;
  return `<svg viewBox="0 0 100 100" role="img" aria-label="${moonName(p)}"><circle cx="50" cy="50" r="47" fill="#3a1230" stroke="#ffe9a8" stroke-opacity=".45" stroke-width="1.5"/><g transform="${wax ? '' : 'translate(100 0) scale(-1 1)'}"><path d="M50 6A44 44 0 0 1 50 94A${rx.toFixed(1)} 44 0 0 ${q < 90 ? 0 : 1} 50 6z" fill="#ffe9a8"/></g><g fill="#3a1230" opacity=".12"><circle cx="38" cy="36" r="9"/><circle cx="60" cy="58" r="12"/><circle cx="42" cy="70" r="5"/></g></svg>`;
}
function birth() {
  const { birth: b, now } = S.life, A = ageOn(b, now), days = daysBetween(b, now), p = sky(b).phase, next = milestones(b).find(m => utc(m.date) > utc(now));
  const facts = [['曜日', `${weekday(b)}曜日`], ['その日の月', moonName(p)], ['季節', `「${term(b)}」のころ`], WORLD[b.y] && ['その年', WORLD[b.y]], ['今日まで', days ? `${num(days)}日` : '今日、生まれた'], next && ['つぎの節目', `${jd(next.date)}、${next.label}`]].filter(Boolean);
  show('dawn', `<div class="born">${moonSvg(p)}<h2>${b.y}年${b.m}月${b.d}日、年輪の中心ができた</h2></div>
<dl class="facts">${facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
<p>${A ? `ここから今日までの${A}年に好きだったものと、小さな選択をたどります。正しくおぼえていなくても大丈夫。` : 'まだ、はじまったばかり。想像で答えて大丈夫。'}</p>
<p class="row"><button class="go" id="ok">つぎへ</button><button class="line" id="back">日付をなおす</button></p>`);
  hud(0, b.y); place(0, TRAITS.hi.c); discTo({ sim: simulate({ ...S.life, past: [], likes: [], future: [] }), view: 8, upto: 0 });
  $('#ok').onclick = () => go('me'); $('#back').onclick = () => go('title');
}

const optHtml = cs => `<div class="opts">${cs.map((c, i) => `<button type="button" data-c="${i}"><span>${c[0]}</span></button>`).join('')}</div>`;
function picked(i, choice, wind) {
  const t = Object.keys(choice[1]).sort((a, b) => choice[1][b] - choice[1][a])[0], b = $(`.opts [data-c="${i}"]`);
  $('.opts').classList.add('done'); b.classList.add('on'); b.style.setProperty('--t', TRAITS[t].c); b.style.setProperty('--tc', t === 'hi' || t === 'te' ? '#2b1630' : '#fff');
  b.insertAdjacentHTML('beforeend', `<em>${wind ? '風が選んだ・' : ''}${TRAITS[t].name}</em>`);
  pluck(PITCH[t], .2, 1.1); return t;
}

// その年に、その年ごろの人のまわりで流行っていたもの
const boom = (birth, age, n) => Era.guess(Era.options(birth, age, age).filter(x => /大人気/.test(x.when)), n).map(x => x.t);
function thenHtml(birth, age) {
  const y = birth + age, hot = boom(birth, age, 4);
  return `${WORLD[y] ? `<p class="world">${y}年は、${WORLD[y]}。</p>` : ''}${hot.length ? `<p class="world">そのころ、${age}歳くらいの人のまわりで流行っていたもの: ${hot.map(esc).join('、')}</p>` : ''}`;
}
const chip = (t, on, small, extra = '') => `<button type="button" class="chip" data-t="${esc(t)}" aria-pressed="${!!on}"${extra}>${esc(t)}${small ? `<small>${small}</small>` : ''}</button>`;
const parts = v => Lab.split(v), flip = (v, t) => { const a = parts(v); return (a.includes(t) ? a.filter(x => x !== t) : [...a, t]).join('、'); };

function past() {
  const L = S.life, plan = planPast(L), i = L.past.length;
  if (i >= plan.length) { if (L.items) return go('why'); L.items = []; L.likes = []; return go('me'); }
  const { id, age } = plan[i], s = pastScene(id), y = L.birth.y + age;
  show('day', `<div class="count"><div class="bar"><i style="width:${i / plan.length * 100}%"></i></div><span>${i + 1} / ${plan.length}</span></div>
<div class="ask"><div class="pic">${art(s[3])}</div><div><p>${age}歳、${s[4]}</p><h2>${s[5]}</h2></div></div>
${optHtml(s[6])}
<p class="row"><button class="line" id="wind">おぼえていない（風にまかせる）</button><button class="line" id="back">ひとつ戻る</button></p>
${thenHtml(L.birth.y, age)}`);
  const sim = simulate({ ...L, likes: [], future: [] });
  hud(age, y); place(age, coatOf(sim, Math.max(0, age - 1))); discTo({ sim, view: Math.min(100, Math.max(8, age + 4)), upto: Math.max(0, age - 1) });
  const pick = (c, wind) => {
    if (busy) return; busy = true;
    L.past.push({ id, age, c, ...(wind ? { wind: true } : {}) }); save();
    picked(c, s[6][c], wind);
    discTo({ sim: simulate({ ...L, likes: [], future: [] }), upto: age }, 700);
    setTimeout(() => { if (S.step === 'past') render(); }, still.matches ? 700 : 1050);
  };
  $$('.opts button').forEach(b => { b.onclick = () => pick(+b.dataset.c); });
  $('#wind').onclick = () => pick(Math.floor(roll(L.birth.y, L.birth.m, L.birth.d, L.round, 'wind', id) * 3), true);
  $('#back').onclick = () => { if (busy) return; if (i) { L.past.pop(); go('past'); } else go(L.items ? 'notes' : 'birth'); };
}

// ---------- いまのあなた ----------
function me() {
  const L = S.life, A = ageOn(L.birth, L.now), M = L.me = { kids: [], ...L.me }, grown = A >= 16;
  const rows = M.kids.length ? M.kids.map(k => ({ ...k })) : [{ age: '', likes: '' }];
  const pref = Era.PREF.find(p => (M.place || '').startsWith(p)) || '';
  show('dawn', `<h2>いまのことを、教えてください</h2>
<p>近いものをえらぶだけで大丈夫。ここに書いたことも、ひとつずつしらべます。答えたくないところは、空のままで。</p>
${grown ? '<fieldset class="ask1"><legend>お子さんは、いま何歳ですか？</legend><small>年齢をえらぶと、いま流行っているものから、好きなものをえらべます。</small><div id="kids"></div><button class="line" type="button" id="addkid">お子さんをもうひとり加える</button></fieldset>' : ''}
<fieldset class="ask1"><legend>育った場所</legend><div class="kid"><select id="pref" aria-label="都道府県"><option value="">都道府県</option>${Era.PREF.map(p => `<option${p === pref ? ' selected' : ''}>${p}</option>`).join('')}</select><input type="text" id="place" maxlength="26" autocomplete="off" aria-label="市や町の名前" placeholder="市や町の名前"></div><small>市や町までで。番地は書かないでください。</small></fieldset>
<fieldset class="ask1"><legend>${grown ? 'いまの仕事、または毎日していること' : 'いま、毎日していること'}</legend><div class="chips" id="works"></div><input type="text" id="work" maxlength="30" autocomplete="off" aria-label="仕事や毎日していることを書く" placeholder="ほかのことなら、ここに書く"></fieldset>
<fieldset class="ask1"><legend>いっしょに暮らした人や、動物</legend><div class="chips" id="withs"></div><input type="text" id="with" maxlength="50" autocomplete="off" aria-label="いっしょに暮らした人や動物を書く" placeholder="ほかにもいれば、ここに書く"><small>これは検索には使わず、理由を考える手がかりにだけ使います。</small></fieldset>
<p class="row"><button class="go" id="ok">つぎへ</button><button class="line" id="back">ひとつ戻る</button></p>`);
  hud(A, L.now.y); const sim = simulate({ ...L, future: [] }); place(A, coatOf(sim, A)); discTo({ sim, view: A + Math.max(3, A * .12), upto: A });
  const keep = () => { M.kids = rows.filter(k => k.age !== '').map(k => ({ age: +k.age, likes: k.likes.trim() })); save(); };
  const kidChips = k => { if (k.age === '') return ''; const have = parts(k.likes), list = Era.guess(Era.options(L.now.y - k.age, +k.age, +k.age), 14).map(x => x.t); return `<small>${k.age}歳くらいの子の、いまの予想</small><div class="chips">${[...have.filter(t => !list.includes(t)), ...list].map(t => chip(t, have.includes(t))).join('')}</div>`; };
  const draw = () => {
    $('#kids').innerHTML = rows.map((k, i) => `<div class="kid"><select id="ka${i}" aria-label="${i + 1}人目の年齢"><option value="">いない・答えない</option>${Array.from({ length: Math.max(1, Math.min(80, A - 11)) }, (_, a) => `<option value="${a}"${String(k.age) === String(a) ? ' selected' : ''}>${a}歳</option>`).join('')}</select><input type="text" id="kl${i}" maxlength="160" autocomplete="off" aria-label="${i + 1}人目の好きなもの" placeholder="好きなものを書く" value="${esc(k.likes)}"${k.age === '' ? ' hidden' : ''}><div class="kidpick" id="kp${i}">${kidChips(k)}</div></div>`).join('');
    rows.forEach((k, i) => {
      const inp = $('#kl' + i), box = $('#kp' + i);
      $('#ka' + i).onchange = e => { k.age = e.target.value; inp.hidden = k.age === ''; box.innerHTML = kidChips(k); keep(); hud(A, L.now.y); };
      inp.oninput = () => { k.likes = inp.value; const have = parts(k.likes); box.querySelectorAll('.chip').forEach(b => b.setAttribute('aria-pressed', have.includes(b.dataset.t))); keep(); };
      box.onclick = e => { const b = e.target.closest('.chip'); if (!b) return; k.likes = inp.value = flip(inp.value, b.dataset.t); b.setAttribute('aria-pressed', parts(k.likes).includes(b.dataset.t)); pluck(PITCH.hi, .12); keep(); };
    });
  };
  if (grown) { draw(); $('#addkid').onclick = () => { if (rows.length < 8) { rows.push({ age: '', likes: '' }); draw(); $('#ka' + (rows.length - 1)).focus(); } }; }
  const town = $('#place'), where1 = () => { M.place = ($('#pref').value + town.value.trim()).trim(); save(); };
  town.value = (M.place || '').slice(pref.length); town.oninput = $('#pref').onchange = where1;
  const bind = (id, box, list, many) => {
    const inp = $(id), el = $(box); inp.value = M[id.slice(1)] || '';
    el.innerHTML = list.map(t => chip(t)).join('');
    const sync = () => { const have = many ? parts(inp.value) : [inp.value.trim()]; el.querySelectorAll('.chip').forEach(b => b.setAttribute('aria-pressed', have.includes(b.dataset.t))); M[id.slice(1)] = inp.value.trim(); save(); };
    inp.oninput = sync; el.onclick = e => { const b = e.target.closest('.chip'); if (!b) return; inp.value = many ? flip(inp.value, b.dataset.t) : inp.value.trim() === b.dataset.t ? '' : b.dataset.t; pluck(PITCH.sh, .12); sync(); }; sync();
  };
  bind('#work', '#works', Era.work(A)); bind('#with', '#withs', Era.WITH, true);
  $('#ok').onclick = () => go('notes'); $('#back').onclick = () => go('birth');
}

// ---------- 好きだったものノート ----------
const MAX = 40;
function notes() {
  const L = S.life, sts = stagesOf(L), A = ageOn(L.birth, L.now); L.items = L.items || [];
  if (!sts.some(x => x.id === S.st)) S.st = sts[Math.min(1, sts.length - 1)].id;
  const likes = () => L.items.filter(it => it.kind === 'like');
  show('day', `<h2>好きだったもの、ぜんぶ</h2>
<p>当時流行っていたものを、生まれた年から予想しました。好きだったものを、時期ごとにえらんでください。なければ、自分で書けます。年は、流行りはじめたころのめやすです。</p>
<div class="tabs" role="tablist" aria-label="時期">${sts.map(x => `<button type="button" role="tab" data-st="${x.id}">${x.name}<span></span></button>`).join('')}</div>
<p class="world" id="then"></p><section id="guess"></section><div id="cats"></div><p class="err" id="err" role="status"></p><p class="row"><button class="line" type="button" id="nextst"></button></p>
<section class="box"><h3 id="sum"></h3><p id="sub"></p><p class="small">あなたの Claude の利用枠を使います。検索に出るのは、えらんだものや町・仕事の名前と、年代、「小学生」のような年ごろだけ。生まれた月日や、年齢の数字は出しません。理由を考えるときは、年齢や小さな選択も Claude に伝えますが、検索はしません。知り合いの名前は書かないでください。</p>
<p class="row"><button class="go" id="ok">しらべはじめる</button><button class="line" id="back">ひとつ戻る</button></p></section>`);
  let x, list = [], cards = [], shown = new Set(), wide = new Set(), writing = new Set();
  const find = t => likes().find(it => it.t === t && it.st === S.st);
  const tally = () => {
    const n = likes().length, all = Lab.buildItems(L).length;
    $('#sum').textContent = n ? `${n}件、えらびました` : 'まずは、ひとつから';
    $('#sub').textContent = n ? `生まれた年${all > n + 1 ? 'や、さっき教えてもらったこと' : ''}と合わせて${all}件。1件ずつ検索するので、数が多いほど時間がかかります。待つあいだに、過去の小さな選択をたどります。` : '3件以上あると、共通点が見えやすくなります。';
    $('#ok').disabled = !n;
    $$('.tabs button').forEach(b => { const k = likes().filter(it => it.st === b.dataset.st).length; b.lastChild.textContent = k ? ` ${k}` : ''; });
    save();
  };
  const grow = () => { const sim = simulate({ ...L, future: [] }); discTo({ sim, view: A + Math.max(3, A * .12), upto: A }, 500); };
  const put = (t, c) => {
    if (find(t)) return true;
    if (likes().length >= MAX) { $('#err').textContent = `えらべるのは${MAX}件までです。どれかをはずすと、加えられます。`; return false; }
    L.n = (L.n || 0) + 1; L.items.push({ id: 'a' + L.n, kind: 'like', t, cat: c, st: S.st }); pluck(PITCH[CATS[c][3][0]], .12); return true;
  };
  const rowHtml = c => {
    const mine = likes().filter(it => it.cat === c && it.st === S.st).map(it => it.t), more = list.filter(q => q.c === c && !mine.includes(q.t) && !cards.includes(q)), n = wide.has(c) ? 16 : 5;
    return `<span class="ico">${art(CATS[c][1])}</span><h3>${CATS[c][0]}</h3><div class="chips">${mine.map(t => chip(t, true, '', ` data-c="${c}"`)).join('')}${more.slice(0, n).map(q => chip(q.t, false, q.y ? `${q.y}年〜` : '', ` data-c="${c}"`)).join('')}${more.length > n && !wide.has(c) ? `<button type="button" class="chip more" data-more="${c}">ほかの候補</button>` : ''}${writing.has(c) || !more.length ? '' : `<button type="button" class="chip more" data-own="${c}">自分で書く</button>`}</div>${writing.has(c) || !more.length ? `<form class="word" data-c="${c}"><input type="text" id="i-${c}" maxlength="120" autocomplete="off" enterkeyhint="done" aria-label="${CATS[c][0]}を自分で書く" placeholder="${CATS[c][5]}"><button class="line">加える</button></form>` : ''}`;
  };
  const row = c => { const el = $(`#cats [data-row="${c}"]`), i = el.querySelector('input'), v = i ? i.value : '', at = i && document.activeElement === i; el.innerHTML = rowHtml(c); const j = el.querySelector('input'); if (j) { j.value = v; if (at) j.focus({ preventScroll: true }); } };
  const add = (c, inp) => { const l = Lab.split(inp.value); if (!l.length) return false; for (const t of l) if (!put(t, c)) break; inp.value = ''; row(c); tally(); grow(); return true; };
  const flush = () => { let hit = false; $$('#cats form').forEach(f => { hit = add(f.dataset.c, f.querySelector('input')) || hit; }); return hit; };
  const deal = again => {
    // 「ほかの予想」では、えらんだものに近いものを上げて並べなおす
    const g = (((L.guess || {})[S.st] || {}).list || []), pool = Era.options(L.birth.y, x.lo, x.hi, { chosen: likes(), with: (L.me || {}).with || '', seed: `${L.birth.m}-${L.birth.d}` });
    list = [...g.map(q => ({ ...q, ai: true, on: likes().some(it => it.t === q.t) })), ...pool.filter(o => !g.some(q => q.t === o.t))];
    if (again) cards.forEach(q => shown.add(q.t)); let next = [...list.filter(q => q.ai && !q.on && !shown.has(q.t)).slice(0, 6)]; next = [...next, ...Era.guess(list.filter(q => !q.ai), 6 - next.length, shown)];
    if (next.length < 3 && shown.size) { shown.clear(); return deal(); } cards = next;
  };
  const cardHtml = q => `<button type="button" class="pick" data-t="${esc(q.t)}" data-c="${q.c}" aria-pressed="${!!find(q.t)}"><span class="ico">${art(CATS[q.c][1])}</span><span><b>${esc(q.t)}</b><small>${q.ai ? `${q.y ? `${q.y}年ごろ。` : ''}${esc(q.why)}` : q.kin ? `「${esc(q.kin.t)}」と同じ、${q.kin.same}。${q.when}` : q.when}</small></span><i></i></button>`;
  const guessBox = () => {
    const g = Lab.state.guess[S.st] || {}, src = ((L.guess || {})[S.st] || {}).src || [], can = Lab.state.web && !Lab.state.off;
    $('#guess').innerHTML = `<p class="sub">当時の流行からの予想</p><h3>${x.id === 'now' ? 'いまのあなたは、これが好きなのでは？' : `${x.name}のあなたは、これが好きだったのでは？`}</h3><div class="picks">${cards.map(cardHtml).join('')}</div>
<p class="row"><button class="line" type="button" id="again1">ほかの予想を見る</button>${can ? g.ctl ? '<button class="line" type="button" id="stop1">しらべるのをやめる</button>' : '<button class="line" type="button" id="more1">当時の流行を、もっとしらべる</button>' : ''}</p>
${g.ctl ? '<p class="wait" role="status"><i></i>この時期に流行っていたものを、ウェブでしらべています。えらびながら待てます。</p>' : ''}${g.note ? `<p role="status">${g.note}</p>` : ''}${src.length ? `<p class="small">しらべた先: ${src.map(q => link(q.url, q.title)).join('、')}</p>` : can && !g.ctl && !g.note ? '<p class="small">「もっとしらべる」は、Claude がウェブ検索で候補をふやします（あなたの利用枠を使います）。</p>' : ''}`;
    $('#again1').onclick = () => { deal(true); guessBox(); Object.keys(CATS).forEach(row); $('#again1').focus({ preventScroll: true }); };
    if ($('#more1')) $('#more1').onclick = () => { Lab.guess(S.st); }; if ($('#stop1')) $('#stop1').onclick = () => Lab.unguess(S.st);
  };
  const draw = () => {
    x = sts.find(q => q.id === S.st); shown = new Set(); wide = new Set(); writing = new Set(); deal();
    const y0 = L.birth.y + x.lo, y1 = L.birth.y + x.hi, ev = []; for (let y = y0; y <= y1; y++) if (WORLD[y]) ev.push([y, WORLD[y]]);
    $$('.tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.st === S.st));
    const step = Math.max(1, Math.floor(ev.length / 3)); $('#then').textContent = ev.length ? 'そのころのできごと: ' + ev.filter((_, i) => i % step === 0).slice(0, 3).map(([y, t]) => `${y}年 ${t}`).join('。') + '。' : '';
    const nx = sts[sts.indexOf(x) + 1]; $('#nextst').hidden = !nx; $('#nextst').textContent = nx ? `つぎは、${nx.name}へ` : ''; $('#nextst').onclick = () => { $(`.tabs [data-st="${nx.id}"]`).click(); $('#guess h3').tabIndex = -1; $('#guess h3').focus({ preventScroll: true }); };
    guessBox(); $('#cats').innerHTML = Object.keys(CATS).map(c => `<section class="cat" data-row="${c}">${rowHtml(c)}</section>`).join('');
    const mid = Math.round((x.lo + x.hi) / 2), sim = simulate({ ...L, future: [] }); place(mid, coatOf(sim, mid)); hud(x.lo === x.hi ? x.lo : `${x.lo}〜${x.hi}歳`, x.lo === x.hi ? y0 : `${y0}〜${y1}`);
  };
  const tap = b => {
    const { t, c } = b.dataset, had = find(t); $('#err').textContent = '';
    if (had) L.items = L.items.filter(it => it !== had); else if (!put(t, c)) return;
    $$(`#panel [data-t="${CSS.escape(t)}"]`).forEach(q => q.setAttribute('aria-pressed', !had)); if (b.closest('#guess')) row(c); tally(); grow();
  };
  $('.tabs').onclick = e => { const b = e.target.closest('button'); if (!b) return; flush(); S.st = b.dataset.st; draw(); tally(); const bar = $('.tabs'); bar.scrollLeft = b.offsetLeft - bar.offsetLeft - (bar.clientWidth - b.offsetWidth) / 2; if ($('#then').getBoundingClientRect().top < bar.getBoundingClientRect().bottom) $('#then').scrollIntoView({ block: 'start' }); };
  $('#guess').onclick = e => { const b = e.target.closest('.pick'); if (b) tap(b); };
  $('#cats').onsubmit = e => { e.preventDefault(); const c = e.target.dataset.c; $('#err').textContent = ''; add(c, e.target.querySelector('input')); const i = $('#i-' + c); if (i) i.focus({ preventScroll: true }); };
  $('#cats').onclick = e => {
    const b = e.target.closest('.chip'); if (!b) return;
    if (b.dataset.more) { wide.add(b.dataset.more); row(b.dataset.more); } else if (b.dataset.own) { writing.add(b.dataset.own); row(b.dataset.own); $('#i-' + b.dataset.own).focus({ preventScroll: true }); } else tap(b);
  };
  $('#ok').onclick = () => { flush(); if (!likes().length) return; L.items = Lab.buildItems(L); L.lab = true; S.order = null; S.wi = 0; go('past'); Lab.start(); };
  $('#back').onclick = () => { flush(); go('me'); };
  notes.refresh = () => { const g = Lab.state.guess[S.st]; if (g && g.done) { g.done = false; shown = new Set(); deal(); Object.keys(CATS).forEach(row); } guessBox(); };
  draw(); tally(); const sim = simulate({ ...L, future: [] }); discTo({ sim, view: A + Math.max(3, A * .12), upto: A });
  Lab.ready().then(() => { if (S.step === 'notes' && S.life === L && $('#guess')) guessBox(); });
}

// ---------- しらべもの係の様子 ----------
let saveT = 0;
Lab.state.get = () => S.life;
Lab.state.changed = it => { clearTimeout(saveT); saveT = setTimeout(save, 250); pill(); if (S.step === 'why') whyRefresh(it); if (S.step === 'notes' && notes.refresh && $('#guess')) notes.refresh(); if (S.step === 'end' && it) { const d = $(`[data-note="${CSS.escape(it.id)}"]`); if (d) d.outerHTML = noteHtml(it, true); } };
function pill() {
  const el = $('#lab'), l = S.life, st = Lab.stat(), show = !!(l && l.lab && ['past', 'why', 'future', 'run'].includes(S.step) && st.n && !Lab.state.off);
  el.hidden = !show; if (!show) return;
  el.querySelector('i').style.width = (st.ok + st.bad) / st.n * 100 + '%';
  el.querySelector('span').textContent = st.left ? (Lab.state.on || Lab.state.busy ? `しらべもの ${st.ok + st.bad} / ${st.n}` : `しらべもの 停止中 ${st.ok + st.bad} / ${st.n}`) : `${st.ok}件、しらべました`;
}
const linkName = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return 'ページ'; } };
const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(t)}</a>`;
function hintForm(it, open) { return `<details class="hint"${open ? ' open' : ''}><summary>ちがうものが出てきた、見つからないとき</summary><form class="word" data-hint="${esc(it.id)}"><input type="text" id="h-${esc(it.id)}" maxlength="60" autocomplete="off" aria-label="どんなものか、ひとこと" placeholder="どんなものか、ひとこと" value="${esc(it.hint || '')}"><button class="line">しらべなおす</button></form></details>`; }
function resHtml(it) {
  const x = it.res, L = Lab.state;
  if (x && x.state === 'busy' && !(x.facts && x.facts.length)) return '<p class="wait"><i></i>ウェブでしらべています。</p>';
  if (!x) return L.off ? '<p class="small">いまは Claude のしらべものが使えないため、しらべずに進めます。</p>' : L.on ? '<p class="wait"><i></i>しらべる順番を待っています。</p>' : `<p>${esc(L.note || 'しらべものは止まっています。')}</p><p class="row"><button class="line" type="button" data-act="resume">つづける</button></p>`;
  if (x.state === 'fail') return `<p>${x.code === 'refused' ? 'この内容は、しらべられませんでした。' : 'うまくしらべられませんでした。'}</p><p class="row"><button class="line" type="button" data-act="retry" data-id="${esc(it.id)}">もう一度しらべる</button></p>${hintForm(it)}`;
  if (x.state === 'none') return `<p>たしかな情報は見つかりませんでした。</p>${x.others ? `<p>ほかの候補: ${esc(x.others)}</p>` : ''}${hintForm(it, true)}`;
  return `<p class="what">${esc(x.what)}</p><ul class="facts2">${x.facts.map(f => `<li><b>${f.y ? f.y + '年' : ''}</b><span>${esc(f.t)}${f.sure ? '' : ' <em>あいまい</em>'}${f.u ? ' ' + link(f.u, linkName(f.u)) : ''}</span></li>`).join('')}</ul>
${x.appeal.length ? `<p class="sub">人をひきつけたところ</p><ul class="pts">${x.appeal.map(a => `<li>${esc(a)}</li>`).join('')}</ul>` : ''}${x.today ? `<p class="sub">いま</p><p>${esc(x.today)}</p>` : ''}
<p class="small">${x.src.length ? 'しらべた先: ' + x.src.map(s => link(s.url, s.title)).join('、') : '検索が使えなかったため、Claude がおぼえていることから書いています。まちがいがあるかもしれません。'}</p>
<p class="row">${x.state === 'busy' ? '<span class="wait"><i></i>もっとしらべています。</span>' : `<button class="line" type="button" data-act="more" data-id="${esc(it.id)}">もっとしらべる</button>`}</p>${x.state === 'busy' ? '' : hintForm(it)}`;
}
panel.addEventListener('click', e => {
  const b = e.target.closest('[data-act]'); if (!b) return; const it = S.life && (S.life.items || []).find(x => x.id === b.dataset.id);
  if (b.dataset.act === 'resume') { S.life.lab = true; Lab.start(); } if (it && b.dataset.act === 'retry') Lab.retry(it); if (it && b.dataset.act === 'more') Lab.more(it);
});
panel.addEventListener('submit', e => {
  const f = e.target.closest('[data-hint]'); if (!f) return; e.preventDefault(); const it = S.life.items.find(x => x.id === f.dataset.hint), v = f.querySelector('input').value.trim(); if (!it || !v) return;
  it.hint = v; it.tried = true; it.again = true; if (S.step === 'why') it.why = undefined; Lab.retry(it);
});

// ---------- なぜ好きだったか ----------
const GROUND = ['year', 'place', 'work', 'kidage'], groundOf = L => L.items.filter(it => GROUND.includes(it.kind));
const isReady = it => !!(it.why && it.why.state !== 'busy');
let whyKey = '';
function why() {
  const L = S.life, ids = lovedOf(L).map(it => it.id);
  if (!ids.length) return go('notes');
  if (!S.order || S.order.length !== ids.length || S.order.some(id => !ids.includes(id))) { S.order = ids; S.wi = 0; }
  const i = S.wi || 0; // 0 は「土台」、1 からが好きなもの
  if (i > S.order.length) {
    // 理由がまだ届いていないものは控えで固定し、あとから未来の文章が変わらないようにする
    lovedOf(L).forEach(it => { if (!isReady(it)) it.why = Lab.spareWhy(it); }); return go('future');
  }
  if (i > 0) { // 先に用意のできたものから見せる
    const get = id => L.items.find(it => it.id === id), j = isReady(get(S.order[i - 1])) || get(S.order[i - 1]).pick ? -1 : S.order.findIndex((id, k) => k >= i && isReady(get(id)));
    if (j > 0) [S.order[i - 1], S.order[j]] = [S.order[j], S.order[i - 1]];
  }
  const it = i ? L.items.find(x => x.id === S.order[i - 1]) : null, st = it && stageOf(L, it), A = ageOn(L.birth, L.now), age = it ? itemAge(L, it) : A;
  Lab.look(it ? it.id : null); whyKey = '';
  const bar = `<div class="count"><div class="bar"><i style="width:${i / (S.order.length + 1) * 100}%"></i></div><span>${i ? `${i} / ${S.order.length}` : 'はじめに'}</span></div>`;
  show('dusk', i ? `${bar}<div class="ask"><div class="pic">${art(CATS[it.cat][1])}</div><div><p>${it.kind === 'kid' ? 'お子さんの、いま好きなもの' : `${st.name}の、${CATS[it.cat][0]}`}</p><h2>なぜ「${esc(it.t)}」\u2060が好き${it.kind === 'kid' || it.st === 'now' ? 'なんだろう' : 'だったんだろう'}</h2></div></div>
<section class="sheet" id="res"></section><section id="why"></section>
<p class="row"><button class="go" id="ok">つぎへ</button><button class="line" id="back">ひとつ戻る</button></p>`
    : `${bar}<h2>まず、あなたの土台からわかったこと</h2><p>生まれた年${L.me && L.me.place ? '、育った場所' : ''}${L.me && L.me.work ? '、毎日していること' : ''}${L.me && L.me.kids.length ? '、お子さんの年ごろ' : ''}。このあと、理由を考える手がかりになります。</p>${groundOf(L).map(g => `<section class="sheet" data-g="${esc(g.id)}"></section>`).join('')}
<p class="row"><button class="go" id="ok">なぜ好きだったかを見る</button><button class="line" id="back">ひとつ戻る</button></p>`);
  hud(age, L.birth.y + age); const sim = simulate({ ...L, future: [] }); place(age, coatOf(sim, age)); discTo({ sim, view: A + Math.max(3, A * .12), upto: A, hi: it ? age : -1 });
  whyRefresh();
  $('#ok').onclick = () => { S.wi = i + 1; go('why'); };
  $('#back').onclick = () => { if (i) { S.wi = i - 1; go('why'); } else { L.past.pop(); go('past'); } };
}
function whyRefresh(ch) {
  const L = S.life, i = S.wi || 0;
  if (!i) { for (const g of groundOf(L)) { const el = $(`[data-g="${CSS.escape(g.id)}"]`); if (el && (!ch || ch.id === g.id || !g.res) && !el.contains(document.activeElement && document.activeElement.matches('input') ? document.activeElement : null)) el.innerHTML = `<h3>${g.kind === 'kidage' ? `いま、${esc(g.t)}` : esc(g.t)}</h3>${resHtml(g)}`; } return; }
  const it = L.items.find(x => x.id === S.order[i - 1]); if (!it || !$('#res')) return;
  const key = JSON.stringify([it.res, it.why, it.pick, Lab.state.on, Lab.state.off, Lab.state.note]); if (key === whyKey) return;
  const act = document.activeElement; if (act && act.matches('#own') && act.value) return; // 書いている途中は、書きかえない
  whyKey = key;
  $('#res').innerHTML = `<h3>しらべたこと</h3>${resHtml(it)}`;
  const w = it.why, box = $('#why');
  if (!w || w.state === 'busy') { box.innerHTML = Lab.state.on || Lab.state.busy ? '<p class="wait"><i></i>しらべたことをもとに、理由を考えています。待たずに先へ進んでもかまいません。</p>' : ''; if (!Lab.state.on && !Lab.state.busy) { box.innerHTML = '<p class="row"><button class="line" type="button" id="spare">しらべずに、仮説だけ見る</button></p>'; $('#spare').onclick = () => { it.why = Lab.spareWhy(it); whyRefresh(); }; } return; }
  const own = it.pick && !w.reasons.some(q => q.text === it.pick.text);
  box.innerHTML = `${w.ask ? `<p class="recall">${esc(w.ask)}</p>` : ''}<p class="lead">${w.state === 'spare' ? '好きだった理由の仮説（しらべた結果は使っていません）' : '好きだった理由の仮説。いちばん近いのは？'}</p>
<div class="opts${it.pick ? ' done' : ''}">${w.reasons.map((q, n) => { const on = it.pick && it.pick.text === q.text; return `<button type="button" data-r="${n}" class="why1${on ? ' on' : ''}" aria-pressed="${on}" style="--t:${TRAITS[q.trait].c};--tc:${q.trait === 'hi' || q.trait === 'te' ? '#2b1630' : '#fff'}"><span>${esc(q.text)}${q.basis ? `<small>手がかり: ${esc(q.basis)}</small>` : ''}</span>${on ? `<em>${TRAITS[q.trait].name}</em>` : ''}</button>`; }).join('')}</div>
<details class="hint"${own ? ' open' : ''}><summary>どれもちがう。自分のことばで書く</summary><form id="of"><input type="text" id="own" maxlength="80" autocomplete="off" aria-label="好きだった理由" placeholder="例: 兄がやっていたから" value="${own ? esc(it.pick.text) : ''}"><div class="word"><select id="ot" aria-label="いちばん近い理由">${Object.keys(REASON).map(k => `<option value="${k}"${own && it.pick.trait === k ? ' selected' : ''}>${REASON[k]}</option>`).join('')}</select><button class="line">これにする</button></div></form></details>
${w.bridge && it.kind !== 'kid' ? `<p class="bridge"><b>お子さんと話すなら</b>${esc(w.bridge)}</p>` : ''}`;
  const set = (trait, text) => { it.pick = { trait, text }; save(); pluck(PITCH[trait], .2, 1.1); const sim = simulate({ ...L, future: [] }); discTo({ sim, hi: itemAge(L, it) }, 500); place(where.age, coatOf(sim, where.age)); whyKey = ''; const y = scrollY; whyRefresh(); scrollTo(0, y); const n = $('#ok'); if (n) n.focus({ preventScroll: true }); };
  $$('#why [data-r]').forEach(b => { b.onclick = () => { const q = w.reasons[b.dataset.r]; set(q.trait, q.text); }; });
  $('#of').onsubmit = e => { e.preventDefault(); const v = $('#own').value.trim(); if (!v) return $('#own').focus(); $('#own').blur(); set($('#ot').value, v); };
}

const gauges = m => `<div class="gauges">${Object.keys(METERS).map(k => `<div>${METERS[k].name}<i style="--v:${m[k].toFixed(0)}%" data-m="${k}"></i></div>`).join('')}</div>`;
function future() {
  const L = S.life, plan = planNext(L), i = L.future.length;
  if (i >= plan.length) return go('end');
  const { id, age } = plan[i], s = nextScene(id), sim = simulate(L), from = i ? plan[i - 1].to : sim.A;
  show('night', `<div class="count"><div class="bar"><i style="width:${i / plan.length * 100}%"></i></div><span>節目 ${i + 1} / ${plan.length}</span></div>
<div class="ask"><div class="pic">${art(s[1])}</div><div><p>${age}歳、${s[2]}</p><h2>${s[3]}</h2></div></div>
${optHtml(s[4])}${gauges(sim.years[from].meters)}
<p class="row"><button class="line" id="back">ひとつ戻る</button></p>`);
  hud(age, L.birth.y + age); place(from, coatOf(sim, from)); discTo({ sim, view: Math.min(sim.END, plan[i].to + 2), upto: from });
  $$('.opts button').forEach(b => { b.onclick = () => { if (busy) return; busy = true; const c = +b.dataset.c; picked(c, s[4][c]); L.future.push({ id, age, c }); setTimeout(() => go('run'), 750); }; });
  $('#back').onclick = () => { if (busy) return; if (i) { go('run'); } else if (L.items) { S.wi = S.order ? S.order.length : 1; go('why'); } else go('birth'); };
}

function eventHtml(y, e, d = 0) {
  const why = e.type === 'item' ? `${e.from.when}${e.from.when === 'いま' ? '' : 'に'}好き${e.from.when === 'いま' ? 'な' : 'だった'}「${esc(e.from.label)}」から` : e.type === 'kid' ? `お子さんの好きな「${esc(e.from.label)}」から` : e.from ? `${e.from.age}歳、${e.from.when}の${quote(e.from.label)}から` : e.type === 'like' ? `好きなこと「${esc(e.like)}」${['が芽を出した', 'の枝がのびた', 'に実がなった'][e.stage]}` : e.type === 'cloud' ? `向かい風の年。${e.more}` : '';
  return `<li class="${e.type}" style="animation:rise .5s ${d}s both"><b>${y.age}歳<small>${y.year}年</small></b><div><p>${esc(e.text)}</p>${why ? `<p class="why"><span class="dot" style="--t:${TRAITS[e.trait].c}"></span><span>${why}</span></p>` : ''}</div></li>`;
}
function run() {
  const L = S.life, plan = planNext(L), i = L.future.length - 1;
  if (i < 0) return go('future');
  const sim = simulate(L), from = i ? plan[i - 1].to : sim.A, to = plan[i].to, ys = sim.years.slice(from + 1, to + 1), last = i === plan.length - 1;
  const ev = ys.flatMap(y => y.events.map(e => [y, e])), notes = ys.flatMap(y => y.notes.map(n => [y, n]));
  show('night', `<h2>${from + 1 === to ? `${to}歳の年輪` : `${from + 1}歳から${to}歳まで`}</h2>${gauges(sim.years[from].meters)}
<ol class="log">${ev.map(([y, e], n) => eventHtml(y, e, still.matches ? 0 : .25 + n * .28)).join('') || '<li><b>静か</b><p>とくべつなことのない、しずかな年がつづいた。年輪は、ちゃんとふえている。</p></li>'}</ol>
${notes.length ? `<ul class="sky">${notes.map(([y, n]) => `<li><b>${y.age}歳</b><span>${n}</span></li>`).join('')}</ul>` : ''}
<p class="row"><button class="go" id="ok">${last ? '未来の名前を見る' : 'つぎの節目へ'}</button><button class="line" id="back">選びなおす</button></p>`);
  hud(to, L.birth.y + to); place(to, coatOf(sim, to)); discTo({ sim, view: Math.min(sim.END, to + 2), upto: to }, 1500);
  requestAnimationFrame(() => requestAnimationFrame(() => $$('.gauges i').forEach(g => g.style.setProperty('--v', sim.years[to].meters[g.dataset.m].toFixed(0) + '%'))));
  if (first === false) ev.forEach(([, e], n) => pluck(PITCH[e.trait] * (e.type === 'cloud' ? .5 : 1), .09, 1, .25 + n * .28));
  $('#ok').onclick = () => { S.auto = last; go(last ? 'end' : 'future'); };
  $('#back').onclick = () => { L.future.pop(); go('future'); };
}

// ---------- 好きの根っこ・しらべノート ----------
const tallyOf = L => { const t = {}; lovedOf(L).forEach(it => { if (it.pick) t[it.pick.trait] = (t[it.pick.trait] || 0) + 1; }); return Object.entries(t).sort((a, b) => b[1] - a[1]); };
async function rootDraw(auto) {
  const L = S.life, el = $('#root'), t = tallyOf(L), n = lovedOf(L).length, max = t.length ? t[0][1] : 1;
  const bars = t.length ? `<ul class="why-bars">${t.map(([k, v]) => `<li><span>${REASON[k]}</span><i style="width:${v / max * 100}%;--t:${TRAITS[k].c}"></i><b>${v}</b></li>`).join('')}</ul><p class="small">${n}件のうち、理由を決めた${t.reduce((a, [, v]) => a + v, 0)}件の内訳。</p>` : '';
  const put = mid => { el.innerHTML = `<h3>${L.root ? `好きの根っこは、「${esc(L.root.title)}」` : 'なぜ、好きになるのか'}</h3>${mid}${bars}`; };
  if (L.root) {
    const q = L.root;
    return put(`<p>${esc(q.text)}</p>${q.signs.length ? `<ul class="pts">${q.signs.map(s => `<li>${esc(s.point)}<small>${s.from.map(esc).join('、')}</small></li>`).join('')}</ul>` : ''}${q.next.length ? `<p class="sub">これから、好きになりそうなこと</p><ul class="pts">${q.next.map(s => `<li>${esc(s.what)}<small>${esc(s.why)}</small></li>`).join('')}</ul>` : ''}${q.talk.length ? `<p class="sub">${L.me && L.me.kids && L.me.kids.length ? 'お子さんに聞いてみたいこと' : 'だれかに聞いてみたいこと'}</p><ul class="pts">${q.talk.map(s => `<li>${esc(s)}</li>`).join('')}</ul>` : ''}`);
  }
  const plain = t.length ? `<p>あなたの「好き」にいちばん多かった理由は、「${REASON[t[0][0]]}」。${t[1] ? `次に多いのは「${REASON[t[1][0]]}」でした。` : ''}</p>` : '<p>理由をひとつも決めていないので、内訳はまだありません。</p>';
  if (Lab.state.off || !t.length) return put(plain);
  if (!auto) { put(`${plain}<p class="row"><button class="line" type="button" id="rootgo">ぜんぶの共通点を、Claude に考えてもらう</button></p>`); $('#rootgo').onclick = () => rootDraw(true); return; }
  put('<p class="wait"><i></i>ぜんぶの理由を見わたして、共通点をさがしています。</p>');
  try { L.root = await Lab.root(L); save(); shelve(L); if (S.life === L && $('#root') === el) rootDraw(); } catch (e) {
    if (S.life !== L || $('#root') !== el) return; if (['not_granted', 'sampling_disabled'].includes(e && e.code)) return put(plain);
    put(`${plain}<p>共通点は、うまくまとめられませんでした。</p><p class="row"><button class="line" type="button" id="rootgo">もう一度ためす</button></p>`); $('#rootgo').onclick = () => rootDraw(true);
  }
}
function kidsHtml(L) {
  const ks = (L.me && L.me.kids) || []; if (!ks.length) return '';
  const A = ageOn(L.birth, L.now);
  return `<section class="sec"><h3>お子さんと、同じ年ごろのあなた</h3><ul class="same">${ks.map((k, i) => {
    const y = L.birth.y + k.age, st = stagesOf(L).find(x => x.id !== 'now' && k.age >= x.lo && k.age <= x.hi), mine = st ? L.items.filter(it => it.kind === 'like' && it.st === st.id) : [], his = L.items.filter(it => it.kind === 'kid' && it.id.startsWith(`kid-${i}-`));
    const row = it => `<li>${esc(it.t)}${it.pick ? `<small>${esc(it.pick.text)}</small>` : ''}</li>`;
    return `<li><div><b>${y}年、${k.age}歳のあなた</b>${mine.length ? `<p class="small">${st.name}に好きだったもの</p>` : ''}<ul class="pts">${mine.map(row).join('') || `<li>まだえらんでいません${boom(L.birth.y, k.age, 3).length ? `<small>そのころの流行: ${boom(L.birth.y, k.age, 3).map(esc).join('、')}</small>` : ''}</li>`}</ul></div><div><b>${L.now.y}年、${k.age}歳のお子さん</b><ul class="pts">${his.map(row).join('') || '<li>好きなものを、聞いてみてください</li>'}</ul></div></li>`; }).join('')}</ul></section>`;
}
function noteHtml(it, open) {
  const L = S.life, when = it.kind === 'like' ? stageOf(L, it).name : Lab.KIND[it.kind];
  return `<details class="note" data-note="${esc(it.id)}"${open ? ' open' : ''}><summary><span><small>${when}</small>${esc(it.t)}</span>${it.pick ? `<em style="--t:${TRAITS[it.pick.trait].c}">${TRAITS[it.pick.trait].name}</em>` : ''}</summary>${it.pick ? `<p class="recall">${esc(it.pick.text)}</p>` : ''}${resHtml(it)}</details>`;
}
function noteList(L) {
  const st = Lab.stat();
  return `<section class="sec"><h3>しらべノート</h3><p>書いてもらった${st.n}件のうち、${st.ok}件をしらべました。${st.none ? `たしかな情報が見つからなかったものが、${st.none}件あります。` : ''}${st.ok < st.n ? 'のこりは、ひらくと、しらべなおせます。' : ''}</p>${L.items.map(it => noteHtml(it)).join('')}<p class="row"><button class="line" type="button" id="ncopy">ノートをコピー</button></p><p class="small" id="nmsg" role="status"></p></section>`;
}
async function copyNotes() {
  const L = S.life, out = L.items.map(it => { const x = it.res && it.res.facts ? it.res : null; return [`■ ${it.t}（${it.kind === 'like' ? stageOf(L, it).name : Lab.KIND[it.kind]}）`, it.pick ? `理由: ${it.pick.text}` : '', x ? x.what : 'しらべた結果なし', ...(x ? x.facts.map(f => `・${f.y ? f.y + '年 ' : ''}${f.t}${f.sure ? '' : '（あいまい）'}${f.u ? ' ' + f.u : ''}`) : [])].filter(Boolean).join('\n'); }).join('\n\n');
  try { await navigator.clipboard.writeText(out); $('#nmsg').textContent = 'ノートをコピーしました。生まれた年や、書いた町の名前も入っています。'; } catch { $('#nmsg').textContent = 'コピーできませんでした。'; }
}
function shelve(L) {
  const shelf = store.get('nenrin.shelf', []).filter(okLife), same = l => utc(l.birth) === utc(L.birth) && l.round === L.round;
  store.set('nenrin.shelf', [L, ...shelf.filter(l => !same(l))].slice(0, 8));
}

// ---------- 結果 ----------
let sim = null, cur = 0, marks = [];
function end() {
  const L = S.life; sim = simulate(L); marks = sim.years.filter(y => y.events.length || y.picks.length).map(y => y.age);
  shelve(L);
  const tr = Object.keys(TRAITS).sort((a, b) => sim.share[b] - sim.share[a]);
  show('morning', `<h2 class="name"><small>あなたの未来の名前</small>${nameHtml(sim)}</h2>
<p>${esc(sim.desc[0])}</p><p>${esc(sim.desc[1])}</p>
<ul class="key" aria-label="年輪の色">${tr.map(k => `<li><span class="dot" style="--t:${TRAITS[k].c}"></span> ${TRAITS[k].name} ${Math.round(sim.share[k] * 100)}%</li>`).join('')}</ul>
<p class="row"><button class="go" id="play">年輪を鳴らす</button><button class="line" id="img" hidden>画像を保存</button><button class="line" id="copy">結果をコピー</button><button class="line" id="again">はじめから</button></p><p class="small" id="msg" role="status"></p>
${L.items && lovedOf(L).length ? `<section class="sec" id="root"></section>${kidsHtml(L)}${noteList(L)}` : ''}
<section class="sec"><h3>年輪をたどる</h3><div class="scrub"><button type="button" id="prev" aria-label="前のできごと">◀</button><input type="range" id="at" min="0" max="${sim.END}" aria-label="年齢"><button type="button" id="next" aria-label="次のできごと">▶</button></div><ol class="log" id="card" aria-live="polite"></ol></section>
<section class="sec"><h3>もしも、あの日ちがうほうを選んでいたら</h3><p>変えるのは、ひとつだけ。運も、これからの選択も同じまま、未来を計算しなおします。</p>
<ul class="ifs">${L.past.map((p, i) => { const s = pastScene(p.id); return `<li><p><small>${p.age}歳、${s[4]}。${s[5]}</small>${s[6][p.c][0]}${p.wind ? '（風が選んだ）' : ''}</p><div class="row">${s[6].map((c, j) => j === p.c ? '' : `<button type="button" data-i="${i}" data-c="${j}" aria-pressed="false">もしも${quote(c[0])}</button>`).join('')}</div></li>`; }).join('')}</ul>
${lovedOf(L).length > 1 ? `<p>好きなものに、出会っていなかったら。</p><div class="ifs"><div class="row">${lovedOf(L).map(it => `<button type="button" data-drop="${esc(it.id)}" aria-pressed="false">「${esc(it.t)}」がなかったら</button>`).join('')}</div></div>` : ''}<div id="cmp"></div></section>
<section class="sec"><h3>未来の波</h3><p>つながりは人との行き来、てごたえは手を動かした実感、こころの余白はなにもしない時間のゆたかさ。0から100で動きます。</p><div class="waves" id="waves"></div></section>
${sim.asleep.length ? `<section class="sec"><h3>まだ芽のままのこと</h3><p>${sim.END}歳までには咲かなかったもの。別の未来では、咲いているかもしれません。</p><ul class="sleep">${sim.asleep.map(a => `<li>${a.label ? `${a.age}歳${quote(a.label)}` : esc(a.like)}</li>`).join('')}</ul></section>` : ''}
<section class="sec"><details><summary>年表でぜんぶ読む</summary><table><tbody>${sim.years.filter(y => y.events.length || y.picks.length || y.notes.length).map(y => `<tr><td>${y.age}歳</td><td>${[...y.picks.map(p => p.kind === 'item' ? `「${esc(p.label)}」が好きだった${p.why ? `。${esc(p.why)}` : ''}` : `${quote(p.label)}を選んだ`), ...y.events.map(e => esc(e.text)), ...y.notes].join('<br>')}</td></tr>`).join('')}</tbody></table></details>
<details><summary>未来の波を数字で見る</summary><table class="num"><thead><tr><th>年齢</th>${Object.values(METERS).map(m => `<th>${m.name}</th>`).join('')}</tr></thead><tbody>${sim.years.filter(y => y.age === sim.A || y.age === sim.END || (y.age > sim.A && y.age % 5 === 0)).map(y => `<tr><td>${y.age}歳</td>${Object.keys(METERS).map(k => `<td>${Math.round(y.meters[k])}</td>`).join('')}</tr>`).join('')}</tbody></table></details>
<p class="small">占いや予測ではなく、あそびです。天文現象と「何日目」の日付は計算どおり、催しは予定です。</p></section>`);
  discTo({ sim, view: sim.END, upto: sim.END }, 1200); place(sim.END, coatOf(sim, sim.END));
  waves();
  const f = sim.years.find(y => y.events.some(e => e.type === 'past' || e.type === 'item')) || sim.years[sim.A];
  scrub(f.age, true);
  $('#at').oninput = e => { stop(); scrub(+e.target.value); };
  $('#prev').onclick = () => { stop(); scrub([...marks].reverse().find(a => a < cur) ?? marks[marks.length - 1]); };
  $('#next').onclick = () => { stop(); scrub(marks.find(a => a > cur) ?? marks[0]); };
  $('#play').onclick = () => playing ? stop() : play();
  $('#copy').onclick = async () => {
    const top = sim.years.flatMap(y => y.events.filter(e => e.from && e.type !== 'kid').map(e => `${y.age}歳: ${e.text}（${e.type === 'item' ? `「${e.from.label}」が好きだったこと` : `${e.from.age}歳の${quote(e.from.label)}`}から）`)).slice(0, 3);
    const text = `わたしの未来の名前は「${sim.name}」\n${L.root ? `好きの根っこは「${L.root.title}」\n` : ''}\n${top.join('\n')}\n\nもしも年輪`;
    try { await navigator.clipboard.writeText(text); $('#msg').textContent = 'コピーしました。生年月日は入っていません。'; } catch { $('#msg').textContent = 'コピーできませんでした。ブラウザの設定で、クリップボードが使えない状態です。'; }
  };
  $('#again').onclick = () => { Lab.reset(); S.life = null; S.order = null; go('title'); };
  if ($('#root')) rootDraw(S.auto); S.auto = false;
  if ($('#ncopy')) $('#ncopy').onclick = copyNotes;
  $('#img').hidden = !dl; $('#img').onclick = saveImage;
  $$('.ifs button').forEach(b => { b.onclick = () => {
    if (b.dataset.drop) { const it = L.items.find(x => x.id === b.dataset.drop); return what(dropItem(L, it.id), `もしも「${esc(it.t)}」に出会っていなかったら`, b); }
    const i = +b.dataset.i, c = +b.dataset.c, p = L.past[i], sc = pastScene(p.id); what(altLife(L, i, c), `${p.age}歳、${sc[4]}。もしも${quote(sc[6][c][0])}だったら`, b);
  }; });
  cv.style.cursor = 'pointer';
}
cv.onclick = e => {
  if (S.step !== 'end' || playing) return;
  const r = cv.getBoundingClientRect(), d = Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2);
  let a = 0; while (a < sim.END && radius(a) < d) a++; if (d < size * .48) { scrub(a); pluck(PITCH[sim.years[a].dom]); }
};

function scrub(a, quiet) {
  cur = a; const y = sim.years[a], at = $('#at'); if (!at) return;
  view.hi = a; if (!quiet) { cancelAnimationFrame(anim); view.view = view.upto = sim.END; paint(); }
  hud(a, y.year); at.value = a; at.style.setProperty('--now', a / sim.END * 100 + '%'); at.setAttribute('aria-valuetext', `${a}歳`);
  const list = [...y.picks.map(p => `<li><b>${a}歳<small>${y.year}年</small></b><div><p>${p.kind === 'item' ? `「${esc(p.label)}」が好き。` : `${quote(p.label)}を選んだ。`}</p><p class="why"><span class="dot" style="--t:${TRAITS[p.trait].c}"></span><span>${p.why ? esc(p.why) : `「${TRAITS[p.trait].name}」の節ができた年`}</span></p></div></li>`), ...y.events.map(e => eventHtml(y, e))];
  if (y.notes.length || (!y.future && WORLD[y.year] && !list.length)) list.push(`<li><b>${a}歳<small>${y.year}年</small></b><p>${y.notes.length ? y.notes.join('。') : WORLD[y.year]}。</p></li>`);
  $('#card').innerHTML = (list.join('') || `<li><b>${a}歳<small>${y.year}年</small></b><div><p>書きとめるほどのことは、なかった年。</p><p class="why"><span class="dot" style="--t:${TRAITS[y.dom].c}"></span><span>年輪には「${TRAITS[y.dom].name}」の色</span></p></div></li>`).replaceAll('animation:rise .5s 0s both', '');
  cross();
}

// 未来の波（小さな折れ線3枚。目盛りは共通で0〜100）
function waves() {
  const box = $('#waves'); if (!box) return;
  box.innerHTML = (alt ? '<p class="key"><span><i></i>もとの未来</span><span><i class="d"></i>もしもの未来</span></p>' : '') + Object.keys(METERS).map(k => `<figure data-k="${k}"><figcaption><b>${METERS[k].name}</b><span></span></figcaption><svg role="img" aria-label="${METERS[k].name}の移りかわり"></svg></figure>`).join('');
  $$('#waves svg').forEach(s => {
    const k = s.parentNode.dataset.k, w = s.clientWidth, h = 92, x = a => 4 + (w - 8) * (a - sim.A) / (sim.END - sim.A), y = v => 70 - v * .64;
    s.setAttribute('viewBox', `0 0 ${w} ${h}`);
    const path = q => 'M' + q.years.slice(sim.A).map(v => `${x(v.age).toFixed(1)} ${y(v.meters[k]).toFixed(1)}`).join('L');
    s.innerHTML = `<path d="M0 ${y(0)}H${w}M0 ${y(50)}H${w}M0 ${y(100)}H${w}" stroke="#efe3ea"/><path d="${path(sim)}" fill="none" stroke="${METERS[k].c}" stroke-width="2.5" stroke-linejoin="round"/>${alt ? `<path d="${path(alt.sim)}" fill="none" stroke="#2b1630" stroke-width="2" stroke-dasharray="5 4" stroke-linejoin="round"/>` : ''}<g class="x"><path d="M0 4V${y(0)}" stroke="#2b1630"/><circle r="5" fill="${METERS[k].c}" stroke="#fff" stroke-width="2"/></g><text x="2" y="88">${sim.A}歳（いま）</text><text x="${w - 2}" y="88" text-anchor="end">${sim.END}歳</text>`;
    s._x = x; s._y = y;
    const mv = e => { const r = s.getBoundingClientRect(), a = Math.round(sim.A + (e.clientX - r.left - 4) / (w - 8) * (sim.END - sim.A)); if (!playing) scrub(Math.max(sim.A, Math.min(sim.END, a))); };
    s.onpointermove = s.onpointerdown = mv;
  });
  cross();
}
function cross() {
  $$('#waves svg').forEach(s => {
    if (!s._x) return; const k = s.parentNode.dataset.k, a = Math.max(sim.A, cur), v = sim.years[a].meters[k], g = s.querySelector('.x');
    g.firstChild.setAttribute('transform', `translate(${s._x(a)} 0)`); g.lastChild.setAttribute('cx', s._x(a)); g.lastChild.setAttribute('cy', s._y(v));
    s.parentNode.querySelector('span').textContent = `${a}歳で ${Math.round(v)}${alt ? `、もしもなら ${Math.round(alt.sim.years[a].meters[k])}` : ''}`;
  });
}

// もしも: 過去の選択をひとつだけ変える
function what(life, head, btn) {
  stop(); const s2 = simulate(life), d = compare(sim, s2);
  alt = { life, sim: s2 };
  $$('.ifs button').forEach(b => b.setAttribute('aria-pressed', b === btn));
  const item = (e, t) => `<li><b>${t}</b><span>${esc(e.text)}</span></li>`;
  const mv = d.moved.sort((a, b) => Math.abs(b.age - b.was) - Math.abs(a.age - a.was)), big = mv.slice(0, 3);
  $('#cmp').innerHTML = `<h3>${head}</h3>
<div class="pair"><div><canvas width="440" height="440"></canvas><span>もとの未来</span><b>${nameHtml(sim)}</b></div><div><canvas width="440" height="440"></canvas><span>もしもの未来</span><b>${nameHtml(s2)}</b></div></div>
<p>${s2.name === sim.name ? '未来の名前は、変わらなかった。' : '未来の名前まで、変わった。'}これからの${sim.END - sim.A}年のうち、${d.colors}年ぶんの年輪の色がちがう。</p>
${d.gone.length ? `<div class="diff"><h3>起きなくなったこと</h3><ul>${d.gone.map(e => item(e, `${e.age}歳`)).join('')}</ul></div>` : ''}
${d.born.length ? `<div class="diff"><h3>新しく起きること</h3><ul>${d.born.map(e => item(e, `${e.age}歳`)).join('')}</ul></div>` : ''}
${big.length ? `<div class="diff"><h3>時期がずれたこと${mv.length > 3 ? `（${mv.length}件のうち、ずれの大きい3件）` : ''}</h3><ul>${big.map(e => item(e, `${e.was}→${e.age}歳`)).join('')}</ul></div>` : ''}
<p class="row"><button class="go" type="button" id="take">この未来にする</button><button class="line" type="button" id="keep">もとのままにする</button></p>`;
  const [x, y] = $$('#cmp canvas'); drawDisc(x, sim, { view: sim.END, upto: sim.END, css: 220, flat: true }); drawDisc(y, s2, { view: s2.END, upto: s2.END, css: 220, flat: true });
  sim.years.slice(sim.A).filter((_, n) => n % 9 === 0).forEach((v, n) => pluck(PITCH[s2.years[v.age].dom], .1, .8, n * .11));
  waves(); $('#cmp').scrollIntoView({ block: 'start', behavior: still.matches ? 'auto' : 'smooth' });
  $('#take').onclick = () => { S.life = life; go('end'); };
  $('#keep').onclick = () => { alt = null; $('#cmp').innerHTML = ''; btn.setAttribute('aria-pressed', false); waves(); btn.scrollIntoView({ block: 'center' }); btn.focus({ preventScroll: true }); };
}

// ---------- 年輪を鳴らす ----------
let playing = 0;
function arm(a) {
  const w = stage.clientWidth, h = stage.clientHeight, cx = w / 2, cy = h * .45, px = Math.min(w - 20, cx + size * .55), py = cy - size * .18, D = Math.hypot(px - cx, py - cy), R = D * .985, r = Math.max(D - R + 1, radius(a));
  const base = Math.atan2(cy - py, cx - px), f = Math.acos(Math.max(-1, Math.min(1, (R * R + D * D - r * r) / (2 * R * D)))), tx = px + Math.cos(base - f) * R, ty = py + Math.sin(base - f) * R;
  const s = $('#arm'); s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.style.opacity = 1;
  s.querySelector('path').setAttribute('d', `M${px} ${py}L${tx} ${ty}`); const [p, t] = [s.querySelector('.p'), s.querySelector('.t')]; p.setAttribute('cx', px); p.setAttribute('cy', py); t.setAttribute('cx', tx); t.setAttribute('cy', ty);
}
function play() {
  if (!sound) { sound = true; store.set('nenrin.sound', true); soundLabel(); }
  $('#play').textContent = '止める'; cancelAnimationFrame(anim); view.view = view.upto = sim.END; view.hi = -1; paint();
  const t0 = performance.now(), step = 135; let last = -1; playing = 1;
  const f = t => {
    if (!playing) return; const a = Math.floor((t - t0) / step);
    if (!still.matches) cv.style.transform = `rotate(${(t - t0) * .045 % 360}deg)`;
    if (a > last && a <= sim.END) {
      last = a; const y = sim.years[a], hi = (y.meters.link + y.meters.craft + y.meters.calm) / 3 > 50;
      const n = PITCH[y.dom] * (y.cloud ? .5 : 1); pluck(n, y.cloud ? .07 : .13, .8);
      if (y.events.length && !y.cloud) { pluck(n * 2, .1, 1.4, .03); pluck(n * 1.5, .08, 1.4, .06); }
      if (a % 8 === 0) pluck([98, 146.83, 110, 130.81][a / 8 % 4] * (hi ? 2 : 1), hi ? .13 : .2, 1.8);
      if (a % 10 === 0) place(a, coatOf(sim, a));
      arm(a); scrub(a, true);
    }
    if (a > sim.END + 6) return stop();
    playing = requestAnimationFrame(f);
  };
  playing = requestAnimationFrame(f);
}
function stop() {
  if (!playing) return; cancelAnimationFrame(playing); playing = 0; cv.style.transform = ''; $('#arm').style.opacity = 0;
  if ($('#play')) $('#play').textContent = '年輪を鳴らす'; if (S.step === 'end') { paint(); place(sim.END, coatOf(sim, sim.END)); }
}

// ---------- 画像を保存 ----------
async function saveImage() {
  const c = document.createElement('canvas'), d = document.createElement('canvas'); c.width = 1080; c.height = 1350; d.width = d.height = 940;
  const g = c.getContext('2d'), s = g.createLinearGradient(0, 0, 0, 1000); s.addColorStop(0, '#ffc861'); s.addColorStop(1, '#ffe9b8'); g.fillStyle = s; g.fillRect(0, 0, 1080, 1350);
  g.fillStyle = '#ffb09c'; g.beginPath(); g.moveTo(0, 860); g.quadraticCurveTo(300, 700, 620, 830); g.quadraticCurveTo(860, 900, 1080, 780); g.lineTo(1080, 1350); g.lineTo(0, 1350); g.fill();
  drawDisc(d, sim, { view: sim.END, upto: sim.END, css: 470 }); g.drawImage(d, 70, 40);
  g.fillStyle = '#5a1f45'; g.beginPath(); g.moveTo(0, 1010); g.quadraticCurveTo(320, 940, 640, 1000); g.quadraticCurveTo(880, 1040, 1080, 980); g.lineTo(1080, 1350); g.lineTo(0, 1350); g.fill();
  g.textAlign = 'center'; g.fillStyle = '#f3c3c6'; g.font = "700 34px 'Zen Maru Gothic',sans-serif"; g.fillText('わたしの未来の名前', 540, 1108);
  let z = 78; g.fillStyle = '#fff3ea'; do { g.font = `700 ${z}px 'Kaisei Decol',serif`; z -= 3; } while (g.measureText(sim.name).width > 960); g.fillText(sim.name, 540, 1205);
  g.fillStyle = '#f3c3c6'; g.font = "700 30px 'Zen Maru Gothic',sans-serif"; g.fillText('もしも年輪', 540, 1290);
  const blob = await new Promise(r => c.toBlob(r, 'image/png'));
  try { await dl.save({ filename: 'moshimo-nenrin.png', data: blob }); $('#msg').textContent = '画像を保存しました。生年月日は入っていません。'; } catch { $('#msg').textContent = '画像は保存されませんでした。'; }
}
(async () => {
  if (window.claude?.use) { try { dl = await window.claude.use('downloads'); } catch { dl = null; } }
  else if (location.protocol === 'file:' || location.hostname === 'localhost') dl = { save: async ({ filename, data }) => { const a = document.createElement('a'); a.href = URL.createObjectURL(data); a.download = filename; a.click(); } };
  if ($('#img')) $('#img').hidden = !dl;
})();

// ---------- はじまり ----------
layout();
const start = d => { if (d && d.S && d.S.step !== 'title' && okLife(d.S.life)) S = revive(d.S); render(); };
Lab.ready();
const hot = window.claude?.hot; hot?.snapshot?.(() => ({ S }));
if (hot?.ready) hot.ready(start); else start(hot?.data);
document.fonts?.ready.then(() => { if (S.step === 'end') waves(); });
}
