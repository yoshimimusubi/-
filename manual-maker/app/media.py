"""動画と写真の処理（ffmpeg・顔と名札のぼかし）。"""
import io
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

FPS = 24
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


class MediaError(Exception):
    pass


def ffmpeg() -> str:
    exe = os.environ.get("MM_FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    return exe


def run(args: list[str], stdin: bytes | None = None) -> bytes:
    p = subprocess.run([ffmpeg(), "-hide_banner", "-v", "error", "-y", *args], input=stdin, capture_output=True)
    if p.returncode:
        raise MediaError(p.stderr.decode("utf-8", "replace")[-800:])
    return p.stdout


def container(path: Path) -> str:
    """先頭の数バイトで動画の種類を確かめる。知らない形式は受け付けない。"""
    head = path.open("rb").read(16)
    if head[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip"):
        return "mov"
    if head[:4] == b"\x1aE\xdf\xa3":
        return "matroska"
    if head[:4] == b"RIFF" and head[8:12] == b"AVI ":
        return "avi"
    raise MediaError("not a supported video")


def probe(path: Path, fmt: str | None = None) -> dict:
    p = subprocess.run([ffmpeg(), "-hide_banner", *(["-f", fmt] if fmt else []), "-i", str(path)], capture_output=True)
    s = p.stderr.decode("utf-8", "replace")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    if not d or " Video: " not in s:
        raise MediaError("no video stream")
    png = run([*(["-f", fmt] if fmt else []), "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"])
    w, h = Image.open(io.BytesIO(png)).size
    return {"duration": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), "w": w, "h": h, "audio": " Audio: " in s}


def fill(info: dict, size: tuple) -> str:
    """画面いっぱいに収める。縦と横がちがうときは、余白を黒にせず、同じ映像を大きくぼかして敷く（顔が分からない細かさまで落とす）。"""
    w, h = size
    end = f"setsar=1,fps={FPS},format=yuv420p"
    if abs(info["w"] / info["h"] / (w / h) - 1) < .02:
        return f"scale={w}:{h},{end}"
    return (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},scale=16:16:flags=area,"
            f"scale={w}:{h}:flags=bicubic,setsar=1[back];[b]scale={w}:{h}:force_original_aspect_ratio=decrease,setsar=1[front];"
            f"[back][front]overlay=(W-w)/2:(H-h)/2,{end}")


def normalize(sources: list[Path], dst: Path) -> dict:
    """スマホ動画（向き・形式ばらばら、複数可）を、扱いやすい 1 本にそろえる。縦と横が混ざっていたら、長く撮ったほうの向きにする。"""
    infos, parts = [(src, fmt := container(src), probe(src, fmt)) for src in sources], []
    long = {wide: sum(i["duration"] for *_, i in infos if (i["w"] > i["h"]) == wide) for wide in (True, False)}
    base = next((i for *_, i in infos if (i["w"] > i["h"]) == (long[True] > long[False])), infos[0][2])
    k = min(1, 1280 / max(base["w"], base["h"]))
    size = (int(base["w"] * k) // 2 * 2, int(base["h"] * k) // 2 * 2)
    for i, (src, fmt, info) in enumerate(infos):
        part = dst.with_name(f"part{i}.mp4")
        silent = [] if info["audio"] else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        run(["-f", fmt, "-i", str(src), *silent, "-map", "0:v:0", "-map", "0:a:0" if info["audio"] else "1:a:0",
             "-vf", fill(info, size), *ENC, "-g", str(FPS), "-c:a", "aac", "-ac", "1", "-ar", "48000", "-b:a", "96k",
             "-map_metadata", "-1", "-shortest", str(part)])
        parts.append(part)
    if len(parts) == 1:
        os.replace(parts[0], dst)
    else:
        lst = dst.with_name("parts.txt")
        lst.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
        run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dst)])
        for p in [*parts, lst]:
            p.unlink()
    return probe(dst)


def frame(video: Path, t: float) -> np.ndarray:
    png = run(["-ss", f"{max(0, t):.2f}", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"])
    if not png:
        raise MediaError(f"no frame at {t}")
    return np.array(Image.open(io.BytesIO(png)).convert("RGB"))


# --- ぼかし ---
_face, _face_lock = None, threading.Lock()


def faces(img: np.ndarray, size=800) -> list[tuple]:
    """顔の位置。見落としを減らすため、しきい値は低め（余分にぼけるのは許容）。"""
    global _face
    h, w = img.shape[:2]
    k = min(1, size / max(h, w))
    small = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else img
    with _face_lock:
        if _face is None:
            from deface.centerface import CenterFace
            _face = CenterFace(in_shape=None, backend="onnxrt", override_execution_provider="CPUExecutionProvider")
        dets, _ = _face(small, threshold=0.3)
    out = []
    for x1, y1, x2, y2, _s in dets:
        bw, bh = (x2 - x1) * 0.2, (y2 - y1) * 0.2
        out.append(((x1 - bw) / k / w, (y1 - bh) / k / h, (x2 + bw) / k / w, (y2 + bh) / k / h))
    return out


def mosaic(img: np.ndarray, boxes) -> np.ndarray:
    h, w = img.shape[:2]
    for x1, y1, x2, y2 in boxes:
        a, b = max(0, int(x1 * w)), max(0, int(y1 * h))
        c, d = min(w, int(np.ceil(x2 * w))), min(h, int(np.ceil(y2 * h)))
        if c - a < 2 or d - b < 2:
            continue
        roi = img[b:d, a:c]
        n = max(2, min(6, min(c - a, d - b) // 8))
        tiny = cv2.resize(roi, (max(1, n * (c - a) // max(d - b, 1)) or 1, n), interpolation=cv2.INTER_AREA)
        img[b:d, a:c] = cv2.resize(tiny, (c - a, d - b), interpolation=cv2.INTER_NEAREST)
    return img


def rects(masks) -> list[tuple]:
    return [(m["x"], m["y"], m["x"] + m["w"], m["y"] + m["h"]) for m in masks]


def safe_frame(video: Path, t: float, blur=True, masks=(), more=()) -> np.ndarray:
    img = frame(video, t)
    return mosaic(img, (faces(img) if blur else []) + rects(masks) + list(more))


def jpeg(img: np.ndarray, width=1280, q=86) -> bytes:
    im = Image.fromarray(img)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return b.getvalue()


def _reader(video: Path, start, dur, w, h):
    n = w * h * 3
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(video),
                          "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    try:
        while len(buf := p.stdout.read(n)) == n:
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    finally:
        p.kill()  # 途中でやめたときも、すぐ終わらせる
        p.stdout.close()
        p.wait()


def clip(video: Path, dst: Path, start: float, end: float, size: tuple, blur=True, masks=(), more=lambda t: []):
    """音なしの短い動画を切り出す。顔は前後 0.4 秒ぶんの位置をまとめてぼかし、ちらつきを防ぐ。more は時刻ごとに足す枠。"""
    w, h = size
    dur, step, near = end - start, 3, 9
    found = {}
    if blur:
        k = min(1, 800 / max(w, h))
        sw, sh = int(w * k) // 2 * 2, int(h * k) // 2 * 2
        skipped = {}
        for i, f in enumerate(_reader(video, start, dur, sw, sh)):
            if i % step:
                skipped[i] = f
                continue
            found[i] = faces(f)
            # 顔が出ている前後は全コマ調べる（手ぶれが大きいと、間のコマで顔がぼかしから外れるため）
            if found[i] or found.get(i - step):
                found.update({j: faces(g) for j, g in skipped.items()})
            skipped = {}
        if any(found.get(i) for i in list(found)[-1:]):
            found.update({j: faces(g) for j, g in skipped.items()})
    enc = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                            "-r", str(FPS), "-i", "-", *ENC, "-an", str(dst)], stdin=subprocess.PIPE)
    fixed = rects(masks)
    for i, f in enumerate(_reader(video, start, dur, w, h)):
        boxes = [b for j in range(i - near, i + near + 1) for b in found.get(j, ())]
        enc.stdin.write(mosaic(f, boxes + fixed + more(start + i / FPS)).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise MediaError("clip encode failed")
