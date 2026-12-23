# 刀でボクシンググローブは止められる？（30 秒アニメーション）

パンチマシンに付けたボクシンググローブを、台に固定した刀の「刃・平・峰」で受けたらどうなるかを
比べる解説アニメーション。Blender と Python スクリプトだけで作っています（外部素材なし）。

- 完成動画: `katana_vs_glove.mp4`（1920×1080 / 24fps / 30 秒 / 字幕・効果音付き）
- 登場するのは機械とグローブだけで、人やけがの描写はありません

## 構成

| 秒 | カット | 内容 |
|---|---|---|
| 0〜3.8 | タイトル | 「ボクシンググローブは 刀で 止められる？」 |
| 3.8〜7 | 装置の説明 | ボクサー並みのパンチ（時速 約30km）をマシンで再現。刀は台に固定、グローブに手は入っていない |
| 7〜13 | 実験① 刃 | スパッと切れるが止まらない。勢いは半分以上残る |
| 13〜18.7 | 実験② 平（横の面） | 止まるが、刀が曲がる |
| 18.7〜24.7 | 実験③ 峰（背） | しっかり止まる。ただし刃が自分のほうを向く |
| 24.7〜30 | まとめ | 3 つの結果を並べて「止めるなら峰。でもおすすめしない」 |

## 内容の根拠（ざっくり計算）

実験データではなく、`physics_estimate.py` の概算をもとにした再現イメージです。

- パンチ: 秒速 9 m・有効質量 3 kg と仮定すると約 120 J
- 刃: 革とウレタンを切るのに使うエネルギーは約 20〜60 J。半分以上（約 50〜85 %）が残る見積もり
- 平: 両端で支えた刀の中央に 2.5 kN がかかると、計算上の曲げ応力は約 2,000 MPa。
  刀の軟らかい鋼が耐えられる目安（約 400〜900 MPa）を大きく超えるので、曲がったまま戻らない
- 峰: 同じ力でも約 450 MPa。目安の範囲の下のほうで、ほぼ耐える
- 「約20倍」は、断面を長方形とみなしたときの曲がりにくさの比（身幅 30 mm ÷ 重ね 6.5 mm の 2 乗 ≒ 21）

革の強さ、グローブの硬さ、刀の作り、当たり方で結果は変わります。人に説明する用途で使う場合は、
数値を専門家や文献で確かめてください。

## 演出上の簡略化

- 当たる瞬間は超スローモーション。動きは物理シミュレーションではなく、関数で決めたもの
- 刀の身幅・重ねは、見やすいよう実物より少し大きめ
- 刀は台に固定している。人が手で持つと、峰で受けても腕ごと押し込まれる

## ファイル

| ファイル | 役割 |
|---|---|
| `katana_vs_glove.mp4` | 完成動画 |
| `katana_vs_glove.blend` | 組み立て済みのシーン（テクスチャ埋め込み済み） |
| `make_textures.py` → `textures/` | 床板・刃文・柄巻き・障子などのテクスチャを作る（numpy と Pillow が必要） |
| `build_scene.py` | シーン・動き・カメラ・照明を組み立てる |
| `captions.py` | 字幕・勢いゲージ・まとめのカード（`build_scene.py` から読み込まれる） |
| `render_frames.py` | 3D シーンを連番 PNG に書き出す（途中から再開できる） |
| `make_sfx.py` | 効果音を合成する（numpy が必要） |
| `composite.py` | 連番画像に字幕と効果音を重ねる準備 |
| `physics_estimate.py` | 上の概算 |

## 作り直す手順

GPU のある PC なら `xvfb-run -a` は不要です。

```bash
# 1) テクスチャとシーン
python3 make_textures.py
blender -b -P build_scene.py -- --out katana_vs_glove.blend

# 2) 連番 PNG（公開版はサンプル数 6。CPU 4 コアで 1 時間強）
xvfb-run -a blender -b katana_vs_glove.blend -P render_frames.py -- --samples 6 --out ./frames/

# 3) 効果音
python3 make_sfx.py sfx.wav

# 4) 字幕・ゲージ・カード・効果音を重ねて MP4 に書き出す
blender -b katana_vs_glove.blend -P composite.py -- \
    --frames ./frames/ --sfx sfx.wav --out raw.mp4 --save /tmp/edit_ready.blend
xvfb-run -a blender -b /tmp/edit_ready.blend -S Edit -a

# 5) Web ですぐ再生が始まる形に並べ替える（画質はそのまま）
ffmpeg -i raw.mp4 -c copy -movflags +faststart katana_vs_glove.mp4
```

- 字幕の文言は `captions.py`、カットの長さは `build_scene.py` 冒頭のフレーム番号で変えられます
  （長さを変えたら `make_sfx.py` のフレーム番号も合わせてください）
- 字幕に Noto Sans CJK / Noto Serif CJK を使います（Ubuntu なら `fonts-noto-cjk`）
- 動作確認は Blender 4.0.2（EEVEE）のみです。4.2 以降では見た目が変わる可能性があり、
  5.0 以降では字幕まわりの書き方が合わない可能性があります
