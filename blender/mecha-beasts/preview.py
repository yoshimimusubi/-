"""python preview.py shark|croc|cobra|hammer 出力.png [方位 仰角 距離 注視z レンズ] ：静止ポーズの確認"""
import sys, importlib
from mechlib import *
import time; t0 = time.time(); reset(); m = importlib.import_module(sys.argv[1]); c = m.build(); m.rest() if hasattr(m, "rest") else pose(1, trans((-5, 0, 3)), m.swim(.2, bite=1))
a = [float(x) for x in sys.argv[3:]] or [-60, 12, 14, 3, 50]; az, el, d, z, lens = a[:5]; cx = a[5] if len(a) > 5 else 0
studio_world((.12, .13, .15)); cyclorama("6a7078"); area("k", (-6, -7, 10), (0, 0, 2), 5, 1500); area("r", (7, 6, 7), (0, 0, 3), 4, 1100, (.8, .9, 1)); area("f", (-2, -12, 2), (0, 0, 2), 6, 350)
cam = camera("c", lens); r = lambda q: math.radians(q); look(cam, 1, (cx + d * math.sin(r(az)) * math.cos(r(el)), -d * math.cos(r(az)) * math.cos(r(el)), z + d * math.sin(r(el))), (cx, 0, z))
s = bpy.context.scene; s.camera = cam; s.render.engine = "CYCLES"; s.cycles.samples = 12; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 1000, 672; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.cycles.transparent_max_bounces = 12
s.frame_set(1); s.render.filepath = os.path.abspath(sys.argv[2]); t1 = time.time(); bpy.ops.render.render(write_still=True); print("build %.0fs render %.0fs" % (t1 - t0, time.time() - t1))
