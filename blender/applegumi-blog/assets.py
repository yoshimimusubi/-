"""Blender が書き出した部屋と小物のノイズを取り、動画用の素材フォルダにそろえる。
使い方: python assets.py --bg bg_raw/ --props props_raw/ --out assets/     （oidn が無ければノイズ除去なしでコピーする）
"""
import argparse, glob, os, shutil, numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("--bg"); ap.add_argument("--props"); ap.add_argument("--out"); a = ap.parse_args()
try: import oidn; DEV = oidn.NewDevice(); oidn.CommitDevice(DEV)
except ImportError: oidn = None
def clean(x):
    x = np.ascontiguousarray(x.astype(np.float32)); r = np.zeros_like(x); h, w = x.shape[:2]; f = oidn.NewFilter(DEV, "RT")
    oidn.SetSharedFilterImage(f, "color", x, oidn.FORMAT_FLOAT3, w, h); oidn.SetSharedFilterImage(f, "output", r, oidn.FORMAT_FLOAT3, w, h); oidn.CommitFilter(f); oidn.ExecuteFilter(f); oidn.ReleaseFilter(f); return np.clip(r, 0, 1)
n = 0
for d, files in (("bg", glob.glob(os.path.join(a.bg, "*.png")) if a.bg else []), ("props", glob.glob(os.path.join(a.props, "*.png")) if a.props else [])):
    os.makedirs(os.path.join(a.out, d), exist_ok=True)
    for p in sorted(files):
        q = os.path.join(a.out, d, os.path.basename(p))
        if os.path.exists(q) and os.path.getmtime(q) > os.path.getmtime(p): continue
        if not oidn: shutil.copy(p, q); n += 1; continue
        im = np.asarray(Image.open(p).convert("RGBA")) / 255.; al = im[..., 3:]; c = im[..., :3] ** 2.2; c = clean(c * al + (1 - al))
        c = np.where(al > .02, (c - (1 - al)) / np.maximum(al, .02), 1); o = np.concatenate([np.clip(c, 0, 1) ** (1 / 2.2), al], 2); o = (o * 255 + .5).astype("uint8")
        Image.fromarray(o if d == "props" else o[..., :3]).save(q, compress_level=3); n += 1
print("素材", n)
