"""タレントごとの部屋（背景）を描く。1 人につき「ボードなし」「ボードあり」の 2 枚。
使い方: blender -b -P room.py -- --out bg/ [--only yui] [--scale 100] [--samples 48]
ボードの位置（1920x1080 上のピクセル）は bg/board.json に書き出す。
"""
import bpy, math, sys, os, json
sys.argv = sys.argv if "--" in sys.argv else sys.argv + ["--"]
HERE = os.path.dirname(os.path.abspath(__file__)); G = {"__name__": "props"}
exec(open(os.path.join(HERE, "props.py"), encoding="utf-8").read(), G)
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
arg = G["arg"]; OUT = os.path.abspath(arg("--out", "bg")); SC = int(arg("--scale", 100)); SAMP = int(arg("--samples", 48)); only = [x for x in arg("--only", "").split(",") if x]
box, cyl, sph, tor, tube, flat, puff, star, mat = (G[k] for k in "box cyl sph tor tube flat puff star mat".split())
T = {  # 壁, 腰壁, 床, 差し色, 窓の空(上,下), カーテン, 棚の小物
 "yui":    dict(wall="#FFE1E4", dado="#FFF6F1", floor="#EBC49C", ac="#F27A8A", sky="#BFE4FA", cur="#FFFFFF", items=["clock", "sprout"], night=0),
 "ume":    dict(wall="#D5E9FB", dado="#F6FBFF", floor="#E3C6A3", ac="#5AA5E8", sky="#33478F", cur="#FFF7DF", items=["moon", "mug"], night=1),
 "kurono": dict(wall="#E3D8F5", dado="#FAF7FF", floor="#CFAE93", ac="#8E6BCB", sky="#F7B9A5", cur="#FFFFFF", items=["mug", "notebook"], night=0),
 "marino": dict(wall="#FFE5C4", dado="#FFF9EE", floor="#E5B98A", ac="#F07F3C", sky="#BFE8F7", cur="#FFFFFF", items=["donut", "mug"], night=0),
 "chloe":  dict(wall="#DDEFCB", dado="#FBFFF4", floor="#E1BD92", ac="#6FAE45", sky="#C5EBFA", cur="#FFFFFF", items=["house", "sprout"], night=0),
}
def prop(name, loc, s, yaw=-14):
    old = G["ROOT"]; e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); G["ROOT"] = e; G[name](); G["ROOT"] = old
    e.location = loc; e.scale = (s,) * 3; e.rotation_euler = (0, 0, math.radians(yaw)); return e
def build(k, board):
    t = T[k]; G["_m"].clear(); s = G["setup"](); s.render.film_transparent = False; s.cycles.samples = SAMP; s.cycles.max_bounces = 5
    for o in list(s.collection.objects): bpy.data.objects.remove(o)
    r = bpy.data.objects.new("r", None); s.collection.objects.link(r); G["ROOT"] = r
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, SC
    c = bpy.data.cameras.new("c"); c.lens = 38; c.sensor_width = 36; cam = bpy.data.objects.new("c", c); cam.location = (0, -13.4, 3.1); cam.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(cam); s.camera = cam
    box((16, .2, 9), (0, 1.6, 4), t["wall"], .01); box((16, 8, .2), (0, -2, -.1), t["floor"], .01)
    box((16, .16, 1.7), (0, 1.48, .95), t["dado"], .02); box((16, .24, .14), (0, 1.44, 1.84), W if (W := "#FFFFFF") else 0, .04); box((16, .22, .26), (0, 1.44, .13), "#FFFFFF", .04)
    for i in range(-9, 10): box((.03, .02, 1.45), (i * .8, 1.395, .98), "#E9E2E6", .005)
    for i in range(12): box((16, .012, .006), (0, -5.5 + i * .62, .003), "#C79B70", .001)
    # 壁の水玉
    for i in range(-10, 11):
        for j in range(5): sph(.075, (i * .78 + (j % 2) * .39, 1.5, 2.3 + j * .78), "#FFFFFF", (1, .12, 1))
    # 窓（タレントの後ろ）
    wx, wz, ww, wh = 3.15, 3.85, 2.9, 2.75
    sk = mat(t["sky"], .9, emit=.35); box((ww, .06, wh), (wx, 1.48, wz), sk, .01)
    for p, z in (((wx - ww / 2, 1.42, wz), (.17, .22, wh + .17)), ((wx + ww / 2, 1.42, wz), (.17, .22, wh + .17)), ((wx, 1.42, wz + wh / 2), (ww + .17, .22, .17)), ((wx, 1.42, wz - wh / 2), (ww + .5, .4, .17)), ((wx, 1.42, wz), (.09, .14, wh)), ((wx, 1.42, wz + .2), (ww, .14, .09))): box(z, p, "#FFFFFF", .04)
    if t["night"]:
        for x, z, q in ((-1., .85, .12), (-.5, .3, .07), (.35, .95, .08), (1.1, .5, .11), (-1.1, -.5, .08), (.95, -.4, .07)): star((wx + x, 1.42, wz + z), q)
    else:
        for x, z, q in ((-.8, .75, .22), (-.5, .82, .28), (-.2, .74, .2), (.7, .45, .2), (.98, .5, .25), (1.2, .43, .17)): sph(q, (wx + x, 1.46, wz + z), mat("#FFFFFF", .9, emit=.25), (1, .15, .8))
        for ph, h, y, c in ((0, .62, 1.455, "#B9E3A6" if k != "kurono" else "#C9A8DB"), (2.1, .36, 1.445, "#93CC7C" if k != "kurono" else "#A284C8")):
            L = [(-ww / 2, -wh / 2)] + [(-ww / 2 + ww * i / 30, -wh / 2 + h + .2 * math.sin(ph + i / 30 * 6.5)) for i in range(31)] + [(ww / 2, -wh / 2)]; flat(L, .01, mat(c, .9, emit=.15), (wx, y, wz), .001)
    tube([(wx - ww / 2 - .5, 1.2, wz + wh / 2 + .28), (wx + ww / 2 + .5, 1.2, wz + wh / 2 + .28)], .05, t["ac"], smooth=False)
    for d in (-1, 1):
        for i in range(4): cyl(.13, wh + .35, (wx + d * (ww / 2 + .32 - i * .17), 1.2, wz + .06), t["cur"], .02, v=32)
        tor(.36, .05, (wx + d * (ww / 2 + .07), 1.2, wz - .5), t["ac"], s=(1, .6, 1))
    # 右はしの棚
    for z in (2.75, 4.15): box((1.5, .6, .1), (5.85, 1.15, z), "#D9A066", .03)
    prop(t["items"][0], (5.75, 1.05, 4.62), .4); prop(t["items"][1], (5.65, 1.05, 3.2), .4)
    # 上のガーランド
    n = 23; cols = [t["ac"], "#FFD25A", "#FFFFFF", "#8FD0F5", "#FF9DB0"]; P = [(-6.6 + 13.2 * i / (n - 1), 1.0, 6.45 - .28 * abs(math.sin(math.pi * i / (n - 1) * 4))) for i in range(n)]
    tube(P, .018, "#FFFFFF")
    for i, p in enumerate(P[1:-1]): flat([(-.17, 0), (.17, 0), (0, -.34)], .03, cols[i % 5], (p[0], .98, p[2]), .012)
    # 床のラグ
    cyl(1.9, .05, (3.1, -.7, .03), t["ac"], .02); cyl(1.7, .06, (3.1, -.7, .035), "#FFFFFF", .02); cyl(1.55, .07, (3.1, -.7, .04), t["ac"], .02)
    rect = None
    if board:
        # 解説ボード。中身は動画側で重ねる
        x0, x1, z0, z1, y = -5.82, 1.5, 1.14, 5.95, .2; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        box((x1 - x0 + .34, .2, z1 - z0 + .34), (cx, y + .11, cz), "#D9A066", .1); box((x1 - x0, .1, z1 - z0), (cx, y, cz), "#FFFDF8", .05)
        for x in (x0 + .5, x1 - .5): box((.16, .2, 1.3), (x, y + .15, .6), "#C98F55", .04); box((.22, 1.1, .14), (x, y + .1, .08), "#C98F55", .04)
        for x, cc in ((x0 + .02, t["ac"]), (x1 - .02, "#FFD25A")): sph(.13, (x, y - .1, z1 - .02), cc)
        bpy.context.view_layer.update(); a, b = w2c(s, cam, Vector((x0, y - .05, z1))), w2c(s, cam, Vector((x1, y - .05, z0)))
        rect = [round(a.x * 1920), round((1 - a.y) * 1080), round((b.x - a.x) * 1920), round((a.y - b.y) * 1080)]
    def light(p, e, z, col, tgt=(0, 1, 2.5)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = z; l.color = col; o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (Vector(tgt) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
    light((-5, -8, 9), 420, 6, (1, .95, .88)); light((6, -8, 5), 210, 6, (1, .95, .93)); s.world.node_tree.nodes["Background"].inputs[1].default_value = .62
    return s, rect
if True:
    os.makedirs(OUT, exist_ok=True)
    for k in (only or T):
        for b in (0, 1):
            s, rect = build(k, b); s.render.filepath = os.path.join(OUT, f"{k}_{'board' if b else 'room'}.png"); bpy.ops.render.render(write_still=True); print("ROOM", k, b, rect, flush=True)
            if rect: json.dump(rect, open(os.path.join(OUT, "board.json"), "w"))
