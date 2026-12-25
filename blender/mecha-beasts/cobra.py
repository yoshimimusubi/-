"""3 体目: コブラ型"""
from mechlib import *
from scipy.interpolate import CubicSpline

NSEG, PITCH, R0 = 44, .43, .37
SC = np.interp(np.arange(NSEG), [0, 3, 8, 14, 26, 36, 43], [.82, .88, 1.0, 1.08, 1.0, .72, .34])
S_AT = .3 + np.concatenate([[0], np.cumsum((SC[1:] + SC[:-1]) / 2 * PITCH)])          # 頭の付け根からの距離


def sect(k=1.0): return [(0, .4 * k), (.2 * k, .385 * k), (.36 * k, .2 * k), (.385 * k, 0), (.31 * k, -.22 * k), (.2 * k, -.34 * k), (0, -.36 * k)]


class Hood:
    """フード（片側）。u=首に沿った位置、v=0 首ぎわ..1 外縁、face=+1 背中側 / -1 腹側"""
    U = A(-1.5, -1.1, -.5, .2, .9, 1.45, 1.75); Wd = A(.35, 1.0, 1.5, 1.55, 1.1, .5, .15)
    def __init__(s, sg, face, th=.05): s.sg, s.face, s.th, s.w = sg, face, th, PchipInterpolator(s.U, s.Wd)
    def core(s, u, v): u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); w = s.w(np.clip(u, -1.5, 1.75)); return np.stack([u + .12 * v, s.sg * (.16 + v * w), .3 + .1 * v - .34 * (v * w / 1.55) ** 2], -1)
    def __call__(s, u, v): return s.core(u, v) + A(0, 0, 1) * s.face * s.th


def build():
    base_metals(); metal("fang", "e8e6e0", .14, dirt=.12); metal("umber", "6b4a38", .36, dirt=.55)
    paint("blk", "26272c", .75, .34, wear=.5, wearc="8d7f72", shade=.6); paint("cop", "8c5641", .8, .36, wear=.5, wearc="d9a27e", decal=.6, lines=.6); paint("brz", "5b4a41", .75, .42, wear=.5, wearc="a98a74", dirt=.7)
    glass("clear", "ffd9d6", .93); glow("red", "e01020", .8); glow("orange", "ff7a12", 2.6)
    B = Loft(A(-.3, .3), [sect()] * 2, .1); I = Loft(A(-.5, .5), [sect(.78)] * 2, .4); h = .185
    def joint(p):
        p.skin(I, -.3, .3, -6, 6, "gun", 3, 36, cap=True); p.cyl((.21, -.33, 0), (.21, .33, 0), .11, "gun", 18)
        for sg in (1, -1): p.lathe([(.09, 0), (.1, .02), (.1, .05), (.07, .06), (.06, .03)], (.21, .33 * sg, 0), (0, sg, 0), "steel", 18); p.cyl((-.05, .2 * sg, -.27), (.42, .2 * sg, -.27), .035, "steel", 10); p.cyl((.1, .14 * sg, .3), (.42, .14 * sg, .3), .03, "gun", 8)
    a = Part("segA"); joint(a)                                     # 胴の節
    a.plate(B, [(-h, -1.05), (h, -.95), (h, .95), (-h, 1.05)], "cop", .06); a.plate(B, [(-h, 1.05), (h, .95), (h, 2.9), (-h, 3.0)], "blk", .075, both=True, bev=.022); a.plate(B, [(-h, 1.1), (-h + .1, 1.1), (-h + .1, 2.6), (-h, 2.6)], "cop", .085, both=True)
    a.plate(B, [(-h + .03, 3.0), (h - .02, 2.9), (h - .05, 4.3), (-h + .06, 4.3)], "brz", .06, both=True); a.plate(B, [(-h, 4.3), (h, 4.3), (h, 6), (-h, 6)], "umber", .06, both=True)
    a.prism([(-.1, 0), (.12, 0), (.2, .15), (.12, .14)], .05, trans((0, .025, .44)) @ rot("X", 90), "cop", .01)
    for sg in (1, -1):
        for i in range(4): a.box((-.13 + i * .085, .3 * sg, -.27), (.035, .06, .13), "umber", rot("X", 35 * sg), .008)
        n = normals(B, A(.0), A(2.95 * sg))[0]; q = B([.0], [2.95 * sg])[0]; a.box(q + n * .08, (.09, .1, .03), "brass", frame((0, 0, 0), n), .01); a.box(q + n * .095, (.04, .05, .03), "gun", frame((0, 0, 0), n), .004)
    b = Part("segB"); joint(b)                                     # 首の節（腹側に大きな銅の板）
    b.plate(B, [(-h, -1.0), (h, -1.0), (h, 1.0), (-h, 1.0)], "blk", .06); b.plate(B, [(-h, 1.0), (h, 1.0), (h, 2.7), (-h, 2.7)], "blk", .07, both=True, bev=.022); b.plate(B, [(-h, 2.75), (h, 2.75), (h, 3.8), (-h, 3.8)], "brz", .07, both=True)
    b.plate(B, [(-h - .01, -4.2), (h - .06, -4.6), (h, -5.4), (h, 5.4), (h - .06, 4.6), (-h - .01, 4.2)][::1], "cop", .09) if 0 else None
    pts = [(-.19, -.27), (.05, -.3), (.16, -.17), (.16, .17), (.05, .3), (-.19, .27), (-.12, .12), (-.12, -.12)]
    for (x0, x1, y0, y1, m, z) in ((-.2, .02, -.29, .29, "cop", -.36), (.02, .19, -.24, .24, "blk", -.35)): b.prism([(x0, y0), (x1, y0 * .86), (x1, y1 * .86), (x0, y1)], .09, trans((0, 0, z + .04)) @ rot("X", 180), m, .022)
    for sg in (1, -1): b.box((-.07, .315 * sg, -.27), (.25, .2, .09), "cop", rot("X", 50 * sg), .02)
    b.box((.1, 0, -.41), (.1, .16, .03), "brass", bev=.01)
    b.prism([(-.1, 0), (.12, 0), (.2, .15), (.12, .14)], .05, trans((0, .025, .44)) @ rot("X", 90), "cop", .01)
    # 尾の先
    t = Part("tip"); 
    for r in (-1, 0, 1): t.spike((0, .1 * r, .02), (1.1 - .25 * abs(r), .3 * r, .12), .13, "blk", 5, (0, 0, -.05), .5)
    # フード
    for sg, nm in ((1, "R"), (-1, "L")):
        p = Part("hood" + nm, (0, 0, 0)); us = [-1.45, -.95, -.35, .3, .95, 1.6]; vs = [0, .36, .7, .9]
        for face in (1, -1):
            S = Hood(sg, face); p.skin(S, -1.5, 1.72, 0, .97, "gun", 24, 10, .012); p.grid(S, us, vs, ["brz", "brz" if face < 0 else "blk", "brz" if face < 0 else "cop"], both=False, t=.03, skew=.05, stagger=.3, seg=.25)
            for i, u in enumerate(np.linspace(-1.42, 1.5, 10)): p.plate(S, [(u, .9), (u + .31, .9), (u + .29, 1.1), (u + .02, 1.1)], "blk", .07, bev=.03, both=False, depth=.07)
            for (u, v, k) in ((-.95, .62, 1.0), (-.15, .74, .95), (.55, .62, .8), (-.6, .3, .6)):
                q = lambda f: [(u - .17 * k * f, v + .1 * k * f), (u - .02 * k, v - .17 * k * f), (u + .13 * k * f, v - .1 * k * f), (u + .1 * k * f, v + .13 * k * f)]
                p.plate(S, q(1.35), "cop", .03, lift=.03, both=False); p.plate(S, q(.9), "orange", .012, lift=.055, both=False)
            n = normals(S, A(.2), A(.35))[0]; c = S([.12], [.42])[0]; p.vent(c + n * .08, n, .5, .42, "cop", "umber", 6, (1, 0, 0), .1); c = S([.95], [.35])[0]; n = normals(S, A(.95), A(.35))[0]; p.vent(c + n * .07, n, .3, .3, "blk", "cop", 5, (1, 0, 0), .08)
            for i in range(5): u = -.8 + i * .5; q = S([u], [.55])[0]; p.box(q + A(0, 0, .035 * face), (.1, .035, .02), "orange", bev=.003)
        p.cyl((-1.0, .3 * sg, .22), (1.1, .3 * sg, .22), .09, "gun", 16); [p.cyl((x, .3 * sg, .22), (x + .14, .3 * sg, .22), .13, "umber", 18) for x in (-.9, -.3, .3, .85)]; p.tube([(-.6, .34 * sg, .1), (0, .5 * sg, .12), (.6, .4 * sg, .1)], .035, "steel", 8)
    # 頭（付け根が原点、前 = -X）
    hd = Part("head", (0, 0, 0)); xs = A(-1.62, -1.45, -1.05, -.55, -.1, .25); H = Loft(xs, [[(0, t), (.5 * w, t * .98), (w * .86, t * .62), (w, .06), (w * .9, -.1), (0, -.08)] for w, t in zip((.17, .24, .37, .5, .5, .36), (.12, .2, .38, .5, .5, .42))], .15); HI = Loft(xs, [[(0, t), (.5 * w, t * .98), (w * .86, t * .62), (w, .05), (w * .9, -.06), (0, -.04)] for w, t in zip((.13, .2, .32, .43, .43, .3), (.08, .15, .32, .43, .43, .35))], .15)
    hd.skin(HI, -1.6, .22, -5, 5, "black", 20, 50, cap=True); hd.skin(H, -1.12, -.3, -1.9, 1.9, "red", 8, 14, .13); hd.greeble(H, -1.1, -.35, 0, 1.9, 90, ("gun", "red", "black"), .075, sink=.1)
    cp = [(-1.3, -.5), (-1.05, -2.1), (-.4, -2.0), (-.28, -1.2), (-.28, 1.2), (-.4, 2.0), (-1.05, 2.1), (-1.3, .5)]; hd.plate(H, cp, "clear", .07, bev=.03, seg=.15, depth=0)
    for ln in ([(-1.3, 0), (-.28, 0)], [(-.85, -2.1), (-.8, 0), (-.85, 2.1)]):
        ln = np.array(ln); k = np.linspace(0, 1, 9); g = np.linspace(0, 1, len(ln)); hd.tube(H(np.interp(k, g, ln[:, 0]), np.interp(k, g, ln[:, 1])) + A(0, 0, .07), .016, "gun", 6, 2)
    hd.plate(H, [(-1.62, -2), (-1.3, -.5), (-1.3, .5), (-1.62, 2)], "blk", .05); hd.plate(H, [(-1.62, 2), (-1.3, .5), (-1.05, 2.1), (-1.05, 4), (-1.62, 4)], "blk", .06, both=True); hd.plate(H, [(-1.05, 2.1), (-.4, 2.0), (-.35, 4), (-1.05, 4)], "blk", .08, both=True)
    hd.plate(H, [(-.28, -1.2), (.24, -1.0), (.24, 1.0), (-.28, 1.2)], "blk", .09); hd.plate(H, [(-.28, 1.2), (.24, 1.0), (.24, 4), (-.35, 4), (-.4, 2.0)], "blk", .1, both=True); hd.box((-.08, 0, .61), (.42, .22, .08), "blk", taper=.75)
    for sg in (1, -1):
        hd.vent((-.02, .63 * sg, .1), (-.35, sg, 0), .52, .34, "cop", "umber", 7, d=.16) if 0 else hd.vent((-.05, .61 * sg, .1), (-.2, sg, 0), .5, .32, "cop", "umber", 7, (1, 0, .15), .15)
        for i in range(3): hd.box((-.12 + i * .1, .52 * sg, .37), (.045, .03, .09), "brass", rot("Y", 20) @ rot("X", -20 * sg), .006)
        hd.cyl((.1, .2 * sg, .5), (.45, .2 * sg, .52), .04, "brass", 12); hd.lathe([(.12, 0), (.14, .02), (.14, .06), (.09, .07), (.08, .03)], (-.12, .5 * sg, -.12), (0, sg, 0), "gun", 22)
        hd.spike((-1.3, .19 * sg, -.05), (-1.2, .2 * sg, -.82), .075, "fang", 10, (-.1, 0, 0)); hd.lathe([(.09, 0), (.1, .02), (.09, .1), (.07, .1)], (-1.3, .19 * sg, .0), (.05, 0, -1), "gun", 16)
        for i in range(6): x = -1.05 + i * .14; hd.spike((x, .3 * sg + .02 * i * sg, -.05), (x + .02, .3 * sg + .02 * i * sg, -.24 + .06 * (i % 2)), .035, "fang", 6)
    j = Part("jaw", (-.12, 0, -.14), "head"); jx = A(-1.42, -1.25, -.7, -.05); J = Loft(jx, [[(0, -.16), (w * .8, -.16), (w, -.15), (w * .92, b * .7), (w * .5, b), (0, b)] for w, b in zip((.13, .2, .34, .44), (-.26, -.3, -.36, -.36))], .1)
    j.skin(J, -1.4, -.06, -5, 5, "black", 12, 50, .03, cap=True); j.plate(J, [(-1.42, -5), (-.95, -5), (-.95, -1.9), (-1.42, -1.9)][::-1], "blk", .05) ; j.plate(J, [(-1.42, 1.9), (-.95, 1.9), (-.95, 5), (-1.42, 5)], "blk", .05); j.plate(J, [(-.95, 1.9), (-.04, 1.9), (-.04, 3.4), (-.95, 3.4)], "blk", .06, both=True); j.plate(J, [(-.95, 3.4), (-.04, 3.4), (-.04, 5), (-.95, 5)], "brz", .05, both=True)
    j.grid(J, np.linspace(-1.2, -.3, 6), [-1.2, 0, 1.2], "umber", both=False, t=.02)
    for sg in (1, -1):
        for i in range(8): x = -1.36 + i * .13; y = float(np.interp(x, jx, (.13, .2, .34, .44))) * .86; j.spike((x, y * sg, -.16), (x + .02, y * sg, (.09 if i in (0, 2) else .02) + .02 * (i % 2)), .036, "fang", 6)
    c = grouped("COBRA"); global OBJ; OBJ = {"seg": []}                 # 節は同じメッシュを共有して並べる
    for i in range(NSEG):
        o = bpy.data.objects.new("seg%02d" % i, PARTS["segB" if i < 13 else "segA"].obj.data); c.objects.link(o); o.scale = (SC[i],) * 3; o.rotation_mode = "QUATERNION"; OBJ["seg"].append(o)
    for n in ("segA", "segB"): bpy.data.objects.remove(PARTS[n].obj)
    return c


REAR = A((-.35, 0, 4.15), (.35, 0, 3.95), (.72, 0, 3.3), (.62, 0, 2.4), (.3, -.05, 1.5), (.35, -.2, .8), (1.05, -.45, .43), (2.3, -.75, .4), (3.6, -.3, .4), (4.15, .95, .4), (3.2, 2.1, .4), (1.4, 2.35, .4), (-.6, 2.0, .38), (-2.4, 1.6, .33), (-3.6, 2.0, .26), (-4.4, 2.9, .2), (-5.4, 3.0, .2))


def place(f, pts, ground, yaw=0.0, hood=1.0, jaw=.5, headpitch=0.0, headyaw=0.0, hood_i=3.6):
    """中心線 pts に節を並べる。ground = 地面に着く弧長。hood 0=閉 1=開"""
    pts = np.asarray(pts); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1) ** .75)]); c = CubicSpline(d, pts); g = np.linspace(0, d[-1], 1200); P = c(g); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = lambda x: np.array([np.interp(x, s, P[:, k]) for k in range(3)]); lat0 = A(-math.sin(yaw), math.cos(yaw), 0)
    def fr(x):
        o = at(x); T = unit(at(x + .12) - at(max(x - .12, 0))); z = np.cross(A(0, 0, 1), T); k = ss(x, ground - .8, ground + .8); l = unit(lat0 * (1 - k) + unit(z) * k); l = unit(l - T * l.dot(T)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = T, l, np.cross(T, l), o; return M
    for i, o in enumerate(OBJ["seg"]): key(o, f, fr(S_AT[i]))
    key(PARTS["tip"].obj, f, fr(S_AT[-1] + .12)); x = np.interp(hood_i, range(NSEG), S_AT); M = fr(x)
    for sg, n in ((1, "R"), (-1, "L")): key(PARTS["hood" + n].obj, f, M @ rot("X", sg * -72 * (1 - hood)))
    H = trans(at(0)) @ rot("Z", math.degrees(yaw) + headyaw) @ rot("Y", headpitch); key(PARTS["head"].obj, f, H); key(PARTS["jaw"].obj, f, H @ trans(PARTS["jaw"].o) @ rot("Y", -46 * jaw)); return H


def rest(): place(1, REAR + A(-.5, 0, 0), 5.0, jaw=.9, headpitch=-6)
