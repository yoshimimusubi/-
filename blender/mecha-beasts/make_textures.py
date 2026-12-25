"""パネルライン・スリット・リベット・注意書き風デカールのタイル画像を作る（R=線 G=彫り B=白デカール）"""
import numpy as np, os
from PIL import Image, ImageDraw
rng = np.random.default_rng(7); N = 2048
im = [Image.new("L", (N * 3, N * 3), 0) for _ in range(3)]; D = [ImageDraw.Draw(i) for i in im]
def tiled(ch, fn):
    for ox in (0, N, 2 * N):
        for oy in (0, N, 2 * N): fn(D[ch], ox, oy)
def poly(ch, pts, w=5, v=255): tiled(ch, lambda d, ox, oy: d.line([(x + ox, y + oy) for x, y in pts], fill=v, width=w, joint="curve"))
def rect(ch, x, y, w, h, v=255, o=None): tiled(ch, lambda d, ox, oy: d.rounded_rectangle([x + ox, y + oy, x + w + ox, y + h + oy], 5, fill=v if o is None else None, outline=v, width=o or 1))
def circ(ch, x, y, r, v=255, o=None): tiled(ch, lambda d, ox, oy: d.ellipse([x - r + ox, y - r + oy, x + r + ox, y + r + oy], fill=v if o is None else None, outline=v, width=o or 1))
P = lambda: rng.uniform(0, N, 2)
for i in range(13):                       # 途中で 45 度に折れるパネルライン
    x, y = P(); pts = [(x, y)]; h = rng.random() < .5
    for k in range(rng.integers(2, 5)):
        L = rng.uniform(90, 380) * rng.choice([-1, 1]); x, y = (x + L, y) if h else (x, y + L); pts.append((x, y))
        if rng.random() < .6: c = rng.uniform(25, 60); x += c * rng.choice([-1, 1]); y += c * rng.choice([-1, 1]); pts.append((x, y))
        h = not h
    poly(0, pts, 6)
for i in range(5): x, y = P(); rect(0, x, y, rng.uniform(70, 210), rng.uniform(50, 140), 235, 5)
for i in range(20): x, y = P(); w, h = (46, 15) if rng.random() < .5 else (15, 46); rect(1, x, y, w, h)
for i in range(8):                        # 斜めスリットの列
    x, y = P()
    for k in range(rng.integers(3, 6)): xx = x + k * 30; poly(1, [(xx, y), (xx + 24, y - 60)], 11)
for i in range(34): x, y = P(); circ(0, x, y, 13, 220, 4); circ(1, x, y, 4)
for i in range(20):                       # 文字に見える細かい点（実在の文言は入れない）
    x, y = P()
    for r in range(rng.integers(2, 5)):
        xx = x
        for k in range(rng.integers(3, 8)): w = rng.uniform(5, 20); rect(2, xx, y + r * 12, w, 4, 230); xx += w + 5
    if rng.random() < .5: rect(2, x - 34, y, 22, 22, 230, 4)
os.makedirs("textures", exist_ok=True)
Image.merge("RGB", [i.crop((N, N, 2 * N, 2 * N)) for i in im]).save("textures/detail.png")
