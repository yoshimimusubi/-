"""
編集シーン（字幕・勢いゲージ・まとめのカード）を作る。build_scene.py から読み込まれる。
単体では動かない（カットの開始フレームや動きの関数を build_scene.py と共有しているため）。
"""
W, H = 1920, 1080
edit = bpy.data.scenes.new("Edit")
edit.render.fps = FPS
edit.frame_start, edit.frame_end = 1, F_END
edit.render.resolution_x, edit.render.resolution_y = W, H
edit.render.resolution_percentage = 100
edit.view_settings.view_transform = "Standard"
se = edit.sequence_editor_create()

img = se.sequences.new_image("Render", "//frames/0001.png", channel=1, frame_start=1)
img.directory = "//frames/"
for f in range(2, F_END + 1):
    img.elements.append(f"{f:04d}.png")
for f, v in ((1, 0.0), (10, 1.0), (708, 1.0), (720, 0.0)):
    img.color_multiply = v
    img.keyframe_insert("color_multiply", frame=f)

FONT_STRIP = bpy.data.fonts.load(FONT_SANS, check_existing=True) if os.path.exists(FONT_SANS) else None
WHITE, ORANGE = (1, 1, 1, 1), (1.0, 0.72, 0.2, 1)
RED, GREEN, CYAN = (1.0, 0.36, 0.26, 1), (0.45, 0.95, 0.45, 1), (0.55, 0.88, 1.0, 1)


def fade_keys(st, f0, f1, fin, fout, peak=1.0):
    for fr, a in ((f0, 0.0 if fin else peak), (f0 + fin, peak), (f1 - fout, peak), (f1, 0.0 if fout else peak)):
        st.blend_alpha = a
        st.keyframe_insert("blend_alpha", frame=fr)


def caption(text, f0, f1, y=0.115, size=60, x=0.5, ch=6, color=WHITE, box=True, align="CENTER", fin=4, fout=4,
            box_color=(0.0, 0.0, 0.0, 0.66)):
    t = se.sequences.new_effect(name=text[:20], type="TEXT", channel=ch, frame_start=f0, frame_end=f1)
    t.text = text
    if FONT_STRIP:
        t.font = FONT_STRIP
    t.font_size = size
    t.color = color
    t.location = (x, y)
    t.align_x, t.align_y = align, "CENTER"
    t.use_box, t.box_color, t.box_margin = box, box_color, 0.012
    t.use_shadow = not box
    t.blend_type = "ALPHA_OVER"
    fade_keys(t, f0, f1, fin, fout)
    return t


def rect(name, color, f0, f1, ch, cx, cy, sx, sy, alpha=1.0, fin=4, fout=4):
    """画面比で中心 (cx, cy)・大きさ (sx, sy) の長方形"""
    c = se.sequences.new_effect(name=name, type="COLOR", channel=ch, frame_start=f0, frame_end=f1)
    c.color = color
    c.blend_type = "ALPHA_OVER"
    c.transform.scale_x, c.transform.scale_y = sx, sy
    c.transform.offset_x, c.transform.offset_y = (cx - 0.5) * W, (cy - 0.5) * H
    fade_keys(c, f0, f1, fin, fout, alpha)
    return c


# 1) タイトル
caption("ボクシンググローブは", 6, S2 - 2, y=0.83, x=0.70, size=84, ch=6, box=False, fin=6)
caption("刀で 止められる？", 12, S2 - 2, y=0.70, x=0.70, size=112, ch=7, color=ORANGE, box=False, fin=6)

# 2) 装置の説明
caption("ボクサー並みのパンチを マシンで再現（時速 約30km）", S2 + 3, S3A - 1, y=0.145, size=60)
caption("※ 刀は台に固定。グローブに 手は入っていません", S2 + 10, S3A - 1, y=0.055, size=38, ch=7, box=False)


def tag(text, f0, f1, slow0):
    caption(text, f0, f1, y=0.925, x=0.03, size=50, ch=8, align="LEFT", box_color=(0.62, 0.05, 0.03, 0.92), fin=3, fout=0)
    caption("超スローモーション", slow0, f1, y=0.848, x=0.03, size=34, ch=9, align="LEFT", box=False, fout=0)


# 3) 実験1
tag("実験① 刃（は）で 受ける", S3A, S4A, F1_HIT - 10)
caption("するどい刃を まっすぐ 当てると…？", S3A + 3, S3B + 8)
caption("革も スポンジも スパッと切れる", F1_CUT + 3, F1_END - 12)
caption("でも 止まらない！ 勢いは 半分以上 残る", F1_END - 9, S4A, ch=7, color=RED, size=66, fout=0)
# 4) 実験2
tag("実験② 平（ひら）で 受ける", S4A, S5A, F2_HIT - 10)
caption("刀の 横の面で 受けると…？", S4A + 3, S4B + 8)
caption("止まった！", F2_MAX - 12, F2_MAX + 11, size=72, color=GREEN)
caption("…けど 刀が 曲がった！ 横からの力に 弱い", F2_MAX + 13, S5A, ch=7, color=RED, size=66, fout=0)
# 5) 実験3
tag("実験③ 峰（みね）で 受ける", S5A, S6, F3_HIT - 10)
caption("刃の反対側、背中で 受けると…？", S5A + 3, S5B + 8)
caption("しっかり 止まった！", F3_MAX - 8, S5C, y=0.165, size=76, color=GREEN, fout=0)
caption("曲がりにくさは 横の面の 約20倍", F3_MAX - 2, S5C, y=0.062, size=44, ch=7, fout=0)
caption("ただし… 刃は 自分のほうを 向いている", S5C + 3, S6, size=66, color=ORANGE, fout=0)


# 勢いゲージ
def energy1(f):
    return 1 - 0.36 * clamp((x1(f) - X_EDGE) / CUT_MAX)


def energy_stop(xf, hit, peak):
    d = xf(peak) - xf(hit)
    return lambda f: 1.0 if f <= hit else (0.0 if f >= peak else clamp(1 - ((xf(f) - xf(hit)) / d) ** 1.6))


G_X, G_Y, G_W, G_H = 0.800, 0.925, 0.27, 0.030
for a, b, hit, end, fn in ((S3B + 8, S4A, F1_HIT, F1_END, energy1),
                           (S4B + 6, S5A, F2_HIT, F2_MAX, energy_stop(x2, F2_HIT, F2_MAX)),
                           (S5B + 6, S5C, F3_HIT, F3_MAX, energy_stop(x3, F3_HIT, F3_MAX))):
    rect("GaugeBG", (0.04, 0.04, 0.05), a, b, 10, G_X, G_Y, G_W + 0.010, G_H + 0.018, 0.82, fout=0)
    fl = rect("GaugeFill", (1.0, 0.42, 0.08), a, b, 11, G_X, G_Y, G_W, G_H, 1.0, fout=0)
    for f in range(a, b + 1):
        if f in (a, b) or hit - 1 <= f <= end + 1:
            fr = max(0.0005, fn(f))
            fl.transform.scale_x = G_W * fr
            fl.transform.offset_x = (G_X - 0.5 - G_W / 2 * (1 - fr)) * W      # 左端を固定
            fl.transform.keyframe_insert("scale_x", frame=f)
            fl.transform.keyframe_insert("offset_x", frame=f)
    rect("GaugeHalf", (1, 1, 1), a, b, 12, G_X, G_Y, 0.0014, G_H + 0.018, 0.8, fout=0)
    caption("パンチの勢い", a, b, y=G_Y, x=G_X - G_W / 2 - 0.014, size=36, ch=13, align="RIGHT", box=False, fout=0)
    caption("半分", a, b, y=G_Y - 0.047, x=G_X, size=26, ch=14, box=False, fout=0)

# 6) まとめ: 3 つの結果をカードで並べる
rect("Dim", (0.0, 0.0, 0.0), S6 + 8, F_END + 1, 2, 0.5, 0.5, 1.0, 1.0, 0.50, fin=12, fout=0)
CARD = 0.285
CARDS = [(0.185, S6 + 8, S4A - 4, "① 刃（は）", "×", "切れるけど 止まらない", RED),
         (0.500, S6 + 24, S5A - 4, "② 平（ひら）", "△", "止まるけど 刀が曲がる", ORANGE),
         (0.815, S6 + 40, F3_MAX, "③ 峰（みね）", "○", "しっかり 止まる", GREEN)]
END = F_END + 1
for k, (cx, f0, still, name, mark, result, col) in enumerate(CARDS):
    c0 = 15 + k * 5
    rect(f"CardFrame{k + 1}", col[:3], f0, END, c0, cx, 0.60, CARD + 0.008, CARD + 0.014, 1.0, fin=5, fout=0)
    st = se.sequences.new_image(f"Card{k + 1}", f"//frames/{still:04d}.png", channel=c0 + 1, frame_start=f0)
    st.directory = "//frames/"
    st.frame_final_end = END
    st.blend_type = "ALPHA_OVER"
    st.transform.scale_x = st.transform.scale_y = CARD
    st.transform.offset_x, st.transform.offset_y = (cx - 0.5) * W, (0.60 - 0.5) * H
    fade_keys(st, f0, END, 5, 0)
    caption(name, f0, END, y=0.815, x=cx, size=56, ch=c0 + 2, box=False, fin=5, fout=0)
    caption(mark, f0 + 5, END, y=0.655, x=cx - CARD / 2 + 0.040, size=120, ch=c0 + 3, color=col, box=False, fin=3, fout=0)
    caption(result, f0 + 5, END, y=0.395, x=cx, size=45, ch=c0 + 4, color=col, box=False, fin=5, fout=0)
caption("答え：止めるなら「峰」。でも 刃が自分を向くので おすすめしません", S6 + 60, END, y=0.225, size=56, ch=30,
        color=(0.05, 0.03, 0.02, 1), box_color=(1.0, 0.78, 0.30, 0.96), fin=5, fout=0)
caption("※ ざっくり計算をもとにした再現イメージです。危険なので 絶対にマネしないでください", S6 + 66, END, y=0.075, size=36,
        ch=31, box=False, fin=5, fout=0)
rect("FadeOut", (0, 0, 0), F_END - 12, END, 32, 0.5, 0.5, 1, 1, 1.0, fin=12, fout=0)

# 動画出力設定
edit.render.image_settings.file_format = "FFMPEG"
edit.render.ffmpeg.format = "MPEG4"
edit.render.ffmpeg.codec = "H264"
edit.render.ffmpeg.constant_rate_factor = "HIGH"
edit.render.ffmpeg.ffmpeg_preset = "GOOD"
edit.render.ffmpeg.audio_codec = "AAC"
edit.render.ffmpeg.audio_bitrate = 192
edit.render.filepath = "//katana_vs_glove.mp4"
