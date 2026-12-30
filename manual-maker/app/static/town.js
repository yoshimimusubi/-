// 手描きの町。紹介のアニメ・待っている間の道・上の帯を歩く人・お祝いを、canvas に描く。絵の部品は pen.js
const TOWN = (() => {
const { C, man, stroll, catSit, catWalk, thing, ring, home, tree, cloud, sun, ground, blob, confetti, spark, bubble, word, seg, io, back, mix, out, R, c01, CYCLE, CATCYCLE } = PEN, { sin, cos, abs, min, max, floor, PI } = Math;
const pick = (a, i) => a[((i % a.length) + a.length) % a.length], up = (m, k = 0, T = 0) => [m * 88, -150 + sin(T * 7 + k) * 9, m]; // 上げてふる手
/** 高さ H の紙に、幅いっぱいで描く。W は、いまの画面の幅に合わせた横の長さ */
const sheet = (H, fn) => (t, w, h, c) => { const k = h / H; c.scale(k, k); fn(t, w / k, H, c, k); };
const paper = (c, W, H, y) => { c.fillStyle = C.paper; c.fillRect(0, 0, W, H); c.fillStyle = C.wash; c.fillRect(0, y, W, H - y); };
const bird = (x, y, s, t) => { const f = sin(t * 9) * 10; PEN.at(x, y, () => PEN.line(PEN.P().M(-24, -f).q(-10, -12, 0, 2).q(10, -12, 24, -f), 4.5), s); };
/** 手に持つ物。腰の高さ h を受けとって描く */
const HOLD = {
  letter: (h) => thing("letter", 50, h - 50, .74), basket: (h) => thing("basket", 46, h - 44, .84), phone: (h) => thing("phone", 58, h - 62, .56, .1), camera: (h) => thing("camera", 54, h - 56, .72), film: (h) => thing("film", 54, h - 54, .84), pen: (h) => thing("pen", 62, h - 62, .86),
  cup: (h) => thing("cup", 60, h - 52, .5), notes: (h) => { PEN.ink(PEN.rr(8, h - 96, 92, 76, 7), C.wht); for (const k of [0, 1, 2]) PEN.line(PEN.ln(24, h - 78 + k * 19, 82 - k * 12, h - 78 + k * 19), 5, k ? C.lime : C.yel); }, broom: (h) => thing("broom", 58, h - 30, .8, .12),
};
const carry = (n) => (n ? { hold: HOLD[n], hl: [38, -36, -1], hr: [62, -36, -1] } : {}), front = (n) => (n ? { hold: (h) => PEN.at(-52, 0, () => HOLD[n](h)), hl: [-26, -34, 1], hr: [26, -34, -1] } : {});

/* ---- スケッターのしくみ。家を出て、手伝って、お礼をもらって、町へもどる。1 本の道を、カメラが追いかける ---- */
const plain = (s) => (typeof UI === "undefined" ? s : UI.t(s)); let speak = plain; // ふきだしの言葉。画面で選んだ言葉（tongue.js）。来る方のページでは lang.js が、選んだ言葉に替える
const DUR = 27.4, CUT = [0, 6.4, 13.2, 18.9, DUR], STILL = [3.4, 10.4, 16.7, 24.6];
const film = sheet(600, (t, W, H, c) => {
  t %= DUR; const n1 = stroll(t, 1.1, 0, 640, 1, 130), n2 = stroll(t, 7.3, 640, 745, 1, 110), n3 = stroll(t, 11, 745, 1330, 1, 142), me = t < 7 ? n1 : t < 10.6 ? n2 : n3, far = io(seg(t, 18.7, 20.6)), z = mix(1, W < 1000 ? .56 : .68, far);
  const cx = mix(mix(mix(me.x + 60, 850, io(seg(t, 5.4, 7.4))), me.x + 70, io(seg(t, 11, 12.6))), 1390, io(seg(t, 14.4, 15.8))), X = mix(cx, W < 1000 ? 1060 : 1080, far), gy = 516;
  paper(c, W, H, gy); blob(W * .5 - (X - 700) * .06, 250, 250, C.glow, 1); for (let i = 0; i < 3; i++) cloud(((i * (W + 400) / 3 - X * .16 + t * 5) % (W + 400) + W + 400) % (W + 400) - 200, 70 + R(i) * 60, .5 + R(i + 5) * .3); sun(W * .88 - far * W * .02, 92, .62); bird(W * .3 + t * 30 % 600 - 200, 150 + sin(t) * 14, .7, t); bird(W * .3 + t * 30 % 600 - 262, 176 + sin(t + 1) * 14, .55, t + .3);
  c.save(); c.translate(W / 2, gy); c.scale(z, z); c.translate(-X, 0);
  if (far > 0) { // 丘の上の家と事業所を、黄緑の線がつなぐ
    PEN.fade(far, () => { c.fillStyle = "#e4efc6"; c.beginPath(); c.moveTo(-900, 0); c.bezierCurveTo(-300, -80, 180, -372, 640, -300); c.bezierCurveTo(860, -262, 1160, -262, 1380, -300); c.bezierCurveTo(1840, -372, 2320, -80, 2920, 0); c.fill(); });
    for (const [i, [x, y, s, roof]] of (W < 1000 ? [[420, -326, .62, C.per], [690, -286, .62, C.red], [1330, -286, .62, C.leaf], [1600, -326, .62, C.red]] : [[290, -278, .7, C.red], [560, -322, .7, C.per], [1520, -318, .7, C.leaf], [1790, -268, .7, C.per]]).entries()) {
      home(x, y, 200, 122, { k: 70 + i, roof, s: s * back(seg(t, 19.1 + i * .12, 19.7 + i * .12)), col: "#fff7e6" }); const p = io(seg(t, 20 + i * .25, 21.1 + i * .25)), d = x < 1000 ? -1 : 1, x1 = x - d * 40, y1 = y - 150 * s, x2 = 1000 + d * 70, y2 = -330; if (p <= 0) continue;
      c.strokeStyle = C.lime; c.lineWidth = 12; c.stroke(PEN.P().M(x1, y1).q((x1 + x2) / 2 + d * 30, min(y1, y2) - 130, x2, y2).path(i + 3, 2, p)); if (p < 1) spark(x1, y1, 60, p); const u = (t * .32 + i * .27) % 1, v = 1 - u; if (p >= 1) PEN.dot(v * v * x1 + 2 * v * u * ((x1 + x2) / 2 + d * 30) + u * u * x2, v * v * y1 + 2 * v * u * (min(y1, y2) - 130) + u * u * y2, 13, C.yel);
    }
  }
  home(-210, 0, 220, 130, { k: 21, col: "#fff7e6", roof: C.red }); tree(-30, 0, .9); tree(210, 0, .8, 1, 1); home(400, 0, 210, 124, { k: 22, roof: C.per }); tree(575, 0, .95); home(1000, 0, 470, 226, { k: 23, n: 5, rows: 2, sign: 1, rh: 120, col: "#fff7e6", kind: "" }); tree(1285, 0, .85, 1, 1); tree(1560, 0, 1);
  home(1770, 0, 220, 130, { k: 24, roof: C.leaf, col: "#fff7e6" }); tree(1950, 0, .95);
  ground(-900, 2700, 0, 1, 4);
  const all = far > .4, wave = (i) => (all ? { hop: max(0, sin(t * 5 - i * .7)) * 26 * seg(t, 21, 22), mood: "joy", hl: up(-1, i, t), hr: up(1, i + 2, t) } : {});
  // うしろの人たち
  man("haru", 905, -4, 1, { sit: "chair", look: t < 8.6 ? -.9 : t < 12 ? -.4 : .5, mood: t > 9.2 ? "joy" : "smile", ...(t > 9 && t < 18.7 ? { hold: (h) => thing("cup", 0, h - 40, .5), hl: [-24, -26, 1], hr: [24, -26, -1] } : all ? { hl: up(-1, 3, t), hr: up(1, 4, t) } : t > 7 ? { hl: [-66, -64 + sin(t * 6) * 5, -1] } : {}) });
  man("mio", 1110, -2, 1, all ? wave(5) : { look: -.4 + sin(t * .9) * .5, nod: t > 7.6 && t < 11, mood: t > 8 ? "open" : "smile", ...front("basket") });
  const r = stroll(t, .3, 760, -500, 1, 150); if (t < 9) man("rin", r.x, 4, 1, { ...r, mood: "open", ...(abs(r.x - me.x) < 260 ? { hr: up(1, 0, t) } : {}) });
  if (t > 11.6) { const g = seg(t, 15.2, 15.9), got = g > 0; man("sato", 1490, 0, 1, all ? wave(8) : { look: -.9, mood: got ? "joy" : "smile", nod: got && t < 17, ...(g < 1 ? { hl: [mix(-52, -84, g), -46, 1], hr: [mix(-22, -40, g), -40, -1] } : { hl: [-30, -10], hr: [30, -10] }) }); }
  // 主人公
  const give = seg(t, 8.5, 9.1), own = t > 6.9 && give < 1, got = t > 15.7, hold = own ? carry("cup") : got && !all ? { hold: (h) => thing("letter", 26, h - 48, .66), hl: [2, -38, -1], hr: [54, -38, -1] } : {};
  const say = t < 1.1 ? { hr: up(1, 0, t), mood: "open" } : t > 9.2 && t < 10.9 ? { hr: up(1, 0, t), mood: "joy", look: .9 } : got && !all ? { mood: "joy", hop: abs(sin((t - 15.7) * 5)) * 24 * (t < 17.5 ? 1 : 0), look: .5 } : { look: t < 6 ? .4 : .9, mood: "open" };
  man("nao", me.x, 8, 1, all ? { ...wave(7), w: 0 } : { ...say, ...hold, ...me, ...(own && give > 0 ? { hold: (h) => thing("cup", mix(60, 118, io(give)), h - 52, .5), hl: [mix(38, 78, give), -36, -1], hr: [mix(62, 92, give), -36, -1] } : {}) });
  if (t > 11.6 && t < 15.7) PEN.edged(() => thing("letter", mix(1424, 1376, io(seg(t, 15.2, 15.7))), -134, .66)); spark(1356, -150, 100, seg(t, 15.7, 16.4));
  const k = stroll(t, 1.6, -170, 480, 1, 130); all ? catSit(1240, 6, 1, { paw: 1, hop: max(0, sin(t * 5)) * 20 }) : t < 7 ? catWalk(k.x, 14, 1, { go: k.x / CATCYCLE, w: k.w }) : catSit(480, 14, 1, { paw: 0, look: 1 });
  if (all) { man("gen", 640, 2, 1, { sit: "wheel", mood: "joy", hl: up(-1, 1, t), hr: up(1, 6, t) }); man("rin", 440, 4, 1, wave(2)); man("joe", 1690, 4, 1, wave(9)); if (W > 1000) { man("ken", 1862, 4, 1, wave(11)); } }
  if (!all) { bubble(speak("いってきます！"), mix(60, 90, seg(t, 0, 2)) + me.x, -338, 34, seg(t, .1, .8) * (1 - seg(t, 2, 2.3)), { tip: -30 }); bubble(speak("お茶をどうぞ"), 750, -338, 34, seg(t, 7.9, 8.5) * (1 - seg(t, 10.2, 10.5))); bubble(speak("ありがとう！"), 1480, -354, 38, seg(t, 15.3, 15.9) * (1 - seg(t, 18.3, 18.6))); }
  c.restore(); if (all) confetti(0, W, -20, gy, t, 26);
  const veil = max(1 - seg(t, 0, .4), seg(t, DUR - .4, DUR)); if (veil > 0) { c.globalAlpha = veil; c.fillStyle = C.paper; c.fillRect(0, 0, W, H); c.globalAlpha = 1; }
});
/** 文章・番号のボタン・止めるボタンといっしょに動かす */
function play(fig) {
  if (fig.stage) return; const cv = fig.querySelector("canvas"), ps = [...fig.querySelectorAll("figcaption p")], bs = [...fig.querySelectorAll("[data-cut]")], st = fig.querySelector("[data-still]"); let now = -1;
  const s = (fig.stage = PEN.mount(cv, (t, w, h, c) => { film(t, w, h, c); const u = t % DUR, n = CUT.findIndex((x, i) => u < CUT[i + 1]); if (n !== now) { now = n; ps.forEach((p, i) => p.classList.toggle("on", i === n)); bs.forEach((b, i) => (i === n ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"))); } }, STILL[3]));
  const say = () => { fig.classList.toggle("off", !s.on); st.setAttribute("aria-label", s.on ? "絵の動きを止める" : "絵を動かす"); };
  st.onclick = () => { s.play(!s.on); say(); }; bs.forEach((b, i) => (b.onclick = () => { const q = PEN.calm.matches || !s.on; if (PEN.calm.matches) s.still = STILL[i]; s.seek(q ? STILL[i] : CUT[i] + .01); }));
}

/* ---- 待っている間の道。歩きつづけ、進むたびに仲間がふえる ---- */
const CREW = [["nao", "film"], ["mio", "pen"], ["ken", "notes"], ["rin", "camera"]], SAY = {
  queued: ["動画を受け取りに行くよ", "よろしくお願いします！"], converting: ["動画を受け取りました！", "見やすい形に整えています"], transcribing: ["声を文字にしているよ", "言い間違いは取り除くね"], drafting: ["順番にならべているよ", "ふむふむ、次は…", "足りない所は、あとで聞くね"],
  rendering: ["いい場面を選んでいるよ", "映った顔はぼかすね", "もう少しでできあがり！"], page: ["ページをしあげているよ", "もう少し！"], idle: ["知らせてもらえるのを待っているよ"],
}, HI = ["わっ！", "いっしょに歩こう", "あと少し！", "いい天気だね", "おじゃまします", "ふふっ"], POST = { converting: "スタート", transcribing: "文字おこし", drafting: "手順づくり", rendering: "写真と動画", page: "ページづくり" };
const SIDE = ["home", "tree", "haru", "tree", "home", "wash", "tree", "gen", "care", "tree", "sit", "home", "tree", "joe"];
function road(cv) {
  let dist = 0, v = 0, was = 0, W = 1000, K = 1, at = { stage: "queued", go: true, n: 0 }, posts = [], join = [0, null, null, null], hops = {}, talk = null, next = 1.2, turn = 0; const V = 132;
  const crew = () => { const s = min(1, K * 1.04), gap = max(168 * s, min(200, W * .19)), n = join.filter((x) => x !== null).length, x0 = (n - 1) * gap / 2 + 40 * s; return { s, xs: join.map((j, i) => (j === null ? null : x0 - i * gap)) }; }; let slots = [];
  const draw = sheet(460, (t, w, H, c) => {
    W = w; K = min(1, W / 900); if (!was) dist = 660 - W / 2 - min(430, W * .4); const dt = min(.1, max(0, t - was)); was = t; v += ((at.go ? V : 0) - v) * min(1, dt * 3); dist += v * dt; const walk = v / V, gy = 372, { s, xs } = crew(), nx = dist;
    xs.forEach((x, i) => { if (x !== null) slots[i] = slots[i] === undefined ? x : slots[i] + (x - slots[i]) * min(1, dt * 1.6); });
    paper(c, W, H, gy); blob(W * .32, 190, 190, C.glow, 2); for (let i = 0; i < 4; i++) { const m = W + 320; cloud((((i * m / 4 - nx * .12) % m) + m) % m - 160, 62 + R(i + 2) * 62, .42 + R(i + 9) * .26); } sun(W * .9, 78, .5); const b = (t * 46) % (W + 900); bird(W + 40 - b, 96 + sin(t * 1.3) * 16, .6, t); bird(W + 94 - b, 122 + sin(t * 1.3 + 1) * 16, .5, t + .4);
    c.save(); c.translate(0, gy); c.fillStyle = "#e4efc6"; c.beginPath(); c.moveTo(-10, 4); for (let x = -10; x <= W + 40; x += 40) c.lineTo(x, -34 - 26 * sin((x + nx * .3) * .0052) - 12 * sin((x + nx * .3) * .013)); c.lineTo(W + 40, 4); c.fill();
    const gap = 330; for (let i = floor((nx - 420) / gap); i * gap < nx + W + 420; i++) { // 道ばた
      const x = i * gap - nx + (R(i) - .5) * 90, k = pick(SIDE, i), hop = hops["r" + i] ? max(0, sin((t - hops["r" + i]) * 6)) * 30 * (t - hops["r" + i] < 1.05) : 0, near = seg(260 - abs(x - W * .5), 0, 90);
      if (k === "home") home(x, 0, 190, 112, { k: 30 + (i % 3), roof: pick([C.red, C.per, C.leaf], i), col: i % 2 ? "#fff7e6" : C.wht }); if (k === "tree") tree(x, 0, .8 + R(i + 3) * .35, 1, floor(R(i + 7) * 4));
      if (k === "care") home(x, 0, 330, 176, { k: 40, n: 4, rows: 2, sign: 1, rh: 92, col: "#fff7e6" }); if (k === "haru") man("haru", x, -3, .82, { sit: "chair", mood: near > .5 ? "joy" : "smile", look: c01(.5 + (W / 2 - x) / W) * 2 - 1, hr: near > .1 ? up(1, i, t) : null });
      if (k === "gen") man("gen", x, -3, .82, { sit: "wheel", mood: near > .5 ? "joy" : "smile", look: -.6, hl: near > .1 ? up(-1, i, t) : null }); if (k === "joe") man("joe", x, -3, .82, { hop, mood: near > .5 ? "open" : "smile", look: -.5, hr: near > .1 ? up(1, i, t) : null });
      if (k === "sit") catSit(x, -2, .95, { paw: near > .4, look: -1 }); if (k === "wash") { for (const m of [-1, 1]) PEN.limb(PEN.ln(x + m * 92, 0, x + m * 92, -138), 6, C.bro); PEN.line(PEN.P().M(x - 92, -134).q(x, -116, x + 92, -134), 3.5); for (const m of [-1, 0, 1]) PEN.at(x + m * 52, -122 + (m ? -2 : 4), () => PEN.ink(PEN.P().M(-19, 0).L(19, 0).q(22 + sin(t * 2 + m) * 5, 28, 19 + sin(t * 2 + m) * 7, 56).L(-19 + sin(t * 2 + m) * 7, 56).z(), pick([C.wht, C.sky, C.pink], m + 1), { w: 5 }), 1, sin(t * 2 + m) * .05); }
    }
    ground(-60 - (nx % 120), W + 180, 0, 1, floor(nx / 120) % 50 + 2); c.strokeStyle = C.lime; c.lineWidth = 5; for (let i = floor(nx / 150); i * 150 < nx + W + 60; i++) { const x = i * 150 - nx + R(i) * 80, y = 26 + R(i + 1) * 40; c.stroke(PEN.ln(x, y, x + 16 + R(i + 2) * 18, y).path(i % 40, 1)); }
    posts = posts.filter((p) => p.x - nx > -200); for (const p of posts) PEN.at(p.x - nx, 0, () => PEN.keyed(500, () => { PEN.limb(PEN.ln(0, 6, 0, -150), 9, C.bro); PEN.ink(PEN.P().M(-78, -196).L(66, -196).L(96, -168).L(66, -140).L(-78, -140).z(), C.yel); word(speak(p.s), -2, -168, 28, { halo: 0, c: "#4b3a10", max: 128 }); }), .94);
    slots.forEach((x, i) => {
      if (join[i] === null) return; const j = c01((t - join[i]) / 3.4), X = W / 2 + mix(-W / 2 - 200, x, i ? io(j) : 1), h = hops[i] ? t - hops[i] : 9, w = max(walk, j < .98 && i ? 1 : 0) * (h < .8 ? .25 : 1), go = (nx + X) / (CYCLE * s) + i * .23, talking = talk && talk.i === i && t < talk.end;
      const hopY = h < .8 ? sin(h / .8 * PI) * 46 : 0, [who, item] = CREW[i];
      man(who, X, 8, s, { go, w, hop: hopY, mood: h < 1.4 ? "joy" : talking ? "open" : "smile", look: i ? .5 : .2, ...(h < .8 ? { hl: up(-1, 0, t), hr: up(1, 0, t) } : w > .4 ? carry(item) : front(item)) });
      if (i === 0) { const cx = X - 104 * s, ch = hops.cat ? t - hops.cat : 9; if (W > 620) w > .3 && ch > .8 ? catWalk(cx, 18, s * .86, { go: (nx + X) / (CATCYCLE * s * .86), w }) : catSit(cx, 18, s * .9, { paw: ch < 1.6 || !at.go, hop: ch < .8 ? sin(ch / .8 * PI) * 40 : 0 }); }
    });
    if (t > next) { const live = join.map((j, i) => (j !== null && t - j > 3 ? i : -1)).filter((i) => i >= 0), lines = SAY[at.go ? at.stage : "idle"] || SAY.queued; if (live.length) talk = { i: live[live.length - 1 - (turn % min(2, live.length))], s: pick(lines, turn), at: t, end: t + 3.6 }; turn++; next = t + 6.6; }
    if (talk && t < talk.end + .1) { const x = W / 2 + slots[talk.i], say = speak(talk.s), z1 = 31 * max(.86, s), z = min(z1, z1 * (W - 24) / (PEN.long(say, z1) + z1 * 1.5)), half = (PEN.long(say, z) + z * 1.5) / 2 + 6, X = min(W - half, max(half, x)); bubble(say, X, -296 * s - 34, z, min(seg(t, talk.at, talk.at + .8), 1 - seg(t, talk.end - .15, talk.end)), { tip: max(-half + 60, min(half - 60, x - X)) }); }
    c.restore();
  });
  const s = PEN.mount(cv, draw, 6); cv.style.cursor = "pointer";
  cv.onpointerdown = (e) => { const r = cv.getBoundingClientRect(), k = 460 / r.height, x = (e.clientX - r.left) * k, t = s.t; let best = 95, hit = -1; slots.forEach((p, i) => { const d = abs(W / 2 + p - x); if (join[i] !== null && d < best) { best = d; hit = i; } }); if (hit < 0) return; hops[hit] = t; hops.cat = t + .15; talk = { i: hit, s: pick(HI, turn++), at: t, end: t + 2.2 }; next = t + 5; };
  s.set = (o) => { // n は何番目の段階か。進むと、道しるべが来て、仲間が加わる
    if (o.stage !== at.stage && POST[o.stage] && s.told) posts.push({ x: dist + W + 160, s: POST[o.stage] }); if (o.stage !== at.stage) next = s.t + 1; const first = !s.told; s.told = true; at = { ...at, ...o };
    for (let i = 1; i <= min(3, at.n); i++) if (join[i] === null) join[i] = first ? -9 : s.t; if (PEN.calm.matches) s.seek(0);
  };
  return s;
}

/* ---- 上の帯を、右へ左へ歩く人たち。さわると跳ねる ---- */
function parade(cv, who = ["nao", "mio", "rin", "sato", "joe", "ken"]) {
  const hold = { nao: "film", mio: "basket", sato: "notes", rin: "camera", joe: "cup", ken: "letter" }, H = 200, hops = {}; let on = [];
  const s = PEN.mount(cv, sheet(H, (t, W, h, c) => {
    const n = W > 1500 ? 5 : W > 900 ? 4 : 2, z = .54, span = W + 260; c.translate(0, H - 14); on = [];
    for (let i = 0; i < n; i++) { // 右端まで歩いたら、また左から。途中で 1 度立ち止まって手をふる。同じ人が 2 人出ないよう、列ごとに顔ぶれを分ける
      const v = 74 + R(i + 2) * 26, stop = span * (.24 + .52 * R(i + 20)), T1 = span / v + 3.4, lap = floor((t + i * T1 / n + 40) / T1), u = (t + i * T1 / n + 40) % T1, name = pick(who.filter((_, k) => k % n === i), lap), dir = i % 2 ? -1 : 1;
      const a = stroll(u, 0, 0, stop, z, v), b = stroll(u, stop / v + 3, stop, span, z, v), q = u < stop / v + 2.8 ? a : b, X = dir > 0 ? q.x - 130 : W + 130 - q.x, k = hops[i] ? t - hops[i] : 9, w = q.w * (k < .8 ? .2 : 1), jump = k < .8 ? sin(k / .8 * PI) * 34 : 0;
      on.push(X); man(name, X, 0, z, { go: q.go, w, dir, hop: jump, halo: C.wht, mood: w < .4 ? "joy" : "smile", look: w < .4 ? 0 : .3, ...(w > .4 ? carry(hold[name]) : { hr: up(1, i, t) }) });
    }
    const cu = (t * 60) % (span + 900), cx = cu - 130; catWalk(cx, 2, .62, { go: cx / (CATCYCLE * .62), w: 1 });
  }), 7);
  cv.onpointerdown = (e) => { const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) * H / r.height, i = on.map((p) => abs(p - x)).reduce((b, d, i, a) => (d < a[b] ? i : b), 0); if (abs(on[i] - x) < 70) hops[i] = s.t; }; return s;
}
/** 送っている間、動画を持って、進み具合の上を歩く。get は 0〜1 */
function carrier(cv, get) {
  let x = 0, v = 0, was = 0; const H = 190;
  return PEN.mount(cv, sheet(H, (t, W, h, c) => { const dt = min(.1, max(0, t - was)); was = t; const goal = (W - 130) * c01(get()), z = .62, go = goal - x; v += (min(150, go * 1.1) - v) * min(1, dt * 4); x += v * dt; c.translate(66, H - 6); const w = c01(v / 26); man("nao", x, 0, z, { go: x / (CYCLE * z), w, mood: w > .5 ? "open" : "smile", look: .6, ...(w > .4 ? carry("film") : front("film")) }); const X = x - 78; if (X > -20) w > .4 ? catWalk(X, 2, .56, { go: X / (CATCYCLE * .56), w }) : catSit(X, 2, .58, { look: 1 }); }), 1);
}
/** できあがり！ 下からみんなが顔を出す */
function cheer(people = true) {
  if (PEN.calm.matches) return; const cv = Object.assign(document.createElement("canvas"), { className: "cheer" }); cv.setAttribute("aria-hidden", "true"); document.body.append(cv);
  const s = PEN.mount(cv, (t, w, h, c) => { const z = min(.7, max(.46, w / 1700), h * .34 / 300), who = ["mio", "nao", "haru", "sato", "gen", "rin", "ken"], n = max(3, min(7, floor(w / (170 * z)))), y = h - 4, off = io(seg(t, 3.5, 4.1)); PEN.fade(1 - seg(t, 3.6, 4.2), () => confetti(0, w, -30, h, t + 2, 46)); if (people) for (let i = 0; i < n; i++) { const p = back(seg(t, i * .09, .5 + i * .09)) - off; man(pick(who, i), w * (i + .5) / n, y + (1 - p) * 290 * z, z, { hop: abs(sin(t * 5 + i)) * 30 * (t > .6), mood: "joy", hl: up(-1, i, t), hr: up(1, i + 1, t) }); } if (t > 4.3) end(); }, 1), end = () => { s.stop(); cv.remove(); removeEventListener("pointerdown", end, true); }; addEventListener("pointerdown", end, true); // 何か押したら、すぐ引っこむ
}

/** 動画を選ぶ枠の上にすわる猫。hi() で手をあげる */
function cat(cv) {
  let at = -9; const s = PEN.mount(cv, sheet(170, (t, W, H, c) => { const h = t - at, up = h < 2.2 || t % 9 > 7.4; c.translate(W / 2 - 14, H - 8); catSit(0, 0, 1, { paw: up, look: sin(t * .7), hop: h < .7 ? sin(h / .7 * PI) * 24 : 0 }); }), 1);
  s.hi = () => { at = s.t; }; cv.onpointerdown = s.hi; return s;
}

/* ---- スケッターだよりの挿し絵。種類ごとに場面が変わる ---- */
const ART = {
  report(t, W, H) { // 手紙が届く
    const x = W / 2, a = stroll(t, .2, -90, x - 96, .92, 210), g = seg(t, a.end - .1, a.end + .6); home(x + 92, 0, 190, 120, { k: 61, sign: 1, rh: 84, col: "#fff7e6", p: seg(t, 0, .7) }); tree(x + 226, 0, .8, seg(t, .2, .8)); man("ken", a.x, 4, .92, { ...a, look: .8, mood: g > 0 ? "joy" : "open", ...(g > 0 ? { hr: [80, -112 + sin(t * 5) * 6, 1], hl: [-34, -12], hold: (h) => thing("letter", 112, h - 140 + sin(t * 5) * 6, .84, .06) } : carry("letter")) }); spark(x - 12, -230, 90, seg(t, a.end + .3, a.end + 1)); },
  note(t, W) { const x = W / 2; man("haru", x + 86, 0, .92, { sit: "chair", look: -.5, mood: t % 4 > 2.4 ? "joy" : "smile", nod: t % 4 > 3 }); const a = stroll(t, .1, -80, x - 96, .92, 230); man("mio", a.x, 4, .92, { ...a, look: .7, mood: "open", ...(a.w > .4 ? carry("notes") : { hold: (h) => PEN.at(-54, 0, () => HOLD.notes(h)), hl: [-40, -40, 1], hr: [40, -40, -1] }) }); },
  insta(t, W) { const x = W / 2; for (const [i, w] of ["joe", "rin"].entries()) man(w, x + (i ? 84 : -84), 0, .92 * back(seg(t, i * .15, .5 + i * .15)), { look: i ? -.4 : .4, mood: "joy", hop: abs(sin(t * 4 + i)) * 12, ...(i ? { hold: (h) => thing("phone", 0, h - 58, .66), hl: [-26, -34, 1], hr: [26, -34, -1] } : { hr: up(1, 0, t) }) }); },
  num(t, W) { const x = W / 2; ["nao", "sato", "joe"].forEach((w, i) => man(w, x + (i - 1) * 128, 4 - (i === 1 ? 6 : 0), .86 * back(seg(t, i * .16, .5 + i * .16)), { hop: max(0, sin(t * 5 - i * .9)) * 34, mood: "joy", hl: up(-1, i, t), hr: up(1, i, t) })); confetti(0, W, -330, 0, t, 16); },
  quiz(t, W) { const x = W / 2, a = t > 3.4; man("rin", x + 78, 2, .92, { look: a ? 0 : -.7, tilt: a ? 0 : -.1, mood: a ? "joy" : "smile", hop: a && t < 4.6 ? abs(sin((t - 3.4) * 5.2)) * 32 : 0, ...(a ? { hl: up(-1, 0, t), hr: up(1, 1, t) } : { hr: [26, -78, -1] }) }); ring(x - 92, -170, 80, seg(t, .1, 1), a ? "hand" : "quiz", "", a ? C.yel : C.lime); spark(x - 92, -170, 128, seg(t, 3.4, 4.1)); },
};
/** kind の挿し絵を描く。restart() で、はじめから */
function art(cv, kind) { return PEN.mount(cv, sheet(360, (t, W, H, c) => { const y = 316; paper(c, W, H, y); blob(W / 2, 160, 150, C.glow, kind.length); cloud(W * .16 + sin(t * .4) * 12, 60, .42); cloud(W * .84 + sin(t * .3) * 12, 44, .34); c.translate(0, y); ground(-20, W + 20, 0, 1, 7); (ART[kind] || ART.note)(t, W, H); }), 5); }
/** root の中の、紹介のアニメと、上の帯を動かしはじめる */
const start = (root) => { root.querySelectorAll(".town").forEach(play); root.querySelectorAll("[data-parade]").forEach((c) => parade(c)); };
return { DUR, CUT, STILL, tongue: (f = plain) => { speak = f; }, film, play, road, parade, carrier, cheer, cat, art, start };
})();
TOWN.start(document);
try { if (sessionStorage.getItem("mm-new") === location.pathname) { sessionStorage.removeItem("mm-new"); TOWN.cheer(); toast("手順書ができました！"); } } catch {} // 作っている画面から来たとき
