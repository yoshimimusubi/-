// 手描きの絵。緑の線が少しずつゆれ、描きながら色がつく。人・小物・文字と、画面で使う小さな動きをここにまとめる。
// PEN.begin(ctx, 幅の単位, 秒) のあと、PEN の道具（ink, man, ring, word …）で描く。同じ秒なら同じ絵になる。
const PEN = (() => {
  const TAU = Math.PI * 2, sin = Math.sin, cos = Math.cos, C = { ink: '#3d7a32', lime: '#b4d44f', skin: '#ffe2bb', slate: '#8fabbd', pink: '#ffacce', yel: '#fbc244', gray: '#dcdedc', bro: '#dc9562', per: '#a5b5e0', navy: '#3a4f68', red: '#f2553f', wht: '#fffef8', blk: '#45403c', mint: '#bfe4d2', cream: '#faf4dc', sky: '#d8eef5', deep: '#2f5f27' };
  const c01 = x => x < 0 ? 0 : x > 1 ? 1 : x, seg = (t, a, b) => c01((t - a) / (b - a)), io = x => { x = c01(x); return x * x * (3 - 2 * x); }, back = x => { x = c01(x) - 1; return x * x * (2.7 * x + 1.7) + 1; }, mix = (a, b, x) => a + (b - a) * x, out = x => 1 - (1 - c01(x)) ** 3, R = n => { const s = sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
  let c, T = 0, boil = 0, seed = 0, pr = 1, halo = null, made = null, use = 0, INK = C.ink, LW = 6, font = 'sans-serif', plain = false;

  /* ---- 線 ---- */
  class Q { // 点の列で持つ線。描くたびに少しゆらす
    constructor() { this.s = []; }
    M(x, y) { this.s.push([[x, y]]); this.x = x; this.y = y; return this; }
    put(n, f) { const p = this.s[this.s.length - 1]; for (let i = 1; i <= n; i++) p.push(f(i / n)); [this.x, this.y] = p[p.length - 1]; return this; }
    L(x, y) { const a = this.x, b = this.y; return this.put(Math.max(1, Math.ceil(Math.hypot(x - a, y - b) / 11)), u => [a + (x - a) * u, b + (y - b) * u]); }
    q(h, k, x, y) { const a = this.x, b = this.y; return this.put(Math.max(3, Math.ceil((Math.hypot(h - a, k - b) + Math.hypot(x - h, y - k)) / 10)), u => { const v = 1 - u; return [v * v * a + 2 * v * u * h + u * u * x, v * v * b + 2 * v * u * k + u * u * y]; }); }
    b(h, k, m, n, x, y) { const a = this.x, d = this.y; return this.put(Math.max(4, Math.ceil((Math.hypot(h - a, k - d) + Math.hypot(m - h, n - k) + Math.hypot(x - m, y - n)) / 11)), u => { const v = 1 - u; return [v * v * v * a + 3 * v * v * u * h + 3 * v * u * u * m + u * u * u * x, v * v * v * d + 3 * v * v * u * k + 3 * v * u * u * n + u * u * u * y]; }); }
    e(x, y, a, b = a, r = 0, f = 0, g = TAU) { const p = u => { const q = f + (g - f) * u, X = cos(q) * a, Y = sin(q) * b; return [x + X * cos(r) - Y * sin(r), y + X * sin(r) + Y * cos(r)]; }; this.M(...p(0)); this.put(Math.max(7, Math.ceil(Math.abs(g - f) * Math.max(a, b) / 10)), p); if (g - f > 6.28) this.z(); return this; }
    z() { const p = this.s[this.s.length - 1]; if (Math.hypot(p[0][0] - this.x, p[0][1] - this.y) > 1) this.L(...p[0]); p.closed = true; return this; }
    path(sd, amp, upto = 1) {
      const o = new Path2D(); for (const p of this.s) { let d = 0, n = upto >= 1 ? p.length : Math.max(1, Math.ceil(p.length * upto)), px = p[0][0], py = p[0][1]; for (let i = 0; i < n; i++) { const [x, y] = p[i]; d += Math.hypot(x - px, y - py); px = x; py = y; const k = d * .05 + sd * 1.7 + boil * 2.3, X = x + amp * (sin(k) + .55 * sin(k * 2.3 + sd)), Y = y + amp * (cos(k * .9 + sd * .7) + .55 * sin(k * 1.9 + 1)); i ? o.lineTo(X, Y) : o.moveTo(X, Y); } if (p.closed && upto >= 1) o.closePath(); }
      return o;
    }
  }
  const P = () => new Q(), el = (x, y, a, b, r) => P().e(x, y, a, b, r), ln = (...a) => { const p = P().M(a[0], a[1]); if (a.length === 6) return p.q(a[2], a[3], a[4], a[5]); for (let i = 2; i < a.length; i += 2) p.L(a[i], a[i + 1]); return p; }, poly = (...a) => ln(...a).z();
  const rr = (x, y, w, h, r) => { r = Math.min(r, w / 2, h / 2); return P().M(x + r, y).L(x + w - r, y).q(x + w, y, x + w, y + r).L(x + w, y + h - r).q(x + w, y + h, x + w - r, y + h).L(x + r, y + h).q(x, y + h, x, y + h - r).L(x, y + r).q(x, y, x + r, y).z(); };
  /** 若葉。足もと (x, y + s) から2枚の葉がひらく */
  const leafQ = (x, y, s) => P().M(x - s * .1, y + s).L(x - s * .08, y + s * .3).q(x - s * 1.1, y + s * .3, x - s * 1.1, y - s * .6).q(x - s * .15, y - s * .6, x, y + s * .02).q(x + s * .1, y - s * .95, x + s * 1.2, y - s * .95).q(x + s * 1.2, y + s * .25, x + s * .1, y + s * .3).L(x + s * .1, y + s).z();
  const starQ = (x, y, r, n = 5, k = .5, a = -1.57) => { const p = P(); for (let i = 0; i < n * 2; i++) { const q = a + i * Math.PI / n, m = i % 2 ? r * k : r; i ? p.L(x + cos(q) * m, y + sin(q) * m) : p.M(x + cos(q) * m, y + sin(q) * m); } return p.z(); };
  /** 色をぬって、線を引く。pr（描き進み）が1未満のときは、線が途中まで走り、色はあとからつく */
  function ink(q, fill, o = {}) {
    const sd = ++seed, a = (o.amp ?? 1.5), p = c01(pr); if (p <= 0) return; const w = o.w ?? LW, whole = made && !halo ? made[use++] : q.path(sd, a); if (made && halo) made.push(whole);
    c.lineCap = c.lineJoin = 'round';
    if (halo) { c.strokeStyle = c.fillStyle = halo; c.lineWidth = (w || 0) + 16; if (p >= 1) c.stroke(whole); if (fill && p >= 1) c.fill(whole); return; }
    if (fill) { const k = seg(p, .5, .95); if (k > 0) { const g = c.globalAlpha; c.globalAlpha = g * k * (o.a ?? 1); c.fillStyle = fill; c.fill(whole); c.globalAlpha = g; } }
    if (w) { c.strokeStyle = o.c || INK; c.lineWidth = w; c.stroke(p < 1 ? q.path(sd, a, p) : whole); }
  }
  const line = (q, w, col) => ink(q, null, { w, c: col }), dot = (x, y, r, col) => ink(el(x, y, r), col, { w: 0, amp: .5 });
  /** 手足や棒。太い線に、緑のふちをつける */
  function limb(q, w, col) { const sd = ++seed, p = c01(pr); if (p <= 0) return; const s = made && !halo ? made[use++] : q.path(sd, 1.2, p); if (made && halo) made.push(s); c.lineCap = c.lineJoin = 'round'; if (halo) { c.strokeStyle = halo; c.lineWidth = w + LW * 2 + 16; c.stroke(s); return; } c.strokeStyle = INK; c.lineWidth = w + LW * 2; c.stroke(s); c.strokeStyle = p < 1 ? '#fffef8' : col; c.lineWidth = w; c.stroke(s); }
  const at = (x, y, fn, s = 1, r = 0) => { c.save(); c.translate(x, y); if (r) c.rotate(r); if (s !== 1) { const [a, b] = Array.isArray(s) ? s : [s, s]; c.scale(a || .001, b || .001); } fn(); c.restore(); };
  const pop = (x, y, p, fn, s = 1, r = 0) => { if (p > 0) at(x, y, fn, Math.max(.001, back(p)) * s, r + (1 - c01(p)) * .4); };
  /** p まで描き進めた状態で描く */
  const drawn = (p, fn) => { const k = pr; pr = Math.min(k, p); if (pr > 0) fn(); pr = k; };
  /** 地の色から浮かせるため、まわりに白いふちをつける */
  const edged = (fn, col = C.wht) => { if (halo) return fn(); const s = seed, m = made, u = use; made = []; use = 0; halo = col; fn(); halo = null; seed = s; fn(); made = m; use = u; }; // 線の形は、1回めに作ったものを2回めにも使う
  /** 絵の番号を決めて描く。前後の絵の数が変わっても、線のゆれ方が変わらない */
  const keyed = (n, fn) => { const s = seed; seed = n * 1000; fn(); seed = s; };

  /* ---- 文字 ---- */
  function word(s, x, y, size, o = {}) { // p で1字ずつ書かれていく
    s = String(s || ''); if (!s) return 0; const f = `${o.fw || 400} ${size}px ${o.font || font}`; c.save(); c.font = f; const w = tw(s, f), k = o.max && w > o.max ? o.max / w : 1, p = o.p ?? 1, g = chars(s), n = g.length, step = Math.min(.09, 1 / n), len = n * step + .25; c.translate(x, y); c.scale(k, k); c.textBaseline = 'middle'; c.textAlign = 'left'; let pre = ''; const X0 = o.al === 'l' ? 0 : -w / 2;
    const u = p * len, draw = pass => { pre = ''; g.forEach((ch, i) => { const q = c01((u - i * step) / .25), gx = X0 + tw(pre + ch, f) - tw(ch, f), cw = tw(ch, f); pre += ch; if (q <= 0) return; const b = back(q); c.save(); c.translate(gx + cw / 2, (1 - b) * size * .4 + (o.wave ? sin(T * 5 - i * .6) * size * .05 : 0)); c.rotate((R(i + boil * 7) - .5) * .02 + (1 - q) * -.2); c.scale(b, b); if (pass) { c.strokeStyle = o.halo || C.wht; c.lineJoin = 'round'; c.lineWidth = o.hw || size * .24; c.strokeText(ch, -cw / 2, 0); } else { c.fillStyle = o.c || C.deep; c.fillText(ch, -cw / 2, 0); } c.restore(); }); };
    if (o.halo !== 0) draw(1); draw(0); c.restore(); return w * k;
  }
  /** 蛍光ペンの線 */
  const marker = (x, y, w, h, p, col = C.lime) => { if (p <= 0) return; c.save(); c.globalAlpha *= .75; c.strokeStyle = col; c.lineCap = 'round'; c.lineWidth = h; const q = P().M(x - w / 2, y + 3).q(x, y - 7, x + w / 2, y); c.stroke(q.path(5, 2, p)); c.restore(); };

  /* ---- 人 ---- */
  const CAST = {
    nao: { hair: 'short', hc: C.blk, top: C.slate, leg: C.navy }, haru: { hair: 'puff', hc: '#e6e6e6', top: C.pink, leg: '#a9a6b8', old: 1 }, gen: { hair: 'side', hc: '#dfe0df', top: C.per, leg: '#8d8577', old: 1, glass: 1 }, sato: { hair: 'bun', hc: C.bro, top: C.yel, apron: C.lime, leg: C.navy },
    mio: { hair: 'long', hc: '#6b4b3e', top: C.gray, leg: '#7c93c9' }, ken: { hair: 'part', hc: C.blk, top: C.navy, suit: 1, leg: '#4a5565' }, rin: { hair: 'pony', hc: '#b8683d', top: C.lime, leg: '#7c93c9' }, joe: { hair: 'curl', hc: '#5a4236', top: C.red, leg: '#6d7c8d', skin: '#e7b086' },
  };
  /** 手を貸しに来る猫。足もとが (x, y)。paw で片手をあげる */
  const neko = (x, y, s, o = {}) => at(x, y - (o.hop || 0) * s, () => keyed(640, () => edged(() => {
    const col = '#f3b168', dk = '#cf8436', w = o.paw ? sin(T * 7) * 7 : 0; limb(P().M(28, -14).q(80, -4, 66 + sin(T * 3) * 6, -54), 10, col); ink(el(0, -38, 38, 40), col); ink(el(0, -32, 19, 24), C.wht, { w: 0 });
    ink(el(-18, -4, 15, 9), C.wht); ink(el(18, -4, 15, 9), C.wht); limb(ln(-24, -50, -25, -20), 12, col); if (!o.paw) limb(ln(24, -50, 25, -20), 12, col);
    ink(P().M(-40, -96).L(-38, -146).L(-15, -128).L(15, -128).L(38, -146).L(40, -96).q(40, -62, 0, -62).q(-40, -62, -40, -96).z(), col); for (const k of [-10, 0, 10]) line(ln(k, -124, k * .8, -112), 4.5, dk);
    for (const m of [-1, 1]) { if (o.paw) line(ln(m * 16 - 7, -92, m * 16, -99, m * 16 + 7, -92), 4, C.blk); else dot(m * 16, -94, 4.6, C.blk); ink(el(m * 27, -81, 6, 4), C.pink, { w: 0 }); line(ln(-m * 1, -80, m * 5, -74, m * 10, -79), 3.5, C.blk); } ink(poly(-5, -88, 5, -88, 0, -82), C.red, { w: 0 });
    if (o.paw) { limb(ln(26, -56, 56, -112 + w), 13, col); ink(el(58, -118 + w, 13, 12), C.wht); }
  })), s);
  /** 2本の骨で手足をつなぐ。(x,y) から (hx,hy) まで。bend は曲がる向き */
  const bone = (x, y, hx, hy, L, bend) => { let dx = hx - x, dy = hy - y, d = Math.hypot(dx, dy) || 1; if (d > L * 2 - 1) { const k = (L * 2 - 1) / d; dx *= k; dy *= k; d = L * 2 - 1; } const h = Math.sqrt(Math.max(0, L * L - d * d / 4)) * bend, mx = x + dx / 2 - dy / d * h, my = y + dy / 2 + dx / d * h; return [mx, my, x + dx, y + dy]; };
  /**
   * 足もとが (x, y)。hl / hr は手の位置（腰のまんなかから見た [横, 縦]）。
   * walk 歩く速さ（1秒あたりの歩数）、sit 車いす、look 顔の向き(-1〜1)、mood smile|open|joy|worry、hold 手に持つ物、run 走る
   */
  function man(who, x, y, s, o = {}) {
    const q = { ...CAST[who], ...o }, sk = q.skin || C.skin, id = who.charCodeAt(0) * 7 + who.charCodeAt(1), look = q.look || 0, ph = q.walk ? T * q.walk * Math.PI + (q.ph || id) : 0, w = q.walk ? 1 : 0, breath = sin(T * 2.2 + id) * 1.6, up = (w ? Math.abs(cos(ph)) * -(q.run ? 13 : 7) : 0) - (q.hop || 0), blink = (T * .37 + id * .13) % 1 > .965, sit = q.sit ? 26 : 0;
    const body = () => keyed(q.key ?? id, () => {
      const hipY = -84 + sit, sh = -168 + sit + breath * .6, H = -238 + sit + breath + (q.nod ? sin(T * 6) * 4 : 0), tilt = (q.tilt || 0) + look * .03;
      if (q.sit) { // 車いす
        line(ln(62, -128, 92, -138), 9); ink(rr(-60, -172, 120, 118, 22), '#7f98ab');
        for (const m of [-1, 1]) at(m * 66, -44, () => { ink(el(0, 0, 38, 44), null, { w: 11 }); ink(el(0, 0, 38, 44), null, { w: 4, c: C.gray }); const a = T * (q.roll || 0); for (const k of [0, 1, 2]) line(ln(cos(a + k * 1.05) * 30, sin(a + k * 1.05) * 36, -cos(a + k * 1.05) * 30, -sin(a + k * 1.05) * 36), 2.5); });
      }
      for (const m of [-1, 1]) { // 足
        const a = ph + (m > 0 ? Math.PI : 0), dir = q.dir || 1, big = q.run ? 44 : 27; let fx = m * 19 + (w ? sin(a) * big * dir : 0), fy = -10 - (w ? Math.max(0, cos(a)) * (q.run ? 30 : 15) : 0) - (q.hop && !w ? -Math.min(8, q.hop * .1) : 0); if (q.sit) { fx = m * 26; fy = -10; }
        const [kx, ky, ex, ey] = bone(m * 17, hipY, fx, fy, 38, (q.dir || m) * -1); limb(P().M(m * 17, hipY).q(kx, ky, ex, ey), 20, q.leg); ink(el(ex + (q.dir || m) * 7, ey + 4, 19, 10), q.shoe || '#f4efe2');
      }
      const H0 = q.hair;
      at(0, H, () => { if (H0 === 'long') ink(P().M(-60, -14).b(-84, 60, -70, 84, -58, 88).q(0, 104, 58, 88).b(70, 84, 84, 60, 60, -14).z(), q.hc); if (H0 === 'pony') ink(P().M(40, -40).b(110, -66, 120, 10, 88 + sin(T * 5 + id) * 7, 46).b(78, 20, 66, -4, 40, -10).z(), q.hc); if (H0 === 'bun') ink(el(8, -76, 27, 24), q.hc); if (H0 === 'puff') { const p = P(); for (let i = 0; i <= 8; i++) { const a = Math.PI * (.9 + i * .15), a2 = a + Math.PI * .075, r = 74, X = cos(a) * r, Y = sin(a) * (r - 6) - 2; i ? p.q(cos(a - Math.PI * .075) * (r + 24), sin(a - Math.PI * .075) * (r + 18) - 2, X, Y) : p.M(X, Y); } ink(p.q(70, 30, 0, 20).q(-70, 30, -70, 18).z(), q.hc); } if (H0 === 'curl') { const p = P(); for (let i = 0; i <= 9; i++) { const a = Math.PI * (.86 + i * .143), r = 70, X = cos(a) * r, Y = sin(a) * r - 2; i ? p.q(cos(a - .225) * (r + 25), sin(a - .225) * (r + 23) - 4, X, Y) : p.M(X, Y); } ink(p.q(60, 40, 0, 30).q(-60, 40, -66, 26).z(), q.hc); } }, 1, tilt);
      const bt = P().M(-31, sh - 10).q(0, sh - 22, 31, sh - 10).q(55, sh + 8, 53, hipY + 6).q(0, hipY + 20, -53, hipY + 6).q(-55, sh + 8, -31, sh - 10).z(); ink(bt, q.top);
      if (q.suit) { ink(poly(-13, sh - 14, 13, sh - 14, 0, sh + 26), C.wht, { w: 4 }); ink(poly(-5, sh - 8, 5, sh - 8, 7, sh + 24, 0, sh + 32, -7, sh + 24), C.red, { w: 3 }); line(ln(0, sh + 34, 0, hipY + 10), 4); }
      if (q.apron) { ink(rr(-32, sh + 14, 64, 78, 12), q.apron, { w: 4.5 }); ink(leafQ(0, sh + 44, 13), C.wht, { w: 3 }); } if (q.old) { line(ln(0, sh - 10, 0, hipY + 12), 4); for (const d of [0, 1]) dot(9, sh + 20 + d * 26, 4, C.wht); }
      const sw = w ? sin(ph) * 30 : 0, arm = (m, h) => { h = h || [m * (58 + (w ? 6 : 0)) + (w ? m * 0 + sw * m * .9 : breath * .5 * m), 4 + (w ? -Math.abs(sw) * .4 : breath)]; const X = m * 40, Y = sh + 6, L = h[1] < -80 ? 56 : 45, [ex, ey, hx, hy] = bone(X, Y, h[0], hipY + h[1], L, h[2] ?? (h[1] < -80 ? m : -m)); limb(P().M(X, Y).q(ex + (ex - (X + hx) / 2) * .5, ey + (ey - (Y + hy) / 2) * .5, hx, hy), 18, q.top); ink(el(hx, hy, 12.5), sk, { w: 5 }); return [hx, hy]; };
      const arms = () => { arm(-1, q.hl); arm(1, q.hr); }; if (!q.hold) arms();
      at(0, H, () => {
        for (const m of [-1, 1]) ink(el(m * 63, 8, 11, 14), sk); ink(P().M(-62, -4).b(-64, -78, 64, -78, 62, -4).b(62, 44, 30, 60, 0, 60).b(-30, 60, -62, 44, -62, -4).z(), sk);
        const fr = { short: () => P().M(-65, -4).b(-76, -84, 76, -84, 65, -4).q(58, -20, 52, -34).q(30, -20, 14, -36).q(-4, -18, -20, -36).q(-36, -18, -50, -30).q(-58, -16, -65, -4).z(), bun: () => P().M(-65, -2).b(-76, -84, 76, -84, 65, -2).q(56, -36, 20, -46).q(-20, -20, -52, -26).q(-60, -16, -65, -2).z(), long: () => P().M(-65, 10).b(-78, -86, 78, -86, 65, 10).q(56, -30, 8, -48).q(-6, -26, -48, -24).q(-58, -8, -65, 10).z(), part: () => P().M(-65, -4).b(-80, -88, 80, -82, 65, -4).q(60, -34, 30, -40).q(-16, -30, -34, -50).q(-44, -30, -55, -26).q(-60, -16, -65, -4).z(), pony: () => P().M(-65, 2).b(-76, -84, 76, -84, 65, 2).q(54, -38, 0, -44).q(-48, -38, -65, 2).z(), curl: () => P().M(-60, -14).q(-52, -44, -34, -28).q(-22, -50, -4, -30).q(12, -50, 26, -30).q(44, -46, 60, -14).b(66, -74, -66, -74, -60, -14).z() }[H0];
        if (fr) ink(fr(), q.hc); if (H0 === 'puff') { ink(P().M(-60, -18).q(-50, -46, -26, -34).q(-8, -54, 14, -36).q(40, -50, 60, -16).b(60, -74, -60, -74, -60, -18).z(), q.hc); } if (H0 === 'side') { for (const m of [-1, 1]) ink(P().M(m * 60, -30).q(m * 82, -26, m * 74, 2).q(m * 66, 14, m * 58, 4).z(), q.hc); line(ln(-16, -50, 0, -56, 14, -52), 4); }
        const lx = look * 15, E = C.blk, mood = q.mood || 'smile', shut = blink || mood === 'joy' || (q.old && mood !== 'open' && !q.awake);
        for (const m of [-1, 1]) { const X = m * 24 + lx, Y = 4; if (shut) line(ln(X - 9, Y + 3, X, Y - 7, X + 9, Y + 3), 5, E); else dot(X, Y, 5.6, E); ink(el(m * 38 + lx * .7, 23, 11, 7), '#ff9f97', { w: 0, a: .6 }); if (q.glass) { ink(el(X, Y, 17, 16), null, { w: 3.5 }); if (m > 0) line(ln(lx - 7, Y - 2, lx + 7, Y - 2), 3.5); } if (mood === 'worry') line(ln(X - 9, Y - 19 - m * 4, X + 9, Y - 19 + m * 4), 4, E); if (q.old) line(ln(X - 9, Y - 21, X, Y - 24, X + 9, Y - 21), 5, H0 === 'side' ? '#b9bab8' : '#c7c7c5'); }
        const my = 28; if (mood === 'open' || mood === 'joy') { const g = mood === 'joy' ? 1 : .35 + .65 * Math.abs(sin(T * 8 + id)); ink(P().M(lx - 14, my - 3).q(lx, my + 2, lx + 14, my - 3).q(lx + 10, my + 22 * g, lx, my + 22 * g).q(lx - 10, my + 22 * g, lx - 14, my - 3).z(), '#ef6a5d', { w: 4 }); } else if (mood === 'worry') line(ln(lx - 9, my + 8, lx, my - 1, lx + 9, my + 8), 4.5, E); else line(ln(lx - 11, my, lx, my + 11, lx + 11, my), 4.5, E);
        if (q.sweat) for (const [k, X] of [[0, 78], [.5, 92]]) { const u = (T * 1.6 + k) % 1; ink(el(X + u * 14, -40 + u * 26, 5, 9, -.5), '#8fd0ee', { w: 3 }); } if (q.hat) ink(poly(-26, -64, 26, -64, 0, -122), q.hat, { w: 5 });
      }, 1, tilt);
      if (q.hold) { q.hold(hipY); arms(); }
    });
    at(x, y + up * s, () => q.halo === 0 ? body() : edged(body, q.halo), [s * (q.flip ? -1 : 1) * (q.sq ? 1 / q.sq : 1), s * (q.sq || 1)], q.lean || 0);
  }

  /* ---- 小物。まんなかが (0,0)、だいたい半径60に入る大きさ ---- */
  const steam = (x, y, n = 2) => { for (let i = 0; i < n; i++) { const X = x + (i - (n - 1) / 2) * 20, w = 7 * sin(T * 4 + i * 2); line(P().M(X, y).q(X + 9 + w, y - 14, X, y - 26).q(X - 9 - w, y - 38, X + 2, y - 50), 4); } };
  const THING = {
    cup() { steam(0, -26); ink(el(0, 40, 54, 11), C.bro); ink(P().M(-34, -18).q(-32, 38, 0, 38).q(32, 38, 34, -18).z(), C.slate); ink(el(0, -18, 34, 9), '#a8c66c'); },
    plates() { const w = sin(T * 7) * 3; for (let i = 0; i < 4; i++) ink(el(w * i * .8, 34 - i * 19, 50, 12), [C.wht, C.mint, C.wht, C.pink][i]); },
    wash() { ink(el(4, 4, 44), C.wht); ink(el(4, 4, 27), C.sky, { w: 4 }); const a = T * 5, x = cos(a) * 24, y = sin(a) * 20; ink(rr(x - 22, y - 14, 44, 28, 9), C.yel); for (let i = 0; i < 6; i++) { const u = (T * .7 + i / 6) % 1; ink(el(-46 + R(i) * 96, 34 - u * 90, 5 + R(i + 9) * 7), C.wht, { w: 3 }); } },
    broom() { const a = sin(T * 6) * .28; at(0, -50, () => { limb(ln(0, 0, 0, 58), 7, C.bro); ink(poly(-14, 58, 14, 58, 32, 104, -32, 104), C.yel); for (const x of [-12, 2, 14]) line(ln(x * .6, 72, x, 98), 3); }, 1, a); for (let i = 0; i < 3; i++) { const u = (T * 1.6 + i / 3) % 1; ink(el(40 + u * 26, 46 - u * 18, 4 + u * 5), C.gray, { w: 2.5, a: 1 - u }); } },
    tray() { ink(rr(-60, 14, 120, 18, 9), C.bro); ink(P().M(-48, -14).q(-44, 14, -26, 14).q(-8, 14, -4, -14).z(), C.red); ink(el(-26, -14, 22, 6), C.wht, { w: 4 }); steam(-26, -24, 1); ink(rr(8, -10, 38, 24, 6), C.sky); },
    guitar() { at(0, 0, () => { limb(ln(16, -10, 58, -52), 9, C.bro); ink(P().M(-52, 22).b(-66, -4, -40, -22, -22, -18).b(-10, -40, 24, -34, 20, -6).b(38, 8, 26, 34, 4, 32).b(-8, 60, -42, 54, -52, 22).z(), '#efab5e'); ink(el(-8, 8, 11), C.blk, { w: 4 }); for (const d of [-4, 3]) line(ln(-34 + d, 32 + d, 50 + d, -46 + d), 2, C.wht); }, 1, sin(T * 9) * .05); THING.notes(); },
    notes() { for (let i = 0; i < 2; i++) { const u = (T * .8 + i * .5) % 1; at(44 + i * 8 + sin(u * 7) * 6, -34 - u * 26 + i * 40, () => { c.globalAlpha *= sin(u * Math.PI); line(ln(0, 0, 0, -26, 16, -30, 16, -4), 4); dot(-5, 1, 6, INK); dot(11, -3, 6, INK); }); } },
    crane() { const f = sin(T * 9) * 16; ink(poly(-10, 6, -50, -26, -28, 18), '#8fbf45'); ink(poly(10, 6, 56, -30, 26, 20), C.lime); ink(poly(56, -30, 40, -36, 44, -22), C.lime, { w: 4 }); ink(poly(-26, 16, 26, 16, 10, -46 - f, -6, -2), C.lime); line(ln(10, -46 - f, 4, 14), 3.5); },
    cards() { for (let i = 0; i < 3; i++) at((i - 1) * 24, Math.abs(i - 1) * 8, () => { ink(rr(-20, -34, 40, 62, 6), C.wht); [() => ink(leafQ(0, -2, 15), C.lime, { w: 0 }), () => ink(starQ(0, -2, 15), C.yel, { w: 0 }), () => ink(el(0, -2, 11), C.slate, { w: 0 })][i](); }, 1, (i - 1) * .24 + sin(T * 3 + i) * .06); },
    nail() { at(0, 0, () => { ink(rr(-13, -62, 26, 56, 8), C.navy); ink(rr(-34, -8, 68, 62, 16), C.pink); line(ln(-18, 12, -18, 34), 6, C.wht); }, 1, .16 + sin(T * 4) * .08); for (const [x, y, k] of [[-44, -30, 0], [48, -14, 2]]) ink(starQ(x, y, 10 + 5 * sin(T * 5 + k), 4, .3), C.yel, { w: 3 }); },
    talk() { const b = Math.floor(T * 2) % 2; at(-14, -12, () => { ink(P().e(0, 0, 40, 28), C.lime); ink(poly(-20, 22, -4, 27, -26, 44), C.lime, { w: 5 }); }, b ? 1 : 1.12); at(20, 18, () => { ink(P().e(0, 0, 38, 26), C.yel); for (const d of [-14, 0, 14]) dot(d, 0, 4, C.wht); }, b ? 1.12 : 1); },
    walk() { ink(el(0, 44, 56, 9), '#dcebb0', { w: 0 }); at(-20, 44, () => man('gen', 0, 0, .3, { walk: 2.2, dir: 1, look: 1, halo: 0, hr: [34, -4] })); at(22, 44, () => man('mio', 0, 0, .3, { walk: 2.2, dir: 1, look: -.6, halo: 0, mood: 'open' })); },
    cake() { ink(el(0, 42, 58, 11), C.gray); ink(P().M(-44, -4).L(-44, 34).q(0, 50, 44, 34).L(44, -4).z(), C.wht); ink(el(0, -4, 44, 13), C.wht); ink(P().M(-44, 6).q(-36, 24, -26, 10).q(-14, 28, -2, 12).q(12, 30, 22, 12).q(34, 26, 44, 6).q(0, 22, -44, 6).z(), C.pink, { w: 4 }); for (const x of [-22, 0, 22]) { line(ln(x, -8, x, -32), 7, C.slate); ink(P().M(x, -36).q(x + 9, -44, x + sin(T * 11 + x) * 4, -58).q(x - 9, -44, x, -36).z(), C.yel, { w: 3.5 }); } },
    drum() { const b = Math.abs(sin(T * 7)), d = Math.abs(cos(T * 7)); ink(P().M(-42, -10).L(-38, 34).q(0, 50, 38, 34).L(42, -10).z(), C.red); ink(el(0, -10, 42, 14), C.cream); for (const x of [-24, 0, 24]) line(ln(x, 6, x * .9, 36), 3.5); limb(ln(-14, -20 - b * 18, -48, -50 - b * 8), 6, C.bro); limb(ln(14, -20 - d * 18, 48, -50 - d * 8), 6, C.bro); },
    lantern() { at(0, -56, () => { line(ln(0, 0, 0, 12), 4); ink(rr(-18, 10, 36, 10, 4), C.blk); ink(P().M(-24, 22).q(-52, 52, -24, 84).L(24, 84).q(52, 52, 24, 22).z(), C.red); for (const y of [38, 53, 68]) line(ln(-36, y, 0, y + 5, 36, y), 3); ink(rr(-18, 84, 36, 10, 4), C.blk); }, 1, sin(T * 2.4) * .12); },
    laptop() { ink(rr(-42, -40, 84, 58, 8), C.slate); ink(rr(-33, -31, 66, 40, 4), C.wht, { w: 4 }); const n = Math.floor(T * 5) % 12; for (let i = 0; i < 3; i++) { const k = c01((n - i * 4) / 4); if (k > 0) line(ln(-25, -21 + i * 11, -25 + 46 * k, -21 + i * 11), 4, C.lime); } ink(poly(-42, 20, 42, 20, 60, 42, -60, 42), C.gray); },
    clock() { ink(el(0, 0, 46), C.wht); for (let i = 0; i < 4; i++) dot(cos(i * 1.57) * 34, sin(i * 1.57) * 34, 3.5, INK); line(ln(0, 0, cos(T * 2.4) * 29, sin(T * 2.4) * 29), 5); line(ln(0, 0, cos(T * .4 - 1) * 18, sin(T * .4 - 1) * 18), 7); dot(0, 0, 6, C.red); },
    sunup() { at(0, 14, () => { for (let i = 0; i < 7; i++) { const a = Math.PI + i * Math.PI / 6, r = 44 + sin(T * 5 + i) * 4; line(ln(cos(a) * r, sin(a) * r, cos(a) * (r + 14), sin(a) * (r + 14)), 5, C.yel); } ink(P().M(-32, 0).b(-32, -44, 32, -44, 32, 0).z(), C.yel); line(ln(-56, 0, 56, 0), 5); line(ln(-36, 14, 36, 14), 4); }); },
    bento() { ink(rr(-50, -26, 100, 62, 14), C.red); ink(rr(-41, -18, 44, 46, 8), C.wht, { w: 4 }); dot(-19, 5, 8, C.red); ink(el(24, -4, 14, 11), C.yel, { w: 4 }); ink(el(22, 18, 17, 8), C.lime, { w: 4 }); steam(0, -34, 1); },
    bag() { ink(rr(-40, -26, 80, 66, 18), C.navy); line(P().M(-18, -26).q(-16, -50, 0, -50).q(16, -50, 18, -26), 7); ink(rr(-26, 4, 52, 26, 8), '#6f88a4', { w: 4 }); ink(el(0, 4, 6), C.yel, { w: 3.5 }); },
    sofa() { ink(rr(-50, -30, 100, 44, 18), C.per); ink(rr(-58, -6, 24, 42, 11), C.per); ink(rr(34, -6, 24, 42, 11), C.per); ink(rr(-34, 6, 68, 28, 9), C.wht); at(0, -10, () => THING.cat(), .42); },
    cat() { const w = sin(T * 3) * 16; limb(P().M(48, 18).q(108, 14, 94 + w * .4, -44), 11, '#f3b168'); ink(el(0, 2, 58, 36), '#f3b168'); ink(P().M(-72, -34).L(-66, -76).L(-44, -58).L(-22, -58).L(-4, -78).L(0, -34).q(-4, -4, -36, -4).q(-68, -4, -72, -34).z(), '#f3b168'); for (const m of [-1, 1]) line(ln(-36 + m * 15 - 7, -34, -36 + m * 15, -28, -36 + m * 15 + 7, -34), 4, C.blk); ink(poly(-41, -26, -31, -26, -36, -20), C.red, { w: 0 }); for (const x of [-4, 14, 32]) line(ln(x, -30, x + 4, -12), 5, '#cf8436'); },
    letter() { ink(rr(-54, -36, 108, 74, 8), C.cream); line(ln(-52, -32, 0, 10, 52, -32), 5); ink(leafQ(0, 2, 18), C.lime, { w: 3 }); },
    pen() { at(0, 0, () => { ink(rr(-10, -56, 20, 84, 5), C.yel); ink(poly(-10, 28, 10, 28, 0, 52), C.skin); dot(0, 48, 4, C.blk); ink(rr(-10, -62, 20, 14, 5), C.pink); }, 1, .5 + sin(T * 9) * .1); },
    camera() { ink(rr(-50, -26, 100, 66, 14), C.slate); ink(rr(-20, -40, 40, 18, 6), C.slate); ink(el(0, 8, 24), C.wht); ink(el(0, 8, 13), C.navy, { w: 4 }); const f = (T * .8) % 1; if (f < .12) for (let i = 0; i < 6; i++) line(ln(cos(i) * 40, -40 + sin(i) * 10, cos(i) * 60, -56 + sin(i) * 22), 4, C.yel); },
    bolt() { ink(poly(8, -56, -34, 8, -4, 8, -12, 54, 34, -14, 4, -14), C.yel); }, drop() { ink(P().M(0, -56).b(10, -28, 38, -6, 38, 18).b(38, 62, -38, 62, -38, 18).b(-38, -6, -10, -28, 0, -56).z(), '#8fd0ee'); line(P().M(-20, 22).q(-18, 40, -2, 42), 5, C.wht); },
    road() { ink(poly(-18, -50, 18, -50, 50, 50, -50, 50), '#8b97a0'); for (const [y, h] of [[-40, 12], [-14, 18], [20, 24]]) line(ln(0, y, 0, y + h), 6, C.wht); }, sprout() { const s = sin(T * 3) * .08; at(0, 40, () => { line(P().M(0, 0).q(-4, -30, 0, -52), 6); ink(P().M(0, -50).q(-46, -76, -50, -30).q(-18, -20, 0, -50).z(), C.lime); ink(P().M(0, -50).q(46, -84, 54, -40).q(22, -24, 0, -50).z(), '#8fbf45'); }, 1, s); },
  };
  const thing = (n, x, y, s = 1, r = 0) => at(x, y, () => keyed(n.length * 13 + n.charCodeAt(0), () => (THING[n] || THING.sprout)()), s, r);
  /** 黄緑の丸。ひと筆で囲んでから、中の絵がとびだす */
  function ring(x, y, r, p, fn, label, o = {}) {
    if (p <= 0) return; const f = sin(T * 1.7 + x * .01) * 5, a = seg(p, 0, .55), k = R(x + r);
    at(x, y + f, () => {
      const q = P(), n = 46, e = i => { const u = i / n * (TAU + .5), m = r * (1 + .035 * sin(u * 2 + k * 9) + .02 * sin(u * 3 + k * 5) + (i / n - .5) * .03); return [cos(u - 1.9) * m, sin(u - 1.9) * m * .97]; }; for (let i = 0; i <= n; i++) i ? q.L(...e(i)) : q.M(...e(0));
      const g = c.globalAlpha; c.globalAlpha = g * seg(p, .1, .45); c.fillStyle = o.bg || C.wht; c.fill(q.path(3, 2)); c.globalAlpha = g; c.strokeStyle = o.c || C.lime; c.lineWidth = r * .075; c.lineCap = 'round'; c.stroke(q.path(3, 2, a));
      pop(0, label ? -r * .1 : 0, seg(p, .35, .8), fn, r / 88); if (label) word(label, 0, r * .74, r * .3, { p: seg(p, .55, 1), max: r * 1.9 });
    }, o.s || 1);
  }

  /* ---- 町 ---- */
  function home(x, y, w, h, o = {}) { // o: col, roof, kind, p, face
    at(x, y, () => keyed(o.k || Math.round(x) % 97, () => drawn(o.p ?? 1, () => {
      const m = w / 2; ink(P().M(-m, 0).L(-m, -h).L(m, -h).L(m, 0), o.col || C.wht); if (o.kind === 'flat') ink(rr(-m - 10, -h - 20, w + 20, 26, 8), o.roof || C.red); else if (o.kind === 'dome') ink(P().M(-m - 6, -h).b(-m, -h - w * .6, m, -h - w * .6, m + 6, -h).z(), o.roof || C.per); else ink(poly(-m - 16, -h + 4, 0, -h - (o.rh || w * .42), m + 16, -h + 4), o.roof || C.red);
      const n = o.n || 2, rows = o.rows || 1; for (let j = 0; j < rows; j++) for (let i = 0; i < n; i++) { const X = (i - (n - 1) / 2) * (w / n) * .86, Y = -h + 34 + j * 56; ink(rr(X - 17, Y - 14, 34, 34, 5), o.lit ? '#ffe27a' : C.sky, { w: 4.5 }); line(ln(X, Y - 14, X, Y + 20), 3); line(ln(X - 17, Y + 3, X + 17, Y + 3), 3); }
      ink(rr(-17, -46, 34, 48, 14), o.door || C.bro, { w: 5 }); if (o.sign) { ink(el(0, -h - (o.rh || w * .42) * .4, 28), C.wht); ink(leafQ(0, -h - (o.rh || w * .42) * .4, 17), C.lime, { w: 3.5 }); }
    })), o.s || 1);
  }
  const tree = (x, y, s, p = 1, k = 0) => at(x, y, () => keyed(k + 60, () => drawn(p, () => { limb(ln(0, 0, 0, -52), 9, C.bro); k % 2 ? ink(poly(0, -178, 46, -46, -46, -46), '#9cc95a') : ink(P().e(0, -98, 48, 56), C.lime); line(P().M(-14, -84).q(-8, -100, -18, -116), 4); })), s, sin(T * 1.6 + x) * .03);
  const cloud = (x, y, s, p = 1) => at(x, y, () => keyed(90, () => drawn(p, () => ink(P().M(-70, 20).q(-100, -10, -62, -24).q(-48, -62, -6, -44).q(34, -70, 50, -28).q(98, -26, 78, 20).z(), C.wht, { w: 5 }))), s);
  const sun = (x, y, s, p = 1) => at(x, y, () => keyed(95, () => drawn(p, () => { for (let i = 0; i < 10; i++) { const a = i * TAU / 10 + T * .25, r = 62 + sin(T * 4 + i * 2) * 4; line(ln(cos(a) * r, sin(a) * r, cos(a) * (r + 22), sin(a) * (r + 22)), 7, C.yel); } ink(el(0, 0, 46), C.yel); for (const m of [-1, 1]) line(ln(m * 16 - 6, -2, m * 16, -8, m * 16 + 6, -2), 4, C.blk); line(ln(-10, 12, 0, 21, 10, 12), 4, C.blk); })), s);
  const ground = (x0, x1, y, p = 1, seedN = 1) => { const q = P().M(x0, y); const n = Math.ceil((x1 - x0) / 120); for (let i = 1; i <= n; i++) { const X = x0 + (x1 - x0) * i / n; q.q(X - 60, y + (R(i + seedN) - .5) * 14, X, y); } c.strokeStyle = C.lime; c.lineWidth = 10; c.lineCap = 'round'; c.stroke(q.path(seedN, 2, p)); };
  const confetti = (x0, x1, y0, y1, t, n = 30) => { const col = [C.lime, C.yel, C.pink, C.per, C.red, C.slate]; for (let i = 0; i < n; i++) { const u = (t * (.16 + R(i) * .12) + R(i + 40)) % 1, x = mix(x0, x1, R(i + 80)) + sin(u * 9 + i) * 26, y = mix(y0, y1, u); at(x, y, () => { c.fillStyle = col[i % 6]; if (i % 3) c.fillRect(-7, -4, 14, 8); else { c.beginPath(); c.arc(0, 0, 6, 0, 7); c.fill(); } }, [1, cos(u * 24 + i)], u * 9 + i); } };
  const spark = (x, y, r, p, n = 8, col = C.yel) => { if (p <= 0 || p >= 1) return; const a = out(p); for (let i = 0; i < n; i++) { const q = i * TAU / n + .2; line(ln(x + cos(q) * r * (.5 + a * .5), y + sin(q) * r * (.5 + a * .5), x + cos(q) * r * (.62 + a * .7), y + sin(q) * r * (.62 + a * .7)), 7 * (1 - p) + 2, col); } };

  // 色の組。線・黄緑の線・文字・地・地面・にじみ
  const PALS = [
    { name: 'わかば', ink: '#3d7a32', lime: '#b4d44f', deep: '#2f5f27', paper: '#fffef8', wash: '#eff6d9', blob: '#fdf3cd' }, { name: 'そら', ink: '#2c6690', lime: '#8fd0ee', deep: '#1f4a6b', paper: '#fdfeff', wash: '#e3f2fa', blob: '#fdf3cd' },
    { name: 'もも', ink: '#a2466a', lime: '#ffb1cb', deep: '#7b2f4d', paper: '#fffdfd', wash: '#fde8ef', blob: '#fdf3cd' }, { name: 'みかん', ink: '#95541f', lime: '#ffc95c', deep: '#6f3f10', paper: '#fffdf8', wash: '#fdf0d6', blob: '#e9f4dc' }];
  /** 地に置く、色のにじみ */
  const blob = (x, y, r, col, k) => { c.fillStyle = col; c.beginPath(); for (let i = 0; i <= 40; i++) { const a = i / 40 * Math.PI * 2, m = r * (1 + .07 * sin(a * 2 + k) + .05 * sin(a * 3 + k * 2)); i ? c.lineTo(x + Math.cos(a) * m, y + sin(a) * m * .9) : c.moveTo(x + Math.cos(a) * m, y); } c.fill(); };

  function begin(ctx, t, o = {}) { c = ctx; T = t; boil = Math.floor(t * 6 + 1e-6) % 97; const p = o.pal || {}; C.ink = p.ink || '#3d7a32'; C.lime = p.lime || '#b4d44f'; C.deep = p.deep || '#2f5f27'; seed = 0; pr = 1; halo = null; INK = C.ink; LW = o.lw || 6; font = (ALT[o.lang] || {})[F.yusei] || F.yusei; c.lineCap = c.lineJoin = 'round'; }
  const TEXT = '0123456789できました！手順';
  const ready = text => loadFonts('pen', 'Yusei+Magic', ['400 20px "Yusei Magic"'], TEXT + (text || ''));
  return { C, PALS, blob, CAST, THING, Q, P, el, ln, rr, poly, leafQ, starQ, ink, line, dot, limb, at, pop, drawn, edged, keyed, word, marker, man, neko, thing, ring, home, tree, cloud, sun, ground, confetti, spark, begin, ready, bone, seg, io, back, mix, out, R, c01, get ctx() { return c; }, get T() { return T; }, get font() { return font; } };
})();
