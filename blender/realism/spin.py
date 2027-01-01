"""python spin.py 完成.blend 出力フォルダ [コマ数=36] [幅=480] [サンプル=6] : 小さな一周動画用のコマ（途中再開可）"""
import bpy, sys, os
a = sys.argv; n, w, sm = [int(a[i]) if len(a) > i else d for i, d in ((3, 36), (4, 480), (5, 6))]; out = a[2]; os.makedirs(out, exist_ok=True); todo = [i for i in range(n) if not os.path.exists(f"{out}/{i:03d}.jpg")]
if todo:
    bpy.ops.wm.open_mainfile(filepath=a[1]); s = bpy.context.scene; s.camera = bpy.data.objects["turncam"]; s.cycles.samples = sm; s.render.threads_mode = "FIXED"; s.render.threads = 1; s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y = w, w * 9 // 16; f = s.render.image_settings; f.file_format = "JPEG"; f.quality = 93
    for i in todo: t = 1 + i * 72 / n; s.frame_set(int(t), subframe=t % 1); s.render.filepath = f"{out}/_{i:03d}.jpg"; bpy.ops.render.render(write_still=True); os.rename(f"{out}/_{i:03d}.jpg", f"{out}/{i:03d}.jpg")
