// 送る画面：動画を選ぶ・確かめる・送る
{
const $ = (i) => document.getElementById(i), form = $("send"), files = $("files"), msg = $("msg"), limit = +form.dataset.minutes * 60;
let picked = [], len = new Map(), xhr, busy = false;
const size = (b) => (b < 1e9 ? Math.max(1, Math.round(b / 1e6)) + "MB" : (b / 1e9).toFixed(1) + "GB"), mmss = (t) => `${Math.floor(t / 60)}分${String(Math.floor(t % 60)).padStart(2, "0")}秒`;
const el = (tag, p = {}, ...k) => { const e = Object.assign(document.createElement(tag), p); e.append(...k); return e; };
const show = () => {
  $("drop").classList.toggle("has", picked.length > 0); $("pick").textContent = picked.length ? "動画を足す" : "動画を選ぶ"; $("drop").querySelector(".pict").replaceChildren(icon(picked.length ? "plus" : "upload"));
  $("picked").replaceChildren(...picked.map((f, n) => {
    const info = el("span", { textContent: size(f.size) }), pic = el("span", { className: "ph" }), v = el("video", { muted: true, preload: "metadata", playsInline: true });
    pic.append(icon("video"));
    const done = () => { info.textContent = `${size(f.size)}・${mmss(len.get(f))}`; }; // この端末で開けない動画は、絵のまま。送れば読み取れることがある
    v.onloadedmetadata = () => { if (isFinite(v.duration)) { len.set(f, v.duration); done(); } v.currentTime = Math.min(1, v.duration / 2 || 0); };
    v.onseeked = () => pic.replaceWith(v);
    v.src = URL.createObjectURL(f);
    if (len.has(f)) done();
    const x = el("button", { type: "button", className: "ico", ariaLabel: `${f.name}を外す`, onclick: () => { picked.splice(n, 1); show(); } }); x.append(icon("x"));
    return el("li", {}, pic, el("div", {}, el("b", { textContent: f.name }), info), x);
  }));
  msg.textContent = "";
};
const add = (list) => { for (const f of list) if ((f.type.startsWith("video/") || /\.(mov|mp4|m4v|webm|3gp|mkv)$/i.test(f.name)) && !picked.some((p) => p.name === f.name && p.size === f.size)) picked.push(f); show(); if (picked.length) cat.hi(); };
files.onchange = () => { add(files.files); files.value = ""; };
const drop = $("drop");
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); add(e.dataTransfer.files); };
files.addEventListener("focus", () => drop.classList.add("focus"));
files.addEventListener("blur", () => drop.classList.remove("focus"));

const put = (url, file, onp) => new Promise((ok, ng) => {
  const x = (xhr = new XMLHttpRequest());
  x.open("PUT", url);
  x.upload.onprogress = (e) => onp(e.loaded);
  x.onload = () => { if (x.status < 300) return ok(); let d; try { d = JSON.parse(x.responseText).detail; } catch {} ng(new Error(d || "うまく送れませんでした。もう一度押してください。")); };
  x.onerror = () => ng(new Error("通信が切れました。電波のよい所で、もう一度押してください。"));
  x.onabort = () => ng(new Error("送るのをやめました。"));
  x.send(file);
});
const post = async (url, body) => {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }).catch(() => { throw new Error("通信が切れました。電波のよい所で、もう一度押してください。"); });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "うまく送れませんでした。もう一度押してください。");
  return r.json();
};
let walk, part = 0; const cat = TOWN.cat(document.querySelector("[data-cat]"));
const sending = (on) => { busy = on; if (on) walk ||= TOWN.carrier($("carry"), () => part); $("sending").hidden = !on; form.querySelectorAll("fieldset").forEach((f) => (f.hidden = on)); if (on) $("sending").scrollIntoView({ block: "center" }); };
const pct = (p) => { part = p / 100; $("pct").textContent = p + "%"; $("bar").firstElementChild.style.width = p + "%"; };
$("stop").onclick = () => xhr?.abort();
addEventListener("beforeunload", (e) => busy && e.preventDefault());
form.onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  if (!picked.length) { msg.textContent = "先に動画を選んでください。"; drop.scrollIntoView({ block: "center" }); return; }
  if (picked.length > 20) { msg.textContent = "一度に送れる動画は20本までです。"; return; }
  if (picked.some((f) => f.size > +form.dataset.max)) { msg.textContent = "大きすぎる動画があります。短く分けて撮ってください。"; return; }
  if ([...len].reduce((a, [f, t]) => a + (picked.includes(f) ? t : 0), 0) > limit) { msg.textContent = `動画が長すぎます。合計${form.dataset.minutes}分までにしてください。`; return; }
  const base = `/f/${form.dataset.token}/manuals`, total = picked.reduce((a, f) => a + f.size, 0);
  sending(true); pct(0);
  try {
    const { id } = await post(base, { job: $("job").value, ask: $("ask").value });
    let sent = 0;
    for (const [i, f] of picked.entries()) { await put(`${base}/${id}/files/${i}`, f, (n) => pct(Math.min(99, Math.floor(((sent + n) / total) * 100)))); sent += f.size; }
    await post(`${base}/${id}/start`); pct(100);
    busy = false; location.href = `${base}/${id}`;
  } catch (err) { sending(false); msg.textContent = err.message; }
};
}
