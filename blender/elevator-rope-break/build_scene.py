"""
エレベーターのワイヤー（主ロープ）が切れたらどうなるか — 30 秒解説アニメーション
シーン構築スクリプト（Blender 4.0 で動作確認）

使い方:
    blender -b -P build_scene.py -- --out elevator_rope_break.blend

作られるもの:
    シーン「Elevator3D」 … 3D シーン本体（カメラ 7 台・720 フレーム分のアニメーション）
    シーン「Edit」       … 字幕・速度ゲージ・効果音を重ねる動画編集（VSE）用シーン
                            （//frames/0001.png … に書き出した連番画像を読み込む）

座標系: X = 左右, Y = 奥行き（カメラは -Y 側から +Y を見る）, Z = 上, 単位 m
時間  : 24 fps, 1〜720 フレーム（30 秒）
"""

import bpy
import bmesh
import math
import random
import sys
import os
from mathutils import Vector, Euler

# ----------------------------------------------------------------------------
# 引数
# ----------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath("elevator_rope_break.blend")
if "--out" in argv:
    OUT = os.path.abspath(argv[argv.index("--out") + 1])

FONT_JP = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FPS = 24
F_END = 720
random.seed(20261210)

# ----------------------------------------------------------------------------
# タイムライン（フレーム）
# ----------------------------------------------------------------------------
F_RISE0, F_RISE1 = 20, 110          # かごが 2F → 4F へ上昇
SNAP = [257, 250, 254, 170]         # ロープ i が切れるフレーム（index 3 が最初に 1 本だけ切れる）
F_FALL = 258                        # 全ロープ破断 → 落下開始
T_FREE = 107                        # 自由落下の長さ（フレーム）→ f365 で非常止めが効き始める
T_BRAKE = 60                        # 制動の長さ → f425 で停止
F_TRIP = 350                        # 調速機（ガバナー）がトリップ
F_ENGAGE = F_FALL + T_FREE          # 365
F_STOP = F_ENGAGE + T_BRAKE         # 425

# 落下（スローモーション表示上の）加速度 [m/frame^2]: 107 フレームで 2.0 m 落ちる
A_FALL = 2 * 2.0 / T_FREE ** 2
V_ENGAGE = A_FALL * T_FREE
DEC = V_ENGAGE / T_BRAKE

# ----------------------------------------------------------------------------
# 寸法
# ----------------------------------------------------------------------------
FLOORS = [0.0, 3.0, 6.0, 9.0]       # 1F〜4F の床レベル
SHEAVE_Z = 14.0                     # 巻上機の綱車（シーブ）中心高さ
SHEAVE_R = 0.525
SHEAVE_Y = 0.525
CW_Y = 1.05                         # つり合いおもりの Y 位置
HITCH = 2.99                        # かご床から主ロープ取付け端までの高さ
CW_HITCH = 2.65                     # おもり下端からロープ取付け端までの高さ
CW_C = 9.8                          # cw_bottom = CW_C - car_z（ロープでつながっている間）
CW_BUF_TOP = -0.5                   # おもり用緩衝器の上端
ROPE_X = [-0.105, -0.035, 0.035, 0.105]
ROPE_R = 0.013
GOV_X, GOV_Y, GOV_Z, GOV_R = 1.2, -0.55, 13.8, 0.22
SLAB_Z = 13.0                       # 機械室の床


# ----------------------------------------------------------------------------
# 運動（すべてフレームの関数として定義し、毎フレーム焼き込む）
# ----------------------------------------------------------------------------
def setp(obj, **kw):
    """Blender のバージョン差で存在しないプロパティは無視して設定する"""
    for k, v in kw.items():
        if hasattr(obj, k):
            try:
                setattr(obj, k, v)
            except (TypeError, AttributeError):
                pass


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(u):
    u = clamp(u)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def car_z(f):
    if f < F_RISE0:
        return 3.0
    if f <= F_RISE1:
        return 3.0 + 6.0 * ease((f - F_RISE0) / (F_RISE1 - F_RISE0))
    if f < F_FALL:
        z = 9.0
        # ロープが切れるたびに残りのロープが伸びて、かごがわずかに揺れる
        for s, amp in ((170, 0.03), (250, 0.035), (254, 0.04)):
            if f >= s:
                t = f - s
                z -= amp * math.exp(-t / 7.0) * math.sin(2 * math.pi * t / 9.0)
        return z
    t = f - F_FALL
    if t <= T_FREE:
        return 9.0 - 0.5 * A_FALL * t * t
    z1 = 9.0 - 0.5 * A_FALL * T_FREE ** 2
    tb = min(t - T_FREE, T_BRAKE)
    return z1 - (V_ENGAGE * tb - 0.5 * DEC * tb * tb)


def car_speed(f):
    """落下速度 [m/frame]（下向き正）"""
    t = f - F_FALL
    if t <= 0:
        return 0.0
    if t <= T_FREE:
        return A_FALL * t
    tb = t - T_FREE
    return max(0.0, V_ENGAGE - DEC * tb)


CAR_STOP_Z = car_z(F_STOP)
CW_FALL_BOTTOM0 = CW_C - 9.0        # 0.8
T_CW_HIT = math.sqrt(2 * (CW_FALL_BOTTOM0 - CW_BUF_TOP) / A_FALL)
V_CW_HIT = A_FALL * T_CW_HIT


def cw_bottom(f):
    if f < F_FALL:
        return CW_C - car_z(min(f, F_RISE1 + 1)) if f <= F_RISE1 else CW_C - 9.0
    t = f - F_FALL
    if t <= T_CW_HIT:
        return CW_FALL_BOTTOM0 - 0.5 * A_FALL * t * t
    # 緩衝器（ばね）に当たって沈み込み、少し跳ね返って落ち着く
    th = t - T_CW_HIT
    w = 2 * math.pi / 14.0
    td = 7.0
    eq = -0.06
    B = (-V_CW_HIT - eq / td) / w
    u = eq + math.exp(-th / td) * (-eq * math.cos(w * th) + B * math.sin(w * th))
    return CW_BUF_TOP + u


def cw_drop(f):
    return 0.0 if f < F_FALL else CW_FALL_BOTTOM0 - cw_bottom(f)


# ----------------------------------------------------------------------------
# 初期化
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
scene = bpy.context.scene
scene.name = "Elevator3D"
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, F_END
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100

COLL = scene.collection


def new_coll(name):
    c = bpy.data.collections.new(name)
    COLL.children.link(c)
    return c


C_BUILD = new_coll("Building")
C_CAR = new_coll("Car")
C_CW = new_coll("Counterweight")
C_MACH = new_coll("MachineRoom")
C_ROPE = new_coll("Ropes")
C_PIT = new_coll("Pit")
C_FX = new_coll("FX")
C_CAM = new_coll("Cameras")
C_LIGHT = new_coll("Lights")


# ----------------------------------------------------------------------------
# マテリアル
# ----------------------------------------------------------------------------
def make_mat(name, color, metallic=0.0, rough=0.5, emit=None, emit_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
        m.shadow_method = "NONE"
        m.show_transparent_back = False
    m.diffuse_color = (*color, 1)
    return m


def make_emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    m.shadow_method = "NONE"
    return m


def make_concrete(name, c1, c2, scale=3.0, bump=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 3.0
    n.inputs["Roughness"].default_value = 0.6
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*c1, 1)
    r.color_ramp.elements[1].color = (*c2, 1)
    r.color_ramp.elements[0].position = 0.35
    r.color_ramp.elements[1].position = 0.7
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = bump
    bm.inputs["Distance"].default_value = 0.02
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(n.outputs["Fac"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (*c1, 1)
    return m


M_CONC = make_concrete("Concrete", (0.32, 0.31, 0.30), (0.46, 0.45, 0.43))
M_SECTION = make_concrete("ConcreteSection", (0.30, 0.30, 0.31), (0.40, 0.40, 0.41), scale=6, bump=0.1)
M_RAIL = make_mat("RailSteel", (0.55, 0.56, 0.58), metallic=1.0, rough=0.32)
M_STEEL_DARK = make_mat("SteelDark", (0.12, 0.12, 0.13), metallic=0.8, rough=0.45)
M_BRACKET = make_mat("Bracket", (0.20, 0.22, 0.24), metallic=0.5, rough=0.5)
M_CAB = make_mat("CabPaint", (0.72, 0.71, 0.68), metallic=0.0, rough=0.35)
M_DOOR = make_mat("Stainless", (0.75, 0.76, 0.78), metallic=1.0, rough=0.22)
M_SLING = make_mat("SlingFrame", (0.16, 0.17, 0.19), metallic=0.3, rough=0.5)
M_CW = make_mat("CWBlock", (0.20, 0.21, 0.22), metallic=0.2, rough=0.6)
M_CW_FRAME = make_mat("CWFrame", (0.30, 0.30, 0.10), metallic=0.2, rough=0.5)
M_ROPE = make_mat("WireRope", (0.30, 0.30, 0.31), metallic=1.0, rough=0.38,
                  emit=(0.15, 0.7, 1.0), emit_strength=0.0)
M_MACHINE = make_mat("MachineGreen", (0.13, 0.30, 0.26), metallic=0.1, rough=0.4)
M_SHEAVE = make_mat("SheaveSteel", (0.45, 0.46, 0.48), metallic=1.0, rough=0.3)
M_MARK = make_mat("MarkerOrange", (1.0, 0.35, 0.05), metallic=0.0, rough=0.4)
M_GOV = make_mat("GovernorRed", (0.55, 0.02, 0.015), metallic=0.2, rough=0.35,
                 emit=(1.0, 0.25, 0.08), emit_strength=0.0)
M_GOV_ROPE = make_mat("GovRope", (0.35, 0.35, 0.36), metallic=1.0, rough=0.4)
M_SAFETY = make_mat("SafetyGear", (0.95, 0.38, 0.05), metallic=0.3, rough=0.35,
                    emit=(1.0, 0.45, 0.05), emit_strength=0.0)
M_SAFETY_GHOST = make_mat("SafetyGearGhost", (0.95, 0.45, 0.10), metallic=0.0, rough=0.3,
                          emit=(1.0, 0.45, 0.05), emit_strength=0.0, alpha=0.22)
M_WEDGE = make_mat("Wedge", (0.85, 0.85, 0.88), metallic=1.0, rough=0.25,
                   emit=(1.0, 0.9, 0.5), emit_strength=0.0)
M_BUFFER = make_mat("BufferYellow", (0.95, 0.72, 0.05), metallic=0.1, rough=0.4,
                    emit=(1.0, 0.65, 0.0), emit_strength=0.0)
M_PANEL = make_mat("Panel", (0.55, 0.56, 0.57), metallic=0.3, rough=0.45)
M_LABEL = make_emit_mat("LabelWhite", (0.95, 0.95, 0.95), 1.2)
M_LABEL_Y = make_emit_mat("LabelYellow", (1.0, 0.78, 0.15), 2.0)
M_LAMP = make_emit_mat("Lamp", (1.0, 0.92, 0.8), 12.0)
M_LED_G = make_emit_mat("LedGreen", (0.1, 1.0, 0.3), 8.0)
M_LED_R = make_emit_mat("LedRed", (1.0, 0.1, 0.05), 8.0)
M_SPARK = make_emit_mat("Spark", (1.0, 0.5, 0.12), 25.0)
M_STRIPE = make_mat("FloorLine", (0.9, 0.75, 0.1), rough=0.5)


# ----------------------------------------------------------------------------
# メッシュ・オブジェクト作成ヘルパー
# ----------------------------------------------------------------------------
def box_mesh(name, sx, sy, sz):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bm.to_mesh(me)
    bm.free()
    return me


def cyl_mesh(name, r, depth, seg=32, r2=None, top_origin=False, axis="Z"):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=r if r2 is None else r2, depth=depth)
    for v in bm.verts:
        if top_origin:
            v.co.z -= depth / 2
        if axis == "X":
            v.co = Vector((v.co.z, v.co.y, -v.co.x))
        elif axis == "Y":
            v.co = Vector((v.co.x, v.co.z, -v.co.y))
    for fc in bm.faces:
        fc.smooth = len(fc.verts) == 4
    bm.to_mesh(me)
    bm.free()
    if hasattr(me, "use_auto_smooth"):      # Blender 4.0 まで（4.1 以降は面のスムーズ設定だけで OK）
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(40)
    return me


def put(name, me, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0), coll=None):
    o = bpy.data.objects.new(name, me)
    (coll or COLL).objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if mat is not None and me is not None:
        me.materials.append(mat)
    if parent is not None:
        o.parent = parent
    return o


def box(name, size, loc, mat, parent=None, coll=None, bevel=0.0, rot=(0, 0, 0)):
    o = put(name, box_mesh(name, *size), loc, mat, parent, rot, coll)
    if bevel > 0:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    return o


def box_span(name, x0, x1, y0, y1, z0, z1, mat, parent=None, coll=None, bevel=0.0):
    return box(name, (x1 - x0, y1 - y0, z1 - z0),
               ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, parent, coll, bevel)


def cyl(name, r, depth, loc, mat, parent=None, coll=None, axis="Z", seg=32, rot=(0, 0, 0)):
    return put(name, cyl_mesh(name, r, depth, seg=seg, axis=axis), loc, mat, parent, rot, coll)


def empty(name, loc=(0, 0, 0), parent=None, coll=None):
    o = bpy.data.objects.new(name, None)
    (coll or COLL).objects.link(o)
    o.location = loc
    o.empty_display_size = 0.3
    if parent is not None:
        o.parent = parent
    return o


def torus(name, R, r, loc, mat, parent=None, coll=None, rot=(0, 0, 0), seg=(48, 12)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r,
                                     major_segments=seg[0], minor_segments=seg[1])
    o = bpy.context.active_object
    o.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    (coll or COLL).objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent is not None:
        o.parent = parent
    return o


JP_FONT = bpy.data.fonts.load(FONT_JP) if os.path.exists(FONT_JP) else None


def text3d(name, body, loc, size, mat, coll=None, rot=(math.radians(90), 0, 0), align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = 0.005
    if JP_FONT:
        cu.font = JP_FONT
    o = put(name, cu, loc, mat, None, rot, coll)
    return o


def spring(name, radius, height, turns, wire, mat, loc, parent=None, coll=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = wire
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    n = int(turns * 24)
    sp.points.add(n)
    for i in range(n + 1):
        a = 2 * math.pi * turns * i / n
        sp.points[i].co = (radius * math.cos(a), radius * math.sin(a), height * i / n, 1)
    return put(name, cu, loc, mat, parent, (0, 0, 0), coll)


def key(obj, path, frame, index=-1):
    obj.keyframe_insert(data_path=path, frame=frame, index=index)


def key_socket(sock, frame, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def look_rot(loc, tgt, prev=None):
    d = Vector(tgt) - Vector(loc)
    q = d.to_track_quat("-Z", "Y")
    return q.to_euler("XYZ", prev) if prev is not None else q.to_euler("XYZ")


# ============================================================================
# 建物（昇降路・各階スラブ・機械室）
# ============================================================================
Z_BOT, Z_TOP = -1.8, SLAB_Z
box_span("WallLeft", -1.65, -1.4, -0.95, 1.7, Z_BOT, 16.0, M_CONC, coll=C_BUILD)
box_span("WallRight", 1.4, 1.65, -0.95, 1.7, Z_BOT, 16.0, M_CONC, coll=C_BUILD)
box_span("WallBack", -1.65, 1.65, 1.45, 1.7, Z_BOT, 16.0, M_CONC, coll=C_BUILD)
box_span("PitFloor", -1.65, 1.65, -0.95, 1.7, Z_BOT, -1.4, M_CONC, coll=C_BUILD)
box_span("Roof", -1.65, 1.65, -0.95, 1.7, 16.0, 16.3, M_SECTION, coll=C_BUILD)

# 機械室の床（ロープ・ガバナーロープ用の穴をブーリアンで開ける）
slab = box_span("MachineFloor", -1.65, 1.65, -0.95, 1.7, SLAB_Z, SLAB_Z + 0.3, M_SECTION, coll=C_BUILD)
for nm, sp in (("CutRopes", (-0.3, 0.3, -0.15, 1.2)), ("CutGov", (1.02, 1.38, -1.0, -0.12))):
    cut = box_span(nm, sp[0], sp[1], sp[2], sp[3], SLAB_Z - 0.1, SLAB_Z + 0.4, None, coll=C_BUILD)
    cut.hide_render = True
    cut.hide_viewport = True
    bm_ = slab.modifiers.new(nm, "BOOLEAN")
    bm_.operation = "DIFFERENCE"
    bm_.object = cut
    bm_.solver = "EXACT"

# 建物の各階スラブ（断面表示）と階数ラベル
for i, zf in enumerate(FLOORS):
    for side in (-1, 1):
        x0, x1 = (1.65, 4.6) if side > 0 else (-4.6, -1.65)
        box_span(f"Slab{i+1}F_{side}", x0, x1, -0.95, 3.0, zf - 0.3, zf, M_SECTION, coll=C_BUILD)
    text3d(f"Label{i+1}F", f"{i+1}F", (-3.0, -0.97, zf + 0.62), 1.0, M_LABEL, coll=C_BUILD)
    # 昇降路の壁に各階の目印ライン
    box_span(f"FloorLineL{i+1}", -1.405, -1.395, -0.95, 1.45, zf - 0.02, zf + 0.02, M_STRIPE, coll=C_BUILD)
    box_span(f"FloorLineR{i+1}", 1.395, 1.405, -0.95, 1.45, zf - 0.02, zf + 0.02, M_STRIPE, coll=C_BUILD)
for side in (-1, 1):
    x0, x1 = (1.65, 4.6) if side > 0 else (-4.6, -1.65)
    box_span(f"SlabMR_{side}", x0, x1, -0.95, 3.0, SLAB_Z, SLAB_Z + 0.3, M_SECTION, coll=C_BUILD)
    box_span(f"SlabRoof_{side}", x0, x1, -0.95, 3.0, 16.0, 16.3, M_SECTION, coll=C_BUILD)
    box_span(f"SlabGround_{side}", x0, x1, -0.95, 3.0, -1.8, -0.3, M_SECTION, coll=C_BUILD)
text3d("LabelMR", "機械室", (-3.0, -0.97, SLAB_Z + 0.9), 0.8, M_LABEL, coll=C_BUILD)
text3d("LabelPit", "ピット", (-0.75, -0.97, -1.15), 0.28, M_LABEL, coll=C_BUILD)

# 昇降路の照明（奥の壁）
for i, zf in enumerate(FLOORS + [11.6]):
    box_span(f"ShaftLamp{i}", -1.2, -0.9, 1.43, 1.45, zf + 1.9, zf + 1.98, M_LAMP, coll=C_BUILD)
    lp = bpy.data.lights.new(f"ShaftLampLight{i}", "POINT")
    lp.energy = 60
    lp.color = (1.0, 0.9, 0.78)
    lp.shadow_soft_size = 0.2
    put(f"ShaftLampLight{i}", lp, (-1.05, 1.3, zf + 1.85), coll=C_LIGHT)


# ----------------------------------------------------------------------------
# ガイドレール
# ----------------------------------------------------------------------------
def guide_rail(name, x_blade_tip, side, y, z0, z1, wall_x=None, wall_y=None, mount="side"):
    """T 形レール。side=+1 なら刃（ブレード）が -X 方向（中心側）を向く"""
    H = z1 - z0
    zc = (z0 + z1) / 2
    bl = 0.12
    xb = x_blade_tip + side * bl / 2
    box(f"{name}_Blade", (bl, 0.03, H), (xb, y, zc), M_RAIL, coll=C_BUILD)
    xf = x_blade_tip + side * (bl + 0.01)
    box(f"{name}_Flange", (0.02, 0.15, H), (xf, y, zc), M_RAIL, coll=C_BUILD)
    z = z0 + 0.8
    while z < z1 - 0.3:
        if mount == "side":
            xa, xc = sorted((xf + side * 0.01, wall_x))
            box_span(f"{name}_Bracket", xa, xc, y - 0.1, y + 0.1, z - 0.04, z + 0.04, M_BRACKET, coll=C_BUILD)
        else:
            box_span(f"{name}_Bracket", xf - 0.05, xf + 0.05, y + 0.07, wall_y, z - 0.04, z + 0.04,
                     M_BRACKET, coll=C_BUILD)
        z += 2.0


guide_rail("CarRailR", 1.10, +1, 0.0, -1.4, SLAB_Z, wall_x=1.4)
guide_rail("CarRailL", -1.10, -1, 0.0, -1.4, SLAB_Z, wall_x=-1.4)
guide_rail("CWRailR", 0.60, +1, CW_Y, -1.4, SLAB_Z, wall_y=1.45, mount="back")
guide_rail("CWRailL", -0.60, -1, CW_Y, -1.4, SLAB_Z, wall_y=1.45, mount="back")


# ============================================================================
# かご（CarRig の子として組み立てる。原点 = かご床の中心）
# ============================================================================
CAR = empty("CarRig", (0, 0, 3.0), coll=C_CAR)
box_span("Cab", -0.8, 0.8, -0.68, 0.7, 0.0, 2.3, M_CAB, parent=CAR, coll=C_CAR, bevel=0.01)
box_span("CabRoofTrim", -0.82, 0.82, -0.7, 0.72, 2.28, 2.34, M_SLING, parent=CAR, coll=C_CAR)
box_span("DoorL", -0.44, -0.01, -0.715, -0.68, 0.05, 2.1, M_DOOR, parent=CAR, coll=C_CAR, bevel=0.004)
box_span("DoorR", 0.01, 0.44, -0.715, -0.68, 0.05, 2.1, M_DOOR, parent=CAR, coll=C_CAR, bevel=0.004)
box_span("DoorHeader", -0.6, 0.6, -0.73, -0.68, 2.1, 2.25, M_SLING, parent=CAR, coll=C_CAR)
box_span("DoorSill", -0.6, 0.6, -0.75, -0.68, -0.02, 0.05, M_DOOR, parent=CAR, coll=C_CAR)
box_span("Platform", -0.9, 0.9, -0.75, 0.75, -0.22, 0.0, M_SLING, parent=CAR, coll=C_CAR)
for sx in (-1, 1):
    box_span(f"Stile{sx}", sx * 0.88 - 0.04, sx * 0.88 + 0.04, -0.08, 0.08, -0.3, 2.7, M_SLING,
             parent=CAR, coll=C_CAR)
    # ガイドシュー（上下）
    for zz in (2.55, -0.12):
        box_span(f"GuideShoe{sx}_{zz}", *sorted((sx * 0.92, sx * 1.14)), -0.07, 0.07, zz - 0.07, zz + 0.07,
                 M_STEEL_DARK, parent=CAR, coll=C_CAR, bevel=0.01)
box_span("Crosshead", -0.96, 0.96, -0.1, 0.1, 2.5, 2.7, M_SLING, parent=CAR, coll=C_CAR, bevel=0.01)
box_span("HitchPlate", -0.2, 0.2, -0.08, 0.08, 2.7, 2.74, M_STEEL_DARK, parent=CAR, coll=C_CAR)
for i, rx in enumerate(ROPE_X):
    cyl(f"HitchRod{i}", 0.008, 0.25, (rx, 0, 2.86), M_RAIL, parent=CAR, coll=C_CAR, seg=12)
    cyl(f"HitchSpring{i}", 0.022, 0.1, (rx, 0, 2.8), M_MARK, parent=CAR, coll=C_CAR, seg=16)
# かご上の手すり・点検用ボックス・照明
for (px, py) in ((-0.75, -0.62), (0.75, -0.62), (-0.75, 0.65), (0.75, 0.65)):
    cyl("RailPost", 0.015, 0.9, (px, py, 2.79), M_MARK, parent=CAR, coll=C_CAR, seg=10)
cyl("HandrailL", 0.015, 1.27, (-0.75, 0.015, 3.24), M_MARK, parent=CAR, coll=C_CAR, axis="Y", seg=10)
cyl("HandrailR", 0.015, 1.27, (0.75, 0.015, 3.24), M_MARK, parent=CAR, coll=C_CAR, axis="Y", seg=10)
cyl("HandrailB", 0.015, 1.5, (0.0, 0.65, 3.24), M_MARK, parent=CAR, coll=C_CAR, axis="X", seg=10)
box_span("InspectionBox", 0.3, 0.6, 0.3, 0.55, 2.34, 2.55, M_PANEL, parent=CAR, coll=C_CAR, bevel=0.01)
box_span("InspectionLed", 0.4, 0.44, 0.295, 0.3, 2.48, 2.5, M_LED_G, parent=CAR, coll=C_CAR)
box_span("CarTopLamp", -0.55, -0.35, 0.4, 0.5, 2.34, 2.38, M_LAMP, parent=CAR, coll=C_CAR)
lt = bpy.data.lights.new("CarTopLight", "POINT")
lt.energy = 25
lt.shadow_soft_size = 0.1
put("CarTopLight", lt, (-0.45, 0.45, 2.55), parent=CAR, coll=C_LIGHT)

# ガバナーロープとつながるレバー（かご上・右端）
lv_from = Vector((0.96, 0.0))
lv_to = Vector((GOV_X, -0.33))
dvec = lv_to - lv_from
box("GovLever", (dvec.length, 0.05, 0.05), ((lv_from.x + lv_to.x) / 2, (lv_from.y + lv_to.y) / 2, 2.62),
    M_GOV, parent=CAR, coll=C_CAR, rot=(0, 0, math.atan2(dvec.y, dvec.x)))
box_span("GovClamp", GOV_X - 0.04, GOV_X + 0.04, -0.37, -0.29, 2.55, 2.69, M_GOV, parent=CAR, coll=C_CAR)

# 非常止め装置（左右のかご下部。くさびがレールを挟む）
WEDGES = []
LIFT_RODS = []
SG_Z = -0.42                         # 非常止め装置の中心高さ（かご床基準）
for sx in (-1, 1):
    xa, xb = sorted((sx * 0.98, sx * 1.21))
    box_span(f"SGBack{sx}", *sorted((sx * 0.96, sx * 1.07)), -0.1, 0.1, SG_Z - 0.15, SG_Z + 0.15,
             M_SAFETY, parent=CAR, coll=C_CAR, bevel=0.006)
    box_span(f"SGCheekBack{sx}", xa, xb, 0.055, 0.1, SG_Z - 0.15, SG_Z + 0.15, M_SAFETY,
             parent=CAR, coll=C_CAR, bevel=0.006)
    box_span(f"SGCheekFront{sx}", xa, xb, -0.1, -0.055, SG_Z - 0.15, SG_Z + 0.15, M_SAFETY_GHOST,
             parent=CAR, coll=C_CAR)
    box_span(f"SGMount{sx}", *sorted((sx * 0.84, sx * 0.98)), -0.08, 0.08, SG_Z + 0.05, -0.2,
             M_SLING, parent=CAR, coll=C_CAR)
    for sy in (-1, 1):
        w = box(f"Wedge{sx}_{sy}", (0.1, 0.026, 0.12),
                (sx * 1.155, sy * 0.042, SG_Z - 0.05), M_WEDGE, parent=CAR, coll=C_CAR, bevel=0.004)
        WEDGES.append((w, sx, sy))
    rod = cyl(f"LiftRod{sx}", 0.011, 2.95, (sx * 1.0, -0.13, SG_Z + 1.47), M_RAIL, parent=CAR, coll=C_CAR, seg=10)
    arm = box_span(f"LiftArm{sx}", *sorted((sx * 1.0, sx * 1.155)), -0.135, -0.11, SG_Z - 0.02, SG_Z + 0.02,
                   M_RAIL, parent=CAR, coll=C_CAR)
    LIFT_RODS.append((rod, arm))

# 落下中に火花が出る位置用の灯り
L_BRAKE = bpy.data.lights.new("BrakeSparkLight", "POINT")
L_BRAKE.color = (1.0, 0.55, 0.2)
L_BRAKE.energy = 0
L_BRAKE.shadow_soft_size = 0.05
O_BRAKE_LIGHT = put("BrakeSparkLight", L_BRAKE, (1.12, -0.3, SG_Z - 0.1), parent=CAR, coll=C_LIGHT)


# ============================================================================
# つり合いおもり
# ============================================================================
CW = empty("CWRig", (0, CW_Y, cw_bottom(1)), coll=C_CW)
for sx in (-1, 1):
    box_span(f"CWStile{sx}", sx * 0.5 - 0.04, sx * 0.5 + 0.04, -0.1, 0.1, 0.0, 2.4, M_CW_FRAME, parent=CW, coll=C_CW)
    for zz in (2.3, 0.1):
        box_span(f"CWShoe{sx}{zz}", *sorted((sx * 0.5, sx * 0.62)), -0.05, 0.05, zz - 0.06, zz + 0.06,
                 M_STEEL_DARK, parent=CW, coll=C_CW)
box_span("CWTop", -0.54, 0.54, -0.1, 0.1, 2.25, 2.4, M_CW_FRAME, parent=CW, coll=C_CW)
box_span("CWBottom", -0.54, 0.54, -0.1, 0.1, 0.0, 0.15, M_CW_FRAME, parent=CW, coll=C_CW)
z = 0.17
while z < 2.2:
    box_span("CWBlock", -0.45, 0.45, -0.08, 0.08, z, z + 0.15, M_CW, parent=CW, coll=C_CW, bevel=0.006)
    z += 0.157
for i, rx in enumerate(ROPE_X):
    cyl(f"CWHitchRod{i}", 0.008, 0.25, (rx, 0, 2.52), M_RAIL, parent=CW, coll=C_CW, seg=12)


# ============================================================================
# 機械室（巻上機・ガバナー・制御盤）
# ============================================================================
MZ = SLAB_Z + 0.3
box_span("Bedplate", -1.15, 0.35, 0.1, 0.95, MZ, MZ + 0.15, M_STEEL_DARK, coll=C_MACH, bevel=0.01)
for xx in (-0.3, 0.27):
    box_span("Pedestal", xx - 0.05, xx + 0.05, SHEAVE_Y - 0.12, SHEAVE_Y + 0.12, MZ + 0.15, SHEAVE_Z, M_MACHINE,
             coll=C_MACH)
cyl("Motor", 0.36, 0.62, (-0.75, SHEAVE_Y, SHEAVE_Z), M_MACHINE, coll=C_MACH, axis="X")
cyl("MotorCap", 0.3, 0.66, (-0.75, SHEAVE_Y, SHEAVE_Z), M_STEEL_DARK, coll=C_MACH, axis="X")
box_span("MotorFoot", -1.05, -0.45, SHEAVE_Y - 0.3, SHEAVE_Y + 0.3, MZ + 0.15, SHEAVE_Z - 0.2, M_MACHINE, coll=C_MACH)
cyl("BrakeDrum", 0.28, 0.14, (-0.36, SHEAVE_Y, SHEAVE_Z), M_SHEAVE, coll=C_MACH, axis="X")
for sy in (-1, 1):
    box_span("BrakeArm", -0.4, -0.32, SHEAVE_Y + sy * 0.3 - 0.04, SHEAVE_Y + sy * 0.3 + 0.04, MZ + 0.15,
             SHEAVE_Z + 0.25, M_MARK, coll=C_MACH)
cyl("Axle", 0.06, 1.3, (-0.25, SHEAVE_Y, SHEAVE_Z), M_SHEAVE, coll=C_MACH, axis="X")

SHEAVE = empty("Sheave", (0, SHEAVE_Y, SHEAVE_Z), coll=C_MACH)
cyl("SheaveRim", SHEAVE_R, 0.24, (0, 0, 0), M_SHEAVE, parent=SHEAVE, coll=C_MACH, axis="X", seg=64)
for k in range(4):
    torus(f"SheaveGroove{k}", SHEAVE_R + 0.003, 0.012, (ROPE_X[k], 0, 0), M_STEEL_DARK, parent=SHEAVE,
          coll=C_MACH, rot=(0, math.radians(90), 0), seg=(64, 8))
for side in (-1, 1):
    cyl(f"SheaveFlange{side}", SHEAVE_R + 0.03, 0.02, (side * 0.13, 0, 0), M_SHEAVE, parent=SHEAVE, coll=C_MACH,
        axis="X", seg=64)
for k in range(6):
    a = 2 * math.pi * k / 6
    cyl(f"SheaveHole{k}", 0.08, 0.31, (0, 0.3 * math.cos(a), 0.3 * math.sin(a)), M_STEEL_DARK, parent=SHEAVE,
        coll=C_MACH, axis="X", seg=24)
cyl("SheaveHub", 0.12, 0.34, (0, 0, 0), M_MACHINE, parent=SHEAVE, coll=C_MACH, axis="X")
box_span("SheaveMark", 0.142, 0.15, -0.03, 0.03, 0.12, 0.5, M_MARK, parent=SHEAVE, coll=C_MACH)
box_span("SheaveMark2", -0.15, -0.142, -0.03, 0.03, 0.12, 0.5, M_MARK, parent=SHEAVE, coll=C_MACH)

# ガバナー（調速機）
box_span("GovBase", GOV_X - 0.18, GOV_X + 0.18, GOV_Y - 0.3, GOV_Y + 0.3, MZ, MZ + 0.08, M_STEEL_DARK, coll=C_MACH)
box_span("GovStand", GOV_X + 0.07, GOV_X + 0.11, GOV_Y - 0.08, GOV_Y + 0.08, MZ + 0.08, GOV_Z + 0.05, M_GOV,
         coll=C_MACH)
GOV = empty("Governor", (GOV_X, GOV_Y, GOV_Z), coll=C_MACH)
cyl("GovRim", GOV_R, 0.06, (0, 0, 0), M_GOV, parent=GOV, coll=C_MACH, axis="X", seg=48)
torus("GovGroove", GOV_R + 0.002, 0.012, (0, 0, 0), M_STEEL_DARK, parent=GOV, coll=C_MACH,
      rot=(0, math.radians(90), 0), seg=(48, 8))
cyl("GovHub", 0.05, 0.1, (0, 0, 0), M_SHEAVE, parent=GOV, coll=C_MACH, axis="X")
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    box("GovSpoke", (0.02, 0.02, GOV_R * 1.8), (-0.035, 0, 0), M_SHEAVE, parent=GOV, coll=C_MACH,
        rot=(a, 0, 0))
FLYWEIGHTS = []
for k in range(2):
    pv = empty(f"FlyPivot{k}", (-0.05, 0, 0), parent=GOV, coll=C_MACH)
    pv.rotation_euler = (k * math.pi, 0, 0)
    fw = box(f"Flyweight{k}", (0.04, 0.07, 0.11), (0, 0, 0.1), M_MARK, parent=pv, coll=C_MACH, bevel=0.005)
    FLYWEIGHTS.append(fw)
PAWL_PIVOT = empty("PawlPivot", (GOV_X - 0.06, GOV_Y - 0.12, GOV_Z + 0.3), coll=C_MACH)
box("Pawl", (0.04, 0.26, 0.05), (0, 0.1, 0), M_MARK, parent=PAWL_PIVOT, coll=C_MACH, bevel=0.004)
box_span("PawlBracket", GOV_X - 0.1, GOV_X - 0.02, GOV_Y - 0.17, GOV_Y - 0.07, GOV_Z + 0.08, GOV_Z + 0.34,
         M_STEEL_DARK, coll=C_MACH)
L_GOV = bpy.data.lights.new("GovFlash", "POINT")
L_GOV.color = (1.0, 0.85, 0.3)
L_GOV.energy = 0
put("GovFlash", L_GOV, (GOV_X - 0.3, GOV_Y - 0.4, GOV_Z + 0.3), coll=C_LIGHT)

# ガバナーロープ（ループ）と張り車
gl = GOV_Z - (-0.9)
cyl("GovRopeCar", 0.008, gl, (GOV_X, -0.33, (GOV_Z + -0.9) / 2), M_GOV_ROPE, coll=C_MACH, seg=8)
cyl("GovRopeReturn", 0.008, gl, (GOV_X, -0.77, (GOV_Z + -0.9) / 2), M_GOV_ROPE, coll=C_MACH, seg=8)
TP = empty("TensionPulley", (GOV_X, GOV_Y, -0.9), coll=C_PIT)
cyl("TensionPulleyWheel", GOV_R, 0.06, (0, 0, 0), M_GOV, parent=TP, coll=C_PIT, axis="X", seg=48)
box_span("TensionArm", GOV_X - 0.03, GOV_X + 0.03, GOV_Y - 0.05, GOV_Y + 0.6, -0.95, -0.85, M_STEEL_DARK, coll=C_PIT)
box_span("TensionWeight", GOV_X - 0.08, GOV_X + 0.08, GOV_Y + 0.45, GOV_Y + 0.65, -1.15, -0.95, M_CW, coll=C_PIT)

# 制御盤
box_span("ControlPanel", -1.35, -0.75, 1.0, 1.4, MZ, MZ + 1.7, M_PANEL, coll=C_MACH, bevel=0.01)
for k in range(5):
    box_span(f"PanelLed{k}", -1.25 + k * 0.1, -1.2 + k * 0.1, 0.995, 1.0, MZ + 1.45, MZ + 1.5,
             M_LED_G if k != 3 else M_LED_R, coll=C_MACH)
box_span("MRLamp", -0.5, 0.5, 0.2, 0.5, 15.96, 16.0, M_LAMP, coll=C_MACH)


# ============================================================================
# ピット（緩衝器）
# ============================================================================
BUFFERS = []        # (spring_obj, top_plate, base_z, h0, kind)
for nm, (bx, by) in (("BufCarL", (-0.45, 0.0)), ("BufCarR", (0.45, 0.0)), ("BufCW", (0.0, CW_Y))):
    box_span(f"{nm}Pedestal", bx - 0.22, bx + 0.22, by - 0.22, by + 0.22, -1.4, -1.2, M_CONC, coll=C_PIT)
    box_span(f"{nm}Base", bx - 0.17, bx + 0.17, by - 0.17, by + 0.17, -1.2, -1.17, M_BUFFER, coll=C_PIT)
    h0 = (CW_BUF_TOP - 0.04) - (-1.17) if nm == "BufCW" else (-0.52 - (-1.17))
    sp = spring(f"{nm}Spring", 0.11, h0, 6.5, 0.018, M_BUFFER, (bx, by, -1.17), coll=C_PIT)
    tp = box_span(f"{nm}Top", bx - 0.15, bx + 0.15, by - 0.15, by + 0.15, -1.17 + h0, -1.17 + h0 + 0.04,
                  M_BUFFER, coll=C_PIT)
    BUFFERS.append((sp, tp, h0, nm))
L_PIT = bpy.data.lights.new("PitLight", "POINT")
L_PIT.energy = 80
L_PIT.color = (1.0, 0.92, 0.82)
put("PitLight", L_PIT, (-1.1, 1.2, -0.3), coll=C_LIGHT)
box_span("PitLamp", -1.2, -1.0, 1.43, 1.45, -0.25, -0.2, M_LAMP, coll=C_PIT)


# ============================================================================
# 主ロープ（かご側 4 本・おもり側 4 本・切れた後のかご側の切れ端 4 本）
# ============================================================================
rope_me = cyl_mesh("RopeUnit", ROPE_R, 1.0, seg=12, top_origin=True)
rope_me.materials.append(M_ROPE)
ROPES_CAR, ROPES_CW, STUBS = [], [], []
for i, rx in enumerate(ROPE_X):
    rc = put(f"RopeCar{i}", rope_me, (rx, 0.0, SHEAVE_Z), coll=C_ROPE)
    rw = put(f"RopeCW{i}", rope_me, (rx, CW_Y, SHEAVE_Z), coll=C_ROPE)
    st = put(f"RopeStub{i}", cyl_mesh(f"Stub{i}", ROPE_R, 0.14, seg=12), (rx, 0.0, HITCH + 0.07), M_ROPE,
             parent=CAR, coll=C_ROPE)
    ROPES_CAR.append(rc)
    ROPES_CW.append(rw)
    STUBS.append(st)


# ============================================================================
# 火花
# ============================================================================
spark_me = box_mesh("SparkUnit", 1.0, 1.0, 1.0)
spark_me.materials.append(M_SPARK)
G_SPARK = Vector((0, 0, -0.0016))


def spawn_spark(f0, p0, v0, life, width=0.007):
    o = put("Spark", spark_me, p0, coll=C_FX)
    o.visible_shadow = False
    o.scale = (0, 0, 0)
    key(o, "scale", f0 - 1)
    prev = None
    for k in range(life + 1):
        f = f0 + k
        p = Vector(p0) + v0 * k + 0.5 * G_SPARK * k * k
        v = v0 + G_SPARK * k
        o.location = p
        q = v.normalized().to_track_quat("Z", "Y")
        o.rotation_euler = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ")
        prev = o.rotation_euler.copy()
        fade = 1.0 - (k / life) ** 2 * 0.7
        ln = clamp(v.length * 1.6, 0.012, 0.09)
        o.scale = (width * fade, width * fade, ln)
        key(o, "location", f)
        key(o, "rotation_euler", f)
        key(o, "scale", f)
    o.scale = (0, 0, 0)
    key(o, "scale", f0 + life + 1)


def rand_dir_sphere(speed_lo, speed_hi):
    while True:
        v = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if 0.1 < v.length <= 1:
            return v.normalized() * random.uniform(speed_lo, speed_hi)


# ロープが切れる瞬間の火花
for i, s in enumerate(SNAP):
    p = Vector((ROPE_X[i], 0.0, car_z(s) + HITCH + 0.13))
    for n in range(18):
        v = rand_dir_sphere(0.012, 0.05)
        v.y -= 0.01
        spawn_spark(s + random.choice((0, 0, 1)), p.copy(), v, random.randint(6, 14), width=0.005)

# 非常止め作動中の火花（くさびとレールの摩擦）: 右側は多め、左側は少なめ
for f in range(F_ENGAGE, F_STOP + 1):
    spd = car_speed(f) / V_ENGAGE
    for sx, rate in ((1, 4), (-1, 1)):
        n = int(rate * spd + random.random())
        for _ in range(n):
            cz = car_z(f) + SG_Z
            zz = cz - 0.16 if random.random() < 0.7 else cz + 0.16
            p = Vector((sx * random.uniform(1.10, 1.21), random.uniform(-0.03, 0.03), zz))
            v = Vector((random.uniform(-0.025, 0.025) + sx * 0.008, random.uniform(-0.06, -0.012),
                        random.uniform(-0.03, 0.02) - 0.02 * spd))
            spawn_spark(f, p, v, random.randint(7, 17), width=0.0045)

# 閃光（ロープ破断）
L_SNAP = bpy.data.lights.new("SnapFlash", "POINT")
L_SNAP.color = (1.0, 0.8, 0.5)
L_SNAP.energy = 0
L_SNAP.shadow_soft_size = 0.05
O_SNAP = put("SnapFlash", L_SNAP, (0, -0.3, 12.2), coll=C_LIGHT)


# ============================================================================
# アニメーションの焼き込み
# ============================================================================
def bake_all():
    gov_lock_angle = None
    for f in range(1, F_END + 1):
        # --- かご
        cz = car_z(f)
        shake = Vector((0, 0, 0))
        if F_ENGAGE <= f <= F_STOP:
            amp = 0.006 * car_speed(f) / V_ENGAGE + 0.002
            shake = Vector((random.uniform(-amp, amp), random.uniform(-amp, amp), 0))
        CAR.location = Vector((0, 0, cz)) + shake
        key(CAR, "location", f)

        # --- おもり
        cb = cw_bottom(f)
        CW.location = (0, CW_Y, cb)
        key(CW, "location", f)

        # --- おもり側の緩衝器（ばね）の縮み
        for sp, tp, h0, nm in BUFFERS:
            if nm != "BufCW":
                continue
            top = min(-1.17 + h0, cb - 0.04)
            sp.scale = (1, 1, (top - (-1.17)) / h0)
            key(sp, "scale", f)
            tp.location = (0, 0, top - (-1.17 + h0))
            key(tp, "location", f)

        # --- 綱車（シーブ）の回転
        s = (cz - 3.0) if f < F_FALL else (6.0 + cw_drop(f))
        SHEAVE.rotation_euler = (-s / SHEAVE_R, 0, 0)
        key(SHEAVE, "rotation_euler", f)

        # --- ガバナーの回転（トリップ後はロック）
        g_ang = (cz - 3.0) / GOV_R
        if f >= F_TRIP:
            if gov_lock_angle is None:
                gov_lock_angle = g_ang
            g_ang = gov_lock_angle
        GOV.rotation_euler = (g_ang, 0, 0)
        key(GOV, "rotation_euler", f)
        TP.rotation_euler = (-g_ang, 0, 0)
        key(TP, "rotation_euler", f)
        # 遠心おもり: 速度が上がると外へ開く
        spd = car_speed(f) / V_ENGAGE if f < F_TRIP else (car_speed(F_TRIP) / V_ENGAGE if f < 470 else 0.0)
        if 110 <= f < F_FALL:
            spd = 0.0
        if f < F_RISE1:
            spd = 0.45 * math.sin(math.pi * clamp((f - F_RISE0) / (F_RISE1 - F_RISE0)))
        for k, fw in enumerate(FLYWEIGHTS):
            fw.location = (0, 0, 0.1 + 0.07 * spd)
            key(fw, "location", f)
        # 爪（トリップ）
        pa = math.radians(-50) * ease((f - (F_TRIP - 2)) / 4)
        PAWL_PIVOT.rotation_euler = (pa, 0, 0)
        key(PAWL_PIVOT, "rotation_euler", f)

        # --- 非常止めのくさびと引き上げ棒
        e = ease((f - (F_ENGAGE - 5)) / 6)
        for w, sx, sy in WEDGES:
            w.location = (sx * 1.155, sy * (0.042 - 0.0125 * e), SG_Z - 0.05 + 0.06 * e)
            key(w, "location", f)
        for k, (rod, arm) in enumerate(LIFT_RODS):
            sx = -1 if k == 0 else 1
            rod.location = (sx * 1.0, -0.13, SG_Z + 1.47 + 0.06 * e)
            arm.location = (sx * (1.0 + 1.155) / 2, -0.1225, SG_Z + 0.06 * e)
            key(rod, "location", f)
            key(arm, "location", f)

        # --- 主ロープ
        for i in range(4):
            rc, rw, st = ROPES_CAR[i], ROPES_CW[i], STUBS[i]
            sf = SNAP[i]
            if f < sf:
                bottom = cz + HITCH
                rot = (0, 0, 0)
                st.scale = (0, 0, 0)
            else:
                t = f - sf
                recoil = 0.42 * (1 - math.exp(-t / 2.0))
                bottom = car_z(sf) + HITCH + 0.15 + recoil + cw_drop(f)
                ph = i * 1.7
                amp = 0.11 * math.exp(-t / 24.0)
                rot = (amp * math.sin(2 * math.pi * t / 15 + ph),
                       0.8 * amp * math.sin(2 * math.pi * t / 11 + ph * 2), 0)
                st.scale = (1, 1, 1)
            ln = max(0.01, SHEAVE_Z - bottom)
            rc.scale = (1, 1, ln)
            rc.rotation_euler = rot
            key(rc, "scale", f)
            key(rc, "rotation_euler", f)
            key(st, "scale", f)
            rw.scale = (1, 1, max(0.01, SHEAVE_Z - (cb + CW_HITCH)))
            key(rw, "scale", f)

        # --- 光源
        L_BRAKE.energy = (random.uniform(8, 30) * car_speed(f) / V_ENGAGE) if F_ENGAGE <= f <= F_STOP else 0.0
        L_BRAKE.keyframe_insert("energy", frame=f)
        L_GOV.energy = 50 * math.exp(-max(0, f - F_TRIP) / 3.0) if f >= F_TRIP else 0.0
        L_GOV.keyframe_insert("energy", frame=f)
        e_snap = 0.0
        for i, sf in enumerate(SNAP):
            if sf <= f < sf + 8:
                e_snap = max(e_snap, 900 * math.exp(-(f - sf) / 1.6))
                O_SNAP.location = (ROPE_X[i], -0.3, car_z(sf) + HITCH + 0.2)
        L_SNAP.energy = e_snap
        L_SNAP.keyframe_insert("energy", frame=f)
        key(O_SNAP, "location", f)


bake_all()


# ----------------------------------------------------------------------------
# 部品のハイライト（発光の強さをキーフレーム）
# ----------------------------------------------------------------------------
def pulse(mat, windows, peak):
    sock = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    key_socket(sock, 1, 0.0)
    for (a, b) in windows:
        key_socket(sock, a, 0.0)
        key_socket(sock, a + 8, peak)
        key_socket(sock, b - 8, peak)
        key_socket(sock, b, 0.0)


pulse(M_ROPE, [(124, 168), (612, 700)], 0.8)
pulse(M_GOV, [(304, 372), (632, 700)], 0.5)
pulse(M_SAFETY, [(376, 470), (652, 700)], 0.9)
pulse(M_BUFFER, [(492, 598), (672, 700)], 0.7)


# ============================================================================
# カメラ
# ============================================================================
def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def path(keys):
    def fn(f):
        if f <= keys[0][0]:
            return Vector(keys[0][1]), Vector(keys[0][2])
        for (fa, la, ta), (fb, lb, tb) in zip(keys, keys[1:]):
            if fa <= f <= fb:
                u = ease((f - fa) / (fb - fa))
                return lerp(la, lb, u), lerp(ta, tb, u)
        return Vector(keys[-1][1]), Vector(keys[-1][2])
    return fn


def make_cam(name, lens, f0, f1, pose_fn, dof_fstop=None, shake_fn=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 200
    cam = put(name, cd, (0, 0, 0), coll=C_CAM)
    if dof_fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = dof_fstop
    prev = None
    for f in range(f0 - 1, f1 + 2):
        loc, tgt = pose_fn(f)
        if shake_fn:
            loc = loc + shake_fn(f)
        cam.location = loc
        cam.rotation_euler = look_rot(loc, tgt, prev)
        prev = cam.rotation_euler.copy()
        key(cam, "location", f)
        key(cam, "rotation_euler", f)
        if dof_fstop:
            cd.dof.focus_distance = (tgt - loc).length
            cd.dof.keyframe_insert("focus_distance", frame=f)
    m = scene.timeline_markers.new(name, frame=f0)
    m.camera = cam
    return cam


def shake_snap(f):
    v = Vector((0, 0, 0))
    for s in SNAP:
        if s <= f < s + 14:
            a = 0.02 * math.exp(-(f - s) / 4)
            v += Vector((random.uniform(-a, a), random.uniform(-a, a), random.uniform(-a, a)))
    return v


# Shot 1: 上昇するかごを追うワイド
make_cam("Cam1_Intro", 30, 1, 120, path([
    (1, (5.2, -9.8, 3.6), (0.0, 0.3, 4.4)),
    (120, (4.2, -8.2, 10.6), (0.0, 0.3, 10.2)),
]))
# Shot 2: かご上（主ロープの取付け部）。1 本だけ切れる
make_cam("Cam2_Ropes", 45, 121, 228, path([
    (121, (1.75, -2.75, 12.95), (0.0, 0.15, 12.35)),
    (228, (1.45, -2.4, 12.75), (0.0, 0.15, 12.3)),
]), dof_fstop=5.6, shake_fn=shake_snap)
# Shot 3: 全部切れる → 落下開始
make_cam("Cam3_AllSnap", 30, 229, 300, path([
    (229, (-3.1, -6.4, 12.4), (0.0, 0.3, 11.0)),
    (300, (-2.8, -5.9, 11.9), (0.0, 0.3, 10.5)),
]), shake_fn=shake_snap)
# Shot 4: 機械室のガバナー
make_cam("Cam4_Governor", 38, 301, 372, path([
    (301, (-0.1, -2.8, 14.55), (1.05, -0.45, 13.85)),
    (372, (0.3, -2.25, 14.35), (1.1, -0.5, 13.85)),
]), dof_fstop=8.0)

# Shot 5: 非常止め装置のクローズアップ（かごを少し遅れて追いかける）
_lag = {}
_z = car_z(372)
for _f in range(371, 482):
    _z += (car_z(_f) - _z) * 0.55
    _lag[_f] = _z


def pose_safety(f):
    zl = _lag.get(f, _lag[481])
    near_loc = Vector((1.5, -2.2, zl + SG_Z + 0.32))
    near_tgt = Vector((0.98, 0.0, zl + SG_Z + 0.0))
    far_loc = Vector((2.2, -7.6, CAR_STOP_Z + 1.0))
    far_tgt = Vector((-0.6, 0.3, CAR_STOP_Z + 1.0))
    u = ease((f - 438) / 34)
    return near_loc.lerp(far_loc, u), near_tgt.lerp(far_tgt, u)


def shake_brake(f):
    if F_ENGAGE <= f <= F_STOP + 4:
        a = 0.012 * (car_speed(f) / V_ENGAGE) + 0.003
        return Vector((random.uniform(-a, a), random.uniform(-a, a), random.uniform(-a, a)))
    return Vector((0, 0, 0))


make_cam("Cam5_SafetyGear", 50, 373, 480, pose_safety, dof_fstop=5.6, shake_fn=shake_brake)
# Shot 6: ピットの緩衝器
make_cam("Cam6_Pit", 24, 481, 600, path([
    (481, (1.55, -3.7, 1.25), (0.0, 0.45, -0.95)),
    (600, (0.85, -2.9, 0.35), (0.0, 0.5, -1.05)),
]))
# Shot 7: 全体を引きで見せてまとめ
make_cam("Cam7_Summary", 35, 601, 720, path([
    (601, (3.0, -8.5, 7.2), (-0.8, 0.3, 6.8)),
    (720, (5.5, -23.0, 7.8), (-3.6, 0.3, 7.0)),
]))
scene.camera = bpy.data.objects["Cam1_Intro"]


# ============================================================================
# ライティング・ワールド・レンダー設定
# ============================================================================
def area_light(name, loc, tgt, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    o = put(name, ld, loc, coll=C_LIGHT)
    o.rotation_euler = look_rot(loc, tgt)
    return o


# 主光源は太陽光 1 灯だけ影を落とす（CPU レンダリングでも速く回せるように）
sun_d = bpy.data.lights.new("KeySun", "SUN")
sun_d.energy = 2.2
sun_d.color = (1.0, 0.96, 0.9)
sun_d.angle = math.radians(3)
setp(sun_d, shadow_cascade_count=4, shadow_cascade_max_distance=40)
sun = put("KeySun", sun_d, (6, -10, 20), coll=C_LIGHT)
sun.rotation_euler = Vector((-0.45, 0.75, -0.48)).to_track_quat("-Z", "Y").to_euler()
for z in (0.5, 5.5, 10.5, 14.5):
    area_light(f"FillLeft{z}", (-5.5, -5.0, z + 0.5), (0, 0.4, z), 220, 5.0, (0.75, 0.85, 1.0))
area_light("MRCeiling", (0, 0.4, 15.9), (0, 0.4, 13.0), 200, 1.5, (1.0, 0.95, 0.88))
area_light("RimTop", (0.0, 3.0, 17.0), (0, 0, 8.0), 300, 3.0, (0.7, 0.8, 1.0))
# 太陽光以外は影を落とさない
for ob in C_LIGHT.objects:
    if ob.type == "LIGHT" and ob.data.type != "SUN":
        ob.data.use_shadow = False

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.010, 0.013, 0.020, 1)
bg.inputs["Strength"].default_value = 1.0

try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:                           # Blender 4.2〜4.5
    scene.render.engine = "BLENDER_EEVEE_NEXT"
ee = scene.eevee
# 4.0 の EEVEE（Legacy）向けの設定。新しい版で無くなった項目は飛ばす
setp(ee, taa_render_samples=8, use_gtao=True, gtao_distance=0.6,
     use_bloom=True, bloom_threshold=1.0, bloom_intensity=0.06, bloom_radius=5.0,
     use_soft_shadows=False, shadow_cube_size="1024", shadow_cascade_size="2048",
     use_shadow_high_bitdepth=True,
     use_motion_blur=False)   # CPU レンダリングでは重いので切る（火花は形で尾を表現）
ee.motion_blur_shutter = 0.5
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15
scene.render.filepath = "//frames/"


# ============================================================================
# 編集シーン（字幕・ゲージ・効果音）
# ============================================================================
edit = bpy.data.scenes.new("Edit")
edit.render.fps = FPS
edit.frame_start, edit.frame_end = 1, F_END
edit.render.resolution_x, edit.render.resolution_y = 1920, 1080
edit.render.resolution_percentage = 100
edit.view_settings.view_transform = "Standard"
se = edit.sequence_editor_create()

img = se.sequences.new_image("Render", "//frames/0001.png", channel=1, frame_start=1)
img.directory = "//frames/"
for f in range(2, F_END + 1):
    img.elements.append(f"{f:04d}.png")
# 先頭と末尾のフェード
img.color_multiply = 1.0
for f, v in ((1, 0.0), (12, 1.0), (704, 1.0), (720, 0.0)):
    img.color_multiply = v
    img.keyframe_insert("color_multiply", frame=f)

FONT_STRIP = bpy.data.fonts.load(FONT_JP) if os.path.exists(FONT_JP) else None
_ch = [2]


def caption(text, f0, f1, y=0.1, size=56, x=0.5, channel=None, color=(1, 1, 1, 1), box=True,
            align="CENTER", fade=6, box_color=(0.0, 0.0, 0.0, 0.62)):
    ch = channel if channel is not None else 3
    t = se.sequences.new_effect(name=text[:20], type="TEXT", channel=ch, frame_start=f0, frame_end=f1)
    t.text = text
    if FONT_STRIP:
        t.font = FONT_STRIP
    t.font_size = size
    t.color = color
    t.location = (x, y)
    t.align_x = align
    t.align_y = "CENTER"
    t.use_box = box
    t.box_color = box_color
    t.box_margin = 0.012
    t.use_shadow = not box
    t.blend_type = "ALPHA_OVER"
    for fr, a in ((f0, 0.0), (f0 + fade, 1.0), (f1 - fade, 1.0), (f1, 0.0)):
        t.blend_alpha = a
        t.keyframe_insert("blend_alpha", frame=fr)
    return t


ORANGE = (1.0, 0.72, 0.2, 1)
RED = (1.0, 0.35, 0.25, 1)

# 1) タイトル
caption("エレベーターのワイヤーが", 4, 112, y=0.60, size=96, channel=4, box=False)
caption("切れたら どうなる？", 4, 112, y=0.47, size=110, channel=5, color=ORANGE, box=False)
# 2) 複数本のロープ
caption("かごは 何本ものワイヤーロープ で吊られている", 124, 176, size=58, channel=3)
caption("1本切れても、残りのロープで しっかり支えられる", 174, 228, size=58, channel=4)
# 3) 全部切れたら
caption("では、もし 全部いっぺんに 切れたら…？", 230, 262, size=62, channel=3, color=ORANGE)
caption("かごが落ちはじめる！", 262, 300, size=64, channel=4, color=RED)
caption("※ スローモーション", 262, 440, y=0.93, x=0.03, size=40, channel=6, align="LEFT", box=False,
        color=(1, 1, 1, 0.9))
# 4) ガバナー
caption("スピードが出すぎると 調速機（ガバナー）が感知", 303, 352, size=58, channel=3)
caption("ロープをつかんで 非常止め装置 を作動させる！", 350, 372, size=58, channel=4, color=ORANGE, fade=4)
# 5) 非常止め
caption("くさびがガイドレールを強く挟み込み、かごを止める", 375, 436, size=58, channel=3)
caption("かごは途中で停止 ─ 落ちきらない", 436, 480, size=62, channel=4, color=ORANGE)
# 6) 緩衝器
caption("それでも止まりきらなかったら…", 483, 532, size=58, channel=3)
caption("最下部の 緩衝器（バッファー）が 衝撃をやわらげる", 530, 600, size=58, channel=4)
# 7) まとめ
caption("何重もの安全装置が かごを守っている", 606, 712, y=0.86, x=0.05, size=64, channel=3, align="LEFT",
        color=ORANGE, box=False)
items = [("① 複数本のワイヤーロープ", 616), ("② 調速機（ガバナー）", 636),
         ("③ 非常止め装置", 656), ("④ 緩衝器（バッファー）", 676)]
for k, (tx, f0) in enumerate(items):
    caption(tx, f0, 712, y=0.70 - k * 0.1, x=0.06, size=54, channel=4 + k, align="LEFT", box=False)
caption("※ 全部のロープが同時に切れることは、まずありません", 690, 714, y=0.2, x=0.06, size=40, channel=8,
        align="LEFT", box=False, color=(0.85, 0.85, 0.85, 1), fade=4)

# 速度ゲージ（落下中のみ）
G_X, G_Y, G_W, G_H = 0.80, 0.86, 0.30, 0.028   # 中心位置・幅・高さ（画面比）
G0, G1 = 262, 440


def color_strip(name, color, f0, f1, ch, sx, sy, ox, oy, alpha=1.0):
    c = se.sequences.new_effect(name=name, type="COLOR", channel=ch, frame_start=f0, frame_end=f1)
    c.color = color
    c.blend_type = "ALPHA_OVER"
    c.transform.scale_x = sx
    c.transform.scale_y = sy
    c.transform.offset_x = ox
    c.transform.offset_y = oy
    for fr, a in ((f0, 0.0), (f0 + 5, alpha), (f1 - 5, alpha), (f1, 0.0)):
        c.blend_alpha = a
        c.keyframe_insert("blend_alpha", frame=fr)
    return c


W, H = 1920, 1080
GMAX = 2.0           # ゲージ満タン = 定格速度の 2 倍
ox_c = (G_X - 0.5) * W
oy_c = (G_Y - 0.5) * H
color_strip("GaugeBG", (0.05, 0.05, 0.06), G0, G1, 9, G_W + 0.012, G_H + 0.02, ox_c, oy_c, alpha=0.8)
fill = color_strip("GaugeFill", (1.0, 0.3, 0.12), G0, G1, 10, 0.001, G_H, ox_c, oy_c)
x_left = ox_c - G_W * W / 2          # ゲージ左端（画面中心からのピクセル）
for f in range(G0, G1 + 1):
    ratio = (car_speed(f) / V_ENGAGE) * (1.4 * T_FREE / (F_TRIP - F_FALL)) if f >= F_FALL else 0.0
    frac = clamp(ratio / GMAX, 0.001, 1.0)
    # 中心基準で拡大されるので、左端が動かないよう中心位置も一緒にずらす
    fill.transform.scale_x = G_W * frac
    fill.transform.offset_x = x_left + G_W * frac * W / 2
    fill.transform.keyframe_insert("scale_x", frame=f)
    fill.transform.keyframe_insert("offset_x", frame=f)
# 1.4 倍の作動ライン
trip_frac = 1.4 / GMAX
color_strip("GaugeTrip", (1.0, 0.85, 0.2), G0, G1, 11, 0.003, G_H + 0.03,
            x_left + G_W * W * trip_frac, oy_c, alpha=1.0)
caption("落下速度", G0, G1, y=G_Y, x=G_X - G_W / 2 - 0.012, size=34, channel=12, align="RIGHT", box=False)
caption("定格の約1.4倍で非常止め作動", G0, G1, y=G_Y - 0.045, x=x_left / W + 0.5 + G_W * trip_frac,
        size=26, channel=13, box=False, color=(1.0, 0.85, 0.2, 1))

# 動画出力設定（Edit シーン）
edit.render.image_settings.file_format = "FFMPEG"
edit.render.ffmpeg.format = "MPEG4"
edit.render.ffmpeg.codec = "H264"
edit.render.ffmpeg.constant_rate_factor = "HIGH"
edit.render.ffmpeg.ffmpeg_preset = "GOOD"
edit.render.ffmpeg.audio_codec = "AAC"
edit.render.ffmpeg.audio_bitrate = 192
edit.render.filepath = "//elevator_rope_break.mp4"

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("SAVED", OUT, "car stop z=%.2f cw hit frame=%.1f" % (CAR_STOP_Z, F_FALL + T_CW_HIT))
