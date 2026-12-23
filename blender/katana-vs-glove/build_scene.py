"""
「刀でボクシンググローブは止められる？」30 秒アニメーションのシーンを組み立てるスクリプト。

    blender -b -P build_scene.py -- --out katana_vs_glove.blend

- 動きはすべてフレーム番号の関数で計算し、キーフレームに焼き込む（物理シミュレーションは使わない）
- 単位はメートル。グローブは +X 方向へ飛び、刀は Y 方向に寝かせて台に固定してある
- 道場に 3 つのレーン（刃・平・峰）を並べ、最後のまとめで 3 つを同時に見せる
- テクスチャは先に make_textures.py で作っておく（.blend には埋め込む）
"""
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "katana_vs_glove.blend")))
TEX = os.path.join(HERE, "textures")
FONT_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
random.seed(11)

# ----------------------------------------------------------------------------
# タイミング（24fps × 720 フレーム = 30 秒）
# ----------------------------------------------------------------------------
FPS, F_END = 24, 720
S1, S2, S3A, S3B, S4A, S4B, S5A, S5B, S5C, S6 = 1, 91, 168, 198, 312, 340, 450, 476, 554, 594

# ----------------------------------------------------------------------------
# 寸法
# ----------------------------------------------------------------------------
LANE_Y = [-1.8, 0.0, 1.8]            # 実験1（刃）・実験2（平）・実験3（峰）
Z0 = 1.12                            # 刀とグローブの中心の高さ
BL, BW, BT = 0.70, 0.034, 0.0085     # 刃長・身幅・重ね（見やすいよう実物より少しだけ大きめ）
SC = 0.28                            # 当たる位置（鍔元からの距離）
SUP = 0.38                           # 支点は当たる位置から ±0.38 m
SORI = 0.018                         # 反り
X_REST, X_PULL = -0.80, -0.95        # グローブ先端の待機位置・引いた位置
CUT_MAX = 0.228                      # 刃が入る深さ（ここから後ろの白いバンドは切れない）
CUT_START = 0.018                    # へこんでから切れはじめる深さ


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sstep(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def curve(keys):
    """(x, y) の点を、行き過ぎのない滑らかな曲線（単調 3 次補間）で結ぶ関数を返す"""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def fn(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = 0
        while x > xs[i + 1]:
            i += 1
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
                + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return fn


# ----------------------------------------------------------------------------
# 動き（フレーム → 位置・変形量）
# ----------------------------------------------------------------------------
def width_at(s):
    return BW * (1 - 0.22 * clamp(s / BL))


def sori_at(s):
    return SORI * (1 - ((s - SC) / 0.45) ** 2)


X_EDGE = -(width_at(SC) * 0.5 + sori_at(SC))          # 実験1: 刃先の位置
X_FLAT = -BT * 0.5 * 0.9                              # 実験2: 平の表面
X_SPINE = -width_at(SC) * 0.53 + sori_at(SC)          # 実験3: 棟の表面

# 実験1（刃）: 当たって少しへこみ、そのまま切り進む。勢いは落ちるが止まらない
x1 = curve([(1, X_REST), (S2 + 8, X_REST), (S2 + 40, X_PULL), (S3B + 5, X_PULL), (S3B + 13, -0.30),
            (S3B + 26, X_EDGE), (S3B + 34, X_EDGE + CUT_START), (S3B + 56, X_EDGE + 0.125),
            (S3B + 78, X_EDGE + CUT_MAX)])
F1_HIT, F1_CUT, F1_END = S3B + 26, S3B + 34, S3B + 78
# 切り口の開き具合（曲率）。切り終わったあと少し揺れて落ち着く
k1 = curve([(F1_END, 4.0), (F1_END + 7, 5.3), (F1_END + 15, 3.7), (F1_END + 23, 4.5), (F1_END + 32, 4.2)])

# 実験2（平）: 刀がたわんで受け止めるが、元に戻りきらない
F2_GO, F2_HIT = S4B + 4, S4B + 24
F2_MAX = F2_HIT + 27
d2 = curve([(F2_HIT, 0.0), (F2_HIT + 9, 0.022), (F2_MAX, 0.112), (F2_MAX + 9, 0.070), (F2_MAX + 16, 0.084),
            (F2_MAX + 23, 0.076), (F2_MAX + 30, 0.079)])
p2 = curve([(F2_HIT, 0.0), (F2_HIT + 9, 0.036), (F2_MAX, 0.052), (F2_MAX + 9, 0.012), (F2_MAX + 14, -0.03),
            (F2_MAX + 30, -0.13)])
x2a = curve([(1, X_PULL), (F2_GO, X_PULL), (F2_GO + 8, -0.30), (F2_HIT, X_FLAT)])


def x2(f):
    return x2a(f) if f <= F2_HIT else X_FLAT + d2(f) + p2(f)


# 実験3（峰）: ほとんどたわまず、グローブのほうがつぶれて止まり、はね返る
F3_GO, F3_HIT = S5B + 4, S5B + 22
F3_MAX = F3_HIT + 20
d3 = curve([(F3_HIT, 0.0), (F3_MAX, 0.012), (F3_MAX + 8, -0.002), (F3_MAX + 14, 0.0015), (F3_MAX + 20, 0.0)])
p3 = curve([(F3_HIT, 0.0), (F3_HIT + 9, 0.045), (F3_MAX, 0.070), (F3_MAX + 9, 0.020), (F3_MAX + 14, -0.03),
            (F3_MAX + 30, -0.16)])
x3a = curve([(1, X_PULL), (F3_GO, X_PULL), (F3_GO + 7, -0.30), (F3_HIT, X_SPINE)])


def x3(f):
    return x3a(f) if f <= F3_HIT else X_SPINE + d3(f) + p3(f)


XF = [x1, x2, x3]
F_GO = [S3B + 5, F2_GO, F3_GO]

# ----------------------------------------------------------------------------
# 初期化・小道具
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Dojo3D"
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, F_END
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080


def setp(obj, **kw):
    for k, v in kw.items():
        if hasattr(obj, k):
            try:
                setattr(obj, k, v)
            except (TypeError, AttributeError):
                pass


def new_coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


C_ROOM = new_coll("Room")
C_LANE = [new_coll(f"Lane{i + 1}") for i in range(3)]
C_LIGHT = new_coll("Lights")
C_CAM = new_coll("Cameras")

_img = {}


def image(name, noncolor=False):
    if name not in _img:
        im = bpy.data.images.load(os.path.join(TEX, name))
        if noncolor:
            im.colorspace_settings.name = "Non-Color"
        im.pack()
        _img[name] = im
    return _img[name]


def sock(node, *names):
    for n in names:
        if n in node.inputs:
            return node.inputs[n]
    raise KeyError(names)


class Mat:
    """Principled BSDF を基本に、必要なノードを足していくための小さな補助クラス"""

    def __init__(self, name, color=(0.8, 0.8, 0.8), metallic=0.0, rough=0.5, spec=0.5):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]
        self.o = self.t.nodes["Material Output"]
        self.b.inputs["Base Color"].default_value = (*color, 1)
        self.b.inputs["Metallic"].default_value = metallic
        self.b.inputs["Roughness"].default_value = rough
        sock(self.b, "Specular IOR Level", "Specular").default_value = spec

    def node(self, kind, **kw):
        n = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def tex(self, name, scale=(1, 1, 1), coord="UV", noncolor=False, env=False):
        tc = self.node("ShaderNodeTexCoord")
        mp = self.node("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = scale
        im = self.node("ShaderNodeTexEnvironment" if env else "ShaderNodeTexImage")
        im.image = image(name, noncolor)
        self.link(tc.outputs[coord], mp.inputs["Vector"])
        self.link(mp.outputs["Vector"], im.inputs["Vector"])
        return im.outputs["Color"]

    def reflect(self, strength, tint=None, tint_color=(1, 1, 1)):
        """スタジオ照明の映り込みを足す（EEVEE で反射プローブを焼かなくても金属らしく見せるため）"""
        env = self.tex("studio.png", coord="Reflection", env=True)
        mul = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
        self.link(env, mul.inputs[0])
        if tint is not None:
            self.link(tint, mul.inputs[1])
        else:
            mul.inputs[1].default_value = tint_color
        em = self.node("ShaderNodeEmission")
        em.inputs["Strength"].default_value = strength
        self.link(mul.outputs[0], em.inputs["Color"])
        add = self.node("ShaderNodeAddShader")
        self.link(self.b.outputs[0], add.inputs[0])
        self.link(em.outputs[0], add.inputs[1])
        self.link(add.outputs[0], self.o.inputs["Surface"])
        return self


def emit_mat(name, color, strength, tex=None):
    m = Mat(name)
    em = m.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    if tex:
        m.link(m.tex(tex), em.inputs["Color"])
    m.link(em.outputs[0], m.o.inputs["Surface"])
    m.em = em
    return m


def glow_mat(name, color, strength=3.0):
    """透明 ⇔ 発光を fac で切り替えられる材質（刃・平・峰のどこを使うかを光らせて示す）"""
    m = emit_mat(name, color, strength)
    tr = m.node("ShaderNodeBsdfTransparent")
    mx = m.node("ShaderNodeMixShader")
    m.link(tr.outputs[0], mx.inputs[1])
    m.link(m.em.outputs[0], mx.inputs[2])
    m.link(mx.outputs[0], m.o.inputs["Surface"])
    mx.inputs[0].default_value = 0.0
    setp(m.m, blend_method="BLEND", shadow_method="NONE", show_transparent_back=False)
    m.fac = mx.inputs[0]
    return m


# --- 材質
M_FLOOR = Mat("FloorWood", rough=0.30, spec=0.28)
M_FLOOR.link(M_FLOOR.tex("floor.png", (0.52, 0.52, 1), coord="Object"), M_FLOOR.b.inputs["Base Color"])
M_WALL = Mat("Plaster", rough=0.95, spec=0.1)
M_WALL.link(M_WALL.tex("plaster.png", (0.5, 0.5, 0.5), coord="UV"), M_WALL.b.inputs["Base Color"])
M_BEAM = Mat("DarkBeam", (0.045, 0.022, 0.012), rough=0.5)
M_SHOJI = emit_mat("Shoji", (1, 1, 1), 1.15, tex="shoji.png")
M_SCROLL = Mat("Scroll", rough=0.9, spec=0.1)
M_SCROLL.link(M_SCROLL.tex("scroll.png"), M_SCROLL.b.inputs["Base Color"])
M_LACQ = Mat("Lacquer", (0.018, 0.010, 0.008), rough=0.22)
M_POST = Mat("PostWood", (0.10, 0.045, 0.020), rough=0.42)
M_PAD = Mat("PadLeather", (0.16, 0.085, 0.04), rough=0.7)
M_BRASS = Mat("Brass", (0.75, 0.50, 0.18), metallic=1, rough=0.28).reflect(0.8, tint_color=(0.85, 0.58, 0.22))
M_IRON = Mat("TsubaIron", (0.030, 0.028, 0.028), metallic=0.6, rough=0.45).reflect(0.12)
M_CHROME = Mat("Chrome", (0.75, 0.77, 0.80), metallic=1, rough=0.12).reflect(0.9)
M_BODY = Mat("MachineBody", (0.055, 0.060, 0.070), metallic=0.3, rough=0.42)
M_ACC = Mat("MachineAccent", (0.80, 0.36, 0.03), rough=0.38)
M_DARK = Mat("MachineDark", (0.015, 0.016, 0.018), rough=0.5)
M_LABEL = Mat("LabelWhite", (0.85, 0.84, 0.80), rough=0.6)
M_INK = Mat("Ink", (0.02, 0.015, 0.012), rough=0.7)
M_PLATE = Mat("SignWood", (0.42, 0.27, 0.14), rough=0.6)

M_BLADE = Mat("BladeSteel", metallic=1.0, rough=0.25)
_bt = M_BLADE.tex("blade.png", noncolor=True)
_dim = M_BLADE.node("ShaderNodeVectorMath", operation="SCALE")        # 照明の直接反射は抑えめにする（白飛び防止）
_dim.inputs["Scale"].default_value = 0.34
M_BLADE.link(_bt, _dim.inputs[0])
M_BLADE.link(_dim.outputs[0], M_BLADE.b.inputs["Base Color"])
_mr = M_BLADE.node("ShaderNodeMapRange")
_mr.inputs["From Min"].default_value, _mr.inputs["From Max"].default_value = 0.2, 0.9
_mr.inputs["To Min"].default_value, _mr.inputs["To Max"].default_value = 0.20, 0.48
M_BLADE.link(_bt, _mr.inputs["Value"])
M_BLADE.link(_mr.outputs[0], M_BLADE.b.inputs["Roughness"])
M_BLADE.reflect(0.95, tint=_bt)

M_TSUKA = Mat("TsukaIto", rough=0.75, spec=0.25)
M_TSUKA.link(M_TSUKA.tex("tsuka.png"), M_TSUKA.b.inputs["Base Color"])


def leather(name, color, rough):
    m = Mat(name, color, rough=rough, spec=0.5)
    bp = m.node("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.16
    bp.inputs["Distance"].default_value = 0.002
    m.link(m.tex("leather.png", (4, 4, 1), noncolor=True), bp.inputs["Height"])
    m.link(bp.outputs[0], m.b.inputs["Normal"])
    return m.reflect(0.05)


M_RED = leather("LeatherRed", (0.50, 0.012, 0.010), 0.32)
M_CUFF = leather("LeatherCuff", (0.78, 0.76, 0.72), 0.45)
M_PIPE = Mat("Piping", (0.10, 0.004, 0.004), rough=0.4)
M_FOAM = Mat("Foam", rough=0.95, spec=0.1)
M_FOAM.link(M_FOAM.tex("foam_cut.png"), M_FOAM.b.inputs["Base Color"])
M_CRUMB = Mat("FoamCrumb", (0.90, 0.80, 0.58), rough=0.95, spec=0.1)

G_EDGE = [glow_mat(f"GlowUse{i + 1}", c) for i, c in
          enumerate(((0.25, 0.75, 1.0), (0.25, 0.75, 1.0), (0.25, 0.75, 1.0)))]
G_WARN = glow_mat("GlowWarn", (1.0, 0.16, 0.06), 3.5)
G_GHOST = glow_mat("GlowGhost", (0.35, 0.85, 1.0), 1.6)
M_LED = [emit_mat(f"Led{i + 1}", (0.1, 1.0, 0.25), 3.0) for i in range(3)]


# --- 形
def add_obj(name, me, coll, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    return ob


def mesh_from(name, verts, faces, mats=(), fmat=None, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats:
        me.materials.append(m.m)
    if fmat:
        me.polygons.foreach_set("material_index", fmat)
    if uvs:
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", [c for face in uvs for p in face for c in p])
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.update()
    return me


def box(name, x0, x1, y0, y1, z0, z1, mat, coll, bevel=0.0, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for v in bm.verts:
        v.co = Vector((v.co.x * (x1 - x0), v.co.y * (y1 - y0), v.co.z * (z1 - z0)))
    me = bpy.data.meshes.new(name)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=0.7)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat.m)
    return add_obj(name, me, coll, c, parent=parent)


def cyl(name, r, p0, p1, mat, coll, seg=24, r2=None, parent=None, bevel=0.0):
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2,
                          depth=(p1 - p0).length)
    if bevel:
        rim = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=3, affect="EDGES")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = abs(p.normal.z) < 0.98
    me.materials.append(mat.m)
    ob = add_obj(name, me, coll, (p0 + p1) / 2, parent=parent)
    ob.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler()
    return ob


def quad(name, corners, mat, coll, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    return add_obj(name, mesh_from(name, corners, [(0, 1, 2, 3)], [mat], uvs=[uv], smooth=False), coll)


def tube_mesh(name, pts, r, mat, seg=8):
    """点列に沿った細い管"""
    verts, faces = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        t = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        a = t.orthogonal().normalized()
        b = t.cross(a)
        rr = r * (0.2 if i in (0, n - 1) else 1.0)
        for j in range(seg):
            th = 2 * math.pi * j / seg
            verts.append(Vector(p) + (a * math.cos(th) + b * math.sin(th)) * rr)
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            faces.append((i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k, i * seg + k))
    return mesh_from(name, verts, faces, [mat])


def text3d(name, body, loc, size, mat, coll, rot, font=FONT_SERIF, extrude=0.004):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    if os.path.exists(font):
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = cu.align_y = "CENTER"
    cu.materials.append(mat.m)
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    # 和文フォントは指定サイズより小さく組まれるので、「国」の幅が size になるように拡大する
    cu.body = "国"
    dg.update()
    ref = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    xs = [v.co.x for v in ref.vertices]
    k = size * 0.9 / max(1e-6, max(xs) - min(xs))
    me.transform(Matrix.Diagonal((k, k, 1, 1)))
    bpy.data.objects.remove(tmp)
    return add_obj(name, me, coll, loc, rot)


def key(obj, path, frame, value=None, index=-1, interp="LINEAR"):
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        else:
            setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=frame)


def key_sock(s, frame, value):
    s.default_value = value
    s.keyframe_insert("default_value", frame=frame)


# ============================================================================
# 道場
# ============================================================================
RX0, RX1, RY0, RY1, RH = -5.4, 7.5, -7.0, 5.6, 3.6
quad("Floor", [(RX0, RY0, 0), (RX1, RY0, 0), (RX1, RY1, 0), (RX0, RY1, 0)], M_FLOOR, C_ROOM)
quad("WallBack", [(RX0, RY1, 0), (RX1, RY1, 0), (RX1, RY1, RH), (RX0, RY1, RH)], M_WALL, C_ROOM,
     uv=((0, 0), (8, 0), (8, 2.4), (0, 2.4)))
quad("WallLeft", [(RX0, RY0, 0), (RX0, RY1, 0), (RX0, RY1, RH), (RX0, RY0, RH)], M_WALL, C_ROOM,
     uv=((0, 0), (8, 0), (8, 2.4), (0, 2.4)))
quad("Ceiling", [(RX0, RY0, RH), (RX1, RY0, RH), (RX1, RY1, RH), (RX0, RY1, RH)], M_BEAM, C_ROOM)
# 奥の壁（Y+）: 障子の列
x = RX0 + 0.35
while x < RX1 - 1.2:
    quad("ShojiB", [(x, RY1 - 0.03, 0.12), (x + 1.05, RY1 - 0.03, 0.12), (x + 1.05, RY1 - 0.03, 2.35),
                    (x, RY1 - 0.03, 2.35)], M_SHOJI, C_ROOM)
    x += 1.08
    if int((x - RX0) / 1.08) % 3 == 0:
        box("PillarB", x + 0.03, x + 0.21, RY1 - 0.16, RY1, 0, RH, M_BEAM, C_ROOM, 0.008)
        x += 0.26
# 左の壁（X-）: 中央に掛け軸、両側に障子
for y0 in (-6.4, -5.3, -4.0, -2.9, 1.95, 3.05, 4.35):
    quad("ShojiL", [(RX0 + 0.03, y0, 0.12), (RX0 + 0.03, y0 + 1.05, 0.12), (RX0 + 0.03, y0 + 1.05, 2.35),
                    (RX0 + 0.03, y0, 2.35)], M_SHOJI, C_ROOM)
for y0 in (-4.18, -1.72, 1.72, 4.17):
    box("PillarL", RX0, RX0 + 0.16, y0 - 0.09, y0 + 0.09, 0, RH, M_BEAM, C_ROOM, 0.008)
quad("Scroll", [(RX0 + 0.05, -0.42, 0.75), (RX0 + 0.05, 0.42, 0.75), (RX0 + 0.05, 0.42, 2.85),
                (RX0 + 0.05, -0.42, 2.85)], M_SCROLL, C_ROOM)
for z in (0.75, 2.85):
    cyl("ScrollRod", 0.025, (RX0 + 0.06, -0.48, z), (RX0 + 0.06, 0.48, z), M_LACQ, C_ROOM, seg=12)
box("Alcove", RX0, RX0 + 0.5, -1.63, 1.63, 0, 0.16, M_LACQ, C_ROOM, 0.01)
for z0, z1 in ((2.35, 2.47), (3.42, 3.6)):
    box("LintelB", RX0, RX1, RY1 - 0.12, RY1, z0, z1, M_BEAM, C_ROOM)
    box("LintelL", RX0, RX0 + 0.12, RY0, RY1, z0, z1, M_BEAM, C_ROOM)
for bx in (-3.6, -1.2, 1.2, 3.6):
    box("CeilBeam", bx - 0.1, bx + 0.1, RY0, RY1, RH - 0.26, RH, M_BEAM, C_ROOM)

# ============================================================================
# 刀（1 つのメッシュ。s = 鍔元から切先への距離, u = 刃の方向, t = 厚み方向）
# ============================================================================
LANE_AXES = [  # (刃の向き, 厚みの向き)
    (Vector((-1, 0, 0)), Vector((0, 0, 1))),       # 刃がグローブを向く
    (Vector((0, 0, 1)), Vector((1, 0, 0))),        # 平がグローブを向く（刃は上）
    (Vector((1, 0, 0)), Vector((0, 0, 1))),        # 峰がグローブを向く（刃は反対側）
]


def build_katana(name, lane):
    e_dir, n_dir = LANE_AXES[lane]
    raw, faces, fmat, uvs, sharp = [], [], [], [], set()
    mats = [M_BLADE, M_BRASS, M_IRON, M_TSUKA]

    def loft(sections, mat, uv_fn, sharp_lines=False, cap=True):
        base, n = len(raw), len(sections[0][1])
        for s, pts in sections:
            raw.extend((s, u, t) for u, t in pts)
        for i in range(len(sections) - 1):
            for j in range(n):
                k = (j + 1) % n
                a, b = base + i * n, base + (i + 1) * n
                faces.append((a + j, b + j, b + k, a + k))
                fmat.append(mat)
                uvs.append([uv_fn(sections[i][0], j, 0), uv_fn(sections[i + 1][0], j, 0),
                            uv_fn(sections[i + 1][0], j, 1), uv_fn(sections[i][0], j, 1)])
                if sharp_lines:
                    sharp.add((a + j, b + j))
        if cap:
            for i in (0, len(sections) - 1):
                faces.append(tuple(base + i * n + j for j in range(n)))
                fmat.append(mat)
                uvs.append([(0.5, 0.5)] * n)

    # 刀身
    sec, NS, KIS = [], 72, 0.052
    for i in range(NS + 1):
        q = i / NS
        s = BL * (1 - (1 - q) ** 1.35)                 # 切先に向かって細かく
        w, th = width_at(s), BT * (1 - 0.28 * s / BL)
        q2 = clamp((s - (BL - KIS)) / KIS)
        f = max(0.0, 1 - q2 ** 2.1) ** 0.62
        ue = -0.5 * w + w * f
        ur = -0.5 * w + 0.40 * w * f
        tk = th * (0.10 + 0.90 * f ** 0.8)
        o = sori_at(s)
        sec.append((s, [(ue + o, 0), (ur + o, tk / 2), (-0.5 * w + o, tk * 0.36), (-0.53 * w + o, 0),
                        (-0.5 * w + o, -tk * 0.36), (ur + o, -tk / 2)]))
    vv = [0.0, 0.61, 0.985, 1.0, 0.985, 0.61, 0.0]
    loft(sec, 0, lambda s, j, d: (clamp(s / BL), vv[j + d]), sharp_lines=True)

    def oval(s, a, b, n=28, power=2.0, o=None):
        off = sori_at(s) if o is None else o
        pts = []
        for j in range(n):
            th = 2 * math.pi * j / n
            c, si = math.cos(th), math.sin(th)
            pts.append((off + a * math.copysign(abs(c) ** (2 / power), c),
                        b * math.copysign(abs(si) ** (2 / power), si)))
        return s, pts

    flat_uv = lambda s, j, d: (0.5, 0.5)
    w0 = width_at(0)
    loft([oval(s, w0 * 0.5 + g, BT * 0.5 + g * 1.3, power=5) for s, g in
          ((-0.001, 0.0018), (0.022, 0.0016), (0.026, 0.0008))], 1, flat_uv)              # はばき
    o0 = sori_at(0)
    loft([oval(s, a, a * 0.94, n=48, o=o0) for s, a in
          ((-0.0085, 0.036), (-0.0085, 0.0385), (-0.0075, 0.040), (-0.002, 0.040), (-0.001, 0.0385),
           (-0.001, 0.036))], 2, flat_uv)                                                 # 鍔
    loft([oval(s, 0.0205, 0.0150) for s in (-0.021, -0.0085)], 1, flat_uv)                # 縁
    sec = []
    for i in range(25):
        q = i / 24
        g = 1 - 0.10 * math.sin(math.pi * q)
        sec.append(oval(-0.021 - 0.234 * q, 0.0195 * g, 0.0142 * g, n=32))
    loft(sec, 3, lambda s, j, d: ((-s - 0.021) / 0.234, (j + d) / 32))                    # 柄
    loft([oval(s, 0.0200 * g, 0.0146 * g) for s, g in
          ((-0.255, 1), (-0.262, 1.0), (-0.267, 0.86), (-0.269, 0.6))], 1, flat_uv)       # 頭

    def place(s, u, t, d=0.0, slope=0.0):
        """slope は dx/dy。たわんだ場所で断面も一緒に傾ける"""
        p = Vector((0, SC - s, 0)) + e_dir * u + n_dir * t
        return Vector((p.x + d, p.y - p.x * slope, p.z))

    me = mesh_from(name, [place(*r) for r in raw], faces, mats, fmat, uvs)
    for ed in me.edges:
        a, b = ed.vertices
        if (a, b) in sharp or (b, a) in sharp:
            ed.use_edge_sharp = True
    if hasattr(me, "use_auto_smooth"):
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(60)
    ob = add_obj(name, me, C_LANE[lane], (0, LANE_Y[lane], Z0))
    return ob, raw, place


def bend_elastic(y):
    """両端支持のたわみ（中央 = 1）。支点の外側はまっすぐ"""
    if abs(y) <= SUP:
        a = math.pi * y / (2 * SUP)
        return math.cos(a), -math.pi / (2 * SUP) * math.sin(a)
    sl = -math.copysign(math.pi / (2 * SUP), y)
    return sl * (y - math.copysign(SUP, y)), sl


def bend_plastic(y):
    """曲がりぐせ。中央付近だけが折れるように曲がる（中央 = 1）"""
    r = 0.07
    h = math.hypot(SUP, r) - r
    g = math.hypot(y, r)
    return 1 - (g - r) / h, -y / g / h


KATANA = []
for i in range(3):
    ob, raw, place = build_katana(f"Katana{i + 1}", i)
    KATANA.append(ob)
    if i == 1:
        ob.shape_key_add(name="Basis")
        for nm, fn in (("Elastic", bend_elastic), ("Plastic", bend_plastic)):
            kb = ob.shape_key_add(name=nm)
            co = []
            for s, u, t in raw:
                d, sl = fn(SC - s)
                co.extend(place(s, u, t, d * 0.1, sl * 0.1))       # 値 1 = 中央で 10 cm
            kb.data.foreach_set("co", co)
        # たわみ中は弾性、戻るときに曲がりぐせへ入れ替わる
        ke, kp = ob.data.shape_keys.key_blocks["Elastic"], ob.data.shape_keys.key_blocks["Plastic"]
        kp.slider_min = ke.slider_min = -1
        kp.slider_max = ke.slider_max = 2
        for f in range(F2_HIT, F2_MAX + 32):
            tot = d2(f) / 0.1
            pl = 0.79 * sstep(F2_HIT + 8, F2_MAX, f)
            key(kp, "value", f, pl)
            key(ke, "value", f, tot - pl)
    elif i == 2:
        for f in range(F3_HIT, F3_MAX + 22):
            key(ob, "location", f, d3(f), index=0)


def sword_line(lane, u_fn, t_fn, s0, s1, n=40):
    e_dir, n_dir = LANE_AXES[lane]
    out = []
    for i in range(n + 1):
        s = lerp(s0, s1, i / n)
        out.append(Vector((0, SC - s, 0)) + e_dir * (u_fn(s) + sori_at(s)) + n_dir * t_fn(s))
    return out


# どの面を使うかを示す光
add_obj("UseEdge", tube_mesh("UseEdge", sword_line(0, lambda s: width_at(s) * 0.5 + 0.0006, lambda s: 0, 0.035, 0.645),
                             0.0016, G_EDGE[0]), C_LANE[0], (0, LANE_Y[0], Z0))
# 平は面なので、輪郭だけを光らせる（刃文が隠れないように）
a_ = sword_line(1, lambda s: width_at(s) * 0.47, lambda s: -BT * 0.18, 0.035, 0.63)
b_ = sword_line(1, lambda s: -width_at(s) * 0.50, lambda s: -BT * 0.42, 0.035, 0.63)
add_obj("UseFlat", tube_mesh("UseFlat", a_ + b_[::-1] + [a_[0]], 0.0013, G_EDGE[1]), C_LANE[1], (0, LANE_Y[1], Z0))
add_obj("UseSpine", tube_mesh("UseSpine", sword_line(2, lambda s: -width_at(s) * 0.53 - 0.0006, lambda s: 0, 0.035, 0.66),
                              0.0026, G_EDGE[2]), C_LANE[2], (0, LANE_Y[2], Z0))
add_obj("WarnEdge", tube_mesh("WarnEdge", sword_line(2, lambda s: width_at(s) * 0.5 + 0.0006, lambda s: 0, 0.035, 0.645),
                              0.0017, G_WARN), C_LANE[2], (0, LANE_Y[2], Z0))
# 実験2: 元のまっすぐな位置を示す線（破線）
ghost = []
for k in range(17):
    y0 = -0.42 + k * 0.05
    ob = add_obj(f"Ghost{k}", tube_mesh("GhostDash", [(0, y0, 0), (0, y0 + 0.015, 0), (0, y0 + 0.030, 0)], 0.0022, G_GHOST),
                 C_LANE[1], (0, LANE_Y[1], Z0 + 0.034))
for m, wins in ((G_EDGE[0], [(S3A + 4, S3B - 1, 0.75)]), (G_EDGE[1], [(S4A + 4, S4B - 1, 0.75)]),
                (G_EDGE[2], [(S5A + 4, S5B - 1, 0.75)]), (G_WARN, [(S5C + 6, S6 - 1, 0.9)]),
                (G_GHOST, [(F2_MAX + 8, F_END + 1, 0.8)])):
    key_sock(m.fac, 1, 0.0)
    for a, b, v in wins:
        key_sock(m.fac, a, 0.0)
        n = max(1, int((min(b, F_END) - a) // 8))
        for k in range(1, 4 * n):
            f = a + (b - a) * k / (4 * n)
            if f > F_END:
                break
            wob = 1.0 if m is G_GHOST else 0.62 + 0.38 * math.cos((f - a - 5) / 12 * 2 * math.pi)
            key_sock(m.fac, f, v * wob * min(1, (f - a) / 4, (b - f) / 3))
        if b <= F_END:
            key_sock(m.fac, b, 0.0)

# ============================================================================
# 台（両端を U 字の受けで支える）
# ============================================================================
for i, Y in enumerate(LANE_Y):
    C = C_LANE[i]
    box("StandBase", -0.16, 0.34, Y - 0.50, Y + 0.50, 0.0, 0.035, M_LACQ, C, 0.008)
    for sgn, s in ((1, SC - SUP), (-1, SC + SUP)):
        yy = Y + sgn * SUP
        if sgn > 0:
            hu, ht = 0.021, 0.016                       # 柄の半径
        else:
            hu, ht = width_at(s) * 0.53, BT * 0.40
        e_dir, _ = LANE_AXES[i]
        cx = e_dir.x * sori_at(s)
        cz = e_dir.z * sori_at(s)
        hx, hz = (ht, hu) if i == 1 else (hu, ht)
        gap = 0.004
        zb = Z0 + cz - hz - 0.002
        box("Post", -0.026 + cx, 0.026 + cx, yy - 0.026, yy + 0.026, 0.035, zb - 0.03, M_POST, C, 0.005)
        box("PostCap", -0.034 + cx, 0.034 + cx, yy - 0.030, yy + 0.030, zb - 0.034, zb - 0.004, M_BRASS, C, 0.004)
        box("ForkPad", cx - hx - gap, cx + hx + gap, yy - 0.022, yy + 0.022, zb - 0.006, zb, M_PAD, C, 0.001)
        for sx in (-1, 1):
            xa, xb = sorted((cx + sx * (hx + gap), cx + sx * (hx + gap + 0.013)))
            box("Fork", xa, xb, yy - 0.022, yy + 0.022, zb - 0.02, Z0 + cz + hz + 0.016, M_BRASS, C, 0.003)
        cyl("Brace", 0.014, (0.28, yy, 0.05), (0.02 + cx, yy, 0.82), M_LACQ, C, seg=12)

# ============================================================================
# グローブ（t = 先端からの距離, φ = 断面の角度）
# ============================================================================
PROF_A = curve([(0, 0.0), (0.004, 0.028), (0.012, 0.047), (0.028, 0.063), (0.055, 0.075), (0.095, 0.081), (0.140, 0.077),
                (0.185, 0.061), (0.212, 0.052), (0.224, 0.0535), (0.230, 0.0545), (0.238, 0.054), (0.300, 0.061),
                (0.310, 0.058)])
PROF_U = curve([(0, 0.0), (0.004, 0.026), (0.012, 0.044), (0.028, 0.060), (0.055, 0.073), (0.095, 0.079), (0.140, 0.071),
                (0.185, 0.053), (0.212, 0.046), (0.224, 0.0475), (0.230, 0.0485), (0.238, 0.048), (0.300, 0.054),
                (0.310, 0.051)])
PROF_D = curve([(0, 0.0), (0.004, 0.024), (0.012, 0.039), (0.028, 0.051), (0.055, 0.059), (0.095, 0.062), (0.140, 0.057),
                (0.185, 0.048), (0.212, 0.043), (0.224, 0.0445), (0.230, 0.0455), (0.238, 0.045), (0.300, 0.052),
                (0.310, 0.049)])
RINGS = [0.0, 0.0008, 0.002, 0.004, 0.007, 0.011, 0.016, 0.022] + [0.030 + 0.0095 * k for k in range(20)] + \
        [0.2165, 0.221, 0.2245, 0.228, 0.232, 0.236, 0.241, 0.250, 0.262, 0.275, 0.288, 0.300, 0.306, 0.310]
SEG = 48


def body_pt(t, phi, grow=0.0):
    n = 2.35
    c, s = math.cos(phi), math.sin(phi)
    a, b = PROF_A(t) + grow, (PROF_U(t) if s >= 0 else PROF_D(t)) + grow
    # 甲側の縫い目に沿った浅いくぼみ
    return Vector((-t, a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s)))


def ring_mat(t):
    return 0 if t < 0.2235 else (2 if t < 0.2315 else 1)


GLOVE_MATS = [M_RED, M_CUFF, M_PIPE, M_FOAM]


class Geo:
    def __init__(self):
        self.v, self.f, self.m, self.uv = [], [], [], []

    def grid(self, rows, mat_fn, uv_fn, closed=False):
        base, n = len(self.v), len(rows[0])
        for r in rows:
            self.v.extend(r)
        for i in range(len(rows) - 1):
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                self.f.append((base + i * n + j, base + (i + 1) * n + j, base + (i + 1) * n + k, base + i * n + k))
                self.m.append(mat_fn(i))
                self.uv.append([uv_fn(i, j), uv_fn(i + 1, j), uv_fn(i + 1, j + 1), uv_fn(i, j + 1)])


def add_shell(g, ph0, ph1, seg):
    rows = [[body_pt(t, lerp(ph0, ph1, j / seg)) for j in range(seg + 1)] for t in RINGS]
    g.grid(rows, lambda i: ring_mat((RINGS[i] + RINGS[i + 1]) / 2),
           lambda i, j: (lerp(ph0, ph1, j / seg) / math.pi, RINGS[i] * 7))


def add_tube(g, pts, r, mat, seg=6):
    rows, n = [], len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.orthogonal().normalized()
        b = t.cross(a)
        rows.append([p + (a * math.cos(2 * math.pi * j / seg) + b * math.sin(2 * math.pi * j / seg)) * r for j in range(seg)])
    g.grid(rows, lambda i: mat, lambda i, j: (j / seg, i * 0.1), closed=True)


def add_seams(g, upper):
    """縫い目（甲の両脇と、手のひら側）"""
    for ph in ((0.30 * math.pi, 0.70 * math.pi) if upper else (1.5 * math.pi,)):
        add_tube(g, [body_pt(0.020 + 0.0101 * k, ph, 0.0004) for k in range(20)], 0.0013, 2)


def add_thumb(g):
    path = [curve([(0, a), (0.35, b), (0.7, c), (1, d)]) for a, b, c, d in
            ((-0.200, -0.150, -0.095, -0.052), (-0.040, -0.066, -0.082, -0.080), (-0.036, -0.038, -0.043, -0.045))]
    rad = curve([(0, 0.022), (0.3, 0.028), (0.7, 0.0265), (0.86, 0.022), (0.95, 0.014), (0.985, 0.008), (1, 0.0005)])
    qs = [k / 22 for k in range(20)] + [0.93, 0.955, 0.975, 0.988, 0.996, 1.0]
    pts = [Vector((path[0](q), path[1](q), path[2](q))) for q in qs]
    rows = []
    for i, q in enumerate(qs):
        t = (pts[min(i + 1, len(qs) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector((0, 0, 1)).cross(t).normalized()
        b = t.cross(a)
        rows.append([pts[i] + (a * math.cos(2 * math.pi * j / 24) + b * math.sin(2 * math.pi * j / 24)) * rad(q)
                     for j in range(24)])
    g.grid(rows, lambda i: 0, lambda i, j: (j / 24, i * 0.06), closed=True)


def add_cut_face(g, side):
    """切り口（ウレタン）。手が入る空洞は少しくぼませる"""
    N = 22
    rows = []
    for t in RINGS:
        a = PROF_A(t)
        r = []
        for j in range(N + 1):
            v = -1 + 2 * j / N
            dep = 0.020 * sstep(0.125, 0.150, t) * (1 - sstep(0.38, 0.50, abs(v)))
            r.append(Vector((-t, a * v, side * dep)))
        rows.append(r)
    g.grid(rows, lambda i: 3, lambda i, j: (RINGS[i] / 0.31, j / N))


def glove_whole():
    g = Geo()
    add_shell(g, 0, 2 * math.pi, SEG)
    add_seams(g, True)
    add_seams(g, False)
    add_thumb(g)
    return g


def glove_half(upper):
    g = Geo()
    add_shell(g, 0 if upper else math.pi, math.pi if upper else 2 * math.pi, SEG // 2)
    add_seams(g, upper)
    if not upper:
        add_thumb(g)
    add_cut_face(g, 1 if upper else -1)
    return g


def squash(v, p, half_h, lam):
    """細い棒（刀）が深さ p までめり込んだときの変形"""
    if p <= 1e-5:
        return v
    x, y, z = v
    L = -p * math.exp(-max(0.0, abs(z) - half_h) / lam)
    m = 0.9 * p + 1e-4
    d = x - (L - m)
    if d > 0:
        x = L - m + m * (1 - math.exp(-d / m)) / (1 - math.exp(-(m - L) / m))
    t = -v.x
    bulge = 1 + 1.5 * p * math.exp(-((t - 0.075) / 0.06) ** 2)
    return Vector((x, y * bulge, z * bulge))


def split(v, p, kap, side):
    """刃が深さ p まで入ったときの、上下に開く変形。side = +1（上）/ -1（下）"""
    xi = v.x + p
    if xi <= 0:
        return v
    h = v.z * side
    th = kap * xi
    rx = -p + math.sin(th) / kap
    rz = (1 - math.cos(th)) / kap + (BT * 0.5 + 0.0012) * sstep(0, 0.016, xi)
    return Vector((rx - h * math.sin(th), v.y, side * (rz + h * math.cos(th))))


def key_states(ob, names, fn, frames):
    """形状キーを順番に並べ、fn(f) = 何番目の状態か（小数）に合わせてなめらかに切り替える"""
    kbs = [ob.data.shape_keys.key_blocks[n] for n in names]
    last = [None] * len(kbs)
    for f in frames:
        q = clamp(fn(f), 0, len(kbs))
        i, w = int(q), q - int(q)
        for k in range(len(kbs)):
            val = 0.0
            if k == i - 1:
                val = 1 - w
            if k == i:
                val = w
            if last[k] != val or f in (frames[0], frames[-1]):
                if last[k] is not None and last[k] != val:
                    key(kbs[k], "value", f - 1, last[k])
                key(kbs[k], "value", f, val)
                last[k] = val


ARMS = []
for i, Y in enumerate(LANE_Y):
    C = C_LANE[i]
    arm = add_obj(f"Arm{i + 1}", None, C, (X_REST, Y, Z0))
    ARMS.append(arm)
    for f in range(1, F_END + 1):
        if f in (1, F_END) or abs(XF[i](f) - XF[i](f - 1)) > 1e-7 or abs(XF[i](f + 1) - XF[i](f)) > 1e-7:
            key(arm, "location", f, XF[i](f), index=0)
    # グローブ本体
    g = glove_whole()
    ob = add_obj(f"Glove{i + 1}", mesh_from(f"Glove{i + 1}", g.v, g.f, GLOVE_MATS, g.m, g.uv), C, parent=arm)
    ob.shape_key_add(name="Basis")
    if i == 0:
        depths, hh, lam = [0.006, 0.012, CUT_START + 0.002], BT * 0.2, 0.020
    elif i == 1:
        depths, hh, lam = [0.010 * k for k in range(1, 6)], width_at(SC) * 0.5, 0.040
    else:
        depths, hh, lam = [0.012 * k for k in range(1, 7)], BT * 0.36, 0.036
    for k, p in enumerate(depths):
        kb = ob.shape_key_add(name=f"P{k + 1}")
        kb.data.foreach_set("co", [c for v in g.v for c in squash(v, p, hh, lam)])
    pf = [lambda f: x1(f) - X_EDGE, p2, p3][i]
    f_hit = [F1_HIT, F2_HIT, F3_HIT][i]
    f_to = [F1_CUT, F2_MAX + 20, F3_MAX + 20][i]
    key_states(ob, [f"P{k + 1}" for k in range(len(depths))],
               lambda f: max(0.0, pf(f)) / depths[0] if f >= f_hit else 0.0, range(f_hit - 1, f_to + 1))
    if i == 0:
        key(ob, "hide_render", 1, False)
        key(ob, "hide_render", F1_CUT, True)
        # 切れたあとの上下 2 枚
        NP = 14
        states = [(lerp(CUT_START, CUT_MAX, k / (NP - 1)), 4.0) for k in range(NP)] + [(CUT_MAX, 5.4)]
        for side in (1, -1):
            h = glove_half(side > 0)
            hb = add_obj("HalfUp" if side > 0 else "HalfDown",
                         mesh_from("Half", h.v, h.f, GLOVE_MATS, h.m, h.uv), C, parent=arm)
            hb.shape_key_add(name="Basis")
            for k, (p, kap) in enumerate(states):
                kb = hb.shape_key_add(name=f"C{k + 1:02d}")
                kb.data.foreach_set("co", [c for v in h.v for c in split(v, p, kap, side)])

            def q_of(f):
                p = x1(f) - X_EDGE
                q = 1 + (NP - 1) * (p - CUT_START) / (CUT_MAX - CUT_START)
                if f > F1_END:
                    q = NP + (k1(f) - 4.0) / 1.4
                return q
            key_states(hb, [f"C{k + 1:02d}" for k in range(len(states))], q_of, range(F1_CUT - 1, F1_END + 40))
            key(hb, "hide_render", 1, True)
            key(hb, "hide_render", F1_CUT, False)
    # 手首の取り付け部とロッド
    cyl("Mount", 0.047, (-0.306, 0, 0), (-0.330, 0, 0), M_DARK, C, seg=32, parent=arm, bevel=0.004)
    cyl("Collar", 0.034, (-0.330, 0, 0), (-0.352, 0, 0), M_ACC, C, seg=24, parent=arm, bevel=0.003)
    cyl("Rod", 0.019, (-0.352, 0, 0), (-1.36, 0, 0), M_CHROME, C, seg=24, parent=arm)
    # パンチマシン本体
    cyl("Barrel", 0.062, (-1.60, Y, Z0), (-1.375, Y, Z0), M_BODY, C, seg=36, bevel=0.006)
    cyl("BarrelRing", 0.070, (-1.40, Y, Z0), (-1.365, Y, Z0), M_ACC, C, seg=36, bevel=0.005)
    box("Machine", -2.36, -1.58, Y - 0.21, Y + 0.21, Z0 - 0.26, Z0 + 0.20, M_BODY, C, 0.018)
    box("SidePanel", -2.28, -1.68, Y - 0.218, Y + 0.218, Z0 - 0.17, Z0 + 0.10, M_ACC, C, 0.008)
    box("FrontPlate", -1.60, -1.572, Y - 0.17, Y + 0.17, Z0 - 0.20, Z0 + 0.15, M_DARK, C, 0.008)
    for by in (-0.14, 0.14):
        for bz in (-0.17, 0.12):
            cyl("Bolt", 0.012, (-1.575, Y + by, Z0 + bz), (-1.562, Y + by, Z0 + bz), M_CHROME, C, seg=6)
    cyl("Tank", 0.075, (-2.28, Y, Z0 + 0.285), (-1.72, Y, Z0 + 0.285), M_CHROME, C, seg=32, bevel=0.03)
    for tx in (-2.18, -1.82):
        box("TankClamp", tx - 0.018, tx + 0.018, Y - 0.082, Y + 0.082, Z0 + 0.19, Z0 + 0.368, M_DARK, C, 0.006)
    box("Column", -2.20, -1.74, Y - 0.15, Y + 0.15, 0.05, Z0 - 0.25, M_BODY, C, 0.012)
    box("MachineBase", -2.55, -1.45, Y - 0.32, Y + 0.32, 0.0, 0.055, M_DARK, C, 0.010)
    add_obj("LedLamp", bpy.data.meshes.new_from_object(cyl("LedTmp", 0.020, (0, 0, 0), (0.014, 0, 0), M_LED[i], C, seg=20)),
            C, (-1.572, Y + 0.11, Z0 + 0.03), rot=(0, math.radians(90), 0))
    bpy.data.objects.remove(bpy.data.objects["LedTmp"])
    led = M_LED[i].em
    for f, col in ((1, (0.1, 1.0, 0.25, 1)), (F_GO[i] - 26, (1.0, 0.55, 0.05, 1)), (F_GO[i] - 6, (1.0, 0.08, 0.04, 1))):
        led.inputs["Color"].default_value = col
        led.inputs["Color"].keyframe_insert("default_value", frame=f)
    text3d("MachineName", "PUNCH", (-1.98, Y - 0.2195, Z0 - 0.035), 0.135, M_DARK, C, (math.radians(90), 0, 0),
           font=FONT_SANS, extrude=0.002)
    # レーンの札
    box("Sign", 0.545, 0.565, Y - 0.12, Y + 0.12, 0.02, 0.40, M_PLATE, C, 0.004)
    box("SignFoot", 0.50, 0.61, Y - 0.14, Y + 0.14, 0.0, 0.025, M_LACQ, C, 0.004)
    text3d("SignText", "一二三"[i], (0.567, Y, 0.21), 0.19, M_INK, C, (math.radians(90), 0, math.radians(90)))

# ============================================================================
# 飛び散るウレタンと革のかけら（実験1）
# ============================================================================
CRUMB_ME = []
for k in range(4):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co *= 0.75 + 0.55 * noise.noise(v.co * 1.7 + Vector((k * 9.1, 0, 0)))
    me = bpy.data.meshes.new(f"Crumb{k}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append((M_CRUMB if k < 3 else M_RED).m)
    CRUMB_ME.append(me)
Y1 = LANE_Y[0]
for k in range(84):
    f0 = int(lerp(F1_CUT, F1_END + 2, random.random() ** 0.9))
    big = random.random() < 0.18
    ob = add_obj(f"Crumb{k}", CRUMB_ME[random.choice((0, 1, 2, 0, 1, 2, 3))], C_LANE[0])
    sz = random.uniform(0.0065, 0.0105) if big else random.uniform(0.0022, 0.0055)
    ob.scale = (sz, sz * random.uniform(0.6, 1), sz * random.uniform(0.6, 1))
    side = random.choice((1, -1))
    p = Vector((X_EDGE + random.uniform(0.0, 0.05), Y1 + random.uniform(-0.072, 0.072), Z0 + side * random.uniform(0.006, 0.014)))
    vel = Vector((random.uniform(0.0015, 0.0085), random.uniform(-0.0038, 0.0038), side * random.uniform(0.0004, 0.0042) + 0.0012))
    r0 = Vector([random.uniform(0, 6.28) for _ in range(3)])
    w = Vector([random.uniform(-0.16, 0.16) for _ in range(3)])
    key(ob, "hide_render", 1, True)
    key(ob, "hide_render", f0, False)
    for f in range(f0, S4A + 2, 2):
        u = f - f0
        drag = (1 - math.exp(-u * 0.022)) / 0.022
        ob.location = p + vel * drag + Vector((0, 0, -0.5 * 6.0e-5 * u * u))
        ob.rotation_euler = r0 + w * u
        key(ob, "location", f)
        key(ob, "rotation_euler", f)
    # まとめのカットでは床に落ちている
    ob.location = (random.gauss(0.16, 0.22), Y1 + random.gauss(0, 0.20), 0.036 + sz * 0.5)
    if not (-0.15 < ob.location.x < 0.33 and abs(ob.location.y - Y1) < 0.49):
        ob.location.z = sz * 0.5
    key(ob, "location", S6 - 1)

# ============================================================================
# レーンの表示・非表示（そのカットで使うレーンだけ描く）
# ============================================================================
SHOW = [((1, S4A),), ((S4A, S5A),), ((S5A, S6),)]


def key_visible(ob, wins):
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=1)
    for a, b in wins:
        ob.hide_render = False
        ob.keyframe_insert("hide_render", frame=a)
        if b <= F_END:
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=b)
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=S6)


for i in range(3):
    for ob in C_LANE[i].objects:
        if ob.type == "MESH" and not (ob.animation_data and ob.animation_data.action
                                      and ob.animation_data.action.fcurves.find("hide_render")):
            key_visible(ob, SHOW[i])
# かけらと実験1のグローブは独自の表示キーを持つので、他レーンのカットの間だけ隠す
for ob in C_LANE[0].objects:
    if ob.name.startswith(("Crumb", "Half")):
        key(ob, "hide_render", S4A, True)
        key(ob, "hide_render", S6, False)

# ============================================================================
# 照明
# ============================================================================


def light(name, kind, loc, tgt, energy, color, coll=C_LIGHT, shadow=False, **kw):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, color
    ld.use_shadow = shadow
    setp(ld, **kw)
    ob = add_obj(name, ld, coll, loc)
    ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


for i, Y in enumerate(LANE_Y):
    a = light(f"Key{i + 1}", "SPOT", (0.35, Y - 1.5, 3.25), (-0.35, Y, 0.95), 210, (1.0, 0.90, 0.76), shadow=True,
              spot_size=math.radians(76), spot_blend=0.7, shadow_soft_size=0.10, shadow_buffer_clip_start=0.5,
              use_contact_shadow=False)
    b = light(f"Rim{i + 1}", "AREA", (-0.5, Y + 1.7, 2.3), (-0.15, Y, 1.1), 46, (0.70, 0.84, 1.0), size=1.0,
              specular_factor=0.7)
    c = light(f"Front{i + 1}", "AREA", (1.7, Y - 0.5, 1.9), (-0.2, Y, 1.05), 20, (1.0, 0.95, 0.88), size=1.2)
    for ob in (a, b, c):
        key_visible(ob, SHOW[i])
light("ShojiGlowB", "AREA", (0.5, 5.2, 1.6), (0.5, 0, 0.8), 190, (1.0, 0.82, 0.58), shape="RECTANGLE", size=9, size_y=2.2,
      specular_factor=0.22)
light("ShojiGlowL", "AREA", (-5.0, 0, 1.6), (0, 0, 0.6), 120, (1.0, 0.82, 0.58), shape="RECTANGLE", size=8, size_y=2.2,
      specular_factor=0.22)
light("AlcoveSpot", "SPOT", (-3.6, 0, 3.2), (RX0, 0, 1.8), 110, (1.0, 0.88, 0.70), spot_size=math.radians(58), spot_blend=0.8)
# 当たった瞬間の閃光
for i, (Y, f0, e) in enumerate(((LANE_Y[0], F1_CUT, 9), (LANE_Y[1], F2_HIT + 1, 8), (LANE_Y[2], F3_HIT + 1, 12))):
    fl = light(f"Flash{i + 1}", "POINT", (-0.10, Y - 0.35, Z0 + 0.22), (0, Y, Z0), 0, (1.0, 0.93, 0.82), shadow_soft_size=0.2)
    for f, v in ((f0 - 2, 0), (f0, e), (f0 + 3, e * 0.35), (f0 + 9, 0)):
        key(fl.data, "energy", f, v)

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.055, 0.042, 0.034, 1)
bg.inputs["Strength"].default_value = 1.0


# ============================================================================
# カメラ
# ============================================================================
def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def path(keys):
    """[(frame, 位置, 注視点), ...] をなめらかに補間"""
    fs = [k[0] for k in keys]
    cs = [[curve([(f, k[j][a]) for f, k in zip(fs, keys)]) for a in range(3)] for j in (1, 2)]
    return lambda f: (Vector([c(f) for c in cs[0]]), Vector([c(f) for c in cs[1]]))


def shake(hits):
    """hits = [(frame, 強さ[m]), ...] 当たった瞬間の画面の揺れ"""
    def fn(f):
        o = Vector((0, 0, 0))
        for f0, amp in hits:
            u = f - f0
            if 0 <= u < 26:
                a = amp * math.exp(-u / 6.5)
                o += Vector((a * 0.4 * math.sin(u * 2.3), a * 0.3 * math.cos(u * 1.9), a * math.sin(u * 2.9 + 0.6)))
        return o
    return fn


def make_cam(name, lens, f0, f1, pose, fstop=None, focus=None, shk=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.03, 60
    ob = add_obj(name, cd, C_CAM)
    ob.rotation_mode = "QUATERNION"
    prev = None
    for f in range(f0, f1 + 1):
        loc, tgt = pose(f)
        q = (tgt - loc).to_track_quat("-Z", "Y")
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q
        if shk:
            loc = loc + shk(f)
        ob.location, ob.rotation_quaternion = loc, q
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_quaternion", frame=f)
        if fstop:
            cd.dof.focus_distance = (Vector(focus(f)) - loc).length if focus else (tgt - loc).length
            cd.dof.keyframe_insert("focus_distance", frame=f)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
    mk = scene.timeline_markers.new(name, frame=f0)
    mk.camera = ob
    return ob


YA, YB, YC = LANE_Y
V = Vector
cam1 = make_cam("Cam1_Title", 35, S1, S2 - 1,
                path([(1, (0.74, YA - 0.62, 1.54), (-0.26, YA + 0.13, 1.14)),
                      (S2, (0.52, YA - 0.22, 1.38), (-0.36, YA + 0.17, 1.14))]),
                fstop=4.0, focus=lambda f: V((lerp(-0.02, -0.80, ease((f - 42) / 34)), YA, Z0)))
cam2 = make_cam("Cam2_Setup", 32, S2, S3A - 1,
                path([(S2, (0.70, YA - 2.35, 1.62), (-0.72, YA, 1.00)), (S3A, (0.25, YA - 2.15, 1.50), (-0.72, YA, 1.02))]))
cam3a = make_cam("Cam3a_Edge", 60, S3A, S3B - 1,
                 path([(S3A, (-0.46, YA - 0.52, 1.30), (-0.02, YA - 0.04, 1.115)),
                       (S3B, (-0.40, YA - 0.34, 1.23), (-0.02, YA + 0.03, 1.12))]), fstop=5.0)
cam3b = make_cam("Cam3b_Cut", 42, S3B, S4A - 1,
                 path([(S3B, (0.52, YA - 1.16, 1.36), (-0.20, YA, 1.13)),
                       (F1_CUT, (0.56, YA - 0.98, 1.36), (-0.08, YA, 1.13)),
                       (F1_END, (0.72, YA - 0.78, 1.36), (0.03, YA, 1.13)),
                       (S4A, (0.88, YA - 0.55, 1.33), (0.05, YA, 1.13))]),
                 fstop=8, focus=lambda f: V((min(0.02, x1(f) - 0.05), YA - 0.05, Z0)), shk=shake([(F1_CUT, 0.006)]))
cam4a = make_cam("Cam4a_Flat", 60, S4A, S4B - 1,
                 path([(S4A, (-0.50, YB - 0.50, 1.26), (-0.01, YB - 0.05, 1.12)),
                       (S4B, (-0.46, YB - 0.30, 1.21), (-0.01, YB + 0.02, 1.12))]), fstop=5.0)
cam4b = make_cam("Cam4b_Bend", 40, S4B, S5A - 1,
                 path([(S4B, (0.72, YB - 0.98, 1.62), (-0.16, YB, 1.09)),
                       (F2_MAX, (0.76, YB - 0.74, 1.74), (0.0, YB, 1.09)),
                       (S5A, (0.62, YB - 0.58, 1.92), (0.02, YB + 0.01, 1.09))]),
                 fstop=8, shk=shake([(F2_HIT, 0.010), (F2_MAX - 4, 0.004)]))
cam5a = make_cam("Cam5a_Spine", 60, S5A, S5B - 1,
                 path([(S5A, (-0.46, YC - 0.52, 1.30), (0.0, YC - 0.04, 1.115)),
                       (S5B, (-0.40, YC - 0.34, 1.23), (0.0, YC + 0.03, 1.12))]), fstop=5.0)
cam5b = make_cam("Cam5b_Stop", 42, S5B, S5C - 1,
                 path([(S5B, (0.40, YC - 1.12, 1.36), (-0.20, YC, 1.13)),
                       (F3_HIT, (0.46, YC - 0.92, 1.36), (-0.07, YC, 1.13)),
                       (S5C, (0.58, YC - 0.72, 1.36), (-0.05, YC, 1.13))]),
                 fstop=8, shk=shake([(F3_HIT, 0.012)]))
cam5c = make_cam("Cam5c_POV", 32, S5C, S6 - 1,
                 path([(S5C, (0.72, YC - 0.10, 1.26), (-0.10, YC, 1.13)), (S6, (0.36, YC, 1.19), (-0.10, YC, 1.12))]),
                 fstop=5.0, focus=lambda f: V((0.03, YC, Z0)))
cam6 = make_cam("Cam6_Summary", 32, S6, F_END,
                path([(S6, (3.5, 0.0, 1.95), (-0.30, 0, 1.00)), (S6 + 40, (4.3, 0.0, 2.10), (-0.30, 0, 1.02)),
                      (F_END, (4.6, 0.0, 2.15), (-0.30, 0, 1.03))]))
scene.camera = cam1

# 補間はすべて直線（毎フレームのキーなので、行き過ぎを防ぐ）
for act in bpy.data.actions:
    for fc in act.fcurves:
        mode = "CONSTANT" if fc.data_path == "hide_render" or act.name.startswith("Led") else "LINEAR"
        for kpnt in fc.keyframe_points:
            kpnt.interpolation = mode

# ============================================================================
# レンダリング設定
# ============================================================================
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:                           # Blender 4.2〜4.5
    scene.render.engine = "BLENDER_EEVEE_NEXT"
setp(scene.eevee, taa_render_samples=8, use_gtao=True, gtao_distance=0.25,
     use_bloom=True, bloom_threshold=1.0, bloom_intensity=0.05, bloom_radius=5.0,
     use_soft_shadows=True, shadow_cube_size="1024", use_shadow_high_bitdepth=True,
     use_ssr=False, use_motion_blur=False, bokeh_max_size=60)
scene.view_settings.view_transform = "AgX"
setp(scene.view_settings, look="AgX - Medium High Contrast", exposure=0.0)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15
scene.render.filepath = "//frames/"

# ============================================================================
# 編集シーン（字幕・ゲージ）
# ============================================================================
exec(compile(open(os.path.join(HERE, "captions.py"), encoding="utf-8").read(), "captions.py", "exec"))

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("SAVED", OUT, "x_edge %.4f x_flat %.4f x_spine %.4f" % (X_EDGE, X_FLAT, X_SPINE))
print("FRAMES", dict(F1_HIT=F1_HIT, F1_CUT=F1_CUT, F1_END=F1_END, F2_HIT=F2_HIT, F2_MAX=F2_MAX, F3_HIT=F3_HIT, F3_MAX=F3_MAX))
