"""2 体目: ワニ型（四足歩行）"""
from mechlib import *

GRN = "lime"
HIP = {"FL": A(3.15, -.98, 1.72), "FR": A(3.15, .98, 1.72), "BL": A(6.35, -.9, 1.66), "BR": A(6.35, .9, 1.66)}
FOOT0 = {"FL": A(2.75, -1.72, .3), "FR": A(2.75, 1.72, .3), "BL": A(6.55, -1.6, .3), "BR": A(6.55, 1.6, .3)}
L1, L2 = 1.0, 1.02
TAILX = [7.15, 8.05, 8.9, 9.7, 10.4, 11.05, 11.6, 12.1]


def boxy(xs, w, top, bot, sh=.62, ch=.3):
    """角ばった断面: 上面・面取り・側面・下面"""
    return Loft(xs, [[(0, t), (sh * a, t), (a, t - (t - b) * ch), (a * .96, b + (t - b) * .28), (a * .62, b), (0, b)] for a, t, b in zip(w, top, bot)], .0)


def stripes(p, S, u, v, n, du=.09, w=.035, L=.34, sk=.12, lift=.062, sg=0, **k):
    for i in range(n):
        q = [(u + i * du, v), (u + i * du + w, v), (u + i * du + w + sk, v + L), (u + i * du + sk, v + L)]
        p.plate(S, q, GRN, .004, 0, .001, lift, both=sg == 0, depth=.002)


def bar(p, c, size, M=None): p.box(c, size, GRN, M, .003)


def build():
    base_metals(); metal("tooth", "b9a88a", .32, dirt=.6); metal("rust", "77665a", .42, dirt=.75); metal("claw", "8d7d68", .34, dirt=.7); heat("heat")
    paint("dark", "474b50", .1, .5, wear=.6, wearc="a39c90"); paint("dark2", "393c41", .1, .52, wear=.6, wearc="a39c90"); paint(GRN, "7ccf1e", 0, .45, lines=.3, wear=.55, wearc="3b3d3f", decal=0, shade=.8)
    glass("clear", "ffe3bd", .93); glow("cock", "ff9a30", 1.2)
    # 胸
    C = boxy(A(2.35, 2.9, 3.8, 4.6), A(.46, .72, .78, .62), A(2.42, 2.72, 2.82, 2.66), A(1.45, 1.22, 1.15, 1.3)); b = Part("chest", (4.6, 0, 1.9), "hips"); I = boxy(A(2.35, 2.9, 3.8, 4.6), A(.4, .62, .68, .5), A(2.3, 2.58, 2.68, 2.5), A(1.5, 1.28, 1.2, 1.35))
    b.skin(I, 2.35, 4.6, -5, 5, "rust", 16, 50, cap=True); b.greeble(I, 2.5, 4.5, 1.8, 4, 70, ("rust", "bronze", "gun"), .2)
    b.plate(C, [(2.45, -1.2), (3.1, -1.6), (3.1, 1.6), (2.45, 1.2)], "dark", .07); b.plate(C, [(3.1, -1.6), (3.95, -1.6), (3.95, 1.6), (3.1, 1.6)], "dark2", .05); b.plate(C, [(3.95, -1.6), (4.62, -1.2), (4.62, 1.2), (3.95, 1.6)], "dark", .07)
    b.plate(C, [(2.45, 1.2), (3.1, 1.6), (3.95, 1.6), (4.62, 1.2), (4.4, 2.6), (3.6, 2.8), (2.8, 2.5)], "dark", .09, both=True)
    b.plate(C, [(2.6, 3.9), (3.9, 3.9), (3.7, 5), (2.7, 5)], GRN, .09, both=True); b.plate(C, [(3.9, 3.9), (4.5, 3.8), (4.4, 5), (3.7, 5)], "claw", .07, both=True)
    b.box((3.5, 0, 2.86), (1.0, .7, .16), "dark", taper=.88); b.box((3.62, 0, 2.95), (.5, .3, .08), "bronze"); b.lathe([(.09, 0), (.09, .04), (.06, .05), (.05, .01)], (3.35, 0, 2.94), (0, 0, 1), "gun")
    for i in range(6): b.box((2.98 + i * .04, 0, 2.86 + .012 * i), (.02, .42, .12), "bronze", rot("Y", -20), .004)
    for sg in (1, -1):
        for i in range(4): bar(b, (3.2 + i * .07, .27 * sg, 2.945), (.03, .16, .006), rot("Z", 25 * sg))
        for i in range(4):                                        # 焼けた排気管
            x = 3.42 + i * .22; b.tube([(x, .55 * sg, 2.6), (x + .02, .8 * sg, 2.66), (x + .06, .92 * sg, 2.82), (x + .13, .95 * sg, 3.02)], .075, "steel", 16); b.lathe([(.082, 0), (.09, .02), (.092, .42), (.07, .43), (.066, .1)], (x + .125, .95 * sg, 2.99), (.33, .08 * sg, 1), "heat", 20, (0.0, 1.6)); b.cyl((x + .02, .72 * sg, 2.63), (x + .025, .79 * sg, 2.655), .1, "bronze", 16)
        b.vent((2.36, .22 * sg, 2.02), (-1, 0, 0), .3, .5, "dark", "bronze")
        for k, z in enumerate((1.5, 1.7, 2.2)): b.tube([(4.1, .72 * sg, z + .1), (4.45, .66 * sg, z), (4.9, .5 * sg, z + .04), (5.3, .42 * sg, z)], .05 + .012 * k, ("bronze", "gun", "steel")[k], 10)
        b.cyl(HIP["FL"] * A(1, -sg, 1) - A(0, .5 * sg, 0), HIP["FL"] * A(1, -sg, 1) - A(0, -.02 * sg, 0), .24, "bronze", 24)
    # 腰
    h = Part("hips", (5.6, 0, 1.9)); Hx = A(5.3, 5.8, 6.6, 7.2); H = boxy(Hx, A(.55, .7, .68, .5), A(2.62, 2.8, 2.76, 2.6), A(1.35, 1.2, 1.25, 1.5)); HI = boxy(Hx, A(.48, .6, .58, .42), A(2.5, 2.66, 2.62, 2.48), A(1.4, 1.26, 1.3, 1.55))
    h.skin(HI, 5.3, 7.2, -5, 5, "rust", 14, 50, cap=True); h.greeble(HI, 5.35, 7.0, 1.8, 4, 55, ("rust", "bronze", "gun"), .2)
    h.plate(H, [(5.3, -1.3), (6.0, -1.7), (6.0, 1.7), (5.3, 1.3)], "dark", .09); h.plate(H, [(6.0, -1.7), (6.65, -1.7), (6.65, 1.7), (6.0, 1.7)], "dark2", .07); h.plate(H, [(6.65, -1.7), (7.2, -1.3), (7.2, 1.3), (6.65, 1.7)], "dark", .08); h.plate(H, [(5.3, 1.3), (6.0, 1.7), (6.65, 1.7), (7.2, 1.3), (7.0, 2.6), (5.7, 2.7)], "dark", .1, both=True)
    stripes(h, H, 5.62, 1.85, 3, .1, .045, .4, .1, .102); stripes(h, H, 6.15, .7, 3, .09, .04, .5, .1, .072); h.plate(H, [(5.4, 3.9), (6.9, 3.9), (6.8, 5), (5.6, 5)], "claw", .07, both=True)
    h.prism([(0, 0), (.62, 0), (.5, .1), (.42, .42), (.3, .44)], .1, trans((5.55, .05, 2.86)) @ rot("X", 90), "dark", .015)
    for sg in (1, -1):
        h.cyl(HIP["BL"] * A(1, -sg, 1) - A(0, .5 * sg, 0), HIP["BL"] * A(1, -sg, 1) + A(0, .02 * sg, 0), .24, "bronze", 24)
        for i in range(3): h.tube([(5.35, (.3 + .12 * i) * sg, 2.4 - .1 * i), (5.05, (.42 + .1 * i) * sg, 2.5 - .12 * i), (4.75, (.36 + .1 * i) * sg, 2.38 - .12 * i)], .085 - .01 * i, ("bronze", "steel", "bronze")[i], 14)
        h.cyl((5.2, .62 * sg, 2.4), (4.95, .66 * sg, 1.45), .05, "steel"); h.cyl((5.2, .62 * sg, 2.4), (5.08, .64 * sg, 1.95), .085, "bronze")
    core = Loft(A(4.3, 4.9, 5.6), [[(0, z), (.33, z - .05), (.45, z - .5), (.3, 1.4), (0, 1.35)] for z in (2.45, 2.35, 2.45)], .5); b.skin(core, 4.4, 5.2, -4, 4, "gun", 12, 30, cap=True); b.greeble(core, 4.6, 5.15, 0, 3.5, 30, ("rust", "gun", "bronze"), .15)
    for i in range(5): b.ring((4.62 + i * .14, 0, 1.9), (1, 0, 0), .46, .06, .08, "bronze")
    # 首
    for k, (n, x0, x1, par, w, tp, bt) in enumerate((("neck1", 1.95, 2.5, "chest", .5, 2.4, 1.62), ("neck2", 1.5, 2.02, "neck1", .43, 2.18, 1.5))):
        q = Part(n, (x1, 0, 1.95 - .12 * k), par); S = boxy(A(x0, x1), A(w, w * 1.08), A(tp, tp + .1), A(bt, bt)); T = boxy(A(x0 - .15, x1 + .2), A(w * .8, w * .8), A(tp - .1, tp), A(bt, bt)); q.skin(T, x0 - .15, x1 + .2, -5, 5, "rust", 6, 40, cap=True)
        q.plate(S, [(x0, -1.5), (x1, -1.7), (x1, 1.7), (x0, 1.5)], "dark", .07); q.plate(S, [(x0, 1.5), (x1, 1.7), (x1 - .05, 3.0), (x0 + .1, 3.2)], "dark2", .08, both=True); stripes(q, S, x0 + .12, 1.9, 3, .08, .035, .7, .08, .082)
        bar(q, (x0 + .1, 0, tp + .1), (.05, .34, .01)); q.box((x0 + .32, 0, tp + .14), (.22, .1, .16), "dark2", taper=.6); q.greeble(T, x0, x1, 2.6, 4.4, 14, ("bronze", "gun"), .1)
    # 頭
    hd = Part("head", (1.55, 0, 1.75), "neck2"); xs = A(-.42, -.1, .4, .9, 1.4, 1.62); S = boxy(xs, A(.2, .25, .31, .4, .46, .44), A(1.78, 1.84, 1.98, 2.2, 2.26, 2.2), A(1.6, 1.58, 1.58, 1.6, 1.62, 1.62), .7, .42); SI = boxy(xs, A(.16, .2, .26, .34, .4, .4), A(1.73, 1.78, 1.88, 2.05, 2.15, 2.12), A(1.62, 1.6, 1.6, 1.62, 1.64, 1.64), .7, .42)
    hd.skin(SI, -.38, 1.6, -5, 5, "black", 16, 50, cap=True); hd.plate(S, [(-.42, -1.3), (.12, -1.3), (.2, 0), (.12, 1.3), (-.42, 1.3)], "dark", .05); hd.plate(S, [(-.42, 1.3), (.12, 1.3), (.3, 2.2), (.3, 4), (-.42, 4)], "dark", .05, both=True)
    hd.skin(S, .28, 1.05, -1.4, 1.4, "gun", 6, 10, .1); hd.greeble(S, .35, 1.0, 0, 1.3, 46, ("brass", "gun", "cock", "gun", "steel"), .06, sink=.08); cp = [(.2, 0), (.12, -1.3), (.32, -1.9), (1.0, -1.7), (1.1, 0), (1.0, 1.7), (.32, 1.9), (.12, 1.3)]; hd.plate(S, cp, "clear", .05, bev=.03, seg=.15, depth=0)
    for q0, q1 in ((cp[2], cp[3]), (cp[5], cp[6]), (cp[1], cp[2]), (cp[6], cp[7])): u = np.linspace(q0[0], q1[0], 5); v = np.linspace(q0[1], q1[1], 5); hd.tube(S(u, v) + A(0, 0, .05), .016, "bronze", 6, 2)
    hd.plate(S, [(.12, 1.3), (.32, 1.9), (1.0, 1.7), (1.1, 2.4), (.95, 4), (.3, 4), (.3, 2.2)], "dark2", .06, both=True); hd.plate(S, [(1.1, 0), (1.0, -1.7), (1.6, -1.7), (1.6, 1.7), (1.0, 1.7)], "dark", .07); hd.plate(S, [(1.0, 1.7), (1.6, 1.7), (1.68, 4.2), (.95, 4), (1.1, 2.4)], "dark", .13, both=True)
    stripes(hd, S, 1.2, 2.1, 4, .075, .035, .8, .06, .132); hd.box((.95, 0, 2.32), (.5, .2, .1), "dark2", rot("Y", -14)); hd.box((.2, 0, 1.98), (.22, .16, .06), "dark2", rot("Y", -14)); bar(hd, (1.3, .16, 2.325), (.04, .2, .01)); bar(hd, (1.3, -.16, 2.325), (.04, .2, .01))
    for sg in (1, -1): bar(hd, (-.389, .085 * sg, 1.69), (.012, .07, .1)); hd.lathe([(.075, 0), (.075, .02), (.05, .03), (.045, .0)], (.3, .29 * sg, 1.78), (0, sg, .2), "gun")
    for i in range(12):
        for sg in (1, -1): x = -.36 + i * .14; y = float(np.interp(x, xs, A(.2, .25, .31, .4, .46, .44))); hd.spike((x, y * .84 * sg, 1.62), (x - .01, y * .86 * sg, 1.47 + .03 * (i % 2)), .035, "tooth", 5)
    j = Part("jaw", (1.35, 0, 1.55), "head"); J = boxy(A(-.36, .1, .7, 1.45), A(.17, .22, .3, .38), A(1.54, 1.54, 1.54, 1.54), A(1.42, 1.36, 1.3, 1.28), .8, .2); JI = boxy(A(-.36, .1, .7, 1.45), A(.15, .2, .28, .36), A(1.53, 1.53, 1.53, 1.53), A(1.43, 1.37, 1.31, 1.29), .8, .2)
    j.skin(JI, -.36, 1.45, -5, 5, "black", 10, 40, cap=True); j.grid(J, [-.38, .25, .85, 1.45], [1.2, 3.2, 5], ["dark", "dark2"], t=.05); j.cyl((1.35, -.46, 1.55), (1.35, .46, 1.55), .1, "bronze")
    for i in range(10):
        for sg in (1, -1): x = -.3 + i * .14; y = float(np.interp(x, A(-.36, .1, .7, 1.45), A(.17, .22, .3, .38))); j.spike((x, y * .82 * sg, 1.52), (x - .01, y * .84 * sg, 1.66), .032, "tooth", 5)
    # しっぽ
    prev = "hips"
    for i in range(7):
        a, c = TAILX[i], TAILX[i + 1]; k = 1 - i * .105; n = "t%d" % i; q = Part(n, (a, 0, 2.1), prev); prev = n; w, tp, bt = .55 * k, 2.1 + .56 * k, 2.1 - .5 * k; S = boxy(A(a - .1, c + .04), A(w * 1.08, w), A(tp + .02, tp - .04), A(bt, bt + .03), .6, .42)
        q.skin(boxy(A(a - .3, c + .1), A(w * .7,) .repeat(2), A(tp - .16).repeat(2), A(bt + .05).repeat(2)), a - .3, c + .1, -5, 5, "rust", 5, 30, cap=True); m = (a + c) / 2
        q.plate(S, [(a - .1, -1.0), (c, -1.0), (c, 1.0), (a - .1, 1.0)], "dark", .06); q.plate(S, [(a - .1, 1.0), (c, 1.0), (c + .04, 2.0), (a - .06, 2.0)], "dark2", .05, both=True); q.plate(S, [(a - .06, 2.0), (c + .04, 2.0), (c - .1, 3.1), (a + .1, 3.1)], "dark", .07, both=True); q.plate(S, [(a + .05, 3.3), (c, 3.3), (c - .1, 5), (a + .15, 5)], "claw", .05, both=True)
        q.prism([(0, 0), (.5 * k, 0), (.42 * k, .12 * k), (.4 * k, .4 * k), (.3 * k, .42 * k)], .08, trans((a + .12, .04, tp + .03)) @ rot("X", 90), "dark", .012); stripes(q, S, a + .12, 2.15, 4, .1 * k, .045 * k, .6, .07, .072); q.plate(S, [(a + .02, 1.88), (a + .5 * k, 1.88), (a + .47 * k, 1.97), (a + .02, 1.97)], GRN, .004, 0, .001, .052, both=True, depth=0)
    q = Part("blade", (12.1, 0, 2.1), prev); q.box((12.15, 0, 2.1), (.3, .26, .26), "dark"); q.prism([(0, .12), (.25, .2), (.95, 0), (.25, -.2), (0, -.12)], .12, trans((12.2, 0, 2.04)), "dark2", .04)
    for sg in (1, -1): q.prism([(0, 0), (.4, .16), (.2, 0)], .05, trans((12.1, .1 * sg, 2.08)) @ (rot("X", 0) if sg > 0 else rot("X", 180)), "dark", .01)
    # 脚（長さは原点基準で作り、IK で配置する）
    for leg in HIP:
        sg = 1 if leg[1] == "R" else -1; fr = leg[0] == "F"; Y = A(0, sg, 0)
        u = Part("up" + leg, (0, 0, 0)); u.X = np.diag([1.22, 1.25, 1, 1.]); u.cyl((0, -.22, 0), (0, .22, 0), .2, "bronze", 22); u.box((0, 0, -.45), (.3, .3, .6), "rust"); u.cyl((.13, .1 * sg, -.15), (.1, .1 * sg, -.85), .06, "steel"); u.cyl((-.13, .1 * sg, -.15), (-.1, .1 * sg, -.85), .06, "gun"); u.greeble(Loft(A(-.2, .2), [[(0, -.2), (.2, -.25), (.2, -.8), (0, -.8)]] * 2, 0), -.15, .15, 1, 2, 8, ("gun", "bronze"), .12)
        # 肩・腿の装甲
        P = [(-.36, -.5), (.3, -.55), (.46, -.1), (.34, .62), (.02, .74), (-.36, .4)]; M = trans((0, .2 * sg, 0)) @ rot("X", 90); u.prism([(x, y) for x, y in P], .34, trans((0, (.2 if sg < 0 else .54) * sg if 0 else (.24 * sg + .17), 0)) @ rot("X", 90), "dark", .035)
        o = .41 * sg + (0 if sg > 0 else 0); u.box((.0, .43 * sg, .02), (.5, .06, .62), "dark2", rot("Y", 8), .02)
        u.vent((-.37, .24 * sg, -.12), (-1, 0, 0), .3, .5, "dark", "bronze"); u.vent((-.24, .24 * sg, .66), (-.5, 0, 1), .26, .36, "bronze", "bronze", 4, (1, 0, .3), .16); u.knob((-.02, .44 * sg, -.2), Y, .13, .17, "dark2")
        for i in range(4): bar(u, (-.17 + i * .09, .466 * sg, .22), (.045, .006, .24), rot("Y", 30))
        for i in range(5): u.box((.4 - i * .012, .3 * sg, .38 - i * .13), (.1, .06, .05), GRN, rot("Y", -20), .005)
        for i in range(2): bar(u, (-.375, (.17 + i * .14) * sg, .2), (.006, .05, .07), rot("X", 45))
        lo = Part("lo" + leg, (0, 0, 0)); lo.X = np.diag([1.25, 1.2, 1, 1.]); lo.cyl((0, -.2, 0), (0, .2, 0), .19, "bronze", 22); lo.knob((0, .2 * sg, 0), Y, .13, .16, "dark2"); lo.box((0, 0, -.48), (.26, .26, .62), "rust"); lo.box((-.14, 0, -.5), (.16, .36, .66), "dark", bev=.03); lo.box((.1, .13 * sg, -.45), (.22, .14, .5), "dark2", bev=.03); bar(lo, (-.223, .1 * sg, -.35), (.006, .05, .16)); lo.cyl((.16, -.05 * sg, -.1), (.12, -.05 * sg, -.9), .055, "steel"); lo.cyl((0, -.17, -L2), (0, .17, -L2), .13, "bronze", 20); lo.knob((0, .17 * sg, -L2), Y, .1, .1, "dark2")
        for i in range(4): lo.box((-.226, 0, -.52 - i * .06), (.012, .22, .025), "bronze", bev=.003)
        if fr:                                                    # 腕の二連砲
            lo.box((-.02, .4 * sg, -.35), (.34, .26, .5), "claw", bev=.03); lo.box((-.02, .54 * sg, -.3), (.22, .06, .3), "gun"); lo.box((0, .28 * sg, -.35), (.16, .2, .2), "gun"); lo.tube([(.05, .4 * sg, -.12), (.08, .42 * sg, .12), (.2, .4 * sg, .16), (.24, .3 * sg, -.05), (.1, .15 * sg, -.2)], .035, "gun", 8, ribs=22)
            for k in (-1, 1): x = -.02 + k * .1; lo.cyl((x, .42 * sg, -.55), (x, .42 * sg, -1.0), .06, "steel"); lo.lathe([(.075, 0), (.085, .02), (.085, .24), (.068, .25), (.068, .32), (.08, .34), (.08, .4), (.05, .4), (.045, .2)], (x, .42 * sg, -.85), (0, 0, -1), "heat", 22, (.1, 1.3)); [lo.cyl((x + .08 * math.cos(a), .42 * sg + .08 * math.sin(a), z), (x + .088 * math.cos(a), .42 * sg + .088 * math.sin(a), z), .014, "black", 8) for a in np.arange(8) * math.pi / 4 for z in (-.92, -1.0, -1.06)]
        else: lo.prism([(-.3, .1), (.3, -.2), (.34, -.45), (-.2, -.75), (-.36, -.4)], .1, trans((0, .22 * sg + .05, 0)) @ rot("X", 90), "dark", .03); bar(lo, (-.02, .276 * sg, -.35), (.05, .006, .22), rot("Y", 35)); bar(lo, (.1, .276 * sg, -.35), (.05, .006, .22), rot("Y", 35))
        ft = Part("ft" + leg, (0, 0, 0)); ft.X = np.diag([1.35, 1.35, 1.05, 1.]); ft.box((-.05, 0, -.1), (.42, .5, .2), "claw", bev=.04, taper=.72); ft.box((-.06, 0, .03), (.2, .18, .08), "dark2"); ft.box((-.24, 0, -.1), (.04, .3, .08), "gun")
        for i in range(5):
            a = math.radians((i - 2) * 27); d = A(-math.cos(a), math.sin(a), 0); o = A(-.1, 0, -.14) + d * A(.2, .24, 0); ft.box(o + d * .1, (.2, .11, .11), "rust", frame((0, 0, 0), (0, 0, 1), d), .02); ft.cyl(o + d * .2 - np.cross(d, (0, 0, 1)) * .07, o + d * .2 + np.cross(d, (0, 0, 1)) * .07, .06, "bronze", 12); ft.spike(o + d * .2, o + d * .48 + A(0, 0, -.14), .062, "claw", 8, (0, 0, .045), .8)
    return grouped("CROC")


def ik(H, F, sg, back):
    """股関節 H と足首 F から膝の位置を求める"""
    d = F - H; L = min(np.linalg.norm(d), (L1 + L2) * .998); e = unit(d); a = math.acos(np.clip((L1 ** 2 + L ** 2 - L2 ** 2) / (2 * L1 * L), -1, 1))
    pole = A(.75 if not back else -.55, .8 * sg, .35); pole = unit(pole - e * pole.dot(e)); return H + e * L1 * math.cos(a) + pole * L1 * math.sin(a)


STRIDE, PERIOD = 1.15, 1.7
PH = {"BL": 0.0, "FL": .25, "BR": .5, "FR": .75}


def walk(f, t, walkk=1.0, roar=0.0, look_=0.0, x0=0.0, hold=None, crouch=0.0):
    """f フレームに姿勢を記録。足は接地中ワールドで止まる"""
    duty = .7; spd = STRIDE / (PERIOD * duty); adv = -spd * t; w = 2 * math.pi * t / PERIOD
    bob = .035 * math.sin(2 * w) * walkk; body = trans((x0 + adv, .05 * math.sin(w) * walkk, bob - crouch)) @ trans((5, 0, 1.9)) @ rot("Z", 4.5 * math.sin(w) * walkk) @ rot("X", 1.5 * math.sin(w + .6) * walkk) @ trans((-5, 0, -1.9))
    L = {"chest": rot("Z", -8 * math.sin(w) * walkk) @ rot("Y", 2.5 * roar), "neck1": rot("Z", 4 * math.sin(w - .3) * walkk + look_ * .4) @ rot("Y", 6 - 14 * roar * -1), "neck2": rot("Z", 3 * math.sin(w - .5) * walkk + look_ * .4) @ rot("Y", 2 + 5 * roar), "head": rot("Z", look_ * .4) @ rot("Y", -6 + 7 * roar + 1.5 * math.sin(2 * w)), "jaw": rot("Y", -(5 + 25 * roar)), "blade": rot("Y", 6)}
    for i in range(7): L["t%d" % i] = rot("Z", (3 + 1.5 * i) * math.sin(w * (1 if walkk else 1) - .5 * i - .6)) @ rot("Y", [2, 5, 7, 9, 8, 5, -2][i] + 2 * math.sin(w * .5 - .4 * i))
    base = body @ trans((0, 0, 0)); legs = {n for n in PARTS if n[:2] in ("up", "lo", "ft")}; W = {}
    def wm(n):
        if n not in W: p = PARTS[n]; W[n] = (wm(p.parent) @ trans(p.o - PARTS[p.parent].o) if p.parent else base @ trans(p.o)) @ L.get(n, np.eye(4))
        return W[n]
    for n in PARTS:
        if n not in legs: wm(n)
    info = {}
    for leg in HIP:
        sg = 1 if leg[1] == "R" else -1; par = "chest" if leg[0] == "F" else "hips"; Hp = (W[par] @ trans(-PARTS[par].o) @ np.append(HIP[leg], 1))[:3]
        ph = t / PERIOD + PH[leg]; k = math.floor(ph); fr = ph - k; plant = lambda k: x0 + FOOT0[leg][0] - spd * ((k - PH[leg]) * PERIOD) - STRIDE / 2   # k 回目の接地位置
        if fr < duty: F = A(plant(k), FOOT0[leg][1], FOOT0[leg][2] - .06); pit = 0 if fr < duty - .12 else -28 * ((fr - duty + .12) / .12) ** 2; F[2] += .1 * (pit / -28); lift = 0
        else: q = (fr - duty) / (1 - duty); e = q * q * (3 - 2 * q); F = A(plant(k) + (plant(k + 1) - plant(k)) * e, FOOT0[leg][1] + .12 * sg * math.sin(math.pi * q), FOOT0[leg][2] - .06 + .1 * (1 - q) + .36 * math.sin(math.pi * q)); pit = -28 * (1 - q) + 16 * math.sin(math.pi * q)
        info[leg] = (k + (fr >= duty), F); K = ik(Hp, F, sg, leg[0] == "B"); yax = A(0, 1, 0)
        W["up" + leg] = frame(Hp, Hp - K, (1, 0, 0)); W["lo" + leg] = frame(K, K - F, (1, 0, 0)); W["ft" + leg] = trans(F) @ rot("Z", -9 * sg) @ rot("Y", pit)
    if f is not None:
        for n, p in PARTS.items(): key(p.obj, f, W[n])
    return W, info


def rest(): walk(1, .35, x0=-5.5, roar=.5)
