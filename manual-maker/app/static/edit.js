{
const $ = (i) => document.getElementById(i), base = $("app").dataset.base, S = JSON.parse($("data").textContent), D = S.draft;
// --- サーバーとのやりとり（見本のページでは、ここだけを差し替える） ---
const api = async (method, path, body) => {
  const r = await fetch(base + path, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "うまくいきませんでした。もう一度試してください。");
  return j;
};
const server = {
  status: () => api("GET", "/status"), save: () => api("PUT", `/draft?blur=${S.blur}&voice=${S.sound.voice}&bgm=${S.sound.bgm}`, D), answers: () => api("POST", "/answers"),
  translate: (code) => api("POST", "/words/" + code), reword: (code, map) => api("PUT", "/words/" + code, map), unword: (code) => api("DELETE", "/words/" + code),
  publish: (checks) => api("POST", "/publish", { checks }), unpublish: () => api("POST", "/unpublish"), remove: () => api("POST", "/delete"),
  text: () => fetch(base + "/text").then((r) => r.text()), media: (name) => `${base}/media/${name}`, frame: (t) => `${base}/frame?t=${t}&blur=${S.blur}`, video: () => base + "/video",
};
// --- ここまで ---
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const btn = (cls, ic, text, onclick, more = {}) => { const b = el("button", { type: "button", className: cls, onclick, ...more }); if (ic) b.append(icon(ic)); if (text) b.append(text); return b; };
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
const grow = (t) => { t.style.height = "auto"; if (t.scrollHeight) t.style.height = t.scrollHeight + 2 + "px"; };
const fit = () => document.querySelectorAll("textarea").forEach(grow);
addEventListener("resize", fit);
document.querySelectorAll("details").forEach((d) => d.addEventListener("toggle", fit));

// --- 自動保存 ---
let timer, saving = Promise.resolve(), dirty = false;
const say = (t) => ($("saved").textContent = t);
const flush = () => {
  clearTimeout(timer);
  if (!dirty) return saving;
  dirty = false; say("保存しています…");
  saving = saving.catch(() => {}).then(server.save).then((r) => { say("保存しました"); warn(r.warnings); poll(); }, (e) => { dirty = true; say(e.message); toast(e.message); throw e; });
  return saving;
};
const save = () => { dirty = true; say("入力中…"); clearTimeout(timer); timer = setTimeout(() => flush().catch(() => {}), 1000); };
addEventListener("beforeunload", (e) => dirty && e.preventDefault());

// 写真や動画の作り直しが終わるまで待って、画面の写真と動画を入れ替える
let polling = false;
const poll = async () => {
  if (polling) return;
  polling = true;
  try {
    for (;;) {
      const s = await server.status();
      if (s.status === "failed") return location.reload();
      Object.assign(S, { media: s.media, made: s.made, busy: s.busy, digest: s.digest, changed: s.changed });
      if (!s.busy) S.redo = false;
      thumbs(); state();
      if (!s.busy) break;
      await new Promise((r) => setTimeout(r, 1500));
    }
  } catch {} finally { polling = false; }
};

// --- 入力欄 ---
const field = (label, obj, key, { long, hint, num, ph } = {}) => {
  const id = "f" + Math.random().toString(36).slice(2, 8), i = el(long ? "textarea" : "input", { id, value: num ? obj[key] || "" : obj[key], placeholder: ph || "" });
  if (long) { i.rows = 1; i.addEventListener("input", () => grow(i)); }
  if (num) Object.assign(i, { type: "number", min: 0, max: 600, inputMode: "numeric" });
  i.oninput = () => { obj[key] = num ? Math.max(0, Math.min(600, parseInt(i.value) || 0)) : i.value; if (obj === D && key === "title") $("name").textContent = i.value || "名前のない手順書"; save(); };
  const l = el("label", { htmlFor: id, textContent: label });
  if (hint) l.append(el("small", { textContent: hint }));
  return el("div", { className: "field" + (num ? " num" : "") }, l, i);
};
// 1行ずつ足したり消したりする欄。cols は [項目, 名前, 例]。項目が空なら、文字だけの一覧
const line = (value, label, ph, set) => {
  const i = el("textarea", { rows: 1, value, ariaLabel: label, placeholder: ph || "" });
  i.onkeydown = (e) => { if (e.key === "Enter" && !e.isComposing) e.preventDefault(); };
  i.oninput = () => { set(i.value.replace(/\n+/g, " ")); grow(i); save(); };
  return i;
};
const rows = (label, list, cols, { hint, add, max = 20, cls = "", pre, at } = {}) => { // at は「足す」ボタンの置き場所。なければ、いちばん下
  const box = el("div", { className: "field " + cls }), lab = el("span", { className: "lab", textContent: label });
  const paint = (focus) => {
    box.hidden = !!at && !list.length;
    if (hint) lab.replaceChildren(label, el("small", { textContent: hint }));
    box.replaceChildren(...(label && !at ? [lab] : []), ...list.map((v, n) => el("div", { className: "rw" }, ...(pre ? [icon(pre)] : []),
      ...cols.map(([k, name, ph]) => line(k ? v[k] : v, `${label || name}${n + 1}${label && name ? " " + name : ""}`, ph, (x) => { if (k) list[n][k] = x; else list[n] = x; })),
      btn("ico", "x", "", () => { const [gone] = list.splice(n, 1); save(); paint(); toast("消しました", () => { list.splice(n, 0, gone); save(); paint(); }); }, { ariaLabel: `${n + 1}番めを消す` }))),
      );
    const more = list.length < max ? [btn("add2", "plus", add, () => { list.push(cols[0][0] ? Object.fromEntries(cols.map(([k]) => [k, ""])) : ""); paint(true); })] : [];
    at ? at.replaceChildren(...more) : box.append(...more);
    box.querySelectorAll("textarea").forEach(grow);
    if (focus) [...box.querySelectorAll(".rw")].at(-1).querySelector("textarea").focus();
  };
  paint();
  return box;
};

// --- 手順 ---
const thumbs = () => document.querySelectorAll("#steps > li").forEach((li) => {
  const k = S.media[li.dataset.id], img = li.querySelector("img"), src = k ? server.media(k + ".jpg") : "";
  if (src && img.getAttribute("src") !== src) img.src = src;
  li.classList.toggle("wait", !!(S.busy && S.redo));
});
const step = (s, n) => {
  s.checks ||= [];
  const li = el("li"), mv = (d) => { D.steps.splice(n + d, 0, D.steps.splice(n, 1)[0]); save(); draw(); document.querySelectorAll("#steps > li")[n + d].scrollIntoView({ block: "center" }); };
  li.dataset.id = s.id;
  const label = el("span"); label.append(...(S.videoDeleted ? ["動画の保存期間を過ぎました"] : [icon("crop"), "写真と動画を直す"]));
  const note = el("div", { className: "field ticks" }), plus = el("span"), plus2 = el("span"), text = el("textarea", { rows: 1, value: s.text, ariaLabel: `手順${n + 1}のやること`, placeholder: "やること" });
  text.oninput = () => { s.text = text.value; grow(text); save(); };
  const care = (open) => {
    const on = !!s.caution || open; note.hidden = !on;
    note.replaceChildren(...(on ? [el("div", { className: "rw care" }, icon("alert"), line(s.caution, `手順${n + 1}の注意`, "気をつけること", (x) => (s.caution = x)), btn("ico", "x", "", () => { const gone = s.caution; s.caution = ""; save(); care(); if (gone) toast("消しました", () => { s.caution = gone; save(); care(); }); }, { ariaLabel: `手順${n + 1}の注意を消す` }))] : []));
    plus2.replaceChildren(...(on ? [] : [btn("add2", "plus", "注意", () => { care(true); note.querySelector("textarea").focus(); }, { ariaLabel: "注意を足す" })]));
    note.querySelectorAll("textarea").forEach(grow);
  };
  care();
  const tools = el("div", { className: "tools" }, btn("ico", "up", "", () => mv(-1), { ariaLabel: `手順${n + 1}を上へ`, disabled: n === 0 }), btn("ico", "down", "", () => mv(1), { ariaLabel: `手順${n + 1}を下へ`, disabled: n === D.steps.length - 1 }),
      btn("ico", "trash", "", () => { D.steps.splice(n, 1); save(); draw(); toast(`手順${n + 1}を消しました`, () => { D.steps.splice(n, 0, s); save(); draw(); }); }, { ariaLabel: `手順${n + 1}を消す`, disabled: D.steps.length === 1 }));
  li.append(el("button", { className: "thumb", type: "button", ariaLabel: `手順${n + 1}の写真と動画を直す`, onclick: () => open(s), disabled: S.videoDeleted }, el("img", { alt: "" }), label),
    el("div", { className: "sh" }, el("span", { className: "no", textContent: n + 1 }), line(s.title, `手順${n + 1}の見出し`, "見出し", (x) => (s.title = x))),
    el("div", { className: "say" }, text, rows("チェックポイント", s.checks, [["", "", "例：しずくが落ちていない"]], { cls: "ticks", pre: "check", add: "チェック", max: 2, at: plus }), note),
    el("div", { className: "adds" }, el("div", {}, plus, plus2), tools));
  return li;
};
$("add").onclick = () => {
  const last = D.steps.at(-1), a = Math.min(last.end, Math.max(0, S.video.duration - 5));
  D.steps.push({ id: "n" + Date.now().toString(36).slice(-8), title: "新しい手順", text: "", caution: "", checks: [], start: a, end: Math.min(a + 5, S.video.duration), photo: a + 1, masks: [] });
  save(); draw(); document.querySelector("#steps > li:last-child").scrollIntoView({ block: "center" });
};
$("add").hidden = S.videoDeleted;

// --- 答えてほしいこと ---
const KIND = { missing: "足りない情報", privacy: "個人情報", not_allowed: "お願いできない仕事", unclear: "聞き取りにくい所" }, asks = (q) => q.kind === "missing" || q.kind === "unclear";
// まだ文に書き入れていない答え。先に「確認ずみ」にしても、書いてあれば拾う（app/draft.py の unread と同じ決まり）
const unread = (q) => !!q.answer.trim() && (q.used == null ? !q.done : q.answer.trim() !== q.used.trim());
const questions = () => {
  const left = D.questions.filter((q) => !q.done), wait = D.questions.some(unread);
  $("ask").classList.toggle("clear", !left.length && !wait);
  $("askp").replaceChildren(...(left.length ? [el("b", { className: "count", textContent: `あと${left.length}件` }), "　動画だけでは分からなかった点です。答えを書いてボタンを押すと、文に書き入れます。"] : [wait ? "書いた答えが、まだ文に入っていません。下のボタンを押すと、書き入れます。" : D.questions.length ? "すべて確認ずみです。" : "ありません。動画の説明だけで、手順書ができました。"]));
  $("answer").hidden = !wait && !left.some(asks);
  $("qs").replaceChildren(...D.questions.map((q) => {
    const row = el("div", { className: "q" + (q.done ? " done" : "") }, el("span", { className: "kind", textContent: KIND[q.kind] || "確認" }), el("p", { textContent: q.text }));
    if (asks(q) && (!q.done || unread(q))) { const i = el("input", { value: q.answer, ariaLabel: "答え：" + q.text, placeholder: "答え（分からなければ空欄のまま）" }); i.oninput = () => { q.answer = i.value; save(); }; row.append(i); }
    const c = el("input", { type: "checkbox", checked: q.done });
    c.onchange = () => { q.done = c.checked; save(); questions(); state(); };
    row.append(el("div", { className: "row" }, el("label", { className: "check" }, c, "確認ずみ"), ...(q.at >= 0 && !S.videoDeleted ? [btn("btn", "play", `${mmss(q.at)}を見る`, () => peek(q.at - 1), { ariaLabel: `送った動画の${mmss(q.at)}を見る` })] : [])));
    return row;
  }));
};
const peek = (t) => { const v = $("peekv"); if (!v.getAttribute("src")) v.src = server.video(); $("peek").showModal(); v.currentTime = Math.max(0, t); v.play().catch(() => {}); };
$("peek").addEventListener("close", () => $("peekv").pause());
$("answer").onclick = async () => {
  const b = $("answer"), m = $("amsg");
  if (!D.questions.some(unread)) { m.textContent = "先に、答えを1つ以上書いてください。"; return; }
  b.disabled = true; m.textContent = "書き入れています…（1分ほどかかります）";
  try {
    dirty = true; await flush();
    const r = await server.answers();
    Object.assign(D, r.draft); draw(); warn(r.warnings); poll();
    m.textContent = ""; toast("答えを文に書き入れました。「文と写真」で確かめてください。");
  } catch (e) { m.textContent = e.message; }
  b.disabled = false;
};

// --- 外国語。日本語の文を直すと、その文だけが「まだ訳していない文」になる ---
const working = new Map(), left = (code) => (S.words[code] ? LANG.missing(D, S.words[code]).length : 0), told = (r) => { S.words = r.words; S.changed = r.changed; };
const put = (code) => {
  if (!working.has(code)) { working.set(code, flush().then(() => server.translate(code)).then(told).finally(() => { working.delete(code); state(); })); state(); }
  return working.get(code);
};
let langsKey = "";
const tongues = () => {
  const rows = LANG.langs.map((l) => ({ l, on: working.has(l.code), has: !!S.words[l.code], n: left(l.code) })), key = JSON.stringify(rows.map((r) => [r.on, r.has, r.n]));
  if (key === langsKey) return; langsKey = key; // 変わっていないときは描きなおさない（押そうとしているボタンを動かさない）
  $("langs").replaceChildren(...rows.map(({ l, on, has, n }) => el("li", {}, el("div", {}, el("b", { textContent: l.ja }), el("span", { lang: l.tag, textContent: l.name }), el("small", { textContent: on ? "訳しています…（1分ほど）" : n ? `まだ訳していない文が${n}つ` : has ? "読めます" : "", className: on ? "now" : n ? "part" : "" })),
    el("p", { className: "acts" }, ...(has && !on ? [btn("small", "", "見る・直す", () => read(l), { ariaLabel: `${l.ja}の訳を見る・直す` })] : []),
      ...(!has || n ? [btn("small" + (l.code === "en" && !has ? " primary" : ""), "", has ? "続きを訳す" : "訳す", () => put(l.code).then(() => toast(`${l.ja}で読めるようになりました`), (e) => toast(e.message)), { ariaLabel: `${l.ja}に${has ? "続きを" : ""}訳す`, disabled: on })] : [])))));
};
let reading, fixed;
const read = (l) => {
  reading = l; fixed = { ...S.words[l.code] }; $("tt").textContent = `${l.ja}の訳`;
  $("trs").replaceChildren(...LANG.texts(D).map((x) => { const i = el("textarea", { rows: 1, value: fixed[x] || "", lang: l.tag, ariaLabel: `「${x}」の訳`, placeholder: "まだ訳していません" }); i.oninput = () => { fixed[x] = i.value; grow(i); }; return el("div", { className: "tr" }, el("p", { textContent: x }), i); }));
  $("tongue").showModal(); $("tongue").scrollTop = 0; $("trs").querySelectorAll("textarea").forEach(grow);
};
const keepWords = async (quiet) => { const l = reading; if (!l || JSON.stringify(fixed) === JSON.stringify(S.words[l.code])) return; told(await server.reword(l.code, fixed)); state(); if (!quiet) toast("訳を保存しました"); };
$("tongue").addEventListener("close", () => { keepWords().catch((e) => toast(e.message)).finally(() => (reading = null)); });
$("tsee").onclick = () => see(reading.code);
$("toff").onclick = () => { const l = reading; reading = null; $("tongue").close(); sure(`${l.ja}をやめますか？`, "この言葉の訳が消え、ページでも選べなくなります。もう一度訳すこともできます。", "やめる", async () => { told(await server.unword(l.code)); state(); }); };

// --- 写真と動画を直す画面 ---
let cur, before, shotT;
const PART = ["start", "end", "photo", "masks"];
const look = () => {
  $("pht").textContent = mmss(cur.photo); $("cs").textContent = mmss(cur.start); $("ce").textContent = mmss(cur.end); $("clear").hidden = !cur.masks.length;
  $("boxes").replaceChildren(...cur.masks.map((m, n) => el("button", { type: "button", ariaLabel: "このぼかしを消す", style: `left:${m.x * 100}%;top:${m.y * 100}%;width:${m.w * 100}%;height:${m.h * 100}%`, onclick: () => { cur.masks.splice(n, 1); look(); } })));
};
const st0 = document.querySelector(".stage"); st0.style.setProperty("--ar", `${S.video.w}/${S.video.h}`); $("shot").onload = $("shot").onerror = () => st0.classList.remove("load");
const shot = () => { clearTimeout(shotT); st0.classList.add("load"); shotT = setTimeout(() => { $("shot").src = server.frame(cur.photo); }, 150); };
const open = (s) => {
  before = s; cur = { ...s, masks: s.masks.map((m) => ({ ...m })) };
  const r = $("ph"); r.min = Math.max(0, Math.floor(s.start - 10)); r.max = Math.min(S.video.duration - .3, s.end + 10); r.value = s.photo;
  if (!$("src").getAttribute("src")) $("src").src = server.video();
  $("shot").removeAttribute("src"); shot(); look(); $("dlg").showModal(); $("dlg").scrollTop = 0;
};
$("ph").oninput = () => { cur.photo = +$("ph").value; look(); shot(); };
document.querySelectorAll("[data-n]").forEach((b) => (b.onclick = () => {
  const [k, d] = b.dataset.n.split(","), v = Math.round((cur[k] + +d) * 10) / 10;
  if (k === "start" && v >= 0 && cur.end - v >= 2 && cur.end - v <= 30) cur.start = v;
  if (k === "end" && v <= S.video.duration && v - cur.start >= 2 && v - cur.start <= 30) cur.end = v;
  look();
}));
$("play").onclick = () => { const v = $("src"); v.currentTime = cur.start; v.play(); };
$("src").ontimeupdate = () => { const v = $("src"); if (!v.paused && cur && v.currentTime >= cur.end && v.currentTime < cur.end + .6) v.pause(); };
$("clear").onclick = () => { cur.masks = []; look(); };
$("fix").onclick = () => {
  const s = before, pick = (o) => JSON.stringify(PART.map((k) => o[k]));
  if (pick(cur) !== pick(s)) { PART.forEach((k) => (s[k] = cur[k])); S.busy = S.redo = true; thumbs(); state(); save(); flush().catch(() => {}); }
  $("dlg").close();
};
$("dlg").addEventListener("close", () => $("src").pause());
{
  const st = document.querySelector(".stage"); let from, ghost;
  const pt = (e) => { const r = st.getBoundingClientRect(); return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))]; };
  const box = ([a, b], [c, d]) => ({ x: Math.min(a, c), y: Math.min(b, d), w: Math.abs(a - c), h: Math.abs(b - d) });
  st.onpointerdown = (e) => { if (e.target.closest("#boxes button")) return; from = pt(e); st.setPointerCapture(e.pointerId); ghost = el("i"); st.append(ghost); };
  st.onpointermove = (e) => { if (!from) return; const m = box(from, pt(e)); ghost.style.cssText = `left:${m.x * 100}%;top:${m.y * 100}%;width:${m.w * 100}%;height:${m.h * 100}%`; };
  st.onpointerup = (e) => { if (!from) return; const m = box(from, pt(e)); from = null; ghost.remove(); if (m.w > .01 && m.h > .01 && cur.masks.length < 12) { cur.masks.push(m); look(); } };
  st.onpointercancel = () => { from = null; ghost?.remove(); };
}

// --- 公開と、画面全体の状態 ---
// 広い画面では、左に動画、右に続きを並べる。せまい画面では、4つの段を1つずつ見せる
const pcs = [...document.querySelectorAll(".pc")], app = $("app"), slim = matchMedia("(max-width:1023px)");
app.dataset.at ||= S.published && !S.changed ? "publish" : "film"; // 公開ずみなら、リンクのある所から
const go = (id) => {
  if (!slim.matches) return (id === "film" ? app : $(id)).scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  app.dataset.at = id; if (id !== "film") $("movie").pause();
  fit(); state(); where();
  const top = app.getBoundingClientRect().top + scrollY; if (scrollY > top) scrollTo(0, top);
};
const warn = (w) => { const p = el("p"); p.append(icon("alert"), "公開の前に、もう一度見てください"); $("warn").replaceChildren(...(w.length ? [p, el("ul", {}, ...w.map((x) => el("li", { textContent: x })))] : [])); };
const seen = "mm-seen" + base; let played = false;
try { played = localStorage.getItem(seen) === "1"; } catch {}
const state = () => {
  const left = D.questions.filter((q) => !q.done).length, live = !!S.published, stale = live && S.changed, v = $("movie");
  // 動画
  if (S.digest && v.dataset.d !== S.digest && !S.busy) { v.dataset.d = S.digest; v.poster = server.media(S.digest.slice(0, -3) + "jpg"); v.src = server.media(S.digest); }
  $("box").classList.toggle("busy", !!S.busy); if (S.busy) v.pause();
  $("novoice").hidden = !(S.sound.voice && S.made && !S.made.voice && !S.busy);
  // 札
  const t = $("tag"), k = live ? (stale ? "stale" : "live") : "check"; t.className = "tag " + k; t.textContent = { live: "公開中", stale: "公開中・直しあり", check: "確認待ち" }[k];
  // 公開の欄
  const ok = pcs.every((c) => c.checked), up = live && !stale;
  $("checks").hidden = $("pub").hidden = up; $("done").hidden = !live;
  $("pub").disabled = !ok || !!S.busy; $("pub").textContent = S.busy ? "動画を作り直しています…" : live ? "直した内容で公開しなおす" : "公開する";
  tongues();
  // 流れ
  const fin = { film: played || up, ask: !left, text: pcs[0].checked || up, publish: up }, now = Object.keys(fin).find((x) => !fin[x]);
  document.querySelectorAll("[data-go]").forEach((b) => { const id = b.dataset.go; b.className = fin[id] ? "ok" : id === now ? "now" : ""; const m = b.querySelector("small"); if (m) m.textContent = left ? `あと${left}件` : D.questions.length ? "すべて確認ずみ" : "ありません"; });
  const nx = $("next"), here = app.dataset.at, ask = ["help", `質問に答える（${left}）`, () => go("ask")], out = ["send", live ? "公開しなおす" : "公開へ進む", () => go("publish")], read = ["text", "文と写真へ進む", () => go("text")];
  const [ic, text, fn] = up ? ["link", "リンクをコピー", () => copy(S.url, "リンクをコピーしました")] : slim.matches ? { film: left ? ask : read, ask: read }[here] || out : left ? ask : out;
  nx.hidden = !up && slim.matches && here === "publish"; nx.replaceChildren(icon(ic), text); nx.onclick = fn;
};
$("movie").addEventListener("play", () => { if (!played) { played = true; try { localStorage.setItem(seen, "1"); } catch {} state(); } });
document.querySelectorAll("[data-go]").forEach((b) => (b.onclick = () => go(b.dataset.go)));
const PLACE = ["film", "ask", "text", "publish"];
const where = () => { // いま見ている所。広い画面では、いちばん下まで来たら最後の段
  const end = scrollY + innerHeight >= document.documentElement.scrollHeight - 80, at = slim.matches ? app.dataset.at : end ? "publish" : PLACE.filter((id) => $(id).getBoundingClientRect().top < innerHeight * .35).at(-1) || "film";
  document.querySelectorAll("[data-go]").forEach((b) => (b.dataset.go === at ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current")));
};
addEventListener("scroll", where, { passive: true }); where(); slim.addEventListener("change", () => { fit(); state(); where(); });
pcs.forEach((c) => (c.onchange = state));
$("pub").onclick = async () => {
  const b = $("pub"); b.disabled = true;
  try {
    await flush();
    const late = LANG.langs.filter((l) => left(l.code)); // 直した文が、訳に入っていないまま出さない
    if (late.length) { $("pmsg").textContent = "直した文を訳しています…（1分ほど）"; await Promise.all(late.map((l) => put(l.code))); }
    await server.publish(pcs.map((c) => c.checked)); S.published = 1; S.changed = false; $("pmsg").textContent = ""; toast("公開しました。リンクを渡せば、だれでも見られます。");
  } catch (e) { $("pmsg").textContent = e.message; }
  state();
};
let doit;
const sure = (title, text, yes, fn) => { $("st").textContent = title; $("sp").textContent = text; $("yes").textContent = yes; doit = fn; $("sure").showModal(); };
$("yes").onclick = async () => { $("sure").close(); try { await doit(); } catch (e) { toast(e.message); } };
$("unpub").onclick = () => sure("公開をやめますか？", "渡したリンクを開いても、見られなくなります。手順書は残るので、あとで公開しなおせます。", "公開をやめる", async () => { await server.unpublish(); S.published = null; pcs.forEach((c) => (c.checked = false)); state(); toast("公開をやめました"); });
$("del").onclick = () => sure("この手順書を削除しますか？", "動画も、写真も、文もすべて消えます。元にはもどせません。", "削除する", async () => { dirty = false; await server.remove(); location.href = base.split("/manuals")[0]; });
document.querySelectorAll("dialog").forEach((d) => { d.querySelectorAll("[data-close]").forEach((b) => (b.onclick = () => d.close())); d.addEventListener("click", (e) => { if (e.target === d && d.id !== "dlg") d.close(); }); });
$("copytext").onclick = async () => { await flush().catch(() => {}); copy(await server.text(), "文章をコピーしました。Notion に貼り付けられます。"); };
const see = async (code) => { const w = window.open("", "_blank"); await keepWords(true).catch(() => {}); await flush().catch(() => {}); w.location = `${$("preview").href}?lang=${code}`; };
$("preview").onclick = async (e) => { if (dirty) { e.preventDefault(); const w = window.open("", "_blank"); await flush().catch(() => {}); w.location = $("preview").href; } };
$("blur").checked = S.blur;
$("blur").onchange = () => { S.blur = $("blur").checked; S.busy = S.redo = true; thumbs(); state(); save(); };
for (const k of ["voice", "bgm"]) { $(k).checked = S.sound[k]; $(k).onchange = () => { S.sound[k] = $(k).checked; S.busy = true; state(); save(); }; }

const draw = () => {
  D.staff_only ||= []; D.yomi ||= [];
  questions(); $("name").textContent = D.title || "名前のない手順書";
  $("head").replaceChildren(field("仕事の名前", D, "title"), field("目安の時間（分）", D, "minutes", { num: true, ph: "空欄でもよい" }), field("ひとこと", D, "lead", { long: true }), field("お願いすること", D, "scope", { long: true }), rows("使う物と置き場所", D.items, [["name", "使う物", "使う物"], ["place", "置き場所", "置き場所"]], { cls: "c2", add: "使う物を足す" }));
  $("steps").replaceChildren(...D.steps.map(step));
  $("foot").replaceChildren(field("終わりの目安と、報告する人", D, "done_when", { long: true }), field("困ったときに声をかける人・場所", D, "ask", { long: true }), rows("職員にまかせること", D.staff_only, [["", "", "例：利用者さんの体に触れる介助"]], { hint: "来た方がしないこと", add: "職員にまかせることを足す" }));
  $("yomi").replaceChildren(rows("", D.yomi, [["word", "言葉", "言葉　例：柄"], ["read", "読み方", "読み方　例：がら"]], { cls: "c2", add: "読み方を足す", max: 40 }));
  $("cutbox").hidden = !D.cuts.length; $("cuts").replaceChildren(...D.cuts.map((c) => el("li", {}, el("span", { textContent: mmss(c.at) }), el("span", { textContent: c.what }))));
  thumbs(); state(); fit();
};
draw(); warn(S.warnings); poll(); document.fonts?.ready.then(fit);
}
