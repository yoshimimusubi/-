"""13 ビーチクラブマー（カブトガニ・上陸）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("5f6a70", "4b555c", ("434c56", "68737a"), glassc="d09040", k=.75, dust=("7a5a40", .25, .25), wear=.8, wearc="7a6450"); p = K("body")
    # 円い甲羅
    n = 20; an = np.arange(n) * 2 * math.pi / n + math.pi / n; R = lambda a, b, z, c=0: (np.stack([c + a * np.cos(an), b * np.sin(an)], 1), z); rings = [R(3.45, 3.35, .95), R(2.75, 2.65, 1.65), R(2.0, 1.9, 2.15), R(1.5, 1.35, 2.62, .05), R(.8, .7, 2.9, .1)]
    hole = {(0, 8), (0, 11), (0, 4), (0, 15)}; O = p.shell(rings, "p1", .13, hole, .008, ctr=(0, 0, .6)); p.prism([(.1 + .84 * math.cos(a), .74 * math.sin(a)) for a in an], .13, trans((0, 0, 2.86)), "p1", .02); p.lathe([(3.1, .9), (2.6, 1.45), (1.8, 1.95), (.5, 2.4)], (0, 0, 0), Z_, "black", 40); p.lathe([(.01, .5), (2.2, .45), (2.9, .75), (2.6, 1.2)], (0, 0, 0), Z_, "gun", 32); p.ring((-.6, 0, 2.78), (-.35, 0, 1), .2, .08, .06, "gun", 20)
    # ふたの開いた機関室（甲羅の穴 4 か所）
    for j, i, o, m in O:
        if (j, i) not in hole: continue
        t = unit(np.cross(Z_, m)); u = np.cross(m, t); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2] = t, u, m; [p.piston(o + t * k + u * .35 - m * .15, o + t * k * 1.1 - u * .45 + m * .02, .08) for k in (-.28, .28)]; [p.tube([o + t * k + u * .4 - m * .25, o + t * k - m * .12, o + t * (k + .1) - u * .4 - m * .2], .05, "bronze" if k > 0 else "copper", 8, 5) for k in (-.1, .1)]; p.box(o - m * .32, (.9, .9, .1), "gun", M); p.box(o + u * .52 + m * .32 + unit(m + u) * .05, (.95, .5, .07), "p1", M @ rot("X", 62), .02)
    # 縁から下がるスカート
    for i in range(n):
        if i in (3, 6, 13, 16, 9, 10): continue
        a = an[i] + math.pi / n; e = A(math.cos(a), math.sin(a), 0); t = A(-e[1], e[0], 0); c = e * 3.52 + A(0, 0, .74); m = unit(e + A(0, 0, .75)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2] = t, np.cross(m, t), m; p.box(c, (1.0, .55, .1), "p1", M, .02); [p.box(c + t * k + np.cross(m, t) * .28 + m * .08, (.1, .22, .1), "p2", M, .01) for k in (-.25, .25)]
    # 窓と連装機銃
    p.box((-1.62, 0, 2.45), (.5, 1.1, .36), "p1", rot("Y", -24), .05); p.sym = True; p.box((-1.87, .26, 2.42), (.06, .42, .16), "glassA", rot("Y", -24), .01); p.box((-1.84, .26, 2.42), (.05, .42, .16), "screen", rot("Y", -24), .01) if 0 else p.box((-1.855, .26, 2.42), (.04, .42, .16), "bronze", rot("Y", -24), .01)
    p.lathe([(.46, -.3), (.46, 0), (.36, .1), (.01, .14)], (-.75, 1.55, 2.4), Z_, "p2", 24); q = A(-.8, 1.55, 2.78); p.box(q, (.75, .26, .34), "gun"); p.barrel(q + A(-.35, 0, 0), (-1, 0, .03), 1.25, .06, brake=True); p.cyl(q + A(-.35, 0, 0), q + A(-.85, 0, .01), .1, "steel", 14); p.box(q + A(.4, 0, .02), (.3, .2, .24), "gun"); a_ = np.linspace(0, 2 * math.pi, 16, endpoint=False); [p.box(q + A(.05 + .27 * math.cos(t), .02, .42 + .27 * math.sin(t)), (.12, .22, .07), "gun", rot("Y", -math.degrees(t)), .01) for t in a_]; p.box(q + A(-.05, .2, -.1), (.3, .2, .3), "gun")
    [p.lathe([(.12, 0), (.12, .06), (.06, .1), (.01, .1)], q_, m_, "p2", 14) for q_, m_ in (((.8, 1.5, 2.5), (.3, .6, 1)), ((1.3, .7, 2.75), (.5, .3, 1)), ((-1.9, 1.6, 1.85), (-.5, .5, .8)))]; [p.spike((3.0 + .02 * i, .5 + .42 * i, 1.25), (4.1 - .18 * i, .75 + .6 * i, 1.2), .12, "p1", 8) for i in range(4)]
    # 短い脚
    for a in (40, 90, 128): e = A(-math.cos(math.radians(a)), math.sin(math.radians(a)), 0); q = np.cross(e, Z_); h, f = e * 2.9 + A(0, 0, .85), e * 3.75 + A(0, 0, .85); p.bone(h, f, .3, .3, "gun", xd=Z_); p.cyl(f - q * .34, f + q * .34, .24, "gun", 20); [p.knob(f + q * o * .34, q * o, .16, .06, "steel") for o in (-1, 1)]; p.bone(f + A(0, 0, .3) + e * .12, e * 4.0 + A(0, 0, .12), .28, .66, "p1", .85, .04, xd=e); [p.bone(e * 3.95 + q * o + A(0, 0, .14), e * 4.3 + q * o + A(0, 0, .06), .16, .2, "gun", .8, xd=Z_) for o in (-.2, .2)]
    # しっぽの剣（荷台つき）
    p.sym = False; p.hull([2.4, 3.2, 3.9], [1.0, .75, .5], [2.15, 2.0, 1.85], [1.1, 1.2, 1.3], [2.4, 3.2, 3.9], "p1", gre=0); p.bone((3.8, 0, 1.5), (6.0, 0, 1.85), .3, .8, "p1", .7, .04); p.bone((5.9, 0, 1.85), (8.9, 0, 2.75), .42, .5, "p1", .05, .02); p.sym = True; p.bone((3.9, .4, 1.85), (5.9, .3, 2.2), .3, .08, "p1", .9); [p.box((4.1 + .35 * i, .42 - .015 * i, 1.83 + .06 * i), (.06, .05, .4), "p2", None, .01) for i in range(6)]; p.spike((6.0, .25, 1.95), (6.9, .95, 1.85), .13, "p1", 5); p.spike((5.2, .3, 1.7), (6.1, .95, 1.55), .13, "p1", 5); p.sym = False; [(p.lathe([(.01, -.2), (.14, -.14), (.2, 0), (.14, .14), (.01, .2)], (4.3 + .5 * i, 0, 1.98 + .08 * i), Z_, "steel", 14), [p.spike((4.3 + .5 * i + .15 * math.cos(k * 1.57), .15 * math.sin(k * 1.57), 2.08 + .08 * i), (4.3 + .5 * i + .26 * math.cos(k * 1.57), .26 * math.sin(k * 1.57), 2.16 + .08 * i), .03, "gun", 5) for k in range(4)]) for i in range(3)]; p.ant((6.2, .1, 2.1), (6.2, .1, 3.3)); p.ant((6.0, -.12, 2.1), (6.0, -.12, 2.7))


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m13_horseshoe", "ビーチクラブマー", az0=-52, el=20)
