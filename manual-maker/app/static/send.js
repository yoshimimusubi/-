{
const $ = (i) => document.getElementById(i), form = $("send"), files = $("files"), msg = $("msg");
let picked = [];
const show = () => {
  const mb = picked.reduce((a, f) => a + f.size, 0) / 1e6;
  $("picked").textContent = picked.length ? `${picked.map((f) => f.name).join("、")}（${mb < 1000 ? Math.ceil(mb) + "MB" : (mb / 1000).toFixed(1) + "GB"}）` : "動画を選んでください";
  $("drop").classList.toggle("has", picked.length > 0);
};
files.onchange = () => { picked = [...files.files]; show(); };
const drop = $("drop");
drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); picked = [...e.dataTransfer.files].filter((f) => f.type.startsWith("video/")); show(); };
files.addEventListener("focus", () => drop.classList.add("focus"));
files.addEventListener("blur", () => drop.classList.remove("focus"));

const put = (url, file, onp) => new Promise((ok, ng) => {
  const x = new XMLHttpRequest();
  x.open("PUT", url);
  x.upload.onprogress = (e) => onp(e.loaded);
  x.onload = () => { if (x.status < 300) return ok(); let d; try { d = JSON.parse(x.responseText).detail; } catch {} ng(new Error(d || "送信に失敗しました。もう一度押してください。")); };
  x.onerror = () => ng(new Error("通信が切れました。電波のよい所で、もう一度押してください。"));
  x.send(file);
});
const post = async (url, body) => {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "うまく送れませんでした。もう一度押してください。");
  return r.json();
};
let busy = false;
addEventListener("beforeunload", (e) => busy && e.preventDefault());
form.onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  if (!picked.length) { msg.textContent = "先に動画を選んでください。"; return; }
  if (picked.some((f) => f.size > +form.dataset.max)) { msg.textContent = "大きすぎる動画があります。短く分けて撮ってください。"; return; }
  busy = true; $("go").disabled = true; $("bar").hidden = false;
  const base = `/f/${form.dataset.token}/manuals`, total = picked.reduce((a, f) => a + f.size, 0);
  try {
    const { id } = await post(base, { job: $("job").value, ask: $("ask").value });
    let sent = 0;
    for (const [i, f] of picked.entries()) {
      await put(`${base}/${id}/files/${i}`, f, (n) => { const p = Math.floor(((sent + n) / total) * 100); $("bar").firstElementChild.style.width = p + "%"; msg.textContent = `送っています… ${p}%（この画面を開いたままにしてください）`; });
      sent += f.size;
    }
    await post(`${base}/${id}/start`);
    busy = false;
    location.href = `${base}/${id}`;
  } catch (err) { busy = false; msg.textContent = err.message; $("go").disabled = false; $("bar").hidden = true; }
};
}
