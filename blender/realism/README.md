# 元の画像そのままに見せる 3D の作り方

1. 下地：`blender/mecha-beasts/` と `blender/daily/` の共通部品で、画像の種類・姿勢・武装に合わせて 1 体組み、`.blend` に保存する。機首は -X、床は z=0、機体は `body` という 1 つのメッシュ。
2. 切り抜き：空のフォルダで `npm i @imgly/background-removal-node`。画像を `segmentForeground(model:"medium")` に渡し、透明度つき PNG を作る。
3. `python fit.py 下地.blend 元画像 切り抜き.png 結果.npz [確認.jpg]`：カメラを探し、輪郭に合わせて形を変形する。向きを間違えたら `AZ=角度`（機首が左なら 270〜360、右なら 180〜270）を付けてやり直す。後ろ足が浮くときは `EL=見下ろす角度`（ふつう 3〜15）を付ける。
4. `python paint.py 下地.blend 元画像 結果.npz 完成.blend`：足を床につけ、足りない部品を補い、画像の溝や段差を実際の凹凸にして、塗装を写す。`--flat` で凹凸なし。
   - あみや格子は棒を 1 本ずつ作ると体に食い込む。1 枚の板にして、切り抜きの穴も埋めてから合わせる（例：`redo_d1230_012.py`）。
5. 確認と動画：`look.py`（正面と 4 方向）→ `spin.py`（一周のコマ）→ `grid.py`（20 体を並べた動画）。

必要なもの：Python 3.13、`bpy==5.3.1 numpy scipy pillow opencv-python-headless`、Node.js、ffmpeg。

画像に写っていない横や裏側は、左右対称の位置から写すか、想像で補っている。手作業で形を測る最も細かい作り方は `angler.py` と `photo.py`。
