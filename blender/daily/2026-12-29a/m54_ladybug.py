"""54 リペアレディバグ（テントウムシ・移動修理）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("6c3632", "2c2f2e", glassc="c8a060", dust=("4a3a30", .3, .3), wear=1.0, wearc="8a6a60"); p = K("body"); p.legs = (1.12, 1.35, .88)
    p.lathe([(.01, 1.3), (1.4, 1.35), (1.95, 1.65), (2.1, 2.0), (2.05, 2.2), (.01, 2.25)], (.7, 0, 0), Z_, "gun", 30); p.ring((.7, 0, 2.05), Z_, 2.18, .16, .2, "gun", 36); p.sym = True; p.piston((.4, 2.15, 2.05), (1.4, 2.0, 2.05), .07)
    # 前の赤い甲羅
    p.sym = False; p.arch([(-2.35, 1.15, 2.95, 1.75), (-1.9, 1.55, 3.4, 1.75), (-1.2, 1.95, 3.8, 1.8), (-.5, 2.1, 3.95, 1.85)], "p1", 6, .14, 0); p.tube([(-.42, 2.18 * math.cos(t), 1.85 + 2.2 * math.sin(t)) for t in np.linspace(0, math.pi, 21)], .1, "p1", 8, 2)
    # 丸い風防の頭
    p.hull([-3.3, -2.9, -2.0], [.75, .95, 1.05], [1.75, 1.9, 2.2], [1.15, 1.05, 1.2], [-3.3, -2.0], "p1", gre=0); p.canopy([-3.35, -3.0, -2.5, -2.0], [.6, .8, .85, .8], [1.9, 2.5, 2.9, 3.05], [1.65, 1.75, 1.85, 1.95], ribs=()); p.tube([(-3.4, -.62, 1.7), (-3.42, 0, 1.68), (-3.4, .62, 1.7)], .04, "amber", 7, 4); p.sym = True; p.box((-2.6, 1.05, 1.65), (.7, .35, .45), "p1", None, .06); p.vents((-2.9, 1.05, 1.65), .25, .25, (-1, 0, 0), 4, "gun"); p.cyl((-2.7, .85, 1.15), (-3.1, .9, 1.15), .15, "steel", 16); p.barrel((-3.0, .9, 1.15), (-1, .1, -.05), .7, .08, "steel")
    # 開いた羽（黒い水玉）
    p.X = trans((-.35, .45, 3.75)) @ rot("Z", 9) @ rot("Y", -15) @ rot("X", 20) @ trans((.35, -.45, -3.75)); n = 5; an = np.radians(np.linspace(4, 88, n + 1)); st = [(-.4, 1.75, 3.7, 2.1), (.4, 1.95, 3.95, 2.05), (1.4, 1.95, 3.95, 2.0), (2.4, 1.6, 3.55, 2.0), (3.1, 1.0, 2.95, 2.05)]; Q = lambda t, a: A(*[np.interp(t, range(5), [q[j] for q in st]) * f for j, f in ((0, 1), (1, math.cos(a)))], np.interp(t, range(5), [q[3] for q in st]) + (np.interp(t, range(5), [q[2] - q[3] for q in st])) * math.sin(a))
    for i in range(4):
        for j in range(n): q = [Q(i, an[j]), Q(i + 1, an[j]), Q(i + 1, an[j + 1]), Q(i, an[j + 1])]; m = unit(np.cross(q[1] - q[0], q[3] - q[0])); m = m if m @ A(0, 1, 1) > 0 else -m; o = sum(q) / 4; u = unit(q[1] - q[0]); u = unit(u - m * u.dot(m)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = u, np.cross(m, u), m, o; p.prism(offset(ccw(np.array([((x - o) @ u, (x - o) @ M[:3, 1]) for x in q])), .008), .09, M, "p1", .015)
    p.tube([Q(t, an[0]) for t in np.linspace(0, 4, 13)] + [Q(4, a) for a in an[1:]], .06, "p1", 7, 2); p.tube([Q(t, an[-1]) for t in np.linspace(0, 4, 13)], .06, "p1", 7, 2); p.tube([Q(0, a) for a in an], .06, "p1", 7, 2)
    for t, a, r in ((.55, 30, .38), (1.3, 62, .34), (2.2, 28, .42), (2.9, 60, .34), (.5, 78, .24)): a = math.radians(a); q = Q(t, a); m = unit(np.cross(Q(t + .05, a) - q, Q(t, a + .05) - q)); m = m if m @ A(0, 1, 1) > 0 else -m; p.lathe([(r, -.03), (r, .115), (r * .9, .13), (.01, .135)], q, m, "p2", 24)
    p.X = None; p.piston((-.1, .5, 2.9), (1.0, .8, 4.1), .08)
    # 中の修理道具とクレーン
    p.sym = True; p.box((.0, 1.5, 2.75), (.7, .35, 1.0), "gun", rot("Z", -12), .05); p.vents((.0, 1.7, 2.75), .55, .75, (-.2, 1, 0), 8, "steel"); [p.tube([(.45 + .15 * i, 1.75, 2.3), (.5 + .15 * i, 1.8, 2.7), (.75 + .1 * i, 1.4, 2.9)], .08, "steel", 9, 5) for i in range(2)]; p.spool((1.5, 1.45, 2.65), Y_, .3, .6, "gun"); [p.tube([(1.9 + .12 * i, 1.1, 2.3), (2.0 + .15 * i, 1.2, 2.9), (1.7, .8, 3.3)], .07, m, 8, 5) for i, m in enumerate(("p1", "bronze", "gun"))]; p.cable([(.2, 1.3, 3.2), (.8, 1.5, 3.3), (1.0, 1.2, 2.5)], .09); p.cyl((.3, 1.3, 3.2), (-.1, 1.45, 3.2), .18, "gun"); p.sym = False; p.box((1.0, 0, 2.6), (2.6, 1.8, .7), "gun", None, .06); p.greeble(Loft([-.2, 2.4], [[(0, 3.1), (.8, 3.0), (1.1, 2.4)]] * 2, .1), -.1, 2.3, .1, 1.8, 40, ("gun", "steel", "bronze"), .2); p.flip = True; p.limb([(1.7, .7, 3.0), (1.6, 1.1, 4.0), (2.6, 1.9, 3.7), (3.1, 2.2, 3.1)], .3, .24, ("gun", "gun", None), "steel", .16, cl=.4); p.flip = False
    p.sym = True
    for x, g in ((-1.3, -36), (.4, 4), (1.8, 38)):
        f, e = p.bugleg((x, 1.35, 1.5), g, 1.25, .55, .45, .5, .42, "p1", None, .7, 2, "bone", .36); q = np.cross(e, Z_); p.box(f - A(0, 0, .28), (1.0, .55, .14), "bone", frame((0, 0, 0), Z_, q), .04)


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m54_ladybug", "リペアレディバグ", az0=-40, el=12)
