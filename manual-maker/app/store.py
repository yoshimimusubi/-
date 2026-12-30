"""保存先。データベースは使わず、data/ の下に JSON と動画を置く。"""
import json
import os
import re
import secrets
import shutil
import threading
import time
from pathlib import Path

from . import words
from .config import DATA

LOCK = threading.RLock()
ID = re.compile(r"^[A-Za-z0-9_-]{6,64}$")


def _write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _read(path: Path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


# --- 事業所 ---
def facilities() -> dict:
    return _read(DATA / "facilities.json", {})


def add_facility(name: str) -> str:
    with LOCK:
        f = facilities()
        token = secrets.token_urlsafe(18)
        f[token] = {"name": name, "created": time.time()}
        _write(DATA / "facilities.json", f)
        return token


# --- 手順書 ---
def folder(mid: str) -> Path:
    if not ID.match(mid):
        raise KeyError(mid)
    return DATA / "manuals" / mid


def create(token: str, form: dict, mid: str | None = None) -> dict:
    m = {
        "id": mid or secrets.token_urlsafe(9), "public_id": secrets.token_urlsafe(9),
        "facility": token, "created": time.time(), "form": form,
        "status": "uploading", "progress": 0, "error": "",
        "draft": None, "blur_faces": True, "published_at": None, "video_deleted": False,
    }
    folder(m["id"]).mkdir(parents=True)
    with LOCK:
        _write(folder(m["id"]) / "manual.json", m)
        pub = _read(DATA / "public.json", {})
        pub[m["public_id"]] = m["id"]
        _write(DATA / "public.json", pub)
    return m


def load(mid: str) -> dict:
    with LOCK:
        m = _read(folder(mid) / "manual.json")
    if m is None:
        raise KeyError(mid)
    return m


def update(mid: str, **changes) -> dict:
    with LOCK:
        m = load(mid)
        m.update(changes)
        _write(folder(mid) / "manual.json", m)
        return m


def manuals(token: str | None = None) -> list[dict]:
    base = DATA / "manuals"
    out = [_read(p / "manual.json") for p in base.iterdir()] if base.exists() else []
    out = [m for m in out if m and (token is None or m["facility"] == token)]
    return sorted(out, key=lambda m: -m["created"])


def delete(mid: str):
    with LOCK:
        m = load(mid)
        pub = _read(DATA / "public.json", {})
        pub.pop(m["public_id"], None)
        _write(DATA / "public.json", pub)
        shutil.rmtree(folder(mid))


# --- 公開版（公開ボタンを押した時点の写し。編集中の内容は混ざらない） ---
def publish(mid: str):
    d = folder(mid)
    with LOCK:
        m = load(mid)
        new, old = d / "pub.new", d / "pub"
        shutil.rmtree(new, ignore_errors=True)
        shutil.copytree(d / "out", new)
        _write(new / "draft.json", {
            "draft": m["draft"], "media": m["media"], "digest": m["digest"], "digest_sound": m.get("digest_sound"),
            "words": words.used(m["draft"], m.get("words", {})), "cues": m.get("cues"), "facility": facilities().get(m["facility"], {}).get("name", ""),
            "tall": m["video"]["h"] > m["video"]["w"], "published_at": time.time()})
        shutil.rmtree(old, ignore_errors=True)
        new.rename(old)
        update(mid, published_at=time.time())


def changed(m: dict) -> bool:
    """公開したあとで、見える内容を直したか。"""
    if not m["published_at"]:
        return False
    pub = _read(folder(m["id"]) / "pub" / "draft.json", {})
    seen = lambda x: ({k: v for k, v in (x.get("draft") or {}).items() if k not in ("questions", "cuts")}, x.get("media"), x.get("digest"), words.used(x["draft"], x.get("words") or {}) if x.get("draft") else {})
    return seen(pub) != seen(m)


def unpublish(mid: str):
    with LOCK:
        shutil.rmtree(folder(mid) / "pub", ignore_errors=True)
        update(mid, published_at=None)


def public(pid: str) -> tuple[dict, Path]:
    mid = _read(DATA / "public.json", {}).get(pid)
    d = folder(mid) / "pub" if mid else None
    if not d or not (d / "draft.json").exists():
        raise KeyError(pid)
    return _read(d / "draft.json"), d
