// 動く手順書。町の人が線の上を歩きながら、手順を1つずつ案内する。写真・絵・言葉は手順書のものをそのまま使う。
// FILM から呼ばれる。o.guide = { doc, photos, who }。
const GUIDE = (() => {
  const { seg, io, back, mix, C, PALS } = PEN, sin = Math.sin, abs = Math.abs, TR = .6, WHO = { sato: 'おだんごの人', nao: '短い髪の人', mio: '長い髪の人', rin: 'ポニーテールの人', joe: '赤い服の人', ken: 'スーツの人', haru: '白い髪の人' };
  const TWIN = { tea: 'cup', coffee: 'cup', drink: 'cup', teapot: 'cup', broom: 'broom', talk: 'talk', clock: 'clock', meal: 'tray', cake: 'cake', music: 'guitar', camera: 'camera', pc: 'laptop', heart: 'sprout', water: 'drop', plug: 'bolt', pen: 'pen', write: 'pen', plant: 'sprout', bag: 'bag', sponge: 'wash', mail: 'letter', card: 'cards' }; // 同じ物の、動く絵
  let c, V, T, pal, G, L; const kept = new WeakMap();
  const f = z => `400 ${z}px ${PEN.font}`, wd = k => (G.doc.labels && G.doc.labels[k]) || LABEL[k];

  /** 日本語の文を、読点や言葉の切れ目を選んで折る */
  function fold(s, font, max) { const a = foldAt(s, font, max); if (a.length > 1 && [...a[a.length - 1]].length < 4) for (const k of [.94, .88, .82]) { const b = foldAt(s, font, max * k); if (b.length === a.length && [...b[b.length - 1]].length > 3) return b; } return a; }
  function foldAt(s, font, max) {
    if (CPLX.test(s) || !/[ぁ-んァ-ヶ一-龠]/.test(s)) return wrap(s, font, max); const out = [];
    for (const para of s.split('\n')) { let g = [...para.trim()]; while (g.length) { let n = 1; while (n < g.length && tw(g.slice(0, n + 1).join(''), font) <= max) n++; if (n >= g.length) { out.push(g.join('')); break; } let best = n, low = 99; for (let i = n; i > Math.max(1, n * .62); i--) { const a = g[i - 1], b = g[i]; if (NO_START.test(b) || NO_END.test(a) || /[0-9A-Za-z]/.test(a) && /[0-9A-Za-z]/.test(b)) continue; const k = (/[、。！？!?]/.test(a) ? 0 : /[ぁ-ん」）]/.test(a) && /[一-龠ァ-ヶ「（0-9A-Za-z]/.test(b) ? 1 : 5) + (n - i) * .55; if (k < low) { low = k; best = i; } } out.push(g.slice(0, best).join('')); g = g.slice(best); } }
    return out;
  }

  /* ---- 場面わりと時間 ---- */
  /** 言葉のかたまりを、枠 (w, h) に入る大きさで組む。items: [種類, 文, 大きさ] */
  function fit(items, w, h) {
    let out; for (let z = 1; z > .42; z -= .06) {
      let y = 0; out = []; for (const [k, s, size] of items) { if (!s) continue; const px = Math.round(size * z), mark = k === 'ok' || k === 'warn' ? px * 1.5 : 0, ls = k === 'title' ? wrap(s, f(px), w, 'phrase') : fold(s, f(px), w - mark), lh = px * (k === 'title' ? 1.28 : 1.5); y += out.length ? px * (k === 'body' ? .5 : .62) : 0; out.push({ k, ls, px, lh, y, mark }); y += ls.length * lh; }
      out.h = y; if (y <= h) break;
    } return out;
  }
  const len = (...s) => s.filter(Boolean).join('').length;
  function plan(g, v) {
    let m = kept.get(g); if (!m) kept.set(g, m = {}); const key = v ? 't' : 'y'; if (m[key]) return m[key]; const keep = G; G = g;
    const d = g.doc, W = v ? 900 : 1600, tw0 = v ? 760 : 690, S = [], add = (k, sec, o = {}) => S.push({ k, sec, ...o });
    add('open', Math.min(6, 3.4 + len(d.lead) / 16), { t: fit([['org', d.org, 34], ['title', d.title || '手順書', v ? 92 : 88], ['body', d.lead, 42], ['meta', [d.time, d.place].filter(Boolean).join('　'), 32]], tw0, v ? 470 : 480) });
    const items = d.items.filter(Boolean).slice(0, 12); if (items.length) add('items', Math.min(8, 2.6 + items.length * .5), { items, t: fit([['title', wd('items'), 64]], v ? 780 : 1300, 100) });
    const note = k => d[k] && add('note', Math.min(10, 2.4 + len(d[k]) / 9), { t: fit([['title', wd(k), 54], ['body', d[k], v ? 48 : 46]], v ? 640 : 1120, v ? 620 : 330) }); note('rule');
    const steps = d.steps.filter(s => s.title || s.body || s.photo); steps.forEach((s, i) => { const has = s.photo && g.photos[s.photo.id] || ICONS[s.icon]; add('step', Math.max(4.4, Math.min(10, 2.8 + len(s.title, s.body, s.check, s.warn) / 9)), { s, i, a: v ? fit([['title', s.title, 70]], 640, 190) : null, t: fit([...(v ? [] : [['title', s.title, 66]]), ['body', s.body, 46], ['ok', s.check, 42], ['warn', s.warn, 42]], v ? 760 : has ? 660 : 1200, v ? (has ? 300 : 700) : 480) }); });
    note('help'); add('end', 5, { t: fit([['title', d.labels ? d.title : 'できました！', v ? 110 : 124], ['body', d.done, 44]], v ? 760 : 1200, v ? 560 : 380) });
    let at = 0; for (const x of S) { x.at = at; at += x.sec; } G = keep; const r = { S, n: steps.length, dur: Math.round(at * 10) / 10, W }; if (document.fonts.check('400 20px "Yusei Magic"', 'あ')) m[key] = r; return r;
  }

  /* ---- 絵 ---- */
  function cover(im, ph, x, y, w, h) { const iw = im.naturalWidth || im.width, ih = im.naturalHeight || im.height, z = Math.max(w / iw, h / ih) * (ph.z || 1), sw = w / z, sh = h / z; c.drawImage(im, Math.max(0, Math.min(iw - sw, (ph.fx ?? .5) * iw - sw / 2)), Math.max(0, Math.min(ih - sh, (ph.fy ?? .5) * ih - sh / 2)), sw, sh, x, y, w, h); }
  /** 手順の絵。動く絵があればそれを、なければ線画をゆらして使う */
  function art(icon, r) { if (TWIN[icon]) return PEN.thing(TWIN[icon], 0, 0, r / 74); if (!ICONS[icon]) return; const p = ICON_PATH[icon] ||= new Path2D(ICONS[icon].p), z = r * 1.16 / 24, b = Math.floor(T * 6) % 3; c.save(); c.rotate((b - 1) * .014 + sin(T * 3) * .03); c.scale(z, z); c.translate(-12, -12); c.lineCap = c.lineJoin = 'round'; c.strokeStyle = C.lime; c.lineWidth = 3.4; c.globalAlpha = .55; c.translate(.7, .7); c.stroke(p); c.globalAlpha = 1; c.translate(-.7, -.7); c.strokeStyle = C.ink; c.lineWidth = 1.5; c.stroke(p); c.restore(); }
  /** 写真は手描きの枠に、絵は黄緑の丸に入れる */
  function pic(ph, icon, x, y, r, p, tip = 0) {
    const im = ph && G.photos[ph.id]; if (!im) return PEN.ring(x, y, r, p, () => art(icon, 88), '', { bg: pal.paper });
    if (p <= 0) return; const w = r * 2.5, h = r * 1.88, a = back(seg(p, 0, .6)); PEN.at(x, y + sin(T * 1.6) * 4, () => { const q = PEN.rr(-w / 2, -h / 2, w, h, 34); PEN.ink(PEN.rr(-w / 2 + 12, -h / 2 + 14, w, h, 34), pal.lime, { w: 0, a: .7 }); c.save(); c.clip(q.path(7, 2)); cover(im, ph, -w / 2 - 4, -h / 2 - 4, w + 8, h + 8); c.restore(); PEN.line(q, 8); }, [Math.max(.01, a), Math.max(.01, a)], tip + (1 - Math.min(1, p)) * -.12);
  }
  /** 組んだ言葉を書いていく。d 秒から */
  function text(t, x, y, u, o = {}) {
    let d = 0; for (const b of t) {
      const sp = b.k === 'title' ? .05 : .022, col = b.k === 'org' || b.k === 'meta' ? C.ink : b.k === 'ok' ? C.deep : b.k === 'warn' ? '#b23a16' : b.k === 'title' ? C.deep : '#3c3a34';
      if (b.mark) { const q = seg(u, d, d + .35), r = b.px * .56, X = x + r, Y = y + b.y + b.lh / 2; PEN.pop(X, Y, q, () => { PEN.ink(PEN.el(0, 0, r), b.k === 'ok' ? C.lime : C.yel, { w: 4.5 }); if (b.k === 'ok') PEN.drawn(seg(u, d + .25, d + .6), () => PEN.line(PEN.ln(-r * .5, 0, -r * .1, r * .42, r * .62, -r * .5), 7)); else { PEN.line(PEN.ln(0, -r * .5, 0, r * .12), 6); PEN.dot(0, r * .48, 4, C.ink); } }); d += .2; }
      b.ls.forEach((l, j) => { const n = Math.max(1, [...l].length), T1 = n * sp + .25, Y = y + b.y + b.lh * (j + .5), w = tw(l, f(b.px)), X = o.mid ? x - w / 2 : x + b.mark; if (b.k === 'title') PEN.marker(X + w / 2, Y + b.px * .36, w + 24, b.px * .28, io(seg(u, d + .1, d + T1 + .1))); PEN.word(l, X, Y, b.px, { al: 'l', p: seg(u, d, d + T1), c: col, halo: b.k === 'title' ? pal.paper : 0 }); d += T1 * .72; }); d += .08;
    }
  }

  const draws = {
    open(s, u, v) { PEN.blob(v ? 450 : 1150, v ? 940 : 330, v ? 400 : 420, pal.blob, 2); const tx = v ? 70 : 90; text(s.t, tx, v ? 120 : Math.max(60, 300 - s.t.h / 2), u - .3); pic(G.doc.cover, G.doc.icon || coverIcon(G.doc), v ? 450 : 1190, v ? 910 : 320, v ? 235 : 225, seg(u, .3, 1.3), .02); PEN.spark(v ? 450 : 1190, v ? 910 : 320, 330, seg(u, 1.1, 1.7), 14); },
    items(s, u, v) {
      const n = s.items.length, two = !v && n > 6, col = v ? (n < 3 ? 1 : n < 7 ? 2 : 3) : n > 6 ? Math.ceil(n / 2) : n, rows = Math.ceil(n / col), cw = (v ? 820 : two ? 1300 : 1440) / col, rh = v ? Math.min(400, 900 / rows) : rows > 1 ? 262 : 420, r = Math.min(cw * .4, rh * .34, v ? 136 : 142); text(s.t, V.W / 2, v ? 120 : 34, u - .1, { mid: 1 });
      s.items.forEach((n0, i) => { const k = Math.floor(i / col), inRow = k === rows - 1 ? n - k * col : col, x = V.W / 2 + (two ? 90 : 0) + (i % col - (inRow - 1) / 2) * cw, y = (v ? 660 - (rows - 1) * rh / 2 : rows > 1 ? 205 : 305) + k * rh, p = seg(u, .4 + i * .16, 1.3 + i * .16); PEN.ring(x, y, r, p, () => art(itemIcon(G.doc, n0, i) || 'done', 88)); const z = v ? 34 : 34, ls = balance(n0, f(z), cw - 16).slice(0, 2); ls.forEach((l, j) => PEN.word(l, x, y + r + 32 + j * z * 1.25, z, { p: seg(u, .8 + i * .16, 1.4 + i * .16), max: cw - 12, halo: pal.paper })); });
    },
    note(s, u, v) { const w = v ? 780 : 1290, h = s.t.h + (v ? 130 : 96), x = V.W / 2, y = v ? 560 : 290, a = back(seg(u, .1, .5)), px = Math.max(-w / 2 + 90, Math.min(w / 2 - 90, L.px - x)); PEN.at(x, y, () => { PEN.ink(PEN.P().M(-w / 2 + 50, -h / 2).L(w / 2 - 50, -h / 2).q(w / 2, -h / 2, w / 2, -h / 2 + 50).L(w / 2, h / 2 - 50).q(w / 2, h / 2, w / 2 - 50, h / 2).L(px + 34, h / 2).L(px + 6, h / 2 + 52).L(px - 30, h / 2).L(-w / 2 + 50, h / 2).q(-w / 2, h / 2, -w / 2, h / 2 - 50).L(-w / 2, -h / 2 + 50).q(-w / 2, -h / 2, -w / 2 + 50, -h / 2).z(), C.wht, { w: 7 }); }, Math.max(.01, a)); if (a > .6) text(s.t, x - w / 2 + (v ? 70 : 84), y - s.t.h / 2, u - .45); },
    step(s, u, v) {
      const has = s.s.photo && G.photos[s.s.photo.id] || ICONS[s.s.icon], nx = v ? 118 : has ? 118 : 160, ny = v ? 190 : has ? 108 : 300, X = v ? 450 : 400, Y = v ? (s.a.length ? 545 : 460) : 318;
      PEN.blob(v ? 450 : 420, Y, v ? 330 : 330, s.i % 2 ? pal.blob : pal.wash, s.i); if (has) { pic(s.s.photo, s.s.icon, X, Y, v ? 208 : 218, seg(u, .25, 1.15), (s.i % 2 ? 1 : -1) * .015); }
      if (v) { text(s.a, 200, 190 - s.a.h / 2, u - .45); text(s.t, 70, has ? 800 : 420, u - 1 - Math.min(1, len(s.s.title) * .04)); } else text(s.t, has ? 860 : 280, 310 - s.t.h / 2, u - .45);
      PEN.pop(nx, ny, seg(u, .35, .75), () => { PEN.ink(PEN.el(0, 0, 62), C.yel, { w: 8 }); PEN.word(String(s.i + 1), 0, 2, s.i > 8 ? 62 : 78, { halo: 0 }); }, 1, -.06);
    },
    end(s, u, v) { PEN.blob(V.W / 2, v ? 520 : 300, v ? 420 : 480, pal.blob, 6); if (u > .7) PEN.confetti(0, V.W, -40, V.H * .85, T, 46); text(s.t, V.W / 2, (v ? 520 : 290) - s.t.h / 2, u - .7, { mid: 1 }); if (G.doc.org) PEN.word(G.doc.org, V.W / 2, v ? 860 : 520, 36, { p: seg(u, 2.2, 2.8), c: C.ink, max: V.W - 120, halo: pal.paper }); },
  };

  function draw(ctx, w, h, t, o) {
    const v = h > w; G = o.guide; pal = PALS[o.pal] || PALS[0]; c = ctx; V = { W: v ? 900 : 1600, H: v ? 1600 : 900, v }; T = Math.floor(t * 12 + 1e-6) / 12; const Z = w / V.W, lang = langOf(G.doc); PEN.begin(c, T, { pal, lang }); L = plan(G, v);
    c.save(); c.setTransform(Z, 0, 0, Z, 0, 0); const S = L.S; let i = S.findIndex(s => t < s.at + s.sec); if (i < 0) i = S.length - 1; const s = S[i], u = t - s.at, gy = v ? 1440 : 800, ps = v ? .92 : .74, x0 = v ? 90 : 110, x1 = V.W - (v ? 90 : 110), dot = k => mix(x0, x1, (k + 1) / (L.n + 1));
    c.fillStyle = pal.paper; c.fillRect(0, 0, V.W, V.H); const pan = i ? io(seg(u, 0, TR)) : 1;
    const spot = k => { const q = S[k]; if (k < 0) return -160; if (q.k === 'step') return dot(q.i); if (q.k === 'end') return x1 - (v ? 60 : 90); const prev = S.slice(0, k).filter(a => a.k === 'step').length; return prev ? dot(L.n - 1) : x0 + 20; }, from = spot(i - 1), to = spot(i), wk = seg(u, i ? 0 : .2, i ? 1.1 : 1.5); L.px = mix(from, to, io(wk));
    if (pan < 1) { c.save(); c.translate(-pan * V.W, 0); draws[S[i - 1].k](S[i - 1], 99, v); c.restore(); } c.save(); c.translate((1 - pan) * V.W, 0); draws[s.k](s, Math.floor(u * 12 + 1e-6) / 12, v); c.restore();
    // 地面の線。通った手順には色がつく
    c.fillStyle = pal.wash; c.fillRect(0, gy, V.W, V.H - gy); PEN.ground(-40, V.W + 40, gy, 1, 3); c.save(); c.beginPath(); c.rect(0, gy - 40, s.k === 'end' && wk >= 1 ? x1 + 14 : L.px, 80); c.clip(); PEN.keyed(880, () => PEN.line(PEN.ln(-20, gy, V.W + 20, gy), 9, C.ink)); c.restore();
    PEN.keyed(900, () => { PEN.line(PEN.ln(x1 + 14, gy, x1 + 14, gy - 128), 8); const q = sin(T * 5) * 7; PEN.ink(PEN.P().M(x1 + 14, gy - 128).q(x1 - 20, gy - 122 + q, x1 - 56, gy - 102).q(x1 - 20, gy - 88 - q, x1 + 14, gy - 78).z(), C.red); });
    for (let k = 0; k < L.n; k++) { const on = L.px >= dot(k) - 4 || s.k === 'end' && wk > .8, r = Math.min(26, (x1 - x0) / (L.n + 1) * .4); PEN.keyed(910 + k, () => PEN.ink(PEN.el(dot(k), gy + 2, r), on ? C.yel : pal.paper, { w: 5 })); if (r > 18) PEN.word(String(k + 1), dot(k), gy + 4, r * 1.2, { halo: 0 }); }
    const end = s.k === 'end', joy = end && u > 1.1, talkT = Math.min(s.sec - .8, 1 + s.sec * .55), moving = wk > 0 && wk < 1 && abs(to - from) > 8, ok = s.k === 'step' && s.s.check, d = ok ? s.sec - 1.3 : 1e9, hop = joy ? abs(sin(T * 5)) * 60 : u > d && u < d + .63 ? sin((u - d) * 5) * (v ? 14 : 24) : 0, left = L.px > V.W * .6;
    if (end) ['nao', 'haru', 'rin', 'joe', 'gen', 'mio'].filter(w0 => w0 !== G.who).slice(0, v ? 3 : 5).forEach((w0, k) => { const a = back(seg(u, .9 + k * .12, 1.3 + k * .12)), x = v ? 130 + k * 205 : 200 + k * 215; if (a > 0) PEN.man(w0, x, gy + 8 + (1 - a) * 90, ps * Math.max(.01, a), { sit: w0 === 'gen', mood: 'joy', hop: w0 === 'gen' ? 0 : abs(sin(T * 5 + k)) * 46, hl: [-96, -158], hr: [96, -158] }); });
    PEN.man(WHO[G.who] ? G.who : 'sato', L.px, gy + 8, ps, { key: 700, walk: moving ? 3.4 : 0, dir: to < from ? -1 : 1, look: moving ? (to < from ? -1 : 1) : left ? -.7 : .7, hop, mood: joy || hop ? 'joy' : !moving && u < talkT ? 'open' : 'smile', ...(joy || hop ? { hl: [-96, -158], hr: [96, -158] } : moving ? {} : s.k === 'open' ? { hr: [92, -150 + sin(T * 9) * 16] } : left ? { hl: [-88, -140 + sin(T * 3) * 5] } : { hr: [88, -140 + sin(T * 3) * 5] }) });
    if (s === S[S.length - 1] && o.loop) { const a = seg(t, L.dur - .4, L.dur); if (a) { c.globalAlpha = a; c.fillStyle = pal.paper; c.fillRect(0, 0, V.W, V.H); } } c.restore();
  }
  const stamp = (t, o) => { const L = plan(o.guide, o.tall), s = L.S.find(q => t >= q.at && t < q.at + TR + .1); return s || o.loop && t > L.dur - .4 ? t : 'g' + Math.floor(t * 12 + 1e-6); };
  const ready = async o => { const d = o.guide.doc, l = langOf(d), a = ALT_CSS[l], t = docText(d) + Object.values(LABEL).join('') + 'できました！'; await Promise.all([PEN.ready(t), a && loadFonts('alt' + a[0], a[0], a[1], t)]); kept.delete(o.guide); };
  return { WHO, draw, stamp, ready, dur: o => plan(o.guide, o.tall).dur, /** 保存する画像や表紙に向く秒 */ poster: () => 2.6 };
})();
