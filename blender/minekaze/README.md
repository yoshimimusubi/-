# HY-07 峰風（MINEKAZE）

雪山での救助・測量を想定した、オオヤマネコ型四足メカのオリジナルデザイン。Blender 5.3 で作成。

| ファイル | 内容 |
|---|---|
| `minekaze.blend` | モデル・リグ・アニメーション・スタジオ一式 |
| `minekaze_showcase.mp4` | 10 秒の動作デモ |
| `still_*.png` | 静止画 |
| `build.py` / `stage.py` / `animate.py` | .blend を生成するスクリプト（`python build.py`、要 `pip install bpy`） |
| `check.py` | 足滑り・関節のずれ・床へのめり込みの検査 |
| `render.py` | 連番レンダー |

## 動かし方

1. `minekaze.blend` を開き、`MINEKAZE_rig` を選んで Pose モードにする（Ctrl+Tab）
2. 自由にポーズを付けるときは、Action Editor でアクションの割り当てを外す

| ボーン | 動き |
|---|---|
| `root` | 全体の移動 |
| `body` | 胴体の移動・傾き（足は接地したまま、膝と肘が追従） |
| `foot_FL / FR / HL / HR` | 足先（F=前、H=後、L=左、R=右）。G で移動、R で回転 |
| `heel_*` | かかとの持ち上げ |
| `chest` `pelvis` `waist` `neck` `head` `jaw` `ear_*` `tail1`〜`tail9` | R で回転 |
| `scapula_*` | 肩甲骨の前後 |

油圧シリンダーとホースは脚や首の動きに自動で追従する。

## アクション

- `Walk_Cycle`: その場歩行のループ（フレーム 1〜44。45 は 1 と同じ姿勢）。前進させるときは `root` を 44 フレームで 1.24 m 進める
- `Showcase`: 歩行 → 停止 → 見回し → 屈む → 口を開く（フレーム 1〜240、24 fps）

## 設計の根拠

- 歩容: 同じ側の後ろ脚 → 前脚の順に、位相 25 % ずつずらして着地する大型ネコ科の歩き方。接地率 0.75 は、常に 3 脚以上で支えるための設定値
- 姿勢: ネコ科は体格によらず屈んだ脚の姿勢を保つ（[Cuff ほか 2016](https://discovery-pp.ucl.ac.uk/1482265/1/Cuff%202016%20Scaling%20of%20postcranial%20muscles%20in%20cats%20%28Felidae%29%20II%20-%20hindlimb%20and%20lumbosacral%20muscles.pdf)、[ネコ科 9 種の歩行研究](https://typeset.io/pdf/interspecific-scaling-of-the-morphology-and-posture-of-the-1vzah5q11e.pdf)）
- 駆動: 四足ロボット HyQ の油圧シリンダー駆動の脚（<https://iit-dlslab.github.io/papers/semini11bioinspnantes.pdf>）を参考に、シリンダーを配置

文献は検索結果の要約で確認したもので、論文全文は読んでいない。寸法と関節の角度は論文の数値ではなく、見た目に合わせた設定値。
