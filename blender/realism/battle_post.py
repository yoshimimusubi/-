"""python battle_post.py コマのフォルダ 出力.mp4 [--fps 24] : 光のにじみ・色調整・上下の黒帯・計算で作った効果音を付けて動画にする"""
import sys, os, glob, subprocess, wave, numpy as np, cv2
src, out = sys.argv[1:3]; FPS = 24; CUT = [0, 2.4, 4.2, 6.4, 8.0, 10.7, 12.8, 15.2]; SR = 44100; T = CUT[-1] + .01; N = int(T * SR); r = np.random.default_rng(1); mix = np.zeros((N, 2))
def lp(x, f): X = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (q / f) ** 4), len(x))
def hp(x, f): return x - lp(x, f)
def put(t, x, g=1.0, pan=0.0):
    i = int(t * SR); n = min(len(x), N - i)
    if n > 0: mix[i:i + n, 0] += x[:n] * g * (1 - max(0, pan)); mix[i:i + n, 1] += x[:n] * g * (1 + min(0, pan))
ns = lambda d: r.normal(0, 1, int(d * SR)); tt = lambda d: np.arange(int(d * SR)) / SR; nz = lambda x: x / (abs(x).max() + 1e-9)
def boom(d, f, k): t = tt(d); return nz(lp(ns(d), f) * np.exp(-t * k)) + .9 * np.sin(2 * np.pi * (38 * t + 30 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * k * .8)
def gun(d=.45): t = tt(d); return nz(lp(ns(d), 2600) * np.exp(-t * 17)) + .8 * np.sin(2 * np.pi * (70 * t + 90 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 14)
def roar(d): t = tt(d); f = 62 + 26 * np.sin(np.pi * t / d) + 5 * np.sin(2 * np.pi * 7 * t); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * k + k) / k ** .75 for k in range(1, 22)); return nz(lp(x * (1 + .7 * np.sin(2 * np.pi * 31 * t)) + 1.6 * lp(ns(d), 900), 1700)) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .6
def metal(d, seed): q = np.random.default_rng(seed); t = tt(d); return nz(sum(np.sin(2 * np.pi * q.uniform(500, 5200) * t + q.uniform(0, 6)) * np.exp(-t * q.uniform(6, 22)) for _ in range(14)) + .8 * hp(ns(d), 2500) * np.exp(-t * 26))
t = np.arange(N) / SR
for ch in (0, 1): mix[:, ch] += .035 * nz(hp(r.normal(0, 1, N), 1400)) * 3 + .10 * nz(lp(r.normal(0, 1, N), 130))
hum = nz(sum(np.sin(2 * np.pi * 46 * k * t + k) / k for k in range(1, 8)) * (1 + .3 * np.sin(2 * np.pi * 11 * t))); mix += (hum * .09)[:, None]
put(.75, roar(1.6), .62); d = 2.0; q = tt(d); put(2.35, nz(lp(ns(d), 1500) * np.exp(-((q - 1.65) / .42) ** 2)) * 1.0 + .35 * np.sin(2 * np.pi * np.cumsum(230 - 70 * q / d) / SR) * np.exp(-((q - 1.6) / .5) ** 2), .62)
for k in range(11): put(CUT[2] + .22 + .17 * k, gun(), .55, .25 * (-1) ** k); put(CUT[2] + .44 + .17 * k, metal(.35, k), .14, -.5)
for k, h in enumerate((.18, .42, .60, .95, 1.22)): put(CUT[3] + h, boom(.8, 900, 7), .5); put(CUT[3] + h, metal(.7, 40 + k), .4)
for k in range(9): put(CUT[3] + .55 + .09 * k, gun(.25), .25, .4)
put(CUT[4] + .85, boom(1.0, 700, 6), .8); put(CUT[4] + .85, metal(1.3, 77), .7); d = 1.15; q = tt(d); put(CUT[4] + .88, nz(hp(ns(d), 1800) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 38 * q))) + sum(np.sin(2 * np.pi * f * q * (1 + .01 * np.sin(40 * q))) for f in (1730, 2410, 3320))) * np.minimum(1, (d - q) * 8), .34); put(CUT[4] + 1.95, roar(.9), .45)
B = CUT[5] + .62; put(B, boom(3.4, 420, 1.5), 1.25); put(B, nz(lp(ns(1.6), 3500) * np.exp(-tt(1.6) * 4)), .6); [put(B + .25 + .13 * k, metal(.5, 90 + k), .13, r.uniform(-.6, .6)) for k in range(9)]; put(CUT[6], nz(lp(ns(2.4), 600) * (r.uniform(0, 1, int(2.4 * SR)) > .2)), .13); put(CUT[6] + .95, roar(1.4), .7)
mix *= np.minimum(1, np.minimum(t / .3, (T - t) / .5))[:, None].clip(0); mix = np.tanh(mix * 1.1) * .9; wv = out[:-4] + ".wav"; f = wave.open(wv, "wb"); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix * 32767).astype(np.int16).tobytes()); f.close()
if "--audio" in sys.argv: sys.exit()
fs = sorted(glob.glob(src + "/????.png")); h, w = cv2.imread(fs[0]).shape[:2]; step = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else FPS
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(step), "-i", "-", "-i", wv, "-vf", "fps=24", "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:h, 0:w]; vg = 1 - .34 * np.clip(np.hypot((xx / w - .5) * 1.15, yy / h - .5) * 1.5, 0, 1) ** 2.2
for n, a in enumerate(fs):
    x = cv2.imread(a).astype(np.float32) / 255; b = np.clip(x - .72, 0, 1) * 1.9; g = sum(cv2.GaussianBlur(b, (0, 0), w / 1280 * q) * k for q, k in ((4, .5), (14, .45), (42, .5))); x = 1 - (1 - np.clip(x, 0, 1)) * (1 - np.clip(g, 0, 1)); L = x.mean(2, keepdims=True); x = L + (x - L) * 1.16; x = x + (1 - L) ** 3 * np.array([.020, .004, -.008], np.float32) + L ** 2 * np.array([-.018, .004, .022], np.float32); x = np.clip(x, 0, 1); x = x * .55 + (x * x * (3 - 2 * x)) * .45; x *= vg[..., None]
    tm = n / step; x *= min(1, tm / .35 + .02, (CUT[-1] - tm) / .5 + .02); bar = int(h * .07); x[:bar] = 0; x[-bar:] = 0; p.stdin.write((np.clip(x, 0, 1) * 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print("DONE", len(fs), out)
