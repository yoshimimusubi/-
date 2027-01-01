"""fit.py の結果を使い、元の画像の塗装を立体へ写して撮影台に置く。
python paint.py 元.blend 元の画像 合わせた.npz 完成.blend"""
import bpy, sys, os, math, tempfile, numpy as np, cv2
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, label
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fit import axes, proj, W, H
SRC, REF, NPZ, DST = [os.path.abspath(a) for a in sys.argv[1:5]]; z = np.load(NPZ); V2, q, c0, M, B, FLY = z["V2"], z["q"], z["c0"], z["M"], z["B"], bool(z["fly"]); TMP = tempfile.mkdtemp(); K = 3
bpy.ops.wm.open_mainfile(filepath=SRC); s = bpy.context.scene; body = bpy.data.objects["body"]; s.timeline_markers.clear()
for o in list(bpy.data.objects):
    if o != body: bpy.data.objects.remove(o)
R, U, V = axes(*q[:3]); D0 = math.exp(q[3]); E = c0 + V * D0; F = q[4] * D0
if not FLY:      # 足を床へ：画面上の位置はそのままで、奥行きだけ動かして元の高さに戻す
    Z0 = z["V"][:, 2]; fz = np.percentile(Z0, .05); hz = np.percentile(Z0, 99) - fz; wz = np.clip((.42 - (Z0 - fz) / hz) / .3, 0, 1); wz = wz * wz * (3 - 2 * wz); pz, tz = proj(V2, q, c0); lim = .2 * np.ptp(np.percentile(tz, (1, 99)))
    def ground(p, t): d_ = ((p[:, :1] - q[5]) * R - (p[:, 1:2] - q[6]) * U) / F - V; t1 = np.where(d_[:, 2] < -.04, (Z0 - E[2]) / np.minimum(d_[:, 2], -.04), t); dt = lim * np.tanh((t1 - t) / lim) * wz; return d_, t + dt
    d_, t_ = ground(pz, tz); V2 = E + d_ * t_[:, None]; B = np.c_[B[:, :2], ground(B[:, :2], B[:, 2])[1]]
me = body.data; body.animation_data_clear(); body.matrix_world = Matrix(); me.vertices.foreach_set("co", V2.astype(np.float32).ravel())
# 輪郭の外へ大きくはみ出した、離れた小部品は外す
import bmesh
NV = len(V2); par = np.arange(NV); ed = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
nc, cl = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), (NV, NV)), directed=False); p2, zz = proj(V2, q, c0); out = distance_transform_edt(M == 0); ix = np.clip(p2.astype(int), 0, (W - 1, H - 1)); far = (out[ix[:, 1], ix[:, 0]] > 12); cnt = np.bincount(cl, minlength=nc); bad = (np.bincount(cl, far, nc) / cnt > .7)[cl]
at = me.attributes.new("mir", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.c_[B[:, 0] / W, 1 - B[:, 1] / H, B[:, 2]].astype(np.float32).ravel())
if bad.any() and bad.mean() < .35: bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(bad)[0]], context="VERTS"); bm.to_mesh(me); bm.free()
c = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", c); s.collection.objects.link(cam); s.camera = cam; cam.matrix_world = Matrix(((R[0], U[0], V[0], E[0]), (R[1], U[1], V[1], E[1]), (R[2], U[2], V[2], E[2]), (0, 0, 0, 1))); c.sensor_width = 36; c.lens = 36 * F / W; c.clip_end = 2000; c.shift_x = (W / 2 - q[5]) / W; c.shift_y = (q[6] - H / 2) / W
def node(nt, t, props=None, **inp):
    n = nt.nodes.new(t); [setattr(n, k, v) for k, v in (props or {}).items()]
    for k, v in inp.items():
        i = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
        if hasattr(v, "is_output"): nt.links.new(v, i)
        else: i.default_value = v
    return n
M_ = lambda nt, op, a, b=0.0: node(nt, "ShaderNodeMath", dict(operation=op), i0=a, i1=b).outputs[0]; dot = lambda nt, a, b: node(nt, "ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=a, i1=tuple(b)).outputs["Value"]; base = lambda m: m.name.split(".")[0]
# ---- 1. 奥行きの地図
d = bpy.data.materials.new("depth"); d.use_nodes = True; nt = d.node_tree; nt.nodes.clear(); dep = M_(nt, "SUBTRACT", float(E @ V), dot(nt, node(nt, "ShaderNodeNewGeometry").outputs["Position"], V)); nt.links.new(node(nt, "ShaderNodeEmission", Color=dep).outputs[0], node(nt, "ShaderNodeOutputMaterial").inputs[0])
f = s.render.image_settings; s.render.engine = "CYCLES"; s.world = None; s.render.resolution_percentage = 100; s.cycles.use_adaptive_sampling = False; s.render.use_compositing = False
def depth(objs):
    kept = {o: list(o.data.materials) for o in objs}; s.cycles.use_denoising = False; s.cycles.samples = 1; s.cycles.pixel_filter_type = "BOX"; s.cycles.filter_width = .01; s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = W * 2, H * 2; f.file_format = "OPEN_EXR"; f.color_mode = "RGBA"; f.color_depth = "32"; s.render.filepath = TMP + "/d.exr"
    for o in objs: [o.data.materials.__setitem__(i, d) for i in range(len(o.data.materials))]
    bpy.ops.render.render(write_still=True); im = bpy.data.images.load(TMP + "/d.exr"); im.colorspace_settings.name = "Non-Color"; a = np.array(im.pixels[:], np.float32).reshape(H * 2, W * 2, 4)[::-1]; bpy.data.images.remove(im); os.remove(TMP + "/d.exr")
    for o, v in kept.items(): [o.data.materials.__setitem__(i, m) for i, m in enumerate(v)]
    return np.where(a[..., 3] > .5, a[..., 0], 9999.).astype(np.float32)
un0 = float(np.abs(V2 - c0).max()) / 5; D = depth([body])
# ---- 2. 立体にない部分を、写真の輪郭からふくらませて補う
S = 3; w, h = W // S, H // S; m_ = cv2.resize(M, (w, h), interpolation=cv2.INTER_AREA) > 0; cov = cv2.resize((D < 9000).astype(np.uint8), (w, h), interpolation=cv2.INTER_AREA) > 0; un = m_ & ~cv2.morphologyEx(cov.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool); L, n = label(un, np.ones((3, 3))); objs = [body]; area_ = 0
if n:
    sz = np.bincount(L.ravel()); L[sz[L] < 14] = 0; un = L > 0
if un.any():
    Ds = cv2.resize(np.where(D > 9000, 0, D), (w, h), interpolation=cv2.INTER_NEAREST); nr = distance_transform_edt(~((Ds > 0) & cov), return_distances=False, return_indices=True); dz = Ds[nr[0], nr[1]]
    BT = cKDTree(V2[~bad]); L, n = label(un, np.ones((3, 3))); fz0 = float(np.percentile(z["V"][:, 2], .05)); low = H * 0 + float(np.percentile(p2[:, 1], 62)); dlo, dhi = np.percentile(zz, (1, 99)); gyy, gxx = np.mgrid[0:h, 0:w]; SL = .5 * S / q[4]
    for j in range(1, n + 1):
        k_ = L == j; yj, xj = np.nonzero(k_); ring = cv2.dilate(k_.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & cov & ~k_; yr, xr = np.nonzero(ring); v0 = Ds[ring] if len(yr) else dz[k_]; md = float(np.median(v0)); pl = np.full(len(yj), md); foot = False
        if not FLY and (yj.max() + 1) * S > low and np.ptp(yj) * S > .16 * np.ptp(np.nonzero(M)[0]) and len(yj) > 150:      # 脚：接地点の奥行きを床との交点から求める
            x0 = xj[yj >= yj.max() - 2].mean(); ray = ((x0 * S - q[5]) * R - ((yj.max() + 1) * S - q[6]) * U) / F - V; t0 = (fz0 - E[2]) / ray[2] if ray[2] < -.02 else -1
            if dlo - .5 < t0 < dhi + .5: pl[:] = t0 if abs(t0 - md) < .35 * (dhi - dlo) or not len(yr) else np.clip(t0, v0.min(), v0.max()); foot = True
        if not foot and len(yr) > 8:
            A_ = np.c_[xr - xr.mean(), yr - yr.mean(), np.ones(len(yr))]; wt = np.exp(-((v0 - md) / (.12 * (dhi - dlo) + 1e-6)) ** 2); co = np.linalg.lstsq(A_ * wt[:, None], v0 * wt, rcond=None)[0]; g_ = np.hypot(*co[:2]); co[:2] *= min(1, SL / max(g_, 1e-9)); pl = np.clip(co[0] * (xj - xr.mean()) + co[1] * (yj - yr.mean()) + co[2], dlo, dhi)
        pt = lambda z_: c0 + (((xj + .5) * S - q[5]) * z_ / F)[:, None] * R - (((yj + .5) * S - q[6]) * z_ / F)[:, None] * U + (D0 - z_)[:, None] * V
        if BT.query(pt(pl))[0].min() > .12 * un0: dn = np.hypot(nr[0][yj, xj] - yj, nr[1][yj, xj] - xj); k0 = dn.argmin(); pl = np.full(len(yj), float(Ds[nr[0][yj[k0], xj[k0]], nr[1][yj[k0], xj[k0]]]))      # 離れた部品は一番近い部品の奥行きへ
        dz[yj, xj] = pl
    de = distance_transform_edt(m_); cap = 13.; de = np.minimum(de, cap); th = np.sqrt(np.maximum(de * (2 * cap - de), 0)) * .75 + .25
    gr = cv2.dilate(un.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; gr &= m_; ys, xs = np.nonzero(gr); idx = -np.ones((h, w), int); idx[ys, xs] = np.arange(len(ys)); px = (np.c_[xs, ys] + .5) * S; zq = dz[ys, xs]; kk = F / zq; t_ = th[ys, xs] * S / kk; rx, uy = (px[:, 0] - q[5]) / kk, -(px[:, 1] - q[6]) / kk; P0 = c0 + rx[:, None] * R + uy[:, None] * U; fr = P0 + (D0 - zq + t_)[:, None] * V; bk = P0 + (D0 - zq - t_)[:, None] * V; n0 = len(ys)
    gap = BT.query(P0 + (D0 - zq)[:, None] * V)[0]
    a, b_, c_, d_ = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]; dq = np.stack([dz[:-1, :-1], dz[:-1, 1:], dz[1:, 1:], dz[1:, :-1]]); ok = (a >= 0) & (b_ >= 0) & (c_ >= 0) & (d_ >= 0) & (np.ptp(dq, axis=0) < .35 * un0); J, nj = label(ok); cj = np.bincount(J.ravel()); gj = np.full(nj + 1, 9e9); np.minimum.at(gj, J[ok], gap[a[ok]]); ok &= ~((gj > .12 * un0) & (cj < 260))[J]; Q = np.c_[a[ok], d_[ok], c_[ok], b_[ok]]; e = np.r_[Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]; key = {(x, y) for x, y in e}; rim = [(x, y) for x, y in key if (y, x) not in key]; Fc = [tuple(x) for x in Q] + [tuple(x + n0) for x in Q[:, ::-1]] + [(y, x, x + n0, y + n0) for x, y in rim]
    if Fc:
        pm = bpy.data.meshes.new("patch"); pm.from_pydata(np.r_[fr, bk].tolist(), [], Fc); pm.polygons.foreach_set("use_smooth", [True] * len(Fc)); src = next((m for m in me.materials if base(m) == "p1"), me.materials[0]); pm.materials.append(src.copy()); pm.materials[0].name = "patchp"; at = pm.attributes.new("mir", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.tile([-1., -1., 1e5], len(pm.vertices)).astype(np.float32)); po = bpy.data.objects.new("patch", pm); s.collection.objects.link(po); objs.append(po); area_ = un.sum() / m_.sum(); D = depth(objs)
# ---- 2.5 細かい凹凸：元の画像の溝・段差・ボルトを読み取り、面を細かく割って実際に彫る
def relief(img, M):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32) / 255; L = np.where(M > 0, L, cv2.blur(L * M, (25, 25)) / np.maximum(cv2.blur(M.astype(np.float32), (25, 25)), 1e-3)); loc = np.sqrt(cv2.GaussianBlur((L - cv2.GaussianBlur(L, (0, 0), 18)) ** 2, (0, 0), 30)) + .05; L = cv2.GaussianBlur(L, (0, 0), .9); h = np.zeros_like(L)
    for k, w in ((7, .8), (13, .8), (25, .5)): e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)); h += w * (np.tanh(.9 * cv2.morphologyEx(L, cv2.MORPH_TOPHAT, e) / loc) * .55 - np.tanh(1.1 * cv2.morphologyEx(L, cv2.MORPH_BLACKHAT, e) / loc))
    h += .7 * np.tanh(.8 * (cv2.GaussianBlur(L, (0, 0), 3) - cv2.GaussianBlur(L, (0, 0), 16)) / loc); return cv2.GaussianBlur(h, (0, 0), .8) * np.clip(distance_transform_edt(M) / 6 - .4, 0, 1)
FINE = "--flat" not in sys.argv; NT = 0
if FINE:
    im0 = cv2.imread(REF)[:, :, :3]; im0 = cv2.resize(im0, (W, H), interpolation=cv2.INTER_AREA) if im0.shape[1] != W else im0; HM = relief(im0, M).astype(np.float32); smp = lambda A, p: cv2.remap(A, (p[:, 0].astype(np.float32) - .5).reshape(-1, 128), (p[:, 1].astype(np.float32) - .5).reshape(-1, 128), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0).ravel()
    def samp(A, p): n_ = len(p); m_ = -n_ % 128; return smp(A, np.r_[p, np.full((m_, 2), -99.)])[:n_]
    for o in objs:
        x = o.data
        if o == body:
            bm = bmesh.new(); bm.from_mesh(x); bmesh.ops.triangulate(bm, faces=bm.faces[:]); tg = 3.4 / q[4]
            for _ in range(7):
                ed_ = [e for e in bm.edges if e.calc_length() > tg * 1.45]
                if not ed_ or len(bm.faces) > 420000: break
                bmesh.ops.subdivide_edges(bm, edges=ed_, cuts=1, use_grid_fill=False); bmesh.ops.triangulate(bm, faces=[f_ for f_ in bm.faces if len(f_.verts) > 3])
            bm.to_mesh(x); bm.free()
        n_ = len(x.vertices); P = np.empty(n_ * 3, np.float32); x.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float); N = np.empty(n_ * 3, np.float32); x.vertex_normals.foreach_get("vector", N); N = N.reshape(-1, 3); B_ = np.empty(n_ * 3, np.float32); x.attributes["mir"].data.foreach_get("vector", B_); B_ = B_.reshape(-1, 3)
        pa, za = proj(P, q, c0); da = cv2.erode(np.minimum(D, 9000), np.ones((3, 3))); tol = .1 * un0; seeA = (np.abs(samp(da, pa * 2) - za) < tol) & (N @ V > .05); pb = np.c_[B_[:, 0] * W, (1 - B_[:, 1]) * H]; seeB = (np.abs(samp(da, pb * 2) - B_[:, 2]) < tol * 1.5) & (N @ (V * [1, -1, 1]) > .05)
        hv = np.where(seeA, samp(HM, pa), np.where(seeB, samp(HM, pb), .8 * samp(HM, pa) * np.clip(np.abs(N @ V) * 4 - .6, 0, 1))); P2 = P + N * (np.clip(hv, -1.3, 1.0) * .042 * un0)[:, None]; x.vertices.foreach_set("co", P2.astype(np.float32).ravel()); x.update(); NT += len(x.polygons)
    D = depth(objs)
# ---- 3. 写真：縁の色を外へ広げ、くっきり大きく
img = cv2.imread(REF)[:, :, :3]; img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA if img.shape[1] > W else cv2.INTER_CUBIC); core = cv2.erode(M, np.ones((3, 3), np.uint8), iterations=2); dist, ix = distance_transform_edt(core == 0, return_indices=True); big = cv2.resize(img[ix[0], ix[1]], (W * K, H * K), interpolation=cv2.INTER_LANCZOS4); big = np.clip(big.astype(np.float32) * 1.6 - cv2.GaussianBlur(big, (0, 0), 2.6).astype(np.float32) * .6, 0, 255).astype(np.uint8); cv2.imwrite(TMP + "/p.jpg", big, [1, 93]); PH = bpy.data.images.load(TMP + "/p.jpg"); PH.pack()
D3 = cv2.dilate(np.where(D > 9000, 0, D), np.ones((5, 5))); om = cv2.resize(cv2.GaussianBlur((dist < 16).astype(np.float32), (0, 0), 1.5), (W * 2, H * 2)); un_ = rad = float(np.abs(V2 - c0).max()) / 5
def pack(name, arr): h_, w_ = arr.shape[:2]; i = bpy.data.images.new(name, w_, h_, alpha=False, float_buffer=True, is_data=True); i.pixels.foreach_set(np.dstack([arr, np.ones((h_, w_), np.float32)])[::-1].astype(np.float32).ravel()); i.file_format = "OPEN_EXR"; i.pack(); return i
DM = pack("depthmap", np.dstack([D, D3, om])); fgc = img[core > 0].astype(np.float32) / 255; fgl = float(np.median((fgc ** 2.2).mean(1)))
def project(m):
    nt = m.node_tree; o_ = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); old = o_.inputs[0].links[0].from_socket; N = lambda *a, **k: node(nt, *a, **k); mth = lambda *a: M_(nt, *a); rng = lambda v, a, b: N("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=v, From_Min=a, From_Max=b).outputs[0]
    Ps = N("ShaderNodeTexCoord").outputs["Object"]; Nn = N("ShaderNodeVectorTransform", dict(vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT"), Vector=N("ShaderNodeNewGeometry").outputs["True Normal"]).outputs[0]
    rel = N("ShaderNodeVectorMath", dict(operation="SUBTRACT"), i0=Ps, i1=tuple(E)).outputs[0]; zA = mth("MULTIPLY", dot(nt, rel, V), -1.0); uvA = N("ShaderNodeCombineXYZ", X=mth("ADD", mth("MULTIPLY", mth("DIVIDE", dot(nt, rel, R), zA), F / W), q[5] / W), Y=mth("ADD", mth("MULTIPLY", mth("DIVIDE", dot(nt, rel, U), zA), F / H), 1 - q[6] / H)).outputs[0]
    ms = N("ShaderNodeSeparateXYZ", Vector=N("ShaderNodeAttribute", dict(attribute_name="mir")).outputs["Vector"]).outputs; uvB = N("ShaderNodeCombineXYZ", X=ms[0], Y=ms[1]).outputs[0]; face = lambda ax: dot(nt, Nn, ax); Vm = V * np.array([1, -1, 1])
    def look(uv, zz, fc, tol):
        tx = lambda im, it, ex: N("ShaderNodeTexImage", dict(image=im, interpolation=it, extension=ex), Vector=uv).outputs[0]; dm = N("ShaderNodeSeparateColor", Color=tx(DM, "Closest", "CLIP")).outputs; o2 = N("ShaderNodeSeparateColor", Color=tx(DM, "Linear", "CLIP")).outputs[2]; lim = mth("ADD", mth("MINIMUM", mth("SUBTRACT", dm[1], dm[0]), .14 * un_), tol * un_); vis = mth("LESS_THAN", mth("SUBTRACT", zz, dm[0]), lim); om_ = rng(o2, .35, .65)
        return tx(PH, "Cubic", "EXTEND"), mth("MULTIPLY", mth("MULTIPLY", vis, rng(fc, .03, .16)), om_), om_
    ca, ma, oa = look(uvA, zA, face(V), .05); cb, mb, _ = look(uvB, ms[2], face(Vm), .12); mc = mth("MULTIPLY", oa, rng(mth("ABSOLUTE", face(V)), .12, .32))
    mix = lambda fa, a, b: (lambda n: (nt.links.new(a, n.inputs[6]), nt.links.new(b, n.inputs[7]), n.outputs[2])[2])(N("ShaderNodeMix", dict(data_type="RGBA"), i0=fa)); col = mix(ma, mix(mb, ca, cb), ca); mask = mth("MAXIMUM", mth("MAXIMUM", ma, mb), mth("MULTIPLY", mc, .92))
    metal = base(m) in ("gun", "steel", "bronze", "iron", "copper", "chrome"); b = N("ShaderNodeBsdfPrincipled", Base_Color=N("ShaderNodeHueSaturation", Saturation=1.06, Value=.98, Color=col).outputs[0], Roughness=.45 if metal else .55, Normal=N("ShaderNodeBump", Strength=.2, Distance=.02 * un_, Height=N("ShaderNodeRGBToBW", Color=col).outputs[0]).outputs[0], Specular_IOR_Level=.35 if metal else .2)
    # 写らない所：元の塗装を写真の明るさに寄せる
    o2 = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED" and n != b), None)
    if o2 and not o2.inputs["Emission Strength"].default_value:
        i = o2.inputs["Base Color"]; k0 = i.links[0].from_socket if i.links else tuple(i.default_value); nt.links.new(N("ShaderNodeHueSaturation", Value=.55, Color=k0).outputs[0], i); i = o2.inputs["Roughness"]
        if not i.links: i.default_value = max(i.default_value, .45)
        if not o2.inputs["Metallic"].links: o2.inputs["Metallic"].default_value = min(o2.inputs["Metallic"].default_value, .5)
    nt.links.new(N("ShaderNodeMixShader", Fac=mask, i1=old, i2=b.outputs[0]).outputs[0], o_.inputs[0])
for m in {m for o in objs for m in o.data.materials if m}:
    if base(m) not in ("pilot", "screen"): project(m)
# ---- 4. 撮影台
def mat(name, col, rough, grain=0.0, spec=.3):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = spec
    if grain: nt.links.new(node(nt, "ShaderNodeBump", Strength=grain, Distance=.03, Height=node(nt, "ShaderNodeTexNoise", Vector=node(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=38.0, Detail=3.0).outputs[0]).outputs[0], b.inputs["Normal"])
    return m
def mesh(name, V_, F_, m): x = bpy.data.meshes.new(name); x.from_pydata(V_, [], F_); x.materials.append(m); o = bpy.data.objects.new(name, x); s.collection.objects.link(o); return o
Z = V2[~bad] if bad.any() and bad.mean() < .35 else V2; lo, hi = np.percentile(Z, .05, 0), np.percentile(Z, 99.95, 0); CX, CY = (lo[:2] + hi[:2]) / 2; GZ = lo[2] - (1.5 * un_ if FLY else 0.0); mid = np.array([CX, CY, (GZ + hi[2]) / 2]); rr = float(np.hypot(Z[:, 0] - CX, Z[:, 1] - CY).max()); hh = float(hi[2] - GZ)
bgm = cv2.dilate(M, np.ones((31, 31), np.uint8)) == 0; lin = (cv2.GaussianBlur(img, (0, 0), 6).astype(np.float32) / 255) ** 2.2; row = np.array([np.median(lin[y][bgm[y]].mean(1)) if bgm[y].sum() > 40 else np.nan for y in range(H)]); ok = ~np.isnan(row); row = np.interp(np.arange(H), np.nonzero(ok)[0], row[ok]) if ok.any() else np.full(H, .03); row = cv2.GaussianBlur(row.astype(np.float32).reshape(-1, 1), (1, 0), sigmaX=1, sigmaY=14) * .85
BG = pack("backdrop", np.repeat(np.repeat(row[:, :, None], 8, 1), 3, 2)); wm = lambda nt: node(nt, "ShaderNodeTexImage", dict(image=BG, extension="EXTEND"), Vector=node(nt, "ShaderNodeTexCoord").outputs["Window"]).outputs[0]
fm = mat("floor", (.030, .030, .031), .5, .9, .35); nt = fm.node_tree; fd = node(nt, "ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=node(nt, "ShaderNodeVectorMath", dict(operation="LENGTH"), i0=node(nt, "ShaderNodeTexCoord").outputs["Object"]).outputs["Value"], From_Min=rr * 1.3, From_Max=rr * 3.2).outputs[0]; nt.links.new(node(nt, "ShaderNodeMixShader", Fac=fd, i1=nt.nodes["Principled BSDF"].outputs[0], i2=node(nt, "ShaderNodeEmission", Color=wm(nt)).outputs[0]).outputs[0], nt.nodes["Material Output"].inputs[0])
a_ = np.arange(64) * math.pi / 32; fl = mesh("floor", [(5 * rr * math.cos(x), 5 * rr * math.sin(x), 0) for x in a_], [tuple(range(64))], fm); fl.location = (CX, CY, GZ)
if FLY:
    gm = mat("acryl", (.75, .8, .85), .08); gm.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .9
    for nm, r0, z0, z1 in (("rod", .07 * un_, GZ, mid[2] + .1 * hh), ("disc", .9 * un_, GZ + .01, GZ + .09 * un_)): a_ = np.arange(40) * math.pi / 20; n_ = 40; objs.append(mesh(nm, [(CX + r0 * math.cos(x), CY + r0 * math.sin(x), y) for y in (z0, z1) for x in a_], [(i, (i + 1) % n_, (i + 1) % n_ + n_, i + n_) for i in range(n_)] + [tuple(range(n_))[::-1], tuple(range(n_, 2 * n_))], gm))
wd = bpy.data.worlds.new("w"); s.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes["Background"]; bg.inputs[0].default_value = (.30, .31, .33, 1); nt.links.new(node(nt, "ShaderNodeMixShader", Fac=node(nt, "ShaderNodeLightPath").outputs["Is Camera Ray"], i1=bg.outputs[0], i2=node(nt, "ShaderNodeBackground", Color=wm(nt)).outputs[0]).outputs[0], nt.nodes["World Output"].inputs[0])
def area(n, loc, size, power, col=(1, 1, 1)): l = bpy.data.lights.new(n, "AREA"); l.energy, l.size, l.color = power * un_ ** 2, size * un_, col; o = bpy.data.objects.new(n, l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(mid) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
V_, U_, R_ = V * un_, U * un_, R * un_; area("front", mid + V_ * 14 + U_ * 6 - R_ * 4, 11, 1700); area("top", mid + U_ * 13, 10, 700); area("rim", mid - V_ * 11 + U_ * 7 + R_ * 7, 5, 260, (.9, .95, 1)); area("left", mid - R_ * 13 + V_ * 4 + U_ * 2, 7, 500, (.93, .97, 1))
# ---- 5. 回転台と、回転用のカメラ
piv = bpy.data.objects.new("turn", None); s.collection.objects.link(piv); piv.location = (CX, CY, 0)
for o in objs: o.parent = piv; o.matrix_parent_inverse = Matrix.Translation((-CX, -CY, 0))
NF = 72; s.render.fps = 24; s.frame_start, s.frame_end = 1, NF; piv.rotation_euler.z = 0; piv.keyframe_insert("rotation_euler", index=2, frame=1); piv.rotation_euler.z = -2 * math.pi; piv.keyframe_insert("rotation_euler", index=2, frame=NF + 1)
for fc in piv.animation_data.action.layers[0].strips[0].channelbags[0].fcurves: [setattr(k_, "interpolation", "LINEAR") for k_ in fc.keyframe_points]
el = max(math.radians(8), min(q[1], math.radians(22))); R1, U1, V1 = axes(q[0], el); c2 = bpy.data.cameras.new("turncam"); t2 = bpy.data.objects.new("turncam", c2); s.collection.objects.link(t2); c2.sensor_width = 36; c2.lens = 70; c2.clip_end = 2000; hx, hy = 18 / 70, 18 / 70 * 9 / 16; ps = Z[:: max(1, len(Z) // 1500)] - np.array([CX, CY, mid[2]]); an = np.arange(24) * math.pi / 12; rp = np.concatenate([np.c_[ps[:, 0] * math.cos(t) - ps[:, 1] * math.sin(t), ps[:, 0] * math.sin(t) + ps[:, 1] * math.cos(t), ps[:, 2]] for t in an] + [np.array([[0, 0, GZ - mid[2]]])]); dd = float(np.maximum(np.abs(rp @ R1) / hx, np.abs(rp @ U1) / hy).__add__(rp @ V1).max()) * 1.05; e1 = mid + V1 * dd; t2.matrix_world = Matrix(((R1[0], U1[0], V1[0], e1[0]), (R1[1], U1[1], V1[1], e1[1]), (R1[2], U1[2], V1[2], e1[2]), (0, 0, 0, 1)))
s.frame_set(1); s.cycles.use_denoising = True; s.cycles.samples = 24; s.cycles.pixel_filter_type = "BLACKMAN_HARRIS"; s.cycles.filter_width = 1.5; s.render.film_transparent = False; f.file_format = "PNG"; f.color_mode = "RGB"; f.color_depth = "8"; s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.view_settings.exposure = 0; s.view_settings.gamma = 1; s.render.resolution_x, s.render.resolution_y = W, H; bpy.data.materials.remove(d); bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True); print("SAVED", os.path.basename(DST), "hokan %.3f nozoki %.3f men %d" % (area_, bad.mean(), NT))
