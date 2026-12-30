"""お試し版（trial/）は app/ の画面を差し替えて使う。元の画面を直したとき、差し替えが外れたら気づけるようにする。"""
import importlib.util
import re
from pathlib import Path

TRIAL = Path(__file__).resolve().parent.parent / "trial"


def load(name):
    spec = importlib.util.spec_from_file_location(f"trial_{name}", TRIAL / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_page_and_editor_still_fit():
    b = load("build")
    page, js = b.page(), b.editor()
    for i in ("start", "nudge", "redo", "pub", "del", "answer"):
        assert page.count(f'id="{i}"') == 1, i
    assert '"/static/' not in page + js and "fetch(" not in js


def test_studio_and_video_screens_do_not_share_names():
    """棚・作業台の画面と、動画の画面は1枚のページに同居する。部品の名前（id）が重なると、別の画面のボタンが動いてしまう。"""
    b = load("build")
    page, js = b.page(), b.studio.bundle()
    ids = lambda t: re.findall(r'\bid="([\w-]+)"', t)
    desk = page[page.index('<div id="studio">'):page.index('<section id="v-new"')]
    rest = page.replace(desk, "") + b.editor() + (TRIAL / "trial.js").read_text("utf-8")
    twice = {i for i in ids(desk) if ids(desk).count(i) > 1}
    assert not twice, twice
    both = (set(ids(desk)) | set(ids(js))) & set(ids(rest))
    assert not both, both


def test_studio_uses_only_what_is_on_the_page():
    b = load("build")
    page, js = b.page(), b.studio.bundle()
    known = set(re.findall(r'\bid="([\w-]+)"', page + js)) | {"toast"}
    used = set(re.findall(r"""\$\('#([\w-]+)'\)""", js))
    assert used <= known, used - known
    for n in ("begin", "home", "openId", "leaveDoc", "leaveMovie", "dropJob", "paperOf"):
        assert re.search(rf"(function|const|,) {n}\b", js), n


def test_joined_parts_must_match_the_sent_size(tmp_path):
    import pytest
    w = load("worker")
    (tmp_path / "a").write_bytes(b"12345")
    with pytest.raises(SystemExit):
        w.join({"parts": [{"bytes": 6}]}, [tmp_path / "a"], tmp_path / "src")
    assert not (tmp_path / "src").exists()


def test_language_parts_go_with_the_page():
    """お試し版の画面にも、サーバー版と同じ言葉の部品がのる。"""
    b = load("build")
    page = b.page()
    for n in ("words.js", "lang.js"):
        assert f'src="{n}"' in page, n
    assert page.index('src="words.js"') < page.index('src="lang.js"')


def test_worker_reads_translations(tmp_path):
    import json
    w = load("worker")
    f = tmp_path / "words.json"
    f.write_text(json.dumps({"id": "abc", "version": 1, "data": {"en": json.dumps({"机ふき": "Wiping tables"}), "xx": "{}"}}, ensure_ascii=False), "utf-8")
    assert w.said(f) == {"en": {"机ふき": "Wiping tables"}}
