// スケッターだより。待っている間に、公式の新着・なんでも質問・数字を、番組のように順に流す
const TAYORI = (() => {
const h = (tag, p = {}, ...k) => { const e = Object.assign(document.createElement(tag), p); e.append(...k.filter(Boolean)); return e; };
const day = (s) => { const [, m, d] = String(s || "").split("-").map(Number); return m ? `${m}月${d}日` : ""; }, web = (u) => (/^https:\/\/(www\.sketter\.jp|note\.com|www\.instagram\.com)\//.test(u) ? u : "");
// 答えは https://www.sketter.jp/about にあるもの
const QUIZ = [["資格がなくても、お手伝いできる？", "できます。", "無資格でも、未経験でも、空き時間だけでも大丈夫です。"], ["お手伝いに、謝礼はあるの？", "あります。", "募集はどれも謝礼つき。気軽に参加できる、有償のボランティアです。"], ["どんなお手伝いがあるの？", "暮らしのまわりの、いろいろ。", "レク、話し相手、清掃、洗い物や配膳、調理などがあります。"]].map(([q, a, text]) => ({ kind: "quiz", q, a, text, url: "https://www.sketter.jp/about" }));
const ORDER = ["report", "note", "quiz", "report", "insta", "num", "report", "note", "quiz", "insta", "report", "note", "quiz", "report"], MOST = 10;
const line = (items) => { const by = {}; for (const i of [...items, ...QUIZ]) (by[i.kind] ||= []).push(i); const out = []; for (const k of ORDER) if (by[k]?.length && out.length < MOST) out.push(by[k].shift()); return out; };
const KICK = { report: "体験レポートが届きました", note: "公式noteの記事", insta: "公式Instagram", num: "いまのスケッター", quiz: "スケッターなんでも質問" }, GO = { report: "レポートを読む", note: "記事を読む", insta: "投稿を見る", num: "募集を見てみる", quiz: "くわしく見る" };
const text = (i) => {
  const c = (n, t, tag = "p") => t && h(tag, { className: n }, n === "quote" ? h("span", { textContent: t }) : t);
  if (i.kind === "report") return [c("name", i.place, "h3"), h("p", { className: "meta" }, ...[i.area, i.type, day(i.at)].filter(Boolean).map((x) => h("span", { textContent: x }))), c("quote", `「${i.title.replace(/[。\s]+$/, "")}」`), c("more", i.text)];
  if (i.kind === "num") return [h("h3", { className: "name" }, "体験レポート", h("b", { className: "count", textContent: i.reports.toLocaleString("ja-JP") }), "件"), c("more", `お手伝いの募集は、いま${i.events.toLocaleString("ja-JP")}件。全国の事業所で、だれかが手を貸しています。`)];
  if (i.kind === "quiz") return [c("name", i.q, "h3"), h("div", { className: "ans" }, c("quote", i.a), c("more", i.text))];
  return [c("name", i.title || "公式の投稿", "h3"), i.at && h("p", { className: "meta" }, h("span", { textContent: day(i.at) })), c("more", i.text)];
};
/** root に組み立てる。src は写真の名前を URL にする */
function build(root, data, src = (x) => x) {
  root.stop?.(); const items = line(data?.items || []), fresh = items.some((i) => i.kind !== "quiz"); let at = -1, art, held = false, tick;
  const bars = items.map(() => h("li", {}, h("i"))), one = (i) => {
    const pic = i.img && src(i.img), a = web(i.url) && h("a", { className: "go", href: i.url, target: "_blank", rel: "noopener" }, GO[i.kind], icon("open"));
    return h("article", { className: `prog ${i.kind}` }, h("div", { className: "art" }, pic ? h("img", { src: pic, alt: "", loading: "lazy" }) : h("canvas", { ariaHidden: "true" })), h("div", { className: "txt" }, h("p", { className: "kick", textContent: KICK[i.kind] }), ...text(i), a));
  }, progs = items.map(one), btn = (n, l, f) => { const b = h("button", { type: "button", className: "ico", ariaLabel: l, onclick: f }); b.append(icon(n)); return b; };
  const hold = (on) => { held = on; root.classList.toggle("held", on); pause.replaceChildren(icon(on ? "play" : "pause")); pause.ariaLabel = on ? "つづきを流す" : "止めて読む"; };
  const show = (n) => {
    at = (n + items.length) % items.length; clearInterval(tick); art?.stop(); art = null; progs.forEach((p, i) => p.classList.toggle("on", i === at)); bars.forEach((b, i) => (b.className = i < at ? "ok" : i === at ? "now" : ""));
    const p = progs[at], cv = p.querySelector("canvas"), n1 = p.querySelector(".count"); if (cv) art = TOWN.art(cv, items[at].kind);
    if (n1 && !PEN.calm.matches) { const end = items[at].reports, t0 = Date.now(), f = () => { const u = Math.min(1, (Date.now() - t0) / 1500); n1.textContent = Math.round(end * (1 - (1 - u) ** 3)).toLocaleString("ja-JP"); if (u === 1) clearInterval(tick); }; tick = setInterval(f, 40); f(); }
  };
  const go = (d) => show(at + d), pause = btn("pause", "止めて読む", () => hold(!held)), stage = h("div", { className: "progs" }, ...progs);
  root.replaceChildren(h("header", {}, h("div", {}, h("h2", { textContent: "スケッターだより" }), h("p", { textContent: fresh ? "公式の新着をお届け" : "待つ間に、ちょっとひと息" })), h("div", { className: "ctl" }, btn("back", "前へ", () => go(-1)), pause, btn("next", "次へ", () => go(1)))), h("ul", { className: "segs", ariaHidden: "true" }, ...bars), stage);
  bars.forEach((b) => (b.onanimationend = () => go(1)));
  let x0 = null; stage.onpointerdown = (e) => { x0 = e.clientX; }; stage.onpointerup = (e) => { if (x0 !== null && Math.abs(e.clientX - x0) > 44) go(e.clientX < x0 ? 1 : -1); x0 = null; }; // 指で横に送る
  const seen = new IntersectionObserver((e) => root.classList.toggle("away", !e[e.length - 1].isIntersecting), { threshold: .2 }); seen.observe(root);
  root.stop = () => { seen.disconnect(); clearInterval(tick); art?.stop(); }; root.hidden = false; show(0); return root;
}
return { build };
})();
