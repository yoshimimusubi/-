"""スケッターだより。公式サイトの体験レポートと、公式 note の新しい記事を集める。

待っている画面で流す。6 時間ごとに取り直し、取れないときは前に集めたもの（なければ空）を返す。
出すのは事業所の名前・地域・短い抜き書きだけ。書いた人の名前は出さず、人の名前らしい言葉がある文も使わない。続きは公式のページで読んでもらう。
"""
import email.utils
import hashlib
import html
import json
import logging
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, draft, media

log = logging.getLogger("manual-maker.news")
SITE, NOTE = "https://www.sketter.jp", "https://note.com/sketter/rss"
HOURS, REPORTS, NOTES = 6, 6, 3
JST = timezone(timedelta(hours=9))
_busy = threading.Lock()


def grab(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; manual-maker)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(8_000_000)


def plain(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


KANA = re.compile(r"([ぁ-んー]{2,6}|[A-Za-zＡ-Ｚａ-ｚ]+)(?:さん|くん|さま)")
FAMILY = ("みな", "たく", "ばあ", "じい", "かあ", "とう", "ねえ", "にい", "おば", "おじ", "ぞく", "ひと", "かた", "おや")


def named(s: str) -> bool:
    """人の名前らしい言葉があるか。公式の記事に出ている名前も、ここでは使わない。"""
    return any(not m[1].endswith(FAMILY) for m in KANA.finditer(s)) or any(not (m[1] or m[2]).endswith(tuple(draft.NOT_NAME)) for m in draft.NAME.finditer(s))


def excerpt(s: str, size: int) -> str:
    """名前のない文だけを、はじめから size 字くらいまで。"""
    out = ""
    for x in re.findall(r"[^。！？!?]+[。！？!?]*", s):
        x = x.strip()
        if named(x) or not x:
            continue
        if out and len(out) + len(x) > size:
            break
        out += x
        if len(out) >= size:
            break
    return out if len(out) <= size else out[:size - 1] + "…"


def _in(cls: str, h: str, tag: str) -> str:
    m = re.search(rf'<{tag}\b[^>]*class="[^"]*\b{cls}(?:\s[^"]*)?"[^>]*>(.*?)</{tag}>', h, re.S)
    return plain(m[1]) if m else ""


def reports(n: int = REPORTS) -> list[dict]:
    page, out, seen = grab(f"{SITE}/reports").decode("utf-8", "replace"), [], set()
    for rid in dict.fromkeys(re.findall(r'href="/reports/(\d+)"', page)):
        if len(out) >= n or len(seen) >= n * 3:
            break
        h = grab(f"{SITE}/reports/{rid}").decode("utf-8", "replace")
        seen.add(rid)
        host = h[h.find('class="report-host-area"'):]
        place, title = _in("report-host__hostname", host, "h3"), _in("report-title", h, "h1")
        text = excerpt(_in("report-content__body", h, "p"), 84)
        around = re.search(r'report-host__area-host-type"[^>]*>(.*?)</div>', host, re.S)
        area, _, kind = (x.strip() for x in plain(around[1]).partition("/")) if around else ("", "", "")
        when = _in("report-published-at", h, "span")
        # 短すぎるもの、名前らしい言葉のある題、同じ事業所は飛ばす
        if not place or len(text) < 24 or not title or named(title) or place in {o["place"] for o in out}:
            continue
        out.append({"kind": "report", "place": place, "area": area, "type": "" if kind.startswith("その他") else kind, "title": title, "text": text, "url": f"{SITE}/reports/{rid}", "at": when.replace("/", "-")})
    return out


def notes(n: int = NOTES) -> list[dict]:
    out = []
    for it in ET.fromstring(grab(NOTE)).iter("item"):
        d = it.findtext("description") or ""
        url, title = it.findtext("link") or "", plain(it.findtext("title") or "")
        if not url.startswith("https://note.com/sketter/") or not title:
            continue
        img = it.findtext("{http://search.yahoo.com/mrss/}thumbnail") or (re.search(r'<img src="([^"]+)"', d) or ["", ""])[1]
        at = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(JST)
        text = excerpt(plain(" ".join(re.findall(r"<p\b[^>]*>(.*?)</p>", d, re.S))), 84)
        out.append({"kind": "note", "title": title, "text": text, "url": url, "at": f"{at:%Y-%m-%d}", "img": html.unescape(img)})
        if len(out) == n:
            break
    return out


def numbers() -> list[dict]:
    def count(path):
        m = re.search(r"([\d,]{2,})\s*件", plain(re.sub(r"<(script|style)\b.*?</\1>", "", grab(SITE + path).decode("utf-8", "replace"), flags=re.S)))
        return int(m[1].replace(",", "")) if m else 0
    a, b = count("/reports"), count("/events")
    return [{"kind": "num", "reports": a, "events": b, "url": SITE + "/events", "at": f"{datetime.now(JST):%Y-%m-%d}"}] if a and b else []


def insta() -> list[dict]:
    """公式 Instagram の投稿。自動では集めず、運営が data/insta.json に書いたもの（title・text・url・at）を出す。"""
    p = config.DATA / "insta.json"
    return [{"kind": "insta", **{k: str(x.get(k, "")) for k in ("title", "text", "url", "at")}} for x in json.loads(p.read_text("utf-8"))[:3]] if p.exists() else []


def picture(url: str, folder: Path) -> str:
    """記事の見出しの写真を、手元に置く。人の顔が写っているものは使わず、手描きの絵にまかせる。"""
    if not url.startswith("https://assets.st-note.com/"):
        return ""
    name = hashlib.sha256(url.encode()).hexdigest()[:20] + ".jpg"
    if not (folder / name).exists():
        import io

        import numpy as np
        from PIL import Image
        im = Image.open(io.BytesIO(grab(url))).convert("RGB")
        im.thumbnail((800, 800))
        if media.faces(np.asarray(im)[:, :, ::-1].copy()):
            return ""
        folder.mkdir(parents=True, exist_ok=True)
        im.save(folder / name, quality=82)
    return name


def collect(folder: Path) -> dict:
    items = []
    for f in (reports, notes, insta, numbers):
        try:
            items += f()
        except Exception as e:  # 片方が止まっていても、もう片方は出す
            log.warning("%s: %s", f.__name__, e)
    for i in items:
        if i.get("img"):
            try:
                i["img"] = picture(i["img"], folder)
            except Exception as e:
                log.warning("picture: %s", e)
                i["img"] = ""
    return {"at": int(time.time()), "items": items}


def _refresh():
    if not _busy.acquire(blocking=False):
        return
    try:
        d = config.DATA / "news"
        new, old = collect(d), _read()
        if not new["items"]:  # 取れなかった。1 時間たったら、もう一度
            new = {"at": int(time.time()) - (HOURS - 1) * 3600, "items": old["items"]}
        d.mkdir(parents=True, exist_ok=True)
        (d / "now.tmp").write_text(json.dumps(new, ensure_ascii=False), "utf-8")
        (d / "now.tmp").replace(d / "now.json")
        for p in d.glob("*.jpg"):
            if p.name not in {i.get("img") for i in new["items"]}:
                p.unlink(missing_ok=True)
    finally:
        _busy.release()


def _read() -> dict:
    try:
        return json.loads((config.DATA / "news/now.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {"at": 0, "items": []}


def latest() -> dict:
    """いま手元にあるもの。古ければ、裏で取り直す。"""
    now = _read()
    if config.NEWS and time.time() - now["at"] > HOURS * 3600:
        threading.Thread(target=_refresh, daemon=True).start()
    return now
