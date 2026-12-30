// 見た目の6種類。色・書体・飾りはここだけで決める。
const F = {
  maru: '"Zen Maru Gothic","Hiragino Maru Gothic ProN",sans-serif', kaku: '"Zen Kaku Gothic New","Hiragino Sans",sans-serif',
  min: '"Shippori Mincho B1","Hiragino Mincho ProN",serif', klee: '"Klee One","Klee",cursive', dela: '"Dela Gothic One","Hiragino Sans",sans-serif',
  yusei: '"Yusei Magic","Klee One",cursive', play: '"Playfair Display",serif', arch: '"Archivo Black",sans-serif',
};
// 日本語の書体に字がない言葉では、似た雰囲気の書体に替える
const plus = (sans, serif, hand = sans) => Object.fromEntries(['maru', 'kaku', 'min', 'klee', 'dela', 'yusei'].map(k => [F[k], F[k].replace(/,[^,]*$/, m => `,${{ min: serif, klee: hand, yusei: hand }[k] || sans}${m}`)])); // 数字や英字は元の書体のまま、足りない字だけ補う
const SC = '"Noto Sans SC","PingFang SC",sans-serif', ALT = {
  vi: { [F.klee]: '"Patrick Hand",cursive', [F.yusei]: '"Patrick Hand",cursive' },
  zh: { [F.maru]: SC, [F.kaku]: SC, [F.klee]: SC, [F.min]: '"Noto Serif SC","Songti SC",serif', [F.dela]: '"ZCOOL QingKe HuangYou",' + SC, [F.yusei]: '"ZCOOL KuaiLe",' + SC },
  my: plus('"Noto Sans Myanmar","Myanmar Text"', '"Noto Serif Myanmar","Myanmar Text"'), ne: plus('"Noto Sans Devanagari"', '"Noto Serif Devanagari"', '"Kalam"'),
}, ALT_CSS = {
  vi: ['Patrick+Hand', ['400 20px "Patrick Hand"']],
  zh: ['Noto+Sans+SC:wght@400;500;700;900|Noto+Serif+SC:wght@500;800|ZCOOL+QingKe+HuangYou|ZCOOL+KuaiLe', ['400 20px "Noto Sans SC"', '500 20px "Noto Sans SC"', '700 20px "Noto Sans SC"', '900 20px "Noto Sans SC"', '500 20px "Noto Serif SC"', '800 20px "Noto Serif SC"', '400 20px "ZCOOL QingKe HuangYou"', '400 20px "ZCOOL KuaiLe"']],
  ...Object.fromEntries([['my', 'Myanmar', '', []], ['ne', 'Devanagari', '|Kalam:wght@400;700', ['400 20px "Kalam"', '700 20px "Kalam"']]].map(([k, n, css, more]) => [k, [`Noto+Sans+${n}:wght@400;500;700;800;900|Noto+Serif+${n}:wght@500;800${css}`, [...[400, 500, 700, 800, 900].map(w => `${w} 20px "Noto Sans ${n}"`), ...[500, 800].map(w => `${w} 20px "Noto Serif ${n}"`), ...more]]])),
};
const langOf = d => d.lang || (/[ăđơưẠ-ỹ]/i.test(docText(d)) ? 'vi' : '');
/** 「見る人・かかる時間・場所」の名前の列の幅。ふだんは base、ほかの言葉で長い名前になったときは、その長さに合わせる */
const nameW = (P, s, base, w) => Math.max(P.u(base), ...metaOf(P).map(([k]) => tw(P.L(k), P.font('b', P.u(s), w)) + P.u(16)));
const metaOf = P => [['who', P.doc.who], ['time', P.doc.time], ['place', P.doc.place]].filter(m => m[1]);
const coverIcon = d => d.icon || guessIcon(d.title || '', (d.steps.find(s => s.icon) || {}).icon || 'memo');
const footText = P => [P.doc.org, P.doc.date].filter(Boolean).join('　');

/** 印つきの囲み（これでOK・注意）をつくる共通部品 */
function note(P, text, w, o) {
  const px = P.u(o.px ?? 16), py = P.u(o.py ?? 12), iw = P.u(o.iw ?? 34), t = P.T(text, { s: o.s || 21, max: w - px * 2 - iw, lh: 1.5, c: o.c, w: o.w });
  return { h: t.h + py * 2, d: (x, y) => { const h = t.h + py * 2; o.bg(x, y, w, h); o.mark(x + px + iw * .4, y + py + t.lh / 2, P.u(26)); t.d(x + px + iw, y + py); } };
}

const THEMES = {
/* ===== ひだまり ===== */
yasa: {
  name: 'ひだまり', note: '丸くてやさしい。初めての人・お子さん・施設向け', art: 'solid', gx: 32, gy: 32,
  css: 'Zen+Maru+Gothic:wght@500;700;900', faces: ['900 20px "Zen Maru Gothic"', '700 20px "Zen Maru Gothic"', '500 20px "Zen Maru Gothic"'],
  fonts: { h: { f: F.maru, w: 900 }, b: { f: F.maru, w: 500, w2: 700 }, n: { f: F.maru, w: 900 } },
  pal: [
    { name: 'みかん', bg: '#fff5e8', main: '#ffb65e', main2: '#ffca86', ink: '#4a2a17', accent: '#d9481f', soft: '#ffe6c8', ok: '#e6f2d6', okm: '#4d8a35', wa: '#ffe58c' },
    { name: 'わかば', bg: '#f2f9ec', main: '#a3d389', main2: '#bfe3aa', ink: '#21402a', accent: '#24804d', soft: '#dcefd0', ok: '#fff1c9', okm: '#b06f00', wa: '#ffd9c7' },
    { name: 'そら', bg: '#edf7fd', main: '#8ccbf0', main2: '#aedcf7', ink: '#15344c', accent: '#1b6fab', soft: '#d3ebfa', ok: '#e2f3d9', okm: '#3f8547', wa: '#ffeaa0' },
    { name: 'もも', bg: '#fff2f4', main: '#ffa9b6', main2: '#ffc2cb', ink: '#54202d', accent: '#cf3a62', soft: '#ffdde3', ok: '#e4f3df', okm: '#3f8547', wa: '#ffeaa0' },
  ],
  page(P, i) {
    const c = P.c, p = P.p; c.fillStyle = p.bg; c.fillRect(0, 0, P.W, P.H);
    const r = seeded(i + 3); for (let k = 0; k < 7; k++) P.circ(r() * P.W, P.H * (.3 + r() * .7), P.u(40 + r() * 90), p.soft + '66');
  },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, R = ph ? 300 : 206, tx = P.M, tw0 = ph ? P.cw : P.cw - R * 2 + 10;
    const org = d.org ? P.T(d.org, { s: 21, w: 700, max: tw0 }) : null, L = (d.title || '').length;
    const ti = P.T(d.title || '手順書の名前', { f: 'h', s: ph ? (L > 14 ? 56 : 64) : L > 18 ? 60 : L > 11 ? 70 : 82, max: tw0, bal: true, lh: 1.28 });
    const le = d.lead ? P.T(d.lead, { s: 25, w: 500, max: tw0, lh: 1.6, mode: 'phrase' }) : null;
    const mt = metaOf(P).map(([k, v]) => [P.T(P.L(k), { s: 18, w: 700, c: p.accent }), P.T(v, { s: 21, w: 700, max: tw0 - P.u(60) })]);
    let mh = 0, rowsM = [], cx = 0; const gap = P.u(12), H1 = P.u(48);
    mt.forEach(([a, b]) => { const w = a.w + b.w + P.u(48); if (cx && cx + w > tw0) { cx = 0; mh += H1 + gap; } rowsM.push([cx, mh, w, a, b]); cx += w + gap; }); if (mt.length) mh += H1;
    const txt = (org ? org.h + P.u(8) : 0) + ti.h + (le ? le.h + P.u(18) : 0) + (mh ? mh + P.u(26) : 0);
    const ex = ph ? P.ex || 0 : 0, top = ph ? 90 + R * 2 + 50 + ex * .7 : 84, h = Math.max(top + txt + (ph ? 130 + ex * .3 : 110), ph ? 0 : R * 2 + 150);
    return { h: h - P.u(10), d: () => {
      const c = P.c; c.fillStyle = p.main; c.beginPath(); c.moveTo(0, 0); c.lineTo(P.W, 0); c.lineTo(P.W, h - 70);
      const n = ph ? 5 : 7, s = P.W / n; for (let i = n; i > 0; i--) c.quadraticCurveTo((i - .5) * s, h - (i % 2 ? 10 : 34) + (i % 2 ? 26 : 0), (i - 1) * s, h - 70);
      c.closePath(); c.save(); c.fill(); c.clip();
      P.circ(P.W * .06, h * .92, R * .8, p.main2); P.circ(P.W * .56, -20, R * .5, p.main2); P.circ(P.W * .97, h * .95, R * .6, p.main2);
      c.restore();
      const cx = ph ? P.W / 2 : P.W - P.M - R + 26, cy = ph ? 90 + R + ex * .35 : Math.max(R + 58, (h - 60) / 2);
      P.circ(cx, cy, R + P.u(12), '#fff'); P.circ(cx, cy, R, p.soft);
      if (P.img(d.cover)) P.clip(() => { c.beginPath(); c.arc(cx, cy, R, 0, 7); }, () => P.cover(d.cover, cx - R, cy - R, R * 2, R * 2));
      else { P.circ(cx, cy + R * .1, R * .74, p.bg); P.art(coverIcon(d), cx - R * .62, cy - R * .62, R * 1.24); }
      let y = ph ? top : Math.max(top, (h - 50 - txt) / 2);
      if (org) { org.d(tx, y); y += org.h + P.u(8); }
      ti.d(tx, y); y += ti.h + P.u(18); if (le) { le.d(tx, y); y += le.h; } else y -= P.u(18);
      y += P.u(26); rowsM.forEach(([mx, my, w, a, b]) => { P.box(tx + mx, y + my, w, H1, 99, '#fff'); a.d(tx + mx + P.u(18), y + my + (H1 - a.h) / 2); b.d(tx + mx + P.u(28) + a.w, y + my + (H1 - b.h) / 2); });
    } };
  },
  running(P) { const p = P.p, t = P.T(P.doc.title || '', { s: 22, w: 700, max: P.cw, cap: 1 }), h = P.u(76); return { h, d: () => { P.box(0, 0, P.W, h, 0, p.main); t.d(P.M, (h - t.h) / 2); } }; },
  footer(P, i, n) { const s = P.u(8), g = P.u(26), y = P.H - P.u(P.phone ? 26 : 40), t = footText(P); if (n > 1) for (let k = 0; k < n; k++) P.circ(P.W / 2 + (k - (n - 1) / 2) * g, y, s, k === i ? P.p.accent : P.p.main2); if (t && !P.phone) { const q = P.T(t, { s: 17 }); q.d(P.W - P.M - q.w, y - q.h / 2); } },
  step: {
    pad: 20, ts: 32, bs: 23, num: 'badge', nx: 12, ny: 12, pg: 20,
    card: (P, x, y, w, h) => { P.box(x, y + P.u(6), w, h, P.u(34), P.p.soft); P.box(x, y, w, h, P.u(34), '#fff'); },
    pic(P, x, y, w, h, s) { const c = P.c, r = P.u(22); P.clip(() => P.rr(x, y, w, h, r), () => { if (P.img(s.photo)) return P.cover(s.photo, x, y, w, h); c.fillStyle = P.p.soft; c.fillRect(x, y, w, h); P.circ(x + w / 2, y + h * .56, Math.min(w, h) * .43, P.p.bg); const z = Math.min(w, h) * .68; P.art(s.icon, x + (w - z) / 2, y + (h - z) / 2, z); }); },
    drawNum(P, x, y, i) { const r = P.u(32); P.circ(x + r * .55, y + r * .55, r + P.u(5), '#fff'); P.circ(x + r * .55, y + r * .55, r, P.p.accent); const t = P.T(String(i + 1), { f: 'n', s: 34, lh: 1, c: '#fff' }); t.d(x + r * .55 - t.w / 2, y + r * .55 - t.h / 2); },
    check: (P, t, w) => note(P, t, w, { w: 700, bg: (x, y, w, h) => P.box(x, y, w, h, P.u(18), P.p.ok), mark: (x, y, s) => { P.circ(x, y, s / 2, P.p.okm); P.tick(x, y, s * .72, '#fff'); } }),
    warn: (P, t, w) => note(P, t, w, { w: 700, bg: (x, y, w, h) => P.box(x, y, w, h, P.u(18), P.p.wa), mark: (x, y, s) => { P.circ(x, y, s / 2, P.p.ink); P.bang(x, y, s * .72, '#fff'); } }),
  },
  box(P, k, w, head, inner) { const p = P.p, a = P.u(24), hd = P.T(head, { f: 'h', s: 24, lh: 1.3, c: p.accent }), b = inner(w - a * 2); return { h: hd.h + b.h + a * 2 + P.u(10), d: (x, y, h) => { P.box(x, y, w, h, P.u(30), k === 'rule' ? p.wa : '#fff'); hd.d(x + a, y + a); b.d(x + a, y + a + hd.h + P.u(10)); } }; },
},

/* ===== 雑誌 ===== */
zasshi: {
  name: '雑誌', note: '縦書きの題と明朝。お客さまに見せる案内・レシピに', art: 'line', gx: 48, gy: 44, after: 40,
  css: 'Shippori+Mincho+B1:wght@500;700;800|Zen+Kaku+Gothic+New:wght@400;700|Playfair+Display:ital,wght@1,500', faces: ['800 20px "Shippori Mincho B1"', '500 20px "Shippori Mincho B1"', '400 20px "Zen Kaku Gothic New"', '700 20px "Zen Kaku Gothic New"', 'italic 500 20px "Playfair Display"'],
  fonts: { h: { f: F.min, w: 800 }, b: { f: F.kaku, w: 400, w2: 700 }, n: { f: F.play, w: 'italic 500' } },
  pal: [
    { name: '墨と朱', ink: '#17130f', body: '#3a342e', accent: '#c0341c', soft: '#ece6dc', field: '#d9cfc0' },
    { name: '藍', ink: '#0f1e38', body: '#2f3c54', accent: '#1f4e9c', soft: '#e3e9f2', field: '#b9c9e0' },
    { name: '深緑', ink: '#12241b', body: '#33443a', accent: '#1a6a48', soft: '#e2eae3', field: '#b5cbbb' },
    { name: 'ぶどう', ink: '#2a1220', body: '#4b3542', accent: '#8a2a5b', soft: '#f0e5ea', field: '#dcbccb' },
  ],
  page(P) { P.c.fillStyle = '#fff'; P.c.fillRect(0, 0, P.W, P.H); },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, L = (d.title || '').length, s = ph ? (L > 16 ? 86 : 104) : L > 20 ? 70 : L > 14 ? 82 : 96;
    const hh = ph ? 1010 + (P.ex || 0) * .85 : 640, v = P.tate(d.title || '手順書の名前', 0, 0, s, hh - P.M - (ph ? 90 : 70), p.ink), pw = P.W - P.M - v.w - (ph ? 50 : 64);
    const le = d.lead ? P.T(d.lead, { f: 'h', w: 500, s: ph ? 27 : 29, max: ph ? P.cw : P.cw * .56, lh: 1.7, mode: 'phrase' }) : null;
    const mw = ph ? P.cw : P.cw * .36, nw = nameW(P, 18, 130, 700), mt = metaOf(P).map(([k, x]) => [P.T(P.L(k), { s: 18, c: p.accent, w: 700 }), P.T(x, { s: 21, max: mw - nw })]), rh = m => Math.max(m[1].h, m[0].h) + P.u(16);
    const mh = mt.reduce((a, m) => a + rh(m), 0), low = ph ? (le ? le.h + 30 : 0) + mh : Math.max(le ? le.h : 0, mh);
    return { h: hh + (low ? P.u(36) + low : 0), d: () => {
      const c = P.c; P.clip(() => { c.beginPath(); c.rect(0, 0, pw, hh); }, () => {
        if (P.img(d.cover)) P.cover(d.cover, 0, 0, pw, hh);
        else { c.fillStyle = p.field; c.fillRect(0, 0, pw, hh); const R = Math.min(pw, hh) * .4; P.circ(pw * .5, hh * .52, R, '#ffffff'); P.circ(pw * .5 + R * .86, hh * .52 - R * .8, R * .24, p.accent); const z = R * 1.16; P.art(coverIcon(d), pw * .5 - z / 2, hh * .52 - z / 2, z, p.ink, .8); }
      });
      const rx = P.W - P.M; v.d(rx, P.M);
      if (d.org) { const o = P.T(d.org, { s: 18, w: 700, max: v.w + 40, cap: 2, c: p.accent, lh: 1.4 }); o.d(pw + (ph ? 26 : 32), hh - o.h); }
      let y = hh + P.u(36); if (le) le.d(P.M, y); if (ph && le) y += le.h + 30;
      const mx = ph ? P.M : P.W - P.M - mw; mt.forEach(m => { P.line(mx, y, mx + mw, y, p.ink, P.u(1)); m[0].d(mx, y + P.u(8)); m[1].d(mx + nw, y + P.u(8)); y += rh(m); });
    } };
  },
  running(P) { const t = P.T(P.doc.title || '', { f: 'h', s: 22, max: P.cw, cap: 1 }), h = P.u(P.phone ? 74 : 92); return { h, d: () => { t.d(P.M, h - t.h - P.u(16)); P.line(P.M, h, P.W - P.M, h, P.p.ink, P.u(1)); } }; },
  footer(P, i, n) { const y = P.H - P.u(P.phone ? 34 : 50), a = P.T(String(i + 1), { f: 'n', s: 24, lh: 1.2, c: P.p.accent }); if (n > 1) a.d(P.W - P.M - a.w, y - a.h / 2); const t = footText(P); if (t) { const q = P.T(t, { s: 17, c: P.p.body }); q.d(P.M, y - q.h / 2); } },
  step: {
    pad: 0, ts: 32, bs: 22.5, num: 'head', numW: 74, numH: 66, gap: 12, pg: 18, card() {},
    pic(P, x, y, w, h, s, i) { const c = P.c; if (P.img(s.photo)) return P.cover(s.photo, x, y, w, h); c.fillStyle = i % 3 === 1 ? P.p.field : P.p.soft; c.fillRect(x, y, w, h); const z = Math.min(w, h) * .56; P.art(s.icon, x + (w - z) / 2, y + (h - z) / 2, z, P.p.ink, .9); },
    drawNum(P, x, y, i, h) { const t = P.T(String(i + 1), { f: 'n', s: i > 8 ? 52 : 70, lh: .9, c: P.p.accent }); t.d(x, y + (h - t.h) / 2 - P.u(4)); },
    check(P, t, w) { const a = P.T(P.L('ok'), { s: 18, w: 700, c: P.p.accent }), b = P.T(t, { s: 21, w: 700, max: w - a.w - P.u(18), lh: 1.5 }), h = b.h + P.u(20); return { h, d: (x, y) => { P.line(x, y, x + w, y, P.p.ink, P.u(1)); a.d(x, y + P.u(12)); b.d(x + a.w + P.u(18), y + P.u(11)); } }; },
    warn: (P, t, w) => note(P, t, w, { bg: (x, y, w, h) => P.box(x, y, w, h, 0, P.p.soft), mark: (x, y, s) => P.bang(x, y, s * 1.1, P.p.accent) }),
  },
  box(P, k, w, head, inner) { const a = P.u(28), nar = w < P.cw * .7 || P.phone, hd = P.T(head, { f: 'h', s: 26, lh: 1.4, max: nar ? w : P.cw * .22, mode: 'phrase' }), lw = nar ? 0 : P.cw * .22 + P.u(24), b = inner(w - lw), h = nar ? hd.h + b.h + P.u(10) : Math.max(hd.h, b.h); return { h: h + a, d: (x, y) => { P.line(x, y, x + w, y, P.p.ink, P.u(3)); hd.d(x, y + a * .7); b.d(x + lw, y + a * .7 + (nar ? hd.h + P.u(10) : 0)); } }; },
},

/* ===== くっきり ===== */
kukkiri: {
  name: 'くっきり', note: '太い文字と強い色。厨房・倉庫・安全の掲示に', art: 'line', gx: 40, gy: 40,
  css: 'Zen+Kaku+Gothic+New:wght@500;700;900|Archivo+Black', faces: ['900 20px "Zen Kaku Gothic New"', '700 20px "Zen Kaku Gothic New"', '500 20px "Zen Kaku Gothic New"', '400 20px "Archivo Black"'],
  fonts: { h: { f: F.kaku, w: 900 }, b: { f: F.kaku, w: 500, w2: 700 }, n: { f: F.arch, w: 400 } },
  pal: [
    { name: '黄と黒', ink: '#111111', main: '#ffd200', on: '#111111', dark: '#111111', accent: '#111111', soft: '#fff3b0' },
    { name: '赤と白', ink: '#141010', main: '#e02b20', on: '#ffffff', dark: '#141010', accent: '#c8210f', soft: '#fde3e0' },
    { name: '青と白', ink: '#0b1230', main: '#1546d6', on: '#ffffff', dark: '#0b1230', accent: '#1546d6', soft: '#dfe7ff' },
    { name: '緑と白', ink: '#0a1f16', main: '#00814f', on: '#ffffff', dark: '#0a1f16', accent: '#00814f', soft: '#d6f0e3' },
  ],
  page(P) { P.c.fillStyle = '#fff'; P.c.fillRect(0, 0, P.W, P.H); },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, L = (d.title || '').length, ex = ph ? P.ex || 0 : 0, z = ph ? 470 + ex : 400, tw0 = ph ? P.cw : P.cw - z + 10;
    const ti = P.T(d.title || '手順書の名前', { f: 'h', s: ph ? (L > 12 ? 70 : 82) : L > 18 ? 74 : L > 10 ? 92 : 112, max: tw0, bal: true, lh: 1.16, c: p.on });
    const le = d.lead ? P.T(d.lead, { s: 26, w: 700, max: tw0, lh: 1.55, c: p.on, mode: 'phrase' }) : null, org = d.org ? P.T(d.org, { s: 21, w: 700, c: p.on, max: tw0 }) : null;
    const m = metaOf(P).map(([k, v]) => [P.T(P.L(k), { s: 18, w: 700, c: p.main === '#ffd200' ? p.main : '#fff' }), P.T(v, { f: 'h', s: 24, c: '#fff', max: P.cw - P.u(10) - nameW(P, 18, 110, 700), lh: 1.4 })]), nw = nameW(P, 18, 110, 700);
    const sw = m.reduce((a, q) => a + q[0].w + q[1].w + P.u(48), 0), stack = sw > P.cw, bar = !m.length ? P.u(18) : stack ? m.reduce((a, q) => a + q[1].h, 0) + P.u(30) : P.u(76);
    const txt = (org ? org.h + P.u(10) : 0) + ti.h + (le ? le.h + P.u(20) : 0), top = ph ? z + 40 : P.u(72), bh = Math.max(top + txt + P.u(52), ph ? 0 : 440);
    return { h: bh + bar, d: () => {
      const c = P.c; c.fillStyle = p.main; c.fillRect(0, 0, P.W, bh);
      if (P.img(d.cover)) { const x = ph ? 0 : P.W - z - 20, w = ph ? P.W : z + 20, h = ph ? z : bh; P.cover(d.cover, x, 0, w, h); }
      else { const R = ph ? 330 + ex * .35 : 270; P.clip(() => { c.beginPath(); c.rect(0, 0, P.W, ph ? z + 30 : bh); }, () => { const cx = ph ? P.W - 330 : P.W - 210, cy = ph ? 190 + ex * .5 : bh * .52; P.circ(cx, cy, R, p.dark); const a = R * 1.08; P.art(coverIcon(d), cx - a / 2, cy - a / 2, a, p.main === '#ffd200' ? p.main : '#fff', 1.5); }); }
      let y = ph ? top : Math.max(top, (bh - txt) / 2); if (org) { org.d(P.M, y); y += org.h + P.u(10); } ti.d(P.M, y); y += ti.h + P.u(20); if (le) le.d(P.M, y);
      c.fillStyle = p.dark; c.fillRect(0, bh, P.W, bar);
      let mx = P.M, my = bh + (stack ? P.u(15) : 0); m.forEach(q => { if (stack) { q[0].d(P.M, my + (q[1].lh - q[0].h) / 2); q[1].d(P.M + nw, my); my += q[1].h; } else { q[0].d(mx, bh + (bar - q[0].h) / 2); q[1].d(mx + q[0].w + P.u(12), bh + (bar - q[1].h) / 2); mx += q[0].w + q[1].w + P.u(48); } });
    } };
  },
  running(P) { const h = P.u(70), t = P.T(P.doc.title || '', { f: 'h', s: 24, max: P.cw, cap: 1, c: '#fff' }); return { h, d: () => { P.box(0, 0, P.W, h, 0, P.p.dark); t.d(P.M, (h - t.h) / 2); } }; },
  footer(P, i, n) { const y = P.H - P.u(P.phone ? 32 : 48); if (n > 1) { const a = P.T(`${i + 1} / ${n}`, { f: 'n', s: 20, lh: 1.2 }); a.d(P.W - P.M - a.w, y - a.h / 2); } const t = footText(P); if (t) { const q = P.T(t, { s: 17, w: 700 }); q.d(P.M, y - q.h / 2); } },
  step: {
    pad: 0, top: 6, tt: 16, nc: 12, ts: 36, bs: 23.5, num: 'badge', nx: 0, ny: 0, pg: 20,
    card: (P, x, y, w) => P.box(x, y, w, P.u(6), 0, P.p.dark),
    pic(P, x, y, w, h, s) { const c = P.c; if (P.img(s.photo)) return P.cover(s.photo, x, y, w, h); c.fillStyle = P.p.soft; c.fillRect(x, y, w, h); const z = Math.min(w, h) * .64; P.art(s.icon, x + (w - z) / 2 + P.u(20), y + (h - z) / 2, z, P.p.ink, 1.7); },
    drawNum(P, x, y, i, h, plain) { const a = P.u(84), q = plain ? P.u(30) : 0; P.box(x - q, y - q, a, a, 0, P.p.main); const t = P.T(String(i + 1), { f: 'n', s: i > 8 ? 44 : 56, lh: 1, c: P.p.on }); t.d(x - q + (a - t.w) / 2, y - q + (a - t.h) / 2); },
    check: (P, t, w) => note(P, t, w, { s: 22, w: 700, iw: 40, bg: (x, y, w, h) => P.box(x + P.u(1.5), y + P.u(1.5), w - P.u(3), h - P.u(3), 0, '#fff', P.p.ink, P.u(3)), mark: (x, y, s) => { P.box(x - s * .6, y - s * .6, s * 1.2, s * 1.2, 0, P.p.main); P.tick(x, y, s * .9, P.p.on, s * .18); } }),
    warn(P, t, w) { const b = P.T(t, { s: 22, w: 700, max: w - P.u(64), lh: 1.5 }), h = b.h + P.u(28); return { h, d: (x, y) => { const c = P.c, sw = P.u(28); P.box(x, y, w, h, 0, '#fff3b0'); P.clip(() => { c.beginPath(); c.rect(x, y, sw, h); }, () => { c.fillStyle = '#ffd200'; c.fillRect(x, y, sw, h); c.fillStyle = '#111'; for (let q = -sw; q < h + sw; q += sw * .9) { c.beginPath(); c.moveTo(x, y + q + sw); c.lineTo(x + sw, y + q); c.lineTo(x + sw, y + q + sw * .45); c.lineTo(x, y + q + sw * 1.45); c.fill(); } }); b.d(x + P.u(46), y + P.u(14), '#111'); } }; },
  },
  box(P, k, w, head, inner) { const p = P.p, a = P.u(24), hd = P.T(head, { f: 'h', s: 26, lh: 1.3, c: '#fff' }), hh = hd.h + P.u(18), b = inner(w - a * 2); return { h: hh + b.h + a * 1.8, d: (x, y, h) => { P.box(x, y, w, h, 0, p.soft); P.box(x, y, hd.w + a * 2, hh, 0, p.dark); hd.d(x + a, y + P.u(9)); b.d(x + a, y + hh + a * .8); } }; },
},

/* ===== ノート ===== */
note: {
  name: 'ノート', note: '方眼紙に手書き風。引き継ぎ・自分用のまとめに', art: 'solid', gx: 40, gy: 40,
  css: 'Klee+One:wght@400;600', faces: ['600 20px "Klee One"', '400 20px "Klee One"'],
  fonts: { h: { f: F.klee, w: 600 }, b: { f: F.klee, w: 600, w2: 600 }, n: { f: F.klee, w: 600 } },
  pal: [
    { name: 'きいろ', ink: '#2b2f3a', mk: '#ffe45c', tape: '#f4b8ae', accent: '#cf4632', grid: '#d7e3ea', soft: '#fff6cf', sticky: '#ffe98a' },
    { name: 'みずいろ', ink: '#23303f', mk: '#a9e6f0', tape: '#ffd49a', accent: '#17759a', grid: '#dbe4e8', soft: '#e4f6f9', sticky: '#c4eef5' },
    { name: 'はっか', ink: '#24352c', mk: '#bdeeb9', tape: '#c3d0f5', accent: '#23764f', grid: '#dce7dc', soft: '#e7f7e4', sticky: '#d3f2bf' },
    { name: 'さくら', ink: '#3a2831', mk: '#ffc9d8', tape: '#d4ecbc', accent: '#b8325f', grid: '#efe0e4', soft: '#ffecf1', sticky: '#ffd9e3' },
  ],
  page(P) { const c = P.c, g = P.u(P.phone ? 32 : 40); c.fillStyle = '#fefdf9'; c.fillRect(0, 0, P.W, P.H); c.strokeStyle = P.p.grid; c.lineWidth = 1.4; c.beginPath(); for (let x = g / 2; x < P.W; x += g) { c.moveTo(x, 0); c.lineTo(x, P.H); } for (let y = g / 2; y < P.H; y += g) { c.moveTo(0, y); c.lineTo(P.W, y); } c.stroke(); },
  tape(P, x, y, w, a, col) { const h = P.u(34); P.spin(x, y, a, () => { const c = P.c; c.save(); c.globalAlpha = .82; c.fillStyle = col || P.p.tape; c.beginPath(); c.moveTo(x - w / 2, y - h / 2); c.lineTo(x + w / 2, y - h / 2); for (let i = 0; i <= 6; i++) c.lineTo(x + w / 2 - (i % 2 ? P.u(5) : 0), y - h / 2 + h * i / 6); c.lineTo(x - w / 2, y + h / 2); for (let i = 0; i <= 6; i++) c.lineTo(x - w / 2 + (i % 2 ? P.u(5) : 0), y + h / 2 - h * i / 6); c.fill(); c.globalAlpha = .25; c.fillStyle = '#fff'; for (let i = 0; i < 4; i++) c.fillRect(x - w / 2 + w * (i + .3) / 4, y - h / 2, P.u(6), h); c.restore(); }); },
  mark: P => (x, y, w, lh, s) => { const c = P.c; c.save(); c.globalAlpha = .8; c.fillStyle = P.p.mk; c.beginPath(); c.moveTo(x - s * .1, y + lh * .6); c.lineTo(x + w + s * .12, y + lh * .56); c.lineTo(x + w + s * .06, y + lh * .9); c.lineTo(x - s * .06, y + lh * .93); c.fill(); c.restore(); },
  polaroid(P, x, y, w, h, a, draw) { const b = P.u(12), c = P.c; P.spin(x + w / 2, y + h / 2, a, () => { c.save(); c.shadowColor = '#00000038'; c.shadowBlur = P.u(16); c.shadowOffsetY = P.u(5); P.box(x, y, w, h, 2, '#fff'); c.restore(); P.clip(() => { c.beginPath(); c.rect(x + b, y + b, w - b * 2, h - b * 2); }, () => draw(x + b, y + b, w - b * 2, h - b * 2)); }); },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, L = (d.title || '').length, ex = ph ? P.ex || 0 : 0, z = ph ? 520 + ex * .5 : 380, tw0 = ph ? P.cw : P.cw - z - 50;
    const ti = P.T(d.title || '手順書の名前', { f: 'h', s: ph ? 60 : L > 16 ? 62 : 74, max: tw0, bal: true, lh: 1.42, under: this.mark(P) }), le = d.lead ? P.T(d.lead, { s: 26, max: tw0, lh: 1.6, mode: 'phrase' }) : null, org = d.org ? P.T(d.org, { s: 21, max: tw0, c: p.accent }) : null;
    const nw = nameW(P, 20, 126), mt = metaOf(P).map(([k, v]) => [P.T(P.L(k), { s: 20, c: p.accent }), P.T(v, { s: 23, max: tw0 - nw, lh: 1.4 })]), mh = mt.reduce((a, m) => a + m[1].h + P.u(12), 0);
    const txt = (org ? org.h + P.u(6) : 0) + ti.h + (le ? le.h + P.u(20) : 0) + (mh ? mh + P.u(22) : 0), top = ph ? z + 150 + ex * .2 : P.u(90), h = Math.max(top + txt, ph ? 0 : z + 110) + P.u(12);
    return { h, d: () => {
      const w = ph ? Math.min(P.cw, z * 1.2) : z, x = ph ? (P.W - w) / 2 : P.W - P.M - z, y0 = ph ? 90 + ex * .06 : 76;
      this.polaroid(P, x, y0, w, z, .035, (X, Y, W, H) => { if (P.img(d.cover)) return P.cover(d.cover, X, Y, W, H); P.box(X, Y, W, H, 0, p.soft); const a = Math.min(W, H) * .74; P.art(coverIcon(d), X + (W - a) / 2, Y + (H - a) / 2, a); });
      this.tape(P, x + w * .5, y0 + 4, P.u(150), -.05);
      let y = ph ? top : Math.max(P.u(72), (h - txt) / 2); if (org) { org.d(P.M, y); y += org.h + P.u(6); } ti.d(P.M, y); y += ti.h + P.u(20); if (le) { le.d(P.M, y); y += le.h; } else y -= P.u(20);
      y += P.u(22); mt.forEach((m, i) => { m[0].d(P.M, y + (m[1].lh - m[0].h) / 2); m[1].d(P.M + nw, y); P.rough([[P.M, y + m[1].h + P.u(3)], [P.M + tw0 * .5, y + m[1].h + P.u(4)], [P.M + tw0 * .96, y + m[1].h + P.u(3)]], p.ink, P.u(1.6), i + 4, 1, .5); y += m[1].h + P.u(12); });
    } };
  },
  running(P) { const t = P.T(P.doc.title || '', { f: 'h', s: 24, max: P.cw * .8, cap: 1, under: this.mark(P) }), h = P.u(P.phone ? 78 : 96); return { h, d: () => t.d(P.M, h - t.h - P.u(4)) }; },
  footer(P, i, n) { const y = P.H - P.u(P.phone ? 30 : 46); if (n > 1) { const a = P.T(`${i + 1}/${n}`, { s: 21, lh: 1.2 }); a.d(P.W - P.M - a.w, y - a.h / 2); } const t = footText(P); if (t) { const q = P.T(t, { s: 18 }); q.d(P.M, y - q.h / 2); } },
  step: {
    pad: 6, top: 12, ts: 33, bs: 23.5, num: 'head', numW: 70, numH: 60, pg: 24, card() {}, mark: (P) => THEMES.note.mark(P),
    pic(P, x, y, w, h, s, i) { const a = [-.014, .012, .009, -.011][i % 4]; THEMES.note.polaroid(P, x, y, w, h, a, (X, Y, W, H) => { if (P.img(s.photo)) return P.cover(s.photo, X, Y, W, H); P.box(X, Y, W, H, 0, i % 2 ? '#f3f5f7' : P.p.soft); const z = Math.min(W, H) * .76; P.art(s.icon, X + (W - z) / 2, Y + (H - z) / 2, z); }); THEMES.note.tape(P, x + w * (i % 2 ? .82 : .18), y + P.u(4), P.u(104), i % 2 ? .3 : -.28); },
    drawNum(P, x, y, i, h) { const r = P.u(26), cy = y + h / 2; P.ring(x + r + P.u(2), cy, r, P.p.accent, P.u(3.4), i + 2); const t = P.T(String(i + 1), { f: 'n', s: 31, lh: 1, c: P.p.accent }); t.d(x + r + P.u(2) - t.w / 2, cy - t.h / 2); },
    check: (P, t, w, i) => note(P, t, w, { s: 22, py: 8, px: 4, iw: 44, bg: () => {}, mark: (x, y, s) => { const q = s * .52; P.rough([[x - q, y - q], [x + q, y - q], [x + q, y + q], [x - q, y + q], [x - q, y - q]], P.p.ink, P.u(2), i + 9, 1); P.rough([[x - q * .7, y - q * .1], [x - q * .1, y + q * .6], [x + q * 1.3, y - q * 1.2]], P.p.accent, P.u(4.4), i + 3, 1); } }),
    warn: (P, t, w, i) => note(P, t, w, { s: 22, px: 18, py: 16, iw: 34, bg: (x, y, w, h) => { const c = P.c; c.save(); c.shadowColor = '#0000002a'; c.shadowBlur = P.u(9); c.shadowOffsetY = P.u(4); P.box(x, y, w, h, 2, P.p.sticky); c.restore(); }, mark: (x, y, s) => P.bang(x, y, s * 1.2, P.p.accent) }),
  },
  box(P, k, w, head, inner) { const p = P.p, a = P.u(26), hd = P.T(head, { f: 'h', s: 27, lh: 1.4, under: this.mark(P) }), b = inner(w - a * 2); return { h: hd.h + b.h + a * 1.9 + P.u(12), d: (x, y, h) => { const pts = [[x, y], [x + w * .5, y + 2], [x + w, y], [x + w - 2, y + h * .5], [x + w, y + h], [x + w * .5, y + h - 2], [x, y + h], [x + 2, y + h * .5], [x, y]]; P.box(x, y, w, h, 0, '#fffefb'); P.rough(pts, p.ink, P.u(2.2), k.length, 2, .85); hd.d(x + a, y + a * .8); b.d(x + a, y + a * .8 + hd.h + P.u(12)); } }; },
},

/* ===== レトロ喫茶 ===== */
retro: {
  name: 'レトロ喫茶', note: '昭和の看板風。お店・イベント・楽しい作業に', art: 'solid', gx: 40, gy: 42, foot: 12,
  css: 'Dela+Gothic+One|Zen+Maru+Gothic:wght@500;700;900', faces: ['400 20px "Dela Gothic One"', '700 20px "Zen Maru Gothic"', '900 20px "Zen Maru Gothic"', '500 20px "Zen Maru Gothic"'],
  fonts: { h: { f: F.dela, w: 400 }, b: { f: F.maru, w: 700, w2: 700 }, n: { f: F.dela, w: 400 } },
  pal: [
    { name: '純喫茶', bg: '#f7e8c9', ink: '#3a2114', main: '#bf3f26', ray: '#cb5035', a: '#e6a42c', b: '#1f6f68', accent: '#bf3f26', soft: '#f6d38b', card: '#fffaf0' },
    { name: 'メロン', bg: '#f0f3d6', ink: '#1d3323', main: '#1f7f56', ray: '#2b8f64', a: '#f3c13a', b: '#d23b3b', accent: '#1f7f56', soft: '#cfe7a8', card: '#fffef4' },
    { name: '夕やけ', bg: '#fbe6cf', ink: '#40203b', main: '#d2541f', ray: '#de6731', a: '#f5b52e', b: '#6d2d63', accent: '#a83c10', soft: '#fbcf9a', card: '#fffaf2' },
    { name: '夜汽車', bg: '#f0e6cf', ink: '#16263f', main: '#1c3a63', ray: '#274a78', a: '#e6a42c', b: '#bf3f26', accent: '#1c3a63', soft: '#cdd9e6', card: '#fffbf1' },
  ],
  page(P) { const c = P.c, p = P.p; c.fillStyle = p.bg; c.fillRect(0, 0, P.W, P.H); const s = P.u(7), y = P.H - s * 3; [p.b, p.a, p.main].forEach((q, i) => { c.fillStyle = q; c.fillRect(0, y + i * s, P.W, s); }); },
  star(P, x, y, r, n, col, q = .84) { const c = P.c; c.fillStyle = col; c.beginPath(); for (let i = 0; i < n * 2; i++) { const a = i * Math.PI / n, R = i % 2 ? r * q : r; c.lineTo(x + Math.cos(a) * R, y + Math.sin(a) * R); } c.fill(); },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, L = (d.title || '').length, ex = ph ? P.ex || 0 : 0, R = ph ? Math.min(360, 270 + ex * .15) : 188, tw0 = ph ? P.cw : P.cw - R * 2 - 46, ss = P.u(12);
    const ti = P.T(d.title || '手順書の名前', { f: 'h', s: ph ? (L > 12 ? 58 : 68) : L > 16 ? 62 : L > 9 ? 78 : 96, max: tw0, bal: true, lh: 1.3, c: '#fff6e0' }), le = d.lead ? P.T(d.lead, { s: 25, max: tw0, lh: 1.6, c: '#fff6e0', mode: 'phrase' }) : null, org = d.org ? P.T(d.org, { s: 21, w: 900, c: p.ink }) : null;
    const m = metaOf(P).map(([k, v]) => [P.T(P.L(k), { s: 19, w: 900, c: p.accent }), P.T(v, { s: 23, w: 900, max: P.cw - P.u(14) - nameW(P, 19, 126, 900), lh: 1.4 })]), nw = nameW(P, 19, 126, 900), sw = m.reduce((a, q) => a + q[0].w + q[1].w + P.u(50), 0), st = sw > P.cw, mh = !m.length ? 0 : (st ? m.reduce((a, q) => a + q[1].h + P.u(6), 0) : P.u(40)) + P.u(20);
    const txt = (org ? P.u(60) : 0) + ti.h + (le ? le.h + P.u(18) : 0), top = ph ? R * 2 + 130 + ex * .4 : P.u(74), bh = Math.max(top + txt + P.u(56) + ex * .2, ph ? 0 : R * 2 + 100);
    return { h: bh + ss * 3 + mh, d: () => {
      const c = P.c, cx = ph ? P.W / 2 : P.W - P.M - R + 6, cy = ph ? R + 76 + ex * .2 : bh / 2;
      P.clip(() => { c.beginPath(); c.rect(0, 0, P.W, bh); }, () => { c.fillStyle = p.main; c.fillRect(0, 0, P.W, bh); c.fillStyle = p.ray; const far = P.W + P.H; for (let i = 0; i < 18; i++) { const a = i * Math.PI / 9; c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.cos(a) * far, cy + Math.sin(a) * far); c.lineTo(cx + Math.cos(a + Math.PI / 18) * far, cy + Math.sin(a + Math.PI / 18) * far); c.fill(); } });
      [p.a, p.bg, p.b].forEach((q, i) => { c.fillStyle = q; c.fillRect(0, bh + i * ss, P.W, ss); });
      this.star(P, cx, cy, R + P.u(20), 28, p.a, .92); P.circ(cx, cy, R, p.card, p.ink, P.u(4));
      if (P.img(d.cover)) { P.clip(() => { c.beginPath(); c.arc(cx, cy, R - P.u(10), 0, 7); }, () => P.cover(d.cover, cx - R, cy - R, R * 2, R * 2)); } else { P.circ(cx, cy, R - P.u(14), p.soft); const a = R * 1.22; P.art(coverIcon(d), cx - a / 2, cy - a / 2, a); }
      let y = ph ? top : Math.max(P.u(60), (bh - txt) / 2);
      if (org) { const w = org.w + P.u(40), h = P.u(42); P.box(P.M, y, w, h, 99, p.a, p.ink, P.u(3)); org.d(P.M + P.u(20), y + (h - org.h) / 2); y += P.u(60); }
      const runs = P.runs; P.runs = null; ti.d(P.M + P.u(4), y + P.u(5), p.ink); P.runs = runs; ti.d(P.M, y); y += ti.h + P.u(18); if (le) le.d(P.M, y);
      let mx = P.M, my = bh + ss * 3 + P.u(20); m.forEach(q => { q[0].d(mx, my + (q[1].lh - q[0].h) / 2); q[1].d(st ? mx + nw : mx + q[0].w + P.u(12), my); if (st) my += q[1].h + P.u(6); else mx += q[0].w + q[1].w + P.u(50); });
    } };
  },
  running(P) { const h = P.u(70), t = P.T(P.doc.title || '', { f: 'h', s: 23, max: P.cw, cap: 1, c: '#fff6e0' }), s = P.u(6); return { h: h + s * 2, d: () => { P.box(0, 0, P.W, h, 0, P.p.main); P.box(0, h, P.W, s, 0, P.p.a); P.box(0, h + s, P.W, s, 0, P.p.b); t.d(P.M, (h - t.h) / 2); } }; },
  footer(P, i, n) { const y = P.H - P.u(P.phone ? 42 : 54); if (n > 1) { const a = P.T(`${i + 1} / ${n}`, { f: 'n', s: 19, lh: 1.2, c: P.p.accent }); a.d(P.W - P.M - a.w, y - a.h / 2); } const t = footText(P); if (t) { const q = P.T(t, { s: 17 }); q.d(P.M, y - q.h / 2); } },
  step: {
    pad: 20, ts: 30, bs: 22.5, num: 'badge', nx: 6, ny: 6, pg: 20,
    card(P, x, y, w, h, i) { const r = P.u(26), o = P.u(8), p = P.p; P.box(x + o, y + o, w - o, h - o, r, [p.a, p.b, p.main][i % 3]); P.box(x + P.u(2), y + P.u(2), w - o, h - o, r, p.card, p.ink, P.u(3.4)); },
    pic(P, x, y, w, h, s, i) { const c = P.c, p = P.p, r = P.u(14); w -= P.u(6); P.clip(() => P.rr(x, y, w, h, r), () => { if (P.img(s.photo)) return P.cover(s.photo, x, y, w, h); c.fillStyle = p.soft; c.fillRect(x, y, w, h); c.globalAlpha = .55; c.fillStyle = p.card; const n = 9; for (let k = 0; k < n; k++) { const a = k * 2 * Math.PI / n; c.beginPath(); c.moveTo(x + w / 2, y + h / 2); c.lineTo(x + w / 2 + Math.cos(a) * w, y + h / 2 + Math.sin(a) * w); c.lineTo(x + w / 2 + Math.cos(a + Math.PI / n) * w, y + h / 2 + Math.sin(a + Math.PI / n) * w); c.fill(); } c.globalAlpha = 1; const z = Math.min(w, h) * .74; P.art(s.icon, x + (w - z) / 2, y + (h - z) / 2, z); }); P.rr(x, y, w, h, r); c.strokeStyle = p.ink; c.lineWidth = P.u(3); c.stroke(); },
    drawNum(P, x, y, i) { const r = P.u(40), X = x + r * .4, Y = y + r * .4; THEMES.retro.star(P, X, Y, r + P.u(4), 14, P.p.ink, .87); THEMES.retro.star(P, X, Y, r, 14, P.p.main, .87); const t = P.T(String(i + 1), { f: 'n', s: 33, lh: 1, c: '#fff6e0' }); t.d(X - t.w / 2, Y - t.h / 2); },
    check: (P, t, w) => note(P, t, w - P.u(6), { w: 900, bg: (x, y, w, h) => P.box(x, y, w, h, P.u(14), P.p.soft), mark: (x, y, s) => { P.circ(x, y, s * .56, P.p.b); P.tick(x, y, s * .76, '#fff'); } }),
    warn: (P, t, w) => note(P, t, w - P.u(6), { w: 900, bg: (x, y, w, h) => { P.box(x, y, w, h, P.u(14), '#fff'); P.c.save(); P.c.setLineDash([P.u(8), P.u(6)]); P.rr(x + 1, y + 1, w - 2, h - 2, P.u(14)); P.c.strokeStyle = P.p.ink; P.c.lineWidth = P.u(2.4); P.c.stroke(); P.c.restore(); }, mark: (x, y, s) => P.bang(x, y, s * 1.15, P.p.accent) }),
  },
  box(P, k, w, head, inner) { const p = P.p, a = P.u(24), hd = P.T(head, { f: 'h', s: 23, lh: 1.3, c: '#fff6e0' }), hh = hd.h + P.u(16), b = inner(w - a * 2); return { h: hh + b.h + a * 1.7, d: (x, y, h) => { P.box(x, y + hh / 2, w, h - hh / 2, P.u(22), p.card, p.ink, P.u(3.4)); P.box(x + a, y, hd.w + P.u(40), hh, 99, p.b, p.ink, P.u(3)); hd.d(x + a + P.u(20), y + P.u(8)); b.d(x + a, y + hh + a * .7); } }; },
},

/* ===== 黒板 ===== */
kokuban: {
  name: '黒板', note: 'チョーク風。画面・スマホで見せる用（印刷はインクを多く使います）', art: 'line', chalk: true, gx: 44, gy: 42, foot: 12,
  css: 'Yusei+Magic|Klee+One:wght@600', faces: ['400 20px "Yusei Magic"', '600 20px "Klee One"'],
  fonts: { h: { f: F.yusei, w: 400 }, b: { f: F.klee, w: 600, w2: 600 }, n: { f: F.yusei, w: 400 } },
  pal: [
    { name: 'みどり', bg: '#24493d', bg2: '#2e5849', ink: '#f7f4e9', body: '#e9efe6', accent: '#ffe27a', b: '#ffb9c6', soft: '#1c3b31', wood: '#a8713d' },
    { name: 'くろ', bg: '#26292d', bg2: '#33373c', ink: '#f7f4ec', body: '#e9e9e4', accent: '#ffe27a', b: '#9fdcf7', soft: '#1b1d20', wood: '#8a5a34' },
    { name: 'こん', bg: '#1d3152', bg2: '#284067', ink: '#f7f5ee', body: '#e6ebf3', accent: '#ffd98a', b: '#a8e6cf', soft: '#152542', wood: '#b98a55' },
    { name: 'ちゃ', bg: '#48342a', bg2: '#574034', ink: '#fbf3e6', body: '#f0e6d8', accent: '#ffcf7d', b: '#b8e0b0', soft: '#382720', wood: '#c89a63' },
  ],
  page(P, i) {
    const c = P.c, p = P.p, f = P.u(20), r = seeded(i + 7); c.fillStyle = p.bg; c.fillRect(0, 0, P.W, P.H);
    for (let k = 0; k < 5; k++) { const x = r() * P.W, y = r() * P.H, R = P.W * (.3 + r() * .4), g = c.createRadialGradient(x, y, 0, x, y, R); g.addColorStop(0, p.bg2); g.addColorStop(1, p.bg2 + '00'); c.fillStyle = g; c.fillRect(0, 0, P.W, P.H); }
    c.fillStyle = '#ffffff'; for (let k = 0; k < 900; k++) { c.globalAlpha = r() * .07; c.fillRect(r() * P.W, r() * P.H, r() * 60 + 4, r() * 2.4 + .6); } c.globalAlpha = 1;
    c.fillStyle = p.wood; c.fillRect(0, 0, P.W, f); c.fillRect(0, P.H - f, P.W, f); c.fillRect(0, 0, f, P.H); c.fillRect(P.W - f, 0, f, P.H);
    c.fillStyle = '#00000040'; c.fillRect(f, f, P.W - f * 2, P.u(5)); c.fillRect(f, f, P.u(4), P.H - f * 2); c.fillStyle = '#ffffff40'; c.fillRect(0, 0, P.W, P.u(3)); c.fillRect(0, P.H - f, P.W, P.u(3));
  },
  header(P) {
    const p = P.p, d = P.doc, ph = P.phone, L = (d.title || '').length, ex = ph ? P.ex || 0 : 0, z = ph ? 480 + ex * .4 : 350, tw0 = ph ? P.cw : P.cw - z - 40;
    const ti = P.T(d.title || '手順書の名前', { f: 'h', s: ph ? (L > 12 ? 62 : 74) : L > 16 ? 66 : L > 9 ? 84 : 104, max: tw0, bal: true, lh: 1.26 }), le = d.lead ? P.T(d.lead, { s: 26, max: tw0, lh: 1.6, c: p.body, mode: 'phrase' }) : null, org = d.org ? P.T(d.org, { s: 22, c: p.b, max: tw0 }) : null;
    const nw = nameW(P, 20, 126), m = metaOf(P).map(([k, v]) => [P.T(P.L(k), { s: 20, c: p.accent }), P.T(v, { s: 24, max: tw0 - nw, lh: 1.4 })]), mh = m.reduce((a, q) => a + q[1].h + P.u(6), 0);
    const txt = (org ? org.h + P.u(8) : 0) + ti.h + P.u(26) + (le ? le.h + P.u(8) : 0) + (mh ? mh + P.u(16) : 0), top = ph ? z + 140 + ex * .3 : P.u(84), h = Math.max(top + txt, ph ? 0 : z + 120);
    return { h, d: () => {
      const x = ph ? (P.W - z) / 2 : P.W - P.M - z, y0 = ph ? 90 + ex * .15 : (h - z) / 2 + 14;
      if (P.img(d.cover)) { P.cover(d.cover, x, y0, z, z); P.rough([[x, y0], [x + z, y0], [x + z, y0 + z], [x, y0 + z], [x, y0]], p.ink, P.u(5), 5); }
      else { P.ring(x + z / 2, y0 + z / 2, z * .5, p.b, P.u(4), 6); P.ring(x + z / 2, y0 + z / 2, z * .47, p.b, P.u(2), 11); const a = z * .6; P.art(coverIcon(d), x + (z - a) / 2, y0 + (z - a) / 2, a, p.ink, 1.1); }
      let y = ph ? top : Math.max(P.u(66), (h - txt) / 2 + P.u(14)); if (org) { org.d(P.M, y); y += org.h + P.u(8); } ti.d(P.M, y); y += ti.h + P.u(6);
      P.rough([[P.M, y + 6], [P.M + ti.w * .5, y + 2], [P.M + ti.w, y + 8]], p.accent, P.u(5), 3); y += P.u(20); if (le) { le.d(P.M, y); y += le.h; } y += P.u(16);
      m.forEach(q => { q[0].d(P.M, y + (q[1].lh - q[0].h) / 2); q[1].d(P.M + nw, y); y += q[1].h + P.u(6); });
    } };
  },
  running(P) { const t = P.T(P.doc.title || '', { f: 'h', s: 25, max: P.cw, cap: 1 }), h = P.u(P.phone ? 90 : 104); return { h, d: () => { t.d(P.M, h - t.h - P.u(12)); P.rough([[P.M, h - 6], [P.W / 2, h - 9], [P.W - P.M, h - 5]], P.p.accent, P.u(3), 4); } }; },
  footer(P, i, n) { const y = P.H - P.u(P.phone ? 42 : 56); if (n > 1) { const a = P.T(`${i + 1} / ${n}`, { s: 20, lh: 1.2, c: P.p.accent }); a.d(P.W - P.M - a.w, y - a.h / 2); } const t = footText(P); if (t) { const q = P.T(t, { s: 18, c: P.p.body }); q.d(P.M, y - q.h / 2); } },
  step: {
    pad: 0, top: 4, ts: 33, bs: 23.5, num: 'head', numW: 74, numH: 62, pg: 20, card() {},
    pic(P, x, y, w, h, s, i) { const p = P.p; if (P.img(s.photo)) P.cover(s.photo, x, y, w, h); else { P.box(x, y, w, h, 0, p.soft); const z = Math.min(w, h) * .62; P.art(s.icon, x + (w - z) / 2, y + (h - z) / 2, z, [p.ink, p.accent, p.b][i % 3], 1.25); } P.rough([[x, y], [x + w / 2, y + 2], [x + w, y], [x + w, y + h], [x + w / 2, y + h - 2], [x, y + h], [x, y]], p.ink, P.u(3.4), i + 20); },
    drawNum(P, x, y, i, h) { const r = P.u(28), cy = y + h / 2, t = P.T(String(i + 1), { f: 'n', s: 35, lh: 1, c: P.p.accent }); P.ring(x + r, cy, r, P.p.accent, P.u(3.6), i + 1); t.d(x + r - t.w / 2, cy - t.h / 2); },
    check: (P, t, w, i) => note(P, t, w, { s: 22, px: 2, py: 6, iw: 44, c: P.p.accent, bg: () => {}, mark: (x, y, s) => P.rough([[x - s * .4, y], [x - s * .05, y + s * .38], [x + s * .6, y - s * .5]], P.p.accent, P.u(5), i + 2) }),
    warn: (P, t, w, i) => note(P, t, w, { s: 22, px: 14, iw: 36, c: P.p.b, bg: (x, y, w, h) => P.rough([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], P.p.b, P.u(2.6), i + 40), mark: (x, y, s) => P.bang(x, y, s * 1.2, P.p.b) }),
  },
  box(P, k, w, head, inner) { const p = P.p, a = P.u(26), hd = P.T(head, { f: 'h', s: 28, lh: 1.3, c: k === 'help' ? p.b : p.accent }), b = inner(w - a * 2); return { h: hd.h + b.h + a * 1.9 + P.u(12), d: (x, y, h) => { P.c.save(); P.c.setLineDash([P.u(16), P.u(12)]); P.rough([[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]], p.ink, P.u(2.6), 12, 1, .8); P.c.restore(); hd.d(x + a, y + a * .9); b.d(x + a, y + a * .9 + hd.h + P.u(12)); } }; },
},
};

/* 書体の読み込み。使う見た目の分だけ、使う文字の分だけ */
const _css = {};
function fontCss(key, css) {
  return _css[key] ||= Promise.all(css.split('|').map(f => new Promise(r => {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = `https://fonts.googleapis.com/css2?family=${f}&display=swap`; l.onload = l.onerror = r; document.head.append(l);
  })));
}
const _ft = {};
async function loadFonts(key, css, faces, text) {
  const seen = _ft[key] ||= new Set(), fresh = [...new Set(text + '0123456789/手順書の名前（手順）使う物見る人かかる時間場所はじめに知っておくこと終わったら困ったときこれでOK…')].filter(c => !seen.has(c)).join('');
  if (!fresh) return;
  const all = fontCss(key, css).then(() => Promise.all(faces.map(f => document.fonts.load(f, fresh).catch(() => {}))));
  const ok = await Promise.race([all.then(() => true), new Promise(r => setTimeout(() => r(false), 12000))]);
  if (ok) for (const c of fresh) seen.add(c);
  _wc = new Map();
}
const docText = d => [...(d.film ? Object.values(FILM.of(d)).flat().filter(x => typeof x === 'string') : []), ...Object.values(d.labels || {}), d.title, d.lead, d.org, d.who, d.time, d.place, d.date, d.rule, d.done, d.help, ...d.items, ...d.steps.flatMap(s => [s.title, s.body, s.check, s.warn])].filter(Boolean).join('');
async function prepare(d) { // 書体と絵がそろってから組む
  const t = THEMES[d.theme], text = docText(d), alt = ALT_CSS[langOf(d)];
  await Promise.all([d.film && FILM.ready(FILM.of(d)), loadFonts(d.theme, t.css, t.faces, text), alt && loadFonts('alt' + alt[0], alt[0], alt[1], text), t.art === 'solid' ? loadIcons([coverIcon(d), ...d.steps.map(s => s.icon), ...d.items.map((n, i) => itemIcon(d, n, i))].filter(Boolean)) : 0]);
}
