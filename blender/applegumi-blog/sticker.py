"""公式サイトのタレント立ち絵から白い背景だけを抜き、白フチと影を付ける（絵そのものは変えない）。
使い方: python sticker.py --src img/ --out talent/      img/ には yui_n.jpg（ナース服）, yui_k.jpg（和装）… を置く
"""
import argparse, glob, os, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
ap = argparse.ArgumentParser(); ap.add_argument("--src"); ap.add_argument("--out"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
CUT, PAD, EDGE = 1085, 40, 9     # 太ももから上だけ使う
for f in sorted(glob.glob(os.path.join(a.src, "*_[nk].jpg"))):
    im = Image.open(f).convert("RGB").crop((0, 0, 900, CUT)); p = np.asarray(im).astype(int); mn, sat = p.min(2), p.max(2) - p.min(2)
    lab, _ = nd.label((mn >= 247) & (sat <= 6)); edge = set(np.unique(np.r_[lab[0], lab[:, 0], lab[:, -1]])) - {0}; bg = np.isin(lab, list(edge))
    # 下端まで届く背景（脚の間など）も抜く。服の白は線で囲まれているので残る
    for i in set(np.unique(lab[-1])) - edge - {0}:
        r = lab == i
        if mn[r].std() < 1.6 and mn[r].mean() > 252.5: bg |= r
    l3, k3 = nd.label(~bg); m = nd.sum(np.ones_like(l3), l3, range(1, k3 + 1)); fg = ~bg & np.isin(l3, [i + 1 for i, v in enumerate(m) if v > 1500])
    W, H = 900 + PAD * 2, CUT + PAD; M = np.zeros((H, W), bool); M[PAD:, PAD:PAD + 900] = fg
    E = nd.distance_transform_edt(~np.pad(M, ((0, 40), (0, 0)), mode="edge"))[:H]
    E = nd.binary_fill_holes(E <= EDGE); E = Image.fromarray((E * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0)); al = Image.fromarray((M * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.7))
    o = Image.new("RGBA", (W, H), (70, 40, 60, 0)); sh = Image.new("L", (W, H)); sh.paste(E, (0, 10)); o.putalpha(sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .34)))
    w = Image.new("RGBA", (W, H), (255, 255, 255, 0)); w.putalpha(E); o.alpha_composite(w); t = Image.new("RGB", (W, H), "white"); t.paste(im, (PAD, PAD)); t = t.convert("RGBA"); t.putalpha(al); o.alpha_composite(t)
    n = os.path.basename(f)[:-4]; o.save(os.path.join(a.out, n + ".png"), optimize=False); xs = np.where(M.any(0))[0]; print(n, W, H, "x", xs.min(), xs.max())
