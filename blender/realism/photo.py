"""元の画像を、同じカメラの位置から立体の表面へ貼り、元の画像と同じ撮影台に置く。
python photo.py 形.blend 元の画像 作業フォルダ 完成.blend"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import angler as G
from mathutils import Matrix
SRC, REF, TMP, DST = [os.path.abspath(a) for a in sys.argv[1:5]]; W, H, K = 1152, 864, 4
bpy.ops.wm.open_mainfile(filepath=SRC); s = bpy.context.scene; dai = bpy.data.objects["dai"]; body = [bpy.data.objects[n] for n in ("body", "jaw", "lantern", "tail", "propL", "propR")]; BARE = "--bare" in sys.argv   # --bare：撮影台なしで機体だけ保存
for o in list(bpy.data.objects):
    if o not in (*body, dai): bpy.data.objects.remove(o)
s.timeline_markers.clear(); [setattr(o, "hide_render", False) for o in (*body, dai)]
c = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", c); s.collection.objects.link(cam); s.camera = cam; R, U, V, E = G.RR, G.UU, G.VV, G.EYE
cam.matrix_world = Matrix(((R[0], U[0], V[0], E[0]), (R[1], U[1], V[1], E[1]), (R[2], U[2], V[2], E[2]), (0, 0, 0, 1))); c.sensor_width = 36; c.lens = 36 * G.PX * G.DIST / W; c.clip_end = 500
T = lambda m: (m.node_tree, lambda t, **k: node(m.node_tree, t, **k))
def node(nt, t, props=None, **inp):
    n = nt.nodes.new(t); [setattr(n, k, v) for k, v in (props or {}).items()]
    for k, v in inp.items():
        q = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
        if hasattr(v, "is_output"): nt.links.new(v, q)
        else: q.default_value = v
    return n
base = lambda m: m.name.split(".")[0]      # 「redp.001」のような番号を外した名前
M_ = lambda nt, op, a, b=0.0, c_=0.0: node(nt, "ShaderNodeMath", dict(operation=op), i0=a, i1=b, i2=c_).outputs[0]
dot = lambda nt, a, b: node(nt, "ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=a, i1=tuple(b)).outputs["Value"]

# ---- 1. 元のカメラから見た奥行きの地図
d = bpy.data.materials.new("depth"); d.use_nodes = True; nt = d.node_tree; nt.nodes.clear(); P = node(nt, "ShaderNodeNewGeometry").outputs["Position"]
dep = M_(nt, "SUBTRACT", float(E @ V), dot(nt, P, V)); nt.links.new(node(nt, "ShaderNodeEmission", Color=dep).outputs[0], node(nt, "ShaderNodeOutputMaterial").inputs[0])
vl = s.view_layers[0]; kept = {o: list(o.data.materials) for o in body}; keep = list(dict.fromkeys(m for v in kept.values() for m in v)); hole = bpy.data.materials.new("hole"); hole.use_nodes = True; q = hole.node_tree; q.nodes.clear(); q.links.new(node(q, "ShaderNodeBsdfTransparent").outputs[0], node(q, "ShaderNodeOutputMaterial").inputs[0])
for o, v in kept.items():
    for i, m in enumerate(v): o.data.materials[i] = hole if base(m) == "glassL" else d
dk = list(dai.data.materials); dai.data.materials[0] = d; s.render.engine = "CYCLES"; s.cycles.use_denoising = False; s.cycles.samples = 1; s.cycles.use_adaptive_sampling = False; s.cycles.pixel_filter_type = "BOX"; s.cycles.filter_width = .01; s.render.film_transparent = True; s.world = None
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W * 3, H * 3, 100; f = s.render.image_settings; f.file_format = "OPEN_EXR"; f.color_mode = "RGBA"; f.color_depth = "32"; s.render.filepath = TMP + "/depth.exr"; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(TMP + "/depth.exr"); im.colorspace_settings.name = "Non-Color"; a = np.array(im.pixels[:], np.float32).reshape(H * 3, W * 3, 4)[::-1]; D = np.where(a[..., 3] > .5, a[..., 0], 999.); bpy.data.images.remove(im)
for o, v in kept.items():
    for i, m in enumerate(v): o.data.materials[i] = m
dai.data.materials[0] = dk[0]

# ---- 2. 元の画像：背景を切り分け、縁の色を外へ少し広げ、くっきり大きくする
import cv2
img = cv2.imread(REF)[:, :, :3]; k = np.ones((3, 3), np.uint8); sm = cv2.GaussianBlur(img, (0, 0), 1.2).astype(np.float32); lc, rc = [np.median(sm[:, a:b], axis=1) for a, b in ((20, 130), (1030, 1140))]; t_ = np.linspace(0, 1, W)[None, :, None]; near = (np.abs(sm - (lc[:, None] * (1 - t_) + rc[:, None] * t_)).max(2) < 11).astype(np.uint8)
n_, lab = cv2.connectedComponents(cv2.morphologyEx(near, cv2.MORPH_OPEN, k)); edge = set(lab[:, 0]) | set(lab[:, -1]) | set(lab[0]); fg = (~np.isin(lab, [e_ for e_ in edge if e_])).astype(np.uint8); fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k); al = cv2.erode(cv2.resize((D < 900).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA), k); tail = np.zeros((H, W), np.uint8); tail[230:470, 800:990] = 1; fg = np.where((tail > 0) & (al > 0), 1, fg).astype(np.uint8); cv2.imwrite(TMP + "/fg.png", fg * 255); core = cv2.erode(fg, k, iterations=3)
from scipy.ndimage import distance_transform_edt
dist, ix = distance_transform_edt(core == 0, return_indices=True); img2 = img[ix[0], ix[1]]; ok = (dist < 8).astype(np.float32); big = cv2.resize(img2, (W * K, H * K), interpolation=cv2.INTER_LANCZOS4); bl = cv2.GaussianBlur(big, (0, 0), 3.2); big = np.clip(big.astype(np.float32) * 1.7 - bl.astype(np.float32) * .7, 0, 255); cv2.imwrite(TMP + "/photo.png", big.astype(np.uint8))
D2 = cv2.erode(D.astype(np.float32), np.ones((3, 3))); D3 = cv2.dilate(np.where(D > 900, 0, D).astype(np.float32), np.ones((5, 5))); om = cv2.resize(cv2.GaussianBlur(ok, (0, 0), 1.0), (W * 3, H * 3))
def pack(name, arr): h, w = arr.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True); i.pixels.foreach_set(np.dstack([arr, np.ones((h, w), np.float32)])[::-1].astype(np.float32).ravel()); i.pack(); return i
DM = pack("depthmap", np.dstack([D.astype(np.float32), D3, om])); PH = bpy.data.images.load(TMP + "/photo.png"); PH.pack()

# ---- 3. 写す：右側（奥）は左右対称の位置から。見えない所は元の塗装
def project(m, strength=1.0):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; N = lambda *a, **k: node(nt, *a, **k); mth = lambda *a: M_(nt, *a)
    sp = N("ShaderNodeSeparateXYZ", Vector=N("ShaderNodeTexCoord").outputs["Object"]).outputs; g = N("ShaderNodeVectorTransform", dict(vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"), Vector=N("ShaderNodeNewGeometry").outputs["True Normal"]).outputs[0]; ns = N("ShaderNodeSeparateXYZ", Vector=g).outputs
    rng = lambda v, a, b: N("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=v, From_Min=a, From_Max=b).outputs[0]; kx = G.PX * G.DIST / W; ky = G.PX * G.DIST / H
    def look(k):
        """k=1 その場所のまま / k=-1 左右反対側の場所 → (色, 見えている度合い)"""
        Pm = N("ShaderNodeCombineXYZ", X=sp[0], Y=mth("MULTIPLY", sp[1], k), Z=sp[2]).outputs[0]; Nm = N("ShaderNodeCombineXYZ", X=ns[0], Y=mth("MULTIPLY", ns[1], k), Z=ns[2]).outputs[0]
        rel = N("ShaderNodeVectorMath", dict(operation="SUBTRACT"), i0=Pm, i1=tuple(E)).outputs[0]; z = mth("MULTIPLY", dot(nt, rel, V), -1.0)
        uv = N("ShaderNodeCombineXYZ", X=mth("ADD", mth("MULTIPLY", mth("DIVIDE", dot(nt, rel, R), z), kx), .5), Y=mth("ADD", mth("MULTIPLY", mth("DIVIDE", dot(nt, rel, U), z), ky), .5)).outputs[0]
        dm = N("ShaderNodeSeparateColor", Color=N("ShaderNodeTexImage", dict(image=DM, interpolation="Closest", extension="CLIP"), Vector=uv).outputs[0]).outputs; om_ = N("ShaderNodeSeparateColor", Color=N("ShaderNodeTexImage", dict(image=DM, interpolation="Linear", extension="CLIP"), Vector=uv).outputs[0]).outputs[2]
        eye = N("ShaderNodeVectorMath", dict(operation="NORMALIZE"), i0=N("ShaderNodeVectorMath", dict(operation="SCALE"), i0=rel, Scale=-1.0).outputs[0]).outputs[0]; face = N("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=Nm, i1=eye).outputs["Value"]
        lim = mth("ADD", mth("MINIMUM", mth("SUBTRACT", dm[1], dm[0]), .12), .035); vis = mth("LESS_THAN", mth("SUBTRACT", z, dm[0]), lim); mask = mth("MULTIPLY", mth("MULTIPLY", vis, rng(face, .05, .18)), rng(om_, .35, .65))
        c_ = N("ShaderNodeTexImage", dict(image=PH, interpolation="Cubic", extension="EXTEND"), Vector=uv).outputs[0]
        if base(m) == "redp": q = N("ShaderNodeSeparateColor", Color=c_).outputs; mask = mth("MULTIPLY", mask, rng(mth("DIVIDE", q[0], mth("ADD", q[2], .004)), 1.3, 2.0))      # 赤い装甲には赤い所だけ写す
        return c_, mask
    (ca, ma), (cb, mb) = look(1.0), look(-1.0); mask = mth("MULTIPLY", mth("MAXIMUM", ma, mb), strength); col = N("ShaderNodeMix", dict(data_type="RGBA"), i0=ma); nt.links.new(cb, col.inputs[6]); nt.links.new(ca, col.inputs[7]); col = col.outputs[2]
    lum = N("ShaderNodeRGBToBW", Color=col).outputs[0]; bump = N("ShaderNodeBump", Strength=.2, Distance=.02, Height=lum).outputs[0]; metal = base(m) in ("gun", "steel", "bronze", "wire", "tooth", "copper", "chrome")
    b = N("ShaderNodeBsdfPrincipled", Base_Color=N("ShaderNodeHueSaturation", Saturation=1.08, Value=GAIN, Color=col).outputs[0], Roughness=.45 if metal else .55, Metallic=0.0, Normal=bump, Specular_IOR_Level=.35 if metal else .2)
    if base(m) != "glassA":      # 見えない所の塗装は、元の画像と同じ暗さに
        o2 = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED" and n != b), None)
        if o2:
            q = o2.inputs["Base Color"]; c0 = q.links[0].from_socket if q.links else tuple(q.default_value); nt.links.new(N("ShaderNodeHueSaturation", Saturation=1.1, Value=DIM.get(base(m), .6), Color=c0).outputs[0], q); rg = o2.inputs["Roughness"]
            if not rg.links: rg.default_value = max(rg.default_value, .45)
            o2.inputs["Metallic"].default_value = min(o2.inputs["Metallic"].default_value, .6) if not o2.inputs["Metallic"].links else 0
    mx = N("ShaderNodeMixShader", Fac=mask, i1=old, i2=b.outputs[0]).outputs[0]; nt.links.new(mx, out.inputs[0])
DIM = dict(p1=.5, redp=.8, steel=.35, chrome=.5, bronze=.4, tooth=.8, gun=.8)
GAIN = float(os.environ.get("GAIN", .98))
for m in keep:
    if base(m) in ("glassL", "lampb", "canglow", "pilot", "cage", "antm"): continue
    project(m, .75 if base(m) == "glassA" else 1.0)

if BARE:
    [bpy.data.objects.remove(o) for o in (dai, cam)]; bpy.ops.wm.save_as_mainfile(filepath=DST); print("SAVED", DST); sys.exit()

# ---- 4. 撮影台：黒い床と、中央がほのかに明るい灰色の背景
def mat(name, col, rough, grain=0.0, spec=.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    if grain: n = node(nt, "ShaderNodeTexNoise", Vector=node(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=38.0, Detail=3.0); nt.links.new(node(nt, "ShaderNodeBump", Strength=grain, Distance=.03, Height=n.outputs[0]).outputs[0], b.inputs["Normal"])
    return m
def mesh(name, V_, F, m): me = bpy.data.meshes.new(name); me.from_pydata(V_, [], F); me.materials.append(m); o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return o
# 背景の明るさは、元の画像の機体がない列から 1 行ずつ写し取る
row = np.median(cv2.GaussianBlur(img, (0, 0), 6)[:, 1040:1150].astype(np.float32) / 255, axis=1); row = np.repeat(.82 * np.power(row, 2.2).mean(1, keepdims=True), 3, 1); row = cv2.GaussianBlur(row, (1, 0), 0, sigmaY=9) if 0 else row
BG = pack("backdrop", np.repeat(row[:, None, :], 8, 1).astype(np.float32))
wm = lambda nt: node(nt, "ShaderNodeTexImage", dict(image=BG, extension="EXTEND"), Vector=node(nt, "ShaderNodeTexCoord").outputs["Window"]).outputs[0]
fm = mat("floor", (.030, .030, .031), .5, .9, .35); nt = fm.node_tree; b = nt.nodes["Principled BSDF"]; rel = node(nt, "ShaderNodeVectorMath", dict(operation="LENGTH"), i0=node(nt, "ShaderNodeTexCoord").outputs["Object"]).outputs["Value"]; fd = node(nt, "ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=rel, From_Min=3.0, From_Max=7.5).outputs[0]
gr = node(nt, "ShaderNodeTexNoise", Vector=node(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=30.0, Detail=2.0).outputs[0]; em = node(nt, "ShaderNodeEmission", Color=wm(nt), Strength=node(nt, "ShaderNodeMapRange", Value=gr, From_Min=.3, From_Max=.7, To_Min=.88, To_Max=1.12).outputs[0])
nt.links.new(node(nt, "ShaderNodeMixShader", Fac=fd, i1=b.outputs[0], i2=em.outputs[0]).outputs[0], nt.nodes["Material Output"].inputs[0])
a_ = np.arange(64) * math.pi / 32; fl = mesh("floor", [(18 * math.cos(x), 18 * math.sin(x), 0) for x in a_], [tuple(range(64))], fm); fl.location = (.35, 0, G.GZ)
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; bg.inputs[0].default_value = (.30, .31, .33, 1); b2 = node(nt, "ShaderNodeBackground", Color=wm(nt)); nt.links.new(node(nt, "ShaderNodeMixShader", Fac=node(nt, "ShaderNodeLightPath").outputs["Is Camera Ray"], i1=bg.outputs[0], i2=b2.outputs[0]).outputs[0], nt.nodes["World Output"].inputs[0])
def area(n, loc, to, size, power, col=(1, 1, 1)):
    from mathutils import Vector
    l = bpy.data.lights.new(n, "AREA"); l.energy, l.size, l.color = power, size, col; o = bpy.data.objects.new(n, l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
mid = G.CEN; area("front", mid + V * 14 + U * 6 - R * 4, mid, 11, 1700); area("top", mid + U * 13, mid, 10, 700); area("rim", mid - V * 11 + U * 7 + R * 7, mid, 5, 260, (.9, .95, 1)); area("left", mid - R * 13 + V * 4 + U * 2, mid, 7, 500, (.93, .97, 1))

# ---- 5. 回転台
piv = bpy.data.objects.new("turn", None); s.collection.objects.link(piv); piv.location = (.35, 0, 0)
for o in (*body, dai): o.parent = piv; o.matrix_parent_inverse = Matrix.Translation((-.35, 0, 0))
s.frame_start, s.frame_end = 1, 168; piv.rotation_euler.z = 0; piv.keyframe_insert("rotation_euler", index=2, frame=1); piv.rotation_euler.z = -2 * math.pi; piv.keyframe_insert("rotation_euler", index=2, frame=169)
act = piv.animation_data.action
for fc in act.layers[0].strips[0].channelbags[0].fcurves: [setattr(k_, "interpolation", "LINEAR") for k_ in fc.keyframe_points]
s.frame_set(1); s.cycles.use_denoising = True; s.cycles.samples = 48; s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"; s.cycles.filter_width = 1.5; s.render.film_transparent = False; f.file_format = "PNG"; f.color_mode = "RGB"; f.color_depth = "8"; s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.view_settings.exposure = 0; s.view_settings.gamma = 1
s.render.resolution_x, s.render.resolution_y = W, H; s.render.use_compositing = False; [bpy.data.materials.remove(m) for m in (d, hole)]; bpy.ops.wm.save_as_mainfile(filepath=DST); print("SAVED", DST)
