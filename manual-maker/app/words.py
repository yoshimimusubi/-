"""手順書を、ほかの言葉に訳す。

訳は「日本語の文 → 訳」の対応で持つ。文を直すと、その文だけが「まだ訳していない文」になり、続きを訳すときも、前の訳や人が直した訳は変わらない。
読める言葉・決まった文の訳・訳し方の決まりは static/words.js にまとめてある（来る方の画面の lang.js と、お試し版も同じものを使う）。
"""
import json
from pathlib import Path

from . import draft

_text = (Path(__file__).parent / "static" / "words.js").read_text("utf-8")
DATA = json.loads(_text[_text.index("const WORDS = ") + 14:].rstrip().rstrip(";"))
LANGS = {x["code"]: x for x in DATA["langs"]}
ONCE = 40  # 1 度に訳す文の数。長い手順書は分け、前の分の訳を見せて言葉をそろえる


class Row(draft.M):
    n: int
    text: str


class Rows(draft.M):
    rows: list[Row]


def texts(d: dict) -> list[str]:
    """来る方が読む文の全部。上から順に、同じ文は 1 度だけ。"""
    out = [d["title"], d["lead"], d["scope"], *(x for i in d["items"] for x in (i["name"], i["place"]))]
    out += [x for s in d["steps"] for x in (s["title"], s["text"], s["caution"], *s.get("checks", []))]
    return list(dict.fromkeys(x.strip() for x in out + [d["done_when"], d["ask"], *d["staff_only"]] if x.strip()))


def missing(d: dict, done: dict) -> list[str]:
    return [x for x in texts(d) if not done.get(x, "").strip()]


def used(d: dict, words: dict) -> dict:
    """いまの文に使われている訳だけ。言葉の並びはそろえる。"""
    now = texts(d)
    return {c: {x: words[c][x] for x in now if words[c].get(x, "").strip()} for c in LANGS if words.get(c)}


def translate(d: dict, code: str, done: dict) -> dict:
    """まだ訳していない文だけを訳し、前の訳に足して返す。"""
    done, left = dict(done), missing(d, done)
    for i in range(0, len(left), ONCE):
        part = left[i:i + ONCE]
        for _ in range(2):  # 抜けた行があれば、その行だけもう 1 度
            want = {n: x for n, x in enumerate(part, 1) if x not in done}
            if not want:
                break
            ask = {"手順書の文": texts(d), "done": [[x, done[x]] for x in texts(d) if x in done], "rows": [{"n": n, "text": x} for n, x in want.items()]}
            got = draft.ask(DATA["rules"].replace("{lang}", LANGS[code]["full"]), Rows, [{"type": "text", "text": json.dumps(ask, ensure_ascii=False)}])
            done |= {want[r["n"]]: r["text"].strip() for r in got["rows"] if r["n"] in want and r["text"].strip()}
        if any(x not in done for x in part):
            raise draft.DraftError(f"{LANGS[code]['ja']}に、うまく訳せませんでした。もう一度押してください。")
    return done
