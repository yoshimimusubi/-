"""
効果音を numpy だけで合成して 48kHz ステレオ WAV に書き出す（外部素材は使わない）。

    python3 make_sfx.py sfx.wav

フレーム番号は build_scene.py のタイミングに合わせてある（24fps）。
"""
import sys
import wave
import numpy as np

SR, FPS, N = 48000, 24, 30 * 48000
rng = np.random.default_rng(5)
out = np.zeros((N, 2))

S2, S3A, S3B, S4A, S4B, S5A, S5B, S5C, S6 = 91, 168, 198, 312, 340, 450, 476, 554, 594
F1_HIT, F1_CUT, F1_END, F2_HIT, F2_MAX, F3_HIT, F3_MAX = 224, 232, 276, 364, 391, 498, 518


def t_of(frame):
    return (frame - 1) / FPS


def tt(sec):
    return np.arange(int(sec * SR)) / SR


def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    if hi:
        X *= 1 / np.sqrt(1 + (f / hi) ** 6)
    if lo:
        X *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 6)
    return np.fft.irfft(X, len(x))


def noise(n, lo=None, hi=None):
    y = filt(rng.standard_normal(n), lo, hi)
    return y / (np.std(y) + 1e-9)


def add(sig, frame, gain=1.0, pan=0.0):
    i = int(round(t_of(frame) * SR))
    n = min(len(sig), N - i)
    if n <= 0:
        return
    out[i:i + n, 0] += sig[:n] * gain * np.sqrt((1 - pan) / 2) * 1.414
    out[i:i + n, 1] += sig[:n] * gain * np.sqrt((1 + pan) / 2) * 1.414


def env(n, a, tau):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / tau)


def sweep(t, f0, f1, tau):
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def taiko(size=1.0, dur=1.6):
    t = tt(dur)
    body = sweep(t, 150 / size, 62 / size, 0.05) * np.exp(-t / 0.38)
    over = np.sin(2 * np.pi * 118 / size * t) * np.exp(-t / 0.16) * 0.4
    skin = noise(len(t), 200, 1800) * np.exp(-t / 0.025) * 0.22
    return body + over + skin


def clapper():
    """拍子木"""
    t = tt(0.5)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
               ((1180, 1, 0.045), (2350, 0.6, 0.03), (3720, 0.3, 0.018))) + noise(len(t), 1500, 6000) * np.exp(-t / 0.004) * 0.25


def whoosh(dur, lo, hi, peak=0.6):
    n = int(dur * SR)
    u = np.arange(n) / n
    e = np.where(u < peak, (u / peak) ** 2.2, np.clip((1 - u) / (1 - peak), 0, 1) ** 1.5)
    a, b = noise(n, lo, hi), noise(n, lo * 2.2, hi * 1.9)
    return (a * (1 - u) + b * u) * e


def ring(freqs, dur, tau):
    t = tt(dur)
    y = np.zeros(len(t))
    for k, (f, a) in enumerate(freqs):
        y += a * np.sin(2 * np.pi * f * t + k) * np.exp(-t / (tau / (1 + 0.35 * k)))
        y += 0.5 * a * np.sin(2 * np.pi * f * 1.0035 * t) * np.exp(-t / (tau / (1 + 0.35 * k)))
    return y


STEEL = ((1870, 1.0), (3140, 0.6), (4720, 0.42), (6610, 0.25), (8230, 0.14))


def glint():
    """刃がきらりと光る音"""
    t = tt(1.3)
    return ring(((3520, 0.6), (5274, 0.45), (7040, 0.25)), 1.3, 0.35) * np.minimum(1, t / 0.03)


def thump(low=70, dur=0.7):
    t = tt(dur)
    return sweep(t, low * 2.6, low, 0.03) * np.exp(-t / 0.14) + noise(len(t), 80, 900) * np.exp(-t / 0.03) * 0.5


# --- 道場の空気と、低い持続音
air = noise(N, 60, 420) * 0.006
out += air[:, None]
t = np.arange(N) / SR
drone = (np.sin(2 * np.pi * 73.4 * t) + 0.5 * np.sin(2 * np.pi * 110.1 * t + 0.4 * np.sin(2 * np.pi * 0.21 * t))) \
    * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)) * 0.016
drone *= np.minimum(1, t / 1.0) * np.where(t > t_of(S6), 0.4, 1)
out += drone[:, None]

# --- タイトル・場面の切り替わり
add(taiko(1.0), 6, 0.55)
add(taiko(1.25), 12, 0.75)
add(glint(), 40, 0.07, 0.2)
add(clapper(), S2, 0.30)
for a in (S3A, S4A, S5A):
    add(clapper(), a, 0.30, -0.2)
    add(clapper(), a + 4, 0.24, 0.2)
    add(glint(), a + 8, 0.085, 0.15)

# --- マシン: 起動音・引く音・空気圧の溜め
n = int((t_of(S3A) - t_of(S2)) * SR)
servo = np.sin(2 * np.pi * np.cumsum(np.interp(np.arange(n) / n, [0, 0.12, 0.48, 1], [70, 170, 210, 90])) / SR)
servo = (servo + 0.4 * np.sign(servo)) * np.interp(np.arange(n) / n, [0, 0.10, 0.48, 0.56], [0, 1, 1, 0])
add(filt(servo, 60, 1400), S2 + 2, 0.055, -0.4)
hiss = noise(int(0.7 * SR), 2500, 9000) * env(int(0.7 * SR), 0.02, 0.18)
add(hiss, S2 + 41, 0.05, -0.4)


def launch(f_go, f_hit):
    """発射 → 近づく風切り音（途中から超スローに落ちる）"""
    add(thump(58, 0.5), f_go, 0.50, -0.5)
    add(noise(int(0.35 * SR), 1200, 8000) * env(int(0.35 * SR), 0.004, 0.07), f_go, 0.10, -0.5)
    add(whoosh(0.42, 350, 2200, 0.55), f_go, 0.16, -0.3)
    d = t_of(f_hit) - t_of(f_go + 8)
    k = int(d * SR)
    u = np.arange(k) / k
    slow = np.sin(2 * np.pi * np.cumsum(95 - 45 * u) / SR) * u ** 1.3 + noise(k, 90, 500) * 0.25 * u ** 2
    add(slow, f_go + 8, 0.16)


launch(S3B + 5, F1_HIT)
launch(S4B + 4, F2_HIT)
launch(S5B + 4, F3_HIT)

# --- 実験1: 切れる音（最初の「シャッ」→ 革とウレタンが裂ける音）
add(thump(85, 0.35), F1_HIT, 0.22)
shing = whoosh(0.30, 3000, 11000, 0.25) * 0.8
add(shing, F1_CUT - 1, 0.20)
add(ring(STEEL, 2.4, 0.7), F1_CUT, 0.075, 0.15)
k = int((t_of(F1_END + 3) - t_of(F1_CUT)) * SR)
u = np.arange(k) / k
grain = np.repeat(rng.random(k // 260 + 1) ** 2.2, 260)[:k]
rip = noise(k, 500, 5200) * (0.35 + 0.9 * filt(grain, None, 300)) * np.minimum(1, u / 0.04) * (1 - u) ** 0.35
add(rip, F1_CUT, 0.13)
add(noise(k, 60, 260) * np.sin(np.pi * u) ** 0.7, F1_CUT, 0.10)
add(thump(52, 0.9), F1_END - 1, 0.75)                      # 止まらずにストロークの端まで届く
add(taiko(1.5), F1_END - 1, 0.45)
for j in range(16):                                        # かけらがぱらぱら落ちる
    m = int(0.05 * SR)
    add(noise(m, 900, 5000) * env(m, 0.001, 0.008), F1_END + 6 + rng.random() * 26, 0.018 + 0.02 * rng.random(),
        rng.uniform(-0.6, 0.6))

# --- 実験2: 鈍い衝撃 → 鋼がきしんで曲がる → 戻りきらずに揺れる
add(thump(60, 0.9), F2_HIT, 0.95)
add(taiko(1.35), F2_HIT, 0.50)
add(ring(((420, 1), (1130, 0.7), (2210, 0.4), (3480, 0.2)), 1.2, 0.25), F2_HIT, 0.10)
k = int((t_of(F2_MAX + 4) - t_of(F2_HIT)) * SR)
u = np.arange(k) / k
ph = np.cumsum(170 + 190 * u ** 1.6 + 9 * filt(rng.standard_normal(k), None, 12) * 60) / SR
creak = np.tanh(3 * np.sin(2 * np.pi * ph)) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(17 + 26 * u) / SR)))
add(filt(creak, 180, 3200) * np.sin(np.pi * u ** 0.8) ** 0.8, F2_HIT, 0.12, 0.15)
w = tt(1.6)
wob = np.sin(2 * np.pi * np.cumsum(205 + 40 * np.sin(2 * np.pi * 3.4 * w) * np.exp(-w / 0.4)) / SR) * np.exp(-w / 0.40)
add(wob + 0.4 * np.sin(2 * np.pi * 612 * w) * np.exp(-w / 0.22), F2_MAX + 3, 0.16, 0.1)

# --- 実験3: 重い一発で止まる。刀は澄んだ音で鳴る
add(thump(56, 1.0), F3_HIT, 1.0)
add(taiko(1.2), F3_HIT, 0.70)
add(ring(STEEL, 3.2, 1.1), F3_HIT, 0.060, 0.1)
k = int((t_of(F3_MAX) - t_of(F3_HIT)) * SR)
u = np.arange(k) / k
add(noise(k, 120, 900) * np.sin(np.pi * u), F3_HIT, 0.10)  # 革とウレタンがつぶれる音
add(whoosh(0.5, 250, 1300, 0.3), F3_MAX + 3, 0.09, -0.3)   # はね返る

# --- 「ただし…」: 不穏な低音と、刃の光
k = int((t_of(S6) - t_of(S5C)) * SR)
u = np.arange(k) / k
dark = np.sin(2 * np.pi * 65.4 * u * k / SR) + 0.7 * np.sin(2 * np.pi * 69.3 * u * k / SR) + 0.4 * np.sin(2 * np.pi * 98 * u * k / SR)
add(dark * np.minimum(1, u / 0.1) * (1 - u) ** 0.4, S5C, 0.12)
add(glint(), S5C + 6, 0.12)

# --- まとめ: カードごとに太鼓、答えで拍子木と和音
add(whoosh(0.5, 300, 1800), S6 - 6, 0.08)
for f, sz, g in ((S6 + 8, 0.95, 0.40), (S6 + 24, 0.85, 0.40), (S6 + 40, 0.75, 0.45)):
    add(taiko(sz), f, g)
add(taiko(1.35, 2.2), S6 + 60, 0.75)
add(clapper(), S6 + 60, 0.28)


def koto(f, dur=2.6):
    """弦をはじく音（カープラス・ストロング法）"""
    p = int(SR / f)
    buf = rng.uniform(-1, 1, p)
    y = np.zeros(int(dur * SR))
    for i in range(0, len(y), p):
        m = min(p, len(y) - i)
        y[i:i + m] = buf[:m]
        buf = 0.4985 * (buf + np.roll(buf, 1))
    return filt(y, 80, 6000)


for j, f in enumerate((293.7, 311.1, 392.0, 440.0, 587.3)):
    add(koto(f), S6 + 62 + j * 3, 0.10, -0.4 + 0.2 * j)
add(koto(146.8, 2.4), S6 + 78, 0.16)

# --- 仕上げ: 控えめな残響 → ゆるい音量圧縮 → AAC 変換で音割れしない余裕を残す
ir_n = int(1.1 * SR)
for ch in range(2):
    ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR / 0.26)
    ir = filt(ir, 150, 3800)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = N + ir_n
    out[:, ch] += 0.16 * np.fft.irfft(np.fft.rfft(out[:, ch], L) * np.fft.rfft(ir, L), L)[:N]
out *= (1 - np.clip((t - (30 - 0.7)) / 0.7, 0, 1) ** 1.5)[:, None]
out /= np.max(np.abs(out))
DRIVE, CEILING = 3.2, 0.80
out = np.tanh(DRIVE * out) / np.tanh(DRIVE)
for ch in range(2):
    out[:, ch] = filt(out[:, ch], 28, 15000)
out *= CEILING / np.max(np.abs(out))

dst = sys.argv[1] if len(sys.argv) > 1 else "sfx.wav"
with wave.open(dst, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
rms = [20 * np.log10(np.sqrt(np.mean(out[i * SR:(i + 1) * SR] ** 2)) + 1e-9) for i in range(30)]
print("wrote", dst, "| 1秒ごとの音量 dB:", " ".join(f"{r:.0f}" for r in rms))
