// 切り紙アニメ「まちの毛糸」。手をかりたい人と手をかせる人を1本の毛糸がつなぎ、町じゅうに明かりがともるまで。
// 絵はすべてここで描く。FILM.draw(ctx, 幅, 高さ, 秒, 設定) は同じ秒なら同じ絵になる（画面・動画・紙面で共通）。
const FILM = (() => {
  const DUR = 31, AT = [0, 5, 10, 16.5, 21.5, DUR];
  const CAPS = ['ちょっと、手をかりたい。', 'ちょっとなら、手をかせる。', '資格がなくても、空いた時間だけでも。', 'お礼は、「ありがとう」と謝礼。', '電気や水道のように、', '助け合いも、まちのインフラ。'], BADGE = '有償ボランティア';
  const PALS = [
    { name: 'えほん', sky: '#bfe5ee', sun: '#ffc531', hill: ['#8fcfa6', '#5fb58b'], land: '#3f9a78', wall: '#ffc94d', wall2: '#ffb52e', mid: '#78c6b4', mid2: '#64b5a3', thanks: ['#ffd8d2', '#ffc7bf'], night: ['#2c3d74', '#24325f', '#1c2750'], yarn: '#e8452c', house: ['#fff3dc', '#ff9f80', '#8ed1d8', '#ffd35c', '#f6a9bd', '#a9d99b'], roof: ['#d94f3a', '#2f6f8f', '#e58a2b', '#4b7f5c', '#8a5aa8'] },
    { name: 'さくら', sky: '#fbdbe4', sun: '#ff8f7a', hill: ['#f3a9bd', '#e2809d'], land: '#b95479', wall: '#ffd9b0', wall2: '#ffc68c', mid: '#c9b6e6', mid2: '#b7a0dc', thanks: ['#fff0c9', '#ffe3a1'], night: ['#5a3a72', '#4a2f61', '#38234c'], yarn: '#d3315c', house: ['#fff5ec', '#ffb9a3', '#c6d8f5', '#ffe08f', '#f5b7cf', '#d9c7ef'], roof: ['#c9446a', '#7d5ba6', '#ef8a62', '#5a78b0', '#a34b83'] },
    { name: 'ソーダ', sky: '#cdeef7', sun: '#ffe14d', hill: ['#7fc6e8', '#4aa3d6'], land: '#2a78b0', wall: '#9fe0dc', wall2: '#7bd0cb', mid: '#ffd66b', mid2: '#fcc53f', thanks: ['#d9f3e4', '#bfe9d1'], night: ['#1f4f86', '#184172', '#11325b'], yarn: '#ff5a3c', house: ['#f7fbff', '#ffb38a', '#a8e0ea', '#ffe27a', '#ffb7c5', '#b4e3b8'], roof: ['#1f77b4', '#ff7f50', '#2a9d8f', '#e9b22e', '#5d6fc4'] },
    { name: 'もり', sky: '#e6edc9', sun: '#f2a53a', hill: ['#a9c77b', '#7faa58'], land: '#4f7d45', wall: '#e9c48d', wall2: '#ddb071', mid: '#8fb996', mid2: '#7aa883', thanks: ['#fbe3c0', '#f6d3a0'], night: ['#29473f', '#213b34', '#182d28'], yarn: '#c8452a', house: ['#fbf4e2', '#e8a27c', '#a7c9c0', '#edc965', '#dfa99b', '#b9cf9a'], roof: ['#8c4a32', '#3f6b57', '#c9782f', '#5d6b3a', '#7a5a45'] },
  ];
  const TAU = Math.PI * 2, c01 = x => x < 0 ? 0 : x > 1 ? 1 : x, seg = (t, a, b) => c01((t - a) / (b - a)), io = x => x * x * (3 - 2 * x), back = x => { x = c01(x) - 1; return x * x * (2.4 * x + 1.4) + 1; }, mix = (a, b, x) => a + (b - a) * x;
  const R = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
  let c, Z, tq, T, P, V; // 描画先 / 1単位の画素数 / コマ撮りの秒 / なめらかな秒 / 色 / 画面
  const jit = (n, a = .012) => (R(n + Math.floor(tq * 4) * 3.7) - .5) * 2 * a; // 紙がこまかく動く
  const pool = []; let used = 0;

  /* ---- 紙 ---- */
  const shade = (d = 1, a = .26) => { c.shadowColor = `rgba(38,22,24,${a})`; c.shadowBlur = 9 * Z * d; c.shadowOffsetX = 3 * Z * d; c.shadowOffsetY = 6 * Z * d; }, flat = () => { c.shadowColor = '#0000'; };
  const poly = (pts, seed = 0, j = 0) => { const p = new Path2D(); pts.forEach(([x, y], i) => { const X = x + (R(seed + i) - .5) * j, Y = y + (R(seed + i + 50) - .5) * j; i ? p.lineTo(X, Y) : p.moveTo(X, Y); }); p.closePath(); return p; };
  const rr = (x, y, w, h, r) => { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; }, el = (x, y, a, b = a, q = 0) => { const p = new Path2D(); p.ellipse(x, y, a, b, q, 0, TAU); return p; }, ln = (...a) => { const p = new Path2D(); p.moveTo(a[0], a[1]); if (a.length === 4) p.lineTo(a[2], a[3]); else p.quadraticCurveTo(a[2], a[3], a[4], a[5]); return p; };
  const heart = (x, y, s) => { const p = new Path2D(); p.moveTo(x, y + s * .82); p.bezierCurveTo(x - s * 1.35, y - s * .1, x - s * .82, y - s * .98, x, y - s * .38); p.bezierCurveTo(x + s * .82, y - s * .98, x + s * 1.35, y - s * .1, x, y + s * .82); p.closePath(); return p; };
  const star = (x, y, r, n, k = .5, a = 0) => { const p = new Path2D(); for (let i = 0; i < n * 2; i++) { const q = a + i * Math.PI / n, m = i % 2 ? r * k : r; p[i ? 'lineTo' : 'moveTo'](x + Math.cos(q) * m, y + Math.sin(q) * m); } p.closePath(); return p; };
  const cut = (p, f, d = 1, a) => { shade(d, a); c.fillStyle = f; c.fill(p); flat(); c.strokeStyle = 'rgba(255,255,255,.28)'; c.lineWidth = 1.6; c.stroke(p); }; // 切り口が白く光る
  const at = (x, y, fn, s = 1, r = 0) => { c.save(); c.translate(x, y); if (r) c.rotate(r); if (s !== 1) { c.scale(s, s); } const z = Z; Z *= Math.abs(s); fn(); Z = z; c.restore(); };
  const pop = (x, y, p, fn, r = 0, s = 1) => { if (p <= 0) return; at(x, y, fn, Math.max(.001, back(p)) * s, r + (1 - c01(p)) * .5); };
  /** 白いふちを残して切りぬいた人や物。1枚の紙として影を落とす */
  function sticker(x, y, s, box, fn, o = {}) {
    if (s <= 0) return;
    const [bx, by, bw, bh] = box, k = Math.min(3, Z * s), cv = pool[used] ||= document.createElement('canvas'); used++;
    const w = Math.ceil(bw * k), h = Math.ceil(bh * k); if (w < 2 || h < 2) return; if (cv.width < w || cv.height < h) { cv.width = Math.max(cv.width, w); cv.height = Math.max(cv.height, h); }
    const g = cv.getContext('2d'), L = []; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.setTransform(k, 0, 0, k, -bx * k, -by * k); g.lineJoin = g.lineCap = 'round';
    fn({ f: (p, col) => L.push([p, col, 0, 1]), s: (p, col, lw) => L.push([p, col, lw, 1]), in: (p, col, lw = 0, a = 1) => L.push([p, col, lw, 0, a]) });
    const e = o.edge ?? 9; g.strokeStyle = g.fillStyle = o.ec || '#fffdf6';
    if (e) for (const [p, , lw, out] of L) if (out) { g.lineWidth = lw + e * 2; g.stroke(p); if (!lw) g.fill(p); }
    for (const [p, col, lw, , a] of L) { g.globalAlpha = a ?? 1; if (lw) { g.strokeStyle = col; g.lineWidth = lw; g.stroke(p); } else { g.fillStyle = col; g.fill(p); } } g.globalAlpha = 1;
    c.save(); c.translate(x, y); c.rotate((o.rot || 0) + jit(o.seed || 1, .01)); if (o.flip) c.scale(-1, 1); shade(o.depth || 1.1, .3); c.drawImage(cv, 0, 0, w, h, bx * s, by * s, bw * s, bh * s); c.restore();
  }

  /* ---- 人 ---- */
  const CAST = {
    staff: { hair: 'bun', hc: '#6b4230', top: '#2f9f8a', apron: '#fff0c2', leg: '#3a4a6b' }, gran: { hair: 'puff', hc: '#ece8f2', top: '#b497e0', glasses: 1, leg: '#7a6aa0', old: 1 }, gramp: { hair: 'side', hc: '#e3e3e6', top: '#6c9ad1', brow: 1, leg: '#6b5a4a', old: 1 },
    student: { hair: 'short', hc: '#30304a', top: '#ff7550', leg: '#33507d' }, mama: { hair: 'bob', hc: '#8a5436', top: '#f3bb2d', leg: '#5a7a5a' }, work: { hair: 'part', hc: '#3a3340', top: '#eef3fa', tie: '#d8483a', leg: '#39425c' }, pony: { hair: 'pony', hc: '#b35f34', top: '#f084a8', leg: '#4d6fa8' }, curl: { hair: 'curl', hc: '#4a3128', skin: '#e9b088', top: '#5fae6b', leg: '#5a4a6b' },
  };
  /** 足もとが (x, y)。armL / armR は、下向きが 0、横が 1.57、上が 3.1 */
  function person(who, x, y, s, o = {}) {
    const q = { ...CAST[who], ...o }, sk = q.skin || '#ffd8bb', sit = q.sit, bust = q.bust, step = q.walk ? Math.sin(q.walk * TAU) : 0, seed = q.seed || who.length * 7 + who.charCodeAt(0), bob = (q.walk ? Math.abs(step) * -9 : 0) + (q.hop || 0) * -1;
    const blink = R(Math.floor(tq * 4) + seed) > .93, hy = -262 + (sit ? 34 : 0), by = sit ? 34 : 0, lx = q.look || 0;
    sticker(x, y + bob * s, s, [-190, -430, 380, 460], K => {
      if (q.chair) { for (const m of [-1, 1]) { K.s(el(m * 86, -58, 15, 58), '#4d5b78', 13); K.f(el(m * 86, -58, 6, 44), '#c9d3e6'); } K.f(rr(-74, -200, 148, 150, 26), '#5e79b5'); }
      if (!bust) for (const m of [-1, 1]) { const a = sit ? 0 : step * m * 20, ly = sit ? -64 : -92; K.s(ln(m * 24, ly, m * 25 + a * .4, ly + 40, m * 26 + a, -16), q.leg, 30); K.f(el(m * 30 + a, -8, 24, 13), q.shoe || '#5a3d35'); }
      if (q.hair === 'pony') K.s(ln(52, hy - 34, 108, hy - 20 + step * 8, 96 + jit(seed, 6), hy + 44), q.hc, 34);
      if (q.hair === 'bob') K.f(rr(-86, hy - 66, 172, 142, 62), q.hc); if (q.hair === 'bun') K.f(el(0, hy - 86, 34, 30), q.hc);
      if (q.hair === 'puff') for (let i = 0; i < 9; i++) { const a = Math.PI * (.93 + i * .143); K.f(el(Math.cos(a) * 74, hy - 8 + Math.sin(a) * 66, 29), q.hc); }
      if (q.hair === 'curl') for (let i = 0; i < 11; i++) { const a = Math.PI * (.84 + i * .132); K.f(el(Math.cos(a) * 74, hy + Math.sin(a) * 62, 27), q.hc); }
      const body = new Path2D(); body.moveTo(-44, -192 + by); body.quadraticCurveTo(0, -206 + by, 44, -192 + by); body.quadraticCurveTo(62, -130 + by, 64, -78 + by); body.quadraticCurveTo(0, -62 + by, -64, -78 + by); body.quadraticCurveTo(-62, -130 + by, -44, -192 + by); K.f(body, q.top);
      if (q.apron) { K.in(rr(-36, -164 + by, 72, 88, 14), q.apron); K.in(heart(0, -124 + by, 13), '#ef6a55'); } if (q.tie) K.in(poly([[-9, -194 + by], [9, -194 + by], [13, -132 + by], [0, -116 + by], [-13, -132 + by]]), q.tie);
      if (q.old) { K.in(ln(0, -190 + by, 0, -78 + by), '#ffffff', 5, .6); for (const d of [0, 1, 2]) K.in(el(12, -162 + by + d * 30, 4.5), '#fff'); }
      const arm = (m, a, bend = .35) => { const X = m * 46, Y = -172 + by, L = q.len || 47, ex = X + m * Math.sin(a - bend) * L, ey = Y + Math.cos(a - bend) * L, hx = ex + m * Math.sin(a + bend) * L, hY = ey + Math.cos(a + bend) * L; const p = new Path2D(); p.moveTo(X, Y); p.quadraticCurveTo(ex, ey, hx, hY); K.s(p, q.top, 28); K.f(el(hx, hY, 16), sk); return [hx, hY]; };
      const front = [() => arm(-1, q.armL ?? .3, q.bendL), () => arm(1, q.armR ?? .3, q.bendR)]; if (!q.hold) front.forEach(f => f());
      for (const m of [-1, 1]) K.f(el(m * 77, hy + 8, 14, 17), sk); K.f(el(0, hy, 78, 72), sk);
      const cap = new Path2D(), top = hy - 78; const H = q.hair;
      if (H === 'side') { for (const m of [-1, 1]) K.f(el(m * 72, hy - 10, 18, 30), q.hc); }
      else if (H !== 'puff') { cap.moveTo(-82, hy - 2); cap.bezierCurveTo(-86, top - 14, 86, top - 14, 82, hy - 2); if (H === 'part') cap.bezierCurveTo(70, hy - 30, 20, hy - 34, -30, hy - 52), cap.bezierCurveTo(-46, hy - 40, -68, hy - 30, -82, hy - 2); else if (H === 'short') { cap.lineTo(66, hy - 30); cap.lineTo(44, hy - 18); cap.lineTo(24, hy - 36); cap.lineTo(0, hy - 18); cap.lineTo(-22, hy - 36); cap.lineTo(-46, hy - 18); cap.lineTo(-66, hy - 32); } else if (H === 'curl') { for (let i = 0; i < 5; i++) cap.quadraticCurveTo(74 - i * 33, hy - 14, 60 - i * 33, hy - 32); } else { cap.bezierCurveTo(72, hy - 44, 20, hy - 42, 6, hy - 50); cap.bezierCurveTo(-10, hy - 34, -66, hy - 38, -82, hy - 2); } cap.closePath(); K.f(cap, q.hc); }
      if (H === 'short') K.in(ln(-40, top + 18, 0, top + 2, 36, top + 14), '#fff', 6, .16); else if (H !== 'side') K.in(ln(-44, hy - 56, -10, hy - 72, 30, hy - 64), '#fff', 7, .25);
      const E = '#3a2a2a'; for (const m of [-1, 1]) {
        const ex = m * 28 + lx * 7, ey = hy + 6; if (blink || q.joy) K.in(ln(ex - 10, ey + (q.joy ? 4 : 0), ex, ey + (q.joy ? -9 : 5), ex + 10, ey + (q.joy ? 4 : 0)), E, 5.5); else { K.in(el(ex, ey, 7.5, 9.5), E); K.in(el(ex + 2.5, ey - 3.5, 2.8), '#fff'); }
        K.in(el(m * 47 + lx * 4, hy + 27, 13, 9), '#ff8d7e', 0, .55); if (q.brow || q.worry) K.in(ln(ex - 11, ey - (q.worry && m > 0 ? 24 : 18) + (q.worry && m < 0 ? 2 : 0), ex + 11, ey - (q.worry && m > 0 ? 18 : 20) - (q.worry && m < 0 ? 4 : 0)), q.brow ? '#cfcfd4' : E, q.brow ? 7 : 4.5);
        if (q.glasses) { K.in(el(ex, ey, 19, 18), '#6b5a7a', 4.5); K.in(ln(lx * 7 - 9, ey, lx * 7 + 9, ey), '#6b5a7a', 4.5); }
      }
      const mx = lx * 7, my = hy + 32; if (q.talk || q.joy) { const o2 = q.joy ? 1 : .35 + .65 * Math.abs(Math.sin(tq * 9 + seed)), m2 = new Path2D(); m2.moveTo(mx - 14, my - 3); m2.quadraticCurveTo(mx, my, mx + 14, my - 3); m2.quadraticCurveTo(mx + 10, my + 19 * o2, mx, my + 19 * o2); m2.quadraticCurveTo(mx - 10, my + 19 * o2, mx - 14, my - 3); K.in(m2, '#a8392f'); if (o2 > .6) K.in(el(mx, my + 12, 7, 4.5), '#ff9a8a'); } else if (q.worry) K.in(ln(mx - 9, my + 6, mx, my - 2, mx + 9, my + 6), E, 5); else K.in(ln(mx - 12, my - 1, mx, my + 11, mx + 12, my - 1), E, 5);
      if (q.sweat) K.f((() => { const p = new Path2D(), X = 92, Y = hy - 36 + (tq * 2 % 1) * 16; p.moveTo(X, Y - 18); p.quadraticCurveTo(X + 16, Y + 6, X, Y + 10); p.quadraticCurveTo(X - 16, Y + 6, X, Y - 18); return p; })(), '#6cc4ee');
      if (q.hold) { q.hold(K, by); front.forEach(f => f()); }
    }, { seed, rot: (q.rot || 0) + step * .025, flip: q.flip, depth: q.depth });
  }

  /* ---- 小道具 ---- */
  const towels = n => (K, by) => { for (let i = 0; i < n; i++) { const w = Math.sin(tq * 5 + i * .5) * i * .9; K.f(rr(-58 + w, -128 + by - i * 25, 116, 24, 11), ['#fff', '#ffb7a6', '#a9dbe6', '#ffe08a'][i % 4]); K.in(ln(-44 + w, -112 + by - i * 25, 44 + w, -112 + by - i * 25), '#000', 2.5, .1); } };
  const tray = (K, by) => { K.f(rr(-78, -122 + by, 156, 15, 7), '#a8683c'); K.f(poly([[-60, -148 + by], [-8, -148 + by], [-18, -122 + by], [-50, -122 + by]]), '#e9543a'); K.in(el(-34, -148 + by, 26, 7), '#fff7e6'); K.f(rr(12, -152 + by, 40, 30, 7), '#7cc6d6'); for (const [x, p] of [[-34, 0], [32, .4]]) K.in(ln(x, -160 + by, x + 9 * Math.sin(tq * 6 + p * 9), -176 + by, x - 2, -192 + by), '#fff', 6, .85); };
  const guitar = (K, by) => { K.f(rr(26, -162 + by, 112, 14, 6), '#7a4a2c'); K.f(rr(132, -170 + by, 26, 28, 6), '#5d3520'); K.f(el(-26, -138 + by, 46, 40), '#e59a42'); K.f(el(28, -146 + by, 34, 30), '#e59a42'); K.in(el(6, -142 + by, 13), '#7a4a2c'); K.in(ln(-44, -140 + by, 136, -155 + by), '#fff3d6', 3); };
  const sheet = (K, by) => { K.f(poly([[-56, -150 + by], [56, -150 + by], [52, -96 + by], [-52, -96 + by]]), '#fff'); for (const d of [0, 1, 2]) K.in(ln(-36, -136 + by + d * 14, 36 - d * 16, -136 + by + d * 14), '#c5b7a5', 4); };
  const sign = { // 紙のしるし。言葉を使わない
    bolt: s => cut(poly([[.12, -.95], [-.62, .14], [-.08, .14], [-.2, .95], [.62, -.24], [.06, -.24]].map(([x, y]) => [x * s, y * s])), '#ffc21a', .5),
    drop: s => { const p = new Path2D(); p.moveTo(0, -s); p.bezierCurveTo(s * .2, -s * .45, s * .72, -s * .05, s * .72, s * .3); p.arc(0, s * .3, s * .72, 0, Math.PI); p.bezierCurveTo(-s * .72, -s * .05, -s * .2, -s * .45, 0, -s); cut(p, '#3fa9e0', .5); c.strokeStyle = '#fff'; c.lineWidth = s * .13; c.lineCap = 'round'; c.globalAlpha = .7; c.stroke(ln(-s * .4, s * .38, -s * .34, s * .66, -s * .06, s * .74)); c.globalAlpha = 1; },
    road: s => { cut(poly([[-.3, -.9], [.3, -.9], [.86, .9], [-.86, .9]].map(([x, y]) => [x * s, y * s])), '#5d6780', .5); c.fillStyle = '#fff'; for (const [y, h, w] of [[-.72, .22, .05], [-.28, .32, .075], [.3, .44, .11]]) c.fill(rr(-w * s, y * s, w * 2 * s, h * s, 2)); },
    heart: s => { cut(heart(0, 0, s * .98), '#ef4f3f', .6); c.globalAlpha = .4; c.strokeStyle = '#fff'; c.lineWidth = s * .13; c.lineCap = 'round'; c.stroke(ln(-s * .6, -s * .16, -s * .56, -s * .5, -s * .28, -s * .52)); c.globalAlpha = 1; },
    note: s => { c.strokeStyle = '#7b4fb0'; c.lineWidth = s * .2; c.lineCap = c.lineJoin = 'round'; c.stroke(poly([[-.3, .5], [-.3, -.7], [.6, -.9], [.6, .3], [.6, -.9], [-.3, -.7]].map(([x, y]) => [x * s, y * s]))); c.fillStyle = '#7b4fb0'; c.fill(el(-s * .52, s * .56, s * .3, s * .23, -.3)); c.fill(el(s * .38, s * .36, s * .3, s * .23, -.3)); },
    clock: s => { c.fillStyle = '#fff'; c.strokeStyle = '#2f7f9f'; c.lineWidth = s * .2; c.fill(el(0, 0, s * .8)); c.stroke(el(0, 0, s * .8)); c.lineCap = 'round'; c.stroke(ln(0, 0, 0, -s * .46)); c.stroke(ln(0, 0, s * .34, s * .16)); },
    broom: s => { c.strokeStyle = '#a8683c'; c.lineWidth = s * .18; c.lineCap = 'round'; c.stroke(ln(s * .7, -s * .9, -s * .1, s * .1)); c.fillStyle = '#f2b632'; c.fill(poly([[-.28, -.12], [.14, .26], [-.34, .95], [-.95, .5]].map(([x, y]) => [x * s, y * s]))); c.strokeStyle = '#e8452c'; c.lineWidth = s * .12; c.stroke(ln(-s * .34, 0, 0, s * .32)); },
    talk: s => { c.fillStyle = '#ef6a55'; c.fill(rr(-s * .9, -s * .75, s * 1.3, s * .95, s * .35)); c.fill(poly([[-.6, .1], [-.2, .1], [-.7, .55]].map(([x, y]) => [x * s, y * s]))); c.fillStyle = '#3f9fbf'; c.fill(rr(-s * .3, -s * .1, s * 1.25, s * .85, s * .35)); c.fillStyle = '#fff'; for (const d of [-1, 0, 1]) c.fill(el(s * .32 + d * s * .32, s * .32, s * .09)); },
    towel: s => [['#ffb7a6', .5], ['#a9dbe6', 0], ['#ffe08a', -.5]].forEach(([k, y]) => { c.fillStyle = k; c.fill(rr(-s * .85, (y - .2) * s, s * 1.7, s * .44, s * .18)); }),
    cup: s => { c.fillStyle = '#7cc6d6'; c.fill(rr(-s * .6, -s * .2, s * 1.1, s, [s * .1, s * .1, s * .4, s * .4])); c.strokeStyle = '#7cc6d6'; c.lineWidth = s * .16; c.stroke(el(s * .6, s * .22, s * .26)); c.lineWidth = s * .13; c.lineCap = 'round'; c.strokeStyle = '#c9b7a6'; for (const x of [-.3, .15]) c.stroke(ln(x * s, -s * .4, (x + .18 * Math.sin(tq * 6 + x * 9)) * s, -s * .65, x * s, -s * .9)); },
  };
  const bubble = (x, y, w, h, tx, p, fn) => pop(x, y, p, () => { const b = new Path2D(); b.roundRect(-w / 2, -h / 2, w, h, Math.min(w, h) * .42); b.addPath(poly([[tx - 26, h / 2 - 12], [tx + 26, h / 2 - 12], [tx * 1.25, h / 2 + 44]])); shade(1.1); c.fillStyle = '#fffdf6'; c.fill(b); flat(); fn(); }, jit(x, .012));
  const tree = (x, y, s, p, k = 0) => { if (p > 0) at(x, y, () => { c.scale(1, Math.max(.01, back(p))); cut(rr(-9, -70, 18, 72, 4), '#8a5a3c', .7); if (k) cut(poly([[0, -210], [62, -60], [-62, -60]], x, 4), P.hill[1], .9); else { cut(el(0, -118, 58, 64), P.hill[1], .9); cut(el(-22, -136, 30, 32), P.hill[0], .3, .12); } }, s, jit(x, .012)); };
  const cloud = (x, y, s, seed) => { const sw = Math.sin(T * .9 + seed) * .05; at(x, -20, () => { c.strokeStyle = 'rgba(90,80,90,.35)'; c.lineWidth = 2; c.stroke(ln(0, 0, 0, y)); at(0, y, () => { const p = new Path2D(); for (const [a, b, r] of [[-58, 8, 34], [-18, -14, 46], [34, -4, 38], [70, 14, 26]]) { p.moveTo(a + r, b); p.arc(a, b, r, 0, TAU); } p.roundRect(-86, 6, 176, 36, 18); shade(1.2, .2); c.fillStyle = '#fffdf6'; c.fill(p); flat(); }, s); }, 1, sw); };
  const sun = (x, y, r) => { cut(star(x, y, r * 1.5, 14, .78, Math.floor(tq * 5) * .045), P.sun, 1, .18); cut(el(x, y, r), '#ffdf7a', .5, .14); c.strokeStyle = '#b06a12'; c.lineWidth = r * .07; c.lineCap = 'round'; for (const m of [-1, 1]) c.stroke(ln(x + m * r * .34 - 8, y - r * .02, x + m * r * .34, y - r * .16, x + m * r * .34 + 8, y - r * .02)); c.stroke(ln(x - r * .2, y + r * .26, x, y + r * .44, x + r * .2, y + r * .26)); };
  const hills = (y, amp, col, seed, d = 1.4) => { const p = new Path2D(); p.moveTo(-40, y); for (let i = 0, n = 6; i < n; i++) { const w = (V.W + 80) / n, x = -40 + i * w; p.quadraticCurveTo(x + w / 2, y - amp * (.5 + R(seed + i)), x + w, y + (R(seed + i + 9) - .5) * amp * .3); } p.lineTo(V.W + 40, V.H + 40); p.lineTo(-40, V.H + 40); p.closePath(); cut(p, col, d); };

  /** 家。lit は明かり（0〜1） */
  function house(x, y, w, h, o, p, lit = 0, hop = 0) {
    if (p <= 0) return; const s = o.seed || 1, n = o.cols || 2, m = o.rows || 2;
    at(x, y - hop, () => {
      c.scale(1, Math.max(.01, back(p))); const night = o.night, W2 = w / 2; cut(poly([[-W2, 0], [-W2, -h], [W2, -h], [W2, 0]], s, 5), o.col, 1.2);
      if (o.stripe) { c.fillStyle = 'rgba(255,255,255,.3)'; for (let i = 0; i < 4; i++) c.fillRect(-W2 + 8 + i * w / 4, -h + 4, w / 8, h - 6); }
      const rh = o.rh || h * .4, e = w * .1; if (o.roof === 'flat') cut(poly([[-W2 - e, -h + 6], [-W2 - e, -h - 26], [W2 + e, -h - 26], [W2 + e, -h + 6]], s, 4), o.rc, 1); else if (o.roof === 'dome') { const q = new Path2D(); q.ellipse(0, -h + 4, W2 + e * .4, rh, 0, Math.PI, TAU); q.closePath(); cut(q, o.rc, 1); } else { if (o.chim) cut(rr(W2 * .35, -h - rh * .95, 26, rh * .7, 3), '#b5654a', .7); cut(poly([[-W2 - e, -h + 8], [0, -h - rh], [W2 + e, -h + 8]], s, 5), o.rc, 1); }
      const cw = w / (n + .4), ch = (h - (o.door === 0 ? 24 : 74)) / m; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const ww = Math.min(cw * .62, 62), wh = Math.min(ch * .68, 66), X = (i - (n - 1) / 2) * cw - ww / 2, Y = -h + 20 + j * ch, l = c01(lit * (n * m) - (R(s + i * 3 + j * 7) * n * m * .6)); if (l > 0 && night) { c.shadowColor = '#ffd75e'; c.shadowBlur = 26 * Z * l; } c.fillStyle = '#fffaf0'; c.fill(rr(X - 5, Y - 5, ww + 10, wh + 10, 7)); flat(); c.fillStyle = l > .5 ? '#ffd84f' : night ? '#45548a' : '#8cc9dc'; c.fill(rr(X, Y, ww, wh, 4)); c.strokeStyle = '#fffaf0'; c.lineWidth = 5; c.stroke(ln(X + ww / 2, Y, X + ww / 2, Y + wh)); c.stroke(ln(X, Y + wh / 2, X + ww, Y + wh / 2)); }
      if (o.door !== 0) { cut(rr(-22, -58, 44, 58, [22, 22, 2, 2]), o.dc || '#a5583a', .4); c.fillStyle = '#ffe08a'; c.fill(el(11, -28, 4)); }
      if (o.sign) at(0, -h - rh * .36, () => { cut(el(0, 0, 44), '#fffdf6', .6); sign.heart(27); }, o.signS || 1);
      if (night) { c.globalAlpha = .2 * (1 - lit); c.fillStyle = '#16204a'; c.fill(poly([[-W2 - e, 0], [-W2 - e, -h - 20], [0, -h - rh], [W2 + e, -h - 20], [W2 + e, 0]])); c.globalAlpha = 1; }
    }, 1, jit(s, .006));
  }

  /* ---- 毛糸 ---- */
  function curve(pts, n = 18) { const o = []; for (let i = 0; i < pts.length - 1; i++) { const a = pts[i - 1] || pts[i], b = pts[i], d = pts[i + 1], e = pts[i + 2] || d; for (let k = 0; k < n; k++) { const u = k / n, u2 = u * u, u3 = u2 * u; o.push([0, 1].map(q => .5 * (2 * b[q] + (d[q] - a[q]) * u + (2 * a[q] - 5 * b[q] + 4 * d[q] - e[q]) * u2 + (3 * b[q] - a[q] - 3 * d[q] + e[q]) * u3))); } } o.push(pts[pts.length - 1]); return o; }
  function yarn(pts, p, o = {}) {
    if (p <= 0) return; const w = o.w || 12, q = o.raw ? pts : curve(pts); let L = 0; const acc = q.map((a, i) => i ? L += Math.hypot(a[0] - q[i - 1][0], a[1] - q[i - 1][1]) : 0), end = L * c01(p), path = new Path2D(); let x = q[0][0], y = q[0][1]; path.moveTo(x, y);
    for (let i = 1; i < q.length; i++) { if (acc[i] <= end) { [x, y] = q[i]; path.lineTo(x, y); } else { const k = (end - acc[i - 1]) / (acc[i] - acc[i - 1] || 1); x = mix(q[i - 1][0], q[i][0], k); y = mix(q[i - 1][1], q[i][1], k); path.lineTo(x, y); break; } }
    c.save(); c.lineCap = c.lineJoin = 'round'; if (o.glow) { c.shadowColor = '#ffd23f'; c.shadowBlur = 24 * Z; } else shade(.8, .3); c.strokeStyle = o.col || P.yarn; c.lineWidth = w; c.stroke(path); flat(); c.strokeStyle = 'rgba(255,255,255,.42)'; c.lineWidth = w * .3; c.setLineDash([w * .5, w * .95]); c.stroke(path); c.restore();
    if (o.ball && (p < 1 || o.keep)) ball(x, y - o.ball * .55, o.ball, end / o.ball, o.col); return [x, y];
  }
  const ball = (x, y, r, a, col) => at(x, y, () => { cut(el(0, 0, r), col || P.yarn, 1, .32); c.save(); c.clip(el(0, 0, r)); c.rotate(a); c.strokeStyle = 'rgba(255,255,255,.45)'; c.lineWidth = r * .1; for (const q of [0, 1.05, 2.1]) for (const d of [-.5, 0, .5]) c.stroke(el(Math.cos(q) * d * r, Math.sin(q) * d * r, r * 1.05, r * .42, q)); c.restore(); });

  /* ---- 場面 ---- */
  const bg = col => { c.fillStyle = col; c.fillRect(-60, -60, V.W + 120, V.H + 120); };
  const S1 = t => { // 手をかりたい
    const v = V.v, g = v ? 1320 : 690; bg(P.sky); sun(v ? 170 : 210, v ? 500 : 150, v ? 74 : 72); cloud(v ? 640 : 860, v ? 470 : 130, 1.1, 1); cloud(v ? 330 : 1420, v ? 610 : 190, .8, 3);
    hills(v ? 1130 : g - 110, 150, P.hill[0], 3); hills(v ? 1200 : g - 20, 90, P.hill[1], 8); const X = v ? 450 : 520, p = seg(t, -.3, .4);
    if (v) { tree(770, 1212, 1.25, seg(t, .1, .6)); tree(868, 1206, 1, seg(t, .25, .75), 1); } else { tree(X - 400, g - 10, 1.15, seg(t, .1, .6)); tree(X + 392, g - 14, 1, seg(t, .25, .75), 1); } house(v ? 372 : X, v ? 1216 : g + 6, 610, 250, { col: P.house[0], rc: P.roof[0], cols: 5, rows: 2, sign: 1, rh: 150, seed: 4, dc: P.roof[1], signS: 1.25 }, p, 0);
    hills(v ? 1262 : g + 40, 26, P.land, 21, 1.6); const gx = v ? 270 : 1010, sx = v ? 640 : 1300, y = v ? 1500 : 716, k = v ? 1.12 : .98, u = seg(t, 1, 1.6);
    if (u > 0) { person('gran', gx, y + (1 - back(u)) * 420, k, { chair: 1, sit: 1, armL: .5, armR: .5, look: .8 }); person('staff', sx, y + (1 - back(seg(t, 1.2, 1.8))) * 460, k, { hold: towels(4), armL: 1.05, armR: 1.05, bendL: -.75, bendR: -.75, worry: 1, sweat: 1, look: -.4, rot: Math.sin(tq * 5) * .03 }); }
    const bx = v ? 610 : 1010, B = v ? 1.05 : 1; bubble(v ? 652 : bx, v ? 916 : 250, 380 * B, 170 * B, v ? 30 : 150, seg(t, 1.9, 2.4), () => [['towel', -112], ['cup', 0], ['broom', 112]].forEach(([n, x], i) => pop(x * B, 0, seg(t, 2.2 + i * .28, 2.55 + i * .28), () => sign[n](36 * B), jit(i, .06))));
    const Y = v ? 1534 : 708; yarn([[v ? 300 : 1080, Y], [v ? 420 : 1180, Y + 14], [v ? 640 : 1400, Y - 8], [V.W + 60, Y + 6]], seg(t, 3.3, 4.7), { ball: 34 });
  };
  const S2 = t => { // 手をかせる
    const v = V.v; bg(P.wall); c.strokeStyle = P.wall2; c.lineWidth = 5; const bh = 58; c.beginPath(); for (let y = 0, r = 0; y < V.H; y += bh, r++) { c.moveTo(0, y); c.lineTo(V.W, y); for (let x = (r % 2) * 70; x < V.W; x += 140) { c.moveTo(x, y); c.lineTo(x, y + bh); } } c.globalAlpha = .55; c.stroke(); c.globalAlpha = 1;
    const pos = v ? [[240, 650], [660, 650], [240, 1150], [660, 1150]] : [[230, 372], [610, 372], [990, 372], [1370, 372]], w = v ? 300 : 280, h = v ? 330 : 360, who = [['student', 'note', '#4d6fa8'], ['mama', 'clock', '#c9654a'], ['work', 'broom', '#4b8f7a'], ['curl', 'talk', '#8a68b0']];
    pos.forEach(([x, y], i) => {
      const t0 = .5 + i * .42, o = back(seg(t, t0, t0 + .45)), up = seg(t, t0 + .4, t0 + .8), wave = up >= 1 ? Math.sin(tq * 9 + i) * .16 : 0;
      cut(rr(x - w / 2 - 20, y - h / 2 - 20, w + 40, h + 40, 14), '#fffaf0', 1.3); c.save(); c.clip(rr(x - w / 2, y - h / 2, w, h, 6)); c.fillStyle = who[i][2]; c.fillRect(x - w / 2, y - h / 2, w, h); c.fillStyle = 'rgba(255,255,255,.13)'; c.fill(el(x, y - 20, w * .46)); 
      person(who[i][0], x + (i % 2 ? 26 : -26), y + h / 2 + 96 + (1 - back(seg(t, t0 + .1, t0 + .55))) * 190, .98, { bust: 1, len: 60, bendR: i % 2 ? .35 : .3 * up, bendL: i % 2 ? .3 * up : .35, armR: i % 2 ? .3 : .4 + back(up) * 1.95 + wave, armL: i % 2 ? .4 + back(up) * 1.95 + wave : .3, joy: up > .5, look: i % 2 ? -.4 : .4 });
      c.restore();
      for (const m of [-1, 1]) at(x + m * (w / 2 + 6), y, () => { const k = mix(1, -.24, o); c.scale(m * -(Math.abs(k) < .02 ? .02 : k), 1); cut(rr(0, -h / 2 - 6, w / 2 + 6, h + 12, 5), P.roof[i % 5], 1.2); c.fillStyle = 'rgba(0,0,0,.14)'; for (let q = 0; q < 6; q++) c.fill(rr(16, -h / 2 + 20 + q * (h - 30) / 6, w / 2 - 26, 16, 5)); });
      cut(rr(x - w / 2 - 34, y + h / 2 + 4, w + 68, 40, 8), '#b06a45', 1); for (let q = 0; q < 5; q++) { const fx = x - w / 2 + 10 + q * (w - 20) / 4; c.strokeStyle = P.hill[1]; c.lineWidth = 8; c.stroke(ln(fx, y + h / 2 + 12, fx + jit(q + i * 5, 5), y + h / 2 - 16)); cut(star(fx, y + h / 2 - 22, 17, 6, .62, q), ['#fff', P.yarn, '#ffd35c'][(q + i) % 3], .4); }
      pop(x + (i % 2 ? -1 : 1) * w * .36, y - h / 2 + 4, seg(t, t0 + .75, t0 + 1.1), () => { cut(el(0, 0, 46), '#fffdf6', 1); sign[who[i][1]](27); }, jit(i + 40, .05));
    });
    if (v) { hills(1500, 14, P.land, 51, 1.5); tree(110, 1512, .8, seg(t, .3, .8)); tree(800, 1514, .74, seg(t, .5, 1), 1); at(452, 1500, () => cat(t), 1.12); } else at(800, 640, () => cat(t), .82);
    const L = v ? [[-50, 890], [240, 906], [660, 890], [846, 940], [872, 1150], [858, 1380], [700, 1452], [560, 1510], [640, 1560], [V.W + 60, 1546]] : [[-50, 660], [230, 640], [610, 668], [990, 640], [1370, 668], [V.W + 60, 640]]; yarn(L, seg(t, 1, 4.6), { ball: 34 });
  };
  const cat = () => { const w = Math.sin(tq * 3) * 18; sticker(0, 0, 1, [-120, -150, 240, 190], K => { K.s(ln(46, -8, 104, -14, 92 + w * .4, -70), '#f0a04b', 17); K.f(el(0, -24, 56, 36), '#f0a04b'); K.f(el(-34, -66, 38, 34), '#f0a04b'); for (const m of [-1, 1]) K.f(poly([[-34 + m * 32, -78], [-34 + m * 28, -116], [-34 + m * 4, -94]]), '#f0a04b'); for (const m of [-1, 1]) K.in(ln(-34 + m * 15 - 6, -66, -34 + m * 15, -60, -34 + m * 15 + 6, -66), '#4a3020', 4); K.in(poly([[-39, -56], [-29, -56], [-34, -50]]), '#e0604a'); for (const x of [-6, 14, 34]) K.in(ln(x, -56, x + 4, -40), '#c9772a', 7); for (const x of [-30, -4]) K.f(el(x, 6, 16, 10), '#fff3dc'); }, { seed: 77 }); };
  const S3 = t => { // できることから
    const v = V.v; bg(P.mid); c.fillStyle = P.mid2; for (let y = 0, r = 0; y < V.H + 40; y += 70, r++) for (let x = r % 2 * 60; x < V.W + 40; x += 120) c.fill(el(x, y, 9));
    const pw = v ? 760 : 456, ph = v ? 330 : 500, pos = v ? [[450, 560], [450, 944], [450, 1328]] : [[278, 372], [800, 372], [1322, 372]], card = [P.house[3], P.house[4], P.house[2]], fl = [P.roof[2], P.roof[0], P.roof[1]];
    const L = v ? [[-60, 470], [100, 740], [450, 752], [852, 780], [820, 1120], [450, 1136], [40, 1160], [70, 1500], [450, 1556], [V.W + 60, 1530]] : [[-60, 560], [278, 650], [540, 130], [800, 96], [1060, 640], [1322, 654], [1500, 120], [V.W + 60, 200]]; yarn(L, seg(t, .2, 5.4), { ball: 34, w: 13 });
    pos.forEach(([x, y], i) => {
      const t0 = .35 + i * 1.35, p = seg(t, t0, t0 + .6); if (p <= 0) return; const q = t - t0;
      at(x, y - (1 - back(p)) * (v ? 0 : 640), () => {
        c.strokeStyle = 'rgba(70,60,60,.35)'; c.lineWidth = 3; if (!v) for (const m of [-1, 1]) c.stroke(ln(m * pw * .3, -ph / 2, m * pw * .3, -ph * 1.6));
        cut(rr(-pw / 2 - 16, -ph / 2 - 16, pw + 32, ph + 32, 30), '#fffaf0', 1.6); c.save(); c.clip(rr(-pw / 2, -ph / 2, pw, ph, 18)); c.fillStyle = card[i]; c.fillRect(-pw / 2, -ph / 2, pw, ph); const f = ph / 2 - (v ? 62 : 96);
        c.fillStyle = 'rgba(255,255,255,.5)'; if (i === 0) { for (const m of [-1, 1]) at(m * pw * .27, -ph * .25, () => { c.fill(rr(-52, -46, 104, 84, 10)); c.fillStyle = P.sky; c.fill(rr(-43, -37, 86, 66, 6)); c.fillStyle = 'rgba(255,255,255,.5)'; }); } else if (i === 1) for (let k = 0; k < 7; k++) { const X = -pw / 2 + (k + .5) * pw / 7; cut(poly([[X - 24, -ph / 2 - 4], [X + 24, -ph / 2 - 4], [X, -ph / 2 + 44]]), [P.yarn, '#ffd35c', '#fff', P.roof[1]][k % 4], .5); } else for (let k = 0; k < 3; k++) at((k - 1) * pw * .28, -ph * .28 + (k % 2) * 26, () => { cut(rr(-34, -28, 68, 56, 5), '#fffaf0', .5); c.fillStyle = [P.yarn, P.hill[1], '#ffc531'][k]; c.fill(k === 1 ? star(0, 0, 18, 5, .5, -1.57) : k ? el(0, 0, 15) : heart(0, 0, 15)); });
        cut(poly([[-pw / 2 - 20, f], [pw / 2 + 20, f - 6], [pw / 2 + 20, ph], [-pw / 2 - 20, ph]]), fl[i], 1.2); const s = v ? .98 : .92, gy = v ? ph / 2 + 44 : ph / 2 - 16, d = v ? 172 : 108;
        if (i === 0) { const a = io(seg(q, .4, 1.7)); person('gran', d + 14, gy, s, { sit: 1, chair: 1, joy: a >= 1, look: -.8, armL: .5, armR: .4 }); person('student', mix(-pw * .72, -d + 24, a), gy, s, { walk: a < 1 ? q * 2.1 : 0, hold: tray, armL: .95, armR: .95, bendL: -.6, bendR: -.6, look: .6 }); }
        if (i === 1) { person('gramp', -d, gy, s, { sit: 1, chair: 1, talk: Math.floor(q * 1.2) % 2 === 0, joy: 0, look: .8, armR: .9 + Math.sin(tq * 6) * .1, bendR: -.6 }); person('pony', d, gy, s, { hold: sheet, armL: .9, armR: .9, bendL: -.7, bendR: -.7, talk: Math.floor(q * 1.2) % 2 === 1, look: -.8 }); const b = Math.floor(q * 1.2) % 2; for (let k = 0; k < 3; k++) at((k - 1) * (v ? 74 : 66), v ? -40 - Math.abs(Math.sin(tq * 2.4 + k)) * 24 - (k === 1 ? 30 : 0) : -ph * .2 - Math.abs(Math.sin(tq * 2.4 + k)) * 20 - 34, () => crane(k), v ? .7 : .8); if (q > .7) pop(b ? d * .1 : -d * .1, v ? 40 : -ph * .02, .99, () => { cut(el(0, 0, 25), '#fffdf6', .8); c.fillStyle = b ? P.yarn : '#ffb52e'; c.fill(b ? heart(0, 1, 13) : star(0, 0, 16, 5, .5, -1.57)); }); }
        if (i === 2) { person('mama', -d, gy, s, { joy: 1, look: .5, armL: 1.2 + Math.sin(tq * 12) * .22, armR: 1.2 + Math.sin(tq * 12) * .22, bendL: -.9, bendR: -.9, rot: Math.sin(tq * 6) * .05 }); person('work', d - 12, gy, s, { hold: guitar, joy: 1, armL: .75 + Math.sin(tq * 14) * .14, bendL: -.8, armR: 1.35, bendR: -.1, rot: -Math.sin(tq * 6) * .05, look: -.3 }); for (let k = 0; k < 3; k++) { const u = (q * .55 + k / 3) % 1; c.globalAlpha = Math.sin(u * Math.PI); at((k - 1) * 90 + Math.sin(u * 7) * 14, -ph * .1 - u * ph * .32, () => sign.note(20)); c.globalAlpha = 1; } }
        c.restore();
      }, v ? Math.max(.001, back(p)) : 1, jit(i + 60, .008) + (v ? 0 : Math.sin(T * 1.6 + i) * .008));
    });
  };
  const crane = k => { const f = Math.sin(tq * 7 + k) * 12, a = [P.yarn, '#3fa9e0', '#ffc531'][k]; cut(poly([[-8, 0], [44, -26], [22, 12]]), a, .5); cut(poly([[8, 0], [-44, -30], [-20, 10]]), a, .4); cut(poly([[-26, 8], [26, 8], [4, -44 - f], [-6, -10]]), a, .6); };
  const S4 = t => { // お礼
    const v = V.v, X = V.W / 2, Y = v ? 800 : 330, g = v ? 1550 : 728; bg(P.thanks[0]); c.fillStyle = P.thanks[1]; const a0 = Math.floor(tq * 6) * .02; for (let i = 0; i < 14; i++) { const a = a0 + i * TAU / 14; c.beginPath(); c.moveTo(X, Y); c.lineTo(X + Math.cos(a) * 1900, Y + Math.sin(a) * 1900); c.lineTo(X + Math.cos(a + .22) * 1900, Y + Math.sin(a + .22) * 1900); c.fill(); }
    const k = v ? 1.2 : 1.3, dx = v ? 200 : 372, u = back(seg(t, .15, .7)), joy = t > 2.2;
    const W = Math.sin(tq * 9) * .1 * (joy ? 1 : 0), up = (a, b) => (1 - back(seg(t, a, b))) * 700, bk = v ? .98 : 1.12, bx = v ? 292 : 640, byy = v ? g - 236 : g - 4;
    hills(v ? g - 262 : g - 46, 60, P.hill[0], 31); person('staff', X - bx, byy + up(.3, .85), bk, { joy, look: .7, armL: joy ? (v ? 2.62 : 2.3) + W : .3, armR: .3, len: joy ? 58 : 47, bendL: .2 }); person('pony', X + bx, byy + up(.45, 1), bk, { joy, look: -.7, armR: joy ? (v ? 2.62 : 2.3) + W : .3, armL: .3, len: joy ? 58 : 47, bendR: .2 });
    if (v) hills(g - 40, 40, P.hill[1], 33);
    if (t > 2.1) for (let i = 0; i < 26; i++) { const q = seg(t, 2.1 + R(i) * .3, 4.6 + R(i + 5) * 1.2); if (q <= 0 || q >= 1) continue; const a = -Math.PI / 2 + (R(i + 9) - .5) * 2.9, r = (300 + R(i + 3) * 460) * (1 - (1 - q) ** 3), x = X + Math.cos(a) * r * (v ? .72 : 1.25), y = Y + Math.sin(a) * r * .8 + q * q * 420; at(x, y, () => { const w = [P.yarn, '#ffc531', P.roof[1], '#fff', P.hill[1]][i % 5]; if (i % 3 === 0) cut(heart(0, 0, 17), w, .5); else if (i % 3 === 1) cut(star(0, 0, 18, 5, .5), w, .5); else cut(rr(-7, -15, 14, 30, 3), w, .5); }, 1, q * 8 * (R(i) - .5) + i); }
    person('gran', X - dx, g + (1 - u) * 600, k, { joy, look: .9, armR: 1.75 + W, bendR: -.1, armL: .4 }); person('student', X + dx, g + up(.3, .85), k, { joy, look: -.9, armL: 1.75 + W, bendL: -.1, armR: .4 });
    const e = seg(t, 1, 1.5), op = back(seg(t, 1.9, 2.4)), s = v ? 1.25 : 1.12, fl = Math.sin(T * 2.4) * 6;
    pop(X, Y + 60 + fl, e, () => {
      cut(poly([[-160, -96], [160, -96], [160, 100], [-160, 100]], 5, 3), '#f3c98c', 1.6); if (op > 0) { at(0, -96, () => { c.scale(1, -op); cut(poly([[-160, 0], [160, 0], [0, 118]]), '#e5b06a', .8); });
        at(-62, -70 - op * 86, () => { cut(rr(-74, -76, 148, 176, 8), '#fffdf6', 1); at(0, -8, () => sign.heart(42 + Math.sin(tq * 8) * 3)); }, 1, -.1); [[52, 116], [104, 78], [88, 150]].forEach(([x, h], i) => at(x, -60 - back(seg(t, 2.1 + i * .16, 2.6 + i * .16)) * h, () => { cut(el(0, 0, 36), '#ffc531', .9); c.strokeStyle = '#d9920e'; c.lineWidth = 5; c.stroke(el(0, 0, 26)); c.fillStyle = '#d9920e'; c.fill(star(0, 0, 14, 5, .5, -1.57)); }, 1, jit(i + 90, .1))); }
      cut(poly([[-160, -96], [0, 20], [160, -96], [160, 100], [-160, 100]], 5, 3), '#f7d7a3', 1); if (op <= 0) cut(poly([[-160, -96], [160, -96], [0, 26]]), '#eabb78', .8);
      yarn([[-164, 58], [-60, 50], [60, 60], [164, 52]], 1, { w: 13 }); yarn([[0, 56], [-54, 18], [-66, 66], [0, 56], [54, 18], [66, 66], [0, 56]], 1, { w: 13 }); 
    }, jit(3, .012), s);
    const b = V.badge; if (b && t > 2.7) { const q = seg(t, 2.7, 2.95), z = mix(2.1, 1, q); at(X, v ? 505 : 640, () => { c.globalAlpha = q; const f = `900 ${v ? 62 : 54}px ${V.font}`; c.font = f; const w = Math.min(c.measureText(b).width, v ? 640 : 700), h = v ? 116 : 98; for (const m of [-1, 1]) cut(poly([[m * (w / 2 + 6), -h * .32], [m * (w / 2 + 104), -h * .32], [m * (w / 2 + 76), h * .14], [m * (w / 2 + 104), h * .6], [m * (w / 2 + 6), h * .6]]), '#b92f1c', .8); cut(rr(-w / 2 - 44, -h / 2, w + 88, h, 12), P.yarn, 1.3); c.setLineDash([12, 10]); c.strokeStyle = 'rgba(255,255,255,.65)'; c.lineWidth = 3; c.stroke(rr(-w / 2 - 34, -h / 2 + 10, w + 68, h - 20, 7)); c.setLineDash([]); c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(b, 0, 4, w); c.globalAlpha = 1; }, z, -.03 + jit(8, .006)); }
  };
  const TOWN = [[-.42, 0, 150, 130, 0, 0], [-.27, .02, 120, 190, 2, 1], [-.12, 0, 160, 120, 3, 2], [.05, .02, 130, 170, 4, 3], [.2, 0, 170, 126, 1, 4], [.37, .02, 128, 186, 5, 0], [-.35, 1, 170, 150, 4, 1], [-.17, 1.03, 140, 200, 1, 3], [.16, 1.03, 150, 176, 0, 1], [.35, 1, 176, 146, 2, 2]];
  const S5 = t => { // まちのインフラ
    const v = V.v, g = v ? 1120 : 446, X = V.W / 2, z = mix(v ? 1.35 : 1.4, 1, io(seg(T, 0, 3.6))), on = t > 5; bg(P.night[0]); for (let i = 0; i < 46; i++) { const x = R(i) * V.W, y = R(i + 70) * (v ? 1000 : 420), b = R(i + Math.floor(tq * 3)) > .25; c.fillStyle = b ? '#ffeeb0' : '#8fa0d8'; c.fill(i % 5 ? el(x, y, 3 + R(i) * 3) : star(x, y, 11, 4, .35)); }
    at(v ? 742 : 1440, v ? 762 : 116, () => { cut(el(0, 0, 56), '#ffe9a6', 1.4); c.fillStyle = P.night[0]; c.fill(el(-24, -14, 47)); });
    c.save(); c.translate(X, g + 200); c.scale(z, z); c.translate(-X, -g - 200); const Z0 = Z; Z *= z; const sp = v ? 1.02 * V.W * 1.0 : V.W, ry = v ? 250 : 168, k = v ? 1.04 : .92;
    const H = TOWN.map(([x, r, w, h, a, b], i) => { const row = r >= 1 ? 1 : 0; return { x: X + x * sp * (v ? 1.02 : .98), y: g + 34 + r * ry + (row ? 0 : 0), w: w * k * (v ? .92 : 1.08), h: h * k, o: { col: P.house[a], rc: P.roof[b], roof: ['', 'flat', '', 'dome', ''][(i * 3 + 1) % 5], chim: i % 3 === 0, cols: w > 145 ? 3 : 2, rows: h > 160 ? 3 : 2, seed: i * 5 + 2, night: 1, stripe: i % 4 === 1 }, row }; });
    const F = { x: X, y: g + 34 + ry * 1.12, w: v ? 250 : 270, h: 150 * k, o: { col: P.house[0], rc: P.roof[0], cols: 4, rows: 2, sign: 1, rh: 96, seed: 44, night: 1, signS: .92 }, row: 1 };
    const order = [F, H[7], H[6], H[0], H[1], H[2], H[3], H[4], H[5], H[9], H[8]], n = order.length, t1 = .9, t2 = 5.1, lit = i => c01((t - (t1 + (t2 - t1) * i / n)) / .5), hop = i => { const q = (t - (t1 + (t2 - t1) * i / n)) / .4, w = on ? Math.max(0, Math.sin((t - 5) * 5 - i * .7)) * 9 : 0; return (q > 0 && q < 1 ? Math.sin(q * Math.PI) * 20 : 0) + w; }, dr = (h, i) => house(h.x, h.y, h.w, h.h, h.o, 1, lit(i), hop(i));
    hills(g - 40, 130, P.night[1], 5); hills(g + 26, 40, P.night[2], 12); order.forEach((h, i) => h.row || dr(h, i)); hills(g + ry * .76, 46, mixc(P.land, P.night[1], .45), 17); order.forEach((h, i) => h.row && dr(h, i)); hills(g + ry * 1.28 + 14, 26, mixc(P.land, P.night[1], .18), 27);
    const tip = (h, i) => [h.x, h.y - h.h - (h.o.roof === 'flat' ? 30 : h.o.roof === 'dome' ? h.h * .4 : (h.o.rh || h.h * .4)) - 4 - hop(i)], pts = order.map(tip), line = [[X, F.y + 10], pts[0]]; for (let i = 1; i < n; i++) { const a = pts[i - 1], b = pts[i]; line.push([(a[0] + b[0]) / 2, Math.max(a[1], b[1]) + 14], b); } line.push([(pts[n - 1][0] + pts[0][0]) / 2, Math.max(pts[n - 1][1], pts[0][1]) + 10], pts[0]);
    const p = seg(t, t1 - .3, t2 + .2); yarn(line, p, { w: 8, col: on ? '#ffd23f' : P.yarn, glow: on, ball: 22 }); for (let i = 0; i < n; i++) if (lit(i) > 0) pop(pts[i][0], pts[i][1], lit(i) * 1, () => cut(heart(0, 0, 15), on ? '#ffd23f' : '#fff', .5));
    const team = ['pony', 'gramp', 'mama', 'staff', 'gran', 'student', 'curl', 'work'], fy = v ? 1568 : 730, sc = v ? .64 : .62, m = v ? 5 : 8, cast = v ? ['pony', 'gramp', 'staff', 'gran', 'student'] : team; Z = Z0; c.restore();
    if (on) for (let i = 0; i < 26; i++) { const q = ((t - 5) * .22 + R(i)) % 1, x = R(i + 30) * V.W + Math.sin(q * 9 + i) * 30, y = q * V.H * 1.05 - 30; at(x, y, () => cut(i % 2 ? rr(-6, -11, 12, 22, 3) : heart(0, 0, 11), [P.yarn, '#ffd23f', P.house[2], '#fff', P.house[4]][i % 5], .4), 1, q * 10 + i); }
    const G = (i) => [V.W * (.5 + (i - (m - 1) / 2) * (v ? .185 : .115)), fy]; cast.forEach((w, i) => { const u = back(seg(t, 2.6 + i * .16, 3.2 + i * .16)), [x, y] = G(i), old = CAST[w].old, j = on ? Math.max(0, Math.sin(tq * 6 - i * .8)) * 26 : 0; if (u > 0) person(w, x, y + (1 - u) * 380, sc * (v ? 1.12 : 1), { sit: old, chair: old, joy: on, armL: old ? 1.1 : 1.05, armR: old ? 1.1 : 1.05, bendL: .1, bendR: .1, hop: old ? j * .25 : j }); });
    const four = [['bolt', 1], ['drop', 1.5], ['road', 2], ['heart', 4.7]], big = v ? 78 : 74; four.forEach(([nm, t0], i) => { const q = seg(t, t0, t0 + .55); if (q <= 0) return; const last = i === 3, x = v ? [122, 306, 490, 730][i] : X + (i - 1.5) * 232 + (last ? 24 : 0), y = v ? 520 : 170, L = y + 60, sw = Math.sin((T - t0) * 3.4) * .16 * Math.exp(-(T - t0) * .8) + Math.sin(T * 1.1 + i) * .015; at(x, -60 - (1 - back(q)) * L, () => { c.strokeStyle = 'rgba(255,255,255,.5)'; c.lineWidth = 3; c.stroke(ln(0, 0, 0, L - big)); at(0, L, () => { if (last) { c.shadowColor = '#ffd23f'; c.shadowBlur = 40 * Z; c.fillStyle = '#ffd23f'; c.fill(star(0, 0, big * 1.42, 16, .84, tq * .5)); flat(); } cut(el(0, 0, big), '#fffdf6', 1.4); sign[nm](big * .6); }, last ? 1.14 + Math.sin(tq * 6) * .03 : 1); }, 1, sw); });
  };
  const mixc = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(mix(parseInt(a.slice(i, i + 2), 16), parseInt(b.slice(i, i + 2), 16), k)).toString(16).padStart(2, '0')).join('');
  const SC = [S1, S2, S3, S4, S5];

  /* ---- 言葉の帯 ---- */
  /** 読点や言葉の切れ目を選んで n 行に分ける。[行, きれいさ] */
  function lines(s, f, n) {
    if (/\n/.test(s)) return [s.split('\n').map(x => x.trim()).filter(Boolean), 0]; if (n === 1) return [[s], 0];
    if (!/[ぁ-んァ-ヶ一-龠]/.test(s)) return [balance(s, f, tw(s, f) / n * 1.25), 0];
    const g = [...s], cost = i => { const a = g[i - 1], b = g[i]; if (NO_START.test(b) || NO_END.test(a)) return 99; if (/[、。！？!?]/.test(a)) return 0; return /[ぁ-ん」）]/.test(a) && /[一-龠ァ-ヶ「（0-9]/.test(b) ? 1 : 6; };
    let best = [[s], 1e9]; const go = (from, left, out, c0) => { if (left === 1) { const L = [...out, g.slice(from).join('')], w = L.map(x => tw(x, f)), sc = c0 * .12 + (Math.max(...w) - Math.min(...w)) / Math.max(...w) * .8; if (sc < best[1]) best = [L, sc]; return; } for (let i = from + 2; i < g.length - 1; i++) { const k = cost(i); if (k < 99) go(i, left - 1, [...out, g.slice(from, i).join('')], c0 + k); } };
    if (g.length < 60) go(0, n, [], 0); return best[0].length > 1 ? best : [balance(s, f, tw(s, f) / n * 1.25), 0];
  }
  function strip(text, t, end, small) {
    if (!text || t < 0) return; const v = V.v, max = v ? 700 : 1240; let s = v ? 76 : 72, L; for (; s >= 30; s -= 2) { const f = `900 ${s}px ${V.font}`; for (const n of v ? (s > 58 ? [1, 2] : [1, 2, 3]) : s > 50 ? [1] : [1, 2]) { L = lines(text, f, n)[0]; if (L.every(l => tw(l, f) <= max)) break; L = null; } if (L) break; } if (!L) { s = 30; L = balance(text, `900 30px ${V.font}`, max); } const f = `900 ${s}px ${V.font}`, lh = s * 1.32, w = Math.max(...L.map(l => tw(l, f)), small ? 300 : 0) + 110, sh = small ? 46 : 0, h = L.length * lh + 44 + sh, x = V.W / 2, y = v ? Math.max(212, 96 + h / 2) : Math.min(808, 884 - h / 2);
    const i = back(seg(t, 0, .45)), o = end ? io(seg(t, end - .3, end)) : 0; c.save(); c.translate(x - (1 - i) * V.W * .8 + o * V.W * .9, y); c.rotate(jit(5, .004) - .008); const p = new Path2D(); p.moveTo(-w / 2, -h / 2); p.lineTo(w / 2, -h / 2 + 4); for (let k = 0, n = Math.round(h / 22); k < n; k++) p.lineTo(w / 2 + (k % 2 ? 0 : 13), -h / 2 + (k + .5) * h / n); p.lineTo(w / 2, h / 2); p.lineTo(-w / 2, h / 2 - 4); for (let k = 0, n = Math.round(h / 22); k < n; k++) p.lineTo(-w / 2 - (k % 2 ? 0 : 13), h / 2 - (k + .5) * h / n); p.closePath(); cut(p, '#fffdf6', 1.7, .34);
    c.font = f; c.fillStyle = '#2b2431'; c.textAlign = 'left'; c.textBaseline = 'middle'; let k = 0; L.forEach((l, j) => { let X = -tw(l, f) / 2, pre = ''; for (const g of l) { const q = seg(t, .25 + k * .035, .6 + k * .035); k++; const gx = X + tw(pre + g, f) - tw(g, f), gy = -h / 2 + 24 + lh * (j + .5); pre += g; if (q <= 0) continue; const b = back(q); c.save(); c.translate(gx + tw(g, f) / 2, gy + (1 - b) * 30); c.scale(1, Math.max(.01, b)); c.fillText(g, -tw(g, f) / 2, 0); c.restore(); } });
    if (small) { c.globalAlpha = seg(t, .9, 1.3); c.font = `700 32px ${V.font}`; c.textAlign = 'center'; c.fillStyle = '#6a5a62'; c.fillText(small, 0, h / 2 - 40, w - 80); c.globalAlpha = 1; } c.restore();
  }

  let grain; const paper = () => { if (grain) return grain; const g = document.createElement('canvas'); g.width = g.height = 256; const q = g.getContext('2d'), d = q.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const n = 226 + (R(i * .37) - .5) * 46; d.data.set([n, n, n, 255], i * 4); } q.putImageData(d, 0, 0); q.strokeStyle = '#fff'; q.globalAlpha = .35; q.lineWidth = .7; for (let i = 0; i < 130; i++) { const x = R(i) * 256, y = R(i + 200) * 256; q.beginPath(); q.moveTo(x, y); q.quadraticCurveTo(x + 9, y + (R(i + 3) - .5) * 14, x + (R(i + 7) - .5) * 34, y + (R(i + 5) - .5) * 34); q.stroke(); } return grain = g; };
  /** o: { caps, badge, org, pal, art（言葉の帯なし）, loop（最後から最初へつなぐ）, lang } */
  function draw(ctx, w, h, t, o = {}) {
    const caps = o.caps || CAPS, v = h > w; c = ctx; T = t; used = 0; P = PALS[o.pal] || PALS[0]; V = { W: v ? 900 : 1600, H: v ? 1600 : 900, v, badge: o.badge ?? BADGE, font: (ALT[o.lang] || {})[F.maru] || F.maru }; Z = w / V.W;
    c.save(); c.setTransform(Z, 0, 0, Z, 0, 0); c.lineCap = c.lineJoin = 'round'; const TR = .5; let i = AT.findIndex(a => t < a) - 1; if (i < 0) i = 4;
    const run = (n, u) => { const keep = T; T = u; tq = Math.floor(u * 12 + 1e-6) / 12; c.save(); SC[n](tq); c.restore(); if (!o.art) { if (n < 4) strip(caps[n], tq - .35, 0); else { strip(caps[4], tq - .35, 4.15); strip(caps[5], tq - 4.7, 0, o.org); } } T = keep; };
    const loc = t - AT[i] + (i || o.loop ? TR : 0), left = AT[i + 1] - t; run(i, loc); // すべりこむ間に動き始めているので、その分だけ進める
    if (left < TR && (i < 4 || o.loop)) { // 次の場面の紙が、横からすべりこむ
      const q = io(1 - left / TR), n = (i + 1) % 5, x = V.W * (1 - q) - 40 * q, e = new Path2D(), m = v ? 16 : 9; e.moveTo(V.W + 60, -60); e.lineTo(x, -60); for (let k = 0; k < m; k++) { const d = V.H / m; e.quadraticCurveTo(x - 58, (k + .5) * d, x, (k + 1) * d); } e.lineTo(x, V.H + 60); e.lineTo(V.W + 60, V.H + 60); e.closePath(); shade(3, .4); c.fillStyle = '#fffaf0'; c.fill(e); flat(); c.save(); c.translate(14, 0); c.clip(e); c.translate(x * .35, 0); run(n, TR - left); c.restore();
    }
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'multiply'; c.globalAlpha = .3; c.fillStyle = c.createPattern(paper(), 'repeat'); c.fillRect(0, 0, w, h); c.restore();
  }
  /** 同じ値なら同じ絵。むだな描きなおしを省く */
  const stamp = (t, o = {}) => { let i = AT.findIndex(a => t < a) - 1; if (i < 0) i = 4; return (AT[i + 1] - t < .5 && (i < 4 || o.loop)) || (i === 4 && t - AT[4] < 3.7) || i === 2 ? t : Math.floor((t - AT[i]) * 12 + 1e-6) + i * 1000; };
  const text = o => [...(o.caps || CAPS), o.badge ?? BADGE, o.org || ''].join('');
  /** 書体がそろうまで待つ */
  const ready = o => { const a = ALT_CSS[o && o.lang]; return Promise.all([loadFonts('film', 'Zen+Maru+Gothic:wght@700;900', ['900 20px "Zen Maru Gothic"', '700 20px "Zen Maru Gothic"'], text(o || {})), a && loadFonts('alt' + a[0], a[0], a[1], text(o || {}))]); };
  /* ---- 紙面に貼る場面。言葉の帯がない絵を、下を少し切って使う ---- */
  const STILL = [3.2, 9.4, 15.6, 20.9, 29.4], CROP = 790 / 1600, kept = new Map();
  function still(i, o) {
    const key = JSON.stringify([i, o.pal, i === 3 ? o.badge : '', o.lang, document.fonts.check('900 20px "Zen Maru Gothic"', o.badge || 'あ')]); let cv = kept.get(key);
    if (!cv) { const f = document.createElement('canvas'); f.width = 1600; f.height = 900; draw(f.getContext('2d'), 1600, 900, STILL[i], { ...o, art: true }); cv = document.createElement('canvas'); cv.width = 1600; cv.height = 790; cv.getContext('2d').drawImage(f, 0, 0); f.width = 0; if (kept.size > 14) kept.clear(); kept.set(key, cv); }
    return cv;
  }
  const fresh = () => ({ caps: [...CAPS], badge: BADGE, org: '', pal: 0, tall: false }), str = (x, d, n) => typeof x === 'string' ? x.slice(0, n) : d;
  /** 保存してあった設定を、壊れていても使える形にする */
  const tidy = j => { const d = fresh(); j = j && typeof j === 'object' ? j : {}; return { caps: d.caps.map((x, i) => str(j.caps && j.caps[i], x, 80)), badge: str(j.badge, d.badge, 40), org: str(j.org, '', 40), pal: PALS[j.pal] ? +j.pal : 0, tall: !!j.tall }; };
  const api = { DUR, AT, CAPS, BADGE, PALS, STILL, CROP, draw, ready, stamp, still, fresh, tidy, set: fresh(),
    /** 手順書につけるページの言葉。訳した手順書は、訳した言葉を使う */
    of: d => ({ ...api.set, ...(d.filmText ? { caps: d.filmText.caps, badge: d.filmText.badge } : {}), lang: d.lang }) };
  return api;
})();
