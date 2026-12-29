"""読み上げの声（VOICEVOX）。PC の中だけで作り、文章を声のために外へ送ることはない。

声の部品（約 95MB）は、初めて使うときに VOICEVOX の公式の配布元から取得する。
作った動画には CREDIT の表記が要る（動画の最後とページの下に自動で入る）。
"""
import hashlib
import io
import logging
import platform
import re
import shutil
import sys
import tarfile
import threading
import urllib.request
import wave
from functools import lru_cache

import numpy as np
from pydantic import Field

from . import config, draft

log = logging.getLogger("manual-maker")
CREDIT, STYLE, SPEED = "VOICEVOX:冥鳴ひまり", 14, .95
RATE = 24000
REPO = "https://github.com/VOICEVOX"
ORT = f"{REPO}/onnxruntime-builder/releases/download/voicevox_onnxruntime-1.23.2/voicevox_onnxruntime-%s-1.23.2.tgz"
RUNTIME = {  # 機種ごとの部品と、中身が正しいかを確かめる値
    ("win32", "AMD64"): ("win-x64", "1bf9635d1c0ffd4e7345e0f628cecbabde65782c73c5051d52a52e7edf7ce11c"),
    ("darwin", "arm64"): ("osx-arm64", "010bdb42fefb4ca73429c0d8d3df2cb20a3b6ca0affebac3c05dc450b9fe338d"),
    ("darwin", "x86_64"): ("osx-x86_64", "48d86ebd4a588e179c3e7e91741c76b5cf7606b30fd250eee2cf62857e8fca0e"),
    ("linux", "x86_64"): ("linux-x64", "0860cfbd5a80201b1bf95cae13ca2db8dc01f32f5674cc8193146047a9212fdb"),
    ("linux", "aarch64"): ("linux-arm64", "02cf370ce89c80b3ca7e0d7ab01f2bda89f9325975957e744e0cb684dd364901"),
}
PARTS = {
    "dic": ("https://github.com/r9y9/open_jtalk/releases/download/v1.11.1/open_jtalk_dic_utf_8-1.11.tar.gz",
            "fe6ba0e43542cef98339abdffd903e062008ea170b04e7e2a35da805902f382a"),
    "voice.vvm": (f"{REPO}/voicevox_vvm/releases/download/0.17.1/1.vvm", "e16ffb6fc3e13e1be4ebc3831cc39df019cbac96b28bbed7653a4bb51c4d7d5d"),
    "TERMS.txt": (f"{REPO}/voicevox_vvm/releases/download/0.17.1/TERMS.txt", "9c0caf98b31ef82e3686e8fca39d53c85965059d2206be3c83efc3751d32c83a"),
}
_synth, _failed, _lock = None, False, threading.RLock()


class VoiceError(Exception):
    pass


def _get(name, url, sha):
    """1 つ取得して、中身を確かめてから置く。圧縮されたものは開く。"""
    dst = config.VOICE_DIR / name
    if dst.exists():
        return dst
    log.info("downloading %s", url)
    with urllib.request.urlopen(url, timeout=60) as r:
        body = r.read()
    if hashlib.sha256(body).hexdigest() != sha:
        raise VoiceError(f"checksum mismatch: {url}")
    tmp = dst.with_name(name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    if url.endswith("gz"):
        with tarfile.open(fileobj=io.BytesIO(body)) as t:
            t.extractall(tmp, filter="data")
    else:
        tmp.write_bytes(body)
    tmp.replace(dst)
    return dst


def _engine():
    global _synth, _failed
    with _lock:
        if _synth is None:
            if not config.VOICE or _failed:
                raise VoiceError("voice is off")
            try:
                from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
                config.VOICE_DIR.mkdir(parents=True, exist_ok=True)
                kind, sha = RUNTIME[sys.platform, platform.machine()]
                runtime = _get("runtime", ORT % kind, sha)
                parts = {k: _get(k, *v) for k, v in PARTS.items()}
                lib = next(p for n in (Onnxruntime.LIB_RECOMMENDED_VERSIONED_FILENAME, Onnxruntime.LIB_RECOMMENDED_UNVERSIONED_FILENAME)
                           for p in runtime.rglob(n))
                s = Synthesizer(Onnxruntime.load_once(filename=str(lib)), OpenJtalk(str(next(parts["dic"].rglob("sys.dic")).parent)))
                with VoiceModelFile.open(str(parts["voice.vvm"])) as m:
                    s.load_voice_model(m)
                _synth = s
            except Exception as e:  # 声が使えなくても、字幕と音楽だけで動画は作れる
                _failed = True
                log.warning("voice is not available: %r", e)
                raise VoiceError(str(e)) from e
        return _synth


def ready() -> bool:
    """声が使えるか。初めてのときは、ここで部品を取得する。"""
    try:
        return bool(_engine())
    except VoiceError:
        return False


def clean(text: str) -> str:
    """読み上げに向かない記号や、かっこ書きを外す。"""
    return re.sub(r"[（(][^）)]*[）)]", "", text).replace("\n", " ").strip()


def spoken(text: str, yomi) -> str:
    """読み方の決まりを当てはめる。長い言葉から順に置きかえる。"""
    text = clean(text)
    table = {y["word"]: y["read"] for y in yomi if y["word"].strip() and y["read"].strip()}
    if not table:
        return text
    return re.sub("|".join(map(re.escape, sorted(table, key=len, reverse=True))), lambda m: table[m[0]], text)


def _field(o, k):
    return o[k] if isinstance(o, dict) else getattr(o, k)


def kana(text: str) -> str:
    """この文を、声がどう読むか。"""
    q = _engine().create_audio_query(text, STYLE)
    out = ""
    for p in _field(q, "accent_phrases"):
        out += "".join(_field(m, "text") for m in _field(p, "moras")) + ("、" if _field(p, "pause_mora") else "")
    return out


@lru_cache(300)  # 文を 1 つ直しただけなら、ほかの文は読み直さない
def say(text: str) -> np.ndarray:
    """読み上げた音（1 秒 RATE 個、-1〜1）。"""
    s = _engine()
    q = s.create_audio_query(text, STYLE)
    q.speed_scale, q.pre_phoneme_length, q.post_phoneme_length = SPEED, .05, .05
    with _lock, wave.open(io.BytesIO(s.synthesis(q, STYLE))) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


# --- 読み間違いの点検 ---
class Reading(draft.M):
    word: str = Field(description="文の中の言葉。文に出てくるとおりに書く")
    read: str = Field(description="正しい読み。カタカナかひらがな")


class Readings(draft.M):
    fixes: list[Reading] = Field(description="読み間違いだけ。なければ空")


SYSTEM = """\
介護施設のお手伝いを説明する動画に、合成音声の読み上げを付けます。あなたの役目は、漢字や数字の読み間違いを見つけることです。
文と、合成音声がそれをどう読むかをカタカナで並べて渡します。文の意味に合わない読みだけを fixes に入れてください。

- 「はへを」は「ワエオ」と、長くのばす音は「オオ」「エエ」などと書かれます。これは正しい読みです。アクセントや間の取り方も直さなくてかまいません
- どちらの読みでも通じるもの、自信がないものは入れない
- word は、文に出てくるとおりの文字で書く。同じ字がほかの文で別の読みになるときは、前後の字を付けて長めに切り出す（例: 「地」だけでなく「白い地に」）
- read は、切り出した word 全体の読みを書く。漢字の部分はカタカナ、もとがひらがなの部分はひらがなのままにする（例: 「白い地に」→「しろいジに」）"""


def check(lines: list[str], known: list[dict]) -> list[dict]:
    """読み上げる文を AI に点検してもらい、読み方の決まりを足して返す。声が使えないときや失敗したときは、そのまま返す。"""
    if not ready():
        return known
    try:
        text = "\n".join(f"文: {t}\n読み: {kana(t)}" for t in dict.fromkeys(spoken(x, known) for x in lines) if t)
        found = draft.ask(SYSTEM, Readings, [{"type": "text", "text": text}])["fixes"]
    except Exception as e:  # 読みの点検は、できなくても手順書づくりを止めない
        log.warning("reading check failed: %r", e)
        return known
    body, have = "\n".join(lines), {y["word"] for y in known}
    return (known + [{"word": f["word"].strip()[:30], "read": f["read"].strip()[:60]} for f in found
                     if f["word"].strip() and f["read"].strip() and f["word"] != f["read"] and f["word"] in body and f["word"] not in have])[:40]
