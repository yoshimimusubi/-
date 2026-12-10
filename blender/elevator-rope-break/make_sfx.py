"""
効果音（30 秒）を numpy だけで合成して WAV に書き出す。
タイミングは build_scene.py のフレーム番号（24 fps）に合わせてある。

    python3 make_sfx.py sfx.wav
"""
import sys
import wave
import numpy as np

SR = 48000
FPS = 24
DUR = 30.0
N = int(SR * DUR)
rng = np.random.default_rng(20261210)
out = np.zeros(N)


def t_of(frame):
    return (frame - 1) / FPS


def idx(sec):
    return int(sec * SR)


def lowpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def add(sig, start_sec, gain=1.0):
    i = idx(start_sec)
    j = min(N, i + len(sig))
    if i < N:
        out[i:j] += gain * sig[: j - i]


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def fade(n, a, r):
    e = np.ones(n)
    ia, ir = int(a * SR), int(r * SR)
    if ia:
        e[:ia] = np.linspace(0, 1, ia)
    if ir:
        e[-ir:] = np.linspace(1, 0, ir)
    return e


# --- 昇降路の空気音（全体）
room = lowpass(rng.standard_normal(N), 180) * 0.05
out += room * fade(N, 0.5, 1.0)

# --- 巻上機のうなり（上昇中 f20〜f110 を中心に）
t = np.arange(idx(t_of(125))) / SR
motor_env = np.clip((t - t_of(12)) / 0.6, 0, 1) * np.clip((t_of(122) - t) / 0.6, 0, 1)
run = np.clip((t - t_of(20)) / 1.0, 0, 1) * np.clip((t_of(110) - t) / 1.0, 0, 1)
hum = (np.sin(2 * np.pi * 98 * t) * 0.5 + np.sin(2 * np.pi * 196 * t + 0.3) * 0.25
       + np.sin(2 * np.pi * 294 * t) * 0.1) * (0.25 + 0.75 * run)
whir = bandpass(rng.standard_normal(len(t)), 300, 1500) * 0.25 * run
add((hum * 0.18 + whir * 0.12) * motor_env, 0)


# --- ロープ破断の音（ビーン！という金属音＋衝撃）
def snap(gain):
    n = int(1.2 * SR)
    tt = np.arange(n) / SR
    burst = bandpass(rng.standard_normal(n), 1500, 9000) * env_exp(n, 0.012)
    ring = sum(a * np.sin(2 * np.pi * f * tt * (1 - 0.04 * tt)) * env_exp(n, d)
               for f, a, d in ((410, 0.5, 0.35), (1130, 0.35, 0.25), (2270, 0.25, 0.15), (3590, 0.15, 0.08)))
    thump = np.sin(2 * np.pi * 70 * tt) * env_exp(n, 0.09)
    return gain * (burst * 0.9 + ring * 0.5 + thump * 0.6)


add(snap(0.55), t_of(170))
add(snap(0.6), t_of(250))
add(snap(0.65), t_of(254))
add(snap(0.85), t_of(257))

# --- 「全部切れたら…？」の緊張感（低いドローン f229〜f258）
n = idx(t_of(262) - t_of(229))
tt = np.arange(n) / SR
drone = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)) * np.linspace(0, 1, n) ** 1.5
add(drone * 0.12 * fade(n, 0.3, 0.15), t_of(229))

# --- 落下中の風切り・振動（スローモーションなので低めの音） f258〜f365
n = idx(t_of(372) - t_of(258))
tt = np.arange(n) / SR
nz = rng.standard_normal(n)
lo = lowpass(nz, 250)
hi = bandpass(nz, 250, 1200)
grow = np.clip(tt / (t_of(365) - t_of(258)), 0, 1)
rumble = (lo * (0.3 + 0.7 * grow) + hi * grow ** 2 * 0.6) * fade(n, 0.05, 0.25)
add(rumble * 0.6, t_of(258))

# --- おもりが緩衝器に当たる（f344）
n = int(0.8 * SR)
tt = np.arange(n) / SR
thud = np.sin(2 * np.pi * 48 * tt) * env_exp(n, 0.18) + lowpass(rng.standard_normal(n), 400) * env_exp(n, 0.05)
add(thud * 0.5, t_of(344))

# --- ガバナーがトリップ（カチャン！ f350）
n = int(0.4 * SR)
tt = np.arange(n) / SR
clack = bandpass(rng.standard_normal(n), 2000, 10000) * env_exp(n, 0.004) + \
    np.sin(2 * np.pi * 1850 * tt) * env_exp(n, 0.05) * 0.5 + np.sin(2 * np.pi * 2900 * tt) * env_exp(n, 0.03) * 0.3
add(clack * 0.55, t_of(350))
add(clack * 0.3, t_of(351.5))

# --- 非常止めの摩擦音（キーーッ） f365〜f425
F0, F1 = 365, 425
n = idx(t_of(F1 + 3) - t_of(F0))
tt = np.arange(n) / SR
spd = np.clip(1 - tt / (t_of(F1) - t_of(F0)), 0, 1)
jit = np.cumsum(rng.standard_normal(n)) / SR * 40
scr = sum(a * np.sin(2 * np.pi * (f + jit * f / 2000) * tt) for f, a in ((1870, 0.5), (3120, 0.3), (4650, 0.15)))
am = 0.7 + 0.3 * np.sin(2 * np.pi * 23 * tt + 3 * np.sin(2 * np.pi * 3 * tt))
grind = bandpass(rng.standard_normal(n), 600, 7000)
brake = (scr * am * 0.35 + grind * 0.5) * spd ** 0.7 * fade(n, 0.02, 0.05)
add(brake * 0.55, t_of(F0))
# 停止の「ガコン」
n = int(0.9 * SR)
tt = np.arange(n) / SR
clunk = np.sin(2 * np.pi * 62 * tt) * env_exp(n, 0.15) + bandpass(rng.standard_normal(n), 200, 2500) * env_exp(n, 0.03)
add(clunk * 0.6, t_of(F1))

# --- ピットの場面（f481〜f600）は静かな低い持続音
n = idx(t_of(604) - t_of(478))
tt = np.arange(n) / SR
pad = (np.sin(2 * np.pi * 73.4 * tt) + 0.6 * np.sin(2 * np.pi * 110 * tt + 0.5)
       + 0.3 * np.sin(2 * np.pi * 146.8 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.4 * tt))
add(pad * 0.025 * fade(n, 0.8, 0.8), t_of(478))

# --- まとめのチャイム
def bell(f0, dur=2.5):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f0 * m * tt) * env_exp(n, d)
               for m, a, d in ((1, 0.6, 0.9), (2.0, 0.25, 0.5), (3.01, 0.12, 0.3), (4.2, 0.06, 0.15)))


add(bell(659.3) * 0.22, t_of(606))
add(bell(987.8) * 0.18, t_of(612))
for k, f in enumerate((523.3, 587.3, 659.3, 784.0)):
    add(bell(f, 1.5) * 0.12, t_of(616 + 20 * k))
add((bell(523.3, 3) + bell(659.3, 3) + bell(784.0, 3)) * 0.1, t_of(690))

# --- 仕上げ（全体フェードアウト・正規化・ゆるいコンプレッサー・左右に少し広げる）
out *= fade(N, 0.0, 0.6)
out /= np.max(np.abs(out))
DRIVE = 4.0                      # 大きい音（破断音）を抑えつつ、小さい音を持ち上げる
CEILING = 0.6                    # WAV のピーク（約 -4.4 dB）。AAC 変換後に 0 dB を超えないための余裕
out = np.tanh(DRIVE * out) / np.tanh(DRIVE)
# AAC に変換すると鋭い破断音のピークが数 dB はみ出して音割れするので、
# 高域を落としてから余裕をもった音量にそろえる
out = lowpass(out, 15000)
out *= CEILING / np.max(np.abs(out))
d = int(0.0007 * SR)
left = out
right = np.concatenate([np.zeros(d), out[:-d]])
st = np.stack([left, right], axis=1)
pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
path = sys.argv[1] if len(sys.argv) > 1 else "sfx.wav"
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", path)
