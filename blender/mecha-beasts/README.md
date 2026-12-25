# 動物型メカ 4 体（26 秒アニメーション）

参考写真 4 枚をもとに、動物型メカの模型を Blender で立体化し、動かした動画です。

- 完成動画（ミリタリー版）: `mecha_beasts_military.mp4`（1920×1080 / 24fps / 26 秒 / 効果音・BGM 付き）
- 最初の版（無地スタジオ＋シンプルな背景）: `mecha_beasts.mp4`
- 参考写真は形と配色を見るためだけに使い、画像としては取り込んでいません。モデル・質感・音はすべてスクリプトで作っています

| 秒 | メカ | 前半（基地） | 後半（戦場・海中） |
|---|---|---|---|
| 0〜6.5 | ホオジロザメ型 | 昼の格納庫。整備台の上で目を覚まし、かみつく | 沈んだ軍艦と機雷のあいだを泳いで迫る |
| 6.5〜13 | ワニ型 | 装甲車・見張り塔・ヘリのいる前線基地を歩く | 煙と残骸の残る砂漠の戦場を歩き、ほえる |
| 13〜19.5 | コブラ型 | 非常灯の回る地下格納庫でフードを広げ、飛びかかる | 炎の上がる夜の市街を蛇行して近づく |
| 19.5〜26 | シュモクザメ型 | 夕暮れの軍港のドックで体をくねらせる | 潜水艦と並んで泳ぎ、腹側を見せて通りすぎる |

機体は迷彩・汚れ・部隊番号入りの塗装です。番号や施設名はすべて架空で、実在の国や部隊の標章は使っていません。

## Blender で開く

`scenes/` に 1 カット 1 ファイルで入っています（例: `shark_a.blend` = サメの格納庫、`shark_b.blend` = 海中）。
Blender 5.x で開いて再生すると動きを確認できます。装甲・あご・ヒレ・脚などは別オブジェクトで、それぞれにキーフレームが入っています
（ボーンではないので、ポーズを変えるときは下のスクリプト側を直すほうが簡単です）。

## 作り直す手順

Python 3.13 で `pip install bpy==5.3.1 numpy scipy pillow`、ほかに ffmpeg が必要です。

```bash
python make_textures.py
for s in {shark,croc,cobra,hammer}_{a,b}; do python scenes.py $s; done
for s in {shark,croc,cobra,hammer}_{a,b}; do python render_frames.py $s frames --percent 83 --samples 7; done   # 途中で止めても再開できる
python make_sound.py sound.wav
bash encode.sh frames sound.wav mecha_beasts_military.mp4
```

| ファイル | 役割 |
|---|---|
| `mechlib.py` | 装甲板・配管・ヒレ・材質（迷彩・土ぼこり・もや）・照明の共通部品 |
| `shark.py` `croc.py` `cobra.py` `hammer.py` | 各メカの形、色、動き方 |
| `military.py` | ミリタリー背景の材質・小物・車両・空・煙・地形 |
| `sets.py` | 格納庫・軍港・海中などの背景セット、艦艇・潜水艦・廃墟 |
| `scenes.py` | カットごとの演技・カメラ・照明 |
| `make_sound.py` / `encode.sh` | 音の合成 / 仕上げと MP4 書き出し |

公開版は 1593×896 で描画し、1920×1080 に拡大しています。`--percent 100 --samples 32` にすると、時間はかかりますが細部がよりくっきりします。
