"""ナレーションに、合成した BGM と効果音を重ねて audio.wav を作る（素材はすべてこのスクリプトで生成）。
使い方: python mix.py work/yui
"""
import json, os, sys, wave
import numpy as np
SR = 48000; d = sys.argv[1]; tl = json.load(open(os.path.join(d, "timeline.json"))); voice = np.load(os.path.join(d, "voice.npy")); N = len(voice); rng = np.random.default_rng(tl["meta"]["no"])
bgm = np.zeros((N + SR * 3, 2), np.float32); sfx = np.zeros_like(bgm)
def put(b, t, x, g=1., pan=0.):
    i = int(max(t, 0) * SR); j = min(i + len(x), len(b))
    if j > i: b[i:j, 0] += x[: j - i] * g * np.sqrt((1 - pan) / 2) * 1.41; b[i:j, 1] += x[: j - i] * g * np.sqrt((1 + pan) / 2) * 1.41
def T(L): return np.arange(int(L * SR)) / SR
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def marimba(n, L=.9): t = T(L); f = hz(n); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 5.5) + .28 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22) + .1 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)) * np.minimum(1, t * 500)
def bell(n, L=1.6): t = T(L); f = hz(n); return (np.sin(2 * np.pi * f * t) + .45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5) + .2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)) * np.exp(-t * 3.4) * np.minimum(1, t * 800)
def uke(n, L=.8):
    p = int(SR / hz(n)); b = rng.uniform(-1, 1, p); b = np.convolve(np.r_[b, b], np.ones(5) / 5, "same")[:p]; o = np.zeros(int(L * SR)); 
    for k in range(0, len(o), p): m = min(p, len(o) - k); o[k:k + m] = b[:m]; b = .497 * (b + np.roll(b, 1))
    return o * np.minimum(1, np.arange(len(o)) / 60) * np.linspace(1, 0, len(o)) ** .5
def bass(n, L=.5): t = T(L); return (np.sin(2 * np.pi * hz(n) * t) + .25 * np.sin(4 * np.pi * hz(n) * t)) * np.exp(-t * 4) * np.minimum(1, t * 120)
def shk(L=.07): t = T(L); x = rng.normal(0, 1, len(t)); x = np.diff(x, prepend=0); return x * np.exp(-t * 60) * .5
# --- BGM：明るくて軽い 4 和音のくり返し。タレントごとに調とテンポを少し変える ---
key, bpm = {"yui": (60, 108), "ume": (62, 104), "kurono": (57, 96), "marino": (64, 112), "chloe": (55, 102)}[tl["key"]]; bt = 60 / bpm
prog = [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]] if tl["key"] != "kurono" else [[0, 4, 11], [9, 12, 16], [5, 9, 16], [7, 12, 14]]
root = [0, 7, 9, 5] if tl["key"] != "kurono" else [0, 9, 5, 7]; scale = [0, 2, 4, 7, 9, 12, 14, 16]
mel = [[4, None, 5, None, 3, 2, None, None], [3, None, 4, None, 2, None, 1, None], [2, 3, 4, None, 5, None, 4, None], [3, None, 2, None, 1, None, None, None]]
bar = 0; t = 0.
while t < N / SR:
    c = prog[bar % 4]
    for e in range(8):
        te = t + e * bt / 2 + (.018 if e % 2 else 0)
        put(bgm, te, marimba(key + c[[0, 2, 1, 2, 0, 2, 1, 2][e]]), .17, -.35)
        if e in (2, 6):
            for j, n in enumerate(c): put(bgm, te + j * .012, uke(key + n), .20, .35)
        if e % 2: put(bgm, te, shk(), .10, .2)
        m = mel[bar % 4][e]
        if m is not None and (bar // 4) % 2 == 1: put(bgm, te, bell(key + 12 + scale[m]), .085, .1)
    put(bgm, t, bass(key - 24 + root[bar % 4]), .36); put(bgm, t + bt * 2, bass(key - 24 + root[bar % 4] + 7 * (bar % 2)), .28); t += bt * 4; bar += 1
# --- 効果音 ---
def popx(f0=520): t = T(.13); return np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.minimum(1, t / .05)) / SR) * np.exp(-t * 34) * np.minimum(1, t * 900)
def swoosh():
    t = T(.42); x = rng.normal(0, 1, len(t)); F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); F *= np.exp(-((np.log2(np.maximum(q, 1)) - np.log2(1500)) ** 2) / 1.6); x = np.fft.irfft(F, len(x)); return x / np.abs(x).max() * np.sin(np.pi * t / t[-1]) ** 2
def chime(ns, g=.09): 
    o = np.zeros(int(SR * (1.6 + g * len(ns))));
    for i, n in enumerate(ns): b = bell(n); k = int(i * g * SR); o[k:k + len(b)] += b[: len(o) - k]
    return o
def soft_no(): t = T(.26); return (np.sin(2 * np.pi * 247 * t) + .5 * np.sin(2 * np.pi * 185 * t)) * np.exp(-t * 11) * np.minimum(1, t * 300)
for i, s in enumerate(tl["scenes"]):
    st = s["start"]
    if i: put(sfx, st - .22, swoosh(), .16)
    if s["type"] == "hook": put(sfx, .05, chime([76, 79], .1), .10); put(sfx, .55, popx(700), .2)
    if s["type"] == "intro": put(sfx, st + .35, chime([key + 24, key + 28, key + 31, key + 36], .07), .10)
    if s["type"] == "big": put(sfx, st + .15, popx(), .2)
    if s["type"] == "caution": put(sfx, st + .08, chime([81, 77], .16), .11); [put(sfx, st + .45 + j * .38, popx(430), .13) for j in range(len(s["items"]))]
    if s["type"] == "end": put(sfx, st + .15, chime([key + 24, key + 31, key + 28, key + 36, key + 40], .085), .12)
    for j, a in enumerate(s.get("at", [])):
        put(sfx, a, popx(480 + 70 * j), .24)
        if s["type"] == "versus": put(sfx, a + .42, chime([84, 88], .1) if j == len(s["at"]) - 1 else soft_no(), .15 if j == len(s["at"]) - 1 else .16)
bgm, sfx = bgm[:N], sfx[:N]
env = np.convolve(np.abs(voice), np.ones(2400) / 2400, "same"); k = np.exp(-np.arange(SR) / (SR * .22)); k /= k.sum(); talk = np.clip(np.fft.irfft(np.fft.rfft(np.clip(env / .05, 0, 1), N + SR) * np.fft.rfft(k, N + SR), N + SR)[:N], 0, 1)
bgm *= (1 - .55 * talk)[:, None] * .62
f = np.ones(N); fi, fo = int(.25 * SR), int(1.3 * SR); f[:fi] = np.linspace(0, 1, fi); f[-fo:] = np.linspace(1, 0, fo) ** 1.4; bgm *= f[:, None]
y = voice[:, None] + bgm + sfx * .9; y *= 10 ** (-1.6 / 20) / max(np.abs(y).max(), 1e-6) if np.abs(y).max() > .83 else 1
w = wave.open(os.path.join(d, "audio.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()); w.close()
r = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9); on = np.abs(voice) > .02
print(tl["key"], "%.1fs peak %.1fdB voice %.1f bgm(話し中) %.1f bgm(すき間) %.1f sfx peak %.1f" % (N / SR, 20 * np.log10(np.abs(y).max()), r(voice[on]), r(bgm[talk > .7]), r(bgm[talk < .1]) if (talk < .1).any() else 0, 20 * np.log10(np.abs(sfx).max())))
