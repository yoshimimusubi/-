"""受け取った動画を順番に処理する（1 本ずつ。止まっても再起動で続きから）。"""
import hashlib
import json
import logging
import queue
import shutil
import threading
import time

from . import draft, media, movie, people, sound, store, transcribe, voice
from .config import DATA, KEEP_DAYS, MAX_MINUTES

log = logging.getLogger("manual-maker")
jobs: queue.Queue = queue.Queue()
WORKING = ("queued", "converting", "transcribing", "drafting", "rendering")


def start():
    for m in store.manuals():
        if m["status"] in WORKING:
            jobs.put(("render" if m["draft"] else "make", m["id"]))
        elif m.get("render_wanted") or m.get("render_busy"):  # 作り直している途中で止まったものも、続きから
            jobs.put(("render", m["id"]))
    threading.Thread(target=_loop, daemon=True).start()
    threading.Thread(target=_sweep, daemon=True).start()
    threading.Thread(target=voice.ready, daemon=True).start()  # 声の部品がなければ、いまのうちに取得しておく


def _loop():
    while True:
        kind, mid = jobs.get()
        try:
            (make if kind == "make" else render)(mid)
        except KeyError:
            pass  # 処理中に削除された
        except draft.DraftError as e:
            _fail(mid, str(e), e)
        except media.MediaError as e:
            _fail(mid, "この動画を読み取れませんでした。別の動画で試すか、撮り直してください。", e)
        except Exception as e:  # 1 本の失敗で全体を止めない
            _fail(mid, "処理中にエラーが起きました。「もう一度作る」を押しても直らないときは、運営にお知らせください。", e)


def _fail(mid, message, e):
    log.error("manual %s failed: %r", mid, e)
    try:
        store.update(mid, status="failed", error=message, render_wanted=False)
    except KeyError:
        pass


def make(mid: str):
    d = store.folder(mid)
    m = store.load(mid)
    video = d / "video.mp4"
    if not video.exists():
        store.update(mid, status="converting", progress=0, error="")
        sources = sorted((d / "src").iterdir())
        total = sum(media.probe(s, media.container(s))["duration"] for s in sources)
        if total > MAX_MINUTES * 60:
            raise draft.DraftError(f"動画が長すぎます（合計{total / 60:.0f}分）。1つの仕事ごとに{MAX_MINUTES}分以内に分けてください。")
        tmp = d / "video.tmp.mp4"
        info = media.normalize(sources, tmp)
        tmp.replace(video)
        shutil.rmtree(d / "src")  # 元の動画は残さない（位置情報なども含むため）
        m = store.update(mid, video=info)
    info = m["video"]

    if m.get("transcript") is None:
        store.update(mid, status="transcribing", progress=0, error="")
        t = transcribe.transcribe(video, info["duration"], lambda p: store.update(mid, progress=round(p, 2)))
        m = store.update(mid, transcript=t)

    store.update(mid, status="drafting", progress=0, error="")
    frames = sample_frames(video, info["duration"])
    result = draft.make(m["transcript"], frames, m["form"], info["duration"])
    if not result["steps"]:
        raise draft.DraftError("動画から作業の手順を見つけられませんでした。作業しながら声で説明した動画で試してください。")
    result["yomi"] = voice.check(movie.narration(result), [])
    store.update(mid, draft=result)
    render(mid)


def sample_frames(video, duration):
    n = int(min(48, max(8, duration / 1.25)))  # 1 分までは 1.25 秒おき。長い動画は 48 枚で頭打ち
    out = []
    for i in range(n):
        t = duration * (i + .5) / n
        img = media.safe_frame(video, t)
        h, w = img.shape[:2]
        k = min(1, 768 / max(w, h))
        size = (round(w * k), round(h * k))
        out.append((t, media.jpeg(img, size[0], 80), size))
    return out


def _key(step, blur):
    s = json.dumps([step["start"], step["end"], step["photo"], step["masks"], blur, "v2"])
    return hashlib.sha1(s.encode()).hexdigest()[:10]


def render(mid: str):
    """写真・短い動画・解説動画を作る。前回から変わった手順だけ作り直す。"""
    m = store.load(mid)
    first = m["status"] != "ready"
    if first:
        store.update(mid, status="rendering", progress=0, error="")
    store.update(mid, render_wanted=False, render_busy=True)
    try:
        d, dr, blur = store.folder(mid), m["draft"], m["blur_faces"]
        out, video = d / "out", d / "video.mp4"
        out.mkdir(exist_ok=True)
        size = (m["video"]["w"], m["video"]["h"])
        media_map, keep = {}, set()
        last = max(0.0, m["video"]["duration"] - .2)
        seen = {float(k): v for k, v in m.get("seen", {}).items()} if blur else {}
        todo = [s for s in dr["steps"] if not (out / f"{s['id']}-{_key(s, blur)}.mp4").exists()]
        if blur and todo and video.exists():
            people.find(video, [x for s in todo for x in ((s["start"], s["end"]), (s["photo"], s["photo"]))], seen, last)
            store.update(mid, seen=seen)
        for i, s in enumerate(dr["steps"]):
            k = f"{s['id']}-{_key(s, blur)}"
            if not (out / f"{k}.mp4").exists():
                if not video.exists():
                    raise draft.DraftError("保存期間が過ぎて動画が消えているため、写真と動画は変更できません。")
                (out / f"{k}.jpg").write_bytes(media.jpeg(media.safe_frame(video, s["photo"], blur, s["masks"], people.at(seen, s["photo"]))))
                media.clip(video, out / f"{k}.tmp.mp4", s["start"], min(s["end"], m["video"]["duration"]), size, blur, s["masks"],
                           lambda t: people.at(seen, t))
                (out / f"{k}.tmp.mp4").replace(out / f"{k}.mp4")
            media_map[s["id"]] = k
            keep |= {f"{k}.jpg", f"{k}.mp4"}
            if first:
                store.update(mid, progress=round((i + 1) / (len(dr["steps"]) + 1), 2))
        want = {"voice": True, "bgm": True} | m.get("sound", {})
        has = {"voice": want["voice"] and voice.ready(), "bgm": want["bgm"]}
        label = [movie.VERSION, sound.VERSION, movie.script(dr), [media_map[s["id"]] for s in dr["steps"]], has, voice.CREDIT if has["voice"] else ""]
        name = "digest-" + hashlib.sha1(json.dumps(label).encode()).hexdigest()[:10] + ".mp4"
        snd, cues = sound.Track(has["voice"], has["bgm"], dr.get("yomi", [])), m.get("cues") if m.get("digest") == name else None
        if not (out / name).exists():
            cues = movie.make(dr, out, media_map, size, out / "digest.tmp.mp4", snd)
            (out / "digest.tmp.jpg").replace((out / name).with_suffix(".jpg"))
            (out / "digest.tmp.mp4").replace(out / name)
        keep |= {name, name[:-3] + "jpg"}
        if cues is None:
            cues = movie.cues(dr, out, media_map, size, snd)
        store.update(mid, status="ready", progress=1, media=media_map, digest=name, digest_sound=has, cues=cues)
        if not store.load(mid).get("render_wanted"):
            for f in out.iterdir():
                if f.is_file() and f.name not in keep:
                    f.unlink()
    finally:
        store.update(mid, render_busy=False)


def _sweep():
    """保存期間を過ぎた動画の控えを消す。公開済みの手順書（ぼかし済みの写真と短い動画）は残る。"""
    while True:
        for m in store.manuals():
            try:
                if not m["video_deleted"] and m["status"] in ("ready", "failed", "uploading") \
                        and time.time() - m["created"] > KEEP_DAYS * 86400:
                    d = store.folder(m["id"])
                    (d / "video.mp4").unlink(missing_ok=True)
                    shutil.rmtree(d / "src", ignore_errors=True)
                    store.update(m["id"], video_deleted=True, transcript=[])
            except (KeyError, OSError) as e:
                log.warning("sweep: %r", e)
        time.sleep(3600)


def disk_free_gb() -> float:
    DATA.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(DATA).free / 1e9
