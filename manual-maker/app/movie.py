"""やわらかい解説動画を作る。

表紙 → 使う物 → 手順ごとに「やること」と「チェックポイント」 → おわり、の順。
使うのは、顔や名札をぼかしたあとの写真と短い動画だけ。読み上げの声と BGM を重ねる（sound.py）。
場面の長さは、声があれば読み上げに、なければ文字を読む速さに合わせる。
"""
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import budoux
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import media, sound, voice

FPS = media.FPS
FONTS = Path(__file__).parent / "fonts"
INK, SUB, GREEN, SUN, CORAL, WHITE = "#4a3f35", "#75685b", "#2f7d5b", "#ffd86b", "#f6a48c", "#ffffff"
READ = 8.0  # 1 秒に読む文字数の目安
FADE = 8    # 場面の変わり目を重ねるコマ数
LOGO = Path(__file__).parent / "static" / "sketter.png"  # スケッターの公式ロゴ。色と形は変えない
VERSION = "soft4"  # 見た目を変えたら上げる（前に作った動画も、次に開いて直したときに作り直される）
CALM, ASK = "覚えてこなくて大丈夫。気楽に見てくださいね", "分からないことは、当日いつでも職員に聞いてくださいね"
_phrases = budoux.load_default_japanese_parser()


# --- 文字 ---
@lru_cache(64)
def font(size: int, bold=True):
    return ImageFont.truetype(str(FONTS / f"ZenMaruGothic_{'700Bold' if bold else '500Medium'}.ttf"), size)


def wrap(text: str, f, width: float) -> list[str]:
    """文節の切れ目で改行し、各行の長さをそろえる。"""
    units = []
    for p in _phrases.parse(re.sub(r"\s*\n\s*", " ", text.strip())):
        if f.getlength(p) <= width:
            units.append(p)
            continue
        for ch in p:  # 1 行に入らない長い言葉だけ、文字の間で折る
            if units and ch in "、。，．）」』】ー・？！ぁぃぅぇぉっゃゅょァィゥェォッャュョ":
                units[-1] += ch
            else:
                units.append(ch)

    size = lambda a, b: f.getlength("".join(units[a:b]).strip().rstrip("、。"))
    # best[i] = (行数, 見た目の悪さ, 前の切れ目)。行数が最少のうち、長さがそろい「、」の後で折れる切り方を選ぶ
    best = [(0, 0.0, 0)] + [(10 ** 6, 0.0, 0)] * len(units)
    for b in range(1, len(units) + 1):
        for a in range(b - 1, -1, -1):
            w = size(a, b)
            if w > width and b - a > 1:
                break
            bad = (1 - min(w / width, 1)) ** 2 + (.25 if b < len(units) and units[b - 1][-1] not in "、。" else 0)
            best[b] = min(best[b], (best[a][0] + 1, best[a][1] + bad, a))
    rows, b = [], len(units)
    while b:
        a = best[b][2]
        rows.append("".join(units[a:b]).strip())
        b = a
    return [x for x in reversed(rows) if x]


def fit(text, sizes, width, lines, bold=True):
    """lines 行に収まるいちばん大きい文字を選ぶ。"""
    for s in sizes:
        f = font(s, bold)
        got = wrap(text, f, width)
        if len(got) <= lines:
            break
    return got, f, s


# --- 絵の部品。2 倍の大きさで描いて縮め、ふちをなめらかにする ---
class Pen:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (round(w * 2), round(h * 2)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, r, fill, line=None, lw=0):
        self.d.rounded_rectangle((x * 2, y * 2, (x + w) * 2, (y + h) * 2), r * 2, fill, line, round(lw * 2))

    def dot(self, x, y, rx, fill, ry=None):
        ry = ry or rx
        self.d.ellipse(((x - rx) * 2, (y - ry) * 2, (x + rx) * 2, (y + ry) * 2), fill)

    def text(self, x, y, s, f, fill=INK, anchor="mm"):
        self.d.text((x * 2, y * 2), s, fill, font(f.size * 2, "Bold" in f.path), anchor)

    def lines(self, x, y, rows, f, gap, fill=INK, anchor="mm"):
        """y は 1 行目の中心。"""
        for i, s in enumerate(rows):
            self.text(x, y + i * gap, s, f, fill, anchor)

    def line(self, pts, fill, w):
        self.d.line([(x * 2, y * 2) for x, y in pts], fill, round(w * 2), "curve")
        for x, y in pts:
            self.dot(x, y, w / 2, fill)

    def tick(self, x, y, r):
        self.dot(x, y, r, GREEN)
        self.line([(x - r * .42, y + r * .02), (x - r * .1, y + r * .34), (x + r * .44, y - r * .32)], WHITE, r * .2)


class Sprite:
    """透ける絵 1 枚と、置く場所（左上）。"""

    def __init__(self, x, y, pen: Pen, shadow=0):
        im = pen.im
        if shadow:
            m = shadow * 3
            big = Image.new("RGBA", (im.width + m * 4, im.height + m * 4), (0, 0, 0, 0))
            tone = Image.new("RGBA", im.size, (120, 90, 50, 0))
            tone.putalpha(im.getchannel("A").point(lambda v: v * 34 // 255))
            big.paste(tone, (m * 2, m * 2 + shadow))
            big = big.filter(ImageFilter.GaussianBlur(shadow * 1.6))
            big.alpha_composite(im, (m * 2, m * 2))
            im, x, y = big, x - m, y - m
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        a = np.asarray(im, np.float32)
        self.x, self.y, self.a = round(x), round(y), a[:, :, 3:] / 255
        self.rgb = a[:, :, :3] * self.a

    def put(self, img: np.ndarray, op=1.0, dy=0.0, zoom=1.0):
        if op <= 0:
            return
        rgb, a, x, y = self.rgb, self.a, self.x, self.y + round(dy)
        if abs(zoom - 1) > .004:
            h, w = a.shape[:2]
            m = np.float32([[zoom, 0, w * (1 - zoom) / 2], [0, zoom, h * (1 - zoom) / 2]])
            rgb, a = cv2.warpAffine(rgb, m, (w, h)), cv2.warpAffine(a, m, (w, h))[:, :, None]
        H, W = img.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + a.shape[1]), min(H, y + a.shape[0])
        if x1 <= x0 or y1 <= y0:
            return
        cut = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        at = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = (at * (1 - a[cut] * op) + rgb[cut] * op + .5).astype(np.uint8)


def ease(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def pop(t):
    """少しふくらんでから落ち着く動き。"""
    t = min(1.0, max(0.0, t))
    return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2


def rise(s: Sprite, img, t, start, far=18):
    k = ease((t - start) / .45)
    s.put(img, k, (1 - k) * far)


# --- 画面の割りつけ ---
class Stage:
    def __init__(self, w, h):
        """w, h は元の動画の大きさ。縦向きか横向きかで置き場所を変える。"""
        self.tall = h > w
        self.w, self.h = (720, 1280) if self.tall else (1280, 720)
        self.cx = self.w / 2
        top, bottom, side = (138, 1118, 60) if self.tall else (104, 616, 60)
        k = min((self.w - side * 2) / w, (bottom - top) / h)
        self.cw, self.ch = round(w * k) // 2 * 2, round(h * k) // 2 * 2
        self.x, self.y = (self.w - self.cw) // 2, top + (bottom - top - self.ch) // 2
        self.text_bottom = 1236 if self.tall else 696
        self.base = self._paper()
        self.card = self._empty_card()
        m = Pen(self.cw, self.ch)
        m.box(0, 0, self.cw, self.ch, 26, WHITE)
        self.mask = np.asarray(m.im.getchannel("A").resize((self.cw, self.ch), Image.LANCZOS), np.float32)[:, :, None] / 255

    def _paper(self):
        w, h = self.w, self.h
        p = Pen(w, h)
        p.box(0, 0, w, h, 0, "#fff8ea")
        for x, y, r, c in ((.02, .05, 200, "#ffeccb"), (1.0, .2, 150, "#e2f2e6"), (.0, .66, 130, "#e2f2e6"), (.98, .95, 220, "#ffe6da"), (.1, 1.0, 120, "#ffeccb")):
            p.dot(w * x, h * y, r, c)
        for x, y, r, c in ((.9, .045, 9, "#ffd9a8"), (.95, .07, 5, "#bfe0cb"), (.05, .4, 7, "#ffd9a8"), (.96, .52, 8, "#ffd0bf"), (.04, .87, 6, "#bfe0cb"), (.5, .975, 5, "#ffd9a8")):
            p.dot(w * x, h * y, r, c)
        return np.asarray(p.im.convert("RGB").resize((w, h), Image.LANCZOS)).copy()

    def _empty_card(self):
        """写真のような白いふち。"""
        p = Pen(self.cw + 24, self.ch + 24)
        p.box(0, 0, self.cw + 24, self.ch + 24, 36, WHITE)
        out = self.base.copy()
        Sprite(self.x - 12, self.y - 12, p, 10).put(out)
        return out

    def picture(self, img: np.ndarray, veil=0.0) -> np.ndarray:
        """枠の中に動画の 1 コマを入れる。veil は白くかすませる強さ。"""
        out = self.card.copy()
        at = out[self.y:self.y + self.ch, self.x:self.x + self.cw]
        if veil:
            img = cv2.addWeighted(img, 1 - veil, np.full_like(img, (255, 248, 234)), veil, 0)
        out[self.y:self.y + self.ch, self.x:self.x + self.cw] = (at * (1 - self.mask) + img * self.mask + .5).astype(np.uint8)
        return out

    # 部品
    def logo(self, y, h) -> Sprite:
        im = Image.open(LOGO).convert("RGBA")
        w = h * im.width / im.height
        p = Pen(w, h)
        p.im = im.resize(p.im.size, Image.LANCZOS)
        return Sprite(self.cx - w / 2, y, p)

    def words(self, y, text, sizes, lines, width=None, bold=True, fill=INK) -> tuple[Sprite, float]:
        """中央ぞろえの文。返すのは絵と、次に置ける高さ。"""
        rows, f, s = fit(text, sizes, width or self.w * .84, lines, bold)
        gap = s * 1.5
        p = Pen(self.w, gap * len(rows))
        p.lines(self.cx, gap / 2, rows, f, gap, fill)
        return Sprite(0, y, p), y + gap * len(rows)

    def pill(self, y, text, size=30, fill=SUN, ink=INK, x=None) -> Sprite:
        f = font(size)
        w, h = f.getlength(text) + size * 1.6, size * 1.8
        p = Pen(w, h)
        p.box(0, 0, w, h, h / 2, fill)
        p.text(w / 2, h / 2, text, f, ink)
        return Sprite((self.cx if x is None else x) - w / 2, y, p, 4)

    def head(self, no, total, title) -> Sprite:
        """番号と見出し、いまどこまで進んだか。"""
        p = Pen(self.w, 128)
        y = 78 if self.tall else 56
        rows, f, s = fit(title, (44, 40, 36, 32, 28, 24), self.w - 220, 1)
        if len(rows) > 1:
            rows, f, s = fit(title, (30, 26, 22), self.w - 220, 2)
        w = max(f.getlength(r) for r in rows)
        x = self.cx - (w + 82) / 2
        p.dot(x + 32, y, 32, GREEN)
        p.text(x + 32, y - 1, str(no), font(38), WHITE)
        p.lines(x + 82, y - (len(rows) - 1) * s * .62, rows, f, s * 1.24, anchor="lm")
        if total > 1:
            step = 22
            x = self.cx - (total * step + 18) / 2 + step / 2
            for i in range(1, total + 1):
                if i == no:
                    p.box(x - 7, 11, 32, 10, 5, GREEN)
                    x += 18
                else:
                    p.dot(x, 16, 5, "#b9dcc7" if i < no else "#eadfcd")
                x += step
        return Sprite(0, 0, p)

    def bubble(self, text) -> Sprite:
        """下に出る説明。"""
        w = 664 if self.tall else 1040
        rows, f, s = fit(text, (38, 36, 34, 32), w - 72, 2, False)
        if len(rows) == 2 and rows[0][-1] != "、":  # 少し小さくすれば「、」で折れるときは、そちらを選ぶ
            for z in range(s - 2, 31, -2):
                got = wrap(text, font(z, False), w - 72)
                if got[0][-1] == "、" or len(got) == 1:
                    rows, f, s = got, font(z, False), z
                    break
        if len(rows) > 2:
            rows, f, s = fit(text, (36, 34, 32, 30, 27), w - 72, 3, False)
        gap = s * 1.42
        w = min(w, max(f.getlength(r) for r in rows) + 80)
        h = gap * len(rows) + 40
        p = Pen(w, h)
        p.box(0, 0, w, h, 34, WHITE)
        p.lines(w / 2, h / 2 - gap * (len(rows) - 1) / 2, rows, f, gap)
        return Sprite(self.cx - w / 2, self.text_bottom - h, p, 8)

    def check(self, checks, note) -> list[tuple[Sprite, float]]:
        """チェックポイントの札。[(絵, 出てくる時刻)] の順に重ねる。"""
        w = 600 if self.tall else 760
        lay, y = [], 66
        for c in checks:
            rows, f, s = fit(c, (40, 37, 34, 31, 28), w - 150, 2)
            lay.append(("check", rows, f, s * 1.36, y))
            y += max(60, s * 1.36 * len(rows)) + 20
        if note:
            rows, f, s = fit(note, (31, 29, 27, 25), w - 96, 4, False)
            y += 8 if checks else 0
            lay.append(("note", rows, f, s * 1.45, y))
            y += s * 1.45 * len(rows) + (28 if checks else 8)
        h = y + 22
        x, top = self.cx - w / 2, self.text_bottom - h  # 写真の見せたい所を隠さないよう、下に寄せる
        p = Pen(w, h + 40)
        p.box(0, 34, w, h, 40, WHITE, SUN, 5)
        name, f = "チェックポイント" if checks else "ひとこと", font(36)
        pw = f.getlength(name) + 72
        p.box((w - pw) / 2, 0, pw, 72, 36, SUN)
        p.text(w / 2, 35, name, f)
        out, t = [(Sprite(x, top - 34, p, 12), .1)], .4
        for kind, rows, f, gap, y in lay:
            hh = gap * len(rows)
            if kind == "check":
                hh = max(60, hh)
                q = Pen(w, hh)
                q.tick(66, hh / 2, 25)
                q.lines(112, hh / 2 - gap * (len(rows) - 1) / 2, rows, f, gap, anchor="lm")
            else:
                q = Pen(w, hh + 20)
                if checks:
                    for i in range(48, w - 40, 16):
                        q.dot(i, 2, 2.2, "#e6d6bb")
                q.lines(w / 2, (20 if checks else 0) + gap / 2, rows, f, gap, SUB)
            out.append((Sprite(x, top + y, q), t))
            t += .3 + sum(map(len, rows)) / READ * .6
        return out


# --- 読み上げる文 ---
def _stop(x):
    x = x.strip()
    return x if not x or x[-1] in "。！？" else x + "。"


def _sentences(s):
    return [x for x in re.findall(r"[^。]+。?", s["text"].strip()) if x.strip("。 ")] or [s["title"]]


def _fine(checks) -> list[str]:
    """「〜ている」という目印を、「〜ていれば、大丈夫です」と声をかける形にする。"""
    out = []
    for i, x in enumerate(checks):
        if i < len(checks) - 1 and x.endswith(("いる", "ある")):
            out.append(x[:-1] + ("て、" if x.endswith("いる") else "って、"))
        elif x.endswith("る"):
            out.append(x[:-1] + "れば、大丈夫です。")
        elif x.endswith("ない"):
            out.append(x[:-1] + "ければ、大丈夫です。")
        else:
            out.append(_stop(x) + "これで、大丈夫です。")
    return out


def _cover_says(d):
    return [_stop(x) for x in (d["title"], d["lead"], CALM) if x.strip()]


def _things_says(items):
    return ["使う物は、" + "、".join(i["name"].strip() for i in items) + "です。"]


def _check_says(s):
    return _fine(s.get("checks", [])) + [_stop(s["caution"])] * bool(s["caution"].strip())


def _end_says(d):
    return [_stop(x) for x in ("これで、ひととおりです", d["done_when"], ASK.replace("当日", "当日、")) if x.strip()]


def _items(d):
    return [i for i in d["items"] if i["name"].strip()][:5]


def narration(d: dict) -> list[str]:
    """動画で読み上げる文の全部。"""
    out = _cover_says(d) + (_things_says(_items(d)) if _items(d) else [])
    for s in d["steps"]:
        out += [_stop(x) for x in _sentences(s)] + _check_says(s)
    return out + _end_says(d)


def beats(snd, says, silent, total, first=.4, gap=.28, tail=.7):
    """順に読み上げて、(それぞれを画面に出す時刻, 場面の長さ) を返す。声がなければ、決めてある時刻のまま。"""
    if not snd.voiced:
        return silent, total
    starts, t = [], first
    for x in says:
        starts.append(t)
        t = snd.put(t, x) + gap
    return starts, max(2.6, t - gap + tail)


def told(snd, at, total, texts):
    """場面に出る文を、読み上げに合わせて 1 つずつ字幕に残す。声がなければ、まとめて 1 つにする。"""
    texts, snd.long = [x for x in texts if x.strip()], total
    if snd.voiced:
        for x, a, b in zip(texts, at, [*at[1:], total]):
            snd.cue(a, b, [x])
    else:
        snd.cue(0, total, texts)


# --- 場面。どれも (コマを順に返すもの)。1 コマめを返す前に、場面の長さと字幕を snd に残す ---
def _cover(st: Stage, d: dict, snd):
    logo = st.logo(*((270, 72) if st.tall else (92, 60)))
    title, y2 = st.words(430 if st.tall else 212, d["title"], (68, 62, 56, 50, 44, 38), 3 if st.tall else 2)
    lead, y3 = st.words(y2 + 14, d["lead"], (34, 32, 30, 27), 3, bold=False, fill=SUB) if d["lead"] else (None, y2)
    calm = st.pill(max(y3 + 44, st.h * (.74 if st.tall else .83)), CALM, 27)
    at, total = beats(snd, _cover_says(d), [.25, .6, 1.1] if lead else [.25, 1.1], 3.6)
    told(snd, at, total, [d["title"], d["lead"], CALM])
    for i in range(int(total * FPS)):
        t, img = i / FPS, st.base.copy()
        logo.put(img, ease(t / .3))
        rise(title, img, t, min(at[0], .25))
        if lead:
            rise(lead, img, t, at[1])
        rise(calm, img, t, at[-1])
        yield img


def _things(st: Stage, items: list[dict], snd):
    w = 620 if st.tall else 820
    y, rows = 0, []
    for it in items:
        a, f, s = fit(it["name"], (36, 33, 30, 27), w - 128, 2)
        b, g, z = fit(it["place"], (28, 26, 24), w - 128, 2, False) if it["place"] else ([], None, 0)
        h = s * 1.4 * len(a) + z * 1.45 * len(b) + (30 if st.tall else 20)
        rows.append((y, h, a, f, s, b, g, z))
        y += h
    y0 = max(150, (st.h - y) / 2 - 10)
    panel = Pen(w, y + 36)
    panel.box(0, 0, w, y + 36, 40, WHITE)
    panel = Sprite(st.cx - w / 2, y0, panel, 12)
    head = st.pill(y0 - 98, "使う物", 38)
    parts = []
    for n, (ry, h, a, f, s, b, g, z) in enumerate(rows):
        p = Pen(w, h)
        if n:
            for i in range(44, w - 36, 16):
                p.dot(i, 2, 2.2, "#e6d6bb")
        c = h / 2 - (s * 1.4 * len(a) + z * 1.45 * len(b)) / 2
        p.dot(58, c + s * .7, 13, ("#8ccfa9", CORAL, SUN)[n % 3])
        p.lines(92, c + s * .7, a, f, s * 1.4, anchor="lm")
        p.lines(92, c + s * 1.4 * len(a) + z * .72, b, g, z * 1.45, SUB, "lm")
        parts.append(Sprite(st.cx - w / 2, y0 + 18 + ry, p))
    n = sum(len(i["name"]) + len(i["place"]) for i in items)
    _, total = beats(snd, _things_says(items), [], min(7, max(3, 1.6 + n / READ * .8)))
    snd.long = total
    snd.cue(0, total, ["使う物", *(i["name"] for i in items)], k="join")
    for i in range(int(total * FPS)):
        t, img = i / FPS, st.base.copy()
        rise(panel, img, t, 0)
        head.put(img, ease(t / .3), 0, pop(t / .45))
        for k, p in enumerate(parts):
            rise(p, img, t, .3 + k * .25, 12)
        yield img


def _explain(st: Stage, clip: Path, no, total, s, snd):
    """動きを見せながら、やることを 1 文ずつ出す。短い動画は最後のコマで止め、長い動画は少し早回しにする。"""
    says = _sentences(s)
    length = media.probe(clip)["duration"]
    if snd.voiced:
        at, t = beats(snd, map(_stop, says), [], 0, .45, .4, .5)
        total_t = max(t, min(6.0, length))
        ends = np.array([x - .1 for x in at[1:]] + [total_t])
    else:
        need = [max(1.8, len(x) / READ + .8) for x in says]
        total_t = max(sum(need), min(6.0, length))
        ends = np.cumsum(need) * total_t / sum(need)
    snd.long = total_t
    snd.cue(0, total_t, [s["text"].strip() or s["title"]], h=[str(no), s["title"].strip()], at=[round(snd.now + x, 2) for x in (at if snd.voiced else [0, *ends[:-1]])])
    speed = min(2.0, max(.8, length / total_t))
    head, bubbles = st.head(no, total, s["title"]), [st.bubble(x) for x in says]
    frames, pos, cur = media._reader(clip, 0, min(length, total_t * speed) + .1, st.cw, st.ch), -1, None
    for i in range(int(total_t * FPS)):
        while pos < int(i * speed):
            nxt = next(frames, None)
            if nxt is None:
                break
            cur, pos = nxt, pos + 1
        if cur is None:
            raise media.MediaError("empty clip")
        t, img = i / FPS, st.picture(cur)
        head.put(img)
        k = min(int(np.searchsorted(ends, t, "right")), len(says) - 1)
        since = t - (ends[k - 1] if k else 0)
        bubbles[k].put(img, ease(since / .25), 0, .94 + .06 * pop(since / .4))
        yield img
    for _ in frames:  # 残りを読み切ってから閉じる
        pass


def _check(st: Stage, photo: Path, no, total, s, snd):
    img0 = cv2.resize(np.array(Image.open(photo).convert("RGB")), (st.cw, st.ch), interpolation=cv2.INTER_AREA)
    base = st.picture(img0, .22)
    st.head(no, total, s["title"]).put(base)
    parts = st.check(s.get("checks", []), s["caution"].strip())
    n = sum(map(len, s.get("checks", []))) + len(s["caution"])
    at, total_t = beats(snd, _check_says(s), [x for _, x in parts[1:]], max(2.8, 1.3 + n / READ), .85, .3, .7)
    snd.long = total_t
    snd.cue(0, total_t, ["チェックポイント" if s.get("checks") else "気をつけること", *s.get("checks", []), s["caution"]], h=[str(no), s["title"].strip()], k="list", w=bool(s.get("checks") and s["caution"].strip()))
    snd.chime(.12)
    for i in range(int(total_t * FPS)):
        t, img = i / FPS, base.copy()
        parts[0][0].put(img, ease((t - .1) / .25), 0, .9 + .1 * pop((t - .1) / .45))
        for (p, _), t0 in zip(parts[1:], at):
            rise(p, img, t, t0 - .1, 14)
        yield img


def _end(st: Stage, d: dict, snd):
    done = d["done_when"].strip()
    y = (380 if done else 460) if st.tall else 130 if done else 220
    title, y = st.words(y, "これで、ひととおりです", (54,), 1)
    parts = []
    if done:
        w = 620 if st.tall else 860
        rows, f, s = fit(done, (34, 32, 30, 27, 25), w - 90, 4 if st.tall else 2, False)
        h = s * 1.5 * len(rows) + 92
        p = Pen(w, h)
        p.box(0, 28, w, h - 28, 36, WHITE)
        f2, name = font(28), "ここまでできたら終わり"
        pw = f2.getlength(name) + 52
        p.box((w - pw) / 2, 0, pw, 56, 28, "#cfead9")
        p.text(w / 2, 27, name, f2)
        p.lines(w / 2, 74 + s * .75, rows, f, s * 1.5)
        parts.append(Sprite(st.cx - w / 2, y + 26, p, 10))
        y += 26 + h
    parts.append(st.words(y + 34, ASK, (34, 32, 30), 2, 600 if st.tall else 1000, False, SUB)[0])
    at, total = beats(snd, _end_says(d), [.2, .6, 1.1] if done else [.2, .6], 3.4 + len(done) / READ, tail=1.8)
    told(snd, at, total, ["これで、ひととおりです", done, ASK])
    credit = st.words(st.h - (64 if st.tall else 44), f"声　{voice.CREDIT}", (22,), 1, bold=False, fill=SUB)[0] if snd.voiced else None
    logo = st.logo(*((1090, 52) if st.tall else (616, 40)))
    for i in range(int(total * FPS)):
        t, img = i / FPS, st.base.copy()
        logo.put(img, ease(t / .3))
        rise(title, img, t, min(at[0], .2))
        for p, t0 in zip(parts, at[1:]):
            rise(p, img, t, t0)
        if credit:
            rise(credit, img, t, at[-1])
        yield img


def script(d: dict) -> list:
    """動画に出る文。これが変わったら作り直す。"""
    return [d["title"], d["lead"], d["done_when"], [[i["name"], i["place"]] for i in d["items"]], d.get("yomi", []),
            [[s["id"], s["title"], s["text"], s["caution"], s.get("checks", [])] for s in d["steps"]]]


def scenes(d: dict, folder: Path, files: dict, size, snd):
    st, n = Stage(*size), len(d["steps"])
    yield st, _cover(st, d, snd)
    if _items(d):
        yield st, _things(st, _items(d), snd)
    for i, s in enumerate(d["steps"], 1):
        yield st, _explain(st, folder / f"{files[s['id']]}.mp4", i, n, s, snd)
        if s.get("checks") or s["caution"].strip():
            yield st, _check(st, folder / f"{files[s['id']]}.jpg", i, n, s, snd)
    yield st, _end(st, d, snd)


def cues(d: dict, folder: Path, files: dict, size, snd: sound.Track) -> list[dict]:
    """動画を書き出さずに、字幕の時刻だけを出す（字幕を残していなかったころの動画のため）。"""
    count = 0
    for _, frames in scenes(d, folder, files, size, snd):
        snd.now = count / FPS
        next(frames)
        frames.close()
        count += int(snd.long * FPS)
    return snd.cues


def make(d: dict, folder: Path, files: dict, size, dst: Path, snd: sound.Track) -> list[dict]:
    """d は手順書の中身、files は手順ごとの写真・動画の名前、size は元の動画の大きさ、snd は音の入れ物。字幕の時刻を返す。"""
    enc, last, count = None, None, 0
    mute, wav = dst.with_suffix(".mute.mp4"), dst.with_suffix(".wav")
    try:
        for st, frames in scenes(d, folder, files, size, snd):
            snd.now = count / FPS
            if enc is None:
                enc = subprocess.Popen([media.ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{st.w}x{st.h}",
                                        "-r", str(FPS), "-i", "-", *media.ENC, "-an", str(mute)], stdin=subprocess.PIPE)
            before, img = last, None
            for i, img in enumerate(frames):
                if before is not None and i < FADE:
                    k = (i + 1) / (FADE + 1)
                    img = cv2.addWeighted(img, k, before, 1 - k, 0)
                enc.stdin.write(img.tobytes())
                count += 1
            if last is None:  # 表紙を、再生前に見える絵にする
                Image.fromarray(img).save(dst.with_suffix(".jpg"), quality=88)
            last = img
    finally:
        if enc:
            enc.stdin.close()
            code = enc.wait()
    if code:
        raise media.MediaError("movie encode failed")
    if not (snd.voiced or snd.music):
        mute.replace(dst)
        return snd.cues
    snd.save(count / FPS, wav)
    media.run(["-i", str(mute), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)])
    mute.unlink()
    wav.unlink()
    return snd.cues
