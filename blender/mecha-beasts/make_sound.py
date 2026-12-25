"""python make_sound.py sound.wav ：足音・かみつき・咆哮・モーター音・水中音・ヘリ・遠くの爆発・警報・ソナー・行進の小太鼓・BGM をすべて計算で作る（外部音源なし）"""
import numpy as np, sys
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR, FPS, N = 48000, 24, 78; CUT = N / FPS; ORDER = ["shark_a", "shark_b", "croc_a", "croc_b", "cobra_a", "cobra_b", "hammer_a", "hammer_b"]; TOT = CUT * 8
r = np.random.default_rng(1); out = np.zeros((int(SR * (TOT + 1)), 2)); wet = np.zeros_like(out)
tt = lambda d: np.arange(int(SR * d)) / SR
def filt(x, lo=None, hi=None): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos") if lo and hi else butter(2, lo or hi, "high" if lo else "low", fs=SR, output="sos"), x)
noise = lambda d: r.standard_normal(int(SR * d))
def env(d, a=.01, rel=.1): t = tt(d); return np.clip(t / a, 0, 1) * np.clip((d - t) / rel, 0, 1)
def put(x, at, g=1.0, pan=0.0, rev=.25):
    i = int(max(at, 0) * SR); x = x[:len(out) - i] * g; s = np.column_stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)]); out[i:i + len(x)] += s; wet[i:i + len(x)] += s * rev
sweep = lambda f: np.cumsum(f) / SR * 2 * np.pi
def clank(f=420, d=.7, b=1.0):                               # 金属がぶつかる音
    t = tt(d); x = sum(np.sin(2 * np.pi * f * k * t + k) * np.exp(-t * (7 + 5 * i)) / (i + 1.2) for i, k in enumerate((1, 1.52, 2.31, 3.17, 4.43, 5.9, 7.7))); x += filt(noise(d), 1500, 9000) * np.exp(-t * 60) * .9; return x * .5 * b + np.sin(sweep(90 * np.exp(-t * 14) + 45)) * np.exp(-t * 11) * .9
def step(): t = tt(.5); return np.sin(sweep(110 * np.exp(-t * 22) + 42)) * np.exp(-t * 11) + filt(noise(.5), 200, 2600) * np.exp(-t * 30) * .5 + clank(700, .5, .35) * .35
def servo(d, f0, f1): t = tt(d); p = sweep(f0 + (f1 - f0) * np.sin(np.pi * t / d) ** 2); return (np.sin(p) * .5 + np.sin(2.01 * p) * .3 + np.sin(5.03 * p) * .12 + filt(noise(d), 2500, 6000) * .12) * env(d, .03, .08)
def roar(d, f0=70, br=1.0):                                  # 機械っぽい咆哮
    t = tt(d); f = f0 * (1 + .5 * np.sin(np.pi * t / d) + .05 * np.sin(2 * np.pi * 7 * t)); p = sweep(f); x = sum(np.sin(k * p + 2 * np.sin(p * .503)) / k ** .7 for k in range(1, 14)); x = np.tanh((x + filt(noise(d), 200, 1800) * 2.2 * br * (1 + np.sin(2 * np.pi * 31 * t))) * .9); return filt(x, 60, 3400) * env(d, .12, .45)
def whoosh(d, lo=300, hi=2600): t = tt(d); return filt(noise(d), lo, hi) * np.sin(np.pi * t / d) ** 3
def hiss(d): t = tt(d); return filt(noise(d), 3500, 11000) * env(d, .08, .35) * (.75 + .25 * np.sin(2 * np.pi * 23 * t))
def bub(): d = r.uniform(.04, .12); t = tt(d); return np.sin(sweep(r.uniform(350, 900) * (1 + 6 * t))) * np.exp(-t * 28)
fr = lambda f: (f - 1) / FPS
for i, nm in enumerate(ORDER):
    T0 = i * CUT; a = nm.endswith("_a"); m = nm[:-2]
    if m in ("shark", "hammer"):
        if a:
            put(servo(1.0, 160, 420), T0 + .25, .1); [put(servo(.42, 210, 330), T0 + 1.2 + k * .8, .05, (-1) ** k * .3) for k in range(3)]; put(servo(.55, 300, 700), T0 + fr(35), .1, -.4); put(clank(330 if m == "shark" else 410), T0 + fr(58), .42, -.4); put(servo(.4, 300, 760), T0 + fr(64), .09, -.4)
            if m == "shark": t = tt(CUT); p = sweep(np.interp(t, [0, 1.4, CUT], [120, 780, 900])); put((np.sin(p) + .4 * np.sin(1.5 * p) + filt(noise(CUT), 800, 5000) * .5) * np.interp(t, [0, 1.2, 3.1, CUT], [0, 1, 1, 0]), T0, .035)
            else: t = tt(CUT); put((np.sin(2 * np.pi * 96 * t) + .5 * np.sin(2 * np.pi * 145 * t)) * env(CUT, .6, .2), T0, .06)
        else:
            t = tt(CUT); amb = filt(noise(CUT), None, 260) * (1 + .4 * np.sin(2 * np.pi * .4 * t)) * env(CUT, .08, .12); put(amb, T0, .55); put(np.sin(2 * np.pi * 58 * t + 3 * np.sin(2 * np.pi * .8 * t)) * np.interp(t, [0, 2.4, CUT], [.3, 1, .6]), T0, .13)
            [put(bub(), T0 + r.uniform(0, CUT - .2), r.uniform(.03, .1), r.uniform(-.7, .7), .5) for _ in range(46)]; put(filt(whoosh(1.7, 100, 900), None, 1200), T0 + 1.5, .75, .1); b = 47 if m == "shark" else 41; put(filt(roar(.9, 52), None, 700), T0 + fr(b - 20), .5, 0, .6); put(filt(clank(240), None, 1500), T0 + fr(b), .75, 0, .6)
    if m == "croc":
        off, per = (.25, 1.7) if a else (.9, 1.7)
        for leg, ph in (("BL", 0), ("FL", .25), ("BR", .5), ("FR", .75)):
            for k in range(-1, 5):
                at = (k - ph) * per - off
                if 0 <= at < CUT - .1: put(step(), T0 + at, .5 if a else .62, .35 if leg[1] == "L" else -.35); put(servo(.36, 150, 260), T0 + max(0, at - .42), .05)
        put(roar(1.15 if a else 1.5, 62 if a else 54), T0 + fr(45 if a else 40), .36 if a else .5, -.2, .6); t = tt(CUT); idle = np.tanh(sum(np.sin(2 * np.pi * 31 * k * t + k) for k in range(1, 7)) * (.6 + .4 * np.sin(2 * np.pi * 15.5 * t))); put(filt(idle, None, 420) * env(CUT, .1, .1), T0, .09)
        if not a: put(filt(noise(CUT), 250, 900) * (1 + .6 * np.sin(2 * np.pi * .5 * t)) * env(CUT, .2, .2), T0, .06)
    if m == "cobra":
        if a:
            [put(clank(900 + 90 * k, .25, .3), T0 + fr(8 + 2.4 * k), .13, .2) for k in range(9)]; put(servo(1.0, 220, 520), T0 + fr(6), .09, .2); put(hiss(1.3), T0 + fr(24), .16, -.2); put(whoosh(.45), T0 + fr(56), 1.0, -.2); put(hiss(.75), T0 + fr(59), .3, -.2); put(clank(520), T0 + fr(64), .35, -.2)
        else:
            t = tt(CUT); put(filt(noise(CUT), 500, 3200) * (.5 + .5 * np.sin(2 * np.pi * 1.6 * t)) ** 2 * env(CUT, .1, .1), T0, .14); [put(clank(r.uniform(1100, 1900), .12, .2), T0 + .1 * k + r.uniform(0, .04), .045, r.uniform(-.2, .6)) for k in range(29)]; put(servo(.9, 240, 560), T0 + fr(31), .08); put(hiss(1.3), T0 + fr(47), .3); put(whoosh(.55), T0 + fr(54), .9)
    put(np.concatenate([np.sin(sweep(150 * np.exp(-tt(1.2) * 5) + 34)) * np.exp(-tt(1.2) * 3.2)]), T0, .62 if a else .45, 0, .5)          # カット頭の重い一打
# 軍事基地・戦場の環境音
def rotor(d, near=(.3, 1.0), hz=11.0):                       # ヘリの羽音
    t = tt(d); x = filt(noise(d), 60, 900) * (np.clip(np.sin(2 * np.pi * hz * t), 0, 1) ** 3) * 1.6 + np.sin(2 * np.pi * hz * 2 * t) * .35 + filt(noise(d), 1500, 4000) * .05; return x * np.interp(t, [0, d], near) * env(d, .1, .12)
def boom(d=2.0): t = tt(d); return filt(noise(d), None, 190) * np.exp(-t * 2.6) * 3 + np.sin(sweep(62 * np.exp(-t * 3) + 24)) * np.exp(-t * 2.4)   # 遠くの爆発
def fire(d): t = tt(d); x = filt(noise(d), 150, 1100) * (.7 + .3 * np.sin(2 * np.pi * 2.3 * t)) * .5; c = np.zeros(len(t)); i = r.integers(0, len(t) - 400, int(d * 26)); c[i] = r.uniform(-1, 1, len(i)); return (x + fftconvolve(c, np.exp(-tt(.006) * 900), "same") * 1.6) * env(d, .1, .12)
def alarm(d): t = tt(d); f = np.where((t * 1.1) % 1 < .5, 466, 370); return filt(np.sign(np.sin(sweep(f * 1.0))) * .5, 250, 1500) * env(d, .03, .1)
def sonar(): t = tt(1.7); return np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 3.4) * np.clip(t / .01, 0, 1)
def radio(d): t = tt(d); return filt(noise(d), 700, 2600) * (np.interp(t * 9 % 1, [0, .5, 1], [.2, 1, .2]) * (np.sin(2 * np.pi * 1.7 * t) > -.2)) * env(d, .01, .03)
hum = lambda d: (np.sin(2 * np.pi * 50 * tt(d)) + .5 * np.sin(2 * np.pi * 100 * tt(d)) + filt(noise(d), 80, 500) * .8) * env(d, .1, .1)
at = lambda n: ORDER.index(n) * CUT
for n in ("shark_a", "hammer_a", "cobra_a"): put(hum(CUT), at(n), .05, 0, .5)
put(clank(1250, .6, .7), at("shark_a") + .9, .1, .7, 1.2); put(clank(860, .6, .7), at("shark_a") + 2.3, .08, .6, 1.2); put(radio(.7), at("shark_a") + .15, .05, .5, .8)
put(sum(np.sin(2 * np.pi * f * tt(1.9)) for f in (110, 138, 165)) * env(1.9, .15, .5) / 3, at("hammer_a") + .2, .12, .5, 1.2); put(clank(1040, .6, .7), at("hammer_a") + 2.0, .08, .6, 1.2)
put(alarm(CUT), at("cobra_a"), .055, .2, .9); put(rotor(CUT, (.25, .8)), at("croc_a"), .20, .1); put(radio(.6), at("croc_a") + .3, .04, -.5); put(rotor(CUT, (.35, 1.0)), at("croc_b"), .24, .1); put(rotor(CUT, (.3, .7), 10.2), at("croc_b"), .12, .4)
for q, g, p_ in ((.35, .38, .6), (1.15, .25, -.5), (2.6, .34, .3)): put(boom(), at("croc_b") + q, g, p_, .7)
for q, g, p_ in ((.8, .28, -.6), (2.1, .34, .5)): put(boom(), at("cobra_b") + q, g, p_, .8)
put(fire(CUT), at("cobra_b"), .16, .5); [put(sonar(), at(n) + q, .06, p_, 1.4) for n, q, p_ in (("shark_b", .25, .4), ("shark_b", 1.9, .4), ("hammer_b", .2, -.4), ("hammer_b", 1.7, -.4))]; put(filt(noise(CUT), None, 130) * (.6 + .4 * np.sin(2 * np.pi * 3.4 * tt(CUT))) * env(CUT, .2, .2), at("hammer_b"), .55, -.3)
def snare(g): d = tt(.2); return (filt(noise(.2), 1200, 8000) * np.exp(-d * 26) + np.sin(2 * np.pi * 190 * d) * np.exp(-d * 30) * .6) * g
for k in range(8):                                           # 行進の小太鼓
    b = CUT / 4
    for q, g in ((0, 1), (1.5, .45), (1.75, .5), (2, .9), (2.5, .4), (3, .8), (3.5, .5), (3.625, .45), (3.75, .55), (3.875, .6)): put(snare(g), k * CUT + q * b, .075, .1, .35)
# BGM: 低いうねり + 刻み
t = tt(TOT); beat = 60 / 73.846; q = beat / 2                    # 4 拍 = 1 カット
root = np.repeat([36.71, 36.71, 32.70, 32.70, 34.65, 34.65, 36.71, 43.65], int(SR * CUT)); root = np.pad(root, (0, max(0, len(t) - len(root))), "edge")[:len(t)]
p = sweep(root * 2); pad = sum(np.sin(p * k + .3 * k * np.sin(2 * np.pi * .13 * t)) / k for k in (1, 1.498, 2.003, 3, 4.01)); put(filt(pad, None, 700) * np.clip(t / 1.0, 0, 1) * np.clip((TOT - t) / 1.2, 0, 1), 0, .075, 0, .4)
for k in range(int(TOT / q)):
    at = k * q; f = root[int(at * SR)] * 2; d = tt(.3); x = np.sin(sweep(f + 0 * d)) + .5 * np.sign(np.sin(sweep(f * 2 + 0 * d))); put(filt(x * np.exp(-d * 11), None, 900), at, .13 if k % 2 == 0 else .08, 0, .2)
    if k % 4 == 2: put(filt(noise(.22), 900, 5000) * np.exp(-tt(.22) * 24), at, .13, .1, .5)
    put(filt(noise(.05), 7000, None) * np.exp(-tt(.05) * 90), at, .05, -.3)
ir = np.random.default_rng(2).standard_normal((int(SR * 1.6), 2)) * np.exp(-tt(1.6) * 4)[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
out = out + np.column_stack([fftconvolve(wet[:, c], ir[:, c])[:len(out)] for c in (0, 1)]) * .5; out = out[:int(SR * TOT)]; out[-int(.6 * SR):] *= np.linspace(1, 0, int(.6 * SR))[:, None]
out = np.tanh(out / np.percentile(np.abs(out), 99.7) * .8); wavfile.write(sys.argv[1], SR, (out / np.abs(out).max() * .89 * 32767).astype(np.int16)); print("%.2fs rms %.3f" % (len(out) / SR, out.std()))
