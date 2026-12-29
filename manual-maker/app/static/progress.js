// 作っている間の画面：いまどこまで進んだかを見せる
{
const el = document.getElementById("prog"), base = el.dataset.base, li = [...document.querySelectorAll(".stages li")];
const cv = document.querySelector("[data-road]"), road = cv && TOWN.road(cv), box = document.querySelector("[data-tayori]");
const show = (s, p) => {
  const at = li.findIndex((x) => x.dataset.s.split(" ").includes(s));
  li.forEach((x, i) => { x.className = i < at ? "ok" : i === at ? (p ? "now" : "now idle") : ""; x.style.setProperty("--p", i === at && p ? p * 100 + "%" : "0%"); if (i === at) x.setAttribute("aria-current", "step"); else x.removeAttribute("aria-current"); });
  road.set({ stage: s, n: at, go: true });
};
const retry = document.getElementById("retry");
if (retry) retry.onclick = async () => { retry.disabled = true; await fetch(base + "/retry", { method: "POST" }); location.reload(); };
if (li.length) {
  show(el.dataset.status, +el.dataset.progress);
  fetch(base.split("/manuals/")[0] + "/news").then((r) => r.json()).catch(() => null).then((d) => TAYORI.build(box, d, (n) => "/news/" + n));
  setInterval(async () => {
    const s = await fetch(base + "/status").then((r) => r.json()).catch(() => null);
    if (!s) return;
    if (s.status === "ready" || s.status === "failed") { if (s.status === "ready") try { sessionStorage.setItem("mm-new", base); } catch {} location.reload(); } else show(s.status, s.progress);
  }, 2000);
}
}
