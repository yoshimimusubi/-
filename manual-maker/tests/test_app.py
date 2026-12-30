"""動画処理は本物、文字起こしと AI だけ差し替えて、受け取りから公開までを通す。

実行: python -m pytest tests -q
"""
import json
import os
import re
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

os.environ.update(MM_DATA=tempfile.mkdtemp(), MM_ENGINE="api", MM_VOICE="off", MM_NEWS="off", MM_ADMIN_PASSWORD="pw", ANTHROPIC_API_KEY="test")

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import config, draft, media, movie, news, people, pipeline, sound, store, transcribe, voice, words
from app.main import app

AI = {
    "title": "机ふき", "lead": "机をふく仕事です。", "scope": "食堂の机をふく。", "minutes": 0,
    "items": [{"name": "布巾", "place": "流し"}],
    "steps": [
        {"title": "布巾をぬらす", "text": "布巾を水でぬらします。", "caution": "", "checks": ["しずくが落ちない。", " ", "たたんである", "三つ目"], "clip_start": 0.5, "clip_end": 3, "photo_at": 1,
         "name_labels": [{"frame": 0.4, "x": 32, "y": 18, "w": 32, "h": 18, "what": "名札"}]},
        {"title": "机をふく", "text": "机をふきます。", "caution": "", "checks": [], "clip_start": 3, "clip_end": 99, "photo_at": 99, "name_labels": []}],
    "done_when": "全部ふいたら終わり", "staff_only": ["食事の介助"],
    "questions": [{"kind": "missing", "text": "誰に伝えますか", "at": -1}], "cuts": []}


def fake_ask(system, model, content):
    return people.Found(boxes=[]).model_dump() if model is people.Found else draft.AiDraft.model_validate(AI).model_dump()


@pytest.fixture(autouse=True, scope="module")
def no_real_ai():
    mp = pytest.MonkeyPatch()
    real = people._look
    mp.setattr(people, "_look", lambda shots: real(shots) if draft.ask is not REAL_ASK else {t: [] for t, _, _ in shots})
    yield
    mp.undo()


REAL_ASK = draft.ask


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    p = tmp_path_factory.mktemp("v") / "a.mp4"
    media.run(["-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=6", "-f", "lavfi", "-i", "sine=d=6", "-pix_fmt", "yuv420p", str(p)])
    return p.read_bytes()


@pytest.fixture(scope="module")
def made(client, video):
    mp = pytest.MonkeyPatch()
    mp.setattr(transcribe, "transcribe", lambda *a, **k: [{"start": 0, "end": 6, "text": "机をふきます"}])
    mp.setattr(draft, "ask", fake_ask)
    token = store.add_facility("テスト園")
    base = f"/f/{token}/manuals"
    mid = client.post(base, json={"job": "", "ask": ""}).json()["id"]
    for n in range(2):
        assert client.put(f"{base}/{mid}/files/{n}", content=video).status_code == 200
    assert client.post(f"{base}/{mid}/start").status_code == 200
    wait(client, f"{base}/{mid}")
    mp.undo()
    return f"{base}/{mid}", mid


def wait(client, url):
    for _ in range(600):  # 1 分まで待つ。ほかの処理と重なると遅くなる
        s = client.get(url + "/status").json()
        if s["status"] == "failed":
            raise AssertionError(s["error"])
        if s["status"] == "ready" and not s["busy"]:
            return s
        time.sleep(.1)
    raise AssertionError("timeout")


def test_made(client, made):
    url, mid = made
    m = store.load(mid)
    assert 11.5 < m["video"]["duration"] < 12.6  # 2 本がつながっている
    assert m["draft"]["steps"][1]["end"] <= m["video"]["duration"]
    assert not (store.folder(mid) / "src").exists()  # 元の動画は残さない
    s = client.get(url + "/status").json()
    for name in [s["digest"], *[f"{k}.{e}" for k in s["media"].values() for e in ("jpg", "mp4")]]:
        assert client.get(f"{url}/media/{name}").status_code == 200
    clip = store.folder(mid) / "out" / f"{s['media']['s1']}.mp4"
    assert not media.probe(clip)["audio"]  # 声（名前など）は公開物に入れない
    assert client.get(url).status_code == client.get(url + "/preview").status_code == 200


def test_frame_for_editing_is_hidden_too(client, made):
    """「写真と動画をなおす」で見える場面にも、AI が見つけた人のぼかしがかかる。"""
    url, mid = made
    size = lambda: client.get(url + "/frame?t=2")
    plain = size()
    assert plain.status_code == 200 and plain.headers["content-type"] == "image/jpeg"
    store.update(mid, seen={"2.0": [[0, 0, 1, 1]]})
    hidden = size()
    assert hidden.status_code == 200 and len(hidden.content) < len(plain.content) / 2
    store.update(mid, seen={})


def test_checkpoints_reach_page_and_movie(client, made):
    """チェックポイントは 2 つまで。直すと、ページだけでなく解説動画も作り直される。"""
    url, mid = made
    m = store.load(mid)
    assert m["draft"]["steps"][0]["checks"] == ["しずくが落ちない", "たたんである"]
    page = client.get(url + "/preview").text
    assert page.count("チェックポイント") == 1 and "しずくが落ちない" in page
    assert "✓ たたんである" in client.get(url + "/text").text
    first, clips = m["digest"], m["media"]
    d = m["draft"]
    d["steps"][0]["checks"] = ["水がたれていない"]
    assert client.put(url + "/draft", json=d).status_code == 200
    s = wait(client, url)
    assert s["digest"] != first and s["media"] == clips  # 作り直すのは解説動画だけ
    out = store.folder(mid) / "out"
    info = media.probe(out / s["digest"])
    assert (info["w"], info["h"], info["audio"]) == (1280, 720, True) and 10 < info["duration"] < 40
    assert (out / s["digest"]).with_suffix(".jpg").exists() and not (out / first).exists()
    d["steps"][0]["checks"] = ["a", "b", "c"]
    assert client.put(url + "/draft", json=d).status_code == 422
    d["steps"][0].pop("checks")  # 前の版で作った手順書にはこの項目がない
    assert client.put(url + "/draft", json=d).status_code == 200
    wait(client, url)


def test_movie_text_is_never_cut():
    """長い文でも、文字が消えたり枠からはみ出したりしない。"""
    long = "青いかごに入っている乾いたタオルを、作業台の上に1枚ずつ、しわを伸ばしながらていねいに広げていきます"
    for text in (long, "ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 3, "あ"):
        f = movie.font(36)
        rows = movie.wrap(text, f, 500)
        assert "".join(rows) == text and all(f.getlength(r) <= 540 for r in rows)
        assert not any(r[0] in "、。）" for r in rows)
    for size in ((1280, 720), (720, 1280), (960, 720)):
        st = movie.Stage(*size)
        for s in (st.bubble(long), st.head(3, 12, long), *[p for p, _ in st.check([long[:40]] * 2, long)]):
            h, w = s.a.shape[:2]
            solid = np.argwhere(s.a[:, :, 0] > .5)
            (y0, x0), (y1, x1) = solid.min(0), solid.max(0)
            assert s.x + x0 >= 0 and s.x + x1 <= st.w and s.y + y0 >= 0 and s.y + y1 <= st.h


def test_logo_is_shown_and_overlaps_nothing(client, made):
    """公式ロゴが、手順書・道具の画面・動画の表紙とおわりに出る。長い文でも重ならず、形もゆがまない。"""
    url, mid = made
    for path in ("/", url, f"{url}/preview"):
        assert 'src="/static/sketter.png"' in client.get(path).text
    assert client.get("/static/sketter.png").status_code == client.get("/static/icon.png").status_code == 200
    d = {"title": "食堂のテーブルふきと、いすの整とんと、床そうじの準備", "done_when": "青いかごが空になったら終わりです。" * 4,
         "lead": "お昼ごはんのあとに、食堂のテーブルを水ぶきして、いすをきれいに並べ直してもらうお仕事です。終わったら職員に知らせます"}
    for size in ((1280, 720), (720, 1280)):
        st, seen = movie.Stage(*size), []
        put = lambda s, *_, **__: seen.append(s)
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(movie.Sprite, "put", put)
            for scene in (movie._cover, movie._end):
                seen.clear()
                next(scene(st, d, sound.Track(False, False)))
                logo, *rest = seen
                h, w = logo.a.shape[:2]
                assert abs(w / h - 771 / 161) < .1 and logo.y > 0 and logo.y + h < st.h
                for s in rest:
                    ys = np.argwhere(s.a[:, :, 0] > .5)[:, 0] + s.y
                    assert ys.min() > logo.y + h + 16 or ys.max() < logo.y - 16


def test_voice_follows_the_captions(client, made, monkeypatch):
    """読み上げは字幕と同じ順で、重ならず、動画の終わりまでに読み切る。読み方の決まりも効く。声と音楽は別々に切れる。"""
    url, mid = made
    d, said = store.load(mid)["draft"], []

    def say(text):  # 声の代わりに、文の長さぶんの音を返す
        said.append(text)
        return np.sin(np.arange(int(len(text) * .13 * voice.RATE)) * .06).astype(np.float32) * .3

    monkeypatch.setattr(voice, "say", say)
    d["steps"][0]["checks"] = ["しずくが落ちていない", "たたんである"]
    d["yomi"] = [{"word": "布巾", "read": "ふきん"}, {"word": "机", "read": "つくえ"}]
    m = store.load(mid)
    snd = sound.Track(True, True, d["yomi"])
    dst = store.folder(mid) / "test.mp4"
    movie.make(d, store.folder(mid) / "out", m["media"], (320, 180), dst, snd)
    assert said == [voice.spoken(x, d["yomi"]) for x in movie.narration(d)]
    assert "ふきんを水でぬらします。" in said and "たたんであれば、大丈夫です。" in said and not any("机" in x or "布巾" in x for x in said)
    ends = [a + len(x) / voice.RATE for a, x in snd.lines]
    assert all(b >= a + .2 for a, (b, _) in zip(ends, snd.lines[1:]))
    info = media.probe(dst)
    assert info["audio"] and ends[-1] + 1 < info["duration"] < ends[-1] + 3 and len(snd.chimes) == 1
    level = lambda t: np.sqrt(np.mean(mix[int(t * sound.RATE):int((t + .2) * sound.RATE)] ** 2))
    mix = snd.mix(info["duration"])
    assert abs(mix).max() < 1 and level(ends[0] - .4) > 5 * level(ends[-1] + .6) > 0  # 声は音楽よりはっきり大きい
    assert not list(dst.parent.glob("test.*.mp4")) and not dst.with_suffix(".wav").exists()

    # 画面での切りかえ。声の部品がないときは、音楽だけで作ってそう知らせる
    d = store.load(mid)["draft"]
    first = client.get(url + "/status").json()
    assert first["made"] == {"voice": False, "bgm": True}
    assert client.put(url + "/draft?voice=false&bgm=false", json=d).status_code == 200
    s = wait(client, url)
    assert s["digest"] != first["digest"] and s["made"] == {"voice": False, "bgm": False}
    assert not media.probe(store.folder(mid) / "out" / s["digest"])["audio"] and "音が出ます" not in client.get(url + "/preview").text
    client.put(url + "/draft", json=d)
    assert wait(client, url)["digest"] == first["digest"] and "音が出ます" in client.get(url + "/preview").text


def test_voice_wording():
    assert movie._fine(["棚に入っている", "札がある", "はみ出していない"]) == ["棚に入っていて、", "札があって、", "はみ出していなければ、大丈夫です。"]
    assert movie._fine(["向きがそろっている"]) == ["向きがそろっていれば、大丈夫です。"] and movie._fine(["10枚まで"]) == ["10枚まで。これで、大丈夫です。"]
    yomi = [{"word": "柄", "read": "がら"}, {"word": "人柄", "read": "ひとがら"}, {"word": "", "read": "x"}]
    assert voice.spoken("赤い柄（ハート）と人柄", yomi) == "赤いがらとひとがら"


def test_reading_check(monkeypatch):
    """AI の答えのうち、文に出てくる言葉だけを読み方に足す。失敗しても手順書づくりは止めない。"""
    known = [{"word": "柄", "read": "がら"}]
    assert voice.check(["赤い柄"], known) == known  # 声を使わない設定では AI に聞かない
    monkeypatch.setattr(voice, "ready", lambda: True)
    monkeypatch.setattr(voice, "kana", lambda t: "カナ")
    fixes = [{"word": "地に", "read": "ジに"}, {"word": "ない言葉", "read": "ナイ"}, {"word": "柄", "read": "エ"}, {"word": " ", "read": "x"}]
    monkeypatch.setattr(draft, "ask", lambda *a: {"fixes": fixes})
    assert voice.check(["白い地に赤い柄"], known) == known + [{"word": "地に", "read": "ジに"}]
    monkeypatch.setattr(draft, "ask", lambda *a: (_ for _ in ()).throw(draft.DraftError("x")))
    assert voice.check(["白い地"], known) == known


@pytest.mark.skipif(not (config.VOICE_DIR / "voice.vvm").exists(), reason="声の部品をまだ取得していない")
def test_real_voice(monkeypatch):
    monkeypatch.setattr(config, "VOICE", True)
    assert voice.ready() and voice.kana("棚に入れます。") == "タナニイレマス"
    x = voice.say("棚に入れます。")
    assert .7 < len(x) / voice.RATE < 2.5 and np.abs(x).max() > .05


def test_mask_is_applied(made):
    _, mid = made
    s = store.load(mid)["draft"]["steps"][0]
    assert s["masks"] == [{"x": .1, "y": .1, "w": .1, "h": .1}]
    v = store.folder(mid) / "video.mp4"
    a, b = media.frame(v, 1), media.safe_frame(v, 1, False, s["masks"])
    diff = np.abs(a.astype(int) - b).sum(2) > 0
    assert diff[18:36, 32:64].mean() > .3 and not diff[60:].any()


def test_publish_needs_checks_and_is_a_snapshot(client, made):
    url, mid = made
    pub = f"/m/{store.load(mid)['public_id']}"
    assert client.get(pub).status_code == 404
    assert client.post(url + "/publish", json={"checks": [True, True, False]}).status_code == 422
    assert client.post(url + "/publish", json={"checks": [True] * 3}).status_code == 200
    page = client.get(pub)
    assert "布巾をぬらす" in page.text and "確認用の表示" not in page.text
    d = store.load(mid)["draft"]
    d["steps"][0]["title"] = "まだ見せない見出し"
    assert client.put(url + "/draft", json=d).status_code == 200
    wait(client, url)
    page = client.get(pub).text
    assert "まだ見せない見出し" not in page
    k = store.public(pub[3:])[0]["media"]["s1"]
    assert client.get(f"{pub}/media/{k}.mp4").status_code == 200
    assert client.get(f"{pub}/media/draft.json").status_code == client.get(f"{pub}/media/..%2F..%2Fmanual.json").status_code == 404
    client.post(url + "/unpublish")
    assert client.get(pub).status_code == 404


def test_lists_tell_what_to_do_next(client, made):
    """一覧と管理画面に、いまの状態が出る。公開したあとに直したら、まだ公開されていないと分かる。書かずに残した行は捨てる。"""
    url, mid = made
    home, seen = url.split("/manuals")[0], lambda: client.get(url + "/status").json()["changed"]
    d = store.load(mid)["draft"]
    assert "確認待ち</span>" in client.get(home).text and not seen()
    d["items"].append({"name": " ", "place": ""})
    d["staff_only"].append("")
    assert client.put(url + "/draft", json=d).status_code == 200
    wait(client, url)
    d = store.load(mid)["draft"]
    assert all(i["name"].strip() for i in d["items"]) and all(d["staff_only"])
    assert client.post(url + "/publish", json={"checks": [True] * 3}).status_code == 200
    pid = store.load(mid)["public_id"]
    assert "公開中</span>" in client.get(home).text and f"/m/{pid}" in client.get(home).text and not seen()
    assert f'property="og:image" content="http://testserver/m/{pid}/media/' in client.get(f"/m/{pid}").text and "og:image" not in client.get(url + "/preview").text
    d["questions"][0]["done"] = True  # 質問に印をつけただけなら、見える内容は変わらない
    client.put(url + "/draft", json=d)
    assert not seen()
    d["ask"] = "受付の職員"
    client.put(url + "/draft", json=d)
    wait(client, url)
    assert seen() and "公開中・直しあり</span>" in client.get(home).text and "公開中・直しあり</span>" in client.get("/admin", auth=("admin", "pw")).text
    client.post(url + "/unpublish")
    assert not seen() and "確認待ち</span>" in client.get(home).text


def test_moving_picture_is_on_the_pages(client, made):
    """助けあいの動く絵が、入口・まだ何もない事業所・来る方の手順書に出る。使う画像はすべてそろっている。"""
    empty = f"/f/{store.add_facility('できたての園')}"
    for path in ("/", empty, made[0] + "/preview"):
        page = client.get(path).text
        assert 'class="town"' in page and "有償ボランティア" in page and "互助インフラ" in page
    for src in set(re.findall(r'/static/[^"]+', page)):
        assert client.get(src).status_code == 200, src
    assert client.get(empty + "/new").status_code == 200 and client.get("/f/nope/new").status_code == 404


def test_other_facility_cannot_touch(client, made):
    _, mid = made
    other = store.add_facility("別の園")
    for path in ("", "/status", "/video", "/frame?t=1", "/preview"):
        assert client.get(f"/f/{other}/manuals/{mid}{path}").status_code == 404
    assert client.post(f"/f/{other}/manuals/{mid}/delete").status_code == 404
    assert client.get("/f/nope").status_code == 404
    assert client.get("/admin").status_code == 401
    assert client.get("/admin", auth=("admin", "pw")).status_code == 200
    assert client.post(f"/f/{other}/manuals", json={}, headers={"Origin": "https://evil.example"}).status_code == 403


def test_rejects_non_video(client):
    base = f"/f/{store.add_facility('x')}/manuals"
    mid = client.post(base, json={}).json()["id"]
    for bad in (b"#EXTM3U\nfile:///etc/passwd\n", b"ffconcat version 1.0\nfile /etc/passwd", b"", b"\xff\xd8\xff\xe0 jpeg........"):
        assert client.put(f"{base}/{mid}/files/0", content=bad).status_code == 415
    assert client.post(f"{base}/{mid}/start").status_code == 409


def test_answer_is_used_even_if_ticked_first(monkeypatch):
    """答えを書いてから「確認ずみ」にしても、書き入れる。同じ答えを 2 回は書き入れない。"""
    asked = []
    monkeypatch.setattr(draft, "ask", lambda system, schema, content: asked.append(content[0]["text"]) or {"steps": []})
    q = {"kind": "missing", "text": "どの猫ですか", "at": -1, "done": True, "answer": "くろねこ", "used": ""}
    d = {k: "" for k in ("lead", "scope", "minutes", "items", "done_when", "staff_only", "ask")} | {"steps": []}
    new = draft.apply_answers(d | {"questions": [q, q | {"text": "写ってよいですか", "answer": ""}]})
    assert "くろねこ" in asked[0] and "写ってよいですか" not in asked[0]
    assert new["questions"][0]["used"] == "くろねこ" and draft.unread(new) == []
    new["questions"][0]["answer"] = "しろねこ"
    assert len(draft.unread(new)) == 1
    old = {k: v for k, v in q.items() if k != "used"}  # used のない古い下書き
    assert draft.unread({"questions": [old]}) == [] and len(draft.unread({"questions": [old | {"done": False}]})) == 1


def test_warnings():
    d = {"steps": [{"title": "着替えの手伝い", "text": "鈴木さんに渡します"}], "scope": "利用者さんの部屋", "ask": "", "questions": []}
    w = "".join(draft.warnings(d))
    assert "着替え" in w and "鈴木さん" in w and "声をかける人" in w and "利用者さん」" not in w
    ok = {"steps": [{"title": "棚に入れる", "text": "職員さんに渡します"}], "scope": "棚", "ask": "職員", "questions": []}
    assert draft.warnings(ok) == []

@pytest.mark.parametrize("text,name", [
    ("遊んでいるお子さんに声をかけます", ""), ("お子様のお母さんに渡します", ""), ("赤ちゃんとおばあちゃんの部屋", ""),
    ("ここに置くんです。ちゃんと拭きます", ""), ("花子さんに渡します", "花子さん"), ("さくらちゃんがいます", "さくらちゃん"),
    ("太郎くんを呼びます", "太郎くん"), ("ユイちゃんと遊びます", "ユイちゃん")])
def test_names_are_flagged_but_family_words_are_not(text, name):
    w = draft.warnings({"steps": [{"title": "声をかける", "text": text}], "scope": "", "ask": "職員", "questions": []})
    assert (f"「{name}」" in "".join(w)) if name else w == []


def test_face_is_found_and_hidden():
    from skimage import data
    img = np.zeros((720, 1280, 3), np.uint8)
    img[100:612, 300:812] = data.astronaut()
    boxes = media.faces(img)
    assert any(x1 < 525 / 1280 < x2 and y1 < 220 / 720 < y2 for x1, y1, x2, y2 in boxes)
    out = media.mosaic(img.copy(), boxes)
    assert len(np.unique(out[180:260, 490:560].reshape(-1, 3), axis=0)) < 60  # 顔の部分は数色のタイルになる


def test_api_request(monkeypatch):
    """API 方式が送る内容と、返事の読み取り。相手は手元に立てた模擬サーバー。"""
    monkeypatch.setattr(draft, "CLAUDE_MODEL", "test-model")
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            got.update(json.loads(self.rfile.read(int(self.headers["content-length"]))), beta=self.headers.get("anthropic-beta"))
            ev = [("message_start", {"message": {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": [], "stop_reason": None,
                                                 "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}}),
                  ("content_block_start", {"index": 0, "content_block": {"type": "text", "text": ""}}),
                  ("content_block_delta", {"index": 0, "delta": {"type": "text_delta", "text": json.dumps(AI)}}),
                  ("content_block_stop", {"index": 0}),
                  ("message_delta", {"delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 9}}),
                  ("message_stop", {})]
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            for n, d in ev:
                self.wfile.write(f"event: {n}\ndata: {json.dumps({'type': n, **d})}\n\n".encode())

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(draft, "ENGINE", "api")
    r = draft.make([{"start": 0, "end": 1, "text": "x"}], [(1.0, b"jpg", (320, 180))], {"job": "指定した名前"}, 6.0)
    srv.shutdown()
    assert r["title"] == "指定した名前" and len(r["steps"]) == 2
    assert got["output_config"]["format"]["schema"]["additionalProperties"] is False
    assert got["fallbacks"] == "default" and "server-side-fallback" in got["beta"]
    assert [c["type"] for c in got["messages"][0]["content"]] == ["text", "text", "image", "text"]


def test_nothing_is_published_when_people_check_fails(client, made, monkeypatch):
    """人を探す AI が失敗したら、ぼかし漏れのまま書き出さずに止まる。"""
    url, mid = made
    monkeypatch.setattr(people, "_look", lambda shots: (_ for _ in ()).throw(draft.DraftError("混み合っています")))
    d = store.load(mid)["draft"]
    d["steps"][0]["start"] = .2
    before = store.load(mid)["media"]
    client.put(url + "/draft", json=d)
    for _ in range(100):
        m = store.load(mid)
        if m["status"] == "failed":
            break
        time.sleep(.05)
    assert m["status"] == "failed" and m["media"] == before
    monkeypatch.undo()
    assert client.post(url + "/publish", json={"checks": [True] * 3}).status_code == 409
    store.update(mid, status="ready")


def test_old_video_is_swept(made, monkeypatch):
    _, mid = made
    monkeypatch.setattr(pipeline, "KEEP_DAYS", 0)
    monkeypatch.setattr(pipeline.time, "sleep", lambda s: (_ for _ in ()).throw(StopIteration))
    with pytest.raises((StopIteration, RuntimeError)):
        pipeline._sweep()
    m = store.load(mid)
    assert m["video_deleted"] and not (store.folder(mid) / "video.mp4").exists() and m["media"]


def test_faces_stay_hidden_when_camera_shakes(tmp_path):
    """手ぶれの大きい動画でも、顔が1コマも見えないこと（顔は scikit-image 付属の写真）。"""
    import subprocess

    import cv2
    import numpy as np
    from skimage import data

    from app import media

    w, h, n, photo = 1280, 720, 48, data.astronaut()
    corners = np.array([[[196, 96], [252, 96], [252, 174], [196, 174]]], float)

    def at(i):
        m = cv2.getRotationMatrix2D((224, 135), 8 * np.sin(i * .9), 1)
        m[:, 2] += (640 + 140 * np.sin(i * .8) - 224, 360 + 70 * np.cos(i * 1.1) - 135)
        return m

    src, dst = tmp_path / "a.mp4", tmp_path / "b.mp4"
    enc = subprocess.Popen([media.ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                            "-r", "24", "-i", "-", *media.ENC, "-an", str(src)], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(cv2.blur(cv2.warpAffine(photo, at(i), (w, h)), (13, 1)).tobytes())
    enc.stdin.close()
    assert enc.wait() == 0
    media.clip(src, dst, 0, n / 24, (w, h))

    seen = []
    for i, (a, b) in enumerate(zip(media._reader(src, 0, 9, w, h), media._reader(dst, 0, 9, w, h))):
        q = cv2.transform(corners, at(i))[0]
        (x1, y1), (x2, y2) = q.min(0).astype(int), q.max(0).astype(int)
        a, b = a[y1:y2, x1:x2].astype(float), b[y1:y2, x1:x2]
        for ra, rd in zip(np.array_split(a.mean(2), 4), np.array_split(abs(a - b).mean(2), 4)):
            for ca, cd in zip(np.array_split(ra, 3, 1), np.array_split(rd, 3, 1)):
                if ca.std() > 8 and cd.mean() < ca.std() * .18:
                    seen.append(i)
    assert i == n - 1 and not seen


@pytest.mark.parametrize("tall, wide, want", [(1, 2, (640, 360)), (2, 1, (360, 640))])
def test_tall_and_wide_clips_fit_together(tmp_path, tall, wide, want):
    """縦と横の動画が混ざったら、長いほうの向きにそろえ、余白は黒くしない。"""
    src = []
    for name, size, sec in (("a", "360x640", tall), ("b", "640x360", wide)):
        src.append(tmp_path / name)
        media.run(["-f", "lavfi", "-i", f"color=c=0xE08040:s={size}:d={sec}:r=24", "-f", "mp4", str(src[-1])])
    info = media.normalize(src, tmp_path / "video.mp4")
    assert (info["w"], info["h"]) == want and abs(info["duration"] - 3) < .3
    for t in (.5, 2.5):
        f = media.frame(tmp_path / "video.mp4", t)
        assert min(int(f[y, x].max()) for y in (2, -3) for x in (2, -3)) > 150


def test_people_found_by_ai_are_hidden_while_moving(tmp_path, monkeypatch):
    """手元の検出では拾えない人（ここでは動く白い四角で代用）を、AI の答えをもとに全コマ隠す。"""
    import cv2

    src, dst, asked = tmp_path / "a.mp4", tmp_path / "b.mp4", []
    size, fps = (320, 180), 24
    where = lambda t: 40 + 60 * t  # 左端の位置（1 秒に 60 ピクセル動く）。1 秒から映る
    media.run(["-f", "lavfi", "-i", "color=c=gray:s=320x180:r=24:d=3", "-f", "lavfi", "-i", "testsrc2=s=40x50:r=24:d=3", "-filter_complex",
               "[0][1]overlay=x='40+60*t':y=60:enable='gte(t,1)'", "-pix_fmt", "yuv420p", str(src)])

    def ask(system, model, content):
        n = sum(c["type"] == "image" for c in content)
        times = asked[-n:] if n else []
        return {"boxes": [{"picture": i + 1, "x": round(where(t)), "y": 60, "w": 40, "h": 50, "kind": "head"} for i, t in enumerate(times) if t >= 1]}

    shot = people._shot
    monkeypatch.setattr(people, "BATCH", 100)
    monkeypatch.setattr(people, "ThreadPoolExecutor", lambda n: people_pool())
    monkeypatch.setattr(people, "_shot", lambda v, t: (asked.append(t), shot(v, t))[1])
    monkeypatch.setattr(draft, "ask", ask)
    seen = people.find(src, [(.2, 2.8)], {}, 2.8)
    assert .75 in seen and 1.25 in seen and .25 not in seen  # 人が映る前後だけ細かく見る
    media.clip(src, dst, .2, 2.8, size, True, (), lambda t: people.at(seen, t))
    checked = 0
    for i, (a, b) in enumerate(zip(media._reader(src, .2, 2.6, *size), media._reader(dst, 0, 2.6, *size))):
        x = round(where(.2 + i / fps))
        if .2 + i / fps < 1.05:
            continue
        detail = lambda im: cv2.Laplacian(cv2.cvtColor(im[60:110, x:x + 40], cv2.COLOR_RGB2GRAY), cv2.CV_64F).std()
        assert detail(b) < detail(a) * .7
        assert np.abs(a[60:110, x:x + 40].astype(int) - b[60:110, x:x + 40]).mean() > 10
        checked += 1
    assert checked > 35


class people_pool:
    """順番どおりに 1 つずつ動かす、テスト用の ThreadPoolExecutor。"""
    __enter__ = lambda self: self
    __exit__ = lambda self, *a: None
    map = staticmethod(lambda f, xs: [f(x) for x in xs])


REPORT = '<h1 class="report-title" data-v-1>{title}</h1><span class="report-sket__sketname">かいた人</span><span class="report-published-at">2026/12/29</span><p class="report-content__body">{body}</p><div class="report-host-area"><h3 class="report-host__hostname">{place}</h3><div class="report-host__area-host-type"><span>関東</span>/<span>デイサービス</span></div></div>'
LONG = "午前のレクリエーションの見守りと、椅子や道具の片付けをお手伝いしました。"


def test_news(monkeypatch, tmp_path):
    """新着は、人の名前を出さず、1 つの事業所が続かないように集める。片方が取れなくても止まらない。"""
    pages = {"/reports": '<p>3,665件</p>' + "".join(f'<a href="/reports/{n}" class="report-card__link">x</a>' for n in range(1, 6)), "/events": "<p>1,969件</p>",
             "/reports/1": REPORT.format(title="楽しかったです", place="ひだまりの家", body=LONG + "げんたさんの歌がすてきでした。"), "/reports/2": REPORT.format(title="また行きます", place="ひだまりの家", body=LONG),
             "/reports/3": REPORT.format(title="山田さんとお話", place="みどり苑", body=LONG), "/reports/4": REPORT.format(title="よかった", place="あおば荘", body="短い。"), "/reports/5": REPORT.format(title="歌の時間", place="さくら園", body=LONG)}

    def grab(url):
        if "note.com" in url:
            raise OSError("止まっている")
        return pages[url.removeprefix(news.SITE)].encode()
    monkeypatch.setattr(news, "grab", grab)
    got = news.collect(tmp_path)["items"]
    assert [i["place"] for i in got if i["kind"] == "report"] == ["ひだまりの家", "さくら園"]
    assert got[0] == {"kind": "report", "place": "ひだまりの家", "area": "関東", "type": "デイサービス", "title": "楽しかったです", "text": LONG, "url": news.SITE + "/reports/1", "at": "2026-12-29"}
    from skimage import data as sample
    ok, buf = cv2.imencode(".jpg", sample.astronaut()[:, :, ::-1])
    monkeypatch.setattr(news, "grab", lambda url: buf.tobytes())
    assert news.picture("https://assets.st-note.com/a.jpg", tmp_path) == "" and news.picture("https://example.com/a.jpg", tmp_path) == ""  # 顔の写った写真と、よその写真は使わない
    assert (got[-1]["reports"], got[-1]["events"]) == (3665, 1969) and "かいた人" not in str(got)
    assert not news.named("利用者さんとスタッフさん、おばあさんのご家族さま") and news.named("げんたさん") and news.named("鈴木さん")


def test_news_page(client):
    """待っている画面には、手元にある新着だけを出す。リンクを知らない人と、写真のほかのファイルは断る。"""
    d = config.DATA / "news"
    d.mkdir(parents=True, exist_ok=True)
    (d / "now.json").write_text('{"at": 1, "items": [{"kind": "num", "reports": 2, "events": 1}]}')
    (d / ("a" * 20 + ".jpg")).write_bytes(b"x")
    token = store.add_facility("テスト園")
    assert client.get(f"/f/{token}/news").json()["items"][0]["reports"] == 2 and client.get("/f/nashi/news").status_code == 404
    assert client.get("/news/" + "a" * 20 + ".jpg").status_code == 200 and client.get("/news/now.json").status_code == 404


def fake_words(lost=(), calls=None):
    """訳の代わりに、頭に【訳】を付けて返す。lost の文は 1 度目だけ抜かす。"""
    lost = set(lost)

    def ask(system, model, content):
        q = json.loads(content[0]["text"])
        if calls is not None:
            calls.append((system, [r["text"] for r in q["rows"]], q["done"]))
        out = [{"n": r["n"], "text": "【訳】" + r["text"]} for r in q["rows"] if r["text"] not in lost]
        lost.clear()
        return {"rows": out + [{"n": 999, "text": "頼んでいない行"}]}
    return ask


def test_words_cover_every_language():
    """決まった文の訳は、どの言葉にも同じ数だけある。画面と同じ中身を、訳すときも使う。"""
    assert [*words.LANGS] == ["en", "id", "my", "vi", "fil", "ne", "zh"]
    for ja, row in words.DATA["labels"].items():
        assert len(row) == len(words.LANGS) and all(x.strip() for x in row), ja
    assert "{lang}" in words.DATA["rules"]


def test_only_new_lines_are_translated(monkeypatch):
    d = AI | {"ask": ""}
    all_, calls = words.texts(d), []
    assert len(all_) == len(set(all_)) and "机ふき" in all_ and "しずくが落ちない。" in all_ and "" not in all_
    monkeypatch.setattr(draft, "ask", fake_words(lost=[all_[1]], calls=calls))
    en = words.translate(d, "en", {"机ふき": "Wiping tables", "もうない文": "gone"})
    assert "English" in calls[0][0] and "机ふき" not in calls[0][1] and calls[0][2] == [["机ふき", "Wiping tables"]]
    assert calls[1][1] == [all_[1]] and len(calls) == 2  # 抜けた行だけ、もう 1 度
    assert en["机ふき"] == "Wiping tables" and en[all_[2]] == "【訳】" + all_[2] and not words.missing(d, en)
    assert "もうない文" not in words.used(d, {"en": en})["en"] and "頼んでいない行" not in en.values()
    monkeypatch.setattr(draft, "ask", lambda *a: {"rows": []})
    with pytest.raises(draft.DraftError, match="ベトナム語"):
        words.translate(d, "vi", {})


def test_words_reach_the_public_page(client, made, monkeypatch):
    """訳した言葉だけが公開ページに出る。直した訳・外した言葉は、公開しなおすまで出ない。"""
    url, mid = made
    pub = f"/m/{store.load(mid)['public_id']}"
    seen = lambda: json.loads(re.search(r'id="lang">(.*?)</script>', client.get(pub).text, re.S)[1])
    monkeypatch.setattr(draft, "ask", fake_words())
    assert client.post(url + "/words/xx").status_code == 404
    r = client.post(url + "/words/en").json()
    assert not words.missing(store.load(mid)["draft"], r["words"]["en"])
    assert client.post(url + "/publish", json={"checks": [True] * 3}).status_code == 200
    s = seen()
    assert [*s["words"]] == ["en"] and s["words"]["en"]["机ふき"] == "【訳】机ふき" and s["cues"] and not s["preview"]
    assert not client.get(url + "/status").json()["changed"]
    en = r["words"]["en"] | {"机ふき": " Wiping tables ", "布巾": " "}
    r = client.put(url + "/words/en", json=en).json()
    assert r["changed"] and r["words"]["en"]["机ふき"] == "Wiping tables" and "布巾" not in r["words"]["en"]
    assert seen()["words"]["en"]["机ふき"] == "【訳】机ふき"
    assert client.post(url + "/publish", json={"checks": [True] * 3}).status_code == 200
    assert seen()["words"]["en"]["机ふき"] == "Wiping tables"
    assert client.delete(url + "/words/en").json()["words"] == {}
    monkeypatch.setattr(draft, "ask", lambda *a: {"rows": []})
    assert client.post(url + "/words/ne").status_code == 502 and not store.load(mid)["words"]
    client.post(url + "/unpublish")


def test_old_movie_gets_subtitles(client, made, monkeypatch):
    """字幕の時刻を残していなかったころの動画は、作り直さずに時刻だけ出す。"""
    url, mid = made
    m = store.load(mid)
    old, movie_file = m["cues"], store.folder(mid) / "out" / m["digest"]
    end, at = media.probe(movie_file)["duration"], movie_file.stat().st_mtime_ns
    assert old and all(0 <= c["a"] < c["b"] <= end + .1 for c in old) and [c["a"] for c in old] == sorted(c["a"] for c in old)
    said = {x for c in old for x in c["t"]}
    assert said <= set(words.texts(m["draft"])) | set(words.DATA["labels"])  # どの字幕にも、訳がある
    store.update(mid, cues=None)
    monkeypatch.setattr(draft, "ask", fake_words())
    assert client.post(url + "/words/my").status_code == 200
    wait(client, url)
    m = store.load(mid)
    assert m["cues"] == old and movie_file.stat().st_mtime_ns == at
    client.delete(url + "/words/my")


def test_render_goes_on_after_a_stop(made, monkeypatch):
    """作り直している途中でサーバーが止まっても、次に動いたときに続きから作る。止まったままだと、公開できなくなる。"""
    _, mid = made
    put = []
    monkeypatch.setattr(pipeline.jobs, "put", put.append)
    monkeypatch.setattr(pipeline.threading, "Thread", lambda **k: type("T", (), {"start": lambda self: None})())
    store.update(mid, render_busy=True)
    try:
        pipeline.start()
    finally:
        store.update(mid, render_busy=False)
    assert ("render", mid) in put
