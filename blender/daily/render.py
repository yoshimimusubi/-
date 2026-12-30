"""python render.py 機体.blend 出力フォルダ [--frames 1,20] [--percent 75] [--samples 6] [--threads 1] ：途中で止めても続きから描ける"""
import bpy, os, sys, time
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[1])); s = bpy.context.scene; s.render.resolution_percentage = opt("--percent", 100); s.cycles.samples = opt("--samples", 6); s.render.threads_mode = "FIXED"; s.render.threads = opt("--threads", 4)
if any(m.name.startswith("wing") for m in bpy.data.materials): s.cycles.denoising_input_passes = "RGB"  # 薄い羽の点々ノイズを防ぐ
out = os.path.join(os.path.abspath(a[2]), os.path.basename(a[1])[:-6]); os.makedirs(out, exist_ok=True)
for f in [int(x) for x in opt("--frames", "").split(",") if x] or range(1, s.frame_end + 1):
    p = "%s/%04d.png" % (out, f)
    if os.path.exists(p): continue
    t = time.time(); s.frame_set(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + "_tmp.png", p); print("FRAME", a[1], f, "%.1fs" % (time.time() - t), flush=True)
