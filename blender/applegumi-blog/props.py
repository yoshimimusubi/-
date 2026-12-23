"""解説カードに出す 3D の小物を作って、背景なしの PNG に書き出す。
使い方: blender -b -P props.py -- --out props/ [--only donut,mug] [--poses 1] [--size 560] [--samples 32]
--poses 24 にすると、左右にゆっくり首を振るコマ（name_00.png …）を書き出す。
"""
import bpy, math, sys, os
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d): return A[A.index(n) + 1] if n in A else d
OUT = os.path.abspath(arg("--out", "props")); ONLY = [x for x in arg("--only", "").split(",") if x]
POSES = int(arg("--poses", 1)); SIZE = int(arg("--size", 560)); SAMPLES = int(arg("--samples", 32))
FONT = arg("--font", "")

def rgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
_m = {}
def mat(h, rough=.42, metal=0, trans=0, emit=0):
    k = (h, rough, metal, trans, emit)
    if k in _m: return _m[k]
    m = bpy.data.materials.new(h); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(h), 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = .25; b.inputs["Coat Roughness"].default_value = .3
    if trans: b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.15
    if emit: b.inputs["Emission Color"].default_value = (*rgb(h), 1); b.inputs["Emission Strength"].default_value = emit
    _m[k] = m; return m
ROOT = None
def fin(o, m, bevel=0, sub=0, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m if not isinstance(m, str) else mat(m))
    if bevel:
        x = o.modifiers.new("b", "BEVEL"); x.width = bevel; x.segments = 5; x.limit_method = "ANGLE"
    if sub:
        x = o.modifiers.new("s", "SUBSURF"); x.levels = x.render_levels = sub
    if smooth and o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
        o.data.use_auto_smooth = True; o.data.auto_smooth_angle = math.radians(50)
    o.parent = ROOT; return o
def box(s, p, m, r=.08, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=rot); o = bpy.context.object; o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return fin(o, m, min(r, min(s) * .48))
def cyl(r, h, p, m, bev=.05, rot=(0, 0, 0), r2=None, v=64):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=h, location=p, rotation=rot, vertices=v)
    return fin(bpy.context.object, m, bev)
def sph(r, p, m, s=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=48, ring_count=24, rotation=rot); o = bpy.context.object; o.scale = s; return fin(o, m)
def tor(R, r, p, m, rot=(0, 0, 0), s=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=p, rotation=rot, major_segments=72, minor_segments=24)
    o = bpy.context.object; o.scale = s; return fin(o, m)
def tube(pts, r, m, cyclic=False, smooth=True):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True
    s = c.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        s.bezier_points.add(len(pts) - 1)
        for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        s.points.add(len(pts) - 1)
        for b, p in zip(s.points, pts): b.co = (*p, 1)
    s.use_cyclic_u = cyclic; o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o)
    c.materials.append(mat(m) if isinstance(m, str) else m); o.parent = ROOT
    if not cyclic:
        for p in (pts[0], pts[-1]): sph(r, p, m)
    return o
def flat(pts, depth, m, p=(0, 0, 0), bev=.05, rot=(math.pi / 2, 0, 0), smooth=False):
    """2D の形（x, z）を厚みのある板にする"""
    c = bpy.data.curves.new("f", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = depth / 2; c.bevel_depth = bev; c.bevel_resolution = 5
    s = c.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        s.bezier_points.add(len(pts) - 1)
        for b, q in zip(s.bezier_points, pts): b.co = (*q, 0); b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        s.points.add(len(pts) - 1)
        for b, q in zip(s.points, pts): b.co = (*q, 0, 1)
    s.use_cyclic_u = True; o = bpy.data.objects.new("f", c); bpy.context.collection.objects.link(o)
    o.location = p; o.rotation_euler = rot; c.materials.append(mat(m) if isinstance(m, str) else m); o.parent = ROOT; return o
def heart_pts(s=1, n=60):
    r = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r.append((s * 16 * math.sin(t) ** 3 / 17, s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17 + .1 * s))
    return r
def puff(s, depth, m, p=(0, 0, 0)):
    """ぷっくりしたハート（輪郭を縮めながら前後にふくらませる）"""
    H = heart_pts(s, 72); V, F, K, n = [], [], 14, 72; cz = .06 * s
    for side in (-1, 1):
        for k in range(K + 1):
            a = k / K * math.pi / 2; r = math.cos(a)
            for x, z in H: V.append((x * r, side * depth * math.sin(a), cz + (z - cz) * r))
    for sd in range(2):
        b = sd * (K + 1) * n
        for k in range(K):
            for i in range(n):
                q = [b + k * n + i, b + k * n + (i + 1) % n, b + (k + 1) * n + (i + 1) % n, b + (k + 1) * n + i]; F.append(q if sd == 0 else q[::-1])
    me = bpy.data.meshes.new("h"); me.from_pydata(V, [], F); o = bpy.data.objects.new("h", me); bpy.context.collection.objects.link(o)
    me.materials.append(mat(m) if isinstance(m, str) else m); me.validate(); w = o.modifiers.new("w", "WELD"); w.merge_threshold = .001
    for f in me.polygons: f.use_smooth = True
    o.location = p; o.parent = ROOT; return o
def text(t, size, p, m, depth=.06, bev=.02):
    c = bpy.data.curves.new("x", "FONT"); c.body = t; c.size = size; c.extrude = depth; c.bevel_depth = bev; c.align_x = c.align_y = "CENTER"
    if FONT: c.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new("x", c); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (math.pi / 2, 0, 0)
    c.materials.append(mat(m)); o.parent = ROOT; return o

W, CREAM, INK, RED, PINK, ORG, YEL, GRN, BLU, SKY, PUR, WOOD, BRN = "#FFFFFF", "#FFF3DC", "#4A4458", "#F0565F", "#FF9DB0", "#FF9F45", "#FFD25A", "#7CC36A", "#4C8FE0", "#8FD0F5", "#A98BE0", "#D9A066", "#8A5A3C"

# ---- 小物（手前が -Y、上が +Z、だいたい ±1 の大きさ） ----
def notebook():
    box((1.5, .16, 1.9), (0, .1, 0), "#F2777A", .1); box((1.36, .14, 1.76), (.04, -.02, 0), W, .06)
    for i in range(6): tor(.1, .028, (-.68, -.02, .72 - i * .29), "#C9CBD6", (math.pi / 2, 0, 0))
    for i, (w, c) in enumerate([(.85, INK), (1., "#C9CBD6"), (.7, "#C9CBD6"), (.9, "#C9CBD6")]): box((w, .03, .07), (-.42 + w / 2, -.1, .5 - i * .3), c, .012)
    pencil((.62, -.32, -.35), .55)
def pencil(p=(0, 0, 0), a=.5, L=1.3):
    d = Vector((math.sin(a), 0, math.cos(a))); p = Vector(p); R = (0, a, 0)
    cyl(.1, L, p, YEL, .01, R, v=6); cyl(.105, .12, p + d * (L / 2 + .05), "#C9CBD6", .01, R); cyl(.1, .16, p + d * (L / 2 + .17), PINK, .04, R)
    cyl(.012, .26, p - d * (L / 2 + .13), CREAM, 0, R, r2=.1); cyl(.005, .09, p - d * (L / 2 + .225), INK, 0, R, r2=.035)
def clipboard(col="#5B7DB8"):
    box((1.5, .12, 1.95), (0, .1, -.05), col, .1); box((1.3, .06, 1.65), (0, 0, -.12), W, .03); box((.62, .16, .2), (0, -.02, .88), "#C9CBD6", .06); sph(.09, (0, -.05, 1.0), "#C9CBD6")
    for i, (h, c) in enumerate([(.35, SKY), (.55, YEL), (.85, RED)]): box((.22, .08, h), (-.36 + i * .34, -.06, -.7 + h / 2), c, .04)
    box((.9, .03, .06), (-.1, -.05, .52), INK, .01); box((.6, .03, .06), (-.25, -.05, .36), "#C9CBD6", .01)
def calendar():
    box((1.7, .2, 1.6), (0, .05, -.08), W, .1); box((1.7, .24, .42), (0, .05, .62), RED, .1)
    for x in (-.45, .45): cyl(.07, .34, (x, -.02, .86), "#C9CBD6", .03)
    for r in range(3):
        for c in range(5):
            k = r * 5 + c; box((.2, .06, .2), (-.6 + c * .3, -.06, .2 - r * .32), "#FFB84D" if k < 7 else "#E4E6EE", .04)
def clock():
    cyl(.95, .3, (0, .05, 0), ORG, .1, (math.pi / 2, 0, 0)); cyl(.78, .1, (0, -.09, 0), W, .03, (math.pi / 2, 0, 0))
    for i in range(12):
        a = i * math.pi / 6; sph(.05 if i % 3 else .075, (.64 * math.sin(a), -.15, .64 * math.cos(a)), INK, (1, .5, 1))
    tube([(0, -.18, 0), (-.24, -.18, .28)], .05, INK, smooth=False); tube([(0, -.18, 0), (.1, -.18, .5)], .035, INK, smooth=False); sph(.08, (0, -.18, 0), RED)
    for x in (-.55, .55): sph(.24, (x, .05, .92), RED, (1, 1, .75), (0, x * .9, 0)); tube([(x * .9, .05, -.8), (x * 1.15, .05, -1.05)], .07, ORG, smooth=False)
def mug():
    cyl(.68, 1.1, (-.12, 0, -.35), "#F7F1E6", .12); cyl(.57, .06, (-.12, 0, .2), "#8A5A3C", .02); tor(.33, .1, (.62, 0, -.32), "#F7F1E6", (math.pi / 2, 0, 0))
    puff(.28, 0.066, PINK, (-.12, -.68, -.36))
    for x in (-.42, -.1, .22): tube([(x, 0, .42), (x + .12, 0, .62), (x - .06, 0, .82), (x + .08, 0, 1.05)], .055, W)
def sneaker():
    S = "#5AB1E8"; flat([(-1.05, -.45), (-1.05, .3), (-.75, .48), (-.45, .3), (-.1, .22), (.35, -.08), (.95, -.18), (1.08, -.45)], .5, S, (0, 0, 0), .16, smooth=False)
    flat([(-1.1, -.72), (-1.12, -.5), (1.15, -.5), (1.12, -.72)], .56, W, (0, 0, 0), .13)
    for i in range(3): tube([(-.3 + i * .26, -.42, .22 - i * .13), (-.12 + i * .26, -.3, .36 - i * .13), (-.12 + i * .26, .3, .36 - i * .13)], .045, W)
    tube([(-.95, -.44, -.2), (-.55, -.46, -.32), (.05, -.44, -.12)], .06, YEL); sph(.3, (-.78, 0, .42), "#3A7FB5", (1, .85, .35))
def moon():
    o = []; n = 26
    for i in range(n + 1): a = math.radians(50 + 260 * i / n); o.append((math.cos(a) * .95, math.sin(a) * .95))
    for i in range(n + 1): a = math.radians(292 - 224 * i / n); o.append((.38 + math.cos(a) * .72, math.sin(a) * .74))
    flat(o, .24, YEL, (0, 0, 0), .1); star((.62, -.05, .42), .3); star((.9, 0, -.2), .18)
def star(p, s, c="#FFE58A"):
    flat([((s if i % 2 == 0 else s * .5) * math.sin(i * math.pi / 5), (s if i % 2 == 0 else s * .5) * math.cos(i * math.pi / 5)) for i in range(10)], .1, c, p, .04)
def sun():
    sph(.62, (0, 0, 0), "#FFC23D", (1, .6, 1))
    for i in range(10): a = i * math.pi / 5; tube([(.82 * math.sin(a), 0, .82 * math.cos(a)), (1.05 * math.sin(a), 0, 1.05 * math.cos(a))], .09, ORG, smooth=False)
    face((0, -.37, 0))
def face(p, s=1, c=INK):
    x, y, z = p
    for d in (-1, 1): sph(.06 * s, (x + d * .2 * s, y, z + .04 * s), c, (1, .5, 1.25)); sph(.075 * s, (x + d * .34 * s, y + .035 * s, z - .1 * s), PINK, (1.2, .3, .8))
    tube([(x - .09 * s, y - .005, z - .08 * s), (x, y - .01, z - .13 * s), (x + .09 * s, y - .005, z - .08 * s)], .022 * s, c)
def cloud():
    for x, z, r in [(-.62, -.15, .42), (-.1, .16, .58), (.5, -.05, .48), (0, -.25, .45)]: sph(r, (x, 0, z), W, (1, .75, 1))
    face((-.05, -.42, .02)); C = "#8CCBEF"
    for z, L in ((-.78, .75), (-1.0, .5)): tube([(-L, -.1, z), (0, -.1, z + .03), (L * .8, -.1, z), (L, -.1, z + .13), (L * .75, -.1, z + .2)], .05, C)
def heart(c=RED): puff(1.05, .42, c)
def heart_calm(): heart("#FF9DB0"); face((0, -.42, .12), 1.25)
def heart_beat():
    heart(RED); tube([(-.95, -.3, .12), (-.42, -.42, .12), (-.24, -.44, .5), (.02, -.45, -.34), (.22, -.44, .3), (.38, -.42, .12), (.95, -.3, .12)], .06, W, smooth=False)
def capsule():
    for (p, a, c1, c2) in [((-.25, 0, .15), .75, RED, W), ((.45, -.3, -.45), -1.0, BLU, W)]:
        d = Vector((math.sin(a), 0, math.cos(a))); p = Vector(p); R = (0, a, 0)
        cyl(.3, .6, p + d * .3, c1, 0, R); sph(.3, p + d * .6, c1); cyl(.285, .6, p - d * .3, c2, 0, R); sph(.285, p - d * .6, c2)
    cyl(.34, .16, (-.6, -.35, -.72), W, .07, (1.2, 0, .3)); box((.5, .02, .03), (-.6, -.44, -.7), "#C9CBD6", .008)
def pillbottle():
    cyl(.62, 1.25, (0, 0, -.25), ORG, .1); cyl(.66, .38, (0, 0, .58), W, .08); cyl(.632, .72, (0, 0, -.25), W, .01)
    box((.18, .06, .5), (0, -.63, -.25), RED, .03); box((.5, .06, .18), (0, -.63, -.25), RED, .03); cyl(.17, .1, (.85, -.3, -.82), W, .04, (.2, .2, 0)); cyl(.17, .1, (-.82, -.35, -.82), SKY, .04, (-.1, .3, 0))
def donut():
    R = (math.radians(62), 0, 0); tor(.62, .36, (0, 0, 0), "#E3A65C", R); tor(.62, .335, (0, -.06, .035), "#FF8FAB", R, (1, 1, 1.05))
    import random; random.seed(4)
    for i in range(34):
        a = random.uniform(0, 6.28); b = random.uniform(.25, 2.3); r = .62 - .35 * math.cos(b); z = .35 * math.sin(b)
        v = Vector((r * math.cos(a), r * math.sin(a), z)); v.rotate(bpy.context.object.rotation_euler.__class__(R)); v += Vector((0, -.07, .035))
        o = cyl(.028, .13, v, random.choice([YEL, SKY, W, GRN, PUR]), .012, (random.uniform(0, 3), random.uniform(0, 3), 0), v=16)
def cake():
    flat([(-.85, -.5), (.85, -.5), (.85, .3), (-.85, .3)], .9, "#FFE3A8", (0, 0, 0), .05); flat([(-.87, -.18), (.87, -.18), (.87, -.02), (-.87, -.02)], .92, "#FF9DB0", (0, 0, 0), .05)
    flat([(-.88, .28), (.88, .28), (.88, .45), (-.88, .45)], .94, W, (0, 0, 0), .07); sph(.3, (0, -.05, .78), RED, (1, 1, 1.15)); cyl(.02, .2, (0, -.05, 1.15), GRN, .0, r2=.16)
    for x in (-.6, .6): sph(.17, (x, -.2, .58), W)
    cyl(1.15, .08, (0, 0, -.62), "#DDE6F5", .03)
def juice():
    cyl(.46, 1.45, (0, 0, -.25), mat("#FFB43D", .15), .06, r2=.62); cyl(.62, .06, (0, 0, .5), W, .02); cyl(.07, 1.1, (.2, 0, .75), RED, .02, (0, .22, 0))
    cyl(.4, .1, (-.5, -.1, .55), ORG, .03, (math.pi / 2, .2, 0)); cyl(.32, .12, (-.5, -.1, .55), "#FFD98A", .02, (math.pi / 2, .2, 0)); cyl(.535, .42, (0, 0, -.28), W, .01, r2=.58); sph(.13, (0, -.55, -.28), ORG, (1, .35, 1))
def ramen():
    cyl(.55, .7, (0, 0, -.45), RED, .06, r2=1.0); cyl(.93, .04, (0, 0, -.1), "#E9A24B", .01); tor(.98, .05, (0, 0, -.1), W)
    for i in range(5): tube([(-.6 + i * .2, -.55 + .05 * i, -.05), (-.45 + i * .2, -.1, .04), (-.6 + i * .22, .4, -.03)], .045, "#FFE9A8")
    sph(.24, (.45, -.3, -.02), W, (1, 1, .55)); sph(.13, (.45, -.34, .06), "#FFB43D", (1, 1, .6)); cyl(.2, .05, (-.35, .15, .08), PINK, .02, (.3, .1, 0))
    for x in (-.05, .1): tube([(x + .35, -.5, .25), (x - .55, .3, .95)], .035, BRN, smooth=False)
    moon_s((.78, .2, .78))
def moon_s(p):
    n = 20; o = [(.34 * math.cos(math.radians(50 + 260 * i / n)), .34 * math.sin(math.radians(50 + 260 * i / n))) for i in range(n + 1)] + [(.13 + .26 * math.cos(math.radians(292 - 224 * i / n)), .265 * math.sin(math.radians(292 - 224 * i / n))) for i in range(n + 1)]
    flat(o, .1, YEL, p, .04)
def beer():
    cyl(.6, 1.35, (-.1, 0, -.25), mat("#FFC02E", .15), .08); tor(.38, .1, (.62, 0, -.25), "#F3F6FB", (math.pi / 2, 0, 0)); cyl(.64, .1, (-.1, 0, -.92), "#F3F6FB", .04)
    for x, y, r in [(-.45, -.15, .28), (-.1, -.25, .33), (.25, -.12, .28), (-.1, .2, .33), (-.35, .15, .28), (.2, .18, .26)]: sph(r, (x, y, .52), W, (1, 1, .75))
    for x in (-.4, -.1, .2): box((.1, .04, .8), (x, -.585 + abs(x + .1) * .27, -.28), "#FFDF8A", .02)
def battery(low=True):
    box((1.15, .7, 1.7), (0, 0, -.12), "#EEF1F7", .18); box((.5, .4, .22), (0, 0, .82), "#C9CBD6", .07); box((.9, .1, 1.4), (0, -.33, -.12), "#4A4458", .06)
    if low: box((.76, .1, .26), (0, -.38, -.63), RED, .05)
    else:
        for i in range(4): box((.76, .1, .26), (0, -.38, -.63 + i * .34), GRN, .05)
def battery_low(): battery(True)
def battery_full(): battery(False)
def house():
    box((1.4, 1., 1.05), (0, 0, -.42), CREAM, .06); flat([(-1.02, 0), (0, .85), (1.02, 0)], 1.1, "#F08A5D", (0, 0, .1), .08); box((.36, .08, .62), (.28, -.5, -.64), BRN, .04); sph(.035, (.4, -.56, -.62), YEL)
    box((.42, .08, .42), (-.34, -.5, -.35), SKY, .03); box((.44, .1, .04), (-.34, -.52, -.35), W, .01); box((.04, .1, .44), (-.34, -.52, -.35), W, .01); puff(.17, 0.066, RED, (0, -.6, .42)); cyl(1.15, .1, (0, 0, -1.0), "#A8D88C", .04)
def center():
    box((1.75, .9, 1.35), (0, 0, -.3), "#FFF6E6", .06); box((1.9, 1.0, .16), (0, 0, .42), GRN, .06); box((1.15, .12, .42), (0, -.42, .78), GRN, .06); puff(.17, 0.066, W, (0, -.52, .78))
    for x in (-.58, .58):
        for z in (.08, -.45): box((.36, .08, .32), (x, -.45, z), SKY, .03)
    box((.46, .08, .72), (0, -.45, -.6), "#BFE3F5", .03); box((.03, .1, .7), (0, -.47, -.6), W, .01); box((.75, .3, .08), (0, -.55, -.17), "#F08A5D", .03); cyl(1.2, .1, (0, 0, -1.0), "#A8D88C", .04)
    for x in (-.95, .95): sph(.24, (x, -.45, -.78), GRN)
def hospital():
    box((1.6, .9, 1.5), (0, 0, -.22), W, .06); box((1.7, 1., .14), (0, 0, .56), "#9CC9F0", .05); box((.62, .2, .62), (0, -.38, .82), W, .08); box((.14, .1, .44), (0, -.5, .82), RED, .03); box((.44, .1, .14), (0, -.5, .82), RED, .03)
    for x in (-.52, .52):
        for z in (.2, -.3): box((.34, .08, .3), (x, -.45, z), SKY, .03)
    box((.44, .08, .62), (0, -.45, -.65), "#BFE3F5", .03); box((.03, .1, .6), (0, -.47, -.65), W, .01); cyl(1.15, .1, (0, 0, -1.0), "#A8D88C", .04)
def speech():
    flat([(math.cos(a) * 1.0 + (0 if True else 0), math.sin(a) * .72 + .12) for a in [i * math.pi / 24 for i in range(48)]], .26, W, (0, 0, 0), .1); flat([(-.55, -.35), (-.7, -.98), (-.05, -.5)], .22, W, (0, 0, 0), .08)
    for i, c in enumerate([SKY, YEL, PINK]): sph(.14, (-.42 + i * .42, -.26, .12), c, (1, .6, 1))
def question():
    c = "#FF7D6B"; tube([(-.45, 0, .45), (-.28, 0, .85), (.15, 0, .95), (.48, 0, .62), (.3, 0, .22), (0, 0, -.02), (0, 0, -.32)], .19, c); sph(.23, (0, 0, -.8), c)
def bed():
    box((1.95, 1.05, .26), (0, 0, -.5), WOOD, .08); box((1.85, .98, .26), (0, 0, -.28), W, .1); box((1.25, 1.06, .3), (.32, -.01, -.22), "#8FB8F0", .12); box((.16, 1.1, 1.1), (-.95, 0, -.25), WOOD, .07); box((.42, .72, .22), (-.62, 0, -.05), W, .1); box((.2, 1.08, .32), (-.25, -.01, -.2), W, .08)
    for i, s in enumerate((.2, .27, .36)): text("z", s * 1.7, (.0 + i * .36, -.1, .3 + i * .27), PUR)
    for x in (-.85, .85): cyl(.07, .25, (x, -.4, -.72), WOOD, .02)
def chair():
    box((1.05, .9, .22), (-.15, 0, -.35), ORG, .1); box((1.05, .2, 1.05), (-.15, .42, .2), ORG, .1)
    for x in (-.58, .28):
        for y in (-.33, .36): cyl(.06, .6, (x, y, -.72), WOOD, .02)
    sph(.27, (.78, 0, .78), "#FFC23D", (1, .7, 1))
    for i in range(8): a = i * math.pi / 4; tube([(.78 + .37 * math.sin(a), 0, .78 + .37 * math.cos(a)), (.78 + .47 * math.sin(a), 0, .78 + .47 * math.cos(a))], .04, ORG, smooth=False)
def cane():
    tube([(.35, 0, -.95), (.12, 0, .35), (.02, 0, .8), (-.22, 0, .98), (-.45, 0, .8), (-.45, 0, .62)], .085, WOOD); cyl(.13, .16, (.36, 0, -.95), INK, .04, (0, -.17, 0))
    for a, p in ((.5, (.75, 0, .4)), (.9, (.85, 0, .05)), (.1, (.55, 0, .68))): tube([(p[0], 0, p[2]), (p[0] + .22 * math.sin(a + .5), 0, p[2] + .22 * math.cos(a + .5))], .045, RED, smooth=False)
def dumbbell():
    R = (0, math.pi / 2, 0); cyl(.1, 1.5, (0, 0, 0), "#C9CBD6", .02, R)
    for d in (-1, 1): cyl(.55, .24, (d * .55, 0, 0), INK, .08, R); cyl(.4, .2, (d * .8, 0, 0), RED, .07, R)
def plate():
    cyl(.5, .14, (0, 0, -.38), "#E9EEF7", .05, r2=1.); cyl(.62, .03, (0, 0, -.3), W, .01); tor(1.0, .05, (0, 0, -.31), "#9CC9F0"); sph(.13, (0, -.1, -.2), GRN, (1, 1, .8)); flat([(0, 0), (.2, .16), (.34, .02), (.16, -.06)], .03, GRN, (.05, -.1, -.12), .015)
    tube([(-1.02, -.75, -.25), (-.9, -.2, .55)], .045, "#C9CBD6"); tube([(1.02, -.75, -.25), (.9, -.2, .55)], .045, "#C9CBD6")
def sprout():
    cyl(.42, .75, (0, 0, -.6), "#F2A07B", .06, r2=.6); cyl(.65, .16, (0, 0, -.22), "#F2A07B", .05); cyl(.55, .05, (0, 0, -.13), BRN, .01); tube([(0, 0, -.15), (.03, 0, .2), (0, 0, .45)], .06, GRN)
    for d in (-1, 1): sph(.36, (d * .36, 0, .62), GRN if d < 0 else "#97D67F", (1.1, .35, .55), (0, d * -.5, 0))
    face((0, -.5, -.55), .9)
def brain():
    P = "#FF9DB0"; sph(.78, (-.02, 0, .05), P, (1.12, .8, .88)); sph(.36, (.52, .05, -.5), "#F587A0", (1.1, .9, .7)); cyl(.14, .5, (.2, .05, -.75), "#F587A0", .05, (0, -.2, 0))
    D = "#EE7F9A"
    for pts in ([(-.7, .0), (-.45, .3), (-.2, .1), (0, .4), (.2, .2)], [(-.6, -.3), (-.3, -.1), (-.05, -.3), (.2, -.05), (.5, -.2)], [(-.35, .58), (-.1, .72), (.2, .55), (.45, .62)], [(.3, .4), (.55, .15), (.75, .25)]):
        q = []
        for x, z in pts:
            u = 1 - ((x + .02) / (.78 * 1.12)) ** 2 - ((z - .05) / (.78 * .88)) ** 2; q.append((x, -.78 * .8 * math.sqrt(max(u, .02)) - .005, z))
        tube(q, .055, D)
    sph(.13, (.92, -.1, .75), SKY, (.8, .8, 1.25)); sph(.09, (1.05, -.1, .4), SKY, (.8, .8, 1.25))
def phone():
    box((.95, .14, 1.8), (0, 0, 0), INK, .13); box((.82, .06, 1.55), (0, -.07, .0), "#DDF1FC", .05)
    tube([(-.2, -.14, .22), (-.24, -.14, -.02), (-.02, -.14, -.28), (.22, -.14, -.26)], .08, GRN); sph(.11, (-.18, -.14, .24), GRN); sph(.11, (.24, -.14, -.24), GRN)
    for r in (.42, .6): tube([(.0 + r * math.cos(a), -.1, .15 + r * math.sin(a)) for a in (.35, .8, 1.25)], .045, ORG)
def document():
    box((1.35, .1, 1.8), (0, 0, 0), W, .05); box((1.35, .12, .36), (0, 0, .72), GRN, .05)
    for i, w in enumerate((.95, .8, .95, .6)): box((w, .04, .08), (-.48 + w / 2, -.06, .3 - i * .25), "#C9CBD6", .02)
    flat([(.32 * math.cos(i * math.pi / 14), .32 * math.sin(i * math.pi / 14)) for i in range(28)], .08, YEL, (.62, -.16, -.62), .04); text("?", .5, (.62, -.27, -.62), INK, .02, .015)
def magnifier():
    tor(.58, .11, (-.2, 0, .25), BLU, (math.pi / 2, 0, 0)); cyl(.55, .05, (-.2, .02, .25), mat("#DDF3FF", .1), .01, (math.pi / 2, 0, 0)); tube([(.25, 0, -.22), (.8, 0, -.8)], .13, ORG, smooth=False); puff(.3, 0.088, RED, (-.2, -.08, .22))
def stetho():
    tube([(-.5, 0, .95), (-.55, 0, .35), (-.2, 0, -.05), (.0, 0, -.1), (.2, 0, -.05), (.55, 0, .35), (.5, 0, .95)], .06, "#4C5A78"); tube([(0, 0, -.1), (0, 0, -.5), (.25, 0, -.85), (.6, 0, -.7), (.68, 0, -.35)], .06, "#4C5A78")
    for x in (-.5, .5): sph(.1, (x, 0, 1.0), W)
    cyl(.27, .16, (.68, -.03, -.2), "#C9CBD6", .05, (math.pi / 2, 0, 0)); cyl(.2, .06, (.68, -.13, -.2), W, .02, (math.pi / 2, 0, 0)); puff(.26, 0.088, RED, (0, -.05, .52))
ALL = "notebook clipboard calendar clock mug sneaker moon sun cloud heart_calm heart_beat capsule pillbottle donut cake juice ramen beer battery_low battery_full house center hospital speech question bed chair cane dumbbell plate sprout brain phone document magnifier stetho".split()

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.cycles.max_bounces = 4
    try: s.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: s.cycles.use_denoising = False
    s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = SIZE; s.render.image_settings.color_mode = "RGBA"; s.render.use_persistent_data = True
    s.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .97, .94, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
    for p, e, z, c in [((-3, -4, 4.5), 260, 3, (1, .96, .9)), ((4, -3, 1.5), 70, 3, (.9, .95, 1)), ((1.5, 4, 3.5), 160, 2, (1, 1, 1))]:
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = z; l.color = c; o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
    c = bpy.data.cameras.new("c"); c.lens = 85; o = bpy.data.objects.new("c", c); o.location = (0, -7.4, 1.75); o.rotation_euler = (Vector((0, 0, .02)) - o.location).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o); s.camera = o; return s
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in (ONLY or ALL):
        todo = [i for i in range(POSES) if not os.path.exists(os.path.join(OUT, n + (f"_{i:02d}" if POSES > 1 else "") + ".png"))]
        if not todo: continue
        _m.clear(); s = setup(); ROOT = bpy.data.objects.new("root", None); s.collection.objects.link(ROOT); globals()[n]()
        for i in todo:
            ROOT.rotation_euler = (0, 0, math.radians(-14 + (math.radians(0) if POSES == 1 else 15 * math.cos(math.pi * i / (POSES - 1)))))
            s.render.filepath = os.path.join(OUT, n + (f"_{i:02d}" if POSES > 1 else "") + ".png"); bpy.ops.render.render(write_still=True)
        print("PROP", n, flush=True)
