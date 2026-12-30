"""解説動画の音。読み上げ・合図の音・BGM を重ねて 1 本にする。

撮影のときの音は使わない（名前や周りの会話が入っていることがあるため）。
"""
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import media, voice

RATE = 48000
BGM = Path(__file__).parent / "sounds" / "bgm.ogg"  # tools/make_bgm.py で作った曲
VERSION = "s1"  # 音の作り方を変えたら上げる


@lru_cache(1)
def _bgm() -> np.ndarray:
    pcm = media.run(["-i", str(BGM), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"])
    return np.frombuffer(pcm, np.float32).reshape(-1, 2)


def _double(x):
    """1 秒 24000 個の音を 48000 個にする。"""
    return np.fft.irfft(np.fft.rfft(x), len(x) * 2) * 2


def _chime() -> np.ndarray:
    """チェックポイントが出るときの、小さな「ポロン」。"""
    out = np.zeros(int(1.5 * RATE))
    for at, f in ((0, 783.99), (.11, 1046.5)):
        t = np.arange(int(1.3 * RATE)) / RATE
        tone = (np.sin(2 * np.pi * f * t) + .2 * np.sin(4 * np.pi * f * t) * np.exp(-t * 4)) * np.exp(-t * 4.5) * np.minimum(1, t / .006)
        i = int(at * RATE)
        out[i:i + len(t)] += tone * np.minimum(1, (1.3 - t) / .05)
    return out


class Track:
    """場面を作りながら、読み上げを置いていく。now は、いま作っている場面の始まり（秒）。"""

    def __init__(self, voiced=True, music=True, yomi=()):
        self.voiced, self.music, self.yomi = voiced, music, list(yomi)
        self.now, self.lines, self.chimes = 0.0, [], []
        self.cues, self.long = [], 0.0  # 字幕と、いま作っている場面の長さ（秒）

    def put(self, t: float, text: str) -> float:
        """場面の t 秒から text を読む。読み終わる時刻を返す。"""
        x = voice.say(voice.spoken(text, self.yomi))
        self.lines.append((self.now + t, x))
        return t + len(x) / voice.RATE

    def cue(self, a: float, b: float, texts, **more):
        """場面の a 秒から b 秒に出ている文。ほかの言葉の字幕に使うので、手順書の文のまま残す。"""
        self.cues.append({"a": round(self.now + a, 2), "b": round(self.now + b, 2), "t": [x.strip() for x in texts if x.strip()], **more})

    def chime(self, t: float):
        if self.voiced or self.music:
            self.chimes.append(self.now + t)

    def mix(self, seconds: float) -> np.ndarray:
        n = round(seconds * RATE)
        talk, ding, on = np.zeros(n), np.zeros(n), np.zeros(n // 480 + 2)

        def lay(dst, at, x):
            i = round(at * RATE)
            x = x[:max(0, n - i)]
            dst[i:i + len(x)] += x
        for at, x in self.lines:
            lay(talk, at, _double(x))
            on[int(at * 100):int((at + len(x) / voice.RATE) * 100) + 1] = 1
        for at in self.chimes:
            lay(ding, at, _chime())
        if self.lines:  # 声の大きさをそろえ、とび出た所だけ丸める
            loud = np.concatenate([x for _, x in self.lines])
            loud = loud[np.abs(loud) > .01]
            talk *= .16 / max(1e-4, np.sqrt(np.mean(loud ** 2)))
            over = np.abs(talk) > .6
            talk[over] = np.sign(talk[over]) * (.6 + .3 * np.tanh((np.abs(talk[over]) - .6) / .3))
        out = (talk + ding * .075)[:, None].repeat(2, 1)
        if self.music:
            song = _bgm()
            song = np.tile(song, (n // len(song) + 1, 1))[:n]
            # 声が出ている間は曲を少し下げる。急に変わらないよう、前後 0.6 秒をなだらかにする
            k = np.hanning(121)
            duck = np.convolve(np.pad(on, 60, "edge"), k / k.sum(), "valid")
            level = np.interp(np.arange(n) / 480, np.arange(len(duck)), (.42 if self.voiced else .7) * (1 - .42 * duck))
            t = np.arange(n) / RATE
            out += song * (level * np.minimum(1, t / 1.2) * np.clip((seconds - t) / 2.5, 0, 1))[:, None]
        return np.clip(out, -.98, .98)

    def save(self, seconds: float, dst: Path):
        with wave.open(str(dst), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((self.mix(seconds) * 32767).astype("<i2").tobytes())
