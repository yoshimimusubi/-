"""リアルに見せる12の効果を、番号の順に一つずつ重ねる。
python fx.py still 元.blend 出力フォルダ [--levels 0,1,2] [--samples 64] [--size 1600x900]
python fx.py save  元.blend 完成.blend                （12項目すべて入りの .blend を保存）
python fx.py film  完成.blend 出力フォルダ [--samples 24]  （途中で止めても続きから描ける）"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix

LOOP = 144                                     # 完成版の動画の長さ（24fps で 6 秒・つなぎ目なし）
LAMP = Vector((-4.0, 0, 6.3)); DUCTS = [Vector((2.3, 2.1, 3.0)), Vector((2.3, -2.1, 3.0))]
METAL = ("gun", "steel", "black", "bronze", "copper.001", "chrome"); PAINT = ("p1", "redp.001"); HERE = os.path.dirname(os.path.abspath(__file__))
S = lambda: bpy.context.scene
mat = lambda n: bpy.data.materials[n]


class T:
    """ノードを短く書くための道具"""
    def __init__(s, tree): s.t = tree
    def n(s, typ, props=None, **inp):
        x = s.t.nodes.new(typ)
        for k, v in (props or {}).items(): setattr(x, k, v)
        for k, v in inp.items(): s.put(x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k.replace("_", " ")], v)
        return x
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif sock.type == "RGBA" and isinstance(v, (int, float)): sock.default_value = (v, v, v, 1)
        elif hasattr(v, "__len__") and not isinstance(v, str) and sock.type == "RGBA" and len(v) == 3: sock.default_value = (*v, 1)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, c=False): return s.n("ShaderNodeMath", dict(operation=op, use_clamp=c), i0=a, i1=b).outputs[0]
    def ramp(s, x, a, b, c=0.0, d=1.0): return s.n("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=x, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", dict(data_type="RGBA", blend_type=mode)); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
    def noise(s, co, sc, det=5.0, r=.6, scale3=None):
        if scale3: co = s.n("ShaderNodeMapping", None, Vector=co, Scale=scale3).outputs[0]
        return s.n("ShaderNodeTexNoise", None, Vector=co, Scale=sc, Detail=det, Roughness=r).outputs[0]
    def src(s, sock): return sock.links[0].from_socket if sock.is_linked else (tuple(sock.default_value) if hasattr(sock.default_value, "__len__") else sock.default_value)


bsdf = lambda m: next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
def link(obj, coll="ENV"): bpy.data.collections[coll].objects.link(obj); return obj
def aim(o, loc, to): o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
def light(name, kind, loc, to, e, col, **kw):
    l = bpy.data.lights.new(name, kind); l.energy = e; l.color = col
    for k, v in kw.items(): setattr(l, k, v)
    o = link(bpy.data.objects.new(name, l)); aim(o, loc, to); return o


def base():
    """効果を入れる前の状態。プロペラだけ、あとで回せるように胴体から切り離しておく（見た目は同じ）"""
    b = bpy.data.objects["body"]; me = b.data; n = len(me.vertices); co = np.empty(n * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, "i"); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)))
    import bmesh
    for i, D in enumerate(DUCTS):
        r = np.hypot(co[:, 1] - D.y, co[:, 2] - D.z); bad = (r > .5) | (abs(co[:, 0] - D.x) > .55); pick = ~np.isin(lab, np.unique(lab[bad]))
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[j] for j in np.nonzero(~pick)[0]], context="VERTS"); bm.verts.ensure_lookup_table()
        bmesh.ops.translate(bm, verts=bm.verts, vec=-D); m2 = me.copy(); m2.name = f"prop{i}"; bm.to_mesh(m2); bm.free(); o = bpy.data.objects.new(f"prop{i}", m2); o.location = D; link(o); print("prop", i, int(pick.sum()))
        for f in (1, LOOP + 1): o.rotation_euler = ((1 - 2 * i) * math.radians(360 * 13) * (f - 1) / LOOP, 0, 0); o.keyframe_insert("rotation_euler", frame=f)
        if i == 0: keep = ~pick
        else: keep &= ~pick
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[j] for j in np.nonzero(~keep)[0]], context="VERTS"); bm.to_mesh(me); bm.free()
    cam = bpy.data.objects["orbit"]                # 一周を 72 コマ → LOOP コマにのばす
    for o in (cam, bpy.data.objects["prop0"], bpy.data.objects["prop1"]):
        for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for kp in fc.keyframe_points:
                if o is cam: kp.co.x = 1 + (kp.co.x - 1) * LOOP / 72
                kp.interpolation = "LINEAR"
            fc.update()
    s = S(); s.frame_end = LOOP; s.timeline_markers.clear(); s.camera = cam; cam.data.lens = 43; cam.data.shift_y = -.045; bpy.data.objects["stand"].hide_render = True;   # 透明の台は外して、宙に浮かせる
    c = s.cycles; c.sample_clamp_indirect = 6; c.use_light_tree = True


def skyfog(k=1.0):
    """遠くの物が溶けこむ色"""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == "EMISSION" and (n.inputs[0].is_linked or n.get("fog")):
                for l in list(n.inputs[0].links): m.node_tree.links.remove(l)
                n["fog"] = 1; n.inputs[0].default_value = (.088 * k, .098 * k, .125 * k, 1)


# ---------------------------------------------------------------- ① HDRI
def fx01():
    w = bpy.data.worlds.new("hdri"); w.use_nodes = True; S().world = w; w.node_tree.nodes.clear(); t = T(w.node_tree)
    im = bpy.data.images.load(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/studiolights/world/sunset.exr")); im.pack()
    co = t.n("ShaderNodeTexCoord").outputs["Generated"]; cam = t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]; up = t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=t.n("ShaderNodeCombineXYZ", None, X=0.0, Y=0.0, Z=t.m("MULTIPLY", cam, .17)).outputs[0]).outputs[0]   # 背景には写真の街並みを入れず、空の部分だけ使う
    v = t.n("ShaderNodeMapping", dict(vector_type="POINT"), Vector=up, Rotation=(0, 0, math.radians(94))).outputs[0]; c = t.n("ShaderNodeTexEnvironment", dict(image=im), Vector=v).outputs[0]
    z = t.n("ShaderNodeSeparateXYZ", None, Vector=co).outputs[2]; c = t.mix(1.0, t.mix(1.0, c, (10.0, 9.0, 8.0), "DARKEN"), (.80, .88, 1.0), "MULTIPLY")
    c1 = t.mix(1.0, c, (1.6, 1.3, 1.2), "DARKEN"); sky = t.mix(t.ramp(z, .0, .24), (.088, .098, .125), t.mix(.25, t.mix(1.0, c1, (.30, .29, .29), "MULTIPLY"), (.09, .10, .13)))  # 地平線は空気の色に溶かす
    bg = t.n("ShaderNodeBackground", None, Color=t.mix(cam, t.mix(1.0, c, (.55, .55, .55), "MULTIPLY"), sky)); t.t.links.new(bg.outputs[0], t.n("ShaderNodeOutputWorld").inputs[0]); w.cycles.sampling_method = "AUTOMATIC"
    for n, k in (("key", .22), ("back", .22), ("left", .22), ("right", .22), ("top", .2)): bpy.data.lights[n].energy *= k   # 平らなスタジオ照明を弱める
    bpy.data.lights["sun"].energy = .25; skyfog()


# ---------------------------------------------------------------- ② 雨と水しぶき
def gn(name, pts, attrs, inst, material, body):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in pts], [], [])
    for k, v in attrs.items(): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, "f"))
    o = link(bpy.data.objects.new(name, me)); g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); t = T(g)
    i = t.n("NodeGroupInput").outputs[0]; fr = t.m("DIVIDE", t.m("SUBTRACT", t.n("GeometryNodeInputSceneTime").outputs["Frame"], 1.0), LOOP); at = lambda k: t.n("GeometryNodeInputNamedAttribute", dict(data_type="FLOAT"), Name=k).outputs[0]; ph = t.m("FRACT", t.m("ADD", at("ph"), t.m("MULTIPLY", at("cyc"), fr)))
    off, scl, rot = body(t, ph, at); geo = t.n("GeometryNodeSetPosition", None, Geometry=t.n("GeometryNodeMeshToPoints", None, Mesh=i).outputs[0], Offset=off).outputs[0]
    src = t.n("GeometryNodeObjectInfo", dict(transform_space="ORIGINAL"), Object=inst).outputs["Geometry"]; x = t.n("GeometryNodeInstanceOnPoints", None, Points=geo, Instance=src, Scale=scl, Rotation=rot)
    g.links.new(x.outputs[0], t.n("NodeGroupOutput").inputs[0]); o.modifiers.new("gn", "NODES").node_group = g; inst.data.materials.clear(); inst.data.materials.append(material); return o


def proto(name, bm_fn):
    import bmesh
    bm = bmesh.new(); bm_fn(bmesh, bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = link(bpy.data.objects.new(name, me)); o.location = (0, 0, -50); o.hide_render = True; return o


def water(name, clear, glow):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); t = T(m.node_tree); a = t.n("ShaderNodeMixShader", None, Fac=.5); b = t.n("ShaderNodeMixShader", None, Fac=clear)
    t.t.links.new(t.n("ShaderNodeBsdfGlossy", None, Roughness=.15, Color=(.9, .95, 1)).outputs[0], a.inputs[1]); t.t.links.new(t.n("ShaderNodeBsdfTranslucent", None, Color=(glow,) * 3).outputs[0], a.inputs[2]); t.t.links.new(a.outputs[0], b.inputs[1]); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], b.inputs[2]); t.t.links.new(b.outputs[0], t.n("ShaderNodeOutputMaterial").inputs[0]); return m


def fx02():
    r = np.random.default_rng(7); H = 15.0; SL = .10; k = 3600; a = r.uniform(0, 2 * np.pi, k); d = 15.5 * np.sqrt(r.uniform(0, 1, k))
    drop = proto("drop", lambda B, bm: (B.ops.create_uvsphere(bm, u_segments=6, v_segments=5, radius=1.0), B.ops.scale(bm, verts=bm.verts, vec=(.0065, .0065, .15))))
    def rain(t, ph, at):                            # 上から下へ、ゆるい風で流れて落ちる
        z = t.m("MULTIPLY", ph, -H); off = t.n("ShaderNodeCombineXYZ", None, X=t.m("MULTIPLY", z, -SL), Y=0.0, Z=z).outputs[0]; s = t.m("MULTIPLY", at("sz"), t.m("MULTIPLY", t.m("GREATER_THAN", ph, .06), t.m("LESS_THAN", ph, .985))); return off, t.n("ShaderNodeCombineXYZ", None, X=s, Y=s, Z=s).outputs[0], (0, -math.atan(SL), 0)
    gn("rain", np.c_[d * np.cos(a) - SL * H / 2, d * np.sin(a), np.full(k, H)], dict(ph=r.uniform(0, 1, k), cyc=r.integers(13, 18, k), sz=r.uniform(.6, 1.25, k)), drop, water("rainm", .52, .65), rain)
    def ringm(B, bm):
        n = 28; A_ = [[bm.verts.new((q * math.cos(u), q * math.sin(u), z)) for u in np.arange(n) * 2 * np.pi / n] for q, z in ((.9, 0), (.95, .05), (1.0, 0))]; [bm.faces.new((A_[j][i], A_[j][(i + 1) % n], A_[j + 1][(i + 1) % n], A_[j + 1][i])) for j in range(2) for i in range(n)]
    k = 900; a = r.uniform(0, 2 * np.pi, k); d = 12.5 * np.sqrt(r.uniform(0, 1, k))
    def rings(t, ph, at): s = t.m("MULTIPLY", t.m("MULTIPLY", at("sz"), t.m("LESS_THAN", ph, .3)), t.m("ADD", .03, t.m("MULTIPLY", ph, 1.1))); return (0, 0, .004), t.n("ShaderNodeCombineXYZ", None, X=s, Y=s, Z=t.m("MULTIPLY", t.m("SUBTRACT", .3, ph), .9, True)).outputs[0], (0, 0, 0)
    gn("rings", np.c_[d * np.cos(a), d * np.sin(a), np.zeros(k)], dict(ph=r.uniform(0, 1, k), cyc=r.integers(4, 7, k), sz=r.uniform(.5, 1.1, k)), proto("ring", ringm), water("ringm", .4, .5), rings)
    # 機体と床ではねる細かいしぶき
    me = bpy.data.objects["body"].data; n = len(me.polygons); c = np.empty(n * 3, "f"); me.polygons.foreach_get("center", c); c = c.reshape(-1, 3); nr = np.empty(n * 3, "f"); me.polygons.foreach_get("normal", nr); nr = nr.reshape(-1, 3); ar = np.empty(n, "f"); me.polygons.foreach_get("area", ar)
    w = ar * (nr[:, 2] > .55) * (c[:, 2] > 4.2); i = r.choice(n, 1100, p=w / w.sum()); P = c[i] + r.normal(0, .05, (1100, 3)) * [1, 1, 0]; a = r.uniform(0, 2 * np.pi, 1500); d = 11 * np.sqrt(r.uniform(0, 1, 1500)); P = np.r_[P, np.c_[d * np.cos(a), d * np.sin(a), np.zeros(1500)]]; k = len(P); an = r.uniform(0, 2 * np.pi, k); sp = r.uniform(.05, .3, k)
    def spray(t, ph, at):
        q = t.m("MULTIPLY", ph, 2.5); z = t.m("MULTIPLY", t.m("MULTIPLY", q, t.m("SUBTRACT", 1.0, q)), at("h")); s = t.m("MULTIPLY", at("sz"), t.m("MULTIPLY", t.m("LESS_THAN", ph, .39), t.m("GREATER_THAN", ph, .012))); return t.n("ShaderNodeCombineXYZ", None, X=t.m("MULTIPLY", q, at("vx")), Y=t.m("MULTIPLY", q, at("vy")), Z=t.m("ADD", z, .01)).outputs[0], t.n("ShaderNodeCombineXYZ", None, X=s, Y=s, Z=s).outputs[0], (0, 0, 0)
    gn("spray", P, dict(ph=r.uniform(0, 1, k), cyc=r.integers(6, 10, k), sz=r.uniform(.5, 1.2, k), h=r.uniform(.4, 1.3, k), vx=sp * np.cos(an), vy=sp * np.sin(an)), proto("bead", lambda B, bm: B.ops.create_uvsphere(bm, u_segments=6, v_segments=5, radius=.016)), water("beadm", .35, .9), spray)


# ---------------------------------------------------------------- ③ 計算で作る汚れ・さび・塗装はげ
def fx03():
    for n in PAINT + METAL + ("web", "tooth"):
        if n not in bpy.data.materials: continue
        m = mat(n); t = T(m.node_tree); b = bsdf(m); co = t.n("ShaderNodeTexCoord").outputs["Object"]; g = t.n("ShaderNodeNewGeometry"); nz = t.n("ShaderNodeSeparateXYZ", None, Vector=g.outputs["Normal"]).outputs[2]; c = t.src(b.inputs["Base Color"]); ro = t.src(b.inputs["Roughness"]); pt = n in PAINT; k = 1.0 if pt else .55
        ao = t.n("ShaderNodeAmbientOcclusion", dict(samples=4), Distance=.45).outputs["AO"]; big = t.noise(co, .9, 4.0, .6); fine = t.noise(co, 7.0, 6.0, .72); crev = t.m("MULTIPLY", t.ramp(t.m("ADD", ao, t.m("MULTIPLY", t.m("SUBTRACT", fine, .5), .5)), .85, .35), .8 * k + .1)
        c = t.mix(crev, c, (.018, .014, .010))                                                         # すき間にたまった油と泥
        side = t.ramp(t.m("ABSOLUTE", nz), .85, .35); st = t.noise(co, 1.0, 5.0, .62, (5.5, 5.5, .35)); st = t.m("MULTIPLY", t.m("MULTIPLY", t.ramp(st, .53, .70), side), t.ramp(big, .38, .62))
        c = t.mix(t.m("MULTIPLY", st, .75 * k), c, t.mix(fine, (.085, .032, .012), (.022, .015, .010)))                                 # 雨だれとさびの筋
        if pt:
            bev = t.n("ShaderNodeBevel", dict(samples=4), Radius=.045); dv = t.n("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=bev.outputs[0], i1=g.outputs["Normal"]).outputs["Value"]; edge = t.ramp(dv, .992, .93)
            chip = t.ramp(t.m("ADD", t.m("MULTIPLY", edge, .20), fine), .66, .70); spot = t.ramp(t.noise(co, 2.6, 7.0, .74), .665, .69); rust = t.m("MAXIMUM", spot, t.m("MULTIPLY", chip, .0))
            halo = t.ramp(t.m("ADD", t.m("MULTIPLY", edge, .20), fine), .59, .67); c = t.mix(t.m("MULTIPLY", halo, .55), c, (.11, .040, .014)); c = t.mix(rust, c, t.mix(t.ramp(fine, .4, .62), (.055, .018, .007), (.17, .062, .018))); c = t.mix(chip, c, (.20, .19, .18)); mk = t.n("NodeReroute"); mk.name = "chip"; t.put(mk.inputs[0], chip)
            ro = t.m("ADD", ro, t.m("MULTIPLY", t.m("MAXIMUM", rust, halo), .25), True)
        c = t.mix(t.m("MULTIPLY", t.ramp(big, .45, .7), .22 * k), c, (.12, .10, .075)); t.put(b.inputs["Base Color"], c); t.put(b.inputs["Roughness"], t.m("ADD", ro, t.m("MULTIPLY", t.m("MAXIMUM", crev, st), .22), True))
    m = mat("pad"); t = T(m.node_tree); b = bsdf(m); co = t.n("ShaderNodeNewGeometry").outputs["Position"]; c = t.src(b.inputs["Base Color"])
    v = t.n("ShaderNodeTexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=t.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=t.n("ShaderNodeTexNoise", None, Vector=co, Scale=1.1, Detail=5.0).outputs[1], Scale=1.4).outputs[0]).outputs[0], Scale=.28).outputs[0]
    c = t.mix(t.m("MULTIPLY", t.ramp(v, .011, .002), t.ramp(t.noise(co, .25, 3.0), .45, .6)), c, (.008, .007, .006)); oil = t.m("MULTIPLY", t.ramp(t.noise(co, .55, 6.0, .68), .57, .68), .7); c = t.mix(oil, c, (.018, .015, .013)); c = t.mix(t.m("MULTIPLY", t.ramp(t.noise(co, .9, 6.0, .7), .55, .75), .45), c, (.13, .075, .04)); t.put(b.inputs["Base Color"], c)


# ---------------------------------------------------------------- ④ やわらかい影
def fx04():
    L = bpy.data.lights
    for n in ("back", "right", "top", "key"): L[n].energy *= .12
    L["left"].energy *= 1.0; L["left"].size = 9; L["sun"].energy = 0
    light("bigsoft", "AREA", (9.5, 10.5, 12.5), (0, 0, 3.2), 11000, (1.0, .80, .60), shape="DISK", size=4.0).visible_glossy = False       # 大きな面の光 → ふちがぼける影
    light("fill", "AREA", (-11, -9, 9), (-.5, 0, 3.5), 2200, (.62, .78, 1.0), shape="DISK", size=9).visible_glossy = False; bpy.data.objects["left"].visible_glossy = False   # 照明の形が水たまりに映らないように


# ---------------------------------------------------------------- ⑤ 現実の物の性質に合わせた材質
def clearglass(name, tint, rough=.0):
    m = mat(name); nt = m.node_tree; nt.nodes.clear(); t = T(nt); g = t.n("ShaderNodeBsdfPrincipled", None, Base_Color=tint, Roughness=rough, IOR=1.45, Transmission_Weight=1.0, Coat_Weight=1.0, Coat_Roughness=.02); tr = t.n("ShaderNodeBsdfTransparent", None, Color=tint); q = t.n("ShaderNodeMixShader", None, Fac=t.n("ShaderNodeLightPath").outputs["Is Shadow Ray"]); nt.links.new(g.outputs[0], q.inputs[1]); nt.links.new(tr.outputs[0], q.inputs[2]); nt.links.new(q.outputs[0], t.n("ShaderNodeOutputMaterial").inputs[0])


def fx05():
    for n, col, r0, r1 in (("gun", (.20, .19, .18), .26, .62), ("steel", (.56, .55, .53), .16, .48), ("chrome", (.66, .66, .66), .05, .22), ("bronze", (.42, .28, .17), .24, .55), ("copper.001", (.72, .36, .22), .18, .5), ("black", (.035, .035, .037), .35, .7)):
        m = mat(n); t = T(m.node_tree); b = bsdf(m); co = t.n("ShaderNodeTexCoord").outputs["Object"]; c = t.src(b.inputs["Base Color"]); t.put(b.inputs["Base Color"], t.mix(.45, c, col)); t.put(b.inputs["Roughness"], t.ramp(t.m("ADD", t.m("MULTIPLY", t.noise(co, 3.5, 6.0, .7), .7), t.m("MULTIPLY", t.src(b.inputs["Roughness"]), .35)), .4, .72, r0, r1)); b.inputs["Metallic"].default_value = 0.0 if n == "black" else 1.0
    for n in PAINT:                                 # 塗装 = 金属ではない / はげた所 = 金属 / 薄いつや
        m = mat(n); t = T(m.node_tree); b = bsdf(m); ch = m.node_tree.nodes["chip"].outputs[0]; co = t.n("ShaderNodeTexCoord").outputs["Object"]; t.put(b.inputs["Metallic"], ch); rr = t.m("ADD", t.m("MULTIPLY", t.src(b.inputs["Roughness"]), .78), t.m("MULTIPLY", t.m("SUBTRACT", t.noise(co, 2.2, 6.0, .7), .5), .5), True); t.put(b.inputs["Roughness"], t.mix(ch, rr, .3)); t.put(b.inputs["Coat Weight"], t.m("MULTIPLY", t.m("SUBTRACT", 1.0, ch), .28)); b.inputs["Coat Roughness"].default_value = .28
    clearglass("glassA", (.30, .62, .80)); clearglass("glassL", (.86, .95, 1.0)); clearglass("acr", (.9, .94, .96)); c = S().cycles; c.max_bounces = 7; c.transmission_bounces = 6; c.glossy_bounces = 3; c.diffuse_bounces = 2
    bpy.data.lights["fill"].energy *= 1.0


# ---------------------------------------------------------------- ⑥ 映り込み（ぬれた床と機体）
def fx06():
    m = mat("pad"); t = T(m.node_tree); b = bsdf(m); co = t.n("ShaderNodeNewGeometry").outputs["Position"]; w = t.m("ADD", t.noise(co, .17, 5.0, .55), t.m("MULTIPLY", t.noise(co, 1.6, 4.0, .6), .08)); xy = t.n("ShaderNodeSeparateXYZ", None, Vector=co).outputs; w = t.m("ADD", w, t.ramp(t.m("SQRT", t.m("ADD", t.m("MULTIPLY", xy[0], xy[0]), t.m("MULTIPLY", xy[1], xy[1]))), 12.0, 4.0, 0.0, .055)); pud = t.ramp(w, .505, .55); k = t.n("NodeReroute"); k.name = "puddle"; t.put(k.inputs[0], pud)
    t.put(b.inputs["Base Color"], t.mix(t.ramp(w, .44, .55), t.mix(1.0, t.src(b.inputs["Base Color"]), (.40, .40, .42), "MULTIPLY"), t.mix(1.0, t.src(b.inputs["Base Color"]), (.22, .23, .25), "MULTIPLY"))); t.put(b.inputs["Roughness"], t.mix(pud, t.m("ADD", t.m("MULTIPLY", t.noise(co, 3.0, 5.0, .7), .30), .16), .025)); b.inputs["IOR"].default_value = 1.33
    for n in PAINT + ("gun", "black"):
        b = bsdf(mat(n)); t = T(mat(n).node_tree); g = t.n("ShaderNodeSeparateXYZ", None, Vector=t.n("ShaderNodeNewGeometry").outputs["Normal"]).outputs[2]; w = t.ramp(t.m("ADD", g, t.m("MULTIPLY", t.noise(t.n("ShaderNodeTexCoord").outputs["Object"], 1.6, 5.0), .8)), .1, .9, .25, .9); t.put(b.inputs["Coat Weight"], w); b.inputs["Coat Roughness"].default_value = .07; b.inputs["Coat IOR"].default_value = 1.33   # 雨の水膜
    S().cycles.glossy_bounces = 4


# ---------------------------------------------------------------- ⑦ ノーマルマップ
def tile_noise(n, beta, seed, band=None):
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; q = np.hypot(*np.meshgrid(f, f)); q[0, 0] = 1; a = q ** -beta; a[0, 0] = 0
    if band: a = a * (q > band[0]) * (q < band[1])
    x = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * a).real; return x / x.std()


def to_map(name, h, k):
    n = h.shape[0]; dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * k; v = np.dstack([-dx, -dy, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2, keepdims=True)
    im = bpy.data.images.new(name, n, n, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([v * .5 + .5, np.ones_like(h)]).astype("f").ravel()); im.pack(); return im


def maps():
    n = 1024; r = np.random.default_rng(3); yy, xx = np.mgrid[0:n, 0:n]; wrap = lambda d: (d + n / 2) % n - n / 2
    h = tile_noise(n, 1.0, 1, (10, 200)) * .35 + tile_noise(n, 1.6, 2, (2, 14)) * 1.1                       # 鋳物の肌とゆるいへこみ
    for _ in range(70):                                                                    # ひっかき傷
        x, y, a, l = r.uniform(0, n), r.uniform(0, n), r.normal(.3, .6), r.uniform(30, 260); dx, dy = wrap(xx - x), wrap(yy - y); u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a); h -= r.uniform(1, 3.5) * np.exp(-(v / r.uniform(.8, 1.6)) ** 2) * (abs(u) < l / 2)
    for y in (128, 640):                                                                   # 板の継ぎ目とリベット
        h -= 5 * np.exp(-(wrap(yy - y) / 2.6) ** 2)
        for x in range(32, n, 96): d = np.hypot(wrap(xx - x), wrap(yy - y - 30)); h += 9 * np.sqrt(np.clip(1 - (d / 9.5) ** 2, 0, 1)) - 2.0 * np.exp(-((d - 11) / 1.8) ** 2)
    w = np.zeros((n, n))                                                                    # 水滴
    for _ in range(620):
        x, y, q = r.uniform(0, n), r.uniform(0, n), r.choice([3, 4.5, 6, 9, 12], p=[.38, .3, .18, .1, .04]); i = (np.arange(-14, 15) + int(x)) % n; j = (np.arange(-14, 15) + int(y)) % n; gx, gy = np.meshgrid(np.arange(-14, 15), np.arange(-14, 15)); w[np.ix_(j, i)] = np.maximum(w[np.ix_(j, i)], q * .9 * np.sqrt(np.clip(1 - (gx ** 2 + gy ** 2 * .8) / q ** 2, 0, 1)))
    g = tile_noise(n, .35, 5, (40, 420)) * .9 + tile_noise(n, 1.2, 6, (4, 60)) * 1.2
    return to_map("N_hull", h, .60), to_map("N_drops", w, .55), to_map("N_ground", g, .42)


def boxuv(o, scale):
    me = o.data; n = len(me.loops); vi = np.empty(n, "i"); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[vi]; fn = np.empty(len(me.polygons) * 3, "f"); me.polygons.foreach_get("normal", fn); tot = np.empty(len(me.polygons), "i"); me.polygons.foreach_get("loop_total", tot); ax = np.repeat(abs(fn.reshape(-1, 3)).argmax(1), tot)
    uv = np.where((ax == 0)[:, None], co[:, [1, 2]], np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]])) / scale; l = me.uv_layers.new(name="box"); l.uv.foreach_set("vector", uv.astype("f").ravel())


def fx07():
    hull, drops, ground = maps()
    for o in ("body", "prop0", "prop1"): boxuv(bpy.data.objects[o], 2.2)
    boxuv(bpy.data.objects["pad"], 3.0)
    for n in PAINT + METAL + ("web", "pad"):
        m = mat(n); t = T(m.node_tree); b = bsdf(m); uv = t.n("ShaderNodeUVMap", dict(uv_map="box")).outputs[0]; im = t.n("ShaderNodeTexImage", dict(image=ground if n == "pad" else hull), Vector=uv).outputs[0]; k = 1.5 if n in PAINT else .6
        if n == "pad": k = t.m("ADD", .03, t.m("MULTIPLY", t.m("SUBTRACT", 1.0, m.node_tree.nodes["puddle"].outputs[0]), .75))
        N = t.n("ShaderNodeNormalMap", dict(uv_map="box"), Color=im, Strength=k).outputs[0]; bump = next((x for x in m.node_tree.nodes if x.type == "BUMP"), None); t.put(bump.inputs["Normal"] if bump and n != "pad" else b.inputs["Normal"], N)
        if n in PAINT + ("gun",):                     # 水膜の層にだけ水滴の凸凹をのせる
            d = t.n("ShaderNodeTexImage", dict(image=drops), Vector=t.n("ShaderNodeMapping", None, Vector=uv, Scale=(1.7, 1.7, 1.7)).outputs[0]).outputs[0]; t.put(b.inputs["Coat Normal"], t.n("ShaderNodeNormalMap", dict(uv_map="box"), Color=d, Strength=1.0).outputs[0])


# ---------------------------------------------------------------- ⑧ 光が中にしみ込む材質（ひれの膜・牙）
def fx08():
    me = bpy.data.objects["body"].data; web = mat("web"); tooth = web.copy(); tooth.name = "tooth"; me.materials.append(tooth); i0 = me.materials.find("web"); i1 = len(me.materials) - 1
    for p in me.polygons:
        if p.material_index == i0 and p.center.x < -1.4: p.material_index = i1
    for m, col, k, rad, sc, rr in ((web, (.42, .11, .045), .72, (1.0, .36, .16), .22, .42), (tooth, (.66, .52, .33), .42, (1.0, .62, .34), .10, .30)):
        t = T(m.node_tree); b = bsdf(m); c = t.mix(k, t.src(b.inputs["Base Color"]), col); c = t.mix(1.0, c, t.mix(t.noise(t.n("ShaderNodeTexCoord").outputs["Object"], 2.4, 6.0, .68), (.35, .30, .26), (1.35, 1.32, 1.28)), "MULTIPLY"); t.put(b.inputs["Base Color"], c); b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Radius"].default_value = rad; b.inputs["Subsurface Scale"].default_value = sc; t.put(b.inputs["Roughness"], rr); b.inputs["Coat Weight"].default_value = .35; b.inputs["Coat Roughness"].default_value = .1
        if m is web:                                  # とても薄い膜なので、裏からの光をそのまま通す分も足す
            o = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); s0 = o.inputs[0].links[0].from_socket; q = t.n("ShaderNodeMixShader", None, Fac=.45); t.t.links.new(s0, q.inputs[1]); t.t.links.new(t.n("ShaderNodeBsdfTranslucent", None, Color=t.mix(1.0, c, (1.0, .72, .52), "MULTIPLY")).outputs[0], q.inputs[2]); t.t.links.new(q.outputs[0], o.inputs[0])


# ---------------------------------------------------------------- ⑨ ⑫ 仕上げ（コンポジター）
def comp(bloom=False, grade=False):
    s = S(); old = s.compositing_node_group; g = bpy.data.node_groups.new("finish", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); t = T(g); x = t.n("CompositorNodeRLayers").outputs["Image"]
    if bloom: x = t.n("CompositorNodeGlare", None, Image=x, Type="Bloom", Quality="High", Threshold=1.1, Smoothness=.4, Strength=.55, Size=.62, Maximum=14.0, Clamp=True, Saturation=1.0).outputs["Image"]
    if grade:
        n = t.n("CompositorNodeColorBalance", None, Image=x, Type="Offset/Power/Slope (ASC-CDL)"); R = {}
        for i in n.inputs: R.setdefault(i.name, []).append(i)
        for k, v in (("Offset", (.0000, .0016, .0036)), ("Power", (1.20, 1.16, 1.11)), ("Slope", (2.05, 1.88, 1.74))): next(i for i in R[k] if i.type == "RGBA").default_value = (*v, 1)
        x = t.n("CompositorNodeHueSat", None, Image=n.outputs["Image"], Saturation=1.04).outputs["Image"]
        e = t.n("CompositorNodeEllipseMask", None, Position=(.47, .52), Size=(.98, 1.05)).outputs[0]; e = t.n("CompositorNodeBlur", None, Image=e, Size=(340, 340)).outputs[0]; x = t.mix(1.0, x, t.mix(e, (.50, .53, .60), (1.0, 1.0, 1.0)), "MULTIPLY")   # 周りを少し暗く
    g.links.new(x, t.n("NodeGroupOutput").inputs[0]); s.compositing_node_group = g; s.render.use_compositing = True; s.render.compositor_device = "CPU"
    if old: bpy.data.node_groups.remove(old)
def fx09(): mat("lampb").node_tree.nodes["Emission"].inputs[1].default_value = 11; comp(True)


# ---------------------------------------------------------------- ⑩ 光の筋
def fx10():
    me = bpy.data.meshes.new("air"); X, Y, Z = 48, 48, 24; v = [(x, y, z) for x in (-X, X) for y in (-Y, Y) for z in (-.5, Z)]; me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = link(bpy.data.objects.new("air", me))
    m = bpy.data.materials.new("air"); m.use_nodes = True; m.node_tree.nodes.clear(); t = T(m.node_tree); t.t.links.new(t.n("ShaderNodeVolumeScatter", None, Color=(.92, .96, 1.0), Density=.011, Anisotropy=.25).outputs[0], t.n("ShaderNodeOutputMaterial").inputs["Volume"]); me.materials.append(m)   # 雨でけむった空気
    for o in bpy.data.objects:                     # 空気を光らせるのは投光器とランプだけ。ほかの光まで入れると画面全体が白くかすむ
        if o.type == "LIGHT": o.visible_volume_scatter = False
    S().world.cycles_visibility.scatter = False
    for i, (p, to, e, col, a) in enumerate((((-3.5, 15, 13.0), (-.6, 1.5, 1.0), 46000, (.70, .86, 1), 13), ((13, -3.5, 13.0), (1.8, 0, 1.0), 46000, (1, .84, .62), 13), ((11, 12, 14), (.8, .5, 3.5), 50000, (1, .88, .70), 12), ((-13, 4, 13), (-2, 2.5, 0), 16000, (.75, .88, 1), 11))): light(f"beam{i}", "SPOT", p, to, e, col, spot_size=math.radians(a), spot_blend=.18, shadow_soft_size=.12)
    bpy.data.lights["bigsoft"].energy *= .5; c = S().cycles; c.volume_bounces = 0
    light("lampray", "SPOT", LAMP, LAMP + Vector((-.9, 0, -1.6)), 3500, (.62, .86, 1), spot_size=math.radians(70), spot_blend=.6, shadow_soft_size=.06)


# ---------------------------------------------------------------- ⑪ 動きの残像
def fx11(): r = S().render; r.use_motion_blur = True; r.motion_blur_shutter = .35; r.motion_blur_position = "CENTER"
def fx12(): comp(True, True)


FX = [base, fx01, fx02, fx03, fx04, fx05, fx06, fx07, fx08, fx09, fx10, fx11, fx12]
def build(src, lv): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); [f() for f in FX[:lv + 1]]
def setup(samples, size, lv):
    s = S(); w, h = map(int, size.split("x")); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; c = s.cycles; c.samples = samples; c.adaptive_threshold = .03; c.adaptive_min_samples = 8; c.denoising_prefilter = "ACCURATE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; s.render.threads_mode = "AUTO"; s.render.use_persistent_data = False


if __name__ == "__main__":
    a = sys.argv; opt = lambda n, d: a[a.index(n) + 1] if n in a else d; mode, src, out = a[1:4]; out = os.path.abspath(out)
    if mode == "still":
        os.makedirs(out, exist_ok=True)
        for lv in [int(x) for x in opt("--levels", ",".join(map(str, range(13)))).split(",")]:
            t0 = time.time(); build(src, lv); setup(int(opt("--samples", 64)), opt("--size", "1600x900"), lv); S().frame_set(int(opt("--frame", 1))); S().render.filepath = f"{out}/{lv:02d}.png"; bpy.ops.render.render(write_still=True); print("LEVEL", lv, "%.0fs" % (time.time() - t0), flush=True)
    elif mode == "save": build(src, 12); setup(int(opt("--samples", 24)), opt("--size", "1280x720"), 12); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    elif mode == "film":
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); setup(int(opt("--samples", 24)), opt("--size", "1280x720"), 12); os.makedirs(out, exist_ok=True); s = S(); s.render.threads_mode = "FIXED"; s.render.threads = int(opt("--threads", 2)); i, n = map(int, opt("--part", "0/1").split("/"))
        for f in range(1 + i, LOOP + 1, n):
            p = f"{out}/{f:04d}.png"
            if os.path.exists(p): continue
            t0 = time.time(); s.frame_set(f); s.render.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + "_tmp.png", p); print("FRAME", f, "%.1fs" % (time.time() - t0), flush=True)
