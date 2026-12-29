// 一覧：状態としぼり込み。作っている途中のものは、できたら読み直す
{
const list = document.getElementById("list");
if (list) {
  const chips = [...document.querySelectorAll("#filter [data-f]")], q = document.getElementById("q"), none = document.getElementById("none"), rows = [...list.children];
  let f = "";
  const show = () => {
    const w = (q?.value || "").trim().toLowerCase();
    rows.forEach((r) => { const s = r.dataset.state; r.hidden = !((!f || s === f || (f === "live" && s === "stale")) && r.dataset.text.toLowerCase().includes(w)); });
    none.hidden = rows.some((r) => !r.hidden);
  };
  chips.forEach((c) => (c.onclick = () => { f = c.dataset.f; chips.forEach((x) => x.setAttribute("aria-pressed", x === c)); show(); }));
  if (q) q.oninput = show;
  const wait = rows.filter((r) => r.dataset.wait);
  if (wait.length) setInterval(async () => { for (const r of wait) { const s = await fetch(r.dataset.wait).then((x) => x.json()).catch(() => null); if (s && (s.status === "ready" || s.status === "failed")) return location.reload(); } }, 5000);
}
}
