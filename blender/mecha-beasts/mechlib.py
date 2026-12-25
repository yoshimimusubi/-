"""メカを組み立てる共通部品。前 = -X、上 = +Z、左右 = Y。
頂点属性 att: R=縁からの距離 G=パーツごとの乱数 B=縁のはがれ A=焼け色の位置"""
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector
from scipy.interpolate import PchipInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(3)
A = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
MATS = {}
PARTS = {}


def reset(fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); PARTS.clear()
    bpy.context.scene.render.fps = fps


# ------------------------------------------------------------------ 材質
class NT:
    def __init__(s, mat): s.t = mat.node_tree; s.t.nodes.clear()
    def n(s, typ, props=None, **inp):
        nd = s.t.nodes.new(typ)
        for k, v in (props or {}).items(): setattr(nd, k, v)
        for k, v in inp.items():
            k = int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")
            if hasattr(v, "is_linked"): s.t.links.new(v, nd.inputs[k])
            else: nd.inputs[k].default_value = v
        return nd
    def math(s, op, a, b=0.0, clamp=False): return s.n("ShaderNodeMath", dict(operation=op, use_clamp=clamp), i0=a, i1=b).outputs[0]
    def ramp(s, x, a, b, c=0.0, d=1.0): return s.n("ShaderNodeMapRange", dict(interpolation_type="SMOOTHSTEP"), Value=x, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        m = s.n("ShaderNodeMix", dict(data_type="RGBA", blend_type=mode))
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, "is_linked"): s.t.links.new(v, m.inputs[i])
            else: m.inputs[i].default_value = v
        return m.outputs[2]
    def fresnel(s, ior):                                             # 裏面では反射させない（全反射で黒くなるため）
        return s.math("MULTIPLY", s.n("ShaderNodeFresnel", None, IOR=ior).outputs[0], s.math("SUBTRACT", 1.0, s.n("ShaderNodeNewGeometry").outputs["Backfacing"]))
    def out(s, sh): s.t.links.new(sh, s.n("ShaderNodeOutputMaterial").inputs[0])


def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; MATS[name] = m; return NT(m)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)


def paint(name, hexc, metallic=0.0, rough=.42, tile=1.7, lines=1.0, wear=.4, wearc="b9b4aa", decal=.8, shade=.55, dirt=.5, coat=0.0):
    """塗装。縁の影吹き・パネルライン・デカール・縁の塗装はがれ・うす汚れを重ねる"""
    t = _new(name); base = srgb(hexc)
    att = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0])
    ed, rnd, wr = att.outputs
    co = t.n("ShaderNodeTexCoord").outputs["Object"]
    img = bpy.data.images.get("detail.png") or bpy.data.images.load(HERE + "/textures/detail.png")
    img.colorspace_settings.name = "Non-Color"
    jit = t.n("ShaderNodeCombineXYZ", None, X=t.math("MULTIPLY", rnd, 7.3), Y=t.math("MULTIPLY", rnd, 3.1), Z=t.math("MULTIPLY", rnd, 5.7)).outputs[0]
    mp = t.n("ShaderNodeMapping", None, Vector=co, Location=jit, Scale=(1 / tile,) * 3).outputs[0]
    tex = t.n("ShaderNodeTexImage", dict(image=img, projection="BOX", projection_blend=.02), Vector=mp).outputs[0]
    sp = t.n("ShaderNodeSeparateColor", None, Color=tex).outputs
    away = t.ramp(ed, .015, .03)                                     # 縁ぎりぎりには線を引かない
    ink = t.math("MULTIPLY", t.math("MULTIPLY", t.math("MAXIMUM", sp[0], sp[1]), away), lines)
    n1 = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=2.2, Detail=5.0, Roughness=.65).outputs[0]
    n2 = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=17.0, Detail=4.0, Roughness=.7).outputs[0]
    dk = tuple(c * shade for c in base[:3]) + (1,); lt = tuple(min(1, c * 1.18 + .01) for c in base[:3]) + (1,)
    c = t.mix(t.ramp(ed, .0, .2), dk, lt)
    v = t.math("MULTIPLY", t.math("ADD", t.math("MULTIPLY", rnd, .22), .87), t.ramp(n1, .3, .62, 1 - .45 * dirt, 1.0))
    c = t.mix(1.0, c, t.n("ShaderNodeCombineColor", None, Red=v, Green=v, Blue=v).outputs[0], "MULTIPLY")
    c = t.mix(t.math("MULTIPLY", sp[2], decal), c, (.75, .76, .74, 1))
    w = t.math("MULTIPLY", t.math("MULTIPLY", t.ramp(wr, .35, .95), t.ramp(n2, .53, .66)), wear)
    c = t.mix(w, c, srgb(wearc)); c = t.mix(ink, c, tuple(x * .05 for x in base[:3]) + (1,))
    ht = t.math("SUBTRACT", 1.0, ink)
    bump = t.n("ShaderNodeBump", None, Strength=.55, Distance=.012, Height=ht).outputs[0]
    r = t.math("ADD", rough - .08, t.math("MULTIPLY", n1, .16))
    t.out(t.n("ShaderNodeBsdfPrincipled", None, Base_Color=c, Metallic=metallic, Roughness=r, Normal=bump, Coat_Weight=coat, Coat_Roughness=.12).outputs[0])


def metal(name, hexc, rough=.35, metallic=1.0, dirt=.6, tile=0):
    t = _new(name); base = srgb(hexc); co = t.n("ShaderNodeTexCoord").outputs["Object"]
    n = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=5.0, Detail=6.0, Roughness=.7).outputs[0]
    att = t.n("ShaderNodeSeparateColor", None, Color=t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs[0]).outputs
    c = t.mix(t.math("MULTIPLY", t.ramp(n, .62, .35), dirt), base, tuple(x * .18 for x in base[:3]) + (1,))
    c = t.mix(t.math("MULTIPLY", att[2], .35), c, tuple(min(1, x * 1.7 + .08) for x in base[:3]) + (1,))
    t.out(t.n("ShaderNodeBsdfPrincipled", None, Base_Color=c, Metallic=metallic, Roughness=t.math("ADD", rough - .1, t.math("MULTIPLY", n, .25))).outputs[0])


def heat(name):
    """焼けたチタン色（銀 → 金 → 紫 → 青）"""
    t = _new(name); a = t.n("ShaderNodeAttribute", dict(attribute_name="att")).outputs["Alpha"]
    n = t.n("ShaderNodeTexNoise", None, Vector=t.n("ShaderNodeTexCoord").outputs["Object"], Scale=6.0).outputs[0]
    r = t.n("ShaderNodeValToRGB", None, Fac=t.math("ADD", a, t.math("MULTIPLY", t.math("SUBTRACT", n, .5), .16)))
    e = r.color_ramp.elements; cs = [(0, "a9a49c"), (.3, "b08a4a"), (.5, "a8642f"), (.64, "6d3a78"), (.8, "2f4fae"), (1, "3d86c4")]
    e[0].position, e[0].color = 0, srgb(cs[0][1]); e[1].position, e[1].color = 1, srgb(cs[-1][1])
    for p, h in cs[1:-1]: e.new(p).color = srgb(h)
    t.out(t.n("ShaderNodeBsdfPrincipled", None, Base_Color=r.outputs[0], Metallic=1.0, Roughness=.24).outputs[0])


def glow(name, hexc, power=6.0):
    t = _new(name); t.out(t.n("ShaderNodeEmission", None, Color=srgb(hexc), Strength=power).outputs[0])


def glass(name, hexc, clear=.75):
    t = _new(name)
    f = t.fresnel(1.5)
    tr = t.n("ShaderNodeBsdfTransparent", None, Color=srgb(hexc)).outputs[0]
    df = t.n("ShaderNodeBsdfDiffuse", None, Color=srgb(hexc)).outputs[0]
    m = t.n("ShaderNodeMixShader", None, Fac=1 - clear); t.t.links.new(tr, m.inputs[1]); t.t.links.new(df, m.inputs[2])
    g = t.n("ShaderNodeBsdfGlossy", None, Roughness=.05).outputs[0]
    q = t.n("ShaderNodeMixShader", None, Fac=t.math("ADD", f, .04)); t.t.links.new(m.outputs[0], q.inputs[1]); t.t.links.new(g, q.inputs[2])
    t.out(q.outputs[0])


# ------------------------------------------------------------------ 曲面
class Loft:
    """xs の各断面に、上中央 → 横 → 下中央の折れ点 (y,z) を並べた左右対称の胴体。u=x、v=折れ点番号（負で反対側）"""
    def __init__(s, xs, secs, round=.45):
        secs = np.array(secs, float); s.K = secs.shape[1]; s.r = round; s.xs = xs
        s.f = PchipInterpolator(xs, secs, axis=0, extrapolate=True); s.x0, s.x1 = xs[0], xs[-1]
    def __call__(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); sg = np.where(v < 0, -1, 1); a = np.clip(np.abs(v), 0, s.K - 1)
        P = s.f(np.clip(u, s.x0, s.x1)); i = np.clip(a.astype(int), 0, s.K - 2); t = (a - i)[..., None]
        g = lambda k: np.take_along_axis(P, np.broadcast_to(k[..., None, None], P.shape[:-2] + (1, 2)), -2)[..., 0, :]
        p1, p2 = g(i), g(i + 1); lin = p1 + (p2 - p1) * t
        p0 = np.where((i > 0)[..., None], g(np.maximum(i - 1, 0)), p2 * A(-1, 1)); p3 = np.where((i < s.K - 2)[..., None], g(np.minimum(i + 2, s.K - 1)), p1 * A(-1, 1))
        cr = .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
        q = lin * (1 - s.r) + cr * s.r
        return np.stack([u, q[..., 0] * sg, q[..., 1]], -1)
    def core(s, u, v):
        P = s.f(np.clip(u, s.x0, s.x1)); return np.stack([np.asarray(u, float), 0 * np.asarray(u, float), P[..., 1].mean(-1)], -1)


class Fin:
    """ヒレ。le/te = 前縁・後縁の点列 (3D)、u=弦方向 0..1、v=根本 0..先端 1、side=±1 で表裏"""
    def __init__(s, le, te, nrm, th, side=1):
        s.le = PchipInterpolator(np.linspace(0, 1, len(le)), np.array(le, float)); s.te = PchipInterpolator(np.linspace(0, 1, len(te)), np.array(te, float))
        s.n = unit(nrm); s.th = th; s.side = side
    def core(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); v = np.clip(v, 0, 1); a, b = s.le(v), s.te(v); return a + (b - a) * u[..., None]
    def __call__(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); uc = np.clip(u, 0, 1)
        p = np.minimum(uc / .28, 1) ** .6 * np.minimum((1 - uc) / .75, 1) ** .8
        return s.core(u, v) + s.n * (s.side * s.th * (1 - .75 * np.clip(v, 0, 1)) * (p + .06))[..., None]


def normals(S, u, v, e=1e-3):
    n = unit(np.cross(S(u + e, v) - S(u - e, v), S(u, v + e) - S(u, v - e)))
    sg = np.sign((n * (S(u, v) - S.core(u, v))).sum(-1).mean()) or 1
    return n * sg


def offset(Q, d):
    """凸多角形（反時計回り）を内側へ d だけ縮める"""
    e = np.roll(Q, -1, 0) - Q; n = unit(np.stack([-e[:, 1], e[:, 0]], 1)); np_, k = np.roll(n, 1, 0), 0
    m = np_ + n; m = m / np.maximum((m * n).sum(1, keepdims=True), .25)
    return Q + m * d


def edgedist(P, Q):
    e = np.roll(Q, -1, 0) - Q; n = unit(np.stack([-e[:, 1], e[:, 0]], 1))
    return np.min(((P[:, None] - Q[None]) * n[None]).sum(-1), 1)


def ccw(Q): x, y = Q.T; return Q if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else Q[::-1]


def frame(o, z, x=(1, 0, 0)):
    z = unit(np.ravel(z)); x = np.asarray(x, float); x = x - z * x.dot(z)
    if np.linalg.norm(x) < 1e-3: x = np.cross(z, A(0, 1, 0)) if abs(z[1]) < .9 else np.cross(z, A(1, 0, 0))
    x = unit(x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, o; return M


def rot(axis, deg): return np.array(Matrix.Rotation(math.radians(deg), 4, Vector(axis) if not isinstance(axis, str) else axis))
def trans(p): M = np.eye(4); M[:3, 3] = p; return M


# ------------------------------------------------------------------ 剛体パーツ（1 個 = 1 オブジェクト）
class Part:
    def __init__(s, name, origin=(0, 0, 0), parent=None):
        s.name, s.o, s.parent = name, A(*origin), parent; s.V, s.F, s.M, s.T, s.nv, s.mats = [], [], [], [], 0, []; PARTS[name] = s; s.X = None
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, V, F, mat, ed=1.0, rnd=None, wr=0.0, tint=0.0):
        V = np.asarray(V, float); n = len(V)
        if s.X is not None: V = V @ s.X[:3, :3].T + s.X[:3, 3]
        T = np.zeros((n, 4)); T[:, 0], T[:, 1], T[:, 2], T[:, 3] = ed, rng.random() if rnd is None else rnd, wr, tint
        s.V.append(V); s.T.append(T); s.F += [tuple(i + s.nv for i in f) for f in F]; s.M += [s.mi(mat)] * len(F); s.nv += n

    def plate(s, S, poly, mat, t=.05, gap=.012, bev=.016, lift=0.0, seg=.2, both=False, depth=.03):
        """曲面 S の上に、uv の凸多角形 poly の装甲板を貼る。both で左右対称にもう 1 枚"""
        poly = np.array(poly, float)
        if both: s.plate(S, poly * A(1, -1), mat, t, gap, bev, lift, seg, False, depth)
        c = poly.mean(0); e = 1e-2
        su = np.linalg.norm(S(c[0] + e, c[1]) - S(c[0] - e, c[1])) / (2 * e); sv = np.linalg.norm(S(c[0], c[1] + e) - S(c[0], c[1] - e)) / (2 * e)
        ext = np.ptp(poly, 0)                                         # 端をまたぐ平均の縮尺
        a = np.linspace(-.5, .5, 9); L = lambda P: np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        su = max(L(S(c[0] + a * ext[0], np.full(9, c[1]))) / ext[0], su * .2); sv = max(L(S(np.full(9, c[0]), c[1] + a * ext[1])) / ext[1], sv * .2)
        sc = A(su, sv); Q = ccw(poly * sc); C = Q.mean(0); inr = edgedist(C[None], Q)[0]
        gap = min(gap, inr * .2); bev = min(bev, inr * .25); d0 = min(gap + bev + .05, inr * .6); n = len(Q)
        k = [max(1, int(math.ceil(np.linalg.norm(Q[(i + 1) % n] - Q[i]) / seg))) for i in range(n)]
        def ring(P): return np.concatenate([P[i] + (P[(i + 1) % n] - P[i]) * (np.arange(k[i]) / k[i])[:, None] for i in range(n)])
        r0, r1, r2 = ring(offset(Q, gap)), ring(offset(Q, gap + bev)), ring(offset(Q, d0)); nl = max(1, int(inr / seg))
        R = [(r0, -depth, 0.), (r0, t - bev, 1.), (r1, t, 1.), (r2, t, 0.)] + [(C + (r2 - C) * (1 - j / (nl + 1)), t, 0.) for j in range(1, nl + 1)]
        UV = np.concatenate([r[0] for r in R] + [C[None]]); H = np.concatenate([np.full(len(r[0]), r[1]) for r in R] + [[t]]); W = np.concatenate([np.full(len(r[0]), r[2]) for r in R] + [[0.]])
        uv = UV / sc; P = S(uv[:, 0], uv[:, 1]); N = normals(S, uv[:, 0], uv[:, 1]); V = P + N * (H + lift)[:, None]
        m = len(r0); F = [(a * m + i, a * m + (i + 1) % m, (a + 1) * m + (i + 1) % m, (a + 1) * m + i) for a in range(len(R) - 1) for i in range(m)]
        l = (len(R) - 1) * m; F += [(l + i, l + (i + 1) % m, len(UV) - 1) for i in range(m)]
        if np.dot(np.cross(V[F[-1][1]] - V[F[-1][0]], V[F[-1][2]] - V[F[-1][0]]), N[-1]) < 0: F = [f[::-1] for f in F]
        s.add(V, F, mat, np.maximum(edgedist(UV, Q) - gap, 0), wr=W)

    def grid(s, S, us, vs, mat, skew=0.0, stagger=0.0, both=True, skip=(), **k):
        """us × vs の格子状に装甲板を貼る。mat はリスト（v 方向）でも可"""
        for j in range(len(vs) - 1):
            m = mat[j] if isinstance(mat, (list, tuple)) else mat
            if m is None: continue
            o = stagger * (us[1] - us[0]) * (j % 2)
            for i in range(len(us) - 1):
                if (i, j) in skip: continue
                a, b = us[i] + (o if i else 0), us[i + 1] + (o if i < len(us) - 2 else 0)
                s.plate(S, [(a, vs[j]), (b, vs[j]), (b + skew, vs[j + 1]), (a + skew, vs[j + 1])], m, both=both, **k)

    def skin(s, S, u0, u1, v0, v1, mat, nu=24, nv=24, sink=0.0, cap=False):
        U, W = np.meshgrid(np.linspace(u0, u1, nu), np.linspace(v0, v1, nv), indexing="ij"); u, v = U.ravel(), W.ravel()
        V = S(u, v)
        if sink: V = V - normals(S, u, v) * sink
        F = [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)]
        if cap: F += [tuple(range(nv)), tuple((nu - 1) * nv + j for j in range(nv))[::-1]]
        s.add(V, F, mat)

    def prism(s, poly, h, M, mat, bev=.015, taper=1.0, shift=(0, 0)):
        """2D 多角形を押し出した部品（面取り付き）。M はローカル座標"""
        Q = ccw(np.array(poly, float)); C = Q.mean(0); inr = edgedist(C[None], Q)[0]; b = min(bev, inr * .4, h * .4); n = len(Q)
        tp = lambda P, z: np.column_stack([C + (P - C) * (1 + (taper - 1) * z / h) + A(*shift) * z / h, np.full(n, z)])
        e = min(.03, inr * .3, h * .2); I, I2 = offset(Q, b), offset(Q, b + e); b2 = min(b + e, h / 2)
        R = [(I2, 0, 0), (I, 0, 1), (Q, b, 1), (Q, b2, 0), (Q, h - b2, 0), (Q, h - b, 1), (I, h, 1), (I2, h, 0)]; V = np.concatenate([tp(q, z) for q, z, _ in R]); m = len(R)
        F = [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))] + [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m - 1) for i in range(n)]
        s.add(V @ M[:3, :3].T + M[:3, 3], F, mat, .12, wr=np.repeat([w for *_, w in R], n))

    def box(s, c, size, mat, M=None, bev=.02, taper=1.0, shift=(0, 0)):
        x, y, z = A(*size) / 2; B = trans(c) @ (np.eye(4) if M is None else M) @ trans((0, 0, -z))
        s.prism([(-x, -y), (x, -y), (x, y), (-x, y)], 2 * z, B, mat, bev, taper, shift)

    def lathe(s, prof, o, axis, mat, n=20, tint=(0, 0), xd=(1, 0, 0)):
        """(半径, 高さ) の輪郭を軸まわりに回した部品"""
        M = frame(A(*o), axis, xd); a = np.arange(n) / n * 2 * np.pi; pr = np.array(prof, float); m = len(pr)
        V = np.concatenate([np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, z)]) for r, z in pr])
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
        if pr[0][0] > 1e-4: F.append(tuple(range(n))[::-1])
        if pr[-1][0] > 1e-4: F.append(tuple(range((m - 1) * n, m * n)))
        s.add(V @ M[:3, :3].T + M[:3, 3], F, mat, .15, wr=.4, tint=np.repeat(np.linspace(*tint, m), n))

    def cyl(s, p0, p1, r, mat, n=16, r1=None, b=.012, tint=(0, 0)):
        p0, p1 = A(*p0), A(*p1); L = np.linalg.norm(p1 - p0); r1 = r if r1 is None else r1; b = min(b, L * .3, r * .4)
        s.lathe([(r - b, 0), (r, b), (r1, L - b), (max(r1 - b, 1e-4), L)], p0, p1 - p0, mat, n, tint)

    def tube(s, pts, r, mat, n=10, res=6, tint=(0, 0), ribs=0):
        pts = np.array(pts, float); t = np.linspace(0, 1, len(pts)); q = np.linspace(0, 1, (len(pts) - 1) * res + 1 if not ribs else ribs * 4)
        P = PchipInterpolator(t, pts)(q); T = unit(np.gradient(P, axis=0)); x = frame(P[0], T[0])[:3, 0]; V = []; a = np.arange(n) / n * 2 * np.pi
        for i, (p, d) in enumerate(zip(P, T)):
            x = unit(x - d * x.dot(d)); y = np.cross(d, x); R = r[0] + (r[1] - r[0]) * q[i] if isinstance(r, tuple) else r
            if ribs: R *= 1.0 if i % 4 < 2 else .8
            V.append(p + R * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
        m = len(P); F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
        s.add(np.concatenate(V), F + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))], mat, .15, wr=.2, tint=np.repeat(tint[0] + (tint[1] - tint[0]) * q, n))

    def spike(s, p, tip, w, mat, n=5, bend=(0, 0, 0), flat=1.0, xd=(1, 0, 0), k=6):
        """牙・爪・歯"""
        p, tip = A(*p), A(*tip); M = frame(p, tip - p, xd); L = np.linalg.norm(tip - p); a = np.arange(n) / n * 2 * np.pi; V = []
        for i in range(k):
            h = i / k; r = w * (1 - h) ** .8; V.append(np.column_stack([r * np.cos(a), r * flat * np.sin(a), np.full(n, L * h)]) @ M[:3, :3].T + p + A(*bend) * 4 * h * (1 - h))
        V.append(tip[None]); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n)]
        F += [((k - 1) * n + i, (k - 1) * n + (i + 1) % n, k * n) for i in range(n)] + [tuple(range(n))[::-1]]
        s.add(np.concatenate(V), F, mat, .15, wr=.3)

    def ring(s, c, axis, r, w, th, mat, n=28): s.lathe([(r - th, 0), (r, .0), (r, w), (r - th, w), (r - th, 0)][::1], A(*c) - unit(axis) * w / 2, axis, mat, n)

    def knob(s, c, axis, r, L, mat, n=14, cap="gun"):
        """縦溝の入った関節カバー"""
        M = frame(A(*c), axis); a = np.arange(n * 4) / (n * 4) * 2 * np.pi; rr = np.where(np.arange(n * 4) % 4 < 2, r, r * .84)
        s.prism(np.column_stack([rr * np.cos(a), rr * np.sin(a)]), L, M, mat, .01)
        s.lathe([(r * .55, 0), (r * .55, .02), (r * .42, .03), (r * .4, .012)], A(*c) + unit(axis) * L, axis, cap, 16)
        s.box(A(*c) + unit(axis) * (L + .02), (r * .8, r * .16, .02), cap, M=frame((0, 0, 0), axis) @ rot("Z", 35), bev=.004)

    def vent(s, c, nrm, w, h, mat, fin="gun", n=5, up=(0, 0, 1), d=.06):
        """ルーバー付きの吸排気口"""
        M = frame((0, 0, 0), nrm, np.cross(up, nrm)); q = lambda x, y, z: A(*c) + M[:3, :3] @ A(x, y, z); b = min(w, h) * .13
        for sx in (-1, 1): s.box(q(sx * (w - b) / 2, 0, 0), (b, h, d), mat, M, .008)
        for sy in (-1, 1): s.box(q(0, sy * (h - b) / 2, 0), (w, b, d), mat, M, .008)
        s.box(q(0, 0, -d * .45), (w - b, h - b, d * .2), "black", M)
        for i in range(n): s.box(q(0, (h - 2 * b) * ((i + .5) / n - .5), -d * .05), (w - 2 * b, (h - 2 * b) / n * .28, d * .6), fin, M @ rot("X", 35), .004)

    def greeble(s, S, u0, u1, v0, v1, n, mats=("gun",), size=.16, both=True, sink=0.0):
        """内部メカのごちゃごちゃ"""
        for i in range(n):
            u, v = rng.uniform(u0, u1), rng.uniform(v0, v1); m = mats[rng.integers(len(mats))]; k = rng.random(); a = rng.uniform(.4, 1.4, 3) * size
            for sg in ((1, -1) if both else (1,)):
                uu, vv = np.array([u]), np.array([v * sg]); P = S(uu, vv)[0]; N = normals(S, uu, vv)[0]; P = P - N * sink; M = frame((0, 0, 0), N)
                if k < .6: s.box(P + N * a[2] * .2, (a[0] * 1.4, a[1], a[2] * .8), m, M, .01)
                elif k < .85: s.cyl(P - M[:3, 0] * a[0], P + M[:3, 0] * a[0], a[1] * .35, m, 10)
                else: s.lathe([(a[1] * .5, 0), (a[1] * .5, a[2] * .5), (a[1] * .35, a[2] * .5), (a[1] * .3, a[2] * .35)], P, N, m, 14)

    def build(s, coll, origin_shift=(0, 0, 0)):
        V = np.concatenate(s.V) - s.o; me = bpy.data.meshes.new(s.name); me.from_pydata(V.tolist(), [], s.F)
        for m in s.mats: me.materials.append(MATS[m])
        me.polygons.foreach_set("material_index", np.array(s.M, np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(s.F), bool))
        at = me.attributes.new("att", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate(s.T).astype(np.float32).ravel())
        me.update(); me.set_sharp_from_angle(angle=math.radians(32)); s.obj = bpy.data.objects.new(s.name, me); coll.objects.link(s.obj); s.obj.rotation_mode = "QUATERNION"; return s.obj


def grouped(name="MECH"):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    for p in PARTS.values(): p.build(c)
    print(name, "parts", len(PARTS), "faces", sum(len(p.F) for p in PARTS.values())); return c


# ------------------------------------------------------------------ 動き
_last = {}
def key(o, f, W):
    """世界行列をそのままキーにする（クォータニオンの符号は連続にする）"""
    W = Matrix(np.asarray(W).tolist()); q = W.to_quaternion(); p = _last.get(o.name)
    if p is not None and p.dot(q) < 0: q.negate()
    _last[o.name] = q; o.location = W.to_translation(); o.rotation_quaternion = q
    o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)


def pose(f, root, loc):
    """親子関係をたどって各パーツの世界行列を決める。loc[name] = 関節まわりの 4x4 回転"""
    W = {}
    def w(n):
        if n in W: return W[n]
        p = PARTS[n]; b, po = (w(p.parent), PARTS[p.parent].o) if p.parent else (root, A(0, 0, 0))
        W[n] = b @ trans(p.o - po) @ loc.get(n, np.eye(4)); return W[n]
    for n in PARTS: w(n)
    if f is not None:
        for n, p in PARTS.items(): key(p.obj, f, W[n])
    return W


def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ カメラ・照明・背景
def camera(name, lens, dof=None, fstop=4.0):
    c = bpy.data.cameras.new(name); c.lens = lens; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.rotation_mode = "QUATERNION"
    if dof: c.dof.use_dof = True; c.dof.aperture_fstop = fstop
    c.clip_end = 500; return o


def look(o, f, eye, at, roll=0.0, focus=None):
    eye, at = A(*eye), A(*at); M = frame(eye, eye - at, np.cross(A(0, 0, 1), eye - at)) @ rot("Z", roll); key(o, f, M)
    if o.data.dof.use_dof: o.data.dof.focus_distance = focus or float(np.linalg.norm(at - eye)); o.data.dof.keyframe_insert("focus_distance", frame=f)


def area(name, loc, at, size, power, col=(1, 1, 1), coll=None):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size if isinstance(size, tuple) else (size, size); l.energy = power; l.color = col
    o = bpy.data.objects.new(name, l); (coll or bpy.context.scene.collection).objects.link(o); o.matrix_world = Matrix(frame(A(*loc), A(*loc) - A(*at)).tolist()); return o


def mesh_obj(name, V, F, mat, coll=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.materials.append(MATS[mat]); me.polygons.foreach_set("use_smooth", [smooth] * len(F))
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o


def cyclorama(hexc, rough=.55, coll=None, size=60, back=16, spot=None):
    """床から壁までつながったスタジオ背景"""
    t = _new("cyc"); co = t.n("ShaderNodeTexCoord").outputs["Object"]
    n = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=1.3, Detail=8.0, Roughness=.7).outputs[0]; base = srgb(hexc)
    c = t.mix(n, tuple(x * .8 for x in base[:3]) + (1,), tuple(x * 1.15 for x in base[:3]) + (1,))
    fine = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=60.0, Detail=3.0).outputs[0]
    b = t.n("ShaderNodeBump", None, Strength=.06, Distance=.02, Height=fine).outputs[0]
    t.out(t.n("ShaderNodeBsdfPrincipled", None, Base_Color=c, Roughness=t.math("ADD", rough - .1, t.math("MULTIPLY", n, .2)), Normal=b).outputs[0])
    pr = [(-size, 0)] + [(back - 8 + 8 * math.sin(a), 8 - 8 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(back, 40)]
    V = [(x, y, z) for y, z in pr for x in (-size, size)]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)]
    return mesh_obj("cyclorama", V, F, "cyc", coll)


def acrylic(coll, top, base=(0, 0, 0), r=1.9, hexagon=False):
    """透明アクリルの飾り台"""
    if "acryl" not in MATS:
        t = _new("acryl"); f = t.fresnel(1.45)
        m = t.n("ShaderNodeMixShader", None, Fac=t.math("ADD", t.math("MULTIPLY", f, 1.3, True), .045)); t.t.links.new(t.n("ShaderNodeBsdfTransparent", None, Color=(.9, .935, .95, 1)).outputs[0], m.inputs[1]); t.t.links.new(t.n("ShaderNodeBsdfGlossy", None, Roughness=.04).outputs[0], m.inputs[2]); t.out(m.outputs[0])
    p = Part("stand"); b, tp = A(*base) + A(0, 0, .012), A(*top); a = np.arange(8 if hexagon else 64); a = a / len(a) * 2 * np.pi + .2
    p.prism(np.column_stack([np.cos(a), np.sin(a)]) * r, .14, trans(b), "acryl", .03)
    k = b + A(0, 0, .45); p.cyl(b + A(0, 0, .12), k, .11, "acryl"); p.cyl(k, tp, .085, "acryl", 14)
    for q in (k, tp): p.cyl(q - A(0, .17, 0), q + A(0, .17, 0), .17, "acryl", 24); p.cyl(q - A(0, .19, 0), q + A(0, .19, 0), .035, "brass", 6)
    del PARTS["stand"]; return p.build(coll)


def wild(coll, deep="06202c", lit="2f8296", sand="5b7a78", rockc="3d5355", fogd=.045, level=-5.0, flat=0.0, mote="9fd0d8", nm=2600, seed=5, lo=-.25, hi=.75):
    """屋外（海中・荒野）。遠くほど空気や水の色に溶ける地面・岩・漂う粒。flat = 中央を平らにする幅"""
    s = bpy.context.scene; w = bpy.data.worlds.new("sea"); w.use_nodes = True; t = NT(w); d = srgb(deep); l = srgb(lit)
    def water(t):
        z = t.n("ShaderNodeSeparateXYZ", None, Vector=t.n("ShaderNodeTexCoord").outputs["Generated"]).outputs[2] if t.t is w.node_tree else t.n("ShaderNodeVectorMath", dict(operation="DOT_PRODUCT"), i0=t.n("ShaderNodeNewGeometry").outputs["Incoming"], i1=(0, 0, -1)).outputs["Value"]
        return t.mix(t.ramp(z, lo, hi), d, l)
    bg = t.n("ShaderNodeBackground", None, Color=water(t), Strength=1.0); t.t.links.new(bg.outputs[0], t.n("ShaderNodeOutputWorld").inputs[0])
    def foggy(name, base, bump):
        t = _new(name); co = t.n("ShaderNodeTexCoord").outputs["Object"]; n = t.n("ShaderNodeTexNoise", None, Vector=co, Scale=1.4, Detail=9.0, Roughness=.68).outputs[0]
        c = t.mix(t.ramp(n, .3, .7), tuple(x * .45 for x in srgb(base)[:3]) + (1,), srgb(base)); b = t.n("ShaderNodeBump", None, Strength=bump, Distance=.25, Height=n).outputs[0]
        lp = t.n("ShaderNodeLightPath"); fog = t.math("SUBTRACT", 1.0, t.math("EXPONENT", t.math("MULTIPLY", lp.outputs["Ray Length"], -fogd)))
        fog = t.math("MULTIPLY", fog, lp.outputs["Is Camera Ray"])
        k = t.math("SUBTRACT", 1.0, fog); c = t.mix(1.0, c, t.n("ShaderNodeCombineColor", None, Red=k, Green=k, Blue=k).outputs[0], "MULTIPLY")   # 混合でなく加算にしてノイズを防ぐ
        m = t.n("ShaderNodeAddShader"); t.t.links.new(t.n("ShaderNodeBsdfDiffuse", None, Color=c, Normal=b).outputs[0], m.inputs[0]); t.t.links.new(t.n("ShaderNodeEmission", None, Color=water(t), Strength=fog).outputs[0], m.inputs[1]); t.out(m.outputs[0])
    foggy("sand", sand, .7); foggy("rock", rockc, 1.0)
    r = np.random.default_rng(seed); n = 220; X, Y = np.meshgrid(np.linspace(-90, 60, n), np.linspace(-20, 70, n), indexing="ij")
    from scipy.ndimage import gaussian_filter as gf
    Z = gf(r.standard_normal((n, n)), 9) * 16 + gf(r.standard_normal((n, n)), 3) * 1.6 + np.maximum(Y - 14, 0) * .1
    if flat: Z = Z * np.clip((np.abs(Y) - flat) / 5, 0, 1)
    V = np.column_stack([X.ravel(), Y.ravel(), Z.ravel() + level]); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]
    mesh_obj("seabed", V, F, "sand", coll)
    import bmesh
    for i in range(34):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); P = np.array([v.co for v in bm.verts]); o = r.uniform(0, 50, 3)
        from mathutils import noise
        k = np.array([1 + .55 * noise.fractal(Vector(p * 1.1 + o), 1.0, 2.0, 5) for p in P]); F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
        y = r.uniform(7, 40); sc = r.uniform(.8, 3.2) * (1 + y / 25); c = A(r.uniform(-85, 40), y, level + max(y - 14, 0) * .1)
        mesh_obj("rock%d" % i, P * k[:, None] * A(1.2, 1, 1.15) * sc + c, F, "rock", coll)
    glow("mote", mote, .55); q = r.uniform((-70, -9, level + .2), (40, 16, level + 11), (nm, 3)); rad = r.uniform(.004, .015, nm); oc = A([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1])
    fc = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    mesh_obj("motes", (q[:, None] + oc[None] * rad[:, None, None]).reshape(-1, 3), [tuple(6 * i + a for a in f) for i in range(nm) for f in fc], "mote", coll)
    s.world = w; return w


def caustic_light(coll, loc, power, col=(.75, .95, 1), nframes=200, scale=7.0):
    """水面のゆらぎが落とす光の網目（スポットライトに模様を仕込む）"""
    l = bpy.data.lights.new("caustic", "SPOT"); l.energy = power; l.color = col; l.spot_size = math.radians(150); l.shadow_soft_size = .15; l.use_nodes = True
    t = NT(l); sp = t.n("ShaderNodeSeparateXYZ", None, Vector=t.n("ShaderNodeTexCoord").outputs["Normal"]).outputs
    w = t.n("ShaderNodeValue"); w.outputs[0].default_value = 0; w.outputs[0].keyframe_insert("default_value", frame=1); w.outputs[0].default_value = nframes * .02; w.outputs[0].keyframe_insert("default_value", frame=1 + nframes)
    v = t.n("ShaderNodeCombineXYZ", None, X=t.math("DIVIDE", sp[0], sp[2]), Y=t.math("DIVIDE", sp[1], sp[2])).outputs[0]
    ns = t.n("ShaderNodeTexNoise", None, Vector=v, Scale=scale * .8, Detail=2.0); vv = t.n("ShaderNodeVectorMath", dict(operation="ADD"), i0=v, i1=t.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=ns.outputs[1], Scale=.12).outputs[0]).outputs[0]
    vo = t.n("ShaderNodeTexVoronoi", dict(voronoi_dimensions="4D", feature="SMOOTH_F1"), Vector=vv, W=w.outputs[0], Scale=scale, Smoothness=.35).outputs[0]
    st = t.math("ADD", t.math("MULTIPLY", t.math("POWER", vo, 3.0), 9.0), .22)
    em = t.n("ShaderNodeEmission", None, Color=(1, 1, 1, 1), Strength=st); t.t.links.new(em.outputs[0], t.n("ShaderNodeOutputLight").inputs[0])
    o = bpy.data.objects.new("caustic", l); coll.objects.link(o); o.location = loc; return o


def bubbles(coll, emit, n, frames, seed=1, life=60):
    """emit(f) の位置から出て、ゆれながら昇る泡"""
    r = np.random.default_rng(seed); t = _new("bubble"); f = t.fresnel(1.33); m = t.n("ShaderNodeMixShader", None, Fac=t.math("ADD", t.math("MULTIPLY", f, 1.4, True), .06)); t.t.links.new(t.n("ShaderNodeBsdfTransparent").outputs[0], m.inputs[1]); t.t.links.new(t.n("ShaderNodeEmission", None, Color=(.45, .8, .85, 1), Strength=.7).outputs[0], m.inputs[2]); t.out(m.outputs[0])
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); me = bpy.data.meshes.new("bubble"); bm.to_mesh(me); bm.free(); me.materials.append(MATS["bubble"]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for i in range(n):
        o = bpy.data.objects.new("bubble%d" % i, me); coll.objects.link(o); b = int(r.integers(-life + 8, frames)); p = A(*emit(b)) + r.normal(0, .1, 3); rad = r.uniform(.012, .05); v = r.normal(0, .25, 3) + A(.5, 0, 0); ph = r.uniform(0, 6)
        for f in range(b, b + life + 1, 3):
            a = (f - b) / 24; q = p + v * (1 - math.exp(-2 * a)) / 2 + A(.05 * math.sin(6 * a + ph), .05 * math.cos(5 * a + ph), (.5 + 9 * rad) * a); o.location = q; o.scale = (rad * min(1, .15 + a * 3),) * 3; o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        for f, h in ((b - 1, True), (b, False), (b + life, True)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)


def finish(path, cuts, end, samples=16):
    """cuts = [(開始フレーム, カメラ)]"""
    s = bpy.context.scene; s.frame_start, s.frame_end = 1, end
    for f, c in cuts: m = s.timeline_markers.new(c.name, frame=f); m.camera = c
    s.camera = cuts[0][1]; r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = 1920, 1080; c = s.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .06
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "FAST"; c.denoising_input_passes = "RGB_ALBEDO"; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 10; c.transmission_bounces = 2; c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    r.image_settings.file_format = "PNG"; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    b = path + "1"; os.path.exists(b) and os.remove(b)


def studio_world(col=(.05, .055, .065)):
    w = bpy.data.worlds.new("studio"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*col, 1); bpy.context.scene.world = w; return w


def base_metals():
    metal("gun", "5a5752", .38); metal("steel", "a7a5a0", .28, dirt=.4); metal("black", "17171a", .55, .3); metal("brass", "c0893f", .28, dirt=.4); metal("chrome", "d8d8d8", .12, dirt=.1); metal("bronze", "7d6351", .4); metal("copper", "b86a45", .34, dirt=.35)
