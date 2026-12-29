"""解説動画に流す BGM を作る（この道具のために書いた曲。ほかの人の曲や音源は使っていない）。

    python tools/make_bgm.py    → app/sounds/bgm.ogg（約 69 秒。終わりと始めがつながる）

ナイロンギターのような伴奏と、オルゴールのような旋律。声の邪魔をしないよう、旋律は少なめ、高い音は控えめ。
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import media  # noqa: E402

RATE, BEAT = 48000, 60 / 84
rng = np.random.default_rng(3)
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name):
    return 440 * 2 ** ((NOTE[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


# 1 小節ごとの (いちばん低い音, 伴奏の音)
C, G_B, AM, EM_G = ("C3", "G3 C4 E4"), ("B2", "G3 B3 D4"), ("A2", "G3 C4 E4"), ("G2", "G3 B3 E4")
F, C_E, DM, G = ("F2", "A3 C4 F4"), ("E2", "G3 C4 E4"), ("D3", "A3 C4 F4"), ("G2", "G3 B3 D4")
EM, AM2 = ("E2", "G3 B3 E4"), ("A2", "A3 C4 E4")
CHORDS = [C, G_B, AM, EM_G, F, C_E, DM, G,
          F, G, EM, AM2, DM, G, C, C_E,
          C, G_B, AM, EM_G, F, C_E, G, C]
# 1 小節ごとの旋律。音:長さ（拍）。- は休み
TUNE = """E5:1 G5:1 E5:2|D5:3 -:1|C5:1 E5:1 G5:2|E5:3 -:1|A5:1 G5:1 F5:1 E5:1|G5:3 -:1|F5:1 E5:1 D5:2|D5:3 -:1
A4:1 C5:1 F5:2|G5:1 F5:1 D5:2|E5:2 G5:2|E5:1 C5:3|F5:1 A5:1 F5:2|G5:1 D5:3|E5:4|-:4
E5:1 G5:1 E5:2|D5:3 -:1|C5:1 E5:1 G5:2|E5:3 -:1|A5:1 G5:1 F5:1 E5:1|G5:3 -:1|D5:1 B4:1 D5:2|C5:4""".replace("\n", "|").split("|")
N = round(len(CHORDS) * 4 * BEAT * RATE)
mix = np.zeros((N, 2))


def put(beat, wave, vol, pan):
    """少しだけ時刻と強さをゆらして置く。終わりからはみ出した響きは、始めに回す。"""
    i = round((beat * BEAT + rng.normal(0, .006)) * RATE)
    at = np.arange(i, i + len(wave)) % N
    wave = wave * vol * rng.uniform(.88, 1.06)
    np.add.at(mix, at, wave[:, None] * [np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)])


def pluck(f, sec):
    """弦をはじく音。倍音ほど早く消える。"""
    t = np.arange(int(sec * RATE)) / RATE
    out = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + 6e-5 * k * k) * t + k) * np.exp(-t * (1.5 + .75 * k + f / 260)) * abs(np.sin(k * np.pi * .22)) / k ** 1.5
              for k in range(1, 9) if f * k < 7000)
    return out * np.minimum(1, t / .006) * np.minimum(1, (sec - t) / .05)


def bell(f, sec):
    """オルゴールのような丸い音。"""
    t = np.arange(int(sec * RATE)) / RATE
    out = np.sin(2 * np.pi * f * t) * np.exp(-t * 1.9) + .22 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 3.6) + .07 * np.sin(2 * np.pi * f * 4.02 * t) * np.exp(-t * 9)
    return out * np.minimum(1, t / .008) * np.minimum(1, (sec - t) / .05)


def pad(f, sec):
    """うしろで薄く鳴り続ける音。"""
    t = np.arange(int(sec * RATE)) / RATE
    out = sum(np.sin(2 * np.pi * f * d * t + p) + .3 * np.sin(4 * np.pi * f * d * t + p) for d, p in ((.998, 0), (1.0, 1), (1.002, 2)))
    return out / 3 * np.minimum(1, t / .9) * np.minimum(1, (sec - t) / 1.1)


for bar, (low, notes) in enumerate(CHORDS):
    a, b, c = notes.split()
    put(bar * 4, pluck(hz(low), 3.4), .50, -.1)
    for k, n in ((1, a), (2, b), (3, c), (4, b), (5, a), (6, c), (7, b)):
        put(bar * 4 + k / 2, pluck(hz(n), 2.2), .27 if k % 2 else .32, .28)
    for n in (a, b, c):
        put(bar * 4, pad(hz(n), 4 * BEAT + 1.0), .055, -.3)
    beat = bar * 4
    for x in TUNE[bar].split():
        n, d = x.split(":")
        if n != "-":
            put(beat, bell(hz(n), 2.8), .30, -.25)
        beat += float(d)

# 部屋の響きと、角を取る処理。ひと回りの長さで計算するので、終わりと始めがつながる
t = np.arange(int(1.9 * RATE)) / RATE
room = rng.normal(size=(len(t), 2)) * np.exp(-t * 4.2)[:, None] * np.minimum(1, t / .02)[:, None]
freq = np.fft.rfftfreq(N, 1 / RATE)
soft = (1 / (1 + (freq / 4200) ** 4) * (freq ** 2 / (freq ** 2 + 45 ** 2)))[:, None]
damp = (1 / (1 + (freq / 2600) ** 2))[:, None]
wet = np.fft.rfft(room / np.sqrt((room ** 2).sum(0)), N, axis=0) * damp
spec = np.fft.rfft(mix, axis=0)
mix = np.fft.irfft(spec * soft * (1 + .34 * wet), N, axis=0)
mix *= .6 / np.abs(mix).max()

out = Path(__file__).resolve().parent.parent / "app/sounds/bgm.ogg"
media.run(["-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "libopus", "-b:a", "96k", str(out)], mix.astype(np.float32).tobytes())
back = np.frombuffer(media.run(["-i", str(out), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"]), np.float32)
print(out.name, f"{N / RATE:.1f}s", out.stat().st_size // 1000, "KB", "長さの差", len(back) // 2 - N)
