"""
ブロックのドールハウスとブランコのシーンを組み立てる。
    python build_scene.py          （bpy の入った Python） → dollhouse_swing.blend
単位は 1 = ポッチ 1 個分（8 mm）。X 右 / Y 奥 / Z 上。動きは時刻 t の関数で決め、毎フレーム焼き込む。
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, DUR = 24, 17.0
F_END = int(FPS * DUR)
CUTS = (0, 5.0, 8.5, 11.5)              # カットの開始時刻
random.seed(4)
R = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ss(a, b, x):
    u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u)
def mix(a, b, u): return a + (b - a) * u


# ---------------------------------------------------------------- 素材
MATS = {}
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def tex(nt, name):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(f"{HERE}/textures/{name}.png", check_existing=True)
    return n


def plastic(name, hexc=None, image=None, rough=.20, trans=0., emit=0.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if image:
        nt.links.new(tex(nt, image).outputs[0], b.inputs["Base Color"])
    else:
        c = lin(hexc)
        # ブロックごとにごくわずかな色むら
        oi = nt.nodes.new("ShaderNodeObjectInfo"); hs = nt.nodes.new("ShaderNodeHueSaturation")
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .93; mr.inputs["To Max"].default_value = 1.04
        nt.links.new(oi.outputs["Random"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], hs.inputs["Value"])
        hs.inputs["Color"].default_value = (*c, 1); nt.links.new(hs.outputs[0], b.inputs["Base Color"])
        if emit:
            b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = 1.53
    b.inputs["Transmission Weight"].default_value = trans
    MATS[name] = m
    return m


C = dict(green="4FA345", dgreen="2C7A3C", lime="9CCB3C", white="F2F1EA", pink="F2A3C0", cream="F7E3A1", teal="1F9AA6",
         red="CC2229", yellow="F6C828", tan="DDC48E", brown="6B3A1F", dbrown="3E2213", grey="A3A8AC", dgrey="5F666B",
         blue="1F6FBE", azure="5CB8E4", orange="F0822A", magenta="E24682", lav="B79BD9", black="1C1C1E", hair="7A3B17")
def mat(n): return plastic(n, C[n])
glass = plastic("glass", "D8F0F8", rough=.05, trans=.95)


# ---------------------------------------------------------------- 形
def finish(bm, name, m, bevel=.035, angle=35, seg=2):
    if bevel:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > R(angle)]
        bmesh.ops.bevel(bm, geom=ed, offset=bevel, segments=seg, affect="EDGES", profile=.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=R(40))
    if m: me.materials.append(m)
    return me


def obj(me, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, name=None):
    o = bpy.data.objects.new(name or me.name, me); col.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); col.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    return o


def bm_box(bm, x0, x1, y0, y1, z0, z1):
    r = bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, verts=r["verts"], matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
                        @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))


def lathe(bm, prof, n=32, at=(0, 0, 0), uv=None):
    """(半径, 高さ) の輪郭を Z 軸まわりに回す"""
    lay = bm.loops.layers.uv.verify() if uv else None
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((at[0] + r * math.cos(2 * math.pi * k / n), at[1] + r * math.sin(2 * math.pi * k / n), at[2] + z))
                      for k in range(n)])
    for i in range(len(rings) - 1):
        for k in range(n):
            q = (k + 1) % n
            f = bm.faces.new((rings[i][k], rings[i][q], rings[i + 1][q], rings[i + 1][k]))
            if uv:
                for l, (a, z) in zip(f.loops, ((k, prof[i][1]), (k + 1, prof[i][1]), (k + 1, prof[i + 1][1]), (k, prof[i + 1][1]))):
                    l[lay].uv = ((a / n + .5) % 1.0 if a < n / 2 or a > n / 2 else (0 if k >= n / 2 else 1), (z - uv[0]) / (uv[1] - uv[0]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


STUD = ((.3, -.02), (.3, .17), (.29, .19), (.27, .2))
CACHE = {}
def brick_me(w, d, h, color, studs=True):
    """w×d ポッチ・高さ h（プレート単位: ブロック 3 / プレート 1）。原点は左手前の下の角"""
    key = (w, d, h, color, studs)
    if key not in CACHE:
        bm = bmesh.new(); g = .012; z = h * .4
        bm_box(bm, g, w - g, g, d - g, 0.004, z)
        ed = list(bm.edges); bmesh.ops.bevel(bm, geom=ed, offset=.035, segments=2, affect="EDGES", profile=.5)
        if studs:
            for i in range(int(w)):
                for j in range(int(d)): lathe(bm, STUD, 20, (i + .5, j + .5, z))
        CACHE[key] = finish(bm, "b%sx%sx%s_%s" % (w, d, h, color), mat(color), 0)
    return CACHE[key]


def brick(x, y, z, w, d, h, color, studs=True, parent=None, jit=True):
    j = .004 if jit else 0
    o = obj(brick_me(w, d, h, color, studs), (x + random.uniform(-j, j), y + random.uniform(-j, j), z), parent=parent)
    if jit: o.rotation_euler.z = random.uniform(-.0022, .0022) / max(1, max(w, d) / 4)
    return o


def rnd(x, y, z, r, h, color, stud=True, parent=None, r2=None):
    key = ("r", r, h, color, stud, r2)
    if key not in CACHE:
        bm = bmesh.new(); r2 = r2 or r
        lathe(bm, ((r - .04, 0), (r, .04), (r2, h - .04), (r2 - .04, h)), 28)
        if stud: lathe(bm, STUD, 20, (0, 0, h))
        CACHE[key] = finish(bm, "round", mat(color), 0)
    return obj(CACHE[key], (x, y, z), parent=parent)


def tube(pts, r, color, parent=None, n=12, name="tube"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if len(pts) > 2 else "POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    if len(pts) > 2: sp.use_endpoint_u = True; sp.order_u = 3
    cu.materials.append(mat(color))
    return obj(cu, parent=parent)


def wall(axis, fixed, start, length, z0, rows, color, holes=(), trim=None):
    """長手積みの壁。holes = (開始, 長さ, 下の段, 段数)"""
    for r in range(rows):
        spans = [(start, start + length)]
        for hs, hl, hr, hn in holes:
            if hr <= r < hr + hn:
                spans = [s for a, b in spans for s in ((a, min(b, hs)), (max(a, hs + hl), b)) if s[1] > s[0]]
        for a, b in spans:
            x = a; first = True
            while x < b:
                L = 2 if (first and r % 2) else 4
                L = min(L, b - x); first = False
                c = trim if trim and r in (0, rows - 1) else color
                if axis == "x": brick(x, fixed, z0 + r * 1.2, L, 1, 3, c)
                else: brick(fixed, x, z0 + r * 1.2, 1, L, 3, c)
                x += L


def window(axis, fixed, start, w, z0, hrows, color="white"):
    root = empty("win", (start, fixed, z0) if axis == "x" else (fixed + 1, start, z0), (0, 0, 0 if axis == "x" else R(90)))
    H = hrows * 1.2; bm = bmesh.new()
    for a in ((.02, w - .02, .1, .9, 0, .25), (.02, w - .02, .1, .9, H - .25, H), (.02, .27, .1, .9, .25, H - .25),
              (w - .27, w - .02, .1, .9, .25, H - .25), (w / 2 - .07, w / 2 + .07, .4, .6, .25, H - .25),
              (.27, w - .27, .4, .6, H / 2 - .07, H / 2 + .07)): bm_box(bm, *a)
    obj(finish(bm, "frame", mat(color), .025), parent=root)
    bm = bmesh.new(); bm_box(bm, .2, w - .2, .47, .53, .2, H - .2)
    obj(finish(bm, "pane", glass, 0), parent=root)


# ---------------------------------------------------------------- 机・背景・庭
def plane(name, verts, image, scale):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for l, c in zip(uv.data, ((0, 0), (scale[0], 0), scale, (0, scale[1]))): l.uv = c
    me.materials.append(plastic(name, image=image, rough=.45)); return obj(me)
plane("table", [(-130, -90, -.42), (130, -90, -.42), (130, 75, -.42), (-130, 75, -.42)], "wood", (4, 2.6))
plane("wallpaper", [(-120, 74, -4), (120, 74, -4), (120, 74, 194), (-120, 74, 194)], "sky", (1, 3))
bpy.data.materials['wallpaper'].node_tree.nodes['Image Texture'].extension = 'EXTEND'

GX0, GX1, GY0, GY1 = -24, 24, -12, 16
bm = bmesh.new(); bm_box(bm, GX0, GX1, GY0, GY1, -.4, 0)
bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.05, segments=2, affect="EDGES")
for i in range(GX0, GX1):
    for j in range(GY0, GY1):
        if not (-21 <= i < 1 and 2 <= j < 12): lathe(bm, STUD, 14, (i + .5, j + .5, 0))
obj(finish(bm, "baseplate", mat("green"), 0))
for i, (x, y) in enumerate([(-8, y) for y in range(-12, 1, 2)] + [(-6, y) for y in range(-12, 1, 2)]):
    brick(x, y, .2, 2, 2, 1, ("tan", "cream", "tan")[i * 7 % 3], False)

FL = {}
def flower(x, y, c, h=1.0):
    rnd(x + .5, y + .5, .0, .16, h, "dgreen", False)
    if c not in FL:
        b = bmesh.new()
        for k in range(5):
            a = k * 2 * math.pi / 5; lathe(b, ((.15, 0), (.2, .04), (.2, .13), (.15, .17)), 14, (.24 * math.cos(a), .24 * math.sin(a), 0))
        FL[c] = finish(b, "flower", mat(c), 0)
    obj(FL[c], (x + .5, y + .5, h), (random.uniform(-.15, .15), random.uniform(-.15, .15), random.random() * 6))
    rnd(x + .5, y + .5, h + .12, .13, .12, "yellow" if c != "yellow" else "orange", False)
    for s in (-1, 1): brick(x + .5 + s * .28 - .2, y + .3, .22, .4, .4, .5, "lime", False)
random.seed(8)
for c, pts in (("red", [(-19, -3), (-17, -5), (-13, -2), (20, -6), (18, -10), (-3, -3), (7, 13)]),
               ("white", [(-20, -6), (-15, -4), (-11, -5), (21, -9), (16, -11), (-1, -5), (4, 12)]),
               ("magenta", [(-18, -8), (-14, -8), (22, -4), (13, -11), (0, -2), (-2, -9), (10, 14)]),
               ("yellow", [(-21, -10), (-12, -10), (19, -3), (22, -11), (-4, -7), (2, 14), (14, 12)])):
    for p in pts: flower(*p, c, random.choice((.7, 1., 1.3)))
for x in range(-24, 24, 2):                                   # 奥の白い柵
    brick(x, 15, 0, 1, 1, 3, "white", False); brick(x, 15, 1.2, 1, 1, 3, "white"); brick(x, 15, 2.4, 2, 1, 1, "white")
    if x < -21 or x >= 2: pass

def tree(x, y, s=1):                                           # 木
    for k in range(5): rnd(x, y, k * 1.2, .95, 1.2, "brown")
    for k, (r, c) in enumerate(((3.6, "dgreen"), (4.3, "green"), (4.0, "dgreen"), (3.3, "green"), (2.3, "lime"), (1.2, "lime"))):
        z = 5.6 + k * 1.2
        for i in range(-5, 5):
            for j in range(-5, 5):
                if math.hypot(i + .5, j + .5) < r: brick(x + i, y + j, z, 1, 1, 3, c if random.random() < .75 else random.choice(("green", "lime")))
    for a, b, z in ((-3.4, -2, 6.6), (1, -4, 7.8), (3, -2.6, 6.8), (-1.6, -3.8, 9.4)):
        rnd(x + a, y + b - .5, z, .42, .7, "red", False)
tree(20, 10.5)

# ---------------------------------------------------------------- ドールハウス（手前が開いている）
HX0, HX1, HY0, HY1 = -21, 1, 2, 12
F1, F2, F3 = .4, .4 + 7.2 + .4, .4 + 7.2 + .4 + 7.2           # 1階の床・2階の床・天井
def floor(z, c1, c2, w=2):
    for i, x in enumerate(range(HX0, HX1, 4)):
        for j, y in enumerate(range(HY0, HY1, w)):
            L = min(4, HX1 - x); brick(x, y, z - .4, L, w, 1, c1 if (i + j) % 2 else c2, False)
floor(F1, "tan", "cream"); floor(F2, "white", "lav"); floor(F3, "white", "white")
for z, c, hb, hs in ((F1, "cream", ((-18, 4, 2, 3), (-6, 4, 2, 3)), ((5, 4, 1, 4),)), (F2, "pink", ((-16, 4, 2, 3), (-7, 4, 2, 3)), ((5, 4, 1, 4),))):
    wall("x", HY1 - 1, HX0, HX1 - HX0, z, 6, c, hb, "white")
    wall("y", HX0, HY0, HY1 - HY0 - 1, z, 6, c, hs, "white")
    wall("y", HX1 - 1, HY0, HY1 - HY0 - 1, z, 6, c, hs, "white")
    for a, w, r, n in hb: window("x", HY1 - 1, a, w, z + r * 1.2, n)
    for a, w, r, n in hs:
        window("y", HX0, a, w, z + r * 1.2, n); window("y", HX1 - 1, a, w, z + r * 1.2, n)
        for k in range(4): brick(HX1, a + k, z + r * 1.2 - .4, 1, 1, 1, "brown", True)   # 窓の外の花台
        for k in range(4): rnd(HX1 + .5, a + k + .5, z + r * 1.2, .3, .35, ("red", "white", "magenta", "yellow")[k], False)

def slope(w, color):
    key = ("s", w, color)
    if key not in CACHE:
        b = bmesh.new(); pr = ((.012, 0), (1.988, 0), (1.988, 1.2), (1.0, 1.2), (.012, .22))
        v = [[b.verts.new((x, y, z)) for y, z in pr] for x in (.012, w - .012)]
        b.faces.new(v[0]); b.faces.new(v[1][::-1])
        for k in range(5): q = (k + 1) % 5; b.faces.new((v[0][k], v[0][q], v[1][q], v[1][k]))
        CACHE[key] = finish(b, "slope", mat(color), .035)
    return CACHE[key]
RX0, RX1 = HX0 - 1, HX1 + 1
for r in range(6):
    z = F3 + r * 1.2; x = RX0; first = True
    while x < RX1:
        L = min(2 if first and r % 2 else 4, RX1 - x); first = False
        obj(slope(L, "teal"), (x, HY0 - 1 + r, z)); obj(slope(L, "teal"), (x + L, HY1 + 1 - r, z), (0, 0, math.pi)); x += L
    if r < 5:
        for gx in (HX0, HX1 - 1): wall("y", gx, HY0 + r + 1, HY1 - HY0 - 2 * r - 2, z, 1, "pink")
for x in range(RX0, RX1, 2): brick(x, 6, F3 + 7.2, 2, 2, 1, "teal")
for k in range(5): brick(-17, 8, F3 + 3.6 + 1.2 * k, 2, 2, 3, "red" if k < 4 else "white")
# 屋根の丸窓かざり
for x in (-15.5, -10, -4.5):
    o = rnd(x, 2.9, F3 + 2.2, 1.0, .45, "white", False); o.rotation_euler.x = R(50)
    o = rnd(x, 2.62, F3 + 2.44, .7, .2, "yellow", False); o.rotation_euler.x = R(50)

# 家具（1階: リビングとキッチン / 2階: 寝室）
def B(*a, **k): return brick(*a, **k)
B(-19, 8, F1, 6, 2, 3, "red", False); B(-19, 10, F1, 6, 1, 6, "red", False); B(-20, 8, F1, 1, 3, 5, "red", False); B(-13, 8, F1, 1, 3, 5, "red", False)
B(-17, 4.5, F1 + .8, 4, 2, 1, "brown", False); [B(-17 + a, 4.5 + b, F1, 1, 1, 2, "dbrown", False) for a in (0, 3) for b in (0, 1)]
rnd(-15.4, 5.5, F1 + 1.2, .35, .5, "azure", False)
for k, c in enumerate(("white", "white", "azure", "white")):
    B(-9 + 2 * k, 9, F1, 2, 2, 6, c, False); B(-9 + 2 * k, 9, F1 + 2.4, 2, 2, 1, "dgrey", False)
rnd(-4.0, 10, F1 + 2.8, .55, .6, "red", False); rnd(-8, 10, F1 + 2.8, .3, .9, "lime", False)
B(-7, 4.5, F1 + 1.6, 4, 2, 1, "white", False); rnd(-5, 5.5, F1, .4, 1.6, "white", False)
rnd(-5.8, 5.5, F1 + 2, .4, .25, "orange", False); rnd(-4.3, 5.2, F1 + 2, .25, .45, "magenta", False)
B(-20, 5, F2, 7, 4, 2, "white", False); B(-18, 5, F2 + .8, 5, 4, 1, "magenta", False); B(-20, 5, F2 + .8, 2, 4, 1, "white", False)
B(-20, 5.5, F2 + 1.2, 1, 3, 1, "azure", False); B(-20.0, 5, F2, 1, 4, 5, "white", False)
for k in range(3): B(-10.5, 9, F2 + .8 * k, 3, 2, 2, ("azure", "white", "azure")[k], False)
rnd(-9, 10, F2 + 2.4, .35, .9, "red", False)
for k, c in enumerate(("red", "blue", "yellow", "lime", "orange", "teal")): B(-3 + .5 * k, 9.4, F2 + 1.6, .5, 1.2, 3 + k % 2, c, False)
B(-3, 9, F2, 3, 2, 4, "tan", False)
rnd(-5, 5.5, F2, 2.0, .15, "azure", False); rnd(-5, 5.5, F2 + .1, 1.4, .12, "white", False)
bear = empty("bear", (-5, 5.5, F2 + .22), (0, 0, R(-90)))
for x, y, z, r, h in ((0, 0, 0, .45, .7), (0, 0, .7, .38, .6), (0, -.3, 1.2, .14, .2), (0, .3, 1.2, .14, .2), (.4, -.3, 0, .18, .3), (.4, .3, 0, .18, .3)):
    rnd(x, y, z, r, h, "brown", False, bear)

lampM = plastic("lampshade", "FFD98A", rough=.4, emit=.6)
LAMPS = []
for x, z, base in ((-11.3, F1, 4.2), (-11.8, F2, 3.6), (-1.5, F1, 4.2)):
    rnd(x, 8.4 if x < -2 else 7.6, z, .6, .2, "dgrey", False); y = 8.4 if x < -2 else 7.6
    rnd(x, y, z, .12, base, "grey", False)
    b = bmesh.new(); lathe(b, ((.95, 0), (.55, 1.0)), 28); obj(finish(b, "shade", lampM, .03), (x, y, z + base - .2))
    L = bpy.data.lights.new("lamp", "POINT"); L.color = (1, .62, .28); L.shadow_soft_size = .8
    o = bpy.data.objects.new("lamp", L); col.objects.link(o); o.location = (x, y - 1.8, z + base + .6); LAMPS.append(L)

# ---------------------------------------------------------------- ミニフィグ（+X を向く。原点は股関節の軸）
def profile_y(pts, y0, y1, name, m, bevel=.05):
    b = bmesh.new(); v = [[b.verts.new((x, y, z)) for x, z in pts] for y in (y0, y1)]
    b.faces.new(v[0]); b.faces.new(v[1][::-1]); n = len(pts)
    for k in range(n): q = (k + 1) % n; b.faces.new((v[0][k], v[0][q], v[1][q], v[1][k]))
    return finish(b, name, m, bevel)

def hair_girl():
    b = bmesh.new(); N, M = 96, 22; rows = []
    for i in range(M + 1):
        v = i / M; row = []
        for k in range(N):
            a = 2 * math.pi * k / N; d = abs(math.atan2(math.sin(a), math.cos(a)))      # d=0 が正面
            low = mix(.74, -.02, ss(.75, 1.25, d)) + .05 * math.cos(9 * a) * (d < .8)
            ph = v * math.pi / 2 * 1.02
            rr = .78 * math.sin(min(ph * 1.25, math.pi / 2)) ** .8 * (1 + .022 * math.sin(16 * a) * ss(.2, .6, v))
            zt = 1.36 - .10 * (1 - math.cos(min(ph * 1.6, math.pi)))
            z = mix(zt, low, ss(.25, 1, v)) if v > .25 else zt
            row.append(b.verts.new((rr * math.cos(a) - .03, rr * math.sin(a), z)))
        rows.append(row)
    for i in range(M):
        for k in range(N):
            q = (k + 1) % N
            b.faces.new((rows[i][k], rows[i][q], rows[i + 1][q], rows[i + 1][k]))
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0005)
    me = finish(b, "hair", mat("hair"), 0); return me

def tail(s):
    b = bmesh.new(); N, M = 24, 20; rows = []
    for i in range(M + 1):
        v = i / M; r = .30 * math.sin(math.pi * min(1, v * .93 + .06)) ** .6 * (1 - .35 * v)
        c = Vector((-.22 - .10 * v, s * (.80 + .42 * math.sin(v * 2.2)), .92 - 1.25 * v ** 1.25))
        rows.append([b.verts.new(c + Vector((r * math.cos(2 * math.pi * k / N) * (1 + .1 * math.cos(6 * math.pi * 2 * k / N + 5 * v)), r * math.sin(2 * math.pi * k / N), 0))) for k in range(N)])
    for i in range(M):
        for k in range(N): q = (k + 1) % N; b.faces.new((rows[i][k], rows[i][q], rows[i + 1][q], rows[i + 1][k]))
    b.faces.new(rows[0]); b.faces.new(rows[-1])
    return finish(b, "tail", mat("hair"), 0)

ELB, HND = Vector((.08, .20, -.62)), Vector((.72, .30, -1.10))
def minifig(who, legs, sleeve):
    root = empty(who); P = {"root": root}
    b = bmesh.new(); bm_box(b, -.45, .45, -.97, .97, .16, .40); bm_box(b, -.3, .3, -.08, .08, -.4, .2)
    obj(finish(b, "hip", mat(legs), .04), parent=root)
    pts = [(.47 * math.cos(a), .47 * math.sin(a)) for a in [R(x) for x in range(0, 181, 15)]] + [(-.47, -1.3), (.72, -1.3), (.72, -.98), (.47, -.92)]
    for s, n in ((-1, "legR"), (1, "legL")):
        y0, y1 = sorted((s * .04, s * .96)); P[n] = obj(profile_y(pts, y0, y1, "leg", mat(legs)), parent=root)
    P["body"] = body = empty("body", (0, 0, .4), parent=root)
    b = bmesh.new(); lay = b.loops.layers.uv.verify()
    v = [b.verts.new(p) for p in ((.49, -.97, 0), (.49, .97, 0), (.49, .74, 1.6), (.49, -.74, 1.6), (-.49, -.97, 0), (-.49, .97, 0), (-.49, .74, 1.6), (-.49, -.74, 1.6))]
    for f in ((0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (4, 5, 1, 0)): b.faces.new([v[i] for i in f])
    bmesh.ops.bevel(b, geom=list(b.edges), offset=.05, segments=3, affect="EDGES", profile=.5)
    b.normal_update()
    for f in b.faces:
        front = f.normal.x > .6
        for l in f.loops: l[lay].uv = ((l.vert.co.y + .97) / 1.94, l.vert.co.z / 1.6) if front else (.02, .45 if who == "girl" else .93)
    obj(finish(b, "torso", plastic(who + "_torso", image=who + "_torso"), 0), parent=body)
    b = bmesh.new(); lathe(b, ((.34, 0), (.34, .12)), 24); obj(finish(b, "neck", mat("yellow"), 0), (0, 0, 1.58), parent=body)
    P["head"] = head = empty("head", (0, 0, 1.66), parent=body)
    prof = [(.40, 0), (.52, .02), (.59, .07), (.625, .16), (.63, .3), (.63, .78), (.62, .9), (.57, 1.0), (.48, 1.05), (.31, 1.06), (.31, 1.2), (.28, 1.22)]
    P["faces"] = {}
    for e in ("smile", "joy", "wow"):
        b = bmesh.new(); lathe(b, prof, 64, uv=(0, 1.06))
        P["faces"][e] = obj(finish(b, "face", plastic(f"{who}_{e}", image=f"{who}_{e}", rough=.38), 0), parent=head)
    if who == "girl":
        h = obj(hair_girl(), parent=head)
        for s in (-1, 1):
            obj(tail(s), parent=head); o = rnd(-.22, s * .84, .90, .2, .16, "azure", False, head)
    else:
        b = bmesh.new()
        lathe(b, [(.70, .70), (.71, .8)] + [(.71 * math.cos(R(a)), .85 + .52 * math.sin(R(a))) for a in range(0, 86, 9)], 48)
        obj(finish(b, "cap", mat("red"), 0), parent=head)
        n = 20; pts = [(.5, -.6)] + [(.52 + .72 * math.cos(R(a)), .60 * math.sin(R(a))) for a in range(-80, 81, 8)] + [(.5, .6)]
        b = bmesh.new(); vv = [[b.verts.new((x, y, z - .16 * max(0, x - .6))) for x, y in pts] for z in (.76, .85)]
        b.faces.new(vv[0][::-1]); b.faces.new(vv[1])
        for k in range(len(pts)): q = (k + 1) % len(pts); b.faces.new((vv[0][k], vv[0][q], vv[1][q], vv[1][k]))
        obj(finish(b, "visor", mat("red"), .03), parent=head)
        rnd(0, 0, 1.34, .1, .08, "red", False, head)
    for s, n in ((-1, "armR"), (1, "armL")):
        f = lambda v: Vector((v.x, s * v.y, v.z))
        P[n] = arm = empty(n, (0, s * .86, 1.27), parent=body)
        fw = (HND - ELB).normalized()
        tube([(0, -s * .08, .02), (0, s * .13, -.05), f(ELB * .6), f(ELB), f(ELB + fw * .25), f(HND - fw * .22)], .25, sleeve, arm)
        for loc in ((0, s * .08, 0),):
            b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=16, radius=.27); obj(finish(b, "shoulder", mat(sleeve), 0), loc, parent=arm)
        tube([f(HND - fw * .25), f(HND - fw * .02)], .15, "yellow", arm)
        # 手: C 形のクリップ。輪の軸は前腕に直角
        b = bmesh.new(); K = 22; ring = []
        for k in range(K + 1):
            a = R(42 + (360 - 84) * k / K); ring.append([b.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in ((.17, -.17), (.29, -.17), (.29, .17), (.17, .17))])
        for k in range(K):
            for q in range(4): w = (q + 1) % 4; b.faces.new((ring[k][q], ring[k][w], ring[k + 1][w], ring[k + 1][q]))
        b.faces.new(ring[0]); b.faces.new(ring[-1][::-1])
        hd = obj(finish(b, "hand", mat("yellow"), .03, 50), f(HND + fw * .2), parent=arm)
        hd.rotation_euler = (0, math.atan2(-fw.z, fw.x), 0)
    return P
def arm_pose(P, n, up): P[n].rotation_euler = (0, -R(up), 0)

GIRL, BOY = minifig("girl", "azure", "magenta"), minifig("boy", "tan", "blue")

SWROT = -50                                                    # ブランコの向き（手前に向けて顔を見せる）
# ---------------------------------------------------------------- ブランコ（ローカル +X が前）
SW = empty("swing", (11.5, -.5, 0), (0, 0, R(SWROT)))
PZ, LEN = 11.0, 8.6                                            # 支点の高さ・鎖の長さ
def striped(p, q, r, c1, c2, n):
    p, q = Vector(p), Vector(q); d = q - p; rot = d.to_track_quat("Z", "Y").to_euler()
    for k in range(n):
        o = rnd(0, 0, 0, r, d.length / n - .01, c1 if k % 2 else c2, False, SW); o.location = p + d * k / n; o.rotation_euler = rot
for s in (-1, 1):
    for x in (-3.1, 3.1): striped((x, s * 3.6, 0), (0, s * 3.2, PZ), .36, "white", "red", 9); rnd(x, s * 3.6, 0, .75, .4, "dgrey", False, SW)
    o = rnd(0, 0, 0, .62, 1.0, "yellow", True, SW); o.location = (0, s * 3.2 - s * .5, PZ); o.rotation_euler.x = R(-90 * s)
    striped((-1.7, s * 3.41, 5), (1.7, s * 3.41, 5), .2, "yellow", "yellow", 1)
striped((0, -3.2, PZ), (0, 3.2, PZ), .34, "yellow", "yellow", 4)
PIV = empty("pivot", (0, 0, PZ), parent=SW)
HIPX, ROPEX, ROPEY = -.62, .62, 1.22
bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=6, radius=1); bm.free()
b = bmesh.new(); N1, N2 = 18, 8; g = []                         # 鎖の輪（長円）
for i in range(N1):
    a = 2 * math.pi * i / N1; cx = Vector((.11 * math.cos(a), 0, .13 * math.sin(a) + (.09 if math.sin(a) > 0 else -.09))); nr = Vector((math.cos(a), 0, math.sin(a)))
    g.append([b.verts.new(cx + nr * .05 * math.cos(2 * math.pi * j / N2) + Vector((0, .05 * math.sin(2 * math.pi * j / N2), 0))) for j in range(N2)])
for i in range(N1):
    for j in range(N2): b.faces.new((g[i][j], g[(i + 1) % N1][j], g[(i + 1) % N1][(j + 1) % N2], g[i][(j + 1) % N2]))
LINK = finish(b, "link", mat("grey"), 0)
for s in (-1, 1):
    top, bot = Vector((0, s * ROPEY, -.2)), Vector((ROPEX, s * ROPEY, -LEN + .35)); d = bot - top; n = int(d.length / .33)
    q = d.to_track_quat("-Z", "Y")
    for k in range(n + 1):
        o = obj(LINK, top + d * k / n, parent=PIV); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q @ Euler((0, 0, R(90) * (k % 2))).to_quaternion()
    o = rnd(0, 0, 0, .46, .4, "dgrey", False, PIV); o.location = (0, s * ROPEY + .2, 0); o.rotation_euler.x = R(90)
    rnd(ROPEX, s * ROPEY, -LEN + .02, .17, .4, "dgrey", False, PIV)
SEATZ = -LEN
o = brick(-1.5, -1.5, SEATZ - .4, 3, 3, 1, "yellow", False, PIV, False)
GIRL["root"].parent = PIV; GIRL["root"].location = (HIPX, 0, SEATZ + .50)

# 犬（ブロック製）
DOG = empty("dog", (5.6, -7.2, 0), (0, 0, R(48))); DOG.scale = (1.15,) * 3
for x, y in ((-.95, -.45), (-.95, .1), (.6, -.45), (.6, .1)): brick(x, y, 0, .35, .35, 1.5, "tan", False, DOG, False)
brick(-1, -.5, .6, 2, 1, 2, "tan", False, DOG, False); brick(-.6, -.5, 1.4, 1, 1, .5, "brown", False, DOG, False)
DH = empty("dh", (.9, 0, 1.4), parent=DOG)
brick(-.4, -.5, 0, 1, 1, 3, "tan", False, DH, False); brick(.5, -.3, 0.05, .55, .6, 1.4, "white", False, DH, False)
for s in (-1, 1):
    brick(-.25, s * .6 - .1, .35, .5, .2, 2.2, "brown", False, DH, False)
    o = rnd(.58, s * .26, .85, .1, .06, "black", False, DH); o.rotation_euler.y = R(90)
o = rnd(1.02, 0, .52, .13, .1, "black", False, DH); o.rotation_euler.y = R(90)
brick(-.45, -.52, -.12, .9, 1.04, .4, "red", False, DH, False)
TAIL = empty("tailp", (-.95, 0, 1.25), parent=DOG); tube([(0, 0, 0), (-.3, 0, .35), (-.4, 0, .9)], .13, "brown", TAIL)

# ---------------------------------------------------------------- 照明
def light(name, kind, loc, look, **k):
    L = bpy.data.lights.new(name, kind)
    for a, v in k.items(): setattr(L, a, v)
    o = bpy.data.objects.new(name, L); col.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
SUN = light("sun", "SUN", (28, -38, 44), (0, 3, 0), angle=R(2.5))
FILL = light("fill", "AREA", (-45, -50, 35), (0, 0, 6), size=40, color=(.75, .87, 1))
FILL.data.specular_factor = .25
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; BG = sc.world.node_tree.nodes["Background"]

# ---------------------------------------------------------------- 動き
T = 2.2                                                       # 1 往復の秒数
def amp(t): return mix(17, 34, ss(0, 5, t)) + 12 * ss(4.6, 9, t) + 5 * ss(10, 13, t) - 8 * ss(14.2, 17, t)
def theta(t): return -amp(t) * math.cos(2 * math.pi * t / T)   # + が前
def swing_pt(t, p):
    """ブランコに固定した点の世界座標"""
    m = SW_M @ Matrix.Translation((0, 0, PZ)) @ Matrix.Rotation(-R(theta(t)), 4, "Y")
    return m @ Vector(p)
SW_M = Matrix.Translation((11.5, -.5, 0)) @ Matrix.Rotation(R(SWROT), 4, "Z")
HEAD = (HIPX - .35, 0, SEATZ + .5 + .4 + 1.66 + .55)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); col.objects.link(cam); sc.camera = cam
cam.data.dof.use_dof = True; cam.data.clip_end = 500; cam.rotation_mode = "QUATERNION"

def key(o, path, f): o.keyframe_insert(path, frame=f)
prevq = None
for f in range(1, F_END + 1):
    t = (f - 1) / FPS; th = theta(t); w = math.sin(2 * math.pi * t / T); shot = sum(t >= c - 1e-6 for c in CUTS)
    PIV.rotation_euler = (0, -R(th), 0); key(PIV, "rotation_euler", f)
    # 女の子: 前へ行くとき脚を伸ばし、戻るとき下げる
    for n, ph in (("legR", 0), ("legL", .12)):
        GIRL[n].rotation_euler = (0, -R(84 + 13 * math.sin(2 * math.pi * (t - ph) / T)), 0); key(GIRL[n], "rotation_euler", f)
    lean = -11
    GIRL["body"].rotation_euler = (0, R(lean), 0)
    # 手が鎖に届く腕の角度を解く
    best = min((abs((lambda a: (HND.x + .13) * math.cos(a) - (HND.z - .1) * math.sin(a))(R(u)) * math.cos(R(lean)) + 1.27 * math.sin(R(lean)) + HIPX - ROPEX * .87), u) for u in range(35, 80))[1]
    for n in ("armR", "armL"): arm_pose(GIRL, n, best)
    look = 0
    if shot == 1: look = 16 * ss(3.0, 3.5, t)
    if shot == 2: look = -26 * ss(6.2, 6.6, t) * (1 - ss(7.6, 8, t))
    if shot == 4: look = -34 * ss(13.2, 13.7, t)
    GIRL["head"].rotation_euler = (0, R(5 - 7 * w), R(look)); key(GIRL["head"], "rotation_euler", f)
    ge = {1: "smile" if t < 2.4 else "wow", 2: "wow" if t < 7 else "joy", 3: "wow" if (t < 9.6 or 10.6 < t) else "joy", 4: "joy" if t > 13.4 else "wow"}[shot]
    be = "smile" if t < 1.5 else ("joy" if int(t / 1.1) % 2 else "wow")
    for P, e in ((GIRL, ge), (BOY, be)):
        for n, o in P["faces"].items(): o.hide_render = o.hide_viewport = n != e; key(o, "hide_render", f)
    # 男の子: カット1 は後ろから押す。以降は手前で応援
    r = BOY["root"]
    if shot == 1:
        d = ((t + T / 2) % T) - T / 2                          # 直近の「一番後ろ」からの時間差
        push = ss(-.10, .22, d) * (1 - ss(.35, .95, d)); ready = ss(-.75, -.2, d) * (1 - ss(.35, .95, d))
        back = 1.02 * math.sin(R(amp(t))) * LEN
        loc = SW_M @ Vector((-back - 3.05 + .45 * push, 0, 1.3)); rz = R(SWROT); up = 10 + 48 * ready + 16 * push
        ups = (up, up); r.rotation_euler = (0, R(-3 + 11 * push), rz)
        for n, a in (("legR", 12 * push), ("legL", -12 * push)): BOY[n].rotation_euler = (0, -R(a), 0); key(BOY[n], "rotation_euler", f)
    else:
        hop = abs(math.sin(math.pi * t / .55)) * .55 * (1 if shot != 4 or t < 16.4 else 1 - ss(16.4, 16.9, t))
        loc = Vector((1.8, -6.0, 1.3 + hop)); r.rotation_euler = (0, 0, R(30) + .1 * math.sin(5 * t))
        ups = (188 + 16 * math.sin(11 * t), 188 - 16 * math.sin(11 * t))
        for n in ("legR", "legL"): BOY[n].rotation_euler = (0, 0, 0); key(BOY[n], "rotation_euler", f)
    r.location = loc; key(r, "location", f); key(r, "rotation_euler", f)
    for n, a in zip(("armR", "armL"), ups): arm_pose(BOY, n, a); key(BOY[n], "rotation_euler", f)
    BOY["head"].rotation_euler = (0, R(-6), R(5 * math.sin(3 * t))); key(BOY["head"], "rotation_euler", f)
    # 犬
    TAIL.rotation_euler = (R(28 * math.sin(2 * math.pi * 2.6 * t)), 0, 0); key(TAIL, "rotation_euler", f)
    DH.rotation_euler = (0, R(-14), R(-8 + .30 * th)); key(DH, "rotation_euler", f)
    DOG.location.z = max(0, math.sin(2 * math.pi * t / 1.1)) * .5 * (shot >= 2); key(DOG, "location", f)
    # カメラ
    if shot == 1:
        u = ss(-1.5, 5.6, t); loc = Vector((mix(0, -8, u), mix(-58, -34, u), mix(17, 9.5, u))); tgt = Vector((mix(-1.0, 7.0, u), 2, mix(9.6, 6.0, u))); lens, fs = 40, .10
    elif shot == 2:
        u = (t - 5) / 3.5; h = swing_pt(t, HEAD); loc = Vector((mix(23, 17, u), -24, mix(4.6, 5.6, u))); tgt = Vector((mix(11.6, h.x, .35), -.8, mix(5.9, h.z, .3))); lens, fs = 46, .085
    elif shot == 3:
        loc = swing_pt(t, (HIPX + 7.4, -2.4 + .4 * math.sin(t * 2), SEATZ + 3.7)); tgt = swing_pt(t, (HIPX + .1, .1, SEATZ + 2.35)); lens, fs = 37, .17
    else:
        u = ss(11.7, 17.2, t); loc = Vector((mix(17, 4, u), mix(-21, -60, u), mix(2.6, 19, u))); tgt = Vector((mix(11, -1.0, u), 1, mix(7.2, 9.6, u))); lens, fs = mix(32, 40, u), mix(.12, .10, u)
    cam.location = loc; q = (tgt - loc).to_track_quat("-Z", "Y")
    if prevq and q.dot(prevq) < 0: q.negate()
    prevq = q.copy(); cam.rotation_quaternion = q
    fd = (swing_pt(t, HEAD) - loc).length if shot > 1 else (Vector((8, 1, 5)) - loc).length
    if shot == 4: fd = mix(fd, (Vector((2, 1, 6)) - loc).length, u)
    cam.data.lens = lens; cam.data.dof.focus_distance = fd; cam.data.dof.aperture_fstop = fs
    key(cam, "location", f); key(cam, "rotation_quaternion", f); key(cam.data, "lens", f)
    key(cam.data.dof, "focus_distance", f); key(cam.data.dof, "aperture_fstop", f)
    # 昼 → 夕方
    e = ss(12.6, 16.4, t); S = SUN.data
    S.energy = mix(4.2, 2.0, e); S.color = [mix(a, b, e) for a, b in zip((1, .94, .84), (1, .50, .22))]; key(S, "energy", f); key(S, "color", f)
    FILL.data.energy = mix(6000, 2500, e); key(FILL.data, "energy", f)
    BG.inputs[0].default_value = [mix(a, b, e) for a, b in zip((.72, .85, 1, 1), (.60, .42, .62, 1))]; BG.inputs[1].default_value = mix(.75, .38, e)
    key(BG.inputs[0], "default_value", f); key(BG.inputs[1], "default_value", f)
    for L in LAMPS: L.energy = mix(60, 750, e); key(L, "energy", f)
    em = lampM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; em.default_value = mix(.6, 7, e); key(em, "default_value", f)

# ---------------------------------------------------------------- 書き出し設定
sc.frame_start, sc.frame_end, sc.render.fps = 1, F_END, FPS
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.engine = "CYCLES"; cy = sc.cycles
cy.samples, cy.use_adaptive_sampling = 10, False
cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
cy.denoising_prefilter, cy.denoising_quality = "FAST", "BALANCED"
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 6, 3, 2, 4
cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .35
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = -.15
for i in bpy.data.images: i.pack()
bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/dollhouse_swing.blend", compress=True)
print("objects", len(bpy.data.objects))
