"""動画と写真の処理（ffmpeg・顔と名札のぼかし・字幕つきダイジェスト）。"""
import io
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 24
FONT = str(Path(__file__).parent / "fonts" / "BIZUDPGothic_700Bold.ttf")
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


def normalize(sources: list[Path], dst: Path) -> dict:
    """スマホ動画（向き・形式ばらばら、複数可）を、扱いやすい 1 本にそろえる。"""
    first, parts = None, []
    for i, src in enumerate(sources):
        fmt = container(src)
        info = probe(src, fmt)
        if first is None:
            k = min(1, 1280 / max(info["w"], info["h"]))
            first = (int(info["w"] * k) // 2 * 2, int(info["h"] * k) // 2 * 2)
        w, h = first
        part = dst.with_name(f"part{i}.mp4")
        vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
              f"setsar=1,fps={FPS},format=yuv420p")
        silent = [] if info["audio"] else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        run(["-f", fmt, "-i", str(src), *silent, "-map", "0:v:0", "-map", "0:a:0" if info["audio"] else "1:a:0",
             "-vf", vf, *ENC, "-g", str(FPS), "-c:a", "aac", "-ac", "1", "-ar", "48000", "-b:a", "96k",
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


# --- 字幕つきダイジェスト ---
def _wrap(d, text, font, width):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n" or d.textlength(cur + ch, font=font) > width:
            if ch in "、。）」ー" and cur:  # 行頭に来てはいけない文字は前の行に残す
                lines.append(cur + ch)
                cur = ""
                continue
            lines.append(cur)
            cur = "" if ch == "\n" else ch
        else:
            cur += ch
    return [x for x in [*lines, cur] if x]


def _card(size, title, sub) -> Image.Image:
    w, h = size
    im = Image.new("RGB", size, "#12573a")
    d = ImageDraw.Draw(im)
    u = min(w, h)
    for k in (.092, .084, .076, .092):  # 最後の行に 1〜3 文字だけ残るときは、文字を少し小さくする
        f1 = ImageFont.truetype(FONT, round(u * k))
        l1 = _wrap(d, title, f1, w * .84)
        if len(l1) == 1 or len(l1[-1]) > 3:
            break
    f2 = ImageFont.truetype(FONT, round(u * .046))
    l2 = _wrap(d, sub, f2, w * .84)
    y = (h - len(l1) * u * .125 - len(l2) * u * .072 - u * .03) / 2
    for x in l1:
        d.text((w / 2, y), x, font=f1, fill="white", anchor="ma")
        y += u * .125
    y += u * .03
    for x in l2:
        d.text((w / 2, y), x, font=f2, fill="#ffe08a", anchor="ma")
        y += u * .072
    return im


def _caption(size, no, text) -> Image.Image:
    w, h = size
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = min(w, h)
    f = ImageFont.truetype(FONT, round(u * .058))
    lines = _wrap(d, text, f, w * .92 - u * .17)
    bh = len(lines) * u * .078 + u * .05
    y0 = h - bh - u * .04
    d.rounded_rectangle((w * .04, y0, w * .96, h - u * .04), u * .025, fill=(16, 32, 24, 225))
    r, cx, cy = u * .045, w * .04 + u * .075, y0 + bh / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#ffd24a")
    d.text((cx, cy), str(no), font=ImageFont.truetype(FONT, round(u * .052)), fill="#1b2a22", anchor="mm")
    for i, x in enumerate(lines):
        d.text((w * .04 + u * .15, y0 + u * .025 + (i + .5) * u * .078), x, font=f, fill="white", anchor="lm")
    return im


def digest(clips: list[tuple[Path, str]], dst: Path, size, title: str, sub: str, tail: str, cap=7.0):
    """表紙 → 各手順（番号と一言つき） → 締め。長い場面は少し早回しにして 1 分前後に収める。"""
    tmp = dst.parent / "_digest"
    tmp.mkdir(exist_ok=True)
    parts = []

    def still(name, im, sec):
        im.save(tmp / f"{name}.png")
        run(["-loop", "1", "-framerate", str(FPS), "-t", str(sec), "-i", str(tmp / f"{name}.png"), *ENC,
             str(tmp / f"{name}.mp4")])
        parts.append(f"{name}.mp4")

    still("open", _card(size, title, sub), 2.5)
    for i, (src, text) in enumerate(clips, 1):
        dur = probe(src)["duration"]
        k = min(1.0, max(cap / dur, 0.5))
        _caption(size, i, text).save(tmp / f"c{i}.png")
        run(["-i", str(src), "-i", str(tmp / f"c{i}.png"), "-filter_complex",
             f"[0:v]setpts={k:.3f}*PTS[v];[v][1:v]overlay,fps={FPS}", *ENC, str(tmp / f"s{i}.mp4")])
        parts.append(f"s{i}.mp4")
    still("close", _card(size, "ありがとうございます", tail), 3)
    (tmp / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    run(["-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(dst)])
    shutil.rmtree(tmp)
