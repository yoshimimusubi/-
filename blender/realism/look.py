"""python look.py 完成.blend 出力の頭 [サンプル] [幅] : 元と同じ構図の 1 枚と、一周のうち 4 方向"""
import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); s = bpy.context.scene; n = int(sys.argv[3]) if len(sys.argv) > 3 else 8; w = int(sys.argv[4]) if len(sys.argv) > 4 else 576; s.cycles.samples = n; s.render.threads_mode = "FIXED"; s.render.threads = 1; s.render.use_persistent_data = True
s.render.resolution_x, s.render.resolution_y = w, w * 3 // 4; s.render.filepath = sys.argv[2] + "_0.png"; bpy.ops.render.render(write_still=True)
if len(sys.argv) > 5: sys.exit()
s.camera = bpy.data.objects["turncam"]; s.render.resolution_y = w * 9 // 16
for i, fr in enumerate((10, 28, 46, 64)): s.frame_set(fr); s.render.filepath = sys.argv[2] + f"_{i+1}.png"; bpy.ops.render.render(write_still=True)
