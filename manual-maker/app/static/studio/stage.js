// 画面のあちこちで動く小さなアニメ。ホームを歩く人、待っているあいだの場面、できたときのお祝い。絵は pen.js。
const Stage = (() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), live = new Set(), sin = Math.sin, abs = Math.abs, { seg, back, C } = PEN; let raf = 0, tick = -1;
  const paint = (s, now) => { const w = s.cv.clientWidth, h = s.cv.clientHeight; if (!w || !h) return; const d = Math.min(devicePixelRatio || 1, 2), W = Math.round(w * d), H = Math.round(h * d); if (s.cv.width !== W || s.cv.height !== H) { s.cv.width = W; s.cv.height = H; } const t = calm.matches ? s.still : Math.floor(Math.max(0, now - s.t0) / 1000 * 12) / 12; s.c.setTransform(d, 0, 0, d, 0, 0); s.c.clearRect(0, 0, w, h); PEN.begin(s.c, t); s.c.save(); s.draw(t, w, h, s.c); s.c.restore(); };
  function loop(now) { raf = 0; const k = Math.floor(now / 1000 * 12); if (k !== tick) { tick = k; for (const s of live) { if (!s.cv.isConnected) { s.stop(); continue; } if (s.seen) paint(s, now); } } go(); }
  const go = () => { if (!raf && live.size && !document.hidden && !calm.matches && [...live].some(s => s.seen)) raf = requestAnimationFrame(loop); };
  addEventListener('visibilitychange', go);
  /** canvas に、毎秒12枚で描きつづける。見えていないあいだは止まる */
  function mount(cv, draw, still = 2) {
    const s = { cv, c: cv.getContext('2d'), draw, still, t0: performance.now(), seen: true, stop() { live.delete(s); io.disconnect(); ro.disconnect(); } }, io = new IntersectionObserver(e => { s.seen = e[e.length - 1].isIntersecting; go(); }), ro = new ResizeObserver(() => paint(s, performance.now()));
    io.observe(cv); ro.observe(cv); live.add(s); go(); return s;
  }

  /* ---- ホームを歩く人たち。さわると、はねて返事をする ---- */
  const carry = n => ({ hl: [-42, -34, 1], hr: [42, -34, -1], hold: h => PEN.thing(n, 0, h - 46, .72) }), WALK = [['sato', 'tray'], ['nao', 'broom'], ['rin', 'cake'], ['gen', ''], ['mio', 'letter'], ['joe', 'drum'], ['haru', ''], ['ken', 'laptop']], SAY = ['どうぞ！', 'おまかせ！', 'お祝いだ！', 'いい天気！', 'お便りです', 'ドンドン！', 'おはよう！', '手、貸すよ！'];
  function parade(cv) {
    let last = -1; const gap = 138, speed = 40, hop = {}, place = (t, w) => { const n = Math.max(3, Math.ceil((w + 200) / gap)), span = n * gap; return Array.from({ length: n }, (_, i) => [i, ((i * gap + t * speed) % span) - 100]); };
    const s = mount(cv, (t, w, h, c) => {
      const y = h - 18, k = (h - 62) / 330; c.fillStyle = '#ffffff14'; c.fillRect(0, y, w, 40); c.save(); c.scale(.5, .5); PEN.ground(-40, w * 2 + 40, y * 2, 1, 2); c.restore();
      for (const [i, x] of place(t, w)) { const [who, th] = WALK[i % 8], e = t - (hop[i] ?? -9), on = e >= 0 && e < 1.4; PEN.man(who, x, y + 2, k, { ...(who === 'gen' ? { sit: 1, roll: 4 } : { walk: 2 }), dir: 1, look: .7, mood: on ? 'joy' : i % 3 ? 'smile' : 'open', hop: on && who !== 'gen' ? abs(sin(e * 4.5)) * 90 * (1 - e / 1.6) : 0, ...(on && !th ? { hl: [-96, -158], hr: [96, -158] } : th ? carry(th) : {}) }); if (who === 'gen') PEN.neko(x, y + 2 - 62 * k, k * .74, { paw: on }); if (on && i === last) PEN.word(UI.t(SAY[i % 8]), Math.max(60, Math.min(w - 60, x)), 18 + sin(t * 6) * 2, 24, { p: seg(e, 0, .35), hw: 7 }); }
    }, 6);
    cv.onpointerdown = e => { if (calm.matches) return; const t = (performance.now() - s.t0) / 1000, x = e.clientX - cv.getBoundingClientRect().left, near = place(t, cv.clientWidth).sort((a, b) => abs(a[1] - x) - abs(b[1] - x))[0]; if (near && abs(near[1] - x) < 80) hop[last = near[0]] = t; };
    PEN.ready(SAY.join('')); return s;
  }

  /* ---- 待っているあいだ。大きな紙に、手順を書いていく ---- */
  const desk = cv => mount(cv, (t, w, h, c) => {
    const k = Math.min(w / 640, h / 400); c.translate(w / 2, h / 2); c.scale(k, k); c.translate(-320, -200); const u = t % 7, row = Math.min(3, Math.floor(u / 1.4)), q = seg(u - row * 1.4, .15, 1.1); PEN.blob(330, 200, 205, '#eff6d9', 1); PEN.ground(20, 620, 372, 1, 4);
    PEN.at(372, 188, () => { PEN.ink(PEN.rr(-120, -160, 240, 316, 10), C.wht); for (let i = 0; i < 4; i++) { const y = -118 + i * 72, p = i < row ? 1 : i === row ? q : 0; if (p <= 0) continue; PEN.ink(PEN.el(-84, y, 19), [C.yel, C.pink, C.lime, C.per][i], { w: 4 }); PEN.drawn(p, () => { PEN.line(PEN.ln(-50, y - 8, 84, y - 8), 6); PEN.line(PEN.ln(-50, y + 14, 50, y + 14), 5, C.lime); }); if (i < row || u > 5.6) PEN.pop(-84, y, seg(u, (i + 1) * 1.4, (i + 1) * 1.4 + .3), () => PEN.line(PEN.ln(-9, 0, -2, 8, 11, -9), 5)); } }, 1, .02);
    const tx = 372 + (u < 5.6 ? -50 + 134 * q : 60), ty = 188 - 118 + row * 72, hx = tx - 34, hy = ty + 56; PEN.man(['nao', 'mio', 'rin', 'joe'][Math.floor(t / 7) % 4], 148, 368, .94, { look: 1, mood: u > 5.6 ? 'joy' : 'smile', hop: u > 5.6 ? abs(sin((u - 5.6) * 6)) * 30 : 0, hl: [-60, -6], hr: [84, -30 + (ty - 240) * .3, -1] });
    if (u < 5.7) PEN.at(hx, hy, () => PEN.edged(() => { PEN.ink(PEN.rr(-12, -20, 24, 104, 5), C.yel); PEN.ink(PEN.poly(-12, -20, 12, -20, 0, -48), C.skin); PEN.dot(0, -44, 4, C.blk); PEN.ink(PEN.rr(-12, 82, 24, 16, 5), C.pink); }), 1, .52 + sin(t * 12) * .06); PEN.edged(() => PEN.thing('cat', 560, 340, .72)); for (let i = 0; i < 3; i++) { const z = (t * .5 + i / 3) % 1; c.globalAlpha = sin(z * Math.PI); PEN.word('z', 530 + z * 30, 268 - z * 60, 24 + z * 16, { c: C.ink }); } c.globalAlpha = 1;
  }, 5.8);

  /* ---- できたとき。下から町の人がとび出す ---- */
  function cheer() {
    if (calm.matches || document.hidden) return; const old = document.querySelector('.cheer'); if (old) old.remove(); const cv = document.createElement('canvas'), pick = ['sato', 'nao', 'haru', 'rin', 'joe', 'mio', 'ken'].sort(() => Math.random() - .5).slice(0, 3); cv.className = 'cheer'; cv.setAttribute('aria-hidden', 'true');
    if ('popover' in cv) cv.popover = 'manual'; document.body.append(cv); try { cv.showPopover(); } catch { /* 上に出せない端末では、ふつうに重ねる */ }
    mount(cv, (t, w, h) => { if (t < 2.6) PEN.confetti(0, w, -30, h, t + .6, Math.min(40, w / 14)); pick.forEach((n, i) => { const e = t - i * .12, a = back(seg(e, 0, .4)) * (1 - seg(e, 2.3, 2.7)), k = Math.min(.5, h / 520); if (a > 0) PEN.man(n, w / 2 + (i - 1) * Math.min(150, w * .29), h + 30 + (1 - a) * 260, k * 1.2, { mood: 'joy', hop: abs(sin(e * 5)) * 60, hl: [-96, -158], hr: [96, -158] }); }); }); setTimeout(() => cv.remove(), 3000);
  }
  /** 耳をすます人。音声入力のあいだ、横で聞いている */
  const ear = cv => mount(cv, (t, w, h) => { const k = h / 200; PEN.man('mio', w * .65, h + 118 * k, k * .92, { look: -.8, tilt: -.08, nod: 1, mood: 'smile', awake: 1, hl: [-62, -150 + sin(t * 3) * 3] }); for (let i = 0; i < 3; i++) { const q = (t * .9 + i / 3) % 1, r = (12 + q * 34) * k; PEN.at(w * .02, h * .4, () => { PEN.ctx.globalAlpha *= sin(q * Math.PI); PEN.line(PEN.P().M(r * .7, -r).q(r * 1.5, 0, r * .7, r), 4, C.lime); }); } }, 1.4);
  /** 案内する人の顔や、歩いている姿 */
  const face = (cv, who) => { const d = 2, c = cv.getContext('2d'); cv.width = cv.height = 64 * d; c.scale(d, d); PEN.begin(c, 1); PEN.man(who, 32, 32 + 238 * .34 + 2, .34, { mood: 'open', awake: 1 }); };
  const walker = (cv, who) => mount(cv, (t, w, h) => { const k = (h - 14) / 340; PEN.man(who(), w / 2, h - 6, k, { walk: 2.4, dir: 1, look: .5, mood: 'open' }); });
  return { mount, parade, desk, cheer, ear, face, walker };
})();
