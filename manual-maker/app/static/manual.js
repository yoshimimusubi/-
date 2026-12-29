{
document.querySelectorAll(".steps .pic").forEach((p) => {
  const v = p.querySelector("video"), b = p.querySelector("button");
  b.onclick = () => {
    if (v.paused) { document.querySelectorAll(".pic video").forEach((o) => o !== v && o.pause()); v.play(); } else v.pause();
  };
  v.onplay = () => p.classList.add("on");
  v.onpause = () => p.classList.remove("on");
});
document.getElementById("print").onclick = () => print();
}
