{
document.querySelectorAll(".steps .pic").forEach((p) => {
  const v = p.querySelector("video"), b = p.querySelector("button");
  b.onclick = () => {
    if (v.paused) { document.querySelectorAll(".pic video").forEach((o) => o !== v && o.pause()); v.play(); } else v.pause();
  };
  v.onplay = () => p.classList.add("on");
  v.onpause = () => p.classList.remove("on");
});
const { words, cues, preview } = JSON.parse(document.getElementById("lang").textContent);
LANG.mount(document.body, { words, cues, first: LANG.guess(words, preview), keep: preview ? null : LANG.keep });
document.getElementById("print").onclick = () => print();
}
