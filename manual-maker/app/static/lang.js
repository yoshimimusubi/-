// 来る方の手順書を、ほかの言葉に切り替える。画面の中の日本語の文を、対になる訳に置きかえるだけなので、日本語のページの作りは変えなくてよい
// 決まった文の訳は words.js、手順書の文の訳は、手順書ごとに渡される words（言葉 → 日本語の文 → 訳）
const LANG = (() => {
const { langs, labels } = WORDS, at = Object.fromEntries(langs.map((l, i) => [l.code, i])), of = (code) => langs[at[code]];
/** 来る方が読む文の全部（app/words.py の texts と同じ） */
const texts = (d) => [...new Set([d.title, d.lead, d.scope, ...d.items.flatMap((i) => [i.name, i.place]), ...d.steps.flatMap((s) => [s.title, s.text, s.caution, ...(s.checks || [])]), d.done_when, d.ask, ...(d.staff_only || [])].map((x) => (x || "").trim()).filter(Boolean))];
const missing = (d, done = {}) => texts(d).filter((x) => !done[x]?.trim());
/** いまの文に使われている訳だけ */
const used = (d, words) => Object.fromEntries(langs.filter((l) => words?.[l.code]).map((l) => [l.code, Object.fromEntries(texts(d).filter((x) => words[l.code][x]?.trim()).map((x) => [x, words[l.code][x]]))]));
const label = (code, s) => labels[s]?.[at[code]];

const mount = (root, { words, cues, first = "", keep } = {}) => {
  root.lang = "ja";
  const nav = root.querySelector(".langs"), film = root.querySelector(".film video"), have = langs.filter((l) => Object.keys(words?.[l.code] || {}).length);
  if (!nav || !have.length) return;
  let now = "ja", back = [], track, cap;
  const tr = (s) => { // 数字の入る文は {n}、動画のボタンの名前は {t} の形で引く
    const w = words[now]?.[s] || label(now, s); if (w) return w;
    const n = s.match(/^(約?)(\d+)(分|つ)$/); if (n) return label(now, `${n[1]}{n}${n[3]}`)?.replace("{n}", n[2]);
    const m = s.match(/^(.+)を動画で見る$/s); return m && words[now]?.[m[1].trim()] ? label(now, "{t}を動画で見る").replace("{t}", () => words[now][m[1].trim()]) : "";
  };
  const turn = (n) => {
    if (n.nodeType === 3) { const s = n.data.trim(), t = s && tr(s), was = n.data; if (t) { back.push(() => (n.data = was)); n.data = was.replace(s, () => t); } return; }
    if (n.nodeType !== 1 || n.matches(".langs,.who,.cap,.draftbar,svg,script,canvas,[lang=ja]")) return;
    const a = n.getAttribute("aria-label"), l = a && tr(a.trim()); if (l) { back.push(() => n.setAttribute("aria-label", a)); n.setAttribute("aria-label", l); }
    if (n.firstElementChild?.matches(".nb") && n.childElementCount === 1) { const t = tr(n.textContent.trim()), was = [...n.childNodes]; if (t) { back.push(() => n.replaceChildren(...was)); n.replaceChildren(t); return; } } // 折り返しのために分けてある見出し
    [...n.childNodes].forEach(turn);
  };
  // 動画の下に出す字幕。画面いっぱいにしたときは、動画の上に出す
  const lines = (c) => (c.k === "join" ? [`${tr(c.t[0])}${now === "zh" ? "：" : ": "}${c.t.slice(1).map((x) => tr(x) || x).join(now === "zh" ? "、" : ", ")}`] : c.t.map((x, i) => (c.k !== "list" || !i ? "" : c.w && i === c.t.length - 1 ? tr("気をつけること") + (now === "zh" ? "：" : ": ") : "・") + (tr(x) || x)));
  const split = (c) => { // 1 つの手順の文は、日本語を読み上げる時刻に合わせて、1 文ずつ見せる
    const all = lines(c), t0 = c.at || [c.a]; if (t0.length < 2 || all.length > 1) return [{ a: c.a, b: c.b, s: all }];
    const s = all[0].match(/[^.!?။।。！？]+[.!?။।。！？]*["”’」』）)]*\s*/g)?.map((x) => x.trim()).filter(Boolean) || all;
    if (s.length !== t0.length) return [{ a: c.a, b: c.b, s: all }];
    return s.map((x, i) => ({ a: i ? t0[i] : c.a, b: t0[i + 1] ?? c.b, s: [x] }));
  };
  const show = (c, x) => { cap.hidden = false; cap.replaceChildren(...(c.h ? [Object.assign(document.createElement("b"), { textContent: `${c.h[0]}  ${tr(c.h[1]) || c.h[1]}` })] : []), ...x.s.map((s) => Object.assign(document.createElement("span"), { textContent: s }))); };
  const subs = () => {
    if (!film || !cues?.length) return;
    if (!cap) { cap = Object.assign(document.createElement("p"), { className: "cap" }); film.after(cap); track = film.addTextTrack("subtitles", "", "en"); const full = () => { if (now !== "ja") track.mode = document.fullscreenElement === film || film.webkitDisplayingFullscreen ? "showing" : "hidden"; }; for (const e of ["fullscreenchange", "webkitbeginfullscreen", "webkitendfullscreen"]) film.addEventListener(e, full); addEventListener("resize", size); }
    for (const c of [...(track.cues || [])]) track.removeCue(c);
    cap.hidden = true; cap.style.minHeight = ""; cap.list = null; track.mode = now === "ja" ? "disabled" : "hidden"; if (now === "ja") return;
    cap.list = cues.flatMap((c) => split(c).map((x) => [c, x]));
    for (const [c, x] of cap.list) { const v = new VTTCue(x.a, Math.max(x.a + .1, x.b - .02), (c.h ? `${c.h[0]} ${tr(c.h[1]) || c.h[1]}\n` : "") + x.s.join("\n")); v.onenter = () => { const first = cap.hidden; show(c, x); if (first) size(); }; track.addCue(v); }
    const t = film.currentTime, on = t > 0 && cap.list.find(([, x]) => t >= x.a && t < x.b); if (on) { show(...on); size(); } // 再生するまでは出さない
  };
  const size = () => { // いちばん長い字幕の高さを空けておき、再生中に下の文が動かないようにする
    if (!cap?.list || cap.hidden) return; const was = [...cap.childNodes]; cap.style.minHeight = ""; let h = 0; for (const x of cap.list) { show(...x); h = Math.max(h, cap.offsetHeight); } cap.style.minHeight = h + "px"; cap.replaceChildren(...was);
  };
  const go = (code) => {
    back.reverse().forEach((f) => f()); back = []; now = code; const l = of(code), tag = l?.tag || "ja"; root.lang = tag; if (root === document.body) document.documentElement.lang = tag;
    if (l) {
      if (l.font && !document.getElementById("font-" + code)) document.head.append(Object.assign(document.createElement("link"), { id: "font-" + code, rel: "stylesheet", href: `https://fonts.googleapis.com/css2?family=${l.font}&display=swap`, onload: () => document.fonts.ready.then(size) }));
      // 現場で耳にする言葉と結びつくよう、手順の名前と物の名前は、日本語も小さく残す
      const both = [...root.querySelectorAll(".steps h3,.things b")].map((e) => [e, e.textContent.trim()]);
      const title = document.title, t = root === document.body && tr(title.split("｜")[0]); if (t) { back.push(() => (document.title = title)); document.title = title.replace(title.split("｜")[0], () => t); }
      turn(root);
      for (const [e, ja] of both) if (words[code][ja]) { const s = Object.assign(document.createElement("small"), { className: "ja", lang: "ja", textContent: ja }); e.append(s); back.push(() => s.remove()); }
      const f = root.querySelector("footer p"); if (f) { const s = Object.assign(document.createElement("span"), { textContent: tr("この訳は AI が作りました。分からないところは、職員に聞いてください。") }), br = document.createElement("br"); f.prepend(s, br); back.push(() => { s.remove(); br.remove(); }); }
    }
    if (typeof TOWN !== "undefined") TOWN.tongue((s) => (l && label(code, s)) || s);
    nav.setAttribute("aria-label", l ? label(code, "言葉を選ぶ") : "言葉を選ぶ"); nav.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === code)); subs();
  };
  nav.replaceChildren(...[{ code: "ja", tag: "ja", name: "日本語" }, ...have].map((l) => { const b = Object.assign(document.createElement("button"), { type: "button", textContent: l.name, lang: l.tag, onclick: () => { go(l.code); keep?.(l.code); } }); b.dataset.lang = l.code; return b; }));
  nav.hidden = false; go(have.some((l) => l.code === first) ? first : "ja");
};
/** はじめに見せる言葉。リンクの ?lang=、前に選んだ言葉、端末の言葉の順。職員が確かめる表示（plain）では、リンクの指定だけを見る */
const guess = (words, plain) => {
  const has = (c) => c === "ja" || Object.keys(words?.[c] || {}).length > 0; let was = ""; try { was = localStorage.getItem("mm-lang") || ""; } catch {}
  const want = [new URLSearchParams(location.search).get("lang"), ...(plain ? [] : [was]), ...((!plain && navigator.languages) || []).map((x) => x.toLowerCase().split("-")[0]).map((x) => (x === "tl" ? "fil" : x))];
  return want.find((c) => c && has(c)) || "ja";
};
return { langs, rules: WORDS.rules, of, texts, missing, used, mount, guess, keep: (c) => { try { localStorage.setItem("mm-lang", c); } catch {} } };
})();
