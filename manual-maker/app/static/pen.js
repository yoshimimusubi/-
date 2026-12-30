// 手描きの絵。線が少しゆれ、描きながら色がつく。人・猫・小物・町と、canvas で動かす仕組みをここにまとめる。
// 絵柄は、同じリポジトリの「手順書アトリエ」の手描きアニメにそろえたもの。同じ秒なら、いつも同じ絵になる
const PEN = (() => {
const TAU = Math.PI * 2, { sin, cos, abs, min, max, hypot, floor } = Math;
const C = { ink: "#3d7a32", lime: "#b4d44f", leaf: "#8fbf45", deep: "#2f5f27", paper: "#fffef8", wash: "#eff6d9", glow: "#fdf3cd", skin: "#ffe2bb", slate: "#8fabbd", pink: "#ffacce", yel: "#fbc244", gray: "#dcdedc", bro: "#dc9562", per: "#a5b5e0", navy: "#3a4f68", red: "#f2553f", wht: "#fffef8", blk: "#45403c", mint: "#bfe4d2", cream: "#faf4dc", sky: "#d8eef5", water: "#8fd0ee", fur: "#f3b168" };
const c01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x), seg = (t, a, b) => c01((t - a) / (b - a)), io = (x) => { x = c01(x); return x * x * (3 - 2 * x); }, back = (x) => { x = c01(x) - 1; return x * x * (2.7 * x + 1.7) + 1; };
const mix = (a, b, x) => a + (b - a) * x, out = (x) => 1 - (1 - c01(x)) ** 3, R = (n) => { const s = sin(n * 127.1 + 11.7) * 43758.5453; return s - floor(s); };
let c, T = 0, boil = 0, seed = 0, pr = 1, halo = null, made = null, use = 0;
const LW = 6, FONT = '"Yusei Magic","Zen Maru Gothic","Hiragino Maru Gothic ProN","Noto Sans Myanmar","Noto Sans Devanagari","Noto Sans SC",sans-serif';

/* ---- 線。点の列で持ち、描くたびに少しゆらす ---- */
class Q {
  constructor() { this.s = []; }
  M(x, y) { this.s.push([[x, y]]); this.x = x; this.y = y; return this; }
  put(n, f) { const p = this.s[this.s.length - 1]; for (let i = 1; i <= n; i++) p.push(f(i / n)); [this.x, this.y] = p[p.length - 1]; return this; }
  L(x, y) { const a = this.x, b = this.y; return this.put(max(1, Math.ceil(hypot(x - a, y - b) / 14)), (u) => [a + (x - a) * u, b + (y - b) * u]); }
  q(h, k, x, y) { const a = this.x, b = this.y; return this.put(max(3, Math.ceil((hypot(h - a, k - b) + hypot(x - h, y - k)) / 12)), (u) => { const v = 1 - u; return [v * v * a + 2 * v * u * h + u * u * x, v * v * b + 2 * v * u * k + u * u * y]; }); }
  b(h, k, m, n, x, y) { const a = this.x, d = this.y; return this.put(max(4, Math.ceil((hypot(h - a, k - d) + hypot(m - h, n - k) + hypot(x - m, y - n)) / 13)), (u) => { const v = 1 - u; return [v * v * v * a + 3 * v * v * u * h + 3 * v * u * u * m + u * u * u * x, v * v * v * d + 3 * v * v * u * k + 3 * v * u * u * n + u * u * u * y]; }); }
  e(x, y, a, b = a, r = 0, f = 0, g = TAU) { const p = (u) => { const q = f + (g - f) * u, X = cos(q) * a, Y = sin(q) * b; return [x + X * cos(r) - Y * sin(r), y + X * sin(r) + Y * cos(r)]; }; this.M(...p(0)); this.put(max(8, Math.ceil(abs(g - f) * max(a, b) / 12)), p); if (g - f > 6.28) this.z(); return this; }
  z() { const p = this.s[this.s.length - 1]; if (hypot(p[0][0] - this.x, p[0][1] - this.y) > 1) this.L(...p[0]); p.closed = true; return this; }
  path(sd, amp, upto = 1) {
    const o = new Path2D();
    for (const p of this.s) {
      const n = upto >= 1 ? p.length : max(1, Math.ceil(p.length * upto)); let d = 0, [px, py] = p[0];
      for (let i = 0; i < n; i++) { const [x, y] = p[i]; d += hypot(x - px, y - py); px = x; py = y; const k = d * .05 + sd * 1.7 + boil * 2.3, X = x + amp * (sin(k) + .55 * sin(k * 2.3 + sd)), Y = y + amp * (cos(k * .9 + sd * .7) + .55 * sin(k * 1.9 + 1)); i ? o.lineTo(X, Y) : o.moveTo(X, Y); }
      if (p.closed && upto >= 1) o.closePath();
    }
    return o;
  }
}
const P = () => new Q(), el = (x, y, a, b, r) => P().e(x, y, a, b, r);
const ln = (...a) => { const p = P().M(a[0], a[1]); if (a.length === 6) return p.q(a[2], a[3], a[4], a[5]); for (let i = 2; i < a.length; i += 2) p.L(a[i], a[i + 1]); return p; }, poly = (...a) => { const p = P().M(a[0], a[1]); for (let i = 2; i < a.length; i += 2) p.L(a[i], a[i + 1]); return p.z(); };
const rr = (x, y, w, h, r) => { r = min(r, w / 2, h / 2); return P().M(x + r, y).L(x + w - r, y).q(x + w, y, x + w, y + r).L(x + w, y + h - r).q(x + w, y + h, x + w - r, y + h).L(x + r, y + h).q(x, y + h, x, y + h - r).L(x, y + r).q(x, y, x + r, y).z(); };
/** 色をぬって、線を引く。描き進み（pr）が途中なら、線が先に走り、色はあとからつく */
function ink(q, fill, o = {}) {
  const sd = ++seed, a = o.amp ?? 1.5, p = c01(pr); if (p <= 0) return;
  const w = o.w ?? LW, whole = made && !halo ? made[use++] : q.path(sd, a); if (made && halo) made.push(whole);
  if (halo) { c.strokeStyle = c.fillStyle = halo; c.lineWidth = (w || 0) + 16; if (p >= 1) { c.stroke(whole); if (fill) c.fill(whole); } return; }
  if (fill) { const k = seg(p, .5, .95); if (k > 0) { const g = c.globalAlpha; c.globalAlpha = g * k * (o.a ?? 1); c.fillStyle = fill; c.fill(whole); c.globalAlpha = g; } }
  if (w) { c.strokeStyle = o.c || C.ink; c.lineWidth = w; c.stroke(p < 1 ? q.path(sd, a, p) : whole); }
}
const line = (q, w, col) => ink(q, null, { w, c: col }), dot = (x, y, r, col) => ink(el(x, y, r), col, { w: 0, amp: .5 });
/** 手足や棒。太い線に、ふちをつける */
function limb(q, w, col) {
  const sd = ++seed, p = c01(pr); if (p <= 0) return; const s = made && !halo ? made[use++] : q.path(sd, 1.1, p); if (made && halo) made.push(s);
  if (halo) { c.strokeStyle = halo; c.lineWidth = w + LW * 2 + 16; c.stroke(s); return; }
  c.strokeStyle = C.ink; c.lineWidth = w + LW * 2; c.stroke(s); c.strokeStyle = p < 1 ? C.wht : col; c.lineWidth = w; c.stroke(s);
}
const at = (x, y, fn, s = 1, r = 0) => { c.save(); c.translate(x, y); if (r) c.rotate(r); if (s !== 1) { const [a, b] = Array.isArray(s) ? s : [s, s]; c.scale(a || .001, b || .001); } fn(); c.restore(); };
const pop = (x, y, p, fn, s = 1, r = 0) => { if (p > 0) at(x, y, fn, max(.001, back(p)) * s, r + (1 - c01(p)) * .4); };
const drawn = (p, fn) => { const k = pr; pr = min(k, p); if (pr > 0) fn(); pr = k; };
/** 地の色から浮かせるため、まわりに白いふちをつける */
const edged = (fn, col = C.wht) => { if (halo) return fn(); const s = seed, m = made, u = use; made = []; use = 0; halo = col; fn(); halo = null; seed = s; fn(); made = m; use = u; };
/** 絵の番号を決めて描く。前後の絵の数が変わっても、線のゆれ方が変わらない */
const keyed = (n, fn) => { const s = seed; seed = n * 1000; fn(); seed = s; };
const fade = (a, fn) => { if (a <= 0) return; const g = c.globalAlpha; c.globalAlpha = g * min(1, a); fn(); c.globalAlpha = g; };

/* ---- 文字 ---- */
const wide = new Map(), tw = (s, f) => { const k = f + s; let w = wide.get(k); if (w === undefined) { c.save(); c.font = f; w = c.measureText(s).width; c.restore(); if (wide.size > 600) wide.clear(); wide.set(k, w); } return w; };
const long = (s, size) => tw(s, `${size}px ${FONT}`); // 書いたときの幅
function word(s, x, y, size, o = {}) { // p で 1 字ずつ書かれていく
  s = String(s || ""); if (!s) return; const f = `${size}px ${FONT}`; c.save(); c.font = f; const w = tw(s, f), k = o.max && w > o.max ? o.max / w : 1, g = /[\u0900-\u097f\u1000-\u109f]/.test(s) ? [s] : [...s], n = g.length, step = min(.09, 1 / n), u = (o.p ?? 1) * (n * step + .25);
  c.translate(x, y); c.scale(k, k); c.textBaseline = "middle"; c.textAlign = "left";
  for (const under of o.halo === 0 ? [0] : [1, 0]) {
    let pre = "";
    for (const [i, ch] of g.entries()) {
      const cw = tw(ch, f), gx = -w / 2 + tw(pre + ch, f) - cw, q = c01((u - i * step) / .25); pre += ch; if (q <= 0) continue;
      const b = back(q); c.save(); c.translate(gx + cw / 2, (1 - b) * size * .4); c.rotate((R(i + boil * 7) - .5) * .02 - (1 - q) * .2); c.scale(b, b);
      if (under) { c.strokeStyle = o.halo || C.wht; c.lineWidth = o.hw || size * .24; c.strokeText(ch, -cw / 2, 0); } else { c.fillStyle = o.c || C.deep; c.fillText(ch, -cw / 2, 0); }
      c.restore();
    }
  }
  c.restore();
}
/** ふきだし。とがった先が (x, y) の下に来る */
function bubble(s, x, y, size, p, o = {}) {
  if (p <= 0) return; const w = tw(s, `${size}px ${FONT}`) + size * 1.5, h = size * .98, t = o.tip || 0;
  pop(x, y, seg(p, 0, .45), () => edged(() => ink(P().M(-w / 2 + h, -h).L(w / 2 - h, -h).q(w / 2, -h, w / 2, 0).q(w / 2, h, w / 2 - h, h).L(t + 18, h).L(t + 2, h + 26).L(t - 14, h).L(-w / 2 + h, h).q(-w / 2, h, -w / 2, 0).q(-w / 2, -h, -w / 2 + h, -h).z(), C.wht, { w: 5 })));
  word(s, x, y, size, { p: seg(p, .3, 1), halo: 0 });
}

/* ---- 人 ---- */
const CAST = {
  nao: { hair: "short", hc: C.blk, top: C.slate, leg: C.navy }, mio: { hair: "long", hc: "#6b4b3e", top: C.gray, leg: "#7c93c9" }, rin: { hair: "pony", hc: "#b8683d", top: C.lime, leg: "#7c93c9" }, joe: { hair: "curl", hc: "#5a4236", top: C.red, leg: "#6d7c8d", skin: "#e7b086" },
  ken: { hair: "part", hc: C.blk, top: C.yel, leg: "#4a5565" }, sato: { hair: "bun", hc: C.bro, top: C.per, apron: C.lime, leg: C.navy }, haru: { hair: "puff", hc: "#e6e6e6", top: C.pink, leg: "#a9a6b8", old: 1 }, gen: { hair: "side", hc: "#dfe0df", top: C.per, leg: "#8d8577", old: 1, glass: 1 },
};
/** 2 本の骨で手足をつなぐ。bend は曲がる向き。[関節, 先] を返す */
const bone = (x, y, hx, hy, L, bend) => { let dx = hx - x, dy = hy - y, d = hypot(dx, dy) || 1; if (d > L * 2 - 1) { const k = (L * 2 - 1) / d; dx *= k; dy *= k; d = L * 2 - 1; } const h = Math.sqrt(max(0, L * L - d * d / 4)) * bend; return [x + dx / 2 - dy / d * h, y + dy / 2 + dx / d * h, x + dx, y + dy]; };

/* 歩き方。go は歩いた距離を 1 周（2 歩）で割ったもの。足は、かかとから着き、まっすぐ後ろへ送られ、つま先で離れる。
   着いているあいだの足の速さは体の進む速さと同じなので、地面の上をすべらない */
const DUTY = .6, STEP = 38, CYCLE = 2 * STEP / DUTY, HEEL = -.42, TOE = .72;
const ankle = (x, r) => { const f = r > 0 ? 15 : -9, X = -f, Y = -10; return [x + f + X * cos(r) - Y * sin(r), X * sin(r) + Y * cos(r)]; }; // つま先かかかとを中心に、足首を回す
function foot(q) {
  q -= floor(q);
  if (q < DUTY) { const u = q / DUTY, r = u < .16 ? mix(HEEL, 0, io(u / .16)) : u > .6 ? mix(0, TOE, ((u - .6) / .4) ** 1.6) : 0; return [...ankle(STEP * (1 - 2 * u), r), r]; }
  const u = (q - DUTY) / (1 - DUTY), v = 1 - u, m = -2 * STEP * (1 - DUTY) / DUTY, x = -STEP * (1 + 2 * u) * v * v + m * u * v * v + STEP * u * u * (3 - 2 * u) - m * u * u * v, r = u < .55 ? mix(TOE, .1, io(u / .55)) : mix(.1, HEEL, io((u - .55) / .45));
  const a = ankle(x, r), b = ankle(x, -.001); return [mix(a[0], b[0], sin(u * Math.PI)), mix(a[1], b[1], sin(u * Math.PI)) - sin(u * Math.PI) * 15, r];
}
/** 止まる → 歩く → 止まる。t0 に x0 を出て、x1 でぴったり止まる。w は歩いている度合い（0 なら正面を向いて立つ） */
function stroll(t, t0, x0, x1, s, v = 190) {
  const D = abs(x1 - x0), ramp = min(.4, D / v), d = D / v + ramp, u = t - t0, dir = x1 < x0 ? -1 : 1;
  const went = u <= 0 ? 0 : u >= d ? D : u < ramp ? v * u * u / 2 / ramp : u < d - ramp ? v * (u - ramp / 2) : D - v * (d - u) ** 2 / 2 / ramp;
  return { x: x0 + went * dir, go: (went - D) / (CYCLE * s) + .3, w: io(min(seg(u, -.12, ramp * .8), 1 - seg(u, d - ramp * .7, d + .16))), dir, end: t0 + d };
}
/**
 * 足もとが (x, y)。hl / hr は手の位置（腰のまんなかから [横, 縦]）。
 * go・w・dir は歩き方（stroll の答えをそのまま渡せる）、sit は wheel か chair、look は顔の向き、mood は smile | open | joy、hold は手に持つ物
 */
function man(who, x, y, s, o = {}) {
  const q = { ...CAST[who], ...o }, id = who.charCodeAt(0) * 7 + who.charCodeAt(1), sk = q.skin || C.skin, w = q.w || 0, g = q.go || 0, dir = q.dir || 1, sit = q.sit ? 36 : 0, H0 = q.hair;
  const breath = sin(T * 2.2 + id) * 1.6 * (1 - w), lift = (k) => -cos((g - .06 - k) * 2 * TAU) * 4.2 * w, up = lift(0), late = lift(.045), look = mix(q.look || 0, q.face ?? .85, w), blink = (T * .37 + id * .13) % 1 > .965, tilt = (q.tilt || 0) + look * .03 * (1 - w) + sin((g - .1) * 2 * TAU) * .018 * w;
  const hip = -93 + sit + 3 * w - up, sh = hip - 85 + breath * .6, H = sh - 70 + breath - (late - up) * 1.6 + (q.nod ? sin(T * 6) * 4 : 0), swing = (k) => cos((g + k - .04) * TAU);
  const body = () => keyed(q.key ?? id, () => {
    if (q.sit === "wheel") { line(ln(62, -128, 92, -138), 9); ink(rr(-60, -172, 120, 118, 22), "#7f98ab"); for (const m of [-1, 1]) { ink(el(m * 66, -44, 38, 44), null, { w: 11 }); ink(el(m * 66, -44, 38, 44), null, { w: 4, c: C.gray }); const a = T * (q.roll || 0); for (const k of [0, 1, 2]) line(ln(m * 66 + cos(a + k * 1.05) * 30, -44 + sin(a + k * 1.05) * 36, m * 66 - cos(a + k * 1.05) * 30, -44 - sin(a + k * 1.05) * 36), 2.5); } }
    if (q.sit === "chair") { for (const m of [-1, 1]) limb(ln(m * 50, -30, m * 54, -6), 8, C.bro); ink(rr(-70, -186, 140, 150, 34), C.mint); ink(rr(-82, -96, 34, 70, 16), C.mint); ink(rr(48, -96, 34, 70, 16), C.mint); }
    const legOf = (m) => { // m = 1 が向こう側
      let fx = m * 19, fy = -10, r = 0; if (q.sit) fx = m * 26; else if (w) { const [a, b, k] = foot(g + (m > 0 ? .5 : 0)); fx = mix(fx, a, w); fy = mix(fy, b, w); r = k * w; }
      if (q.hop && !w) fy += min(9, q.hop * .14);
      const hx = m * mix(17, 5, w), [kx, ky, ex, ey] = bone(hx, hip, fx, fy, 43, w > .5 ? -1 : -m); limb(P().M(hx, hip).q(kx, ky, ex, ey), 20, w > .3 && m > 0 ? q.leg2 || shade(q.leg) : q.leg);
      const f = mix(m, 1, w); at(ex, ey, () => ink(el(f * 7, 4, 19, 10), "#f4efe2"), 1, r);
    };
    const armOf = (m, h) => {
      const X = mix(m * 40, m * 10 - 2, w), Y = sh + 8; let hx, hy, ex, ey;
      if (h) { [ex, ey, hx, hy] = bone(X, Y, h[0], hip + h[1], h[1] < -80 ? 56 : 45, h[2] ?? (h[1] < -80 ? m : -m)); }
      else { const a = mix(m * -.28, -swing(m > 0 ? .5 : 0) * .62, w), b = mix(0, .42 - swing(m > 0 ? .5 : 0) * .2, w); ex = X + sin(-a * (1 - w) + a * w) * 32; ey = Y + cos(a) * 32; const k = a * (2 * w - 1) + b; hx = ex + sin(k) * 32; hy = ey + cos(k) * 32 + breath; }
      limb(P().M(X, Y).q(ex + (ex - (X + hx) / 2) * .5, ey + (ey - (Y + hy) / 2) * .5, hx, hy), 18, w > .5 && m > 0 && !h ? shade(q.top) : q.top); ink(el(hx, hy, 12.5), sk, { w: 5 });
    };
    const side = w > .5, lean = .05 * w, upper = (fn) => { c.save(); c.translate(0, hip); c.rotate(lean); c.translate(0, -hip); fn(); c.restore(); }, head = (fn) => at(4 * w, H, fn, 1, tilt);
    if (side && !q.hold) upper(() => armOf(1, q.hr));
    legOf(1); legOf(-1);
    upper(() => {
      const lag = sin((g - .12) * 2 * TAU) * 7 * w + sin(T * 5 + id) * 3 * (1 - w); // 髪は、体に少しおくれてゆれる
      head(() => {
        if (H0 === "long") ink(P().M(-60, -14).b(-84 - lag * .5, 60, -70 - lag, 84, -58 - lag, 88).q(-lag, 104, 58 - lag, 88).b(70 - lag, 84, 84, 60, 60, -14).z(), q.hc);
        if (H0 === "pony") { const m = w > .5 ? -1 : 1; ink(P().M(m * 40, -40).b(m * 110, -66 - lag, m * 120, 10 - lag * 2, m * 88 + lag, 46 - lag * 2).b(m * 78, 20, m * 66, -4, m * 40, -10).z(), q.hc); }
        if (H0 === "bun") ink(el(8 - 20 * w, -76 - lag * .4, 27, 24), q.hc);
        if (H0 === "puff") { const p = P(); for (let i = 0; i <= 8; i++) { const a = Math.PI * (.9 + i * .15), b = a - Math.PI * .075, X = cos(a) * 74, Y = sin(a) * 68 - 2; i ? p.q(cos(b) * 98, sin(b) * 92 - 2, X, Y) : p.M(X, Y); } ink(p.q(70, 30, 0, 20).q(-70, 30, -70, 18).z(), q.hc); }
        if (H0 === "curl") { const p = P(); for (let i = 0; i <= 9; i++) { const a = Math.PI * (.86 + i * .143), X = cos(a) * 70, Y = sin(a) * 70 - 2; i ? p.q(cos(a - .225) * 95, sin(a - .225) * 93 - 4, X, Y) : p.M(X, Y); } ink(p.q(60, 40, 0, 30).q(-60, 40, -66, 26).z(), q.hc); }
      });
      const k = mix(1, .86, w); ink(P().M(-31 * k, sh - 10).q(0, sh - 22, 31 * k, sh - 10).q(55 * k, sh + 8, 53 * k, hip + 6).q(0, hip + 20, -53 * k, hip + 6).q(-55 * k, sh + 8, -31 * k, sh - 10).z(), q.top);
      const mid = 14 * w; if (q.apron) { ink(rr(mid - 30, sh + 14, 60, 78, 12), q.apron, { w: 4.5 }); ink(rr(mid - 15, sh + 44, 30, 22, 6), C.wht, { w: 3.5 }); }
      if (q.old) { line(ln(mid, sh - 10, mid, hip + 12), 4); for (const d of [0, 1]) dot(mid + 9, sh + 20 + d * 26, 4, C.wht); }
      if (!q.hold) { if (!side) armOf(1, q.hr); armOf(-1, q.hl); }
      head(() => face(q, H0, look, sk, blink, id));
      if (q.hold) { if (side) armOf(1, q.hr); q.hold(hip); if (!side) armOf(1, q.hr); armOf(-1, q.hl); }
    });
  });
  at(x, y - (q.hop || 0) * s, () => (q.halo === 0 ? body() : edged(body, q.halo)), [s * (w > .02 || q.flip ? dir : 1), s], q.lean || 0);
}
const dark = {}, shade = (h) => (dark[h] ||= "#" + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * .84).toString(16).padStart(2, "0")).join(""));
function face(q, H0, look, sk, blink, id) {
  for (const m of [-1, 1]) if (m * look < .5) ink(el(m * 63 - look * 5, 8, 11, 14), sk);
  ink(P().M(-62, -4).b(-64, -78, 64, -78, 62, -4).b(62, 44, 30, 60, 0, 60).b(-30, 60, -62, 44, -62, -4).z(), sk);
  const f = look * 9, fr = {
    short: () => P().M(-65, -4).b(-76, -84, 76, -84, 65, -4).q(58, -20, 52 + f * .4, -34).q(30 + f, -20, 14 + f, -36).q(-4 + f, -18, -20 + f, -36).q(-36 + f, -18, -50 + f * .5, -30).q(-58, -16, -65, -4).z(),
    bun: () => P().M(-65, -2).b(-76, -84, 76, -84, 65, -2).q(56, -36, 20 + f, -46).q(-20 + f, -20, -52 + f * .5, -26).q(-60, -16, -65, -2).z(),
    long: () => P().M(-65, 10).b(-78, -86, 78, -86, 65, 10).q(56, -30, 8 + f, -48).q(-6 + f, -26, -48 + f * .5, -24).q(-58, -8, -65, 10).z(),
    part: () => P().M(-65, -4).b(-80, -88, 80, -82, 65, -4).q(60, -34, 30 + f, -40).q(-16 + f, -30, -34 + f, -50).q(-44 + f, -30, -55, -26).q(-60, -16, -65, -4).z(),
    pony: () => P().M(-65, 2).b(-76, -84, 76, -84, 65, 2).q(54, -38, f, -44).q(-48, -38, -65, 2).z(),
    curl: () => P().M(-60, -14).q(-52, -44, -34, -28).q(-22, -50, -4, -30).q(12, -50, 26, -30).q(44, -46, 60, -14).b(66, -74, -66, -74, -60, -14).z(),
    puff: () => P().M(-60, -18).q(-50, -46, -26, -34).q(-8, -54, 14, -36).q(40, -50, 60, -16).b(60, -74, -60, -74, -60, -18).z(),
  }[H0];
  if (fr) ink(fr(), q.hc);
  if (H0 === "side") { for (const m of [-1, 1]) ink(P().M(m * 60, -30).q(m * 82, -26, m * 74, 2).q(m * 66, 14, m * 58, 4).z(), q.hc); line(ln(-16, -50, 0, -56, 14, -52), 4); }
  const lx = look * 17, E = C.blk, mood = q.mood || "smile", shut = blink || mood === "joy" || (q.old && mood !== "open");
  for (const m of [-1, 1]) {
    const X = m * 24 * (1 - abs(look) * .1) + lx; if (shut) line(ln(X - 9, 7, X, -3, X + 9, 7), 5, E); else dot(X, 4, 5.6, E);
    ink(el(m * 38 + lx * .7, 23, 11, 7), "#ff9f97", { w: 0, a: .6 }); if (q.glass) { ink(el(X, 4, 17, 16), null, { w: 3.5 }); if (m > 0) line(ln(lx - 7, 2, lx + 7, 2), 3.5); }
    if (q.old) line(ln(X - 9, -17, X, -20, X + 9, -17), 5, "#bdbdbb");
  }
  if (mood === "smile") line(ln(lx - 11, 28, lx, 39, lx + 11, 28), 4.5, E);
  else { const g = 22 * (mood === "joy" ? 1 : .35 + .65 * abs(sin(T * 8 + id))); ink(P().M(lx - 14, 25).q(lx, 30, lx + 14, 25).q(lx + 10, 28 + g, lx, 28 + g).q(lx - 10, 28 + g, lx - 14, 25).z(), "#ef6a5d", { w: 4 }); }
}

/* ---- 猫 ---- */
const mug = () => { ink(P().M(-40, 0).L(-38, -50).L(-15, -32).L(15, -32).L(38, -50).L(40, 0).q(40, 34, 0, 34).q(-40, 34, -40, 0).z(), C.fur); for (const k of [-10, 0, 10]) line(ln(k, -28, k * .8, -16), 4.5, "#cf8436"); };
const muzzle = (dx = 0, joy = 0) => { for (const m of [-1, 1]) { if (joy) line(ln(dx + m * 16 - 7, 4, dx + m * 16, -3, dx + m * 16 + 7, 4), 4, C.blk); else dot(dx + m * 16, 2, 4.6, C.blk); ink(el(dx + m * 27, 15, 6, 4), C.pink, { w: 0 }); line(ln(dx - m, 16, dx + m * 5, 22, dx + m * 10, 17), 3.5, C.blk); } ink(poly(dx - 5, 8, dx + 5, 8, dx, 14), C.red, { w: 0 }); };
const catSit = (x, y, s, o = {}) => at(x, y - (o.hop || 0) * s, () => keyed(640, () => edged(() => {
  const w = o.paw ? sin(T * 7) * 7 : 0; limb(P().M(28, -14).q(80, -4, 66 + sin(T * 3) * 6, -54), 10, C.fur); ink(el(0, -38, 38, 40), C.fur); ink(el(0, -32, 19, 24), C.wht, { w: 0 }); for (const m of [-1, 1]) ink(el(m * 18, -4, 15, 9), C.wht); limb(ln(-24, -50, -25, -20), 12, C.fur); if (!o.paw) limb(ln(24, -50, 25, -20), 12, C.fur);
  at(0, -96, () => { mug(); muzzle((o.look || 0) * 6, o.paw); }); if (o.paw) { limb(ln(26, -56, 56, -112 + w), 13, C.fur); ink(el(58, -118 + w, 13, 12), C.wht); }
})), s);
/** 横を向いて歩く猫。1 周で進むのは CATCYCLE × 大きさ */
const CATSTEP = 15, CATCYCLE = 2 * CATSTEP / .62;
const catWalk = (x, y, s, o = {}) => at(x, y, () => keyed(660, () => edged(() => {
  const g = o.go || 0, w = o.w ?? 1, up = sin(g * 2 * TAU) * 1.6 * w, paw = (q) => { q -= floor(q); if (q < .62) return [CATSTEP * (1 - 2 * q / .62), 0]; const u = (q - .62) / .38; return [mix(-CATSTEP, CATSTEP, io(u)), -sin(u * Math.PI) * 11]; };
  const leg = (hx, q, far) => { const [a, b] = paw(q), X = hx + a * w, [kx, ky, ex, ey] = bone(hx, -34 + up, X, -5 + b * w, 17, hx > 0 ? 1 : -1); limb(P().M(hx, -36 + up).q(kx, ky, ex, ey), 11, far ? shade(C.fur) : C.fur); ink(el(ex + 3, ey + 1, 9, 6), C.wht, { w: 5 }); };
  leg(-22, g + .5, 1); leg(30, g + .75, 1); limb(P().M(-40, -52 + up).q(-74, -58, -66 + sin(T * 3) * 7, -104 + cos(T * 3) * 4), 10, C.fur); ink(el(2, -50 + up, 48, 23), C.fur); for (const k of [-16, 0, 16]) line(ln(k, -71 + up, k - 3, -56 + up), 4.5, "#cf8436"); leg(-26, g, 0); leg(26, g + .25, 0);
  at(50, -84 + up * 1.6, () => { mug(); muzzle(9, o.joy); }, .86, sin((g - .1) * 2 * TAU) * .03 * w);
})), [s * (o.dir || 1), s]);

/* ---- 小物。まんなかが (0,0)、だいたい半径 60 に入る大きさ ---- */
const steam = (x, y) => { const w = 7 * sin(T * 4); line(P().M(x, y).q(x + 9 + w, y - 14, x, y - 26).q(x - 9 - w, y - 38, x + 2, y - 50), 4); };
const THING = {
  cup() { steam(0, -26); ink(el(0, 40, 54, 11), C.bro); ink(P().M(-34, -18).q(-32, 38, 0, 38).q(32, 38, 34, -18).z(), C.slate); ink(el(0, -18, 34, 9), "#a8c66c"); },
  broom() { limb(ln(0, -90, 0, 36), 7, C.bro); ink(poly(-14, 34, 14, 34, 30, 82, -30, 82), C.yel); for (const x of [-12, 2, 14]) line(ln(x * .6, 48, x, 76), 3); },
  letter() { ink(rr(-54, -36, 108, 74, 8), C.cream); line(ln(-52, -32, 0, 10, 52, -32), 5); ink(el(0, 6, 11), C.red, { w: 4 }); },
  basket() { ink(P().M(-52, -30).q(-30, -64, 0, -52).q(34, -66, 52, -30).z(), C.wht); ink(P().M(-60, -30).L(-48, 34).q(0, 46, 48, 34).L(60, -30).z(), C.bro); for (const y of [-10, 12]) line(ln(-52, y, 0, y + 7, 52, y), 3.5); },
  horn() { limb(ln(-44, 14, -62, 20), 10, C.navy); ink(P().M(-44, 0).L(40, -44).L(40, 48).L(-44, 28).z(), C.yel); ink(el(40, 2, 15, 46), C.red); line(ln(-22, 34, -14, 56), 8); const u = (T * 1.4) % 1; fade(1 - u, () => { for (const k of [-1, 0, 1]) line(ln(66 + u * 12, 2 + k * 26, 82 + u * 16, 2 + k * 36), 5, C.yel); }); },
  phone() { ink(rr(-34, -58, 68, 116, 14), C.navy); ink(rr(-26, -46, 52, 88, 5), C.sky, { w: 3.5 }); dot(0, 50, 3.5, C.wht); },
  camera() { ink(rr(-50, -26, 100, 66, 14), C.slate); ink(rr(-20, -40, 40, 18, 6), C.slate); ink(el(0, 8, 24), C.wht); ink(el(0, 8, 13), C.navy, { w: 4 }); },
  film() { ink(rr(-56, -38, 112, 76, 14), C.navy); ink(poly(-14, -20, 22, 0, -14, 20), C.yel, { w: 4 }); },
  pen() { at(0, 0, () => { ink(rr(-11, -58, 22, 86, 5), C.yel); ink(poly(-11, 28, 11, 28, 0, 54), C.skin); dot(0, 49, 4, C.blk); ink(rr(-11, -66, 22, 15, 5), C.pink); }, 1, .5 + sin(T * 5) * .07); },
  hand() { at(0, 6, () => { for (const [x, y, r] of [[-26, -20, -.3], [-9, -34, -.08], [9, -35, .08], [26, -24, .26]]) limb(ln(x * .7, 0, x + r * 20, y - 10), 15, C.skin); limb(ln(26, 22, 48, 0), 15, C.skin); ink(rr(-31, -10, 62, 52, 22), C.skin); ink(rr(-33, -9, 60, 20, 6), C.skin, { w: 0 }); ink(rr(-28, 40, 56, 18, 6), C.red); }, 1, sin(T * 4) * .12); },
  quiz() { ink(P().e(0, 0, 50, 46), C.lime); word("？", 0, 2, 66, { halo: 0, c: C.deep }); },
};
const thing = (n, x, y, s = 1, r = 0) => at(x, y, () => keyed(n.length * 13 + n.charCodeAt(0), THING[n]), s, r);
/** 黄緑の丸。ひと筆で囲んでから、中の絵がとびだす */
function ring(x, y, r, p, name, label, col = C.lime) {
  if (p <= 0) return;
  at(x, y + sin(T * 1.7 + x * .01) * 5, () => {
    const q = P(), k = R(x + r), e = (i) => { const u = i / 40 * (TAU + .5), m = r * (1 + .035 * sin(u * 2 + k * 9) + .02 * sin(u * 3 + k * 5)); return [cos(u - 1.9) * m, sin(u - 1.9) * m * .97]; }; for (let i = 0; i <= 40; i++) i ? q.L(...e(i)) : q.M(...e(0));
    fade(seg(p, .1, .45), () => { c.fillStyle = C.wht; c.fill(q.path(3, 2)); }); c.strokeStyle = col; c.lineWidth = r * .075; c.stroke(q.path(3, 2, seg(p, 0, .55)));
    pop(0, label ? -r * .14 : 0, seg(p, .35, .8), () => keyed(name.charCodeAt(0), THING[name]), r / 92); if (label) word(label, 0, r * .7, r * .3, { p: seg(p, .55, 1), max: r * 1.7 });
  });
}

/* ---- 町 ---- */
function home(x, y, w, h, o = {}) {
  at(x, y, () => keyed(o.k || 11, () => drawn(o.p ?? 1, () => {
    const m = w / 2, top = o.rh || w * .42; ink(P().M(-m, 0).L(-m, -h).L(m, -h).L(m, 0), o.col || C.wht);
    if (o.kind === "flat") ink(rr(-m - 10, -h - 20, w + 20, 26, 8), o.roof || C.red); else ink(poly(-m - 16, -h + 4, 0, -h - top, m + 16, -h + 4), o.roof || C.red);
    const n = o.n || 2, rows = o.rows || 1; for (let j = 0; j < rows; j++) for (let i = 0; i < n; i++) { const X = (i - (n - 1) / 2) * (w / n) * .86, Y = -h + 34 + j * 56; ink(rr(X - 17, Y - 14, 34, 34, 5), C.sky, { w: 4.5 }); line(ln(X, Y - 14, X, Y + 20), 3); line(ln(X - 17, Y + 3, X + 17, Y + 3), 3); }
    ink(rr(-19, -52, 38, 54, 14), o.door || C.bro, { w: 5 }); if (o.sign) at(0, -h - top * .36, () => { ink(el(0, 0, 27), C.wht); line(P().M(0, 14).q(-2, 0, 0, -6), 4.5); ink(P().M(0, -2).q(-22, -16, -20, 4).q(-8, 8, 0, -2).z(), C.lime, { w: 3.5 }); ink(P().M(0, -4).q(22, -20, 22, 2).q(8, 6, 0, -4).z(), C.leaf, { w: 3.5 }); });
  })), o.s || 1);
}
const tree = (x, y, s, p = 1, k = 0) => at(x, y, () => keyed(k + 60, () => drawn(p, () => { limb(ln(0, 0, 0, -52), 9, C.bro); k % 2 ? ink(poly(0, -178, 46, -46, -46, -46), "#9cc95a") : ink(el(0, -98, 48, 56), C.lime); line(P().M(-14, -84).q(-8, -100, -18, -116), 4); })), s, sin(T * 1.6 + k) * .03);
const cloud = (x, y, s, p = 1) => at(x, y, () => keyed(90, () => drawn(p, () => ink(P().M(-70, 20).q(-100, -10, -62, -24).q(-48, -62, -6, -44).q(34, -70, 50, -28).q(98, -26, 78, 20).z(), C.wht, { w: 5 }))), s);
const sun = (x, y, s, p = 1) => at(x, y, () => keyed(95, () => drawn(p, () => { for (let i = 0; i < 10; i++) { const a = i * TAU / 10 + T * .25, r = 62 + sin(T * 4 + i * 2) * 4; line(ln(cos(a) * r, sin(a) * r, cos(a) * (r + 22), sin(a) * (r + 22)), 7, C.yel); } ink(el(0, 0, 46), C.yel); })), s);
const ground = (x0, x1, y, p = 1, k = 1, w = 10) => { const q = P().M(x0, y), n = Math.ceil((x1 - x0) / 120); for (let i = 1; i <= n; i++) { const X = x0 + (x1 - x0) * i / n; q.q(X - 60, y + (R(i + k) - .5) * 12, X, y); } c.strokeStyle = C.lime; c.lineWidth = w; c.stroke(q.path(k, 1.6, p)); };
const blob = (x, y, r, col, k) => { c.fillStyle = col; c.beginPath(); for (let i = 0; i <= 40; i++) { const a = i / 40 * TAU, m = r * (1 + .07 * sin(a * 2 + k) + .05 * sin(a * 3 + k * 2)); i ? c.lineTo(x + cos(a) * m, y + sin(a) * m * .9) : c.moveTo(x + m, y); } c.fill(); };
const confetti = (x0, x1, y0, y1, t, n = 30) => { const col = [C.lime, C.yel, C.pink, C.per, C.red, C.slate]; for (let i = 0; i < n; i++) { const u = (t * (.16 + R(i) * .12) + R(i + 40)) % 1; at(mix(x0, x1, R(i + 80)) + sin(u * 9 + i) * 26, mix(y0, y1, u), () => { c.fillStyle = col[i % 6]; if (i % 3) c.fillRect(-7, -4, 14, 8); else { c.beginPath(); c.arc(0, 0, 6, 0, 7); c.fill(); } }, [1, cos(u * 24 + i)], u * 9 + i); } };
const spark = (x, y, r, p, n = 8, col = C.yel) => { if (p <= 0 || p >= 1) return; const a = out(p); for (let i = 0; i < n; i++) { const q = i * TAU / n + .2; line(ln(x + cos(q) * r * (.5 + a * .5), y + sin(q) * r * (.5 + a * .5), x + cos(q) * r * (.62 + a * .7), y + sin(q) * r * (.62 + a * .7)), 7 * (1 - p) + 2, col); } };

/* ---- 動かす。動きはなめらかに、線のゆれは毎秒 6 回。見えていないあいだは止め、重い端末では枚数を減らす ---- */
const calm = matchMedia("(prefers-reduced-motion: reduce)"), live = new Set(); let raf = 0, step = 1000 / 30, was = 0, cost = 0;
function paint(s, now) {
  const w = s.cv.clientWidth, h = s.cv.clientHeight; if (!w || !h) return; const d = min(devicePixelRatio || 1, 2), W = Math.round(w * d), H = Math.round(h * d); if (s.cv.width !== W || s.cv.height !== H) { s.cv.width = W; s.cv.height = H; }
  c = s.c; T = calm.matches ? s.still : s.held + (s.on ? (now - s.t0) / 1000 : 0); boil = floor(T * 6 + 1e-6) % 97; seed = 0; pr = 1; halo = made = null; c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, w, h); c.lineCap = c.lineJoin = "round"; c.save(); s.draw(T, w, h, c); c.restore();
}
function loop(now) {
  raf = 0; if (now - was >= step - 4) { was = now; const a = performance.now(); for (const s of live) { if (!s.cv.isConnected) s.stop(); else if (s.seen && s.on) paint(s, now); } cost = cost * .9 + (performance.now() - a) * .1; step = 1000 / (cost > 26 ? 12 : cost > 13 ? 20 : 30); } go();
}
const go = () => { if (!raf && live.size && !document.hidden && !calm.matches && [...live].some((s) => s.seen && s.on)) raf = requestAnimationFrame(loop); };
document.addEventListener("visibilitychange", go);
/** canvas に描きつづける。draw(秒, 幅, 高さ, ctx)。still は、動きを減らす設定のときに見せる秒 */
function mount(cv, draw, still = 2) {
  const s = { cv, c: cv.getContext("2d"), draw, still, held: 0, t0: performance.now(), seen: true, on: true,
    stop() { live.delete(s); io2.disconnect(); ro.disconnect(); },
    play(on) { if (on === s.on) return; const n = performance.now(); if (s.on) s.held += (n - s.t0) / 1000; s.t0 = n; s.on = on; go(); },
    seek(t) { s.held = t; s.t0 = performance.now(); paint(s, s.t0); }, get t() { return s.held + (s.on ? (performance.now() - s.t0) / 1000 : 0); } };
  const io2 = new IntersectionObserver((e) => { s.seen = e[e.length - 1].isIntersecting; go(); }), ro = new ResizeObserver(() => paint(s, performance.now()));
  io2.observe(cv); ro.observe(cv); live.add(s); go(); document.fonts?.load('20px "Yusei Magic"', "あ").then(() => { wide.clear(); if (cv.isConnected) paint(s, performance.now()); }).catch(() => {}); return s;
}
calm.addEventListener?.("change", () => { for (const s of live) paint(s, performance.now()); go(); });
return { C, CAST, CYCLE, CATCYCLE, P, el, ln, rr, poly, ink, line, dot, limb, at, pop, drawn, edged, keyed, fade, word, long, bubble, man, stroll, foot, catSit, catWalk, thing, ring, home, tree, cloud, sun, ground, blob, confetti, spark, mount, calm, seg, io, back, mix, out, R, c01 };
})();
