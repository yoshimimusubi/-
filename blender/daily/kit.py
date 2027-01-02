"""毎日の機体づくり用の共通キット。前 = -X、上 = +Z。p.sym=True のあいだは左右両側に同じ部品が付く（座標は y > 0 側で書く）"""
import sys, os, math
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(D, "..", "mecha-beasts"))
import bpy, mechlib, military
from mechlib import *
from military import newmat, noise, bsdf, L3

X_, Y_, Z_ = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)


class K(Part):
    sym = False; flip = False; W = None; side = 0  # side = +1 / -1 で +Y 側 / -Y 側だけに付ける
    def add(s, V, F, mat, ed=1.0, rnd=None, wr=0.0, tint=0.0):
        """X = 左右に写す前の変換、W = 機体全体の傾き、flip=True で右側だけ"""
        V = np.asarray(V, float); rnd = rng.random() if rnd is None else rnd
        if s.X is not None: V = V @ s.X[:3, :3].T + s.X[:3, 3]
        X, s.X = s.X, None; w = lambda P: P if s.W is None else P @ s.W[:3, :3].T + s.W[:3, 3]
        if not s.flip and s.side >= 0: Part.add(s, w(V), F, mat, ed, rnd, wr, tint)
        if (s.sym or s.flip) and s.side <= 0: Part.add(s, w(V * A(1, -1, 1)), [f[::-1] for f in F], mat, ed, rnd, wr, tint)
        s.X = X

    # ---- 装甲
    def bolt(s, c, n, r=.026, m="gun"): s.lathe([(r, 0), (r, r * .6), (r * .55, r)], c, n, m, 6)
    def slab(s, poly, y0, th, mat, taper=.86, bolts=1, tilt=0, bev=.03, M=None, shift=(0, 0)):
        """xz 平面の凸多角形を y0 から外側(+Y)へ th だけ押し出した装甲"""
        Q = ccw(np.array([(-x, z) for x, z in poly], float)); B = np.eye(4); B[:3, 0], B[:3, 1], B[:3, 2], B[:3, 3] = -X_, Z_, Y_, (0, y0, 0)
        if tilt: c = np.append(np.array(poly, float).mean(0), 0); c = A(c[0], y0, c[1]); B = trans(c) @ rot("X", tilt) @ trans(-c) @ B
        if M is not None: B = M @ B
        s.prism(Q, th, B, mat, bev, taper, shift)
        if bolts:
            C = Q.mean(0); I = C + (offset(Q, .09) - C) * taper + A(*shift); n = len(I)
            for i in range(n):
                k = max(1, int(np.linalg.norm(I[(i + 1) % n] - I[i]) / .38 * bolts))
                for j in range(k): q = I[i] + (I[(i + 1) % n] - I[i]) * j / k; s.bolt(B[:3, :3] @ A(q[0], q[1], th) + B[:3, 3], B[:3, 2], m=mat)
    def tiles(s, c, nrm, u, nu, nv, su, sv, th, mat, gap=.03, bolts=True):
        """リアクティブアーマー（箱を並べたもの）"""
        M = frame(A(0, 0, 0), nrm, u); c = A(*c)
        for i in range(nu):
            for j in range(nv):
                q = c + M[:3, 0] * (i - (nu - 1) / 2) * su + M[:3, 1] * (j - (nv - 1) / 2) * sv; W = M.copy(); W[:3, 3] = q; a, b = su / 2 - gap / 2, sv / 2 - gap / 2
                s.prism([(-a, -b), (a, -b), (a, b), (-a, b)], th, W, mat, .02, .94)
                if bolts: s.bolt(q + M[:3, 2] * th, M[:3, 2], .028)
    def hull(s, xs, w, top, bot, cuts, mat, sh=.62, ch=.3, rows=None, t=.06, inner="gun", bolts=True, gre=40, cap=True, k=.93, lo=.28, bw=.62, ends=(1, 1)):
        """角ばった胴体。cuts = 装甲の x 方向の切れ目"""
        xs, w, top, bot = [np.array(q, float) for q in (xs, w, top, bot)]
        sec = lambda f: Loft(xs, [[(0, t_), (sh * a, t_), (a, t_ - (t_ - b) * ch), (a * .96, b + (t_ - b) * lo), (a * bw, b), (0, b)] for a, t_, b in zip(w * f, (top + bot) / 2 + (top - bot) / 2 * f, (top + bot) / 2 - (top - bot) / 2 * f)], .0)
        S, I = sec(1), sec(k); y, s.sym = s.sym, False; s.skin(I, xs[0], xs[-1], -5, 5, inner, 3 * len(xs) + 4, 41, cap=cap)
        if gre: s.greeble(I, xs[0], xs[-1], .4, 4.4, gre, ("gun", "black", "steel"), .16)
        for e_, xi, d_ in ((ends[0], 0, -1), (ends[1], -1, 1)):          # 前後のふた
            if not e_ or min(w[xi], top[xi] - bot[xi]) < .1: continue
            q = np.array([S(np.array([xs[xi]]), np.array([v_]))[0][1:] for v_ in (1, 2, 3, 4, -4, -3, -2, -1)]); B = np.eye(4); B[:3, 0], B[:3, 1], B[:3, 2], B[:3, 3] = A(0, d_, 0), Z_, A(d_, 0, 0), (xs[xi] - d_ * .03, 0, 0); s.prism(q * A(d_, 1), .03 + t * .8, B, e_ if isinstance(e_, str) else mat, .02, .9)
        for va, vb, m in rows or [(-1, 1, mat), (1, 2, mat), (2, 3, mat), (3, 4, mat)]:
            if m is None: continue
            s.sym = va >= 0
            for a, b in zip(cuts[:-1], cuts[1:]):
                s.plate(S, [(a, va), (b, va), (b, vb), (a, vb)], m, t, .014, .016, seg=.35)
                if bolts and va >= 0:
                    L = b - a; q = [(a + .09, va + .16), (b - .09, va + .16), (b - .09, vb - .16), (a + .09, vb - .16)] + ([((a + b) / 2, va + .16), ((a + b) / 2, vb - .16)] if L > .8 else []); u = np.array(q); P, N = S(u[:, 0], u[:, 1]), normals(S, u[:, 0], u[:, 1])
                    for p_, n_ in zip(P, N): s.bolt(p_ + n_ * (t - .004), n_, m=m)
        s.sym = y; return S
    def bone(s, a, b, w, d, mat, taper=1.0, bev=.025, xd=(1, 0, 0), t0=0.0, t1=1.0, off=(0, 0, 0)):
        """a→b に沿った角材。w = 前後の幅、d = 左右の厚み"""
        a, b = A(*a), A(*b); p, q = a + (b - a) * t0 + A(*off), a + (b - a) * t1 + A(*off); s.prism([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], np.linalg.norm(q - p), frame(p, q - p, xd), mat, bev, taper)
    def piston(s, a, b, r=.06, k=.55): a, b = A(*a), A(*b); m = a + (b - a) * k; s.cyl(a, m, r, "gun", 12); s.ring(m, unit(b - a), r * 1.15, .05, r * .4, "bronze", 12); s.cyl(m, b, r * .6, "chrome", 10)

    # ---- 脚
    def paw(s, x, y, L=1.0, W=.6, H=.3, mat="p1", toes=4, claw="steel", cl=.22, z=0.0, block=False, yaw=0):
        if yaw: X = s.X; s.X = trans((x, y, 0)) @ rot("Z", yaw) @ trans((-x, -y, 0))
        s.slab([(x + .42 * L, z), (x + .44 * L, z + .5 * H), (x + .16 * L, z + H), (x - .18 * L, z + .85 * H), (x - .3 * L, z + .5 * H), (x - .3 * L, z)], y - W * .42, W * .84, mat, .92, 0)
        s.slab([(x + .2 * L, z + H * .9), (x + .12 * L, z + H * 1.3), (x - .1 * L, z + H * 1.2), (x - .16 * L, z + H * .8)], y - W * .3, W * .6, "gun", .95, 0)
        for i in range(toes):
            yy = y + (i - (toes - 1) / 2) * W * 1.06 / toes; w = W / toes * .84; m = A(x - .22 * L, yy, z + .52 * H); n = A(x - .5 * L, yy, z + .4 * H); e = A(x - .5 * L - cl * L, yy, z + .03)
            s.bone(m, n + A(-.02, 0, 0), .62 * H, w, mat if not block else claw, .95, xd=(0, 0, 1)); s.cyl(n + A(.04, -w * .52, .05 * H), n + A(.04, w * .52, .05 * H), .2 * H, "gun", 10)
            if block: s.bone(n, e + A(0, 0, .12 * H), .6 * H, w * .96, claw, .55, xd=(0, 0, 1))
            else: s.spike(n - A(.02, 0, .02), e, w * .46, claw, 6, (0, 0, .1 * H), xd=(0, 1, 0))
        if yaw: s.X = X
    def leg(s, pts, y, arm, r=.2, d=.34, foot=None, mech="gun", y1=None):
        """関節点 (x,z) を順につなぐ脚。arm = 節ごとの装甲 [(色, 幅) か None]"""
        y1 = y if y1 is None else y1; n = len(pts); P = [A(q[0], y + (y1 - y) * i / (n - 1), q[1]) for i, q in enumerate(pts)]
        for i in range(n - 1):
            a, b = P[i], P[i + 1]; L = np.linalg.norm(b - a); f = 1 - .1 * i
            for o in (-1, 1): s.bone(a, b, r * 1.0 * f, d * .16, mech, .9, off=(0, o * d * .3, 0))
            s.bone(a, b, r * .7 * f, d * .4, "black", .9)
            nx = unit(np.cross(unit(b - a), Y_)); nx = nx if nx[0] < 0 else -nx
            for o in (-1, 1): s.piston(a - nx * r * .95 + A(0, o * d * .24, 0), b - nx * r * .75 + A(0, o * d * .24, 0), r * .27)
            if arm[i]:
                m, w = arm[i][:2]; t0, t1 = arm[i][2:] if len(arm[i]) > 2 else (.2, .88); s.bone(a, b, w, d * 1.12, m, .84, .035, t0=t0, t1=t1, off=nx * (w * .36 + r * .12)); c = a + (b - a) * (t0 + t1) / 2 + nx * (w * .4 + r * .12)
                s.bone(a, b, w * .5, .05, m, .8, .015, t0=t0 + .08, t1=t1 - .1, off=nx * w * .36 + A(0, d * .56, 0))
                for t_ in (t0 + .12, t1 - .14): s.bolt(a + (b - a) * t_ + nx * w * .45 + A(0, d * .58, 0), Y_, .024, m)
        for i, q in enumerate(P):
            R = r * (1.1 - .1 * i); s.cyl(q - A(0, d * .6, 0), q + A(0, d * .6, 0), R, mech, 20); s.ring(q + A(0, d * .55, 0), Y_, R * 1.12, .05, .04, "steel", 20); s.knob(q + A(0, d * .6, 0), Y_, R * .72, .1, mech)
        if foot: k = dict(foot); x, z = pts[-1]; s.paw(x + k.pop("dx", -.12), y1, H=k.pop("H", max(.2, z * .85)), **k)

    # ---- 武装・小物
    def barrel(s, o, d, L, r=.06, m="gun", brake=True, sleeve=0):
        o, d = A(*o), unit(A(*d)); s.cyl(o, o + d * L * .3, r * 1.45, m, 14); s.cyl(o + d * L * .28, o + d * L, r, m, 14)
        if sleeve: s.cyl(o + d * L * .5, o + d * L * .66, r * 1.6, m, 16)
        e = o + d * L; q = r * (1.6 if brake else 1.1); s.lathe([(q, -r * 3.4 if brake else -.05), (q, 0), (q * .62, 0), (q * .55, -.06)], e, d, m, 14); s.lathe([(q * .6, 0), (1e-4, .001)], e - d * .055, d, "black", 12)
        if brake: s.ring(e - d * r * 2, d, q * 1.08, r * .5, r * .4, "black", 14)
    def pod(s, o, d, nu, nv, r=.07, L=.4, m="gun", up=(0, 0, 1), gap=1.15):
        """発射筒の束"""
        o, d = A(*o), unit(A(*d)); u = unit(np.cross(up, d)); v = np.cross(d, u)
        for i in range(nu):
            for j in range(nv):
                q = o + u * (i - (nu - 1) / 2) * 2 * r * gap + v * (j - (nv - 1) / 2) * 2 * r * gap; s.lathe([(r * .9, 0), (r, .02), (r, L), (r * .76, L), (r * .72, L - .08)], q, d, m, 12); s.lathe([(r * .75, 0), (1e-4, .001)], q + d * (L - .07), d, "black", 10)
    def gat(s, o, d, L, r=.13, m="gun"):
        o, d = A(*o), unit(A(*d)); M = frame(o, d); s.lathe([(r * 1.1, -.35), (r * 1.25, -.3), (r * 1.25, 0), (r, .04)], o, d, m, 18)
        for i in range(6): a = i * math.pi / 3; q = o + M[:3, 0] * math.cos(a) * r * .7 + M[:3, 1] * math.sin(a) * r * .7; s.cyl(q, q + d * L, r * .24, m, 8); s.lathe([(r * .15, 0), (1e-4, .001)], q + d * (L + .001), d, "black", 8)
        for t in (.3, .62, .95): s.cyl(o + d * (L * t - .04), o + d * (L * t + .04), r * 1.08, m, 18)
    def missile(s, o, d, L, r=.08, m="p1", fins=True, nose="gun"):
        o, d = A(*o), unit(A(*d)); s.lathe([(1e-3, 0), (r * .5, -r * .7), (r * .9, -r * 2), (r, -r * 3)], o, d, nose, 14); s.lathe([(r * .7, -L), (r, -L + .05), (r, -r * 3)], o, d, m, 14); M = frame(o, d, Z_)
        if fins:
            for i in range(4): a = math.radians(45 + 90 * i); n = M[:3, 0] * math.cos(a) + M[:3, 1] * math.sin(a); s.prism([(0, 0), (.32 * L, 0), (.16 * L, r * 1.8), (0, r * 1.8)], .02, np.vstack([np.column_stack([d, n, np.cross(d, n), o - d * L + n * r * .8]), [0, 0, 0, 1]]), m, .004)
    def ant(s, b, t, r=.016): b, t = A(*b), A(*t); s.lathe([(.07, 0), (.07, .1), (.045, .12), (.045, .24), (.02, .26)], b, t - b, "gun", 10); s.cyl(b, t, r, "steel", 6, r * .6, .002)
    def mg(s, o, d, L=1.1, k=1.0):
        o, d = A(*o), unit(A(*d)); M = frame((0, 0, 0), d); s.box(o, (.13 * k, .13 * k, .5 * k), "gun", M); s.barrel(o + d * .2 * k, d, L, .028 * k); s.cyl(o + d * .25 * k, o + d * (.25 * k + L * .45), .045 * k, "steel", 10); s.box(o + A(0, .15 * k, -.05), (.24 * k, .16 * k, .2 * k), "gun"); s.box(o - d * .3 * k, (.04, .12, .12), "black", M)
    def handle(s, a, b, h, m="gun", r=.022): a, b, h = A(*a), A(*b), A(*h); s.tube([a, a + h, a + h + (b - a) * .08, b + h - (b - a) * .08, b + h, b], r, m, 6, 2)
    def roll(s, a, b, r=.14, m="canvas"):
        a, b = A(*a), A(*b); s.cyl(a, b, r, m, 14, b=.05)
        for t in (.25, .75): s.ring(a + (b - a) * t, unit(b - a), r * 1.06, .06, .03, "black", 14)
    def crate(s, c, z, m="olive"): s.box(c, z, m); c, z = A(*c), A(*z); s.box(c + A(0, 0, z[2] * .25), (z[0] * 1.03, z[1] * 1.03, .03), "gun", bev=.004); [s.box(c + A(o * z[0] * .3, 0, 0), (.05, z[1] * 1.05, z[2] * 1.03), "gun", bev=.004) for o in (-1, 1)]
    def spool(s, c, ax, r=.3, w=.4, m="p1"):
        c, ax = A(*c), unit(A(*ax)); s.cyl(c - ax * w / 2, c + ax * w / 2, r * .72, "steel", 20)
        for i in range(7): s.ring(c + ax * w * (i / 7 - .43), ax, r * .8, w / 9, .06, "steel", 20)
        for o in (-1, 1): s.lathe([(r, -.03), (r, .03), (r * .4, .04), (r * .4, .08)] if o > 0 else [(r * .4, -.08), (r * .4, -.04), (r, -.03), (r, .03)], c + ax * o * w / 2, ax, m, 24)
    def wheel(s, c, ax, r=.32, w=.22): s.lathe([(r * .8, -w / 2), (r, -w * .36), (r, w * .36), (r * .8, w / 2), (r * .62, w * .4), (r * .55, w * .2), (r * .2, w * .25), (r * .2, w * .42)], A(*c), ax, "rubber", 24); s.lathe([(r * .6, w * .3), (r * .54, w * .34), (r * .22, w * .3), (r * .2, w * .5)], A(*c), ax, "gun", 20)
    def dish(s, c, ax, r=.3, m="p1"): s.lathe([(r * .1, -.04), (r * .75, .1 * r), (r, .34 * r), (r * .94, .36 * r), (r * .7, .16 * r), (.02, .04)], A(*c), ax, m, 22); c, ax = A(*c), unit(A(*ax)); s.cyl(c, c + ax * r * .7, .02, "gun", 8); s.lathe([(.05, 0), (.05, .06)], c + ax * r * .7, ax, "gun", 10)
    def lampb(s, c, m="amber"): s.lathe([(.13, 0), (.13, .06), (.1, .07)], c, Z_, "gun", 14); s.lathe([(.1, 0), (.1, .16), (.07, .22), (1e-3, .23)], A(*c) + A(0, 0, .07), Z_, m, 14)
    def vents(s, c, w, h, nrm=(0, 1, 0), n=4, m="p1"): s.vent(c, A(*nrm), w, h, m, "gun", n)
    def cable(s, pts, r=.05, m="gun", ribs=22): s.tube(pts, r, m, 8, 6, ribs=ribs)
    def blade(s, a, b, w, nrm, mat, th=.05, tip=.35, back=.0):
        """羽根・刃。a = 根本、b = 先"""
        a, b = A(*a), A(*b); L = np.linalg.norm(b - a); M = frame(a, nrm, b - a); s.prism([(0, -w * .4), (L * (1 - tip), -w / 2), (L, -w * .5 * back - w * .1), (L * (1 - tip * .55), w * .42), (0, w * .4)], th, M, mat, .012)
    def teeth(s, a, b, n, L, w=.05, m="steel", d=(0, 0, -1), alt=0.0):
        a, b, d = A(*a), A(*b), unit(A(*d))
        for i in range(n): q = a + (b - a) * (i / max(1, n - 1)); s.spike(q - d * .03, q + d * L * (1 - alt * (i % 2)), w, m, 5)
    def canopy(s, xs, w, zt, zb, tint="glassA", fr="p1", ribs=(.5,), sh=.6):
        """半透明の風防と操縦席"""
        xs, w, zt, zb = [np.array(q, float) for q in (xs, w, zt, zb)]; S = Loft(xs, [[(0, t), (sh * a, t - .02), (a, b)] for a, t, b in zip(w, zt, zb)], .12); y, s.sym = s.sym, False; s.skin(S, xs[0], xs[-1], -2, 2, tint, 14, 21)
        u = np.linspace(xs[0], xs[-1], 9)
        for v in (-2, -1, 1, 2): s.tube(S(u, np.full(9, v)), .035 if abs(v) == 2 else .024, fr, 6, 1)
        for t in (0, 1) + tuple(ribs): x = xs[0] + (xs[-1] - xs[0]) * t; s.tube(S(np.full(9, x), np.linspace(-2, 2, 9)), .03, fr, 6, 1)
        L = np.ptp(xs); I = lambda f: [np.interp(xs[0] + L * f, xs, q) for q in (w, zt, zb)] + [xs[0] + L * f]          # 床・計器・席は風防の下縁に沿わせる
        V = [(x, o * a * .8, b - z) for z in (-.01, .06) for x, a, b in zip(xs, w, zb) for o in (-1, 1)]; n = len(xs); F = []
        for i in range(n - 1): j = 2 * i; k = j + 2 * n; F += [(j, j + 1, j + 3, j + 2), (k + 2, k + 3, k + 1, k)]
        s.add(V, F, "black", 0)
        a, t, b, x = I(.62); h = t - b; s.box((x + .06, 0, b + h * .34), (.1, a * .7, h * .6), "bronze", rot("Y", 12)); s.box((x - .06, 0, b + h * .3), (.13, .2, h * .34), "pilot"); s.lathe([(.01, -.08), (.07, -.05), (.08, .02), (.05, .08), (.005, .1)], (x - .07, 0, b + h * .6), Z_, "pilot", 12)
        a, t, b, x = I(.3); h = t - b; s.box((x, 0, b + h * .16), (.12, a * .9, h * .26), "gun"); s.box((x + .065, 0, b + h * .2), (.02, a * .6, h * .12), "screen"); s.sym = y; return S

    # ---- 節のある首・尾・胴
    def chain(s, path, n, W, H, mats, fill=.7, core="gun", top=True, sh=.5, t0=0.0, t1=1.0, up=(0, 0, 1), bolts=True, fn=None):
        """path に沿って装甲の節を並べる。W,H = (根本, 先)。fn(i, M, w, h, L) で節ごとに追加"""
        path = np.array(path, float); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; f = PchipInterpolator(a / a[-1], path); q = np.linspace(t0, t1, n + 1); L = a[-1] * (t1 - t0) / n
        s.tube(f(np.linspace(t0, t1, 4 * n + 1)), (min(W[0], H[0]) * .3, min(W[1], H[1]) * .3), core, 12, 1, ribs=6 * n); y, s.sym = s.sym, False
        for o in (-1, 1):
            Q = f(np.linspace(t0, t1, 4 * n + 1)); T = unit(np.gradient(Q, axis=0)); sd = unit(np.cross(np.broadcast_to(A(*up), T.shape), T)); s.tube(Q + sd * (o * np.linspace(W[0], W[1], len(Q))[:, None] * .34), (.09 * W[0], .09 * W[1]), "bronze", 8, 1)
        for i in range(n):
            tm = (q[i] + q[i + 1]) / 2; c = f(tm); d = unit(f(min(1, tm + .01)) - f(max(0, tm - .01))); sd = unit(np.cross(A(*up), d)); k = i / max(1, n - 1); w, h = [z[0] + (z[1] - z[0]) * k for z in (W, H)]; l = L * fill; M = frame(c - d * l / 2, d, sd); m = mats[i % len(mats)]
            poly = [(-w * sh * .5, h / 2), (-w / 2, h * .22), (-w / 2, -h * .28), (-w * .34, -h / 2), (w * .34, -h / 2), (w / 2, -h * .28), (w / 2, h * .22), (w * sh * .5, h / 2)]
            s.prism(poly, l, M, m, .03, .93); loc = lambda x_, y_, z_: M[:3, :3] @ A(x_, y_, z_) + M[:3, 3]
            if top: s.box(loc(0, h / 2, l * .5), (w * .34, h * .16, l * .62), m, M * A(1, 1, 1, 0) + np.diag([0, 0, 0, 1.]), .02)
            for o in (-1, 1):
                s.box(loc(o * w * .5, -h * .03, l * .5), (w * .08, h * .34, l * .6), m, M * A(1, 1, 1, 0) + np.diag([0, 0, 0, 1.]), .015)
                if bolts: [s.bolt(loc(o * w * .545, z_ * h, l * u_), M[:3, 0] * o, .022, m) for u_ in (.3, .7) for z_ in (-.15, .09)]
            if fn: fn(i, M, w, h, l)
        s.sym = y; return f

    # ---- 足の関節がある鳥の翼
    def wing(s, root, elbow, tip, nrm, n1, n2, wmat, L1=1.3, L2=2.2, back=(1, 0, 0), th=.06, arm=.3, fan=60, w=.3, wmat2=None):
        """腕(root→elbow→tip)と、後ろへ伸びる羽根。n1 = 内側、n2 = 外側（先端は扇形に開く）"""
        r, e, t, bk = A(*root), A(*elbow), A(*tip), unit(A(*back)); nr = unit(A(*nrm)); s.bone(r, e, arm, arm * .62, "p1", .8, .04, xd=back); s.bone(e, t, arm * .85, arm * .5, "p1", .5, .04, xd=back); s.cyl(e - nr * arm * .42, e + nr * arm * .42, arm * .42, "gun", 18); s.cyl(r - nr * arm * .4, r + nr * arm * .4, arm * .46, "gun", 18)
        s.bone(r, e, arm * .5, arm * .7, wmat2 or "p1", .85, t0=.15, t1=.8); s.piston(r + bk * arm * .5, e + bk * arm * .5, .06)
        for i in range(n1): q = r + (e - r) * (i + .4) / n1; s.blade(q - nr * (.03 + .012 * (i % 2)), q + bk * L1 * (1 - .12 * abs(i / n1 - .5)) + (e - r) * .05, w * 1.05, nr, wmat, th)
        for i in range(n1): q = r + (e - r) * (i + .1) / n1 + nr * .07; s.blade(q, q + bk * L1 * .5, w, nr, wmat, th)
        o = unit(t - e); F = lambda a: bk * math.cos(a) + unit(o - bk * o.dot(bk)) * math.sin(a)
        for i in range(n2): k = i / (n2 - 1); a = math.radians(8 + (fan - 8) * k); q = e + (t - e) * (.05 + .9 * k); s.blade(q - nr * (.03 + .014 * (i % 3)), q + F(a) * L2 * (.62 + .38 * k), w * (1.05 - .1 * k), nr, wmat, th, .45)
        for i in range(n2 - 2): k = i / (n2 - 1); a = math.radians(8 + (fan - 8) * k); q = e + (t - e) * (.03 + .85 * k) + nr * .06; s.blade(q, q + F(a) * L2 * .36, w * .95, nr, wmat, th)


    # ---- 追加部品（12/27）
    def pad(s, cx, cz, w, h, y0, th, mat, taper=.84, **k):
        """肩・腿の八角装甲"""
        s.slab([(cx - w / 2, cz + h * .22), (cx - w * .26, cz + h / 2), (cx + w * .28, cz + h / 2), (cx + w / 2, cz + h * .2), (cx + w * .42, cz - h * .32), (cx + w * .08, cz - h / 2), (cx - w * .36, cz - h * .34)], y0, th, mat, taper, **k)
    def foil(s, a, b, ca, cb, mat, th=.14, nrm=(0, 0, 1), f=.25, bev=.03, taper=.97):
        """平たい翼。a→b が翼の向き、ca/cb = 根本と先の幅、f = 前側の割合"""
        a, b = A(*a), A(*b); d = unit(b - a); n = A(*nrm); n = unit(n - d * n.dot(d)); L = np.linalg.norm(b - a); M = frame(a - n * th / 2, n, d); g = 1 if M[0, 1] < 0 else -1
        s.prism([(0, g * ca * f), (L, g * cb * f), (L, -g * cb * (1 - f)), (0, -g * ca * (1 - f))], th, M, mat, bev, taper)
    def auger(s, o, d, L, r, turns=5, mat="steel", core=.55, tip=.12, thick=.12, tooth=0):
        """らせんの刃が付いたドリル"""
        o, d = A(*o), unit(A(*d)); M = frame(o, d); R = lambda h: r * (1 - (1 - tip) * h ** 1.15); s.lathe([(R(0) * core, 0)] + [(R(h) * core, L * h) for h in (.25, .5, .75, .95)] + [(1e-3, L * 1.08)], o, d, mat, 16)
        n = int(turns * 20); h = np.linspace(0, .97, n + 1); a = h * turns * 2 * math.pi; V = []
        for h_, a_ in zip(h, a):
            u = A(math.cos(a_), math.sin(a_), 0); t = thick * r * (.4 + .6 * R(h_) / r); ro = R(h_) * (1 if not tooth or int(a_ / 2 / math.pi * tooth * 2) % 2 else .88)
            for rr, dz in ((R(h_) * core * .8, -t), (ro, -t * .35), (ro, t * .35), (R(h_) * core * .8, t)): V.append(u * rr + A(0, 0, L * h_ + dz))
        F = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(n) for j in range(4)] + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]; V = np.array(V)
        c = np.cross(V[F[41][1]] - V[F[41][0]], V[F[41][2]] - V[F[41][0]]); q = V[list(F[41])].mean(0); q[2] = 0
        if c.dot(q) < 0: F = [f[::-1] for f in F]
        s.add(V @ M[:3, :3].T + o, F, mat, .15, wr=.4)
    def track(s, x0, x1, z0, z1, y, w, mat="gun", n=26):
        """キャタピラ（横から見て小判形）"""
        r = (z1 - z0) / 2; zc = (z0 + z1) / 2; a, b = x0 + r, x1 - r; per = 2 * (b - a) + 2 * math.pi * r
        for i in range(n):
            t = per * i / n
            if t < b - a: q, m = A(a + t, 0, z0), A(0, 0, -1)
            elif t < b - a + math.pi * r: k = (t - (b - a)) / r - math.pi / 2; m = A(math.cos(k), 0, math.sin(k)); q = A(b, 0, zc) + m * r
            elif t < 2 * (b - a) + math.pi * r: q, m = A(b - (t - (b - a) - math.pi * r), 0, z1), A(0, 0, 1)
            else: k = (t - 2 * (b - a) - math.pi * r) / r + math.pi / 2; m = A(math.cos(k), 0, math.sin(k)); q = A(a, 0, zc) + m * r
            s.box(q + A(0, y, 0) - m * .04, (per / n * .88, w, .09), mat, frame((0, 0, 0), m, np.cross(Y_, m)), .015); s.box(q + A(0, y, 0) + m * .02, (per / n * .3, w * .94, .07), mat, frame((0, 0, 0), m, np.cross(Y_, m)), .01)
        for i in range(4): x = a + (b - a) * i / 3; s.cyl((x, y - w * .4, zc), (x, y + w * .46, zc), r * .74, "gun", 20); s.lathe([(r * .4, 0), (r * .4, .05), (r * .2, .07)], (x, y + w * .46, zc), Y_, "p1", 12)

    # ---- 追加部品（12/28）
    legs = (1, 1, 1)  # 虫脚の 横幅・張り出し・太さ の倍率
    def bugleg(s, h, deg, out=1.3, up=.8, down=.7, w=.5, d=.42, mat="p1", mat2=None, L=1.0, toes=3, claw="bone", zf=.34):
        """虫・カニの脚。h = 付け根、deg = 真横(+Y)から後ろへの角度。太ももは黒い機械、すねは装甲"""
        out, down, w = out * s.legs[0], down * s.legs[1], w * s.legs[2]; a = math.radians(deg); e = A(math.sin(a), math.cos(a), 0); q = np.cross(e, Z_); h = A(*h); k = h + e * out + A(0, 0, up); f = k + e * down; f[2] = zf; g = unit(f - k); n = np.cross(q, g); n = n if n.dot(e) > 0 else -n
        s.cyl(h - A(0, 0, .3), h + A(0, 0, .3), .3, "gun", 20); s.bone(h, k, .4, .34, "gun", .85, xd=Z_); s.piston(h + e * .15 + A(0, 0, .34), k - e * .1 + A(0, 0, .24), .1); [s.knob(h + (k - h) * t + q * o * .16, q * o, .13, .06, "steel") for t in (.35, .65) for o in (-1, 1)]
        s.cyl(k - q * d * .72, k + q * d * .72, .3, "gun", 22); [s.knob(k + q * d * .72 * o, q * o, .2, .08, "steel") for o in (-1, 1)]; s.bone(k, f, .26, d * .6, "gun", .9, xd=n); s.piston(k - n * .22 + g * .2, f - n * .2 - g * .15, .08)
        s.bone(k, f, w, d * 1.25, mat, .8, .05, xd=n, t0=-.16, t1=.5, off=n * w * .3); mat2 != "" and s.bone(k, f, w * .8, d * 1.15, mat2 or mat, .72, .05, xd=n, t0=.48, t1=.88, off=n * w * .3); mat2 == "" and (s.piston(k + g * np.linalg.norm(f - k) * .42 + n * .16, f + n * .1, .09), s.ring(k + (f - k) * .7, g, .2, .14, .1, mat, 14)); s.bone(k, f, .1, d * .5, mat, .8, .02, xd=n, t0=.05, t1=.4, off=n * w * .58)
        s.cyl(f - q * d * .6, f + q * d * .6, .2, "gun", 18); M = frame((0, 0, 0), Z_, q); s.box(f - A(0, 0, zf * .55), (d * 1.5, .6 * L, zf * .7), claw, M, .05)
        for i in range(toes): t = (i - (toes - 1) / 2) * .42; v = e * math.cos(t) + q * math.sin(t); b = f - A(0, 0, zf * .5) + v * .2 * L; s.bone(b, b + v * .5 * L - A(0, 0, zf * .22), zf * .7, d * 1.25 / toes, claw, .7, xd=Z_)
        s.bone(f - A(0, 0, zf * .5) - e * .2 * L, f - A(0, 0, zf * .68) - e * .6 * L, zf * .5, d * .8, claw, .7, xd=Z_)
        return f, e
    def shell(s, rings, mat, th=.12, skip=(), gap=.012, bolts=True, ctr=(0, 0, 0)):
        """輪切りの多角形 [(N×2 の点, z)] を下から順につないだ甲羅。skip = 作らない (段, 番号)。mat は色か (段, 番号)→色"""
        n = len(rings[0][0]); O = []; ctr = A(*ctr)
        for j in range(len(rings) - 1):
            (a, z0), (b, z1) = rings[j], rings[j + 1]
            for i in range(n):
                k = (i + 1) % n; P = [np.append(a[i], z0), np.append(a[k], z0), np.append(b[k], z1), np.append(b[i], z1)]; m = np.cross(P[1] - P[0], P[2] - P[0]) + np.cross(P[2] - P[0], P[3] - P[0]); m = unit(m); o = sum(P) / 4; m = m if m @ (o - ctr) > 0 else -m; O.append((j, i, o, m))
                if (j, i) in skip: continue
                u = unit(P[1] - P[0]); u = unit(u - m * u.dot(m)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = u, np.cross(m, u), m, o - m * th * .4; pl = ccw(np.array([((x - o) @ u, (x - o) @ M[:3, 1]) for x in P])); s.prism(offset(pl, gap), th, M, mat if isinstance(mat, str) else mat(j, i), .025)
                if bolts: [s.bolt(M[:3, :3] @ A(x, y, th) + M[:3, 3], m, .035, "p1") for x, y in offset(pl, .13)]
        return O
    def ladder(s, a, b, wd, w=.4, n=6, r=.03, m="gun"):
        a, b, wd = A(*a), A(*b), unit(A(*wd)); [s.cyl(a + wd * o * w / 2, b + wd * o * w / 2, r, m, 7) for o in (-1, 1)]; [s.cyl(a + (b - a) * (i + .5) / n - wd * w / 2, a + (b - a) * (i + .5) / n + wd * w / 2, r * .8, m, 6) for i in range(n)]
    def fan(s, o, ax, r, L=.5, m="p1", n=8, hub="gun"):
        """筒つきプロペラ（筒の前後が開いている）"""
        o, ax = A(*o), unit(A(*ax)); M = frame(o, ax); C = lambda R, z: [o + ax * z + (M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t)) * R for t in np.linspace(0, 2 * math.pi, 25)]
        k = max(2, int(L / .12)); [s.tube(C(r, L * (i / k - .5)), .09, m, 7, 1) for i in range(k + 1)]; s.lathe([(.01, -L * .5), (r * .16, -L * .3), (r * .2, L * .1), (.01, L * .5)], o, ax, hub, 14)
        for i in range(n): t = 2 * math.pi * i / n; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); s.bone(o + e * r * .1, o + e * r * .93, r * .42, .03, "steel", 1.1, .008, xd=unit(np.cross(ax, e) + ax * .6))


    # ---- 追加部品（12/30）
    def turret(s, o, L, W, H, mat="p1", taper=.8, ring=True, hatch=True, nose=.28):
        """角ばった砲塔。o = 底の中心"""
        y, s.sym = s.sym, False; o = A(*o); P = np.array([(-L / 2, -W * nose), (-L / 2, W * nose), (-L * .18, W / 2), (L * .3, W / 2), (L / 2, W * .34), (L / 2, -W * .34), (L * .3, -W / 2), (-L * .18, -W / 2)]); P = ccw(P)
        if ring: s.lathe([(W * .46, 0), (W * .46, .12), (W * .4, .18)], o - A(0, 0, .12), Z_, "gun", 28)
        s.prism(P, H, trans(o), mat, .045, taper)
        for a, b in zip(P, np.roll(P, -1, 0)):
            n = A((b - a)[1], -(b - a)[0], 0); n = unit(n)
            for t in np.linspace(.12, .88, max(2, int(np.linalg.norm(b - a) / .35))):
                for h in (.14, .86): q = (a + (b - a) * t) * (1 - (1 - taper) * h); s.bolt(o + A(q[0], q[1], H * h), n, .026, mat)
        if hatch: h = o + A(L * .12, W * .16, H); s.lathe([(W * .17, 0), (W * .17, .1), (W * .13, .16), (.01, .17)], h, Z_, mat, 18); s.box(o + A(-L * .12, -W * .18, H + .06), (.2, .26, .14), "gun"); s.box(o + A(-L * .12 - .1, -W * .18, H + .07), (.02, .2, .07), "glassA", bev=.004)
        s.sym = y
    def rfoot(s, x, y, R=.65, n=5, H=.42, mat="p1", w=.3, yaw=0, z=0, claw=None):
        """放射状に指が開く平たい足"""
        c = A(x, y, z); s.lathe([(R * .42, H * .35), (R * .42, H * .8), (R * .3, H), (.01, H)], c, Z_, mat, 14)
        for i in range(n):
            a = math.radians(yaw + 180 + 360 * i / n); e = A(math.cos(a), math.sin(a), 0); t = A(-e[1], e[0], 0); s.bone(c + e * R * .22 + A(0, 0, H * .5), c + e * R * .75 + A(0, 0, H * .3), H * .5, w * R / .65, mat, .95, xd=Z_); s.bone(c + e * R * .7 + A(0, 0, H * .3), c + e * R * 1.12 + A(0, 0, H * .16), H * .42, w * R / .65 * 1.05, claw or mat, .8, xd=Z_)
    def sight(s, c, d=(-1, 0, 0), w=.4, h=.34, L=.45, n=2, mat="p1", lens="glassA"):
        c, d = A(*c), unit(A(*d)); M = frame((0, 0, 0), d, Z_); u = M[:3, 1]; s.box(c, (h, w, L), mat, M, .03); r = min(h * .34, w / n * .36)
        for i in range(n): q = c + d * L / 2 + u * (i - (n - 1) / 2) * w / n * .9; s.lathe([(r * 1.2, -.02), (r * 1.2, .05), (r * .95, .05), (r * .9, .02)], q, d, "gun", 16); s.lathe([(r * .92, .02), (.01, .035)], q, d, lens, 14)
        s.box(c + d * L * .5 + A(0, 0, h * .54), (.05, w * 1.04, L * .3), mat, M, .01)
    def jerry(s, c, M=None, m="olive"): s.box(c, (.36, .17, .5), m, M, .05); s.box(A(*c) + A(0, .09, 0), (.3, .02, .05), m, rot("Y", 55), .004); s.box(A(*c) + A(0, .09, 0), (.3, .02, .05), m, rot("Y", -55), .004); s.handle(A(*c) + A(-.12, 0, .24), A(*c) + A(.12, 0, .24), (0, 0, .07), m, .02)
    def basket(s, c, z, m="p1", r=.03, nx=5, ny=3):
        """手すりのついた荷台"""
        c, z = A(*c), A(*z) / 2; q = [c + z * A(a, b, 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for h in (-1, 0, 1): s.tube([k + A(0, 0, z[2] * h) for k in q + [q[0]]], r, m, 6, 1)
        for a, b, n in ((0, 1, nx), (1, 2, ny), (2, 3, nx), (3, 0, ny)):
            for t in np.linspace(0, 1, n, endpoint=False): k = q[a] + (q[b] - q[a]) * t; s.cyl(k - A(0, 0, z[2]), k + A(0, 0, z[2]), r * .8, m, 6)
        s.box(c - A(0, 0, z[2]), (z[0] * 2, z[1] * 2, .05), m)
    def rope(s, x0, x1, z, y, h=.2, tilt=0.0, r=.04, m="steel"):
        """側面に掛けたワイヤーロープ（輪）"""
        L = (x1 - x0) / 2; c = A((x0 + x1) / 2, y, z)
        for k in (1, .78): s.tube([c + A(L * k * math.cos(t), 0, h * k * math.sin(t) * (1 + .25 * math.cos(t))) + A(0, -math.sin(t) * h * k * tilt, 0) for t in np.linspace(0, 6.2, 18)], r, m, 7, 2)
        for o in (-.55, .55): s.box(c + A(L * o, .01, 0), (.07, .12, h * 2.3), "p1", None, .01)
    def exhaust(s, a, b, r=.17, up=(0, 0, .35), m="bronze"):
        """穴あきカバーの排気管"""
        a, b = A(*a), A(*b); d = unit(b - a); L = np.linalg.norm(b - a); s.lathe([(r * .5, -.12), (r * .55, 0), (r, .05), (r, L - .05), (r * .55, L), (r * .5, L + .06)], a, d, m, 18); M = frame(a, d)
        for i in range(int(L / .13)):
            for j in range(10): t = (j + .5 * (i % 2)) * math.pi / 5; n = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); s.lathe([(.035, 0), (.03, .012), (.001, .012)], a + d * (.1 + .13 * i) + n * r, n, "black", 6)
        s.tube([b, b + d * r * .8, b + d * r * 1.3 + A(*up) * .5, b + d * r * 1.6 + A(*up)], r * .5, "copper", 10, 5)
    def shovel(s, a, b, n=(0, 1, 0)): a, b = A(*a), A(*b); d = unit(b - a); s.cyl(a, b, .03, "wood", 8); s.bone(b - d * .04, b + d * .34, .24, .03, "steel", .55, xd=np.cross(n, d)); s.bone(a - d * .02, a + d * .05, .2, .05, "wood", 1, xd=np.cross(n, d))
    def dozer(s, x, z0, z1, hw, mat="p1", yaw=10, teeth=4, X=None):
        """曲がった排土板（前へ掘る歯つき）"""
        X0, y0 = s.X, s.sym; s.sym = True; s.X = (X if X is not None else np.eye(4)) @ trans((x, 0, 0)) @ rot("Z", yaw); h = z1 - z0; pr = [(0, -.2), (.22, 0), (.5, .08), (.78, .02), (1, -.16)]
        for (t0, a), (t1, b) in zip(pr[:-1], pr[1:]): s.bone((a, hw / 2, z0 + h * t0 - .01), (b, hw / 2, z0 + h * t1 + .01), .09, hw, mat, 1, .015)
        for i in range(teeth): y = hw * (i + .5) / teeth; s.bone((-.14, y, z0 + .12), (-.42, y, z0 - .1), .11, hw / teeth * .42, "gun", .7); s.box((.13, y, z0 + h * .5), (.1, .07, h * .8), mat)
        s.slab([(-.32, z0 + .02), (-.26, z1), (.12, z1 - .05), (.16, z0 + .25), (.02, z0)], hw - .02, .07, mat, .97, 0)
        for i in range(5): y = hw * (i + .5) / 5; s.box((-.16, y, z1 + .05), (.06, .05, .14), mat)
        s.box((-.16, hw / 2, z1 + .12), (.08, hw, .06), mat); s.X, s.sym = X0, y0
    def drum(s, c, ax, r, w, rows=3, n=16, mat="gun", tooth="steel", th=.16):
        """歯の並んだローラー"""
        c, ax = A(*c), unit(A(*ax)); s.cyl(c - ax * w / 2, c + ax * w / 2, r * .84, mat, 24); M = frame(c, ax); s.cyl(c - ax * w * .56, c + ax * w * .56, r * .3, "gun", 14)
        for j in range(rows):
            for i in range(n): t = 2 * math.pi * (i + .5 * (j % 2)) / n; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); g = -M[:3, 0] * math.sin(t) + M[:3, 1] * math.cos(t); q = c + ax * w * ((j + .5) / rows - .5); s.bone(q + e * r * .78, q + e * (r + th) + g * th * .5, 2.6 * r / n * 1.1, w / rows * .74, tooth, .5, .015, xd=g)
    def arch(s, st, mat="p1", n=8, th=.1, a0=-12, gap=.012, bolts=True, skip=()):
        """x 方向に並べた丸い断面 [(x, 半幅, 上, 下)] をつなぐ、かまぼこ形の装甲"""
        an = np.radians(np.linspace(a0, 180 - a0, n + 1)); R = [(np.stack([w * np.cos(an), zb + (zt - zb) * np.sin(an)], 1), x) for x, w, zt, zb in st]; X0, y0 = s.X, s.sym; s.sym = False; T = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); s.X = T if X0 is None else X0 @ T
        s.shell(R, mat, th, [(j, n) for j in range(len(st) - 1)] + list(skip), gap, bolts, (0, np.mean([(q[2] * .35 + q[3] * .65) for q in st]), np.mean([q[0] for q in st]))); s.X, s.sym = X0, y0

    # ---- 追加部品（12/29・虫）
    def limb(s, pts, w=.3, d=.26, mats=("p1",), claw="steel", r=.15, mech="gun", cl=.35, nc=2):
        """3D の点をつなぐ腕・脚。mats = 節ごとの装甲の色（None はなし）"""
        P = [A(*q) for q in pts]; q = np.cross(P[1] - P[0], P[2] - P[1]) if len(P) > 2 else np.cross(P[1] - P[0], Z_); q = unit(q) if np.linalg.norm(q) > 1e-3 else Y_
        for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
            f = 1 - .13 * i; n = unit(np.cross(q, b - a)); n = n if n[2] > -.2 else -n; m = mats[i % len(mats)]; s.bone(a, b, w * .55 * f, d * .6 * f, mech, .85, xd=n)
            if m: s.bone(a, b, w * f, d * f, m, .78, .03, xd=n, t0=.12, t1=.86, off=n * w * .22 * f)
            s.piston(a - n * w * .3 * f, b - n * w * .26 * f, r * .32); s.cyl(a - q * d * .7 * f, a + q * d * .7 * f, r * (1.1 - .1 * i), mech, 16); s.knob(a + q * d * .7 * f, q, r * .7, .05, "steel")
        if claw:
            e = P[-1]; u = unit(e - P[-2]); s.cyl(e - q * d * .4, e + q * d * .4, r * .7, mech, 14); v = np.cross(q, u)
            for j in range(nc): o = (j - (nc - 1) / 2) * 1.0; s.bone(e + q * o * d * .5, e + u * cl * .55 + q * o * d * 1.1 + v * .04, r * 1.1, r * .8, claw, .85, xd=v); s.spike(e + u * cl * .5 + q * o * d * 1.1 + v * .04, e + u * cl * 1.15 + q * o * d * .8, r * .5, claw, 6)
        return q
    def truss(s, a, b, w, h, n, mat="p1", r=.05, w1=None, h1=None):
        """四角い鉄骨"""
        a, b = A(*a), A(*b); d = unit(b - a); sd = unit(np.cross(Z_, d)); up = np.cross(d, sd); w1, h1 = w1 or w, h1 or h; C = lambda t, i: a + (b - a) * t + sd * (w + (w1 - w) * t) / 2 * (1, 1, -1, -1)[i] + up * (h + (h1 - h) * t) / 2 * (1, -1, -1, 1)[i]
        for i in range(4): s.bone(C(0, i), C(1, i), r * 2.2, r * 2.2, mat, 1, .01, xd=up)
        for j in range(n + 1): [s.cyl(C(j / n, i), C(j / n, (i + 1) % 4), r * .8, mat, 7) for i in range(4)]
        for j in range(n): [s.cyl(C((j + (i + j) % 2) / n, i), C((j + 1 - (i + j) % 2) / n, (i + 1) % 4), r * .8, mat, 7) for i in range(4)]
    def tleg(s, h, k, f, w=.4, mat="p1", d=.2, foot=True, mech="gun"):
        """肉抜きした鉄骨の長い脚。h=付け根 k=ひざ f=足首"""
        h, k, f = A(*h), A(*k), A(*f); e = unit((f - h) * A(1, 1, 0)); q = np.cross(e, Z_)
        for a, b, ww, wm in ((h, k, w * .8, mat), (k, f, w, mat)):
            u = unit(b - a); n = np.cross(q, u); n = n if n @ (Z_ + e) > 0 else -n; L = np.linalg.norm(b - a); m = max(3, int(L / .55)); W = lambda t: ww * (1 - .35 * t) / 2
            for o in (-1, 1): s.bone(a + n * W(0) * o, b + n * W(1) * o, .1, d, wm, .9, .012, xd=n)
            for j in range(m): g = 1 if j % 2 else -1; t0, t1 = j / m, (j + 1) / m; s.bone(a + (b - a) * t0 + n * W(t0) * g, a + (b - a) * t1 - n * W(t1) * g, .08, d * .8, wm, 1, .01, xd=n)
            s.bone(a, b, ww * .2, d * .3, mech, .9, xd=n); s.bone(a, b, ww * 1.15, d * 1.15, wm, .9, .03, xd=n, t0=-.03, t1=.16); s.bone(b, a, ww * .85, d * 1.15, wm, .9, .03, xd=n, t0=-.03, t1=.13)
        for c, r in ((h, .2), (k, .22), (f, .13)): s.cyl(c - q * d, c + q * d, r, mech, 20); [s.knob(c + q * d * o, q * o, r * .7, .05, "steel") for o in (-1, 1)]
        n = unit(f - k); s.bone(k + n * .1 + e * .1, k - n * .45 + e * .16, .3, d * 1.1, mat, .6, .03, xd=e); s.piston(k + (h - k) * .3 - A(0, 0, .22), k + (f - k) * .22 - e * .2, .06)
        if foot:
            g = A(f[0], f[1], .1); s.bone(f, g + e * .1, .16, .16, mech, .9)
            for o in (-.5, .5): v = e * math.cos(o) + q * math.sin(o); s.bone(g + v * .1 + A(0, 0, .06), g + v * .7 - A(0, 0, .02), .15, .15, "bone", .6, xd=Z_)
            s.bone(g + A(0, 0, .05), g - e * .4 - A(0, 0, .02), .13, .14, "bone", .7, xd=Z_)
    def jaw(s, a, b, w, nrm, mat="steel", th=.12, n=5, side=1, back="p1"):
        """歯のついたはさみの片刃。side = 歯の向き"""
        a, b = A(*a), A(*b); L = np.linalg.norm(b - a); M = frame(a - unit(A(*nrm)) * th / 2, nrm, b - a); g = side; Q = lambda P, t, m, bv=.012: s.prism([(x * L, y * g * w) for x, y in P], t, M @ trans((0, 0, (th - t) / 2)), m, bv, .96)
        Q([(-.05, -.3), (0, .4), (.72, .16), (.79, -.3), (.6, -.5), (.12, -.5)], th, mat); Q([(.68, -.44), (.92, -.14), (1.03, .55), (.68, .17)], th * .9, mat)
        for i in range(n): x0, x1 = .12 + .56 * i / n, .12 + .56 * (i + 1) / n; Q([(x0, .1), (x1, .1), (x1 - .01, .56)], th * .8, mat, .006)
        if back: s.prism([(L * .02, -g * w * .42), (L * .55, -g * w * .38), (L * .5, 0), (L * .02, g * w * .2)], th * 1.5, M @ trans((0, 0, -th * .25)), back, .012)
        s.cyl(a - unit(A(*nrm)) * th * 1.1, a + unit(A(*nrm)) * th * 1.1, w * .34, "gun", 18); s.knob(a + unit(A(*nrm)) * th * 1.1, nrm, w * .22, .05, "steel")
    # ---- 追加部品（12/29・海）
    def quad(s, P, th, mat, out=None, gap=.008, bev=.012):
        """4 点を張る板。out = 外側の目安の点か向き"""
        q = [A(*x) for x in P]; m = np.cross(q[2] - q[0], q[3] - q[1])
        if np.linalg.norm(m) < 1e-6: return None, None
        m = unit(m); o = sum(q) / 4; m = m if out is None or m @ A(*out) > 0 else -m; u = q[1] - q[0]; u = u if np.linalg.norm(u) > 1e-4 else q[2] - q[3]; u = unit(u - m * u.dot(m)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = u, np.cross(m, u), m, o - m * th
        Q = ccw(np.array([((x - o) @ u, (x - o) @ M[:3, 1]) for x in q])); ar = lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))) / 2; w = 2 * ar(Q) / max(np.linalg.norm(Q - np.roll(Q, -1, 0), axis=1).sum(), 1e-6)  # w = 細さの目安
        if w < 2.5 * gap + bev: gap, bev = 0, 0
        s.prism(offset(Q, gap) if gap else Q, th, M, mat, bev); return o, m
    def rings(s, C, mat, th=.08, skip=(), k=.93, inner="gun", caps=True, bolts=True, mf=None, mir=False):
        """輪（N 点）を順につないだ船体。内側に暗い芯を入れる。mf(段, 番号)→色"""
        n = len(C[0]); y, s.sym = s.sym, s.sym and mir; c = [r.mean(0) for r in C]; V = [tuple(m + (q - m) * k) for r, m in zip(C, c) for q in r]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(C) - 1) for i in range(n)]
        if caps: F += [tuple(range(n))[::-1], tuple(range((len(C) - 1) * n, len(C) * n))]
        s.add(V, F, inner)
        for j in range(len(C) - 1):
            for i in range(n):
                if (j, i) in skip: continue
                P = [C[j][i], C[j][(i + 1) % n], C[j + 1][(i + 1) % n], C[j + 1][i]]; o = sum(P) / 4; o, m = s.quad(P, th, mf(j, i) if mf else mat, o - (c[j] + c[j + 1]) / 2)
                if bolts and o is not None and np.linalg.norm(P[1] - P[0]) > .3: [s.bolt(o + (P[a] - o) * .82, m, .022, mat) for a in (0, 2)]
        s.sym = y
    def fish(s, st, mat="p1", n=12, p=.9, th=.08, skip=(), k=.93, **kw):
        """丸い船体。st = [(x, 半幅, 上, 下[, 一番太い高さ])]。番号は +Y 側の真ん中(0)から上へ回る"""
        C = []
        for q in st:
            x, w, zt, zb = q[:4]; zc = q[4] if len(q) > 4 else (zt + zb) / 2; a = (np.arange(n) - .5) * 2 * np.pi / n; g = lambda v: np.sign(v) * np.abs(v) ** p; C.append(np.array([(x, w * g(math.cos(t)), zc + ((zt - zc) if math.sin(t) > 0 else (zc - zb)) * g(math.sin(t))) for t in a]))
        s.rings(C, mat, th, skip, k, **kw)
    def duct(s, o, ax, r, L=.7, m="p1", n=7, hub="gun", fins=0, bl="gun"):
        """なめらかな筒に入ったプロペラ"""
        o, ax = A(*o), unit(A(*ax)); M = frame(o, ax); s.lathe([(r * .88, -L / 2), (r * .97, -L / 2 - .02), (r * 1.04, -L * .3), (r * 1.03, L * .2), (r * .92, L / 2), (r * .84, L / 2), (r * .87, 0), (r * .88, -L / 2)], o, ax, m, 30); s.ring(o + ax * L * .22, ax, r * 1.04, .05, .03, "gun", 30); s.lathe([(.01, -L * .75), (r * .15, -L * .55), (r * .22, -L * .1), (r * .2, L * .3), (.01, L * .6)], o, ax, hub, 16)
        for i in range(n): t = 2 * math.pi * i / n; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); s.bone(o + e * r * .12, o + e * r * .86, r * .34, .03, bl, 1.15, .008, xd=unit(np.cross(ax, e) + ax * .7))
        for i in range(fins): t = 2 * math.pi * (i + .5) / fins; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); s.foil(o + e * r - ax * L * .1, o + e * r * 1.45 + ax * L * .4, L * .7, L * .35, m, .06, np.cross(ax, e))
    def guts(s, x0, x1, z0, z1, y, n=4, d=.12):
        """開いた所に見える配管"""
        for i in range(n):
            z = z0 + (z1 - z0) * (i + .5) / n; r = (z1 - z0) / n * .36; m = ("gun", "copper", "steel", "bronze")[i % 4]; s.cyl((x0, y, z), (x1, y, z), r, m, 10); s.ring((x0 + (x1 - x0) * (.3 + .13 * (i % 3)), y, z), X_, r * 1.3, .1, .04, "gun", 12)
        s.tube([(x0 + .1, y + d * .6, z1), (x0 + (x1 - x0) * .4, y + d, (z0 + z1) / 2), (x0 + (x1 - x0) * .5, y + d * .6, z0)], .035, "copper", 7, 5)
    def eye(s, c, d, r=.2, m="p1", lens="glassA"):
        s.lathe([(r * .75, -r * .8), (r * 1.15, 0), (r * 1.1, r * .35), (r * .8, r * .4), (r * .75, r * .1), (.01, r * .1)], c, d, m, 20); s.lathe([(r * .74, r * .12), (r * .5, r * .32), (.01, r * .4)], c, d, lens, 16)
    def webfin(s, a0, a1, b0, b1, n, mat="p1", out=(0, 1, 0), th=.05, r=.04, over=.08):
        """骨と膜のひれ。a0→a1 = 付け根、b0→b1 = 先"""
        a0, a1, b0, b1 = [A(*q) for q in (a0, a1, b0, b1)]; R = [(a0 + (a1 - a0) * i / n, b0 + (b1 - b0) * i / n) for i in range(n + 1)]
        for i, (a, b) in enumerate(R):
            s.bone(a, b + (b - a) * over, r * 3, r * 3, "p1" if i else mat, .5, .01, xd=np.cross(out, b - a))
            if i < n: a2, b2 = R[i + 1]; s.quad([a, b, (b + b2) / 2 - ((b + b2) / 2 - (a + a2) / 2) * .07, a2 if 0 else a2], th, mat, out, 0); s.quad([a2, (b + b2) / 2 - ((b + b2) / 2 - (a + a2) / 2) * .07, b2, a2 + (b2 - a2) * .01], th, mat, out, 0)
    def lobe(s, h, e, w, nrm, bk=(1, 0, 0), jet=True, m="p1"):
        """関節つきのひれ（先に小さな噴射口）"""
        h, e = A(*h), A(*e); d = unit(e - h); L = np.linalg.norm(e - h); nr = unit(A(*nrm)); nr = unit(nr - d * nr.dot(d)); b = np.cross(nr, d); b = b if b @ A(*bk) > 0 else -b; s.cyl(h - nr * w * .34, h + nr * w * .34, w * .3, "gun", 20); s.knob(h + nr * w * .34, nr, w * .2, .06, "p1"); s.bone(h, h + d * L * .35, w * .5, w * .4, m, .9, .04, xd=b); a = h + d * L * .28
        M = frame(a - nr * w * .13, nr, d); g = 1 if M[:3, 1] @ b > 0 else -1; q = L * .72; s.prism([(0, -g * w * .3), (q * .6, -g * w * .42), (q, -g * w * .1), (q * .97, g * w * .12), (q * .7, g * w * .75), (q * .3, g * w * .72), (0, g * w * .35)], w * .26, M, m, .05, .9)
        for i in range(4): t = .32 + .12 * i; o = a + d * q * t + b * w * .2 + nr * w * .14; s.cyl(o, o + b * w * .55, .025, "gun", 6)
        if jet: o = a + d * q * .62 + b * w * .12 + nr * w * .1; s.lathe([(.01, -w * .7), (w * .14, -w * .3), (w * .17, w * .2), (w * .13, w * .25), (w * .19, w * .6), (w * .14, w * .6), (.01, w * .3)], o, d, m, 16)
    def bone_arc(s, C, r, n, w, mat, ax=(0, 1, 0)): [s.tube([A(*C) + A(r * math.cos(t), 0, r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n)], w, mat, 8, 2)]

    def iwing(s, a, b, c, nrm, bk=(1, 0, 0), mat="wing", vein="gun", th=.025, r=.03, tint=None):
        """虫の薄い羽。a=根本 b=先 c=幅"""
        a, b = A(*a), A(*b); L = np.linalg.norm(b - a); u = (b - a) / L; nrm = A(*nrm); M = frame(a, nrm - u * u.dot(nrm), u); g = 1 if M[:3, 1] @ A(*bk) > 0 else -1; Q = lambda x, y: M[:3, :3] @ A(x * L, y * c * g, 0) + a; O = [(0, 0), (.3, -.05), (.6, -.06), (.88, .02), (.98, .16), (1, .3), (.93, .52), (.78, .8), (.6, .97), (.42, .96), (.22, .66), (.05, .16)]
        s.prism([(x * L, y * c * g) for x, y in O], th, M @ trans((0, 0, -th / 2)), mat, 0); s.tube([Q(*q) for q in O[:5]], (r * 2.4, r * 1.2), vein, 8, 4); s.tube([Q(*q) for q in O[4:] + O[:1]], r * .8, vein, 6, 4)
        J = [(.2, .06), (.36, .25), (.52, .34), (.68, .34), (.84, .3)]; s.tube([Q(0, 0)] + [Q(*q) for q in J] + [Q(1, .3)], r * .8, vein, 6, 3)
        K = [(.3, .52), (.46, .64), (.62, .66), (.78, .56), (.9, .46)]; s.tube([Q(.05, .1)] + [Q(*q) for q in K], r * .7, vein, 6, 3)
        for i, q in enumerate(J): s.cyl(Q(*q), Q(q[0] + .03, -.04), r * .6, vein, 6); s.cyl(Q(*q), Q(*K[i]), r * .6, vein, 6); s.cyl(Q(*K[i]), Q(*O[9 - i] if i < 4 else O[6]), r * .6, vein, 6)
    def bands(s, st, mat=("p1",), th=.12, n=8, a0=4, over=.12, lip=True, skirt=0):
        """1 帯ごとに重なる甲羅。st = [(x, 半幅, 上, 下)]"""
        for i, (a, b) in enumerate(zip(st[:-1], st[1:])):
            k = 1.0; g = lambda q, e: (q[0], q[1] + e, q[2] + e, q[3]); s.arch([g(a, over), g(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .02, (a[2] + b[2]) / 2 + .02, (a[3] + b[3]) / 2), over * .6), (b[0] + .06,) + g(b, 0)[1:]], mat[i % len(mat)], n, th, a0)
            if lip: x, w, zt, zb = g(a, over); y, s.sym = s.sym, False; s.tube([(x, (w + th * .3) * math.cos(t), zb + (zt - zb + th * .3) * math.sin(t)) for t in np.radians(np.linspace(a0 - 2, 182 - a0, 15))], th * .42, mat[i % len(mat)], 7, 2); s.sym = y
            if skirt: y, s.sym = s.sym, True; x0, x1 = a[0] + .02, b[0] + .1; w = (a[1] + b[1]) / 2 + over; zb = (a[3] + b[3]) / 2 + .1; s.prism([(x0, 0), (x1, 0), (x1 - .06, skirt), (x0 + .12, skirt)], .1, frame((0, w - .05, zb + .05), (0, .75, .66), X_) if frame((0, 0, 0), (0, .75, .66), X_)[1, 1] < 0 or frame((0, 0, 0), (0, .75, .66), X_)[2, 1] < 0 else np.array([[1, 0, 0, 0], [0, .66, .75, w - .05], [0, -.75, .66, zb + .05], [0, 0, 0, 1.]]), mat[i % len(mat)], .03); s.sym = y
    def tank(s, a, b, r, mat="p1", rings=((.2, "haz"), (.8, "haz"))):
        """両端の丸いタンク"""
        a, b = A(*a), A(*b); d = unit(b - a); L = np.linalg.norm(b - a); s.lathe([(.01, 0), (r * .5, r * .1), (r * .85, r * .32), (r, r * .62), (r, L - r * .62), (r * .85, L - r * .32), (r * .5, L - r * .1), (.01, L)], a, d, mat, 32)
        for t, m in rings: s.ring(a + (b - a) * t, d, r * 1.03, r * .42, .05, m, 32); [s.ring(a + (b - a) * t + d * o * r * .22, d, r * 1.05, .05, .06, mat, 32) for o in (-1, 1)]

    # ---- 追加部品（12/29・空）
    def aero(s, a, b, ca, cb, th, mat="p1", n=4, nrm=(0, 0, 1), bk=(1, 0, 0), k=.5, bolts=False, mf=None):
        """厚みのある飛行機の翼。a, b = 根本と先の前縁、ca/cb = 前後の幅、k = 先の厚みの割合"""
        a, b, bk = A(*a), A(*b), unit(A(*bk)); u = unit(b - a); nr = A(*nrm); nr = unit(nr - u * u.dot(nr)); nr = unit(nr - bk * bk.dot(nr)); S = [(0, 0), (.05, .32), (.28, .5), (.68, .3), (1, .05), (1, -.05), (.65, -.2), (.25, -.34), (.05, -.22)]; C = []
        for i in range(n + 1): t = i / n; o = a + (b - a) * t; c = ca + (cb - ca) * t; h = th * (1 - (1 - k) * t); C.append(np.array([o + bk * c * x + nr * h * z for x, z in S]))
        s.rings(C, mat, .035, (), .97, "gun", True, bolts, mf, True)
        def f(t, x, up=.0): h = th * (1 - (1 - k) * t); return a + (b - a) * t + bk * (ca + (cb - ca) * t) * x + nr * (h * np.interp(x, [q[0] for q in S[:5]], [q[1] for q in S[:5]]) + .012 + up)
        return f
    def patch(s, f, t0, t1, x0, x1, mat, up=0, n=3, th=.03, slope=0):
        """aero の返した面 f の上に貼る色板・フラップ"""
        X = np.linspace(x0, x1, n + 1)
        for u, v in zip(X[:-1], X[1:]): s.quad([f(t0, u, up + slope * (u - x0)), f(t1, u, up + slope * (u - x0)), f(t1, v, up + slope * (v - x0)), f(t0, v, up + slope * (v - x0))], th, mat, Z_, 0, .004)
    def feathers(s, p0, p1, d0, d1, L0, L1, n, w, nrm=(0, 0, 1), mat="p1", th=.05, tip=.3, back=.0, mats=None, lift=.02):
        """p0→p1 に並ぶ羽根。向き d0→d1、長さ L0→L1"""
        p0, p1, d0, d1, nr = A(*p0), A(*p1), unit(A(*d0)), unit(A(*d1)), unit(A(*nrm))
        for i in range(n): t = i / max(1, n - 1); d = unit(d0 + (d1 - d0) * t); q = p0 + (p1 - p0) * t + nr * lift * (i % 3 - 1); m = nr - d * d.dot(nr); s.blade(q, q + d * (L0 + (L1 - L0) * t), w, m, mats[i % len(mats)] if mats else mat, th, tip, back)
    def jet(s, o, ax, r, L, m="p1", n=14, noz="bronze", cone="gun", lip="gun"):
        """ターボファン。o = 吸い込み口の中心、ax = 後ろ向き"""
        o, ax = A(*o), unit(A(*ax)); M = frame(o, ax); s.lathe([(r * .8, L * .12), (r * .84, .02), (r * .9, -.03), (r * .97, .02), (r * 1.02, L * .15), (r, L * .5), (r * .82, L * .8), (r * .7, L * .8)], o, ax, m, 30); s.ring(o + ax * L * .1, ax, r * 1.03, .06, .03, lip, 30); s.ring(o + ax * L * .45, ax, r * 1.02, .05, .03, "gun", 30); s.lathe([(r * .82, L * .1), (.01, L * .11)], o, ax, "black", 24); s.lathe([(.01, -L * .04), (r * .14, .0), (r * .22, L * .09)], o, ax, cone, 16)
        for i in range(n): t = 2 * math.pi * i / n; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); s.bone(o + ax * L * .07 + e * r * .18, o + ax * L * .07 + e * r * .8, 3.4 * r / n, .02, "steel", 1.3, .005, xd=unit(np.cross(ax, e) + ax * .6))
        s.lathe([(r * .74, L * .76), (r * .7, L * .92), (r * .58, L), (r * .52, L), (r * .55, L * .8), (.01, L * .78)], o, ax, noz, 26); [s.bone(o + ax * L * .8 + (M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t)) * r * .73, o + ax * L * .99 + (M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t)) * r * .6, .02, r * .16, noz, .85, .004, xd=(M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t))) for t in np.arange(14) * math.pi / 7]
    def store(s, kind, o, L, r, mat="olive", top=None, band=None):
        """翼の下のつり物。o = 先端、後ろへ L。top = 吊り具の上端の高さ"""
        o = A(*o)
        if kind == "rocket":
            s.lathe([(r * .95, 0), (r, .03), (r, L * .92), (r * .8, L)], o, X_, mat, 24); s.lathe([(r * .96, .01), (.01, .012)], o, X_, "gun", 20)
            for R, n in ((0, 1), (.42, 6), (.78, 11)): [s.lathe([(r * .15, -.012), (.001, -.01)], o + A(0, r * R * math.cos(t), r * R * math.sin(t)), X_, "black", 8) for t in np.arange(n) * 2 * math.pi / n]
        elif kind == "missile": s.missile(o, (-1, 0, 0), L, r, mat)
        else:
            s.lathe([(.01, 0), (r * .5, r * .5), (r * .9, r * 1.4), (r, r * 2.4), (r, L * .6), (r * .55, L * .92), (r * .3, L)], o, X_, mat, 22)
            if kind == "bomb": [s.foil(o + A(L * .82, 0, 0) + e * r * .4, o + A(L * .9, 0, 0) + e * r * 1.5, L * .24, L * .16, mat, .03, np.cross(X_, e)) for e in (A(0, .7, .7), A(0, -.7, .7), A(0, .7, -.7), A(0, -.7, -.7))]
        if band: s.ring(o + A(max(r * 2.8, L * .3), 0, 0), X_, r * 1.02, .06, .02, band, 22)
        if top: c = o + A(L * .48, 0, r * .8); s.bone(c, A(c[0] + .1, o[1], top), L * .42, max(.06, r * .4), "p1", 1.15, .02)
    # ---- 四足の共通部品（12/31）
    def beast(s, F, H, yf, yh, foot, pf, ph, m="p1", sw=.66, lw=.58, r=.28, d=.52, kn=True, fh=None, m2=None):
        """四足の肩・腿・脚。F,H = [装甲の中心, 付け根, …, 足首]（x,z）。pf,ph = 肩・腿の装甲（幅, 高さ, 厚み）"""
        s.sym = True; m2 = m2 or m
        for P, y, q, ds in ((F, yf, pf, .86), (H, yh, ph, .8)):
            if P is None: continue
            c = P[0]; s.cyl((c[0] - .05, y - 1.0, c[1]), (c[0] - .05, y - .2, c[1]), q[1] * .43, "gun", 30); s.ring((c[0] - .05, y - .32, c[1]), Y_, q[1] * .45, .08, .07, "steel", 30); s.pad(c[0], c[1], q[0], q[1], y - .28, q[2], m, ds)
            s.pad(c[0] + .02, c[1] + .08, q[0] * .6, q[1] * .58, y - .28 + q[2], .07, m, .92)
            if kn: s.knob((c[0] + q[0] * .1, y - .24 + q[2], c[1] - q[1] * .3), Y_, .26, .12, "gun")
        if F is not None: s.leg(F[1:], yf, [(m, sw * 1.02, .3, .92), (m2, sw, .08, .86)][-(len(F) - 2):], r, d, foot)
        s.leg(H[1:], yh, [None if len(H) > 4 else (m, lw, .2, .9), (m, lw * .8, .12, .88), (m2, lw, .06, .86)][-(len(H) - 2):], r * .95, d * .95, fh or foot); s.sym = False
    def walk(s, near, F, H, yf, yh, foot, pf, ph, dn=(0, 0), df=(0, 0), **k):
        """歩く姿勢の四足。near = 手前の側（+1 / -1）、dn/df = 手前・奥の（前足, 後ろ足）を前後にずらす量（前が負）"""
        mv = lambda P, d: list(P[:2]) + [(x + d * (i + 1) / (len(P) - 2), z) for i, (x, z) in enumerate(P[2:])]
        for sd, d in ((near, dn), (-near, df)): s.side = sd; s.beast(mv(F, d[0]), mv(H, d[1]), yf, yh, foot, pf, ph, **k)
        s.side = 0
    def mount(s, o, r=.5, h=.3, m="p1"): s.lathe([(r, 0), (r, h * .6), (r * .8, h)], o, Z_, m, 24)
    def combs(s, x, z, y, n=5, L=.7, dz=.16, m="p1", el=20): y0, s.sym = s.sym, True; [s.box((x, y, z + dz * i), (L, .2, .09), m, rot("Y", -el), .015) for i in range(n)]; s.sym = y0
    def cage(s, poly, y, m="p1", step=.16, nx=4, y0=None, r=.04):
        """かご形装甲（格子）。poly = xz の凸多角形"""
        n = len(poly); s.tube([(x, y, z) for x, z in list(poly) + [poly[0]]], r, m, 6, 1)
        def cut(v, k):
            o = []
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                if (a[k] - v) * (b[k] - v) < 0: t = (v - a[k]) / (b[k] - a[k]); o.append(a[1 - k] + (b[1 - k] - a[1 - k]) * t)
            return (min(o), max(o)) if len(o) > 1 else None
        X, Zs = [q[0] for q in poly], [q[1] for q in poly]
        for z in np.arange(min(Zs) + step, max(Zs) - .04, step):
            c = cut(z, 1)
            if c: s.box((sum(c) / 2, y, z), (c[1] - c[0], .055, .045), m, bev=.006)
        for x in np.linspace(min(X), max(X), nx + 1)[1:-1]:
            c = cut(x, 0)
            if c: s.box((x, y - .04, sum(c) / 2), (.045, .045, c[1] - c[0]), m, bev=.006)
        if y0 is not None: cx, cz = np.mean(X), np.mean(Zs); [s.cyl((cx + (x - cx) * .8, y0, cz + (z - cz) * .75), (cx + (x - cx) * .8, y, cz + (z - cz) * .75), .035, "gun", 8) for x, z in poly]
    def horn(s, pts, r, m="bone", bands=0):
        s.tube(pts, (r, .02), m, 14, 8); P = [A(*q) for q in pts]
        for i in range(1, bands + 1): a, b = P[i - 1], P[i]; k = 1 - i / len(P); s.ring((a + b) / 2, unit(b - a), r * (k + .5 / len(P)) + .035, .07, .05, "gun", 16)
    def rws(s, o, d=(-1, 0, .05), L=2.0, m="p1", box=1, k=1.3):
        """遠隔操作の機銃座"""
        y, s.sym = s.sym, False; o = A(*o); s.lathe([(.42, 0), (.42, .12), (.3, .18)], o, Z_, "gun", 22); s.box(o + A(.05, 0, .28), (.75, .6, .22), m, None, .04); [s.box(o + A(0, q, .55), (.5, .1, .55), m, None, .03) for q in (-.28, .28)]; s.mg(o + A(-.1, 0, .72), d, L, k)
        if box: s.box(o + A(.05, -.52, .62), (.55, .34, .42), "olive", None, .03)
        s.sym = y
    def head(s, o, a): s.X = trans(o) @ rot("Y", a) @ trans(-A(*o))
    # ---- 恐竜（12/30b）
    def skull(s, x, z, L, w, h, m="p1", jaw=14, n=7, tl=.2, tw=.07, tm="steel", snout=.5, can=None, eye="amber", low=.3, beak=None):
        """恐竜の頭。x=後ろ端, z=口の線, L=長さ, w=半幅, h=高さ。can=(前, 後ろ) の割合で風防"""
        y, X0, s.sym = s.sym, s.X, False; xs = [x - L, x - .86 * L, x - .5 * L, x - .16 * L, x]; W = [.46 * w, .6 * w, .78 * w, w, .85 * w]; T = [z + h * k for k in (snout * .72, snout, .5 * (1 + snout), 1, .9)]
        s.hull(xs, W, T, [z + .02, z, z, z - .1 * h, z], [xs[0], xs[1] + .1 * L, xs[2], xs[3], x], m, gre=0, ch=.36, t=.08)
        if can:
            a, b = x - L * (1 - can[0]), x - L * (1 - can[1]); f = lambda q: float(np.interp(q, xs, T)); g = lambda q: float(np.interp(q, xs, W)); c = (a + b) / 2; s.canopy([a, c, b], [g(a) * .72, g(c) * .76, g(b) * .76], [f(a) + .04, f(c) + .2, f(b) + .18], [f(a) - .16, f(c) - .14, f(b) - .1], ribs=(.5,))
        s.sym = True; tl and s.teeth((x - .97 * L, W[0] * .9, z + .03), (x - .3 * L, .84 * w, z), n, tl, tw, tm, alt=.4)
        s.slab([(x - .42 * L, z + .55 * h), (x - .1 * L, z + .8 * h), (x + .06 * L, z + .3 * h), (x - .05 * L, z - .25 * h), (x - .34 * L, z)], .86 * w, .14, m, .85)
        if eye: s.ring((x - .4 * L, .86 * w, z + .62 * h), (-.25, 1, .1), .1, .06, .04, "gun", 14); s.lathe([(.08, 0), (.06, .05), (.01, .06)], (x - .4 * L, .84 * w, z + .62 * h), (-.25, 1, .1), eye, 12)
        s.sym = False
        if beak: s.lathe([(.46 * w, 0), (.44 * w, .1 * L), (.3 * w, .2 * L), (.02, .24 * L)], (x - .97 * L, 0, z + h * snout * .3), (-1, 0, -.5), beak, 18)
        J = trans((x - .12 * L, 0, z)) @ rot("Y", -jaw) @ trans((-(x - .12 * L), 0, -z)); s.X = J if X0 is None else X0 @ J; a = x - .94 * L; s.hull([a, a + .3 * L, x - .06 * L], [.4 * w, .6 * w, .8 * w], [z - .05] * 3, [z - low * h * .7, z - low * h, z - low * h * 1.2], [a, a + .35 * L, x - .06 * L], m, gre=0, t=.06)
        s.sym = True; tl and s.teeth((a + .04 * L, .34 * w, z - .06), (x - .34 * L, .62 * w, z - .06), n, tl * .85, tw * .9, tm, (0, 0, 1), alt=.4); s.X, s.sym = X0, y
    def sickle(s, o, u, v, L, w, m="steel", th=.09, ang=80, n=5):
        """平たい鎌形の爪。u の向きに出て v の側へ曲がる"""
        o, u = A(*o), unit(A(*u)); v = A(*v); v = unit(v - u * v.dot(u)); q = o
        for i in range(n): t = math.radians(ang * (i + .5) / n); d = u * math.cos(t) + v * math.sin(t); e = q + d * L / n; k = (1 - i / n) ** .7; k1 = (1 - (i + 1) / n) ** .7; s.bone(q - d * .03, e + d * .03, w * k, th, m, max(.12, k1 / k), .01, xd=-u * math.sin(t) + v * math.cos(t)); q = e
    def howitzer(s, o, el, L, r, m="p1", brake=True, slv=.45, rec=1):
        """大砲（砲身・駐退機・台架）。向き d を返す"""
        y, s.sym = s.sym, False; o = A(*o); d = A(-math.cos(math.radians(el)), 0, math.sin(math.radians(el))); u = A(d[2], 0, -d[0]); M = rot("Y", el); s.box(o - d * r * 2.4, (r * 3.4, r * 3, r * 3.2), m, M, .05); s.box(o - d * r * 4.6, (r * 1.2, r * 3.4, r * 3.6), "gun", M, .04)
        s.lathe([(r * 1.5, -r), (r * 1.5, L * .14), (r * 1.3, L * .15), (r * 1.3, L * slv), (r, L * slv + .04), (r * .86, L)], o, d, m, 24); s.ring(o + d * L * slv, d, r * 1.36, .12, .06, "gun", 24); s.ring(o + d * L * .2, d, r * 1.6, .16, .08, "gun", 24)
        for k, l in ((1, .42), (-1, .36)) if rec else (): c = o + u * k * r * 2.1; s.cyl(c - d * r, c + d * L * l, r * .62, m, 14); s.cyl(c + d * L * l, c + d * (L * l + .16), r * .72, "gun", 14); s.box(c + d * L * .2, (.16, r * 1.5, r * 1.8), "gun", M, .02)
        e = o + d * L
        if brake: s.lathe([(r * .9, -.05), (r * 1.45, .02), (r * 1.45, .16), (r * .95, .18), (r * .95, .34), (r * 1.45, .36), (r * 1.45, .5), (r * .95, .52), (r * .95, .66), (r * 1.45, .68), (r * 1.4, .92), (r * .8, .92), (r * .75, .7)], e, d, "gun", 22)
        else: s.lathe([(r * .86, -.3), (r * 1.05, -.28), (r * 1.05, .1), (r * .74, .1), (r * .7, -.1)], e, d, "gun", 22)
        s.lathe([(r * .74, 0), (.01, .01)], e + d * (.75 if brake else .02), d, "black", 18); s.sym = True
        s.slab([(o[0] - 1.0, o[2] - r * 6), (o[0] + 1.0, o[2] - r * 6), (o[0] + .55, o[2] + r * .9), (o[0] - .1, o[2] + r * .9)], r * 1.75, .14, m, .93); s.lathe([(r * 1.1, 0), (r * 1.1, .14), (r * .6, .2)], o + A(0, r * 1.7 + .1, 0), Y_, "gun", 18); s.piston((o[0] - .8, r * 2.3 + .2, o[2] - r * 5), o + d * L * .24 + A(0, r * 1.7, 0) - u * r, .1); s.sym = y; return d
    def prop(s, c, ax, r, n=4, w=.3, mat="black", tip="bone", t0=0.3, hub="gun", hr=.24, pitch=.5, th=.06):
        """プロペラ・ローター。ax = 前（または上）向き"""
        c, ax = A(*c), unit(A(*ax)); M = frame(c, ax); s.lathe([(hr, -hr), (hr, hr * .4), (hr * .75, hr * 1.2), (hr * .3, hr * 1.7), (.01, hr * 1.8)], c, ax, hub, 20)
        for i in range(n): t = t0 + 2 * math.pi * i / n; e = M[:3, 0] * math.cos(t) + M[:3, 1] * math.sin(t); q = unit(np.cross(ax, e) + ax * pitch); s.bone(c + e * hr * .6, c + e * r * .88, w, th, mat, .85, .015, xd=q); s.bone(c + e * r * .88, c + e * r, w * .85, th, tip, .75, .015, xd=q)
    def talon(s, f, R=1.0, h=.5, mat="gun", claw="bone", yaw=0, toes=(-28, 0, 28), back=(180,), w=.2, drop=None):
        """猛禽の足。f = 足首（指の付け根）、R = 指の長さ"""
        f = A(*f); s.cyl(f - Y_ * w * 1.3, f + Y_ * w * 1.3, w * .95, mat, 18); g = f[2] - h if drop is None else drop
        for a, k in [(a, 1) for a in toes] + [(a, .7) for a in back]:
            t = math.radians(yaw + a); e = A(-math.cos(t), math.sin(t), 0); q = A(e[1], -e[0], 0); z = lambda u: (f[2] - g) * u + g; r = R * k; a1 = f + e * r * .34 + A(0, 0, -.1 * h); a2 = A(*(f + e * r * .74)[:2], z(.42)); a3 = A(*(f + e * r * 1.0)[:2], z(.3)); tip = A(*(f + e * r * 1.22)[:2], g + .01)
            for u, v in ((f, a1), (a1, a2)): s.bone(u, v, w * 1.05, w * 1.0, mat, .9, xd=Z_); s.bone(u, v, w * .5, w * 1.15, "p1", .85, .02, xd=Z_, off=(0, 0, w * .45), t0=.15, t1=.9)
            [s.cyl(c - q * w * .55, c + q * w * .55, w * .5, "gun", 12) for c in (a1, a2)]; s.bone(a2, a3 + A(0, 0, w * .2), w * .85, w * .75, claw, .8, xd=Z_); s.tube([a2 + (a3 - a2) * .7, a3 + A(0, 0, w * .25), (a3 + tip) / 2 + e * r * .06 + A(0, 0, w * .2), tip], (w * .4, .02), claw, 7, 4)
    def beak(s, o, L, w, h, mat="bone", drop=.6, low=True):
        """曲がったくちばし。o = 付け根の中心、前へ L"""
        o = A(*o); s.fish([(o[0] + .1, w, o[2] + h * .55, o[2] - h * .35), (o[0] - L * .35, w * .82, o[2] + h * .48, o[2] - h * .32), (o[0] - L * .68, w * .56, o[2] + h * .22, o[2] - h * (.34 + drop * .2)), (o[0] - L * .9, w * .3, o[2] - h * .12, o[2] - h * (.4 + drop * .5)), (o[0] - L, w * .1, o[2] - h * .5, o[2] - h * (.55 + drop))], mat, 12, .9, .05, bolts=False, inner=mat)
        if low: s.fish([(o[0] + .1, w * .8, o[2] - h * .3, o[2] - h * .62), (o[0] - L * .4, w * .6, o[2] - h * .32, o[2] - h * .6), (o[0] - L * .72, w * .25, o[2] - h * .42, o[2] - h * .56)], mat, 10, .9, .04, bolts=False, inner=mat)
    def ski(s, x0, x1, y, z, hip, w=.34, mat="gun"):
        """そり形の足"""
        s.bone((x0, y, z + .06), (x1, y, z + .06), .1, w, mat, 1, .02, xd=Z_); s.bone((x0 + .03, y, z + .07), (x0 - .35, y, z + .3), .08, w, mat, .8, .02, xd=Z_); [s.bone((x0 + .1, y + o * w * .42, z + .15), (x1 - .1, y + o * w * .42, z + .15), .12, .04, mat, 1, .01, xd=Z_) for o in (-1, 1)]
        h = A(*hip)
        for t in (.25, .72): x = x0 + (x1 - x0) * t; s.cyl((x, y - w * .5, z + .22), (x, y + w * .5, z + .22), .1, "gun", 14); s.bone(h + A((t - .5) * .5, 0, 0), (x, y, z + .22), .2, .2, mat, .8)
        s.cyl(h - Y_ * .24, h + Y_ * .24, .24, "gun", 20); s.piston(h + A(.3, 0, -.1), (x1 - .1, y, z + .2), .06)
    def bogie(s, c, n=3, r=.36, dx=None, w=.26, gap=.3, leg=None):
        c = A(*c); dx = dx or r * 2.15; [s.wheel(c + A((i - (n - 1) / 2) * dx, o * gap, 0), (0, o, 0), r, w) for i in range(n) for o in (-1, 1)]; s.bone(c - A((n - 1) / 2 * dx + .1, 0, 0), c + A((n - 1) / 2 * dx + .1, 0, 0), .16, .2, "gun", 1, xd=Z_)
        if leg: l = A(*leg); s.cyl(c, l, .14, "gun", 16); s.piston(c + A(.35, 0, .05), l + A(.1, 0, -.1), .07); s.piston(c + A(-.35, 0, .05), l + A(-.1, 0, -.1), .07)

    # ---- 戦車型の共通部品（1/1）
    def mbt(s, o, L, W, H, gl=3.4, r=.15, el=.04, n=1, gy=.3, brake=False, sl=1, pods=(2, 3), tiles=0, mg=1, mat="p1", gm=None, taper=.82, rack=1, sights=2, lens="glassA"):
        """戦車の砲塔ひとそろい。o = 底の中心、gl/r = 砲の長さと太さ、n = 門数"""
        y, s.sym = s.sym, False; o = A(*o); s.turret(o, L, W, H, mat, taper); d = unit(A(-1, 0, el)); f = o + A(-L * .43, 0, H * .5)
        for yy in ([0] if n == 1 else [-gy, gy]):
            q = f + A(0, yy, 0); s.lathe([(r * 2.4, 0), (r * 2.3, .35), (r * 1.5, .52)], q, d, mat, 22); s.barrel(q + d * .3, d, gl, r, gm or mat, brake, sl); e = q + d * (gl + .3)
            if not brake: s.lathe([(r * 1.1, -.3), (r * 1.25, -.28), (r * 1.25, .02), (r * .8, .02), (r * .75, -.1)], e, d, "gun", 18); s.lathe([(r * .8, 0), (.01, .01)], e - d * .02, d, "black", 16)
        if sights: s.sight(o + A(-L * .12, W * .22, H + .2), (-1, 0, 0), .4, .36, .4, 1, mat, lens)
        if sights > 1: s.sight(o + A(L * .1, -W * .17, H + .22), (-1, 0, 0), .36, .42, .34, 1, mat, "screen")
        if mg: s.cyl(o + A(.1, W * .12, H), o + A(.1, W * .12, H + .5), .06, "gun"); s.mg(o + A(0, W * .12, H + .58), (-1, 0, .03), 1.0, 1.1)
        if rack: s.basket(o + A(L * .5 + .12, 0, H * .55), (.4, W * .6, H * .6), mat, .03, 2, 4)
        s.sym = True
        if pods: s.pod(o + A(-L * .24, W * .5, H * .62), (-1, .7, .35), pods[0], pods[1], .09, .42, "gun")
        if tiles: s.tiles(o + A(L * .08, W * .47, H * .5), (0, 1, .25), X_, tiles, 2, L * .5 / tiles, H * .4, .1, mat)
        s.sym = y
    def mbox(s, c, z, el, nu, nv, r, lens="gun", mat="p1", bands=2):
        """ミサイル箱。c = 中心、z = (長さ, 幅, 高さ)、el = 上向きの角度"""
        c = A(*c); M = rot("Y", el); d = A(-math.cos(math.radians(el)), 0, math.sin(math.radians(el))); u = A(d[2], 0, -d[0]); s.box(c, z, mat, M, .07)
        for i in range(bands): s.box(c + d * z[0] * (-.32 + .64 * i / max(1, bands - 1)), (.08, z[1] * 1.05, z[2] * 1.05), mat, M, .05)
        for i in range(nu):
            for j in range(nv): q = c + d * z[0] / 2 + Y_ * (i - (nu - 1) / 2) * z[1] / nu * .92 + u * (j - (nv - 1) / 2) * z[2] / nv * .92; s.lathe([(r, 0), (r, .03), (r * .8, .03), (r * .78, -.02)], q, d, "gun", 18); s.lathe([(r * .8, .0), (r * .5, .06), (.01, .08)], q, d, lens, 16)
    def fins(s, x, z, y, n=5, L=.75, dz=.17, h=.3, th=.14, mat="p1", lean=-.12):
        """肩や腿の後ろに出る放熱板"""
        [s.slab([(x + .04 * i, z - dz * i), (x + L + lean * i * .4, z - dz * i + h * .5), (x + L + lean * i * .4, z - dz * i + h * .5 - .09), (x + .04 * i, z - dz * i - .1)], y, th, mat, .9, 0) for i in range(n)]
    def belly3(s, x0, x1, z, r=.14, m="bronze", dy=.32): y, s.sym = s.sym, False; [s.lathe([(r * .8, 0), (r, .03), (r, x1 - x0), (r * .7, x1 - x0)], (x0, dy * i, z), X_, m, 16) for i in (-1, 0, 1)]; [s.lathe([(r * .75, .02), (.01, .025)], (x0 - .01, dy * i, z), X_, "black", 12) for i in (-1, 0, 1)]; s.box(((x0 + x1) / 2 + .15, 0, z + r * .5), ((x1 - x0) * .6, dy * 2.9, r * 1.6), "gun", None, .04); s.sym = y
    def net(s, st, a0=20, a1=160, m="net", n=11, k=9, r=.035):
        """体にかぶせた網。st = [(x, 半幅, 上, 中心の高さ)]"""
        y, s.sym = s.sym, False; Q = np.array(st, float); f = PchipInterpolator(np.linspace(0, 1, len(Q)), Q); an = np.radians(np.linspace(a0, a1, n)); P = lambda u, t, j=0: (lambda q: A(q[0], q[1] * math.cos(t), q[3] + (q[2] - q[3]) * math.sin(t) + .035 * math.sin(7 * u + 5 * t + j)))(f(u))
        for i in range(k + 1): s.tube([P(i / k, t, i) for t in an], r, m, 5, 2, ribs=9)
        for t in an: s.tube([P(u, t, t * 3) for u in np.linspace(0, 1, k + 1)], r, m, 5, 2, ribs=9)
        s.sym = y
    def ear(s, b, h, w, tilt=-14, lean=.2, mat="p1", inner="gun", X=None):
        """とがった耳（内側に格子）。b = 付け根 (x,y,z)"""
        x, y, z = b; s.slab([(x - w * .5, z), (x + w * .5, z), (x + w * .45 + lean * .6, z + h * .55), (x + lean, z + h), (x - w * .42 + lean * .4, z + h * .5)], y, .12, mat, .85, 0, tilt=tilt); [s.box((x - w * .3 + lean * .5 * k, y + .02 + h * k * math.sin(math.radians(-tilt)) * .5, z + h * k), (w * .34 * (1.25 - k), .16, h * .06), inner, None, .01) for k in (.2, .32, .44, .56, .68)]
    def tail(s, pts, n=5, W=(.45, .28), H=(.42, .26), mats=("p1", "gun")): s.sym = False; s.chain(pts, n, W, H, list(mats), up=(0, 0, 1), bolts=False, fill=.78)
    # ---- 恐竜の一式（12/31b）
    def rex(s, foot, wb=1.05, dz=0.0, neck=None, nw=(1.35, 1.05), nn=3, head=(-3.2, 4.75, -6), sk=None, tail=None, tw=(1.15, .32), tn=6, arm=((-1.45, 1.3, 3.9), (-1.2, 1.5, 3.05), (-2.15, 1.55, 2.6)), aw=.5, cl=.5, nc=3, spk=.3, hip=(1.4, 2.0, .48), yh=1.45, leg=None, lw=.7, chest=True, m="p1", tip=True, mats_=None):
        """二足歩行の恐竜（胴・首・頭・腕・脚・尾）。head = (x, z, 下向きの角度)、sk = skull の引数"""
        Z = lambda q: [v + dz for v in q]; s.hull([-2.3, -1.7, -.6, .3], [wb * .8, wb * 1.06, wb * 1.08, wb * .8], Z([4.8, 5.3, 5.25, 4.9]), Z([3.2, 2.8, 2.8, 3.1]), [-2.3, -1.2, .3], m, gre=60, ch=.42, t=.11); s.hull([.1, .6, 1.1], [wb * .74, wb * .68, wb * .74], Z([4.85, 4.75, 4.85]), Z([3.1, 3.1, 3.2]), [.1, 1.1], "gun", gre=90); s.hull([.95, 1.6, 2.4], [wb * .85, wb * .95, wb * .68], Z([5.05, 5.05, 4.7]), Z([3.1, 3.1, 3.5]), [.95, 2.4], m, gre=30, ch=.4, t=.1)
        s.sym = True; s.guts(.1, 1.1, 3.4 + dz, 4.6 + dz, wb * .78, 3, .13); s.cable([(.1, wb * .7, 4.7 + dz), (.5, wb * 1.05, 4.5 + dz), (.9, wb * .85, 4.0 + dz)], .1); s.sym = False
        if chest: s.box((-2.15, 0, 3.15 + dz), (.8, wb * 1.25, .7), m, rot("Y", -24), .1); s.vents((-2.52, 0, 3.02 + dz), wb * .95, .42, (-.91, 0, -.41), 5)
        hx, hz, ha = head; neck = neck or [(-1.95, 0, 4.25 + dz), (-2.6, 0, (4.25 + dz + hz) / 2 + .1), (hx + .1, 0, hz)]; s.chain(neck, nn, nw, (nw[0] * 1.05, nw[1] * 1.08), list(mats_ or [m]), fill=.8); s.sym = True; a, b = A(*neck[0]), A(*neck[-1]); s.piston(a + A(0, nw[0] * .42, -.3), b + A(0, nw[1] * .42, -.25), .1); s.sym = False
        s.head((hx, 0, hz), ha); k = dict(L=2.3, w=.74, h=1.1, jaw=20, n=7, tl=.24, tw=.09, tm="steel", snout=.56, can=(.3, .85), eye=None); k.update(sk or {}); s.skull(hx + .35, hz - .3, k.pop("L"), k.pop("w"), k.pop("h"), m, **k); s.sym = True; w = (sk or {}).get("w", .74); s.knob((hx + .05, w * .95, hz - .3), Y_, .22, .2, "gun"); s.vents((hx - .1, w * .92, hz + .25), .4, .34, (0, 1, .15), 4); s.X = None; s.sym = False
        tail = tail or [(2.2, 0, 4.15 + dz), (3.4, 0, 4.1 + dz), (4.8, 0, 4.2 + dz), (6.2, 0, 4.5 + dz)]; f = s.chain(tail, tn, tw, (tw[0], tw[1]), list(mats_ or [m]), fill=.78)
        if spk: [s.slab([(c[0] - .16, c[2]), (c[0] + .05, c[2] + q), (c[0] + .22, c[2] + q * .9), (c[0] + .2, c[2])], -.07, .14, m, .8, 0) for u in np.linspace(.06, .9, tn + 1) for q in [spk * (1.15 - u * .6)] for c in [f(u) + A(0, 0, (tw[0] + (tw[1] - tw[0]) * u) * .5)]]
        if tip: a, b = f(.985), f(1.0); d = unit(b - a); s.lathe([(tw[1] * .55, -.05), (tw[1] * .45, .35), (.02, 1.0)], b, d, m, 10)
        if leg is None: leg = [(1.35, 4.0 + dz), (1.35, 3.55 + dz), (.35, 2.55 + dz * .6), (1.5, 1.8 + dz * .3), (1.0, .66)]
        if leg: s.beast(None, leg, 0, yh, foot, None, hip, sw=lw, lw=lw, r=.33, d=.66)
        if arm: s.sym = True; a = A(*arm[0]) + A(0, 0, dz); P = [A(*q) + A(0, 0, dz) for q in arm]; s.cyl((a[0], a[1] - .6, a[2]), (a[0], a[1] + .1, a[2]), .34, "gun", 20); s.pad(a[0] - .02, a[2] + .35, 1.15, 1.35, a[1] - .2, .44, m); s.limb(P, aw, aw * .85, (m,), "gun", .25, cl=cl, nc=nc)
        s.sym = False; return f
    def frill(s, c, n, pts, th=.16, mat="p1", spikes=(), sl=.9, sr=.15, smat="steel", tiles=None, studs=0, base="p1"):
        """角竜のえり。c = 付け根の中央、n = 表の向き、pts = [(横, 上)]（右半分）、spikes = [(横, 上, 長さ)]"""
        y, s.sym = s.sym, False; c = A(*c); n = unit(A(*n)); u = unit(np.cross(Y_, n)); u = u if u[2] > 0 else -u; P = [(a, b) for a, b in pts] + [(-a, b) for a, b in pts[::-1]]; f = lambda a, b, o=0: c + Y_ * a + u * b + n * o; C = A(0, np.mean([b for _, b in pts]))
        for o in (-1, 1): Q = [(o * a, b) for a, b in pts] + ([(0, pts[-1][1]), (0, pts[0][1])]); M = frame(c - n * th / 2, n, Y_); sg = np.sign(M[:3, 1] @ u); s.prism([(a, b * sg) for a, b in (Q if o * sg > 0 else Q[::-1])], th, M, mat, .04, .97)
        for a, b, L in spikes:
            for o in ((-1, 1) if a else (1,)): d = unit(Y_ * o * a * 1.25 + u * (b - C[1]) * 1.1 + n * .15); q = f(o * a, b); s.box(q, (.34, .34, .3), base, frame(q * 0, d, n), .05); s.lathe([(sr, 0), (sr, .14), (sr * .82, .16), (.015, L)], q + d * .1, d, smat, 14)
        for a, b, w, h in tiles or ():
            for o in ((-1, 1) if a else (1,)): q = f(o * a, b, th / 2 + .03); M = frame(q * 0, n, Y_); s.box(q, (w, h, .1), base, M, .03); [s.bolt(q + n * .05 + Y_ * w * .36 * i + u * h * .36 * j, n, .03, "gun") for i in (-1, 1) for j in (-1, 1)]
        if studs: [s.bolt(f(o * (a1 + (a2 - a1) * k) * .94, C[1] + ((b1 + (b2 - b1) * k) - C[1]) * .94, th / 2), n, .045, "gun") for (a1, b1), (a2, b2) in zip(pts[:-1], pts[1:]) for k in np.linspace(.1, .9, studs) for o in (-1, 1)]
        s.sym = y; return f
    def plates(s, L, mat="p1", inner=None, y0=.25, lean=-12, th=.12, grid=2):
        """背中に二列で並ぶ板。L = [(x, z, 幅, 高さ, 前後の傾き)]"""
        s.sym = True; X0 = s.X
        for x, z, w, h, a in L:
            y = y0 + .12 * min(1, h); s.X = trans((x, y, z)) @ rot("Y", a) @ rot("X", lean) @ trans((-x, -y, -z)); s.slab([(x - w * .3, z - .1), (x - w * .5, z + h * .5), (x - w * .22, z + h), (x + w * .22, z + h), (x + w * .5, z + h * .5), (x + w * .3, z - .1)], y, th, mat, .93, .6); s.cyl((x - w * .36, y + .05, z), (x + w * .36, y + .05, z), .09, "gun", 12)
            if h > .6: s.slab([(x - w * .22, z + h * .1), (x - w * .38, z + h * .5), (x - w * .17, z + h * .88), (x + w * .17, z + h * .88), (x + w * .38, z + h * .5), (x + w * .22, z + h * .1)], y + th, .025, inner or mat, .97, 0); [s.box((x, y + th + .035, z + h * k), (w * (.62 if .3 < k < .7 else .42), .03, .03), "gun", None, 0) for k in np.linspace(.2, .82, 2 + grid)]; [s.box((x + w * o, y + th + .035, z + h * .5), (.03, .03, h * .66), "gun", None, 0) for o in (-.13, .13)]
            s.X = X0
        s.sym = False
    def biggun(s, o, el, L, r, m="p1", gm=None, style="brake", fork=True, side=.0):
        """背負い式の長い大砲（駐退機・じゃばら・照準器つき）"""
        y, s.sym = s.sym, False; o = A(*o); d = A(-math.cos(math.radians(el)), 0, math.sin(math.radians(el))); u = A(d[2], 0, -d[0]); M = rot("Y", el); gm = gm or m; q = lambda a, b=0, c=0: o + d * a + Y_ * b + u * c
        s.box(q(-.5), (2.1, r * 3.4, r * 3.8), m, M, .07); s.box(q(-1.75, 0, -r * .3), (.6, r * 3, r * 2.8), "gun", M, .05); s.lathe([(r * 1.9, 0), (r * 1.9, .25), (r * 1.35, .3), (r * 1.35, L * .36), (r * 1.15, L * .38), (r, L * .42), (r * .9, L)], q(.5), d, gm, 24); [s.ring(q(.9 + .13 * i), d, r * 1.55, .06, .05, "gun", 20) for i in range(7)]
        s.box(q(.5 + L * .34), (.3, r * 2.2, r * 6.2), m, M, .05)
        for c, l in ((r * 2.3, .34), (-r * 2.3, .34)): s.cyl(q(-.6, 0, c), q(.5 + L * l, 0, c), r * .55, "gun", 14); s.cyl(q(.5 + L * l, 0, c), q(.75 + L * l, 0, c), r * .68, m, 14); s.cyl(q(.1, 0, c), q(.1 + L * .16, 0, c), r * .68, m, 14)
        e = q(.5 + L)
        if style == "holes": s.lathe([(r * .9, -.1), (r * 1.35, 0), (r * 1.45, .9), (r * 1.15, .92), (r * 1.1, .6)], e, d, "gun", 22); [s.knob(e + d * (.18 + .2 * i) + (Y_ * math.cos(t) + u * math.sin(t)) * r * 1.38, Y_ * math.cos(t) + u * math.sin(t), r * .24, .02, "black") for i in range(4) for t in np.radians(np.arange(0, 360, 45) + 22 * (i % 2))]; E_ = .9
        elif style == "mortar": s.lathe([(r * .95, -.5), (r * 1.25, -.48), (r * 1.25, .1), (r * .95, .1), (r * .92, -.15)], e, d, "gun", 26); E_ = -.02
        else: s.lathe([(r * .9, -.05), (r * 1.45, .02), (r * 1.45, .16), (r * .95, .18), (r * .95, .36), (r * 1.45, .38), (r * 1.45, .52), (r * .95, .54), (r * .95, .72), (r * 1.45, .74), (r * 1.4, .98), (r * .8, .98), (r * .75, .7)], e, d, "gun", 22); E_ = .78
        s.lathe([(r * .9, 0), (.01, .01)], e + d * E_, d, "black", 18); s.sym = True
        if fork: s.slab([(o[0] - .9, o[2] - r * 5.2), (o[0] + 1.0, o[2] - r * 5.2), (o[0] + .5, o[2] + r * .9), (o[0] - .15, o[2] + r * .9)], r * 1.95, .15, m, .92); s.lathe([(r * 1.3, 0), (r * 1.3, .14), (r * .7, .2)], o + A(.15, r * 1.95 + .13, 0), Y_, "gun", 20); s.piston((o[0] - .7, r * 2.3 + .2, o[2] - r * 4.4), q(1.1, r * 1.8, -r * .6), .11)
        s.sym = y; return q
    def coil(s, c, nrm, r=.4, m="gun", n=3, k=.045, el=1.25):
        """巻いたワイヤー"""
        c, nrm = A(*c), unit(A(*nrm)); u = unit(np.cross(nrm, Y_) if abs(nrm[1]) < .8 else np.cross(nrm, X_)); v = np.cross(nrm, u); [s.tube([c + nrm * (.03 * i) + (u * math.cos(t) * el + v * math.sin(t)) * (r - .06 * i) for t in np.linspace(0, 2 * math.pi, 19)], k, m, 6, 2, ribs=30) for i in range(n)]; [s.box(c + u * o * r * el, (.1, .1, .1), "gun", None, .01) for o in (-1, 1)]
    def perf(s, a, b, r=.18, m="bronze"):
        """穴あきの排気管"""
        a, b = A(*a), A(*b); d = unit(b - a); L = np.linalg.norm(b - a); x = unit(np.cross(d, Z_ if abs(d[2]) < .8 else X_)); v = np.cross(d, x); s.lathe([(r * .6, 0), (r, .05), (r, L - .05), (r * .6, L)], a, d, m, 18); s.cyl(b - d * .02, b + d * .25, r * .5, "gun", 12)
        [s.knob(a + d * (L * (i + .8) / 5.6) + (x * math.cos(t) + v * math.sin(t)) * r * .97, x * math.cos(t) + v * math.sin(t), r * .2, .015, "black") for i in range(5) for t in np.radians(np.arange(0, 360, 51) + 25 * (i % 2))]

    # ---- 追加部品（12/31・虫）
    def bridge(s, x0, x1, z, y, w=.9, h=1.3, m="p1", solid=False, n=9, gear="gun"):
        """左右一組・上下二段に畳んだ架橋。y = 片側の中心"""
        Y0, s.sym = s.sym, True; L = x1 - x0; K = [x0, x0 + .3 * L, x0 + .72 * L, x1]; T = lambda x: float(np.interp(x, K, [z + .66 * h, z + h, z + h, z + .62 * h])); B = lambda x: float(np.interp(x, K, [z + .36 * h, z, z, z + .4 * h])); c = z + .5 * h
        for o in (-1, 1):
            yy = y + o * w / 2
            for f, g in ((T, lambda x: c + .03), (lambda x: c - .03, B)):
                if solid: s.slab([(x, f(x)) for x in K] + [(x, g(x)) for x in K[::-1]], yy - .04, .08, m, .97, 0); [s.box((x, yy + .05, (f(x) + g(x)) / 2), (.07, .06, (f(x) - g(x)) * .9), m) for x in np.linspace(x0 + .1, x1 - .1, n)]
                for e in (f, g): [s.bone((a, yy, e(a)), (b, yy, e(b)), .1, .12, m, 1, .01, xd=Z_) for a, b in zip(K[:-1], K[1:])]
                if not solid:
                    X = np.linspace(x0, x1, n + 1)
                    for a, b in zip(X[:-1], X[1:]): s.cyl((a, yy, f(a)), (a, yy, g(a)), .035, m, 6); q = (a + b) / 2; s.cyl((a, yy, g(a)), (q, yy, f(q)), .032, m, 6); s.cyl((q, yy, f(q)), (b, yy, g(b)), .032, m, 6)
        X = np.linspace(x0, x1, 4 * n)
        for a, b in zip(X[:-1], X[1:]): q = (a + b) / 2; s.bone((a + .015, y, T(a) + .02), (b - .015, y, T(b) + .02), .06, w, m, 1, .008, xd=Z_)
        [(s.cyl((x, y - w * .58, v), (x, y + w * .58, v), .1, gear, 14), s.knob((x, y + w * .58, v), Y_, .13, .05, "steel")) for x in (x0, x1) for v in (c + .1 * h, c - .1 * h)]; s.sym = Y0
    def grip(s, o, d, L=.9, w=.22, n=2, nrm=(0, 0, 1), m="p1", tip=None, gap=.3, sp=1.0):
        """向かい合う曲がった指。nrm = 指の回転軸、n = 軸方向の枚数"""
        o, d, nrm = A(*o), unit(A(*d)), unit(A(*nrm)); sd = unit(np.cross(nrm, d)) * sp; s.cyl(o - nrm * gap * n * .5, o + nrm * gap * n * .5, w * .8, "gun", 16)
        for j in range(n):
            q = o + nrm * (j - (n - 1) / 2) * gap
            for g in (-1, 1): a, b, c, e = q + sd * g * L * .1, q + sd * g * L * .42 + d * L * .3, q + sd * g * L * .4 + d * L * .68, q + sd * g * L * .1 + d * L * 1.08; s.bone(a, b, w, w * .8, m, .95, xd=sd); s.bone(b, c, w, w * .8, m, .9, xd=sd); s.bone(c, e, w * .9, w * .7, tip or m, .4, xd=sd); [s.knob(v + nrm * w * .4, nrm, w * .32, .04, "steel") for v in (b, c)]
    def arm(s, pts, w=.45, d=.4, m="p1", r=.22, haz=False, mech="gun", pis=True):
        """節ごとに軸のある箱形の腕（油圧つき）"""
        P = [A(*q) for q in pts]
        for a, b in zip(P[:-1], P[1:]):
            u = unit(b - a); q = np.cross(u, Z_); q = unit(q) if np.linalg.norm(q) > .05 else Y_; n = np.cross(q, u); s.bone(a, b, w * .6, d * .6, mech, .9, xd=n); s.bone(a, b, w, d, m, .88, .04, xd=n, t0=.12, t1=.88)
            if haz: [s.bone(a, b, w * .8, .03, "haz", .9, .004, xd=n, t0=.3, t1=.75, off=q * d * .5 * o) for o in (-1, 1)]
            if pis: s.piston(a + n * w * .62 + u * .1, b + n * w * .5 - u * .1, r * .36)
        for a in P[:-1]: s.cyl(a - Z_ * d * .62, a + Z_ * d * .62, r, mech, 20); s.knob(a + Z_ * d * .62, Z_, r * .7, .06, "steel")
    def ball(s, c, R, m="p1", k=1.0, belts=True, n=40):
        """鋲打ちの耐圧球"""
        c = A(*c); s.lathe([(max(.01, R * math.cos(t)), R * k * math.sin(t)) for t in np.radians(np.linspace(-90, 90, 19))], c, Z_, m, n)
        if belts:
            for ax in (Z_, X_, Y_): q = unit(np.cross(ax, A(.3, .5, .8))); v = np.cross(ax, q); s.ring(c, ax, R * 1.015, .2, .06, m, n); [s.bolt(c + (q * math.cos(t) + v * math.sin(t)) * R * 1.02, q * math.cos(t) + v * math.sin(t), .045, m) for t in np.linspace(0, 2 * math.pi, 26)[:-1]]
    def crane(s, o, az=0, el=30, L=3.5, m="p1", k=1.0, drop=1.3, hook="haz", truss=False):
        """旋回台つきの起重機。az = 0 で前（-X）向き"""
        X0, y0 = s.X, s.sym; s.sym = False; s.X = (X0 if X0 is not None else np.eye(4)) @ trans(o) @ rot("Z", az) @ np.diag([k, k, k, 1]); a = math.radians(el); e = A(-math.cos(a), 0, math.sin(a)); h = A(.1, 0, 1.15); t = h + e * L
        s.lathe([(.55, 0), (.55, .14), (.45, .2)], (0, 0, 0), Z_, m, 24); [s.bone((.05, q, .1), (.1, q, 1.25), .5, .1, m, .7) for q in (-.26, .26)]; s.cyl(h - Y_ * .34, h + Y_ * .34, .15, "gun", 16)
        if truss: s.truss(h, t, .34, .36, 6, m, .04, .2, .22)
        else: s.bone(h - e * .3, h + e * L * .64, .36, .32, m, .9, .03, xd=Z_); s.bone(h + e * L * .5, t, .24, .22, m, .95, .02, xd=Z_)
        s.piston((-.25, 0, .25), h + e * L * .42 - Z_ * .1, .09); s.spool((.5, 0, 1.0), Y_, .28, .42, m); s.cyl((.5, 0, 1.28), t + Z_ * .12, .018, "black", 5); s.lathe([(.2, -.1), (.15, 0), (.2, .1)], t, Y_, "gun", 18); [s.slab([(t[0] + .2, t[2] + .1), (t[0] - .1, t[2] + .28), (t[0] - .3, t[2]), (t[0] - .05, t[2] - .25)], q - .03, .06, hook, .95, 0) for q in (-.14, .14)]
        q = t + A(-.18, 0, 0); [s.cyl(q + A(i, 0, 0), q + A(i, 0, -drop), .016, "black", 5) for i in (-.06, .06)]; c = q - Z_ * (drop + .15); s.box(c, (.26, .18, .36), hook, None, .05); s.tube([c - Z_ * .15, c - Z_ * .28, c + A(.12, 0, -.4), c - Z_ * .52, c + A(-.13, 0, -.42)], .04, "gun", 8, 5); s.X, s.sym = X0, y0
    # ---- 鳥の共通部品（12/31 追加分）
    def fwing(s, sh, wr, tip, bk=(1, 0, -.1), L1=1.7, n1=6, n2=7, w=.55, m="p1", mats=None, arm=.5, sp=.35, cov=True, tp=.4, mech="gun"):
        """羽根の翼。sh = 肩、wr = 手首、tip = いちばん長い羽根の先、L1 = 内側の羽根の長さ"""
        sh, wr, tip = A(*sh), A(*wr), A(*tip); u = unit(wr - sh); b = unit(A(*bk)); N = np.cross(u, b); N = unit(N if N[2] > 0 else -N); b = unit(b - u * b.dot(u)); D = tip - wr; d0 = unit(D); L = np.linalg.norm(D)
        s.cyl(sh - b * .35, sh + b * .35, arm * .62, mech, 22); s.cyl(wr - N * .22, wr + N * .22, arm * .6, mech, 22); s.knob(wr + N * .22, N, arm * .42, .08, m); s.bone(sh, wr, arm * 1.1, arm * .5, m, .85, .06, xd=b); s.bone(sh + b * .35, wr + b * .3, .2, .16, mech, .9)
        s.feathers(sh + u * .35 + b * .2, wr - u * .15 + b * .2, b, unit(b + u * sp), L1, L1 * 1.1, n1, w, tuple(N), m, .06, tp * .8, mats=mats, lift=.035); s.feathers(wr + d0 * .2, wr - u * .3 + b * .25, d0, unit(b + u * (sp + .25)), L, L1 * 1.15, n2, w, tuple(N), m, .07, tp, mats=mats, lift=.05)
        if cov: s.feathers(wr + N * .1 + d0 * .1, wr - u * .3 + b * .2 + N * .1, d0, unit(b + u * (sp + .25)), L * .5, L1 * .6, max(3, n2 - 2), w * .9, tuple(N), m, .07, .25, lift=.03); s.feathers(sh + u * .5 + b * .15 + N * .08, wr + b * .15 + N * .08, b, unit(b + u * sp), L1 * .5, L1 * .55, n1, w * .9, tuple(N), m, .06, .25, lift=.02)
        s.bone(wr, wr + d0 * L * .42, arm * .8, .16, m, .55, .04, xd=b); return N
    def birdleg(s, x, z, y, R=1.3, w=.25, m="p1", bend=.55, k=1.0, pad=True):
        """鳥の脚。x, z, y = 付け根"""
        if pad: s.pad(x, z - .25, y - .15, 1.5 * k, 1.1 * k, .45, m, .84)
        s.cyl((x, y - .3, z), (x, y + .42, z), .3 * k, "gun", 22); s.knob((x, y + .42, z), Y_, .24 * k, .08, "steel"); kz, hz = z * .58, .62; s.leg([(x, z), (x + bend, kz), (x - .25, hz + .15)], y, [(m, .6 * k), (m, .36 * k)], .27 * k, .46 * k); s.piston((x + bend + .2, y, kz), (x + .1, y, hz + .25), .08); s.talon((x - .25, y, .58), R, .5, w=w)
    def raptor(s, o, k=1.0, bk="gun", m="p1", a=0, op=.0, can=True, L=.75, hk=.7):
        """猛禽の頭。o = 首の先"""
        X0 = s.X; s.X = trans(o) @ rot("Y", a) @ np.diag([k, k, k, 1]); y0, s.sym = s.sym, False; s.hull([-1.55, -1.05, -.3, .25], [.28, .5, .6, .46], [.18, .45, .64, .55], [-.25, -.36, -.42, -.35], [-1.55, -.7, .25], m, gre=0, ch=.4, t=.07); s.beak((-1.45, 0, .0), L, .27, .5, bk, hk, op == 0)
        if op: s.fish([(-1.0, .36, -.38, -.62), (-1.5, .24, -.5 - op * .35, -.68 - op * .35), (-1.95, .06, -.62 - op * .7, -.7 - op * .7)], m, 10, .9, .05, bolts=False); s.fish([(-.9, .3, -.2, -.5), (-1.5, .15, -.25, -.5)], "black", 8)
        if can: s.canopy([-1.38, -.95, -.2], [.32, .5, .5], [.28, .74, .86], [.14, .38, .58], ribs=(.45,))
        s.sym = True; s.slab([(-.9, .1), (-.2, .25), (.1, -.1), (-.5, -.3)], .5, .16, m, .8); s.lathe([(.14, 0), (.14, .08), (.01, .05)], (-.1, .6, .2), Y_, "gun", 16)
        if not can: s.eye((-1.0, .48, .2), (-1, .9, .1), .11, "gun", "amber")
        s.sym, s.X = y0, X0
    def owl(s, c, k=1.0, eye="amber", horn=True, m="p1", m2="p2", heart=False, yaw=0, er=.24):
        """フクロウの頭。c = 頭の中心"""
        X0 = s.X; y0 = s.sym; s.sym = False; s.X = None; W0 = s.W; s.W = (W0 if W0 is not None else np.eye(4)) @ trans(c) @ rot("Z", yaw) @ np.diag([k, k, k, 1]); s.fish([(-.9, 1.0, 1.0, -.95), (-.4, 1.25, 1.15, -1.1), (.4, 1.2, 1.1, -1.0), (1.1, .85, .8, -.7), (1.5, .4, .4, -.4)], m, 14, .95); s.sym = True
        if heart:
            s.prism([(0, -1.35), (.55, -.7), (1.05, .1), (1.0, .75), (.5, 1.0), (0, .6)], .16, np.array([[0, 0, -1, -.98], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]), m, .05, .9); s.prism([(.12, -.05), (.3, .28), (.75, .42), (.8, .15), (.4, -.02)], .06, np.array([[0, 0, -1, -1.13], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]), "black", .01); s.box((-1.18, .48, .2), (.05, .16, .08), eye); s.bone((-1.16, .0, -1.3), (-1.16, 0, .7), .16, .12, m, .8, .03, xd=Y_)
        else:
            for i in range(18): t = 2 * math.pi * i / 18; e = A(0, math.cos(t), math.sin(t)); q = A(-1.02, .52, .02); s.bone(q + e * er * 1.1 - A(.12, 0, 0), q + e * .62 + A(.18, 0, 0), .17, .07, m, 1.25, .01, xd=np.cross(X_, e))
            s.eye((-1.1, .52, .02), (-1, .12, 0), er, "gun", eye); s.sym = False; s.beak((-1.12, 0, .1), .42, .17, .5, "gun", 1.0, False); s.sym = True; s.bone((-1.28, .06, .32), (-.75, 1.2, 1.0), .2, .26, m, .7, .03)
        if horn: s.spike((-.85, .95, .85), (-.35, 1.55, 1.95), .24, m, 4)
        s.sym = False; s.canopy([-1.0, -.5, .5], [.35, .6, .5], [.75, 1.38, 1.32], [.62, .95, .9], ribs=()); s.W, s.sym, s.X = W0, y0, X0


def wingmat(hexc="8a8f92", clear=.7):
    glass("wing", hexc, clear)
    for m in bpy.data.materials:
        if m.name.startswith("wing"):
            for n in m.node_tree.nodes:
                if n.type == "BSDF_GLOSSY": n.inputs["Roughness"].default_value = .55


def extra(name, hexc): paint(name, hexc, rough=.55, wear=.8, wearc="6b6258", dirt=1.0, tile=1.5, shade=.42, decal=.1)


def matte(*names, spec=.08, rough=.95):
    """つや消し（黒い羽根などの照り返しを抑える）"""
    for m in names:
        for n in bpy.data.materials[m].node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Specular IOR Level"].default_value = spec; n.inputs["Metallic"].default_value = 0; r = n.inputs["Roughness"]; [n.id_data.links.remove(l) for l in list(r.links)]; r.default_value = rough


# ------------------------------------------------------------------ 材質
def hazmat(name="haz", a="c99512", b="17171a", k=3.2):
    t = newmat(name); co = t.n("ShaderNodeTexCoord").outputs["Object"]; s = t.n("ShaderNodeSeparateXYZ", None, Vector=co).outputs; v = t.math("FRACT", t.math("MULTIPLY", t.math("ADD", t.math("ADD", s[0], s[1]), s[2]), k)); n = noise(t, co, 9.0, 6.0, .7)
    c = t.mix(t.ramp(v, .49, .51), L3(a), L3(b)); c = t.mix(t.ramp(n, .56, .66), c, L3("4a4d3c")); t.out(bsdf(t, c, .6))


def mats(p1, p2=None, camo=None, p3="3f4245", dust=("6b5a45", 1.1, .6), wear=.8, glassc=None, wearc="8b7c6a", rough=.55, digi=False, k=1.0, red=None):
    """p1 主塗装 / p2 副塗装 / p3 濃いアクセント。camo = (濃, 薄)"""
    CAMO.clear(); DUST.clear(); DUST.update(hex=dust[0], top=dust[1], amt=dust[2])
    if camo: CAMO["p1"] = dict(a=camo[0], b=camo[1], k=k, digi=digi)
    if red: CAMO.setdefault("p1", {})["red"] = tuple(red) + ("7c2f2a", 3.0, 0, 0, "c9a227")[len(red):]
    base_metals(); metal("copper", "74402c", .42, dirt=.7); kw = dict(rough=rough, wear=wear, wearc=wearc, dirt=1.0, tile=1.5, shade=.42, decal=.3); paint("p1", p1, **kw); paint("p2", p2 or p1, **kw); paint("p3", p3, **kw); hazmat(); heat("heat"); glass("glassA", glassc or "ffb45a", .72); glow("amber", "ff9a1e", 1.6); glow("screen", "3fbf80", .5); glow("eye", "ff5a1e", 5); glow("eyeg", "3dff7a", 3); glow("eyeb", "5fb8ff", 4)
    metal("pilot", "5b5f4a", .7, 0); metal("bone", "8c8478", .45, .55); military.basics("wood")


# ------------------------------------------------------------------ 撮影
def shoot(out, name, title, stand=None, az0=-35, el=11, lens=50, frames=72, fit=1.0, spin=(), marks=()):
    """基地の床に置いて、カメラが一周する場面を作る。stand = (x, z) なら透明の支柱で浮かせる"""
    s = bpy.context.scene; s["shot"] = name; c = grouped(name); Vs = np.concatenate([np.concatenate(p.V) for p in PARTS.values()]); lo, hi = Vs.min(0), Vs.max(0); ctr = (lo + hi) / 2; ctr[1] = 0
    for m in marks: military.stencil(*m[:5], m[5], *(m[6:]), coll=c)
    E = bpy.data.collections.new("ENV"); s.collection.children.link(E); military.ENV[0] = E; military.KIT.clear()
    # どの向きでも機体が大きく写るように、向きごとにカメラの距離を変える
    q = Vs - A(ctr[0], 0, 0); R_ = np.hypot(q[:, 0], q[:, 1]).max(); e = math.radians(el); th = 18 / lens; q = q[::max(1, len(q) // 9000)]; q = np.concatenate([q, [[0, 0, 0]]] + ([[[1.3, 0, 0], [-1.3, 0, 0], [0, 1.3, 0], [0, -1.3, 0]]] if stand else [])); AZ = np.radians(np.arange(frames) * 360 / frames + az0)
    def need(cz):
        o = []
        for a_ in AZ: v = A(math.sin(a_) * math.cos(e), -math.cos(a_) * math.cos(e), math.sin(e)); r_ = unit(np.cross(Z_, v)); u_ = np.cross(v, r_); g_ = q - A(0, 0, cz); d_ = g_ @ v; o.append(max((np.abs(g_ @ r_) / th + d_).max(), (np.abs(g_ @ u_) / (th * 9 / 16) + d_).max()))
        return np.array(o)
    cz = min(np.linspace(.15, .6, 10) * hi[2], key=lambda c_: need(c_).mean())
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    DS = gaussian_filter1d(maximum_filter1d(need(cz), 9, mode="wrap"), 5, mode="wrap") * 1.05 * fit; dist = DS.max()
    k = dist / 16.0; far = dist * 1.45
    if stand: x, z = stand; glass("acr", "e8f0f4", .9); p = Part("stand"); del PARTS["stand"]; p.cyl((x, 0, .02), (x, 0, z), .07, "acr", 16); p.lathe([(1.3, 0), (1.3, .07), (1.24, .09), (.1, .09)], (x, 0, .01), Z_, "acr", 40); p.build(E)
    # 床と小物
    FOG.update(col=L3("8a9198", .55), scol=L3("aab0b4", .75), sun=military.sun_dir(18, 120), dens=.035 / k, pow=4.0, start=dist * 1.3, max=1.0, up=L3("2c3238", .8))
    t = newmat("pad"); co = military.world(t); xy = t.n("ShaderNodeSeparateXYZ", None, Vector=co).outputs; r = t.math("SQRT", t.math("ADD", t.math("MULTIPLY", xy[0], xy[0]), t.math("MULTIPLY", xy[1], xy[1]))); n1, n2, n3 = noise(t, co, .3, 6.0, .65), noise(t, co, 5.0, 6.0, .7), noise(t, co, 45.0, 3.0, .7); g = t.mix(t.ramp(n1, .3, .7), L3("5d5f60", .55), L3("6d6e6c", .95)); g = t.mix(1.0, g, t.rgb(t.ramp(n3, .3, .7, .8, 1.1)), "MULTIPLY"); worn = t.ramp(n2, .36, .5, 0.0, .85); band = lambda a, b: t.math("MULTIPLY", t.ramp(r, a, a + .02), t.ramp(r, b + .02, b)); ang = t.math("ARCTAN2", xy[1], xy[0]); ra = R_ + 1.0
    hz_ = t.ramp(t.math("FRACT", t.math("ADD", t.math("MULTIPLY", ang, 60 / 2 / math.pi), t.math("MULTIPLY", r, 1.2))), .49, .51); g = t.mix(t.math("MULTIPLY", band(ra, ra + .42), worn), g, t.mix(hz_, L3("b98a17"), L3("141414"))); g = t.mix(t.math("MULTIPLY", band(ra + .62, ra + .72), worn), g, L3("b9b8b0")); wet = t.ramp(noise(t, co, .22, 4.0, .55), .54, .6)
    j = lambda x: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", x, 5.0)), .5)), .4955, .499); g = t.mix(t.math("MULTIPLY", t.math("MAXIMUM", j(xy[0]), j(xy[1])), .8), g, L3("1c1a18")); g = t.mix(t.math("MULTIPLY", wet, .45), g, L3("0d0d0d")); t.out(bsdf(t, g, t.math("SUBTRACT", .72, t.math("MULTIPLY", wet, .55)), military.bump(t, n2, .008, .5)))
    a = np.arange(64) / 64 * 2 * np.pi; mesh_obj("pad", [(150 * math.cos(x), 150 * math.sin(x), 0) for x in a], [tuple(range(64))], "pad", E, False)
    G = lambda n, f, *aa: military.kit(n, f, *aa); tr, ap, co_, cr, dr = G("truck", military.k_truck), G("apc", military.k_apc), G("cont", military.k_cont), G("crate", military.k_crate), G("drum", military.k_drum); jb = G("jersey", military.k_jersey)
    def ringput(me, deg, rr, rz=0, sc=1.0, z=0): a = math.radians(deg); military.put(me, (rr * math.cos(a), rr * math.sin(a), z), deg + 90 + rz, sc)
    for d_, me, rr, rz in ((15, tr, 1.0, 6), (52, co_, 1.08, 0), (75, co_, 1.1, 4), (108, ap, 1.0, -8), (150, tr, 1.05, 12), (196, co_, 1.06, -3), (222, ap, 1.04, 10), (262, tr, 1.02, 184), (300, co_, 1.08, 2), (332, ap, 1.03, 176)): ringput(me, d_, far * rr, rz, 1.25 * k ** .5)
    for i in range(30): ringput(jb, i * 12 + 4, far * .9, 0, 1.2) if i % 5 else [ringput(dr, i * 12 + 4 + j * 3.0 / k, far * .88, 0, 1.15) for j in range(4)]
    for i in range(8): ringput(cr, i * 45 + 30, far * .86, i * 20, 1.3); ringput(cr, i * 45 + 33, far * .87, i * 33, 1.3)
    # 空と光
    w = bpy.data.worlds.new("w"); w.use_nodes = True; s.world = w; nt = w.node_tree; nt.nodes.clear(); T = NT.__new__(NT); T.t = nt; v = T.n("ShaderNodeSeparateXYZ", None, Vector=T.n("ShaderNodeTexCoord").outputs["Generated"]).outputs[2]; col = T.mix(T.ramp(v, -.02, .42), L3("8a9198", .55), L3("2c3238", .8)); lp = T.n("ShaderNodeLightPath").outputs["Is Camera Ray"]; b = T.n("ShaderNodeBackground", None, Color=col, Strength=T.math("ADD", .8, T.math("MULTIPLY", lp, .2))); nt.links.new(b.outputs[0], T.n("ShaderNodeOutputWorld").inputs[0])
    kk = (R_ / 5) ** 2; zt = hi[2]; C = A(ctr[0], 0, cz)
    for nm, ps, sz, pw, cl in (("key", (-7, -8, 9), 5, 2300, (1, .95, .88)), ("back", (8, 7, 8), 5, 2000, (.82, .9, 1)), ("left", (7, -9, 6), 5, 1100, (.95, .97, 1)), ("right", (-8, 9, 6), 5, 1200, (1, .97, .92)), ("top", (0, 0, 12), 6, 900, (1, 1, 1))): area(nm, A(*ps) * R_ / 5 + A(ctr[0], 0, 0), C, sz * R_ / 5, pw * kk * .6, cl, E)
    sl = bpy.data.lights.new("sun", "SUN"); sl.energy = .9; sl.angle = .2; sl.color = (1, .93, .84); so = bpy.data.objects.new("sun", sl); E.objects.link(so); so.rotation_euler = (math.radians(52), 0, math.radians(-38))
    cam = camera("orbit", lens)
    for f in range(1, frames + 2):
        a = math.radians(az0 + 360 * (f - 1) / frames); look(cam, f, C + DS[(f - 1) % frames] * A(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)), C)
    for pn, ax, turns in spin:                                       # プロペラなどの回転
        for f in range(1, frames + 2): key(PARTS[pn].obj, f, trans(PARTS[pn].o) @ rot(ax, 360 * turns * (f - 1) / frames))
    s["title"] = title; finish(os.path.join(os.path.abspath(out), name + ".blend"), [(1, cam)], frames, 6); s.render.use_motion_blur = False; s.render.resolution_x, s.render.resolution_y = 1280, 720; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), name + ".blend"), compress=True)
    b1 = os.path.join(os.path.abspath(out), name + ".blend1"); os.path.exists(b1) and os.remove(b1); print(name, "size", np.round(hi - lo, 1), "dist %.1f" % dist, "faces", sum(len(p.F) for p in PARTS.values()))
