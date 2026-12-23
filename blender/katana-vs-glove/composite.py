"""
連番画像に字幕・勢いゲージ・効果音を重ねる「Edit」シーンの準備スクリプト。
（背景モードで VSE のアニメーションを確実に効かせるため、準備したファイルを保存して
  コマンドラインの -S Edit -a でレンダリングする 2 段階方式にしている）

    blender -b katana_vs_glove.blend -P composite.py -- \
        --frames /path/to/frames/ --sfx sfx.wav --out /path/to/katana_vs_glove.mp4 \
        --save /tmp/edit_ready.blend
    blender -b /tmp/edit_ready.blend -S Edit -a

確認用の静止画:  --still-out /path/to/edit_####  を付けて保存し、 -S Edit -f 60,200,400
"""
import bpy
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


edit = bpy.data.scenes["Edit"]
se = edit.sequence_editor
frames = arg("--frames")
if frames:
    # 本編とまとめのカード（結果の静止画）の両方を、指定したフォルダの連番に差し替える
    for st in se.sequences_all:
        if st.type == "IMAGE":
            st.directory = os.path.join(os.path.abspath(frames), "")

sfx = arg("--sfx")
if sfx and os.path.exists(sfx):
    snd = se.sequences.new_sound("SFX", os.path.abspath(sfx), channel=20, frame_start=1)
    snd.volume = 1.0

still = arg("--still-out")
if still:
    edit.render.image_settings.file_format = "PNG"
    edit.render.filepath = os.path.abspath(still)
else:
    edit.render.filepath = os.path.abspath(arg("--out", "katana_vs_glove.mp4"))

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("--save", "/tmp/edit_ready.blend")))
