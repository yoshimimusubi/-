"""戦闘シーン：アングラーソナー精密版 対 ブリーチャー・ソーフィッシュ（24 コマ/秒）
python battle.py 機体.blend 敵.blend 出力フォルダ --part i/n [--samples 16] [--size 1280x720] [--frames 1,40,80]"""
import bpy, sys, os, math, time, argparse, numpy as np
from mathutils import Matrix, Vector
ap = argparse.ArgumentParser(); [ap.add_argument(a) for a in ("me", "en", "out")]; ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=16); ap.add_argument("--size", default="1280x720"); ap.add_argument("--frames"); ap.add_argument("--threads", type=int, default=0); ar = ap.parse_args()
A = lambda *a: np.array(a, float); FPS = 24
CUT = [0, 2.4, 4.2, 6.4, 8.0, 10.7, 12.8, 15.2]; NF = round(CUT[-1] * FPS)
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
def rot(ax, deg): return np.array(Matrix.Rotation(math.radians(deg), 4, ax))
def tr(v): M = np.eye(4); M[:3, 3] = v; return M
def about(c, M): c = np.asarray(c, float); return tr(c) @ M @ tr(-c)

# ================================================================ 場面を組む
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ar.en)); s = bpy.context.scene; s.timeline_markers.clear()
enemy = bpy.data.objects["body"]; enemy.name = "enemy"; enemy.animation_data_clear(); ev = np.empty(len(enemy.data.vertices) * 3, "f"); enemy.data.vertices.foreach_get("co", ev); ev = ev.reshape(-1, 3); EC = (ev.min(0) + ev.max(0)) / 2; tip = ev[ev[:, 0] < ev[:, 0].min() + .4].mean(0)
for o in list(s.objects):
    if o.name.startswith("stand") or o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
for m in list(bpy.data.materials): m.name = "E_" + m.name
NAMES = ("body", "jaw", "lantern", "tail", "propL", "propR")
with bpy.data.libraries.load(os.path.abspath(ar.me)) as (src, dst): dst.objects = [n for n in src.objects if n in NAMES]
ME = {o.name.split(".")[0]: o for o in dst.objects}
for o in ME.values(): s.collection.objects.link(o); o.parent = None
PIV = dict(jaw=A(-1.43, 0, 3.6), lantern=A(-3.08, 0, 5.95), tail=A(4.5, 0, 4.4), propL=A(2.14, -2.1, 3.77), propR=A(2.14, 2.1, 3.77)); HUB = A(.4, 0, 4.3)
def nd(nt, t, props=None, **inp):
    n = nt.nodes.new(t); [setattr(n, k, v) for k, v in (props or {}).items()]
    for k, v in inp.items():
        q = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k.replace("_", " ")]
        nt.links.new(v, q) if hasattr(v, "is_output") else setattr(q, "default_value", v)
    return n
mt = lambda nt, op, a, b=0.0, c=0.0: nd(nt, "ShaderNodeMath", dict(operation=op), i0=a, i1=b, i2=c).outputs[0]
def newmat(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree
def setout(nt, sh, vol=False): nt.links.new(sh, nd(nt, "ShaderNodeOutputMaterial").inputs[1 if vol else 0])
# 敵は砂色に。基地は嵐の夕暮れの暗さに
for m in enemy.data.materials:
    nt = m.node_tree
    for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
        q = b.inputs["Base Color"]
        if m.name.startswith(("E_p1", "E_p2", "E_white")) and q.links: l = q.links[0].from_socket; g = nd(nt, "ShaderNodeRGBToBW", Color=l).outputs[0]; mx = nd(nt, "ShaderNodeMix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0); nt.links.new(nd(nt, "ShaderNodeCombineColor", Red=g, Green=g, Blue=g).outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1.22, .98, .66, 1); nt.links.new(mx.outputs[2], q)
DARK = .30
for m in bpy.data.materials:
    if not m.name.startswith("E_") or not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type == "EMISSION" and n.outputs[0].links and n.outputs[0].links[0].to_node.type == "MIX_SHADER" and not n.inputs[1].links: n.inputs[1].default_value *= DARK
w = bpy.data.worlds.new("storm"); s.world = w; w.use_nodes = True; nt = w.node_tree; z = nd(nt, "ShaderNodeSeparateXYZ", Vector=nd(nt, "ShaderNodeNewGeometry").outputs["Incoming"]).outputs[2]; co = nd(nt, "ShaderNodeTexCoord").outputs["Generated"]
cl = nd(nt, "ShaderNodeTexNoise", Vector=nd(nt, "ShaderNodeMapping", Vector=co, Scale=(1, 1, 3.2)).outputs[0], Scale=2.6, Detail=7.0, Roughness=.6).outputs[0]; r = nd(nt, "ShaderNodeValToRGB", Fac=mt(nt, "MULTIPLY", z, -1.0)); e = r.color_ramp.elements; e[0].position, e[0].color = 0, (.155, .125, .105, 1); e[1].position, e[1].color = .5, (.022, .028, .038, 1); q = e.new(.10); q.color = (.085, .088, .098, 1)
mm = nd(nt, "ShaderNodeMix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=.85); nt.links.new(r.outputs[0], mm.inputs[6]); cr = nd(nt, "ShaderNodeValToRGB", Fac=cl); cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = .36, (.35, .36, .40, 1); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = .66, (1.5, 1.42, 1.32, 1); nt.links.new(cr.outputs[0], mm.inputs[7])
nt.links.new(mm.outputs[2], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 1.15
def light(n, kind, e_, col, size=1.0): l = bpy.data.lights.new(n, kind); l.energy, l.color = e_, col; setattr(l, {"SUN": "angle", "AREA": "size"}.get(kind, "shadow_soft_size"), size); o = bpy.data.objects.new(n, l); s.collection.objects.link(o); return o
def aim(o, loc, to): o.location = Vector(loc); o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
aim(light("moon", "SUN", 1.5, (.62, .76, 1), .12), (6, 14, 16), (0, 0, 0)); aim(light("glow", "SUN", .9, (1, .80, .62), .2), (-14, -20, 6), (0, 0, 2)); key = light("key", "AREA", 0, (.82, .9, 1), 7)
LAMP, FLASH, BOOM, HITL = light("lampl", "POINT", 0, (.55, .85, 1), .3), light("flash", "POINT", 0, (1, .66, .3), .25), light("boom", "POINT", 0, (1, .46, .16), 1.2), light("hit", "POINT", 0, (1, .7, .35), .2)
lm = bpy.data.materials.get("lampb"); lamp_em = [n for n in lm.node_tree.nodes if n.type == "EMISSION"] if lm else []
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.clip_end = 400
# 光る物（曳光弾・火花・発砲炎）、破片、煙、雨
def emis(name, col, k): m, nt = newmat(name); setout(nt, nd(nt, "ShaderNodeEmission", Color=(*col, 1), Strength=k).outputs[0]); return m
MATS = dict(tracer=emis("tracer", (1, .55, .18), 22), spark=emis("spark", (1, .62, .25), 26), tracerE=emis("tracerE", (1, .18, .08), 22), muzzle=emis("muzzle", (1, .62, .26), 16), ember=emis("ember", (1, .30, .06), 9))
m, nt = newmat("debris"); setout(nt, nd(nt, "ShaderNodeBsdfPrincipled", Base_Color=(.045, .036, .028, 1), Roughness=.7).outputs[0]); MATS["debris"] = m
m, nt = newmat("rain"); mx = nd(nt, "ShaderNodeMixShader", Fac=.34, i1=nd(nt, "ShaderNodeBsdfTransparent").outputs[0], i2=nd(nt, "ShaderNodeEmission", Color=(.50, .58, .68, 1), Strength=.55).outputs[0]); setout(nt, mx.outputs[0]); MATS["rain"] = m
DYN = {}
for k, m in MATS.items(): me = bpy.data.meshes.new(k); me.materials.append(m); o = bpy.data.objects.new("fx_" + k, me); s.collection.objects.link(o); DYN[k] = o; o.visible_shadow = k == "debris"
rg = np.random.default_rng(3); RN = 5200; RP = rg.uniform(0, 1, (RN, 3))
def streaks(k, P0, P1, W):
    """P0→P1 の細い棒（断面は三角）"""
    me = DYN[k].data; me.clear_geometry()
    if len(P0) == 0: return
    P0, P1 = np.atleast_2d(P0), np.atleast_2d(P1); W = np.broadcast_to(np.asarray(W, float), (len(P0),)); d = P1 - P0; d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); u = np.cross(d, np.where(np.abs(d[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u); V = []
    for P, k_ in ((P0, .35), (P1, 1.0)):
        for a in (0, 2.094, 4.189): V.append(P + (u * math.cos(a) + v * math.sin(a)) * (W * k_)[:, None])
    V = np.stack(V, 1).reshape(-1, 3); T = np.array([(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (0, 2, 1, 1), (3, 4, 5, 5)]); F = []
    b = np.arange(len(P0)) * 6; F = [tuple(x + i for x in q) for i in b for q in ((0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (0, 2, 1), (3, 4, 5))]; me.from_pydata(V.tolist(), [], F); me.update()
# 煙と火の玉：1 つの材料で、熱さ・濃さ・模様は物ごとの色で変える
m, nt = newmat("puff"); co = nd(nt, "ShaderNodeTexCoord").outputs["Object"]; inf = nd(nt, "ShaderNodeObjectInfo"); c3 = nd(nt, "ShaderNodeSeparateColor", Color=inf.outputs["Color"]).outputs; off = nd(nt, "ShaderNodeCombineXYZ", X=mt(nt, "MULTIPLY", c3[2], 50.0), Y=mt(nt, "MULTIPLY", c3[2], 31.0), Z=0.0).outputs[0]; n1 = nd(nt, "ShaderNodeTexNoise", Vector=nd(nt, "ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=off).outputs[0], Scale=1.7, Detail=5.0, Roughness=.62).outputs[0]
rr = nd(nt, "ShaderNodeVectorMath", dict(operation="LENGTH"), i0=co).outputs["Value"]; body_ = mt(nt, "ADD", mt(nt, "SUBTRACT", .78, rr), mt(nt, "MULTIPLY", mt(nt, "SUBTRACT", n1, .5), 1.9)); den = nd(nt, "ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=body_, From_Min=.02, From_Max=.30).outputs[0]; edge = mt(nt, "LESS_THAN", rr, .99); den = mt(nt, "MULTIPLY", mt(nt, "MULTIPLY", den, edge), mt(nt, "MULTIPLY", c3[1], 6.0))
hot = mt(nt, "MULTIPLY", nd(nt, "ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=mt(nt, "ADD", body_, mt(nt, "MULTIPLY", c3[0], .5)), From_Min=.55, From_Max=1.15).outputs[0], c3[0]); hr = nd(nt, "ShaderNodeValToRGB", Fac=hot); e = hr.color_ramp.elements; e[0].color = (.5, .03, .0, 1); e[1].color = (1, .72, .30, 1); q = e.new(.4); q.color = (1, .22, .03, 1)
pv = nd(nt, "ShaderNodeVolumePrincipled", Color=(.17, .15, .135, 1), Density=den, Anisotropy=.2, Emission_Strength=mt(nt, "MULTIPLY", mt(nt, "MULTIPLY", hot, den), 3.2), Emission_Color=hr.outputs[0]); setout(nt, pv.outputs[0], True); PUFFM = m
import bmesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); pm = bpy.data.meshes.new("puff"); bm.to_mesh(pm); bm.free(); pm.materials.append(PUFFM); PUFF = []
for i in range(14): o = bpy.data.objects.new("puff%d" % i, pm); s.collection.objects.link(o); PUFF.append(o)
# 発砲炎の形
def star(c, d, L, seed):
    r = np.random.default_rng(seed); P0, P1, W = [], [], []
    for i in range(6): v = d * r.uniform(.5, 1.1) + r.normal(0, .20 if i else 0, 3); P0.append(c); P1.append(c + v * L * (1.15 if i == 0 else r.uniform(.3, .75))); W.append(.11 * L if i == 0 else .05 * L)
    return P1, P0, W


# ================================================================ 動き（t は全体の秒）
def shot(t): i = max(k for k in range(7) if t >= CUT[k] - 1e-6); return i, t - CUT[i]
def angler(t):
    i, u = shot(t); bob = .10 * math.sin(t * 2.1); pos, yaw, pitch, roll, jaw_ = A(6, 0, bob), 0., 0., 2 * math.sin(t * 1.3), 4.
    if i == 0: pos = A(9.5 - 2.6 * u / 2.4, 0, bob); jaw_ = 19 * (1 - ss(.75, 1.25, u)) - 9 * ss(.75, 1.25, u) + 12 * ss(1.95, 2.4, u); pitch = -7 * ss(.7, 1.2, u) * (1 - ss(1.9, 2.4, u)); yaw = 1.2 * math.sin(u * 55) * ss(1.0, 1.2, u) * (1 - ss(1.7, 2.0, u))
    if i == 2: k = (u * 1 / .17) % 1; g = ss(.2, .25, u) * (1 - ss(1.95, 2.0, u)); pos = A(6.5 + .16 * (1 - k) * g, 0, bob); yaw = 3 * math.sin(u * 2.2); pitch = -1.2 * (1 - k) * g; jaw_ = -7
    if i == 4:
        bite = ss(.78, .90, u); free = ss(2.0, 2.15, u); pos = A(6 - 2.4 * ss(.3, .85, u) + .8 * ss(.9, 1.3, u), 0, bob - .5 * ss(.3, .7, u) + .55 * ss(.9, 1.4, u)); pitch = 9 * ss(.35, .75, u) - 13 * ss(.9, 1.4, u) + 4 * free; jaw_ = -12 + 24 * bite - 14 * free; yaw = 12 * math.sin((u - .9) * 7.5) * bite * (1 - free) - 26 * ss(1.75, 2.1, u) * (1 - ss(2.3, 2.7, u)); roll = 9 * math.sin((u - .9) * 7.5 + .8) * bite * (1 - free)
    if i == 5: pos = A(7.5, -1.5, bob); yaw = 8; jaw_ = -2
    if i == 6: pos = A(7.5 - 5.5 * u / 2.4, 0, bob + .1); jaw_ = 12 - 20 * ss(1.0, 1.35, u); pitch = -6 * ss(.95, 1.3, u); yaw = 1.0 * math.sin(u * 55) * ss(1.15, 1.3, u) * (1 - ss(1.9, 2.2, u))
    return dict(M=tr(pos) @ about(HUB, rot("Z", yaw) @ rot("Y", -pitch) @ rot("X", roll)), jaw=jaw_)
def enemyM(t):
    i, u = shot(t); pos, yaw, pitch, roll = A(-60, 0, 0), 180., 0., 0.; zl = 4.15 - tip[2]             # のこぎりの高さを口に合わせる
    if i == 1: k = u / 1.8; pos = A(-33 + 23 * k ** 1.25, 7.5 - 3.5 * k, zl + 1.6 - 1.0 * k); roll = 20 * math.sin(u * 2.6); yaw = 172 + 5 * math.sin(u * 2.4); pitch = -5 * (1 - k)
    if i == 2: pos = A(-22 + 3.4 * u, 2.6 * math.sin(u * 2.5), zl + .6 * math.sin(u * 3.1) + .5); roll = -26 * math.cos(u * 2.5); yaw = 180 + 9 * math.cos(u * 2.5)
    if i == 3: pos = A(-15 + 2.6 * u, .5 * math.sin(u * 3), zl + .25 * math.sin(u * 5)); hit = sum(math.exp(-(u - h) * 9) * (u > h) for h in HITS); roll = 7 * hit * math.sin(u * 60) + 5 * math.sin(u * 2.2); yaw = 180 + 4 * hit
    if i == 4:
        lock = ss(.75, .85, u); free = ss(1.98, 2.02, u); base = A(-16 + 12.2 * min(1, (u / .82)) ** 1.5, 0, zl); M = tr(base - A(0, 0, 0)) @ rot("Z", 180)
        if lock > 0:                                              # かまれている間は、アングラーの口に付いて動く
            ref = angler(CUT[4] + .85)["M"]; now = angler(min(t, CUT[4] + 2.0))["M"]; hold = now @ np.linalg.inv(ref) @ tr(A(-3.8, 0, zl)) @ rot("Z", 180); M = lerp(M, hold, lock) if lock < 1 else hold
        if free > 0: v = u - 2.0; M = tr(A(-15 * v, 6 * v, 4.0 * v - 5 * v * v)) @ M @ about(EC, rot("X", 260 * v) @ rot("Z", 120 * v))
        return M
    if i == 5:
        v = min(u, .62); pos = A(-4 - 13 * v, 2 + 3 * v, zl + 2.6 + 1.5 * v - 22 * v * v); k = max(0, u - .62); pos = pos + A(-3.2 * ss(0, .6, k), .6 * k, 0); pos[2] = max(pos[2], -EC[2] + 1.15); return tr(pos) @ about(EC, rot("Z", 150 + 150 * v + 18 * ss(0, .5, k)) @ rot("X", 40 + 190 * v) @ rot("Y", 16 * (v / .62)))
    if i == 6: pos = A(-19, 6, -60)
    return tr(pos) @ about(EC * A(0, 0, 1), rot("Z", yaw) @ rot("Y", -pitch) @ rot("X", roll))
HITS = [.18, .42, .60, .95, 1.22]
SHOTS = [CUT[2] + .22 + .17 * k for k in range(11)]; ESHOTS = [CUT[3] + .55 + .09 * k for k in range(9)]; BANG = CUT[5] + .62
pt = lambda M, p: (M @ np.append(p, 1))[:3]
def camera(t):
    i, u = shot(t); sh = 0.0
    if i == 0: c, l, f = lerp((-3.6, -7.0, 2.6), (-2.9, -5.6, 3.2), u / 2.4), lerp((7.4, .2, 5.1), (5.6, 0, 4.95), u / 2.4), 26; sh = .09 * ss(1.0, 1.2, u) * (1 - ss(1.7, 2.1, u))
    if i == 1: e_ = pt(enemyM(t), EC); c, f = A(-7.5, -2.8, 2.0), 31; l = e_ + A(1.5, 0, .2); sh = .05 + .12 * ss(1.2, 1.8, u)
    if i == 2: c, l, f = lerp((11.2, -11.6, 6.0), (10.0, -10.8, 5.7), u / 2.2), A(-2.6, -.4, 3.9), 29; sh = .07 * (.2 < u < 2.05)
    if i == 3: e_ = pt(enemyM(t), EC); c, l, f = e_ + lerp((7.6, -8.4, .2), (6.6, -8.8, .9), u / 1.6), e_ + A(1.1, 0, .1), 30; sh = .05 + .12 * sum(math.exp(-(u - h) * 10) * (u > h) for h in HITS)
    if i == 4: c, l, f = lerp((-1.2, -19, 3.0), (.2, -13.5, 3.2), ss(.2, 1.5, u)), lerp((-1.5, 0, 4.0), (1.2, 0, 4.5), ss(.3, 1.2, u)), 31; sh = .05 + .22 * math.exp(-max(0, u - .85) * 4) * (u > .85) + .05 * (u > .85)
    if i == 5: c, l, f = A(8.5, -15.5, 2.3), lerp((-5, 2, 4.4), (-6.5, 2, 3.9), ss(0, .8, u)), 27; d = t - BANG; sh = .03 + .42 * math.exp(-d * 3.2) * (d > 0)
    if i == 6: c, l, f = lerp((-7.0, -4.6, 2.9), (-8.2, -3.6, 3.3), u / 2.4), lerp((4, .1, 4.9), (1.8, 0, 5.0), u / 2.4), 28; sh = .02 + .08 * ss(1.1, 1.3, u) * (1 - ss(1.9, 2.2, u))
    n = lambda k: math.sin(t * 47 + k * 1.7) * .6 + math.sin(t * 83 + k * 4.1) * .4; return np.asarray(c, float) + A(n(1), n(2), n(3)) * sh * .5, np.asarray(l, float) + A(n(4), n(5), n(6)) * sh, f
def setm(o, M, f): q = Matrix(M.tolist()); o.rotation_mode = "QUATERNION"; l, r, sc = q.decompose(); p = LAST.get(o.name); (p is not None and p.dot(r) < 0) and r.negate(); LAST[o.name] = r; o.location, o.rotation_quaternion = l, r; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
LAST = {}
MUZ = [A(-3.0, sy * -.93, 3.93) for sy in (1, -1)]; DIR = A(-1, 0, -.02)

def burst(t, t0, c, n, v, seed, up=.4, life=.5, dir_=(0, 0, 0)):
    """t0 に c から飛び散る火花：(後ろ端, 前端, 太さ)"""
    a = t - t0
    if a < 0 or a > life * 1.5: return [], [], []
    r = np.random.default_rng(seed); D = r.normal(0, 1, (n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); D[:, 2] += up; V = (D + np.asarray(dir_, float)) * r.uniform(.3, 1, (n, 1)) * v; L = r.uniform(.3, 1.4, n) * life; ok = a < L
    f = lambda q: np.asarray(c, float) + V * (1 - math.exp(-1.6 * q)) / 1.6 + A(0, 0, -4.9) * q * q; P, Q = f(a), f(max(0, a - .030)); ok &= P[:, 2] > .02
    return list(Q[ok]), list(P[ok]), list((.013 * (1 - a / L))[ok] + .004)
def build(t):
    i, u = shot(t); EMAT = enemyM(t); AM = angler(t)["M"]; sp, tra, traE, muz, emb, deb, puffs = ([[], [], []] for _ in range(6)) if 0 else None, None, None, None, None, None, []
    S_ = {k: ([], [], []) for k in DYN}; add = lambda k, x: [S_[k][j].extend(x[j]) for j in range(3)]; fl, hl, bl = (0, None), (0, None), (0, None)
    for k, t0 in enumerate(SHOTS):                                # アングラーの砲
        a = t - t0
        if a < 0 or t >= CUT[3] or i != 2: continue
        M0 = angler(t0)["M"]; c = pt(M0, MUZ[k % 2] - A(.35, 0, 0)); hitp = pt(enemyM(t0 + .21), EC + A(-1.0, (k % 3 - 1) * .5, .2)); miss = k % 3 == 1; hitp = hitp + (A(-6, 2.5 * (-1) ** k, -hitp[2]) if miss else 0); d = hitp - c; D = np.linalg.norm(d); d = d / D; x = a * 95
        if x < D: add("tracer", ([c + d * max(0, x - 3.0)], [c + d * x], [.055]))
        if a < .075: add("muzzle", star(c, d, 1.5 if a < .04 else 1.0, k)); fl = (1100, c + d * .6)
        puffs.append((c + d * (.6 + 1.2 * a) + A(0, 0, .5 * a), .45 + 1.5 * a, 0, .30 * max(0, 1 - a / .9), k * .13))
        b = t0 + D / 95; add("spark", burst(t, b, hitp, 46, 11, 50 + k, .9 if miss else .3)); q = t - b
        if 0 < q < .07: hl = (600, hitp + A(.8, -.6, .5))
        if miss and q > 0: puffs.append((hitp + A(0, 0, .5 + 2 * q), .5 + 2.3 * min(q, .6), max(0, .8 - q * 6), .45 * max(0, 1 - q / 1.3), .3 + k * .1))
    if i == 3:
        for k, h in enumerate(HITS):
            t0 = CUT[3] + h; loc = EC + A(-.6 + .75 * (k % 4) - 1.2, .95, .35 + .22 * (k % 3)); p = pt(enemyM(t0), loc); add("spark", burst(t, t0, p, 120, 13, 90 + k, .35, .55, (.3, -.7, .1))); q = t - t0
            x0 = p + A(18, -2.5, .2); dd = (p - x0) / np.linalg.norm(p - x0)
            if -.16 < q < 0: x = (q + .16) / .16; e1 = x0 + (p - x0) * x; add("tracer", ([e1 - dd * 2.2], [e1], [.05]))
            if 0 <= q < .09: hl = (700, p + A(.4, -1.0, .4)); add("muzzle", star(p, A(.4, -.8, .3), .9, 30 + k))
            if q >= 0: puffs.append((pt(EMAT, loc) + A(-1.6 * q, -.2, .8 * q), .35 + 1.5 * min(q, .8), max(0, .9 - 5 * q), .42 * max(0, 1 - q / 1.2), .17 * k + .05))
    for k, t0 in enumerate(ESHOTS):                               # 敵の砲塔
        a = t - t0
        if a < 0 or i != 3: continue
        M0 = enemyM(t0); c = pt(M0, TUR); d = A(1, -.10, .02) / 1.006; x = a * 80; add("tracerE", ([c + d * max(0, x - 2.2)], [c + d * x], [.05])) if x < 40 else None
        if a < .05: add("muzzle", star(c, d, .7, 200 + k)); fl = (300, c + d * .4)
    if i == 4:
        bit = CUT[4] + .85; mp = pt(AM, A(-3.3, -.5, 4.2))
        if .85 <= u < 2.02:
            for k in range(22):
                t0 = bit + k * .055
                if t0 > t or t - t0 > .7: continue
                p = pt(angler(t0)["M"], A(-3.2, -.55 + .9 * ((k * 7) % 5) / 5, 4.15)); add("spark", burst(t, t0, p, 60 if k else 260, 9 if k else 14, 300 + k, .5, .5, (-.3, -.5, .2)))
            hl = (700 + 900 * (math.sin(t * 190) > 0) + 1500 * math.exp(-(u - .85) * 12), mp + A(-.5, -1.2, .4))
        if u > .85: puffs.append((mp + A(-.3, 0, .7 + .8 * (u - .85)), .5 + .8 * (u - .85), .25, .22, .4))
    if i >= 5 and t > BANG:
        a = t - BANG; c = pt(enemyM(BANG), EC) * A(1, 1, 0) + A(-.5, 0, 1.0); r = np.random.default_rng(8)
        if i == 5:
            add("spark", burst(t, BANG, c, 420, 24, 500, .7, 1.1)); add("spark", burst(t, BANG + .12, c, 200, 15, 501, .9, 1.0)); bl = (42000 * math.exp(-a * 2.6) + 5000 * (1 + .3 * math.sin(t * 31)), c + A(1.5, -1.5, 2.2)); k = 120; V = r.normal(0, 1, (k, 3)); V[:, 2] = abs(V[:, 2]) + .5; V *= r.uniform(3, 10, (k, 1)); P = c + V * a + A(0, 0, -4.9) * a * a; ok = P[:, 2] > .05; dr = r.normal(0, 1, (k, 3)); dr /= np.linalg.norm(dr, axis=1, keepdims=True); sz = r.uniform(.05, .22, k); add("debris", (list((P - dr * sz[:, None])[ok]), list((P + dr * sz[:, None])[ok]), list(sz[ok] * .6)))
            for k in range(11): q = a - .035 * k * (k > 3); o = r.normal(0, 1, 3) * A(1.5, 1.2, .5); g = 1 - math.exp(-3.4 * max(q, 0)); q > 0 and puffs.append((c + o * (.6 + 1.5 * g) + A(0, 0, .4 + (3.6 + .8 * (k % 4)) * g + 1.2 * q), .7 + (2.9 + .3 * (k % 5)) * g, 1.15 * math.exp(-q * 1.35), .75 * min(1, .35 + q), k * .087))
    if i == 6:
        r = np.random.default_rng(12)
        for k in range(9): x = A(3.2 + 1.9 * (k % 5), (-1) ** k * (2.4 + .55 * k), 1.3 + .35 * (k % 3)); puffs.append((x + A(.5 * u, 0, .35 * u), 2.0 + .25 * u, .0, .11, k * .11 + .03))
        for k in range(3): puffs.append((A(10 + k, 5.5 - 4.5 * k, 1.6 + .9 * u % 1), 1.9, .85, .5, .6 + k * .1))
        bl = (5200 * (1 + .25 * math.sin(t * 23) + .15 * math.sin(t * 41)), A(11, 3.5, 2.6)); k = 150; P = r.uniform((-6, -6, 0), (10, 6, 7), (k, 3)); P[:, 2] = (P[:, 2] + u * r.uniform(.5, 1.6, k)) % 7; P[:, 0] -= .7 * u; P[:, 1] += .25 * np.sin(u * 3 + np.arange(k)); add("ember", (list(P - A(.02, 0, .03)), list(P + A(.02, 0, .03)), list(r.uniform(.008, .022, k))))
    for k in DYN:
        if k != "rain": streaks(k, *S_[k])
    return fl, hl, bl, puffs
def frame(f):
    """f コマ目の場面を作る。ぶれのために前後の位置もキーにする"""
    t = (f - 1) / FPS; i, u = shot(t); lo, hi = CUT[i], CUT[i + 1] - 1e-4
    for o in [cam, enemy, *ME.values()]: o.animation_data_clear()
    LAST.clear(); cam.data.animation_data_clear()
    for df in (-.5, 0, .5):
        q = min(hi, max(lo, t + df / FPS)); g = angler(q); M = g["M"]; setm(ME["body"], M, f + df); setm(ME["jaw"], M @ about(PIV["jaw"], rot("Y", g["jaw"])), f + df); setm(ME["tail"], M @ about(PIV["tail"], rot("Z", 11 * math.sin(q * 4.2))), f + df); setm(ME["lantern"], M @ about(PIV["lantern"], rot("Y", 6 * math.sin(q * 3.1)) @ rot("X", 5 * math.sin(q * 2.3))), f + df)
        for n, sg in (("propL", 1), ("propR", -1)): setm(ME[n], M @ about(PIV[n], rot("X", sg * (t * 700 + df * 26))), f + df)
        setm(enemy, enemyM(q), f + df); c, l, fo = camera(q); R = np.array((Vector(l) - Vector(c)).to_track_quat("-Z", "Y").to_matrix().to_4x4()); setm(cam, tr(c) @ R, f + df)
    cam.data.lens = fo; fl, hl, bl, puffs = build(t)
    for o, (e_, p) in ((FLASH, fl), (HITL, hl), (BOOM, bl)): o.data.energy = e_; o.hide_render = bool(e_ <= 0); p is not None and setattr(o, "location", Vector(p))
    M = angler(t)["M"]; LAMP.location = Vector(pt(M, A(-3.1, 0, 4.9)) + A(-.9, 0, -.2)); k = 1 + .15 * math.sin(t * 9); LAMP.data.energy = (95 if i in (0, 6) else 60) * k
    for n in lamp_em: n.inputs[1].default_value = 22 * k
    fc = pt(M, HUB); c = np.array(cam.location); d = c - fc; side = np.cross(d, A(0, 0, 1)); side /= max(np.linalg.norm(side), 1e-6); tgt = pt(enemyM(t), EC) if i in (1, 3) else fc; aim(key, tgt + side * 9 + A(0, 0, 9) + d / np.linalg.norm(d) * 4, tgt); key.data.energy = {0: 2600, 1: 2300, 2: 1700, 3: 1500, 4: 1900, 5: 1500, 6: 2000}[i]
    for k, o in enumerate(PUFF):
        if k < len(puffs): p, r, h, dn, sd = puffs[len(puffs) - 1 - k]; o.hide_render = bool(dn <= .01); o.location = Vector(p); o.scale = (r, r, r); o.color = (min(h, 1.2), dn, sd % 1, 1); o.rotation_euler = (sd * 9, sd * 17, sd * 5)
        else: o.hide_render = True
    c = np.array(cam.location); P = RP * A(26, 26, 13); P[:, 2] = (P[:, 2] - t * 15 * (.85 + .3 * RP[:, 0])) % 13; P[:, 0] = (P[:, 0] + 2.2 * t - c[0]) % 26 - 13 + c[0]; P[:, 1] = (P[:, 1] - c[1]) % 26 - 13 + c[1]; near = np.linalg.norm(P - c, axis=1) > 1.6; streaks("rain", P[near], P[near] + A(-.045, 0, .34), .0045); s.frame_set(f)
q = ev[(ev[:, 2] > np.percentile(ev[:, 2], 55)) & (abs(ev[:, 1]) < .3) & (ev[:, 0] > ev[:, 0].min() + 4.0)]; TUR = A(EC[0] - 1.6, 0, EC[2] + 1.2)

c = s.cycles; s.render.engine = "CYCLES"; c.samples = ar.samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 5; c.volume_bounces = 0; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4
if hasattr(c, "volume_biased"): c.volume_biased = True
c.volume_step_rate = 3.0; c.volume_max_steps = 96
s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5; s.render.use_compositing = False; s.render.use_persistent_data = False; s.render.film_transparent = False; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = .75; f_ = s.render.image_settings; f_.file_format = "PNG"; f_.color_mode = "RGB"
s.render.resolution_x, s.render.resolution_y = map(int, ar.size.split("x")); s.render.resolution_percentage = 100; s.frame_start, s.frame_end = 1, NF
if ar.threads: s.render.threads_mode = "FIXED"; s.render.threads = ar.threads
if __name__ == "__main__":
    os.makedirs(ar.out, exist_ok=True); i, n = map(int, ar.part.split("/")); FR = [int(x) for x in ar.frames.split(",")] if ar.frames else list(range(1, NF + 1)); print("EC", EC, "tip", tip, "NF", NF)
    for f in FR[i::n]:
        p = os.path.join(ar.out, f"{f:04d}.png")
        if os.path.exists(p): continue
        t0 = time.time(); frame(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.rename(p[:-4] + "_tmp.png", p); print("FRAME", f, round(time.time() - t0, 1), flush=True)
