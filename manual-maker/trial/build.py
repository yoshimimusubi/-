"""お試し版のページを組み立てる。画面は app/ のひな形をそのまま使い、サーバーとのやりとりだけを差し替える。

    python trial/build.py 出力先のフォルダ
"""
import io
import re
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

HERE = Path(__file__).resolve().parent
APP = HERE.parent / "app"
sys.path.insert(0, str(APP))
import studio  # noqa: E402
BUNNY = "https://registry.npmjs.org/mediabunny/-/mediabunny-1.66.8.tgz"  # 動画を端末の中で軽くする部品（MPL-2.0）
F = {"name": "自分だけが使えるお試し版"}

env = Environment(loader=FileSystemLoader(APP / "templates"), autoescape=True)
env.filters["tojson"] = lambda x: "null"
icons = (APP / "templates/_icons.html").read_text("utf-8").split("#}", 1)[1].strip()


def once(text, a, b, n=1):
    assert text.count(a) == n, (a, text.count(a))
    return text.replace(a, b)


def part(name, **c):
    """ひな形を 1 枚描いて、上の帯（site）と中身に分ける。"""
    h = env.get_template(name).render(f=F, token="t", **c).split("<body", 1)[1].split(">", 1)[1].rsplit("</body>", 1)[0]
    h = re.sub(r"<script.*?</script>", "", once(h, icons, ""), flags=re.S).replace("/static/", "")
    h = h.replace('href="/f/t/new"', 'href="#new"').replace('href="/f/t"', 'href="#list"')
    site = re.search(r'<header class="site">.*?</header>', h, re.S)
    return (site[0] if site else ""), (h.replace(site[0], "") if site else h).strip()


def page():
    desk = env.get_template("_studio.html").render(f=F).replace("/static/", "")
    town = env.get_template("_town.html").render()

    site, new = part("new.html", max_bytes=0, minutes=10, keep=0)
    new = once(new, '<button class="primary big" id="go">手順書を作る</button>', '<button class="primary big" id="go">動画を送る</button>')
    new = once(new, '<div class="field"><label for="job">', '<div class="field"><label for="site">事業所の名前<small>空欄でもかまいません</small></label><input id="site" maxlength="60" placeholder="例：ひだまりの家"></div>\n<div class="field"><label for="job">')
    new = once(new, "<b>動画を送っています</b><br>", '<b id="what">動画を準備しています</b><br>')
    new = once(new, "</form>", f"""<div class="arrived" id="arrived" hidden><h2>動画が届きました</h2>
<p>ボタンを押すと Claude に知らせて、手順書を作りはじめます。確認の画面が出たら、許可してください。</p><button type="button" class="primary big" id="start">{icon("send")}手順書を作ってもらう</button></div>
</form>""")
    new = re.sub(r'<details><summary>動画を消す時期</summary>.*?</details>', "<details><summary>動画を消す時期</summary><p>送った動画は、自分だけが開けるこのページの中に残ります。手順書を削除すると、動画もいっしょに消えます。</p></details>", new, flags=re.S)
    assert "自分だけが開ける" in new

    m = {"id": "t", "status": "queued", "progress": 0, "form": {"job": ""}, "draft": {"title": "", "steps": []}, "video": {"h": 1, "w": 2}, "error": ""}
    _, wait = part("progress.html", m=m)
    wait = re.sub(r'<div id="prog"[^>]*>', "<div>", wait, count=1)
    wait = once(wait, "数分かかります。<b>この画面は閉じても大丈夫です。</b>", '<span id="long"></span><b>この画面は閉じても大丈夫です。</b>')
    wait = once(wait, '<ol class="stages"', f"""<div id="nudge" hidden><h2></h2><p>この文を、Claude とのチャットに貼り付けて送ってください。それで始まります。</p><p class="phrase" id="phrase"></p>
<p class="acts"><button type="button" class="primary" id="say" data-copy="" data-done="コピーしました。チャットに貼り付けてください。">{icon("copy")}文をコピー</button><button type="button" id="tellagain">ここから知らせる</button></p></div>
""" + '<ol class="stages"')

    _, check = part("edit.html", m=m, url="", qr="", data={})
    check = re.sub(r'<a class="btn ico" href="#list" aria-label="[^"]*">(.*?)</a>', r'<button type="button" class="ico" data-back aria-label="手順書の一覧にもどる">\1</button>', check, count=1)
    check = re.sub(r'<a class="btn" href="/f/t[^"]*"[^>]*id="preview">(.*?)</a>', r'<button type="button" class="btn" id="preview">\1</button>', check, count=1)
    check = check.replace(' data-base="/f/t/manuals/t"', "")
    check = once(check, "文を直すと、動画も自動で作り直します。", "文を直したら、動画も作り直せます。")
    check = once(check, '<div class="sound">', '<div class="acts" id="redo" hidden><p>直した内容は、まだ動画に入っていません。</p><button type="button">この内容で動画を作り直す</button></div>\n<div class="sound">')
    check = once(check, "<h2>公開する</h2><p>公開すると、リンクを知っている人が見られるようになります。検索には出ません。</p>",
                 "<h2>手順書のページを作る</h2><p>来る方に渡す、専用のページを作ります。はじめは自分だけが見られます。だれに見せるかは、あとで選べます。</p>")
    check = once(check, "<span>公開する</span>", "<span>ページを作る</span>")
    check = once(check, "公開までの流れ", "ページができるまでの流れ", 2)
    check = once(check, "<p><b>公開中です</b></p>", "<p><b>ページができています</b><br>渡すときは、開いた画面の「共有」で、見られる人を選んでください。</p>")
    check = re.sub(r'<button type="button" class="small quiet" id="unpub">.*?</button>', "", check)
    check = once(check, "ぼかしたい所を、写真の上でなぞって囲みます。同じ場所が動画でもぼけます。", "ぼかしたい所を、写真の上でなぞって囲みます。同じ場所が動画でもぼけます。顔は、できあがりで自動でぼかします（この画面では、まだぼけていません）。")

    check = once(check, '<p class="end"><button type="button" class="quiet danger" id="del">', """<section class="sec" id="paper"><span class="a4" hidden><img alt=""></span><div><header><h2>紙や画像でも渡す</h2><p>見た目と色を選んで、A4のPDF、スマホ用の画像、町の人が案内する「動く手順書」にできます。英語やベトナム語などにも訳せます。</p></header><a class="btn" href="#">見た目を選ぶ</a></div></section>
<p class="end"><button type="button" class="quiet danger" id="del">""")

    out = (HERE / "shell.html").read_text("utf-8")
    out = once(out, "<!--SITE-->", site, 3)
    for k, v in dict(ICONS=icons, STUDIO=desk, TOWN=town, NEW=new, WAIT=wait, CHECK=check).items():
        out = once(out, f"<!--{k}-->", v)
    out = out.replace("手順書の一覧", "手順書の棚")
    assert "/f/t" not in out and "公開" not in check.split('<dialog')[0].replace("公開の前", ""), re.findall(".{30}(?:/f/t|公開).{20}", out)
    return out


def icon(n):
    return f'<svg class="i" aria-hidden="true"><use href="#i-{n}"/></svg>'


def editor():
    """app/static/edit.js の「サーバーとのやりとり」を、呼び出し側から渡すものに替える。"""
    e = (APP / "static/edit.js").read_text("utf-8")
    e = once(e, 'const $ = (i) => document.getElementById(i), base = $("app").dataset.base, S = JSON.parse($("data").textContent), D = S.draft;',
             'const $ = (i) => root.querySelector("#" + i), D = S.draft, server = my.server;')
    cut = lambda a, b, new="": e[:e.index(a)] + new + e[e.index(b):]
    e = cut("// --- サーバーとのやりとり", "const el = (tag")
    e = once(e, 'addEventListener("beforeunload", (e) => dirty && e.preventDefault());\n', "")
    e = e.replace("document.querySelectorAll(", "root.querySelectorAll(").replace("document.querySelector(", "root.querySelector(")
    e = once(e, 'if (s.status === "failed") return location.reload();\n', "\n")
    e = once(e, '$("shot").src = server.frame(cur.photo);', 'const t = cur.photo; server.frame(t).then((u) => { if (cur.photo === t) $("shot").src = u; }, () => st0.classList.remove("load"));')
    e = once(e, 'location.href = base.split("/manuals")[0];', "")
    e = cut('const seen = "mm-seen" + base;', "const state = () =>", "let played = !!S.played;\n")
    e = once(e, 'try { localStorage.setItem(seen, "1"); } catch {}', "S.played = true;")
    e = cut('$("unpub").onclick', '$("del").onclick')
    e = cut('const see = async (code)', '$("blur").checked', 'const see = async (code) => { await keepWords(true).catch(() => {}); await flush().catch(() => {}); reading = null; $("tongue").close(); my.preview(code); };\n$("preview").onclick = async () => { await flush().catch(() => {}); my.preview(); };\n')
    for a, b in (('live: "公開中", stale: "公開中・直しあり"', 'live: "ページあり", stale: "ページあり・直しあり"'), ('"直した内容で公開しなおす" : "公開する"', '"直した内容でページを新しくする" : "ページを作る"'),
                 ('live ? "公開しなおす" : "公開へ進む"', 'live ? "ページを新しくする" : "ページ作りへ進む"'), ('"公開の前に、もう一度見てください"', '"ページを作る前に、もう一度見てください"'),
                 ('toast("公開しました。リンクを渡せば、だれでも見られます。");', "")):
        e = once(e, a, b)
    left = re.findall(r".*(?:\bbase\b|location|localStorage|document\.get|公開[^の]).*", re.sub(r"//.*", "", e))
    assert not left, left
    return "// 手順書メーカーの app/static/edit.js から、trial/build.py が作ったもの\nviews.check = (root, S, my) => " + e.rstrip()[:-1] + "return flush;\n};\n"


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(), "utf-8")
    (out / "edit.js").write_text(editor(), "utf-8")
    for n in ("trial.js", "trial.css", "shrink.js"):
        shutil.copy(HERE / n, out / n)
    for n in ("app.css", "manual.css", "town.css", "words.js", "lang.js", "ui-words.js", "tongue.js", "tongue.css", "ui.js", "pen.js", "town.js", "news.js", "sketter.png", "icon.png", "icons-LICENSE.txt"):
        shutil.copy(APP / "static" / n, out / n)
    (out / "studio.js").write_text(studio.bundle(), "utf-8")
    shutil.rmtree(out / "studio", ignore_errors=True)
    (out / "studio").mkdir()
    for f in studio.DIR.iterdir():
        if f.suffix != ".js" or f.stem not in studio.PARTS:
            shutil.copy(f, out / "studio" / f.name.replace(".md", ".txt"))
    if not (out / "mediabunny.js").exists():
        with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(BUNNY, timeout=60).read())) as t:
            (out / "mediabunny.js").write_bytes(t.extractfile("package/dist/bundles/mediabunny.min.mjs").read())
            (out / "mediabunny-LICENSE.txt").write_bytes(t.extractfile("package/LICENSE").read())
    print(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
