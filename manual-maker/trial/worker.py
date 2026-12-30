"""お試し版の裏側。ページに届いた動画と頼みごとを、手順書メーカーの本物の処理にかける（trial/README.md の手順で使う）。

    worker.py make   JOB 動画の部品…        動画から作る
    worker.py redo   JOB RESULT EDITS [--answers]   直した内容（と答え）で作り直す
    worker.py back   JOB RESULT 動画の部品…   作業場所が消えたあとに、動画を戻す
    worker.py result ID N [番号…]           ページに渡す中身（送るファイルか、書き込む JSON）を用意する
    worker.py page   ID 出力先 [事業所の名前] [WORDS]   手順書だけのページを作る（WORDS は、外国語の訳の控え）
    worker.py paged  ID URL                 載せたページの場所を控える（このあと result をもう一度）
    worker.py news   出力先 [番号…]          スケッターだよりの新着を集める（写真があれば送り、番号を付けてもう一度）

JOB・RESULT・EDITS は、データベースの控え（db_get を as_file で保存したもの）。
"""
import json
import re
import shutil
import sys
import threading
import time
from pathlib import Path

from starlette.requests import Request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from app import draft, main, media, movie, news, pipeline, store, voice, words  # noqa: E402

LIMIT = 30 * 1024 * 1024


def doc(path):
    """控えのうち、中身の行だけを読む。"""
    for x in Path(path).read_text("utf-8").splitlines():
        if x.startswith("{") and (d := json.loads(x)).get("id") and "data" in d:
            return d["id"], d["data"]
    raise SystemExit(f"{path} に中身がありません")


def watch(mid, fn):
    """進みぐあいを 1 行ずつ出しながら動かす。"""
    done = threading.Event()

    def show():
        last, t = None, time.time()
        while not done.wait(1):
            m = store.load(mid)
            now = (m["status"], int(m.get("progress", 0) * 4))
            if now != last:
                print(f"{time.time() - t:5.0f}s {m['status']} {m.get('progress', 0):.0%}", flush=True)
                last = now
    threading.Thread(target=show, daemon=True).start()
    try:
        fn(mid)
    except draft.DraftError as e:
        print("FAILED", e, flush=True)
        raise SystemExit(2) from e
    except media.MediaError as e:
        print("FAILED この動画を読み取れませんでした。別の動画で試すか、撮り直してください。", repr(e)[:300], sep="\n", flush=True)
        raise SystemExit(2) from e
    finally:
        done.set()
    print("OK", store.load(mid)["status"], flush=True)


def join(job, chunks, dst):
    """4MB ずつに分かれた控えを、送られたときの動画に戻す。大きさが合わなければ止める。"""
    data = b"".join(Path(c).read_bytes() for c in chunks)
    want = sum(p["bytes"] for p in job["parts"])
    if len(data) != want:
        raise SystemExit(f"大きさが合いません: {len(data)} / {want}")
    dst.mkdir(parents=True, exist_ok=True)
    at = 0
    for i, p in enumerate(job["parts"]):
        (dst / f"{i:02d}").write_bytes(data[at:at + p["bytes"]])
        media.container(dst / f"{i:02d}")
        at += p["bytes"]


def begin(mid, job):
    if (store.folder(mid) / "manual.json").exists():
        shutil.rmtree(store.folder(mid))
    return store.create("trial", {"job": job.get("job", ""), "ask": job.get("ask", "")}, mid)


def make(job_file, *chunks):
    mid, job = doc(job_file)
    begin(mid, job)
    join(job, chunks, store.folder(mid) / "src")
    watch(mid, pipeline.make)


def back(job_file, result_file, *chunks):
    (mid, job), (_, r) = doc(job_file), doc(result_file)
    begin(mid, job)
    d = store.folder(mid)
    join(job, chunks, d / "src")
    info = media.normalize(sorted((d / "src").iterdir()), d / "video.mp4")
    shutil.rmtree(d / "src")
    store.update(mid, video=info, transcript=[], draft=r["draft"], blur_faces=r["blur"], sound=r["sound"])
    save_files(mid, r["files"])
    if r.get("url"):
        (d / "page.json").write_text(json.dumps({k: r[k] for k in ("url", "qr", "pub")}, ensure_ascii=False), "utf-8")
    watch(mid, pipeline.render)


def redo(job_file, result_file, edits_file, *flags):
    (mid, _), (_, r) = doc(job_file), doc(result_file)
    try:
        _, e = doc(edits_file)
    except SystemExit:
        e = {}
    if e.get("base") != r["rev"]:
        e = {k: r[k] for k in ("draft", "blur", "sound")}
    m, dur = store.load(mid), store.load(mid)["video"]["duration"]
    new = main.tidy(draft.Draft.model_validate(e["draft"]).model_dump(), dur)
    if "--answers" in flags and draft.unread(new):
        print("     drafting", flush=True)
        new = draft.apply_answers(new)
        new["yomi"] = voice.check(movie.narration(new), new.get("yomi", []))
    store.update(mid, draft=new, blur_faces=bool(e["blur"]), sound=e["sound"], status=m["status"])
    watch(mid, pipeline.render)


# --- ページに渡す ---
def files_of(mid) -> dict:
    p = store.folder(mid) / "files.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def page_of(mid) -> dict:
    p = store.folder(mid) / "page.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def paged(mid, url):
    """このときの内容を控えておく。あとで直したとき、ページにまだ入っていないことが分かる。"""
    m = store.load(mid)
    p = {"url": url, "qr": main.code(url), "pub": {"draft": m["draft"], "blur": m["blur_faces"], "sound": main.sound_of(m), "words": json.dumps(words.used(m["draft"], m.get("words", {})), ensure_ascii=False)}}
    (store.folder(mid) / "page.json").write_text(json.dumps(p, ensure_ascii=False), "utf-8")
    print("OK", url)


def save_files(mid, files):
    (store.folder(mid) / "files.json").write_text(json.dumps(files), "utf-8")


def light(mid) -> Path:
    """確かめる画面で使う、送った動画の控え。1 つで送れる大きさにする。"""
    d = store.folder(mid)
    src, dst = d / "video.mp4", d / "light.mp4"
    if src.stat().st_size <= LIMIT:
        return src
    if not dst.exists():
        m = store.load(mid)["video"]
        rate = int(LIMIT * 8 * .9 / m["duration"]) - 64000
        k = 1 if rate > 9e5 else 2 / 3 if rate > 4e5 else 1 / 2
        w, h = (int(m[x] * k) // 2 * 2 for x in "wh")
        media.run(["-i", str(src), "-vf", f"scale={w}:{h}", "-c:v", "libx264", "-preset", "veryfast", "-b:v", str(rate), "-maxrate", str(rate), "-bufsize", str(rate * 2),
                   "-g", "24", "-c:a", "aac", "-b:a", "48k", "-movflags", "+faststart", str(dst)])
    return dst


def result(mid, n, *ids):
    """まだ送っていないファイルを並べる。番号（送った順の id）を渡すと、書き込む JSON を作る。"""
    m, d, files = store.load(mid), store.folder(mid), files_of(mid)
    need = {f"{k}.{x}": d / "out" / f"{k}.{x}" for k in m["media"].values() for x in ("jpg", "mp4")}
    need |= {m["digest"]: d / "out" / m["digest"], m["digest"][:-3] + "jpg": d / "out" / (m["digest"][:-3] + "jpg"), "video.mp4": light(mid)}
    todo = [k for k in need if k not in files]
    if todo and len(ids) != len(todo):
        print(json.dumps([{"name": Path(k).name, "path": str(need[k])} for k in todo], ensure_ascii=False))
        print("sizes", [need[k].stat().st_size for k in todo], "old", {k: v for k, v in files.items() if k not in need})
        return
    files = {k: v for k, v in (files | dict(zip(todo, ids))).items() if k in need}
    save_files(mid, files)
    out = {"state": "ready", "done": int(n), "now": int(n), "stage": "", "p": 1, "error": "", "rev": f"{int(n)}-{int(time.time())}", "draft": m["draft"], "media": m["media"], "digest": m["digest"],
           "cues": m.get("cues") or [], "made": m["digest_sound"], "video": m["video"], "blur": m["blur_faces"], "sound": main.sound_of(m), "files": files, **page_of(mid)}
    p = d / "result.json"
    p.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    print(p, p.stat().st_size)


def said(words_file) -> dict:
    """外国語の訳。お試し版のデータベースには、言葉ごとに 1 つの長い文字にして入っている。"""
    try:
        return {k: json.loads(v) for k, v in doc(words_file)[1].items() if k in words.LANGS}
    except SystemExit:
        return {}


def page(mid, out, facility="", words_file=""):
    """手順書だけのページ。できたフォルダを、そのまま 1 つのページとして載せる。"""
    m, out = store.update(mid, words=said(words_file) if words_file else {}), Path(out)
    shutil.rmtree(out, ignore_errors=True)
    (out / "media").mkdir(parents=True)
    keep = [f"{k}.{x}" for k in m["media"].values() for x in ("jpg", "mp4")] + [m["digest"], m["digest"][:-3] + "jpg"]
    for n in keep:
        shutil.copy(store.folder(mid) / "out" / n, out / "media" / n)
    req = Request({"type": "http", "method": "GET", "path": "/", "headers": [], "query_string": b"", "server": ("localhost", 80), "scheme": "http"})
    h = main._manual(req, m["draft"], m["media"], m["digest"], facility, "media", "x", main.tall(m), False, m["digest_sound"], m["words"], m.get("cues")).body.decode()
    h = re.sub(r"\n?<meta property=\"og:.*?<meta name=\"twitter:card\"[^>]*>", "", h, flags=re.S).replace("/static/", "").replace(f"｜{facility}</title>" if facility else "｜</title>", "</title>")
    h = re.sub(r' <button type="button" class="btn" id="print">.*?</button>|<button type="button" class="btn" id="print">.*?</button>', "", h, flags=re.S)
    h = re.sub(r'<img class="qr"[^>]*>', "", h)
    h = h.replace("</title>", '</title>\n<meta name="claude:search" content="初めてお手伝いに来る人が、当日のようすを思い浮かべるための手順書。解説の動画と、手順ごとの写真・短い動画・チェックポイントがならぶ。白と緑の画面。">', 1)
    (out / "index.html").write_text(h, "utf-8")
    static = HERE.parent / "app/static"
    for n in ("manual.css", "town.css", "words.js", "lang.js", "ui.js", "pen.js", "town.js", "sketter.png", "icon.png", "icons-LICENSE.txt"):
        shutil.copy(static / n, out / n)
    js = (static / "manual.js").read_text("utf-8").replace('document.getElementById("print").onclick = () => print();\n', "")
    (out / "manual.js").write_text(js, "utf-8")
    assert "/static/" not in h and "localhost" not in h, "外へのリンクが残っています"
    print(json.dumps([{"as": str(p.relative_to(out)), "path": str(p)} for p in sorted(out.rglob("*")) if p.is_file()], ensure_ascii=False))


def latest(out, *ids):
    """新着を集めて news.json にする。写真は、ページの保存場所に送ったときの番号に置きかえる。"""
    out = Path(out).resolve()
    raw = out / "raw.json"
    if not ids:
        out.mkdir(parents=True, exist_ok=True)
        raw.write_text(json.dumps(news.collect(out), ensure_ascii=False), "utf-8")
    d = json.loads(raw.read_text("utf-8"))
    pics = list(dict.fromkeys(i["img"] for i in d["items"] if i.get("img")))
    if pics and not ids:
        return print("目で見て、顔が大きく写っていないものだけ送る。送らないものは、番号の代わりに - を付ける", *(out / p for p in pics), sep="\n")
    if len(ids) != len(pics):
        raise SystemExit(f"番号が {len(ids)} 個、写真が {len(pics)} 枚です")
    of = {p: "" if x == "-" else x for p, x in zip(pics, ids)}
    for i in d["items"]:
        if "img" in i:
            i["img"] = of.get(i["img"], "")
    (out / "news.json").write_text(json.dumps(d, ensure_ascii=False), "utf-8")
    print(out / "news.json", len(d["items"]), "件")


if __name__ == "__main__":
    {"make": make, "redo": redo, "back": back, "result": result, "page": page, "paged": paged, "news": latest}[sys.argv[1]](*sys.argv[2:])
