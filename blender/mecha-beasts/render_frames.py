"""python render_frames.py shark_a 出力先 [--percent 100] [--samples 12] [--frames 1,40]  ：途中で止めても続きから再開できる"""
import bpy, os, sys, time
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes", a[1] + ".blend"))
s = bpy.context.scene; s.render.resolution_percentage = int(opt("--percent", 100.0)); s.cycles.samples = opt("--samples", 12); s.render.threads_mode = "FIXED"; s.render.threads = opt("--threads", 4)
out = os.path.join(os.path.abspath(a[2]), a[1]); os.makedirs(out, exist_ok=True)
for f in [int(x) for x in opt("--frames", "").split(",") if x] or range(1, s.frame_end + 1):
    p = "%s/%04d.png" % (out, f)
    if os.path.exists(p): continue
    t = time.time(); s.frame_set(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + "_tmp.png", p); print("FRAME", a[1], f, "%.1fs" % (time.time() - t), flush=True)
