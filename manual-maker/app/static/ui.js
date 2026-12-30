// どの画面でも使う部品：絵、知らせ、コピー
{
const NS = "http://www.w3.org/2000/svg";
window.icon = (n) => { const s = document.createElementNS(NS, "svg"), u = document.createElementNS(NS, "use"); s.setAttribute("class", "i"); s.setAttribute("aria-hidden", "true"); u.setAttribute("href", "#i-" + n); s.append(u); return s; };
let timer;
window.toast = (text, undo) => {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.setAttribute("role", "status"); if ("popover" in t) t.popover = "manual"; document.body.append(t); }
  clearTimeout(timer); t.hidden = false; t.replaceChildren(Object.assign(document.createElement("span"), { textContent: text }));
  if (undo) { const b = Object.assign(document.createElement("button"), { type: "button", onclick: () => { t.hidden = true; undo(); } }); b.append(icon("undo"), "元にもどす"); t.append(b); }
  try { t.hidePopover(); } catch {} try { t.showPopover(); } catch {} // 開いている小窓より上に出す。出せない端末では、ふつうに重ねる
  timer = setTimeout(() => (t.hidden = true), undo ? 8000 : 3500);
};
// 広い画面では開いておき、せまい画面では閉じておく説明
const wide = matchMedia("(min-width:960px)");
window.fold = (at = document) => at.querySelectorAll("[data-fold]").forEach((d) => (d.open = wide.matches));
wide.addEventListener("change", () => fold()); fold();
window.copy = async (text, done = "コピーしました") => { try { await navigator.clipboard.writeText(text); toast(done); } catch { toast("コピーできませんでした。文字を選んでコピーしてください。"); } };
document.addEventListener("click", (e) => {
  const c = e.target.closest("[data-copy]");
  if (c) copy(c.dataset.copy, c.dataset.done || "リンクをコピーしました");
});
}
