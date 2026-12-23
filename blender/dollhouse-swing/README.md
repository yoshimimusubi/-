# ドールハウスでブランコ（17 秒アニメーション）

ブロックを 1 個ずつ積んだドールハウスの庭で、女の子の人形がブランコをこぐ短編。
Blender（Cycles）と Python だけで制作。3D モデル・顔のプリント・曲・効果音はすべてオリジナルで、外部素材は不使用。

- 完成動画: `dollhouse_swing.mp4`（1920×1080 / 24fps / 音楽・効果音付き / 文字なし）

| 秒 | 内容 |
|---|---|
| 0〜5 | ドールハウス全景。男の子が背中を押す |
| 5〜8.5 | 正面から。だんだん高くなる |
| 8.5〜11.5 | ブランコと一緒に動くカメラで表情のアップ |
| 11.5〜17 | カメラが引いて夕方に。家の明かりがともる |

商品ロゴは入れていません。「レゴ / LEGO」は他社の登録商標なので、広告や商品紹介に使うときは表記に注意してください。

## 作り直す手順

Python 3.13 で `pip install bpy==5.3.1 numpy pillow`、ほかに ffmpeg が必要。

```bash
python make_textures.py
python build_scene.py                      # → dollhouse_swing.blend
python render_frames.py frames             # 途中で止めても続きから再開できる
python make_sound.py sound.wav
ffmpeg -framerate 24 -i frames/%04d.png -i sound.wav -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p \
       -c:a aac -b:a 192k -shortest -movflags +faststart dollhouse_swing.mp4
```

色・家具・カメラ・表情のタイミングは `build_scene.py`、ブランコの速さは同ファイルの `T`（`make_sound.py` にも同じ値がある）で変更できる。
