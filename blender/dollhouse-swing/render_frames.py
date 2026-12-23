"""連番 PNG に書き出す（既にあるフレームは飛ばすので再開できる）。
    python render_frames.py 出力先 [--percent 100] [--samples 10] [--frames 1,50,100] [--worker 0/2]"""
import bpy, os, sys, time
a = sys.argv
opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "dollhouse_swing.blend"))
s = bpy.context.scene
s.render.resolution_percentage = opt("--percent", 100); s.cycles.samples = opt("--samples", s.cycles.samples)
fr = [int(x) for x in opt("--frames", "").split(",") if x] or [*range(1, s.frame_end + 1, 2), *range(2, s.frame_end + 1, 2)]
k, n = (int(x) for x in opt("--worker", "0/1").split("/"))     # 並列用: 0/2 と 1/2 で半分ずつ
fr = list(fr)[k::n]
CUT_EDGE = {120, 121, 204, 205, 276, 277}                       # カットの切れ目はブラーを切る（前後のカメラが混ざるため）
for f in fr:
    p = os.path.join(os.path.abspath(a[1]), "%04d.png" % f)
    if os.path.exists(p): continue
    t = time.time(); s.render.use_motion_blur = f not in CUT_EDGE; s.frame_set(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True)
    os.replace(p[:-4] + "_tmp.png", p); print("FRAME", f, "%.1fs" % (time.time() - t), flush=True)
