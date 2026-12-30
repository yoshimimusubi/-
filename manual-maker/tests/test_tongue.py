"""画面の言葉の切り替え（ui-words.js・tongue.js・_tongue.html）。画面に文を足して、訳を書き忘れたときに気づけるようにする。"""
import ast
import html
import json
import re
from pathlib import Path

import pytest

from test_app import client, made, no_real_ai, video  # noqa: F401 使う準備は、本体のテストと同じもの

APP = Path(__file__).parent.parent / "app"
HOLE = re.compile(r"\{([nwa])\d?\}")
JA = re.compile(r"[ぁ-んァ-ヶ一-龠々]")
KIND = {"n": r"([\d.,:]+)", "w": "(.+?)", "a": "(.+)"}


def table(name):
    s = (APP / "static" / name).read_text("utf-8")
    return json.loads(re.search(r"^const \w+ = (\{.*\});?\s*$", s, re.S | re.M)[1])


WORDS, UI = table("words.js"), table("ui-words.js")
FORMS = [(re.compile("".join(KIND[p[1]] if HOLE.fullmatch(p) else re.escape(p) for p in re.split(r"(\{[nwa]\d?\})", k)), re.S), [m[1] for m in HOLE.finditer(k)]) for k in UI if HOLE.search(k)]


def known(s):
    """tongue.js の find と同じ引き方で、訳があるか"""
    if s in UI or s in WORDS["labels"] or not JA.search(s):
        return True
    return any((m := r.fullmatch(s)) and all(h != "w" or known(m[i + 1]) for i, h in enumerate(hs)) for r, hs in FORMS)


def test_every_word_has_seven_translations():
    assert len(WORDS["langs"]) == 7
    for k, v in UI.items():
        assert len(v) == 7 and all(x.strip() for x in v), k
        assert k not in WORDS["labels"], f"words.js と重なっています: {k}"
        want = sorted(m[0] for m in HOLE.finditer(k))
        for x in v:
            assert sorted(set(m[0] for m in HOLE.finditer(x))) == want, (k, x)
            assert not re.search(r"[ぁ-んァ-ヶ]", x.replace("お手伝いずかん", "").replace("がら", "")), f"訳し残しがあります: {x}"


def test_choices_match_the_languages():
    t = (APP / "templates" / "_tongue.html").read_text("utf-8")
    assert re.findall(r'<option value="(\w+)"', t) == ["ja", *(x["code"] for x in WORDS["langs"])]


def shown(page):
    """画面に出る文。1つの文が <span class="nb"> や <br> で分けてあれば、つなげる"""
    t = re.sub(r"<(script|style|svg|template|textarea)\b.*?</\1>|<!--.*?-->", "", page, flags=re.S)
    t = re.sub(r'<label class="tongue".*?</label>', "", t, flags=re.S)
    for tag in ("span", "b", "h1", "h2", "a", "p"):
        t = re.sub(rf'<{tag}\b[^>]*translate="no".*?</{tag}>', "", t, flags=re.S)
    attrs = re.findall(r'\b(?:aria-label|placeholder|title|alt)="([^"]*)"', t)
    t = re.sub(r'<span class="nb">(.*?)</span>|<br>', r"\1", t, flags=re.S)
    return [html.unescape(x).strip() for x in [*attrs, *re.split(r"<[^>]*>", t)]]


def test_staff_pages_can_change_language(client, made):  # noqa: F811
    url0 = made[0]
    home = url0.split("/manuals")[0]
    ours = {"テスト園", "机ふき", "お手伝いずかん", "誰に伝えますか"}  # 事業所の名前、手順書の中身、道具の名前は訳さない
    for url in ("/", "/f/nobody", home, f"{home}/new", url0):
        page = client.get(url).text
        assert "data-tongue" in page and "/static/tongue.js" in page, url
        left = [s for s in shown(page.split("<body", 1)[1]) if JA.search(s) and s not in ours and not known(s)]
        assert not left, (url, left)


def test_language_starts_without_inline_script(client, made):  # noqa: F811
    """ページに直接書いたスクリプトは、安全の設定（CSP）で動かない。切り替えは data-start で始める"""
    url0 = made[0]
    for url in ("/", url0.split("/manuals")[0], url0):
        page = client.get(url).text
        assert re.search(r'<script src="/static/tongue\.js[^"]*" data-start>', page), url
        assert all("src=" in a or "application/json" in a for a in re.findall(r"<script\b([^>]*)>", page)), url


def test_guest_and_admin_pages_have_their_own(client, made):  # noqa: F811
    url0 = made[0]
    for page in (client.get("/admin", auth=("admin", "pw")).text, client.get(url0 + "/preview").text):
        assert "data-tongue" not in page and "ui-words.js" not in page


@pytest.mark.parametrize("name", ["main", "pipeline", "media", "store", "draft", "words"])
def test_messages_to_staff_are_translated(name):
    """画面に出るお知らせ（例外の文）にも訳があるか"""
    for n in ast.walk(ast.parse((APP / f"{name}.py").read_text("utf-8"))):
        if not isinstance(n, ast.Call) or getattr(n.func, "id", getattr(n.func, "attr", "")) not in ("HTTPException", "DraftError", "_fail"):
            continue
        for a in n.args:
            parts = a.values if isinstance(a, ast.JoinedStr) else [a]
            s = "".join(p.value if isinstance(p, ast.Constant) and isinstance(p.value, str) else "英語" if "['ja']" in ast.unparse(p) else "12" for p in parts)
            if JA.search(s):
                assert known(s), f"{name}.py {n.lineno}: {s}"
