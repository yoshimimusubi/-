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
      && l.likes.every(k => k === 'custom' ? l.custom : LIKES[k]));
  } catch { return false; }
}
function save() { store.set('nenrin.now', S.step === 'title' ? null : S); }
function go(step) { stop(); S.step = step; alt = null; save(); render(); }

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
  const w = stage.clientWidth, h = stage.clientHeight, wide = innerWidth >= 900, fh = h * (wide ? .2 : .24);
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
function hud(age, year) { $('#age').textContent = age == null ? '' : `${age}歳`; $('#year').textContent = year ? `${year}年` : ''; }
const coatOf = (sim, age) => TRAITS[Object.keys(sim.years[age].share).sort((a, b) => sim.years[age].share[b] - sim.years[age].share[a])[0]].c;
addEventListener('resize', () => { clearTimeout(layout.t); layout.t = setTimeout(() => { layout(); if (S.step === 'end') waves(); }, 120); });

// ---------- 画面 ----------
function show(sky, html) {
  document.body.dataset.sky = sky; busy = false;
  panel.className = ''; panel.innerHTML = html; void panel.offsetWidth; panel.className = 'in';
  scrollTo(0, 0);
}
const focusHead = () => { const h = panel.querySelector('h1,h2'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } };
let first = true;
function render() {
  cv.style.transform = ''; $('#arm').style.opacity = 0; cv.style.cursor = '';
  ({ title, birth, past, likes, future, run, end })[S.step]();
  if (!first) focusHead(); first = false;
}

function title() {
  const now = today(), saved = store.get('nenrin.now', null), shelf = store.get('nenrin.shelf', []).filter(okLife);
  show('dawn', `<h1>もしも年輪</h1>
<p>生まれた日から今日までの、おぼえている小さな選択と好きなこと。それだけで年輪が一年ずつ育ち、100歳までの未来が見えてきます。</p>
<form id="f"><fieldset class="date"><legend>生まれた日</legend>
<select id="by" aria-label="年"><option value="">年</option>${Array.from({ length: now.y - 1909 }, (_, i) => `<option>${now.y - i}</option>`).join('')}</select>
<select id="bm" aria-label="月"><option value="">月</option>${Array.from({ length: 12 }, (_, i) => `<option>${i + 1}</option>`).join('')}</select>
<select id="bd" aria-label="日"></select></fieldset>
<p class="err" id="err" role="alert"></p>
<p class="row" style="margin-top:18px"><button class="go">年輪を育てる</button>${saved && saved.step !== 'title' && okLife(saved.life) ? '<button class="line" type="button" id="resume">つづきから</button>' : ''}</p></form>
<p class="small">5分ほどで遊べます。占いや予測ではなく、あそびです。選んだ内容は、このブラウザのなかにだけ残ります。</p>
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
    S.life = { birth: b, now: n, round: same.length ? Math.max(...same.map(l => l.round)) + 1 : 0, past: [], likes: [], custom: '', future: [] };
    pluck(PITCH.sh); pluck(PITCH.yo, .12, 1.2, .12); go('birth');
  };
  if ($('#resume')) $('#resume').onclick = () => { S = saved; render(); };
  $$('.shelf button').forEach(b => { const l = shelf[b.dataset.i], s = simulate(l); drawDisc(b.firstChild, s, { view: s.END, upto: s.END, css: 140, flat: true }); b.lastChild.textContent = s.name; b.onclick = () => { S.life = l; go('end'); }; });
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
<p>${A ? `ここから今日までの${A}年を、小さな選択でたどります。正しくおぼえていなくても大丈夫。` : 'まだ、はじまったばかり。想像で答えて大丈夫。'}</p>
<p class="row"><button class="go" id="ok">今日までをたどる</button><button class="line" id="back">日付をなおす</button></p>`);
  hud(0, b.y); place(0, TRAITS.hi.c); discTo({ sim: simulate({ ...S.life, past: [], likes: [], future: [] }), view: 8, upto: 0 });
  $('#ok').onclick = () => go('past'); $('#back').onclick = () => go('title');
}

const optHtml = cs => `<div class="opts">${cs.map((c, i) => `<button type="button" data-c="${i}"><span>${c[0]}</span></button>`).join('')}</div>`;
function picked(i, choice, wind) {
  const t = Object.keys(choice[1]).sort((a, b) => choice[1][b] - choice[1][a])[0], b = $(`.opts [data-c="${i}"]`);
  $('.opts').classList.add('done'); b.classList.add('on'); b.style.setProperty('--t', TRAITS[t].c); b.style.setProperty('--tc', t === 'hi' || t === 'te' ? '#2b1630' : '#fff');
  b.insertAdjacentHTML('beforeend', `<em>${wind ? '風が選んだ・' : ''}${TRAITS[t].name}</em>`);
  pluck(PITCH[t], .2, 1.1); return t;
}

function past() {
  const L = S.life, plan = planPast(L), i = L.past.length;
  if (i >= plan.length) return go('likes');
  const { id, age } = plan[i], s = pastScene(id), y = L.birth.y + age;
  show('day', `<div class="count"><div class="bar"><i style="width:${i / plan.length * 100}%"></i></div><span>${i + 1} / ${plan.length}</span></div>
<div class="ask"><div class="pic">${art(s[3])}</div><div><p>${age}歳、${s[4]}</p><h2>${s[5]}</h2></div></div>
${optHtml(s[6])}
<p class="row"><button class="line" id="wind">おぼえていない（風にまかせる）</button><button class="line" id="back">ひとつ戻る</button></p>
${WORLD[y] ? `<p class="world">${y}年は、${WORLD[y]}。</p>` : ''}`);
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
  $('#back').onclick = () => { if (busy) return; if (i) { L.past.pop(); go('past'); } else go('birth'); };
}

function likes() {
  const L = S.life, A = ageOn(L.birth, L.now), sim = simulate({ ...L, likes: [], future: [] });
  show('dusk', `<h2>好きなことを、3つまで</h2>
<p>いま好きでも、むかし好きでも。選んだものは、これからの年輪のなかで芽を出します。</p>
<div class="chips" id="chips"></div>
<form class="word" id="wf"><input type="text" id="word" maxlength="10" placeholder="ほかの好きなこと" aria-label="ほかの好きなこと" autocomplete="off"><button class="line">加える</button></form>
<p class="err" id="err" role="status"></p>
<p class="row"><button class="go" id="ok"></button><button class="line" id="back">ひとつ戻る</button></p>`);
  hud(A, L.now.y); place(A, coatOf(sim, A)); discTo({ sim, view: A + Math.max(3, A * .12), upto: A });
  const draw = () => {
    const ids = Object.keys(LIKES); if (L.custom) ids.push('custom');
    $('#chips').innerHTML = ids.map(k => { const l = likeOf(k, L); return `<button type="button" data-k="${k}" aria-pressed="${L.likes.includes(k)}">${art(l[1])}<span>${esc(l[0])}</span></button>`; }).join('');
    $('#ok').textContent = L.likes.length ? '未来へすすむ' : 'ひとつ選んでください'; $('#ok').disabled = !L.likes.length; save();
  };
  const full = () => { $('#err').textContent = '3つまでです。どれかをはずすと、選びなおせます。'; };
  $('#chips').onclick = e => {
    const b = e.target.closest('button'); if (!b) return; const k = b.dataset.k; $('#err').textContent = '';
    if (L.likes.includes(k)) { L.likes = L.likes.filter(x => x !== k); if (k === 'custom') L.custom = ''; } else if (L.likes.length >= 3) return full(); else { L.likes.push(k); pluck(PITCH[likeOf(k, L)[3][0]]); }
    draw(); const n = $(`[data-k="${k}"]`); if (n) n.focus({ preventScroll: true });
  };
  $('#wf').onsubmit = e => { e.preventDefault(); const v = $('#word').value.trim(); if (!v) return $('#word').focus(); if (!L.likes.includes('custom')) { if (L.likes.length >= 3) return full(); L.likes.push('custom'); } L.custom = v; $('#word').value = ''; $('#err').textContent = ''; pluck(PITCH.yo); draw(); };
  $('#ok').onclick = () => { L.future = []; go('future'); };
  $('#back').onclick = () => { L.past.pop(); go(L.past.length || planPast(L).length ? 'past' : 'birth'); };
  draw();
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
  $('#back').onclick = () => { if (busy) return; if (i) { go('run'); } else go('likes'); };
}

function eventHtml(y, e, d = 0) {
  const why = e.from ? `${e.from.age}歳、${e.from.when}の${quote(e.from.label)}から` : e.type === 'like' ? `好きなこと「${esc(e.like)}」${['が芽を出した', 'の枝がのびた', 'に実がなった'][e.stage]}` : e.type === 'cloud' ? `向かい風の年。${e.more}` : '';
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
  $('#ok').onclick = () => go(last ? 'end' : 'future');
  $('#back').onclick = () => { L.future.pop(); go('future'); };
}

// ---------- 結果 ----------
let sim = null, cur = 0, marks = [];
function end() {
  const L = S.life; sim = simulate(L); marks = sim.years.filter(y => y.events.length || y.picks.length).map(y => y.age);
  const shelf = store.get('nenrin.shelf', []).filter(okLife), same = l => utc(l.birth) === utc(L.birth) && l.round === L.round;
  store.set('nenrin.shelf', [L, ...shelf.filter(l => !same(l))].slice(0, 8));
  const tr = Object.keys(TRAITS).sort((a, b) => sim.share[b] - sim.share[a]);
  show('morning', `<h2 class="name"><small>あなたの未来の名前</small>${nameHtml(sim)}</h2>
<p>${esc(sim.desc[0])}</p><p>${esc(sim.desc[1])}</p>
<ul class="key" aria-label="年輪の色">${tr.map(k => `<li><span class="dot" style="--t:${TRAITS[k].c}"></span> ${TRAITS[k].name} ${Math.round(sim.share[k] * 100)}%</li>`).join('')}</ul>
<p class="row"><button class="go" id="play">年輪を鳴らす</button><button class="line" id="img" hidden>画像を保存</button><button class="line" id="copy">結果をコピー</button><button class="line" id="again">はじめから</button></p><p class="small" id="msg" role="status"></p>
<section class="sec"><h3>年輪をたどる</h3><div class="scrub"><button type="button" id="prev" aria-label="前のできごと">◀</button><input type="range" id="at" min="0" max="${sim.END}" aria-label="年齢"><button type="button" id="next" aria-label="次のできごと">▶</button></div><ol class="log" id="card" aria-live="polite"></ol></section>
<section class="sec"><h3>もしも、あの日ちがうほうを選んでいたら</h3><p>変えるのは、ひとつだけ。運も、これからの選択も同じまま、未来を計算しなおします。</p>
<ul class="ifs">${L.past.map((p, i) => { const s = pastScene(p.id); return `<li><p><small>${p.age}歳、${s[4]}。${s[5]}</small>${s[6][p.c][0]}${p.wind ? '（風が選んだ）' : ''}</p><div class="row">${s[6].map((c, j) => j === p.c ? '' : `<button type="button" data-i="${i}" data-c="${j}" aria-pressed="false">もしも${quote(c[0])}</button>`).join('')}</div></li>`; }).join('')}</ul><div id="cmp"></div></section>
<section class="sec"><h3>未来の波</h3><p>つながりは人との行き来、てごたえは手を動かした実感、こころの余白はなにもしない時間のゆたかさ。0から100で動きます。</p><div class="waves" id="waves"></div></section>
${sim.asleep.length ? `<section class="sec"><h3>まだ芽のままのこと</h3><p>${sim.END}歳までには咲かなかったもの。別の未来では、咲いているかもしれません。</p><ul class="sleep">${sim.asleep.map(a => `<li>${a.label ? `${a.age}歳${quote(a.label)}` : esc(a.like)}</li>`).join('')}</ul></section>` : ''}
<section class="sec"><details><summary>年表でぜんぶ読む</summary><table><tbody>${sim.years.filter(y => y.events.length || y.picks.length || y.notes.length).map(y => `<tr><td>${y.age}歳</td><td>${[...y.picks.map(p => `${quote(p.label)}を選んだ`), ...y.events.map(e => esc(e.text)), ...y.notes].join('<br>')}</td></tr>`).join('')}</tbody></table></details>
<details><summary>未来の波を数字で見る</summary><table class="num"><thead><tr><th>年齢</th>${Object.values(METERS).map(m => `<th>${m.name}</th>`).join('')}</tr></thead><tbody>${sim.years.filter(y => y.age === sim.A || y.age === sim.END || (y.age > sim.A && y.age % 5 === 0)).map(y => `<tr><td>${y.age}歳</td>${Object.keys(METERS).map(k => `<td>${Math.round(y.meters[k])}</td>`).join('')}</tr>`).join('')}</tbody></table></details>
<p class="small">占いや予測ではなく、あそびです。天文現象と「何日目」の日付は計算どおり、催しは予定です。</p></section>`);
  discTo({ sim, view: sim.END, upto: sim.END }, 1200); place(sim.END, coatOf(sim, sim.END));
  waves();
  const f = sim.years.find(y => y.events.some(e => e.type === 'past')) || sim.years[sim.A];
  scrub(f.age, true);
  $('#at').oninput = e => { stop(); scrub(+e.target.value); };
  $('#prev').onclick = () => { stop(); scrub([...marks].reverse().find(a => a < cur) ?? marks[marks.length - 1]); };
  $('#next').onclick = () => { stop(); scrub(marks.find(a => a > cur) ?? marks[0]); };
  $('#play').onclick = () => playing ? stop() : play();
  $('#copy').onclick = async () => {
    const top = sim.years.flatMap(y => y.events.filter(e => e.from).map(e => `${y.age}歳: ${e.text}（${e.from.age}歳の${quote(e.from.label)}から）`)).slice(0, 3);
    const text = `わたしの未来の名前は「${sim.name}」\n\n${top.join('\n')}\n\nもしも年輪`;
    try { await navigator.clipboard.writeText(text); $('#msg').textContent = 'コピーしました。生年月日は入っていません。'; } catch { $('#msg').textContent = 'コピーできませんでした。ブラウザの設定で、クリップボードが使えない状態です。'; }
  };
  $('#again').onclick = () => { S.life = null; go('title'); };
  $('#img').hidden = !dl; $('#img').onclick = saveImage;
  $$('.ifs button').forEach(b => { b.onclick = () => what(+b.dataset.i, +b.dataset.c, b); });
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
  const list = [...y.picks.map(p => `<li><b>${a}歳<small>${y.year}年</small></b><div><p>${quote(p.label)}を選んだ。</p><p class="why"><span class="dot" style="--t:${TRAITS[p.trait].c}"></span><span>「${TRAITS[p.trait].name}」の節ができた年</span></p></div></li>`), ...y.events.map(e => eventHtml(y, e))];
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
function what(i, c, btn) {
  stop(); const L = S.life, life = altLife(L, i, c), s2 = simulate(life), d = compare(sim, s2), p = L.past[i], sc = pastScene(p.id);
  alt = { life, sim: s2 };
  $$('.ifs button').forEach(b => b.setAttribute('aria-pressed', b === btn));
  const item = (e, t) => `<li><b>${t}</b><span>${esc(e.text)}</span></li>`;
  const mv = d.moved.sort((a, b) => Math.abs(b.age - b.was) - Math.abs(a.age - a.was)), big = mv.slice(0, 3);
  $('#cmp').innerHTML = `<h3>${p.age}歳、${sc[4]}。もしも${quote(sc[6][c][0])}だったら</h3>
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
const start = d => { if (d && d.S && d.S.step !== 'title' && okLife(d.S.life)) S = d.S; render(); };
const hot = window.claude?.hot; hot?.snapshot?.(() => ({ S }));
if (hot?.ready) hot.ready(start); else start(hot?.data);
document.fonts?.ready.then(() => { if (S.step === 'end') waves(); });
}
