"""
シーンで使うテクスチャを numpy と Pillow で作る（外部素材は使わない）。

    python3 make_textures.py            # ./textures/ に書き出す
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"


def fnoise(h, w, sy, sx, seed):
    """周期的にくり返せる、なめらかなノイズ（sy, sx = 縦横の粗さ [px]）。0〜1 に正規化"""
    n = np.random.default_rng(seed).standard_normal((h, w))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    filt = np.exp(-2 * (np.pi ** 2) * ((fy * sy) ** 2 + (fx * sx) ** 2))
    a = np.fft.irfft2(np.fft.rfft2(n) * filt, s=(h, w))
    a = (a - a.mean()) / (a.std() + 1e-9)
    return np.clip(a / 5 + 0.5, 0, 1)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(name, arr):
    arr = np.clip(arr, 0, 1)
    Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)
    print("wrote", name, arr.shape)


def mix(a, b, t):
    t = t[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


# --- 床板（横方向が木目。板 8 枚で 1 周期）
H = W = 1536
rows = 8
col = np.zeros((H, W, 3))
ph = H // rows
for r in range(rows):
    g1 = fnoise(ph, W, 2.0, 130, 100 + r)
    g2 = fnoise(ph, W, 14, 260, 200 + r)
    rings = 0.5 + 0.5 * np.sin((g2 * 26 + np.linspace(0, 3, ph)[:, None]) * 2)
    tone = 0.75 + 0.35 * rng.random()
    v = (0.55 * g1 + 0.30 * rings + 0.15 * g2)
    c = mix([0.20, 0.095, 0.042], [0.47, 0.27, 0.135], v) * tone
    cut = int(rng.random() * W)                    # 板の継ぎ目
    c[:, max(0, cut - 2):cut + 2] *= 0.25
    c[:3] *= 0.22
    c[-2:] *= 0.4
    col[r * ph:(r + 1) * ph] = c
save("floor.png", col)

# --- 刀身: 横 = 元から先、縦 = 上端が棟・下端が刃。明るさだけを持つ（粗さにも使う）
H, W = 256, 2048
v = np.linspace(1, 0, H)[:, None]                  # 0 = 刃先, 1 = 棟
x = np.arange(W) / W
ham = 0.30 + 0.045 * np.sin(2 * np.pi * x * 17 + 1.3 * np.sin(2 * np.pi * x * 5)) \
    + 0.03 * np.sin(2 * np.pi * x * 41 + 2 * np.sin(2 * np.pi * x * 7)) + 0.05 * (fnoise(1, W, 1, 22, 5)[0] - 0.5)
ham = ham[None, :]
haze = fnoise(H, W, 5, 9, 11)
hard = 1 - smooth(-0.05, 0.025, v - ham + 0.05 * (haze - 0.5))
line = np.exp(-((v - ham) / 0.018) ** 2)
grain = fnoise(H, W, 1.6, 30, 12)
body = 0.42 + 0.10 * (grain - 0.5) + 0.05 * (fnoise(H, W, 8, 60, 13) - 0.5)
ridge = smooth(0.60, 0.615, v)                     # 鎬より上は暗く磨き上げる
body = body * (1 - 0.42 * ridge)
blade = body * (1 - hard) + (0.80 + 0.10 * (haze - 0.5)) * hard + 0.16 * line
blade = blade + 0.12 * (1 - smooth(0.0, 0.05, v))
save("blade.png", blade)

# --- 柄巻き（菱形）: 横 = 長さ方向、縦 = 周方向
H, W = 512, 1024
yy, xx = np.mgrid[0:H, 0:W]
u, w = xx / W * 9, yy / H * 2                      # 菱 9 個 × 表裏
d = np.abs(((u + 0.5) % 1) - 0.5) + np.abs(((w) % 1) - 0.5)
dia = 1 - smooth(0.24, 0.28, d)
rib = 0.5 + 0.5 * np.sin((u + w) * 2 * np.pi * 9) * np.where(((u % 1) - .5) * ((w % 1) - .5) > 0, 1, -1)
ito = mix([0.012, 0.022, 0.055], [0.040, 0.065, 0.14], rib * 0.8)
same = mix([0.62, 0.58, 0.50], [0.92, 0.90, 0.84], fnoise(H, W, 2.5, 2.5, 31))
edge = np.exp(-((d - 0.27) / 0.03) ** 2)
save("tsuka.png", mix(ito, same, dia) * (1 - 0.6 * edge[..., None]))

# --- 革のしわ（バンプ用、くり返し可）
g = 0.6 * fnoise(512, 512, 3, 3, 41) + 0.4 * fnoise(512, 512, 9, 9, 42)
save("leather.png", smooth(0.35, 0.65, g))

# --- グローブの断面: 横 = 長さ方向（左端がこぶし側）、縦 = 幅方向
H, W = 512, 768
yy, xx = np.mgrid[0:H, 0:W]
a = (yy + 0.5) / H * 2 - 1
t = xx / W
foam = mix([0.80, 0.68, 0.46], [0.97, 0.90, 0.72], fnoise(H, W, 2.2, 2.2, 51))
pores = smooth(0.66, 0.74, fnoise(H, W, 1.5, 1.5, 52))
foam *= (1 - 0.35 * pores)[..., None]
r = np.maximum(np.abs(a), 0)
layer = np.exp(-((r - 0.70) / 0.02) ** 2)          # ウレタンの層の境目
foam *= (1 - 0.35 * layer)[..., None]
cav = smooth(0.40, 0.48, t) * (1 - smooth(0.40, 0.46, np.abs(a)))      # 手が入る空洞の内張り
foam = mix(foam, [0.13, 0.10, 0.09], cav)
rim = smooth(0.93, 0.955, r)
save("foam_cut.png", mix(foam, [0.50, 0.025, 0.02], rim))

# --- 刀身・金属に映り込ませるスタジオ照明（正距円筒）
H, W = 512, 1024
yy, xx = np.mgrid[0:H, 0:W]
el = 90 - (yy + 0.5) / H * 180
az = (xx + 0.5) / W * 360
env = np.zeros((H, W, 3))
env += mix([0.46, 0.38, 0.31], [0.21, 0.20, 0.21], smooth(-45, 45, el))
env += mix([0, 0, 0], [0.20, 0.16, 0.12], np.exp(-(el / 16) ** 2))


def soft(az0, el0, waz, wel, color, power):
    da = (az - az0 + 180) % 360 - 180
    m = (1 - smooth(waz * 0.8, waz, np.abs(da))) * (1 - smooth(wel * 0.75, wel, np.abs(el - el0)))
    return m[..., None] * np.asarray(color) * power


env += soft(90, 42, 60, 16, [1.0, 0.95, 0.86], 0.80)
env += soft(270, 38, 60, 14, [0.80, 0.90, 1.0], 0.75)
env += soft(0, 62, 34, 12, [1, 1, 1], 0.9)
env += soft(180, 55, 40, 12, [1, 0.97, 0.92], 0.9)
env += soft(200, 6, 9, 22, [1.0, 0.85, 0.62], 0.7)
env += soft(330, 4, 7, 24, [0.75, 0.88, 1.0], 0.6)
save("studio.png", env)

# --- 障子 1 枚（紙＋組子）
H, W = 1024, 512
yy, xx = np.mgrid[0:H, 0:W]
paper = mix([0.93, 0.80, 0.60], [1.0, 0.93, 0.80], fnoise(H, W, 40, 40, 61))
paper *= (0.62 + 0.38 * np.exp(-(((yy / H) - 0.45) / 0.45) ** 2))[..., None]
fib = fnoise(H, W, 1.2, 12, 62)
paper *= (0.95 + 0.1 * fib)[..., None]
wood = np.array([0.10, 0.05, 0.025])
m = np.zeros((H, W), bool)
m[:, :26] = m[:, -26:] = True
m[:30] = True
m[int(H * 0.80):] = True
for k in range(1, 4):
    c = int(W * k / 4)
    m[:, c - 4:c + 4] = True
for k in range(1, 6):
    c = int(H * 0.80 * k / 6)
    m[c - 4:c + 4] = True
sh = paper.copy()
sh[m] = wood
save("shoji.png", sh)

# --- 掛け軸「止」
W, H = 512, 1280
im = Image.new("RGB", (W, H), (44, 50, 44))
d = ImageDraw.Draw(im)
d.rectangle([44, 150, W - 44, H - 170], fill=(233, 224, 203))
d.rectangle([44, 138, W - 44, 150], fill=(150, 118, 56))
d.rectangle([44, H - 170, W - 44, H - 158], fill=(150, 118, 56))
if os.path.exists(SERIF):
    f = ImageFont.truetype(SERIF, 370, index=0)
    d.text((W / 2, H * 0.43), "止", font=f, fill=(18, 16, 15), anchor="mm")
d.rectangle([W - 118, H - 290, W - 74, H - 246], fill=(170, 34, 24))
im = im.filter(ImageFilter.GaussianBlur(0.8))
im.save(os.path.join(OUT, "scroll.png"), optimize=True)

# --- 壁（漆喰）
save("plaster.png", mix([0.44, 0.40, 0.34], [0.58, 0.53, 0.45],
                        0.6 * fnoise(512, 512, 30, 30, 71) + 0.4 * fnoise(512, 512, 2, 2, 72)))
