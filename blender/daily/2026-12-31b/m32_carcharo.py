"""32 カルカロハンター（カルカロドントサウルス・狙撃型）"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *


def build():
    mats("917b4e", camo=("83704a", "9a865a"), glassc="5a3a2c", k=.3, dust=("7a6038", .4, .4), wear=1.0, wearc="5a4c38"); p = K("body"); foot = dict(L=1.45, W=1.25, toes=3, claw="steel", H=.55, cl=.46)
    p.rex(foot, head=(-3.15, 4.7, -6), sk=dict(L=2.3, w=.74, h=1.1, jaw=30, n=8, tl=.24, snout=.5, can=(.38, .88)), cl=.65, tail=[(2.2, 0, 4.15), (3.3, 0, 4.1), (4.6, 0, 4.3), (5.8, 0, 4.7)], tw=(1.1, .4), spk=.2, lw=.66)
    p.box((.5, 0, 5.35), (1.8, 1.1, .5), "gun", None, .08); q = p.biggun((.7, 0, 6.6), 13, 4.6, .19, style="holes", fork=False); p.bone((.6, 0, 5.4), (.7, 0, 6.5), .6, .5, "gun"); p.sym = True; p.box((.1, 1.0, 5.75), (1.1, .7, .85), "p1", None, .1); p.vents((-.47, 1.0, 5.75), .5, .65, (-1, 0, 0), 7, "gun"); p.pod((.9, 1.35, 5.75), (-1, .2, .15), 2, 2, .12, .7, "p1"); p.sym = False; p.cyl((.9, 0, 6.9), (.9, .5, 7.2), .12, "gun"); p.sight((.9, .55, 7.35), (-1, 0, .1), .8, .55, 1.3, 2, lens="amber"); p.sym = True; p.perf((1.4, .9, 5.7), (2.5, .9, 6.3), .2, "gun"); p.cyl((1.4, .6, 5.4), (2.1, .6, 5.5), .15, "gun")
    for i in range(4): p.box((1.05 + .28 * i, 1.75, 4.5), (.24, .14, .95), "p1", None, .03)
    p.cable([(-1.2, 1.5, 4.0), (-.75, 1.7, 3.7), (-1.0, 1.6, 3.1)], .08, "steel"); p.vents((-1.5, 1.57, 4.7), .5, .4, Y_, 5, "gun"); p.sym = False


if __name__ == "__main__": reset(); build(); shoot(sys.argv[1], "m32_carcharo", "カルカロハンター", az0=-40, el=5)
