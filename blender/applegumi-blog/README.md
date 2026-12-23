# あっぷるぐみ ブログ解説動画（5 本）

公式ブログ（https://applegumi.com/blog ）の記事を、書いたタレント本人が解説している形の短い動画にしたもの。
1920×1080 / 30fps、字幕・ナレーション・BGM・効果音つき。

| # | ファイル | タレント | 元の記事 |
|---|---|---|---|
| 1 | `videos/1_yui.mp4` | 白衣 ゆい | 脂肪肝の記事を読んだあと、最初の一歩は「記録」からで大丈夫です |
| 2 | `videos/2_ume.mp4` | みもり うめ | 睡眠薬が不安なとき、ひとりで決めなくていいです |
| 3 | `videos/3_kurono.mp4` | 胡蝶 くろの | 休み方が合わない日も、自分を責めなくて大丈夫です |
| 4 | `videos/4_marino.mp4` | 宇迦元 まりの | 疲れた日に甘いものが欲しくなる理由 |
| 5 | `videos/5_chloe.mp4` | クロエ・フォリウム | 介護の相談は、困りきる前にしていいです |

## 公開前に確認すること

- **声は本人ではなく音声合成（VOICEVOX Nemo）の仮ナレーション。** 本人の声に差し替えるときは下の手順を使う
- 合成音声のまま公開する場合は「VOICEVOX Nemo」のクレジットが必要（動画の最後に表示済み。概要欄にも書くと確実）
- 健康・介護の内容は、記事に書かれている範囲だけを短くまとめたもの。医療監修の担当者に台本（`scripts.py`）を見てもらう

## 絵について

- タレントは公式サイトの立ち絵をそのまま使用。背景の白を抜いて白フチを付けただけで、顔や服は変えていない
- 部屋（`room.py`）と小物（`props.py`）は Blender で作ったオリジナル

## 作り直しかた

必要なもの: Blender 4.0、Node.js + Playwright、ffmpeg、Python（numpy / scipy / Pillow、あれば oidn）、
VOICEVOX Nemo エンジン、フォント M PLUS Rounded 1c（Bold / ExtraBold / Black を `assets/fonts/` に置く）

```bash
python fetch_talent.py --out img/                       # 立ち絵とロゴを取得
python sticker.py --src img/ --out assets/talent/       # 背景を抜いて白フチを付ける
blender -b -P room.py  -- --out bg_raw/ --samples 16    # 部屋
blender -b -P props.py -- --out props_raw/ --poses 20 --size 420 --samples 14   # 小物
python assets.py --bg bg_raw/ --props props_raw/ --out assets/                  # ノイズ除去
# img/logo.png の余白を切り落として assets/logo.png に置く
python voice.py --out work/ && for k in yui ume kurono marino chloe; do python mix.py work/$k; done
for k in yui ume kurono marino chloe; do
  node render.js work/$k work/$k/video.mp4
  ffmpeg -y -i work/$k/video.mp4 -i work/$k/audio.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart work/$k.mp4
done
```

- 言葉を直すとき: `scripts.py` の `say`（読み上げ）と `cap`（字幕）を直して `voice.py` 以降をやり直す
- 本人の声に差し替えるとき: `work/<名前>/voice.npy`（48kHz モノラル）を録音に置き換え、`timeline.json` の各 `start` / `end` / `at` を録音に合わせる
