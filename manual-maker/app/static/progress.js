{
const el = document.getElementById("prog"), base = el.dataset.base, li = [...document.querySelectorAll(".stages li")];
const show = (s, p) => {
  const at = li.findIndex((x) => x.dataset.s.split(" ").includes(s));
  li.forEach((x, i) => { x.className = i < at ? "ok" : i === at ? "now" : ""; x.style.setProperty("--p", i === at && p ? p * 100 + "%" : "0%"); });
};
const retry = document.getElementById("retry");
if (retry) retry.onclick = async () => { retry.disabled = true; await fetch(base + "/retry", { method: "POST" }); location.reload(); };
if (li.length) {
  show(el.dataset.status, +el.dataset.progress);
  setInterval(async () => {
    const s = await fetch(base + "/status").then((r) => r.json()).catch(() => null);
    if (!s) return;
    if (s.status === "ready" || s.status === "failed") location.reload(); else show(s.status, s.progress);
  }, 2000);
}
}
