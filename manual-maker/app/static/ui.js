// どの画面でも使う部品：絵、知らせ、コピー、動く絵を止めるボタン
{
const NS = "http://www.w3.org/2000/svg";
window.icon = (n) => { const s = document.createElementNS(NS, "svg"), u = document.createElementNS(NS, "use"); s.setAttribute("class", "i"); s.setAttribute("aria-hidden", "true"); u.setAttribute("href", "#i-" + n); s.append(u); return s; };
let timer;
window.toast = (text, undo) => {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.setAttribute("role", "status"); document.body.append(t); }
  clearTimeout(timer); t.hidden = false; t.replaceChildren(Object.assign(document.createElement("span"), { textContent: text }));
  if (undo) { const b = Object.assign(document.createElement("button"), { type: "button", onclick: () => { t.hidden = true; undo(); } }); b.append(icon("undo"), "元にもどす"); t.append(b); }
  timer = setTimeout(() => (t.hidden = true), undo ? 8000 : 3500);
};
window.copy = async (text, done = "コピーしました") => { try { await navigator.clipboard.writeText(text); toast(done); } catch { toast("コピーできませんでした。文字を選んでコピーしてください。"); } };
document.addEventListener("click", (e) => {
  const c = e.target.closest("[data-copy]"), s = e.target.closest("[data-still]");
  if (c) copy(c.dataset.copy, c.dataset.done || "リンクをコピーしました");
  if (s) { const off = s.closest(".town").classList.toggle("off"); s.setAttribute("aria-label", off ? "絵を動かす" : "絵の動きを止める"); }
});
}
