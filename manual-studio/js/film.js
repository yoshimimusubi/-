// 助け合いのアニメ（手描き）。黄緑の線が、人と町をつないでいく40秒。絵の部品は js/pen.js、切り紙のほうは js/cut.js。
const SKETCH = (() => {
  const DUR = 40, AT = [0, 5.5, 11, 23, 29.5, DUR], TR = .6, STILL = [4.7, 10.3, 12.9, 28.7, 38.4], CAP_AT = [4.7, 10.3, 12.9, 28.7, 33.6, 38.4];
  const { seg, io, back, mix, out, R, C, PALS } = PEN, blob = (...a) => PEN.blob(...a), sin = Math.sin, abs = Math.abs; let c, V, T, pal;
  const words = (s, ...a) => V.words && PEN.word(s, ...a); // 絵の中の小さな言葉。訳した手順書では出さない
  const paper = () => { c.fillStyle = pal.paper; c.fillRect(-50, -50, V.W + 100, V.H + 100); };
  const land = (y, p = 1, x0 = -40, x1 = V.W + 40) => { c.fillStyle = pal.wash; c.fillRect(x0, y, (x1 - x0) * p, V.H - y + 60); PEN.ground(x0, x1, y, p, Math.round(y)); };
  const up = (m = 1) => [m * 96, -158]; // 上げた手
  const bubble = (s, x, y, z, p) => { if (!V.words || p <= 0) return; const w = tw(s, `400 ${z}px ${PEN.font}`) + 64; PEN.pop(x, y, seg(p, 0, .3), () => PEN.edged(() => PEN.ink(PEN.P().M(-w / 2 + 30, -40).L(w / 2 - 30, -40).q(w / 2, -40, w / 2, 0).q(w / 2, 40, w / 2 - 30, 40).L(24, 40).L(8, 70).L(-14, 40).L(-w / 2 + 30, 40).q(-w / 2, 40, -w / 2, 0).q(-w / 2, -40, -w / 2 + 30, -40).z(), C.wht, { w: 5 }))); PEN.word(s, x, y, z, { p: seg(p, .2, 1), halo: 0 }); };

  const S1 = t => { // 猫の手も借りたい施設。そこへ、ほんとうに猫が来る
    const v = V.v, y = v ? 1420 : 700, s = v ? 1.1 : 1.04, hy = v ? 1010 : 700, hx = v ? 450 : 350; paper(); blob(v ? 450 : 420, v ? 800 : 400, v ? 400 : 330, pal.blob, 1); if (v) { land(hy, seg(t, 0, .6)); }
    PEN.sun(v ? 800 : 640, v ? 745 : 120, v ? .7 : .7, seg(t, .3, 1)); PEN.cloud(v ? 110 + sin(T * .4) * 20 : 130 + sin(T * .4) * 24, v ? 770 : 150, .8, seg(t, .2, .9));
    if (!v) land(y, seg(t, 0, .6)); PEN.tree(v ? 120 : 90, hy, v ? .95 : .85, seg(t, .1, .8), 0); PEN.tree(v ? 790 : 620, hy, v ? .85 : .8, seg(t, .3, 1), 1);
    PEN.home(hx, hy, v ? 400 : 370, v ? 200 : 210, { k: 3, n: 4, rows: 2, sign: 1, rh: 120, p: seg(t, .05, 1), col: '#fff7e6' }); if (v) land(y, seg(t, .1, .7));
    const g = v ? [548, 762] : [1222, 1428], a = seg(t, .5, 1); if (a > 0) { PEN.man('haru', g[0], y + (1 - back(a)) * 60, s * back(a), { mood: t > 2.4 ? 'open' : 'smile', look: -.8, awake: 1, hl: t > 2.4 ? [-66, -86 + sin(T * 7) * 8] : null }); PEN.man('gen', g[1], y + (1 - back(a)) * 60, s * back(a), { sit: 1, look: -1 }); }
    const u = seg(t, .9, 2.5), x = v ? mix(-140, 205, u) : mix(330, 810, u), w = sin(T * 13) * 5, run = u > 0 && u < 1; // お皿を山ほど抱えて走ってくる
    if (u > 0) PEN.man('sato', x, y, s, { walk: run ? 5 : 0, run, dir: 1, look: run ? 1 : .2, mood: 'worry', sweat: 1, tilt: run ? .08 : sin(T * 6) * .05, lean: run ? .06 : 0, hl: [-34, -8, 1], hr: [34, -8, -1], hold: h => { for (let i = 0; i < 6; i++) PEN.ink(PEN.el(w * i * .5 * (run ? 1 : .55), h - 12 - i * 16, 44, 11), ['#fffef8', '#bfe4d2', '#fffef8', '#ffacce', '#fffef8', '#fbc244'][i], { w: 5 }); } });
    const rs = v ? [[165, 520, 'tray', '配膳'], [450, 490, 'broom', 'そうじ'], [735, 520, 'guitar', '歌の会']] : [[1000, 190, 'tray', '配膳'], [1230, 150, 'broom', 'そうじ'], [1460, 190, 'guitar', '歌の会']];
    rs.forEach(([X, Y, n, l], i) => PEN.ring(X, Y, 112, seg(t, 2.1 + i * .3, 3 + i * .3), () => PEN.thing(n, 0, 0), V.words && l)); bubble('あと1人いたら…', v ? 250 : 700, v ? 975 : 262, v ? 42 : 40, seg(t, 2.6, 3.5));
    const n = seg(t, 3.1, 3.5), nx = v ? 378 : 1006, e = t - 3.5; if (n > 0) { PEN.neko(nx, y + 6, s * (v ? .92 : 1) * back(n), { paw: t > 3.45, hop: e > 0 && e < 1.05 ? abs(sin(e * 6)) * 22 : 0 }); PEN.spark(nx + 40, y - 120, 70, seg(t, 3.5, 4)); if (e > 0) words('にゃ？', nx + (v ? -6 : 0), y - (v ? 208 : 214) + sin(T * 4) * 4, 46, { p: seg(t, 3.5, 3.9), c: '#e4552f' }); }
  };

  const YES = ['いいよ！', 'はい！', '行くよ！', 'よし！']; // 右の列は、画面からはみ出さない3文字まで
  const S2 = t => { // この手でよければ。暮らしの中の、すきま時間
    const v = V.v; paper(); const P4 = [['nao', 'sunup', '朝の1時間'], ['mio', 'bento', '昼休み'], ['rin', 'bag', '放課後'], ['joe', 'sofa', '日曜だけ']]; if (!v) { blob(800, 420, 620, pal.blob, 4); land(700); } else for (const y of [890, 1450]) { blob(450, y - 240, 340, pal.blob, y); land(y); if (y === 890) { c.fillStyle = pal.paper; c.fillRect(-50, 960, 1000, 700); } }
    P4.forEach(([who, th, l], i) => {
      const x = v ? [245, 655][i % 2] : 200 + i * 380, y = v ? [890, 1450][i >> 1] : 700, a = seg(t, .1 + i * .16, .6 + i * .16), h = 2.1 + i * .42, b = seg(t, h, h + .3), hop = b > 0 ? abs(sin((t - h) * 5.2)) * (t - h < 1.21 ? 46 : 0) : 0;
      PEN.ring(x, y - (v ? 428 : 468), v ? 104 : 116, seg(t, .3 + i * .2, 1.2 + i * .2), () => PEN.thing(th, 0, 0), V.words && l);
      if (a > 0) PEN.man(who, x, y, back(a) * (v ? .94 : 1.04), { hop, mood: b > 0 ? 'open' : 'smile', look: b > 0 ? 0 : sin(T * 1.4 + i) * .9, hr: b > 0 ? [mix(56, 98, b), mix(4, -160, back(b)), 1] : null, tilt: b > 0 ? .05 : 0 });
      PEN.spark(x + 104, y - 256, 66, seg(t, h + .1, h + .6)); if (b > 0) words(YES[i], x + (v ? 142 : 158), y - 318 + sin(T * 4 + i) * 5, 52, { p: seg(t, h + .05, h + .4), c: '#e4552f' });
    });
  };

  const RECS = [['レク', ['guitar', 'ギター'], ['cards', 'トランプ'], ['nail', 'ネイル'], ['pen', '絵手紙']], ['おしゃべり', ['cup', 'お茶出し'], ['talk', '聞き役'], ['walk', '散歩'], ['clock', '見守り']], ['イベント', ['cake', '誕生会'], ['lantern', '夏祭り'], ['drum', '太鼓'], ['camera', '写真係']], ['裏方', ['tray', '配膳'], ['wash', '洗い物'], ['broom', 'そうじ'], ['laptop', '事務']]];
  const pairs = [ // それぞれの場面のまんなか。u はその場面が始まってからの秒
    (u, x, y, s) => { PEN.man('nao', x - 118 * s, y, s, { look: 1, mood: 'smile', hr: [86, -56 + sin(T * 5) * 5], hl: [40, -26] }); PEN.man('haru', x + 118 * s, y, s, { look: -1, mood: 'joy', hl: [-86, -56 + sin(T * 5) * 5], hr: [-40, -26] }); PEN.edged(() => PEN.thing('crane', x, y - 168 * s, s * .95)); for (let i = 0; i < 3; i++) { const q = seg(u, .9 + i * .45, 2.7 + i * .45); if (q > 0 && q < 1) PEN.edged(() => PEN.thing('crane', x + (i - 1) * 250 * s * q, y - 200 * s - 330 * s * sin(q * 2.2), s * .5, (i - 1) * .3)); } },
    (u, x, y, s) => { const b = Math.floor(T * .9) % 2; PEN.man('gen', x - 122 * s, y, s, { sit: 1, look: 1, mood: b ? 'joy' : 'smile', nod: !b, hr: [48, -56 + sin(T * 3) * 4, -1], hl: b ? [-60, -90] : null }); PEN.man('mio', x + 118 * s, y, s, { look: -1, mood: b ? 'smile' : 'open', hl: b ? null : [-74, -70 + sin(T * 7) * 8] }); PEN.edged(() => PEN.thing('cup', x - 62 * s, y - 128 * s, s * .5)); const k = (T * .9) % 1; PEN.at(x + (b ? -40 : 40) * s, y - 330 * s - k * 40, () => { c.globalAlpha *= sin(k * Math.PI); PEN.ink(PEN.heartQ(0, 0, 26 * s), C.red); }); },
    (u, x, y, s) => { PEN.confetti(x - 420 * s, x + 420 * s, y - 620 * s, y, T, 26); PEN.man('rin', x - 128 * s, y, s, { hop: abs(sin(T * 5)) * 44, mood: 'joy', hat: '#fbc244', hl: up(-1), hr: up(1) }); const a = abs(sin(T * 7)) * 34, b = abs(Math.cos(T * 7)) * 34; PEN.man('joe', x + 128 * s, y, s, { hat: '#a5b5e0', mood: 'open', tilt: sin(T * 7) * .06, hl: [-46, -30 - a, 1], hr: [46, -30 - b, -1], hold: h => { PEN.ink(PEN.P().M(-46, h - 20).L(-40, h + 34).q(0, h + 48, 40, h + 34).L(46, h - 20).z(), C.red); PEN.ink(PEN.el(0, h - 20, 46, 14), C.cream); } }); },
    (u, x, y, s) => { const w = sin(T * 6) * 3; PEN.man('sato', x + 126 * s, y, s, { look: -1, mood: 'joy', hl: [-70, -130 + sin(T * 7) * 10], hr: [56, 0] }); PEN.man('ken', x - 122 * s, y, s, { walk: 2.4, dir: 1, look: .8, mood: 'open', hl: [-46, -30, 1], hr: [46, -30, -1], hold: h => { PEN.at(0, h - 44 + w, () => { PEN.ink(PEN.rr(-66, 0, 132, 16, 8), C.bro); PEN.thing('cup', -30, -30, .5); PEN.ink(PEN.rr(6, -28, 46, 28, 7), C.yel, { w: 5 }); }); } }); }];
  const S3 = t => { // それぞれの得意。四つの場面が、線の上を流れていく
    const v = V.v, y = v ? 1420 : 700, s = v ? 1.16 : 1, k0 = Math.min(3, Math.floor(t / 3)), pan = k0 < 3 ? io(seg(t - k0 * 3, 2.55, 3)) : 0; paper(); for (const k of [k0, k0 + 1]) if (k < 4 && k - k0 - pan < 1) blob(V.W / 2 + (k - k0 - pan) * V.W, y - (v ? 330 : 300), v ? 400 : 440, k % 2 ? pal.blob : pal.wash, k * 2); land(y);
    for (const k of [k0, k0 + 1]) {
      const d = k - k0 - pan; if (d >= 1 || k > 3) continue; const u = t - k * 3 + (k ? .3 : 0), [name, ...rs] = RECS[k], x = V.W / 2; c.save(); c.translate(d * V.W, 0);
      if (k === 2) { const q = PEN.P().M(-20, v ? 520 : 30).q(x, v ? 660 : 190, V.W + 20, v ? 520 : 30); PEN.line(q, 4); for (let i = 0; i < 12; i++) { const p = q.s[0][Math.floor((i + .5) / 12 * (q.s[0].length - 1))]; PEN.pop(p[0], p[1], seg(u, .1 + i * .03, .4 + i * .03), () => PEN.ink(PEN.poly(-20, 0, 20, 0, 0, 42), [C.yel, C.per, C.pink, C.lime][i % 4], { w: 4.5 }), 1, sin(T * 3 + i) * .14); } }
      const at4 = v ? [[150, 900], [310, 655], [590, 655], [750, 900]] : [[195, 500], [390, 262], [1210, 262], [1405, 500]]; rs.forEach(([n, l], i) => PEN.ring(...at4[i], v ? 112 : 118, seg(u, .3 + i * .14, 1.15 + i * .14), () => PEN.thing(n, 0, 0), V.words && l));
      const a = seg(u, .05, .45); PEN.at(x, y, () => pairs[k](u, 0, 0, s), [1, Math.max(.01, back(a))]);
      if (V.words) { const ty = v ? 470 : 108, z = v ? 80 : 82, w = tw(name, `400 ${z}px ${PEN.font}`); PEN.marker(x, ty + z * .34, w + 30, 26, seg(u, .3, .7)); PEN.word(name, x, ty, z, { p: seg(u, .1, .7) }); } c.restore();
    }
  };

  const coin = (x, y, r, a) => PEN.at(x, y, () => { PEN.ink(PEN.el(0, 0, r), C.yel); PEN.ink(PEN.el(0, 0, r * .62), null, { w: 4 }); PEN.line(PEN.ln(0, -r * .28, 0, r * .28), 5); }, [Math.max(.12, abs(Math.cos(a))), 1]);
  const S4 = t => { // お礼
    const v = V.v, y = v ? 1460 : 700, x = V.W / 2, ey = v ? 780 : 380, e = v ? 1.35 : 1.2, s = v ? .94 : 1.04; paper();
    c.save(); c.translate(x, ey); c.rotate(T * .12); c.fillStyle = pal.wash; for (let i = 0; i < 12; i++) { c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, 1300, i * Math.PI / 6, (i + .5) * Math.PI / 6); c.fill(); } c.restore(); blob(x, ey, v ? 380 : 330, pal.blob, 2); land(y);
    const op = seg(t, 1.5, 1.9), l = back(seg(t, 1.8, 2.4)), joy = t > 1.9, h = i => joy ? abs(sin(T * 4.6 + i * 1.3)) * 26 : 0;
    if (joy) PEN.confetti(v ? 40 : 200, V.W - (v ? 40 : 200), -40, y - 30, T, 34);
    const m = v ? [118, 325, 575, 782] : [165, 372, 1228, 1435]; [['sato', -1], ['haru', -1], ['nao', 1], ['rin', 1]].forEach(([w, d], i) => { const a = seg(t, i * .08, .4 + i * .08); if (a > 0) PEN.man(w, m[i], y, s * back(a), { look: -d * .9, hop: h(i), mood: joy ? 'joy' : 'smile', ...(joy ? { hl: up(-1), hr: up(1) } : d < 0 ? { hr: [82, -70] } : { hl: [-82, -70] }) }); });
    PEN.at(x, ey + sin(T * 2.4) * 8, () => PEN.keyed(300, () => PEN.drawn(seg(t, .15, .9), () => {
      const back1 = () => PEN.ink(PEN.rr(-170, -96, 340, 206, 12), '#f4dfae'); back1(); if (op > .5) PEN.ink(PEN.poly(-168, -94, 0, -94 - 130 * (op * 2 - 1), 168, -94), '#f7e8c2');
      if (l > 0 && op > .5) { [[-150, 20, 0], [148, 40, 1.4], [-96, 96, 2.2], [104, 108, 3]].forEach(([X, Y, k]) => { const q = back(seg(t, 2 + k * .1, 2.5 + k * .1)); if (q > 0) coin(X * q * 1.12, -60 - (Y + 60) * q + sin(T * 3 + k) * 6, 30 * Math.min(1, q), T * 2.2 + k); }); PEN.at(0, -30 - l * 118, () => { PEN.ink(PEN.rr(-82, -88, 164, 190, 8), C.wht); PEN.thing('heart', 0, -22, .78); }, 1, sin(T * 2) * .04); }
      PEN.ink(PEN.P().M(-170, -94).L(0, 26).L(170, -94).L(170, 98).q(170, 110, 158, 110).L(-158, 110).q(-170, 110, -170, 98).z(), C.cream); PEN.line(PEN.ln(-166, 106, -40, 0), 4); PEN.line(PEN.ln(166, 106, 40, 0), 4);
      if (op <= .5) { PEN.ink(PEN.poly(-168, -94, 0, 34 - op * 250, 168, -94), '#f7e8c2'); if (op < .1) PEN.at(0, 24, () => PEN.ink(PEN.heartQ(0, 0, 30), C.red)); }
    })), e); PEN.spark(x, ey - 60, 250 * e, seg(t, 1.6, 2.2), 14);
    if (V.badge) { const q = seg(t, 3, 3.22), z = v ? 78 : 74, f = `400 ${z}px ${PEN.font}`, w = Math.min(v ? 720 : 900, tw(V.badge, f)) + 90, by = v ? 1030 : 604; if (q > 0) { PEN.at(x + (q < 1 ? 0 : sin(t * 60) * 5 * (1 - seg(t, 3.22, 3.5))), by, () => { c.globalAlpha *= Math.min(1, q * 2); PEN.edged(() => PEN.ink(PEN.rr(-w / 2, -58, w, 116, 18), '#e4482f', { c: '#b5311d', w: 7 })); PEN.word(V.badge, 0, 2, z, { c: '#fff', halo: 0, max: w - 70 }); }, mix(2.4, 1, out(q)), -.045); PEN.spark(x, by, w * .52, seg(t, 3.2, 3.7), 16, '#e4482f'); } }
  };

  const HOMES = [[.08, 150, 130, 0, 2, 1, '#ffd9c7', C.red], [.235, 130, 190, 1, 2, 2, '#fff7e6', '#8fabbd'], [.395, 170, 120, 0, 2, 1, '#e3f0d0', '#fbc244'], [.56, 190, 150, 2, 3, 1, '#fff7e6', C.red], [.735, 130, 200, 3, 2, 2, '#ffe3ec', '#a5b5e0'], [.905, 160, 130, 0, 2, 1, '#fdf0c4', '#dc9562']];
  const S5 = t => { // まちのインフラ。線がのびて家をつなぎ、ハートが届いた家から明かりがつく
    const v = V.v, hy = v ? 940 : 500, s = v ? .98 : .86; paper(); blob(V.W * .3, hy - 150, v ? 300 : 380, pal.blob, 3); blob(V.W * .8, hy - 120, v ? 240 : 320, pal.wash, 5); const go = seg(t, .1, 2.4), hx = i => HOMES[i][0] * V.W; PEN.cloud(V.W * .06 + sin(T * .4) * 20, v ? 640 : 90, .7); PEN.cloud(V.W * .95 - sin(T * .4) * 20, v ? 600 : 100, .6);
    c.fillStyle = pal.wash; c.fillRect(-40, hy, V.W + 80, V.H); PEN.ground(-40, V.W + 40, hy, go, 5);
    const beat = t > 3.4 ? ((t - 3.4) * .42) % 1.25 : -1; HOMES.forEach(([, w, h, kind, n, rows, col, roof], i) => { const x = hx(i), p = seg(t, .1 + 2.1 * i / 6, .9 + 2.1 * i / 6), lit = t > 3.4 + (i + .6) / 6 / .42, near = beat >= 0 && abs(beat * 1.08 - HOMES[i][0]) < .06; PEN.home(x, hy - (near ? 12 : 0), w, h, { k: 20 + i, kind: ['', 'flat', '', 'dome'][kind], n, rows, sign: kind === 2, rh: kind === 2 ? 84 : 0, col, roof, p, lit, s }); });
    if (beat >= 0 && beat < 1) for (let i = 0; i < 3; i++) PEN.at((beat * 1.08 - i * .05) * V.W, hy - 6 - abs(sin(T * 8 + i)) * 26, () => PEN.edged(() => PEN.ink(PEN.heartQ(0, 0, 24 - i * 5), C.red, { w: 5 })));
    const sk = v ? [[135, 520, 'bolt', '電気'], [335, 470, 'drop', '水道'], [535, 520, 'road', '道路'], [755, 500, 'heart', '助け合い']] : [[430, 150, 'bolt', '電気'], [660, 115, 'drop', '水道'], [890, 150, 'road', '道路'], [1150, 130, 'heart', '助け合い']];
    sk.forEach(([X, Y, n, l], i) => { const H = i === 3, a = H ? seg(t, 3.1, 3.9) : seg(t, 1.2 + i * .45, 2 + i * .45); if (!a) return; const q = PEN.P().M(X, Y + (H ? 118 : 86)); q.q(X + (R(i) - .5) * 60, mix(Y, hy, .6), X + (i - 1.5) * 26, hy); PEN.drawn(a, () => PEN.line(q, 6, H ? '#ff9f97' : C.lime)); PEN.ring(X, Y, H ? (v ? 124 : 118) * (1 + abs(sin(T * 4)) * .04) : v ? 90 : 88, a, () => PEN.thing(n, 0, 0, H ? 1.05 : 1), V.words && l, H ? { c: C.red, bg: '#fff3ee' } : {}); if (H) PEN.spark(X, Y, 190, seg(t, 3.7, 4.3), 14); });
    const who = ['rin', 'joe', 'sato', 'gen', 'haru', 'nao', 'mio', 'ken'], pz = v ? .86 : .76, u = t - 2.4, stop = u > 2.9; if (u > 0) { if (stop) PEN.confetti(0, V.W, -40, V.H * .8, T, 44); [0, 1, 2, 3, 4, 5, 6, 7].forEach(i => { const X = v ? 120 + (i % 4) * 220 : 128 + i * 192, Y = v ? (i < 4 ? 1222 : 1510) : 722, x = X - (V.W + 260) * (1 - seg(u, 0, 2.7) * (2 - seg(u, 0, 2.7))), w = who[i], up1 = stop && u > 2.9 + i * .05, moving = u < 2.7; PEN.man(w, x, Y, pz, { sit: w === 'gen', roll: moving ? 5 : 0, walk: moving && w !== 'gen' ? 3.2 : 0, dir: 1, look: moving ? .9 : 0, mood: up1 ? 'joy' : 'open', hop: up1 && w !== 'gen' ? abs(sin(T * 5 + i * .8)) * 34 : 0, ...(up1 ? { hl: up(-1), hr: up(1) } : {}) }); if (w === 'gen') PEN.neko(x, Y - 62 * pz, pz * .74, { paw: up1, hop: up1 ? abs(sin(T * 5)) * 16 : 0 }); }); } // 猫は、ひざの上
  };
  const SC = [S1, S2, S3, S4, S5], IRIS = [[.5, .5], [.5, .55], [.5, .5], [.5, .45], [.5, .4]];

  /** 手書きの言葉と、下に引く蛍光ペンの線。横長は下、縦長は上に置く */
  function say(text, t, end, small) {
    if (!text || t < 0 || end && t > end) return; const v = V.v, max = v ? 800 : 1420; let z = v ? 84 : 82, L; for (; z >= 34; z -= 2) { const f = `400 ${z}px ${PEN.font}`; for (const n of v ? (z > 60 ? [1, 2] : [1, 2, 3]) : z > 56 ? [1] : [1, 2]) { L = CUT.lines(text, f, n)[0]; if (L.every(l => tw(l, f) <= max)) break; L = null; } if (L) break; } if (!L) { z = 34; L = balance(text, `400 34px ${PEN.font}`, max); }
    const f = `400 ${z}px ${PEN.font}`, lh = z * 1.3, sh = small ? 48 : 0, y0 = v ? 232 - (L.length * lh + sh) / 2 : 812 - (L.length * lh + sh) / 2, a = end ? 1 - seg(t, end - .25, end) : 1; let d = 0; c.save(); c.globalAlpha *= a; c.textAlign = 'center';
    L.forEach((l, j) => { const n = [...l].length, len = Math.min(1.1, n * .055 + .3), y = y0 + lh * (j + .5), w = tw(l, f); PEN.marker(V.W / 2, y + z * .36, w + 36, z * .3, io(seg(t, d + .15, d + len + .1))); PEN.word(l, V.W / 2, y, z, { p: seg(t, d, d + len), halo: pal.paper }); d += len * .7; });
    if (small) PEN.word(small, V.W / 2, y0 + lh * L.length + 26, 38, { p: seg(t, d + .3, d + .9), max, halo: pal.paper, c: C.ink }); c.restore();
  }

  /** o: { caps, badge, org, pal, art（言葉なし）, loop, lang } */
  function draw(ctx, w, h, t, o = {}) {
    const v = h > w, caps = o.caps; pal = PALS[o.pal] || PALS[0]; c = ctx; V = { W: v ? 900 : 1600, H: v ? 1600 : 900, v, badge: o.badge, words: !o.lang }; const Z = w / V.W;
    c.save(); c.setTransform(Z, 0, 0, Z, 0, 0); let i = AT.findIndex(a => t < a) - 1; if (i < 0) i = 4;
    const run = (n, u) => { T = Math.floor(u * 12 + 1e-6) / 12; PEN.begin(c, T, { pal, lang: o.lang }); c.save(); SC[n](T); c.restore(); if (o.art) return; const d = T - (n || o.loop ? .35 : .5); if (n < 4) say(caps[n], d, 0); else { say(caps[4], d, 4.1); say(caps[5], T - 4.6, 0, o.org); } };
    const on = i || o.loop, left = AT[i + 1] - t; run(i, t - AT[i] + (on ? TR : 0));
    if (left < TR && (i < 4 || o.loop)) { // 黄緑の丸が広がって、次の場面になる
      const n = (i + 1) % 5, q = io(1 - left / TR), x = V.W * IRIS[n][0], y = V.H * IRIS[n][1], r = q * Math.hypot(V.W, V.H) * .62, p = new Path2D(); for (let k = 0; k <= 60; k++) { const a = k / 60 * Math.PI * 2, m = r * (1 + .05 * sin(a * 2 + n) + .035 * sin(a * 3 + n * 2 + q * 2)); p.lineTo(x + Math.cos(a) * m, y + sin(a) * m); } p.closePath();
      c.save(); c.clip(p); run(n, TR - left); c.restore(); c.lineJoin = 'round'; c.strokeStyle = pal.lime; c.lineWidth = 34; c.stroke(p); c.strokeStyle = pal.ink; c.lineWidth = 6; c.stroke(p);
    }
    c.restore();
  }
  const stamp = (t, o = {}) => { let i = AT.findIndex(a => t < a) - 1; if (i < 0) i = 4; return AT[i + 1] - t < TR && (i < 4 || o.loop) ? t : Math.floor((t - AT[i]) * 12 + 1e-6) + i * 1000; };
  const text = o => [...(o.caps || []), o.badge, o.org, 'あと1人いたら…にゃ？', ...YES, ...RECS.flat(2), '朝の1時間昼休み放課後日曜だけ電気水道道路助け合い配膳そうじ歌の会'].join('');
  const ready = (o = {}) => { const a = ALT_CSS[o.lang]; return Promise.all([PEN.ready(text(o)), a && loadFonts('alt' + a[0], a[0], a[1], text(o))]); };
  const kept = new Map(), still = (i, o) => { // 紙面に貼る場面。下を少し切って使う
    const key = JSON.stringify([i, o.pal, i === 3 ? o.badge : '', o.lang, document.fonts.check('400 20px "Yusei Magic"', o.badge || 'あ')]); let cv = kept.get(key);
    if (!cv) { const f = document.createElement('canvas'); f.width = 1600; f.height = 900; draw(f.getContext('2d'), 1600, 900, STILL[i], { ...o, art: true }); cv = document.createElement('canvas'); cv.width = 1600; cv.height = 790; cv.getContext('2d').drawImage(f, 0, 0); f.width = 0; if (kept.size > 14) kept.clear(); kept.set(key, cv); }
    return cv;
  };
  return { name: '手描き', DUR, STILL, CAP_AT, PALS: PALS.map(p => ({ name: p.name, sw: [p.lime, p.ink, p.blob, '#ffacce'] })), draw, ready, stamp, still };
})();

/** アニメの窓口。設定（言葉・色・形・絵の種類）を持ち、選ばれた絵で描く。o.guide があれば、手順書を動かすほう（js/guide.js） */
const FILM = (() => {
  const LOOKS = { pen: SKETCH, cut: CUT }, by = o => o && o.guide ? GUIDE : LOOKS[(o || api.set).look] || SKETCH;
  const { CAPS, BADGE } = CUT, WAS = ['ちょっと、手をかりたい。', 'ちょっとなら、手をかせる。', '資格がなくても、空いた時間だけでも。', 'お礼は、「ありがとう」と謝礼。', '電気や水道のように、', '助け合いも、まちのインフラ。']; // WAS: 前の版の初めの言葉。変えずに保存してあったら、今の言葉に入れかえる
  const fresh = () => ({ look: 'pen', caps: [...CAPS], badge: BADGE, org: '', pal: 0, tall: false }), str = (x, d, n) => typeof x === 'string' ? x.slice(0, n) : d;
  /** 保存してあった設定を、壊れていても使える形にする */
  const tidy = j => { const d = fresh(); j = j && typeof j === 'object' ? j : {}; return { look: LOOKS[j.look] ? j.look : d.look, caps: d.caps.map((x, i) => { const y = str(j.caps && j.caps[i], x, 80); return y === WAS[i] ? x : y; }), badge: str(j.badge, d.badge, 40), org: str(j.org, '', 40), pal: [0, 1, 2, 3].includes(+j.pal) ? +j.pal : 0, tall: !!j.tall }; };
  const api = { LOOKS, CROP: 790 / 1600, by, dur: o => by(o).dur ? by(o).dur(o) : by(o).DUR, draw: (c, w, h, t, o) => by(o).draw(c, w, h, t, o), stamp: (t, o) => by(o).stamp(t, o), ready: o => by(o).ready(o), still: (i, o) => by(o).still(i, o), fresh, tidy, set: fresh(),
    /** 手順書につけるページの言葉。訳した手順書は、訳した言葉を使う */
    of: d => ({ ...api.set, ...(d.filmText ? { caps: d.filmText.caps, badge: d.filmText.badge } : {}), lang: d.lang }) };
  return api;
})();
