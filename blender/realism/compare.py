"""python compare.py 静止画フォルダ 出力フォルダ ：1段階ごとの「前 / 後」の比較画像を作る（上 = 全体、下 = 拡大）"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
F = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", n)
# 番号: (題名, 説明, 拡大する場所 = 左, 上, 幅（画面の割合）)
I = {1: ("HDRI（環境光）", "本物の夕空を写した光で全体を照らす", (.20, .02, .42)), 2: ("パーティクル（雨や粒子）", "雨・床の波紋・はねる水しぶきを追加", (.22, .52, .36)),
     3: ("プロシージャル生成（汚れ・経年変化）", "さび・雨だれ・塗装はげ・床のひびを計算で作る", (.30, .28, .28)), 4: ("ソフトシャドウ（柔らかい影）", "大きな面の光に替えて、影のふちをぼかす", (.20, .58, .42)),
     5: ("PBRマテリアル（現実的な質感）", "塗装・金属・ガラスを、実物に近い反射に", (.22, .08, .36)), 6: ("リフレクション（映り込み）", "ぬれた床と機体に、光と機体が映る", (.18, .58, .42)),
     7: ("ノーマルマップ（表面の凹凸）", "鋳物の肌・傷・リベット・水滴の凹凸", (.34, .30, .24)), 8: ("サブサーフェス・スキャタリング", "ひれの膜と牙に、光がしみ込んで透ける", (.46, .20, .28)),
     9: ("ブルーム（光のにじみ）", "ランプと強い反射のまわりが、ふわっと光る", (.14, .02, .32)), 10: ("ボリューメトリックライト（光の筋）", "雨でけむった空気に、投光器の光の筋が出る", (.10, .00, .60)),
     11: ("モーションブラー（動きの残像）", "雨と背景が、動いた分だけ流れる（プロペラも同じ）", (.69, .02, .29)), 12: ("カラーグレーディング（色調補正）", "影は青く、光は暖かく、周りを少し暗く", (.20, .10, .55))}
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); W, H, B = 960, 540, 76; im = lambda n: Image.open(f"{src}/{n:02d}.png").convert("RGB")
for n in [k for k in I if os.path.exists(f"{src}/{k:02d}.png") and os.path.exists(f"{src}/{k - 1:02d}.png")]:
    t, e, (x, y, w) = I[n]; P = Image.new("RGB", (W * 2 + 6, B + H * 2 + 6), (14, 16, 18)); d = ImageDraw.Draw(P); d.text((20, 14), f"{chr(0x2460 + n - 1)} {t}", font=F(38), fill=(240, 182, 50)); d.text((W * 2 - 14 - d.textlength(e, font=F(24)), 26), e, font=F(24), fill=(225, 228, 230))
    for i, k in enumerate((n - 1, n)):
        a = im(k); X = i * (W + 6); P.paste(a.resize((W, H), Image.LANCZOS), (X, B)); q = (round(x * a.width), round(y * a.height), round((x + w) * a.width), round((y + w) * a.height)); P.paste(a.crop(q).resize((W, H), Image.LANCZOS), (X, B + H + 6)); d = ImageDraw.Draw(P)
        d.rectangle((X + x * W, B + y * H, X + (x + w) * W, B + (y + w) * H), outline=(240, 182, 50), width=2)
        for yy, s in ((B, ("変更前", "変更後")[i]), (B + H + 6, "拡大")): d.rectangle((X, yy, X + 24 + d.textlength(s, font=F(26)), yy + 42), fill=((60, 64, 68), (176, 62, 30))[i]); d.text((X + 12, yy + 6), s, font=F(26), fill="white")
    P.save(f"{out}/{n:02d}.jpg", quality=93)
