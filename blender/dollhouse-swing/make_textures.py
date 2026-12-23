"""顔・服のプリント、机の木目、背景の空を描く（Pillow / numpy）。  python3 make_textures.py"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(D, exist_ok=True)
YEL, INK = (246, 200, 40), (38, 24, 20)
W, H, S = 1536, 420, 3      # 頭の円筒の展開図。顔の中心は横の真ん中


def face(name, eyes, mouth, girl):
    im = Image.new("RGB", (W * S, H * S), YEL)
    d = ImageDraw.Draw(im)
    p = lambda x, y: ((W / 2 + x) * S, y * S)
    box = lambda x, y, rx, ry: [*p(x - rx, y - ry), *p(x + rx, y + ry)]
    for sx in (-1, 1):
        x = sx * 68
        if eyes == "open":
            d.ellipse(box(x, 178, 21, 25), fill=INK)
            d.ellipse(box(x + 7, 169, 7, 8), fill="white")
            if girl:
                for k in (0, 1, 2):
                    a = p(x + sx * (13 + 3 * k), 160 + 9 * k)
                    b = p(x + sx * (27 + 5 * k), 146 + 12 * k)
                    d.line([a, b], fill=INK, width=6 * S)
        else:                       # にっこり閉じた目
            d.arc(box(x, 190, 27, 25), 195, 345, fill=INK, width=9 * S)
        d.arc(box(x, 142, 32, 22), 215, 325, fill=(110, 58, 25), width=8 * S)
        if girl:
            d.ellipse(box(sx * 112, 238, 24, 16), fill=(247, 160, 72))
    if mouth == "smile":
        d.arc(box(0, 222, 62, 52), 25, 155, fill=INK, width=9 * S)
    else:
        d.chord(box(0, 236, 54, 58), 0, 180, fill=(110, 20, 24))
        d.rectangle([*p(-46, 236), *p(46, 249)], fill="white")
        d.chord(box(0, 280, 28, 16), 0, 360, fill=(226, 84, 84))
        d.line([p(-56, 235), p(56, 235)], fill=INK, width=6 * S)
    im.resize((W, H), Image.LANCZOS).save(f"{D}/{name}.png")


for who, g in (("girl", True), ("boy", False)):
    face(f"{who}_smile", "open", "smile", g)
    face(f"{who}_joy", "closed", "laugh", g)
    face(f"{who}_wow", "open", "laugh", g)


def torso(name, base, fn):
    im = Image.new("RGB", (1536, 1536), base)
    fn(ImageDraw.Draw(im))
    im.resize((512, 512), Image.LANCZOS).save(f"{D}/{name}.png")


def girl(d):
    d.polygon([(480, 0), (1056, 0), (768, 260)], fill=YEL)
    d.line([(470, 0), (768, 275), (1066, 0)], fill="white", width=60)
    c, r = (768, 760), 130
    for k in range(6):
        a = k * np.pi / 3
        x, y = c[0] + 165 * np.cos(a), c[1] + 165 * np.sin(a)
        d.ellipse([x - r, y - r, x + r, y + r], fill="white")
    d.ellipse([c[0] - 110, c[1] - 110, c[0] + 110, c[1] + 110], fill=(250, 190, 40))
    d.rectangle([0, 1300, 1536, 1380], fill="white")


def boy(d):
    for y in range(180, 1536, 380):
        d.rectangle([0, y, 1536, y + 170], fill="white")


torso("girl_torso", (226, 70, 130), girl)
torso("boy_torso", (30, 110, 190), boy)

# 机の木目
rng = np.random.default_rng(3)
n = 1024
y, x = np.mgrid[0:n, 0:n] / n
wob = sum(np.sin(2 * np.pi * (k * x + rng.random())) * .012 / k for k in (1, 2, 3))
plank = np.floor(y * 6)
tone = rng.random(7)[plank.astype(int)]
g = .5 + .5 * np.sin(2 * np.pi * ((y + wob) * 46 + tone * 9 + 1.5 * np.sin(2 * np.pi * (x + tone))))
fine = np.asarray(Image.fromarray((rng.random((n, 32)) * 255).astype("uint8")).resize((n, n), Image.BICUBIC)) / 255.
v = .80 + .12 * g + .10 * (fine - .5) + .10 * (tone - .5)
v *= np.where((y * 6) % 1 < .012, .55, 1)
Image.fromarray(np.clip(np.stack([v * 208, v * 158, v * 108], -1), 0, 255).astype("uint8")).save(f"{D}/wood.png")

# 子ども部屋の壁紙のような空
im = Image.new("RGB", (2048, 1024))
d = ImageDraw.Draw(im)
for j in range(1024):
    u = j / 1023
    d.line([(0, j), (2048, j)], fill=tuple(int(a + (b - a) * u) for a, b in zip((96, 176, 228), (206, 234, 246))))
for cx, cy, s in ((230, 380, 1.), (640, 230, .7), (1010, 470, .85), (1430, 280, 1.), (1840, 430, .8)):
    for dx, dy, r in ((-90, 10, 45), (-40, -25, 62), (30, -40, 72), (90, 5, 50)):
        d.ellipse([cx + s * (dx - r), cy + s * (dy - r), cx + s * (dx + r), cy + s * (dy + r)], fill="white")
    d.rounded_rectangle([cx - 135 * s, cy, cx + 140 * s, cy + 55 * s], 27 * s, fill="white")
im.filter(ImageFilter.GaussianBlur(1.5)).save(f"{D}/sky.png")
