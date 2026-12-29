{
const $ = (i) => document.getElementById(i), base = $("app").dataset.base, S = JSON.parse($("data").textContent), D = S.draft;
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
const api = async (method, path, body) => {
  const r = await fetch(base + path, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : "うまくいきませんでした。もう一度試してください。");
  return j;
};

// --- 自動保存 ---
let timer, saving = Promise.resolve(), dirty = false;
const flush = () => {
  clearTimeout(timer);
  if (!dirty) return saving;
  dirty = false;
  $("saved").textContent = "保存しています…";
  saving = saving.catch(() => {}).then(() => api("PUT", `/draft?blur=${S.blur}&voice=${S.sound.voice}&bgm=${S.sound.bgm}`, D)).then((r) => { $("saved").textContent = "保存しました"; warn(r.warnings); poll(); },
    (e) => { dirty = true; $("saved").textContent = e.message; throw e; });
  return saving;
};
const save = () => { dirty = true; $("saved").textContent = ""; clearTimeout(timer); timer = setTimeout(() => flush().catch(() => {}), 1000); };
addEventListener("beforeunload", (e) => dirty && e.preventDefault());

// 写真や動画の作り直しが終わるまで待って、画面の写真を入れ替える
let polling = false;
const poll = async () => {
  if (polling) return;
  polling = true;
  try {
    for (;;) {
      const s = await api("GET", "/status");
      if (s.status === "failed") return location.reload();
      S.media = s.media; S.made = s.made; S.busy = s.busy; if (!s.busy) S.redo = false; thumbs(); state();
      if (!s.busy) break;
      await new Promise((r) => setTimeout(r, 1500));
    }
  } catch {} finally { polling = false; }
};

// --- 入力欄 ---
const field = (label, obj, key, { rows, hint, num } = {}) => {
  const id = "f" + Math.random().toString(36).slice(2, 8);
  const i = el(rows ? "textarea" : "input", { id, value: num ? obj[key] || "" : obj[key] });
  if (rows) i.rows = rows;
  if (num) { i.type = "number"; i.min = 0; i.max = 600; i.inputMode = "numeric"; }
  i.oninput = () => { obj[key] = num ? Math.max(0, Math.min(600, parseInt(i.value) || 0)) : i.value; save(); };
  const l = el("label", { htmlFor: id, textContent: label });
  if (hint) l.append(el("small", { textContent: hint }));
  return el("div", { className: "field" + (num ? " num" : "") }, l, i);
};
const items = () => {
  const box = el("div", { className: "field" }, el("span", { className: "lab", textContent: "使う物と置き場所" }));
  D.items.forEach((it, n) => {
    const a = el("input", { value: it.name, ariaLabel: "使う物", placeholder: "使う物" }), b = el("input", { value: it.place, ariaLabel: "置き場所", placeholder: "置き場所" });
    a.oninput = () => { it.name = a.value; save(); };
    b.oninput = () => { it.place = b.value; save(); };
    box.append(el("div", { className: "pair" }, a, b, el("button", { className: "btn", textContent: "消す", onclick: () => { D.items.splice(n, 1); save(); draw(); } })));
  });
  box.append(el("button", { className: "btn", textContent: "使う物を足す", onclick: () => { D.items.push({ name: "", place: "" }); draw(); } }));
  return box;
};
const lines = (label, obj, key, hint, max, rows) => {
  const o = { v: (obj[key] ||= []).join("\n") }, f = field(label, o, "v", { rows: rows || Math.max(3, obj[key].length + 1), hint });
  f.querySelector("textarea").addEventListener("input", () => { obj[key] = o.v.split("\n").map((x) => x.trim()).filter(Boolean).slice(0, max); });
  return f;
};

// --- 手順 ---
const thumbs = () => document.querySelectorAll("#steps li").forEach((li) => {
  const k = S.media[li.dataset.id], img = li.querySelector("img"), src = k ? `${base}/media/${k}.jpg` : "";
  if (src && img.getAttribute("src") !== src) img.src = src;
  li.classList.toggle("wait", !!(S.busy && S.redo));
});
const step = (s, n) => {
  const li = el("li"), mv = (d) => { D.steps.splice(n + d, 0, D.steps.splice(n, 1)[0]); save(); draw(); };
  li.dataset.id = s.id;
  const pic = el("button", { className: "thumb", type: "button", ariaLabel: `手順${n + 1}の写真と動画をなおす`, onclick: () => open(s), disabled: S.videoDeleted }, el("img", { alt: "" }), el("span", { textContent: S.videoDeleted ? "動画は保存期間を過ぎました" : "写真と動画をなおす" }));
  li.append(el("div", { className: "sh" }, el("span", { className: "no", textContent: n + 1 }),
    el("span", { className: "tools" },
      el("button", { className: "btn", textContent: "↑", ariaLabel: "上へ", disabled: n === 0, onclick: () => mv(-1) }),
      el("button", { className: "btn", textContent: "↓", ariaLabel: "下へ", disabled: n === D.steps.length - 1, onclick: () => mv(1) }),
      el("button", { className: "btn", textContent: "消す", disabled: D.steps.length === 1, onclick: () => { D.steps.splice(n, 1); save(); draw(); } }))),
    pic, el("div", { className: "fields" }, field("見出し", s, "title"), field("やること", s, "text", { rows: 3 }), lines("チェックポイント", s, "checks", "「こうなっていれば大丈夫」を1行に1つ、2つまで", 2, 2), field("注意", s, "caution", { rows: 2, hint: "なければ空欄" })));
  return li;
};
$("add").onclick = () => {
  const last = D.steps.at(-1), a = Math.min(last.end, Math.max(0, S.video.duration - 5));
  D.steps.push({ id: "n" + Date.now().toString(36).slice(-8), title: "新しい手順", text: "", caution: "", checks: [], start: a, end: Math.min(a + 5, S.video.duration), photo: a + 1, masks: [] });
  save(); draw();
};
$("add").hidden = S.videoDeleted;

// --- 答えてほしいこと ---
const KIND = { missing: "足りない情報", privacy: "個人情報", not_allowed: "お願いできない仕事", unclear: "聞き取りにくい所" };
const questions = () => {
  const open = D.questions.filter((q) => !q.done);
  $("ask").hidden = !D.questions.length;
  $("answer").hidden = !open.some((q) => q.kind === "missing" || q.kind === "unclear");
  $("qs").replaceChildren(...D.questions.map((q) => {
    const row = el("div", { className: "q" + (q.done ? " done" : "") }), needs = q.kind === "missing" || q.kind === "unclear";
    const head = el("p", {}, el("b", { textContent: KIND[q.kind] || "確認" }), q.text + " ");
    if (q.at >= 0 && !S.videoDeleted) head.append(el("a", { href: `${base}/video#t=${Math.max(0, q.at - 1)}`, target: "_blank", textContent: `動画の${mmss(q.at)}を見る` }));
    row.append(head);
    if (needs && !q.done) {
      const i = el("input", { value: q.answer, ariaLabel: "答え：" + q.text, placeholder: "答え（分からなければ空欄のまま）" });
      i.oninput = () => { q.answer = i.value; save(); };
      row.append(i);
    }
    const c = el("input", { type: "checkbox", checked: q.done });
    c.onchange = () => { q.done = c.checked; save(); questions(); };
    row.append(el("label", { className: "check" }, c, "確認ずみ"));
    return row;
  }));
};
$("answer").onclick = async () => {
  const b = $("answer"), m = $("amsg");
  b.disabled = true; m.textContent = "書き入れています…（1分ほどかかります）";
  try {
    dirty = true; await flush();
    const r = await api("POST", "/answers");
    Object.assign(D, r.draft); draw(); warn(r.warnings); poll();
    m.textContent = "手順書に書き入れました。下の内容を確かめてください。";
  } catch (e) { m.textContent = e.message; }
  b.disabled = false;
};

// --- 写真と動画をなおす画面 ---
let cur, before, shotT;
const look = () => {
  $("pht").textContent = mmss(cur.photo); $("cs").textContent = mmss(cur.start); $("ce").textContent = mmss(cur.end);
  $("boxes").replaceChildren(...cur.masks.map((m, n) => el("button", { type: "button", ariaLabel: "このぼかしを消す", style: `left:${m.x * 100}%;top:${m.y * 100}%;width:${m.w * 100}%;height:${m.h * 100}%`, onclick: () => { cur.masks.splice(n, 1); look(); } })));
};
const shot = () => { clearTimeout(shotT); shotT = setTimeout(() => { $("shot").src = `${base}/frame?t=${cur.photo}&blur=${S.blur}`; }, 150); };
const open = (s) => {
  cur = s; before = JSON.stringify([s.start, s.end, s.photo, s.masks]);
  const r = $("ph"); r.min = Math.max(0, Math.floor(s.start - 10)); r.max = Math.min(S.video.duration - .3, s.end + 10); r.value = s.photo;
  if (!$("src").getAttribute("src")) $("src").src = base + "/video";
  $("shot").removeAttribute("src"); shot(); look(); $("dlg").showModal();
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
$("close").onclick = () => $("dlg").close();
$("dlg").onclose = () => { $("src").pause(); if (JSON.stringify([cur.start, cur.end, cur.photo, cur.masks]) !== before) { S.busy = S.redo = true; thumbs(); save(); flush().catch(() => {}); } };
{
  const st = document.querySelector(".stage"); let from, ghost;
  const pt = (e) => { const r = st.getBoundingClientRect(); return [Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (e.clientY - r.top) / r.height))]; };
  const box = ([a, b], [c, d]) => ({ x: Math.min(a, c), y: Math.min(b, d), w: Math.abs(a - c), h: Math.abs(b - d) });
  st.onpointerdown = (e) => { if (e.target.closest("#boxes button")) return; from = pt(e); st.setPointerCapture(e.pointerId); ghost = el("i"); st.append(ghost); };
  st.onpointermove = (e) => { if (!from) return; const m = box(from, pt(e)); ghost.style.cssText = `left:${m.x * 100}%;top:${m.y * 100}%;width:${m.w * 100}%;height:${m.h * 100}%`; };
  st.onpointerup = (e) => { if (!from) return; const m = box(from, pt(e)); from = null; ghost.remove(); if (m.w > .01 && m.h > .01 && cur.masks.length < 12) { cur.masks.push(m); look(); } };
  st.onpointercancel = () => { from = null; ghost?.remove(); };
}

// --- 公開 ---
const warn = (w) => { $("warn").replaceChildren(...(w.length ? [el("p", { textContent: "公開の前に、もう一度見てください。" }), el("ul", {}, ...w.map((x) => el("li", { textContent: x })))] : [])); };
const state = () => {
  const ok = [...document.querySelectorAll(".pc")].every((c) => c.checked);
  $("pub").disabled = !ok || !!S.busy;
  $("pub").textContent = S.busy ? "動画を作り直しています…" : S.published ? "直した内容で公開しなおす" : "公開する";
  $("done").hidden = !S.published;
  $("novoice").hidden = !(S.sound.voice && S.made && !S.made.voice && !S.busy);
};
document.querySelectorAll(".pc").forEach((c) => (c.onchange = state));
$("pub").onclick = async () => {
  try { await flush(); await api("POST", "/publish", { checks: [...document.querySelectorAll(".pc")].map((c) => c.checked) }); S.published = 1; $("pmsg").textContent = "公開しました。"; state(); } catch (e) { $("pmsg").textContent = e.message; }
};
const twice = (b, label, fn) => { let armed; b.onclick = async () => { if (!armed) { armed = b.textContent; b.textContent = label; setTimeout(() => { if (armed) { b.textContent = armed; armed = null; } }, 4000); return; } b.textContent = armed; armed = null; try { await fn(); } catch (e) { $("pmsg").textContent = e.message; } }; };
twice($("unpub"), "もう一度押すと、見られなくなります", async () => { await api("POST", "/unpublish"); S.published = null; $("pmsg").textContent = "公開をやめました。"; state(); });
twice($("del"), "もう一度押すと、動画も手順書も消えて戻せません", async () => { dirty = false; await api("POST", "/delete"); location.href = base.split("/manuals")[0]; });
const copy = async (text, b) => { const o = b.textContent; try { await navigator.clipboard.writeText(text); b.textContent = "コピーしました"; } catch { b.textContent = "コピーできませんでした"; } setTimeout(() => (b.textContent = o), 2000); };
$("copyurl").onclick = (e) => copy(S.url, e.currentTarget);
$("copytext").onclick = async (e) => { const b = e.currentTarget; await flush(); copy(await fetch(base + "/text").then((r) => r.text()), b); };
$("preview").onclick = async (e) => { if (dirty) { e.preventDefault(); const w = window.open("", "_blank"); await flush().catch(() => {}); w.location = $("preview").href; } };
$("blur").checked = S.blur;
$("blur").onchange = () => { S.blur = $("blur").checked; S.busy = S.redo = true; thumbs(); save(); };

for (const k of ["voice", "bgm"]) { $(k).checked = S.sound[k]; $(k).onchange = () => { S.sound[k] = $(k).checked; S.busy = true; state(); save(); }; }
const yomi = () => {
  const o = { v: (D.yomi ||= []).map((y) => `${y.word}＝${y.read}`).join("\n") };
  const f = field("読み方", o, "v", { rows: Math.max(3, D.yomi.length + 1), hint: "読み間違いがあれば「柄＝がら」のように、1行に1つ" });
  f.querySelector("textarea").addEventListener("input", () => {
    D.yomi = o.v.split("\n").map((x) => x.split(/[＝=]/).map((y) => y.trim())).filter((x) => x.length === 2 && x[0] && x[1]).map(([word, read]) => ({ word: word.slice(0, 30), read: read.slice(0, 60) })).slice(0, 40);
  });
  return f;
};

const draw = () => {
  questions();
  $("head").replaceChildren(field("仕事の名前", D, "title"), field("ひとこと", D, "lead"), field("お願いする範囲", D, "scope", { rows: 2 }), field("目安の時間（分）", D, "minutes", { num: true, hint: "分からなければ空欄" }), items());
  $("steps").replaceChildren(...D.steps.map(step));
  $("foot").replaceChildren(field("終わりの目安・報告先", D, "done_when", { rows: 2 }), field("困ったときに声をかける人・場所", D, "ask", { rows: 2 }), lines("職員が行うこと", D, "staff_only", "1行に1つ", 20));
  $("yomi").replaceChildren(yomi());
  $("cuts").replaceChildren(...(D.cuts.length ? D.cuts.map((c) => el("li", {}, el("span", { textContent: mmss(c.at) }), el("span", { textContent: c.what }))) : [el("li", { textContent: "ありません" })]));
  thumbs(); state();
};
draw(); warn(S.warnings); poll();
}
