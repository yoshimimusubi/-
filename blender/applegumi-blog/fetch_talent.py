"""公式サイトに載っているタレントの立ち絵（ナース服・和装）とロゴを取得する。
使い方: python fetch_talent.py --out img/
"""
import argparse, json, os, re, urllib.request as R
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="img"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
get = lambda u: R.urlopen(R.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
s = get("https://applegumi.com/").decode(); i = s.index("const members = ") + len("const members = "); M, _ = json.JSONDecoder().raw_decode(s[i:])
for m in M:
    k = re.search(r"nurse_([a-z]+)", m["image"])[1]
    for u, x in ((m["image"], "n"), (m["image2"], "k")): open(os.path.join(a.out, f"{k}_{x}.jpg"), "wb").write(get(u)); print(k, x)
open(os.path.join(a.out, "logo.png"), "wb").write(get("https://applegumi.com/wp-content/themes/original/images/common/logo.png"))
