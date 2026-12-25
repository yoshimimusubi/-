"""ミリタリー風の背景セット：材質・小物・車両・建物・空・煙・地形。すべて手続きで作る（外部素材なし）"""
from mechlib import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from mathutils.bvhtree import BVHTree
R = np.random.default_rng(42); TMP = HERE + "/textures/gen/"; os.makedirs(TMP, exist_ok=True)
FONT = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"
if not os.path.exists(FONT): FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
L3 = lambda h, k=1.0: tuple(x * k for x in srgb(h)[:3]) + (1,)


def fbm(nx, ny, beta=2.2, seed=0, lo=0):
    """継ぎ目のない地形ノイズ（平均 0・標準偏差 1）"""
    r = np.random.default_rng(seed); fx, fy = np.fft.fftfreq(nx)[:, None] * nx, np.fft.rfftfreq(ny)[None] * ny; k = np.hypot(fx, fy); k[0, 0] = 1
    a = k ** (-beta / 2 - .5); a[k < lo] = 0; a[0, 0] = 0
    z = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(a.shape)), s=(nx, ny)); return z / z.std()


# ------------------------------------------------------------------ 材質
def tex(t, path, vec, cs="Non-Color", ext="REPEAT", proj="FLAT"):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = cs; return t.n("ShaderNodeTexImage", dict(image=im, extension=ext, projection=proj, projection_blend=.1), Vector=vec)


def noise(t, co, sc, det=5.0, ro=.6, **k): det = min(det, 6.0); return t.n("ShaderNodeTexNoise", None, Vector=co, Scale=sc, Detail=det, Roughness=ro, **k).outputs[0]
def world(t): return t.n("ShaderNodeNewGeometry").outputs["Position"]
def bsdf(t, c, r, n=None, metallic=0.0, spec=.5, **k):
    b = t.n("ShaderNodeBsdfPrincipled", None, Base_Color=c, Roughness=r, Metallic=metallic, Specular_IOR_Level=spec, **k)
    if n is not None: t.t.links.new(n, b.inputs["Normal"])
    return b.outputs[0]
def bump(t, h, d, s=1.0, n=None):
    b = t.n("ShaderNodeBump", None, Strength=s, Distance=d, Height=h)
    if n is not None: t.t.links.new(n, b.inputs["Normal"])
    return b.outputs[0]


def rusty(name, hexc, rough=.55, rust=.5, metallic=0.0, streak=True):
    """塗装した鉄：さび・雨だれ・色あせ"""
    t = newmat(name); co = world(t) if False else t.n("ShaderNodeTexCoord").outputs["Object"]; inf = t.n("ShaderNodeObjectInfo").outputs["Random"]
    p = t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=t.n("ShaderNodeCombineXYZ", None, X=t.math("MULTIPLY", inf, 40.0), Y=t.math("MULTIPLY", inf, 17.0), Z=0.0).outputs[0]).outputs[0]
    n1 = noise(t, p, 1.3, 7.0, .7); n2 = noise(t, p, 14.0, 5.0, .7); st = noise(t, t.n("ShaderNodeMapping", None, Vector=p, Scale=(5.0, 5.0, .35)).outputs[0], 1.6, 5.0, .7)
    c = t.mix(n1, L3(hexc, .62), L3(hexc, 1.15)); c = t.mix(t.math("MULTIPLY", t.ramp(st, .5, .72), .55 if streak else 0.0), c, L3("3a2f26", .8))
    att = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0]).outputs
    k = t.math("MAXIMUM", t.ramp(t.math("ADD", t.math("MULTIPLY", n1, .5), t.math("MULTIPLY", n2, .5)), .66 - .2 * rust, .72 - .2 * rust), t.math("MULTIPLY", att[2], t.ramp(n2, .45, .6)))
    k = t.math("MULTIPLY", k, min(1, rust * 1.6)); c = t.mix(k, c, t.mix(n2, L3("2e1a10"), L3("7c4524")))
    if DUST: c = dusty(t, c, n2, n1)
    t.out(bsdf(t, c, t.math("ADD", rough, t.math("MULTIPLY", k, .25)), bump(t, n2, .004, .5), metallic))


def newmat(name):
    import mechlib
    return mechlib._new(name)


def cloth(name, hexc, weave=95.0, k=.5):
    t = newmat(name); co = t.n("ShaderNodeTexCoord").outputs["Object"]; n1 = noise(t, co, 2.0, 6.0, .7); w = t.n("ShaderNodeTexWave", None, Vector=co, Scale=weave / 6, Distortion=1.2, Detail=1.0).outputs[1]
    c = t.mix(n1, L3(hexc, .5), L3(hexc, 1.2)); inf = t.n("ShaderNodeObjectInfo").outputs["Random"]; c = t.mix(1.0, c, t.rgb(t.math("ADD", .8, t.math("MULTIPLY", inf, .35))), "MULTIPLY")
    if DUST: c = dusty(t, c, n1, n1)
    t.out(bsdf(t, c, .95, bump(t, t.math("ADD", t.math("MULTIPLY", w, .12), noise(t, co, 5.0, 4.0)), .05, k), spec=.15))


def concrete(name, hexc="8c8983", panel=0.0, wet=0.0, stain=.6):
    """打ちっぱなしのコンクリート壁：型枠の跡・雨だれ・気泡"""
    t = newmat(name); co = world(t); n1 = noise(t, co, .45, 9.0, .68); n2 = noise(t, co, 9.0, 6.0, .7); st = noise(t, t.n("ShaderNodeMapping", None, Vector=co, Scale=(2.4, 2.4, .12)).outputs[0], 1.3, 6.0, .65)
    pits = t.ramp(t.n("ShaderNodeTexVoronoi", None, Vector=co, Scale=11.0).outputs[0], .04, .09)
    c = t.mix(t.ramp(n1, .3, .7), L3(hexc, .55), L3(hexc, 1.12)); c = t.mix(t.math("MULTIPLY", t.ramp(st, .48, .7), stain), c, L3("3b3731", .9)); c = t.mix(t.math("MULTIPLY", t.math("SUBTRACT", 1.0, pits), .5), c, L3(hexc, .3))
    t.out(bsdf(t, c, .85, bump(t, n2, .012, .6)))


FM = 4096
def floormap(path, size, paint_fn, seed=1, cracks=22, tyres=9, oil=40):
    """床の書き込み（R=黄ペイント G=白ペイント B=汚れ・タイヤ跡・ひび）。size = 1 辺の長さ(m)、原点は中央"""
    r = np.random.default_rng(seed); s = FM / size; P = lambda x, y: ((x + size / 2) * s, FM - (y + size / 2) * s)
    ch = [Image.new("L", (FM, FM), 0) for _ in range(3)]; d = [ImageDraw.Draw(c) for c in ch]
    paint_fn(d, P, s)
    b = ch[2]; db = d[2]
    for i in range(tyres):                                           # タイヤ跡
        x, y = r.uniform(-size * .45, size * .45, 2); a = r.uniform(0, 6.28); k = r.uniform(-.06, .06); lay = Image.new("L", (FM, FM), 0); dl = ImageDraw.Draw(lay); pts = []
        for q in range(60): pts.append((x, y)); x += .5 * math.cos(a); y += .5 * math.sin(a); a += k * r.uniform(.2, 1.4)
        pts = np.array(pts); nn = np.gradient(pts, axis=0); nn = unit(nn) @ A([0, 1], [-1, 0])
        for off in (-.95, .95):
            for w in (-.09, 0, .09): dl.line([P(*p) for p in pts + nn * (off + w)], fill=int(r.uniform(50, 130)), width=max(2, int(.06 * s)))
        b.paste(Image.fromarray(np.maximum(np.array(b), np.array(lay.filter(ImageFilter.GaussianBlur(1.5))))))
    lay = Image.new("L", (FM, FM), 0); dl = ImageDraw.Draw(lay)
    for i in range(oil):
        x, y = r.uniform(-size * .48, size * .48, 2); q = r.lognormal(-1.9, .7)
        for k in range(7): xx, yy = P(x + r.normal(0, q * .5), y + r.normal(0, q * .5)); z = q * r.uniform(.3, 1) * s; dl.ellipse([xx - z, yy - z, xx + z, yy + z], fill=int(r.uniform(90, 210)))
    b.paste(Image.fromarray(np.maximum(np.array(ch[2]), np.array(lay.filter(ImageFilter.GaussianBlur(5)))))); db = ImageDraw.Draw(b)
    for i in range(cracks):
        x, y = r.uniform(-size / 2, size / 2, 2); a = r.uniform(0, 6.28); pts = []
        for q in range(int(r.integers(20, 90))): pts.append(P(x, y)); a += r.normal(0, .45); st = r.uniform(.05, .16); x += st * math.cos(a); y += st * math.sin(a)
        db.line(pts, fill=255, width=2)
    Image.merge("RGB", ch).save(path); return path


def floor(name, path, size, hexc="77756f", slab=5.0, wet=.35, dust=None, yellow="b98a17", white="b9b8b0", rough=.62, spec=.4):
    """格納庫・滑走路の床：目地・ひび・油じみ・かすれたペイント・水たまり"""
    t = newmat(name); co = world(t); uv = t.n("ShaderNodeMapping", None, Vector=co, Location=(.5, .5, 0), Scale=(1 / size,) * 3).outputs[0]; m = t.n("ShaderNodeSeparateColor", None, Color=tex(t, path, uv, ext="EXTEND").outputs[0]).outputs
    n1 = noise(t, co, .28, 9.0, .66); n2 = noise(t, co, 6.0, 7.0, .72); n3 = noise(t, co, 55.0, 3.0, .7); s = t.n("ShaderNodeSeparateXYZ", None, Vector=co).outputs
    j = lambda x: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", x, slab)), .5)), .4965, .499)
    jt = t.math("MAXIMUM", j(s[0]), j(s[1])); cell = t.n("ShaderNodeTexWhiteNoise", None, Vector=t.n("ShaderNodeVectorMath", dict(operation="FLOOR"), i0=t.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=(slab / 2, slab / 2, .5)).outputs[0], Scale=1 / slab).outputs[0]).outputs[0]).outputs[0]
    c = t.mix(t.ramp(n1, .3, .7), L3(hexc, .6), L3(hexc, 1.15)); c = t.mix(1.0, c, t.rgb(t.math("ADD", .86, t.math("MULTIPLY", cell, .22))), "MULTIPLY"); c = t.mix(1.0, c, t.rgb(t.ramp(n2, .25, .7, .7, 1.12)), "MULTIPLY"); c = t.mix(1.0, c, t.rgb(t.ramp(n3, .3, .7, .82, 1.1)), "MULTIPLY")
    worn = t.ramp(t.math("ADD", t.math("MULTIPLY", n2, .6), t.math("MULTIPLY", n1, .4)), .40, .50)
    for k, h in ((m[0], yellow), (m[1], white)): c = t.mix(t.math("MULTIPLY", t.math("MULTIPLY", k, worn), .9), c, t.mix(n2, L3(h, .6), L3(h, 1.1)))
    c = t.mix(t.math("MULTIPLY", m[2], .78), c, L3("161412")); c = t.mix(t.math("MULTIPLY", jt, .85), c, L3("1c1a18"))
    if dust: c = t.mix(t.math("MULTIPLY", t.ramp(t.math("ADD", t.math("MULTIPLY", n1, .7), t.math("MULTIPLY", n2, .3)), .4, .62), .85), c, t.mix(n3, L3(dust, .75), L3(dust, 1.15)))
    pud = t.math("MULTIPLY", t.ramp(noise(t, co, .16, 4.0, .55), .60 - .14 * wet, .66 - .14 * wet), 1.0 if wet > 0 else 0.0); c = t.mix(t.math("MULTIPLY", pud, .5), c, L3("0d0d0d"))
    r = t.math("SUBTRACT", t.math("ADD", rough - .12, t.math("MULTIPLY", n2, .3)), t.math("MULTIPLY", m[2], .16)); r = t.math("ADD", t.math("MULTIPLY", r, t.math("SUBTRACT", 1.0, pud)), t.math("MULTIPLY", pud, .06))
    b = t.n("ShaderNodeBump", None, Strength=t.math("MULTIPLY", t.math("SUBTRACT", 1.0, pud), .7), Distance=.006, Height=n2).outputs[0]; t.out(bsdf(t, c, r, b, spec=t.math("ADD", spec, t.math("MULTIPLY", pud, .5 - spec))))


def soil(name, a="a98a62", b="6e5338", c_="c9b087", grain=1.0, wet=0.0, ripple=0.0):
    """土・砂。小石まじりの細かい凹凸"""
    t = newmat(name); co = world(t); n1 = noise(t, co, .32, 6.0, .68); n2 = noise(t, co, 3.5, 6.0, .76); n3 = noise(t, co, 42.0, 4.0, .75); vo = t.n("ShaderNodeTexVoronoi", None, Vector=co, Scale=16.0, Randomness=1.0); pb = t.ramp(vo.outputs[0], .34, .1); keep = t.ramp(t.n("ShaderNodeSeparateColor", None, Color=vo.outputs[1]).outputs[0], .72, .74); pb = t.math("MULTIPLY", pb, keep)
    c = t.mix(t.ramp(n1, .32, .68), L3(b), L3(a)); c = t.mix(t.math("MULTIPLY", t.ramp(n2, .5, .72), .7), c, L3(c_)); c = t.mix(1.0, c, t.rgb(t.ramp(n3, .28, .7, .5, 1.25)), "MULTIPLY"); c = t.mix(t.math("MULTIPLY", pb, .55), c, L3(c_, .75))
    att = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0]).outputs; c = t.mix(t.math("MULTIPLY", att[0], .6), c, L3(b, .45))
    h = t.math("ADD", t.math("ADD", t.math("MULTIPLY", n2, .9), t.math("MULTIPLY", n3, .22)), t.math("MULTIPLY", pb, .35))
    if ripple: h = t.math("ADD", h, t.math("MULTIPLY", t.n("ShaderNodeTexWave", None, Vector=co, Scale=.55, Distortion=5.0, Detail=3.0, Detail_Scale=.6).outputs[1], ripple))
    r = .95
    if wet: pud = t.ramp(noise(t, co, .2, 4.0), .55, .6); r = t.math("SUBTRACT", .9, t.math("MULTIPLY", pud, .82)); c = t.mix(t.math("MULTIPLY", pud, .65), c, L3("0c0b0a")); h = t.math("MULTIPLY", h, t.math("SUBTRACT", 1.0, pud))
    t.out(bsdf(t, c, r, bump(t, h, .07 * grain, .85), spec=.25))


def rockmat(name, a="8d7a63", b="4a3d31"):
    t = newmat(name); co = world(t); n1 = noise(t, co, .7, 10.0, .7); n2 = noise(t, co, 9.0, 6.0, .75); up = t.n("ShaderNodeSeparateXYZ", None, Vector=t.n("ShaderNodeNewGeometry").outputs["Normal"]).outputs[2]
    c = t.mix(t.ramp(n1, .32, .66), L3(b), L3(a)); c = t.mix(t.math("MULTIPLY", t.ramp(up, .35, .9), .45), c, L3(a, 1.15)); t.out(bsdf(t, c, .92, bump(t, t.math("ADD", n1, t.math("MULTIPLY", n2, .3)), .12, .9), spec=.2))


def corrmat(name, hexc, rust=.4):  rusty(name, hexc, .5, rust, .2)


def basics(theme="desert"):
    """小物に使う材質一式。theme で車両や箱の色が変わる"""
    od, od2, tent = {"desert": ("8b7a55", "6b6246", "8f8260"), "navy": ("6d767c", "4d565c", "6a6f68"), "wood": ("4b5236", "3a4029", "5b5f40")}[theme]
    rusty("od", od, .6, .3); rusty("od2", od2, .6, .35); rusty("olive", "4a5033", .6, .3); rusty("steelp", "6e7276", .5, .35, .3); rusty("wreck", "3a302a", .8, .95); rusty("yel", "c08d14", .5, .35); rusty("redp", "8a2219", .5, .35); rusty("whitep", "b7b6ae", .55, .3); rusty("iron", "3b3b3c", .5, .5, .6)
    rusty("cont1", "5a6b4a", .55, .45); rusty("cont2", "7a6a4a", .55, .5); rusty("cont3", "5d6468", .55, .5); cloth("sack", "9b8763" if theme != "wood" else "7d7253"); cloth("canvas", tent, 60); cloth("net", "4c5235", 40)
    t = newmat("rubber"); co = t.n("ShaderNodeTexCoord").outputs["Object"]; c = t.mix(noise(t, co, 4.0), L3("141414"), L3("3a3632")); c = dusty(t, c, noise(t, co, 9.0), noise(t, co, 2.0)) if DUST else c; t.out(bsdf(t, c, .85, spec=.25))
    t = newmat("wood"); co = t.n("ShaderNodeTexCoord").outputs["Object"]; g = noise(t, t.n("ShaderNodeMapping", None, Vector=co, Scale=(1.0, 14.0, 14.0)).outputs[0], 2.5, 6.0); t.out(bsdf(t, t.mix(g, L3("4d3a24"), L3("8f7148")), .8, bump(t, g, .01, .5)))
    t = newmat("winglass"); t.out(bsdf(t, L3("0b0f10"), .08)); concrete("conc"); concrete("concd", "6b6963"); glow("lampw", "fff1d8", 14); glow("lampr", "ff2414", 16); glow("lampa", "ff9a20", 16); glow("lampc", "cfe6ff", 14)


# ------------------------------------------------------------------ 配置
KIT = {}
def kit(name, fn, *a):
    if name not in KIT: p = Part(name); del PARTS[name]; fn(p, *a); o = p.build(ENV[0]); KIT[name] = o.data; bpy.data.objects.remove(o)
    return KIT[name]
ENV = [None]
def put(me, loc, rz=0.0, s=1.0, rx=0.0, ry=0.0):
    o = bpy.data.objects.new(me.name, me); ENV[0].objects.link(o); o.location = loc; o.rotation_euler = [math.radians(q) for q in (rx, ry, rz)]; o.scale = (s,) * 3 if np.isscalar(s) else s; return o
def sheet(name, V, F, mat, att=None, smooth=True):
    o = mesh_obj(name, V, F, mat, ENV[0], smooth)
    if att is not None: a = o.data.attributes.new("att", "FLOAT_COLOR", "POINT"); T = np.zeros((len(V), 4), np.float32); T[:, 0] = att; a.data.foreach_set("color", T.ravel())
    return o
def gridmesh(name, xs, ys, Z, mat, att=None):
    n, m = len(xs), len(ys); X, Y = np.meshgrid(xs, ys, indexing="ij"); i = np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]; i = i.ravel(); F = np.column_stack([i, i + m, i + m + 1, i + 1])
    V = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]).astype(np.float32); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(MATS[mat])
    if att is not None: a = me.attributes.new("att", "FLOAT_COLOR", "POINT"); T = np.zeros((len(V), 4), np.float32); T[:, 0] = att.ravel(); a.data.foreach_set("color", T.ravel())
    o = bpy.data.objects.new(name, me); ENV[0].objects.link(o); return o


def corr(p, w, h, M, mat, pitch=.28, d=.05):
    """波板。M のローカル xz 面、中央下が原点"""
    n = max(2, int(w / pitch)); X = []; 
    for i in range(n): X += [(i, 0), (i + .35, 0), (i + .5, 1), (i + .85, 1)]
    X = np.array(X + [(n, 0)], float); x = X[:, 0] / n * w - w / 2; y = X[:, 1] * d; V = np.concatenate([np.column_stack([x, y, np.full(len(x), z)]) for z in (0, h)]); m = len(x); p.add(V @ M[:3, :3].T + M[:3, 3], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, 1.0)


def k_drum(p, m="olive"):
    p.lathe([(.01, .02), (.27, .02), (.29, 0), (.3, .03), (.285, .05), (.285, .28), (.3, .3), (.285, .32), (.285, .57), (.3, .59), (.285, .61), (.285, .84), (.3, .87), (.29, .89), (.27, .87), (.01, .87)], (0, 0, 0), (0, 0, 1), m, 32); p.cyl((.18, 0, .86), (.18, 0, .9), .035, "iron", 10)
def k_jerry(p, m="olive"):
    p.box((0, 0, .22), (.34, .16, .42), m, bev=.03)
    for a in (40, -40): p.box((0, -.082, .22), (.4, .008, .03), m, rot("Y", a), .002); p.box((0, .082, .22), (.4, .008, .03), m, rot("Y", a), .002)
    for y in (-.05, 0, .05): p.tube([(-.1, y, .43), (-.08, y, .49), (.06, y, .49), (.08, y, .43)], .012, m, 6)
    p.cyl((.12, 0, .42), (.15, 0, .5), .03, m, 10)
def k_crate(p, w=1.2, d=.6, h=.5, m="olive"):
    p.box((0, 0, h / 2 + .05), (w, d, h), m, bev=.015); p.box((0, 0, h * .78), (w + .02, d + .02, .02), "iron", bev=.003)
    for x in (-w * .38, w * .38): p.box((x, 0, h / 2 + .05), (.07, d + .04, h + .02), m, bev=.01); p.box((x, 0, .025), (.1, d, .05), "wood")
    for x in (-w * .2, w * .2): p.box((x, -d / 2 - .015, h * .78), (.07, .03, .1), "iron", bev=.004)
    for s in (-1, 1): p.tube([(s * (w / 2), -.12, h * .55), (s * (w / 2 + .05), -.08, h * .5), (s * (w / 2 + .05), .08, h * .5), (s * (w / 2), .12, h * .55)], .012, "iron", 6)
def k_bag(p):
    u = np.linspace(-1, 1, 15); a = np.linspace(0, 2 * np.pi, 18, endpoint=False); V = []
    for x in u: r = (1 - abs(x) ** 5) ** .5 * .5 + .5 * (1 - abs(x) ** 3); r = max(r, .18); V.append(np.column_stack([np.full(18, x * .36), .19 * r * np.sign(np.cos(a)) * abs(np.cos(a)) ** .8, .085 * r * np.sign(np.sin(a)) * abs(np.sin(a)) ** .75 * (1 + .12 * np.sin(5 * x + 2 * a)) + .085]))
    F = [(i * 18 + j, i * 18 + (j + 1) % 18, (i + 1) * 18 + (j + 1) % 18, (i + 1) * 18 + j) for i in range(14) for j in range(18)] + [tuple(range(18)), tuple(range(14 * 18, 15 * 18))]; p.add(np.concatenate(V), F, "sack", 1.0)
def k_jersey(p):
    pr = [(-.3, 0), (.3, 0), (.3, .08), (.14, .32), (.09, .82), (-.09, .82), (-.14, .32), (-.3, .08)]; V = [(x, y, z) for x in (-1.5, 1.5) for y, z in pr]; F = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8)), tuple(range(8, 16))]; p.add(V, F, "conc", 1.0)
    for x in (-1, 1): p.tube([(x - .08, 0, .8), (x - .08, 0, .9), (x + .08, 0, .9), (x + .08, 0, .8)], .015, "iron", 6)
def k_twall(p):
    pr = [(-.75, 0), (.75, 0), (.75, .15), (.12, .5), (.1, 3.6), (-.1, 3.6), (-.12, .5), (-.75, .15)]; V = [(x, y, z) for x in (-.74, .74) for y, z in pr]; F = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8)), tuple(range(8, 16))]; p.add(V, F, "conc", 1.0)
def k_hesco(p):
    p.box((0, 0, .68), (1.06, 1.06, 1.36), "sack", bev=.09); p.box((0, 0, 1.4), (.95, .95, .12), "dirt" if "dirt" in MATS else "sack", bev=.05)
    for s in (-.54, .54):
        for q in np.linspace(-.53, .53, 8): p.box((q, s, .68), (.012, .012, 1.36), "steelp", bev=.002); p.box((s, q, .68), (.012, .012, 1.36), "steelp", bev=.002)
        for z in np.linspace(.03, 1.34, 9): p.box((0, s, z), (1.08, .012, .012), "steelp", bev=.002); p.box((s, 0, z), (.012, 1.08, .012), "steelp", bev=.002)
def k_wire(p, L=6.0):
    n = int(L * 26); a = np.arange(n) / 11 * 2 * np.pi; pts = np.column_stack([np.arange(n) / n * L - L / 2, .42 * np.cos(a), .42 * np.sin(a) + .42]); p.tube(pts, .011, "steelp", 5, 1)
    for i in range(0, n, 2): q = pts[i]; d = unit(A(R.normal(), R.normal(), R.normal())) * .045; p.cyl(q - d, q + d, .006, "steelp", 4)
def k_hedgehog(p):
    for d in ((1, 1, 1), (-1, 1, 1), (0, -1.35, 1)):
        d = unit(A(*d)); M = frame(A(0, 0, .72) - d * .95, d)
        for x, w in ((-.07, .012), (.07, .012)): p.prism([(x - .008, -.08), (x + .008, -.08), (x + .008, .08), (x - .008, .08)], 1.9, M, "wreck", .003)
        p.prism([(-.07, -.006), (.07, -.006), (.07, .006), (-.07, .006)], 1.9, M, "wreck", .002)
def wheel(p, c, r=.52, w=.34, side=1):
    c = A(*c); ax = A(0, side, 0); p.lathe([(r * .55, -w / 2), (r * .93, -w / 2), (r, -w * .36), (r, w * .36), (r * .93, w / 2), (r * .56, w / 2), (r * .52, w * .3), (r * .3, w * .22), (r * .26, w * .42), (.01, w * .42)], c, ax, "rubber", 36)
    for i in range(26): a = i / 26 * 2 * np.pi; p.box(c + r * A(math.cos(a), 0, math.sin(a)), (.05, w * .9, .055), "rubber", rot("Y", -math.degrees(a)) @ rot("Z", 0), .008)
    p.lathe([(r * .54, 0), (r * .5, .02), (r * .3, -.02), (r * .28, .1), (.01, .1)], c + ax * w * .3, ax, "od2", 24)
    for i in range(8): a = i / 8 * 2 * np.pi; p.cyl(c + ax * w * .3 + r * .4 * A(math.cos(a), 0, math.sin(a)), c + ax * (w * .3 + .03) + r * .4 * A(math.cos(a), 0, math.sin(a)), .02, "iron", 6)
def k_truck(p, m="od", cv="canvas"):
    """6 輪トラック（前 = -X）"""
    p.box((0, 0, .95), (7.0, .8, .22), "iron")
    for x in (-2.5, 1.25, 2.55):
        for s in (-1, 1): wheel(p, (x, s * .98, .56), .56, .36, s)
        p.cyl((x, -.9, .56), (x, .9, .56), .08, "iron")
    p.prism([(-3.55, 1.0), (-3.6, 1.65), (-3.3, 1.8), (-2.2, 1.95), (-2.2, 1.0)], 1.7, trans((0, .85, 0)) @ rot("X", 90), m, .05)               # ボンネット
    p.prism([(-2.25, 1.0), (-2.25, 1.95), (-1.85, 2.75), (-.75, 2.8), (-.7, 1.0)], 2.2, trans((0, 1.1, 0)) @ rot("X", 90), m, .05)             # 運転席
    for s in (-1, 1): p.prism([(-2.02, 1.98), (-1.72, 2.6), (-.95, 2.6), (-.95, 1.98)], .02, trans((0, s * 1.105 + .01, 0)) @ rot("X", 90), "winglass", .005); p.box((-1.4, s * 1.11, 1.5), (.95, .02, .75), m, bev=.01); p.box((-2.35, s * 1.32, 2.2), (.03, .2, .4), "iron"); p.box((-2.6, s * 1.0, 1.2), (1.35, .42, .06), m, bev=.02); p.lathe([(.13, 0), (.14, .06), (.12, .07), (.1, .03), (.01, .02)], (-3.6, s * .62, 1.4), (-1, 0, 0), "iron", 18); p.lathe([(.1, 0), (.01, .02)], (-3.63, s * .62, 1.4), (-1, 0, 0), "whitep", 16); p.box((-1.0, s * .98, .72), (.5, .4, .4), m)
    M = rot("Y", 63); p.box((-2.08, 0, 2.36), (.82, 1.9, .02), "winglass", rot("Y", -63), .005); p.box((-2.09, 0, 2.36), (.84, .05, .03), m, rot("Y", -63), .005)
    for z in np.linspace(1.12, 1.6, 7): p.box((-3.6, 0, z), (.04, .85, .035), "iron", bev=.004)
    p.box((-3.72, 0, .95), (.16, 2.2, .24), m, bev=.03); p.tube([(-.62, 1.0, 1.2), (-.62, 1.0, 2.6), (-.62, 1.0, 3.1), (-.5, 1.0, 3.2)], .07, "iron")
    p.box((1.55, 0, 1.2), (4.1, 2.35, .12), m)
    for s in (-1, 1): p.box((1.55, s * 1.16, 1.52), (4.1, .05, .55), m); [p.box((x, s * 1.2, 1.5), (.07, .05, .62), m) for x in np.linspace(-.4, 3.5, 7)]
    for x in (-.48, 3.58): p.box((x, 0, 1.52), (.05, 2.35, .55), m)
    a = np.linspace(0, np.pi, 15); pr = np.column_stack([1.18 * np.sign(np.cos(a)) * abs(np.cos(a)) ** .45, 1.75 + 1.35 * np.sin(a) ** .55]); xs = np.linspace(-.5, 3.6, 41); V = np.concatenate([np.column_stack([np.full(15, x), pr[:, 0] * (1 - .025 * abs(math.sin(x * 3.83 + 1.9))), 1.75 + (pr[:, 1] - 1.75) * (1 - .035 * abs(math.sin(x * 3.83 + 1.9)))]) for x in xs])
    p.add(V, [(i * 15 + j, i * 15 + j + 1, (i + 1) * 15 + j + 1, (i + 1) * 15 + j) for i in range(40) for j in range(14)] + [tuple(range(15)), tuple(range(40 * 15, 41 * 15))], cv, 1.0)
def k_apc(p, m="od"):
    """8 輪の装甲車（前 = -X）"""
    sec = lambda x, w, b, t, k: [(x, -w * .62, b), (x, w * .62, b), (x, w, b + .45), (x, w * k, t), (x, -w * k, t), (x, -w, b + .45)]
    S = [sec(-3.7, 1.0, .95, 1.35, .8), sec(-2.5, 1.35, .6, 2.05, .72), sec(3.1, 1.35, .6, 2.15, .74), sec(3.5, 1.3, .8, 2.0, .74)]; p.add(np.array(S).reshape(-1, 3), [(k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i) for k in range(3) for i in range(6)] + [tuple(range(6)), tuple(range(18, 24))], m, .15)
    for x in (-2.35, -.95, .75, 2.2):
        for s in (-1, 1): wheel(p, (x, s * 1.22, .56), .56, .36, s)
    p.lathe([(.85, 0), (.85, .06), (.7, .1), (.62, .5), (.4, .58), (.01, .58)], (-.2, 0, 2.1), (0, 0, 1), m, 10); p.box((-1.0, 0, 2.38), (.5, .3, .26), m); p.cyl((-1.1, 0, 2.38), (-3.2, 0, 2.5), .045, "iron"); p.cyl((-2.95, 0, 2.485), (-3.25, 0, 2.503), .065, "iron")
    for s in (-1, 1): [p.cyl((-.5 + .16 * k, s * .72, 2.35), (-.62 + .16 * k, s * .95, 2.5), .05, "iron", 10) for k in range(3)]; p.box((1.9, s * 1.12, 1.9), (1.6, .3, .32), "olive", rot("X", s * 15)); p.lathe([(.1, 0), (.11, .05), (.01, .04)], (-3.35, s * .72, 1.5), (-1, 0, .2), "whitep", 14); p.tube([(-3.5, s * .5, 1.45), (-3.62, s * .5, 1.65), (-3.62, s * .95, 1.65), (-3.4, s * .95, 1.45)], .02, "iron", 6)
    p.cyl((3.0, .7, 2.1), (3.3, .8, 5.0), .012, "iron", 6); p.box((-3.72, 0, 1.0), (.1, 1.5, .5), m, rot("Y", 20)); [p.box((.9 + .55 * k, 0, 2.17), (.45, .9, .05), m) for k in range(3)]
def k_cont(p, m="cont1"):
    for s in (-1, 1): corr(p, 5.9, 2.36, trans((0, s * 1.18, .12)) @ (np.eye(4) if s < 0 else rot("Z", 180)), m); p.box((0, s * 1.18, .08), (6.05, .1, .16), m); p.box((0, s * 1.18, 2.52), (6.05, .08, .1), m); corr(p, 2.3, 2.36, trans((s * 2.98, 0, .12)) @ rot("Z", 90 * s), m)
    corr(p, 2.36, 5.95, trans((-2.98, 0, 2.54)) @ rot("Z", -90) @ rot("X", -90), m)
    for x in (-3, 3):
        for y in (-1.18, 1.18): p.box((x, y, 1.3), (.13, .13, 2.6), m); [p.box((x, y, z), (.18, .17, .12), "iron", bev=.01) for z in (.06, 2.55)]
    for y in (-.8, -.35, .35, .8): p.cyl((-3.08, y, .2), (-3.08, y, 2.45), .022, "steelp", 8); p.box((-3.1, y, 1.1), (.04, .22, .04), "steelp")
def k_tent(p):
    a = np.array([(-3, 0), (-2.9, 1.6), (0, 3.0), (2.9, 1.6), (3, 0)]); y = []; 
    for i in range(4): y += [a[i] + (a[i + 1] - a[i]) * t for t in np.linspace(0, 1, 7)[:-1]]
    y = np.array(y + [a[-1]]); xs = np.linspace(-4, 4, 49); V = []
    for x in xs: s = .09 * abs(math.sin(x * math.pi / 2)); V.append(np.column_stack([np.full(len(y), x), y[:, 0] * (1 - s * .3), y[:, 1] * (1 - s) + 0 * y[:, 1]]))
    m = len(y); p.add(np.concatenate(V), [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(48) for j in range(m - 1)] + [tuple(range(m)), tuple(range(48 * m, 49 * m))], "canvas", 1.0)
    p.box((-4.02, 0, 1.0), (.03, 1.2, 2.0), "black", bev=.005)
    for x in np.linspace(-4, 4, 5): [p.tube([(x, s * 2.9, 1.6), (x, s * 4.2, 0)], .012, "sack", 5, 1) for s in (-1, 1)]
def lattice(p, h, w0, w1, n, m="steelp", r=.05):
    c = lambda i, k: A((-1, 1, 1, -1)[k] * (w0 + (w1 - w0) * i / n) / 2, (-1, -1, 1, 1)[k] * (w0 + (w1 - w0) * i / n) / 2, h * i / n)
    for k in range(4):
        p.cyl(c(0, k), c(n, k), r, m, 8)
        for i in range(n): p.cyl(c(i, k), c(i + 1, (k + 1) % 4), r * .55, m, 6); p.cyl(c(i + 1, k), c(i, (k + 1) % 4), r * .55, m, 6); p.cyl(c(i + 1, k), c(i + 1, (k + 1) % 4), r * .6, m, 6)
def k_tower(p):
    """見張り塔"""
    lattice(p, 6.0, 3.2, 2.4, 3, "wood", .1); p.box((0, 0, 6.08), (3.3, 3.3, .14), "wood")
    for s in (-1, 1): corr(p, 3.2, 1.1, trans((0, s * 1.58, 6.15)), "od2"); corr(p, 3.2, 1.1, trans((s * 1.58, 0, 6.15)) @ rot("Z", 90), "od2"); [p.box((s * 1.5, q * 1.5, 7.3), (.12, .12, 2.4), "wood") for q in (-1, 1)]
    corr(p, 4.0, 4.0, trans((0, -2.0, 8.6)) @ rot("X", -84), "steelp"); p.cyl((-1.2, -1.75, 7.35), (-1.35, -2.2, 7.25), .24, "iron", 18); p.lathe([(.22, 0), (.01, .01)], (-1.35, -2.21, 7.25), (-.15, -.45, -.1), "lampc", 18)
def k_flood(p, h=6.5, lamp="lampc"):
    lattice(p, h, .55, .4, 9, "steelp", .025); p.box((0, 0, .15), (1.8, 1.8, .3), "yel"); p.box((0, 0, h + .1), (1.9, .1, .1), "iron")
    for x in (-.7, -.23, .23, .7): p.box((x, -.12, h + .35), (.4, .2, .34), "iron", rot("X", 20)); p.box((x, -.235, h + .31), (.34, .02, .28), lamp, rot("X", 20), .003)
def k_radar(p):
    p.box((0, 0, .8), (2.4, 1.9, 1.3), "od"); [wheel(p, (x, s * 1.0, .42), .42, .26, s) for x in (-.6, .6) for s in (-1, 1)]; p.cyl((0, 0, 1.4), (0, 0, 2.6), .22, "od2"); a = np.linspace(-.5, .5, 15); V = [(-.9 * (math.cos(q * 2) - 1) * 1.2 - .1, 2.6 * math.sin(q * 1.3), 2.6 + z * 1.5 + .9) for q in a for z in np.linspace(-.5, .5, 7)]; p.add(V, [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(14) for j in range(6)], "od", .1); p.tube([(0, 0, 2.7), (1.1, 0, 2.7), (1.3, 0, 3.3)], .04, "iron"); p.box((1.3, 0, 3.4), (.2, .3, .3), "iron")
def k_cart(p):
    """ミサイル運搬車"""
    p.box((0, 0, .5), (3.2, .9, .1), "yel"); [wheel(p, (x, s * .55, .24), .24, .16, s) for x in (-1.2, 1.2) for s in (-1, 1)]; p.tube([(-1.6, 0, .5), (-2.3, 0, .45), (-2.6, 0, .8)], .035, "yel")
    for y in (-.28, .28):
        p.lathe([(.001, 0), (.06, .12), (.12, .4), (.14, .6), (.14, 3.0), (.1, 3.1), (.1, 3.0)], (-1.7, y, .78), (1, 0, 0), "whitep", 22); p.lathe([(.142, .75), (.142, .83)], (-1.7, y, .78), (1, 0, 0), "yel", 22); p.lathe([(.142, 1.0), (.142, 1.04)], (-1.7, y, .78), (1, 0, 0), "redp", 22)
        for i in range(4): a = math.pi / 4 + i * math.pi / 2; [p.prism([(0, 0), (.25, .22), (.38, .22), (.4, 0)], .015, trans((x, y + .13 * math.cos(a), .78 + .13 * math.sin(a))) @ rot("X", math.degrees(a)), "whitep", .003) for x in (-.6, .85)]
    for x in (-.8, .7): p.box((x, 0, .6), (.12, .95, .16), "iron")
def k_cabinet(p, m="redp"):
    p.box((0, 0, .55), (1.1, .5, .9), m); [p.box((0, -.26, .2 + .14 * i), (1.0, .02, .12), m, bev=.006) for i in range(6)]; [p.box((0, -.28, .23 + .14 * i), (.7, .02, .02), "steelp", bev=.004) for i in range(6)]; [p.cyl((x, y - .03, .07), (x, y + .03, .07), .07, "rubber", 14) for x in (-.45, .45) for y in (-.18, .18)]; p.box((.2, 0, 1.03), (.4, .3, .08), "iron")
def k_stair(p, h=3.0):
    """整備用の足場"""
    for x in (-1.1, 1.1):
        for y in (-.6, .6): p.cyl((x, y, .1), (x, y, h + 1.05), .035, "yel", 10)
    p.box((0, 0, h), (2.4, 1.35, .06), "steelp")
    for z in (h + .5, h + 1.02): p.cyl((-1.1, .6, z), (1.1, .6, z), .025, "yel", 8); p.cyl((1.1, -.6, z), (1.1, .6, z), .025, "yel", 8)
    for s in (-1, 1): p.cyl((-1.1, s * .6, .2), (1.1, s * .6, h - .2), .022, "yel", 8); p.cyl((1.1, s * .6, .2), (-1.1, s * .6, h - .2), .022, "yel", 8); p.cyl((-1.1 - .55 * h, s * .4, .05), (-1.15, s * .4, h), .035, "yel", 8)
    for i in range(int(h / .28)): q = (i + .5) / int(h / .28); p.box((-1.1 - .55 * h * (1 - q), 0, h * q), (.24, .8, .03), "steelp")
def k_heli(p, m="olive"):
    X = A(-5.2, -4.6, -3.4, -1.5, .5, 1.8, 3.2, 8.0); L = Loft(X, [[(0, t), (.6 * w, t * .95 + b * .05), (w, (t + b) / 2), (.7 * w, b), (0, b)] for t, b, w in zip((.1, .7, 1.3, 1.45, 1.4, 1.1, .75, .55), (-.3, -.75, -1.0, -1.05, -1.0, -.8, -.1, .25), (.2, .7, 1.05, 1.1, 1.1, .8, .35, .15))]); p.skin(L, -5.2, 8.0, -4, 4, m, 40, 33, cap=True)
    for s in (-1, 1): p.plate(L, [(-4.5, .7 * s), (-3.3, .75 * s), (-3.2, 1.8 * s), (-4.4, 1.9 * s)], "winglass", .02); p.plate(L, [(-2.6, 1.0 * s), (-1.8, 1.0 * s), (-1.8, 1.8 * s), (-2.6, 1.8 * s)], "winglass", .02); p.cyl((-1.6, s * .55, 1.75), (1.2, s * .5, 1.65), .32, m, 14); p.box((-.3, s * 1.7, -.2), (1.0, 1.4, .1), m); p.cyl((-1.3, s * 2.2, -.35), (.6, s * 2.2, -.35), .18, "iron", 12); p.cyl((-1.8, s * 1.0, -1.0), (-1.8, s * 1.2, -1.6), .06, "iron", 8); wheel(p, (-1.8, s * 1.3, -1.65), .28, .18, s); p.box((7.3, s * .9, .5), (.6, 1.6, .06), m)
    p.prism([(7.2, .4), (8.4, 2.3), (9.0, 2.3), (8.4, .3)], .14, trans((0, .07, 0)) @ rot("X", 90), m); p.cyl((-.4, 0, 1.4), (-.4, 0, 2.35), .12, "iron")
def k_rotor(p, r=6.2, n=4):
    p.cyl((0, 0, -.1), (0, 0, .15), .25, "iron")
    for i in range(n): p.box((rot("Z", i * 360 / n + 20) @ A(r / 2, 0, 0, 1))[:3], (r, .32, .03), "iron", rot("Z", i * 360 / n + 20), .005)
def k_mine(p):
    a = np.linspace(-np.pi / 2, np.pi / 2, 15); p.lathe([(max(.75 * math.cos(q), .001), .75 * math.sin(q)) for q in a], (0, 0, 0), (0, 0, 1), "wreck", 32); p.lathe([(.76, -.05), (.79, -.04), (.79, .04), (.76, .05)], (0, 0, 0), (0, 0, 1), "wreck", 32)
    for i in range(14): z = 1 - (i + .5) / 7; q = i * 2.4; d = A(math.sqrt(1 - z * z) * math.cos(q), math.sqrt(1 - z * z) * math.sin(q), z); p.cyl(d * .72, d * .95, .05, "wreck", 10); p.cyl(d * .93, d * 1.0, .035, "iron", 10)
    p.tube([(-.12, 0, -.74), (-.12, 0, -.9), (.12, 0, -.9), (.12, 0, -.74)], .03, "wreck", 8)
def k_chain(p, n=40):
    for i in range(n): p.tube([A(0, 0, -.9 - .17 * i) + (rot("Z", 90 * (i % 2)) @ A(.055 * math.cos(q), 0, .11 * math.sin(q), 1))[:3] for q in np.linspace(0, 2 * np.pi, 9)], .016, "wreck", 6, 1)
def k_rubble(p, n=60, s=1.0, m="concd"):
    for i in range(n): a = R.uniform(0, 6.28); r = abs(R.normal(0, 1.1)) * s; z = max(0, (1.5 - r / s) * .45) * R.random() * s; q = R.lognormal(-1.5, .5, 3) * s; p.box((r * math.cos(a), r * math.sin(a), z + .05), q + .05, m, rot((1, 0, 0), R.uniform(-60, 60)) @ rot("Z", R.uniform(0, 360)) @ rot("Y", R.uniform(-40, 40)), .02, R.uniform(.6, 1))
    for i in range(n // 8): a = R.uniform(0, 6.28); q = A(R.normal(0, .8) * s, R.normal(0, .8) * s, .3); p.tube([q, q + A(math.cos(a), math.sin(a), 1.2) * .5 * s, q + A(math.cos(a) * 1.6, math.sin(a) * 1.6, 1.0) * .8 * s], .014, "wreck", 5, 3)


def bags(x0, y0, x1, y1, h=5, lift=0.0):
    """土のうを互い違いに積む"""
    me = kit("bag", k_bag); d = A(x1 - x0, y1 - y0); L = np.linalg.norm(d); d = d / L; a = math.degrees(math.atan2(d[1], d[0]))
    for k in range(h):
        n = int(L / .66) - (k > 2) * 1
        for i in range(n): q = A(x0, y0) + d * ((i + .5 + .5 * (k % 2)) * .66); put(me, (q[0] + R.normal(0, .02), q[1] + R.normal(0, .03), lift + k * .148), a + R.normal(0, 4), (1, 1 + R.normal(0, .06), 1), R.normal(0, 3), R.normal(0, 3))
def drums(x, y, n=5):
    for i in range(n): a = i * 2.4; r = .36 * math.sqrt(i) * 1.15; put(kit("drum" + str(i % 3), k_drum, ("olive", "od2", "redp")[i % 3]), (x + r * math.cos(a), y + r * math.sin(a), 0), R.uniform(0, 360))
def crates(x, y, n=6, rz=0):
    me = kit("crate", k_crate); c2 = kit("crate2", k_crate, .8, .5, .4, "od2"); M = rot("Z", rz)
    for i in range(n): k, j = i % 3, i // 3; q = M @ A((k - 1) * .02 + R.normal(0, .04), (k - 1) * .68, 0, 1); put(me if i % 4 else c2, (x + q[0], y + q[1], j * .56), rz + R.normal(0, 3))


# ------------------------------------------------------------------ 空・煙・光
def sun_dir(el, az): e, a = math.radians(el), math.radians(az); return A(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))


def sky(el, az, strength=.12, clouds=.5, haze="c9b79a", hazek=1.0, cdark=(.45, .47, .52), clight=(1.0, .95, .88), sunp=4.0, suncol=(1, .9, .78), night=None, cscale=1.0, angle=1.0, aerosol=1.0, seed=0.0):
    """大気散乱の空 + 雲。地平線はもやの色に溶かす"""
    s = bpy.context.scene; w = bpy.data.worlds.new("sky"); w.use_nodes = True; t = NT(w); g = t.n("ShaderNodeTexCoord").outputs["Generated"]; sp = t.n("ShaderNodeSeparateXYZ", None, Vector=g).outputs; sd = sun_dir(el, az)
    if night: c = t.mix(t.ramp(sp[2], -.05, .6), night[0], night[1])
    else:
        k = t.n("ShaderNodeTexSky", dict(sky_type="MULTIPLE_SCATTERING", sun_disc=False, sun_elevation=math.radians(el), sun_rotation=math.radians(90 - az), air_density=1.0, aerosol_density=aerosol)); t.t.links.new(g, k.inputs[0]) if k.inputs else None
        c = t.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=k.outputs[0], Scale=strength).outputs[0]
    z = t.math("ADD", t.math("MAXIMUM", sp[2], 0.0), .09); p = t.n("ShaderNodeCombineXYZ", None, X=t.math("DIVIDE", sp[0], z), Y=t.math("DIVIDE", sp[1], z), Z=seed).outputs[0]
    n1 = noise(t, p, .55 * cscale, 10.0, .58, Distortion=.35); n2 = noise(t, t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=p, i1=tuple(sd * .35)).outputs[0], .55 * cscale, 6.0, .58, Distortion=.35)
    cov = t.ramp(n1, .66 - .3 * clouds, .82 - .3 * clouds); lit = t.ramp(t.math("SUBTRACT", n1, n2), -.10, .10, 0.0, 1.0); dsun = t.n("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=g, i1=tuple(sd)).outputs["Value"]
    cc = t.mix(lit, (*cdark, 1), (*clight, 1)); cc = t.mix(t.math("MULTIPLY", t.math("POWER", t.math("MAXIMUM", dsun, 0.0), 10.0), .7), cc, tuple(x * 1.7 for x in suncol) + (1,)) if not night else cc
    c = t.mix(t.math("MULTIPLY", cov, .92), c, cc)
    f = t.mix(t.math("POWER", t.math("MAXIMUM", dsun, 0.0), FOG["pow"]), FOG["col"], FOG["scol"]) if FOG else L3(haze); c = t.mix(t.math("MULTIPLY", t.ramp(sp[2], .22, .0), hazek), c, f)
    bg = t.n("ShaderNodeBackground", None, Color=c, Strength=1.0); t.t.links.new(bg.outputs[0], t.n("ShaderNodeOutputWorld").inputs[0]); s.world = w; w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    if sunp: l = bpy.data.lights.new("sun", "SUN"); l.energy = sunp; l.color = suncol; l.angle = math.radians(angle); o = bpy.data.objects.new("sun", l); ENV[0].objects.link(o); o.matrix_world = Matrix(frame((0, 0, 20), sd).tolist())
    return w


def fog(hexc, shexc=None, el=20, az=0, dens=.012, pow_=5.0, k=1.0, sk=1.3, start=6.0, up=None, mx=1.0): FOG.clear(); FOG.update(col=L3(hexc, k), scol=L3(shexc or hexc, sk), sun=sun_dir(el, az), dens=dens, pow=pow_, start=start, max=mx, up=up)


def smoke(loc, w, h, lean=.35, dark="1a1816", lit="6d655c", fire=0.0, speed=.12, dens=1.0, face=(-10, -5), seed=0.0, N=80, power=1.0):
    """立ちのぼる煙（板に流れるノイズを貼る）。fire > 0 で根元に炎"""
    nm = "smoke%d" % len(bpy.data.materials); t = newmat(nm); uv = t.n("ShaderNodeSeparateXYZ", None, Vector=t.n("ShaderNodeTexCoord").outputs["Object"]).outputs; tm = t.n("ShaderNodeValue"); tm.outputs[0].default_value = 0; tm.outputs[0].keyframe_insert("default_value", frame=1); tm.outputs[0].default_value = speed * N / 24; tm.outputs[0].keyframe_insert("default_value", frame=1 + N)
    fc = nm; v = uv[2]; x = uv[0]; asp = h / w                       # x: -.5..0.5, v: 0..1
    hh = t.math("POWER", v, 1.35); xc = t.math("SUBTRACT", x, t.math("MULTIPLY", hh, lean)); wd = t.math("ADD", .07, t.math("MULTIPLY", t.math("POWER", v, .8), .22))
    p = t.n("ShaderNodeCombineXYZ", None, X=t.math("MULTIPLY", xc, 1.0), Y=t.math("SUBTRACT", t.math("MULTIPLY", v, asp), t.math("MULTIPLY", tm.outputs[0], 1.0)), Z=t.math("ADD", seed, t.math("MULTIPLY", tm.outputs[0], .35))).outputs[0]
    n1 = noise(t, p, 5.5, 5.0, .54, Distortion=.5); n2 = noise(t, t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=p, i1=(.03, .035, 0)).outputs[0], 5.5, 6.0, .6, Distortion=.5)
    ed = t.math("SUBTRACT", 1.0, t.math("DIVIDE", t.math("ABSOLUTE", xc), wd)); a = t.ramp(t.math("ADD", t.math("MULTIPLY", ed, .7), t.math("MULTIPLY", t.math("SUBTRACT", n1, .5), 1.6)), .0, .7); a = t.math("MULTIPLY", t.math("MULTIPLY", a, t.ramp(v, 1.0, .55)), t.math("MULTIPLY", t.ramp(v, 0.0, .02), dens), True)
    c = t.mix(t.ramp(t.math("SUBTRACT", n1, n2), -.07, .09), L3(dark, power), L3(lit, power))
    if fire: fk = t.math("MULTIPLY", t.ramp(v, .16, .0), t.ramp(t.math("ADD", n1, t.math("MULTIPLY", ed, .25)), .5, .72)); c = t.mix(t.math("MULTIPLY", fk, 1.0, True), c, (4.0 * fire, 1.1 * fire, .16 * fire, 1)); c = t.mix(t.math("MULTIPLY", t.ramp(v, .4, .02), .35), c, (.9 * fire, .22 * fire, .04 * fire, 1))
    m = t.n("ShaderNodeMixShader", None, Fac=a); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1]); t.t.links.new(t.n("ShaderNodeEmission", None, Color=c).outputs[0], m.inputs[2]); fogmix(t, m, a, c, .5)
    o = mesh_obj(nm, [(-1, 0, 0), (1.4, 0, 0), (1.4, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], nm, ENV[0]); d = A(face[0] - loc[0], face[1] - loc[1]); o.location = loc; o.rotation_euler = (0, 0, math.atan2(d[1], d[0]) + math.pi / 2); o.scale = (w, 1, h); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = bool(fire); return o


def fogmix(t, m, a, c, amt=1.0):
    """半透明の板：もやは不透明な部分の色だけに掛ける"""
    if FOG: k = t.math("MULTIPLY", t.math("SUBTRACT", 1.0, t.math("EXPONENT", t.math("MULTIPLY", t.math("MAXIMUM", t.math("SUBTRACT", t.n("ShaderNodeCameraData").outputs["View Distance"], FOG["start"]), 0.0), -FOG["dens"]))), FOG["max"] * amt); c = t.mix(k, c, t.fogcol()); t.t.links.new(t.n("ShaderNodeEmission", None, Color=c).outputs[0], m.inputs[2])
    t.t.links.new(m.outputs[0], t.n("ShaderNodeOutputMaterial").inputs[0])


def puffmat(name="puff", hexc="b59a74", k=1.0, dens=.5):
    t = newmat(name); co = t.n("ShaderNodeTexCoord").outputs["Object"]; inf = t.n("ShaderNodeObjectInfo"); r = t.n("ShaderNodeVectorMath", dict(operation="LENGTH"), i0=co).outputs["Value"]; p = t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=co, i1=t.n("ShaderNodeCombineXYZ", None, X=t.math("MULTIPLY", inf.outputs["Random"], 60.0), Y=0.0, Z=t.math("MULTIPLY", inf.outputs["Random"], 23.0)).outputs[0]).outputs[0]
    n = noise(t, p, 1.6, 7.0, .62); a = t.math("MULTIPLY", t.math("MULTIPLY", t.ramp(t.math("ADD", t.math("SUBTRACT", 1.0, r), t.math("MULTIPLY", t.math("SUBTRACT", n, .5), 1.5)), .12, .85), inf.outputs["Alpha"]), dens, True)
    c = t.mix(t.ramp(n, .3, .7), L3(hexc, .7 * k), L3(hexc, 1.15 * k)); m = t.n("ShaderNodeMixShader", None, Fac=a); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1]); t.t.links.new(t.n("ShaderNodeEmission", None, Color=c).outputs[0], m.inputs[2]); fogmix(t, m, a, c)
def puff(p, f0, eye, r0=.25, r1=1.2, life=40, drift=(.25, .1, .3), mat="puff", a=1.0, sq=.6):
    o = mesh_obj("puff", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], mat, ENV[0]); d = A(*eye)[:2] - A(*p)[:2]; o.rotation_euler = (0, 0, math.atan2(d[1], d[0]) + math.pi / 2); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    for i in range(9): q = i / 8; e = 1 - (1 - q) ** 2; f = f0 + life * q; r = r0 + (r1 - r0) * e; o.location = A(*p) + A(*drift) * life / 24 * e + A(0, 0, r * sq * .5); o.scale = (r, 1, r * sq); o.color = (1, 1, 1, a * min(1, q * 7) * (1 - q) ** 1.3); o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f); o.keyframe_insert("color", frame=f)
    return o


def beam(p0, p1, r0, r1, col=(1, .95, .85), k=.25, n=32, fade=1.4):
    """光の筋（輪郭がやわらかい円すい）"""
    nm = "beam%d" % len(bpy.data.materials); t = newmat(nm); at = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0]).outputs[0]; g = t.n("ShaderNodeNewGeometry"); fz = t.math("POWER", t.math("ABSOLUTE", t.n("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=g.outputs["Normal"], i1=g.outputs["Incoming"]).outputs["Value"]), 2.2)
    nz = t.ramp(noise(t, world(t), .5, 4.0), .25, .75, .55, 1.15); e = t.math("MULTIPLY", t.math("MULTIPLY", t.math("MULTIPLY", fz, t.math("POWER", t.math("SUBTRACT", 1.0, at), fade)), nz), k); m = t.n("ShaderNodeAddShader"); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], m.inputs[0]); t.t.links.new(t.n("ShaderNodeEmission", None, Color=(*col, 1), Strength=e).outputs[0], m.inputs[1]); t.t.links.new(m.outputs[0], t.n("ShaderNodeOutputMaterial").inputs[0])
    p0, p1 = A(*p0), A(*p1); M = frame(p0, p1 - p0); L = np.linalg.norm(p1 - p0); a = np.arange(n) / n * 2 * np.pi; V = np.concatenate([np.column_stack([(r0 + (r1 - r0) * q) * np.cos(a), (r0 + (r1 - r0) * q) * np.sin(a), np.full(n, L * q)]) for q in np.linspace(0, 1, 9)]) @ M[:3, :3].T + M[:3, 3]
    o = sheet(nm, V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(8) for j in range(n)], nm, np.repeat(np.linspace(0, 1, 9), n)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o


def spot(loc, at, power, deg=50, col=(1, 1, 1), soft=.25, blend=.6):
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = power; l.color = col; l.spot_size = math.radians(deg); l.spot_blend = blend; l.shadow_soft_size = soft; o = bpy.data.objects.new("spot", l); ENV[0].objects.link(o); o.matrix_world = Matrix(frame(A(*loc), A(*loc) - A(*at)).tolist()); return o


# ------------------------------------------------------------------ 文字
def textimg(lines, path, stencil=True, pad=20, size=200, spacing=1.12):
    f = ImageFont.truetype(FONT, size); lines = lines.split("\n"); W = max(int(f.getlength(l)) for l in lines) + 2 * pad; H = int(size * spacing * len(lines)) + 2 * pad; im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((W / 2, pad + size * spacing * (i + .5)), l, font=f, fill=255, anchor="mm")
    if stencil:
        x = [W / 2 - f.getlength(lines[0]) / 2]
        for i, l in enumerate(lines):
            x0 = W / 2 - f.getlength(l) / 2
            for ch in l: w = f.getlength(ch); ch in "0ABDOPQR4689&" and d.rectangle([x0 + w / 2 - size * .022, pad + size * spacing * i, x0 + w / 2 + size * .022, pad + size * spacing * (i + 1)], fill=0); x0 += w
    im.save(path); return W / H
def hazard(path, n=9, w=1600, h=160):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); s = w / n; [d.polygon([(i * s, h), (i * s + s / 2, h), (i * s + s / 2 + h, 0), (i * s + h, 0)], fill=255) for i in range(-2, n + 1)]; im.save(path); return w / h
def inkmat(name, path, hexc="d2d0c6", worn=.5, bg=None):
    if name in MATS: return
    t = newmat(name); uv = t.n("ShaderNodeTexCoord").outputs["UV"]; a = tex(t, path, uv, ext="CLIP").outputs[0]; n = noise(t, t.n("ShaderNodeTexCoord").outputs["Object"], 7.0, 7.0, .75); a = t.math("MULTIPLY", a, t.ramp(n, .30 + .16 * worn, .38 + .16 * worn))
    b = bsdf(t, L3(hexc), .7)
    if bg: k = t.mix(a, L3(bg), L3(hexc)); t.out(bsdf(t, k, .6)); return
    m = t.n("ShaderNodeMixShader", None, Fac=a); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1]); t.t.links.new(b, m.inputs[2]); t.out(m.outputs[0])
_dn = [0]
def sign(text, M, h, hexc="d2d0c6", bg=None, stencil=True, worn=.5):
    """壁などに文字を貼る。M の xy 面、中央が原点、h = 高さ(m)"""
    _dn[0] += 1; p = TMP + "t%s_%d.png" % (bpy.context.scene.get("shot", "x"), _dn[0]); asp = hazard(p) if text == "////" else textimg(text, p, stencil); w = h * asp; nm = "ink%d" % _dn[0]; inkmat(nm, p, hexc, worn, bg); V = (np.array([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]) @ M[:3, :3].T) + M[:3, 3]; o = mesh_obj(nm, V, [(0, 1, 2, 3)], nm, ENV[0], False); u = o.data.uv_layers.new(); u.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); return o
def stencil(part, x, z, side, h, text, hexc="c9ccc8", tilt=0.0, worn=.55, coll=None, y=None):
    """機体の側面へ文字を吹き付ける。side = -1 で左右の -Y 側。表面に沿わせて貼る"""
    o = PARTS[part].obj; org = PARTS[part].o; bv = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]); _dn[0] += 1; pth = TMP + "t%s_%d.png" % (bpy.context.scene.get("shot", "x"), _dn[0]); asp = hazard(pth) if text == "////" else textimg(text, pth); w = h * asp; nm = "ink%d" % _dn[0]; inkmat(nm, pth, hexc, worn); nx, nz = 26, 9; V, ok = [], []
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for i in range(nx):
        for j in range(nz):
            a, b = (i / (nx - 1) - .5) * w, (j / (nz - 1) - .5) * h; px, pz = x + (a * c - b * s) * -side, z + a * s + b * c; hit = bv.ray_cast(Vector((px - org[0], 6 * side - org[1], pz - org[2])), Vector((0, -side, 0))); V.append((px - org[0], (hit[0].y if hit[0] else np.nan), pz - org[2]))
    V = np.array(V); md = np.nanmedian(V[:, 1] * side)
    if not np.isfinite(md): print("stencil miss", part, text); return
    Y = V[:, 1] * side; Y = np.where(np.isnan(Y), md, Y).reshape(nx, nz); ax = np.arange(nx)
    from scipy.ndimage import maximum_filter, gaussian_filter
    Y = gaussian_filter(maximum_filter(Y, 3), .7) + .012; V[:, 1] = Y.ravel() * side; F = [(i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1) for i in range(nx - 1) for j in range(nz - 1)]; q = mesh_obj(nm, V, F, nm, coll or bpy.data.collections[-1]); u = q.data.uv_layers.new(); uvs = [((k // nz) / (nx - 1), (k % nz) / (nz - 1)) for f in F for k in f]; u.data.foreach_set("uv", np.array(uvs).ravel()); q.parent = o; q.visible_shadow = False; return q


# ------------------------------------------------------------------ 地形
def terrain(mat, x=(-26, 40), y=(-16, 44), step=.1, amp=.5, flat=3.5, rough=.035, seed=3, tracks=(), craters=(), level=0.0, center=0.0, big=2.6, far=True, farmat=None, ripple=0.0):
    xs, ys = np.arange(x[0], x[1], step), np.arange(y[0], y[1], step); X, Y = np.meshgrid(xs, ys, indexing="ij"); nx, ny = X.shape; m = max(nx, ny)
    Z = fbm(m, m, big, seed)[:nx, :ny] * amp; k = np.clip((np.abs(Y - center) - flat) / 7, 0, 1); k = k * k * (3 - 2 * k); Z = Z * k + fbm(m, m, 1.9, seed + 1, 12)[:nx, :ny] * rough + np.maximum(Y - 12, 0) * .012 * k; D = np.zeros_like(Z)
    for (x0, y0, a, w, d) in tracks:                                 # わだち
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); u = (X - x0) * c + (Y - y0) * s; v = -(X - x0) * s + (Y - y0) * c + .35 * np.sin(u * .16)
        for off in (-1, 1): g = np.exp(-((np.abs(v - off) / w) ** 4)); tr = .5 + .5 * np.sign(np.sin(u * 21 + np.abs(v - off) * 14 * off)); Z -= d * g * (.75 + .35 * tr); Z += d * .5 * np.exp(-(((np.abs(v - off) - w * 1.5) / (w * .4)) ** 2)); D = np.maximum(D, g * .7)
    for (x0, y0, r, d) in craters: q = np.hypot(X - x0, Y - y0) / r; q = q * (1 + .08 * np.sin(np.arctan2(Y - y0, X - x0) * 7)); Z += d * (np.where(q < 1, q ** 2 * 1.3 - 1, .3 * np.exp(-((q - 1) / .35) ** 1.0 * 1.0))); D = np.maximum(D, np.clip(1.3 - q, 0, 1))
    gridmesh("ground", xs, ys, Z + level, mat, D)
    if far: n = 260; fx, fy = np.linspace(-120, 420, n), np.linspace(-160, 420, n); FX, FY = np.meshgrid(fx, fy, indexing="ij"); FZ = fbm(n, n, 2.6, seed + 5) * 1.6; ins = (FX > x[0] + 2) & (FX < x[1] - 3) & (FY > y[0] + 2) & (FY < y[1] - 3); FZ = np.where(ins, -3.0, FZ * np.clip(np.hypot(np.maximum(FX - x[1], 0) + np.maximum(x[0] - FX, 0), np.maximum(FY - y[1], 0) + np.maximum(y[0] - FY, 0)) / 25, 0, 1) + np.maximum(np.minimum(FY, y[1]) - 12, 0) * .012 - .12); gridmesh("far", fx, fy, FZ + level, farmat or mat)
    from scipy.interpolate import RegularGridInterpolator as RG
    return RG((xs, ys), Z + level, bounds_error=False, fill_value=level)


def mountains(mat, dist=300, h=60, az=(-30, 110), seed=9, base=-5):
    n, m = 420, 60; a = np.radians(np.linspace(*az, n)); r = np.linspace(dist, dist * 1.7, m); Z = fbm(n, n, 2.3, seed)[:, :m]; rid = 1 - np.abs(fbm(n, n, 2.0, seed + 1)[:, :m]) * .7; prof = np.sin(np.linspace(0, np.pi, m)) ** .8; H = np.maximum((.5 + .35 * Z + .4 * rid) * prof[None], 0) * h; X = r[None] * np.cos(a)[:, None] - 9; Y = r[None] * np.sin(a)[:, None] - 5
    V = np.column_stack([X.ravel(), Y.ravel(), H.ravel() + base]); F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]; mesh_obj("mountains", V, F, mat, ENV[0])


def stones(mat, n, area_, hgt, smin=.02, smax=.16, seed=0, keep=None):
    """小石をばらまく（1 つのメッシュにまとめる）"""
    import bmesh
    from mathutils import noise as mn
    r = np.random.default_rng(seed); T = []
    for i in range(6):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); P = np.array([v.co for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); o = r.uniform(0, 50, 3); P *= np.array([1 + .7 * mn.noise(Vector(p * 1.3 + o)) for p in P])[:, None]; T.append((P * r.uniform(.6, 1.1, 3), F))
    x, y = r.uniform(area_[0], area_[1], n), r.uniform(area_[2], area_[3], n); s = smin * (smax / smin) ** (r.random(n) ** 2.4); z = hgt(np.column_stack([x, y])) if hgt else np.zeros(n); V, G, c = [], [], 0
    for i in range(n):
        if keep and not keep(x[i], y[i], s[i]): continue
        P, F = T[i % 6]; q = r.uniform(0, 6.28); Rz = A([math.cos(q), -math.sin(q), 0], [math.sin(q), math.cos(q), 0], [0, 0, 1]); V.append(P @ Rz.T * s[i] + A(x[i], y[i], z[i] + s[i] * .2)); G.append(F + c); c += len(P)
    V = np.concatenate(V).astype(np.float32); F = np.concatenate(G); me = bpy.data.meshes.new("stones"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.materials.append(MATS[mat]); ENV[0].objects.link(bpy.data.objects.new("stones", me))


def grass(n, area_, hgt, hexc="9a8450", h=.28, seed=0, keep=None, blades=26):
    """枯れ草の株"""
    if "grass" not in MATS: t = newmat("grass"); at = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0]).outputs; t.out(bsdf(t, t.mix(at[0], L3(hexc, .35), L3(hexc, 1.1)), .8, spec=.2))
    r = np.random.default_rng(seed); V, F, T = [], [], []; c = 0
    for i in range(n):
        x, y = r.uniform(area_[0], area_[1]), r.uniform(area_[2], area_[3])
        if keep and not keep(x, y, 0): continue
        z = float(hgt([[x, y]])[0]) if hgt else 0.0; k = r.uniform(.5, 1.3)
        for b in range(blades): a = r.uniform(0, 6.28); d = A(math.cos(a), math.sin(a), 0); l = h * k * r.uniform(.5, 1.2); o = A(x, y, z - .01) + d * r.uniform(0, .07) * k; w = np.cross(d, (0, 0, 1)) * .006; q = o + d * l * .25 + A(0, 0, l * .6); e = o + d * l * r.uniform(.4, .95) + A(0, 0, l * r.uniform(.75, 1.0)); V += [o - w, o + w, q + w * .8, q - w * .8, e]; T += [0, 0, .6, .6, 1]; F += [(c, c + 1, c + 2, c + 3), (c + 3, c + 2, c + 4)]; c += 5
    if V: sheet("grass", V, F, "grass", np.array(T))
