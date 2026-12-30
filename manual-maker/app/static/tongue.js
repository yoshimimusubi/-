// 道具の画面の言葉を切り替える。画面の文を、ui-words.js の訳に置きかえるだけなので、画面を作る側は日本語のまま書けばよい
// 書いた文（手順書の中身・入力した文・AI の質問）は変えない。来る方が読む手順書のページは lang.js が受けもつ
const UI = (() => {
const { langs, labels } = WORDS, KEY = "mm-ui", JA = /[ぁ-んァ-ヶ一-龠々]/, ATTR = ["aria-label", "placeholder", "title", "alt"], OFF = "[translate=no],script,style,template,svg";
let now = "ja", at = -1, eye = null, seen = new Map();
const was = new WeakMap(); // 置きかえる前の日本語。日本語にもどすときと、別の言葉に替えるときに使う

// --- 文を引く。{n} は数や時刻、{w} はそれ自体も訳す言葉、{a} は変えずに写すもの ---
const KIND = { n: "([\\d.,:]+)", w: "(.+?)", a: "(.+)" }, HOLE = /\{([nwa])\d?\}/;
const forms = Object.keys(UI_WORDS).filter((k) => HOLE.test(k)).map((k) => { const holes = []; return { k, holes, re: new RegExp(`^${k.split(/(\{[nwa]\d?\})/).map((p) => { const m = p.match(/^\{([nwa])\d?\}$/); if (!m) return p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); holes.push(p); return KIND[m[1]]; }).join("")}$`, "s") }; });
const look = (s) => {
  const w = UI_WORDS[s] || labels[s]; if (w) return w[at];
  for (const { k, holes, re } of forms) {
    const m = s.match(re), v = m && holes.map((h, i) => (h[1] === "w" ? find(m[i + 1]) : m[i + 1]));
    if (v && v.every(Boolean)) return holes.reduce((o, h, i) => o.split(h).join(v[i]), UI_WORDS[k][at]);
  }
  return "";
};
const find = (s) => { if (at < 0 || !JA.test(s)) return ""; if (!seen.has(s)) { if (seen.size > 2000) seen.clear(); seen.set(s, look(s)); } return seen.get(s); };
/** 画面の外（canvas など）で使う文。訳がなければ、そのまま返す */
const t = (s) => find(s) || s;

// --- 画面の中の文を置きかえる ---
const note = (x) => was.get(x) || (was.set(x, {}), was.get(x));
const text = (x) => {
  const r = was.get(x)?.text, s = r && r.out === x.data ? r.ja : x.data, k = s.trim(), w = k && (find(k) || find(k.replace(/\s*\n\s*/g, "")));
  const out = w ? s.replace(k, () => w + (/[。！？]$/.test(k) && now !== "zh" ? " " : "")) : s; // 文が続くとき、言葉のあいだを空ける
  if (w) note(x).text = { ja: s, out }; if (x.data !== out) x.data = out;
};
const attrs = (e) => { for (const a of ATTR) { const v = e.getAttribute(a); if (!v) continue; const r = was.get(e)?.[a], s = r && r.out === v ? r.ja : v, w = find(s.trim()); if (w) note(e)[a] = { ja: s, out: w }; if (v !== (w || s)) e.setAttribute(a, w || s); } };
const whole = (e) => { // 折り返しのために <span> や <br> で分けてある文は、つなげて1つの文として訳す
  const r = was.get(e)?.kids; if (r && e.childNodes.length === 1 && e.firstChild === r.out) e.replaceChildren(...r.ja);
  if (!e.childElementCount || e.childElementCount > 3 || [...e.children].some((c) => c.childElementCount || !c.matches("br,.nb,span:not([id],[class],[data-long],[translate])"))) return false;
  const w = find(e.textContent.replace(/\s*\n\s*/g, "").trim()); if (!w) return false;
  const out = document.createTextNode(w), ja = [...e.childNodes]; e.replaceChildren(out); note(e).kids = { ja, out }; return true;
};
const walk = (x) => {
  if (x.nodeType === 3) return text(x);
  if (x.nodeType !== 1) return;
  if (x.matches(".tongue")) { const s = x.querySelector("select"), o = [...s.options].find((v) => v.value === now); s.value = now; s.previousElementSibling.textContent = o.dataset.s || o.text; }
  if (x.matches(OFF)) return;
  attrs(x); if (x.matches("textarea") || whole(x)) return;
  [...x.childNodes].forEach(walk);
};
const title = () => { const r = note(document).title, s = r && r.out === document.title ? r.ja : document.title, out = s.split(" | ").map(t).join(" | "); note(document).title = { ja: s, out }; if (document.title !== out) document.title = out; };
const change = (ms) => {
  for (const m of ms) {
    const e = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!e || e.closest(OFF) || e.closest("textarea")) continue;
    if (m.type === "characterData") text(m.target); else if (m.type === "attributes") attrs(e);
    else if (e.firstChild !== was.get(e)?.kids?.out && !whole(e)) m.addedNodes.forEach((x) => x.isConnected && walk(x));
  }
};

const set = (code) => {
  now = langs.some((l) => l.code === code) ? code : "ja"; at = langs.findIndex((l) => l.code === now); seen.clear(); const l = langs[at];
  document.documentElement.lang = l?.tag || "ja"; eye?.disconnect(); eye ||= new MutationObserver(change);
  if (l?.font && !document.getElementById("font-" + now)) document.head.append(Object.assign(document.createElement("link"), { id: "font-" + now, rel: "stylesheet", href: `https://fonts.googleapis.com/css2?family=${l.font}&display=swap` }));
  walk(document.body); title();
  if (l) eye.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTR });
  dispatchEvent(new Event("mm-ui"));
};
/** はじめの言葉。前に選んだ言葉。選んでいなければ日本語。ただし、端末の設定に日本語がないときは、その端末の言葉にする */
const first = () => {
  try { const c = localStorage.getItem(KEY); if (c) return c; } catch {}
  const mine = (navigator.languages || []).map((x) => x.toLowerCase().split("-")[0]).map((x) => (x === "tl" ? "fil" : x));
  return mine.includes("ja") ? "ja" : langs.find((l) => l.code === mine[0])?.code || "ja";
};
/** 画面の用意ができてから、一度だけ呼ぶ */
const start = () => {
  document.addEventListener("change", (e) => { if (!e.target.matches?.("[data-tongue]")) return; const c = e.target.value; try { localStorage.setItem(KEY, c); } catch {} set(c); });
  const c = first(); if (c !== "ja") set(c);
};
if (document.currentScript?.matches("[data-start]")) start(); // サーバー版。お試し版は、画面を組み立てたあとに自分で呼ぶ
return { start, set, t, get lang() { return now; } };
})();
