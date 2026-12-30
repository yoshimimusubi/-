// 手順書を紙面に組む。画面の見本・画像・PDF は全部ここの同じ描画を使う。
const SIZES = {
  a4: { w: 1240, h: 1754, k: 1, m: 80, name: 'A4（印刷する）', pt: [595.28, 841.89] },
  phone: { w: 1080, h: 1920, k: 1.5, m: 64, name: 'スマホ（LINEなどで送る）', pt: [405, 720] },
};

/* ---- 文字 ---- */
const NO_START = /^[、。，．・：；？！?!,.:;။၊।）)\]］｝}〉》」』】’”ー―…‥々ゝゞぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ％%℃〜～]/;
const NO_END = /[（(\[［｛{〈《「『【‘“]$/;
const _mc = document.createElement('canvas').getContext('2d');
let _wc = new Map();
function tw(s, font) {
  const k = font + '|' + s;
  let v = _wc.get(k);
  if (v === undefined) {
    _mc.font = font; v = _mc.measureText(s).width;
    if (_wc.size > 20000) _wc = new Map();
    _wc.set(k, v);
  }
  return v;
}
// ビルマ文字とデーヴァナーガリーは、となりの字とつながって形が変わる。1文字ずつに分けず、言葉のまとまりで折り、描く
const CPLX = /[\u0900-\u097f\u1000-\u109f]/, _by = (l, granularity) => typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter(l, { granularity }) : null, _my = _by('my', 'word'), _gr = _by('my', 'grapheme');
const parts = (g, s) => g ? [...g.segment(s)].map(x => x.segment) : [...s];
/** 1つずつ動かして描くときの、最も小さいまとまり */
const chars = s => CPLX.test(s) ? s.match(/\S+\s*|\s+/g) || [] : [...s];
function units(s) { // 1文字ずつ。英数字の語と、行頭・行末に置けない記号はくっつける
  const raw = CPLX.test(s) ? s.match(/\s+|\S+/g).flatMap(x => /[\u1000-\u109f]/.test(x) ? parts(_my, x) : [x]) : s.match(/[\p{Script=Latin}\p{M}0-9@._\-\/&'’+#%]+|\s+|[\s\S]/gu) || [], out = [];
  for (const r of raw) {
    const p = out[out.length - 1];
    if (p !== undefined && (NO_START.test(r) || NO_END.test(p))) out[out.length - 1] = p + r; else out.push(r);
  }
  return out;
}
const _seg = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter('ja', { granularity: 'word' }) : null;
function phrases(s) { // 文節らしいまとまり。見出しが変な所で折れないように使う
  if (!_seg || CPLX.test(s)) return units(s);
  const out = [];
  for (const { segment: g } of _seg.segment(s)) {
    const p = out[out.length - 1];
    const tail = /^[ぁ-んー]{1,5}$/.test(g) && !/^(まず|つぎ|もし|また|すぐ|ここ|そこ|これ|それ|とき|ほど|もの|こと|はじめ|おわり|やさし)/.test(g);
    if (p !== undefined && (tail || NO_START.test(g) || NO_END.test(p) || /^[おご]$/.test(p) || (/[A-Za-z0-9]$/.test(p) && /^[A-Za-z0-9ぁ-んァ-ヶ一-龠]/.test(g) && g.length < 3))) out[out.length - 1] = p + g;
    else out.push(g);
  }
  return out;
}
function wrap(str, font, max, mode) { // 最後の行が2〜3文字だけにならないよう、少し手前で折りなおす
  const a = wrapAt(str, font, max, mode);
  if (mode === 'phrase' || a.length < 2 || String(str).includes('\n') || a[a.length - 1].length > 3) return a;
  for (const f of [.95, .9, .85, .8]) { const b = wrapAt(str, font, max * f, mode); if (b.length === a.length && b[b.length - 1].length > 3) return b; }
  return a;
}
function wrapAt(str, font, max, mode) {
  const lines = [];
  for (const para of String(str || '').split('\n')) {
    let us = mode === 'phrase' ? phrases(para) : units(para), cur = '';
    us = us.flatMap(u => mode === 'phrase' && tw(u, font) > max ? units(u) : [u]);
    us = us.flatMap(u => tw(u, font) > max ? (CPLX.test(u) ? parts(_gr, u) : [...u]) : [u]);
    for (const u of us) {
      if (cur && tw(cur + u.trimEnd(), font) > max) { lines.push(cur.trimEnd()); cur = u.trimStart(); } else cur += u;
    }
    lines.push(cur.trimEnd());
  }
  return lines;
}
function balance(str, font, max) { // 行数はそのままで、行の長さをそろえる
  const n = wrap(str, font, max, 'phrase').length;
  if (n < 2) return wrap(str, font, max, 'phrase');
  let lo = max * .45, hi = max;
  for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2; wrap(str, font, m, 'phrase').length > n ? lo = m : hi = m; }
  return wrap(str, font, hi, 'phrase');
}

/* ---- 描く道具 ---- */
function seeded(n) { let a = (n * 2654435761 + 12345) >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const ICON_IMG = {}, ICON_PATH = {};
function iconImg(key) { // 立体イラスト。読み終わるまでは null
  if (!ICONS[key]) return null;
  const e = ICON_IMG[key];
  if (e) return e.complete && e.naturalWidth ? e : null;
  const im = ICON_IMG[key] = new Image();
  im.src = 'data:image/webp;base64,' + ICONS[key].i;
  return null;
}
async function loadIcons(keys) {
  await Promise.all(keys.filter(k => ICONS[k]).map(k => { iconImg(k); return ICON_IMG[k].decode().catch(() => {}); }));
}
function guessIcon(text, fallback = '') { // 言葉から合う絵をさがす。長く合った言葉を優先
  let best = fallback, len = 1;
  for (const [k, v] of Object.entries(ICONS)) for (const w of v.w.split(' ')) if (w.length > len && text.includes(w)) { best = k; len = w.length; }
  if (len === 1) for (const [k, v] of Object.entries(ICONS)) for (const w of v.w.split(' ')) if (w.length === 1 && text.includes(w)) return k;
  return best;
}

class Painter {
  constructor(doc, photos, z = 1) {
    this.doc = doc; this.S = SIZES[doc.size] || SIZES.a4; this.phone = doc.size === 'phone'; this.z = z;
    this.W = Math.round(this.S.w / z); this.H = Math.round(this.S.h / z); this.k = this.S.k; this.M = this.S.m; this.cw = this.W - this.M * 2;
    this.t = THEMES[doc.theme] || THEMES.yasa; this.p = this.t.pal[doc.pal] || this.t.pal[0];
    this.photos = photos || {}; this.c = null; this.runs = null;
  }
  u(n) { return n * this.k; }
  L(k) { return (this.doc.labels && this.doc.labels[k]) || LABEL[k]; } // 翻訳した手順書は、見出しもその言葉で出す
  font(role, size, weight) { const f = this.t.fonts[role]; return `${weight || (f.f === F.dela && /^(my|ne)$/.test(langOf(this.doc)) ? 800 : f.w)} ${size}px ${(this.alt ||= ALT[langOf(this.doc)] || {})[f.f] || f.f}`; }
  /** 文字のかたまり。{h, w, lines, d(x,y)} を返す */
  T(str, o) {
    const s = o.raw ? o.s : this.u(o.s), font = this.font(o.f || 'b', s, o.w), lh = s * (o.lh || 1.6) * (CPLX.test(str) ? 1.14 : 1); // 上下に字が伸びる言葉は、行を少し広くとる
    let lines = o.bal ? balance(str, font, o.max) : wrap(str, font, o.max || 1e9, o.mode);
    if (o.cap && lines.length > o.cap) { lines = lines.slice(0, o.cap); lines[o.cap - 1] = lines[o.cap - 1].slice(0, -1) + '…'; }
    const w = Math.max(...lines.map(l => tw(l, font)));
    return { h: lines.length * lh, w, lines, lh, s, font, d: (x, y, col) => {
      const c = this.c; c.font = font; c.fillStyle = col || o.c || this.p.ink; c.textBaseline = 'alphabetic'; c.textAlign = 'left';
      lines.forEach((l, i) => {
        const lw = tw(l, font), X = o.al === 'c' ? x + ((o.max || w) - lw) / 2 : o.al === 'r' ? x + (o.max || w) - lw : x, Y = y + i * lh + lh / 2 + s * .36;
        if (o.under) o.under(X, y + i * lh, lw, lh, s, i);
        c.font = font; c.fillStyle = col || o.c || this.p.ink;
        c.fillText(l, X, Y); this.log(l, X, Y, s);
      });
    } };
  }
  log(s, x, y, size) { if (this.runs && s.trim()) this.runs.push([s, x, y, size]); }
  rr(x, y, w, h, r) { const c = this.c; r = Math.min(r, w / 2, h / 2); c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
  box(x, y, w, h, r, fill, stroke, lw) { const c = this.c; this.rr(x, y, w, h, r); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = lw || 2; c.stroke(); } }
  circ(x, y, r, fill, stroke, lw) { const c = this.c; c.beginPath(); c.arc(x, y, r, 0, 7); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = lw || 2; c.stroke(); } }
  line(x1, y1, x2, y2, col, lw, dash) { const c = this.c; c.save(); c.strokeStyle = col; c.lineWidth = lw; if (dash) { c.setLineDash(dash); c.lineCap = 'round'; } c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke(); c.restore(); }
  /** 手で引いたような線 */
  rough(pts, col, lw, seed = 1, passes = 2, a = 1) {
    const c = this.c, r = seeded(seed); c.save(); c.strokeStyle = col; c.lineCap = c.lineJoin = 'round';
    for (let p = 0; p < passes; p++) {
      c.globalAlpha = a * (p ? .55 : .95); c.lineWidth = lw * (p ? .6 : 1); c.beginPath();
      pts.forEach(([x, y], i) => { const j = lw * .7, X = x + (r() - .5) * j, Y = y + (r() - .5) * j; if (!i) c.moveTo(X, Y); else { const [px, py] = pts[i - 1]; c.quadraticCurveTo((px + x) / 2 + (r() - .5) * j * 2, (py + y) / 2 + (r() - .5) * j * 2, X, Y); } });
      c.stroke();
    }
    c.restore();
  }
  ring(x, y, r, col, lw, seed) { const q = seeded(seed), c = this.c, p1 = q() * 6, p2 = q() * 6, e = .02 + q() * .025; c.save(); c.strokeStyle = col; c.lineWidth = lw; c.lineCap = c.lineJoin = 'round'; c.beginPath(); for (let i = 0; i <= 62; i++) { const a = -1.8 + i / 58 * 6.283, R = r * (1 + Math.sin(a * 2 + p1) * e + Math.sin(a * 3 + p2) * e * .5 + i * .0006); c.lineTo(x + Math.cos(a) * R, y + Math.sin(a) * R); } c.stroke(); c.restore(); }
  tick(x, y, s, col, lw) { const c = this.c; c.save(); c.strokeStyle = col; c.lineWidth = lw || s * .16; c.lineCap = c.lineJoin = 'round'; c.beginPath(); c.moveTo(x - s * .32, y + s * .02); c.lineTo(x - s * .08, y + s * .26); c.lineTo(x + s * .34, y - s * .24); c.stroke(); c.restore(); }
  bang(x, y, s, col) { const c = this.c; c.fillStyle = col; this.rr(x - s * .08, y - s * .34, s * .16, s * .42, s * .08); c.fill(); this.circ(x, y + s * .25, s * .1, col); }
  /** 絵。立体か線画かは見た目ごとに決まる */
  art(key, x, y, s, col, lw) {
    if (!ICONS[key]) return;
    const c = this.c;
    if (this.t.art === 'solid') { const im = iconImg(key); if (im) c.drawImage(im, x, y, s, s); return; }
    c.save(); c.translate(x, y); c.scale(s / 24, s / 24); c.strokeStyle = col; c.lineWidth = lw || 1.4; c.lineCap = c.lineJoin = 'round';
    const p = ICON_PATH[key] ||= new Path2D(ICONS[key].p);
    if (this.t.chalk) { c.globalAlpha = .92; c.stroke(p); c.globalAlpha = .35; c.lineWidth *= .5; c.translate(.18, -.14); c.stroke(p); } else c.stroke(p);
    c.restore();
  }
  img(ph) { return ph && this.photos[ph.id]; }
  /** 写真を枠いっぱいに。中心は ph.fx, ph.fy（0〜1） */
  cover(ph, x, y, w, h) {
    const im = this.img(ph), c = this.c;
    if (!im) { c.fillStyle = this.p.soft; c.fillRect(x, y, w, h); return; }
    const iw = im.naturalWidth || im.width, ih = im.naturalHeight || im.height, z = Math.max(w / iw, h / ih) * (ph.z || 1), sw = w / z, sh = h / z;
    const sx = Math.max(0, Math.min(iw - sw, (ph.fx ?? .5) * iw - sw / 2)), sy = Math.max(0, Math.min(ih - sh, (ph.fy ?? .5) * ih - sh / 2));
    c.drawImage(im, sx, sy, sw, sh, x, y, w, h);
  }
  clip(path, fn) { const c = this.c; c.save(); path(); c.clip(); fn(); c.restore(); }
  spin(x, y, a, fn) { const c = this.c; c.save(); c.translate(x, y); c.rotate(a); c.translate(-x, -y); const r = this.runs; fn(); this.runs = r; c.restore(); }
  /** 縦書き */
  tate(str, x, y, s, maxH, col, role = 'h', lineGap = 1.35) {
    const font = this.font(role, s), n = Math.floor(maxH / s), cols = [];
    if (!/[぀-ヿ㐀-鿿]/.test(str)) { // かなも漢字もない題は、横書きのまま時計回りに倒す
      const t = this.T(str, { f: role, raw: true, s, lh: lineGap, max: maxH, bal: true, c: col });
      return { w: t.h, h: t.w, cols: 1, d: (rx, ty) => { const c = this.c; c.save(); c.translate(rx, ty); c.rotate(Math.PI / 2); const r = this.runs; this.runs = null; t.d(0, 0); this.runs = r; c.restore(); this.log(str, rx - s, ty + s, s * .4); } };
    }
    let cur = [];
    const cells = str.match(/[0-9A-Za-z]{1,2}(?![0-9A-Za-z])|[0-9A-Za-z]{3,}|[\s\S]/gu) || [];
    const units2 = phrases(str).map(p => p.match(/[0-9A-Za-z]{1,2}(?![0-9A-Za-z])|[0-9A-Za-z]{3,}|[\s\S]/gu) || []);
    const len = q => q.reduce((a, g) => a + (/^[0-9A-Za-z]{3,}$/.test(g) ? tw(g, font) / s : 1), 0);
    const want = Math.max(1, Math.ceil(len(cells) / n)), per = Math.min(n, Math.ceil(len(cells) / want) + 1);
    for (const g of units2) { if (cur.length && len(cur) + len(g) > per) { cols.push(cur); cur = []; } cur = cur.concat(g); while (len(cur) > n) { cols.push(cur.slice(0, n)); cur = cur.slice(n); } }
    if (cur.length) cols.push(cur);
    if (cols.length > want && want > 1) { // 文節で切ると列が増えるときは、同じ長さに分ける
      cols.length = 0; const m = Math.ceil(cells.length / want); for (let i = 0; i < cells.length;) { let e = Math.min(cells.length, i + m); while (e < cells.length && e - i < n && NO_START.test(cells[e])) e++; cols.push(cells.slice(i, e)); i = e; }
    }
    const w = s * (1 + (cols.length - 1) * lineGap);
    return { w, h: Math.max(...cols.map(len)) * s, cols: cols.length, d: (rx, ty) => {
      const c = this.c; c.save(); c.fillStyle = col; c.font = font; c.textBaseline = 'middle'; c.textAlign = 'center';
      cols.forEach((col2, i) => {
        const cx = rx - s / 2 - i * s * lineGap; let cy = ty;
        for (const g of col2) {
          if (/^[0-9A-Za-z]{3,}$/.test(g)) { const L = tw(g, font); c.save(); c.translate(cx, cy + L / 2); c.rotate(Math.PI / 2); c.fillText(g, 0, 0); c.restore(); cy += L; continue; }
          if (/^[ー〜～（）()「」『』…―\-＝=:：]$/.test(g)) { c.save(); c.translate(cx, cy + s / 2); c.rotate(Math.PI / 2); if (g === 'ー') c.scale(1, -1); c.fillText(g, 0, 0); c.restore(); }
          else if (/^[、。]$/.test(g)) c.fillText(g, cx + s * .6, cy - s * .1);
          else if (/^[ぁぃぅぇぉっゃゅょァィゥェォッャュョ]$/.test(g)) c.fillText(g, cx + s * .08, cy + s * .42);
          else if (/^[0-9A-Za-z]{2}$/.test(g)) { c.save(); c.translate(cx, cy + s / 2); c.scale(.86, 1); c.fillText(g, 0, 0); c.restore(); }
          else c.fillText(g, cx, cy + s / 2);
          cy += s;
        }
        this.log(col2.join(''), rx - (i + 1) * s * lineGap, ty + s, s * .5);
      });
      c.restore();
    } };
  }
}

/* ---- 紙面を組む ---- */
const LABEL = { who: '見る人', time: 'かかる時間', place: '場所', ok: 'これでOK', items: '使う物', rule: 'はじめに知っておくこと', done: '終わったら', help: '困ったとき', memo: 'メモ' };

function stepText(P, s, i, w) { // 見出し・説明・これでOK・注意 を縦に積む
  const t = P.t, z = t.step, parts = [], g = P.u(z.gap || 14);
  const nw = z.num === 'head' ? P.u(z.numW) : 0;
  const ti = P.T(s.title || '（手順の名前）', { f: 'h', s: z.ts, max: w - nw, mode: 'phrase', lh: 1.35, under: z.mark && z.mark(P, i) });
  parts.push({ h: Math.max(ti.h, z.num === 'head' ? P.u(z.numH) : 0), d: (x, y, h) => { if (nw) z.drawNum(P, x, y, i, h); ti.d(x + nw, y + (h - ti.h) / 2); } });
  if (s.body) { const b = P.T(s.body, { s: z.bs || 24, max: w, lh: 1.62, c: P.p.body || P.p.ink }); parts.push({ h: b.h, d: b.d }); }
  if (s.check) parts.push(z.check(P, s.check, w, i));
  if (s.warn) parts.push(z.warn(P, s.warn, w, i));
  return { h: parts.reduce((a, b) => a + b.h, 0) + g * (parts.length - 1), d: (x, y) => { for (const q of parts) { q.d(x, y, q.h); y += q.h + g; } } };
}
function stepCard(P, s, i, w, ph, side) {
  const z = P.t.step, pad = P.u(z.pad), inner = w - pad * 2, has = P.img(s.photo) || ICONS[s.icon], top = z.top ? P.u(z.top) : pad;
  if (!has) {
    const badge = z.num !== 'head', N = P.u(84), off = badge ? N + P.u(20) : 0, t = stepText(P, s, i, inner - off), H = Math.max(t.h, off ? N : 0), k = P.u(z.nc || 16); // 番号の印は、文と高さの中心をそろえる
    return { h: H + top + pad, d: (x, y, h) => { z.card(P, x, y, w, h, i); const Y = y + top + (badge ? (h - top - pad - H) / 2 : 0); if (badge) z.drawNum(P, x + pad + N / 2 - k, Y + H / 2 - k, i, 0, true); t.d(x + pad + off, Y + (H - t.h) / 2); } };
  }
  const pic = (x, y, pw, h) => { z.pic(P, x, y, pw, h, s, i); if (z.num !== 'head') z.drawNum(P, x + P.u(z.nx ?? 14), y + P.u(z.ny ?? 14), i); };
  if (side) {
    const pw = Math.round(inner * (P.phone ? .36 : .4)), g = P.u(P.phone ? 20 : 32), t = stepText(P, s, i, inner - pw - g), tt = P.u(z.tt || 0), h0 = Math.max(t.h + tt, ph);
    return { h: h0 + top + pad, d: (x, y, h) => { z.card(P, x, y, w, h, i); const ih = h - top - pad, H = Math.min(ih, Math.max(ph, pw * .7)); pic(x + pad, y + top, pw, H); t.d(x + pad + pw + g, y + top + Math.max(tt, Math.min((H - t.h) / 2, P.u(40)))); } };
  }
  const t = stepText(P, s, i, inner), g = P.u(z.pg || 22);
  return { h: ph + g + t.h + top + pad, d: (x, y, h) => { z.card(P, x, y, w, h, i); pic(x + pad, y + top, inner, ph); t.d(x + pad, y + top + ph + g); } };
}
const itemIcon = (d, n, i) => (d.itemIcons && d.itemIcons.length === d.items.length && d.itemIcons[i]) || guessIcon(n.replace(/[（(].*$/, '')) || guessIcon(n); // 訳した手順書は、もとの絵を引きつぐ。「青いかご（タオル入り）」は、かごの絵にする
function itemsBlock(P, w) { // 使う物を絵つきで並べる
  const items = P.doc.items.filter(Boolean), per = P.phone ? (items.length === 4 ? 4 : 3) : Math.min(6, Math.max(3, items.length)), s = P.u(76), g = P.u(12);
  const cw = (w - g * (per - 1)) / per, cells = items.map((n, i) => ({ k: itemIcon(P.doc, n, i), t: P.T(n, { s: 21, max: cw, lh: 1.35, al: 'c', mode: 'phrase', w: P.t.fonts.b.w2 }) })), rows = [];
  for (let i = 0; i < cells.length; i += per) rows.push(cells.slice(i, i + per));
  const hs = rows.map(r => s + P.u(8) + Math.max(...r.map(c => c.t.h)));
  return { h: hs.reduce((a, b) => a + b, 0) + P.u(20) * (rows.length - 1), d: (x, y) => rows.forEach((r, j) => {
    r.forEach((c, i) => { const X = x + i * (cw + g); if (c.k) P.art(c.k, X + (cw - s) / 2, y, s, P.p.accent, 1.3); else { const b = P.u(40), c = P.c; c.strokeStyle = P.p.accent; c.lineWidth = P.u(3); c.beginPath(); c.roundRect(X + (cw - b) / 2, y + (s - b) / 2, b, b, P.u(8)); c.stroke(); } c.t.d(X, y + s + P.u(8)); });
    y += hs[j] + P.u(20);
  }) };
}
/** 紙面に組む。doc.one なら、字が小さくなりすぎない範囲で1枚に収める */
function compose(doc, photos) {
  let m = null;
  if (doc.one && doc.size !== 'phone') for (const z of [1, .94, .88, .82, .77, .72]) { m = composeAt(doc, photos, z); if (m.n === 1) break; }
  if (!m || m.n > 1) m = composeAt(doc, photos, 1);
  if (doc.film) { m.film = m.n; m.n++; }
  return m;
}
/** 最後につける「助け合い」のページ。アニメの場面と言葉を並べる */
function filmPage(P, doc, top, bottom) {
  const o = FILM.of(doc), k0 = P.k, X = P.M, W = P.cw; P.k = k0 / P.z;
  const title = [o.caps[4], o.caps[5]].filter(Boolean).map(s => P.T(s, { f: 'h', s: P.phone ? 40 : 46, max: W, bal: true, al: 'c', lh: 1.36 })), gx = P.u(P.phone ? 20 : 30), cw = (W - gx) / 2;
  const caps = o.caps.slice(0, 4).map(s => P.T(s, { s: P.phone ? 22 : 24, max: cw, w: 700, lh: 1.5, bal: true, al: 'c' })), rows = [Math.max(caps[0].h, caps[1].h), Math.max(caps[2].h, caps[3].h)], th = title.reduce((a, t) => a + t.h, 0), pad = P.u(12), gy = P.u(28);
  const fixed = th + gy * 3 + pad * 2 + rows[0] + rows[1], pics = (W + cw * 2) * FILM.CROP, f = Math.min(1, (bottom - top - fixed) / pics), left = Math.max(0, bottom - top - fixed - pics * f), g = gy + Math.min(left / 5, P.u(26));
  let y = top + Math.min(left / 5, P.u(26));
  const pic = (i, x, w) => { const h = w * FILM.CROP, c = P.c; c.save(); c.shadowColor = 'rgba(0,0,0,.28)'; c.shadowBlur = P.u(10) * c.getTransform().a; c.shadowOffsetY = P.u(4) * c.getTransform().a; P.box(x, y, w, h, P.u(12), '#fff'); c.restore(); c.save(); P.rr(x, y, w, h, P.u(12)); c.clip(); c.drawImage(FILM.still(i, o), x, y, w, h); c.restore(); return h; };
  for (const t of title) { t.d(X, y); y += t.h; }
  y += g; y += pic(4, X + W * (1 - f) / 2, W * f) + g;
  for (const r of [0, 1]) { let h = 0; for (const j of [0, 1]) h = pic(r * 2 + j, X + j * (cw + gx) + cw * (1 - f) / 2, cw * f); for (const j of [0, 1]) caps[r * 2 + j].d(X + j * (cw + gx), y + h + pad); y += h + pad + rows[r] + g; }
  P.k = k0;
}
const MIN_MEMO = 230;
function composeAt(doc, photos, zoom) {
  const P = new Painter(doc, photos, zoom), t = P.t, W = P.cw, X = P.M, pages = [];
  P.c = _mc;
  const steps = doc.steps.filter(s => s.title || s.body || s.photo), side = doc.lay === 'side', big = doc.lay === 'big', cols = P.phone || side || big ? 1 : zoom < .8 && doc.steps.length > 4 ? 3 : 2;
  const gx = P.u(t.gx || 36), gy = P.u(t.gy || 36), cw = (W - gx * (cols - 1)) / cols, anyPhoto = steps.some(s => P.img(s.photo));
  const base = side ? cw * (P.phone ? .3 : .26) : big ? cw * (P.phone ? .95 : .52) : cw * (anyPhoto ? (P.phone ? .62 : .68) : (P.phone ? .4 : .46));
  const text = (k, w) => P.T(doc[k], { s: 24, max: w, lh: 1.65, c: P.p.body || P.p.ink });
  const boxOf = (k, w, head) => t.box(P, k, w, head, k === 'items' ? iw => itemsBlock(P, iw) : iw => text(k, iw));
  const rows = ph => {
    const r = [];
    if (doc.items.some(Boolean)) r.push({ m: () => boxOf('items', W, P.L('items')) });
    if (doc.rule) r.push({ m: () => boxOf('rule', W, P.L('rule')) });
    for (let i = 0; i < steps.length; i += cols) {
      const idx = steps.slice(i, i + cols).map((_, j) => i + j), wide = cols > 1 && idx.length === 1;
      r.push({ st: true, m: h => {
        const a = idx.map(n => stepCard(P, steps[n], n, wide ? W : cw, wide ? h * .8 : h, side || wide)), H = Math.max(...a.map(q => q.h));
        return { h: H, d: (x, y) => a.forEach((q, j) => q.d(x + j * (cw + gx), y, H)) };
      } });
    }
    const e = ['done', 'help'].filter(k => doc[k]);
    if (e.length === 2 && !P.phone) r.push({ m: () => { const a = e.map(k => boxOf(k, (W - gx) / 2, P.L(k))), H = Math.max(...a.map(q => q.h)); return { h: H, d: (x, y) => a.forEach((q, j) => q.d(x + j * ((W - gx) / 2 + gx), y, H)) }; } });
    else e.forEach(k => r.push({ m: () => boxOf(k, W, P.L(k)) }));
    return r;
  };
  let head = t.header(P); const run = t.running(P), foot = P.u((P.phone ? 60 : 84) + (t.foot || 0));
  const topOf = n => n ? run.h + gy : head.h + P.u(t.after ?? 36), room = n => P.H - foot - topOf(n);
  const fill = ph => {
    const out = [[]]; let left = room(0), k0 = P.k;
    for (const r of rows(ph)) {
      let q = r.m(ph), sc = 1;
      while (q.h > room(1) && sc > .5) { sc -= .08; P.k = k0 * sc; q = r.m(ph * sc); P.k = k0; }
      if (q.h > left && !(out.length === 1 && !out[0].length && q.h > room(1))) { out.push([]); left = room(out.length - 1); }
      out[out.length - 1].push({ ...r, sc, h: q.h }); left -= q.h + gy;
    }
    return out;
  };
  let best = null;
  for (const f of [1, .93, .86, .79, .72]) { const o = fill(base * f); if (!best || o.length < best.o.length) best = { o, ph: base * f }; }
  if (P.phone) { // 表紙の下があいたら、表紙の絵をひろげる
    const l = best.o[0], st = l.filter(r => r.st).length, free = room(0) - l.reduce((a, r) => a + r.h + gy, 0) - st * best.ph * .42;
    if (free > 60) { P.ex = Math.min(free, 620); head = t.header(P); }
  }
  best.o.forEach((list, n) => {
    const st = list.filter(r => r.st && r.sc === 1), used = list.reduce((a, r) => a + r.h, 0) + gy * Math.max(0, list.length - 1), free = room(n) - used;
    const add = st.length ? Math.min(free / st.length, best.ph * (big ? .3 : .42)) : 0, k0 = P.k;
    const last = n === best.o.length - 1, ext = list.length > 1 ? Math.min(Math.max(0, free - add * st.length) / (list.length - 1), last ? P.u(10) : P.u(40)) : 0;
    let y = topOf(n); const ds = [];
    for (const r of list) { P.k = k0 * r.sc; const q = r.m((best.ph + (r.st && r.sc === 1 ? add : 0)) * r.sc); ds.push([q, y, P.k]); P.k = k0; y += q.h + gy + ext; }
    const rest = P.H - foot - y; // 最後の紙が大きくあいたら、書きこめるメモ欄にする
    if (last && !P.phone && doc.memo !== false && rest > MIN_MEMO) ds.push([t.box(P, 'memo', W, P.L('memo'), iw => ({ h: 0, d: (mx, my) => { for (let q = my + 34; q < P.H - foot - 34; q += 50) P.line(mx, q, mx + iw, q, P.p.ink + '55', 1.6, [2, 9]); } })), y, P.k, rest]);
    pages.push(ds);
  });
  return {
    P, W: P.S.w, H: P.S.h, n: pages.length,
    /** ページ i を canvas に描く。runs を渡すと文字の位置も記録する（PDF の検索用） */
    draw(cv, i, scale, runs) {
      cv.width = Math.round(P.S.w * scale); cv.height = Math.round(P.S.h * scale); scale *= zoom;
      const c = cv.getContext('2d'), k0 = P.k; P.c = c; P.runs = runs || null;
      c.setTransform(scale, 0, 0, scale, 0, 0); c.imageSmoothingQuality = 'high';
      t.page(P, i);
      if (i) run.d(i); else head.d();
      if (i === this.film) filmPage(P, doc, run.h + gy * .6, P.H - foot);
      else for (const [q, y, k, h] of pages[i]) { P.k = k; q.d(X, y, h || q.h); P.k = k0; }
      t.footer(P, i, this.n);
      P.runs = null;
    },
  };
}

/* ---- PDF。1ページ1枚の画像に、見えない文字を重ねる（検索・コピーができる） ---- */
async function makePdf(cmp, title, onPage) {
  const enc = new TextEncoder(), parts = [], off = []; let len = 0;
  const put = x => { const b = typeof x === 'string' ? enc.encode(x) : x; parts.push(b); len += b.length; };
  const obj = (n, body, bin) => { off[n] = len; put(`${n} 0 obj\n${body}`); if (bin) { put('\nstream\n'); put(bin); put('\nendstream'); } put('\nendobj\n'); };
  const hex = s => { let o = ''; for (let i = 0; i < s.length; i++) o += s.charCodeAt(i).toString(16).padStart(4, '0'); return o; };
  const [pw, phh] = cmp.P.S.pt, z = pw / cmp.P.W, n = cmp.n, cv = document.createElement('canvas');
  put('%PDF-1.5\n%\xE2\xE3\xCF\xD3\n');
  obj(1, '<</Type/Catalog/Pages 2 0 R/Lang(ja)/ViewerPreferences<</DisplayDocTitle true>>>>');
  obj(2, `<</Type/Pages/Count ${n}/Kids[${Array.from({ length: n }, (_, i) => 7 + i * 3 + ' 0 R').join(' ')}]>>`);
  obj(3, `<</Title<feff${hex(title)}>/Creator<feff${hex('手順書アトリエ')}>>>`);
  obj(4, '<</Type/Font/Subtype/Type0/BaseFont/HeiseiKakuGo-W5/Encoding/UniJIS-UTF16-H/DescendantFonts[5 0 R]>>');
  obj(5, '<</Type/Font/Subtype/CIDFontType0/BaseFont/HeiseiKakuGo-W5/CIDSystemInfo<</Registry(Adobe)/Ordering(Japan1)/Supplement 2>>/DW 1000/FontDescriptor 6 0 R>>');
  obj(6, '<</Type/FontDescriptor/FontName/HeiseiKakuGo-W5/Flags 4/FontBBox[-92 -250 1010 922]/ItalicAngle 0/Ascent 880/Descent -120/CapHeight 740/StemV 80>>');
  for (let i = 0; i < n; i++) {
    const runs = []; cmp.draw(cv, i, cmp.P.phone ? 1.4 : 1.75, runs);
    const blob = await new Promise((r, x) => cv.toBlob(b => b ? r(b) : x(new Error('image')), 'image/jpeg', .9)), jpg = new Uint8Array(await blob.arrayBuffer()), a = 7 + i * 3;
    const tx = runs.map(([s, x, y, sz]) => `/F1 ${(sz * z).toFixed(2)} Tf 1 0 0 1 ${(x * z).toFixed(2)} ${(phh - y * z).toFixed(2)} Tm <${hex(s)}> Tj`).join('\n');
    const body = enc.encode(`q ${pw} 0 0 ${phh} 0 0 cm /I0 Do Q\nBT 3 Tr\n${tx}\nET`);
    obj(a, `<</Type/Page/Parent 2 0 R/MediaBox[0 0 ${pw} ${phh}]/Resources<</XObject<</I0 ${a + 1} 0 R>>/Font<</F1 4 0 R>>>>/Contents ${a + 2} 0 R>>`);
    obj(a + 1, `<</Type/XObject/Subtype/Image/Width ${cv.width}/Height ${cv.height}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode/Length ${jpg.length}>>`, jpg);
    obj(a + 2, `<</Length ${body.length}>>`, body);
    if (onPage) { onPage(i + 1, n); await new Promise(r => setTimeout(r)); }
  }
  const x = len, cnt = 7 + n * 3;
  put(`xref\n0 ${cnt}\n0000000000 65535 f \n` + Array.from({ length: cnt - 1 }, (_, i) => String(off[i + 1]).padStart(10, '0') + ' 00000 n \n').join(''));
  put(`trailer\n<</Size ${cnt}/Root 1 0 R/Info 3 0 R>>\nstartxref\n${x}\n%%EOF\n`);
  cv.width = cv.height = 0;
  return new Blob(parts, { type: 'application/pdf' });
}
