"""動画処理は本物、文字起こしと AI だけ差し替えて、受け取りから公開までを通す。

実行: python -m pytest tests -q
"""
import json
import os
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

os.environ.update(MM_DATA=tempfile.mkdtemp(), MM_ENGINE="api", MM_ADMIN_PASSWORD="pw", ANTHROPIC_API_KEY="test")

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import draft, media, pipeline, store, transcribe
from app.main import app

AI = {
    "title": "机ふき", "lead": "机をふく仕事です。", "scope": "食堂の机をふく。", "minutes": 0,
    "items": [{"name": "布巾", "place": "流し"}],
    "steps": [
        {"title": "布巾をぬらす", "text": "布巾を水でぬらします。", "caution": "", "clip_start": 0.5, "clip_end": 3, "photo_at": 1,
         "name_labels": [{"frame": 0.4, "x": 32, "y": 18, "w": 32, "h": 18, "what": "名札"}]},
        {"title": "机をふく", "text": "机をふきます。", "caution": "", "clip_start": 3, "clip_end": 99, "photo_at": 99, "name_labels": []}],
    "done_when": "全部ふいたら終わり", "staff_only": ["食事の介助"],
    "questions": [{"kind": "missing", "text": "誰に伝えますか", "at": -1}], "cuts": []}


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
    mp.setattr(draft, "ask", lambda *a: draft.AiDraft.model_validate(AI).model_dump())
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
    for _ in range(200):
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


def test_warnings():
    d = {"steps": [{"title": "着替えの手伝い", "text": "鈴木さんに渡します"}], "scope": "利用者さんの部屋", "ask": "", "questions": []}
    w = "".join(draft.warnings(d))
    assert "着替え" in w and "鈴木さん" in w and "声をかける人" in w and "利用者さん」" not in w
    ok = {"steps": [{"title": "棚に入れる", "text": "職員さんに渡します"}], "scope": "棚", "ask": "職員", "questions": []}
    assert draft.warnings(ok) == []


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
