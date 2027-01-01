"""21 アロバルキリーAT（アロサウルス・対戦車連装砲）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("69724a", camo=("9c8e66", "626b46"), glassc="8a4a22", k=.35, dust=("6b5338", .6, .4), wear=1.0, wearc="6a6250"); p = K("body"); foot = dict(L=1.45, W=1.25, toes=3, claw="steel", H=.56, cl=.42)
    p.rex(foot, sk=dict(jaw=26, n=8, tl=.26, L=2.4), cl=.65); p.mbt((.35, 0, 5.55), 2.7, 2.2, .8, 2.9, .1, .22, n=2, gy=.42, brake=True, pods=(2, 2), mg=0, sights=0, sl=1); p.cyl((.1, .3, 6.3), (.1, .3, 6.65), .12, "gun"); p.sight((-.1, .3, 6.9), (-1, 0, 0), .75, .5, .7, 2, lens="amber"); p.sight((.9, -.35, 6.5), (-1, 0, 0), .35, .35, .35, 1, lens="screen"); p.ant((1.5, .6, 6.3), (2.3, .7, 8.1), .02); p.ant((.7, -.7, 6.3), (1.2, -.8, 8.0), .02)
    p.sym = True; p.tiles((-1.45, 1.6, 4.3), (0, 1, .1), X_, 2, 4, .46, .3, .13, "p1"); p.tiles((1.4, 1.72, 4.15), Y_, X_, 2, 4, .5, .34, .14, "p1"); p.slab([(1.1, 1.6), (1.9, 1.9), (1.9, 1.1), (1.35, .85)], 1.85, .12, "p1", .9); p.tiles((.3, 1.0, 5.15), (0, .7, .7), X_, 3, 1, .36, .4, .16, "p1"); p.cyl((1.5, .9, 5.3), (2.2, .9, 5.4), .15, "steel"); p.sym = False


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m21_allo", "アロバルキリーAT", az0=217, el=8)
