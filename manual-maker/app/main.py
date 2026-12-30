"""画面と API。

/admin … 運営（パスワード）   /f/<合言葉> … 事業所（専用リンク）   /m/<番号> … 来る方が見る手順書
"""
import base64
import contextlib
import logging
import re
import secrets
import threading

import segno
from fastapi import Body, Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path

from . import config, draft, media, movie, news, people, pipeline, store, views, voice, words

HERE = Path(__file__).parent
log = logging.getLogger("manual-maker")
FILE = re.compile(r"^[a-z0-9-]{3,60}\.(jpg|mp4)$")
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data: blob:; media-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'; ")


@contextlib.asynccontextmanager
async def lifespan(_):
    config.DATA.mkdir(parents=True, exist_ok=True)
    if config.ADMIN_GENERATED:
        print(f"\n  管理画面のログイン  ユーザー名: admin  パスワード: {config.ADMIN_PASSWORD}\n", flush=True)
    pipeline.start()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"))
T = Jinja2Templates(directory=HERE / "templates")


@app.middleware("http")
async def headers(req: Request, call_next):
    # ほかのサイトから勝手に操作させない
    if req.method not in ("GET", "HEAD") and (o := req.headers.get("origin")) and \
            o.split("://")[-1] not in (req.headers.get("host"), config.BASE_URL.split("://")[-1] or None):
        return Response("forbidden", 403)
    r = await call_next(req)
    r.headers["Content-Security-Policy"] = CSP + ("" if req.url.path.startswith("/m/") else "frame-ancestors 'self'")
    r.headers["Referrer-Policy"] = "same-origin"  # 専用リンクの合言葉を外へ渡さない
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Robots-Tag"] = "noindex, nofollow"
    if not req.url.path.startswith("/static"):
        r.headers.setdefault("Cache-Control", "private, no-store")
    return r


@app.exception_handler(KeyError)
async def not_found(req, _):
    return T.TemplateResponse(req, "message.html", {"title": "ページが見つかりません", "text": "リンクが正しいか、もう一度確かめてください。"}, 404)


def base(req: Request) -> str:
    return config.BASE_URL or str(req.base_url).rstrip("/")


@app.get("/", response_class=HTMLResponse)
def home(req: Request):
    return T.TemplateResponse(req, "message.html", {"title": "お手伝いずかん", "text": "事業所の方は、お渡しした専用リンクを開いてください。", "home": True})


# --- 運営 ---
def admin(req: Request):
    try:
        user, pw = base64.b64decode(req.headers.get("authorization", "").removeprefix("Basic ")).decode().split(":", 1)
    except ValueError:
        user = pw = ""
    if not (user == "admin" and secrets.compare_digest(pw.encode(), config.ADMIN_PASSWORD.encode())):
        raise HTTPException(401, "login required", {"WWW-Authenticate": 'Basic realm="manual-maker"'})


@app.get("/admin", response_class=HTMLResponse, dependencies=[Depends(admin)])
def admin_page(req: Request):
    f, ms = store.facilities(), [m for m in store.manuals() if m["status"] != "uploading"]
    return T.TemplateResponse(req, "admin.html", {"facilities": views.facilities(f, ms, base(req)), "free": pipeline.disk_free_gb(), "keep": config.KEEP_DAYS,
                                                  "manuals": [views.row(m, base(req), f.get(m["facility"], {}).get("name", "")) for m in ms]})


@app.post("/admin/facilities", dependencies=[Depends(admin)])
def admin_add(name: str = Form(min_length=1, max_length=60)):
    store.add_facility(name.strip())
    return RedirectResponse("/admin", 303)


# --- 事業所 ---
def facility(token: str) -> dict:
    f = store.facilities().get(token)
    if not f:
        raise KeyError(token)
    return f


def own(token: str, mid: str) -> dict:
    facility(token)
    m = store.load(mid)
    if m["facility"] != token:
        raise KeyError(mid)
    return m


@app.get("/f/{token}", response_class=HTMLResponse)
def facility_page(req: Request, token: str):
    return T.TemplateResponse(req, "facility.html", {"f": facility(token), "token": token,
                                                     "manuals": [views.row(m, base(req)) for m in store.manuals(token) if m["status"] != "uploading"]})


@app.get("/f/{token}/new", response_class=HTMLResponse)
def new_page(req: Request, token: str):
    return T.TemplateResponse(req, "new.html", {"f": facility(token), "token": token, "keep": config.KEEP_DAYS,
                                                "minutes": config.MAX_MINUTES, "max_bytes": config.MAX_BYTES})


@app.post("/f/{token}/manuals")
def create(token: str, job: str = Body("", max_length=60), ask: str = Body("", max_length=120)):
    facility(token)
    if pipeline.disk_free_gb() < 5:
        raise HTTPException(507, "保存場所がいっぱいです。運営にお知らせください。")
    return {"id": store.create(token, {"job": job.strip(), "ask": ask.strip()})["id"]}


@app.put("/f/{token}/manuals/{mid}/files/{n}")
async def upload(req: Request, token: str, mid: str, n: int):
    m = own(token, mid)
    if m["status"] != "uploading" or not 0 <= n < 20:
        raise HTTPException(409, "この手順書にはもう動画を足せません。")
    src = store.folder(mid) / "src"
    src.mkdir(exist_ok=True)
    dst, size = src / f"{n:02d}", 0
    with dst.open("wb") as f:
        async for chunk in req.stream():
            size += len(chunk)
            if size > config.MAX_BYTES:
                break
            f.write(chunk)
    if size > config.MAX_BYTES:
        dst.unlink()
        raise HTTPException(413, "動画が大きすぎます。短く分けて送ってください。")
    try:
        media.container(dst)
    except media.MediaError:
        dst.unlink()
        raise HTTPException(415, "動画として読み取れないファイルです。スマホで撮った動画を選んでください。")
    return {"size": size}


@app.post("/f/{token}/manuals/{mid}/start")
def start(token: str, mid: str):
    m = own(token, mid)
    if m["status"] != "uploading" or not any((store.folder(mid) / "src").glob("*")):
        raise HTTPException(409, "動画が届いていません。")
    store.update(mid, status="queued")
    pipeline.jobs.put(("make", mid))
    return {}


@app.post("/f/{token}/manuals/{mid}/retry")
def retry(token: str, mid: str):
    m = own(token, mid)
    if m["status"] != "failed":
        raise HTTPException(409)
    store.update(mid, status="queued", error="")
    pipeline.jobs.put(("render" if m["draft"] else "make", mid))
    return {}


@app.get("/f/{token}/news")
def news_now(token: str):
    facility(token)
    return {"items": news.latest()["items"]}


@app.get("/news/{name}")
def news_picture(name: str):
    p = config.DATA / "news" / name
    if not re.fullmatch(r"[0-9a-f]{20}\.jpg", name) or not p.exists():
        raise HTTPException(404)
    return FileResponse(p, headers={"Cache-Control": "private, max-age=86400"})


@app.get("/f/{token}/manuals/{mid}/status")
def status(token: str, mid: str):
    m = own(token, mid)
    return {k: m.get(k) for k in ("status", "progress", "error", "media", "digest")} | {"made": m.get("digest_sound"),
        "busy": bool(m.get("render_busy") or m.get("render_wanted")), "changed": store.changed(m), "warnings": draft.warnings(m["draft"]) if m["draft"] else []}


@app.get("/f/{token}/manuals/{mid}", response_class=HTMLResponse)
def manual_page(req: Request, token: str, mid: str):
    m = own(token, mid)
    if m["status"] != "ready":
        return T.TemplateResponse(req, "progress.html", {"m": m, "token": token, "f": facility(token)})
    url = f"{base(req)}/m/{m['public_id']}"
    data = {"draft": m["draft"], "media": m["media"], "digest": m["digest"], "blur": m["blur_faces"], "sound": sound_of(m), "made": m.get("digest_sound"), "video": m["video"],
            "videoDeleted": m["video_deleted"], "published": m["published_at"], "changed": store.changed(m), "url": url, "warnings": draft.warnings(m["draft"]), "words": m.get("words", {})}
    return T.TemplateResponse(req, "edit.html", {"m": m, "token": token, "f": facility(token), "data": data, "url": url, "qr": code(url)})


def tidy(new: dict, dur: float) -> dict:
    """画面から届いた下書きを、動画の長さに合わせ、書きかけの行を取り除く。"""
    for s in new["steps"]:
        s["start"] = min(s["start"], max(0, dur - 1))
        s["end"] = min(max(s["end"], s["start"] + 1), s["start"] + 30, dur)
        s["photo"] = min(s["photo"], max(0, dur - .2))
        s["masks"] = [x for x in map(draft.clean_mask, s["masks"]) if x]
        s["checks"] = [x.strip() for x in s["checks"] if x.strip()]
    new["staff_only"] = [x.strip() for x in new["staff_only"] if x.strip()]  # 足したまま書かなかった行は残さない
    new["items"] = [x for x in new["items"] if x["name"].strip()]
    new["yomi"] = [x for x in new["yomi"] if x["word"].strip() and x["read"].strip()]
    return new


@app.put("/f/{token}/manuals/{mid}/draft")
def save(token: str, mid: str, d: draft.Draft, blur: bool = True, voice: bool = True, bgm: bool = True):
    with store.LOCK:
        m = own(token, mid)
        if m["status"] != "ready":
            raise HTTPException(409, "まだ準備中です。")
        new = d.model_dump()
        if len({s["id"] for s in new["steps"]}) != len(new["steps"]):
            raise HTTPException(422, "手順の番号が重なっています。")
        new = tidy(new, m["video"]["duration"])
        _apply(m, new, blur, {"voice": voice, "bgm": bgm})
    return {"warnings": draft.warnings(new)}


def sound_of(m) -> dict:
    """解説動画に入れる音。"""
    return {"voice": True, "bgm": True} | m.get("sound", {})


def _apply(m, new, blur, sound):
    look = lambda d: [(s["start"], s["end"], s["photo"], s["masks"]) for s in d["steps"]]
    cut = look(new) != look(m["draft"])
    changed = cut or movie.script(new) != movie.script(m["draft"]) or blur != m["blur_faces"] or sound != sound_of(m)
    if cut and m["video_deleted"]:
        raise HTTPException(409, "保存期間が過ぎて動画が消えているため、写真と動画は変更できません。")
    store.update(m["id"], draft=new, blur_faces=blur, sound=sound, **({"render_wanted": True} if changed else {}))
    if changed:
        pipeline.jobs.put(("render", m["id"]))


_answering = threading.Lock()


@app.post("/f/{token}/manuals/{mid}/answers")
def answers(token: str, mid: str):
    """職員の答えを AI が手順書に書き入れる。"""
    m = own(token, mid)
    if not draft.unread(m["draft"]):
        raise HTTPException(409, "答えを1つ以上書いてください。")
    with _answering:
        try:
            new = draft.apply_answers(m["draft"])
        except draft.DraftError as e:
            raise HTTPException(502, str(e)) from e
        new["yomi"] = voice.check(movie.narration(new), new.get("yomi", []))
    with store.LOCK:
        now = own(token, mid)
        if now["draft"] != m["draft"]:
            raise HTTPException(409, "反映している間に内容が変わりました。もう一度押してください。")
        _apply(now, new, now["blur_faces"], sound_of(now))
    return {"draft": new, "warnings": draft.warnings(new)}


_words = threading.Semaphore(4)  # 同時に訳す数


def _lang(code: str) -> str:
    if code not in words.LANGS:
        raise HTTPException(404)
    return code


def _keep(token, mid, code, new):
    """1 つの言葉の訳だけを書き換える。ほかの言葉を同時に訳していても、消し合わない。"""
    with store.LOCK:
        m = own(token, mid)
        w = {k: v for k, v in m.get("words", {}).items() if k != code} | ({code: new} if new else {})
        m = store.update(mid, words=w)
    return {"words": w, "changed": store.changed(m)}


@app.post("/f/{token}/manuals/{mid}/words/{code}")
def translate(token: str, mid: str, code: str):
    """まだ訳していない文を、その言葉に訳す。"""
    m = own(token, mid)
    if m["status"] != "ready":
        raise HTTPException(409, "まだ準備中です。")
    with _words:
        try:
            new = words.translate(m["draft"], _lang(code), m.get("words", {}).get(code, {}))
        except draft.DraftError as e:
            raise HTTPException(502, str(e)) from e
    if not m.get("cues"):
        store.update(mid, render_wanted=True)
        pipeline.jobs.put(("render", mid))  # 字幕の時刻を残していなかったころの動画。動画は作り直さず、時刻だけ出す
    return _keep(token, mid, code, new)


@app.put("/f/{token}/manuals/{mid}/words/{code}")
def reword(token: str, mid: str, code: str, text: dict[str, str] = Body(max_length=400)):
    """人が直した訳。空にした文は、まだ訳していない文にもどる。"""
    return _keep(token, mid, _lang(code), {k: v.strip()[:2000] for k, v in text.items() if v.strip()})


@app.delete("/f/{token}/manuals/{mid}/words/{code}")
def unword(token: str, mid: str, code: str):
    return _keep(token, mid, _lang(code), None)


@app.post("/f/{token}/manuals/{mid}/publish")
def publish(token: str, mid: str, checks: list[bool] = Body(embed=True)):
    m = own(token, mid)
    if m["status"] != "ready" or m.get("render_busy") or m.get("render_wanted"):
        raise HTTPException(409, "動画を作り直しています。終わってから、もう一度押してください。")
    if len(checks) != 3 or not all(checks):
        raise HTTPException(422, "3つの確認にチェックを入れてください。")
    store.publish(mid)
    return {}


@app.post("/f/{token}/manuals/{mid}/unpublish")
def unpublish(token: str, mid: str):
    own(token, mid)
    store.unpublish(mid)
    return {}


@app.post("/f/{token}/manuals/{mid}/delete")
def delete(token: str, mid: str):
    own(token, mid)
    store.delete(mid)
    return {}


@app.get("/f/{token}/manuals/{mid}/frame")
def frame(token: str, mid: str, t: float, blur: bool = True):
    seen = {float(k): v for k, v in own(token, mid).get("seen", {}).items()} if blur else {}
    try:
        img = media.safe_frame(store.folder(mid) / "video.mp4", t, blur, more=people.at(seen, t))
        return Response(media.jpeg(img, 960, 80), media_type="image/jpeg")
    except media.MediaError as e:
        raise HTTPException(404) from e


@app.get("/f/{token}/manuals/{mid}/video")
def video(token: str, mid: str):
    own(token, mid)
    return _file(store.folder(mid), "video.mp4")


@app.get("/f/{token}/manuals/{mid}/media/{name}")
def draft_media(token: str, mid: str, name: str):
    own(token, mid)
    return _file(store.folder(mid) / "out", name)


@app.get("/f/{token}/manuals/{mid}/text")
def text(req: Request, token: str, mid: str):
    m = own(token, mid)
    return Response(draft.markdown(m["draft"], f"{base(req)}/m/{m['public_id']}"), media_type="text/plain; charset=utf-8")


@app.get("/f/{token}/manuals/{mid}/preview", response_class=HTMLResponse)
def preview(req: Request, token: str, mid: str):
    m = own(token, mid)
    return _manual(req, m["draft"], m["media"], m["digest"], facility(token)["name"], f"/f/{token}/manuals/{mid}/media", m["public_id"], tall(m), True, m.get("digest_sound"), m.get("words"), m.get("cues"))


# --- 来る方が見る手順書 ---
def _file(folder: Path, name: str):
    p = folder / name
    if not FILE.match(name) or not p.exists():
        raise HTTPException(404)
    return FileResponse(p)


def code(url: str) -> str:
    return segno.make(url, error="m").svg_data_uri(border=1)


def tall(m) -> bool:
    return m["video"]["h"] > m["video"]["w"]


def _manual(req, d, files, digest, name, media_base, pid, is_tall=False, is_preview=False, sound=None, said=None, cues=None):
    url = f"{base(req)}/m/{pid}"
    lang = {"words": words.used(d, said or {}), "cues": cues or [], "preview": is_preview}
    return T.TemplateResponse(req, "manual.html", {"d": d, "files": files, "digest": digest, "name": name, "media": media_base, "url": url, "tall": is_tall, "sound": sound or {}, "credit": voice.CREDIT, "lang": lang,
                                                   "preview": is_preview, "qr": code(url), "origin": base(req)})


@app.get("/m/{pid}", response_class=HTMLResponse)
def manual(req: Request, pid: str):
    p, folder = store.public(pid)
    return _manual(req, p["draft"], p["media"], p["digest"], p["facility"], f"/m/{pid}/media", pid, p.get("tall", False), False, p.get("digest_sound"), p.get("words"), p.get("cues"))


@app.get("/m/{pid}/media/{name}")
def manual_media(pid: str, name: str):
    _, folder = store.public(pid)
    return _file(folder, name)
