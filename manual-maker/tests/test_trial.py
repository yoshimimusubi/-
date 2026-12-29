"""お試し版（trial/）は app/ の画面を差し替えて使う。元の画面を直したとき、差し替えが外れたら気づけるようにする。"""
import importlib.util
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


def test_joined_parts_must_match_the_sent_size(tmp_path):
    import pytest
    w = load("worker")
    (tmp_path / "a").write_bytes(b"12345")
    with pytest.raises(SystemExit):
        w.join({"parts": [{"bytes": 6}]}, [tmp_path / "a"], tmp_path / "src")
    assert not (tmp_path / "src").exists()
