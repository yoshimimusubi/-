"""76 タレットアネモネ（イソギンチャク・据置砲塔）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("5a666a", red=("6f2a28", 1.05, 0, 0), p3="5a666a", glassc="b0b8bc", dust=("4a4640", .12, .15), wear=1.0, wearc="7a4a34"); p = K("body"); p.sym = False; O = (0, 0, 0)
    p.lathe([(3.5, 0), (3.5, .18), (3.35, .24), (2.5, .5), (2.4, .5), (2.35, .3), (.01, .3)], O, Z_, "p3", 48); [p.bone((2.4 * math.cos(g), 2.4 * math.sin(g), .53), (3.42 * math.cos(g), 3.42 * math.sin(g), .24), .12, .03, "gun", 1.2, .01, xd=(-math.sin(g), math.cos(g), 0)) for g in np.arange(24) * math.pi / 12]; p.lathe([(2.35, .4), (2.35, .75), (2.2, .85), (2.05, 1.7), (1.8, 1.8), (.01, 1.8)], O, Z_, "p1", 40); p.lathe([(2.24, .82), (2.21, 1.02)], O, Z_, "copper", 40) if 0 else None; p.ring((0, 0, .72), Z_, 2.38, .1, .06, "gun", 44); [p.slab([(-.25, 1.75), (.25, 1.75), (.4, .95), (-.4, .95)], 2.12, .1, "p3", .9, 1, M=rot("Z", g)) for g in np.arange(12) * 30]
    p.lathe([(1.5, 1.7), (1.5, 2.7), (1.3, 2.8)], O, Z_, "gun", 36); r8 = lambda r, n=18: np.array([(r * math.cos(t), r * math.sin(t)) for t in np.arange(n) * 2 * np.pi / n]); p.shell([(r8(1.95), 2.75), (r8(1.95), 2.95), (r8(1.5), 3.4), (r8(.95), 3.72), (r8(.75), 3.78)], "p1", .1, ctr=(0, 0, 2.5)); p.ring((0, 0, 3.78), Z_, .78, .12, .1, "gun", 30); p.lathe([(.74, 0), (.7, .3), (.52, .55), (.28, .69), (.01, .74)], (0, 0, 3.8), Z_, "glassA", 28); p.lathe([(.3, 0), (.2, .25), (.01, .28)], (0, 0, 3.8), Z_, "gun", 16); p.lathe([(.09, 0), (.01, .05)], (-.12, -.12, 4.05), (-1, -.8, .4), "eye", 12); [p.eye((1.25 * math.cos(g), 1.25 * math.sin(g), 3.68), (math.cos(g), math.sin(g), .25), .17, "p3", "black") for g in (-2.7, -.9, .6, 2.1)]
    # 14 本の触手（砲・はさみ）
    for i in range(14):
        g = 2 * math.pi * i / 14 + .1; e = A(math.cos(g), math.sin(g), 0); u = (.9, -.2, .5, 1.5, -.35, .7, .2)[i % 7]; K0 = e * 1.5 + A(0, 0, 2.35); a = K0 + e * 1.15 + A(0, 0, .15 + .35 * max(u, 0)); b = a + e * (1.0 - .25 * abs(u)) + A(0, 0, .75 * u); c = b + e * (.95 - .3 * max(0, u - 1)) + A(0, 0, .5 * u - .25 * (i % 2)); p.limb([K0, a, b, c], .5, .46, ("p3",), "gun" if i % 7 in (0, 5) else None, .22, cl=.5); d = unit(c - b); q = unit(np.cross(Z_, d)); [p.cable([K0 + A(0, 0, -.25), (K0 + a) / 2 - A(0, 0, .55), a - A(0, 0, .28)], .05, "steel")]
        if i % 7 in (1, 4): p.box(c + d * .15, (.35, .4, .4), "p3", None, .05); [p.barrel(c + d * .2 + q * .13 * o + A(0, 0, .08 * k), d, .7, .06) for o in (-1, 1) for k in (-1, 1)]; p.cyl(c + A(0, 0, .3), c + A(0, 0, .3) + d * .4, .12, "p3", 14)
        elif i % 7 in (2, 6): p.gat(c, d, 1.0, .12); p.box(c + A(0, 0, .12), (.35, .35, .3), "gun")
        elif i % 7 == 3: p.box(c, (.35, .35, .3), "p3")
    # 床を押さえる脚
    for i in range(8): g = 2 * math.pi * (i + .5) / 8; e = A(math.cos(g), math.sin(g), 0); q = A(-e[1], e[0], 0); a = e * 2.45 + A(0, 0, .7); b = e * 3.75 + A(0, 0, .3); [p.bone(a + q * o * .22, b + q * o * .25, .3, .12, "p3", .8, .02) for o in (-1, 1)]; p.piston(a + A(0, 0, .1), b + A(0, 0, .1), .13); p.cyl(b - q * .35, b + q * .35, .16, "gun", 14); [p.bone(b + q * o * .2, b + q * o * .3 + e * .75 - A(0, 0, .15), .28, .2, "p3", .5, .03) for o in (-1, 1)]


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m76_anemone", "タレットアネモネ", az0=-30, el=20)
