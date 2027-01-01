"""23 カルノブリッツ（カルノタウルス・長砲身機関砲）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("7b8279", camo=("646c68", "868d84"), glassc="3a4a62", k=.4, dust=("6b5338", .3, .3), wear=1.0, wearc="6a625a"); p = K("body"); foot = dict(L=1.35, W=1.15, toes=3, claw="steel", H=.52, cl=.42)
    p.rex(foot, wb=.98, head=(-3.15, 4.7, -14), sk=dict(L=1.75, w=.68, h=1.15, jaw=10, n=6, tl=.16, snout=.62, can=(.16, .72)), arm=((-1.45, 1.2, 3.9), (-1.35, 1.35, 3.2), (-1.85, 1.35, 2.75)), aw=.36, cl=.3, spk=.34, lw=.6, hip=(1.35, 2.1, .46)); p.head((-3.15, 0, 4.7), -14); p.sym = True; p.horn([(-3.2, .5, 5.45), (-3.3, .95, 5.6), (-3.55, 1.35, 5.75), (-3.85, 1.6, 5.95)], .2, "gun"); p.sym = False; p.sight((-3.1, 0, 5.72), (-1, 0, 0), .35, .25, .4, 1, lens="screen"); p.X = None
    p.box((.4, 0, 5.4), (1.9, 1.5, .3), "gun", None, .06); q = p.biggun((.5, 0, 6.3), 12, 3.9, .17, m="gun", gm="p3"); p.sym = True; p.cyl((.3, .9, 5.65), (1.5, .9, 5.65), .24, "gun", 18); p.sight((1.0, .85, 6.45), (-1, 0, .1), .6, .5, .9, 2); p.sym = False; p.cyl(q(.2, .5, -.2), q(2.0, .5, -.2), .07, "gun"); p.cyl(q(-.9, 0, .62), q(.2, 0, .62), .13, "p1"); p.sight(q(.2, 0, .7), (-1, 0, .2), .25, .25, .25, 1, lens="glassA"); p.ant((1.9, .6, 5.6), (2.9, .8, 7.5), .03); p.ant((1.5, -.6, 5.6), (1.9, -.6, 7.3), .025)
    p.sym = True; p.vents((-1.2, .82, 4.95), .8, .4, (-.1, .75, .7), 7, "brass"); p.tiles((1.0, 1.72, 4.15), (-.2, 1, 0), X_, 1, 4, .7, .36, .14, "p1"); p.fins(1.9, 4.75, 1.45, 5, .5, .2, h=.15); p.sym = False


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m23_carno", "カルノブリッツ", az0=-40, el=7)
