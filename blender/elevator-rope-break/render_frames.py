"""
3D シーンを連番 PNG に書き出す（途中で止めても、既にあるフレームは飛ばして再開できる）

    xvfb-run -a blender -b elevator_rope_break.blend -P render_frames.py -- \
        --start 1 --end 720 --out /path/to/frames/ [--samples 8] [--percent 100]

GPU のある PC なら xvfb-run は不要。
"""
import bpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default


s = bpy.data.scenes["Elevator3D"]
s.frame_start = arg("--start", 1)
s.frame_end = arg("--end", 720)
s.eevee.taa_render_samples = arg("--samples", 8)
s.render.resolution_percentage = arg("--percent", 100)
out = arg("--out", "//frames/")
s.render.filepath = out if out.endswith("/") else out + "/"
s.render.use_overwrite = False
s.render.use_placeholder = True
bpy.ops.render.render(animation=True, scene=s.name)
