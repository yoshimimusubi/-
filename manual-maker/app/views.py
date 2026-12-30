"""一覧の画面に出す内容をまとめる（状態・日付・次にすること）。"""
from datetime import datetime, timedelta, timezone

from . import store

JST = timezone(timedelta(hours=9))
LABEL = {"check": "確認待ち", "making": "作成中", "live": "公開中", "stale": "公開中・直しあり", "failed": "作れなかった"}


def day(t: float) -> str:
    d = datetime.fromtimestamp(t, JST)
    return f"{d.year}年{d.month}月{d.day}日" if d.year != datetime.now(JST).year else f"{d.month}月{d.day}日"


def state(m: dict) -> str:
    if m["status"] != "ready":
        return "failed" if m["status"] == "failed" else "making"
    if not m["published_at"]:
        return "check"
    return "stale" if store.changed(m) else "live"


def row(m: dict, base: str, facility: str = "") -> dict:
    s, href, d = state(m), f"/f/{m['facility']}/manuals/{m['id']}", m["draft"]
    left = sum(not q["done"] for q in d["questions"]) if d else 0
    note = {"check": f"答えてほしいことが{left}件あります。" if left else "内容を確かめて、公開してください。",
            "making": "数分かかります。画面を閉じても大丈夫です。", "live": "リンクを知っている人だけが見られます。",
            "stale": "直した内容は、まだ公開されていません。", "failed": m["error"] or "もう一度作れます。"}[s]
    first = (m.get("media") or {}).get(d["steps"][0]["id"]) if d else None
    return {"state": s, "group": "live" if s == "stale" else s, "label": LABEL[s], "note": note, "href": href, "facility": facility,
            "title": (d["title"] if d else m["form"].get("job")) or "新しい手順書", "when": day(m["created"]),
            "thumb": f"{href}/media/{first}.jpg" if first else "", "url": f"{base}/m/{m['public_id']}" if s in ("live", "stale") else ""}


def facilities(all_: dict, manuals: list[dict], base: str) -> list[dict]:
    """新しく作った順。リンクと、そのまま送れる案内文をつける。"""
    out = []
    for token, f in sorted(all_.items(), key=lambda x: -x[1].get("created", 0)):
        own, url = [m for m in manuals if m["facility"] == token], f"{base}/f/{token}"
        out.append({"token": token, "name": f["name"], "url": url, "count": len(own), "live": sum(bool(m["published_at"]) for m in own),
                    "last": day(max(m["created"] for m in own)) if own else "",
                    "new": not own and datetime.now().timestamp() - f.get("created", 0) < 86400,
                    "invite": f"{f['name']} ご担当者さま\n\n手順書を作る道具「お手伝いずかん」の専用ページをご用意しました。\nいつもの作業をスマホで話しながら撮って送ると、初めて来る方に向けた、写真と動画つきの手順書ができあがります。\n\n専用ページ：{url}\n\n"
                              "・このリンクを知っている人は、手順書を作ったり直したりできます。事業所の担当の方だけでお使いください。\n・利用者さんのお顔や、名札、名前の書いてある物は映さないでください。"})
    return out
