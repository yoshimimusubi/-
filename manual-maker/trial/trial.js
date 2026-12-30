{
const $ = (i) => document.getElementById(i), sleep = (ms) => new Promise((r) => setTimeout(r, ms)), clone = (x) => JSON.parse(JSON.stringify(x));
const el = (tag, p = {}, ...k) => { const e = Object.assign(document.createElement(tag), p); e.append(...k); return e; };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), svg = (n) => `<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const size = (b) => Math.max(1, Math.round(b / 1e6)) + "MB", mmss = (t) => `${Math.floor(t / 60)}分${String(Math.floor(t % 60)).padStart(2, "0")}秒`, blob = (id) => "/_blob/" + id;
const store = { get: (k) => { try { return localStorage.getItem(k) || ""; } catch { return ""; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
const NAMES = ["home", "work", "film", "new", "wait", "stop", "check", "manual"], MINUTES = 10, CREDIT = "VOICEVOX:冥鳴ひまり";
let db, assets, comments, studio, kids = {}, view = "home", at = "", run = 0;
let news = null; // スケッターだより
const got = { jobs: null, asks: null, results: null }; // 受付・頼みごと・できたもの。どれも 手順書の番号 → 中身
const cache = {}; // 確かめている途中の中身
let said = {}; // 外国語の訳。手順書の番号 → 言葉 → 訳（1つの長い文字にして保存する）

// --- 頼む。頼みごとを書いてから、Claude に知らせる ---
const WORDS = { make: "動画を送りました。手順書を作ってください。", answers: "質問に答えました。手順書に書き入れて、動画を作り直してください。", remake: "直した内容で、解説動画を作り直してください。", page: "手順書のページを作ってください。" };
const line = (id, kind) => `${WORDS[kind]}（お手伝いずかん・受付番号 ${id}）`;
const tell = async (id, kind) => {
  try {
    if (!comments || (await comments.canSendToClaude()) !== "available") return false;
    const text = line(id, kind), old = got.jobs?.[id]?.thread;
    let r;
    if (old) r = await comments.sendToClaude({ threadId: old, text }).catch((e) => { if (e.code !== "not_found" && e.code !== "reply_limit") throw e; });
    r ||= await comments.sendToClaude({ anchor: await comments.anchorFor(document.querySelector(".view:not([hidden]) h1")), text });
    if (r.threadId !== old) await db.doc("jobs/" + id).update({ thread: r.threadId });
    return true;
  } catch (e) { console.warn("tell", e?.code || e); return false; }
};
const want = async (id, kind) => {
  const n = Math.max(got.asks[id]?.n || 0, got.results[id]?.done || 0) + 1, doc = { n, kind, at: Date.now(), told: false };
  await db.doc("asks/" + id).set(doc).catch((e) => { throw new Error(says(e)); });
  got.asks = { ...got.asks, [id]: doc }; sent[id] = n; route();
  await again(id);
};
const sent = {}; // いま知らせている途中のもの
const again = async (id) => {
  const a = got.asks[id]; sent[id] = a.n; wait();
  const ok = await tell(id, a.kind);
  delete sent[id];
  if (ok) await db.doc("asks/" + id).update({ told: true }).catch(() => {});
  if (ok && got.asks[id].n === a.n) got.asks[id] = { ...got.asks[id], told: true };
  wait();
  return ok;
};
const says = (e) => ({ quota_or_state: "保存場所がいっぱいです。使わない手順書を削除してから、もう一度押してください。", quota_exceeded: "保存場所がいっぱいです。使わない手順書を削除してから、もう一度押してください。",
  rate_limited: "少し待ってから、もう一度押してください。", resource_exhausted: "少し待ってから、もう一度押してください。", upstream_auth: "ページを読み込みなおしてから、もう一度押してください。", unsupported_type: e?.message })[e?.code] || (e?.shown ? e.message : "うまく送れませんでした。電波のよい所で、もう一度押してください。");

// --- 状態 ---
const slim = matchMedia("(max-width:1023px)"); // 確認の画面を、1段ずつ見せる幅
const pending = (id) => { const a = got.asks[id]; return !!a && a.n > (got.results[id]?.done || 0); };
const state = (id) => {
  const j = got.jobs[id], r = got.results[id];
  if (pending(id)) return "making";
  if (j.state !== "sent") return uploading === id ? "sending" : "half";
  if (!got.asks[id]) return "ready2ask";
  if (!r?.draft) return "failed";
  return !r.url ? "check" : stale(id) ? "stale" : "live";
};
const look = (s) => JSON.stringify([s.photo, s.masks, s.start, s.end]);
const words = (d) => JSON.stringify([d.title, d.lead, d.scope, d.minutes, d.items, d.done_when, d.ask, d.staff_only, d.yomi, d.steps.map((s) => [s.id, s.title, s.text, s.caution, s.checks, look(s)])]);
const same = (a, b) => words(a.draft) === words(b.draft) && a.blur === b.blur && JSON.stringify(a.sound) === JSON.stringify(b.sound);
const open1 = (x) => Object.fromEntries(Object.entries(x || {}).map(([k, v]) => [k, JSON.parse(v)])), wordsOf = (d, w) => JSON.stringify(LANG.used(d, w));
const stale = (id) => { const r = got.results[id], S = cache[id]?.S; return !!r.url && !(same(S || r, r.pub) && wordsOf((S || r).draft, S ? S.words : open1(said[id])) === wordsOf(r.pub.draft, JSON.parse(r.pub.words || "{}"))); };

// --- 一覧 ---
const LABEL = { check: "確認待ち", making: "作成中", live: "ページあり", stale: "ページあり・直しあり", failed: "作れなかった", half: "送りかけ", sending: "送っています", ready2ask: "これから作る" };
const GROUP = { stale: "live", half: "failed", sending: "making", ready2ask: "check" }, TAG = { half: "failed", sending: "making", ready2ask: "check" };
const ready = () => !!(got.jobs && got.asks && got.results);
/** 棚に並べる、動画から作った手順書。まだ読めていないあいだは null */
const jobs = () => ready() ? Object.keys(got.jobs).map((id) => {
  const j = got.jobs[id], r = got.results[id], s = state(id), left = r?.draft ? r.draft.questions.filter((x) => !x.done).length : 0, first = r?.draft && r.files[r.media[r.draft.steps[0].id] + ".jpg"];
  const note = { check: left ? `質問${left}件` : "", stale: "", half: "" }[s] || "";
  return { id, at: j.created, title: r?.draft?.title || j.job || "新しい手順書", group: GROUP[s] || s, tag: TAG[s] || s, label: LABEL[s], note, url: r?.url || "", rev: r?.rev, draft: r?.draft || null, facility: j.facility, cover: first ? blob(first) : "", photo: photoOf(id) };
}) : null;
/** できあがりの写真の番号。写真やぼかしを直したあとは、動画を作り直すまで使わない（隠したい物が写っているかもしれない） */
const photoOf = (id) => (s) => { const r = got.results[id], was = r.draft.steps.find((x) => x.id === s.id); return (was && look(was) === look(s) && r.files[r.media[s.id] + ".jpg"]) || ""; };
const job = async (id) => { if (!got.results[id]?.draft) return null; const { S } = await load(id); return { id, draft: S.draft, facility: got.jobs[id].facility, photo: photoOf(id) }; };
// 棚を開いているあいだにできあがったら、知らせる
const last = {};
const news1 = () => { for (const id of Object.keys(got.jobs)) { const s = state(id); if (last[id] === "making" && s !== "making" && view === "home") { if (s === "failed") toast("手順書を作れませんでした"); else { studio.Stage.cheer(); toast(`「${got.results[id].draft.title}」ができあがりました`); } } last[id] = s; } };

// --- 送る ---
let uploading = null, keep = null; // keep は、途中で切れたときに続きから送るための控え
const newPage = () => {
  const v = $("v-new"); v.replaceChildren(...copyOf("new")); fold(v);
  const q = (s) => v.querySelector(s), msg = q("#msg"), drop = q("#drop"), files = q("#files");
  let picked = [], len = new Map(), stop, part = 0, walk; const cat = TOWN.cat(q("[data-cat]")); TOWN.start(v);
  q("#site").value = store.get("mm-site"); q("#ask").value = store.get("mm-ask");
  const paint = () => {
    drop.classList.toggle("has", picked.length > 0); q("#pick").textContent = picked.length ? "動画を足す" : "動画を選ぶ"; drop.querySelector(".pict").replaceChildren(icon(picked.length ? "plus" : "upload"));
    q("#picked").replaceChildren(...picked.map((f, n) => {
      const info = el("span", { textContent: size(f.size) }), pic = el("span", { className: "ph" }), m = el("video", { muted: true, preload: "metadata", playsInline: true }); pic.append(icon("video"));
      const done = () => { info.textContent = `${size(f.size)}・${mmss(len.get(f))}`; };
      m.onloadedmetadata = () => { if (isFinite(m.duration)) { len.set(f, m.duration); done(); } m.currentTime = Math.min(1, m.duration / 2 || 0); };
      m.onseeked = () => pic.replaceWith(m); m.src = URL.createObjectURL(f);
      if (len.has(f)) done();
      const x = el("button", { type: "button", className: "ico", ariaLabel: `${f.name}を外す`, onclick: () => { picked.splice(n, 1); paint(); } }); x.append(icon("x"));
      return el("li", {}, pic, el("div", {}, el("b", { textContent: f.name }), info), x);
    }));
    msg.textContent = "";
  };
  const add = (l) => { for (const f of l) if ((f.type.startsWith("video/") || /\.(mov|mp4|m4v|webm|3gp|mkv)$/i.test(f.name)) && !picked.some((p) => p.name === f.name && p.size === f.size)) picked.push(f); paint(); if (picked.length) cat.hi(); };
  files.onchange = () => { add(files.files); files.value = ""; };
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); }; drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); add(e.dataTransfer.files); };
  files.onfocus = () => drop.classList.add("focus"); files.onblur = () => drop.classList.remove("focus");
  const face = (on) => { q("#sending").hidden = !on; q("#arrived").hidden = true; v.querySelectorAll("fieldset").forEach((f) => (f.hidden = on)); if (on) { scrollTo(0, 0); walk ||= TOWN.carrier(q("#carry"), () => part); } };
  const pct = (p, what) => { part = p; q("#pct").textContent = Math.floor(p * 100) + "%"; q("#bar i").style.width = p * 100 + "%"; q("#what").textContent = what; };
  q("#stop").onclick = () => { stop.abort(); q("#stop").disabled = true; q("#what").textContent = "止めています…"; };
  q("#send").onsubmit = async (e) => {
    e.preventDefault();
    if (uploading) return;
    if (!picked.length) { msg.textContent = "先に動画を選んでください。"; drop.scrollIntoView({ block: "center" }); return; }
    if (picked.length > 10) { msg.textContent = "一度に送れる動画は10本までです。"; return; }
    const total = picked.reduce((a, f) => a + f.size, 0), key = picked.map((f) => f.name + f.size).join("|");
    store.set("mm-site", q("#site").value.trim()); store.set("mm-ask", q("#ask").value.trim());
    if (keep && keep.key !== key) { drop1(keep.id).catch(() => {}); keep = null; }
    const k = (keep ||= { id: Array.from(crypto.getRandomValues(new Uint8Array(8)), (b) => "abcdefghjkmnpqrstuvwxyz23456789"[b % 31]).join(""), key, parts: [] }), id = (uploading = k.id);
    stop = new AbortController(); q("#stop").disabled = false; face(true); pct(0, "動画を準備しています");
    const doc = () => ({ v: 1, state: "sending", created: k.created ||= Date.now(), job: q("#job").value.trim(), ask: q("#ask").value.trim(), facility: q("#site").value.trim(), thread: null, parts: k.parts.map(({ id, bytes, file }) => ({ id, bytes, file })) });
    try {
      const { cut, seconds } = await import("./shrink.js");
      let all = 0; for (const f of picked) { if (!len.has(f)) len.set(f, await seconds(f)); all += len.get(f); }
      if (all > MINUTES * 60 + 5) throw Object.assign(new Error(`動画が長すぎます（合計${mmss(all)}）。合計${MINUTES}分までにしてください。`), { shown: true });
      await db.doc("jobs/" + id).set(doc());
      let before = 0;
      for (const [i, f] of picked.entries()) {
        let n = 0;
        await cut(f, async (b) => {
          const m = n++;
          if (k.parts.some((p) => p.file === i && p.n === m && p.bytes === b.size)) return; // 前に届いている
          if (stop.signal.aborted) throw Object.assign(new Error("送るのをやめました。"), { shown: true });
          q("#what").textContent = "動画を送っています"; q("#bar").classList.add("busy");
          const put = () => assets.upload(b, { type: "video/mp4" }), r = await put().catch(async (e) => { if (e?.code !== "store_unavailable") throw e; await sleep(1500); return put(); });
          q("#bar").classList.remove("busy");
          k.parts.push({ id: r.id, bytes: b.size, file: i, n: m }); k.parts.sort((x, y) => x.file - y.file || x.n - y.n);
          await db.doc("jobs/" + id).set(doc());
        }, (p) => pct(((before + f.size * p) / total) * .98, "動画を準備しています"), stop.signal);
        before += f.size; pct((before / total) * .98, "動画を準備しています");
      }
      await db.doc("jobs/" + id).set({ ...doc(), state: "sent", seconds: Math.round(all) });
      pct(1, ""); uploading = keep = null;
      q("#sending").hidden = true; q("#arrived").hidden = false; TOWN.cheer(false); q("#start").focus({ preventScroll: true });
      q("#start").onclick = async () => { q("#start").disabled = true; try { location.hash = "j-" + id; await want(id, "make"); } catch (e) { location.hash = "new"; toast(e.message); } };
    } catch (err) {
      console.warn("send", err?.code || err);
      uploading = null; q("#bar").classList.remove("busy"); face(false); paint();
      msg.textContent = stop.signal.aborted ? "送るのをやめました。" : says(err);
      if (stop.signal.aborted) { drop1(id).catch(() => {}); keep = null; }
    }
  };
  paint();
};
addEventListener("beforeunload", (e) => uploading && e.preventDefault());

// --- 消す（動画も、できた写真も） ---
const drop1 = async (id) => {
  const j = got.jobs[id], r = got.results[id], all = [...(j?.parts || []).map((p) => p.id), ...Object.values(r?.files || {})];
  for (const a of new Set(all)) for (let t = 0; ; t++) { try { await assets.delete(a); break; } catch (e) { if (e?.code !== "rate_limited" || t > 4) { if (e?.code === "invalid_request") break; throw new Error(says(e)); } await sleep(2000); } }
  await studio.dropJob(id);
  for (const c of ["asks", "edits", "words", "results", "jobs"]) await db.doc(`${c}/${id}`).delete();
  delete cache[id]; delete said[id];
};
const remove = async (id) => { toast("消しています…"); await drop1(id); location.hash = "list"; toast("削除しました"); };

// --- 待つ ---
const STEPS = {
  answers: [["queued", "答えを受け取る", "直した文もいっしょに届きます"], ["drafting", "答えを文に書き入れる", "関係する所だけを直します"], ["rendering", "解説の動画を作り直す", "声と字幕も新しくします"]],
  remake: [["queued", "直した内容を受け取る", ""], ["rendering", "写真と動画を作り直す", "変わった所だけを作り直します"]],
  page: [["queued", "内容を受け取る", ""], ["rendering", "写真と動画をそろえる", "直した所があれば、ここで作り直します"], ["page", "手順書のページを作る", "はじめは、あなただけが見られます"]],
};
const TITLE = { make: "手順書を作っています", answers: "答えを書き入れています", remake: "動画を作り直しています", page: "手順書のページを作っています" };
let clock, road, told = null; // told は、できあがりを待っている手順書
const tayori = () => { const b = $("v-wait").querySelector("[data-tayori]"); if (b && news && b.dataset.at !== String(news.at)) { b.dataset.at = news.at; TAYORI.build(b, news, blob); } };
const wait = () => {
  if (view !== "wait") return;
  const v = $("v-wait"), id = at, a = got.asks[id], r = got.results[id];
  if (!a) return;
  if (v.dataset.k !== id + a.n) {
    v.querySelector("[data-tayori]")?.stop?.(); v.dataset.k = id + a.n; v.replaceChildren(...copyOf("wait")); road = TOWN.road(v.querySelector("[data-road]")); tayori();
    v.querySelector(".who").textContent = r?.draft?.title || got.jobs[id].job || "新しい手順書"; v.querySelector("h1").textContent = TITLE[a.kind];
    if (STEPS[a.kind]) v.querySelector(".stages").replaceChildren(...STEPS[a.kind].map(([s, b, t]) => { const l = el("li", {}, el("b", { textContent: b }), el("span", { textContent: t })); l.dataset.s = s; return l; }));
    v.querySelector("#long").textContent = a.kind === "make" ? "2分の動画で、10分ほどかかります。" : a.kind === "answers" ? "5分ほどかかります。" : "数分かかります。";
    v.querySelector("#phrase").textContent = line(id, a.kind);
    v.querySelector("#say").dataset.copy = line(id, a.kind);
    v.querySelector("#tellagain").onclick = async (e) => { const b = e.currentTarget; b.disabled = true; if (await again(id)) toast("知らせました"); else toast("この画面からは知らせられませんでした。チャットに貼り付けてください。"); b.disabled = false; };
  }
  const taken = r?.now === a.n, stage = taken ? r.stage : "queued", li = [...v.querySelectorAll(".stages li")], n = Math.max(0, li.findIndex((x) => x.dataset.s.split(" ").includes(stage)));
  li.forEach((x, i) => { const p = i === n && taken && r.p > 0 ? r.p : 0; x.className = i < n ? "ok" : i === n ? (p ? "now" : "now idle") : ""; x.style.setProperty("--p", p * 100 + "%"); if (i === n) x.setAttribute("aria-current", "step"); else x.removeAttribute("aria-current"); });
  told = id;
  const late = !taken && sent[id] !== a.n && (!a.told || Date.now() - a.at > 180000);
  v.querySelector("#nudge").hidden = !late; v.querySelector("#nudge h2").textContent = a.told ? "まだ始まっていないようです" : "あと1つ、知らせてください";
  v.querySelector("h1").textContent = late ? "まだ始まっていません" : TITLE[a.kind];
  v.querySelector(".tipline").hidden = late; road.set({ stage, n, go: !late });
  clearTimeout(clock); if (!taken) clock = setTimeout(wait, 10000);
};

// --- 確かめる ---
const CARE = /着替え|更衣|入浴|排泄|排せつ|トイレ(?:介助|誘導)|おむつ|オムツ|食事介助|移乗|車いす(?:介助|へ移)|服薬|投薬|お薬|血圧|体位/;
const NOT_NAME = "利用者 入居者 入所者 職員 皆 他 客 事業所 担当者 看護師 介護士 相談員 方 個人 スケッター スタッフ リーダー ヘルパー ボランティア ケアマネ ケアマネジャー 業者 家族 保護者 保育士 親御 母 父 兄 姉 息子 娘 奥 赤 あか ばあ じい".split(" ");
const warnings = (d) => {
  const out = [];
  d.steps.forEach((s, i) => { const w = CARE.exec([s.title, s.text, ...s.checks].join("。")); if (w) out.push(`手順${i + 1}に「${w[0]}」とあります。体に触れる介助や服薬に関わる仕事はお願いできません。`); });
  const w = CARE.exec(d.scope);
  if (w) out.push(`お願いする範囲に「${w[0]}」とあります。体に触れる介助や服薬に関わる仕事はお願いできません。`);
  const body = JSON.stringify({ ...d, questions: 0, cuts: 0, yomi: 0 }).replace(/お子(さん|様|さま|ちゃん)/g, ""), names = new Set();
  for (const m of body.matchAll(/([一-龥々]{1,4}|[ァ-ヶー]{2,8})(?:さん|様|さま|氏|ちゃん|くん(?![でだじな]))|([ぁ-ん]{2,4})ちゃん(?!と)/g)) if (!NOT_NAME.some((n) => (m[1] || m[2]).endsWith(n))) names.add(m[0]);
  [...names].sort().forEach((n) => out.push(`「${n}」は個人の名前ではありませんか。名前なら役割（職員など）に直してください。`));
  if (!d.ask.trim()) out.push("「困ったときに声をかける人」が空です。来た方がいちばん困るところなので、入れてください。");
  return out;
};
const text = (d, url) => [`# ${d.title}`, d.lead, "", ...(url ? [`動画と写真つきの手順書: ${url}`, ""] : []), `**お願いする範囲：** ${d.scope}`, ...(d.minutes ? [`**目安の時間：** 約${d.minutes}分`] : []), "", "## 使う物・置き場所", ...d.items.map((i) => `- ${i.name}${i.place ? `（${i.place}）` : ""}`), "", "## 手順",
  ...d.steps.flatMap((s, i) => [`${i + 1}. **${s.title}** ${s.text}${s.caution ? ` ※${s.caution}` : ""}`, ...s.checks.map((c) => `   - ✓ ${c}`)]), "", `**終わりの目安：** ${d.done_when}`, "", "## 職員が行うこと", ...d.staff_only.map((x) => `- ${x}`), "", `**困ったとき：** ${d.ask}`].join("\n");
// 届いた動画から、その瞬間の絵を取り出す
const film = {};
const grab = (id, t) => {
  const f = (film[id] ||= { last: Promise.resolve(), v: el("video", { muted: true, playsInline: true, preload: "auto", src: blob(got.results[id].files["video.mp4"]) }) });
  return (f.last = f.last.catch(() => {}).then(() => new Promise((ok, ng) => {
    const v = f.v, late = setTimeout(() => ng(new Error("late")), 15000);
    const draw = () => { clearTimeout(late); const c = el("canvas", { width: v.videoWidth, height: v.videoHeight }); c.getContext("2d").drawImage(v, 0, 0); ok(c); };
    v.onerror = () => { clearTimeout(late); ng(new Error("video")); };
    const seek = () => { v.onseeked = draw; v.currentTime = t + .001; };
    if (v.readyState) seek(); else { v.onloadedmetadata = seek; v.load(); }
  })));
};
const jpeg = async (c) => URL.createObjectURL(await new Promise((r) => c.toBlob(r, "image/jpeg", .85)));
const photo = async (id, s) => {
  const im = await grab(id, s.photo), c = el("canvas", { width: im.width, height: im.height }), x = c.getContext("2d"); x.drawImage(im, 0, 0);
  for (const m of s.masks) { const [a, b, w, h] = [m.x * c.width, m.y * c.height, m.w * c.width, m.h * c.height], t = el("canvas", { width: 4, height: 3 }); t.getContext("2d").drawImage(im, a, b, w, h, 0, 0, 4, 3); x.imageSmoothingEnabled = false; x.drawImage(t, 0, 0, 4, 3, a, b, w, h); }
  return jpeg(c);
};
const mediaOf = (id) => (name) => (name.startsWith("blob:") ? name.replace(/\.jpg$/, "") : got.results[id].files[name] ? blob(got.results[id].files[name]) : "");
const load = async (id) => {
  const r = got.results[id];
  if (cache[id]?.rev === r.rev) return cache[id];
  const e = (await db.doc("edits/" + id).get().catch(() => null))?.data?.(), mine = e && e.base === r.rev ? clone(e) : {}; said[id] ||= (await db.doc("words/" + id).get().catch(() => null))?.data?.() || {};
  const S = { ...clone({ draft: r.draft, media: r.media, digest: r.digest, made: r.made, video: r.video, blur: r.blur, sound: r.sound }), ...(mine.draft ? { draft: mine.draft, blur: mine.blur, sound: mine.sound } : {}), busy: false, videoDeleted: false, published: r.url ? 1 : null, url: r.url || "", words: open1(said[id]) };
  S.draft.steps.forEach((s) => (s.checks ||= [])); S.draft.staff_only ||= []; S.draft.yomi ||= [];
  const c = (cache[id] = { rev: r.rev, S, seen: Object.fromEntries(r.draft.steps.map((s) => [s.id, look(s)])) });
  S.changed = stale(id); await shots(id); return c;
};
const shots = async (id) => { // 選び直した写真を、この端末の中で仮に作る
  const { S, seen } = cache[id], r = got.results[id];
  for (const s of S.draft.steps) {
    if (seen[s.id] === look(s)) continue;
    seen[s.id] = look(s);
    const was = r.draft.steps.find((x) => x.id === s.id);
    const k = was && look(was) === look(s) ? r.media[s.id] : await photo(id, s).catch(() => S.media[s.id]);
    S.media = { ...S.media, [s.id]: k };
  }
};
// --- 外国語に訳す。決まりは words.js（サーバー版の app/words.py と同じ頼み方） ---
let sample; const ONCE = 40;
const WHY = { not_granted: "AI の使用が許可されなかったので、訳せませんでした。", rate_limited: "AI の利用回数の上限に近づいています。少し待ってから、もう一度押してください。", session_expired: "サインインが切れています。ページを開きなおしてください。" };
const ask = async (d, l, done) => {
  sample ||= await window.claude.use("sample"); if (!sample) throw new Error("この画面では訳せません。claude.ai で開きなおしてください。");
  done = { ...done }; const all = LANG.missing(d, done);
  for (let i = 0; i < all.length; i += ONCE) {
    const part = all.slice(i, i + ONCE);
    for (let t = 0; t < 2; t++) { // 抜けた行があれば、その行だけもう1度
      const rows = part.map((text, n) => ({ n: n + 1, text })).filter((r) => !done[r.text]); if (!rows.length) break;
      const texts = LANG.texts(d), p = `${LANG.rules.replace("{lang}", l.full)}\n\n# 返し方\nJSON だけを返す。形：{"rows":[{"n":1,"text":"訳"}]}\n\n${JSON.stringify({ "手順書の文": texts, done: texts.filter((x) => done[x]).map((x) => [x, done[x]]), rows })}`;
      const got = await sample.json(p, { cache: false }).catch((e) => { console.warn("words", e?.code || e); throw new Error(WHY[e?.code] || "うまく訳せませんでした。もう一度押してください。"); });
      for (const r of Array.isArray(got?.rows) ? got.rows : []) { const w = rows.find((x) => x.n === r?.n); if (w && typeof r.text === "string" && r.text.trim()) done[w.text] = r.text.trim().slice(0, 2000); }
    }
    if (part.some((x) => !done[x])) throw new Error(`${l.ja}に、うまく訳せませんでした。もう一度押してください。`);
  }
  return done;
};
const keepWords = async (id, code, map) => { // 1つの言葉だけを書きかえる
  const { S } = cache[id], row = map && Object.fromEntries(Object.entries(map).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v));
  S.words = { ...S.words }; if (row) S.words[code] = row; else delete S.words[code];
  said[id] = Object.fromEntries(Object.entries(S.words).map(([k, v]) => [k, JSON.stringify(v)]));
  await db.doc("words/" + id).set(said[id]).catch((e) => { throw new Error(says(e)); });
  return { words: S.words, changed: stale(id) };
};
/** 紙にしたときの、小さな見本 */
const mini = (id) => { const src = studio.paperOf(id), b = view === "check" && at === id && $("v-check").querySelector("#paper .a4"); if (b) { b.hidden = !src; if (src) b.firstChild.src = src; } };
const check = async (id) => {
  const mine = ++run, c = await load(id);
  if (mine !== run) return;
  const v = $("v-check"), { S } = c, r = got.results[id], was = v.dataset.k === id + "/" + r.rev && v.querySelector("#app")?.dataset.at; v.replaceChildren(...copyOf("check"));
  if (was) v.querySelector("#app").dataset.at = was; // 見え方や紙から戻ったら、さっきの段へ
  v.classList.toggle("tall", S.video.h > S.video.w);
  S.warnings = warnings(S.draft);
  // 「動画を作り直す」の案内は、広い画面では動画のすぐ下。せまい画面は1段ずつ見せるので、直し終わる所（文のあと・ページ作りの前）に置く
  const bar = v.querySelector("#redo"), redo = () => { bar.hidden = S.busy || same(S, r); if (slim.matches) v.querySelector("#publish").before(bar); else v.querySelector(".sound").before(bar); };
  const server = {
    status: async () => { redo(); return { status: "ready", media: S.media, made: S.made, digest: r.digest, busy: false, changed: stale(id) }; },
    save: async () => { await db.doc("edits/" + id).set({ base: r.rev, draft: clone(S.draft), blur: S.blur, sound: { ...S.sound } }).catch((e) => { throw new Error(e?.code === "revoked" ? "保存できません。ページを読み込みなおしてください。" : "保存できませんでした。もう一度直すと、保存しなおします。"); }); await shots(id); return { warnings: warnings(S.draft) }; },
    answers: () => want(id, "answers").then(() => new Promise(() => {})), publish: () => want(id, "page").then(() => new Promise(() => {})), remove: () => remove(id),
    translate: async (code) => keepWords(id, code, await ask(clone(S.draft), LANG.of(code), S.words[code])), reword: (code, map) => keepWords(id, code, map), unword: (code) => keepWords(id, code, null),
    text: async () => text(S.draft, S.url), media: mediaOf(id), frame: (t) => grab(id, t).then(jpeg), video: () => blob(r.files["video.mp4"]),
  };
  const flush = views.check(v, S, { server, preview: (code = "") => { tongue = code; location.hash = "m-" + id; } });
  v.querySelector("[data-back]").onclick = async () => { await flush().catch(() => {}); location.hash = "list"; };
  v.querySelector("#redo button").onclick = async (e) => { const b = e.currentTarget; b.disabled = true; try { await flush(); await want(id, "remake"); } catch (x) { toast(x.message); b.disabled = false; } };
  if (S.url) { const u = v.querySelector("#done .url"); u.href = u.textContent = S.url; v.querySelector("#done [data-copy]").dataset.copy = S.url; v.querySelector("#done img").src = r.qr; }
  const open = v.querySelector("#paper a"); open.href = "#d-job-" + id; mini(id); studio.home();
  open.onclick = async (e) => { e.preventDefault(); await flush().catch(() => {}); location.hash = "d-job-" + id; };
  v.dataset.k = id + "/" + r.rev; redo(); slim.onchange = redo;
  if (r.error) toast(r.error);
};

// --- 見え方。ひな形（app/templates/manual.html）と同じ中身にそろえる ---
let tongue = ""; // はじめに見せる言葉
const manual = async (id) => {
  const mine = ++run, { S } = await load(id);
  if (mine !== run) return;
  const d = S.draft, r = got.results[id], src = mediaOf(id), li = (xs, f) => xs.map(f).join(""), when = (x, h) => (x ? h : "");
  $("v-manual").classList.toggle("tall", S.video.h > S.video.w);
  $("v-manual").innerHTML = `<p class="draftbar"><a href="#j-${esc(id)}">${svg("back")}もどる</a><span>これは確認用の表示です。</span></p>
<nav class="langs" translate="no" hidden></nav>
<header class="hero" translate="no"><div class="in"><div class="lead"><img class="brand" src="sketter.png" alt="Sketter（スケッター）" width="771" height="161"><p class="who">${esc(got.jobs[id].facility)}</p><h1>${esc(d.title)}</h1><p>${esc(d.lead)}</p>
<ul class="facts">${when(d.minutes, `<li><b>約${esc(d.minutes)}分</b>目安の時間</li>`)}<li><b>${d.steps.length}つ</b>手順</li></ul></div>
<div class="film"><video src="${esc(src(r.digest))}" poster="${esc(src(r.digest.slice(0, -3) + "jpg"))}" controls playsinline preload="metadata" aria-label="お手伝いの解説動画"></video><p class="note"><span>音が出ます。音を消しても、文字で分かります。</span>${when(!same(S, r), `<br>${UI.t("直した内容は、この動画にはまだ入っていません。")}`)}</p></div></div></header>
<p class="calm" translate="no"><b>覚えてこなくて大丈夫です。</b> 当日は職員がご案内します。どんなお手伝いか、気軽にながめてください。</p>
<main class="in" translate="no"><section class="two"><div><h2>お願いすること</h2><p>${esc(d.scope)}</p></div>${when(d.items.length, `<div><h2>使う物</h2><ul class="things">${li(d.items, (i) => `<li><b>${esc(i.name)}</b>${when(i.place, `<span>${esc(i.place)}</span>`)}</li>`)}</ul></div>`)}</section>
<section><h2>手順</h2><ol class="steps">${li(d.steps, (s, i) => { const k = S.media[s.id], j = k ? src(k + ".jpg") : "", c = r.media[s.id]; return `<li><div class="pic">${c ? `<video src="${esc(src(c + ".mp4"))}" poster="${esc(j)}" muted loop playsinline preload="none"></video><button type="button" aria-label="${esc(s.title)}を動画で見る"><span>動きを見る</span></button>` : `<video poster="${esc(j)}" preload="none"></video>`}</div>
<div class="say"><span class="no">${i + 1}</span><h3>${esc(s.title)}</h3><p>${esc(s.text)}</p>${when(s.checks.length, `<div class="point"><b>チェックポイント</b><ul>${li(s.checks, (x) => `<li>${esc(x)}</li>`)}</ul></div>`)}${when(s.caution, `<p class="care"><b>気をつけること</b><span>${esc(s.caution)}</span></p>`)}</div></li>`; })}</ol></section>
<section class="ends">${when(d.done_when, `<div class="fin"><h2>ここまでできたら終わり</h2><p>${esc(d.done_when)}</p></div>`)}${when(d.ask, `<div class="help"><h2>困ったら、<span class="nb">手を止めて聞いてください</span></h2><p>${esc(d.ask)}</p></div>`)}${when(d.staff_only.length, `<div class="staff"><h2>職員にまかせること</h2><ul>${li(d.staff_only, (x) => `<li>${esc(x)}</li>`)}</ul></div>`)}</section>
<section class="about"><h2>スケッターは、<span class="nb">町の助けあいです</span></h2>${$("town").innerHTML}</section>
<footer><p>この手順書は、職員が撮った動画をもとに作り、職員が内容を確かめています。当日の説明と違うところがあれば、当日の説明にしたがってください。${when(S.made?.voice, `<br>解説動画の声　<span lang="ja">${CREDIT}</span>`)}</p></footer></main>`;
  TOWN.start($("v-manual"));
  LANG.mount($("v-manual"), { words: LANG.used(d, S.words), cues: r.cues, first: tongue || UI.lang, keep: (c) => { tongue = c; } });
  $("v-manual").querySelectorAll(".steps .pic").forEach((p) => {
    const v = p.querySelector("video"), b = p.querySelector("button");
    if (b) b.onclick = () => { if (v.paused) { $("v-manual").querySelectorAll("video").forEach((o) => o !== v && o.pause()); v.play().catch(() => {}); } else v.pause(); };
    v.onplay = () => p.classList.add("on"); v.onpause = () => p.classList.remove("on");
  });
};

// --- 作れなかった・送りかけ ---
const stopped = (id, s) => {
  const v = $("v-stop"), [h, p, b] = { failed: ["手順書を作れませんでした", got.results[id]?.error || "うまく作れませんでした。", "もう一度作る"], half: ["動画が最後まで届いていません", "お手数ですが、もう一度送ってください。", ""], ready2ask: ["動画は届いています", "ボタンを押すと、手順書を作りはじめます。", "手順書を作ってもらう"], sending: ["動画を送っています", "送っている画面にもどって、終わるまで待ってください。", ""] }[s];
  v.querySelector("h1").textContent = h; v.querySelector("[data-why]").textContent = p; v.querySelector(".pict").classList.toggle("bad", s !== "ready2ask" && s !== "sending");
  const g = v.querySelector("[data-again]"); g.hidden = !b; g.textContent = b; g.onclick = async () => { g.disabled = true; try { await want(id, "make"); } catch (e) { toast(e.message); } g.disabled = false; };
  v.querySelector("[data-del]").hidden = s === "sending"; v.querySelector("[data-del]").onclick = async (e) => { const x = e.currentTarget; x.disabled = true; try { await remove(id); } catch (y) { toast(y.message); } x.disabled = false; };
};

// --- 画面の切りかえ ---
const copyOf = (n) => [...kids[n].cloneNode(true).childNodes];
const DESK = ["home", "work", "film"]; // 棚・作業台・アニメ。studio.js が受けもつ
const show = (n, id = "") => {
  const moved = view !== n || at !== id, was = view; view = n; at = id;
  if (moved) { run++; document.querySelectorAll("video").forEach((v) => v.pause()); document.querySelectorAll("dialog[open]").forEach((d) => d.id !== "s-dlg" && d.close()); }
  if (was === "film" && n !== "film") studio.leaveMovie();
  if ((was === "work" || was === "film") && n !== "work" && n !== "film") studio.leaveDoc();
  NAMES.forEach((x) => ($("v-" + x).hidden = x !== n));
  const css = DESK.includes(n) ? "desk" : n === "manual" ? "guest" : "staff"; for (const c of ["desk", "guest", "staff"]) $("css-" + c).media = c === css ? "all" : "not all"; // 見た目の決まりは3つ。いつも1つだけを使う
  if (moved) { scrollTo(0, 0); if (n !== "manual") TOWN.tongue(); }
  return moved;
};
const route = () => {
  const h = location.hash.slice(1), k = h.slice(0, 2), id = h.slice(2);
  if (h === "film") { if (!studio.film) return studio.openMovie(); show("film"); return; }
  if ((k === "d-" || k === "g-") && studio.ready && (!id.startsWith("job-") || ready())) {
    if (studio.doc?.id === id && k === "g-") { if (!studio.film) return studio.openGuide(); show("film", id); return; }
    if (studio.doc?.id === id || (id.startsWith("job-") && got.jobs[id.slice(4)])) { show("work", id); studio.openId(id); return; }
    if (studio.openId(id)) return;
  }
  if (ready()) {
    if (h === "new") { if (show("new")) if (!uploading) newPage(); return; }
    if ((k === "j-" || k === "m-") && got.jobs[id]) {
      const s = state(id);
      if (s === "making") { show("wait", id); return wait(); }
      if (s === "failed" || s === "half" || s === "ready2ask" || s === "sending") { show("stop", id); return stopped(id, s); }
      if (told === id) { told = null; if (!got.results[id].error) { TOWN.cheer(); toast("できあがりました！"); } }
      if (k === "m-") { if (show("manual", id)) manual(id); return; }
      if (show("check", id) || $("v-check").dataset.k !== id + "/" + got.results[id].rev) check(id);
      return;
    }
  }
  show("home"); studio.home();
};

const boot = async () => {
  for (const n of ["new", "wait", "check"]) { kids[n] = $("v-" + n).cloneNode(true); $("v-" + n).replaceChildren(); }
  UI.start();
  const c = window.claude, host = { base: "studio/", get: store.get, set: store.set, trouble: "", view: () => view, jobs, job, go: (h) => { if (location.hash.slice(1) !== h) location.hash = h; route(); }, changed: () => studio && route(), drawn: (id) => mini(id) }, no = (t) => { host.trouble = t; studio.home(); };
  studio = STUDIO(host); show("home"); studio.begin();
  addEventListener("hashchange", route);
  if (!c?.use) return no("動画から作るには、このページを claude.ai で開いてください。");
  const late = setTimeout(() => no("つながりにくいようです。電波のよい所で、少し待ってください。"), 10000);
  [db, assets] = await Promise.all([c.use("db"), c.use("assets")]);
  if (!db || !assets) { clearTimeout(late); return no("動画から作れるのは、このページを作った人だけです。"); }
  db.collection("news").onSnapshot((s) => { const d = s.docs.find((x) => x.id === "now")?.data(); if (d || !s.metadata.fromCache) { news = d || { at: 0, items: [] }; tayori(); } }, () => { news ||= { at: 0, items: [] }; tayori(); });
  db.collection("words").onSnapshot((s) => { said = Object.fromEntries(s.docs.map((d) => [d.id, d.data()])); if (ready() && view === "home") studio.home(); }, () => {});
  c.use("comments").then((x) => { comments = x; });
  for (const n of Object.keys(got)) db.collection(n).onSnapshot((s) => {
    if (!got[n] && s.metadata.fromCache && s.empty) return; // まだ確かめられていない「空」は信じない
    got[n] = Object.fromEntries(s.docs.map((d) => [d.id, d.data()]));
    if (ready()) { clearTimeout(late); host.trouble = ""; news1(); route(); }
  }, (e) => { clearTimeout(late); console.warn(n, e?.code); if (got.jobs && view !== "home") toast("つながりが切れました。ページを読み込みなおしてください。"); else no("棚を読みこめませんでした。ページを開きなおしてください。"); });
};
boot();
}
