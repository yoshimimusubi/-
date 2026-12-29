"""人の頭と名前の表示を AI に探してもらい、動きに合わせてぼかす位置を出す。

手元の顔検出（media.faces）は、上から撮った顔・横顔・見切れた顔を見落とす。手順書に使う場面だけを
0.5 秒ごとに見てもらい、人がいる所は 0.25 秒ごとに見直して、間のコマは前後の位置から補う。
"""
import base64
from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import Field

from . import draft, media

STEP, BATCH, SIDE = .5, 12, 640


class Box(draft.M):
    picture: int = Field(description="写真の番号")
    x: int
    y: int
    w: int
    h: int
    kind: Literal["head", "name"] = Field(description="head=人の頭 / name=氏名の表示")


class Found(draft.M):
    boxes: list[Box] = Field(description="見つけた頭と氏名の表示。なければ空")


SYSTEM = """\
介護施設などで撮った動画を外部に見せる前に、映った人が誰か分からないようにぼかします。あなたの役目は、ぼかす位置をもれなく見つけることです。
見落とすと、その人の顔や名前が公開されてしまいます。迷ったら入れてください。

渡される写真は、動画から時間順に取り出したコマです。1枚ずつ全部調べ、次の2つを boxes に入れます。
- head: 人の頭。正面だけでなく、横顔、うつむいた顔、後ろ姿、真上から見た頭、写真の端で見切れた頭や顔の一部、手前に大きく映って手ぶれした頭、鏡・ガラス・画面・写真の中の人も含む。
  枠は、髪の生えぎわから、あご・耳までの頭全体を囲む。写真の端にかかるときは端まで広げる
- name: 人の氏名が読める表示（名札、持ち物の記名、書類、掲示物など）

同じ人が続けて映るときも、写真ごとに位置を測り直して、全部の写真について書きます。
ぬいぐるみ、人形、服や絵本の絵柄、手や体だけが映っているものは入れません。すでにモザイクがかかっている顔も、枠に入れてください。
x, y, w, h は、その写真の左上を原点にしたピクセル座標です。"""


def _look(shots) -> dict:
    """写真の束を 1 回 AI に見せて、{時刻: [枠(0〜1), …]} を返す。"""
    content = []
    for n, (_, jpg, (w, h)) in enumerate(shots, 1):
        content += [{"type": "text", "text": f"写真{n}（{w}x{h}ピクセル）"},
                    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.standard_b64encode(jpg).decode()}}]
    content.append({"type": "text", "text": f"写真1〜{len(shots)}の全部について、人の頭と氏名の表示の位置を書いてください。"})
    out = {t: [] for t, _, _ in shots}
    for b in draft.ask(SYSTEM, Found, content)["boxes"]:
        if 1 <= b["picture"] <= len(shots) and b["w"] > 0 and b["h"] > 0:
            t, _, (w, h) = shots[b["picture"] - 1]
            out[t].append([round(v, 4) for v in (b["x"] / w, b["y"] / h, (b["x"] + b["w"]) / w, (b["y"] + b["h"]) / h)])
    return out


def _shot(video, t):
    img = media.safe_frame(video, t)  # 手元で見つかった顔は、渡す前にぼかす
    h, w = img.shape[:2]
    k = min(1, SIDE / max(w, h))
    size = (round(w * k), round(h * k))
    return t, media.jpeg(img, size[0], 85), size


def find(video, spans, seen: dict, last: float) -> dict:
    """spans（使う区間）のうち、まだ見ていない時刻を調べて seen に足す。seen のキーは秒。"""
    def ask(times):
        with ThreadPoolExecutor(4) as pool:
            shots = list(pool.map(lambda t: _shot(video, t), sorted(times)))
            for r in pool.map(_look, [shots[i:i + BATCH] for i in range(0, len(shots), BATCH)]):
                seen.update(r)

    want = set()
    for a, b in spans:
        a, b = max(0.0, a), min(b, last)
        n = int(a / STEP)
        want |= {round(a, 2), round(b, 2)} | {round(k * STEP, 2) for k in range(n, int(b / STEP) + 1) if a < k * STEP < b}
    ask(want - seen.keys())
    ts = sorted(seen)
    mid = {round((p + q) / 2, 2) for p, q in zip(ts, ts[1:]) if .3 < q - p <= STEP + .01 and (seen[p] or seen[q])}
    ask({t for t in mid if any(a <= t <= b for a, b in spans)} - seen.keys())
    return seen


def _grow(b, by, dx=0.0, dy=0.0):
    w, h = b[2] - b[0], b[3] - b[1]
    return (b[0] - w * by - dx, b[1] - h * by - dy, b[2] + w * by + dx, b[3] + h * by + dy)


def at(seen: dict, t: float) -> list[tuple]:
    """時刻 t にぼかす枠。前後に見たコマの間を、動いた分だけ広めに補う。"""
    ts = sorted(seen)
    i, j = bisect_right(ts, t + 1e-6) - 1, bisect_left(ts, t - 1e-6)
    p = ts[i] if i >= 0 and t - ts[i] <= STEP + .01 else None
    q = ts[j] if j < len(ts) and ts[j] - t <= STEP + .01 else None
    if p is None or q is None or p == q:
        k = p if p is not None else q
        return [_grow(b, .15) for b in seen.get(k, ())]
    out, rest, f = [], list(seen[q]), (t - p) / (q - p)
    for a in seen[p]:
        near = lambda b: max(abs(a[0] + a[2] - b[0] - b[2]) / 2 / max(a[2] - a[0], b[2] - b[0]),
                             abs(a[1] + a[3] - b[1] - b[3]) / 2 / max(a[3] - a[1], b[3] - b[1]))
        b = min(rest, key=near, default=None)
        if b is not None and near(b) < 1.5:
            rest.remove(b)
            mid = [u + (v - u) * f for u, v in zip(a, b)]
            out.append(_grow(mid, .15, abs(a[0] + a[2] - b[0] - b[2]) * .2, abs(a[1] + a[3] - b[1] - b[3]) * .2))
        else:
            out.append(_grow(a, .3))
    return out + [_grow(b, .3) for b in rest]
