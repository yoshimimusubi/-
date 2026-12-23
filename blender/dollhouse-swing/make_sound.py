"""オルゴール風のオリジナル曲と効果音（ブランコのきしみ・風・小鳥・犬）を numpy で合成する。  python3 make_sound.py sound.wav"""
import sys, wave
import numpy as np
SR, DUR, T = 48000, 17.0, 2.2                # T = ブランコ 1 往復（build_scene.py と同じ）
N = int(SR * DUR); out = np.zeros((N, 2)); rng = np.random.default_rng(2)


def add(y, t, g, pan=0.):
    i = int(t * SR); n = min(len(y), N - i)
    if n > 0:
        out[i:i + n, 0] += y[:n] * g * np.sqrt((1 - pan) / 2); out[i:i + n, 1] += y[:n] * g * np.sqrt((1 + pan) / 2)


def filt(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / hi) ** 6) / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 6), len(x))


hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def box(m, d=2.0):                            # オルゴールの音
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / q) for k, a, q in ((1, 1, .55), (2, .25, .3), (4.02, .22, .12), (6.8, .08, .05))) * np.minimum(1, t / .002)
def bass(m, d=1.0):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t / .35) * np.minimum(1, t / .006)


# 3 拍子。1 小節 = ブランコの片道（1.1 秒）
B = T / 6
chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)] * 3 + [(53, 57, 60), (55, 59, 62), (60, 64, 67)]
mel = [(76, 79, 84), (81, None, 76), (77, 81, 84), (83, 79, None), (76, 79, 84), (88, None, 84), (81, 84, 81), (79, None, 74),
       (72, 76, 79), (84, 83, 81), (77, 81, 84), (86, 83, 79), (81, 84, 89), (86, 83, 86), (84, None, None)]
for b, (ch, me) in enumerate(zip(chords, mel)):
    t0 = b * 3 * B
    add(bass(ch[0] - 12), t0, .20)
    for k in (1, 2): [add(box(n, .8), t0 + k * B, .05, -.35) for n in ch[1:]]
    for k, m in enumerate(me):
        if m: add(box(m), t0 + k * B, .17, .15)
for k, n in enumerate((60, 67, 72, 76, 84)): add(box(n, 2.4), 14 * 3 * B + .05 * k, .09, -.4 + .2 * k)

t = np.arange(N) / SR                          # 風切り: 一番下を通るとき最大
amp = np.interp(t, [0, 5, 9, 13, 17], [.25, .5, 1, 1, .6]) * np.where((t > 8.5) & (t < 11.5), 1.7, 1)
wind = filt(rng.standard_normal(N), 250, 1400); wind /= wind.std()
out += (wind * np.abs(np.sin(2 * np.pi * t / T)) ** 3 * amp * .014)[:, None]
for k in range(int(DUR / T * 2) + 1):          # 折り返しで鎖がキィ
    d = .22; u = np.arange(int(d * SR)) / SR; f = (930 if k % 2 else 780) + 160 * np.sin(np.pi * u / d)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR); y = (y + .4 * np.sign(y)) * np.sin(np.pi * u / d) ** 2
    add(filt(y, 300, 4000), max(0, k * T / 2 - .05), .016, .4)
for s in (0, T, 2 * T):                        # 押す音
    u = np.arange(int(.15 * SR)) / SR; add(np.sin(2 * np.pi * 150 * u) * np.exp(-u / .03), s + .03, .16, .1)
for s in (1.0, 1.25, 3.4, 3.6, 3.8, 6.6, 6.85, 11.9, 12.1):   # 小鳥
    u = np.arange(int(.12 * SR)) / SR; add(np.sin(2 * np.pi * np.cumsum(3300 + 900 * np.sin(2 * np.pi * u / .12)) / SR) * np.sin(np.pi * u / .12) ** 2, s, .025, -.6)
def bark(s):
    u = np.arange(int(.14 * SR)) / SR; f = 520 - 1500 * u; y = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR)) + .4 * rng.standard_normal(len(u))
    add(filt(y, 300, 2200) * np.sin(np.pi * u / .14) ** .7, s, .10, -.4)
for s in (5.35, 5.62, 12.55, 12.8, 14.9): bark(s)
ir = filt(rng.standard_normal(SR) * np.exp(-np.arange(SR) / SR / .28), 200, 5000); ir /= np.sqrt((ir ** 2).sum())
for c in (0, 1): out[:, c] += .2 * np.fft.irfft(np.fft.rfft(out[:, c], N + SR) * np.fft.rfft(ir, N + SR), N + SR)[:N]
out *= np.clip((DUR - t) / .8, 0, 1)[:, None]; out *= .8 / np.abs(out).max()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
