"""python film.py 完成.blend 出力フォルダ i/n [サンプル] [引き] : 一周動画のコマを描く（描いたコマは飛ばす）"""
import bpy, sys, os, time
src, out, part = sys.argv[1:4]; i, n = map(int, part.split("/")); bpy.ops.wm.open_mainfile(filepath=src); s = bpy.context.scene; os.makedirs(out, exist_ok=True)
s.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 24; s.render.resolution_x, s.render.resolution_y = 1280, 720; s.camera.data.lens *= float(sys.argv[5]) if len(sys.argv) > 5 else .76; s.render.threads_mode = "FIXED"; s.render.threads = max(1, 4 // n)
for f in range(1 + i, s.frame_end + 1, n):
    p = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(p): continue
    t = time.time(); s.frame_set(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.rename(p[:-4] + "_tmp.png", p); print("FRAME", f, round(time.time() - t, 1), flush=True)
